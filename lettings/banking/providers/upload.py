"""Statement upload: the landlord exports a CSV from their bank and uploads it on the Bank page.

There is no connection to the bank, so there is nothing to authorise or fetch. Parsing lives in
``banking.parsers`` and importing in ``banking.services.import_statement``.
"""

from .base import BankDataProvider, ProviderError


class UploadProvider(BankDataProvider):
    code = "upload"
    label = "Statement upload"
    needs_consent = False

    def start_consent(self, account, redirect_url, state=""):
        raise ProviderError("Statement upload accounts don't connect to the bank. Upload a CSV statement instead.")

    def complete_consent(self, account, params):
        return None

    def fetch_transactions(self, account, since):
        return []  # transactions arrive by upload

    def consent_expiry(self, account):
        return None
