@echo off
echo Generating Daily Chronicle and sending to your email...
echo.
python "%~dp0main.py" --audit-now
echo.
echo [Done] Check your email and daily_logs folder!
pause
