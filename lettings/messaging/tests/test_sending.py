from datetime import date, time, timedelta
from decimal import Decimal
from unittest import mock

import requests
from django.core import mail
from django.test import TestCase, override_settings

from core.testing import make_landlord, make_tenancy
from ledger.services import record_payment
from messaging import services
from messaging.models import Message, ReminderRule

from .helpers import WHATSAPP_LIVE, builtin, dublin, graph_response, opt_in

Status = Message.Status


class QuietHoursTests(TestCase):
    def test_quiet_hours_wrap_midnight(self):
        self.assertTrue(services.is_quiet_time(dublin(2026, 12, 7, 21, 0)))
        self.assertTrue(services.is_quiet_time(dublin(2026, 12, 7, 23, 30)))
        self.assertTrue(services.is_quiet_time(dublin(2026, 12, 8, 8, 59)))
        self.assertFalse(services.is_quiet_time(dublin(2026, 12, 8, 9, 0)))
        self.assertFalse(services.is_quiet_time(dublin(2026, 12, 7, 20, 59)))

    def test_quiet_hours_end(self):
        self.assertEqual(services.quiet_hours_end(dublin(2026, 12, 7, 22, 15)), dublin(2026, 12, 8, 9, 0))
        self.assertEqual(services.quiet_hours_end(dublin(2026, 12, 8, 3, 0)), dublin(2026, 12, 8, 9, 0))

    @override_settings(MESSAGING_QUIET_HOURS=(0, 0))
    def test_no_quiet_hours(self):
        self.assertFalse(services.is_quiet_time(dublin(2026, 12, 7, 23, 0)))


class SendingTestCase(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=Decimal("1000.00"))
        self.a, self.b = list(self.tenancy.members.order_by("id"))


class QueueAndSendTests(SendingTestCase):
    def test_scheduled_messages_are_held_during_quiet_hours(self):
        night = dublin(2026, 11, 10, 22, 30)
        scheduled = services.schedule_message(self.org, self.a.tenant, night, template=builtin("bin_day"), now=night)
        queued = services.queue_message(self.org, self.b.tenant, body="Water is back on.", now=night)
        self.assertEqual((scheduled.status, queued.status), (Status.SCHEDULED, Status.QUEUED))
        summary = services.send_due_messages(night + timedelta(minutes=1))
        self.assertEqual((summary.sent, summary.held), (1, 1))
        scheduled.refresh_from_db()
        queued.refresh_from_db()
        self.assertEqual(scheduled.status, Status.SCHEDULED)
        self.assertEqual(queued.status, Status.SENT)
        services.send_due_messages(dublin(2026, 11, 11, 9, 1))
        scheduled.refresh_from_db()
        self.assertEqual(scheduled.status, Status.SENT)
        self.assertEqual(len(mail.outbox), 2)

    def test_future_messages_wait(self):
        now = dublin(2026, 11, 10, 12)
        message = services.queue_message(self.org, self.a.tenant, body="Hi", scheduled_for=now + timedelta(hours=2), now=now)
        self.assertEqual(message.status, Status.SCHEDULED)
        self.assertEqual(services.send_due_messages(now).sent, 0)
        self.assertEqual(services.send_due_messages(now + timedelta(hours=2)).sent, 1)

    def test_unreachable_tenant_gets_a_failed_message_with_reason(self):
        self.a.tenant.email = ""
        self.a.tenant.save()
        message = services.queue_message(self.org, self.a.tenant, body="Hi")
        self.assertEqual(message.status, Status.FAILED)
        self.assertIn("no email address", message.error)

    def test_queue_rejects_other_organisations_tenants(self):
        _, other_org = make_landlord(email="other@example.com", org_name="Other")
        with self.assertRaises(ValueError):
            services.queue_message(other_org, self.a.tenant, body="Hi")

    def test_dedupe_key_returns_existing_message(self):
        first = services.queue_message(self.org, self.a.tenant, body="Hi", dedupe_key="k1")
        second = services.queue_message(self.org, self.a.tenant, body="Different", dedupe_key="k1")
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(Message.objects.count(), 1)

    def test_a_claimed_message_is_not_sent_twice(self):
        now = dublin(2026, 11, 10, 12)
        message = services.queue_message(self.org, self.a.tenant, body="Hi", now=now)
        Message.objects.filter(pk=message.pk).update(locked_until=now + timedelta(minutes=3))
        self.assertEqual(services.send_due_messages(now).sent, 0)
        self.assertEqual(services.send_message(message, now=now), Status.QUEUED)
        self.assertEqual(len(mail.outbox), 0)
        # An abandoned lease expires.
        self.assertEqual(services.send_due_messages(now + timedelta(minutes=6)).sent, 1)

    def test_cancel(self):
        message = services.queue_message(self.org, self.a.tenant, body="Hi", scheduled_for=dublin(2030, 1, 1),
                                         now=dublin(2026, 11, 10))
        self.assertTrue(services.cancel_message(message, "Changed my mind"))
        self.assertEqual(message.status, Status.CANCELLED)
        self.assertFalse(services.cancel_message(message))

    def test_send_to_audience_creates_a_campaign_and_dispatch_sends(self):
        now = dublin(2026, 11, 10, 12)
        recipients = services.audience_recipients(self.org, services.AUDIENCE_PROPERTY,
                                                  property=self.tenancy.property, on=now.date())
        messages = services.send_to_audience(self.org, recipients, template=builtin("bin_day"), now=now,
                                             audience_label="Everyone at 1 Test Street (2 tenants)")
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0].campaign, messages[1].campaign)
        self.assertEqual(messages[0].campaign.name, "Bin day")
        services.dispatch(messages, now=now)
        self.assertEqual(Message.objects.filter(status=Status.SENT).count(), 2)


