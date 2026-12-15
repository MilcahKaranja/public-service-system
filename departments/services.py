"""Department business rules."""

from django.db.models import ProtectedError

from core.exceptions import DepartmentInUseError

from .models import Department


class DepartmentService:
    @staticmethod
    def delete(department: Department) -> None:
        """Delete a department only when no complaint references it."""
        if not department.is_deletable:
            raise DepartmentInUseError()
        try:
            department.delete()
        except ProtectedError as exc:  # database-level guard (on_delete=PROTECT)
            raise DepartmentInUseError() from exc

    @staticmethod
    def toggle(department: Department) -> bool:
        return department.toggle_active()
