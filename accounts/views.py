"""Account views: registration, login, profile, password and citizen management."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views import View
from django.views.generic import DetailView, FormView, ListView, UpdateView

from core.exceptions import DuplicateAccountError, ServiceError
from core.permissions import AdministratorRequiredMixin, anonymous_required

from .forms import CitizenRegistrationForm, EmailAuthenticationForm, ProfileForm, StyledPasswordChangeForm
from .models import Citizen
from .services import AccountService


@method_decorator(anonymous_required, name="dispatch")
class RegisterView(FormView):
    template_name = "accounts/register.html"
    form_class = CitizenRegistrationForm

    def form_valid(self, form):
        data = form.cleaned_data
        try:
            citizen = AccountService().register_citizen(
                email=data["email"],
                full_name=data["full_name"],
                password=data["password1"],
                phone_number=data.get("phone_number", ""),
            )
        except DuplicateAccountError as error:
            form.add_error("email", str(error))
            return self.form_invalid(form)
        login(self.request, citizen, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(self.request, "Your account has been created. Welcome to the platform!")
        return redirect("complaints:citizen_dashboard")


class SignInView(auth_views.LoginView):
    template_name = "accounts/login.html"
    authentication_form = EmailAuthenticationForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Welcome back, {form.get_user().get_short_name()}.")
        return response

    def get_default_redirect_url(self):
        return self.request.user.get_dashboard_url()


class SignOutView(auth_views.LogoutView):
    http_method_names = ["post", "options"]

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.info(request, "You have been logged out.")
        return response


class ProfileView(LoginRequiredMixin, UpdateView):
    template_name = "accounts/profile.html"
    form_class = ProfileForm
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, "Your profile has been updated.")
        return super().form_valid(form)


class PasswordChangeView(auth_views.PasswordChangeView):
    template_name = "accounts/password_change.html"
    form_class = StyledPasswordChangeForm
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        messages.success(self.request, "Your password has been changed.")
        return super().form_valid(form)


class CitizenListView(AdministratorRequiredMixin, ListView):
    template_name = "accounts/citizen_list.html"
    context_object_name = "citizens"
    paginate_by = 15

    def get_queryset(self):
        qs = Citizen.objects.annotate(
            total=Count("complaints"),
            open=Count("complaints", filter=~Q(complaints__status="RESOLVED")),
        ).order_by("-date_joined")
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(email__icontains=q) | Q(phone_number__icontains=q))
        status = self.request.GET.get("status", "")
        if status == "active":
            qs = qs.filter(is_active=True)
        elif status == "inactive":
            qs = qs.filter(is_active=False)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["q"] = self.request.GET.get("q", "")
        ctx["status"] = self.request.GET.get("status", "")
        ctx["total_citizens"] = Citizen.objects.count()
        ctx["active_tab"] = "citizens"
        return ctx


class CitizenDetailView(AdministratorRequiredMixin, DetailView):
    template_name = "accounts/citizen_detail.html"
    context_object_name = "citizen"
    queryset = Citizen.objects.all()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["complaints"] = self.object.complaints.select_related("category", "department").order_by("-created_at")
        ctx["summary"] = self.object.complaint_summary
        ctx["active_tab"] = "citizens"
        return ctx


class CitizenToggleActiveView(AdministratorRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        citizen = get_object_or_404(Citizen, pk=pk)
        try:
            AccountService.set_account_status(citizen, active=not citizen.is_active, acting_user=request.user)
        except ServiceError as error:
            messages.error(request, str(error))
        else:
            state = "activated" if citizen.is_active else "deactivated"
            messages.success(request, f"{citizen.full_name}'s account has been {state}.")
        return redirect(request.POST.get("next") or reverse("accounts:citizen_detail", args=[citizen.pk]))
