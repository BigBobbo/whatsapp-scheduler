from datetime import timedelta
from unittest import mock

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import Membership, User
from core.testing import make_landlord
from messaging import services
from messaging.models import Campaign, ConsentEvent, InboundMessage, Message, MessageTemplate, ReminderRule

from .helpers import WHATSAPP_DEV, builtin, current_tenancy, landlord_with_house, opt_in, quiet_expected_logs


@override_settings(WHATSAPP=WHATSAPP_DEV, MESSAGING_QUIET_HOURS=(0, 0))
class ViewTestCase(TestCase):
    def setUp(self):
        quiet_expected_logs(self)
        self.user, self.org, self.tenancy = landlord_with_house()
        self.a, self.b = list(self.tenancy.members.order_by("id"))
        self.client.force_login(self.user)

    def make_message(self, **kwargs):
        kwargs.setdefault("body", "Hello {first_name}")
        return services.queue_message(self.org, self.a.tenant, member=self.a, **kwargs)


class AccessControlTests(ViewTestCase):
    def setUp(self):
        super().setUp()
        self.message = self.make_message(scheduled_for=timezone.now() + timedelta(days=1))
        self.template = MessageTemplate.objects.create(organisation=self.org, name="Mine", body="Hi {first_name}, thanks!")
        self.rule = ReminderRule.objects.create(organisation=self.org, template=builtin("rent_due_soon"))
        self.inbound = InboundMessage.objects.create(organisation=self.org, tenant=self.a.tenant, wa_message_id="wamid.1",
                                                     body="I've paid", intent="paid")
        self.urls = [
            reverse("messaging:home"),
            reverse("messaging:compose"),
            reverse("messaging:templates"),
            reverse("messaging:rules"),
            reverse("messaging:rule_create"),
            reverse("messaging:template_create"),
            reverse("messaging:message", args=[self.message.pk]),
            reverse("messaging:template_edit", args=[self.template.pk]),
            reverse("messaging:rule_edit", args=[self.rule.pk]),
            reverse("messaging:consent", args=[self.a.tenant.pk]),
        ]

    def test_landlord_can_open_every_page(self):
        for url in self.urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_anonymous_users_are_sent_to_log_in(self):
        self.client.logout()
        for url in self.urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("login"), response.url)

    def test_tenants_cannot_open_landlord_pages(self):
        tenant_user = User.objects.create_user(email="t1@example.com", password="pw-12345678")
        self.a.tenant.user = tenant_user
        self.a.tenant.save()
        self.client.force_login(tenant_user)
        for url in self.urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.url, reverse("portal:home"))

    def test_other_organisation_gets_404(self):
        other_user, _ = make_landlord(email="other@example.com", org_name="Other Lets")
        self.client.force_login(other_user)
        for url in self.urls[6:]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)
        posts = [
            reverse("messaging:message_cancel", args=[self.message.pk]),
            reverse("messaging:rule_toggle", args=[self.rule.pk]),
            reverse("messaging:inbound_handled", args=[self.inbound.pk]),
            reverse("messaging:consent", args=[self.a.tenant.pk]),
            reverse("messaging:template_edit", args=[self.template.pk]),
        ]
        for url in posts:
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url, {"opted_in": "1"}).status_code, 404)
        for query in (f"?member={self.a.pk}", f"?tenant={self.a.tenant.pk}", f"?property={self.tenancy.property.pk}",
                      f"?template={self.template.pk}"):
            with self.subTest(query=query):
                self.assertEqual(self.client.get(reverse("messaging:compose") + query).status_code, 404)
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, Message.Status.SCHEDULED)
        self.rule.refresh_from_db()
        self.assertTrue(self.rule.is_active)

    def test_other_organisation_sees_none_of_our_data(self):
        other_user, _ = make_landlord(email="other@example.com", org_name="Other Lets")
        self.client.force_login(other_user)
        home = self.client.get(reverse("messaging:home")).content.decode()
        self.assertNotIn(self.a.tenant.full_name, home)
        templates = self.client.get(reverse("messaging:templates")).content.decode()
        self.assertNotIn("Mine", templates)
        compose = self.client.get(reverse("messaging:compose")).content.decode()
        self.assertNotIn(self.a.tenant.full_name, compose)
        self.assertNotIn(self.tenancy.property.name, compose)
        self.assertNotIn("Mine", compose)

    def test_cannot_edit_builtin_templates_directly(self):
        response = self.client.get(reverse("messaging:template_edit", args=[builtin("bin_day").pk]))
        self.assertEqual(response.status_code, 404)

    def test_viewers_can_look_but_not_change(self):
        viewer = User.objects.create_user(email="viewer@example.com", password="pw-12345678")
        Membership.objects.create(organisation=self.org, user=viewer, role=Membership.Role.VIEWER)
        self.client.force_login(viewer)
        self.assertEqual(self.client.get(reverse("messaging:home")).status_code, 200)
        for url in (reverse("messaging:compose"), reverse("messaging:message_cancel", args=[self.message.pk]),
                    reverse("messaging:rule_toggle", args=[self.rule.pk]), reverse("messaging:consent", args=[self.a.tenant.pk])):
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url, {}).status_code, 403)


