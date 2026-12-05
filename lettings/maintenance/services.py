"""Maintenance services. Landlord views and the tenant portal call these; keep the rules here.

Public API
----------
``create_request(...)``
    Log a problem: a landlord on behalf of a house (or a tenant who phoned), or a tenant in the portal.
``add_update(job, author, body, internal=False, new_status=None)``
    Add to a request's timeline (optionally changing its status) and email the other side:
    landlord updates go to the tenant(s), tenant updates go to the landlord. Internal notes email nobody.
``change_details(job, author=..., priority=..., assigned_to=..., category=..., urgent_issue=..., ...)``
    Landlord edits (priority, contractor, ...), recorded on the timeline as an internal note.
``add_photos(job, files, uploaded_by=None)``
    Attach photos. Each is re-encoded as a JPEG, which also strips location (EXIF) data.
``requests_for_member(member)`` / ``request_for_member(member, pk)``
    Tenant-safe: only requests that tenant may see, each with ``public_updates`` (internal notes are
    never loaded). ``request_for_member`` raises ``Http404`` for anything else.
``user_can_view_request(user, job)``
    Landlord of the request's organisation, or a tenant who can see it (used for photo downloads).
``board(organisation, ...)`` / ``summary(organisation)``
    The landlord's list grouped by status (urgent first) and headline counts for dashboards.

What a tenant can see: requests at their house that they reported, plus (while they lived there)
requests shared with the house and requests about their own room.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import timedelta
from io import BytesIO
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Case, Count, IntegerField, Prefetch, Q, Value, When
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from PIL import Image, ImageOps, UnidentifiedImageError

from accounts.models import Membership, User
from tenancies.models import Tenancy, TenancyMember
from tenancies.services import active_members, members_for_user

from .models import ACTIVE_STATUSES, DONE_STATUSES, MaintenancePhoto, MaintenanceRequest, MaintenanceUpdate

logger = logging.getLogger(__name__)

Category = MaintenanceRequest.Category
Priority = MaintenanceRequest.Priority
Status = MaintenanceRequest.Status
UrgentIssue = MaintenanceRequest.UrgentIssue

URGENT_Q = Q(priority=Priority.URGENT) | ~Q(urgent_issue="")
PRIORITY_RANK = {Priority.URGENT: 0, Priority.HIGH: 1, Priority.NORMAL: 2, Priority.LOW: 3}

MAX_PHOTO_BYTES = 15 * 1024 * 1024
MAX_PHOTOS_PER_UPLOAD = 6
MAX_PHOTOS_PER_REQUEST = 24
PHOTO_MAX_SIDE = 2000

# What a tenant should do straight away. Shown with urgent requests (portal and landlord pages).
EMERGENCY_ADVICE = {
    UrgentIssue.GAS: (
        "If you smell gas: don't use light switches or flames, open the windows, leave the house and call "
        "Gas Networks Ireland on 1800 20 50 50 (24 hours)."
    ),
    UrgentIssue.NO_POWER: (
        "Check the fuse board for a switch that has tripped. If the neighbours have no power either, report "
        "it to ESB Networks on 1800 372 999."
    ),
    UrgentIssue.NO_WATER: (
        "If the neighbours have no water either, check for supply problems with Uisce Éireann on 1800 278 278."
    ),
    UrgentIssue.LEAK: (
        "Turn off the water at the stopcock (often under the kitchen sink) and keep electrics away from the water."
    ),
    UrgentIssue.NO_HEAT: (
        "Check the boiler has power and the timer or thermostat is on. Note any fault code for the engineer."
    ),
    UrgentIssue.SECURITY: "If you feel unsafe or there has been a break-in, call the Gardaí on 112 or 999.",
}

MINIMUM_STANDARDS_NOTE = (
    "Landlords must keep rented homes in good repair, with working heating the tenant can control, hot and cold "
    "water, safe electrics and gas, and no damp (Housing (Standards for Rented Houses) Regulations 2019)."
)

# Phrases that mean a home is without heat, water, power or security. Checked in this order, so
# "no hot water" counts as a heating problem rather than "no water".
URGENT_PATTERNS = [
    (
        UrgentIssue.GAS,
        r"\b(smell(s|ing)? (of )?gas|gas (smell|leak)|carbon monoxide|co (alarm|detector))\b",
    ),
    (
        UrgentIssue.LEAK,
        r"\b(leak(s|ing|ed|y)?|flood(s|ing|ed)?|burst|water (is )?(coming|pouring|dripping|running) "
        r"(in|through|down))\b",
    ),
    (
        UrgentIssue.NO_POWER,
        r"\b(no (electricity|power)|power (cut|outage|is (off|out|gone))|electricity (is )?(off|out|gone))\b",
    ),
    (
        UrgentIssue.NO_HEAT,
        r"\b(no (heat|heating|hot water)|(heating|boiler|radiators?) (is |are )?(not working|broken|dead|off)"
        r"|(heating|boiler|radiators?) (isn't|aren't|won't|doesn't|don't|does not|will not) "
        r"(work(ing)?|come on|turn on|heat up))\b",
    ),
    (UrgentIssue.NO_WATER, r"\b(no (running |cold )?water|water (is )?(off|gone))\b"),
    (
        UrgentIssue.SECURITY,
        r"\b(break[- ]in|broken into|burglar(y|ed)?|(can't|cannot|won't|will not|doesn't|does not) "
        r"(lock|close|shut)|(lock|latch) (is )?broken|broken (lock|latch|window|front door|back door))\b",
    ),
]
_URGENT_REGEXES = [(issue, re.compile(pattern)) for issue, pattern in URGENT_PATTERNS]


# --- Rules ------------------------------------------------------------------------------------


def detect_urgent_issue(text: str) -> str:
    """Return the ``UrgentIssue`` a tenant's words describe ("no heat", "leaking"...), or ""."""
    normalised = " ".join((text or "").lower().replace("’", "'").replace("‘", "'").split())
    for issue, regex in _URGENT_REGEXES:
        if regex.search(normalised):
            return issue
    return ""


