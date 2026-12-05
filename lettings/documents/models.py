"""Documents (leases, house rules, certificates, receipts...) and simple electronic signatures.

Files are only ever served through access-checked views (``documents:download`` for landlords and
tenants, ``documents:sign_document`` for signers holding a token), never straight from MEDIA_URL.
Every file's SHA-256 fingerprint is taken when it is uploaded, so a signed document can be proven
unchanged later.
"""

import builtins
import hashlib
import os
import secrets
import uuid

from django.conf import settings
from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import Organisation
from properties.models import Property
from tenancies.models import Tenancy, TenancyMember

# Uploads we accept, and the content type each is served with (never the uploader's claim).
CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".odt": "application/vnd.oasis.opendocument.text",
    ".rtf": "application/rtf",
    ".txt": "text/plain; charset=utf-8",
    ".csv": "text/csv; charset=utf-8",
    ".xls": "application/vnd.ms-excel",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".ods": "application/vnd.oasis.opendocument.spreadsheet",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".heic": "image/heic",
}
# Types a browser can show in the page safely (with X-Content-Type-Options: nosniff).
INLINE_TYPES = {"application/pdf", "image/jpeg", "image/png", "image/webp", "text/plain; charset=utf-8"}


def file_sha256(fieldfile) -> tuple[str, int]:
    """SHA-256 hex digest and size of a file that is about to be saved (or any Django ``File``)."""
    digest, size = hashlib.sha256(), 0
    for chunk in fieldfile.chunks():
        digest.update(chunk)
        size += len(chunk)
    if hasattr(fieldfile, "seek"):
        fieldfile.seek(0)
    return digest.hexdigest(), size


class Document(models.Model):
    class Kind(models.TextChoices):
        TENANCY_AGREEMENT = "tenancy_agreement", "Tenancy agreement"
        HOUSE_RULES = "house_rules", "House rules"
        INVENTORY = "inventory", "Inventory"
        BER_CERTIFICATE = "ber_certificate", "BER certificate"
        RECEIPT = "receipt", "Receipt"
        NOTICE = "notice", "Notice"
        SIGNATURE_CERTIFICATE = "signature_certificate", "Signing certificate"
        OTHER = "other", "Other"

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="documents")
    # Scope: a tenant (member), everyone on a tenancy, everyone at a house, or the whole business.
    property = models.ForeignKey(Property, on_delete=models.CASCADE, null=True, blank=True, related_name="documents")
    tenancy = models.ForeignKey(Tenancy, on_delete=models.CASCADE, null=True, blank=True, related_name="documents")
    member = models.ForeignKey(
        TenancyMember, on_delete=models.CASCADE, null=True, blank=True, related_name="documents"
    )
    kind = models.CharField(max_length=30, choices=Kind.choices, default=Kind.OTHER)
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to="documents/%Y/%m/", max_length=255)
    original_filename = models.CharField(max_length=255, blank=True)
    size = models.PositiveBigIntegerField(default=0)
    sha256 = models.CharField("SHA-256 fingerprint", max_length=64, blank=True, editable=False)
    visible_to_tenants = models.BooleanField(
        default=False, help_text="Tenants it applies to can see and download it in their portal."
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["organisation", "kind"]),
            models.Index(fields=["organisation", "-created_at"]),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.file and not self.file._committed:
            # A new file: fingerprint it and store it under a random name (the original name is
            # kept for display only, so nothing personal or guessable ends up in the path).
            self.sha256, self.size = file_sha256(self.file)
            original = os.path.basename(self.file.name or "")
            if not self.original_filename:
                self.original_filename = original[:255]
            self.file.name = f"{uuid.uuid4().hex}{self.extension or '.bin'}"
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("documents:detail", args=[self.pk])

    @builtins.property  # the `property` field shadows the builtin here
    def download_url(self):
        return reverse("documents:download", args=[self.pk])

    @builtins.property
    def extension(self) -> str:
        ext = os.path.splitext(self.original_filename or self.file.name or "")[1].lower()
        return ext if ext in CONTENT_TYPES else ""

    @builtins.property
    def content_type(self) -> str:
        return CONTENT_TYPES.get(self.extension, "application/octet-stream")

    @builtins.property
    def can_preview(self) -> bool:
        return self.content_type in INLINE_TYPES

    @builtins.property
    def download_filename(self) -> str:
        return f"{slugify(self.title)[:80] or 'document'}{self.extension}"

    @builtins.property
    def file_label(self) -> str:
        """e.g. "PDF" or "Word document" for lists."""
        return {
            ".pdf": "PDF",
            ".doc": "Word document",
            ".docx": "Word document",
            ".odt": "Document",
            ".rtf": "Document",
            ".txt": "Text file",
            ".csv": "Spreadsheet",
            ".xls": "Spreadsheet",
            ".xlsx": "Spreadsheet",
            ".ods": "Spreadsheet",
        }.get(self.extension, "Image" if self.content_type.startswith("image/") else "File")

    @builtins.property
    def applies_to(self) -> str:
        if self.member_id:
            return self.member.tenant.full_name
        if self.tenancy_id:
            return str(self.tenancy)
        if self.property_id:
            return self.property.name
        return "Whole business"

    @builtins.property
    def audience(self) -> str:
        """Who can see it, in plain words."""
        if not self.visible_to_tenants:
            return "Only you and your team"
        if self.member_id:
            return f"{self.member.tenant.full_name} and you"
        if self.tenancy_id:
            return "Tenants on this tenancy"
        if self.property_id:
            return f"Everyone at {self.property.name}"
        return "All your tenants"


