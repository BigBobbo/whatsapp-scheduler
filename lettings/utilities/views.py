"""Utilities: bills, splitting and recharging them, and meter readings.

Every landlord view is scoped to ``request.organisation``. The one tenant view (a copy of a bill
the tenant was recharged for) checks the tenant's own share. Rules live in ``services.py``.
"""

from datetime import date
from itertools import groupby

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.mixins import can_edit, landlord_required, tenant_required
from core.utils import ZERO, format_eur
from properties.models import Property

from . import services
from .files import serve_file
from .forms import BillFilterForm, CustomSplitForm, MeterReadingForm, UtilityBillForm
from .models import MeterReading, UtilityBill

Status = UtilityBill.Status
Method = UtilityBill.SplitMethod


def _get_bill(request, pk) -> UtilityBill:
    return get_object_or_404(
        UtilityBill.objects.select_related("property", "created_by"), pk=pk, organisation=request.organisation
    )


def _flash_error(request, exc: ValidationError):
    messages.error(request, " ".join(exc.messages))


def _property_from_query(request):
    pk = request.GET.get("property", "")
    if pk.isdigit():
        return Property.objects.filter(organisation=request.organisation, pk=int(pk)).first()
    return None


def _delete_file_later(storage, name):
    if name:
        transaction.on_commit(lambda: storage.delete(name))


# --- Overview ---------------------------------------------------------------------------------


@landlord_required
def home(request):
    org = request.organisation
    current_start, _ = services.academic_year_bounds()
    years = {current_start.year}
    for month in UtilityBill.objects.filter(organisation=org).dates("period_start", "month"):
        years.add(month.year if month.month >= 8 else month.year - 1)
    years = sorted(years, reverse=True)

    filters = BillFilterForm(request.GET or None, organisation=org, years=years)
    year, prop, status = str(current_start.year), None, ""
    if filters.is_bound and filters.is_valid():
        year = filters.cleaned_data["year"] or year
        prop = filters.cleaned_data["property"]
        status = filters.cleaned_data["status"]
    elif not filters.is_bound:
        filters = BillFilterForm(initial={"year": year}, organisation=org, years=years)

    if year == "all":
        start = end = None
        year_label = "all years"
    else:
        start, end = services.academic_year_bounds(date(int(year), 9, 1))
        year_label = f"{year}/{str(int(year) + 1)[-2:]}"

    year_rows = services.bill_rows(org, start=start, end=end, property=prop)
    rows = [r for r in year_rows if _matches_status(r.bill, status)]
    groups = [(p, list(items)) for p, items in groupby(rows, key=lambda r: r.bill.property)]
    live = [r for r in year_rows if r.bill.status != Status.CANCELLED]
    to_recharge = [r for r in live if r.bill.status == Status.DRAFT and r.bill.split_method != Method.LANDLORD_PAYS]
    context = {
        "title": "Utilities",
        "filters": filters,
        "is_filtered": bool(prop or status),
        "year_label": year_label,
        "groups": groups,
        "kind_totals": services.totals_by_kind(year_rows),
        "stats": {
            "to_recharge_count": len(to_recharge),
            "to_recharge_amount": sum((r.bill.amount for r in to_recharge), start=ZERO),
            "recharged": sum((r.recharged for r in live), start=ZERO),
            "outstanding": sum((r.outstanding for r in live), start=ZERO),
            "landlord": sum((r.landlord_cost for r in live), start=ZERO),
        },
        "readings": services.latest_readings(org),
        "has_properties": Property.objects.filter(organisation=org).exists(),
        "can_edit": can_edit(request),
    }
    return render(request, "utilities/home.html", context)


def _matches_status(bill, status):
    if not status:
        return True
    if status == "landlord_pays":
        return bill.split_method == Method.LANDLORD_PAYS and bill.status != Status.CANCELLED
    if status == Status.DRAFT:
        return bill.status == Status.DRAFT and bill.split_method != Method.LANDLORD_PAYS
    return bill.status == status


# --- Bills ------------------------------------------------------------------------------------


@landlord_required
def bill_create(request):
    org = request.organisation
    initial = {}
    prop = _property_from_query(request)
    if prop is not None:
        initial["property"] = prop
    bill = UtilityBill(organisation=org, created_by=request.user)
    form = UtilityBillForm(
        request.POST or None, request.FILES or None, instance=bill, organisation=org, initial=initial
    )
    if request.method == "POST" and form.is_valid():
        bill = form.save()
        if bill.split_method == Method.LANDLORD_PAYS:
            messages.success(request, "Bill saved. It's marked as paid by you, so tenants won't be charged.")
        else:
            messages.success(request, "Bill saved. Check the split below, then recharge it to your tenants.")
        _warn_overlaps(request, bill)
        return redirect("utilities:bill_detail", pk=bill.pk)
    context = {
        "title": "Add a bill",
        "form": form,
        "bill": None,
        "has_properties": Property.objects.filter(organisation=org).exists(),
    }
    return render(request, "utilities/bill_form.html", context)


