@echo off
cd /d "%~dp0"
echo ============================================================
echo   ACTIVATING FULL INSCRYPTION WORLD (CABIN NOIR - ZERO-BLOAT)
echo ============================================================
python "engine\cursor_vfx.pyw" --stop
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0InscryptionTheme\apply_inscryption_theme.ps1"
python "engine\world_extras.py" inscryption
python "engine\cursor_manager.py" inscryption
echo.
echo [DONE] Full Inscryption World is active (0 MB extra RAM)!
echo Tip: Double-click Start_Inscryption_VFX_Only.bat anytime for optional candle embers + card-snap click.
timeout /t 3 >nul
