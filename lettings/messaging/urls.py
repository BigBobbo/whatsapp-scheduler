from django.urls import path

from . import views

app_name = "messaging"

urlpatterns = [
    path("", views.HomePlaceholder.as_view(), name="home"),
]
