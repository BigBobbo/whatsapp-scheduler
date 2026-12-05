"""Bank import and rent reconciliation. Views, the sync command and other apps call these.

Public API:

- ``import_statement(account, content, ...)``: parse an uploaded CSV, store new credits, match them.
- ``store_transactions(account, parsed, batch=...)``: de-duplicate and store parsed credits.
- ``run_matching(organisation, transactions=None, user=None)``: (re-)run the matching cascade.
- ``accept_suggestion`` / ``reject_suggestion`` / ``assign_transaction`` / ``ignore_transaction`` /
  ``restore_transaction`` / ``unmatch_transaction``: the landlord's decisions. Every one is
  reversible and recorded in ``TransactionEvent``.
- ``month_summary(organisation, month)`` / ``review_count(organisation)``: numbers for dashboards.
- ``transaction_for_payment(payment)``: the bank credit behind a ledger payment, if any.
- ``sync_account(account)``: fetch from an open-banking aggregator (used by ``banking_sync``).

Matching records money with ``ledger.services.record_payment`` (bank transfer, received on the
booking date, the narrative as reference). Whole-house payments are recorded against the payer
with ``allocate=False`` and then spread over the housemates' oldest open rent charges with
``allocate_payment(plan=...)``. Unmatching deletes the payment it created (and so its
allocations); a payment that was already in the ledger is only unlinked.
"""

import logging
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Count, F, Max, Sum
from django.utils import timezone

from core.utils import ZERO, first_day_of_month, format_eur, last_day_of_month, money, today
from ledger.models import Payment
from ledger.services import allocate_payment, apply_credit, record_payment
from tenancies.models import Tenancy, TenancyMember

from . import parsers
from .matching import MatchContext, payer_key
from .models import BankAccount, BankTransaction, ImportBatch, MatchSuggestion, PayerAlias, TransactionEvent
from .providers import ConsentRequired, ProviderError, get_provider
from .text import compact

logger = logging.getLogger(__name__)

Status = BankTransaction.Status
Rule = BankTransaction.Rule
Action = TransactionEvent.Action
OPEN_STATUSES = (Status.UNMATCHED, Status.SUGGESTED)
EXISTING_PAYMENT_WINDOW = timedelta(days=3)
MAX_UNATTENDED_SYNCS_PER_DAY = 4  # PSD2 / Bank of Ireland: refreshes without the customer present
SYNC_OVERLAP = timedelta(days=5)
FIRST_SYNC_DAYS = 90


class MatchError(Exception):
    """A decision that can't be applied (already matched, wrong organisation...), worded for the landlord."""


# --- Importing ---------------------------------------------------------------------------------


def import_statement(
    account: BankAccount,
    content,
    *,
    filename: str = "",
    user=None,
    fmt: str = "auto",
    column_map: parsers.ColumnMap | None = None,
    remember_map: bool = False,
) -> ImportBatch:
    """Parse an uploaded statement, store its new credits and match them.

    Raises ``parsers.NeedsColumnMap`` when the landlord has to say which column is which, and
    ``parsers.StatementError`` when the file can't be read. The file itself is never stored.
    """
    result = parsers.parse_statement(
        content, fmt=fmt, column_map=column_map, remembered=account.column_map, bank=account.bank
    )
    with transaction.atomic():
        batch = ImportBatch.objects.create(
            account=account,
            uploaded_by=user,
            source=ImportBatch.Source.UPLOAD,
            filename=(filename or "")[:255],
            detected_format=result.detected_format,
            rows_total=result.rows_total,
            rows_skipped_debits=result.debits_skipped,
            rows_invalid=len(result.invalid),
            first_date=result.first_date,
            last_date=result.last_date,
        )
        new, duplicates, dropped = store_transactions(account, result.credits, batch=batch)
        batch.rows_new = len(new)
        batch.rows_duplicate = duplicates
        batch.rows_skipped_debits += dropped
        batch.save(update_fields=["rows_new", "rows_duplicate", "rows_skipped_debits"])
        if remember_map and result.column_map is not None:
            account.column_map = {"headers": result.header_signature, "map": result.column_map.to_dict()}
            account.save(update_fields=["column_map", "updated_at"])
    run_matching(account.organisation, transactions=new, user=user)
    return batch


