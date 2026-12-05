"""SMS channel: an optional fallback. Off unless a provider is configured.

SMS costs roughly 3-5 times a WhatsApp utility message, so Lettings only uses it for tenants
whose preferred channel is SMS, and only when this is configured in settings::

    SMS = {
        "PROVIDER": "twilio",            # the only provider built in so far
        "ACCOUNT_SID": "AC...",
        "AUTH_TOKEN": "...",
        "FROM": "LeeCorrib",             # registered alphanumeric sender ID (max 11 chars) or +353...
    }

Ireland: alphanumeric sender IDs (a name instead of a number) must be registered with ComReg's
SMS Sender ID Registry before use. Irish networks block, or flag as likely scams, texts from
unregistered sender IDs. Register the ID (through your SMS provider or at comreg.ie) first.

Other providers (Vonage, Bird, ...) can be added by subclassing ``SmsChannel`` and overriding
``_post``. Rent and bin reminders are service messages under Irish ePrivacy rules; never add
marketing to them.
"""

import requests
from django.conf import settings

from ..phone import normalise_phone
from .base import Channel, NotConfigured, PermanentFailure, TemporaryFailure

TWILIO_URL = "https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"


class SmsChannel(Channel):
    name = "sms"
    label = "SMS"

    def __init__(self, config=None):
        self.config = config if config is not None else getattr(settings, "SMS", {}) or {}

    def is_configured(self) -> bool:
        cfg = self.config
        return (
            cfg.get("PROVIDER", "").lower() == "twilio"
            and bool(cfg.get("ACCOUNT_SID") and cfg.get("AUTH_TOKEN") and cfg.get("FROM"))
        )

    def recipient_for(self, message) -> str:
        phone = normalise_phone(message.tenant.phone)
        if not phone:
            raise PermanentFailure("There's no valid mobile number for this tenant.")
        return phone

    def send(self, message, *, now=None) -> str:
        if not self.is_configured():
            raise NotConfigured("SMS isn't set up. Add an SMS provider in settings to use it.")
        to = message.recipient or self.recipient_for(message)
        return self._post(to, message.body)

    def _post(self, to: str, body: str) -> str:
        cfg = self.config
        try:
            response = requests.post(
                TWILIO_URL.format(sid=cfg["ACCOUNT_SID"]),
                data={"To": to, "From": cfg["FROM"], "Body": body},
                auth=(cfg["ACCOUNT_SID"], cfg["AUTH_TOKEN"]),
                timeout=10,
            )
        except requests.RequestException as exc:
            raise TemporaryFailure(f"Couldn't reach the SMS provider: {exc}") from exc
        try:
            data = response.json()
        except ValueError:
            data = {}
        if response.status_code >= 500 or response.status_code == 429:
            raise TemporaryFailure(f"SMS provider error (HTTP {response.status_code}).")
        if response.status_code >= 400:
            raise PermanentFailure(f"SMS provider refused the message: {data.get('message', response.status_code)}")
        if not data.get("sid"):
            raise TemporaryFailure("The SMS provider didn't return a message id.")
        return data["sid"]
