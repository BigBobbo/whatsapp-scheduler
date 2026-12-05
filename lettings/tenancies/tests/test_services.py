from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import User
from core.testing import make_landlord, make_property, make_tenancy, make_tenant
from ledger.models import Charge
from ledger.services import member_balance, record_payment
from tenancies import services
from tenancies.models import Tenancy, TenancyMember, Tenant, TenantInvitation

D = Decimal
RENT = Charge.Kind.RENT


class HelperTests(TestCase):
    def test_normalise_phone(self):
        cases = {
            "085 123 4567": "+353851234567",
            "(085) 123-4567": "+353851234567",
            "00353 85 123 4567": "+353851234567",
            "353851234567": "+353851234567",
            "+44 7700 900123": "+447700900123",
            "": "",
        }
        for raw, expected in cases.items():
            self.assertEqual(services.normalise_phone(raw), expected, raw)
        self.assertFalse(services.PHONE_PATTERN.match(services.normalise_phone("not a phone")))

    def test_academic_year_dates(self):
        self.assertEqual(services.academic_year_dates(date(2026, 12, 5)), (date(2026, 9, 1), date(2027, 5, 31)))
        self.assertEqual(services.academic_year_dates(date(2027, 3, 1)), (date(2026, 9, 1), date(2027, 5, 31)))
        self.assertEqual(services.academic_year_dates(date(2027, 8, 20)), (date(2027, 9, 1), date(2028, 5, 31)))

    def test_display_status_and_timing(self):
        _, org = make_landlord()
        tenancy = make_tenancy(org, start=date(2026, 9, 1), end=date(2027, 5, 31))
        self.assertEqual(services.display_status(tenancy, on=date(2027, 1, 1)), "active")
        self.assertEqual(services.display_status(tenancy, on=date(2027, 6, 1)), "ended")
        self.assertEqual(services.tenancy_timing(tenancy, on=date(2026, 8, 1)), "upcoming")
        self.assertEqual(services.tenancy_timing(tenancy, on=date(2027, 1, 1)), "current")
        self.assertEqual(services.tenancy_timing(tenancy, on=date(2027, 6, 1)), "past")

    def test_pick_membership_prefers_current_then_upcoming(self):
        _, org = make_landlord()
        tenant = make_tenant(org, first="Aoife", last="Byrne")
        old = make_tenancy(org, tenants=1, start=date(2025, 9, 1), end=date(2026, 5, 31), property_name="Old Place")
        now = make_tenancy(org, tenants=1, start=date(2026, 9, 1), end=date(2027, 5, 31), property_name="New Place")
        for tenancy in (old, now):
            tenancy.members.update(tenant=tenant)
        memberships = list(tenant.tenancy_memberships.select_related("tenancy"))
        self.assertEqual(services.pick_membership(memberships, on=date(2027, 1, 1)).tenancy, now)
        self.assertEqual(services.pick_membership(memberships, on=date(2026, 7, 1)).tenancy, now)
        self.assertEqual(services.pick_membership(memberships, on=date(2028, 1, 1)).tenancy, now)


class SearchTests(TestCase):
    def test_search_by_name_email_phone_and_college(self):
        _, org = make_landlord()
        make_tenant(org, first="Aoife", last="Byrne", phone="+353851234567", college="UCC")
        make_tenant(org, first="Cian", last="Walsh", email="cian@uni.ie", phone="+353 87 765 4321", college="MTU")
        _, other = make_landlord(email="other@example.com", org_name="Other Lets")
        make_tenant(other, first="Aoife", last="Elsewhere")

        def names(query):
            return sorted(t.first_name for t in services.search_tenants(org, query))

        self.assertEqual(names(""), ["Aoife", "Cian"])
        self.assertEqual(names("aoife"), ["Aoife"])
        self.assertEqual(names("Aoife Byrne"), ["Aoife"])
        self.assertEqual(names("uni.ie"), ["Cian"])
        self.assertEqual(names("mtu"), ["Cian"])
        self.assertEqual(names("085 123 4567"), ["Aoife"])
        self.assertEqual(names("0877654321"), ["Cian"])
        self.assertEqual(names("nobody"), [])


