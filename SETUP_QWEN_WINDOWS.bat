@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements-model.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" prepare_model.py
if errorlevel 1 goto fail
".venv\Scripts\python.exe" verify_offline.py --qwen
if errorlevel 1 goto fail
echo Setup finished. Open START_WINDOWS.bat and select Include local Qwen pilot draft.
pause
exit /b 0
:fail
echo Setup did not finish. The message above identifies the failed step.
pause
exit /b 1
