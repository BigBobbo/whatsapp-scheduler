from django.contrib import admin

from .models import Allocation, Charge, Payment


class AllocationInline(admin.TabularInline):
    model = Allocation
    extra = 0
    raw_id_fields = ["charge", "payment"]


@admin.register(Charge)
class ChargeAdmin(admin.ModelAdmin):
    list_display = ["description", "member", "kind", "due_date", "amount", "is_waived"]
    list_filter = ["organisation", "kind", "is_waived"]
    search_fields = ["description", "member__tenant__first_name", "member__tenant__last_name"]
    date_hierarchy = "due_date"
    raw_id_fields = ["member", "tenancy", "waived_by"]
    readonly_fields = ["waived_at"]
    inlines = [AllocationInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ["received_on", "amount", "member", "payer_name", "reference", "method"]
    list_filter = ["organisation", "method"]
    search_fields = ["payer_name", "reference"]
    date_hierarchy = "received_on"
    raw_id_fields = ["member", "tenancy"]
    inlines = [AllocationInline]
