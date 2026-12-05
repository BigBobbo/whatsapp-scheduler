"""Deposit services: what's been paid and is held, itemised deductions, proposing and recording
the return, the end-of-term queue, and a tenant-safe summary for the portal.

Rules (keep them here, not in views):
- *Paid* is what the ledger has allocated to the member's DEPOSIT charge. The ledger is the
  source of truth; ``DepositRecord.status`` only adds what happens next.
- *Held* is what the landlord holds now: everything paid until the return is recorded; after
  that, anything not returned or itemised (normally nothing).
- Deductions are proposals until the return is recorded. Together they can never exceed what is
  held, and each can carry evidence (photos, receipts, quotes).
- The amount returned must equal paid minus deductions, to the cent, so the itemised statement
  always adds up. A shortfall needs a deduction that explains it.
- A deduction can cover an unpaid ledger charge (rent arrears, a final bill share). When the
  return is recorded it is paid to that charge, so the tenant no longer shows as owing it.
- Tenants see deductions (and evidence) once the landlord proposes the return.
- Disputes about deposits go to the RTB; the landlord can mark a deposit as disputed.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils import timezone

from core.utils import ZERO, format_eur, money, today
from ledger.models import Allocation, Charge, Payment
from ledger.services import (
    allocate_payment,
    record_payment,
    unallocate_payment,
    with_paid,
)
from tenancies.models import Tenancy, TenancyMember
from tenancies.services import monthly_equivalent

from .models import DepositDeduction, DepositRecord

Status = DepositRecord.Status
NO_DEPOSIT = "none"  # not stored: shown for members with no deposit at all
MANUAL_STATUSES = {Status.RETURN_PENDING, Status.RETURNED, Status.PART_RETURNED, Status.DISPUTED}
SHARED_WITH_TENANT = MANUAL_STATUSES
STATUS_LABELS = {NO_DEPOSIT: "No deposit", **dict(Status.choices)}
QUEUE_DAYS = 30


# --- Position: due, paid, held --------------------------------------------------------------------


@dataclass
class DepositPosition:
    member: TenancyMember
    record: DepositRecord | None
    charge: Charge | None
    due: Decimal = ZERO  # the agreed deposit (the member's DEPOSIT charge)
    paid: Decimal = ZERO  # received towards it (ledger allocations)
    deductions: Decimal = ZERO  # itemised deductions, proposed or applied
    returned: Decimal = ZERO  # paid back to the tenant
    status: str = NO_DEPOSIT

    @property
    def outstanding(self) -> Decimal:
        return max(self.due - self.paid, ZERO)

    @property
    def is_settled(self) -> bool:
        return self.record is not None and self.record.returned_on is not None

    @property
    def held(self) -> Decimal:
        if self.is_settled:
            return max(self.paid - self.returned - self.deductions, ZERO)
        return self.paid

    @property
    def to_return(self) -> Decimal:
        """What the tenant gets back if the return is recorded now (0 once it has been)."""
        if self.is_settled:
            return ZERO
        return max(self.paid - self.deductions, ZERO)

    @property
    def deductible(self) -> Decimal:
        """How much more can be deducted."""
        if self.is_settled:
            return ZERO
        return max(self.paid - self.deductions, ZERO)

    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, self.status)

    @property
    def badge_key(self) -> str:
        return DepositRecord.BADGE_KEYS.get(self.status, "draft")

    @property
    def shared_with_tenant(self) -> bool:
        return self.status in SHARED_WITH_TENANT


def _computed_status(due: Decimal, paid: Decimal) -> str:
    if paid > 0 and paid >= due:
        return Status.HELD
    if due > 0:
        return Status.AWAITING
    return NO_DEPOSIT


def _position(member, charge, record, deductions_total) -> DepositPosition:
    due = money(charge.amount) if charge is not None and not charge.is_waived else ZERO
    paid = money(min(charge.paid, charge.amount)) if charge is not None else ZERO
    returned = money(record.returned_amount) if record is not None and record.returned_on else ZERO
    if record is not None and record.status in MANUAL_STATUSES:
        status = record.status
    else:
        status = _computed_status(due, paid)
    return DepositPosition(
        member=member,
        record=record,
        charge=charge,
        due=due,
        paid=paid,
        deductions=money(deductions_total or ZERO),
        returned=returned,
        status=status,
    )


def deposit_status(member: TenancyMember) -> DepositPosition:
    """Due / paid / held for one tenant, from allocations to their DEPOSIT charge."""
    charge = with_paid(Charge.objects.filter(member=member, kind=Charge.Kind.DEPOSIT)).first()
    record = DepositRecord.objects.filter(member=member).first()
    deductions = ZERO
    if record is not None:
        deductions = record.deductions.aggregate(total=Sum("amount"))["total"] or ZERO
    return _position(member, charge, record, deductions)


def positions(members) -> list[DepositPosition]:
    """``deposit_status`` for many members in four queries (keeps the members' order)."""
    members = list(members)
    ids = [m.pk for m in members]
    charges = {c.member_id: c for c in with_paid(Charge.objects.filter(member_id__in=ids, kind=Charge.Kind.DEPOSIT))}
    records = {r.member_id: r for r in DepositRecord.objects.filter(member_id__in=ids)}
    deductions = dict(
        DepositDeduction.objects.filter(record__member_id__in=ids)
        .values("record__member_id")
        .annotate(total=Sum("amount"))
        .values_list("record__member_id", "total")
    )
    return [_position(m, charges.get(m.pk), records.get(m.pk), deductions.get(m.pk)) for m in members]


@transaction.atomic
def sync_record(member: TenancyMember) -> DepositRecord | None:
    """Create or refresh a member's record from the ledger (awaiting/held). Statuses the landlord
    set (return pending, returned, disputed) are left alone. None if there's no deposit at all."""
    position = deposit_status(member)
    computed = _computed_status(position.due, position.paid)
    record = position.record
    if record is None:
        if computed == NO_DEPOSIT:
            return None
        record, _ = DepositRecord.objects.get_or_create(member=member, defaults={"status": computed})
    if record.status not in MANUAL_STATUSES and computed != NO_DEPOSIT and record.status != computed:
        record.status = computed
        record.save(update_fields=["status", "updated_at"])
    return record


def sync_all(organisation) -> int:
    """Sync every record in an organisation (e.g. nightly, or after importing bank payments)."""
    members = TenancyMember.objects.filter(tenancy__organisation=organisation).exclude(
        tenancy__status=Tenancy.Status.DRAFT
    )
    return sum(1 for member in members if sync_record(member) is not None)


def _locked(record: DepositRecord) -> DepositRecord:
    return DepositRecord.objects.select_for_update().select_related("member__tenancy").get(pk=record.pk)


def _copy_back(target, source):
    """Mirror a locked, updated copy onto the caller's instance so it isn't left stale."""
    if target is not source:
        for field in source._meta.concrete_fields:
            setattr(target, field.attname, getattr(source, field.attname))
    return target


# --- Deductions -----------------------------------------------------------------------------------


def deductible_charges(member: TenancyMember) -> list[Charge]:
    """Unpaid charges a deduction could cover: rent already due (arrears), and bill shares or fees
    whenever they're due (a final bill is often recharged after move-out). Never the deposit."""
    pending = dict(
        DepositDeduction.objects.filter(charge__member=member, payment__isnull=True)
        .values("charge_id")
        .annotate(total=Sum("amount"))
        .values_list("charge_id", "total")
    )
    charges = with_paid(
        Charge.objects.filter(member=member, is_waived=False)
        .exclude(kind=Charge.Kind.DEPOSIT)
        .filter(~Q(kind=Charge.Kind.RENT) | Q(due_date__lte=today()))
    ).order_by("due_date", "id")
    result = []
    for charge in charges:
        charge.uncovered = money(charge.amount - charge.paid - (pending.get(charge.pk) or ZERO))
        if charge.uncovered > 0:
            result.append(charge)
    return result


def _check_charge(record: DepositRecord, charge: Charge, amount: Decimal, ignore: DepositDeduction | None = None):
    if charge.member_id != record.member_id:
        raise ValidationError("That charge belongs to a different tenant.")
    if charge.kind == Charge.Kind.DEPOSIT:
        raise ValidationError("A deduction can't be used to pay the deposit itself.")
    if charge.is_waived:
        raise ValidationError(f"“{charge.description}” has been waived, so there's nothing to cover.")
    paid = money(with_paid(Charge.objects.filter(pk=charge.pk)).get().paid)
    pending = DepositDeduction.objects.filter(charge=charge, payment__isnull=True)
    if ignore is not None:
        pending = pending.exclude(pk=ignore.pk)
    covered = pending.aggregate(total=Sum("amount"))["total"] or ZERO
    uncovered = charge.amount - paid - covered
    if amount > uncovered:
        raise ValidationError(
            f"Only {format_eur(max(uncovered, ZERO))} of “{charge.description}” is unpaid and not already covered."
        )


@transaction.atomic
def add_deduction(record: DepositRecord, *, reason, amount, evidence=None, charge=None, user=None) -> DepositDeduction:
    """Itemise a deduction. Deductions together can't exceed the deposit held."""
    record = _locked(record)
    if record.returned_on:
        raise ValidationError(
            "This deposit has already been returned, so deductions can't change. Reopen it first to correct it."
        )
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError("Say what the deduction is for.")
    amount = money(amount)
    if amount <= 0:
        raise ValidationError("A deduction must be more than €0.00.")
    position = deposit_status(record.member)
    if position.paid <= 0:
        raise ValidationError("No deposit has been received yet, so there's nothing to deduct from.")
    if amount > position.deductible:
        raise ValidationError(
            f"Deductions can't add up to more than the deposit held ({format_eur(position.paid)}). "
            f"You can deduct up to {format_eur(position.deductible)} more."
        )
    if charge is not None:
        _check_charge(record, charge, amount)
    return DepositDeduction.objects.create(
        record=record,
        reason=reason[:200],
        amount=amount,
        evidence=evidence or "",
        charge=charge,
        created_by=user,
    )


@transaction.atomic
def remove_deduction(deduction: DepositDeduction) -> None:
    record = _locked(deduction.record)
    if record.returned_on:
        raise ValidationError("This deposit has already been returned. Reopen it first to change the deductions.")
    if deduction.evidence:
        storage, name = deduction.evidence.storage, deduction.evidence.name
        transaction.on_commit(lambda: storage.delete(name))
    deduction.delete()


# --- Returning the deposit --------------------------------------------------------------------------


@transaction.atomic
def propose_return(member: TenancyMember) -> DepositPosition:
    """Mark the deposit as return pending: the itemised deductions (and the amount to return)
    become visible to the tenant."""
    record = sync_record(member)
    if record is None:
        raise ValidationError("There's no deposit on this tenancy, so there's nothing to return.")
    record = _locked(record)
    if record.returned_on:
        raise ValidationError("You've already recorded the return of this deposit.")
    if deposit_status(member).paid <= 0:
        raise ValidationError("No deposit has been received yet, so there's nothing to return.")
    record.status = Status.RETURN_PENDING
    record.proposed_at = timezone.now()
    record.save(update_fields=["status", "proposed_at", "updated_at"])
    return deposit_status(member)


@transaction.atomic
def mark_returned(record: DepositRecord, amount, returned_on: date, method: str, *, user=None) -> DepositRecord:
    """Record that the deposit was paid back. ``amount`` must equal paid minus deductions.

    Deductions linked to unpaid charges are paid to those charges in the ledger.
    """
    original, record = record, _locked(record)
    if record.returned_on:
        raise ValidationError("You've already recorded the return of this deposit.")
    if method not in DepositRecord.ReturnMethod.values:
        raise ValidationError("Choose how the deposit was returned.")
    if returned_on is None:
        raise ValidationError("Enter the date the deposit was returned.")
    if returned_on > today():
        raise ValidationError("The return date can't be in the future.")
    position = deposit_status(record.member)
    if position.paid <= 0:
        raise ValidationError("No deposit has been received, so there's nothing to return.")
    amount = money(amount)
    if amount < 0:
        raise ValidationError("The amount returned can't be negative.")
    expected = position.paid - position.deductions
    if amount > expected:
        raise ValidationError(
            f"You can return at most {format_eur(expected)}: the {format_eur(position.paid)} received "
            f"less {format_eur(position.deductions)} of deductions."
        )
    if amount < expected:
        raise ValidationError(
            f"That's {format_eur(expected - amount)} less than the deposit minus deductions ({format_eur(expected)}). "
            "Add a deduction that explains the difference, so the tenant gets a fully itemised statement."
        )
    for deduction in record.deductions.filter(charge__isnull=False, payment__isnull=True).select_related("charge"):
        _pay_charge_from_deposit(record, deduction, returned_on, user)
    record.returned_on = returned_on
    record.returned_amount = amount
    record.return_method = method
    record.status = Status.PART_RETURNED if position.deductions > 0 else Status.RETURNED
    record.save(update_fields=["returned_on", "returned_amount", "return_method", "status", "updated_at"])
    return _copy_back(original, record)


def _pay_charge_from_deposit(record, deduction, on, user):
    charge = deduction.charge
    _check_charge(record, charge, deduction.amount, ignore=deduction)
    member = record.member
    payment = record_payment(
        member.tenancy.organisation,
        amount=deduction.amount,
        received_on=on,
        member=member,
        method=Payment.Method.OTHER,
        payer_name="Deposit",
        reference="Deposit deduction",
        notes=f"Taken from the deposit: {deduction.reason}",
        created_by=user,
        allocate=False,
    )
    allocate_payment(payment, plan=[(charge, deduction.amount)])
    deduction.payment = payment
    deduction.save(update_fields=["payment"])


@transaction.atomic
def mark_disputed(record: DepositRecord) -> DepositRecord:
    """The tenant disputes the deposit (usually referred to the RTB)."""
    original, record = record, _locked(record)
    if record.status != Status.DISPUTED:
        record.status = Status.DISPUTED
        record.disputed_at = timezone.now()
        record.save(update_fields=["status", "disputed_at", "updated_at"])
    return _copy_back(original, record)


@transaction.atomic
def reopen_record(record: DepositRecord) -> DepositRecord:
    """Undo a proposal, a dispute or a recorded return (for corrections). Payments created from
    deductions are removed, so the charges they covered show as unpaid again."""
    original, record = record, _locked(record)
    if record.status not in MANUAL_STATUSES:
        raise ValidationError("There's nothing to reopen: this deposit hasn't been proposed, returned or disputed.")
    for deduction in record.deductions.filter(payment__isnull=False).select_related("payment"):
        payment = deduction.payment
        unallocate_payment(payment)
        payment.delete()
    position = deposit_status(record.member)
    computed = _computed_status(position.due, position.paid)
    record.status = Status.AWAITING if computed == NO_DEPOSIT else computed
    record.returned_on = None
    record.returned_amount = None
    record.return_method = ""
    record.proposed_at = None
    record.disputed_at = None
    record.save()
    return _copy_back(original, record)


# --- Register and end-of-term queue ------------------------------------------------------------------


def register(organisation, *, property=None, status=None, academic_year=None) -> list[DepositPosition]:
    """Every deposit in an organisation (one row per tenant per tenancy), by house.

    ``status`` filters on the effective status (including ``awaiting``/``held`` worked out live
    from the ledger, so the register is right even before ``sync_record`` runs).
    """
    members = TenancyMember.objects.filter(tenancy__organisation=organisation).exclude(
        tenancy__status=Tenancy.Status.DRAFT
    )
    if property is not None:
        members = members.filter(tenancy__property=property)
    if academic_year:
        members = members.filter(tenancy__academic_year=academic_year)
    members = members.select_related("tenant", "room", "tenancy", "tenancy__property").order_by(
        "tenancy__property__name", "-tenancy__start_date", "room__sort_order", "tenant__last_name", "pk"
    )
    rows = []
    for position in positions(members):
        if position.status == NO_DEPOSIT:
            continue
        cancelled = position.member.tenancy.status == Tenancy.Status.CANCELLED
        if cancelled and position.paid <= 0 and position.status not in MANUAL_STATUSES:
            continue  # a cancelled tenancy whose deposit was never paid: nothing to track
        if status and position.status != status:
            continue
        rows.append(position)
    return rows


def total_held(organisation) -> Decimal:
    """Total deposits an organisation holds right now (for the dashboard)."""
    return sum((row.held for row in register(organisation)), start=ZERO)


@dataclass
class QueueRow:
    position: DepositPosition
    leaves_on: date
    days_left: int  # negative once the tenancy has ended
    cancelled: bool = False

    @property
    def member(self):
        return self.position.member

    @property
    def label(self) -> str:
        if self.cancelled:
            return "Tenancy cancelled"
        if self.days_left > 1:
            return f"Ends in {self.days_left} days"
        if self.days_left == 1:
            return "Ends tomorrow"
        if self.days_left == 0:
            return "Ends today"
        if self.days_left == -1:
            return "Ended yesterday"
        return f"Ended {-self.days_left} days ago"

    @property
    def needs_action_now(self) -> bool:
        return self.cancelled or self.days_left < 0


def end_of_term_queue(organisation, on: date | None = None, days: int = QUEUE_DAYS) -> list[QueueRow]:
    """Deposits to deal with: tenants whose tenancy ends in the next ``days`` days or has ended
    (or was cancelled), who paid a deposit whose return hasn't been recorded yet.
    Longest-ended first, then soonest to end."""
    on = on or today()
    members = (
        TenancyMember.objects.filter(tenancy__organisation=organisation)
        .annotate(leaves_on=Coalesce("move_out_date", "tenancy__end_date"))
        .filter(
            Q(
                tenancy__status__in=[Tenancy.Status.ACTIVE, Tenancy.Status.ENDED],
                leaves_on__lte=on + timedelta(days=days),
            )
            | Q(tenancy__status=Tenancy.Status.CANCELLED)
        )
        .select_related("tenant", "room", "tenancy", "tenancy__property")
    )
    rows = []
    for position in positions(members):
        if position.paid <= 0 or position.is_settled:
            continue
        member = position.member
        cancelled = member.tenancy.status == Tenancy.Status.CANCELLED
        leaves_on = min(member.leaves_on, on) if cancelled else member.leaves_on
        rows.append(QueueRow(position, leaves_on, (leaves_on - on).days, cancelled))
    rows.sort(key=lambda row: (row.leaves_on, row.member.tenant.last_name, row.member.pk))
    return rows


def deposit_cap_warning(position: DepositPosition) -> str:
    """Plain-English warning if the deposit is over one month's rent (not legal advice)."""
    member = position.member
    if member.tenancy.rent_frequency == Tenancy.Frequency.CUSTOM:
        return ""
    cap = monthly_equivalent(member.rent_share, member.tenancy.rent_frequency)
    if position.due > cap:
        return (
            f"This deposit ({format_eur(position.due)}) is more than one month's rent ({format_eur(cap)}). "
            "Irish law caps deposits at one month's rent for most tenancies."
        )
    return ""


# --- Timeline -----------------------------------------------------------------------------------------


@dataclass(frozen=True)
class TimelineEvent:
    on: date
    title: str
    detail: str = ""
    amount: Decimal | None = None
    tone: str = ""  # badge key for the marker: held / returned / pending / failed / ""


def timeline(position: DepositPosition) -> list[TimelineEvent]:
    member, record, charge = position.member, position.record, position.charge
    events = []
    if charge is not None:
        events.append(TimelineEvent(charge.due_date, "Deposit due", amount=charge.amount))
        allocations = (
            Allocation.objects.filter(charge=charge).select_related("payment").order_by("payment__received_on", "id")
        )
        for allocation in allocations:
            payment = allocation.payment
            detail = payment.get_method_display()
            if payment.reference:
                detail += f", reference {payment.reference}"
            events.append(TimelineEvent(payment.received_on, "Deposit received", detail, allocation.amount, "held"))
    if record is not None:
        for deduction in record.deductions.all():
            title = "Deduction" if record.returned_on else "Deduction proposed"
            events.append(
                TimelineEvent(
                    timezone.localdate(deduction.created_at), title, deduction.reason, deduction.amount, "pending"
                )
            )
        if record.proposed_at:
            events.append(
                TimelineEvent(timezone.localdate(record.proposed_at), "Return proposed to the tenant", tone="pending")
            )
        if record.disputed_at:
            events.append(TimelineEvent(timezone.localdate(record.disputed_at), "Marked as disputed", tone="failed"))
        if record.returned_on:
            events.append(
                TimelineEvent(
                    record.returned_on,
                    "Deposit returned",
                    record.get_return_method_display(),
                    record.returned_amount,
                    "returned",
                )
            )
    leaves = member.end_date
    events.append(TimelineEvent(leaves, "Tenancy ends" if leaves >= today() else "Tenancy ended"))
    events.sort(key=lambda e: e.on)
    return events


# --- Tenant portal (tenant-safe) ---------------------------------------------------------------------


@dataclass(frozen=True)
class TenantDeduction:
    reason: str
    amount: Decimal
    evidence_url: str  # access-checked download for the tenant, "" if none


@dataclass(frozen=True)
class DepositSummary:
    has_deposit: bool
    status: str
    status_label: str
    badge_key: str
    due: Decimal
    paid: Decimal
    outstanding: Decimal
    held: Decimal
    deductions_shared: bool  # deductions are shown once the landlord proposes the return
    deductions: tuple
    deductions_total: Decimal
    to_return: Decimal | None  # None until the return is proposed
    returned_amount: Decimal | None
    returned_on: date | None
    return_method: str
    payment_reference: str
    statement_url: str  # printable statement for the tenant
    message: str  # a plain-English line about where things stand


def deposit_summary(member: TenancyMember) -> DepositSummary:
    """Where a tenant's deposit stands, for the tenant portal. Only this member's own data; no
    landlord notes; deductions only once the return has been proposed."""
    position = deposit_status(member)
    record = position.record
    shared = position.shared_with_tenant
    deductions = ()
    if shared and record is not None:
        deductions = tuple(
            TenantDeduction(
                reason=d.reason,
                amount=d.amount,
                evidence_url=reverse("deposits:tenant_evidence", args=[d.pk]) if d.evidence else "",
            )
            for d in record.deductions.all()
        )
    return DepositSummary(
        has_deposit=position.status != NO_DEPOSIT,
        status=position.status,
        status_label=position.status_label,
        badge_key=position.badge_key,
        due=position.due,
        paid=position.paid,
        outstanding=position.outstanding,
        held=position.held,
        deductions_shared=shared,
        deductions=deductions,
        deductions_total=position.deductions if shared else ZERO,
        to_return=position.to_return if shared and not position.is_settled else None,
        returned_amount=position.returned if position.is_settled else None,
        returned_on=record.returned_on if record is not None else None,
        return_method=record.get_return_method_display() if record is not None and record.returned_on else "",
        payment_reference=member.payment_reference,
        statement_url=reverse("deposits:tenant_statement", args=[member.pk]),
        message=_tenant_message(position),
    )


def _tenant_message(position: DepositPosition) -> str:
    status = position.status
    if status == NO_DEPOSIT:
        return "There's no deposit on this tenancy."
    if status == Status.AWAITING:
        if position.paid > 0:
            return (
                f"We've received {format_eur(position.paid)} of your {format_eur(position.due)} deposit. "
                f"{format_eur(position.outstanding)} is still due."
            )
        return (
            f"Your deposit of {format_eur(position.due)} is due. Pay it by bank transfer quoting your "
            f"payment reference {position.member.payment_reference}."
        )
    if status == Status.HELD:
        return (
            f"Your landlord is holding your deposit of {format_eur(position.paid)}. It's returned after your "
            "tenancy ends, less any itemised deductions."
        )
    if status == Status.RETURN_PENDING:
        text = f"Your landlord plans to return {format_eur(position.to_return)}"
        if position.deductions:
            text += f" after {format_eur(position.deductions)} of itemised deductions"
        return f"{text}. If you disagree with a deduction, talk to your landlord first; you can also go to the RTB."
    if status == Status.RETURNED:
        return f"Your deposit of {format_eur(position.returned)} was returned on {_day(position.record.returned_on)}."
    if status == Status.PART_RETURNED:
        return (
            f"{format_eur(position.returned)} of your deposit was returned on {_day(position.record.returned_on)}, "
            f"after {format_eur(position.deductions)} of deductions."
        )
    return "Your deposit is in dispute. If it has been referred to the RTB, they'll be in touch with both of you."


def _day(d: date) -> str:
    return f"{d.day} {d:%B %Y}"


def return_message(position: DepositPosition) -> str:
    """Friendly text about a recorded return (for the messaging module)."""
    first = position.member.tenant.first_name
    if not position.is_settled:
        return ""
    text = f"Hi {first}, we've returned {format_eur(position.returned)} of your deposit"
    if position.record.return_method:
        text += f" by {position.record.get_return_method_display().lower()}"
    if position.deductions:
        text += f", after {format_eur(position.deductions)} of itemised deductions"
    return text + ". You can see the full statement in your tenant portal."
