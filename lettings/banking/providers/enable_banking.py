"""Enable Banking (https://enablebanking.com): read-only bank feeds, including Bank of Ireland.

Enable Banking is a licensed account-information provider (Enable Banking Oy, supervised by the
Finnish FIN-FSA) that lets unlicensed apps read bank accounts under its licence; the landlord sees
Enable Banking's terms when they authorise access at their bank.

Cost: the API is free in "restricted" mode, which only lets you read accounts you have linked
yourself and is for evaluation or a private individual's personal use (Enable Banking terms,
9 Jan 2026). Serving other landlords needs a paid production contract (volume-based pricing with
a monthly minimum; ask Enable Banking for a quote). The code is the same either way.

Setup:
1. Sign in at https://enablebanking.com/sign-in/ and register an application in the Control
   Panel (Sandbox first, then Production). Whitelist the redirect URL
   ``{SITE_URL}/bank/accounts/<id>/connected/`` pattern your installation uses, e.g.
   ``https://lettings.example.ie/bank/accounts/1/connected/`` (one entry per bank account, or
   ask Enable Banking about a pattern). Your browser downloads ``<application id>.pem``.
2. Set ``ENABLE_BANKING_APPLICATION_ID`` and either ``ENABLE_BANKING_PRIVATE_KEY_PATH`` (path to
   the .pem) or ``ENABLE_BANKING_PRIVATE_KEY`` (its contents). Keep the key out of git.
3. Check the bank names: ``python manage.py banking_aspsps --country IE``.
4. In the app: Bank > Accounts > edit the account > "Open banking connection" > Connect.

API flow (https://enablebanking.com/docs/api/reference/): every request carries a short-lived
RS256 JWT signed with the application's private key (``kid`` = application id). ``POST /auth``
returns the bank's authorisation URL; the bank redirects back with ``code`` and ``state``;
``POST /sessions`` turns the code into a session listing the authorised accounts (each has a
``uid``); ``GET /accounts/{uid}/transactions`` pages through transactions with
``continuation_key``. Requests without the landlord present count towards the bank's limit of 4
refreshes a day, which ``services.sync_account`` enforces.

Bank of Ireland specifics (research, Dec 2026): transactions carry no payer IBAN or payer name,
only a free-text narrative, so matching relies on the tenant's payment reference appearing in it.
Business On Line users need their administrator to allow open banking first. Consent lasts at
most 180 days.
"""

import hashlib
import logging
import time
from datetime import date, datetime, timedelta
from datetime import timezone as dt_timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

import jwt
import requests
from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from ..parsers import ParsedTransaction
from .base import BankDataProvider, ConsentRequired, ProviderError, ProviderNotConfigured

logger = logging.getLogger(__name__)

API_BASE = "https://api.enablebanking.com"
TIMEOUT = 30
MAX_CONSENT_DAYS = 180
MAX_PAGES = 50
# Names to look for in Enable Banking's bank list, per BankAccount.bank value.
BANK_NAME_HINTS = {
    "boi": ["bank of ireland"],
    "aib": ["aib", "allied irish"],
    "ptsb": ["ptsb", "permanent tsb"],
    "revolut": ["revolut"],
}
SESSION_ERRORS = {"EXPIRED_SESSION", "CLOSED_SESSION", "REVOKED_SESSION", "SESSION_DOES_NOT_EXIST", "ACCESS_DENIED"}


def _setting(name, default=""):
    return getattr(settings, "ENABLE_BANKING", {}).get(name, default)


