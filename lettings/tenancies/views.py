"""Landlord pages for tenancies: list, one-page create, detail, edit, status changes and housemates.

Tenant and invitation pages are in ``tenant_views``. Rules live in ``tenancies.services``; these
views only fetch (always scoped to ``request.organisation``), validate and redirect.
"""

from datetime import date

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.mixins import can_edit, landlord_required
from core.utils import academic_year_label, format_eur, money, today
from properties.models import Property

from . import services
from .forms import (
    AddMemberForm,
    EndTenancyForm,
    ReplaceMemberForm,
    RTBForm,
    TenancyEdit,
    TenancyFilterForm,
    TenancySetup,
)
from .models import Tenancy, TenancyMember, TenantInvitation
from .services import TenancyError

PAGE_SIZE = 50


def _render(request, template, context):
    context.setdefault("can_edit", can_edit(request))
    return render(request, template, context)


def _get_tenancy(request, pk):
    return get_object_or_404(
        Tenancy.objects.select_related("property", "organisation"), pk=pk, organisation=request.organisation
    )


def _get_member(tenancy, member_pk):
    return get_object_or_404(TenancyMember.objects.select_related("tenant", "room", "tenancy"), pk=member_pk, tenancy=tenancy)


def statement_url(member):
    """Link to the ledger's statement for a member, once the ledger module provides that page."""
    try:
        return reverse("ledger:member_statement", args=[member.pk])
    except NoReverseMatch:
        return None


def portal_state(tenant, now=None):
    """Like services.portal_status, but from prefetched ``tenant.invitations``."""
    if tenant.user_id:
        return "active"
    now = now or timezone.now()
    if any(inv.accepted_at is None and inv.expires_at > now for inv in tenant.invitations.all()):
        return "invited"
    return "none"


# --- List and create ----------------------------------------------------------------------------


@landlord_required
def tenancy_list(request):
    org = request.organisation
    filters = TenancyFilterForm(request.GET or None, organisation=org)
    members = TenancyMember.objects.select_related("tenant").order_by("room__sort_order", "id")
    tenancies = filters.filter(
        Tenancy.objects.filter(organisation=org)
        .select_related("property")
        .prefetch_related(Prefetch("members", queryset=members))
        .order_by("-start_date", "property__name", "pk")
    )
    page = Paginator(tenancies, PAGE_SIZE).get_page(request.GET.get("page"))
    on = today()
    for tenancy in page:
        tenancy.badge_status = services.display_status(tenancy, on)
    filtered = bool(filters.is_bound and any(filters.data.get(k) for k in ("status", "year", "property")))
    return _render(
        request,
        "tenancies/tenancy_list.html",
        {
            "title": "Tenancies",
            "filters": filters,
            "page": page,
            "filtered": filtered,
            "has_properties": Property.objects.filter(organisation=org, is_active=True).exists(),
        },
    )


@landlord_required
def tenancy_create(request):
    org = request.organisation
    prop = None
    property_id = request.GET.get("property")
    if property_id and property_id.isdigit():
        prop = Property.objects.filter(organisation=org, is_active=True, pk=property_id).first()
    on = today()
    year = request.GET.get("year", "")
    if year.isdigit() and 2000 <= int(year) <= 2100:
        on = date(int(year), 9, 1)
    setup = TenancySetup(org, request.POST if request.method == "POST" else None, property=prop, on=on)
    if request.method == "POST" and setup.is_valid():
        tenancies = services.create_tenancies(**setup.plan())
        if len(tenancies) == 1:
            messages.success(request, "Tenancy saved as a draft. Check the details, then activate it.")
            return redirect("tenancies:detail", tenancies[0].pk)
        messages.success(request, f"Created {len(tenancies)} room leases as drafts. Activate each one when it's ready.")
        return redirect(f"{reverse('tenancies:list')}?property={tenancies[0].property_id}&status=draft")
    current_start = int(academic_year_label(today())[:4])
    shown_start = int(academic_year_label(on)[:4])
    other_start = current_start + 1 if shown_start == current_start else current_start
    return _render(
        request,
        "tenancies/tenancy_create.html",
        {
            "title": "New tenancy",
            "setup": setup,
            "form": setup.form,
            "members": setup.members,
            "prop": prop,
            "has_properties": Property.objects.filter(organisation=org, is_active=True).exists(),
            "year_label": academic_year_label(on),
            "other_year": other_start,
            "other_year_label": academic_year_label(date(other_start, 9, 1)),
        },
    )


# --- Detail ------------------------------------------------------------------------------------


