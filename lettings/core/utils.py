"""Small shared helpers: money, dates, payment references."""

import calendar
import secrets
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

CENT = Decimal("0.01")
ZERO = Decimal("0.00")

# Unambiguous characters only (no 0/O, 1/I/L, 2/Z, 5/S, 8/B) so references survive being
# typed into a banking app and read back from a bank statement.
REFERENCE_ALPHABET = "ACDEFHJKMNPRTUVWXY34679"


def money(value) -> Decimal:
    """Coerce to a 2-decimal Decimal, rounding half up (euro cents)."""
    if value is None:
        return ZERO
    if not isinstance(value, Decimal):
        value = Decimal(str(value))
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def format_eur(value) -> str:
    amount = money(value)
    sign = "-" if amount < 0 else ""
    return f"{sign}€{abs(amount):,.2f}"


def split_amount(total, parts: int) -> list[Decimal]:
    """Split ``total`` into ``parts`` amounts that differ by at most one cent and sum exactly."""
    if parts <= 0:
        return []
    total_cents = int(money(total) * 100)
    base, remainder = divmod(total_cents, parts)
    return [money(Decimal(base + (1 if i < remainder else 0)) / 100) for i in range(parts)]


def generate_reference(prefix: str = "R", length: int = 6) -> str:
    return prefix + "".join(secrets.choice(REFERENCE_ALPHABET) for _ in range(length))


def normalise_reference(text: str) -> str:
    """Uppercase and strip everything but letters/digits, for matching references in bank data."""
    return "".join(ch for ch in (text or "").upper() if ch.isalnum())


def today() -> date:
    """Today's date in the project time zone (Europe/Dublin)."""
    return timezone.localdate()


def add_months(d: date, months: int) -> date:
    """Add calendar months, clamping the day (31 Jan + 1 month = 28/29 Feb)."""
    month_index = d.month - 1 + months
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def academic_year_label(d: date) -> str:
    """Irish academic years run roughly September to May: 2026-12-05 -> "2026/27"."""
    start_year = d.year if d.month >= 8 else d.year - 1
    return f"{start_year}/{str(start_year + 1)[-2:]}"


def days_inclusive(start: date, end: date) -> int:
    return (end - start).days + 1


def daterange_overlap(a_start: date, a_end: date, b_start: date, b_end: date):
    """Return (start, end) of the overlap of two inclusive date ranges, or None."""
    start = max(a_start, b_start)
    end = min(a_end, b_end)
    if start > end:
        return None
    return start, end


def last_day_of_month(d: date) -> date:
    return date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])


def first_day_of_month(d: date) -> date:
    return d.replace(day=1)


def week_after(d: date) -> date:
    return d + timedelta(days=7)
