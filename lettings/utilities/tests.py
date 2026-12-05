import io
import logging
import random
import shutil
import tempfile
from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import Membership, User
from core.testing import make_landlord, make_tenancy, make_tenant
from ledger.models import Charge
from ledger.services import allocate_payment, record_payment
from tenancies.models import Tenancy
from tenancies.services import active_members, create_tenancy

from . import services
from .models import MeterReading, UtilityBill, UtilityShare

D = Decimal
MEDIA = tempfile.mkdtemp(prefix="utilities-tests-")


class QuietRequestLogs:
    """Expected 400/403/404 responses are part of these tests: keep Django's request warnings quiet."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._request_logger = logging.getLogger("django.request")
        cls._request_level = cls._request_logger.level
        cls._request_logger.setLevel(logging.ERROR)

    @classmethod
    def tearDownClass(cls):
        cls._request_logger.setLevel(cls._request_level)
        super().tearDownClass()


def tearDownModule():
    shutil.rmtree(MEDIA, ignore_errors=True)


def pdf_upload(name="bill.pdf"):
    return SimpleUploadedFile(name, b"%PDF-1.4\n% test bill\n", content_type="application/pdf")


def png_upload(name="meter.png"):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), "white").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


def make_bill(org, prop, **extra):
    fields = {
        "kind": UtilityBill.Kind.ELECTRICITY,
        "supplier": "Electric Ireland",
        "period_start": date(2026, 10, 1),
        "period_end": date(2026, 11, 30),
        "amount": D("150.00"),
        "issued_on": date(2026, 12, 2),
        "due_date": date(2026, 12, 16),
        "split_method": UtilityBill.SplitMethod.EQUAL,
    }
    fields.update(extra)
    return UtilityBill.objects.create(organisation=org, property=prop, **fields)


class SplitTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=3, rent=D("1500.00"), property_name="5 Split Street")
        self.prop = self.tenancy.property
        self.a, self.b, self.c = list(self.tenancy.members.order_by("id"))

    def test_equal_split_sums_exactly(self):
        bill = make_bill(self.org, self.prop, amount=D("100.00"))
        split = services.compute_split(bill)
        self.assertEqual([m for m, _ in split], [self.a, self.b, self.c])
        self.assertEqual([a for _, a in split], [D("33.34"), D("33.33"), D("33.33")])

    def test_by_days_split_is_proportional_and_exact(self):
        self.b.move_in_date = date(2026, 10, 11)  # 21 of October's 31 days
        self.b.save()
        self.c.move_out_date = date(2026, 10, 20)  # 20 days
        self.c.save()
        bill = make_bill(
            self.org,
            self.prop,
            amount=D("100.00"),
            period_start=date(2026, 10, 1),
            period_end=date(2026, 10, 31),
            split_method=UtilityBill.SplitMethod.BY_DAYS,
        )
        lines = services.split_lines(bill)
        self.assertEqual([line.days for line in lines], [31, 21, 20])
        # Exact shares 43.055.., 29.166.., 27.777..: floors leave 2 cents for the largest remainders.
        self.assertEqual([line.amount for line in lines], [D("43.05"), D("29.17"), D("27.78")])
        self.assertEqual(sum(line.amount for line in lines), D("100.00"))

    def test_by_days_cents_always_add_up(self):
        rng = random.Random(2026)
        for _ in range(500):
            total = D(rng.randint(1, 500_000)) / 100
            weights = [rng.randint(0, 120) for _ in range(rng.randint(1, 8))]
            if not any(weights):
                weights[0] = 1
            parts = services.split_by_weights(total, weights)
            self.assertEqual(sum(parts), total)
            weight_sum = sum(weights)
            for part, weight in zip(parts, weights, strict=True):
                exact = total * weight / weight_sum
                self.assertLess(abs(part - exact), D("0.01"))
                if weight == 0:
                    self.assertEqual(part, D("0.00"))

    def test_occupants_match_active_members_day_by_day(self):
        self.b.move_in_date = date(2026, 10, 11)
        self.b.save()
        self.c.move_out_date = date(2026, 10, 20)
        self.c.save()
        start, end = date(2026, 9, 25), date(2026, 11, 5)
        people = services.occupants(self.prop, start, end)
        day = start
        while day <= end:
            expected = set(active_members(property=self.prop, on=day))
            living = {o.member for o in people if o.start <= day <= o.end}
            self.assertEqual(living, expected, day)
            day += timedelta(days=1)

    def test_ended_tenancy_still_shares_its_final_bill(self):
        self.tenancy.status = Tenancy.Status.ENDED
        self.tenancy.save()
        bill = make_bill(self.org, self.prop, period_start=date(2027, 5, 1), period_end=date(2027, 6, 30))
        lines = services.split_lines(bill)
        self.assertEqual(len(lines), 3)
        self.assertTrue(all(line.days == 31 for line in lines))  # 1-31 May only

    def test_other_houses_and_cancelled_tenancies_are_excluded(self):
        make_tenancy(self.org, tenants=2, property_name="9 Other Road")
        cancelled = create_tenancy(
            property=self.prop,
            kind=Tenancy.Kind.INDIVIDUAL,
            start_date=date(2026, 9, 1),
            end_date=date(2027, 5, 31),
            rent_amount=D("500"),
            status=Tenancy.Status.CANCELLED,
            members=[{"tenant": make_tenant(self.org, first="Gone", last="Away")}],
        )
        bill = make_bill(self.org, self.prop)
        members = [m for m, _ in services.compute_split(bill)]
        self.assertEqual(members, [self.a, self.b, self.c])
        self.assertNotIn(cancelled.members.get(), members)

    def test_landlord_pays_has_no_split(self):
        bill = make_bill(self.org, self.prop, split_method=UtilityBill.SplitMethod.LANDLORD_PAYS, due_date=None)
        self.assertEqual(services.compute_split(bill), [])

    def test_custom_split_uses_saved_amounts(self):
        bill = make_bill(self.org, self.prop, split_method=UtilityBill.SplitMethod.CUSTOM)
        self.assertEqual([a for _, a in services.compute_split(bill)], [D("50.00")] * 3)  # equal until saved
        services.save_custom_split(bill, [(self.a, D("10")), (self.b, D("20.50")), (self.c, D("0"))])
        self.assertEqual([a for _, a in services.compute_split(bill)], [D("10.00"), D("20.50"), D("0.00")])

    def test_custom_split_cannot_exceed_the_bill(self):
        bill = make_bill(self.org, self.prop, split_method=UtilityBill.SplitMethod.CUSTOM)
        with self.assertRaises(ValidationError):
            services.save_custom_split(bill, [(self.a, D("100")), (self.b, D("50.01"))])
        self.assertFalse(bill.shares.exists())

    def test_charge_description(self):
        bill = make_bill(self.org, self.prop)
        self.assertEqual(services.charge_description(bill), "Electricity 1 Oct–30 Nov (Electric Ireland)")
        bill.period_end = date(2027, 1, 31)
        bill.supplier = ""
        self.assertEqual(services.charge_description(bill), "Electricity 1 Oct 2026–31 Jan 2027")


class RechargeTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=3, rent=D("1500.00"))
        self.prop = self.tenancy.property
        self.a, self.b, self.c = list(self.tenancy.members.order_by("id"))
        self.bill = make_bill(self.org, self.prop)

    def utility_charges(self):
        return Charge.objects.filter(kind=Charge.Kind.UTILITY).order_by("member_id")

    def test_recharge_creates_one_utility_charge_per_tenant(self):
        shares = services.recharge(self.bill, user=self.user)
        self.bill.refresh_from_db()
        self.assertEqual(self.bill.status, UtilityBill.Status.RECHARGED)
        self.assertIsNotNone(self.bill.recharged_at)
        charges = list(self.utility_charges())
        self.assertEqual([c.member for c in charges], [self.a, self.b, self.c])
        for charge in charges:
            self.assertEqual(charge.amount, D("50.00"))
            self.assertEqual(charge.description, "Electricity 1 Oct–30 Nov (Electric Ireland)")
            self.assertEqual(charge.due_date, date(2026, 12, 16))
            self.assertEqual((charge.source_type, charge.source_id), ("utilities.utilitybill", str(self.bill.pk)))
            self.assertEqual((charge.period_start, charge.period_end), (date(2026, 10, 1), date(2026, 11, 30)))
        self.assertEqual({s.charge for s in shares}, set(charges))

    def test_recharge_is_idempotent(self):
        first = services.recharge(self.bill)
        second = services.recharge(self.bill)
        third = services.recharge(self.bill, [(self.a, D("150.00"))])  # ignored: already recharged
        self.assertEqual(self.utility_charges().count(), 3)
        self.assertEqual(UtilityShare.objects.count(), 3)
        self.assertEqual({s.pk for s in first}, {s.pk for s in second} | {s.pk for s in third})

    def test_recharge_never_charges_more_than_the_bill(self):
        self.bill.split_method = UtilityBill.SplitMethod.CUSTOM
        self.bill.save()
        with self.assertRaisesMessage(ValidationError, "CRU rules"):
            services.recharge(self.bill, [(self.a, D("100.00")), (self.b, D("50.01"))])
        self.bill.refresh_from_db()
        self.assertEqual(self.bill.status, UtilityBill.Status.DRAFT)
        self.assertFalse(self.utility_charges().exists())

    def test_equal_split_must_cover_the_whole_bill(self):
        with self.assertRaises(ValidationError):
            services.recharge(self.bill, [(self.a, D("50.00")), (self.b, D("50.00"))])

    def test_custom_split_can_leave_part_to_the_landlord_and_skips_zero_shares(self):
        self.bill.split_method = UtilityBill.SplitMethod.CUSTOM
        self.bill.save()
        services.recharge(self.bill, [(self.a, D("60")), (self.b, D("40")), (self.c, D("0"))])
        self.assertEqual([c.amount for c in self.utility_charges()], [D("60.00"), D("40.00")])
        self.assertEqual(self.bill.shares.count(), 3)
        self.assertIsNone(self.bill.shares.get(member=self.c).charge)

    def test_cannot_charge_someone_who_did_not_live_there(self):
        _, other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        stranger = make_tenancy(other_org, tenants=1, property_name="2 Far Away").members.get()
        self.bill.split_method = UtilityBill.SplitMethod.CUSTOM
        self.bill.save()
        with self.assertRaisesMessage(ValidationError, "didn't live in"):
            services.recharge(self.bill, [(self.a, D("10")), (stranger, D("10"))])
        self.assertFalse(Charge.objects.filter(member=stranger, kind=Charge.Kind.UTILITY).exists())

    def test_recharge_refused_for_landlord_pays_cancelled_or_without_due_date(self):
        self.bill.due_date = None
        self.bill.save()
        with self.assertRaisesMessage(ValidationError, "due date"):
            services.recharge(self.bill)
        self.bill.split_method = UtilityBill.SplitMethod.LANDLORD_PAYS
        self.bill.save()
        with self.assertRaisesMessage(ValidationError, "paying this bill yourself"):
            services.recharge(self.bill)
        services.cancel_bill(self.bill)
        with self.assertRaisesMessage(ValidationError, "cancelled"):
            services.recharge(self.bill)
        self.assertFalse(self.utility_charges().exists())

    def test_undo_removes_the_charges_while_nothing_is_paid(self):
        services.recharge(self.bill)
        services.undo_recharge(self.bill)
        self.bill.refresh_from_db()
        self.assertEqual(self.bill.status, UtilityBill.Status.DRAFT)
        self.assertFalse(self.utility_charges().exists())
        self.assertFalse(self.bill.shares.filter(charge__isnull=False).exists())
        services.recharge(self.bill)  # and it can be recharged again
        self.assertEqual(self.utility_charges().count(), 3)

    def test_undo_blocked_once_a_share_is_part_paid(self):
        services.recharge(self.bill)
        charge = self.bill.shares.get(member=self.b).charge
        payment = record_payment(
            self.org, amount=D("10.00"), received_on=date(2026, 12, 5), member=self.b, allocate=False
        )
        allocate_payment(payment, plan=[(charge, D("10.00"))])
        with self.assertRaisesMessage(ValidationError, "already paid"):
            services.undo_recharge(self.bill)
        self.bill.refresh_from_db()
        self.assertEqual(self.bill.status, UtilityBill.Status.RECHARGED)
        self.assertEqual(self.utility_charges().count(), 3)

    def test_cancel_needs_undo_first_and_restore(self):
        services.recharge(self.bill)
        with self.assertRaises(ValidationError):
            services.cancel_bill(self.bill)
        services.undo_recharge(self.bill)
        services.cancel_bill(self.bill)
        services.restore_bill(self.bill)
        self.bill.refresh_from_db()
        self.assertEqual(self.bill.status, UtilityBill.Status.DRAFT)


class OverviewTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"))
        self.prop = self.tenancy.property

    def test_bill_rows_and_totals_by_kind(self):
        recharged = make_bill(self.org, self.prop, amount=D("100.00"), split_method=UtilityBill.SplitMethod.CUSTOM)
        a, b = list(self.tenancy.members.order_by("id"))
        services.recharge(recharged, [(a, D("40")), (b, D("40"))])
        make_bill(
            self.org,
            self.prop,
            kind=UtilityBill.Kind.BROADBAND,
            amount=D("55.00"),
            split_method=UtilityBill.SplitMethod.LANDLORD_PAYS,
            due_date=None,
        )
        make_bill(self.org, self.prop, amount=D("70.00"), period_start=date(2026, 12, 1), period_end=date(2026, 12, 31))
        rows = services.bill_rows(self.org)
        totals = {t.kind: t for t in services.totals_by_kind(rows)}
        electricity = totals["electricity"]
        self.assertEqual((electricity.bills, electricity.billed), (2, D("170.00")))
        self.assertEqual(electricity.recharged, D("80.00"))
        self.assertEqual(electricity.landlord, D("20.00"))  # the part of the custom bill not recharged
        self.assertEqual(electricity.to_recharge, D("70.00"))
        self.assertEqual(totals["broadband"].landlord, D("55.00"))

    def test_latest_readings_with_usage(self):
        for day, value in [(1, "100"), (11, "150"), (21, "175")]:
            MeterReading.objects.create(
                property=self.prop, kind="electricity", reading=D(value), read_on=date(2026, 11, day)
            )
        MeterReading.objects.create(property=self.prop, kind="gas", reading=D("10"), read_on=date(2026, 11, 2))
        rows = services.latest_readings(self.org)
        self.assertEqual([r.reading.kind for r in rows], ["electricity", "gas"])
        self.assertEqual(rows[0].usage, D("25"))
        self.assertEqual(rows[0].days, 10)
        self.assertEqual(rows[0].per_day, D("2.5"))
        self.assertIsNone(rows[1].usage)
        _, other_org = make_landlord(email="b@example.com", org_name="B")
        self.assertEqual(services.latest_readings(other_org), [])


class PortalHelperTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"))
        self.a, self.b = list(self.tenancy.members.order_by("id"))
        self.recharged = make_bill(self.org, self.tenancy.property, account_number="SECRET-123", notes="Private")
        services.recharge(self.recharged)
        self.draft = make_bill(
            self.org, self.tenancy.property, period_start=date(2026, 12, 1), period_end=date(2026, 12, 31)
        )

    def test_shares_for_member_lists_only_their_recharged_shares(self):
        charge = self.recharged.shares.get(member=self.a).charge
        payment = record_payment(
            self.org, amount=D("20.00"), received_on=date(2026, 12, 5), member=self.a, allocate=False
        )
        allocate_payment(payment, plan=[(charge, D("20.00"))])
        shares = services.shares_for_member(self.a)
        self.assertEqual(len(shares), 1)
        share = shares[0]
        self.assertEqual(
            (share.bill_id, share.amount, share.paid, share.outstanding),
            (self.recharged.pk, D("75.00"), D("20.00"), D("55.00")),
        )
        self.assertEqual(share.sharers, 2)
        self.assertEqual(share.document_url, "")
        self.assertNotIn("SECRET-123", repr(share))
        self.assertNotIn("Private", repr(share))
        self.assertEqual(services.shares_for_member(self.b)[0].paid, D("0.00"))

    def test_bills_for_member(self):
        self.recharged.document = pdf_upload()
        with override_settings(MEDIA_ROOT=MEDIA):
            self.recharged.save()
        bills = services.bills_for_member(self.b)
        self.assertEqual([b.bill_id for b in bills], [self.recharged.pk])
        self.assertEqual((bills[0].total, bills[0].your_share, bills[0].sharers), (D("150.00"), D("75.00"), 2))
        self.assertEqual(bills[0].document_url, reverse("utilities:tenant_bill_document", args=[self.recharged.pk]))

    def test_other_organisations_tenants_see_nothing(self):
        _, other_org = make_landlord(email="b@example.com", org_name="B")
        stranger = make_tenancy(other_org, tenants=1, property_name="3 Elsewhere").members.get()
        self.assertEqual(services.shares_for_member(stranger), [])
        self.assertEqual(services.bills_for_member(stranger), [])

    def test_share_message(self):
        share = self.recharged.shares.get(member=self.a)
        text = services.share_message(share)
        self.assertIn("€75.00", text)
        self.assertIn("€150.00", text)
        self.assertIn("due 16 Dec", text)


@override_settings(MEDIA_ROOT=MEDIA)
class ViewTests(QuietRequestLogs, TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"))
        self.prop = self.tenancy.property
        self.a, self.b = list(self.tenancy.members.order_by("id"))
        self.bill = make_bill(self.org, self.prop)
        self.other_user, self.other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        self.other_tenancy = make_tenancy(self.other_org, tenants=1, property_name="8 Other Street")
        self.other_bill = make_bill(self.other_org, self.other_tenancy.property)
        self.client.force_login(self.user)

    def url(self, name, *args):
        return reverse(f"utilities:{name}", args=args)

    def tenant_login(self, member, email="tenant@example.com"):
        user = User.objects.create_user(email=email, password="test-pass-123")
        member.tenant.user = user
        member.tenant.save()
        self.client.force_login(user)
        return user

    def test_home_lists_bills_totals_and_readings(self):
        MeterReading.objects.create(property=self.prop, reading=D("1234"), read_on=date(2026, 11, 1))
        response = self.client.get(self.url("home") + "?year=2026")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.prop.name)
        self.assertContains(response, "Totals by kind")
        self.assertContains(response, "1234")
        self.assertNotContains(response, "8 Other Street")

    def test_anonymous_users_are_sent_to_login(self):
        self.client.logout()
        response = self.client.get(self.url("home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_tenants_cannot_open_landlord_pages(self):
        self.tenant_login(self.a)
        for url in [self.url("home"), self.url("bill_detail", self.bill.pk), self.url("bill_document", self.bill.pk)]:
            response = self.client.get(url)
            self.assertRedirects(response, reverse("portal:home"), fetch_redirect_response=False)
        response = self.client.post(self.url("bill_recharge", self.bill.pk))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Charge.objects.filter(kind=Charge.Kind.UTILITY).exists())

    def test_other_organisation_gets_404(self):
        reading = MeterReading.objects.create(property=self.other_tenancy.property, reading=D("1"), photo=png_upload())
        for url in [
            self.url("bill_detail", self.other_bill.pk),
            self.url("bill_edit", self.other_bill.pk),
            self.url("bill_document", self.other_bill.pk),
            self.url("readings", self.other_tenancy.property.pk),
            self.url("reading_photo", reading.pk),
        ]:
            self.assertEqual(self.client.get(url).status_code, 404, url)
        for name in ["bill_recharge", "bill_undo", "bill_cancel", "bill_restore", "bill_save_split"]:
            self.assertEqual(self.client.post(self.url(name, self.other_bill.pk)).status_code, 404, name)
        self.assertEqual(self.client.post(self.url("reading_delete", reading.pk)).status_code, 404)
        self.assertTrue(MeterReading.objects.filter(pk=reading.pk).exists())
        self.assertFalse(Charge.objects.filter(kind=Charge.Kind.UTILITY).exists())

    def test_viewer_can_look_but_not_change(self):
        viewer = User.objects.create_user(email="viewer@example.com", password="test-pass-123")
        Membership.objects.create(organisation=self.org, user=viewer, role=Membership.Role.VIEWER)
        self.client.force_login(viewer)
        response = self.client.get(self.url("bill_detail", self.bill.pk))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Recharge €")
        token = services.split_token(self.bill, services.compute_split(self.bill))
        response = self.client.post(self.url("bill_recharge", self.bill.pk), {"split_token": token})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get(self.url("bill_create")).status_code, 200)
        self.assertEqual(self.client.post(self.url("bill_create"), {}).status_code, 403)

    def test_create_preview_and_recharge(self):
        response = self.client.post(
            self.url("bill_create"),
            {
                "property": self.prop.pk,
                "kind": "gas",
                "supplier": "Flogas",
                "period_start": "2026-10-01",
                "period_end": "2026-10-31",
                "amount": "90.00",
                "issued_on": "2026-11-03",
                "due_date": "2026-11-17",
                "split_method": "equal",
                "notes": "",
                "account_number": "",
            },
        )
        bill = UtilityBill.objects.get(kind="gas")
        self.assertRedirects(response, self.url("bill_detail", bill.pk))
        self.assertEqual((bill.organisation, bill.created_by, bill.status), (self.org, self.user, "draft"))
        response = self.client.get(self.url("bill_detail", bill.pk))
        self.assertContains(response, "Recharge at cost only (CRU rules)")
        self.assertContains(response, "€45.00")
        token = response.context["split_token"]
        response = self.client.post(self.url("bill_recharge", bill.pk), {"split_token": token})
        self.assertRedirects(response, self.url("bill_detail", bill.pk))
        self.assertEqual(Charge.objects.filter(source_id=str(bill.pk), kind="utility").count(), 2)
        response = self.client.post(self.url("bill_recharge", bill.pk), {"split_token": token})  # double submit
        self.assertEqual(Charge.objects.filter(source_id=str(bill.pk), kind="utility").count(), 2)

    def test_create_rejects_another_organisations_house(self):
        response = self.client.post(
            self.url("bill_create"),
            {
                "property": self.other_tenancy.property.pk,
                "kind": "gas",
                "period_start": "2026-10-01",
                "period_end": "2026-10-31",
                "amount": "90.00",
                "due_date": "2026-11-17",
                "split_method": "equal",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].has_error("property"))
        self.assertFalse(UtilityBill.objects.filter(kind="gas").exists())

    def test_recharge_with_a_stale_preview_is_refused(self):
        response = self.client.post(self.url("bill_recharge", self.bill.pk), {"split_token": "stale"})
        self.assertRedirects(response, self.url("bill_detail", self.bill.pk))
        self.assertFalse(Charge.objects.filter(kind=Charge.Kind.UTILITY).exists())

    def test_custom_amounts(self):
        self.bill.split_method = UtilityBill.SplitMethod.CUSTOM
        self.bill.save()
        fields = {f"share_{self.a.pk}": "100.00", f"share_{self.b.pk}": "60.00"}
        response = self.client.post(self.url("bill_recharge", self.bill.pk), fields)
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "CRU rules", status_code=400)
        self.assertFalse(Charge.objects.filter(kind=Charge.Kind.UTILITY).exists())
        fields[f"share_{self.b.pk}"] = "30.00"
        response = self.client.post(self.url("bill_save_split", self.bill.pk), fields)
        self.assertRedirects(response, self.url("bill_detail", self.bill.pk))
        self.assertEqual(self.bill.shares.get(member=self.b).amount, D("30.00"))
        self.client.post(self.url("bill_recharge", self.bill.pk), fields)
        amounts = sorted(c.amount for c in Charge.objects.filter(kind=Charge.Kind.UTILITY))
        self.assertEqual(amounts, [D("30.00"), D("100.00")])
        response = self.client.get(self.url("bill_detail", self.bill.pk))
        self.assertContains(response, "covering €20.00")

    def test_undo_via_view_blocked_after_payment(self):
        services.recharge(self.bill)
        charge = self.bill.shares.get(member=self.a).charge
        payment = record_payment(
            self.org, amount=D("5.00"), received_on=date(2026, 12, 5), member=self.a, allocate=False
        )
        allocate_payment(payment, plan=[(charge, D("5.00"))])
        response = self.client.post(self.url("bill_undo", self.bill.pk), follow=True)
        self.assertContains(response, "already paid")
        self.assertEqual(Charge.objects.filter(kind=Charge.Kind.UTILITY).count(), 2)

    def test_bill_document_upload_and_access_checked_downloads(self):
        response = self.client.post(
            self.url("bill_edit", self.bill.pk),
            {
                "property": self.prop.pk,
                "kind": "electricity",
                "supplier": "Electric Ireland",
                "period_start": "2026-10-01",
                "period_end": "2026-11-30",
                "amount": "150.00",
                "due_date": "2026-12-16",
                "split_method": "equal",
                "document": pdf_upload("Oct bill.pdf"),
            },
        )
        self.assertRedirects(response, self.url("bill_detail", self.bill.pk))
        self.bill.refresh_from_db()
        self.assertRegex(self.bill.document.name, r"^utilities/\d{4}/[0-9a-f]{16}-Oct_bill\.pdf$")
        response = self.client.get(self.url("bill_document", self.bill.pk))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertIn("Oct_bill.pdf", response["Content-Disposition"])
        self.assertEqual(b"".join(response.streaming_content)[:5], b"%PDF-")
        # The edit page links to the access-checked download, never to the raw media file.
        response = self.client.get(self.url("bill_edit", self.bill.pk))
        self.assertContains(response, self.url("bill_document", self.bill.pk))
        self.assertContains(response, "Oct_bill.pdf")
        self.assertNotContains(response, self.bill.document.name)
        # The other landlord can't fetch it.
        self.client.force_login(self.other_user)
        self.assertEqual(self.client.get(self.url("bill_document", self.bill.pk)).status_code, 404)
        # A tenant of the house sees it only once they've been recharged for it.
        self.tenant_login(self.a)
        tenant_url = self.url("tenant_bill_document", self.bill.pk)
        self.assertEqual(self.client.get(tenant_url).status_code, 404)
        services.recharge(self.bill)
        self.assertEqual(self.client.get(tenant_url).status_code, 200)
        # A tenant from another landlord's house can't.
        self.tenant_login(self.other_tenancy.members.get(), email="stranger@example.com")
        self.assertEqual(self.client.get(tenant_url).status_code, 404)

    def test_upload_must_really_be_a_pdf_or_image(self):
        fake = SimpleUploadedFile("bill.pdf", b"<html><script>alert(1)</script></html>", content_type="application/pdf")
        response = self.client.post(
            self.url("bill_edit", self.bill.pk),
            {
                "property": self.prop.pk,
                "kind": "electricity",
                "period_start": "2026-10-01",
                "period_end": "2026-11-30",
                "amount": "150.00",
                "due_date": "2026-12-16",
                "split_method": "equal",
                "document": fake,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].has_error("document"))
        html = SimpleUploadedFile("bill.html", b"<p>hi</p>", content_type="text/html")
        response = self.client.post(
            self.url("bill_edit", self.bill.pk),
            {
                "property": self.prop.pk,
                "kind": "electricity",
                "period_start": "2026-10-01",
                "period_end": "2026-11-30",
                "amount": "150.00",
                "due_date": "2026-12-16",
                "split_method": "equal",
                "document": html,
            },
        )
        self.assertTrue(response.context["form"].has_error("document"))

    def test_bill_form_validation_messages(self):
        base = {"property": self.prop.pk, "kind": "gas", "amount": "90.00", "split_method": "equal"}
        response = self.client.post(
            self.url("bill_create"),
            {**base, "period_start": "2026-10-31", "period_end": "2026-10-01", "due_date": "2026-11-17"},
        )
        form = response.context["form"]
        self.assertEqual(form.errors["period_end"], ["The bill period can't end before it starts."])
        response = self.client.post(
            self.url("bill_create"), {**base, "period_start": "2026-10-01", "period_end": "2026-10-31"}
        )
        self.assertEqual(response.context["form"].errors["due_date"], ["Set when tenants' shares are due."])
        response = self.client.post(
            self.url("bill_create"),
            {**base, "period_start": "2026-10-01", "period_end": "2026-10-31", "split_method": "landlord_pays"},
        )
        bill = UtilityBill.objects.get(kind="gas")
        self.assertRedirects(response, self.url("bill_detail", bill.pk))  # no due date needed when you pay
        response = self.client.get(self.url("bill_detail", bill.pk))
        self.assertContains(response, "Paid by you")

    def test_home_filters(self):
        make_bill(
            self.org,
            self.prop,
            kind=UtilityBill.Kind.BROADBAND,
            split_method=UtilityBill.SplitMethod.LANDLORD_PAYS,
            due_date=None,
        )
        response = self.client.get(self.url("home"), {"year": "2026", "status": "landlord_pays"})
        bills = [row.bill for _, rows in response.context["groups"] for row in rows]
        self.assertEqual([b.kind for b in bills], ["broadband"])
        response = self.client.get(self.url("home"), {"year": "2026", "status": "draft"})
        bills = [row.bill for _, rows in response.context["groups"] for row in rows]
        self.assertEqual(bills, [self.bill])
        self.assertEqual(response.context["stats"]["to_recharge_count"], 1)

    def test_recharged_bill_amounts_are_locked(self):
        services.recharge(self.bill)
        self.client.post(
            self.url("bill_edit", self.bill.pk),
            {
                "property": self.prop.pk,
                "kind": "gas",
                "period_start": "2026-10-01",
                "period_end": "2026-11-30",
                "amount": "999.00",
                "due_date": "2026-12-16",
                "split_method": "equal",
                "notes": "Read the meter",
            },
        )
        self.bill.refresh_from_db()
        self.assertEqual(
            (self.bill.amount, self.bill.kind, self.bill.notes), (D("150.00"), "electricity", "Read the meter")
        )

    def test_meter_reading_create_list_and_photo(self):
        with mock.patch("utilities.forms.today", return_value=date(2026, 12, 5)):
            response = self.client.post(
                self.url("reading_create"),
                {
                    "property": self.prop.pk,
                    "kind": "electricity",
                    "reading": "48213",
                    "read_on": "2026-12-01",
                    "photo": png_upload(),
                    "notes": "Bill day",
                },
            )
        self.assertRedirects(response, self.url("readings", self.prop.pk))
        reading = MeterReading.objects.get()
        self.assertEqual((reading.taken_by, reading.reading), (self.user, D("48213")))
        response = self.client.get(self.url("readings", self.prop.pk))
        self.assertContains(response, "48213")
        self.assertContains(response, self.url("reading_photo", reading.pk))
        response = self.client.get(self.url("reading_photo", reading.pk))
        self.assertEqual((response.status_code, response["Content-Type"]), (200, "image/png"))
        self.client.force_login(self.other_user)
        self.assertEqual(self.client.get(self.url("reading_photo", reading.pk)).status_code, 404)

    def test_reading_in_the_future_or_for_another_landlords_house_is_refused(self):
        response = self.client.post(
            self.url("reading_create"),
            {"property": self.other_tenancy.property.pk, "kind": "gas", "reading": "5", "read_on": "2026-11-01"},
        )
        self.assertTrue(response.context["form"].has_error("property"))
        future = (date.today() + timedelta(days=30)).isoformat()
        response = self.client.post(
            self.url("reading_create"), {"property": self.prop.pk, "kind": "gas", "reading": "5", "read_on": future}
        )
        self.assertTrue(response.context["form"].has_error("read_on"))
        self.assertFalse(MeterReading.objects.exists())
