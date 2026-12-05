"""Tenant portal helpers.

Read-only adapters over the other apps' services, shaped for tenant-facing pages, plus the one
thing a tenant changes about themselves here: their contact settings (``update_contact_settings``).

Every function takes the tenant's own ``TenancyMember`` (or their memberships from
``request.tenant_members``), so nothing here can reach another tenant's data. The rules live in
the owning apps (ledger, utilities, deposits, documents, maintenance, messaging, tenancies): use
their services, never re-derive the rules here.

Public API
----------
``use_selected_member(request)`` / ``choose_member(request, member_id)``  the tenancy switcher
``member_timing(member)`` / ``membership_label(member)`` / ``ordered_memberships(members)``
``pay_details(member)``          bank details and the tenant's payment reference
``next_payment(member)``         the next date money is due, and how much
``rent_label(member)``           "€650.00 a month"
``statement_lines(member)``      statement to date with a running balance (housemates by first name)
``charges_for(member)`` / ``payments_for(member)``
``housemates(member)``           first names of the other tenants on a joint lease
``pending_signatures(members)``  documents waiting for the tenant's signature, on any tenancy
``landlord_messages(tenant)``    messages the landlord sent (an email copy replaces a failed WhatsApp)
``find_document(members, pk)`` / ``find_request(members, pk)``  access-checked lookups
``update_contact_settings(tenant, ...)``  phone, preferred channel, emergency contact, WhatsApp consent
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from django.db import transaction
from django.db.models import Exists, OuterRef

from core.utils import ZERO, daterange_overlap, money, today
from ledger.models import Charge, Payment
from ledger.services import open_charges, statement, with_allocated, with_paid
from tenancies.models import Tenancy, TenancyMember, Tenant

# Session key for the tenancy a tenant picked with the switcher.
SESSION_KEY = "portal_member_id"
# Recorded as ``Tenant.whatsapp_opt_in_source`` (and the consent event's source) for portal changes.
CONSENT_SOURCE = "portal"

CURRENT = "current"  # active, and the tenant has moved in
UPCOMING = "upcoming"  # active, starting later
SETTING_UP = "setting_up"  # draft or awaiting signature: the landlord hasn't activated it yet
PAST = "past"  # ended, or the tenant has moved out


def _day(d: date) -> str:
    """1 Sep 2026 (no leading zero)."""
    return f"{d.day} {d:%b %Y}"


# --- Which tenancy the portal shows -------------------------------------------------------------


def use_selected_member(request) -> TenancyMember:
    """The membership a portal page shows; also set as ``request.tenant_member`` (for the layout).

    ``tenant_required`` sets ``request.tenant_member`` to the tenant's current membership. A tenant
    with several (last year's and this year's) can pick another with ``choose_member``; the choice
    is kept in the session and only ever looked up among ``request.tenant_members``, so a stale or
    tampered value just falls back to the default.
    """
    wanted = request.session.get(SESSION_KEY)
    if wanted is not None:
        chosen = next((m for m in request.tenant_members if m.pk == wanted), None)
        if chosen is not None:
            request.tenant_member = chosen
        else:
            del request.session[SESSION_KEY]
    return request.tenant_member


def choose_member(request, member_id) -> TenancyMember | None:
    """Remember the tenant's choice of tenancy. Returns None if it isn't one of theirs."""
    try:
        member_id = int(member_id)
    except (TypeError, ValueError):
        return None
    member = next((m for m in request.tenant_members if m.pk == member_id), None)
    if member is not None:
        request.session[SESSION_KEY] = member.pk
        request.tenant_member = member
    return member


def member_by_id(members, pk) -> TenancyMember | None:
    """One of the tenant's own memberships by id (reusing the already-loaded rows)."""
    return next((m for m in members if m.pk == pk), None)


def member_timing(member: TenancyMember, on: date | None = None) -> str:
    """CURRENT, UPCOMING, SETTING_UP or PAST, by the tenant's own move-in and move-out dates."""
    on = on or today()
    tenancy = member.tenancy
    if tenancy.status in (Tenancy.Status.ENDED, Tenancy.Status.CANCELLED) or member.end_date < on:
        return PAST
    if tenancy.status != Tenancy.Status.ACTIVE:
        return SETTING_UP
    if member.start_date <= on:
        return CURRENT
    return UPCOMING


def membership_label(member: TenancyMember, on: date | None = None) -> str:
    """e.g. "14 College Road, 2026/27 (now)" for the tenancy switcher."""
    tenancy = member.tenancy
    period = tenancy.academic_year or f"{_day(member.start_date)} to {_day(member.end_date)}"
    note = {
        CURRENT: "now",
        UPCOMING: f"from {_day(member.start_date)}",
        SETTING_UP: "being set up",
        PAST: "ended",
    }[member_timing(member, on)]
    return f"{tenancy.property.name}, {period} ({note})"


