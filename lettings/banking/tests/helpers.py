"""Fixtures for banking tests: a landlord, a Bank of Ireland account and a joint house."""

import hashlib
import itertools
from datetime import date, timedelta
from decimal import Decimal

from banking.models import BankAccount, BankTransaction
from banking.parsers import split_narrative
from core.testing import make_landlord, make_tenancy
from ledger.models import Charge, Payment
from ledger.services import record_payment
from tenancies.models import Tenancy, TenancyMember, Tenant

D = Decimal
DEC_2 = date(2026, 12, 2)
_sequence = itertools.count()


def rename(member, first, last, reference=None) -> TenancyMember:
    Tenant.objects.filter(pk=member.tenant_id).update(first_name=first, last_name=last)
    if reference:
        TenancyMember.objects.filter(pk=member.pk).update(payment_reference=reference)
    return TenancyMember.objects.select_related("tenant", "tenancy", "tenancy__property").get(pk=member.pk)


def pay_until(member, before):
    """Pay (in cash) every charge due before ``before``, so only later rent is open."""
    due = sum((c.amount for c in Charge.objects.filter(member=member, due_date__lt=before)), start=D("0"))
    if due:
        record_payment(
            member.tenancy.organisation,
            amount=due,
            received_on=before - timedelta(days=30),
            member=member,
            method=Payment.Method.CASH,
        )


def make_txn(account, amount, narrative, on=DEC_2, **extra) -> BankTransaction:
    counterparty, reference = split_narrative(narrative)
    extra.setdefault("counterparty_name", counterparty)
    extra.setdefault("reference_text", reference)
    return BankTransaction.objects.create(
        account=account,
        amount=D(str(amount)),
        narrative=narrative,
        booking_date=on,
        fingerprint=hashlib.sha256(f"test-{next(_sequence)}".encode()).hexdigest(),
        **extra,
    )


class BankingFixture:
    """Mixin for TestCase: ``self.org``, ``self.user``, ``self.account`` and a joint house at
    14 College Road (rent €1,300: Aoife Byrne RK7M3QX and Cian O'Brien RA4C9TT, €650 each), paid
    up to the end of November 2026 so only December onwards is open."""

    def setUp(self):
        super().setUp()
        self.user, self.org = make_landlord()
        self.account = BankAccount.objects.create(
            organisation=self.org, name="BOI rent account", bank=BankAccount.Bank.BOI, iban_last4="5678"
        )
        self.tenancy = make_tenancy(self.org, tenants=2, rent=D("1300.00"), property_name="14 College Road")
        first, second = self.tenancy.members.order_by("id")
        self.a = rename(first, "Aoife", "Byrne", "RK7M3QX")
        self.b = rename(second, "Cian", "O'Brien", "RA4C9TT")
        for member in (self.a, self.b):
            pay_until(member, date(2026, 12, 1))

    def add_single_room(self, first="Eoin", last="Fitzgerald", reference="RX3TW9N", rent="590.00", name="22 Castle View"):
        tenancy = make_tenancy(
            self.org, tenants=1, rent=D(rent), kind=Tenancy.Kind.INDIVIDUAL, property_name=name
        )
        member = rename(tenancy.members.get(), first, last, reference)
        pay_until(member, date(2026, 12, 1))
        return member

    def december(self, member) -> Charge:
        return Charge.objects.get(member=member, kind=Charge.Kind.RENT, period_start=date(2026, 12, 1))
