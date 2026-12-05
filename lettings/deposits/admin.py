from django.contrib import admin

from .models import DepositDeduction, DepositRecord


class DepositDeductionInline(admin.TabularInline):
    model = DepositDeduction
    extra = 0
    raw_id_fields = ["charge", "payment", "created_by"]


@admin.register(DepositRecord)
class DepositRecordAdmin(admin.ModelAdmin):
    list_display = ["member", "status", "returned_on", "returned_amount", "return_method", "updated_at"]
    list_filter = ["status", "return_method", "member__tenancy__organisation"]
    search_fields = ["member__tenant__first_name", "member__tenant__last_name", "member__tenancy__property__name"]
    raw_id_fields = ["member"]
    inlines = [DepositDeductionInline]
