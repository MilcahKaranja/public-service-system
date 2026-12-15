# Object-Oriented Programming in the Public Service Complaint System

This document explains how the main OOP principles are used in the project. For each principle it names the exact classes, methods and files, so every claim can be checked in the source code during a presentation. The tests in `tests/test_oop.py` exercise these design decisions directly.

The design follows one rule: **business rules live in classes, not in views.** The views (request handling) call services (business logic), the services use domain objects (models, states, policies), and the templates only display results.

```
Browser ──► View (CBV) ──► Service class ──► Model / State / Policy objects ──► Database (ORM)
                  │                │
                  │                └──► Notifier objects (in-app, log, email)
                  └──► Form classes (validation)
```

---

## 1. Classes and objects

| Concept in the problem | Class | File |
|---|---|---|
| User (base account) | `User` | `accounts/models.py` |
| Citizen | `Citizen` (proxy of `User`) | `accounts/models.py` |
| Administrator | `Administrator` (proxy of `User`) | `accounts/models.py` |
| Complaint | `Complaint` | `complaints/models.py` |
| Complaint category | `Category` | `complaints/models.py` |
| Department | `Department` | `departments/models.py` |
| Complaint status history | `ComplaintStatusHistory` | `complaints/models.py` |
| Complaint status (lifecycle) | `ComplaintState`, `PendingState`, `InProgressState`, `ResolvedState` | `complaints/states.py` |
| Complaint reference | `ReferenceGenerator`, `ComplaintReference` | `complaints/reference.py` |
| Complaint services | `ComplaintService`, `ComplaintSubmissionService`, `ComplaintWorkflowService` | `complaints/services.py` |
| Statistics | `ComplaintStatistics` | `complaints/statistics.py` |
| Reports | `BaseReport`, `StatusSummaryReport`, `CategoryReport`, `DepartmentReport`, `ComplaintRegisterReport`, `ReportPeriod`, `ReportRegistry` | `reports/reports.py` |
| Report export | `ReportExporter`, `CSVExporter`, `JSONExporter` | `reports/exporters.py` |
| Notifications | `Notifier`, `InAppNotifier`, `EmailNotifier`, `LogNotifier`, `CompositeNotifier`, `Notification` | `core/notifications.py`, `core/models.py` |
| Role behaviour | `RolePolicy`, `CitizenPolicy`, `AdministratorPolicy` | `accounts/roles.py` |
| Accounts logic | `AccountService` | `accounts/services.py` |
| Department logic | `DepartmentService` | `departments/services.py` |
| Errors | `ServiceError` and subclasses | `core/exceptions.py` |

**Objects at run time.** When a citizen submits a complaint, `ComplaintCreateView.form_valid()` creates a `ComplaintSubmissionService` object. That service creates a `ReferenceGenerator` object, which produces the reference string, and then a `Complaint` object, which the ORM saves as a row. A `ComplaintStatusHistory` object is also created. Finally a `CompositeNotifier` object sends messages through its child notifier objects.

---

## 2. Encapsulation

Encapsulation means keeping data together with the methods that are allowed to change it, and hiding internal details.

| Where | How |
|---|---|
| `ActivatableModel.activate()`, `deactivate()`, `toggle_active()` (`core/models.py`) | Departments and categories are switched on or off only through these methods. Callers never set `is_active` themselves. |
| `ComplaintWorkflowService.change_status()` (`complaints/services.py`) | The only supported way to change a complaint's status. It checks the transition, validates resolution details, saves, writes history and notifies the citizen in one transaction. No view sets `complaint.status` directly. |
| `Complaint.state`, `allowed_next_statuses`, `can_transition_to()` (`complaints/models.py`) | Read-only properties expose the lifecycle without exposing its rules. |
| `ComplaintStatusHistory.save()` | Raises `ValueError` if an existing record is saved again, so history is append-only. |
| `ReferenceGenerator._prefix`, `_year`, `_last_sequence()` | Internal state and a helper marked private with a leading underscore; read-only access through the `prefix` and `year` properties. |
| `ComplaintService._notifier` + `notifier` property; `ComplaintService._record()` | The notifier is injected once and read through a property; the history helper is internal. |
| `CompositeNotifier._notifiers` + `add()` + `channels` | The list of channels is private and changed only through `add()`. |
| `BaseReport.rows` (property caching `_rows`) | Rows are computed once and reused; callers cannot replace them. |
| `UserManager._create_user()` → `set_password()` | The raw password is never stored: the manager always hashes it (PBKDF2-SHA256). Forms never expose the hash. |
| `Citizen.save()` / `Administrator.save()` | The role is forced by the class, so it cannot be tampered with through a form. |
| Form classes (`ComplaintForm`, `ProfileForm`, `CitizenRegistrationForm`) | Only the permitted fields are accepted. `reference`, `status`, `citizen` and `role` are not form fields, so extra POST data is ignored (tested in `test_citizen_cannot_set_reference_status_or_department` and `test_registration_cannot_create_administrator`). |

