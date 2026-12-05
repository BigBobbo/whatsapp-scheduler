"""Shared helpers for messaging tests. All HTTP is mocked; times are Europe/Dublin."""

import json
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from unittest import mock

from django.utils import timezone

from core.testing import make_landlord, make_tenancy
from core.utils import today
from messaging.models import MessageTemplate

WHATSAPP_DEV = {
    "ACCESS_TOKEN": "",
    "PHONE_NUMBER_ID": "",
    "BUSINESS_ACCOUNT_ID": "",
    "APP_SECRET": "",
    "WEBHOOK_VERIFY_TOKEN": "verify-me",
    "GRAPH_API_VERSION": "v23.0",
}
WHATSAPP_LIVE = {
    "ACCESS_TOKEN": "test-token",
    "PHONE_NUMBER_ID": "1234567890",
    "BUSINESS_ACCOUNT_ID": "999",
    "APP_SECRET": "app-secret",
    "WEBHOOK_VERIFY_TOKEN": "verify-me",
    "GRAPH_API_VERSION": "v23.0",
}


def dublin(year, month, day, hour=10, minute=0):
    """An aware datetime for a Europe/Dublin wall-clock time."""
    return timezone.make_aware(datetime(year, month, day, hour, minute))


def builtin(key):
    return MessageTemplate.objects.get(organisation__isnull=True, key=key)


def current_tenancy(org, *, tenants=2, rent=Decimal("1000.00"), property_name="1 Test Street", **kwargs):
    """A tenancy running today (so views using the real date see it)."""
    start = today() - timedelta(days=60)
    return make_tenancy(
        org, tenants=tenants, rent=rent, start=start, end=start + timedelta(days=300),
        property_name=property_name, **kwargs,
    )


def landlord_with_house(email="owner@example.com", org_name="Test Lets", **kwargs):
    user, org = make_landlord(email=email, org_name=org_name)
    tenancy = current_tenancy(org, **kwargs)
    return user, org, tenancy


def opt_in(tenant, phone="+353851234567"):
    tenant.phone = phone
    tenant.whatsapp_opt_in = True
    tenant.whatsapp_opt_in_at = timezone.now()
    tenant.whatsapp_opt_in_source = "Test"
    tenant.preferred_channel = "whatsapp"
    tenant.save()
    return tenant


def graph_response(status=200, payload=None):
    """A fake requests.Response for the Graph API."""
    response = mock.Mock()
    response.status_code = status
    body = payload if payload is not None else {"messages": [{"id": "wamid.TEST123"}]}
    response.json.return_value = body
    response.text = json.dumps(body)
    return response


def quiet_expected_logs(test):
    """Silence expected warnings (403s, dev-mode payload logs) for one test; errors still show."""
    logging.disable(logging.WARNING)
    test.addCleanup(logging.disable, logging.NOTSET)
