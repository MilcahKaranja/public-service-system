"""Template helpers for rendering complaint status consistently."""

from django import template
from django.utils.html import format_html

from complaints.states import ComplaintState

register = template.Library()


@register.simple_tag
def status_badge(status_code):
    """Render a coloured Bootstrap badge for a status code."""
    if not status_code:
        return ""
    state = ComplaintState.for_status(status_code)
    return format_html(
        '<span class="badge status-badge text-bg-{}"><i class="bi bi-{} me-1"></i>{}</span>',
        state.badge,
        state.icon,
        state.label,
    )


@register.filter
def status_label(status_code):
    return ComplaintState.for_status(status_code).label if status_code else ""


@register.filter
def status_progress(status_code):
    return ComplaintState.for_status(status_code).progress if status_code else 0


@register.filter
def percent_of(value, total):
    try:
        return round(100 * float(value) / float(total)) if float(total) else 0
    except (TypeError, ValueError):
        return 0
