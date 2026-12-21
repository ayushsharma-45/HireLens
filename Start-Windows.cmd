@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto deps
echo Creating the local HireLens environment ...
for %%V in (3.12 3.13 3.11) do (
    py -%%V -c "import sys; sys.exit(sys.maxsize <= 2**32)" >nul 2>&1
    if not errorlevel 1 (
        py -%%V -m venv .venv
        if not errorlevel 1 goto deps
    )
)
python -c "import sys; sys.exit(not ((3,11) <= sys.version_info[:2] <= (3,13) and sys.maxsize > 2**32))" >nul 2>&1
if errorlevel 1 goto needpython
python -m venv .venv
if errorlevel 1 goto failed
:deps
if not exist ".venv\installed-requirements.txt" goto install
fc /b requirements.txt .venv\installed-requirements.txt >nul
if not errorlevel 1 goto start
:install
echo Installing HireLens libraries. The first install needs internet and may take several minutes.
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
copy /y requirements.txt .venv\installed-requirements.txt >nul
:start
echo Starting HireLens. Keep this window open. Press Ctrl+C to stop.
".venv\Scripts\python.exe" start.py
if errorlevel 1 goto failed
exit /b 0
:needpython
echo Install 64-bit Python 3.12, 3.13 or 3.11 with the launcher.
echo To see installed versions, run py -0p in a terminal.
pause
exit /b 1
:failed
echo Setup or startup failed. Check the message above and README.md.
pause
exit /b 1
