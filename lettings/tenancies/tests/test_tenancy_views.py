from datetime import date
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from django.urls import NoReverseMatch, reverse

from core.testing import make_landlord, make_property, make_tenancy, make_tenant
from ledger.models import Charge
from tenancies import services
from tenancies.models import Tenancy, TenancyMember, Tenant

from .helpers import current_dates, formset, make_portal_user, make_viewer

D = Decimal
RENT = Charge.Kind.RENT


def create_data(prop, rows, **overrides):
    data = {
        "property": str(prop.pk),
        "kind": "joint",
        "start_date": "2026-09-01",
        "end_date": "2027-05-31",
        "rent_frequency": "monthly",
        "rent_amount": "1950.00",
        "rent_split": "equal",
        "deposit_amount": "1950.00",
        "deposit_split": "equal",
        "notes": "",
    }
    data.update(overrides)
    data.update(formset("members", rows))
    return data


class TenancyCreateViewTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.client.force_login(self.user)
        self.prop, self.rooms = make_property(self.org, name="14 College Road", rooms=3)
        for room, rent in zip(self.rooms, ("600.00", "650.00", "700.00")):
            room.default_monthly_rent = D(rent)
            room.save()
        self.aoife = make_tenant(self.org, first="Aoife", last="Byrne")
        self.url = reverse("tenancies:create")

    def test_form_is_prefilled_for_the_academic_year_and_the_houses_rooms(self):
        response = self.client.get(f"{self.url}?property={self.prop.pk}")
        start, end = services.academic_year_dates()
        form = response.context["form"]
        self.assertEqual((form["start_date"].value(), form["end_date"].value()), (start, end))
        self.assertEqual(form["property"].value(), self.prop.pk)
        members = response.context["members"]
        self.assertEqual(members.total_form_count(), 3)
        self.assertEqual([f["room"].value() for f in members.forms], [r.pk for r in self.rooms])
        self.assertContains(response, f"year={start.year + 1}")
        next_year = self.client.get(f"{self.url}?year={start.year + 1}")
        self.assertEqual(next_year.context["form"]["start_date"].value(), date(start.year + 1, 9, 1))

    def test_joint_tenancy_split_equally_with_existing_and_new_tenants(self):
        rows = [
            {"tenant": str(self.aoife.pk), "room": str(self.rooms[0].pk)},
            {"first_name": "Cian", "last_name": "Walsh", "email": "Cian@Example.com", "phone": "087 765 4321",
             "room": str(self.rooms[1].pk)},
            {"first_name": "Saoirse", "last_name": "Kelly", "room": str(self.rooms[2].pk), "is_lead": "on"},
            {"room": ""},  # blank row is skipped
        ]
        response = self.client.post(self.url, create_data(self.prop, rows))
        tenancy = Tenancy.objects.get()
        self.assertRedirects(response, reverse("tenancies:detail", args=[tenancy.pk]))
        self.assertEqual(tenancy.status, Tenancy.Status.DRAFT)
        self.assertEqual((tenancy.kind, tenancy.academic_year), ("joint", "2026/27"))
        self.assertEqual((tenancy.rent_amount, tenancy.deposit_amount), (D("1950.00"), D("1950.00")))
        members = {m.tenant.first_name: m for m in tenancy.members.select_related("tenant", "room")}
        self.assertEqual(set(members), {"Aoife", "Cian", "Saoirse"})
        self.assertTrue(all(m.rent_share == D("650.00") and m.deposit_share == D("650.00") for m in members.values()))
        self.assertEqual([n for n, m in members.items() if m.is_lead], ["Saoirse"])
        self.assertEqual(members["Cian"].room, self.rooms[1])
        cian = members["Cian"].tenant
        self.assertEqual((cian.organisation, cian.email, cian.phone), (self.org, "cian@example.com", "+353877654321"))
        self.assertEqual(services.compliance_warnings(tenancy), [])

    def test_joint_tenancy_with_custom_shares(self):
        rows = [
            {"tenant": str(self.aoife.pk), "room": str(self.rooms[0].pk), "rent_share": "700", "deposit_share": "700"},
            {"first_name": "Cian", "last_name": "Walsh", "room": str(self.rooms[1].pk), "rent_share": "600",
             "deposit_share": "600"},
        ]
        data = create_data(self.prop, rows, rent_split="custom", deposit_split="custom", rent_amount="", deposit_amount="")
        self.client.post(self.url, data)
        tenancy = Tenancy.objects.get()
        self.assertEqual((tenancy.rent_amount, tenancy.deposit_amount), (D("1300.00"), D("1300.00")))
        self.assertEqual(sorted(m.rent_share for m in tenancy.members.all()), [D("600.00"), D("700.00")])

    def test_custom_shares_must_add_up_to_the_total(self):
        rows = [
            {"tenant": str(self.aoife.pk), "rent_share": "700"},
            {"first_name": "Cian", "last_name": "Walsh", "rent_share": ""},
        ]
        response = self.client.post(self.url, create_data(self.prop, rows, rent_split="custom", rent_amount="1500"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter this tenant&#x27;s share of the rent.")
        rows[1]["rent_share"] = "600"
        response = self.client.post(self.url, create_data(self.prop, rows, rent_split="custom", rent_amount="1500"))
        self.assertContains(response, "add up to €1,300.00, not €1,500.00")
        self.assertFalse(Tenancy.objects.exists())
        self.assertFalse(Tenant.objects.filter(first_name="Cian").exists())

    def test_room_leases_create_one_tenancy_per_room_using_room_rent(self):
        rows = [
            {"tenant": str(self.aoife.pk), "room": str(self.rooms[0].pk)},
            {"first_name": "Cian", "last_name": "Walsh", "room": str(self.rooms[1].pk), "rent_share": "640"},
        ]
        data = create_data(self.prop, rows, kind="individual", rent_amount="", deposit_amount="500")
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 302)
        tenancies = list(Tenancy.objects.order_by("rent_amount"))
        self.assertEqual([t.kind for t in tenancies], ["individual", "individual"])
        self.assertEqual([t.rent_amount for t in tenancies], [D("600.00"), D("640.00")])  # room default / typed
        self.assertEqual([t.deposit_amount for t in tenancies], [D("500.00"), D("500.00")])
        self.assertEqual([t.members.get().room for t in tenancies], self.rooms[:2])

    def test_room_lease_needs_a_room_and_a_rent(self):
        bare_room = self.rooms[2]
        bare_room.default_monthly_rent = None
        bare_room.save()
        rows = [{"tenant": str(self.aoife.pk)}, {"first_name": "Cian", "last_name": "Walsh", "room": str(bare_room.pk)}]
        response = self.client.post(self.url, create_data(self.prop, rows, kind="individual", rent_amount=""))
        self.assertContains(response, "Choose the room this lease is for.")
        self.assertContains(response, "Enter the rent for this room")
        self.assertFalse(Tenancy.objects.exists())

    def test_rooms_and_tenants_must_belong_to_the_landlord(self):
        other_prop, other_rooms = make_property(self.org, name="Other House", rooms=1)
        response = self.client.post(
            self.url, create_data(self.prop, [{"tenant": str(self.aoife.pk), "room": str(other_rooms[0].pk)}])
        )
        self.assertContains(response, "is in Other House, not 14 College Road")
        _, rival = make_landlord(email="rival@example.com", org_name="Rival Lets")
        stranger = make_tenant(rival, first="Rival", last="Tenant")
        response = self.client.post(self.url, create_data(self.prop, [{"tenant": str(stranger.pk)}]))
        self.assertContains(response, "Select a valid choice")
        rival_prop, _ = make_property(rival, name="Rival House")
        response = self.client.post(self.url, create_data(rival_prop, [{"tenant": str(self.aoife.pk)}]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Tenancy.objects.exists())

    def test_needs_at_least_one_tenant_and_no_duplicate_email(self):
        response = self.client.post(self.url, create_data(self.prop, [{"room": ""}]))
        self.assertContains(response, "Add at least one tenant.")
        response = self.client.post(
            self.url, create_data(self.prop, [{"first_name": "Copy", "last_name": "Cat", "email": self.aoife.email}])
        )
        self.assertContains(response, "Aoife Byrne already has this email")
        self.assertFalse(Tenancy.objects.exists())


class TenancyDetailAndActionTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.client.force_login(self.user)

    def test_detail_shows_members_references_and_warnings(self):
        tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), deposit=D("1400.00"))
        member = tenancy.members.first()
        response = self.client.get(reverse("tenancies:detail", args=[tenancy.pk]))
        self.assertContains(response, member.tenant.full_name)
        self.assertContains(response, f'data-copy="{member.payment_reference}"')
        self.assertContains(response, "more than one month")
        self.assertContains(response, "No RTB registration number")
        self.assertContains(response, "Owed now")

    def test_statement_link_appears_once_the_ledger_page_exists(self):
        tenancy = make_tenancy(self.org, tenants=1)
        member = tenancy.members.get()
        real_reverse = reverse

        def fake_reverse(name, *args, **kwargs):
            if name == "ledger:member_statement":
                return f"/rent/members/{kwargs['args'][0]}/statement/"
            return real_reverse(name, *args, **kwargs)

        with mock.patch("tenancies.views.reverse", side_effect=fake_reverse):
            response = self.client.get(reverse("tenancies:detail", args=[tenancy.pk]))
        self.assertContains(response, f'href="/rent/members/{member.pk}/statement/"')
        with mock.patch("tenancies.views.reverse", side_effect=NoReverseMatch):
            self.assertNotContains(self.client.get(reverse("tenancies:detail", args=[tenancy.pk])), "/statement/")

    def test_activation_is_confirmed_then_creates_charges(self):
        tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), deposit=D("1000.00"), activate=False)
        url = reverse("tenancies:activate", args=[tenancy.pk])
        response = self.client.get(url)
        self.assertContains(response, "Activate and create charges")
        self.assertFalse(Charge.objects.exists())  # the confirmation page changes nothing
        response = self.client.post(url)
        self.assertRedirects(response, reverse("tenancies:detail", args=[tenancy.pk]))
        tenancy.refresh_from_db()
        self.assertEqual(tenancy.status, Tenancy.Status.ACTIVE)
        self.assertEqual(Charge.objects.filter(tenancy=tenancy, kind=RENT).count(), 18)
        self.assertEqual(Charge.objects.filter(tenancy=tenancy, kind=Charge.Kind.DEPOSIT).count(), 2)
        self.client.post(url)  # a second click changes nothing
        self.assertEqual(Charge.objects.filter(tenancy=tenancy).count(), 20)

    def test_awaiting_signature_then_cancel(self):
        tenancy = make_tenancy(self.org, activate=False)
        self.client.post(reverse("tenancies:mark_awaiting", args=[tenancy.pk]))
        tenancy.refresh_from_db()
        self.assertEqual(tenancy.status, Tenancy.Status.AWAITING_SIGNATURE)
        self.client.post(reverse("tenancies:cancel", args=[tenancy.pk]))
        tenancy.refresh_from_db()
        self.assertEqual(tenancy.status, Tenancy.Status.CANCELLED)

    def test_active_tenancy_cannot_be_cancelled(self):
        tenancy = make_tenancy(self.org)
        response = self.client.post(reverse("tenancies:cancel", args=[tenancy.pk]), follow=True)
        self.assertContains(response, "End it instead")
        tenancy.refresh_from_db()
        self.assertEqual(tenancy.status, Tenancy.Status.ACTIVE)

    def test_end_tenancy_early(self):
        tenancy = make_tenancy(self.org, tenants=1, rent=D("620.00"))
        url = reverse("tenancies:end", args=[tenancy.pk])
        self.assertContains(self.client.get(url), "Last day of the tenancy")
        response = self.client.post(url, {"last_day": "2027-06-30"})
        self.assertContains(response, "after the tenancy")
        with mock.patch("tenancies.services.today", return_value=date(2027, 3, 1)):
            self.client.post(url, {"last_day": "2027-02-14"})
        tenancy.refresh_from_db()
        self.assertEqual((tenancy.status, tenancy.end_date), (Tenancy.Status.ENDED, date(2027, 2, 14)))
        last = Charge.objects.filter(tenancy=tenancy, kind=RENT).order_by("period_start").last()
        self.assertEqual((last.period_start, last.amount), (date(2027, 2, 1), D("310.00")))  # 14 of 28 days

    def test_rtb_details_are_saved(self):
        tenancy = make_tenancy(self.org)
        response = self.client.post(
            reverse("tenancies:rtb", args=[tenancy.pk]),
            {"rtb_registration_number": " rt123456 ", "rtb_registered_on": "2026-09-20"},
        )
        self.assertRedirects(response, reverse("tenancies:detail", args=[tenancy.pk]))
        tenancy.refresh_from_db()
        self.assertEqual((tenancy.rtb_registration_number, tenancy.rtb_registered_on), ("RT123456", date(2026, 9, 20)))
        self.assertFalse(any("RTB" in w for w in services.compliance_warnings(tenancy)))

    def edit_data(self, tenancy, member_rows, **overrides):
        data = {
            "kind": tenancy.kind,
            "start_date": tenancy.start_date.isoformat(),
            "end_date": tenancy.end_date.isoformat(),
            "rent_frequency": tenancy.rent_frequency,
            "rent_amount": str(tenancy.rent_amount),
            "deposit_amount": str(tenancy.deposit_amount),
            "prorate_final_period": "on",
            "signed_on": "",
            "notes": "",
        }
        data.update(overrides)
        data.update(formset("members", member_rows, initial=len(member_rows)))
        return data

    def member_rows(self, tenancy, **overrides):
        rows = []
        for m in tenancy.members.order_by("room__sort_order", "id"):
            row = {
                "id": str(m.pk),
                "room": str(m.room_id or ""),
                "rent_share": str(m.rent_share),
                "deposit_share": str(m.deposit_share),
                "is_lead": "on" if m.is_lead else None,
                "move_in_date": "",
                "move_out_date": "",
            }
            row.update(overrides)
            rows.append(row)
        return rows

    def test_edit_a_draft_changes_money_and_can_split_equally(self):
        tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), activate=False)
        url = reverse("tenancies:edit", args=[tenancy.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        data = self.edit_data(tenancy, self.member_rows(tenancy), rent_amount="1300.00")
        response = self.client.post(url, data)
        self.assertContains(response, "add up to €1,000.00")
        data["split_rent_equally"] = "on"
        data["start_date"] = "2027-09-01"
        data["end_date"] = "2028-05-31"
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse("tenancies:detail", args=[tenancy.pk]))
        tenancy.refresh_from_db()
        self.assertEqual((tenancy.rent_amount, tenancy.academic_year), (D("1300.00"), "2027/28"))
        self.assertEqual([m.rent_share for m in tenancy.members.all()], [D("650.00"), D("650.00")])

    def test_edit_an_active_tenancy_keeps_money_and_dates_locked(self):
        tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"))
        url = reverse("tenancies:edit", args=[tenancy.pk])
        data = self.edit_data(
            tenancy, self.member_rows(tenancy, rent_share="1.00"), rent_amount="1.00", end_date="2030-01-01",
            notes="Keys returned",
        )
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse("tenancies:detail", args=[tenancy.pk]))
        tenancy.refresh_from_db()
        self.assertEqual((tenancy.rent_amount, tenancy.end_date, tenancy.notes), (D("1000.00"), date(2027, 5, 31), "Keys returned"))
        self.assertTrue(all(m.rent_share == D("500.00") for m in tenancy.members.all()))

    def test_add_a_tenant_to_an_active_tenancy(self):
        tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"))
        url = reverse("tenancies:member_add", args=[tenancy.pk])
        self.assertContains(self.client.get(url), "Moving in on")
        response = self.client.post(
            url,
            {"first_name": "Niamh", "last_name": "Doyle", "email": "niamh@example.com", "rent_share": "600",
             "deposit_share": "0", "move_in_date": "2026-11-16"},
        )
        self.assertRedirects(response, reverse("tenancies:detail", args=[tenancy.pk]))
        member = TenancyMember.objects.get(tenant__first_name="Niamh")
        first = Charge.objects.filter(member=member, kind=RENT).order_by("period_start").first()
        self.assertEqual((first.due_date, first.amount), (date(2026, 11, 16), D("300.00")))

    def test_remove_a_tenant_from_a_draft_only(self):
        draft = make_tenancy(self.org, tenants=2, rent=D("1000.00"), activate=False)
        member = draft.members.first()
        self.client.post(reverse("tenancies:member_remove", args=[draft.pk, member.pk]))
        draft.refresh_from_db()
        self.assertEqual((draft.members.count(), draft.rent_amount), (1, D("500.00")))
        active = make_tenancy(self.org, tenants=2, property_name="Active House")
        member = active.members.first()
        response = self.client.post(reverse("tenancies:member_remove", args=[active.pk, member.pk]), follow=True)
        self.assertContains(response, "only be removed before the tenancy is activated")
        self.assertEqual(active.members.count(), 2)

    def test_replace_a_housemate_prorates_the_rent(self):
        tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), deposit=D("1000.00"))
        leaver = tenancy.members.order_by("id").first()
        url = reverse("tenancies:member_replace", args=[tenancy.pk, leaver.pk])
        response = self.client.get(url)
        self.assertContains(response, "Who")
        self.assertEqual(response.context["form"]["rent_share"].value(), D("500.00"))
        response = self.client.post(
            url,
            {"move_out_date": "2027-01-15", "first_name": "Róisín", "last_name": "Kennedy", "email": "roisin@example.com",
             "room": str(leaver.room_id), "rent_share": "500.00", "deposit_share": "500.00", "move_in_date": ""},
        )
        self.assertRedirects(response, reverse("tenancies:detail", args=[tenancy.pk]))
        leaver.refresh_from_db()
        self.assertEqual(leaver.move_out_date, date(2027, 1, 15))
        new = TenancyMember.objects.get(tenant__first_name="Róisín")
        self.assertEqual((new.move_in_date, new.room_id), (date(2027, 1, 16), leaver.room_id))
        leaver_jan = Charge.objects.get(member=leaver, kind=RENT, period_start=date(2027, 1, 1))
        new_jan = Charge.objects.get(member=new, kind=RENT, period_start=date(2027, 1, 16))
        self.assertEqual((leaver_jan.amount, new_jan.amount), (D("241.94"), D("258.06")))
        self.assertFalse(Charge.objects.filter(member=leaver, kind=RENT, period_start__gte=date(2027, 2, 1)).exists())
        detail = self.client.get(reverse("tenancies:detail", args=[tenancy.pk]))
        self.assertContains(detail, "Moved out after")

    def test_list_filters_by_status_year_and_property(self):
        make_tenancy(self.org, property_name="Active House")
        draft = make_tenancy(
            self.org, activate=False, property_name="Draft House", start=date(2027, 9, 1), end=date(2028, 5, 31)
        )
        cancelled = make_tenancy(self.org, activate=False, property_name="Gone House")
        services.cancel_tenancy(cancelled)
        url = reverse("tenancies:list")

        def shown(**params):
            response = self.client.get(url, params)
            return sorted(t.property.name for t in response.context["page"])

        self.assertEqual(shown(), ["Active House", "Draft House"])  # cancelled hidden by default
        self.assertEqual(shown(status="draft"), ["Draft House"])
        self.assertEqual(shown(year="2026/27"), ["Active House"])
        self.assertEqual(shown(property=str(draft.property_id)), ["Draft House"])
        self.assertEqual(shown(status="cancelled"), ["Gone House"])
        response = self.client.get(url, {"status": "ended"})
        self.assertContains(response, "No tenancies match")


class TenancyAccessTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        _, self.rival = make_landlord(email="rival@example.com", org_name="Rival Lets")
        self.theirs = make_tenancy(self.rival, tenants=2, activate=False, property_name="Rival House")
        self.their_member = self.theirs.members.first()

    def test_another_organisations_tenancy_is_404(self):
        self.client.force_login(self.user)
        pk, mpk = self.theirs.pk, self.their_member.pk
        for name in ("tenancies:detail", "tenancies:edit", "tenancies:activate", "tenancies:end", "tenancies:member_add"):
            self.assertEqual(self.client.get(reverse(name, args=[pk])).status_code, 404, name)
        for name in ("tenancies:activate", "tenancies:mark_awaiting", "tenancies:cancel", "tenancies:rtb", "tenancies:end"):
            self.assertEqual(self.client.post(reverse(name, args=[pk])).status_code, 404, name)
        for name in ("tenancies:member_remove", "tenancies:member_replace"):
            self.assertEqual(self.client.post(reverse(name, args=[pk, mpk])).status_code, 404, name)
        self.assertNotContains(self.client.get(reverse("tenancies:list")), "Rival House")
        self.theirs.refresh_from_db()
        self.assertEqual(self.theirs.status, Tenancy.Status.DRAFT)
        self.assertEqual(self.theirs.members.count(), 2)

    def test_member_of_another_tenancy_is_404(self):
        mine = make_tenancy(self.org, tenants=2, activate=False)
        self.client.force_login(self.user)
        url = reverse("tenancies:member_remove", args=[mine.pk, self.their_member.pk])
        self.assertEqual(self.client.post(url).status_code, 404)

    def test_viewer_can_look_but_not_change(self):
        mine = make_tenancy(self.org, tenants=1, activate=False)
        self.client.force_login(make_viewer(self.org))
        response = self.client.get(reverse("tenancies:detail", args=[mine.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Activate tenancy")
        for name in ("tenancies:activate", "tenancies:cancel", "tenancies:mark_awaiting"):
            self.assertEqual(self.client.post(reverse(name, args=[mine.pk])).status_code, 403, name)
        prop, _ = make_property(self.org, name="Viewer House")
        data = create_data(prop, [{"first_name": "No", "last_name": "Way"}])
        self.assertEqual(self.client.post(reverse("tenancies:create"), data).status_code, 403)
        mine.refresh_from_db()
        self.assertEqual(mine.status, Tenancy.Status.DRAFT)
        self.assertFalse(Charge.objects.exists())

    def test_tenant_users_cannot_open_landlord_pages(self):
        start, end = current_dates()
        mine = make_tenancy(self.org, tenants=1, start=start, end=end)
        tenant = mine.members.get().tenant
        self.client.force_login(make_portal_user(tenant))
        for url in (reverse("tenancies:list"), reverse("tenancies:detail", args=[mine.pk]), reverse("tenancies:tenant_list")):
            response = self.client.get(url)
            self.assertRedirects(response, reverse("portal:home"), fetch_redirect_response=False)


class PageSmokeTests(TestCase):
    """Every landlord page renders for each kind of tenancy (catches template mistakes)."""

    def test_every_page_renders(self):
        user, org = make_landlord()
        self.client.force_login(user)
        start, end = current_dates()
        active = make_tenancy(org, tenants=2, start=start, end=end, deposit=D("1000.00"), property_name="Live House")
        draft = make_tenancy(org, tenants=2, activate=False, property_name="Draft House")
        rooms = make_tenancy(org, tenants=1, kind=Tenancy.Kind.INDIVIDUAL, property_name="Room House")
        finished = make_tenancy(org, tenants=1, start=date(2024, 9, 1), end=date(2025, 5, 31), property_name="Old House")
        services.invite_tenant(active.members.first().tenant)
        urls = [
            reverse("tenancies:list"),
            reverse("tenancies:create"),
            reverse("tenancies:create") + f"?property={active.property_id}&year=2030",
            reverse("tenancies:tenant_list"),
            reverse("tenancies:tenant_list") + "?q=t1",
            reverse("tenancies:tenant_create"),
        ]
        for tenancy in (active, draft, rooms, finished):
            member = tenancy.members.first()
            urls += [
                reverse("tenancies:detail", args=[tenancy.pk]),
                reverse("tenancies:edit", args=[tenancy.pk]),
                reverse("tenancies:tenant_detail", args=[member.tenant_id]),
                reverse("tenancies:tenant_edit", args=[member.tenant_id]),
            ]
        urls += [
            reverse("tenancies:activate", args=[draft.pk]),
            reverse("tenancies:end", args=[active.pk]),
            reverse("tenancies:member_add", args=[active.pk]),
            reverse("tenancies:member_add", args=[draft.pk]),
            reverse("tenancies:member_replace", args=[active.pk, active.members.first().pk]),
            reverse("properties:detail", args=[active.property_id]),
            reverse("properties:edit", args=[active.property_id]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        detail = self.client.get(reverse("tenancies:detail", args=[finished.pk]))
        self.assertContains(detail, "Mark as ended")
        self.client.post(reverse("tenancies:end", args=[finished.pk]), {"last_day": "2025-05-31"})
        finished.refresh_from_db()
        self.assertEqual(finished.status, Tenancy.Status.ENDED)
        # A full room lease can't take another tenant.
        response = self.client.get(reverse("tenancies:member_add", args=[rooms.pk]))
        self.assertRedirects(response, reverse("tenancies:detail", args=[rooms.pk]))
