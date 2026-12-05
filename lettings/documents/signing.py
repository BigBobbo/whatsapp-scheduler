"""Simple electronic signatures with an audit trail.

Flow
----
1. ``create_signature_request(tenancy=..., document=..., ...)``: one party per tenant on the tenancy,
   plus the landlord (and guarantors if asked). With ``send=True`` it is sent straight away.
2. ``send_request(sig)``: the stored file's SHA-256 fingerprint is recorded and each party with an
   email address gets a private link (``/documents/sign/<token>/``). Links can also be copied.
3. ``sign(party, typed_name=..., consent=True, ip_address=..., user_agent=...)``: the signer ticks
   the consent box and types their full name, which must match the party's name (case, accents and
   spacing are ignored). Signing is refused if the stored file no longer matches the fingerprint.
   Evidence kept: time, typed name, IP address (and any X-Forwarded-For chain), browser, the
   consent wording and the fingerprint signed.
4. When every party has signed: the request is completed, a signing certificate (PDF) is stored
   with the tenancy's documents, ``tenancy.signed_on`` is set, the signed document is shared with
   the tenancy's tenants, everyone is emailed (certificate attached) and
   ``documents.signals.signature_request_completed`` is sent.

This is a "simple electronic signature" in the sense of the eIDAS Regulation (EU) No 910/2014. The
evidence above is what gives it weight. A qualified trust service provider could be integrated
later in ``send_request`` / ``sign``.
"""

import ipaddress
import logging
import unicodedata

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.mail import EmailMessage
from django.db import transaction
from django.db.models import F
from django.template.loader import render_to_string
from django.utils import timezone

from accounts.models import Membership, User
from tenancies.models import Tenancy

from . import services
from .models import Document, SignatureParty, SignatureRequest
from .pdf import render_pdf
from .signals import signature_request_completed

logger = logging.getLogger(__name__)

CONSENT_TEXT = "I agree to sign electronically and that this is my signature."

Status = SignatureRequest.Status
PartyStatus = SignatureParty.Status
Role = SignatureParty.Role


class SigningError(Exception):
    """A signing step that can't go ahead. The message is written for the person in front of it."""


# --- Helpers ----------------------------------------------------------------------------------


def normalise_name(value: str) -> str:
    """Casefold, drop accents, unify apostrophes and squash spaces: "  Oisín  O’Brien" -> "oisin o'brien"."""
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    for quote in ("’", "‘", "`", "´"):
        value = value.replace(quote, "'")
    return " ".join(value.casefold().split())


def names_match(typed: str, expected: str) -> bool:
    typed = normalise_name(typed)
    return bool(typed) and typed == normalise_name(expected)


def document_matches(sig: SignatureRequest) -> bool:
    """True if the stored file is still exactly the one that was sent for signing."""
    return bool(sig.document_sha256) and services.stored_sha256(sig.document) == sig.document_sha256


def valid_ip(value) -> str | None:
    try:
        return str(ipaddress.ip_address((value or "").strip()))
    except ValueError:
        return None


def absolute_url(path: str) -> str:
    return f"{getattr(settings, 'SITE_URL', '').rstrip('/')}{path}"


def sign_url(party: SignatureParty) -> str:
    return absolute_url(party.sign_path)


def _clean(value: str, limit: int) -> str:
    return " ".join((value or "").split())[:limit]


def landlord_recipients(sig: SignatureRequest) -> list[str]:
    if sig.created_by_id and sig.created_by.email:
        return [sig.created_by.email]
    org = sig.organisation
    if org.contact_email:
        return [org.contact_email]
    emails = User.objects.filter(
        memberships__organisation=org,
        memberships__role__in=[Membership.Role.OWNER, Membership.Role.MANAGER],
        is_active=True,
    ).exclude(email="")
    return sorted(set(emails.values_list("email", flat=True)))


def _send(subject, body, to, attachments=()) -> int:
    """Send one email; failures are logged, not raised (the signing record is what matters)."""
    message = EmailMessage(subject=_clean(subject, 180), body=body, to=list(to))
    for filename, content, mimetype in attachments:
        message.attach(filename, content, mimetype)
    try:
        return message.send()
    except Exception:  # noqa: BLE001
        logger.exception("Could not send signing email to %s", ", ".join(to))
        return 0


# --- Creating and sending ---------------------------------------------------------------------


