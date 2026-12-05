"""Placeholder views: replace with the real tenancies views."""

from django.views.generic import TemplateView

from core.mixins import LandlordRequiredMixin


class ListPlaceholder(LandlordRequiredMixin, TemplateView):
    template_name = "core/placeholder.html"
    extra_context = {"title": "Tenancies", "base_template": "landlord/base.html"}