@landlord_required
def tenancy_detail(request, pk):
    tenancy = _get_tenancy(request, pk)
    members = list(
        tenancy.members.select_related("tenant", "room")
        .prefetch_related(Prefetch("tenant__invitations", queryset=TenantInvitation.objects.order_by("-created_at")))
        .order_by("room__sort_order", "id")
    )
    balances = {}
    if tenancy.status in (Tenancy.Status.ACTIVE, Tenancy.Status.ENDED):
        from ledger.services import tenancy_balances

        balances = {b.member.pk: b for b in tenancy_balances(tenancy)}
    lineup = {m.pk for m in services.final_lineup(tenancy, members)}
    now = timezone.now()
    rows = [
        {
            "member": m,
            "balance": balances.get(m.pk),
            "statement_url": statement_url(m),
            "portal": portal_state(m.tenant, now),
            "left": m.pk not in lineup,
        }
        for m in members
    ]
    status = tenancy.status
    on = today()
    editable = services.is_editable(tenancy)
    lineup_members = [m for m in members if m.pk in lineup]
    individual_full = tenancy.kind == Tenancy.Kind.INDIVIDUAL and bool(lineup_members)
    can_replace = status == Tenancy.Status.ACTIVE and tenancy.end_date > on
    can_remove_member = editable and len(members) > 1
    return _render(
        request,
        "tenancies/tenancy_detail.html",
        {
            "title": str(tenancy),
            "tenancy": tenancy,
            "rows": rows,
            "badge_status": services.display_status(tenancy, on),
            "warnings": services.compliance_warnings(tenancy) + services.occupancy_warnings(tenancy),
            "rtb_form": RTBForm(instance=tenancy),
            "editable": editable,
            "finished": status == Tenancy.Status.ACTIVE and tenancy.end_date < on,
            "lineup_rent": money(sum((m.rent_share for m in lineup_members), start=money(0))),
            "lineup_deposit": money(sum((m.deposit_share for m in lineup_members), start=money(0))),
            "has_balances": bool(balances),
            "can_add_member": status in (*services.PRE_START, Tenancy.Status.ACTIVE) and not individual_full,
            "can_remove_member": can_remove_member,
            "can_replace": can_replace,
            "show_actions": can_edit(request) and (can_replace or can_remove_member),
        },
    )


# --- Edit and RTB --------------------------------------------------------------------------------


@landlord_required
def tenancy_edit(request, pk):
    tenancy = _get_tenancy(request, pk)
    if tenancy.status == Tenancy.Status.CANCELLED:
        messages.info(request, "Cancelled tenancies can't be changed.")
        return redirect("tenancies:detail", tenancy.pk)
    edit = TenancyEdit(tenancy, request.POST if request.method == "POST" else None)
    if request.method == "POST" and edit.is_valid():
        edit.save()
        messages.success(request, "Tenancy updated.")
        return redirect("tenancies:detail", tenancy.pk)
    return _render(
        request,
        "tenancies/tenancy_edit.html",
        {"title": f"Edit {tenancy}", "tenancy": tenancy, "edit": edit, "form": edit.form, "members": edit.members},
    )


@landlord_required
@require_POST
def tenancy_rtb(request, pk):
    tenancy = _get_tenancy(request, pk)
    form = RTBForm(request.POST, instance=tenancy)
    if tenancy.status == Tenancy.Status.CANCELLED:
        messages.error(request, "Cancelled tenancies can't be changed.")
    elif form.is_valid():
        form.save()
        messages.success(request, "RTB registration saved.")
    else:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
    return redirect("tenancies:detail", tenancy.pk)


# --- Status changes ------------------------------------------------------------------------------


@landlord_required
def tenancy_activate(request, pk):
    tenancy = _get_tenancy(request, pk)
    if request.method == "POST":
        try:
            services.activate_with_checks(tenancy)
        except TenancyError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Tenancy activated. Rent and deposit charges have been created.")
        return redirect("tenancies:detail", tenancy.pk)
    if tenancy.status not in services.PRE_START:
        messages.info(request, "This tenancy has already been activated.")
        return redirect("tenancies:detail", tenancy.pk)
    return _render(
        request,
        "tenancies/tenancy_activate.html",
        {
            "title": "Activate tenancy",
            "tenancy": tenancy,
            "preview": services.activation_preview(tenancy),
            "problems": services.activation_problems(tenancy),
            "warnings": services.compliance_warnings(tenancy) + services.occupancy_warnings(tenancy),
        },
    )


@landlord_required
@require_POST
def tenancy_mark_awaiting(request, pk):
    tenancy = _get_tenancy(request, pk)
    try:
        services.mark_awaiting_signature(tenancy)
    except TenancyError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Marked as awaiting signature. Activate it once the lease is signed.")
    return redirect("tenancies:detail", tenancy.pk)


@landlord_required
@require_POST
def tenancy_cancel(request, pk):
    tenancy = _get_tenancy(request, pk)
    try:
        services.cancel_tenancy(tenancy)
    except TenancyError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Tenancy cancelled.")
    return redirect("tenancies:detail", tenancy.pk)


