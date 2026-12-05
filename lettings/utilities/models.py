"""Utility bills for a house, each tenant's share of them, and meter readings.

A bill is entered as a draft, its split is previewed, and then it is *recharged*: each share
becomes a ``ledger.Charge`` (kind ``utility``) so it appears in the tenant's statement and is
paid like rent. Recharging is always at cost (CRU rules): shares can never add up to more than
the bill.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from accounts.models import Organisation
from core.utils import days_inclusive, today
from ledger.models import Charge
from properties.models import Property
from tenancies.models import TenancyMember

from .files import (
    random_upload_name,
    validate_document_content,
    validate_document_extension,
    validate_image_extension,
    validate_upload_size,
)

MONEY = {"max_digits": 10, "decimal_places": 2}


def bill_document_path(instance, filename):
    return random_upload_name("utilities", filename)


def reading_photo_path(instance, filename):
    return random_upload_name("utilities/readings", filename)


def format_period(start, end) -> str:
    """'1 Oct–30 Nov' (same year) or '1 Dec 2026–31 Jan 2027'."""
    if start.year == end.year:
        return f"{start.day} {start:%b}–{end.day} {end:%b}"
    return f"{start.day} {start:%b} {start.year}–{end.day} {end:%b} {end.year}"


class UtilityBill(models.Model):
    """A bill the landlord received for a house (electricity, broadband, bins...)."""

    class Kind(models.TextChoices):
        ELECTRICITY = "electricity", "Electricity"
        GAS = "gas", "Gas"
        BROADBAND = "broadband", "Broadband"
        BINS = "bins", "Bins"
        WATER = "water", "Water"
        TV_LICENCE = "tv_licence", "TV licence"
        OTHER = "other", "Other"

    class SplitMethod(models.TextChoices):
        EQUAL = "equal", "Split equally"
        BY_DAYS = "by_days", "By days each tenant lived there"
        CUSTOM = "custom", "Custom amounts"
        LANDLORD_PAYS = "landlord_pays", "Landlord pays (bills included)"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        RECHARGED = "recharged", "Recharged"
        CANCELLED = "cancelled", "Cancelled"

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="utility_bills")
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="utility_bills")
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.ELECTRICITY)
    supplier = models.CharField(max_length=100, blank=True, help_text='e.g. "Electric Ireland", "Pinergy", "Virgin Media"')
    account_number = models.CharField(max_length=50, blank=True)
    period_start = models.DateField("period from")
    period_end = models.DateField("period to")
    amount = models.DecimalField(**MONEY, help_text="The total on the bill, including VAT.")
    issued_on = models.DateField("bill date", null=True, blank=True)
    due_date = models.DateField(
        "due date for tenants", null=True, blank=True, help_text="When tenants' shares are due."
    )
    document = models.FileField(
        "copy of the bill",
        upload_to=bill_document_path,
        max_length=255,
        blank=True,
        validators=[validate_document_extension, validate_upload_size, validate_document_content],
        help_text="PDF or photo. Tenants can see the bill you recharge them for.",
    )
    notes = models.TextField(blank=True)
    split_method = models.CharField(
        "how to split it", max_length=20, choices=SplitMethod.choices, default=SplitMethod.EQUAL
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    recharged_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-period_end", "-id"]
        indexes = [models.Index(fields=["organisation", "property", "period_end"])]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="utility_bill_amount_positive"),
            models.CheckConstraint(
                condition=Q(period_end__gte=F("period_start")), name="utility_bill_period_in_order"
            ),
        ]

    def __str__(self):
        return f"{self.get_kind_display()} {format_period(self.period_start, self.period_end)} · {self.property.name}"

    # Note: the "property" field shadows the builtin inside this class body, so use methods here.
    def clean(self):
        errors = {}
        if self.period_start and self.period_end and self.period_end < self.period_start:
            errors["period_end"] = "The bill period can't end before it starts."
        if self.property_id and self.organisation_id and self.property.organisation_id != self.organisation_id:
            errors["property"] = "Choose one of your own properties."
        if self.split_method != self.SplitMethod.LANDLORD_PAYS and not self.due_date:
            errors["due_date"] = "Set when tenants' shares are due."
        if errors:
            raise ValidationError(errors)

    def period_label(self) -> str:
        return format_period(self.period_start, self.period_end)

    def period_days(self) -> int:
        return days_inclusive(self.period_start, self.period_end)

    def is_draft(self) -> bool:
        return self.status == self.Status.DRAFT

    def is_recharged(self) -> bool:
        return self.status == self.Status.RECHARGED

    def is_cancelled(self) -> bool:
        return self.status == self.Status.CANCELLED

    def landlord_pays(self) -> bool:
        return self.split_method == self.SplitMethod.LANDLORD_PAYS

    def badge_key(self) -> str:
        """Key for the {% badge %} tag (existing colours: pending=amber, done=green...)."""
        if self.status == self.Status.DRAFT:
            return "held" if self.landlord_pays() else "pending"
        return {"recharged": "done", "cancelled": "cancelled"}.get(self.status, "draft")

    def badge_label(self) -> str:
        if self.status == self.Status.DRAFT:
            return "Landlord pays" if self.landlord_pays() else "To recharge"
        return self.get_status_display()


class UtilityShare(models.Model):
    """One tenant's share of a bill. ``charge`` is set once the bill has been recharged."""

    bill = models.ForeignKey(UtilityBill, on_delete=models.CASCADE, related_name="shares")
    member = models.ForeignKey(TenancyMember, on_delete=models.CASCADE, related_name="utility_shares")
    amount = models.DecimalField(**MONEY)
    days = models.PositiveIntegerField(
        null=True, blank=True, help_text="Days this tenant lived in the house during the bill period."
    )
    charge = models.OneToOneField(
        Charge, on_delete=models.SET_NULL, null=True, blank=True, related_name="utility_share"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["bill", "member__room__sort_order", "member__tenant__last_name", "id"]
        constraints = [
            models.UniqueConstraint(fields=["bill", "member"], name="unique_utility_share_per_member"),
            models.CheckConstraint(condition=Q(amount__gte=0), name="utility_share_amount_not_negative"),
        ]

    def __str__(self):
        return f"{self.member.tenant.full_name}: €{self.amount} of {self.bill}"


class MeterReading(models.Model):
    """A meter reading for a house, ideally with a photo (useful at move-in and move-out)."""

    class Kind(models.TextChoices):
        ELECTRICITY = "electricity", "Electricity"
        GAS = "gas", "Gas"
        WATER = "water", "Water"

    UNITS = {"electricity": "kWh", "gas": "m³", "water": "m³"}

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="meter_readings")
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.ELECTRICITY)
    reading = models.DecimalField(max_digits=12, decimal_places=2)
    read_on = models.DateField("date read", default=today)
    photo = models.ImageField(
        upload_to=reading_photo_path,
        max_length=255,
        blank=True,
        validators=[validate_image_extension, validate_upload_size],
        help_text="A clear photo of the meter display.",
    )
    taken_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    notes = models.CharField(max_length=255, blank=True, help_text="e.g. Move-out reading, night rate register")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-read_on", "-id"]
        indexes = [models.Index(fields=["property", "kind", "read_on"])]
        constraints = [models.CheckConstraint(condition=Q(reading__gte=0), name="meter_reading_not_negative")]

    def __str__(self):
        return f"{self.get_kind_display()} {self.reading} on {self.read_on:%d %b %Y} · {self.property.name}"

    def unit(self) -> str:
        return self.UNITS.get(self.kind, "")
