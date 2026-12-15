"""
Domain exception hierarchy.

Every business rule violation raises a subclass of ``ServiceError``. Views catch
the base class once and turn the message into a user-friendly flash message,
while tests can assert the precise subclass that was raised.
"""

from django.core.exceptions import PermissionDenied


class ServiceError(Exception):
    """Base class for all business-rule errors raised by the service layer."""

    default_message = "The operation could not be completed."

    def __init__(self, message: str | None = None):
        self.message = message or self.default_message
        super().__init__(self.message)

    def __str__(self) -> str:
        return self.message


class InvalidComplaintSubmission(ServiceError):
    default_message = "The complaint could not be submitted. Please check the information provided."


class InvalidStatusTransition(ServiceError):
    default_message = "That status change is not allowed."


class ResolutionDetailsRequired(ServiceError):
    default_message = "Resolution details are required when marking a complaint as resolved."


class InactiveDepartmentError(ServiceError):
    default_message = "Complaints cannot be assigned to an inactive department."


class DepartmentInUseError(ServiceError):
    default_message = "This department is referenced by complaints and cannot be deleted. Deactivate it instead."


class DuplicateAccountError(ServiceError):
    default_message = "An account with this email address already exists."


class ReferenceGenerationError(ServiceError):
    default_message = "A unique complaint reference could not be generated. Please try again."


class UnauthorizedComplaintAccess(PermissionDenied):
    """Raised when a user tries to open a complaint they are not allowed to see."""

    def __init__(self, message: str = "You do not have permission to access this complaint."):
        super().__init__(message)
