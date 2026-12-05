"""Bank pages: accounts, statement upload, the review queue and each credit's audit trail.

Every view is landlord-only (viewers may look but not change anything) and every query is
scoped to ``request.organisation``. The work is done by ``banking.services``.
"""

import os
import secrets
from collections import Counter
from datetime import date
from urllib.parse import urlencode

from django.contrib import messages
from django.core import signing
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Max, Prefetch
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core.mixins import can_edit, landlord_required
from core.utils import add_months, format_eur, today
from tenancies.models import Tenancy, TenancyMember

from . import parsers, services
from .forms import AssignForm, BankAccountForm, ColumnMapForm, IgnoreForm, UploadForm, member_choices
from .models import BankAccount, BankTransaction, ImportBatch, MatchSuggestion
from .providers import ProviderError, get_provider

Status = BankTransaction.Status
UPLOAD_SALT = "banking.upload"
UPLOAD_MAX_AGE = 60 * 60  # the column-mapping step must be finished within an hour
CONSENT_SESSION_KEY = "banking_consent"
REVIEW_LIMIT = 50
DEFAULT_ACCOUNT_NAME = "Bank of Ireland - rent account"


# --- Helpers -----------------------------------------------------------------------------------


def _accounts(request):
    return BankAccount.objects.filter(organisation=request.organisation)


def _transactions(request):
    return BankTransaction.objects.filter(account__organisation=request.organisation)


def _get_transaction(request, pk) -> BankTransaction:
    return get_object_or_404(
        _transactions(request).select_related(
            "account",
            "batch",
            "matched_by",
            "payment",
            "payment__member__tenant",
            "payment__member__room",
            "payment__member__tenancy__property",
        ),
        pk=pk,
    )


def _post_id(request, name) -> int:
    value = request.POST.get(name, "")
    if not value.isdigit():
        raise Http404("Not found")
    return int(value)


def _next_url(request, default):
    target = request.POST.get("next") or request.GET.get("next")
    if target and url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return target
    return default


def _who(txn) -> str:
    member = txn.matched_member
    if member is None:
        return "the tenant"
    return f"{member.tenant.full_name} (whole house)" if txn.split_house else member.tenant.full_name


def _done(request, txn, message, *, error=False):
    """Finish a review action: an in-place fragment for htmx, else a message and a redirect."""
    if getattr(request, "htmx", False):
        txn.refresh_from_db()
        return render(request, "banking/_review_done.html", {"txn": txn, "message": message, "error": error})
    (messages.error if error else messages.success)(request, message)
    return redirect(_next_url(request, reverse("banking:transaction", args=[txn.pk])))


# --- Overview ----------------------------------------------------------------------------------


@landlord_required
def home(request):
    organisation = request.organisation
    accounts = list(
        _accounts(request).annotate(
            n_transactions=Count("transactions", distinct=True), last_import=Max("batches__uploaded_at")
        )
    )
    example = (
        TenancyMember.objects.filter(tenancy__organisation=organisation, tenancy__status=Tenancy.Status.ACTIVE)
        .select_related("tenant")
        .order_by("tenancy__property__name", "id")
        .first()
    )
    context = {
        "title": "Bank",
        "accounts": accounts,
        "summary": services.month_summary(organisation),
        "month": today(),
        "batches": ImportBatch.objects.filter(account__organisation=organisation).select_related("account", "uploaded_by")[:6],
        "review_count": services.review_count(organisation),
        "consent_warnings": services.consent_warnings(organisation),
        "example_member": example,
    }
    return render(request, "banking/home.html", context)


# --- Upload ------------------------------------------------------------------------------------


