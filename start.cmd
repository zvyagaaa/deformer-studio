@echo off
setlocal
cd /d "%~dp0"
set "PYW=%~dp0.venv\Scripts\pythonw.exe"
if exist "%PYW%" goto run
set "PYW=%~dp0.venv\Scripts\python.exe"
if exist "%PYW%" goto run
echo .venv not found. Run the setup commands from README first.
pause
exit /b 1
:run
start "" "%PYW%" "%~dp0desktop_app.py" %*
exit /b 0
