"""Rent pages: numbers shown, forms, documents and access control."""

from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from django.urls import reverse

from accounts.models import Membership, User
from core.testing import make_landlord
from core.utils import add_months, today
from ledger import services
from ledger.links import optional_url
from ledger.models import Allocation, Charge, Payment
from ledger.tests import make_house
from tenancies.models import Tenancy

D = Decimal


class RentPagesTestCase(TestCase):
    """A landlord with a two-tenant joint lease that started two months ago, plus a second landlord."""

    @classmethod
    def setUpTestData(cls):
        cls.user, cls.org = make_landlord()
        cls.this_month = today().replace(day=1)
        cls.start = add_months(cls.this_month, -2)
        cls.end = add_months(cls.start, 9) - timedelta(days=1)
        cls.tenancy = make_house(
            cls.org, [("Aoife", "Byrne"), ("Cian", "Walsh")], rent=D("1000.00"), start=cls.start, end=cls.end,
            property_name="14 College Road", rtb_registration_number="RT-12345",
        )
        cls.a, cls.b = list(cls.tenancy.members.order_by("room__sort_order"))
        # Aoife has paid the first two months; Cian has paid nothing.
        cls.payment = services.record_payment(
            cls.org, amount=D("1000.00"), received_on=cls.start, member=cls.a, reference="RENT-A",
        )
        cls.other_user, cls.other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        cls.other_tenancy = make_house(cls.other_org, [("Orla", "Quinn")], rent=D("700.00"), start=cls.start,
                                       end=cls.end, property_name="9 Other Road")
        cls.other_member = cls.other_tenancy.members.get()
        cls.other_payment = services.record_payment(
            cls.other_org, amount=D("700.00"), received_on=cls.start, member=cls.other_member,
        )

    def setUp(self):
        self.client.force_login(self.user)

    def charge(self, member, month):
        return Charge.objects.get(member=member, kind=Charge.Kind.RENT, period_start=month)


