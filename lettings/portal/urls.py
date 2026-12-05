from django.urls import path

from . import views

app_name = "portal"

urlpatterns = [
    path("", views.HomePlaceholder.as_view(), name="home"),
    path("rent/", views.PaymentsPlaceholder.as_view(), name="payments"),
    path("bills/", views.BillsPlaceholder.as_view(), name="bills"),
    path("documents/", views.DocumentsPlaceholder.as_view(), name="documents"),
    path("maintenance/", views.MaintenancePlaceholder.as_view(), name="maintenance"),
]
