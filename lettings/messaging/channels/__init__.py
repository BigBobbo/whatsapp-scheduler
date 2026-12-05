"""Delivery channels. Use ``get_channel(name)``; see ``base.py`` for the interface."""

from .base import Channel, ChannelError, NotAllowed, NotConfigured, PermanentFailure, TemporaryFailure
from .console import ConsoleChannel
from .email import EmailChannel
from .sms import SmsChannel
from .whatsapp import WhatsAppCloudChannel, customer_service_window_open

__all__ = [
    "Channel",
    "ChannelError",
    "ConsoleChannel",
    "EmailChannel",
    "NotAllowed",
    "NotConfigured",
    "PermanentFailure",
    "SmsChannel",
    "TemporaryFailure",
    "WhatsAppCloudChannel",
    "customer_service_window_open",
    "get_channel",
]


def get_channel(name: str) -> Channel:
    """The channel implementation for a ``Message.channel`` value."""
    if name == "whatsapp":
        return WhatsAppCloudChannel()
    if name == "email":
        return EmailChannel()
    if name == "sms":
        return SmsChannel()
    return ConsoleChannel()
