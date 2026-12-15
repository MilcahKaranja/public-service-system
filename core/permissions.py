"""
Role-based access control.

``RoleRequiredMixin`` is an abstract parent; ``CitizenRequiredMixin`` and
``AdministratorRequiredMixin`` override a single method (``has_role``) to give
different behaviour behind the same interface (inheritance + polymorphism).
Function-based decorators are provided for the few function views.
"""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.mixins import AccessMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


class RoleRequiredMixin(AccessMixin):
    """Deny access unless the logged-in user satisfies ``has_role``."""

    permission_denied_message = "You do not have permission to access that page."

    def has_role(self, user) -> bool:  # pragma: no cover - overridden
        raise NotImplementedError("Subclasses must define which role is required.")

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_active or not self.has_role(request.user):
            raise PermissionDenied(self.get_permission_denied_message())
        return super().dispatch(request, *args, **kwargs)


class CitizenRequiredMixin(RoleRequiredMixin):
    permission_denied_message = "This page is only available to citizens."

    def has_role(self, user) -> bool:
        return user.is_citizen


class AdministratorRequiredMixin(RoleRequiredMixin):
    permission_denied_message = "This page is only available to administrators."

    def has_role(self, user) -> bool:
        return user.is_administrator


def _role_required(check, message):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.info(request, "Please log in to continue.")
                from django.contrib.auth.views import redirect_to_login

                return redirect_to_login(request.get_full_path())
            if not check(request.user):
                raise PermissionDenied(message)
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


citizen_required = _role_required(lambda u: u.is_active and u.is_citizen, CitizenRequiredMixin.permission_denied_message)
administrator_required = _role_required(
    lambda u: u.is_active and u.is_administrator, AdministratorRequiredMixin.permission_denied_message
)


def anonymous_required(view_func):
    """Send already-authenticated users to their dashboard (e.g. from login/register)."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("core:dashboard")
        return view_func(request, *args, **kwargs)

    return wrapper
