"""Read bank statement CSV files. Credits only.

Supported layouts:

- **Bank of Ireland 365 Online** "recent transactions" export (community-documented layout):
  ``Date, Details, Debit, Credit, Balance`` with dd/mm/yyyy dates.
- **Bank of Ireland Business On Line** 90-day statement CSV. Its layout isn't publicly
  documented, so it is recognised by its column names (a posting date, a value date, a
  narrative and debit/credit or amount columns). When the columns aren't recognised the
  landlord maps them once and the mapping is remembered for that account.
- **Any other CSV** (AIB, PTSB, Revolut, ...): columns are recognised from common headings, or
  the landlord maps date / description / credit + debit (or one signed amount) / balance.

Files are parsed defensively: byte-order marks, UTF-16, preamble lines above the headings,
blank lines, footers, thousands separators, euro signs, ``CR``/``DR`` markers, ``(12.00)``
negatives and decimal commas are all handled. Dates may be dd/mm/yyyy, yyyy-mm-dd or
dd-Mon-yyyy (and a few close variants).

GDPR: payments *out* of the account describe other people (silent parties). They are counted and
dropped here and never leave this module.
"""

import csv
import hashlib
import io
import re
from collections import Counter, namedtuple
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from core.utils import money

from .text import NOISE_WORDS, compact, fold, has_digit

MAX_ROWS = 20000
MAX_PREAMBLE_ROWS = 30
MAX_NARRATIVE = 500
SAMPLE_ROWS = 5

FORMAT_LABELS = {
    "boi_365": "Bank of Ireland 365 Online CSV",
    "boi_bol": "Bank of Ireland Business On Line CSV",
    "csv": "CSV (columns recognised automatically)",
    "saved_map": "CSV (your saved columns)",
    "generic": "CSV (columns you chose)",
    "aggregator": "Open banking feed",
}

FORMAT_CHOICES = [
    ("auto", "Work it out for me"),
    ("boi_365", "Bank of Ireland 365 Online (recent transactions CSV)"),
    ("boi_bol", "Bank of Ireland Business On Line (statement CSV)"),
    ("generic", "Another CSV: I'll choose the columns"),
]

DATE_FORMATS = {
    "dd/mm/yyyy": ["%d/%m/%Y", "%d/%m/%y", "%d-%m-%Y", "%d.%m.%Y"],
    "yyyy-mm-dd": ["%Y-%m-%d", "%Y/%m/%d"],
    "dd-Mon-yyyy": ["%d-%b-%Y", "%d %b %Y", "%d-%b-%y", "%d %b %y", "%d-%B-%Y", "%d %B %Y"],
    "mm/dd/yyyy": ["%m/%d/%Y", "%m/%d/%y"],
}
# "auto" never guesses US-style month-first dates: Irish banks use day-first.
AUTO_DATE_FORMATS = DATE_FORMATS["dd/mm/yyyy"] + DATE_FORMATS["yyyy-mm-dd"] + DATE_FORMATS["dd-Mon-yyyy"]

DATE_FORMAT_CHOICES = [
    ("auto", "Work it out for me"),
    ("dd/mm/yyyy", "dd/mm/yyyy"),
    ("yyyy-mm-dd", "yyyy-mm-dd"),
    ("dd-Mon-yyyy", "dd-Mon-yyyy, e.g. 05-Dec-2026"),
    ("mm/dd/yyyy", "mm/dd/yyyy (US style)"),
]

