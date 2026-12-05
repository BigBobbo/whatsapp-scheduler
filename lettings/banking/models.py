"""Bank feeds: the landlord's bank accounts, imported statement lines and how each one was
matched to rent in the ledger.

GDPR: only money coming *in* is ever stored. Debits on an uploaded statement are payments to
other people ("silent party" data); the parser counts them and throws them away. The uploaded
file itself is never saved.
"""

from datetime import timedelta

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from accounts.models import Organisation
from tenancies.models import TenancyMember

MONEY = {"max_digits": 10, "decimal_places": 2}

# Open-banking consents must be renewed every 180 days; start warning two weeks before.
CONSENT_WARNING_DAYS = 14


class BankAccount(models.Model):
    """A bank account rent is paid into. Statements are uploaded, or (later) fetched through a
    licensed open-banking aggregator."""

    class Bank(models.TextChoices):
        BOI = "boi", "Bank of Ireland"
        AIB = "aib", "AIB"
        PTSB = "ptsb", "PTSB"
        REVOLUT = "revolut", "Revolut"
        OTHER = "other", "Other"

    class Provider(models.TextChoices):
        UPLOAD = "upload", "Statement upload"
        AGGREGATOR = "aggregator", "Open banking connection"

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="bank_accounts")
    name = models.CharField(max_length=100, help_text='A name you\'ll recognise, e.g. "Bank of Ireland - rent account".')
    bank = models.CharField(max_length=20, choices=Bank.choices, default=Bank.BOI)
    iban_last4 = models.CharField(
        "last 4 characters of the IBAN",
        max_length=4,
        blank=True,
        validators=[RegexValidator(r"^[0-9A-Z]{4}$", "Enter the last 4 letters or digits of the IBAN.")],
        help_text="Helps you tell accounts apart. We never need the full account number.",
    )
    provider = models.CharField(max_length=20, choices=Provider.choices, default=Provider.UPLOAD)
    is_active = models.BooleanField("in use", default=True, help_text="Untick to hide this account from uploads.")
    last_synced_at = models.DateTimeField(null=True, blank=True)
    consent_expires_at = models.DateTimeField(null=True, blank=True)
    class AccountType(models.TextChoices):
        PERSONAL = "personal", "Personal (e.g. 365 Online)"
        BUSINESS = "business", "Business (e.g. Business On Line)"

    account_type = models.CharField(
        max_length=20,
        choices=AccountType.choices,
        default=AccountType.PERSONAL,
        help_text="Which online banking you log in to. Used when connecting a bank feed.",
    )
    # Opaque identifiers at the aggregator (never secrets or access tokens): the account and the
    # authorised session it belongs to. They are useless without this installation's private key.
    external_account_id = models.CharField(max_length=200, blank=True)
    external_session_id = models.CharField(max_length=200, blank=True)
    # Remembered CSV column mapping: {"headers": [...], "map": {...}} (see parsers.ColumnMap).
    column_map = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["organisation", "name"], name="unique_bank_account_name_per_org")
        ]

    def __str__(self):
        return self.name

    @property
    def label(self):
        return f"{self.name} (····{self.iban_last4})" if self.iban_last4 else self.name

    @property
    def is_aggregator(self):
        return self.provider == self.Provider.AGGREGATOR

    def consent_status(self, now=None) -> str:
        """none / ok / expiring / expired (only meaningful for aggregator accounts)."""
        if not self.is_aggregator or self.consent_expires_at is None:
            return "none"
        now = now or timezone.now()
        if self.consent_expires_at <= now:
            return "expired"
        if self.consent_expires_at <= now + timedelta(days=CONSENT_WARNING_DAYS):
            return "expiring"
        return "ok"

    def consent_days_left(self, now=None):
        if self.consent_expires_at is None:
            return None
        now = now or timezone.now()
        return max((self.consent_expires_at - now).days, 0)


class ImportBatch(models.Model):
    """One statement upload (or one automatic sync) and what came of it."""

    class Source(models.TextChoices):
        UPLOAD = "upload", "Statement upload"
        SYNC = "sync", "Automatic sync"

    account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name="batches")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="bank_imports"
    )
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.UPLOAD)
    filename = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(default=timezone.now)
    detected_format = models.CharField(max_length=40, blank=True)
    rows_total = models.PositiveIntegerField(default=0, help_text="Data rows read from the file.")
    rows_new = models.PositiveIntegerField(default=0, help_text="New credits imported.")
    rows_duplicate = models.PositiveIntegerField(default=0, help_text="Credits already imported before.")
    rows_skipped_debits = models.PositiveIntegerField(default=0, help_text="Money out: counted, never stored.")
    rows_invalid = models.PositiveIntegerField(default=0, help_text="Rows without a readable date or amount.")
    first_date = models.DateField(null=True, blank=True)
    last_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-uploaded_at", "-id"]
        verbose_name_plural = "import batches"

    def __str__(self):
        return f"{self.account} · {self.filename or self.get_source_display()} · {self.uploaded_at:%d %b %Y %H:%M}"

    @property
    def format_label(self):
        from .parsers import format_label

        return format_label(self.detected_format)


