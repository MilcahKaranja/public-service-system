"""Department management (administrators only)."""

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from core.exceptions import DepartmentInUseError
from core.permissions import AdministratorRequiredMixin

from .forms import DepartmentForm
from .models import Department
from .services import DepartmentService


class DepartmentContextMixin:
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["active_tab"] = "departments"
        return ctx


class DepartmentListView(AdministratorRequiredMixin, DepartmentContextMixin, ListView):
    template_name = "departments/department_list.html"
    context_object_name = "departments"

    def get_queryset(self):
        return Department.objects.annotate(
            total=Count("complaints"),
            pending=Count("complaints", filter=Q(complaints__status="PENDING")),
            in_progress=Count("complaints", filter=Q(complaints__status="IN_PROGRESS")),
            resolved=Count("complaints", filter=Q(complaints__status="RESOLVED")),
        ).order_by("-is_active", "name")


class DepartmentCreateView(AdministratorRequiredMixin, DepartmentContextMixin, CreateView):
    model = Department
    form_class = DepartmentForm
    template_name = "departments/department_form.html"
    success_url = reverse_lazy("departments:list")

    def form_valid(self, form):
        messages.success(self.request, f"Department '{form.cleaned_data['name']}' created.")
        return super().form_valid(form)


class DepartmentUpdateView(AdministratorRequiredMixin, DepartmentContextMixin, UpdateView):
    model = Department
    form_class = DepartmentForm
    template_name = "departments/department_form.html"
    success_url = reverse_lazy("departments:list")

    def form_valid(self, form):
        messages.success(self.request, f"Department '{form.cleaned_data['name']}' updated.")
        return super().form_valid(form)


class DepartmentToggleView(AdministratorRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        department = get_object_or_404(Department, pk=pk)
        active = DepartmentService.toggle(department)
        messages.success(request, f"'{department.name}' is now {'active' if active else 'inactive'}.")
        return redirect("departments:list")


class DepartmentDeleteView(AdministratorRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        department = get_object_or_404(Department, pk=pk)
        name = department.name
        try:
            DepartmentService.delete(department)
        except DepartmentInUseError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, f"Department '{name}' deleted.")
        return redirect("departments:list")
