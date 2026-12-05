from datetime import date
from decimal import Decimal

from django.test import TestCase

from banking.matching import MatchContext, payer_key, split_by_weights
from banking.models import BankTransaction, MatchSuggestion, PayerAlias, TransactionEvent
from banking.services import reject_suggestion, run_matching
from core.testing import make_landlord, make_tenancy
from ledger.models import Payment
from ledger.services import record_payment
from tenancies.models import Guarantor

from .helpers import BankingFixture, make_txn, rename

D = Decimal
Status = BankTransaction.Status


def match(txn):
    run_matching(txn.account.organisation, transactions=[txn])
    txn.refresh_from_db()
    return txn


class ReferenceStepTests(BankingFixture, TestCase):
    def test_exact_reference_records_the_payment(self):
        txn = match(make_txn(self.account, "650.00", "365 ONLINE AOIFE BYRNE RK7M3QX"))
        self.assertEqual(txn.status, Status.MATCHED)
        self.assertEqual(txn.match_rule, BankTransaction.Rule.REFERENCE)
        self.assertEqual(txn.match_confidence, 100)
        self.assertTrue(txn.payment_created)
        self.assertIsNone(txn.matched_by)
        payment = txn.payment
        self.assertEqual(payment.member, self.a)
        self.assertEqual(payment.amount, D("650.00"))
        self.assertEqual(payment.received_on, date(2026, 12, 2))
        self.assertEqual(payment.method, Payment.Method.BANK_TRANSFER)
        self.assertEqual(payment.payer_name, "AOIFE BYRNE")
        self.assertEqual(payment.reference, "365 ONLINE AOIFE BYRNE RK7M3QX")
        self.assertEqual(self.december(self.a).amount_paid, D("650.00"))
        self.assertTrue(txn.events.filter(action=TransactionEvent.Action.MATCHED).exists())

    def test_spaces_and_lower_case_are_tolerated(self):
        txn = match(make_txn(self.account, "650.00", "rent rk7 m3 qx thanks"))
        self.assertEqual(txn.status, Status.MATCHED)
        self.assertEqual(txn.payment.member, self.a)

    def test_one_wrong_character_is_tolerated_when_unique(self):
        for narrative in ("CIAN RA4C9TY", "CIAN RA4C9T", "CIAN RA4CT9T"):  # wrong, missing, swapped
            with self.subTest(narrative=narrative):
                txn = match(make_txn(self.account, "650.00", narrative))
                self.assertEqual(txn.status, Status.MATCHED)
                self.assertEqual(txn.payment.member, self.b)
                self.assertEqual(txn.match_confidence, 92)

    def test_a_typo_close_to_two_references_is_only_suggested(self):
        self.b = rename(self.b, "Cian", "O'Brien", "RK7M3QA")
        txn = match(make_txn(self.account, "650.00", "RENT RK7M3QZ"))
        self.assertEqual(txn.status, Status.SUGGESTED)
        self.assertIsNone(txn.payment)
        self.assertEqual({s.member for s in txn.suggestions.all()}, {self.a, self.b})

    def test_implausible_amount_is_only_suggested(self):
        txn = match(make_txn(self.account, "5000.00", "AOIFE BYRNE RK7M3QX"))
        self.assertEqual(txn.status, Status.SUGGESTED)
        suggestion = txn.suggestions.get()
        self.assertEqual(suggestion.member, self.a)
        self.assertIn("more than they owe", suggestion.reason)
        self.assertFalse(Payment.objects.filter(amount=D("5000.00")).exists())

    def test_whole_house_payment_quoting_one_reference_is_split(self):
        txn = match(make_txn(self.account, "1300.00", "AOIFE BYRNE HOUSE RENT RK7M3QX"))
        self.assertEqual(txn.status, Status.MATCHED)
        self.assertTrue(txn.split_house)
        self.assertEqual(txn.payment.member, self.a)
        self.assertEqual(self.december(self.a).amount_paid, D("650.00"))
        self.assertEqual(self.december(self.b).amount_paid, D("650.00"))
        self.assertEqual(txn.payment.unallocated_amount, D("0.00"))
        self.assertIn("whole rent", txn.match_reason)

    def test_deposit_and_first_month_before_term_is_the_tenants_own(self):
        tenancy = make_tenancy(
            self.org, tenants=2, rent=D("1300.00"), deposit=D("1300.00"), start=date(2027, 9, 1),
            end=date(2028, 5, 31), property_name="5 New Street",
        )
        payer = rename(tenancy.members.order_by("id").first(), "Niamh", "Doyle", "RNDY347")
        txn = match(make_txn(self.account, "1300.00", "NIAMH DOYLE RNDY347", on=date(2027, 8, 20)))
        self.assertEqual(txn.status, Status.MATCHED)
        self.assertFalse(txn.split_house)
        self.assertEqual({a.charge.member for a in txn.payment.allocations.all()}, {payer})

    def test_references_from_another_organisation_never_match(self):
        _, other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        other = make_tenancy(other_org, tenants=1, rent=D("650.00"), property_name="9 Elsewhere")
        rename(other.members.get(), "Zoe", "Other", "RW7KX3P")
        txn = match(make_txn(self.account, "650.00", "ZOE OTHER RW7KX3P"))
        self.assertEqual(txn.status, Status.UNMATCHED)
        self.assertFalse(Payment.objects.filter(organisation=other_org, amount=D("650.00"), member__isnull=False,
                                                received_on=date(2026, 12, 2)).exists())

    def test_existing_ledger_payment_is_linked_not_duplicated(self):
        existing = record_payment(self.org, amount=D("650.00"), received_on=date(2026, 12, 1), member=self.a)
        before = Payment.objects.count()
        txn = match(make_txn(self.account, "650.00", "AOIFE BYRNE RK7M3QX", on=date(2026, 12, 3)))
        self.assertEqual(txn.status, Status.MATCHED)
        self.assertEqual(txn.payment, existing)
        self.assertFalse(txn.payment_created)
        self.assertEqual(Payment.objects.count(), before)

    def test_non_euro_credits_are_left_alone(self):
        txn = match(make_txn(self.account, "650.00", "AOIFE BYRNE RK7M3QX", currency="GBP"))
        self.assertEqual(txn.status, Status.UNMATCHED)
        self.assertIn("euro", txn.match_reason)


