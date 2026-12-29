# Win11 Theme Worlds — Zero-Bloat 5-World Switcher

A **0 MB extra RAM**, **100% native**, and **1-click reversible** Windows 11 multi-world theming engine. Switch your entire PC — wallpapers, lock screen, accent color, smoky dark-glass taskbar, 9 multi-size system/folder icons, native Windows sound scheme, Windows Terminal, VS Code, Cursor, Chrome/Edge theme, and 15 custom cursors (plus optional click-state cursor animation & trails) — with **one double-click**.

No Rainmeter. No Wallpaper Engine. No background services required.

---

## The 5 Worlds

| World | Aesthetic & Accent | Launcher |
| :--- | :--- | :--- |
| **1. Berserk World** | Obsidian `#0B0C10` · Deep Crimson `#A31621` · Sculpted Brand of Sacrifice cursors & Eclipse | `Activate_Berserk_World.bat` |
| **2. Winter World** | Midnight Glacier `#08111D` · Ice Cyan `#3898D6` · Hexagonal Snow Crystal cursors & Aurora | `Activate_Winter_World.bat` |
| **3. Doom World** | Gunmetal `#101412` · Brushed Steel · Latverian Emerald `#1F8A4C` · Arcane Chevron | `Activate_Doom_World.bat` |
| **4. Daredevil World** | Wet Asphalt `#0B0B0E` · Radar Crimson `#C81D25` · Sonar Spire & Topographic Contours | `Activate_Daredevil_World.bat` |
| **5. TVA World** | Warm Charcoal `#14110E` · Brass Amber `#D48B28` · Brutalist Arrow & Sacred Timeline | `Activate_TVA_World.bat` |

### Visual Previews

| Berserk | Winter | Doom |
| :---: | :---: | :---: |
| ![Berserk Wallpaper](BerserkTheme/assets/berserk_wallpaper.png) | ![Winter Wallpaper](WinterTheme/assets/winter_wallpaper.png) | ![Doom Wallpaper](DoomTheme/assets/doom_wallpaper.png) |
| ![Berserk Cursors](themes/berserk/preview.png) | ![Winter Cursors](themes/winter/preview.png) | ![Doom Cursors](themes/doom/preview.png) |

| Daredevil | TVA |
| :---: | :---: |
| ![Daredevil Wallpaper](DaredevilTheme/assets/daredevil_wallpaper.png) | ![TVA Wallpaper](TVATheme/assets/tva_wallpaper.png) |
| ![Daredevil Cursors](themes/daredevil/preview.png) | ![TVA Cursors](themes/tva/preview.png) |

---

## Quick Start (1-Click Setup)

### Requirements
- **Windows 11**
- **Python 3.10+** (standard library only — **no `pip install` needed** to apply themes or run VFX!)

### Option A — Clone & Click
```powershell
git clone https://github.com/AliSaadeldeen/win11-theme-worlds.git
cd win11-theme-worlds
```
Then simply **double-click** any world launcher:
- `Activate_Berserk_World.bat`
- `Activate_Winter_World.bat`
- `Activate_Doom_World.bat`
- `Activate_Daredevil_World.bat`
- `Activate_TVA_World.bat`

> **Automatic Safety Backup:** The very first time you activate *any* world on your PC, your original stock Windows wallpaper, lock screen, Dark/Light mode, accent palette, Desktop icons, sound scheme, default cursors, and Windows Terminal / VS Code / Cursor `settings.json` are backed up automatically (and never overwritten).

### Option B — Ask Antigravity
Just tell your Antigravity agent:
> *"Clone `https://github.com/AliSaadeldeen/win11-theme-worlds` to my PC and run `Activate_Berserk_World.bat` (or Winter / Doom / Daredevil / TVA)."*

---

## Optional Lightweight Cursor VFX + Live Click-State Cursor
The base theme uses **0 MB RAM**. Whenever you want matching cursor trails + live press/hold cursor transforms, double-click any of:
- `Start_Berserk_VFX_Only.bat` — Crimson embers + Brand click shockwave + ignited Brand cursor on click
- `Start_Winter_VFX_Only.bat` — Drifting frost stars + snowflake burst + crystallized cursor on click
- `Start_Doom_VFX_Only.bat` — Emerald arcane sparks + octagonal seal + emerald flare on click
- `Start_Daredevil_VFX_Only.bat` — Crimson sonar pings + double radar rings + sonar burst on click
- `Start_TVA_VFX_Only.bat` — Golden-amber timeline glitch ticks + branching flash on click

**VFX Hotkeys:**
- `Ctrl + Alt + S` — Pause / Resume instantly (great for gaming or highlighting PDFs)
- `Ctrl + Alt + Q` (or `Stop_VFX.bat`) — Cleanly exit the background VFX app

---

## Optional Chrome / Edge Theme (0 Extra RAM, 10 Seconds)
1. Open `chrome://extensions` (or `edge://extensions`).
2. Turn ON **Developer mode**.
3. Click **Load unpacked** and pick any world's `browser_theme` folder (e.g., `BerserkTheme\browser_theme`).
4. To revert browser: **Settings → Appearance → Theme → Reset to default**.

---

## 1-Click Revert to Stock Windows
Double-click **`Revert_Everything_To_Stock.bat`** anytime to restore your exact original wallpaper, lock screen, accent color, icons, sounds, Windows Terminal, VS Code, Cursor, and Windows Default cursors — then delete the folder if you want a 100% clean uninstall.
