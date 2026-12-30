# Win11 Theme Worlds — Zero-Bloat 9-World Switcher

A **0 MB extra RAM**, **100% native**, and **1-click reversible** Windows 11 multi-world theming engine with a sleek native dark-mode 5×2 visual launcher. Switch your entire PC — wallpapers, lock screen, accent color, smoky dark-glass taskbar, 9 multi-size system/folder icons, native Windows sound scheme, dynamic PowerShell prompt, Windows Terminal (with subtle world watermarks!), VS Code, Cursor, Chrome/Edge theme, circular login avatars, and 15 custom cursors (with subtle breathing idle animations + optional click-state VFX) — in **one click**.

No Rainmeter. No Wallpaper Engine. No background services required.

---

## Clean Folder Layout

```text
win11-theme-worlds/
├── World_Switcher.bat    <- Sleek 9-World + Atmosphere Studio GUI (auto-closes on apply -> 0 MB RAM)
├── Revert_To_Stock.bat   <- 1-click total revert back to your stock Windows 11 setup
├── worlds/               <- All 9 worlds (berserk, winter, doom, daredevil, tva, onepiece, inscryption, sekiro, eldenring)
├── engine/               <- Unified PowerShell/Python engine + pure-stdlib 32-bit Per-Pixel Alpha HUD engine
└── ai_communication/     <- Collaborating AI-to-AI rules, handoff log & message board (optional/removable)
```

---

## The 9 Worlds

| World | Aesthetic & Accent | Signature Cursor & Prompt |
| :--- | :--- | :--- |
| **1. Berserk** | Obsidian `#0B0C10` · Deep Crimson `#A31621` · Cold Steel | Sculpted Brand of Sacrifice · `[ECLIPSE]` |
| **2. Winter** | Midnight Glacier `#08111D` · Ice Cyan `#3898D6` · Aurora Teal | Hexagonal Snow Crystal · `[GLACIER]` |
| **3. Doom** | Gunmetal `#101412` · Brushed Steel · Emerald `#1F8A4C` | Arcane Gauntlet Chevron · `[LATVERIA]` |
| **4. Daredevil** | Noir Asphalt `#0B0B0E` · Silver · Infrared Crimson `#C81D25` | Billy-Club Sonar Spire · `[RADAR]` |
| **5. TVA** | Warm Charcoal `#14110E` · Brass Amber `#D48B28` | Temporal Pruning Baton · `[SACRED TIMELINE]` |
| **6. One Piece** | Twilight Indigo `#1A1B2E` · Dawn Gold `#F5B700` · Haki Violet | Log Pose & Gear 5 Crest · `[DAWN]` |
| **7. Inscryption** | Shadowed Cabin `#151412` · Leshy Sage `#5E9E72` · Bone | Carved-Bone Quill & Card · `[CABIN]` |
| **8. Sekiro** | Sumi-e Charcoal `#121114` · Sakura `#E89BAE` · Vermilion `#E0463A` | Kusabimaru Katana Tip · `[ASHINA]` |
| **9. Elden Ring** | Siofra Teal-Indigo `#0A171F` · Starlight `#7FD8BE` · Grace `#E8C97A` | Dark Moon & Grace Spear · `[GRACE]` |

### Visual Previews

| Berserk | Winter | Doom |
| :---: | :---: | :---: |
| ![Berserk Wallpaper](worlds/berserk/assets/berserk_wallpaper.png) | ![Winter Wallpaper](worlds/winter/assets/winter_wallpaper.png) | ![Doom Wallpaper](worlds/doom/assets/doom_wallpaper.png) |
| ![Berserk Cursors](worlds/berserk/cursors/preview.png) | ![Winter Cursors](worlds/winter/cursors/preview.png) | ![Doom Cursors](worlds/doom/cursors/preview.png) |

| Daredevil | TVA | One Piece |
| :---: | :---: | :---: |
| ![Daredevil Wallpaper](worlds/daredevil/assets/daredevil_wallpaper.png) | ![TVA Wallpaper](worlds/tva/assets/tva_wallpaper.png) | ![One Piece Wallpaper](worlds/onepiece/assets/onepiece_wallpaper.png) |
| ![Daredevil Cursors](worlds/daredevil/cursors/preview.png) | ![TVA Cursors](worlds/tva/cursors/preview.png) | ![One Piece Cursors](worlds/onepiece/cursors/preview.png) |

| Inscryption | Sekiro | Elden Ring |
| :---: | :---: | :---: |
| ![Inscryption Wallpaper](worlds/inscryption/assets/inscryption_wallpaper.png) | ![Sekiro Wallpaper](worlds/sekiro/assets/sekiro_wallpaper.png) | ![Elden Ring Wallpaper](worlds/eldenring/assets/eldenring_wallpaper.png) |
| ![Inscryption Cursors](worlds/inscryption/cursors/preview.png) | ![Sekiro Cursors](worlds/sekiro/cursors/preview.png) | ![Elden Ring Cursors](worlds/eldenring/cursors/preview.png) |

---

## Quick Start (1-Click Setup)

### Requirements
- **Windows 11** + **Python 3.10+** (standard library only — **no `pip install` needed** to switch worlds or run VFX!)

### Option A — Clone & Launch
```powershell
git clone https://github.com/AliSaadeldeen/win11-theme-worlds.git
cd win11-theme-worlds
```
Double-click **`World_Switcher.bat`** → click any of the 7 world cards → click **Activate Selected World** (or double-click any card).

