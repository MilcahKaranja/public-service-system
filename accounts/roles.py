"""
Role policies (Strategy pattern).

``RolePolicy`` is an abstract base class that declares what every role must
be able to answer. ``CitizenPolicy`` and ``AdministratorPolicy`` implement the
same methods differently. ``User`` asks its policy instead of using
``if role == ...`` checks everywhere, so adding a new role means adding one
class (abstraction + polymorphism).
"""

from abc import ABC, abstractmethod

from django.urls import reverse


class RolePolicy(ABC):
    role_name: str = ""

    @abstractmethod
    def dashboard_url(self) -> str:
        """URL of the landing page for this role."""

    @abstractmethod
    def visible_complaints(self, user):
        """QuerySet of complaints the user may see."""

    @abstractmethod
    def can_view_complaint(self, user, complaint) -> bool:
        """Whether ``user`` may open ``complaint``."""

    def can_manage_complaints(self) -> bool:
        return False

    def navigation(self) -> list[dict]:
        """Menu items shown in the top navigation bar for this role."""
        return []


class CitizenPolicy(RolePolicy):
    role_name = "Citizen"

    def dashboard_url(self) -> str:
        return reverse("complaints:citizen_dashboard")

    def visible_complaints(self, user):
        from complaints.models import Complaint

        return Complaint.objects.for_citizen(user)

    def can_view_complaint(self, user, complaint) -> bool:
        return complaint.citizen_id == user.pk

    def navigation(self) -> list[dict]:
        return [
            {"label": "Dashboard", "url": reverse("complaints:citizen_dashboard"), "icon": "speedometer2", "key": "dashboard"},
            {"label": "New Complaint", "url": reverse("complaints:create"), "icon": "plus-circle", "key": "create"},
            {"label": "My Complaints", "url": reverse("complaints:my_list"), "icon": "list-check", "key": "my_list"},
            {"label": "Track", "url": reverse("complaints:track"), "icon": "search", "key": "track"},
        ]


class AdministratorPolicy(RolePolicy):
    role_name = "Administrator"

    def dashboard_url(self) -> str:
        return reverse("complaints:admin_dashboard")

    def visible_complaints(self, user):
        from complaints.models import Complaint

        return Complaint.objects.all()

    def can_view_complaint(self, user, complaint) -> bool:
        return True

    def can_manage_complaints(self) -> bool:
        return True

    def navigation(self) -> list[dict]:
        return [
            {"label": "Dashboard", "url": reverse("complaints:admin_dashboard"), "icon": "speedometer2", "key": "dashboard"},
            {"label": "Complaints", "url": reverse("complaints:manage_list"), "icon": "inboxes", "key": "manage_list"},
            {"label": "Departments", "url": reverse("departments:list"), "icon": "building", "key": "departments"},
            {"label": "Categories", "url": reverse("complaints:category_list"), "icon": "tags", "key": "categories"},
            {"label": "Citizens", "url": reverse("accounts:citizen_list"), "icon": "people", "key": "citizens"},
            {"label": "Reports", "url": reverse("reports:index"), "icon": "bar-chart-line", "key": "reports"},
        ]


_POLICIES: dict[str, RolePolicy] = {}


def get_policy(user) -> RolePolicy:
    """Return the shared policy instance that matches ``user.role``."""
    from accounts.models import Role

    if not _POLICIES:
        _POLICIES[Role.CITIZEN] = CitizenPolicy()
        _POLICIES[Role.ADMINISTRATOR] = AdministratorPolicy()
    return _POLICIES[user.role]
