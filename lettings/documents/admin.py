from django.contrib import admin

from .models import Document, SignatureParty, SignatureRequest


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ["title", "kind", "organisation", "property", "tenancy", "visible_to_tenants", "created_at"]
    list_filter = ["organisation", "kind", "visible_to_tenants"]
    search_fields = ["title", "original_filename", "sha256"]
    raw_id_fields = ["property", "tenancy", "member", "uploaded_by"]
    readonly_fields = ["sha256", "size", "original_filename", "created_at", "updated_at"]


class SignaturePartyInline(admin.StackedInline):
    model = SignatureParty
    extra = 0
    can_delete = False
    raw_id_fields = ["member", "user"]
    # The evidence is never edited by hand.
    readonly_fields = [
        "token",
        "status",
        "sent_count",
        "last_sent_at",
        "viewed_at",
        "signed_at",
        "signed_name",
        "ip_address",
        "forwarded_for",
        "user_agent",
        "consent_text",
        "document_sha256",
        "declined_at",
        "decline_reason",
    ]


@admin.register(SignatureRequest)
class SignatureRequestAdmin(admin.ModelAdmin):
    list_display = ["document", "tenancy", "status", "sent_at", "completed_at", "organisation"]
    list_filter = ["organisation", "status"]
    search_fields = ["document__title", "tenancy__property__name", "uid"]
    raw_id_fields = ["tenancy", "document", "certificate", "created_by"]
    readonly_fields = ["uid", "document_sha256", "sent_at", "completed_at", "cancelled_at", "created_at"]
    inlines = [SignaturePartyInline]
