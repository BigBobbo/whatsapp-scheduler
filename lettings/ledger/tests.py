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


# --- Module L: services behind the rent pages -----------------------------------------------------

from core.testing import make_property, make_tenant  # noqa: E402
from ledger.models import Allocation, Payment  # noqa: E402
from tenancies.services import activate_tenancy, create_tenancy  # noqa: E402


def make_house(org, names, *, rent, start=date(2026, 9, 1), end=date(2027, 5, 31), kind=Tenancy.Kind.JOINT,
               property_name="5 Lough Road", frequency=Tenancy.Frequency.MONTHLY, deposit=None, shares=None,
               activate=True, **extra):
    prop, rooms = make_property(org, name=property_name, rooms=len(names))
    tenants = [make_tenant(org, first=first, last=last) for first, last in names]
    members = []
    for index, (tenant, room) in enumerate(zip(tenants, rooms, strict=True)):
        spec = {"tenant": tenant, "room": room}
        if shares:
            spec["rent_share"] = shares[index]
        members.append(spec)
    tenancy = create_tenancy(
        property=prop, kind=kind, start_date=start, end_date=end, rent_amount=None if shares else rent,
        deposit_amount=deposit, rent_frequency=frequency, members=members, **extra,
    )
    if activate:
        activate_tenancy(tenancy)
    return tenancy


def rent_charge(member, month):
    return Charge.objects.get(member=member, kind=Charge.Kind.RENT, period_start=month)


class SplitTests(TestCase):
    def test_split_by_weights_is_exact_and_proportional(self):
        self.assertEqual(services.split_by_weights(D("100.00"), [D("1"), D("1"), D("1")]),
                         [D("33.34"), D("33.33"), D("33.33")])
        parts = services.split_by_weights(D("1000.00"), [D("650"), D("600"), D("650")])
        self.assertEqual(sum(parts), D("1000.00"))
        self.assertEqual(parts[1], D("315.79"))

    def test_zero_weights_split_equally(self):
        self.assertEqual(services.split_by_weights(D("10.00"), [D("0"), D("0")]), [D("5.00"), D("5.00")])


class WaiveTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_house(self.org, [("Aoife", "Byrne")], rent=D("600.00"))
        self.member = self.tenancy.members.get()

    def test_waive_records_who_and_why_and_releases_money(self):
        fee = services.add_charge(self.member, kind=Charge.Kind.FEE, description="Lost key", amount=D("40.00"),
                                  due_date=date(2026, 8, 1))
        payment = services.record_payment(self.org, amount=D("40.00"), received_on=date(2026, 8, 2), member=self.member)
        self.assertEqual(fee.amount_paid, D("40.00"))
        services.waive_charge(fee, reason="Key was found", user=self.user)
        fee.refresh_from_db()
        self.assertTrue(fee.is_waived)
        self.assertEqual(fee.waived_reason, "Key was found")
        self.assertEqual(fee.waived_by, self.user)
        self.assertIsNotNone(fee.waived_at)
        # The €40 moved to the next open charge (September rent) rather than vanishing.
        self.assertFalse(Allocation.objects.filter(charge=fee).exists())
        self.assertEqual(rent_charge(self.member, date(2026, 9, 1)).amount_paid, D("40.00"))
        self.assertEqual(payment.unallocated_amount, D("0.00"))

    def test_waive_needs_a_reason(self):
        charge = rent_charge(self.member, date(2026, 9, 1))
        with self.assertRaises(ValueError):
            services.waive_charge(charge, reason="  ")
        charge.refresh_from_db()
        self.assertFalse(charge.is_waived)

    def test_reinstate_makes_it_owed_again(self):
        charge = rent_charge(self.member, date(2026, 9, 1))
        services.waive_charge(charge, reason="Boiler broken all month", user=self.user)
        self.assertEqual(services.member_balance(self.member, date(2026, 9, 5)).outstanding, D("0.00"))
        services.reinstate_charge(charge)
        charge.refresh_from_db()
        self.assertFalse(charge.is_waived)
        self.assertEqual(charge.waived_reason, "")
        self.assertEqual(services.member_balance(self.member, date(2026, 9, 5)).outstanding, D("600.00"))


class WholeHouseTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_house(self.org, [("Aoife", "Byrne"), ("Cian", "Walsh"), ("Niamh", "Doyle")],
                                  rent=D("1950.00"))
        self.a, self.b, self.c = list(self.tenancy.members.order_by("room__sort_order"))
        self.sept = date(2026, 9, 1)

    def pay_house(self, amount, month=None, member=None):
        return services.record_house_payment(
            self.org, member=member or self.a, month=month or self.sept, amount=amount,
            received_on=date(2026, 9, 3), reference="HOUSE",
        )

    def test_full_house_payment_pays_everyone(self):
        payment = self.pay_house(D("1950.00"))
        for member in (self.a, self.b, self.c):
            self.assertEqual(rent_charge(member, self.sept).amount_paid, D("650.00"))
        self.assertEqual(payment.member, self.a)
        self.assertEqual(payment.unallocated_amount, D("0.00"))

    def test_extra_goes_to_payers_own_charges(self):
        payment = self.pay_house(D("2000.00"))
        self.assertEqual(rent_charge(self.a, date(2026, 10, 1)).amount_paid, D("50.00"))
        self.assertEqual(rent_charge(self.b, date(2026, 10, 1)).amount_paid, D("0.00"))
        self.assertEqual(payment.unallocated_amount, D("0.00"))

    def test_short_payment_is_shared_in_proportion(self):
        services.record_payment(self.org, amount=D("650.00"), received_on=date(2026, 9, 1), member=self.c)
        self.pay_house(D("1000.00"))
        self.assertEqual(rent_charge(self.a, self.sept).amount_paid, D("500.00"))
        self.assertEqual(rent_charge(self.b, self.sept).amount_paid, D("500.00"))
        self.assertEqual(rent_charge(self.c, self.sept).amount_paid, D("650.00"))  # already paid herself

    def test_statements_show_paid_by_and_paid_for(self):
        self.pay_house(D("1950.00"))
        as_of = date(2026, 9, 10)
        payer_lines = [line for line in services.statement(self.a) if line["date"] <= as_of]
        self.assertEqual([line["kind"] for line in payer_lines], ["charge", "payment", "paid_for", "paid_for"])
        self.assertEqual(payer_lines[-1]["balance"], D("0.00"))
        mate_lines = [line for line in services.statement(self.b) if line["date"] <= as_of]
        self.assertEqual([line["kind"] for line in mate_lines], ["charge", "paid_by"])
        self.assertIn("Paid by Aoife Byrne", mate_lines[1]["description"])
        self.assertEqual(mate_lines[-1]["balance"], D("0.00"))
        self.assertEqual(services.member_balance(self.b, as_of).outstanding, D("0.00"))

    def test_no_rent_that_month_is_an_error(self):
        with self.assertRaises(ValueError):
            self.pay_house(D("100.00"), month=date(2027, 8, 1))
        self.assertFalse(Payment.objects.exists())

    def test_individual_lease_cannot_pay_for_house(self):
        tenancy = make_house(self.org, [("Eoin", "Ryan")], rent=D("600.00"), kind=Tenancy.Kind.INDIVIDUAL,
                             property_name="22 Castle View")
        with self.assertRaises(ValueError):
            self.pay_house(D("600.00"), member=tenancy.members.get())

    def test_other_organisations_member_is_rejected(self):
        _, other_org = make_landlord(email="other@example.com", org_name="Other")
        with self.assertRaises(ValueError):
            services.record_house_payment(other_org, member=self.a, month=self.sept, amount=D("10.00"),
                                          received_on=date(2026, 9, 3))


class ManualAllocationTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_house(self.org, [("Aoife", "Byrne"), ("Cian", "Walsh")], rent=D("1000.00"))
        self.a, self.b = list(self.tenancy.members.order_by("room__sort_order"))
        self.payment = services.record_payment(self.org, amount=D("300.00"), received_on=date(2026, 9, 2),
                                               member=self.a, allocate=False)

    def test_allocate_to_chosen_charges(self):
        oct_a = rent_charge(self.a, date(2026, 10, 1))
        sept_b = rent_charge(self.b, date(2026, 9, 1))
        services.allocate_manually(self.payment, {oct_a.pk: D("100.00"), sept_b.pk: D("200.00")})
        self.assertEqual(oct_a.amount_paid, D("100.00"))
        self.assertEqual(sept_b.amount_paid, D("200.00"))

    def test_rejects_too_much_or_foreign_charges(self):
        sept_a = rent_charge(self.a, date(2026, 9, 1))
        with self.assertRaises(ValueError):
            services.allocate_manually(self.payment, {sept_a.pk: D("400.00")})  # more than unallocated
        other = make_house(self.org, [("Eoin", "Ryan")], rent=D("600.00"), property_name="9 Other St")
        foreign = rent_charge(other.members.get(), date(2026, 9, 1))
        with self.assertRaises(ValueError):
            services.allocate_manually(self.payment, {foreign.pk: D("10.00")})
        with self.assertRaises(ValueError):
            services.allocate_manually(self.payment, {})
        self.assertFalse(Allocation.objects.filter(payment=self.payment).exists())

    def test_unallocate_turns_payment_into_credit(self):
        services.allocate_payment(self.payment)
        services.unallocate_payment(self.payment)
        balance = services.member_balance(self.a, date(2026, 9, 2))
        self.assertEqual(balance.credit, D("300.00"))
        self.assertEqual(balance.outstanding, D("500.00"))

    def test_delete_payment_reopens_charges_and_uses_other_credit(self):
        services.allocate_payment(self.payment)
        services.record_payment(self.org, amount=D("100.00"), received_on=date(2026, 9, 5), member=self.a,
                                allocate=False)
        self.assertEqual(services.payment_links(self.payment), [])
        services.delete_payment(self.payment)
        self.assertEqual(rent_charge(self.a, date(2026, 9, 1)).amount_paid, D("100.00"))


class RentPaidInYearTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_house(self.org, [("Aoife", "Byrne"), ("Cian", "Walsh")], rent=D("1000.00"),
                                  start=date(2025, 9, 1), end=date(2026, 8, 31), deposit=D("1000.00"),
                                  rtb_registration_number="RT2025-0001")
        self.a, self.b = list(self.tenancy.members.order_by("room__sort_order"))

    def test_counts_only_rent_received_in_that_calendar_year(self):
        # 2025: deposit 500 + Sept..Dec rent (4 x 500) paid as received.
        services.record_payment(self.org, amount=D("2500.00"), received_on=date(2025, 9, 1), member=self.a)
        # 2026: an electricity bill and January to March rent, paid in two goes.
        services.add_charge(self.a, kind=Charge.Kind.UTILITY, description="Electricity", amount=D("80.00"),
                            due_date=date(2026, 1, 2))
        services.record_payment(self.org, amount=D("1080.00"), received_on=date(2026, 1, 3), member=self.a)
        services.record_payment(self.org, amount=D("500.00"), received_on=date(2026, 3, 2), member=self.a)
        result = services.rent_paid_in_year(self.a, 2026)
        self.assertEqual(result.total, D("1500.00"))
        self.assertEqual(result.months[0], (date(2026, 1, 1), D("1000.00")))
        self.assertEqual(result.months[2], (date(2026, 3, 1), D("500.00")))
        self.assertEqual(result.months[1][1], D("0.00"))
        self.assertEqual(result.first_period, date(2026, 1, 1))
        self.assertEqual(result.last_period, date(2026, 3, 31))
        earlier = services.rent_paid_in_year(self.a, 2025)
        self.assertEqual(earlier.total, D("2000.00"))  # the deposit is not rent
        self.assertEqual(services.rent_paid_years(self.a), [2026, 2025])

    def test_includes_rent_paid_by_a_housemate(self):
        services.record_house_payment(self.org, member=self.a, month=date(2026, 2, 1), amount=D("1000.00"),
                                      received_on=date(2026, 2, 1))
        self.assertEqual(services.rent_paid_in_year(self.b, 2026).total, D("500.00"))
        self.assertEqual(services.rent_paid_in_year(self.a, 2026).total, D("500.00"))


class InstalmentTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_house(self.org, [("Aoife", "Byrne"), ("Cian", "Walsh")], rent=None,
                                  shares=[D("4000.00"), D("3500.00")], frequency=Tenancy.Frequency.CUSTOM)
        self.a, self.b = list(self.tenancy.members.order_by("room__sort_order"))

    def test_custom_tenancy_starts_without_rent(self):
        self.assertEqual(services.scheduled_rent(self.tenancy), D("0.00"))

    def test_percentages_of_each_tenants_total(self):
        rows = [(date(2026, 9, 1), D("33.33")), (date(2027, 1, 10), D("33.33")), (date(2027, 4, 1), D("33.34"))]
        charges = services.create_instalments(self.tenancy, rows, mode=services.INSTALMENT_PERCENT)
        self.assertEqual(len(charges), 6)
        a_amounts = list(Charge.objects.filter(member=self.a).order_by("due_date").values_list("amount", flat=True))
        self.assertEqual(a_amounts, [D("1333.20"), D("1333.20"), D("1333.60")])
        self.assertEqual(sum(a_amounts), D("4000.00"))
        self.assertTrue(all(c.kind == Charge.Kind.RENT for c in charges))
        self.assertEqual(charges[0].description, "Rent instalment 1 of 3")
        self.assertEqual(services.scheduled_rent(self.tenancy), D("7500.00"))

    def test_euro_amounts_shared_by_rent_share(self):
        rows = [(date(2026, 9, 1), D("3750.00")), (date(2027, 1, 10), D("3750.00"))]
        services.create_instalments(self.tenancy, rows, mode=services.INSTALMENT_AMOUNT)
        first = Charge.objects.filter(due_date=date(2026, 9, 1)).order_by("member__room__sort_order")
        self.assertEqual([c.amount for c in first], [D("2000.00"), D("1750.00")])

    def test_invalid_plans_are_refused(self):
        with self.assertRaisesMessage(ValueError, "add up to 100%"):
            services.plan_instalments(self.tenancy, [(date(2026, 9, 1), D("60"))], mode=services.INSTALMENT_PERCENT)
        with self.assertRaisesMessage(ValueError, "different due date"):
            services.plan_instalments(self.tenancy, [(date(2026, 9, 1), D("50")), (date(2026, 9, 1), D("50"))],
                                      mode=services.INSTALMENT_PERCENT)
        with self.assertRaisesMessage(ValueError, "by the end of the tenancy"):
            services.plan_instalments(self.tenancy, [(date(2027, 7, 1), D("100"))], mode=services.INSTALMENT_PERCENT)
        services.create_instalments(self.tenancy, [(date(2026, 9, 1), D("7000.00"))], mode=services.INSTALMENT_AMOUNT)
        with self.assertRaisesMessage(ValueError, "isn't scheduled yet"):
            services.plan_instalments(self.tenancy, [(date(2027, 1, 1), D("600.00"))], mode=services.INSTALMENT_AMOUNT)
        with self.assertRaisesMessage(ValueError, "already has rent instalments"):
            services.plan_instalments(self.tenancy, [(date(2027, 1, 1), D("100"))], mode=services.INSTALMENT_PERCENT)
        monthly = make_house(self.org, [("Eoin", "Ryan")], rent=D("600.00"), property_name="9 Other St")
        with self.assertRaisesMessage(ValueError, "automatically"):
            services.plan_instalments(monthly, [(date(2026, 9, 1), D("100"))], mode=services.INSTALMENT_PERCENT)

    def test_existing_credit_is_used_for_new_instalments(self):
        services.record_payment(self.org, amount=D("1000.00"), received_on=date(2026, 8, 20), member=self.a)
        services.create_instalments(self.tenancy, [(date(2026, 9, 1), D("100"))], mode=services.INSTALMENT_PERCENT)
        self.assertEqual(Charge.objects.get(member=self.a).amount_paid, D("1000.00"))


class RentRollTests(TestCase):
    def test_rows_match_collection_summary(self):
        _, org = make_landlord()
        tenancy = make_house(org, [("Aoife", "Byrne"), ("Cian", "Walsh")], rent=D("1000.00"))
        a, b = list(tenancy.members.order_by("room__sort_order"))
        weekly = make_house(org, [("Eoin", "Ryan")], rent=D("150.00"), frequency=Tenancy.Frequency.WEEKLY,
                            start=date(2026, 9, 7), end=date(2026, 12, 18), property_name="2 Abbey Lane")
        services.record_payment(org, amount=D("800.00"), received_on=date(2026, 10, 2), member=a)  # Sept + 300
        services.waive_charge(rent_charge(b, date(2026, 10, 1)), reason="Agreed", user=None)
        groups = services.monthly_rent_roll(org, date(2026, 10, 1), on=date(2026, 10, 15))
        summary = services.collection_summary(org, date(2026, 10, 1))
        self.assertEqual(sum(g.expected for g in groups), summary.expected)
        self.assertEqual(sum(g.collected for g in groups), summary.collected)
        rows = {r.member.tenant.first_name: r for g in groups for r in g.rows}
        self.assertEqual(rows["Aoife"].status, "overdue")
        self.assertEqual(rows["Aoife"].paid, D("300.00"))
        self.assertEqual(rows["Cian"].status, "waived")
        self.assertEqual(len(rows["Eoin"].charges), 4)  # weekly rent: 5, 12, 19, 26 October
        self.assertEqual(rows["Eoin"].amount, D("600.00"))
        self.assertEqual([g.property.name for g in groups], ["2 Abbey Lane", "5 Lough Road"])
        self.assertEqual(rows["Eoin"].member.tenancy, weekly)

    def test_last_payment_dates_include_housemates_payments(self):
        _, org = make_landlord()
        tenancy = make_house(org, [("Aoife", "Byrne"), ("Cian", "Walsh")], rent=D("1000.00"))
        a, b = list(tenancy.members.order_by("room__sort_order"))
        services.record_payment(org, amount=D("100.00"), received_on=date(2026, 9, 1), member=b)
        services.record_house_payment(org, member=a, month=date(2026, 10, 1), amount=D("1000.00"),
                                      received_on=date(2026, 10, 3))
        latest = services.last_payment_dates([a.pk, b.pk])
        self.assertEqual(latest[a.pk], date(2026, 10, 3))
        self.assertEqual(latest[b.pk], date(2026, 10, 3))
