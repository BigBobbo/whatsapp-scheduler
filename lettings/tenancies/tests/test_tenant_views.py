from datetime import timedelta

from django.contrib.auth import get_user
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from core.testing import make_landlord, make_tenancy, make_tenant
from tenancies import services
from tenancies.models import Guarantor, Tenant, TenantInvitation

from .helpers import formset, make_portal_user, make_viewer


def tenant_data(**overrides):
    data = {
        "first_name": "Saoirse",
        "last_name": "Kelly",
        "email": "Saoirse@Example.com",
        "phone": "085 123 4567",
        "college": "MTU",
        "course": "Nursing",
        "student_number": "R00123456",
        "preferred_channel": "whatsapp",
        "whatsapp_opt_in_source": "",
        "emergency_contact_name": "Mary Kelly",
        "emergency_contact_phone": "087 000 1111",
        "notes": "",
    }
    data.update(overrides)
    return data


class TenantViewTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.client.force_login(self.user)

    def test_list_and_search(self):
        response = self.client.get(reverse("tenancies:tenant_list"))
        self.assertContains(response, "No tenants yet")
        make_tenant(self.org, first="Aoife", last="Byrne", college="UCC")
        make_tenant(self.org, first="Cian", last="Walsh", college="MTU")
        _, rival = make_landlord(email="rival@example.com", org_name="Rival Lets")
        make_tenant(rival, first="Hidden", last="Person")
        response = self.client.get(reverse("tenancies:tenant_list"))
        self.assertContains(response, "Aoife Byrne")
        self.assertNotContains(response, "Hidden Person")
        response = self.client.get(reverse("tenancies:tenant_list"), {"q": "mtu"})
        self.assertContains(response, "Cian Walsh")
        self.assertNotContains(response, "Aoife Byrne")
        response = self.client.get(reverse("tenancies:tenant_list"), {"q": "zzz"})
        self.assertContains(response, "No tenants match")

    def test_create_with_a_guarantor_and_whatsapp_consent(self):
        data = tenant_data(whatsapp_opt_in="on", whatsapp_opt_in_source="Signed the lease clause")
        data.update(
            formset("guarantors", [{"name": "Mary Kelly", "relationship": "Mother", "phone": "086 222 3333"}])
        )
        response = self.client.post(reverse("tenancies:tenant_create"), data)
        tenant = Tenant.objects.get(first_name="Saoirse")
        self.assertRedirects(response, reverse("tenancies:tenant_detail", args=[tenant.pk]))
        self.assertEqual(tenant.organisation, self.org)
        self.assertEqual((tenant.email, tenant.phone), ("saoirse@example.com", "+353851234567"))
        self.assertTrue(tenant.whatsapp_opt_in)
        self.assertIsNotNone(tenant.whatsapp_opt_in_at)
        self.assertEqual(tenant.whatsapp_opt_in_source, "Signed the lease clause")
        guarantor = Guarantor.objects.get(tenant=tenant)
        self.assertEqual((guarantor.name, guarantor.phone), ("Mary Kelly", "+353862223333"))
        detail = self.client.get(reverse("tenancies:tenant_detail", args=[tenant.pk]))
        self.assertContains(detail, "Agreed")
        self.assertContains(detail, "Mary Kelly")

    def test_create_validation(self):
        make_tenant(self.org, first="Existing", last="Person", email="taken@example.com")
        data = tenant_data(email="TAKEN@example.com", phone="not-a-number")
        data.update(formset("guarantors", []))
        response = self.client.post(reverse("tenancies:tenant_create"), data)
        self.assertContains(response, "Existing Person already has this email address.")
        self.assertContains(response, "Enter a mobile number like 085 123 4567")
        data = tenant_data(phone="", preferred_channel="whatsapp")
        data.update(formset("guarantors", []))
        response = self.client.post(reverse("tenancies:tenant_create"), data)
        self.assertContains(response, "Add a mobile number to contact them by WhatsApp or SMS.")
        self.assertFalse(Tenant.objects.filter(first_name="Saoirse").exists())

    def test_edit_withdraws_consent_and_email_change_revokes_invitation(self):
        tenant = make_tenant(self.org, first="Saoirse", last="Kelly", whatsapp_opt_in=True,
                             whatsapp_opt_in_at=timezone.now(), whatsapp_opt_in_source="Lease")
        invitation, _ = services.invite_tenant(tenant)
        data = tenant_data(email="new.address@example.com", preferred_channel="email")
        data.update(formset("guarantors", []))
        response = self.client.post(reverse("tenancies:tenant_edit", args=[tenant.pk]), data)
        self.assertRedirects(response, reverse("tenancies:tenant_detail", args=[tenant.pk]))
        tenant.refresh_from_db()
        invitation.refresh_from_db()
        self.assertEqual(tenant.email, "new.address@example.com")
        self.assertFalse(tenant.whatsapp_opt_in)
        self.assertIsNone(tenant.whatsapp_opt_in_at)
        self.assertFalse(invitation.is_valid)

    def test_detail_lists_tenancies_with_payment_reference(self):
        tenancy = make_tenancy(self.org, tenants=1, property_name="7 Distillery Lane")
        member = tenancy.members.get()
        response = self.client.get(reverse("tenancies:tenant_detail", args=[member.tenant_id]))
        self.assertContains(response, "7 Distillery Lane")
        self.assertContains(response, f'data-copy="{member.payment_reference}"')
        self.assertContains(response, "Invite to portal")
        self.assertContains(response, "No consent recorded")


