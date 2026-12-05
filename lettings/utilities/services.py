"""Utility bill services: who shares a bill, splitting it to the cent, recharging it through the
ledger, and tenant-safe helpers for the portal.

Rules (keep them here, not in views):
- The people who share a bill are the tenants who lived in the house during the bill period, by
  the same rules as ``tenancies.services.active_members`` (active tenancy, move-in/move-out dates),
  extended to tenancies that have since *ended*: final bills often arrive after students leave.
- ``equal`` splits between everyone who lived there at any point in the period; ``by_days``
  weights each tenant by their days in the house. Either way the cents add up exactly.
- Recharging is at cost (CRU rules): shares can never add up to more than the bill. A ``custom``
  split may add up to less (the landlord covers the rest); ``landlord_pays`` bills are never
  recharged.
- Recharging is idempotent, and can only be undone while nobody has paid anything towards it.
"""

import hashlib
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, F, Q, Window
from django.db.models.functions import RowNumber
from django.urls import reverse
from django.utils import timezone

from core.utils import (
    ZERO,
    daterange_overlap,
    days_inclusive,
    format_eur,
    money,
    split_amount,
    today,
)
from ledger.models import Charge
from ledger.services import add_charge, with_paid
from tenancies.models import Tenancy, TenancyMember

from .models import MeterReading, UtilityBill, UtilityShare, format_period

SOURCE_TYPE = "utilities.utilitybill"
# Tenancies whose tenants can be liable for a bill period: current ones and ones that have ended.
LIABLE_STATUSES = [Tenancy.Status.ACTIVE, Tenancy.Status.ENDED]

Method = UtilityBill.SplitMethod
Status = UtilityBill.Status


def _copy_back(target, source):
    """Services lock and update a fresh copy of a row; mirror the result onto the caller's instance
    so it isn't left stale (and can't undo the change if the caller saves it later)."""
    if target is not source:
        for field in source._meta.concrete_fields:
            setattr(target, field.attname, getattr(source, field.attname))
    return target


# --- Who lived there --------------------------------------------------------------------------


@dataclass(frozen=True)
class Occupant:
    member: TenancyMember
    start: date  # first day in the house within the period
    end: date  # last day in the house within the period (inclusive)
    days: int


def occupants(property, start: date, end: date, organisation=None) -> list[Occupant]:
    """Tenants who lived in ``property`` at any point between ``start`` and ``end`` (inclusive).

    A member is in the house on day d exactly when ``active_members(property=..., on=d)`` would
    return them (tenancy dates and move-in/move-out dates), except that ended tenancies count too.
    One query, whatever the length of the period.
    """
    qs = TenancyMember.objects.filter(
        tenancy__property=property,
        tenancy__status__in=LIABLE_STATUSES,
        tenancy__start_date__lte=end,
        tenancy__end_date__gte=start,
    )
    qs = qs.filter(Q(move_in_date__isnull=True) | Q(move_in_date__lte=end))
    qs = qs.filter(Q(move_out_date__isnull=True) | Q(move_out_date__gte=start))
    if organisation is not None:
        qs = qs.filter(tenancy__organisation=organisation)
    qs = qs.select_related("tenancy", "tenancy__property", "tenant", "room").order_by(
        "tenancy__start_date", "room__sort_order", "tenant__last_name", "tenant__first_name", "pk"
    )
    rows = []
    for member in qs:
        tenancy = member.tenancy
        in_house_from = max(tenancy.start_date, member.move_in_date or tenancy.start_date)
        in_house_to = min(tenancy.end_date, member.move_out_date or tenancy.end_date)
        overlap = daterange_overlap(in_house_from, in_house_to, start, end)
        if overlap is not None:
            rows.append(Occupant(member, overlap[0], overlap[1], days_inclusive(*overlap)))
    return rows


def bill_occupants(bill: UtilityBill) -> list[Occupant]:
    return occupants(bill.property, bill.period_start, bill.period_end, organisation=bill.organisation)


