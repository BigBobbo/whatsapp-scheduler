"""The interface every source of bank transactions implements.

Two implementations exist today:

- ``upload.UploadProvider``: the landlord exports a CSV from their bank and uploads it. Nothing to
  connect or fetch (the MVP for Bank of Ireland).
- ``aggregator.OpenBankingAggregatorProvider``: a documented stub for a licensed open-banking
  aggregator (an AISP). Bank of Ireland's PSD2 account-information API is only open to licensed
  providers, so automatic feeds will come through one of them.

Rules every provider must follow:

- ``fetch_transactions`` returns **credits only** (money in), as ``banking.parsers.ParsedTransaction``
  objects with a stable ``external_id``. Debits describe other people (GDPR "silent party" data)
  and must be dropped before returning. ``services.store_transactions`` drops any that slip through.
- Never store access tokens or secrets in the database in plain text. ``BankAccount`` only keeps
  opaque identifiers (``external_account_id``) and the consent expiry.
- PSD2 allows at most 4 refreshes a day without the customer present. ``services.sync_account``
  enforces this; providers don't need to.
- Consents last at most 180 days. ``consent_expiry`` reports when the landlord must renew.
"""

from abc import ABC, abstractmethod


class ProviderError(Exception):
    """A problem talking to the bank or aggregator, worded for the landlord."""


class ProviderNotConfigured(ProviderError):
    """No aggregator has been set up for this installation yet."""


class ConsentRequired(ProviderError):
    """The landlord needs to (re)authorise access at their bank."""


class BankDataProvider(ABC):
    code = ""
    label = ""
    needs_consent = False

    def is_configured(self) -> bool:
        """Whether this provider can be used on this installation (credentials present, ...)."""
        return True

    @abstractmethod
    def start_consent(self, account, redirect_url: str, state: str = "") -> str:
        """Start the bank authorisation and return the URL to send the landlord to (https).
        The bank sends them back to ``redirect_url``; pass ``state`` through so the view can check
        the response belongs to the session that started it."""

    @abstractmethod
    def complete_consent(self, account, params: dict) -> None:
        """Finish authorisation with the query parameters the bank redirected back with. Store the
        aggregator's account identifier on ``account.external_account_id`` (don't save; the caller
        does)."""

    @abstractmethod
    def fetch_transactions(self, account, since) -> list:
        """Booked credits on or after ``since`` (a date, or None for as far back as allowed), as
        ``ParsedTransaction`` objects with ``external_id`` set. Raise ``ConsentRequired`` when the
        consent has expired or been revoked."""

    @abstractmethod
    def consent_expiry(self, account):
        """When the current consent expires (an aware datetime), or None if there isn't one."""
