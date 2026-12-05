from datetime import date
from decimal import Decimal

from django.test import TestCase

from core.testing import make_landlord, make_tenancy
from ledger.models import Charge
from ledger.services import record_payment
from messaging import services
from messaging.phone import looks_like_phone, normalise_phone, whatsapp_id
from messaging.rendering import meta_body, placeholders_in, render_text, unknown_placeholders

from .helpers import builtin


class SafeFormattingTests(TestCase):
    def test_plain_names_are_substituted(self):
        self.assertEqual(render_text("Hi {first_name}!", {"first_name": "Aoife"}), "Hi Aoife!")

    def test_double_brace_style_also_works(self):
        self.assertEqual(render_text("Hi {{ first_name }}!", {"first_name": "Aoife"}), "Hi Aoife!")

    def test_unknown_names_render_blank(self):
        self.assertEqual(render_text("Hi {nickname}.", {"first_name": "Aoife"}), "Hi .")

    def test_no_attribute_access_or_indexing(self):
        class Secretive:
            password = "hunter2"

        context = {"first_name": Secretive()}
        text = render_text("{first_name.password}{first_name.__class__}{first_name[0]}", context)
        self.assertEqual(text, "")
        self.assertNotIn("hunter2", text)

    def test_format_specs_are_not_interpreted(self):
        text = render_text("{amount_due:>999999}", {"amount_due": "€5"})
        self.assertEqual(text, "{amount_due:>999999}")  # left alone, never expanded

    def test_other_braces_are_left_alone_and_values_not_rescanned(self):
        context = {"landlord": "{iban}", "iban": "IE00"}
        self.assertEqual(render_text("{landlord} :) {not a placeholder}", context), "{iban} :) {not a placeholder}")

    def test_placeholder_helpers(self):
        body = "Hi {first_name}, pay {amount_due} by {due_date}. Thanks {first_name} {bogus}"
        self.assertEqual(placeholders_in(body), ["first_name", "amount_due", "due_date", "bogus"])
        self.assertEqual(unknown_placeholders(body), ["bogus"])

    def test_meta_body_numbers_parameters(self):
        self.assertEqual(
            meta_body("Hi {first_name}, {amount_due} is due.", ["first_name", "amount_due"]),
            "Hi {{1}}, {{2}} is due.",
        )


class RenderForTenantTests(TestCase):
    def setUp(self):
        self.user, self.org = make_landlord()
        self.tenancy = make_tenancy(self.org, tenants=2, rent=Decimal("1000.00"))
        self.member = self.tenancy.members.order_by("id").first()

    def test_render_member_context(self):
        text = services.render(
            "{first_name} owes {amount_due} for {property} by {due_date}. Ref {payment_reference}, {landlord}, {iban}",
            self.member,
            as_of=date(2026, 10, 5),
        )
        self.assertIn(self.member.tenant.first_name, text)
        self.assertIn("€1,000.00", text)  # September and October unpaid
        self.assertIn("Tuesday 1 September", text)
        self.assertIn(self.member.payment_reference, text)
        self.assertIn("1 Test Street", text)
        self.assertIn("IE29 AIBK", text)

    def test_render_uses_next_charge_when_nothing_owed(self):
        record_payment(self.org, amount=Decimal("1000.00"), received_on=date(2026, 9, 1), member=self.member)
        text = services.render("{amount_due} due {due_date}", self.member, as_of=date(2026, 10, 5))
        self.assertEqual(text, "€500.00 due Sunday 1 November")

    def test_render_with_charge_and_extra(self):
        charge = Charge.objects.filter(member=self.member).order_by("due_date").last()
        text = services.render("{amount_due} on {due_date} {amount_paid}", self.member, {"amount_paid": "€9"},
                               charge=charge, as_of=date(2026, 10, 5))
        self.assertEqual(text, "€500.00 on Saturday 1 May 2027 €9")

    def test_render_template_for_a_tenant_finds_their_tenancy(self):
        text = services.render(builtin("rent_due_soon"), self.member.tenant, as_of=date(2026, 10, 5))
        self.assertIn(self.member.payment_reference, text)
        self.assertNotIn("{", text)


class PhoneTests(TestCase):
    def test_irish_formats(self):
        for raw in ["085 123 4567", "0851234567", "+353 85 123 4567", "+353 (0)85 123 4567", "00353851234567",
                    "353851234567", "+3530851234567", "85 123 4567", "085-123-4567"]:
            with self.subTest(raw=raw):
                self.assertEqual(normalise_phone(raw), "+353851234567")

    def test_other_countries_and_rubbish(self):
        self.assertEqual(normalise_phone("+44 7700 900123"), "+447700900123")
        self.assertEqual(normalise_phone("447700900123"), "+447700900123")
        self.assertEqual(normalise_phone(""), "")
        self.assertEqual(normalise_phone("call me"), "")
        self.assertEqual(normalise_phone("12345"), "")
        self.assertEqual(whatsapp_id("+353851234567"), "353851234567")

    def test_looks_like_phone(self):
        self.assertTrue(looks_like_phone("353851234567"))
        self.assertFalse(looks_like_phone("IE.1a2b3c4d5e"))
