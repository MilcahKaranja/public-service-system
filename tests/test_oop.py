"""Tests that document the OOP design: abstraction, inheritance, polymorphism, encapsulation."""

import pytest

from accounts.models import Administrator, Citizen, Role, User
from accounts.roles import AdministratorPolicy, CitizenPolicy, RolePolicy
from complaints.models import Status
from complaints.states import ComplaintState, InProgressState, PendingState, ResolvedState
from core.exceptions import InvalidStatusTransition, ServiceError, UnauthorizedComplaintAccess
from core.models import ActivatableModel, TimeStampedModel
from core.notifications import CompositeNotifier, InAppNotifier, LogNotifier, Notifier
from departments.models import Department


class RecordingNotifier(Notifier):
    channel_name = "test"

    def __init__(self):
        self.sent = []

    def send(self, recipient, message, complaint=None):
        self.sent.append((recipient, message, complaint))


def test_abstract_classes_cannot_be_instantiated():
    for abstract in (ComplaintState, RolePolicy, Notifier):
        with pytest.raises(TypeError):
            abstract()


def test_state_registry_and_polymorphism():
    states = ComplaintState.all_states()
    assert [type(s) for s in states] == [PendingState, InProgressState, ResolvedState]
    assert {s.code for s in states} == {s.value for s in Status}
    assert len({s.badge for s in states}) == 3  # each state renders differently
    assert ComplaintState.for_status("RESOLVED") == ResolvedState()
    with pytest.raises(InvalidStatusTransition):
        ComplaintState.for_status("UNKNOWN")


def test_transition_rules():
    assert PendingState().can_transition_to(Status.IN_PROGRESS)
    assert InProgressState().can_transition_to(Status.RESOLVED)
    assert not ResolvedState().can_transition_to(Status.PENDING)


@pytest.mark.django_db
def test_proxy_inheritance_forces_role(db):
    c = Citizen(email="p@example.org", full_name="Proxy Person", role=Role.ADMINISTRATOR, is_staff=True)
    c.set_password("x")
    c.save()
    assert c.role == Role.CITIZEN and not c.is_staff
    a = Administrator(email="a@example.org", full_name="Admin Person")
    a.set_password("x")
    a.save()
    assert a.role == Role.ADMINISTRATOR and a.is_staff
    assert isinstance(c, User) and isinstance(a, User)
    assert list(Citizen.objects.all()) == [User.objects.get(pk=c.pk)]


@pytest.mark.django_db
def test_role_policy_polymorphism(citizen, admin_user):
    assert isinstance(citizen.policy, CitizenPolicy)
    assert isinstance(admin_user.policy, AdministratorPolicy)
    assert citizen.get_dashboard_url() != admin_user.get_dashboard_url()
    assert not citizen.policy.can_manage_complaints() and admin_user.policy.can_manage_complaints()
    assert len(admin_user.policy.navigation()) > len(citizen.policy.navigation())


@pytest.mark.django_db
def test_visible_complaints_by_role(submit, citizen, other_citizen, admin_user):
    a = submit(citizen)
    b = submit(other_citizen)
    assert list(citizen.visible_complaints()) == [a]
    assert set(admin_user.visible_complaints()) == {a, b}
    assert citizen.can_view_complaint(a) and not citizen.can_view_complaint(b)
    assert admin_user.can_view_complaint(b)


def test_inheritance_of_base_models():
    assert issubclass(Department, ActivatableModel) and issubclass(ActivatableModel, TimeStampedModel)
    assert TimeStampedModel._meta.abstract and ActivatableModel._meta.abstract


@pytest.mark.django_db
def test_encapsulated_activation(departments):
    d = departments["Water Services"]
    assert d.toggle_active() is False
    d.refresh_from_db()
    assert not d.is_active
    assert Department.objects.active().count() == 4


@pytest.mark.django_db
def test_notifier_injection_and_composite(categories, citizen):
    from complaints.services import ComplaintSubmissionService

    recorder = RecordingNotifier()
    composite = CompositeNotifier([recorder, LogNotifier()])
    assert composite.channels == ["test", "log"]
    complaint = ComplaintSubmissionService(composite).submit(
        citizen,
        {"title": "Test title", "description": "Long enough description", "category": categories["roads"], "location": "Here"},
    )
    assert recorder.sent[0][0] == citizen and recorder.sent[0][2] == complaint


@pytest.mark.django_db
def test_in_app_notifier(citizen):
    InAppNotifier().send(citizen, "Hello")
    assert citizen.notifications.get().message == "Hello"


def test_exception_hierarchy():
    err = InvalidStatusTransition()
    assert isinstance(err, ServiceError) and str(err) == InvalidStatusTransition.default_message
    assert str(ServiceError("custom")) == "custom"
    from django.core.exceptions import PermissionDenied

    assert issubclass(UnauthorizedComplaintAccess, PermissionDenied)
