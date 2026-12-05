import json
from unittest import mock

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from messaging import services
from messaging.models import ConsentEvent, InboundMessage, Message
from messaging.webhooks import sign, verify_signature

from .helpers import (
    WHATSAPP_DEV,
    WHATSAPP_LIVE,
    builtin,
    graph_response,
    landlord_with_house,
    opt_in,
    quiet_expected_logs,
)

URL = reverse("messaging:whatsapp_webhook")


def envelope(value, phone_number_id="1234567890"):
    value = {"messaging_product": "whatsapp", "metadata": {"phone_number_id": phone_number_id}, **value}
    return {"object": "whatsapp_business_account", "entry": [{"id": "WABA", "changes": [{"field": "messages", "value": value}]}]}


def inbound(wa_id="353851234567", text=None, button=None, msg_id="wamid.IN1", context=None, user_id=None,
            include_from=True):
    msg = {"id": msg_id, "timestamp": str(int(timezone.now().timestamp()))}
    if include_from:
        msg["from"] = wa_id
    if user_id:
        msg["from_user_id"] = user_id
    if button:
        msg.update(type="button", button={"payload": button, "text": "I've paid"})
    else:
        msg.update(type="text", text={"body": text or "Hello"})
    if context:
        msg["context"] = {"from": "35312345", "id": context}
    contact = {"profile": {"name": "Aoife"}}
    if include_from:
        contact["wa_id"] = wa_id
    if user_id:
        contact["user_id"] = user_id
    return envelope({"contacts": [contact], "messages": [msg]})


def statuses(*items):
    return envelope({"statuses": list(items)})


@override_settings(WHATSAPP=WHATSAPP_LIVE, MESSAGING_QUIET_HOURS=(0, 0))
class WebhookTestCase(TestCase):
    secret = WHATSAPP_LIVE["APP_SECRET"]

    def setUp(self):
        quiet_expected_logs(self)
        self.user, self.org, self.tenancy = landlord_with_house()
        self.member = self.tenancy.members.order_by("id").first()
        self.tenant = opt_in(self.member.tenant, phone="085 123 4567")

    def post(self, payload, secret=None, signature=None):
        body = json.dumps(payload).encode()
        header = signature if signature is not None else sign(body, secret or self.secret)
        return self.client.post(URL, body, content_type="application/json", headers={"X-Hub-Signature-256": header})


