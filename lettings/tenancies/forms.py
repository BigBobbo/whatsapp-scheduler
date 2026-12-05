"""Forms for tenants, tenancies and portal invitations.

Rules that span several forms (the one-page "new tenancy" form, editing a draft) live in the
``TenancySetup`` and ``TenancyEdit`` wrappers. Saving goes through ``tenancies.services``.
"""

from datetime import timedelta
from decimal import Decimal

from django import forms
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.db.models import Q
from django.forms import BaseFormSet, formset_factory, inlineformset_factory, modelformset_factory
from django.utils import timezone

from accounts.models import User
from core.utils import academic_year_label, format_eur, money, today
from properties.models import Property, Room

from . import services
from .models import Guarantor, Tenancy, TenancyMember, Tenant

ZERO = Decimal("0.00")
MONEY_ATTRS = {"step": "0.01", "min": "0", "inputmode": "decimal"}


def date_widget():
    return forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


def money_field(label, *, required=False, minimum=ZERO, **kwargs):
    return forms.DecimalField(
        label=label,
        required=required,
        max_digits=10,
        decimal_places=2,
        min_value=minimum,
        widget=forms.NumberInput(attrs=MONEY_ATTRS),
        **kwargs,
    )


class NoColonMixin:
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)


def clean_phone_value(value):
    phone = services.normalise_phone(value)
    if phone and not services.PHONE_PATTERN.match(phone):
        raise forms.ValidationError("Enter a mobile number like 085 123 4567 or +44 7700 900123.")
    return phone


def email_clash(organisation, email, exclude_pk=None):
    """Another tenant of the organisation with this email, if any."""
    if not email:
        return None
    qs = Tenant.objects.filter(organisation=organisation, email__iexact=email)
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    return qs.first()


def tenant_label(tenant):
    return f"{tenant.full_name} · {tenant.email}" if tenant.email else tenant.full_name


# --- Tenants -----------------------------------------------------------------------------------


class TenantForm(NoColonMixin, forms.ModelForm):
    class Meta:
        model = Tenant
        fields = [
            "first_name",
            "last_name",
            "email",
            "phone",
            "college",
            "course",
            "student_number",
            "preferred_channel",
            "whatsapp_opt_in",
            "whatsapp_opt_in_source",
            "emergency_contact_name",
            "emergency_contact_phone",
            "notes",
        ]
        labels = {
            "phone": "Mobile",
            "college": "College",
            "preferred_channel": "Preferred way to contact them",
            "whatsapp_opt_in": "They've agreed to get WhatsApp messages from you",
            "whatsapp_opt_in_source": "How they agreed",
            "emergency_contact_phone": "Emergency contact number",
        }
        help_texts = {
            "email": "Also their login for the tenant portal.",
            "phone": "Irish numbers like 085 123 4567 are saved in international format, ready for WhatsApp.",
            "whatsapp_opt_in": "WhatsApp only allows business messages to people who have opted in.",
            "whatsapp_opt_in_source": "e.g. Ticked the box on the lease, or replied YES on WhatsApp.",
        }
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
            "email": forms.EmailInput(attrs={"autocomplete": "off"}),
            "phone": forms.TextInput(attrs={"type": "tel", "autocomplete": "off"}),
            "emergency_contact_phone": forms.TextInput(attrs={"type": "tel", "autocomplete": "off"}),
        }

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        self.organisation = organisation
        self._was_opted_in = bool(self.instance.pk and self.instance.whatsapp_opt_in)
        if self.instance.pk and self.instance.user_id:
            self.fields["email"].help_text = "Changing this doesn't change their portal login."

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        other = email_clash(self.organisation, email, exclude_pk=self.instance.pk)
        if other:
            raise forms.ValidationError(f"{other.full_name} already has this email address.")
        return email

    def clean_phone(self):
        return clean_phone_value(self.cleaned_data.get("phone"))

    def clean_emergency_contact_phone(self):
        return clean_phone_value(self.cleaned_data.get("emergency_contact_phone"))

    def clean(self):
        data = super().clean()
        channel = data.get("preferred_channel")
        has_phone = bool(data.get("phone")) or "phone" in self.errors
        if channel in (Tenant.Channel.WHATSAPP, Tenant.Channel.SMS) and not has_phone:
            self.add_error("phone", "Add a mobile number to contact them by WhatsApp or SMS.")
        elif data.get("whatsapp_opt_in") and not has_phone:
            self.add_error("phone", "Add the mobile number they agreed to get WhatsApp messages on.")
        if channel == Tenant.Channel.EMAIL and not data.get("email") and "email" not in self.errors:
            self.add_error("email", "Add an email address to contact them by email.")
        return data

    def save(self, commit=True):
        tenant = super().save(commit=False)
        if tenant.whatsapp_opt_in:
            if not self._was_opted_in or tenant.whatsapp_opt_in_at is None:
                tenant.whatsapp_opt_in_at = timezone.now()
            tenant.whatsapp_opt_in_source = tenant.whatsapp_opt_in_source.strip() or "Recorded by the landlord"
        else:
            tenant.whatsapp_opt_in_at = None
            tenant.whatsapp_opt_in_source = ""
        if commit:
            tenant.save()
        return tenant


