"""The tenancy switcher: a tenant with last year's and this year's tenancy can look at either."""

from datetime import timedelta

from django.urls import reverse

from core.testing import make_property
from ledger.services import record_payment
from maintenance.services import create_request
from tenancies.models import Tenancy
from tenancies.services import activate_tenancy, create_tenancy, end_tenancy

from .helpers import D, PortalTestCase, month_start


class SwitcherTests(PortalTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # Last academic year Aoife rented a room at 3 Old Street from the same landlord.
        prop, rooms = make_property(cls.org, name="3 Old Street", rooms=1)
        start = month_start(-15)
        cls.old_tenancy = create_tenancy(
            property=prop, kind=Tenancy.Kind.INDIVIDUAL, start_date=start, end_date=month_start(-6) - timedelta(days=1),
            rent_amount=D("500.00"), deposit_amount=D("0.00"),
            members=[{"tenant": cls.aoife.tenant, "room": rooms[0]}], academic_year="2025/26",
        )
        activate_tenancy(cls.old_tenancy)
        end_tenancy(cls.old_tenancy)
        cls.old = cls.old_tenancy.members.get()
        cls.old_payment = record_payment(cls.org, amount=D("4500.00"), received_on=start, member=cls.old)

    def setUp(self):
        self.login()

    def test_the_current_tenancy_is_shown_first_with_a_switcher(self):
        response = self.client.get(reverse("portal:home"))
        self.assertEqual(response.context["member"], self.aoife)
        self.assertContains(response, 'id="tenancy-switcher"')
        self.assertContains(response, f"14 College Road, {self.tenancy.academic_year} (now)")
        self.assertContains(response, "3 Old Street, 2025/26 (ended)")

    def test_switching_shows_the_other_tenancy_everywhere_until_switched_back(self):
        response = self.client.post(
            reverse("portal:switch"), {"member": self.old.pk, "next": reverse("portal:payments")}
        )
        self.assertRedirects(response, reverse("portal:payments"))
        rent = self.client.get(reverse("portal:payments"))
        self.assertEqual(rent.context["member"], self.old)
        self.assertContains(rent, "3 Old Street")
        self.assertContains(rent, reverse("portal:receipt", args=[self.old_payment.pk]))
        self.assertNotContains(rent, reverse("portal:receipt", args=[self.payment.pk]))
        home = self.client.get(reverse("portal:home"))
        self.assertContains(home, "ended on")
        self.assertContains(home, "You're looking at an old tenancy")
        self.assertEqual(home.context["current_elsewhere"], self.aoife)
        self.client.post(reverse("portal:switch"), {"member": self.aoife.pk})
        self.assertEqual(self.client.get(reverse("portal:home")).context["member"], self.aoife)

    def test_switch_only_returns_to_portal_pages(self):
        for wanted in ("https://evil.example/", "//evil.example/", reverse("portal:receipt", args=[self.payment.pk])):
            with self.subTest(next=wanted):
                response = self.client.post(reverse("portal:switch"), {"member": self.old.pk, "next": wanted})
                self.assertRedirects(response, reverse("portal:home"), fetch_redirect_response=False)

    def test_links_into_another_tenancy_still_work(self):
        """A receipt or request from last year opens (showing that tenancy) without switching."""
        receipt = self.client.get(reverse("portal:receipt", args=[self.old_payment.pk]))
        self.assertEqual(receipt.status_code, 200)
        self.assertEqual(receipt.context["request"].tenant_member, self.old)
        job = create_request(
            organisation=self.org, property=self.old_tenancy.property, title="Leaky tap",
            reported_by_tenant=self.aoife.tenant, reported_by_user=self.aoife_user, notify=False,
        )
        detail = self.client.get(reverse("portal:maintenance_detail", args=[job.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "3 Old Street")
        self.assertEqual(self.client.get(reverse("portal:home")).context["member"], self.aoife)  # not switched

    def test_a_past_tenancy_offers_its_rent_statement(self):
        self.client.post(reverse("portal:switch"), {"member": self.old.pk})
        response = self.client.get(reverse("portal:payments"))
        self.assertEqual(response.context["tax_years"], [self.old_payment.received_on.year])

    def test_one_tenancy_means_no_switcher(self):
        self.login(self.cian_user)
        self.assertNotContains(self.client.get(reverse("portal:home")), 'id="tenancy-switcher"')
