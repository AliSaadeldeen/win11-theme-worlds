# Win11 Theme Worlds — Zero-Bloat 9-World Switcher

A **0 MB extra RAM**, **100% native**, and **1-click reversible** Windows 11 multi-world theming engine with a sleek native dark-mode 5×2 visual launcher. Switch your entire PC — wallpapers, lock screen, accent color, smoky dark-glass taskbar, 9 multi-size system/folder icons, native Windows sound scheme, dynamic PowerShell prompt, Windows Terminal (with subtle world watermarks!), VS Code, Cursor, Chrome/Edge theme, circular login avatars, and 15 custom cursors (with subtle breathing idle animations + optional click-state VFX) — in **one click**.

No Rainmeter. No Wallpaper Engine. No background services required.

<p align="center">
  <img src="docs/previews/switcher_hero.webp" alt="Win11 Theme Worlds — 9-World Radial Switcher Showcase" width="760">
</p>

---

## Clean Folder Layout

```text
win11-theme-worlds/
├── World_Switcher.bat    <- Sleek 9-World + Atmosphere Studio GUI (auto-closes on apply -> 0 MB RAM)
├── Revert_To_Stock.bat   <- 1-click total revert back to your stock Windows 11 setup
├── worlds/               <- All 9 worlds (berserk, winter, doom, daredevil, tva, onepiece, inscryption, sekiro, eldenring)
├── engine/               <- Unified PowerShell/Python engine + pure-stdlib 32-bit Per-Pixel Alpha HUD engine
├── docs/previews/        <- Live animated WebP showcases for GitHub (all 9 worlds + radial switcher hero)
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

### Live Animated World Showcases

*Every preview below shows the world's real wallpaper, 32-bit per-pixel alpha Portal/Lore event, centered Desktop Clock + Live Weather, custom cursor trail, click burst & **Circular Portal Vortex**, World-Tinted Glass Taskbar with luminous world rim, themed pinned app icons & lore telemetry pill, Now-Playing Media Card, Themed Volume Bar HUD, Power-Mode Typing Combo Badge, and Living Audio Horizon in motion:*

| Berserk | Winter | Doom |
| :---: | :---: | :---: |
| ![Berserk Live Showcase](docs/previews/berserk_showcase.webp) | ![Winter Live Showcase](docs/previews/winter_showcase.webp) | ![Doom Live Showcase](docs/previews/doom_showcase.webp) |
| ![Berserk Cursors](worlds/berserk/cursors/preview.png) | ![Winter Cursors](worlds/winter/cursors/preview.png) | ![Doom Cursors](worlds/doom/cursors/preview.png) |

| Daredevil | TVA | One Piece |
| :---: | :---: | :---: |
| ![Daredevil Live Showcase](docs/previews/daredevil_showcase.webp) | ![TVA Live Showcase](docs/previews/tva_showcase.webp) | ![One Piece Live Showcase](docs/previews/onepiece_showcase.webp) |
| ![Daredevil Cursors](worlds/daredevil/cursors/preview.png) | ![TVA Cursors](worlds/tva/cursors/preview.png) | ![One Piece Cursors](worlds/onepiece/cursors/preview.png) |

| Inscryption | Sekiro | Elden Ring |
| :---: | :---: | :---: |
| ![Inscryption Live Showcase](docs/previews/inscryption_showcase.webp) | ![Sekiro Live Showcase](docs/previews/sekiro_showcase.webp) | ![Elden Ring Live Showcase](docs/previews/eldenring_showcase.webp) |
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
Double-click **`World_Switcher.bat`** → click any of the 9 world cards → click **Activate Selected World** (or double-click any card).

> **Automatic Safety Backup:** On first run on any PC, your stock Windows wallpaper, lock screen, Dark/Light mode, accent palette, Desktop icons, sound scheme, PowerShell profile, default cursors, and Windows Terminal / VS Code / Cursor `settings.json` are backed up automatically into `engine\backups\` (and never overwritten).

### Option B — Ask Antigravity
> *"Clone `https://github.com/AliSaadeldeen/win11-theme-worlds` to my PC and run `World_Switcher.bat` (or activate the Berserk / Winter / Doom / Daredevil / TVA / OnePiece / Inscryption / Sekiro / EldenRing world)."*

---

