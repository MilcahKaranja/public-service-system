# Public Service Request and Complaint Management System

**CitizenConnect** is a web application that lets citizens report public service problems (uncollected garbage, damaged roads, broken streetlights, water supply interruptions, delayed services) and lets administrators assign, manage, track and resolve them.

It was built as an **OOP-1 academic project** in Python and Django. The object-oriented design is explained in [docs/OOP_DOCUMENTATION.md](docs/OOP_DOCUMENTATION.md).

## BIT223 final project submission

**Student:** Milcah Karanja · Africa International University, School of Computing and Emerging Technologies (SCET)

| Deliverable | File |
|---|---|
| Source code | this repository (apps: `accounts`, `complaints`, `core`, `departments`, `reports`) |
| PowerPoint presentation | [docs/BIT223_CitizenConnect_Final_Presentation.pptx](docs/BIT223_CitizenConnect_Final_Presentation.pptx) |
| UML class diagram | [docs/UML_Class_Diagram.pdf](docs/UML_Class_Diagram.pdf) · [PNG](docs/UML_Class_Diagram.png) |
| Speaker notes | [docs/CitizenConnect_Speaker_Notes.pdf](docs/CitizenConnect_Speaker_Notes.pdf) |
| OOP documentation | [docs/OOP_DOCUMENTATION.md](docs/OOP_DOCUMENTATION.md) |
| Testing report | [docs/TESTING_REPORT.md](docs/TESTING_REPORT.md) |
| Setup on another computer (XAMPP MySQL) | [SETUP_NEW_LAPTOP.md](SETUP_NEW_LAPTOP.md) |

![UML class diagram](docs/UML_Class_Diagram.png)

## Objectives

1. Give citizens a simple way to submit complaints about public services.
2. Give every complaint a unique reference (for example `PSR-2026-00001`) so it can be searched and tracked.
3. Let administrators review complaints, assign them to departments, update their status and record how they were resolved.
4. Keep an audit trail of every change so citizens can see the progress of their complaint.
5. Give administrators real-time statistics and reports to support decision-making.

## Main features

| Citizens | Administrators |
|---|---|
| Register, log in, log out | Administration dashboard with live statistics and charts |
| Personal dashboard with statistics | View, search and filter all complaints (category, status, department, date) |
| Submit complaints (category, location, description) | Assign complaints to departments |
| Unique reference generated automatically | Change status: Pending → In Progress → Resolved (and re-open) |
| View, search and filter their own complaints | Record remarks and mandatory resolution details |
| Track a complaint by reference | Manage departments (add, edit, activate/deactivate, protected delete) |
| See status history, assigned department and resolution | Manage complaint categories |
| In-app notifications for every update | View registered citizens; activate/deactivate accounts |
| Update profile and change password | Reports by status, category and department with date filter, print view, CSV/JSON export |

## Technologies

- Python 3.12 (also works on 3.13/3.14), Django 5.2 (ORM, authentication, forms, migrations)
- SQLite database (file `db.sqlite3`; data persists across restarts)
- HTML5, CSS3, JavaScript, Bootstrap 5.3, Bootstrap Icons, Chart.js 4 (all stored locally in `static/vendor/`, so the app works offline)
- pytest, pytest-django, Django test client, Playwright (browser tests using the installed Edge/Chrome)

## Installation

Run these commands from the `public_service_system` folder.

### 1. Create and activate a virtual environment

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create the database

```bash
python manage.py migrate
```

### 4. Create an administrator

Option A: create your own administrator. You will be prompted for a password, which is not echoed:

```bash
python manage.py create_admin --email you@example.org --name "Your Name"
```

For non-interactive use, set the `PSR_ADMIN_PASSWORD` environment variable and add `--no-input`. Django's standard `python manage.py createsuperuser` also creates an administrator.

Option B: load demonstration data. This creates departments, categories, an administrator, three citizens and nine complaints in different states:

```bash
python manage.py seed_demo
```

| Demo role | Email | Password |
|---|---|---|
| Administrator | `admin@demo.local` | `DemoAdmin#2026` |
| Citizen | `amina@demo.local` | `DemoCitizen#2026` |
| Citizen | `brian@demo.local`, `carol@demo.local` | `DemoCitizen#2026` |

These credentials are for **local demonstration only**. They exist only if you run `seed_demo`, and running it again does not create duplicates. Do not run `seed_demo` on a production database.

### 5. Start the application

```bash
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

## Running the tests

```bash
pytest                    # all 161 tests (browser tests are skipped if Playwright/Edge/Chrome are missing)
pytest -m "not browser"   # fast tests only (158)
pytest -m browser         # real-browser end-to-end tests (desktop + Android-sized viewport)
```

The browser tests save screenshots to `docs/screenshots/`. To choose a browser, set `PSR_BROWSER_CHANNEL` to `msedge` or `chrome`.

## Configuration (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `PSR_SECRET_KEY` | development key | **Set this in production.** |
| `PSR_DEBUG` | `True` | Set to `False` in production. |
| `PSR_ALLOWED_HOSTS` | `127.0.0.1,localhost,testserver` | Comma-separated host names. |
| `PSR_SECURE_COOKIES` | `False` | Set to `True` when served over HTTPS. |
| `PSR_DB_PATH` | `db.sqlite3` | Location of the SQLite database. |
| `PSR_TIME_ZONE` | `Africa/Nairobi` | Display time zone. |

## Documentation

- [docs/OOP_DOCUMENTATION.md](docs/OOP_DOCUMENTATION.md): OOP principles and where they are implemented
- [docs/SYSTEM_DOCUMENTATION.md](docs/SYSTEM_DOCUMENTATION.md): architecture, models, workflow, security
- [docs/USER_GUIDE.md](docs/USER_GUIDE.md): how to use the system
- [docs/TESTING_REPORT.md](docs/TESTING_REPORT.md): tests, results, bugs found and fixed
- [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md): source code layout

## Moving to another computer (XAMPP MySQL/MariaDB)

See [docs/MIGRATION_GUIDE.md](docs/MIGRATION_GUIDE.md). In short: start MySQL in XAMPP, run `setup_xampp.bat`, then `run_server.bat`.