class CreateTenanciesTests(TestCase):
    def setUp(self):
        _, self.org = make_landlord()
        self.prop, self.rooms = make_property(self.org, rooms=3)

    def test_joint_tenancy_with_a_quick_added_tenant(self):
        existing = make_tenant(self.org, first="Aoife", last="Byrne")
        [tenancy] = services.create_tenancies(
            property=self.prop,
            kind=Tenancy.Kind.JOINT,
            start_date=date(2026, 9, 1),
            end_date=date(2027, 5, 31),
            agreements=[
                {
                    "rent_amount": D("1000.00"),
                    "deposit_amount": D("1000.00"),
                    "members": [
                        {"tenant": existing, "room": self.rooms[0], "is_lead": False},
                        {
                            "new_tenant": {"first_name": "Cian", "last_name": "Walsh", "phone": "087 765 4321"},
                            "room": self.rooms[1],
                            "is_lead": True,
                        },
                    ],
                }
            ],
        )
        self.assertEqual(tenancy.status, Tenancy.Status.DRAFT)
        self.assertEqual(tenancy.academic_year, "2026/27")
        new = Tenant.objects.get(first_name="Cian")
        self.assertEqual(new.organisation, self.org)
        self.assertEqual(new.phone, "+353877654321")
        self.assertEqual(new.preferred_channel, Tenant.Channel.WHATSAPP)
        shares = {m.tenant.first_name: (m.rent_share, m.deposit_share, m.is_lead) for m in tenancy.members.all()}
        self.assertEqual(shares, {"Aoife": (D("500.00"), D("500.00"), False), "Cian": (D("500.00"), D("500.00"), True)})

    def test_room_leases_create_one_tenancy_each(self):
        people = [make_tenant(self.org, first=f"T{i}", last="Room") for i in range(2)]
        tenancies = services.create_tenancies(
            property=self.prop,
            kind=Tenancy.Kind.INDIVIDUAL,
            start_date=date(2026, 9, 1),
            end_date=date(2027, 5, 31),
            agreements=[
                {"rent_amount": D("600"), "deposit_amount": D("600"), "members": [{"tenant": people[0], "room": self.rooms[0]}]},
                {"rent_amount": D("650"), "deposit_amount": D("0"), "members": [{"tenant": people[1], "room": self.rooms[1]}]},
            ],
        )
        self.assertEqual([t.rent_amount for t in tenancies], [D("600.00"), D("650.00")])
        self.assertTrue(all(t.members.get().is_lead for t in tenancies))

    def test_rejects_rooms_from_another_property(self):
        other_prop, other_rooms = make_property(self.org, name="Other House", rooms=1)
        tenant = make_tenant(self.org)
        with self.assertRaises(ValueError):
            services.create_tenancies(
                property=self.prop,
                kind=Tenancy.Kind.JOINT,
                start_date=date(2026, 9, 1),
                end_date=date(2027, 5, 31),
                agreements=[{"rent_amount": D("500"), "members": [{"tenant": tenant, "room": other_rooms[0]}]}],
            )
        self.assertFalse(Tenancy.objects.exists())


