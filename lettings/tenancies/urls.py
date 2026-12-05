from django.urls import path

from . import tenant_views, views

app_name = "tenancies"

urlpatterns = [
    # Tenancies
    path("", views.tenancy_list, name="list"),
    path("new/", views.tenancy_create, name="create"),
    path("<int:pk>/", views.tenancy_detail, name="detail"),
    path("<int:pk>/edit/", views.tenancy_edit, name="edit"),
    path("<int:pk>/rtb/", views.tenancy_rtb, name="rtb"),
    path("<int:pk>/activate/", views.tenancy_activate, name="activate"),
    path("<int:pk>/awaiting-signature/", views.tenancy_mark_awaiting, name="mark_awaiting"),
    path("<int:pk>/cancel/", views.tenancy_cancel, name="cancel"),
    path("<int:pk>/end/", views.tenancy_end, name="end"),
    path("<int:pk>/tenants/add/", views.member_add, name="member_add"),
    path("<int:pk>/members/<int:member_pk>/remove/", views.member_remove, name="member_remove"),
    path("<int:pk>/members/<int:member_pk>/leaving/", views.member_replace, name="member_replace"),
    # Tenants (people)
    path("tenants/", tenant_views.tenant_list, name="tenant_list"),
    path("tenants/new/", tenant_views.tenant_create, name="tenant_create"),
    path("tenants/<int:pk>/", tenant_views.tenant_detail, name="tenant_detail"),
    path("tenants/<int:pk>/edit/", tenant_views.tenant_edit, name="tenant_edit"),
    path("tenants/<int:pk>/invite/", tenant_views.tenant_invite, name="tenant_invite"),
    # Public: a tenant accepting their portal invitation
    path("invite/<slug:token>/", tenant_views.invite_accept, name="invite_accept"),
]
