from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("signup/", views.signup, name="signup"),
    path("welcome/", views.onboarding, name="onboarding"),
    path("business/", views.organisation_settings, name="organisation"),
    path("security/", views.twofactor_setup, name="2fa_setup"),
    path("login/code/", views.twofactor_verify, name="2fa_verify"),
    path("backups/", views.backups, name="backups"),
    path("backups/<str:name>", views.backup_download, name="backup_download"),
]
