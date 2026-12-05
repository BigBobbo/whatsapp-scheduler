"""Numbers and to-do items for the landlord dashboard. Built from the owning apps' services."""

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.utils.dateformat import format as date_format

from core.utils import ZERO, today
from ledger.links import optional_url
from ledger.models import Payment
from ledger.services import (
    CollectionSummary,
    arrears,
    collection_summary,
    open_rent_due_between,
    scheduled_rent,
    with_allocated,
)
from properties.models import Property, Room
from tenancies.models import Tenancy
from tenancies.services import active_members, compliance_warnings

ENDING_SOON_DAYS = 60
DUE_SOON_DAYS = 7


@dataclass
class AttentionItem:
    tenancy: Tenancy
    message: str
    url: str | None = None
    label: str = "Check"  # short badge text
    status: str = "pending"  # badge colour key for {% badge %}: urgent (red), pending (amber), held (blue)


@dataclass
class SetupStep:
    title: str
    description: str
    done: bool
    url: str | None


@dataclass
class DashboardData:
    on: date
    collection: CollectionSummary
    arrears_total: Decimal = ZERO
    arrears_count: int = 0
    top_arrears: list = field(default_factory=list)  # MemberBalance, most overdue first
    rooms_total: int = 0
    rooms_occupied: int = 0
    due_soon_total: Decimal = ZERO
    due_soon_count: int = 0  # tenants with rent falling due in the next DUE_SOON_DAYS days
    recent_payments: list = field(default_factory=list)
    attention: list = field(default_factory=list)
    setup_steps: list = field(default_factory=list)
    has_tenancies: bool = False

    @property
    def occupancy_percent(self) -> int:
        if not self.rooms_total:
            return 0
        return round(self.rooms_occupied * 100 / self.rooms_total)

    @property
    def next_setup_step(self) -> int | None:
        """Index of the first step still to do (highlighted in the checklist)."""
        return next((i for i, step in enumerate(self.setup_steps) if not step.done), None)


def setup_steps(organisation) -> list[SetupStep]:
    """The three things a new landlord needs to do before rent can be tracked."""
    return [
        SetupStep(
            "Add your bank details",
            "Tenants see your IBAN with their own payment reference, so rent can be matched automatically.",
            bool(organisation.iban),
            optional_url("accounts:organisation"),
        ),
        SetupStep(
            "Add a property",
            "Each house and its rooms.",
            Property.objects.filter(organisation=organisation).exists(),
            optional_url("properties:create") or optional_url("properties:list"),
        ),
        SetupStep(
            "Create a tenancy",
            "Add the tenants, rent and dates. Their rent schedule is created when you activate it.",
            Tenancy.objects.filter(organisation=organisation).exists(),
            optional_url("tenancies:create") or optional_url("tenancies:list"),
        ),
    ]


def attention_items(organisation, on: date) -> list[AttentionItem]:
    """Tenancies that need the landlord: compliance gaps, upcoming ends, unscheduled rent."""
    items = []
    tenancies = (
        Tenancy.objects.filter(
            organisation=organisation,
            status__in=[Tenancy.Status.DRAFT, Tenancy.Status.AWAITING_SIGNATURE, Tenancy.Status.ACTIVE],
        )
        .select_related("property")
        .prefetch_related("members__tenant")
        .order_by("property__name", "start_date")
    )
    ending_by = on + timedelta(days=ENDING_SOON_DAYS)
    for tenancy in tenancies:
        url = optional_url("tenancies:detail", tenancy.pk)
        for warning in compliance_warnings(tenancy):
            status = "urgent" if "RTB" in warning else "pending"
            items.append(AttentionItem(tenancy, warning, url, "Compliance", status))
        if tenancy.status == Tenancy.Status.ACTIVE and on <= tenancy.end_date <= ending_by:
            days = (tenancy.end_date - on).days
            when = "today" if days == 0 else f"in {days} day{'s' if days != 1 else ''}"
            items.append(
                AttentionItem(
                    tenancy,
                    f"Ends {when} ({date_format(tenancy.end_date, 'j M Y')}). Plan renewals or the next letting.",
                    url,
                    "Ending soon",
                    "held",
                )
            )
        if tenancy.rent_frequency == Tenancy.Frequency.CUSTOM and scheduled_rent(tenancy) <= 0:
            items.append(
                AttentionItem(
                    tenancy,
                    "Rent is paid in instalments but none are scheduled yet.",
                    optional_url("ledger:instalments", tenancy.pk),
                    "Rent",
                    "pending",
                )
            )
    return items


def dashboard_data(organisation, on: date | None = None) -> DashboardData:
    on = on or today()
    data = DashboardData(on=on, collection=collection_summary(organisation, on))
    data.setup_steps = setup_steps(organisation)
    data.has_tenancies = data.setup_steps[2].done
    if not data.has_tenancies:
        return data

    owing = arrears(organisation, on)
    data.arrears_total = sum((b.outstanding for b in owing), start=ZERO)
    data.arrears_count = len(owing)
    data.top_arrears = owing[:5]

    rooms = Room.objects.filter(property__organisation=organisation, property__is_active=True, is_active=True)
    data.rooms_total = rooms.count()
    data.rooms_occupied = (
        active_members(organisation=organisation, on=on).filter(room__in=rooms).values("room").distinct().count()
    )

    # From tomorrow: anything due today is already in "owed today".
    due = open_rent_due_between(organisation, on + timedelta(days=1), on + timedelta(days=DUE_SOON_DAYS))
    data.due_soon_total = sum((c.amount - c.paid for c in due), start=ZERO)
    data.due_soon_count = len({c.member_id for c in due})

    data.recent_payments = list(
        with_allocated(Payment.objects.filter(organisation=organisation))
        .select_related("member__tenant", "member__room", "member__tenancy__property", "tenancy__property")
        .order_by("-received_on", "-id")[:10]
    )
    data.attention = attention_items(organisation, on)
    return data
