@echo off
title The Silent AI Daily Auditor
echo ============================================================
echo   Starting The Silent AI Daily Auditor
echo   (Background Daemon + Live Web Dashboard)
echo ============================================================
set "PROJECT_DIR=%~dp0"
if not exist "%PROJECT_DIR%launch_tracker.vbs" (
    if exist "g:\Important Projects\AI activity Tracker\launch_tracker.vbs" (
        set "PROJECT_DIR=g:\Important Projects\AI activity Tracker\"
    )
)
cd /d "%PROJECT_DIR%"
start "" wscript.exe //nologo "%PROJECT_DIR%launch_tracker.vbs"
echo Waiting for Web Dashboard server on http://127.0.0.1:8420 ...
powershell -NoProfile -Command "$ready = $false; for ($i = 0; $i -lt 30; $i++) { try { $c = New-Object System.Net.Sockets.TcpClient('127.0.0.1', 8420); $c.Close(); $ready = $true; break } catch { Start-Sleep -Milliseconds 500 } }"
start "" http://127.0.0.1:8420
echo Dashboard launched at http://127.0.0.1:8420!
