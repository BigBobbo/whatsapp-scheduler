from django.db import models

from accounts.models import Organisation


class Property(models.Model):
    """A house (or apartment) the landlord lets, usually room by room."""

    class BER(models.TextChoices):
        A1 = "A1", "A1"
        A2 = "A2", "A2"
        A3 = "A3", "A3"
        B1 = "B1", "B1"
        B2 = "B2", "B2"
        B3 = "B3", "B3"
        C1 = "C1", "C1"
        C2 = "C2", "C2"
        C3 = "C3", "C3"
        D1 = "D1", "D1"
        D2 = "D2", "D2"
        E1 = "E1", "E1"
        E2 = "E2", "E2"
        F = "F", "F"
        G = "G", "G"
        EXEMPT = "EXEMPT", "Exempt"

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="properties")
    name = models.CharField(max_length=200, help_text='Short name used everywhere, e.g. "14 College Road"')
    address_line1 = models.CharField("address line 1", max_length=200)
    address_line2 = models.CharField("address line 2", max_length=200, blank=True)
    town = models.CharField(max_length=100)
    county = models.CharField(max_length=100, blank=True)
    eircode = models.CharField(max_length=8, blank=True)
    ber_rating = models.CharField("BER rating", max_length=6, choices=BER.choices, blank=True)
    ber_number = models.CharField("BER certificate number", max_length=20, blank=True)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "properties"

    def __str__(self):
        return self.name

    @property
    def full_address(self):
        parts = [self.address_line1, self.address_line2, self.town, self.county, self.eircode]
        return ", ".join(p for p in parts if p)


class Room(models.Model):
    """A lettable bedroom within a property."""

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="rooms")
    name = models.CharField(max_length=100, help_text='e.g. "Room 1" or "Front double"')
    description = models.CharField(max_length=255, blank=True)
    is_ensuite = models.BooleanField("en-suite", default=False)
    default_monthly_rent = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["property", "sort_order", "name"]
        constraints = [models.UniqueConstraint(fields=["property", "name"], name="unique_room_name_per_property")]

    def __str__(self):
        return f"{self.property.name} · {self.name}"
