"""Messaging: templates, outgoing messages (WhatsApp, email, SMS), reminder rules and replies.

Only the official WhatsApp Business Platform (Cloud API) is used. Unofficial WhatsApp Web
automation breaches WhatsApp's terms and gets numbers banned, so it is never implemented here.
"""

from datetime import time

from django.conf import settings
from django.core.validators import MaxValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from accounts.models import Organisation
from properties.models import Property
from tenancies.models import TenancyMember, Tenant


class Channel(models.TextChoices):
    WHATSAPP = "whatsapp", "WhatsApp"
    EMAIL = "email", "Email"
    SMS = "sms", "SMS"
    CONSOLE = "console", "Console (development)"


# Quick-reply buttons Lettings understands: payload -> button text (max 20 characters on WhatsApp).
QUICK_REPLIES = {
    "I_PAID": "I've paid",
    "REPORT_PROBLEM": "Report a problem",
}


class MessageTemplate(models.Model):
    """Reusable wording with {placeholders}. ``organisation`` is blank for built-in templates."""

    class Category(models.TextChoices):
        UTILITY = "utility", "Utility (service message)"
        MARKETING = "marketing", "Marketing"

    organisation = models.ForeignKey(
        Organisation,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="message_templates",
        help_text="Blank for built-in templates every landlord can use.",
    )
    key = models.SlugField(max_length=60, blank=True, help_text="Stable identifier for built-in templates.")
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.UTILITY)
    subject = models.CharField("email subject", max_length=200, blank=True)
    body = models.TextField(max_length=1024)
    whatsapp_template_name = models.CharField(
        "WhatsApp template name",
        max_length=512,
        blank=True,
        help_text="The name of the matching template approved by Meta, e.g. rent_due_soon. "
        "Leave blank if this wording hasn't been approved for WhatsApp.",
    )
    whatsapp_language = models.CharField(
        "WhatsApp language code", max_length=15, default="en_GB", help_text="As approved by Meta, e.g. en_GB or en."
    )
    whatsapp_parameters = models.CharField(
        "WhatsApp parameter order",
        max_length=300,
        blank=True,
        help_text="Placeholders in the order of {{1}}, {{2}}… in the approved template, separated by commas.",
    )
    whatsapp_buttons = models.CharField(
        "quick-reply buttons",
        max_length=100,
        blank=True,
        help_text="Button payloads in the order they appear in the approved template, e.g. I_PAID,REPORT_PROBLEM.",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["key"],
                condition=Q(organisation__isnull=True) & ~Q(key=""),
                name="unique_builtin_template_key",
            )
        ]

    def __str__(self):
        return self.name

    @property
    def is_builtin(self) -> bool:
        return self.organisation_id is None

    @property
    def has_whatsapp_template(self) -> bool:
        return bool(self.whatsapp_template_name)

    def parameter_names(self) -> list[str]:
        return [p.strip() for p in self.whatsapp_parameters.split(",") if p.strip()]

    def button_payloads(self) -> list[str]:
        return [b.strip() for b in self.whatsapp_buttons.split(",") if b.strip()]

    def button_labels(self) -> list[str]:
        return [QUICK_REPLIES.get(p, p) for p in self.button_payloads()]


class Campaign(models.Model):
    """One message fanned out to several tenants (e.g. a house message)."""

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="message_campaigns")
    name = models.CharField(max_length=200)
    audience = models.CharField(max_length=255, blank=True, help_text="Who it went to, in words.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class ReminderRule(models.Model):
    """An automatic message: before/after rent is due, weekly (bin day) or once."""

    class Kind(models.TextChoices):
        RENT_DUE_BEFORE = "rent_due_before", "Before rent is due"
        RENT_OVERDUE = "rent_overdue", "When rent is overdue"
        WEEKLY = "weekly", "Every week"
        ONE_OFF = "one_off", "Once, on a date"

    class ChannelPreference(models.TextChoices):
        PREFERRED = "preferred", "Each tenant's preferred channel"
        WHATSAPP = "whatsapp", "WhatsApp (email if they haven't opted in)"
        EMAIL = "email", "Email"

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    RENT_KINDS = (Kind.RENT_DUE_BEFORE, Kind.RENT_OVERDUE)

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="reminder_rules")
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.RENT_DUE_BEFORE)
    days_offset = models.PositiveSmallIntegerField(
        "days", default=3, validators=[MaxValueValidator(60)], help_text="Days before or after the due date."
    )
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices, null=True, blank=True)
    send_on = models.DateField("date", null=True, blank=True, help_text="For one-off messages.")
    send_time = models.TimeField(default=time(10, 0))
    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reminder_rules",
        help_text="Leave blank for every house.",
    )
    template = models.ForeignKey(MessageTemplate, on_delete=models.RESTRICT, related_name="rules")
    channel = models.CharField(max_length=20, choices=ChannelPreference.choices, default=ChannelPreference.PREFERRED)
    is_active = models.BooleanField("on", default=True)
    last_run_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["kind", "days_offset", "send_time", "id"]

    def __str__(self):
        from .services import describe_rule

        return describe_rule(self)

    # The "property" field shadows the builtin in this class body, so this is a plain method.
    def is_rent_rule(self) -> bool:
        return self.kind in self.RENT_KINDS


