from datetime import timedelta
from unittest import mock

import requests
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from messaging import services
from messaging.channels import (
    EmailChannel,
    NotAllowed,
    NotConfigured,
    PermanentFailure,
    SmsChannel,
    TemporaryFailure,
    WhatsAppCloudChannel,
)
from messaging.models import InboundMessage, Message

from .helpers import WHATSAPP_DEV, WHATSAPP_LIVE, builtin, graph_response, landlord_with_house, opt_in


class ChannelChoiceTests(TestCase):
    def setUp(self):
        self.user, self.org, self.tenancy = landlord_with_house()
        self.tenant = self.tenancy.members.order_by("id").first().tenant

    def test_no_whatsapp_without_opt_in(self):
        self.tenant.preferred_channel = "whatsapp"
        self.tenant.save()
        choice = services.choose_channel(self.tenant, "whatsapp")
        self.assertEqual(choice.channel, "email")
        self.assertIn("opted in", choice.note)
        self.assertEqual(services.choose_channel(self.tenant, "preferred").channel, "email")

    def test_opted_in_tenant_gets_whatsapp_in_e164(self):
        opt_in(self.tenant, phone="085 123 4567")
        choice = services.choose_channel(self.tenant, "preferred")
        self.assertEqual((choice.channel, choice.address), ("whatsapp", "+353851234567"))

    def test_explicit_email_preference(self):
        opt_in(self.tenant)
        self.assertEqual(services.choose_channel(self.tenant, "email").channel, "email")

    def test_falls_back_to_whatsapp_when_no_email(self):
        opt_in(self.tenant)
        self.tenant.email = ""
        self.tenant.save()
        choice = services.choose_channel(self.tenant, "email")
        self.assertEqual(choice.channel, "whatsapp")
        self.assertIn("No email address", choice.note)

    def test_unreachable(self):
        self.tenant.email = ""
        self.tenant.save()
        choice = services.choose_channel(self.tenant, "preferred")
        self.assertIsNone(choice.channel)
        self.assertIn("no email address", choice.note)

    def test_opted_in_but_invalid_phone_gets_email(self):
        opt_in(self.tenant, phone="not a number")
        self.assertEqual(services.choose_channel(self.tenant, "whatsapp").channel, "email")

    def test_sms_only_when_configured(self):
        self.tenant.preferred_channel = "sms"
        self.tenant.save()
        self.assertEqual(services.choose_channel(self.tenant).channel, "email")
        sms = {"PROVIDER": "twilio", "ACCOUNT_SID": "AC1", "AUTH_TOKEN": "x", "FROM": "TestLets"}
        with self.settings(SMS=sms):
            self.assertEqual(services.choose_channel(self.tenant).channel, "sms")

    def test_free_text_goes_by_email_outside_the_window(self):
        opt_in(self.tenant)
        choice = services.plan_channel(self.tenant, "whatsapp", template=None)
        self.assertEqual(choice.channel, "email")
        self.assertIn("24 hours", choice.note)
        # An approved template is fine outside the window.
        self.assertEqual(services.plan_channel(self.tenant, "whatsapp", template=builtin("bin_day")).channel, "whatsapp")
        # Free text is fine once the tenant has messaged us.
        InboundMessage.objects.create(tenant=self.tenant, organisation=self.org, wa_message_id="wamid.in1",
                                      received_at=timezone.now() - timedelta(hours=2))
        self.assertEqual(services.plan_channel(self.tenant, "whatsapp").channel, "whatsapp")


