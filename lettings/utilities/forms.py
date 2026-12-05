from decimal import Decimal

from django import forms
from django.urls import reverse

from core.utils import ZERO, format_eur, today
from properties.models import Property

from .files import ProtectedFileInput
from .models import MeterReading, UtilityBill
from .services import default_due_date

DATE_WIDGET = {"attrs": {"type": "date"}, "format": "%Y-%m-%d"}

# Fields that can't change once tenants have been charged (undo the recharge first).
LOCKED_WHEN_RECHARGED = [
    "property",
    "kind",
    "supplier",
    "period_start",
    "period_end",
    "amount",
    "due_date",
    "split_method",
]


class UtilityBillForm(forms.ModelForm):
    class Meta:
        model = UtilityBill
        fields = [
            "property",
            "kind",
            "supplier",
            "account_number",
            "period_start",
            "period_end",
            "amount",
            "issued_on",
            "due_date",
            "split_method",
            "document",
            "notes",
        ]
        widgets = {
            "period_start": forms.DateInput(**DATE_WIDGET),
            "period_end": forms.DateInput(**DATE_WIDGET),
            "issued_on": forms.DateInput(**DATE_WIDGET),
            "due_date": forms.DateInput(**DATE_WIDGET),
            "notes": forms.Textarea(attrs={"rows": 3}),
            "document": ProtectedFileInput(attrs={"accept": ".pdf,.jpg,.jpeg,.png,.webp"}),
            "amount": forms.NumberInput(attrs={"step": "0.01", "min": "0.01", "inputmode": "decimal"}),
        }
        help_texts = {
            "split_method": "Equal shares, shares by days in the house (fair when someone moved in or out "
            "mid-bill), amounts you choose, or not recharged at all.",
        }

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        properties = Property.objects.filter(organisation=organisation)
        if not (self.instance.pk and self.instance.property_id):
            properties = properties.filter(is_active=True)
        self.fields["property"].queryset = properties
        self.fields["property"].empty_label = None if properties.count() == 1 else "Choose a house"
        self.fields["amount"].min_value = Decimal("0.01")
        self.fields["amount"].label = "Bill total (€)"
        if not self.instance.pk and not self.is_bound:
            self.initial.setdefault("due_date", default_due_date())
            self.initial.setdefault("issued_on", today())
        if self.instance.pk:
            self.fields["document"].widget.download_url = reverse("utilities:bill_document", args=[self.instance.pk])
        if self.instance.pk and self.instance.status == UtilityBill.Status.RECHARGED:
            for name in LOCKED_WHEN_RECHARGED:
                self.fields[name].disabled = True
                self.fields[name].help_text = "Undo the recharge to change this."

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount is not None and amount <= 0:
            raise forms.ValidationError("Enter the bill total.")
        return amount


class CustomSplitForm(forms.Form):
    """One euro amount per tenant who lived in the house during the bill period."""

    def __init__(self, *args, bill, lines, **kwargs):
        super().__init__(*args, **kwargs)
        self.bill = bill
        self.lines = lines
        for line in lines:
            self.fields[self.field_name(line.member)] = forms.DecimalField(
                label=f"{line.member.tenant.full_name}'s share",
                min_value=ZERO,
                max_digits=10,
                decimal_places=2,
                initial=line.amount,
                widget=forms.NumberInput(attrs={"step": "0.01", "min": "0", "inputmode": "decimal"}),
            )

    @staticmethod
    def field_name(member) -> str:
        return f"share_{member.pk}"

    def rows(self):
        """(split line, bound field) pairs for rendering a table."""
        return [(line, self[self.field_name(line.member)]) for line in self.lines]

    def clean(self):
        cleaned = super().clean()
        if self.errors:
            return cleaned
        total = sum((cleaned.get(self.field_name(line.member)) or ZERO for line in self.lines), start=ZERO)
        if total > self.bill.amount:
            raise forms.ValidationError(
                f"These shares add up to {format_eur(total)}, more than the bill ({format_eur(self.bill.amount)}). "
                "You can only recharge utilities at cost (CRU rules)."
            )
        self.total = total
        return cleaned

    def shares(self):
        return [(line.member, self.cleaned_data[self.field_name(line.member)]) for line in self.lines]


class MeterReadingForm(forms.ModelForm):
    class Meta:
        model = MeterReading
        fields = ["property", "kind", "reading", "read_on", "photo", "notes"]
        widgets = {
            "read_on": forms.DateInput(**DATE_WIDGET),
            "reading": forms.NumberInput(attrs={"step": "0.01", "min": "0", "inputmode": "decimal"}),
            "photo": ProtectedFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        }
        labels = {"reading": "Meter reading"}

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        properties = Property.objects.filter(organisation=organisation, is_active=True)
        self.fields["property"].queryset = properties
        self.fields["property"].empty_label = None if properties.count() == 1 else "Choose a house"
        if not self.is_bound:
            self.initial.setdefault("read_on", today())

    def clean_read_on(self):
        read_on = self.cleaned_data["read_on"]
        if read_on and read_on > today():
            raise forms.ValidationError("A reading can't be in the future.")
        return read_on


class BillFilterForm(forms.Form):
    """GET filters on the utilities home page. Invalid values are simply ignored."""

    STATUS_CHOICES = [
        ("", "Any status"),
        ("draft", "To recharge"),
        ("recharged", "Recharged"),
        ("landlord_pays", "Landlord pays"),
        ("cancelled", "Cancelled"),
    ]  # keys must match utilities.services.BILL_FILTERS

    year = forms.ChoiceField(required=False, label="Academic year")
    property = forms.ModelChoiceField(queryset=Property.objects.none(), required=False, empty_label="All houses")
    status = forms.ChoiceField(choices=STATUS_CHOICES, required=False)

    def __init__(self, *args, organisation, years, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["property"].queryset = Property.objects.filter(organisation=organisation)
        self.fields["year"].choices = [(str(y), f"{y}/{str(y + 1)[-2:]}") for y in years] + [("all", "All years")]
