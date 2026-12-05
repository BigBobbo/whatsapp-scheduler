"""Landlord maintenance pages, plus the access-checked photo view shared with the tenant portal."""

import mimetypes

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import urlencode
from django.views.decorators.http import require_POST

from core.mixins import can_edit, landlord_required

from . import services
from .forms import DetailsForm, PhotoForm, RequestFilterForm, RequestForm, UpdateForm
from .models import MaintenancePhoto, MaintenanceRequest

PHOTO_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}


@landlord_required
def home(request):
    org = request.organisation
    form = RequestFilterForm(request.GET or None, organisation=org)
    data = form.cleaned_data if form.is_valid() else {}
    house = data.get("property")
    priority = data.get("priority") or None
    status = data.get("status") or None
    query = (data.get("q") or "").strip()

    groups = services.board(org, property=house, priority=priority, status=status, query=query)
    current = {k: v for k, v in {"property": house.pk if house else "", "priority": priority, "q": query}.items() if v}
    for group in groups:
        group.show_all_url = "?" + urlencode({**current, "status": group.status})
    context = {
        "title": "Maintenance",
        "form": form,
        "groups": groups,
        "summary": services.summary(org, property=house, priority=priority, query=query),
        "filtered": bool(current or status),
        "has_any": MaintenanceRequest.objects.filter(organisation=org).exists(),
        "can_edit": can_edit(request),
    }
    return render(request, "maintenance/home.html", context)


@landlord_required
def create(request):
    org = request.organisation
    initial = {"property": request.GET["property"]} if request.GET.get("property", "").isdigit() else {}
    form = RequestForm(request.POST or None, request.FILES or None, organisation=org, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            job = form.save(user=request.user)
        except (ValueError, ValidationError) as exc:
            form.add_error(None, exc.messages if isinstance(exc, ValidationError) else str(exc))
        else:
            if job.is_urgent:
                messages.warning(
                    request, "Logged as urgent. Arrange a repair as soon as you can and keep the tenants updated."
                )
            else:
                messages.success(request, "Maintenance request logged.")
            return redirect(job)
    return render(request, "maintenance/create.html", {"title": "Log a maintenance request", "form": form})


def _get_job(request, pk):
    return get_object_or_404(
        MaintenanceRequest.objects.select_related("property", "room", "reported_by_tenant", "reported_by_user"),
        pk=pk,
        organisation=request.organisation,
    )


def _detail(request, job, *, update_form=None, details_form=None, photo_form=None, status=200):
    context = {
        "title": job.title,
        "job": job,
        "photos": list(job.photos.all()),
        "updates": list(job.updates.all()),
        "update_form": update_form or UpdateForm(),
        "details_form": details_form or DetailsForm.for_request(job),
        "photo_form": photo_form or PhotoForm(),
        "advice": services.EMERGENCY_ADVICE.get(job.urgent_issue, ""),
        "standards_note": services.MINIMUM_STANDARDS_NOTE,
        "can_edit": can_edit(request),
    }
    return render(request, "maintenance/detail.html", context, status=status)


@landlord_required
def detail(request, pk):
    return _detail(request, _get_job(request, pk))


@landlord_required
@require_POST
def add_update(request, pk):
    job = _get_job(request, pk)
    form = UpdateForm(request.POST)
    if form.is_valid():
        data = form.cleaned_data
        try:
            update = services.add_update(
                job, request.user, data["body"], internal=data["is_internal"], new_status=data["new_status"] or None
            )
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            if update.is_internal:
                messages.success(request, "Internal note added.")
            elif services.tenant_recipients(job):
                messages.success(request, "Update added and emailed to the tenant.")
            else:
                messages.success(request, "Update added.")
            return redirect(job)
    return _detail(request, job, update_form=form, status=400)


@landlord_required
@require_POST
def change_details(request, pk):
    job = _get_job(request, pk)
    form = DetailsForm.for_request(job, request.POST)
    if form.is_valid():
        data = form.cleaned_data
        changed = services.change_details(
            job,
            author=request.user,
            priority=data["priority"],
            urgent_issue=data["urgent_issue"],
            category=data["category"],
            assigned_to=data["assigned_to"],
            access_permission=data["access_permission"],
            shared_with_house=data["shared_with_house"],
        )
        messages.success(request, "Details saved." if changed else "Nothing changed.")
        return redirect(job)
    return _detail(request, job, details_form=form, status=400)


@landlord_required
@require_POST
def add_photos(request, pk):
    job = _get_job(request, pk)
    form = PhotoForm(request.POST, request.FILES)
    if form.is_valid():
        try:
            added = services.add_photos(job, form.cleaned_data["photos"], uploaded_by=request.user)
        except ValidationError as exc:
            form.add_error("photos", exc)
        else:
            messages.success(request, f"{len(added)} photo{'' if len(added) == 1 else 's'} added.")
            return redirect(job)
    return _detail(request, job, photo_form=form, status=400)


@login_required
def photo(request, pk):
    """Serve a photo to the landlord (current organisation) or to a tenant who can see the request.
    Anyone else gets a 404, so photo ids reveal nothing."""
    item = get_object_or_404(MaintenancePhoto.objects.select_related("request"), pk=pk)
    job = item.request
    landlord_ok = request.organisation is not None and job.organisation_id == request.organisation.pk
    if not (landlord_ok or services.user_can_view_request(request.user, job)):
        raise Http404("No such photo.")
    content_type = mimetypes.guess_type(item.image.name)[0] or ""
    try:
        handle = item.image.open("rb")
    except FileNotFoundError as exc:
        raise Http404("The photo file is missing.") from exc
    if content_type in PHOTO_TYPES:
        response = FileResponse(handle, content_type=content_type)
        response["Content-Disposition"] = f'inline; filename="photo-{item.pk}{PHOTO_TYPES[content_type]}"'
    else:
        response = FileResponse(handle, as_attachment=True, filename=f"photo-{item.pk}")
    response["Cache-Control"] = "private, max-age=3600"
    return response
