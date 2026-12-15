"""Complaint views for citizens and administrators."""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from accounts.models import Citizen
from core.exceptions import ServiceError, UnauthorizedComplaintAccess
from core.permissions import AdministratorRequiredMixin, CitizenRequiredMixin
from departments.models import Department

from .forms import CategoryForm, ComplaintFilterForm, ComplaintForm, ComplaintManageForm
from .models import Category, Complaint, Status
from .reference import ReferenceGenerator
from .services import ComplaintSubmissionService, ComplaintWorkflowService
from .states import ComplaintState
from .statistics import ComplaintStatistics


# --------------------------------------------------------------------------
# Shared base classes
# --------------------------------------------------------------------------
class ComplaintListBase(ListView):
    """
    Parent for every complaint list. Subclasses override ``base_queryset`` and
    a couple of attributes; filtering, pagination and context are shared.
    """

    context_object_name = "complaints"
    paginate_by = settings.PSR_PAGE_SIZE
    include_department_filter = True
    active_tab = ""

    def base_queryset(self):  # pragma: no cover - overridden
        raise NotImplementedError

    def get_filter_form(self):
        if not hasattr(self, "_filter_form"):
            self._filter_form = ComplaintFilterForm(
                self.request.GET or None, include_department=self.include_department_filter
            )
        return self._filter_form

    def get_queryset(self):
        qs = self.base_queryset().with_related()
        form = self.get_filter_form()
        if form.is_bound:
            qs = form.apply(qs)
        return qs.order_by("-created_at")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["filter_form"] = self.get_filter_form()
        ctx["active_tab"] = self.active_tab
        ctx["result_count"] = self.object_list.count()
        return ctx


# --------------------------------------------------------------------------
# Citizen views
# --------------------------------------------------------------------------
class CitizenDashboardView(CitizenRequiredMixin, TemplateView):
    template_name = "complaints/citizen_dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        mine = Complaint.objects.for_citizen(self.request.user)
        stats = ComplaintStatistics(mine)
        ctx.update(
            stats=stats.status_counts(),
            resolution_rate=stats.resolution_rate(),
            recent=mine.with_related().order_by("-created_at")[:5],
            notifications=self.request.user.notifications.all()[:6],
            categories=Category.objects.active(),
            active_tab="dashboard",
        )
        return ctx


class ComplaintCreateView(CitizenRequiredMixin, CreateView):
    form_class = ComplaintForm
    template_name = "complaints/complaint_form.html"

    def get_initial(self):
        initial = super().get_initial()
        code = self.request.GET.get("category")
        if code:
            category = Category.objects.active().filter(code=code).first()
            if category:
                initial["category"] = category
        return initial

    def form_valid(self, form):
        try:
            complaint = ComplaintSubmissionService().submit(self.request.user, form.cleaned_data)
        except ServiceError as error:
            form.add_error(None, str(error))
            return self.form_invalid(form)
        messages.success(
            self.request,
            f"Your complaint has been submitted. Your reference number is {complaint.reference}.",
        )
        return redirect(reverse("complaints:submitted", args=[complaint.reference]))

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["active_tab"] = "create"
        ctx["categories"] = Category.objects.active()
        return ctx


class ComplaintSubmittedView(CitizenRequiredMixin, DetailView):
    template_name = "complaints/complaint_submitted.html"
    context_object_name = "complaint"
    slug_field = "reference"
    slug_url_kwarg = "reference"

    def get_queryset(self):
        return Complaint.objects.for_citizen(self.request.user).with_related()


class MyComplaintListView(CitizenRequiredMixin, ComplaintListBase):
    template_name = "complaints/my_complaints.html"
    include_department_filter = False
    active_tab = "my_list"

    def base_queryset(self):
        return Complaint.objects.for_citizen(self.request.user)


class TrackComplaintView(LoginRequiredMixin, TemplateView):
    """
    Look up a complaint by reference. Only complaints the user is allowed to see
    are searched, so guessing another citizen's reference reveals nothing.
    """

    template_name = "complaints/track.html"

    def get(self, request, *args, **kwargs):
        ref = request.GET.get("ref", "").strip().upper()
        if ref:
            complaint = request.user.visible_complaints().filter(reference__iexact=ref).first()
            if complaint:
                return redirect(complaint.get_absolute_url())
            if not ReferenceGenerator.looks_like_reference(ref):
                messages.warning(request, "That does not look like a valid reference. Use the format PSR-2026-00001.")
            else:
                messages.error(request, f"No complaint with reference {ref} was found in your records.")
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["ref"] = self.request.GET.get("ref", "")
        ctx["active_tab"] = "track"
        ctx["recent"] = self.request.user.visible_complaints().with_related().order_by("-updated_at")[:5]
        return ctx


