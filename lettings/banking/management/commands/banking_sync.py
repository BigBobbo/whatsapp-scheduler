"""Fetch new credits for open-banking accounts and match them to rent.

    python manage.py banking_sync              # every account that can be refreshed
    python manage.py banking_sync --account 3  # one account

Run it about four times a day (e.g. cron ``10 5,11,17,23 * * *``). Bank of Ireland allows at most
4 refreshes in 24 hours without the customer present; extra runs are skipped, not sent. Statement
upload accounts are skipped (nothing to fetch). Accounts whose 180-day bank consent has expired or
ends within two weeks are listed so someone can ask the landlord to renew.
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from banking import services
from banking.models import BankAccount


class Command(BaseCommand):
    help = "Fetch and match new bank credits for open-banking accounts (run about 4 times a day)."

    def add_arguments(self, parser):
        parser.add_argument("--account", type=int, help="Only this bank account (id).")
        parser.add_argument(
            "--force", action="store_true", help="Ignore the 4-refreshes-a-day limit (testing only; banks refuse extras)."
        )

    def handle(self, *args, **options):
        now = timezone.now()
        accounts = BankAccount.objects.filter(is_active=True).select_related("organisation").order_by("organisation_id", "id")
        if options["account"]:
            accounts = accounts.filter(pk=options["account"])
        failures = 0
        for account in accounts:
            result = services.sync_account(account, now=now, force=options["force"])
            line = f"{account.organisation.name} · {account.name}: {result.message}"
            if result.status == "failed":
                failures += 1
                self.stderr.write(self.style.ERROR(line))
            elif result.status == "synced":
                self.stdout.write(self.style.SUCCESS(line))
            else:
                self.stdout.write(line)
            if account.consent_status(now) in ("expiring", "expired"):
                self.stdout.write(
                    self.style.WARNING(
                        f"  Bank access {'expired' if account.consent_status(now) == 'expired' else 'ends'} on "
                        f"{timezone.localtime(account.consent_expires_at):%d %b %Y}: ask the landlord to renew it."
                    )
                )
        if failures:
            raise CommandError(f"{failures} account{'s' if failures != 1 else ''} could not be refreshed.")
