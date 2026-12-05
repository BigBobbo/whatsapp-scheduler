"""Deposits: the register, each tenant's deposit (deductions, return, timeline) and a printable
itemised statement. Landlord views are scoped to ``request.organisation``; the tenant views only
ever show the signed-in tenant's own membership."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.mixins import can_edit, landlord_required, tenant_required
from core.utils import ZERO, format_eur, today
from ledger.models import Allocation
from tenancies.models import TenancyMember
from utilities.files import serve_file

from . import services
from .forms import DeductionForm, NotesForm, RegisterFilterForm, ReturnForm
from .models import DepositDeduction, DepositRecord


def _get_member(request, pk) -> TenancyMember:
    return get_object_or_404(
        TenancyMember.objects.select_related("tenant", "room", "tenancy", "tenancy__property", "tenancy__organisation"),
        pk=pk,
        tenancy__organisation=request.organisation,
    )


def _flash_error(request, exc: ValidationError):
    messages.error(request, " ".join(exc.messages))


# --- Register ---------------------------------------------------------------------------------------


@landlord_required
def home(request):
    org = request.organisation
    filters = RegisterFilterForm(request.GET or None, organisation=org)
    prop = status = year = None
    if filters.is_bound and filters.is_valid():
        prop = filters.cleaned_data["property"]
        status = filters.cleaned_data["status"] or None
        year = filters.cleaned_data["year"] or None
    rows = services.register(org, property=prop, status=status, academic_year=year)
    everything = rows if not (prop or status or year) else services.register(org)
    awaiting = [r for r in everything if r.status == DepositRecord.Status.AWAITING]
    context = {
        "title": "Deposits",
        "filters": filters,
        "is_filtered": bool(prop or status or year),
        "rows": rows,
        "totals": {
            "due": sum((r.due for r in rows), start=ZERO),
            "paid": sum((r.paid for r in rows), start=ZERO),
            "held": sum((r.held for r in rows), start=ZERO),
        },
        "stats": {
            "held": sum((r.held for r in everything), start=ZERO),
            "held_count": sum(1 for r in everything if r.held > 0),
            "awaiting_count": len(awaiting),
            "awaiting_amount": sum((r.outstanding for r in awaiting), start=ZERO),
            "disputed": sum(1 for r in everything if r.status == DepositRecord.Status.DISPUTED),
        },
        "queue": services.end_of_term_queue(org),
        "queue_days": services.QUEUE_DAYS,
        "has_any": bool(everything),
    }
    return render(request, "deposits/home.html", context)


# --- One tenant's deposit ----------------------------------------------------------------------------


def _render_detail(request, member, *, deduction_form=None, return_form=None, status=200):
    position = services.deposit_status(member)
    record = position.record
    deductions = list(record.deductions.select_related("charge", "payment")) if record else []
    editable = can_edit(request)
    context = {
        "title": f"Deposit · {member.tenant.full_name}",
        "member": member,
        "tenancy": member.tenancy,
        "position": position,
        "record": record,
        "deductions": deductions,
        "timeline": services.timeline(position),
        "cap_warning": services.deposit_cap_warning(position),
        "can_edit": editable,
        "leaves_on": member.end_date,
        "has_ended": member.end_date < today(),
    }
    if editable and not position.is_settled and position.paid > 0:
        context["deduction_form"] = deduction_form or DeductionForm(member=member)
        context["return_form"] = return_form or ReturnForm(
            initial={"amount": position.to_return, "returned_on": today(), "method": "bank_transfer"}
        )
    if editable and position.status != services.NO_DEPOSIT:
        context["notes_form"] = NotesForm(instance=record)
    return render(request, "deposits/detail.html", context, status=status)


@landlord_required
def detail(request, pk):
    return _render_detail(request, _get_member(request, pk))


@landlord_required
@require_POST
def deduction_add(request, pk):
    member = _get_member(request, pk)
    form = DeductionForm(request.POST, request.FILES, member=member)
    if not form.is_valid():
        return _render_detail(request, member, deduction_form=form, status=400)
    record = services.sync_record(member)
    if record is None:
        messages.error(request, "There's no deposit on this tenancy, so there's nothing to deduct from.")
        return redirect("deposits:detail", pk=member.pk)
    try:
        deduction = services.add_deduction(
            record,
            reason=form.cleaned_data["reason"],
            amount=form.cleaned_data["amount"],
            evidence=form.cleaned_data.get("evidence") or None,
            charge=form.cleaned_data.get("charge"),
            user=request.user,
        )
    except ValidationError as exc:
        form.add_error(None, exc)
        return _render_detail(request, member, deduction_form=form, status=400)
    messages.success(request, f"Deduction of {format_eur(deduction.amount)} added.")
    return redirect("deposits:detail", pk=member.pk)


@landlord_required
@require_POST
def deduction_delete(request, pk):
    deduction = get_object_or_404(
        DepositDeduction.objects.select_related("record"),
        pk=pk,
        record__member__tenancy__organisation=request.organisation,
    )
    member_pk = deduction.record.member_id
    try:
        services.remove_deduction(deduction)
    except ValidationError as exc:
        _flash_error(request, exc)
    else:
        messages.success(request, "Deduction removed.")
    return redirect("deposits:detail", pk=member_pk)


@landlord_required
def deduction_evidence(request, pk):
    deduction = get_object_or_404(
        DepositDeduction, pk=pk, record__member__tenancy__organisation=request.organisation
    )
    return serve_file(deduction.evidence)


@landlord_required
@require_POST
def propose(request, pk):
    member = _get_member(request, pk)
    try:
        position = services.propose_return(member)
    except ValidationError as exc:
        _flash_error(request, exc)
    else:
        messages.success(
            request,
            f"Return of {format_eur(position.to_return)} proposed. {member.tenant.first_name} can now see the "
            "itemised deductions in their portal.",
        )
    return redirect("deposits:detail", pk=member.pk)


@landlord_required
@require_POST
def record_return(request, pk):
    member = _get_member(request, pk)
    form = ReturnForm(request.POST)
    if not form.is_valid():
        return _render_detail(request, member, return_form=form, status=400)
    record = services.sync_record(member)
    if record is None:
        messages.error(request, "There's no deposit on this tenancy, so there's nothing to return.")
        return redirect("deposits:detail", pk=member.pk)
    try:
        record = services.mark_returned(
            record,
            form.cleaned_data["amount"],
            form.cleaned_data["returned_on"],
            form.cleaned_data["method"],
            user=request.user,
        )
    except ValidationError as exc:
        form.add_error(None, exc)
        return _render_detail(request, member, return_form=form, status=400)
    messages.success(
        request,
        f"Return of {format_eur(record.returned_amount)} recorded. The itemised statement is ready to share.",
    )
    return redirect("deposits:detail", pk=member.pk)


@landlord_required
@require_POST
def dispute(request, pk):
    member = _get_member(request, pk)
    record = services.sync_record(member)
    if record is None:
        messages.error(request, "There's no deposit on this tenancy.")
    else:
        services.mark_disputed(record)
        messages.success(request, "Marked as disputed. Keep your evidence: the RTB may ask for it.")
    return redirect("deposits:detail", pk=member.pk)


@landlord_required
@require_POST
def reopen(request, pk):
    member = _get_member(request, pk)
    record = DepositRecord.objects.filter(member=member).first()
    if record is None:
        messages.error(request, "There's nothing to reopen.")
        return redirect("deposits:detail", pk=member.pk)
    try:
        services.reopen_record(record)
    except ValidationError as exc:
        _flash_error(request, exc)
    else:
        messages.success(request, "Deposit reopened. Any charges paid from the deposit show as unpaid again.")
    return redirect("deposits:detail", pk=member.pk)


@landlord_required
@require_POST
def save_notes(request, pk):
    member = _get_member(request, pk)
    record = services.sync_record(member)
    if record is None:
        messages.error(request, "There's no deposit on this tenancy.")
        return redirect("deposits:detail", pk=member.pk)
    form = NotesForm(request.POST, instance=record)
    if form.is_valid():
        form.save()
        messages.success(request, "Notes saved.")
    else:
        messages.error(request, "Your notes couldn't be saved.")
    return redirect("deposits:detail", pk=member.pk)


# --- Printable statement ------------------------------------------------------------------------------


def _statement_context(member, *, for_tenant: bool):
    position = services.deposit_status(member)
    record = position.record
    show_deductions = position.shared_with_tenant or not for_tenant
    deductions = list(record.deductions.all()) if record is not None and show_deductions else []
    receipts = []
    if position.charge is not None:
        receipts = list(
            Allocation.objects.filter(charge=position.charge)
            .select_related("payment")
            .order_by("payment__received_on", "id")
        )
    return {
        "title": f"Deposit statement · {member.tenant.full_name}",
        "organisation": member.tenancy.organisation,
        "member": member,
        "tenancy": member.tenancy,
        "position": position,
        "record": record,
        "deductions": deductions,
        "deductions_total": sum((d.amount for d in deductions), start=ZERO),
        "receipts": receipts,
        "for_tenant": for_tenant,
        "is_draft": not position.shared_with_tenant,
        "generated_on": today(),
    }


@landlord_required
def statement(request, pk):
    member = _get_member(request, pk)
    return render(request, "deposits/statement.html", _statement_context(member, for_tenant=False))


@tenant_required
def tenant_statement(request, pk):
    member = get_object_or_404(request.tenant_members, pk=pk)
    return render(request, "deposits/statement.html", _statement_context(member, for_tenant=True))


@tenant_required
def tenant_evidence(request, pk):
    """Evidence for a deduction on the tenant's own deposit, once the return has been proposed."""
    deduction = get_object_or_404(
        DepositDeduction,
        pk=pk,
        record__member__in=request.tenant_members,
        record__status__in=list(services.SHARED_WITH_TENANT),
    )
    return serve_file(deduction.evidence)