# Column headings, normalised (lower case, words only), in order of preference.
BOOKING_DATE_HEADERS = (
    "booking date", "posting date", "posted date", "posted transactions date", "transaction date",
    "trans date", "txn date", "entry date", "date", "completed date", "date completed", "started date",
    "date started",
)
VALUE_DATE_HEADERS = ("value date",)
CREDIT_HEADERS = ("credit", "credits", "credit amount", "money in", "paid in", "lodgements", "lodgement", "credit eur")
DEBIT_HEADERS = ("debit", "debits", "debit amount", "money out", "paid out", "withdrawals", "debit eur")
AMOUNT_HEADERS = ("amount", "transaction amount", "amount eur", "signed amount", "net amount", "value")
BALANCE_HEADERS = ("balance", "running balance", "account balance", "ledger balance", "balance eur", "closing balance")
CURRENCY_HEADERS = ("currency", "posted currency", "transaction currency", "ccy")
ID_HEADERS = ("transaction id", "id", "transaction reference", "bank reference", "unique id", "fitid")
STATE_HEADERS = ("state", "status")
PAYER_HEADERS = ("payer", "payer name", "counterparty", "counterparty name", "remitter", "originator", "from")
DESCRIPTION_HEADERS = (
    "details", "description", "narrative", "transaction details", "transaction description", "particulars",
    "memo", "reference", "payment reference", "remittance information", "remittance info", "text",
    "payer", "payer name", "counterparty", "counterparty name", "remitter", "originator", "from",
)
DESCRIPTION_PREFIXES = ("description", "narrative", "details")
BOI_365_HEADERS = {"date", "details", "debit", "credit", "balance"}
NOT_COMPLETED_STATES = {"PENDING", "REVERTED", "DECLINED", "FAILED", "CANCELLED", "CANCELED"}

Row = namedtuple("Row", "line cells")


class StatementError(Exception):
    """A problem with an uploaded file, explained in plain English for the landlord."""


class NeedsColumnMap(StatementError):
    """We couldn't tell which column is which: ask the landlord (see ``ColumnMapForm``)."""

    def __init__(self, message, *, headers, sample, header_index, suggested=None):
        super().__init__(message)
        self.headers = headers
        self.sample = sample
        self.header_index = header_index
        self.suggested = suggested


@dataclass
class ColumnMap:
    """Which column holds what (0-based indexes). Either ``credit`` (+ optional ``debit``) or a
    signed ``amount`` is required. ``header_index`` is the row holding the headings (-1: none)."""

    date: int
    description: list[int]
    credit: int | None = None
    debit: int | None = None
    amount: int | None = None
    balance: int | None = None
    value_date: int | None = None
    currency: int | None = None
    external_id: int | None = None
    payer: int | None = None
    state: int | None = None
    date_format: str = "auto"
    header_index: int = 0

    def to_dict(self) -> dict:
        data = asdict(self)
        data.pop("header_index")
        return data

    @classmethod
    def from_dict(cls, data: dict, header_index: int = 0) -> "ColumnMap":
        known = {f for f in cls.__dataclass_fields__ if f != "header_index"}
        values = {k: v for k, v in (data or {}).items() if k in known}
        return cls(header_index=header_index, **values)

    def errors(self) -> list[str]:
        problems = []
        if self.date is None:
            problems.append("Choose the column with the transaction date.")
        if not self.description:
            problems.append("Choose at least one column describing the payment.")
        if self.credit is None and self.amount is None:
            problems.append("Choose the money-in column, or one amount column where money out is negative.")
        if self.credit is not None and self.amount is not None:
            problems.append("Choose either a money-in column or a single amount column, not both.")
        if self.date_format not in DATE_FORMATS and self.date_format != "auto":
            problems.append("Choose a date format.")
        return problems


@dataclass
class ParsedTransaction:
    booking_date: date
    amount: Decimal  # always > 0: credits only
    narrative: str
    value_date: date | None = None
    balance_after: Decimal | None = None
    currency: str = "EUR"
    external_id: str = ""
    counterparty_name: str = ""
    reference_text: str = ""
    line: int = 0


@dataclass
class ParseResult:
    detected_format: str
    credits: list[ParsedTransaction] = field(default_factory=list)
    rows_total: int = 0
    debits_skipped: int = 0
    invalid: list[tuple[int, str]] = field(default_factory=list)
    headers: list[str] = field(default_factory=list)
    column_map: ColumnMap | None = None
    first_date: date | None = None  # statement period, from every dated row (in and out)
    last_date: date | None = None

    @property
    def label(self):
        return format_label(self.detected_format)

    @property
    def header_signature(self) -> list[str]:
        return [normalise_header(h) for h in self.headers]


def format_label(code: str) -> str:
    return FORMAT_LABELS.get(code, code or "Unknown")


# --- Low-level readers -------------------------------------------------------------------------