def create_signature_request(
    *,
    tenancy,
    document,
    created_by=None,
    landlord_name="",
    landlord_email="",
    include_landlord=True,
    include_guarantors=False,
    message="",
    send=True,
    email=True,
    now=None,
) -> SignatureRequest:
    """Create a signature request for ``document`` (which must belong to ``tenancy``)."""
    if document.organisation_id != tenancy.organisation_id:
        raise ValueError("That document belongs to another organisation.")
    if document.tenancy_id != tenancy.pk:
        raise ValueError("Choose a document that belongs to this tenancy.")
    if document.kind == Document.Kind.SIGNATURE_CERTIFICATE:
        raise ValueError("A signing certificate can't be sent for signing.")
    if tenancy.status == Tenancy.Status.CANCELLED:
        raise ValueError("This tenancy has been cancelled.")
    in_progress = SignatureRequest.objects.filter(
        document=document, status__in=[Status.DRAFT, *SignatureRequest.OPEN_STATUSES]
    )
    if in_progress.exists():
        raise ValueError("This document is already out for signing. Cancel that request first.")
    members = sorted(
        tenancy.members.select_related("tenant", "room"),
        key=lambda m: (not m.is_lead, m.room.sort_order if m.room_id else 999, m.pk),
    )
    if not members:
        raise ValueError("Add the tenants to this tenancy before sending it for signing.")

    now = now or timezone.now()
    org = tenancy.organisation
    landlord_email = (landlord_email or "").strip()
    if created_by is not None:
        landlord_name = landlord_name or created_by.get_full_name()
    landlord_name = _clean(landlord_name, 200) or org.name
    with transaction.atomic():
        sig = SignatureRequest.objects.create(
            organisation=org,
            tenancy=tenancy,
            document=document,
            message=(message or "").strip()[:2000],
            created_by=created_by,
            created_at=now,
        )
        parties = []
        for member in members:
            parties.append(
                SignatureParty(
                    request=sig,
                    member=member,
                    name=member.tenant.full_name,
                    email=member.tenant.email,
                    role=Role.TENANT,
                )
            )
        if include_guarantors:
            for member in members:
                for guarantor in member.tenant.guarantors.all():
                    parties.append(
                        SignatureParty(
                            request=sig,
                            name=_clean(guarantor.name, 200),
                            email=guarantor.email,
                            role=Role.GUARANTOR,
                            description=f"Guarantor for {member.tenant.full_name}",
                        )
                    )
        if include_landlord:
            same_person = created_by is not None and (
                not landlord_email or landlord_email.lower() == (created_by.email or "").lower()
            )
            parties.append(
                SignatureParty(
                    request=sig,
                    user=created_by if same_person else None,
                    name=landlord_name,
                    email=landlord_email or (created_by.email if same_person else ""),
                    role=Role.LANDLORD,
                    description=f"For {org.name}",
                )
            )
        for order, party in enumerate(parties):
            party.sort_order = order
            party.save()
    if send:
        sig = send_request(sig, email=email, now=now)
    return sig


def send_request(sig: SignatureRequest, *, email=True, now=None) -> SignatureRequest:
    """Open a draft request for signing: record the file's fingerprint and email the links."""
    now = now or timezone.now()
    with transaction.atomic():
        sig = SignatureRequest.objects.select_for_update().select_related("document").get(pk=sig.pk)
        if sig.status != Status.DRAFT:
            raise SigningError("This request has already been sent.")
        actual = services.stored_sha256(sig.document)
        if not actual or (sig.document.sha256 and actual != sig.document.sha256):
            raise SigningError("The document's file is missing or has changed since it was uploaded. Upload it again.")
        sig.document_sha256 = actual
        sig.status = Status.SENT
        sig.sent_at = now
        sig.save(update_fields=["document_sha256", "status", "sent_at"])
    if email:
        for party in sig.parties.exclude(email=""):
            _send_invitation(party, now)
    return sig


def _send_invitation(party: SignatureParty, now=None) -> bool:
    sig = party.request
    context = {"party": party, "sig": sig, "url": sign_url(party), "first_name": party.name.split(" ")[0]}
    sent = _send(
        f"Please sign: {sig.document.title} ({sig.tenancy.property.name})",
        render_to_string("documents/emails/sign_request.txt", context),
        [party.email],
    )
    if sent:
        SignatureParty.objects.filter(pk=party.pk).update(
            sent_count=F("sent_count") + 1, last_sent_at=now or timezone.now()
        )
    return bool(sent)


