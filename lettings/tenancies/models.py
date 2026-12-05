import secrets
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from accounts.models import Organisation
from core.utils import generate_reference
from properties.models import Property, Room

MONEY = {"max_digits": 10, "decimal_places": 2}


class Tenant(models.Model):
    """A person renting from the landlord. Gets a portal login when they accept an invitation."""

    class Channel(models.TextChoices):
        WHATSAPP = "whatsapp", "WhatsApp"
        EMAIL = "email", "Email"
        SMS = "sms", "SMS"

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="tenants")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tenant_profiles",
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True, help_text="Mobile in international format, e.g. +353851234567")
    college = models.CharField(max_length=150, blank=True)
    course = models.CharField(max_length=150, blank=True)
    student_number = models.CharField(max_length=50, blank=True)
    emergency_contact_name = models.CharField(max_length=150, blank=True)
    emergency_contact_phone = models.CharField(max_length=32, blank=True)
    preferred_channel = models.CharField(max_length=20, choices=Channel.choices, default=Channel.EMAIL)
    # Consent records for business-initiated messages (WhatsApp requires an explicit opt-in).
    whatsapp_opt_in = models.BooleanField(default=False)
    whatsapp_opt_in_at = models.DateTimeField(null=True, blank=True)
    whatsapp_opt_in_source = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class Guarantor(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="guarantors")
    name = models.CharField(max_length=150)
    relationship = models.CharField(max_length=100, blank=True, help_text="e.g. Parent")
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} (for {self.tenant})"


class Tenancy(models.Model):
    """A letting agreement for a property: one joint lease for the house, or one room."""

    class Kind(models.TextChoices):
        JOINT = "joint", "Joint lease (whole house)"
        INDIVIDUAL = "individual", "Individual room lease"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        AWAITING_SIGNATURE = "awaiting_signature", "Awaiting signature"
        ACTIVE = "active", "Active"
        ENDED = "ended", "Ended"
        CANCELLED = "cancelled", "Cancelled"

    class Frequency(models.TextChoices):
        MONTHLY = "monthly", "Monthly"
        WEEKLY = "weekly", "Weekly"
        CUSTOM = "custom", "Custom instalments"

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="tenancies")
    property = models.ForeignKey(Property, on_delete=models.PROTECT, related_name="tenancies")
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.JOINT)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    academic_year = models.CharField(max_length=9, blank=True, help_text='e.g. "2026/27"')
    start_date = models.DateField()
    end_date = models.DateField()
    rent_frequency = models.CharField(max_length=20, choices=Frequency.choices, default=Frequency.MONTHLY)
    rent_amount = models.DecimalField(
        **MONEY, help_text="Total rent per period under this agreement (the sum of the tenants' shares)."
    )
    deposit_amount = models.DecimalField(**MONEY, default=0, help_text="Total deposit under this agreement.")
    prorate_final_period = models.BooleanField(
        default=True, help_text="Charge a shorter final period pro rata instead of a full period."
    )
    rtb_registration_number = models.CharField("RTB registration number", max_length=50, blank=True)
    rtb_registered_on = models.DateField("RTB registered on", null=True, blank=True)
    signed_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-start_date", "property__name"]
        verbose_name_plural = "tenancies"

    def __str__(self):
        label = self.academic_year or f"{self.start_date:%d %b %Y}–{self.end_date:%d %b %Y}"
        return f"{self.property.name} · {label}"

    def clean(self):
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValidationError({"end_date": "The end date must be after the start date."})
        if self.property_id and self.organisation_id and self.property.organisation_id != self.organisation_id:
            raise ValidationError({"property": "This property belongs to another organisation."})

    def is_current(self, on=None):
        on = on or timezone.localdate()
        return self.status == self.Status.ACTIVE and self.start_date <= on <= self.end_date

    # Note: the "property" field shadows the builtin inside this class body, so use methods here.
    def shares_total(self):
        return sum((m.rent_share for m in self.members.all()), start=0)


def _unique_payment_reference():
    for _ in range(20):
        ref = generate_reference()
        if not TenancyMember.objects.filter(payment_reference=ref).exists():
            return ref
    raise RuntimeError("Could not generate a unique payment reference")


class TenancyMember(models.Model):
    """A tenant on a tenancy, with the room they occupy and their share of rent and deposit."""

    tenancy = models.ForeignKey(Tenancy, on_delete=models.CASCADE, related_name="members")
    tenant = models.ForeignKey(Tenant, on_delete=models.PROTECT, related_name="tenancy_memberships")
    room = models.ForeignKey(Room, on_delete=models.SET_NULL, null=True, blank=True, related_name="tenancy_members")
    rent_share = models.DecimalField(**MONEY, help_text="This tenant's rent per period.")
    deposit_share = models.DecimalField(**MONEY, default=0)
    is_lead = models.BooleanField("lead tenant", default=False)
    move_in_date = models.DateField(null=True, blank=True, help_text="Leave blank if same as the tenancy start.")
    move_out_date = models.DateField(null=True, blank=True, help_text="Leave blank if same as the tenancy end.")
    payment_reference = models.CharField(
        max_length=16,
        unique=True,
        blank=True,
        help_text="Quoted by the tenant on every bank transfer so payments match automatically.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["tenancy", "room__sort_order", "tenant__last_name"]
        constraints = [models.UniqueConstraint(fields=["tenancy", "tenant"], name="unique_tenant_per_tenancy")]

    def __str__(self):
        room = f" ({self.room.name})" if self.room_id else ""
        return f"{self.tenant.full_name}{room} · {self.tenancy}"

    def save(self, *args, **kwargs):
        if not self.payment_reference:
            self.payment_reference = _unique_payment_reference()
        super().save(*args, **kwargs)

    @property
    def start_date(self):
        return self.move_in_date or self.tenancy.start_date

    @property
    def end_date(self):
        return self.move_out_date or self.tenancy.end_date


def _invitation_token():
    return secrets.token_urlsafe(32)


def _invitation_expiry():
    return timezone.now() + timedelta(days=14)


class TenantInvitation(models.Model):
    """A one-time link that lets a tenant create their portal login."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="invitations")
    email = models.EmailField()
    token = models.CharField(max_length=64, unique=True, default=_invitation_token)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=_invitation_expiry)
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Invitation for {self.tenant} <{self.email}>"

    @property
    def is_valid(self):
        return self.accepted_at is None and self.expires_at > timezone.now()
