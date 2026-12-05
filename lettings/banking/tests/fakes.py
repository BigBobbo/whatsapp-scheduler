"""A fake open-banking aggregator for tests (selected with BANKING_AGGREGATOR_PROVIDER)."""

from datetime import date, timedelta
from decimal import Decimal

from django.utils import timezone

from banking.parsers import ParsedTransaction
from banking.providers import BankDataProvider, ProviderError


class FakeAggregator(BankDataProvider):
    code = "fake"
    label = "Fake aggregator"
    needs_consent = True
    transactions = []  # set by tests
    fail = False
    calls = []

    def start_consent(self, account, redirect_url, state=""):
        return f"https://bank.example.com/authorise?state={state}&redirect={redirect_url}"

    def complete_consent(self, account, params):
        if params.get("code") != "ok":
            raise ProviderError("The bank said no.")
        account.external_account_id = "acc-123"
        account.consent_expires_at = timezone.now() + timedelta(days=180)  # only (re)authorising extends it

    def fetch_transactions(self, account, since):
        FakeAggregator.calls.append(since)
        if FakeAggregator.fail:
            raise ProviderError("The aggregator is down.")
        return list(FakeAggregator.transactions)

    def consent_expiry(self, account):
        return account.consent_expires_at


def credit(external_id, amount, narrative, on=date(2026, 12, 2)):
    return ParsedTransaction(booking_date=on, amount=Decimal(amount), narrative=narrative, external_id=external_id)
