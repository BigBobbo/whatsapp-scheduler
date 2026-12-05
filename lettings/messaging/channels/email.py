"""Email channel: the free channel and the record of what was sent.

Uses Django's mail framework (``EmailMessage``, the class ``send_mail`` wraps) so it works with
whatever ``EMAIL_BACKEND`` is configured. The From name is the landlord's business; replies go to
the business contact email when one is set.
"""

import smtplib
from email.utils import formataddr, parseaddr

from django.conf import settings
from django.core.mail import DNS_NAME, EmailMessage, make_msgid

from ..rendering import single_line
from .base import Channel, PermanentFailure, TemporaryFailure


class EmailChannel(Channel):
    name = "email"
    label = "Email"

    def recipient_for(self, message) -> str:
        address = (message.tenant.email or "").strip()
        if not address:
            raise PermanentFailure("There's no email address for this tenant.")
        return address

    def send(self, message, *, now=None) -> str:
        organisation = message.organisation
        address = message.recipient or self.recipient_for(message)
        subject = single_line(message.subject) or f"A message from {organisation.name}"
        _, from_address = parseaddr(settings.DEFAULT_FROM_EMAIL)
        from_email = formataddr((organisation.name, from_address)) if from_address else settings.DEFAULT_FROM_EMAIL
        message_id = make_msgid(domain=DNS_NAME)
        email = EmailMessage(
            subject=subject,
            body=message.body,
            from_email=from_email,
            to=[address],
            reply_to=[organisation.contact_email] if organisation.contact_email else None,
            headers={"Message-ID": message_id, "Auto-Submitted": "auto-generated"},
        )
        try:
            sent = email.send()
        except smtplib.SMTPRecipientsRefused as exc:
            raise PermanentFailure(f"The mail server refused {address}: {exc}") from exc
        except (smtplib.SMTPException, OSError) as exc:
            raise TemporaryFailure(f"Couldn't send the email: {exc}") from exc
        if not sent:
            raise TemporaryFailure("The mail server didn't accept the email.")
        return message_id.strip("<>")
