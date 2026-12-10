@echo off
title NEXORA WEB
cd /d "%~dp0"
echo.
echo  ===== NEXORA WEB =====
echo.

rem --- find Python (the "py" launcher first, then "python") ---
set PY=
py -3 --version >nul 2>&1 && set PY=py -3
if "%PY%"=="" ( python --version >nul 2>&1 && set PY=python )
if "%PY%"=="" (
  echo  Python was not found. Install it from https://www.python.org/downloads/
  echo  and tick "Add python.exe to PATH" during setup. Then run this file again.
  pause
  exit /b 1
)

rem --- first run: create a private environment and install Flask ---
if not exist venv\Scripts\python.exe (
  echo  First run: setting things up ^(takes about a minute^)...
  %PY% -m venv venv
  venv\Scripts\python.exe -m pip install --quiet --upgrade pip
  venv\Scripts\python.exe -m pip install --quiet -r requirements.txt
)

echo  Starting the website...  Open http://127.0.0.1:5000  in your browser.
echo  Admin panel: http://127.0.0.1:5000/admin     (press Ctrl+C to stop)
echo.
start "" cmd /c "timeout /t 3 >nul & start http://127.0.0.1:5000"
venv\Scripts\python.exe app.py
pause
