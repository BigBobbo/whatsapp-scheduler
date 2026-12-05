"""Tenancy domain services. Other apps should use these rather than re-deriving the rules.

Sections: who lives where, creating and activating tenancies, status changes, changing who is on a
tenancy (add, remove, replace), tenants (search, phone numbers, quick add) and portal invitations.

Functions that can refuse an action raise ``TenancyError`` / ``InvitationError`` with a message
that is safe to show to the user as-is.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.mail import send_mail
from django.db import models, transaction
from django.db.models import ProtectedError, Q, Value
from django.db.models.functions import Replace
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from core.utils import add_months, academic_year_label, daterange_overlap, money, split_amount, today

from .models import Tenancy, TenancyMember, Tenant, TenantInvitation

logger = logging.getLogger(__name__)

ACTIVE = Tenancy.Status.ACTIVE
DRAFT = Tenancy.Status.DRAFT
AWAITING = Tenancy.Status.AWAITING_SIGNATURE
ENDED = Tenancy.Status.ENDED
CANCELLED = Tenancy.Status.CANCELLED
# Before activation, dates, money and tenants can still change freely (no charges exist yet).
PRE_START = (DRAFT, AWAITING)
ZERO = Decimal("0.00")


class TenancyError(ValueError):
    """An action that isn't possible for this tenancy right now. The message is user-facing."""


class InvitationError(ValueError):
    """An invitation that can't be sent or accepted. The message is user-facing."""


def _day(d: date) -> str:
    """5 Dec 2026 (no leading zero), for messages."""
    return f"{d.day} {d:%b %Y}"


# --- Who lives where ---------------------------------------------------------------------------


def members_for_user(user):
    """Every tenancy membership linked to a signed-in tenant user (cancelled tenancies excluded)."""
    return (
        TenancyMember.objects.filter(tenant__user=user)
        .exclude(tenancy__status=Tenancy.Status.CANCELLED)
        .select_related("tenancy", "tenancy__property", "tenancy__organisation", "tenant", "room")
    )


def current_member_for_user(user, on=None):
    """The membership a tenant most likely means: current, else the next upcoming, else the latest."""
    on = on or today()
    members = list(members_for_user(user))
    if not members:
        return None
    current = [m for m in members if m.tenancy.status == ACTIVE and m.start_date <= on <= m.end_date]
    if current:
        return max(current, key=lambda m: m.start_date)
    upcoming = [m for m in members if m.start_date > on]
    if upcoming:
        return min(upcoming, key=lambda m: m.start_date)
    return max(members, key=lambda m: m.end_date)


def active_members(*, organisation=None, property=None, tenancy=None, on=None):
    """Members living in (or liable for) a property on a given day, on active tenancies."""
    on = on or today()
    qs = TenancyMember.objects.filter(
        tenancy__status=ACTIVE,
        tenancy__start_date__lte=on,
        tenancy__end_date__gte=on,
    )
    qs = qs.filter(Q(move_in_date__isnull=True) | Q(move_in_date__lte=on))
    qs = qs.filter(Q(move_out_date__isnull=True) | Q(move_out_date__gte=on))
    if organisation is not None:
        qs = qs.filter(tenancy__organisation=organisation)
    if property is not None:
        qs = qs.filter(tenancy__property=property)
    if tenancy is not None:
        qs = qs.filter(tenancy=tenancy)
    return qs.select_related("tenancy", "tenancy__property", "tenant", "room")


def pick_membership(memberships, on=None):
    """From one tenant's memberships: the current one, else the next upcoming, else the latest.

    Cancelled tenancies are ignored. Works on a prefetched list, so list pages stay cheap.
    """
    on = on or today()
    members = [m for m in memberships if m.tenancy.status != CANCELLED]
    if not members:
        return None
    current = [m for m in members if m.tenancy.status == ACTIVE and m.start_date <= on <= m.end_date]
    if current:
        return max(current, key=lambda m: m.start_date)
    upcoming = [m for m in members if m.start_date > on]
    if upcoming:
        return min(upcoming, key=lambda m: m.start_date)
    return max(members, key=lambda m: m.end_date)


def final_lineup(tenancy, members=None):
    """Members still on the tenancy at its end (leavers replaced mid-way are excluded).

    The agreement's ``rent_amount`` is the total of these members' shares.
    """
    members = list(members if members is not None else tenancy.members.all())
    return [m for m in members if m.move_out_date is None or m.move_out_date >= tenancy.end_date]


