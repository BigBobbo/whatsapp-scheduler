"""Placeholder views: replace with the real utilities views."""

from django.views.generic import TemplateView

from core.mixins import LandlordRequiredMixin


class HomePlaceholder(LandlordRequiredMixin, TemplateView):
    template_name = "core/placeholder.html"
    extra_context = {"title": "Utilities", "base_template": "landlord/base.html"}
