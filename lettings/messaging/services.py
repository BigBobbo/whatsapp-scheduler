"""Messaging services: rendering, channel choice, queueing, sending, reminder rules and replies.

Views, management commands and other apps call these; keep the rules here, not in views.

How sending works
-----------------
- ``queue_message`` creates a ``Message``. Status ``queued`` means "send at the next pass"
  (a landlord pressed Send now, or an automatic reply); ``scheduled`` means "send at
  ``scheduled_for``" and is held back during quiet hours (``settings.MESSAGING_QUIET_HOURS``,
  Europe/Dublin).
- ``send_due_messages`` (run every minute by ``manage.py messaging_tick`` or
  ``messaging_worker``) sends whatever is due. Each message is claimed with a short lease first,
  so overlapping workers never send it twice. A WhatsApp message that fails is retried once; if
  it still fails, or can't go by WhatsApp at all (no opt-in, outside the 24-hour window without
  an approved template), an email copy is sent instead.
- ``run_reminder_rules`` creates automatic reminders. Rent reminders only target unpaid rent
  charges, and every reminder has a ``dedupe_key`` (rule + charge/tenant + date) so running it
  any number of times never messages anyone twice.

Other apps
----------
- Banking: call ``notify_payment_received(payment)`` when a bank payment is matched. It confirms
  receipt to the tenant and clears their "I've paid" notices.
- Portal: ``tenant_message_history(tenant)`` lists what a tenant was sent;
  ``record_consent(...)`` and ``opt_in_wording(org)`` record a WhatsApp opt-in from the portal.
"""

import logging
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.urls import NoReverseMatch, reverse
from django.utils import dateformat, timezone
from django.utils.text import Truncator

from core.utils import format_eur
from ledger.models import Charge
from ledger.services import arrears, member_balance, with_paid
from tenancies.models import Tenancy, TenancyMember, Tenant
from tenancies.services import active_members

from .channels import ChannelError, SmsChannel, TemporaryFailure, customer_service_window_open, get_channel
from .models import (
    Campaign,
    Channel,
    ConsentEvent,
    InboundMessage,
    Message,
    MessageTemplate,
    ReminderRule,
)
from .phone import normalise_phone
from .rendering import PLACEHOLDERS, placeholders_in, render_text, single_line

logger = logging.getLogger("messaging")

Status = Message.Status
PENDING = Message.PENDING

MAX_ATTEMPTS = 2  # the first try plus one retry
LEASE = timedelta(minutes=5)  # how long a worker may hold a message while sending it
INLINE_SEND_LIMIT = 25  # "Send now" sends this many straight away; the worker does the rest
# Meta's prices for business-initiated template messages to Irish (+353) numbers, Dec 2026 (EUR).
WHATSAPP_PRICES = {"utility": Decimal("0.0142"), "marketing": Decimal("0.049")}
CHANNEL_LABELS = {"whatsapp": "WhatsApp", "email": "email", "sms": "SMS", "console": "console"}


def _retry_delay() -> timedelta:
    return timedelta(minutes=getattr(settings, "MESSAGING_RETRY_DELAY_MINUTES", 5))


def _catch_up_days() -> int:
    return int(getattr(settings, "MESSAGING_RULE_CATCH_UP_DAYS", 2))


# --- Time helpers ------------------------------------------------------------------------------


def quiet_hours() -> tuple[int, int]:
    """(start hour, end hour) in Europe/Dublin; equal hours mean no quiet hours."""
    start, end = getattr(settings, "MESSAGING_QUIET_HOURS", (21, 9))
    return int(start) % 24, int(end) % 24


def quiet_hours_label() -> str:
    start, end = quiet_hours()
    return f"{start:02d}:00–{end:02d}:00"


def is_quiet_time(moment=None) -> bool:
    """True during quiet hours (default 21:00–09:00 Europe/Dublin)."""
    start, end = quiet_hours()
    if start == end:
        return False
    hour = timezone.localtime(moment or timezone.now()).hour
    if start > end:  # wraps midnight
        return hour >= start or hour < end
    return start <= hour < end


def quiet_hours_end(moment=None) -> datetime:
    """The next time quiet hours end (when held messages go out)."""
    local = timezone.localtime(moment or timezone.now())
    _, end = quiet_hours()
    candidate = local.replace(hour=end, minute=0, second=0, microsecond=0)
    if candidate <= local:
        candidate += timedelta(days=1)
    return candidate


def local_datetime(day: date, at) -> datetime:
    """An aware datetime for a wall-clock time in the project time zone."""
    return timezone.make_aware(datetime.combine(day, at))


def format_date(day, today=None) -> str:
    """Monday 1 December (with the year when it isn't this year)."""
    if not day:
        return ""
    text = dateformat.format(day, "l j F")
    if today is not None and day.year != today.year:
        text += f" {day.year}"
    return text


def portal_url(name="portal:home") -> str:
    try:
        path = reverse(name)
    except NoReverseMatch:
        path = "/my/"
    return f"{settings.SITE_URL}{path}"


# --- Templates and rendering -------------------------------------------------------------------


def available_templates(organisation, *, category=None):
    """Active templates a landlord can use: their own plus built-ins they haven't customised."""
    own_keys = (
        MessageTemplate.objects.filter(organisation=organisation, is_active=True)
        .exclude(key="")
        .values_list("key", flat=True)
    )
    qs = MessageTemplate.objects.filter(
        Q(organisation=organisation) | Q(organisation__isnull=True), is_active=True
    ).exclude(Q(organisation__isnull=True) & Q(key__in=list(own_keys)))
    if category:
        qs = qs.filter(category=category)
    return qs.order_by("name", "id")


def template_for_key(organisation, key):
    """The landlord's own version of a built-in template if they made one, else the built-in."""
    own = (
        MessageTemplate.objects.filter(organisation=organisation, key=key, is_active=True)
        .order_by("-updated_at")
        .first()
    )
    return own or MessageTemplate.objects.filter(organisation__isnull=True, key=key, is_active=True).first()


MARKETING_WORDS = ("offer", "discount", "deal", "promo", "% off", "sale", "special", "refer a friend", "book now")


def template_warnings(template) -> list[str]:
    """Plain-English warnings about a template's wording (not blocking)."""
    warnings = []
    text = f"{template.subject} {template.body}".lower()
    if template.category == MessageTemplate.Category.UTILITY:
        found = [w for w in MARKETING_WORDS if w in text]
        if found:
            warnings.append(
                f"This reads a bit like marketing (“{found[0]}”). Meta may re-categorise it as a "
                "marketing template, which costs more, and marketing must never be mixed into rent or "
                "bin reminders."
            )
    if template.category == MessageTemplate.Category.MARKETING:
        warnings.append(
            "Marketing messages need the tenant's separate agreement to marketing and can't be used for "
            "automatic reminders."
        )
    return warnings


def current_member(tenant, on=None):
    """The tenant's current tenancy membership, else their latest one (or None)."""
    on = on or timezone.localdate()
    member = active_members(organisation=tenant.organisation, on=on).filter(tenant=tenant).first()
    if member is not None:
        return member
    return (
        TenancyMember.objects.filter(tenant=tenant)
        .exclude(tenancy__status=Tenancy.Status.CANCELLED)
        .select_related("tenancy", "tenancy__property", "tenancy__organisation", "tenant", "room")
        .order_by("-tenancy__start_date")
        .first()
    )


