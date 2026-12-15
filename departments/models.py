"""Departments that complaints are assigned to."""

from django.db import models
from django.db.models.functions import Lower

from core.models import ActivatableModel


class Department(ActivatableModel):
    """
    A public-service department. Inherits timestamps and the
    activate/deactivate behaviour from ``ActivatableModel``.
    """

    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(Lower("name"), name="department_name_ci_unique")]

    def __str__(self) -> str:
        return self.name

    @property
    def is_deletable(self) -> bool:
        """A department that is referenced by complaints must be deactivated, not deleted."""
        return not self.complaints.exists()

    def workload(self) -> dict:
        """Number of complaints per status currently assigned to this department."""
        counts = {"PENDING": 0, "IN_PROGRESS": 0, "RESOLVED": 0}
        for row in self.complaints.values("status").annotate(n=models.Count("id")):
            counts[row["status"]] = row["n"]
        counts["TOTAL"] = sum(counts.values())
        return counts
