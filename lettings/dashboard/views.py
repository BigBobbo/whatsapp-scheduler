"""The landlord's home screen."""

from django.views.generic import TemplateView

from core.mixins import LandlordRequiredMixin, can_edit
from ledger.links import optional_url

from .services import DUE_SOON_DAYS, dashboard_data

ATTENTION_LIMIT = 8


class HomeView(LandlordRequiredMixin, TemplateView):
    template_name = "dashboard/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        data = dashboard_data(self.request.organisation)
        editable = can_edit(self.request)
        actions = quick_actions() if editable else []
        context.update(
            title="Dashboard",
            data=data,
            can_edit=editable,
            due_soon_days=DUE_SOON_DAYS,
            attention=data.attention[:ATTENTION_LIMIT],
            attention_more=max(len(data.attention) - ATTENTION_LIMIT, 0),
            quick_actions=actions,
            secondary_actions=[action for action in actions if not action["primary"]],
        )
        return context


def quick_actions():
    """Shortcuts shown on the dashboard; links to modules that aren't built yet are left out."""
    actions = [
        ("Record a payment", optional_url("ledger:payment_create"), True),
        ("New tenancy", optional_url("tenancies:create"), False),
        ("Send a message", optional_url("messaging:compose"), False),
        ("Import bank statement", optional_url("banking:import"), False),
    ]
    return [{"label": label, "url": url, "primary": primary} for label, url, primary in actions if url]
