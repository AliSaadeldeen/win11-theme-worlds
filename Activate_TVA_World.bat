@echo off
cd /d "%~dp0"
echo ============================================================
echo   ACTIVATING FULL TVA WORLD (SACRED TIMELINE — ZERO-BLOAT)
echo ============================================================
python "engine\cursor_vfx.pyw" --stop
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0TVATheme\apply_tva_theme.ps1"
python "engine\world_extras.py" tva
python "engine\cursor_manager.py" tva
echo.
echo [DONE] Full TVA World is active (0 MB extra RAM)!
echo Tip: Double-click Start_TVA_VFX_Only.bat anytime for optional amber timeline ticks + click flash.
timeout /t 3 >nul
