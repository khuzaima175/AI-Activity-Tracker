@echo off
set "PROJECT_DIR=%~dp0"
if not exist "%PROJECT_DIR%launch_tracker.vbs" (
    if exist "g:\Important Projects\AI activity Tracker\launch_tracker.vbs" (
        set "PROJECT_DIR=g:\Important Projects\AI activity Tracker\"
    )
)
cd /d "%PROJECT_DIR%"
start "" wscript.exe //nologo "%PROJECT_DIR%launch_tracker.vbs"
