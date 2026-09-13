@echo off
title The Silent AI Daily Auditor
echo ============================================================
echo   Starting The Silent AI Daily Auditor
echo   (Background Daemon + Live Web Dashboard)
echo ============================================================
cd /d "%~dp0"
start "" wscript //nologo launch_tracker.vbs
timeout /t 2 >nul
start "" http://127.0.0.1:8420
echo Dashboard launched at http://127.0.0.1:8420!
