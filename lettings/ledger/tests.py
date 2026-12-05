from datetime import date
from decimal import Decimal
from unittest import mock

from django.test import TestCase

from core.testing import make_landlord, make_tenancy
from core.utils import add_months, generate_reference, split_amount
from ledger import services
from ledger.models import Charge
from tenancies.models import Tenancy
from tenancies.services import compliance_warnings

D = Decimal


class UtilsTests(TestCase):
    def test_split_amount_sums_exactly(self):
        parts = split_amount(D("1000.00"), 3)
        self.assertEqual(parts, [D("333.34"), D("333.33"), D("333.33")])
        self.assertEqual(sum(parts), D("1000.00"))

    def test_add_months_clamps_day(self):
        self.assertEqual(add_months(date(2027, 1, 31), 1), date(2027, 2, 28))

    def test_reference_alphabet_is_unambiguous(self):
        ref = generate_reference()
        self.assertTrue(ref.startswith("R"))
        self.assertFalse(set(ref[1:]) & set("0O1IL2Z5S8B"))


class ScheduleTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()

    def test_monthly_academic_year_schedule(self):
        tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"))
        member = tenancy.members.first()
        rents = Charge.objects.filter(member=member, kind=Charge.Kind.RENT).order_by("due_date")
        self.assertEqual(rents.count(), 9)  # Sept .. May
        self.assertEqual(rents.first().due_date, date(2026, 9, 1))
        self.assertEqual(rents.last().period_end, date(2027, 5, 31))
        self.assertTrue(all(c.amount == D("500.00") for c in rents))
        self.assertEqual(rents.first().description, "Rent, September 2026")

    def test_schedule_is_idempotent(self):
        tenancy = make_tenancy(self.org)
        before = Charge.objects.count()
        services.generate_rent_schedule(tenancy)
        services.generate_deposit_charges(tenancy)
        self.assertEqual(Charge.objects.count(), before)

    def test_short_final_period_is_prorated(self):
        tenancy = make_tenancy(self.org, tenants=1, rent=D("620.00"), end=date(2027, 5, 15))
        last = Charge.objects.filter(kind=Charge.Kind.RENT).order_by("due_date").last()
        self.assertEqual(last.period_start, date(2027, 5, 1))
        self.assertEqual(last.amount, D("300.00"))  # 15/31 of 620

    def test_mid_period_move_in_is_prorated(self):
        tenancy = make_tenancy(self.org, tenants=1, rent=D("600.00"), activate=False)
        member = tenancy.members.get()
        member.move_in_date = date(2026, 9, 16)
        member.save()
        services.generate_rent_schedule(tenancy)
        first = Charge.objects.filter(member=member).order_by("due_date").first()
        self.assertEqual(first.due_date, date(2026, 9, 16))
        self.assertEqual(first.amount, D("300.00"))  # 15 of 30 days

    def test_weekly_schedule(self):
        tenancy = make_tenancy(
            self.org, tenants=1, rent=D("150.00"), frequency=Tenancy.Frequency.WEEKLY,
            start=date(2026, 9, 7), end=date(2026, 12, 18),
        )
        rents = Charge.objects.filter(tenancy=tenancy, kind=Charge.Kind.RENT).order_by("due_date")
        self.assertEqual(rents[1].due_date, date(2026, 9, 14))
        self.assertEqual(rents.last().due_date, date(2026, 12, 14))
        self.assertEqual(rents.last().amount, D("107.14"))  # 5 of 7 days

    def test_deposit_charge_due_on_start(self):
        tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), deposit=D("1000.00"))
        deposits = Charge.objects.filter(tenancy=tenancy, kind=Charge.Kind.DEPOSIT)
        self.assertEqual([c.amount for c in deposits], [D("500.00"), D("500.00")])


class PaymentAndBalanceTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), deposit=D("1000.00"))
        self.a, self.b = list(self.tenancy.members.order_by("id"))

    def test_payment_allocates_deposit_then_oldest_rent(self):
        services.record_payment(self.org, amount=D("750.00"), received_on=date(2026, 9, 1), member=self.a)
        deposit = Charge.objects.get(member=self.a, kind=Charge.Kind.DEPOSIT)
        september = Charge.objects.get(member=self.a, kind=Charge.Kind.RENT, period_start=date(2026, 9, 1))
        self.assertEqual(deposit.amount_paid, D("500.00"))
        self.assertEqual(september.amount_paid, D("250.00"))

    def test_balance_and_arrears(self):
        services.record_payment(self.org, amount=D("1500.00"), received_on=date(2026, 9, 1), member=self.a)
        as_of = date(2026, 11, 5)
        bal_a = services.member_balance(self.a, as_of)
        self.assertEqual(bal_a.charged, D("2000.00"))  # deposit + Sept..Nov rent
        self.assertEqual(bal_a.outstanding, D("500.00"))
        self.assertEqual(bal_a.oldest_unpaid_due, date(2026, 11, 1))
        self.assertEqual(bal_a.days_overdue, 4)
        rows = services.arrears(self.org, as_of)
        self.assertEqual([r.member for r in rows], [self.b, self.a])  # b owes since 1 Sept

    def test_one_student_pays_for_the_house(self):
        sept_a = Charge.objects.get(member=self.a, kind=Charge.Kind.RENT, period_start=date(2026, 9, 1))
        sept_b = Charge.objects.get(member=self.b, kind=Charge.Kind.RENT, period_start=date(2026, 9, 1))
        payment = services.record_payment(
            self.org, amount=D("1000.00"), received_on=date(2026, 9, 2), member=self.a, allocate=False
        )
        services.allocate_payment(payment, plan=[(sept_a, D("500.00")), (sept_b, D("500.00"))])
        self.assertEqual(sept_b.amount_paid, D("500.00"))
        self.assertEqual(payment.unallocated_amount, D("0.00"))

    def test_plan_cannot_exceed_payment(self):
        sept_a = Charge.objects.get(member=self.a, kind=Charge.Kind.RENT, period_start=date(2026, 9, 1))
        payment = services.record_payment(
            self.org, amount=D("100.00"), received_on=date(2026, 9, 2), member=self.a, allocate=False
        )
        with self.assertRaises(ValueError):
            services.allocate_payment(payment, plan=[(sept_a, D("200.00"))])

    def test_overpayment_becomes_credit_and_pays_future_rent(self):
        services.record_payment(self.org, amount=D("10000.00"), received_on=date(2026, 9, 1), member=self.a)
        bal = services.member_balance(self.a, date(2026, 9, 1))
        self.assertEqual(bal.outstanding, D("0.00"))
        self.assertEqual(bal.credit, D("5000.00"))  # 10,000 - deposit 500 - 9 x 500 rent

    def test_collection_summary(self):
        services.record_payment(self.org, amount=D("500.00"), received_on=date(2026, 10, 1), member=self.a)
        with mock.patch("ledger.services.today", return_value=date(2026, 10, 15)):
            summary = services.collection_summary(self.org, date(2026, 9, 10))
        self.assertEqual(summary.expected, D("1000.00"))
        self.assertEqual(summary.collected, D("0.00"))  # a's 500 went to the deposit first

    def test_statement_running_balance(self):
        services.record_payment(self.org, amount=D("500.00"), received_on=date(2026, 9, 1), member=self.a)
        lines = services.statement(self.a)
        self.assertEqual(lines[0]["kind"], "charge")
        self.assertEqual(lines[-1]["balance"], D("4500.00"))  # 5,000 charged in total - 500 paid


class ComplianceTests(TestCase):
    def test_deposit_over_one_month_warns(self):
        _, org = make_landlord()
        tenancy = make_tenancy(org, tenants=1, rent=D("600.00"), deposit=D("900.00"))
        warnings = compliance_warnings(tenancy)
        self.assertTrue(any("more than one month's rent" in w for w in warnings))
        self.assertTrue(any("RTB" in w for w in warnings))
