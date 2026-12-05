import re
from datetime import date, timedelta
from decimal import Decimal

from django import forms
from django.db.models import Max, Min, Q
from django.utils.dateformat import format as date_format

from core.utils import add_months, today
from properties.models import Property
from tenancies.models import Tenancy, TenancyMember

from . import services
from .models import Charge, Payment

DATE_INPUT = {"type": "date"}
MONEY_ATTRS = {"inputmode": "decimal", "step": "0.01", "min": "0.01"}
MONTH_RE = re.compile(r"^\s*(\d{4})-(\d{1,2})\s*$")


def parse_month(value) -> date | None:
    """'2026-11' -> date(2026, 11, 1); anything else -> None."""
    match = MONTH_RE.match(str(value or ""))
    if not match:
        return None
    year, month = int(match.group(1)), int(match.group(2))
    if not (2000 <= year <= 2100 and 1 <= month <= 12):
        return None
    return date(year, month, 1)


def month_value(month: date) -> str:
    return f"{month:%Y-%m}"


def month_choices(first: date, last: date) -> list[tuple[str, str]]:
    choices = []
    month = first.replace(day=1)
    while month <= last:
        choices.append((month_value(month), f"{month:%B %Y}"))
        month = add_months(month, 1)
    return choices


def date_input(**attrs):
    return forms.DateInput(attrs={**DATE_INPUT, **attrs}, format="%Y-%m-%d")


def payable_members(organisation, include_pk=None):
    """Tenancy members a landlord would record a payment for: current, upcoming and recently
    ended tenancies (plus ``include_pk``, e.g. an old tenancy reached from its statement)."""
    recent = today() - timedelta(days=365)
    wanted = Q(
        tenancy__status__in=[Tenancy.Status.DRAFT, Tenancy.Status.AWAITING_SIGNATURE, Tenancy.Status.ACTIVE]
    ) | Q(tenancy__status=Tenancy.Status.ENDED, tenancy__end_date__gte=recent)
    if include_pk:
        wanted |= Q(pk=include_pk)
    return (
        TenancyMember.objects.filter(tenancy__organisation=organisation)
        .exclude(tenancy__status=Tenancy.Status.CANCELLED)
        .filter(wanted)
        .select_related("tenant", "room", "tenancy__property")
        .order_by("tenancy__property__name", "-tenancy__start_date", "room__sort_order", "tenant__last_name")
    )


def member_label(member: TenancyMember) -> str:
    parts = [member.tenant.full_name]
    if member.room_id:
        parts.append(member.room.name)
    tenancy = member.tenancy
    if tenancy.status != Tenancy.Status.ACTIVE:
        parts.append(f"{tenancy.academic_year or tenancy.start_date.year} ({tenancy.get_status_display().lower()})")
    return " · ".join(parts)


def grouped_member_choices(members) -> list:
    groups: dict[str, list] = {}
    for member in members:
        groups.setdefault(member.tenancy.property.name, []).append((member.pk, member_label(member)))
    return list(groups.items())


