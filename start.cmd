@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PYW=%~dp0.venv\Scripts\pythonw.exe"
if not exist "%PYW%" set "PYW=%~dp0.venv\Scripts\python.exe"
if not exist "%PYW%" (
  echo.
  echo Не найдено окружение .venv. Выполните по README:
  echo   py -3.12 -m venv .venv
  echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
  echo.
  pause
  exit /b 1
)
start "" "%PYW%" "%~dp0desktop_app.py" %*
exit /b 0
