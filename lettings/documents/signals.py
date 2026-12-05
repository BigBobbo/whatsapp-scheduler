"""Signals other apps can listen to.

``signature_request_completed`` is sent (after the database work is done) when the last party signs.
Keyword argument: ``signature_request``. For example, the tenancies app could activate the tenancy::

    from documents.signals import signature_request_completed

    @receiver(signature_request_completed)
    def on_signed(sender, signature_request, **kwargs):
        ...
"""

from django.dispatch import Signal

signature_request_completed = Signal()
