"""Template helpers available in every template (registered as a builtin in settings)."""

from django import template
from django.utils.html import format_html

from core.utils import format_eur, money

register = template.Library()

# status value -> badge colour class
BADGE_CLASSES = {
    "paid": "ok",
    "active": "ok",
    "matched": "ok",
    "sent": "ok",
    "delivered": "ok",
    "read": "ok",
    "done": "ok",
    "resolved": "ok",
    "returned": "ok",
    "signed": "ok",
    "part_paid": "warn",
    "partly_paid": "warn",
    "due": "warn",
    "pending": "warn",
    "scheduled": "warn",
    "queued": "warn",
    "awaiting_signature": "warn",
    "suggested": "warn",
    "open": "warn",
    "in_progress": "warn",
    "held": "info",
    "draft": "muted",
    "ended": "muted",
    "cancelled": "muted",
    "waived": "muted",
    "ignored": "muted",
    "overdue": "bad",
    "failed": "bad",
    "unmatched": "bad",
    "urgent": "bad",
}


@register.filter
def eur(value):
    """Format a number as euros: 1234.5 -> €1,234.50 (blank for None)."""
    if value is None or value == "":
        return "—"
    return format_eur(value)


@register.filter
def cents(value):
    return money(value)


@register.simple_tag
def badge(status, label=None):
    """Render a coloured status pill: {% badge charge.status %} or {% badge "overdue" "Late" %}."""
    key = str(status or "").lower()
    text = label or key.replace("_", " ").capitalize()
    return format_html('<span class="badge badge-{}">{}</span>', BADGE_CLASSES.get(key, "muted"), text)


@register.filter
def initials(name):
    parts = [p for p in str(name or "").split() if p]
    return "".join(p[0] for p in parts[:2]).upper() or "?"