@override_settings(WHATSAPP=WHATSAPP_LIVE)
class WhatsAppChannelTests(TestCase):
    def setUp(self):
        self.user, self.org, self.tenancy = landlord_with_house()
        self.member = self.tenancy.members.order_by("id").first()
        self.tenant = opt_in(self.member.tenant, phone="085 123 4567")
        self.template = builtin("rent_due_soon")

    def make(self, **kwargs):
        kwargs.setdefault("template", self.template)
        kwargs.setdefault("channel", "whatsapp")
        return services.queue_message(self.org, self.tenant, member=self.member, **kwargs)

    def test_template_payload(self):
        message = self.make()
        payload = WhatsAppCloudChannel().build_payload(message)
        self.assertEqual(payload["to"], "353851234567")
        self.assertEqual(payload["type"], "template")
        template = payload["template"]
        self.assertEqual(template["name"], "lettings_rent_due_soon")
        self.assertEqual(template["language"], {"code": "en_GB"})
        body, button = template["components"]
        values = [p["text"] for p in body["parameters"]]
        self.assertEqual(values[0], self.tenant.first_name)
        self.assertEqual(values[1], "Test Lets")
        self.assertEqual(len(values), len(self.template.parameter_names()))
        self.assertTrue(all("\n" not in v and v for v in values))
        self.assertEqual(button, {"type": "button", "sub_type": "quick_reply", "index": "0",
                                  "parameters": [{"type": "payload", "payload": "I_PAID"}]})

    def test_inside_the_window_sends_free_interactive_message(self):
        InboundMessage.objects.create(tenant=self.tenant, organisation=self.org, wa_message_id="wamid.in2",
                                      received_at=timezone.now() - timedelta(hours=1))
        payload = WhatsAppCloudChannel().build_payload(self.make())
        self.assertEqual(payload["type"], "interactive")
        self.assertEqual(payload["interactive"]["action"]["buttons"][0]["reply"], {"id": "I_PAID", "title": "I've paid"})
        text = WhatsAppCloudChannel().build_payload(self.make(template=None, body="Plumber due Thursday"))
        self.assertEqual(text["type"], "text")
        self.assertEqual(text["text"]["body"], "Plumber due Thursday")

    def test_free_text_outside_window_is_not_allowed(self):
        message = self.make(template=None, body="Hello {first_name}")
        message.channel = "whatsapp"  # e.g. queued earlier while the window was open
        with self.assertRaises(NotAllowed):
            WhatsAppCloudChannel().build_payload(message)

    def test_no_opt_in_is_not_allowed(self):
        message = self.make()
        self.tenant.whatsapp_opt_in = False
        self.tenant.save()
        message.refresh_from_db()
        with self.assertRaises(NotAllowed):
            WhatsAppCloudChannel().build_payload(message)

    @mock.patch("messaging.channels.whatsapp.requests.post")
    def test_send_posts_to_graph_api(self, post):
        post.return_value = graph_response(200, {"messages": [{"id": "wamid.ABC"}]})
        message = self.make()
        self.assertEqual(WhatsAppCloudChannel().send(message), "wamid.ABC")
        url = post.call_args.args[0]
        self.assertEqual(url, "https://graph.facebook.com/v23.0/1234567890/messages")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer test-token")
        self.assertEqual(post.call_args.kwargs["json"]["messaging_product"], "whatsapp")

    @mock.patch("messaging.channels.whatsapp.requests.post")
    def test_error_classification(self, post):
        message = self.make()
        channel = WhatsAppCloudChannel()
        post.return_value = graph_response(400, {"error": {"code": 131026, "message": "Message undeliverable"}})
        with self.assertRaises(PermanentFailure) as caught:
            channel.send(message)
        self.assertIn("131026", str(caught.exception))
        post.return_value = graph_response(429, {"error": {"code": 130429, "message": "Rate limit hit"}})
        with self.assertRaises(TemporaryFailure):
            channel.send(message)
        post.return_value = graph_response(503, {})
        with self.assertRaises(TemporaryFailure):
            channel.send(message)
        post.side_effect = requests.ConnectionError("boom")
        with self.assertRaises(TemporaryFailure):
            channel.send(message)

    @override_settings(WHATSAPP=WHATSAPP_DEV)
    @mock.patch("messaging.channels.whatsapp.requests.post")
    def test_dev_mode_logs_instead_of_sending(self, post):
        message = self.make()
        with self.assertLogs("messaging", level="INFO") as logs:
            provider_id = WhatsAppCloudChannel().send(message)
        self.assertTrue(provider_id.startswith("dev-wamid-"))
        post.assert_not_called()
        self.assertIn("lettings_rent_due_soon", "\n".join(logs.output))

    def test_token_without_phone_number_id(self):
        config = dict(WHATSAPP_LIVE, PHONE_NUMBER_ID="")
        with self.assertRaises(NotConfigured):
            WhatsAppCloudChannel(config).send(self.make())


class EmailAndSmsChannelTests(TestCase):
    def setUp(self):
        self.user, self.org, self.tenancy = landlord_with_house()
        self.org.contact_email = "hello@testlets.ie"
        self.org.save()
        self.member = self.tenancy.members.order_by("id").first()

    def test_email_from_the_business_with_reply_to(self):
        message = services.queue_message(
            self.org, self.member.tenant, member=self.member, template=builtin("bin_day"), channel="email"
        )
        provider_id = EmailChannel().send(message)
        self.assertTrue(provider_id)
        sent = mail.outbox[-1]
        self.assertEqual(sent.to, [self.member.tenant.email])
        self.assertIn("Test Lets", sent.from_email)
        self.assertEqual(sent.reply_to, ["hello@testlets.ie"])
        self.assertIn("bins at 1 Test Street", sent.body)
        self.assertEqual(sent.subject, "Bins out tonight at 1 Test Street")

    def test_email_without_address(self):
        message = Message(organisation=self.org, tenant=self.member.tenant, body="x", channel="email")
        self.member.tenant.email = ""
        with self.assertRaises(PermanentFailure):
            EmailChannel().recipient_for(message)

    def test_sms_not_configured(self):
        message = Message(organisation=self.org, tenant=self.member.tenant, body="x", channel="sms")
        with self.assertRaises(NotConfigured):
            SmsChannel({}).send(message)

    @mock.patch("messaging.channels.sms.requests.post")
    def test_sms_via_twilio(self, post):
        post.return_value = graph_response(201, {"sid": "SM123"})
        config = {"PROVIDER": "twilio", "ACCOUNT_SID": "AC1", "AUTH_TOKEN": "tok", "FROM": "TestLets"}
        message = Message(organisation=self.org, tenant=self.member.tenant, body="Bins tonight", channel="sms",
                          recipient="+353850000000")
        self.assertEqual(SmsChannel(config).send(message), "SM123")
        self.assertEqual(post.call_args.kwargs["data"], {"To": "+353850000000", "From": "TestLets", "Body": "Bins tonight"})
