from datetime import date, timedelta
from decimal import Decimal
from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from banking import services
from banking.models import BankAccount, BankTransaction, ImportBatch
from banking.providers import ProviderNotConfigured, UploadProvider, aggregator_available, get_provider
from banking.providers.aggregator import OpenBankingAggregatorProvider

from .fakes import FakeAggregator, credit
from .helpers import BankingFixture

D = Decimal


class ProviderTests(TestCase):
    def test_upload_provider_has_nothing_to_fetch(self):
        provider = UploadProvider()
        self.assertEqual(provider.fetch_transactions(None, date(2026, 12, 1)), [])
        self.assertIsNone(provider.consent_expiry(None))

    def test_aggregator_stub_is_documented_but_not_configured(self):
        provider = OpenBankingAggregatorProvider()
        self.assertFalse(provider.is_configured())
        self.assertFalse(aggregator_available())
        with self.assertRaises(ProviderNotConfigured):
            provider.start_consent(None, "https://example.com/back")
        with self.assertRaises(ProviderNotConfigured):
            provider.fetch_transactions(None, None)


class SyncCommandTests(BankingFixture, TestCase):
    def setUp(self):
        super().setUp()
        FakeAggregator.transactions = []
        FakeAggregator.fail = False
        FakeAggregator.calls = []

    def run_command(self, *args):
        out, err = StringIO(), StringIO()
        call_command("banking_sync", *args, stdout=out, stderr=err)
        return out.getvalue() + err.getvalue()

    def connect(self, days=90):
        self.account.provider = BankAccount.Provider.AGGREGATOR
        self.account.consent_expires_at = timezone.now() + timedelta(days=days)
        self.account.save()

    def test_upload_accounts_are_a_no_op(self):
        output = self.run_command()
        self.assertIn("nothing to fetch", output)
        self.assertFalse(ImportBatch.objects.exists())

    @override_settings(BANKING_AGGREGATOR_PROVIDER="banking.tests.fakes.FakeAggregator")
    def test_sync_imports_credits_only_and_matches(self):
        self.connect()
        self.assertIsInstance(get_provider(self.account), FakeAggregator)
        FakeAggregator.transactions = [
            credit("tx-1", "650.00", "SEPA CT AOIFE BYRNE RK7M3QX"),
            credit("tx-2", "-80.00", "DD ENERGY CO"),
        ]
        output = self.run_command()
        self.assertIn("1 new credit, 1 matched", output)
        txn = BankTransaction.objects.get()
        self.assertEqual((txn.external_id, txn.status), ("tx-1", BankTransaction.Status.MATCHED))
        batch = ImportBatch.objects.get()
        self.assertEqual((batch.source, batch.rows_new, batch.rows_skipped_debits), ("sync", 1, 1))
        self.account.refresh_from_db()
        self.assertIsNotNone(self.account.last_synced_at)

        # A second run fetches from shortly before the latest credit and skips what it has.
        self.run_command()
        self.assertEqual(FakeAggregator.calls[-1], date(2026, 12, 2) - services.SYNC_OVERLAP)
        self.assertEqual(BankTransaction.objects.count(), 1)

    @override_settings(BANKING_AGGREGATOR_PROVIDER="banking.tests.fakes.FakeAggregator")
    def test_at_most_four_refreshes_a_day(self):
        self.connect()
        for _ in range(5):
            self.run_command()
        self.assertEqual(len(FakeAggregator.calls), 4)
        self.assertIn("4 times in the last 24 hours", self.run_command())
        later = timezone.now() + timedelta(hours=25)
        result = services.sync_account(self.account, now=later)
        self.assertEqual(result.status, "synced")

    @override_settings(BANKING_AGGREGATOR_PROVIDER="banking.tests.fakes.FakeAggregator")
    def test_expired_consent_is_skipped_and_flagged(self):
        self.connect(days=-1)
        output = self.run_command()
        self.assertIn("reconnect", output)
        self.assertIn("ask the landlord to renew", output)
        self.assertEqual(FakeAggregator.calls, [])

    @override_settings(BANKING_AGGREGATOR_PROVIDER="banking.tests.fakes.FakeAggregator")
    def test_expiring_consent_is_flagged(self):
        self.connect(days=10)
        self.assertIn("ask the landlord to renew", self.run_command())

    @override_settings(BANKING_AGGREGATOR_PROVIDER="banking.tests.fakes.FakeAggregator")
    def test_failures_are_reported(self):
        self.connect()
        FakeAggregator.fail = True
        with self.assertRaises(CommandError):
            self.run_command()

    def test_aggregator_without_configuration_is_skipped(self):
        self.connect()
        self.assertIn("isn't set up", self.run_command())
