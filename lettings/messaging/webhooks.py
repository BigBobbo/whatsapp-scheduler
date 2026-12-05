"""WhatsApp Cloud API webhooks: signature checks and payload processing.

Configure in the Meta App Dashboard (WhatsApp > Configuration):
- Callback URL: ``<SITE_URL>/messages/webhooks/whatsapp/`` (``messaging:whatsapp_webhook``)
- Verify token: the value of ``WHATSAPP_WEBHOOK_VERIFY_TOKEN``
- Subscribe to the ``messages`` field (it carries delivery statuses and inbound messages).

Every POST is signed: ``X-Hub-Signature-256: sha256=<HMAC-SHA256 of the raw body with the app
secret>``. Meta retries deliveries, so processing is idempotent (inbound messages are keyed on
their WhatsApp id; statuses never move backwards).

Since 2026 WhatsApp may identify a user by a business-scoped user id (BSUID) and leave out the
phone number (e.g. people using usernames). Both are read, wherever they appear.
"""

import hashlib
import hmac
import logging
from datetime import UTC, datetime

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from . import services
from .phone import looks_like_phone, normalise_phone

logger = logging.getLogger("messaging")


def verify_signature(raw_body: bytes, header: str, app_secret: str) -> bool:
    """Check ``X-Hub-Signature-256`` against the raw request body (constant-time)."""
    if not app_secret or not header:
        return False
    scheme, _, signature = header.partition("=")
    if scheme.strip().lower() != "sha256" or not signature:
        return False
    expected = hmac.new(app_secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), signature.strip().lower().encode())


def sign(raw_body: bytes, app_secret: str) -> str:
    """The header value Meta would send (used in tests and for local debugging)."""
    return "sha256=" + hmac.new(app_secret.encode(), raw_body, hashlib.sha256).hexdigest()


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _list(value) -> list:
    return value if isinstance(value, list) else []


def parse_timestamp(value):
    try:
        return datetime.fromtimestamp(int(value), tz=UTC)
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def message_content(msg: dict) -> tuple[str, str, str]:
    """(type, readable body, button payload) for an inbound message object."""
    kind = str(msg.get("type") or "unknown")
    if kind == "text":
        return kind, str(_dict(msg.get("text")).get("body", "")), ""
    if kind == "button":  # quick-reply button on a template message
        button = _dict(msg.get("button"))
        return kind, str(button.get("text", "")), str(button.get("payload", ""))
    if kind == "interactive":  # reply button on a free-form interactive message
        interactive = _dict(msg.get("interactive"))
        reply = _dict(interactive.get("button_reply") or interactive.get("list_reply"))
        return kind, str(reply.get("title", "")), str(reply.get("id", ""))
    if kind in ("image", "video", "document", "audio", "sticker"):
        media = _dict(msg.get(kind))
        caption = media.get("caption") or media.get("filename") or ""
        return kind, f"[{kind}] {caption}".strip(), ""
    if kind == "location":
        location = _dict(msg.get("location"))
        return kind, f"[location] {location.get('name') or location.get('address') or ''}".strip(), ""
    if kind == "reaction":
        return kind, f"[reaction] {_dict(msg.get('reaction')).get('emoji', '')}".strip(), ""
    return kind, f"[{kind}]", ""


def _contact_for(contacts, raw_from, bsuid) -> dict:
    for contact in contacts:
        if not isinstance(contact, dict):
            continue
        if (raw_from and contact.get("wa_id") == raw_from) or (bsuid and contact.get("user_id") == bsuid):
            return contact
    first = contacts[0] if contacts else {}
    return first if isinstance(first, dict) else {}


def _process_message(msg: dict, contacts: list, now) -> bool:
    wa_message_id = str(msg.get("id") or "")
    if not wa_message_id:
        return False
    raw_from = str(msg.get("from") or "")
    bsuid = str(msg.get("from_user_id") or msg.get("user_id") or "")
    contact = _contact_for(contacts, raw_from, bsuid)
    raw_from = raw_from or str(contact.get("wa_id") or "")
    bsuid = bsuid or str(contact.get("user_id") or "")
    phone = normalise_phone(raw_from) if looks_like_phone(raw_from) else ""
    if raw_from and not phone and not bsuid:
        bsuid = raw_from  # "from" carried a BSUID instead of a phone number
    kind, body, payload = message_content(msg)
    services.record_inbound(
        wa_message_id=wa_message_id,
        from_phone=phone,
        bsuid=bsuid,
        profile_name=str(_dict(contact.get("profile")).get("name", "")),
        message_type=kind,
        body=body,
        button_payload=payload,
        context_provider_id=str(_dict(msg.get("context")).get("id") or ""),
        received_at=parse_timestamp(msg.get("timestamp")),
        now=now,
    )
    return True


def _process_status(status: dict, now) -> bool:
    provider_id = str(status.get("id") or "")
    state = str(status.get("status") or "").lower()
    if not provider_id or not state:
        return False
    recipient = str(status.get("recipient_id") or "")
    bsuid = str(status.get("recipient_user_id") or status.get("user_id") or "")
    if recipient and not bsuid and not looks_like_phone(recipient):
        bsuid = recipient
    message = services.apply_status_update(
        provider_id, state, at=parse_timestamp(status.get("timestamp")), errors=status.get("errors") or [],
        bsuid=bsuid, now=now,
    )
    return message is not None


def process_payload(payload, *, now=None) -> dict:
    """Apply a webhook payload. Never raises for bad items: they are logged and skipped."""
    now = now or timezone.now()
    counts = {"statuses": 0, "messages": 0, "ignored": 0}
    if not isinstance(payload, dict) or payload.get("object") != "whatsapp_business_account":
        counts["ignored"] += 1
        return counts
    our_number = str(settings.WHATSAPP.get("PHONE_NUMBER_ID") or "")
    for entry in _list(payload.get("entry")):
        for change in _list(_dict(entry).get("changes")):
            change = _dict(change)
            if change.get("field", "messages") != "messages":
                counts["ignored"] += 1
                continue
            value = _dict(change.get("value"))
            number_id = str(_dict(value.get("metadata")).get("phone_number_id") or "")
            if our_number and number_id and number_id != our_number:
                counts["ignored"] += 1  # another number on the same app
                continue
            contacts = [c for c in _list(value.get("contacts")) if isinstance(c, dict)]
            for status in _list(value.get("statuses")):
                try:
                    with transaction.atomic():
                        if isinstance(status, dict) and _process_status(status, now):
                            counts["statuses"] += 1
                except Exception:
                    logger.exception("Couldn't apply a WhatsApp status update")
            for msg in _list(value.get("messages")):
                try:
                    with transaction.atomic():
                        if isinstance(msg, dict) and _process_message(msg, contacts, now):
                            counts["messages"] += 1
                except Exception:
                    logger.exception("Couldn't store an inbound WhatsApp message")
    return counts
