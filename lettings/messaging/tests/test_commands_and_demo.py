from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings

from messaging import demo
from messaging.defaults import DEFAULT_TEMPLATES, ensure_builtin_templates
from messaging.models import Campaign, ConsentEvent, InboundMessage, Message, MessageTemplate, ReminderRule

from .helpers import WHATSAPP_DEV, landlord_with_house


@override_settings(WHATSAPP=WHATSAPP_DEV)
class CommandTests(TestCase):
    def test_messaging_tick(self):
        out = StringIO()
        call_command("messaging_tick", stdout=out)
        self.assertIn("Reminders:", out.getvalue())
        self.assertIn("Sending:", out.getvalue())

    def test_messaging_worker_stops_after_max_passes(self):
        out = StringIO()
        with mock.patch("messaging.management.commands.messaging_worker.close_old_connections"), \
                mock.patch("messaging.management.commands.messaging_worker.tick", return_value=("r", "s")) as tick:
            call_command("messaging_worker", max_passes=2, interval=1, stdout=out)
        self.assertEqual(tick.call_count, 2)
        self.assertIn("stopped", out.getvalue())

    def test_worker_survives_a_failing_pass(self):
        with mock.patch("messaging.management.commands.messaging_worker.close_old_connections"), \
                mock.patch("messaging.management.commands.messaging_worker.tick", side_effect=RuntimeError("db down")), \
                self.assertLogs("messaging", level="ERROR"):
            call_command("messaging_worker", max_passes=1, interval=1, stdout=StringIO())


@override_settings(WHATSAPP=WHATSAPP_DEV)
class DefaultsAndDemoTests(TestCase):
    def test_builtin_templates_exist_and_are_idempotent(self):
        keys = set(MessageTemplate.objects.filter(organisation__isnull=True).values_list("key", flat=True))
        self.assertEqual(keys, {t["key"] for t in DEFAULT_TEMPLATES})
        ensure_builtin_templates()
        self.assertEqual(MessageTemplate.objects.filter(organisation__isnull=True).count(), len(DEFAULT_TEMPLATES))

    def test_builtin_wording_follows_whatsapp_rules(self):
        from messaging.rendering import PLACEHOLDERS, placeholders_in

        for spec in DEFAULT_TEMPLATES:
            with self.subTest(key=spec["key"]):
                body = spec["body"]
                self.assertLessEqual(len(body), 1024)
                self.assertFalse(body.startswith("{") or body.rstrip().endswith("}"))
                used = placeholders_in(body)
                self.assertTrue(set(used) <= set(PLACEHOLDERS))
                self.assertEqual(set(spec["whatsapp_parameters"].split(",")), set(used))

    def test_demo_seed_is_idempotent(self):
        user, org, tenancy = landlord_with_house(tenants=4)
        demo.seed(org)
        counts = (ReminderRule.objects.count(), Message.objects.count(), Campaign.objects.count(),
                  InboundMessage.objects.count(), ConsentEvent.objects.count())
        self.assertEqual(counts[0], 2)
        self.assertGreater(counts[1], 0)
        self.assertEqual(ConsentEvent.objects.filter(opted_in=True).count(), 3)  # every fourth tenant hasn't
        self.assertTrue(Message.objects.filter(status__in=["read", "delivered"]).exists())
        self.assertTrue(Message.objects.filter(status="scheduled", campaign__isnull=False).exists())
        demo.seed(org)
        self.assertEqual(
            counts,
            (ReminderRule.objects.count(), Message.objects.count(), Campaign.objects.count(),
             InboundMessage.objects.count(), ConsentEvent.objects.count()),
        )
