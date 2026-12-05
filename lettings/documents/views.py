"""Document library, access-checked downloads and electronic signing.

Landlord pages use ``landlord_required`` and only ever load rows of ``request.organisation``.
``download`` also serves tenants (checked by ``services.user_can_download``). The signing pages are
public but need the party's secret token; nothing else about a request can be reached without it.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import urlencode
from django.views.decorators.cache import never_cache
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from core.mixins import can_edit, landlord_required
from tenancies.models import Tenancy

from . import services, signing
from .forms import (
    DeclineForm,
    DocumentEditForm,
    DocumentFilterForm,
    DocumentUploadForm,
    SendForm,
    SignatureRequestForm,
    SignForm,
    org_tenancies,
    tenancy_label,
)
from .models import Document, SignatureParty, SignatureRequest


def _messages_of(exc) -> str:
    if isinstance(exc, ValidationError):
        return " ".join(exc.messages)
    return str(exc)


def file_response(document: Document, *, inline=False):
    """Stream a stored document. Only PDFs, images and plain text are ever shown inline; everything
    else is a download, always with the content type we chose (never the uploader's)."""
    try:
        handle = document.file.open("rb")
    except (FileNotFoundError, OSError, ValueError) as exc:
        raise Http404("The file is missing.") from exc
    response = FileResponse(
        handle,
        as_attachment=not (inline and document.can_preview),
        filename=document.download_filename,
        content_type=document.content_type,
    )
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


# --- Library ----------------------------------------------------------------------------------


@landlord_required
def home(request):
    org = request.organisation
    form = DocumentFilterForm(request.GET or None, organisation=org)
    data = form.cleaned_data if form.is_valid() else {}
    filters = {
        "query": (data.get("q") or "").strip(),
        "property": data.get("property"),
        "kind": data.get("kind") or "",
        "shared": data.get("shared") or "",
    }
    page = Paginator(services.library(org, **filters), 25).get_page(request.GET.get("page"))
    current = {
        "q": filters["query"],
        "property": filters["property"].pk if filters["property"] else "",
        "kind": filters["kind"],
        "shared": filters["shared"],
    }
    current = {k: v for k, v in current.items() if v}
    tenancies = list(org_tenancies(org).exclude(status=Tenancy.Status.ENDED))
    for tenancy in tenancies:
        tenancy.label = tenancy_label(tenancy)
    context = {
        "title": "Documents",
        "form": form,
        "page": page,
        "query_string": urlencode(current),
        "filtered": bool(current),
        "has_any": Document.objects.filter(organisation=org).exists(),
        "signatures": services.signatures_in_progress(org),
        "tenancies": tenancies,
        "can_edit": can_edit(request),
    }
    return render(request, "documents/home.html", context)


@landlord_required
def upload(request):
    org = request.organisation
    initial = {key: request.GET[key] for key in ("property", "tenancy", "member") if request.GET.get(key, "").isdigit()}
    if request.GET.get("kind") in Document.Kind.values:
        initial["kind"] = request.GET["kind"]
    form = DocumentUploadForm(request.POST or None, request.FILES or None, organisation=org, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            document = form.save(user=request.user)
        except (ValueError, ValidationError) as exc:
            form.add_error(None, _messages_of(exc))
        else:
            messages.success(request, f"“{document.title}” uploaded.")
            return redirect(document)
    return render(request, "documents/upload.html", {"title": "Upload a document", "form": form})


def _get_document(request, pk):
    return get_object_or_404(
        Document.objects.select_related(
            "property", "tenancy", "tenancy__property", "member", "member__tenant", "uploaded_by"
        ),
        pk=pk,
        organisation=request.organisation,
    )


@landlord_required
def detail(request, pk):
    document = _get_document(request, pk)
    form = DocumentEditForm.for_document(document, request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        services.update_document(
            document, title=data["title"], kind=data["kind"], visible_to_tenants=data["visible_to_tenants"]
        )
        messages.success(request, "Document details saved.")
        return redirect(document)
    context = {
        "title": document.title,
        "document": document,
        "form": form,
        "intact": services.verify_integrity(document),
        "signature_requests": document.signature_requests.select_related("tenancy", "tenancy__property"),
        "certificate_for": SignatureRequest.objects.filter(certificate=document).first(),
        "can_edit": can_edit(request),
        "can_send": bool(document.tenancy_id) and document.kind != Document.Kind.SIGNATURE_CERTIFICATE,
    }
    return render(request, "documents/detail.html", context, status=400 if form.errors else 200)


@landlord_required
@require_POST
def delete(request, pk):
    document = _get_document(request, pk)
    title = document.title
    try:
        services.delete_document(document)
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect(document)
    messages.success(request, f"“{title}” deleted.")
    return redirect("documents:home")


@login_required
@xframe_options_sameorigin
def download(request, pk):
    """Landlords (current organisation) and tenants allowed to see the document. Anyone else: 404."""
    document = get_object_or_404(Document, pk=pk)
    if not services.user_can_download(request.user, document, request.organisation):
        raise Http404("No such document.")
    return file_response(document, inline=request.GET.get("inline") == "1")


# --- Signature requests (landlord) ------------------------------------------------------------


@landlord_required
def signature_start(request):
    """The "get a tenancy signed" picker on the library page posts here (GET ?tenancy=<pk>)."""
    tenancy_id = request.GET.get("tenancy", "")
    if tenancy_id.isdigit() and Tenancy.objects.filter(pk=tenancy_id, organisation=request.organisation).exists():
        return redirect("documents:signature_create", tenancy_pk=int(tenancy_id))
    messages.error(request, "Choose a tenancy first.")
    return redirect("documents:home")


@landlord_required
def signature_create(request, tenancy_pk):
    org = request.organisation
    tenancy = get_object_or_404(Tenancy.objects.select_related("property"), pk=tenancy_pk, organisation=org)
    if tenancy.status == Tenancy.Status.CANCELLED:
        messages.error(request, "That tenancy was cancelled, so it can't be sent for signing.")
        return redirect("documents:home")
    user = request.user
    initial = {"landlord_name": user.get_full_name() or org.name, "landlord_email": user.email}
    form = SignatureRequestForm(request.POST or None, request.FILES or None, tenancy=tenancy, initial=initial)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            with transaction.atomic():
                document = data["document"] or services.upload_document(
                    organisation=org,
                    file=data["file"],
                    title=data.get("title") or f"Tenancy agreement {tenancy.academic_year}".strip(),
                    kind=Document.Kind.TENANCY_AGREEMENT,
                    tenancy=tenancy,
                    uploaded_by=user,
                )
                sig = signing.create_signature_request(
                    tenancy=tenancy,
                    document=document,
                    created_by=user,
                    landlord_name=data["landlord_name"],
                    landlord_email=data.get("landlord_email", ""),
                    include_guarantors=data.get("include_guarantors", False),
                    message=data.get("message", ""),
                    send=True,
                    email=data.get("send_email", False),
                )
        except (ValueError, ValidationError, signing.SigningError) as exc:
            form.add_error(None, _messages_of(exc))
        else:
            if data.get("send_email"):
                messages.success(request, "Sent for signing. Everyone with an email address has their link.")
            else:
                messages.success(request, "Ready for signing. Copy each person's link below and send it to them.")
            return redirect(sig)
    members = list(tenancy.members.select_related("tenant", "room"))
    context = {
        "title": "Send for signing",
        "tenancy": tenancy,
        "tenancy_label": tenancy_label(tenancy),
        "members": members,
        "missing_email": [m for m in members if not m.tenant.email],
        "open_requests": tenancy.signature_requests.filter(status__in=SignatureRequest.OPEN_STATUSES),
        "form": form,
    }
    return render(request, "documents/signature_create.html", context, status=400 if form.errors else 200)


def _get_signature_request(request, pk):
    return get_object_or_404(
        SignatureRequest.objects.select_related(
            "document", "tenancy", "tenancy__property", "certificate", "created_by", "organisation"
        ),
        pk=pk,
        organisation=request.organisation,
    )


@landlord_required
def signature_detail(request, pk):
    sig = _get_signature_request(request, pk)
    parties = list(sig.parties.select_related("member", "member__tenant"))
    for party in parties:
        party.link = request.build_absolute_uri(party.sign_path)
    signed = sum(1 for p in parties if p.status == SignatureParty.Status.SIGNED)
    intact = signing.document_matches(sig) if sig.document_sha256 else services.verify_integrity(sig.document)
    context = {
        "title": f"Signing: {sig.document.title}",
        "sig": sig,
        "parties": parties,
        "signed_count": signed,
        "percent": int(signed * 100 / len(parties)) if parties else 0,
        "declined": [p for p in parties if p.status == SignatureParty.Status.DECLINED],
        "intact": intact,
        "send_form": SendForm(),
        "tenancy_label": tenancy_label(sig.tenancy),
        "can_edit": can_edit(request),
    }
    return render(request, "documents/signature_detail.html", context)


@landlord_required
@require_POST
def signature_send(request, pk):
    sig = _get_signature_request(request, pk)
    form = SendForm(request.POST)
    email = form.is_valid() and form.cleaned_data["send_email"]
    try:
        signing.send_request(sig, email=email)
    except signing.SigningError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Open for signing." + (" Links emailed." if email else " Copy the links below."))
    return redirect(sig)


@landlord_required
@require_POST
def signature_resend(request, pk, party_pk):
    sig = _get_signature_request(request, pk)
    party = get_object_or_404(SignatureParty, pk=party_pk, request=sig)
    try:
        signing.resend(party)
    except signing.SigningError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"Signing link emailed to {party.name} again.")
    return redirect(sig)


@landlord_required
@require_POST
def signature_cancel(request, pk):
    sig = _get_signature_request(request, pk)
    try:
        signing.cancel(sig)
    except signing.SigningError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Signing request cancelled. The links no longer work.")
    return redirect(sig)


@landlord_required
def certificate(request, pk):
    sig = _get_signature_request(request, pk)
    context = signing.certificate_context(sig)
    context.update(
        {
            "title": "Signing certificate",
            "intact": signing.document_matches(sig) if sig.document_sha256 else False,
        }
    )
    return render(request, "documents/certificate.html", context)


@landlord_required
def certificate_pdf(request, pk):
    sig = _get_signature_request(request, pk)
    if sig.status != SignatureRequest.Status.COMPLETED:
        raise Http404("The certificate is ready once everyone has signed.")
    return file_response(signing.ensure_certificate(sig))


# --- Public signing pages (token) -------------------------------------------------------------


def _get_party(token):
    return get_object_or_404(
        SignatureParty.objects.select_related(
            "request",
            "request__document",
            "request__tenancy",
            "request__tenancy__property",
            "request__organisation",
            "request__certificate",
        ),
        token=token,
    )


@never_cache
def sign(request, token):
    party = _get_party(token)
    sig = party.request
    form = SignForm(party=party)
    decline_form = DeclineForm()
    meta = request.META
    if request.method == "POST":
        if request.POST.get("action") == "decline":
            decline_form = DeclineForm(request.POST)
            if decline_form.is_valid():
                try:
                    signing.decline(
                        party,
                        reason=decline_form.cleaned_data["reason"],
                        ip_address=meta.get("REMOTE_ADDR"),
                        user_agent=meta.get("HTTP_USER_AGENT", ""),
                    )
                except signing.SigningError as exc:
                    messages.error(request, str(exc))
                else:
                    messages.info(request, f"You've declined to sign. We've let {sig.organisation.name} know.")
                return redirect("documents:sign", token=party.token)
        else:
            form = SignForm(request.POST, party=party)
            if form.is_valid():
                try:
                    signing.sign(
                        party,
                        typed_name=form.cleaned_data["full_name"],
                        consent=form.cleaned_data["consent"],
                        ip_address=meta.get("REMOTE_ADDR"),
                        user_agent=meta.get("HTTP_USER_AGENT", ""),
                        forwarded_for=meta.get("HTTP_X_FORWARDED_FOR", ""),
                    )
                except signing.SigningError as exc:
                    form.add_error(None, str(exc))
                else:
                    messages.success(request, "Thank you. Your signature has been recorded.")
                    return redirect("documents:sign", token=party.token)
    else:
        signing.mark_viewed(party)
    party.refresh_from_db()
    sig.refresh_from_db()
    intact = signing.document_matches(sig) if sig.document_sha256 else False
    context = {
        "title": f"Sign: {sig.document.title}",
        "party": party,
        "sig": sig,
        "document": sig.document,
        "parties": list(sig.parties.all()),
        "intact": intact,
        "can_sign": sig.is_open and party.status == SignatureParty.Status.PENDING and intact,
        "form": form,
        "decline_form": decline_form,
        "consent_text": signing.CONSENT_TEXT,
    }
    return render(request, "documents/sign.html", context)


@never_cache
@xframe_options_sameorigin
def sign_document(request, token):
    """The document being signed, for the holder of a signing link (inline with ?inline=1)."""
    party = _get_party(token)
    sig = party.request
    if sig.status in (SignatureRequest.Status.DRAFT, SignatureRequest.Status.CANCELLED):
        raise Http404("This signing link isn't active.")
    if not signing.document_matches(sig):
        raise Http404("This document has changed since it was sent for signing.")
    return file_response(sig.document, inline=request.GET.get("inline") == "1")


@never_cache
def sign_certificate(request, token):
    party = _get_party(token)
    sig = party.request
    if sig.status != SignatureRequest.Status.COMPLETED:
        raise Http404("The certificate is ready once everyone has signed.")
    return file_response(signing.ensure_certificate(sig))