class PaymentForm(forms.Form):
    member = forms.TypedChoiceField(label="Tenant", coerce=int, choices=[])
    amount = forms.DecimalField(
        label="Amount (€)", max_digits=10, decimal_places=2, min_value=Decimal("0.01"),
        widget=forms.NumberInput(attrs=MONEY_ATTRS),
    )
    received_on = forms.DateField(label="Date received", widget=date_input())
    method = forms.ChoiceField(choices=Payment.Method.choices, initial=Payment.Method.BANK_TRANSFER)
    payer_name = forms.CharField(
        label="Paid by", max_length=140, required=False,
        help_text="Only if someone else paid, e.g. a parent. Shown on the receipt.",
    )
    reference = forms.CharField(
        max_length=140, required=False, help_text="Bank reference, cheque number or similar."
    )
    notes = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False)
    whole_house = forms.BooleanField(
        label="Paid for the whole house",
        required=False,
        help_text="Joint leases only. Shares this payment across every housemate's unpaid rent for the "
        "month below. Anything extra goes to this tenant's own charges.",
    )
    house_month = forms.ChoiceField(label="Rent month", required=False, choices=[])

    def __init__(self, *args, organisation, include_member=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.organisation = organisation
        members = list(payable_members(organisation, include_pk=include_member))
        self.members = {m.pk: m for m in members}
        self.fields["member"].choices = [("", "Choose a tenant…"), *grouped_member_choices(members)]
        self.has_joint = any(m.tenancy.kind == Tenancy.Kind.JOINT for m in members)
        self.fields["house_month"].choices = house_month_choices(organisation)
        if not self.is_bound:
            self.fields["house_month"].initial = month_value(today())

    def clean_member(self):
        member = self.members.get(self.cleaned_data["member"])
        if member is None:
            raise forms.ValidationError("Choose a tenant.")
        return member

    def clean_received_on(self):
        received_on = self.cleaned_data["received_on"]
        if received_on > today():
            raise forms.ValidationError("The date received can't be in the future.")
        return received_on

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("whole_house"):
            cleaned["house_month"] = None
            return cleaned
        member = cleaned.get("member")
        month = parse_month(cleaned.get("house_month"))
        cleaned["house_month"] = month
        if member is None:
            return cleaned
        if member.tenancy.kind != Tenancy.Kind.JOINT:
            self.add_error(
                "whole_house",
                f"{member.tenant.full_name} has their own room lease, so there's no whole-house rent to share.",
            )
        elif month is None:
            self.add_error("house_month", "Choose the month the rent is for.")
        elif not services.house_rent_charges(member.tenancy, month):
            self.add_error(
                "house_month",
                f"There's no unpaid rent for {month:%B %Y} at {member.tenancy.property.name}.",
            )
        return cleaned


def house_month_choices(organisation) -> list[tuple[str, str]]:
    """Months with rent on the organisation's joint leases, within a year either side of today."""
    now = today().replace(day=1)
    span = Charge.objects.filter(
        organisation=organisation, kind=Charge.Kind.RENT, tenancy__kind=Tenancy.Kind.JOINT
    ).aggregate(first=Min("due_date"), last=Max("due_date"))
    first = max(span["first"] or now, add_months(now, -12)).replace(day=1)
    last = min(span["last"] or now, add_months(now, 12)).replace(day=1)
    if first > now:
        first = now
    if last < now:
        last = now
    return month_choices(first, last)


class ChargeForm(forms.Form):
    KIND_CHOICES = [
        ("fee", "Fee"),
        ("other", "Other charge"),
        ("instalment", "Rent instalment"),
    ]
    KIND_MAP = {"fee": Charge.Kind.FEE, "other": Charge.Kind.OTHER, "instalment": Charge.Kind.RENT}

    kind = forms.ChoiceField(label="Type", choices=KIND_CHOICES, initial="fee")
    description = forms.CharField(
        max_length=200, help_text='The tenant sees this, e.g. "Replacement key" or "Rent instalment 2 of 2".'
    )
    amount = forms.DecimalField(
        label="Amount (€)", max_digits=10, decimal_places=2, min_value=Decimal("0.01"),
        widget=forms.NumberInput(attrs=MONEY_ATTRS),
    )
    due_date = forms.DateField(widget=date_input())

    def charge_kind(self):
        return self.KIND_MAP[self.cleaned_data["kind"]]


class WaiveForm(forms.Form):
    reason = forms.CharField(
        max_length=255,
        widget=forms.Textarea(attrs={"rows": 2}),
        help_text="Kept on the tenant's record, e.g. \"Agreed rent-free week while the boiler was broken\".",
    )


class PaymentFilterForm(forms.Form):
    q = forms.CharField(label="Search", required=False, max_length=100,
                        widget=forms.TextInput(attrs={"type": "search", "placeholder": "Name or reference"}))
    property = forms.ModelChoiceField(queryset=Property.objects.none(), required=False, empty_label="All properties")
    method = forms.ChoiceField(required=False, choices=[("", "Any method"), *Payment.Method.choices])
    date_from = forms.DateField(label="From", required=False, widget=date_input())
    date_to = forms.DateField(label="To", required=False, widget=date_input())
    member = forms.IntegerField(required=False, widget=forms.HiddenInput)
    unallocated = forms.BooleanField(label="Only with unallocated money", required=False)

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["property"].queryset = Property.objects.filter(organisation=organisation).order_by("name")

    def filter(self, queryset):
        if not self.is_valid():
            return queryset
        data = self.cleaned_data
        if data.get("q"):
            term = data["q"].strip()
            queryset = queryset.filter(
                Q(payer_name__icontains=term)
                | Q(reference__icontains=term)
                | Q(member__tenant__first_name__icontains=term)
                | Q(member__tenant__last_name__icontains=term)
                | Q(member__payment_reference__iexact=term)
            )
        if data.get("property"):
            queryset = queryset.filter(
                Q(tenancy__property=data["property"]) | Q(member__tenancy__property=data["property"])
            )
        if data.get("method"):
            queryset = queryset.filter(method=data["method"])
        if data.get("date_from"):
            queryset = queryset.filter(received_on__gte=data["date_from"])
        if data.get("date_to"):
            queryset = queryset.filter(received_on__lte=data["date_to"])
        if data.get("member"):
            queryset = queryset.filter(member_id=data["member"])
        if data.get("unallocated"):
            queryset = queryset.filter(unallocated_total__gte=Decimal("0.01"))
        return queryset


class InstalmentModeForm(forms.Form):
    MODE_CHOICES = [
        (services.INSTALMENT_PERCENT, "Percentage of each tenant's total rent"),
        (services.INSTALMENT_AMOUNT, "Euro amounts for the whole agreement (shared by rent share)"),
    ]
    mode = forms.ChoiceField(label="Instalments are", choices=MODE_CHOICES, widget=forms.RadioSelect)


class InstalmentRowForm(forms.Form):
    due_date = forms.DateField(label="Due date", widget=date_input())
    value = forms.DecimalField(
        label="Percentage or amount", max_digits=10, decimal_places=2, min_value=Decimal("0.01"),
        widget=forms.NumberInput(attrs={"inputmode": "decimal", "step": "0.01", "min": "0.01"}),
    )


MAX_INSTALMENTS = 12


def instalment_formset_class(extra: int):
    return forms.formset_factory(
        InstalmentRowForm, extra=extra, min_num=0, max_num=MAX_INSTALMENTS, validate_max=True
    )


def suggested_instalments(tenancy: Tenancy, count: int) -> list[dict]:
    """Evenly spaced due dates from the tenancy start, with percentages adding up to 100."""
    months = max((tenancy.end_date.year - tenancy.start_date.year) * 12
                 + tenancy.end_date.month - tenancy.start_date.month + 1, 1)
    base = (Decimal(100) / count).quantize(Decimal("0.01"))
    rows = []
    for index in range(count):
        due = add_months(tenancy.start_date, round(index * months / count))
        value = base if index < count - 1 else Decimal(100) - base * (count - 1)
        rows.append({"due_date": due, "value": value})
    return rows


def describe_date(value: date) -> str:
    return date_format(value, "j M Y")
