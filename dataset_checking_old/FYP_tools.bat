@echo off
rem FYP tools: one menu for every step of the dataset checking.
cd /d "%~dp0"
set PYTHONPATH=%~dp0src
set PY=.venv\Scripts\python.exe
title FYP tools

rem ---------------------------------------------------------------- first start: Python environment
if not exist %PY% (
  echo First start: creating the Python environment in this folder...
  py -3 -m venv .venv || python -m venv .venv
)
%PY% -c "import pandas, numpy, yaml, pyarrow, lxml, jsonschema, rdata, openpyxl, streamlit, plotly" 2>nul
if errorlevel 1 (
  echo Installing the Python packages, this takes a few minutes. Do not close this window...
  %PY% -m pip install numpy pandas pyyaml pyarrow lxml jsonschema rdata openpyxl streamlit plotly
  %PY% -c "import pandas, numpy, yaml, pyarrow, lxml, jsonschema, rdata, openpyxl, streamlit, plotly"
  if errorlevel 1 (
    echo.
    echo ERROR: the installation did not finish. Take a screenshot of this window.
    pause
    exit /b 1
  )
)
if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
  mkdir "%USERPROFILE%\.streamlit" 2>nul
  > "%USERPROFILE%\.streamlit\credentials.toml" echo [general]
  >> "%USERPROFILE%\.streamlit\credentials.toml" echo email = ""
)

:menu
cls
echo ================================================================
echo   FYP tools - dataset checking
echo ================================================================
echo.
echo   1  Check the datasets          (every dataset in ..\data\original_datasets)
echo   2  Open the viewer             (signals, flags, decisions and why; datasets A and B)
echo   3  Add a new dataset           (one table file the checker has never seen)
echo   4  Make or check my decisions file
echo   5  Build datasets A and B      (from the decisions files)
echo   6  Approve a dataset
echo   7  Show the status of the datasets
echo   8  Export datasets A and B to Excel
echo.
echo   0  Quit
echo.
set CHOICE=
set /p CHOICE=Type a number and press Enter: 
if "%CHOICE%"=="1" goto check
if "%CHOICE%"=="2" goto viewer
if "%CHOICE%"=="3" goto add
if "%CHOICE%"=="4" goto decisions
if "%CHOICE%"=="5" goto build
if "%CHOICE%"=="6" goto approve
if "%CHOICE%"=="7" goto status
if "%CHOICE%"=="8" goto export
if "%CHOICE%"=="0" exit /b 0
goto menu

:check
echo.
rem The data is read from ..\data\original_datasets (set FYP_DATA_ROOT to use another folder).
rem Datasets already checked with the same data, config and code are not recomputed.
echo Checking every dataset whose data is in ..\data\original_datasets ...
%PY% -m fyp_checker validate-contexts
%PY% -m fyp_checker run-all
if errorlevel 1 (
  echo.
  echo ERROR during the check. Take a screenshot of this window.
) else (
  echo.
  echo Done. Next: look at the flags with option 2, then make your decisions with option 4.
)
goto back

:viewer
echo.
echo Opening the viewer in your browser (it runs in a second window; close that window to stop it)...
start "FYP viewer" cmd /k %PY% -m streamlit run viewer.py --browser.gatherUsageStats false
goto back

:add
echo.
echo Add a new dataset to the checker.
echo First put its file in ..\data\original_datasets\^<name^>\data\ exactly as downloaded.
echo.
set KEY=
set FILE=
set MEMBER=
set /p KEY=Short name of the dataset (lowercase letters, digits, _ ; e.g. my_plant): 
set /p FILE=Path of the file inside data\original_datasets (e.g. my_plant\data\plant.csv): 
set /p MEMBER=If the file is a ZIP, name of the file inside it (else press Enter): 
if "%MEMBER%"=="" (
  %PY% -m fyp_checker new-dataset %KEY% "%FILE%"
) else (
  %PY% -m fyp_checker new-dataset %KEY% "%FILE%" --member "%MEMBER%"
)
if errorlevel 1 (
  echo.
  echo The dataset was not added. Read the message above; for special files see data\original_datasets\README.md.
) else (
  echo.
  echo Done. Fill in the units in configs\contexts\%KEY%\ if you know them, then run option 1.
)
goto back

:decisions
echo.
set NAME=
set /p NAME=Your first name in lowercase (e.g. aya): 
%PY% make_decisions_file.py %NAME%
echo.
echo Your file is reviews\decisions_%NAME%.csv . Fill in the column reviewer_decision and the reason
echo (decision_evidence), save, then choose option 4 again: it checks the decision words you wrote
echo and puts back the dates if Excel changed them. Your decisions are never changed.
goto back

:build
echo.
%PY% -m fyp_checker build-datasets
echo.
%PY% -m fyp_checker datasets-status
echo.
echo Results: results\datasets\^<dataset^>\^<job^>\  (B_labels.csv, B_point_labels.parquet, A_data.parquet, A_pieces.csv, summary.json)
echo Next: look at them with option 2, then approve each dataset with option 6.
goto back

:approve
echo.
echo Approve a dataset (its labels B and its data A are then locked for injection)
echo.
%PY% -m fyp_checker datasets-status
echo.
set DS=
set WHO=
set NOTE=
set /p DS=Dataset to approve (name as listed above): 
set /p WHO=Your first name in lowercase: 
set /p NOTE=Short note (optional, press Enter to skip): 
%PY% -m fyp_checker approve %DS% --reviewer %WHO% --note "%NOTE%"
echo.
echo The approval is saved in reviews\approvals\%DS%.json (push it to GitHub).
goto back

:status
echo.
%PY% -m fyp_checker datasets-status
goto back

:export
echo.
set ONLY=
set /p ONLY=Dataset name (e.g. etth1), or press Enter for all of them: 
set FULL=
set /p FULL=Also write the full data as CSV files? Slower, a few minutes for household and metropt3 (y/n): 
set OPT=--excel-only
if /i "%FULL%"=="y" set OPT=
echo Writing the files...
%PY% export_datasets.py %OPT% %ONLY%
echo.
echo Open the Excel file in results\exports\^<dataset^>\^<part^>\ (start with the sheet "Read me").
echo Keep these files inside the team and supervisors: do not put them online.
start "" "%~dp0results\exports"
goto back

:back
echo.
pause
goto menu
