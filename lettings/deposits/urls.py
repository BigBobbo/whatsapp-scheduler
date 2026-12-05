from django.urls import path

from . import views

app_name = "deposits"

urlpatterns = [
    path("", views.home, name="home"),
    path("<int:pk>/", views.detail, name="detail"),  # pk: tenancies.TenancyMember
    path("<int:pk>/statement/", views.statement, name="statement"),
    path("<int:pk>/deductions/", views.deduction_add, name="deduction_add"),
    path("<int:pk>/propose/", views.propose, name="propose"),
    path("<int:pk>/return/", views.record_return, name="record_return"),
    path("<int:pk>/dispute/", views.dispute, name="dispute"),
    path("<int:pk>/reopen/", views.reopen, name="reopen"),
    path("<int:pk>/notes/", views.save_notes, name="notes"),
    path("deductions/<int:pk>/delete/", views.deduction_delete, name="deduction_delete"),
    path("deductions/<int:pk>/evidence/", views.deduction_evidence, name="deduction_evidence"),
    # Tenant portal: the signed-in tenant's own deposit statement and deduction evidence.
    path("my/<int:pk>/statement/", views.tenant_statement, name="tenant_statement"),
    path("my/deductions/<int:pk>/evidence/", views.tenant_evidence, name="tenant_evidence"),
]
