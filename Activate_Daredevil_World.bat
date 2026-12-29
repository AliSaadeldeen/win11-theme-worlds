@echo off
cd /d "%~dp0"
echo ============================================================
echo   ACTIVATING FULL DAREDEVIL WORLD (RADAR SENSE - ZERO-BLOAT)
echo ============================================================
python "engine\cursor_vfx.pyw" --stop
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0DaredevilTheme\apply_daredevil_theme.ps1"
python "engine\world_extras.py" daredevil
python "engine\cursor_manager.py" daredevil
echo.
echo [DONE] Full Daredevil World is active (0 MB extra RAM)!
echo Tip: Double-click Start_Daredevil_VFX_Only.bat anytime for optional crimson radar pings + click burst.
timeout /t 3 >nul