def resend(party: SignatureParty) -> None:
    """Email a party their signing link again."""
    if not party.request.is_open:
        raise SigningError("This request isn't open for signing.")
    if party.status != PartyStatus.PENDING:
        raise SigningError(
            f"{party.name} has already {'signed' if party.status == PartyStatus.SIGNED else 'declined'}."
        )
    if not party.email:
        raise SigningError(f"There's no email address for {party.name}. Copy their link and send it another way.")
    if not _send_invitation(party):
        raise SigningError("The email couldn't be sent just now. Try again in a few minutes.")


def cancel(sig: SignatureRequest) -> SignatureRequest:
    with transaction.atomic():
        sig = SignatureRequest.objects.select_for_update().get(pk=sig.pk)
        if sig.status == Status.COMPLETED:
            raise SigningError("Everyone has already signed, so this request can't be cancelled.")
        if sig.status == Status.CANCELLED:
            return sig
        sig.status = Status.CANCELLED
        sig.cancelled_at = timezone.now()
        sig.save(update_fields=["status", "cancelled_at"])
    return sig


# --- Signing ----------------------------------------------------------------------------------


def mark_viewed(party: SignatureParty, now=None) -> None:
    """Record when a party first opened their signing page (part of the audit trail)."""
    if party.viewed_at is None and party.request.is_open:
        now = now or timezone.now()
        SignatureParty.objects.filter(pk=party.pk, viewed_at__isnull=True).update(viewed_at=now)
        party.viewed_at = now


def _check_can_act(sig: SignatureRequest, party: SignatureParty) -> None:
    org = sig.organisation.name
    if sig.status == Status.CANCELLED:
        raise SigningError(f"This signing request was cancelled by {org}.")
    if sig.status == Status.DRAFT:
        raise SigningError("This document hasn't been sent for signing yet.")
    if party.status == PartyStatus.SIGNED:
        raise SigningError("You've already signed this document.")
    if party.status == PartyStatus.DECLINED:
        raise SigningError(f"You declined to sign this document. Ask {org} to send it again if you change your mind.")
    if sig.status == Status.COMPLETED:
        raise SigningError("This document has already been signed by everyone.")


def sign(
    party: SignatureParty,
    *,
    typed_name: str,
    consent: bool,
    ip_address=None,
    user_agent="",
    forwarded_for="",
    notify=True,
    now=None,
) -> SignatureParty:
    """Sign as ``party``. Raises ``SigningError`` (with a message for the signer) if it can't."""
    now = now or timezone.now()
    completed = False
    with transaction.atomic():
        sig = (
            SignatureRequest.objects.select_for_update()
            .select_related("document", "tenancy", "tenancy__property", "organisation")
            .get(pk=party.request_id)
        )
        party = SignatureParty.objects.select_for_update().get(pk=party.pk)
        _check_can_act(sig, party)
        if not consent:
            raise SigningError("Tick the box to confirm you agree to sign electronically.")
        if not names_match(typed_name, party.name):
            raise SigningError(
                "The name you typed doesn't match the name on this request. "
                f"Type your full name as shown: {party.name}."
            )
        if not document_matches(sig):
            logger.warning("Signature request %s: stored file no longer matches its fingerprint", sig.pk)
            raise SigningError(
                f"This document has changed since it was sent, so it can't be signed. "
                f"Ask {sig.organisation.name} to send it again."
            )
        party.status = PartyStatus.SIGNED
        party.signed_at = now
        party.signed_name = _clean(typed_name, 200)
        party.ip_address = valid_ip(ip_address)
        party.forwarded_for = (forwarded_for or "")[:255]
        party.user_agent = (user_agent or "")[:1000]
        party.consent_text = CONSENT_TEXT
        party.document_sha256 = sig.document_sha256
        party.viewed_at = party.viewed_at or now
        party.save()
        if not sig.parties.exclude(status=PartyStatus.SIGNED).exists():
            _complete(sig, now)
            completed = True
        elif sig.status == Status.SENT:
            sig.status = Status.PARTIALLY_SIGNED
            sig.save(update_fields=["status"])
    if completed:
        if notify:
            _email_completed(sig)
        signature_request_completed.send(sender=SignatureRequest, signature_request=sig)
    return party


