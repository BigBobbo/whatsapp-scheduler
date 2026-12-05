from django.contrib import admin

from .models import Property, Room


class RoomInline(admin.TabularInline):
    model = Room
    extra = 0


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ["name", "town", "eircode", "organisation", "is_active"]
    list_filter = ["organisation", "is_active", "town"]
    search_fields = ["name", "address_line1", "eircode"]
    inlines = [RoomInline]
