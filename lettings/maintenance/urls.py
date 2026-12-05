from django.urls import path

from . import views

app_name = "maintenance"

urlpatterns = [
    path("", views.home, name="home"),
    path("new/", views.create, name="create"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/update/", views.add_update, name="add_update"),
    path("<int:pk>/details/", views.change_details, name="change_details"),
    path("<int:pk>/photos/", views.add_photos, name="add_photos"),
    # Landlords and tenants: access is checked in the view.
    path("photos/<int:pk>/", views.photo, name="photo"),
]
