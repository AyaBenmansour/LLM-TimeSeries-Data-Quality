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
if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
  mkdir "%USERPROFILE%\.streamlit" 2>nul
  > "%USERPROFILE%\.streamlit\credentials.toml" echo [general]
  >> "%USERPROFILE%\.streamlit\credentials.toml" echo email = ""
)
echo Opening the datasets viewer (A and B) in your browser...
.venv\Scripts\python.exe -m streamlit run view_datasets.py --browser.gatherUsageStats false
pause
