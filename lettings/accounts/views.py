from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render

from core.mixins import landlord_required

from .forms import LandlordSignupForm, OrganisationForm
from .models import Membership, Organisation, User


def signup(request):
    """Create a landlord account and their organisation in one step."""
    if request.user.is_authenticated:
        return redirect("home")
    form = LandlordSignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        with transaction.atomic():
            user = User.objects.create_user(
                email=data["email"],
                password=data["password"],
                first_name=data["first_name"],
                last_name=data["last_name"],
            )
            org = Organisation.objects.create(name=data["organisation_name"], contact_email=data["email"])
            Membership.objects.create(organisation=org, user=user, role=Membership.Role.OWNER)
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, "Welcome! Add your bank details next so tenants know where to pay.")
        return redirect("accounts:organisation")
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def onboarding(request):
    """Signed-in user with no landlord organisation and no tenancy yet."""
    if request.organisation is not None:
        return redirect("dashboard:home")
    if request.method == "POST":
        name = request.POST.get("organisation_name", "").strip()
        if name:
            org = Organisation.objects.create(name=name, contact_email=request.user.email)
            Membership.objects.create(organisation=org, user=request.user, role=Membership.Role.OWNER)
            return redirect("accounts:organisation")
        messages.error(request, "Give your business a name to continue.")
    return render(request, "accounts/onboarding.html")


@landlord_required
def organisation_settings(request):
    form = OrganisationForm(request.POST or None, instance=request.organisation)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Business details saved.")
        return redirect("accounts:organisation")
    return render(request, "accounts/organisation.html", {"form": form})
