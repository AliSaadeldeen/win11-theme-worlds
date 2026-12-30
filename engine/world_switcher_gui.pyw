r"""
Win11 Theme Worlds - Character-Select 7-World Switcher GUI (world_switcher_gui.pyw)
-----------------------------------------------------------------------------------
Opens fast via Python stdlib Tkinter, shows live wallpaper cards, Avatar + Cursor
inspector strip, Sound Preview, Random World button, Ambient World Particles toggle,
Day/Night Auto-World Task Scheduler dialog, Browser Theme shortcut, and ZIP importer.
Auto-closes on apply so 0 MB RAM stays behind.
"""

import ctypes
from ctypes import wintypes
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import winsound

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"
ACTIVE_THEME_FILE = ENGINE_DIR / "active_theme.txt"
PREFS_FILE = ENGINE_DIR / "backups" / "vfx_prefs.json"

DEFAULT_VFX_PREFS = {
    "intensity": "balanced",
    "events_auto": True,
    "event_sound": False,
    "shake": True,
    "autopause": True,
    "vol_hud": True,
    "brightness_hud": True,
    "scroll_vfx": True,
    "circle_vortex": True,
    "taskbar_glass": "dynamic",
    "taskbar_rim": True,
    "taskbar_telemetry": True,
    "taskbar_start_icon": True,
    "taskbar_world_tint": True,
    "taskbar_auto_icons": True,
    "action_banners": True,
    "corner_frame": False,
    "ambient_audio": False,
    "media_hud": True,
    "battery_hud": True,
    "audio_horizon": True,
    "desktop_clock": True,
    "study_mode": True,
    "key_foley": False,
    "micro_echoes": True,
    "mute_all_audio": False,
    "unlock_greeting": True,
    "weather_clock": True,
    "daily_rhythm": True,
    "hourly_chime": False,
    "ritual_audio": True,
}

PRESETS = {
    "minimal": {
        "intensity": "whisper",
        "events_auto": False, "event_sound": False, "shake": False, "autopause": True,
        "vol_hud": True, "brightness_hud": True, "scroll_vfx": False, "circle_vortex": False,
        "taskbar_glass": "dynamic", "taskbar_rim": True, "taskbar_telemetry": False, "taskbar_start_icon": True,
        "taskbar_world_tint": True, "taskbar_auto_icons": True,
        "action_banners": True, "corner_frame": False, "ambient_audio": False,
        "media_hud": True, "battery_hud": True, "audio_horizon": False,
        "desktop_clock": True, "study_mode": True, "key_foley": False, "micro_echoes": False, "mute_all_audio": False,
        "unlock_greeting": True, "weather_clock": True, "daily_rhythm": False, "hourly_chime": False, "ritual_audio": True,
    },
    "balanced": {
        "intensity": "balanced",
        "events_auto": True, "event_sound": False, "shake": True, "autopause": True,
        "vol_hud": True, "brightness_hud": True, "scroll_vfx": True, "circle_vortex": True,
        "taskbar_glass": "dynamic", "taskbar_rim": True, "taskbar_telemetry": True, "taskbar_start_icon": True,
        "taskbar_world_tint": True, "taskbar_auto_icons": True,
        "action_banners": True, "corner_frame": False, "ambient_audio": False,
        "media_hud": True, "battery_hud": True, "audio_horizon": True,
        "desktop_clock": True, "study_mode": True, "key_foley": False, "micro_echoes": True, "mute_all_audio": False,
        "unlock_greeting": True, "weather_clock": True, "daily_rhythm": True, "hourly_chime": False, "ritual_audio": True,
    },
    "full": {
        "intensity": "storm",
        "events_auto": True, "event_sound": False, "shake": True, "autopause": True,
        "vol_hud": True, "brightness_hud": True, "scroll_vfx": True, "circle_vortex": True,
        "taskbar_glass": "acrylic", "taskbar_rim": True, "taskbar_telemetry": True, "taskbar_start_icon": True,
        "taskbar_world_tint": True, "taskbar_auto_icons": True,
        "action_banners": True, "corner_frame": True, "ambient_audio": False,
        "media_hud": True, "battery_hud": True, "audio_horizon": True,
        "desktop_clock": True, "study_mode": True, "key_foley": False, "micro_echoes": True, "mute_all_audio": False,
        "unlock_greeting": True, "weather_clock": True, "daily_rhythm": True, "hourly_chime": False, "ritual_audio": True,
    },
}


def load_vfx_prefs() -> dict:
    prefs = dict(DEFAULT_VFX_PREFS)
    try:
        if PREFS_FILE.exists():
            data = json.loads(PREFS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                if data.get("intensity") in ("whisper", "balanced", "storm"):
                    prefs["intensity"] = data["intensity"]
                if data.get("taskbar_glass") in ("off", "clear", "acrylic", "dynamic"):
                    prefs["taskbar_glass"] = data["taskbar_glass"]
                for k in (
                    "events_auto", "event_sound", "shake", "autopause",
                    "vol_hud", "brightness_hud", "scroll_vfx", "circle_vortex",
                    "taskbar_rim", "taskbar_telemetry", "taskbar_start_icon", "taskbar_world_tint", "taskbar_auto_icons",
                    "action_banners", "corner_frame", "ambient_audio",
                    "media_hud", "battery_hud", "audio_horizon",
                    "desktop_clock", "study_mode", "key_foley", "micro_echoes", "mute_all_audio",
                    "unlock_greeting", "weather_clock", "daily_rhythm", "hourly_chime", "ritual_audio",
                ):
                    if isinstance(data.get(k), bool):
                        prefs[k] = data[k]
    except Exception:
        pass
    return prefs


def save_vfx_prefs(prefs: dict):
    try:
        PREFS_FILE.parent.mkdir(parents=True, exist_ok=True)
        merged = {}
        if PREFS_FILE.exists():
            try:
                old = json.loads(PREFS_FILE.read_text(encoding="utf-8"))
                if isinstance(old, dict):
                    merged.update(old)
            except Exception:
                pass
        merged.update(prefs)
        PREFS_FILE.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    except Exception:
        pass


def _hex_to_colorref(hex_col: str) -> int:
    h = hex_col.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b << 16) | (g << 8) | r


def apply_win11_dark_titlebar(win, caption_hex: str = "#0D0E12", border_hex: str | None = None):
    """Apply native Windows 11 dark title bar, caption color, and optional accent border."""
    try:
        win.update_idletasks()
        u32 = ctypes.windll.user32
        u32.GetParent.argtypes = [wintypes.HWND]
        u32.GetParent.restype = wintypes.HWND
        wid = wintypes.HWND(win.winfo_id())
        hwnd = u32.GetParent(wid) or wid
        dwm = ctypes.windll.dwmapi
        dwm.DwmSetWindowAttribute.argtypes = [wintypes.HWND, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]
        dwm.DwmSetWindowAttribute.restype = ctypes.c_long

        dark = ctypes.c_int(1)
        if dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark)) != 0:
            dwm.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(dark), ctypes.sizeof(dark))

        cap = ctypes.c_int(_hex_to_colorref(caption_hex))
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(cap), ctypes.sizeof(cap))

        if border_hex:
            brd = ctypes.c_int(_hex_to_colorref(border_hex))
            dwm.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(brd), ctypes.sizeof(brd))
    except Exception:
        pass