@landlord_required
def import_statement(request):
    accounts = _accounts(request).filter(is_active=True)
    if request.method == "POST" and request.POST.get("stage") == "map":
        return _import_map_step(request, accounts)
    initial = {}
    wanted = request.GET.get("account", "")
    if wanted.isdigit() and accounts.filter(pk=int(wanted)).exists():
        initial["account"] = int(wanted)
    form = UploadForm(request.POST or None, request.FILES or None, accounts=accounts, initial=initial)
    if request.method == "POST" and form.is_valid():
        account = form.cleaned_data["account"]
        filename = os.path.basename(form.cleaned_data["file"].name or "")[:255]
        text = form.cleaned_data["text"]
        try:
            batch = services.import_statement(
                account, text, filename=filename, user=request.user, fmt=form.cleaned_data["format"]
            )
        except parsers.NeedsColumnMap as need:
            return _render_map_step(request, account, filename, text, need)
        except parsers.StatementError as exc:
            form.add_error("file", str(exc))
        else:
            return _import_finished(request, batch)
    return render(request, "banking/import.html", {"title": "Upload a statement", "form": form, "accounts": accounts})


def _render_map_step(request, account, filename, text, need, form=None):
    payload = signing.dumps(
        {"a": account.pk, "u": request.user.pk, "f": filename, "t": text, "h": need.header_index},
        salt=UPLOAD_SALT,
        compress=True,
    )
    if form is None:
        form = ColumnMapForm(headers=need.headers, initial=ColumnMapForm.initial_from(need.suggested))
    context = {
        "title": "Which column is which?",
        "form": form,
        "need": need,
        "account": account,
        "filename": filename,
        "payload": payload,
    }
    return render(request, "banking/import_map.html", context)


def _import_map_step(request, accounts):
    try:
        data = signing.loads(request.POST.get("payload", ""), salt=UPLOAD_SALT, max_age=UPLOAD_MAX_AGE)
    except signing.BadSignature:
        data = None
    if not data or data.get("u") != request.user.pk:
        messages.error(request, "That upload has expired. Please upload the file again.")
        return redirect("banking:import")
    account = accounts.filter(pk=data.get("a")).first()
    if account is None:
        raise Http404("Not found")
    text, filename, header_index = data["t"], data["f"], data["h"]
    need = parsers.needs_map(parsers.read_rows(text), header_index, "Tell us which column is which.")
    form = ColumnMapForm(request.POST, headers=need.headers)
    if form.is_valid():
        column_map = form.cleaned_data["column_map"]
        column_map.header_index = header_index
        try:
            batch = services.import_statement(
                account,
                text,
                filename=filename,
                user=request.user,
                column_map=column_map,
                remember_map=form.cleaned_data["remember"],
            )
        except parsers.StatementError as exc:
            form.add_error(None, str(exc))
        else:
            return _import_finished(request, batch)
    return _render_map_step(request, account, filename, text, need, form=form)


def _import_finished(request, batch):
    if batch.rows_new:
        messages.success(request, f"Statement uploaded: {batch.rows_new} new credit{'s' if batch.rows_new != 1 else ''}.")
    else:
        messages.info(request, "Statement uploaded. There were no new credits in it.")
    return redirect("banking:batch", pk=batch.pk)


@landlord_required
def batch_detail(request, pk):
    batch = get_object_or_404(
        ImportBatch.objects.select_related("account", "uploaded_by"), pk=pk, account__organisation=request.organisation
    )
    transactions = list(
        batch.transactions.select_related("payment__member__tenant", "payment__member__tenancy__property").order_by(
            "booking_date", "id"
        )
    )
    counts = Counter(t.status for t in transactions)
    context = {
        "title": "Upload results",
        "batch": batch,
        "transactions": transactions,
        "counts": counts,
        "open_count": counts[Status.SUGGESTED] + counts[Status.UNMATCHED],
    }
    return render(request, "banking/batch.html", context)


# --- Review ------------------------------------------------------------------------------------


def _with_open_suggestions(queryset):
    return queryset.prefetch_related(
        Prefetch(
            "suggestions",
            queryset=MatchSuggestion.objects.filter(rejected_at__isnull=True)
            .select_related("member__tenant", "member__room", "member__tenancy__property")
            .order_by("-score", "id"),
            to_attr="open_suggestions",
        )
    )


