"""Every portal page renders for a tenant and shows the right numbers, links and documents."""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from core.utils import format_eur, today
from documents import signing
from documents.models import Document
from documents.services import upload_document
from ledger.models import Charge
from ledger.services import add_charge, record_payment
from maintenance.services import create_request
from messaging.models import Channel, Message
from tenancies.models import Tenancy
from utilities import services as utilities
from utilities.models import UtilityBill

from .helpers import (
    D,
    PortalTestCase,
    make_joint_house,
    month_start,
    pdf_upload,
    tenant_user,
)


class EveryPageRendersTests(PortalTestCase):
    def test_every_page_renders_for_a_tenant(self):
        self.login()
        year = self.start.year
        urls = [
            reverse("portal:home"),
            reverse("portal:payments"),
            reverse("portal:receipt", args=[self.payment.pk]),
            reverse("portal:rent_certificate", args=[self.aoife.pk, year]),
            reverse("portal:bills"),
            reverse("portal:documents"),
            reverse("portal:maintenance"),
            reverse("portal:maintenance_new"),
            reverse("portal:messages"),
            reverse("portal:settings"),
            reverse("portal:password"),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, "portal/base.html")
                self.assertContains(response, "14 College Road")  # the layout shows the tenant's home
                self.assertContains(response, reverse("portal:settings"))
                self.assertContains(response, 'id="content"')

    def test_a_draft_tenancy_has_nothing_to_pay_yet(self):
        draft = make_joint_house(
            self.org, [("Méabh", "Brennan")], start=month_start(9), property_name="7 Distillery Lane", activate=False
        )
        user = tenant_user(draft.members.get().tenant)
        self.login(user)
        response = self.client.get(reverse("portal:home"))
        self.assertContains(response, "Nothing to pay yet")
        self.assertContains(response, "getting your tenancy at 7 Distillery Lane ready")
        response = self.client.get(reverse("portal:payments"))
        self.assertContains(response, "No charges yet")


class HomeTests(PortalTestCase):
    def test_home_shows_what_is_owed_how_to_pay_and_the_tenancy(self):
        self.login()
        response = self.client.get(reverse("portal:home"))
        self.assertContains(response, "Hi Aoife")
        self.assertContains(response, "You owe")
        self.assertEqual(response.context["balance"].outstanding, D("650.00"))
        self.assertContains(response, "€650.00")
        # Next payment: next month's rent.
        next_payment = response.context["next_payment"]
        self.assertEqual((next_payment.due_date, next_payment.amount), (month_start(1), D("650.00")))
        # How to pay: account name, formatted IBAN (compact for copying), BIC and her own reference.
        self.assertContains(response, "Lee Lets Ltd")
        self.assertContains(response, "IE29 AIBK 9311 5212 3456 78")
        self.assertContains(response, 'data-copy="IE29AIBK93115212345678"')
        self.assertContains(response, "AIBKIE2D")
        self.assertContains(response, self.aoife.payment_reference)
        self.assertNotContains(response, self.cian.payment_reference)
        self.assertContains(response, "Use this exact reference")
        self.assertContains(response, "€1,000 a day for the first 48 hours")
        # Tenancy summary: room, dates, lease type, housemates by first name only.
        self.assertContains(response, "Room 1")
        self.assertContains(response, "Joint lease for the whole house")
        self.assertEqual(response.context["housemates"], ["Cian"])
        self.assertNotContains(response, "Walsh")
        self.assertContains(response, "€650.00 a month")

    def test_all_paid_up_with_the_next_due_date_and_amount(self):
        record_payment(self.org, amount=D("650.00"), received_on=today(), member=self.aoife)
        self.login()
        response = self.client.get(reverse("portal:home"))
        self.assertContains(response, "All paid up")
        self.assertNotContains(response, "You owe")
        self.assertContains(response, f"due {month_start(1):%A} {month_start(1).day} {month_start(1):%B %Y}")

    def test_next_payment_adds_up_charges_due_the_same_day(self):
        add_charge(self.aoife, kind=Charge.Kind.FEE, description="Replacement key", amount=D("25.00"),
                   due_date=month_start(1))
        self.login()
        response = self.client.get(reverse("portal:home"))
        self.assertEqual(response.context["next_payment"].amount, D("675.00"))

    def test_home_lists_signatures_open_requests_and_landlord_messages(self):
        lease = upload_document(
            organisation=self.org, file=pdf_upload(), title="Tenancy agreement 2026/27",
            kind=Document.Kind.TENANCY_AGREEMENT, tenancy=self.tenancy,
        )
        signing.create_signature_request(tenancy=self.tenancy, document=lease, email=False)
        job = create_request(
            organisation=self.org, property=self.tenancy.property, title="Shower won't drain",
            reported_by_tenant=self.aoife.tenant, reported_by_user=self.aoife_user, notify=False,
        )
        Message.objects.create(
            organisation=self.org, tenant=self.aoife.tenant, member=self.aoife, channel=Channel.WHATSAPP,
            body="Hi Aoife, bins go out on Tuesday.", status=Message.Status.SENT, sent_at=timezone.now(),
        )
        Message.objects.create(  # not sent yet: not shown
            organisation=self.org, tenant=self.aoife.tenant, channel=Channel.EMAIL, body="Rent is due soon",
            status=Message.Status.SCHEDULED, scheduled_for=timezone.now() + timedelta(days=1),
        )
        self.login()
        response = self.client.get(reverse("portal:home"))
        self.assertContains(response, "Waiting for your signature")
        self.assertContains(response, "Tenancy agreement 2026/27")
        party = lease.signature_requests.get().parties.get(member=self.aoife)
        self.assertContains(response, party.sign_path)
        self.assertNotContains(response, lease.signature_requests.get().parties.get(member=self.cian).sign_path)
        self.assertContains(response, reverse("portal:maintenance_detail", args=[job.pk]))
        self.assertContains(response, "Shower won&#x27;t drain")
        self.assertContains(response, "bins go out on Tuesday")
        self.assertNotContains(response, "Rent is due soon")


