"""Enable Banking provider: JWT signing, consent flow, transaction mapping and sync (HTTP mocked)."""

from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from banking import services
from banking.models import BankAccount, BankTransaction
from banking.providers import ConsentRequired, ProviderError
from banking.providers.enable_banking import EnableBankingProvider, to_parsed_transaction
from core.testing import make_landlord, make_tenancy

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PEM = KEY.private_bytes(
    serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
).decode()
APP_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
SETTINGS = {"APPLICATION_ID": APP_ID, "PRIVATE_KEY": PEM, "PRIVATE_KEY_PATH": ""}

BANKS = {"aspsps": [
    {"name": "Bank of Ireland", "country": "IE", "maximum_consent_validity": 15552000, "auth_methods": [{"psu_type": "personal"}]},
    {"name": "Bank of Ireland Business", "country": "IE", "maximum_consent_validity": 7776000, "auth_methods": [{"psu_type": "business"}]},
    {"name": "AIB", "country": "IE"},
]}


class FakeResponse:
    def __init__(self, status, data):
        self.status_code = status
        self._data = data
        self.content = b"x" if data is not None else b""
        self.text = str(data)

    def json(self):
        return self._data


class FakeHTTP:
    """Records requests; replies from a {(method, path_prefix): [responses...]} script."""

    def __init__(self, script):
        self.script = {k: list(v) for k, v in script.items()}
        self.calls = []

    def request(self, method, url, json=None, params=None, headers=None, timeout=None):
        path = url.replace("https://api.enablebanking.com", "")
        self.calls.append({"method": method, "path": path, "json": json, "params": dict(params or {}), "headers": headers})
        for (m, prefix), responses in self.script.items():
            if m == method and path.startswith(prefix) and responses:
                status, data = responses.pop(0) if len(responses) > 1 else responses[0]
                return FakeResponse(status, data)
        raise AssertionError(f"Unexpected request {method} {path}")


def credit(tid, amount, text, day="2026-12-02", **extra):
    return {"transaction_id": tid, "credit_debit_indicator": "CRDT", "status": "BOOK", "booking_date": day,
            "transaction_amount": {"currency": "EUR", "amount": amount}, "remittance_information": [text], **extra}


@override_settings(ENABLE_BANKING=SETTINGS)
class EnableBankingProviderTests(TestCase):
    def setUp(self):
        _, self.org = make_landlord()
        self.account = BankAccount.objects.create(
            organisation=self.org, name="BOI rent", bank="boi", provider="aggregator", iban_last4="5678"
        )

    def provider(self, script):
        self.http = FakeHTTP(script)
        return EnableBankingProvider(session=self.http)

    def test_requests_carry_a_valid_rs256_jwt(self):
        p = self.provider({("GET", "/aspsps"): [(200, BANKS)]})
        p.list_banks("IE")
        token = self.http.calls[0]["headers"]["Authorization"].split(" ", 1)[1]
        self.assertEqual(jwt.get_unverified_header(token)["kid"], APP_ID)
        claims = jwt.decode(token, KEY.public_key(), algorithms=["RS256"], audience="api.enablebanking.com")
        self.assertEqual(claims["iss"], "enablebanking.com")
        self.assertLessEqual(claims["exp"] - claims["iat"], 86400)

    def test_not_configured_without_key(self):
        with override_settings(ENABLE_BANKING={"APPLICATION_ID": "", "PRIVATE_KEY": "", "PRIVATE_KEY_PATH": ""}):
            self.assertFalse(EnableBankingProvider().is_configured())

    def test_start_consent_picks_personal_boi_and_caps_validity(self):
        p = self.provider({("GET", "/aspsps"): [(200, BANKS)], ("POST", "/auth"): [(200, {"url": "https://bank.example/auth"})]})
        url = p.start_consent(self.account, "https://app.example/bank/accounts/1/connected/", state="s1")
        self.assertEqual(url, "https://bank.example/auth")
        body = self.http.calls[1]["json"]
        self.assertEqual(body["aspsp"], {"name": "Bank of Ireland", "country": "IE"})
        self.assertEqual((body["psu_type"], body["state"]), ("personal", "s1"))
        valid_until = timezone.datetime.fromisoformat(body["access"]["valid_until"])
        self.assertLessEqual(valid_until - timezone.now(), timedelta(days=180, minutes=1))

    def test_business_account_uses_business_bank(self):
        self.account.account_type = "business"
        p = self.provider({("GET", "/aspsps"): [(200, BANKS)], ("POST", "/auth"): [(200, {"url": "https://bank.example/a"})]})
        p.start_consent(self.account, "https://app.example/r/", state="s")
        self.assertEqual(self.http.calls[1]["json"]["aspsp"]["name"], "Bank of Ireland Business")
        self.assertEqual(self.http.calls[0]["params"]["psu_type"], "business")

    def test_complete_consent_matches_iban_last4(self):
        session = {"session_id": "sess-1", "access": {"valid_until": "2027-06-01T00:00:00Z"}, "accounts": [
            {"uid": "acc-other", "account_id": {"iban": "IE00BOFI90000011111111"}},
            {"uid": "acc-rent", "account_id": {"iban": "IE00BOFI90000012345678"}},
        ]}
        p = self.provider({("POST", "/sessions"): [(200, session)]})
        p.complete_consent(self.account, {"code": "abc", "state": "s"})
        self.assertEqual((self.account.external_account_id, self.account.external_session_id), ("acc-rent", "sess-1"))
        self.assertEqual(self.account.consent_expires_at.date(), date(2027, 6, 1))

    def test_complete_consent_needs_last4_when_several_accounts(self):
        self.account.iban_last4 = ""
        session = {"session_id": "s", "accounts": [{"uid": "a"}, {"uid": "b"}]}
        p = self.provider({("POST", "/sessions"): [(200, session)]})
        with self.assertRaises(ProviderError):
            p.complete_consent(self.account, {"code": "abc"})

    def test_bank_refusal_is_reported(self):
        with self.assertRaises(ProviderError):
            self.provider({}).complete_consent(self.account, {"error": "access_denied"})

    def test_fetch_pages_and_keeps_credits_only(self):
        self.account.external_account_id = "acc-rent"
        page1 = {"transactions": [credit("t1", "650.00", "RK7M3QX AOIFE BYRNE"),
                                  {**credit("t2", "40.00", "TESCO"), "credit_debit_indicator": "DBIT"}],
                 "continuation_key": "next"}
        page2 = {"transactions": [credit("t3", "700.00", "RENT", debtor={"name": "J MURPHY"}),
                                  {**credit("t4", "5.00", "PENDING"), "status": "PDNG"}]}
        p = self.provider({("GET", "/accounts/acc-rent/transactions"): [(200, page1), (200, page2)]})
        out = p.fetch_transactions(self.account, date(2026, 11, 1))
        self.assertEqual([t.external_id for t in out], ["t1", "t3"])
        self.assertEqual(self.http.calls[0]["params"], {"transaction_status": "BOOK", "date_from": "2026-11-01"})
        self.assertEqual(self.http.calls[1]["params"]["continuation_key"], "next")
        self.assertEqual(out[1].counterparty_name, "J MURPHY")
        self.assertIn("J MURPHY", out[1].narrative)

    def test_expired_session_requires_reconnect(self):
        self.account.external_account_id = "acc-rent"
        p = self.provider({("GET", "/accounts/"): [(401, {"error": "EXPIRED_SESSION", "message": "expired"})]})
        with self.assertRaises(ConsentRequired):
            p.fetch_transactions(self.account, None)

    def test_mapping_without_transaction_id_is_stable(self):
        item = {"credit_debit_indicator": "CRDT", "booking_date": "2026-12-01", "transaction_amount": {"amount": "650", "currency": "EUR"},
                "remittance_information": ["RK7M3QX"]}
        self.assertEqual(to_parsed_transaction(item).external_id, to_parsed_transaction(dict(item)).external_id)
        self.assertEqual(to_parsed_transaction(item).amount, Decimal("650"))


