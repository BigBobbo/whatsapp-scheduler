"""Text helpers for reading bank narratives: folding, tokens, names and fuzzy comparison.

Bank narratives are short, upper-cased, free text typed by the payer ("J O'BRIEN RK7 M3QX").
Everything here works on a *folded* form: upper-case ASCII letters and digits separated by
single spaces, with accents and apostrophes removed ("Oisín O'Brien" -> "OISIN OBRIEN").
No third-party dependencies: a small Jaro-Winkler is included for fuzzy name matching.
"""

import re
import unicodedata

_APOSTROPHES = re.compile(r"['’‘`´]")
_NON_ALNUM = re.compile(r"[^A-Z0-9]+")

# Words that appear in bank narratives but are (almost) never part of a payer's name. Months that
# are also first names (May, June, August) and "Bill" are deliberately left out.
NOISE_WORDS = frozenset(
    """
    SEPA CREDIT CREDITS TRANSFER TRANSFERS TRANSF CT SCT INST INSTANT PAYMENT PAYMENTS PMT PMNT PYMT
    TFR TRF XFER FROM TO BY VIA REF REFERENCE REFS BOI BOFI IBP BGC GIRO BANK BANKING ONLINE MOBILE APP
    LODGEMENT LODGMENT LODG LODGE INWARD INW FT FPI FPS INTERNET PHONE RENT RENTS DEPOSIT MONTH MONTHLY
    THE FOR AND OF PAY PAID EUR EURO EUROS BRANCH ATM CASH CHQ CHEQUE CHEQUES DD SO STO STANDING ORDER
    ROOM HOUSE ACCOUNT ACC ACCT AC CR DR NO NUMBER IE INV INVOICE OTHER MISC MR MRS MS MISS DR
    JAN FEB MAR APR JUN JUL AUG SEP SEPT OCT NOV DEC JANUARY FEBRUARY MARCH APRIL JULY
    SEPTEMBER OCTOBER NOVEMBER DECEMBER REVOLUT AIB PTSB
    """.split()
)


def fold(text) -> str:
    """Upper-case ASCII words separated by single spaces, accents and apostrophes removed."""
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = _APOSTROPHES.sub("", text.upper())
    return " ".join(_NON_ALNUM.sub(" ", text).split())


def compact(text) -> str:
    """Letters and digits only: "rk7 m3-qx" -> "RK7M3QX"."""
    return fold(text).replace(" ", "")


def has_digit(token: str) -> bool:
    return any(ch.isdigit() for ch in token)


def name_words(text) -> list[str]:
    """Folded words that could be part of a person's name (no digits, no banking noise)."""
    return [w for w in fold(text).split() if not has_digit(w) and w not in NOISE_WORDS]


def narrative_name_tokens(text) -> tuple[set[str], set[str]]:
    """Return (words, initials) from a narrative, adding joined neighbours so that
    "O BRIEN" or "MC CARTHY" also match "OBRIEN" / "MCCARTHY"."""
    words = name_words(text)
    tokens = {w for w in words if len(w) >= 2}
    initials = {w for w in words if len(w) == 1}
    for left, right in zip(words, words[1:]):
        tokens.add(left + right)
    return tokens, initials


def name_tokens(name) -> list[str]:
    """Tokens for a person's (part) name, plus the joined form for multi-word names."""
    words = [w for w in fold(name).split() if not has_digit(w)]
    tokens = list(words)
    if len(words) > 1:
        tokens.append("".join(words))
    return tokens


def jaro_winkler(a: str, b: str, prefix_scale: float = 0.1) -> float:
    """Jaro-Winkler similarity in [0, 1]."""
    if a == b:
        return 1.0
    len_a, len_b = len(a), len(b)
    if not len_a or not len_b:
        return 0.0
    window = max(max(len_a, len_b) // 2 - 1, 0)
    a_flags = [False] * len_a
    b_flags = [False] * len_b
    matches = 0
    for i, ch in enumerate(a):
        for j in range(max(0, i - window), min(i + window + 1, len_b)):
            if not b_flags[j] and b[j] == ch:
                a_flags[i] = b_flags[j] = True
                matches += 1
                break
    if not matches:
        return 0.0
    transpositions = 0
    k = 0
    for i in range(len_a):
        if a_flags[i]:
            while not b_flags[k]:
                k += 1
            if a[i] != b[k]:
                transpositions += 1
            k += 1
    transpositions //= 2
    jaro = (matches / len_a + matches / len_b + (matches - transpositions) / matches) / 3
    prefix = 0
    for x, y in zip(a[:4], b[:4]):
        if x != y:
            break
        prefix += 1
    return jaro + prefix * prefix_scale * (1 - jaro)


def tokens_match(a: str, b: str) -> bool:
    """Same name token, allowing a small typo in longer names ("MURPHEY" ~ "MURPHY")."""
    if a == b:
        return True
    if min(len(a), len(b)) >= 5:
        return jaro_winkler(a, b) >= 0.92
    return False


def within_one_edit(a: str, b: str) -> bool:
    """True if ``a`` and ``b`` differ by at most one insertion, deletion, substitution or
    swap of two neighbouring characters."""
    if a == b:
        return True
    len_a, len_b = len(a), len(b)
    if abs(len_a - len_b) > 1:
        return False
    if len_a == len_b:
        diffs = [i for i in range(len_a) if a[i] != b[i]]
        if len(diffs) == 1:
            return True
        return (
            len(diffs) == 2
            and diffs[1] == diffs[0] + 1
            and a[diffs[0]] == b[diffs[1]]
            and a[diffs[1]] == b[diffs[0]]
        )
    if len_a > len_b:
        a, b = b, a
    i = j = 0
    skipped = False
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            i += 1
            j += 1
        elif skipped:
            return False
        else:
            skipped = True
            j += 1
    return True


def trigrams(text: str) -> set[str]:
    return {text[i : i + 3] for i in range(len(text) - 2)}
