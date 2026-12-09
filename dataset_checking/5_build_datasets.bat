@echo off
cd /d "%~dp0"
set PYTHONPATH=%~dp0src
if not exist .venv\Scripts\python.exe (
  echo Run 1_run_checks.bat once first.
  pause
  exit /b 1
)
echo Step 2: building the two datasets from the decisions files
echo   B = original series with every value labelled (real defect, event, ...)
echo   A = clean pieces for injection (cut at every real defect, events kept and marked)
echo.
.venv\Scripts\python.exe -m fyp_checker build-datasets
echo.
.venv\Scripts\python.exe -m fyp_checker datasets-status
echo.
echo Results: results\datasets\^<dataset^>\^<job^>\  (B_labels.csv, B_point_labels.parquet, A_pieces.csv, summary.json)
echo Next: check them, then approve each dataset with 6_approve_dataset.bat
pause
