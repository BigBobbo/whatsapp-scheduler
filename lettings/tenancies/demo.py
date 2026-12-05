"""Demo tenant details for the demo organisation: guarantors, emergency contacts, WhatsApp consent,
RTB registration dates, a portal invitation waiting to be accepted, and next year's draft joint
lease for 7 Distillery Lane (with new tenants). Safe to run more than once. No emails are sent.

    from tenancies import demo
    demo.seed(organisation)
"""

from datetime import timedelta

from django.utils import timezone

from core.utils import today

from . import services
from .models import Guarantor, Tenancy, Tenant

NEXT_YEAR_HOUSE = "7 Distillery Lane"
NEXT_YEAR_TENANTS = [
    ("Méabh", "Brennan", "University of Galway", "Law"),
    ("Pádraig", "Healy", "University of Galway", "Engineering"),
    ("Clodagh", "Nolan", "ATU Galway", "Design"),
    ("Rory", "Daly", "University of Galway", "Commerce"),
]


def seed(organisation) -> dict:
    counts = {"guarantors": 0, "consents": 0, "invitations": 0, "draft_tenancies": 0}
    now = timezone.now()
    # Next academic year's lease for one house, still a draft.
    house = organisation.properties.filter(name=NEXT_YEAR_HOUSE).first()
    start, end = services.academic_year_dates(today())
    start, end = start.replace(year=start.year + 1), end.replace(year=end.year + 1)
    if house is not None and not house.tenancies.filter(start_date=start).exists():
        members = []
        for (first, last, college, course), room in zip(NEXT_YEAR_TENANTS, house.rooms.order_by("sort_order")):
            tenant, _ = Tenant.objects.get_or_create(
                organisation=organisation,
                first_name=first,
                last_name=last,
                defaults={
                    "email": f"{last.lower()}.{start.year}@example.com",
                    "college": college,
                    "course": course,
                },
            )
            members.append({"tenant": tenant, "room": room})
        if members:
            rent = house.tenancies.order_by("-start_date").values_list("rent_amount", flat=True).first()
            services.create_tenancy(
                property=house,
                kind=Tenancy.Kind.JOINT,
                start_date=start,
                end_date=end,
                rent_amount=rent or len(members) * 700,
                deposit_amount=rent or len(members) * 700,
                members=members,
            )
            counts["draft_tenancies"] += 1
    tenants = list(Tenant.objects.filter(organisation=organisation).order_by("pk"))
    for index, tenant in enumerate(tenants):
        changed = []
        if not tenant.emergency_contact_name:
            tenant.emergency_contact_name = f"Parent of {tenant.first_name}"
            tenant.emergency_contact_phone = f"+3538700{tenant.pk:05d}"
            changed += ["emergency_contact_name", "emergency_contact_phone"]
        if tenant.preferred_channel == Tenant.Channel.WHATSAPP and not tenant.whatsapp_opt_in:
            tenant.whatsapp_opt_in = True
            tenant.whatsapp_opt_in_at = now - timedelta(days=100)
            tenant.whatsapp_opt_in_source = "Ticked the WhatsApp box on the lease"
            changed += ["whatsapp_opt_in", "whatsapp_opt_in_at", "whatsapp_opt_in_source"]
            counts["consents"] += 1
        if changed:
            tenant.save(update_fields=changed)
        if index % 2 == 0 and not tenant.guarantors.exists():
            Guarantor.objects.create(
                tenant=tenant,
                name=f"Pat {tenant.last_name}",
                relationship="Parent",
                email=f"pat.{tenant.pk}@example.com",
                phone=f"+3538610{tenant.pk:05d}",
                address="Fictional address, Co. Kerry",
            )
            counts["guarantors"] += 1

    for tenancy in Tenancy.objects.filter(organisation=organisation, rtb_registered_on__isnull=True).exclude(
        rtb_registration_number=""
    ):
        tenancy.rtb_registered_on = tenancy.start_date + timedelta(days=14)
        tenancy.save(update_fields=["rtb_registered_on"])

    # One tenant has been invited to the portal but hasn't set up their login yet.
    invitee = next((t for t in tenants if t.email and t.user_id is None and t.first_name != "Aoife"), None)
    if invitee is not None and services.pending_invitation(invitee) is None:
        services.invite_tenant(invitee, send=False)
        counts["invitations"] += 1

    return counts
