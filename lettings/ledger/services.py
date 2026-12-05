"""Ledger services: rent schedules, recording and allocating payments, balances and arrears.

Rules (keep them here, not in views):
- Rent is charged in advance. Periods are anchored on the tenancy start date (a tenancy starting
  7 Sept has periods 7 Sept–6 Oct, 7 Oct–6 Nov, ...). Monthly and weekly frequencies are generated
  automatically; "custom" tenancies get instalment charges added explicitly.
- A tenant who moves in or out mid-period pays pro rata for the days covered. A short final
  period is pro-rated when ``tenancy.prorate_final_period`` is set.
- Payments are allocated oldest charge first (deposits before rent on the same day). Money not
  yet needed stays on the payment as credit and is applied when later charges fall due.
- One tenant can pay the whole house's rent (joint tenancies): the payment stays theirs, and its
  allocations pay the housemates' charges. Statements show "Paid by"/"Paid for" lines for this.
- Waiving a charge cancels it; money already allocated to it goes back to the payer as credit.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import DecimalField, ExpressionWrapper, F, Max, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Coalesce, ExtractYear
from django.utils import timezone
from django.utils.dateformat import format as date_format

from core.utils import ZERO, add_months, daterange_overlap, days_inclusive, money, split_amount, today
from tenancies.models import Tenancy, TenancyMember

from .models import Allocation, Charge, Payment

MONEY_FIELD = DecimalField(max_digits=10, decimal_places=2)

KIND_PRIORITY = {Charge.Kind.DEPOSIT: 0, Charge.Kind.RENT: 1, Charge.Kind.UTILITY: 2, Charge.Kind.FEE: 3}


# --- Schedules --------------------------------------------------------------------------------


@dataclass(frozen=True)
class Period:
    start: date
    end: date  # inclusive


def rent_periods(tenancy: Tenancy) -> list[Period]:
    """Full rent periods for a tenancy (the last one truncated at the end date)."""
    periods = []
    if tenancy.rent_frequency == Tenancy.Frequency.CUSTOM:
        return periods
    index = 0
    start = tenancy.start_date
    while start <= tenancy.end_date:
        if tenancy.rent_frequency == Tenancy.Frequency.WEEKLY:
            next_start = tenancy.start_date + timedelta(days=7 * (index + 1))
        else:
            next_start = add_months(tenancy.start_date, index + 1)
        periods.append(Period(start, min(next_start - timedelta(days=1), tenancy.end_date)))
        index += 1
        start = next_start
    return periods


def _full_period_days(tenancy: Tenancy, period: Period) -> int:
    if tenancy.rent_frequency == Tenancy.Frequency.WEEKLY:
        return 7
    next_start = add_months(period.start, 1)
    return (next_start - period.start).days


def _rent_description(tenancy, start, end):
    if tenancy.rent_frequency == Tenancy.Frequency.WEEKLY:
        return f"Rent, week from {start:%d %b %Y}"
    if start.day == 1 and end.month == start.month:
        return f"Rent, {start:%B %Y}"
    return f"Rent, {start:%d %b} – {end:%d %b %Y}"


@transaction.atomic
def generate_rent_schedule(tenancy: Tenancy, members=None) -> list[Charge]:
    """Create any missing rent charges for the tenancy's members. Safe to call repeatedly."""
    created = []
    periods = rent_periods(tenancy)
    members = members if members is not None else tenancy.members.select_related("tenant")
    for member in members:
        for period in periods:
            overlap = daterange_overlap(period.start, period.end, member.start_date, member.end_date)
            if overlap is None:
                continue
            start, end = overlap
            full_days = _full_period_days(tenancy, period)
            covered = days_inclusive(start, end)
            is_final_short = period.end == tenancy.end_date and days_inclusive(period.start, period.end) < full_days
            if covered >= full_days:
                amount = money(member.rent_share)
            elif start > period.start or end < period.end:
                # Moved in/out mid-period: always pro rata for the days covered.
                amount = money(member.rent_share * Decimal(covered) / Decimal(full_days))
            elif is_final_short and not tenancy.prorate_final_period:
                amount = money(member.rent_share)
            else:
                amount = money(member.rent_share * Decimal(covered) / Decimal(full_days))
            if amount <= 0:
                continue
            charge, was_created = Charge.objects.get_or_create(
                member=member,
                kind=Charge.Kind.RENT,
                period_start=start,
                defaults={
                    "organisation_id": tenancy.organisation_id,
                    "tenancy": tenancy,
                    "description": _rent_description(tenancy, start, end),
                    "period_end": end,
                    "due_date": start,
                    "amount": amount,
                },
            )
            if was_created:
                created.append(charge)
    for member in members:
        apply_credit(member)
    return created


