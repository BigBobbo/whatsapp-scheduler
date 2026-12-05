"""Landlord rent and payment pages. Views stay thin: the rules live in ledger.services."""

from decimal import Decimal, InvalidOperation
from functools import cached_property

from django.contrib import messages
from django.db.models import Prefetch, Sum
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import FormView, ListView, TemplateView

from core.mixins import LandlordRequiredMixin, can_edit
from core.utils import add_months, format_eur, today
from properties.models import Property
from tenancies.models import Tenancy, TenancyMember

from . import services
from .forms import (
    MAX_INSTALMENTS,
    ChargeForm,
    InstalmentModeForm,
    PaymentFilterForm,
    PaymentForm,
    WaiveForm,
    instalment_formset_class,
    month_value,
    parse_month,
    suggested_instalments,
)
from .links import optional_url
from .models import Allocation, Charge, Payment
from .pdf import (
    PDFRenderError,
    pdf_response,
    receipt_context,
    receipt_filename,
    render_receipt_pdf,
    render_rent_certificate_pdf,
    rent_certificate_context,
    rent_certificate_filename,
)


class LedgerMixin(LandlordRequiredMixin):
    """Landlord-only page in the rent section. Adds ``can_edit`` and the active tab."""

    active_tab = None

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["can_edit"] = can_edit(self.request)
        context["active_tab"] = self.active_tab
        return context


def get_member(request, pk):
    return get_object_or_404(
        TenancyMember.objects.select_related("tenant", "room", "tenancy__property", "tenancy__organisation"),
        pk=pk,
        tenancy__organisation=request.organisation,
    )


def get_payment(request, pk):
    return get_object_or_404(
        Payment.objects.select_related(
            "member__tenant", "member__room", "member__tenancy__property", "tenancy__property", "created_by"
        ),
        pk=pk,
        organisation=request.organisation,
    )


def compose_url(member):
    return optional_url("messaging:compose", member=member.pk)


# --- Overview and arrears ---------------------------------------------------------------------


class OverviewView(LedgerMixin, TemplateView):
    template_name = "ledger/overview.html"
    active_tab = "overview"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        organisation = self.request.organisation
        current = today().replace(day=1)
        month = parse_month(self.request.GET.get("month")) or current
        show = "unpaid" if self.request.GET.get("show") == "unpaid" else "all"
        groups = services.monthly_rent_roll(organisation, month)
        for group in groups:
            group.visible_rows = [r for r in group.rows if show == "all" or r.outstanding > 0]
        context.update(
            title="Rent & payments",
            month=month,
            month_value=month_value(month),
            is_current_month=month == current,
            current_month_value=month_value(current),
            prev_month_value=month_value(add_months(month, -1)),
            next_month_value=month_value(add_months(month, 1)),
            prev_month=add_months(month, -1),
            next_month=add_months(month, 1),
            show=show,
            groups=groups,
            visible_groups=[g for g in groups if g.visible_rows],
            summary=services.collection_summary(organisation, month),
        )
        return context


class ArrearsView(LedgerMixin, TemplateView):
    template_name = "ledger/arrears.html"
    active_tab = "arrears"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        organisation = self.request.organisation
        properties = Property.objects.filter(organisation=organisation).order_by("name")
        selected = None
        property_id = self.request.GET.get("property", "")
        if property_id.isdigit():
            selected = properties.filter(pk=int(property_id)).first()
        balances = services.arrears(organisation, property=selected)
        last_paid = services.last_payment_dates(b.member.pk for b in balances)
        rows = [
            {"balance": b, "last_payment": last_paid.get(b.member.pk), "reminder_url": compose_url(b.member)}
            for b in balances
        ]
        context.update(
            title="Arrears",
            rows=rows,
            properties=properties,
            selected_property=selected,
            total=sum((b.outstanding for b in balances), start=Decimal("0.00")),
            longest=max((b.days_overdue for b in balances), default=0),
        )
        return context


# --- Member statement and charges -------------------------------------------------------------


