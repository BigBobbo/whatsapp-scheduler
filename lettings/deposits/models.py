"""The deposit register: one record per tenant on a tenancy, itemised deductions and the return.

What was *paid* comes from the ledger (allocations to the member's DEPOSIT charge); this app
records what happens next: holding it, proposing deductions, and returning it. In Ireland there
is no deposit protection scheme, so the landlord holds the deposit; it's capped at one month's
rent for most tenancies, must be returned promptly after the tenancy ends, and disputes about
deductions go to the RTB.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q

from ledger.models import Charge, Payment
from tenancies.models import TenancyMember
from utilities.files import (
    random_upload_name,
    validate_document_content,
    validate_document_extension,
    validate_upload_size,
)

MONEY = {"max_digits": 10, "decimal_places": 2}


def evidence_path(instance, filename):
    return random_upload_name("deposits/evidence", filename)


class DepositRecord(models.Model):
    class Status(models.TextChoices):
        AWAITING = "awaiting", "Awaiting payment"
        HELD = "held", "Held"
        RETURN_PENDING = "return_pending", "Return pending"
        RETURNED = "returned", "Returned in full"
        PART_RETURNED = "part_returned", "Returned with deductions"
        DISPUTED = "disputed", "Disputed"

    class ReturnMethod(models.TextChoices):
        BANK_TRANSFER = "bank_transfer", "Bank transfer"
        CHEQUE = "cheque", "Cheque"
        CASH = "cash", "Cash"
        OTHER = "other", "Other"

    # Status values -> keys of the shared {% badge %} colours.
    BADGE_KEYS = {
        "none": "draft",
        "awaiting": "due",
        "held": "held",
        "return_pending": "pending",
        "returned": "returned",
        "part_returned": "returned",
        "disputed": "failed",
    }

    member = models.OneToOneField(TenancyMember, on_delete=models.CASCADE, related_name="deposit_record")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AWAITING)
    proposed_at = models.DateTimeField(null=True, blank=True, help_text="When the return was proposed to the tenant.")
    disputed_at = models.DateTimeField(null=True, blank=True)
    returned_on = models.DateField(null=True, blank=True)
    returned_amount = models.DecimalField(**MONEY, null=True, blank=True)
    return_method = models.CharField(max_length=20, choices=ReturnMethod.choices, blank=True)
    notes = models.TextField(blank=True, help_text="Private to you: not shown to the tenant.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["member__tenancy__property__name", "member__room__sort_order", "member__tenant__last_name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(returned_amount__isnull=True) | Q(returned_amount__gte=0),
                name="deposit_returned_amount_not_negative",
            )
        ]

    def __str__(self):
        return f"Deposit · {self.member}"

    @property
    def badge_key(self):
        return self.BADGE_KEYS.get(self.status, "draft")

    @property
    def is_settled(self) -> bool:
        """The return has been recorded (whatever has happened since, e.g. a dispute)."""
        return self.returned_on is not None


class DepositDeduction(models.Model):
    """An itemised deduction from a deposit, ideally with evidence (photos, receipts, quotes).

    Optionally linked to an unpaid ledger charge it covers (e.g. rent arrears or a final bill
    share): when the return is recorded, the deduction is paid to that charge in the ledger.
    """

    record = models.ForeignKey(DepositRecord, on_delete=models.CASCADE, related_name="deductions")
    reason = models.CharField(max_length=200, help_text='e.g. "Replace broken desk chair" or "Final electricity bill"')
    amount = models.DecimalField(**MONEY)
    evidence = models.FileField(
        upload_to=evidence_path,
        max_length=255,
        blank=True,
        validators=[validate_document_extension, validate_upload_size, validate_document_content],
        help_text="Photo, receipt or quote (PDF or image). The tenant can see it once you propose the return.",
    )
    charge = models.ForeignKey(
        Charge,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deposit_deductions",
        help_text="An unpaid charge this deduction covers.",
    )
    payment = models.OneToOneField(
        Payment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deposit_deduction",
        help_text="The ledger payment created when the deposit was settled.",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="deposit_deduction_amount_positive")]

    def __str__(self):
        return f"{self.reason}: €{self.amount}"
