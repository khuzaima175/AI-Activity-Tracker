@echo off
echo Stopping The Silent AI Daily Auditor...
powershell -NoProfile -Command "$pidFile = '%~dp0data\tracker.pid'; if (Test-Path $pidFile) { $targetPid = (Get-Content $pidFile).Trim(); Stop-Process -Id $targetPid -Force -ErrorAction SilentlyContinue; Remove-Item $pidFile -Force -ErrorAction SilentlyContinue; Write-Host '[OK] Stopped PID:' $targetPid } else { Get-CimInstance Win32_Process | Where-Object { $_.Name -like '*python*' -and $_.CommandLine -like '*main.py*' -and ($_.CommandLine -like '*AI activity Tracker*' -or $_.CommandLine -like '*--daemon*') } | Stop-Process -Force -ErrorAction SilentlyContinue; Write-Host '[OK] Stopped matching daemon process.' }"
echo [Done] Background tracker stopped cleanly.
timeout /t 2 >nul
