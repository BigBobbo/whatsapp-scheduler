import gzip
import json
import tempfile
import time
from pathlib import Path

import pyotp
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts import twofactor
from accounts.models import Organisation, TwoFactorDevice, User
from core.testing import make_landlord

PASSWORD = "test-pass-123"


def current_code(device, offset=0):
    return pyotp.TOTP(device.secret).at(time.time() + offset)


class SignupModeTests(TestCase):
    def form(self, **extra):
        data = {"first_name": "Ann", "last_name": "Lord", "email": "ann@example.com",
                "organisation_name": "Ann Lets", "password": "a-long-pass-2026"}
        data.update(extra)
        return data

    @override_settings(SIGNUP_MODE="closed")
    def test_closed(self):
        self.assertEqual(self.client.get(reverse("accounts:signup")).status_code, 404)
        self.client.post(reverse("accounts:signup"), self.form())
        self.assertFalse(User.objects.exists())

    @override_settings(SIGNUP_MODE="token", SIGNUP_TOKEN="s3cret")
    def test_token_required_and_first_user_becomes_admin(self):
        self.assertEqual(self.client.get(reverse("accounts:signup")).status_code, 404)
        self.assertEqual(self.client.get(reverse("accounts:signup") + "?token=wrong").status_code, 404)
        self.assertContains(self.client.get(reverse("accounts:signup") + "?token=s3cret"), 'name="token"')
        self.client.post(reverse("accounts:signup"), self.form(token="s3cret"))
        user = User.objects.get(email="ann@example.com")
        self.assertTrue(user.is_superuser and user.is_staff)
        self.assertTrue(Organisation.objects.filter(name="Ann Lets").exists())

    @override_settings(SIGNUP_MODE="token", SIGNUP_TOKEN="s3cret")
    def test_second_token_signup_is_not_admin(self):
        User.objects.create_superuser(email="root@example.com", password=PASSWORD)
        self.client.post(reverse("accounts:signup"), self.form(token="s3cret"))
        self.assertFalse(User.objects.get(email="ann@example.com").is_superuser)

    @override_settings(SIGNUP_MODE="closed")
    def test_login_page_hides_signup_link(self):
        self.assertNotContains(self.client.get(reverse("login")), reverse("accounts:signup"))


@override_settings(REQUIRE_2FA_FOR_LANDLORDS=True)
class TwoFactorTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()

    def login(self, email="owner@example.com"):
        return self.client.post(reverse("login"), {"username": email, "password": PASSWORD})

    def enable(self):
        device = twofactor.start_setup(self.user)
        codes = twofactor.confirm(device, current_code(device))
        self.assertIsNotNone(codes)
        device.last_used_step = 0  # allow the next test code in the same 30 s step
        device.save()
        return device, codes

    def test_landlord_without_2fa_is_sent_to_setup(self):
        self.login()
        response = self.client.get(reverse("dashboard:home"))
        self.assertRedirects(response, reverse("accounts:2fa_setup"), fetch_redirect_response=False)
        page = self.client.get(reverse("accounts:2fa_setup"))
        self.assertContains(page, "<svg")
        device = TwoFactorDevice.objects.get(user=self.user)
        response = self.client.post(reverse("accounts:2fa_setup"), {"code": current_code(device)})
        self.assertContains(response, "recovery codes")
        self.assertEqual(self.client.get(reverse("dashboard:home")).status_code, 200)

    def test_wrong_setup_code_rejected(self):
        self.login()
        self.client.get(reverse("accounts:2fa_setup"))
        self.client.post(reverse("accounts:2fa_setup"), {"code": "000000"})
        self.assertFalse(TwoFactorDevice.objects.get(user=self.user).is_confirmed)

    def test_login_needs_code_once_enabled(self):
        device, _ = self.enable()
        response = self.login()
        self.assertRedirects(response, reverse("accounts:2fa_verify"), fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)
        response = self.client.post(reverse("accounts:2fa_verify"), {"code": current_code(device)})
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_code_cannot_be_replayed(self):
        device, _ = self.enable()
        code = current_code(device)
        self.assertTrue(twofactor.verify_code(device, code))
        self.assertFalse(twofactor.verify_code(device, code))

    def test_recovery_code_works_once(self):
        device, codes = self.enable()
        self.login()
        self.client.post(reverse("accounts:2fa_verify"), {"code": codes[0].lower()})
        self.assertIn("_auth_user_id", self.client.session)
        device.refresh_from_db()
        self.assertFalse(twofactor.use_recovery_code(device, codes[0]))

    def test_too_many_wrong_codes_restart_login(self):
        self.enable()
        self.login()
        for _ in range(5):
            response = self.client.post(reverse("accounts:2fa_verify"), {"code": "123456"})
        self.assertRedirects(response, reverse("login"), fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_admin_login_goes_through_app_login(self):
        response = self.client.get("/admin/login/?next=/admin/")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(reverse("login")))


class BackupTests(TestCase):
    def test_backup_command_and_download_for_admin_only(self):
        user, _ = make_landlord()
        with tempfile.TemporaryDirectory() as tmp, override_settings(BACKUP_DIR=Path(tmp), BACKUP_KEEP=14, REQUIRE_2FA_FOR_LANDLORDS=False):
            call_command("backup_data", stdout=open("/dev/null", "w"))
            files = list(Path(tmp).glob("lettings-*.json.gz"))
            self.assertEqual(len(files), 1)
            data = json.loads(gzip.open(files[0], "rt").read())
            self.assertTrue(any(row["model"] == "accounts.organisation" for row in data))
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse("accounts:backups")).status_code, 403)
            user.is_superuser = user.is_staff = True
            user.save()
            self.assertContains(self.client.get(reverse("accounts:backups")), files[0].name)
            response = self.client.get(reverse("accounts:backup_download", args=[files[0].name]))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(self.client.get(reverse("accounts:backup_download", args=["db.sqlite3"])).status_code, 404)


class DemoRemovalTests(TestCase):
    def test_remove_demo(self):
        call_command("seed_demo", stdout=open("/dev/null", "w"))
        self.assertTrue(User.objects.filter(email="landlord@example.com").exists())
        call_command("seed_demo", "--remove", stdout=open("/dev/null", "w"))
        self.assertFalse(User.objects.filter(email__in=["landlord@example.com", "aoife@example.com"]).exists())
        self.assertFalse(Organisation.objects.exists())