class HomeTests(ViewTestCase):
    def test_home_shows_notices_scheduled_and_inbound(self):
        self.make_message(scheduled_for=timezone.now() + timedelta(days=1))
        failed = self.make_message(body="Older")
        Message.objects.filter(pk=failed.pk).update(status="failed", error="WhatsApp error 131026", failed_at=timezone.now())
        InboundMessage.objects.create(organisation=self.org, tenant=self.b.tenant, wa_message_id="wamid.p",
                                      body="I've paid", button_payload="I_PAID", intent="paid")
        InboundMessage.objects.create(organisation=self.org, tenant=self.a.tenant, wa_message_id="wamid.q",
                                      body="<b>Is the boiler fixed?</b>")
        response = self.client.get(reverse("messaging:home"))
        self.assertContains(response, "Tenants say they've paid")
        self.assertContains(response, self.b.tenant.full_name)
        self.assertContains(response, "Scheduled")
        self.assertContains(response, "WhatsApp isn't connected yet")
        self.assertContains(response, "&lt;b&gt;Is the boiler fixed?&lt;/b&gt;")  # tenant text is escaped
        self.assertNotContains(response, "<b>Is the boiler fixed?</b>")
        failed_only = self.client.get(reverse("messaging:home") + "?status=failed")
        self.assertContains(failed_only, "131026")

    def test_mark_notice_handled(self):
        notice = InboundMessage.objects.create(organisation=self.org, tenant=self.b.tenant, wa_message_id="wamid.p",
                                               intent="paid")
        response = self.client.post(reverse("messaging:inbound_handled", args=[notice.pk]))
        self.assertRedirects(response, reverse("messaging:home"))
        notice.refresh_from_db()
        self.assertTrue(notice.handled)
        self.assertEqual(notice.handled_by, self.user)

    def test_empty_states(self):
        response = self.client.get(reverse("messaging:home"))
        self.assertContains(response, "Nothing scheduled")
        self.assertContains(response, "No messages sent yet")
        self.assertContains(response, "No messages from tenants yet")


