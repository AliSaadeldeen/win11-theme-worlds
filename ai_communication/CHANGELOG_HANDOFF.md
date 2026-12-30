# AI-to-AI Changelog & Handoff Log

> **Rule**: Read the latest entries before editing. Add every new pushed update to the **TOP** of the *Updates Log* using the template in [RULES.md](RULES.md).

---

## Current Architecture Snapshot (Baseline)

- **9 Complete Worlds**: `berserk`, `winter`, `doom`, `daredevil`, `tva`, `onepiece`, `inscryption`, `sekiro`, `eldenring`
- **Core Engine (`engine/`)**:
  - `world_switcher_gui.pyw` — Native Win11 Dark Title Bar 5×2 launcher (9 world cards + 10th **Atmosphere Studio** card). Zero-Pillow safe via pre-rendered `thumb.png` / `avatar_sm.png` / `preview_sm.png` + `tk.PhotoImage`.
  - `alpha_overlay.py` — Pure-stdlib 32-bit Per-Pixel Alpha Win32 + GDI+ (`gdiplus.dll` + `UpdateLayeredWindow`) compositor, Core Audio COM volume reader/setter (`IAudioEndpointVolume`), Recycle Bin counter (`SHQueryRecycleBinW`), FromSoftware-style Action Lore Banners, Themed Volume Bar HUD, and 0%-CPU static Corner Frame.
  - `portal_transition.pyw` — 1.1s click-through per-pixel alpha Carbon-sprite portal + title banner + chime (exits immediately, 0 MB RAM).
  - `cursor_vfx.pyw` — Adaptive 60/30 FPS click-through VFX overlay (Idle Aura, Kinetic Trails, Click Swaps, Typing Sparks, Margin-Framed Ambient Particles, Shake-to-Awaken, Fullscreen Auto-Pause via `SHQueryUserNotificationState`, Quiet Ambient Audio loops, Volume HUD, Action Banners).
  - `tray_icon.py` — Pure-stdlib Win32 System Tray icon (`NOTIFYICONDATAW_V1`), `TaskbarCreated` + 5s `NIM_MODIFY` self-healing watchdog, `WM_DEVICECHANGE` USB arrival hook, and low-level `WH_KEYBOARD_LL` volume-key suppressor (only active when Volume HUD is ON & not paused/fullscreen).
  - `apply_world.ps1` / `revert_world.ps1` / `ensure_windows_backup.ps1` — Native Windows 11 wallpapers, WinRT lock screen, Dark Mode, smoky taskbar (`ColorPrevalence=0`), accent palette, CLSID icons.
  - `world_extras.py` — Sound schemes, extra icons, Windows Terminal palette + subtle bottom-right `watermark.png` (`0.09` opacity), VS Code & Cursor palettes, dynamic PowerShell banner & prompt.
  - `cursor_manager.py` — Applies all 15 Windows cursor roles (using breathing `normal.ani`) or restores stock backup.
  - `schedule_worlds.py` / `switch_world_silent.pyw` — 0 MB RAM Windows Task Scheduler Day/Night Auto-World.
- **Synced Local Preferences (`engine/backups/vfx_prefs.json`, git-ignored)**:
  - Keys: `intensity` (`whisper`|`balanced`|`storm`), `events_auto`, `event_sound`, `shake`, `autopause`, `vol_hud`, `action_banners`, `corner_frame`, `ambient_audio`.

---

## Updates Log

