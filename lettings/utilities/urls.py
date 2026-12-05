from django.urls import path

from . import views

app_name = "utilities"

urlpatterns = [
    path("", views.home, name="home"),
    path("bills/new/", views.bill_create, name="bill_create"),
    path("bills/<int:pk>/", views.bill_detail, name="bill_detail"),
    path("bills/<int:pk>/edit/", views.bill_edit, name="bill_edit"),
    path("bills/<int:pk>/split/", views.bill_save_split, name="bill_save_split"),
    path("bills/<int:pk>/recharge/", views.bill_recharge, name="bill_recharge"),
    path("bills/<int:pk>/undo/", views.bill_undo, name="bill_undo"),
    path("bills/<int:pk>/cancel/", views.bill_cancel, name="bill_cancel"),
    path("bills/<int:pk>/restore/", views.bill_restore, name="bill_restore"),
    path("bills/<int:pk>/document/", views.bill_document, name="bill_document"),
    path("readings/new/", views.reading_create, name="reading_create"),
    path("readings/<int:pk>/photo/", views.reading_photo, name="reading_photo"),
    path("readings/<int:pk>/delete/", views.reading_delete, name="reading_delete"),
    path("houses/<int:property_pk>/readings/", views.readings, name="readings"),
    # Tenant portal: a copy of a bill the signed-in tenant was recharged for.
    path("my/bills/<int:pk>/document/", views.tenant_bill_document, name="tenant_bill_document"),
]
