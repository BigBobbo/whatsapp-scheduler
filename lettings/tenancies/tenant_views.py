"""Landlord pages for tenants (people) and the public page where a tenant accepts a portal invitation."""

from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import redirect_to_login
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from core.mixins import can_edit, landlord_required
from core.utils import today

from . import services
from .forms import AcceptInvitationForm, GuarantorFormSet, TenantForm, TenantSearchForm
from .models import TenancyMember, Tenant, TenantInvitation
from .services import InvitationError
from .views import PAGE_SIZE, statement_url

LOGIN_BACKEND = "django.contrib.auth.backends.ModelBackend"


def _render(request, template, context, status=200):
    context.setdefault("can_edit", can_edit(request))
    return render(request, template, context, status=status)


def _get_tenant(request, pk):
    return get_object_or_404(Tenant, pk=pk, organisation=request.organisation)


# --- Tenants -------------------------------------------------------------------------------------


@landlord_required
def tenant_list(request):
    search = TenantSearchForm(request.GET or None)
    query = search.cleaned_data["q"] if search.is_valid() else ""
    memberships = TenancyMember.objects.select_related("tenancy", "tenancy__property", "room")
    pending = TenantInvitation.objects.filter(accepted_at__isnull=True, expires_at__gt=timezone.now())
    tenants = (
        services.search_tenants(request.organisation, query)
        .prefetch_related(
            Prefetch("tenancy_memberships", queryset=memberships),
            Prefetch("invitations", queryset=pending, to_attr="pending_invitations"),
        )
        .order_by("last_name", "first_name", "pk")
    )
    page = Paginator(tenants, PAGE_SIZE).get_page(request.GET.get("page"))
    on = today()
    rows = [
        {
            "tenant": tenant,
            "home": services.pick_membership(tenant.tenancy_memberships.all(), on),
            "portal": "active" if tenant.user_id else ("invited" if tenant.pending_invitations else "none"),
        }
        for tenant in page
    ]
    return _render(
        request,
        "tenancies/tenant_list.html",
        {"title": "Tenants", "search": search, "query": query, "page": page, "rows": rows, "today": on},
    )


def _tenant_form(request, tenant):
    creating = tenant.pk is None
    data = request.POST if request.method == "POST" else None
    form = TenantForm(data, instance=tenant, organisation=request.organisation)
    guarantors = GuarantorFormSet(data, instance=tenant, prefix="guarantors")
    if data is not None and form.is_valid() and guarantors.is_valid():
        with transaction.atomic():
            email_changed = not creating and "email" in form.changed_data
            tenant = form.save()
            guarantors.instance = tenant
            guarantors.save()
            if email_changed:
                services.revoke_pending_invitations(tenant)
        messages.success(request, f"{'Added' if creating else 'Saved'} {tenant.full_name}.")
        return redirect("tenancies:tenant_detail", tenant.pk)
    return _render(
        request,
        "tenancies/tenant_form.html",
        {
            "title": "Add a tenant" if creating else f"Edit {tenant.full_name}",
            "form": form,
            "guarantors": guarantors,
            "tenant": tenant,
            "creating": creating,
        },
    )


@landlord_required
def tenant_create(request):
    return _tenant_form(request, Tenant(organisation=request.organisation))


@landlord_required
def tenant_edit(request, pk):
    return _tenant_form(request, _get_tenant(request, pk))


def _whatsapp_share_url(tenant, text):
    """wa.me link that opens WhatsApp with ``text`` ready to send to the tenant's mobile."""
    phone = services.normalise_phone(tenant.phone)
    if not services.PHONE_PATTERN.match(phone or ""):
        return None
    return f"https://wa.me/{phone.lstrip('+')}?text={quote(text)}"


