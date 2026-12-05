"""List the banks the configured open-banking provider can connect to.

    python manage.py banking_aspsps --country IE [--psu-type business]

Use it once after setting up Enable Banking to confirm Bank of Ireland (365 Online and Business
On Line) appears under the names the app looks for.
"""

from django.core.management.base import BaseCommand, CommandError

from banking.providers import ProviderError, aggregator_provider


class Command(BaseCommand):
    help = "List banks available through the open-banking provider."

    def add_arguments(self, parser):
        parser.add_argument("--country", default="IE")
        parser.add_argument("--psu-type", choices=["personal", "business"], default=None)

    def handle(self, *args, **options):
        provider = aggregator_provider()
        if not hasattr(provider, "list_banks"):
            raise CommandError("The configured provider can't list banks.")
        try:
            banks = provider.list_banks(options["country"], options["psu_type"])
        except ProviderError as exc:
            raise CommandError(str(exc)) from exc
        for bank in sorted(banks, key=lambda b: b.get("name", "")):
            days = int(bank.get("maximum_consent_validity") or 0) // 86400
            types = ",".join(sorted({m.get("psu_type", "") for m in bank.get("auth_methods") or []} - {""}))
            self.stdout.write(f"{bank.get('name')}  [{types or 'any'}]  consent up to {days or '?'} days")
        self.stdout.write(f"{len(banks)} banks")
