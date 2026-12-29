@echo off
cd /d "%~dp0"
where pythonw.exe >nul 2>&1
if errorlevel 1 (
    echo Python 3.10+ is required to run the World Switcher GUI.
    pause
    exit /b 1
)
start "" pythonw.exe "%~dp0engine\world_switcher_gui.pyw"
