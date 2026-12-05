from django.apps import AppConfig


class BankingConfig(AppConfig):
    name = "banking"
    verbose_name = "Bank"

    def ready(self):
        from . import signals  # noqa: F401  (connects the ledger payment receiver)