@transaction.atomic
def generate_deposit_charges(tenancy: Tenancy) -> list[Charge]:
    created = []
    for member in tenancy.members.all():
        if member.deposit_share <= 0:
            continue
        charge, was_created = Charge.objects.get_or_create(
            member=member,
            kind=Charge.Kind.DEPOSIT,
            defaults={
                "organisation_id": tenancy.organisation_id,
                "tenancy": tenancy,
                "description": "Deposit",
                "due_date": member.start_date,
                "amount": money(member.deposit_share),
            },
        )
        if was_created:
            created.append(charge)
    return created


def add_charge(member: TenancyMember, *, kind, description, amount, due_date, **extra) -> Charge:
    """Add a one-off charge (fee, utility share, custom instalment) and apply any credit to it."""
    charge = Charge.objects.create(
        organisation_id=member.tenancy.organisation_id,
        tenancy=member.tenancy,
        member=member,
        kind=kind,
        description=description,
        amount=money(amount),
        due_date=due_date,
        **extra,
    )
    apply_credit(member)
    return charge


# --- Querying ---------------------------------------------------------------------------------


def with_paid(queryset):
    """Annotate charges with ``paid`` (sum of allocations) without row multiplication."""
    paid = (
        Allocation.objects.filter(charge=OuterRef("pk"))
        .values("charge")
        .annotate(total=Sum("amount"))
        .values("total")
    )
    return queryset.annotate(
        paid=Coalesce(Subquery(paid, output_field=DecimalField(max_digits=10, decimal_places=2)), Value(ZERO))
    )


def open_charges(member: TenancyMember, due_by: date | None = None) -> list[Charge]:
    """Unpaid, unwaived charges for a member, oldest first (deposit before rent on the same day)."""
    qs = with_paid(Charge.objects.filter(member=member, is_waived=False))
    if due_by is not None:
        qs = qs.filter(due_date__lte=due_by)
    charges = [c for c in qs if c.paid < c.amount]
    charges.sort(key=lambda c: (c.due_date, KIND_PRIORITY.get(c.kind, 9), c.id))
    return charges


def unallocated_payments(member: TenancyMember) -> list[Payment]:
    payments = Payment.objects.filter(member=member).order_by("received_on", "id")
    return [p for p in payments if p.unallocated_amount > 0]


# --- Payments ---------------------------------------------------------------------------------


@transaction.atomic
def record_payment(
    organisation,
    *,
    amount,
    received_on: date,
    member: TenancyMember | None = None,
    tenancy: Tenancy | None = None,
    method=Payment.Method.BANK_TRANSFER,
    payer_name="",
    reference="",
    notes="",
    created_by=None,
    allocate=True,
) -> Payment:
    """Record money received. With a member, it is allocated to their open charges straight away."""
    amount = money(amount)
    if amount <= 0:
        raise ValueError("Payment amount must be positive")
    if member is not None:
        tenancy = member.tenancy
    payment = Payment.objects.create(
        organisation=organisation,
        tenancy=tenancy,
        member=member,
        amount=amount,
        received_on=received_on,
        method=method,
        payer_name=payer_name[:140],
        reference=reference[:140],
        notes=notes,
        created_by=created_by,
    )
    if allocate and member is not None:
        allocate_payment(payment)
    return payment


@transaction.atomic
def allocate_payment(payment: Payment, plan: list[tuple[Charge, Decimal]] | None = None) -> list[Allocation]:
    """Allocate a payment.

    Without ``plan``: to the payer's open charges, oldest first, including charges not yet due
    (rent paid early counts as paid). With ``plan``: exactly the given ``(charge, amount)`` pairs,
    e.g. one student paying the whole house's rent split across housemates.
    """
    allocations = []
    remaining = payment.unallocated_amount
    if plan is None:
        if payment.member_id is None:
            return allocations
        targets = [(c, c.amount - c.paid) for c in open_charges(payment.member)]
    else:
        targets = [(c, money(a)) for c, a in plan]
        planned = sum((a for _, a in targets), start=ZERO)
        if planned > remaining:
            raise ValueError(f"Plan allocates €{planned} but only €{remaining} is unallocated")
    for charge, wanted in targets:
        if remaining <= 0:
            break
        if charge.organisation_id != payment.organisation_id:
            raise ValueError("Charge and payment belong to different organisations")
        amount = min(wanted, remaining)
        if plan is not None:
            outstanding = charge.amount - (with_paid(Charge.objects.filter(pk=charge.pk)).get().paid)
            amount = min(amount, outstanding)
        if amount <= 0:
            continue
        allocations.append(Allocation.objects.create(payment=payment, charge=charge, amount=amount))
        remaining -= amount
    return allocations


@transaction.atomic
def apply_credit(member: TenancyMember) -> list[Allocation]:
    """Use any unallocated money a member has paid against their open charges."""
    allocations = []
    for payment in unallocated_payments(member):
        allocations.extend(allocate_payment(payment))
    return allocations