@landlord_required
def tenant_detail(request, pk):
    tenant = _get_tenant(request, pk)
    memberships = tenant.tenancy_memberships.select_related("tenancy", "tenancy__property", "room").order_by(
        "-tenancy__start_date", "-pk"
    )
    on = today()
    rows = [
        {
            "member": m,
            "statement_url": statement_url(m),
            "badge_status": services.display_status(m.tenancy, on),
        }
        for m in memberships
    ]
    editor = can_edit(request)
    invitation = services.pending_invitation(tenant)
    invite_link = whatsapp_url = None
    if invitation is not None and editor:
        # The link lets whoever has it set the tenant's password, so read-only users don't see it.
        invite_link = services.invitation_url(invitation)
        whatsapp_url = _whatsapp_share_url(
            tenant, f"Hi {tenant.first_name}, here's your link to set up the tenant portal: {invite_link}"
        )
    last_invitation = tenant.invitations.order_by("-created_at").first()
    notes = []
    if tenant.preferred_channel == Tenant.Channel.WHATSAPP and not tenant.whatsapp_opt_in:
        notes.append("Their preferred channel is WhatsApp, but no WhatsApp consent is recorded yet.")
    current = services.pick_membership(memberships, on)
    return _render(
        request,
        "tenancies/tenant_detail.html",
        {
            "title": tenant.full_name,
            "tenant": tenant,
            "rows": rows,
            "current": current,
            "guarantors": tenant.guarantors.all(),
            "invitation": invitation,
            "last_invitation": last_invitation,
            "invite_link": invite_link,
            "whatsapp_url": whatsapp_url,
            "has_tenancy": any(r["member"].tenancy.status != "cancelled" for r in rows),
            "notes": notes,
        },
    )


@landlord_required
@require_POST
def tenant_invite(request, pk):
    tenant = _get_tenant(request, pk)
    try:
        invitation, emailed = services.invite_tenant(tenant, invited_by=request.user)
    except InvitationError as exc:
        messages.error(request, str(exc))
    else:
        if emailed:
            messages.success(
                request,
                f"Invitation emailed to {invitation.email}. You can also copy the link below and send it on WhatsApp.",
            )
        else:
            messages.warning(
                request, "We couldn't send the email, but the link below works. Copy it and send it to them."
            )
    return redirect("tenancies:tenant_detail", tenant.pk)


# --- Accepting an invitation (public) --------------------------------------------------------------


def _finish(request, user):
    """After linking: into the portal, or a friendly page if no tenancy is set up yet."""
    if services.members_for_user(user).exists():
        messages.success(request, "You're all set. Welcome to your tenant portal.")
        return redirect("portal:home")
    return render(request, "tenancies/invite_done.html", {"title": "You're all set"})


def invite_accept(request, token):
    invitation = (
        TenantInvitation.objects.select_related("tenant", "tenant__organisation").filter(token=token).first()
    )
    if invitation is None:
        return render(request, "tenancies/invite_invalid.html", {"title": "Invitation not found", "reason": "unknown"}, status=404)
    state = services.invitation_state(invitation)
    if state != "valid":
        return render(
            request,
            "tenancies/invite_invalid.html",
            {"title": "Invitation can't be used", "reason": state, "invitation": invitation},
            status=410,
        )
    tenant = invitation.tenant
    context = {
        "title": "Set up your tenant portal",
        "invitation": invitation,
        "tenant": tenant,
        "organisation": tenant.organisation,
        "home": services.invitation_home(tenant),
    }
    existing = User.objects.filter(email__iexact=invitation.email).first()

    if request.user.is_authenticated and request.user != existing:
        return render(request, "tenancies/invite_wrong_user.html", context, status=403)

    if existing is not None:
        if not request.user.is_authenticated:
            messages.info(
                request, f"You already have an account with {invitation.email}. Log in to link your tenancy to it."
            )
            return redirect_to_login(request.get_full_path())
        if request.method == "POST":
            try:
                services.accept_invitation(invitation, request.user)
            except InvitationError as exc:
                messages.error(request, str(exc))
                return redirect("home")
            return _finish(request, request.user)
        return render(request, "tenancies/invite_link.html", context)

    form = AcceptInvitationForm(request.POST or None, invitation=invitation)
    if request.method == "POST" and form.is_valid():
        try:
            user = services.create_user_from_invitation(invitation, password=form.cleaned_data["password1"])
        except InvitationError as exc:
            messages.error(request, str(exc))
            return redirect(request.get_full_path())
        login(request, user, backend=LOGIN_BACKEND)
        return _finish(request, user)
    return render(request, "tenancies/invite_accept.html", {**context, "form": form})
