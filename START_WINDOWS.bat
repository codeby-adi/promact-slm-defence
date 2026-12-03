@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" web_app.py
  if errorlevel 1 pause
  exit /b
)
where py >nul 2>nul
if errorlevel 1 (
  python web_app.py
) else (
  py -3 web_app.py
)
if errorlevel 1 pause