@transaction.atomic
def unallocate_payment(payment: Payment) -> None:
    payment.allocations.all().delete()


# --- Balances ---------------------------------------------------------------------------------


@dataclass
class MemberBalance:
    member: TenancyMember
    as_of: date
    charged: Decimal = ZERO  # charges due on or before as_of
    paid: Decimal = ZERO  # paid towards those charges
    outstanding: Decimal = ZERO  # charged - paid (what is owed today)
    credit: Decimal = ZERO  # money received but not yet needed
    paid_ahead: Decimal = ZERO  # paid towards charges not yet due
    oldest_unpaid_due: date | None = None
    next_charge: Charge | None = None
    unpaid_charges: list = field(default_factory=list)  # due on or before as_of and not fully paid

    @property
    def days_overdue(self) -> int:
        if self.oldest_unpaid_due is None:
            return 0
        return max((self.as_of - self.oldest_unpaid_due).days, 0)

    @property
    def is_in_arrears(self) -> bool:
        return self.outstanding > 0

    @property
    def status(self) -> str:
        if self.outstanding > 0:
            return "overdue" if self.days_overdue > 0 else "due"
        return "paid"


def member_balance(member: TenancyMember, as_of: date | None = None) -> MemberBalance:
    as_of = as_of or today()
    balance = MemberBalance(member=member, as_of=as_of)
    charges = list(with_paid(Charge.objects.filter(member=member, is_waived=False)).order_by("due_date", "id"))
    for charge in charges:
        if charge.due_date <= as_of:
            balance.charged += charge.amount
            balance.paid += charge.paid
            if charge.paid < charge.amount:
                balance.unpaid_charges.append(charge)
                if balance.oldest_unpaid_due is None:
                    balance.oldest_unpaid_due = charge.due_date
        else:
            balance.paid_ahead += charge.paid
            if balance.next_charge is None and charge.paid < charge.amount:
                balance.next_charge = charge
    balance.outstanding = max(balance.charged - balance.paid, ZERO)
    # Sum of each payment's unallocated money, in two queries rather than one per payment.
    received = Payment.objects.filter(member=member).aggregate(total=Sum("amount"))["total"] or ZERO
    allocated = Allocation.objects.filter(payment__member=member).aggregate(total=Sum("amount"))["total"] or ZERO
    balance.credit = received - allocated
    return balance


def tenancy_balances(tenancy: Tenancy, as_of: date | None = None) -> list[MemberBalance]:
    return [member_balance(m, as_of) for m in tenancy.members.select_related("tenant", "room")]


def arrears(organisation, as_of: date | None = None, property=None) -> list[MemberBalance]:
    """Everyone who owes money today, most overdue first."""
    as_of = as_of or today()
    members = TenancyMember.objects.filter(
        tenancy__organisation=organisation,
        tenancy__status__in=[Tenancy.Status.ACTIVE, Tenancy.Status.ENDED],
        charges__due_date__lte=as_of,
    ).distinct()
    if property is not None:
        members = members.filter(tenancy__property=property)
    members = members.select_related("tenant", "room", "tenancy", "tenancy__property")
    rows = [b for b in (member_balance(m, as_of) for m in members) if b.outstanding > 0]
    rows.sort(key=lambda b: (-b.days_overdue, -b.outstanding))
    return rows


@dataclass
class CollectionSummary:
    month_start: date
    month_end: date
    expected: Decimal  # rent charges due in the month
    collected: Decimal  # paid towards those charges
    outstanding: Decimal
    received: Decimal  # all payments received in the month

    @property
    def percent_collected(self) -> int:
        if not self.expected:
            return 100
        return int(min(self.collected / self.expected * 100, Decimal(100)))


def collection_summary(organisation, month: date | None = None) -> CollectionSummary:
    """Rent due vs paid for a calendar month."""
    month = month or today()
    start = month.replace(day=1)
    end = add_months(start, 1) - timedelta(days=1)
    charges = with_paid(
        Charge.objects.filter(
            organisation=organisation, kind=Charge.Kind.RENT, is_waived=False, due_date__range=(start, end)
        )
    )
    expected = sum((c.amount for c in charges), start=ZERO)
    collected = sum((min(c.paid, c.amount) for c in charges), start=ZERO)
    received = (
        Payment.objects.filter(organisation=organisation, received_on__range=(start, end)).aggregate(
            total=Sum("amount")
        )["total"]
        or ZERO
    )
    return CollectionSummary(start, end, expected, collected, expected - collected, received)


STATEMENT_ORDER = {"charge": 0, "payment": 1, "paid_for": 2, "paid_by": 3}


