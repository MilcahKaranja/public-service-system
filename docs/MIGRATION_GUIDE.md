# Moving CitizenConnect to another computer (XAMPP / MariaDB)

This guide moves the system, with all its current data, to a new Windows computer that uses XAMPP's MySQL (MariaDB) database instead of the bundled SQLite file.

Tested with XAMPP's MariaDB 10.4.32, Python 3.12 and Django 5.2. All 161 automated tests pass on both MariaDB and SQLite.

## What the new computer needs

| Software | Notes |
|---|---|
| XAMPP | Any 8.x version. Only the **MySQL** module is used. Apache is not needed. |
| Python 3.12 or newer | From https://www.python.org/downloads/. Tick **"Add python.exe to PATH"** during install. |
| Internet (once) | For the first setup only, to download the Python packages. |

## Quick setup (recommended)

1. Unzip `public_service_system_migration.zip`, for example to `C:\public_service_system`.
2. Open the **XAMPP Control Panel** and click **Start** next to **MySQL**.
3. Double-click **`setup_xampp.bat`** in the unzipped folder. It does the following:
   - creates the Python environment (`.venv`) and installs the packages;
   - creates `.env` from `.env.example`;
   - creates the database `public_service_db` in XAMPP;
   - creates the tables;
   - loads all migrated data (users, departments, categories, complaints, status history and notifications).
4. Double-click **`run_server.bat`** and open http://127.0.0.1:8000/.

You can log in with the same accounts as on the old computer. The demo accounts are for local demonstration only:

| Role | Email | Password |
|---|---|---|
| Administrator | admin@demo.local | DemoAdmin#2026 |
| Citizen | amina@demo.local | DemoCitizen#2026 |

## Alternative: import through phpMyAdmin

Use this route if you prefer XAMPP's web interface.

1. Start **MySQL** and **Apache** in XAMPP, then open http://localhost/phpmyadmin.
2. Open the **Import** tab and choose `migration\public_service_db.sql`, then click **Import**. This creates the `public_service_db` database with all tables and data.
3. In the project folder, run:

   ```bat
   py -3.12 -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   copy .env.example .env
   .venv\Scripts\python manage.py migrate
   ```

   `migrate` reports "No migrations to apply" because the tables are already there.
4. Run `run_server.bat`.

Do **not** use both routes on the same database. The SQL import drops and recreates `public_service_db`.

## Files in the `migration` folder

| File | Purpose |
|---|---|
| `data.json` | All application data in Django's portable format. `setup_xampp.bat` loads it. It works with any database Django supports. |
| `public_service_db.sql` | A full MariaDB dump (tables and data) for phpMyAdmin import. |

## Database settings (`.env`)

| Setting | Default | Meaning |
|---|---|---|
| `PSR_DB_ENGINE` | `mysql` | `mysql` uses XAMPP MariaDB/MySQL. `sqlite` uses `db.sqlite3`. |
| `PSR_DB_NAME` | `public_service_db` | Database name |
| `PSR_DB_USER` | `root` | XAMPP's default user |
| `PSR_DB_PASSWORD` | *(empty)* | XAMPP's root account has no password by default. Set this if yours does. |
| `PSR_DB_HOST` / `PSR_DB_PORT` | `127.0.0.1` / `3306` | Change the port if XAMPP's MySQL uses a different one. |

## How XAMPP's MariaDB 10.4 is supported

Django 5.2 officially requires MariaDB 10.5 or newer, but XAMPP 8.x ships MariaDB 10.4. The project includes a thin database backend, `config/mariadb/`, that makes it work:

- It accepts MariaDB 10.4 at connection time.
- It turns off `INSERT ... RETURNING`, which MariaDB only added in 10.5.
- It uses **PyMySQL**, a pure-Python driver, so no C compiler is needed on the new computer.

XAMPP also does not load MySQL's time-zone tables. Because of this, date filters and the monthly chart use plain datetime ranges (`core/dates.py`) instead of database time-zone functions. They give the same results on every database.

Case-insensitive uniqueness of department and category names is enforced by MariaDB's case-insensitive `utf8mb4_general_ci` collation together with the unique column index. The forms also check it.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Can't connect to MySQL server on '127.0.0.1'` | Start MySQL in the XAMPP Control Panel. |
| `Access denied for user 'root'` | Set `PSR_DB_PASSWORD` in `.env`. |
| MySQL will not start in XAMPP (port 3306 busy) | Another MySQL is running. Stop it, or change XAMPP's port and `PSR_DB_PORT`. |
| `'py' is not recognized` | Reinstall Python with "Add python.exe to PATH" ticked. |
| `pip install` fails | Check the internet connection and run `setup_xampp.bat` again. It is safe to rerun. |

## Running the tests on MariaDB

```bat
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m pytest
```

With `PSR_DB_ENGINE=mysql`, the tests create and drop a separate `test_public_service_db` database. Your data is not touched.