# --- Splitting --------------------------------------------------------------------------------


def split_by_weights(total, weights: list[int]) -> list[Decimal]:
    """Split ``total`` in proportion to ``weights`` so the cents add up exactly.

    Largest-remainder method in whole cents: everyone gets the floor of their exact share, and the
    cents left over go to the largest remainders (ties: bigger weight, then list order).
    """
    if not weights:
        return []
    weight_sum = sum(weights)
    if weight_sum <= 0:
        return split_amount(total, len(weights))
    total_cents = int(money(total) * 100)
    cents = [total_cents * w // weight_sum for w in weights]
    remainders = [total_cents * w % weight_sum for w in weights]
    leftover = total_cents - sum(cents)
    order = sorted(range(len(weights)), key=lambda i: (-remainders[i], -weights[i], i))
    for i in order[:leftover]:
        cents[i] += 1
    return [money(Decimal(c) / 100) for c in cents]


@dataclass(frozen=True)
class SplitLine:
    member: TenancyMember
    amount: Decimal
    days: int
    start: date
    end: date


def split_lines(bill: UtilityBill) -> list[SplitLine]:
    """The proposed split with each tenant's days in the house (for previews)."""
    if bill.split_method == Method.LANDLORD_PAYS:
        return []
    people = bill_occupants(bill)
    if not people:
        return []
    if bill.split_method == Method.BY_DAYS:
        amounts = split_by_weights(bill.amount, [o.days for o in people])
    elif bill.split_method == Method.CUSTOM and bill.pk and bill.shares.exists():
        saved = {s.member_id: s.amount for s in bill.shares.all()}
        amounts = [saved.get(o.member.pk, ZERO) for o in people]
    else:
        amounts = split_amount(bill.amount, len(people))
    return [SplitLine(o.member, amount, o.days, o.start, o.end) for o, amount in zip(people, amounts, strict=True)]


def compute_split(bill: UtilityBill) -> list[tuple[TenancyMember, Decimal]]:
    """``[(member, amount), ...]`` for the bill's split method (empty if the landlord pays).

    ``custom`` bills use the amounts saved with ``save_custom_split`` (equal shares until then).
    """
    return [(line.member, line.amount) for line in split_lines(bill)]


def split_token(bill: UtilityBill, shares) -> str:
    """A short fingerprint of a previewed split, so a confirm can tell if anything changed since."""
    parts = [str(bill.amount), str(bill.period_start), str(bill.period_end), bill.split_method]
    parts += [f"{member.pk}:{money(amount)}" for member, amount in shares]
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:20]


def _clean_shares(bill: UtilityBill, shares) -> list[tuple[TenancyMember, Decimal]]:
    """Validate proposed shares against the bill. Returns fresh member objects with clean amounts."""
    eligible = {o.member.pk: o for o in bill_occupants(bill)}
    cleaned, seen = [], set()
    for member, amount in shares:
        pk = getattr(member, "pk", None)
        if pk not in eligible:
            raise ValidationError(
                f"{member} didn't live in {bill.property.name} during this bill period, so they can't share it."
            )
        if pk in seen:
            raise ValidationError(f"{member} appears twice in the split.")
        seen.add(pk)
        try:
            value = money(amount)
        except Exception as exc:
            raise ValidationError(f"{amount!r} isn't a valid amount.") from exc
        if value < 0:
            raise ValidationError("Shares can't be negative.")
        cleaned.append((eligible[pk].member, value))
    total = sum((a for _, a in cleaned), start=ZERO)
    if total <= 0:
        raise ValidationError("There's nothing to recharge: every share is zero.")
    if total > bill.amount:
        raise ValidationError(
            f"The shares add up to {format_eur(total)} but the bill is {format_eur(bill.amount)}. "
            "You can only recharge utilities at cost (CRU rules)."
        )
    if bill.split_method in (Method.EQUAL, Method.BY_DAYS) and total != bill.amount:
        raise ValidationError(
            f"The shares add up to {format_eur(total)} but the bill is {format_eur(bill.amount)}. "
            "Use custom amounts if you're covering part of it."
        )
    return cleaned