class ComplaintDetailView(LoginRequiredMixin, DetailView):
    """Shared complaint detail page; administrators also get the management panel."""

    template_name = "complaints/complaint_detail.html"
    context_object_name = "complaint"
    slug_field = "reference"
    slug_url_kwarg = "reference"

    def get_queryset(self):
        return Complaint.objects.with_related()

    def get_object(self, queryset=None):
        complaint = super().get_object(queryset)
        if not self.request.user.can_view_complaint(complaint):
            raise UnauthorizedComplaintAccess()
        return complaint

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        complaint = self.object
        ctx["history"] = complaint.history.select_related("updated_by")
        ctx["states"] = ComplaintState.all_states()
        ctx["state"] = complaint.state
        if self.request.user.is_administrator:
            ctx["manage_form"] = kwargs.get("manage_form") or ComplaintManageForm(complaint=complaint)
            ctx["active_tab"] = "manage_list"
        else:
            ctx["active_tab"] = "my_list"
            complaint.notifications.filter(recipient=self.request.user, is_read=False).update(is_read=True)
        return ctx


# --------------------------------------------------------------------------
# Administrator views
# --------------------------------------------------------------------------
class AdminDashboardView(AdministratorRequiredMixin, TemplateView):
    template_name = "complaints/admin_dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stats = ComplaintStatistics()
        ctx.update(
            stats=stats.status_counts(),
            resolution_rate=stats.resolution_rate(),
            chart_data=stats.chart_data(),
            by_department=stats.by_department(),
            recent=Complaint.objects.with_related().order_by("-created_at")[:8],
            unassigned=Complaint.objects.open().filter(department__isnull=True).count(),
            citizen_count=Citizen.objects.count(),
            department_count=Department.objects.active().count(),
            filter_form=ComplaintFilterForm(),
            active_tab="dashboard",
        )
        return ctx


class ComplaintManageListView(AdministratorRequiredMixin, ComplaintListBase):
    template_name = "complaints/manage_list.html"
    active_tab = "manage_list"

    def base_queryset(self):
        qs = Complaint.objects.all()
        if self.request.GET.get("unassigned") == "1":
            qs = qs.filter(department__isnull=True).exclude(status=Status.RESOLVED)
        return qs


class ComplaintManageView(AdministratorRequiredMixin, View):
    """Handles the management form posted from the complaint detail page."""

    http_method_names = ["post"]

    def post(self, request, reference):
        complaint = get_object_or_404(Complaint.objects.with_related(), reference=reference)
        form = ComplaintManageForm(request.POST, complaint=complaint)
        if form.is_valid():
            data = form.cleaned_data
            try:
                changes = ComplaintWorkflowService().update(
                    complaint,
                    request.user,
                    department=data["department"],
                    status=data["status"],
                    remarks=data["remarks"],
                    resolution_details=data["resolution_details"],
                )
            except ServiceError as error:
                messages.error(request, str(error))
            else:
                if changes:
                    messages.success(request, f"{complaint.reference} updated: " + "; ".join(changes) + ".")
                else:
                    messages.info(request, "No changes were made.")
                return redirect(complaint.get_absolute_url())
        else:
            messages.error(request, "Please correct the errors in the management form.")
        view = ComplaintDetailView()
        view.setup(request, reference=reference)
        view.object = complaint
        context = view.get_context_data(object=complaint, manage_form=form)
        return view.render_to_response(context, status=400 if form.errors else 200)


class CategoryListView(AdministratorRequiredMixin, ListView):
    template_name = "complaints/category_list.html"
    context_object_name = "categories"

    def get_queryset(self):
        return Category.objects.select_related("default_department").annotate(
            total=Count("complaints"), open=Count("complaints", filter=~Q(complaints__status=Status.RESOLVED))
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["active_tab"] = "categories"
        return ctx


class CategoryFormMixin(AdministratorRequiredMixin):
    model = Category
    form_class = CategoryForm
    template_name = "complaints/category_form.html"
    success_url = reverse_lazy("complaints:category_list")

    def form_valid(self, form):
        messages.success(self.request, f"Category '{form.cleaned_data['name']}' saved.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["active_tab"] = "categories"
        return ctx


class CategoryCreateView(CategoryFormMixin, CreateView):
    pass


class CategoryUpdateView(CategoryFormMixin, UpdateView):
    pass


class CategoryToggleView(AdministratorRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        category = get_object_or_404(Category, pk=pk)
        active = category.toggle_active()
        messages.success(request, f"Category '{category.name}' is now {'active' if active else 'inactive'}.")
        return redirect("complaints:category_list")
