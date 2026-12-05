"""Shared bits for the tenancies tests."""

from datetime import timedelta

from accounts.models import Membership, User
from core.utils import today


def current_dates():
    """A tenancy that covers today whenever the tests run."""
    return today() - timedelta(days=60), today() + timedelta(days=200)


def formset(prefix, rows, initial=0):
    data = {
        f"{prefix}-TOTAL_FORMS": str(len(rows)),
        f"{prefix}-INITIAL_FORMS": str(initial),
        f"{prefix}-MIN_NUM_FORMS": "0",
        f"{prefix}-MAX_NUM_FORMS": "1000",
    }
    for index, row in enumerate(rows):
        for key, value in row.items():
            if value is not None:
                data[f"{prefix}-{index}-{key}"] = value
    return data


def make_viewer(org, email="viewer@example.com"):
    user = User.objects.create_user(email=email, password="test-pass-123")
    Membership.objects.create(organisation=org, user=user, role=Membership.Role.VIEWER)
    return user


def make_portal_user(tenant, email=None, password="a-Strong-pass-2026"):
    user = User.objects.create_user(email=email or tenant.email, password=password)
    tenant.user = user
    tenant.save(update_fields=["user"])
    return user