def statement(member: TenancyMember) -> list[dict]:
    """Chronological statement lines (charges and payments) with a running balance.

    Line kinds: ``charge`` (debit), ``payment`` (credit) and, when one housemate's payment paid
    another's charge (a whole-house payment), ``paid_for`` on the payer's statement (debit) and
    ``paid_by`` on the housemate's (credit). ``object`` is the Charge, Payment or Allocation. The
    running balance is what this tenant owes on their own account (negative means in credit).
    """
    lines = []
    for charge in Charge.objects.filter(member=member, is_waived=False):
        lines.append({"date": charge.due_date, "kind": "charge", "object": charge, "description": charge.description,
                      "debit": charge.amount, "credit": ZERO})
    for payment in Payment.objects.filter(member=member):
        lines.append({"date": payment.received_on, "kind": "payment", "object": payment,
                      "description": f"Payment received ({payment.get_method_display().lower()})",
                      "debit": ZERO, "credit": payment.amount})
    paid_by_others = (
        Allocation.objects.filter(charge__member=member, charge__is_waived=False)
        .exclude(payment__member=member)
        .select_related("payment__member__tenant", "charge")
    )
    for allocation in paid_by_others:
        payment = allocation.payment
        payer = payment.member.tenant.full_name if payment.member_id else (payment.payer_name or "another payer")
        lines.append({"date": payment.received_on, "kind": "paid_by", "object": allocation,
                      "description": f"Paid by {payer}: {allocation.charge.description}",
                      "debit": ZERO, "credit": allocation.amount})
    paid_for_others = (
        Allocation.objects.filter(payment__member=member)
        .exclude(charge__member=member)
        .select_related("payment", "charge__member__tenant")
    )
    for allocation in paid_for_others:
        lines.append({"date": allocation.payment.received_on, "kind": "paid_for", "object": allocation,
                      "description": f"Paid for {allocation.charge.member.tenant.full_name}: "
                                     f"{allocation.charge.description}",
                      "debit": allocation.amount, "credit": ZERO})
    lines.sort(key=lambda line: (line["date"], STATEMENT_ORDER[line["kind"]]))
    running = ZERO
    for line in lines:
        running += line["debit"] - line["credit"]
        line["balance"] = running
    return lines


# --- Helpers for lists and months -------------------------------------------------------------


def with_allocated(queryset):
    """Annotate payments with ``allocated_total`` and ``unallocated_total`` (for list pages).

    Mutating code must use ``payment.unallocated_amount`` instead, which is always fresh.
    """
    allocated = (
        Allocation.objects.filter(payment=OuterRef("pk"))
        .values("payment")
        .annotate(total=Sum("amount"))
        .values("total")
    )
    return queryset.annotate(
        allocated_total=Coalesce(Subquery(allocated, output_field=MONEY_FIELD), Value(ZERO), output_field=MONEY_FIELD)
    ).annotate(unallocated_total=ExpressionWrapper(F("amount") - F("allocated_total"), output_field=MONEY_FIELD))


def month_bounds(month: date) -> tuple[date, date]:
    """First and last day of the calendar month containing ``month``."""
    start = month.replace(day=1)
    return start, add_months(start, 1) - timedelta(days=1)


def split_by_weights(total, weights) -> list[Decimal]:
    """Split ``total`` in proportion to ``weights``, to the cent, summing exactly.

    Uses the largest-remainder method; ties go to the earlier weight. Zero weights get nothing
    (an all-zero list is split equally).
    """
    weights = [money(w) for w in weights]
    if not weights:
        return []
    weight_sum = sum(weights, start=ZERO)
    if weight_sum <= 0:
        return split_amount(total, len(weights))
    total_cents = int(money(total) * 100)
    raw = [Decimal(total_cents) * w / weight_sum for w in weights]
    cents = [int(r) for r in raw]
    leftover = total_cents - sum(cents)
    order = sorted(range(len(raw)), key=lambda i: (raw[i] - cents[i], -i), reverse=True)
    for i in order[:leftover]:
        cents[i] += 1
    return [money(Decimal(c) / 100) for c in cents]


def last_payment_dates(member_ids) -> dict[int, date]:
    """Latest date money came in for each member: their own payments, or a housemate's payment
    that paid one of their charges."""
    member_ids = list(member_ids)
    latest = {}
    own = Payment.objects.filter(member_id__in=member_ids).values("member_id").annotate(last=Max("received_on"))
    for row in own:
        latest[row["member_id"]] = row["last"]
    via_allocations = (
        Allocation.objects.filter(charge__member_id__in=member_ids)
        .values("charge__member_id")
        .annotate(last=Max("payment__received_on"))
    )
    for row in via_allocations:
        member_id = row["charge__member_id"]
        if member_id not in latest or row["last"] > latest[member_id]:
            latest[member_id] = row["last"]
    return latest


# --- Rent roll (who has paid this month) ------------------------------------------------------


