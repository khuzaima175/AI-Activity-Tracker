@echo off
chcp 65001 >nul
set "PROJECT_DIR=%~dp0"
if not exist "%PROJECT_DIR%setup_autostart.py" (
    if exist "g:\Important Projects\AI activity Tracker\setup_autostart.py" (
        set "PROJECT_DIR=g:\Important Projects\AI activity Tracker\"
    )
)
cd /d "%PROJECT_DIR%"
python "%PROJECT_DIR%setup_autostart.py" %*
pause