---

## 3. Inheritance

| Parent | Children | Why it is meaningful |
|---|---|---|
| `TimeStampedModel` (abstract, `core/models.py`) | `Complaint`, `Notification`, `ActivatableModel` | Every record that needs `created_at`/`updated_at` gets them, plus the `age` property, without repeating code. |
| `ActivatableModel(TimeStampedModel)` (abstract) | `Department`, `Category` | Both can be deactivated instead of deleted, and share the `active()`/`inactive()` queryset methods. This is a two-level inheritance chain. |
| `AbstractBaseUser`, `PermissionsMixin` (Django) | `User` | Reuses Django's secure password handling and permission system. |
| `User` | `Citizen`, `Administrator` (proxy models) | Same database table, but each subclass has its own manager (`CitizenManager`, `AdministratorManager`) and its own `save()` that forces the role. |
| `BaseUserManager` → `UserManager` | `CitizenManager`, `AdministratorManager` | The child managers override `get_queryset()` to return only their role. |
| `ComplaintState` (ABC) | `PendingState`, `InProgressState`, `ResolvedState` | Each state inherits `can_transition_to()`, the registry and equality, and adds its own rules. |
| `ComplaintService` | `ComplaintSubmissionService`, `ComplaintWorkflowService` | Both inherit notifier injection and the history-recording helper. |
| `BaseReport` (ABC) → `_BreakdownReport` | `CategoryReport`, `DepartmentReport` (and `StatusSummaryReport`, `ComplaintRegisterReport` directly from `BaseReport`) | `_BreakdownReport` adds shared row and totals logic for reports with the same columns. |
| `RoleRequiredMixin` (`core/permissions.py`) | `CitizenRequiredMixin`, `AdministratorRequiredMixin` | One `dispatch()` implementation enforces login and role; children only define `has_role()`. |
| `ComplaintListBase(ListView)` (`complaints/views.py`) | `MyComplaintListView`, `ComplaintManageListView` | Filtering, pagination and context are written once; children override `base_queryset()`. |
| `BootstrapFormMixin` (`core/forms.py`) | Nearly every form | Adds styling and error classes in `__init__`/`is_valid` for all forms. |
| `ServiceError(Exception)` | `InvalidStatusTransition`, `ResolutionDetailsRequired`, `InactiveDepartmentError`, `DepartmentInUseError`, `DuplicateAccountError`, ... | Views catch the parent once; tests check the exact child. |
| Django generic views | All views (`CreateView`, `ListView`, `DetailView`, `LoginView`, ...) | The views override only the hooks they need: `form_valid`, `get_queryset`, `get_context_data`. |

---

## 4. Abstraction

Abstraction means defining *what* an operation does separately from *how* it is done. Python's `abc` module is used where there are several real implementations of one idea.

| Abstract class (`ABC`) | Abstract methods | Why it is used |
|---|---|---|
| `ComplaintState` (`complaints/states.py`) | `on_enter()`, `citizen_message()` | The workflow service works with "a state" without knowing which. New statuses can be added as new classes. |
| `RolePolicy` (`accounts/roles.py`) | `dashboard_url()`, `visible_complaints()`, `can_view_complaint()` | Views and templates ask the user's policy instead of writing `if role == ...` everywhere. |
| `Notifier` (`core/notifications.py`) | `send()` | Services say "notify this user" and do not depend on how (database, email, log). |
| `BaseReport` (`reports/reports.py`) | `get_rows()` | The report page, print page and exporters handle any report the same way. |
| `_BreakdownReport` | `breakdown()` | Category and department reports differ only in their data source. |
| `ReportExporter` (`reports/exporters.py`) | `export()` | The export view picks an exporter by format and calls `response()`. |