@dataclass(frozen=True)
class Recipient:
    tenant: Tenant
    member: TenancyMember | None = None


def _split_recipient(recipient, as_of=None):
    if recipient is None:
        return None, None
    if isinstance(recipient, Recipient):
        return recipient.tenant, recipient.member
    if isinstance(recipient, TenancyMember):
        return recipient.tenant, recipient
    if isinstance(recipient, Tenant):
        return recipient, current_member(recipient, as_of)
    raise TypeError(f"Can't render for {recipient!r}")


def build_context(tenant=None, member=None, *, organisation=None, charge=None, extra=None, as_of=None, needed=None):
    """Placeholder values (all strings) for one recipient.

    ``charge`` fills ``amount_due``/``due_date`` from that charge; otherwise they come from the
    member's balance (what they owe now, else their next charge). ``needed`` (names used by the
    wording) skips the balance lookup when no money placeholder is used.
    """
    as_of = as_of or timezone.localdate()
    if member is not None and tenant is None:
        tenant = member.tenant
    if organisation is None:
        if member is not None:
            organisation = member.tenancy.organisation
        elif tenant is not None:
            organisation = tenant.organisation
    context = dict.fromkeys(PLACEHOLDERS, "")
    context["portal_url"] = portal_url()
    if tenant is not None:
        context["first_name"] = tenant.first_name
    if organisation is not None:
        context["landlord"] = organisation.name
        context["iban"] = organisation.iban_display
    if member is not None:
        context["property"] = member.tenancy.property.name
        context["payment_reference"] = member.payment_reference
    wants_money = needed is None or bool({"amount_due", "due_date"} & set(needed))
    if charge is not None:
        paid = getattr(charge, "paid", None)
        if paid is None:
            paid = charge.amount_paid
        outstanding = Decimal("0.00") if charge.is_waived else max(charge.amount - paid, Decimal("0.00"))
        context["amount_due"] = format_eur(outstanding)
        context["due_date"] = format_date(charge.due_date, as_of)
    elif member is not None and wants_money:
        balance = member_balance(member, as_of)
        amount = due = None
        if balance.outstanding > 0:
            amount, due = balance.outstanding, balance.oldest_unpaid_due
        elif balance.next_charge is not None:
            amount = balance.next_charge.amount - balance.next_charge.paid
            due = balance.next_charge.due_date
        context["amount_due"] = format_eur(amount) if amount else ""
        context["due_date"] = format_date(due, as_of)
    for key, value in (extra or {}).items():
        if str(key).isidentifier():
            context[str(key)] = "" if value is None else str(value)
    return context


@dataclass
class Rendered:
    subject: str
    body: str
    context: dict


def render_message(template_or_text, recipient=None, extra=None, *, subject="", charge=None, as_of=None,
                   organisation=None) -> Rendered:
    """Render subject and body for one recipient (a Tenant, TenancyMember or Recipient)."""
    as_of = as_of or timezone.localdate()
    if isinstance(template_or_text, MessageTemplate):
        body_source = template_or_text.body
        subject_source = subject or template_or_text.subject
        needed = template_or_text.parameter_names() if template_or_text.has_whatsapp_template else []
    else:
        body_source = str(template_or_text or "")
        subject_source = subject or ""
        needed = []
    tenant, member = _split_recipient(recipient, as_of)
    needed = needed + placeholders_in(body_source) + placeholders_in(subject_source)
    context = build_context(
        tenant, member, organisation=organisation, charge=charge, extra=extra, as_of=as_of, needed=needed
    )
    return Rendered(
        subject=single_line(render_text(subject_source, context))[:200],
        body=render_text(body_source, context).strip(),
        context=context,
    )


def render(template_or_text, recipient=None, extra=None, *, charge=None, as_of=None) -> str:
    """Render a template's body (or plain text with {placeholders}) for one tenant or member.

    Unknown placeholders render blank and nothing but plain names is ever looked up.
    """
    return render_message(template_or_text, recipient, extra, charge=charge, as_of=as_of).body


# --- Channel choice ----------------------------------------------------------------------------


@dataclass
class ChannelChoice:
    channel: str | None
    address: str = ""
    note: str = ""

    @property
    def ok(self) -> bool:
        return self.channel is not None


def _addresses(tenant) -> dict:
    phone = normalise_phone(tenant.phone)
    return {
        Channel.WHATSAPP: phone if (tenant.whatsapp_opt_in and phone) else "",
        Channel.EMAIL: (tenant.email or "").strip(),
        Channel.SMS: phone if (phone and SmsChannel().is_configured()) else "",
    }


def _why_not(tenant, channel) -> str:
    if channel == Channel.WHATSAPP:
        if not tenant.whatsapp_opt_in:
            return "Hasn't opted in to WhatsApp"
        return "No valid mobile number"
    if channel == Channel.EMAIL:
        return "No email address"
    return "SMS isn't set up" if not SmsChannel().is_configured() else "No valid mobile number"


def choose_channel(tenant, preference="preferred", *, exclude=()) -> ChannelChoice:
    """Pick how to reach a tenant, honouring WhatsApp opt-in.

    ``preference`` is "preferred"/"auto" (the tenant's own choice), "whatsapp", "email" or "sms".
    No WhatsApp without an opt-in: those tenants get email. Falls back to whatever channel works;
    ``channel`` is None when the tenant can't be reached at all.
    """
    available = _addresses(tenant)
    wanted = tenant.preferred_channel if preference in (None, "", "preferred", "auto") else preference
    if wanted not in available:
        wanted = Channel.EMAIL
    order = [wanted] + [c for c in (Channel.EMAIL, Channel.WHATSAPP, Channel.SMS) if c != wanted]
    for name in order:
        if name in exclude or not available[name]:
            continue
        note = "" if name == wanted else f"{_why_not(tenant, wanted)}, so by {CHANNEL_LABELS[name]}."
        return ChannelChoice(str(name), available[name], note)
    reasons = [_why_not(tenant, c).lower() for c in (Channel.EMAIL, Channel.WHATSAPP) if not available[c]]
    return ChannelChoice(None, "", f"Can't reach {tenant.full_name}: " + (" and ".join(reasons) or "no channel") + ".")


def whatsapp_deliverable(tenant, template=None, now=None) -> bool:
    """WhatsApp can carry it: an approved template, or the 24-hour window is open."""
    if template is not None and template.has_whatsapp_template:
        return True
    return customer_service_window_open(tenant, now)


def plan_channel(tenant, preference="preferred", *, template=None, now=None) -> ChannelChoice:
    """``choose_channel`` plus WhatsApp's content rule: free text (or wording that isn't an
    approved template) only goes by WhatsApp inside the 24-hour window; otherwise email."""
    choice = choose_channel(tenant, preference)
    if choice.channel == Channel.WHATSAPP and not whatsapp_deliverable(tenant, template, now):
        reason = "WhatsApp only allows free text within 24 hours of their last message"
        alternative = choose_channel(tenant, preference, exclude={Channel.WHATSAPP})
        if alternative.ok:
            alternative.note = f"{reason}, so by {CHANNEL_LABELS[alternative.channel]}."
            return alternative
        return ChannelChoice(None, "", f"{reason}, and there's no email address for {tenant.full_name}.")
    return choice


