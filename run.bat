@echo off
chcp 65001 >nul
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
  start "" pythonw leveling_overlay.py
) else (
  python leveling_overlay.py
  if errorlevel 1 pause
)
