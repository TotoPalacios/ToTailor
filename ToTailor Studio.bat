@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" -m totailor app
) else (
    start "" ".venv\Scripts\python.exe" -m totailor app
)