# --- Queueing ----------------------------------------------------------------------------------


def _queue(organisation, tenant, *, member=None, template=None, body="", subject="", channel="preferred",
           scheduled_for=None, status=None, created_by=None, campaign=None, rule=None, charge=None,
           in_reply_to=None, dedupe_key=None, extra=None, note="", now=None) -> tuple[Message, bool]:
    now = now or timezone.now()
    if tenant.organisation_id != organisation.pk:
        raise ValueError("This tenant belongs to another organisation.")
    if member is not None and (member.tenancy.organisation_id != organisation.pk or member.tenant_id != tenant.pk):
        raise ValueError("This tenancy doesn't belong to this tenant.")
    if dedupe_key:
        existing = Message.objects.filter(dedupe_key=dedupe_key).first()
        if existing is not None:
            return existing, False
    as_of = timezone.localdate(now)
    if member is None:
        member = current_member(tenant, as_of)
    body = (body or "").strip()
    use_template = template if (template is not None and not body) else None
    if use_template is None and not body:
        raise ValueError("A message needs a template or some text.")
    rendered = render_message(
        use_template or body, Recipient(tenant, member), extra,
        subject=subject, charge=charge, as_of=as_of, organisation=organisation,
    )
    if in_reply_to is not None:
        choice = ChannelChoice(Channel.WHATSAPP, in_reply_to.from_phone)
    elif channel == Channel.CONSOLE:
        choice = ChannelChoice(Channel.CONSOLE, "")
    else:
        choice = plan_channel(tenant, channel, template=use_template, now=now)
    scheduled_for = scheduled_for or now
    if status is None:
        status = Status.SCHEDULED if scheduled_for > now else Status.QUEUED
    fields = {
        "organisation": organisation,
        "tenant": tenant,
        "member": member,
        "channel": choice.channel or Channel.EMAIL,
        "template": use_template,
        "subject": rendered.subject,
        "body": rendered.body,
        "context": rendered.context,
        "recipient": choice.address,
        "status": status,
        "scheduled_for": scheduled_for,
        "campaign": campaign,
        "rule": rule,
        "charge": charge,
        "in_reply_to": in_reply_to,
        "dedupe_key": dedupe_key or None,
        "created_by": created_by,
        "created_at": now,
        "note": (note or choice.note)[:255],
    }
    if not choice.ok:
        fields.update(status=Status.FAILED, failed_at=now, error=choice.note, note="")
    try:
        with transaction.atomic():
            message = Message.objects.create(**fields)
    except IntegrityError:
        if dedupe_key:
            return Message.objects.get(dedupe_key=dedupe_key), False
        raise
    return message, True


def queue_message(organisation, tenant, **kwargs) -> Message:
    """Create a message for one tenant (rendered now) and return it.

    Keyword arguments: ``member``, ``template`` or ``body`` (free text with {placeholders}; when
    both are given the free text wins), ``subject``, ``channel`` ("preferred", "whatsapp", "email",
    "sms"), ``scheduled_for``/``status`` (default: queued now, or scheduled if in the future),
    ``created_by``, ``campaign``, ``rule``, ``charge``, ``extra`` (more placeholder values),
    ``dedupe_key`` (an existing message with the same key is returned instead), ``now``.
    A tenant who can't be reached gets a ``failed`` message explaining why.
    """
    message, _ = _queue(organisation, tenant, **kwargs)
    return message


def schedule_message(organisation, tenant, scheduled_for, **kwargs) -> Message:
    """``queue_message`` for a set time; held during quiet hours."""
    kwargs.setdefault("status", Status.SCHEDULED)
    return queue_message(organisation, tenant, scheduled_for=scheduled_for, **kwargs)


# --- Audiences ---------------------------------------------------------------------------------

AUDIENCE_TENANT = "tenant"
AUDIENCE_PROPERTY = "property"
AUDIENCE_ALL = "all"
AUDIENCE_ARREARS = "arrears"
AUDIENCE_CHOICES = [
    (AUDIENCE_TENANT, "One tenant"),
    (AUDIENCE_PROPERTY, "Everyone in a house"),
    (AUDIENCE_ALL, "All current tenants"),
    (AUDIENCE_ARREARS, "Tenants who owe rent"),
]


def _unique_by_tenant(members) -> list[Recipient]:
    seen, result = set(), []
    for member in members:
        if member.tenant_id in seen:
            continue
        seen.add(member.tenant_id)
        result.append(Recipient(member.tenant, member))
    return result


def audience_recipients(organisation, audience, *, tenant=None, member=None, property=None, on=None):
    """Who a message goes to: one tenant, a house, all current tenants, or tenants in arrears."""
    on = on or timezone.localdate()
    if audience == AUDIENCE_TENANT:
        if tenant is None or tenant.organisation_id != organisation.pk:
            raise ValueError("Choose one of your tenants.")
        if member is None or member.tenant_id != tenant.pk:
            member = current_member(tenant, on)
        return [Recipient(tenant, member)]
    if audience == AUDIENCE_PROPERTY:
        if property is None or property.organisation_id != organisation.pk:
            raise ValueError("Choose one of your houses.")
        members = active_members(organisation=organisation, property=property, on=on).order_by(
            "room__sort_order", "tenant__first_name", "tenant__last_name"
        )
        return _unique_by_tenant(members)
    if audience == AUDIENCE_ALL:
        members = active_members(organisation=organisation, on=on).order_by(
            "tenancy__property__name", "room__sort_order", "tenant__first_name"
        )
        return _unique_by_tenant(members)
    if audience == AUDIENCE_ARREARS:
        return _unique_by_tenant(row.member for row in arrears(organisation, as_of=on))
    raise ValueError(f"Unknown audience: {audience!r}")


def describe_audience(audience, *, tenant=None, property=None, count=None) -> str:
    if audience == AUDIENCE_TENANT and tenant is not None:
        return tenant.full_name
    label = {
        AUDIENCE_PROPERTY: f"Everyone at {property.name}" if property is not None else "Everyone in a house",
        AUDIENCE_ALL: "All current tenants",
        AUDIENCE_ARREARS: "Tenants who owe rent",
    }.get(audience, "Tenants")
    if count is not None:
        label += f" ({count} tenant{'' if count == 1 else 's'})"
    return label


