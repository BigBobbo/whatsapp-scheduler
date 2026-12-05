"""Access control: tenants only ever see their own data; everyone else is turned away."""

from django.test import Client
from django.urls import reverse

from accounts.models import Organisation
from documents.models import Document
from documents.services import upload_document
from ledger.models import Charge
from ledger.services import add_charge, record_payment
from maintenance.services import add_update, create_request

from .helpers import D, PortalTestCase, month_start, pdf_upload


def portal_pages():
    return [
        reverse("portal:home"),
        reverse("portal:payments"),
        reverse("portal:bills"),
        reverse("portal:documents"),
        reverse("portal:maintenance"),
        reverse("portal:maintenance_new"),
        reverse("portal:messages"),
        reverse("portal:settings"),
        reverse("portal:password"),
    ]


class WhoCanUseThePortalTests(PortalTestCase):
    def object_pages(self):
        return [
            reverse("portal:receipt", args=[self.payment.pk]),
            reverse("portal:receipt_pdf", args=[self.payment.pk]),
            reverse("portal:rent_certificate", args=[self.aoife.pk, self.start.year]),
            reverse("portal:rent_certificate_pdf", args=[self.aoife.pk, self.start.year]),
        ]

    def test_anonymous_users_are_sent_to_log_in(self):
        for url in portal_pages() + self.object_pages():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response["Location"].startswith(reverse("login")))
        response = self.client.post(reverse("portal:switch"), {"member": self.aoife.pk})
        self.assertTrue(response["Location"].startswith(reverse("login")))

    def test_landlord_only_users_are_redirected_to_their_dashboard(self):
        self.login(self.landlord)
        for url in portal_pages() + self.object_pages():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(response, reverse("dashboard:home"), fetch_redirect_response=False)
        response = self.client.post(reverse("portal:settings"), {"phone": "0851234567"})
        self.assertRedirects(response, reverse("dashboard:home"), fetch_redirect_response=False)

    def test_a_user_with_no_tenancy_is_refused(self):
        from accounts.models import User

        stranger = User.objects.create_user(email="nobody@example.com", password="test-pass-123")
        self.login(stranger)
        self.assertEqual(self.client.get(reverse("portal:home")).status_code, 403)

    def test_forms_need_a_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.aoife_user)
        with self.assertLogs("django.security.csrf", "WARNING"):
            response = client.post(reverse("portal:settings"), {"phone": "0851234567", "preferred_channel": "email"})
            self.assertEqual(response.status_code, 403)
            response = client.post(reverse("portal:switch"), {"member": self.aoife.pk})
            self.assertEqual(response.status_code, 403)
        self.aoife.tenant.refresh_from_db()
        self.assertEqual(self.aoife.tenant.phone, "+353850000000")  # unchanged

    def test_switch_only_accepts_posts(self):
        self.login()
        self.assertEqual(self.client.get(reverse("portal:switch")).status_code, 405)