def decode(content) -> str:
    """Bytes from an upload -> text, handling BOMs, UTF-16 and Windows-1252."""
    if isinstance(content, str):
        text = content
    else:
        data = bytes(content)
        if data.startswith(b"%PDF"):
            raise StatementError("This is a PDF statement. Download the CSV version from your bank instead.")
        if data.startswith(b"PK\x03\x04"):
            raise StatementError("This looks like an Excel file. Open it and save it as CSV, then upload that.")
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            text = data.decode("utf-16", errors="replace")
        else:
            try:
                text = data.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = data.decode("cp1252", errors="replace")
    text = text.lstrip("﻿")
    if "\x00" in text:
        raise StatementError("This doesn't look like a CSV file. Export a CSV statement from your bank and try again.")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _sniff_delimiter(text: str) -> str:
    lines = [line for line in text.split("\n")[:60] if line.strip()]
    best, best_score = ",", (0, 0)
    for delimiter in (",", ";", "\t", "|"):
        counts = Counter(len(cells) for cells in csv.reader(lines, delimiter=delimiter) if len(cells) > 1)
        if not counts:
            continue
        width, rows = counts.most_common(1)[0]
        score = (rows, width)
        if score > best_score:
            best, best_score = delimiter, score
    return best


def read_rows(text: str) -> list[Row]:
    """All non-blank rows with their line numbers, cells stripped."""
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=_sniff_delimiter(text))
    rows = []
    for cells in reader:
        cells = [c.strip() for c in cells]
        if any(cells):
            rows.append(Row(reader.line_num, cells))
            if len(rows) > MAX_ROWS:
                raise StatementError(f"This file has more than {MAX_ROWS:,} rows. Export a shorter date range.")
    return rows


def normalise_header(text) -> str:
    text = re.sub(r"\(.*?\)", " ", str(text or "").lower())
    text = text.replace("€", " eur ")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


_TIME_PART = re.compile(r"[ T](?=\d{1,2}:\d{2})")


def parse_date(text, fmt="auto") -> date | None:
    """Parse a statement date; ``None`` if it isn't one (headings, footers, totals)."""
    value = str(text or "").strip().strip('"').strip()
    if not value:
        return None
    value = _TIME_PART.split(value, maxsplit=1)[0].strip()
    value = re.sub(r"(?i)\bsept\b", "Sep", value)
    formats = DATE_FORMATS.get(fmt) or AUTO_DATE_FORMATS
    for pattern in formats:
        try:
            parsed = datetime.strptime(value, pattern).date()
        except ValueError:
            continue
        if 2000 <= parsed.year <= 2100:
            return parsed
    return None


_CURRENCY_JUNK = re.compile(r"(?i)[€£$\s  ']|EUR|GBP|USD")


def parse_amount(text) -> Decimal | None:
    """Parse a money amount: "€1,234.56", "1.234,56", "(12.00)", "12.00 DR", "-5". ``None`` if blank
    or unreadable."""
    value = str(text or "").strip()
    if not value:
        return None
    negative = False
    upper = value.upper()
    if upper.endswith("DR"):
        negative, value = True, value[:-2]
    elif upper.endswith("CR"):
        value = value[:-2]
    value = value.strip()
    if value.startswith("(") and value.endswith(")"):
        negative, value = True, value[1:-1]
    value = value.replace("−", "-").replace("–", "-")
    value = _CURRENCY_JUNK.sub("", value)
    if value.startswith("-"):
        negative, value = not negative, value[1:]
    elif value.startswith("+"):
        value = value[1:]
    if value.endswith("-"):
        negative, value = not negative, value[:-1]
    if not value:
        return None
    if "," in value and "." in value:
        if value.rfind(",") > value.rfind("."):
            value = value.replace(".", "").replace(",", ".")
        else:
            value = value.replace(",", "")
    elif "," in value:
        if re.fullmatch(r"\d{1,3}(,\d{3})+", value):
            value = value.replace(",", "")
        elif re.fullmatch(r"\d+,\d{1,2}", value):
            value = value.replace(",", ".")
        else:
            return None
    elif value.count(".") > 1:
        if not re.fullmatch(r"\d{1,3}(\.\d{3})+", value):
            return None
        value = value.replace(".", "")
    if not re.fullmatch(r"\d+(\.\d+)?|\.\d+", value):
        return None
    try:
        amount = money(Decimal(value))
    except InvalidOperation:
        return None
    return -amount if negative else amount


# --- Narratives --------------------------------------------------------------------------------

