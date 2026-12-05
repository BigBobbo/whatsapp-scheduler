from django import forms
from django.core.exceptions import ValidationError
from django.utils.html import format_html

from properties.models import Property
from tenancies.models import Tenancy, TenancyMember

from . import services
from .models import Document
from .signing import CONSENT_TEXT, names_match

Kind = Document.Kind
UPLOAD_KINDS = [choice for choice in Kind.choices if choice[0] != Kind.SIGNATURE_CERTIFICATE]
ACCEPT = ".pdf,.doc,.docx,.odt,.rtf,.txt,.csv,.xls,.xlsx,.ods,.jpg,.jpeg,.png,.webp,.heic"


class Form(forms.Form):
    """Labels without Django's trailing colon, matching the rest of the app."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)


def tenancy_label(tenancy) -> str:
    names = [m.tenant.full_name for m in tenancy.members.all()]
    period = tenancy.academic_year or f"{tenancy.start_date:%b %Y}–{tenancy.end_date:%b %Y}"
    if tenancy.kind == Tenancy.Kind.INDIVIDUAL:
        return f"{tenancy.property.name} · {period} · {', '.join(names) or 'no tenants yet'}"
    return f"{tenancy.property.name} · {period} · joint lease ({len(names)} tenant{'s' if len(names) != 1 else ''})"


def org_tenancies(organisation):
    return (
        Tenancy.objects.filter(organisation=organisation)
        .exclude(status=Tenancy.Status.CANCELLED)
        .select_related("property")
        .prefetch_related("members__tenant")
        .order_by("-start_date", "property__name", "id")
    )


class DocumentFilterForm(Form):
    SHARED_CHOICES = [("", "Shared or not"), ("tenants", "Shared with tenants"), ("private", "Only you")]

    q = forms.CharField(required=False, max_length=100, label="Search")
    property = forms.ModelChoiceField(queryset=Property.objects.none(), required=False, empty_label="All houses")
    kind = forms.ChoiceField(choices=[("", "Any type")] + list(Kind.choices), required=False, label="Type")
    shared = forms.ChoiceField(choices=SHARED_CHOICES, required=False, label="Shared")

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["property"].queryset = Property.objects.filter(organisation=organisation)


class DocumentUploadForm(Form):
    file = forms.FileField(
        widget=forms.ClearableFileInput(attrs={"accept": ACCEPT}),
        help_text="PDF, Word, spreadsheet or photo, up to 20 MB.",
    )
    title = forms.CharField(max_length=200, required=False, help_text="Leave blank to use the file name.")
    kind = forms.ChoiceField(choices=UPLOAD_KINDS, initial=Kind.OTHER, label="Type")
    property = forms.ModelChoiceField(
        queryset=Property.objects.none(), required=False, label="House", empty_label="Not about one house"
    )
    tenancy = forms.ModelChoiceField(
        queryset=Tenancy.objects.none(), required=False, empty_label="Not about one tenancy"
    )
    member = forms.ModelChoiceField(
        queryset=TenancyMember.objects.none(), required=False, label="Tenant", empty_label="Not for one tenant"
    )
    visible_to_tenants = forms.BooleanField(
        required=False,
        label="Share with the tenants it applies to",
        help_text="They can see and download it in their portal. A document for one tenant is shared with that "
        "tenant only; for a tenancy, everyone on it; for a house, everyone living there; for none, all your tenants.",
    )

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        self.organisation = organisation
        self.fields["property"].queryset = Property.objects.filter(organisation=organisation)
        self.fields["tenancy"].queryset = org_tenancies(organisation)
        self.fields["tenancy"].label_from_instance = tenancy_label
        self.fields["member"].queryset = (
            TenancyMember.objects.filter(tenancy__organisation=organisation)
            .exclude(tenancy__status=Tenancy.Status.CANCELLED)
            .select_related("tenant", "tenancy", "tenancy__property")
            .order_by("tenant__first_name", "tenant__last_name", "-tenancy__start_date")
        )
        self.fields["member"].label_from_instance = lambda m: (
            f"{m.tenant.full_name} · {m.tenancy.property.name} {m.tenancy.academic_year}".strip()
        )

    def clean_file(self):
        uploaded = self.cleaned_data.get("file")
        services.validate_upload(uploaded)
        return uploaded

    def clean(self):
        data = super().clean()
        try:
            services.normalise_scope(self.organisation, data.get("property"), data.get("tenancy"), data.get("member"))
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        return data

    def save(self, *, user):
        data = self.cleaned_data
        return services.upload_document(
            organisation=self.organisation,
            file=data["file"],
            title=data.get("title", ""),
            kind=data["kind"],
            property=data.get("property"),
            tenancy=data.get("tenancy"),
            member=data.get("member"),
            visible_to_tenants=data.get("visible_to_tenants", False),
            uploaded_by=user,
        )


class DocumentEditForm(Form):
    title = forms.CharField(max_length=200)
    kind = forms.ChoiceField(choices=Kind.choices, label="Type")
    visible_to_tenants = forms.BooleanField(required=False, label="Share with the tenants it applies to")

    @classmethod
    def for_document(cls, document, data=None):
        initial = {"title": document.title, "kind": document.kind, "visible_to_tenants": document.visible_to_tenants}
        form = cls(data, initial=initial)
        if document.kind != Kind.SIGNATURE_CERTIFICATE:
            form.fields["kind"].choices = UPLOAD_KINDS
        return form


class SignatureRequestForm(Form):
    document = forms.ModelChoiceField(
        queryset=Document.objects.none(),
        required=False,
        label="Document to sign",
        empty_label="Upload a new file instead",
    )
    file = forms.FileField(
        required=False,
        label="Upload the agreement",
        widget=forms.ClearableFileInput(attrs={"accept": ACCEPT}),
        help_text="A PDF is best: everyone can read it on their phone.",
    )
    title = forms.CharField(max_length=200, required=False, label="Title for the new file")
    landlord_name = forms.CharField(
        max_length=200,
        label="Signing for the landlord",
        help_text="The person who signs on the landlord's behalf. They type this name to sign.",
    )
    landlord_email = forms.EmailField(required=False, label="Their email")
    include_guarantors = forms.BooleanField(required=False, label="Ask the tenants' guarantors to sign too")
    message = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}),
        required=False,
        label="Message to the signers",
        help_text="Optional. Included in the email.",
    )
    send_email = forms.BooleanField(required=False, initial=True, label="Email everyone their signing link now")

    def __init__(self, *args, tenancy, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenancy = tenancy
        documents = (
            Document.objects.filter(organisation_id=tenancy.organisation_id, tenancy=tenancy)
            .exclude(kind=Kind.SIGNATURE_CERTIFICATE)
            .order_by("-created_at")
        )
        self.fields["document"].queryset = documents
        latest_agreement = documents.filter(kind=Kind.TENANCY_AGREEMENT).first()
        if latest_agreement is not None and "document" not in self.initial:
            self.initial["document"] = latest_agreement.pk
        if not any(m.tenant.guarantors.exists() for m in tenancy.members.select_related("tenant")):
            del self.fields["include_guarantors"]

    def clean(self):
        data = super().clean()
        document, uploaded = data.get("document"), data.get("file")
        if document and uploaded:
            raise ValidationError("Choose an existing document or upload a new one, not both.")
        if not document and not uploaded:
            raise ValidationError("Choose the document to sign, or upload it.")
        if uploaded:
            try:
                services.validate_upload(uploaded)
            except ValidationError as exc:
                self.add_error("file", exc)
        return data


class SendForm(Form):
    send_email = forms.BooleanField(required=False, initial=True, label="Email everyone their signing link")


class SignForm(Form):
    full_name = forms.CharField(
        max_length=200,
        label="Type your full name",
        widget=forms.TextInput(attrs={"autocomplete": "name", "autocapitalize": "words", "spellcheck": "false"}),
    )
    consent = forms.BooleanField(
        label=CONSENT_TEXT, error_messages={"required": "Tick the box to agree to sign electronically."}
    )

    def __init__(self, *args, party, **kwargs):
        super().__init__(*args, **kwargs)
        self.party = party
        self.fields["full_name"].help_text = format_html("Exactly as shown: {}", party.name)

    def clean_full_name(self):
        typed = self.cleaned_data["full_name"]
        if not names_match(typed, self.party.name):
            raise ValidationError(f"That doesn't match the name on this request. Type {self.party.name}.")
        return typed


class DeclineForm(Form):
    reason = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}),
        required=False,
        label="Why are you declining? (optional)",
        max_length=2000,
    )