def suggested_priority(category: str, urgent_issue: str = "") -> str:
    if urgent_issue:
        return Priority.URGENT
    if category == Category.SECURITY:
        return Priority.HIGH
    return Priority.NORMAL


def membership_for(user, organisation):
    if user is None or not getattr(user, "is_authenticated", False) or organisation is None:
        return None
    return Membership.objects.filter(user=user, organisation=organisation).first()


def is_landlord_user(user, organisation) -> bool:
    return membership_for(user, organisation) is not None


def _require_editor(user, organisation):
    membership = membership_for(user, organisation)
    if membership is None:
        raise PermissionDenied("Only the landlord can do this.")
    if membership.role == Membership.Role.VIEWER:
        raise PermissionDenied("Your role is read-only.")


def _clean_line(value: str, limit: int) -> str:
    return " ".join((value or "").split())[:limit]


# --- Photos -----------------------------------------------------------------------------------


def prepare_photo(uploaded) -> ContentFile:
    """Re-encode an uploaded image as a JPEG (max 2000px): fixes rotation, drops metadata such as
    GPS location, and turns anything odd into a plain image. Raises ``ValidationError``."""
    size = getattr(uploaded, "size", None)
    if size is not None and size > MAX_PHOTO_BYTES:
        raise ValidationError(f"Each photo must be under {MAX_PHOTO_BYTES // (1024 * 1024)} MB.")
    try:
        if hasattr(uploaded, "seek"):
            uploaded.seek(0)
        with Image.open(uploaded) as original:
            colour_profile = original.info.get("icc_profile")
            image = ImageOps.exif_transpose(original)
            image.thumbnail((PHOTO_MAX_SIDE, PHOTO_MAX_SIDE))
            if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
                rgba = image.convert("RGBA")
                flattened = Image.new("RGB", rgba.size, (255, 255, 255))
                flattened.paste(rgba, mask=rgba.getchannel("A"))
                image = flattened
            elif image.mode != "RGB":
                image = image.convert("RGB")
            out = BytesIO()
            extra = {"icc_profile": colour_profile} if colour_profile else {}
            image.save(out, format="JPEG", quality=85, optimize=True, **extra)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as exc:
        raise ValidationError("That file isn't a photo we can read. Try a JPEG or PNG.") from exc
    return ContentFile(out.getvalue(), name=f"{uuid4().hex}.jpg")


