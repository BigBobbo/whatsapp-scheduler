"""portal.services: the tenant-facing adapters over the other apps' services."""

from datetime import timedelta

from django.test import RequestFactory
from django.urls import reverse

from core.testing import make_property, make_tenant
from core.utils import add_months, today
from documents import signing
from documents.models import Document
from documents.services import upload_document
from ledger.models import Charge
from ledger.services import allocate_payment, record_payment
from portal import services
from tenancies.models import Tenancy, TenancyMember
from tenancies.services import add_member, create_tenancy, replace_member

from .helpers import D, PortalTestCase, make_joint_house, month_start, pdf_upload


def next_year_for(tenant, org, *, property_name="14 College Road (next year)"):
    """A draft tenancy starting in nine months for an existing tenant."""
    prop, rooms = make_property(org, name=property_name, rooms=1)
    start = month_start(9)
    tenancy = create_tenancy(
        property=prop, kind=Tenancy.Kind.JOINT, start_date=start, end_date=add_months(start, 9) - timedelta(days=1),
        rent_amount=D("700.00"), members=[{"tenant": tenant, "room": rooms[0]}],
    )
    return tenancy, tenancy.members.get()


class TimingAndLabelTests(PortalTestCase):
    def test_timing_by_the_tenants_own_dates(self):
        self.assertEqual(services.member_timing(self.aoife), services.CURRENT)
        self.assertEqual(services.member_timing(self.aoife, self.start - timedelta(days=1)), services.UPCOMING)
        self.assertEqual(services.member_timing(self.aoife, self.aoife.end_date + timedelta(days=1)), services.PAST)
        _, draft = next_year_for(self.aoife.tenant, self.org)
        self.assertEqual(services.member_timing(draft), services.SETTING_UP)

    def test_labels_and_order(self):
        upcoming = make_joint_house(self.org, [("Rory", "Daly")], start=month_start(9), property_name="5 New Road")
        member = upcoming.members.get()
        self.assertEqual(services.membership_label(self.aoife), f"14 College Road, {self.tenancy.academic_year} (now)")
        start = member.start_date
        self.assertTrue(services.membership_label(member).endswith(f"(from {start.day} {start:%b %Y})"))
        self.assertEqual(services.ordered_memberships([member, self.aoife]), [self.aoife, member])


class MoneyTests(PortalTestCase):
    def test_pay_details(self):
        pay = services.pay_details(self.aoife)
        self.assertEqual(pay.account_name, "Lee Lets Ltd")
        self.assertEqual(pay.iban, "IE29AIBK93115212345678")
        self.assertEqual(pay.iban_display, "IE29 AIBK 9311 5212 3456 78")
        self.assertEqual((pay.bic, pay.reference), ("AIBKIE2D", self.aoife.payment_reference))
        self.assertTrue(pay.ready)

    def test_without_bank_details_the_tenant_is_told_to_ask(self):
        self.org.iban = ""
        self.org.bank_account_name = ""
        self.org.save()
        self.assertFalse(services.pay_details(self.aoife).ready)
        self.assertEqual(services.pay_details(self.aoife).account_name, "Lee Lets")
        self.login()
        response = self.client.get(reverse("portal:home"))
        self.assertContains(response, "hasn't added their bank details yet")
        self.assertContains(response, self.aoife.payment_reference)

    def test_next_payment_takes_off_money_paid_ahead(self):
        record_payment(self.org, amount=D("650.00"), received_on=today(), member=self.aoife)  # this month
        record_payment(self.org, amount=D("200.00"), received_on=today(), member=self.aoife)  # towards next
        next_payment = services.next_payment(self.aoife)
        self.assertEqual((next_payment.due_date, next_payment.amount), (month_start(1), D("450.00")))
        self.assertIsNone(services.next_payment(self.aoife, on=self.aoife.end_date))

    def test_rent_label(self):
        self.assertEqual(services.rent_label(self.aoife), "€650.00 a month")
        weekly = make_joint_house(self.org, [("Tadhg", "Byrne")], start=month_start(0), rent=D("150.00"),
                                  property_name="2 Weekly Way", rent_frequency=Tenancy.Frequency.WEEKLY)
        self.assertEqual(services.rent_label(weekly.members.get()), "€150.00 a week")
        custom = make_joint_house(self.org, [("Sinéad", "Lynch")], start=month_start(0), rent=D("5200.00"),
                                  property_name="3 Custom Court", rent_frequency=Tenancy.Frequency.CUSTOM,
                                  activate=False)
        self.assertEqual(services.rent_label(custom.members.get()), "€5,200.00 in instalments")

    def test_statement_stops_at_today_with_a_running_balance(self):
        lines = services.statement_lines(self.aoife)
        self.assertEqual([line["kind"] for line in lines], ["charge", "charge", "payment", "charge", "charge"])
        self.assertEqual(lines[-1]["balance"], D("650.00"))
        self.assertFalse(lines[-1]["in_credit"])
        # Paying next month early puts the account in credit today.
        record_payment(self.org, amount=D("1300.00"), received_on=today(), member=self.aoife)
        last = services.statement_lines(self.aoife)[-1]
        self.assertEqual((last["abs_balance"], last["in_credit"]), (D("650.00"), True))

    def test_whole_house_payments_use_first_names(self):
        payment = record_payment(self.org, amount=D("650.00"), received_on=today(), member=self.aoife, allocate=False)
        cians_rent = Charge.objects.filter(member=self.cian, kind=Charge.Kind.RENT).order_by("due_date").first()
        allocate_payment(payment, plan=[(cians_rent, D("650.00"))])
        aoifes = [line["description"] for line in services.statement_lines(self.aoife)]
        self.assertIn(f"You paid for Cian: {cians_rent.description}", aoifes)
        cians = [line["description"] for line in services.statement_lines(self.cian)]
        self.assertIn(f"Paid by Aoife: {cians_rent.description}", cians)

    def test_payments_are_the_tenants_own_newest_first(self):
        later = record_payment(self.org, amount=D("10.00"), received_on=today(), member=self.aoife)
        record_payment(self.org, amount=D("10.00"), received_on=today(), member=self.cian)
        payments = services.payments_for(self.aoife)
        self.assertEqual([p.pk for p in payments], [later.pk, self.payment.pk])
        self.assertFalse(payments[0].from_bank)