class MemberStatementView(LedgerMixin, TemplateView):
    template_name = "ledger/member_statement.html"
    active_tab = "arrears"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        member = get_member(self.request, self.kwargs["pk"])
        tenancy = member.tenancy
        charges = (
            services.with_paid(Charge.objects.filter(member=member))
            .select_related("waived_by")
            .order_by("due_date", "id")
        )
        payments = services.with_allocated(Payment.objects.filter(member=member)).prefetch_related(
            Prefetch(
                "allocations",
                queryset=Allocation.objects.select_related("charge__member__tenant").order_by("charge__due_date"),
            )
        )
        years = services.rent_paid_years(member)
        on = today()
        lines = services.statement(member)
        for line in lines:
            line["abs_balance"] = abs(line["balance"])
            line["upcoming"] = line["date"] > on
        context.update(
            title=member.tenant.full_name,
            member=member,
            tenancy=tenancy,
            balance=services.member_balance(member),
            lines=lines,
            charges=charges,
            payments=payments,
            certificate_year=years[0] if years else today().year,
            is_custom=tenancy.rent_frequency == Tenancy.Frequency.CUSTOM,
            message_url=compose_url(member),
            tenancy_url=optional_url("tenancies:detail", tenancy.pk),
        )
        return context


class ChargeCreateView(LedgerMixin, FormView):
    template_name = "ledger/charge_form.html"
    form_class = ChargeForm

    @cached_property
    def member(self):
        return get_member(self.request, self.kwargs["pk"])

    def get_initial(self):
        return {"due_date": today()}

    def form_valid(self, form):
        data = form.cleaned_data
        charge = services.add_charge(
            self.member,
            kind=form.charge_kind(),
            description=data["description"],
            amount=data["amount"],
            due_date=data["due_date"],
        )
        messages.success(
            self.request,
            f"Added “{charge.description}” ({format_eur(charge.amount)}) for {self.member.tenant.full_name}.",
        )
        return redirect("ledger:member_statement", pk=self.member.pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(title="Add a charge", member=self.member)
        return context


class ChargeWaiveView(LedgerMixin, FormView):
    template_name = "ledger/charge_waive.html"
    form_class = WaiveForm

    @cached_property
    def charge(self):
        return get_object_or_404(
            services.with_paid(Charge.objects.all()).select_related("member__tenant", "tenancy__property"),
            pk=self.kwargs["pk"],
            organisation=self.request.organisation,
        )

    def get(self, request, *args, **kwargs):
        if self.charge.is_waived:
            messages.info(request, "That charge has already been waived.")
            return redirect("ledger:member_statement", pk=self.charge.member_id)
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        if self.charge.is_waived:
            messages.info(self.request, "That charge has already been waived.")
        else:
            services.waive_charge(self.charge, reason=form.cleaned_data["reason"], user=self.request.user)
            messages.success(self.request, f"Waived “{self.charge.description}”.")
        return redirect("ledger:member_statement", pk=self.charge.member_id)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(title="Waive a charge", charge=self.charge, member=self.charge.member)
        return context


class ChargeReinstateView(LedgerMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        charge = get_object_or_404(Charge, pk=pk, organisation=request.organisation)
        if charge.is_waived:
            services.reinstate_charge(charge)
            messages.success(request, f"“{charge.description}” is owed again.")
        return redirect("ledger:member_statement", pk=charge.member_id)


# --- Payments ---------------------------------------------------------------------------------


class PaymentListView(LedgerMixin, ListView):
    template_name = "ledger/payments.html"
    active_tab = "payments"
    paginate_by = 50
    context_object_name = "payments"

    def get_queryset(self):
        self.filter_form = PaymentFilterForm(self.request.GET or None, organisation=self.request.organisation)
        queryset = services.with_allocated(Payment.objects.filter(organisation=self.request.organisation))
        queryset = self.filter_form.filter(queryset).select_related(
            "member__tenant", "member__room", "member__tenancy__property", "tenancy__property"
        )
        return queryset.order_by("-received_on", "-id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.copy()
        query.pop("page", None)
        filtered_member = None
        if self.filter_form.is_bound and self.filter_form.is_valid() and self.filter_form.cleaned_data.get("member"):
            filtered_member = TenancyMember.objects.filter(
                pk=self.filter_form.cleaned_data["member"], tenancy__organisation=self.request.organisation
            ).select_related("tenant").first()
        context.update(
            title="Payments",
            filter_form=self.filter_form,
            querystring=query.urlencode(),
            is_filtered=any(v for k, v in self.request.GET.items() if k != "page"),
            total=self.object_list.aggregate(total=Sum("amount"))["total"] or Decimal("0.00"),
            filtered_member=filtered_member,
        )
        return context


class PaymentCreateView(LedgerMixin, FormView):
    template_name = "ledger/payment_form.html"
    form_class = PaymentForm

    def prefill_member_pk(self):
        value = self.request.GET.get("member", "")
        return int(value) if value.isdigit() else None

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["organisation"] = self.request.organisation
        kwargs["include_member"] = self.prefill_member_pk()
        return kwargs

    def get_initial(self):
        initial = {"received_on": today()}
        pk = self.prefill_member_pk()
        if pk:
            initial["member"] = pk
        return initial

    def form_valid(self, form):
        data = form.cleaned_data
        member = data["member"]
        details = {
            "method": data["method"],
            "payer_name": data["payer_name"],
            "reference": data["reference"],
            "notes": data["notes"],
            "created_by": self.request.user,
        }
        try:
            if data.get("whole_house"):
                payment = services.record_house_payment(
                    self.request.organisation,
                    member=member,
                    month=data["house_month"],
                    amount=data["amount"],
                    received_on=data["received_on"],
                    **details,
                )
            else:
                payment = services.record_payment(
                    self.request.organisation,
                    amount=data["amount"],
                    received_on=data["received_on"],
                    member=member,
                    **details,
                )
        except ValueError as exc:
            form.add_error(None, str(exc))
            return self.form_invalid(form)
        messages.success(
            self.request, f"Recorded {format_eur(payment.amount)} from {member.tenant.full_name}."
        )
        return redirect("ledger:payment_detail", pk=payment.pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context["form"]
        member = form.members.get(self.prefill_member_pk() or 0)
        context.update(
            title="Record a payment",
            prefill_member=member,
            prefill_balance=services.member_balance(member) if member else None,
            has_joint=form.has_joint,
        )
        return context


class PaymentDetailView(LedgerMixin, TemplateView):
    template_name = "ledger/payment_detail.html"
    active_tab = "payments"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = get_payment(self.request, self.kwargs["pk"])
        tenancy = services.payment_tenancy(payment)
        allocations = payment.allocations.select_related("charge__member__tenant", "charge__member__room").order_by(
            "charge__due_date", "id"
        )
        unallocated = payment.unallocated_amount
        can_allocate = context["can_edit"] and unallocated > 0
        candidates = services.allocation_candidates(payment) if can_allocate else []
        # The pick-your-charges table stops at the end of next month to stay readable; paying
        # further ahead is what "oldest first" (or new charges using the credit) is for.
        horizon = services.month_bounds(add_months(today(), 1))[1]
        house_months = []
        if can_allocate and tenancy is not None and tenancy.kind == Tenancy.Kind.JOINT:
            months = sorted({c.due_date.replace(day=1) for c in candidates if c.kind == Charge.Kind.RENT})
            house_months = [(month_value(m), f"{m:%B %Y}") for m in months]
        context.update(
            title=f"Payment of {format_eur(payment.amount)}",
            payment=payment,
            tenancy=tenancy,
            allocations=allocations,
            allocated=payment.amount - unallocated,
            unallocated=unallocated,
            can_allocate=can_allocate,
            candidates=[c for c in candidates if c.due_date <= horizon],
            later_candidates=sum(1 for c in candidates if c.due_date > horizon),
            horizon=horizon,
            house_months=house_months,
            links=services.payment_links(payment),
        )
        return context


def parse_amount(raw: str) -> Decimal | None:
    """'€1,200.50' -> Decimal('1200.50'); blank -> None; raises ValueError if not a number."""
    cleaned = (raw or "").replace("€", "").replace(",", "").strip()
    if not cleaned:
        return None
    try:
        value = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError("Amounts must be numbers, like 120.50.") from exc
    if not value.is_finite() or value < 0:
        raise ValueError("Amounts can't be negative.")
    return value


class PaymentAllocateView(LedgerMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        payment = get_payment(request, pk)
        action = request.POST.get("action")
        try:
            if action == "oldest":
                if not payment.member_id:
                    raise ValueError("This payment isn't linked to a tenant.")
                allocations = services.allocate_payment(payment)
                if not allocations:
                    raise ValueError("There are no unpaid charges to put this payment towards. It stays as credit.")
            elif action == "house":
                month = parse_month(request.POST.get("month"))
                if month is None:
                    raise ValueError("Choose the month the rent is for.")
                services.allocate_to_house(payment, month)
            elif action == "manual":
                amounts = {}
                for key, raw in request.POST.items():
                    if key.startswith("amount_") and key[7:].isdigit():
                        value = parse_amount(raw)
                        if value:
                            amounts[int(key[7:])] = value
                services.allocate_manually(payment, amounts)
            else:
                raise ValueError("Choose how to allocate this payment.")
        except ValueError as exc:
            messages.error(request, str(exc))
        else:
            remaining = payment.unallocated_amount
            if remaining > 0:
                messages.success(request, f"Payment allocated. {format_eur(remaining)} is still unallocated.")
            else:
                messages.success(request, "Payment allocated.")
        return redirect("ledger:payment_detail", pk=payment.pk)


class PaymentUnallocateView(LedgerMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        payment = get_payment(request, pk)
        if payment.allocations.exists():
            services.unallocate_payment(payment)
            messages.success(
                request,
                f"Unallocated {format_eur(payment.amount)}. Choose below what it should pay for.",
            )
        else:
            messages.info(request, "This payment wasn't allocated to anything.")
        return redirect("ledger:payment_detail", pk=payment.pk)


class PaymentDeleteView(LedgerMixin, TemplateView):
    template_name = "ledger/payment_confirm_delete.html"
    active_tab = "payments"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = get_payment(self.request, self.kwargs["pk"])
        context.update(
            title="Delete payment",
            payment=payment,
            allocations=payment.allocations.select_related("charge__member__tenant"),
            links=services.payment_links(payment),
        )
        return context

    def post(self, request, pk):
        payment = get_payment(request, pk)
        member_id = payment.member_id
        try:
            services.delete_payment(payment)
        except ValueError as exc:
            messages.error(request, str(exc))
            return redirect("ledger:payment_detail", pk=pk)
        messages.success(request, "Payment deleted.")
        if member_id:
            return redirect("ledger:member_statement", pk=member_id)
        return redirect("ledger:payments")


# --- Receipts and rent statements -------------------------------------------------------------


class ReceiptView(LedgerMixin, TemplateView):
    template_name = "ledger/receipt.html"
    active_tab = "payments"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = get_payment(self.request, self.kwargs["pk"])
        context.update(receipt_context(payment))
        context["title"] = f"Receipt {payment.receipt_number}"
        return context


class ReceiptPdfView(LandlordRequiredMixin, View):
    def get(self, request, pk):
        payment = get_payment(request, pk)
        try:
            content = render_receipt_pdf(payment)
        except PDFRenderError:
            messages.error(request, "Sorry, the PDF couldn't be created. Use Print instead.")
            return redirect("ledger:receipt", pk=pk)
        return pdf_response(content, receipt_filename(payment))


def requested_year(request) -> int:
    value = request.GET.get("year", "")
    current = today().year
    if value.isdigit() and 2000 <= int(value) <= current + 1:
        return int(value)
    return current


class RentCertificateView(LedgerMixin, TemplateView):
    template_name = "ledger/rent_certificate.html"
    active_tab = "arrears"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        member = get_member(self.request, self.kwargs["pk"])
        year = requested_year(self.request)
        context.update(rent_certificate_context(member, year))
        years = set(services.rent_paid_years(member)) | {year}
        context.update(
            title=f"Rent paid in {year}",
            years=sorted(years, reverse=True),
            missing_address=not member.tenancy.organisation.address.strip(),
            missing_rtb=not member.tenancy.rtb_registration_number.strip(),
            tenancy_url=optional_url("tenancies:detail", member.tenancy_id),
        )
        return context


class RentCertificatePdfView(LandlordRequiredMixin, View):
    def get(self, request, pk):
        member = get_member(request, pk)
        year = requested_year(request)
        try:
            content = render_rent_certificate_pdf(member, year)
        except PDFRenderError:
            messages.error(request, "Sorry, the PDF couldn't be created. Use Print instead.")
            return HttpResponseRedirect(f"{reverse('ledger:rent_certificate', args=[pk])}?year={year}")
        return pdf_response(content, rent_certificate_filename(member, year))


# --- Custom instalment plans ------------------------------------------------------------------


class InstalmentsView(LedgerMixin, TemplateView):
    template_name = "ledger/instalments.html"
    active_tab = "overview"

    @cached_property
    def tenancy(self):
        return get_object_or_404(
            Tenancy.objects.select_related("property"), pk=self.kwargs["pk"], organisation=self.request.organisation
        )

    def row_count(self, has_existing):
        value = self.request.GET.get("rows", "")
        if value.isdigit() and 1 <= int(value) <= MAX_INSTALMENTS:
            return int(value)
        return 1 if has_existing else 2

    def can_plan(self):
        return self.tenancy.rent_frequency == Tenancy.Frequency.CUSTOM and self.tenancy.status not in (
            Tenancy.Status.ENDED,
            Tenancy.Status.CANCELLED,
        )

    def existing_instalments(self):
        charges = (
            services.with_paid(Charge.objects.filter(tenancy=self.tenancy, kind=Charge.Kind.RENT))
            .select_related("member__tenant")
            .order_by("due_date", "member__room__sort_order", "id")
        )
        return list(charges)

    def get(self, request, *args, **kwargs):
        existing = self.existing_instalments()
        has_existing = any(not c.is_waived for c in existing)
        count = self.row_count(has_existing)
        mode = services.INSTALMENT_AMOUNT if has_existing else services.INSTALMENT_PERCENT
        formset = instalment_formset_class(extra=count)(prefix="rows")
        if not has_existing:
            # Suggestions are shown as the rows' starting values; every row stays optional.
            for form, values in zip(formset.forms, suggested_instalments(self.tenancy, count), strict=True):
                form.initial = values
        mode_form = InstalmentModeForm(initial={"mode": mode})
        return self.render_to_response(
            self.get_context_data(formset=formset, mode_form=mode_form, existing=existing, row_count=count)
        )

    def post(self, request, *args, **kwargs):
        existing = self.existing_instalments()
        formset = instalment_formset_class(extra=0)(request.POST, prefix="rows")
        mode_form = InstalmentModeForm(request.POST)
        preview = None
        plan_error = None
        if formset.is_valid() and mode_form.is_valid():
            rows = [
                (form.cleaned_data["due_date"], form.cleaned_data["value"])
                for form in formset
                if form.cleaned_data.get("due_date") and form.cleaned_data.get("value")
            ]
            mode = mode_form.cleaned_data["mode"]
            try:
                if "preview" in request.POST:
                    preview = services.plan_instalments(self.tenancy, rows, mode=mode)
                else:
                    charges = services.create_instalments(self.tenancy, rows, mode=mode)
                    messages.success(
                        request,
                        f"Added {len(rows)} instalment{'s' if len(rows) != 1 else ''} "
                        f"({len(charges)} rent charge{'s' if len(charges) != 1 else ''}).",
                    )
                    return redirect("ledger:instalments", pk=self.tenancy.pk)
            except ValueError as exc:
                plan_error = str(exc)
        return self.render_to_response(
            self.get_context_data(
                formset=formset,
                mode_form=mode_form,
                existing=existing,
                preview=preview,
                plan_error=plan_error,
                row_count=formset.total_form_count(),
            )
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tenancy = self.tenancy
        scheduled = services.scheduled_rent(tenancy)
        context.update(
            title="Rent instalments",
            tenancy=tenancy,
            members=tenancy.members.select_related("tenant", "room"),
            can_plan=self.can_plan(),
            scheduled=scheduled,
            unscheduled=tenancy.rent_amount - scheduled,
            max_rows=MAX_INSTALMENTS,
            tenancy_url=optional_url("tenancies:detail", tenancy.pk),
        )
        return context
