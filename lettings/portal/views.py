"""Tenant portal pages: home, rent, bills, documents, help (maintenance), messages and settings.

Every view is ``@tenant_required`` (landlord-only users go to their dashboard, anonymous users to
log in) and only ever shows the signed-in tenant's own memberships (``request.tenant_members``),
starting from the one picked with the tenancy switcher (``services.use_selected_member``). Objects
are looked up through those memberships, so anyone else's ids give a 404. Views stay thin: the
rules live in the owning apps' services (and ``portal.services`` adapts them for tenants).
"""

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from core.mixins import tenant_required
from core.utils import ZERO, today
from deposits.services import deposit_summary
from documents.services import documents_for_member
from documents.views import file_response
from ledger.models import Payment
from ledger.pdf import (
    PDFRenderError,
    pdf_response,
    receipt_context,
    receipt_filename,
    render_receipt_pdf,
    render_rent_certificate_pdf,
    rent_certificate_context,
    rent_certificate_filename,
)
from ledger.services import member_balance, rent_paid_years
from maintenance.models import ACTIVE_STATUSES
from maintenance.services import (
    EMERGENCY_ADVICE,
    add_photos,
    add_update,
    requests_for_member,
)
from utilities.services import bills_for_member

from . import services
from .forms import CommentForm, ReportProblemForm, SettingsForm

# Pages the tenancy switcher may return to (anything else goes home, so it can't redirect offsite).
SWITCH_RETURN_PAGES = (
    "portal:home",
    "portal:payments",
    "portal:bills",
    "portal:documents",
    "portal:maintenance",
    "portal:messages",
    "portal:settings",
)


def _render(request, template, context, status=200):
    member = request.tenant_member
    context.setdefault("member", member)
    context.setdefault("tenancy", member.tenancy)
    context.setdefault("organisation", member.tenancy.organisation)
    context.setdefault("timing", services.member_timing(member))
    return render(request, template, context, status=status)


def _show(request, member_pk):
    """Show an object's own tenancy in the layout (for this request only: the choice isn't saved)."""
    member = services.member_by_id(request.tenant_members, member_pk)
    if member is not None:
        request.tenant_member = member


def _error_text(exc) -> str:
    return " ".join(exc.messages) if isinstance(exc, ValidationError) else str(exc)


# --- Home ---------------------------------------------------------------------------------------


@tenant_required
def home(request):
    member = services.use_selected_member(request)
    on = today()
    timing = services.member_timing(member, on)
    open_requests = list(requests_for_member(member).filter(status__in=ACTIVE_STATUSES))
    current_elsewhere = None
    if timing == services.PAST:  # looking at an old tenancy: point at the one they live in now
        current_elsewhere = next(
            (m for m in request.tenant_members if services.member_timing(m, on) == services.CURRENT), None
        )
    context = {
        "title": "Home",
        "balance": member_balance(member, on),
        "next_payment": services.next_payment(member, on),
        "has_charges": member.charges.exists(),
        "pay": services.pay_details(member),
        "rent_label": services.rent_label(member),
        "housemates": services.housemates(member, on),
        "signatures": services.pending_signatures(request.tenant_members),
        "open_requests": open_requests[:5],
        "open_request_count": len(open_requests),
        "landlord_messages": services.landlord_messages(member.tenant, limit=3),
        "current_elsewhere": current_elsewhere,
    }
    return _render(request, "portal/home.html", context)


@tenant_required
@require_POST
def switch(request):
    """The tenancy switcher (for tenants with more than one tenancy, e.g. last year's and this year's)."""
    member = services.choose_member(request, request.POST.get("member"))
    if member is None:
        raise Http404("No such tenancy.")
    wanted = request.POST.get("next", "")
    allowed = {reverse(name) for name in SWITCH_RETURN_PAGES}
    messages.info(request, f"Showing {services.membership_label(member)}.")
    return redirect(wanted if wanted in allowed else "portal:home")


