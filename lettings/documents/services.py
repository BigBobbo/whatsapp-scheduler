"""Document library services and the tenant-safe access rules. E-signatures live in ``signing.py``.

Public API
----------
``upload_document(organisation=..., file=..., title=..., kind=..., property/tenancy/member=..., ...)``
``update_document(document, ...)`` / ``delete_document(document)``
``library(organisation, ...)``                 the landlord's filtered list
``documents_for_member(member)``               documents a tenant may see (portal)
``member_can_view_document(member, document)`` / ``tenant_can_download(user, document)``
``user_can_download(user, document, organisation=None)``   landlord or tenant check used by downloads
``pending_signatures_for_member(member)``      parties still to sign, each with ``sign_url`` (portal)
``signatures_in_progress(organisation)``       open signature requests (dashboard)
``verify_integrity(document)`` / ``stored_sha256(document)``

Which tenants can see a document (only when ``visible_to_tenants`` is set):
- linked to a tenancy member: that tenant only;
- linked to a tenancy: everyone on that tenancy;
- linked to a house only: everyone with a tenancy at that house;
- linked to nothing: all of the landlord's tenants.
"""

import hashlib
import os

from django.core.exceptions import ValidationError
from django.db.models import Count, Q

from accounts.models import Membership
from tenancies.services import members_for_user

from .models import CONTENT_TYPES, Document, SignatureParty, SignatureRequest

MAX_UPLOAD_BYTES = 20 * 1024 * 1024


# --- Files ------------------------------------------------------------------------------------


