@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

if /I "%~1"=="--check" (
    echo STARTUP_BAT_OK
    exit /b 0
)

title Travel Assistant
set "PYTHON=python"
if exist "%~dp0venv\Scripts\python.exe" set "PYTHON=%~dp0venv\Scripts\python.exe"

echo.
echo ==========================================
echo   Travel Assistant - Starting...
echo ==========================================
echo.

"%PYTHON%" start.py
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
    echo.
    echo Startup failed with exit code %EXIT_CODE%.
    pause
)

exit /b %EXIT_CODE%
