@echo off
cd /d "%~dp0"
set PYTHONDONTWRITEBYTECODE=1
if exist "..\work\venv\Scripts\python.exe" (
  "..\work\venv\Scripts\python.exe" -X utf8 -B launch.py
) else (
  python -B launch.py
)
if errorlevel 1 pause
