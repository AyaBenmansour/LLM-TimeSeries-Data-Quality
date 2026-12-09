@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run 1_run_checks.bat once first: it creates the Python environment and the review items.
  pause
  exit /b 1
)
set /p NAME=Your first name in lowercase (e.g. aya): 
.venv\Scripts\python.exe make_decisions_file.py %NAME%
echo.
echo Your file is reviews\decisions_%NAME%.csv . Fill in the column reviewer_decision, save,
echo then double-click this file again: it checks your file and repairs what Excel changed.
pause
