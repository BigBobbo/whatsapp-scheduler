from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import Membership, Organisation, User
from core.testing import make_landlord
from core.utils import add_months, today
from dashboard.services import dashboard_data
from ledger import services
from ledger.tests import make_house
from properties.models import Room
from tenancies.models import Tenancy

D = Decimal


class DashboardDataTests(TestCase):
    """Numbers on a fixed day, so they don't depend on when the tests run."""

    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_house(self.org, [("Aoife", "Byrne"), ("Cian", "Walsh")], rent=D("1000.00"))
        self.a, self.b = list(self.tenancy.members.order_by("room__sort_order"))
        Room.objects.create(property=self.tenancy.property, name="Box room", sort_order=9)  # empty room
        services.record_payment(self.org, amount=D("1000.00"), received_on=date(2026, 9, 2), member=self.a)
        _, self.other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        other = make_house(self.other_org, [("Orla", "Quinn")], rent=D("900.00"), property_name="9 Other Road")
        services.record_payment(self.other_org, amount=D("900.00"), received_on=date(2026, 10, 2),
                                member=other.members.get())

    def test_collection_arrears_and_occupancy(self):
        data = dashboard_data(self.org, on=date(2026, 10, 15))
        self.assertTrue(data.has_tenancies)
        self.assertEqual((data.collection.expected, data.collection.collected), (D("1000.00"), D("500.00")))
        self.assertEqual(data.collection.percent_collected, 50)
        self.assertEqual(data.arrears_total, D("1000.00"))  # Cian: September and October
        self.assertEqual(data.arrears_count, 1)
        self.assertEqual([b.member for b in data.top_arrears], [self.b])
        self.assertEqual((data.rooms_occupied, data.rooms_total, data.occupancy_percent), (2, 3, 67))
        self.assertEqual(data.due_soon_total, D("0.00"))

    def test_rent_due_in_the_next_seven_days(self):
        data = dashboard_data(self.org, on=date(2026, 10, 28))
        self.assertEqual(data.due_soon_total, D("1000.00"))  # both tenants' November rent
        self.assertEqual(data.due_soon_count, 2)

    def test_recent_payments_are_this_organisations_only(self):
        services.record_payment(self.org, amount=D("20.00"), received_on=date(2026, 10, 1), member=self.b)
        data = dashboard_data(self.org, on=date(2026, 10, 15))
        self.assertEqual([p.amount for p in data.recent_payments], [D("20.00"), D("1000.00")])

    def test_attention_items(self):
        ending = make_house(self.org, [("Eoin", "Ryan")], rent=D("600.00"), start=date(2026, 6, 1),
                            end=date(2026, 11, 30), property_name="22 Castle View", rtb_registration_number="RT1")
        custom = make_house(self.org, [("Sinéad", "Lynch")], rent=D("5000.00"), property_name="7 Distillery Lane",
                            frequency=Tenancy.Frequency.CUSTOM, rtb_registration_number="RT2")
        data = dashboard_data(self.org, on=date(2026, 10, 15))
        messages = {(item.tenancy, item.label): item for item in data.attention}
        self.assertIn("RTB", messages[(self.tenancy, "Compliance")].message)
        self.assertIn("Ends in 46 days", messages[(ending, "Ending soon")].message)
        rent_item = messages[(custom, "Rent")]
        self.assertEqual(rent_item.url, reverse("ledger:instalments", args=[custom.pk]))
        services.create_instalments(custom, [(date(2026, 9, 1), D("100"))], mode=services.INSTALMENT_PERCENT)
        data = dashboard_data(self.org, on=date(2026, 10, 15))
        self.assertNotIn((custom, "Rent"), {(item.tenancy, item.label) for item in data.attention})

    def test_new_landlord_gets_the_setup_steps(self):
        org = Organisation.objects.create(name="Brand New Lets")
        data = dashboard_data(org, on=date(2026, 10, 15))
        self.assertFalse(data.has_tenancies)
        self.assertEqual([step.done for step in data.setup_steps], [False, False, False])
        self.assertEqual(data.next_setup_step, 0)
        self.assertEqual(data.setup_steps[0].url, reverse("accounts:organisation"))


class DashboardViewTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.client.force_login(self.user)

    def make_current_house(self):
        start = add_months(today().replace(day=1), -1)
        tenancy = make_house(self.org, [("Aoife", "Byrne"), ("Cian", "Walsh")], rent=D("1000.00"),
                             start=start, end=add_months(start, 9) - timedelta(days=1), property_name="14 College Road")
        a, b = list(tenancy.members.order_by("room__sort_order"))
        services.record_payment(self.org, amount=D("1000.00"), received_on=start, member=a)
        return tenancy, a, b

    def test_new_landlord_sees_the_checklist(self):
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Welcome to Lettings")
        self.assertContains(response, "Add your bank details")
        self.assertContains(response, "Add a property")
        self.assertContains(response, "Create a tenancy")
        self.assertContains(response, "Done")  # the test landlord already has an IBAN
        self.assertNotContains(response, "Biggest arrears")

    def test_dashboard_numbers(self):
        tenancy, a, b = self.make_current_house()
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, 200)
        data = response.context["data"]
        self.assertEqual(data.collection.expected, D("1000.00"))
        self.assertEqual(data.collection.collected, D("500.00"))
        self.assertEqual(data.arrears_count, 1)
        self.assertEqual(data.arrears_total, D("1000.00"))
        self.assertContains(response, f"Rent for {today():%B %Y}")
        self.assertContains(response, "50% collected")
        self.assertContains(response, "Cian Walsh")
        self.assertContains(response, reverse("ledger:member_statement", args=[b.pk]))
        self.assertContains(response, "2 of 2 rooms let")
        self.assertContains(response, reverse("ledger:payment_create"))  # quick action
        self.assertContains(response, "No RTB registration number")

    def test_viewer_gets_no_quick_actions(self):
        self.make_current_house()
        viewer = User.objects.create_user(email="viewer@example.com", password="test-pass-123")
        Membership.objects.create(organisation=self.org, user=viewer, role=Membership.Role.VIEWER)
        self.client.force_login(viewer)
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["quick_actions"], [])

    def test_other_landlord_sees_none_of_this(self):
        self.make_current_house()
        other, _ = make_landlord(email="other@example.com", org_name="Other Lets")
        self.client.force_login(other)
        response = self.client.get(reverse("dashboard:home"))
        self.assertNotContains(response, "Cian Walsh")
        self.assertContains(response, "Welcome to Lettings")

    def test_anonymous_and_tenant_users_are_redirected(self):
        _, a, _ = self.make_current_house()
        self.client.logout()
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])
        tenant_user = User.objects.create_user(email="aoife@example.com", password="test-pass-123")
        a.tenant.user = tenant_user
        a.tenant.save()
        self.client.force_login(tenant_user)
        response = self.client.get(reverse("dashboard:home"))
        self.assertRedirects(response, reverse("portal:home"), fetch_redirect_response=False)
