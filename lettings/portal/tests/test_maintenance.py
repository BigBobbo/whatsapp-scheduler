"""Help: reporting a problem, following its updates and adding to them."""

from django.core import mail
from django.urls import reverse

from maintenance.models import MaintenanceRequest, MaintenanceUpdate
from maintenance.services import add_update, create_request
from tenancies.models import Tenancy

from .helpers import (
    D,
    PortalTestCase,
    make_joint_house,
    month_start,
    png_upload,
    tenant_user,
)

Priority = MaintenanceRequest.Priority


def report(**overrides):
    data = {
        "title": "Shower won't drain",
        "category": "plumbing",
        "description": "Since Sunday. I tried a plunger.",
        "urgency": "routine",
        "where": "room",
        "access_permission": "on",
        "shared_with_house": "on",
    }
    data.update(overrides)
    return {key: value for key, value in data.items() if value is not None}


class ReportProblemTests(PortalTestCase):
    def setUp(self):
        self.login()
        self.url = reverse("portal:maintenance_new")

    def test_the_form_starts_with_the_tenants_own_room(self):
        form = self.client.get(self.url).context["form"]
        self.assertEqual(form["where"].initial, "room")
        self.assertEqual(form.fields["where"].choices[0], ("room", "My room (Room 1)"))

    def test_reporting_a_problem_creates_a_request_for_the_right_house_and_room(self):
        response = self.client.post(self.url, report(photos=png_upload()))
        job = MaintenanceRequest.objects.get()
        self.assertRedirects(response, reverse("portal:maintenance_detail", args=[job.pk]))
        self.assertEqual(job.organisation, self.org)
        self.assertEqual(job.property, self.tenancy.property)
        self.assertEqual(job.room, self.aoife.room)
        self.assertEqual(job.reported_by_tenant, self.aoife.tenant)
        self.assertEqual(job.reported_by_user, self.aoife_user)
        self.assertEqual(job.category, "plumbing")
        self.assertEqual(job.priority, Priority.NORMAL)
        self.assertTrue(job.access_permission)
        self.assertTrue(job.shared_with_house)
        self.assertEqual(job.photos.count(), 1)
        self.assertEqual(len(mail.outbox), 1)  # the landlord is told
        self.assertIn("Shower won't drain", mail.outbox[0].subject)
        page = self.client.get(reverse("portal:maintenance"))
        self.assertContains(page, "Shower won&#x27;t drain")
        self.assertContains(page, "by you")

    def test_a_shared_area_has_no_room(self):
        self.client.post(self.url, report(where="shared", shared_with_house=None, access_permission=None))
        job = MaintenanceRequest.objects.get()
        self.assertIsNone(job.room)
        self.assertFalse(job.shared_with_house)
        self.assertFalse(job.access_permission)

    def test_urgency_sets_the_priority_or_the_emergency(self):
        self.client.post(self.url, report(title="Window latch loose", urgency="soon", category="other"))
        self.assertEqual(MaintenanceRequest.objects.get(title="Window latch loose").priority, Priority.HIGH)
        response = self.client.post(self.url, report(title="Boiler", urgency="no_heat", category="heating"))
        job = MaintenanceRequest.objects.get(title="Boiler")
        self.assertEqual((job.urgent_issue, job.priority), ("no_heat", Priority.URGENT))
        detail = self.client.get(response["Location"])
        self.assertContains(detail, "What to do now")
        self.assertContains(detail, "Note any fault code")

    def test_emergencies_in_the_wording_are_spotted(self):
        self.client.post(self.url, report(title="Water leaking through the ceiling", urgency="routine"))
        job = MaintenanceRequest.objects.get()
        self.assertEqual((job.urgent_issue, job.priority), ("leak", Priority.URGENT))

    def test_a_title_is_required_and_the_choices_are_checked(self):
        response = self.client.post(self.url, report(title="", urgency="whenever", where="kitchen"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.context["form"].errors), {"title", "urgency", "where"})
        self.assertFalse(MaintenanceRequest.objects.exists())

    def test_a_bad_photo_is_refused_and_nothing_is_saved(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        response = self.client.post(self.url, report(photos=SimpleUploadedFile("x.png", b"not an image")))
        self.assertIn("photos", response.context["form"].errors)
        self.assertFalse(MaintenanceRequest.objects.exists())

    def test_a_tenant_without_a_room_reports_for_the_house(self):
        member = self.cian
        member.room = None
        member.save(update_fields=["room"])
        self.login(self.cian_user)
        form = self.client.get(self.url).context["form"]
        self.assertNotIn("where", form.fields)
        self.client.post(self.url, report(where=None))
        self.assertIsNone(MaintenanceRequest.objects.get().room)

    def test_an_ended_tenancy_cannot_report_new_problems(self):
        old = make_joint_house(self.org, [("Sinéad", "Lynch")], start=month_start(-14), rent=D("600.00"),
                               property_name="22 Castle View", kind=Tenancy.Kind.INDIVIDUAL)
        self.login(tenant_user(old.members.get().tenant))
        response = self.client.post(self.url, report(where="shared"))
        self.assertRedirects(response, reverse("portal:maintenance"))
        self.assertFalse(MaintenanceRequest.objects.exists())


class RequestDetailTests(PortalTestCase):
    def setUp(self):
        self.job = create_request(
            organisation=self.org, property=self.tenancy.property, room=self.aoife.room, title="Desk lamp sparking",
            category="electrical", reported_by_tenant=self.aoife.tenant, reported_by_user=self.aoife_user,
            notify=False,
        )
        self.url = reverse("portal:maintenance_detail", args=[self.job.pk])
        self.login()

    def test_detail_shows_public_updates_only(self):
        add_update(self.job, self.landlord, "Electrician quoted €90; tenant may have overloaded it", internal=True,
                   notify=False)
        add_update(self.job, self.landlord, "An electrician is booked for Monday morning.", new_status="in_progress",
                   notify=False)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "An electrician is booked for Monday morning.")
        self.assertContains(response, "Status changed to <strong>In progress</strong>")
        self.assertNotContains(response, "overloaded")
        self.assertNotContains(response, "Electrician quoted")
        self.assertEqual(len(response.context["updates"]), 1)

    def test_adding_a_comment(self):
        response = self.client.post(self.url, {"body": "It's getting worse.", "photos": png_upload()})
        self.assertRedirects(response, self.url)
        update = MaintenanceUpdate.objects.get(request=self.job)
        self.assertTrue(update.is_from_tenant)
        self.assertFalse(update.is_internal)
        self.assertEqual(update.author, self.aoife_user)
        self.assertEqual(update.body, "It's getting worse.")
        self.assertEqual(self.job.photos.count(), 1)
        self.assertEqual(len(mail.outbox), 1)  # emailed to the landlord
        page = self.client.get(self.url)
        self.assertContains(page, "It&#x27;s getting worse.")
        photo_url = reverse("maintenance:photo", args=[self.job.photos.get().pk])
        self.assertContains(page, photo_url)
        self.assertEqual(self.client.get(photo_url).status_code, 200)

    def test_an_empty_comment_is_refused(self):
        response = self.client.post(self.url, {"body": "   "})
        self.assertEqual(response.status_code, 200)
        self.assertIn("body", response.context["form"].errors)
        self.assertFalse(MaintenanceUpdate.objects.exists())

    def test_housemates_see_first_names_only(self):
        add_update(self.job, self.cian_user, "Mine flickers too.", notify=False)
        response = self.client.get(self.url)
        self.assertContains(response, "<strong>Cian</strong>", html=True)
        self.assertNotContains(response, "Walsh")