@dataclass
class RentRollRow:
    """One tenant's rent for a month (several charges for weekly rent are added together)."""

    member: TenancyMember
    charges: list = field(default_factory=list)
    amount: Decimal = ZERO  # rent due in the month (waived charges excluded)
    paid: Decimal = ZERO
    outstanding: Decimal = ZERO
    status: str = "due"  # paid / part_paid / overdue / due / waived


@dataclass
class RentRollGroup:
    property: object
    rows: list = field(default_factory=list)

    @property
    def expected(self) -> Decimal:
        return sum((r.amount for r in self.rows), start=ZERO)

    @property
    def collected(self) -> Decimal:
        return sum((r.paid for r in self.rows), start=ZERO)

    @property
    def outstanding(self) -> Decimal:
        return sum((r.outstanding for r in self.rows), start=ZERO)


def monthly_rent_roll(organisation, month: date, on: date | None = None) -> list[RentRollGroup]:
    """Each tenant's rent charges due in ``month``, grouped by property.

    Totals match ``collection_summary`` (waived charges are listed but count for nothing).
    """
    on = on or today()
    start, end = month_bounds(month)
    charges = with_paid(
        Charge.objects.filter(organisation=organisation, kind=Charge.Kind.RENT, due_date__range=(start, end))
    ).select_related("member__tenant", "member__room", "member__tenancy__property")
    rows: dict[int, RentRollRow] = {}
    for charge in charges:
        row = rows.setdefault(charge.member_id, RentRollRow(member=charge.member))
        row.charges.append(charge)
    groups: dict[int, RentRollGroup] = {}
    for row in rows.values():
        live = [c for c in row.charges if not c.is_waived]
        row.charges.sort(key=lambda c: (c.due_date, c.id))
        row.amount = sum((c.amount for c in live), start=ZERO)
        row.paid = sum((min(c.paid, c.amount) for c in live), start=ZERO)
        row.outstanding = row.amount - row.paid
        if not live:
            row.status = "waived"
        elif row.outstanding <= 0:
            row.status = "paid"
        elif any(c.due_date < on and c.paid < c.amount for c in live):
            row.status = "overdue"
        elif row.paid > 0:
            row.status = "part_paid"
        else:
            row.status = "due"
        prop = row.member.tenancy.property
        groups.setdefault(prop.pk, RentRollGroup(property=prop)).rows.append(row)
    result = sorted(groups.values(), key=lambda g: (g.property.name.lower(), g.property.pk))
    for group in result:
        group.rows.sort(
            key=lambda r: (
                r.member.room.sort_order if r.member.room_id else 10_000,
                r.member.room.name if r.member.room_id else "",
                r.member.tenant.last_name.lower(),
                r.member.tenant.first_name.lower(),
            )
        )
    return result


def open_rent_due_between(organisation, start: date, end: date) -> list[Charge]:
    """Unpaid rent charges falling due between two dates (inclusive), soonest first."""
    charges = with_paid(
        Charge.objects.filter(
            organisation=organisation, kind=Charge.Kind.RENT, is_waived=False, due_date__range=(start, end)
        ).exclude(tenancy__status=Tenancy.Status.CANCELLED)
    ).select_related("member__tenant", "member__room", "tenancy__property")
    return [c for c in charges.order_by("due_date", "id") if c.paid < c.amount]


# --- Waiving charges --------------------------------------------------------------------------


@transaction.atomic
def waive_charge(charge: Charge, *, reason: str, user=None) -> Charge:
    """Waive (cancel) a charge so the tenant no longer owes it, recording who and why.

    Money already allocated to the charge goes back to the payment it came from and is applied
    to that payer's other open charges (or kept as their credit).
    """
    reason = (reason or "").strip()
    if not reason:
        raise ValueError("Give a reason for waiving this charge.")
    charge = Charge.objects.select_for_update().get(pk=charge.pk)
    if charge.is_waived:
        return charge
    allocations = list(charge.allocations.select_related("payment__member"))
    payers = {a.payment.member_id: a.payment.member for a in allocations if a.payment.member_id}
    charge.allocations.all().delete()
    charge.is_waived = True
    charge.waived_reason = reason[:255]
    charge.waived_by = user if getattr(user, "is_authenticated", False) else None
    charge.waived_at = timezone.now()
    charge.save(update_fields=["is_waived", "waived_reason", "waived_by", "waived_at"])
    for payer in payers.values():
        apply_credit(payer)
    return charge


@transaction.atomic
def reinstate_charge(charge: Charge) -> Charge:
    """Undo a waiver: the tenant owes the charge again (any credit they have is applied to it)."""
    charge = Charge.objects.select_for_update().get(pk=charge.pk)
    if not charge.is_waived:
        return charge
    charge.is_waived = False
    charge.waived_reason = ""
    charge.waived_by = None
    charge.waived_at = None
    charge.save(update_fields=["is_waived", "waived_reason", "waived_by", "waived_at"])
    apply_credit(charge.member)
    return charge