class BankTransaction(models.Model):
    """A credit (money in) on one of the landlord's bank accounts."""

    class Status(models.TextChoices):
        UNMATCHED = "unmatched", "Unmatched"
        SUGGESTED = "suggested", "Suggested"
        MATCHED = "matched", "Matched"
        IGNORED = "ignored", "Ignored"

    class Rule(models.TextChoices):
        REFERENCE = "reference", "Payment reference"
        ALIAS = "alias", "Known payer"
        NAME = "name", "Name and amount"
        AMOUNT = "amount", "Amount and date"
        MANUAL = "manual", "Assigned by hand"

    account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name="transactions")
    batch = models.ForeignKey(
        ImportBatch, on_delete=models.SET_NULL, null=True, blank=True, related_name="transactions"
    )
    booking_date = models.DateField()
    value_date = models.DateField(null=True, blank=True)
    amount = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=3, default="EUR")
    narrative = models.CharField(max_length=500, help_text="The description exactly as the bank gave it.")
    counterparty_name = models.CharField("payer (as read from the bank)", max_length=140, blank=True)
    reference_text = models.CharField("reference (as read from the bank)", max_length=140, blank=True)
    external_id = models.CharField(max_length=200, blank=True)
    fingerprint = models.CharField(max_length=64)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UNMATCHED, db_index=True)
    payment = models.OneToOneField(
        "ledger.Payment", on_delete=models.SET_NULL, null=True, blank=True, related_name="bank_transaction"
    )
    payment_created = models.BooleanField(
        default=False,
        help_text="Set when matching recorded the payment (unmatching deletes it). Clear when the credit "
        "was linked to a payment already in the rent ledger (unmatching only unlinks it).",
    )
    split_house = models.BooleanField(default=False, help_text="Paid rent for the whole house.")
    match_rule = models.CharField(max_length=20, choices=Rule.choices, blank=True)
    match_confidence = models.PositiveSmallIntegerField(default=0)
    match_reason = models.CharField(max_length=255, blank=True)
    matched_at = models.DateTimeField(null=True, blank=True)
    matched_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-booking_date", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["account", "fingerprint"], name="unique_bank_txn_fingerprint_per_account"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="bank_txn_credit_only"),
        ]
        indexes = [
            models.Index(fields=["account", "status"]),
            models.Index(fields=["account", "booking_date"]),
        ]

    def __str__(self):
        return f"€{self.amount} on {self.booking_date:%d %b %Y}: {self.narrative[:60]}"

    @property
    def is_open(self):
        """Still waiting for a decision (unmatched or suggested)."""
        return self.status in (self.Status.UNMATCHED, self.Status.SUGGESTED)

    @property
    def matched_member(self):
        return self.payment.member if self.payment_id else None

    @property
    def confidence_label(self):
        return confidence_label(self.match_confidence)


def confidence_label(score) -> str:
    if score >= 90:
        return "Very likely"
    if score >= 70:
        return "Likely"
    if score >= 45:
        return "Possible"
    return "Unlikely"


class PayerAlias(models.Model):
    """How a tenant's money shows up on statements, learned from the landlord's own decisions,
    e.g. "P WALSH" (a parent) pays for Darragh Walsh."""

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="payer_aliases")
    member = models.ForeignKey(TenancyMember, on_delete=models.CASCADE, related_name="payer_aliases")
    pattern = models.CharField(max_length=140, help_text="Payer text as it appears on statements (normalised).")
    confirmations = models.PositiveIntegerField(default=1)
    last_seen = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pattern"]
        verbose_name_plural = "payer aliases"
        constraints = [
            models.UniqueConstraint(fields=["organisation", "pattern", "member"], name="unique_payer_alias")
        ]

    def __str__(self):
        return f"{self.pattern} → {self.member.tenant} ({self.confirmations})"


class MatchSuggestion(models.Model):
    """A possible tenant for a credit, waiting for the landlord to accept or reject it.
    Rejected suggestions are kept (with ``rejected_at``) so matching never suggests them again."""

    transaction = models.ForeignKey(BankTransaction, on_delete=models.CASCADE, related_name="suggestions")
    member = models.ForeignKey(TenancyMember, on_delete=models.CASCADE, related_name="bank_suggestions")
    score = models.PositiveSmallIntegerField()
    reason = models.CharField(max_length=255)
    rule = models.CharField(max_length=20, choices=BankTransaction.Rule.choices)
    split_house = models.BooleanField(default=False)
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-score", "id"]
        constraints = [
            models.UniqueConstraint(fields=["transaction", "member"], name="unique_bank_suggestion_per_member")
        ]

    def __str__(self):
        return f"{self.member.tenant} for {self.transaction} ({self.score})"

    @property
    def strength(self):
        return confidence_label(self.score)

    @property
    def strength_badge(self):
        """A {% badge %} key for the strength: green, amber or grey."""
        if self.score >= 90:
            return "active"
        if self.score >= 45:
            return "pending"
        return "draft"


class TransactionEvent(models.Model):
    """Audit trail: who matched, unmatched, ignored or restored a credit, and when."""

    class Action(models.TextChoices):
        MATCHED = "matched", "Matched automatically"
        SUGGESTED = "suggested", "Suggested a match"
        ACCEPTED = "accepted", "Suggestion accepted"
        REJECTED = "rejected", "Suggestion rejected"
        ASSIGNED = "assigned", "Assigned by hand"
        IGNORED = "ignored", "Ignored"
        RESTORED = "restored", "Restored"
        UNMATCHED = "unmatched", "Unmatched"
        PAYMENT_DELETED = "payment_deleted", "Payment deleted in the rent ledger"

    transaction = models.ForeignKey(BankTransaction, on_delete=models.CASCADE, related_name="events")
    action = models.CharField(max_length=20, choices=Action.choices)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.get_action_display()} · {self.transaction_id}"
