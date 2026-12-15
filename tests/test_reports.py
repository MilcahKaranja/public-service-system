"""Reports, statistics and exports."""

import csv
import io
import json
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from complaints.models import Complaint, Status
from complaints.statistics import ComplaintStatistics
from reports.exporters import CSVExporter, JSONExporter
from reports.reports import (
    BaseReport,
    CategoryReport,
    DepartmentReport,
    ReportPeriod,
    ReportRegistry,
    StatusSummaryReport,
)


@pytest.fixture
def dataset(submit, citizen, other_citizen, workflow, admin_user, departments):
    """2 roads (1 resolved), 1 water in progress, 1 sanitation pending."""
    roads = departments["Roads and Infrastructure"]
    water = departments["Water Services"]
    r1 = submit(citizen, "roads")
    r2 = submit(other_citizen, "roads")
    w1 = submit(citizen, "water")
    s1 = submit(other_citizen, "sanitation")
    workflow.assign_department(r1, roads, admin_user)
    workflow.change_status(r1, Status.IN_PROGRESS, admin_user)
    workflow.change_status(r1, Status.RESOLVED, admin_user, resolution_details="Fixed")
    workflow.assign_department(w1, water, admin_user)
    workflow.change_status(w1, Status.IN_PROGRESS, admin_user)
    return {"r1": r1, "r2": r2, "w1": w1, "s1": s1}


@pytest.mark.django_db
class TestStatistics:
    def test_status_counts(self, dataset):
        assert ComplaintStatistics().status_counts() == {"total": 4, "pending": 2, "in_progress": 1, "resolved": 1}

    def test_resolution_rate(self, dataset):
        assert ComplaintStatistics().resolution_rate() == 25.0

    def test_empty_database(self, db):
        stats = ComplaintStatistics()
        assert stats.status_counts()["total"] == 0 and stats.resolution_rate() == 0.0

    def test_by_category(self, dataset):
        rows = {r["name"]: r for r in ComplaintStatistics().by_category()}
        assert rows["Roads"]["total"] == 2 and rows["Roads"]["resolved"] == 1
        assert rows["Water"]["in_progress"] == 1
        assert rows["Sanitation"]["pending"] == 1
        assert rows["Electricity"]["total"] == 0  # empty categories still listed

    def test_by_department(self, dataset):
        rows = {r["name"]: r for r in ComplaintStatistics().by_department()}
        assert rows["Roads and Infrastructure"]["total"] == 1
        assert rows["Water Services"]["in_progress"] == 1
        assert rows["Unassigned"]["total"] == 2

    def test_dashboard_reflects_database(self, admin_client, dataset):
        stats = admin_client.get(reverse("complaints:admin_dashboard")).context["stats"]
        assert stats == {"total": 4, "pending": 2, "in_progress": 1, "resolved": 1}
        Complaint.objects.filter(pk=dataset["s1"].pk).delete()
        stats = admin_client.get(reverse("complaints:admin_dashboard")).context["stats"]
        assert stats["total"] == 3 and stats["pending"] == 1

    def test_chart_data_json_on_dashboard(self, admin_client, dataset):
        content = admin_client.get(reverse("complaints:admin_dashboard")).content.decode()
        start = content.index('id="chart-data"')
        payload = json.loads(content[content.index(">", start) + 1 : content.index("</script>", start)])
        assert payload["status"]["values"] == [2, 1, 1]
        assert sum(payload["category"]["values"]) == 4


@pytest.mark.django_db
class TestReports:
    def test_status_report(self, dataset):
        report = StatusSummaryReport()
        assert report.rows == [["Pending", 2, "50%"], ["In Progress", 1, "25%"], ["Resolved", 1, "25%"]]
        assert report.totals() == ["Total complaints received", 4, "100%"]

    def test_category_report_totals(self, dataset):
        report = CategoryReport()
        assert report.totals()[:5] == ["Total", 4, 2, 1, 1]

    def test_department_report(self, dataset):
        rows = {r[0]: r for r in DepartmentReport().rows}
        assert rows["Unassigned"][1] == 2
        assert rows["Roads and Infrastructure"][5] == "100%"

    def test_date_filter(self, dataset):
        old = dataset["s1"]
        Complaint.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=40))
        period = ReportPeriod(start=timezone.localdate() - timedelta(days=7))
        assert StatusSummaryReport(period).totals()[1] == 3

    def test_polymorphic_report_interface(self, dataset):
        reports = ReportRegistry.build_all(ReportPeriod(), include_register=True)
        assert all(isinstance(r, BaseReport) for r in reports)
        for r in reports:  # same call, different implementations
            assert all(len(row) == len(r.columns) for row in r.rows)

    def test_abstract_report_cannot_be_instantiated(self):
        with pytest.raises(TypeError):
            BaseReport()

    def test_report_page(self, admin_client, dataset):
        r = admin_client.get(reverse("reports:index"))
        assert r.status_code == 200
        assert r.context["counts"]["total"] == 4

    def test_report_page_with_period(self, admin_client, dataset):
        today = timezone.localdate()
        r = admin_client.get(reverse("reports:index"), {"start": str(today), "end": str(today)})
        assert r.context["counts"]["total"] == 4
        r = admin_client.get(reverse("reports:index"), {"start": "2000-01-01", "end": "2000-01-31"})
        assert r.context["counts"]["total"] == 0

    def test_print_page(self, admin_client, dataset):
        r = admin_client.get(reverse("reports:print"))
        assert r.status_code == 200
        assert dataset["r1"].reference.encode() in r.content  # register included

    def test_csv_export(self, admin_client, dataset):
        r = admin_client.get(reverse("reports:export"), {"format": "csv", "report": "category"})
        assert r.status_code == 200 and r["Content-Type"].startswith("text/csv")
        assert "attachment" in r["Content-Disposition"]
        rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
        assert rows[0] == ["Complaints by Category"]
        assert ["Total", "4", "2", "1", "1", "25%"] in rows

    def test_csv_export_all_and_json(self, admin_client, dataset):
        r = admin_client.get(reverse("reports:export"), {"format": "csv", "report": "all"})
        assert dataset["w1"].reference in r.content.decode("utf-8-sig")
        r = admin_client.get(reverse("reports:export"), {"format": "json", "report": "status"})
        assert json.loads(r.content)[0]["totals"][1] == 4

    def test_unknown_export_404(self, admin_client, db):
        assert admin_client.get(reverse("reports:export"), {"report": "nope"}).status_code == 404
        assert admin_client.get(reverse("reports:export"), {"format": "xls"}).status_code == 404

    def test_csv_formula_injection_neutralised(self, submit, citizen):
        submit(citizen, title="=HYPERLINK(\"http://evil\")")
        buffer = io.StringIO()
        CSVExporter().export([ReportRegistry.get("register")()], buffer)
        assert "'=HYPERLINK" in buffer.getvalue()

    def test_exporters_share_interface(self, dataset):
        for exporter in (CSVExporter(), JSONExporter()):
            buffer = io.StringIO()
            exporter.export([StatusSummaryReport()], buffer)
            assert buffer.getvalue()
