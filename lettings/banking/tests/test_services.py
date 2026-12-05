from datetime import date
from decimal import Decimal
from pathlib import Path

from django.test import TestCase

from banking import services
from banking.models import BankTransaction, ImportBatch, MatchSuggestion, PayerAlias, TransactionEvent
from banking.parsers import ColumnMap
from ledger.models import Allocation, Charge, Payment
from ledger.services import member_balance

from .helpers import DEC_2, BankingFixture, make_txn, rename

D = Decimal
Status = BankTransaction.Status
SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def sample(name) -> bytes:
    return (SAMPLES / name).read_bytes()


class ImportTests(BankingFixture, TestCase):
    def setUp(self):
        super().setUp()
        self.b = rename(self.b, "Cian", "O'Brien", "RA4C9TT")
        self.c = self.add_single_room("Darragh", "Walsh", "RT94KXA", rent="650.00")

    def test_import_sample_counts_and_matches(self):
        batch = services.import_statement(
            self.account, sample("boi_365_recent_transactions.csv"), filename="recent.csv", user=self.user
        )
        self.assertEqual(batch.detected_format, "boi_365")
        self.assertEqual(
            (batch.rows_total, batch.rows_new, batch.rows_duplicate, batch.rows_skipped_debits, batch.rows_invalid),
            (7, 4, 0, 3, 0),
        )
        self.assertEqual((batch.first_date, batch.last_date), (date(2026, 11, 28), date(2026, 12, 3)))
        statuses = dict(batch.transactions.values_list("narrative", "status"))
        self.assertEqual(statuses["365 ONLINE AOIFE BYRNE RK7M3QX"], Status.MATCHED)
        self.assertEqual(statuses["SEPA CREDIT TRANSFER C O'BRIEN RA4 C9TT"], Status.MATCHED)
        self.assertEqual(statuses["LODGEMENT CASH 1042"], Status.UNMATCHED)

    def test_overlapping_upload_skips_duplicates(self):
        services.import_statement(self.account, sample("boi_365_recent_transactions.csv"))
        batch = services.import_statement(self.account, sample("boi_365_overlap.csv"))
        self.assertEqual((batch.rows_new, batch.rows_duplicate, batch.rows_skipped_debits), (1, 2, 1))
        self.assertEqual(BankTransaction.objects.filter(account=self.account).count(), 5)
        darragh = BankTransaction.objects.get(narrative__contains="DARRAGH")
        self.assertEqual(darragh.status, Status.MATCHED)
        self.assertEqual(darragh.payment.member, self.c)

    def test_debits_are_never_stored(self):
        services.import_statement(self.account, sample("boi_365_recent_transactions.csv"))
        self.assertFalse(BankTransaction.objects.filter(narrative__contains="LEESIDE").exists())
        self.assertFalse(BankTransaction.objects.filter(amount__lte=0).exists())

    def test_reupload_without_balances_is_still_a_duplicate(self):
        with_balance = "Date,Details,Debit,Credit,Balance\n02/12/2026,TFR P KELLY,,650.00,\"10,927.85\"\n"
        without = "Date,Details,Debit,Credit,Balance\n02/12/2026,TFR P KELLY,,650.00,\n"
        services.import_statement(self.account, with_balance)
        batch = services.import_statement(self.account, without)
        self.assertEqual((batch.rows_new, batch.rows_duplicate), (0, 1))

    def test_identical_credits_on_the_same_day_are_both_kept(self):
        text = "Date,Details,Debit,Credit,Balance\n02/12/2026,TFR P KELLY,,650.00,\n02/12/2026,TFR P KELLY,,650.00,\n"
        first = services.import_statement(self.account, text)
        again = services.import_statement(self.account, text)
        self.assertEqual(first.rows_new, 2)
        self.assertEqual((again.rows_new, again.rows_duplicate), (0, 2))

    def test_column_map_is_remembered_for_the_account(self):
        column_map = ColumnMap(date=0, description=[1], amount=2, balance=3, header_index=1)
        services.import_statement(
            self.account, sample("generic_semicolon.csv"), column_map=column_map, remember_map=True
        )
        self.account.refresh_from_db()
        self.assertEqual(self.account.column_map["headers"], ["txn day", "info", "sum", "running total"])
        again = services.import_statement(self.account, sample("generic_semicolon.csv"))
        self.assertEqual(again.detected_format, "saved_map")
        self.assertEqual((again.rows_new, again.rows_duplicate), (0, 2))

    def test_store_transactions_drops_debits_from_any_source(self):
        from banking.parsers import ParsedTransaction

        new, duplicates, dropped = services.store_transactions(
            self.account,
            [ParsedTransaction(DEC_2, D("-20.00"), "SHOP"), ParsedTransaction(DEC_2, D("650.00"), "X", external_id="a")],
        )
        self.assertEqual((len(new), duplicates, dropped), (1, 0, 1))


