@echo off
setlocal
title Avestra AI launcher
REM ================================================================
REM  Double-click to start Avestra AI and open it in your browser.
REM    1. Starts the FastAPI backend (real bird model) on port 8000,
REM       if the Python venv and trained model exist.
REM    2. Starts the website (Vite) on port 5173.
REM    3. Opens http://localhost:5173 when it is ready.
REM  Each server runs in its own window; close a window to stop it.
REM ================================================================

cd /d "%~dp0"

set "WEB_URL=http://localhost:5173"
set "API_URL=http://localhost:8000"
set "VENV_PY=%USERPROFILE%\.venvs\featherly\Scripts\python.exe"
set "MODEL=ml\models\featherly_bird_model.keras"
if exist "ml\models\v2\featherly_bird_model.keras" set "MODEL=ml\models\v2\featherly_bird_model.keras"

REM ---- Node.js is required for the website ----
where npm >nul 2>nul
if errorlevel 1 (
  if exist "%ProgramFiles%\nodejs\npm.cmd" (
    set "PATH=%ProgramFiles%\nodejs;%PATH%"
  ) else (
    echo Node.js is not installed. Install the LTS version from https://nodejs.org and try again.
    pause
    exit /b 1
  )
)

REM ---- Backend (optional: without it the site runs in demo mode) ----
set "VITE_API_URL="
curl -s -o nul "%API_URL%/health" && (
  echo Backend already running at %API_URL%
  set "VITE_API_URL=%API_URL%"
  goto web
)
if not exist "%VENV_PY%" (
  echo Python venv not found at %VENV_PY%
  echo Website will run in DEMO mode. See ml\README.md to set up the venv.
  goto web
)
if not exist "%MODEL%" (
  echo Trained model not found at %MODEL%
  echo Website will run in DEMO mode. Run ml\training\train_bird_model.py first.
  goto web
)
echo Starting backend at %API_URL% ...
start "Avestra AI - backend (close to stop)" /min cmd /k "set TF_CPP_MIN_LOG_LEVEL=2&& "%VENV_PY%" -m uvicorn backend.app.main:app --port 8000"
set "VITE_API_URL=%API_URL%"

:web
REM ---- Website ----
curl -s -o nul "%WEB_URL%" && (
  echo Website already running at %WEB_URL%
  goto open
)
if not exist "web\node_modules" (
  echo Installing website packages - first run only, this takes a minute...
  pushd web
  call npm install
  popd
)
echo Starting website at %WEB_URL% ...
REM VITE_API_URL set above is inherited by the website window.
start "Avestra AI - website (close to stop)" /min cmd /k "cd /d "%~dp0web" && npm run dev -- --port 5173 --strictPort"

REM ---- Wait until the website (and backend, if started) respond ----
set /a tries=0
:wait_web
curl -s -o nul "%WEB_URL%" && goto wait_api
set /a tries+=1
if %tries% geq 60 (
  echo The website did not start. Check the "Avestra AI - website" window for errors.
  pause
  exit /b 1
)
timeout /t 1 /nobreak >nul
goto wait_web

:wait_api
if not defined VITE_API_URL goto open
echo Loading the bird model...
set /a tries=0
:wait_api_loop
curl -s -o nul "%API_URL%/health" && goto open
set /a tries+=1
if %tries% geq 90 (
  echo The backend did not start; the website will show connection errors.
  echo Check the "Avestra AI - backend" window for details.
  goto open
)
timeout /t 1 /nobreak >nul
goto wait_api_loop

:open
start "" "%WEB_URL%"
echo.
echo Avestra AI is open at %WEB_URL%
if defined VITE_API_URL (echo Mode: real predictions from %API_URL%) else (echo Mode: demo data)
echo To stop, close the "Avestra AI - website" and "Avestra AI - backend" windows.
timeout /t 8 >nul
endlocal
