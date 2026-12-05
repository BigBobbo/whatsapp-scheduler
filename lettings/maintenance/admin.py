from django.contrib import admin

from .models import MaintenancePhoto, MaintenanceRequest, MaintenanceUpdate


class MaintenancePhotoInline(admin.TabularInline):
    model = MaintenancePhoto
    extra = 0
    readonly_fields = ["image", "width", "height", "uploaded_by", "created_at"]


class MaintenanceUpdateInline(admin.StackedInline):
    model = MaintenanceUpdate
    extra = 0
    readonly_fields = ["author", "author_name", "is_from_tenant", "previous_status", "status_change", "created_at"]


@admin.register(MaintenanceRequest)
class MaintenanceRequestAdmin(admin.ModelAdmin):
    list_display = ["title", "property", "category", "priority", "status", "urgent_issue", "created_at", "organisation"]
    list_filter = ["organisation", "status", "priority", "category"]
    search_fields = ["title", "description", "property__name", "assigned_to"]
    raw_id_fields = ["property", "room", "reported_by_tenant", "reported_by_user"]
    inlines = [MaintenancePhotoInline, MaintenanceUpdateInline]
