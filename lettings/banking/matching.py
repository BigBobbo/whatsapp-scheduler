"""The matching engine: which tenant does a credit on the landlord's account belong to?

A cascade, strongest evidence first:

a. **Reference.** The narrative, upper-cased with only letters and digits kept, contains a tenant's
   payment reference. Inserted spaces don't matter, and one wrong, missing, extra or swapped
   character is tolerated when only one tenant fits. Auto-matched when the amount is plausible
   (no more than the tenant's open charges plus one rent period) or is exactly the whole house's
   rent on a joint tenancy.
b. **Known payer.** A ``PayerAlias`` learned from the landlord's own decisions ("P WALSH" pays for
   Darragh). Two or more confirmations: auto-match; otherwise a suggestion.
c. **Name, amount and date.** A tenant's or guarantor's name appears in the narrative (fuzzy, so
   "O BRIEN" finds O'Brien and "MURPHEY" finds Murphy) and the amount equals a charge due within
   7 days: their rent share, deposit or, on a joint tenancy, the whole house's rent. A suggestion.
d. **Amount only.** Exactly one tenant was expecting this amount around this date: a weak
   suggestion. Anything else stays unmatched for the landlord.

``MatchContext.decide()`` only reads. ``banking.services`` turns a decision into ledger payments
and suggestions (and can undo them).
"""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta
from decimal import Decimal

from core.utils import ZERO, format_eur, money
from ledger.models import Charge
from ledger.services import open_charges
from tenancies.models import Guarantor, Tenancy, TenancyMember

from .models import BankTransaction, PayerAlias
from .text import compact, fold, name_tokens, name_words, narrative_name_tokens, tokens_match, within_one_edit

Rule = BankTransaction.Rule

DATE_WINDOW = 7  # days either side of a charge's due date for name/amount matching
DUE_LOOKAHEAD = timedelta(days=31)  # charges due this soon count towards "open charges"
ARRIVAL_LEAD = timedelta(days=45)  # deposits are often paid before the tenancy starts
DEPARTURE_TAIL = timedelta(days=60)  # arrears are often paid after it ends
ALIAS_AUTO_CONFIRMATIONS = 2
MIN_REFERENCE_LENGTH = 5  # shorter references are only ever matched exactly... and not at all below this
MIN_FUZZY_LENGTH = 6
MIN_PARTIAL_LENGTH = 5
MAX_SUGGESTIONS = 5
NAME_STATUSES = (Tenancy.Status.ACTIVE, Tenancy.Status.ENDED, Tenancy.Status.AWAITING_SIGNATURE)
TITLES = {"MR", "MRS", "MS", "MISS", "DR", "PROF", "FR", "SR"}


@dataclass
class Candidate:
    member: TenancyMember
    score: int  # 0-100
    rule: str
    reason: str
    split_house: bool = False


@dataclass
class Decision:
    auto: Candidate | None = None
    suggestions: list[Candidate] = field(default_factory=list)
    note: str = ""

    @property
    def status(self) -> str:
        if self.auto is not None:
            return BankTransaction.Status.MATCHED
        if self.suggestions:
            return BankTransaction.Status.SUGGESTED
        return BankTransaction.Status.UNMATCHED


@dataclass
class ReferenceHit:
    kind: str = ""  # exact / typo / partial / ambiguous / "" (none)
    members: list = field(default_factory=list)
    reference: str = ""


def _bigrams(text: str) -> set[str]:
    return {text[i : i + 2] for i in range(len(text) - 1)}


def _fuzzy_contains(text: str, reference: str) -> bool:
    """Does ``text`` contain ``reference`` with at most one edit?"""
    length = len(reference)
    for size in (length - 1, length, length + 1):
        if size < 1 or size > len(text):
            continue
        for start in range(len(text) - size + 1):
            if within_one_edit(text[start : start + size], reference):
                return True
    return False


def payer_key(narrative: str, counterparty_name: str = "", references=()) -> str:
    """Normalised "who paid" text used to learn and recognise payers: "J MURPHY".

    Words with digits, banking noise ("SEPA", "TFR", "RENT") and anything that looks like a
    tenant's payment reference are dropped.
    """
    references = set(references)

    def clean(source):
        words = []
        for word in name_words(source):
            if word in references or (len(word) >= MIN_FUZZY_LENGTH and any(within_one_edit(word, r) for r in references)):
                continue
            words.append(word)
        return words

    words = clean(counterparty_name) if counterparty_name else []
    if len("".join(words)) < 3:
        words = clean(narrative)
    key = " ".join(words)
    return key[:140] if len(key.replace(" ", "")) >= 3 else ""


