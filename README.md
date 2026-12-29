# Win11 Theme Worlds — Zero-Bloat 7-World Switcher

A **0 MB extra RAM**, **100% native**, and **1-click reversible** Windows 11 multi-world theming engine with a sleek visual launcher. Switch your entire PC — wallpapers, lock screen, accent color, smoky dark-glass taskbar, 9 multi-size system/folder icons, native Windows sound scheme, dynamic PowerShell prompt, Windows Terminal, VS Code, Cursor, Chrome/Edge theme, circular login avatars, and 15 custom cursors (with subtle breathing idle animations + optional click-state VFX) — in **one click**.

No Rainmeter. No Wallpaper Engine. No background services required.

---

## Clean Folder Layout

```text
win11-theme-worlds/
├── World_Switcher.bat    <- Sleek 7-World visual GUI launcher (auto-closes on apply -> 0 MB RAM)
├── Revert_To_Stock.bat   <- 1-click total revert back to your stock Windows 11 setup
├── worlds/               <- All 7 worlds (berserk, winter, doom, daredevil, tva, onepiece, inscryption)
└── engine/               <- Unified PowerShell/Python engine + local-only backups (auto-ignored by git)
```

---

## The 7 Worlds

| World | Aesthetic & Accent | Signature Cursor & Prompt |
| :--- | :--- | :--- |
| **1. Berserk** | Obsidian `#0B0C10` · Deep Crimson `#A31621` | Sculpted Brand of Sacrifice · `[ECLIPSE]` |
| **2. Winter** | Midnight Glacier `#08111D` · Ice Cyan `#3898D6` | Hexagonal Snow Crystal · `[GLACIER]` |
| **3. Doom** | Gunmetal `#101412` · Brushed Steel · Emerald `#1F8A4C` | Arcane Gauntlet Chevron · `[LATVERIA]` |
| **4. Daredevil** | Wet Asphalt `#0B0B0E` · Radar Crimson `#C81D25` | Billy-Club Sonar Spire · `[RADAR]` |
| **5. TVA** | Warm Charcoal `#14110E` · Brass Amber `#D48B28` | Temporal Pruning Baton · `[SACRED TIMELINE]` |
| **6. One Piece** | Twilight Indigo `#1A1B2E` · Dawn Gold `#F5B700` | Log Pose & Gear 5 Haki Crest · `[DAWN]` |
| **7. Inscryption** | Dark Walnut `#18120E` · Candle Amber `#E08E45` | Carved-Bone Quill & Eye Card · `[CABIN]` |

### Visual Previews

| Berserk | Winter | Doom |
| :---: | :---: | :---: |
| ![Berserk Wallpaper](worlds/berserk/assets/berserk_wallpaper.png) | ![Winter Wallpaper](worlds/winter/assets/winter_wallpaper.png) | ![Doom Wallpaper](worlds/doom/assets/doom_wallpaper.png) |
| ![Berserk Cursors](worlds/berserk/cursors/preview.png) | ![Winter Cursors](worlds/winter/cursors/preview.png) | ![Doom Cursors](worlds/doom/cursors/preview.png) |

| Daredevil | TVA | One Piece | Inscryption |
| :---: | :---: | :---: | :---: |
| ![Daredevil Wallpaper](worlds/daredevil/assets/daredevil_wallpaper.png) | ![TVA Wallpaper](worlds/tva/assets/tva_wallpaper.png) | ![One Piece Wallpaper](worlds/onepiece/assets/onepiece_wallpaper.png) | ![Inscryption Wallpaper](worlds/inscryption/assets/inscryption_wallpaper.png) |
| ![Daredevil Cursors](worlds/daredevil/cursors/preview.png) | ![TVA Cursors](worlds/tva/cursors/preview.png) | ![One Piece Cursors](worlds/onepiece/cursors/preview.png) | ![Inscryption Cursors](worlds/inscryption/cursors/preview.png) |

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

## Optional VFX Overlay, Ambient World Particles & Rare World Events
The base themes use **0 MB RAM**. Inside `World_Switcher.bat` (our Character-Select launcher with **Avatar & Cursor previews**, **Preview Sound**, **Surprise Me**, and **Day/Night Auto-Switch**), you can independently toggle:
- **Cursor VFX**: Subtle **Idle Cursor Aura** (ON by default) + kinetic trails + **Typing Micro-Sparks** (ON by default) + live click-down/hold cursor swap + right-click & middle-click signature bursts.
- **Ambient World Particles + Rare Cinematic World Events** *(mouse-independent full-screen atmosphere)*:
  - **Winter**: Falling snowflakes + occasional diagonal winter wind gust
  - **Berserk**: Rising crimson embers & ash + Eclipse upward ember surge
  - **Doom**: Emerald arcane motes + rotating octagonal Latverian seal
  - **Daredevil**: Hell's Kitchen night rain + triple corner radar-sense sweep
  - **TVA**: Sacred Timeline amber ticks + branching & pruning timeline event
  - **One Piece**: Nika dawn clouds & sparks + violet Conqueror's Haki lightning arc
  - **Inscryption**: Candle dust & sage fireflies + blinking eerie Leshy eyes in the corner
- **Built-In System Tray Menu (Zero Extra Processes)**: Right-click the themed icon in your Windows System Tray to pause VFX, toggle Ambient Particles / Idle Aura / Key Sparks, **Trigger a World Event on demand**, open World Switcher, or quit — no hotkeys to memorize!

**Hotkeys while running:**
- `Ctrl + Alt + S` — Pause / Resume ALL VFX instantly (gaming / PDFs)
- `Ctrl + Alt + A` — Toggle **Ambient Screen Particles** ON / OFF live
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