Abstract classes cannot be instantiated, as `test_abstract_classes_cannot_be_instantiated` and `test_abstract_report_cannot_be_instantiated` show. Django abstract models (`TimeStampedModel`, `ActivatableModel` with `Meta.abstract = True`) are a second form of abstraction: they have no table of their own.

---

## 5. Polymorphism

Polymorphism means one call producing different behaviour depending on the object's class.

1. **Complaint states.** `ComplaintWorkflowService.change_status()` calls `target.validate_entry(...)`, `target.on_enter(...)` and `target.citizen_message(...)`:
   - `PendingState.on_enter()` clears `resolved_at`.
   - `InProgressState.validate_entry()` requires an assigned department; its message names the department.
   - `ResolvedState.validate_entry()` raises `ResolutionDetailsRequired` when details are missing; its `on_enter()` stores details and sets `resolved_at`.
   The `status_badge` template tag (`complaints/templatetags/complaint_tags.py`) also asks the state object for its `badge`, `icon` and `label`.
2. **Role policies.** `user.get_dashboard_url()`, `user.can_view_complaint(c)`, `user.visible_complaints()` and `policy.navigation()` give different results for `CitizenPolicy` and `AdministratorPolicy`. The navigation bar (`core/context_processors.py`) and the tracking page (`TrackComplaintView`) rely on this.
3. **Notifiers.** `CompositeNotifier.send()` loops over its children and calls `send()` on each one: `InAppNotifier` writes a `Notification` row, `LogNotifier` writes a log line, `EmailNotifier` sends an email. `CompositeNotifier` is itself a `Notifier`, so a group of notifiers can be used wherever one notifier is expected (Composite pattern).
4. **Reports and exporters.** `ReportRegistry.build_all()` returns different report objects. Templates call `report.rows` and `report.totals()` without knowing the class. `CSVExporter.export()` and `JSONExporter.export()` turn the same reports into different formats.
5. **Method overriding.** Examples: `Citizen.save()` and `Administrator.save()` override `User.save()`; `CitizenManager.get_queryset()` overrides it to filter by role; `has_role()` in the permission mixins; `base_queryset()` in the list views; `get_default_redirect_url()` in `SignInView`; `__str__`, `__eq__`, `__hash__`, `__repr__` and `__len__` on domain classes.

---

## 6. Constructors and methods

| Constructor | Purpose |
|---|---|
| `ComplaintService.__init__(self, notifier=None)` | Dependency injection: tests pass a recording notifier, while production uses `default_notifier()`. |
| `AccountService.__init__(self, notifier=None)` | Same pattern for account notifications. |
| `ReferenceGenerator.__init__(self, prefix=None, year=None)` | Reads the prefix from settings and defaults to the current year. The year is a parameter so yearly sequences can be tested. |
| `CompositeNotifier.__init__(self, notifiers=None)` | Copies the list so outside changes cannot affect it. |
| `BaseReport.__init__(self, period=None)` | Stores a `ReportPeriod` and initialises the row cache. |
| `ComplaintManageForm.__init__(self, *args, complaint, **kwargs)` | Limits status choices to allowed transitions and departments to active ones, and suggests the category's default department. |
| `BootstrapFormMixin.__init__` | Calls `super().__init__()` and then adds CSS classes, a cooperative multiple-inheritance constructor. |
| Django model construction | Model objects are built by the ORM or through manager methods such as `UserManager.create_user()`, `create_administrator()` and `create_superuser()`. |

Other method types used:

- **Class methods:** `ComplaintState.for_status()`, `ComplaintState.all_states()`, `ReferenceGenerator.parse()`, `ReportRegistry.get()`, `ReportRegistry.build_all()`.
- **Static methods:** `AccountService.email_in_use()`, `ComplaintWorkflowService._ensure_admin()`, `DepartmentService.delete()`.
- **`__init_subclass__`:** `ComplaintState.__init_subclass__` registers every new state class automatically.
- **Properties:** `Complaint.is_resolved`, `User.initials`, `Department.is_deletable`, `ReportPeriod.label`.
- **Value object:** `ComplaintReference` is a frozen `@dataclass`, which generates its own constructor.

