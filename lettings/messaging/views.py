"""Landlord messaging pages and the public WhatsApp webhook. The rules live in services.py."""

import hmac
import json
import logging
import re

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from core.mixins import can_edit, landlord_required
from properties.models import Property
from tenancies.models import TenancyMember, Tenant

from . import services, webhooks
from .channels import WhatsAppCloudChannel, customer_service_window_open
from .forms import ComposeForm, ConsentForm, ReminderRuleForm, TemplateForm
from .models import ConsentEvent, InboundMessage, Message, MessageTemplate, ReminderRule
from .phone import normalise_phone
from .rendering import PLACEHOLDERS, SAMPLE_CONTEXT, meta_body, placeholders_in, render_text

logger = logging.getLogger("messaging")

RECENT_FILTERS = {"failed": "Failed", "read": "Read", "delivered": "Delivered", "sent": "Sent", "cancelled": "Cancelled"}


def _int_param(request, name):
    value = request.GET.get(name, "")
    return int(value) if value.isdigit() else None


def _base_context(request, section, **extra):
    return {"section": section, "can_edit": can_edit(request), **extra}


# --- Overview ----------------------------------------------------------------------------------


@landlord_required
def home(request):
    org = request.organisation
    now = timezone.now()
    status_filter = request.GET.get("status", "")
    if status_filter not in RECENT_FILTERS:
        status_filter = ""
    recent = Message.objects.filter(organisation=org).exclude(status__in=Message.PENDING).select_related("tenant")
    if status_filter:
        recent = recent.filter(status=status_filter)
    page = Paginator(recent.order_by("-created_at", "-id"), 25).get_page(request.GET.get("page"))
    pending = (
        Message.objects.filter(organisation=org, status__in=Message.PENDING)
        .select_related("tenant", "campaign")
        .order_by("scheduled_for", "id")
    )
    inbound = (
        InboundMessage.objects.filter(organisation=org)
        .exclude(intent=InboundMessage.Intent.PAID, handled=False)
        .select_related("tenant")[:15]
    )
    context = _base_context(
        request,
        "home",
        stats=services.message_stats(org, now),
        paid_notices=list(services.paid_notices(org)[:20]),
        pending=list(pending[:20]),
        pending_count=pending.count(),
        page=page,
        status_filter=status_filter,
        filters=RECENT_FILTERS,
        inbound=inbound,
        whatsapp_live=WhatsAppCloudChannel().is_configured(),
        quiet_now=services.is_quiet_time(now),
        quiet_label=services.quiet_hours_label(),
        rules_count=ReminderRule.objects.filter(organisation=org, is_active=True).count(),
    )
    return render(request, "messaging/home.html", context)


@landlord_required
@require_POST
def inbound_handled(request, pk):
    inbound = get_object_or_404(InboundMessage, pk=pk, organisation=request.organisation)
    services.mark_inbound_handled(inbound, user=request.user)
    messages.success(request, "Marked as dealt with.")
    return redirect("messaging:home")


# --- Compose -----------------------------------------------------------------------------------


def _compose_initial(request, org):
    """Prefill from ?member=, ?tenant=, ?property=, ?audience=, ?template=, ?channel= (all org-scoped)."""
    initial = {}
    member_pk = _int_param(request, "member")
    if member_pk is not None:
        member = get_object_or_404(
            TenancyMember.objects.select_related("tenant"), pk=member_pk, tenancy__organisation=org
        )
        initial.update(audience=services.AUDIENCE_TENANT, tenant=member.tenant, member=member)
    tenant_pk = _int_param(request, "tenant")
    if tenant_pk is not None:
        initial.update(audience=services.AUDIENCE_TENANT, tenant=get_object_or_404(Tenant, pk=tenant_pk, organisation=org))
    property_pk = _int_param(request, "property")
    if property_pk is not None:
        initial.update(
            audience=services.AUDIENCE_PROPERTY, property=get_object_or_404(Property, pk=property_pk, organisation=org)
        )
    if request.GET.get("audience") in (services.AUDIENCE_ALL, services.AUDIENCE_ARREARS):
        initial["audience"] = request.GET["audience"]
    template_pk = _int_param(request, "template")
    if template_pk is not None:
        initial["template"] = get_object_or_404(services.available_templates(org), pk=template_pk)
    if request.GET.get("channel") in ("auto", "whatsapp", "email"):
        initial["channel"] = request.GET["channel"]
    return initial


