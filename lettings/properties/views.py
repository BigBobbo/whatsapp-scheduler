"""Landlord pages for properties (houses) and their rooms. Logic lives in ``properties.services``."""

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.mixins import can_edit, landlord_required

from . import services
from .forms import PropertyForm, room_formset
from .models import Property, Room


def _render(request, template, context):
    context.setdefault("can_edit", can_edit(request))
    return render(request, template, context)


def _get_property(request, pk):
    return get_object_or_404(Property, pk=pk, organisation=request.organisation)


@landlord_required
def property_list(request):
    archived = request.GET.get("show") == "archived"
    summaries = services.property_summaries(request.organisation, archived=archived)
    counts = Property.objects.filter(organisation=request.organisation).aggregate(
        active=Count("pk", filter=Q(is_active=True)), archived=Count("pk", filter=Q(is_active=False))
    )
    return _render(
        request,
        "properties/property_list.html",
        {
            "title": "Properties",
            "summaries": summaries,
            "totals": services.portfolio_totals(summaries),
            "archived": archived,
            "counts": counts,
        },
    )


def _property_form(request, prop):
    creating = prop.pk is None
    RoomFormSet = room_formset(extra=4 if creating else 1)
    rooms_qs = prop.rooms.filter(is_active=True).order_by("sort_order", "name") if not creating else Room.objects.none()
    data = request.POST if request.method == "POST" else None
    form = PropertyForm(data, instance=prop, organisation=request.organisation)
    rooms = RoomFormSet(data, instance=prop, queryset=rooms_qs, prefix="rooms")
    if data is not None and form.is_valid() and rooms.is_valid():
        try:
            with transaction.atomic():
                prop = form.save()
                result = services.save_rooms(
                    prop,
                    [f.save(commit=False) for f in rooms.ordered_forms],
                    [f.instance for f in rooms.deleted_forms if f.instance.pk],
                )
        except IntegrityError:
            if creating:
                form.instance.pk = None  # the insert was rolled back
            messages.error(request, "Two rooms ended up with the same name. Check the room names and try again.")
        else:
            verb = "Added" if creating else "Saved"
            messages.success(request, f"{verb} {prop.name}.")
            if result["archived"]:
                messages.info(
                    request,
                    f"{result['archived']} removed room(s) had tenancy history, so they were archived instead of "
                    "deleted. You can restore them from this page.",
                )
            return redirect("properties:detail", prop.pk)
    return _render(
        request,
        "properties/property_form.html",
        {
            "title": "Add a property" if creating else f"Edit {prop.name}",
            "form": form,
            "rooms": rooms,
            "prop": prop,
            "creating": creating,
        },
    )


@landlord_required
def property_create(request):
    return _property_form(request, Property(organisation=request.organisation))


@landlord_required
def property_edit(request, pk):
    return _property_form(request, _get_property(request, pk))


@landlord_required
def property_detail(request, pk):
    prop = _get_property(request, pk)
    rooms, unassigned = services.room_occupancy(prop)
    groups = services.tenancies_by_timing(prop)
    summary = services.PropertySummary(
        property=prop,
        rooms=len(rooms),
        occupants=[m for r in rooms for m in r.occupants] + unassigned,
    )
    return _render(
        request,
        "properties/property_detail.html",
        {
            "title": prop.name,
            "prop": prop,
            "rooms": rooms,
            "unassigned": unassigned,
            "groups": groups,
            "summary": summary,
            "archived_rooms": prop.rooms.filter(is_active=False).order_by("sort_order", "name"),
            "can_delete": not services.has_history(prop),
            "has_live_tenancies": services.live_tenancies(prop).exists(),
        },
    )


@landlord_required
@require_POST
def property_archive(request, pk):
    prop = _get_property(request, pk)
    try:
        services.archive_property(prop)
    except services.PropertyInUse as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"{prop.name} is archived. Its history is kept and you can restore it at any time.")
    return redirect("properties:detail", prop.pk)


@landlord_required
@require_POST
def property_restore(request, pk):
    prop = _get_property(request, pk)
    services.restore_property(prop)
    messages.success(request, f"{prop.name} is back in your property list.")
    return redirect("properties:detail", prop.pk)


@landlord_required
def property_delete(request, pk):
    prop = _get_property(request, pk)
    if services.has_history(prop):
        messages.error(request, f"{prop.name} has tenancies or other records, so it can be archived but not deleted.")
        return redirect("properties:detail", prop.pk)
    if request.method == "POST":
        name = prop.name
        services.delete_property(prop)
        messages.success(request, f"Deleted {name}.")
        return redirect("properties:list")
    return _render(request, "properties/property_confirm_delete.html", {"title": f"Delete {prop.name}", "prop": prop})


@landlord_required
@require_POST
def room_restore(request, pk, room_pk):
    prop = _get_property(request, pk)
    room = get_object_or_404(Room, pk=room_pk, property=prop)
    try:
        services.restore_room(room)
    except services.PropertyInUse as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"{room.name} is back in use.")
    return redirect("properties:detail", prop.pk)
