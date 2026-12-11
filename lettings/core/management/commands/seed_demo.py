"""Create a realistic demo landlord with three student houses for the current academic year.

    python manage.py seed_demo          # create (or reuse) the demo data
    python manage.py seed_demo --reset  # delete the demo organisation first

Logins (password for both: see DEMO_PASSWORD):
    landlord@example.com  - landlord view
    aoife@example.com     - tenant portal (14 College Road, Cork)
All names, addresses, phone numbers and bank details are fictional.
"""

import importlib
from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Membership, Organisation, User
from core.utils import add_months, today
from ledger.models import Charge, Payment
from ledger.services import record_payment
from properties.models import Property, Room
from tenancies.models import Tenancy, Tenant
from tenancies.services import activate_tenancy, create_tenancy

DEMO_ORG = "Lee & Corrib Student Lets (demo)"
# Apps whose demo.seed(org) runs after the core demo data, in this order.
DEMO_MODULES = ["properties", "tenancies", "messaging", "banking", "utilities", "deposits", "documents", "maintenance"]
DEMO_PASSWORD = "lettings-demo-2026"


def make_iban(country, bank, sort_code, account):
    """Build an IBAN with valid check digits (fictional account)."""
    bban = f"{bank}{sort_code}{account}"
    rearranged = bban + country + "00"
    digits = "".join(str(int(ch, 36)) for ch in rearranged)
    check = 98 - int(digits) % 97
    return f"{country}{check:02d}{bban}"


HOUSES = [
    {
        "name": "14 College Road",
        "address_line1": "14 College Road",
        "town": "Cork",
        "county": "Cork",
        "eircode": "T12 X7Y9",
        "ber_rating": "C2",
        "rooms": ["Room 1 (front double)", "Room 2", "Room 3", "Room 4 (en-suite)", "Room 5"],
        "kind": Tenancy.Kind.JOINT,
        "rent": Decimal("3250.00"),
        "tenants": [
            ("Aoife", "Byrne", "UCC", "Commerce"),
            ("Cian", "O'Brien", "UCC", "Engineering"),
            ("Saoirse", "Kelly", "MTU", "Nursing"),
            ("Darragh", "Walsh", "UCC", "Law"),
            ("Niamh", "Doyle", "UCC", "Arts"),
        ],
    },
    {
        "name": "7 Distillery Lane",
        "address_line1": "7 Distillery Lane",
        "town": "Galway",
        "county": "Galway",
        "eircode": "H91 K2P4",
        "ber_rating": "B3",
        "rooms": ["Room A", "Room B", "Room C", "Room D"],
        "kind": Tenancy.Kind.JOINT,
        "rent": Decimal("2720.00"),
        "tenants": [
            ("Oisín", "Ryan", "University of Galway", "Science"),
            ("Ciara", "Murphy", "University of Galway", "Medicine"),
            ("Fionn", "Gallagher", "ATU Galway", "Computing"),
            ("Róisín", "Kennedy", "University of Galway", "Arts"),
        ],
    },
    {
        "name": "22 Castle View",
        "address_line1": "22 Castle View",
        "town": "Limerick",
        "county": "Limerick",
        "eircode": "V94 R3T6",
        "ber_rating": "C1",
        "rooms": ["Front room", "Back room", "Attic room"],
        "kind": Tenancy.Kind.INDIVIDUAL,
        "rent": None,
        "room_rents": [Decimal("620.00"), Decimal("590.00"), Decimal("560.00")],
        "tenants": [
            ("Eoin", "Fitzgerald", "University of Limerick", "Business"),
            ("Sinéad", "Lynch", "University of Limerick", "Physiotherapy"),
            ("Tadhg", "Byrne", "TUS Limerick", "Engineering"),
        ],
    },
]

# Tenants who are behind, to make the dashboard interesting: name -> number of most recent
# rent charges left unpaid (and a partial amount paid towards the oldest of them).
BEHIND = {"Darragh": (2, Decimal("0")), "Fionn": (1, Decimal("300.00")), "Tadhg": (1, Decimal("0"))}


