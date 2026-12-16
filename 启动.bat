@echo off
setlocal
pushd "%~dp0" || exit /b 1
chcp 65001 >nul
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
  if not errorlevel 1 goto venv
)
py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto launcher
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto direct
echo Python 3.10+ not found. Install Python or run main.py in PyCharm.
pause
popd
exit /b 1

:venv
".venv\Scripts\python.exe" -B main.py
goto finish
:launcher
py -3 -B main.py
goto finish
:direct
python -B main.py
:finish
if errorlevel 1 pause
popd
endlocal