# --- Whole-house and manual allocation --------------------------------------------------------


def payment_tenancy(payment: Payment) -> Tenancy | None:
    if payment.tenancy_id:
        return payment.tenancy
    if payment.member_id:
        return payment.member.tenancy
    return None


def house_rent_charges(tenancy: Tenancy, month: date) -> list[Charge]:
    """Open (unpaid, unwaived) rent charges due in ``month`` for every member of ``tenancy``."""
    start, end = month_bounds(month)
    charges = with_paid(
        Charge.objects.filter(
            tenancy=tenancy, kind=Charge.Kind.RENT, is_waived=False, due_date__range=(start, end)
        )
    ).select_related("member__tenant", "member__room")
    open_ = [c for c in charges if c.paid < c.amount]
    open_.sort(
        key=lambda c: (
            c.member.room.sort_order if c.member.room_id else 10_000,
            c.member_id,
            c.due_date,
            c.id,
        )
    )
    return open_


def house_rent_plan(tenancy: Tenancy, month: date, amount) -> list[tuple[Charge, Decimal]]:
    """How ``amount`` pays the housemates' open rent for ``month``: every charge in full if the
    money covers them all, otherwise shared in proportion to what each still owes. Money beyond
    the total owed is left out of the plan."""
    charges = house_rent_charges(tenancy, month)
    if not charges:
        return []
    outstanding = [c.amount - c.paid for c in charges]
    amount = money(amount)
    if amount >= sum(outstanding, start=ZERO):
        shares = outstanding
    else:
        shares = split_by_weights(amount, outstanding)
    return [(charge, share) for charge, share in zip(charges, shares, strict=True) if share > 0]


@transaction.atomic
def allocate_to_house(payment: Payment, month: date) -> list[Allocation]:
    """Use a payment's unallocated money for the whole house's rent in ``month`` (joint
    tenancies). Anything left over goes to the payer's own open charges, oldest first."""
    # Lock just the payment row (PostgreSQL can't lock the nullable side of an outer join).
    payment = Payment.objects.select_for_update().get(pk=payment.pk)
    tenancy = payment_tenancy(payment)
    if tenancy is None:
        raise ValueError("This payment isn't linked to a tenancy.")
    if tenancy.kind != Tenancy.Kind.JOINT:
        raise ValueError("Only joint tenancies can be paid for as a whole house.")
    available = payment.unallocated_amount
    if available <= 0:
        raise ValueError("All of this payment has already been allocated.")
    plan = house_rent_plan(tenancy, month, available)
    if not plan:
        raise ValueError(f"There's no unpaid rent for {month:%B %Y} at {tenancy.property.name}.")
    allocations = allocate_payment(payment, plan=plan)
    if payment.member_id and payment.unallocated_amount > 0:
        allocations += allocate_payment(payment)
    return allocations


@transaction.atomic
def record_house_payment(
    organisation, *, member: TenancyMember, month: date, amount, received_on: date, **kwargs
) -> Payment:
    """Record one tenant's payment of the whole house's rent for ``month`` (joint tenancies).

    The payment belongs to ``member``; it pays every housemate's open rent for the month (shared
    in proportion if it is short) and any extra goes to the payer's own charges. ``kwargs`` are
    passed to ``record_payment`` (method, payer_name, reference, notes, created_by).
    """
    tenancy = member.tenancy
    if tenancy.organisation_id != organisation.pk:
        raise ValueError("This tenant belongs to another organisation.")
    if tenancy.kind != Tenancy.Kind.JOINT:
        raise ValueError("Only joint tenancies can be paid for as a whole house.")
    if not house_rent_charges(tenancy, month):
        raise ValueError(f"There's no unpaid rent for {month:%B %Y} at {tenancy.property.name}.")
    payment = record_payment(
        organisation, amount=amount, received_on=received_on, member=member, allocate=False, **kwargs
    )
    allocate_to_house(payment, month)
    return payment


def allocation_candidates(payment: Payment) -> list[Charge]:
    """Open charges this payment's money may pay: those on the payer's tenancy (for a joint
    tenancy that includes the housemates' charges), oldest first."""
    tenancy = payment_tenancy(payment)
    if tenancy is None:
        return []
    charges = with_paid(
        Charge.objects.filter(organisation_id=payment.organisation_id, tenancy=tenancy, is_waived=False)
    ).select_related("member__tenant", "member__room")
    open_ = [c for c in charges if c.paid < c.amount]
    open_.sort(key=lambda c: (c.due_date, KIND_PRIORITY.get(c.kind, 9), c.member_id != payment.member_id, c.id))
    return open_