def academic_year_dates(on=None) -> tuple[date, date]:
    """1 September to 31 May of the academic year containing ``on`` (as ``academic_year_label``)."""
    start_year = int(academic_year_label(on or today())[:4])
    return date(start_year, 9, 1), date(start_year + 1, 5, 31)


def display_status(tenancy, on=None) -> str:
    """Status for badges: an active tenancy whose end date has passed shows as ended."""
    if tenancy.status == ACTIVE and tenancy.end_date < (on or today()):
        return ENDED
    return tenancy.status


def tenancy_timing(tenancy, on=None) -> str:
    """"current", "upcoming", "past" or "cancelled", for grouping tenancies on a page."""
    on = on or today()
    if tenancy.status == CANCELLED:
        return "cancelled"
    if tenancy.status == ENDED or tenancy.end_date < on:
        return "past"
    if tenancy.status == ACTIVE and tenancy.start_date <= on:
        return "current"
    return "upcoming"


def is_editable(tenancy) -> bool:
    """Dates, money and tenants can change freely until the tenancy is activated."""
    return tenancy.status in PRE_START


# --- Creating and activating -------------------------------------------------------------------


@transaction.atomic
def create_tenancy(
    *,
    property,
    kind,
    start_date,
    end_date,
    members,
    rent_amount=None,
    deposit_amount=None,
    rent_frequency=Tenancy.Frequency.MONTHLY,
    academic_year="",
    status=Tenancy.Status.DRAFT,
    **extra,
):
    """Create a tenancy and its members.

    ``members`` is a list of dicts: ``{"tenant", "room"?, "rent_share"?, "deposit_share"?, "is_lead"?}``.
    Missing shares are split equally (to the cent) from ``rent_amount`` / ``deposit_amount``; if
    ``rent_amount`` is omitted it is the sum of the given shares.
    """
    if not members:
        raise ValueError("A tenancy needs at least one tenant")
    given_rent = [m.get("rent_share") for m in members]
    if rent_amount is None:
        if any(share is None for share in given_rent):
            raise ValueError("Give rent_amount or a rent_share for every member")
        rent_amount = sum((money(s) for s in given_rent), start=Decimal("0"))
    rent_split = split_amount(rent_amount, len(members))
    deposit_amount = money(deposit_amount if deposit_amount is not None else 0)
    deposit_split = split_amount(deposit_amount, len(members))

    tenancy = Tenancy.objects.create(
        organisation=property.organisation,
        property=property,
        kind=kind,
        status=status,
        academic_year=academic_year or academic_year_label(start_date),
        start_date=start_date,
        end_date=end_date,
        rent_frequency=rent_frequency,
        rent_amount=money(rent_amount),
        deposit_amount=deposit_amount,
        **extra,
    )
    for index, spec in enumerate(members):
        TenancyMember.objects.create(
            tenancy=tenancy,
            tenant=spec["tenant"],
            room=spec.get("room"),
            rent_share=money(spec["rent_share"]) if spec.get("rent_share") is not None else rent_split[index],
            deposit_share=(
                money(spec["deposit_share"]) if spec.get("deposit_share") is not None else deposit_split[index]
            ),
            is_lead=spec.get("is_lead", index == 0),
            move_in_date=spec.get("move_in_date"),
            move_out_date=spec.get("move_out_date"),
        )
    return tenancy


@transaction.atomic
def create_tenancies(
    *,
    property,
    kind,
    start_date,
    end_date,
    agreements,
    rent_frequency=Tenancy.Frequency.MONTHLY,
    notes="",
):
    """Create tenancies from the one-page form: one joint lease, or one lease per room.

    ``agreements`` is a list of ``{"rent_amount", "deposit_amount", "members": [...]}``, one per
    tenancy to create. Member dicts are as for ``create_tenancy``, except that instead of
    ``"tenant"`` they may give ``"new_tenant": {"first_name", "last_name", "email"?, "phone"?}``
    to add the tenant on the fly. Returns the new (draft) tenancies.
    """
    if not agreements:
        raise ValueError("Nothing to create")
    created = []
    for agreement in agreements:
        members = []
        for spec in agreement["members"]:
            spec = dict(spec)
            new_tenant = spec.pop("new_tenant", None)
            if new_tenant:
                spec["tenant"] = quick_add_tenant(property.organisation, **new_tenant)
            if spec["tenant"].organisation_id != property.organisation_id:
                raise ValueError("Tenant belongs to another organisation")
            if spec.get("room") is not None and spec["room"].property_id != property.pk:
                raise ValueError("Room belongs to another property")
            members.append(spec)
        created.append(
            create_tenancy(
                property=property,
                kind=kind,
                start_date=start_date,
                end_date=end_date,
                rent_frequency=rent_frequency,
                rent_amount=agreement.get("rent_amount"),
                deposit_amount=agreement.get("deposit_amount"),
                members=members,
                notes=notes,
            )
        )
    return created


