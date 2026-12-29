@echo off
cd /d "%~dp0"
echo ============================================================
echo   REVERTING EVERYTHING BACK TO STOCK WINDOWS 11
echo ============================================================
python "engine\cursor_vfx.pyw" --stop
python "engine\cursor_manager.py" restore
python "engine\world_extras.py" revert
for %%D in (WinterTheme DoomTheme DaredevilTheme TVATheme OnePieceTheme InscryptionTheme) do (
    if exist "%~dp0%%D\desktop.ini" (
        attrib -h -s "%~dp0%%D\desktop.ini"
        del /f /q "%~dp0%%D\desktop.ini"
        attrib -r "%~dp0%%D"
    )
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0BerserkTheme\revert_berserk_theme.ps1"
echo.
echo [DONE] Stock Windows 11 wallpaper, lock screen, accent, icons, sounds, editors, and cursors restored!
timeout /t 3 >nul