# --- Rent ---------------------------------------------------------------------------------------


@tenant_required
def payments(request):
    member = services.use_selected_member(request)
    on = today()
    context = {
        "title": "Rent",
        "balance": member_balance(member, on),
        "next_payment": services.next_payment(member, on),
        "rent_label": services.rent_label(member),
        "lines": services.statement_lines(member, on),
        "charges": services.charges_for(member),
        "payments": services.payments_for(member),
        "tax_years": rent_paid_years(member),
        "pay": services.pay_details(member),
        "today": on,
    }
    return _render(request, "portal/payments.html", context)


def _own_payment(request, pk) -> Payment:
    """A payment the signed-in tenant made (any of their tenancies), else 404."""
    return get_object_or_404(Payment, pk=pk, member__in=request.tenant_members)


@tenant_required
def receipt(request, pk):
    payment = _own_payment(request, pk)
    _show(request, payment.member_id)
    context = receipt_context(payment)
    context["title"] = f"Receipt {payment.receipt_number}"
    return _render(request, "portal/receipt.html", context)


@tenant_required
def receipt_pdf(request, pk):
    payment = _own_payment(request, pk)
    try:
        content = render_receipt_pdf(payment)
    except PDFRenderError:
        messages.error(request, "Sorry, the PDF couldn't be created. Use Print on this page instead.")
        return redirect("portal:receipt", pk=payment.pk)
    return pdf_response(content, receipt_filename(payment))


def _certificate_member(request, member_pk, year):
    """One of the tenant's own memberships and a sensible calendar year, else 404."""
    if not 2000 <= year <= today().year + 1:
        raise Http404("No statement for that year.")
    return get_object_or_404(request.tenant_members, pk=member_pk)


@tenant_required
def rent_certificate(request, member_pk, year):
    member = _certificate_member(request, member_pk, year)
    _show(request, member.pk)
    context = rent_certificate_context(member, year)
    context.update(
        title=f"Rent paid in {year}",
        years=sorted(set(rent_paid_years(member)) | {year}, reverse=True),
    )
    return _render(request, "portal/rent_certificate.html", context)


@tenant_required
def rent_certificate_pdf(request, member_pk, year):
    member = _certificate_member(request, member_pk, year)
    try:
        content = render_rent_certificate_pdf(member, year)
    except PDFRenderError:
        messages.error(request, "Sorry, the PDF couldn't be created. Use Print on this page instead.")
        return redirect("portal:rent_certificate", member_pk=member.pk, year=year)
    return pdf_response(content, rent_certificate_filename(member, year))


# --- Bills and deposit --------------------------------------------------------------------------


@tenant_required
def bills(request):
    member = services.use_selected_member(request)
    house_bills = bills_for_member(member)
    owed = sum(
        (b.your_share - b.your_paid for b in house_bills if b.your_status not in ("paid", "waived")),
        start=ZERO,
    )
    context = {"title": "Bills", "bills": house_bills, "bills_owed": owed, "deposit": deposit_summary(member)}
    return _render(request, "portal/bills.html", context)


# --- Documents ----------------------------------------------------------------------------------


@tenant_required
def documents(request):
    member = services.use_selected_member(request)
    context = {
        "title": "Documents",
        "documents": list(documents_for_member(member)),
        "signatures": services.pending_signatures(request.tenant_members),
    }
    return _render(request, "portal/documents.html", context)


@tenant_required
def document_download(request, pk):
    """A document the tenant may see (``documents.services.documents_for_member``), else 404."""
    document = services.find_document(request.tenant_members, pk)
    if document is None:
        raise Http404("No such document.")
    return file_response(document, inline=request.GET.get("inline") == "1")


# --- Help (maintenance) -------------------------------------------------------------------------


@tenant_required
def maintenance(request):
    member = services.use_selected_member(request)
    jobs = list(requests_for_member(member))
    context = {
        "title": "Help",
        "open_jobs": [job for job in jobs if job.is_active],
        "done_jobs": [job for job in jobs if not job.is_active],
        "can_report": services.can_report_problem(member),
    }
    return _render(request, "portal/maintenance.html", context)