_REF_MARKER = re.compile(r"(?i)\b(?:REF|REFERENCE|RF|ROC|RFB)\b[\s:./#-]*([A-Z0-9][A-Z0-9 /-]{2,30})")


def split_narrative(narrative: str) -> tuple[str, str]:
    """Best-effort (payer name, reference) from a free-text bank narrative.

    "SEPA CREDIT TRANSFER J O'BRIEN RK7M3QX RENT" -> ("J O'BRIEN", "RK7M3QX"). The matching engine
    doesn't rely on these (it reads the whole narrative); they are shown to the landlord.
    """
    narrative = narrative or ""
    reference = ""
    marker = _REF_MARKER.search(narrative)
    if marker:
        reference = " ".join(marker.group(1).split())
    else:
        for word in re.split(r"[\s/]+", narrative):
            token = compact(word)
            if 5 <= len(token) <= 18 and has_digit(token) and any(ch.isalpha() for ch in token):
                reference = token
                break
    name = []
    for word in narrative.split():
        folded = fold(word)
        is_name_word = folded and not has_digit(folded) and folded not in NOISE_WORDS
        if is_name_word:
            name.append(word.strip(",.;:-/"))
        elif name:
            break
    return " ".join(name)[:140], reference[:140]


# --- Column detection --------------------------------------------------------------------------


def _find(norm, candidates, exclude=()):
    for candidate in candidates:
        for index, heading in enumerate(norm):
            if index not in exclude and heading == candidate:
                return index
    return None


def auto_map(headers) -> ColumnMap | None:
    """Recognise columns from their headings; ``None`` if the essentials aren't all there."""
    norm = [normalise_header(h) for h in headers]
    value_date = _find(norm, VALUE_DATE_HEADERS)
    booking = _find(norm, BOOKING_DATE_HEADERS, exclude={value_date})
    if booking is None:
        booking, value_date = value_date, None
    credit = _find(norm, CREDIT_HEADERS)
    debit = _find(norm, DEBIT_HEADERS)
    amount = _find(norm, AMOUNT_HEADERS) if credit is None else None
    balance = _find(norm, BALANCE_HEADERS)
    used = {booking, value_date, credit, debit, amount, balance} - {None}
    currency = _find(norm, CURRENCY_HEADERS, exclude=used)
    external_id = _find(norm, ID_HEADERS, exclude=used)
    state = _find(norm, STATE_HEADERS, exclude=used)
    payer = _find(norm, PAYER_HEADERS, exclude=used)
    used |= {currency, external_id, state} - {None}
    description = [
        i
        for i, heading in enumerate(norm)
        if i not in used and heading and (heading in DESCRIPTION_HEADERS or heading.startswith(DESCRIPTION_PREFIXES))
    ]
    if booking is None or (credit is None and amount is None) or not description:
        return None
    return ColumnMap(
        date=booking,
        description=description,
        credit=credit,
        debit=debit,
        amount=amount,
        balance=balance,
        value_date=value_date,
        currency=currency,
        external_id=external_id,
        payer=payer,
        state=state,
    )


def _boi_365_map(norm) -> ColumnMap:
    return ColumnMap(
        date=norm.index("date"),
        description=[norm.index("details")],
        debit=norm.index("debit"),
        credit=norm.index("credit"),
        balance=norm.index("balance"),
        date_format="dd/mm/yyyy",
    )


def _looks_like_header(cells) -> bool:
    norm = [n for n in (normalise_header(c) for c in cells) if n]
    if len(norm) < 3 or any(parse_date(c) for c in cells):
        return False  # headings never hold dates ("Statement date,05/12/2026,..." is preamble)
    has_date = any(n in BOOKING_DATE_HEADERS or n in VALUE_DATE_HEADERS or "date" in n.split() for n in norm)
    has_money = any(
        n in CREDIT_HEADERS or n in DEBIT_HEADERS or n in AMOUNT_HEADERS or {"credit", "debit", "amount"} & set(n.split())
        for n in norm
    )
    return has_date and has_money


def find_header(rows) -> int | None:
    for index, row in enumerate(rows[:MAX_PREAMBLE_ROWS]):
        if _looks_like_header(row.cells):
            return index
    return None