def store_transactions(account: BankAccount, parsed, *, batch=None) -> tuple[list[BankTransaction], int, int]:
    """Store parsed credits that aren't already on the account.

    Returns ``(new transactions, duplicates, debits dropped)``. A credit is a duplicate when its
    fingerprint is known, or when the same date, amount and narrative is already stored and one of
    the two copies has no running balance (exports don't always show one).
    """
    dropped = sum(1 for pt in parsed if pt.amount <= 0)
    parsed = [pt for pt in parsed if pt.amount > 0]  # credits only, whatever the source
    if not parsed:
        return [], 0, dropped
    prints = parsers.fingerprints(parsed)
    exact = dict(
        BankTransaction.objects.filter(account=account, fingerprint__in=prints).values_list("fingerprint", "id")
    )
    exact_ids = set(exact.values())
    dates = [pt.booking_date for pt in parsed]
    twins = defaultdict(list)
    for row in BankTransaction.objects.filter(account=account, booking_date__range=(min(dates), max(dates))).values(
        "id", "booking_date", "amount", "currency", "narrative", "balance_after"
    ):
        if row["id"] not in exact_ids:
            key = parsers.duplicate_key(row["booking_date"], row["amount"], row["currency"], row["narrative"])
            twins[key].append(row)

    new, duplicates = [], 0
    for pt, fingerprint in zip(parsed, prints):
        if fingerprint in exact:
            duplicates += 1
            continue
        if not pt.external_id:
            key = parsers.duplicate_key(pt.booking_date, pt.amount, pt.currency, pt.narrative)
            twin = next(
                (row for row in twins[key] if pt.balance_after is None or row["balance_after"] is None), None
            )
            if twin is not None:
                twins[key].remove(twin)
                duplicates += 1
                continue
        try:
            with transaction.atomic():
                txn = BankTransaction.objects.create(
                    account=account,
                    batch=batch,
                    booking_date=pt.booking_date,
                    value_date=pt.value_date,
                    amount=money(pt.amount),
                    currency=(pt.currency or "EUR").upper()[:3],
                    narrative=(pt.narrative or "(no description)")[:500],
                    counterparty_name=(pt.counterparty_name or "")[:140],
                    reference_text=(pt.reference_text or "")[:140],
                    external_id=(pt.external_id or "")[:200],
                    fingerprint=fingerprint,
                    balance_after=pt.balance_after,
                )
        except IntegrityError:  # stored by a parallel upload a moment ago
            duplicates += 1
            continue
        new.append(txn)
    return new, duplicates, dropped


# --- Matching ----------------------------------------------------------------------------------


@dataclass
class MatchSummary:
    matched: int = 0
    suggested: int = 0
    unmatched: int = 0
    errors: int = 0

    def add(self, status):
        if status == Status.MATCHED:
            self.matched += 1
        elif status == Status.SUGGESTED:
            self.suggested += 1
        elif status == Status.UNMATCHED:
            self.unmatched += 1

    @property
    def total(self):
        return self.matched + self.suggested + self.unmatched


def run_matching(organisation, transactions=None, user=None) -> MatchSummary:
    """Run the matching cascade over open (unmatched or suggested) credits, oldest first.

    Matched and ignored credits are never touched. Each credit is matched in its own database
    transaction so one failure can't undo the others.
    """
    account_ids = set(BankAccount.objects.filter(organisation=organisation).values_list("id", flat=True))
    if transactions is None:
        transactions = BankTransaction.objects.filter(
            account_id__in=account_ids, status__in=OPEN_STATUSES, payment__isnull=True
        ).order_by("booking_date", "id")
    else:
        transactions = sorted(transactions, key=lambda t: (t.booking_date, t.pk))
    context = MatchContext(organisation)
    summary = MatchSummary()
    for txn in transactions:
        if txn.account_id not in account_ids:
            continue
        try:
            summary.add(match_transaction(txn, context, user=user))
        except Exception:  # keep going: one bad row must not block the rest of the statement
            logger.exception("Matching failed for bank transaction %s", txn.pk)
            summary.errors += 1
    return summary