class RentPageTests(PortalTestCase):
    def test_statement_charges_payments_and_tax_credit(self):
        self.login()
        response = self.client.get(reverse("portal:payments"))
        self.assertEqual(response.status_code, 200)
        # Statement to date: deposit + three months' rent charged, €1,950 paid, €650 owed now.
        lines = response.context["lines"]
        self.assertEqual(sum(line["debit"] for line in lines), D("2600.00"))
        self.assertEqual(sum(line["credit"] for line in lines), D("1950.00"))
        self.assertEqual(lines[-1]["balance"], D("650.00"))
        self.assertTrue(all(line["date"] <= today() for line in lines))
        # Every charge (including future rent) is in the schedule with its status.
        charges = response.context["charges"]
        self.assertEqual(len(charges), 10)  # deposit + nine months' rent
        self.assertEqual([c.status for c in charges[:3]], ["paid", "paid", "paid"])
        self.assertIn(charges[3].status, ("overdue", "due"))
        self.assertContains(response, "Upcoming")
        # Payments with receipt links, and the Rent Tax Credit details.
        self.assertContains(response, reverse("portal:receipt", args=[self.payment.pk]))
        self.assertContains(response, reverse("portal:receipt_pdf", args=[self.payment.pk]))
        self.assertContains(response, "RT-12345")
        self.assertContains(response, "Revenue myAccount")
        self.assertContains(response, "1 Main Street<br>Cork")
        self.assertEqual(response.context["tax_years"], [self.start.year])
        self.assertContains(response, reverse("portal:rent_certificate", args=[self.aoife.pk, self.start.year]))

    def test_whole_house_payment_names_housemates_by_first_name(self):
        from ledger.models import Payment
        from ledger.services import allocate_payment

        house = record_payment(self.org, amount=D("1300.00"), received_on=today(), member=self.cian, allocate=False)
        allocate_payment(house, plan=[(self._rent(self.aoife, 2), D("650.00")), (self._rent(self.cian, 0), D("650.00"))])
        self.login()
        response = self.client.get(reverse("portal:payments"))
        self.assertContains(response, "Paid by Cian:")
        self.assertNotContains(response, "Cian Walsh")
        # Cian's own payment isn't Aoife's to get a receipt for.
        self.assertNotContains(response, reverse("portal:receipt", args=[house.pk]))
        self.assertEqual(Payment.objects.filter(member=self.cian).count(), 1)

    def _rent(self, member, index):
        return Charge.objects.filter(member=member, kind=Charge.Kind.RENT).order_by("due_date")[index]

    def test_receipt_html_and_pdf(self):
        self.login()
        response = self.client.get(reverse("portal:receipt", args=[self.payment.pk]))
        self.assertContains(response, f"No. {self.payment.receipt_number}")
        self.assertContains(response, "€1,950.00")
        self.assertContains(response, "AOIFE BYRNE")
        pdf = self.client.get(reverse("portal:receipt_pdf", args=[self.payment.pk]))
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        self.assertIn(f"receipt-{self.payment.receipt_number}.pdf", pdf["Content-Disposition"])
        self.assertIn("no-store", pdf["Cache-Control"])

    def test_rent_certificate_html_and_pdf(self):
        self.login()
        year = self.start.year
        response = self.client.get(reverse("portal:rent_certificate", args=[self.aoife.pk, year]))
        self.assertEqual(response.context["summary"].total, D("1300.00"))  # rent only, not the deposit
        self.assertContains(response, "RT-12345")
        self.assertContains(response, f"Rent paid in {year}")
        pdf = self.client.get(reverse("portal:rent_certificate_pdf", args=[self.aoife.pk, year]))
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        self.assertIn(f"rent-paid-{year}-aoife-byrne.pdf", pdf["Content-Disposition"])

    def test_certificate_for_a_year_without_rent_says_so_and_silly_years_404(self):
        self.login()
        response = self.client.get(reverse("portal:rent_certificate", args=[self.aoife.pk, 2001]))
        self.assertContains(response, "No rent was paid for you in 2001")
        response = self.client.get(reverse("portal:rent_certificate", args=[self.aoife.pk, 1999]))
        self.assertEqual(response.status_code, 404)
        response = self.client.get(reverse("portal:rent_certificate", args=[self.aoife.pk, today().year + 5]))
        self.assertEqual(response.status_code, 404)

    def test_matched_bank_payments_say_they_landed(self):
        from banking.models import BankAccount, BankTransaction

        account = BankAccount.objects.create(organisation=self.org, name="Rent account")
        BankTransaction.objects.create(
            account=account, booking_date=self.start, amount=D("1950.00"), narrative="AOIFE BYRNE",
            fingerprint="portal-test-1", payment=self.payment, status=BankTransaction.Status.MATCHED,
        )
        self.login()
        response = self.client.get(reverse("portal:payments"))
        self.assertContains(response, "Landed in the bank")


