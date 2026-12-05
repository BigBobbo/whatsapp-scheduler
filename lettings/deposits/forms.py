from decimal import Decimal

from django import forms

from core.utils import format_eur, today
from ledger.models import Charge
from properties.models import Property
from tenancies.models import Tenancy

from . import services
from .models import DepositDeduction, DepositRecord

DATE_WIDGET = {"attrs": {"type": "date"}, "format": "%Y-%m-%d"}


class DeductionForm(forms.ModelForm):
    class Meta:
        model = DepositDeduction
        fields = ["reason", "amount", "evidence", "charge"]
        widgets = {
            "evidence": forms.FileInput(attrs={"accept": ".pdf,.jpg,.jpeg,.png,.webp"}),
            "amount": forms.NumberInput(attrs={"step": "0.01", "min": "0.01", "inputmode": "decimal"}),
        }
        labels = {"amount": "Amount (€)", "evidence": "Evidence (optional)"}

    def __init__(self, *args, member, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["amount"].min_value = Decimal("0.01")
        charges = services.deductible_charges(member)
        uncovered = {c.pk: c.uncovered for c in charges}
        field = self.fields["charge"]
        field.queryset = Charge.objects.filter(pk__in=list(uncovered)).order_by("due_date", "id")
        field.required = False
        field.empty_label = "No, it's for something else"
        field.label = "Does it cover an unpaid charge?"
        field.help_text = (
            "Choose rent arrears or an unpaid bill share and it will be marked as paid from the deposit "
            "when you record the return."
        )
        field.label_from_instance = lambda c: (
            f"{c.description}, due {c.due_date:%d %b %Y} ({format_eur(uncovered.get(c.pk, c.amount))} unpaid)"
        )
        if not charges:
            field.widget = forms.HiddenInput()


class ReturnForm(forms.Form):
    amount = forms.DecimalField(
        label="Amount returned (€)",
        min_value=Decimal("0"),
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0", "inputmode": "decimal"}),
    )
    returned_on = forms.DateField(label="Date returned", widget=forms.DateInput(**DATE_WIDGET))
    method = forms.ChoiceField(label="How it was returned", choices=DepositRecord.ReturnMethod.choices)

    def clean_returned_on(self):
        value = self.cleaned_data["returned_on"]
        if value > today():
            raise forms.ValidationError("The return date can't be in the future.")
        return value


class NotesForm(forms.ModelForm):
    class Meta:
        model = DepositRecord
        fields = ["notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}
        labels = {"notes": "Private notes"}


class RegisterFilterForm(forms.Form):
    STATUS_CHOICES = [("", "Any status")] + [(value, label) for value, label in DepositRecord.Status.choices]

    property = forms.ModelChoiceField(queryset=Property.objects.none(), required=False, empty_label="All houses")
    status = forms.ChoiceField(choices=STATUS_CHOICES, required=False)
    year = forms.ChoiceField(required=False, label="Academic year")

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["property"].queryset = Property.objects.filter(organisation=organisation)
        years = (
            Tenancy.objects.filter(organisation=organisation)
            .exclude(academic_year="")
            .order_by("-academic_year")
            .values_list("academic_year", flat=True)
            .distinct()
        )
        self.fields["year"].choices = [("", "All years")] + [(y, y) for y in years]
