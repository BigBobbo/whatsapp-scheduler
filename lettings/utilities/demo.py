"""Demo data: two electricity bills for 14 College Road recharged equally (most shares paid),
a broadband bill the landlord pays, and monthly meter readings. Idempotent.

Dates follow the demo tenancy's academic year; anything dated after today is skipped.
"""

from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction

from core.utils import today
from ledger.services import allocate_payment, record_payment
from properties.models import Property
from tenancies.models import Tenancy

from . import services
from .models import MeterReading, UtilityBill

HOUSE = "14 College Road"

Kind = UtilityBill.Kind
Method = UtilityBill.SplitMethod


def _bills(year):
    return [
        {
            "kind": Kind.ELECTRICITY,
            "supplier": "Electric Ireland",
            "account_number": "910 234 567",
            "period_start": date(year, 9, 1),
            "period_end": date(year, 9, 30),
            "amount": Decimal("211.65"),
            "issued_on": date(year, 10, 3),
            "due_date": date(year, 10, 17),
            "split_method": Method.EQUAL,
            "notes": "Smart meter, monthly bill. 489 kWh.",
            "paid_by": {"Aoife", "Cian", "Saoirse", "Niamh"},
        },
        {
            "kind": Kind.ELECTRICITY,
            "supplier": "Electric Ireland",
            "account_number": "910 234 567",
            "period_start": date(year, 10, 1),
            "period_end": date(year, 10, 31),
            "amount": Decimal("254.37"),
            "issued_on": date(year, 11, 4),
            "due_date": date(year, 11, 18),
            "split_method": Method.EQUAL,
            "notes": "Smart meter, monthly bill. 599 kWh.",
            "paid_by": {"Aoife", "Saoirse"},
        },
        {
            "kind": Kind.BROADBAND,
            "supplier": "Virgin Media",
            "account_number": "VM-55120",
            "period_start": date(year, 11, 1),
            "period_end": date(year, 11, 30),
            "amount": Decimal("60.00"),
            "issued_on": date(year, 12, 1),
            "due_date": None,
            "split_method": Method.LANDLORD_PAYS,
            "notes": "Broadband is included in the rent.",
            "paid_by": set(),
        },
    ]


def _readings(year):
    return [
        (date(year, 9, 1), Decimal("48213"), "Move-in reading"),
        (date(year, 10, 1), Decimal("48702"), ""),
        (date(year, 11, 1), Decimal("49301"), ""),
        (date(year, 12, 1), Decimal("49987"), ""),
    ]


@transaction.atomic
def seed(organisation):
    prop = Property.objects.filter(organisation=organisation, name=HOUSE).first()
    if prop is None:
        return
    tenancy = (
        Tenancy.objects.filter(property=prop, status=Tenancy.Status.ACTIVE).order_by("-start_date").first()
    )
    if tenancy is None:
        return
    year = tenancy.start_date.year
    now = today()
    owner = organisation.memberships.select_related("user").order_by("created_at").first()
    user = owner.user if owner else None

    for spec in _bills(year):
        spec = dict(spec)
        paid_by = spec.pop("paid_by")
        if spec["issued_on"] > now:
            continue
        bill, created = UtilityBill.objects.get_or_create(
            organisation=organisation,
            property=prop,
            kind=spec["kind"],
            supplier=spec["supplier"],
            period_start=spec["period_start"],
            period_end=spec["period_end"],
            defaults={**spec, "created_by": user},
        )
        if not created or bill.split_method == Method.LANDLORD_PAYS:
            continue
        for share in services.recharge(bill, user=user):
            member = share.member
            if share.charge_id is None or member.tenant.first_name not in paid_by:
                continue
            payment = record_payment(
                organisation,
                amount=share.amount,
                received_on=min(bill.due_date - timedelta(days=2), now),
                member=member,
                payer_name=member.tenant.full_name.upper(),
                reference=member.payment_reference,
                allocate=False,
            )
            allocate_payment(payment, plan=[(share.charge, share.amount)])

    for read_on, reading, notes in _readings(year):
        if read_on > now:
            continue
        MeterReading.objects.get_or_create(
            property=prop,
            kind=MeterReading.Kind.ELECTRICITY,
            read_on=read_on,
            defaults={"reading": reading, "notes": notes, "taken_by": user},
        )
