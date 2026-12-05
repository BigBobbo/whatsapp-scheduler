from django.urls import path

from . import views

app_name = "tenancies"

urlpatterns = [
    path("", views.ListPlaceholder.as_view(), name="list"),
]
