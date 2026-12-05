"""Forms for maintenance. ``TenantRequestForm`` and ``TenantCommentForm`` are for the tenant portal."""

from django import forms

from properties.models import Property, Room
from tenancies.models import Tenancy, Tenant

from . import services
from .models import MaintenanceRequest

Category = MaintenanceRequest.Category
Priority = MaintenanceRequest.Priority
Status = MaintenanceRequest.Status
UrgentIssue = MaintenanceRequest.UrgentIssue


class Form(forms.Form):
    """Labels without Django's trailing colon, matching the rest of the app."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)


class MultipleImageInput(forms.FileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    """Several images from one ``<input type="file" multiple>``; cleans to a list (maybe empty)."""

    def __init__(self, *args, max_files=services.MAX_PHOTOS_PER_UPLOAD, **kwargs):
        self.max_files = max_files
        kwargs.setdefault("required", False)
        kwargs.setdefault("widget", MultipleImageInput(attrs={"accept": "image/*", "multiple": True}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        items = data if isinstance(data, (list, tuple)) else ([data] if data else [])
        if not items:
            super().clean(None, initial)  # enforces ``required``
            return []
        if len(items) > self.max_files:
            raise forms.ValidationError(f"Add up to {self.max_files} photos at a time.")
        files = []
        for item in items:
            if item.size > services.MAX_PHOTO_BYTES:
                raise forms.ValidationError(
                    f"{item.name} is too big. Each photo must be under {services.MAX_PHOTO_BYTES // (1024 * 1024)} MB."
                )
            files.append(super().clean(item, initial))
        return files


EMERGENCY_CHOICES = [("", "No, it isn't an emergency")] + list(UrgentIssue.choices)


class RequestFilterForm(Form):
    property = forms.ModelChoiceField(queryset=Property.objects.none(), required=False, empty_label="All houses")
    priority = forms.ChoiceField(choices=[("", "Any priority")] + list(Priority.choices), required=False)
    status = forms.ChoiceField(choices=[("", "Any status")] + list(Status.choices), required=False)
    q = forms.CharField(required=False, label="Search", max_length=100)

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["property"].queryset = Property.objects.filter(organisation=organisation)


class RequestForm(Form):
    """A landlord logging a problem on behalf of a house (or a tenant who rang)."""

    property = forms.ModelChoiceField(queryset=Property.objects.none(), label="House")
    room = forms.ModelChoiceField(
        queryset=Room.objects.none(), required=False, empty_label="The whole house or a shared area"
    )
    title = forms.CharField(
        max_length=200, label="What's the problem?", help_text="A short summary, e.g. “Shower won't drain”."
    )
    description = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4}),
        required=False,
        label="Details",
        help_text="When it started, what has been tried and anything a contractor should know.",
    )
    category = forms.ChoiceField(choices=Category.choices, initial=Category.OTHER)
    urgent_issue = forms.ChoiceField(choices=EMERGENCY_CHOICES, required=False, label="Is it an emergency?")
    priority = forms.ChoiceField(
        choices=Priority.choices, initial=Priority.NORMAL, help_text="Emergencies are always urgent."
    )
    reported_by_tenant = forms.ModelChoiceField(
        queryset=Tenant.objects.none(), required=False, label="Reported by", empty_label="Nobody (I'm logging it)"
    )
    assigned_to = forms.CharField(
        max_length=200, required=False, label="Contractor", help_text="Name and phone, if you've booked someone."
    )
    access_permission = forms.BooleanField(
        required=False, label="The tenant is happy for a contractor to go in when nobody is home"
    )
    shared_with_house = forms.BooleanField(
        required=False,
        initial=True,
        label="Show it to everyone in the house in their tenant portal",
        help_text="Untick to show it only to the tenant who reported it and whoever has the room.",
    )
    notify_tenants = forms.BooleanField(required=False, label="Email the tenants it affects now")
    photos = MultipleImageField(help_text="Up to 6 photos.")

    def __init__(self, *args, organisation, **kwargs):
        super().__init__(*args, **kwargs)
        self.organisation = organisation
        self.fields["property"].queryset = Property.objects.filter(organisation=organisation)
        self.fields["room"].queryset = Room.objects.filter(property__organisation=organisation).select_related(
            "property"
        )
        self.fields["room"].label_from_instance = lambda room: f"{room.property.name} · {room.name}"
        current = [Tenancy.Status.DRAFT, Tenancy.Status.AWAITING_SIGNATURE, Tenancy.Status.ACTIVE]
        self.fields["reported_by_tenant"].queryset = Tenant.objects.filter(
            organisation=organisation, tenancy_memberships__tenancy__status__in=current
        ).distinct()
        self.fields["reported_by_tenant"].label_from_instance = lambda tenant: tenant.full_name

    def clean(self):
        data = super().clean()
        house, room, tenant = data.get("property"), data.get("room"), data.get("reported_by_tenant")
        if house and room and room.property_id != house.pk:
            self.add_error("room", f"{room.name} isn't at {house.name}.")
        if house and tenant:
            lives_there = tenant.tenancy_memberships.filter(tenancy__property=house).exclude(
                tenancy__status=Tenancy.Status.CANCELLED
            )
            if not lives_there.exists():
                self.add_error("reported_by_tenant", f"{tenant.full_name} doesn't have a tenancy at {house.name}.")
        return data

    def save(self, *, user):
        data = self.cleaned_data
        return services.create_request(
            organisation=self.organisation,
            property=data["property"],
            room=data.get("room"),
            title=data["title"],
            description=data.get("description", ""),
            category=data["category"],
            urgent_issue=data.get("urgent_issue") or "",
            priority=data["priority"],
            reported_by_tenant=data.get("reported_by_tenant"),
            reported_by_user=user,
            assigned_to=data.get("assigned_to", ""),
            access_permission=data.get("access_permission", False),
            shared_with_house=data.get("shared_with_house", False),
            notify_tenants=data.get("notify_tenants", False),
            photos=data.get("photos") or [],
        )


class UpdateForm(Form):
    body = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False, label="Update")
    is_internal = forms.BooleanField(
        required=False, label="Internal note: tenants won't see it and nobody gets an email"
    )
    new_status = forms.ChoiceField(
        choices=[("", "Keep the status as it is")] + list(Status.choices), required=False, label="Status"
    )

    def clean(self):
        data = super().clean()
        if not (data.get("body") or "").strip() and not data.get("new_status"):
            raise forms.ValidationError("Write an update or choose a new status.")
        return data


class DetailsForm(Form):
    priority = forms.ChoiceField(choices=Priority.choices)
    urgent_issue = forms.ChoiceField(
        choices=[("", "Not an emergency")] + list(UrgentIssue.choices), required=False, label="Emergency"
    )
    category = forms.ChoiceField(choices=Category.choices)
    assigned_to = forms.CharField(max_length=200, required=False, label="Contractor", help_text="Name and phone.")
    access_permission = forms.BooleanField(
        required=False, label="The tenant is happy for a contractor to go in when nobody is home"
    )
    shared_with_house = forms.BooleanField(required=False, label="Shown to everyone in the house")

    @classmethod
    def for_request(cls, job, data=None):
        initial = {
            "priority": job.priority,
            "urgent_issue": job.urgent_issue,
            "category": job.category,
            "assigned_to": job.assigned_to,
            "access_permission": job.access_permission,
            "shared_with_house": job.shared_with_house,
        }
        return cls(data, initial=initial, prefix="details")


class PhotoForm(Form):
    photos = MultipleImageField(required=True, label="Add photos")


# --- Tenant portal --------------------------------------------------------------------------


class TenantRequestForm(Form):
    """For the tenant portal: ``form.save(member=request.tenant_member, user=request.user)``."""

    WHERE_CHOICES = [("shared", "A shared area (kitchen, bathroom, hall...)"), ("room", "My room")]

    title = forms.CharField(max_length=200, label="What's the problem?", help_text="e.g. “Shower won't drain”.")
    description = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4}),
        required=False,
        label="Tell us more",
        help_text="When it started and anything you've tried.",
    )
    category = forms.ChoiceField(choices=Category.choices, initial=Category.OTHER, label="What kind of problem?")
    urgent_issue = forms.ChoiceField(
        choices=[("", "None of these")] + list(UrgentIssue.choices), required=False, label="Is any of these happening?"
    )
    where = forms.ChoiceField(choices=WHERE_CHOICES, initial="shared", widget=forms.RadioSelect, label="Where?")
    access_permission = forms.BooleanField(required=False, label="A contractor can let themselves in if nobody is home")
    shared_with_house = forms.BooleanField(required=False, initial=True, label="Let my housemates see this")
    photos = MultipleImageField(help_text="Photos help get it fixed faster (up to 6).")

    def save(self, *, member, user):
        data = self.cleaned_data
        tenancy = member.tenancy
        return services.create_request(
            organisation=tenancy.organisation,
            property=tenancy.property,
            room=member.room if data.get("where") == "room" else None,
            title=data["title"],
            description=data.get("description", ""),
            category=data["category"],
            urgent_issue=data.get("urgent_issue") or None,  # None: look for emergencies in the text
            reported_by_tenant=member.tenant,
            reported_by_user=user,
            access_permission=data.get("access_permission", False),
            shared_with_house=data.get("shared_with_house", False),
            photos=data.get("photos") or [],
        )


class TenantCommentForm(Form):
    """For the tenant portal: ``form.save(job=..., user=request.user)``."""

    body = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), label="Add an update")
    photos = MultipleImageField(help_text="Optional.")

    def save(self, *, job, user):
        update = services.add_update(job, user, self.cleaned_data["body"])
        services.add_photos(job, self.cleaned_data.get("photos") or [], uploaded_by=user)
        return update
