@echo off
cd /d "%~dp0"
set PYTHONPATH=%~dp0src
if not exist .venv\Scripts\python.exe (
  echo Run 1_run_checks.bat once first: it creates the Python environment.
  pause
  exit /b 1
)
echo Add a new dataset to the checker.
echo First put its file in ..\data\original_datasets\^<name^>\data\ exactly as downloaded.
echo.
set /p KEY=Short name of the dataset (lowercase letters, digits, _ ; e.g. my_plant): 
set /p FILE=Path of the file inside data\original_datasets (e.g. my_plant\data\plant.csv): 
set /p MEMBER=If the file is a ZIP, name of the file inside it (else press Enter): 
if "%MEMBER%"=="" (
  .venv\Scripts\python.exe -m fyp_checker new-dataset %KEY% "%FILE%"
) else (
  .venv\Scripts\python.exe -m fyp_checker new-dataset %KEY% "%FILE%" --member "%MEMBER%"
)
if errorlevel 1 (
  echo.
  echo The dataset was not added. Read the message above; for special files see data\original_datasets\README.md.
) else (
  echo.
  echo Done. Fill in the units in configs\contexts\%KEY%\ if you know them, then run 1_run_checks.bat.
)
pause
