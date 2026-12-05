import re
from datetime import timedelta

from django import forms
from django.utils import timezone

from properties.models import Property
from tenancies.models import TenancyMember, Tenant

from . import services
from .models import QUICK_REPLIES, MessageTemplate, ReminderRule
from .rendering import PLACEHOLDERS, placeholders_in, unknown_placeholders

COMPOSE_CHANNELS = [
    ("auto", "Their preferred channel"),
    ("whatsapp", "WhatsApp"),
    ("email", "Email"),
]
WHEN_CHOICES = [("now", "Send now"), ("later", "Schedule for later")]


def _placeholder_list():
    return ", ".join("{%s}" % name for name in PLACEHOLDERS)


class ComposeForm(forms.Form):
    audience = forms.ChoiceField(
        label="Who to", choices=services.AUDIENCE_CHOICES, widget=forms.RadioSelect, initial=services.AUDIENCE_TENANT
    )
    tenant = forms.ModelChoiceField(queryset=Tenant.objects.none(), required=False, empty_label="Choose a tenant…")
    member = forms.ModelChoiceField(queryset=TenancyMember.objects.none(), required=False, widget=forms.HiddenInput)
    property = forms.ModelChoiceField(
        label="House",
        queryset=Property.objects.none(),
        required=False,
        empty_label="Choose a house…",
        help_text="Everyone on an active tenancy there today. WhatsApp has no group messages, so each person "
        "gets their own.",
    )
    channel = forms.ChoiceField(label="Send by", choices=COMPOSE_CHANNELS, widget=forms.RadioSelect, initial="auto")
    template = forms.ModelChoiceField(
        queryset=MessageTemplate.objects.none(),
        required=False,
        empty_label="No template: I'll write my own",
        help_text="Templates approved by WhatsApp can reach anyone who opted in.",
    )
    subject = forms.CharField(
        label="Email subject", max_length=200, required=False,
        help_text="Only used for email. Leave blank to use the template's subject.",
    )
    body = forms.CharField(
        label="Your own message",
        required=False,
        max_length=4096,
        widget=forms.Textarea(attrs={"rows": 7}),
        help_text="Leave blank to use the template's approved wording. You can use placeholders like "
        "{first_name} or {amount_due}.",
    )
    when = forms.ChoiceField(label="When", choices=WHEN_CHOICES, widget=forms.RadioSelect, initial="now")
    scheduled_for = forms.DateTimeField(
        label="Date and time",
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
    )

    def __init__(self, *args, organisation, now=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.organisation = organisation
        self.now = now or timezone.now()
        self.fields["tenant"].queryset = Tenant.objects.filter(organisation=organisation).order_by(
            "first_name", "last_name"
        )
        self.fields["member"].queryset = TenancyMember.objects.filter(tenancy__organisation=organisation)
        self.fields["property"].queryset = Property.objects.filter(organisation=organisation, is_active=True)
        self.fields["template"].queryset = services.available_templates(organisation)
        self.fields["scheduled_for"].help_text = (
            f"Scheduled messages wait until quiet hours ({services.quiet_hours_label()}) are over."
        )

    def clean(self):
        data = super().clean()
        audience = data.get("audience")
        if audience == services.AUDIENCE_TENANT and not data.get("tenant"):
            self.add_error("tenant", "Choose who to send this to.")
        if audience == services.AUDIENCE_PROPERTY and not data.get("property"):
            self.add_error("property", "Choose a house.")
        member = data.get("member")
        if member is not None and (audience != services.AUDIENCE_TENANT or member.tenant_id != getattr(
            data.get("tenant"), "pk", None
        )):
            data["member"] = None
        body = (data.get("body") or "").strip()
        data["body"] = body
        if not data.get("template") and not body:
            self.add_error("body", "Choose a template or write a message.")
        unknown = unknown_placeholders(body) + unknown_placeholders(data.get("subject") or "")
        if unknown:
            self.add_error(
                "body", f"{{{unknown[0]}}} isn't a placeholder we know. You can use: {_placeholder_list()}."
            )
        if data.get("when") == "later":
            when = data.get("scheduled_for")
            if when is None:
                self.add_error("scheduled_for", "Pick when to send it.")
            elif when <= self.now:
                self.add_error("scheduled_for", "Pick a time in the future.")
            elif when > self.now + timedelta(days=366):
                self.add_error("scheduled_for", "Pick a time within the next year.")
        return data


class TemplateForm(forms.ModelForm):
    whatsapp_buttons = forms.MultipleChoiceField(
        label="Quick-reply buttons",
        choices=list(QUICK_REPLIES.items()),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text="Tick the buttons the approved WhatsApp template has, in this order.",
    )

    class Meta:
        model = MessageTemplate
        fields = [
            "name",
            "category",
            "subject",
            "body",
            "whatsapp_template_name",
            "whatsapp_language",
            "whatsapp_parameters",
            "whatsapp_buttons",
            "is_active",
        ]
        labels = {"body": "Message", "is_active": "Available to use"}
        help_texts = {
            "is_active": "Show it when writing messages and setting up reminders. Reminders already using it keep working.",
            "whatsapp_parameters": "Placeholders in the order of {{1}}, {{2}}… in the approved template, separated by "
            "commas. Leave blank to use the order they appear in the message.",
            "subject": "Placeholders work here too.",
        }
        widgets = {"body": forms.Textarea(attrs={"rows": 8})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current = self.initial.get("whatsapp_buttons")
        if isinstance(current, str):
            self.initial["whatsapp_buttons"] = [b.strip() for b in current.split(",") if b.strip()]
        self.fields["body"].help_text = f"Up to 1,024 characters. Placeholders: {_placeholder_list()}."

    def clean_body(self):
        body = self.cleaned_data["body"].strip()
        unknown = unknown_placeholders(body)
        if unknown:
            raise forms.ValidationError(
                f"{{{unknown[0]}}} isn't a placeholder we know. You can use: {_placeholder_list()}."
            )
        return body

    def clean_subject(self):
        subject = " ".join(self.cleaned_data["subject"].split())
        unknown = unknown_placeholders(subject)
        if unknown:
            raise forms.ValidationError(f"{{{unknown[0]}}} isn't a placeholder we know.")
        return subject

    def clean_whatsapp_template_name(self):
        name = self.cleaned_data["whatsapp_template_name"].strip()
        if name and not re.fullmatch(r"[a-z0-9_]+", name):
            raise forms.ValidationError(
                "Use lowercase letters, numbers and underscores only, exactly as in WhatsApp Manager."
            )
        return name

    def clean_whatsapp_language(self):
        code = self.cleaned_data["whatsapp_language"].strip()
        if not re.fullmatch(r"[a-z]{2,3}(_[A-Z]{2})?", code):
            raise forms.ValidationError("Use a WhatsApp language code such as en_GB or en.")
        return code

    def clean_whatsapp_parameters(self):
        names = [n.strip().strip("{}") for n in self.cleaned_data["whatsapp_parameters"].split(",") if n.strip()]
        unknown = [n for n in names if n not in PLACEHOLDERS]
        if unknown:
            raise forms.ValidationError(f"{unknown[0]} isn't a placeholder we know.")
        if len(set(names)) != len(names):
            raise forms.ValidationError("List each placeholder once.")
        return ",".join(names)

    def clean_whatsapp_buttons(self):
        return ",".join(p for p in QUICK_REPLIES if p in self.cleaned_data["whatsapp_buttons"])

    def clean(self):
        data = super().clean()
        body = data.get("body")
        if data.get("whatsapp_template_name") and body is not None:
            used = placeholders_in(body)
            params = [p for p in (data.get("whatsapp_parameters") or "").split(",") if p]
            if not params:
                data["whatsapp_parameters"] = ",".join(used)
            elif set(params) != set(used):
                self.add_error(
                    "whatsapp_parameters",
                    "List every placeholder used in the message, once each, in the order of {{1}}, {{2}}…",
                )
        if data.get("whatsapp_buttons") and not data.get("whatsapp_template_name"):
            self.add_error("whatsapp_buttons", "Buttons only work with an approved WhatsApp template.")
        if (
            data.get("category") == MessageTemplate.Category.MARKETING
            and self.instance.pk
            and self.instance.rules.exists()
        ):
            self.add_error(
                "category",
                "Automatic reminders use this template, and they can only send service messages. "
                "Make a separate template for marketing.",
            )
        return data


class ReminderRuleForm(forms.ModelForm):
    class Meta:
        model = ReminderRule
        fields = ["kind", "days_offset", "weekday", "send_on", "send_time", "property", "template", "channel", "is_active"]
        labels = {"kind": "When", "send_time": "At", "property": "House", "channel": "Send by"}
        widgets = {
            "kind": forms.RadioSelect,
            "channel": forms.RadioSelect,
            "send_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "send_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
        }

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        self.organisation = organisation
        self.fields["property"].queryset = Property.objects.filter(organisation=organisation)
        self.fields["property"].empty_label = "Every house"
        self.fields["template"].queryset = services.available_templates(
            organisation, category=MessageTemplate.Category.UTILITY
        )
        self.fields["template"].help_text = "Only service (utility) templates can be used for automatic messages."
        self.fields["weekday"].required = False
        self.fields["days_offset"].help_text = "0 means on the due date itself."
        self.fields["send_time"].help_text = (
            f"Nothing goes out during quiet hours ({services.quiet_hours_label()}), so pick a daytime hour."
        )

    def clean(self):
        data = super().clean()
        kind = data.get("kind")
        if kind == ReminderRule.Kind.WEEKLY and data.get("weekday") is None:
            self.add_error("weekday", "Choose the day of the week.")
        if kind == ReminderRule.Kind.ONE_OFF:
            send_on = data.get("send_on")
            if send_on is None:
                self.add_error("send_on", "Choose the date.")
            elif send_on < timezone.localdate():
                self.add_error("send_on", "Choose today or a date in the future.")
        if kind in ReminderRule.RENT_KINDS and data.get("days_offset") is None:
            self.add_error("days_offset", "Enter how many days.")
        at = data.get("send_time")
        if at is not None:
            if services.is_quiet_time(services.local_datetime(timezone.localdate(), at)):
                self.add_error(
                    "send_time",
                    f"That's within quiet hours ({services.quiet_hours_label()}), when messages are held back. "
                    "Pick a daytime hour.",
                )
        # Tidy fields that don't apply to this kind.
        if kind != ReminderRule.Kind.WEEKLY:
            data["weekday"] = None
        if kind != ReminderRule.Kind.ONE_OFF:
            data["send_on"] = None
        return data


class ConsentForm(forms.Form):
    opted_in = forms.TypedChoiceField(
        label="WhatsApp messages",
        choices=[("1", "Opted in: they agreed to get WhatsApp messages"), ("0", "Opted out: don't use WhatsApp")],
        coerce=lambda value: value == "1",
        widget=forms.RadioSelect,
    )
    source = forms.ChoiceField(label="How did they tell you?", choices=services.CONSENT_SOURCES)
    note = forms.CharField(
        label="Note", max_length=255, required=False,
        help_text="Optional, e.g. “Ticked the box on the 2026/27 application form”.",
    )
    agreed_wording = forms.BooleanField(label="They agreed to the wording above", required=False)

    def clean(self):
        data = super().clean()
        if data.get("opted_in") and not data.get("agreed_wording"):
            self.add_error(
                "agreed_wording",
                "WhatsApp needs a clear opt-in that names your business. Confirm they agreed to this wording.",
            )
        return data
