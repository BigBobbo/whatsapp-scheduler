"""Settings: contact details, WhatsApp consent (with an audit trail) and changing the password."""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from messaging.models import ConsentEvent
from messaging.services import opt_in_wording
from tenancies.models import Tenant

from .helpers import PortalTestCase


def settings_data(**overrides):
    data = {
        "phone": "085 123 4567",
        "preferred_channel": "email",
        "emergency_contact_name": "Mary Byrne",
        "emergency_contact_phone": "087 765 4321",
    }
    data.update(overrides)
    return {key: value for key, value in data.items() if value is not None}


class SettingsTests(PortalTestCase):
    def setUp(self):
        self.login()
        self.url = reverse("portal:settings")
        self.tenant = self.aoife.tenant

    def test_settings_page_names_the_business_in_the_whatsapp_wording(self):
        response = self.client.get(self.url)
        self.assertContains(response, "I agree to get messages about my tenancy from Lee Lets on WhatsApp")
        self.assertEqual(response.context["form"]["whatsapp_opt_in"].label, opt_in_wording(self.org))
        self.assertContains(response, self.tenant.email)

    def test_opting_in_records_when_and_where(self):
        before = timezone.now()
        response = self.client.post(self.url, settings_data(whatsapp_opt_in="on", preferred_channel="whatsapp"))
        self.assertRedirects(response, self.url)
        self.tenant.refresh_from_db()
        self.assertTrue(self.tenant.whatsapp_opt_in)
        self.assertEqual(self.tenant.whatsapp_opt_in_source, "portal")
        self.assertGreaterEqual(self.tenant.whatsapp_opt_in_at, before)
        self.assertEqual(self.tenant.preferred_channel, Tenant.Channel.WHATSAPP)
        self.assertEqual(self.tenant.phone, "+353851234567")  # tidied for WhatsApp
        event = ConsentEvent.objects.get(tenant=self.tenant)
        self.assertTrue(event.opted_in)
        self.assertEqual(event.source, "portal")
        self.assertEqual(event.wording, opt_in_wording(self.org))
        self.assertEqual(event.recorded_by, self.aoife_user)
        page = self.client.get(self.url)
        self.assertContains(page, "on WhatsApp")
        self.assertContains(page, "Turned on")

    def test_opting_out_records_it_too(self):
        earlier = timezone.now() - timedelta(days=30)
        Tenant.objects.filter(pk=self.tenant.pk).update(
            phone="+353851234567", whatsapp_opt_in=True, whatsapp_opt_in_at=earlier, whatsapp_opt_in_source="Lease"
        )
        response = self.client.post(self.url, settings_data(preferred_channel="email"))
        self.assertRedirects(response, self.url)
        self.tenant.refresh_from_db()
        self.assertFalse(self.tenant.whatsapp_opt_in)
        self.assertGreater(self.tenant.whatsapp_opt_in_at, earlier)
        self.assertEqual(self.tenant.whatsapp_opt_in_source, "Opted out: portal")
        event = ConsentEvent.objects.get(tenant=self.tenant)
        self.assertFalse(event.opted_in)
        self.assertEqual(event.source, "portal")

    def test_saving_without_changing_consent_records_nothing(self):
        self.client.post(self.url, settings_data())
        self.assertFalse(ConsentEvent.objects.exists())
        self.tenant.refresh_from_db()
        self.assertEqual(self.tenant.emergency_contact_name, "Mary Byrne")
        self.assertEqual(self.tenant.emergency_contact_phone, "+353877654321")

    def test_whatsapp_needs_consent_and_a_mobile_number(self):
        response = self.client.post(self.url, settings_data(preferred_channel="whatsapp"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("preferred_channel", response.context["form"].errors)
        response = self.client.post(self.url, settings_data(phone="", whatsapp_opt_in="on"))
        self.assertIn("whatsapp_opt_in", response.context["form"].errors)
        response = self.client.post(self.url, settings_data(phone="", preferred_channel="sms"))
        self.assertIn("preferred_channel", response.context["form"].errors)
        self.tenant.refresh_from_db()
        self.assertFalse(self.tenant.whatsapp_opt_in)
        self.assertFalse(ConsentEvent.objects.exists())

    def test_bad_numbers_and_a_missing_emergency_contact_name_are_explained(self):
        response = self.client.post(self.url, settings_data(phone="12", emergency_contact_name=""))
        form = response.context["form"]
        self.assertIn("phone", form.errors)
        self.assertIn("emergency_contact_name", form.errors)
        self.assertContains(response, "Please check the highlighted details")

    def test_email_needs_an_address_on_file(self):
        Tenant.objects.filter(pk=self.tenant.pk).update(email="")
        response = self.client.post(self.url, settings_data(preferred_channel="email"))
        self.assertIn("preferred_channel", response.context["form"].errors)

    def test_settings_only_change_the_signed_in_tenant(self):
        self.client.post(self.url, settings_data(phone="0861112222"))
        self.cian.tenant.refresh_from_db()
        self.assertEqual(self.cian.tenant.phone, "+353850000000")


class PasswordTests(PortalTestCase):
    def test_change_password_and_stay_logged_in(self):
        self.login()
        response = self.client.post(
            reverse("portal:password"),
            {"old_password": "test-pass-123", "new_password1": "a-new-Pass-2026", "new_password2": "a-new-Pass-2026"},
        )
        self.assertRedirects(response, reverse("portal:settings"))
        self.aoife_user.refresh_from_db()
        self.assertTrue(self.aoife_user.check_password("a-new-Pass-2026"))
        self.assertEqual(self.client.get(reverse("portal:home")).status_code, 200)

    def test_wrong_old_password(self):
        self.login()
        response = self.client.post(
            reverse("portal:password"),
            {"old_password": "nope", "new_password1": "a-new-Pass-2026", "new_password2": "a-new-Pass-2026"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("old_password", response.context["form"].errors)
