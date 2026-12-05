import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.core import mail
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import Http404
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.models import Membership, User
from core.testing import make_landlord, make_property, make_tenancy
from maintenance import demo, services
from maintenance.forms import TenantCommentForm, TenantRequestForm
from maintenance.models import MaintenancePhoto, MaintenanceRequest, MaintenanceUpdate

Category = MaintenanceRequest.Category
Priority = MaintenanceRequest.Priority
Status = MaintenanceRequest.Status
UrgentIssue = MaintenanceRequest.UrgentIssue


def image_bytes(fmt="PNG", mode="RGB", size=(48, 32), exif=None):
    buffer = BytesIO()
    image = Image.new(mode, size, (200, 40, 40, 128) if mode == "RGBA" else (200, 40, 40))
    if exif is not None:
        image.save(buffer, format=fmt, exif=exif)
    else:
        image.save(buffer, format=fmt)
    return buffer.getvalue()


def photo_upload(name="problem.png", **kwargs):
    return SimpleUploadedFile(name, image_bytes(**kwargs), content_type="image/png")


class TempMediaMixin:
    """Store uploads in a throwaway directory (never the project's media folder); fast password hashing."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._media_root = tempfile.mkdtemp(prefix="lettings-test-media-")
        cls._media_override = override_settings(
            MEDIA_ROOT=cls._media_root, PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
        )
        cls._media_override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._media_override.disable()
        shutil.rmtree(cls._media_root, ignore_errors=True)
        super().tearDownClass()


class MaintenanceTestCase(TempMediaMixin, TestCase):
    def setUp(self):
        self.owner, self.org = make_landlord()
        today = timezone.localdate()
        self.start, self.end = today - timedelta(days=60), today + timedelta(days=200)
        self.tenancy = make_tenancy(
            self.org, tenants=2, start=self.start, end=self.end, property_name="14 College Road"
        )
        self.house = self.tenancy.property
        self.a, self.b = list(self.tenancy.members.select_related("tenant", "room").order_by("id"))
        self.user_a = self._tenant_user(self.a, "aoife@example.com")
        self.user_b = self._tenant_user(self.b, "cian@example.com")
        self.other_owner, self.other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        self.other_tenancy = make_tenancy(
            self.other_org, tenants=1, start=self.start, end=self.end, property_name="9 Elsewhere Avenue"
        )
        mail.outbox.clear()

    def _tenant_user(self, member, email):
        user = User.objects.create_user(email=email, password="tenant-pass-123")
        member.tenant.user = user
        member.tenant.save(update_fields=["user"])
        return user

    def make_job(self, **kwargs):
        defaults = {
            "organisation": self.org,
            "property": self.house,
            "title": "Kitchen tap drips",
            "category": Category.PLUMBING,
            "reported_by_user": self.owner,
            "notify": False,
        }
        defaults.update(kwargs)
        return services.create_request(**defaults)


class DetectionTests(TestCase):
    def test_spots_emergencies_in_plain_words(self):
        cases = {
            "No heating since last night": UrgentIssue.NO_HEAT,
            "The boiler isn’t working": UrgentIssue.NO_HEAT,
            "no hot water for showers": UrgentIssue.NO_HEAT,
            "We have no water at all": UrgentIssue.NO_WATER,
            "Power cut in the whole house": UrgentIssue.NO_POWER,
            "Water leaking through the kitchen ceiling": UrgentIssue.LEAK,
            "I can smell gas in the kitchen": UrgentIssue.GAS,
            "Front door won't lock": UrgentIssue.SECURITY,
            "Shower drains slowly": "",
            "Wi-Fi is slow upstairs": "",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(services.detect_urgent_issue(text), expected)


class CreateRequestTests(MaintenanceTestCase):
    def test_tenant_report_of_no_heat_is_urgent_and_emails_landlord(self):
        job = services.create_request(
            organisation=self.org,
            property=self.house,
            title="No heating since last night",
            description="Radiators are cold.",
            category=Category.HEATING,
            reported_by_tenant=self.a.tenant,
            reported_by_user=self.user_a,
        )
        self.assertEqual(job.priority, Priority.URGENT)
        self.assertEqual(job.urgent_issue, UrgentIssue.NO_HEAT)
        self.assertTrue(job.is_urgent)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["owner@example.com"])
        self.assertTrue(mail.outbox[0].subject.startswith("URGENT"))
        self.assertIn(reverse("maintenance:detail", args=[job.pk]), mail.outbox[0].body)

    def test_explicit_emergency_forces_urgent_and_security_defaults_high(self):
        job = self.make_job(title="Window", urgent_issue=UrgentIssue.SECURITY, priority=Priority.LOW)
        self.assertEqual(job.priority, Priority.URGENT)
        job = self.make_job(title="Better lock for my room", category=Category.SECURITY, urgent_issue="")
        self.assertEqual(job.priority, Priority.HIGH)

    def test_landlord_logging_for_a_tenant_confirms_by_email(self):
        self.make_job(reported_by_tenant=self.a.tenant, notify=True)
        self.assertEqual([m.to for m in mail.outbox], [[self.a.tenant.email]])

    def test_scope_is_checked(self):
        other_house = self.other_tenancy.property
        with self.assertRaises(ValueError):
            self.make_job(property=other_house)
        _, rooms = make_property(self.org, name="2 Second Street", rooms=1)
        with self.assertRaises(ValueError):
            self.make_job(room=rooms[0])
        with self.assertRaises(ValueError):
            self.make_job(reported_by_tenant=self.other_tenancy.members.get().tenant)

    def test_tenants_only_report_for_themselves_where_they_live(self):
        with self.assertRaises(PermissionDenied):
            self.make_job(reported_by_tenant=self.b.tenant, reported_by_user=self.user_a)
        second_house, _ = make_property(self.org, name="2 Second Street", rooms=1)
        with self.assertRaises(PermissionDenied):
            self.make_job(property=second_house, reported_by_tenant=self.a.tenant, reported_by_user=self.user_a)

    def test_viewer_cannot_log_requests(self):
        viewer = User.objects.create_user(email="viewer@example.com", password="viewer-pass-123")
        Membership.objects.create(organisation=self.org, user=viewer, role=Membership.Role.VIEWER)
        with self.assertRaises(PermissionDenied):
            self.make_job(reported_by_user=viewer)


class UpdateTests(MaintenanceTestCase):
    def setUp(self):
        super().setUp()
        self.job = self.make_job(reported_by_tenant=self.a.tenant, reported_by_user=self.user_a)

    def test_landlord_update_changes_status_and_emails_tenant(self):
        update = services.add_update(self.job, self.owner, "Plumber booked for Tuesday.", new_status=Status.IN_PROGRESS)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, Status.IN_PROGRESS)
        self.assertEqual((update.previous_status, update.status_change), (Status.OPEN, Status.IN_PROGRESS))
        self.assertFalse(update.is_from_tenant)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.a.tenant.email])
        self.assertIn("Plumber booked for Tuesday.", mail.outbox[0].body)

    def test_internal_note_emails_nobody(self):
        update = services.add_update(self.job, self.owner, "Quote was €180.", internal=True)
        self.assertTrue(update.is_internal)
        self.assertEqual(mail.outbox, [])

    def test_tenant_update_emails_landlord(self):
        update = services.add_update(self.job, self.user_a, "Still dripping, worse at night.")
        self.assertTrue(update.is_from_tenant)
        self.assertEqual(mail.outbox[0].to, ["owner@example.com"])
        self.assertIn("Still dripping", mail.outbox[0].body)

    def test_tenants_cannot_add_internal_notes_change_status_or_comment_elsewhere(self):
        with self.assertRaises(PermissionDenied):
            services.add_update(self.job, self.user_a, "x", internal=True)
        with self.assertRaises(PermissionDenied):
            services.add_update(self.job, self.user_a, "x", new_status=Status.RESOLVED)
        private = self.make_job(title="Private", reported_by_tenant=self.a.tenant, shared_with_house=False)
        with self.assertRaises(PermissionDenied):
            services.add_update(private, self.user_b, "Can I see this?")

    def test_resolving_sets_resolved_at_and_reopening_clears_it(self):
        services.add_update(self.job, self.owner, "Fixed.", new_status=Status.RESOLVED)
        self.job.refresh_from_db()
        self.assertIsNotNone(self.job.resolved_at)
        services.add_update(self.job, self.owner, "", new_status=Status.OPEN)
        self.job.refresh_from_db()
        self.assertIsNone(self.job.resolved_at)

    def test_empty_update_is_refused(self):
        with self.assertRaises(ValueError):
            services.add_update(self.job, self.owner, "   ")

    def test_change_details_is_an_internal_timeline_entry(self):
        note = services.change_details(
            self.job, author=self.owner, priority=Priority.HIGH, assigned_to="Murphy Plumbing 087 555 0123"
        )
        self.job.refresh_from_db()
        self.assertEqual(self.job.priority, Priority.HIGH)
        self.assertEqual(self.job.assigned_to, "Murphy Plumbing 087 555 0123")
        self.assertTrue(note.is_internal)
        self.assertIn("Murphy Plumbing", note.body)
        self.assertIsNone(services.change_details(self.job, author=self.owner, priority=Priority.HIGH))
        with self.assertRaises(PermissionDenied):
            services.change_details(self.job, author=self.user_a, priority=Priority.LOW)
        self.assertEqual(mail.outbox, [])


class TenantVisibilityTests(MaintenanceTestCase):
    def test_requests_for_member_follow_the_sharing_rules(self):
        mine_private = self.make_job(title="A private", reported_by_tenant=self.a.tenant, shared_with_house=False)
        house = self.make_job(title="Boiler service")
        b_room = self.make_job(title="B room", room=self.b.room, shared_with_house=False)
        landlord_only = self.make_job(title="Landlord only", shared_with_house=False)
        second_house, _ = make_property(self.org, name="2 Second Street", rooms=1)
        elsewhere = self.make_job(title="Elsewhere", property=second_house)
        other_org = services.create_request(
            organisation=self.other_org,
            property=self.other_tenancy.property,
            title="Other landlord",
            reported_by_user=self.other_owner,
            notify=False,
        )
        before = self.make_job(title="Fixed before A moved in")
        long_ago = timezone.now() - timedelta(days=400)
        MaintenanceRequest.objects.filter(pk=before.pk).update(
            created_at=long_ago, resolved_at=long_ago + timedelta(days=2), status=Status.RESOLVED
        )

        seen_by_a = set(services.requests_for_member(self.a).values_list("title", flat=True))
        seen_by_b = set(services.requests_for_member(self.b).values_list("title", flat=True))
        self.assertEqual(seen_by_a, {mine_private.title, house.title})
        self.assertEqual(seen_by_b, {house.title, b_room.title})
        for hidden in (landlord_only, elsewhere, other_org, before):
            self.assertNotIn(hidden.title, seen_by_a | seen_by_b)

    def test_request_for_member_never_includes_internal_notes(self):
        job = self.make_job(reported_by_tenant=self.a.tenant)
        services.add_update(job, self.owner, "Booked for Tuesday.", notify=False)
        services.add_update(job, self.owner, "Contractor is pricey.", internal=True)
        services.add_update(job, self.user_a, "Thanks!", notify=False)
        seen = services.request_for_member(self.a, job.pk)
        self.assertEqual([u.body for u in seen.public_updates], ["Booked for Tuesday.", "Thanks!"])
        listed = services.requests_for_member(self.a).get(pk=job.pk)
        self.assertNotIn("Contractor is pricey.", [u.body for u in listed.public_updates])

    def test_request_for_member_404s_for_hidden_requests(self):
        private = self.make_job(reported_by_tenant=self.a.tenant, shared_with_house=False)
        with self.assertRaises(Http404):
            services.request_for_member(self.b, private.pk)
        with self.assertRaises(Http404):
            services.request_for_member(self.other_tenancy.members.get(), private.pk)

    def test_user_can_view_request(self):
        private = self.make_job(reported_by_tenant=self.a.tenant, shared_with_house=False)
        self.assertTrue(services.user_can_view_request(self.owner, private))
        self.assertTrue(services.user_can_view_request(self.user_a, private))
        self.assertFalse(services.user_can_view_request(self.user_b, private))
        self.assertFalse(services.user_can_view_request(self.other_owner, private))


class PhotoTests(MaintenanceTestCase):
    def test_photos_are_reencoded_as_jpeg_without_metadata(self):
        exif = Image.Exif()
        exif[0x010E] = "Taken at 14 College Road"  # ImageDescription
        jpeg = SimpleUploadedFile("p.jpg", image_bytes(fmt="JPEG", exif=exif), content_type="image/jpeg")
        transparent = photo_upload(mode="RGBA")
        job = self.make_job(photos=[jpeg, transparent])
        photos = list(job.photos.all())
        self.assertEqual(len(photos), 2)
        for photo in photos:
            self.assertTrue(photo.image.name.startswith("maintenance/"))
            self.assertTrue(photo.image.name.endswith(".jpg"))
            with photo.image.open("rb") as handle, Image.open(handle) as stored:
                self.assertEqual(stored.format, "JPEG")
                self.assertEqual(len(stored.getexif()), 0)
            self.assertEqual((photo.width, photo.height), (48, 32))

    def test_non_images_are_refused_before_anything_is_saved(self):
        with self.assertRaises(ValidationError):
            self.make_job(title="Bad photo", photos=[SimpleUploadedFile("x.png", b"not an image")])
        self.assertFalse(MaintenanceRequest.objects.filter(title="Bad photo").exists())

    def test_add_photos_checks_who_is_uploading(self):
        private = self.make_job(reported_by_tenant=self.a.tenant, shared_with_house=False)
        self.assertEqual(len(services.add_photos(private, [photo_upload()], uploaded_by=self.user_a)), 1)
        with self.assertRaises(PermissionDenied):
            services.add_photos(private, [photo_upload()], uploaded_by=self.user_b)


class BoardTests(MaintenanceTestCase):
    def test_board_groups_by_status_with_urgent_first(self):
        normal = self.make_job(title="Loose tile")
        urgent = self.make_job(title="Burst pipe under sink")
        MaintenanceRequest.objects.filter(pk=normal.pk).update(created_at=timezone.now() - timedelta(days=3))
        done = self.make_job(title="Smoke alarm battery")
        services.add_update(done, self.owner, "Replaced.", new_status=Status.RESOLVED, notify=False)
        groups = {g.status: g for g in services.board(self.org)}
        self.assertEqual([j.title for j in groups[Status.OPEN].requests], [urgent.title, normal.title])
        self.assertEqual([j.title for j in groups[Status.RESOLVED].requests], [done.title])
        summary = services.summary(self.org)
        self.assertEqual((summary.active, summary.urgent, summary.resolved_recently), (2, 1, 1))
        self.assertEqual(summary.urgent_requests, [urgent])

    def test_board_filters(self):
        self.make_job(title="Low one", priority=Priority.LOW, urgent_issue="")
        second_house, _ = make_property(self.org, name="2 Second Street", rooms=1)
        self.make_job(title="Second house", property=second_house)
        titles = lambda groups: [j.title for g in groups for j in g.requests]  # noqa: E731
        self.assertEqual(titles(services.board(self.org, priority=Priority.LOW)), ["Low one"])
        self.assertEqual(titles(services.board(self.org, property=second_house)), ["Second house"])


class ViewTests(MaintenanceTestCase):
    def setUp(self):
        super().setUp()
        self.job = self.make_job(title="Shower won't drain", reported_by_tenant=self.a.tenant, shared_with_house=False)
        self.other_job = services.create_request(
            organisation=self.other_org,
            property=self.other_tenancy.property,
            title="Other landlord's problem",
            reported_by_user=self.other_owner,
            notify=False,
        )

    def test_home_lists_only_this_organisations_requests(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("maintenance:home"))
        self.assertContains(response, "Shower won&#x27;t drain")
        self.assertNotContains(response, "Other landlord")

    def test_home_filters_and_empty_state(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("maintenance:home"), {"priority": "low"})
        self.assertNotContains(response, "Shower won&#x27;t drain")
        self.client.force_login(self.other_owner)
        MaintenanceRequest.objects.filter(organisation=self.other_org).delete()
        response = self.client.get(reverse("maintenance:home"))
        self.assertContains(response, "No maintenance requests yet")

    def test_create_view_logs_a_request_with_photos(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("maintenance:create"),
            {
                "property": self.house.pk,
                "room": self.a.room.pk,
                "title": "Water leaking from the ceiling",
                "description": "Under the bathroom.",
                "category": Category.PLUMBING,
                "urgent_issue": "",
                "priority": Priority.NORMAL,
                "reported_by_tenant": self.a.tenant.pk,
                "shared_with_house": "on",
                "photos": [photo_upload("one.png"), photo_upload("two.png")],
            },
        )
        job = MaintenanceRequest.objects.get(title="Water leaking from the ceiling")
        self.assertRedirects(response, reverse("maintenance:detail", args=[job.pk]))
        self.assertEqual(job.reported_by_user, self.owner)
        self.assertEqual(job.photos.count(), 2)
        self.assertEqual(job.priority, Priority.NORMAL)  # the landlord chose; detection only applies when unstated
        self.assertEqual(job.urgent_issue, "")

    def test_create_view_rejects_rooms_and_tenants_from_elsewhere(self):
        self.client.force_login(self.owner)
        second_house, rooms = make_property(self.org, name="2 Second Street", rooms=1)
        response = self.client.post(
            reverse("maintenance:create"),
            {
                "property": second_house.pk,
                "room": self.a.room.pk,
                "title": "Something",
                "category": Category.OTHER,
                "priority": Priority.NORMAL,
                "reported_by_tenant": self.a.tenant.pk,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("room", response.context["form"].errors)
        self.assertIn("reported_by_tenant", response.context["form"].errors)
        response = self.client.post(
            reverse("maintenance:create"),
            {"property": self.other_tenancy.property.pk, "title": "x", "category": "other", "priority": "normal"},
        )
        self.assertIn("property", response.context["form"].errors)

    def test_detail_shows_timeline_with_internal_notes_marked(self):
        services.add_update(self.job, self.owner, "Called the plumber.", internal=True)
        self.client.force_login(self.owner)
        response = self.client.get(reverse("maintenance:detail", args=[self.job.pk]))
        self.assertContains(response, "Called the plumber.")
        self.assertContains(response, "Internal note")

    def test_other_organisation_gets_404_everywhere(self):
        self.client.force_login(self.other_owner)
        for name in (
            "maintenance:detail",
            "maintenance:add_update",
            "maintenance:change_details",
            "maintenance:add_photos",
        ):
            url = reverse(name, args=[self.job.pk])
            response = self.client.get(url) if name == "maintenance:detail" else self.client.post(url, {"body": "x"})
            self.assertEqual(response.status_code, 404, name)

    def test_add_update_view_changes_status_and_emails(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("maintenance:add_update", args=[self.job.pk]),
            {"body": "Plumber coming at 10.", "new_status": Status.IN_PROGRESS},
        )
        self.assertRedirects(response, reverse("maintenance:detail", args=[self.job.pk]))
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, Status.IN_PROGRESS)
        self.assertEqual(len(mail.outbox), 1)
        response = self.client.post(reverse("maintenance:add_update", args=[self.job.pk]), {"body": ""})
        self.assertEqual(response.status_code, 400)

    def test_change_details_and_add_photos_views(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("maintenance:change_details", args=[self.job.pk]),
            {"details-priority": Priority.URGENT, "details-category": Category.PLUMBING, "details-assigned_to": "Joe"},
        )
        self.assertEqual(response.status_code, 302)
        self.job.refresh_from_db()
        self.assertEqual((self.job.priority, self.job.assigned_to), (Priority.URGENT, "Joe"))
        response = self.client.post(reverse("maintenance:add_photos", args=[self.job.pk]), {"photos": [photo_upload()]})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.job.photos.count(), 1)

    def test_viewer_can_look_but_not_change(self):
        viewer = User.objects.create_user(email="viewer@example.com", password="viewer-pass-123")
        Membership.objects.create(organisation=self.org, user=viewer, role=Membership.Role.VIEWER)
        self.client.force_login(viewer)
        response = self.client.get(reverse("maintenance:detail", args=[self.job.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Post update")
        response = self.client.post(reverse("maintenance:add_update", args=[self.job.pk]), {"body": "x"})
        self.assertEqual(response.status_code, 403)

    def test_tenants_and_strangers_cannot_open_landlord_pages(self):
        self.client.force_login(self.user_a)
        for url in (reverse("maintenance:home"), reverse("maintenance:detail", args=[self.job.pk])):
            response = self.client.get(url)
            self.assertRedirects(response, reverse("portal:home"), fetch_redirect_response=False)
        self.client.logout()
        response = self.client.get(reverse("maintenance:home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_photo_downloads_are_access_checked(self):
        photo = services.add_photos(self.job, [photo_upload()], uploaded_by=self.owner)[0]
        url = reverse("maintenance:photo", args=[photo.pk])
        for user, expected in (
            (self.owner, 200),
            (self.user_a, 200),  # reported it
            (self.user_b, 404),  # private to A
            (self.other_owner, 404),
        ):
            self.client.force_login(user)
            response = self.client.get(url)
            self.assertEqual(response.status_code, expected, user.email)
            if expected == 200:
                self.assertEqual(response["Content-Type"], "image/jpeg")
                self.assertTrue(b"".join(response.streaming_content).startswith(b"\xff\xd8"))
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)


class PortalFormTests(MaintenanceTestCase):
    """The forms the tenant portal can reuse."""

    def test_tenant_request_form_reports_for_the_tenant(self):
        form = TenantRequestForm(
            {"title": "Water leaking under the sink", "category": Category.PLUMBING, "where": "room"},
            {"photos": [photo_upload()]},
        )
        self.assertTrue(form.is_valid(), form.errors)
        job = form.save(member=self.a, user=self.user_a)
        self.assertEqual((job.property, job.room, job.reported_by_tenant), (self.house, self.a.room, self.a.tenant))
        self.assertEqual(job.urgent_issue, UrgentIssue.LEAK)  # spotted in the text
        self.assertEqual(job.photos.count(), 1)
        self.assertEqual(mail.outbox[0].to, ["owner@example.com"])
        self.assertIn(job, services.requests_for_member(self.a))

    def test_tenant_comment_form(self):
        job = self.make_job(reported_by_tenant=self.a.tenant)
        form = TenantCommentForm({"body": "It's getting worse."})
        self.assertTrue(form.is_valid(), form.errors)
        update = form.save(job=job, user=self.user_a)
        self.assertTrue(update.is_from_tenant)
        self.assertEqual(update.author_name, self.a.tenant.full_name)  # never the email address


class DemoTests(TempMediaMixin, TestCase):
    def test_seed_is_idempotent(self):
        owner, org = make_landlord()
        today = timezone.localdate()
        make_tenancy(
            org,
            tenants=2,
            start=today - timedelta(days=60),
            end=today + timedelta(days=200),
            property_name="14 College Road",
        )
        self.assertEqual(demo.seed(org), 3)
        self.assertEqual(demo.seed(org), 0)
        heating = MaintenanceRequest.objects.get(organisation=org, title="No heating or hot water")
        self.assertTrue(heating.is_urgent)
        self.assertEqual(heating.status, Status.IN_PROGRESS)
        self.assertTrue(heating.updates.filter(is_internal=True).exists())
        resolved = MaintenanceRequest.objects.get(organisation=org, status=Status.RESOLVED)
        self.assertGreaterEqual(resolved.updates.count(), 2)
        self.assertEqual(MaintenancePhoto.objects.count(), 0)
        self.assertFalse(MaintenanceUpdate.objects.filter(request__organisation=org, body="").exists())
        self.assertEqual(mail.outbox, [])
