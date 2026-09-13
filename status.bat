@echo off
title Daily Tracker Status - Live Watch
python "%~dp0main.py" --status --watch %*
pause
