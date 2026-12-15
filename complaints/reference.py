"""Generation of human-friendly complaint references such as ``PSR-2026-00001``."""

import re
from dataclasses import dataclass

from django.conf import settings
from django.utils import timezone


@dataclass(frozen=True)
class ComplaintReference:
    """Value object for a parsed reference."""

    prefix: str
    year: int
    sequence: int

    def __str__(self) -> str:
        return f"{self.prefix}-{self.year}-{self.sequence:05d}"


class ReferenceGenerator:
    """
    Produces the next reference for a given year.

    The sequence restarts every calendar year. The database UNIQUE constraint
    on ``Complaint.reference`` is the final guarantee; the submission service
    retries if two requests ever race for the same number.
    """

    PATTERN = re.compile(r"^(?P<prefix>[A-Z]+)-(?P<year>\d{4})-(?P<seq>\d{5,})$")

    def __init__(self, prefix: str | None = None, year: int | None = None):
        self._prefix = (prefix or settings.PSR_REFERENCE_PREFIX).upper()
        self._year = year or timezone.localdate().year

    @property
    def prefix(self) -> str:
        return self._prefix

    @property
    def year(self) -> int:
        return self._year

    def _last_sequence(self) -> int:
        from .models import Complaint

        stem = f"{self._prefix}-{self._year}-"
        last = (
            Complaint.objects.filter(reference__startswith=stem)
            .order_by("-reference")
            .values_list("reference", flat=True)
            .first()
        )
        if not last:
            return 0
        parsed = self.parse(last)
        return parsed.sequence if parsed else 0

    def next_reference(self, offset: int = 0) -> str:
        return str(ComplaintReference(self._prefix, self._year, self._last_sequence() + 1 + offset))

    @classmethod
    def parse(cls, value: str) -> ComplaintReference | None:
        match = cls.PATTERN.match((value or "").strip().upper())
        if not match:
            return None
        return ComplaintReference(match["prefix"], int(match["year"]), int(match["seq"]))

    @classmethod
    def looks_like_reference(cls, value: str) -> bool:
        return cls.parse(value) is not None