class AliasStepTests(BankingFixture, TestCase):
    def test_confirmed_payer_auto_matches(self):
        PayerAlias.objects.create(organisation=self.org, member=self.a, pattern="P KELLY", confirmations=2)
        txn = match(make_txn(self.account, "650.00", "TFR P KELLY"))
        self.assertEqual(txn.status, Status.MATCHED)
        self.assertEqual(txn.match_rule, BankTransaction.Rule.ALIAS)
        self.assertEqual(txn.payment.member, self.a)

    def test_payer_seen_once_is_only_suggested(self):
        PayerAlias.objects.create(organisation=self.org, member=self.a, pattern="P KELLY", confirmations=1)
        txn = match(make_txn(self.account, "650.00", "TFR P KELLY"))
        self.assertEqual(txn.status, Status.SUGGESTED)
        suggestion = txn.suggestions.get()
        self.assertEqual((suggestion.member, suggestion.rule), (self.a, BankTransaction.Rule.ALIAS))

    def test_payer_for_two_tenants_is_never_auto_matched(self):
        PayerAlias.objects.create(organisation=self.org, member=self.a, pattern="P KELLY", confirmations=3)
        PayerAlias.objects.create(organisation=self.org, member=self.b, pattern="P KELLY", confirmations=3)
        txn = match(make_txn(self.account, "650.00", "TFR P KELLY"))
        self.assertEqual(txn.status, Status.SUGGESTED)
        self.assertEqual(txn.suggestions.count(), 2)

    def test_confirmed_payer_with_an_implausible_amount_is_only_suggested(self):
        PayerAlias.objects.create(organisation=self.org, member=self.a, pattern="P KELLY", confirmations=5)
        txn = match(make_txn(self.account, "9000.00", "TFR P KELLY"))
        self.assertEqual(txn.status, Status.SUGGESTED)

    def test_payer_key_ignores_noise_and_references(self):
        self.assertEqual(payer_key("SEPA CREDIT TRANSFER J O'BRIEN RK7M3QX RENT DEC"), "J OBRIEN")
        self.assertEqual(payer_key("365 ONLINE MURPHY RKMXTCA", references=["RKMXTCA"]), "MURPHY")
        self.assertEqual(payer_key("CASH LODGEMENT 1042"), "")