@landlord_required
def review(request):
    suggested = _with_open_suggestions(
        _transactions(request).filter(status=Status.SUGGESTED).select_related("account").order_by("-booking_date", "-id")
    )
    unmatched = _transactions(request).filter(status=Status.UNMATCHED).select_related("account").order_by("-booking_date", "-id")
    page = Paginator(unmatched, 20).get_page(request.GET.get("page"))
    context = {
        "title": "Review bank credits",
        "suggested": list(suggested[:REVIEW_LIMIT]),
        "suggested_count": suggested.count(),
        "page": page,
        "unmatched_count": page.paginator.count,
        "member_groups": member_choices(request.organisation),
        "review_limit": REVIEW_LIMIT,
        "can_edit": can_edit(request),
        "next_url": request.get_full_path(),
        "inline": True,  # review actions update the page in place with htmx
    }
    return render(request, "banking/review.html", context)


@landlord_required
@require_POST
def rematch(request):
    summary = services.run_matching(request.organisation, user=request.user)
    if summary.total == 0:
        messages.info(request, "There's nothing waiting to be matched.")
    else:
        messages.success(
            request,
            f"Matching re-run: {summary.matched} matched, {summary.suggested} with suggestions, "
            f"{summary.unmatched} still need you.",
        )
    return redirect(_next_url(request, reverse("banking:review")))


@landlord_required
@require_POST
def accept(request, pk):
    txn = _get_transaction(request, pk)
    suggestion = get_object_or_404(
        MatchSuggestion.objects.select_related("member__tenant"),
        pk=_post_id(request, "suggestion"),
        transaction=txn,
        rejected_at__isnull=True,
    )
    try:
        services.accept_suggestion(suggestion, request.user)
    except services.MatchError as exc:
        return _done(request, txn, str(exc), error=True)
    txn = _get_transaction(request, pk)
    return _done(request, txn, f"Matched {format_eur(txn.amount)} to {_who(txn)}.")


@landlord_required
@require_POST
def reject(request, pk):
    txn = _get_transaction(request, pk)
    suggestion = get_object_or_404(
        MatchSuggestion.objects.select_related("member__tenant"),
        pk=_post_id(request, "suggestion"),
        transaction=txn,
        rejected_at__isnull=True,
    )
    try:
        services.reject_suggestion(suggestion, request.user)
    except services.MatchError as exc:
        return _done(request, txn, str(exc), error=True)
    message = f"OK, it isn't from {suggestion.member.tenant.full_name}."
    if getattr(request, "htmx", False):
        # Keep the credit on screen with whatever suggestions are left (or the assign form).
        txn = _with_open_suggestions(_transactions(request).select_related("account")).get(pk=txn.pk)
        context = {
            "txn": txn,
            "flash": message,
            "member_groups": member_choices(request.organisation),
            "can_edit": True,
            "next_url": _next_url(request, reverse("banking:review")),
            "inline": True,
        }
        return render(request, "banking/_review_item.html", context)
    return _done(request, txn, message)


@landlord_required
@require_POST
def assign(request, pk):
    txn = _get_transaction(request, pk)
    form = AssignForm(request.POST, organisation=request.organisation)
    if not form.is_valid():
        problems = [e for errors in form.errors.values() for e in errors]
        return _done(request, txn, problems[0] if problems else "Choose a tenant.", error=True)
    try:
        services.assign_transaction(
            txn,
            form.cleaned_data["member"],
            request.user,
            split_house=form.cleaned_data["split_house"],
            link_existing=not form.cleaned_data["record_new"],
        )
    except services.MatchError as exc:
        return _done(request, txn, str(exc), error=True)
    txn = _get_transaction(request, pk)
    return _done(request, txn, f"Matched {format_eur(txn.amount)} to {_who(txn)}.")