class ComposeTests(ViewTestCase):
    url = reverse("messaging:compose")

    def data(self, **extra):
        data = {"audience": "property", "property": self.tenancy.property.pk, "channel": "auto",
                "template": builtin("bin_day").pk, "body": "", "subject": "", "when": "now", "action": "send"}
        data.update(extra)
        return data

    def test_prefill_from_member(self):
        response = self.client.get(self.url + f"?member={self.a.pk}")
        self.assertEqual(response.context["form"].initial["tenant"], self.a.tenant)
        response = self.client.get(self.url + "?audience=arrears")
        self.assertEqual(response.context["form"].initial["audience"], "arrears")

    def test_send_house_message_now(self):
        response = self.client.post(self.url, self.data())
        self.assertRedirects(response, reverse("messaging:home"))
        messages = Message.objects.filter(organisation=self.org)
        self.assertEqual(messages.count(), 2)
        self.assertEqual(set(messages.values_list("status", flat=True)), {"sent"})
        self.assertEqual(Campaign.objects.get().audience, "Everyone at 1 Test Street (2 tenants)")
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(messages.first().created_by, self.user)

    def test_whatsapp_for_opted_in_tenant_in_dev_mode(self):
        opt_in(self.a.tenant)
        self.client.post(self.url, self.data(audience="tenant", tenant=self.a.tenant.pk, channel="whatsapp"))
        message = Message.objects.get()
        self.assertEqual((message.channel, message.status), ("whatsapp", "sent"))
        self.assertTrue(message.provider_message_id.startswith("dev-wamid-"))

    def test_free_text_to_one_tenant_redirects_to_message(self):
        response = self.client.post(self.url, self.data(audience="tenant", tenant=self.a.tenant.pk, template="",
                                                        body="Hi {first_name}, the plumber comes Thursday."))
        message = Message.objects.get()
        self.assertRedirects(response, reverse("messaging:message", args=[message.pk]))
        self.assertEqual(message.body, f"Hi {self.a.tenant.first_name}, the plumber comes Thursday.")
        self.assertIsNone(message.template)

    def test_schedule_for_later(self):
        when = timezone.localtime(timezone.now() + timedelta(days=2)).replace(hour=10, minute=30, second=0, microsecond=0)
        self.client.post(self.url, self.data(when="later", scheduled_for=when.strftime("%Y-%m-%dT%H:%M")))
        self.assertEqual(set(Message.objects.values_list("status", flat=True)), {"scheduled"})
        self.assertEqual(Message.objects.first().scheduled_for, when)
        self.assertEqual(len(mail.outbox), 0)

    def test_validation(self):
        response = self.client.post(self.url, self.data(template="", body=""))
        self.assertContains(response, "Choose a template or write a message.")
        response = self.client.post(self.url, self.data(audience="tenant"))
        self.assertContains(response, "Choose who to send this to.")
        response = self.client.post(self.url, self.data(template="", body="Hi {password}"))
        self.assertContains(response, "isn&#x27;t a placeholder we know")
        response = self.client.post(self.url, self.data(when="later", scheduled_for="2020-01-01T10:00"))
        self.assertContains(response, "Pick a time in the future.")
        self.assertFalse(Message.objects.exists())

    def test_preview_button_does_not_send(self):
        response = self.client.post(self.url, self.data(action="preview"))
        self.assertContains(response, "2 recipients")
        self.assertContains(response, "bins at 1 Test Street")
        self.assertFalse(Message.objects.exists())

    def test_live_preview_partial(self):
        response = self.client.post(reverse("messaging:compose_preview"), self.data(template="", body="Hi {first_name}"),
                                    headers={"HX-Request": "true"})
        self.assertContains(response, "2 recipients")
        self.assertContains(response, f"Hi {self.a.tenant.first_name}")
        self.assertNotContains(response, "<html")
        empty = self.client.post(reverse("messaging:compose_preview"), {"audience": "tenant"})
        self.assertContains(empty, "the preview appears here")

    def test_quiet_hours_ask_first(self):
        with mock.patch("messaging.services.is_quiet_time", return_value=True):
            response = self.client.post(self.url, self.data())
            self.assertContains(response, "Send now anyway")
            self.assertFalse(Message.objects.exists())
            self.client.post(self.url, self.data(action="send_morning"))
        self.assertEqual(set(Message.objects.values_list("status", flat=True)), {"scheduled"})
        self.client.post(self.url, self.data(action="send_anyway"))
        self.assertEqual(Message.objects.filter(status="sent").count(), 2)

    def test_nobody_to_send_to(self):
        empty_house = current_tenancy(self.org, tenants=1, property_name="2 Empty Lane")
        empty_house.status = "ended"
        empty_house.save()
        response = self.client.post(self.url, self.data(property=empty_house.property.pk))
        self.assertContains(response, "nobody to send this to")
        self.assertFalse(Message.objects.exists())

    def test_cannot_use_another_organisations_template(self):
        _, other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        theirs = MessageTemplate.objects.create(organisation=other_org, name="Theirs", body="Secret {first_name}")
        response = self.client.post(self.url, self.data(template=theirs.pk))
        self.assertEqual(response.status_code, 200)
        self.assertIn("template", response.context["form"].errors)
        self.assertFalse(Message.objects.exists())


class MessageDetailTests(ViewTestCase):
    def test_timeline_and_cancel(self):
        message = self.make_message(scheduled_for=timezone.now() + timedelta(days=1))
        response = self.client.get(reverse("messaging:message", args=[message.pk]))
        self.assertContains(response, "Scheduled for")
        self.assertContains(response, "Cancel this message")
        response = self.client.post(reverse("messaging:message_cancel", args=[message.pk]))
        self.assertRedirects(response, reverse("messaging:message", args=[message.pk]))
        message.refresh_from_db()
        self.assertEqual(message.status, "cancelled")

    def test_cancel_a_whole_house_message(self):
        recipients = services.audience_recipients(self.org, "property", property=self.tenancy.property)
        messages = services.send_to_audience(self.org, recipients, body="Water off Friday",
                                             scheduled_for=timezone.now() + timedelta(days=1))
        self.client.post(reverse("messaging:message_cancel", args=[messages[0].pk]), {"scope": "campaign"})
        self.assertEqual(set(Message.objects.values_list("status", flat=True)), {"cancelled"})

    def test_sent_message_cannot_be_cancelled(self):
        message = self.make_message()
        services.dispatch([message])
        self.client.post(reverse("messaging:message_cancel", args=[message.pk]))
        message.refresh_from_db()
        self.assertEqual(message.status, "sent")
        response = self.client.get(reverse("messaging:message", args=[message.pk]))
        self.assertContains(response, "Sent")
        self.assertNotContains(response, "Cancel this message")