@transaction.atomic
def activate_tenancy(tenancy):
    """Mark a tenancy active and create its deposit and rent charges (idempotent)."""
    from ledger.services import generate_deposit_charges, generate_rent_schedule

    tenancy.status = ACTIVE
    tenancy.save(update_fields=["status", "updated_at"])
    generate_deposit_charges(tenancy)
    generate_rent_schedule(tenancy)
    return tenancy


def activation_problems(tenancy) -> list[str]:
    """Reasons a tenancy can't be activated yet (empty when it can)."""
    if tenancy.status == ACTIVE:
        return ["This tenancy is already active."]
    if tenancy.status not in PRE_START:
        return [f"A tenancy that is {tenancy.get_status_display().lower()} can't be activated."]
    problems = []
    if not tenancy.members.exists():
        problems.append("Add at least one tenant first.")
    if tenancy.rent_frequency != Tenancy.Frequency.CUSTOM and tenancy.rent_amount <= 0:
        problems.append("Set the rent first.")
    return problems


def activate_with_checks(tenancy):
    """Activate a draft or awaiting-signature tenancy (creates its charges), or raise TenancyError."""
    problems = activation_problems(tenancy)
    if problems:
        raise TenancyError(problems[0])
    return activate_tenancy(tenancy)


@dataclass
class ActivationPreview:
    """What activating a tenancy will charge, for the confirmation page."""

    periods: int
    first_due: date | None
    custom: bool
    rows: list = field(default_factory=list)  # dicts: member, rent_charges, first_due, deposit

    @property
    def rent_charges(self) -> int:
        return sum(row["rent_charges"] for row in self.rows)

    @property
    def deposit_total(self) -> Decimal:
        return sum((row["deposit"] for row in self.rows), start=ZERO)


def activation_preview(tenancy) -> ActivationPreview:
    from ledger.services import rent_periods

    periods = rent_periods(tenancy)
    preview = ActivationPreview(
        periods=len(periods),
        first_due=periods[0].start if periods else None,
        custom=tenancy.rent_frequency == Tenancy.Frequency.CUSTOM,
    )
    for member in tenancy.members.select_related("tenant", "room"):
        covered = [
            p for p in periods if daterange_overlap(p.start, p.end, member.start_date, member.end_date) is not None
        ]
        preview.rows.append(
            {
                "member": member,
                "rent_charges": len(covered),
                "first_due": max(covered[0].start, member.start_date) if covered else None,
                "deposit": money(member.deposit_share),
            }
        )
    return preview


# --- Status changes -----------------------------------------------------------------------------


def mark_awaiting_signature(tenancy):
    if tenancy.status != DRAFT:
        raise TenancyError("Only a draft tenancy can be marked as awaiting signature.")
    if not tenancy.members.exists():
        raise TenancyError("Add at least one tenant first.")
    tenancy.status = AWAITING
    tenancy.save(update_fields=["status", "updated_at"])
    return tenancy


def cancel_tenancy(tenancy):
    """Cancel a tenancy that was never activated (no charges exist for it)."""
    if tenancy.status not in PRE_START:
        raise TenancyError("Only a tenancy that hasn't been activated can be cancelled. End it instead.")
    tenancy.status = CANCELLED
    tenancy.save(update_fields=["status", "updated_at"])
    return tenancy


@dataclass
class ScheduleChange:
    """What a change of dates did to the rent schedule."""

    removed: int = 0  # rent charges removed
    added: list = field(default_factory=list)  # charges (re)created, e.g. a pro rata final period


def _release_rent_after(members, last_day) -> int:
    """Remove members' rent charges for any period that runs past ``last_day``.

    ``generate_rent_schedule`` then recreates the period that ``last_day`` falls in, pro rata.
    Money already allocated to removed charges becomes credit on the payment again and is
    re-applied oldest-first by ``generate_rent_schedule`` (via ``apply_credit``).
    """
    from ledger.models import Charge

    charges = Charge.objects.filter(member__in=list(members), kind=Charge.Kind.RENT, period_end__gt=last_day)
    count = charges.count()
    try:
        charges.delete()
    except ProtectedError as exc:  # another module's records point at those charges
        raise TenancyError(
            "Some of the rent after that day is linked to other records, so it can't be removed automatically."
        ) from exc
    return count