def validate_upload(uploaded) -> str:
    """Check an uploaded file's size and type. Returns its extension or raises ``ValidationError``."""
    if uploaded is None:
        raise ValidationError("Choose a file to upload.")
    name = os.path.basename(getattr(uploaded, "name", "") or "")
    ext = os.path.splitext(name)[1].lower()
    if ext not in CONTENT_TYPES:
        allowed = ", ".join(sorted({e.lstrip(".").upper() for e in CONTENT_TYPES}))
        raise ValidationError(f"That type of file can't be uploaded. Use one of: {allowed}.")
    size = getattr(uploaded, "size", None) or 0
    if size <= 0:
        raise ValidationError("That file is empty.")
    if size > MAX_UPLOAD_BYTES:
        raise ValidationError(f"Files must be under {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    if ext == ".pdf":
        uploaded.seek(0)
        head = uploaded.read(1024)
        uploaded.seek(0)
        if b"%PDF-" not in head:
            raise ValidationError("That file doesn't look like a PDF.")
    return ext


def stored_sha256(document: Document) -> str:
    """SHA-256 of the file as it is in storage now ("" if the file is missing)."""
    digest = hashlib.sha256()
    try:
        with document.file.storage.open(document.file.name, "rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except (FileNotFoundError, OSError, ValueError):
        return ""
    return digest.hexdigest()


def verify_integrity(document: Document) -> bool:
    """True if the stored file still matches the fingerprint taken when it was uploaded."""
    return bool(document.sha256) and stored_sha256(document) == document.sha256


# --- Library ----------------------------------------------------------------------------------


def normalise_scope(organisation, property=None, tenancy=None, member=None):
    """Fill in the house and tenancy implied by a member or tenancy, checking they all belong to
    ``organisation`` and agree with each other. Returns ``(property, tenancy, member)``."""
    if member is not None:
        if member.tenancy.organisation_id != organisation.pk:
            raise ValueError("That tenant belongs to another organisation.")
        if tenancy is not None and tenancy.pk != member.tenancy_id:
            raise ValueError("That tenant isn't on the tenancy you picked.")
        tenancy = member.tenancy
    if tenancy is not None:
        if tenancy.organisation_id != organisation.pk:
            raise ValueError("That tenancy belongs to another organisation.")
        if property is not None and property.pk != tenancy.property_id:
            raise ValueError("That tenancy is for a different house.")
        property = tenancy.property
    if property is not None and property.organisation_id != organisation.pk:
        raise ValueError("That house belongs to another organisation.")
    return property, tenancy, member


def upload_document(
    *,
    organisation,
    file,
    title="",
    kind=Document.Kind.OTHER,
    property=None,
    tenancy=None,
    member=None,
    visible_to_tenants=False,
    uploaded_by=None,
) -> Document:
    """Store a document (any Django ``File``/upload with a name). Raises ``ValidationError`` for a bad
    file and ``ValueError`` for a scope from another organisation."""
    validate_upload(file)
    property, tenancy, member = normalise_scope(organisation, property, tenancy, member)
    if kind not in Document.Kind.values:
        raise ValueError("Unknown kind of document.")
    original = os.path.basename(file.name)
    title = " ".join((title or "").split())[:200] or os.path.splitext(original)[0][:200] or "Document"
    document = Document(
        organisation=organisation,
        property=property,
        tenancy=tenancy,
        member=member,
        kind=kind,
        title=title,
        original_filename=original[:255],
        visible_to_tenants=bool(visible_to_tenants),
        uploaded_by=uploaded_by,
    )
    document.file = file
    document.save()
    return document


def update_document(document: Document, *, title=None, kind=None, visible_to_tenants=None) -> Document:
    fields = []
    if title is not None:
        title = " ".join(title.split())[:200]
        if not title:
            raise ValueError("Give the document a title.")
        document.title, fields = title, fields + ["title"]
    if kind is not None:
        if kind not in Document.Kind.values:
            raise ValueError("Unknown kind of document.")
        document.kind, fields = kind, fields + ["kind"]
    if visible_to_tenants is not None:
        document.visible_to_tenants, fields = bool(visible_to_tenants), fields + ["visible_to_tenants"]
    if fields:
        document.save(update_fields=fields + ["updated_at"])
    return document


def delete_document(document: Document) -> None:
    if document.signature_requests.exists():
        raise ValueError("This document has been sent for signing, so it's kept as a record and can't be deleted.")
    document.delete()


def library(organisation, *, query="", property=None, kind="", shared=""):
    """The landlord's documents, newest first. ``shared`` is "tenants" or "private"."""
    qs = Document.objects.filter(organisation=organisation).select_related(
        "property", "tenancy", "tenancy__property", "member", "member__tenant"
    )
    if query:
        qs = qs.filter(Q(title__icontains=query) | Q(original_filename__icontains=query))
    if property is not None:
        qs = qs.filter(property=property)
    if kind:
        qs = qs.filter(kind=kind)
    if shared == "tenants":
        qs = qs.filter(visible_to_tenants=True)
    elif shared == "private":
        qs = qs.filter(visible_to_tenants=False)
    return qs


# --- Tenant access ----------------------------------------------------------------------------


def documents_for_member(member):
    """Documents a tenancy member may see in the portal, newest first (see the module docstring)."""
    tenancy = member.tenancy
    scope = (
        Q(member_id=member.pk)
        | Q(member__isnull=True, tenancy_id=tenancy.pk)
        | Q(member__isnull=True, tenancy__isnull=True, property_id=tenancy.property_id)
        | Q(member__isnull=True, tenancy__isnull=True, property__isnull=True)
    )
    return (
        Document.objects.filter(organisation_id=tenancy.organisation_id, visible_to_tenants=True)
        .filter(scope)
        .select_related("property", "tenancy", "member")
    )


def member_can_view_document(member, document: Document) -> bool:
    return documents_for_member(member).filter(pk=document.pk).exists()


def tenant_can_download(user, document: Document) -> bool:
    """True if ``user`` is a tenant who may see ``document`` through any of their tenancies."""
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    members = members_for_user(user).filter(tenancy__organisation_id=document.organisation_id)
    return any(member_can_view_document(member, document) for member in members)


def user_can_download(user, document: Document, organisation=None) -> bool:
    """Landlord users of the document's organisation (``organisation`` is the one they are working
    in, i.e. ``request.organisation``), or tenants allowed by the rules above."""
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    if organisation is not None and document.organisation_id == organisation.pk:
        return Membership.objects.filter(user=user, organisation=organisation).exists()
    return tenant_can_download(user, document)


def pending_signatures_for_member(member) -> list[SignatureParty]:
    """Documents this tenant still has to sign, oldest first. Each party has ``sign_url`` (relative)."""
    parties = list(
        SignatureParty.objects.filter(
            member=member,
            role=SignatureParty.Role.TENANT,
            status=SignatureParty.Status.PENDING,
            request__status__in=SignatureRequest.OPEN_STATUSES,
        )
        .select_related("request", "request__document", "request__tenancy", "request__tenancy__property")
        .order_by("request__sent_at", "id")
    )
    for party in parties:
        party.sign_url = party.sign_path
    return parties


def signatures_in_progress(organisation):
    """Requests waiting for signatures, oldest first, with ``signed_total`` and ``party_total``."""
    return (
        SignatureRequest.objects.filter(organisation=organisation, status__in=SignatureRequest.OPEN_STATUSES)
        .select_related("document", "tenancy", "tenancy__property")
        .annotate(
            party_total=Count("parties"),
            signed_total=Count("parties", filter=Q(parties__status=SignatureParty.Status.SIGNED)),
        )
        .order_by("sent_at", "id")
    )