@override_settings(ENABLE_BANKING=SETTINGS, BANKING_AGGREGATOR_PROVIDER="banking.providers.enable_banking.EnableBankingProvider")
class EnableBankingSyncTests(TestCase):
    def test_sync_imports_and_matches_rent_by_reference(self):
        _, org = make_landlord()
        tenancy = make_tenancy(org, tenants=1, rent=Decimal("650.00"), start=date(2026, 9, 1))
        member = tenancy.members.get()
        account = BankAccount.objects.create(
            organisation=org, name="BOI rent", bank="boi", provider="aggregator",
            external_account_id="acc-rent", consent_expires_at=timezone.now() + timedelta(days=100),
        )
        page = {"transactions": [credit("t1", "650.00", f"SEPA CREDIT {member.payment_reference} T1 TEST", day="2026-09-01")]}
        http = FakeHTTP({("GET", "/accounts/acc-rent/transactions"): [(200, page)]})
        with mock.patch("banking.providers.enable_banking.requests.Session", return_value=http):
            result = services.sync_account(account)
        self.assertEqual(result.status, "synced")
        txn = BankTransaction.objects.get(account=account)
        self.assertEqual(txn.status, BankTransaction.Status.MATCHED)
        self.assertEqual(txn.payment.member, member)


@override_settings(ENABLE_BANKING=SETTINGS, BANKING_AGGREGATOR_PROVIDER="banking.providers.enable_banking.EnableBankingProvider")
class DisconnectViewTests(TestCase):
    def test_disconnect_closes_session_and_clears_ids(self):
        user, org = make_landlord()
        account = BankAccount.objects.create(
            organisation=org, name="BOI", bank="boi", provider="aggregator", external_account_id="a",
            external_session_id="sess-1", consent_expires_at=timezone.now() + timedelta(days=10),
        )
        http = FakeHTTP({("DELETE", "/sessions/sess-1"): [(200, None)]})
        self.client.force_login(user)
        with mock.patch("banking.providers.enable_banking.requests.Session", return_value=http):
            self.client.post(reverse("banking:disconnect", args=[account.pk]))
        account.refresh_from_db()
        self.assertEqual((account.external_account_id, account.external_session_id, account.consent_expires_at), ("", "", None))
        self.assertEqual(http.calls[0]["method"], "DELETE")
