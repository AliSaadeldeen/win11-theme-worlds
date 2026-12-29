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
The base themes use **0 MB RAM**. Inside `World_Switcher.bat` (our native dark-mode Character-Select launcher featuring a live **Atmosphere Studio** card, **Avatar & Cursor previews**, **Preview Sound**, **Preview Portal**, **Surprise Me**, and **Day/Night Auto-Switch**), you can independently toggle:
- **Cinematic World Portal Transitions**: Switching worlds plays a crisp 0.85s click-through signature portal splash (TVA Time Door, Berserk Eclipse + Brand, Winter Frost Iris, Doom Arcane Octagon, Daredevil Sonar Sweep, One Piece Haki Rays, Inscryption Fanned Cards) + sound cue, then exits immediately (`0 MB RAM`).
- **Cursor VFX & Shake-to-Awaken**: Subtle **Idle Cursor Aura** (ON by default) + kinetic trails + **Typing Micro-Sparks** (ON by default) + live click-down/hold cursor swap + right-click & middle-click signature bursts + **Shake-to-Awaken** (rapidly wiggle the mouse side-to-side to unleash a unique Power Surge right around your cursor!).
- **Ambient World Particles + Rare Cinematic World Events** *(mouse-independent full-screen atmosphere)*:
  - **Berserk**: Rising jagged crimson Eclipse embers + **Beast of Darkness Awakening** (glowing wolf eyes, fangs, Eclipse ring & Brand of Sacrifice)
  - **Winter**: Full-screen falling snowflakes + **Glacial Aurora Ribbon**, rotating Frost Mandala & wind gust
  - **Doom**: Rising emerald arcane motes & mini-octagons + **Sovereign Arcane Citadel Sigil** & glowing visor core
  - **Daredevil**: Hell's Kitchen night rain + **Full-Screen 5-Wave Radar Sense Sweep**
  - **TVA**: Streaming Sacred Timeline telemetry + **Nexus Event Branch & Pruning**
  - **One Piece**: Nika dawn clouds & sparks + **Gear 5 Conqueror's Haki Clash** lightning & sun shockwave
  - **Inscryption**: Candle dust & sage fireflies + **Blinking Leshy Eyes** & etched-bone spectral card
- **Atmosphere Studio & Smart Auto-Pause**: Pick **Whisper / Balanced / Storm** ambient intensity, independently toggle **Auto Rare World Events** and **Quiet Event Sound Cues**, and enjoy **Smart Fullscreen Auto-Pause** (automatically pauses & hides VFX during fullscreen games or videos at 0% CPU and resumes when you exit).
- **Built-In System Tray Menu (Zero Extra Processes)**: Right-click the themed icon in your Windows System Tray to pause VFX, toggle Cursor VFX / Ambient / Auto Rare Events / Event Sound Cues / Idle Aura / Key Sparks / Shake-to-Awaken / Fullscreen Auto-Pause, cycle **Intensity**, **Trigger a World Event on demand**, open World Switcher, or quit — no hotkeys to memorize!

**Hotkeys while running:**
- `Ctrl + Alt + S` — Pause / Resume ALL VFX instantly (gaming / PDFs)
- `Ctrl + Alt + C` — Toggle **Cursor VFX** (trails, clicks & swaps) ON / OFF live
- `Ctrl + Alt + A` — Toggle **Ambient Screen Particles** ON / OFF live
- `Ctrl + Alt + E` — Toggle **Auto Rare World Events** ON / OFF live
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
