"""Placeholder views: replace with the real rent ledger views."""

from django.views.generic import TemplateView

from core.mixins import LandlordRequiredMixin


class OverviewPlaceholder(LandlordRequiredMixin, TemplateView):
    template_name = "core/placeholder.html"
    extra_context = {"title": "Rent & payments", "base_template": "landlord/base.html"}