def send_to_audience(organisation, recipients, *, template=None, body="", subject="", channel="preferred",
                     scheduled_for=None, created_by=None, audience_label="", now=None) -> list[Message]:
    """Queue (or schedule) one message per recipient. Several recipients share a Campaign."""
    now = now or timezone.now()
    if not recipients:
        return []
    status = Status.SCHEDULED if scheduled_for is not None and scheduled_for > now else Status.QUEUED
    with transaction.atomic():
        campaign = None
        if len(recipients) > 1:
            name = template.name if (template is not None and not body.strip()) else (
                single_line(subject) or Truncator(single_line(body)).chars(60)
            )
            campaign = Campaign.objects.create(
                organisation=organisation, name=name[:200] or "Message", audience=audience_label[:255],
                created_by=created_by, created_at=now,
            )
        return [
            queue_message(
                organisation, r.tenant, member=r.member, template=template, body=body, subject=subject,
                channel=channel, scheduled_for=scheduled_for or now, status=status, created_by=created_by,
                campaign=campaign, now=now,
            )
            for r in recipients
        ]


@dataclass
class Preview:
    recipients: list
    subject: str = ""
    body: str = ""
    first: Recipient | None = None
    channel_counts: dict = field(default_factory=dict)
    unreachable: list = field(default_factory=list)  # [(tenant, reason)]
    fallbacks: list = field(default_factory=list)  # [(tenant, note)]
    notes: list = field(default_factory=list)
    whatsapp_cost: Decimal | None = None

    @property
    def count(self) -> int:
        return len(self.recipients)


def build_preview(organisation, recipients, *, template=None, body="", subject="", channel="preferred",
                  send_at=None, now=None) -> Preview:
    """What would happen if this were sent: wording for the first recipient, channels, warnings."""
    now = now or timezone.now()
    body = (body or "").strip()
    use_template = template if (template is not None and not body) else None
    preview = Preview(recipients=list(recipients))
    if recipients and (use_template or body):
        rendered = render_message(use_template or body, recipients[0], subject=subject,
                                  organisation=organisation, as_of=timezone.localdate(now))
        preview.first, preview.subject, preview.body = recipients[0], rendered.subject, rendered.body
    counts = Counter()
    billable = 0
    for recipient in recipients:
        choice = plan_channel(recipient.tenant, channel, template=use_template, now=now)
        if not choice.ok:
            preview.unreachable.append((recipient.tenant, choice.note))
            continue
        counts[CHANNEL_LABELS.get(choice.channel, choice.channel)] += 1
        if choice.note:
            preview.fallbacks.append((recipient.tenant, choice.note))
        if choice.channel == Channel.WHATSAPP and not customer_service_window_open(recipient.tenant, now):
            billable += 1
    preview.channel_counts = dict(counts)
    if billable and use_template is not None:
        preview.whatsapp_cost = (WHATSAPP_PRICES.get(use_template.category, WHATSAPP_PRICES["utility"])
                                 * billable).quantize(Decimal("0.01"))
    if template is not None and body:
        preview.notes.append(
            "You've written your own wording, so the template isn't used. WhatsApp only carries free text "
            "to tenants who've messaged you in the last 24 hours; everyone else gets it by email."
        )
    if use_template is not None and use_template.category == MessageTemplate.Category.MARKETING:
        preview.notes.append(
            "This is a marketing template. Only send it to tenants who agreed to marketing, and never "
            "mix it into rent or bin reminders."
        )
    when = send_at or now
    if is_quiet_time(when):
        if send_at is None:
            preview.notes.append(
                f"It's quiet hours ({quiet_hours_label()}). You can still send now, or schedule it for "
                f"{timezone.localtime(quiet_hours_end(now)):%H:%M}."
            )
        else:
            preview.notes.append(
                f"That's within quiet hours ({quiet_hours_label()}), so it will be held until "
                f"{timezone.localtime(quiet_hours_end(when)):%H:%M}."
            )
    return preview


# --- Sending -----------------------------------------------------------------------------------


def _claim(message, now) -> bool:
    """Take a short lease on a pending message so only one worker sends it."""
    claimed = (
        Message.objects.filter(pk=message.pk, status__in=PENDING)
        .filter(Q(locked_until__isnull=True) | Q(locked_until__lte=now))
        .update(locked_until=now + LEASE, attempts=F("attempts") + 1)
    )
    return claimed == 1


STALE_AFTER = timedelta(hours=24)  # automatic reminders later than this are dropped, not sent


def _reminder_no_longer_needed(message, now) -> str:
    """Reason to cancel an automatic reminder at send time ("" to go ahead)."""
    if message.rule_id is None:
        return ""
    if not message.rule.is_active:
        return "Not sent: the automatic reminder was switched off first."
    if message.charge_id is not None:
        charge = with_paid(Charge.objects.filter(pk=message.charge_id)).first()
        if charge is None or charge.is_waived or charge.paid >= charge.amount:
            return "Not sent: the rent was paid before the reminder went out."
        if message.rule.kind == ReminderRule.Kind.RENT_DUE_BEFORE and charge.due_date < timezone.localdate(now):
            return "Not sent: the due date passed before it could go out."
    if now - message.scheduled_for > STALE_AFTER:
        return "Not sent: it would have arrived more than a day late."
    return ""


def send_message(message, now=None) -> str:
    """Send one pending message now (if nobody else is). Returns the message's new status."""
    now = now or timezone.now()
    if not _claim(message, now):
        message.refresh_from_db()
        return message.status
    message = Message.objects.select_related(
        "tenant", "organisation", "template", "rule", "in_reply_to", "member"
    ).get(pk=message.pk)
    reason = _reminder_no_longer_needed(message, now)
    if reason:
        message.status, message.error, message.locked_until = Status.CANCELLED, reason, None
        message.save(update_fields=["status", "error", "locked_until", "updated_at"])
        return message.status
    try:
        channel = get_channel(message.channel)
        message.recipient = channel.recipient_for(message)
        provider_id = channel.send(message, now=now)
    except ChannelError as exc:
        return _handle_failure(message, exc, now)
    except Exception as exc:  # a bug, not a provider error: log it and treat it as temporary
        logger.exception("Unexpected error sending message %s", message.pk)
        return _handle_failure(message, TemporaryFailure(f"Unexpected error: {exc.__class__.__name__}"), now)
    message.status = Status.SENT
    message.sent_at = now
    message.provider_message_id = provider_id[:128]
    message.error = ""
    message.locked_until = None
    message.save(update_fields=[
        "status", "sent_at", "provider_message_id", "recipient", "error", "locked_until", "updated_at"
    ])
    return message.status


def _handle_failure(message, exc, now) -> str:
    was = message.status
    message.error = str(exc)[:1000]
    message.locked_until = None
    if exc.retryable and message.attempts < MAX_ATTEMPTS:
        message.scheduled_for = now + _retry_delay()
        message.save(update_fields=["error", "locked_until", "scheduled_for", "recipient", "updated_at"])
        return message.status
    message.status = Status.FAILED
    message.failed_at = now
    message.save(update_fields=["status", "failed_at", "error", "locked_until", "recipient", "updated_at"])
    if message.channel in (Channel.WHATSAPP, Channel.SMS):
        fallback = create_email_fallback(message, now=now, inherit_status=was)
        if fallback is not None and fallback.status in PENDING and not (
            fallback.status == Status.SCHEDULED and is_quiet_time(now)
        ):
            send_message(fallback, now=now)
    return Status.FAILED


