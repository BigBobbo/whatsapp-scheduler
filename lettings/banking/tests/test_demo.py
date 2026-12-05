from datetime import date
from decimal import Decimal

from django.test import TestCase

from banking import demo
from banking.models import BankAccount, BankTransaction, ImportBatch
from core.testing import make_landlord, make_tenancy
from core.utils import add_months, first_day_of_month, today
from ledger.models import Charge, Payment
from ledger.services import record_payment
from tenancies.models import Tenancy

from .helpers import rename

D = Decimal
Status = BankTransaction.Status


class DemoSeedTests(TestCase):
    """Built around the real date, like seed_demo: three tenants owe this month's rent."""

    def setUp(self):
        self.user, self.org = make_landlord()
        now = today()
        start = add_months(first_day_of_month(now), -3)
        end = add_months(start, 9)
        house = make_tenancy(self.org, tenants=2, rent=D("1300.00"), start=start, end=end, property_name="14 College Road")
        self.walsh, self.byrne = (
            rename(m, first, last) for m, (first, last) in zip(house.members.order_by("id"), [("Darragh", "Walsh"), ("Aoife", "Byrne")])
        )
        room = make_tenancy(
            self.org, tenants=1, rent=D("560.00"), start=start, end=end, kind=Tenancy.Kind.INDIVIDUAL, property_name="22 Castle View"
        )
        self.tadhg = rename(room.members.get(), "Tadhg", "Gallagher")
        # Everyone has paid up to last month; this month's rent is still owed.
        for member in (self.walsh, self.byrne, self.tadhg):
            due = sum(c.amount for c in Charge.objects.filter(member=member, due_date__lt=first_day_of_month(now)))
            record_payment(self.org, amount=due, received_on=start, member=member, method=Payment.Method.CASH)

    def test_seed_creates_the_account_and_a_statement_with_every_outcome(self):
        account = demo.seed(self.org)
        self.assertEqual(account.name, "Bank of Ireland - rent account")
        self.assertEqual(account.bank, BankAccount.Bank.BOI)
        batch = ImportBatch.objects.get(account=account)
        self.assertEqual(batch.detected_format, "boi_365")
        self.assertEqual(batch.rows_skipped_debits, 3)
        statuses = sorted(batch.transactions.values_list("status", flat=True))
        self.assertEqual(statuses, ["matched", "matched", "suggested", "unmatched"])
        suggested = batch.transactions.get(status=Status.SUGGESTED)
        self.assertEqual(suggested.suggestions.get().member, self.tadhg)
        self.assertEqual(suggested.amount, D("560.00"))
        matched_members = {t.payment.member for t in batch.transactions.filter(status=Status.MATCHED)}
        self.assertEqual(matched_members, {self.walsh, self.byrne})

    def test_seed_is_idempotent(self):
        demo.seed(self.org)
        demo.seed(self.org)
        self.assertEqual(BankAccount.objects.filter(organisation=self.org).count(), 1)
        self.assertEqual(ImportBatch.objects.count(), 1)
        self.assertEqual(BankTransaction.objects.count(), 4)

    def test_statement_is_a_valid_boi_365_csv(self):
        text = demo.build_statement(self.org, date.today())
        self.assertTrue(text.startswith("Date,Details,Debit,Credit,Balance"))
        self.assertIn("CASH LODGEMENT", text)
