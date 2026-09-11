@echo off
echo Stopping The Silent AI Daily Auditor...
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*main.py*' -and $_.Name -like '*python*' } | Stop-Process -Force -ErrorAction SilentlyContinue"
echo [OK] Background tracker stopped.
pause