def match_transaction(txn: BankTransaction, context: MatchContext, user=None) -> str:
    """Match one open credit: record the payment, store suggestions, or leave it unmatched."""
    with transaction.atomic():
        txn = _lock(txn)
        if not txn.is_open or txn.payment_id:
            return txn.status
        rejected = set(txn.suggestions.filter(rejected_at__isnull=False).values_list("member_id", flat=True))
        decision = context.decide(txn, rejected_ids=rejected)
        if decision.auto is not None:
            candidate = decision.auto
            _settle(
                txn,
                candidate.member,
                split_house=candidate.split_house,
                rule=candidate.rule,
                confidence=candidate.score,
                reason=candidate.reason,
                matched_by=None,
                actor=user,
                action=Action.MATCHED,
                context=context,
            )
            return txn.status
        previous = txn.status
        keep = []
        for candidate in decision.suggestions:  # rejected tenants are never candidates
            suggestion, _ = MatchSuggestion.objects.update_or_create(
                transaction=txn,
                member=candidate.member,
                defaults={
                    "score": candidate.score,
                    "reason": candidate.reason,
                    "rule": candidate.rule,
                    "split_house": candidate.split_house,
                },
            )
            keep.append(suggestion.pk)
        # Unchanged suggestions keep their ids, so a review page that's already open still works.
        txn.suggestions.filter(rejected_at__isnull=True).exclude(pk__in=keep).delete()
        txn.status = decision.status
        txn.match_confidence = decision.suggestions[0].score if decision.suggestions else 0
        txn.match_reason = (decision.note or (decision.suggestions[0].reason if decision.suggestions else ""))[:255]
        txn.save(update_fields=["status", "match_confidence", "match_reason"])
        if txn.status == Status.SUGGESTED and previous != Status.SUGGESTED:
            names = ", ".join(c.member.tenant.full_name for c in decision.suggestions)
            _log(txn, Action.SUGGESTED, user, f"Possible: {names}")
        return txn.status


def _lock(txn) -> BankTransaction:
    return BankTransaction.objects.select_for_update().select_related("account", "account__organisation").get(pk=txn.pk)


def _log(txn, action, user=None, note=""):
    return TransactionEvent.objects.create(transaction=txn, action=action, user=user, note=(note or "")[:255])


def find_existing_payment(txn: BankTransaction, member: TenancyMember, split_house=False):
    """A bank-transfer payment already in the ledger for this tenant (or house), same amount, within
    3 days and not linked to another credit: recorded by hand before the statement was imported."""
    payments = Payment.objects.filter(
        organisation_id=txn.account.organisation_id,
        amount=txn.amount,
        method=Payment.Method.BANK_TRANSFER,
        received_on__range=(txn.booking_date - EXISTING_PAYMENT_WINDOW, txn.booking_date + EXISTING_PAYMENT_WINDOW),
        bank_transaction__isnull=True,
    )
    payments = payments.filter(tenancy_id=member.tenancy_id) if split_house else payments.filter(member=member)
    return min(payments, key=lambda p: (abs((p.received_on - txn.booking_date).days), p.pk), default=None)


def _settle(txn, member, *, split_house, rule, confidence, reason, matched_by, actor, action, context=None, link_existing=True):
    """Record (or link) the ledger payment for a credit and mark it matched. Caller holds the lock."""
    organisation = txn.account.organisation
    if member.tenancy.organisation_id != organisation.pk:
        raise MatchError("That tenant belongs to another organisation.")
    if split_house and member.tenancy.kind != Tenancy.Kind.JOINT:
        raise MatchError("Only rent on a joint lease can be split across the house.")
    payment = find_existing_payment(txn, member, split_house) if link_existing else None
    created = payment is None
    if created:
        common = {
            "amount": txn.amount,
            "received_on": txn.booking_date,
            "member": member,
            "method": Payment.Method.BANK_TRANSFER,
            "payer_name": txn.counterparty_name,
            "reference": txn.narrative[:140],
            "notes": f"From the {txn.account.name} statement.",
            "created_by": actor,
        }
        if split_house:
            payment = record_payment(organisation, allocate=False, **common)
            plan = (context or MatchContext(organisation)).house_plan(member, txn.amount, txn.booking_date)
            if plan:
                allocate_payment(payment, plan=plan)
        else:
            payment = record_payment(organisation, **common)
    txn.payment = payment
    txn.payment_created = created
    txn.split_house = split_house
    txn.status = Status.MATCHED
    txn.match_rule = rule
    txn.match_confidence = confidence
    txn.match_reason = reason[:255]
    txn.matched_at = timezone.now()
    txn.matched_by = matched_by
    txn.save()
    txn.suggestions.filter(rejected_at__isnull=True).delete()
    if context is not None:
        context.forget([member] + (context.current_members(member.tenancy_id, txn.booking_date) if split_house else []))
    whole = " for the whole house" if split_house else ""
    how = "recorded a new payment" if created else f"linked to the payment already recorded on {payment.received_on:%d %b %Y}"
    _log(txn, action, actor, f"{member.tenant.full_name}{whole}: {how}. {reason}")
    if created:
        # Confirm receipt to the tenant (once per payment) and clear any "I've paid" notices.
        transaction.on_commit(lambda: _notify_payment_received(payment.pk))
    return payment


