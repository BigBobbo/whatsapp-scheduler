"""Placeholder views: replace with the real properties views."""

from django.views.generic import TemplateView

from core.mixins import LandlordRequiredMixin


class ListPlaceholder(LandlordRequiredMixin, TemplateView):
    template_name = "core/placeholder.html"
    extra_context = {"title": "Properties", "base_template": "landlord/base.html"}