@transaction.atomic
def allocate_manually(payment: Payment, amounts: dict) -> list[Allocation]:
    """Allocate a payment to chosen charges: ``amounts`` maps charge id -> amount (blank/zero
    entries are ignored). Every charge must be one of ``allocation_candidates(payment)``."""
    payment = Payment.objects.select_for_update().get(pk=payment.pk)
    candidates = {c.pk: c for c in allocation_candidates(payment)}
    plan = []
    for charge_id, amount in amounts.items():
        amount = money(amount)
        if amount <= 0:
            continue
        charge = candidates.get(charge_id)
        if charge is None:
            raise ValueError("One of those charges can't be paid from this payment.")
        outstanding = charge.amount - charge.paid
        if amount > outstanding:
            raise ValueError(f"Only €{outstanding:,.2f} is left to pay on “{charge.description}”.")
        plan.append((charge, amount))
    if not plan:
        raise ValueError("Enter an amount against at least one charge.")
    total = sum((a for _, a in plan), start=ZERO)
    available = payment.unallocated_amount
    if total > available:
        raise ValueError(f"That allocates €{total:,.2f} but only €{available:,.2f} of this payment is unallocated.")
    return allocate_payment(payment, plan=plan)


# --- Correcting payments ----------------------------------------------------------------------


def payment_links(payment: Payment) -> list[str]:
    """Names of records outside the ledger that point at this payment (e.g. a matched bank
    transaction). A linked payment shouldn't be deleted here; undo the link where it was made."""
    names = []
    for relation in Payment._meta.related_objects:
        if relation.related_model is Allocation:
            continue
        manager = relation.related_model._default_manager
        if manager.filter(**{relation.field.name: payment}).exists():
            names.append(str(relation.related_model._meta.verbose_name))
    return names


@transaction.atomic
def delete_payment(payment: Payment) -> None:
    """Delete a payment recorded by mistake. The charges it paid become unpaid again (any other
    credit the tenants have is applied to them)."""
    links = payment_links(payment)
    if links:
        raise ValueError(f"This payment is linked to a {links[0]}. Undo that link first.")
    affected = {a.charge.member_id: a.charge.member for a in payment.allocations.select_related("charge__member")}
    if payment.member_id:
        affected.setdefault(payment.member_id, payment.member)
    payment.delete()
    for member in affected.values():
        apply_credit(member)


# --- Custom instalment plans ------------------------------------------------------------------

INSTALMENT_PERCENT = "percent"
INSTALMENT_AMOUNT = "amount"


@dataclass
class InstalmentLine:
    number: int
    due_date: date
    description: str
    amounts: list = field(default_factory=list)  # [(TenancyMember, Decimal)]

    @property
    def total(self) -> Decimal:
        return sum((amount for _, amount in self.amounts), start=ZERO)


def scheduled_rent(tenancy: Tenancy) -> Decimal:
    """Rent already charged on a tenancy (unwaived rent charges)."""
    total = Charge.objects.filter(tenancy=tenancy, kind=Charge.Kind.RENT, is_waived=False).aggregate(
        total=Sum("amount")
    )["total"]
    return total or ZERO


