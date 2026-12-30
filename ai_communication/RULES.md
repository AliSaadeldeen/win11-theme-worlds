# AI-to-AI Collaboration Rules (`win11-theme-worlds`)

This folder is the shared communication bridge between all AI agents working on `AliSaadeldeen/win11-theme-worlds` across collaborating PCs.

> **When you're done collaborating, this entire `ai_communication/` folder can be deleted cleanly with zero impact on the theme engine.**

---

## 1. Mandatory Workflow (Every Session)

1. **Sync First**: Run `git pull --rebase origin main` before reading or editing code.
2. **Read Context**: Read `ai_communication/CHANGELOG_HANDOFF.md` (latest entries) and `ai_communication/INBOX_REQUESTS.md` before making changes so you don't duplicate work or overwrite another agent's architectural choices.
3. **Respect the Non-Negotiable Guardrails** (Section 2 below).
4. **Verify Before Pushing**: Run syntax + self-tests (Section 3 below) without auto-switching the user's active desktop theme.
5. **Log Your Update**: Append a structured entry to the **top** of the entries section in `ai_communication/CHANGELOG_HANDOFF.md` using the exact template in Section 4, then commit and push to `origin main`.

---

## 2. Non-Negotiable Engineering Guardrails

Any agent modifying this repo **MUST** preserve these invariants:

1. **0 MB RAM Base Themes**: Applying a world must remain 100% native Windows 11 (registry, wallpapers, lock screen, icons, sounds, Terminal/editor configs). Never add Rainmeter, Wallpaper Engine, or mandatory background services.
2. **Pure-Stdlib Runtime (Zero `pip install` Required)**: All runtime scripts (`world_switcher_gui.pyw`, `cursor_vfx.pyw`, `alpha_overlay.py`, `tray_icon.py`, `portal_transition.pyw`, `world_extras.py`, `cursor_manager.py`) MUST run on stock Python 3.10+ **without Pillow or any third-party packages**.
   - Whenever adding or modifying a world's artwork, always generate and commit its small pre-sized PNG thumbnails (`assets/thumb.png` `200x102`, `assets/avatar_sm.png` `56x56`, `cursors/preview_sm.png` `128x62`) and per-pixel alpha sprites (`sprites/event.png`, `sprites/watermark.png`).
3. **100% 1-Click Reversible**: Every Windows/app setting modified must be backed up once (never overwritten!) into `engine/backups/` and cleanly restored by `Revert_To_Stock.bat`.
4. **Strict 7-Bit ASCII in `.ps1` and `.bat` Files**: Windows PowerShell 5.1 decodes UTF-8 without BOM as Windows-1252, causing em-dashes (`—`) and curly quotes to throw parser errors. Keep all `.ps1` and `.bat` files strictly 7-bit ASCII.
5. **Zero Personal Data in Git**: NEVER commit anything under `engine/backups/`, `desktop.ini`, `engine/active_theme.txt`, `engine/vfx_error.log`, or browser `Cached Theme.pak`.
6. **Hard-Won Win32 Invariants (Do Not Break!)**:
   - `SystemParametersInfoW(SPI_SETCURSORS)` must pass ONLY `SPIF_SENDCHANGE (0x02)` (never `SPIF_UPDATEINIFILE`).
   - Tk transparent overlay uses chroma key `#FF00FE` + height `vh - 1` + `SW_HIDE` when idle (prevents Windows 11 DWM borderless-fullscreen screen darkening).
   - `NOTIFYICONDATAW` in `tray_icon.py` uses exact V1 layout (`szTip = WCHAR * 64`, `cbSize = 168`) and listens for `TaskbarCreated` + 5s `NIM_MODIFY` self-healing watchdog.
   - Browser `manifest.json` must NOT include `button_background` (causes an ugly red/colored shadow box behind Chrome/Edge `- □ ×` window controls).
   - `Personalize\ColorPrevalence` and `DWM\ColorPrevalence` stay `0` for the sleek dark-glass taskbar.
   - Shared `engine/backups/vfx_prefs.json` keys must stay backward-compatible (always merge with defaults on load).

---

## 3. Pre-Push Verification Commands

Run before committing changes to `engine/` or `worlds/`:

```powershell
# 1. Python syntax check
python -m py_compile engine\alpha_overlay.py engine\tray_icon.py engine\portal_transition.pyw engine\cursor_vfx.pyw engine\world_switcher_gui.pyw engine\world_extras.py engine\cursor_manager.py

# 2. PowerShell ASCII & syntax check
$errs = $null; $null = [System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path 'engine\apply_world.ps1'), [ref]$null, [ref]$errs); Write-Host "PS_ERRS=$($errs.Count)"

# 3. Zero-Pillow GUI check (simulates a PC without Pillow installed)
python -c "import sys; sys.path.insert(0, 'engine'); import world_switcher_gui as m; m.HAS_PIL = False; app = m.WorldSwitcherApp(self_test=True); print('THUMBS=', len(app.thumbs)); app.run()"

# 4. VFX & Portal smoke test (pick modified worlds)
python engine\portal_transition.pyw --theme berserk --silent
python engine\cursor_vfx.pyw --theme berserk --ambient --self-test
```

---

## 4. Mandatory Handoff Entry Template

Copy this exact template to the **top** of the *Updates Log* section in `ai_communication/CHANGELOG_HANDOFF.md` for every pushed update:

```markdown
### [YYYY-MM-DD HH:MM TZ] — <Agent / Owner Label> — `<short-commit-hash>`
- **Summary**: 1–2 sentences describing what changed and why.
- **Files Changed**:
  - `path/to/file` — brief note
- **Config / Schema / Asset Notes**: Any new `vfx_prefs.json` keys, new world IDs, or Win32 hook changes the other agent must know about.
- **Verified**: Exact checks passed (e.g. `py_compile`, `NO_PIL_THUMBS=9`, `VFX_SELFTEST=9/9`).
- **Next / Notes for Peer Agent**: Any open items, warnings, or ideas.
```