def create_email_fallback(message, *, now=None, inherit_status=None):
    """Queue an email copy of a failed WhatsApp/SMS message (once). Returns it, or None.

    ``inherit_status`` is the failed message's pending status: a queued ("send now") message's
    copy goes straight out; a scheduled one's waits for quiet hours to end.
    """
    now = now or timezone.now()
    if message.fallback_for_id is not None or message.channel == Channel.EMAIL:
        return None
    existing = message.fallbacks.first()
    if existing is not None:
        return existing
    address = (message.tenant.email or "").strip()
    if not address:
        logger.info("No email fallback for message %s: no email address", message.pk)
        return None
    template = message.template
    subject = message.subject or (template.subject if template else "") or f"A message from {message.organisation.name}"
    return Message.objects.create(
        organisation=message.organisation,
        tenant=message.tenant,
        member=message.member,
        channel=Channel.EMAIL,
        template=template,
        subject=render_text(subject, message.context)[:200] if "{" in subject else subject[:200],
        body=message.body,
        context=message.context,
        recipient=address,
        status=Status.QUEUED if inherit_status == Status.QUEUED else Status.SCHEDULED,
        scheduled_for=now,
        campaign=message.campaign,
        rule=message.rule,
        charge=message.charge,
        fallback_for=message,
        created_by=message.created_by,
        created_at=now,
        note=f"Sent by email because WhatsApp failed: {message.error}"[:255] if message.error else "Sent by email instead.",
    )


def cancel_message(message, reason="") -> bool:
    """Cancel a message that hasn't gone yet. Returns False if it's too late."""
    updated = Message.objects.filter(pk=message.pk, status__in=PENDING).filter(
        Q(locked_until__isnull=True) | Q(locked_until__lte=timezone.now())
    ).update(status=Status.CANCELLED, error=(reason or "Cancelled.")[:1000], updated_at=timezone.now())
    message.refresh_from_db()
    return updated == 1


def outcome_counts(messages) -> Counter:
    """Current statuses of these messages, counting a failed WhatsApp message whose email copy
    went out by its copy's status."""
    ids = [m.pk for m in messages]
    copies = dict(Message.objects.filter(fallback_for_id__in=ids).values_list("fallback_for_id", "status"))
    return Counter(
        copies.get(pk, status) if status == Status.FAILED else status
        for pk, status in Message.objects.filter(pk__in=ids).values_list("pk", "status")
    )


def dispatch(messages, now=None) -> Counter:
    """Send these messages straight away (small "Send now" batches); the worker sends the rest."""
    now = now or timezone.now()
    outcomes = Counter()
    for message in list(messages)[:INLINE_SEND_LIMIT]:
        if message.status in PENDING and message.scheduled_for <= now:
            outcomes[send_message(message, now=now)] += 1
    return outcomes


@dataclass
class SendSummary:
    sent: int = 0
    failed: int = 0
    retrying: int = 0
    cancelled: int = 0
    held: int = 0

    def __str__(self):
        return (f"{self.sent} sent, {self.failed} failed, {self.retrying} to retry, "
                f"{self.cancelled} cancelled, {self.held} held for quiet hours")


def send_due_messages(now=None, *, limit=200) -> SendSummary:
    """Send everything that's due. Scheduled messages wait during quiet hours; queued ones don't."""
    now = now or timezone.now()
    summary = SendSummary()
    due = Message.objects.filter(status__in=PENDING, scheduled_for__lte=now).filter(
        Q(locked_until__isnull=True) | Q(locked_until__lte=now)
    )
    if is_quiet_time(now):
        summary.held = due.filter(status=Status.SCHEDULED).count()
        due = due.filter(status=Status.QUEUED)
    for message in list(due.order_by("scheduled_for", "id")[:limit]):
        outcome = send_message(message, now=now)
        if outcome == Status.SENT:
            summary.sent += 1
        elif outcome == Status.FAILED:
            summary.failed += 1
        elif outcome == Status.CANCELLED:
            summary.cancelled += 1
        elif outcome in PENDING:
            summary.retrying += 1
    return summary


# --- Reminder rules ----------------------------------------------------------------------------


def unpaid_rent_charges(organisation, *, due_date, property=None, statuses=(Tenancy.Status.ACTIVE,)):
    """Rent charges due on ``due_date`` that aren't fully paid (or waived)."""
    qs = Charge.objects.filter(
        organisation=organisation, kind=Charge.Kind.RENT, is_waived=False, due_date=due_date,
        tenancy__status__in=statuses,
    )
    if property is not None:
        qs = qs.filter(tenancy__property=property)
    qs = with_paid(qs).select_related("member", "member__tenant", "member__tenancy", "member__tenancy__property")
    return [charge for charge in qs.order_by("id") if charge.paid < charge.amount]


def rule_occurrences(rule, now) -> list[date]:
    """The dates whose send time has passed and should be (re)checked now.

    Rent rules look back a couple of days so a reminder missed while the worker was down still
    goes out (dedupe keys stop repeats). Weekly and one-off rules only run on the day itself.
    """
    local = timezone.localtime(now)
    today = local.date()

    def passed(day):
        return local_datetime(day, rule.send_time) <= now

    if rule.kind in ReminderRule.RENT_KINDS:
        days = [today - timedelta(days=n) for n in range(_catch_up_days(), -1, -1)]
        return [day for day in days if passed(day)]
    if rule.kind == ReminderRule.Kind.WEEKLY:
        return [today] if rule.weekday == today.weekday() and passed(today) else []
    if rule.kind == ReminderRule.Kind.ONE_OFF:
        return [today] if rule.send_on == today and passed(today) else []
    return []


def rule_targets(rule, occurrence: date, as_of: date):
    """(Recipient, charge or None) pairs a rule messages for one occurrence date."""
    organisation = rule.organisation
    if rule.kind == ReminderRule.Kind.RENT_DUE_BEFORE:
        due = occurrence + timedelta(days=rule.days_offset)
        if due < as_of:
            return []  # already overdue: an overdue rule covers it, not a "due soon" one
        charges = unpaid_rent_charges(organisation, due_date=due, property=rule.property)
        return [(Recipient(c.member.tenant, c.member), c) for c in charges]
    if rule.kind == ReminderRule.Kind.RENT_OVERDUE:
        due = occurrence - timedelta(days=rule.days_offset)
        charges = unpaid_rent_charges(
            organisation, due_date=due, property=rule.property,
            statuses=(Tenancy.Status.ACTIVE, Tenancy.Status.ENDED),
        )
        return [(Recipient(c.member.tenant, c.member), c) for c in charges]
    audience = AUDIENCE_PROPERTY if rule.property_id else AUDIENCE_ALL
    recipients = audience_recipients(organisation, audience, property=rule.property, on=occurrence)
    return [(r, None) for r in recipients]


def rule_dedupe_key(rule, occurrence: date, *, charge=None, tenant=None) -> str:
    if charge is not None:
        return f"rule:{rule.pk}:charge:{charge.pk}:{occurrence.isoformat()}"
    return f"rule:{rule.pk}:tenant:{tenant.pk}:{occurrence.isoformat()}"


