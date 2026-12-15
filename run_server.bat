@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup_xampp.bat first.
  pause
  exit /b 1
)
echo Make sure MySQL is running in the XAMPP Control Panel.
echo Open http://127.0.0.1:8000/  (press Ctrl+C to stop)
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
pause
