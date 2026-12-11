from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from accounts import views as account_views
from core import views as core_views

urlpatterns = [
    path("", core_views.home, name="home"),
    path("healthz/", core_views.healthz, name="healthz"),
    path("admin/", admin.site.urls),
    path("accounts/login/", account_views.LoginView.as_view(), name="login"),
    path("accounts/", include("accounts.urls")),
    path("accounts/", include("django.contrib.auth.urls")),
    # Landlord area
    path("dashboard/", include("dashboard.urls")),
    path("properties/", include("properties.urls")),
    path("tenancies/", include("tenancies.urls")),
    path("rent/", include("ledger.urls")),
    path("bank/", include("banking.urls")),
    path("messages/", include("messaging.urls")),
    path("utilities/", include("utilities.urls")),
    path("deposits/", include("deposits.urls")),
    path("maintenance/", include("maintenance.urls")),
    path("documents/", include("documents.urls")),
    # Tenant area
    path("my/", include("portal.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