def _signing_token():
    return secrets.token_urlsafe(32)


class SignatureRequest(models.Model):
    """A document sent to the parties of a tenancy to sign electronically."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SENT = "sent", "Waiting for signatures"
        PARTIALLY_SIGNED = "partially_signed", "Partly signed"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    OPEN_STATUSES = (Status.SENT, Status.PARTIALLY_SIGNED)

    uid = models.UUIDField("reference", default=uuid.uuid4, unique=True, editable=False)
    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="signature_requests")
    tenancy = models.ForeignKey(Tenancy, on_delete=models.CASCADE, related_name="signature_requests")
    document = models.ForeignKey(Document, on_delete=models.RESTRICT, related_name="signature_requests")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    message = models.TextField(blank=True, help_text="Optional note included in the email to signers.")
    document_sha256 = models.CharField(
        "fingerprint when sent", max_length=64, blank=True, help_text="SHA-256 of the file when it was sent."
    )
    certificate = models.ForeignKey(
        Document, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(default=timezone.now)
    sent_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.document.title} · {self.tenancy}"

    def get_absolute_url(self):
        return reverse("documents:signature_detail", args=[self.pk])

    @property
    def is_open(self) -> bool:
        return self.status in self.OPEN_STATUSES

    @property
    def reference(self) -> str:
        return str(self.uid).upper()

    @property
    def status_badge(self) -> str:
        return {
            "draft": "draft",
            "sent": "pending",
            "partially_signed": "pending",
            "completed": "signed",
            "cancelled": "cancelled",
        }[self.status]


class SignatureParty(models.Model):
    """Someone asked to sign, with the evidence of how and when they did."""

    class Role(models.TextChoices):
        TENANT = "tenant", "Tenant"
        LANDLORD = "landlord", "Landlord"
        GUARANTOR = "guarantor", "Guarantor"

    class Status(models.TextChoices):
        PENDING = "pending", "Waiting"
        SIGNED = "signed", "Signed"
        DECLINED = "declined", "Declined"

    request = models.ForeignKey(SignatureRequest, on_delete=models.CASCADE, related_name="parties")
    member = models.ForeignKey(
        TenancyMember, on_delete=models.SET_NULL, null=True, blank=True, related_name="signature_parties"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.TENANT)
    description = models.CharField(max_length=200, blank=True, help_text='e.g. "Guarantor for Aoife Byrne"')
    token = models.CharField(max_length=64, unique=True, default=_signing_token, editable=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    sort_order = models.PositiveSmallIntegerField(default=0)
    # Delivery
    sent_count = models.PositiveIntegerField(default=0)
    last_sent_at = models.DateTimeField(null=True, blank=True)
    viewed_at = models.DateTimeField("first opened", null=True, blank=True)
    # Evidence
    signed_at = models.DateTimeField(null=True, blank=True)
    signed_name = models.CharField("name typed", max_length=200, blank=True)
    ip_address = models.GenericIPAddressField("IP address", null=True, blank=True)
    forwarded_for = models.CharField("forwarded for", max_length=255, blank=True)
    user_agent = models.TextField("browser", blank=True)
    consent_text = models.TextField(blank=True)
    document_sha256 = models.CharField("fingerprint signed", max_length=64, blank=True)
    declined_at = models.DateTimeField(null=True, blank=True)
    decline_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name_plural = "signature parties"

    def __str__(self):
        return f"{self.name} ({self.get_role_display()}) · {self.request}"

    @property
    def sign_path(self) -> str:
        return reverse("documents:sign", args=[self.token])

    @property
    def status_badge(self) -> str:
        return {"pending": "pending", "signed": "signed", "declined": "failed"}[self.status]


def _delete_file_after_commit(fieldfile):
    if fieldfile and fieldfile.name:
        storage, name = fieldfile.storage, fieldfile.name
        transaction.on_commit(lambda: storage.delete(name))


@receiver(post_delete, sender=Document)
def _document_deleted(sender, instance, **kwargs):
    _delete_file_after_commit(instance.file)
