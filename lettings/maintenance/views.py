"""Placeholder views: replace with the real maintenance views."""

from django.views.generic import TemplateView

from core.mixins import LandlordRequiredMixin


class HomePlaceholder(LandlordRequiredMixin, TemplateView):
    template_name = "core/placeholder.html"
    extra_context = {"title": "Maintenance", "base_template": "landlord/base.html"}
