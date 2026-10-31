@echo off
chcp 65001 >nul
title Daily Tracker Status - Live Watch
set "PROJECT_DIR=%~dp0"
if not exist "%PROJECT_DIR%main.py" (
    if exist "g:\Important Projects\AI activity Tracker\main.py" (
        set "PROJECT_DIR=g:\Important Projects\AI activity Tracker\"
    )
)
cd /d "%PROJECT_DIR%"
python "%PROJECT_DIR%main.py" --status --watch %*
pause
