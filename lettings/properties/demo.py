"""Demo details for the demo organisation's houses: default room rents, BER certificate numbers and
house notes. Safe to run more than once (only fills in blanks).

    from properties import demo
    demo.seed(organisation)
"""

from decimal import Decimal

from core.utils import money
from tenancies.models import TenancyMember

from .models import Property

NOTES = {
    "14 College Road": "Bins go out on Tuesday night. Alarm code is with the lead tenant.",
    "7 Distillery Lane": "Shared garden. Bike shed key is under the back step.",
    "22 Castle View": "Rooms let individually. Landlord's storage in the attic cupboard.",
}


def seed(organisation) -> dict:
    counts = {"rooms": 0, "properties": 0}
    for index, prop in enumerate(Property.objects.filter(organisation=organisation).order_by("pk")):
        changed = []
        if not prop.ber_number:
            prop.ber_number = f"1{prop.pk:08d}"[:9]
            changed.append("ber_number")
        if not prop.notes and prop.name in NOTES:
            prop.notes = NOTES[prop.name]
            changed.append("notes")
        if changed:
            prop.save(update_fields=changed)
            counts["properties"] += 1
        for room in prop.rooms.filter(default_monthly_rent__isnull=True):
            member = (
                TenancyMember.objects.filter(room=room, tenancy__rent_frequency="monthly")
                .order_by("-tenancy__start_date")
                .first()
            )
            base = member.rent_share if member else Decimal("600.00") + 25 * index
            room.default_monthly_rent = money(base + (Decimal("50") if room.is_ensuite else 0))
            room.save(update_fields=["default_monthly_rent"])
            counts["rooms"] += 1
    return counts