def _audience(org, data, now):
    """(recipients, label) for validated compose data; ([], "") if the audience is incomplete."""
    try:
        recipients = services.audience_recipients(
            org,
            data.get("audience"),
            tenant=data.get("tenant"),
            member=data.get("member"),
            property=data.get("property"),
            on=timezone.localdate(now),
        )
    except ValueError:
        return [], ""
    label = services.describe_audience(
        data.get("audience"), tenant=data.get("tenant"), property=data.get("property"), count=len(recipients)
    )
    return recipients, label


def _when_text(moment) -> str:
    local = timezone.localtime(moment)
    return f"{services.format_date(local.date(), timezone.localdate())} at {local:%H:%M}"


@landlord_required
def compose(request):
    org = request.organisation
    now = timezone.now()
    form = ComposeForm(request.POST or None, organisation=org, now=now, initial=_compose_initial(request, org))
    preview = None
    confirm_quiet = False
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        action = request.POST.get("action", "send")
        recipients, label = _audience(org, data, now)
        send_at = data["scheduled_for"] if data["when"] == "later" else None
        if action == "send_morning":
            send_at = services.quiet_hours_end(now)
        preview = services.build_preview(
            org, recipients, template=data["template"], body=data["body"], subject=data["subject"],
            channel=data["channel"], send_at=send_at, now=now,
        )
        if not recipients:
            form.add_error(None, "There's nobody to send this to right now. Check the house has tenants on an active tenancy.")
        elif action == "send" and send_at is None and services.is_quiet_time(now):
            confirm_quiet = True
        elif action in ("send", "send_anyway", "send_morning"):
            sent = services.send_to_audience(
                org, recipients, template=data["template"], body=data["body"], subject=data["subject"],
                channel=data["channel"], scheduled_for=send_at, created_by=request.user, audience_label=label, now=now,
            )
            if send_at is None:
                services.dispatch(sent, now=now)
            outcomes = services.outcome_counts(sent)
            failed = outcomes[Message.Status.FAILED]
            waiting = outcomes[Message.Status.QUEUED] + outcomes[Message.Status.SCHEDULED]
            if send_at is not None:
                messages.success(request, f"Scheduled for {_when_text(send_at)}: {label}.")
            elif waiting:
                messages.success(request, f"Sending to {label}. {waiting} will go out within the next few minutes.")
            elif failed:
                messages.success(request, f"Sent {len(sent) - failed} of {len(sent)}.")
            else:
                messages.success(request, f"Sent to {label}.")
            if failed:
                messages.warning(
                    request,
                    f"{failed} message{'s' if failed != 1 else ''} couldn't be sent. Open {'it' if failed == 1 else 'them'} "
                    "below to see why.",
                )
            if len(sent) == 1:
                return redirect("messaging:message", pk=sent[0].pk)
            return redirect("messaging:home")
    context = _base_context(
        request,
        "compose",
        form=form,
        preview=preview,
        confirm_quiet=confirm_quiet,
        quiet_label=services.quiet_hours_label(),
        quiet_end=timezone.localtime(services.quiet_hours_end(now)),
        placeholders=PLACEHOLDERS,
    )
    return render(request, "messaging/compose.html", context)


@landlord_required
@require_POST
def compose_preview(request):
    """Live preview for the compose form (htmx). Works with partly filled forms."""
    org = request.organisation
    now = timezone.now()
    form = ComposeForm(request.POST, organisation=org, now=now)
    form.is_valid()
    data = form.cleaned_data
    recipients, _ = _audience(org, data, now)
    preview = None
    if recipients:
        send_at = data.get("scheduled_for") if data.get("when") == "later" else None
        preview = services.build_preview(
            org, recipients, template=data.get("template"), body=data.get("body") or "",
            subject=data.get("subject") or "", channel=data.get("channel") or "auto", send_at=send_at, now=now,
        )
    return render(request, "messaging/_preview.html", {"preview": preview, "form": form})


# --- Messages ----------------------------------------------------------------------------------


@landlord_required
def message_detail(request, pk):
    org = request.organisation
    msg = get_object_or_404(
        Message.objects.select_related(
            "tenant", "member", "member__tenancy__property", "template", "campaign", "rule", "rule__property",
            "created_by", "fallback_for", "in_reply_to", "charge",
        ),
        pk=pk,
        organisation=org,
    )
    siblings = []
    if msg.campaign_id:
        siblings = list(
            Message.objects.filter(campaign_id=msg.campaign_id, organisation=org)
            .select_related("tenant")
            .order_by("tenant__first_name", "id")
        )
    context = _base_context(
        request,
        "home",
        msg=msg,
        timeline=services.message_timeline(msg),
        siblings=siblings,
        pending_siblings=sum(1 for s in siblings if s.is_pending),
        replies=msg.inbound_replies.filter(organisation=org).order_by("received_at"),
    )
    return render(request, "messaging/message_detail.html", context)


