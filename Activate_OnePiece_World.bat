@echo off
cd /d "%~dp0"
echo ============================================================
echo   ACTIVATING FULL ONE PIECE WORLD (GEAR 5 DAWN - ZERO-BLOAT)
echo ============================================================
python "engine\cursor_vfx.pyw" --stop
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0OnePieceTheme\apply_onepiece_theme.ps1"
python "engine\world_extras.py" onepiece
python "engine\cursor_manager.py" onepiece
echo.
echo [DONE] Full One Piece World is active (0 MB extra RAM)!
echo Tip: Double-click Start_OnePiece_VFX_Only.bat anytime for optional white-gold cloud sparks + click burst.
timeout /t 3 >nul
