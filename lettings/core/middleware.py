"""Attach the landlord organisation (if any) to each request.

``request.organisation`` is the organisation the signed-in landlord user is working in, and
``request.membership`` their membership of it. Both are ``None`` for anonymous users and for
users who are only tenants. Users who belong to several organisations can switch with
``?org=<id>``; the choice is remembered in the session.
"""

SESSION_KEY = "current_organisation_id"


def resolve_membership(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return None
    memberships = user.memberships.select_related("organisation").order_by("created_at")
    wanted = request.GET.get("org") or request.session.get(SESSION_KEY)
    membership = None
    if wanted and str(wanted).isdigit():
        membership = memberships.filter(organisation_id=int(wanted)).first()
    if membership is None:
        membership = memberships.first()
    if membership is not None and request.session.get(SESSION_KEY) != membership.organisation_id:
        request.session[SESSION_KEY] = membership.organisation_id
    return membership


class CurrentOrganisationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.membership = resolve_membership(request)
        request.organisation = request.membership.organisation if request.membership else None
        return self.get_response(request)


class RequireTwoFactorMiddleware:
    """Send landlord users (and staff) to set up two-factor login before anything else.

    On when settings.REQUIRE_2FA_FOR_LANDLORDS is true. Tenants aren't forced. Must come after
    CurrentOrganisationMiddleware.
    """

    ALLOWED_PREFIXES = ("/accounts/security/", "/accounts/logout/", "/accounts/login/", "/static/", "/healthz/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from django.conf import settings
        from django.shortcuts import redirect

        from accounts.twofactor import has_confirmed_device

        user = getattr(request, "user", None)
        if (
            getattr(settings, "REQUIRE_2FA_FOR_LANDLORDS", False)
            and user is not None
            and user.is_authenticated
            and (request.organisation is not None or user.is_staff)
            and not request.path.startswith(self.ALLOWED_PREFIXES)
            and not has_confirmed_device(user)
        ):
            return redirect("accounts:2fa_setup")
        return self.get_response(request)