def charge_label(charge) -> str:
    """"the rent due 1 Dec", "the deposit due 1 Sep", ..."""
    due = f"{charge.due_date.day} {charge.due_date:%b}"
    if charge.kind == Charge.Kind.RENT:
        return f"the rent due {due}"
    if charge.kind == Charge.Kind.DEPOSIT:
        return f"the deposit due {due}"
    return f"the charge for {charge.description} due {due}"


def split_by_weights(total: Decimal, weights: list[Decimal]) -> list[Decimal]:
    """Split ``total`` in proportion to ``weights`` to the cent, summing exactly."""
    total = money(total)
    weight_sum = sum(weights, start=ZERO)
    if not weights:
        return []
    if weight_sum <= 0:
        weights = [Decimal(1)] * len(weights)
        weight_sum = Decimal(len(weights))
    cents = int(total * 100)
    raw = [Decimal(cents) * w / weight_sum for w in weights]
    parts = [int(r) for r in raw]
    leftovers = sorted(range(len(raw)), key=lambda i: raw[i] - parts[i], reverse=True)
    for i in leftovers[: cents - sum(parts)]:
        parts[i] += 1
    return [money(Decimal(p) / 100) for p in parts]


class MatchContext:
    """What matching needs to know about one organisation, loaded once per run.

    Open charges are cached per member; call ``forget(members)`` after the ledger changes.
    """

    def __init__(self, organisation):
        self.organisation = organisation
        self.members = list(
            TenancyMember.objects.filter(tenancy__organisation=organisation)
            .exclude(tenancy__status=Tenancy.Status.CANCELLED)
            .select_related("tenant", "tenancy", "tenancy__property", "room")
            .order_by("tenancy__property__name", "room__sort_order", "tenant__last_name", "id")
        )
        self.by_id = {m.pk: m for m in self.members}
        self.by_tenancy = defaultdict(list)
        for member in self.members:
            self.by_tenancy[member.tenancy_id].append(member)
        self.references = {}
        for member in self.members:
            reference = compact(member.payment_reference)
            if len(reference) >= MIN_REFERENCE_LENGTH:
                self.references[reference] = member
        self._reference_bigrams = {ref: _bigrams(ref) for ref in self.references}
        self.guarantors = defaultdict(list)
        for tenant_id, name in Guarantor.objects.filter(tenant__organisation=organisation).values_list("tenant_id", "name"):
            self.guarantors[tenant_id].append(name)
        self.aliases = list(
            PayerAlias.objects.filter(organisation=organisation, confirmations__gt=0).select_related("member")
        )
        self._open = {}

    # --- Ledger lookups ------------------------------------------------------------------------

    def open_charges(self, member) -> list[Charge]:
        if member.pk not in self._open:
            self._open[member.pk] = open_charges(member)
        return self._open[member.pk]

    def forget(self, members=None):
        if members is None:
            self._open.clear()
            return
        for member in members:
            self._open.pop(getattr(member, "pk", member), None)

    def outstanding_due(self, member, by) -> Decimal:
        return sum((c.amount - c.paid for c in self.open_charges(member) if c.due_date <= by), start=ZERO)

    def is_around(self, member, on) -> bool:
        return member.start_date - ARRIVAL_LEAD <= on <= member.end_date + DEPARTURE_TAIL

    def candidates_around(self, on) -> list[TenancyMember]:
        """Tenants who could plausibly be paying on this date (for name and amount matching)."""
        return [m for m in self.members if m.tenancy.status in NAME_STATUSES and self.is_around(m, on)]

    def current_members(self, tenancy_id, on) -> list[TenancyMember]:
        members = self.by_tenancy.get(tenancy_id, [])
        current = [m for m in members if m.start_date <= on <= m.end_date]
        return current or members

    def house_payer(self, tenancy_id, on) -> TenancyMember:
        members = self.current_members(tenancy_id, on)
        return next((m for m in members if m.is_lead), members[0])

    def house_totals(self, member, on) -> set[Decimal]:
        """Amounts that mean "the whole house's rent" on a joint tenancy (empty otherwise)."""
        tenancy = member.tenancy
        if tenancy.kind != Tenancy.Kind.JOINT:
            return set()
        members = self.current_members(tenancy.pk, on)
        if len(members) < 2:
            return set()
        totals = {money(tenancy.rent_amount), money(sum((m.rent_share for m in members), start=ZERO))}
        period_amounts, period_outstanding = [], []
        for m in members:
            due = [c for c in self.open_charges(m) if c.kind == Charge.Kind.RENT and abs((c.due_date - on).days) <= DATE_WINDOW]
            if due:
                period_amounts.append(due[0].amount)
                period_outstanding.append(due[0].amount - due[0].paid)
        if len(period_amounts) == len(members):
            totals.add(money(sum(period_amounts, start=ZERO)))
            totals.add(money(sum(period_outstanding, start=ZERO)))
        totals.discard(ZERO)
        return totals

    def allocation_for(self, member, amount, on) -> str | None:
        """"house" if the amount is exactly the whole house's rent, "member" if it is plausible for
        the tenant alone (open charges due within a month plus one rent period), else None.

        An amount that is both the house's rent and exactly what the tenant owes now, or what they
        owe soon including their deposit (deposit + first month before term), is their own."""
        soon = on + DUE_LOOKAHEAD
        own_soon = self.outstanding_due(member, soon)
        if amount in self.house_totals(member, on):
            deposit_due = any(c.kind == Charge.Kind.DEPOSIT and c.due_date <= soon for c in self.open_charges(member))
            if amount != self.outstanding_due(member, on) and not (deposit_due and amount == own_soon):
                return "house"
        if amount <= own_soon + money(member.rent_share):
            return "member"
        return None

    def expected(self, member, amount, on) -> tuple[str, str] | None:
        """("member", "Rent, December 2026") if the amount equals one of the tenant's open charges
        due within 7 days of ``on``; ("house", ...) if it is the whole house's rent; else None."""
        for charge in self.open_charges(member):
            if abs((charge.due_date - on).days) <= DATE_WINDOW and amount in (charge.amount, charge.amount - charge.paid):
                return "member", charge_label(charge)
        if amount in self.house_totals(member, on):
            due = [
                c
                for m in self.current_members(member.tenancy_id, on)
                for c in self.open_charges(m)
                if c.kind == Charge.Kind.RENT and abs((c.due_date - on).days) <= DATE_WINDOW
            ]
            if due:
                return "house", f"the whole rent for {member.tenancy.property.name}"
        return None

    # --- Evidence ------------------------------------------------------------------------------

    def find_reference(self, narrative, exclude_ids=()) -> ReferenceHit:
        text = compact(narrative)
        if not text:
            return ReferenceHit()
        references = {ref: m for ref, m in self.references.items() if m.pk not in exclude_ids}
        exact = [(ref, m) for ref, m in references.items() if ref in text]
        if exact:
            members = list({m.pk: m for _, m in exact}.values())
            kind = "exact" if len(members) == 1 else "ambiguous"
            return ReferenceHit(kind, members, exact[0][0])
        grams = _bigrams(text)
        close = [
            (ref, m)
            for ref, m in references.items()
            if len(ref) >= MIN_FUZZY_LENGTH and self._reference_bigrams[ref] & grams and _fuzzy_contains(text, ref)
        ]
        if close:
            members = list({m.pk: m for _, m in close}.values())
            return ReferenceHit("typo" if len(members) == 1 else "ambiguous", members, close[0][0])
        cut = [
            (ref, m)
            for ref, m in references.items()
            if len(ref) >= MIN_FUZZY_LENGTH
            and any(text.endswith(ref[:k]) for k in range(len(ref) - 1, MIN_PARTIAL_LENGTH - 1, -1))
        ]
        if len(cut) == 1:
            return ReferenceHit("partial", [cut[0][1]], cut[0][0])
        return ReferenceHit()

    def resolve_alias_member(self, alias, on):
        """An alias follows the tenant into later tenancies with the same landlord."""
        member = self.by_id.get(alias.member_id)
        if member is not None and self.is_around(member, on):
            return member
        tenant_id = alias.member.tenant_id
        later = [m for m in self.members if m.tenant_id == tenant_id and self.is_around(m, on)]
        if later:
            return max(later, key=lambda m: m.start_date)
        return member

    def alias_hits(self, key, narrative, on, exclude_ids=()) -> list[tuple[PayerAlias, TenancyMember]]:
        padded = f" {fold(narrative)} "
        hits = []
        for alias in self.aliases:
            pattern = alias.pattern
            if not pattern:
                continue
            if pattern == key or (len(pattern) >= 5 and f" {pattern} " in padded):
                member = self.resolve_alias_member(alias, on)
                if member is not None and member.pk not in exclude_ids:
                    hits.append((alias, member))
        return hits

    def name_evidence(self, member, tokens, initials) -> tuple[int, str] | None:
        """How strongly the narrative names this tenant (or their guarantor): (score, wording)."""
        tenant = member.tenant
        first = [t for t in name_tokens(tenant.first_name) if len(t) >= 2]
        last = [t for t in name_tokens(tenant.last_name) if len(t) >= 3]

        def found(targets):
            return any(tokens_match(token, target) for token in tokens for target in targets)

        surname, first_name = found(last), found(first)
        initial = bool(first) and first[0][0] in initials
        if surname and first_name:
            return 80, f"the name matches {tenant.full_name}"
        for guarantor in self.guarantors.get(tenant.pk, []):
            words = [w for w in fold(guarantor).split() if len(w) >= 2 and w not in TITLES]
            if len(words) < 2:
                continue
            g_last = [words[-1]] + ([words[-2] + words[-1]] if len(words) > 2 else [])
            if not found([t for t in g_last if len(t) >= 3]):
                continue
            if found([words[0]]):
                return 78, f"the name matches {tenant.first_name}'s guarantor, {guarantor}"
            if words[0][0] in initials:
                return 74, f"the initial and surname match {tenant.first_name}'s guarantor, {guarantor}"
            if not surname:
                return 65, f"the surname matches {tenant.first_name}'s guarantor, {guarantor}"
        if surname and initial:
            return 75, f"the initial and surname match {tenant.full_name}"
        if surname:
            return 65, f"the surname matches {tenant.full_name}"
        return None

    # --- The cascade ---------------------------------------------------------------------------

    def decide(self, txn, rejected_ids=frozenset()) -> Decision:
        if (txn.currency or "EUR").upper() != "EUR":
            return Decision(note="Only payments in euro are matched automatically.")
        amount, on = money(txn.amount), txn.booking_date
        eur = format_eur(amount)
        suggestions: dict[int, Candidate] = {}

        def suggest(member, score, rule, reason, split_house=False):
            current = suggestions.get(member.pk)
            if current is None or score > current.score:
                suggestions[member.pk] = Candidate(member, score, rule, reason[:255], split_house)

        # (a) A tenant's payment reference.
        hit = self.find_reference(txn.narrative, exclude_ids=rejected_ids)
        if hit.kind in ("exact", "typo"):
            member = hit.members[0]
            name, ref = member.tenant.full_name, member.payment_reference
            quoted = f"Quotes {name}'s reference {ref}" if hit.kind == "exact" else (
                f"Quotes {name}'s reference {ref} with one character different"
            )
            score = 100 if hit.kind == "exact" else 92
            allocation = self.allocation_for(member, amount, on)
            if allocation == "house":
                reason = f"{quoted}; {eur} is the whole rent for {member.tenancy.property.name}"
                return Decision(auto=Candidate(member, score, Rule.REFERENCE, reason, split_house=True))
            if allocation == "member":
                return Decision(auto=Candidate(member, score, Rule.REFERENCE, quoted))
            suggest(member, 70, Rule.REFERENCE, f"{quoted}, but {eur} is more than they owe")
        elif hit.kind == "ambiguous":
            for member in hit.members:
                suggest(member, 60, Rule.REFERENCE, f"Quotes a reference like {member.tenant.full_name}'s ({member.payment_reference}), but it could be another tenant's")
        elif hit.kind == "partial":
            member = hit.members[0]
            allocation = self.allocation_for(member, amount, on)
            suggest(
                member,
                70 if allocation else 55,
                Rule.REFERENCE,
                f"Ends with the start of {member.tenant.full_name}'s reference {member.payment_reference} (cut short by the bank?)",
                split_house=allocation == "house",
            )

        # (b) A payer the landlord has confirmed before.
        key = payer_key(txn.narrative, txn.counterparty_name, self.references.keys())
        by_member = {}
        for alias, member in self.alias_hits(key, txn.narrative, on, exclude_ids=rejected_ids):
            best = by_member.get(member.pk)
            if best is None or alias.confirmations > best[0].confirmations:
                by_member[member.pk] = (alias, member)
        if len(by_member) == 1:
            alias, member = next(iter(by_member.values()))
            allocation = self.allocation_for(member, amount, on)
            conflict = any(pk != member.pk for pk in suggestions)
            times = f"{alias.confirmations} time{'s' if alias.confirmations != 1 else ''}"
            if alias.confirmations >= ALIAS_AUTO_CONFIRMATIONS and allocation and not conflict:
                reason = f"Paid by {alias.pattern}, who you've confirmed pays for {member.tenant.full_name} ({times})"
                return Decision(auto=Candidate(member, 90, Rule.ALIAS, reason, split_house=allocation == "house"))
            suggest(
                member,
                75 if allocation else 50,
                Rule.ALIAS,
                f"{alias.pattern} has paid for {member.tenant.full_name} before ({times})",
                split_house=allocation == "house",
            )
        else:
            for alias, member in by_member.values():
                suggest(member, 55, Rule.ALIAS, f"{alias.pattern} has paid for {member.tenant.full_name} before, and for other tenants too")

        # (c) A tenant's or guarantor's name, an amount we expected and a due date close by.
        tokens, initials = narrative_name_tokens(txn.narrative)
        tokens -= {r for r in self.references}
        found = []
        if tokens:
            for member in self.candidates_around(on):
                if member.pk in rejected_ids:
                    continue
                evidence = self.name_evidence(member, tokens, initials)
                if evidence is None:
                    continue
                score, how = evidence
                expected = self.expected(member, amount, on)
                if expected is not None:
                    kind, label = expected
                    found.append([member, score, f"{how[0].upper()}{how[1:]}, and {eur} is {label}", kind == "house"])
                elif score >= 78 and self.allocation_for(member, amount, on) == "member":
                    found.append([member, 45, f"{how[0].upper()}{how[1:]}, but {eur} isn't an amount we expected", False])
        if len(found) > 1:
            for item in found:
                item[1] = max(item[1] - 10, 40)
                item[2] = f"{item[2]} (other tenants match too)"
        for member, score, reason, split in found:
            suggest(member, score, Rule.NAME, reason, split)

        # (d) Only one tenant was expecting exactly this amount around this date.
        if not suggestions:
            expecting, houses = [], set()
            for member in self.candidates_around(on):
                if member.pk in rejected_ids:
                    continue
                expected = self.expected(member, amount, on)
                if expected is None:
                    continue
                if expected[0] == "house":
                    if member.tenancy_id in houses:
                        continue
                    houses.add(member.tenancy_id)
                    member = self.house_payer(member.tenancy_id, on)
                expecting.append((member, expected))
            if len(expecting) == 1:
                member, (kind, label) = expecting[0]
                who = member.tenancy.property.name if kind == "house" else member.tenant.full_name
                suggest(
                    member,
                    30,
                    Rule.AMOUNT,
                    f"Only {who} was expecting {eur} around this date ({label})",
                    split_house=kind == "house",
                )

        ordered = sorted(suggestions.values(), key=lambda c: (-c.score, c.member.tenant.last_name, c.member.pk))
        return Decision(suggestions=ordered[:MAX_SUGGESTIONS])

    # --- Whole-house allocation ----------------------------------------------------------------

    def house_plan(self, payer, amount, on) -> list[tuple[Charge, Decimal]]:
        """Split a whole-house payment across the housemates' oldest open rent charges, in
        proportion to their rent shares. Uses fresh ledger data (not the cache)."""
        members = self.current_members(payer.tenancy_id, on)
        targets = split_by_weights(amount, [money(m.rent_share) for m in members])
        plan = []
        for member, target in zip(members, targets):
            for charge in open_charges(member):
                if target <= 0:
                    break
                if charge.kind != Charge.Kind.RENT:
                    continue
                take = min(charge.amount - charge.paid, target)
                if take > 0:
                    plan.append((charge, take))
                    target -= take
        return plan