class NameStepTests(BankingFixture, TestCase):
    def test_surname_and_expected_rent_within_a_week_is_suggested(self):
        txn = match(make_txn(self.account, "650.00", "SEPA CT O BRIEN", on=date(2026, 12, 3)))
        self.assertEqual(txn.status, Status.SUGGESTED)
        suggestion = txn.suggestions.get()
        self.assertEqual(suggestion.member, self.b)
        self.assertEqual(suggestion.rule, BankTransaction.Rule.NAME)
        self.assertIn("rent due 1 Dec", suggestion.reason)
        self.assertIsNone(txn.payment)

    def test_name_typos_are_tolerated(self):
        self.a = rename(self.a, "Aoife", "Murphy", "RK7M3QX")
        txn = match(make_txn(self.account, "650.00", "A MURPHEY"))
        self.assertEqual(txn.suggestions.get().member, self.a)

    def test_outside_the_date_window_nothing_is_suggested(self):
        txn = match(make_txn(self.account, "650.00", "SEPA CT O BRIEN", on=date(2026, 12, 20)))
        self.assertEqual(txn.status, Status.UNMATCHED)
        self.assertFalse(txn.suggestions.exists())

    def test_guarantor_with_a_different_surname(self):
        Guarantor.objects.create(tenant=self.a.tenant, name="Mary Walsh", relationship="Mother")
        txn = match(make_txn(self.account, "650.00", "MARY WALSH"))
        suggestion = txn.suggestions.get()
        self.assertEqual(suggestion.member, self.a)
        self.assertIn("guarantor", suggestion.reason)

    def test_guarantor_titles_and_middle_names_are_handled(self):
        Guarantor.objects.create(tenant=self.a.tenant, name="Mrs Mary Ann Walsh", relationship="Mother")
        txn = match(make_txn(self.account, "650.00", "M WALSH"))
        self.assertIn("initial and surname match Aoife's guarantor", txn.suggestions.get().reason)
        other = match(make_txn(self.account, "650.00", "ANN TRAVERS"))
        self.assertFalse(other.suggestions.filter(member=self.a, rule="name").exists())

    def test_whole_house_rent_from_a_named_tenant_is_suggested_as_a_split(self):
        txn = match(make_txn(self.account, "1300.00", "AOIFE BYRNE"))
        suggestion = txn.suggestions.get(member=self.a)
        self.assertTrue(suggestion.split_house)
        self.assertIn("whole rent for 14 College Road", suggestion.reason)

    def test_full_name_with_an_unexpected_amount_is_a_weak_suggestion(self):
        txn = match(make_txn(self.account, "100.00", "AOIFE BYRNE"))
        suggestion = txn.suggestions.get()
        self.assertEqual((suggestion.member, suggestion.score), (self.a, 45))

    def test_same_surname_is_disambiguated_by_the_amount(self):
        tadhg = self.add_single_room("Tadhg", "Byrne", "RX3TW9N", rent="560.00")
        txn = match(make_txn(self.account, "560.00", "SEPA CREDIT TRANSFER BYRNE"))
        self.assertEqual([s.member for s in txn.suggestions.all()], [tadhg])


