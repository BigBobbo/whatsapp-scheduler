"""Access-control helpers shared by every app.

Landlord views: use ``LandlordRequiredMixin`` (class-based) or ``@landlord_required`` (function
views). They guarantee ``request.organisation`` is set, and ``OrgScopedMixin`` filters a CBV's
queryset to that organisation, so one landlord can never see another landlord's data.

Tenant views: use ``TenantRequiredMixin`` / ``@tenant_required``. They set
``request.tenant_member`` to the tenant's current ``TenancyMember`` (see
``tenancies.services.current_member_for_user``) and ``request.tenant_members`` to all of them.
"""

from functools import wraps

from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def _landlord_check(request):
    if not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    if request.organisation is None:
        if request.user.tenant_profiles.exists():
            return redirect("portal:home")
        return redirect("accounts:onboarding")
    return None


def _tenant_check(request):
    from tenancies.services import current_member_for_user, members_for_user

    if not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    members = members_for_user(request.user)
    if not members.exists():
        if request.organisation is not None:
            return redirect("dashboard:home")
        raise PermissionDenied("No tenancy is linked to this account yet.")
    request.tenant_members = members
    request.tenant_member = current_member_for_user(request.user)
    return None


def can_edit(request) -> bool:
    membership = getattr(request, "membership", None)
    return bool(membership and membership.role != "viewer")


class LandlordRequiredMixin(LoginRequiredMixin):
    """Signed-in user with a landlord organisation. Viewers may only use safe methods."""

    def dispatch(self, request, *args, **kwargs):
        response = _landlord_check(request)
        if response is not None:
            return response
        if request.method not in ("GET", "HEAD", "OPTIONS") and not can_edit(request):
            raise PermissionDenied("Your role is read-only.")
        return super().dispatch(request, *args, **kwargs)


class OrgScopedMixin:
    """Filter ``get_queryset`` to ``request.organisation`` using ``org_field``."""

    org_field = "organisation"

    def get_queryset(self):
        return super().get_queryset().filter(**{self.org_field: self.request.organisation})


class TenantRequiredMixin(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        response = _tenant_check(request)
        if response is not None:
            return response
        return super().dispatch(request, *args, **kwargs)


def landlord_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        response = _landlord_check(request)
        if response is not None:
            return response
        if request.method not in ("GET", "HEAD", "OPTIONS") and not can_edit(request):
            raise PermissionDenied("Your role is read-only.")
        return view(request, *args, **kwargs)

    return wrapper


def tenant_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        response = _tenant_check(request)
        if response is not None:
            return response
        return view(request, *args, **kwargs)

    return wrapper