@transaction.atomic
def end_tenancy(tenancy, last_day=None) -> ScheduleChange:
    """End an active tenancy, by default on its scheduled end date.

    An earlier ``last_day`` shortens the tenancy: rent for later periods is removed and the period
    it falls in is recharged pro rata (if ``prorate_final_period``). The status becomes "ended"
    when ``last_day`` is today or earlier; a future last day keeps it active until then.
    """
    from ledger.services import generate_rent_schedule

    if tenancy.status != ACTIVE:
        raise TenancyError("Only an active tenancy can be ended.")
    last_day = last_day or tenancy.end_date
    if last_day < tenancy.start_date:
        raise TenancyError(f"The last day can't be before the tenancy started ({_day(tenancy.start_date)}).")
    if last_day > tenancy.end_date:
        raise TenancyError(f"The last day can't be after the tenancy's end date ({_day(tenancy.end_date)}).")
    change = ScheduleChange()
    if last_day < tenancy.end_date:
        members = list(tenancy.members.all())
        for member in members:
            if member.move_out_date and member.move_out_date > last_day:
                member.move_out_date = last_day
                member.save(update_fields=["move_out_date"])
        tenancy.end_date = last_day
        tenancy.save(update_fields=["end_date", "updated_at"])
        change.removed = _release_rent_after(members, last_day)
        change.added = generate_rent_schedule(tenancy)
    if last_day <= today():
        tenancy.status = ENDED
        tenancy.save(update_fields=["status", "updated_at"])
    return change


# --- Who is on a tenancy -----------------------------------------------------------------------


def _charge_deposit(member):
    """Charge a newly added member's deposit (the same charge activation creates)."""
    from ledger.models import Charge
    from ledger.services import add_charge

    if member.deposit_share <= 0 or member.charges.filter(kind=Charge.Kind.DEPOSIT).exists():
        return None
    return add_charge(
        member, kind=Charge.Kind.DEPOSIT, description="Deposit", amount=member.deposit_share, due_date=member.start_date
    )


def _records_deleted_with(instance) -> list[str]:
    """Names of other records (in any app) that deleting ``instance`` would delete or be blocked by."""
    names = []
    for rel in instance._meta.related_objects:
        if rel.on_delete not in (models.CASCADE, models.PROTECT, models.RESTRICT):
            continue
        if rel.related_model._base_manager.filter(**{rel.field.name: instance}).exists():
            names.append(str(rel.related_model._meta.verbose_name_plural))
    return names


def _check_newcomer(tenancy, tenant, room):
    if tenant.organisation_id != tenancy.organisation_id:
        raise TenancyError("That tenant belongs to another organisation.")
    if tenancy.members.filter(tenant=tenant).exists():
        raise TenancyError(f"{tenant.full_name} is already on this tenancy.")
    if room is not None and room.property_id != tenancy.property_id:
        raise TenancyError("That room is in a different property.")


def ensure_lead(tenancy):
    """Make sure someone in the final line-up is the lead tenant."""
    members = list(tenancy.members.select_related("room").order_by("room__sort_order", "id"))
    lineup = final_lineup(tenancy, members)
    if lineup and not any(m.is_lead for m in lineup):
        TenancyMember.objects.filter(tenancy=tenancy).update(is_lead=False)
        TenancyMember.objects.filter(pk=lineup[0].pk).update(is_lead=True)


