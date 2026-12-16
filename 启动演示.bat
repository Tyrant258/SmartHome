@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import tkinter,sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
    if not errorlevel 1 goto venv
)
py -3 -c "import tkinter,sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto launcher
python -c "import tkinter,sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto direct
goto offline

:venv
".venv\Scripts\python.exe" main.py
goto check
:launcher
py -3 main.py
goto check
:direct
python main.py
:check
if not errorlevel 1 exit /b 0
echo Python startup failed. Opening the offline demo.
:offline
for %%F in (*.html) do start "" "%%~fF"
exit /b 0