class StatusTests(TestCase):
    def setUp(self):
        _, self.org = make_landlord()

    def test_draft_to_awaiting_to_cancelled(self):
        tenancy = make_tenancy(self.org, activate=False)
        services.mark_awaiting_signature(tenancy)
        self.assertEqual(tenancy.status, Tenancy.Status.AWAITING_SIGNATURE)
        with self.assertRaises(services.TenancyError):
            services.mark_awaiting_signature(tenancy)
        services.cancel_tenancy(tenancy)
        tenancy.refresh_from_db()
        self.assertEqual(tenancy.status, Tenancy.Status.CANCELLED)

    def test_active_tenancy_cannot_be_cancelled_or_activated_again(self):
        tenancy = make_tenancy(self.org)
        with self.assertRaises(services.TenancyError):
            services.cancel_tenancy(tenancy)
        with self.assertRaises(services.TenancyError):
            services.activate_with_checks(tenancy)

    def test_activation_preview_counts_charges(self):
        tenancy = make_tenancy(self.org, tenants=2, deposit=D("1000.00"), activate=False)
        preview = services.activation_preview(tenancy)
        self.assertEqual(preview.periods, 9)
        self.assertEqual(preview.rent_charges, 18)
        self.assertEqual(preview.first_due, date(2026, 9, 1))
        self.assertEqual(preview.deposit_total, D("1000.00"))
        self.assertEqual(services.activation_problems(tenancy), [])
        services.activate_with_checks(tenancy)
        self.assertEqual(Charge.objects.filter(tenancy=tenancy, kind=RENT).count(), 18)

    def test_end_on_schedule_keeps_charges(self):
        tenancy = make_tenancy(self.org, tenants=2)
        before = Charge.objects.count()
        with mock.patch("tenancies.services.today", return_value=date(2027, 6, 2)):
            change = services.end_tenancy(tenancy)
        self.assertEqual(tenancy.status, Tenancy.Status.ENDED)
        self.assertEqual((change.removed, change.added), (0, []))
        self.assertEqual(Charge.objects.count(), before)

    def test_ending_early_trims_rent_and_keeps_prepaid_money_as_credit(self):
        tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"))
        a, b = tenancy.members.order_by("id")
        record_payment(self.org, amount=D("2500.00"), received_on=date(2026, 9, 1), member=a)  # Sept to Jan
        with mock.patch("tenancies.services.today", return_value=date(2027, 2, 1)):
            change = services.end_tenancy(tenancy, date(2027, 1, 15))
        tenancy.refresh_from_db()
        self.assertEqual(tenancy.status, Tenancy.Status.ENDED)
        self.assertEqual(tenancy.end_date, date(2027, 1, 15))
        self.assertEqual(change.removed, 10)  # January to May, for both tenants
        self.assertEqual(len(change.added), 2)  # January again, pro rata
        january = Charge.objects.get(member=a, kind=RENT, period_start=date(2027, 1, 1))
        self.assertEqual((january.amount, january.period_end), (D("241.94"), date(2027, 1, 15)))  # 15/31 of 500
        self.assertFalse(Charge.objects.filter(member__in=[a, b], kind=RENT, period_start__gt=date(2027, 1, 15)).exists())
        balance = member_balance(a, date(2027, 1, 20))
        self.assertEqual(balance.outstanding, D("0.00"))
        self.assertEqual(balance.credit, D("258.06"))  # 2,500 paid - (4 x 500 + 241.94)

    def test_ending_on_a_future_day_keeps_it_active_until_then(self):
        tenancy = make_tenancy(self.org, tenants=1)
        with mock.patch("tenancies.services.today", return_value=date(2026, 12, 1)):
            services.end_tenancy(tenancy, date(2026, 12, 20))
        tenancy.refresh_from_db()
        self.assertEqual(tenancy.status, Tenancy.Status.ACTIVE)
        self.assertEqual(tenancy.end_date, date(2026, 12, 20))

    def test_end_rejects_dates_outside_the_tenancy(self):
        tenancy = make_tenancy(self.org, tenants=1)
        with self.assertRaises(services.TenancyError):
            services.end_tenancy(tenancy, date(2027, 6, 30))
        with self.assertRaises(services.TenancyError):
            services.end_tenancy(tenancy, date(2026, 8, 1))


