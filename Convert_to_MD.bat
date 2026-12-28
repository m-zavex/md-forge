@echo off
chcp 65001 > nul
title MD-Forge - AI Document Preparation Tool

:: Перевіряємо, чи реально встановлений Python (ігноруючи заглушку Windows Store)
python -c "import sys" > nul 2>&1
if errorlevel 1 (
    echo ========================================================================
    echo [ERROR] Python is not installed or not added to your system PATH!
    echo ========================================================================
    echo.
    echo This tool requires Python 3.8 or newer to run.
    echo Please download and install it from the official website:
    echo   https://python.org
    echo.
    echo [IMPORTANT] During installation, make sure to check the box:
    echo   [x] "Add python.exe to PATH"
    echo.
    choice /C YN /M "Would you like to open the Python download page in your browser now?"
    if not errorlevel 2 (
        start https://python.org
    )
    echo.
    pause
    exit /b 1
)

:: Запускаємо main.py з тієї самої папки, де лежить цей .bat файл
python "%~dp0src\main.py" %*

echo.
pause