def _notify_payment_received(payment_pk):
    from messaging.services import notify_payment_received

    payment = Payment.objects.filter(pk=payment_pk).select_related("member__tenant", "organisation").first()
    if payment is not None:
        notify_payment_received(payment)


def _assert_open(txn):
    if txn.status == Status.MATCHED:
        raise MatchError("This credit is already matched. Unmatch it first if it's wrong.")
    if txn.status == Status.IGNORED:
        raise MatchError("This credit is ignored. Restore it first.")


@transaction.atomic
def accept_suggestion(suggestion: MatchSuggestion, user) -> BankTransaction:
    """The landlord confirms a suggested tenant: record the payment and learn the payer."""
    txn = _lock(suggestion.transaction)
    _assert_open(txn)
    suggestion = MatchSuggestion.objects.select_related("member__tenant", "member__tenancy").get(pk=suggestion.pk)
    if suggestion.rejected_at is not None:
        raise MatchError("That suggestion was already rejected.")
    _settle(
        txn,
        suggestion.member,
        split_house=suggestion.split_house,
        rule=suggestion.rule,
        confidence=suggestion.score,
        reason=suggestion.reason,
        matched_by=user,
        actor=user,
        action=Action.ACCEPTED,
    )
    learn_alias(txn, suggestion.member)
    return txn


@transaction.atomic
def reject_suggestion(suggestion: MatchSuggestion, user) -> BankTransaction:
    """Not this tenant. Matching won't suggest them for this credit again."""
    txn = _lock(suggestion.transaction)
    _assert_open(txn)
    suggestion = MatchSuggestion.objects.select_related("member__tenant").get(pk=suggestion.pk)
    if suggestion.rejected_at is None:
        suggestion.rejected_at = timezone.now()
        suggestion.rejected_by = user
        suggestion.save(update_fields=["rejected_at", "rejected_by"])
        _log(txn, Action.REJECTED, user, f"Not {suggestion.member.tenant.full_name}")
    remaining = txn.suggestions.filter(rejected_at__isnull=True).order_by("-score").first()
    txn.status = Status.SUGGESTED if remaining else Status.UNMATCHED
    txn.match_confidence = remaining.score if remaining else 0
    txn.match_reason = remaining.reason if remaining else ""
    txn.save(update_fields=["status", "match_confidence", "match_reason"])
    return txn


@transaction.atomic
def assign_transaction(txn: BankTransaction, member: TenancyMember, user, *, split_house=False, link_existing=True) -> BankTransaction:
    """The landlord says who paid. With ``split_house`` the money pays the whole house's rent."""
    txn = _lock(txn)
    _assert_open(txn)
    _settle(
        txn,
        member,
        split_house=split_house,
        rule=Rule.MANUAL,
        confidence=100,
        reason="Chosen by hand",
        matched_by=user,
        actor=user,
        action=Action.ASSIGNED,
        link_existing=link_existing,
    )
    learn_alias(txn, member)
    return txn


@transaction.atomic
def ignore_transaction(txn: BankTransaction, user, note: str = "") -> BankTransaction:
    """Not rent (a transfer between the landlord's own accounts, a refund...)."""
    txn = _lock(txn)
    if txn.status == Status.MATCHED:
        raise MatchError("This credit is matched. Unmatch it before ignoring it.")
    if txn.status != Status.IGNORED:
        txn.status = Status.IGNORED
        txn.match_confidence = 0
        txn.match_reason = (note or "Not rent")[:255]
        txn.save(update_fields=["status", "match_confidence", "match_reason"])
        txn.suggestions.filter(rejected_at__isnull=True).delete()
        _log(txn, Action.IGNORED, user, note)
    return txn


def restore_transaction(txn: BankTransaction, user) -> BankTransaction:
    """Bring an ignored credit back and run matching on it again."""
    with transaction.atomic():
        txn = _lock(txn)
        if txn.status != Status.IGNORED:
            raise MatchError("Only ignored credits can be restored.")
        txn.status = Status.UNMATCHED
        txn.match_reason = ""
        txn.save(update_fields=["status", "match_reason"])
        _log(txn, Action.RESTORED, user)
    match_transaction(txn, MatchContext(txn.account.organisation), user=user)
    txn.refresh_from_db()
    return txn


