@echo off
title The Silent AI Daily Auditor — Web Dashboard
echo ============================================================
echo   Starting The Silent AI Daily Auditor Web Dashboard
echo   (FastAPI Backend + Real-Time Live Stream + Frontend)
echo ============================================================
echo.
echo Opening http://127.0.0.1:8420 in your browser...
start "" http://127.0.0.1:8420
echo.
python "%~dp0main.py" --web
if %errorlevel% neq 0 (
    echo.
    echo [Error] Web dashboard exited with an error.
    pause
)