class DecisionTests(BankingFixture, TestCase):
    def suggested(self, narrative="SEPA CT O BRIEN", amount="650.00", on=DEC_2):
        txn = make_txn(self.account, amount, narrative, on=on)
        services.run_matching(self.org, transactions=[txn])
        txn.refresh_from_db()
        self.assertEqual(txn.status, Status.SUGGESTED)
        return txn

    def test_accepting_records_the_payment_and_learns_the_payer(self):
        txn = self.suggested()
        services.accept_suggestion(txn.suggestions.get(member=self.b), self.user)
        txn.refresh_from_db()
        self.assertEqual(txn.status, Status.MATCHED)
        self.assertEqual(txn.matched_by, self.user)
        self.assertEqual(txn.payment.member, self.b)
        self.assertEqual(txn.payment.created_by, self.user)
        self.assertEqual(self.december(self.b).amount_paid, D("650.00"))
        alias = PayerAlias.objects.get(member=self.b)
        self.assertEqual((alias.pattern, alias.confirmations), ("O BRIEN", 1))
        self.assertTrue(txn.events.filter(action=TransactionEvent.Action.ACCEPTED, user=self.user).exists())

    def test_two_confirmations_make_the_payer_automatic(self):
        first = self.suggested()
        services.accept_suggestion(first.suggestions.get(member=self.b), self.user)
        second = self.suggested(on=date(2027, 1, 2))
        services.accept_suggestion(second.suggestions.get(member=self.b), self.user)
        self.assertEqual(PayerAlias.objects.get(member=self.b).confirmations, 2)
        third = make_txn(self.account, "650.00", "SEPA CT O BRIEN", on=date(2027, 2, 2))
        services.run_matching(self.org, transactions=[third])
        third.refresh_from_db()
        self.assertEqual(third.status, Status.MATCHED)
        self.assertEqual(third.match_rule, BankTransaction.Rule.ALIAS)
        self.assertEqual(third.payment.member, self.b)

    def test_assigning_an_unmatched_credit(self):
        txn = make_txn(self.account, "650.00", "TFR GRANDAD")
        services.assign_transaction(txn, self.a, self.user)
        txn.refresh_from_db()
        self.assertEqual((txn.status, txn.match_rule, txn.payment.member), (Status.MATCHED, "manual", self.a))
        self.assertEqual(PayerAlias.objects.get(member=self.a).pattern, "GRANDAD")

    def test_assigning_with_a_house_split(self):
        txn = make_txn(self.account, "1300.00", "LODGEMENT 1042")
        services.assign_transaction(txn, self.b, self.user, split_house=True)
        txn.refresh_from_db()
        self.assertTrue(txn.split_house)
        self.assertEqual(self.december(self.a).amount_paid, D("650.00"))
        self.assertEqual(self.december(self.b).amount_paid, D("650.00"))

    def test_house_split_pays_oldest_open_rent_first(self):
        Allocation.objects.filter(charge__member=self.a, charge__period_start=date(2026, 11, 1)).delete()
        txn = make_txn(self.account, "1300.00", "LODGEMENT 1042")
        services.assign_transaction(txn, self.b, self.user, split_house=True)
        november = Charge.objects.get(member=self.a, period_start=date(2026, 11, 1))
        self.assertEqual(november.amount_paid, D("650.00"))
        self.assertEqual(self.december(self.a).amount_paid, D("0.00"))

    def test_individual_tenancies_cannot_be_split(self):
        eoin = self.add_single_room()
        txn = make_txn(self.account, "590.00", "LODGEMENT")
        with self.assertRaises(services.MatchError):
            services.assign_transaction(txn, eoin, self.user, split_house=True)
        txn.refresh_from_db()
        self.assertEqual(txn.status, Status.UNMATCHED)

    def test_cannot_match_twice_or_ignore_a_match(self):
        txn = make_txn(self.account, "650.00", "AOIFE RK7M3QX")
        services.run_matching(self.org, transactions=[txn])
        with self.assertRaises(services.MatchError):
            services.assign_transaction(txn, self.b, self.user)
        with self.assertRaises(services.MatchError):
            services.ignore_transaction(txn, self.user)

    def test_ignore_and_restore(self):
        txn = self.suggested()
        services.ignore_transaction(txn, self.user, note="Transfer from my savings")
        txn.refresh_from_db()
        self.assertEqual((txn.status, txn.match_reason), (Status.IGNORED, "Transfer from my savings"))
        self.assertFalse(txn.suggestions.exists())
        services.restore_transaction(txn, self.user)
        txn.refresh_from_db()
        self.assertEqual(txn.status, Status.SUGGESTED)  # matching ran again
        actions = list(txn.events.values_list("action", flat=True))
        self.assertEqual(actions[-3:], ["ignored", "restored", "suggested"])