@landlord_required
@require_POST
def ignore(request, pk):
    txn = _get_transaction(request, pk)
    form = IgnoreForm(request.POST)
    note = form.cleaned_data["note"] if form.is_valid() else ""
    try:
        services.ignore_transaction(txn, request.user, note=note)
    except services.MatchError as exc:
        return _done(request, txn, str(exc), error=True)
    return _done(request, txn, f"Ignored {format_eur(txn.amount)} from {txn.booking_date:%d %b}. You can restore it any time.")


@landlord_required
@require_POST
def restore(request, pk):
    txn = _get_transaction(request, pk)
    try:
        txn = services.restore_transaction(txn, request.user)
    except services.MatchError as exc:
        return _done(request, txn, str(exc), error=True)
    return _done(request, txn, "Restored. We've run matching on it again.")


@landlord_required
@require_POST
def unmatch(request, pk):
    txn = _get_transaction(request, pk)
    who, created = _who(txn), txn.payment_created
    try:
        services.unmatch_transaction(txn, request.user)
    except services.MatchError as exc:
        return _done(request, txn, str(exc), error=True)
    if created:
        return _done(request, txn, f"Unmatched. The payment from {who} has been taken out of the rent ledger.")
    return _done(request, txn, f"Unmatched. The payment from {who} is still in the rent ledger, just no longer linked.")


# --- Transactions ------------------------------------------------------------------------------


def _month_filter(value):
    try:
        year, month = (int(part) for part in value.split("-"))
        return date(year, month, 1)
    except (ValueError, AttributeError):
        return None


@landlord_required
def transactions(request):
    queryset = _transactions(request).select_related(
        "account", "payment__member__tenant", "payment__member__tenancy__property"
    )
    filters = {"status": "", "account": "", "month": "", "q": ""}
    status = request.GET.get("status", "")
    if status in Status.values:
        queryset = queryset.filter(status=status)
        filters["status"] = status
    account = request.GET.get("account", "")
    if account.isdigit():
        queryset = queryset.filter(account_id=int(account))
        filters["account"] = account
    month = _month_filter(request.GET.get("month", ""))
    if month is not None:
        queryset = queryset.filter(booking_date__gte=month, booking_date__lt=add_months(month, 1))
        filters["month"] = f"{month:%Y-%m}"
    query = request.GET.get("q", "").strip()[:100]
    if query:
        queryset = queryset.filter(narrative__icontains=query)
        filters["q"] = query
    page = Paginator(queryset.order_by("-booking_date", "-id"), 50).get_page(request.GET.get("page"))
    context = {
        "title": "Bank credits",
        "page": page,
        "filters": filters,
        "accounts": _accounts(request),
        "statuses": Status.choices,
        "querystring": urlencode({k: v for k, v in filters.items() if v}),
    }
    return render(request, "banking/transactions.html", context)


@landlord_required
def transaction_detail(request, pk):
    txn = _get_transaction(request, pk)
    suggestions = list(
        txn.suggestions.select_related(
            "member__tenant", "member__room", "member__tenancy__property", "rejected_by"
        ).order_by("-score", "id")
    )
    allocations = []
    if txn.payment_id:
        allocations = list(
            txn.payment.allocations.select_related("charge", "charge__member__tenant").order_by("charge__due_date", "id")
        )
    context = {
        "title": f"Credit of {format_eur(txn.amount)}",
        "txn": txn,
        "open_suggestions": [s for s in suggestions if s.rejected_at is None],
        "rejected_suggestions": [s for s in suggestions if s.rejected_at is not None and s.score > 0],
        "allocations": allocations,
        "events": txn.events.select_related("user"),
        "member_groups": member_choices(request.organisation) if txn.is_open else [],
        "can_edit": can_edit(request),
    }
    return render(request, "banking/transaction.html", context)


# --- Accounts ----------------------------------------------------------------------------------


