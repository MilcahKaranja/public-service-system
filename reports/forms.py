"""
Date filter for the reports page.

Validates that the end date is not before the start date, then turns the
dates into a ReportPeriod object that every report class accepts.
"""

from django import forms

from core.forms import BootstrapFormMixin

from .reports import ReportPeriod


class ReportFilterForm(BootstrapFormMixin, forms.Form):
    start = forms.DateField(required=False, label="From", widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(required=False, label="To", widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("start") and cleaned.get("end") and cleaned["start"] > cleaned["end"]:
            self.add_error("end", "The end date must be on or after the start date.")
        return cleaned

    def period(self) -> ReportPeriod:
        if self.is_bound and self.is_valid():
            return ReportPeriod(self.cleaned_data.get("start"), self.cleaned_data.get("end"))
        return ReportPeriod()