def add_photos(job: MaintenanceRequest, files, uploaded_by=None) -> list[MaintenancePhoto]:
    files = [f for f in (files or []) if f]
    if not files:
        return []
    if uploaded_by is not None:
        if is_landlord_user(uploaded_by, job.organisation):
            _require_editor(uploaded_by, job.organisation)
        elif not user_can_view_request(uploaded_by, job):
            raise PermissionDenied("You can't add photos to this request.")
    if len(files) > MAX_PHOTOS_PER_UPLOAD:
        raise ValidationError(f"Add up to {MAX_PHOTOS_PER_UPLOAD} photos at a time.")
    if job.photos.count() + len(files) > MAX_PHOTOS_PER_REQUEST:
        raise ValidationError(f"A request can have up to {MAX_PHOTOS_PER_REQUEST} photos.")
    prepared = [prepare_photo(f) for f in files]  # validate them all before saving any
    return [MaintenancePhoto.objects.create(request=job, image=p, uploaded_by=uploaded_by) for p in prepared]


# --- Creating and updating --------------------------------------------------------------------


def create_request(
    *,
    organisation,
    property,
    title,
    description="",
    category=Category.OTHER,
    priority=None,
    urgent_issue=None,
    room=None,
    reported_by_tenant=None,
    reported_by_user=None,
    access_permission=False,
    shared_with_house=True,
    assigned_to="",
    photos=(),
    notify=True,
    notify_tenants=False,
) -> MaintenanceRequest:
    """Log a maintenance problem.

    ``reported_by_user`` is whoever filled in the form. When that is a landlord user the request is
    logged on the house's behalf (``reported_by_tenant`` optionally names the tenant who reported it
    by phone); otherwise it must be the tenant themselves, living at ``property``.

    ``urgent_issue=None`` means "not stated": the title and description are checked for emergencies
    ("no heating", "leaking", ...). Any emergency makes the priority urgent. ``priority=None`` picks a
    sensible default. Emails: a tenant's request goes to the landlord; a landlord-logged request is
    confirmed to the reporting tenant (and to everyone affected with ``notify_tenants=True``).
    """
    if property.organisation_id != organisation.id:
        raise ValueError("That house belongs to another organisation.")
    if room is not None and room.property_id != property.id:
        raise ValueError("That room is in a different house.")
    if reported_by_tenant is not None and reported_by_tenant.organisation_id != organisation.id:
        raise ValueError("That tenant belongs to another organisation.")

    by_landlord = reported_by_user is not None and is_landlord_user(reported_by_user, organisation)
    if by_landlord:
        _require_editor(reported_by_user, organisation)
    elif reported_by_user is not None:
        # A tenant reporting through the portal: only for themselves, only where they live.
        if reported_by_tenant is None or reported_by_tenant.user_id != reported_by_user.pk:
            raise PermissionDenied("Tenants can only report problems as themselves.")
        lives_there = TenancyMember.objects.filter(tenant=reported_by_tenant, tenancy__property=property).exclude(
            tenancy__status=Tenancy.Status.CANCELLED
        )
        if not lives_there.exists():
            raise PermissionDenied("You can only report problems in your own home.")

    title = _clean_line(title, 200)
    if not title:
        raise ValueError("Give the problem a short title.")
    description = (description or "").strip()
    if category not in Category.values:
        raise ValueError("Unknown category.")
    if urgent_issue is None:
        urgent_issue = detect_urgent_issue(f"{title}\n{description}")
    if urgent_issue and urgent_issue not in UrgentIssue.values:
        raise ValueError("Unknown emergency type.")
    if urgent_issue:
        priority = Priority.URGENT
    elif priority is None:
        priority = suggested_priority(category)
    if priority not in Priority.values:
        raise ValueError("Unknown priority.")

    photos = [f for f in (photos or []) if f]
    if len(photos) > MAX_PHOTOS_PER_UPLOAD:
        raise ValidationError(f"Add up to {MAX_PHOTOS_PER_UPLOAD} photos at a time.")
    prepared = [prepare_photo(f) for f in photos]  # all checked before anything is saved

    with transaction.atomic():
        job = MaintenanceRequest.objects.create(
            organisation=organisation,
            property=property,
            room=room,
            reported_by_tenant=reported_by_tenant,
            reported_by_user=reported_by_user,
            title=title,
            description=description,
            category=category,
            urgent_issue=urgent_issue or "",
            priority=priority,
            access_permission=bool(access_permission),
            shared_with_house=bool(shared_with_house),
            assigned_to=_clean_line(assigned_to, 200),
        )
        for content in prepared:
            MaintenancePhoto.objects.create(request=job, image=content, uploaded_by=reported_by_user)

    if notify:
        if by_landlord:
            if notify_tenants:
                recipients = tenant_recipients(job, everyone=True)
            elif reported_by_tenant is not None and reported_by_tenant.email:
                recipients = [reported_by_tenant.email]
            else:
                recipients = []
            _email(
                recipients,
                f"We've logged it: {job.title}",
                "maintenance/emails/logged_for_tenant.txt",
                {"job": job, "url": tenant_url(job)},
            )
        elif reported_by_tenant is not None:
            prefix = "URGENT maintenance" if job.is_urgent else "New maintenance request"
            _email(
                landlord_recipients(organisation),
                f"{prefix}: {job.title} ({job.property.name})",
                "maintenance/emails/new_request_for_landlord.txt",
                {"job": job, "url": landlord_url(job), "advice": EMERGENCY_ADVICE.get(job.urgent_issue, "")},
            )
    return job


