"""WhatsApp channel using the official WhatsApp Business Platform (Cloud API).

    POST https://graph.facebook.com/<version>/<phone_number_id>/messages

Policy rules enforced here, so they hold however a message was created:

- Business-initiated messages need the tenant's opt-in (``Tenant.whatsapp_opt_in``). Replies to a
  tenant who just messaged us (``Message.in_reply_to``) don't.
- Outside the 24-hour customer-service window (opened by the tenant's last message to us) only a
  Meta-approved template can be sent: the message must use a ``MessageTemplate`` with a
  ``whatsapp_template_name``. Body values go in as {{1}}-style parameters and quick-reply buttons
  (e.g. "I've paid") carry fixed payloads (I_PAID) that come back through the webhook.
- Inside the window we send the same wording as free-form text (or interactive reply buttons),
  which is free, whereas utility templates are charged even inside the window since 1 Oct 2026.

Development: with a blank ``WHATSAPP["ACCESS_TOKEN"]`` nothing is sent. The request that would
have been made is logged and a fake ``dev-wamid-...`` id is returned, so the rest of the app
behaves as if the message went out.

Never replace this with WhatsApp Web automation (Selenium, whatsapp-web.js, Baileys): that breaches
WhatsApp's terms and gets the number banned.
"""

import json
import logging
import uuid
from datetime import timedelta

import requests
from django.conf import settings
from django.utils import timezone

from ..models import QUICK_REPLIES, Channel as ChannelName, InboundMessage
from ..phone import normalise_phone, whatsapp_id
from ..rendering import single_line
from .base import Channel, NotAllowed, NotConfigured, PermanentFailure, TemporaryFailure

logger = logging.getLogger("messaging")

GRAPH_URL = "https://graph.facebook.com/{version}/{phone_number_id}/messages"
TIMEOUT_SECONDS = 10
CUSTOMER_SERVICE_WINDOW = timedelta(hours=24)
TEXT_LIMIT = 4096
INTERACTIVE_BODY_LIMIT = 1024
# Graph/Cloud API error codes that are worth retrying (throttling and temporary outages).
RETRYABLE_CODES = {1, 2, 4, 80007, 130429, 131000, 131016, 131048, 131056, 133004}


def customer_service_window_open(tenant, now=None) -> bool:
    """True if the tenant messaged us on WhatsApp in the last 24 hours."""
    now = now or timezone.now()
    return InboundMessage.objects.filter(
        tenant=tenant, channel=ChannelName.WHATSAPP, received_at__gt=now - CUSTOMER_SERVICE_WINDOW
    ).exists()


def _param(value) -> str:
    # Template parameters can't contain newlines, tabs or long runs of spaces, or be empty.
    return single_line(value) or "-"


class WhatsAppCloudChannel(Channel):
    name = "whatsapp"
    label = "WhatsApp"

    def __init__(self, config=None):
        self.config = config if config is not None else settings.WHATSAPP

    @property
    def dev_mode(self) -> bool:
        return not self.config.get("ACCESS_TOKEN")

    def is_configured(self) -> bool:
        return bool(self.config.get("ACCESS_TOKEN") and self.config.get("PHONE_NUMBER_ID"))

    def recipient_for(self, message) -> str:
        if message.in_reply_to_id and message.in_reply_to.from_phone:
            phone = message.in_reply_to.from_phone
        else:
            phone = message.tenant.phone
        e164 = normalise_phone(phone)
        if not e164:
            raise PermanentFailure("There's no valid mobile number for WhatsApp.")
        return e164

    # --- Building requests --------------------------------------------------------------------

    def window_open(self, message, now) -> bool:
        if message.in_reply_to_id and message.in_reply_to.received_at > now - CUSTOMER_SERVICE_WINDOW:
            return True
        return customer_service_window_open(message.tenant, now)

    def build_payload(self, message, *, now=None) -> dict:
        now = now or timezone.now()
        tenant = message.tenant
        is_reply = message.in_reply_to_id is not None
        if not is_reply and not tenant.whatsapp_opt_in:
            raise NotAllowed(f"{tenant.first_name} hasn't opted in to WhatsApp messages.")
        to = whatsapp_id(message.recipient or self.recipient_for(message))
        base = {"messaging_product": "whatsapp", "recipient_type": "individual", "to": to}
        template = message.template if message.template_id else None

        if self.window_open(message, now):
            buttons = template.button_payloads()[:3] if template else []
            if buttons and len(message.body) <= INTERACTIVE_BODY_LIMIT:
                return base | {
                    "type": "interactive",
                    "interactive": {
                        "type": "button",
                        "body": {"text": message.body},
                        "action": {
                            "buttons": [
                                {"type": "reply", "reply": {"id": p, "title": QUICK_REPLIES.get(p, p)[:20]}}
                                for p in buttons
                            ]
                        },
                    },
                }
            if len(message.body) > TEXT_LIMIT:
                raise PermanentFailure(f"The message is too long for WhatsApp ({TEXT_LIMIT} characters at most).")
            return base | {"type": "text", "text": {"preview_url": "http" in message.body, "body": message.body}}

        if template and template.has_whatsapp_template:
            components = []
            parameters = [
                {"type": "text", "text": _param(message.context.get(name, ""))} for name in template.parameter_names()
            ]
            if parameters:
                components.append({"type": "body", "parameters": parameters})
            for index, payload in enumerate(template.button_payloads()):
                components.append(
                    {
                        "type": "button",
                        "sub_type": "quick_reply",
                        "index": str(index),
                        "parameters": [{"type": "payload", "payload": payload}],
                    }
                )
            body = {"name": template.whatsapp_template_name, "language": {"code": template.whatsapp_language}}
            if components:
                body["components"] = components
            return base | {"type": "template", "template": body}

        raise NotAllowed(
            "WhatsApp only allows free text within 24 hours of the tenant's last message, "
            "and this wording isn't an approved WhatsApp template."
        )

    # --- Sending ------------------------------------------------------------------------------

    def send(self, message, *, now=None) -> str:
        payload = self.build_payload(message, now=now)
        if self.dev_mode:
            logger.info(
                "WhatsApp isn't connected (no access token), so this was logged instead of sent:\n%s",
                json.dumps(payload, indent=2, ensure_ascii=False),
            )
            return f"dev-wamid-{uuid.uuid4().hex[:20]}"
        if not self.config.get("PHONE_NUMBER_ID"):
            raise NotConfigured("WhatsApp has an access token but no phone number id.")
        return self._post(payload)

    def _post(self, payload: dict) -> str:
        url = GRAPH_URL.format(
            version=self.config.get("GRAPH_API_VERSION") or "v23.0",
            phone_number_id=self.config["PHONE_NUMBER_ID"],
        )
        try:
            response = requests.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {self.config['ACCESS_TOKEN']}"},
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise TemporaryFailure(f"Couldn't reach WhatsApp ({exc.__class__.__name__}).") from exc
        try:
            data = response.json()
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            data = {}
        if response.status_code >= 400 or "error" in data:
            error = data.get("error") or {}
            code = error.get("code")
            details = (error.get("error_data") or {}).get("details") or error.get("message") or ""
            retryable = response.status_code >= 500 or response.status_code == 429 or code in RETRYABLE_CODES
            text = f"WhatsApp error {code or response.status_code}" + (f": {details}" if details else "")
            raise (TemporaryFailure if retryable else PermanentFailure)(text, code=code)
        try:
            return str(data["messages"][0]["id"])
        except (KeyError, IndexError, TypeError) as exc:
            raise PermanentFailure("WhatsApp accepted the request but didn't return a message id.") from exc