class AmountStepTests(BankingFixture, TestCase):
    def test_single_tenant_expecting_the_amount_is_a_weak_suggestion(self):
        eoin = self.add_single_room()
        txn = match(make_txn(self.account, "590.00", "LODGEMENT 1042"))
        suggestion = txn.suggestions.get()
        self.assertEqual((suggestion.member, suggestion.rule, suggestion.score), (eoin, "amount", 30))
        self.assertEqual(suggestion.strength, "Unlikely")

    def test_several_tenants_expecting_the_amount_stays_unmatched(self):
        txn = match(make_txn(self.account, "650.00", "LODGEMENT 1042"))
        self.assertEqual(txn.status, Status.UNMATCHED)
        self.assertFalse(txn.suggestions.exists())

    def test_whole_house_amount_with_no_name_suggests_the_house(self):
        txn = match(make_txn(self.account, "1300.00", "LODGEMENT 1042"))
        suggestion = txn.suggestions.get()
        self.assertTrue(suggestion.split_house)
        self.assertEqual(suggestion.member, self.a)  # the lead tenant

    def test_nothing_in_common_stays_unmatched(self):
        txn = match(make_txn(self.account, "123.45", "TRANSFER 99812"))
        self.assertEqual(txn.status, Status.UNMATCHED)


class RejectionMemoryTests(BankingFixture, TestCase):
    def test_rejected_tenant_is_not_suggested_again(self):
        txn = match(make_txn(self.account, "650.00", "SEPA CT O BRIEN"))
        reject_suggestion(txn.suggestions.get(), self.user)
        txn = match(txn)
        open_members = [s.member for s in txn.suggestions.filter(rejected_at__isnull=True)]
        self.assertNotIn(self.b, open_members)
        # By elimination Aoife is now the only tenant expecting EUR 650: a weak suggestion.
        self.assertEqual(open_members, [self.a])
        self.assertTrue(MatchSuggestion.objects.filter(transaction=txn, member=self.b, rejected_at__isnull=False).exists())


class RerunTests(BankingFixture, TestCase):
    def test_rerunning_keeps_suggestion_ids_stable(self):
        txn = match(make_txn(self.account, "650.00", "SEPA CT O BRIEN"))
        first = txn.suggestions.get().pk
        run_matching(self.org)
        self.assertEqual(txn.suggestions.get().pk, first)

    def test_rerun_leaves_matched_and_ignored_credits_alone(self):
        matched = match(make_txn(self.account, "650.00", "AOIFE RK7M3QX"))
        ignored = make_txn(self.account, "650.00", "CIAN RA4C9TT", status=Status.IGNORED)
        summary = run_matching(self.org)
        self.assertEqual(summary.total, 0)
        ignored.refresh_from_db()
        self.assertEqual(ignored.status, Status.IGNORED)
        self.assertEqual(Payment.objects.filter(bank_transaction=matched).count(), 1)


class HelperTests(TestCase):
    def test_split_by_weights_sums_exactly(self):
        self.assertEqual(split_by_weights(D("1000.00"), [D("1"), D("1"), D("1")]), [D("333.34"), D("333.33"), D("333.33")])
        self.assertEqual(split_by_weights(D("1300.00"), [D("650"), D("650")]), [D("650.00"), D("650.00")])
        self.assertEqual(sum(split_by_weights(D("100.00"), [D("620"), D("590"), D("560")])), D("100.00"))

    def test_context_is_scoped_to_the_organisation(self):
        _, org = make_landlord(email="x@example.com", org_name="X")
        _, other = make_landlord(email="y@example.com", org_name="Y")
        make_tenancy(org, tenants=2)
        make_tenancy(other, tenants=3, property_name="2 Other Street")
        context = MatchContext(org)
        self.assertEqual(len(context.members), 2)
        self.assertTrue(all(m.tenancy.organisation_id == org.pk for m in context.members))