@override_settings(SITE_URL="https://lettings.example.ie")
class InvitationViewTests(TestCase):
    def setUp(self):
        self.landlord, self.org = make_landlord()
        tenancy = make_tenancy(self.org, tenants=1, property_name="14 College Road")
        self.tenant = tenancy.members.get().tenant
        self.tenant.phone = "+353851234567"
        self.tenant.save()

    def invite(self):
        invitation, _ = services.invite_tenant(self.tenant, invited_by=self.landlord)
        return invitation, reverse("tenancies:invite_accept", args=[invitation.token])

    def test_landlord_invites_and_sees_the_link_to_share(self):
        self.client.force_login(self.landlord)
        response = self.client.post(reverse("tenancies:tenant_invite", args=[self.tenant.pk]), follow=True)
        invitation = TenantInvitation.objects.get(tenant=self.tenant)
        link = services.invitation_url(invitation)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(link, mail.outbox[0].body)
        self.assertContains(response, "Invitation emailed to")
        self.assertContains(response, f'value="{link}"')
        self.assertContains(response, "https://wa.me/353851234567?text=")
        self.assertEqual(invitation.created_by, self.landlord)

    def test_viewers_cannot_invite_or_see_the_link(self):
        self.invite()
        self.client.force_login(make_viewer(self.org))
        response = self.client.get(reverse("tenancies:tenant_detail", args=[self.tenant.pk]))
        self.assertContains(response, "Invited")
        self.assertNotContains(response, "/tenancies/invite/")
        response = self.client.post(reverse("tenancies:tenant_invite", args=[self.tenant.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(TenantInvitation.objects.count(), 1)

    def test_other_organisations_cannot_invite_or_view_the_tenant(self):
        rival, _ = make_landlord(email="rival@example.com", org_name="Rival Lets")
        self.client.force_login(rival)
        self.assertEqual(self.client.get(reverse("tenancies:tenant_detail", args=[self.tenant.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("tenancies:tenant_edit", args=[self.tenant.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("tenancies:tenant_invite", args=[self.tenant.pk])).status_code, 404)
        self.assertFalse(TenantInvitation.objects.exists())

    def test_new_tenant_sets_a_password_and_lands_in_the_portal(self):
        invitation, url = self.invite()
        response = self.client.get(url)
        self.assertContains(response, self.tenant.email)
        self.assertContains(response, "14 College Road")
        response = self.client.post(url, {"password1": "short", "password2": "short"})
        self.assertContains(response, "too short")
        response = self.client.post(url, {"password1": "Lee-river-2026!", "password2": "Lee-river-2027!"})
        self.assertContains(response, "The passwords don&#x27;t match.")
        response = self.client.post(url, {"password1": "Lee-river-2026!", "password2": "Lee-river-2026!"})
        self.assertRedirects(response, reverse("portal:home"), fetch_redirect_response=False)
        user = User.objects.get(email=self.tenant.email)
        self.assertTrue(user.check_password("Lee-river-2026!"))
        self.assertEqual(get_user(self.client), user)
        self.tenant.refresh_from_db()
        invitation.refresh_from_db()
        self.assertEqual(self.tenant.user, user)
        self.assertIsNotNone(invitation.accepted_at)
        self.assertEqual(user.memberships.count(), 0)  # a tenant, not a landlord

    def test_existing_user_must_log_in_then_links(self):
        invitation, url = self.invite()
        user = User.objects.create_user(email=self.tenant.email, password="Old-pass-2025!")
        response = self.client.get(url)
        self.assertRedirects(response, f"{reverse('login')}?next={url}", fetch_redirect_response=False)
        self.client.force_login(user)
        response = self.client.get(url)
        self.assertContains(response, "Link to my login")
        self.tenant.refresh_from_db()
        self.assertIsNone(self.tenant.user)  # nothing happens until they confirm
        response = self.client.post(url)
        self.assertRedirects(response, reverse("portal:home"), fetch_redirect_response=False)
        self.tenant.refresh_from_db()
        self.assertEqual(self.tenant.user, user)
        self.assertTrue(user.check_password("Old-pass-2025!"))

    def test_someone_else_logged_in_is_not_linked(self):
        _, url = self.invite()
        self.client.force_login(self.landlord)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "This invitation is for someone else", status_code=403)
        response = self.client.post(url, {"password1": "Lee-river-2026!", "password2": "Lee-river-2026!"})
        self.assertEqual(response.status_code, 403)
        self.tenant.refresh_from_db()
        self.assertIsNone(self.tenant.user)

    def test_expired_used_and_unknown_links_get_friendly_pages(self):
        invitation, url = self.invite()
        TenantInvitation.objects.filter(pk=invitation.pk).update(expires_at=timezone.now() - timedelta(hours=1))
        response = self.client.get(url)
        self.assertContains(response, "This link has expired", status_code=410)
        response = self.client.post(url, {"password1": "Lee-river-2026!", "password2": "Lee-river-2026!"})
        self.assertEqual(response.status_code, 410)
        self.assertFalse(User.objects.filter(email=self.tenant.email).exists())

        invitation, url = self.invite()
        services.create_user_from_invitation(invitation, password="Lee-river-2026!")
        response = self.client.get(url)
        self.assertContains(response, "already set up", status_code=410)

        response = self.client.get(reverse("tenancies:invite_accept", args=["not-a-real-token"]))
        self.assertContains(response, "We couldn", status_code=404)

    def test_tenant_without_a_tenancy_gets_a_friendly_page(self):
        loner = make_tenant(self.org, first="No", last="Home", email="nohome@example.com")
        invitation, _ = services.invite_tenant(loner)
        url = reverse("tenancies:invite_accept", args=[invitation.token])
        response = self.client.post(url, {"password1": "Lee-river-2026!", "password2": "Lee-river-2026!"})
        self.assertContains(response, "You're all set")
        loner.refresh_from_db()
        self.assertIsNotNone(loner.user)

    def test_portal_user_can_use_the_portal_after_linking(self):
        user = make_portal_user(self.tenant)
        self.client.force_login(user)
        response = self.client.get(reverse("tenancies:tenant_list"))
        self.assertRedirects(response, reverse("portal:home"), fetch_redirect_response=False)
