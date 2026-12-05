"""The channel interface and the errors channels raise.

A channel turns one ``messaging.models.Message`` into a real message:

    channel = get_channel(message.channel)
    message.recipient = channel.recipient_for(message)   # raises PermanentFailure if none
    provider_id = channel.send(message)                    # raises ChannelError on failure

``TemporaryFailure`` is worth retrying (network trouble, rate limits); ``PermanentFailure`` is
not (no opt-in, invalid number, template not approved). The sending service retries a failed
WhatsApp message once and then falls back to email.
"""


class ChannelError(Exception):
    retryable = False

    def __init__(self, message: str, *, code=None):
        super().__init__(message)
        self.code = code


class TemporaryFailure(ChannelError):
    retryable = True


class PermanentFailure(ChannelError):
    retryable = False


class NotConfigured(PermanentFailure):
    """The channel has no credentials/provider set up."""


class NotAllowed(PermanentFailure):
    """Policy says no: no opt-in, or free text outside WhatsApp's 24-hour window."""


class Channel:
    name = "base"
    label = "Base"

    def is_configured(self) -> bool:
        return True

    def recipient_for(self, message) -> str:
        """The address this message goes to (phone or email). Raise PermanentFailure if none."""
        raise NotImplementedError

    def send(self, message, *, now=None) -> str:
        """Send the message and return the provider's message id."""
        raise NotImplementedError
