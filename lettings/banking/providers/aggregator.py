"""Stub for a licensed open-banking aggregator. No network calls are made here.

Why an aggregator: Bank of Ireland's PSD2 account-information API returns, for each transaction,
only the amount, dates, status, a proprietary code and a free-text narrative (no payer IBAN or
payer name), and production access needs an AISP licence. The realistic route is a licensed
aggregator that holds the licence and the bank connections. The provider is deliberately not
chosen yet; candidates include Enable Banking, Yapily, TrueLayer, Tink and Plaid (compare Irish
bank coverage, Bank of Ireland business accounts, pricing per connected account and data residency).

How to plug one in:

1. Write a ``BankDataProvider`` subclass (fill in this class or add a module next to it) and
   point the setting ``BANKING_AGGREGATOR_PROVIDER`` at it (dotted path). Read API credentials
   from environment variables in ``__init__``; ``is_configured()`` returns True once they exist.
   Landlords can then choose "Open banking connection" for an account and press Connect.
2. ``start_consent(account, redirect_url, state)``: create an account-information consent (scope:
   transactions, plus balances if wanted) for the account's bank ("Bank of Ireland", country IE),
   valid for 180 days (the PSD2 maximum). Return the aggregator's authorisation URL, passing
   ``redirect_url`` and ``state`` through. The view checks ``state`` on the way back.
3. ``complete_consent(account, params)``: exchange the code or session id in ``params`` for the
   consent, pick the account (match the IBAN's last four characters against
   ``account.iban_last4``) and set ``account.external_account_id``. Keep any session secret in the
   aggregator or in an encrypted store, never in plain text in this database.
4. ``fetch_transactions(account, since)``: page through *booked* transactions since ``since``,
   keep credits only (``creditDebitIndicator == "CRDT"`` / positive amounts) and map each to
   ``banking.parsers.ParsedTransaction``:

   - ``external_id``: the transaction id (or entry reference), which makes re-fetches idempotent
   - ``booking_date``, ``value_date``, ``amount`` (positive), ``currency``
   - ``narrative``: the unstructured remittance information (joined) or additional information.
     For Bank of Ireland this free text is all there is, so names and references are read from it.
   - ``counterparty_name``: the debtor name, if the aggregator provides one
   - ``reference_text``: structured remittance or end-to-end id, if provided

   Raise ``ConsentRequired`` when the consent has expired or been revoked.
5. ``consent_expiry(account)``: the consent's ``valid_until``.

Scheduling: run ``manage.py banking_sync`` about four times a day (for example 05:10, 11:10,
17:10 and 23:10). Bank of Ireland allows at most 4 refreshes in 24 hours without the customer
present; ``services.sync_account`` enforces that limit and records each refresh as an
``ImportBatch`` with ``source="sync"``. The Bank page warns landlords 14 days before their
180-day consent runs out.
"""

from .base import BankDataProvider, ProviderNotConfigured

NOT_CONFIGURED = (
    "Automatic bank feeds aren't switched on yet. Upload a CSV statement from your bank instead; "
    "matching works the same way."
)


class OpenBankingAggregatorProvider(BankDataProvider):
    code = "aggregator"
    label = "Open banking (licensed aggregator)"
    needs_consent = True

    def is_configured(self) -> bool:
        return False

    def start_consent(self, account, redirect_url, state=""):
        raise ProviderNotConfigured(NOT_CONFIGURED)

    def complete_consent(self, account, params):
        raise ProviderNotConfigured(NOT_CONFIGURED)

    def fetch_transactions(self, account, since):
        raise ProviderNotConfigured(NOT_CONFIGURED)

    def consent_expiry(self, account):
        return account.consent_expires_at