class EnableBankingProvider(BankDataProvider):
    code = "enable_banking"
    label = "Enable Banking"
    needs_consent = True

    def __init__(self, application_id=None, private_key=None, api_base=None, session=None):
        self.application_id = application_id if application_id is not None else _setting("APPLICATION_ID")
        self._private_key = private_key
        self.api_base = (api_base or _setting("API_BASE") or API_BASE).rstrip("/")
        self.http = session or requests.Session()

    # -- configuration and auth -------------------------------------------------------------

    def private_key(self):
        if self._private_key:
            return self._private_key
        inline = _setting("PRIVATE_KEY")
        if inline:
            self._private_key = inline.replace("\\n", "\n")
            return self._private_key
        path = _setting("PRIVATE_KEY_PATH")
        if path and Path(path).is_file():
            self._private_key = Path(path).read_text()
            return self._private_key
        return ""

    def is_configured(self):
        return bool(self.application_id and self.private_key())

    def _token(self):
        now = int(time.time())
        body = {"iss": "enablebanking.com", "aud": "api.enablebanking.com", "iat": now, "exp": now + 3600}
        return jwt.encode(body, self.private_key(), algorithm="RS256", headers={"kid": self.application_id})

    def _request(self, method, path, *, json=None, params=None):
        if not self.is_configured():
            raise ProviderNotConfigured("Enable Banking isn't set up on this installation yet.")
        try:
            response = self.http.request(
                method,
                f"{self.api_base}{path}",
                json=json,
                params=params,
                headers={"Authorization": f"Bearer {self._token()}", "Accept": "application/json"},
                timeout=TIMEOUT,
            )
        except requests.RequestException as exc:
            logger.warning("Enable Banking request failed: %s", exc)
            raise ProviderError("We couldn't reach the bank connection service. Try again in a few minutes.") from exc
        if response.status_code >= 400:
            try:
                data = response.json()
            except ValueError:
                data = {}
            error = str(data.get("error") or data.get("code") or "")
            detail = str(data.get("message") or data.get("detail") or response.text[:200])
            logger.warning("Enable Banking %s %s -> %s %s %s", method, path, response.status_code, error, detail)
            if error in SESSION_ERRORS or (response.status_code in (401, 403) and path.startswith("/accounts")):
                raise ConsentRequired("The bank needs you to reconnect this account (access expired or was withdrawn).")
            if response.status_code == 429:
                raise ProviderError("The bank has limited how often we can check. We'll try again later.")
            raise ProviderError(f"The bank connection service returned an error ({response.status_code}). {detail}".strip())
        return response.json() if response.content else {}

    # -- banks ------------------------------------------------------------------------------

    def list_banks(self, country="IE", psu_type=None):
        params = {"country": country}
        if psu_type:
            params["psu_type"] = psu_type
        return self._request("GET", "/aspsps", params=params).get("aspsps", [])

    def find_bank(self, account):
        """The Enable Banking bank entry for this account (by bank and personal/business)."""
        hints = BANK_NAME_HINTS.get(account.bank)
        if not hints:
            raise ProviderError("Choose your bank on the account first (Bank of Ireland, AIB, PTSB or Revolut).")
        psu_type = account.account_type
        banks = [b for b in self.list_banks("IE", psu_type) if any(h in b.get("name", "").lower() for h in hints)]
        if not banks:
            raise ProviderError(f"Enable Banking doesn't list {account.get_bank_display()} for {psu_type} accounts.")
        if psu_type == "business":
            banks.sort(key=lambda b: 0 if "business" in b.get("name", "").lower() else 1)
        else:
            banks.sort(key=lambda b: 1 if "business" in b.get("name", "").lower() else 0)
        return banks[0]

    # -- consent ----------------------------------------------------------------------------

    def start_consent(self, account, redirect_url, state=""):
        bank = self.find_bank(account)
        days = MAX_CONSENT_DAYS
        max_seconds = bank.get("maximum_consent_validity")
        if max_seconds:
            days = min(days, int(max_seconds) // 86400)
        valid_until = datetime.now(dt_timezone.utc) + timedelta(days=max(days, 1))
        body = {
            "access": {"valid_until": valid_until.isoformat()},
            "aspsp": {"name": bank["name"], "country": bank.get("country", "IE")},
            "state": state,
            "redirect_url": redirect_url,
            "psu_type": account.account_type,
        }
        data = self._request("POST", "/auth", json=body)
        url = data.get("url", "")
        if not url:
            raise ProviderError("The bank connection service didn't return a link to your bank.")
        return url

    def complete_consent(self, account, params):
        if params.get("error"):
            raise ProviderError(f"The bank didn't give access ({params.get('error_description') or params['error']}).")
        code = params.get("code")
        if not code:
            raise ProviderError("The bank didn't send back an authorisation code. Please connect again.")
        session = self._request("POST", "/sessions", json={"code": code})
        accounts = session.get("accounts") or []
        chosen = self._pick_account(account, accounts)
        account.external_account_id = chosen.get("uid", "")
        account.external_session_id = session.get("session_id", "")
        valid_until = (session.get("access") or {}).get("valid_until")
        expiry = parse_datetime(valid_until) if valid_until else None
        if expiry is not None and timezone.is_naive(expiry):
            expiry = timezone.make_aware(expiry, dt_timezone.utc)
        account.consent_expires_at = expiry or timezone.now() + timedelta(days=90)
        if not account.external_account_id:
            raise ProviderError("The bank didn't share an account we can read. Please connect again.")

    @staticmethod
    def _pick_account(account, accounts):
        if not accounts:
            raise ProviderError("No accounts were shared at the bank. Please connect again and tick the rent account.")
        last4 = (account.iban_last4 or "").upper()
        if last4:
            matches = [a for a in accounts if str((a.get("account_id") or {}).get("iban", "")).upper().endswith(last4)]
            if len(matches) == 1:
                return matches[0]
            if not matches:
                raise ProviderError(f"None of the shared accounts ends in {last4}. Check the IBAN digits on this account.")
        if len(accounts) == 1:
            return accounts[0]
        raise ProviderError(
            "You shared several accounts. Add the last 4 characters of the rent account's IBAN to this account, "
            "then connect again."
        )

    def consent_expiry(self, account):
        return account.consent_expires_at

    def disconnect(self, account):
        """End the session at Enable Banking (best effort) and forget the identifiers."""
        if account.external_session_id:
            try:
                self._request("DELETE", f"/sessions/{account.external_session_id}")
            except ProviderError as exc:
                logger.info("Couldn't close Enable Banking session for account %s: %s", account.pk, exc)
        account.external_account_id = ""
        account.external_session_id = ""
        account.consent_expires_at = None

    # -- transactions -----------------------------------------------------------------------

    def fetch_transactions(self, account, since):
        if not account.external_account_id:
            raise ConsentRequired("Connect this account to your bank first.")
        params = {"transaction_status": "BOOK"}
        if since:
            params["date_from"] = since.isoformat()
        out = []
        for _ in range(MAX_PAGES):
            data = self._request("GET", f"/accounts/{account.external_account_id}/transactions", params=params)
            for item in data.get("transactions") or []:
                parsed = to_parsed_transaction(item)
                if parsed is not None:
                    out.append(parsed)
            key = data.get("continuation_key")
            if not key:
                break
            params = {**params, "continuation_key": key}
        return out


def _amount(value):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError):
        return None


