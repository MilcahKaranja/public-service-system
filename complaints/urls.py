"""
URL routes of the complaints app (mounted at /complaints/).

Grouped by who uses them: citizen pages, administrator pages, and pages
both roles share. Access is enforced in the views by the permission mixins
(core/permissions.py), not here.
"""

from django.urls import path

from . import views

app_name = "complaints"

urlpatterns = [
    # Citizen
    path("dashboard/", views.CitizenDashboardView.as_view(), name="citizen_dashboard"),
    path("new/", views.ComplaintCreateView.as_view(), name="create"),
    path("mine/", views.MyComplaintListView.as_view(), name="my_list"),
    path("track/", views.TrackComplaintView.as_view(), name="track"),
    # Administrator
    path("admin/dashboard/", views.AdminDashboardView.as_view(), name="admin_dashboard"),
    path("admin/all/", views.ComplaintManageListView.as_view(), name="manage_list"),
    path("admin/categories/", views.CategoryListView.as_view(), name="category_list"),
    path("admin/categories/new/", views.CategoryCreateView.as_view(), name="category_create"),
    path("admin/categories/<int:pk>/edit/", views.CategoryUpdateView.as_view(), name="category_update"),
    path("admin/categories/<int:pk>/toggle/", views.CategoryToggleView.as_view(), name="category_toggle"),
    # Reference-based routes come last so they do not capture the fixed paths above
    path("<str:reference>/manage/", views.ComplaintManageView.as_view(), name="manage"),
    # Shared
    path("<str:reference>/submitted/", views.ComplaintSubmittedView.as_view(), name="submitted"),
    path("<str:reference>/", views.ComplaintDetailView.as_view(), name="detail"),
]
