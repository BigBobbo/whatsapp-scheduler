import secrets
from datetime import datetime
from datetime import timezone as dt_timezone
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from . import twofactor

from core.mixins import landlord_required

from .forms import LandlordSignupForm, OrganisationForm
from .models import Membership, Organisation, User


def signup_mode():
    """'open' (anyone), 'token' (only with the private setup link) or 'closed'."""
    return getattr(settings, "SIGNUP_MODE", "open")


def _signup_token_ok(request):
    expected = getattr(settings, "SIGNUP_TOKEN", "")
    given = request.POST.get("token") or request.GET.get("token") or ""
    return bool(expected) and secrets.compare_digest(str(given), str(expected))


def signup(request):
    """Create a landlord account and their organisation in one step."""
    if request.user.is_authenticated:
        return redirect("home")
    mode = signup_mode()
    if mode == "closed" or (mode == "token" and not _signup_token_ok(request)):
        return render(request, "accounts/signup_closed.html", status=404)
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
            if mode == "token" and not User.objects.filter(is_superuser=True).exclude(pk=user.pk).exists():
                # The first account made with the private setup link runs the site.
                user.is_staff = user.is_superuser = True
                user.save(update_fields=["is_staff", "is_superuser"])
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, "Welcome! Add your bank details next so tenants know where to pay.")
        return redirect("accounts:organisation")
    return render(request, "accounts/signup.html", {"form": form, "token": request.GET.get("token") or request.POST.get("token", "")})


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


# --- Two-factor login --------------------------------------------------------------------------

PENDING_KEY = "2fa_pending"
MAX_ATTEMPTS = 5


class LoginView(auth_views.LoginView):
    """Password first; users with an authenticator app then enter a code before being logged in."""

    def form_valid(self, form):
        user = form.get_user()
        if twofactor.has_confirmed_device(user):
            self.request.session[PENDING_KEY] = {
                "user": user.pk,
                "backend": getattr(user, "backend", "django.contrib.auth.backends.ModelBackend"),
                "next": self.get_success_url(),
                "attempts": 0,
            }
            return redirect("accounts:2fa_verify")
        return super().form_valid(form)


def twofactor_verify(request):
    pending = request.session.get(PENDING_KEY)
    if not pending:
        return redirect("login")
    error = ""
    if request.method == "POST":
        user = User.objects.filter(pk=pending["user"], is_active=True).first()
        device = twofactor.device_for(user) if user else None
        code = request.POST.get("code", "")
        if device and (twofactor.verify_code(device, code) or twofactor.use_recovery_code(device, code)):
            del request.session[PENDING_KEY]
            login(request, user, backend=pending["backend"])
            if device.recovery_codes and len(device.recovery_codes) <= 2:
                messages.warning(request, "You're running out of recovery codes. Make new ones under Security.")
            target = pending.get("next") or settings.LOGIN_REDIRECT_URL
            if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
                target = settings.LOGIN_REDIRECT_URL
            return redirect(target)
        pending["attempts"] = pending.get("attempts", 0) + 1
        if pending["attempts"] >= MAX_ATTEMPTS:
            del request.session[PENDING_KEY]
            messages.error(request, "Too many wrong codes. Log in again.")
            return redirect("login")
        request.session[PENDING_KEY] = pending
        error = "That code didn't work. Check the time on your phone and try the newest code."
    return render(request, "accounts/2fa_verify.html", {"error": error})


@login_required
def twofactor_setup(request):
    """Set up (or view) two-factor login. Landlords are sent here until they've done it."""
    device = twofactor.device_for(request.user)
    if device and device.is_confirmed:
        codes = None
        if request.method == "POST" and request.POST.get("action") == "new_codes":
            codes = twofactor.new_recovery_codes(device)
        return render(request, "accounts/2fa_status.html", {"device": device, "codes": codes})
    if request.method == "POST":
        device = twofactor.device_for(request.user)
        codes = twofactor.confirm(device, request.POST.get("code", "")) if device else None
        if codes is not None:
            messages.success(request, "Two-factor login is on.")
            return render(request, "accounts/2fa_status.html", {"device": device, "codes": codes, "just_enabled": True})
        error = "That code didn't match. Scan the QR code again if needed, then enter the newest code."
    else:
        device = twofactor.start_setup(request.user)
        error = ""
    return render(request, "accounts/2fa_setup.html", {
        "device": device, "qr_svg": twofactor.qr_svg(device), "secret": device.secret, "error": error,
    })


# --- Backups (site admin only) -----------------------------------------------------------------

def _require_superuser(request):
    if not (request.user.is_authenticated and request.user.is_superuser):
        raise PermissionDenied("Only the site admin can see backups.")


def backup_dir():
    return Path(getattr(settings, "BACKUP_DIR", settings.MEDIA_ROOT.parent / "backups"))


@login_required
def backups(request):
    _require_superuser(request)
    files = sorted(backup_dir().glob("lettings-*.json.gz"), reverse=True) if backup_dir().is_dir() else []
    rows = [(f.name, f.stat().st_size, datetime.fromtimestamp(f.stat().st_mtime, tz=dt_timezone.utc)) for f in files]
    return render(request, "accounts/backups.html", {"files": rows})


@login_required
def backup_download(request, name):
    _require_superuser(request)
    path = backup_dir() / name
    if not name.startswith("lettings-") or not name.endswith(".json.gz") or "/" in name or not path.is_file():
        raise Http404
    return FileResponse(path.open("rb"), as_attachment=True, filename=name, content_type="application/gzip")
