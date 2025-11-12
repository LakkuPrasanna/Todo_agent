@echo off
echo ============================================================
echo Agentic To-Do Assistant - Windows Startup Script
echo ============================================================
echo.

echo Starting the Agentic To-Do Assistant...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Start the application
python start_app.py

pause
