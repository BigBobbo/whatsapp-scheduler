"""Tenant portal forms: reporting a problem, commenting on it, and contact settings.

Labels and help text may include the landlord's business name or a room name, which are user
content: the portal templates render them escaped (``portal/_field.html``), never ``|safe``.
"""

from django import forms

from maintenance.forms import MultipleImageField
from maintenance.models import MaintenanceRequest
from maintenance.services import create_request
from messaging.phone import normalise_phone
from messaging.services import opt_in_wording
from tenancies.models import Tenant

Category = MaintenanceRequest.Category
Priority = MaintenanceRequest.Priority
UrgentIssue = MaintenanceRequest.UrgentIssue

PHONE_ERROR = "Enter a mobile number like 085 123 4567, or +44 7700 900123 for a number outside Ireland."


class Form(forms.Form):
    """Labels without Django's trailing colon, matching the rest of the app."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)


def _tel(**attrs):
    return forms.TextInput(attrs={"type": "tel", "inputmode": "tel", **attrs})


# --- Reporting a problem ------------------------------------------------------------------------

URGENCY_ROUTINE = "routine"
URGENCY_SOON = "soon"
URGENCY_CHOICES = [
    (URGENCY_ROUTINE, "Not urgent: it can wait for a normal repair"),
    (URGENCY_SOON, "Soon: it's making day-to-day life difficult"),
    ("Emergency: it needs a same-day response", list(UrgentIssue.choices)),
]


class ReportProblemForm(Form):
    """A tenant reporting a problem at their home. ``save`` calls ``maintenance.services.create_request``."""

    title = forms.CharField(
        max_length=200, label="What's the problem?", help_text="A few words, e.g. “Shower won't drain”."
    )
    category = forms.ChoiceField(choices=Category.choices, initial=Category.OTHER, label="What kind of problem is it?")
    description = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4}),
        required=False,
        max_length=5000,
        label="Tell us more",
        help_text="When it started, what you've tried, and anything a contractor should know.",
    )
    urgency = forms.ChoiceField(choices=URGENCY_CHOICES, initial=URGENCY_ROUTINE, label="How urgent is it?")
    where = forms.ChoiceField(widget=forms.RadioSelect, label="Where is it?")
    access_permission = forms.BooleanField(
        required=False, label="A contractor can let themselves in if nobody is home"
    )
    shared_with_house = forms.BooleanField(
        required=False, initial=True, label="Let everyone in the house see this request and its updates"
    )
    photos = MultipleImageField(help_text="Photos help get it fixed faster (up to 6).")

    def __init__(self, *args, member, **kwargs):
        super().__init__(*args, **kwargs)
        self.member = member
        organisation = member.tenancy.organisation
        self.fields["access_permission"].help_text = (
            f"Otherwise {organisation.name} will arrange a time with you first."
        )
        if member.room_id:
            self.fields["where"].choices = [
                ("room", f"My room ({member.room.name})"),
                ("shared", "A shared area (kitchen, bathroom, hall) or the whole house"),
            ]
            self.fields["where"].initial = "room"
        else:
            del self.fields["where"]

    def save(self, *, user) -> MaintenanceRequest:
        data = self.cleaned_data
        urgency = data["urgency"]
        priority = Priority.HIGH if urgency == URGENCY_SOON else None  # None: the usual default
        # None asks the maintenance service to spot emergencies in the wording ("no heating"...).
        urgent_issue = urgency if urgency in UrgentIssue.values else None
        tenancy = self.member.tenancy
        in_room = self.member.room_id and data.get("where", "shared") == "room"
        return create_request(
            organisation=tenancy.organisation,
            property=tenancy.property,
            room=self.member.room if in_room else None,
            title=data["title"],
            description=data.get("description", ""),
            category=data["category"],
            priority=priority,
            urgent_issue=urgent_issue,
            reported_by_tenant=self.member.tenant,
            reported_by_user=user,
            access_permission=data.get("access_permission", False),
            shared_with_house=data.get("shared_with_house", False),
            photos=data.get("photos") or [],
        )


class CommentForm(Form):
    body = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}),
        max_length=5000,
        label="Add an update",
        help_text="Is it still happening? Has someone been to look at it?",
    )
    photos = MultipleImageField(label="Add photos", help_text="Optional, up to 6.")

    def clean_body(self):
        body = self.cleaned_data["body"].strip()
        if not body:
            raise forms.ValidationError("Write your update first.")
        return body


# --- Contact settings ---------------------------------------------------------------------------


class SettingsForm(Form):
    """A tenant's own phone, preferred channel, WhatsApp consent and emergency contact.

    The WhatsApp box's label is the consent wording from ``messaging.services.opt_in_wording``,
    which names the landlord's business; the same wording is stored with the consent record.
    """

    phone = forms.CharField(
        max_length=32,
        required=False,
        label="Mobile number",
        help_text="e.g. 085 123 4567. Add the country code if it isn't an Irish number.",
        widget=_tel(autocomplete="tel"),
    )
    preferred_channel = forms.ChoiceField(
        choices=Tenant.Channel.choices, widget=forms.RadioSelect, label="How would you like to hear from us?"
    )
    whatsapp_opt_in = forms.BooleanField(required=False)
    emergency_contact_name = forms.CharField(
        max_length=150,
        required=False,
        label="Their name",
        help_text="Someone we can call if we can't reach you in an emergency, e.g. a parent.",
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )
    emergency_contact_phone = forms.CharField(
        max_length=32, required=False, label="Their phone number", widget=_tel(autocomplete="off")
    )

    def __init__(self, *args, tenant, **kwargs):
        kwargs.setdefault(
            "initial",
            {
                "phone": tenant.phone,
                "preferred_channel": tenant.preferred_channel,
                "whatsapp_opt_in": tenant.whatsapp_opt_in,
                "emergency_contact_name": tenant.emergency_contact_name,
                "emergency_contact_phone": tenant.emergency_contact_phone,
            },
        )
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        self.wording = opt_in_wording(tenant.organisation)
        self.fields["whatsapp_opt_in"].label = self.wording

    @staticmethod
    def _phone(value):
        value = (value or "").strip()
        if not value:
            return ""
        phone = normalise_phone(value)
        if not phone:
            raise forms.ValidationError(PHONE_ERROR)
        return phone

    def clean_phone(self):
        return self._phone(self.cleaned_data.get("phone"))

    def clean_emergency_contact_phone(self):
        return self._phone(self.cleaned_data.get("emergency_contact_phone"))

    def clean_emergency_contact_name(self):
        return " ".join((self.cleaned_data.get("emergency_contact_name") or "").split())

    def clean(self):
        data = super().clean()
        channel = data.get("preferred_channel")
        opted_in = data.get("whatsapp_opt_in")
        if "phone" in data:  # the number itself was valid (or blank)
            phone = data["phone"]
            if opted_in and not phone:
                self.add_error("whatsapp_opt_in", "Add your mobile number to get WhatsApp messages.")
            if channel == Tenant.Channel.SMS and not phone:
                self.add_error("preferred_channel", "Add your mobile number to get text messages.")
        if channel == Tenant.Channel.WHATSAPP and not opted_in:
            self.add_error(
                "preferred_channel", "To hear from us on WhatsApp, tick the box below to agree to WhatsApp messages."
            )
        if channel == Tenant.Channel.EMAIL and not self.tenant.email:
            self.add_error(
                "preferred_channel",
                f"We don't have an email address for you. Ask {self.tenant.organisation.name} to add it.",
            )
        if data.get("emergency_contact_phone") and not data.get("emergency_contact_name"):
            self.add_error("emergency_contact_name", "Add your emergency contact's name.")
        return data
