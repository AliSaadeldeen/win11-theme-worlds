@echo off
cd /d "%~dp0"
echo ============================================================
echo   REVERTING EVERYTHING BACK TO STOCK WINDOWS 11
echo ============================================================
python "engine\cursor_vfx.pyw" --stop
python "engine\schedule_worlds.py" disable
python "engine\cursor_manager.py" restore
python "engine\world_extras.py" revert
python "engine\taskbar_studio.py" revert
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0engine\revert_world.ps1"
echo.
echo [DONE] Stock Windows 11 appearance, sounds, editors, prompt, schedule, and cursors restored!
timeout /t 3 >nul