@override_settings(WHATSAPP=WHATSAPP_LIVE)
class WhatsAppRetryAndFallbackTests(SendingTestCase):
    def setUp(self):
        super().setUp()
        opt_in(self.a.tenant)
        self.now = dublin(2026, 11, 10, 12)
        self.message = services.queue_message(self.org, self.a.tenant, member=self.a, template=builtin("rent_due_soon"),
                                              channel="whatsapp", now=self.now)
        self.assertEqual(self.message.channel, "whatsapp")

    @mock.patch("messaging.channels.whatsapp.requests.post")
    def test_success(self, post):
        post.return_value = graph_response(200, {"messages": [{"id": "wamid.OK"}]})
        self.assertEqual(services.send_due_messages(self.now).sent, 1)
        self.message.refresh_from_db()
        self.assertEqual((self.message.status, self.message.provider_message_id), (Status.SENT, "wamid.OK"))
        self.assertEqual(self.message.recipient, "+353851234567")

    @mock.patch("messaging.channels.whatsapp.requests.post")
    def test_one_retry_then_email_fallback(self, post):
        post.side_effect = requests.Timeout("slow")
        summary = services.send_due_messages(self.now)
        self.assertEqual(summary.retrying, 1)
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, Status.QUEUED)
        self.assertEqual(self.message.attempts, 1)
        self.assertEqual(self.message.scheduled_for, self.now + timedelta(minutes=5))
        self.assertEqual(services.send_due_messages(self.now + timedelta(minutes=1)).sent, 0)  # not yet

        summary = services.send_due_messages(self.now + timedelta(minutes=6))
        self.assertEqual(summary.failed, 1)
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, Status.FAILED)
        fallback = self.message.fallbacks.get()
        self.assertEqual((fallback.channel, fallback.status), ("email", Status.SENT))
        self.assertEqual(mail.outbox[-1].to, [self.a.tenant.email])
        self.assertEqual(post.call_count, 2)

    @mock.patch("messaging.channels.whatsapp.requests.post")
    def test_permanent_failure_falls_back_straight_away(self, post):
        post.return_value = graph_response(400, {"error": {"code": 131026, "message": "Message undeliverable"}})
        services.send_due_messages(self.now)
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, Status.FAILED)
        self.assertIn("131026", self.message.error)
        self.assertEqual(self.message.fallbacks.get().status, Status.SENT)
        self.assertEqual(post.call_count, 1)

    @mock.patch("messaging.channels.whatsapp.requests.post")
    def test_opted_out_before_sending_goes_by_email(self, post):
        self.a.tenant.whatsapp_opt_in = False
        self.a.tenant.save()
        services.send_due_messages(self.now)
        post.assert_not_called()
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, Status.FAILED)
        self.assertEqual(self.message.fallbacks.get().channel, "email")
        self.assertEqual(len(mail.outbox), 1)

    @mock.patch("messaging.channels.whatsapp.requests.post")
    def test_no_fallback_without_email(self, post):
        post.return_value = graph_response(400, {"error": {"code": 131026, "message": "Undeliverable"}})
        self.a.tenant.email = ""
        self.a.tenant.save()
        with self.assertLogs("messaging", "INFO") as logs:
            services.send_due_messages(self.now)
        self.assertIn("no email address", logs.output[-1])
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, Status.FAILED)
        self.assertFalse(self.message.fallbacks.exists())


