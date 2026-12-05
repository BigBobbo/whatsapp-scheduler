from django.contrib import admin

from .models import MeterReading, UtilityBill, UtilityShare


class UtilityShareInline(admin.TabularInline):
    model = UtilityShare
    extra = 0
    raw_id_fields = ["member", "charge"]


@admin.register(UtilityBill)
class UtilityBillAdmin(admin.ModelAdmin):
    list_display = ["__str__", "kind", "supplier", "amount", "split_method", "status", "organisation"]
    list_filter = ["organisation", "kind", "status", "split_method"]
    search_fields = ["property__name", "supplier", "account_number"]
    date_hierarchy = "period_end"
    raw_id_fields = ["property", "created_by"]
    inlines = [UtilityShareInline]


@admin.register(MeterReading)
class MeterReadingAdmin(admin.ModelAdmin):
    list_display = ["property", "kind", "reading", "read_on", "taken_by"]
    list_filter = ["kind", "property__organisation"]
    search_fields = ["property__name"]
    date_hierarchy = "read_on"
    raw_id_fields = ["property", "taken_by"]