@transaction.atomic
def save_custom_split(bill: UtilityBill, shares) -> list[UtilityShare]:
    """Save custom amounts on a draft bill without recharging (the landlord can come back to it)."""
    bill = UtilityBill.objects.select_for_update().get(pk=bill.pk)
    if bill.status != Status.DRAFT or bill.split_method != Method.CUSTOM:
        raise ValidationError("Custom amounts can only be saved on a draft bill set to custom amounts.")
    eligible = {o.member.pk: o for o in bill_occupants(bill)}
    keep = []
    for member, amount in shares:
        if member.pk not in eligible:
            raise ValidationError(f"{member} didn't live in {bill.property.name} during this bill period.")
        value = money(amount)
        if value < 0:
            raise ValidationError("Shares can't be negative.")
        share, _ = UtilityShare.objects.update_or_create(
            bill=bill, member=eligible[member.pk].member, defaults={"amount": value, "days": eligible[member.pk].days}
        )
        keep.append(share.pk)
    total = sum((s.amount for s in UtilityShare.objects.filter(pk__in=keep)), start=ZERO)
    if total > bill.amount:
        raise ValidationError(
            f"The shares add up to {format_eur(total)} but the bill is {format_eur(bill.amount)}. "
            "You can only recharge utilities at cost (CRU rules)."
        )
    bill.shares.exclude(pk__in=keep).filter(charge__isnull=True).delete()
    return list(bill.shares.select_related("member__tenant", "member__room"))


# --- Recharging -------------------------------------------------------------------------------


def charge_description(bill: UtilityBill) -> str:
    """e.g. 'Electricity 1 Oct–30 Nov (Electric Ireland)'."""
    text = f"{bill.get_kind_display()} {format_period(bill.period_start, bill.period_end)}"
    if bill.supplier:
        text += f" ({bill.supplier})"
    return text[:200]


def bill_charges(bill: UtilityBill):
    """Every ledger charge raised for a bill (linked through a share or tagged with its source)."""
    return Charge.objects.filter(
        Q(utility_share__bill=bill) | Q(source_type=SOURCE_TYPE, source_id=str(bill.pk)),
        organisation_id=bill.organisation_id,
    ).distinct()


@transaction.atomic
def recharge(bill: UtilityBill, shares=None, *, user=None) -> list[UtilityShare]:
    """Turn a bill's shares into ledger charges (kind ``utility``), due on ``bill.due_date``.

    ``shares`` is ``[(member, amount), ...]``; omit it to use ``compute_split(bill)``. Zero shares
    are kept on the bill but don't create a charge. Safe to call twice: a bill that has already
    been recharged is returned unchanged, and an existing charge is never duplicated.
    """
    original, bill = bill, UtilityBill.objects.select_for_update().select_related("property").get(pk=bill.pk)
    if bill.status == Status.RECHARGED:
        _copy_back(original, bill)
        return list(bill.shares.select_related("member__tenant", "member__room", "charge"))
    if bill.status == Status.CANCELLED:
        raise ValidationError("This bill is cancelled. Restore it before recharging.")
    if bill.split_method == Method.LANDLORD_PAYS:
        raise ValidationError("You're paying this bill yourself, so there's nothing to recharge.")
    if bill.due_date is None:
        raise ValidationError("Set a due date for tenants before recharging.")

    cleaned = _clean_shares(bill, compute_split(bill) if shares is None else shares)
    days = {o.member.pk: o.days for o in bill_occupants(bill)}
    keep = []
    for member, amount in cleaned:
        share, _ = UtilityShare.objects.update_or_create(
            bill=bill, member=member, defaults={"amount": amount, "days": days.get(member.pk)}
        )
        keep.append(share.pk)
    bill.shares.exclude(pk__in=keep).filter(charge__isnull=True).delete()

    description = charge_description(bill)
    for share in bill.shares.filter(amount__gt=0, charge__isnull=True).select_related("member__tenancy"):
        existing = Charge.objects.filter(
            member=share.member,
            source_type=SOURCE_TYPE,
            source_id=str(bill.pk),
            amount=share.amount,
            utility_share__isnull=True,
        ).first()
        share.charge = existing or add_charge(
            share.member,
            kind=Charge.Kind.UTILITY,
            description=description,
            amount=share.amount,
            due_date=bill.due_date,
            period_start=bill.period_start,
            period_end=bill.period_end,
            source_type=SOURCE_TYPE,
            source_id=str(bill.pk),
        )
        share.save(update_fields=["charge", "updated_at"])

    bill.status = Status.RECHARGED
    bill.recharged_at = timezone.now()
    bill.save(update_fields=["status", "recharged_at", "updated_at"])
    _copy_back(original, bill)
    return list(bill.shares.select_related("member__tenant", "member__room", "charge"))


