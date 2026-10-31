@echo off
title The Silent AI Daily Auditor - Web Dashboard
echo ============================================================
echo   Starting The Silent AI Daily Auditor Web Dashboard
echo   (FastAPI Backend + Real-Time Live Stream + Frontend)
echo ============================================================
echo.
set "PROJECT_DIR=%~dp0"
if not exist "%PROJECT_DIR%main.py" (
    if exist "g:\Important Projects\AI activity Tracker\main.py" (
        set "PROJECT_DIR=g:\Important Projects\AI activity Tracker\"
    )
)

cd /d "%PROJECT_DIR%"

if not exist "%PROJECT_DIR%main.py" (
    echo [Error] Could not locate main.py!
    echo Current directory: %PROJECT_DIR%
    echo Please make sure this script is in or points to your AI activity Tracker folder.
    echo.
    pause
    exit /b 1
)

if exist "%PROJECT_DIR%launch_tracker.vbs" (
    echo Ensuring background tracker and web server daemon are active...
    start "" wscript.exe //nologo "%PROJECT_DIR%launch_tracker.vbs"
)

echo Waiting for http://127.0.0.1:8420 to be ready...
powershell -NoProfile -Command "$ready = $false; for ($i = 0; $i -lt 30; $i++) { try { $c = New-Object System.Net.Sockets.TcpClient('127.0.0.1', 8420); $c.Close(); $ready = $true; break } catch { Start-Sleep -Milliseconds 500 } }; if ($ready) { exit 0 } else { exit 1 }"
if %errorlevel% equ 0 (
    echo [OK] Background daemon and Web Dashboard are active on http://127.0.0.1:8420
    echo Opening http://127.0.0.1:8420 in your browser...
    start "" http://127.0.0.1:8420
    exit /b 0
)

echo Starting standalone Web Dashboard server...
start "" cmd /c "powershell -NoProfile -Command \"for ($i = 0; $i -lt 30; $i++) { try { $c = New-Object System.Net.Sockets.TcpClient('127.0.0.1', 8420); $c.Close(); Start-Process 'http://127.0.0.1:8420'; break } catch { Start-Sleep -Milliseconds 500 } }\""
python "%PROJECT_DIR%main.py" --web
if %errorlevel% neq 0 (
    echo.
    echo [Error] Web dashboard exited with an error.
    pause
)