@transaction.atomic
def unmatch_transaction(txn: BankTransaction, user) -> BankTransaction:
    """Undo a match. A payment that matching recorded is deleted with its allocations (so every
    charge it paid is owed again); a payment that was already in the ledger is only unlinked. The
    tenant won't be matched to this credit automatically again, and any payer learned from the
    match is forgotten."""
    txn = _lock(txn)
    if txn.status != Status.MATCHED:
        raise MatchError("This credit isn't matched.")
    payment = txn.payment
    created = txn.payment_created
    member = payment.member if payment is not None else None
    affected = set()
    if payment is not None:
        affected = set(payment.allocations.values_list("charge__member_id", flat=True))
        if payment.member_id:
            affected.add(payment.member_id)
    learned = txn.matched_by_id is not None or txn.match_rule == Rule.ALIAS
    rule = txn.match_rule or Rule.MANUAL
    amount = format_eur(txn.amount)

    txn.payment = None
    txn.payment_created = False
    txn.split_house = False
    txn.status = Status.UNMATCHED
    txn.match_rule = ""
    txn.match_confidence = 0
    txn.match_reason = ""
    txn.matched_at = None
    txn.matched_by = None
    txn.save()
    if payment is not None and created:
        payment.delete()
    if member is not None:
        MatchSuggestion.objects.update_or_create(
            transaction=txn,
            member=member,
            defaults={
                "rejected_at": timezone.now(),
                "rejected_by": user,
                "score": 0,
                "reason": "Unmatched by hand",
                "rule": rule,
                "split_house": False,
            },
        )
        if learned:
            forget_alias(txn, member)
    for affected_member in TenancyMember.objects.filter(pk__in=affected):
        apply_credit(affected_member)
    who = member.tenant.full_name if member is not None else "the tenant"
    what = "deleted the payment" if created else "unlinked the payment (it stays in the rent ledger)"
    _log(txn, Action.UNMATCHED, user, f"{amount} from {who}: {what}.")
    return txn


# --- Learning payers ---------------------------------------------------------------------------


def _org_references(organisation) -> list[str]:
    return [
        compact(ref)
        for ref in TenancyMember.objects.filter(tenancy__organisation=organisation).values_list("payment_reference", flat=True)
        if ref
    ]


def learn_alias(txn: BankTransaction, member: TenancyMember) -> PayerAlias | None:
    """Remember who this payer pays for (the landlord just confirmed it)."""
    organisation = txn.account.organisation
    key = payer_key(txn.narrative, txn.counterparty_name, _org_references(organisation))
    if not key:
        return None
    alias, created = PayerAlias.objects.get_or_create(
        organisation=organisation,
        member=member,
        pattern=key,
        defaults={"confirmations": 1, "last_seen": txn.booking_date},
    )
    if not created:
        PayerAlias.objects.filter(pk=alias.pk).update(confirmations=F("confirmations") + 1)
        alias.refresh_from_db()
        if alias.last_seen is None or txn.booking_date > alias.last_seen:
            alias.last_seen = txn.booking_date
            alias.save(update_fields=["last_seen"])
    return alias


def forget_alias(txn: BankTransaction, member: TenancyMember) -> None:
    """Undo one confirmation of the payer behind this credit (after an unmatch)."""
    organisation = txn.account.organisation
    key = payer_key(txn.narrative, txn.counterparty_name, _org_references(organisation))
    if not key:
        return
    aliases = PayerAlias.objects.filter(organisation=organisation, member=member, pattern=key)
    aliases.update(confirmations=F("confirmations") - 1)
    aliases.filter(confirmations__lte=0).delete()


# --- Numbers for pages and dashboards ----------------------------------------------------------


def transactions_for(organisation):
    """Every credit on the organisation's accounts (use this to scope queries)."""
    return BankTransaction.objects.filter(account__organisation=organisation)