@transaction.atomic
def undo_recharge(bill: UtilityBill) -> UtilityBill:
    """Remove the charges a recharge created and put the bill back to draft.

    Refused once anyone has paid anything towards their share: by then it's real money, and the
    charge should be adjusted or waived in the ledger instead.
    """
    original, bill = bill, UtilityBill.objects.select_for_update().get(pk=bill.pk)
    if bill.status != Status.RECHARGED:
        raise ValidationError("This bill hasn't been recharged, so there's nothing to undo.")
    charges = list(with_paid(bill_charges(bill)).select_related("member__tenant"))
    paid = [c for c in charges if c.paid > 0]
    if paid:
        names = ", ".join(sorted({c.member.tenant.full_name for c in paid}))
        raise ValidationError(
            f"{names} already paid towards this bill, so the recharge can't be undone. "
            "Waive or adjust the charges in Rent & payments instead."
        )
    Charge.objects.filter(pk__in=[c.pk for c in charges]).delete()
    bill.status = Status.DRAFT
    bill.recharged_at = None
    bill.save(update_fields=["status", "recharged_at", "updated_at"])
    return _copy_back(original, bill)


@transaction.atomic
def cancel_bill(bill: UtilityBill) -> UtilityBill:
    original, bill = bill, UtilityBill.objects.select_for_update().get(pk=bill.pk)
    if bill.status == Status.RECHARGED:
        raise ValidationError("Undo the recharge before cancelling this bill.")
    bill.status = Status.CANCELLED
    bill.save(update_fields=["status", "updated_at"])
    return _copy_back(original, bill)


@transaction.atomic
def restore_bill(bill: UtilityBill) -> UtilityBill:
    original, bill = bill, UtilityBill.objects.select_for_update().get(pk=bill.pk)
    if bill.status != Status.CANCELLED:
        raise ValidationError("Only cancelled bills can be restored.")
    bill.status = Status.DRAFT
    bill.save(update_fields=["status", "updated_at"])
    return _copy_back(original, bill)


def overlapping_bills(bill: UtilityBill):
    """Other live bills of the same kind for the same house whose periods overlap (possible duplicates)."""
    return (
        UtilityBill.objects.filter(
            organisation_id=bill.organisation_id,
            property_id=bill.property_id,
            kind=bill.kind,
            period_start__lte=bill.period_end,
            period_end__gte=bill.period_start,
        )
        .exclude(pk=bill.pk)
        .exclude(status=Status.CANCELLED)
    )


# --- Landlord overviews -----------------------------------------------------------------------


def academic_year_bounds(on: date | None = None) -> tuple[date, date]:
    """1 August to 31 July, matching ``core.utils.academic_year_label``."""
    on = on or today()
    start_year = on.year if on.month >= 8 else on.year - 1
    return date(start_year, 8, 1), date(start_year + 1, 7, 31)