class VerificationTests(WebhookTestCase):
    def test_get_verification(self):
        ok = self.client.get(URL, {"hub.mode": "subscribe", "hub.verify_token": "verify-me", "hub.challenge": "1158201444"})
        self.assertEqual((ok.status_code, ok.content), (200, b"1158201444"))
        bad = self.client.get(URL, {"hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "1"})
        self.assertEqual(bad.status_code, 403)
        sneaky = self.client.get(URL, {"hub.mode": "subscribe", "hub.verify_token": "verify-me",
                                       "hub.challenge": "<script>alert(1)</script>"})
        self.assertEqual(sneaky.status_code, 403)

    @override_settings(WHATSAPP=dict(WHATSAPP_LIVE, WEBHOOK_VERIFY_TOKEN=""))
    def test_verification_needs_a_configured_token(self):
        response = self.client.get(URL, {"hub.mode": "subscribe", "hub.verify_token": "", "hub.challenge": "1"})
        self.assertEqual(response.status_code, 403)

    def test_signature_is_checked(self):
        payload = inbound(text="Hello")
        self.assertEqual(self.post(payload, signature="sha256=deadbeef").status_code, 403)
        self.assertEqual(self.post(payload, signature="").status_code, 403)
        self.assertEqual(self.post(payload, secret="wrong-secret").status_code, 403)
        self.assertFalse(InboundMessage.objects.exists())
        self.assertEqual(self.post(payload).status_code, 200)
        self.assertEqual(InboundMessage.objects.count(), 1)

    def test_verify_signature_helper(self):
        body = b'{"a": 1}'
        self.assertTrue(verify_signature(body, sign(body, "s"), "s"))
        self.assertFalse(verify_signature(body + b" ", sign(body, "s"), "s"))
        self.assertFalse(verify_signature(body, "md5=abc", "s"))

    @override_settings(WHATSAPP=dict(WHATSAPP_LIVE, APP_SECRET=""))
    def test_live_without_app_secret_rejects_posts(self):
        with self.assertLogs("messaging", "ERROR") as logs:
            self.assertEqual(self.post(inbound(), signature="").status_code, 403)
        self.assertIn("WHATSAPP_APP_SECRET", logs.output[0])

    @override_settings(WHATSAPP=WHATSAPP_DEV)
    def test_dev_mode_accepts_unsigned_posts(self):
        self.assertEqual(self.post(inbound(), signature="").status_code, 200)

    def test_bad_json(self):
        body = b"not json"
        response = self.client.post(URL, body, content_type="application/json",
                                    headers={"X-Hub-Signature-256": sign(body, self.secret)})
        self.assertEqual(response.status_code, 400)

    def test_public_and_csrf_exempt(self):
        client = self.client_class(enforce_csrf_checks=True)
        body = json.dumps(inbound()).encode()
        response = client.post(URL, body, content_type="application/json",
                               headers={"X-Hub-Signature-256": sign(body, self.secret)})
        self.assertEqual(response.status_code, 200)

    def test_malformed_payloads_are_ignored(self):
        shapes = [
            ["not", "a", "dict"],
            {"object": "whatsapp_business_account", "entry": {"not": "a list"}},
            {"object": "whatsapp_business_account", "entry": [{"changes": [{"field": "messages", "value": ["x"]}]}]},
            envelope({"metadata": "oops", "messages": [{"id": "w1", "from": "353851234567", "type": "text",
                                                        "text": "not a dict", "context": "nope"}]}),
            envelope({"statuses": ["nope", {"status": "read"}]}),
        ]
        for payload in shapes:
            with self.subTest(payload=payload):
                self.assertEqual(self.post(payload).status_code, 200)
        stored = InboundMessage.objects.get()  # the text-as-string message is kept with an empty body
        self.assertEqual((stored.wa_message_id, stored.body), ("w1", ""))

    def test_other_phone_number_is_ignored(self):
        self.post(envelope({"messages": [{"id": "wamid.X", "from": "353851234567", "type": "text",
                                          "text": {"body": "hi"}}]}, phone_number_id="999"))
        self.assertFalse(InboundMessage.objects.exists())


class StatusUpdateTests(WebhookTestCase):
    def setUp(self):
        super().setUp()
        self.message = services.queue_message(self.org, self.tenant, member=self.member,
                                              template=builtin("rent_due_soon"), channel="whatsapp")
        with mock.patch("messaging.channels.whatsapp.requests.post", return_value=graph_response(200, {"messages": [{"id": "wamid.OUT1"}]})):
            services.send_due_messages()
        self.message.refresh_from_db()
        self.assertEqual(self.message.provider_message_id, "wamid.OUT1")

    def status(self, state, ts, **extra):
        return {"id": "wamid.OUT1", "status": state, "timestamp": str(ts), "recipient_id": "353851234567", **extra}

    def test_delivered_then_read(self):
        ts = int(timezone.now().timestamp())
        self.post(statuses(self.status("delivered", ts)))
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, Message.Status.DELIVERED)
        self.post(statuses(self.status("read", ts + 60)))
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, Message.Status.READ)
        self.assertEqual(int(self.message.read_at.timestamp()), ts + 60)

    def test_out_of_order_never_goes_backwards(self):
        ts = int(timezone.now().timestamp())
        self.post(statuses(self.status("read", ts + 60), self.status("delivered", ts)))
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, Message.Status.READ)
        self.assertIsNotNone(self.message.delivered_at)

    def test_failed_status_falls_back_to_email(self):
        error = {"code": 131026, "title": "Message undeliverable", "error_data": {"details": "Not on WhatsApp"}}
        self.post(statuses(self.status("failed", int(timezone.now().timestamp()), errors=[error])))
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, Message.Status.FAILED)
        self.assertIn("Not on WhatsApp", self.message.error)
        fallback = self.message.fallbacks.get()
        self.assertEqual(fallback.channel, "email")
        services.send_due_messages()
        self.assertEqual(len(mail.outbox), 1)
        # A repeated delivery of the same webhook changes nothing.
        self.post(statuses(self.status("failed", int(timezone.now().timestamp()), errors=[error])))
        self.assertEqual(self.message.fallbacks.count(), 1)

    def test_status_with_bsuid_is_recorded(self):
        ts = int(timezone.now().timestamp())
        self.post(statuses(self.status("delivered", ts, recipient_user_id="IE.bsuid-123")))
        self.message.refresh_from_db()
        self.assertEqual(self.message.recipient_bsuid, "IE.bsuid-123")

    def test_unknown_message_id_is_ignored(self):
        response = self.post(statuses({"id": "wamid.UNKNOWN", "status": "read", "timestamp": "1"}))
        self.assertEqual(response.status_code, 200)


