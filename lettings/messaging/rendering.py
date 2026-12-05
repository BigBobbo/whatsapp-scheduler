"""Safe placeholder rendering for message wording.

Placeholders look like ``{first_name}`` (``{{first_name}}`` also works). Substitution is plain
text from a dict of strings:

- no attribute access, indexing, format specs or conversions (``{tenant.user.password}``,
  ``{x[0]}``, ``{amount:>99999}`` are never evaluated), so wording typed by a landlord can't
  reach into Python objects or blow up memory;
- unknown names render as blank;
- other text in braces is left alone, and substituted values are never re-scanned.

The output is plain text. Templates escape it when showing it in HTML.
"""

import re

PLACEHOLDERS = {
    "first_name": "Tenant's first name",
    "amount_due": "Amount owed, e.g. €650.00",
    "due_date": "When it's due, e.g. Monday 1 December",
    "property": "House name, e.g. 14 College Road",
    "landlord": "Your business name",
    "payment_reference": "The tenant's payment reference",
    "iban": "Your IBAN",
    "portal_url": "Link to the tenant portal",
    "amount_paid": "Payment amount (payment confirmations only)",
}

SAMPLE_CONTEXT = {
    "first_name": "Aoife",
    "amount_due": "€650.00",
    "due_date": "Monday 1 December",
    "property": "14 College Road",
    "landlord": "Lee & Corrib Student Lets",
    "payment_reference": "RK7M3QX",
    "iban": "IE29 BOFI 9000 1712 3456 78",
    "portal_url": "https://lettings.example.ie/my/",
    "amount_paid": "€650.00",
}

# {{name}} or {name}; the name may contain dots/brackets so attempts at attribute access are
# caught (and blanked) rather than left in the text.
_PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z_][\w.\[\]]*)\s*\}\}|\{\s*([A-Za-z_][\w.\[\]]*)\s*\}")


def _name(match) -> str:
    return match.group(1) or match.group(2)


def render_text(text: str, context: dict) -> str:
    """Replace {placeholders} in ``text`` with values from ``context`` (unknown -> blank)."""

    def replace(match):
        name = _name(match)
        if not name.isidentifier():
            return ""  # {a.b} or {a[0]}: never evaluated.
        value = context.get(name)
        return "" if value is None else str(value)

    return _PLACEHOLDER_RE.sub(replace, text or "")


def placeholders_in(text: str) -> list[str]:
    """Placeholder names used in ``text``, in order of first appearance (no duplicates)."""
    seen = []
    for match in _PLACEHOLDER_RE.finditer(text or ""):
        name = _name(match)
        if name not in seen:
            seen.append(name)
    return seen


def unknown_placeholders(text: str) -> list[str]:
    return [name for name in placeholders_in(text) if name not in PLACEHOLDERS]


def meta_body(body: str, parameter_names: list[str]) -> str:
    """The wording to submit to Meta: {first_name} -> {{1}} following ``parameter_names``."""
    order = {name: index + 1 for index, name in enumerate(parameter_names)}

    def replace(match):
        name = _name(match)
        if name in order:
            return "{{%d}}" % order[name]
        return match.group(0)

    return _PLACEHOLDER_RE.sub(replace, body or "")


def single_line(value) -> str:
    """Collapse newlines/tabs/runs of spaces (WhatsApp template parameters and email subjects)."""
    return re.sub(r"\s+", " ", str(value or "")).strip()