@landlord_required
def tenancy_end(request, pk):
    tenancy = _get_tenancy(request, pk)
    if tenancy.status != Tenancy.Status.ACTIVE:
        messages.info(request, "Only an active tenancy can be ended.")
        return redirect("tenancies:detail", tenancy.pk)
    scheduled_end = tenancy.end_date
    form = EndTenancyForm(request.POST or None, tenancy=tenancy)
    if request.method == "POST" and form.is_valid():
        try:
            change = services.end_tenancy(tenancy, form.cleaned_data["last_day"])
        except TenancyError as exc:
            form.add_error("last_day", str(exc))
        else:
            if tenancy.status == Tenancy.Status.ENDED:
                text = "Tenancy ended."
            else:
                text = f"The tenancy now ends on {tenancy.end_date:%d %b %Y} and stays active until then."
            if change.removed:
                text += (
                    f" {change.removed} rent charge{'s' if change.removed != 1 else ''} after the last day "
                    "were removed and the final period is charged pro rata."
                )
            messages.success(request, text)
            return redirect("tenancies:detail", tenancy.pk)
    return _render(
        request,
        "tenancies/tenancy_end.html",
        {"title": "End tenancy", "tenancy": tenancy, "form": form, "scheduled_end": scheduled_end},
    )


# --- Housemates ------------------------------------------------------------------------------------


@landlord_required
def member_add(request, pk):
    tenancy = _get_tenancy(request, pk)
    if tenancy.status not in (*services.PRE_START, Tenancy.Status.ACTIVE):
        messages.info(request, "Tenants can't be added to an ended or cancelled tenancy.")
        return redirect("tenancies:detail", tenancy.pk)
    if tenancy.kind == Tenancy.Kind.INDIVIDUAL and services.final_lineup(tenancy):
        messages.info(request, "A room lease is for one tenant. Set up a separate room lease for anyone else.")
        return redirect("tenancies:detail", tenancy.pk)
    form = AddMemberForm(request.POST or None, tenancy=tenancy)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            with transaction.atomic():
                member = services.add_member(
                    tenancy,
                    tenant=form.resolve_tenant(),
                    room=data.get("room"),
                    rent_share=data.get("rent_share") or 0,
                    deposit_share=data.get("deposit_share") or 0,
                    move_in_date=data.get("move_in_date"),
                    is_lead=data.get("is_lead", False),
                    split_rent_equally=data.get("split_rent_equally", False),
                )
        except TenancyError as exc:
            form.add_error(None, str(exc))
        else:
            text = f"Added {member.tenant.full_name}."
            if tenancy.status == Tenancy.Status.ACTIVE:
                text += " Their deposit and rent from their move-in date have been charged."
            messages.success(request, text)
            return redirect("tenancies:detail", tenancy.pk)
    return _render(
        request,
        "tenancies/member_add.html",
        {"title": "Add a tenant", "tenancy": tenancy, "form": form},
    )


@landlord_required
@require_POST
def member_remove(request, pk, member_pk):
    tenancy = _get_tenancy(request, pk)
    member = _get_member(tenancy, member_pk)
    name = member.tenant.full_name
    try:
        services.remove_member(member)
    except TenancyError as exc:
        messages.error(request, str(exc))
    else:
        tenancy.refresh_from_db()
        messages.success(
            request,
            f"Removed {name}. The rent is now {format_eur(tenancy.rent_amount)} a period; edit the tenancy to "
            "split it differently.",
        )
    return redirect("tenancies:detail", tenancy.pk)


@landlord_required
def member_replace(request, pk, member_pk):
    tenancy = _get_tenancy(request, pk)
    member = _get_member(tenancy, member_pk)
    if tenancy.status != Tenancy.Status.ACTIVE or member.move_out_date is not None:
        messages.info(request, "Only someone still living in an active tenancy can be marked as leaving.")
        return redirect("tenancies:detail", tenancy.pk)
    form = ReplaceMemberForm(request.POST or None, member=member)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            with transaction.atomic():
                replacement = form.replacement(form.resolve_tenant()) if form.has_replacement else None
                new_member = services.replace_member(
                    member, move_out_date=data["move_out_date"], replacement=replacement
                )
        except TenancyError as exc:
            form.add_error(None, str(exc))
        else:
            text = f"{member.tenant.full_name}'s rent stops after {data['move_out_date']:%d %b %Y}."
            if new_member is not None:
                text += f" {new_member.tenant.full_name} joins from {new_member.start_date:%d %b %Y}."
            messages.success(request, text)
            return redirect("tenancies:detail", tenancy.pk)
    return _render(
        request,
        "tenancies/member_replace.html",
        {"title": f"{member.tenant.full_name} is leaving", "tenancy": tenancy, "member": member, "form": form},
    )
