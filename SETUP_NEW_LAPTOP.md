# Setting up CitizenConnect on another laptop (Windows)

About 15 minutes. The result: the same app, with the same users, complaints and history as on the original laptop.

## 1. Install two programs (skip any already installed)

1. **Python 3.12 or newer** from https://www.python.org/downloads/
   On the first installer screen, tick **"Add python.exe to PATH"**.
2. **XAMPP** from https://www.apachefriends.org/ into the default folder `C:\xampp`.

## 2. Copy the project folder

Use one of these:

- **OneDrive (easiest):** sign in to the same OneDrive account on the new laptop and wait for the
  `public_service_system` folder to finish syncing.
- **USB or zip:** copy the whole `public_service_system` folder to the new laptop.

Then **delete the `.venv` folder** inside the copied project if it is there. It only works on the
laptop that created it; the setup script builds a fresh one.

## 3. Start MySQL

Open the **XAMPP Control Panel** and click **Start** next to **MySQL**.

## 4. Run the setup (once)

Double-click **`setup_xampp.bat`** in the project folder. It:

1. creates the Python environment and installs the packages,
2. creates `.env` if it is missing,
3. creates the `public_service_db` database in MySQL,
4. builds the tables and loads all data from `migration\data.json`.

Wait for **"Setup complete"**.

## 5. Run the app (every time)

1. Start **MySQL** in the XAMPP Control Panel.
2. Double-click **`run_server.bat`**.
3. Open http://127.0.0.1:8000/

Log in with the same accounts and passwords as on the original laptop.

## If something goes wrong

| Message | Fix |
|---|---|
| Python 3.12 or newer is not installed | Install Python and tick "Add python.exe to PATH", then run the setup again. |
| Could not reach MySQL | Start MySQL in the XAMPP Control Panel, then run the setup again. |
| MySQL will not start in XAMPP | Port 3306 is in use by another MySQL. Stop that service, or change the port in XAMPP and in `.env` (`PSR_DB_PORT`). |
| `run_server.bat` says "Run setup_xampp.bat first" | Run `setup_xampp.bat` once. |
| Data or login errors after copying `.venv` | Delete `.venv` and run `setup_xampp.bat` again. |

## Note on the data file

`migration\data.json` was exported from the original laptop on 15 December 2026 and holds all users,
departments, categories, complaints, status history and notifications at that moment. The previous
version of the file is kept as `migration\data_original_backup.json`.
