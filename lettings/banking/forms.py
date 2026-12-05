from django import forms

from tenancies.models import Tenancy, TenancyMember

from . import parsers
from .models import BankAccount
from .providers import aggregator_available

MAX_UPLOAD_BYTES = 2 * 1024 * 1024
ALLOWED_EXTENSIONS = (".csv", ".txt")


class BankAccountForm(forms.ModelForm):
    class Meta:
        model = BankAccount
        fields = ["name", "bank", "account_type", "iban_last4", "provider", "is_active"]

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        self.organisation = organisation
        self.fields["iban_last4"].widget.attrs.update({"maxlength": 4, "autocomplete": "off", "inputmode": "text"})
        self.fields["account_type"].required = False
        choices = [(BankAccount.Provider.UPLOAD, "Statement upload (CSV)")]
        if aggregator_available() or self.instance.provider == BankAccount.Provider.AGGREGATOR:
            choices.append((BankAccount.Provider.AGGREGATOR, "Open banking connection"))
        self.fields["provider"].choices = choices
        self.fields["provider"].label = "How transactions arrive"
        if len(choices) == 1:
            self.fields["provider"].help_text = "Bank feeds aren't set up on this installation yet (see Enable Banking in the README). Upload a CSV statement for now."

    def clean_account_type(self):
        return self.cleaned_data.get("account_type") or BankAccount.AccountType.PERSONAL

    def clean_iban_last4(self):
        return self.cleaned_data.get("iban_last4", "").replace(" ", "").upper()

    def clean_name(self):
        name = " ".join(self.cleaned_data.get("name", "").split())
        clash = BankAccount.objects.filter(organisation=self.organisation, name__iexact=name)
        if self.instance.pk:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError("You already have an account with this name.")
        return name


