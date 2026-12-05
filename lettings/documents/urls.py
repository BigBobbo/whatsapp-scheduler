from django.urls import path

from . import views

app_name = "documents"

urlpatterns = [
    # Landlord library
    path("", views.home, name="home"),
    path("upload/", views.upload, name="upload"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/delete/", views.delete, name="delete"),
    # Landlords and tenants: access is checked in the view.
    path("<int:pk>/download/", views.download, name="download"),
    # Electronic signing (landlord)
    path("signatures/start/", views.signature_start, name="signature_start"),
    path("signatures/new/<int:tenancy_pk>/", views.signature_create, name="signature_create"),
    path("signatures/<int:pk>/", views.signature_detail, name="signature_detail"),
    path("signatures/<int:pk>/send/", views.signature_send, name="signature_send"),
    path("signatures/<int:pk>/resend/<int:party_pk>/", views.signature_resend, name="signature_resend"),
    path("signatures/<int:pk>/cancel/", views.signature_cancel, name="signature_cancel"),
    path("signatures/<int:pk>/certificate/", views.certificate, name="certificate"),
    path("signatures/<int:pk>/certificate.pdf", views.certificate_pdf, name="certificate_pdf"),
    # Public signing pages: the secret token is the key.
    path("sign/<slug:token>/", views.sign, name="sign"),
    path("sign/<slug:token>/document/", views.sign_document, name="sign_document"),
    path("sign/<slug:token>/certificate.pdf", views.sign_certificate, name="sign_certificate"),
]
