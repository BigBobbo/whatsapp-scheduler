import re

from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory

from .models import Property, Room

# Eircode: routing key (letter + 2 digits, or D6W) and a 4-character unique identifier.
EIRCODE_CHARS = "0-9AC-FHKNPRTV-Y"
EIRCODE_PATTERN = re.compile(rf"^(?:[AC-FHKNPRTV-Y][0-9]{{2}}|D6W)[{EIRCODE_CHARS}]{{4}}$")


class PropertyForm(forms.ModelForm):
    class Meta:
        model = Property
        fields = [
            "name",
            "address_line1",
            "address_line2",
            "town",
            "county",
            "eircode",
            "ber_rating",
            "ber_number",
            "notes",
        ]
        labels = {"name": "Short name", "ber_number": "BER certificate number"}
        help_texts = {
            "name": 'Used everywhere in the app and in messages to tenants, e.g. "14 College Road".',
            "eircode": "e.g. T12 X7Y9",
            "ber_number": "From the BER certificate. Adverts and tenants are entitled to see the rating.",
        }
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, organisation, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)
        self.organisation = organisation
        self.fields["ber_rating"].choices = [("", "Not known yet"), *Property.BER.choices]
        self.fields["address_line1"].widget.attrs["autocomplete"] = "address-line1"
        self.fields["address_line2"].widget.attrs["autocomplete"] = "address-line2"
        self.fields["town"].widget.attrs["autocomplete"] = "address-level2"
        self.fields["county"].widget.attrs["autocomplete"] = "address-level1"
        self.fields["eircode"].widget.attrs.update({"autocomplete": "postal-code", "autocapitalize": "characters"})

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        clash = Property.objects.filter(organisation=self.organisation, name__iexact=name)
        if self.instance.pk:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError("You already have a property with this name.")
        return name

    def clean_eircode(self):
        value = re.sub(r"\s", "", self.cleaned_data.get("eircode") or "").upper()
        if not value:
            return ""
        if not EIRCODE_PATTERN.match(value):
            raise forms.ValidationError("Enter an Eircode like T12 X7Y9.")
        return f"{value[:3]} {value[3:]}"

    def clean_ber_number(self):
        return re.sub(r"\s", "", self.cleaned_data.get("ber_number") or "")


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ["name", "description", "is_ensuite", "default_monthly_rent"]
        labels = {
            "name": "Room name",
            "is_ensuite": "En-suite",
            "default_monthly_rent": "Default rent a month (€)",
        }
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Room 1"}),
            "description": forms.TextInput(attrs={"placeholder": "e.g. Front double"}),
            "default_monthly_rent": forms.NumberInput(attrs={"step": "0.01", "min": "0", "inputmode": "decimal"}),
        }

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)
        self.fields["description"].help_text = ""
        self.fields["name"].help_text = ""

    def clean_name(self):
        return " ".join(self.cleaned_data["name"].split())

    def clean_default_monthly_rent(self):
        rent = self.cleaned_data.get("default_monthly_rent")
        if rent is not None and rent < 0:
            raise forms.ValidationError("Rent can't be negative.")
        return rent

    def validate_constraints(self):
        # Room names are checked by the formset, across all of the property's rooms at once.
        pass


class BaseRoomFormSet(BaseInlineFormSet):
    """Rooms of a property: add, rename, reorder (ORDER) and remove (DELETE)."""

    @classmethod
    def get_ordering_widget(cls):
        return forms.NumberInput(attrs={"class": "order-input", "min": "1", "inputmode": "numeric"})

    def clean(self):
        if any(self.errors):
            return
        archived = {}
        if self.instance.pk:
            archived = {r.name.lower(): r for r in Room.objects.filter(property=self.instance, is_active=False)}
        seen = set()
        for form in self.forms:
            data = getattr(form, "cleaned_data", None)
            if not data or (self.can_delete and self._should_delete_form(form)):
                continue
            name = data.get("name")
            if not name:
                continue
            key = name.lower()
            if key in seen:
                form.add_error("name", "Two rooms can't have the same name.")
            elif key in archived and archived[key].pk != form.instance.pk:
                form.add_error(
                    "name", "An archived room already has this name. Restore it from the property page instead."
                )
            seen.add(key)
        super().clean()


def room_formset(extra=1):
    return inlineformset_factory(
        Property,
        Room,
        form=RoomForm,
        formset=BaseRoomFormSet,
        extra=extra,
        can_delete=True,
        can_delete_extra=False,
        can_order=True,
        max_num=40,
        validate_max=True,
    )
