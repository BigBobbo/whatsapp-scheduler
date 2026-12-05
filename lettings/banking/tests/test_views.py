from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import Membership, User
from banking import services
from banking.models import BankAccount, BankTransaction, ImportBatch, MatchSuggestion
from core.testing import make_landlord, make_tenancy
from ledger.models import Payment

from .helpers import BankingFixture, make_txn, rename

D = Decimal
Status = BankTransaction.Status
SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def upload(name, content=None):
    data = content if content is not None else (SAMPLES / name).read_bytes()
    return SimpleUploadedFile(name, data, content_type="text/csv")


class ViewFixture(BankingFixture):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def matched(self):
        txn = make_txn(self.account, "650.00", "AOIFE BYRNE RK7M3QX")
        services.run_matching(self.org, transactions=[txn])
        txn.refresh_from_db()
        return txn

    def suggested(self):
        txn = make_txn(self.account, "650.00", "SEPA CT O BRIEN")
        services.run_matching(self.org, transactions=[txn])
        txn.refresh_from_db()
        return txn


class PageTests(ViewFixture, TestCase):
    def test_home_shows_this_month_and_the_explainer(self):
        make_txn(self.account, "650.00", "MYSTERY", on=timezone.localdate())
        response = self.client.get(reverse("banking:home"))
        self.assertContains(response, "How matching works")
        self.assertContains(response, "RK7M3QX")  # example payment reference
        self.assertContains(response, "BOI rent account")
        self.assertEqual(response.context["summary"]["unmatched"], 1)

    def test_home_without_accounts_explains_what_to_do(self):
        BankAccount.objects.all().delete()
        response = self.client.get(reverse("banking:home"))
        self.assertContains(response, "Add the account your tenants pay into")

    def test_review_lists_suggestions_and_unmatched_and_escapes_bank_text(self):
        self.suggested()
        make_txn(self.account, "12.00", "<script>alert(1)</script> TFR")
        response = self.client.get(reverse("banking:review"))
        self.assertContains(response, "Cian O&#x27;Brien")
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "Who paid this?")

    def test_transaction_page_shows_the_audit_trail(self):
        txn = self.matched()
        response = self.client.get(reverse("banking:transaction", args=[txn.pk]))
        self.assertContains(response, "Matched automatically")
        self.assertContains(response, "Quotes Aoife Byrne&#x27;s reference RK7M3QX")
        self.assertContains(response, "Unmatch")
        self.assertContains(response, "Rent, December 2026")

    def test_htmx_only_on_the_review_page(self):
        txn = self.suggested()
        review = self.client.get(reverse("banking:review"))
        self.assertContains(review, f'hx-target="#txn-{txn.pk}"')
        detail = self.client.get(reverse("banking:transaction", args=[txn.pk]))
        self.assertNotContains(detail, "hx-post")
        self.assertContains(detail, reverse("banking:accept", args=[txn.pk]))

    def test_transactions_list_filters(self):
        self.matched()
        make_txn(self.account, "12.00", "MYSTERY")
        response = self.client.get(reverse("banking:transactions"), {"status": "unmatched", "q": "myst"})
        self.assertEqual(response.context["page"].paginator.count, 1)
        response = self.client.get(reverse("banking:transactions"), {"month": "2026-11"})
        self.assertEqual(response.context["page"].paginator.count, 0)

    def test_accounts_create_and_edit(self):
        response = self.client.post(
            reverse("banking:accounts"),
            {"name": "AIB deposits", "bank": "aib", "iban_last4": "12ab", "provider": "upload", "is_active": "on"},
        )
        self.assertRedirects(response, reverse("banking:accounts"))
        account = BankAccount.objects.get(name="AIB deposits")
        self.assertEqual((account.organisation, account.iban_last4), (self.org, "12AB"))
        response = self.client.post(
            reverse("banking:accounts"), {"name": "aib deposits", "bank": "aib", "provider": "upload"}
        )
        self.assertContains(response, "already have an account with this name")
        response = self.client.post(
            reverse("banking:account_edit", args=[account.pk]),
            {"name": "AIB deposit account", "bank": "aib", "iban_last4": "", "provider": "upload"},
        )
        self.assertRedirects(response, reverse("banking:accounts"))
        account.refresh_from_db()
        self.assertEqual((account.name, account.is_active), ("AIB deposit account", False))

    def test_aggregator_isnt_offered_until_configured(self):
        response = self.client.get(reverse("banking:accounts"))
        self.assertNotContains(response, "Open banking connection")


