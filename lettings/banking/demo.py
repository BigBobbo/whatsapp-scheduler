"""Demo data for the Bank pages (called by ``seed_demo``): a Bank of Ireland rent account and a
statement for the current month that shows each kind of outcome.

The generated Bank of Ireland 365 CSV has a few payments out (skipped, never stored) and:

- two rents from tenants who still owe this month's rent, quoting their payment references
  (one with a space typed into it): matched automatically;
- a parent's transfer with only the surname and exactly the rent: a suggestion to check;
- a cash lodgement with no reference: unmatched, for the landlord to place.

``seed(organisation)`` is idempotent: the statement is imported once per month (re-running it is
also harmless because duplicate credits are skipped). All names and amounts are fictional.
"""

from datetime import timedelta
from decimal import Decimal

from core.utils import ZERO, first_day_of_month, money, today
from ledger.models import Charge
from ledger.services import with_paid
from tenancies.models import Tenancy

from . import services
from .models import BankAccount
from .text import fold

DEMO_ACCOUNT_NAME = "Bank of Ireland - rent account"
OPENING_BALANCE = Decimal("8240.17")
CASH_AMOUNTS = [Decimal("180.00"), Decimal("135.00"), Decimal("95.50"), Decimal("1234.56")]


def demo_filename(on) -> str:
    return f"boi-365-demo-{on:%Y-%m}.csv"


def _owing_this_month(organisation, now) -> list[Charge]:
    """One unpaid rent charge per tenant, due this month (else the oldest unpaid rent)."""
    base = with_paid(
        Charge.objects.filter(
            organisation=organisation,
            kind=Charge.Kind.RENT,
            is_waived=False,
            tenancy__status=Tenancy.Status.ACTIVE,
            due_date__lte=now,
        )
    ).select_related("member__tenant", "member__tenancy__property")
    picked, seen = [], set()
    for charges in (
        base.filter(due_date__gte=first_day_of_month(now)).order_by("member__tenancy__property__name", "id"),
        base.order_by("due_date", "id"),
    ):
        for charge in charges:
            if charge.paid < charge.amount and charge.member_id not in seen:
                seen.add(charge.member_id)
                picked.append(charge)
    return picked


def _unexpected_amount(organisation) -> Decimal:
    """An amount nobody owes, so the cash lodgement stays unmatched."""
    taken = set(Charge.objects.filter(organisation=organisation).values_list("amount", flat=True))
    taken |= set(Tenancy.objects.filter(organisation=organisation).values_list("rent_amount", flat=True))
    return next((a for a in CASH_AMOUNTS if a not in taken), Decimal("1234.57"))


def build_statement(organisation, now=None) -> str:
    """A Bank of Ireland 365 style CSV for the current month."""
    now = now or today()
    start = first_day_of_month(now)

    def day(d):
        return min(max(d, start), now)

    owing = _owing_this_month(organisation, now)
    rows = [
        (day(start), "DD LEESIDE ENERGY", Decimal("142.30"), None),
        (day(start + timedelta(days=1)), "CARD PURCHASE CORK HARDWARE", Decimal("23.40"), None),
    ]
    for index, charge in enumerate(owing[:2]):
        member, tenant = charge.member, charge.member.tenant
        reference = member.payment_reference
        if index == 0:
            narrative = f"365 ONLINE {fold(tenant.first_name)} {fold(tenant.last_name)} {reference}"
        else:  # payers often type a space into the reference
            narrative = f"{fold(tenant.first_name)[:1]} {fold(tenant.last_name)} RENT {reference[:3]} {reference[3:]}"
        rows.append((day(charge.due_date + timedelta(days=1)), narrative, None, money(charge.amount - charge.paid)))
    if len(owing) > 2:
        charge = owing[2]
        rows.append((day(charge.due_date + timedelta(days=2)), f"SEPA CREDIT TRANSFER {fold(charge.member.tenant.last_name)}", None, money(charge.amount)))
    rows.append((day(start + timedelta(days=2)), "365 ONLINE TO CORRIB PLUMBING", Decimal("85.00"), None))
    rows.append((day(start + timedelta(days=3)), "CASH LODGEMENT 1042", None, _unexpected_amount(organisation)))

    lines = ["Date,Details,Debit,Credit,Balance"]
    balance = OPENING_BALANCE
    for booked, details, debit, credit in sorted(rows, key=lambda r: r[0]):  # stable: keeps the order above per day
        balance += (credit or ZERO) - (debit or ZERO)
        debit_text = f'"{debit:,.2f}"' if debit else ""
        credit_text = f'"{credit:,.2f}"' if credit else ""
        lines.append(f'{booked:%d/%m/%Y},{details},{debit_text},{credit_text},"{balance:,.2f}"')
    return "\r\n".join(lines) + "\r\n"


def seed(organisation):
    """Create the demo rent account and import this month's statement (once)."""
    now = today()
    last4 = organisation.iban.replace(" ", "")[-4:].upper() if organisation.iban else "5678"
    account, _ = BankAccount.objects.get_or_create(
        organisation=organisation,
        name=DEMO_ACCOUNT_NAME,
        defaults={"bank": BankAccount.Bank.BOI, "iban_last4": last4, "provider": BankAccount.Provider.UPLOAD},
    )
    filename = demo_filename(now)
    if account.batches.filter(filename=filename).exists():
        return account
    services.import_statement(account, build_statement(organisation, now), filename=filename, fmt="boi_365")
    return account
