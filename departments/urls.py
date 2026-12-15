"""
URL routes of the departments app (mounted at /departments/).

Administrator-only pages to list, create, edit, activate/deactivate and delete
departments.
"""

from django.urls import path

from . import views

app_name = "departments"

urlpatterns = [
    path("", views.DepartmentListView.as_view(), name="list"),
    path("new/", views.DepartmentCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", views.DepartmentUpdateView.as_view(), name="update"),
    path("<int:pk>/toggle/", views.DepartmentToggleView.as_view(), name="toggle"),
    path("<int:pk>/delete/", views.DepartmentDeleteView.as_view(), name="delete"),
]