@landlord_required
@require_POST
def message_cancel(request, pk):
    org = request.organisation
    msg = get_object_or_404(Message, pk=pk, organisation=org)
    reason = f"Cancelled by {request.user.get_full_name() or request.user.email}."
    if request.POST.get("scope") == "campaign" and msg.campaign_id:
        pending = Message.objects.filter(campaign_id=msg.campaign_id, organisation=org, status__in=Message.PENDING)
        count = sum(1 for m in pending if services.cancel_message(m, reason))
        messages.success(request, f"Cancelled {count} message{'s' if count != 1 else ''}.")
    elif services.cancel_message(msg, reason):
        messages.success(request, "Cancelled. This message won't be sent.")
    else:
        messages.error(request, "Too late to cancel: this message has already gone, or is being sent right now.")
    return redirect("messaging:message", pk=msg.pk)


# --- Templates ---------------------------------------------------------------------------------


@landlord_required
def template_list(request):
    org = request.organisation
    in_use = Count("rules", filter=Q(rules__organisation=org))
    own = MessageTemplate.objects.filter(organisation=org).annotate(rule_count=in_use).order_by("-is_active", "name")
    customised = set(own.exclude(key="").values_list("key", flat=True))
    builtin = (
        MessageTemplate.objects.filter(organisation__isnull=True, is_active=True)
        .annotate(rule_count=in_use)
        .order_by("name")
    )
    context = _base_context(request, "templates", own=own, builtin=builtin, customised=customised)
    return render(request, "messaging/template_list.html", context)


TEMPLATE_COPY_FIELDS = (
    "category", "subject", "body", "whatsapp_template_name", "whatsapp_language", "whatsapp_parameters",
)


@landlord_required
def template_form(request, pk=None):
    org = request.organisation
    instance = get_object_or_404(MessageTemplate, pk=pk, organisation=org) if pk is not None else None
    source = None
    initial = {}
    source_pk = _int_param(request, "from")
    if instance is None and source_pk is not None:
        source = get_object_or_404(
            MessageTemplate.objects.filter(Q(organisation=org) | Q(organisation__isnull=True)), pk=source_pk
        )
        initial = {name: getattr(source, name) for name in TEMPLATE_COPY_FIELDS}
        initial["name"] = source.name if source.is_builtin else f"{source.name} (copy)"
        initial["whatsapp_buttons"] = source.button_payloads()
    form = TemplateForm(
        request.POST or None, instance=instance or MessageTemplate(organisation=org), initial=initial
    )
    if request.method == "POST" and form.is_valid():
        template = form.save(commit=False)
        template.organisation = org
        if instance is None and source is not None:
            template.key = source.key
        template.save()
        for warning in services.template_warnings(template):
            messages.warning(request, warning)
        body_changed = "body" in form.changed_data if instance is not None else (
            source is not None and template.body != source.body
        )
        if body_changed and template.whatsapp_template_name:
            messages.warning(
                request,
                f"The wording changed, so it no longer matches the WhatsApp template “{template.whatsapp_template_name}” "
                "approved by Meta. Get the new wording approved, or clear the WhatsApp template name: until then "
                "WhatsApp sends the approved wording.",
            )
        messages.success(request, f"Template “{template.name}” saved.")
        return redirect("messaging:templates")
    body = form["body"].value() or ""
    params = [p.strip() for p in (form["whatsapp_parameters"].value() or "").split(",") if p.strip()] or placeholders_in(body)
    context = _base_context(
        request,
        "templates",
        form=form,
        template=instance,
        source=source,
        sample=render_text(body, SAMPLE_CONTEXT),
        meta_text=meta_body(body, params),
        meta_params=params,
        placeholders=PLACEHOLDERS,
    )
    return render(request, "messaging/template_form.html", context)


# --- Automatic reminders -----------------------------------------------------------------------


@landlord_required
def rule_list(request):
    org = request.organisation
    now = timezone.now()
    rules = (
        ReminderRule.objects.filter(organisation=org)
        .select_related("template", "property")
        .order_by("-is_active", "kind", "send_time", "id")
    )
    rows = [
        {"rule": rule, "summary": services.describe_rule(rule), "next_run": services.next_run_at(rule, now)}
        for rule in rules
    ]
    context = _base_context(request, "rules", rows=rows, quiet_label=services.quiet_hours_label())
    return render(request, "messaging/rule_list.html", context)


