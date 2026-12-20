@echo off
setlocal
cd /d "%~dp0"
echo ================================================
echo   PAI WORKSTATION LOCK - Windows EXE builder
echo ================================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python 3 is not installed. Install Python from https://www.python.org/downloads/windows/
  echo During installation, enable the Python Launcher and Tcl/Tk.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
call .venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto failed
call .venv\Scripts\python.exe -m pip install pyinstaller
if errorlevel 1 goto failed
call .venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name PAI-Workstation-Lock lock_app.py
if errorlevel 1 goto failed
copy /Y settings.json dist\settings.json >nul
copy /Y README_RU.md dist\README_RU.md >nul
copy /Y set_password.py dist\set_password.py >nul
copy /Y change_password.bat dist\change_password.bat >nul
echo.
echo BUILD COMPLETE: dist\PAI-Workstation-Lock.exe
echo Default password: 1234
echo Keep settings.json in the same folder as the EXE.
pause
exit /b 0
:failed
echo Build failed. Read the error above.
pause
exit /b 1