def ordered_memberships(members, on: date | None = None) -> list[TenancyMember]:
    """Current first, then upcoming (soonest first), then past ones (most recent first)."""
    on = on or today()

    def key(member):
        timing = member_timing(member, on)
        if timing == PAST:
            return (2, -member.end_date.toordinal(), member.pk)
        return (0 if timing == CURRENT else 1, member.start_date.toordinal(), member.pk)

    return sorted(members, key=key)


# --- Paying rent --------------------------------------------------------------------------------


@dataclass(frozen=True)
class PayDetails:
    account_name: str
    iban: str  # compact, for copying into a banking app
    iban_display: str  # in groups of four, for reading
    bic: str
    reference: str  # the tenant's own payment reference

    @property
    def ready(self) -> bool:
        return bool(self.iban)


def pay_details(member: TenancyMember) -> PayDetails:
    organisation = member.tenancy.organisation
    return PayDetails(
        account_name=" ".join((organisation.bank_account_name or organisation.name).split()),
        iban="".join(organisation.iban.split()).upper(),
        iban_display=organisation.iban_display,
        bic="".join(organisation.bic.split()).upper(),
        reference=member.payment_reference,
    )


@dataclass
class NextPayment:
    due_date: date
    amount: Decimal  # still to pay on that date (anything paid ahead is taken off)
    charges: list = field(default_factory=list)


def next_payment(member: TenancyMember, on: date | None = None) -> NextPayment | None:
    """The next date something falls due (after ``on``) and the total still to pay that day."""
    on = on or today()
    upcoming = [c for c in open_charges(member) if c.due_date > on]
    if not upcoming:
        return None
    due = min(c.due_date for c in upcoming)
    charges = [c for c in upcoming if c.due_date == due]
    return NextPayment(due, sum((money(c.amount - c.paid) for c in charges), start=ZERO), charges)


def rent_label(member: TenancyMember) -> str:
    """The tenant's rent in words: "€650.00 a month", "€150.00 a week" or "€5,200.00 in instalments"."""
    amount = f"€{money(member.rent_share):,.2f}"
    frequency = member.tenancy.rent_frequency
    if frequency == Tenancy.Frequency.MONTHLY:
        return f"{amount} a month"
    if frequency == Tenancy.Frequency.WEEKLY:
        return f"{amount} a week"
    return f"{amount} in instalments"


def statement_lines(member: TenancyMember, on: date | None = None) -> list[dict]:
    """The ledger statement up to ``on`` (default today), oldest first, with a running balance.

    Charges that aren't due yet are left out (the schedule lists them): counting them would make the
    running balance look like money owed today. Adds ``abs_balance`` and ``in_credit`` to each line
    and names housemates by first name only.
    """
    on = on or today()
    lines = []
    for line in statement(member):
        if line["date"] > on:
            continue  # lines are in date order, so the running balance so far is unaffected
        line = dict(line)
        if line["kind"] in ("paid_by", "paid_for"):
            line["description"] = _shared_payment_description(line)
        line["abs_balance"] = abs(line["balance"])
        line["in_credit"] = line["balance"] < 0
        lines.append(line)
    return lines


def _shared_payment_description(line) -> str:
    allocation = line["object"]
    charge = allocation.charge
    if line["kind"] == "paid_for":
        return f"You paid for {charge.member.tenant.first_name}: {charge.description}"
    payment = allocation.payment
    payer = payment.member.tenant.first_name if payment.member_id else (payment.payer_name or "someone else")
    return f"Paid by {payer}: {charge.description}"


def charges_for(member: TenancyMember) -> list[Charge]:
    """Every charge on the tenant's account (rent, deposit, bills, fees), oldest first, with ``paid``."""
    return list(with_paid(Charge.objects.filter(member=member)).order_by("due_date", "id"))


def payments_for(member: TenancyMember) -> list[Payment]:
    """The tenant's own payments, newest first. ``from_bank`` is True when the payment was matched
    from the landlord's bank account (it has been seen landing there)."""
    from banking.models import BankTransaction

    matched = BankTransaction.objects.filter(payment=OuterRef("pk"))
    return list(
        with_allocated(Payment.objects.filter(member=member))
        .annotate(from_bank=Exists(matched))
        .order_by("-received_on", "-id")
    )


# --- The tenancy and the house ------------------------------------------------------------------


