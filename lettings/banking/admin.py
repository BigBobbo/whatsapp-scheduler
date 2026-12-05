from django.contrib import admin

from .models import BankAccount, BankTransaction, ImportBatch, MatchSuggestion, PayerAlias, TransactionEvent


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ["name", "organisation", "bank", "iban_last4", "provider", "is_active", "last_synced_at", "consent_expires_at"]
    list_filter = ["bank", "provider", "is_active"]
    search_fields = ["name", "organisation__name"]


@admin.register(ImportBatch)
class ImportBatchAdmin(admin.ModelAdmin):
    list_display = ["uploaded_at", "account", "source", "filename", "detected_format", "rows_new", "rows_duplicate", "rows_skipped_debits"]
    list_filter = ["source", "detected_format"]
    raw_id_fields = ["account", "uploaded_by"]


class MatchSuggestionInline(admin.TabularInline):
    model = MatchSuggestion
    extra = 0
    raw_id_fields = ["member", "rejected_by"]


class TransactionEventInline(admin.TabularInline):
    model = TransactionEvent
    extra = 0
    raw_id_fields = ["user"]


@admin.register(BankTransaction)
class BankTransactionAdmin(admin.ModelAdmin):
    list_display = ["booking_date", "amount", "narrative", "status", "match_rule", "match_confidence", "account"]
    list_filter = ["status", "match_rule", "account__organisation"]
    search_fields = ["narrative", "counterparty_name", "reference_text"]
    date_hierarchy = "booking_date"
    raw_id_fields = ["account", "batch", "payment", "matched_by"]
    inlines = [MatchSuggestionInline, TransactionEventInline]


@admin.register(PayerAlias)
class PayerAliasAdmin(admin.ModelAdmin):
    list_display = ["pattern", "member", "confirmations", "last_seen", "organisation"]
    search_fields = ["pattern", "member__tenant__first_name", "member__tenant__last_name"]
    raw_id_fields = ["member"]
