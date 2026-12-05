from django.urls import path

from . import views

app_name = "banking"

urlpatterns = [
    path("", views.home, name="home"),
    path("import/", views.import_statement, name="import"),
    path("import/<int:pk>/", views.batch_detail, name="batch"),
    path("review/", views.review, name="review"),
    path("rematch/", views.rematch, name="rematch"),
    path("transactions/", views.transactions, name="transactions"),
    path("transactions/<int:pk>/", views.transaction_detail, name="transaction"),
    path("transactions/<int:pk>/accept/", views.accept, name="accept"),
    path("transactions/<int:pk>/reject/", views.reject, name="reject"),
    path("transactions/<int:pk>/assign/", views.assign, name="assign"),
    path("transactions/<int:pk>/ignore/", views.ignore, name="ignore"),
    path("transactions/<int:pk>/restore/", views.restore, name="restore"),
    path("transactions/<int:pk>/unmatch/", views.unmatch, name="unmatch"),
    path("accounts/", views.accounts, name="accounts"),
    path("accounts/<int:pk>/edit/", views.account_edit, name="account_edit"),
    path("accounts/<int:pk>/connect/", views.connect, name="connect"),
    path("accounts/<int:pk>/connected/", views.consent_return, name="consent_return"),
    path("accounts/<int:pk>/disconnect/", views.disconnect, name="disconnect"),
]