## 32-Bit Per-Pixel Alpha Immersion Engine (Optional, 100% Pure-Stdlib)
The base themes use **0 MB RAM**. Inside `World_Switcher.bat` (our native dark-mode 5×2 launcher with an **Atmosphere Studio** card, **Avatar & Cursor previews**, **Preview Sound**, **Preview Portal**, **Surprise Me**, and **Day/Night Auto-Switch**), you can independently control:
- **32-Bit Per-Pixel Alpha World Portals & Lore Art Events** *(built-in Windows `gdiplus.dll` + `UpdateLayeredWindow`, ZERO `pip install` needed!)*:
  - Switching worlds or triggering a Rare Lore Event smoothly fades in real, soft-blooming translucent artwork at the screen corners/margins — never hard strokes over your text (e.g., 4-corner hyper-detailed frosted glass crystals in **Winter**, brushstroke Perilous Kanji `危` in **Sekiro**, golden Great Rune sigil in **Elden Ring**, etched Wolf Beast Card + Leshy sage eyes in **Inscryption**, crimson Eclipse + Brand in **Berserk**, concentric Latverian magic circle in **Doom**, topographic radar spire in **Daredevil**, `ドン!!` brush calligraphy in **One Piece**, and CRT hourglass prism in **TVA**).
- **Themed Volume & Screen Brightness HUD Bars**: Pressing keyboard Volume/Mute keys adjusts real Windows audio via Core Audio COM and displays **only** your sleek themed bar (**Sekiro center-out Posture Bar**, **Elden Ring Grace Bar**, **TVA/Doom/Daredevil segmented telemetry gauge**, etc.) without the duplicate bottom Windows flyout; adjusting laptop screen brightness triggers a matching **Themed Brightness Bar HUD** (`GLACIER LUMEN`, `EMBER LIGHT`, `CRT LUMINOSITY`, `GRACE ILLUMINATION`, `ECLIPSE RADIANCE`, etc.) via a 0.03ms pure-Win32 `\\.\LCD` kernel IOCTL.
- **Bespoke Now-Playing Media Cards**: Automatically detects Spotify, YouTube Music, YouTube, and VLC (0% CPU `EnumWindows`) and glides in a unique per-world card (**TVA Vintage Cassette Deck**, **Sekiro Crimson Hanko Seal**, **Elden Ring Celestial Scroll**, **Inscryption Woodcut Card**, **Daredevil Acoustic Radar**, etc.).
- **Living Audio Horizon (Real-Time Audio-Reactive Visualizer)**: Reads live Windows stereo playback via Core Audio (`IAudioMeterInformation`) and animates a whisper-sleek, feathered horizon ribbon right above the taskbar (**TVA Sacred Timeline thread**, **Winter Glacial Aurora**, **Daredevil infrared sonar spikes**, **Elden Ring Siofra starlight pillars**, etc.) — auto-hiding at 0% CPU the moment audio stops or a fullscreen app opens.
- **Focus / "Bonfire Rest" Timer**: Right-click Tray → *Rest at Site of Grace / Sculptor's Idol / Sacred Timeline Shift* (`25m / 50m / 5m`) to soften distractions into Whisper mode during deep focus and celebrate completion with a world chime & FromSoftware-style banner.
- **Laptop Battery & Charger Lore + Action Banners**: Plugging in power (`GREAT RUNE ACTIVATED`, `RESURRECTION RESTORED`, `TEMPAD RECHARGING`), low battery (`LOW ESTUS`, `POSTURE CRITICAL`, `ONE CANDLE REMAINS`), emptying Recycle Bin (`DEATHBLOW`, `BRANCH PRUNED`, `SACRIFICE OFFERED`), or connecting USB/headsets fades in a smooth translucent lore banner.
- **Instant Quick-Switch Radial Wheel (`Ctrl + Alt + W`) & Tray `Switch World →` Submenu**: Switch any of the 9 worlds + Portal + VFX on the fly via the circular 9-orb wheel (click or press `1`–`9`) or directly from the System Tray without opening `World_Switcher.bat`.
- **Screen-Corner Atmospheric Frame & Quiet Ambient Soundscapes**: Optional zero-CPU static translucent corner framing (e.g., 4-corner frost in Winter) + optional quiet looping procedural ambient soundscapes (cabin hearth, night rain, Ashina temple wind, glacial wind, Siofra hum) — all auto-paused cleanly during fullscreen games & videos!
- **Power-Mode Caret-Tracked Typing VFX & Micro-Echoes**: Sparks burst right at the blinking text cursor (`GetGUIThreadInfo`), building an escalating world-ranked **Combo Counter** (`STRUGGLER → BERSERKER RAGE`, `SHINOBI → IMMORTAL SEVERANCE`, `TARNISHED → ELDEN LORD`, `ANALYST → HE WHO REMAINS`, etc.), with signature **`Enter`** line-finish bursts, **`Backspace`** shatters, optional quiet world **Keystroke Foley**, and tactile **`Ctrl+C` / Screenshot** micro-echoes.
- **Desktop-Only Minimalist Clock, Live Weather & Quote + Study Sanctuary**: A zero-Rainmeter per-pixel alpha clock, rotating world quote, and pure-stdlib **Live Weather line** (`wttr.in`, zero API keys, refreshed every 30 min) float cleanly in the open upper-center sky of your desktop (auto-hiding behind open apps), while **Study Sanctuary** (toggleable, ON by default) automatically softens particles to `Whisper` when reading PDFs in PDFelement, Acrobat, Word, or `.pdf` browser tabs.
- **Taskbar Studio (100% Reversible, Pure-Stdlib)**: Customize your Windows 11 taskbar natively with **Dynamic World-Tinted Acrylic / Clear Glass** (`SetWindowCompositionAttribute`, auto-solids on maximized windows for crisp readability), a **Living Luminous World Taskbar Rim** (TVA ruler ticks, Elden Ring Grace flares, Sekiro brushstroke, etc.), a click-through **Lore Telemetry Pill** (`STRAIN/VESSEL`, `CHILL/FROST`, `REACTOR/CORE`, `PULSE/FOCUS`, `POSTURE/VITAL`, `MIND/VIGOR`), 63 bespoke **World-Themed Pinned Taskbar App Icons** (`worlds/<w>/icons/apps/*.ico`, auto-backed up), and reversible native Win11 layout controls (`Center/Left`, `Search`, `Task View`, `Widgets`, `Cinematic Auto-Hide`).
- **3-Stage Forbidden Ritual → Ascended Overdrive → Full-Screen World Crisis & 25s Cataclysm Aftermath**: Trace an **Infinity (`∞`) twice**, **hold `Alt` + trace a circle**, or press **`Ctrl + Alt + R`** (zero accidental triggers; escalation stays implicit & pure-lore!):
  - **First Invocation**: Blooms your world's 32-bit painted sigil + grants **45s of Forbidden Overdrive** (accelerated typing combo surge, glowing etched marks on every left-click, luminous trails, and unlocks the **Secret 4th Typing Combo Rank** at `25x+` — e.g. `GOD HAND`, `NIGHT KING`, `SHURA INCARNATE`, `LORD OF CHAOS`).
  - **Second Invocation**: Intensifies Overdrive while closing in along all 4 real monitor corners (creeping glacier frost in Winter, glowing warning brackets + looming entity in other worlds), shifting your taskbar telemetry & Desktop Clock quote into ominous world lore (`THE BEHELIT WEEPS`, `THE LONG NIGHT STIRS`, `LESHY LEANS FORWARD`, `REDLINE NEXUS APPROACHING`, `THE THREE FINGERS WHISPER`, etc.).
  - **Third Invocation (`WORLD CRISIS` + 25s Living Disaster & 4th-Wall Possession)**: Unleashes a full-screen 32-bit Per-Pixel Alpha cinematic takeover + **real recorded acoustic soundscapes** (`crisis.wav` + continuous 25s looping `cataclysm_loop.wav` disaster bed — drop in `*_custom.wav` to customize) + **temporary ruined desktop wallpaper swap & vanishing climax icons** + **physical laptop backlight Eclipse dim & room power-flickers** + **active-window earthquake shakes** + **choking heartbeat edge vignette** + **9 bespoke mid-Cataclysm 4th-Wall Possessions** (**Leshy's giant eyes physically tracking your mouse cursor** in Inscryption, **pitch-black blindness pierced only by mouse sonar** in Daredevil, **frozen heavy cursor drag & glass ice cracks** in Winter, **heartbeat vignette & cursor-reaching astral tendrils** in Berserk, **molten-amber CRT pruning scan-beam** in TVA, **burning Perilous Kanji `危` & One-Mind slashes** in Sekiro, **Frenzied Flame madness storm** in Elden Ring, **Latverian Lockdown shutter bars** in Doom, **horizontal Conqueror's Haki sky-split crack** in One Piece) + corrupted Crisis Desktop Clock (`ECLIPSE`, `-273°C`, `REDLINE`, `NO LIGHT`, `S H U R A`, `FRENZY`, etc.)!
  - *Instant Escape & Ironclad Safety*: Press **`Esc`** at any moment to immediately cancel everything — restoring exact screen brightness, normal wallpaper, desktop icons, window position, and audio cleanly (`atexit`-protected).
