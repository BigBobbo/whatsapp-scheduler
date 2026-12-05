"""Printable documents: payment receipts and Rent Tax Credit statements, as HTML and PDF.

Nothing here checks access. Callers (landlord views, the tenant portal) must make sure the
signed-in user may see the payment or tenancy member first.

Templates (each takes the context returned by the matching ``*_context`` function):

- ``ledger/documents/receipt.html``           the receipt itself, an HTML fragment to include
- ``ledger/documents/rent_certificate.html``  the rent statement itself, an HTML fragment
- ``ledger/documents/styles.html``            screen and print styles for those fragments
- ``ledger/pdf/receipt.html``                 standalone document rendered to PDF
- ``ledger/pdf/rent_certificate.html``        standalone document rendered to PDF

Example (tenant portal)::

    from ledger.pdf import pdf_response, receipt_filename, render_receipt_pdf
    return pdf_response(render_receipt_pdf(payment), receipt_filename(payment))
"""

import io
import logging

from django.http import HttpResponse
from django.template.loader import render_to_string
from django.utils.cache import add_never_cache_headers
from django.utils.http import content_disposition_header
from django.utils.text import slugify

from core.utils import ZERO, today
from tenancies.models import TenancyMember

from .models import Payment
from .services import payment_tenancy, rent_paid_in_year

logger = logging.getLogger(__name__)

RECEIPT_TEMPLATE = "ledger/documents/receipt.html"
RENT_CERTIFICATE_TEMPLATE = "ledger/documents/rent_certificate.html"
RECEIPT_PDF_TEMPLATE = "ledger/pdf/receipt.html"
RENT_CERTIFICATE_PDF_TEMPLATE = "ledger/pdf/rent_certificate.html"

# A 1x1 transparent GIF. Every external resource a document asks for (images, stylesheets) is
# swapped for this, so rendering can never read local files or fetch URLs.
_BLANK_IMAGE = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"


class PDFRenderError(RuntimeError):
    pass


def _no_external_resources(uri, rel):
    return _BLANK_IMAGE


def render_pdf(template_name: str, context: dict) -> bytes:
    """Render a template to PDF bytes with xhtml2pdf."""
    from xhtml2pdf import pisa  # imported lazily: it pulls in reportlab and is slow to import

    html = render_to_string(template_name, context)
    output = io.BytesIO()
    result = pisa.CreatePDF(src=html, dest=output, encoding="utf-8", link_callback=_no_external_resources)
    if result.err:
        logger.error("PDF rendering failed for %s (%s errors)", template_name, result.err)
        raise PDFRenderError(f"Could not render {template_name}")
    return output.getvalue()


def pdf_response(content: bytes, filename: str, *, as_attachment: bool = True) -> HttpResponse:
    """An HttpResponse for PDF bytes that browsers and proxies won't cache."""
    response = HttpResponse(content, content_type="application/pdf")
    response["Content-Disposition"] = content_disposition_header(as_attachment, filename)
    response["X-Content-Type-Options"] = "nosniff"
    add_never_cache_headers(response)
    return response


# --- Receipts ---------------------------------------------------------------------------------


def receipt_context(payment: Payment) -> dict:
    """Everything the receipt templates need for one payment."""
    payment = Payment.objects.select_related(
        "organisation",
        "member__tenant",
        "member__room",
        "member__tenancy__property",
        "tenancy__property",
    ).get(pk=payment.pk)
    member = payment.member
    tenancy = payment_tenancy(payment)
    lines = []
    allocated = ZERO
    allocations = payment.allocations.select_related("charge__member__tenant").order_by("charge__due_date", "id")
    for allocation in allocations:
        charge = allocation.charge
        allocated += allocation.amount
        lines.append(
            {
                "description": charge.description,
                "kind": charge.get_kind_display(),
                "period_start": charge.period_start,
                "period_end": charge.period_end,
                "due_date": charge.due_date,
                # Named when the payment paid a housemate's charge (a whole-house payment).
                "tenant": charge.member.tenant.full_name if charge.member_id != payment.member_id else "",
                "amount": allocation.amount,
            }
        )
    tenant = member.tenant if member else None
    received_from = payment.payer_name or (tenant.full_name if tenant else "")
    return {
        "payment": payment,
        "organisation": payment.organisation,
        "member": member,
        "tenant": tenant,
        "tenancy": tenancy,
        "property": tenancy.property if tenancy else None,
        "room": member.room if member else None,
        "received_from": received_from,
        # Bank payer names are often upper case: only name the tenant separately if it's someone else.
        "show_tenant": bool(tenant) and tenant.full_name.casefold() != received_from.casefold(),
        "lines": lines,
        "allocated": allocated,
        "unallocated": payment.amount - allocated,
        "receipt_number": payment.receipt_number,
        "issued_on": today(),
    }


def receipt_filename(payment: Payment) -> str:
    return f"receipt-{payment.receipt_number}.pdf"


def render_receipt_pdf(payment: Payment) -> bytes:
    """The receipt for a payment as PDF bytes (no access checks)."""
    return render_pdf(RECEIPT_PDF_TEMPLATE, receipt_context(payment))


# --- Rent Tax Credit statements ---------------------------------------------------------------


def rent_certificate_context(member: TenancyMember, year: int) -> dict:
    """Everything the rent statement templates need for one tenancy member and calendar year."""
    member = TenancyMember.objects.select_related(
        "tenant", "room", "tenancy__property", "tenancy__organisation"
    ).get(pk=member.pk)
    tenancy = member.tenancy
    return {
        "member": member,
        "tenant": member.tenant,
        "tenancy": tenancy,
        "property": tenancy.property,
        "room": member.room,
        "organisation": tenancy.organisation,
        "year": year,
        "summary": rent_paid_in_year(member, year),
        "issued_on": today(),
    }


def rent_certificate_filename(member: TenancyMember, year: int) -> str:
    name = slugify(member.tenant.full_name) or "tenant"
    return f"rent-paid-{year}-{name}.pdf"


def render_rent_certificate_pdf(member: TenancyMember, year: int) -> bytes:
    """The Rent Tax Credit statement for a member and calendar year as PDF bytes (no access checks)."""
    return render_pdf(RENT_CERTIFICATE_PDF_TEMPLATE, rent_certificate_context(member, year))
