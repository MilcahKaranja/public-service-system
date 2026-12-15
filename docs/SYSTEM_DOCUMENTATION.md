# System Documentation

## 1. Architecture

The system is a server-rendered Django web application with a layered design:

| Layer | Responsibility | Examples |
|---|---|---|
| Presentation | HTML templates (Bootstrap 5), CSS, JavaScript, Chart.js | `templates/`, `static/css/app.css`, `static/js/app.js` |
| Request handling | Class-based views, URL routing, permission mixins | `*/views.py`, `*/urls.py`, `core/permissions.py` |
| Validation | Django forms and model forms | `*/forms.py` |
| Business logic | Service classes, state objects, role policies, reports | `complaints/services.py`, `complaints/states.py`, `accounts/roles.py`, `reports/reports.py` |
| Data | Django ORM models, migrations, SQLite | `*/models.py`, `*/migrations/`, `db.sqlite3` |

The front-end libraries (Bootstrap, Bootstrap Icons, Chart.js) are stored in `static/vendor/`, so the application runs without internet access and without paid services.

## 2. Application modules

| App | Purpose |
|---|---|
| `config` | Settings, root URLs, WSGI/ASGI |
| `core` | Shared abstract models, exceptions, permissions, notifications, home page, error pages, `seed_demo` command |
| `accounts` | Custom user model, citizen/administrator roles, registration, login, profile, password change, citizen management, `create_admin` command |
| `departments` | Department CRUD, activation and protected deletion |
| `complaints` | Categories, complaints, status history, reference generation, lifecycle states, services, statistics, dashboards, tracking |
| `reports` | Report classes, date filtering, print view, CSV/JSON export |

## 3. Database models

### User (`accounts.User`, table `accounts_user`)
| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| email | EmailField | unique, used to log in, stored in lower case |
| full_name | CharField(150) | |
| phone_number | CharField(20) | optional, validated |
| password | CharField | PBKDF2-SHA256 salted hash (never plain text) |
| role | CITIZEN / ADMINISTRATOR | indexed |
| is_active | Boolean | account status |
| is_staff, is_superuser | Boolean | Django admin access (administrators only) |
| date_joined | DateTime | registration date |
| last_login, updated_at | DateTime | |

`Citizen` and `Administrator` are proxy models over the same table.

### Department (`departments.Department`)
| Field | Notes |
|---|---|
| name | unique (also case-insensitively) |
| description, contact_email, contact_phone | optional |
| is_active | active status |
| created_at, updated_at | inherited from `TimeStampedModel` |

### Category (`complaints.Category`)
name (unique), code (slug, unique), description, icon, default_department (FK → Department, SET_NULL), is_active, timestamps.

### Complaint (`complaints.Complaint`)
| Field | Notes |
|---|---|
| reference | unique, generated as `PSR-YYYY-NNNNN`, not editable |
| title, description, location | required |
| category | FK → Category (PROTECT) |
| citizen | FK → User (PROTECT) |
| department | FK → Department (PROTECT), nullable until assigned |
| status | PENDING / IN_PROGRESS / RESOLVED (CheckConstraint) |
| resolution_details | required when RESOLVED (CheckConstraint) |
| created_at (submission date), updated_at (last update), resolved_at | |

### ComplaintStatusHistory (`complaints.ComplaintStatusHistory`)
complaint (FK, CASCADE), event (SUBMITTED / STATUS_CHANGE / ASSIGNMENT / NOTE), previous_status, new_status, remarks, updated_by (FK → User, SET_NULL), timestamp. Entries cannot be edited once saved.

### Notification (`core.Notification`)
recipient (FK → User), complaint (FK, optional), message, is_read, timestamps.

## 4. Entity relationships

```
                 ┌──────────────┐
                 │  Department  │◄───────────── default_department ─────┐
                 └──────┬───────┘                                       │
                        │ 1                                             │
                        │ assigned to (0..1)                     ┌──────┴─────┐
                        ▼ *                                      │  Category  │
┌────────┐ 1     * ┌────────────┐ *                        1     └────────────┘
│  User  │────────►│ Complaint  │◄──────────────────────────────────┘
│(Citizen)│submits └─────┬──────┘
└───┬────┘               │ 1
    │                    │
    │ updated_by         ▼ *
    └──────────► ┌──────────────────────┐
     (Admin)  *  │ComplaintStatusHistory│
                 └──────────────────────┘
User 1 ──── * Notification * ──── 0..1 Complaint
```

- A citizen has many complaints; a complaint belongs to exactly one citizen.
- A complaint has one category and at most one assigned department.
- A complaint has many history entries; each entry records the administrator (or citizen, for submission) responsible.
- Deleting a department, category or citizen that is referenced by complaints is blocked (`PROTECT`).