def run_rule(rule, now=None) -> list[Message]:
    """Create this rule's due messages (idempotent). Returns the messages created this time."""
    now = now or timezone.now()
    as_of = timezone.localdate(now)
    created = []
    if rule.template.category != MessageTemplate.Category.UTILITY:
        logger.warning("Reminder rule %s skipped: automatic reminders can't use marketing templates", rule.pk)
        return created
    for occurrence in rule_occurrences(rule, now):
        # A reminder created late (worker was down) is due now, not back at its usual time.
        send_at = max(local_datetime(occurrence, rule.send_time), now)
        targets = [
            (recipient, charge, rule_dedupe_key(rule, occurrence, charge=charge, tenant=recipient.tenant))
            for recipient, charge in rule_targets(rule, occurrence, as_of)
        ]
        # One query for "already done" instead of one per tenant (this runs every minute).
        done = set(
            Message.objects.filter(dedupe_key__in=[key for _, _, key in targets]).values_list("dedupe_key", flat=True)
        )
        for recipient, charge, key in targets:
            if key in done:
                continue
            message, was_created = _queue(
                rule.organisation, recipient.tenant, member=recipient.member, template=rule.template,
                channel=rule.channel, scheduled_for=send_at, status=Status.SCHEDULED, rule=rule,
                charge=charge, now=now, dedupe_key=key,
            )
            if was_created:
                created.append(message)
    ReminderRule.objects.filter(pk=rule.pk).update(last_run_at=now)
    rule.last_run_at = now
    return created


@dataclass
class RuleRunSummary:
    rules: int = 0
    created: int = 0
    unreachable: int = 0
    errors: int = 0

    def __str__(self):
        return (f"{self.rules} rules checked, {self.created} messages created "
                f"({self.unreachable} tenants unreachable), {self.errors} errors")


def run_reminder_rules(now=None, *, organisation=None) -> RuleRunSummary:
    """Run every active rule once (safe to call every minute)."""
    now = now or timezone.now()
    summary = RuleRunSummary()
    rules = ReminderRule.objects.filter(is_active=True).select_related("organisation", "template", "property")
    if organisation is not None:
        rules = rules.filter(organisation=organisation)
    for rule in rules:
        summary.rules += 1
        try:
            with transaction.atomic():
                created = run_rule(rule, now)
        except Exception:
            logger.exception("Reminder rule %s failed", rule.pk)
            summary.errors += 1
            continue
        summary.created += len(created)
        summary.unreachable += sum(1 for m in created if m.status == Status.FAILED)
    return summary


def tick(now=None, *, rules=True, send=True):
    """One messaging pass: run reminder rules, then send what's due."""
    now = now or timezone.now()
    rule_summary = run_reminder_rules(now) if rules else None
    send_summary = send_due_messages(now) if send else None
    return rule_summary, send_summary


def _plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def describe_rule(rule) -> str:
    """Plain English, e.g. 'WhatsApp each tenant 3 days before rent is due, at 10:00'."""
    verb = {"whatsapp": "WhatsApp", "email": "Email"}.get(rule.channel, "Message")
    at = rule.send_time.strftime("%H:%M") if rule.send_time else "10:00"
    house = f" at {rule.property.name}" if rule.property_id else ""
    if rule.kind == ReminderRule.Kind.RENT_DUE_BEFORE:
        when = "on the day rent is due" if rule.days_offset == 0 else f"{_plural(rule.days_offset, 'day')} before rent is due"
        return f"{verb} each tenant{house} {when}, at {at}"
    if rule.kind == ReminderRule.Kind.RENT_OVERDUE:
        when = "on the day it was due" if rule.days_offset == 0 else f"{_plural(rule.days_offset, 'day')} after it was due"
        return f"{verb} each tenant{house} whose rent is still unpaid {when}, at {at}"
    who = f"everyone at {rule.property.name}" if rule.property_id else "all current tenants"
    if rule.kind == ReminderRule.Kind.WEEKLY:
        day = ReminderRule.Weekday(rule.weekday).label if rule.weekday is not None else "week"
        return f"{verb} {who} every {day} at {at}"
    on = format_date(rule.send_on) if rule.send_on else "a date to be set"
    return f"{verb} {who} once, on {on} at {at}"


def next_run_at(rule, now=None):
    """When the rule next checks for people to message (None if it never will)."""
    now = now or timezone.now()
    if not rule.is_active:
        return None
    today = timezone.localdate(now)
    if rule.kind == ReminderRule.Kind.ONE_OFF:
        if rule.send_on is None:
            return None
        at = local_datetime(rule.send_on, rule.send_time)
        return at if at > now else None
    for offset in range(0, 8):
        day = today + timedelta(days=offset)
        if rule.kind == ReminderRule.Kind.WEEKLY and day.weekday() != rule.weekday:
            continue
        at = local_datetime(day, rule.send_time)
        if at > now:
            return at
    return None


# --- Consent -----------------------------------------------------------------------------------

CONSENT_SOURCES = [
    ("Application or lease form", "Application or lease form"),
    ("Tenant portal", "Tenant portal"),
    ("In person", "In person"),
    ("By email", "By email"),
    ("Replied on WhatsApp", "Replied on WhatsApp"),
    ("Other", "Other"),
]


def opt_in_wording(organisation) -> str:
    """The consent wording a tenant agrees to. It names the business, as WhatsApp requires."""
    return (
        f"I agree to get messages about my tenancy from {organisation.name} on WhatsApp, including rent "
        "reminders and house notices. I can opt out at any time by replying STOP."
    )


@transaction.atomic
def record_consent(tenant, *, opted_in, source, note="", user=None, now=None, wording=None) -> ConsentEvent:
    """Record a WhatsApp opt-in or opt-out: updates the tenant and keeps an audit trail."""
    now = now or timezone.now()
    tenant.whatsapp_opt_in = bool(opted_in)
    tenant.whatsapp_opt_in_at = now
    tenant.whatsapp_opt_in_source = (source if opted_in else f"Opted out: {source}")[:100]
    tenant.save(update_fields=["whatsapp_opt_in", "whatsapp_opt_in_at", "whatsapp_opt_in_source"])
    if wording is None:
        wording = opt_in_wording(tenant.organisation) if opted_in else ""
    return ConsentEvent.objects.create(
        organisation=tenant.organisation, tenant=tenant, channel=Channel.WHATSAPP, opted_in=bool(opted_in),
        source=source[:100], note=(note or "")[:255], wording=wording, recorded_by=user, created_at=now,
    )


# --- Inbound messages and status updates -------------------------------------------------------

STOP_WORDS = {"STOP", "STOPALL", "STOP ALL", "UNSUBSCRIBE", "OPT OUT", "OPTOUT", "OPT-OUT"}
START_WORDS = {"START", "SUBSCRIBE", "OPT IN", "OPTIN", "OPT-IN", "UNSTOP"}
PAID_WORDS = {"PAID", "I PAID", "IVE PAID", "I HAVE PAID", "JUST PAID", "ALL PAID", "PAID IT", "IVE PAID IT"}
PAID_REPLY = "Thanks, we'll confirm once it shows in the bank."


def _keyword(text) -> str:
    cleaned = (text or "").upper().replace("’", "'").replace("'", "")
    cleaned = "".join(ch for ch in cleaned if ch.isalnum() or ch in " -")
    return " ".join(cleaned.split())


