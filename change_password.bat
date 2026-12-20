@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python 3 not found. Use set_password.py on a computer with Python 3.
  pause
  exit /b 1
)
py -3 set_password.py
pause