> **Automatic Safety Backup:** On first run on any PC, your stock Windows wallpaper, lock screen, Dark/Light mode, accent palette, Desktop icons, sound scheme, PowerShell profile, default cursors, and Windows Terminal / VS Code / Cursor `settings.json` are backed up automatically into `engine\backups\` (and never overwritten).

### Option B — Ask Antigravity
> *"Clone `https://github.com/AliSaadeldeen/win11-theme-worlds` to my PC and run `World_Switcher.bat` (or activate the Berserk / Winter / Doom / Daredevil / TVA / OnePiece / Inscryption world)."*

---

## 32-Bit Per-Pixel Alpha Immersion Engine (Optional, 100% Pure-Stdlib)
The base themes use **0 MB RAM**. Inside `World_Switcher.bat` (our native dark-mode 5×2 launcher with an **Atmosphere Studio** card, **Avatar & Cursor previews**, **Preview Sound**, **Preview Portal**, **Surprise Me**, and **Day/Night Auto-Switch**), you can independently control:
- **32-Bit Per-Pixel Alpha World Portals & Lore Art Events** *(built-in Windows `gdiplus.dll` + `UpdateLayeredWindow`, ZERO `pip install` needed!)*:
  - Switching worlds or triggering a Rare Lore Event smoothly fades in real, soft-blooming translucent artwork at the screen corners/margins — never hard strokes over your text (e.g., 4-corner hyper-detailed frosted glass crystals in **Winter**, brushstroke Perilous Kanji `危` in **Sekiro**, golden Great Rune sigil in **Elden Ring**, etched Wolf Beast Card + Leshy sage eyes in **Inscryption**, crimson Eclipse + Brand in **Berserk**, concentric Latverian magic circle in **Doom**, topographic radar spire in **Daredevil**, `ドン!!` brush calligraphy in **One Piece**, and CRT hourglass prism in **TVA**).
- **Themed Volume Bar HUD**: Pressing keyboard Volume/Mute keys fades in a sleek 1.4s themed bar reading real Windows audio (**Sekiro center-out Posture Bar**, **Elden Ring Grace Bar**, **TVA/Doom/Daredevil segmented telemetry gauge**, etc.).
- **Action-Triggered Lore Banners**: Emptying Recycle Bin (`DEATHBLOW`, `LOST GRACE DISCOVERED`, `SACRIFICE OFFERED`, `BRANCH PRUNED`, `CARD SACRIFICED`) or plugging in USB/headphones (`SHINOBI PROSTHETIC EQUIPPED`, `TALISMAN EQUIPPED`, `TEMPAD LINK ESTABLISHED`) fades in a sleek FromSoftware-style translucent banner.
- **Screen-Corner Atmospheric Frame & Quiet Ambient Soundscapes**: Optional zero-CPU static translucent corner framing (e.g., 4-corner frost in Winter) + optional quiet looping procedural ambient soundscapes (cabin hearth, night rain, Ashina temple wind, glacial wind, Siofra hum) — all auto-paused cleanly during fullscreen games & videos!
- **3-Layer Contrast Separation + Shake-to-Awaken**: Margin-framed ambient particles (`Whisper / Balanced / Storm`), contrasting cursor & click bursts (Aurora-teal ice cracks in Winter, tempered-steel swipes in Berserk, golden katana deflect sparks in Sekiro, starlight Guidance of Grace in Elden Ring), plus rapid side-to-side **Shake-to-Awaken** power surges.
- **Self-Healing System Tray Menu**: Right-click the themed tray icon anytime to toggle every single layer live (survives Explorer/taskbar restarts automatically via `TaskbarCreated` + 5s watchdog).

**Hotkeys while running:**
- `Ctrl + Alt + S` — Pause / Resume ALL VFX instantly (gaming / PDFs)
- `Ctrl + Alt + C` — Toggle **Cursor VFX** (trails, clicks & swaps) ON / OFF live
- `Ctrl + Alt + A` — Toggle **Ambient Screen Particles** ON / OFF live
- `Ctrl + Alt + E` — Toggle **Auto Rare Art Events** ON / OFF live
- `Ctrl + Alt + K` — Toggle **Typing Micro-Sparks** ON / OFF (ON by default)
- `Ctrl + Alt + I` — Toggle **Idle Cursor Aura** ON / OFF (ON by default)
- `Ctrl + Alt + Q` — Cleanly exit the background VFX app

---

## Zero-RAM Day / Night Auto-World & Terminal Banner
- **Day / Night Auto-Switch**: Click **Day/Night Auto-Switch** in `World_Switcher.bat` to pick a Day World (e.g., One Piece or Winter) and Night World (e.g., Berserk or Inscryption) — uses Windows' native Task Scheduler (`0 MB RAM`) and cleans up automatically on revert.
- **Windows Terminal Greeting & Dynamic Prompt**: Opening a fresh PowerShell tab displays a crisp 2-line themed world banner (`// TVA TEMPAD v4.2`, `// LATVERIA SOVEREIGN TERMINAL`, `// LESHYS CABIN`, etc.) above your live colored world prompt.

---

## Browser Themes & Wallpaper ZIP Importer
- **Chrome / Edge Theme**: Select any world in `World_Switcher.bat` → click **Open Browser Theme Folder** → load that exact `browser_theme` folder via `chrome://extensions` or `edge://extensions` (Developer mode → Load unpacked).
- **Drop-In Upgraded Wallpapers**: Click **Import Wallpapers ZIP** in `World_Switcher.bat` to auto-import, resize (`1920×1080` PNG), and sync browser new-tab backgrounds from a `.zip` archive.

---

## 1-Click Revert to Stock Windows
Double-click **`Revert_To_Stock.bat`** (or click **Revert All to Stock Windows** inside `World_Switcher.bat`) anytime to restore every setting cleanly.