def _guess_layout(rows) -> int:
    """Header index for files whose headings we don't recognise (-1: no heading row)."""
    widths = Counter(len(r.cells) for r in rows[:50])
    width = widths.most_common(1)[0][0] if widths else 0
    for index, row in enumerate(rows[:MAX_PREAMBLE_ROWS]):
        if len(row.cells) == width:
            # A full-width row that already holds a date is data: the file has no heading row.
            return -1 if any(parse_date(c) for c in row.cells) else index
    return -1


def _column_names(rows, header_index) -> list[str]:
    width = max((len(r.cells) for r in rows[max(header_index, 0) : header_index + 50]), default=0)
    if header_index >= 0:
        names = list(rows[header_index].cells)
        width = max(width, len(names))
        names += [""] * (width - len(names))
        return [name or f"Column {i + 1}" for i, name in enumerate(names)]
    return [f"Column {i + 1}" for i in range(width)]


def needs_map(rows, header_index, message, suggested=None) -> NeedsColumnMap:
    sample = [row.cells for row in rows[header_index + 1 : header_index + 1 + SAMPLE_ROWS]]
    return NeedsColumnMap(
        message,
        headers=_column_names(rows, header_index),
        sample=sample,
        header_index=header_index,
        suggested=suggested,
    )


# --- Parsing -----------------------------------------------------------------------------------


def _cell(cells, index):
    if index is None or index < 0 or index >= len(cells):
        return ""
    return cells[index]


def parse_rows(rows, column_map: ColumnMap, detected_format: str) -> ParseResult:
    """Apply a column map to the rows below the heading. Credits are kept; debits are counted."""
    cm = column_map
    result = ParseResult(detected_format=detected_format, column_map=cm)
    result.headers = _column_names(rows, cm.header_index)
    started = cm.header_index >= 0
    for row in rows[cm.header_index + 1 :]:
        cells = row.cells
        booked = parse_date(_cell(cells, cm.date), cm.date_format)
        if not started:
            # No heading row: skip any preamble lines above the first dated row.
            if booked is None:
                continue
            started = True
        result.rows_total += 1
        if cm.state is not None and _cell(cells, cm.state).upper() in NOT_COMPLETED_STATES:
            result.invalid.append((row.line, "not completed"))
            continue
        if booked is None:
            result.invalid.append((row.line, "no date"))
            continue
        if cm.amount is not None:
            amount = parse_amount(_cell(cells, cm.amount))
        else:
            credit = parse_amount(_cell(cells, cm.credit))
            debit = parse_amount(_cell(cells, cm.debit)) if cm.debit is not None else None
            if credit:
                amount = credit
            elif debit:
                amount = -abs(debit)
            else:
                amount = credit if credit is not None else debit
        if amount is None or amount == 0:
            result.invalid.append((row.line, "no amount"))
            continue
        result.first_date = min(result.first_date or booked, booked)
        result.last_date = max(result.last_date or booked, booked)
        if amount < 0:
            result.debits_skipped += 1  # silent-party data: count it, keep nothing
            continue
        narrative = " ".join(" ".join(_cell(cells, i) for i in cm.description).split())[:MAX_NARRATIVE]
        counterparty, reference = split_narrative(narrative)
        payer = " ".join(_cell(cells, cm.payer).split())
        currency = _cell(cells, cm.currency).upper()
        result.credits.append(
            ParsedTransaction(
                booking_date=booked,
                amount=amount,
                narrative=narrative or "(no description)",
                value_date=parse_date(_cell(cells, cm.value_date), cm.date_format) if cm.value_date is not None else None,
                balance_after=parse_amount(_cell(cells, cm.balance)) if cm.balance is not None else None,
                currency=currency if re.fullmatch(r"[A-Z]{3}", currency) else "EUR",
                external_id=_cell(cells, cm.external_id)[:200],
                counterparty_name=(payer or counterparty)[:140],
                reference_text=reference,
                line=row.line,
            )
        )
    return result


