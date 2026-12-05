from django.urls import path

from . import views

app_name = "properties"

urlpatterns = [
    path("", views.property_list, name="list"),
    path("new/", views.property_create, name="create"),
    path("<int:pk>/", views.property_detail, name="detail"),
    path("<int:pk>/edit/", views.property_edit, name="edit"),
    path("<int:pk>/archive/", views.property_archive, name="archive"),
    path("<int:pk>/restore/", views.property_restore, name="restore"),
    path("<int:pk>/delete/", views.property_delete, name="delete"),
    path("<int:pk>/rooms/<int:room_pk>/restore/", views.room_restore, name="room_restore"),
]
