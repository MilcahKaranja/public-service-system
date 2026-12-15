"""
Report exporters.

``ReportExporter`` is the abstract interface; ``CSVExporter`` and
``JSONExporter`` implement ``export`` differently but are called the same way.
"""

import csv
import json
from abc import ABC, abstractmethod

from django.http import HttpResponse
from django.utils import timezone

from .reports import BaseReport


class ReportExporter(ABC):
    content_type: str = "application/octet-stream"
    extension: str = "bin"

    def filename(self, name: str) -> str:
        return f"{name}-{timezone.localdate():%Y%m%d}.{self.extension}"

    def response(self, reports: list[BaseReport], name: str) -> HttpResponse:
        response = HttpResponse(content_type=self.content_type)
        response["Content-Disposition"] = f'attachment; filename="{self.filename(name)}"'
        self.export(reports, response)
        return response

    @abstractmethod
    def export(self, reports: list[BaseReport], stream) -> None:
        """Write the reports to a file-like ``stream``."""


class CSVExporter(ReportExporter):
    content_type = "text/csv; charset=utf-8"
    extension = "csv"

    @staticmethod
    def _safe(cell):
        """Neutralise spreadsheet formula injection in user-entered text."""
        if isinstance(cell, str) and cell[:1] in ("=", "+", "-", "@", "\t", "\r"):
            return "'" + cell
        return cell

    def export(self, reports: list[BaseReport], stream) -> None:
        stream.write("﻿")  # BOM so Excel opens UTF-8 correctly
        writer = csv.writer(stream)
        for index, report in enumerate(reports):
            if index:
                writer.writerow([])
            writer.writerow([report.title])
            writer.writerow([f"Period: {report.period.label}"])
            writer.writerow(report.columns)
            for row in report.rows:
                writer.writerow([self._safe(c) for c in row])
            totals = report.totals()
            if totals:
                writer.writerow(totals)


class JSONExporter(ReportExporter):
    content_type = "application/json"
    extension = "json"

    def export(self, reports: list[BaseReport], stream) -> None:
        payload = [
            {
                "report": r.key,
                "title": r.title,
                "period": r.period.label,
                "columns": r.columns,
                "rows": r.rows,
                "totals": r.totals(),
            }
            for r in reports
        ]
        stream.write(json.dumps(payload, indent=2, default=str))


EXPORTERS: dict[str, type[ReportExporter]] = {"csv": CSVExporter, "json": JSONExporter}
