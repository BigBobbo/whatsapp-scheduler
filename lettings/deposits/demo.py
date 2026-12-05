"""Demo data: a deposit record for every tenant (synced from the ledger) and one proposed
deduction, for Tadhg's attic room at 22 Castle View. Idempotent."""

from decimal import Decimal

from django.db import transaction

from tenancies.models import Tenancy, TenancyMember

from . import services
from .models import DepositDeduction

DEDUCTION_TENANT = "Tadhg"
DEDUCTION_REASON = "Professional carpet clean after a spill in the attic room (quote on file)"
DEDUCTION_AMOUNT = Decimal("60.00")


@transaction.atomic
def seed(organisation):
    members = (
        TenancyMember.objects.filter(tenancy__organisation=organisation)
        .exclude(tenancy__status__in=[Tenancy.Status.DRAFT, Tenancy.Status.CANCELLED])
        .select_related("tenant", "tenancy")
        .order_by("tenancy__property__name", "room__sort_order", "pk")
    )
    records = {}
    for member in members:
        record = services.sync_record(member)
        if record is not None:
            records[member.pk] = (member, record)

    already = DepositDeduction.objects.filter(
        record__member__tenancy__organisation=organisation, reason=DEDUCTION_REASON
    ).exists()
    if already:
        return
    # Prefer Tadhg; fall back to anyone whose deposit is paid, so the demo always has one.
    candidates = sorted(records.values(), key=lambda pair: pair[0].tenant.first_name != DEDUCTION_TENANT)
    for member, record in candidates:
        position = services.deposit_status(member)
        if position.paid >= DEDUCTION_AMOUNT and not position.is_settled:
            owner = organisation.memberships.select_related("user").order_by("created_at").first()
            services.add_deduction(
                record,
                reason=DEDUCTION_REASON,
                amount=DEDUCTION_AMOUNT,
                user=owner.user if owner else None,
            )
            return