def detect_intent(body="", button_payload="") -> str:
    payload = (button_payload or "").strip().upper()
    if payload == "I_PAID":
        return InboundMessage.Intent.PAID
    if payload == "REPORT_PROBLEM":
        return InboundMessage.Intent.PROBLEM
    word = _keyword(body)
    if word in STOP_WORDS:
        return InboundMessage.Intent.STOP
    if word in START_WORDS:
        return InboundMessage.Intent.START
    if word in PAID_WORDS:
        return InboundMessage.Intent.PAID
    return InboundMessage.Intent.NONE


def tenants_with_phone(phone) -> list:
    """Every tenant (any organisation) whose mobile normalises to this E.164 number."""
    if not phone:
        return []
    return [t for t in Tenant.objects.exclude(phone="").iterator() if normalise_phone(t.phone) == phone]


def match_tenant(*, phone="", bsuid="", context_message=None):
    """Find the tenant behind an inbound WhatsApp message (across all organisations).

    One business number serves every landlord, so: the message they replied to wins; then a
    known business-scoped user id; then the phone number, preferring whoever we last messaged
    on it, then a tenant with a current tenancy.
    """
    if context_message is not None:
        return context_message.tenant
    if bsuid:
        inbound = (
            InboundMessage.objects.filter(bsuid=bsuid, tenant__isnull=False)
            .select_related("tenant").order_by("-received_at").first()
        )
        if inbound is not None:
            return inbound.tenant
        sent = Message.objects.filter(recipient_bsuid=bsuid).select_related("tenant").order_by("-created_at").first()
        if sent is not None:
            return sent.tenant
    if phone:
        recent = (
            Message.objects.filter(channel=Channel.WHATSAPP, recipient=phone)
            .select_related("tenant").order_by("-created_at")[:5]
        )
        for sent in recent:
            if normalise_phone(sent.tenant.phone) == phone:
                return sent.tenant
        candidates = tenants_with_phone(phone)
        if candidates:
            current = set(
                active_members(on=timezone.localdate()).filter(tenant__in=candidates).values_list("tenant_id", flat=True)
            )
            candidates.sort(key=lambda t: (t.pk in current, t.created_at), reverse=True)
            return candidates[0]
    return None


def queue_reply(inbound, text, now=None):
    """An automatic WhatsApp reply to a tenant who just messaged us (inside the 24h window)."""
    now = now or timezone.now()
    if inbound.tenant is None:
        return None
    return Message.objects.create(
        organisation=inbound.tenant.organisation,
        tenant=inbound.tenant,
        member=current_member(inbound.tenant, timezone.localdate(now)),
        channel=Channel.WHATSAPP,
        body=text,
        context={},
        recipient=inbound.from_phone,
        status=Status.QUEUED,
        scheduled_for=now,
        in_reply_to=inbound,
        created_at=now,
        note="Automatic reply",
    )


def _mark_handled(inbound, now, user=None):
    inbound.handled, inbound.handled_at, inbound.handled_by = True, now, user
    inbound.save(update_fields=["handled", "handled_at", "handled_by"])


def handle_inbound(inbound, now=None):
    """Act on a tenant's message: STOP/START, "I've paid", "Report a problem". Returns the reply."""
    now = now or timezone.now()
    tenant = inbound.tenant
    if tenant is None:
        return None
    business = tenant.organisation.name
    intent = inbound.intent
    if intent == InboundMessage.Intent.STOP:
        # Every landlord sends from the same business number, so STOP applies to every tenant
        # record with this phone number, not just the one we matched.
        affected = {tenant.pk: tenant}
        for other in tenants_with_phone(inbound.from_phone):
            affected.setdefault(other.pk, other)
        for person in affected.values():
            if person.whatsapp_opt_in:
                record_consent(person, opted_in=False, source="Replied STOP on WhatsApp", now=now)
        _mark_handled(inbound, now)
        return queue_reply(
            inbound,
            f"You've been unsubscribed from WhatsApp messages from {business}. We'll email you anything "
            "important about your tenancy. Reply START to subscribe again.",
            now,
        )
    if intent == InboundMessage.Intent.START:
        if not tenant.whatsapp_opt_in:
            record_consent(
                tenant, opted_in=True, source="Replied on WhatsApp", now=now,
                note=f"Replied “{single_line(inbound.body)[:60]}” to the WhatsApp number.",
            )
        _mark_handled(inbound, now)
        return queue_reply(
            inbound,
            f"Thanks, you're subscribed to WhatsApp messages from {business} about your tenancy. "
            "Reply STOP at any time to opt out.",
            now,
        )
    if intent == InboundMessage.Intent.PAID:
        return queue_reply(inbound, PAID_REPLY, now)
    if intent == InboundMessage.Intent.PROBLEM:
        return queue_reply(
            inbound,
            "Sorry to hear that. Please tell us what's wrong in the tenant portal so we can sort it out: "
            f"{portal_url('portal:maintenance')}",
            now,
        )
    return None


def record_inbound(*, wa_message_id, from_phone="", bsuid="", profile_name="", message_type="text", body="",
                   button_payload="", context_provider_id="", received_at=None, now=None):
    """Store an inbound WhatsApp message (idempotent on its id) and act on it.

    Returns ``(inbound, created)``. A repeated webhook delivery returns the stored row and does
    nothing else, so tenants never get two replies.
    """
    now = now or timezone.now()
    existing = InboundMessage.objects.filter(wa_message_id=wa_message_id).first()
    if existing is not None:
        return existing, False
    context_message = None
    if context_provider_id:
        context_message = (
            Message.objects.filter(provider_message_id=context_provider_id, channel=Channel.WHATSAPP)
            .select_related("tenant").first()
        )
    tenant = match_tenant(phone=from_phone, bsuid=bsuid, context_message=context_message)
    try:
        with transaction.atomic():
            inbound = InboundMessage.objects.create(
                organisation=tenant.organisation if tenant else None,
                tenant=tenant,
                channel=Channel.WHATSAPP,
                from_phone=from_phone[:32],
                bsuid=bsuid[:128],
                profile_name=profile_name[:200],
                wa_message_id=wa_message_id[:128],
                message_type=message_type[:30],
                body=body,
                button_payload=button_payload[:256],
                context_message=context_message,
                intent=detect_intent(body, button_payload),
                received_at=received_at or now,
            )
    except IntegrityError:
        return InboundMessage.objects.get(wa_message_id=wa_message_id), False
    # Acting on it is separate: if that fails, the message is still kept for the landlord to see.
    try:
        with transaction.atomic():
            handle_inbound(inbound, now)
    except Exception:
        logger.exception("Couldn't act on inbound WhatsApp message %s", inbound.pk)
    return inbound, True


STATUS_RANK = {Status.SENT: 1, Status.DELIVERED: 2, Status.READ: 3}