def housemates(member: TenancyMember, on: date | None = None) -> list[str]:
    """First names of the other tenants on a joint lease who overlap with this tenant's stay.

    Room leases are private, so they have no housemates here. On a current tenancy, anyone who has
    already moved out is left off.
    """
    tenancy = member.tenancy
    if tenancy.kind != Tenancy.Kind.JOINT:
        return []
    on = on or today()
    is_current = member_timing(member, on) == CURRENT
    others = sorted(
        tenancy.members.select_related("tenant", "room"),
        key=lambda m: (m.room is None, m.room.sort_order if m.room else 0, m.pk),  # same order on any database
    )
    names = []
    for other in others:
        if other.pk == member.pk:
            continue
        if daterange_overlap(other.start_date, other.end_date, member.start_date, member.end_date) is None:
            continue
        if is_current and other.end_date < on:
            continue
        names.append(other.tenant.first_name)
    return names


def can_report_problem(member: TenancyMember, on: date | None = None) -> bool:
    """Problems can be reported for a home the tenant lives in now or is about to move into."""
    return member_timing(member, on) != PAST


# --- Documents, signatures, requests and messages -----------------------------------------------


def pending_signatures(members) -> list:
    """Signature requests waiting for this tenant, across all their tenancies, oldest first.
    Each party has ``sign_url`` (from ``documents.services.pending_signatures_for_member``)."""
    from documents.services import pending_signatures_for_member

    seen, parties = set(), []
    for member in members:
        for party in pending_signatures_for_member(member):
            if party.pk not in seen:
                seen.add(party.pk)
                parties.append(party)
    parties.sort(key=lambda p: (p.request.sent_at or p.request.created_at, p.pk))
    return parties


def find_document(members, pk):
    """A document one of the tenant's memberships may see (see ``documents_for_member``), or None."""
    from documents.services import documents_for_member

    for member in members:
        document = documents_for_member(member).filter(pk=pk).first()
        if document is not None:
            return document
    return None


def find_request(members, pk):
    """``(request, member)`` for a maintenance request one of the memberships may see, else
    ``(None, None)``. The request carries ``public_updates`` (internal notes are never loaded)."""
    from maintenance.services import requests_for_member

    for member in members:
        job = requests_for_member(member).filter(pk=pk).first()
        if job is not None:
            return job, member
    return None, None


def landlord_messages(tenant: Tenant, limit: int = 50) -> list:
    """Messages the landlord sent this tenant, newest first. When a WhatsApp message failed and was
    emailed instead, only the email copy is listed."""
    from messaging.services import tenant_message_history

    messages = list(tenant_message_history(tenant, limit=limit))
    replaced = {m.fallback_for_id for m in messages if m.fallback_for_id}
    return [m for m in messages if m.pk not in replaced]


# --- Contact settings ---------------------------------------------------------------------------


@dataclass
class SettingsChange:
    fields: list = field(default_factory=list)  # Tenant fields that changed
    whatsapp: bool | None = None  # True: opted in now, False: opted out now, None: unchanged

    @property
    def changed(self) -> bool:
        return bool(self.fields) or self.whatsapp is not None


@transaction.atomic
def update_contact_settings(
    tenant: Tenant,
    *,
    phone: str,
    preferred_channel: str,
    emergency_contact_name: str,
    emergency_contact_phone: str,
    whatsapp_opt_in: bool,
    user=None,
    now=None,
) -> SettingsChange:
    """Save a tenant's own contact settings from the portal (values already validated).

    A change of WhatsApp consent goes through ``messaging.services.record_consent``, which sets
    ``whatsapp_opt_in``, ``whatsapp_opt_in_at`` and ``whatsapp_opt_in_source`` ("portal") and keeps
    an audit trail with the wording the tenant agreed to.
    """
    from messaging.services import opt_in_wording, record_consent

    if preferred_channel not in Tenant.Channel.values:
        raise ValueError("Unknown way of getting messages.")
    tenant = Tenant.objects.select_for_update().select_related("organisation").get(pk=tenant.pk)
    values = {
        "phone": phone,
        "preferred_channel": preferred_channel,
        "emergency_contact_name": emergency_contact_name,
        "emergency_contact_phone": emergency_contact_phone,
    }
    change = SettingsChange(fields=[name for name, value in values.items() if getattr(tenant, name) != value])
    for name in change.fields:
        setattr(tenant, name, values[name])
    if change.fields:
        tenant.save(update_fields=change.fields)
    wanted = bool(whatsapp_opt_in)
    if wanted != tenant.whatsapp_opt_in:
        record_consent(
            tenant,
            opted_in=wanted,
            source=CONSENT_SOURCE,
            user=user,
            now=now,
            wording=opt_in_wording(tenant.organisation) if wanted else "",
        )
        change.whatsapp = wanted
    return change