class InboundTests(WebhookTestCase):
    def test_text_message_is_stored_and_matched_by_phone(self):
        self.post(inbound(text="Is the boiler being fixed?"))
        message = InboundMessage.objects.get()
        self.assertEqual((message.tenant, message.organisation), (self.tenant, self.org))
        self.assertEqual(message.from_phone, "+353851234567")
        self.assertEqual(message.body, "Is the boiler being fixed?")
        self.assertEqual(message.profile_name, "Aoife")
        self.assertFalse(Message.objects.exists())  # no automatic reply to ordinary messages

    def test_repeated_delivery_is_idempotent(self):
        self.post(inbound(button="I_PAID"))
        self.post(inbound(button="I_PAID"))
        self.assertEqual(InboundMessage.objects.count(), 1)
        self.assertEqual(Message.objects.count(), 1)

    def test_stop_opts_out_and_confirms(self):
        self.post(inbound(text=" stop "))
        self.tenant.refresh_from_db()
        self.assertFalse(self.tenant.whatsapp_opt_in)
        self.assertIn("STOP", self.tenant.whatsapp_opt_in_source)
        event = ConsentEvent.objects.get(tenant=self.tenant)
        self.assertFalse(event.opted_in)
        reply = Message.objects.get()
        self.assertEqual((reply.channel, reply.status), ("whatsapp", Message.Status.QUEUED))
        self.assertIn("unsubscribed", reply.body)
        self.assertIn("Test Lets", reply.body)
        self.assertTrue(InboundMessage.objects.get().handled)
        # The confirmation still goes out by WhatsApp (it's a reply inside the 24-hour window).
        with mock.patch("messaging.channels.whatsapp.requests.post", return_value=graph_response()) as post:
            services.send_due_messages()
        self.assertEqual(post.call_args.kwargs["json"]["type"], "text")
        reply.refresh_from_db()
        self.assertEqual(reply.status, Message.Status.SENT)

    def test_stop_applies_to_every_tenant_with_that_number(self):
        from core.testing import make_landlord, make_tenancy

        _, other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        other = make_tenancy(other_org, tenants=1, property_name="5 Elsewhere").members.get().tenant
        opt_in(other, phone="+353 85 123 4567")
        self.post(inbound(text="STOP"))
        self.tenant.refresh_from_db()
        other.refresh_from_db()
        self.assertFalse(self.tenant.whatsapp_opt_in)
        self.assertFalse(other.whatsapp_opt_in)
        self.assertEqual(ConsentEvent.objects.filter(organisation=other_org, opted_in=False).count(), 1)

    def test_unsubscribe_and_start(self):
        self.post(inbound(text="UNSUBSCRIBE", msg_id="wamid.A"))
        self.tenant.refresh_from_db()
        self.assertFalse(self.tenant.whatsapp_opt_in)
        self.post(inbound(text="Start", msg_id="wamid.B"))
        self.tenant.refresh_from_db()
        self.assertTrue(self.tenant.whatsapp_opt_in)
        self.assertEqual(ConsentEvent.objects.filter(tenant=self.tenant).count(), 2)

    def test_stop_in_a_sentence_is_not_an_opt_out(self):
        self.post(inbound(text="Please stop the tap dripping"))
        self.tenant.refresh_from_db()
        self.assertTrue(self.tenant.whatsapp_opt_in)

    def test_i_paid_button_creates_a_notice_and_replies(self):
        sent = services.queue_message(self.org, self.tenant, member=self.member, template=builtin("rent_due_soon"),
                                      channel="whatsapp")
        Message.objects.filter(pk=sent.pk).update(status=Message.Status.SENT, provider_message_id="wamid.REMINDER")
        self.post(inbound(button="I_PAID", context="wamid.REMINDER"))
        notice = InboundMessage.objects.get()
        self.assertEqual(notice.intent, InboundMessage.Intent.PAID)
        self.assertEqual(notice.button_payload, "I_PAID")
        self.assertEqual(notice.context_message_id, sent.pk)
        self.assertFalse(notice.handled)
        self.assertEqual(list(services.paid_notices(self.org)), [notice])
        reply = Message.objects.get(in_reply_to=notice)
        self.assertEqual(reply.body, "Thanks, we'll confirm once it shows in the bank.")

    def test_report_problem_replies_with_portal_link(self):
        self.post(inbound(button="REPORT_PROBLEM"))
        reply = Message.objects.get()
        self.assertIn(reverse("portal:maintenance"), reply.body)
        self.assertEqual(InboundMessage.objects.get().intent, InboundMessage.Intent.PROBLEM)

    def test_unknown_number_is_kept_without_an_organisation(self):
        self.post(inbound(wa_id="447700900123", text="Who is this?"))
        message = InboundMessage.objects.get()
        self.assertIsNone(message.tenant)
        self.assertIsNone(message.organisation)
        self.assertFalse(Message.objects.exists())

    def test_bsuid_without_phone_number(self):
        # First contact includes both, so the BSUID gets linked to the tenant...
        self.post(inbound(text="Hi", msg_id="wamid.1", user_id="IE.user-42"))
        self.assertEqual(InboundMessage.objects.get(wa_message_id="wamid.1").bsuid, "IE.user-42")
        # ...later webhooks may carry only the BSUID.
        self.post(inbound(button="I_PAID", msg_id="wamid.2", user_id="IE.user-42", include_from=False))
        later = InboundMessage.objects.get(wa_message_id="wamid.2")
        self.assertEqual((later.tenant, later.from_phone), (self.tenant, ""))
        self.assertEqual(later.intent, InboundMessage.Intent.PAID)

    def test_bsuid_learned_from_status_matches_later_messages(self):
        message = services.queue_message(self.org, self.tenant, member=self.member, template=builtin("bin_day"),
                                          channel="whatsapp")
        Message.objects.filter(pk=message.pk).update(status=Message.Status.SENT, provider_message_id="wamid.B1")
        self.post(statuses({"id": "wamid.B1", "status": "delivered", "timestamp": "1", "recipient_user_id": "IE.u-7"}))
        self.post(inbound(text="Thanks", msg_id="wamid.3", user_id="IE.u-7", include_from=False))
        self.assertEqual(InboundMessage.objects.get(wa_message_id="wamid.3").tenant, self.tenant)

    def test_same_number_in_two_organisations_prefers_who_we_messaged(self):
        from core.testing import make_landlord, make_tenancy

        sent = services.queue_message(self.org, self.tenant, template=builtin("bin_day"), channel="whatsapp")
        self.assertEqual(sent.recipient, "+353851234567")
        # A newer tenant elsewhere with the same number (e.g. a recycled number or a shared phone).
        _, other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        other = make_tenancy(other_org, tenants=1, property_name="5 Elsewhere").members.get().tenant
        opt_in(other, phone="+353 85 123 4567")
        self.post(inbound(text="Hello"))
        self.assertEqual(InboundMessage.objects.get().organisation, self.org)
