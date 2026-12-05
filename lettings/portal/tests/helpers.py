"""Shared fixtures for the tenant portal tests.

A landlord ("Lee Lets") with a two-person joint lease at 14 College Road that started on the first
of the month two months ago: Aoife (Room 1) has paid her deposit and the first two months, so this
month's rent is outstanding; Cian (Room 2) has paid nothing. Both have portal logins. A second
landlord's tenant, Orla, also has a login. Uploads go to a throwaway media folder.
"""

import logging
import shutil
import tempfile
from datetime import timedelta
from decimal import Decimal
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from accounts.models import User
from core.testing import make_landlord, make_property, make_tenant
from core.utils import add_months, today
from ledger.services import record_payment
from tenancies.models import Tenancy
from tenancies.services import activate_tenancy, create_tenancy

D = Decimal
PDF = b"%PDF-1.4\n% portal test document\n1 0 obj << /Type /Catalog >> endobj\ntrailer << >>\n%%EOF\n"
FAST_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


def pdf_upload(name="lease.pdf"):
    return SimpleUploadedFile(name, PDF, content_type="application/pdf")


def png_upload(name="photo.png"):
    from PIL import Image

    buffer = BytesIO()
    Image.new("RGB", (8, 8), "white").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


def month_start(offset=0):
    """The first day of the month ``offset`` months from this one."""
    return add_months(today().replace(day=1), offset)


def tenant_user(tenant, email=None):
    user = User.objects.create_user(
        email=email or tenant.email, password="test-pass-123", first_name=tenant.first_name, last_name=tenant.last_name
    )
    tenant.user = user
    tenant.save(update_fields=["user"])
    return user


def make_joint_house(org, names, *, start, end=None, rent=None, deposit=None, property_name,
                     kind=Tenancy.Kind.JOINT, activate=True, **extra):
    """A tenancy at a new house with one room per tenant. ``names`` is ``[(first, last), ...]``."""
    rent = D("1300.00") if rent is None else rent
    prop, rooms = make_property(org, name=property_name, rooms=len(names))
    tenants = [make_tenant(org, first=first, last=last) for first, last in names]
    tenancy = create_tenancy(
        property=prop,
        kind=kind,
        start_date=start,
        end_date=end or add_months(start, 9) - timedelta(days=1),
        rent_amount=rent,
        deposit_amount=rent if deposit is None else deposit,
        members=[{"tenant": t, "room": r} for t, r in zip(tenants, rooms, strict=True)],
        **extra,
    )
    if activate:
        activate_tenancy(tenancy)
    return tenancy


class QuietRequestLogs:
    """Expected 403/404 responses are part of these tests: keep Django's request warnings quiet."""

    @classmethod
    def setUpClass(cls):
        cls._request_logger = logging.getLogger("django.request")
        cls._request_level = cls._request_logger.level
        cls._request_logger.setLevel(logging.ERROR)
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._request_logger.setLevel(cls._request_level)


class TempMediaMixin:
    """Store uploads in a throwaway folder (never the project's media folder); fast password hashing."""

    @classmethod
    def setUpClass(cls):
        cls._media_root = tempfile.mkdtemp(prefix="portal-test-media-")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_root, PASSWORD_HASHERS=FAST_HASHERS)
        cls._media_override.enable()
        try:
            super().setUpClass()
        except Exception:
            cls._media_override.disable()
            shutil.rmtree(cls._media_root, ignore_errors=True)
            raise

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            cls._media_override.disable()
            shutil.rmtree(cls._media_root, ignore_errors=True)


class PortalTestCase(QuietRequestLogs, TempMediaMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.landlord, cls.org = make_landlord(org_name="Lee Lets")
        cls.org.bank_account_name = "Lee Lets Ltd"
        cls.org.bic = "AIBKIE2D"
        cls.org.address = "1 Main Street\nCork"
        cls.org.contact_email = "hello@leelets.example"
        cls.org.contact_phone = "+353 21 000 0000"
        cls.org.save()
        cls.start = month_start(-2)
        cls.tenancy = make_joint_house(
            cls.org, [("Aoife", "Byrne"), ("Cian", "Walsh")], start=cls.start, property_name="14 College Road",
            rtb_registration_number="RT-12345",
        )
        cls.aoife, cls.cian = list(cls.tenancy.members.select_related("tenant", "room").order_by("room__sort_order"))
        cls.aoife_user = tenant_user(cls.aoife.tenant)
        cls.cian_user = tenant_user(cls.cian.tenant)
        # Aoife paid her deposit and the first two months' rent (€650 each), so this month's is owed.
        cls.payment = record_payment(
            cls.org, amount=D("1950.00"), received_on=cls.start, member=cls.aoife,
            payer_name="AOIFE BYRNE", reference=cls.aoife.payment_reference,
        )

        cls.other_landlord, cls.other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        cls.other_tenancy = make_joint_house(
            cls.other_org, [("Orla", "Quinn")], start=cls.start, rent=D("700.00"), property_name="9 Other Road"
        )
        cls.orla = cls.other_tenancy.members.select_related("tenant").get()
        cls.orla_user = tenant_user(cls.orla.tenant)
        cls.orla_payment = record_payment(cls.other_org, amount=D("700.00"), received_on=cls.start, member=cls.orla)

    def login(self, user=None):
        self.client.force_login(user or self.aoife_user)
