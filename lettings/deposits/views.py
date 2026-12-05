"""Placeholder views: replace with the real deposits views."""

from django.views.generic import TemplateView

from core.mixins import LandlordRequiredMixin


class HomePlaceholder(LandlordRequiredMixin, TemplateView):
    template_name = "core/placeholder.html"
    extra_context = {"title": "Deposits", "base_template": "landlord/base.html"}
