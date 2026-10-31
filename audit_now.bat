@echo off
chcp 65001 >nul
title Daily Tracker - Audit Now
echo Generating Daily Chronicle and sending to your email...
echo.
set "PROJECT_DIR=%~dp0"
if not exist "%PROJECT_DIR%main.py" (
    if exist "g:\Important Projects\AI activity Tracker\main.py" (
        set "PROJECT_DIR=g:\Important Projects\AI activity Tracker\"
    )
)
cd /d "%PROJECT_DIR%"
python "%PROJECT_DIR%main.py" --audit-now
echo.
echo [Done] Check your email and daily_logs folder!
pause
