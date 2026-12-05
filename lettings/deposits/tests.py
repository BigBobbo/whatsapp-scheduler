import logging
import shutil
import tempfile
from datetime import date
from decimal import Decimal
from unittest import mock

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import Membership, User
from core.testing import make_landlord, make_tenancy
from ledger.models import Charge, Payment
from ledger.services import add_charge, record_payment
from tenancies.models import Tenancy

from . import services
from .models import DepositDeduction, DepositRecord

D = Decimal
MEDIA = tempfile.mkdtemp(prefix="deposits-tests-")
TODAY = date(2027, 6, 10)  # after the test tenancies end on 31 May 2027


class QuietRequestLogs:
    """Expected 400/403/404 responses are part of these tests: keep Django's request warnings quiet."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._request_logger = logging.getLogger("django.request")
        cls._request_level = cls._request_logger.level
        cls._request_logger.setLevel(logging.ERROR)

    @classmethod
    def tearDownClass(cls):
        cls._request_logger.setLevel(cls._request_level)
        super().tearDownClass()


def tearDownModule():
    shutil.rmtree(MEDIA, ignore_errors=True)


def pay(org, member, amount, on=date(2026, 9, 1)):
    return record_payment(org, amount=D(amount), received_on=on, member=member)


def evidence(name="chair.pdf"):
    return SimpleUploadedFile(name, b"%PDF-1.4\n% receipt\n", content_type="application/pdf")


class PositionTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), deposit=D("1000.00"))
        self.a, self.b = list(self.tenancy.members.order_by("id"))

    def test_due_paid_and_held_come_from_deposit_allocations(self):
        position = services.deposit_status(self.a)
        self.assertEqual(
            (position.due, position.paid, position.held, position.status),
            (D("500.00"), D("0.00"), D("0.00"), "awaiting"),
        )
        pay(self.org, self.a, "200.00")
        position = services.deposit_status(self.a)
        self.assertEqual((position.paid, position.outstanding, position.status), (D("200.00"), D("300.00"), "awaiting"))
        pay(self.org, self.a, "800.00")  # 300 more for the deposit, the rest goes to rent
        position = services.deposit_status(self.a)
        self.assertEqual(
            (position.paid, position.held, position.outstanding, position.status),
            (D("500.00"), D("500.00"), D("0.00"), "held"),
        )
        self.assertEqual(services.deposit_status(self.b).paid, D("0.00"))

    def test_no_deposit(self):
        tenancy = make_tenancy(self.org, tenants=1, deposit=D("0"), property_name="4 No Deposit Lane")
        member = tenancy.members.get()
        self.assertEqual(services.deposit_status(member).status, services.NO_DEPOSIT)
        self.assertIsNone(services.sync_record(member))
        self.assertEqual([p.member for p in services.register(self.org)], [self.a, self.b])

    def test_sync_record_follows_the_ledger_but_keeps_the_landlords_status(self):
        record = services.sync_record(self.a)
        self.assertEqual(record.status, DepositRecord.Status.AWAITING)
        pay(self.org, self.a, "500.00")
        self.assertEqual(services.sync_record(self.a).status, DepositRecord.Status.HELD)
        services.mark_disputed(record)
        self.assertEqual(services.sync_record(self.a).status, DepositRecord.Status.DISPUTED)
        self.assertEqual(DepositRecord.objects.count(), 1)

    def test_positions_in_bulk_match_one_by_one(self):
        pay(self.org, self.a, "500.00")
        bulk = services.positions(self.tenancy.members.order_by("id"))
        single = [services.deposit_status(m) for m in (self.a, self.b)]
        self.assertEqual([(p.due, p.paid, p.status) for p in bulk], [(p.due, p.paid, p.status) for p in single])

    def test_register_filters_and_total_held(self):
        pay(self.org, self.a, "500.00")
        later = make_tenancy(
            self.org,
            tenants=1,
            deposit=D("400"),
            start=date(2027, 9, 1),
            end=date(2028, 5, 31),
            property_name="5 Next Year Road",
        )
        self.assertEqual(later.academic_year, "2027/28")
        self.assertEqual(
            [p.member for p in services.register(self.org, academic_year="2027/28")], [later.members.get()]
        )
        self.assertEqual([p.member for p in services.register(self.org, status="held")], [self.a])
        self.assertEqual(
            [p.member for p in services.register(self.org, property=later.property)], [later.members.get()]
        )
        self.assertEqual(services.total_held(self.org), D("500.00"))
        self.assertEqual(services.sync_all(self.org), 3)

    def test_cap_warning(self):
        tenancy = make_tenancy(
            self.org, tenants=1, rent=D("600.00"), deposit=D("900.00"), property_name="6 Big Deposit Row"
        )
        position = services.deposit_status(tenancy.members.get())
        self.assertIn("more than one month's rent", services.deposit_cap_warning(position))
        self.assertEqual(services.deposit_cap_warning(services.deposit_status(self.a)), "")


class DeductionTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), deposit=D("1000.00"))
        self.a, self.b = list(self.tenancy.members.order_by("id"))
        pay(self.org, self.a, "500.00")
        self.record = services.sync_record(self.a)

    def test_deductions_cannot_exceed_the_deposit_held(self):
        services.add_deduction(self.record, reason="Broken chair", amount=D("300.00"))
        with self.assertRaisesMessage(ValidationError, "can't add up to more than the deposit held"):
            services.add_deduction(self.record, reason="Cleaning", amount=D("200.01"))
        services.add_deduction(self.record, reason="Cleaning", amount=D("200.00"))
        self.assertEqual(services.deposit_status(self.a).to_return, D("0.00"))

    def test_deduction_needs_a_reason_a_positive_amount_and_a_paid_deposit(self):
        with self.assertRaises(ValidationError):
            services.add_deduction(self.record, reason="  ", amount=D("10"))
        with self.assertRaises(ValidationError):
            services.add_deduction(self.record, reason="Cleaning", amount=D("0"))
        unpaid = services.sync_record(self.b)
        with self.assertRaisesMessage(ValidationError, "nothing to deduct from"):
            services.add_deduction(unpaid, reason="Cleaning", amount=D("10"))
        self.assertFalse(DepositDeduction.objects.exists())

    def test_deduction_cannot_cover_another_tenants_charge(self):
        their_rent = Charge.objects.filter(member=self.b, kind=Charge.Kind.RENT).first()
        with self.assertRaisesMessage(ValidationError, "different tenant"):
            services.add_deduction(self.record, reason="Rent", amount=D("10"), charge=their_rent)

    def test_deduction_covering_a_charge_is_capped_at_what_is_unpaid(self):
        key = add_charge(
            self.a, kind=Charge.Kind.FEE, description="Replacement key", amount=D("30.00"), due_date=date(2026, 10, 1)
        )
        self.assertIn(key, services.deductible_charges(self.a))
        services.add_deduction(self.record, reason="Replacement key", amount=D("20.00"), charge=key)
        with self.assertRaisesMessage(ValidationError, "is unpaid"):
            services.add_deduction(self.record, reason="Key again", amount=D("10.01"), charge=key)
        services.add_deduction(self.record, reason="Key again", amount=D("10.00"), charge=key)
        self.assertNotIn(key, services.deductible_charges(self.a))

    def test_removing_and_no_changes_after_the_return(self):
        deduction = services.add_deduction(self.record, reason="Cleaning", amount=D("50.00"))
        services.remove_deduction(deduction)
        deduction = services.add_deduction(self.record, reason="Cleaning", amount=D("50.00"))
        with mock.patch("deposits.services.today", return_value=TODAY):
            services.mark_returned(self.record, D("450.00"), TODAY, "bank_transfer")
        with self.assertRaisesMessage(ValidationError, "already been returned"):
            services.add_deduction(self.record, reason="More", amount=D("1"))
        with self.assertRaisesMessage(ValidationError, "already been returned"):
            services.remove_deduction(deduction)


@mock.patch("deposits.services.today", return_value=TODAY)
class ReturnTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), deposit=D("1000.00"))
        self.a, self.b = list(self.tenancy.members.order_by("id"))
        pay(self.org, self.a, "500.00")
        self.record = services.sync_record(self.a)

    def test_full_return(self, _today):
        services.propose_return(self.a)
        self.record.refresh_from_db()
        self.assertEqual(self.record.status, DepositRecord.Status.RETURN_PENDING)
        self.assertIsNotNone(self.record.proposed_at)
        services.mark_returned(self.record, D("500.00"), date(2027, 6, 3), "bank_transfer")
        self.record.refresh_from_db()
        self.assertEqual((self.record.status, self.record.returned_amount), ("returned", D("500.00")))
        position = services.deposit_status(self.a)
        self.assertEqual((position.held, position.to_return, position.returned), (D("0.00"), D("0.00"), D("500.00")))
        with self.assertRaisesMessage(ValidationError, "already recorded"):
            services.mark_returned(self.record, D("500.00"), date(2027, 6, 3), "bank_transfer")

    def test_return_must_equal_paid_less_deductions_to_the_cent(self, _today):
        services.add_deduction(self.record, reason="Carpet clean", amount=D("60.00"))
        with self.assertRaisesMessage(ValidationError, "at most €440.00"):
            services.mark_returned(self.record, D("440.01"), date(2027, 6, 3), "bank_transfer")
        with self.assertRaisesMessage(ValidationError, "Add a deduction"):
            services.mark_returned(self.record, D("439.99"), date(2027, 6, 3), "bank_transfer")
        services.mark_returned(self.record, D("440.00"), date(2027, 6, 3), "cheque")
        self.record.refresh_from_db()
        self.assertEqual(self.record.status, DepositRecord.Status.PART_RETURNED)
        self.assertEqual(services.deposit_status(self.a).held, D("0.00"))

    def test_return_date_method_and_nothing_received(self, _today):
        with self.assertRaisesMessage(ValidationError, "future"):
            services.mark_returned(self.record, D("500.00"), date(2027, 6, 11), "bank_transfer")
        with self.assertRaisesMessage(ValidationError, "Choose how"):
            services.mark_returned(self.record, D("500.00"), date(2027, 6, 1), "bitcoin")
        unpaid = services.sync_record(self.b)
        with self.assertRaisesMessage(ValidationError, "nothing to return"):
            services.mark_returned(unpaid, D("0.00"), date(2027, 6, 1), "cash")
        with self.assertRaisesMessage(ValidationError, "nothing to return"):
            services.propose_return(self.b)

    def test_deduction_pays_the_linked_charge_and_reopen_reverses_it(self, _today):
        may_rent = Charge.objects.get(member=self.a, kind=Charge.Kind.RENT, period_start=date(2027, 5, 1))
        self.assertEqual(may_rent.amount_paid, D("0.00"))
        services.add_deduction(self.record, reason="Unpaid rent for May", amount=D("300.00"), charge=may_rent)
        services.mark_returned(self.record, D("200.00"), date(2027, 6, 2), "bank_transfer", user=self.user)
        self.assertEqual(may_rent.amount_paid, D("300.00"))
        payment = DepositDeduction.objects.get().payment
        self.assertEqual((payment.method, payment.amount, payment.member), (Payment.Method.OTHER, D("300.00"), self.a))
        services.reopen_record(self.record)
        self.record.refresh_from_db()
        self.assertEqual(self.record.status, DepositRecord.Status.HELD)
        self.assertIsNone(self.record.returned_on)
        self.assertEqual(may_rent.amount_paid, D("0.00"))
        self.assertFalse(Payment.objects.filter(pk=payment.pk).exists())

    def test_linked_charge_paid_meanwhile_blocks_the_return(self, _today):
        may_rent = Charge.objects.get(member=self.a, kind=Charge.Kind.RENT, period_start=date(2027, 5, 1))
        services.add_deduction(self.record, reason="Unpaid rent for May", amount=D("300.00"), charge=may_rent)
        pay(self.org, self.a, "9000.00", on=date(2027, 6, 1))  # clears every charge
        with self.assertRaisesMessage(ValidationError, "is unpaid"):
            services.mark_returned(self.record, D("200.00"), date(2027, 6, 2), "bank_transfer")
        self.record.refresh_from_db()
        self.assertIsNone(self.record.returned_on)


class QueueTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.ending = make_tenancy(
            self.org, tenants=1, deposit=D("500"), end=date(2027, 5, 31), property_name="1 Ending Road"
        )
        self.later = make_tenancy(
            self.org, tenants=1, deposit=D("500"), end=date(2027, 8, 31), property_name="2 Later Road"
        )
        self.ended = make_tenancy(
            self.org, tenants=2, deposit=D("1000"), end=date(2027, 4, 30), property_name="3 Ended Road"
        )
        self.ended.status = Tenancy.Status.ENDED
        self.ended.save()
        for tenancy in (self.ending, self.later, self.ended):
            for member in tenancy.members.all():
                pay(self.org, member, tenancy.deposit_amount / tenancy.members.count())
        self.returned, self.waiting = list(self.ended.members.order_by("id"))
        record = services.sync_record(self.returned)
        with mock.patch("deposits.services.today", return_value=TODAY):
            services.mark_returned(record, D("500.00"), date(2027, 5, 5), "bank_transfer")

    def test_queue_has_ending_soon_and_ended_without_return(self):
        rows = services.end_of_term_queue(self.org, on=date(2027, 5, 15))
        self.assertEqual([r.member for r in rows], [self.waiting, self.ending.members.get()])
        self.assertEqual([r.label for r in rows], ["Ended 15 days ago", "Ends in 16 days"])
        self.assertTrue(rows[0].needs_action_now)

    def test_cancelled_tenancy_with_a_paid_deposit_is_queued(self):
        self.later.status = Tenancy.Status.CANCELLED
        self.later.save()
        rows = services.end_of_term_queue(self.org, on=date(2027, 1, 10))
        self.assertEqual([(r.member, r.label) for r in rows], [(self.later.members.get(), "Tenancy cancelled")])

    def test_queue_is_per_organisation(self):
        _, other_org = make_landlord(email="b@example.com", org_name="B")
        self.assertEqual(services.end_of_term_queue(other_org, on=date(2027, 5, 15)), [])


class SummaryTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=1, rent=D("600.00"), deposit=D("600.00"))
        self.member = self.tenancy.members.get()
        pay(self.org, self.member, "600.00")
        self.record = services.sync_record(self.member)

    @override_settings(MEDIA_ROOT=MEDIA)
    def test_deductions_are_hidden_until_the_return_is_proposed(self):
        services.add_deduction(self.record, reason="Broken chair", amount=D("45.00"), evidence=evidence())
        self.record.notes = "Private landlord note"
        self.record.save()
        summary = services.deposit_summary(self.member)
        self.assertEqual(
            (summary.status, summary.held, summary.deductions, summary.to_return), ("held", D("600.00"), (), None)
        )
        self.assertNotIn("Private landlord note", repr(summary))
        services.propose_return(self.member)
        summary = services.deposit_summary(self.member)
        self.assertEqual(summary.status, "return_pending")
        self.assertEqual([(d.reason, d.amount) for d in summary.deductions], [("Broken chair", D("45.00"))])
        self.assertTrue(summary.deductions[0].evidence_url)
        self.assertEqual(summary.to_return, D("555.00"))
        self.assertIn("€555.00", summary.message)

    def test_awaiting_message_quotes_the_payment_reference(self):
        tenancy = make_tenancy(self.org, tenants=1, deposit=D("500"), property_name="7 Unpaid Street")
        member = tenancy.members.get()
        summary = services.deposit_summary(member)
        self.assertEqual(summary.status, "awaiting")
        self.assertIn(member.payment_reference, summary.message)


@override_settings(MEDIA_ROOT=MEDIA)
class ViewTests(QuietRequestLogs, TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), deposit=D("1000.00"))
        self.a, self.b = list(self.tenancy.members.order_by("id"))
        pay(self.org, self.a, "500.00")
        self.other_user, self.other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        self.other = make_tenancy(
            self.other_org, tenants=1, deposit=D("700"), property_name="8 Other Street"
        ).members.get()
        pay(self.other_org, self.other, "700.00")
        self.client.force_login(self.user)

    def url(self, name, *args):
        return reverse(f"deposits:{name}", args=args)

    def tenant_login(self, member, email="tenant@example.com"):
        user = User.objects.create_user(email=email, password="test-pass-123")
        member.tenant.user = user
        member.tenant.save()
        self.client.force_login(user)

    def test_register_shows_due_received_held_and_filters(self):
        response = self.client.get(self.url("home"))
        self.assertEqual(response.status_code, 200)
        rows = response.context["rows"]
        self.assertEqual([r.member for r in rows], [self.a, self.b])
        self.assertEqual(response.context["totals"]["held"], D("500.00"))
        self.assertContains(response, self.a.tenant.full_name)
        self.assertNotContains(response, "8 Other Street")
        response = self.client.get(self.url("home"), {"status": "awaiting"})
        self.assertEqual([r.member for r in response.context["rows"]], [self.b])
        response = self.client.get(self.url("home"), {"property": self.other.tenancy.property.pk})
        self.assertEqual(response.status_code, 200)  # someone else's house is just an invalid filter
        self.assertEqual(len(response.context["rows"]), 2)

    def test_detail_and_statement(self):
        record = services.sync_record(self.a)
        services.add_deduction(record, reason="Broken chair", amount=D("45.00"))
        response = self.client.get(self.url("detail", self.a.pk))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Broken chair")
        self.assertContains(response, "€455.00")
        response = self.client.get(self.url("statement", self.a.pk))
        self.assertContains(response, "Deposit statement")
        self.assertContains(response, "Broken chair")
        self.assertContains(response, "Draft")

    def test_other_organisation_gets_404(self):
        record = services.sync_record(self.other)
        deduction = services.add_deduction(record, reason="Cleaning", amount=D("20"), evidence=evidence())
        for url in [
            self.url("detail", self.other.pk),
            self.url("statement", self.other.pk),
            self.url("deduction_evidence", deduction.pk),
        ]:
            self.assertEqual(self.client.get(url).status_code, 404, url)
        posts = {
            "deduction_add": {"reason": "x", "amount": "10"},
            "propose": {},
            "record_return": {"amount": "680", "returned_on": "2026-12-01", "method": "cash"},
            "dispute": {},
            "reopen": {},
            "notes": {"notes": "x"},
        }
        for name, data in posts.items():
            self.assertEqual(self.client.post(self.url(name, self.other.pk), data).status_code, 404, name)
        self.assertEqual(self.client.post(self.url("deduction_delete", deduction.pk)).status_code, 404)
        record.refresh_from_db()
        self.assertEqual((record.status, record.deductions.count(), record.notes), ("held", 1, ""))

    def test_tenants_cannot_open_landlord_pages(self):
        self.tenant_login(self.a)
        for url in [self.url("home"), self.url("detail", self.a.pk), self.url("statement", self.a.pk)]:
            self.assertRedirects(self.client.get(url), reverse("portal:home"), fetch_redirect_response=False)
        self.client.post(self.url("propose", self.a.pk))
        self.assertFalse(DepositRecord.objects.filter(status="return_pending").exists())

    def test_viewer_can_look_but_not_change(self):
        viewer = User.objects.create_user(email="viewer@example.com", password="test-pass-123")
        Membership.objects.create(organisation=self.org, user=viewer, role=Membership.Role.VIEWER)
        self.client.force_login(viewer)
        response = self.client.get(self.url("detail", self.a.pk))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Add deduction")
        self.assertEqual(self.client.post(self.url("propose", self.a.pk)).status_code, 403)

    def test_add_deduction_propose_and_record_return(self):
        response = self.client.post(
            self.url("deduction_add", self.a.pk),
            {"reason": "Replace desk chair", "amount": "45.00", "evidence": evidence()},
        )
        self.assertRedirects(response, self.url("detail", self.a.pk))
        deduction = DepositDeduction.objects.get()
        self.assertTrue(deduction.evidence.name.startswith("deposits/evidence/"))
        self.assertEqual(self.client.get(self.url("deduction_evidence", deduction.pk)).status_code, 200)
        response = self.client.post(self.url("deduction_add", self.a.pk), {"reason": "Too much", "amount": "455.01"})
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "more than the deposit held", status_code=400)
        self.client.post(self.url("propose", self.a.pk))
        self.assertEqual(services.deposit_status(self.a).status, "return_pending")
        response = self.client.post(
            self.url("record_return", self.a.pk),
            {"amount": "455.00", "returned_on": "2026-12-01", "method": "bank_transfer"},
        )
        self.assertRedirects(response, self.url("detail", self.a.pk))
        record = DepositRecord.objects.get(member=self.a)
        self.assertEqual(
            (record.status, record.returned_amount, record.returned_on),
            ("part_returned", D("455.00"), date(2026, 12, 1)),
        )

    def test_record_return_with_wrong_amount_shows_an_error(self):
        response = self.client.post(
            self.url("record_return", self.a.pk), {"amount": "400.00", "returned_on": "2026-12-01", "method": "cash"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Add a deduction", status_code=400)
        self.assertIsNone(DepositRecord.objects.get(member=self.a).returned_on)

    def test_tenant_statement_and_evidence_are_their_own_and_only_once_shared(self):
        record = services.sync_record(self.a)
        deduction = services.add_deduction(record, reason="Broken chair", amount=D("45.00"), evidence=evidence())
        self.tenant_login(self.a)
        response = self.client.get(self.url("tenant_statement", self.a.pk))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Broken chair")
        self.assertEqual(self.client.get(self.url("tenant_evidence", deduction.pk)).status_code, 404)
        services.propose_return(self.a)
        response = self.client.get(self.url("tenant_statement", self.a.pk))
        self.assertContains(response, "Broken chair")
        self.assertEqual(self.client.get(self.url("tenant_evidence", deduction.pk)).status_code, 200)
        self.assertEqual(self.client.get(self.url("tenant_statement", self.b.pk)).status_code, 404)
        self.tenant_login(self.b, email="housemate@example.com")
        self.assertEqual(self.client.get(self.url("tenant_evidence", deduction.pk)).status_code, 404)
        self.assertEqual(self.client.get(self.url("tenant_statement", self.a.pk)).status_code, 404)