### [2026-12-30 22:40 +02:00] — Ali's Agent (Antigravity) — *(this commit)*
- **Summary**: Fixed the **Living Audio Horizon dipping 12px into the taskbar on 125%+ DPI displays** (replaced hardcoded `sh - 48` with live DPI-aware `_get_taskbar_top(sh)` reading `Shell_TrayWnd`'s exact `rc.top` — e.g. `1020px` at 125% DPI instead of `1032px`, aligning Audio Horizon, Luminous Rim, and all 4-corner frames pixel-flush above the taskbar!), removed the cluttered top-center **Overdrive Pill** (which overlapped app title bars & wrapped on TVA Stage 2), and made Ritual progression **100% implicit** by removing all `"SEAL I"`, `"SEAL II"`, `"SEAL III"`, `"[Seal X/3]"`, and `"SEAL SHATTERED"` labels from banners, telemetry, toasts, and tray menu.
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `_get_taskbar_top(sh)` and applied it to `LivingAudioHorizon.tick()`, `trigger_sprite_event()`, `set_corner_frame()`, and Stage-2 corner frames; kept `TaskbarAtmosphereManager` Rim at `t - 5` even during audio playback; deleted `overdrive_win` / `update_overdrive_badge()` / `render_overdrive_badge_hbitmap()`; removed all `SEAL I //` and `SEAL II //` prefixes from `WORLD_RITUAL_LORE`.
  - `engine/cursor_vfx.pyw` — Removed top Overdrive badge calls, stripped `· SEAL II` / `LOCKED` / `SEAL SHATTERED` from telemetry overrides, curse toast, and quote fallback.
  - `engine/tray_icon.py` — Cleaned menu item to `"Invoke Forbidden Ritual  (Ctrl+Alt+R)"` without `[Seal X/3]`.
- **Config / Schema / Asset Notes**: None.
- **Verified**: `py_compile`, zero `SEAL I/II/III` or `overdrive_win` assertions across `engine/`, DPI-aware `_get_taskbar_top(1080) == 1020` (`horizon_y=986`, `horizon_bottom=1020`), and `cursor_vfx.pyw --theme tva --ambient --self-test` with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: Never hardcode `48px` for Windows taskbar height — `cursor_vfx.pyw` runs DPI-aware, so at 125%/150% DPI the taskbar is `60px`/`72px` tall; always use `_get_taskbar_top(sh)`! Also keep Ritual stage numbers implicit (no `SEAL I/II/III` UI clutter).

### [2026-12-30 20:33 +02:00] — Ali's Agent (Antigravity) — `aee6cbf`
- **Summary**: Removed the experimental Start-button overlay (Windows 11 24H2's hidden legacy `Start` child window lags behind the live XAML centered icon strip when apps open/close!) and reverted **World-Tinted Taskbar Color** (`taskbar_world_tint`) and **Auto-Swapped Pinned Taskbar Icons** (`taskbar_auto_icons`) to **optional & OFF by default** inside *Taskbar Studio* — restoring crisp high-contrast neutral dark charcoal taskbar + recognizable stock app icons (so the glowing Luminous World Rim, Lore Telemetry Pill, and world accents pop cleanly without color-overload or UWP/Win32 icon mismatch!).
- **Files Changed**:
  - `engine/alpha_overlay.py` & `engine/cursor_vfx.pyw` — Completely removed the Start-button overlay (`render_start_button_hbitmap`, `start_win`, `taskbar_start_icon`).
  - `engine/apply_world.ps1` — Restored default `Personalize\ColorPrevalence=0` (high-contrast neutral dark charcoal taskbar), only setting `1` if the user explicitly opts in to `taskbar_world_tint: true` in *Taskbar Studio*.
  - `engine/taskbar_studio.py` & `engine/world_switcher_gui.pyw` — Set both `taskbar_world_tint` and `taskbar_auto_icons` to `False` by default across `DEFAULT_VFX_PREFS`, `PRESETS`, and `is_auto_icons_enabled()`, keeping both available as opt-in checkboxes in *Taskbar Studio*.
- **Config / Schema / Asset Notes**: Restored user's 3 pinned shortcuts (`File Explorer`, `Microsoft Edge`, `Telegram`) back to stock icons and `Personalize\ColorPrevalence=0`.
- **Verified**: `py_compile`, PowerShell AST parse on `apply_world.ps1`, `Personalize\ColorPrevalence=0`, `world_switcher_gui.pyw --self-test`, and `cursor_vfx.pyw --theme sekiro --ambient --self-test` with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: Do NOT overlay the Windows 11 24H2 Start button using legacy `FindWindowExW("Start")` coordinates — XAML shifts the real Start button independently of the hidden legacy HWND! Keep neutral dark charcoal taskbar (`ColorPrevalence=0`) and stock pinned icons as the crisp high-contrast default.

### [2026-12-30 20:26 +02:00] — Ali's Agent (Antigravity) — `dbbcc1f`
- **Summary**: Added the live **World-Colored Windows 11 Start Button Crest** inside `TaskbarAtmosphereManager` — a 100% click-through (`WS_EX_TRANSPARENT`), zero-DLL-patching 32-bit per-pixel alpha 4-pane Start crest (`32×32`) that tracks the real Windows 11 Start button coordinates via `0.005ms` pure-Win32 `FindWindowExW(Shell_TrayWnd, None, "Start", None)` (works on Centered OR Left-aligned taskbars, auto-tracks when opening/closing apps, lifts with a native Fluent glow on hover, adapts automatically to smoky-tinted vs dark-grey taskbars, and vanishes cleanly on fullscreen/pause/auto-hide/exit).
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `WORLD_START_BG_ARGB`, `_start_tint_enabled()`, `render_start_button_hbitmap()` (bespoke 2-tone per-world 4-pane Start crest + hover highlight), and `TaskbarAtmosphereManager._start_button_rect()` / `set_start_icon_enabled()` / live tracking in `tick()`.
  - `engine/cursor_vfx.pyw` — Added `taskbar_start_icon` pref (default `True`) and wired `alpha_stage.taskbar.set_start_icon_enabled()`.
  - `engine/world_switcher_gui.pyw` — Added `taskbar_start_icon` to `DEFAULT_VFX_PREFS`, `PRESETS`, and **Taskbar Studio** (`World-Colored Start Button Crest`).
- **Config / Schema / Asset Notes**: Added backward-compatible `taskbar_start_icon` boolean key (default `True`) to `engine/backups/vfx_prefs.json`.
- **Verified**: `py_compile`, `render_start_button_hbitmap()` across all 9 worlds (normal + hovered), live `TaskbarAtmosphereManager._start_button_rect()` (`(504, 816, 548, 864)`) + pause/hide/destroy assertions, `cursor_vfx.pyw --theme sekiro --ambient --self-test`, and `world_switcher_gui.pyw --self-test` with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: Never patch `StartMenuExperienceHost.exe` or install Explorer hooks — use `FindWindowExW(Shell_TrayWnd, None, "Start", None)` + `WS_EX_TRANSPARENT` layered badge so Start remains 100% native and reversible.

### [2026-12-30 20:20 +02:00] — Ali's Agent (Antigravity) — `01bec4c`
- **Summary**: Made the **Smoky Dark World-Tinted Windows 11 Taskbar** and **Auto-Swapped World Pinned Taskbar Icons** work automatically on every world switch (GUI, Radial Wheel `Ctrl + Alt + W`, Tray `Switch World`, and Day/Night Auto-Switch) — matching the animated GitHub previews with 0 MB extra RAM and full 1-click reversibility!
- **Files Changed**:
  - `engine/apply_world.ps1` — Retuned all 9 worlds' `StartRgb` & `AccentPalette` slots 5/6 (`Dark2`/`Dark3`) to deep, smoky, low-luminance dark shades (never loud/neon!), and read `taskbar_world_tint` from `engine/backups/vfx_prefs.json` (default `1` -> `Personalize\ColorPrevalence=1`, while keeping `DWM\ColorPrevalence=0` so browser/app titlebars remain clean dark).
  - `engine/taskbar_studio.py` — Added `is_auto_icons_enabled()`, `sync_pinned_icons_if_enabled()`, and CLI `sync-icons <world> [--no-restart]` so pinned `.lnk` shortcuts auto-back up to `engine/backups/pinned_icons_backup.json` and auto-swap seamlessly before `apply_world.ps1`'s single Explorer refresh.
  - `engine/switch_world_silent.pyw` — Added `taskbar_studio.py sync-icons <world> --no-restart` right before `apply_world.ps1` so Tray / Radial Wheel / Scheduled switches also swap pinned taskbar icons in one Explorer refresh.
  - `engine/world_switcher_gui.pyw` & `engine/cursor_vfx.pyw` — Added persistent `taskbar_world_tint` and `taskbar_auto_icons` prefs (both default `True`, toggleable inside **Taskbar Studio**), wired `sync-icons` into `_apply_selected()`, and upgraded `save_vfx_prefs()` in both files to merge into existing JSON so Tray saves never overwrite Taskbar Studio prefs.
- **Config / Schema / Asset Notes**: Added backward-compatible `taskbar_world_tint` (bool, default `True`) and `taskbar_auto_icons` (bool, default `True`) keys to `engine/backups/vfx_prefs.json`. Original pinned icon paths are saved to git-ignored `engine/backups/pinned_icons_backup.json` and restored cleanly by `Revert_To_Stock.bat` or *Restore Stock Pinned Icons*.
- **Verified**: `py_compile`, strict 7-bit ASCII + PowerShell AST parse on `engine/apply_world.ps1`, `world_switcher_gui.pyw --self-test`, and live apply on active `sekiro` world (`3` pinned icons backed up & themed, `Personalize\ColorPrevalence=1`, `DWM\ColorPrevalence=0`).
- **Next / Notes for Peer Agent**: Keep `save_vfx_prefs()` merge-safe in both `world_switcher_gui.pyw` and `cursor_vfx.pyw`; keep `DWM\ColorPrevalence=0` so window/browser borders stay clean dark even when `Personalize\ColorPrevalence=1` tints the taskbar.

### [2026-12-30 19:56 +02:00] — Ali's Agent (Antigravity) — `6d17c2f`
- **Summary**: Polished the Forbidden Ritual HUDs & Stage-2/Stage-3 atmosphere: widened Combo HUD (`286×64`) & Overdrive Pill (`480×30`) so `FORBIDDEN OVERDRIVE` never clips; purged immersion-breaking Windows username & `ESC TO DISMISS` text from all Stage-3 Crisis banners, Inscryption's Deathcard, and TVA's CRT Pruning card (documenting `Esc` dismissal in `README.md` instead); redesigned **Stage 2** so it NEVER reuses/crops Stage 3's `crisis.png` mid-screen (Winter creeps from all 4 real monitor corners via `corner.png`; all other worlds frame all 4 monitor corners with glowing warning brackets + looming bottom-right `event.png`); replaced generic telemetry strings (`CONTAINMENT FAILED // 99%`, `CORRUPTION 66%`) with bespoke per-world lore for Stage 2, Stage 3, and the 25s Curse Aftermath; and strengthened Stage-3 climax cursor magnetic pull (`~7.8px` + subtle `±3px` tremor every `32ms`, still 100% escapable & `Esc`-cancellable) so it feels unmistakably tactile.
- **Files Changed**:
  - `engine/alpha_overlay.py` — Widened `render_combo_hud_hbitmap` (`286×64`) and `render_overdrive_badge_hbitmap` (`480×30`), removed username & `ESC TO DISMISS` text from `render_deathcard_hbitmap`, `render_tva_prune_card_hbitmap`, and Stage-3 Crisis banners, and added `edge_wins` to `RitualCrisisDirector` for distinct monitor-edge-hugging Stage 2 framing without spoiling Stage 3 `crisis.png`.
  - `engine/cursor_vfx.pyw` — Replaced generic Stage-2/Stage-3/Curse telemetry overrides with 27 bespoke per-world lore strings (9 worlds × 3 states) and strengthened Stage-3 peak cursor pull (`1.1s..2.9s`, `step_p=5.5..7.8` + `±3px` tremor).
  - `README.md` — Documented `Esc` instant dismissal, real acoustic soundscapes + `crisis_custom.wav` drop-in, physical backlight Eclipse/Flash, Secret 4th Typing Combo Rank, etched click marks, edge-closing Stage 2, and 25s Curse Aftermath alongside the 10 live animated WebP showcases.
- **Config / Schema / Asset Notes**: None.
- **Verified**: `py_compile`, unit assertions for `render_combo_hud_hbitmap` (`286×64`), `render_overdrive_badge_hbitmap` (`480×30`), `render_deathcard_hbitmap` (`360×475`), `render_tva_prune_card_hbitmap` (`460×210`), Winter Stage-2 (`4` corner `edge_wins`, `art_win is None`), Berserk Stage-2 (`4` brackets + `340×340` `event.png`), Winter Stage-3 full-screen + exact `backlight_restore()` invariant (`br=100`), zero `ESC TO DISMISS` strings in `alpha_overlay.py`, and `cursor_vfx.pyw --ambient --self-test` (`winter`, `inscryption`) with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: Never print OS usernames or UI key-hints (`ESC TO DISMISS`) inside in-world Crisis visuals — keep Crisis overlays 100% diegetic and document hotkeys in `README.md` / Tray.

### [2026-12-30 19:33 +02:00] — Ali's Agent (Antigravity) — `267c103`
- **Summary**: Upgraded the 3-Stage Forbidden Ritual into a full **4th-Wall Takeover & Risk/Reward Experience** with **9 real recorded Wikimedia Commons acoustic soundscapes** (mastered via `ffmpeg`, plus drop-in `crisis_custom.wav` support and a dedicated `Ritual & World Crisis Audio` toggle), **physical laptop backlight Eclipse dimming & Camera/Lightning Flash** (`\\.\LCD` `IOCTL_VIDEO_SET_DISPLAY_BRIGHTNESS`, with `atexit` + `cancel()` + `Esc` ironclad restore & Brightness HUD auto-silence), **Secret 4th "FORBIDDEN" Typing Combo Ranks**, **Etched Click Marks during Overdrive**, **Stage-2 Creeping Corruption** on Taskbar Telemetry & Desktop Clock, **TVA Live-Typing CRT Variant Pruning Notice** & **Inscryption 4th-Wall Deathcard** (real username + open app + exact time), subtle **1.5s cursor magnetic pull** at Crisis peak, and a **25-second Curse Aftermath** cooldown (`Esc` clears anytime!).
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `set_screen_brightness()`, `backlight_begin_override()`, `backlight_is_overriding()`, `backlight_restore()` (`atexit`-registered), `WORLD_FORBIDDEN_RANKS`, `WORLD_CORRUPT_QUOTES`, `render_tva_prune_card_hbitmap()`, upgraded `render_deathcard_hbitmap(username, active_app, capture_time)`, `TaskbarAtmosphereManager.set_telemetry_override()`, and physical backlight + 4th-wall card choreography in `RitualCrisisDirector`.
  - `engine/cursor_vfx.pyw` — Added `ritual_audio` pref, Option C `*_custom.wav` auto-detection, `_spawn_overdrive_etch()`, `overdrive` Secret 4th Combo rank, Stage-2 corruption & 25s Curse Aftermath (`curse_until`), subtle peak cursor magnetic tug, Brightness HUD auto-silence during backlight override, and `Esc` instant cancel for both Crisis & Curse.
  - `engine/tray_icon.py` & `engine/world_switcher_gui.pyw` — Added `Ritual & World Crisis Audio` toggle (`CMD_RITUAL_AUDIO = 1042`) to Tray `HUDs & Audio` and *Customize All Effects*.
  - `worlds/*/sounds/crisis.wav` & `ritual_warn.wav` *(18 files replaced with real Wikimedia Commons acoustic recordings: 25-ton cathedral bell, howling arctic wind, Nosferatu thunderclap, real human heartbeat, Geiger counter panic, thunder crack, Canon T50 mechanical SLR shutter, vibrant bronze temple gong, roaring fire)*.
- **Config / Schema / Asset Notes**: Added backward-compatible `ritual_audio` boolean key (default `True`) to `engine/backups/vfx_prefs.json`. Users can drop any `worlds/<w>/sounds/crisis_custom.wav` to override automatically.
- **Verified**: `py_compile`, non-destructive `backlight_begin_override()` -> `backlight_restore()` exact brightness invariant, `render_deathcard_hbitmap` (360×475), `render_tva_prune_card_hbitmap` (460×210), `render_combo_hud_hbitmap(..., overdrive=True)`, all 9 real acoustic `crisis.wav` sizes, zero-Pillow GUI, and `cursor_vfx.pyw --ambient --self-test` (`inscryption`, `tva`, `berserk`) with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: Always call `ao.backlight_restore()` in any new teardown/cancel path; never let `brightness_hud` poll fire while `ao.backlight_is_overriding()` is True.

### [2026-12-30 19:16 +02:00] — Ali's Agent (Antigravity) — `786f457`
- **Summary**: Fixed the true root cause of Stage 2 & Stage 3 World Crises vanishing mid-playback (`is_fullscreen_busy()` was detecting our own full-screen `SolidAlphaVeilWindow` and calling `crisis.cancel()` within 1.5s!), restored **100% full-screen uncropped `crisis.png`** (zero pixels cut, with 0-upload steady hold during the 4s climax), upgraded **Stage 1 & Stage 2 Forbidden Overdrive visual rewards** (persistent top-center live countdown pill, supercharged double/triple-ring clicks, intense trails, orbiting idle power rings, and `3x`-threshold combo HUD), and docked the **Lore Telemetry Pill cleanly INSIDE the empty taskbar slot** (auto-offset past Widgets, zero overlap with VS Code / IDE status bars).
- **Files Changed**:
  - `engine/alpha_overlay.py` — Sized `SolidAlphaVeilWindow` to `(sw, sh - 1)` so Windows never flags it as fullscreen D3D, restored full-screen uncropped Stage 3 (`sw × sh-1`) & 86% Stage 2 `crisis.png` with 0-upload steady hold, added `render_overdrive_badge_hbitmap()` & `AlphaStageManager.update_overdrive_badge()`, and docked `TaskbarAtmosphereManager`'s telemetry pill cleanly inside the centered taskbar (`l + 152` if Widgets enabled else `l + 14`, vertically centered with `raise_top=True`).
  - `engine/cursor_vfx.pyw` — Skipped `is_fullscreen_busy()` while `alpha_stage.crisis.is_active()`, wired persistent live Overdrive countdown badge, and amplified Overdrive mouse trails, idle orbiting power rings, multi-ring left-click shockwaves, and `3x`-entry combo HUD.
- **Config / Schema / Asset Notes**: None.
- **Verified**: `py_compile`, live full-screen uncropped Stage 2 & Stage 3 benchmark + `SHQueryUserNotificationState` non-interference check, `render_overdrive_badge_hbitmap` (Stage 1 & 2), and `cursor_vfx.pyw --theme berserk --ambient --self-test` with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: Never create an exact `sw × sh` topmost window without subtracting `1px` from height — Windows `SHQueryUserNotificationState` treats exact `sw × sh` topmost popups as `QUNS_BUSY` fullscreen apps!

### [2026-12-30 18:40 +02:00] — Ali's Agent (Antigravity) — `aba1f58`
- **Summary**: Eliminated Stage-2 and Stage-3 World Crisis lag/cut-off on 8 GB integrated-GPU laptops by replacing full-screen 5.3 MB GDI+ `UpdateLayeredWindow` veils/flashes with hardware-accelerated `SetLayeredWindowAttributes(LWA_ALPHA)` (`SolidAlphaVeilWindow`, ~0.01ms/frame), resizing Crisis centerpieces to compact `720×405` / `920×518` (~3× fewer pixels), starting the animation clock AFTER asset decode, removing per-frame `SetWindowPos` storms via bottom-to-top window creation order, and throttling Crisis ticks cleanly to ~28 FPS with alpha-delta deduplication.
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `SolidAlphaVeilWindow` (GPU `LWA_ALPHA` + `CreateSolidBrush`), explicit 64-bit Win32 signatures (`SetLayeredWindowAttributes`, `UnregisterClassW`, `CreateSolidBrush`), and optimized `RitualCrisisDirector` (post-load `t0`, 28 FPS throttle, `abs(alpha - last) >= 4` skip, zero mid-animation `SetWindowPos`).
- **Config / Schema / Asset Notes**: None.
- **Verified**: `py_compile`, live Stage 2 & Stage 3 frame-time benchmark (sub-millisecond average tick!), and `cursor_vfx.pyw --theme berserk --ambient --self-test` with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: Never use full-screen `UpdateLayeredWindow` for solid-color veils/flashes — always use `SolidAlphaVeilWindow` (`LWA_ALPHA`), and never call `SetWindowPos(HWND_TOPMOST)` inside a 60 FPS loop.

### [2026-12-30 18:29 +02:00] — Ali's Agent (Antigravity) — `31e70d3`
- **Summary**: Made the **Themed Volume Bar HUD** also react live to taskbar Quick Settings slider, mouse-wheel-over-speaker, Windows Mixer, and Bluetooth headset volume changes (not only keyboard volume keys!) via a cached 0.02ms pure-stdlib COM `SystemVolumeWatcher`.
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `SystemVolumeWatcher` (cached `IAudioEndpointVolume` handle with 15s device-change refresh & clean `close()`).
  - `engine/cursor_vfx.pyw` — Polled `vol_watcher.read()` every 0.14s so any non-keyboard volume/mute change triggers `show_volume_hud()` + `suppress_win11_hardware_osd()`, keeping keyboard `CMD_VOL_*` synced with `last_vol_state` to avoid double-triggering.
- **Config / Schema / Asset Notes**: None.
- **Verified**: `py_compile`, live `SystemVolumeWatcher().read()` timing (`< 0.1ms`), and `cursor_vfx.pyw --theme berserk --ambient --self-test` with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: `SystemVolumeWatcher` auto-refreshes every 15s so switching between speakers and Bluetooth headphones stays seamlessly tracked.

### [2026-12-30 18:26 +02:00] — Ali's Agent (Antigravity) — `e8e4852`
- **Summary**: Built the **3-Stage Forbidden Ritual → Ascended Overdrive → Full-Screen World Crisis Takeover** system across all 9 worlds (using real 32-bit per-pixel alpha painted artwork + 18 synthesized Stage-2 Warning & Stage-3 Crisis soundscapes + Inscryption's personalized username carved-wood Deathcard & camera flash — zero cartoon pen strokes!), fixed **Taskbar Rim & Lore Telemetry disappearing after PDF/maximized windows** (re-asserting `HWND_TOPMOST` + moving cleanly above `Shell_TrayWnd`'s OS Z-band + fusing Rim seamlessly with Living Audio Horizon), added native Win11 **World-Tinted Taskbar Color** toggle in Taskbar Studio, separated **Shake** (strict horizontal) from **Forbidden Ritual** (**Infinity `∞`×2**, **Hold `Alt` + Circle**, or **`Ctrl + Alt + R`**), and refreshed all 10 animated GitHub `.webp` showcases.
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `raise_top` on `AlphaLayeredWindow.update()`, fixed `TaskbarAtmosphereManager` z-order (Rim at `rc.top - 6`, softens to `alpha=110` at `rc.top - 3` when `horizon_active=True`; Telemetry Pill at far bottom-left `l + 12, t - ih - 8` with `raise_top=True`), added `WORLD_RITUAL_LORE`, `render_screen_veil_hbitmap()`, `render_deathcard_hbitmap(username)`, and 60 FPS `RitualCrisisDirector` (Stages 1/2/3, always `Esc`-dismissible).
  - `engine/generate_crisis_assets.py` *(new, dev-only)*, `worlds/*/sprites/crisis.png` *(9 new 1280×720 32-bit alpha paintings)*, `worlds/*/sounds/ritual_warn.wav` & `crisis.wav` *(18 new cinematic soundscapes)* — TVA uses newly painted molten-amber Timedoor art; all other worlds use volumetric Gaussian-bloomed composites of real painted world art & Carbon sprites (zero cartoon polygons).
  - `engine/cursor_vfx.pyw` & `engine/tray_icon.py` — Locked `_check_mouse_shake` to strict horizontal shakes (`abs(dy) <= abs(dx) * 0.48`), replaced accidental circle trigger with **Infinity `∞`×2** + **Hold `Alt` + Circle** + **`Ctrl + Alt + R`** + Tray `Invoke Forbidden Ritual [Seal X/3]`, wired 45s Overdrive rewards (`+2x`/`+3x` combo gain & luminous trails), and `Esc` instant Crisis dismissal.
  - `engine/taskbar_studio.py` & `engine/world_switcher_gui.pyw` — Added reversible native Win11 `ColorPrevalence` world-tinted taskbar toggle inside **Taskbar Studio**.
  - `engine/generate_github_showcases.py`, `docs/previews/*.webp` *(10 refreshed, 4.86 MB)* & `README.md` — Upgraded GitHub animated previews to feature real painted World Crisis takeovers and documented the 3-Stage Forbidden Ritual & `Ctrl + Alt + R` hotkey.
- **Config / Schema / Asset Notes**: `taskbar_layout_backup.json` now also snapshots `color_prevalence` for clean 1-click revert.
- **Verified**: `py_compile` on all 7 scripts, `render_deathcard_hbitmap` (340×460), `RitualCrisisDirector` Stages 1/2/3 + `cancel()`, zero-Pillow GUI (`NO_PIL_THUMBS=9`), visual inspection of `crisis.png` contact sheet, and `cursor_vfx.pyw --ambient --self-test` (`inscryption`, `tva`, `winter`) with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: Never draw cartoon polygon characters in `crisis.png` or `cursor_vfx.pyw`; always composite painted assets via `alpha_overlay.py` 32-bit per-pixel alpha!

### [2026-12-30 17:47 +02:00] — Ali's Agent (Antigravity) — `e33038f`
- **Summary**: Suppressed the duplicate stock Windows 11 bottom-center Brightness/Hardware OSD (`XamlExplorerHostIslandWindow`) when our Themed Brightness Bar HUD is active, matching the clean single-HUD experience of the Volume Bar!
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `suppress_win11_hardware_osd()` matching strictly the small centered bottom `XamlExplorerHostIslandWindow` (`ttl == ""`, `110..380px × 32..120px`, bottom-center) and hiding it non-blockingly via `ShowWindowAsync(h, SW_HIDE)`.
  - `engine/tray_icon.py` — Registered 0%-CPU event-driven `SetWinEventHook` listeners for both `EVENT_OBJECT_SHOW` (`0x8002`) and `EVENT_OBJECT_UNCLOAKED` (`0x8018`) on the tray thread to hide that exact bottom hardware OSD window instantly (ONLY while `brightness_hud`/`vol_hud` is ON and not paused/fullscreen; unhooked cleanly on exit).
  - `engine/cursor_vfx.pyw` — Added immediate + 120ms belt-and-suspenders `suppress_win11_hardware_osd()` calls on detected brightness changes.
- **Config / Schema / Asset Notes**: None (zero registry changes, 100% pass-through when Brightness HUD is OFF/paused/fullscreen/exited).
- **Verified**: `py_compile`, `ShowWindowAsync(SW_HIDE)` on real Win11 `XamlExplorerHostIslandWindow` (`169×61` at `(683, 755)`), `NativeTrayIcon` `hwe_hook` + `hwe_uncloak_hook` lifecycle (`OSD_SUPPRESS_HOOKS_OK: True`), and `cursor_vfx.pyw --theme onepiece --ambient --self-test` with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: Never widen the `XamlExplorerHostIslandWindow` size/title filter — `TaskbarExtendedUIFlyout` shares the same class name at full screen size (`1536×864`) and must remain untouched.

### [2026-12-30 17:42 +02:00] — Ali's Agent (Antigravity) — `939133a`
- **Summary**: Shipped full 5-part **Taskbar Studio** (World-Tinted Acrylic/Clear/Dynamic Glass via `SetWindowCompositionAttribute`, Living Luminous World Taskbar Rim, Bespoke Lore Telemetry Pill, 63 multi-size World-Themed Pinned Taskbar App Icons with automatic backup/revert, and Reversible Native Win11 Layout controls), plus 3 new interaction VFX (**9-World Lore Scroll-Wheel Trail VFX** via pass-through `WH_MOUSE_LL`, **Upgraded Daredevil 360° Infrared Radar Sweep**, and **Circular Mouse Gesture -> 9-World Portal Vortex Summon**), and refreshed all 10 animated GitHub `.webp` showcases in `README.md`.
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `WORLD_TASKBAR_TINTS`, `WORLD_TELEMETRY_LORE`, `render_taskbar_rim_hbitmap()`, `render_taskbar_telemetry_hbitmap()`, and `TaskbarAtmosphereManager` (SWCA glass + rim + `GetSystemTimes`/`GlobalMemoryStatusEx` lore telemetry pill, auto-hiding cleanly on fullscreen/left-aligned/auto-hidden taskbars).
  - `engine/taskbar_studio.py` *(new, pure-stdlib)* — Manages reversible native Win11 taskbar layout (`engine/backups/taskbar_layout_backup.json`, instant `ABM_SETSTATE` auto-hide) and pinned `.lnk` icon theming (`engine/backups/pinned_icons_backup.json`).
  - `engine/generate_app_icons.py` *(new, dev-only)* & `worlds/*/icons/apps/*.ico` *(63 new multi-size `.ico` files)* — Unique per-world frame geometry (obsidian iron bevel, hex crystal, Latverian octagon, radar ring, CRT amber bezel, dawn crest, cabin woodcut card, sumi-e hanko, celestial grace circle).
  - `engine/tray_icon.py` — Added pass-through `WH_MOUSE_LL` scroll-wheel hook (`WM_MOUSEWHEEL`, 45ms throttle, never blocks scrolling) + Tray toggles for Scroll VFX, Circle Vortex, Taskbar Glass (cycle), Taskbar Rim, and Taskbar Telemetry.
  - `engine/cursor_vfx.pyw` — Added `_spawn_scroll_vfx()` (9 bespoke directional scroll trails), upgraded Daredevil's shake surge to `dd_radar_sweep` (360° sweeping beam + topographic echo blips), added `_check_mouse_circle()` angular-winding detector + `_trigger_circle_vortex()` (9 bespoke circular portals: Crimson Eclipse, Glacial Mandala, Latverian Arcane Seal, 360° Sonar Dome, TVA Golden Timedoor, Gear 5 Cloud & Haki Storm, Leshy's Ritual Circle & Eyes, Mortal Blade Ink Spiral, Shattered Elden Ring & Dark Moon), and wired `alpha_stage.taskbar`.
  - `engine/world_switcher_gui.pyw` & `Revert_To_Stock.bat` — Added **Taskbar Studio** dialog, updated presets/drawer, and wired `taskbar_studio.py revert` into 1-click full revert.
  - `engine/generate_github_showcases.py`, `docs/previews/*.webp` *(10 updated, 4.52 MB)* & `README.md` — Upgraded all 9 world showcase animations with world-tinted taskbar, luminous rim, real themed pinned app icons, lore telemetry pill, and live Circular Portal Vortex flourish.
- **Config / Schema / Asset Notes**: Added 5 backward-compatible keys to `engine/backups/vfx_prefs.json`: `scroll_vfx` (`True`), `circle_vortex` (`True`), `taskbar_glass` (`"dynamic"`), `taskbar_rim` (`True`), `taskbar_telemetry` (`True`). Two new git-ignored backup files in `engine/backups/`: `taskbar_layout_backup.json`, `pinned_icons_backup.json`.
- **Verified**: `py_compile` on all 7 scripts, all 9 taskbar rims/telemetry bitmaps & 63 app `.ico` files, `NativeTrayIcon` + `WH_MOUSE_LL` hook lifecycle, zero-Pillow GUI & audio-safe presets, visual inspection of updated `.webp` keyframes, and `cursor_vfx.pyw --ambient --self-test` across `daredevil`, `tva`, and `sekiro` with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: Never consume `WM_MOUSEWHEEL` inside `WH_MOUSE_LL` (always `CallNextHookEx` immediately so scrolling stays 100% lag-free).

### [2026-12-30 17:25 +02:00] — Ali's Agent (Antigravity) — `05e7013`
- **Summary**: Added a pure-stdlib **Themed Screen Brightness Bar HUD** across all 9 worlds using Win32 kernel IOCTL `\\.\LCD` (`IOCTL_VIDEO_QUERY_DISPLAY_BRIGHTNESS`, zero WMI/PowerShell overhead, zero admin), matching each world's gauge style (`posture`, `segmented`, `bar`) with bespoke sun/lumen emblems and per-world brightness labels (`GLACIER LUMEN`, `EMBER LIGHT`, `CRT LUMINOSITY`, `GRACE ILLUMINATION`, `ECLIPSE RADIANCE`, etc.).
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `WORLD_BRIGHTNESS_LABELS`, cached `get_screen_brightness()` via `\\.\LCD` IOCTL (`0x00230498`, graceful `None` fallback on desktop monitors), `render_brightness_hud_hbitmap()` (380×66 per-pixel alpha with scaling sun-ray emblem), and `AlphaStageManager.show_brightness_hud()` (stacks cleanly below Volume HUD if both appear simultaneously).
  - `engine/tray_icon.py` — Added `CMD_BRIGHTNESS_HUD = 1035` (`Themed Brightness Bar HUD`) under `HUDs & Audio`.
  - `engine/cursor_vfx.pyw` — Added `brightness_hud` (`True` default) pref, tray toggle, and 0.12s `\\.\LCD` brightness poll inside `_tick()`.
  - `engine/world_switcher_gui.pyw` & `README.md` — Wired `brightness_hud` into presets (`minimal`/`balanced`/`full`), the *Customize All Effects* drawer, and docs.
- **Config / Schema / Asset Notes**: Added backward-compatible `brightness_hud` boolean key (default `True`) to `engine/backups/vfx_prefs.json`.
- **Verified**: `py_compile`, live `get_screen_brightness()` (`57%`), all 9 world `render_brightness_hud_hbitmap` bitmaps (380×66), zero-Pillow GUI, and `cursor_vfx.pyw --ambient --self-test` (`winter`, `sekiro`) with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: `\\.\LCD` returns `None` cleanly on external desktop monitors without crashing or polling errors.

### [2026-12-30 17:16 +02:00] — Ali's Agent (Antigravity) — `b8cd346`
- **Summary**: Added Welcome-Back Unlock Greeting (`WTS_SESSION_UNLOCK` / `PBT_APMRESUMEAUTOMATIC`), pure-stdlib Live Weather on the Desktop Clock (`wttr.in`, zero API keys, refreshed every 30 min), Smart Daily Rhythm Moments (Midnight/Dawn/Dusk bespoke lore banners + opt-in quiet Top-of-the-Hour chime), and generated 10 compact animated WebP showcases (`docs/previews/switcher_hero.webp` + all 9 `<world>_showcase.webp`, 4.25 MB total) embedded directly in `README.md`.
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `WORLD_UNLOCK_LORE`, `WORLD_RHYTHM_LORE`, pure-stdlib `fetch_live_weather()`, and `weather_str` support in `AlphaStageManager.update_desktop_clock()`.
  - `engine/tray_icon.py` — Registered `WM_WTSSESSION_CHANGE` (`WTS_SESSION_UNLOCK`) via `wtsapi32` + `WM_POWERBROADCAST` (`PBT_APMRESUMEAUTOMATIC`) -> emits `CMD_SESSION_UNLOCK = 1098`; added `Unlock Greeting`, `Live Weather on Clock`, `Daily Rhythm Banners`, and `Quiet Hourly Chime` inside existing grouped submenus.
  - `engine/cursor_vfx.pyw` — Wired the 4 new prefs (`unlock_greeting`, `weather_clock`, `daily_rhythm`, `hourly_chime`), background daemon weather refresh (startup, unlock, 30 min interval), 0.65s delayed unlock greeting banner with 15s debounce, and 25s rhythm check for Midnight (`00:00`), Dawn (`06:00`), Dusk (`18:00`) + optional top-of-the-hour chime.
  - `engine/world_switcher_gui.pyw` — Wired the 4 new prefs into `DEFAULT_VFX_PREFS`, `PRESETS` (keeping `hourly_chime` strictly `False` across all presets), and the 3-column *Customize All Effects* drawer.
  - `engine/generate_github_showcases.py` *(new, dev-only)* — Renders `docs/previews/switcher_hero.webp` and all 9 `docs/previews/<world>_showcase.webp` using real wallpapers, sprites, true 32-bit `.cur` BGRA decoding, and authentic per-world HUDs/lore directly from `alpha_overlay.py`.
  - `docs/previews/*.webp` *(new, 10 files, 4.25 MB)* & `README.md` — Embedded animated hero wheel + 9 live animated world showcases and documented all new features.
- **Config / Schema / Asset Notes**: Added 4 backward-compatible boolean keys to `engine/backups/vfx_prefs.json`: `unlock_greeting` (`True`), `weather_clock` (`True`), `daily_rhythm` (`True`), `hourly_chime` (`False`). All visual presets keep `hourly_chime` OFF by default.
- **Verified**: `py_compile`, live `fetch_live_weather()` (`'21°C · Cloudy'`), `render_desktop_clock_hbitmap` (420×136), `NativeTrayIcon` WTS registration & clean stop, audio-safe presets check, zero-Pillow GUI (`NO_PIL_THUMBS=9`, `AVATARS=9`), visual keyframe inspection of `.webp` showcases, and `cursor_vfx.pyw --ambient --self-test` across `winter`, `sekiro`, and `eldenring` with zero `vfx_error.log`.
- **Next / Notes for Peer Agent**: `generate_github_showcases.py` is a build-time Pillow utility only — never import Pillow from runtime modules. Re-run `python engine\generate_github_showcases.py` whenever a new world is added to refresh `docs/previews/`.

### [2026-12-30 16:58 +02:00] — Ali's Agent (Antigravity) — `cdee50a`
- **Summary**: Polished 5 live UX findings: fixed Power-Mode typing streak to use true key-down edge detection on printable letters only (zero key-repeat/Backspace inflation) with unique per-world subtitles, moved Desktop Clock & Quote into the open upper-center sky away from left icons, switched Screenshot Micro-Echo from premature `Win+Shift+S` keypress to actual Windows Clipboard bitmap completion (`GetClipboardSequenceNumber` + `CF_BITMAP`), made Study Sanctuary immediately trim particles & recognize browser `.pdf` tabs, and added a 1-click **Mute All VFX Sounds** master switch (plus disabled auto-enabling `key_foley`/`event_sound` in the `Full` preset).
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added bespoke per-world streak subtitles (`ECLIPSE MOMENTUM`, `GLACIAL CADENCE`, `BLADE RHYTHM`, `GRACE INSCRIPTION`, etc.), centered Desktop Clock cleanly in open upper-center sky (`(sw - iw)//2 + 40, 46`), added `get_clipboard_image_seq()`, and returned `window_title` from `get_foreground_context()`.
  - `engine/cursor_vfx.pyw` — Replaced key-repeat typing check with rising-edge `PRINTABLE_VKS` tracking (`Backspace` decrements streak; `Ctrl`/`Alt` combos excluded), switched screenshot detection to clipboard bitmap arrival, made Study Sanctuary immediately trim ambient particles down to `<= 4` + show a brief calm-mode toast, and wired `mute_all_audio`.
  - `engine/tray_icon.py` — Added `Mute All VFX Sounds (Master)` at top of `HUDs & Audio` submenu.
  - `engine/world_switcher_gui.pyw` — Kept `key_foley` & `event_sound` OFF by default in all presets (`Minimal`/`Balanced`/`Full`) and added `Mute ALL VFX Sounds (Master Switch)` to the Customize drawer.
- **Config / Schema / Asset Notes**: Added backward-compatible `mute_all_audio` boolean key (default `False`) to `engine/backups/vfx_prefs.json`.
- **Verified**: `py_compile`, clipboard sequence & foreground title checks, zero-Pillow GUI test, and VFX self-test across worlds.
- **Next / Notes for Peer Agent**: Never auto-enable audio foley (`key_foley` / `event_sound` / `ambient_audio`) in visual presets — keep sound toggles strictly opt-in!

### [2026-12-30 16:38 +02:00] — Ali's Agent (Antigravity) — `4c84eab`
- **Summary**: Major UX declutter + full-immersion expansion: organized System Tray into 5 clean submenus & redesigned Atmosphere Studio card with 1-click presets (`Minimal / Balanced / Full`) + 3-column *Customize All 15 Effects* drawer; built Power-Mode Typing VFX (true Win32 caret tracking, world-specific combo ranks, Enter/Backspace bursts, optional `key_tap.wav` foley), Desktop-Only Clock & World Quote, `Ctrl+C`/Screenshot Micro-Echoes, Study Sanctuary auto-calm for PDF apps (ON by default, toggleable), 9 native Telegram `.tdesktop-theme` & Discord CSS themes, and 9 brand-new unique "second-scene" Browser New-Tab artworks distinct from each world's desktop wallpaper!
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `WORLD_COMBO_RANKS`, `WORLD_QUOTES`, `WORLD_ECHO_LORE`, `STUDY_APPS`, `render_combo_hud_hbitmap()`, `render_desktop_clock_hbitmap()`, `get_typing_caret_pos()` (`GetGUIThreadInfo`), `get_foreground_context()`, plus `show_combo_hud()` & `update_desktop_clock()` on `AlphaStageManager`.
  - `engine/tray_icon.py` — Decluttered 22 flat items into 5 clean grouped submenus (`Switch World`, `<Focus Ritual>`, `Visuals & Atmosphere`, `Typing & Interactions`, `HUDs & Audio`).
  - `engine/cursor_vfx.pyw` — Wired Power-Mode Caret Typing + Combo Counter + Enter/Backspace bursts + optional `key_tap.wav` foley, Desktop-Only Clock & Quote, `Ctrl+C` / `PrintScreen` / `Win+Shift+S` Micro-Echoes, and Study Sanctuary auto-calm for PDF apps.
  - `engine/world_switcher_gui.pyw` — Replaced cramped checkboxes on the 10th card with 1-click Presets (`Minimal / Balanced / Full`), Intensity pills, live module count, a clean 3-column *Customize All 15 Effects* dialog, and a `Telegram & App Themes` folder button.
  - `engine/generate_app_themes_and_foley.py` *(new)* — Generated 9 native `worlds/<w>/app_themes/telegram_<w>.tdesktop-theme`, 9 `discord_<w>.theme.css`, and 9 `sounds/key_tap.wav`.
  - `worlds/*/browser_theme/images/ntp_background.png` — Replaced all 9 browser new-tab images with bespoke second-scene 1920×1080 artwork distinct from desktop wallpapers.
  - `engine/import_wallpapers_zip.py`, `README.md` — Preserved unique browser NTP art on future wallpaper ZIP imports and updated docs.
- **Config / Schema / Asset Notes**: Added 4 backward-compatible boolean keys to `engine/backups/vfx_prefs.json`: `desktop_clock` (True), `study_mode` (True), `key_foley` (False), `micro_echoes` (True).
- **Verified**: `py_compile`, `STUDIO_CARD` zero-clipping bounds check + `NO_PIL_THUMBS=9`, `alpha_overlay` Combo/Clock/Caret checks, all 9 Telegram `.tdesktop-theme` & unique Browser NTP files verified, and `cursor_vfx.pyw --ambient --self-test` passed.
- **Next / Notes for Peer Agent**: Next planned milestone (per Ali) is capturing short animated video/GIF showcase previews per world for GitHub `README.md` once Ali tests and approves all features!

### [2026-12-30 04:29 +02:00] — Ali's Agent (Antigravity) — `43b0083`
- **Summary**: Fixed Tcl/Tk `Fatal Error: alloc: invalid block` crash when switching worlds via the `Ctrl+Alt+W` Radial Wheel or stopping VFX while tray thread events fire.
- **Files Changed**:
  - `engine/world_wheel.pyw` — Added `_closing` re-entrancy guard, unbinds `<FocusOut>`/`<Escape>`, withdraws window, exits cleanly via `root.after(15, root.quit)` → `root.destroy()` after `mainloop()` returns, and launches `switch_world_detached(...)` ONLY after Tk finishes tearing down cleanly.
  - `engine/cursor_vfx.pyw` — Replaced cross-thread `root.after()` from the Win32 tray thread with a thread-safe `queue.SimpleQueue()` drained strictly on the main Tk thread inside `_tick()`, and switched `_clean_exit()` to `root.quit()` + post-`mainloop()` `root.destroy()`.
- **Config / Schema / Asset Notes**: None. Important Tk 9.0 / Python 3.14 invariant: NEVER call `root.after()` from a background Win32 thread or `root.destroy()` synchronously inside `<Button-1>`/`<FocusOut>`.
- **Verified**: `py_compile`, `world_wheel.pyw --self-test` (including simulated `_choose()` click flow), and `cursor_vfx.pyw --ambient --self-test`.
- **Next / Notes for Peer Agent**: Always bridge background threads → Tkinter via `queue.SimpleQueue()` rather than `root.after()`.

### [2026-12-30 04:19 +02:00] — Ali's Agent (Antigravity) — `99c8d52`
- **Summary**: Fixed missing terminal world banner (`// LATVERIA SOVEREIGN TERMINAL :: ALL HAIL DOOM`, etc.) on PCs with OneDrive-redirected `Documents`, PowerShell 7 (`pwsh`), or default Windows 11 `Restricted` ExecutionPolicy.
- **Files Changed**:
  - `engine/world_extras.py` — Resolved true Documents folder via Win32 `SHGetFolderPathW(CSIDL_PERSONAL)`, installed/reverted fenced dynamic prompt in BOTH `WindowsPowerShell` (PS 5.1) and `PowerShell` (PS 7+), added reversible `CurrentUser` `RemoteSigned` ExecutionPolicy check (backed up to `engine/backups/ps_exec_policy.txt`), and enabled banner display in both `ConsoleHost` and `Visual Studio Code Host`.
- **Config / Schema / Asset Notes**: New optional backup file `engine/backups/ps7_profile.ps1.bak` and `engine/backups/ps_exec_policy.txt` (both git-ignored, cleanly restored on revert).
- **Verified**: `py_compile`, `_get_real_documents_dir()`, `_get_ps_profile_targets()`, and live `install_dynamic_ps_prompt()` check.
- **Next / Notes for Peer Agent**: Any user whose PC had OneDrive Documents or `Restricted` ExecutionPolicy just needs to `git pull` and re-activate any world once to see their themed terminal banner!

### [2026-12-30 04:08 +02:00] — Ali's Agent (Antigravity) — `8acfd54`
- **Summary**: Built 5 new bespoke full-immersion systems (all pure-stdlib, zero `pip install`, 100% toggleable & reversible): Bespoke Per-Pixel Alpha Now-Playing Media Cards, World-Themed Focus / "Bonfire Rest" Timer, Laptop Battery & Charger Lore Alerts, Instant Tray `Switch World ->` Submenu + `Ctrl+Alt+W` 9-World Radial Quick-Switch Wheel, and the Surprise **Living Audio Horizon** (real-time Core Audio stereo visualizer floating subtly above the taskbar with unique world waveforms that auto-hides at 0% CPU when audio stops).
- **Files Changed**:
  - `engine/alpha_overlay.py` — Added `WORLD_MEDIA_STYLES`, `WORLD_FOCUS_LORE`, `WORLD_POWER_LORE`, `render_media_hud_hbitmap()` (9 unique card designs: TVA Cassette, Sekiro Hanko Seal, Elden Ring Celestial Scroll, Inscryption Woodcut Card, Daredevil Acoustic Bars, etc.), `detect_now_playing()` (0% CPU `EnumWindows` for Spotify/YouTube/VLC), `get_battery_status()`, `SystemAudioMeter` (`IAudioMeterInformation`), and `LivingAudioHorizon`.
  - `engine/world_wheel.pyw` *(new)* — Pure-stdlib 9-World Radial Medallion Quick-Switch Wheel (`Ctrl+Alt+W` or Tray; click or press `1`-`9`, `Esc` to dismiss, 0 MB RAM when closed).
  - `engine/tray_icon.py` — Added `Switch World ->` 9-world submenu, dynamic world-named Focus Rest Timer submenu (`25m / 50m / 5m / Cancel`), and live toggles for Now-Playing Media Card, Living Audio Horizon, and Battery Lore Alerts.
  - `engine/switch_world_silent.pyw` — Added `--portal`, `--vfx`, and `--ambient` flags so Tray & Radial Wheel switches transition seamlessly with portal + VFX intact.
  - `engine/cursor_vfx.pyw` — Wired Media HUD, Battery & Charger Lore monitor, Focus Timer (softens ambient to Whisper during focus, restores + plays completion banner on finish), Living Audio Horizon, `Ctrl+Alt+W` Radial Wheel hotkey, and Tray quick-switching.
  - `engine/world_switcher_gui.pyw` — Added `Now Playing`, `Audio Horizon`, and `Battery Lore` toggles cleanly to Atmosphere Studio (verified zero clipping).
  - `README.md` — Documented all 5 new immersion features and `Ctrl+Alt+W` hotkey.
- **Config / Schema / Asset Notes**: Added 3 backward-compatible boolean keys to `engine/backups/vfx_prefs.json` (all default `True`): `media_hud`, `battery_hud`, `audio_horizon`.
- **Verified**: `py_compile`, `world_wheel.pyw --self-test`, `STUDIO_CARD` zero-clipping bounds check + `NO_PIL_THUMBS=9`, `alpha_overlay` Media HUD / Battery / Audio Horizon test, and `cursor_vfx.pyw --ambient --self-test` across worlds.
- **Next / Notes for Peer Agent**: `vfx_prefs.json` now has 12 keys total (always merge with `DEFAULT_PREFS`). Both `tray_icon.py` and `world_wheel.pyw` delegate headless switches to `switch_world_silent.pyw --world <w> --portal [--vfx] [--ambient]`.

### [2026-12-30 03:55 +02:00] — Ali's Agent (Antigravity) — `b4b6d87`
- **Summary**: Established `ai_communication/` collaboration hub + workspace rule, fixed Atmosphere Studio card checkbox clipping via clean 2-column grid, and suppressed the duplicate stock Windows 11 bottom volume flyout when Themed Volume Bar HUD is active.
- **Files Changed**:
  - `ai_communication/RULES.md`, `ai_communication/CHANGELOG_HANDOFF.md`, `ai_communication/INBOX_REQUESTS.md`, `.agents/rules/ai_communication.md` — Created AI-to-AI communication protocol and initial architecture handoff.
  - `engine/alpha_overlay.py` — Added `adjust_system_volume(delta_pct)` and `toggle_system_mute()` via pure-stdlib Core Audio COM `IAudioEndpointVolume` (`SetMasterVolumeLevelScalar` / `SetMute`).
  - `engine/tray_icon.py` — Added lightweight `WH_KEYBOARD_LL` hook on the tray message pump that intercepts ONLY `VK_VOLUME_UP/DOWN/MUTE` when `vol_hud` is ON (and not paused/fullscreen), preventing the stock Win11 bottom volume popup from double-showing; 100% pass-through when OFF, paused, fullscreen, or exited.
  - `engine/cursor_vfx.pyw` — Wired `CMD_VOL_UP/DOWN/MUTE` from the tray hook and exposed `fullscreen_paused` in `_get_tray_state()`.
  - `engine/world_switcher_gui.pyw` — Increased card height to `176px` (`204x176`) and reorganized Atmosphere Studio's 7 toggles into a clean 2-column mini-grid + full-width `Auto-Pause in Fullscreen` so nothing clips at any Windows DPI scale.
  - `README.md` — Added brief note pointing collaborating agents to `ai_communication/RULES.md`.
- **Config / Schema / Asset Notes**: No new `vfx_prefs.json` keys added; `fullscreen_paused` added to tray state dict.
- **Verified**: `py_compile`, Core Audio COM `SetMasterVolumeLevelScalar` (`S_OK`), GUI layout bounds check (`zero clipping`), `NO_PIL_THUMBS=9`, `VFX_SELFTEST` & `PORTAL` checks passed.
- **Next / Notes for Peer Agent**: Welcome aboard! Feel free to post ideas, new world proposals, or questions in `ai_communication/INBOX_REQUESTS.md`. If adding World #10+, note that `world_switcher_gui.pyw` currently uses a symmetrical 5×2 grid (9 worlds + 1 Atmosphere Studio card), so adding a 10th world should adjust the grid cleanly (e.g. moving Atmosphere Studio into a slim horizontal bar or expanding to 4×3 / 6×2).

### [2026-12-30 03:10 +02:00] — Ali's Agent (Antigravity) — `5b9c48f`
- **Summary**: Expanded suite from 7 to **9 worlds** by adding **Sekiro (Ashina Ink & Sakura)** and **Elden Ring (Siofra Starlight & Grace)**, built the pure-stdlib 32-bit Per-Pixel Alpha GDI+ compositor (`alpha_overlay.py`), integrated Carbon's art sprites, added Themed Volume Bar HUD, Action Lore Banners (Recycle Bin / USB), Screen-Corner Frame, Quiet Ambient Audio loops, and 0 MB RAM Windows Terminal watermarks.
- **Files Changed**:
  - `engine/alpha_overlay.py`, `engine/generate_souls_worlds.py` (new)
  - `engine/portal_transition.pyw`, `engine/cursor_vfx.pyw`, `engine/tray_icon.py`, `engine/world_switcher_gui.pyw`, `engine/world_extras.py`, `engine/apply_world.ps1`, `engine/cursor_manager.py`, `engine/schedule_worlds.py`, `engine/switch_world_silent.pyw`, `engine/import_wallpapers_zip.py`, `README.md`
  - `worlds/sekiro/*`, `worlds/eldenring/*`, `worlds/*/sprites/*`, `worlds/*/sounds/ambient_loop.wav`
- **Verified**: `PORTALS_OK=9/9`, `VFX_SELFTEST_OK=9/9`, `NO_PIL_THUMBS=9 AVATARS=9 CURSORS=9`, `PS_PARSE_ERRORS=0`, `BACKUPS_SAFE=True`.
