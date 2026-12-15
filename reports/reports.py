"""
Report classes.

``BaseReport`` (abstract) defines the interface every report has: a title,
column headings and ``get_rows()``. Each concrete report overrides
``get_rows()`` to build its own table from the database. The report page,
the print page and the CSV exporter treat every report the same way through
that interface (abstraction + polymorphism).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date

from core.dates import filter_by_day_range
from complaints.models import Complaint, Status
from complaints.statistics import ComplaintStatistics


@dataclass(frozen=True)
class ReportPeriod:
    """Optional date range applied to every report."""

    start: date | None = None
    end: date | None = None

    def apply(self, queryset):
        return filter_by_day_range(queryset, "created_at", self.start, self.end)

    @property
    def label(self) -> str:
        if self.start and self.end:
            return f"{self.start:%d %b %Y} - {self.end:%d %b %Y}"
        if self.start:
            return f"From {self.start:%d %b %Y}"
        if self.end:
            return f"Up to {self.end:%d %b %Y}"
        return "All time"


class BaseReport(ABC):
    key: str = ""
    title: str = ""
    description: str = ""
    columns: list[str] = []

    def __init__(self, period: ReportPeriod | None = None):
        self.period = period or ReportPeriod()
        self._rows: list[list] | None = None

    def queryset(self):
        return self.period.apply(Complaint.objects.all())

    @property
    def statistics(self) -> ComplaintStatistics:
        return ComplaintStatistics(self.queryset())

    @abstractmethod
    def get_rows(self) -> list[list]:
        """Return the table body as a list of rows (each a list of cells)."""

    @property
    def rows(self) -> list[list]:
        if self._rows is None:  # compute once, reuse for HTML and CSV
            self._rows = self.get_rows()
        return self._rows

    def totals(self) -> list | None:
        """Optional totals row. Reports with numeric columns override this."""
        return None

    def __len__(self) -> int:
        return len(self.rows)

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} period={self.period.label!r} rows={len(self)}>"


class _BreakdownReport(BaseReport):
    """Shared totals logic for reports that list Total/Pending/In progress/Resolved."""

    columns = ["Name", "Total", "Pending", "In Progress", "Resolved", "Resolution rate"]

    @abstractmethod
    def breakdown(self) -> list[dict]:
        """Rows from ComplaintStatistics."""

    def get_rows(self) -> list[list]:
        return [
            [r["name"], r["total"], r["pending"], r["in_progress"], r["resolved"], self._rate(r["resolved"], r["total"])]
            for r in self.breakdown()
        ]

    @staticmethod
    def _rate(resolved: int, total: int) -> str:
        return f"{round(100 * resolved / total)}%" if total else "-"

    def totals(self) -> list:
        sums = [sum(row[i] for row in self.rows) for i in range(1, 5)]
        return ["Total", *sums, self._rate(sums[3], sums[0])]


class StatusSummaryReport(BaseReport):
    key = "status"
    title = "Complaints by Status"
    description = "Total complaints received and how many are pending, in progress and resolved."
    columns = ["Status", "Complaints", "Share"]

    def get_rows(self) -> list[list]:
        counts = self.statistics.status_counts()
        total = counts["total"]
        mapping = [(Status.PENDING, "pending"), (Status.IN_PROGRESS, "in_progress"), (Status.RESOLVED, "resolved")]
        return [
            [status.label, counts[key], f"{round(100 * counts[key] / total)}%" if total else "0%"]
            for status, key in mapping
        ]

    def totals(self) -> list:
        total = sum(r[1] for r in self.rows)
        return ["Total complaints received", total, "100%" if total else "0%"]


class CategoryReport(_BreakdownReport):
    key = "category"
    title = "Complaints by Category"
    description = "Volume and progress of complaints for each public-service category."
    columns = ["Category", *_BreakdownReport.columns[1:]]

    def breakdown(self) -> list[dict]:
        return self.statistics.by_category()


class DepartmentReport(_BreakdownReport):
    key = "department"
    title = "Complaints by Department"
    description = "Workload and performance of each department, including unassigned complaints."
    columns = ["Department", *_BreakdownReport.columns[1:]]

    def breakdown(self) -> list[dict]:
        return self.statistics.by_department()


class ComplaintRegisterReport(BaseReport):
    key = "register"
    title = "Complaint Register"
    description = "Every complaint in the selected period."
    columns = ["Reference", "Submitted", "Title", "Category", "Location", "Department", "Status", "Resolved"]

    def get_rows(self) -> list[list]:
        qs = self.queryset().select_related("category", "department").order_by("-created_at")
        return [
            [
                c.reference,
                c.created_at.strftime("%Y-%m-%d"),
                c.title,
                c.category.name,
                c.location,
                c.department.name if c.department else "Unassigned",
                c.get_status_display(),
                c.resolved_at.strftime("%Y-%m-%d") if c.resolved_at else "",
            ]
            for c in qs
        ]


class ReportRegistry:
    """Collection of available report classes, looked up by key."""

    _reports: dict[str, type[BaseReport]] = {
        cls.key: cls for cls in (StatusSummaryReport, CategoryReport, DepartmentReport, ComplaintRegisterReport)
    }

    @classmethod
    def keys(cls) -> list[str]:
        return list(cls._reports)

    @classmethod
    def get(cls, key: str) -> type[BaseReport]:
        return cls._reports[key]

    @classmethod
    def build_all(cls, period: ReportPeriod, include_register: bool = False) -> list[BaseReport]:
        return [r(period) for k, r in cls._reports.items() if include_register or k != "register"]