class TemplateViewTests(ViewTestCase):
    def test_list_shows_builtins_and_guidance(self):
        response = self.client.get(reverse("messaging:templates"))
        self.assertContains(response, "Rent due soon")
        self.assertContains(response, "Keep reminders to the facts")

    def test_create(self):
        response = self.client.post(reverse("messaging:template_create"), {
            "name": "Boiler service", "category": "utility", "subject": "Boiler service at {property}",
            "body": "Hi {first_name}, the boiler at {property} is being serviced on Friday morning. Thanks!",
            "whatsapp_template_name": "", "whatsapp_language": "en_GB", "whatsapp_parameters": "", "is_active": "on",
        })
        self.assertRedirects(response, reverse("messaging:templates"))
        template = MessageTemplate.objects.get(name="Boiler service")
        self.assertEqual(template.organisation, self.org)

    def test_validation(self):
        response = self.client.post(reverse("messaging:template_create"), {
            "name": "Bad", "category": "utility", "body": "Hi {frist_name}", "whatsapp_template_name": "Bad Name!",
            "whatsapp_language": "english", "whatsapp_parameters": "",
        })
        form = response.context["form"]
        self.assertIn("body", form.errors)
        self.assertIn("whatsapp_template_name", form.errors)
        self.assertIn("whatsapp_language", form.errors)

    def test_whatsapp_parameters_must_match_the_message(self):
        response = self.client.post(reverse("messaging:template_create"), {
            "name": "T", "category": "utility", "body": "Hi {first_name}, {amount_due} is due. Thanks!",
            "whatsapp_template_name": "my_template", "whatsapp_language": "en_GB", "whatsapp_parameters": "first_name",
        })
        self.assertIn("whatsapp_parameters", response.context["form"].errors)
        self.client.post(reverse("messaging:template_create"), {
            "name": "T", "category": "utility", "body": "Hi {first_name}, {amount_due} is due. Thanks!",
            "whatsapp_template_name": "my_template", "whatsapp_language": "en_GB", "whatsapp_parameters": "",
            "whatsapp_buttons": ["I_PAID"],
        })
        template = MessageTemplate.objects.get(organisation=self.org)
        self.assertEqual(template.whatsapp_parameters, "first_name,amount_due")
        self.assertEqual(template.whatsapp_buttons, "I_PAID")

    def test_customise_builtin_overrides_it(self):
        source = builtin("rent_overdue")
        response = self.client.get(reverse("messaging:template_create") + f"?from={source.pk}")
        self.assertContains(response, "{{1}}")  # the Meta submission text
        self.client.post(reverse("messaging:template_create") + f"?from={source.pk}", {
            "name": "Rent overdue", "category": "utility", "subject": source.subject,
            "body": "Hi {first_name}, {amount_due} for {property} hasn't arrived yet. Thanks!",
            "whatsapp_template_name": "", "whatsapp_language": "en_GB", "whatsapp_parameters": "", "is_active": "on",
        })
        mine = MessageTemplate.objects.get(organisation=self.org)
        self.assertEqual(mine.key, "rent_overdue")
        available = services.available_templates(self.org)
        self.assertIn(mine, available)
        self.assertNotIn(source, available)
        self.assertEqual(services.template_for_key(self.org, "rent_overdue"), mine)

    def test_template_used_by_reminders_cannot_become_marketing(self):
        mine = MessageTemplate.objects.create(organisation=self.org, name="Mine", body="Hi {first_name}, rent is due. Thanks!")
        ReminderRule.objects.create(organisation=self.org, template=mine)
        response = self.client.post(reverse("messaging:template_edit", args=[mine.pk]), {
            "name": "Mine", "category": "marketing", "body": mine.body, "whatsapp_template_name": "",
            "whatsapp_language": "en_GB", "whatsapp_parameters": "", "is_active": "on",
        })
        self.assertIn("category", response.context["form"].errors)
        mine.refresh_from_db()
        self.assertEqual(mine.category, "utility")

    def test_marketing_words_warn(self):
        response = self.client.post(reverse("messaging:template_create"), {
            "name": "Next year", "category": "utility", "body": "Hi {first_name}, special offer: book now for 2027/28!",
            "whatsapp_template_name": "", "whatsapp_language": "en_GB", "whatsapp_parameters": "", "is_active": "on",
        }, follow=True)
        self.assertContains(response, "reads a bit like marketing")