class BillsTests(PortalTestCase):
    def test_bills_show_my_share_status_and_the_bill_copy(self):
        bill = UtilityBill.objects.create(
            organisation=self.org, property=self.tenancy.property, kind=UtilityBill.Kind.ELECTRICITY,
            supplier="Electric Ireland", period_start=self.start, period_end=month_start(-1) - timedelta(days=1),
            amount=D("150.00"), due_date=today() + timedelta(days=14), document=pdf_upload("bill.pdf"),
        )
        utilities.recharge(bill)
        self.login()
        response = self.client.get(reverse("portal:bills"))
        self.assertContains(response, "Electricity · Electric Ireland")
        self.assertContains(response, "€75.00")
        self.assertContains(response, "shared 2 ways")
        self.assertContains(response, reverse("utilities:tenant_bill_document", args=[bill.pk]))
        self.assertEqual(response.context["bills_owed"], D("75.00"))
        download = self.client.get(reverse("utilities:tenant_bill_document", args=[bill.pk]))
        self.assertEqual(download.status_code, 200)
        # The deposit: €650 paid and held.
        deposit = response.context["deposit"]
        self.assertEqual((deposit.due, deposit.paid), (D("650.00"), D("650.00")))
        self.assertContains(response, "Your deposit")
        self.assertContains(response, deposit.statement_url)

    def test_empty_bills(self):
        self.login()
        response = self.client.get(reverse("portal:bills"))
        self.assertContains(response, "No bills yet")


