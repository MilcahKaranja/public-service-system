"""Administrator reports: on-screen, print-friendly and downloadable."""

from django.http import Http404
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView

from core.permissions import AdministratorRequiredMixin

from .exporters import EXPORTERS
from .forms import ReportFilterForm
from .reports import ReportRegistry


class ReportContextMixin(AdministratorRequiredMixin):
    include_register = False

    def get_report_context(self):
        form = ReportFilterForm(self.request.GET or None)
        period = form.period()
        reports = ReportRegistry.build_all(period, include_register=self.include_register)
        stats = reports[0].statistics
        return {
            "form": form,
            "period": period,
            "reports": reports,
            "counts": stats.status_counts(),
            "resolution_rate": stats.resolution_rate(),
            "chart_data": stats.chart_data(),
            "generated_at": timezone.localtime(),
            "querystring": self.request.GET.urlencode(),
            "active_tab": "reports",
        }


class ReportIndexView(ReportContextMixin, TemplateView):
    template_name = "reports/report_index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(self.get_report_context())
        return ctx


class ReportPrintView(ReportContextMixin, TemplateView):
    template_name = "reports/report_print.html"
    include_register = True

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(self.get_report_context())
        return ctx


class ReportExportView(AdministratorRequiredMixin, View):
    """GET /reports/export/?format=csv&report=category&start=...&end=..."""

    def get(self, request):
        exporter_cls = EXPORTERS.get(request.GET.get("format", "csv"))
        if exporter_cls is None:
            raise Http404("Unknown export format.")
        period = ReportFilterForm(request.GET or None).period()
        key = request.GET.get("report", "all")
        if key == "all":
            reports = ReportRegistry.build_all(period, include_register=True)
        elif key in ReportRegistry.keys():
            reports = [ReportRegistry.get(key)(period)]
        else:
            raise Http404("Unknown report.")
        return exporter_cls().response(reports, f"psr-report-{key}")
