from django.urls import path

from . import views

app_name = "portal"

# Section prefixes (/my/rent/, /my/bills/, /my/documents/, /my/maintenance/) match the portal tabs in
# core.context_processors.PORTAL_NAV, which highlights the active tab by URL prefix.
urlpatterns = [
    path("", views.home, name="home"),
    path("switch/", views.switch, name="switch"),
    # Rent
    path("rent/", views.payments, name="payments"),
    path("rent/receipts/<int:pk>/", views.receipt, name="receipt"),
    path("rent/receipts/<int:pk>.pdf", views.receipt_pdf, name="receipt_pdf"),
    path("rent/tax-credit/<int:member_pk>/<int:year>/", views.rent_certificate, name="rent_certificate"),
    path("rent/tax-credit/<int:member_pk>/<int:year>.pdf", views.rent_certificate_pdf, name="rent_certificate_pdf"),
    # Bills and deposit
    path("bills/", views.bills, name="bills"),
    # Documents
    path("documents/", views.documents, name="documents"),
    path("documents/<int:pk>/download/", views.document_download, name="document_download"),
    # Help (maintenance)
    path("maintenance/", views.maintenance, name="maintenance"),
    path("maintenance/new/", views.maintenance_new, name="maintenance_new"),
    path("maintenance/<int:pk>/", views.maintenance_detail, name="maintenance_detail"),
    # Messages and settings
    path("messages/", views.message_history, name="messages"),
    path("settings/", views.settings_page, name="settings"),
    path("settings/password/", views.password_change, name="password"),
]