@dataclass
class ShareRow:
    share: UtilityShare
    paid: Decimal
    status: str  # charge status: paid / part_paid / overdue / due / waived (or "" before recharge)

    @property
    def outstanding(self) -> Decimal:
        if self.status == "waived":
            return ZERO
        return max(self.share.amount - self.paid, ZERO)


def share_rows(bill: UtilityBill) -> list[ShareRow]:
    shares = list(bill.shares.select_related("member__tenant", "member__room", "charge"))
    paid = {
        c.pk: money(c.paid)
        for c in with_paid(Charge.objects.filter(pk__in=[s.charge_id for s in shares if s.charge_id]))
    }
    rows = []
    for share in shares:
        if share.charge_id is None:
            rows.append(ShareRow(share, ZERO, ""))
            continue
        share.charge.paid = paid.get(share.charge_id, ZERO)
        rows.append(ShareRow(share, share.charge.paid, share.charge.status))
    return rows


@dataclass
class BillRow:
    bill: UtilityBill
    recharged: Decimal = ZERO  # total of the tenants' charges
    paid: Decimal = ZERO
    sharers: int = 0
    paid_count: int = 0

    @property
    def outstanding(self) -> Decimal:
        return max(self.recharged - self.paid, ZERO)

    @property
    def landlord_cost(self) -> Decimal:
        """What the landlord covers: the whole bill if they pay it, else any part not recharged."""
        if self.bill.status == Status.CANCELLED:
            return ZERO
        if self.bill.split_method == Method.LANDLORD_PAYS:
            return self.bill.amount
        if self.bill.status == Status.RECHARGED:
            return max(self.bill.amount - self.recharged, ZERO)
        return ZERO


BILL_FILTERS = {
    # UI filter -> bills it shows. "draft" means drafts waiting to be recharged.
    "draft": Q(status=Status.DRAFT) & ~Q(split_method=Method.LANDLORD_PAYS),
    "recharged": Q(status=Status.RECHARGED),
    "landlord_pays": Q(split_method=Method.LANDLORD_PAYS) & ~Q(status=Status.CANCELLED),
    "cancelled": Q(status=Status.CANCELLED),
}


def bill_rows(organisation, *, start: date | None = None, end: date | None = None, property=None, status=None):
    """Bills grouped by house (newest first within each) with how much was recharged and paid.

    ``status`` is one of ``BILL_FILTERS`` (``draft`` = waiting to be recharged); ``start``/``end``
    filter on the period start date.
    """
    bills = UtilityBill.objects.filter(organisation=organisation).select_related("property")
    if start is not None:
        bills = bills.filter(period_start__gte=start)
    if end is not None:
        bills = bills.filter(period_start__lte=end)
    if property is not None:
        bills = bills.filter(property=property)
    if status:
        bills = bills.filter(BILL_FILTERS[status])
    bills = list(bills.order_by("property__name", "-period_end", "-id"))
    rows = {b.pk: BillRow(b) for b in bills}
    charges = with_paid(
        Charge.objects.filter(organisation=organisation, utility_share__bill__in=[b.pk for b in bills], is_waived=False)
    ).values_list("utility_share__bill_id", "amount", "paid")
    for bill_id, amount, paid in charges:
        row = rows[bill_id]
        row.recharged += amount
        row.paid += money(min(paid, amount))
        row.sharers += 1
        row.paid_count += 1 if paid >= amount else 0
    return list(rows.values())


@dataclass
class KindTotal:
    kind: str
    label: str
    bills: int = 0
    billed: Decimal = ZERO
    recharged: Decimal = ZERO
    landlord: Decimal = ZERO
    to_recharge: Decimal = ZERO