class InboundMessage(models.Model):
    """A message a tenant sent to the business WhatsApp number (from the webhook)."""

    class Intent(models.TextChoices):
        NONE = "", "Message"
        PAID = "paid", "Says they've paid"
        PROBLEM = "problem", "Reported a problem"
        STOP = "stop", "Opted out"
        START = "start", "Opted in"

    organisation = models.ForeignKey(
        Organisation, on_delete=models.CASCADE, null=True, blank=True, related_name="inbound_messages"
    )
    tenant = models.ForeignKey(
        Tenant, on_delete=models.SET_NULL, null=True, blank=True, related_name="inbound_messages"
    )
    channel = models.CharField(max_length=20, choices=Channel.choices, default=Channel.WHATSAPP)
    from_phone = models.CharField(max_length=32, blank=True, db_index=True, help_text="E.164, e.g. +353851234567")
    bsuid = models.CharField(
        "business-scoped user id", max_length=128, blank=True, db_index=True,
        help_text="WhatsApp's business-scoped user id, sent instead of the phone number for some users.",
    )
    profile_name = models.CharField(max_length=200, blank=True)
    wa_message_id = models.CharField("WhatsApp message id", max_length=128, unique=True)
    message_type = models.CharField(max_length=30, default="text")
    body = models.TextField(blank=True)
    button_payload = models.CharField(max_length=256, blank=True)
    context_message = models.ForeignKey(
        "Message",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inbound_replies",
        help_text="Our message the tenant replied to, if any.",
    )
    intent = models.CharField(max_length=20, choices=Intent.choices, blank=True, default=Intent.NONE)
    received_at = models.DateTimeField(default=timezone.now)
    handled = models.BooleanField(default=False)
    handled_at = models.DateTimeField(null=True, blank=True)
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at", "-id"]
        indexes = [
            models.Index(fields=["organisation", "received_at"]),
            models.Index(fields=["tenant", "received_at"]),
        ]

    def __str__(self):
        who = self.tenant or self.profile_name or self.from_phone or "Unknown sender"
        return f"From {who} at {self.received_at:%d %b %Y %H:%M}"


class Message(models.Model):
    """One message to one tenant on one channel, from scheduling to delivery."""

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"  # waits for scheduled_for; held during quiet hours
        QUEUED = "queued", "Queued"  # goes out at the next pass (send now, replies)
        SENT = "sent", "Sent"
        DELIVERED = "delivered", "Delivered"
        READ = "read", "Read"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    PENDING = (Status.SCHEDULED, Status.QUEUED)

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="messages")
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="messages")
    member = models.ForeignKey(
        TenancyMember, on_delete=models.SET_NULL, null=True, blank=True, related_name="messages"
    )
    channel = models.CharField(max_length=20, choices=Channel.choices, default=Channel.EMAIL)
    template = models.ForeignKey(
        MessageTemplate, on_delete=models.SET_NULL, null=True, blank=True, related_name="messages"
    )
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField()
    context = models.JSONField(default=dict, blank=True, help_text="Placeholder values used for this message.")
    recipient = models.CharField(max_length=254, blank=True, help_text="Phone number or email address used.")
    recipient_bsuid = models.CharField(max_length=128, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED, db_index=True)
    scheduled_for = models.DateTimeField(default=timezone.now, db_index=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    failed_at = models.DateTimeField(null=True, blank=True)
    provider_message_id = models.CharField(max_length=128, blank=True, db_index=True)
    error = models.TextField(blank=True)
    note = models.CharField(
        max_length=255, blank=True, help_text="Why this channel was used, or other context for the landlord."
    )
    attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True, help_text="Set while a worker is sending it.")
    campaign = models.ForeignKey(Campaign, on_delete=models.SET_NULL, null=True, blank=True, related_name="messages")
    rule = models.ForeignKey(
        ReminderRule, on_delete=models.SET_NULL, null=True, blank=True, related_name="messages"
    )
    charge = models.ForeignKey(
        "ledger.Charge", on_delete=models.SET_NULL, null=True, blank=True, related_name="reminder_messages"
    )
    in_reply_to = models.ForeignKey(
        InboundMessage, on_delete=models.SET_NULL, null=True, blank=True, related_name="replies"
    )
    fallback_for = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="fallbacks",
        help_text="The WhatsApp message this email replaced after it failed.",
    )
    dedupe_key = models.CharField(max_length=200, unique=True, null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["status", "scheduled_for"]),
            models.Index(fields=["organisation", "created_at"]),
            models.Index(fields=["channel", "recipient"]),
        ]

    def __str__(self):
        return f"{self.get_channel_display()} to {self.tenant} ({self.get_status_display().lower()})"

    @property
    def is_pending(self) -> bool:
        return self.status in self.PENDING

    @property
    def when(self):
        """The most relevant time to show in lists."""
        if self.is_pending:
            return self.scheduled_for
        return self.read_at or self.delivered_at or self.sent_at or self.failed_at or self.updated_at


class ConsentEvent(models.Model):
    """Audit trail of WhatsApp opt-ins and opt-outs (the Tenant row holds the current state)."""

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="consent_events")
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="consent_events")
    channel = models.CharField(max_length=20, choices=Channel.choices, default=Channel.WHATSAPP)
    opted_in = models.BooleanField()
    source = models.CharField(max_length=100)
    note = models.CharField(max_length=255, blank=True)
    wording = models.TextField(blank=True, help_text="The consent wording the tenant agreed to.")
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        state = "opted in to" if self.opted_in else "opted out of"
        return f"{self.tenant} {state} {self.get_channel_display()} ({self.source})"