def parse_statement(content, *, fmt="auto", column_map: ColumnMap | None = None, remembered=None, bank="") -> ParseResult:
    """Parse an uploaded statement.

    ``fmt`` is the landlord's hint (see ``FORMAT_CHOICES``); ``column_map`` a mapping they chose;
    ``remembered`` the mapping saved on the account (``BankAccount.column_map``); ``bank`` the
    account's bank code. Raises ``NeedsColumnMap`` when we can't tell the columns apart and
    ``StatementError`` for files we can't read at all.
    """
    rows = read_rows(decode(content))
    if not rows:
        raise StatementError("This file is empty.")

    if column_map is not None:
        result = parse_rows(rows, column_map, "generic")
        if result.rows_total and not result.credits and not result.debits_skipped:
            raise needs_map(
                rows,
                column_map.header_index,
                "We couldn't read any dates or amounts with those columns. Check the date column and its format.",
                suggested=column_map,
            )
        return result

    remembered = remembered or {}
    header_index = find_header(rows)
    if header_index is None:
        # Headings we don't recognise (or none at all): use the account's saved mapping if this
        # file has the same layout, otherwise ask.
        guessed = _guess_layout(rows)
        names = [normalise_header(h) for h in _column_names(rows, guessed)]
        if fmt != "generic" and remembered.get("map") and remembered.get("headers") == names:
            return _parse_or_ask(rows, ColumnMap.from_dict(remembered["map"], guessed), "saved_map")
        raise needs_map(rows, guessed, _unknown_columns_message(fmt))
    headers = rows[header_index].cells
    norm = [normalise_header(h) for h in headers]
    preamble = " ".join(" ".join(r.cells) for r in rows[:header_index]).lower()

    if fmt == "generic":
        suggested = None
        if remembered.get("headers") == norm:
            suggested = ColumnMap.from_dict(remembered.get("map"), header_index)
        suggested = suggested or auto_map(headers)
        if suggested is not None:
            suggested.header_index = header_index
        raise needs_map(rows, header_index, "Tell us which column is which. We'll remember it for this account.", suggested)

    if remembered.get("headers") == norm and remembered.get("map"):
        column_map, detected = ColumnMap.from_dict(remembered["map"], header_index), "saved_map"
    elif set(n for n in norm if n) == BOI_365_HEADERS:
        column_map, detected = _boi_365_map(norm), "boi_365"
    else:
        column_map = auto_map(headers)
        if column_map is None:
            raise needs_map(rows, header_index, _unknown_columns_message(fmt))
        is_bol = column_map.value_date is not None or "business on line" in preamble or "business online" in preamble
        detected = "boi_bol" if fmt == "boi_bol" or (bank == "boi" and is_bol) else "csv"
    column_map.header_index = header_index
    return _parse_or_ask(rows, column_map, detected)


def _unknown_columns_message(fmt) -> str:
    if fmt == "boi_bol":
        return (
            "We didn't recognise the columns in this Business On Line file. Tell us which column is which; "
            "we'll remember it for this account."
        )
    return "We didn't recognise the columns in this file. Tell us which column is which; we'll remember it."


def _parse_or_ask(rows, column_map, detected) -> ParseResult:
    result = parse_rows(rows, column_map, detected)
    if result.rows_total and not result.credits and not result.debits_skipped:
        raise needs_map(
            rows,
            column_map.header_index,
            "We found the columns but couldn't read any dates or amounts. Check which column is which.",
            suggested=column_map,
        )
    return result


# --- De-duplication ----------------------------------------------------------------------------


def duplicate_key(booking_date, amount, currency, narrative) -> str:
    """Identity of a credit ignoring its running balance (used to spot re-uploads)."""
    return f"{booking_date.isoformat()}|{money(amount)}|{(currency or 'EUR').upper()}|{fold(narrative)}"


def fingerprints(parsed: list[ParsedTransaction]) -> list[str]:
    """Stable fingerprints: the provider's id when there is one, else a hash of date, amount,
    currency, normalised narrative and balance. Identical rows in one file get a running number so
    two genuine same-day payments from the same person are both kept."""
    seen = Counter()
    result = []
    for pt in parsed:
        if pt.external_id:
            raw = f"id|{pt.external_id.strip()}"
        else:
            balance = "" if pt.balance_after is None else str(money(pt.balance_after))
            base = f"{duplicate_key(pt.booking_date, pt.amount, pt.currency, pt.narrative)}|{balance}"
            seen[base] += 1
            raw = f"{base}|{seen[base]}"
        result.append(hashlib.sha256(raw.encode("utf-8")).hexdigest())
    return result