def totals_by_kind(rows: list[BillRow]) -> list[KindTotal]:
    """Per kind of bill: billed, recharged to tenants, covered by the landlord, waiting to recharge."""
    totals: dict[str, KindTotal] = {}
    for row in rows:
        bill = row.bill
        if bill.status == Status.CANCELLED:
            continue
        total = totals.setdefault(bill.kind, KindTotal(bill.kind, bill.get_kind_display()))
        total.bills += 1
        total.billed += bill.amount
        total.recharged += row.recharged
        total.landlord += row.landlord_cost
        if bill.status == Status.DRAFT and bill.split_method != Method.LANDLORD_PAYS:
            total.to_recharge += bill.amount
    order = [k for k, _ in UtilityBill.Kind.choices]
    return sorted(totals.values(), key=lambda t: order.index(t.kind))


# --- Meter readings ---------------------------------------------------------------------------


@dataclass
class ReadingRow:
    reading: MeterReading
    previous: MeterReading | None

    @property
    def usage(self) -> Decimal | None:
        if self.previous is None:
            return None
        return self.reading.reading - self.previous.reading

    @property
    def days(self) -> int | None:
        if self.previous is None:
            return None
        return (self.reading.read_on - self.previous.read_on).days

    @property
    def per_day(self) -> Decimal | None:
        usage, days = self.usage, self.days
        if usage is None or not days or usage < 0:
            return None
        return (usage / days).quantize(Decimal("0.1"))

    @property
    def looks_wrong(self) -> bool:
        """Lower than the previous reading: a typo, or the meter was replaced."""
        return self.usage is not None and self.usage < 0


def reading_rows(property, kind: str | None = None) -> list[ReadingRow]:
    """All readings for a house, newest first, each with usage since the previous one."""
    readings = list(
        MeterReading.objects.filter(property=property).select_related("taken_by").order_by("kind", "read_on", "id")
    )
    if kind:
        readings = [r for r in readings if r.kind == kind]
    previous: dict[str, MeterReading] = {}
    rows = []
    for reading in readings:
        rows.append(ReadingRow(reading, previous.get(reading.kind)))
        previous[reading.kind] = reading
    rows.sort(key=lambda r: (r.reading.read_on, r.reading.pk), reverse=True)
    return rows


def latest_readings(organisation) -> list[ReadingRow]:
    """The latest reading of each kind for each house (with usage since the one before)."""
    ranked = (
        MeterReading.objects.filter(property__organisation=organisation)
        .annotate(
            rank=Window(
                RowNumber(),
                partition_by=[F("property_id"), F("kind")],
                order_by=[F("read_on").desc(), F("id").desc()],
            )
        )
        .filter(rank__lte=2)
        .select_related("property")
    )
    grouped: dict[tuple[int, str], list[MeterReading]] = {}
    for reading in ranked:
        grouped.setdefault((reading.property_id, reading.kind), []).append(reading)
    rows = []
    for items in grouped.values():
        items.sort(key=lambda r: (r.read_on, r.pk), reverse=True)
        rows.append(ReadingRow(items[0], items[1] if len(items) > 1 else None))
    order = [k for k, _ in MeterReading.Kind.choices]
    rows.sort(key=lambda r: (r.reading.property.name, order.index(r.reading.kind)))
    return rows


# --- Tenant portal (tenant-safe: only ever this member's own shares) -----------------------------


@dataclass(frozen=True)
class MemberShare:
    """A tenant's share of a recharged bill, with what they've paid towards it."""

    share_id: int
    bill_id: int
    kind: str
    kind_label: str
    supplier: str
    period_start: date
    period_end: date
    period_label: str
    description: str
    bill_total: Decimal
    split_method_label: str
    sharers: int
    amount: Decimal
    due_date: date
    paid: Decimal
    outstanding: Decimal
    status: str  # paid / part_paid / overdue / due / waived
    document_url: str  # access-checked download for the tenant, "" if no copy was uploaded


