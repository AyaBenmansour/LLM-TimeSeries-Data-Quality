@echo off
cd /d "%~dp0"
set PYTHONPATH=%~dp0src
if not exist .venv\Scripts\python.exe (
  echo First start: creating the Python environment in this folder...
  py -3 -m venv .venv || python -m venv .venv
)
.venv\Scripts\python.exe -c "import pandas, numpy, yaml, pyarrow, lxml, jsonschema, rdata, openpyxl, streamlit, plotly" 2>nul
if errorlevel 1 (
  echo Installing the Python packages, this takes a few minutes. Do not close this window...
  .venv\Scripts\python.exe -m pip install numpy pandas pyyaml pyarrow lxml jsonschema rdata openpyxl streamlit plotly
  .venv\Scripts\python.exe -c "import pandas, numpy, yaml, pyarrow, lxml, jsonschema, rdata, openpyxl, streamlit, plotly"
  if errorlevel 1 (
    echo.
    echo ERROR: the installation did not finish. Take a screenshot of this window.
    pause
    exit /b 1
  )
)
echo.
rem The data is read from ..\data\original_datasets (set FYP_DATA_ROOT to use another folder).
rem Every dataset whose files are in data\original_datasets is checked; the others are skipped.
rem Datasets already checked with the same data, config and code are not recomputed (add --force to redo all).
echo Checking every dataset whose data is in ..\data\original_datasets ...
.venv\Scripts\python.exe -m fyp_checker validate-contexts
.venv\Scripts\python.exe -m fyp_checker run-all
if errorlevel 1 (
  echo.
  echo ERROR during the check. Take a screenshot of this window.
) else (
  echo.
  echo Done. To look at the signals, double-click 2_view_signals.bat.
)
pause
