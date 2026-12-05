"""Demo messaging data for the demo organisation. Safe to run repeatedly.

Creates the built-in templates, two rent reminder rules (3 days before rent is due at 10:00;
3 days overdue at 11:00), WhatsApp opt-ins for most current tenants (with an audit trail), a few
sent/delivered/read reminders, one scheduled house message, a "says they've paid" notice and a
tenant's question. Call ``seed(organisation)`` from ``core``'s ``seed_demo`` after the tenancies
and payments exist.
"""

from datetime import time, timedelta

from django.db import transaction
from django.utils import timezone

from core.utils import format_eur
from ledger.models import Charge
from ledger.services import arrears

from . import services
from .defaults import ensure_builtin_templates
from .models import Campaign, InboundMessage, Message, MessageTemplate, ReminderRule
from .phone import normalise_phone

Status = Message.Status


def _next_weekday(day):
    day += timedelta(days=1)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


@transaction.atomic
def seed(organisation, now=None):
    now = now or timezone.now()
    today = timezone.localdate(now)
    ensure_builtin_templates()
    templates = {t.key: t for t in MessageTemplate.objects.filter(organisation__isnull=True)}
    membership = organisation.memberships.select_related("user").first()
    landlord = membership.user if membership else None

    # Automatic rent reminders.
    for kind, days, at, key in (
        (ReminderRule.Kind.RENT_DUE_BEFORE, 3, time(10, 0), "rent_due_soon"),
        (ReminderRule.Kind.RENT_OVERDUE, 3, time(11, 0), "rent_overdue"),
    ):
        ReminderRule.objects.get_or_create(
            organisation=organisation,
            kind=kind,
            days_offset=days,
            defaults={"send_time": at, "template": templates[key], "created_by": landlord},
        )

    # WhatsApp opt-ins for most current tenants (every fourth one hasn't, to show email fallback).
    recipients = services.audience_recipients(organisation, services.AUDIENCE_ALL, on=today)
    for index, recipient in enumerate(recipients):
        tenant = recipient.tenant
        if index % 4 == 3 or not normalise_phone(tenant.phone) or tenant.consent_events.exists():
            continue
        services.record_consent(
            tenant,
            opted_in=True,
            source="Application or lease form",
            note="Ticked the WhatsApp box on the application form.",
            user=landlord,
            now=now - timedelta(days=95),
        )

    # Last week's "rent due soon" reminders with delivery receipts.
    sent_at = services.local_datetime(today - timedelta(days=7), time(10, 0))
    outcomes = [Status.READ, Status.READ, Status.DELIVERED, Status.READ, Status.SENT]
    for index, (recipient, outcome) in enumerate(zip(recipients, outcomes)):
        key = f"demo:{organisation.pk}:reminder:{recipient.tenant.pk}"
        if recipient.member is None or Message.objects.filter(dedupe_key=key).exists():
            continue
        charge = (
            Charge.objects.filter(member=recipient.member, kind=Charge.Kind.RENT, due_date__lte=today)
            .order_by("-due_date")
            .first()
        )
        if charge is None:
            continue
        message = services.queue_message(
            organisation, recipient.tenant, member=recipient.member, template=templates["rent_due_soon"],
            channel="whatsapp",
            extra={"amount_due": format_eur(charge.amount), "due_date": services.format_date(charge.due_date)},
            scheduled_for=sent_at, status=Status.SCHEDULED, dedupe_key=key, now=sent_at,
        )
        if message.status == Status.FAILED:
            continue
        message.status = outcome if message.channel == "whatsapp" else Status.SENT
        message.sent_at = sent_at
        message.provider_message_id = f"demo-{organisation.pk}-{message.pk}"
        if message.status in (Status.DELIVERED, Status.READ):
            message.delivered_at = sent_at + timedelta(minutes=1)
        if message.status == Status.READ:
            message.read_at = sent_at + timedelta(minutes=20 + 13 * index)
        message.save()

    # One scheduled house message: an inspection notice for the first house, next weekday at 10:00.
    if recipients and recipients[0].member is not None:
        house = recipients[0].member.tenancy.property
        housemates = services.audience_recipients(organisation, services.AUDIENCE_PROPERTY, property=house, on=today)
        campaign, _ = Campaign.objects.get_or_create(
            organisation=organisation,
            name="Inspection notice",
            defaults={
                "audience": services.describe_audience(
                    services.AUDIENCE_PROPERTY, property=house, count=len(housemates)
                ),
                "created_by": landlord,
                "created_at": now,
            },
        )
        send_at = services.local_datetime(_next_weekday(today), time(10, 0))
        for recipient in housemates:
            services.queue_message(
                organisation, recipient.tenant, member=recipient.member, template=templates["inspection_notice"],
                scheduled_for=send_at, status=Status.SCHEDULED, campaign=campaign, created_by=landlord,
                dedupe_key=f"demo:{organisation.pk}:house:{recipient.tenant.pk}", now=now,
            )

    # A tenant who owes rent tapped "I've paid" on a reminder this morning.
    owing = arrears(organisation, as_of=today)
    if owing:
        member = owing[0].member
        received = now - timedelta(hours=2)
        inbound, created = InboundMessage.objects.get_or_create(
            wa_message_id=f"wamid.demo-{organisation.pk}-paid-{member.tenant.pk}",
            defaults={
                "organisation": organisation,
                "tenant": member.tenant,
                "from_phone": normalise_phone(member.tenant.phone),
                "profile_name": member.tenant.first_name,
                "message_type": "button",
                "body": "I've paid",
                "button_payload": "I_PAID",
                "intent": InboundMessage.Intent.PAID,
                "received_at": received,
            },
        )
        if created:
            reply = services.queue_reply(inbound, services.PAID_REPLY, now=received)
            Message.objects.filter(pk=reply.pk).update(
                status=Status.READ, sent_at=received, delivered_at=received, read_at=received + timedelta(minutes=2),
                provider_message_id=f"demo-{organisation.pk}-reply-{reply.pk}",
            )

    # And a question from another house.
    others = [r for r in recipients if r.member is not None and recipients and r.member.tenancy.property_id != (
        recipients[0].member.tenancy.property_id if recipients[0].member else None
    )]
    if others:
        tenant = others[0].tenant
        InboundMessage.objects.get_or_create(
            wa_message_id=f"wamid.demo-{organisation.pk}-question-{tenant.pk}",
            defaults={
                "organisation": organisation,
                "tenant": tenant,
                "from_phone": normalise_phone(tenant.phone),
                "profile_name": tenant.first_name,
                "message_type": "text",
                "body": "Hi, the kitchen light has stopped working. Could someone take a look this week? Thanks!",
                "received_at": now - timedelta(hours=5),
            },
        )