def _set_status(job: MaintenanceRequest, new_status: str, when) -> None:
    job.status = new_status
    if new_status in DONE_STATUSES:
        job.resolved_at = job.resolved_at or when
    else:
        job.resolved_at = None


def add_update(job, author, body, internal=False, new_status=None, *, notify=True) -> MaintenanceUpdate:
    """Add an update to a request's timeline, optionally changing its status.

    Landlord users (``author`` with a membership of the request's organisation) may add internal notes
    and change the status; tenants may only comment on requests they can see. Public landlord updates
    are emailed to the tenant(s); tenant updates are emailed to the landlord. Internal notes are never
    emailed and never shown in the tenant portal.
    """
    body = (body or "").strip()
    new_status = new_status or None
    if new_status is not None and new_status not in Status.values:
        raise ValueError("Unknown status.")
    if new_status == job.status:
        new_status = None

    from_landlord = author is None or is_landlord_user(author, job.organisation)
    if author is not None and from_landlord:
        _require_editor(author, job.organisation)
    if not from_landlord:
        if internal or new_status:
            raise PermissionDenied("Only the landlord can add internal notes or change the status.")
        if not user_can_view_request(author, job):
            raise PermissionDenied("You can't update this request.")
    if not body and new_status is None:
        raise ValueError("Write an update or choose a new status.")

    now = timezone.now()
    with transaction.atomic():
        previous = job.status
        if new_status is not None:
            _set_status(job, new_status, now)
            job.save(update_fields=["status", "resolved_at", "updated_at"])
        else:
            job.save(update_fields=["updated_at"])
        update = MaintenanceUpdate.objects.create(
            request=job,
            author=author,
            author_name=_author_name(author, job, from_tenant=not from_landlord),
            is_from_tenant=not from_landlord,
            body=body,
            is_internal=bool(internal),
            status_change=new_status or "",
            previous_status=previous if new_status else "",
            created_at=now,
        )

    if notify and not update.is_internal:
        context = {"job": job, "update": update}
        if from_landlord:
            subject = f"Update: {job.title}"
            if update.status_change:
                subject = f"{job.get_status_display()}: {job.title}"
            _email(
                tenant_recipients(job),
                subject,
                "maintenance/emails/update_for_tenant.txt",
                {**context, "url": tenant_url(job)},
            )
        else:
            _email(
                landlord_recipients(job.organisation),
                f"Tenant update: {job.title} ({job.property.name})",
                "maintenance/emails/update_for_landlord.txt",
                {**context, "url": landlord_url(job)},
            )
    return update


