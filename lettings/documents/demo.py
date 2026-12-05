"""Demo documents for the demo organisation: house rules and a BER certificate for every house, a
completed e-signature for 14 College Road's joint lease and one waiting for signatures on an
individual room let. Safe to run more than once. No emails are sent.

    from documents import demo
    demo.seed(organisation)
"""

from datetime import date, datetime, time, timedelta

from django.core.files.base import ContentFile
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import Membership
from tenancies.models import Tenancy

from . import signing
from .models import Document, SignatureParty, SignatureRequest
from .pdf import render_pdf
from .services import upload_document

JOINT_HOUSE = "14 College Road"

DEMO_BROWSERS = [
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
    "Version/18.1 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 15; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile "
    "Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 "
    "Safari/605.1.15",
]
# Typical energy values for each rating band (kWh/m²/yr), for the demo certificate.
BER_ENERGY = {
    "A1": 20,
    "A2": 60,
    "A3": 90,
    "B1": 110,
    "B2": 140,
    "B3": 165,
    "C1": 185,
    "C2": 210,
    "C3": 235,
    "D1": 270,
    "D2": 320,
    "E1": 360,
    "E2": 400,
    "F": 430,
    "G": 480,
}


def seed(organisation) -> dict:
    landlord = _landlord(organisation)
    counts = {"documents": 0, "signature_requests": 0}
    for house in organisation.properties.all():
        rating = house.ber_rating if house.ber_rating in BER_ENERGY else "C2"
        context = {
            "organisation": organisation,
            "property": house,
            "ber_number": f"10{house.pk:07d}",
            "energy_value": BER_ENERGY[rating],
            "co2_value": round(BER_ENERGY[rating] * 0.21, 1),
            "issued": date(2023, 6, 14),
            "valid_until": date(2033, 6, 14),
        }
        for kind, title, template in (
            (Document.Kind.HOUSE_RULES, f"House rules: {house.name}", "documents/demo/house_rules.html"),
            (Document.Kind.BER_CERTIFICATE, f"BER certificate: {house.name}", "documents/demo/ber_certificate.html"),
        ):
            if not Document.objects.filter(organisation=organisation, property=house, kind=kind, title=title).exists():
                upload_document(
                    organisation=organisation,
                    file=ContentFile(render_pdf(template, context), name=f"{slugify(title)}.pdf"),
                    title=title,
                    kind=kind,
                    property=house,
                    visible_to_tenants=True,
                    uploaded_by=landlord,
                )
                counts["documents"] += 1

    open_tenancies = Tenancy.objects.filter(organisation=organisation).exclude(status=Tenancy.Status.CANCELLED)
    joint = (
        open_tenancies.filter(kind=Tenancy.Kind.JOINT, property__name=JOINT_HOUSE).order_by("-start_date").first()
        or open_tenancies.filter(kind=Tenancy.Kind.JOINT).order_by("-start_date", "id").first()
    )
    if joint is not None and not SignatureRequest.objects.filter(tenancy=joint).exists():
        _completed_signature(joint, landlord)
        counts["signature_requests"] += 1
    individual = open_tenancies.filter(kind=Tenancy.Kind.INDIVIDUAL).order_by("property__name", "id").first()
    if individual is not None and not SignatureRequest.objects.filter(tenancy=individual).exists():
        _pending_signature(individual, landlord)
        counts["signature_requests"] += 1
    return counts


def _landlord(organisation):
    membership = (
        Membership.objects.filter(organisation=organisation, role=Membership.Role.OWNER)
        .select_related("user")
        .order_by("created_at")
        .first()
    )
    return membership.user if membership else None


def _agreement(tenancy, landlord, created_at):
    organisation = tenancy.organisation
    context = {
        "organisation": organisation,
        "property": tenancy.property,
        "tenancy": tenancy,
        "members": list(tenancy.members.select_related("tenant", "room")),
    }
    title = f"Tenancy agreement {tenancy.academic_year}".strip()
    if tenancy.kind == Tenancy.Kind.INDIVIDUAL:
        title = f"{title}: {', '.join(m.tenant.full_name for m in context['members'])}"
    document = upload_document(
        organisation=organisation,
        file=ContentFile(render_pdf("documents/demo/tenancy_agreement.html", context), name=f"{slugify(title)}.pdf"),
        title=title,
        kind=Document.Kind.TENANCY_AGREEMENT,
        tenancy=tenancy,
        uploaded_by=landlord,
    )
    Document.objects.filter(pk=document.pk).update(created_at=created_at)
    return document


def _sent_time(tenancy, days_before_start):
    sent = timezone.make_aware(datetime.combine(tenancy.start_date - timedelta(days=days_before_start), time(10, 5)))
    return min(sent, timezone.now() - timedelta(days=3))


def _landlord_details(landlord, organisation):
    if landlord is None:
        return organisation.name, organisation.contact_email
    return landlord.get_full_name() or organisation.name, landlord.email


def _completed_signature(tenancy, landlord):
    sent_at = _sent_time(tenancy, 16)
    name, email = _landlord_details(landlord, tenancy.organisation)
    sig = signing.create_signature_request(
        tenancy=tenancy,
        document=_agreement(tenancy, landlord, sent_at - timedelta(minutes=20)),
        created_by=landlord,
        landlord_name=name,
        landlord_email=email,
        message="Here's the lease for next year. Have a read and sign when you're ready.",
        send=True,
        email=False,
        now=sent_at,
    )
    parties = list(sig.parties.all())
    for index, party in enumerate(parties):
        signed_at = sent_at + timedelta(hours=2 + index * 9, minutes=17 * index % 60)
        SignatureParty.objects.filter(pk=party.pk).update(
            sent_count=1 if party.email else 0,
            last_sent_at=sent_at if party.email else None,
            viewed_at=signed_at - timedelta(minutes=7),
        )
        party.refresh_from_db()
        signing.sign(
            party,
            typed_name=party.name,
            consent=True,
            ip_address=f"203.0.113.{24 + index}",
            user_agent=DEMO_BROWSERS[index % len(DEMO_BROWSERS)],
            notify=False,
            now=signed_at,
        )
    sig.refresh_from_db()
    if sig.certificate_id:
        Document.objects.filter(pk=sig.certificate_id).update(created_at=sig.completed_at)
    return sig


def _pending_signature(tenancy, landlord):
    sent_at = timezone.now() - timedelta(days=2, hours=3)
    name, email = _landlord_details(landlord, tenancy.organisation)
    sig = signing.create_signature_request(
        tenancy=tenancy,
        document=_agreement(tenancy, landlord, sent_at - timedelta(minutes=30)),
        created_by=landlord,
        landlord_name=name,
        landlord_email=email,
        send=True,
        email=False,
        now=sent_at,
    )
    sig.parties.exclude(email="").update(sent_count=1, last_sent_at=sent_at)
    sig.parties.filter(role=SignatureParty.Role.TENANT).update(viewed_at=sent_at + timedelta(hours=5))
    return sig
