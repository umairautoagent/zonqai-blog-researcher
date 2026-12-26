@echo off
REM Double-click launcher for ZonqAI Blog Researcher on Windows 10 / 11
setlocal
cd /d "%~dp0"

echo ============================================================
echo   ZonqAI Blog Researcher v1.0.0 — Windows Local Launcher
echo ============================================================

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python 3.12+ was not found in PATH.
    echo Please install Python 3.12 from https://www.python.org/downloads/windows/
    echo Make sure to check "Add python.exe to PATH" during installation.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/2] Setting up local Python environment (first run only)...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    pip install -r requirements.txt
) else (
    call .venv\Scripts\activate.bat
)

echo [2/2] Launching ZonqAI Blog Researcher desktop window...
start "" .venv\Scripts\pythonw.exe main.py
endlocal
