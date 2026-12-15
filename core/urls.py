"""
URL routes of the core app (mounted at the site root).

The public home page, the role-based dashboard redirect, and notifications.
"""

from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    # Public home page
    path("", views.HomeView.as_view(), name="home"),
    # Sends each user to their own dashboard (decided by their RolePolicy)
    path("dashboard/", views.DashboardRedirectView.as_view(), name="dashboard"),
    # Notifications for the logged-in user
    path("notifications/", views.NotificationListView.as_view(), name="notifications"),
    path("notifications/read/", views.NotificationMarkAllReadView.as_view(), name="notifications_read"),
]