class UnmatchTests(BankingFixture, TestCase):
    def test_unmatch_reverses_the_ledger(self):
        before = member_balance(self.a, date(2026, 12, 5)).outstanding
        txn = make_txn(self.account, "650.00", "AOIFE BYRNE RK7M3QX")
        services.run_matching(self.org, transactions=[txn])
        txn.refresh_from_db()
        payment_id = txn.payment_id
        self.assertEqual(member_balance(self.a, date(2026, 12, 5)).outstanding, D("0.00"))

        services.unmatch_transaction(txn, self.user)
        txn.refresh_from_db()
        self.assertEqual(txn.status, Status.UNMATCHED)
        self.assertIsNone(txn.payment)
        self.assertFalse(Payment.objects.filter(pk=payment_id).exists())
        self.assertFalse(Allocation.objects.filter(payment_id=payment_id).exists())
        self.assertEqual(member_balance(self.a, date(2026, 12, 5)).outstanding, before)
        self.assertTrue(txn.events.filter(action=TransactionEvent.Action.UNMATCHED).exists())

        # The same tenant isn't matched to it automatically again.
        services.run_matching(self.org, transactions=[txn])
        txn.refresh_from_db()
        self.assertNotEqual(txn.status, Status.MATCHED)
        self.assertTrue(MatchSuggestion.objects.filter(transaction=txn, member=self.a, rejected_at__isnull=False).exists())

    def test_unmatch_of_a_house_split_reopens_every_charge(self):
        txn = make_txn(self.account, "1300.00", "AOIFE BYRNE RK7M3QX")
        services.run_matching(self.org, transactions=[txn])
        txn.refresh_from_db()
        self.assertTrue(txn.split_house)
        services.unmatch_transaction(txn, self.user)
        self.assertEqual(self.december(self.a).amount_paid, D("0.00"))
        self.assertEqual(self.december(self.b).amount_paid, D("0.00"))

    def test_unmatch_keeps_a_payment_that_was_already_in_the_ledger(self):
        from ledger.services import record_payment

        existing = record_payment(self.org, amount=D("650.00"), received_on=DEC_2, member=self.a)
        txn = make_txn(self.account, "650.00", "AOIFE BYRNE RK7M3QX")
        services.run_matching(self.org, transactions=[txn])
        txn.refresh_from_db()
        self.assertEqual(txn.payment, existing)
        services.unmatch_transaction(txn, self.user)
        self.assertTrue(Payment.objects.filter(pk=existing.pk).exists())
        self.assertEqual(self.december(self.a).amount_paid, D("650.00"))

    def test_unmatch_forgets_what_was_learned(self):
        txn = make_txn(self.account, "650.00", "TFR GRANDAD")
        services.assign_transaction(txn, self.a, self.user)
        self.assertEqual(PayerAlias.objects.get(member=self.a).confirmations, 1)
        services.unmatch_transaction(txn, self.user)
        self.assertFalse(PayerAlias.objects.filter(member=self.a).exists())

    def test_deleting_the_payment_in_the_ledger_reopens_the_credit(self):
        txn = make_txn(self.account, "650.00", "AOIFE BYRNE RK7M3QX")
        services.run_matching(self.org, transactions=[txn])
        txn.refresh_from_db()
        txn.payment.delete()
        txn.refresh_from_db()
        self.assertEqual(txn.status, Status.UNMATCHED)
        self.assertIsNone(txn.payment_id)
        self.assertTrue(txn.events.filter(action=TransactionEvent.Action.PAYMENT_DELETED).exists())


class SummaryTests(BankingFixture, TestCase):
    def test_month_summary_and_review_count(self):
        matched = make_txn(self.account, "650.00", "AOIFE BYRNE RK7M3QX")
        make_txn(self.account, "123.45", "MYSTERY")
        make_txn(self.account, "650.00", "SEPA CT O BRIEN")
        make_txn(self.account, "99.00", "LAST MONTH", on=date(2026, 11, 20))
        services.run_matching(self.org)
        matched.refresh_from_db()
        summary = services.month_summary(self.org, date(2026, 12, 15))
        self.assertEqual(summary["matched"], 1)
        self.assertEqual(summary["matched_total"], D("650.00"))
        self.assertEqual(summary["suggested"], 1)
        self.assertEqual(summary["unmatched"], 1)
        self.assertEqual(summary["received_total"], D("1423.45"))
        self.assertEqual(services.review_count(self.org), 3)  # includes November's unmatched credit

    def test_transaction_for_payment(self):
        txn = make_txn(self.account, "650.00", "AOIFE BYRNE RK7M3QX")
        services.run_matching(self.org, transactions=[txn])
        txn.refresh_from_db()
        self.assertEqual(services.transaction_for_payment(txn.payment), txn)
        self.assertIsNone(services.transaction_for_payment(Payment.objects.exclude(pk=txn.payment_id).first()))

    def test_import_batches_are_scoped(self):
        services.import_statement(self.account, sample("boi_365_recent_transactions.csv"))
        self.assertEqual(ImportBatch.objects.filter(account__organisation=self.org).count(), 1)
        self.assertEqual(services.transactions_for(self.org).count(), 4)
