@echo off
echo Stopping The Silent AI Daily Auditor...
set "PROJECT_DIR=%~dp0"
if not exist "%PROJECT_DIR%data" (
    if exist "g:\Important Projects\AI activity Tracker\data" (
        set "PROJECT_DIR=g:\Important Projects\AI activity Tracker\"
    )
)
powershell -NoProfile -Command "$pidFile = '%PROJECT_DIR%data\tracker.pid'; $stopped = @(); if (Test-Path $pidFile) { $targetPid = (Get-Content $pidFile -ErrorAction SilentlyContinue).Trim(); if ($targetPid) { Stop-Process -Id ([int]$targetPid) -Force -ErrorAction SilentlyContinue; $stopped += $targetPid }; Remove-Item $pidFile -Force -ErrorAction SilentlyContinue }; Get-CimInstance Win32_Process | Where-Object { $_.Name -like '*python*' -and $_.CommandLine -like '*main.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; $stopped += $_.ProcessId }; if ($stopped.Count -gt 0) { Write-Host '[OK] Stopped tracker process(es):' (($stopped | Select-Object -Unique) -join ', ') } else { Write-Host '[Notice] No running tracker process found.' }"
echo [Done] Background tracker stopped cleanly.
timeout /t 2 >nul