class UploadForm(forms.Form):
    account = forms.ModelChoiceField(queryset=BankAccount.objects.none(), empty_label=None, label="Bank account")
    file = forms.FileField(
        label="Statement file (CSV)",
        help_text="Up to 2 MB. We read money coming in and skip payments going out; the file itself isn't kept.",
    )
    format = forms.ChoiceField(
        choices=parsers.FORMAT_CHOICES,
        initial="auto",
        label="Type of file",
        help_text="Leave this on “work it out” unless we get it wrong.",
    )

    def __init__(self, *args, accounts, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["account"].queryset = accounts
        self.fields["file"].widget.attrs["accept"] = ".csv,text/csv,text/plain"

    def clean_file(self):
        upload = self.cleaned_data["file"]
        name = (upload.name or "").lower()
        if not name.endswith(ALLOWED_EXTENSIONS):
            raise forms.ValidationError("Upload a CSV file (ending in .csv). Most banks call it “Export to CSV”.")
        if upload.size > MAX_UPLOAD_BYTES:
            raise forms.ValidationError("That file is larger than 2 MB. Export a shorter date range and try again.")
        content = upload.read()
        if not content.strip():
            raise forms.ValidationError("That file is empty.")
        try:
            self.cleaned_data["text"] = parsers.decode(content)
        except parsers.StatementError as exc:
            raise forms.ValidationError(str(exc)) from exc
        return upload


NONE = ""


class ColumnMapForm(forms.Form):
    """Step 2 of an upload when we can't recognise the columns: which column is which."""

    date = forms.TypedChoiceField(label="Date", coerce=int, help_text="The date the money arrived (booking or posting date).")
    description = forms.TypedMultipleChoiceField(
        label="Description", coerce=int, widget=forms.CheckboxSelectMultiple,
        help_text="Tick every column with the payer's name or reference.",
    )
    credit = forms.TypedChoiceField(label="Money in", coerce=int, required=False, empty_value=None)
    debit = forms.TypedChoiceField(label="Money out", coerce=int, required=False, empty_value=None)
    amount = forms.TypedChoiceField(
        label="Single amount column", coerce=int, required=False, empty_value=None,
        help_text="Only if money in and out share one column (money out shown as negative).",
    )
    balance = forms.TypedChoiceField(label="Balance", coerce=int, required=False, empty_value=None)
    date_format = forms.ChoiceField(
        label="Date format", choices=parsers.DATE_FORMAT_CHOICES, initial="auto",
        help_text="We understand dd/mm/yyyy, yyyy-mm-dd and 05-Dec-2026 on our own.",
    )
    remember = forms.BooleanField(label="Remember these columns for this account", required=False, initial=True)

    def __init__(self, *args, headers, **kwargs):
        super().__init__(*args, **kwargs)
        columns = [(i, name) for i, name in enumerate(headers)]
        optional = [(NONE, "Not in this file")] + columns
        self.fields["date"].choices = [(NONE, "Choose a column")] + columns
        self.fields["description"].choices = columns
        for name in ("credit", "debit", "amount", "balance"):
            self.fields[name].choices = optional

    @classmethod
    def initial_from(cls, column_map: parsers.ColumnMap | None) -> dict:
        if column_map is None:
            return {"date_format": "auto", "remember": True}
        return {
            "date": column_map.date,
            "description": column_map.description,
            "credit": column_map.credit,
            "debit": column_map.debit,
            "amount": column_map.amount,
            "balance": column_map.balance,
            "date_format": column_map.date_format,
            "remember": True,
        }

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        column_map = parsers.ColumnMap(
            date=data.get("date"),
            description=list(data.get("description") or []),
            credit=data.get("credit"),
            debit=data.get("debit"),
            amount=data.get("amount"),
            balance=data.get("balance"),
            date_format=data.get("date_format") or "auto",
        )
        for problem in column_map.errors():
            self.add_error(None, problem)
        data["column_map"] = column_map
        return data


def member_label(member) -> str:
    room = f" ({member.room.name})" if member.room_id else ""
    return f"{member.tenant.full_name}{room} · {member.tenancy.academic_year or member.tenancy.start_date.year}"


def member_choices(organisation):
    """Tenants a credit can be assigned to, grouped by house, for <optgroup> selects."""
    members = (
        TenancyMember.objects.filter(tenancy__organisation=organisation)
        .exclude(tenancy__status__in=[Tenancy.Status.DRAFT, Tenancy.Status.CANCELLED])
        .select_related("tenant", "room", "tenancy", "tenancy__property")
        .order_by("tenancy__property__name", "-tenancy__start_date", "room__sort_order", "tenant__last_name", "id")
    )
    groups, index = [], {}
    for member in members:
        label = member.tenancy.property.name
        if label not in index:
            index[label] = []
            groups.append((label, index[label]))
        index[label].append((member.pk, member_label(member)))
    return groups


class AssignForm(forms.Form):
    member = forms.TypedChoiceField(label="Tenant", coerce=int)
    split_house = forms.BooleanField(
        label="This is rent for the whole house",
        required=False,
        help_text="Joint leases only: spread it across the housemates' oldest unpaid rent.",
    )
    record_new = forms.BooleanField(
        label="Record it as a new payment even if a matching one is already in the rent ledger",
        required=False,
    )

    def __init__(self, *args, organisation, choices=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.organisation = organisation
        self.fields["member"].choices = [("", "Choose a tenant")] + list(choices if choices is not None else member_choices(organisation))

    def clean_member(self):
        pk = self.cleaned_data["member"]
        member = (
            TenancyMember.objects.filter(pk=pk, tenancy__organisation=self.organisation)
            .select_related("tenant", "tenancy", "tenancy__property")
            .first()
        )
        if member is None:
            raise forms.ValidationError("Choose one of your tenants.")
        return member

    def clean(self):
        data = super().clean()
        member = data.get("member")
        if member is not None and data.get("split_house") and member.tenancy.kind != Tenancy.Kind.JOINT:
            self.add_error("split_house", "Only rent on a joint lease can be split across the house.")
        return data


class IgnoreForm(forms.Form):
    note = forms.CharField(label="Why (optional)", max_length=200, required=False)
