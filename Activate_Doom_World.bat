@echo off
cd /d "%~dp0"
echo ============================================================
echo   ACTIVATING FULL DOOM WORLD (LATVERIA — ZERO-BLOAT THEME)
echo ============================================================
python "engine\cursor_vfx.pyw" --stop
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0DoomTheme\apply_doom_theme.ps1"
python "engine\world_extras.py" doom
python "engine\cursor_manager.py" doom
echo.
echo [DONE] Full Doom World is active (0 MB extra RAM)!
echo Tip: Double-click Start_Doom_VFX_Only.bat anytime for optional emerald arcane sparks + click transform.
timeout /t 3 >nul