class UploadFlowTests(ViewFixture, TestCase):
    def test_upload_boi_365(self):
        response = self.client.post(
            reverse("banking:import"),
            {"stage": "upload", "account": self.account.pk, "format": "auto",
             "file": upload("boi_365_recent_transactions.csv")},
        )
        batch = ImportBatch.objects.get()
        self.assertRedirects(response, reverse("banking:batch", args=[batch.pk]))
        self.assertEqual((batch.rows_new, batch.uploaded_by, batch.filename), (4, self.user, "boi_365_recent_transactions.csv"))
        page = self.client.get(reverse("banking:batch", args=[batch.pk]))
        self.assertContains(page, "Bank of Ireland 365 Online CSV")
        self.assertContains(page, "Payments out")

    def test_upload_needing_a_column_map(self):
        response = self.client.post(
            reverse("banking:import"),
            {"stage": "upload", "account": self.account.pk, "format": "auto", "file": upload("generic_semicolon.csv")},
        )
        self.assertContains(response, "Which column is which?")
        self.assertContains(response, "GIRO CREDIT M KELLY RM6PXD3")
        payload = response.context["payload"]
        response = self.client.post(
            reverse("banking:import"),
            {"stage": "map", "payload": payload, "date": "0", "description": ["1"], "credit": "", "debit": "",
             "amount": "2", "balance": "3", "date_format": "dd-Mon-yyyy", "remember": "on"},
        )
        batch = ImportBatch.objects.get()
        self.assertRedirects(response, reverse("banking:batch", args=[batch.pk]))
        self.assertEqual(batch.rows_new, 2)
        self.account.refresh_from_db()
        self.assertTrue(self.account.column_map)

    def test_map_step_validates_choices(self):
        response = self.client.post(
            reverse("banking:import"),
            {"stage": "upload", "account": self.account.pk, "format": "generic", "file": upload("generic_semicolon.csv")},
        )
        payload = response.context["payload"]
        response = self.client.post(
            reverse("banking:import"),
            {"stage": "map", "payload": payload, "date": "0", "description": ["1"], "date_format": "auto"},
        )
        self.assertContains(response, "Choose the money-in column")
        self.assertFalse(ImportBatch.objects.exists())

    def test_tampered_or_foreign_payload_is_refused(self):
        response = self.client.post(reverse("banking:import"), {"stage": "map", "payload": "nonsense"})
        self.assertRedirects(response, reverse("banking:import"))
        self.assertFalse(ImportBatch.objects.exists())

    def test_non_csv_files_are_refused(self):
        response = self.client.post(
            reverse("banking:import"),
            {"stage": "upload", "account": self.account.pk, "format": "auto",
             "file": SimpleUploadedFile("statement.pdf", b"%PDF-1.7", content_type="application/pdf")},
        )
        self.assertContains(response, "Upload a CSV file")
        self.assertFalse(ImportBatch.objects.exists())

    def test_cannot_upload_to_another_organisations_account(self):
        _, other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        other_account = BankAccount.objects.create(organisation=other_org, name="Theirs")
        response = self.client.post(
            reverse("banking:import"),
            {"stage": "upload", "account": other_account.pk, "format": "auto",
             "file": upload("boi_365_recent_transactions.csv")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("account", response.context["form"].errors)
        self.assertFalse(ImportBatch.objects.exists())


class ActionTests(ViewFixture, TestCase):
    def test_accept_from_the_review_page(self):
        txn = self.suggested()
        suggestion = txn.suggestions.get()
        response = self.client.post(
            reverse("banking:accept", args=[txn.pk]), {"suggestion": suggestion.pk, "next": reverse("banking:review")}
        )
        self.assertRedirects(response, reverse("banking:review"))
        txn.refresh_from_db()
        self.assertEqual((txn.status, txn.payment.member), (Status.MATCHED, self.b))

    def test_accept_with_htmx_returns_a_fragment(self):
        txn = self.suggested()
        response = self.client.post(
            reverse("banking:accept", args=[txn.pk]), {"suggestion": txn.suggestions.get().pk}, HTTP_HX_REQUEST="true"
        )
        self.assertContains(response, f'id="txn-{txn.pk}"')
        self.assertContains(response, "View or undo")
        self.assertNotContains(response, "<html")

    def test_reject_with_htmx_keeps_the_credit_on_screen(self):
        txn = self.suggested()
        response = self.client.post(
            reverse("banking:reject", args=[txn.pk]), {"suggestion": txn.suggestions.get().pk}, HTTP_HX_REQUEST="true"
        )
        self.assertContains(response, "it isn&#x27;t from Cian O&#x27;Brien")
        self.assertContains(response, "Who paid this?")

    def test_reject_then_assign_with_house_split(self):
        txn = self.suggested()
        self.client.post(reverse("banking:reject", args=[txn.pk]), {"suggestion": txn.suggestions.get(member=self.b).pk})
        self.assertTrue(MatchSuggestion.objects.filter(transaction=txn, rejected_at__isnull=False).exists())
        txn = make_txn(self.account, "1300.00", "LODGEMENT 77")
        response = self.client.post(
            reverse("banking:assign", args=[txn.pk]), {"member": self.a.pk, "split_house": "on"}
        )
        self.assertRedirects(response, reverse("banking:transaction", args=[txn.pk]))
        txn.refresh_from_db()
        self.assertTrue(txn.split_house)
        self.assertEqual(self.december(self.b).amount_paid, D("650.00"))

    def test_ignore_restore_and_unmatch(self):
        txn = make_txn(self.account, "40.00", "REFUND")
        self.client.post(reverse("banking:ignore", args=[txn.pk]), {"note": "Refund from the council"})
        txn.refresh_from_db()
        self.assertEqual(txn.status, Status.IGNORED)
        self.client.post(reverse("banking:restore", args=[txn.pk]))
        txn.refresh_from_db()
        self.assertEqual(txn.status, Status.UNMATCHED)

        matched = self.matched()
        payment_id = matched.payment_id
        response = self.client.post(reverse("banking:unmatch", args=[matched.pk]))
        self.assertRedirects(response, reverse("banking:transaction", args=[matched.pk]))
        self.assertFalse(Payment.objects.filter(pk=payment_id).exists())

    def test_rematch(self):
        txn = make_txn(self.account, "650.00", "AOIFE RK7M3QX")
        response = self.client.post(reverse("banking:rematch"))
        self.assertRedirects(response, reverse("banking:review"))
        txn.refresh_from_db()
        self.assertEqual(txn.status, Status.MATCHED)

    def test_bad_ids_are_not_found(self):
        txn = self.suggested()
        response = self.client.post(reverse("banking:accept", args=[txn.pk]), {"suggestion": "abc"})
        self.assertEqual(response.status_code, 404)
        other_txn = make_txn(self.account, "1.00", "X")
        response = self.client.post(
            reverse("banking:accept", args=[other_txn.pk]), {"suggestion": txn.suggestions.get().pk}
        )
        self.assertEqual(response.status_code, 404)

    def test_actions_are_post_only(self):
        txn = self.suggested()
        self.assertEqual(self.client.get(reverse("banking:unmatch", args=[txn.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse("banking:rematch")).status_code, 405)


class AccessControlTests(ViewFixture, TestCase):
    def setUp(self):
        super().setUp()
        self.txn = self.suggested()
        self.batch = ImportBatch.objects.create(account=self.account, filename="x.csv")
        self.other_user, self.other_org = make_landlord(email="other@example.com", org_name="Other Lets")

    def object_urls(self):
        return [
            reverse("banking:transaction", args=[self.txn.pk]),
            reverse("banking:batch", args=[self.batch.pk]),
            reverse("banking:account_edit", args=[self.account.pk]),
        ]

    def test_anonymous_users_are_sent_to_log_in(self):
        self.client.logout()
        for url in [reverse("banking:home"), reverse("banking:review"), reverse("banking:import")] + self.object_urls():
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn(reverse("login"), response["Location"])

    def test_other_organisations_get_404(self):
        self.client.force_login(self.other_user)
        for url in self.object_urls():
            self.assertEqual(self.client.get(url).status_code, 404, url)
        suggestion = self.txn.suggestions.get()
        for name, data in [
            ("banking:accept", {"suggestion": suggestion.pk}),
            ("banking:reject", {"suggestion": suggestion.pk}),
            ("banking:assign", {"member": self.a.pk}),
            ("banking:ignore", {}),
            ("banking:unmatch", {}),
            ("banking:restore", {}),
        ]:
            response = self.client.post(reverse(name, args=[self.txn.pk]), data)
            self.assertEqual(response.status_code, 404, name)
        self.txn.refresh_from_db()
        self.assertEqual(self.txn.status, Status.SUGGESTED)
        # Their own pages don't show our data.
        response = self.client.get(reverse("banking:review"))
        self.assertNotContains(response, "SEPA CT O BRIEN")
        self.assertEqual(self.client.get(reverse("banking:transactions")).context["page"].paginator.count, 0)

    def test_rematch_only_touches_your_own_credits(self):
        self.client.force_login(self.other_user)
        unmatched = make_txn(self.account, "650.00", "AOIFE RK7M3QX")
        self.client.post(reverse("banking:rematch"))
        unmatched.refresh_from_db()
        self.assertEqual(unmatched.status, Status.UNMATCHED)

    def test_cannot_assign_to_another_organisations_tenant(self):
        other = make_tenancy(self.other_org, tenants=1, property_name="9 Elsewhere")
        stranger = rename(other.members.get(), "Zoe", "Other")
        response = self.client.post(reverse("banking:assign", args=[self.txn.pk]), {"member": stranger.pk})
        self.assertRedirects(response, reverse("banking:transaction", args=[self.txn.pk]))
        self.txn.refresh_from_db()
        self.assertEqual(self.txn.status, Status.SUGGESTED)
        self.assertFalse(Payment.objects.filter(member=stranger).exists())

    def test_tenants_cannot_open_landlord_pages(self):
        tenant_user = User.objects.create_user(email="aoife@example.com", password="test-pass-123")
        self.a.tenant.user = tenant_user
        self.a.tenant.save()
        self.client.force_login(tenant_user)
        for url in [reverse("banking:home"), reverse("banking:review")] + self.object_urls():
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertEqual(response["Location"], reverse("portal:home"))
        response = self.client.post(reverse("banking:accept", args=[self.txn.pk]), {"suggestion": self.txn.suggestions.get().pk})
        self.assertEqual(response.status_code, 302)
        self.txn.refresh_from_db()
        self.assertEqual(self.txn.status, Status.SUGGESTED)

    def test_viewers_can_look_but_not_change(self):
        viewer = User.objects.create_user(email="viewer@example.com", password="test-pass-123")
        Membership.objects.create(organisation=self.org, user=viewer, role=Membership.Role.VIEWER)
        self.client.force_login(viewer)
        response = self.client.get(reverse("banking:review"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Re-run matching")
        self.assertNotContains(response, ">Accept<")
        response = self.client.post(reverse("banking:accept", args=[self.txn.pk]), {"suggestion": self.txn.suggestions.get().pk})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.post(reverse("banking:rematch")).status_code, 403)
        self.assertEqual(self.client.get(reverse("banking:consent_return", args=[self.account.pk])).status_code, 403)

    def test_csrf_is_enforced(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        response = client.post(reverse("banking:accept", args=[self.txn.pk]), {"suggestion": self.txn.suggestions.get().pk})
        self.assertEqual(response.status_code, 403)
        self.txn.refresh_from_db()
        self.assertEqual(self.txn.status, Status.SUGGESTED)

    def test_open_redirects_are_ignored(self):
        response = self.client.post(
            reverse("banking:ignore", args=[self.txn.pk]), {"next": "https://evil.example.com/"}
        )
        self.assertRedirects(response, reverse("banking:transaction", args=[self.txn.pk]))


@override_settings(BANKING_AGGREGATOR_PROVIDER="banking.tests.fakes.FakeAggregator")
class ConsentFlowTests(ViewFixture, TestCase):
    def setUp(self):
        super().setUp()
        self.account.provider = BankAccount.Provider.AGGREGATOR
        self.account.save()

    def test_connect_and_return(self):
        response = self.client.post(reverse("banking:connect", args=[self.account.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith("https://bank.example.com/authorise"))
        state = self.client.session["banking_consent"]["state"]
        response = self.client.get(reverse("banking:consent_return", args=[self.account.pk]), {"state": state, "code": "ok"})
        self.assertRedirects(response, reverse("banking:accounts"))
        self.account.refresh_from_db()
        self.assertEqual(self.account.external_account_id, "acc-123")
        self.assertGreater(self.account.consent_expires_at, timezone.now() + timedelta(days=170))

    def test_return_with_the_wrong_state_is_refused(self):
        self.client.post(reverse("banking:connect", args=[self.account.pk]))
        response = self.client.get(reverse("banking:consent_return", args=[self.account.pk]), {"state": "forged", "code": "ok"})
        self.assertRedirects(response, reverse("banking:account_edit", args=[self.account.pk]))
        self.account.refresh_from_db()
        self.assertIsNone(self.account.consent_expires_at)

    def test_expiring_consent_is_flagged_on_the_bank_page(self):
        self.account.consent_expires_at = timezone.now() + timedelta(days=5)
        self.account.save()
        response = self.client.get(reverse("banking:home"))
        self.assertContains(response, "Renew access")

    @override_settings(BANKING_AGGREGATOR_PROVIDER="")
    def test_connect_without_an_aggregator_explains(self):
        response = self.client.post(reverse("banking:connect", args=[self.account.pk]), follow=True)
        self.assertContains(response, "aren&#x27;t available yet")
