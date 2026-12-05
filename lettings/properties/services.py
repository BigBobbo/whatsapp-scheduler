"""Property services: occupancy, rent roll, grouping tenancies, and archiving safely.

Views stay thin and call these. "Now" is always ``core.utils.today()`` unless ``on`` is given.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

from django.db import transaction
from django.db.models import Count, Q

from core.utils import money, today
from tenancies.models import Tenancy, TenancyMember
from tenancies.services import active_members, display_status, monthly_equivalent, tenancy_timing

from .models import Property, Room

ZERO = Decimal("0.00")


class PropertyInUse(ValueError):
    """The property (or room) has history, so it is archived rather than deleted."""


@dataclass
class PropertySummary:
    property: Property
    rooms: int
    occupants: list = field(default_factory=list)  # TenancyMembers living there on the day
    current: list = field(default_factory=list)  # active tenancies covering the day
    next: Tenancy | None = None  # the next tenancy to start (draft, awaiting signature or active)

    @property
    def occupied(self) -> int:
        return len(self.occupants)

    @property
    def occupancy_percent(self) -> int:
        if not self.rooms:
            return 0
        return min(round(self.occupied * 100 / self.rooms), 100)

    @property
    def rent_roll(self) -> Decimal:
        """Monthly rent from the people living there now (custom instalment plans excluded)."""
        return money(
            sum(
                (
                    monthly_equivalent(m.rent_share, m.tenancy.rent_frequency)
                    for m in self.occupants
                    if m.tenancy.rent_frequency != Tenancy.Frequency.CUSTOM
                ),
                start=ZERO,
            )
        )

    @property
    def lease_summary(self) -> str:
        """"Joint lease" or "3 room leases" for the current tenancies."""
        if not self.current:
            return ""
        if len(self.current) == 1:
            return self.current[0].get_kind_display()
        return f"{len(self.current)} room leases"


def property_summaries(organisation, *, on=None, archived=False) -> list[PropertySummary]:
    """One summary per property, in three queries whatever the number of properties."""
    on = on or today()
    properties = list(
        Property.objects.filter(organisation=organisation, is_active=not archived)
        .annotate(room_count=Count("rooms", filter=Q(rooms__is_active=True)))
        .order_by("name")
    )
    summaries = {p.pk: PropertySummary(property=p, rooms=p.room_count) for p in properties}
    if not summaries:
        return []
    for member in active_members(organisation=organisation, on=on).filter(tenancy__property_id__in=summaries):
        summaries[member.tenancy.property_id].occupants.append(member)
    tenancies = (
        Tenancy.objects.filter(organisation=organisation, property_id__in=summaries, end_date__gte=on)
        .exclude(status__in=[Tenancy.Status.CANCELLED, Tenancy.Status.ENDED])
        .order_by("start_date", "pk")
    )
    for tenancy in tenancies:
        summary = summaries[tenancy.property_id]
        if tenancy.status == Tenancy.Status.ACTIVE and tenancy.start_date <= on:
            summary.current.append(tenancy)
        elif summary.next is None:
            summary.next = tenancy
    return list(summaries.values())


def portfolio_totals(summaries) -> dict:
    rooms = sum(s.rooms for s in summaries)
    occupied = sum(s.occupied for s in summaries)
    return {
        "properties": len(summaries),
        "rooms": rooms,
        "occupied": occupied,
        "vacant": sum(max(s.rooms - s.occupied, 0) for s in summaries),
        "rent_roll": money(sum((s.rent_roll for s in summaries), start=ZERO)),
    }


@dataclass
class RoomOccupancy:
    room: Room
    occupants: list = field(default_factory=list)  # living there now
    upcoming: list = field(default_factory=list)  # due to move in later (any live tenancy)


def room_occupancy(prop, on=None):
    """Active rooms with who lives in each today and who is due next.

    Returns ``(rooms, unassigned)`` where ``unassigned`` are current occupants with no room set.
    """
    on = on or today()
    rooms = {r.pk: RoomOccupancy(room=r) for r in prop.rooms.filter(is_active=True).order_by("sort_order", "name")}
    unassigned = []
    current = list(active_members(property=prop, on=on).order_by("tenant__last_name"))
    current_ids = {m.pk for m in current}
    for member in current:
        if member.room_id in rooms:
            rooms[member.room_id].occupants.append(member)
        else:
            unassigned.append(member)
    later = (
        TenancyMember.objects.filter(tenancy__property=prop, room_id__in=rooms)
        .exclude(tenancy__status__in=[Tenancy.Status.CANCELLED, Tenancy.Status.ENDED])
        .exclude(pk__in=current_ids)
        .select_related("tenant", "tenancy")
    )
    for member in later:
        if member.start_date > on:
            rooms[member.room_id].upcoming.append(member)
    for occupancy in rooms.values():
        occupancy.upcoming.sort(key=lambda m: m.start_date)
    return list(rooms.values()), unassigned


def tenancies_by_timing(prop, on=None) -> dict:
    """The property's tenancies grouped as current / upcoming / past / cancelled."""
    on = on or today()
    groups = {"current": [], "upcoming": [], "past": [], "cancelled": []}
    tenancies = (
        prop.tenancies.prefetch_related("members__tenant").order_by("-start_date", "-pk")
    )
    for tenancy in tenancies:
        tenancy.badge_status = display_status(tenancy, on)
        groups[tenancy_timing(tenancy, on)].append(tenancy)
    groups["upcoming"].sort(key=lambda t: t.start_date)
    return groups


