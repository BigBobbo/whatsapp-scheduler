from django.contrib import admin

from .models import Guarantor, Tenancy, TenancyMember, Tenant, TenantInvitation


class GuarantorInline(admin.TabularInline):
    model = Guarantor
    extra = 0


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ["full_name", "email", "phone", "college", "organisation", "whatsapp_opt_in"]
    list_filter = ["organisation", "preferred_channel", "whatsapp_opt_in"]
    search_fields = ["first_name", "last_name", "email", "phone"]
    inlines = [GuarantorInline]


class TenancyMemberInline(admin.TabularInline):
    model = TenancyMember
    extra = 0
    readonly_fields = ["payment_reference"]


@admin.register(Tenancy)
class TenancyAdmin(admin.ModelAdmin):
    list_display = ["__str__", "kind", "status", "start_date", "end_date", "rent_amount", "organisation"]
    list_filter = ["organisation", "status", "kind", "academic_year"]
    search_fields = ["property__name", "rtb_registration_number"]
    inlines = [TenancyMemberInline]


@admin.register(TenantInvitation)
class TenantInvitationAdmin(admin.ModelAdmin):
    list_display = ["tenant", "email", "created_at", "expires_at", "accepted_at"]
