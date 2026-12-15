"""
Complaint statistics computed from the database.

``ComplaintStatistics`` wraps any complaint QuerySet (all complaints for an
administrator, a citizen's own complaints, or a date-filtered set for a report)
and exposes the counts needed by dashboards, charts and reports. Nothing is
hard-coded: every number comes from an aggregate query.
"""

from collections import OrderedDict
from datetime import date

from django.db.models import Count, Q
from django.utils import timezone

from core.dates import start_of_day

from .models import Category, Complaint, Status


class ComplaintStatistics:
    def __init__(self, queryset=None):
        self._qs = queryset if queryset is not None else Complaint.objects.all()

    @property
    def queryset(self):
        return self._qs

    def status_counts(self) -> dict[str, int]:
        agg = self._qs.aggregate(
            total=Count("id"),
            pending=Count("id", filter=Q(status=Status.PENDING)),
            in_progress=Count("id", filter=Q(status=Status.IN_PROGRESS)),
            resolved=Count("id", filter=Q(status=Status.RESOLVED)),
        )
        return {k: v or 0 for k, v in agg.items()}

    def resolution_rate(self) -> float:
        counts = self.status_counts()
        return round(100 * counts["resolved"] / counts["total"], 1) if counts["total"] else 0.0

    def by_category(self, include_empty: bool = True) -> list[dict]:
        rows = {
            r["category__name"]: r
            for r in self._qs.values("category__name").annotate(
                total=Count("id"),
                pending=Count("id", filter=Q(status=Status.PENDING)),
                in_progress=Count("id", filter=Q(status=Status.IN_PROGRESS)),
                resolved=Count("id", filter=Q(status=Status.RESOLVED)),
            )
        }
        names = list(Category.objects.values_list("name", flat=True)) if include_empty else []
        for name in rows:
            if name not in names:
                names.append(name)
        empty = {"total": 0, "pending": 0, "in_progress": 0, "resolved": 0}
        result = [{"name": n, **{k: rows.get(n, empty)[k] for k in empty}} for n in names]
        return sorted(result, key=lambda r: (-r["total"], r["name"]))

    def by_department(self) -> list[dict]:
        rows = self._qs.values("department__name").annotate(
            total=Count("id"),
            pending=Count("id", filter=Q(status=Status.PENDING)),
            in_progress=Count("id", filter=Q(status=Status.IN_PROGRESS)),
            resolved=Count("id", filter=Q(status=Status.RESOLVED)),
        )
        result = [
            {
                "name": r["department__name"] or "Unassigned",
                "total": r["total"],
                "pending": r["pending"],
                "in_progress": r["in_progress"],
                "resolved": r["resolved"],
            }
            for r in rows
        ]
        return sorted(result, key=lambda r: (-r["total"], r["name"]))

    def monthly_trend(self, months: int = 6) -> "OrderedDict[str, int]":
        today = timezone.localdate()
        keys: list[date] = []
        y, m = today.year, today.month
        for _ in range(months):
            keys.append(date(y, m, 1))
            m -= 1
            if m == 0:
                y, m = y - 1, 12
        keys.reverse()
        trend = OrderedDict((k.strftime("%b %Y"), 0) for k in keys)
        # Bucket in Python on local time: TruncMonth needs DB time-zone tables on MySQL.
        created = self._qs.filter(created_at__gte=start_of_day(keys[0])).values_list("created_at", flat=True)
        for moment in created:
            label = timezone.localtime(moment).strftime("%b %Y")
            if label in trend:
                trend[label] += 1
        return trend

    def chart_data(self) -> dict:
        """Data structure serialised into the page for Chart.js."""
        counts = self.status_counts()
        cats = self.by_category()
        depts = self.by_department()
        trend = self.monthly_trend()
        return {
            "status": {
                "labels": [s.label for s in Status],
                "values": [counts["pending"], counts["in_progress"], counts["resolved"]],
            },
            "category": {"labels": [c["name"] for c in cats], "values": [c["total"] for c in cats]},
            "department": {"labels": [d["name"] for d in depts], "values": [d["total"] for d in depts]},
            "trend": {"labels": list(trend.keys()), "values": list(trend.values())},
        }
