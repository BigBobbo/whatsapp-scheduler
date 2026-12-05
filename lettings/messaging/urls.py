from django.urls import path

from . import views

app_name = "messaging"

urlpatterns = [
    path("", views.home, name="home"),
    path("new/", views.compose, name="compose"),
    path("new/preview/", views.compose_preview, name="compose_preview"),
    path("<int:pk>/", views.message_detail, name="message"),
    path("<int:pk>/cancel/", views.message_cancel, name="message_cancel"),
    path("replies/<int:pk>/handled/", views.inbound_handled, name="inbound_handled"),
    path("templates/", views.template_list, name="templates"),
    path("templates/new/", views.template_form, name="template_create"),
    path("templates/<int:pk>/", views.template_form, name="template_edit"),
    path("reminders/", views.rule_list, name="rules"),
    path("reminders/new/", views.rule_form, name="rule_create"),
    path("reminders/<int:pk>/", views.rule_form, name="rule_edit"),
    path("reminders/<int:pk>/toggle/", views.rule_toggle, name="rule_toggle"),
    path("consent/<int:tenant_pk>/", views.consent, name="consent"),
    path("webhooks/whatsapp/", views.whatsapp_webhook, name="whatsapp_webhook"),
]
