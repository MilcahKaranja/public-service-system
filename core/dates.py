"""Database-neutral date-range filtering.

Django's ``__date`` lookups and ``Trunc*`` functions make MySQL/MariaDB call
CONVERT_TZ, which returns NULL unless the server's time-zone tables are loaded
(XAMPP does not load them). Filtering on aware datetime boundaries works the
same on SQLite, MySQL and MariaDB.
"""

from datetime import date, datetime, time, timedelta

from django.utils import timezone


def start_of_day(day: date) -> datetime:
    """Aware datetime for local midnight at the start of ``day``."""
    return timezone.make_aware(datetime.combine(day, time.min))


def filter_by_day_range(queryset, field: str, start: date | None = None, end: date | None = None):
    """Keep rows whose ``field`` falls on local days ``start``..``end`` inclusive."""
    if start:
        queryset = queryset.filter(**{f"{field}__gte": start_of_day(start)})
    if end:
        queryset = queryset.filter(**{f"{field}__lt": start_of_day(end + timedelta(days=1))})
    return queryset