def month_summary(organisation, month=None) -> dict:
    """Credits booked in a calendar month, by status: counts and euro totals."""
    month = month or today()
    start, end = first_day_of_month(month), last_day_of_month(month)
    summary = {"month_start": start, "month_end": end, "received_total": ZERO}
    for status in Status.values:
        summary[status] = 0
        summary[f"{status}_total"] = ZERO
    rows = (
        transactions_for(organisation)
        .filter(booking_date__range=(start, end))
        .values("status")
        .annotate(n=Count("id"), total=Sum("amount"))
    )
    for row in rows:
        summary[row["status"]] = row["n"]
        summary[f"{row['status']}_total"] = row["total"] or ZERO
        summary["received_total"] += row["total"] or ZERO
    return summary


def transaction_for_payment(payment) -> BankTransaction | None:
    """The bank credit a ledger payment was matched from, if any (for "from your bank" links)."""
    return BankTransaction.objects.filter(payment=payment).select_related("account").first()


def review_count(organisation) -> int:
    """Credits waiting for the landlord (suggested or unmatched), any month."""
    return transactions_for(organisation).filter(status__in=OPEN_STATUSES).count()


def consent_warnings(organisation, now=None) -> list[BankAccount]:
    """Open-banking accounts whose consent has expired or expires within two weeks."""
    accounts = BankAccount.objects.filter(
        organisation=organisation, is_active=True, provider=BankAccount.Provider.AGGREGATOR
    )
    return [a for a in accounts if a.consent_status(now) in ("expiring", "expired")]


# --- Open-banking sync -------------------------------------------------------------------------


@dataclass
class SyncResult:
    account: BankAccount
    status: str  # synced / skipped / failed
    message: str
    new: int = 0
    duplicates: int = 0
    summary: MatchSummary = field(default_factory=MatchSummary)


def sync_account(account: BankAccount, *, now=None, force=False) -> SyncResult:
    """Fetch new credits for an open-banking account and match them. Upload accounts are a no-op.

    At most ``MAX_UNATTENDED_SYNCS_PER_DAY`` refreshes run in any 24 hours (``force`` skips the
    check; for testing only, the bank will refuse extra refreshes).
    """
    now = now or timezone.now()
    if account.provider != BankAccount.Provider.AGGREGATOR:
        return SyncResult(account, "skipped", "Statement upload account: nothing to fetch.")
    if not account.is_active:
        return SyncResult(account, "skipped", "Account not in use.")
    provider = get_provider(account)
    if not provider.is_configured():
        return SyncResult(account, "skipped", "Open banking isn't set up on this installation.")
    if account.consent_expires_at is None or account.consent_expires_at <= now:
        return SyncResult(account, "skipped", "Bank access has expired or was never given: reconnect the account.")
    recent = account.batches.filter(source=ImportBatch.Source.SYNC, uploaded_at__gt=now - timedelta(hours=24)).count()
    if recent >= MAX_UNATTENDED_SYNCS_PER_DAY and not force:
        return SyncResult(account, "skipped", "Already refreshed 4 times in the last 24 hours (the bank's limit).")
    latest = account.transactions.aggregate(latest=Max("booking_date"))["latest"]
    since = latest - SYNC_OVERLAP if latest else timezone.localdate(now) - timedelta(days=FIRST_SYNC_DAYS)
    try:
        parsed = provider.fetch_transactions(account, since)
    except ConsentRequired as exc:
        return SyncResult(account, "failed", str(exc) or "The bank needs you to reconnect this account.")
    except ProviderError as exc:
        logger.warning("Bank sync failed for account %s: %s", account.pk, exc)
        return SyncResult(account, "failed", str(exc))
    with transaction.atomic():
        batch = ImportBatch.objects.create(
            account=account,
            source=ImportBatch.Source.SYNC,
            detected_format="aggregator",
            uploaded_at=now,
            rows_total=len(parsed),
        )
        new, duplicates, dropped = store_transactions(account, parsed, batch=batch)
        dates = [pt.booking_date for pt in parsed]
        batch.rows_new, batch.rows_duplicate, batch.rows_skipped_debits = len(new), duplicates, dropped
        batch.first_date, batch.last_date = (min(dates), max(dates)) if dates else (None, None)
        batch.save()
        account.last_synced_at = now
        account.consent_expires_at = provider.consent_expiry(account) or account.consent_expires_at
        account.save(update_fields=["last_synced_at", "consent_expires_at", "updated_at"])
    summary = run_matching(account.organisation, transactions=new)
    message = f"{len(new)} new credit{'s' if len(new) != 1 else ''}, {summary.matched} matched."
    return SyncResult(account, "synced", message, new=len(new), duplicates=duplicates, summary=summary)