def change_details(
    job,
    *,
    author,
    priority=None,
    assigned_to=None,
    category=None,
    urgent_issue=None,
    access_permission=None,
    shared_with_house=None,
) -> MaintenanceUpdate | None:
    """Landlord changes to a request. Each change is written to the timeline as an internal note.
    Pass only what changes (``None`` leaves a field alone; ``urgent_issue=""`` clears the emergency)."""
    _require_editor(author, job.organisation)
    changes, fields = [], []

    def label(choices, value):
        return dict(choices.choices).get(value, value) if value else "none"

    if priority is not None and priority != job.priority:
        if priority not in Priority.values:
            raise ValueError("Unknown priority.")
        changes.append(f"Priority changed from {label(Priority, job.priority)} to {label(Priority, priority)}.")
        job.priority, fields = priority, fields + ["priority"]
    if urgent_issue is not None and urgent_issue != job.urgent_issue:
        if urgent_issue and urgent_issue not in UrgentIssue.values:
            raise ValueError("Unknown emergency type.")
        if urgent_issue:
            changes.append(f"Marked as an emergency: {label(UrgentIssue, urgent_issue)}.")
        else:
            changes.append("No longer marked as an emergency.")
        job.urgent_issue, fields = urgent_issue, fields + ["urgent_issue"]
    if category is not None and category != job.category:
        if category not in Category.values:
            raise ValueError("Unknown category.")
        changes.append(f"Category changed to {label(Category, category)}.")
        job.category, fields = category, fields + ["category"]
    if assigned_to is not None:
        assigned_to = _clean_line(assigned_to, 200)
        if assigned_to != job.assigned_to:
            changes.append(
                f"Assigned to {assigned_to}." if assigned_to else f"No longer assigned to {job.assigned_to}."
            )
            job.assigned_to, fields = assigned_to, fields + ["assigned_to"]
    if access_permission is not None and bool(access_permission) != job.access_permission:
        changes.append(
            "Tenant allows entry when nobody is home." if access_permission else "Arrange a time before going in."
        )
        job.access_permission, fields = bool(access_permission), fields + ["access_permission"]
    if shared_with_house is not None and bool(shared_with_house) != job.shared_with_house:
        changes.append("Now shown to everyone in the house." if shared_with_house else "No longer shown to the house.")
        job.shared_with_house, fields = bool(shared_with_house), fields + ["shared_with_house"]
    if not changes:
        return None
    with transaction.atomic():
        job.save(update_fields=fields + ["updated_at"])
        return MaintenanceUpdate.objects.create(
            request=job, author=author, author_name=_author_name(author, job), body="\n".join(changes), is_internal=True
        )


def _author_name(author, job, *, from_tenant=False) -> str:
    """Name shown on the timeline. Never an email address: housemates can see public updates."""
    if author is None:
        return job.organisation.name
    name = author.get_full_name()
    if not name and from_tenant:
        profile = author.tenant_profiles.filter(organisation_id=job.organisation_id).first()
        name = profile.full_name if profile else "A tenant"
    return (name or job.organisation.name)[:200]


