"""The rent ledger: what each tenant owes (charges), what came in (payments), and which payment
paid which charge (allocations). Balances are always derived from these three tables."""

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone

from accounts.models import Organisation
from tenancies.models import Tenancy, TenancyMember

MONEY = {"max_digits": 10, "decimal_places": 2}


class Charge(models.Model):
    """An amount a tenant owes, due on a date: a period's rent, a deposit, a utility share..."""

    class Kind(models.TextChoices):
        RENT = "rent", "Rent"
        DEPOSIT = "deposit", "Deposit"
        UTILITY = "utility", "Utility bill share"
        FEE = "fee", "Fee"
        OTHER = "other", "Other"

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="charges")
    tenancy = models.ForeignKey(Tenancy, on_delete=models.CASCADE, related_name="charges")
    member = models.ForeignKey(TenancyMember, on_delete=models.CASCADE, related_name="charges")
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.RENT)
    description = models.CharField(max_length=200)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    due_date = models.DateField()
    amount = models.DecimalField(**MONEY)
    is_waived = models.BooleanField(default=False)
    # Why and by whom a charge was waived (see ledger.services.waive_charge).
    waived_reason = models.CharField(max_length=255, blank=True)
    waived_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    waived_at = models.DateTimeField(null=True, blank=True)
    # Optional pointer to what created the charge, e.g. ("utilities.utilitybill", "42").
    source_type = models.CharField(max_length=60, blank=True)
    source_id = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_date", "id"]
        indexes = [
            models.Index(fields=["member", "due_date"]),
            models.Index(fields=["organisation", "due_date"]),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="charge_amount_positive"),
            models.UniqueConstraint(
                fields=["member", "period_start"],
                condition=Q(kind="rent"),
                name="unique_rent_charge_per_member_period",
            ),
            models.UniqueConstraint(
                fields=["member"],
                condition=Q(kind="deposit"),
                name="unique_deposit_charge_per_member",
            ),
        ]

    def __str__(self):
        return f"{self.description} · {self.member.tenant} · €{self.amount}"

    @property
    def amount_paid(self) -> Decimal:
        if hasattr(self, "paid"):
            return self.paid or Decimal("0.00")
        return self.allocations.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    @property
    def amount_outstanding(self) -> Decimal:
        if self.is_waived:
            return Decimal("0.00")
        return max(self.amount - self.amount_paid, Decimal("0.00"))

    @property
    def status(self) -> str:
        """paid / part_paid / overdue / due / waived (used by the {% badge %} tag)."""
        if self.is_waived:
            return "waived"
        paid = self.amount_paid
        if paid >= self.amount:
            return "paid"
        if self.due_date < timezone.localdate():
            return "overdue"
        if paid > 0:
            return "part_paid"
        return "due"


class Payment(models.Model):
    """Money received from (or on behalf of) a tenant."""

    class Method(models.TextChoices):
        BANK_TRANSFER = "bank_transfer", "Bank transfer"
        CASH = "cash", "Cash"
        CARD = "card", "Card"
        DIRECT_DEBIT = "direct_debit", "Direct debit"
        OTHER = "other", "Other"

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="payments")
    tenancy = models.ForeignKey(Tenancy, on_delete=models.SET_NULL, null=True, blank=True, related_name="payments")
    member = models.ForeignKey(
        TenancyMember, on_delete=models.SET_NULL, null=True, blank=True, related_name="payments"
    )
    amount = models.DecimalField(**MONEY)
    received_on = models.DateField()
    method = models.CharField(max_length=20, choices=Method.choices, default=Method.BANK_TRANSFER)
    payer_name = models.CharField(max_length=140, blank=True)
    reference = models.CharField(max_length=140, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_on", "-id"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="payment_amount_positive")]

    def __str__(self):
        who = self.member.tenant if self.member_id else (self.payer_name or "Unknown payer")
        return f"€{self.amount} from {who} on {self.received_on:%d %b %Y}"

    @property
    def allocated_amount(self) -> Decimal:
        # Always queried fresh: allocation code relies on it. For lists, use
        # ledger.services.with_allocated(), which annotates allocated_total/unallocated_total.
        return self.allocations.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    @property
    def unallocated_amount(self) -> Decimal:
        return self.amount - self.allocated_amount

    @property
    def receipt_number(self) -> str:
        """Stable, unique number printed on the receipt for this payment."""
        return f"{self.pk:06d}" if self.pk else ""


class Allocation(models.Model):
    """The part of a payment applied to a charge. A payment can pay several charges (e.g. one
    student paying the whole house) and a charge can be paid by several payments."""

    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="allocations")
    charge = models.ForeignKey(Charge, on_delete=models.CASCADE, related_name="allocations")
    amount = models.DecimalField(**MONEY)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="allocation_amount_positive")]

    def __str__(self):
        return f"€{self.amount} of payment {self.payment_id} → charge {self.charge_id}"
