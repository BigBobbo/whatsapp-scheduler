"""Maintenance: problems reported in a house, their photos and a timeline of updates.

Who sees what is decided in ``services.py`` (``requests_for_member`` for tenants); internal notes
(``MaintenanceUpdate.is_internal``) are for the landlord only and never reach the tenant portal.
"""

import builtins
import os
import uuid

from django.conf import settings
from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone
from django.utils.timesince import timesince

from accounts.models import Organisation
from properties.models import Property, Room
from tenancies.models import Tenant


class MaintenanceRequest(models.Model):
    class Category(models.TextChoices):
        PLUMBING = "plumbing", "Plumbing and water"
        ELECTRICAL = "electrical", "Electrical"
        HEATING = "heating", "Heating and hot water"
        APPLIANCE = "appliance", "Appliance"
        DAMP_MOULD = "damp_mould", "Damp or mould"
        PESTS = "pests", "Pests"
        SECURITY = "security", "Security (locks, doors, windows)"
        INTERNET = "internet", "Internet and Wi-Fi"
        OTHER = "other", "Something else"

    class Priority(models.TextChoices):
        URGENT = "urgent", "Urgent"
        HIGH = "high", "High"
        NORMAL = "normal", "Normal"
        LOW = "low", "Low"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In progress"
        WAITING = "waiting", "Waiting"  # on parts, a contractor or the tenant
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    class UrgentIssue(models.TextChoices):
        """Problems that make a home unsafe or unfit to live in and need a same-day response."""

        NO_HEAT = "no_heat", "No heating or hot water"
        NO_WATER = "no_water", "No water"
        NO_POWER = "no_power", "No electricity"
        LEAK = "leak", "Leak or flooding"
        SECURITY = "security", "Can't lock a door or window"
        GAS = "gas", "Smell of gas or a carbon monoxide alarm"

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="maintenance_requests")
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="maintenance_requests")
    room = models.ForeignKey(
        Room, on_delete=models.SET_NULL, null=True, blank=True, related_name="maintenance_requests"
    )
    reported_by_tenant = models.ForeignKey(
        Tenant, on_delete=models.SET_NULL, null=True, blank=True, related_name="maintenance_requests"
    )
    reported_by_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    urgent_issue = models.CharField(
        "emergency",
        max_length=20,
        choices=UrgentIssue.choices,
        blank=True,
        help_text="Set when the problem leaves the house without heat, water, power or security.",
    )
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.NORMAL)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    assigned_to = models.CharField(
        max_length=200, blank=True, help_text="Contractor name and phone, e.g. “Murphy Plumbing, 087 555 0123”."
    )
    access_permission = models.BooleanField(
        default=False, help_text="The tenant is happy for a contractor to go in when nobody is home."
    )
    shared_with_house = models.BooleanField(
        default=True,
        help_text="Everyone living in the house can see this request and its public updates in their portal.",
    )
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["organisation", "status"]),
            models.Index(fields=["property", "status"]),
        ]

    def __str__(self):
        return f"{self.title} · {self.property.name}"

    def get_absolute_url(self):
        return reverse("maintenance:detail", args=[self.pk])

    @builtins.property  # the `property` field shadows the builtin here
    def is_active(self) -> bool:
        return self.status in ACTIVE_STATUSES

    @builtins.property
    def is_urgent(self) -> bool:
        """Urgent priority, or an emergency (no heat, water, power, a leak, gas or security)."""
        return self.priority == self.Priority.URGENT or bool(self.urgent_issue)

    @builtins.property
    def flag_reason(self) -> str:
        """Short reason shown next to the urgent flag, e.g. "No heating or hot water"."""
        if self.urgent_issue:
            return self.get_urgent_issue_display()
        if self.category == self.Category.SECURITY:
            return "Security"
        return ""

    @builtins.property
    def flag_label(self) -> str:
        """Badge text for the urgent flag: the emergency, unless the title already says it."""
        reason = self.flag_reason or "Urgent"
        return "Emergency" if reason.casefold() == self.title.casefold() else reason

    @builtins.property
    def age(self) -> str:
        """How long ago it was reported, in one unit: "20 hours", "5 days"."""
        return timesince(self.created_at, depth=1)

    @builtins.property
    def reporter_name(self) -> str:
        if self.reported_by_tenant_id:
            return self.reported_by_tenant.full_name
        if self.reported_by_user_id:
            return str(self.reported_by_user)
        return ""

    @builtins.property
    def location(self) -> str:
        return f"{self.property.name} · {self.room.name}" if self.room_id else self.property.name

    @builtins.property
    def status_badge(self) -> str:
        """Key for the ``{% badge %}`` tag (pair it with ``get_status_display``)."""
        return {"waiting": "held", "closed": "ended"}.get(self.status, self.status)

    @builtins.property
    def priority_badge(self) -> str:
        return {"urgent": "urgent", "high": "due", "normal": "held", "low": "draft"}[self.priority]


ACTIVE_STATUSES = (
    MaintenanceRequest.Status.OPEN,
    MaintenanceRequest.Status.IN_PROGRESS,
    MaintenanceRequest.Status.WAITING,
)
DONE_STATUSES = (MaintenanceRequest.Status.RESOLVED, MaintenanceRequest.Status.CLOSED)


class MaintenancePhoto(models.Model):
    """A photo of the problem. Re-encoded as JPEG on upload (see ``services.prepare_photo``), which
    also removes location data. Served only through ``maintenance:photo``, which checks access."""

    request = models.ForeignKey(MaintenanceRequest, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="maintenance/%Y/%m/", width_field="width", height_field="height")
    width = models.PositiveIntegerField(null=True, blank=True, editable=False)
    height = models.PositiveIntegerField(null=True, blank=True, editable=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"Photo {self.pk} of {self.request}"

    def save(self, *args, **kwargs):
        if self.image and not self.image._committed:
            # Random file names: nothing personal in the path and nothing guessable.
            ext = os.path.splitext(self.image.name or "")[1].lower() or ".jpg"
            self.image.name = f"{uuid.uuid4().hex}{ext}"
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("maintenance:photo", args=[self.pk])


class MaintenanceUpdate(models.Model):
    """One entry on a request's timeline: a message, a status change or an internal note."""

    request = models.ForeignKey(MaintenanceRequest, on_delete=models.CASCADE, related_name="updates")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    author_name = models.CharField(max_length=200, blank=True)
    is_from_tenant = models.BooleanField(default=False)
    body = models.TextField(blank=True)
    is_internal = models.BooleanField(
        "internal note", default=False, help_text="Only you and your team can see internal notes."
    )
    status_change = models.CharField(
        max_length=20, choices=MaintenanceRequest.Status.choices, blank=True, help_text="The new status, if it changed."
    )
    previous_status = models.CharField(max_length=20, choices=MaintenanceRequest.Status.choices, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"Update on {self.request} at {self.created_at:%d %b %Y %H:%M}"


def _delete_file_after_commit(fieldfile):
    """Remove a stored file once the row that pointed at it is gone for good."""
    if fieldfile and fieldfile.name:
        storage, name = fieldfile.storage, fieldfile.name
        transaction.on_commit(lambda: storage.delete(name))


@receiver(post_delete, sender=MaintenancePhoto)
def _photo_deleted(sender, instance, **kwargs):
    _delete_file_after_commit(instance.image)