@landlord_required
def bill_edit(request, pk):
    bill = _get_bill(request, pk)
    if bill.status == Status.CANCELLED:
        messages.info(request, "This bill is cancelled. Restore it if you want to change it.")
        return redirect("utilities:bill_detail", pk=bill.pk)
    old_document = bill.document.name
    form = UtilityBillForm(request.POST or None, request.FILES or None, instance=bill, organisation=request.organisation)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            bill = form.save()
            if old_document and old_document != bill.document.name:
                _delete_file_later(bill.document.storage, old_document)
        messages.success(request, "Bill updated.")
        _warn_overlaps(request, bill)
        return redirect("utilities:bill_detail", pk=bill.pk)
    context = {"title": "Edit bill", "form": form, "bill": bill, "has_properties": True}
    return render(request, "utilities/bill_form.html", context)


def _warn_overlaps(request, bill):
    others = list(services.overlapping_bills(bill)[:3])
    if others:
        periods = ", ".join(o.period_label() for o in others)
        messages.warning(
            request,
            f"Check this isn't a duplicate: {bill.property.name} already has a "
            f"{bill.get_kind_display().lower()} bill for {periods}.",
        )


@landlord_required
def bill_detail(request, pk):
    return _render_detail(request, _get_bill(request, pk))


def _render_detail(request, bill, split_form=None, status=200):
    context = {
        "title": f"{bill.get_kind_display()} · {bill.property.name}",
        "bill": bill,
        "can_edit": can_edit(request),
        "overlaps": list(services.overlapping_bills(bill)[:5]),
        "charge_description": services.charge_description(bill),
    }
    if bill.status == Status.DRAFT and bill.split_method != Method.LANDLORD_PAYS:
        lines = services.split_lines(bill)
        total = sum((line.amount for line in lines), start=ZERO)
        context.update(lines=lines, split_total=total, landlord_covers=max(bill.amount - total, ZERO))
        if bill.split_method == Method.CUSTOM:
            context["split_form"] = split_form or CustomSplitForm(bill=bill, lines=lines)
        else:
            context["split_token"] = services.split_token(bill, [(line.member, line.amount) for line in lines])
    else:
        rows = services.share_rows(bill)
        recharged = sum((r.share.amount for r in rows if r.status and r.status != "waived"), start=ZERO)
        context.update(
            share_rows=rows,
            shares_total=sum((r.share.amount for r in rows), start=ZERO),
            paid_total=sum((min(r.paid, r.share.amount) for r in rows), start=ZERO),
            outstanding_total=sum((r.outstanding for r in rows), start=ZERO),
            landlord_covers=max(bill.amount - recharged, ZERO) if bill.status == Status.RECHARGED else ZERO,
            any_paid=any(r.paid > 0 for r in rows),
        )
    return render(request, "utilities/bill_detail.html", context, status=status)


@landlord_required
@require_POST
def bill_save_split(request, pk):
    bill = _get_bill(request, pk)
    if bill.status != Status.DRAFT or bill.split_method != Method.CUSTOM:
        messages.error(request, "Custom amounts can only be set on a draft bill split by custom amounts.")
        return redirect("utilities:bill_detail", pk=bill.pk)
    form = CustomSplitForm(request.POST, bill=bill, lines=services.split_lines(bill))
    if not form.is_valid():
        return _render_detail(request, bill, split_form=form, status=400)
    try:
        services.save_custom_split(bill, form.shares())
    except ValidationError as exc:
        _flash_error(request, exc)
    else:
        messages.success(request, "Amounts saved. Recharge the bill when you're ready.")
    return redirect("utilities:bill_detail", pk=bill.pk)


