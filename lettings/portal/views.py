"""Placeholder views: replace with the real tenant portal views."""

from django.views.generic import TemplateView

from core.mixins import TenantRequiredMixin


class HomePlaceholder(TenantRequiredMixin, TemplateView):
    template_name = "core/placeholder.html"
    extra_context = {"title": "Home", "base_template": "portal/base.html"}


class PaymentsPlaceholder(TenantRequiredMixin, TemplateView):
    template_name = "core/placeholder.html"
    extra_context = {"title": "Rent", "base_template": "portal/base.html"}


class BillsPlaceholder(TenantRequiredMixin, TemplateView):
    template_name = "core/placeholder.html"
    extra_context = {"title": "Bills", "base_template": "portal/base.html"}


class DocumentsPlaceholder(TenantRequiredMixin, TemplateView):
    template_name = "core/placeholder.html"
    extra_context = {"title": "Documents", "base_template": "portal/base.html"}


class MaintenancePlaceholder(TenantRequiredMixin, TemplateView):
    template_name = "core/placeholder.html"
    extra_context = {"title": "Help", "base_template": "portal/base.html"}