class Command(BaseCommand):
    help = "Create demo data: a landlord with three student houses and a tenant login."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete the demo organisation first.")
        parser.add_argument("--remove", action="store_true", help="Delete the demo organisation and logins, then stop.")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["remove"]:
            existed = Organisation.objects.filter(name=DEMO_ORG).exists()
            self._delete_demo()
            self.stdout.write("Demo data removed." if existed else "No demo data to remove.")
            return
        if options["reset"]:
            self._delete_demo()

        if Organisation.objects.filter(name=DEMO_ORG).exists():
            self.stdout.write("Demo data already exists (use --reset to recreate).")
            return
        self._create(options)

    def _delete_demo(self):
        for org in Organisation.objects.filter(name=DEMO_ORG):
            Charge.objects.filter(organisation=org).delete()
            Payment.objects.filter(organisation=org).delete()
            Tenancy.objects.filter(organisation=org).delete()
            Tenant.objects.filter(organisation=org).delete()
            Property.objects.filter(organisation=org).delete()
            org.delete()
        User.objects.filter(email__in=["landlord@example.com", "aoife@example.com"]).delete()

    def _create(self, options):

        landlord, _ = User.objects.get_or_create(
            email="landlord@example.com", defaults={"first_name": "Máire", "last_name": "Landlord"}
        )
        landlord.set_password(DEMO_PASSWORD)
        landlord.save()
        org = Organisation.objects.create(
            name=DEMO_ORG,
            contact_email="landlord@example.com",
            contact_phone="+353 21 000 0000",
            bank_account_name="Lee & Corrib Lets",
            iban=make_iban("IE", "BOFI", "900017", "12345678"),
            bic="BOFIIE2D",
        )
        Membership.objects.create(organisation=org, user=landlord, role=Membership.Role.OWNER)

        now = today()
        year_start = now.year if now.month >= 8 else now.year - 1
        start, end = date(year_start, 9, 1), date(year_start + 1, 5, 31)

        phone_counter = 100
        for house in HOUSES:
            prop = Property.objects.create(
                organisation=org,
                **{k: house[k] for k in ("name", "address_line1", "town", "county", "eircode", "ber_rating")},
            )
            rooms = [
                Room.objects.create(property=prop, name=name, sort_order=i, is_ensuite="en-suite" in name)
                for i, name in enumerate(house["rooms"])
            ]
            tenants = []
            for first, last, college, course in house["tenants"]:
                phone_counter += 1
                tenants.append(
                    Tenant.objects.create(
                        organisation=org,
                        first_name=first,
                        last_name=last,
                        email=f"{first.lower().replace('í', 'i').replace('é', 'e').replace('ó', 'o')}@example.com",
                        phone=f"+3538555{phone_counter:05d}",
                        college=college,
                        course=course,
                        preferred_channel=Tenant.Channel.WHATSAPP if phone_counter % 3 else Tenant.Channel.EMAIL,
                    )
                )
            if house["kind"] == Tenancy.Kind.JOINT:
                tenancy = create_tenancy(
                    property=prop,
                    kind=Tenancy.Kind.JOINT,
                    start_date=start,
                    end_date=end,
                    rent_amount=house["rent"],
                    deposit_amount=house["rent"],
                    members=[{"tenant": t, "room": r} for t, r in zip(tenants, rooms)],
                    rtb_registration_number=f"RT{year_start}-{prop.pk:04d}",
                )
                activate_tenancy(tenancy)
            else:
                for tenant, room, rent in zip(tenants, rooms, house["room_rents"]):
                    tenancy = create_tenancy(
                        property=prop,
                        kind=Tenancy.Kind.INDIVIDUAL,
                        start_date=start,
                        end_date=end,
                        rent_amount=rent,
                        deposit_amount=rent,
                        members=[{"tenant": tenant, "room": room}],
                        rtb_registration_number=f"RT{year_start}-{prop.pk:04d}-{room.pk}",
                    )
                    activate_tenancy(tenancy)

        # Payments: everyone paid deposits and rent on time, except the tenants in BEHIND.
        for tenant in Tenant.objects.filter(organisation=org):
            member = tenant.tenancy_memberships.select_related("tenancy").get()
            due = list(Charge.objects.filter(member=member, due_date__lte=now).order_by("due_date"))
            skip, partial = BEHIND.get(tenant.first_name, (0, Decimal("0")))
            rent_due = [c for c in due if c.kind == Charge.Kind.RENT]
            unpaid = set(c.pk for c in rent_due[-skip:]) if skip else set()
            for charge in due:
                if charge.pk in unpaid:
                    continue
                paid_on = charge.due_date if charge.kind == Charge.Kind.DEPOSIT else add_months(charge.due_date, 0)
                record_payment(
                    org,
                    amount=charge.amount,
                    received_on=min(paid_on.replace(day=min(paid_on.day + 1, 28)), now),
                    member=member,
                    payer_name=tenant.full_name.upper(),
                    reference=member.payment_reference,
                )
            if partial:
                record_payment(
                    org,
                    amount=partial,
                    received_on=now,
                    member=member,
                    payer_name=tenant.full_name.upper(),
                    reference=member.payment_reference,
                )

        aoife = Tenant.objects.get(organisation=org, first_name="Aoife")
        tenant_user, _ = User.objects.get_or_create(
            email="aoife@example.com", defaults={"first_name": "Aoife", "last_name": "Byrne"}
        )
        tenant_user.set_password(DEMO_PASSWORD)
        tenant_user.save()
        aoife.user = tenant_user
        aoife.save(update_fields=["user"])

        # Optional per-module demo data (each app may provide demo.seed(organisation)).
        for app_label in DEMO_MODULES:
            try:
                module = importlib.import_module(f"{app_label}.demo")
            except ModuleNotFoundError as exc:
                if exc.name != f"{app_label}.demo":
                    raise
                continue
            module.seed(org)
            self.stdout.write(f"  + {app_label} demo data")

        self.stdout.write(self.style.SUCCESS("Demo data created."))
        self.stdout.write(f"  Landlord: landlord@example.com / {DEMO_PASSWORD}")
        self.stdout.write(f"  Tenant:   aoife@example.com / {DEMO_PASSWORD}")