@transaction.atomic
def add_member(
    tenancy, *, tenant, rent_share, room=None, deposit_share=ZERO, move_in_date=None, is_lead=False,
    split_rent_equally=False,
):
    """Add a tenant to a tenancy.

    Before activation the agreement rent grows by their share (or, with ``split_rent_equally``,
    the current total is re-split between everyone). On an active tenancy they join from
    ``move_in_date`` (default today), are charged their deposit, and rent pro rata for their first
    period; the agreement rent grows by their share.
    """
    from ledger.services import generate_rent_schedule

    if tenancy.status not in (*PRE_START, ACTIVE):
        raise TenancyError("Tenants can't be added to an ended or cancelled tenancy.")
    if tenancy.kind == Tenancy.Kind.INDIVIDUAL and final_lineup(tenancy):
        raise TenancyError("A room lease is for one tenant. Create a separate room lease for them instead.")
    _check_newcomer(tenancy, tenant, room)
    active = tenancy.status == ACTIVE
    if active and move_in_date is None:
        move_in_date = max(today(), tenancy.start_date)
    if move_in_date is not None and not tenancy.start_date <= move_in_date <= tenancy.end_date:
        raise TenancyError(
            f"The move-in date must be between {_day(tenancy.start_date)} and {_day(tenancy.end_date)}."
        )
    if move_in_date == tenancy.start_date:
        move_in_date = None  # blank means "from the start"
    if is_lead:
        tenancy.members.update(is_lead=False)
    member = TenancyMember.objects.create(
        tenancy=tenancy,
        tenant=tenant,
        room=room,
        rent_share=money(rent_share or 0),
        deposit_share=money(deposit_share or 0),
        is_lead=is_lead,
        move_in_date=move_in_date,
    )
    if split_rent_equally and not active:
        split_shares_equally(tenancy, rent=True, deposit=False)
    else:
        tenancy.rent_amount = money(tenancy.rent_amount + member.rent_share)
    tenancy.deposit_amount = money(tenancy.deposit_amount + member.deposit_share)
    tenancy.save(update_fields=["rent_amount", "deposit_amount", "updated_at"])
    ensure_lead(tenancy)
    if active:
        _charge_deposit(member)
        generate_rent_schedule(tenancy, members=[member])
    member.refresh_from_db()
    return member


@transaction.atomic
def remove_member(member):
    """Take a tenant off a tenancy that hasn't been activated. The agreement totals drop by their shares."""
    tenancy = member.tenancy
    if not is_editable(tenancy):
        raise TenancyError("Tenants can only be removed before the tenancy is activated.")
    if not tenancy.members.exclude(pk=member.pk).exists():
        raise TenancyError("A tenancy needs at least one tenant. Cancel the tenancy instead.")
    if member.payments.exists():
        raise TenancyError(f"{member.tenant.full_name} has payments recorded, so they can't be removed.")
    linked = _records_deleted_with(member)
    if linked:
        raise TenancyError(
            f"{member.tenant.full_name} has {', '.join(linked)} linked to this tenancy, so they can't be removed."
        )
    tenancy.rent_amount = money(max(tenancy.rent_amount - member.rent_share, ZERO))
    tenancy.deposit_amount = money(max(tenancy.deposit_amount - member.deposit_share, ZERO))
    try:
        member.delete()
    except ProtectedError as exc:
        raise TenancyError(f"{member.tenant.full_name} has other records linked to this tenancy.") from exc
    tenancy.save(update_fields=["rent_amount", "deposit_amount", "updated_at"])
    ensure_lead(tenancy)
    return tenancy


@transaction.atomic
def replace_member(member, *, move_out_date, replacement=None):
    """A housemate leaves an active tenancy early, optionally replaced by someone new.

    - The leaver's rent stops after ``move_out_date``: rent for later periods is removed and the
      period they leave in is recharged pro rata. Anything they'd paid towards removed charges
      becomes credit on their account.
    - ``replacement`` (optional) is ``{"tenant", "room"?, "move_in_date", "rent_share",
      "deposit_share"?, "is_lead"?}``. They get their own payment reference, a deposit charge,
      and rent from their move-in date (pro rata for the first period).
    - The agreement's rent and deposit totals change by the difference in shares.

    Returns the replacement's membership (or None).
    """
    from ledger.services import generate_rent_schedule

    tenancy = member.tenancy
    if tenancy.status != ACTIVE:
        raise TenancyError("Housemates can only be replaced on an active tenancy.")
    if member.move_out_date is not None:
        raise TenancyError(f"{member.tenant.full_name} already moved out on {_day(member.move_out_date)}.")
    if not member.start_date <= move_out_date < tenancy.end_date:
        raise TenancyError(
            f"The last day must be between {_day(member.start_date)} and {_day(tenancy.end_date)} "
            "(on the end date itself, just end the tenancy)."
        )
    new_member = None
    if replacement:
        tenant = replacement["tenant"]
        room = replacement.get("room")
        move_in_date = replacement["move_in_date"]
        _check_newcomer(tenancy, tenant, room)
        if not move_out_date <= move_in_date <= tenancy.end_date:
            raise TenancyError(
                f"{tenant.full_name} can move in from {_day(move_out_date)} to {_day(tenancy.end_date)}."
            )

    member.move_out_date = move_out_date
    if replacement and replacement.get("is_lead"):
        tenancy.members.update(is_lead=False)
        member.is_lead = False
    member.save(update_fields=["move_out_date", "is_lead"])
    _release_rent_after([member], move_out_date)
    tenancy.rent_amount = money(max(tenancy.rent_amount - member.rent_share, ZERO))
    tenancy.deposit_amount = money(max(tenancy.deposit_amount - member.deposit_share, ZERO))

    if replacement:
        new_member = TenancyMember.objects.create(
            tenancy=tenancy,
            tenant=replacement["tenant"],
            room=replacement.get("room"),
            rent_share=money(replacement["rent_share"]),
            deposit_share=money(replacement.get("deposit_share") or 0),
            is_lead=bool(replacement.get("is_lead")),
            move_in_date=replacement["move_in_date"],
        )
        tenancy.rent_amount = money(tenancy.rent_amount + new_member.rent_share)
        tenancy.deposit_amount = money(tenancy.deposit_amount + new_member.deposit_share)
        _charge_deposit(new_member)
    tenancy.save(update_fields=["rent_amount", "deposit_amount", "updated_at"])
    ensure_lead(tenancy)
    generate_rent_schedule(tenancy, members=[m for m in (member, new_member) if m is not None])
    return new_member