# --- Archiving and deleting ---------------------------------------------------------------------


def _has_related_rows(instance, skip=()) -> bool:
    """True if any other model (in any app) points at ``instance``."""
    for rel in instance._meta.related_objects:
        if rel.related_model in skip:
            continue
        if rel.related_model._base_manager.filter(**{rel.field.name: instance}).exists():
            return True
    return False


def has_history(prop) -> bool:
    """Tenancies, bills, documents... anything linked to the property or its rooms."""
    if _has_related_rows(prop, skip=(Room,)):
        return True
    return any(_has_related_rows(room) for room in prop.rooms.all())


def live_tenancies(prop, on=None):
    """Tenancies that haven't finished: drafts, awaiting signature, and active ones not yet ended."""
    return prop.tenancies.filter(
        status__in=[Tenancy.Status.DRAFT, Tenancy.Status.AWAITING_SIGNATURE, Tenancy.Status.ACTIVE],
        end_date__gte=on or today(),
    )


def archive_property(prop):
    """Hide a property from day-to-day lists, keeping its history. Live tenancies must finish first."""
    if live_tenancies(prop).exists():
        raise PropertyInUse(f"{prop.name} has current or upcoming tenancies. End or cancel them before archiving.")
    prop.is_active = False
    prop.save(update_fields=["is_active"])
    return prop


def restore_property(prop):
    prop.is_active = True
    prop.save(update_fields=["is_active"])
    return prop


@transaction.atomic
def delete_property(prop):
    """Delete a property that has never been used. Anything with history must be archived."""
    if has_history(prop):
        raise PropertyInUse(f"{prop.name} has tenancies or other records, so it can only be archived.")
    prop.delete()


def remove_room(room) -> str:
    """Delete a room, or archive it if any tenancy (or other record) refers to it.

    Returns "deleted" or "archived".
    """
    if _has_related_rows(room):
        room.is_active = False
        room.save(update_fields=["is_active"])
        return "archived"
    room.delete()
    return "deleted"


def restore_room(room):
    if Room.objects.filter(property=room.property, name__iexact=room.name, is_active=True).exclude(pk=room.pk).exists():
        raise PropertyInUse(f"There's already a room called {room.name}. Rename it first.")
    room.is_active = True
    room.save(update_fields=["is_active"])
    return room


@transaction.atomic
def save_rooms(prop, rooms_in_order, removed) -> dict:
    """Save a property's rooms from the rooms form: ``rooms_in_order`` (unsaved or changed Room
    objects, in the order they should appear) and ``removed`` (existing rooms to take away).

    Returns counts: {"saved", "deleted", "archived"}.
    """
    result = {"saved": 0, "deleted": 0, "archived": 0}
    for room in removed:
        result[remove_room(room)] += 1
    # Renamed rooms get a temporary name first, so swapping two names can't break the unique constraint.
    existing = [room for room in rooms_in_order if room.pk]
    stored = dict(Room.objects.filter(pk__in=[r.pk for r in existing]).values_list("pk", "name"))
    for room in existing:
        if stored.get(room.pk) != room.name:
            Room.objects.filter(pk=room.pk).update(name=f"~renaming {room.pk}~")
    for position, room in enumerate(rooms_in_order):
        room.property = prop
        room.sort_order = position
        room.save()
        result["saved"] += 1
    return result