def _date(value):
    if isinstance(value, date):
        return value
    return parse_date(str(value)) if value else None


def to_parsed_transaction(item):
    """Map an Enable Banking transaction to a credit, or None (debits, pending, malformed).

    Only money in is returned; debits describe other people and are dropped here (GDPR)."""
    if str(item.get("credit_debit_indicator", "")).upper() != "CRDT":
        return None
    if str(item.get("status", "BOOK")).upper() not in ("BOOK", ""):
        return None
    money = item.get("transaction_amount") or {}
    amount = _amount(money.get("amount"))
    if amount is None:
        return None
    amount = abs(amount)
    booking = _date(item.get("booking_date")) or _date(item.get("value_date")) or _date(item.get("transaction_date"))
    if amount <= 0 or booking is None:
        return None
    remittance = [str(x) for x in (item.get("remittance_information") or []) if x]
    debtor = (item.get("debtor") or {}).get("name") or ""
    narrative_parts = remittance or [str(item.get("note") or "")]
    if debtor and debtor not in " ".join(narrative_parts):
        narrative_parts = [debtor, *narrative_parts]
    narrative = " ".join(p for p in narrative_parts if p).strip() or "Credit"
    external_id = item.get("transaction_id") or item.get("entry_reference") or ""
    if not external_id:
        raw = f"{booking}|{amount}|{narrative}|{(item.get('balance_after_transaction') or {}).get('amount', '')}"
        external_id = "h:" + hashlib.sha256(raw.encode()).hexdigest()[:32]
    balance = _amount((item.get("balance_after_transaction") or {}).get("amount"))
    return ParsedTransaction(
        booking_date=booking,
        value_date=_date(item.get("value_date")),
        amount=amount,
        currency=str(money.get("currency") or "EUR"),
        narrative=narrative[:500],
        counterparty_name=str(debtor)[:140],
        reference_text=str(item.get("reference_number") or "")[:140],
        external_id=str(external_id)[:200],
        balance_after=balance,
    )
