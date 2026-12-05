"""Tenancy domain services. Other apps should use these rather than re-deriving the rules."""

from decimal import Decimal

from django.db import transaction
from django.db.models import Q

from core.utils import academic_year_label, money, split_amount, today

from .models import Tenancy, TenancyMember

ACTIVE = Tenancy.Status.ACTIVE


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
def activate_tenancy(tenancy):
    """Mark a tenancy active and create its deposit and rent charges (idempotent)."""
    from ledger.services import generate_deposit_charges, generate_rent_schedule

    tenancy.status = ACTIVE
    tenancy.save(update_fields=["status", "updated_at"])
    generate_deposit_charges(tenancy)
    generate_rent_schedule(tenancy)
    return tenancy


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
    shares = sum((m.rent_share for m in members), start=Decimal("0"))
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
    return warnings