class OverviewAndArrearsTests(RentPagesTestCase):
    def test_overview_shows_this_months_rent_by_default(self):
        response = self.client.get(reverse("ledger:overview"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["month"], self.this_month)
        self.assertEqual(response.context["summary"].expected, D("1000.00"))
        self.assertEqual(response.context["summary"].collected, D("0.00"))
        self.assertContains(response, "14 College Road")
        self.assertContains(response, "Aoife Byrne")
        self.assertNotContains(response, "Orla Quinn")  # another landlord's tenant

    def test_overview_for_a_chosen_month_with_unpaid_filter(self):
        month = self.start.strftime("%Y-%m")
        response = self.client.get(reverse("ledger:overview"), {"month": month})
        summary = response.context["summary"]
        self.assertEqual((summary.expected, summary.collected, summary.outstanding),
                         (D("1000.00"), D("500.00"), D("500.00")))
        self.assertContains(response, "€500.00 of €1,000.00 collected")
        rows = response.context["visible_groups"][0].visible_rows
        self.assertEqual([r.member for r in rows], [self.a, self.b])
        response = self.client.get(reverse("ledger:overview"), {"month": month, "show": "unpaid"})
        rows = response.context["visible_groups"][0].visible_rows
        self.assertEqual([r.member for r in rows], [self.b])

    def test_overview_ignores_a_bad_month(self):
        response = self.client.get(reverse("ledger:overview"), {"month": "2026-13"})
        self.assertEqual(response.context["month"], self.this_month)

    def test_overview_empty_month(self):
        response = self.client.get(reverse("ledger:overview"), {"month": "2001-01"})
        self.assertContains(response, "No rent is due in January 2001")

    def test_arrears_lists_who_owes(self):
        response = self.client.get(reverse("ledger:arrears"))
        self.assertEqual(response.status_code, 200)
        rows = response.context["rows"]
        self.assertEqual([r["balance"].member for r in rows], [self.b, self.a])
        self.assertEqual(rows[0]["balance"].outstanding, D("1500.00"))  # three months
        self.assertIsNone(rows[0]["last_payment"])
        self.assertEqual(rows[1]["last_payment"], self.start)
        self.assertEqual(response.context["total"], D("2000.00"))
        self.assertContains(response, "€1,500.00")
        compose = optional_url("messaging:compose", member=self.b.pk)
        if compose:
            self.assertContains(response, compose)
        else:
            self.assertNotContains(response, "Send reminder")

    def test_arrears_property_filter_is_scoped(self):
        response = self.client.get(reverse("ledger:arrears"), {"property": self.other_tenancy.property_id})
        self.assertIsNone(response.context["selected_property"])  # not this landlord's property


class StatementAndChargeTests(RentPagesTestCase):
    def test_statement_shows_balance_lines_charges_and_payments(self):
        response = self.client.get(reverse("ledger:member_statement", args=[self.a.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["balance"].outstanding, D("500.00"))
        lines = response.context["lines"]
        self.assertEqual(lines[-1]["balance"], D("3500.00"))  # nine months at €500, less €1,000 paid
        self.assertContains(response, self.a.payment_reference)
        self.assertContains(response, "RENT-A")
        self.assertContains(response, reverse("ledger:receipt", args=[self.payment.pk]))

    def test_add_a_fee(self):
        url = reverse("ledger:charge_create", args=[self.a.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(url, {"kind": "fee", "description": "Replacement key", "amount": "25.00",
                                          "due_date": today().isoformat()})
        self.assertRedirects(response, reverse("ledger:member_statement", args=[self.a.pk]))
        charge = Charge.objects.get(description="Replacement key")
        self.assertEqual((charge.kind, charge.amount, charge.member), (Charge.Kind.FEE, D("25.00"), self.a))

    def test_add_an_instalment_is_a_rent_charge(self):
        self.client.post(reverse("ledger:charge_create", args=[self.a.pk]),
                         {"kind": "instalment", "description": "Summer instalment", "amount": "300",
                          "due_date": today().isoformat()})
        self.assertEqual(Charge.objects.get(description="Summer instalment").kind, Charge.Kind.RENT)

    def test_waive_and_reinstate(self):
        charge = self.charge(self.b, self.start)
        url = reverse("ledger:charge_waive", args=[charge.pk])
        self.assertContains(self.client.get(url), "Waive a charge")
        response = self.client.post(url, {"reason": ""})
        self.assertEqual(response.status_code, 200)  # reason is required
        charge.refresh_from_db()
        self.assertFalse(charge.is_waived)
        response = self.client.post(url, {"reason": "Moved in late, agreed with landlord"})
        self.assertRedirects(response, reverse("ledger:member_statement", args=[self.b.pk]))
        charge.refresh_from_db()
        self.assertTrue(charge.is_waived)
        self.assertEqual(charge.waived_by, self.user)
        self.assertEqual(charge.waived_reason, "Moved in late, agreed with landlord")
        statement = self.client.get(reverse("ledger:member_statement", args=[self.b.pk]))
        self.assertContains(statement, "Moved in late, agreed with landlord")
        self.client.post(reverse("ledger:charge_reinstate", args=[charge.pk]))
        charge.refresh_from_db()
        self.assertFalse(charge.is_waived)


class PaymentFormTests(RentPagesTestCase):
    def form_data(self, **overrides):
        data = {"member": self.b.pk, "amount": "400.00", "received_on": today().isoformat(),
                "method": Payment.Method.CASH, "payer_name": "", "reference": "", "notes": "",
                "house_month": self.this_month.strftime("%Y-%m")}
        data.update(overrides)
        return data

    def test_form_lists_only_this_landlords_tenants_grouped_by_property(self):
        response = self.client.get(reverse("ledger:payment_create"))
        self.assertContains(response, '<optgroup label="14 College Road">', html=False)
        self.assertNotContains(response, "Orla Quinn")

    def test_prefill_member_shows_their_balance(self):
        response = self.client.get(reverse("ledger:payment_create"), {"member": self.b.pk})
        self.assertEqual(response.context["prefill_member"], self.b)
        self.assertContains(response, "owes <strong>€1,500.00</strong>", html=False)

    def test_prefill_ignores_other_organisations_member(self):
        response = self.client.get(reverse("ledger:payment_create"), {"member": self.other_member.pk})
        self.assertIsNone(response.context["prefill_member"])
        self.assertNotContains(response, "Orla Quinn")

    def test_record_payment_allocates_oldest_first(self):
        response = self.client.post(reverse("ledger:payment_create"), self.form_data())
        payment = Payment.objects.get(member=self.b)
        self.assertRedirects(response, reverse("ledger:payment_detail", args=[payment.pk]))
        self.assertEqual(payment.created_by, self.user)
        self.assertEqual(payment.method, Payment.Method.CASH)
        self.assertEqual(self.charge(self.b, self.start).amount_paid, D("400.00"))

    def test_cannot_record_for_another_organisations_member(self):
        response = self.client.post(reverse("ledger:payment_create"), self.form_data(member=self.other_member.pk))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors["member"])
        self.assertEqual(Payment.objects.filter(member=self.other_member).count(), 1)

    def test_month_is_only_checked_for_whole_house_payments(self):
        response = self.client.post(reverse("ledger:payment_create"), self.form_data(house_month="1999-01"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Payment.objects.filter(member=self.b).exists())
        response = self.client.post(reverse("ledger:payment_create"),
                                    self.form_data(member=self.a.pk, whole_house="on", house_month="nonsense"))
        self.assertTrue(response.context["form"].errors["house_month"])

    def test_future_date_is_refused(self):
        tomorrow = (today() + timedelta(days=1)).isoformat()
        response = self.client.post(reverse("ledger:payment_create"), self.form_data(received_on=tomorrow))
        self.assertTrue(response.context["form"].errors["received_on"])
        self.assertFalse(Payment.objects.filter(member=self.b).exists())

    def test_whole_house_payment_splits_across_housemates(self):
        response = self.client.post(
            reverse("ledger:payment_create"),
            self.form_data(member=self.a.pk, amount="1000.00", whole_house="on"),
        )
        payment = Payment.objects.filter(member=self.a).latest("id")
        self.assertRedirects(response, reverse("ledger:payment_detail", args=[payment.pk]))
        self.assertEqual(self.charge(self.a, self.this_month).amount_paid, D("500.00"))
        self.assertEqual(self.charge(self.b, self.this_month).amount_paid, D("500.00"))
        self.assertEqual(self.charge(self.b, self.start).amount_paid, D("0.00"))  # older arrears untouched
        detail = self.client.get(reverse("ledger:payment_detail", args=[payment.pk]))
        self.assertContains(detail, "Cian Walsh")

    def test_whole_house_needs_a_joint_lease(self):
        individual = make_house(self.org, [("Eoin", "Ryan")], rent=D("600.00"), start=self.start, end=self.end,
                                kind=Tenancy.Kind.INDIVIDUAL, property_name="22 Castle View")
        member = individual.members.get()
        response = self.client.post(reverse("ledger:payment_create"),
                                    self.form_data(member=member.pk, whole_house="on"))
        self.assertTrue(response.context["form"].errors["whole_house"])
        self.assertFalse(Payment.objects.filter(member=member).exists())


class PaymentPagesTests(RentPagesTestCase):
    def test_payments_list_and_filters(self):
        services.record_payment(self.org, amount=D("50.00"), received_on=today(), member=self.b,
                                method=Payment.Method.CASH, payer_name="Mary Walsh")
        response = self.client.get(reverse("ledger:payments"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total"], D("1050.00"))
        self.assertNotContains(response, "Orla Quinn")
        response = self.client.get(reverse("ledger:payments"), {"q": "mary"})
        self.assertEqual([p.member for p in response.context["payments"]], [self.b])
        response = self.client.get(reverse("ledger:payments"), {"method": "bank_transfer"})
        self.assertEqual([p.pk for p in response.context["payments"]], [self.payment.pk])
        response = self.client.get(reverse("ledger:payments"), {"property": self.tenancy.property_id})
        self.assertEqual(len(response.context["payments"]), 2)

    def test_unallocated_filter(self):
        services.record_payment(self.org, amount=D("75.00"), received_on=today(), member=self.b, allocate=False)
        response = self.client.get(reverse("ledger:payments"), {"unallocated": "on"})
        self.assertEqual([p.amount for p in response.context["payments"]], [D("75.00")])

    def test_unallocate_then_allocate_oldest_first(self):
        detail_url = reverse("ledger:payment_detail", args=[self.payment.pk])
        response = self.client.post(reverse("ledger:payment_unallocate", args=[self.payment.pk]))
        self.assertRedirects(response, detail_url)
        self.assertFalse(self.payment.allocations.exists())
        detail = self.client.get(detail_url)
        self.assertEqual(detail.context["unallocated"], D("1000.00"))
        self.assertContains(detail, "Allocate oldest first")
        self.client.post(reverse("ledger:payment_allocate", args=[self.payment.pk]), {"action": "oldest"})
        self.assertEqual(self.payment.unallocated_amount, D("0.00"))

    def test_allocate_across_the_house_and_manually(self):
        services.unallocate_payment(self.payment)
        url = reverse("ledger:payment_allocate", args=[self.payment.pk])
        self.client.post(url, {"action": "house", "month": self.start.strftime("%Y-%m")})
        self.assertEqual(self.charge(self.b, self.start).amount_paid, D("500.00"))
        self.assertEqual(self.charge(self.a, self.start).amount_paid, D("500.00"))
        services.unallocate_payment(self.payment)
        later = self.charge(self.b, self.this_month)
        response = self.client.post(url, {"action": "manual", f"amount_{later.pk}": "€120.50"})
        self.assertRedirects(response, reverse("ledger:payment_detail", args=[self.payment.pk]))
        self.assertEqual(later.amount_paid, D("120.50"))

    def test_manual_allocation_rejects_other_organisations_charge(self):
        services.unallocate_payment(self.payment)
        foreign = Charge.objects.filter(member=self.other_member).first()
        self.client.post(reverse("ledger:payment_allocate", args=[self.payment.pk]),
                         {"action": "manual", f"amount_{foreign.pk}": "10"})
        self.assertFalse(Allocation.objects.filter(charge=foreign, payment=self.payment).exists())
        self.assertFalse(self.payment.allocations.exists())

    def test_linked_payment_cannot_be_deleted(self):
        with mock.patch("ledger.services.payment_links", return_value=["bank transaction"]):
            page = self.client.get(reverse("ledger:payment_delete", args=[self.payment.pk]))
            self.assertContains(page, "linked to a bank transaction")
            response = self.client.post(reverse("ledger:payment_delete", args=[self.payment.pk]))
        self.assertRedirects(response, reverse("ledger:payment_detail", args=[self.payment.pk]))
        self.assertTrue(Payment.objects.filter(pk=self.payment.pk).exists())
        self.assertTrue(self.payment.allocations.exists())

    def test_delete_payment(self):
        url = reverse("ledger:payment_delete", args=[self.payment.pk])
        self.assertContains(self.client.get(url), "Delete this payment?")
        response = self.client.post(url)
        self.assertRedirects(response, reverse("ledger:member_statement", args=[self.a.pk]))
        self.assertFalse(Payment.objects.filter(pk=self.payment.pk).exists())
        self.assertEqual(self.charge(self.a, self.start).amount_paid, D("0.00"))


class DocumentTests(RentPagesTestCase):
    def test_receipt_html(self):
        response = self.client.get(reverse("ledger:receipt", args=[self.payment.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f"No. {self.payment.receipt_number}")
        self.assertContains(response, "Test Lets")
        self.assertContains(response, "Aoife Byrne")
        self.assertContains(response, "14 College Road")
        self.assertContains(response, "RENT-A")
        self.assertContains(response, "€1,000.00")
        self.assertEqual(len(response.context["lines"]), 2)  # two months of rent

    def test_receipt_pdf(self):
        response = self.client.get(reverse("ledger:receipt_pdf", args=[self.payment.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertIn(f"receipt-{self.payment.receipt_number}.pdf", response["Content-Disposition"])
        self.assertIn("no-store", response["Cache-Control"])

    def test_rent_certificate_html_and_pdf(self):
        year = self.start.year
        response = self.client.get(reverse("ledger:rent_certificate", args=[self.a.pk]), {"year": year})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["year"], year)
        self.assertEqual(response.context["summary"].total, D("1000.00"))
        self.assertContains(response, "RT-12345")
        self.assertContains(response, f"Rent paid in {year}")
        pdf = self.client.get(reverse("ledger:rent_certificate_pdf", args=[self.a.pk]), {"year": year})
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))

    def test_rent_certificate_other_year_is_empty(self):
        response = self.client.get(reverse("ledger:rent_certificate", args=[self.a.pk]), {"year": 2001})
        self.assertEqual(response.context["summary"].total, D("0.00"))
        self.assertContains(response, "No rent was received")

    def test_rent_certificate_bad_year_falls_back_to_this_year(self):
        response = self.client.get(reverse("ledger:rent_certificate", args=[self.a.pk]), {"year": "abc"})
        self.assertEqual(response.context["year"], today().year)


class InstalmentPageTests(RentPagesTestCase):
    def setUp(self):
        super().setUp()
        self.custom = make_house(self.org, [("Saoirse", "Kelly"), ("Fionn", "Ryan")], rent=None,
                                 shares=[D("5000.00"), D("5000.00")], frequency=Tenancy.Frequency.CUSTOM,
                                 start=self.start, end=self.end, property_name="7 Distillery Lane")
        self.url = reverse("ledger:instalments", args=[self.custom.pk])

    def post_data(self, rows, mode="percent", **extra):
        data = {"rows-TOTAL_FORMS": str(len(rows)), "rows-INITIAL_FORMS": "0", "rows-MIN_NUM_FORMS": "0",
                "rows-MAX_NUM_FORMS": "12", "mode": mode}
        for index, (due, value) in enumerate(rows):
            data[f"rows-{index}-due_date"] = due
            data[f"rows-{index}-value"] = value
        data.update(extra)
        return data

    def test_page_suggests_a_plan(self):
        response = self.client.get(self.url, {"rows": 3})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["can_plan"])
        self.assertEqual(response.context["formset"].total_form_count(), 3)
        self.assertContains(response, "No instalments yet")

    def test_preview_then_create(self):
        rows = [(self.start.isoformat(), "50"), (add_months(self.start, 4).isoformat(), "50"), ("", "")]
        response = self.client.post(self.url, self.post_data(rows, preview="1"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["preview"]), 2)
        self.assertFalse(Charge.objects.filter(tenancy=self.custom).exists())
        response = self.client.post(self.url, self.post_data(rows, save="1"))
        self.assertRedirects(response, self.url)
        charges = Charge.objects.filter(tenancy=self.custom, kind=Charge.Kind.RENT)
        self.assertEqual(charges.count(), 4)
        self.assertEqual(sum(c.amount for c in charges), D("10000.00"))

    def test_invalid_plan_shows_the_reason(self):
        response = self.client.post(self.url, self.post_data([(self.start.isoformat(), "40")], save="1"))
        self.assertContains(response, "need to add up to 100%")
        self.assertFalse(Charge.objects.filter(tenancy=self.custom).exists())

    def test_monthly_tenancy_has_no_plan_form(self):
        response = self.client.get(reverse("ledger:instalments", args=[self.tenancy.pk]))
        self.assertFalse(response.context["can_plan"])
        self.assertContains(response, "charged monthly automatically")


class AccessControlTests(RentPagesTestCase):
    def object_urls(self):
        charge = self.charge(self.a, self.start)
        return [
            reverse("ledger:member_statement", args=[self.a.pk]),
            reverse("ledger:charge_create", args=[self.a.pk]),
            reverse("ledger:charge_waive", args=[charge.pk]),
            reverse("ledger:payment_detail", args=[self.payment.pk]),
            reverse("ledger:payment_delete", args=[self.payment.pk]),
            reverse("ledger:receipt", args=[self.payment.pk]),
            reverse("ledger:receipt_pdf", args=[self.payment.pk]),
            reverse("ledger:rent_certificate", args=[self.a.pk]),
            reverse("ledger:rent_certificate_pdf", args=[self.a.pk]),
            reverse("ledger:instalments", args=[self.tenancy.pk]),
        ]

    def list_urls(self):
        return [reverse(name) for name in ("ledger:overview", "ledger:arrears", "ledger:payments",
                                           "ledger:payment_create", "dashboard:home")]

    def test_other_landlord_gets_404_for_every_object(self):
        self.client.force_login(self.other_user)
        for url in self.object_urls():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_other_landlord_cannot_change_anything(self):
        self.client.force_login(self.other_user)
        charge = self.charge(self.a, self.start)
        posts = [
            (reverse("ledger:charge_waive", args=[charge.pk]), {"reason": "x"}),
            (reverse("ledger:charge_reinstate", args=[charge.pk]), {}),
            (reverse("ledger:payment_unallocate", args=[self.payment.pk]), {}),
            (reverse("ledger:payment_allocate", args=[self.payment.pk]), {"action": "oldest"}),
            (reverse("ledger:payment_delete", args=[self.payment.pk]), {}),
            (reverse("ledger:charge_create", args=[self.a.pk]),
             {"kind": "fee", "description": "x", "amount": "1", "due_date": today().isoformat()}),
        ]
        for url, data in posts:
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url, data).status_code, 404)
        charge.refresh_from_db()
        self.assertFalse(charge.is_waived)
        self.assertTrue(Payment.objects.filter(pk=self.payment.pk).exists())
        self.assertTrue(self.payment.allocations.exists())

    def test_anonymous_users_are_sent_to_log_in(self):
        self.client.logout()
        for url in self.list_urls() + self.object_urls():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("login"), response["Location"])

    def test_tenants_cannot_open_landlord_pages(self):
        tenant_user = User.objects.create_user(email="aoife@example.com", password="test-pass-123")
        self.a.tenant.user = tenant_user
        self.a.tenant.save()
        self.client.force_login(tenant_user)
        for url in self.list_urls() + self.object_urls():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response["Location"], reverse("portal:home"))

    def test_viewers_can_look_but_not_change(self):
        viewer = User.objects.create_user(email="viewer@example.com", password="test-pass-123")
        Membership.objects.create(organisation=self.org, user=viewer, role=Membership.Role.VIEWER)
        self.client.force_login(viewer)
        statement = self.client.get(reverse("ledger:member_statement", args=[self.a.pk]))
        self.assertEqual(statement.status_code, 200)
        self.assertNotContains(statement, "Add charge")
        self.assertNotContains(statement, reverse("ledger:payment_unallocate", args=[self.payment.pk]))
        self.assertNotContains(statement, reverse("ledger:payment_create"))
        response = self.client.post(reverse("ledger:payment_create"), {"member": self.b.pk, "amount": "10"})
        self.assertEqual(response.status_code, 403)
        response = self.client.post(reverse("ledger:payment_unallocate", args=[self.payment.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(self.payment.allocations.exists())

    def test_user_content_is_escaped(self):
        services.record_payment(self.org, amount=D("10.00"), received_on=today(), member=self.b,
                                payer_name="<script>alert(1)</script>", reference="<b>ref</b>")
        payment = Payment.objects.get(member=self.b)
        for url in (reverse("ledger:payments"), reverse("ledger:payment_detail", args=[payment.pk]),
                    reverse("ledger:receipt", args=[payment.pk])):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertNotContains(response, "<script>alert(1)</script>")
                self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")