class ReminderCancelledWhenPaidTests(SendingTestCase):
    def test_paid_before_sending(self):
        rule = ReminderRule.objects.create(organisation=self.org, kind=ReminderRule.Kind.RENT_DUE_BEFORE, days_offset=3,
                                           send_time=time(10, 0), template=builtin("rent_due_soon"))
        night = dublin(2026, 10, 29, 22, 0)  # rule ran late; message held for quiet hours
        services.run_reminder_rules(night)
        message = Message.objects.get(member=self.a)
        record_payment(self.org, amount=Decimal("1500.00"), received_on=date(2026, 10, 30), member=self.a)
        services.send_due_messages(dublin(2026, 10, 30, 9, 5))
        message.refresh_from_db()
        self.assertEqual(message.status, Status.CANCELLED)
        self.assertIn("paid", message.error)
        self.assertEqual(Message.objects.get(member=self.b).status, Status.SENT)

    def test_stale_reminders_are_dropped(self):
        rule = ReminderRule.objects.create(organisation=self.org, kind=ReminderRule.Kind.RENT_OVERDUE, days_offset=3,
                                           send_time=time(11, 0), template=builtin("rent_overdue"))
        services.run_rule(rule, dublin(2026, 11, 4, 11, 5))
        # The worker was down for two days.
        services.send_due_messages(dublin(2026, 11, 6, 12, 0))
        self.assertEqual(Message.objects.count(), 2)
        for message in Message.objects.all():
            self.assertEqual(message.status, Status.CANCELLED)
            self.assertIn("more than a day late", message.error)
        self.assertEqual(len(mail.outbox), 0)

    def test_due_soon_reminder_not_sent_after_the_due_date(self):
        rule = ReminderRule.objects.create(organisation=self.org, kind=ReminderRule.Kind.RENT_DUE_BEFORE, days_offset=1,
                                           send_time=time(10, 0), template=builtin("rent_due_soon"))
        services.run_rule(rule, dublin(2026, 10, 31, 20, 55))  # created just before quiet hours
        services.send_due_messages(dublin(2026, 11, 1, 9, 5))  # still fine on the due date itself
        self.assertEqual(set(Message.objects.values_list("status", flat=True)), {Status.SENT})
        Message.objects.update(status=Status.SCHEDULED)
        services.send_due_messages(dublin(2026, 11, 2, 9, 5))
        self.assertIn("due date passed", Message.objects.first().error)

    def test_rule_switched_off_before_sending(self):
        rule = ReminderRule.objects.create(organisation=self.org, kind=ReminderRule.Kind.RENT_DUE_BEFORE, days_offset=3,
                                           send_time=time(10, 0), template=builtin("rent_due_soon"))
        services.run_reminder_rules(dublin(2026, 10, 29, 22, 0))
        rule.is_active = False
        rule.save()
        services.send_due_messages(dublin(2026, 10, 30, 9, 5))
        self.assertEqual(set(Message.objects.values_list("status", flat=True)), {Status.CANCELLED})


class IntegrationServiceTests(SendingTestCase):
    def test_notify_payment_received(self):
        from messaging.models import InboundMessage

        notice = InboundMessage.objects.create(organisation=self.org, tenant=self.a.tenant, wa_message_id="wamid.p",
                                               intent=InboundMessage.Intent.PAID)
        payment = record_payment(self.org, amount=Decimal("500.00"), received_on=date(2026, 11, 2), member=self.a)
        now = dublin(2026, 11, 2, 14)
        message = services.notify_payment_received(payment, now=now)
        self.assertIn("€500.00", message.body)
        self.assertIn("has arrived in our account", message.body)
        self.assertIn("From Test Lets.", message.body)
        self.assertEqual(message.status, Status.SCHEDULED)
        notice.refresh_from_db()
        self.assertTrue(notice.handled)
        # Once per payment.
        self.assertEqual(services.notify_payment_received(payment, now=now).pk, message.pk)
        services.send_due_messages(now)
        self.assertEqual(mail.outbox[-1].subject, "Payment received, thank you")

    def test_payment_without_a_tenant_is_ignored(self):
        payment = record_payment(self.org, amount=Decimal("50.00"), received_on=date(2026, 11, 2), payer_name="Unknown")
        self.assertIsNone(services.notify_payment_received(payment))

    def test_tenant_history_only_shows_what_was_sent(self):
        now = dublin(2026, 11, 10, 12)
        sent = services.queue_message(self.org, self.a.tenant, body="Sent one", now=now)
        services.dispatch([sent], now=now)
        services.queue_message(self.org, self.a.tenant, body="Later", scheduled_for=now + timedelta(days=1), now=now)
        services.queue_message(self.org, self.b.tenant, body="Someone else", now=now)
        self.assertEqual([m.body for m in services.tenant_message_history(self.a.tenant)], ["Sent one"])

    def test_member_must_belong_to_the_tenant(self):
        with self.assertRaises(ValueError):
            services.queue_message(self.org, self.a.tenant, member=self.b, body="Hi")

    @override_settings(WHATSAPP=WHATSAPP_LIVE)
    @mock.patch("messaging.channels.whatsapp.requests.post")
    def test_outcome_counts_credit_email_copies(self, post):
        post.return_value = graph_response(400, {"error": {"code": 131026, "message": "Undeliverable"}})
        opt_in(self.a.tenant)
        now = dublin(2026, 11, 10, 12)
        messages = [
            services.queue_message(self.org, self.a.tenant, template=builtin("bin_day"), channel="whatsapp", now=now),
            services.queue_message(self.org, self.b.tenant, template=builtin("bin_day"), now=now),
        ]
        services.dispatch(messages, now=now)
        self.assertEqual(services.outcome_counts(messages), {Status.SENT: 2})
