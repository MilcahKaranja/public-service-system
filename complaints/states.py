"""
Complaint lifecycle as a set of state classes (State pattern).

``ComplaintState`` is an abstract base class. Each concrete state knows:
  * how it is displayed (label, badge colour, icon, progress percentage),
  * which statuses it may move to next,
  * what must be checked before entering it (``validate_entry``),
  * what happens to the complaint when it is entered (``on_enter``).

The workflow service calls the same two methods on whichever state object it
receives, and each subclass responds in its own way (polymorphism). Invalid
moves raise ``InvalidStatusTransition``; resolving without details raises
``ResolutionDetailsRequired`` (exception handling).
"""

from abc import ABC, abstractmethod
from typing import ClassVar

from django.utils import timezone

from core.exceptions import InvalidStatusTransition, ResolutionDetailsRequired

from .models import Status


class ComplaintState(ABC):
    code: ClassVar[str]
    label: ClassVar[str]
    badge: ClassVar[str]
    icon: ClassVar[str]
    progress: ClassVar[int]
    allowed_next: ClassVar[tuple[str, ...]] = ()

    _registry: ClassVar[dict[str, type["ComplaintState"]]] = {}

    def __init_subclass__(cls, **kwargs):
        """Every concrete state registers itself automatically by status code."""
        super().__init_subclass__(**kwargs)
        if getattr(cls, "code", None):
            ComplaintState._registry[cls.code] = cls

    @classmethod
    def for_status(cls, code: str) -> "ComplaintState":
        try:
            return cls._registry[code]()
        except KeyError as exc:
            raise InvalidStatusTransition(f"Unknown complaint status '{code}'.") from exc

    @classmethod
    def all_states(cls) -> list["ComplaintState"]:
        return [cls._registry[s.value]() for s in Status]

    def can_transition_to(self, new_status: str) -> bool:
        return new_status in self.allowed_next

    def validate_entry(self, complaint, resolution_details: str) -> None:
        """Raise a ServiceError if the complaint may not enter this state."""

    @abstractmethod
    def on_enter(self, complaint, resolution_details: str) -> None:
        """Apply this state's side effects to the complaint (not yet saved)."""

    @abstractmethod
    def citizen_message(self, complaint) -> str:
        """Plain-language message sent to the citizen when this state is entered."""

    def __eq__(self, other) -> bool:
        return isinstance(other, ComplaintState) and other.code == self.code

    def __hash__(self) -> int:
        return hash(self.code)

    def __str__(self) -> str:
        return self.label


class PendingState(ComplaintState):
    code = Status.PENDING
    label = "Pending"
    badge = "warning"
    icon = "hourglass-split"
    progress = 15
    allowed_next = (Status.IN_PROGRESS, Status.RESOLVED)

    def on_enter(self, complaint, resolution_details: str) -> None:
        complaint.resolved_at = None

    def citizen_message(self, complaint) -> str:
        return f"Your complaint {complaint.reference} has been moved back to Pending for review."


class InProgressState(ComplaintState):
    code = Status.IN_PROGRESS
    label = "In Progress"
    badge = "primary"
    icon = "gear-wide-connected"
    progress = 60
    allowed_next = (Status.RESOLVED, Status.PENDING)

    def validate_entry(self, complaint, resolution_details: str) -> None:
        if not complaint.department_id:
            raise InvalidStatusTransition("Assign a department before marking the complaint as in progress.")

    def on_enter(self, complaint, resolution_details: str) -> None:
        complaint.resolved_at = None

    def citizen_message(self, complaint) -> str:
        dept = f" by {complaint.department.name}" if complaint.department_id else ""
        return f"Work has started on your complaint {complaint.reference}{dept}."


class ResolvedState(ComplaintState):
    code = Status.RESOLVED
    label = "Resolved"
    badge = "success"
    icon = "check-circle-fill"
    progress = 100
    allowed_next = (Status.IN_PROGRESS,)  # a resolved complaint may be re-opened

    def validate_entry(self, complaint, resolution_details: str) -> None:
        if not (resolution_details or "").strip():
            raise ResolutionDetailsRequired()

    def on_enter(self, complaint, resolution_details: str) -> None:
        complaint.resolution_details = resolution_details.strip()
        complaint.resolved_at = timezone.now()

    def citizen_message(self, complaint) -> str:
        return f"Good news: your complaint {complaint.reference} has been resolved."