class HousemateTests(PortalTestCase):
    def test_housemates_are_first_names_of_people_still_living_there(self):
        self.assertEqual(services.housemates(self.aoife), ["Cian"])
        ciara = make_tenant(self.org, first="Ciara", last="Murphy")
        # Cian moved out yesterday and Ciara took his room today.
        replace_member(self.cian, move_out_date=today() - timedelta(days=1), replacement={
            "tenant": ciara, "move_in_date": today(), "rent_share": D("650.00"), "room": self.cian.room,
        })
        self.aoife.refresh_from_db()
        self.assertEqual(services.housemates(self.aoife), ["Ciara"])
        # Looking back once the tenancy is over, both lived there during Aoife's time.
        after = self.aoife.end_date + timedelta(days=1)
        self.assertEqual(services.housemates(self.aoife, on=after), ["Cian", "Ciara"])

    def test_room_leases_have_no_housemates(self):
        room = make_joint_house(self.org, [("Eoin", "Fitzgerald")], start=self.start, rent=D("600.00"),
                                property_name="22 Castle View", kind=Tenancy.Kind.INDIVIDUAL)
        self.assertEqual(services.housemates(room.members.get()), [])

    def test_a_new_housemate_appears(self):
        add_member(self.tenancy, tenant=make_tenant(self.org, first="Niamh", last="Doyle"),
                   rent_share=D("600.00"), move_in_date=today())
        self.assertEqual(services.housemates(self.aoife), ["Cian", "Niamh"])


class SelectionTests(PortalTestCase):
    def request_for(self, user, session=None):
        request = RequestFactory().get("/my/")
        request.user = user
        request.session = session if session is not None else {}
        request.tenant_members = TenancyMember.objects.filter(tenant__user=user).select_related(
            "tenancy", "tenancy__property", "tenancy__organisation", "tenant", "room"
        )
        request.tenant_member = self.aoife
        return request

    def test_choose_and_use_only_the_tenants_own_memberships(self):
        _, next_year = next_year_for(self.aoife.tenant, self.org)
        request = self.request_for(self.aoife_user)
        self.assertIsNone(services.choose_member(request, self.cian.pk))
        self.assertIsNone(services.choose_member(request, "nope"))
        self.assertEqual(services.choose_member(request, str(next_year.pk)), next_year)
        self.assertEqual(request.session[services.SESSION_KEY], next_year.pk)
        self.assertEqual(request.tenant_member, next_year)

        fresh = self.request_for(self.aoife_user, {services.SESSION_KEY: next_year.pk})
        self.assertEqual(services.use_selected_member(fresh), next_year)
        stale = self.request_for(self.aoife_user, {services.SESSION_KEY: self.cian.pk})
        self.assertEqual(services.use_selected_member(stale), self.aoife)
        self.assertNotIn(services.SESSION_KEY, stale.session)


class SettingsServiceTests(PortalTestCase):
    def values(self, **overrides):
        return {"phone": self.aoife.tenant.phone, "preferred_channel": "email", "emergency_contact_name": "",
                "emergency_contact_phone": "", "whatsapp_opt_in": False, **overrides}

    def test_update_contact_settings_reports_what_changed(self):
        tenant = self.aoife.tenant
        self.assertFalse(services.update_contact_settings(tenant, **self.values()).changed)
        change = services.update_contact_settings(tenant, **self.values(phone="+353861112222"))
        self.assertEqual((change.fields, change.whatsapp), (["phone"], None))
        change = services.update_contact_settings(tenant, **self.values(phone="+353861112222", whatsapp_opt_in=True))
        self.assertIs(change.whatsapp, True)
        with self.assertRaises(ValueError):
            services.update_contact_settings(tenant, **self.values(preferred_channel="pigeon"))

    def test_only_the_given_tenant_changes(self):
        services.update_contact_settings(self.aoife.tenant, **self.values(preferred_channel="sms"))
        self.cian.tenant.refresh_from_db()
        self.orla.tenant.refresh_from_db()
        self.assertEqual((self.cian.tenant.preferred_channel, self.orla.tenant.preferred_channel), ("email", "email"))


class PendingSignatureTests(PortalTestCase):
    def test_signatures_from_every_tenancy_once_each(self):
        next_year, member = next_year_for(self.aoife.tenant, self.org)
        lease = upload_document(organisation=self.org, file=pdf_upload(), title="Lease for next year",
                                kind=Document.Kind.TENANCY_AGREEMENT, tenancy=next_year)
        signing.create_signature_request(tenancy=next_year, document=lease, email=False)
        members = [self.aoife, member]
        parties = services.pending_signatures(members + members)
        self.assertEqual([p.request.document.title for p in parties], ["Lease for next year"])
        self.assertEqual([p.member_id for p in parties], [member.pk])
        self.assertEqual(services.pending_signatures([self.cian]), [])
        # The home page of this year's tenancy still shows next year's lease to sign.
        self.login()
        self.assertContains(self.client.get(reverse("portal:home")), "Lease for next year")
