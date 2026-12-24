@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PY="
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
if not defined PY if defined DEFORMER_STUDIO_PYTHON set "PY=%DEFORMER_STUDIO_PYTHON%"
if not defined PY set "PY=python"
"%PY%" app.py %*
if errorlevel 1 pause
