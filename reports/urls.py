"""
URL routes of the reports app (mounted at /reports/).

Administrator-only: the reports page, its print view, and CSV/JSON export.
"""

from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("", views.ReportIndexView.as_view(), name="index"),
    path("print/", views.ReportPrintView.as_view(), name="print"),
    path("export/", views.ReportExportView.as_view(), name="export"),
]