def split_shares_equally(tenancy, *, rent=True, deposit=True):
    """Re-split the agreement's rent and/or deposit equally (to the cent) across the final line-up."""
    members = final_lineup(tenancy, tenancy.members.select_related("room").order_by("room__sort_order", "id"))
    if not members:
        return
    rent_parts = split_amount(tenancy.rent_amount, len(members))
    deposit_parts = split_amount(tenancy.deposit_amount, len(members))
    for member, rent_share, deposit_share in zip(members, rent_parts, deposit_parts):
        fields = []
        if rent:
            member.rent_share = rent_share
            fields.append("rent_share")
        if deposit:
            member.deposit_share = deposit_share
            fields.append("deposit_share")
        if fields:
            member.save(update_fields=fields)


# --- Checks -----------------------------------------------------------------------------------


def monthly_equivalent(amount, frequency):
    """Rent per month for comparing against one-month caps (weekly x 52 / 12)."""
    amount = money(amount)
    if frequency == Tenancy.Frequency.WEEKLY:
        return money(amount * 52 / 12)
    return amount


def compliance_warnings(tenancy):
    """Plain-English warnings about a tenancy's terms. Not legal advice; see the research notes."""
    warnings = []
    members = list(tenancy.members.all())
    # Housemates who left mid-tenancy (and were replaced) no longer count towards the agreement rent.
    shares = sum((m.rent_share for m in final_lineup(tenancy, members)), start=Decimal("0"))
    if members and money(shares) != money(tenancy.rent_amount):
        warnings.append(
            f"Tenants' rent shares add up to €{shares:,.2f} but the agreement rent is €{tenancy.rent_amount:,.2f}."
        )
    for m in members:
        cap = monthly_equivalent(m.rent_share, tenancy.rent_frequency)
        if tenancy.rent_frequency != Tenancy.Frequency.CUSTOM and m.deposit_share > cap:
            warnings.append(
                f"{m.tenant.full_name}'s deposit (€{m.deposit_share:,.2f}) is more than one month's rent "
                f"(€{cap:,.2f}). Irish law caps deposits at one month's rent for most tenancies."
            )
    if tenancy.status == ACTIVE and not tenancy.rtb_registration_number:
        warnings.append("No RTB registration number recorded. Tenancies must be registered with the RTB.")
    warnings.extend(_irish_rule_warnings(tenancy, members))
    return warnings


# Rules for tenancies created on or after 1 March 2026 (Residential Tenancies (Miscellaneous
# Provisions) Act 2026). Sources and caveats: docs/research/ (B4a notes and verification).
NEW_REGIME_START = date(2026, 3, 1)


def _irish_rule_warnings(tenancy, members, on=None):
    from ledger.models import Charge

    on = on or today()
    out = []
    if tenancy.rent_frequency == Tenancy.Frequency.CUSTOM:
        for m in members:
            dues = sorted(
                Charge.objects.filter(member=m, kind=Charge.Kind.RENT, is_waived=False).values_list("due_date", flat=True)
            )
            gaps = [(b - a).days for a, b in zip(dues, dues[1:])]
            if (dues and len(dues) == 1 and (tenancy.end_date - tenancy.start_date).days > 35) or any(g > 35 for g in gaps):
                out.append(
                    f"{m.tenant.full_name}'s instalments cover more than a month at a time. Irish law (RTA 2004 s.19B) "
                    "doesn't allow requiring more than one month's rent in advance, except in student-specific "
                    "accommodation where the student chooses to prepay. Bill private houses monthly."
                )
                break
    if tenancy.start_date >= NEW_REGIME_START and tenancy.status in (
        Tenancy.Status.DRAFT, Tenancy.Status.AWAITING_SIGNATURE, ACTIVE
    ) and on <= tenancy.start_date + timedelta(days=31):
        out.append(
            "New tenancies need a rent-setting notice for the tenant at the start (with 3 comparable rents from the "
            "RTB Rent Register), and a copy to the RTB within one month."
        )
    if tenancy.status == ACTIVE and tenancy.start_date >= NEW_REGIME_START:
        six_months = add_months(tenancy.start_date, 6)
        if on <= six_months <= on + timedelta(days=60):
            out.append(
                f"This tenancy reaches 6 months on {six_months:%d %B %Y}. After that the tenants get security of "
                "tenure, and ending it needs a statutory ground. Check notice periods before then if needed."
            )
    return out


