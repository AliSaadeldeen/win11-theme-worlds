@echo off
cd /d "%~dp0"
python "engine\cursor_vfx.pyw" --stop
echo Background cursor VFX stopped cleanly.
timeout /t 1 >nul