class OwnDataOnlyTests(PortalTestCase):
    """Aoife can't see Cian's (her housemate's) or Orla's (another landlord's tenant) private data."""

    def test_another_tenants_charges_are_not_listed(self):
        add_charge(self.cian, kind=Charge.Kind.FEE, description="Lost key for Cian", amount=D("30.00"),
                   due_date=month_start(0))
        add_charge(self.orla, kind=Charge.Kind.FEE, description="Orla's late fee", amount=D("20.00"),
                   due_date=month_start(0))
        self.login()
        for url in (reverse("portal:payments"), reverse("portal:home")):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertNotContains(response, "Lost key for Cian")
                self.assertNotContains(response, "late fee")
                self.assertNotContains(response, self.cian.payment_reference)
        charges = self.client.get(reverse("portal:payments")).context["charges"]
        self.assertTrue(all(charge.member_id == self.aoife.pk for charge in charges))

    def test_another_tenants_receipts_404(self):
        cians = record_payment(self.org, amount=D("100.00"), received_on=month_start(0), member=self.cian)
        self.login()
        for payment in (cians, self.orla_payment):
            for name in ("portal:receipt", "portal:receipt_pdf"):
                with self.subTest(payment=payment.pk, page=name):
                    self.assertEqual(self.client.get(reverse(name, args=[payment.pk])).status_code, 404)

    def test_another_tenants_rent_statements_404(self):
        self.login()
        for member in (self.cian, self.orla):
            for name in ("portal:rent_certificate", "portal:rent_certificate_pdf"):
                with self.subTest(member=member.pk, page=name):
                    response = self.client.get(reverse(name, args=[member.pk, self.start.year]))
                    self.assertEqual(response.status_code, 404)

    def test_another_tenants_documents_404(self):
        cians = upload_document(organisation=self.org, file=pdf_upload(), title="Cian's guarantor form",
                                member=self.cian, visible_to_tenants=True)
        orlas = upload_document(organisation=self.other_org, file=pdf_upload(), title="Orla's lease",
                                kind=Document.Kind.TENANCY_AGREEMENT, tenancy=self.other_tenancy,
                                visible_to_tenants=True)
        business_wide = upload_document(organisation=self.other_org, file=pdf_upload(), title="Other Lets policy",
                                        visible_to_tenants=True)
        self.login()
        for document in (cians, orlas, business_wide):
            with self.subTest(document=document.title):
                response = self.client.get(reverse("portal:document_download", args=[document.pk]))
                self.assertEqual(response.status_code, 404)
        self.assertNotContains(self.client.get(reverse("portal:documents")), "Other Lets policy")

    def test_another_tenants_maintenance_requests_404(self):
        # Cian's request about his own room that he didn't share with the house.
        private = create_request(
            organisation=self.org, property=self.tenancy.property, room=self.cian.room, title="Mould behind my bed",
            reported_by_tenant=self.cian.tenant, reported_by_user=self.cian_user, shared_with_house=False,
            notify=False,
        )
        elsewhere = create_request(
            organisation=self.other_org, property=self.other_tenancy.property, title="Orla's broken window",
            reported_by_tenant=self.orla.tenant, reported_by_user=self.orla_user, notify=False,
        )
        self.login()
        for job in (private, elsewhere):
            with self.subTest(job=job.title):
                url = reverse("portal:maintenance_detail", args=[job.pk])
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url, {"body": "Me too"}).status_code, 404)
                self.assertFalse(job.updates.exists())
        response = self.client.get(reverse("portal:maintenance"))
        self.assertNotContains(response, "Mould behind my bed")
        self.assertNotContains(response, "broken window")

    def test_housemates_see_shared_requests_but_never_internal_notes(self):
        job = create_request(
            organisation=self.org, property=self.tenancy.property, title="Boiler making noises",
            reported_by_tenant=self.cian.tenant, reported_by_user=self.cian_user, notify=False,
        )
        add_update(job, self.landlord, "Plumber says the part costs €180 (internal)", internal=True, notify=False)
        add_update(job, self.landlord, "A plumber is coming on Thursday.", notify=False)
        self.login()
        response = self.client.get(reverse("portal:maintenance_detail", args=[job.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A plumber is coming on Thursday.")
        self.assertNotContains(response, "part costs")
        self.assertContains(response, "by Cian")

    def test_cannot_switch_to_someone_elses_tenancy(self):
        self.login()
        for member in (self.cian, self.orla):
            with self.subTest(member=member.pk):
                response = self.client.post(reverse("portal:switch"), {"member": member.pk})
                self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.post(reverse("portal:switch"), {"member": "abc"}).status_code, 404)
        response = self.client.get(reverse("portal:home"))
        self.assertEqual(response.context["member"], self.aoife)

    def test_a_tampered_session_choice_falls_back_to_the_tenants_own_tenancy(self):
        self.login()
        session = self.client.session
        session["portal_member_id"] = self.orla.pk
        session.save()
        response = self.client.get(reverse("portal:payments"))
        self.assertEqual(response.context["member"], self.aoife)
        self.assertNotIn("portal_member_id", self.client.session)


class EscapingTests(PortalTestCase):
    def test_user_content_is_escaped(self):
        Organisation.objects.filter(pk=self.org.pk).update(name="<b>Lee</b> Lets", bank_account_name="<i>Lee</i>")
        create_request(
            organisation=self.org, property=self.tenancy.property, title="<script>alert(1)</script>",
            description="<img src=x onerror=alert(2)>", reported_by_tenant=self.aoife.tenant,
            reported_by_user=self.aoife_user, notify=False,
        )
        self.login()
        job = self.aoife.tenant.maintenance_requests.get()
        pages = portal_pages() + [reverse("portal:maintenance_detail", args=[job.pk])]
        for url in pages:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertNotContains(response, "<b>Lee</b>")
                self.assertNotContains(response, "<i>Lee</i>")
                self.assertNotContains(response, "<script>alert(1)</script>")
                self.assertNotContains(response, "<img src=x")
        settings_page = self.client.get(reverse("portal:settings"))
        self.assertContains(settings_page, "from &lt;b&gt;Lee&lt;/b&gt; Lets on WhatsApp")
        detail = self.client.get(reverse("portal:maintenance_detail", args=[job.pk]))
        self.assertContains(detail, "&lt;script&gt;alert(1)&lt;/script&gt;")
