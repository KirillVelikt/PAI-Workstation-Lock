@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python 3 not found. Run build_windows.bat first and use the generated EXE.
  pause
  exit /b 1
)
py -3 lock_app.py