if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))
import schedule_worlds
import taskbar_studio

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except Exception:
    HAS_PIL = False

WORLDS = [
    ("berserk",     "Berserk World",     "Eclipse & Brand of Sacrifice",    "#A31621", "#141016", "Eclipse Ash + Painted Blood Corona"),
    ("winter",      "Winter World",      "Glacier & Hex Snow Crystal",      "#3898D6", "#0D1826", "Margin Snow + 4-Corner Ice Frost"),
    ("doom",        "Doom World",        "Latveria & Arcane Chevron",       "#1F8A4C", "#101914", "Emerald Motes + Arcane Magic Circle"),
    ("daredevil",   "Daredevil World",   "Noir Kitchen & Radar Sense",      "#C81D25", "#121013", "Noir Rain + Topographic Radar Spire"),
    ("tva",         "TVA World",         "Sacred Timeline & Pruning Baton", "#D48B28", "#1C1712", "Timeline Ticks + CRT Hourglass Prism"),
    ("onepiece",    "One Piece World",   "Gear 5 Nika Dawn & Log Pose",     "#F5B700", "#1A1B2E", "Hagoromo Clouds + DOOM!! Brush Emblem"),
    ("inscryption", "Inscryption World", "Cabin Noir & Leshy Sage Card",    "#5E9E72", "#151412", "Sage Fireflies + Etched Beast Card"),
    ("sekiro",      "Sekiro World",      "Ashina Ink & Sakura Deflect",     "#E0463A", "#151216", "Sakura Petals + Perilous Kanji Brush"),
    ("eldenring",   "Elden Ring World",  "Siofra Starlight & Grace",        "#7FD8BE", "#0A171F", "Starlight Motes + Great Rune Sigil"),
]

BG = "#0D0E12"
CARD_BG = "#15171F"
PANEL_BG = "#12141B"
STRIP_BG = "#171A24"
TEXT_FG = "#F0EEF2"
SUB_FG = "#9A98A6"
BORDER_IDLE = "#262836"


def get_python_exe(windowless: bool = False) -> str:
    py = Path(sys.executable)
    target = py.with_name("pythonw.exe" if windowless else "python.exe")
    return str(target if target.exists() else py)


def run_hidden(cmd: list[str]):
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    return subprocess.run(cmd, cwd=str(ROOT_DIR), startupinfo=si, capture_output=True, text=True)