## 5. User roles

| Capability | Anonymous | Citizen | Administrator |
|---|:-:|:-:|:-:|
| Home page | ✔ | ✔ | ✔ |
| Register / log in | ✔ | – | – |
| Submit complaint | – | ✔ | ✘ |
| View own complaints / track / history | – | ✔ (own only) | ✔ (all) |
| Profile, password change, notifications | – | ✔ | ✔ |
| Admin dashboard, all complaints, assign, status, resolve | – | ✘ | ✔ |
| Departments, categories, citizens, reports | – | ✘ | ✔ |

Role checks are enforced on the server by `CitizenRequiredMixin` / `AdministratorRequiredMixin` (HTTP 403 otherwise). Anonymous users are redirected to the login page. Registration always creates a `Citizen`; administrators are created only with `create_admin`, `createsuperuser` or `seed_demo`.

## 6. Complaint workflow

```
           submit (citizen)
                │
                ▼
          ┌──────────┐   assign department + start   ┌─────────────┐  resolve (details required)  ┌──────────┐
          │ PENDING  │──────────────────────────────►│ IN_PROGRESS │─────────────────────────────►│ RESOLVED │
          └──────────┘◄──────────────────────────────└─────────────┘◄─────────────────────────────└──────────┘
                │            back to review                               re-open                      ▲
                └──────────────────────── resolve directly (details required) ─────────────────────────┘
```

1. The citizen submits the form. `ComplaintForm` validates it, then `ComplaintSubmissionService.submit()` checks the role and fields, generates the reference (retrying on collision), saves with status PENDING, writes a SUBMITTED history entry, and notifies the citizen and the administrators.
2. The administrator opens the complaint and submits the management form. `ComplaintWorkflowService.update()` runs in one transaction: it assigns the department (writing an ASSIGNMENT entry), changes the status through the state objects (writing a STATUS_CHANGE entry), or records a remark (writing a NOTE entry).
3. The rules are enforced by the state classes:
   - Moving to IN_PROGRESS requires an assigned department.
   - Moving to RESOLVED requires resolution details. This is also enforced by a database constraint.
   - RESOLVED can only be re-opened to IN_PROGRESS.
4. Every change notifies the citizen. The citizen sees the status tracker, assigned department, timeline and resolution details on the complaint page.

## 7. Dashboards and reports

`ComplaintStatistics` (`complaints/statistics.py`) computes every number with aggregate ORM queries: status counts, resolution rate, counts by category and department, and a six-month trend. Nothing is hard-coded. The dashboards pass chart data to Chart.js with Django's `json_script` filter, which is safe against script injection.

Reports (`reports/reports.py`) use the same statistics with an optional date range (`ReportPeriod`). They can be shown on screen, opened in a print-friendly page, or exported as CSV or JSON.

## 8. Security

| Threat | Protection |
|---|---|
| Password theft | PBKDF2-SHA256 salted hashing; Django password validators (length, common, numeric, similarity); hashes never rendered |
| Privilege escalation | No role field in any user-facing form; proxy `Citizen.save()` forces the role; admin pages are protected by `AdministratorRequiredMixin` |
| Viewing other citizens' complaints (IDOR) | `ComplaintDetailView.get_object()` checks `user.can_view_complaint()` (403). Lists and tracking only query `user.visible_complaints()`. The confirmation page is filtered by owner (404). |
| CSRF | `CsrfViewMiddleware` enabled; every POST form has `{% csrf_token %}`; logout and all state changes are POST-only; tested with `enforce_csrf_checks=True` |
| SQL injection | Only the Django ORM with parameterised queries; no raw SQL; tested with an injection string |
| XSS | Template auto-escaping; `format_html` in template tags; chart data through `json_script` |
| CSV formula injection | `CSVExporter._safe()` prefixes cells that start with `=`, `+`, `-` or `@` |
| Clickjacking | `X_FRAME_OPTIONS = "DENY"` |
| Session hijacking | HttpOnly, SameSite=Lax cookies; 8-hour session; session key rotated on login; secure cookies with `PSR_SECURE_COOKIES=True` |
| Deactivated accounts | Cannot log in (`is_active` checked by Django and by the role mixins) |
| Secrets | Secret key read from `PSR_SECRET_KEY`; no production credentials in code; demo credentials only through `seed_demo` |

`python manage.py check --deploy` warns about HSTS, SSL redirect and secure cookies. These need HTTPS, which local development does not have. Set `PSR_DEBUG=False`, `PSR_SECURE_COOKIES=True` and a real `PSR_SECRET_KEY` when deploying behind HTTPS.
