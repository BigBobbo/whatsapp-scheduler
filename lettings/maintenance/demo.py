"""Demo maintenance requests for the demo organisation: an urgent heating fault in progress, a
resolved blocked shower with its back-and-forth, and a damp problem waiting on a contractor.
Safe to run more than once. No emails are sent.

    from maintenance import demo
    demo.seed(organisation)
"""

from datetime import timedelta

from django.utils import timezone

from accounts.models import Membership
from tenancies.services import active_members

from . import services
from .models import MaintenanceRequest, MaintenanceUpdate

Category = MaintenanceRequest.Category
Status = MaintenanceRequest.Status


def seed(organisation) -> int:
    """Create the demo requests that don't exist yet. Returns how many were created."""
    houses = list(organisation.properties.order_by("name"))
    if not houses:
        return 0
    by_name = {house.name: house for house in houses}
    college = by_name.get("14 College Road", houses[0])
    distillery = by_name.get("7 Distillery Lane", houses[1] if len(houses) > 1 else houses[0])
    landlord = _landlord(organisation)
    now = timezone.now()
    created = 0

    tenants = {m.tenant.first_name: m for m in active_members(organisation=organisation, property=college)}
    first = next(iter(tenants.values()), None)
    aoife = tenants.get("Aoife", first)
    cian = tenants.get("Cian", first)

    title = "No heating or hot water"
    if not _exists(organisation, college, title):
        job = services.create_request(
            organisation=organisation,
            property=college,
            title=title,
            description=(
                "The boiler stopped working last night and all the radiators are cold. The display shows "
                "fault F28. There's no hot water for showers either."
            ),
            category=Category.HEATING,
            reported_by_tenant=aoife.tenant if aoife else None,
            access_permission=True,
            notify=False,
        )
        _at(job, now - timedelta(hours=20))
        update = services.add_update(
            job,
            landlord,
            "Thanks for letting me know. Murphy Heating will be with you tomorrow between 9 and 11am. There are "
            "two oil-filled heaters in the shed you can use in the meantime.",
            new_status=Status.IN_PROGRESS,
            notify=False,
        )
        _at(update, now - timedelta(hours=19))
        _at(_assign(job, landlord, "Murphy Heating · 087 555 0142"), now - timedelta(hours=19))
        note = services.add_update(
            job,
            landlord,
            "Engineer thinks it's the ignition lead or the gas valve. Quoted €180 plus parts: approved.",
            internal=True,
            notify=False,
        )
        _at(note, now - timedelta(hours=18, minutes=30))
        created += 1

    title = "Shower drain blocked in the main bathroom"
    if not _exists(organisation, college, title):
        start = now - timedelta(days=12)
        job = services.create_request(
            organisation=organisation,
            property=college,
            title=title,
            description="The shower tray fills up after a couple of minutes and takes ages to drain.",
            category=Category.PLUMBING,
            priority=MaintenanceRequest.Priority.NORMAL,
            urgent_issue="",
            reported_by_tenant=cian.tenant if cian else None,
            notify=False,
        )
        _at(job, start)
        update = services.add_update(
            job,
            landlord,
            "I'll call over on Thursday evening with a drain snake. If that doesn't sort it I'll book a plumber.",
            new_status=Status.IN_PROGRESS,
            notify=False,
        )
        _at(update, start + timedelta(hours=2))
        if cian is not None:
            reply = MaintenanceUpdate.objects.create(
                request=job,
                author=cian.tenant.user,
                author_name=cian.tenant.full_name,
                is_from_tenant=True,
                body="Thursday is grand, someone will be in after 6.",
            )
            _at(reply, start + timedelta(hours=3))
        update = services.add_update(
            job,
            landlord,
            "Cleared a big blockage and fitted a drain guard. It's draining properly now.",
            new_status=Status.RESOLVED,
            notify=False,
        )
        _at(update, start + timedelta(days=2, hours=9))
        MaintenanceRequest.objects.filter(pk=job.pk).update(resolved_at=start + timedelta(days=2, hours=9))
        created += 1

    title = "Black mould on the bedroom wall"
    if not _exists(organisation, distillery, title):
        start = now - timedelta(days=5)
        members = list(active_members(organisation=organisation, property=distillery))
        reporter = members[1] if len(members) > 1 else (members[0] if members else None)
        job = services.create_request(
            organisation=organisation,
            property=distillery,
            room=reporter.room if reporter else None,
            title=title,
            description="Mould is spreading on the outside wall behind the wardrobe and the room smells damp.",
            category=Category.DAMP_MOULD,
            priority=MaintenanceRequest.Priority.HIGH,
            urgent_issue="",
            reported_by_tenant=reporter.tenant if reporter else None,
            shared_with_house=False,
            notify=False,
        )
        _at(job, start)
        update = services.add_update(
            job,
            landlord,
            "I've dropped in a dehumidifier. Corrib Roofing are checking the gutter and the wall on the 12th; "
            "the wall will be treated and repainted after that.",
            new_status=Status.WAITING,
            notify=False,
        )
        _at(update, start + timedelta(days=1))
        _at(_assign(job, landlord, "Corrib Roofing & Gutters · 091 555 0177"), start + timedelta(days=1, minutes=5))
        created += 1
    return created


def _landlord(organisation):
    membership = (
        Membership.objects.filter(organisation=organisation)
        .exclude(role=Membership.Role.VIEWER)
        .select_related("user")
        .order_by("created_at")
        .first()
    )
    return membership.user if membership else None


def _exists(organisation, house, title) -> bool:
    return MaintenanceRequest.objects.filter(organisation=organisation, property=house, title=title).exists()


def _assign(job, landlord, contractor):
    if landlord is None:
        MaintenanceRequest.objects.filter(pk=job.pk).update(assigned_to=contractor)
        return None
    return services.change_details(job, author=landlord, assigned_to=contractor)


def _at(obj, when):
    """Backdate a demo row so the timeline reads naturally."""
    if obj is None:
        return
    type(obj).objects.filter(pk=obj.pk).update(created_at=when)