@landlord_required
def rule_form(request, pk=None):
    org = request.organisation
    if pk is not None:
        instance = get_object_or_404(ReminderRule, pk=pk, organisation=org)
        initial = {}
    else:
        instance = ReminderRule(organisation=org, created_by=request.user)
        initial = {"template": services.template_for_key(org, "rent_due_soon")}
        if request.GET.get("kind") in ReminderRule.Kind.values:
            initial["kind"] = request.GET["kind"]
    form = ReminderRuleForm(request.POST or None, instance=instance, organisation=org, initial=initial)
    if request.method == "POST" and form.is_valid():
        rule = form.save()
        messages.success(request, f"Saved: {services.describe_rule(rule)}.")
        return redirect("messaging:rules")
    context = _base_context(
        request, "rules", form=form, rule=instance if pk is not None else None, quiet_label=services.quiet_hours_label()
    )
    return render(request, "messaging/rule_form.html", context)


@landlord_required
@require_POST
def rule_toggle(request, pk):
    rule = get_object_or_404(ReminderRule, pk=pk, organisation=request.organisation)
    rule.is_active = not rule.is_active
    rule.save(update_fields=["is_active", "updated_at"])
    state = "on" if rule.is_active else "off"
    messages.success(request, f"Turned {state}: {services.describe_rule(rule)}.")
    return redirect("messaging:rules")


# --- Consent -----------------------------------------------------------------------------------


@landlord_required
def consent(request, tenant_pk):
    org = request.organisation
    tenant = get_object_or_404(Tenant, pk=tenant_pk, organisation=org)
    form = ConsentForm(request.POST or None, initial={"opted_in": "0" if tenant.whatsapp_opt_in else "1"})
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        services.record_consent(
            tenant, opted_in=data["opted_in"], source=data["source"], note=data["note"], user=request.user
        )
        if data["opted_in"]:
            messages.success(request, f"Recorded: {tenant.first_name} opted in to WhatsApp messages.")
        else:
            messages.success(request, f"Recorded: {tenant.first_name} opted out. They'll get messages by email instead.")
        return redirect("messaging:consent", tenant_pk=tenant.pk)
    context = _base_context(
        request,
        "home",
        tenant=tenant,
        form=form,
        wording=services.opt_in_wording(org),
        events=ConsentEvent.objects.filter(tenant=tenant, organisation=org).select_related("recorded_by"),
        phone=normalise_phone(tenant.phone),
        window_open=customer_service_window_open(tenant),
        recent=Message.objects.filter(tenant=tenant, organisation=org).order_by("-created_at")[:10],
    )
    return render(request, "messaging/consent.html", context)


# --- WhatsApp webhook (public) -----------------------------------------------------------------

_CHALLENGE_RE = re.compile(r"[A-Za-z0-9_\-]{1,256}")


@csrf_exempt
@require_http_methods(["GET", "POST"])
def whatsapp_webhook(request):
    """Meta's webhook: GET verifies the subscription, POST delivers statuses and messages."""
    config = settings.WHATSAPP
    if request.method == "GET":
        expected = config.get("WEBHOOK_VERIFY_TOKEN") or ""
        token = request.GET.get("hub.verify_token", "")
        challenge = request.GET.get("hub.challenge", "")
        if (
            request.GET.get("hub.mode") == "subscribe"
            and expected
            and hmac.compare_digest(token.encode(), expected.encode())
            and _CHALLENGE_RE.fullmatch(challenge)
        ):
            return HttpResponse(challenge, content_type="text/plain")
        return HttpResponseForbidden("Verification failed.", content_type="text/plain")

    raw = request.body
    secret = config.get("APP_SECRET") or ""
    if secret:
        if not webhooks.verify_signature(raw, request.headers.get("X-Hub-Signature-256", ""), secret):
            logger.warning("WhatsApp webhook rejected: bad or missing signature")
            return HttpResponseForbidden("Invalid signature.", content_type="text/plain")
    elif config.get("ACCESS_TOKEN"):
        # Live WhatsApp without an app secret: we can't tell real webhooks from forged ones.
        logger.error("WhatsApp webhook rejected: set WHATSAPP_APP_SECRET so signatures can be checked")
        return HttpResponseForbidden("Webhook signatures can't be checked.", content_type="text/plain")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return HttpResponseBadRequest("Invalid JSON.", content_type="text/plain")
    try:
        webhooks.process_payload(payload)
    except Exception:
        # Answer 200 anyway: Meta retries failures for days and may switch the webhook off.
        logger.exception("WhatsApp webhook processing failed")
    return HttpResponse("OK", content_type="text/plain")
