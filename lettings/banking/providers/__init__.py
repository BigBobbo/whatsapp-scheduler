"""Where bank transactions come from. See ``base.BankDataProvider``.

``get_provider(account)`` returns the provider for an account: statement upload, or the
open-banking aggregator configured with the ``BANKING_AGGREGATOR_PROVIDER`` setting (a dotted
path; defaults to the documented stub in ``aggregator.py``, which isn't configured).
"""

from django.conf import settings
from django.utils.module_loading import import_string

from .base import BankDataProvider, ConsentRequired, ProviderError, ProviderNotConfigured
from .upload import UploadProvider

DEFAULT_AGGREGATOR = "banking.providers.aggregator.OpenBankingAggregatorProvider"

__all__ = [
    "BankDataProvider",
    "ConsentRequired",
    "ProviderError",
    "ProviderNotConfigured",
    "UploadProvider",
    "aggregator_available",
    "aggregator_provider",
    "get_provider",
]


def aggregator_provider() -> BankDataProvider:
    path = getattr(settings, "BANKING_AGGREGATOR_PROVIDER", "") or DEFAULT_AGGREGATOR
    return import_string(path)()


def aggregator_available() -> bool:
    return aggregator_provider().is_configured()


def get_provider(account) -> BankDataProvider:
    if account.provider == account.Provider.AGGREGATOR:
        return aggregator_provider()
    return UploadProvider()