class HousemateTests(TestCase):
    def setUp(self):
        _, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=D("1000.00"), deposit=D("1000.00"))
        self.leaver, self.stayer = self.tenancy.members.order_by("id")
        self.newbie = make_tenant(self.org, first="New", last="Person")

    def replace(self, **overrides):
        replacement = {
            "tenant": self.newbie,
            "room": self.leaver.room,
            "move_in_date": date(2027, 1, 16),
            "rent_share": D("500.00"),
            "deposit_share": D("500.00"),
        }
        replacement.update(overrides)
        return services.replace_member(self.leaver, move_out_date=date(2027, 1, 15), replacement=replacement)

    def test_replacement_prorates_the_leaver_and_the_newcomer(self):
        new = self.replace()
        leaver_rent = Charge.objects.filter(member=self.leaver, kind=RENT).order_by("period_start")
        self.assertEqual(leaver_rent.count(), 5)  # Sept to Dec in full, then part of January
        self.assertEqual(leaver_rent.last().amount, D("241.94"))  # 15 of 31 days
        new_rent = list(Charge.objects.filter(member=new, kind=RENT).order_by("period_start"))
        self.assertEqual(len(new_rent), 5)  # part of January, then February to May
        self.assertEqual((new_rent[0].due_date, new_rent[0].amount), (date(2027, 1, 16), D("258.06")))  # 16/31
        self.assertTrue(all(c.amount == D("500.00") for c in new_rent[1:]))
        deposit = Charge.objects.get(member=new, kind=Charge.Kind.DEPOSIT)
        self.assertEqual((deposit.amount, deposit.due_date), (D("500.00"), date(2027, 1, 16)))
        self.assertEqual(Charge.objects.filter(member=self.stayer, kind=RENT).count(), 9)
        self.assertNotEqual(new.payment_reference, self.leaver.payment_reference)
        self.tenancy.refresh_from_db()
        self.assertEqual((self.tenancy.rent_amount, self.tenancy.deposit_amount), (D("1000.00"), D("1000.00")))
        self.assertEqual(services.compliance_warnings(self.tenancy), ["No RTB registration number recorded. "
                                                                     "Tenancies must be registered with the RTB."])

    def test_leavers_prepaid_rent_becomes_credit(self):
        record_payment(self.org, amount=D("4500.00"), received_on=date(2026, 9, 1), member=self.leaver)
        self.replace()
        balance = member_balance(self.leaver, date(2027, 2, 1))
        self.assertEqual(balance.outstanding, D("0.00"))
        self.assertEqual(balance.credit, D("1758.06"))  # 4,500 - deposit 500 - 4 x 500 - 241.94

    def test_new_lead_tenant_and_different_share(self):
        self.leaver.is_lead = True
        self.leaver.save()
        new = self.replace(rent_share=D("550.00"), is_lead=True)
        self.tenancy.refresh_from_db()
        self.assertEqual(self.tenancy.rent_amount, D("1050.00"))
        self.assertEqual(list(self.tenancy.members.filter(is_lead=True)), [new])

    def test_leaving_without_a_replacement(self):
        result = services.replace_member(self.leaver, move_out_date=date(2027, 1, 15))
        self.assertIsNone(result)
        self.tenancy.refresh_from_db()
        self.assertEqual(self.tenancy.rent_amount, D("500.00"))
        self.assertEqual(services.compliance_warnings(self.tenancy)[:1], ["No RTB registration number recorded. "
                                                                         "Tenancies must be registered with the RTB."])

    def test_replacement_rules(self):
        with self.assertRaises(services.TenancyError):
            services.replace_member(self.leaver, move_out_date=date(2027, 5, 31))  # that's the end date
        with self.assertRaises(services.TenancyError):
            self.replace(tenant=self.stayer.tenant)  # already on the tenancy
        with self.assertRaises(services.TenancyError):
            self.replace(move_in_date=date(2027, 1, 10))  # before the leaver goes
        self.leaver.refresh_from_db()
        self.assertIsNone(self.leaver.move_out_date)
        draft = make_tenancy(self.org, activate=False, property_name="Draft House")
        with self.assertRaises(services.TenancyError):
            services.replace_member(draft.members.first(), move_out_date=date(2027, 1, 15))

    def test_add_member_to_active_tenancy_prorates_first_period(self):
        member = services.add_member(
            self.tenancy, tenant=self.newbie, rent_share=D("620.00"), deposit_share=D("0"), move_in_date=date(2026, 11, 16)
        )
        first = Charge.objects.filter(member=member, kind=RENT).order_by("period_start").first()
        self.assertEqual((first.due_date, first.amount), (date(2026, 11, 16), D("310.00")))  # 15 of 30 days
        self.assertFalse(Charge.objects.filter(member=member, kind=Charge.Kind.DEPOSIT).exists())
        self.tenancy.refresh_from_db()
        self.assertEqual(self.tenancy.rent_amount, D("1620.00"))

    def test_add_and_remove_members_on_a_draft(self):
        draft = make_tenancy(self.org, tenants=2, rent=D("1000.00"), activate=False, property_name="Draft House")
        member = services.add_member(draft, tenant=self.newbie, rent_share=D("0"), split_rent_equally=True)
        draft.refresh_from_db()
        self.assertEqual(draft.rent_amount, D("1000.00"))
        self.assertEqual(sorted(m.rent_share for m in draft.members.all()), [D("333.33"), D("333.33"), D("333.34")])
        self.assertEqual(services.compliance_warnings(draft), [])
        services.remove_member(member)
        draft.refresh_from_db()
        self.assertEqual(draft.members.count(), 2)
        self.assertFalse(Charge.objects.filter(tenancy=draft).exists())
        with self.assertRaises(services.TenancyError):
            services.remove_member(self.leaver)  # active tenancy
        only = make_tenancy(self.org, tenants=1, activate=False, property_name="Solo House")
        with self.assertRaises(services.TenancyError):
            services.remove_member(only.members.get())

    def test_room_lease_takes_one_tenant(self):
        lease = make_tenancy(self.org, tenants=1, kind=Tenancy.Kind.INDIVIDUAL, property_name="Rooms")
        with self.assertRaises(services.TenancyError):
            services.add_member(lease, tenant=self.newbie, rent_share=D("500"))

    def test_occupancy_warnings_for_double_let_rooms(self):
        room = self.leaver.room
        clash = make_tenancy(self.org, tenants=1, activate=False, property_name="Elsewhere")
        clash_member = clash.members.get()
        clash_member.room = room
        clash_member.save()
        self.assertEqual(len(services.occupancy_warnings(clash)), 1)
        self.assertIn(room.name, services.occupancy_warnings(clash)[0])


