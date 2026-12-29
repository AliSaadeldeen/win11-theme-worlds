@echo off
cd /d "%~dp0"
echo ============================================================
echo   ACTIVATING FULL BERSERK WORLD (ZERO-BLOAT NATIVE THEME)
echo ============================================================
python "engine\cursor_vfx.pyw" --stop
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0BerserkTheme\apply_berserk_theme.ps1"
python "engine\world_extras.py" berserk
python "engine\cursor_manager.py" berserk
echo.
echo [DONE] Full Berserk World is active (0 MB extra RAM)!
echo Tip: Double-click Start_Berserk_VFX_Only.bat anytime for optional cursor trails + click transform.
timeout /t 3 >nul