class RuleViewTests(ViewTestCase):
    def post_rule(self, **extra):
        data = {"kind": "rent_due_before", "days_offset": "3", "send_time": "10:00", "property": "",
                "template": builtin("rent_due_soon").pk, "channel": "whatsapp", "is_active": "on"}
        data.update(extra)
        return self.client.post(reverse("messaging:rule_create"), data)

    def test_create_and_list(self):
        response = self.post_rule()
        self.assertRedirects(response, reverse("messaging:rules"))
        rule = ReminderRule.objects.get()
        self.assertEqual((rule.organisation, rule.created_by), (self.org, self.user))
        page = self.client.get(reverse("messaging:rules"))
        self.assertContains(page, "WhatsApp each tenant 3 days before rent is due, at 10:00")

    def test_validation(self):
        self.assertIn("weekday", self.post_rule(kind="weekly").context["form"].errors)
        self.assertIn("send_on", self.post_rule(kind="one_off").context["form"].errors)
        with self.settings(MESSAGING_QUIET_HOURS=(21, 9)):
            self.assertIn("send_time", self.post_rule(send_time="22:30").context["form"].errors)
        self.assertFalse(ReminderRule.objects.exists())

    def test_marketing_templates_cannot_be_used(self):
        promo = MessageTemplate.objects.create(organisation=self.org, name="Promo", category="marketing",
                                               body="Hi {first_name}, rooms for next year!")
        self.assertIn("template", self.post_rule(template=promo.pk).context["form"].errors)

    def test_weekly_rule_for_one_house(self):
        self.post_rule(kind="weekly", weekday="0", send_time="18:00", property=self.tenancy.property.pk,
                       template=builtin("bin_day").pk, channel="preferred")
        rule = ReminderRule.objects.get()
        self.assertEqual((rule.weekday, rule.send_on), (0, None))

    def test_edit_and_toggle(self):
        self.post_rule()
        rule = ReminderRule.objects.get()
        self.client.post(reverse("messaging:rule_edit", args=[rule.pk]), {
            "kind": "rent_overdue", "days_offset": "5", "send_time": "11:00", "property": "",
            "template": builtin("rent_overdue").pk, "channel": "email", "is_active": "on",
        })
        rule.refresh_from_db()
        self.assertEqual((rule.kind, rule.days_offset, rule.channel), ("rent_overdue", 5, "email"))
        self.client.post(reverse("messaging:rule_toggle", args=[rule.pk]))
        rule.refresh_from_db()
        self.assertFalse(rule.is_active)


class ConsentViewTests(ViewTestCase):
    def test_record_opt_in_needs_the_wording(self):
        url = reverse("messaging:consent", args=[self.a.tenant.pk])
        page = self.client.get(url)
        self.assertContains(page, "from Test Lets on WhatsApp")
        response = self.client.post(url, {"opted_in": "1", "source": "In person", "note": ""})
        self.assertIn("agreed_wording", response.context["form"].errors)
        self.client.post(url, {"opted_in": "1", "source": "In person", "note": "At the viewing", "agreed_wording": "on"})
        self.a.tenant.refresh_from_db()
        self.assertTrue(self.a.tenant.whatsapp_opt_in)
        self.assertEqual(self.a.tenant.whatsapp_opt_in_source, "In person")
        event = ConsentEvent.objects.get()
        self.assertEqual((event.opted_in, event.recorded_by, event.note), (True, self.user, "At the viewing"))
        self.assertIn("Test Lets", event.wording)

    def test_record_opt_out(self):
        opt_in(self.a.tenant)
        self.client.post(reverse("messaging:consent", args=[self.a.tenant.pk]), {"opted_in": "0", "source": "By email"})
        self.a.tenant.refresh_from_db()
        self.assertFalse(self.a.tenant.whatsapp_opt_in)
        self.assertEqual(ConsentEvent.objects.get().opted_in, False)