def _member_shares(member: TenancyMember):
    """(share, bill, charge with ``paid``, number of tenants sharing) for a member's recharged shares."""
    shares = list(
        UtilityShare.objects.filter(member=member, bill__status=Status.RECHARGED, charge__isnull=False, amount__gt=0)
        .select_related("bill", "charge")
        .order_by("-bill__period_end", "-bill_id")
    )
    if not shares:
        return []
    charges = {c.pk: c for c in with_paid(Charge.objects.filter(pk__in=[s.charge_id for s in shares]))}
    for charge in charges.values():
        charge.paid = money(charge.paid)  # SQLite sums can carry extra decimal places
    sharers = dict(
        UtilityShare.objects.filter(bill_id__in={s.bill_id for s in shares}, charge__isnull=False)
        .values("bill_id")
        .annotate(n=Count("id"))
        .values_list("bill_id", "n")
    )
    return [(share, share.bill, charges[share.charge_id], sharers.get(share.bill_id, 0)) for share in shares]


def _tenant_document_url(bill: UtilityBill) -> str:
    return reverse("utilities:tenant_bill_document", args=[bill.pk]) if bill.document else ""


def shares_for_member(member: TenancyMember) -> list[MemberShare]:
    """This tenant's shares of recharged bills, newest bill first. Safe to show in the portal:
    no account numbers, notes or housemates' amounts."""
    return [
        MemberShare(
            share_id=share.pk,
            bill_id=bill.pk,
            kind=bill.kind,
            kind_label=bill.get_kind_display(),
            supplier=bill.supplier,
            period_start=bill.period_start,
            period_end=bill.period_end,
            period_label=bill.period_label(),
            description=charge.description,
            bill_total=bill.amount,
            split_method_label=bill.get_split_method_display(),
            sharers=sharers,
            amount=charge.amount,
            due_date=charge.due_date,
            paid=min(charge.paid, charge.amount),
            outstanding=charge.amount_outstanding,
            status=charge.status,
            document_url=_tenant_document_url(bill),
        )
        for share, bill, charge, sharers in _member_shares(member)
    ]


@dataclass(frozen=True)
class HouseBill:
    """A recharged house bill as one tenant sees it: the total, how it was split, their share."""

    bill_id: int
    kind: str
    kind_label: str
    supplier: str
    period_label: str
    period_start: date
    period_end: date
    issued_on: date | None
    total: Decimal
    split_method: str
    split_method_label: str
    sharers: int
    your_share: Decimal
    your_paid: Decimal
    your_status: str  # paid / part_paid / overdue / due / waived
    due_date: date
    document_url: str  # access-checked download for the tenant, "" if no copy was uploaded


def bills_for_member(member: TenancyMember) -> list[HouseBill]:
    """Recharged house bills this tenant has a share of, newest first (tenant-safe)."""
    return [
        HouseBill(
            bill_id=bill.pk,
            kind=bill.kind,
            kind_label=bill.get_kind_display(),
            supplier=bill.supplier,
            period_label=bill.period_label(),
            period_start=bill.period_start,
            period_end=bill.period_end,
            issued_on=bill.issued_on,
            total=bill.amount,
            split_method=bill.split_method,
            split_method_label=bill.get_split_method_display(),
            sharers=sharers,
            your_share=charge.amount,
            your_paid=min(charge.paid, charge.amount),
            your_status=charge.status,
            due_date=charge.due_date,
            document_url=_tenant_document_url(bill),
        )
        for share, bill, charge, sharers in _member_shares(member)
    ]


def share_message(share: UtilityShare) -> str:
    """Friendly text for telling a tenant about their share (for the messaging module)."""
    bill = share.bill
    supplier = f" from {bill.supplier}" if bill.supplier else ""
    due = f", due {bill.due_date.day} {bill.due_date:%b}" if bill.due_date else ""
    return (
        f"Hi {share.member.tenant.first_name}, the {bill.get_kind_display().lower()} bill{supplier} for "
        f"{bill.property.name} ({bill.period_label()}) came to {format_eur(bill.amount)}. "
        f"Your share is {format_eur(share.amount)}{due}. You can see a copy of the bill in your tenant portal."
    )


def default_due_date(on: date | None = None) -> date:
    """Two weeks from today: a fair default for tenants to pay a recharged bill."""
    return (on or today()) + timedelta(days=14)