---

## 7. Exception handling

All business errors live in one hierarchy (`core/exceptions.py`):

```
Exception
└── ServiceError                      (message attribute, default_message)
    ├── InvalidComplaintSubmission     invalid or incomplete complaint
    ├── InvalidStatusTransition        e.g. Resolved → Pending, unknown status, In Progress without department
    ├── ResolutionDetailsRequired      resolving without details
    ├── InactiveDepartmentError        assigning to a deactivated department
    ├── DepartmentInUseError           deleting a department that has complaints
    ├── DuplicateAccountError          registering an email that already exists
    └── ReferenceGenerationError       no unique reference after retries
PermissionDenied (Django)
└── UnauthorizedComplaintAccess        opening another citizen's complaint → HTTP 403
```

| Situation | Where it is raised | Where it is handled |
|---|---|---|
| Invalid submission | `ComplaintSubmissionService.validate()` | `ComplaintCreateView.form_valid()` adds the message to the form |
| Missing record | `get_object_or_404` / `DetailView.get_object` | Custom 404 page (`core.views.page_not_found_view`) |
| Duplicate account | `AccountService.register_citizen()` (also catches `IntegrityError` from a race) | `RegisterView.form_valid()` |
| Unauthorised access | `ComplaintDetailView.get_object()`, `RoleRequiredMixin.dispatch()` | Custom 403 page (`core.views.permission_denied_view`) |
| Invalid status change | `ComplaintState.for_status()`, `ComplaintWorkflowService.change_status()`, state `validate_entry()` | `ComplaintManageView.post()` shows an error message |
| Database errors | `IntegrityError` on a duplicate reference is caught in `ComplaintSubmissionService.submit()`, which retries up to 5 times; `ProtectedError` is converted to `DepartmentInUseError` in `DepartmentService.delete()`; `transaction.atomic()` rolls back partial changes | Service layer |
| Email failure | `EmailNotifier.send()` | Logged; the complaint workflow continues |

Database constraints back up the Python checks: a unique `reference`, a `CheckConstraint` that a resolved complaint must have resolution details, a `CheckConstraint` on valid statuses, case-insensitive unique names, and `on_delete=PROTECT` for departments, categories and citizens.

---

## 8. Collections

- **Lists:** `allowed_next` tuples; `ComplaintState.all_states()` returns a list of state objects; report `rows` are lists of lists; `CompositeNotifier._notifiers` is a list of objects; `ComplaintWorkflowService.update()` returns a list of change descriptions.
- **Dictionaries:** the `ComplaintState._registry` maps a status code to a class; `accounts.roles._POLICIES` maps a role to a policy object; `ReportRegistry._reports` and `EXPORTERS` map keys to classes; `ComplaintStatistics.status_counts()` returns a dict; `Citizen.complaint_summary` and `Department.workload()` build dicts from query results.
- **OrderedDict:** `ComplaintStatistics.monthly_trend()` keeps months in calendar order for the chart.
- **Sets:** the allowed status choices in `ComplaintManageForm` (`{complaint.status, *allowed_next}`) and the link crawler in `tests/test_pages.py`.
- **QuerySets:** `ComplaintQuerySet` adds chainable methods (`for_citizen()`, `open()`, `resolved()`, `search()`, `with_related()`).
- **Sorting with key functions:** `by_category()` and `by_department()` sort by `(-total, name)`.

---

## 9. Quick demonstration script (for the presentation)

```bash
python manage.py shell
```

```python
from complaints.states import ComplaintState
[s.label for s in ComplaintState.all_states()]           # polymorphic state objects
ComplaintState.for_status("PENDING").allowed_next         # transition rules

from accounts.models import User
u = User.objects.get(email="amina@demo.local")
type(u.policy).__name__, u.get_dashboard_url()            # CitizenPolicy, /complaints/dashboard/

from reports.reports import ReportRegistry, ReportPeriod
for r in ReportRegistry.build_all(ReportPeriod()):        # same interface, different reports
    print(r.title, r.totals())

from core.notifications import Notifier
Notifier()                                                # TypeError: abstract class
```
