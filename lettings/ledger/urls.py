from django.urls import path

from . import views

app_name = "ledger"

urlpatterns = [
    path("", views.OverviewView.as_view(), name="overview"),
    path("arrears/", views.ArrearsView.as_view(), name="arrears"),
    # Payments
    path("payments/", views.PaymentListView.as_view(), name="payments"),
    path("payments/new/", views.PaymentCreateView.as_view(), name="payment_create"),
    path("payments/<int:pk>/", views.PaymentDetailView.as_view(), name="payment_detail"),
    path("payments/<int:pk>/allocate/", views.PaymentAllocateView.as_view(), name="payment_allocate"),
    path("payments/<int:pk>/unallocate/", views.PaymentUnallocateView.as_view(), name="payment_unallocate"),
    path("payments/<int:pk>/delete/", views.PaymentDeleteView.as_view(), name="payment_delete"),
    path("payments/<int:pk>/receipt/", views.ReceiptView.as_view(), name="receipt"),
    path("payments/<int:pk>/receipt.pdf", views.ReceiptPdfView.as_view(), name="receipt_pdf"),
    # A tenant's account (pk is the TenancyMember)
    path("statements/<int:pk>/", views.MemberStatementView.as_view(), name="member_statement"),
    path("statements/<int:pk>/charges/new/", views.ChargeCreateView.as_view(), name="charge_create"),
    path("statements/<int:pk>/rent-paid/", views.RentCertificateView.as_view(), name="rent_certificate"),
    path("statements/<int:pk>/rent-paid.pdf", views.RentCertificatePdfView.as_view(), name="rent_certificate_pdf"),
    path("charges/<int:pk>/waive/", views.ChargeWaiveView.as_view(), name="charge_waive"),
    path("charges/<int:pk>/reinstate/", views.ChargeReinstateView.as_view(), name="charge_reinstate"),
    # Custom instalment plans (pk is the Tenancy)
    path("tenancies/<int:pk>/instalments/", views.InstalmentsView.as_view(), name="instalments"),
]