class GuarantorForm(NoColonMixin, forms.ModelForm):
    class Meta:
        model = Guarantor
        fields = ["name", "relationship", "email", "phone", "address"]
        widgets = {
            "address": forms.Textarea(attrs={"rows": 2}),
            "phone": forms.TextInput(attrs={"type": "tel"}),
        }

    def clean_phone(self):
        return clean_phone_value(self.cleaned_data.get("phone"))


GuarantorFormSet = inlineformset_factory(
    Tenant,
    Guarantor,
    form=GuarantorForm,
    extra=1,
    can_delete=True,
    can_delete_extra=False,
    max_num=5,
    validate_max=True,
)


class TenantSearchForm(forms.Form):
    q = forms.CharField(required=False, label="Search tenants", max_length=100)


# --- Choosing or quick-adding a tenant -----------------------------------------------------------


class RoomSelect(forms.Select):
    """Room dropdown whose options carry their property and default rent, for the page script."""

    def __init__(self, *args, room_meta=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.room_meta = room_meta or {}

    def create_option(self, name, value, *args, **kwargs):
        option = super().create_option(name, value, *args, **kwargs)
        meta = self.room_meta.get(str(getattr(value, "value", value)))
        if meta:
            option["attrs"].update(meta)
        return option


def room_meta(rooms):
    return {
        str(room.pk): {
            "data-property": str(room.property_id),
            "data-rent": "" if room.default_monthly_rent is None else str(room.default_monthly_rent),
        }
        for room in rooms
    }


class NewcomerForm(NoColonMixin, forms.Form):
    """Pick an existing tenant or type a new one's details, plus the room they'll have.

    Subclasses call ``setup_newcomer_fields`` in ``__init__`` and ``clean_newcomer`` in ``clean``.
    """

    tenant = forms.ModelChoiceField(
        queryset=Tenant.objects.none(),
        required=False,
        label="Existing tenant",
        empty_label="New tenant (enter their details)",
    )
    first_name = forms.CharField(required=False, max_length=100, label="First name")
    last_name = forms.CharField(required=False, max_length=100, label="Last name")
    email = forms.EmailField(required=False, label="Email")
    phone = forms.CharField(
        required=False, max_length=32, label="Mobile", widget=forms.TextInput(attrs={"type": "tel"})
    )
    room = forms.ModelChoiceField(queryset=Room.objects.none(), required=False, empty_label="No room yet")

    def setup_newcomer_fields(self, organisation, rooms, exclude_tenants=None, show_property=False):
        self.organisation = organisation
        tenants = Tenant.objects.filter(organisation=organisation).order_by("last_name", "first_name")
        if exclude_tenants is not None:
            tenants = tenants.exclude(pk__in=exclude_tenants)
        self.fields["tenant"].queryset = tenants
        self.fields["tenant"].label_from_instance = tenant_label
        rooms = list(rooms)
        room_field = self.fields["room"]
        room_field.widget = RoomSelect(room_meta=room_meta(rooms))
        room_field.queryset = (
            Room.objects.filter(pk__in=[r.pk for r in rooms])
            .select_related("property")
            .order_by("property__name", "sort_order", "name")
        )
        if show_property:
            room_field.label_from_instance = lambda room: f"{room.name} ({room.property.name})"
        else:
            room_field.label_from_instance = lambda room: room.name

    def clean_phone(self):
        return clean_phone_value(self.cleaned_data.get("phone"))

    def clean_email(self):
        return (self.cleaned_data.get("email") or "").strip().lower()

    def has_new_details(self):
        data = getattr(self, "cleaned_data", None) or {}
        return any((data.get(f) or "").strip() for f in ("first_name", "last_name", "email", "phone"))

    def clean_newcomer(self, required=True):
        """Check "existing tenant" against "new tenant". Returns True if someone was given."""
        data = self.cleaned_data
        if data.get("tenant") and self.has_new_details():
            raise forms.ValidationError("Choose an existing tenant or enter a new tenant's details, not both.")
        if data.get("tenant"):
            return True
        if not self.has_new_details():
            if required and "tenant" not in self.errors:
                self.add_error("tenant", "Choose a tenant, or enter a new tenant's name.")
            return False
        if not (data.get("first_name") or "").strip():
            self.add_error("first_name", "Enter their first name.")
        if not (data.get("last_name") or "").strip():
            self.add_error("last_name", "Enter their last name.")
        other = email_clash(self.organisation, data.get("email"))
        if other:
            self.add_error("email", f"{other.full_name} already has this email. Choose them from the list instead.")
        return True

    def new_tenant_details(self):
        data = self.cleaned_data
        return {
            "first_name": data["first_name"].strip(),
            "last_name": data["last_name"].strip(),
            "email": data.get("email") or "",
            "phone": data.get("phone") or "",
        }

    def resolve_tenant(self):
        """The chosen tenant, or a newly added one. Call inside a transaction."""
        if self.cleaned_data.get("tenant"):
            return self.cleaned_data["tenant"]
        return services.quick_add_tenant(self.organisation, **self.new_tenant_details())


# --- New tenancy (one page) -----------------------------------------------------------------------

RENT_SPLIT_CHOICES = [("equal", "Split it equally"), ("custom", "Set each tenant's share")]
DEPOSIT_SPLIT_CHOICES = [("equal", "Split it equally"), ("custom", "Set each tenant's deposit")]


class TenancyCreateForm(NoColonMixin, forms.Form):
    property = forms.ModelChoiceField(queryset=Property.objects.none(), empty_label="Choose a property")
    kind = forms.ChoiceField(
        choices=Tenancy.Kind.choices,
        widget=forms.RadioSelect,
        initial=Tenancy.Kind.JOINT,
        label="Type of letting",
        help_text="Joint: one lease for the house, everyone on it. Room leases: one lease per room (each row below "
        "becomes its own tenancy).",
    )
    start_date = forms.DateField(widget=date_widget(), label="Start date")
    end_date = forms.DateField(widget=date_widget(), label="End date")
    rent_frequency = forms.ChoiceField(
        choices=Tenancy.Frequency.choices,
        initial=Tenancy.Frequency.MONTHLY,
        label="Rent is paid",
        help_text="Custom instalments don't get an automatic rent schedule.",
    )
    rent_amount = money_field(
        "Rent per period (€)",
        minimum=Decimal("0.01"),
        help_text="Joint lease: the total for the house. Room leases: the rent for each room "
        "(leave blank to use each room's default rent).",
    )
    rent_split = forms.ChoiceField(
        choices=RENT_SPLIT_CHOICES,
        widget=forms.RadioSelect,
        initial="equal",
        required=False,
        label="Joint lease: how is the rent shared?",
    )
    deposit_amount = money_field(
        "Deposit (€)",
        help_text="Joint lease: the total deposit. Room leases: the deposit for each room. Usually no more than "
        "one month's rent.",
    )
    deposit_split = forms.ChoiceField(
        choices=DEPOSIT_SPLIT_CHOICES,
        widget=forms.RadioSelect,
        initial="equal",
        required=False,
        label="Joint lease: how is the deposit shared?",
    )
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["property"].queryset = Property.objects.filter(organisation=organisation, is_active=True).order_by(
            "name"
        )
        self.fields["property"].label_from_instance = lambda p: f"{p.name}, {p.town}" if p.town else p.name

    def clean(self):
        data = super().clean()
        start, end = data.get("start_date"), data.get("end_date")
        if start and end and end <= start:
            self.add_error("end_date", "The end date must be after the start date.")
        data["rent_split"] = data.get("rent_split") or "equal"
        data["deposit_split"] = data.get("deposit_split") or "equal"
        return data


class MemberRowForm(NewcomerForm):
    """One tenant on the new-tenancy form. Rows left blank are skipped."""

    rent_share = money_field("Rent share (€)")
    deposit_share = money_field("Deposit (€)")
    is_lead = forms.BooleanField(required=False, label="Lead tenant")

    def __init__(self, *args, organisation, rooms, show_property, **kwargs):
        super().__init__(*args, **kwargs)
        self.setup_newcomer_fields(organisation, rooms, show_property=show_property)

    def is_blank(self):
        data = getattr(self, "cleaned_data", None) or {}
        if data.get("tenant") or data.get("rent_share") is not None or data.get("deposit_share") is not None:
            return False
        return not any((data.get(f) or "").strip() for f in ("first_name", "last_name", "email", "phone"))

    def clean(self):
        data = super().clean()
        if not self.is_blank():
            self.clean_newcomer(required=True)
        return data


class BaseMemberRowFormSet(BaseFormSet):
    def filled_rows(self):
        return [form for form in self.forms if getattr(form, "cleaned_data", None) and not form.is_blank()]

    def clean(self):
        if any(self.errors):
            return
        rows = self.filled_rows()
        if not rows:
            raise forms.ValidationError("Add at least one tenant.")
        tenants, emails, leads = set(), set(), 0
        for form in rows:
            data = form.cleaned_data
            tenant = data.get("tenant")
            if tenant:
                if tenant.pk in tenants:
                    form.add_error("tenant", "This tenant is already on another row.")
                tenants.add(tenant.pk)
            elif data.get("email"):
                if data["email"] in emails:
                    form.add_error("email", "Another new tenant on this form has the same email.")
                emails.add(data["email"])
            leads += 1 if data.get("is_lead") else 0
        if leads > 1:
            raise forms.ValidationError("Choose just one lead tenant.")


class TenancySetup:
    """The one-page "new tenancy" form: the agreement plus a row per tenant.

    ``is_valid()`` checks each part and the rules that span them; ``plan()`` returns keyword
    arguments for ``services.create_tenancies``.
    """

    prefix = "members"

    def __init__(self, organisation, data=None, *, property=None, on=None):
        self.organisation = organisation
        self.property = property
        start, end = services.academic_year_dates(on)
        self.form = TenancyCreateForm(
            data,
            organisation=organisation,
            initial={"start_date": start, "end_date": end, "property": property},
        )
        all_rooms = list(
            Room.objects.filter(property__organisation=organisation, property__is_active=True, is_active=True)
            .select_related("property")
            .order_by("property__name", "sort_order", "name")
        )
        # Every room is offered (the page script narrows the list to the chosen property, and
        # is_valid() checks it); a known property starts with one row per room.
        initial = [{"room": r} for r in all_rooms if property is not None and r.property_id == property.pk]
        FormSet = formset_factory(
            MemberRowForm,
            formset=BaseMemberRowFormSet,
            extra=0 if initial else 4,
            max_num=40,
            validate_max=True,
        )
        self.members = FormSet(
            data,
            prefix=self.prefix,
            initial=initial or None,
            form_kwargs={
                "organisation": organisation,
                "rooms": all_rooms,
                "show_property": len({r.property_id for r in all_rooms}) > 1,
            },
        )

    @property
    def academic_year(self):
        start = self.form["start_date"].value()
        return academic_year_label(start) if hasattr(start, "year") else ""

    def errors(self):
        """Form-wide errors to list at the top of the page."""
        errors = list(self.form.non_field_errors()) + list(self.members.non_form_errors())
        return errors

    def has_errors(self):
        return bool(self.form.errors or self.members.total_error_count())

    def is_valid(self):
        form_ok = self.form.is_valid()
        rows_ok = self.members.is_valid()
        if not (form_ok and rows_ok):
            return False
        data = self.form.cleaned_data
        prop, joint = data["property"], data["kind"] == Tenancy.Kind.JOINT
        monthly = data["rent_frequency"] == Tenancy.Frequency.MONTHLY
        rows = self.members.filled_rows()
        rooms_seen = set()
        for row in rows:
            room = row.cleaned_data.get("room")
            if room is not None and room.property_id != prop.pk:
                row.add_error("room", f"{room.name} is in {room.property.name}, not {prop.name}.")
            elif not joint and room is None:
                row.add_error("room", "Choose the room this lease is for.")
            elif not joint and room.pk in rooms_seen:
                row.add_error("room", "Another row is already for this room.")
            if room is not None:
                rooms_seen.add(room.pk)

        rent, deposit = data.get("rent_amount"), data.get("deposit_amount")
        if joint:
            if data["rent_split"] == "equal":
                if not rent:
                    self.form.add_error("rent_amount", "Enter the total rent for the house.")
            else:
                missing = [row for row in rows if not row.cleaned_data.get("rent_share")]
                for row in missing:
                    row.add_error("rent_share", "Enter this tenant's share of the rent.")
                shares = sum((row.cleaned_data.get("rent_share") or ZERO for row in rows), start=ZERO)
                if not missing and rent and money(shares) != money(rent):
                    self.form.add_error(
                        "rent_amount",
                        f"The tenants' shares add up to {format_eur(shares)}, not {format_eur(rent)}. "
                        "Change the total, or leave it blank to use the shares.",
                    )
            if data["deposit_split"] == "custom" and deposit is not None:
                deposits = sum((row.cleaned_data.get("deposit_share") or ZERO for row in rows), start=ZERO)
                if money(deposits) != money(deposit):
                    self.form.add_error(
                        "deposit_amount",
                        f"The tenants' deposits add up to {format_eur(deposits)}, not {format_eur(deposit)}. "
                        "Change the total, or leave it blank to use the amounts below.",
                    )
        else:
            for row in rows:
                if self._room_rent(row, data, monthly) is None:
                    row.add_error(
                        "rent_share",
                        "Enter the rent for this room." if not monthly else "Enter the rent for this room "
                        "(it has no default rent).",
                    )
        return not self.form.errors and not any(row.errors for row in rows)

    @staticmethod
    def _room_rent(row, data, monthly):
        room = row.cleaned_data.get("room")
        default = room.default_monthly_rent if (room is not None and monthly) else None
        return row.cleaned_data.get("rent_share") or data.get("rent_amount") or default or None

    def _member_spec(self, row, *, rent_share=None, deposit_share=None, is_lead=False):
        spec = {
            "room": row.cleaned_data.get("room"),
            "rent_share": rent_share,
            "deposit_share": deposit_share,
            "is_lead": is_lead,
        }
        if row.cleaned_data.get("tenant"):
            spec["tenant"] = row.cleaned_data["tenant"]
        else:
            spec["new_tenant"] = row.new_tenant_details()
        return spec

    def plan(self):
        data = self.form.cleaned_data
        rows = self.members.filled_rows()
        common = {
            "property": data["property"],
            "kind": data["kind"],
            "start_date": data["start_date"],
            "end_date": data["end_date"],
            "rent_frequency": data["rent_frequency"],
            "notes": data.get("notes", ""),
        }
        if data["kind"] == Tenancy.Kind.JOINT:
            lead = next((i for i, row in enumerate(rows) if row.cleaned_data.get("is_lead")), 0)
            custom_rent = data["rent_split"] == "custom"
            custom_deposit = data["deposit_split"] == "custom"
            members = [
                self._member_spec(
                    row,
                    rent_share=row.cleaned_data["rent_share"] if custom_rent else None,
                    deposit_share=(row.cleaned_data.get("deposit_share") or ZERO) if custom_deposit else None,
                    is_lead=index == lead,
                )
                for index, row in enumerate(rows)
            ]
            if custom_deposit:
                deposit_total = sum((m["deposit_share"] for m in members), start=ZERO)
            else:
                deposit_total = data.get("deposit_amount") or ZERO
            agreements = [
                {
                    "rent_amount": None if custom_rent else data["rent_amount"],
                    "deposit_amount": deposit_total,
                    "members": members,
                }
            ]
        else:
            monthly = data["rent_frequency"] == Tenancy.Frequency.MONTHLY
            agreements = []
            for row in rows:
                deposit = row.cleaned_data.get("deposit_share")
                agreements.append(
                    {
                        "rent_amount": self._room_rent(row, data, monthly),
                        "deposit_amount": deposit if deposit is not None else (data.get("deposit_amount") or ZERO),
                        "members": [self._member_spec(row, is_lead=True)],
                    }
                )
        return {**common, "agreements": agreements}


# --- Editing a tenancy ---------------------------------------------------------------------------


class TenancyTermsForm(NoColonMixin, forms.ModelForm):
    LOCKED_FIELDS = (
        "kind",
        "start_date",
        "end_date",
        "rent_frequency",
        "rent_amount",
        "deposit_amount",
        "prorate_final_period",
    )

    split_rent_equally = forms.BooleanField(required=False, label="Split the rent equally between the tenants")
    split_deposit_equally = forms.BooleanField(required=False, label="Split the deposit equally between the tenants")

    class Meta:
        model = Tenancy
        fields = [
            "kind",
            "start_date",
            "end_date",
            "rent_frequency",
            "rent_amount",
            "deposit_amount",
            "prorate_final_period",
            "signed_on",
            "notes",
        ]
        labels = {
            "kind": "Type of letting",
            "rent_frequency": "Rent is paid",
            "rent_amount": "Rent per period (€)",
            "deposit_amount": "Deposit (€)",
            "prorate_final_period": "Charge a short final period pro rata",
            "signed_on": "Lease signed on",
        }
        help_texts = {
            "rent_amount": "The total for everyone on this agreement.",
            "deposit_amount": "The total deposit for everyone on this agreement.",
            "prorate_final_period": "Otherwise the final period is charged in full even if it's shorter.",
        }
        widgets = {
            "kind": forms.RadioSelect,
            "start_date": date_widget(),
            "end_date": date_widget(),
            "signed_on": date_widget(),
            "rent_amount": forms.NumberInput(attrs=MONEY_ATTRS),
            "deposit_amount": forms.NumberInput(attrs=MONEY_ATTRS),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, locked=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.locked = locked
        if locked:
            for name in self.LOCKED_FIELDS:
                self.fields[name].disabled = True
            del self.fields["split_rent_equally"]
            del self.fields["split_deposit_equally"]

    def clean_rent_amount(self):
        rent = self.cleaned_data.get("rent_amount")
        if rent is not None and rent <= 0 and not self.locked:
            raise forms.ValidationError("Enter the rent.")
        return rent

    def clean_deposit_amount(self):
        deposit = self.cleaned_data.get("deposit_amount")
        if deposit is not None and deposit < 0:
            raise forms.ValidationError("The deposit can't be negative.")
        return deposit


class MemberEditForm(NoColonMixin, forms.ModelForm):
    MONEY_AND_DATES = ("rent_share", "deposit_share", "move_in_date", "move_out_date")

    class Meta:
        model = TenancyMember
        fields = ["room", "rent_share", "deposit_share", "is_lead", "move_in_date", "move_out_date"]
        labels = {"rent_share": "Rent share (€)", "deposit_share": "Deposit (€)"}
        widgets = {
            "rent_share": forms.NumberInput(attrs=MONEY_ATTRS),
            "deposit_share": forms.NumberInput(attrs=MONEY_ATTRS),
            "move_in_date": date_widget(),
            "move_out_date": date_widget(),
        }

    def __init__(self, *args, rooms, locked=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["room"].queryset = rooms
        self.fields["room"].empty_label = "No room"
        self.fields["room"].label_from_instance = lambda room: room.name
        if locked:
            for name in self.MONEY_AND_DATES:
                self.fields[name].disabled = True

    def clean_rent_share(self):
        share = self.cleaned_data.get("rent_share")
        if share is not None and share < 0:
            raise forms.ValidationError("Can't be negative.")
        return share

    def clean_deposit_share(self):
        share = self.cleaned_data.get("deposit_share")
        if share is not None and share < 0:
            raise forms.ValidationError("Can't be negative.")
        return share


MemberEditFormSet = modelformset_factory(TenancyMember, form=MemberEditForm, extra=0, edit_only=True)


class TenancyEdit:
    """Edit a tenancy and its members. Before activation everything can change; after it, only the
    lease date, notes, rooms and lead tenant (money and dates are locked once charges exist)."""

    prefix = "members"

    def __init__(self, tenancy, data=None):
        self.tenancy = tenancy
        self.locked = not services.is_editable(tenancy)
        self.form = TenancyTermsForm(data, instance=tenancy, locked=self.locked)
        rooms = (
            Room.objects.filter(Q(property=tenancy.property, is_active=True) | Q(tenancy_members__tenancy=tenancy))
            .distinct()
            .order_by("sort_order", "name")
        )
        self.members = MemberEditFormSet(
            data,
            queryset=tenancy.members.select_related("tenant", "room").order_by("room__sort_order", "id"),
            prefix=self.prefix,
            form_kwargs={"rooms": rooms, "locked": self.locked},
        )

    def has_errors(self):
        return bool(self.form.errors or self.members.total_error_count())

    def errors(self):
        return list(self.form.non_field_errors()) + list(self.members.non_form_errors())

    def is_valid(self):
        form_ok = self.form.is_valid()
        rows_ok = self.members.is_valid()
        if not (form_ok and rows_ok):
            return False
        rows = [(form, form.cleaned_data) for form in self.members.forms]
        if sum(1 for _, data in rows if data.get("is_lead")) > 1:
            for form, data in rows:
                if data.get("is_lead"):
                    form.add_error("is_lead", "Choose just one lead tenant.")
        if not self.locked:
            self._check_terms(rows)
        return not self.form.errors and not any(form.errors for form, _ in rows)

    def _check_terms(self, rows):
        data = self.form.cleaned_data
        start, end = data["start_date"], data["end_date"]
        for form, row in rows:
            move_in, move_out = row.get("move_in_date"), row.get("move_out_date")
            if move_in and not start <= move_in <= end:
                form.add_error("move_in_date", "Must be within the tenancy dates.")
            if move_out and not start <= move_out <= end:
                form.add_error("move_out_date", "Must be within the tenancy dates.")
            if move_in and move_out and move_out < move_in:
                form.add_error("move_out_date", "Must be after the move-in date.")
        if data["kind"] == Tenancy.Kind.INDIVIDUAL and len(rows) > 1:
            self.form.add_error(
                "kind", "A room lease is for one tenant. Keep this as a joint lease, or remove the other tenants first."
            )
        lineup = [row for _, row in rows if not row.get("move_out_date") or row["move_out_date"] >= end]
        if not data.get("split_rent_equally") and data.get("rent_amount"):
            shares = sum((row.get("rent_share") or ZERO for row in lineup), start=ZERO)
            if money(shares) != money(data["rent_amount"]):
                self.form.add_error(
                    "rent_amount",
                    f"The tenants' rent shares add up to {format_eur(shares)}. Change the shares or the rent, or "
                    "tick “Split the rent equally”.",
                )
        if not data.get("split_deposit_equally") and data.get("deposit_amount") is not None:
            deposits = sum((row.get("deposit_share") or ZERO for row in lineup), start=ZERO)
            if money(deposits) != money(data["deposit_amount"]):
                self.form.add_error(
                    "deposit_amount",
                    f"The tenants' deposits add up to {format_eur(deposits)}. Change the deposits or the total, or "
                    "tick “Split the deposit equally”.",
                )

    @transaction.atomic
    def save(self):
        tenancy = self.form.save(commit=False)
        if not self.locked:
            tenancy.academic_year = academic_year_label(tenancy.start_date)
        tenancy.save()
        for form in self.members.forms:
            form.save()
        if not self.locked:
            split_rent = self.form.cleaned_data.get("split_rent_equally")
            split_deposit = self.form.cleaned_data.get("split_deposit_equally")
            if split_rent or split_deposit:
                services.split_shares_equally(tenancy, rent=bool(split_rent), deposit=bool(split_deposit))
        services.ensure_lead(tenancy)
        return tenancy


class RTBForm(NoColonMixin, forms.ModelForm):
    class Meta:
        model = Tenancy
        fields = ["rtb_registration_number", "rtb_registered_on"]
        labels = {"rtb_registration_number": "RTB registration number", "rtb_registered_on": "Registered on"}
        widgets = {"rtb_registered_on": date_widget()}

    def clean_rtb_registration_number(self):
        return (self.cleaned_data.get("rtb_registration_number") or "").strip().upper()

    def clean_rtb_registered_on(self):
        registered = self.cleaned_data.get("rtb_registered_on")
        if registered and registered > today():
            raise forms.ValidationError("The registration date can't be in the future.")
        return registered


class EndTenancyForm(NoColonMixin, forms.Form):
    last_day = forms.DateField(
        widget=date_widget(),
        label="Last day of the tenancy",
        help_text="Rent is charged up to and including this day.",
    )

    def __init__(self, *args, tenancy, **kwargs):
        on = today()
        if tenancy.end_date < on or on < tenancy.start_date:
            default = tenancy.end_date
        else:
            default = on
        kwargs.setdefault("initial", {"last_day": default})
        super().__init__(*args, **kwargs)
        self.tenancy = tenancy
        self.fields["last_day"].widget.attrs.update(
            {"min": tenancy.start_date.isoformat(), "max": tenancy.end_date.isoformat()}
        )

    def clean_last_day(self):
        last_day = self.cleaned_data["last_day"]
        if last_day < self.tenancy.start_date:
            raise forms.ValidationError("The tenancy can't end before it started.")
        if last_day > self.tenancy.end_date:
            raise forms.ValidationError("That's after the tenancy's end date. Choose an earlier day.")
        return last_day


# --- Adding and replacing housemates ---------------------------------------------------------------


class AddMemberForm(NewcomerForm):
    rent_share = money_field("Rent share (€)", help_text="Their rent per period.")
    deposit_share = money_field("Deposit (€)", initial=ZERO)
    move_in_date = forms.DateField(required=False, widget=date_widget(), label="Moving in on")
    is_lead = forms.BooleanField(required=False, label="Make them the lead tenant")
    split_rent_equally = forms.BooleanField(
        required=False,
        label="Keep the total rent the same and split it equally between everyone",
    )

    def __init__(self, *args, tenancy, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenancy = tenancy
        self.setup_newcomer_fields(
            tenancy.organisation,
            tenancy.property.rooms.filter(is_active=True).order_by("sort_order", "name"),
            exclude_tenants=tenancy.members.values("tenant_id"),
        )
        active = tenancy.status == Tenancy.Status.ACTIVE
        if active:
            self.fields["move_in_date"].required = True
            self.fields["move_in_date"].initial = max(today(), tenancy.start_date)
            self.fields["move_in_date"].help_text = "Their rent starts on this day (pro rata for the first period)."
        else:
            self.fields["move_in_date"].help_text = "Leave blank if they move in when the tenancy starts."
        if active or tenancy.kind != Tenancy.Kind.JOINT:
            del self.fields["split_rent_equally"]
        else:
            self.fields["split_rent_equally"].help_text = (
                f"The rent stays at {format_eur(tenancy.rent_amount)} and everyone's share is recalculated."
            )

    def clean(self):
        data = super().clean()
        self.clean_newcomer(required=True)
        if not data.get("split_rent_equally") and not data.get("rent_share"):
            self.add_error("rent_share", "Enter their rent share.")
        move_in = data.get("move_in_date")
        if move_in and not self.tenancy.start_date <= move_in <= self.tenancy.end_date:
            self.add_error("move_in_date", "Must be within the tenancy dates.")
        return data


class ReplaceMemberForm(NewcomerForm):
    field_order = ["move_out_date"]

    move_out_date = forms.DateField(widget=date_widget(), label="Their last day")
    move_in_date = forms.DateField(
        required=False,
        widget=date_widget(),
        label="Moving in on",
        help_text="Leave blank for the day after the last day above.",
    )
    rent_share = money_field("Rent share (€)")
    deposit_share = money_field("Deposit (€)")
    is_lead = forms.BooleanField(required=False, label="Make them the lead tenant")

    def __init__(self, *args, member, **kwargs):
        tenancy = member.tenancy
        initial = {
            "move_out_date": min(max(today(), member.start_date), tenancy.end_date - timedelta(days=1)),
            "rent_share": member.rent_share,
            "deposit_share": member.deposit_share,
            "room": member.room_id,
            "is_lead": member.is_lead,
        }
        kwargs.setdefault("initial", initial)
        super().__init__(*args, **kwargs)
        self.has_replacement = False
        self.member = member
        self.tenancy = tenancy
        self.setup_newcomer_fields(
            tenancy.organisation,
            tenancy.property.rooms.filter(Q(is_active=True) | Q(pk=member.room_id)).order_by("sort_order", "name"),
            exclude_tenants=tenancy.members.values("tenant_id"),
        )
        self.fields["tenant"].required = False
        self.fields["move_out_date"].help_text = (
            f"Their rent stops after this day. It must be before the tenancy ends ({tenancy.end_date:%d %b %Y})."
        )

    def clean(self):
        data = super().clean()
        self.has_replacement = self.clean_newcomer(required=False)
        move_out = data.get("move_out_date")
        if move_out and not self.member.start_date <= move_out < self.tenancy.end_date:
            self.add_error("move_out_date", "Must be on or after they moved in and before the tenancy ends.")
        if self.has_replacement:
            if not data.get("rent_share"):
                self.add_error("rent_share", "Enter the new tenant's rent share.")
            if move_out and not data.get("move_in_date"):
                data["move_in_date"] = move_out + timedelta(days=1)
            move_in = data.get("move_in_date")
            if move_in and move_out and not move_out <= move_in <= self.tenancy.end_date:
                self.add_error("move_in_date", "Must be between their last day and the end of the tenancy.")
        return data

    def replacement(self, tenant):
        data = self.cleaned_data
        return {
            "tenant": tenant,
            "room": data.get("room"),
            "move_in_date": data["move_in_date"],
            "rent_share": data["rent_share"],
            "deposit_share": data.get("deposit_share") or ZERO,
            "is_lead": data.get("is_lead", False),
        }


# --- Lists ------------------------------------------------------------------------------------------


class TenancyFilterForm(NoColonMixin, forms.Form):
    status = forms.ChoiceField(required=False, label="Status")
    year = forms.ChoiceField(required=False, label="Academic year")
    property = forms.ModelChoiceField(
        queryset=Property.objects.none(), required=False, empty_label="All properties", label="Property"
    )

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["status"].choices = [("", "Any status except cancelled"), *Tenancy.Status.choices]
        years = (
            Tenancy.objects.filter(organisation=organisation)
            .exclude(academic_year="")
            .values_list("academic_year", flat=True)
            .distinct()
            .order_by("-academic_year")
        )
        self.fields["year"].choices = [("", "All years"), *((y, y) for y in years)]
        self.fields["property"].queryset = Property.objects.filter(organisation=organisation).order_by(
            "-is_active", "name"
        )

    def filter(self, queryset):
        if not self.is_bound or not self.is_valid():
            return queryset.exclude(status=Tenancy.Status.CANCELLED)
        data = self.cleaned_data
        if data.get("status"):
            queryset = queryset.filter(status=data["status"])
        else:
            queryset = queryset.exclude(status=Tenancy.Status.CANCELLED)
        if data.get("year"):
            queryset = queryset.filter(academic_year=data["year"])
        if data.get("property"):
            queryset = queryset.filter(property=data["property"])
        return queryset


# --- Portal invitations ----------------------------------------------------------------------------


class AcceptInvitationForm(NoColonMixin, forms.Form):
    password1 = forms.CharField(
        label="Choose a password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="At least 8 characters. Avoid anything easy to guess.",
    )
    password2 = forms.CharField(
        label="Type it again",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def __init__(self, *args, invitation, **kwargs):
        super().__init__(*args, **kwargs)
        self.invitation = invitation

    def clean(self):
        data = super().clean()
        password1, password2 = data.get("password1"), data.get("password2")
        if password1 and password2 and password1 != password2:
            self.add_error("password2", "The passwords don't match.")
        if password1:
            tenant = self.invitation.tenant
            user = User(email=self.invitation.email, first_name=tenant.first_name, last_name=tenant.last_name)
            try:
                validate_password(password1, user)
            except forms.ValidationError as exc:
                self.add_error("password1", exc)
        return data