@tenant_required
def maintenance_new(request):
    member = services.use_selected_member(request)
    if not services.can_report_problem(member):
        messages.info(request, "This tenancy has ended. Switch to the home you live in now to report a problem.")
        return redirect("portal:maintenance")
    form = ReportProblemForm(request.POST or None, request.FILES or None, member=member)
    if request.method == "POST" and form.is_valid():
        try:
            job = form.save(user=request.user)
        except ValidationError as exc:
            form.add_error("photos", exc)
        except (ValueError, PermissionDenied) as exc:
            form.add_error(None, str(exc))
        else:
            business = member.tenancy.organisation.name
            if job.is_urgent:
                messages.warning(request, f"Reported as urgent. We've told {business} straight away.")
            else:
                messages.success(request, f"Thanks, we've told {business}. You'll see their updates here.")
            return redirect("portal:maintenance_detail", pk=job.pk)
    return _render(request, "portal/maintenance_new.html", {"title": "Report a problem", "form": form})


@tenant_required
def maintenance_detail(request, pk):
    selected = services.use_selected_member(request)
    # The tenancy being shown first, then the tenant's others (e.g. a link from an old email).
    members = [selected] + [m for m in request.tenant_members if m.pk != selected.pk]
    job, member = services.find_request(members, pk)
    if job is None:
        raise Http404("No such request.")
    _show(request, member.pk)
    form = CommentForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            add_update(job, request.user, form.cleaned_data["body"])
        except (PermissionDenied, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            business = member.tenancy.organisation.name
            try:
                add_photos(job, form.cleaned_data.get("photos") or [], uploaded_by=request.user)
            except (ValidationError, PermissionDenied) as exc:
                messages.warning(request, f"Your update was sent, but the photos couldn't be added: {_error_text(exc)}")
            else:
                messages.success(request, f"Update sent to {business}.")
            return redirect("portal:maintenance_detail", pk=job.pk)
    context = {
        "title": job.title,
        "job": job,
        "updates": job.public_updates,
        "photos": list(job.photos.all()),
        "advice": EMERGENCY_ADVICE.get(job.urgent_issue, "") if job.is_active else "",
        "form": form,
    }
    return _render(request, "portal/maintenance_detail.html", context)


# --- Messages -----------------------------------------------------------------------------------


@tenant_required
def message_history(request):
    member = services.use_selected_member(request)
    context = {"title": "Messages", "landlord_messages": services.landlord_messages(member.tenant)}
    return _render(request, "portal/messages.html", context)


# --- Settings -----------------------------------------------------------------------------------


@tenant_required
def settings_page(request):
    member = services.use_selected_member(request)
    tenant = member.tenant
    form = SettingsForm(request.POST or None, tenant=tenant)
    if request.method == "POST" and form.is_valid():
        change = services.update_contact_settings(tenant, user=request.user, **form.cleaned_data)
        business = tenant.organisation.name
        if change.whatsapp is True:
            messages.success(request, f"Saved. You'll now get messages from {business} on WhatsApp.")
        elif change.whatsapp is False:
            messages.success(request, f"Saved. You won't get WhatsApp messages from {business} any more.")
        elif change.changed:
            messages.success(request, "Your settings are saved.")
        else:
            messages.info(request, "Nothing to change.")
        return redirect("portal:settings")
    context = {"title": "Settings", "form": form, "tenant": tenant}
    return _render(request, "portal/settings.html", context)


@sensitive_post_parameters()
@never_cache
@tenant_required
def password_change(request):
    services.use_selected_member(request)
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)  # stay logged in on this device
        messages.success(request, "Your password has been changed.")
        return redirect("portal:settings")
    return _render(request, "portal/password_change.html", {"title": "Change your password", "form": form})
