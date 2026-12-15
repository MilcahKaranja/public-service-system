"""Public pages, role-based dashboard redirect, notifications and error pages."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.views import View
from django.views.generic import ListView, TemplateView

from complaints.models import Category
from complaints.statistics import ComplaintStatistics


class HomeView(TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stats = ComplaintStatistics()
        ctx["categories"] = Category.objects.active()
        ctx["stats"] = stats.status_counts()
        ctx["resolution_rate"] = stats.resolution_rate()
        return ctx


class DashboardRedirectView(LoginRequiredMixin, View):
    """Send each user to the dashboard for their role (decided by the role policy)."""

    def get(self, request):
        return redirect(request.user.get_dashboard_url())


class NotificationListView(LoginRequiredMixin, ListView):
    template_name = "core/notifications.html"
    context_object_name = "notifications"
    paginate_by = 20

    def get_queryset(self):
        return self.request.user.notifications.select_related("complaint")


class NotificationMarkAllReadView(LoginRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request):
        updated = request.user.notifications.filter(is_read=False).update(is_read=True)
        messages.success(request, f"{updated} notification(s) marked as read.")
        return redirect("core:notifications")


def permission_denied_view(request, exception=None):
    message = str(exception) if exception and str(exception) else "You do not have permission to view this page."
    return render(request, "core/error.html", {"code": 403, "title": "Access denied", "message": message}, status=403)


def page_not_found_view(request, exception=None):
    return render(
        request,
        "core/error.html",
        {"code": 404, "title": "Page not found", "message": "The page or record you requested does not exist."},
        status=404,
    )
