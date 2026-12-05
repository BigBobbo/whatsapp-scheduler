"""Phone number normalisation to E.164 (+353851234567), with Irish defaults.

Tenants type numbers every way imaginable: "085 123 4567", "+353 (0)85 123 4567",
"00353 85 1234567", "353851234567" (WhatsApp's own format). WhatsApp needs the full
international number, and matching replies to tenants needs one canonical form.
"""

import re

DEFAULT_COUNTRY_CODE = "353"  # Ireland

_SEPARATORS = re.compile(r"[\s\-./()]")


def normalise_phone(raw, default_country_code: str = DEFAULT_COUNTRY_CODE) -> str:
    """Return the number in E.164 form ("+353851234567"), or "" if it isn't a usable number."""
    if not raw:
        return ""
    text = str(raw).strip().replace("(0)", "")
    text = _SEPARATORS.sub("", text)
    if text.startswith("+"):
        digits, international = text[1:], True
    elif text.startswith("00"):
        digits, international = text[2:], True
    else:
        digits, international = text, False
    if not digits.isdigit():
        return ""
    if not international:
        if digits.startswith("0"):
            # National format with the trunk 0: 085 123 4567 -> 353 85 123 4567.
            digits = default_country_code + digits[1:]
        elif digits.startswith(default_country_code) and len(digits) >= len(default_country_code) + 7:
            pass  # Already international without the "+" (WhatsApp wa_id format).
        elif default_country_code == "353" and len(digits) == 9 and digits.startswith("8"):
            digits = default_country_code + digits  # Irish mobile typed without the leading 0.
        elif len(digits) >= 10:
            pass  # A full international number without "+", e.g. 447700900123 from WhatsApp.
        else:
            return ""
    # "+353 085..." written with the trunk 0 after the country code.
    if digits.startswith(default_country_code + "0"):
        digits = default_country_code + digits[len(default_country_code) + 1 :]
    if not 8 <= len(digits) <= 15 or digits[0] == "0":
        return ""
    return "+" + digits


def whatsapp_id(e164: str) -> str:
    """WhatsApp's recipient format: the E.164 number without the "+"."""
    return (e164 or "").lstrip("+")


def looks_like_phone(value: str) -> bool:
    """True for strings that are plausibly phone numbers (digits, optional +), not BSUIDs."""
    compact = _SEPARATORS.sub("", str(value or ""))
    return bool(re.fullmatch(r"\+?\d{7,15}", compact))
