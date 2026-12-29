@echo off
cd /d "%~dp0"
echo ============================================================
echo   ACTIVATING FULL WINTER WORLD (ZERO-BLOAT NATIVE THEME)
echo ============================================================
python "engine\cursor_vfx.pyw" --stop
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0WinterTheme\apply_winter_theme.ps1"
python "engine\world_extras.py" winter
python "engine\cursor_manager.py" winter
echo.
echo [DONE] Full Winter World is active (0 MB extra RAM)!
echo Tip: Double-click Start_Winter_VFX_Only.bat anytime for optional snow trails + click transform.
timeout /t 3 >nul
