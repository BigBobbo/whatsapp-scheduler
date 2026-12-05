from django.shortcuts import redirect, render


def home(request):
    """Send each kind of user to their own area."""
    if not request.user.is_authenticated:
        return render(request, "core/landing.html")
    if request.organisation is not None:
        return redirect("dashboard:home")
    if request.user.tenant_profiles.exists():
        return redirect("portal:home")
    return redirect("accounts:onboarding")