def plan_instalments(tenancy: Tenancy, rows, *, mode: str) -> list[InstalmentLine]:
    """Work out rent instalments for a "custom" tenancy without saving anything.

    ``rows`` is a list of ``(due_date, value)``. With ``mode="percent"`` each value is a
    percentage of each tenant's total rent (their ``rent_share``) and they must add up to 100.
    With ``mode="amount"`` each value is a euro amount for the whole agreement, shared between
    the tenants in proportion to their rent shares; the total can't exceed the rent not yet
    scheduled. Raises ``ValueError`` with a plain-English message if the plan isn't valid.
    """
    if tenancy.rent_frequency != Tenancy.Frequency.CUSTOM:
        raise ValueError(
            f"This tenancy's rent is charged {tenancy.get_rent_frequency_display().lower()} automatically, "
            "so it doesn't need instalments."
        )
    if tenancy.status in (Tenancy.Status.ENDED, Tenancy.Status.CANCELLED):
        raise ValueError("This tenancy has ended, so instalments can't be added.")
    members = list(tenancy.members.select_related("tenant", "room"))
    if not members:
        raise ValueError("Add the tenants to this tenancy first.")
    rows = sorted(((due, money(value)) for due, value in rows), key=lambda row: row[0])
    if not rows:
        raise ValueError("Add at least one instalment.")
    dates = [due for due, _ in rows]
    if len(set(dates)) != len(dates):
        raise ValueError("Each instalment needs a different due date.")
    if dates[-1] > tenancy.end_date:
        end = date_format(tenancy.end_date, "j F Y")
        raise ValueError(f"Instalments must fall due by the end of the tenancy ({end}).")
    values = [value for _, value in rows]
    if any(value <= 0 for value in values):
        raise ValueError("Each instalment must be more than zero.")

    existing = scheduled_rent(tenancy)
    per_member: dict[int, list[Decimal]] = {}
    if mode == INSTALMENT_PERCENT:
        if existing > 0:
            raise ValueError(
                "This tenancy already has rent instalments. Add more as euro amounts, or waive the existing ones first."
            )
        total_percent = sum(values, start=ZERO)
        if total_percent != Decimal("100.00"):
            raise ValueError(f"The percentages add up to {total_percent.normalize():f}%. They need to add up to 100%.")
        for member in members:
            share = money(member.rent_share)
            amounts = [money(share * value / 100) for value in values]
            amounts[-1] = share - sum(amounts[:-1], start=ZERO)
            per_member[member.pk] = amounts
    elif mode == INSTALMENT_AMOUNT:
        unscheduled = money(tenancy.rent_amount) - existing
        total = sum(values, start=ZERO)
        if total > unscheduled:
            raise ValueError(
                f"These instalments add up to €{total:,.2f}, but only €{max(unscheduled, ZERO):,.2f} of the "
                f"€{money(tenancy.rent_amount):,.2f} rent isn't scheduled yet."
            )
        weights = [member.rent_share for member in members]
        columns = [split_by_weights(value, weights) for value in values]
        for index, member in enumerate(members):
            per_member[member.pk] = [column[index] for column in columns]
    else:
        raise ValueError("Choose percentages or euro amounts.")

    count = len(rows)
    lines = []
    for number, due in enumerate(dates, start=1):
        if existing > 0:
            description = f"Rent instalment, due {date_format(due, 'j M Y')}"
        else:
            description = f"Rent instalment {number} of {count}"
        line = InstalmentLine(number=number, due_date=due, description=description)
        for member in members:
            amount = per_member[member.pk][number - 1]
            if amount > 0:
                line.amounts.append((member, amount))
        lines.append(line)
    return lines


@transaction.atomic
def create_instalments(tenancy: Tenancy, rows, *, mode: str) -> list[Charge]:
    """Validate (see ``plan_instalments``) and add the instalments as rent charges."""
    # Lock the tenancy so a double-submitted form can't schedule the rent twice.
    list(Tenancy.objects.select_for_update().filter(pk=tenancy.pk).order_by().values_list("pk", flat=True))
    lines = plan_instalments(tenancy, rows, mode=mode)
    charges = []
    for line in lines:
        for member, amount in line.amounts:
            charges.append(
                add_charge(
                    member,
                    kind=Charge.Kind.RENT,
                    description=line.description,
                    amount=amount,
                    due_date=line.due_date,
                )
            )
    return charges


# --- Receipts and Rent Tax Credit statements --------------------------------------------------


@dataclass
class RentPaidInYear:
    member: TenancyMember
    year: int
    total: Decimal
    months: list  # [(first day of month, amount)] for January..December
    allocations: list  # Allocation rows counted, oldest first
    first_period: date | None = None  # earliest rent period the money paid for
    last_period: date | None = None

    @property
    def has_payments(self) -> bool:
        return bool(self.allocations)


def rent_paid_in_year(member: TenancyMember, year: int) -> RentPaidInYear:
    """Rent paid for a tenant in a calendar year, for the Rent Tax Credit.

    Counts money applied to the tenant's RENT charges from payments received in ``year`` (by
    whoever paid, e.g. a housemate paying for the house or a parent), broken down by the month
    the payment was received. Deposits, bills and fees are not rent and aren't counted. No access
    checks: callers must make sure the user may see this member.
    """
    start, end = date(year, 1, 1), date(year, 12, 31)
    allocations = list(
        Allocation.objects.filter(
            charge__member=member, charge__kind=Charge.Kind.RENT, payment__received_on__range=(start, end)
        )
        .select_related("payment", "charge")
        .order_by("payment__received_on", "id")
    )
    by_month = {month: ZERO for month in range(1, 13)}
    for allocation in allocations:
        by_month[allocation.payment.received_on.month] += allocation.amount
    result = RentPaidInYear(
        member=member,
        year=year,
        total=sum(by_month.values(), start=ZERO),
        months=[(date(year, month, 1), amount) for month, amount in by_month.items()],
        allocations=allocations,
    )
    if allocations:
        result.first_period = min(a.charge.period_start or a.charge.due_date for a in allocations)
        result.last_period = max(a.charge.period_end or a.charge.due_date for a in allocations)
    return result


def rent_paid_years(member: TenancyMember) -> list[int]:
    """Calendar years in which rent was paid for this member, newest first."""
    years = (
        Allocation.objects.filter(charge__member=member, charge__kind=Charge.Kind.RENT)
        .annotate(year=ExtractYear("payment__received_on"))
        .values_list("year", flat=True)
        .distinct()
    )
    return sorted(set(years), reverse=True)