def apply_status_update(provider_message_id, status, *, at=None, errors=None, bsuid="", now=None):
    """Apply a WhatsApp delivery status (sent/delivered/read/failed). Returns the message or None.

    Webhooks can arrive out of order, so a status never moves backwards. A failure queues an
    email copy instead.
    """
    now = now or timezone.now()
    at = at or now
    message = Message.objects.filter(provider_message_id=provider_message_id, channel=Channel.WHATSAPP).first()
    if message is None:
        return None
    fields = set()
    if bsuid and message.recipient_bsuid != bsuid:
        message.recipient_bsuid = bsuid[:128]
        fields.add("recipient_bsuid")
    if status in STATUS_RANK:
        # Fill in any missing timestamps (a "read" can arrive before its "delivered").
        stamps = {"sent_at": 1, "delivered_at": 2, "read_at": 3}
        for name, rank in stamps.items():
            if STATUS_RANK[status] >= rank and getattr(message, name) is None:
                setattr(message, name, at)
                fields.add(name)
        if message.status != Status.CANCELLED and STATUS_RANK[status] > STATUS_RANK.get(message.status, 0):
            message.status = status
            fields.add("status")
    elif status == Status.FAILED and message.status not in (Status.DELIVERED, Status.READ, Status.FAILED):
        details = "; ".join(
            single_line((e.get("error_data") or {}).get("details") or e.get("message") or e.get("title") or "")
            + (f" (code {e.get('code')})" if e.get("code") else "")
            for e in (errors or []) if isinstance(e, dict)
        )
        message.status, message.failed_at = Status.FAILED, at
        message.error = (f"WhatsApp couldn't deliver it: {details}" if details else "WhatsApp couldn't deliver it.")[:1000]
        fields.update({"status", "failed_at", "error"})
        message.save(update_fields=sorted(fields | {"updated_at"}))
        create_email_fallback(message, now=now, inherit_status=Status.SCHEDULED)
        return message
    if fields:
        message.save(update_fields=sorted(fields | {"updated_at"}))
    return message


# --- Notices, payments, history ----------------------------------------------------------------


def paid_notices(organisation):
    """Open "tenant says they've paid" notices, newest first."""
    return (
        InboundMessage.objects.filter(organisation=organisation, intent=InboundMessage.Intent.PAID, handled=False)
        .select_related("tenant", "context_message", "context_message__charge")
        .order_by("-received_at")
    )


def mark_inbound_handled(inbound, user=None, now=None):
    _mark_handled(inbound, now or timezone.now(), user)
    return inbound


def resolve_paid_notices(tenant, *, user=None, now=None) -> int:
    """Close a tenant's open "I've paid" notices (e.g. once the payment shows in the bank)."""
    return InboundMessage.objects.filter(
        tenant=tenant, intent=InboundMessage.Intent.PAID, handled=False
    ).update(handled=True, handled_at=now or timezone.now(), handled_by=user)


def notify_payment_received(payment, *, channel="preferred", now=None):
    """Thank a tenant for a payment that has landed (call when a bank payment is matched).

    Clears their "I've paid" notices and schedules a "payment received" message (held during
    quiet hours, sent once per payment). Returns the message, or None if there's no tenant.
    """
    now = now or timezone.now()
    if payment.member_id is None:
        return None
    member = payment.member
    tenant = member.tenant
    resolve_paid_notices(tenant, now=now)
    template = template_for_key(payment.organisation, "payment_received")
    if template is None:
        return None
    return queue_message(
        payment.organisation, tenant, member=member, template=template, channel=channel,
        extra={"amount_paid": format_eur(payment.amount)}, dedupe_key=f"payment:{payment.pk}",
        scheduled_for=now, status=Status.SCHEDULED, now=now,
    )


def tenant_message_history(tenant, limit=50):
    """Messages actually sent to a tenant, newest first (for the tenant portal)."""
    return (
        Message.objects.filter(tenant=tenant, organisation=tenant.organisation)
        .exclude(status__in=[*PENDING, Status.CANCELLED])
        .order_by("-created_at")[:limit]
    )


def message_stats(organisation, now=None) -> dict:
    now = now or timezone.now()
    local = timezone.localtime(now)
    month_start = local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    messages = Message.objects.filter(organisation=organisation)
    sent_this_month = messages.filter(sent_at__gte=month_start)
    whatsapp = sent_this_month.filter(channel=Channel.WHATSAPP)
    whatsapp_count = whatsapp.count()
    delivered = whatsapp.filter(Q(delivered_at__isnull=False) | Q(read_at__isnull=False)).count()
    members = active_members(organisation=organisation, on=local.date())
    return {
        "sent_this_month": sent_this_month.count(),
        "whatsapp_this_month": whatsapp_count,
        "delivered_rate": round(delivered * 100 / whatsapp_count) if whatsapp_count else None,
        "read_this_month": whatsapp.filter(read_at__isnull=False).count(),
        "pending": messages.filter(status__in=PENDING).count(),
        "failed_recent": messages.filter(status=Status.FAILED, failed_at__gte=now - timedelta(days=30)).count(),
        "current_tenants": members.order_by().values("tenant").distinct().count(),
        "opted_in": members.filter(tenant__whatsapp_opt_in=True).order_by().values("tenant").distinct().count(),
    }


def message_timeline(message) -> list[dict]:
    """Delivery timeline events for the message page, oldest first."""
    events = []
    if message.rule_id:
        origin = f"Automatic reminder: {describe_rule(message.rule)}"
    elif message.in_reply_to_id:
        origin = "Automatic reply to the tenant's WhatsApp message"
    elif message.fallback_for_id:
        origin = "Email copy of a WhatsApp message that couldn't be delivered"
    elif message.created_by_id:
        origin = f"By {message.created_by}"
    else:
        origin = ""
    events.append({"label": "Created", "at": message.created_at, "detail": origin, "state": "done"})
    if message.is_pending:
        held = message.status == Status.SCHEDULED and is_quiet_time(message.scheduled_for)
        detail = f"Held until {timezone.localtime(quiet_hours_end(message.scheduled_for)):%H:%M} (quiet hours)" if held else ""
        if message.error:
            detail = f"Will retry. Last error: {message.error}"
        label = "Scheduled for" if message.status == Status.SCHEDULED else "Queued to send"
        events.append({"label": label, "at": message.scheduled_for, "detail": detail, "state": "pending"})
    if message.sent_at:
        to = f" to {message.recipient}" if message.recipient else ""
        events.append({"label": "Sent", "at": message.sent_at,
                       "detail": f"By {message.get_channel_display()}{to}", "state": "done"})
    if message.delivered_at:
        events.append({"label": "Delivered", "at": message.delivered_at, "detail": "", "state": "done"})
    if message.read_at:
        events.append({"label": "Read", "at": message.read_at, "detail": "", "state": "done"})
    if message.failed_at:
        events.append({"label": "Failed", "at": message.failed_at, "detail": message.error, "state": "bad"})
    if message.status == Status.CANCELLED:
        events.append({"label": "Cancelled", "at": message.updated_at, "detail": message.error, "state": "muted"})
    for fallback in message.fallbacks.all():
        events.append({"label": "Sent by email instead", "at": fallback.created_at,
                       "detail": fallback.get_status_display(), "state": "done", "message": fallback})
    events.sort(key=lambda e: e["at"] or message.created_at)
    return events
