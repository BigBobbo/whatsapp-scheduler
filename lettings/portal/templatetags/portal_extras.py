"""Template helpers for the tenant portal layout: ``{% load portal_extras %}``."""

from django import template

from portal.services import membership_label, ordered_memberships

register = template.Library()


@register.filter
def switch_options(members, selected=None):
    """``[(pk, label, is_selected), ...]`` for the tenancy switcher: current tenancy first.

    ``members`` is ``request.tenant_members`` (the signed-in tenant's own memberships); anything
    else (e.g. a page rendered without the tenant mixin) gives no options.
    """
    if not members:
        return []
    selected_pk = getattr(selected, "pk", None)
    return [(m.pk, membership_label(m), m.pk == selected_pk) for m in ordered_memberships(list(members))]


@register.filter
def first_name(name):
    """The first word of a name: "Cian O'Brien" -> "Cian" (housemates are named by first name)."""
    parts = str(name or "").split()
    return parts[0] if parts else ""
