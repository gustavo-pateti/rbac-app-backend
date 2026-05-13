@echo off
REM Development script for Notas al Margen Backend
setlocal

echo ========================================
echo Setting up Notas al Margen Dev Env
echo ========================================

REM 1. Virtual Environment Management
if not exist ".venv" (
    echo [INFO] Creating virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate.bat

REM 2. Dependency Installation (Dev includes Base)
REM We use the hash of the dev requirements file to detect changes
set "REQ_DEV=requirements-dev.txt"
set "INSTALLED_FLAG=.venv\req_dev.installed"

if not exist "%INSTALLED_FLAG%" (
    echo [INFO] Installing development dependencies for the first time...
    pip install --upgrade pip
    pip install -r %REQ_DEV%
    copy /y %REQ_DEV% "%INSTALLED_FLAG%" >nul
) else (
    fc /b %REQ_DEV% "%INSTALLED_FLAG%" >nul 2>&1
    if errorlevel 1 (
        echo [INFO] requirements-dev.txt changed, updating dependencies...
        pip install -r %REQ_DEV%
        copy /y %REQ_DEV% "%INSTALLED_FLAG%" >nul
    ) else (
        echo [SUCCESS] Dependencies are up to date.
    )
)

echo.
echo ========================================
echo Starting FastAPI development server
echo Server running at: http://localhost:8000
echo API docs at: http://localhost:8000/docs
echo ========================================
echo.

REM Run FastAPI dev server pointing to the app directory
REM Using 'fastapi dev' for hot-reloading and enhanced dev features
fastapi dev app/main.py