@landlord_required
@require_POST
def bill_recharge(request, pk):
    bill = _get_bill(request, pk)
    if bill.status == Status.RECHARGED:
        messages.info(request, "This bill has already been recharged.")
        return redirect("utilities:bill_detail", pk=bill.pk)
    if bill.split_method == Method.CUSTOM and bill.status == Status.DRAFT:
        form = CustomSplitForm(request.POST, bill=bill, lines=services.split_lines(bill))
        if not form.is_valid():
            return _render_detail(request, bill, split_form=form, status=400)
        shares = form.shares()
    else:
        shares = services.compute_split(bill)
        if request.POST.get("split_token", "") != services.split_token(bill, shares):
            messages.error(
                request,
                "The split changed since you opened this page (the bill or a tenancy was updated). "
                "Check the amounts below and confirm again.",
            )
            return redirect("utilities:bill_detail", pk=bill.pk)
    try:
        created = services.recharge(bill, shares, user=request.user)
    except ValidationError as exc:
        _flash_error(request, exc)
        return redirect("utilities:bill_detail", pk=bill.pk)
    charged = [s for s in created if s.charge_id]
    total = sum((s.amount for s in charged), start=ZERO)
    messages.success(
        request,
        f"Recharged {format_eur(total)} to {len(charged)} tenant{'s' if len(charged) != 1 else ''}. "
        "Their shares now show on their rent statements and in their portal.",
    )
    return redirect("utilities:bill_detail", pk=bill.pk)


@landlord_required
@require_POST
def bill_undo(request, pk):
    bill = _get_bill(request, pk)
    try:
        services.undo_recharge(bill)
    except ValidationError as exc:
        _flash_error(request, exc)
    else:
        messages.success(request, "Recharge undone. The tenants' charges for this bill have been removed.")
    return redirect("utilities:bill_detail", pk=bill.pk)


@landlord_required
@require_POST
def bill_cancel(request, pk):
    bill = _get_bill(request, pk)
    try:
        services.cancel_bill(bill)
    except ValidationError as exc:
        _flash_error(request, exc)
    else:
        messages.success(request, "Bill cancelled. It no longer counts towards your totals.")
    return redirect("utilities:bill_detail", pk=bill.pk)


@landlord_required
@require_POST
def bill_restore(request, pk):
    bill = _get_bill(request, pk)
    try:
        services.restore_bill(bill)
    except ValidationError as exc:
        _flash_error(request, exc)
    else:
        messages.success(request, "Bill restored as a draft.")
    return redirect("utilities:bill_detail", pk=bill.pk)


@landlord_required
def bill_document(request, pk):
    return serve_file(_get_bill(request, pk).document)


@tenant_required
def tenant_bill_document(request, pk):
    """A tenant's copy of a bill they were recharged for (CRU: show the bill)."""
    bills = UtilityBill.objects.filter(
        status=Status.RECHARGED,
        shares__member__in=request.tenant_members,
        shares__charge__isnull=False,
        shares__amount__gt=0,
    ).distinct()
    return serve_file(get_object_or_404(bills, pk=pk).document)


# --- Meter readings ---------------------------------------------------------------------------


@landlord_required
def reading_create(request):
    org = request.organisation
    initial = {}
    prop = _property_from_query(request)
    if prop is not None:
        initial["property"] = prop
    if request.GET.get("kind") in MeterReading.Kind.values:
        initial["kind"] = request.GET["kind"]
    form = MeterReadingForm(
        request.POST or None,
        request.FILES or None,
        instance=MeterReading(taken_by=request.user),
        organisation=org,
        initial=initial,
    )
    if request.method == "POST" and form.is_valid():
        reading = form.save()
        messages.success(request, f"{reading.get_kind_display()} reading saved for {reading.property.name}.")
        return redirect("utilities:readings", property_pk=reading.property_id)
    context = {
        "title": "Add a meter reading",
        "form": form,
        "has_properties": Property.objects.filter(organisation=org, is_active=True).exists(),
    }
    return render(request, "utilities/reading_form.html", context)


@landlord_required
def readings(request, property_pk):
    prop = get_object_or_404(Property, pk=property_pk, organisation=request.organisation)
    kind = request.GET.get("kind", "")
    if kind not in MeterReading.Kind.values:
        kind = ""
    context = {
        "title": f"Meter readings · {prop.name}",
        "property": prop,
        "kind": kind,
        "kinds": MeterReading.Kind.choices,
        "rows": services.reading_rows(prop, kind or None),
        "can_edit": can_edit(request),
    }
    return render(request, "utilities/readings.html", context)


@landlord_required
def reading_photo(request, pk):
    reading = get_object_or_404(MeterReading, pk=pk, property__organisation=request.organisation)
    return serve_file(reading.photo)


@landlord_required
@require_POST
def reading_delete(request, pk):
    reading = get_object_or_404(MeterReading, pk=pk, property__organisation=request.organisation)
    property_pk = reading.property_id
    with transaction.atomic():
        _delete_file_later(reading.photo.storage, reading.photo.name)
        reading.delete()
    messages.success(request, "Reading deleted.")
    return redirect("utilities:readings", property_pk=property_pk)
