from django.contrib import admin

from .models import Campaign, ConsentEvent, InboundMessage, Message, MessageTemplate, ReminderRule


@admin.register(MessageTemplate)
class MessageTemplateAdmin(admin.ModelAdmin):
    list_display = ["name", "organisation", "key", "category", "whatsapp_template_name", "is_active"]
    list_filter = ["category", "is_active", "organisation"]
    search_fields = ["name", "key", "body", "whatsapp_template_name"]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ["created_at", "tenant", "channel", "status", "scheduled_for", "sent_at", "organisation"]
    list_filter = ["status", "channel", "organisation"]
    search_fields = ["tenant__first_name", "tenant__last_name", "recipient", "provider_message_id", "body"]
    date_hierarchy = "created_at"
    raw_id_fields = ["tenant", "member", "template", "campaign", "rule", "charge", "in_reply_to", "fallback_for"]
    readonly_fields = ["provider_message_id", "dedupe_key", "attempts", "locked_until", "created_at", "updated_at"]


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ["name", "audience", "organisation", "created_at"]
    list_filter = ["organisation"]


@admin.register(ReminderRule)
class ReminderRuleAdmin(admin.ModelAdmin):
    list_display = ["__str__", "organisation", "kind", "is_active", "last_run_at"]
    list_filter = ["kind", "is_active", "organisation"]
    raw_id_fields = ["template", "property"]


@admin.register(InboundMessage)
class InboundMessageAdmin(admin.ModelAdmin):
    list_display = ["received_at", "tenant", "from_phone", "intent", "handled", "organisation"]
    list_filter = ["intent", "handled", "organisation"]
    search_fields = ["from_phone", "bsuid", "body", "wa_message_id", "profile_name"]
    raw_id_fields = ["tenant", "context_message"]


@admin.register(ConsentEvent)
class ConsentEventAdmin(admin.ModelAdmin):
    list_display = ["created_at", "tenant", "channel", "opted_in", "source", "organisation"]
    list_filter = ["opted_in", "channel", "organisation"]
    raw_id_fields = ["tenant"]
