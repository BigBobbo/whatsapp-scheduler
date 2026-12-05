from datetime import date, time
from decimal import Decimal

from django.test import TestCase

from core.testing import make_landlord, make_tenancy
from ledger.models import Charge
from ledger.services import record_payment
from messaging import services
from messaging.models import Message, ReminderRule

from .helpers import builtin, dublin

Kind = ReminderRule.Kind


class ReminderRuleTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=Decimal("1000.00"))
        self.a, self.b = list(self.tenancy.members.order_by("id"))
        # a pays September to November up front; b pays nothing.
        record_payment(self.org, amount=Decimal("1500.00"), received_on=date(2026, 9, 1), member=self.a)

    def rule(self, kind=Kind.RENT_DUE_BEFORE, **kwargs):
        defaults = {"days_offset": 3, "send_time": time(10, 0), "template": builtin("rent_due_soon")}
        defaults.update(kwargs)
        return ReminderRule.objects.create(organisation=self.org, kind=kind, **defaults)

    def test_due_before_targets_only_unpaid_charges(self):
        rule = self.rule()
        summary = services.run_reminder_rules(dublin(2026, 10, 29, 10, 5))
        self.assertEqual(summary.created, 1)
        message = Message.objects.get()
        nov = Charge.objects.get(member=self.b, kind=Charge.Kind.RENT, due_date=date(2026, 11, 1))
        self.assertEqual((message.tenant, message.charge, message.rule), (self.b.tenant, nov, rule))
        self.assertEqual(message.status, Message.Status.SCHEDULED)
        self.assertEqual(message.scheduled_for, dublin(2026, 10, 29, 10, 5))  # created 5 minutes late
        self.assertEqual(message.dedupe_key, f"rule:{rule.pk}:charge:{nov.pk}:2026-10-29")
        self.assertIn("€500.00", message.body)
        self.assertIn("Sunday 1 November", message.body)

    def test_rules_are_idempotent(self):
        self.rule()
        now = dublin(2026, 10, 29, 10, 5)
        services.run_reminder_rules(now)
        services.run_reminder_rules(now)
        summary = services.run_reminder_rules(dublin(2026, 10, 29, 15, 0))
        self.assertEqual(summary.created, 0)
        self.assertEqual(Message.objects.count(), 1)

    def test_nothing_before_send_time(self):
        self.rule()
        self.assertEqual(services.run_reminder_rules(dublin(2026, 10, 29, 9, 59)).created, 0)
        self.assertEqual(services.run_reminder_rules(dublin(2026, 10, 29, 10, 0)).created, 1)

    def test_catches_up_after_downtime_but_not_for_past_due_dates(self):
        self.rule(days_offset=0)
        # Worker was down 31 Oct - 2 Nov; on 2 Nov the 1 Nov charge is already overdue.
        self.assertEqual(services.run_reminder_rules(dublin(2026, 11, 2, 12)).created, 0)
        rule = self.rule(days_offset=3)
        # Missed 29 Oct (3 days before 1 Nov); running on 30 Oct still reminds b.
        created = services.run_rule(rule, dublin(2026, 10, 30, 12))
        self.assertEqual([m.tenant for m in created], [self.b.tenant])
        self.assertTrue(created[0].dedupe_key.endswith("2026-10-29"))

    def test_overdue_targets_unpaid_only(self):
        rule = self.rule(kind=Kind.RENT_OVERDUE, send_time=time(11, 0), template=builtin("rent_overdue"))
        created = services.run_rule(rule, dublin(2026, 11, 4, 11, 30))
        self.assertEqual([m.tenant for m in created], [self.b.tenant])
        self.assertIn("hasn't reached Test Lets yet", created[0].body)
        self.assertEqual(services.run_rule(rule, dublin(2026, 11, 4, 18, 0)), [])

    def test_waived_charges_are_skipped(self):
        Charge.objects.filter(member=self.b, due_date=date(2026, 11, 1)).update(is_waived=True)
        rule = self.rule()
        self.assertEqual(services.run_rule(rule, dublin(2026, 10, 29, 10, 5)), [])

    def test_property_filter(self):
        other = make_tenancy(self.org, tenants=1, property_name="9 Other Road")
        rule = self.rule(property=other.property)
        created = services.run_rule(rule, dublin(2026, 10, 29, 10, 5))
        self.assertEqual([m.member.tenancy for m in created], [other])

    def test_weekly_bin_day(self):
        rule = self.rule(kind=Kind.WEEKLY, weekday=0, send_time=time(18, 0), template=builtin("bin_day"),
                         property=self.tenancy.property)
        monday = dublin(2026, 11, 9, 18, 30)
        created = services.run_rule(rule, monday)
        self.assertEqual({m.tenant for m in created}, {self.a.tenant, self.b.tenant})
        self.assertEqual(services.run_rule(rule, monday), [])
        self.assertEqual(services.run_rule(rule, dublin(2026, 11, 10, 18, 30)), [])  # Tuesday
        self.assertEqual(len(services.run_rule(rule, dublin(2026, 11, 16, 18, 30))), 2)  # next Monday

    def test_one_off(self):
        rule = self.rule(kind=Kind.ONE_OFF, send_on=date(2026, 11, 12), send_time=time(10, 0),
                         template=builtin("inspection_notice"))
        self.assertEqual(services.run_rule(rule, dublin(2026, 11, 11, 10, 5)), [])
        self.assertEqual(len(services.run_rule(rule, dublin(2026, 11, 12, 10, 5))), 2)
        self.assertEqual(services.run_rule(rule, dublin(2026, 11, 12, 12, 0)), [])
        self.assertIsNone(services.next_run_at(rule, dublin(2026, 11, 12, 12, 0)))

    def test_inactive_rules_and_other_organisations(self):
        self.rule(is_active=False)
        _, other_org = make_landlord(email="other@example.com", org_name="Other")
        make_tenancy(other_org, tenants=1, property_name="5 Elsewhere")
        ReminderRule.objects.create(organisation=other_org, kind=Kind.RENT_DUE_BEFORE, days_offset=3,
                                    send_time=time(10, 0), template=builtin("rent_due_soon"))
        services.run_reminder_rules(dublin(2026, 10, 29, 10, 5))
        self.assertEqual(Message.objects.filter(organisation=self.org).count(), 0)
        self.assertEqual(Message.objects.filter(organisation=other_org).count(), 1)

    def test_marketing_templates_are_never_sent_by_rules(self):
        from messaging.models import MessageTemplate

        promo = MessageTemplate.objects.create(organisation=self.org, name="Promo", category="marketing",
                                               body="Hi {first_name}, rooms for next year!")
        rule = self.rule(template=promo)
        with self.assertLogs("messaging", "WARNING"):
            self.assertEqual(services.run_rule(rule, dublin(2026, 10, 29, 10, 5)), [])

    def test_describe_and_next_run(self):
        due = self.rule(channel="whatsapp")
        self.assertEqual(services.describe_rule(due), "WhatsApp each tenant 3 days before rent is due, at 10:00")
        overdue = self.rule(kind=Kind.RENT_OVERDUE, days_offset=1, send_time=time(11, 0), channel="email")
        self.assertEqual(
            services.describe_rule(overdue), "Email each tenant whose rent is still unpaid 1 day after it was due, at 11:00"
        )
        weekly = self.rule(kind=Kind.WEEKLY, weekday=0, send_time=time(18, 0), property=self.tenancy.property)
        self.assertEqual(services.describe_rule(weekly), "Message everyone at 1 Test Street every Monday at 18:00")
        self.assertEqual(services.next_run_at(weekly, dublin(2026, 11, 10, 12)), dublin(2026, 11, 16, 18, 0))
        self.assertEqual(services.next_run_at(due, dublin(2026, 11, 10, 12)), dublin(2026, 11, 11, 10, 0))
