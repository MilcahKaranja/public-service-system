@echo off
setlocal
cd /d "%~dp0"
echo === CitizenConnect: setup on XAMPP MariaDB ===

rem 1. Find Python 3.12+
set "PY="
py -3.12 --version >nul 2>&1 && set "PY=py -3.12"
if not defined PY ( py -3 --version >nul 2>&1 && set "PY=py -3" )
if not defined PY ( python --version >nul 2>&1 && set "PY=python" )
if not defined PY (
  echo [ERROR] Python 3.12 or newer is not installed. Get it from https://www.python.org/downloads/
  echo         Tick "Add python.exe to PATH" during install, then run this file again.
  goto :fail
)
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)" || (
  echo [ERROR] Python 3.12 or newer is required.
  goto :fail
)

rem 2. Virtual environment and packages
if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  %PY% -m venv .venv || goto :fail
)
echo Installing packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :fail

rem 3. Settings file
if not exist ".env" copy ".env.example" ".env" >nul && echo Created .env from .env.example

rem 4. Database (XAMPP MySQL must be started in the XAMPP Control Panel)
set "MYSQL=C:\xampp\mysql\bin\mysql.exe"
if exist "%MYSQL%" (
  "%MYSQL%" -uroot -e "CREATE DATABASE IF NOT EXISTS public_service_db CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;" || (
    echo [ERROR] Could not reach MySQL. Start MySQL in the XAMPP Control Panel, then run this file again.
    echo         If root has a password, create the database in phpMyAdmin and set PSR_DB_PASSWORD in .env.
    goto :fail
  )
) else (
  echo [NOTE] %MYSQL% not found. Create database public_service_db in phpMyAdmin
  echo        with collation utf8mb4_general_ci, then press a key.
  pause
)

rem 5. Tables and data
".venv\Scripts\python.exe" manage.py migrate --noinput || goto :fail
echo Loading the migrated data (complaints, users, departments, history)...
".venv\Scripts\python.exe" manage.py loaddata migration\data.json || goto :fail
".venv\Scripts\python.exe" manage.py check || goto :fail

echo.
echo === Setup complete. Start the app with run_server.bat ===
pause
exit /b 0

:fail
echo.
echo Setup stopped. Fix the error above and run setup_xampp.bat again.
pause
exit /b 1
