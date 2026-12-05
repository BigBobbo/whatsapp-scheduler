from django.urls import path

from . import views

app_name = "properties"

urlpatterns = [
    path("", views.ListPlaceholder.as_view(), name="list"),
]