class DocumentsTests(PortalTestCase):
    def test_documents_list_and_download(self):
        mine = upload_document(organisation=self.org, file=pdf_upload(), title="Aoife's inventory",
                               kind=Document.Kind.INVENTORY, member=self.aoife, visible_to_tenants=True)
        house = upload_document(organisation=self.org, file=pdf_upload(), title="House rules",
                                kind=Document.Kind.HOUSE_RULES, property=self.tenancy.property, visible_to_tenants=True)
        private = upload_document(organisation=self.org, file=pdf_upload(), title="Landlord notes",
                                  property=self.tenancy.property, visible_to_tenants=False)
        cians = upload_document(organisation=self.org, file=pdf_upload(), title="Cian's inventory",
                                member=self.cian, visible_to_tenants=True)
        self.login()
        response = self.client.get(reverse("portal:documents"))
        self.assertEqual({d.pk for d in response.context["documents"]}, {mine.pk, house.pk})
        self.assertContains(response, "Aoife&#x27;s inventory")
        self.assertNotContains(response, "Landlord notes")
        self.assertNotContains(response, "Cian&#x27;s inventory")
        download = self.client.get(reverse("portal:document_download", args=[house.pk]))
        self.assertEqual(download.status_code, 200)
        self.assertIn("attachment", download["Content-Disposition"])
        self.assertEqual(b"".join(download.streaming_content), b"".join(pdf_upload().chunks()))
        inline = self.client.get(reverse("portal:document_download", args=[house.pk]), {"inline": "1"})
        self.assertIn("inline", inline["Content-Disposition"])
        for hidden in (private, cians):
            with self.subTest(document=hidden.title):
                self.assertEqual(self.client.get(reverse("portal:document_download", args=[hidden.pk])).status_code, 404)

    def test_empty_documents(self):
        self.login()
        self.assertContains(self.client.get(reverse("portal:documents")), "No documents yet")


class MessagesTests(PortalTestCase):
    def test_messages_page_lists_what_was_sent_once(self):
        failed = Message.objects.create(
            organisation=self.org, tenant=self.aoife.tenant, channel=Channel.WHATSAPP, body="Gas safety check on Friday",
            status=Message.Status.FAILED, failed_at=timezone.now(),
        )
        Message.objects.create(
            organisation=self.org, tenant=self.aoife.tenant, channel=Channel.EMAIL, body="Gas safety check on Friday",
            subject="Gas check", status=Message.Status.SENT, sent_at=timezone.now(), fallback_for=failed,
        )
        Message.objects.create(
            organisation=self.org, tenant=self.cian.tenant, channel=Channel.EMAIL, body="Cian, you owe rent",
            status=Message.Status.SENT, sent_at=timezone.now(),
        )
        self.login()
        response = self.client.get(reverse("portal:messages"))
        self.assertEqual(len(response.context["landlord_messages"]), 1)
        self.assertContains(response, "Gas safety check on Friday", count=1)
        self.assertNotContains(response, "Cian, you owe rent")

    def test_no_messages(self):
        self.login()
        self.assertContains(self.client.get(reverse("portal:messages")), "No messages yet")


class EndedTenancyTests(PortalTestCase):
    def test_an_ended_tenancy_still_shows_its_history_but_no_reporting(self):
        old = make_joint_house(
            self.org, [("Sinéad", "Lynch")], start=month_start(-14), property_name="22 Castle View",
            kind=Tenancy.Kind.INDIVIDUAL, rent=D("600.00"),
        )
        member = old.members.get()
        user = tenant_user(member.tenant)
        self.login(user)
        response = self.client.get(reverse("portal:home"))
        self.assertContains(response, "ended on")
        self.assertNotContains(response, reverse("portal:maintenance_new"))
        self.assertEqual(response.context["housemates"], [])  # room lease: no housemates shown
        self.assertContains(response, "You owe")  # nobody paid anything
        self.assertContains(response, format_eur(D("6000.00")))  # deposit + nine months