- **Lore Scroll-Wheel Trail VFX**: Scrolling up or down spawns world-authentic directional wakes completely distinct from normal mouse trails (Dragonslayer steel cleaves, 6-point frost wind drafts, Latverian octagram tablets, Daredevil acoustic half-arcs, TVA film-reel sprockets, Gear 5 cloud poofs, riffled Inscryption cards, Sekiro ink & sakura, Elden Ring golden Grace threads).
- **Welcome-Back Unlock Greeting & Daily Rhythm Moments**: Unlocking your PC or waking from sleep (`WTS_SESSION_UNLOCK` / `PBT_APMRESUMEAUTOMATIC`) greets you with a bespoke world banner (`WELCOME BACK, TARNISHED`, `THE STRUGGLER RETURNS`, `SHINOBI AWAKENS`, `AGENT LOGGED IN`, etc.), while **Daily Rhythm** softly marks Midnight (`00:00`), Dawn (`06:00`), and Dusk (`18:00`) with authentic world lore — plus an opt-in quiet **Top-of-the-Hour Chime** (OFF by default).
- **Decluttered Presets & Grouped System Tray**: Choose 1-click **Minimal / Balanced / Full** presets or open the clean 3-column *Customize All Effects* drawer in `World_Switcher.bat`; the self-healing System Tray groups every live control into crisp submenus (`Visuals & Atmosphere`, `Typing & Interactions`, `HUDs & Audio` including a 1-click **Mute All VFX Sounds** master toggle, `Switch World`, and `<Focus Ritual>`).

