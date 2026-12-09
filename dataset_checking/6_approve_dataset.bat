@echo off
cd /d "%~dp0"
set PYTHONPATH=%~dp0src
if not exist .venv\Scripts\python.exe (
  echo Run 1_run_checks.bat once first.
  pause
  exit /b 1
)
echo Step 3: approve a dataset (its labels B and clean pieces A are then locked for injection)
echo.
.venv\Scripts\python.exe -m fyp_checker datasets-status
echo.
set /p DS=Dataset to approve (name as listed above): 
set /p WHO=Your first name in lowercase: 
set /p NOTE=Short note (optional, press Enter to skip): 
.venv\Scripts\python.exe -m fyp_checker approve %DS% --reviewer %WHO% --note "%NOTE%"
echo.
echo The approval is saved in reviews\approvals\%DS%.json (push it to GitHub).
pause