@override_settings(SITE_URL="https://lettings.example.ie")
class InvitationServiceTests(TestCase):
    def setUp(self):
        self.landlord, self.org = make_landlord()
        tenancy = make_tenancy(self.org, tenants=1, property_name="14 College Road")
        self.tenant = tenancy.members.get().tenant

    def test_invite_emails_a_link(self):
        invitation, emailed = services.invite_tenant(self.tenant, invited_by=self.landlord)
        self.assertTrue(emailed)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, [self.tenant.email])
        self.assertIn("14 College Road", message.subject)
        url = services.invitation_url(invitation)
        self.assertTrue(url.startswith("https://lettings.example.ie/tenancies/invite/"))
        self.assertIn(url, message.body)
        self.assertEqual(services.portal_status(self.tenant), "invited")

    def test_a_new_invitation_replaces_the_old_one(self):
        first, _ = services.invite_tenant(self.tenant)
        second, _ = services.invite_tenant(self.tenant)
        first.refresh_from_db()
        self.assertFalse(first.is_valid)
        self.assertEqual(services.pending_invitation(self.tenant), second)

    def test_invite_needs_an_email_and_no_login_yet(self):
        no_email = make_tenant(self.org, first="No", last="Email", email="")
        with self.assertRaises(services.InvitationError):
            services.invite_tenant(no_email)
        services.create_user_from_invitation(services.invite_tenant(self.tenant)[0], password="a-Strong-pass-2026")
        self.tenant.refresh_from_db()
        with self.assertRaises(services.InvitationError):
            services.invite_tenant(self.tenant)

    def test_email_failure_is_reported_not_raised(self):
        with mock.patch("tenancies.services.send_mail", side_effect=OSError("SMTP down")):
            invitation, emailed = services.invite_tenant(self.tenant)
        self.assertFalse(emailed)
        self.assertTrue(invitation.is_valid)

    def test_create_user_links_tenant_and_uses_up_the_invitation(self):
        invitation, _ = services.invite_tenant(self.tenant)
        user = services.create_user_from_invitation(invitation, password="a-Strong-pass-2026")
        self.tenant.refresh_from_db()
        invitation.refresh_from_db()
        self.assertEqual(self.tenant.user, user)
        self.assertEqual(user.email, self.tenant.email)
        self.assertTrue(user.check_password("a-Strong-pass-2026"))
        self.assertIsNotNone(invitation.accepted_at)
        self.assertEqual(services.invitation_state(invitation), "used")
        with self.assertRaises(services.InvitationError):
            services.accept_invitation(invitation, user)

    def test_accept_checks_email_and_expiry(self):
        invitation, _ = services.invite_tenant(self.tenant)
        stranger = User.objects.create_user(email="stranger@example.com", password="x-Strong-pass-2026")
        with self.assertRaises(services.InvitationError):
            services.accept_invitation(invitation, stranger)
        TenantInvitation.objects.filter(pk=invitation.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
        invitation.refresh_from_db()
        self.assertEqual(services.invitation_state(invitation), "expired")
        owner = User.objects.create_user(email=self.tenant.email.upper(), password="x-Strong-pass-2026")
        with self.assertRaises(services.InvitationError):
            services.accept_invitation(invitation, owner)
        self.tenant.refresh_from_db()
        self.assertIsNone(self.tenant.user)


class RemoveMemberSafetyTests(TestCase):
    def test_member_with_linked_records_is_not_removed(self):
        from ledger.services import add_charge

        _, org = make_landlord()
        draft = make_tenancy(org, tenants=2, activate=False)
        member = draft.members.first()
        add_charge(member, kind=Charge.Kind.FEE, description="Key deposit", amount=D("20.00"), due_date=date(2026, 9, 1))
        with self.assertRaisesMessage(services.TenancyError, "charges linked to this tenancy"):
            services.remove_member(member)
        self.assertTrue(TenancyMember.objects.filter(pk=member.pk).exists())


class IrishRuleWarningTests(TestCase):
    def test_semester_instalments_warn(self):
        from datetime import date
        from decimal import Decimal
        from core.testing import make_landlord, make_tenancy
        from ledger.services import add_charge
        from tenancies.models import Tenancy
        from tenancies.services import compliance_warnings

        _, org = make_landlord(email="rules@example.com")
        tenancy = make_tenancy(org, tenants=1, rent=Decimal("700"), frequency=Tenancy.Frequency.CUSTOM)
        member = tenancy.members.get()
        add_charge(member, kind="rent", description="Semester 1", amount=Decimal("2800"), due_date=date(2026, 9, 1))
        add_charge(member, kind="rent", description="Semester 2", amount=Decimal("3500"), due_date=date(2027, 1, 15))
        self.assertTrue(any("s.19B" in w for w in compliance_warnings(tenancy)))

    def test_monthly_tenancy_has_no_instalment_warning(self):
        from decimal import Decimal
        from core.testing import make_landlord, make_tenancy
        from tenancies.services import compliance_warnings

        _, org = make_landlord(email="rules2@example.com")
        tenancy = make_tenancy(org, tenants=2, rent=Decimal("1000"))
        self.assertFalse(any("s.19B" in w for w in compliance_warnings(tenancy)))