# --- What tenants can see ---------------------------------------------------------------------


def _member_visibility(member: TenancyMember) -> Q:
    """Requests this tenancy member may see (see the module docstring)."""
    lived_there = Q(created_at__date__lte=member.end_date) & (
        Q(resolved_at__isnull=True) | Q(resolved_at__date__gte=member.start_date)
    )
    for_them = Q(shared_with_house=True)
    if member.room_id:
        for_them |= Q(room_id=member.room_id)
    return Q(reported_by_tenant_id=member.tenant_id) | (lived_there & for_them)


def requests_for_member(member: TenancyMember):
    """Requests a tenant may see, newest first with open ones before resolved ones.

    Each request carries ``public_updates`` (a list, oldest first, internal notes excluded) and its
    photos. Never use ``request.updates`` in tenant-facing code: it includes internal notes.
    """
    tenancy = member.tenancy
    public_updates = Prefetch(
        "updates",
        queryset=MaintenanceUpdate.objects.filter(is_internal=False).order_by("created_at", "id"),
        to_attr="public_updates",
    )
    done_last = Case(When(status__in=DONE_STATUSES, then=Value(1)), default=Value(0), output_field=IntegerField())
    return (
        MaintenanceRequest.objects.filter(organisation_id=tenancy.organisation_id, property_id=tenancy.property_id)
        .filter(_member_visibility(member))
        .select_related("property", "room", "reported_by_tenant")
        .prefetch_related(public_updates, "photos")
        .annotate(done_last=done_last)
        .order_by("done_last", "-created_at", "-id")
    )


def request_for_member(member: TenancyMember, pk) -> MaintenanceRequest:
    """One request the tenant may see (with ``public_updates``), or ``Http404``."""
    return get_object_or_404(requests_for_member(member), pk=pk)


def user_can_view_request(user, job: MaintenanceRequest) -> bool:
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    if is_landlord_user(user, job.organisation):
        return True
    members = members_for_user(user).filter(
        tenancy__organisation_id=job.organisation_id, tenancy__property_id=job.property_id
    )
    return any(requests_for_member(m).filter(pk=job.pk).exists() for m in members)


# --- Landlord overview ------------------------------------------------------------------------


@dataclass
class StatusGroup:
    status: str
    label: str
    requests: list = field(default_factory=list)
    total: int = 0

    @property
    def truncated(self) -> bool:
        return self.total > len(self.requests)


@dataclass
class MaintenanceSummary:
    active: int = 0
    urgent: int = 0
    waiting: int = 0
    resolved_recently: int = 0  # in the last 30 days
    urgent_requests: list = field(default_factory=list)


def _urgent_first(qs):
    urgent_rank = Case(When(URGENT_Q, then=Value(0)), default=Value(1), output_field=IntegerField())
    priority_rank = Case(
        *[When(priority=p, then=Value(rank)) for p, rank in PRIORITY_RANK.items()],
        default=Value(9),
        output_field=IntegerField(),
    )
    return qs.annotate(urgent_rank=urgent_rank, priority_rank=priority_rank).order_by(
        "urgent_rank", "priority_rank", "created_at", "id"
    )


def filtered_requests(organisation, *, property=None, priority=None, query=""):
    qs = MaintenanceRequest.objects.filter(organisation=organisation)
    if property is not None:
        qs = qs.filter(property=property)
    if priority:
        qs = qs.filter(priority=priority)
    if query:
        qs = qs.filter(Q(title__icontains=query) | Q(description__icontains=query) | Q(assigned_to__icontains=query))
    return qs


