from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import Membership, User
from core.testing import make_landlord, make_property, make_tenancy, make_tenant
from core.utils import today
from properties import services
from properties.models import Property, Room
from tenancies.models import Tenancy, TenancyMember
from tenancies.services import create_tenancy

D = Decimal


def current_dates():
    """A tenancy that covers today whenever the tests run."""
    return today() - timedelta(days=60), today() + timedelta(days=200)


def rooms_formset(rows, initial=0, prefix="rooms"):
    data = {
        f"{prefix}-TOTAL_FORMS": str(len(rows)),
        f"{prefix}-INITIAL_FORMS": str(initial),
        f"{prefix}-MIN_NUM_FORMS": "0",
        f"{prefix}-MAX_NUM_FORMS": "40",
    }
    for index, row in enumerate(rows):
        for key, value in row.items():
            data[f"{prefix}-{index}-{key}"] = value
    return data


def property_data(**overrides):
    data = {
        "name": "9 Mardyke Walk",
        "address_line1": "9 Mardyke Walk",
        "town": "Cork",
        "county": "Cork",
        "eircode": "t12 x7y9",
        "ber_rating": "C1",
        "ber_number": "100 200 300",
    }
    data.update(overrides)
    return data


class PropertyServiceTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()

    def test_summary_counts_occupants_and_monthly_rent_roll(self):
        start, end = current_dates()
        tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), start=start, end=end)
        Room.objects.create(property=tenancy.property, name="Box room", sort_order=5)
        summary = services.property_summaries(self.org)[0]
        self.assertEqual((summary.occupied, summary.rooms), (2, 3))
        self.assertEqual(summary.rent_roll, D("1000.00"))
        self.assertEqual(summary.current, [tenancy])
        self.assertEqual(summary.occupancy_percent, 67)
        totals = services.portfolio_totals([summary])
        self.assertEqual(totals["vacant"], 1)

    def test_weekly_rent_counts_as_monthly_equivalent(self):
        start, end = current_dates()
        make_tenancy(
            self.org, tenants=1, rent=D("120.00"), start=start, end=end, frequency=Tenancy.Frequency.WEEKLY
        )
        summary = services.property_summaries(self.org)[0]
        self.assertEqual(summary.rent_roll, D("520.00"))  # 120 x 52 / 12

    def test_vacant_property_shows_next_tenancy(self):
        start = today() + timedelta(days=30)
        tenancy = make_tenancy(self.org, tenants=2, start=start, end=start + timedelta(days=270), activate=False)
        summary = services.property_summaries(self.org)[0]
        self.assertEqual(summary.occupied, 0)
        self.assertEqual(summary.current, [])
        self.assertEqual(summary.next, tenancy)
        self.assertEqual(summary.rent_roll, D("0.00"))

    def test_summaries_are_scoped_to_the_organisation(self):
        _, other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        make_property(other_org, name="Elsewhere")
        make_property(self.org, name="Mine")
        self.assertEqual([s.property.name for s in services.property_summaries(self.org)], ["Mine"])

    def test_room_occupancy_and_upcoming(self):
        start, end = current_dates()
        tenancy = make_tenancy(self.org, tenants=2, start=start, end=end)
        room = tenancy.members.order_by("id").first().room
        next_year = create_tenancy(
            property=tenancy.property,
            kind=Tenancy.Kind.INDIVIDUAL,
            start_date=end + timedelta(days=90),
            end_date=end + timedelta(days=360),
            rent_amount=D("600"),
            members=[{"tenant": make_tenant(self.org, first="Next", last="Year"), "room": room}],
        )
        rooms, unassigned = services.room_occupancy(tenancy.property)
        first = next(r for r in rooms if r.room == room)
        self.assertEqual(len(first.occupants), 1)
        self.assertEqual([m.tenancy for m in first.upcoming], [next_year])
        self.assertEqual(unassigned, [])

    def test_remove_room_archives_when_it_has_history(self):
        tenancy = make_tenancy(self.org, tenants=1)
        used = tenancy.members.get().room
        unused = Room.objects.create(property=tenancy.property, name="Spare", sort_order=9)
        self.assertEqual(services.remove_room(used), "archived")
        self.assertEqual(services.remove_room(unused), "deleted")
        used.refresh_from_db()
        self.assertFalse(used.is_active)
        self.assertFalse(Room.objects.filter(pk=unused.pk).exists())

    def test_property_with_tenancies_cannot_be_deleted_or_archived_while_live(self):
        start, end = current_dates()
        tenancy = make_tenancy(self.org, tenants=1, start=start, end=end)
        prop = tenancy.property
        self.assertTrue(services.has_history(prop))
        with self.assertRaises(services.PropertyInUse):
            services.delete_property(prop)
        with self.assertRaises(services.PropertyInUse):
            services.archive_property(prop)
        tenancy.status = Tenancy.Status.ENDED
        tenancy.save()
        services.archive_property(prop)
        prop.refresh_from_db()
        self.assertFalse(prop.is_active)

    def test_unused_property_can_be_deleted(self):
        prop, _ = make_property(self.org, name="Never let", rooms=2)
        self.assertFalse(services.has_history(prop))
        services.delete_property(prop)
        self.assertFalse(Property.objects.filter(pk=prop.pk).exists())

    def test_save_rooms_can_swap_names(self):
        prop, (a, b, _c) = make_property(self.org, rooms=3)
        a.name, b.name = "Room 2", "Room 1"
        services.save_rooms(prop, [b, a], [])
        names = list(prop.rooms.order_by("sort_order").values_list("name", flat=True))
        self.assertEqual(names, ["Room 1", "Room 2", "Room 3"])


class PropertyViewTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.client.force_login(self.user)

    def test_list_shows_occupancy_and_empty_state(self):
        response = self.client.get(reverse("properties:list"))
        self.assertContains(response, "No properties yet")
        start, end = current_dates()
        make_tenancy(self.org, tenants=2, rent=D("1300.00"), start=start, end=end, property_name="4 Lee Road")
        response = self.client.get(reverse("properties:list"))
        self.assertContains(response, "4 Lee Road")
        self.assertContains(response, "2/2")
        self.assertContains(response, "€1,300.00")

    def test_create_property_with_rooms(self):
        page = self.client.get(reverse("properties:create"))
        self.assertContains(page, 'id="rooms-empty"')
        self.assertEqual(page.context["rooms"].total_form_count(), 4)
        data = property_data()
        data.update(
            rooms_formset(
                [
                    {"name": "Room 1", "default_monthly_rent": "650.00", "ORDER": ""},
                    {"name": "Room 2", "is_ensuite": "on", "default_monthly_rent": "700", "ORDER": ""},
                    {"name": "", "ORDER": ""},  # blank extra row is skipped
                ]
            )
        )
        response = self.client.post(reverse("properties:create"), data)
        prop = Property.objects.get(name="9 Mardyke Walk")
        self.assertRedirects(response, reverse("properties:detail", args=[prop.pk]))
        self.assertEqual(prop.organisation, self.org)
        self.assertEqual(prop.eircode, "T12 X7Y9")
        self.assertEqual(prop.ber_number, "100200300")
        rooms = list(prop.rooms.order_by("sort_order"))
        self.assertEqual([r.name for r in rooms], ["Room 1", "Room 2"])
        self.assertTrue(rooms[1].is_ensuite)
        self.assertEqual(rooms[0].default_monthly_rent, D("650.00"))

    def test_create_validates_eircode_and_duplicate_names(self):
        make_property(self.org, name="9 Mardyke Walk")
        data = property_data(eircode="12345")
        data.update(rooms_formset([{"name": "Room 1"}, {"name": "room 1"}]))
        response = self.client.post(reverse("properties:create"), data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "You already have a property with this name.")
        self.assertContains(response, "Enter an Eircode like T12 X7Y9.")
        self.assertContains(response, "Two rooms can")
        self.assertEqual(Property.objects.filter(name="9 Mardyke Walk").count(), 1)

    def test_edit_reorders_renames_and_removes_rooms(self):
        tenancy = make_tenancy(self.org, tenants=1, property_name="2 Bridge St")
        prop = tenancy.property
        let_room = tenancy.members.get().room
        spare = Room.objects.create(property=prop, name="Spare", sort_order=1)
        data = property_data(name="2 Bridge Street")
        data.update(
            rooms_formset(
                [
                    {"id": str(let_room.pk), "name": let_room.name, "ORDER": "2", "DELETE": "on"},
                    {"id": str(spare.pk), "name": "Attic", "ORDER": "1"},
                    {"name": "New room", "default_monthly_rent": "500", "ORDER": ""},
                ],
                initial=2,
            )
        )
        response = self.client.post(reverse("properties:edit", args=[prop.pk]), data, follow=True)
        self.assertContains(response, "archived instead of deleted")
        prop.refresh_from_db()
        self.assertEqual(prop.name, "2 Bridge Street")
        active = list(prop.rooms.filter(is_active=True).order_by("sort_order").values_list("name", flat=True))
        self.assertEqual(active, ["Attic", "New room"])
        let_room.refresh_from_db()
        self.assertFalse(let_room.is_active)  # kept for the tenancy's history
        self.assertEqual(TenancyMember.objects.get().room, let_room)

    def test_detail_shows_rooms_occupants_and_tenancies(self):
        start, end = current_dates()
        tenancy = make_tenancy(self.org, tenants=2, start=start, end=end, property_name="5 Quay St")
        member = tenancy.members.order_by("id").first()
        response = self.client.get(reverse("properties:detail", args=[tenancy.property.pk]))
        self.assertContains(response, member.tenant.full_name)
        self.assertContains(response, reverse("tenancies:detail", args=[tenancy.pk]))
        self.assertContains(response, "New tenancy")
        self.assertNotContains(response, "Delete this property")

    def test_archive_restore_and_delete(self):
        tenancy = make_tenancy(self.org, tenants=1, start=date(2020, 9, 1), end=date(2021, 5, 31))
        prop = tenancy.property
        response = self.client.post(reverse("properties:archive", args=[prop.pk]), follow=True)
        self.assertContains(response, "is archived")
        prop.refresh_from_db()
        self.assertFalse(prop.is_active)
        response = self.client.get(reverse("properties:list"))
        self.assertNotContains(response, prop.name)
        self.assertContains(response, "No active properties")
        self.assertContains(self.client.get(reverse("properties:list") + "?show=archived"), prop.name)
        self.client.post(reverse("properties:restore", args=[prop.pk]))
        prop.refresh_from_db()
        self.assertTrue(prop.is_active)
        # A property with history can't be deleted...
        self.client.post(reverse("properties:delete", args=[prop.pk]))
        self.assertTrue(Property.objects.filter(pk=prop.pk).exists())
        # ...but an unused one can.
        unused, _ = make_property(self.org, name="Unused")
        self.assertContains(self.client.get(reverse("properties:delete", args=[unused.pk])), "Delete property")
        response = self.client.post(reverse("properties:delete", args=[unused.pk]))
        self.assertRedirects(response, reverse("properties:list"))
        self.assertFalse(Property.objects.filter(pk=unused.pk).exists())

    def test_restore_archived_room(self):
        prop, (room, *_rest) = make_property(self.org, rooms=2)
        room.is_active = False
        room.save()
        self.client.post(reverse("properties:room_restore", args=[prop.pk, room.pk]))
        room.refresh_from_db()
        self.assertTrue(room.is_active)


class PropertyAccessTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        _, self.other_org = make_landlord(email="rival@example.com", org_name="Rival Lets")
        self.other_prop, (self.other_room, *_rest) = make_property(self.other_org, name="Rival House")

    def test_other_organisations_properties_are_404(self):
        self.client.force_login(self.user)
        pk = self.other_prop.pk
        for name in ("properties:detail", "properties:edit", "properties:delete"):
            self.assertEqual(self.client.get(reverse(name, args=[pk])).status_code, 404, name)
        for name in ("properties:archive", "properties:restore", "properties:delete"):
            self.assertEqual(self.client.post(reverse(name, args=[pk])).status_code, 404, name)
        url = reverse("properties:room_restore", args=[pk, self.other_room.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertNotContains(self.client.get(reverse("properties:list")), "Rival House")
        self.other_prop.refresh_from_db()
        self.assertTrue(self.other_prop.is_active)

    def test_viewer_can_read_but_not_change(self):
        viewer = User.objects.create_user(email="viewer@example.com", password="test-pass-123")
        Membership.objects.create(organisation=self.org, user=viewer, role=Membership.Role.VIEWER)
        prop, _ = make_property(self.org, name="Viewed House")
        self.client.force_login(viewer)
        response = self.client.get(reverse("properties:detail", args=[prop.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Edit details and rooms")
        data = property_data(name="Sneaky")
        data.update(rooms_formset([]))
        self.assertEqual(self.client.post(reverse("properties:create"), data).status_code, 403)
        self.assertEqual(self.client.post(reverse("properties:archive", args=[prop.pk])).status_code, 403)
        self.assertFalse(Property.objects.filter(name="Sneaky").exists())

    def test_tenants_and_anonymous_users_are_kept_out(self):
        response = self.client.get(reverse("properties:list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])
        tenant_user = User.objects.create_user(email="student@example.com", password="test-pass-123")
        make_tenant(self.org, first="Stu", last="Dent", user=tenant_user)
        self.client.force_login(tenant_user)
        response = self.client.get(reverse("properties:list"))
        self.assertRedirects(response, reverse("portal:home"), fetch_redirect_response=False)