class WorldSwitcherApp:
    def __init__(self, self_test: bool = False):
        self.self_test = self_test
        self.root = tk.Tk()
        self.root.title("Win11 Theme Worlds - 9-World Switcher")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)

        self.active_world = self._read_active_world()
        self.selected = tk.StringVar(value=self.active_world)
        self.with_vfx = tk.BooleanVar(value=False)
        self.with_ambient = tk.BooleanVar(value=False)

        # Synced Atmosphere Studio preferences (persisted in engine/backups/vfx_prefs.json)
        prefs = load_vfx_prefs()
        self.intensity_var = tk.StringVar(value=prefs["intensity"])
        self.events_auto_var = tk.BooleanVar(value=prefs["events_auto"])
        self.event_sound_var = tk.BooleanVar(value=prefs["event_sound"])
        self.shake_var = tk.BooleanVar(value=prefs["shake"])
        self.autopause_var = tk.BooleanVar(value=prefs["autopause"])
        self.vol_hud_var = tk.BooleanVar(value=prefs["vol_hud"])
        self.brightness_hud_var = tk.BooleanVar(value=prefs["brightness_hud"])
        self.scroll_vfx_var = tk.BooleanVar(value=prefs["scroll_vfx"])
        self.circle_vortex_var = tk.BooleanVar(value=prefs["circle_vortex"])
        self.taskbar_glass_var = tk.StringVar(value=prefs["taskbar_glass"])
        self.taskbar_rim_var = tk.BooleanVar(value=prefs["taskbar_rim"])
        self.taskbar_telemetry_var = tk.BooleanVar(value=prefs["taskbar_telemetry"])
        self.taskbar_start_icon_var = tk.BooleanVar(value=prefs["taskbar_start_icon"])
        self.taskbar_world_tint_var = tk.BooleanVar(value=prefs["taskbar_world_tint"])
        self.taskbar_auto_icons_var = tk.BooleanVar(value=prefs["taskbar_auto_icons"])
        self.action_banners_var = tk.BooleanVar(value=prefs["action_banners"])
        self.corner_frame_var = tk.BooleanVar(value=prefs["corner_frame"])
        self.ambient_audio_var = tk.BooleanVar(value=prefs["ambient_audio"])
        self.media_hud_var = tk.BooleanVar(value=prefs["media_hud"])
        self.battery_hud_var = tk.BooleanVar(value=prefs["battery_hud"])
        self.audio_horizon_var = tk.BooleanVar(value=prefs["audio_horizon"])
        self.desktop_clock_var = tk.BooleanVar(value=prefs["desktop_clock"])
        self.study_mode_var = tk.BooleanVar(value=prefs["study_mode"])
        self.key_foley_var = tk.BooleanVar(value=prefs["key_foley"])
        self.micro_echoes_var = tk.BooleanVar(value=prefs["micro_echoes"])
        self.mute_all_audio_var = tk.BooleanVar(value=prefs["mute_all_audio"])
        self.unlock_greeting_var = tk.BooleanVar(value=prefs["unlock_greeting"])
        self.weather_clock_var = tk.BooleanVar(value=prefs["weather_clock"])
        self.daily_rhythm_var = tk.BooleanVar(value=prefs["daily_rhythm"])
        self.hourly_chime_var = tk.BooleanVar(value=prefs["hourly_chime"])
        self.ritual_audio_var = tk.BooleanVar(value=prefs["ritual_audio"])
        self.studio_summary_var = tk.StringVar(value="")
        self.preset_btns: dict[str, tk.Button] = {}

        self.ambient_lbl_var = tk.StringVar(value="")
        self.insp_title_var = tk.StringVar(value="")
        self.insp_sub_var = tk.StringVar(value="")
        self.sched_badge_var = tk.StringVar(value="")
        self.busy = False

        self.thumbs: dict[str, object] = {}
        self.avatars: dict[str, object] = {}
        self.icon_strips: dict[str, object] = {}
        self.card_frames: dict[str, tk.Frame] = {}
        self.intensity_btns: dict[str, tk.Button] = {}
        self.studio_bar = None
        self.studio_badge = None

        self._build_ui()
        self._refresh_schedule_badge()
        self._highlight_selected()
        self._center_window()
        apply_win11_dark_titlebar(self.root, BG)

        if self.self_test:
            self.root.after(450, self.root.destroy)

    def _read_active_world(self) -> str:
        if ACTIVE_THEME_FILE.exists():
            w = ACTIVE_THEME_FILE.read_text(encoding="utf-8", errors="ignore").strip().lower()
            if any(x[0] == w for x in WORLDS):
                return w
        return "berserk"

    def _center_window(self):
        self.root.update_idletasks()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    def _load_img(self, path: Path, size: tuple[int, int], fallback_thumb: Path | None = None):
        if HAS_PIL and path.exists():
            try:
                im = Image.open(path).convert("RGBA").resize(size, Image.Resampling.LANCZOS)
                return ImageTk.PhotoImage(im)
            except Exception:
                pass
        # Pure-stdlib Tkinter PNG loader (works on any PC with ZERO pip packages / no Pillow!)
        if fallback_thumb and fallback_thumb.exists():
            try:
                return tk.PhotoImage(file=str(fallback_thumb))
            except Exception:
                pass
        if path.exists():
            try:
                raw = tk.PhotoImage(file=str(path))
                sx = max(1, math.ceil(raw.width() / max(1, size[0])))
                sy = max(1, math.ceil(raw.height() / max(1, size[1])))
                return raw.subsample(sx, sy) if (sx > 1 or sy > 1) else raw
            except Exception:
                return None
        return None

    def _build_ui(self):
        # Header
        hdr = tk.Frame(self.root, bg=BG, padx=22, pady=12)
        hdr.pack(fill="x")
        tk.Label(hdr, text="WIN11 THEME WORLDS", bg=BG, fg=TEXT_FG, font=("Segoe UI", 15, "bold")).pack(side="left")
        tk.Label(hdr, text="0 MB RAM Base  |  100% Native  |  1-Click Reversible", bg=BG, fg=SUB_FG, font=("Segoe UI", 9)).pack(side="right", pady=(4, 0))

        # 9-World + Atmosphere Studio Grid (symmetrical 5x2 layout!)
        grid = tk.Frame(self.root, bg=BG, padx=16, pady=2)
        grid.pack()

        for idx, (wid, title, subtitle, accent, tint_bg, _amb_desc) in enumerate(WORLDS):
            row, col = divmod(idx, 5)
            outer = tk.Frame(grid, bg=BORDER_IDLE, padx=2, pady=2, cursor="hand2")
            outer.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")
            self.card_frames[wid] = outer

            card = tk.Frame(outer, bg=CARD_BG, width=204, height=176)
            card.pack_propagate(False)
            card.pack()

            tk.Frame(card, bg=accent, height=3).pack(fill="x")

            thumb = self._load_img(
                WORLDS_DIR / wid / "assets" / f"{wid}_wallpaper.png",
                (194, 102),
                fallback_thumb=WORLDS_DIR / wid / "assets" / "thumb.png",
            )
            if thumb is not None:
                self.thumbs[wid] = thumb
                img_lbl = tk.Label(card, image=thumb, bg=tint_bg, bd=0)
                img_lbl.pack(padx=5, pady=(6, 4))
            else:
                img_lbl = tk.Frame(card, bg=tint_bg, width=194, height=102)
                img_lbl.pack(padx=5, pady=(6, 4))

            trow = tk.Frame(card, bg=CARD_BG)
            trow.pack(fill="x", padx=7)
            tlbl = tk.Label(trow, text=title, bg=CARD_BG, fg=TEXT_FG, font=("Segoe UI", 9, "bold"))
            tlbl.pack(side="left")
            if wid == self.active_world:
                tk.Label(trow, text="ACTIVE", bg=accent, fg="#FFFFFF", font=("Segoe UI", 7, "bold"), padx=4, pady=1).pack(side="right")

            slbl = tk.Label(card, text=subtitle, bg=CARD_BG, fg=SUB_FG, font=("Segoe UI", 8), anchor="w")
            slbl.pack(fill="x", padx=7, pady=(1, 4))

            for w in (outer, card, img_lbl, trow, tlbl, slbl):
                w.bind("<Button-1>", lambda _e, k=wid: self._select(k))
                w.bind("<Double-Button-1>", lambda _e, k=wid: (self._select(k), self._apply_selected()))

            # Preload avatar & cursor preview strip for Character-Select inspector
            av = self._load_img(
                WORLDS_DIR / wid / "assets" / "avatar.png",
                (56, 56),
                fallback_thumb=WORLDS_DIR / wid / "assets" / "avatar_sm.png",
            )
            if av:
                self.avatars[wid] = av
            cs = self._load_img(
                WORLDS_DIR / wid / "cursors" / "preview.png",
                (128, 62),
                fallback_thumb=WORLDS_DIR / wid / "cursors" / "preview_sm.png",
            )
            if cs:
                self.icon_strips[wid] = cs

        # 10th Slot (row=1, col=4): Decluttered Atmosphere Studio Card (Presets + Intensity + Drawer!)
        st_outer = tk.Frame(grid, bg=BORDER_IDLE, padx=2, pady=2)
        st_outer.grid(row=1, column=4, padx=5, pady=5, sticky="nsew")
        st_card = tk.Frame(st_outer, bg=CARD_BG, width=204, height=176)
        st_card.pack_propagate(False)
        st_card.pack()

        self.studio_bar = tk.Frame(st_card, bg="#A31621", height=3)
        self.studio_bar.pack(fill="x")

        st_hdr = tk.Frame(st_card, bg=CARD_BG)
        st_hdr.pack(fill="x", padx=8, pady=(6, 4))
        tk.Label(st_hdr, text="Atmosphere Studio", bg=CARD_BG, fg=TEXT_FG, font=("Segoe UI", 9, "bold")).pack(side="left")
        self.studio_badge = tk.Label(st_hdr, text="PRO", bg="#262836", fg="#FFFFFF", font=("Segoe UI", 7, "bold"), padx=4, pady=1)
        self.studio_badge.pack(side="right")

        # Row 1: 1-Click Presets (Minimal / Balanced / Full)
        tk.Label(st_card, text="PRESET", bg=CARD_BG, fg=SUB_FG, font=("Segoe UI", 6, "bold"), anchor="w").pack(fill="x", padx=8)
        pre_row = tk.Frame(st_card, bg=CARD_BG)
        pre_row.pack(fill="x", padx=7, pady=(1, 4))
        for pid, plbl in (("minimal", "Minimal"), ("balanced", "Balanced"), ("full", "Full")):
            btn = tk.Button(
                pre_row, text=plbl, command=lambda p=pid: self._apply_preset(p),
                bg="#1E212C", fg="#C8C6D4", activebackground="#2E3244", activeforeground="#FFFFFF",
                font=("Segoe UI", 7, "bold"), relief="flat", padx=3, pady=3, cursor="hand2",
            )
            btn.pack(side="left", expand=True, fill="x", padx=1)
            self.preset_btns[pid] = btn

        # Row 2: 3-Pill Intensity Selector (Whisper / Balanced / Storm)
        tk.Label(st_card, text="AMBIENT INTENSITY", bg=CARD_BG, fg=SUB_FG, font=("Segoe UI", 6, "bold"), anchor="w").pack(fill="x", padx=8)
        pill_row = tk.Frame(st_card, bg=CARD_BG)
        pill_row.pack(fill="x", padx=7, pady=(1, 5))
        for lvl, label in (("whisper", "Whisper"), ("balanced", "Balanced"), ("storm", "Storm")):
            btn = tk.Button(
                pill_row, text=label, command=lambda lv=lvl: self._set_intensity(lv),
                bg="#1E212C", fg="#C8C6D4", activebackground="#2E3244", activeforeground="#FFFFFF",
                font=("Segoe UI", 7, "bold"), relief="flat", padx=3, pady=3, cursor="hand2",
            )
            btn.pack(side="left", expand=True, fill="x", padx=1)
            self.intensity_btns[lvl] = btn

        tk.Label(st_card, textvariable=self.studio_summary_var, bg=CARD_BG, fg=SUB_FG, font=("Segoe UI", 7), anchor="w").pack(fill="x", padx=8, pady=(0, 4))

        # Clean Drawer Button (replaces cramped checkboxes!)
        tk.Button(
            st_card, text="Customize All Effects...", command=self._open_effects_drawer,
            bg="#242838", fg="#F2F0F8", activebackground="#33394F", activeforeground="#FFFFFF",
            font=("Segoe UI", 8, "bold"), relief="flat", pady=5, cursor="hand2",
        ).pack(fill="x", padx=8, pady=(0, 4))

        # Character-Select Inspector Strip
        insp = tk.Frame(self.root, bg=STRIP_BG, padx=16, pady=10)
        insp.pack(fill="x", padx=22, pady=(8, 0))

        self.av_lbl = tk.Label(insp, bg=STRIP_BG, bd=0)
        self.av_lbl.pack(side="left", padx=(0, 12))

        mid_insp = tk.Frame(insp, bg=STRIP_BG)
        mid_insp.pack(side="left", fill="y")
        tk.Label(mid_insp, textvariable=self.insp_title_var, bg=STRIP_BG, fg=TEXT_FG, font=("Segoe UI", 11, "bold"), anchor="w").pack(anchor="w")
        tk.Label(mid_insp, textvariable=self.insp_sub_var, bg=STRIP_BG, fg=SUB_FG, font=("Segoe UI", 8), anchor="w").pack(anchor="w", pady=(2, 4))

        insp_btns = tk.Frame(mid_insp, bg=STRIP_BG)
        insp_btns.pack(anchor="w")
        mini_btn = dict(
            bg="#242836", fg="#EFEFF5", activebackground="#33384C", activeforeground="#FFFFFF",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=9, pady=3, cursor="hand2",
        )
        tk.Button(insp_btns, text="Preview Sound", command=self._preview_sound, **mini_btn).pack(side="left", padx=(0, 6))
        tk.Button(insp_btns, text="Preview Portal", command=self._preview_portal, **mini_btn).pack(side="left", padx=(0, 6))
        tk.Button(insp_btns, text="Surprise Me (Random)", command=self._surprise_me, **mini_btn).pack(side="left")

        self.cur_preview_lbl = tk.Label(insp, bg=STRIP_BG, bd=0)
        self.cur_preview_lbl.pack(side="right", padx=(10, 0))

        # Main Controls Panel
        ctrl = tk.Frame(self.root, bg=PANEL_BG, padx=22, pady=12)
        ctrl.pack(fill="x", pady=(10, 0))

        top_row = tk.Frame(ctrl, bg=PANEL_BG)
        top_row.pack(fill="x")

        self.apply_btn = tk.Button(
            top_row, text="Activate Selected World", command=self._apply_selected,
            bg="#A31621", fg="#FFFFFF", activebackground="#C91D2B", activeforeground="#FFFFFF",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=18, pady=8, cursor="hand2",
        )
        self.apply_btn.pack(side="left")

        tk.Checkbutton(
            top_row, text="Cursor VFX (Idle Aura + Trails + Clicks + Keys)",
            variable=self.with_vfx, bg=PANEL_BG, fg=TEXT_FG, selectcolor="#1E222E",
            activebackground=PANEL_BG, activeforeground=TEXT_FG, font=("Segoe UI", 9),
        ).pack(side="left", padx=(14, 6))

        self.revert_btn = tk.Button(
            top_row, text="Revert All to Stock Windows", command=self._revert_all,
            bg="#262836", fg="#E6DCDC", activebackground="#36394C", activeforeground="#FFFFFF",
            font=("Segoe UI", 9, "bold"), relief="flat", padx=14, pady=8, cursor="hand2",
        )
        self.revert_btn.pack(side="right")

        # Ambient World Particles row
        amb_row = tk.Frame(ctrl, bg="#181B24", padx=10, pady=7)
        amb_row.pack(fill="x", pady=(9, 0))

        tk.Checkbutton(
            amb_row, text="Ambient World Particles:",
            variable=self.with_ambient, bg="#181B24", fg=TEXT_FG, selectcolor="#252A38",
            activebackground="#181B24", activeforeground=TEXT_FG, font=("Segoe UI", 9, "bold"),
        ).pack(side="left")

        tk.Label(amb_row, textvariable=self.ambient_lbl_var, bg="#181B24", fg="#D8D6E4", font=("Segoe UI", 9, "italic")).pack(side="left", padx=(6, 12))

        amb_btn = dict(
            bg="#232736", fg="#EFEFF5", activebackground="#31364A", activeforeground="#FFFFFF",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=4, cursor="hand2",
        )
        tk.Button(amb_row, text="Launch Selected Effects Now", command=self._launch_effects_only, **amb_btn).pack(side="right", padx=(6, 0))
        tk.Button(amb_row, text="Stop All Effects", command=self._stop_vfx, **amb_btn).pack(side="right")

        # Utilities row
        util = tk.Frame(ctrl, bg=PANEL_BG)
        util.pack(fill="x", pady=(9, 0))

        btn_style = dict(
            bg="#1B1E28", fg="#D4D2DC", activebackground="#272B38", activeforeground="#FFFFFF",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=5, cursor="hand2",
        )
        tk.Button(util, text="Taskbar Studio", command=self._open_taskbar_studio, **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(util, text="Day/Night Auto-Switch", command=self._open_schedule_dialog, **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(util, text="Browser Theme", command=self._open_browser_folder, **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(util, text="Telegram & Apps", command=self._open_app_themes_folder, **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(util, text="Wallpapers", command=self._open_assets_folder, **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(util, text="Import ZIP", command=self._import_zip, **btn_style).pack(side="left")
        tk.Label(util, textvariable=self.sched_badge_var, bg=PANEL_BG, fg=SUB_FG, font=("Segoe UI", 8)).pack(side="right")

        self.status_var = tk.StringVar(value="Tip: Right-click the System Tray icon while VFX runs to trigger World Events or toggle modes without hotkeys.")
        tk.Label(ctrl, textvariable=self.status_var, bg=PANEL_BG, fg=SUB_FG, font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(7, 0))

    def _refresh_schedule_badge(self):
        st = schedule_worlds.get_status()
        if st.get("enabled"):
            self.sched_badge_var.set(f"Auto: {st['day_world'].title()} ({st['day_time']}) / {st['night_world'].title()} ({st['night_time']})")
        else:
            self.sched_badge_var.set("Auto-Switch: Off")

    def _select(self, world_id: str):
        if self.busy:
            return
        self.selected.set(world_id)
        self._highlight_selected()

    def _all_toggle_vars(self):
        return {
            "events_auto": self.events_auto_var,
            "event_sound": self.event_sound_var,
            "shake": self.shake_var,
            "autopause": self.autopause_var,
            "vol_hud": self.vol_hud_var,
            "brightness_hud": self.brightness_hud_var,
            "scroll_vfx": self.scroll_vfx_var,
            "circle_vortex": self.circle_vortex_var,
            "taskbar_rim": self.taskbar_rim_var,
            "taskbar_telemetry": self.taskbar_telemetry_var,
            "taskbar_start_icon": self.taskbar_start_icon_var,
            "taskbar_world_tint": self.taskbar_world_tint_var,
            "taskbar_auto_icons": self.taskbar_auto_icons_var,
            "action_banners": self.action_banners_var,
            "corner_frame": self.corner_frame_var,
            "ambient_audio": self.ambient_audio_var,
            "media_hud": self.media_hud_var,
            "battery_hud": self.battery_hud_var,
            "audio_horizon": self.audio_horizon_var,
            "desktop_clock": self.desktop_clock_var,
            "study_mode": self.study_mode_var,
            "key_foley": self.key_foley_var,
            "micro_echoes": self.micro_echoes_var,
            "mute_all_audio": self.mute_all_audio_var,
            "unlock_greeting": self.unlock_greeting_var,
            "weather_clock": self.weather_clock_var,
            "daily_rhythm": self.daily_rhythm_var,
            "hourly_chime": self.hourly_chime_var,
            "ritual_audio": self.ritual_audio_var,
        }

    def _apply_preset(self, preset_id: str):
        p = PRESETS.get(preset_id)
        if not p:
            return
        self.intensity_var.set(p["intensity"])
        if "taskbar_glass" in p:
            self.taskbar_glass_var.set(p["taskbar_glass"])
        for k, var in self._all_toggle_vars().items():
            if k in p:
                var.set(p[k])
        self._save_studio_prefs()
        self._refresh_intensity_pills()
        self.status_var.set(f"Applied '{preset_id.title()}' atmosphere preset! Click Launch/Restart Effects to apply live.")

    def _set_intensity(self, level: str):
        self.intensity_var.set(level)
        self._save_studio_prefs()
        self._refresh_intensity_pills()
        self.status_var.set(f"Ambient intensity set to {level.title()} (applies on next VFX launch, or cycle live from System Tray).")

    def _save_studio_prefs(self):
        if not self.self_test:
            data = {
                "intensity": self.intensity_var.get(),
                "taskbar_glass": self.taskbar_glass_var.get(),
            }
            for k, var in self._all_toggle_vars().items():
                data[k] = var.get()
            save_vfx_prefs(data)
        self._refresh_studio_summary()

    def _refresh_studio_summary(self):
        tv = self._all_toggle_vars()
        on_cnt = sum(1 for v in tv.values() if v.get())
        self.studio_summary_var.set(f"{on_cnt} / {len(tv)} immersion modules enabled")

    def _refresh_intensity_pills(self):
        sel = self.selected.get()
        accent = {w[0]: w[3] for w in WORLDS}.get(sel, "#A31621")
        cur = self.intensity_var.get()
        for lvl, btn in self.intensity_btns.items():
            if lvl == cur:
                btn.configure(bg=accent, fg="#FFFFFF")
            else:
                btn.configure(bg="#1E212C", fg="#B8B6C4")
        # Highlight matching preset pill if current toggles match a preset exactly
        cur_map = {
            "intensity": cur,
            "taskbar_glass": self.taskbar_glass_var.get(),
            **{k: v.get() for k, v in self._all_toggle_vars().items()},
        }
        for pid, btn in self.preset_btns.items():
            if PRESETS.get(pid) == cur_map:
                btn.configure(bg=accent, fg="#FFFFFF")
            else:
                btn.configure(bg="#1E212C", fg="#B8B6C4")
        self._refresh_studio_summary()

    def _open_effects_drawer(self):
        """Clean, decluttered 3-column dark dialog for customizing all 15 immersion toggles."""
        dlg = tk.Toplevel(self.root)
        dlg.title("Atmosphere Studio - Customize All Effects")
        dlg.configure(bg=PANEL_BG)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        apply_win11_dark_titlebar(dlg, PANEL_BG)

        body = tk.Frame(dlg, bg=PANEL_BG, padx=18, pady=14)
        body.pack()

        cols = [
            ("Visuals & Atmosphere", [
                ("Auto Rare Art Events (32-bit Alpha)", self.events_auto_var),
                ("Atmospheric Screen-Corner Frame", self.corner_frame_var),
                ("Desktop-Only Clock & World Quote", self.desktop_clock_var),
                ("Live Weather on Desktop Clock", self.weather_clock_var),
                ("Study Sanctuary Auto-Calm (PDFs)", self.study_mode_var),
                ("Auto-Pause in Fullscreen Games/Videos", self.autopause_var),
            ]),
            ("Typing & Sound Controls", [
                ("Mute ALL VFX Sounds (Master Switch)", self.mute_all_audio_var),
                ("Ritual & World Crisis Audio (Real Acoustic)", self.ritual_audio_var),
                ("Lore Scroll-Wheel Trail VFX", self.scroll_vfx_var),
                ("Shake-to-Awaken Mouse Power Surge", self.shake_var),
                ("Forbidden Ritual (Infinity x2 / Alt+Circle / Ctrl+Alt+R)", self.circle_vortex_var),
                ("Copy (Ctrl+C) & Screenshot Echoes", self.micro_echoes_var),
                ("Optional Top-of-the-Hour Soft Chime", self.hourly_chime_var),
                ("Optional Keystroke Foley (Off by Default)", self.key_foley_var),
                ("Optional Event Sound Cues", self.event_sound_var),
                ("Optional Looping Ambient Soundscape", self.ambient_audio_var),
            ]),
            ("Live Desktop & Taskbar HUDs", [
                ("Taskbar Luminous World Rim", self.taskbar_rim_var),
                ("Taskbar Lore Telemetry Pill", self.taskbar_telemetry_var),
                ("Themed Volume Bar HUD (No Win11 OSD)", self.vol_hud_var),
                ("Themed Screen Brightness Bar HUD", self.brightness_hud_var),
                ("Now-Playing Media Card (Spotify/YT)", self.media_hud_var),
                ("Living Audio Horizon (Visualizer)", self.audio_horizon_var),
                ("Battery & Charger Lore Alerts", self.battery_hud_var),
                ("Action Lore Banners (Recycle Bin / USB)", self.action_banners_var),
                ("Welcome-Back Unlock Greeting", self.unlock_greeting_var),
                ("Daily Rhythm (Dawn / Dusk / Midnight)", self.daily_rhythm_var),
            ]),
        ]

        chk_style = dict(
            bg=CARD_BG, fg=TEXT_FG, selectcolor="#242836",
            activebackground=CARD_BG, activeforeground="#FFFFFF",
            font=("Segoe UI", 8), anchor="w", pady=3, cursor="hand2",
            command=lambda: (self._save_studio_prefs(), self._refresh_intensity_pills()),
        )
        for cidx, (heading, items) in enumerate(cols):
            col_f = tk.Frame(body, bg=CARD_BG, padx=12, pady=10)
            col_f.grid(row=0, column=cidx, padx=6, sticky="nsew")
            tk.Label(col_f, text=heading.upper(), bg=CARD_BG, fg=SUB_FG, font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", pady=(0, 6))
            for lbl, var in items:
                tk.Checkbutton(col_f, text=lbl, variable=var, **chk_style).pack(fill="x")

        foot = tk.Frame(body, bg=PANEL_BG)
        foot.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        tk.Label(foot, text="All changes save automatically (also accessible live via System Tray submenus).", bg=PANEL_BG, fg=SUB_FG, font=("Segoe UI", 8)).pack(side="left")
        tk.Button(foot, text="Done", command=dlg.destroy, bg="#2A2F42", fg="#FFFFFF", font=("Segoe UI", 9, "bold"), relief="flat", padx=18, pady=5, cursor="hand2").pack(side="right")

    def _open_app_themes_folder(self):
        world = self.selected.get()
        folder = WORLDS_DIR / world / "app_themes"
        if folder.exists():
            os.startfile(str(folder))
            self.status_var.set(f"Opened Telegram (.tdesktop-theme) & Discord CSS themes for {world.title()} World! Double-click .tdesktop-theme or drag into Telegram.")

    def _highlight_selected(self):
        sel = self.selected.get()
        meta = {w[0]: w for w in WORLDS}
        for wid, frame in self.card_frames.items():
            frame.configure(bg=meta[wid][3] if wid == sel else BORDER_IDLE)
        w = meta[sel]
        accent = w[3]
        self.apply_btn.configure(bg=accent)
        if self.studio_bar:
            self.studio_bar.configure(bg=accent)
        if self.studio_badge:
            self.studio_badge.configure(bg=accent)
        self._refresh_intensity_pills()
        self.ambient_lbl_var.set(w[5])
        self.insp_title_var.set(f"{w[1]}  -  {w[2]}")
        self.insp_sub_var.set(f"Ambient + Rare Event: {w[5]}")
        if sel in self.avatars:
            self.av_lbl.configure(image=self.avatars[sel])
        if sel in self.icon_strips:
            self.cur_preview_lbl.configure(image=self.icon_strips[sel])

        # Live-update window icon & subtle Win11 window border accent!
        ico = WORLDS_DIR / sel / "icons" / "this_pc.ico"
        if ico.exists():
            try:
                self.root.iconbitmap(str(ico))
            except Exception:
                pass
        apply_win11_dark_titlebar(self.root, BG, border_hex=accent)

    def _preview_sound(self):
        world = self.selected.get()
        wav = WORLDS_DIR / world / "sounds" / "notify.wav"
        if wav.exists():
            winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC)
            self.status_var.set(f"Playing {world.title()} World notification chime...")

    def _preview_portal(self):
        world = self.selected.get()
        portal_script = ENGINE_DIR / "portal_transition.pyw"
        if portal_script.exists():
            pyw = get_python_exe(windowless=True)
            subprocess.Popen([pyw, str(portal_script), "--theme", world], cwd=str(ROOT_DIR))
            self.status_var.set(f"Opening {world.title()} World Portal preview...")

    def _surprise_me(self):
        if self.busy:
            return
        cur = self.selected.get()
        choices = [w[0] for w in WORLDS if w[0] != cur]
        pick = random.choice(choices)
        self._select(pick)
        self._preview_sound()
        self.status_var.set(f"Rolled {pick.title()} World! Click 'Activate Selected World' (or double-click the card) to enter.")

    def _set_busy(self, busy: bool, msg: str):
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.apply_btn.configure(state=state)
        self.revert_btn.configure(state=state)
        self.status_var.set(msg)

    def _spawn_vfx_process(self, world: str, cursor_vfx: bool, ambient: bool):
        if not cursor_vfx and not ambient:
            return
        pyw = get_python_exe(windowless=True)
        args = [pyw, str(ENGINE_DIR / "cursor_vfx.pyw"), "--theme", world]
        if ambient:
            args.append("--ambient")
        if not cursor_vfx:
            args.append("--no-cursor-vfx")
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(args, cwd=str(ROOT_DIR), creationflags=flags)

    def _apply_selected(self):
        if self.busy:
            return
        world = self.selected.get()
        launch_vfx = self.with_vfx.get()
        launch_amb = self.with_ambient.get()
        self._set_busy(True, f"Applying {world.title()} World (wallpapers, accent, icons, sounds, prompt, editors, cursors)...")

        def worker():
            self._save_studio_prefs()
            py = get_python_exe(windowless=False)
            run_hidden([py, str(ENGINE_DIR / "cursor_vfx.pyw"), "--stop"])
            run_hidden([py, str(ENGINE_DIR / "taskbar_studio.py"), "sync-icons", world, "--no-restart"])
            r1 = run_hidden(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ENGINE_DIR / "apply_world.ps1"), "-World", world])
            r2 = run_hidden([py, str(ENGINE_DIR / "world_extras.py"), world])
            r3 = run_hidden([py, str(ENGINE_DIR / "cursor_manager.py"), world])
            if launch_vfx or launch_amb:
                self._spawn_vfx_process(world, launch_vfx, launch_amb)

            portal_script = ENGINE_DIR / "portal_transition.pyw"
            if portal_script.exists():
                pyw = get_python_exe(windowless=True)
                subprocess.Popen([pyw, str(portal_script), "--theme", world], cwd=str(ROOT_DIR))

            err = "".join((r.stderr or r.stdout or "") + "\n" for r in (r1, r2, r3) if r.returncode != 0)

            def done():
                if err.strip():
                    self._set_busy(False, "Finished with warnings.")
                    messagebox.showwarning("World Switcher Notice", err.strip()[:900])
                else:
                    self.root.destroy()

            self.root.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def _revert_all(self):
        if self.busy:
            return
        if not messagebox.askyesno("Revert to Stock Windows", "Restore original Windows wallpaper, lock screen, accent, icons, sounds, editors, PowerShell prompt, cursors, and disable Day/Night Auto-Switch?"):
            return
        self._set_busy(True, "Restoring stock Windows 11 appearance...")

        def worker():
            py = get_python_exe(windowless=False)
            run_hidden([py, str(ENGINE_DIR / "cursor_vfx.pyw"), "--stop"])
            run_hidden([py, str(ENGINE_DIR / "schedule_worlds.py"), "disable"])
            run_hidden([py, str(ENGINE_DIR / "cursor_manager.py"), "restore"])
            run_hidden([py, str(ENGINE_DIR / "world_extras.py"), "revert"])
            run_hidden([py, str(ENGINE_DIR / "taskbar_studio.py"), "revert"])
            run_hidden(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ENGINE_DIR / "revert_world.ps1")])
            self.root.after(0, lambda: (messagebox.showinfo("Restored", "Stock Windows 11 settings restored cleanly!"), self.root.destroy()))

        threading.Thread(target=worker, daemon=True).start()

    def _launch_effects_only(self):
        world = self.selected.get()
        c_on = self.with_vfx.get()
        a_on = self.with_ambient.get()
        if not c_on and not a_on:
            c_on = True
            self.with_vfx.set(True)
        self._spawn_vfx_process(world, c_on, a_on)
        parts = []
        if c_on:
            parts.append("Cursor VFX + Idle Aura + Key Sparks")
        if a_on:
            parts.append("Ambient + Rare Events")
        self.status_var.set(f"Started {world.title()}: {' + '.join(parts)} (Tray icon active in bottom-right!).")

    def _stop_vfx(self):
        py = get_python_exe(windowless=False)
        run_hidden([py, str(ENGINE_DIR / "cursor_vfx.pyw"), "--stop"])
        self.status_var.set("Stopped background VFX cleanly.")

    def _open_schedule_dialog(self):
        st = schedule_worlds.get_status()
        dlg = tk.Toplevel(self.root)
        dlg.title("Day / Night Auto-World Scheduler (0 MB RAM)")
        dlg.configure(bg=PANEL_BG)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        apply_win11_dark_titlebar(dlg, PANEL_BG)

        ids = [w[0] for w in WORLDS]
        day_w = tk.StringVar(value=st.get("day_world", "onepiece"))
        day_t = tk.StringVar(value=st.get("day_time", "07:00"))
        night_w = tk.StringVar(value=st.get("night_world", "berserk"))
        night_t = tk.StringVar(value=st.get("night_time", "20:00"))

        frm = tk.Frame(dlg, bg=PANEL_BG, padx=20, pady=16)
        frm.pack()
        tk.Label(frm, text="Uses Windows native Task Scheduler (0 MB RAM in background)", bg=PANEL_BG, fg=SUB_FG, font=("Segoe UI", 8)).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))

        tk.Label(frm, text="Day World:", bg=PANEL_BG, fg=TEXT_FG, font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", pady=5)
        ttk.Combobox(frm, textvariable=day_w, values=ids, state="readonly", width=15).grid(row=1, column=1, padx=8)
        tk.Entry(frm, textvariable=day_t, width=8, bg="#1C202B", fg=TEXT_FG, insertbackground=TEXT_FG, relief="flat").grid(row=1, column=2)

        tk.Label(frm, text="Night World:", bg=PANEL_BG, fg=TEXT_FG, font=("Segoe UI", 9, "bold")).grid(row=2, column=0, sticky="w", pady=5)
        ttk.Combobox(frm, textvariable=night_w, values=ids, state="readonly", width=15).grid(row=2, column=1, padx=8)
        tk.Entry(frm, textvariable=night_t, width=8, bg="#1C202B", fg=TEXT_FG, insertbackground=TEXT_FG, relief="flat").grid(row=2, column=2)

        brow = tk.Frame(frm, bg=PANEL_BG)
        brow.grid(row=3, column=0, columnspan=3, pady=(14, 0), sticky="e")

        def do_enable():
            try:
                schedule_worlds.enable_schedule(day_w.get(), day_t.get().strip(), night_w.get(), night_t.get().strip())
                self._refresh_schedule_badge()
                self.status_var.set(f"Day/Night Auto-Switch enabled ({day_w.get()} @ {day_t.get()}, {night_w.get()} @ {night_t.get()}).")
                dlg.destroy()
            except Exception as e:
                messagebox.showerror("Scheduler Error", str(e), parent=dlg)

        def do_disable():
            schedule_worlds.disable_schedule()
            self._refresh_schedule_badge()
            self.status_var.set("Day/Night Auto-Switch disabled.")
            dlg.destroy()

        tk.Button(brow, text="Disable Auto-Switch", command=do_disable, bg="#262836", fg="#E6DCDC", relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left", padx=(0, 8))
        tk.Button(brow, text="Save & Enable", command=do_enable, bg="#1F8A4C", fg="#FFFFFF", font=("Segoe UI", 9, "bold"), relief="flat", padx=14, pady=6, cursor="hand2").pack(side="left")

    def _open_taskbar_studio(self):
        """100% Reversible Windows 11 Taskbar Studio: Live Glass/Rim/Telemetry + Pinned World Icons + Native Layout."""
        world = self.selected.get()
        accent = {w[0]: w[3] for w in WORLDS}.get(world, "#A31621")
        cur_lay = taskbar_studio.get_current_layout()

        dlg = tk.Toplevel(self.root)
        dlg.title("Taskbar Studio - World Glass, Icons & Layout (1-Click Reversible)")
        dlg.configure(bg=PANEL_BG)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        apply_win11_dark_titlebar(dlg, PANEL_BG)

        body = tk.Frame(dlg, bg=PANEL_BG, padx=20, pady=16)
        body.pack()

        # Section 1: Live VFX Taskbar Styling (applies while VFX runs, instant revert on stop)
        tk.Label(body, text="1. Live World Taskbar Styling (Pure Win32 + Per-Pixel Alpha)", bg=PANEL_BG, fg=accent, font=("Segoe UI", 9, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        tk.Label(body, text="Taskbar Glass Style:", bg=PANEL_BG, fg=TEXT_FG, font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=3)
        glass_cb = ttk.Combobox(body, textvariable=self.taskbar_glass_var, values=("dynamic", "acrylic", "clear", "off"), state="readonly", width=16)
        glass_cb.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=3)
        glass_cb.bind("<<ComboboxSelected>>", lambda _e: (self._save_studio_prefs(), self._refresh_intensity_pills()))

        tk.Checkbutton(body, text="Living Luminous World Taskbar Rim (top edge aura)", variable=self.taskbar_rim_var, command=lambda: (self._save_studio_prefs(), self._refresh_intensity_pills()), bg=PANEL_BG, fg=TEXT_FG, selectcolor="#252A38", activebackground=PANEL_BG, activeforeground=TEXT_FG, font=("Segoe UI", 9)).grid(row=2, column=0, columnspan=2, sticky="w", pady=2)
        tk.Checkbutton(body, text="Bespoke Lore Telemetry Pill (left taskbar zone: Strain/Chill/Reactor/Posture)", variable=self.taskbar_telemetry_var, command=lambda: (self._save_studio_prefs(), self._refresh_intensity_pills()), bg=PANEL_BG, fg=TEXT_FG, selectcolor="#252A38", activebackground=PANEL_BG, activeforeground=TEXT_FG, font=("Segoe UI", 9)).grid(row=3, column=0, columnspan=2, sticky="w", pady=2)
        tk.Checkbutton(body, text="World-Colored Start Button Crest (click-through, tracks centered/left taskbar)", variable=self.taskbar_start_icon_var, command=lambda: (self._save_studio_prefs(), self._refresh_intensity_pills()), bg=PANEL_BG, fg=TEXT_FG, selectcolor="#252A38", activebackground=PANEL_BG, activeforeground=TEXT_FG, font=("Segoe UI", 9)).grid(row=4, column=0, columnspan=2, sticky="w", pady=(2, 10))

        # Section 2: Custom World-Themed Pinned Taskbar Icons (backed up automatically!)
        tk.Label(body, text=f"2. Pinned Taskbar App Icons ({world.title()} World Set - Auto-Backed Up)", bg=PANEL_BG, fg=accent, font=("Segoe UI", 9, "bold")).grid(row=5, column=0, columnspan=2, sticky="w", pady=(4, 4))
        tk.Checkbutton(body, text="Auto-swap pinned taskbar app icons whenever switching worlds", variable=self.taskbar_auto_icons_var, command=lambda: self._save_studio_prefs(), bg=PANEL_BG, fg=TEXT_FG, selectcolor="#252A38", activebackground=PANEL_BG, activeforeground=TEXT_FG, font=("Segoe UI", 9)).grid(row=6, column=0, columnspan=2, sticky="w", pady=(0, 4))
        ic_row = tk.Frame(body, bg=PANEL_BG)
        ic_row.grid(row=7, column=0, columnspan=2, sticky="w", pady=(0, 10))

        def do_theme_icons():
            n, msg = taskbar_studio.apply_pinned_icons(world, refresh_explorer=True)
            self.status_var.set(msg)
            messagebox.showinfo("Pinned Icons", msg, parent=dlg)

        def do_restore_icons():
            self.taskbar_auto_icons_var.set(False)
            self._save_studio_prefs()
            n, msg = taskbar_studio.restore_pinned_icons(refresh_explorer=True)
            self.status_var.set(msg)
            messagebox.showinfo("Pinned Icons", msg, parent=dlg)

        tk.Button(ic_row, text=f"Theme Pinned Icons ({world.title()})", command=do_theme_icons, bg=accent, fg="#FFFFFF", font=("Segoe UI", 8, "bold"), relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left", padx=(0, 8))
        tk.Button(ic_row, text="Restore Stock Pinned Icons", command=do_restore_icons, bg="#262836", fg="#E6DCDC", font=("Segoe UI", 8, "bold"), relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left")

        # Section 3: Native Win11 Taskbar Layout (0 MB RAM, backed up & restored by Revert_To_Stock.bat)
        tk.Label(body, text="3. Native Windows 11 Taskbar Layout (0 MB RAM, Auto-Backed Up)", bg=PANEL_BG, fg=accent, font=("Segoe UI", 9, "bold")).grid(row=8, column=0, columnspan=2, sticky="w", pady=(4, 6))
        align_var = tk.StringVar(value="Center" if cur_lay["align"] == 1 else "Left")
        search_map = {0: "Hidden", 1: "Icon Only", 2: "Search Pill"}
        search_rev = {"Hidden": 0, "Icon Only": 1, "Search Pill": 2}
        search_var = tk.StringVar(value=search_map.get(cur_lay["search"], "Icon Only"))
        tv_var = tk.BooleanVar(value=bool(cur_lay["task_view"]))
        wid_var = tk.BooleanVar(value=bool(cur_lay["widgets"]))
        ah_var = tk.BooleanVar(value=bool(cur_lay["autohide"]))
        tint_var = tk.BooleanVar(value=bool(self.taskbar_world_tint_var.get()))

        tk.Label(body, text="Icon Alignment:", bg=PANEL_BG, fg=TEXT_FG, font=("Segoe UI", 9)).grid(row=9, column=0, sticky="w", pady=2)
        ttk.Combobox(body, textvariable=align_var, values=("Center", "Left"), state="readonly", width=16).grid(row=9, column=1, sticky="w", padx=(10, 0), pady=2)
        tk.Label(body, text="Search Box:", bg=PANEL_BG, fg=TEXT_FG, font=("Segoe UI", 9)).grid(row=10, column=0, sticky="w", pady=2)
        ttk.Combobox(body, textvariable=search_var, values=("Hidden", "Icon Only", "Search Pill"), state="readonly", width=16).grid(row=10, column=1, sticky="w", padx=(10, 0), pady=2)

        tk.Checkbutton(body, text="Show Task View Button", variable=tv_var, bg=PANEL_BG, fg=TEXT_FG, selectcolor="#252A38", activebackground=PANEL_BG, activeforeground=TEXT_FG, font=("Segoe UI", 9)).grid(row=11, column=0, sticky="w", pady=2)
        tk.Checkbutton(body, text="Show Widgets Button", variable=wid_var, bg=PANEL_BG, fg=TEXT_FG, selectcolor="#252A38", activebackground=PANEL_BG, activeforeground=TEXT_FG, font=("Segoe UI", 9)).grid(row=11, column=1, sticky="w", padx=(10, 0), pady=2)
        tk.Checkbutton(body, text="Cinematic Auto-Hide Taskbar (instant)", variable=ah_var, bg=PANEL_BG, fg=TEXT_FG, selectcolor="#252A38", activebackground=PANEL_BG, activeforeground=TEXT_FG, font=("Segoe UI", 9)).grid(row=12, column=0, sticky="w", pady=(2, 10))
        tk.Checkbutton(body, text="Smoky Dark World-Tinted Taskbar (Native Win11)", variable=tint_var, bg=PANEL_BG, fg=TEXT_FG, selectcolor="#252A38", activebackground=PANEL_BG, activeforeground=TEXT_FG, font=("Segoe UI", 9)).grid(row=12, column=1, sticky="w", padx=(10, 0), pady=(2, 10))

        foot = tk.Frame(body, bg=PANEL_BG)
        foot.grid(row=13, column=0, columnspan=2, sticky="ew", pady=(4, 0))

        def do_apply_layout():
            self.taskbar_world_tint_var.set(tint_var.get())
            self._save_studio_prefs()
            taskbar_studio.apply_layout(
                align=1 if align_var.get() == "Center" else 0,
                search=search_rev.get(search_var.get(), 0),
                task_view=1 if tv_var.get() else 0,
                widgets=1 if wid_var.get() else 0,
                autohide=ah_var.get(),
                world_tint=tint_var.get(),
            )
            self.status_var.set("Applied native Windows 11 taskbar layout & smoky world tint (backed up safely for 1-click revert).")

        def do_restore_layout():
            ok = taskbar_studio.restore_layout()
            self.status_var.set("Restored stock Windows 11 taskbar layout." if ok else "Taskbar layout is already stock.")

        tk.Button(foot, text="Apply Native Layout", command=do_apply_layout, bg="#1F8A4C", fg="#FFFFFF", font=("Segoe UI", 8, "bold"), relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left", padx=(0, 8))
        tk.Button(foot, text="Restore Stock Layout", command=do_restore_layout, bg="#262836", fg="#E6DCDC", font=("Segoe UI", 8, "bold"), relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left")
        tk.Button(foot, text="Done", command=dlg.destroy, bg="#2B3042", fg="#FFFFFF", font=("Segoe UI", 8, "bold"), relief="flat", padx=14, pady=6, cursor="hand2").pack(side="right")

    def _open_browser_folder(self):
        world = self.selected.get()
        folder = WORLDS_DIR / world / "browser_theme"
        if folder.exists():
            os.startfile(str(folder))
            self.status_var.set(f"Opened {folder.name} for {world.title()} - load THIS exact folder in chrome://extensions or edge://extensions.")

    def _open_assets_folder(self):
        world = self.selected.get()
        folder = WORLDS_DIR / world / "assets"
        if folder.exists():
            os.startfile(str(folder))

    def _import_zip(self):
        zpath = filedialog.askopenfilename(title="Select Wallpapers ZIP Archive", filetypes=[("ZIP archives", "*.zip"), ("All files", "*.*")])
        if not zpath:
            return
        self._set_busy(True, f"Importing wallpapers from {Path(zpath).name}...")

        def worker():
            py = get_python_exe(windowless=False)
            r = run_hidden([py, str(ENGINE_DIR / "import_wallpapers_zip.py"), zpath])
            def done():
                self._set_busy(False, "Import finished! Re-open World Switcher to see refreshed thumbnails.")
                if r.returncode == 0:
                    messagebox.showinfo("Wallpapers Imported", (r.stdout or "Imported successfully!").strip())
                else:
                    messagebox.showerror("Import Error", (r.stderr or r.stdout or "Import failed.").strip()[:900])
            self.root.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = WorldSwitcherApp(self_test="--self-test" in sys.argv)
    app.run()