@landlord_required
def accounts(request):
    organisation = request.organisation
    existing = _accounts(request)
    initial = {"bank": BankAccount.Bank.BOI, "iban_last4": organisation.iban.replace(" ", "")[-4:].upper()}
    if not existing.exists():
        initial["name"] = DEFAULT_ACCOUNT_NAME
    form = BankAccountForm(request.POST or None, organisation=organisation, initial=initial)
    if request.method == "POST" and form.is_valid():
        account = form.save(commit=False)
        account.organisation = organisation
        account.save()
        messages.success(request, f"Added {account.name}. Upload a statement to start matching.")
        return redirect("banking:accounts")
    context = {
        "title": "Bank accounts",
        "form": form,
        "accounts": existing.annotate(
            n_transactions=Count("transactions", distinct=True), last_import=Max("batches__uploaded_at")
        ),
    }
    return render(request, "banking/accounts.html", context)


@landlord_required
def account_edit(request, pk):
    account = get_object_or_404(BankAccount, pk=pk, organisation=request.organisation)
    form = BankAccountForm(request.POST or None, instance=account, organisation=request.organisation)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Bank account saved.")
        return redirect("banking:accounts")
    context = {"title": f"Edit {account.name}", "form": form, "account": account, "provider": get_provider(account)}
    return render(request, "banking/account_form.html", context)


@landlord_required
@require_POST
def connect(request, pk):
    """Start open-banking consent at the bank (aggregator accounts only)."""
    account = get_object_or_404(BankAccount, pk=pk, organisation=request.organisation)
    provider = get_provider(account)
    if not account.is_aggregator or not provider.is_configured():
        messages.error(request, "Automatic bank feeds aren't available yet. Upload a CSV statement instead.")
        return redirect("banking:account_edit", pk=account.pk)
    state = secrets.token_urlsafe(24)
    request.session[CONSENT_SESSION_KEY] = {"account": account.pk, "state": state}
    redirect_url = request.build_absolute_uri(reverse("banking:consent_return", args=[account.pk]))
    try:
        url = provider.start_consent(account, redirect_url, state=state)
    except ProviderError as exc:
        messages.error(request, str(exc))
        return redirect("banking:account_edit", pk=account.pk)
    if not str(url).startswith("https://"):
        messages.error(request, "The bank connection returned an unexpected address, so we stopped. Please try again.")
        return redirect("banking:account_edit", pk=account.pk)
    return HttpResponseRedirect(url)


@landlord_required
def consent_return(request, pk):
    """Where the bank sends the landlord back after they authorise access."""
    if not can_edit(request):
        raise PermissionDenied("Your role is read-only.")
    account = get_object_or_404(BankAccount, pk=pk, organisation=request.organisation)
    pending = request.session.pop(CONSENT_SESSION_KEY, None) or {}
    state = request.GET.get("state", "")
    if pending.get("account") != account.pk or not state or not secrets.compare_digest(str(pending.get("state", "")), state):
        messages.error(request, "That bank connection didn't match what we started. Please connect again.")
        return redirect("banking:account_edit", pk=account.pk)
    provider = get_provider(account)
    try:
        provider.complete_consent(account, request.GET.dict())
    except ProviderError as exc:
        messages.error(request, str(exc))
        return redirect("banking:account_edit", pk=account.pk)
    account.consent_expires_at = provider.consent_expiry(account)
    account.save(update_fields=["external_account_id", "external_session_id", "consent_expires_at", "updated_at"])
    messages.success(request, "Bank connected. New payments will be fetched up to four times a day.")
    return redirect("banking:accounts")


@landlord_required
@require_POST
def disconnect(request, pk):
    """Stop the bank feed for an account and forget its connection."""
    account = get_object_or_404(BankAccount, pk=pk, organisation=request.organisation)
    provider = get_provider(account)
    if hasattr(provider, "disconnect"):
        provider.disconnect(account)
    else:
        account.external_account_id = ""
        account.consent_expires_at = None
    account.external_session_id = ""
    account.save(update_fields=["external_account_id", "external_session_id", "consent_expires_at", "updated_at"])
    messages.success(request, "Bank feed disconnected. You can still upload statements.")
    return redirect("banking:account_edit", pk=account.pk)