def decline(party: SignatureParty, *, reason="", ip_address=None, user_agent="", notify=True, now=None):
    now = now or timezone.now()
    with transaction.atomic():
        sig = SignatureRequest.objects.select_for_update().select_related("organisation").get(pk=party.request_id)
        party = SignatureParty.objects.select_for_update().get(pk=party.pk)
        _check_can_act(sig, party)
        party.status = PartyStatus.DECLINED
        party.declined_at = now
        party.decline_reason = (reason or "").strip()[:2000]
        party.ip_address = valid_ip(ip_address)
        party.user_agent = (user_agent or "")[:1000]
        party.save()
    if notify:
        context = {"party": party, "sig": sig, "url": absolute_url(sig.get_absolute_url())}
        _send(
            f"{party.name} declined to sign {sig.document.title}",
            render_to_string("documents/emails/declined.txt", context),
            landlord_recipients(sig),
        )
    return party


def _complete(sig: SignatureRequest, now) -> None:
    sig.status = Status.COMPLETED
    sig.completed_at = now
    sig.save(update_fields=["status", "completed_at"])
    tenancy = sig.tenancy
    if sig.document.kind == Document.Kind.TENANCY_AGREEMENT or tenancy.signed_on is None:
        tenancy.signed_on = timezone.localdate(now)
        tenancy.save(update_fields=["signed_on", "updated_at"])
    if not sig.document.visible_to_tenants:
        # Everyone on the tenancy is entitled to a copy of what they signed.
        services.update_document(sig.document, visible_to_tenants=True)
    try:
        with transaction.atomic():
            ensure_certificate(sig)
    except Exception:  # noqa: BLE001 - the signatures stand; the certificate is rebuilt on demand
        logger.exception("Could not create the signing certificate for request %s", sig.pk)


# --- Certificate ------------------------------------------------------------------------------


def certificate_context(sig: SignatureRequest) -> dict:
    parties = list(sig.parties.all())
    return {
        "sig": sig,
        "document": sig.document,
        "tenancy": sig.tenancy,
        "property": sig.tenancy.property,
        "organisation": sig.organisation,
        "parties": parties,
        "signed_count": sum(1 for p in parties if p.status == PartyStatus.SIGNED),
        "consent_text": CONSENT_TEXT,
        "generated_at": timezone.now(),
    }


def render_certificate_pdf(sig: SignatureRequest) -> bytes:
    return render_pdf("documents/certificate_pdf.html", certificate_context(sig))


def ensure_certificate(sig: SignatureRequest) -> Document:
    """The stored signing certificate for a completed request, created (or rebuilt) if needed."""
    if sig.status != Status.COMPLETED:
        raise ValueError("The signing certificate is created once everyone has signed.")
    old = sig.certificate
    if old is not None and services.verify_integrity(old):
        return old
    certificate = Document(
        organisation=sig.organisation,
        property=sig.tenancy.property,
        tenancy=sig.tenancy,
        kind=Document.Kind.SIGNATURE_CERTIFICATE,
        title=f"Signing certificate: {sig.document.title}"[:200],
        original_filename="signing-certificate.pdf",
        visible_to_tenants=True,
    )
    certificate.file = ContentFile(render_certificate_pdf(sig), name="signing-certificate.pdf")
    certificate.save()
    sig.certificate = certificate
    sig.save(update_fields=["certificate"])
    if old is not None:
        old.delete()
    return certificate


def _email_completed(sig: SignatureRequest) -> None:
    attachments = []
    certificate = sig.certificate
    if certificate is not None:
        try:
            with certificate.file.open("rb") as handle:
                attachments.append(("signing-certificate.pdf", handle.read(), "application/pdf"))
        except OSError:
            logger.exception("Could not attach the signing certificate for request %s", sig.pk)
    notified = set()
    for party in sig.parties.exclude(email=""):
        if party.role == Role.LANDLORD:
            url = absolute_url(sig.get_absolute_url())
        else:
            url = sign_url(party)
        context = {"party": party, "sig": sig, "url": url, "first_name": party.name.split(" ")[0]}
        _send(
            f"Signed by everyone: {sig.document.title}",
            render_to_string("documents/emails/completed.txt", context),
            [party.email],
            attachments,
        )
        notified.add(party.email.lower())
    for address in landlord_recipients(sig):
        if address.lower() not in notified:
            context = {"party": None, "sig": sig, "url": absolute_url(sig.get_absolute_url()), "first_name": ""}
            _send(
                f"Signed by everyone: {sig.document.title}",
                render_to_string("documents/emails/completed.txt", context),
                [address],
                attachments,
            )