def occupancy_warnings(tenancy):
    """Rooms on this tenancy that are let to someone else, on another live tenancy, for overlapping dates."""
    if tenancy.status == CANCELLED:
        return []
    members = [m for m in tenancy.members.select_related("room", "tenant") if m.room_id]
    if not members:
        return []
    others = (
        TenancyMember.objects.filter(room_id__in={m.room_id for m in members})
        .exclude(tenancy=tenancy)
        .exclude(tenancy__status=CANCELLED)
        .select_related("tenant", "room", "tenancy", "tenancy__property")
    )
    warnings = []
    for member in members:
        for other in others:
            if other.room_id != member.room_id:
                continue
            if daterange_overlap(member.start_date, member.end_date, other.start_date, other.end_date):
                warnings.append(
                    f"{member.room.name} is also let to {other.tenant.full_name} from {_day(other.start_date)} "
                    f"to {_day(other.end_date)} on another tenancy ({other.tenancy.get_status_display().lower()})."
                )
    return warnings


# --- Tenants ----------------------------------------------------------------------------------

_PHONE_JUNK = re.compile(r"[\s\-().]")
PHONE_PATTERN = re.compile(r"^\+[1-9]\d{6,14}$")


def normalise_phone(value) -> str:
    """Tidy a phone number for WhatsApp and SMS: "085 123 4567" -> "+353851234567".

    Irish numbers written with a leading 0 get +353; "00" becomes "+". Anything else is kept as
    typed (without spaces), so check the result against ``PHONE_PATTERN`` before relying on it.
    """
    compact = _PHONE_JUNK.sub("", (value or "").strip())
    if not compact:
        return ""
    if compact.startswith("00"):
        compact = "+" + compact[2:]
    elif compact.startswith("0") and compact.isdigit():
        compact = "+353" + compact[1:]
    elif compact.startswith("353") and compact.isdigit():
        compact = "+" + compact
    return compact


def search_tenants(organisation, query=""):
    """Tenants of an organisation matching every word of ``query`` (name, email, phone or college)."""
    qs = Tenant.objects.filter(organisation=organisation).annotate(
        phone_compact=Replace(Replace("phone", Value(" "), Value("")), Value("-"), Value(""))
    )
    query = (query or "").strip()
    if not query:
        return qs
    if re.fullmatch(r"[\d\s()+\-]{5,}", query):
        terms = [_PHONE_JUNK.sub("", query)]  # a phone number typed with spaces is one term
    else:
        terms = query.split()
    for term in terms:
        condition = (
            Q(first_name__icontains=term)
            | Q(last_name__icontains=term)
            | Q(email__icontains=term)
            | Q(college__icontains=term)
            | Q(phone_compact__icontains=term)
        )
        digits = re.sub(r"\D", "", term)
        if len(digits) >= 4 and digits.startswith("0") and not digits.startswith("00"):
            condition |= Q(phone_compact__contains="353" + digits[1:])
        qs = qs.filter(condition)
    return qs


def quick_add_tenant(organisation, *, first_name, last_name, email="", phone=""):
    """Add a tenant with just the basics (from the tenancy form); details can be filled in later."""
    email = (email or "").strip().lower()
    phone = normalise_phone(phone)
    return Tenant.objects.create(
        organisation=organisation,
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        email=email,
        phone=phone,
        preferred_channel=Tenant.Channel.WHATSAPP if phone and not email else Tenant.Channel.EMAIL,
    )


def portal_status(tenant) -> str:
    """"active" (has a login), "invited" (a valid invitation is waiting) or "none"."""
    if tenant.user_id:
        return "active"
    if pending_invitation(tenant) is not None:
        return "invited"
    return "none"


# --- Portal invitations -----------------------------------------------------------------------