def board(organisation, *, property=None, priority=None, status=None, query="", done_limit=10) -> list[StatusGroup]:
    """Requests grouped by status. Open work is listed urgent first, then by priority, oldest first;
    resolved and closed requests newest first (only the latest ``done_limit`` unless filtered)."""
    base = (
        filtered_requests(organisation, property=property, priority=priority, query=query)
        .select_related("property", "room", "reported_by_tenant")
        .annotate(photo_count=Count("photos", distinct=True))
    )
    groups = []
    for value, label in Status.choices:
        if status and value != status:
            continue
        qs = base.filter(status=value)
        if value in DONE_STATUSES:
            total = qs.count()
            ordered = qs.order_by("-resolved_at", "-created_at", "-id")
            rows = list(ordered if status else ordered[:done_limit])
        else:
            rows = list(_urgent_first(qs))
            total = len(rows)
        groups.append(StatusGroup(status=value, label=label, requests=rows, total=total))
    return groups


def summary(organisation, *, property=None, priority=None, query="") -> MaintenanceSummary:
    qs = filtered_requests(organisation, property=property, priority=priority, query=query)
    since = timezone.now() - timedelta(days=30)
    counts = qs.aggregate(
        active=Count("pk", filter=Q(status__in=ACTIVE_STATUSES)),
        urgent=Count("pk", filter=Q(status__in=ACTIVE_STATUSES) & URGENT_Q),
        waiting=Count("pk", filter=Q(status=Status.WAITING)),
        resolved_recently=Count("pk", filter=Q(status__in=DONE_STATUSES, resolved_at__gte=since)),
    )
    urgent = _urgent_first(qs.filter(URGENT_Q, status__in=ACTIVE_STATUSES).select_related("property", "room"))
    return MaintenanceSummary(**counts, urgent_requests=list(urgent[:5]))


# --- Email ------------------------------------------------------------------------------------


def _absolute(path: str) -> str:
    return f"{getattr(settings, 'SITE_URL', '').rstrip('/')}{path}"


def landlord_url(job) -> str:
    return _absolute(reverse("maintenance:detail", args=[job.pk]))


def tenant_url(job) -> str:
    """Link for tenants: the portal's request page if it exists, else the portal's maintenance page."""
    for name, args in (("portal:maintenance_detail", [job.pk]), ("portal:maintenance", [])):
        try:
            return _absolute(reverse(name, args=args))
        except NoReverseMatch:
            continue
    return _absolute("/")


def landlord_recipients(organisation) -> list[str]:
    """The business contact email, else the owners' and managers' own addresses."""
    if organisation.contact_email:
        return [organisation.contact_email]
    emails = (
        User.objects.filter(
            memberships__organisation=organisation,
            memberships__role__in=[Membership.Role.OWNER, Membership.Role.MANAGER],
            is_active=True,
        )
        .exclude(email="")
        .values_list("email", flat=True)
    )
    return sorted(set(emails))


def tenant_recipients(job, *, everyone=False) -> list[str]:
    """The tenant who reported it; with no reporter (or ``everyone=True``), the tenants it affects:
    everyone living in the house if it is shared with the house, else whoever has that room."""
    emails = set()
    if job.reported_by_tenant_id and job.reported_by_tenant.email:
        emails.add(job.reported_by_tenant.email)
    if everyone or not job.reported_by_tenant_id:
        for member in active_members(organisation=job.organisation, property=job.property):
            if job.shared_with_house or (job.room_id and member.room_id == job.room_id):
                if member.tenant.email:
                    emails.add(member.tenant.email)
    return sorted(emails)


def _email(recipients, subject, template, context) -> int:
    """Send one plain-text email per recipient (so tenants don't see each other's addresses).
    A mail outage is logged, never raised: the request or update is already saved."""
    if not recipients:
        return 0
    subject = _clean_line(subject, 180)
    body = render_to_string(template, {"site_url": getattr(settings, "SITE_URL", ""), **context})
    sent = 0
    for address in recipients:
        try:
            sent += send_mail(subject, body, None, [address])
        except Exception:  # noqa: BLE001
            logger.exception("Could not send maintenance email to %s", address)
    return sent
