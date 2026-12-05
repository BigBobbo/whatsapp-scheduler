"""Console channel: logs messages instead of sending them (development and tests)."""

import logging
import uuid

from .base import Channel

logger = logging.getLogger("messaging")


class ConsoleChannel(Channel):
    name = "console"
    label = "Console"

    def recipient_for(self, message) -> str:
        tenant = message.tenant
        return message.recipient or tenant.email or tenant.phone or f"tenant {tenant.pk}"

    def send(self, message, *, now=None) -> str:
        provider_id = f"console-{uuid.uuid4().hex[:20]}"
        logger.info(
            "[console] message %s to %s (%s)\n%s%s",
            message.pk,
            message.tenant,
            message.recipient,
            f"Subject: {message.subject}\n" if message.subject else "",
            message.body,
        )
        return provider_id
