"""Ledger services: rent schedules, recording and allocating payments, balances and arrears.

Rules (keep them here, not in views):
- Rent is charged in advance. Periods are anchored on the tenancy start date (a tenancy starting
  7 Sept has periods 7 Sept–6 Oct, 7 Oct–6 Nov, ...). Monthly and weekly frequencies are generated
  automatically; "custom" tenancies get instalment charges added explicitly.
- A tenant who moves in or out mid-period pays pro rata for the days covered. A short final
  period is pro-rated when ``tenancy.prorate_final_period`` is set.
- Payments are allocated oldest charge first (deposits before rent on the same day). Money not
  yet needed stays on the payment as credit and is applied when later charges fall due.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import DecimalField, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Coalesce

from core.utils import ZERO, add_months, daterange_overlap, days_inclusive, money, today
from tenancies.models import Tenancy, TenancyMember

from .models import Allocation, Charge, Payment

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
    balance.credit = sum((p.unallocated_amount for p in Payment.objects.filter(member=member)), start=ZERO)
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


def statement(member: TenancyMember) -> list[dict]:
    """Chronological statement lines (charges and payments) with a running balance."""
    lines = []
    for charge in Charge.objects.filter(member=member, is_waived=False):
        lines.append({"date": charge.due_date, "kind": "charge", "object": charge, "description": charge.description,
                      "debit": charge.amount, "credit": ZERO})
    for payment in Payment.objects.filter(member=member):
        lines.append({"date": payment.received_on, "kind": "payment", "object": payment,
                      "description": f"Payment received ({payment.get_method_display().lower()})",
                      "debit": ZERO, "credit": payment.amount})
    lines.sort(key=lambda line: (line["date"], 0 if line["kind"] == "charge" else 1))
    running = ZERO
    for line in lines:
        running += line["debit"] - line["credit"]
        line["balance"] = running
    return lines
