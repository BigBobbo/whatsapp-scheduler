"""Test factories shared by every app's tests. Keep them small and explicit."""

from datetime import date
from decimal import Decimal

from accounts.models import Membership, Organisation, User
from properties.models import Property, Room
from tenancies.models import Tenancy, Tenant
from tenancies.services import activate_tenancy, create_tenancy


def make_landlord(email="owner@example.com", org_name="Test Lets", role=Membership.Role.OWNER):
    user = User.objects.create_user(email=email, password="test-pass-123", first_name="Owner")
    org = Organisation.objects.create(name=org_name, iban="IE29AIBK93115212345678")
    Membership.objects.create(organisation=org, user=user, role=role)
    return user, org


def make_property(org, name="1 Test Street", rooms=3):
    prop = Property.objects.create(organisation=org, name=name, address_line1=name, town="Cork")
    room_objs = [Room.objects.create(property=prop, name=f"Room {i + 1}", sort_order=i) for i in range(rooms)]
    return prop, room_objs


def make_tenant(org, first="Test", last="Tenant", **extra):
    extra.setdefault("email", f"{first.lower()}.{last.lower()}@example.com")
    extra.setdefault("phone", "+353850000000")
    return Tenant.objects.create(organisation=org, first_name=first, last_name=last, **extra)


def make_tenancy(
    org,
    *,
    tenants=2,
    rent=Decimal("1000.00"),
    deposit=None,
    start=date(2026, 9, 1),
    end=date(2027, 5, 31),
    kind=Tenancy.Kind.JOINT,
    activate=True,
    frequency=Tenancy.Frequency.MONTHLY,
    property_name="1 Test Street",
):
    prop, rooms = make_property(org, name=property_name, rooms=max(tenants, 1))
    people = [make_tenant(org, first=f"T{i + 1}", last=property_name.split()[0]) for i in range(tenants)]
    tenancy = create_tenancy(
        property=prop,
        kind=kind,
        start_date=start,
        end_date=end,
        rent_amount=rent,
        deposit_amount=deposit if deposit is not None else Decimal("0"),
        rent_frequency=frequency,
        members=[{"tenant": t, "room": r} for t, r in zip(people, rooms)],
    )
    if activate:
        activate_tenancy(tenancy)
    return tenancy