def invitation_url(invitation) -> str:
    """The absolute link a tenant opens to accept an invitation."""
    return settings.SITE_URL + reverse("tenancies:invite_accept", args=[invitation.token])


def pending_invitation(tenant):
    """The tenant's most recent invitation that can still be used, if any."""
    return (
        TenantInvitation.objects.filter(tenant=tenant, accepted_at__isnull=True, expires_at__gt=timezone.now())
        .order_by("-created_at")
        .first()
    )


def revoke_pending_invitations(tenant, *, keep=None) -> int:
    """Expire a tenant's unused invitations, e.g. after a new one is sent or their email changes."""
    now = timezone.now()
    qs = TenantInvitation.objects.filter(tenant=tenant, accepted_at__isnull=True, expires_at__gt=now)
    if keep is not None:
        qs = qs.exclude(pk=keep.pk)
    return qs.update(expires_at=now)


def invitation_state(invitation) -> str:
    """"valid", "used", "expired" or "linked" (the tenant already has a login)."""
    if invitation.accepted_at is not None:
        return "used"
    if invitation.expires_at <= timezone.now():
        return "expired"
    if invitation.tenant.user_id is not None:
        return "linked"
    return "valid"


def invitation_home(tenant):
    member = pick_membership(tenant.tenancy_memberships.select_related("tenancy", "tenancy__property", "room"))
    return member.tenancy.property.name if member else ""


def invite_tenant(tenant, *, invited_by=None, send=True):
    """Create a portal invitation (replacing any unused one) and email the link.

    Returns ``(invitation, emailed)``. The link also works when pasted into WhatsApp, so a failed
    email is reported rather than raised.
    """
    if tenant.user_id:
        raise InvitationError(f"{tenant.full_name} can already log in to the tenant portal.")
    email = (tenant.email or "").strip().lower()
    if not email:
        raise InvitationError(f"Add an email address for {tenant.full_name} first. It becomes their login.")
    with transaction.atomic():
        revoke_pending_invitations(tenant)
        invitation = TenantInvitation.objects.create(tenant=tenant, email=email, created_by=invited_by)
    emailed = send_invitation_email(invitation) if send else False
    return invitation, emailed


def send_invitation_email(invitation) -> bool:
    tenant = invitation.tenant
    organisation = " ".join(tenant.organisation.name.split())  # no newlines in the subject
    home = invitation_home(tenant)
    context = {
        "tenant": tenant,
        "organisation": organisation,
        "home": home,
        "url": invitation_url(invitation),
        "expires": timezone.localtime(invitation.expires_at).date(),
    }
    subject = f"Set up your tenant portal for {' '.join(home.split()) or organisation}"
    body = render_to_string("tenancies/emails/invitation.txt", context)
    try:
        send_mail(subject, body, None, [invitation.email])
    except Exception:  # noqa: BLE001 - mail servers fail in many ways; the link can still be shared
        logger.exception("Could not email tenant invitation %s", invitation.pk)
        return False
    return True


@transaction.atomic
def accept_invitation(invitation, user):
    """Link the invited tenant to ``user`` (whose email must match) and use up the invitation."""
    invitation = TenantInvitation.objects.select_for_update().select_related("tenant").get(pk=invitation.pk)
    if invitation.accepted_at is not None:
        raise InvitationError("This invitation has already been used.")
    if invitation.expires_at <= timezone.now():
        raise InvitationError("This invitation has expired.")
    if (user.email or "").lower() != invitation.email.lower():
        raise InvitationError("This invitation is for a different email address.")
    tenant = Tenant.objects.select_for_update().get(pk=invitation.tenant_id)
    if tenant.user_id is not None and tenant.user_id != user.pk:
        raise InvitationError("This tenant is already linked to another login.")
    tenant.user = user
    tenant.save(update_fields=["user"])
    invitation.accepted_at = timezone.now()
    invitation.save(update_fields=["accepted_at"])
    revoke_pending_invitations(tenant)
    return tenant


@transaction.atomic
def create_user_from_invitation(invitation, *, password):
    """Create the tenant's login (email from the invitation) and accept the invitation."""
    from accounts.models import User

    if User.objects.filter(email__iexact=invitation.email).exists():
        raise InvitationError("There's already an account with this email address. Log in to accept the invitation.")
    tenant = invitation.tenant
    user = User.objects.create_user(
        email=invitation.email,
        password=password,
        first_name=tenant.first_name,
        last_name=tenant.last_name,
        phone=tenant.phone,
    )
    accept_invitation(invitation, user)
    return user