**Hotkeys while running:**
- `Ctrl + Alt + W` — Open **9-World Radial Quick-Switch Wheel** (`1`–`9` or click)
- `Ctrl + Alt + R` — Invoke **Forbidden Ritual** (`Stage 1 → Stage 2 Warning → Stage 3 World Crisis`, `Esc` dismisses Crisis anytime; also triggered by **Infinity `∞` ×2** or **Hold `Alt` + Circle**)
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

## Unique Browser Themes, Telegram Desktop Themes & Wallpaper Importer
- **Unique Chrome / Edge Themes (Distinct Second-Scene Art!)**: Every world's Browser New-Tab artwork is a completely different companion scene from its desktop wallpaper (Dragonslayer in ash, Sculptor's Idol shrine, distant Erdtree, TVA CRT hallway, Thousand Sunny horizon, Leshy's scale & cards, Latverian throne, frozen alpine lake, midnight rain window). Select any world in `World_Switcher.bat` → click **Browser Theme** → load that `browser_theme` folder via `chrome://extensions` or `edge://extensions` (Developer mode → Load unpacked).
- **Native Telegram Desktop & Discord Themes (0 MB RAM)**: Click **Telegram & App Themes** in `World_Switcher.bat` to open `worlds/<world>/app_themes/` — double-click `telegram_<world>.tdesktop-theme` (or drag it into Telegram Saved Messages) for 1-click native theming with subtle watermarked chat backgrounds!
- **Drop-In Upgraded Wallpapers**: Click **Import ZIP** in `World_Switcher.bat` to auto-import and resize (`1920×1080` PNG) desktop/lock-screen wallpapers from a `.zip` archive.

---

## 1-Click Revert to Stock Windows
Double-click **`Revert_To_Stock.bat`** (or click **Revert All to Stock Windows** inside `World_Switcher.bat`) anytime to restore every setting cleanly.
