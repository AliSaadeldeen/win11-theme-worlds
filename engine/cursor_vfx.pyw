r"""
Win11 Theme Worlds - 3-Tier Lightweight VFX & Ambient Atmosphere Engine (cursor_vfx.pyw)
----------------------------------------------------------------------------------------
Supports all 7 worlds (berserk, winter, doom, daredevil, tva, onepiece, inscryption)
with zero screen darkening (magenta chroma key #FF00FE, height = vh - 1, auto SW_HIDE).

3 Tiers of Effects:
  1. Idle Cursor Aura       : Subtle living world motes/pulses when the mouse rests still
  2. Active Mouse & Keys    : Kinetic trails, typing micro-sparks (ON by default!), live
                              click-down/hold cursor swap, Brand/Snowflake/Seal/Sonar/
                              Timeline/Haki/Card click bursts, right-click & middle-click flourish
  3. Ambient World Particles: Optional full-screen independent atmosphere per world
                              (Winter snow, Berserk embers, Doom arcane motes, Daredevil
                               night rain, TVA timeline ticks, One Piece dawn clouds/Haki,
                               Inscryption candle dust & sage fireflies)

CLI Flags:
  --theme <world>      Select world theme
  --ambient            Enable full-screen ambient world particles on startup
  --no-cursor-vfx      Run ambient particles only (disable mouse trails & click swap)
  --stop               Cleanly stop any running background instance
  --self-test          Run automated smoke test and exit cleanly

Global Hotkeys:
  Ctrl + Alt + S  -> Pause / Resume ALL VFX instantly (gaming / PDFs)
  Ctrl + Alt + C  -> Toggle Cursor VFX ON / OFF
  Ctrl + Alt + A  -> Toggle Ambient Screen Particles ON / OFF
  Ctrl + Alt + E  -> Toggle Automatic Rare World Events ON / OFF
  Ctrl + Alt + K  -> Toggle Typing Micro-Sparks ON / OFF (ON by default)
  Ctrl + Alt + I  -> Toggle Idle Cursor Aura ON / OFF (ON by default)
  Ctrl + Alt + Q  -> Cleanly exit background engine
"""

import atexit
import ctypes
from ctypes import wintypes
import json
import math
import os
from pathlib import Path
import queue
import random
import subprocess
import sys
import threading
import time
import traceback
import tkinter as tk
import winsound

ENGINE_DIR = Path(__file__).resolve().parent
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))
try:
    from tray_icon import (
        NativeTrayIcon,
        CMD_PAUSE, CMD_CURSOR_VFX, CMD_AMBIENT, CMD_INTENSITY,
        CMD_EVENTS_TOGGLE, CMD_EVENT_SOUND, CMD_EVENT,
        CMD_IDLE, CMD_KEYS, CMD_SHAKE, CMD_AUTOPAUSE,
        CMD_VOL_HUD, CMD_BRIGHTNESS_HUD, CMD_SCROLL_VFX, CMD_CIRCLE_VORTEX,
        CMD_TASKBAR_GLASS, CMD_TASKBAR_RIM, CMD_TASKBAR_TELEMETRY, CMD_INVOKE_RITUAL, CMD_RITUAL_AUDIO,
        CMD_ACTION_BANNERS, CMD_CORNER_FRAME, CMD_AMBIENT_AUDIO, CMD_USB_ARRIVED,
        CMD_MEDIA_HUD, CMD_BATTERY_HUD, CMD_AUDIO_HORIZON, CMD_WORLD_WHEEL,
        CMD_DESKTOP_CLOCK, CMD_STUDY_MODE, CMD_KEY_FOLEY, CMD_MICRO_ECHOES, CMD_MUTE_ALL_AUDIO,
        CMD_UNLOCK_GREETING, CMD_WEATHER_CLOCK, CMD_DAILY_RHYTHM, CMD_HOURLY_CHIME, CMD_SESSION_UNLOCK,
        CMD_FOCUS_25, CMD_FOCUS_50, CMD_FOCUS_5, CMD_FOCUS_CANCEL,
        CMD_VOL_UP, CMD_VOL_DOWN, CMD_VOL_MUTE, CMD_SCROLL_UP, CMD_SCROLL_DOWN, CMD_SWITCH_BASE, WORLD_IDS,
        CMD_SWITCHER, CMD_QUIT,
    )
    HAS_TRAY = True
except Exception:
    HAS_TRAY = False
try:
    import alpha_overlay as ao
    HAS_ALPHA = True
except Exception:
    HAS_ALPHA = False
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"
ACTIVE_THEME_FILE = ENGINE_DIR / "active_theme.txt"
PREFS_FILE = ENGINE_DIR / "backups" / "vfx_prefs.json"

# --- Win32 constants ---
GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000

HWND_TOPMOST = wintypes.HWND(-1)
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010

SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
DWMWA_TRANSITIONS_FORCEDISABLED = 3

SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79

VK_LBUTTON = 0x01
VK_RBUTTON = 0x02
VK_MBUTTON = 0x04
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_A = 0x41
VK_C = 0x43
VK_E = 0x45
VK_I = 0x49
VK_K = 0x4B
VK_S = 0x53
VK_R = 0x52
VK_V = 0x56
VK_W = 0x57
VK_Q = 0x51
VK_ESCAPE = 0x1B
VK_SNAPSHOT = 0x2C
VK_BACK = 0x08
VK_RETURN = 0x0D
VK_SHIFT = 0x10
VK_LWIN = 0x5B
VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF
VK_MEDIA_NEXT = 0xB0
VK_MEDIA_PREV = 0xB1
VK_MEDIA_PLAY_PAUSE = 0xB3

# Real printable letter/number/space VKs (edge-triggered, excludes Backspace/Enter/shortcuts!)
PRINTABLE_VKS = tuple(range(0x30, 0x3A)) + tuple(range(0x41, 0x5B)) + (0x20,)
TRACKED_TYPE_VKS = PRINTABLE_VKS + (VK_BACK, VK_RETURN)

IMAGE_CURSOR = 2
LR_LOADFROMFILE = 0x0010
OCR_NORMAL = 32512
OCR_HAND = 32649
SPI_SETCURSORS = 0x0057

STOP_EVENT_NAME = "Local\\CursorVFXEngine_StopEvent_v4"
MUTEX_NAME = "Local\\CursorVFXEngine_Mutex_v4"
PID_FILE = ENGINE_DIR / "backups" / "vfx.pid"
EVENT_ALL_ACCESS = 0x1F0003
WAIT_OBJECT_0 = 0x00000000
PROCESS_SYNCHRONIZE = 0x00100000
PROCESS_TERMINATE = 0x0001

CHROMA_KEY = "#FF00FE"

THEME_CFG = {
    "berserk": {
        "label": "BERSERK VFX",
        "ambient_label": "Eclipse Ash & Blood Corona",
        "toast_fg": "#FFD6DA",
        "toast_border": "#E62234",
        # Cold Dragonslayer tempered-steel silver sparks on movement, visceral crimson on Brand click!
        "primary_ramp": ("#FF384B", "#D61F32", "#A31621", "#6E0D16", "#38070B"),
        "secondary_ramp": ("#F2F6FA", "#C8D0D8", "#8A929C", "#545862", "#282A30"),
        "ring_ramp": ("#FF3044", "#D61F32", "#A31621", "#6E0E17", "#38070B"),
        "rclick_ramp": ("#E6ECF2", "#D61F32", "#8E121D", "#4A0A10", "#240407"),
        "slash_ramp": ("#F0F4F8", "#D0D8E0", "#A31621", "#4A0910"),
        "hold_outer": "#FF3044",
        "hold_inner": "#EEF4F8",
    },
    "winter": {
        "label": "WINTER VFX",
        "ambient_label": "Margin Snow & 4-Corner Frost",
        "toast_fg": "#EBF7FF",
        "toast_border": "#4EE0E8",
        # Contrasting Aurora-Teal & Ice-Cyan cursor trail (no more white-on-white clutter!)
        "primary_ramp": ("#6BF0F5", "#48CFE0", "#3898D6", "#236494", "#123452"),
        "secondary_ramp": ("#FFFFFF", "#B8E8FF", "#6ECBFF", "#3A7CA8", "#1F445E"),
        "ring_ramp": ("#8CF6FA", "#48CFE0", "#3898D6", "#236494", "#123452"),
        "rclick_ramp": ("#D6FAFF", "#6BF0F5", "#3898D6", "#1F5885", "#112E47"),
        "slash_ramp": ("#8CF6FA", "#48CFE0", "#2D8AC4", "#174A70"),
        "hold_outer": "#4EE0E8",
        "hold_inner": "#FFFFFF",
    },
    "doom": {
        "label": "DOOM VFX",
        "ambient_label": "Latverian Arcane Motes & Sigil",
        "toast_fg": "#D6F5E3",
        "toast_border": "#2ECC71",
        "primary_ramp": ("#A8FFD0", "#2ECC71", "#1F8A4C", "#135730", "#0A2E1A"),
        "secondary_ramp": ("#E6F0EA", "#B8C2BC", "#6E8278", "#3B4A42", "#1B2420"),
        "ring_ramp": ("#A8FFD0", "#2ECC71", "#1F8A4C", "#135730", "#0A2E1A"),
        "rclick_ramp": ("#D6DFDA", "#96B8A4", "#1F8A4C", "#124D2B", "#092616"),
        "slash_ramp": ("#E0ECE5", "#2ECC71", "#135730", "#0A2E1A"),
        "hold_outer": "#2ECC71",
        "hold_inner": "#D6F5E3",
    },
    "daredevil": {
        "label": "DAREDEVIL VFX",
        "ambient_label": "Noir Night Rain & Radar Spire",
        "toast_fg": "#F0ECEE",
        "toast_border": "#FF5A5F",
        # Frank Miller Noir: stark silver-white + razor-thin infrared crimson sonar echoes
        "primary_ramp": ("#FFFFFF", "#D8D4D8", "#9A949A", "#565258", "#26242A"),
        "secondary_ramp": ("#FF5A5F", "#E0313A", "#C81D25", "#7A1217", "#38080A"),
        "ring_ramp": ("#FF5A5F", "#E0313A", "#C81D25", "#7A1217", "#3D090C"),
        "rclick_ramp": ("#FFFFFF", "#FF5A5F", "#C81D25", "#5C0D11", "#240507"),
        "slash_ramp": ("#FFFFFF", "#C8C2C6", "#C81D25", "#4A0A0D"),
        "hold_outer": "#FF5A5F",
        "hold_inner": "#FFFFFF",
    },
    "tva": {
        "label": "TVA VFX",
        "ambient_label": "Sacred Timeline Stream & Prism",
        "toast_fg": "#FAF0D7",
        "toast_border": "#F4C95D",
        "primary_ramp": ("#FAF0D7", "#F4C95D", "#D48B28", "#8A5616", "#42280A"),
        "secondary_ramp": ("#FFE49E", "#E6A83E", "#B3701C", "#6E4310", "#331F08"),
        "ring_ramp": ("#FAF0D7", "#F4C95D", "#D48B28", "#8A5616", "#42280A"),
        "rclick_ramp": ("#F4C95D", "#D48B28", "#965E18", "#57350C", "#291806"),
        "slash_ramp": ("#F4C95D", "#D48B28", "#8A5616", "#42280A"),
        "hold_outer": "#F4C95D",
        "hold_inner": "#FAF0D7",
    },
    "onepiece": {
        "label": "ONE PIECE VFX",
        "ambient_label": "Hagoromo Clouds & DOOM!! Brush",
        "toast_fg": "#F4F1EA",
        "toast_border": "#F5B700",
        "primary_ramp": ("#FFFFFF", "#F4F1EA", "#FFE494", "#F5B700", "#7D5D0A"),
        "secondary_ramp": ("#D8B8FF", "#9B5DE5", "#703FB3", "#462673", "#23143B"),
        "ring_ramp": ("#FFFFFF", "#FFE494", "#F5B700", "#9B5DE5", "#3E2666"),
        "rclick_ramp": ("#F4F1EA", "#CBB0F5", "#9B5DE5", "#5C3594", "#291845"),
        "slash_ramp": ("#F4F1EA", "#F5B700", "#9B5DE5", "#3A235C"),
        "hold_outer": "#F5B700",
        "hold_inner": "#F4F1EA",
    },
    "inscryption": {
        "label": "INSCRYPTION VFX",
        "ambient_label": "Leshy Sage Fireflies & Beast Card",
        "toast_fg": "#DCE8DF",
        "toast_border": "#6B9E78",
        # Shifted to Leshy phosphor sage-green + bleached bone (distinct from TVA amber!)
        "primary_ramp": ("#B4E6BF", "#6B9E78", "#4D7A58", "#2F4D37", "#18291D"),
        "secondary_ramp": ("#EFE6D4", "#D8CCB8", "#E08E45", "#6B4420", "#2E1C0D"),
        "ring_ramp": ("#B4E6BF", "#6B9E78", "#E08E45", "#4D7A58", "#1F3324"),
        "rclick_ramp": ("#EFE6D4", "#6B9E78", "#466E50", "#28402E", "#162419"),
        "slash_ramp": ("#B4E6BF", "#6B9E78", "#3B5E44", "#1A2B1F"),
        "hold_outer": "#6B9E78",
        "hold_inner": "#EFE6D4",
    },
    "sekiro": {
        "label": "SEKIRO VFX",
        "ambient_label": "Ashina Sakura Petals & Perilous Kanji",
        "toast_fg": "#FCE4EA",
        "toast_border": "#E89BAE",
        # Pale Sakura petals + Golden Katana Deflect sparks on click!
        "primary_ramp": ("#FFE49E", "#F5B700", "#E0463A", "#8F261E", "#42110D"),
        "secondary_ramp": ("#FFE8EE", "#F4B8C4", "#E89BAE", "#A85E70", "#542C36"),
        "ring_ramp": ("#FFF0B8", "#FFD166", "#E0463A", "#9E2820", "#47110D"),
        "rclick_ramp": ("#FFE8EE", "#F4B8C4", "#E0463A", "#7A201A", "#380E0B"),
        "slash_ramp": ("#FFF2C6", "#F4B8C4", "#E0463A", "#611712"),
        "hold_outer": "#FFD166",
        "hold_inner": "#FFE8EE",
    },
    "eldenring": {
        "label": "ELDEN RING VFX",
        "ambient_label": "Siofra Starlight & Great Rune",
        "toast_fg": "#E6FAF4",
        "toast_border": "#7FD8BE",
        # Siofra Starlight Mint + Golden Guidance of Grace!
        "primary_ramp": ("#FFF4CC", "#E8C97A", "#C49E48", "#7A6024", "#3B2E10"),
        "secondary_ramp": ("#E6FFF7", "#7FD8BE", "#48A890", "#266355", "#12332C"),
        "ring_ramp": ("#FFF4CC", "#E8C97A", "#7FD8BE", "#3E8C78", "#183B33"),
        "rclick_ramp": ("#E6FFF7", "#7FD8BE", "#E8C97A", "#5E4A1C", "#29200C"),
        "slash_ramp": ("#FFF4CC", "#E8C97A", "#7FD8BE", "#245C4E"),
        "hold_outer": "#E8C97A",
        "hold_inner": "#7FD8BE",
    },
}

MAX_PARTICLES = 64
MAX_RINGS = 10
MAX_SLASHES = 10

INTENSITY_LEVELS = ("whisper", "balanced", "storm")
INTENSITY_CFG = {
    "whisper":  {"max_amb": 10, "interval_mult": 2.20, "speed_mult": 0.78},
    "balanced": {"max_amb": 22, "interval_mult": 1.00, "speed_mult": 1.00},
    "storm":    {"max_amb": 40, "interval_mult": 0.55, "speed_mult": 1.30},
}

DEFAULT_PREFS = {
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


def load_vfx_prefs() -> dict:
    prefs = dict(DEFAULT_PREFS)
    try:
        if PREFS_FILE.exists():
            data = json.loads(PREFS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                if data.get("intensity") in INTENSITY_CFG:
                    prefs["intensity"] = data["intensity"]
                if data.get("taskbar_glass") in ("off", "clear", "acrylic", "dynamic"):
                    prefs["taskbar_glass"] = data["taskbar_glass"]
                for k in (
                    "events_auto", "event_sound", "shake", "autopause",
                    "vol_hud", "brightness_hud", "scroll_vfx", "circle_vortex",
                    "taskbar_rim", "taskbar_telemetry",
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


def is_fullscreen_busy() -> bool:
    """Zero-CPU native Win32 check for fullscreen D3D games, videos, or presentations."""
    try:
        state = ctypes.c_int(0)
        hr = ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state))
        return hr == 0 and state.value in (2, 3, 4)
    except Exception:
        return False

ACTIVE_FRAME_MS = 16     # ~60 FPS during cursor trails / clicks
AMBIENT_FRAME_MS = 33    # ~30 FPS for ultra-lightweight ambient-only / idle-aura motion
IDLE_POLL_MS = 32
PAUSED_POLL_MS = 110
MOVE_THRESHOLD_PX = 6
SPAWN_COOLDOWN_S = 0.016


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


def setup_win32():
    u = ctypes.WinDLL("user32", use_last_error=True)
    k = ctypes.WinDLL("kernel32", use_last_error=True)

    u.GetParent.argtypes = [wintypes.HWND]
    u.GetParent.restype = wintypes.HWND
    u.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    u.GetWindowLongW.restype = ctypes.c_long
    u.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    u.SetWindowLongW.restype = ctypes.c_long
    u.SetWindowPos.argtypes = [
        wintypes.HWND, wintypes.HWND,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint,
    ]
    u.SetWindowPos.restype = wintypes.BOOL
    u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    u.ShowWindow.restype = wintypes.BOOL
    u.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
    u.GetCursorPos.restype = wintypes.BOOL
    u.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
    u.SetCursorPos.restype = wintypes.BOOL
    u.GetAsyncKeyState.argtypes = [ctypes.c_int]
    u.GetAsyncKeyState.restype = ctypes.c_short
    u.GetSystemMetrics.argtypes = [ctypes.c_int]
    u.GetSystemMetrics.restype = ctypes.c_int
    u.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
    u.LoadImageW.restype = wintypes.HANDLE
    u.CopyImage.argtypes = [wintypes.HANDLE, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
    u.CopyImage.restype = wintypes.HANDLE
    u.SetSystemCursor.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    u.SetSystemCursor.restype = wintypes.BOOL
    u.DestroyCursor.argtypes = [wintypes.HANDLE]
    u.DestroyCursor.restype = wintypes.BOOL
    u.SystemParametersInfoW.argtypes = [ctypes.c_uint, ctypes.c_uint, wintypes.LPVOID, ctypes.c_uint]
    u.SystemParametersInfoW.restype = wintypes.BOOL

    k.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    k.CreateMutexW.restype = wintypes.HANDLE
    k.CreateEventW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    k.CreateEventW.restype = wintypes.HANDLE
    k.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    k.OpenEventW.restype = wintypes.HANDLE
    k.SetEvent.argtypes = [wintypes.HANDLE]
    k.SetEvent.restype = wintypes.BOOL
    k.ResetEvent.argtypes = [wintypes.HANDLE]
    k.ResetEvent.restype = wintypes.BOOL
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k.WaitForSingleObject.restype = wintypes.DWORD
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.CloseHandle.restype = wintypes.BOOL
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.OpenProcess.restype = wintypes.HANDLE
    k.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    k.TerminateProcess.restype = wintypes.BOOL

    return u, k


def _read_pid_file() -> int | None:
    try:
        if PID_FILE.exists():
            txt = PID_FILE.read_text(encoding="utf-8").strip()
            if txt.isdigit():
                return int(txt)
    except Exception:
        pass
    return None


def _write_pid_file():
    try:
        PID_FILE.parent.mkdir(parents=True, exist_ok=True)
        PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    except Exception:
        pass


def _clear_pid_file():
    try:
        if PID_FILE.exists() and PID_FILE.read_text(encoding="utf-8").strip() == str(os.getpid()):
            PID_FILE.unlink()
    except Exception:
        pass


def signal_existing_to_stop(k):
    """Guarantee any previous cursor_vfx.pyw exits completely before a new one starts (prevents stacked LL hooks!)."""
    old_pid = _read_pid_file()
    my_pid = os.getpid()
    h_old = None
    if old_pid and old_pid != my_pid:
        h_old = k.OpenProcess(PROCESS_SYNCHRONIZE | PROCESS_TERMINATE, False, old_pid)

    ev = k.OpenEventW(EVENT_ALL_ACCESS, False, STOP_EVENT_NAME)
    if ev:
        k.SetEvent(ev)
        k.CloseHandle(ev)

    if h_old:
        # Wait up to 1.8s for clean teardown (normally finishes in <80ms), then reap any wedged zombie!
        res = k.WaitForSingleObject(h_old, 1800)
        if res != WAIT_OBJECT_0:
            k.TerminateProcess(h_old, 0)
            k.WaitForSingleObject(h_old, 400)
        k.CloseHandle(h_old)
    elif ev:
        time.sleep(0.35)


def enable_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def disable_dwm_transitions(hwnd):
    try:
        dwmapi = ctypes.WinDLL("dwmapi")
        val = ctypes.c_int(1)
        dwmapi.DwmSetWindowAttribute(hwnd, DWMWA_TRANSITIONS_FORCEDISABLED, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:
        pass


class LiveClickCursorSwapper:
    def __init__(self, user32, theme: str):
        self.user32 = user32
        self.theme_dir = WORLDS_DIR / theme / "cursors"
        self.pressed = False
        self.handles: dict[str, int] = {}
        self._load_handles()
        atexit.register(self.cleanup)

    def _load(self, fname: str):
        path = self.theme_dir / fname
        if not path.exists():
            return None
        h = self.user32.LoadImageW(None, str(path), IMAGE_CURSOR, 0, 0, LR_LOADFROMFILE)
        return h if h else None

    def _load_handles(self):
        normal_file = "normal.ani" if (self.theme_dir / "normal.ani").exists() else "normal.cur"
        for key, fname in (
            ("normal", normal_file),
            ("normal_click", "normal_click.cur"),
            ("link", "link.ani"),
            ("link_click", "link_click.cur"),
        ):
            h = self._load(fname)
            if h:
                self.handles[key] = h

    def _apply_copy(self, key: str, ocr_id: int):
        h = self.handles.get(key)
        if not h:
            return
        copy_h = self.user32.CopyImage(h, IMAGE_CURSOR, 0, 0, 0)
        if copy_h:
            self.user32.SetSystemCursor(copy_h, ocr_id)

    def set_pressed(self, is_pressed: bool):
        if is_pressed == self.pressed:
            return
        self.pressed = is_pressed
        if is_pressed:
            self._apply_copy("normal_click", OCR_NORMAL)
            self._apply_copy("link_click", OCR_HAND)
        else:
            self._apply_copy("normal", OCR_NORMAL)
            self._apply_copy("link", OCR_HAND)

    def restore_registry_cursors(self):
        self.pressed = False
        self.user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, 0)

    def cleanup(self):
        if self.pressed:
            self.restore_registry_cursors()
        for h in list(self.handles.values()):
            try:
                self.user32.DestroyCursor(h)
            except Exception:
                pass
        self.handles.clear()


class Particle:
    __slots__ = ("cid", "x", "y", "vx", "vy", "size", "age", "life", "kind", "ramp", "sway_phase")

    def __init__(self, cid, x, y, vx, vy, size, life, kind, ramp):
        self.cid = cid
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.size = size
        self.age = 0.0
        self.life = life
        self.kind = kind
        self.ramp = ramp
        self.sway_phase = random.uniform(0.0, math.tau)


class AmbientItem:
    __slots__ = ("cid", "x", "y", "vx", "vy", "size", "age", "life", "kind", "ramp", "phase", "sway_amp")

    def __init__(self, cid, x, y, vx, vy, size, life, kind, ramp, sway_amp=14.0):
        self.cid = cid
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.size = size
        self.age = 0.0
        self.life = life
        self.kind = kind
        self.ramp = ramp
        self.phase = random.uniform(0.0, math.tau)
        self.sway_amp = sway_amp


class ShockRing:
    __slots__ = ("ring_id", "rune_ids", "cx", "cy", "max_r", "age", "life", "ramp")

    def __init__(self, ring_id, rune_ids, cx, cy, max_r, life, ramp):
        self.ring_id = ring_id
        self.rune_ids = rune_ids
        self.cx = cx
        self.cy = cy
        self.max_r = max_r
        self.age = 0.0
        self.life = life
        self.ramp = ramp


class SlashSegment:
    __slots__ = ("cid", "age", "life")

    def __init__(self, cid, life):
        self.cid = cid
        self.age = 0.0
        self.life = life


class WorldEventEffect:
    """Subtle rare cinematic moment near screen edges (every ~28-44s while ambient is ON)."""
    __slots__ = ("kind", "cids", "cx", "cy", "age", "life", "extra")

    def __init__(self, kind: str, cids: list[int], cx: float, cy: float, life: float, extra=None):
        self.kind = kind
        self.cids = cids
        self.cx = cx
        self.cy = cy
        self.age = 0.0
        self.life = life
        self.extra = extra or {}


class CataclysmFX:
    """Bespoke 25-second Stage-3 World Crisis Aftermath storm item (zero generic dots, capped for 60 FPS!)."""
    __slots__ = ("kind", "cids", "x", "y", "vx", "vy", "age", "life", "phase", "ramp", "extra")

    def __init__(self, kind: str, cids: list[int], x: float, y: float, vx: float, vy: float, life: float, ramp: tuple[str, ...], extra=None):
        self.kind = kind
        self.cids = cids
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.age = 0.0
        self.life = life
        self.phase = random.uniform(0.0, math.tau)
        self.ramp = ramp
        self.extra = extra or {}


class CursorVFXOverlay:
    def __init__(
        self,
        theme: str,
        user32,
        kernel32,
        stop_event,
        self_test: bool = False,
        ambient_enabled: bool = False,
        cursor_vfx_enabled: bool = True,
    ):
        self.theme = theme
        self.cfg = THEME_CFG[theme]
        self.user32 = user32
        self.kernel32 = kernel32
        self.stop_event = stop_event
        self.self_test = self_test
        self.pt = POINT()

        self.cursor_vfx_enabled = cursor_vfx_enabled
        self.ambient_enabled = ambient_enabled
        self.idle_aura_enabled = cursor_vfx_enabled   # Subtle living idle cursor aura ON by default
        self.kb_sparks_enabled = cursor_vfx_enabled   # Typing micro-sparks ON by default!

        prefs = load_vfx_prefs()
        self.intensity = prefs["intensity"]
        self.events_auto_enabled = prefs["events_auto"]
        self.event_sound_enabled = prefs["event_sound"]
        self.shake_enabled = prefs["shake"]
        self.autopause_enabled = prefs["autopause"]
        self.vol_hud_enabled = prefs["vol_hud"]
        self.brightness_hud_enabled = prefs["brightness_hud"]
        self.scroll_vfx_enabled = prefs["scroll_vfx"]
        self.circle_vortex_enabled = prefs["circle_vortex"]
        self.taskbar_glass_mode = prefs["taskbar_glass"]
        self.taskbar_rim_enabled = prefs["taskbar_rim"]
        self.taskbar_telemetry_enabled = prefs["taskbar_telemetry"]
        self.action_banners_enabled = prefs["action_banners"]
        self.corner_frame_enabled = prefs["corner_frame"]
        self.ambient_audio_enabled = prefs["ambient_audio"]
        self.media_hud_enabled = prefs["media_hud"]
        self.battery_hud_enabled = prefs["battery_hud"]
        self.audio_horizon_enabled = prefs["audio_horizon"]
        self.desktop_clock_enabled = prefs["desktop_clock"]
        self.study_mode_enabled = prefs["study_mode"]
        self.key_foley_enabled = prefs["key_foley"]
        self.micro_echoes_enabled = prefs["micro_echoes"]
        self.mute_all_audio = prefs["mute_all_audio"]
        self.unlock_greeting_enabled = prefs["unlock_greeting"]
        self.weather_clock_enabled = prefs["weather_clock"]
        self.daily_rhythm_enabled = prefs["daily_rhythm"]
        self.hourly_chime_enabled = prefs["hourly_chime"]
        self.ritual_audio_enabled = prefs["ritual_audio"]
        self.ambient_audio_playing = False
        self.fullscreen_paused = False
        self.in_study_app = False

        # Live weather cache (updated every 30 min on tiny background daemon thread, never blocks UI!)
        self.weather_str = ""
        self.last_weather_fetch_t = 0.0
        self.last_unlock_banner_t = 0.0
        self.last_rhythm_check_t = time.perf_counter()
        self.last_rhythm_hour_key = time.strftime("%Y-%m-%d %H", time.localtime())

        # Power-Mode Typing Combo state (true key-down edge detection, zero key-repeat spam!)
        self.typing_combo = 0
        self.last_type_combo_t = 0.0
        self.prev_keys_down: dict[int, bool] = {}
        self.last_fg_check_t = time.perf_counter()
        self.prev_copy_combo = False
        self.last_echo_t = 0.0
        self.last_clip_check_t = time.perf_counter()
        self.last_clip_seq = ao.get_clipboard_image_seq()[0] if (HAS_ALPHA and not self_test) else 0

        # True 32-bit Per-Pixel Alpha Compositor for Lore Events, Action Banners, Volume/Media HUD, Corner Frame & Audio Horizon
        self.alpha_stage = ao.AlphaStageManager(theme) if HAS_ALPHA else None
        self.last_recycle_count = ao.get_recycle_bin_count() if (HAS_ALPHA and not self_test) else 0
        self.last_recycle_check_t = time.perf_counter()
        self.last_usb_banner_t = 0.0
        self.last_vol_trigger_t = 0.0
        self.vol_watcher = ao.SystemVolumeWatcher() if (HAS_ALPHA and not self_test) else None
        self.last_vol_state = self.vol_watcher.read() if self.vol_watcher else None
        self.last_vol_poll_t = time.perf_counter()
        self.last_bright_check_t = time.perf_counter()
        self.last_brightness = ao.get_screen_brightness() if (HAS_ALPHA and not self_test) else None

        # Now-Playing Media detector state (0% CPU EnumWindows)
        self.last_media_check_t = time.perf_counter()
        self.last_media_key = ao.detect_now_playing() if (HAS_ALPHA and not self_test) else None

        # Battery & Charger Lore monitor state
        self.last_bat_check_t = time.perf_counter()
        self.has_battery, self.last_ac_online, self.last_bat_pct = ao.get_battery_status() if (HAS_ALPHA and not self_test) else (False, True, 100)
        self.low_bat_warned = False
        self.crit_bat_warned = False

        # Focus / Bonfire Rest Timer state
        self.focus_end_t = 0.0
        self.focus_prev_intensity: str | None = None

        self.swapper = None if (self_test or not cursor_vfx_enabled) else LiveClickCursorSwapper(user32, theme)

        self.vx = self.user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
        self.vy = self.user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
        self.vw = self.user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
        self.vh = max(100, self.user32.GetSystemMetrics(SM_CYVIRTUALSCREEN) - 1)

        self.root = tk.Tk()
        self.root.title(f"Cursor VFX ({theme})")
        self.root.overrideredirect(True)
        self.root.geometry(f"{self.vw}x{self.vh}+{self.vx}+{self.vy}")
        self.root.configure(bg=CHROMA_KEY)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", CHROMA_KEY)

        self.canvas = tk.Canvas(self.root, width=self.vw, height=self.vh, bg=CHROMA_KEY, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)

        self.root.update_idletasks()
        win_id = wintypes.HWND(self.root.winfo_id())
        parent = self.user32.GetParent(win_id)
        self.hwnd = parent if parent else win_id

        ex_style = self.user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
        ex_style |= WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        self.user32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, ex_style)
        disable_dwm_transitions(self.hwnd)
        self._raise_topmost()

        self.overlay_visible = True
        self.paused = False
        self.running = True

        self.particles: list[Particle] = []
        self.ambient: list[AmbientItem] = []
        self.rings: list[ShockRing] = []
        self.slashes: list[SlashSegment] = []
        self.events: list[WorldEventEffect] = []
        self.hold_ids: list[int] = []
        self.hold_age = 0.0
        self.wind_gust_until = 0.0

        self.last_mx, self.last_my = self._get_cursor_local()
        now = time.perf_counter()
        self.last_move_t = now
        self.last_spawn_t = 0.0
        self.last_idle_spawn_t = now
        self.last_ambient_spawn_t = 0.0
        self.next_event_t = now + random.uniform(22.0, 38.0)
        self.last_kb_spark_t = 0.0
        self.last_tick_t = now
        self.last_topmost_t = now
        self.last_fs_check_t = now

        # Shake-to-Awaken (strict horizontal!) + Forbidden Ritual (Infinity x2 / Alt+Circle / Ctrl+Alt+R)
        self.shake_dir = 0
        self.shake_anchor_x = self.last_mx
        self.shake_anchor_y = self.last_my
        self.shake_flips: list[float] = []
        self.last_shake_t = 0.0
        self.alt_circle_pts: list[tuple[float, float, float]] = []
        self.inf_pts: list[tuple[float, float, float]] = []
        self.last_circle_t = 0.0
        self.ritual_stage = 0
        self.ritual_seal_expires = 0.0
        self.ritual_overdrive_until = 0.0
        self.ritual_overdrive_tier = 0
        self.curse_until = 0.0
        self.aftermath_active = False
        self.cataclysm_audio_playing = False
        self.cataclysm_fx: list[CataclysmFX] = []
        self.last_cataclysm_spawn_t = 0.0
        self.next_cataclysm_surge_t = 0.0
        self.last_poss_fx_t = 0.0
        self._poss_triggered_fx = False
        self._shake_busy = False
        self.last_pull_t = 0.0
        self.active_fg_app = "WINDOWS"

        # Pure-stdlib Win32 System Tray Icon (zero extra processes; thread-safe queue -> main Tk thread!)
        self.tray_cmd_q: queue.SimpleQueue[int] = queue.SimpleQueue()
        self.tray = None
        if HAS_TRAY and not self_test:
            ico = WORLDS_DIR / theme / "icons" / "this_pc.ico"
            self.tray = NativeTrayIcon(
                f"Win11 Worlds - {self.cfg['label']}",
                ico if ico.exists() else None,
                self._get_tray_state,
                self.tray_cmd_q.put,
            )
            self.tray.start()

        self.prev_lbtn = False
        self.prev_rbtn = False
        self.prev_mbtn = False
        self.prev_toggle_hotkey = False
        self.prev_cursor_hotkey = False
        self.prev_events_hotkey = False
        self.prev_quit_hotkey = False
        self.prev_kb_hotkey = False
        self.prev_amb_hotkey = False
        self.prev_idle_hotkey = False
        self.prev_wheel_hotkey = False
        self.prev_ritual_hotkey = False

        self.toast_ids: list[int] = []
        self.toast_expire_t = 0.0

        mode_parts = []
        if self.cursor_vfx_enabled:
            mode_parts.append("CURSOR+KEYS")
        if self.ambient_enabled:
            mode_parts.append(f"AMBIENT:{self.intensity.upper()}")
        mode_str = " + ".join(mode_parts) or "ON"
        self._show_toast(
            f"{self.cfg['label']} ({mode_str}) · Tray icon active · Shake mouse to surge!",
            self.cfg["toast_fg"],
            2.6,
        )

        # Pre-seed a few gentle ambient particles right away if ambient is enabled
        if self.ambient_enabled:
            seed_n = max(4, INTENSITY_CFG[self.intensity]["max_amb"] // 3)
            for _ in range(seed_n):
                self._spawn_ambient_item(preseed=True)

        if self.alpha_stage and self.corner_frame_enabled and not self.self_test:
            self.alpha_stage.set_corner_frame(True)
        if self.alpha_stage and self.audio_horizon_enabled and not self.self_test:
            self.alpha_stage.horizon.set_enabled(True)
        if self.alpha_stage and self.desktop_clock_enabled and not self.self_test:
            self.alpha_stage.set_desktop_clock(True)
        if self.alpha_stage and not self.self_test:
            self.alpha_stage.taskbar.set_glass_mode(self.taskbar_glass_mode)
            self.alpha_stage.taskbar.set_rim_enabled(self.taskbar_rim_enabled)
            self.alpha_stage.taskbar.set_telemetry_enabled(self.taskbar_telemetry_enabled)
        if self.weather_clock_enabled and HAS_ALPHA and not self.self_test:
            self._trigger_weather_refresh()
        if self.ambient_audio_enabled and not self.self_test:
            self._sync_ambient_audio()

        if self.self_test:
            self._schedule_self_test()

        self.root.after(16, self._tick)

    def _raise_topmost(self):
        self.user32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

    def _ensure_visible(self):
        if not self.overlay_visible:
            self.user32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)
            self._raise_topmost()
            self.overlay_visible = True

    def _ensure_hidden(self):
        if self.overlay_visible:
            self.user32.ShowWindow(self.hwnd, SW_HIDE)
            self.overlay_visible = False

    def _get_cursor_local(self) -> tuple[int, int]:
        self.user32.GetCursorPos(ctypes.byref(self.pt))
        return self.pt.x - self.vx, self.pt.y - self.vy

    def _key_down(self, vk: int) -> bool:
        return bool(self.user32.GetAsyncKeyState(vk) & 0x8000)

    def _show_toast(self, text: str, fg: str, duration: float = 1.4):
        self._ensure_visible()
        self._clear_toast()
        pw = self.user32.GetSystemMetrics(0)
        x = (pw - self.vx) - 24
        y = (0 - self.vy) + 24
        w = max(360, len(text) * 7 + 28)
        bg_id = self.canvas.create_rectangle(x - w, y, x, y + 32, fill="#101218", outline=self.cfg["toast_border"], width=1)
        txt_id = self.canvas.create_text(x - w / 2, y + 16, text=text, fill=fg, font=("Segoe UI", 9, "bold"))
        self.toast_ids = [bg_id, txt_id]
        self.toast_expire_t = time.perf_counter() + duration

    def _clear_toast(self):
        for cid in self.toast_ids:
            self.canvas.delete(cid)
        self.toast_ids.clear()
        self.toast_expire_t = 0.0

    def _clear_hold_seal(self):
        for cid in self.hold_ids:
            self.canvas.delete(cid)
        self.hold_ids.clear()
        self.hold_age = 0.0

    def _clear_ambient(self):
        for a in self.ambient:
            self.canvas.delete(a.cid)
        self.ambient.clear()

    def _clear_cataclysm(self):
        for cf in self.cataclysm_fx:
            for cid in cf.cids:
                self.canvas.delete(cid)
        self.cataclysm_fx.clear()

    def _clear_all_vfx(self):
        for p in self.particles:
            self.canvas.delete(p.cid)
        self.particles.clear()
        for r in self.rings:
            self.canvas.delete(r.ring_id)
            for rid in r.rune_ids:
                self.canvas.delete(rid)
        self.rings.clear()
        for s in self.slashes:
            self.canvas.delete(s.cid)
        self.slashes.clear()
        for ev in self.events:
            for cid in ev.cids:
                self.canvas.delete(cid)
        self.events.clear()
        self._clear_hold_seal()
        self._clear_ambient()
        self._clear_cataclysm()

    def _persist_prefs(self):
        if self.self_test:
            return
        save_vfx_prefs({
            "intensity": self.intensity,
            "events_auto": self.events_auto_enabled,
            "event_sound": self.event_sound_enabled,
            "shake": self.shake_enabled,
            "autopause": self.autopause_enabled,
            "vol_hud": self.vol_hud_enabled,
            "brightness_hud": self.brightness_hud_enabled,
            "scroll_vfx": self.scroll_vfx_enabled,
            "circle_vortex": self.circle_vortex_enabled,
            "ritual_stage": self.ritual_stage,
            "taskbar_glass": self.taskbar_glass_mode,
            "taskbar_rim": self.taskbar_rim_enabled,
            "taskbar_telemetry": self.taskbar_telemetry_enabled,
            "action_banners": self.action_banners_enabled,
            "corner_frame": self.corner_frame_enabled,
            "ambient_audio": self.ambient_audio_enabled,
            "media_hud": self.media_hud_enabled,
            "battery_hud": self.battery_hud_enabled,
            "audio_horizon": self.audio_horizon_enabled,
            "desktop_clock": self.desktop_clock_enabled,
            "study_mode": self.study_mode_enabled,
            "key_foley": self.key_foley_enabled,
            "micro_echoes": self.micro_echoes_enabled,
            "mute_all_audio": self.mute_all_audio,
            "unlock_greeting": self.unlock_greeting_enabled,
            "weather_clock": self.weather_clock_enabled,
            "daily_rhythm": self.daily_rhythm_enabled,
            "hourly_chime": self.hourly_chime_enabled,
            "ritual_audio": self.ritual_audio_enabled,
        })

    def _trigger_weather_refresh(self):
        self.last_weather_fetch_t = time.perf_counter()
        def _bg():
            w_str, _cond = ao.fetch_live_weather()
            if w_str:
                self.weather_str = w_str
        threading.Thread(target=_bg, daemon=True).start()

    def _sync_ambient_audio(self):
        """Start or cleanly stop the optional quiet looping ambient soundscape."""
        if self.self_test:
            return
        should_play = self.ambient_audio_enabled and not self.mute_all_audio and not self.paused and not self.fullscreen_paused
        if should_play and not self.ambient_audio_playing:
            wav = WORLDS_DIR / self.theme / "sounds" / "ambient_loop.wav"
            if wav.exists():
                try:
                    winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP | winsound.SND_NODEFAULT)
                    self.ambient_audio_playing = True
                except Exception:
                    pass
        elif not should_play and self.ambient_audio_playing:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
            self.ambient_audio_playing = False

    def _play_event_sound(self):
        if self.self_test or self.mute_all_audio or not self.event_sound_enabled or self.ambient_audio_playing:
            return
        wav = WORLDS_DIR / self.theme / "sounds" / "notify.wav"
        if wav.exists():
            try:
                winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            except Exception:
                pass

    def _get_tray_state(self) -> dict:
        flore = ao.WORLD_FOCUS_LORE.get(self.theme, ("Focus Rest Timer",))[0] if HAS_ALPHA else "Focus Rest Timer"
        rem_min = max(0, int(math.ceil((self.focus_end_t - time.perf_counter()) / 60.0))) if self.focus_end_t > 0 else 0
        return {
            "theme": self.theme,
            "paused": self.paused,
            "fullscreen_paused": self.fullscreen_paused,
            "cursor_vfx": self.cursor_vfx_enabled,
            "ambient": self.ambient_enabled,
            "ambient_label": self.cfg["ambient_label"],
            "intensity": self.intensity,
            "events_auto": self.events_auto_enabled,
            "event_sound": self.event_sound_enabled,
            "vol_hud": self.vol_hud_enabled,
            "brightness_hud": self.brightness_hud_enabled,
            "scroll_vfx": self.scroll_vfx_enabled,
            "circle_vortex": self.circle_vortex_enabled,
            "ritual_stage": self.ritual_stage,
            "taskbar_glass": self.taskbar_glass_mode,
            "taskbar_rim": self.taskbar_rim_enabled,
            "taskbar_telemetry": self.taskbar_telemetry_enabled,
            "media_hud": self.media_hud_enabled,
            "battery_hud": self.battery_hud_enabled,
            "audio_horizon": self.audio_horizon_enabled,
            "desktop_clock": self.desktop_clock_enabled,
            "study_mode": self.study_mode_enabled,
            "key_foley": self.key_foley_enabled,
            "micro_echoes": self.micro_echoes_enabled,
            "mute_all_audio": self.mute_all_audio,
            "unlock_greeting": self.unlock_greeting_enabled,
            "weather_clock": self.weather_clock_enabled,
            "daily_rhythm": self.daily_rhythm_enabled,
            "hourly_chime": self.hourly_chime_enabled,
            "ritual_audio": self.ritual_audio_enabled,
            "action_banners": self.action_banners_enabled,
            "corner_frame": self.corner_frame_enabled,
            "ambient_audio": self.ambient_audio_enabled,
            "focus_menu_label": flore,
            "focus_rem_min": rem_min,
            "idle": self.idle_aura_enabled,
            "keys": self.kb_sparks_enabled,
            "shake": self.shake_enabled,
            "autopause": self.autopause_enabled,
        }

    def _start_focus_timer(self, minutes: int):
        if self.focus_prev_intensity is None:
            self.focus_prev_intensity = self.intensity
        self.focus_end_t = time.perf_counter() + minutes * 60.0
        # Soften ambient to Whisper during deep focus so you stay in flow!
        self.intensity = "whisper"
        if self.alpha_stage:
            fl = ao.WORLD_FOCUS_LORE.get(self.theme, ao.WORLD_FOCUS_LORE["eldenring"])
            self.alpha_stage.show_lore_banner(fl[1], f"{fl[2]}  ·  {minutes} MIN", hold=2.0)
        self._play_focus_chime()

    def _cancel_focus_timer(self):
        self.focus_end_t = 0.0
        if self.focus_prev_intensity:
            self.intensity = self.focus_prev_intensity
            self.focus_prev_intensity = None
        self._show_toast(f"{self.cfg['label']} · FOCUS TIMER CANCELLED", self.cfg["toast_fg"], 1.3)

    def _play_focus_chime(self):
        if self.self_test or self.mute_all_audio or self.ambient_audio_playing:
            return
        wav = WORLDS_DIR / self.theme / "sounds" / "notify.wav"
        if wav.exists():
            try:
                winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            except Exception:
                pass

    def _open_world_wheel(self):
        pyw = str(Path(sys.executable).with_name("pythonw.exe"))
        args = [pyw, str(ENGINE_DIR / "world_wheel.pyw"), "--active", self.theme]
        if self.cursor_vfx_enabled:
            args.append("--relaunch-vfx")
        if self.ambient_enabled:
            args.append("--relaunch-ambient")
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(args, cwd=str(ROOT_DIR), creationflags=flags)

    def _quick_switch_world(self, target_world: str):
        if target_world == self.theme:
            return
        pyw = str(Path(sys.executable).with_name("pythonw.exe"))
        args = [pyw, str(ENGINE_DIR / "switch_world_silent.pyw"), "--world", target_world, "--portal"]
        if self.cursor_vfx_enabled:
            args.append("--vfx")
        if self.ambient_enabled:
            args.append("--ambient")
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(args, cwd=str(ROOT_DIR), creationflags=flags)

    def _toggle_cursor_vfx(self):
        self.cursor_vfx_enabled = not self.cursor_vfx_enabled
        if self.cursor_vfx_enabled:
            if not self.self_test and self.swapper is None:
                self.swapper = LiveClickCursorSwapper(self.user32, self.theme)
            self.last_mx, self.last_my = self._get_cursor_local()
            self._show_toast(f"{self.cfg['label']} · CURSOR VFX ON  (Ctrl+Alt+C)", self.cfg["toast_fg"], 1.3)
        else:
            if self.swapper:
                self.swapper.set_pressed(False)
            self._clear_hold_seal()
            for p in self.particles:
                self.canvas.delete(p.cid)
            self.particles.clear()
            for s in self.slashes:
                self.canvas.delete(s.cid)
            self.slashes.clear()
            self._show_toast(f"{self.cfg['label']} · CURSOR VFX OFF  (Ctrl+Alt+C)", self.cfg["toast_fg"], 1.3)

    def _cycle_intensity(self):
        idx = (INTENSITY_LEVELS.index(self.intensity) + 1) % len(INTENSITY_LEVELS)
        self.intensity = INTENSITY_LEVELS[idx]
        max_amb = INTENSITY_CFG[self.intensity]["max_amb"]
        while len(self.ambient) > max_amb:
            old = self.ambient.pop(0)
            self.canvas.delete(old.cid)
        if self.ambient_enabled and self.intensity == "storm":
            for _ in range(6):
                self._spawn_ambient_item(preseed=True)
        self._persist_prefs()
        self._show_toast(f"{self.cfg['label']} · INTENSITY: {self.intensity.upper()}", self.cfg["toast_fg"], 1.3)

    def _toggle_events_auto(self):
        self.events_auto_enabled = not self.events_auto_enabled
        if self.events_auto_enabled:
            self.next_event_t = time.perf_counter() + random.uniform(16.0, 30.0)
        self._persist_prefs()
        st = "ON" if self.events_auto_enabled else "OFF"
        self._show_toast(f"{self.cfg['label']} · AUTO WORLD EVENTS {st}  (Ctrl+Alt+E)", self.cfg["toast_fg"], 1.3)

    def _handle_tray_cmd(self, cmd: int):
        if cmd == CMD_PAUSE:
            self._toggle_pause()
        elif cmd == CMD_CURSOR_VFX:
            self._toggle_cursor_vfx()
        elif cmd == CMD_AMBIENT:
            self._toggle_ambient()
        elif cmd == CMD_INTENSITY:
            self._cycle_intensity()
        elif cmd == CMD_EVENTS_TOGGLE:
            self._toggle_events_auto()
        elif cmd == CMD_EVENT_SOUND:
            self.event_sound_enabled = not self.event_sound_enabled
            self._persist_prefs()
            st = "ON" if self.event_sound_enabled else "OFF"
            self._show_toast(f"{self.cfg['label']} · EVENT SOUND CUES {st}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_EVENT:
            if not self.paused:
                self._trigger_world_event()
        elif cmd == CMD_IDLE:
            self.idle_aura_enabled = not self.idle_aura_enabled
            self._show_toast(f"{self.cfg['label']} · IDLE AURA {'ON' if self.idle_aura_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_KEYS:
            self.kb_sparks_enabled = not self.kb_sparks_enabled
            self._show_toast(f"{self.cfg['label']} · KEY SPARKS {'ON' if self.kb_sparks_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_SHAKE:
            self.shake_enabled = not self.shake_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · SHAKE-TO-AWAKEN {'ON' if self.shake_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_AUTOPAUSE:
            self.autopause_enabled = not self.autopause_enabled
            if not self.autopause_enabled:
                self.fullscreen_paused = False
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · FULLSCREEN AUTO-PAUSE {'ON' if self.autopause_enabled else 'OFF'}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_VOL_HUD:
            self.vol_hud_enabled = not self.vol_hud_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · VOLUME BAR HUD {'ON' if self.vol_hud_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_BRIGHTNESS_HUD:
            self.brightness_hud_enabled = not self.brightness_hud_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · BRIGHTNESS BAR HUD {'ON' if self.brightness_hud_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_SCROLL_VFX:
            self.scroll_vfx_enabled = not self.scroll_vfx_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · LORE SCROLL VFX {'ON' if self.scroll_vfx_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_CIRCLE_VORTEX:
            self.circle_vortex_enabled = not self.circle_vortex_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · FORBIDDEN RITUAL GESTURE {'ON' if self.circle_vortex_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_INVOKE_RITUAL:
            if not self.paused and not self.fullscreen_paused:
                mx, my = self._get_cursor_local()
                self._invoke_forbidden_ritual(mx, my)
        elif cmd == CMD_RITUAL_AUDIO:
            self.ritual_audio_enabled = not self.ritual_audio_enabled
            if not self.ritual_audio_enabled:
                self._stop_cataclysm_audio()
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · RITUAL & CRISIS AUDIO {'ON' if self.ritual_audio_enabled else 'OFF'}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_TASKBAR_GLASS:
            modes = ("off", "dynamic", "acrylic", "clear")
            nxt = modes[(modes.index(self.taskbar_glass_mode) + 1) % len(modes)] if self.taskbar_glass_mode in modes else "dynamic"
            self.taskbar_glass_mode = nxt
            if self.alpha_stage:
                self.alpha_stage.taskbar.set_glass_mode(nxt)
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · TASKBAR GLASS: {nxt.upper()}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_TASKBAR_RIM:
            self.taskbar_rim_enabled = not self.taskbar_rim_enabled
            if self.alpha_stage:
                self.alpha_stage.taskbar.set_rim_enabled(self.taskbar_rim_enabled)
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · TASKBAR WORLD RIM {'ON' if self.taskbar_rim_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_TASKBAR_TELEMETRY:
            self.taskbar_telemetry_enabled = not self.taskbar_telemetry_enabled
            if self.alpha_stage:
                self.alpha_stage.taskbar.set_telemetry_enabled(self.taskbar_telemetry_enabled)
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · TASKBAR TELEMETRY {'ON' if self.taskbar_telemetry_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd in (CMD_SCROLL_UP, CMD_SCROLL_DOWN):
            if self.scroll_vfx_enabled and self.cursor_vfx_enabled and not self.paused and not self.fullscreen_paused and not self.in_study_app:
                mx, my = self._get_cursor_local()
                self._spawn_scroll_vfx(mx, my, up=(cmd == CMD_SCROLL_UP))
        elif cmd == CMD_ACTION_BANNERS:
            self.action_banners_enabled = not self.action_banners_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · ACTION LORE BANNERS {'ON' if self.action_banners_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_CORNER_FRAME:
            self.corner_frame_enabled = not self.corner_frame_enabled
            if self.alpha_stage:
                self.alpha_stage.set_corner_frame(self.corner_frame_enabled and not self.paused and not self.fullscreen_paused)
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · CORNER FRAME {'ON' if self.corner_frame_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_AMBIENT_AUDIO:
            self.ambient_audio_enabled = not self.ambient_audio_enabled
            self._sync_ambient_audio()
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · AMBIENT SOUNDSCAPE {'ON' if self.ambient_audio_enabled else 'OFF'}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_MEDIA_HUD:
            self.media_hud_enabled = not self.media_hud_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · NOW-PLAYING CARD {'ON' if self.media_hud_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_BATTERY_HUD:
            self.battery_hud_enabled = not self.battery_hud_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · BATTERY LORE ALERTS {'ON' if self.battery_hud_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_AUDIO_HORIZON:
            self.audio_horizon_enabled = not self.audio_horizon_enabled
            if self.alpha_stage:
                self.alpha_stage.horizon.set_enabled(self.audio_horizon_enabled and not self.paused and not self.fullscreen_paused)
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · LIVING AUDIO HORIZON {'ON' if self.audio_horizon_enabled else 'OFF'}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_DESKTOP_CLOCK:
            self.desktop_clock_enabled = not self.desktop_clock_enabled
            if self.alpha_stage:
                self.alpha_stage.set_desktop_clock(self.desktop_clock_enabled)
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · DESKTOP CLOCK & QUOTE {'ON' if self.desktop_clock_enabled else 'OFF'}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_STUDY_MODE:
            self.study_mode_enabled = not self.study_mode_enabled
            if not self.study_mode_enabled:
                self.in_study_app = False
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · STUDY SANCTUARY AUTO-CALM {'ON' if self.study_mode_enabled else 'OFF'}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_KEY_FOLEY:
            self.key_foley_enabled = not self.key_foley_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · KEYSTROKE FOLEY {'ON' if self.key_foley_enabled else 'OFF'}", self.cfg["toast_fg"], 1.2)
        elif cmd == CMD_MICRO_ECHOES:
            self.micro_echoes_enabled = not self.micro_echoes_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · COPY & SCREENSHOT ECHOES {'ON' if self.micro_echoes_enabled else 'OFF'}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_MUTE_ALL_AUDIO:
            self.mute_all_audio = not self.mute_all_audio
            if self.mute_all_audio:
                self._stop_cataclysm_audio()
            self._sync_ambient_audio()
            self._persist_prefs()
            st = "MUTED" if self.mute_all_audio else "UNMUTED"
            self._show_toast(f"{self.cfg['label']} · ALL VFX SOUNDS {st}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_UNLOCK_GREETING:
            self.unlock_greeting_enabled = not self.unlock_greeting_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · UNLOCK GREETING {'ON' if self.unlock_greeting_enabled else 'OFF'}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_WEATHER_CLOCK:
            self.weather_clock_enabled = not self.weather_clock_enabled
            if self.weather_clock_enabled and HAS_ALPHA:
                self._trigger_weather_refresh()
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · LIVE WEATHER ON CLOCK {'ON' if self.weather_clock_enabled else 'OFF'}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_DAILY_RHYTHM:
            self.daily_rhythm_enabled = not self.daily_rhythm_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · DAILY RHYTHM MOMENTS {'ON' if self.daily_rhythm_enabled else 'OFF'}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_HOURLY_CHIME:
            self.hourly_chime_enabled = not self.hourly_chime_enabled
            self._persist_prefs()
            self._show_toast(f"{self.cfg['label']} · TOP-OF-HOUR CHIME {'ON' if self.hourly_chime_enabled else 'OFF'}", self.cfg["toast_fg"], 1.3)
        elif cmd == CMD_SESSION_UNLOCK:
            now = time.perf_counter()
            if self.unlock_greeting_enabled and self.alpha_stage and not self.paused and (now - self.last_unlock_banner_t) >= 15.0:
                self.last_unlock_banner_t = now
                def _show_welcome():
                    if not self.running or self.paused or not self.alpha_stage:
                        return
                    ul = ao.WORLD_UNLOCK_LORE.get(self.theme, ("WELCOME BACK", "SESSION RESTORED"))
                    self.alpha_stage.show_lore_banner(ul[0], ul[1], hold=2.1)
                self.root.after(650, _show_welcome)
                if self.weather_clock_enabled and HAS_ALPHA:
                    self._trigger_weather_refresh()
        elif cmd == CMD_WORLD_WHEEL:
            self._open_world_wheel()
        elif cmd == CMD_FOCUS_25:
            self._start_focus_timer(25)
        elif cmd == CMD_FOCUS_50:
            self._start_focus_timer(50)
        elif cmd == CMD_FOCUS_5:
            self._start_focus_timer(5)
        elif cmd == CMD_FOCUS_CANCEL:
            self._cancel_focus_timer()
        elif CMD_SWITCH_BASE <= cmd < CMD_SWITCH_BASE + len(WORLD_IDS):
            self._quick_switch_world(WORLD_IDS[cmd - CMD_SWITCH_BASE])
        elif cmd == CMD_USB_ARRIVED:
            now = time.perf_counter()
            if self.action_banners_enabled and self.alpha_stage and not self.paused and not self.fullscreen_paused and (now - self.last_usb_banner_t) >= 3.0:
                self.last_usb_banner_t = now
                st = ao.WORLD_UI_STYLES.get(self.theme, ao.WORLD_UI_STYLES["berserk"])
                self.alpha_stage.show_lore_banner(st["usb_title"], st["usb_sub"], hold=1.6)
        elif cmd in (CMD_VOL_UP, CMD_VOL_DOWN, CMD_VOL_MUTE):
            if self.vol_hud_enabled and self.alpha_stage and not self.paused and not self.fullscreen_paused:
                if cmd == CMD_VOL_UP:
                    pct, mut = ao.adjust_system_volume(+2)
                elif cmd == CMD_VOL_DOWN:
                    pct, mut = ao.adjust_system_volume(-2)
                else:
                    pct, mut = ao.toggle_system_mute()
                self.last_vol_state = (pct, mut)
                self.alpha_stage.show_volume_hud(pct, mut)
        elif cmd == CMD_SWITCHER:
            pyw = str(Path(sys.executable).with_name("pythonw.exe"))
            subprocess.Popen([pyw, str(ENGINE_DIR / "world_switcher_gui.pyw")], cwd=str(ROOT_DIR))
        elif cmd == CMD_QUIT:
            self._clean_exit()

    def _toggle_pause(self):
        self.paused = not self.paused
        if self.paused:
            if self.swapper:
                self.swapper.set_pressed(False)
            self._clear_all_vfx()
            if self.alpha_stage:
                self.alpha_stage.clear_transient()
                self.alpha_stage.crisis.cancel()
                self.alpha_stage.aftermath.cancel()
                self.alpha_stage.set_corners_hidden(True)
                self.alpha_stage.horizon.set_paused(True)
                self.alpha_stage.taskbar.set_paused(True)
            self._end_cataclysm_all()
            self._sync_ambient_audio()
            self._show_toast(f"{self.cfg['label']} · PAUSED  (Ctrl+Alt+S)", "#FF5E6C", 1.3)
        else:
            self.last_mx, self.last_my = self._get_cursor_local()
            if self.alpha_stage:
                if self.corner_frame_enabled:
                    self.alpha_stage.set_corners_hidden(False)
                self.alpha_stage.horizon.set_paused(False)
                self.alpha_stage.taskbar.set_paused(False)
            self._sync_ambient_audio()
            self._show_toast(f"{self.cfg['label']} · RESUMED", self.cfg["toast_fg"], 1.1)

    def _toggle_ambient(self):
        self.ambient_enabled = not self.ambient_enabled
        if not self.ambient_enabled:
            self._clear_ambient()
            self._show_toast("AMBIENT PARTICLES · OFF  (Ctrl+Alt+A)", self.cfg["toast_fg"], 1.2)
        else:
            for _ in range(8):
                self._spawn_ambient_item(preseed=True)
            self.next_event_t = time.perf_counter() + random.uniform(14.0, 26.0)
            self._show_toast(f"AMBIENT · {self.cfg['ambient_label']}  (Ctrl+Alt+A)", self.cfg["toast_fg"], 1.5)

    # --- RARE CINEMATIC WORLD EVENTS (TRUE 32-BIT PER-PIXEL ALPHA PAINTED ARTWORK!) ---
    def _trigger_world_event(self):
        self._play_event_sound()
        if self.alpha_stage:
            self.alpha_stage.trigger_sprite_event()
            if self.theme == "winter":
                self.wind_gust_until = time.perf_counter() + 2.8
            return
        # Fallback if alpha compositor unavailable
        self._ensure_visible()
        self._raise_topmost()

    # --- SHAKE-TO-AWAKEN GESTURE (Strict Horizontal Back-and-Forth — ZERO collision with curves/circles!) ---
    def _check_mouse_shake(self, mx: int, my: int, now: float):
        if self._key_down(VK_MENU):
            self.shake_dir = 0
            self.shake_flips.clear()
            return
        dx = mx - self.shake_anchor_x
        dy = my - self.shake_anchor_y
        if abs(dx) >= 24:
            # Reject curved arcs/circles where vertical travel is large relative to horizontal!
            if abs(dy) > abs(dx) * 0.48:
                self.shake_anchor_x, self.shake_anchor_y = mx, my
                self.shake_dir = 0
                return
            d = 1 if dx > 0 else -1
            self.shake_anchor_x, self.shake_anchor_y = mx, my
            if self.shake_dir != 0 and d != self.shake_dir:
                self.shake_flips.append(now)
                self.shake_flips = [t for t in self.shake_flips if (now - t) <= 0.45]
                if len(self.shake_flips) >= 4 and (now - self.last_shake_t) >= 2.2:
                    self.shake_flips.clear()
                    self.inf_pts.clear()
                    self.last_shake_t = now
                    self._trigger_shake_surge(mx, my)
            self.shake_dir = d

    def _trigger_shake_surge(self, mx: int, my: int):
        self._ensure_visible()
        self._raise_topmost()
        self._play_event_sound()
        cx, cy = float(mx), float(my)

        if self.theme == "berserk":
            # Blazing Brand of Sacrifice flare + Eclipse corona right at cursor
            s = 32.0
            cids = [
                self.canvas.create_oval(cx - 56, cy - 56, cx + 56, cy + 56, outline="#FF384B", width=3),
                self.canvas.create_line(cx, cy - s * 1.5, cx, cy + s * 1.5, fill="#FF3044", width=3),
                self.canvas.create_line(cx - s * 0.65, cy - s * 1.25, cx, cy - s * 0.55, fill="#FF3044", width=3),
                self.canvas.create_line(cx + s * 0.65, cy - s * 1.25, cx, cy - s * 0.55, fill="#FF3044", width=3),
                self.canvas.create_polygon(cx, cy - s * 0.88, cx + s * 0.72, cy - s * 0.14, cx, cy + s * 0.38, cx - s * 0.72, cy - s * 0.14, outline="#FF8C94", fill="", width=2),
                self.canvas.create_polygon(cx, cy + s * 0.24, cx + s * 0.58, cy + s * 0.84, cx, cy + s * 1.44, cx - s * 0.58, cy + s * 0.84, outline="#FF8C94", fill="", width=2),
            ]
            self.events.append(WorldEventEffect("shake_fade", cids, cx, cy, life=0.95))
            rid = self.canvas.create_oval(cx - 10, cy - 10, cx + 10, cy + 10, outline="#FF3044", width=3)
            self.rings.append(ShockRing(rid, [], cx, cy, max_r=95.0, life=0.55, ramp=self.cfg["ring_ramp"]))

        elif self.theme == "winter":
            # Spinning 6-arm snow crystal vortex around cursor
            r = 44.0
            cids = []
            for k in range(6):
                a = math.radians(k * 60)
                cids.append(self.canvas.create_line(cx, cy, cx + math.cos(a) * r, cy + math.sin(a) * r, fill="#FFFFFF", width=2))
            hpts = []
            for k in range(6):
                a = math.radians(k * 60)
                hpts.extend((cx + math.cos(a) * (r * 0.55), cy + math.sin(a) * (r * 0.55)))
            cids.append(self.canvas.create_polygon(*hpts, outline="#6ECBFF", fill="", width=2))
            self.events.append(WorldEventEffect("shake_spin_hex", cids, cx, cy, life=0.95, extra={"r": r}))
            rid = self.canvas.create_oval(cx - 10, cy - 10, cx + 10, cy + 10, outline="#FFFFFF", width=3)
            self.rings.append(ShockRing(rid, [], cx, cy, max_r=92.0, life=0.55, ramp=self.cfg["ring_ramp"]))

        elif self.theme == "doom":
            # Counter-rotating emerald-steel arcane shield
            r1, r2 = 52.0, 34.0
            p1, p2 = [], []
            for k in range(8):
                a1, a2 = math.radians(k * 45), math.radians(22.5 + k * 45)
                p1.extend((cx + math.cos(a1) * r1, cy + math.sin(a1) * r1))
                p2.extend((cx + math.cos(a2) * r2, cy + math.sin(a2) * r2))
            cids = [
                self.canvas.create_polygon(*p1, outline="#2ECC71", fill="", width=3),
                self.canvas.create_polygon(*p2, outline="#B8C2BC", fill="", width=2),
            ]
            self.events.append(WorldEventEffect("shake_spin_oct", cids, cx, cy, life=1.0, extra={"r1": r1, "r2": r2}))

        elif self.theme == "daredevil":
            # Upgraded 360° Hell's Kitchen Infrared Radar Sweep: rotating sonar beam + topographic contour rings + rooftop blips!
            r_out = 96.0
            cids = [
                self.canvas.create_oval(cx - r_out, cy - r_out * 0.72, cx + r_out, cy + r_out * 0.72, outline="#C81D25", width=2),
                self.canvas.create_oval(cx - r_out * 0.62, cy - r_out * 0.44, cx + r_out * 0.62, cy + r_out * 0.44, outline="#FF5A5F", width=1.5),
                self.canvas.create_oval(cx - r_out * 0.28, cy - r_out * 0.20, cx + r_out * 0.28, cy + r_out * 0.20, outline="#FF8A8E", width=1.5),
                self.canvas.create_line(cx, cy, cx + r_out, cy, fill="#FF5A5F", width=3),
                self.canvas.create_line(cx, cy, cx + r_out * 0.85, cy - 18, fill="#C81D25", width=1.5),
            ]
            # 6 topographic infrared echo blips scattered around radar contour
            blips = []
            for k in range(6):
                ba = k * (math.tau / 6.0) + random.uniform(-0.25, 0.25)
                bd = random.uniform(34.0, r_out * 0.86)
                bx, by = cx + math.cos(ba) * bd, cy + math.sin(ba) * bd * 0.72
                blips.append((bx, by, ba))
                cids.append(self.canvas.create_oval(bx - 3, by - 3, bx + 3, by + 3, fill="#FF5A5F", outline="#FFFFFF", width=1))
            self.events.append(WorldEventEffect("dd_radar_sweep", cids, cx, cy, life=1.05, extra={"r": r_out, "blips": blips}))
            rid = self.canvas.create_oval(cx - 8, cy - 8, cx + 8, cy + 8, outline="#FF5A5F", width=2)
            self.rings.append(ShockRing(rid, [], cx, cy, max_r=126.0, life=0.65, ramp=self.cfg["ring_ramp"]))

        elif self.theme == "tva":
            # Mini glowing golden-amber TVA Time Door frame around cursor
            w, h = 36.0, 56.0
            cids = [
                self.canvas.create_rectangle(cx - w, cy - h, cx + w, cy + h, outline="#F4C95D", width=4),
                self.canvas.create_rectangle(cx - w + 6, cy - h + 6, cx + w - 6, cy + h - 6, outline="#D48B28", width=2),
                self.canvas.create_line(cx - w - 18, cy, cx + w + 18, cy, fill="#FAF0D7", width=2),
            ]
            self.events.append(WorldEventEffect("shake_fade", cids, cx, cy, life=0.95))

        elif self.theme == "onepiece":
            # Gear 5 Conqueror's Haki lightning burst around cursor
            cids = []
            for k in range(4):
                ang = k * (math.pi / 2.0) + random.uniform(-0.25, 0.25)
                pts = [cx, cy]
                for step in (26, 52, 82):
                    jag = random.uniform(-16, 16)
                    px = cx + math.cos(ang) * step - math.sin(ang) * jag
                    py = cy + math.sin(ang) * step + math.cos(ang) * jag
                    pts.extend((px, py))
                col = "#9B5DE5" if k % 2 == 0 else "#F5B700"
                cids.append(self.canvas.create_line(*pts, fill=col, width=4, joinstyle=tk.MITER))
                cids.append(self.canvas.create_line(*pts, fill="#FFFFFF", width=1.5, joinstyle=tk.MITER))
            self.events.append(WorldEventEffect("haki_bolt", cids, cx, cy, life=0.55))
            rid = self.canvas.create_oval(cx - 10, cy - 10, cx + 10, cy + 10, outline="#F5B700", width=3)
            self.rings.append(ShockRing(rid, [], cx, cy, max_r=96.0, life=0.52, ramp=self.cfg["ring_ramp"]))

        elif self.theme == "inscryption":
            # 3 fanned spectral etched-bone beast cards flashing around cursor
            cids = []
            for ox, oy, col in ((-34, 8, "#D8CCB8"), (0, -8, "#B4E6BF"), (34, 8, "#6B9E78")):
                cids.append(self.canvas.create_rectangle(cx + ox - 16, cy + oy - 24, cx + ox + 16, cy + oy + 24, outline=col, fill="#151412", width=2))
                cids.append(self.canvas.create_oval(cx + ox - 5, cy + oy - 5, cx + ox + 5, cy + oy + 5, outline="#6B9E78", width=2))
            self.events.append(WorldEventEffect("shake_fade", cids, cx, cy, life=0.95))

        elif self.theme == "sekiro":
            # Katana Deflect Golden X-Slash + Sakura Petal Whirlwind!
            cids = [
                self.canvas.create_line(cx - 54, cy - 42, cx + 54, cy + 42, fill="#FFE49E", width=4),
                self.canvas.create_line(cx + 54, cy - 42, cx - 54, cy + 42, fill="#E0463A", width=4),
                self.canvas.create_oval(cx - 34, cy - 34, cx + 34, cy + 34, outline="#F4B8C4", width=2),
            ]
            self.events.append(WorldEventEffect("shake_fade", cids, cx, cy, life=0.80))
            rid = self.canvas.create_oval(cx - 10, cy - 10, cx + 10, cy + 10, outline="#FFE49E", width=3)
            self.rings.append(ShockRing(rid, [], cx, cy, max_r=96.0, life=0.52, ramp=self.cfg["ring_ramp"]))

        elif self.theme == "eldenring":
            # Celestial Elden Ring Great Rune + Starlight Mint Guidance Surge!
            cids = [
                self.canvas.create_oval(cx - 42, cy - 50, cx + 42, cy + 34, outline="#E8C97A", width=3),
                self.canvas.create_oval(cx - 32, cy - 26, cx + 32, cy + 46, outline="#7FD8BE", width=2),
                self.canvas.create_line(cx, cy - 64, cx, cy + 64, fill="#FFF4CC", width=3),
            ]
            self.events.append(WorldEventEffect("shake_fade", cids, cx, cy, life=0.95))
            rid = self.canvas.create_oval(cx - 10, cy - 10, cx + 10, cy + 10, outline="#7FD8BE", width=3)
            self.rings.append(ShockRing(rid, [], cx, cy, max_r=102.0, life=0.56, ramp=self.cfg["ring_ramp"]))

        # Radial burst of 14 signature particles for every world
        for i in range(14):
            ang = (i / 14.0) * math.tau + random.uniform(-0.15, 0.15)
            spd = random.uniform(68.0, 142.0)
            self._spawn_particle(
                cx + math.cos(ang) * 8.0, cy + math.sin(ang) * 8.0,
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.uniform(3.0, 5.2), random.uniform(0.45, 0.78),
                secondary=(i % 2 == 0),
            )

    # --- LORE-ACCURATE DIRECTIONAL SCROLL-WHEEL VFX (Completely distinct from normal move trails!) ---
    def _spawn_scroll_vfx(self, mx: int, my: int, up: bool):
        self._ensure_visible()
        self._raise_topmost()
        cx, cy = float(mx), float(my)
        sgn = 1.0 if up else -1.0  # Wake trails opposite the scroll motion!
        cids = []

        if self.theme == "berserk":
            # Dragonslayer steel cleave arc + heavy crimson iron sparks
            ox = random.uniform(-16, 16)
            pts = [cx + ox - 12, cy - sgn * 8, cx + ox, cy + sgn * 10, cx + ox + 12, cy + sgn * 24]
            cids.append(self.canvas.create_line(*pts, fill="#E6ECF2", width=2.5, smooth=True))
            cids.append(self.canvas.create_line(cx + ox - 8, cy, cx + ox + 8, cy + sgn * 18, fill="#FF384B", width=1.8))
            self.events.append(WorldEventEffect("scroll_fade", cids, cx, cy, life=0.34, extra={"vy": sgn * 72.0}))
            for _ in range(3):
                self._spawn_particle(cx + random.uniform(-12, 12), cy, random.uniform(-28, 28), sgn * random.uniform(55, 110), random.uniform(2.0, 3.4), 0.36, secondary=(random.random() < 0.5))

        elif self.theme == "winter":
            # Tiny 6-point glacial crystal snowflake + curling aurora-cyan draft ribbon
            r = random.uniform(7.0, 10.5)
            ox = random.uniform(-14, 14)
            for k in range(3):
                a = k * (math.pi / 3.0)
                cids.append(self.canvas.create_line(cx + ox - math.cos(a) * r, cy - math.sin(a) * r, cx + ox + math.cos(a) * r, cy + math.sin(a) * r, fill="#8CF6FA", width=1.5))
            cids.append(self.canvas.create_line(cx + ox - 10, cy, cx + ox + 4, cy + sgn * 14, cx + ox - 6, cy + sgn * 28, fill="#FFFFFF", width=1.3, smooth=True))
            self.events.append(WorldEventEffect("scroll_fade", cids, cx, cy, life=0.44, extra={"vy": sgn * 58.0}))

        elif self.theme == "doom":
            # Stepping miniature Latverian octagonal emerald rune tablet
            r = 10.0
            ox = random.uniform(-16, 16)
            pts = []
            for k in range(8):
                a = k * (math.pi / 4.0) + math.pi / 8.0
                pts.extend((cx + ox + math.cos(a) * r, cy + math.sin(a) * r))
            cids.append(self.canvas.create_polygon(*pts, outline="#2ECC71", fill="", width=1.8))
            cids.append(self.canvas.create_line(cx + ox - 6, cy + sgn * 13, cx + ox + 6, cy + sgn * 13, fill="#B8C2BC", width=1.5))
            self.events.append(WorldEventEffect("scroll_fade", cids, cx, cy, life=0.38, extra={"vy": sgn * 64.0}))

        elif self.theme == "daredevil":
            # Directional half-arc infrared acoustic echo wavelets bouncing off scroll direction!
            start_ang = 200 if up else 20
            for r, col in ((14.0, "#FF5A5F"), (24.0, "#C81D25")):
                cids.append(self.canvas.create_arc(cx - r, cy - r, cx + r, cy + r, start=start_ang, extent=140, style=tk.ARC, outline=col, width=2))
            self.events.append(WorldEventEffect("scroll_fade", cids, cx, cy, life=0.36, extra={"vy": sgn * 52.0}))

        elif self.theme == "tva":
            # Retro golden-amber Sacred Timeline film-sprocket ticks & horizontal branch ruler!
            ox = random.uniform(-18, 18)
            cids.append(self.canvas.create_line(cx + ox - 16, cy, cx + ox + 16, cy, fill="#F4C95D", width=2))
            cids.append(self.canvas.create_rectangle(cx + ox - 14, cy + sgn * 8, cx + ox - 8, cy + sgn * 13, outline="#D48B28", fill="#F4C95D"))
            cids.append(self.canvas.create_rectangle(cx + ox + 8, cy + sgn * 8, cx + ox + 14, cy + sgn * 13, outline="#D48B28", fill="#F4C95D"))
            cids.append(self.canvas.create_line(cx + ox, cy, cx + ox + 9, cy + sgn * 16, fill="#FAF0D7", width=1.5))
            self.events.append(WorldEventEffect("scroll_fade", cids, cx, cy, life=0.40, extra={"vy": sgn * 68.0}))

        elif self.theme == "onepiece":
            # Bouncy Gear 5 ivory cloud poofs + tiny golden-violet Haki curl!
            ox = random.uniform(-16, 16)
            for dx, dy, rad in ((-7, 0, 5.5), (0, -3, 7.0), (7, 0, 5.5)):
                cids.append(self.canvas.create_oval(cx + ox + dx - rad, cy + dy - rad, cx + ox + dx + rad, cy + dy + rad, outline="#F4F1EA", fill="#F4F1EA", width=1))
            cids.append(self.canvas.create_line(cx + ox - 6, cy + sgn * 10, cx + ox + 6, cy + sgn * 18, cx + ox - 4, cy + sgn * 25, fill="#9B5DE5", width=2, smooth=True))
            self.events.append(WorldEventEffect("scroll_fade", cids, cx, cy, life=0.42, extra={"vy": sgn * 62.0}))

        elif self.theme == "inscryption":
            # Riffled miniature aged-bone cabin card flicking out with sage Leshy dust!
            ox = random.uniform(-16, 16)
            tilt = 4.0 if up else -4.0
            pts = [cx + ox - 7 + tilt, cy - 10, cx + ox + 7 + tilt, cy - 10, cx + ox + 7 - tilt, cy + 10, cx + ox - 7 - tilt, cy + 10]
            cids.append(self.canvas.create_polygon(*pts, outline="#EFE6D4", fill="#151412", width=1.8))
            cids.append(self.canvas.create_oval(cx + ox - 2.5, cy - 2.5, cx + ox + 2.5, cy + 2.5, outline="#6B9E78", fill="#6B9E78"))
            self.events.append(WorldEventEffect("scroll_fade", cids, cx, cy, life=0.44, extra={"vy": sgn * 54.0}))

        elif self.theme == "sekiro":
            # Flowing sumi-e crimson-ink calligraphy whip + fluttering pink sakura petal!
            ox = random.uniform(-14, 14)
            cids.append(self.canvas.create_line(cx + ox - 10, cy - sgn * 6, cx + ox + 6, cy + sgn * 10, cx + ox - 4, cy + sgn * 26, fill="#E0463A", width=3, smooth=True))
            cids.append(self.canvas.create_oval(cx + ox + 6, cy + sgn * 6, cx + ox + 15, cy + sgn * 12, fill="#F4B8C4", outline="#FFF0F4"))
            self.events.append(WorldEventEffect("scroll_fade", cids, cx, cy, life=0.42, extra={"vy": sgn * 66.0}))

        elif self.theme == "eldenring":
            # Drifting golden Guidance of Grace filament + Siofra cerulean starlight speck!
            ox = random.uniform(-16, 16)
            cids.append(self.canvas.create_line(cx + ox - 6, cy - sgn * 6, cx + ox + 8, cy + sgn * 12, cx + ox - 2, cy + sgn * 28, fill="#E8C97A", width=2.2, smooth=True))
            cids.append(self.canvas.create_polygon(cx + ox, cy - 4, cx + ox + 4, cy, cx + ox, cy + 4, cx + ox - 4, cy, fill="#7FD8BE", outline="#FFF4CC"))
            self.events.append(WorldEventEffect("scroll_fade", cids, cx, cy, life=0.45, extra={"vy": sgn * 56.0}))

    # --- FORBIDDEN RITUAL GESTURE (ZERO Accidental Triggers: Hold Alt + Circle OR Infinity ∞ Twice!) ---
    def _check_mouse_circle(self, mx: int, my: int, now: float):
        if (now - self.last_circle_t) < 3.6:
            return
        if self.alpha_stage and self.alpha_stage.crisis.is_active():
            return

        # WAY 1: Hold Alt + draw 1 intentional circle (never happens naturally while browsing!)
        if self._key_down(VK_MENU):
            self.alt_circle_pts.append((float(mx), float(my), now))
            self.alt_circle_pts = [p for p in self.alt_circle_pts if p[2] >= now - 0.85]
            if len(self.alt_circle_pts) >= 11:
                xs = [p[0] for p in self.alt_circle_pts]
                ys = [p[1] for p in self.alt_circle_pts]
                cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
                radii = [math.hypot(x - cx, y - cy) for x, y in zip(xs, ys)]
                mean_r = sum(radii) / len(radii)
                if 26.0 <= mean_r <= 250.0 and (sum(abs(r - mean_r) for r in radii) / len(radii)) <= mean_r * 0.50:
                    total_ang = 0.0
                    prev_a = math.atan2(ys[0] - cy, xs[0] - cx)
                    for x, y in zip(xs[1:], ys[1:]):
                        a = math.atan2(y - cy, x - cx)
                        da = a - prev_a
                        while da > math.pi:
                            da -= math.tau
                        while da < -math.pi:
                            da += math.tau
                        total_ang += da
                        prev_a = a
                    if abs(total_ang) >= 5.30:
                        self.alt_circle_pts.clear()
                        self.inf_pts.clear()
                        self.last_circle_t = now
                        self.shake_flips.clear()
                        self._invoke_forbidden_ritual(int(cx), int(cy))
                        return
            return
        elif self.alt_circle_pts:
            self.alt_circle_pts.clear()

        # WAY 2: Trace an Infinity (∞) Figure-8 TWICE (smooth 2D left+right loops — mathematically immune to horizontal shakes!)
        if (now - self.last_shake_t) < 2.2:
            self.inf_pts.clear()
            return
        self.inf_pts.append((float(mx), float(my), now))
        self.inf_pts = [p for p in self.inf_pts if p[2] >= now - 2.6]
        if len(self.inf_pts) < 34:
            return
        xs = [p[0] for p in self.inf_pts]
        ys = [p[1] for p in self.inf_pts]
        span_x = max(xs) - min(xs)
        span_y = max(ys) - min(ys)
        # Must have real 2D vertical loop height (rejects flat horizontal wrist-arc shakes!)
        if span_x < 120.0 or span_y < 82.0 or span_y < span_x * 0.34 or span_x > 680.0 or span_y > 440.0:
            return
        cx, cy = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5
        # Both left lobe AND right lobe must have genuine vertical openness (all 4 quadrants visited!)
        l_ys = [y for x, y in zip(xs, ys) if x < cx - span_x * 0.12]
        r_ys = [y for x, y in zip(xs, ys) if x > cx + span_x * 0.12]
        if len(l_ys) < 6 or len(r_ys) < 6:
            return
        if (max(l_ys) - min(l_ys)) < 58.0 or (max(r_ys) - min(r_ys)) < 58.0:
            return
        # Accumulate ONLY smooth curved turns (< 110 deg/step); sharp 180 deg horizontal U-turn hairpins reject the trace!
        loop_signs: list[int] = []
        acc = 0.0
        hairpins = 0
        for i in range(2, len(self.inf_pts)):
            x0, y0, _ = self.inf_pts[i - 2]
            x1, y1, _ = self.inf_pts[i - 1]
            x2, y2, _ = self.inf_pts[i]
            v1x, v1y = x1 - x0, y1 - y0
            v2x, v2y = x2 - x1, y2 - y1
            if math.hypot(v1x, v1y) < 4.5 or math.hypot(v2x, v2y) < 4.5:
                continue
            ang = math.atan2(v1x * v2y - v1y * v2x, v1x * v2x + v1y * v2y)
            if abs(ang) >= 2.05:  # Sharp hairpin U-turn (horizontal shake!) — NEVER a smooth ∞ loop!
                hairpins += 1
                acc = 0.0
                continue
            acc += ang
            if abs(acc) >= 3.65:  # ~210 deg sustained smooth curve in one rotational direction
                sgn = 1 if acc > 0 else -1
                if not loop_signs or loop_signs[-1] != sgn:
                    loop_signs.append(sgn)
                acc = 0.0
        if hairpins <= 1 and len(loop_signs) >= 4:  # CW -> CCW -> CW -> CCW (true smooth Infinity ∞ traced twice!)
            self.inf_pts.clear()
            self.last_circle_t = now
            self.shake_flips.clear()
            self._invoke_forbidden_ritual(int(cx), int(cy))

    def _play_world_wav(self, filename: str):
        if self.self_test or self.mute_all_audio or not self.ritual_audio_enabled:
            return
        # Option C: Always honor user drop-in custom audio (e.g. crisis_custom.wav) first!
        stem = Path(filename).stem
        custom = WORLDS_DIR / self.theme / "sounds" / f"{stem}_custom.wav"
        wav = custom if custom.exists() else (WORLDS_DIR / self.theme / "sounds" / filename)
        if wav.exists():
            try:
                winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            except Exception:
                pass

    def _spawn_overdrive_etch(self, mx: int, my: int, tier: int):
        """Leave a glowing lingering rune/scorch/frost mark etched on screen for ~1.8s when clicking in Overdrive!"""
        self._ensure_visible()
        cx, cy = float(mx), float(my)
        col = self.cfg["primary_ramp"][0]
        col2 = self.cfg["secondary_ramp"][0]
        r = 18.0 + 6.0 * tier
        cids = [
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=col, width=2),
            self.canvas.create_line(cx - r * 1.15, cy, cx + r * 1.15, cy, fill=col2, width=1.4),
            self.canvas.create_line(cx, cy - r * 1.15, cx, cy + r * 1.15, fill=col2, width=1.4),
        ]
        if tier >= 2:
            cids.append(self.canvas.create_oval(cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55, outline=col2, width=1.5))
        self.events.append(WorldEventEffect("shake_fade", cids, cx, cy, life=1.85))

    def _invoke_forbidden_ritual(self, cx: int, cy: int):
        """3-Stage Escalating Forbidden Ritual: Stage 1 Overdrive -> Stage 2 Warning -> Stage 3 4th-Wall World Crisis + 25s Curse!"""
        now = time.perf_counter()
        if now < self.curse_until:
            rem = int(math.ceil(self.curse_until - now))
            self._show_toast(f"THE AFTERMATH LINGERS · {rem}s", "#FF5E6C", 1.5)
            return
        if now > self.ritual_seal_expires:
            self.ritual_stage = 0
        self.ritual_stage = min(3, self.ritual_stage + 1)
        self.ritual_seal_expires = now + 70.0
        stg = self.ritual_stage

        self._ensure_visible()
        for i in range(16 if stg < 3 else 24):
            ang = (i / (16.0 if stg < 3 else 24.0)) * math.tau
            spd = random.uniform(70.0, 155.0)
            self._spawn_particle(
                cx + math.cos(ang) * 10.0, cy + math.sin(ang) * 10.0,
                math.cos(ang) * spd, math.sin(ang) * spd,
                random.uniform(2.6, 4.8), random.uniform(0.45, 0.85),
                secondary=(i % 2 == 0),
            )

        if stg == 1:
            self.ritual_overdrive_tier = 1
            self.ritual_overdrive_until = now + 45.0
            self._play_world_wav("notify.wav")
            if self.alpha_stage:
                self.alpha_stage.crisis.trigger_stage(1, cx=cx + self.vx, cy=cy + self.vy)
        elif stg == 2:
            self.ritual_overdrive_tier = 2
            self.ritual_overdrive_until = now + 45.0
            self.last_fg_check_t = 0.0
            self._play_world_wav("ritual_warn.wav")
            if self.alpha_stage:
                self.alpha_stage.crisis.trigger_stage(2, cx=cx + self.vx, cy=cy + self.vy)
        else:
            # Stage 3 Climax: Full-Screen World Crisis + Ruined Wallpaper + Hidden Icons + Physical Backlight + 25s Living Cataclysm!
            self.ritual_stage = 0
            self.ritual_overdrive_tier = 0
            self.ritual_overdrive_until = 0.0
            self.curse_until = now + 31.2  # 6.2s Crisis + 25s Living Cataclysm Aftermath!
            self.aftermath_active = False
            self._poss_triggered_fx = False
            self.last_fg_check_t = 0.0
            self._stop_cataclysm_audio()
            self._play_world_wav("crisis.wav")
            if HAS_ALPHA and not self.self_test:
                ao.cataclysm_wallpaper_begin(self.theme)
                ao.desktop_icons_hide()
                self._shake_active_window(amp=10)
            if self.alpha_stage:
                self.alpha_stage.aftermath.cancel()
                uname = os.environ.get("USERNAME", "CHALLENGER")
                self.alpha_stage.crisis.trigger_stage(
                    3, cx=cx + self.vx, cy=cy + self.vy,
                    username=uname, active_app=self.active_fg_app, backlight_fx=True,
                )

    def _start_cataclysm_audio(self):
        if self.self_test or self.mute_all_audio or not self.ritual_audio_enabled:
            return
        sdir = WORLDS_DIR / self.theme / "sounds"
        p = sdir / "cataclysm_loop_custom.wav"
        if not p.exists():
            p = sdir / "cataclysm_loop.wav"
        if not p.exists():
            return
        try:
            self.ambient_audio_playing = False
            winsound.PlaySound(str(p), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP | winsound.SND_NODEFAULT)
            self.cataclysm_audio_playing = True
        except Exception:
            pass

    def _stop_cataclysm_audio(self):
        if self.cataclysm_audio_playing:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
            self.cataclysm_audio_playing = False

    def _end_cataclysm_all(self):
        """Ironclad cleanup for every Cataclysm layer (audio, ruined wallpaper, desktop icons, particles)."""
        self.aftermath_active = False
        self._poss_triggered_fx = False
        self._stop_cataclysm_audio()
        self._clear_cataclysm()
        if HAS_ALPHA:
            ao.desktop_icons_restore()
            ao.cataclysm_wallpaper_restore()
        self._sync_ambient_audio()

    def _shake_active_window(self, amp: int = 8):
        """Non-blocking, exact-restore earthquake rattle on the foreground non-maximized user app window."""
        if self.self_test or not HAS_ALPHA or self._shake_busy:
            return
        info = ao.get_shakeable_foreground_window()
        if not info:
            return
        hwnd, x0, y0 = info
        self._shake_busy = True
        a = max(3, int(amp))
        steps = [
            (a, -a // 2),
            (-a, a // 2),
            (int(a * 0.65), -a // 3),
            (-int(a * 0.45), a // 4),
            (0, 0),
        ]

        def _do(idx: int):
            if not self.running or idx >= len(steps):
                ao.move_window_safe(hwnd, x0, y0)
                self._shake_busy = False
                return
            dx, dy = steps[idx]
            ao.move_window_safe(hwnd, x0 + dx, y0 + dy)
            if idx + 1 < len(steps):
                self.root.after(28, lambda: _do(idx + 1))
            else:
                self._shake_busy = False

        _do(0)

    def _spawn_berserk_tendril(self, mx: int, my: int):
        """Dark crimson-black astral tendril creeping inward from the nearest screen edge toward the live cursor!"""
        if len(self.cataclysm_fx) >= 42:
            return
        self._ensure_visible()
        w, h = float(self.vw), float(self.vh)
        edges = [(0.0, float(my)), (w, float(my)), (float(mx), 0.0), (float(mx), h - 60.0)]
        sx, sy = min(edges, key=lambda pt: math.hypot(pt[0] - mx, pt[1] - my))
        # Reach 68% of the way toward the cursor so it feels menacingly alive!
        tx = sx + (mx - sx) * 0.68
        ty = sy + (my - sy) * 0.68
        pts = self._make_jagged_pts(sx, sy, tx, ty, segs=7, jitter=20.0)
        c1 = self.canvas.create_line(*pts, fill="#120306", width=7)
        c2 = self.canvas.create_line(*pts, fill="#C81424", width=2)
        self.cataclysm_fx.append(CataclysmFX("flash_bolt", [c1, c2], sx, sy, 0.0, 0.0, 0.72, ("#FF4254", "#C81424", "#680812", "#120306")))

    def _pick_cataclysm_margin_x(self, margin_frac: float = 0.24) -> float:
        if random.random() < 0.5:
            return random.uniform(18.0, max(60.0, self.vw * margin_frac))
        return random.uniform(min(self.vw - 60.0, self.vw * (1.0 - margin_frac)), self.vw - 18.0)

    def _make_jagged_pts(self, x0: float, y0: float, x1: float, y1: float, segs: int = 7, jitter: float = 26.0) -> list[float]:
        pts = [x0, y0]
        dx, dy = (x1 - x0), (y1 - y0)
        ln = max(1.0, math.hypot(dx, dy))
        nx, ny = -dy / ln, dx / ln
        for i in range(1, segs):
            u = i / float(segs)
            off = random.uniform(-jitter, jitter)
            pts.extend([x0 + dx * u + nx * off, y0 + dy * u + ny * off])
        pts.extend([x1, y1])
        return pts

    def _spawn_cataclysm_item(self, preseed: bool = False):
        """Spawn one bespoke lore-accurate 25s Cataclysm Aftermath phenomenon for the active world."""
        if len(self.cataclysm_fx) >= 40:
            return
        self._ensure_visible()
        w, h = float(self.vw), float(self.vh)
        th = self.theme

        if th == "berserk":
            # Reverse-gravity Blood Rain & Black Eclipse Ash rising UPWARD into the crimson sky!
            x = random.uniform(12.0, w - 12.0)
            y = random.uniform(h * 0.2, h - 10.0) if preseed else (h - 4.0)
            vy = -random.uniform(155.0, 310.0)
            vx = random.uniform(-22.0, 22.0)
            ln = random.uniform(14.0, 34.0)
            col = random.choice(("#E81E30", "#B81422", "#FF4858", "#1C080C"))
            cid = self.canvas.create_line(x, y, x, y + ln, fill=col, width=2 if col != "#1C080C" else 3)
            self.cataclysm_fx.append(CataclysmFX("drift", [cid], x, y, vx, vy, random.uniform(1.6, 2.8), ("#FF4858", "#D81828", "#8A0E1A", "#3A080E")))

        elif th == "winter":
            # Violent Horizontal Long-Night Whiteout Gale (wind-sheared ice needles whipping across the screen!)
            x = random.uniform(0.0, w) if preseed else (w + 18.0 if random.random() < 0.72 else random.uniform(w * 0.25, w))
            y = random.uniform(0.0, h * 0.85) if preseed else random.uniform(-10.0, h * 0.78)
            vx = -random.uniform(380.0, 640.0)
            vy = random.uniform(110.0, 240.0)
            ln = random.uniform(18.0, 42.0)
            col = random.choice(("#EAF9FF", "#B4E8FF", "#68C8FF", "#FFFFFF"))
            cid = self.canvas.create_line(x, y, x + ln, y - ln * 0.34, fill=col, width=random.choice((1, 2)))
            self.cataclysm_fx.append(CataclysmFX("drift", [cid], x, y, vx, vy, random.uniform(1.0, 1.8), ("#FFFFFF", "#B8EAFF", "#64C2F5", "#245C88")))

        elif th == "doom":
            # Descending Emerald Plasma Bolts & Steel Sparks plunging down both screen flanks!
            x = self._pick_cataclysm_margin_x(0.30)
            y = random.uniform(0.0, h * 0.85) if preseed else -16.0
            vy = random.uniform(340.0, 620.0)
            vx = random.uniform(-24.0, 24.0)
            ln = random.uniform(18.0, 44.0)
            c1 = self.canvas.create_line(x, y, x, y - ln, fill="#2ECC71", width=3)
            c2 = self.canvas.create_line(x, y, x, y - ln * 0.65, fill="#C8FFE0", width=1)
            self.cataclysm_fx.append(CataclysmFX("drift", [c1, c2], x, y, vx, vy, random.uniform(1.1, 1.9), ("#C8FFE0", "#2ECC71", "#1B7A43", "#0E3C22")))

        elif th == "daredevil":
            # Heavy Slanting Hell's Kitchen Storm Rain + Rising Rooftop Fire Embers!
            if random.random() < 0.58:
                x = random.uniform(0.0, w + 90.0)
                y = random.uniform(0.0, h) if preseed else -20.0
                vx, vy = -140.0, random.uniform(560.0, 780.0)
                cid = self.canvas.create_line(x, y, x + 10.0, y - 42.0, fill=random.choice(("#E0242E", "#8A141A", "#B8A8AC")), width=1)
                self.cataclysm_fx.append(CataclysmFX("drift", [cid], x, y, vx, vy, random.uniform(0.8, 1.4), ("#FF5A5F", "#C81D25", "#6E1016", "#2B0B0D")))
            else:
                x = random.uniform(20.0, w - 20.0)
                y = random.uniform(h * 0.35, h) if preseed else (h - 4.0)
                vx, vy = random.uniform(-45.0, 55.0), -random.uniform(120.0, 240.0)
                r = random.uniform(2.5, 5.0)
                cid = self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=random.choice(("#FF5A5F", "#FF8C42", "#D81E28")), outline="")
                self.cataclysm_fx.append(CataclysmFX("swirl", [cid], x, y, vx, vy, random.uniform(1.5, 2.5), ("#FF9E58", "#FF4850", "#A6161E", "#3D0A0E")))

        elif th == "tva":
            # Glitching CRT Amber/Redline Scan-Bars + Disintegrating Pruning Sparks!
            if random.random() < 0.52:
                x = self._pick_cataclysm_margin_x(0.28)
                y = random.uniform(40.0, h - 80.0)
                bw = random.uniform(44.0, 140.0)
                bh = random.choice((2.0, 3.0))
                col = random.choice(("#FF4B3A", "#F4C95D", "#D48B28", "#9B5DE5"))
                cid = self.canvas.create_rectangle(x - bw * 0.5, y, x + bw * 0.5, y + bh, fill=col, outline="")
                self.cataclysm_fx.append(CataclysmFX("glitch_bar", [cid], x, y, random.uniform(-25, 25), 0.0, random.uniform(0.24, 0.55), ("#FFF0B8", "#F4C95D", "#FF4B3A", "#5A2C0A")))
            else:
                x = random.uniform(16.0, w - 16.0)
                y = random.uniform(h * 0.2, h) if preseed else (h - 6.0)
                vx, vy = random.uniform(-35.0, 35.0), -random.uniform(95.0, 195.0)
                r = random.uniform(2.0, 4.2)
                cid = self.canvas.create_rectangle(x - r, y - r, x + r, y + r, fill=random.choice(("#F4C95D", "#D48B28", "#B37CFF")), outline="")
                self.cataclysm_fx.append(CataclysmFX("swirl", [cid], x, y, vx, vy, random.uniform(1.4, 2.4), ("#FFF0B8", "#F4C95D", "#B86F1A", "#4A2A0A")))

        elif th == "onepiece":
            # Black-Core Crimson-Gold Conqueror's Haki Sparks crackling across upper sky & margins!
            x = random.uniform(30.0, w - 30.0)
            y = random.uniform(20.0, h * 0.42)
            x2 = x + random.uniform(-110.0, 110.0)
            y2 = y + random.uniform(40.0, 140.0)
            pts = self._make_jagged_pts(x, y, x2, y2, segs=6, jitter=18.0)
            c_out = self.canvas.create_line(*pts, fill=random.choice(("#E02030", "#F5B700", "#9B5DE5")), width=5)
            c_in = self.canvas.create_line(*pts, fill="#0D0812", width=2)
            self.cataclysm_fx.append(CataclysmFX("flash_bolt", [c_out, c_in], x, y, 0.0, 0.0, random.uniform(0.28, 0.52), ("#FFF0A8", "#F5B700", "#B81D2B", "#261230")))

        elif th == "inscryption":
            # Glowing Pairs of Leshy's Sage-Green & Candle-Amber Eyes blinking open in the dark margins!
            if random.random() < 0.42:
                x = self._pick_cataclysm_margin_x(0.20)
                y = random.uniform(70.0, h - 130.0)
                ew, eh = random.uniform(11.0, 16.0), random.uniform(5.5, 8.5)
                sep = ew * 1.45
                col = random.choice(("#7BE096", "#8CF0A8", "#E09A48"))
                e1 = self.canvas.create_oval(x - sep - ew, y - eh, x - sep + ew, y + eh, fill=col, outline="#1C2E20", width=1)
                e2 = self.canvas.create_oval(x + sep - ew, y - eh, x + sep + ew, y + eh, fill=col, outline="#1C2E20", width=1)
                p1 = self.canvas.create_oval(x - sep - 2.5, y - eh * 0.75, x - sep + 2.5, y + eh * 0.75, fill="#0C100C", outline="")
                p2 = self.canvas.create_oval(x + sep - 2.5, y - eh * 0.75, x + sep + 2.5, y + eh * 0.75, fill="#0C100C", outline="")
                self.cataclysm_fx.append(CataclysmFX("cabin_eyes", [e1, e2, p1, p2], x, y, 0.0, 0.0, random.uniform(2.0, 3.2), ("#8CF0A8", "#5E9E72", "#355C40", "#162418"), {"ew": ew, "eh": eh, "sep": sep}))
            else:
                x = random.uniform(12.0, w - 12.0)
                y = random.uniform(0.0, h) if preseed else -10.0
                vx, vy = random.uniform(-24.0, 24.0), random.uniform(42.0, 95.0)
                r = random.uniform(2.5, 5.0)
                cid = self.canvas.create_polygon(x - r, y, x, y - r * 1.4, x + r, y, x, y + r * 1.4, fill=random.choice(("#D8CCB8", "#7A6E5E", "#5E9E72")), outline="")
                self.cataclysm_fx.append(CataclysmFX("swirl", [cid], x, y, vx, vy, random.uniform(2.0, 3.2), ("#D8CCB8", "#9E9280", "#5A5248", "#24201C")))

        elif th == "sekiro":
            # Roaring Shura Embers & Burning Cherry Blossoms whipping upward in thermal updrafts!
            x = random.uniform(14.0, w - 14.0)
            y = random.uniform(h * 0.15, h) if preseed else (h - 6.0)
            vx = random.uniform(-65.0, 95.0)
            vy = -random.uniform(165.0, 340.0)
            r = random.uniform(3.0, 6.2)
            col = random.choice(("#FF5238", "#FF9234", "#E0463A", "#F4B8C4", "#FFE088"))
            cid = self.canvas.create_polygon(x, y - r, x + r * 0.8, y, x, y + r * 1.2, x - r * 0.8, y, fill=col, outline="")
            self.cataclysm_fx.append(CataclysmFX("swirl", [cid], x, y, vx, vy, random.uniform(1.4, 2.5), ("#FFE088", "#FF6238", "#C82820", "#4A0E0C")))

        elif th == "eldenring":
            # Weeping Golden-Orange Frenzied Flame Droplets cascading downward like burning tears!
            x = random.uniform(16.0, w - 16.0)
            y = random.uniform(0.0, h * 0.85) if preseed else -16.0
            vx = random.uniform(-32.0, 32.0)
            vy = random.uniform(210.0, 420.0)
            ln = random.uniform(14.0, 30.0)
            c1 = self.canvas.create_line(x, y, x - vx * 0.04, y - ln, fill=random.choice(("#FFD044", "#FF8A1C", "#FFB82E")), width=3)
            c2 = self.canvas.create_oval(x - 3.0, y - 3.0, x + 3.0, y + 3.0, fill="#FFF2B2", outline="")
            self.cataclysm_fx.append(CataclysmFX("drift", [c1, c2], x, y, vx, vy, random.uniform(1.3, 2.3), ("#FFF2B2", "#FFD044", "#FF7B1C", "#662C06")))

    def _trigger_cataclysm_surge(self):
        """Every ~5s during the 25s Aftermath, unleash a dramatic lore-accurate World Cataclysm Strike + room power-flicker + window shake!"""
        self._ensure_visible()
        if self.alpha_stage:
            self.alpha_stage.aftermath.pulse_surge(backlight_flicker=True)
        self._shake_active_window(amp=8)
        w, h = float(self.vw), float(self.vh)
        th = self.theme

        if th == "berserk":
            # Twin Jagged Crimson Astral Tears ripping diagonally across left & right margins!
            for side in (0, 1):
                x0 = random.uniform(30.0, w * 0.22) if side == 0 else random.uniform(w * 0.78, w - 30.0)
                y0 = random.uniform(60.0, h * 0.35)
                x1 = x0 + random.uniform(-90.0, 90.0)
                y1 = y0 + random.uniform(220.0, 380.0)
                pts = self._make_jagged_pts(x0, y0, x1, y1, segs=8, jitter=22.0)
                c1 = self.canvas.create_line(*pts, fill="#180408", width=9)
                c2 = self.canvas.create_line(*pts, fill="#D81626", width=4)
                c3 = self.canvas.create_line(*pts, fill="#FF8C96", width=1)
                self.cataclysm_fx.append(CataclysmFX("flash_bolt", [c1, c2, c3], x0, y0, 0.0, 0.0, 0.85, ("#FF8C96", "#D81626", "#780B14", "#180408")))

        elif th == "winter":
            # Branching Glacial Ice Fractures splintering inward from left & right screen borders!
            for side in (0, 1):
                x0 = 0.0 if side == 0 else w
                y0 = random.uniform(h * 0.16, h * 0.74)
                dir_x = 1.0 if side == 0 else -1.0
                cids = []
                for b in range(3):
                    x1 = x0 + dir_x * random.uniform(140.0, 290.0)
                    y1 = y0 + random.uniform(-110.0, 110.0)
                    pts = self._make_jagged_pts(x0, y0, x1, y1, segs=6, jitter=16.0)
                    cids.append(self.canvas.create_line(*pts, fill="#68C8FF", width=3))
                    cids.append(self.canvas.create_line(*pts, fill="#FFFFFF", width=1))
                self.cataclysm_fx.append(CataclysmFX("flash_bolt", cids, x0, y0, 0.0, 0.0, 1.15, ("#FFFFFF", "#A8E6FF", "#48A8E0", "#184468")))

        elif th == "doom":
            # Twin Orbital Emerald Plasma Columns striking down left & right flanks!
            for side in (0, 1):
                bx = random.uniform(45.0, w * 0.18) if side == 0 else random.uniform(w * 0.82, w - 45.0)
                c1 = self.canvas.create_line(bx, 0.0, bx, h - 60.0, fill="#145A32", width=18)
                c2 = self.canvas.create_line(bx, 0.0, bx, h - 60.0, fill="#2ECC71", width=7)
                c3 = self.canvas.create_line(bx, 0.0, bx, h - 60.0, fill="#E0FFEC", width=2)
                self.cataclysm_fx.append(CataclysmFX("flash_bolt", [c1, c2, c3], bx, 0.0, 0.0, 0.0, 0.65, ("#E0FFEC", "#2ECC71", "#145A32", "#082414")))

        elif th == "daredevil":
            # Full-Edge Concentric Acoustic Radar Overload Pulses radiating from screen flanks!
            cx = random.choice((w * 0.14, w * 0.86))
            cy = random.uniform(h * 0.25, h * 0.72)
            for k in range(3):
                r0 = 12.0 + k * 14.0
                rid = self.canvas.create_oval(cx - r0, cy - r0, cx + r0, cy + r0, outline="#FF424A" if k == 0 else "#C81D25", width=2)
                self.rings.append(ShockRing(rid, [], cx, cy, max_r=220.0 + k * 75.0, life=0.85 + k * 0.12, ramp=self.cfg["ring_ramp"]))

        elif th == "tva":
            # Jagged Molten-Amber Branching Timeline Fractures forking inward from left & right edges!
            for side in (0, 1):
                x0 = 0.0 if side == 0 else w
                y0 = random.uniform(h * 0.20, h * 0.72)
                dir_x = 1.0 if side == 0 else -1.0
                xm = x0 + dir_x * random.uniform(120.0, 210.0)
                ym = y0 + random.uniform(-45.0, 45.0)
                cids = []
                trunk = self._make_jagged_pts(x0, y0, xm, ym, segs=4, jitter=12.0)
                cids.append(self.canvas.create_line(*trunk, fill="#FF4B3A", width=4))
                cids.append(self.canvas.create_line(*trunk, fill="#FFF0B0", width=1))
                for dy_b in (-95.0, 95.0):
                    br = self._make_jagged_pts(xm, ym, xm + dir_x * random.uniform(110.0, 190.0), ym + dy_b, segs=4, jitter=16.0)
                    cids.append(self.canvas.create_line(*br, fill="#F4C95D", width=3))
                    cids.append(self.canvas.create_line(*br, fill="#FF4B3A", width=1))
                self.cataclysm_fx.append(CataclysmFX("flash_bolt", cids, x0, y0, 0.0, 0.0, 1.05, ("#FFF0B0", "#F4C95D", "#FF4B3A", "#5A2408")))

        elif th == "onepiece":
            # Massive Conqueror's Haki Black-and-Crimson Sky-Split Lightning Bolts crashing from above!
            for _ in range(2):
                x0 = random.uniform(w * 0.08, w * 0.92)
                x1 = x0 + random.uniform(-180.0, 180.0)
                y1 = random.uniform(h * 0.42, h * 0.78)
                pts = self._make_jagged_pts(x0, 0.0, x1, y1, segs=9, jitter=34.0)
                c1 = self.canvas.create_line(*pts, fill="#D81B2C", width=9)
                c2 = self.canvas.create_line(*pts, fill="#F5B700", width=5)
                c3 = self.canvas.create_line(*pts, fill="#0D0814", width=2)
                self.cataclysm_fx.append(CataclysmFX("flash_bolt", [c1, c2, c3], x0, 0.0, 0.0, 0.0, 0.62, ("#FFF2A8", "#F5B700", "#D81B2C", "#160A1E")))

        elif th == "inscryption":
            # 3 Pairs of Leshy's Glowing Sage-Green Eyes snap open simultaneously around the dark edges!
            for _ in range(3):
                x = self._pick_cataclysm_margin_x(0.22)
                y = random.uniform(80.0, h - 140.0)
                ew, eh = random.uniform(13.0, 19.0), random.uniform(6.5, 9.5)
                sep = ew * 1.45
                e1 = self.canvas.create_oval(x - sep - ew, y - eh, x - sep + ew, y + eh, fill="#8CF0A8", outline="#1A3020", width=1)
                e2 = self.canvas.create_oval(x + sep - ew, y - eh, x + sep + ew, y + eh, fill="#8CF0A8", outline="#1A3020", width=1)
                p1 = self.canvas.create_oval(x - sep - 2.5, y - eh * 0.8, x - sep + 2.5, y + eh * 0.8, fill="#080C08", outline="")
                p2 = self.canvas.create_oval(x + sep - 2.5, y - eh * 0.8, x + sep + 2.5, y + eh * 0.8, fill="#080C08", outline="")
                self.cataclysm_fx.append(CataclysmFX("cabin_eyes", [e1, e2, p1, p2], x, y, 0.0, 0.0, 2.8, ("#9CFFB8", "#5E9E72", "#2C4E36", "#101C14"), {"ew": ew, "eh": eh, "sep": sep}))

        elif th == "sekiro":
            # Triple Shura 'One Mind' Vermilion Flame-Katana Slashes cutting across screen margins!
            for _ in range(3):
                x0 = self._pick_cataclysm_margin_x(0.26)
                y0 = random.uniform(90.0, h - 150.0)
                ang = random.uniform(-0.85, 0.85)
                ln = random.uniform(170.0, 320.0)
                dx, dy = math.cos(ang) * ln * 0.5, math.sin(ang) * ln * 0.5
                c1 = self.canvas.create_line(x0 - dx, y0 - dy, x0 + dx, y0 + dy, fill="#C82018", width=8)
                c2 = self.canvas.create_line(x0 - dx, y0 - dy, x0 + dx, y0 + dy, fill="#FF6B38", width=4)
                c3 = self.canvas.create_line(x0 - dx, y0 - dy, x0 + dx, y0 + dy, fill="#FFF2D6", width=1)
                self.cataclysm_fx.append(CataclysmFX("flash_bolt", [c1, c2, c3], x0, y0, 0.0, 0.0, 0.58, ("#FFF2D6", "#FF6B38", "#C82018", "#3A0A08")))

        elif th == "eldenring":
            # Blazing Golden Frenzied Flame Eruption Pillars bursting upward from bottom screen flanks!
            for side in (0, 1):
                bx = random.uniform(50.0, w * 0.22) if side == 0 else random.uniform(w * 0.78, w - 50.0)
                pts = self._make_jagged_pts(bx, h - 55.0, bx + random.uniform(-45.0, 45.0), random.uniform(h * 0.22, h * 0.45), segs=7, jitter=20.0)
                c1 = self.canvas.create_line(*pts, fill="#FF6A14", width=10)
                c2 = self.canvas.create_line(*pts, fill="#FFD044", width=5)
                c3 = self.canvas.create_line(*pts, fill="#FFF8CC", width=2)
                self.cataclysm_fx.append(CataclysmFX("flash_bolt", [c1, c2, c3], bx, h - 55.0, 0.0, 0.0, 0.85, ("#FFF8CC", "#FFD044", "#FF6A14", "#5A2404")))
                rid = self.canvas.create_oval(bx - 12, h - 72, bx + 12, h - 48, outline="#FFD044", width=2)
                self.rings.append(ShockRing(rid, [], bx, h - 60.0, max_r=150.0, life=0.68, ramp=("#FFF8CC", "#FFD044", "#FF8A1C", "#B84C0E", "#4A1E04")))

    def _trigger_circle_vortex(self, cx: float, cy: float, r: float = 68.0):
        """Legacy helper routed cleanly into the upgraded 32-bit Per-Pixel Alpha Forbidden Ritual Director."""
        self._invoke_forbidden_ritual(int(cx), int(cy))

    def _update_hold_seal(self, mx: int, my: int, dt: float):
        self._ensure_visible()
        self.hold_age += dt
        r = (16.0 - (self.hold_age / 0.08) * 7.5) if self.hold_age < 0.08 else (8.5 + 1.4 * math.sin(self.hold_age * 12.0))
        ang = self.hold_age * 4.5
        pts = []
        in_pts = []
        for k in range(4):
            a = ang + k * (math.pi / 2.0)
            pts.extend((mx + math.cos(a) * r, my + math.sin(a) * r))
            ai = -ang + k * (math.pi / 2.0) + math.pi / 4.0
            in_pts.extend((mx + math.cos(ai) * r * 0.56, my + math.sin(ai) * r * 0.56))
        if not self.hold_ids:
            self.hold_ids = [
                self.canvas.create_polygon(pts, outline=self.cfg["hold_outer"], fill="", width=2),
                self.canvas.create_polygon(in_pts, outline=self.cfg["hold_inner"], fill="", width=1),
            ]
        else:
            self.canvas.coords(self.hold_ids[0], *pts)
            self.canvas.coords(self.hold_ids[1], *in_pts)

    def _create_shape(self, x: float, y: float, size: float, col: str, secondary: bool = False):
        if self.theme == "winter":
            inner = size * 0.34
            pts = (x, y - size, x + inner, y - inner, x + size, y, x + inner, y + inner,
                   x, y + size, x - inner, y + inner, x - size, y, x - inner, y - inner)
            return self.canvas.create_polygon(pts, fill=col, outline=""), "snow"
        if self.theme == "doom":
            pts = (x, y - size * 1.15, x + size * 0.8, y, x, y + size * 1.15, x - size * 0.8, y)
            return self.canvas.create_polygon(pts, fill=col, outline=""), "ember"
        if self.theme == "daredevil":
            if secondary:
                return self.canvas.create_oval(x - size * 1.4, y - size * 1.4, x + size * 1.4, y + size * 1.4, outline=col, fill="", width=1), "sonar_ring"
            return self.canvas.create_oval(x - size, y - size, x + size, y + size, fill=col, outline=""), "ember"
        if self.theme == "tva":
            w = size * (2.3 if not secondary else 1.4)
            h = max(1.2, size * 0.45)
            return self.canvas.create_rectangle(x - w, y - h, x + w, y + h, fill=col, outline=""), "tick"
        if self.theme == "onepiece":
            if secondary:
                pts = (x, y - size * 1.25, x + size * 0.55, y, x, y + size * 1.25, x - size * 0.55, y)
                return self.canvas.create_polygon(pts, fill=col, outline=""), "ember"
            return self.canvas.create_oval(x - size * 1.15, y - size * 0.85, x + size * 1.15, y + size * 0.85, fill=col, outline=""), "ember"
        if self.theme == "inscryption":
            return self.canvas.create_oval(x - size * 0.9, y - size * 0.9, x + size * 0.9, y + size * 0.9, fill=col, outline=""), "ember"
        if self.theme == "sekiro":
            if secondary:
                # Delicate angled sakura petal oval
                pts = (x, y - size * 0.8, x + size * 1.1, y - size * 0.2, x + size * 0.3, y + size * 0.9, x - size * 0.9, y + size * 0.3)
                return self.canvas.create_polygon(pts, fill=col, outline=""), "snow"
            # Sharp katana deflect spark sliver
            pts = (x, y - size * 1.4, x + size * 0.45, y, x, y + size * 1.4, x - size * 0.45, y)
            return self.canvas.create_polygon(pts, fill=col, outline=""), "ember"
        if self.theme == "eldenring":
            inner = size * 0.30
            pts = (x, y - size * 1.25, x + inner, y - inner, x + size * 1.25, y, x + inner, y + inner,
                   x, y + size * 1.25, x - inner, y + inner, x - size * 1.25, y, x - inner, y - inner)
            return self.canvas.create_polygon(pts, fill=col, outline=""), "ember"
        # Berserk
        if secondary:
            pts = (x, y - size, x + size * 0.75, y, x, y + size, x - size * 0.75, y)
            return self.canvas.create_polygon(pts, fill=col, outline=""), "ember"
        return self.canvas.create_oval(x - size, y - size, x + size, y + size, fill=col, outline=""), "ember"

    def _spawn_particle(self, x: float, y: float, vx: float, vy: float, size: float, life: float, secondary: bool = False):
        self._ensure_visible()
        if len(self.particles) >= MAX_PARTICLES:
            oldest = self.particles.pop(0)
            self.canvas.delete(oldest.cid)
        ramp = self.cfg["secondary_ramp"] if secondary else self.cfg["primary_ramp"]
        cid, kind = self._create_shape(x, y, size, ramp[0], secondary=secondary)
        self.particles.append(Particle(cid, x, y, vx, vy, size, life, kind, ramp))

    # --- TIER 1: Subtle Living Idle Cursor Aura ---
    def _spawn_idle_aura_mote(self, mx: int, my: int):
        ang = random.uniform(0.0, math.tau)
        dist = random.uniform(5.0, 14.0)
        ox = mx + math.cos(ang) * dist
        oy = my + math.sin(ang) * dist
        if self.theme == "winter":
            self._spawn_particle(ox, oy, random.uniform(-8, 8), random.uniform(12, 24), random.uniform(2.6, 4.2), random.uniform(0.7, 1.1), secondary=(random.random() < 0.4))
        elif self.theme == "daredevil":
            # Quiet slow crimson heartbeat ping off the spire
            self._ensure_visible()
            if len(self.rings) < MAX_RINGS:
                rid = self.canvas.create_oval(mx - 4, my - 4, mx + 4, my + 4, outline=self.cfg["ring_ramp"][1], width=1)
                self.rings.append(ShockRing(rid, [], float(mx), float(my), max_r=24.0, life=0.55, ramp=self.cfg["rclick_ramp"]))
        elif self.theme == "tva":
            self._spawn_particle(ox, oy, random.uniform(-16, 16), random.uniform(-10, 10), random.uniform(2.0, 3.4), random.uniform(0.45, 0.75), secondary=(random.random() < 0.5))
        elif self.theme == "onepiece":
            self._spawn_particle(ox, oy, random.uniform(-14, 14), random.uniform(-18, -5), random.uniform(2.4, 4.0), random.uniform(0.65, 1.05), secondary=(random.random() < 0.35))
        elif self.theme == "inscryption":
            self._spawn_particle(ox, oy, random.uniform(-9, 9), random.uniform(-22, -8), random.uniform(1.8, 3.2), random.uniform(0.75, 1.25), secondary=(random.random() < 0.35))
        elif self.theme == "sekiro":
            self._spawn_particle(ox, oy, random.uniform(8, 22), random.uniform(10, 22), random.uniform(2.8, 4.4), random.uniform(0.85, 1.3), secondary=True)
        elif self.theme == "eldenring":
            # Subtle golden Guidance of Grace wisp drifting rightward-up
            self._spawn_particle(ox, oy, random.uniform(14, 30), random.uniform(-16, -6), random.uniform(2.2, 3.8), random.uniform(0.70, 1.15), secondary=(random.random() < 0.40))
        else:
            # Berserk & Doom: calm rising ember / arcane mote off cursor tip
            self._spawn_particle(ox, oy, random.uniform(-10, 10), random.uniform(-26, -10), random.uniform(1.9, 3.2), random.uniform(0.65, 1.05), secondary=(random.random() < 0.35))

    def _pick_margin_x(self) -> float:
        """Keep ambient particles gracefully framing the outer 22% screen flanks so central text stays crisp."""
        if random.random() < 0.82:
            if random.random() < 0.5:
                return random.uniform(8.0, self.vw * 0.22)
            return random.uniform(self.vw * 0.78, self.vw - 8.0)
        return random.uniform(self.vw * 0.22, self.vw * 0.78)

    # --- TIER 3: Full-Screen Ambient World Particles (Edge-Framed for Zero Text Clutter!) ---
    def _spawn_ambient_item(self, preseed: bool = False):
        icfg = INTENSITY_CFG.get(self.intensity, INTENSITY_CFG["balanced"])
        if len(self.ambient) >= icfg["max_amb"]:
            return
        spd_m = icfg["speed_mult"]
        self._ensure_visible()
        ramp = self.cfg["primary_ramp"] if random.random() < 0.65 else self.cfg["secondary_ramp"]

        if self.theme == "winter":
            # Soft minimalist snow bokeh framing the outer screen flanks (contrasts with aurora-teal cursor!)
            x = self._pick_margin_x()
            y = random.uniform(0, self.vh) if preseed else random.uniform(-24, -4)
            sz = random.uniform(2.6, 5.2)
            vx, vy = random.uniform(-12, 12) * spd_m, random.uniform(40, 82) * spd_m
            cid = self.canvas.create_oval(x - sz, y - sz, x + sz, y + sz, fill="#EBF7FF", outline="")
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(14.0, 24.0), "snow", self.cfg["secondary_ramp"], sway_amp=22.0))

        elif self.theme == "sekiro":
            # Drifting pale Ashina Sakura cherry blossom petals gliding diagonally across flanks!
            x = self._pick_margin_x()
            y = random.uniform(0, self.vh) if preseed else random.uniform(-20, -4)
            sz = random.uniform(3.4, 6.0)
            vx, vy = random.uniform(22, 52) * spd_m, random.uniform(36, 68) * spd_m
            cid, kind = self._create_shape(x, y, sz, "#F4B8C4", secondary=True)
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(14.0, 22.0), kind, self.cfg["secondary_ramp"], sway_amp=26.0))

        elif self.theme == "eldenring":
            # Rising Siofra starlight-mint motes & occasional golden Grace glints at flanks!
            x = self._pick_margin_x()
            y = random.uniform(0, self.vh) if preseed else random.uniform(self.vh - 14, self.vh + 8)
            is_gold = random.random() < 0.28
            sz = random.uniform(2.6, 4.8)
            vx, vy = random.uniform(-10, 14) * spd_m, random.uniform(-68, -34) * spd_m
            r_use = self.cfg["primary_ramp"] if is_gold else self.cfg["secondary_ramp"]
            cid, kind = self._create_shape(x, y, sz, r_use[0], secondary=(not is_gold))
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(15.0, 24.0), kind, r_use, sway_amp=18.0))

        elif self.theme == "daredevil":
            # Noir Hell's Kitchen night rain strictly along flanks + subtle crimson sonar splash
            if random.random() < 0.14 and len(self.rings) < MAX_RINGS:
                rx, ry = self._pick_margin_x(), random.uniform(self.vh - 140, self.vh - 25)
                rid = self.canvas.create_oval(rx - 4, ry - 4, rx + 4, ry + 4, outline="#C81D25", width=1)
                self.rings.append(ShockRing(rid, [], rx, ry, max_r=38.0, life=0.65, ramp=self.cfg["rclick_ramp"]))
            x = self._pick_margin_x()
            y = random.uniform(0, self.vh) if preseed else random.uniform(-60, -10)
            length = random.uniform(18, 34)
            col = "#72707A" if random.random() < 0.78 else "#C81D25"
            cid = self.canvas.create_line(x, y, x - length * 0.25, y + length, fill=col, width=1)
            self.ambient.append(AmbientItem(cid, x, y, -110.0 * spd_m, 440.0 * spd_m, length, random.uniform(2.6, 4.0), "rain", (col, col), sway_amp=0.0))

        elif self.theme == "tva":
            # Streaming golden-amber Sacred Timeline telemetry bars gliding along top/bottom bands
            x = random.uniform(0, self.vw) if preseed else random.uniform(-40, -6)
            y = random.uniform(18, 120) if random.random() < 0.5 else random.uniform(self.vh - 150, self.vh - 55)
            sz = random.uniform(3.0, 5.6)
            vx, vy = random.uniform(55, 115) * spd_m, random.uniform(-3, 3)
            cid, kind = self._create_shape(x, y, sz, ramp[1], secondary=(random.random() < 0.45))
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(14.0, 24.0), "tick", ramp, sway_amp=2.0))

        elif self.theme == "onepiece":
            # Stylized Nika cloud wisps & golden dawn glints drifting across flanks
            x = self._pick_margin_x()
            y = random.uniform(0, self.vh) if preseed else random.uniform(self.vh - 15, self.vh + 10)
            sec = random.random() < 0.30
            sz = random.uniform(3.6, 6.8)
            vx, vy = random.uniform(18, 46) * spd_m, random.uniform(-62, -32) * spd_m
            cid, kind = self._create_shape(x, y, sz, ramp[0], secondary=sec)
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(14.0, 24.0), kind, ramp, sway_amp=22.0))

        elif self.theme == "inscryption":
            # Drifting Leshy sage fireflies & warm cabin dust motes along flanks
            x = self._pick_margin_x()
            y = random.uniform(0, self.vh) if preseed else random.uniform(self.vh - 15, self.vh + 10)
            sec = random.random() < 0.35
            sz = random.uniform(2.4, 4.4)
            vx, vy = random.uniform(-14, 14) * spd_m, random.uniform(-56, -26) * spd_m
            cid, kind = self._create_shape(x, y, sz, ramp[0], secondary=sec)
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(16.0, 26.0), kind, ramp, sway_amp=24.0))

        elif self.theme == "doom":
            # Rising Latverian emerald plasma diamonds & hollow arcane mini-octagons along flanks
            x = self._pick_margin_x()
            y = random.uniform(0, self.vh) if preseed else random.uniform(self.vh - 12, self.vh + 10)
            sz = random.uniform(3.2, 6.0)
            vx, vy = random.uniform(-16, 16) * spd_m, random.uniform(-92, -50) * spd_m
            if random.random() < 0.35:
                pts = []
                for k in range(8):
                    a = math.radians(k * 45)
                    pts.extend((x + math.cos(a) * sz, y + math.sin(a) * sz))
                cid = self.canvas.create_polygon(*pts, outline="#2ECC71", fill="", width=1)
                kind = "sonar_ring"
            else:
                cid, kind = self._create_shape(x, y, sz, ramp[0], secondary=(random.random() < 0.35))
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(13.0, 22.0), kind, ramp, sway_amp=22.0))

        else:
            # Berserk: Jagged crimson Eclipse embers & tumbling ash shards rising full-height along flanks!
            x = self._pick_margin_x()
            y = random.uniform(0, self.vh) if preseed else random.uniform(self.vh - 12, self.vh + 10)
            sz = random.uniform(3.0, 5.8)
            vx, vy = random.uniform(-22, 22) * spd_m, random.uniform(-125, -68) * spd_m
            if random.random() < 0.55:
                pts = (x, y - sz * 1.4, x + sz * 0.75, y - sz * 0.2, x + sz * 0.35, y + sz * 1.1, x - sz * 0.65, y + sz * 0.4)
                cid = self.canvas.create_polygon(*pts, fill=self.cfg["primary_ramp"][0], outline="")
                kind = "ember"
            else:
                cid, kind = self._create_shape(x, y, sz * 0.85, self.cfg["primary_ramp"][1], secondary=False)
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(12.0, 20.0), kind, self.cfg["primary_ramp"], sway_amp=26.0))

    def _spawn_slash(self, x1: float, y1: float, x2: float, y2: float):
        self._ensure_visible()
        if len(self.slashes) >= MAX_SLASHES:
            old = self.slashes.pop(0)
            self.canvas.delete(old.cid)
        cid = self.canvas.create_line(x1, y1, x2, y2, fill=self.cfg["slash_ramp"][0], width=2, capstyle=tk.ROUND)
        self.slashes.append(SlashSegment(cid, life=0.14))

    def _spawn_trail(self, old_x: int, old_y: int, mx: int, my: int, dist: float):
        if dist >= 14:
            self._spawn_slash(old_x, old_y, mx, my)
        count = 2 if dist > 26 else 1
        for _ in range(count):
            t = random.uniform(0.0, 1.0)
            ox = old_x + (mx - old_x) * t + random.uniform(-5.0, 5.0)
            oy = old_y + (my - old_y) * t + random.uniform(-5.0, 5.0)
            sec = random.random() < 0.35
            if self.theme == "winter":
                self._spawn_particle(ox, oy, random.uniform(-18, 18), random.uniform(18, 48), random.uniform(3.0, 5.4), random.uniform(0.45, 0.78), secondary=sec)
            else:
                self._spawn_particle(ox, oy, random.uniform(-22, 22), random.uniform(-38, -10), random.uniform(2.0, 3.8), random.uniform(0.42, 0.70), secondary=sec)

    def _spawn_left_click_burst(self, mx: int, my: int):
        self._ensure_visible()
        self._raise_topmost()
        if len(self.rings) >= MAX_RINGS:
            old = self.rings.pop(0)
            self.canvas.delete(old.ring_id)
            for rid in old.rune_ids:
                self.canvas.delete(rid)

        r0 = 6.0
        col0 = self.cfg["ring_ramp"][0]
        ring_id = self.canvas.create_oval(mx - r0, my - r0, mx + r0, my + r0, outline=col0, width=3)

        rune_ids = []
        if self.theme == "berserk":
            s = 11.0
            rune_ids = [
                self.canvas.create_line(mx, my - s * 1.45, mx, my + s * 1.45, fill=col0, width=2),
                self.canvas.create_line(mx - s * 0.62, my - s * 1.25, mx, my - s * 0.58, fill=col0, width=2),
                self.canvas.create_line(mx + s * 0.62, my - s * 1.25, mx, my - s * 0.58, fill=col0, width=2),
                self.canvas.create_polygon(mx, my - s * 0.85, mx + s * 0.72, my - s * 0.14, mx, my + s * 0.36, mx - s * 0.72, my - s * 0.14, outline=col0, fill="", width=2),
                self.canvas.create_polygon(mx, my + s * 0.24, mx + s * 0.56, my + s * 0.82, mx, my + s * 1.38, mx - s * 0.56, my + s * 0.82, outline=col0, fill="", width=2),
            ]
        elif self.theme == "doom":
            s = 14.0
            oct_pts = []
            for k in range(8):
                a = math.radians(22.5 + k * 45)
                oct_pts.extend((mx + math.cos(a) * s, my + math.sin(a) * s))
            rune_ids = [
                self.canvas.create_polygon(*oct_pts, outline=col0, fill="", width=2),
                self.canvas.create_line(mx, my - s * 0.7, mx, my + s * 0.7, fill="#A8FFD0", width=2),
            ]
        elif self.theme == "daredevil":
            s = 12.0
            rune_ids = [
                self.canvas.create_oval(mx - s, my - s, mx + s, my + s, outline=col0, width=2),
                self.canvas.create_line(mx - s * 1.4, my, mx - s * 0.5, my, fill="#FFFFFF", width=1.5),
                self.canvas.create_line(mx + s * 0.5, my, mx + s * 1.4, my, fill="#FFFFFF", width=1.5),
                self.canvas.create_line(mx, my - s * 1.4, mx, my - s * 0.5, fill="#FFFFFF", width=1.5),
                self.canvas.create_line(mx, my + s * 0.5, mx, my + s * 1.4, fill="#FFFFFF", width=1.5),
            ]
        elif self.theme == "tva":
            s = 16.0
            rune_ids = [
                self.canvas.create_line(mx - s, my, mx + s, my, fill=col0, width=2),
                self.canvas.create_line(mx, my, mx + s * 0.85, my - s * 0.65, fill="#FAF0D7", width=2),
                self.canvas.create_line(mx - s * 0.3, my, mx - s * 0.9, my + s * 0.55, fill=col0, width=1.5),
            ]
        elif self.theme == "onepiece":
            s = 15.0
            rune_ids = [
                self.canvas.create_oval(mx - s * 0.65, my - s * 0.65, mx + s * 0.65, my + s * 0.65, outline="#9B5DE5", width=2),
                self.canvas.create_line(mx - s, my, mx + s, my, fill="#F4F1EA", width=2),
                self.canvas.create_line(mx, my - s, mx, my + s, fill="#F5B700", width=2),
            ]
        elif self.theme == "inscryption":
            cw, ch = 10.0, 14.0
            rune_ids = [
                self.canvas.create_rectangle(mx - cw, my - ch, mx + cw, my + ch, outline="#EFE6D4", fill="", width=2),
                self.canvas.create_oval(mx - 4, my - 4, mx + 4, my + 4, outline="#6B9E78", fill="", width=2),
            ]
        elif self.theme == "sekiro":
            # Crisp Golden Katana Deflect Cross-Sparks!
            s = 16.0
            rune_ids = [
                self.canvas.create_line(mx - s, my - s * 0.75, mx + s, my + s * 0.75, fill="#FFF0B8", width=2),
                self.canvas.create_line(mx + s, my - s * 0.75, mx - s, my + s * 0.75, fill="#E0463A", width=2),
                self.canvas.create_line(mx, my - s, mx, my + s, fill="#FFD166", width=1.5),
            ]
        elif self.theme == "eldenring":
            # Ethereal Elden Ring Great Rune + Grace Cross
            s = 14.0
            rune_ids = [
                self.canvas.create_oval(mx - s, my - s * 1.1, mx + s, my + s * 0.9, outline="#E8C97A", width=2),
                self.canvas.create_line(mx, my - s * 1.35, mx, my + s * 1.35, fill="#FFF4CC", width=2),
                self.canvas.create_oval(mx - s * 0.6, my - s * 0.4, mx + s * 0.6, my + s * 0.8, outline="#7FD8BE", width=1.5),
            ]
        else:
            # Winter: sharp thin-ice fracture rays in aurora-teal!
            s = 14.0
            for k in range(3):
                ang = k * (math.pi / 3.0)
                dx, dy = math.cos(ang) * s, math.sin(ang) * s
                rune_ids.append(self.canvas.create_line(mx - dx, my - dy, mx + dx, my + dy, fill="#6BF0F5", width=2))

        self.rings.append(ShockRing(ring_id, rune_ids, float(mx), float(my), max_r=44.0, life=0.36, ramp=self.cfg["ring_ramp"]))

        for i in range(10):
            ang = (i / 10.0) * math.tau + random.uniform(-0.2, 0.2)
            spd = random.uniform(44.0, 92.0)
            vy_bias = 8.0 if self.theme == "winter" else -14.0
            sz = random.uniform(3.2, 5.4) if self.theme == "winter" else random.uniform(2.2, 3.8)
            self._spawn_particle(
                mx + math.cos(ang) * 5.0, my + math.sin(ang) * 5.0,
                math.cos(ang) * spd, math.sin(ang) * spd + vy_bias,
                sz, random.uniform(0.34, 0.56), secondary=(i % 3 == 0),
            )

    def _spawn_release_pop(self, mx: int, my: int):
        for i in range(4):
            ang = (i / 4.0) * math.tau + math.pi / 4.0 + random.uniform(-0.2, 0.2)
            spd = random.uniform(38.0, 68.0)
            sz = random.uniform(2.6, 4.0) if self.theme == "winter" else random.uniform(2.0, 3.0)
            self._spawn_particle(mx + math.cos(ang) * 4.0, my + math.sin(ang) * 4.0, math.cos(ang) * spd, math.sin(ang) * spd, sz, random.uniform(0.20, 0.32), secondary=True)

    def _spawn_right_click_burst(self, mx: int, my: int):
        self._ensure_visible()
        self._raise_topmost()
        if len(self.rings) >= MAX_RINGS:
            old = self.rings.pop(0)
            self.canvas.delete(old.ring_id)
            for rid in old.rune_ids:
                self.canvas.delete(rid)
        r0 = 5.0
        ring_id = self.canvas.create_oval(mx - r0, my - r0, mx + r0, my + r0, outline=self.cfg["rclick_ramp"][0], width=2)
        self.rings.append(ShockRing(ring_id, [], float(mx), float(my), max_r=34.0, life=0.30, ramp=self.cfg["rclick_ramp"]))
        for i in range(6):
            ang = (i / 6.0) * math.tau + random.uniform(-0.2, 0.2)
            spd = random.uniform(36.0, 72.0)
            sz = random.uniform(3.0, 4.8) if self.theme == "winter" else random.uniform(2.0, 3.2)
            self._spawn_particle(mx, my, math.cos(ang) * spd, math.sin(ang) * spd, sz, random.uniform(0.32, 0.50), secondary=(i % 2 == 0))

    def _spawn_middle_click_flourish(self, mx: int, my: int):
        self._spawn_left_click_burst(mx, my)
        r0 = 10.0
        ring_id = self.canvas.create_oval(mx - r0, my - r0, mx + r0, my + r0, outline=self.cfg["rclick_ramp"][0], width=3)
        self.rings.append(ShockRing(ring_id, [], float(mx), float(my), max_r=66.0, life=0.45, ramp=self.cfg["rclick_ramp"]))
        for i in range(12):
            ang = (i / 12.0) * math.tau
            spd = random.uniform(75.0, 130.0)
            self._spawn_particle(mx, my, math.cos(ang) * spd, math.sin(ang) * spd, random.uniform(3.0, 5.2), random.uniform(0.42, 0.68), secondary=(i % 2 == 0))

    def _check_stop_and_hotkeys(self) -> bool:
        if self.stop_event and self.kernel32.WaitForSingleObject(self.stop_event, 0) == WAIT_OBJECT_0:
            self._clean_exit()
            return False

        ctrl = self._key_down(VK_CONTROL)
        alt = self._key_down(VK_MENU)

        quit_combo = ctrl and alt and self._key_down(VK_Q)
        if quit_combo and not self.prev_quit_hotkey:
            self._clean_exit()
            return False
        self.prev_quit_hotkey = quit_combo

        toggle_combo = ctrl and alt and self._key_down(VK_S)
        if toggle_combo and not self.prev_toggle_hotkey:
            self._toggle_pause()
        self.prev_toggle_hotkey = toggle_combo

        amb_combo = ctrl and alt and self._key_down(VK_A)
        if amb_combo and not self.prev_amb_hotkey:
            self._toggle_ambient()
        self.prev_amb_hotkey = amb_combo

        cur_combo = ctrl and alt and self._key_down(VK_C)
        if cur_combo and not self.prev_cursor_hotkey:
            self._toggle_cursor_vfx()
        self.prev_cursor_hotkey = cur_combo

        ev_combo = ctrl and alt and self._key_down(VK_E)
        if ev_combo and not self.prev_events_hotkey:
            self._toggle_events_auto()
        self.prev_events_hotkey = ev_combo

        kb_combo = ctrl and alt and self._key_down(VK_K)
        if kb_combo and not self.prev_kb_hotkey:
            self.kb_sparks_enabled = not self.kb_sparks_enabled
            st = "ON" if self.kb_sparks_enabled else "OFF"
            self._show_toast(f"{self.cfg['label']} · KEY SPARKS {st}  (Ctrl+Alt+K)", self.cfg["toast_fg"], 1.2)
        self.prev_kb_hotkey = kb_combo

        idle_combo = ctrl and alt and self._key_down(VK_I)
        if idle_combo and not self.prev_idle_hotkey:
            self.idle_aura_enabled = not self.idle_aura_enabled
            st = "ON" if self.idle_aura_enabled else "OFF"
            self._show_toast(f"{self.cfg['label']} · IDLE AURA {st}  (Ctrl+Alt+I)", self.cfg["toast_fg"], 1.2)
        self.prev_idle_hotkey = idle_combo

        wheel_combo = ctrl and alt and self._key_down(VK_W)
        if wheel_combo and not self.prev_wheel_hotkey:
            self._open_world_wheel()
        self.prev_wheel_hotkey = wheel_combo

        ritual_combo = ctrl and alt and self._key_down(VK_R)
        if ritual_combo and not self.prev_ritual_hotkey and not self.paused and not self.fullscreen_paused:
            mx, my = self._get_cursor_local()
            self._invoke_forbidden_ritual(mx, my)
        self.prev_ritual_hotkey = ritual_combo

        # Pressing Esc anytime immediately dismisses an active World Crisis Takeover OR 25s Cataclysm Aftermath!
        if self._key_down(VK_ESCAPE):
            if self.alpha_stage and self.alpha_stage.crisis.is_active():
                self.alpha_stage.crisis.cancel()
            if self.alpha_stage and self.alpha_stage.aftermath.is_active():
                self.alpha_stage.aftermath.cancel()
            if self.curse_until > 0.0 or self.aftermath_active:
                self.curse_until = 0.0
                self._end_cataclysm_all()
                self.last_fg_check_t = 0.0
                if self.alpha_stage:
                    self.alpha_stage.taskbar.set_telemetry_override("", False)

        return True

    def _update_vfx(self, dt: float, now: float):
        alive_p = []
        for p in self.particles:
            p.age += dt
            if p.age >= p.life:
                self.canvas.delete(p.cid)
                continue
            t = p.age / p.life
            if p.kind == "snow":
                dx = (p.vx + math.sin(p.sway_phase + p.age * 7.0) * 16.0) * dt
                dy = p.vy * dt
                p.vx *= 0.96
            else:
                dx = p.vx * dt
                dy = p.vy * dt
                p.vx *= 0.94
                p.vy *= 0.95
            p.x += dx
            p.y += dy
            self.canvas.move(p.cid, dx, dy)
            idx = min(len(p.ramp) - 1, int(t * len(p.ramp)))
            if p.kind == "sonar_ring":
                self.canvas.itemconfigure(p.cid, outline=p.ramp[idx])
            else:
                self.canvas.itemconfigure(p.cid, fill=p.ramp[idx])
            alive_p.append(p)
        self.particles = alive_p

        alive_a = []
        for a in self.ambient:
            a.age += dt
            out_of_bounds = (a.y > self.vh + 45) or (a.y < -65) or (a.x < -80) or (a.x > self.vw + 180)
            if a.age >= a.life or out_of_bounds:
                self.canvas.delete(a.cid)
                continue
            sway = math.sin(a.phase + a.age * 2.2) * a.sway_amp
            gust_dx = 68.0 if (self.theme == "winter" and now < self.wind_gust_until) else 0.0
            dx = (a.vx + sway + gust_dx) * dt
            dy = a.vy * dt
            a.x += dx
            a.y += dy
            self.canvas.move(a.cid, dx, dy)
            if a.kind != "rain":
                t = a.age / a.life
                # Soft fade-in + fade-out across ramp
                if t > 0.72:
                    idx = min(len(a.ramp) - 1, int(((t - 0.72) / 0.28) * len(a.ramp)))
                else:
                    idx = 0 if len(a.ramp) < 2 else 1
                if a.kind == "sonar_ring":
                    self.canvas.itemconfigure(a.cid, outline=a.ramp[idx])
                else:
                    self.canvas.itemconfigure(a.cid, fill=a.ramp[idx])
            alive_a.append(a)
        self.ambient = alive_a

        alive_r = []
        for r in self.rings:
            r.age += dt
            if r.age >= r.life:
                self.canvas.delete(r.ring_id)
                for rid in r.rune_ids:
                    self.canvas.delete(rid)
                continue
            t = r.age / r.life
            ease = 1.0 - (1.0 - t) * (1.0 - t)
            rad = 6.0 + (r.max_r - 6.0) * ease
            self.canvas.coords(r.ring_id, r.cx - rad, r.cy - rad, r.cx + rad, r.cy + rad)
            col = r.ramp[min(len(r.ramp) - 1, int(t * len(r.ramp)))]
            self.canvas.itemconfigure(r.ring_id, outline=col, width=max(1, round(3.0 * (1.0 - t))))
            if t > 0.62 and r.rune_ids:
                for rid in r.rune_ids:
                    self.canvas.delete(rid)
                r.rune_ids.clear()
            elif r.rune_ids:
                for rid in r.rune_ids:
                    ctype = self.canvas.type(rid)
                    if ctype in ("polygon", "oval"):
                        self.canvas.itemconfigure(rid, outline=col)
                    else:
                        self.canvas.itemconfigure(rid, fill=col)
            alive_r.append(r)
        self.rings = alive_r

        alive_s = []
        s_ramp = self.cfg["slash_ramp"]
        for s in self.slashes:
            s.age += dt
            if s.age >= s.life:
                self.canvas.delete(s.cid)
                continue
            t = s.age / s.life
            self.canvas.itemconfigure(s.cid, fill=s_ramp[min(len(s_ramp) - 1, int(t * len(s_ramp)))])
            alive_s.append(s)
        self.slashes = alive_s

        # Update rare cinematic world events
        alive_ev = []
        for ev in self.events:
            ev.age += dt
            if ev.age >= ev.life:
                for cid in ev.cids:
                    self.canvas.delete(cid)
                continue
            t = ev.age / ev.life
            if ev.kind == "berserk_awakening":
                # Menacing pulse -> fade through deep crimson -> ash!
                col = self.cfg["ring_ramp"][min(4, int(max(0.0, (t - 0.35) / 0.65) * 5))] if t > 0.35 else ("#FF384B" if int(ev.age * 10) % 2 == 0 else "#D61F32")
                for cid in ev.cids:
                    ct = self.canvas.type(cid)
                    if ct in ("oval", "polygon"):
                        # Keep eyes filled crimson, rings/brand outlined
                        if self.canvas.itemcget(cid, "fill"):
                            self.canvas.itemconfigure(cid, fill=col, outline=col)
                        else:
                            self.canvas.itemconfigure(cid, outline=col)
                    else:
                        self.canvas.itemconfigure(cid, fill=col)
            elif ev.kind == "winter_aurora":
                # Rotate inner frost mandala + gentle shimmer on aurora arc
                ang = ev.age * 0.9
                r = ev.extra.get("r", 56.0)
                for k in range(6):
                    a = ang + k * (math.pi / 3.0)
                    self.canvas.coords(ev.cids[2 + k], ev.cx, ev.cy, ev.cx + math.cos(a) * r, ev.cy + math.sin(a) * r)
                hpts = []
                for k in range(6):
                    a = ang + k * (math.pi / 3.0)
                    hpts.extend((ev.cx + math.cos(a) * (r * 0.52), ev.cy + math.sin(a) * (r * 0.52)))
                self.canvas.coords(ev.cids[8], *hpts)
                if t > 0.65:
                    col = self.cfg["ring_ramp"][min(4, int(((t - 0.65) / 0.35) * 5))]
                    for cid in ev.cids:
                        if self.canvas.type(cid) == "polygon":
                            self.canvas.itemconfigure(cid, outline=col)
                        else:
                            self.canvas.itemconfigure(cid, fill=col)
            elif ev.kind == "dd_beacon":
                col = self.cfg["ring_ramp"][min(4, int(t * 5))]
                for cid in ev.cids:
                    if self.canvas.type(cid) == "oval":
                        self.canvas.itemconfigure(cid, outline=col)
                    else:
                        self.canvas.itemconfigure(cid, fill=col)
            elif ev.kind == "leshy_eyes":
                # Haunting blink around t in [0.40, 0.54], slow vanish after 0.78
                if 0.40 < t < 0.54:
                    ey_h = 1.5
                elif t > 0.78:
                    ey_h = max(1.0, 13.0 * (1.0 - (t - 0.78) / 0.22))
                else:
                    ey_h = 13.0
                for idx_eye, dx in enumerate((-48, 48)):
                    ex, ey = ev.cx + dx, ev.cy
                    self.canvas.coords(ev.cids[idx_eye * 3], ex - 24, ey - ey_h, ex + 24, ey + ey_h)
                    sr_y = min(9.0, ey_h * 0.75)
                    self.canvas.coords(ev.cids[idx_eye * 3 + 1], ex - 11, ey - sr_y, ex + 11, ey + sr_y)
                    pr_y = min(6.0, ey_h * 0.55)
                    self.canvas.coords(ev.cids[idx_eye * 3 + 2], ex - 5, ey - pr_y, ex + 5, ey + pr_y)
                if t > 0.75:
                    col = self.cfg["ring_ramp"][min(4, int(((t - 0.75) / 0.25) * 5))]
                    self.canvas.itemconfigure(ev.cids[6], outline=col)
                    self.canvas.itemconfigure(ev.cids[7], outline=col)
            elif ev.kind == "doom_seal":
                ang = ev.age * 1.15
                r1, r2 = ev.extra.get("r1", 78.0), ev.extra.get("r2", 52.0)
                p1, p2 = [], []
                for k in range(8):
                    a1, a2 = ang + k * (math.pi / 4.0), -ang * 1.3 + k * (math.pi / 4.0)
                    p1.extend((ev.cx + math.cos(a1) * r1, ev.cy + math.sin(a1) * r1))
                    p2.extend((ev.cx + math.cos(a2) * r2, ev.cy + math.sin(a2) * r2))
                self.canvas.coords(ev.cids[0], *p1)
                self.canvas.coords(ev.cids[1], *p2)
                if t > 0.65:
                    col = self.cfg["ring_ramp"][min(4, int(((t - 0.65) / 0.35) * 5))]
                    for cid in ev.cids[:3]:
                        self.canvas.itemconfigure(cid, outline=col)
                    for cid in ev.cids[3:]:
                        self.canvas.itemconfigure(cid, fill=col, outline=col)
            elif ev.kind == "tva_branch":
                if 0.45 < t < 0.62:
                    # Flash rogue branch red/gold before pruning!
                    self.canvas.itemconfigure(ev.cids[2], fill="#FAF0D7" if int(ev.age * 18) % 2 == 0 else "#FF5252")
                elif t >= 0.62:
                    self.canvas.itemconfigure(ev.cids[2], state="hidden")
                if t > 0.78:
                    col = self.cfg["ring_ramp"][min(4, int(((t - 0.78) / 0.22) * 5))]
                    self.canvas.itemconfigure(ev.cids[1], fill=col)
                    self.canvas.itemconfigure(ev.cids[4], fill=col)
            elif ev.kind == "haki_bolt":
                vis = "normal" if (int(ev.age * 24) % 2 == 0) else "hidden"
                for cid in ev.cids:
                    self.canvas.itemconfigure(cid, state=vis)
            elif ev.kind == "shake_fade":
                col = self.cfg["ring_ramp"][min(4, int(t * 5))]
                for cid in ev.cids:
                    ct = self.canvas.type(cid)
                    if ct in ("oval", "polygon", "rectangle"):
                        self.canvas.itemconfigure(cid, outline=col)
                    else:
                        self.canvas.itemconfigure(cid, fill=col)
            elif ev.kind == "shake_spin_hex":
                ang = ev.age * 3.8
                r = ev.extra.get("r", 44.0) * (1.0 + t * 0.35)
                col = self.cfg["ring_ramp"][min(4, int(t * 5))]
                for k in range(6):
                    a = ang + k * (math.pi / 3.0)
                    self.canvas.coords(ev.cids[k], ev.cx, ev.cy, ev.cx + math.cos(a) * r, ev.cy + math.sin(a) * r)
                    self.canvas.itemconfigure(ev.cids[k], fill=col)
                hpts = []
                for k in range(6):
                    a = ang + k * (math.pi / 3.0)
                    hpts.extend((ev.cx + math.cos(a) * (r * 0.55), ev.cy + math.sin(a) * (r * 0.55)))
                self.canvas.coords(ev.cids[6], *hpts)
                self.canvas.itemconfigure(ev.cids[6], outline=col)
            elif ev.kind == "shake_spin_oct":
                ang = ev.age * 3.4
                r1 = ev.extra.get("r1", 52.0) * (1.0 + t * 0.25)
                r2 = ev.extra.get("r2", 34.0) * (1.0 + t * 0.20)
                col = self.cfg["ring_ramp"][min(4, int(t * 5))]
                p1, p2 = [], []
                for k in range(8):
                    a1, a2 = ang + k * (math.pi / 4.0), -ang * 1.4 + k * (math.pi / 4.0)
                    p1.extend((ev.cx + math.cos(a1) * r1, ev.cy + math.sin(a1) * r1))
                    p2.extend((ev.cx + math.cos(a2) * r2, ev.cy + math.sin(a2) * r2))
                self.canvas.coords(ev.cids[0], *p1)
                self.canvas.coords(ev.cids[1], *p2)
                self.canvas.itemconfigure(ev.cids[0], outline=col)
                self.canvas.itemconfigure(ev.cids[1], outline=col)
            elif ev.kind == "dd_radar_sweep":
                # Smooth 360° infrared sonar scan sweep + flickering rooftop echo dots!
                r = ev.extra.get("r", 96.0)
                ang = ev.age * 7.2
                self.canvas.coords(ev.cids[3], ev.cx, ev.cy, ev.cx + math.cos(ang) * r, ev.cy + math.sin(ang) * r * 0.72)
                self.canvas.coords(ev.cids[4], ev.cx, ev.cy, ev.cx + math.cos(ang - 0.28) * r * 0.92, ev.cy + math.sin(ang - 0.28) * r * 0.66)
                col = self.cfg["ring_ramp"][min(4, int(t * 5))]
                for cid in ev.cids[:3]:
                    self.canvas.itemconfigure(cid, outline=col)
                for cid in ev.cids[5:]:
                    vis = "normal" if (int(ev.age * 16 + cid) % 3 != 0 and t < 0.85) else "hidden"
                    self.canvas.itemconfigure(cid, state=vis)
            elif ev.kind == "scroll_fade":
                vy = ev.extra.get("vy", 60.0)
                dy = vy * dt
                col = self.cfg["ring_ramp"][min(4, int(t * 5))]
                for cid in ev.cids:
                    self.canvas.move(cid, 0, dy)
                    if t > 0.55:
                        ct = self.canvas.type(cid)
                        if ct in ("oval", "polygon", "rectangle", "arc"):
                            self.canvas.itemconfigure(cid, outline=col)
                        else:
                            self.canvas.itemconfigure(cid, fill=col)
            elif ev.kind == "vortex_eclipse":
                r = ev.extra.get("r", 68.0) * (0.85 + 0.30 * math.sin(min(1.0, t * 1.4) * math.pi * 0.5))
                ang = ev.age * 2.4
                col = self.cfg["ring_ramp"][min(4, int(max(0.0, (t - 0.45) / 0.55) * 5))] if t > 0.45 else "#FF384B"
                self.canvas.coords(ev.cids[0], ev.cx - r, ev.cy - r, ev.cx + r, ev.cy + r)
                self.canvas.itemconfigure(ev.cids[0], outline=col)
                for k in range(8):
                    a = ang + k * (math.tau / 8.0)
                    fl = r * (1.12 + 0.18 * math.sin(ev.age * 10 + k))
                    self.canvas.coords(ev.cids[2 + k], ev.cx + math.cos(a) * r * 0.72, ev.cy + math.sin(a) * r * 0.72, ev.cx + math.cos(a) * fl, ev.cy + math.sin(a) * fl)
                    self.canvas.itemconfigure(ev.cids[2 + k], fill=col)
                if t > 0.70:
                    self.canvas.itemconfigure(ev.cids[1], outline=col, fill="")
            elif ev.kind == "vortex_mandala":
                r = ev.extra.get("r", 68.0) * (0.82 + 0.36 * t)
                ang = ev.age * 2.2
                col = self.cfg["ring_ramp"][min(4, int(max(0.0, (t - 0.5) / 0.5) * 5))] if t > 0.5 else "#8CF6FA"
                h1, h2 = [], []
                for k in range(6):
                    a1, a2 = ang + k * (math.pi / 3.0), -ang * 1.3 + k * (math.pi / 3.0)
                    h1.extend((ev.cx + math.cos(a1) * r * 0.92, ev.cy + math.sin(a1) * r * 0.92))
                    h2.extend((ev.cx + math.cos(a2) * r * 0.64, ev.cy + math.sin(a2) * r * 0.64))
                    self.canvas.coords(ev.cids[4 + k], ev.cx, ev.cy, ev.cx + math.cos(a1) * r, ev.cy + math.sin(a1) * r)
                    self.canvas.itemconfigure(ev.cids[4 + k], fill=col)
                self.canvas.coords(ev.cids[2], *h1)
                self.canvas.coords(ev.cids[3], *h2)
                for cid in ev.cids[:4]:
                    self.canvas.itemconfigure(cid, outline=col)
            elif ev.kind == "vortex_doom":
                r = ev.extra.get("r", 68.0) * (0.88 + 0.24 * t)
                ang = ev.age * 2.6
                col = self.cfg["ring_ramp"][min(4, int(max(0.0, (t - 0.55) / 0.45) * 5))] if t > 0.55 else "#2ECC71"
                p1, p2, star = [], [], []
                for k in range(8):
                    a1, a2 = ang + k * (math.pi / 4.0), -ang * 1.5 + k * (math.pi / 4.0)
                    p1.extend((ev.cx + math.cos(a1) * r * 0.94, ev.cy + math.sin(a1) * r * 0.94))
                    p2.extend((ev.cx + math.cos(a2) * r * 0.72, ev.cy + math.sin(a2) * r * 0.72))
                    sr = r * (0.50 if k % 2 == 0 else 0.24)
                    star.extend((ev.cx + math.cos(ang * 2 + k * math.pi / 4.0) * sr, ev.cy + math.sin(ang * 2 + k * math.pi / 4.0) * sr))
                self.canvas.coords(ev.cids[2], *p1)
                self.canvas.coords(ev.cids[3], *p2)
                self.canvas.coords(ev.cids[4], *star)
                for cid in ev.cids:
                    self.canvas.itemconfigure(cid, outline=col)
            elif ev.kind == "vortex_sonar":
                r = ev.extra.get("r", 68.0) * (0.85 + 0.35 * t)
                ang = ev.age * 5.8
                col = self.cfg["ring_ramp"][min(4, int(max(0.0, (t - 0.45) / 0.55) * 5))] if t > 0.45 else "#FF5A5F"
                self.canvas.coords(ev.cids[0], ev.cx - r, ev.cy - r, ev.cx + r, ev.cy + r)
                self.canvas.coords(ev.cids[3], ev.cx, ev.cy, ev.cx + math.cos(ang) * r, ev.cy + math.sin(ang) * r)
                self.canvas.coords(ev.cids[4], ev.cx, ev.cy, ev.cx - math.cos(ang) * r, ev.cy - math.sin(ang) * r)
                for cid in ev.cids[:3]:
                    self.canvas.itemconfigure(cid, outline=col)
                for cid in ev.cids[5:]:
                    self.canvas.itemconfigure(cid, state="normal" if int(ev.age * 14 + cid) % 2 == 0 else "hidden")
            elif ev.kind == "vortex_timedoor":
                # Smooth TVA Timedoor horizontal slice-open -> glow -> slice-shut!
                dw = ev.extra.get("dw", 46.0)
                dh = ev.extra.get("dh", 78.0)
                open_u = min(1.0, t / 0.22) if t < 0.72 else max(0.02, (1.0 - t) / 0.28)
                cur_w = max(2.0, dw * open_u)
                self.canvas.coords(ev.cids[0], ev.cx - cur_w, ev.cy - dh, ev.cx + cur_w, ev.cy + dh)
                iw = max(1.0, cur_w - 6.0)
                self.canvas.coords(ev.cids[1], ev.cx - iw, ev.cy - dh + 6, ev.cx + iw, ev.cy + dh - 6)
                for k, cid in enumerate(ev.cids[2:]):
                    sy = ev.cy - dh + 14 + k * ((dh * 2 - 28) / 6.0) + math.sin(ev.age * 12 + k) * 2.5
                    self.canvas.coords(cid, ev.cx - iw + 2, sy, ev.cx + iw - 2, sy)
                    self.canvas.itemconfigure(cid, state="normal" if (open_u > 0.25 and int(ev.age * 18 + k) % 3 != 0) else "hidden")
            elif ev.kind == "vortex_nika":
                r = ev.extra.get("r", 68.0) * (0.85 + 0.30 * t)
                ang = ev.age * 3.0
                for k in range(10):
                    a = ang + k * (math.tau / 10.0)
                    px, py = ev.cx + math.cos(a) * r * 0.84, ev.cy + math.sin(a) * r * 0.84
                    cr = r * 0.24 * max(0.2, 1.0 - max(0.0, (t - 0.55) / 0.45))
                    self.canvas.coords(ev.cids[k], px - cr, py - cr, px + cr, py + cr)
                for idx_b, cid in enumerate(ev.cids[10:]):
                    a = -ang * 1.4 + idx_b * (math.tau / 3.0)
                    jag = math.sin(ev.age * 24 + idx_b) * 0.35
                    self.canvas.coords(cid, ev.cx, ev.cy, ev.cx + math.cos(a + jag) * r * 0.48, ev.cy + math.sin(a + jag) * r * 0.48, ev.cx + math.cos(a - jag) * r * 0.86, ev.cy + math.sin(a - jag) * r * 0.86)
                    self.canvas.itemconfigure(cid, state="normal" if int(ev.age * 20 + idx_b) % 2 == 0 else "hidden")
            elif ev.kind == "vortex_leshy":
                r = ev.extra.get("r", 68.0)
                ang = ev.age * 1.8
                for k in range(4):
                    a = ang + k * (math.pi / 2.0)
                    kx, ky = ev.cx + math.cos(a) * r * 0.88, ev.cy + math.sin(a) * r * 0.88
                    self.canvas.coords(ev.cids[6 + k], kx - 7, ky - 10, kx + 7, ky + 10)
                # Eerie Leshy blink around mid-life
                ey_h = 1.5 if (0.44 < t < 0.56) else (9.0 * max(0.1, 1.0 - max(0.0, (t - 0.72) / 0.28)))
                self.canvas.coords(ev.cids[2], ev.cx - 26, ev.cy - ey_h, ev.cx - 6, ev.cy + ey_h)
                self.canvas.coords(ev.cids[3], ev.cx + 6, ev.cy - ey_h, ev.cx + 26, ev.cy + ey_h)
                if t > 0.70:
                    col = self.cfg["ring_ramp"][min(4, int(((t - 0.70) / 0.30) * 5))]
                    self.canvas.itemconfigure(ev.cids[0], outline=col, fill="")
                    self.canvas.itemconfigure(ev.cids[1], outline=col)
            elif ev.kind == "vortex_mortal":
                # Rapid sumi-e Crimson Mortal Blade spin!
                spin = ev.age * 320.0
                col = self.cfg["ring_ramp"][min(4, int(max(0.0, (t - 0.5) / 0.5) * 5))] if t > 0.5 else None
                self.canvas.itemconfigure(ev.cids[0], start=(spin % 360))
                self.canvas.itemconfigure(ev.cids[1], start=((120 - spin * 1.25) % 360))
                self.canvas.itemconfigure(ev.cids[2], start=((240 + spin * 1.6) % 360))
                self.canvas.itemconfigure(ev.cids[3], start=((45 - spin * 0.9) % 360))
                if col:
                    for cid in ev.cids:
                        self.canvas.itemconfigure(cid, outline=col)
            elif ev.kind == "vortex_elden":
                # Gently expanding, luminous Elden Ring & Dark Moon convergence!
                sc = 0.86 + 0.22 * math.sin(min(1.0, t * 1.3) * math.pi * 0.5)
                r = ev.extra.get("r", 68.0) * sc
                self.canvas.coords(ev.cids[0], ev.cx - r, ev.cy - r, ev.cx + r, ev.cy + r)
                self.canvas.coords(ev.cids[4], ev.cx, ev.cy - r * 1.12, ev.cx, ev.cy + r * 1.12)
                if t > 0.60:
                    col = self.cfg["ring_ramp"][min(4, int(((t - 0.60) / 0.40) * 5))]
                    for cid in ev.cids:
                        ct = self.canvas.type(cid)
                        if ct in ("oval", "arc"):
                            self.canvas.itemconfigure(cid, outline=col)
                        else:
                            self.canvas.itemconfigure(cid, fill=col)
            alive_ev.append(ev)
        self.events = alive_ev

        # Animate bespoke 25-second Cataclysm Aftermath storm phenomena!
        if self.cataclysm_fx:
            alive_cf = []
            for cf in self.cataclysm_fx:
                cf.age += dt
                if cf.age >= cf.life:
                    for cid in cf.cids:
                        self.canvas.delete(cid)
                    continue
                t = cf.age / cf.life
                if cf.kind == "drift":
                    dx, dy = cf.vx * dt, cf.vy * dt
                    cf.x += dx
                    cf.y += dy
                    for cid in cf.cids:
                        self.canvas.move(cid, dx, dy)
                    if t > 0.65:
                        col = cf.ramp[min(len(cf.ramp) - 1, int(((t - 0.65) / 0.35) * len(cf.ramp)))]
                        self.canvas.itemconfigure(cf.cids[0], fill=col)
                elif cf.kind == "swirl":
                    dx = (cf.vx + math.sin(cf.phase + cf.age * 5.2) * 58.0) * dt
                    dy = cf.vy * dt
                    cf.x += dx
                    cf.y += dy
                    for cid in cf.cids:
                        self.canvas.move(cid, dx, dy)
                    if t > 0.60:
                        col = cf.ramp[min(len(cf.ramp) - 1, int(((t - 0.60) / 0.40) * len(cf.ramp)))]
                        self.canvas.itemconfigure(cf.cids[0], fill=col)
                elif cf.kind == "glitch_bar":
                    dx = cf.vx * dt
                    cf.x += dx
                    self.canvas.move(cf.cids[0], dx, 0.0)
                    col = cf.ramp[min(len(cf.ramp) - 1, int(t * len(cf.ramp)))]
                    self.canvas.itemconfigure(cf.cids[0], fill=col)
                elif cf.kind == "flash_bolt":
                    if t > 0.35:
                        col = cf.ramp[min(len(cf.ramp) - 1, int(((t - 0.35) / 0.65) * len(cf.ramp)))]
                        for cid in cf.cids:
                            self.canvas.itemconfigure(cid, fill=col)
                elif cf.kind == "cabin_eyes":
                    # Eerie blink-open -> stare -> blink-shut eyelids!
                    if t < 0.14:
                        open_f = t / 0.14
                    elif t > 0.82:
                        open_f = max(0.05, (1.0 - t) / 0.18)
                    else:
                        open_f = 1.0
                    ew = cf.extra.get("ew", 13.0)
                    eh = cf.extra.get("eh", 7.0) * open_f
                    sep = cf.extra.get("sep", 19.0)
                    x, y = cf.x, cf.y
                    self.canvas.coords(cf.cids[0], x - sep - ew, y - eh, x - sep + ew, y + eh)
                    self.canvas.coords(cf.cids[1], x + sep - ew, y - eh, x + sep + ew, y + eh)
                    self.canvas.coords(cf.cids[2], x - sep - 2.5, y - eh * 0.78, x - sep + 2.5, y + eh * 0.78)
                    self.canvas.coords(cf.cids[3], x + sep - 2.5, y - eh * 0.78, x + sep + 2.5, y + eh * 0.78)
                alive_cf.append(cf)
            self.cataclysm_fx = alive_cf

        if self.toast_ids and now >= self.toast_expire_t:
            self._clear_toast()

    def _tick(self):
        if not self.running:
            return

        now = time.perf_counter()
        dt = min(0.05, now - self.last_tick_t)
        self.last_tick_t = now

        if not self._check_stop_and_hotkeys():
            return

        # Drain thread-safe tray command queue strictly on the main Tk thread (prevents Tcl alloc crashes!)
        while True:
            try:
                cmd = self.tray_cmd_q.get_nowait()
            except queue.Empty:
                break
            self._handle_tray_cmd(cmd)
            if not self.running:
                return

        # Smart Fullscreen Game & Video Auto-Pause (NEVER self-cancels our own World Crisis Takeover!)
        crisis_running = bool(self.alpha_stage and self.alpha_stage.crisis.is_active())
        if self.autopause_enabled and not self.self_test and not crisis_running and (now - self.last_fs_check_t) >= 1.5:
            self.last_fs_check_t = now
            fs_busy = is_fullscreen_busy()
            if fs_busy and not self.fullscreen_paused:
                self.fullscreen_paused = True
                if self.swapper:
                    self.swapper.set_pressed(False)
                self._clear_all_vfx()
                self._clear_toast()
                if self.alpha_stage:
                    self.alpha_stage.clear_transient()
                    self.alpha_stage.crisis.cancel()
                    self.alpha_stage.aftermath.cancel()
                    self.alpha_stage.set_corners_hidden(True)
                    self.alpha_stage.horizon.set_paused(True)
                    self.alpha_stage.taskbar.set_paused(True)
                self._end_cataclysm_all()
                self._ensure_hidden()
            elif not fs_busy and self.fullscreen_paused:
                self.fullscreen_paused = False
                self.last_mx, self.last_my = self._get_cursor_local()
                if self.alpha_stage and not self.paused:
                    if self.corner_frame_enabled:
                        self.alpha_stage.set_corners_hidden(False)
                    self.alpha_stage.horizon.set_paused(False)
                    self.alpha_stage.taskbar.set_paused(False)
                self._sync_ambient_audio()
                if self.ambient_enabled and not self.paused:
                    for _ in range(min(6, INTENSITY_CFG[self.intensity]["max_amb"])):
                        self._spawn_ambient_item(preseed=True)

        effective_paused = self.paused or self.fullscreen_paused
        # Clear expired Forbidden Overdrive cleanly (keep stage/seal implicit — no cluttered top pill!)
        if now >= self.ritual_overdrive_until and self.ritual_overdrive_tier > 0:
            self.ritual_overdrive_tier = 0
            self.ritual_overdrive_until = 0.0

        lbtn = False
        if not effective_paused:
            mx, my = self._get_cursor_local()

            # Fallback volume key poll only if tray LL hook isn't active
            hook_active = bool(self.tray and getattr(self.tray, "hhook", None))
            if not hook_active and self.vol_hud_enabled and self.alpha_stage and not self.self_test and (now - self.last_vol_trigger_t) >= 0.08:
                if (self.user32.GetAsyncKeyState(VK_VOLUME_UP) & 1) or (self.user32.GetAsyncKeyState(VK_VOLUME_DOWN) & 1) or (self.user32.GetAsyncKeyState(VK_VOLUME_MUTE) & 1):
                    self.last_vol_trigger_t = now
                    pct, mut = ao.get_system_volume()
                    self.alpha_stage.show_volume_hud(pct, mut)

            # Catch ALL external volume changes too (taskbar Quick Settings slider, wheel-over-speaker, Bluetooth headset!)
            if self.vol_hud_enabled and self.alpha_stage and self.vol_watcher and not self.self_test and (now - self.last_vol_poll_t) >= 0.14:
                self.last_vol_poll_t = now
                cur_vol = self.vol_watcher.read()
                if cur_vol is not None:
                    if self.last_vol_state is not None and cur_vol != self.last_vol_state:
                        ao.suppress_win11_hardware_osd()
                        self.alpha_stage.show_volume_hud(cur_vol[0], cur_vol[1])
                    self.last_vol_state = cur_vol

            # Themed Screen Brightness Bar HUD (0.03ms \\.\LCD IOCTL; auto-silenced during our own Crisis backlight FX!)
            if self.brightness_hud_enabled and self.alpha_stage and not self.self_test and (now - self.last_bright_check_t) >= 0.12:
                self.last_bright_check_t = now
                if ao.backlight_is_overriding():
                    self.last_brightness = None
                else:
                    cur_br = ao.get_screen_brightness()
                    if cur_br is not None:
                        if self.last_brightness is not None and cur_br != self.last_brightness:
                            ao.suppress_win11_hardware_osd()
                            self.root.after(120, ao.suppress_win11_hardware_osd)
                            self.alpha_stage.show_brightness_hud(cur_br)
                        self.last_brightness = cur_br

            # Stage 2 Corruption / Stage 3 Breach / 25s Curse Aftermath telemetry + tactile peak cursor magnetic pull!
            if self.alpha_stage and not self.self_test:
                if self.alpha_stage.crisis.is_active() and self.alpha_stage.crisis.stage == 3:
                    s3_tel = {
                        "berserk": "SOUL CLAIMED // ECLIPSE",
                        "winter": "FROZEN SOLID // LONG NIGHT",
                        "doom": "KNEEL BEFORE DOOM",
                        "daredevil": "WORLD ON FIRE // BLINDED",
                        "tva": "BRANCH PRUNED // RESET",
                        "onepiece": "SKY SPLIT // GEAR 5",
                        "inscryption": "PHOTO TAKEN // MISPLAY",
                        "sekiro": "SHURA AWAKENED",
                        "eldenring": "MAY CHAOS TAKE THE WORLD",
                    }.get(self.theme, "WORLD CRISIS ACTIVE")
                    self.alpha_stage.taskbar.set_telemetry_override(s3_tel, True)
                    el_c = now - self.alpha_stage.crisis.t0
                    if 1.1 <= el_c <= 2.9 and (now - self.last_pull_t) >= 0.032:
                        self.last_pull_t = now
                        sw_c, sh_c = self.vw // 2 + self.vx, self.vh // 2 + self.vy
                        px_s, py_s = mx + self.vx, my + self.vy
                        dx_p, dy_p = sw_c - px_s, sh_c - py_s
                        dist_p = math.hypot(dx_p, dy_p)
                        tremor_x = random.randint(-3, 3)
                        tremor_y = random.randint(-3, 3)
                        if dist_p > 26.0:
                            step_p = 5.5 if self.theme == "winter" else 7.8
                            nx_s = int(px_s + (dx_p / dist_p) * step_p + tremor_x)
                            ny_s = int(py_s + (dy_p / dist_p) * step_p + tremor_y)
                        else:
                            nx_s = int(px_s + tremor_x)
                            ny_s = int(py_s + tremor_y)
                        self.user32.SetCursorPos(nx_s, ny_s)
                elif now < self.curse_until:
                    rem_c = max(1, int(math.ceil(self.curse_until - now)))
                    curse_tag = {
                        "berserk": "BRANDED",
                        "winter": "FROSTBITTEN",
                        "doom": "SUBJUGATED",
                        "daredevil": "SHAKEN",
                        "tva": "PRUNED",
                        "onepiece": "EXHAUSTED",
                        "inscryption": "INSCRIBED",
                        "sekiro": "DRAGONROT",
                        "eldenring": "MADNESS",
                    }.get(self.theme, "CURSED")
                    self.alpha_stage.taskbar.set_telemetry_override(f"{curse_tag} · {rem_c}s", True)
                elif self.ritual_overdrive_tier >= 2 and now < self.ritual_overdrive_until:
                    s2_tel = {
                        "berserk": "BEHELIT WEEPS",
                        "winter": "FROST CREEPING",
                        "doom": "LATVERIAN LOCK",
                        "daredevil": "HEARTBEAT RISING",
                        "tva": "REDLINE NEXUS",
                        "onepiece": "DRUMS POUNDING",
                        "inscryption": "TWO CANDLES OUT",
                        "sekiro": "SHURA STIRRING",
                        "eldenring": "FRENZY RISING",
                    }.get(self.theme, "UNSTABLE")
                    self.alpha_stage.taskbar.set_telemetry_override(s2_tel, True)
                else:
                    self.alpha_stage.taskbar.set_telemetry_override("", False)

            # Action Lore Banner: Recycle Bin Emptied (0% CPU check every 1.2s!)
            if self.action_banners_enabled and self.alpha_stage and not self.self_test and (now - self.last_recycle_check_t) >= 1.2:
                self.last_recycle_check_t = now
                cur_rb = ao.get_recycle_bin_count()
                if self.last_recycle_count > 0 and cur_rb == 0:
                    st = ao.WORLD_UI_STYLES.get(self.theme, ao.WORLD_UI_STYLES["berserk"])
                    self.alpha_stage.show_lore_banner(st["bin_title"], st["bin_sub"], hold=1.9)
                self.last_recycle_count = cur_rb

            # Now-Playing Media HUD: detects Spotify / YouTube / VLC track changes + Media keys!
            if self.media_hud_enabled and self.alpha_stage and not self.self_test:
                media_key_hit = (
                    (self.user32.GetAsyncKeyState(VK_MEDIA_NEXT) & 1)
                    or (self.user32.GetAsyncKeyState(VK_MEDIA_PREV) & 1)
                    or (self.user32.GetAsyncKeyState(VK_MEDIA_PLAY_PAUSE) & 1)
                )
                if media_key_hit or (now - self.last_media_check_t) >= 2.2:
                    self.last_media_check_t = now
                    cur_m = ao.detect_now_playing()
                    if cur_m and (media_key_hit or cur_m != self.last_media_key):
                        self.alpha_stage.show_media_hud(cur_m[0], cur_m[1], cur_m[2])
                    self.last_media_key = cur_m

            # Laptop Battery & Charger Lore Alerts (checked every 2.5s, 0% CPU!)
            if self.battery_hud_enabled and self.alpha_stage and self.has_battery and not self.self_test and (now - self.last_bat_check_t) >= 2.5:
                self.last_bat_check_t = now
                _hb, ac_on, pct = ao.get_battery_status()
                pl = ao.WORLD_POWER_LORE.get(self.theme, ao.WORLD_POWER_LORE["eldenring"])
                if ac_on and not self.last_ac_online:
                    self.low_bat_warned = False
                    self.crit_bat_warned = False
                    self.alpha_stage.show_lore_banner(pl[0], f"{pl[1]}  ·  {pct}%", hold=2.0)
                    self._play_focus_chime()
                elif not ac_on and self.last_ac_online:
                    self.alpha_stage.show_lore_banner(pl[2], f"BATTERY RESERVE  ·  {pct}%", hold=1.7)
                elif not ac_on and pct <= 10 and not self.crit_bat_warned:
                    self.crit_bat_warned = True
                    self.alpha_stage.show_lore_banner(pl[3], f"{pl[4]}  ·  {pct}%", hold=2.6)
                    self._play_focus_chime()
                elif not ac_on and pct <= 20 and not self.low_bat_warned:
                    self.low_bat_warned = True
                    self.alpha_stage.show_lore_banner(pl[3], f"{pl[4]}  ·  {pct}%", hold=2.2)
                self.last_ac_online = ac_on
                self.last_bat_pct = pct

            # Focus / Bonfire Rest Timer completion check
            if self.focus_end_t > 0 and now >= self.focus_end_t:
                self.focus_end_t = 0.0
                if self.focus_prev_intensity:
                    self.intensity = self.focus_prev_intensity
                    self.focus_prev_intensity = None
                if self.alpha_stage:
                    fl = ao.WORLD_FOCUS_LORE.get(self.theme, ao.WORLD_FOCUS_LORE["eldenring"])
                    self.alpha_stage.show_lore_banner(fl[3], fl[4], hold=3.2)
                self._play_focus_chime()

            if self.cursor_vfx_enabled:
                dist = math.hypot(mx - self.last_mx, my - self.last_my)
                if dist >= MOVE_THRESHOLD_PX and (now - self.last_spawn_t) >= SPAWN_COOLDOWN_S:
                    if now < self.curse_until:
                        poss_now = bool(self.alpha_stage and self.alpha_stage.aftermath.is_possession_active())
                        if poss_now and self.theme == "daredevil":
                            # Daredevil Blinded Sonar-Only Mode: mouse movement emits bright crimson radar rings piercing pitch blackness!
                            if len(self.rings) < MAX_RINGS and (now - self.last_poss_fx_t) >= 0.09:
                                self.last_poss_fx_t = now
                                rid = self.canvas.create_oval(mx - 8, my - 8, mx + 8, my + 8, outline="#FF3B44", width=2)
                                self.rings.append(ShockRing(rid, [], float(mx), float(my), max_r=185.0, life=0.68, ramp=self.cfg["ring_ramp"]))
                        elif poss_now and self.theme == "winter" and dist > 6.0 and (now - self.last_poss_fx_t) >= 0.036:
                            # Winter Frozen Cursor Drag: subtle 38% icy pull-back resistance (100% escapable & Esc cancels!)
                            self.last_poss_fx_t = now
                            fx = int(self.last_mx + (mx - self.last_mx) * 0.62) + self.vx
                            fy = int(self.last_my + (my - self.last_my) * 0.62) + self.vy
                            self.user32.SetCursorPos(fx, fy)
                            mx, my = fx - self.vx, fy - self.vy
                        # 25s Living Cataclysm Aftermath: unstable crackling world-storm trail sparks!
                        for k_c in range(2):
                            ang_c = random.uniform(0.0, math.tau)
                            spd_c = random.uniform(35.0, 95.0)
                            self._spawn_particle(
                                mx + random.uniform(-6, 6), my + random.uniform(-6, 6),
                                math.cos(ang_c) * spd_c, math.sin(ang_c) * spd_c,
                                random.uniform(2.8, 4.8), random.uniform(0.40, 0.68),
                                secondary=(k_c == 1),
                            )
                    else:
                        self._spawn_trail(self.last_mx, self.last_my, mx, my, dist)
                    # Unmistakable Forbidden Overdrive visual reward (Stage 1 = 2X luminous surge, Stage 2 = 3X unstable crackle!)
                    if now < self.ritual_overdrive_until and self.ritual_overdrive_tier > 0:
                        tier = self.ritual_overdrive_tier
                        for idx_o in range(2 * tier):
                            ang = random.uniform(0, math.tau)
                            spd = random.uniform(45.0, 105.0 * tier * 0.65)
                            self._spawn_particle(
                                mx + random.uniform(-8, 8), my + random.uniform(-8, 8),
                                math.cos(ang) * spd, math.sin(ang) * spd,
                                random.uniform(3.2, 5.4), random.uniform(0.45, 0.72),
                                secondary=(idx_o % 2 == 0),
                            )
                        if tier >= 2 and len(self.rings) < MAX_RINGS and random.random() < 0.22:
                            rid = self.canvas.create_oval(mx - 5, my - 5, mx + 5, my + 5, outline=self.cfg["ring_ramp"][0], width=2)
                            self.rings.append(ShockRing(rid, [], float(mx), float(my), max_r=36.0, life=0.34, ramp=self.cfg["ring_ramp"]))
                    if self.shake_enabled:
                        self._check_mouse_shake(mx, my, now)
                    if self.circle_vortex_enabled:
                        self._check_mouse_circle(mx, my, now)
                    self.last_mx, self.last_my = mx, my
                    self.last_spawn_t = now
                    self.last_move_t = now
                elif (now - self.last_move_t) >= 0.35:
                    self.shake_dir = 0
                    self.shake_anchor_x = mx
                    self.shake_anchor_y = my
                    od_active = (now < self.ritual_overdrive_until and self.ritual_overdrive_tier > 0)
                    idle_gap = 0.24 if od_active else 0.42
                    if (self.idle_aura_enabled or od_active) and (now - self.last_idle_spawn_t) >= idle_gap:
                        self._spawn_idle_aura_mote(mx, my)
                        if od_active and len(self.rings) < MAX_RINGS:
                            rid = self.canvas.create_oval(mx - 6, my - 6, mx + 6, my + 6, outline=self.cfg["ring_ramp"][0 if self.ritual_overdrive_tier >= 2 else 1], width=2)
                            self.rings.append(ShockRing(rid, [], float(mx), float(my), max_r=30.0 + 12.0 * self.ritual_overdrive_tier, life=0.45, ramp=self.cfg["ring_ramp"]))
                        self.last_idle_spawn_t = now

                lbtn = self._key_down(VK_LBUTTON)
                if lbtn and not self.prev_lbtn:
                    if self.swapper:
                        self.swapper.set_pressed(True)
                    self.hold_age = 0.0
                    self._spawn_left_click_burst(mx, my)
                    # Amplified multi-ring click shockwave + etched lingering rune mark during Forbidden Overdrive!
                    if now < self.ritual_overdrive_until and self.ritual_overdrive_tier > 0:
                        tier = self.ritual_overdrive_tier
                        self._spawn_overdrive_etch(mx, my, tier)
                        for r_idx in range(tier):
                            if len(self.rings) < MAX_RINGS:
                                rid = self.canvas.create_oval(mx - 8, my - 8, mx + 8, my + 8, outline=self.cfg["rclick_ramp"][0], width=3)
                                self.rings.append(ShockRing(rid, [], float(mx), float(my), max_r=68.0 + r_idx * 26.0, life=0.48 + r_idx * 0.12, ramp=self.cfg["rclick_ramp"]))
                        for k in range(6 * tier):
                            ang = (k / float(6 * tier)) * math.tau
                            spd = random.uniform(75.0, 145.0)
                            self._spawn_particle(mx, my, math.cos(ang) * spd, math.sin(ang) * spd, random.uniform(3.2, 5.2), 0.55, secondary=(k % 2 == 0))
                    self._update_hold_seal(mx, my, dt)
                elif lbtn:
                    self._update_hold_seal(mx, my, dt)
                elif not lbtn and self.prev_lbtn:
                    if self.swapper:
                        self.swapper.set_pressed(False)
                    self._clear_hold_seal()
                    self._spawn_release_pop(mx, my)
                self.prev_lbtn = lbtn

                rbtn = self._key_down(VK_RBUTTON)
                if rbtn and not self.prev_rbtn:
                    self._spawn_right_click_burst(mx, my)
                self.prev_rbtn = rbtn

                mbtn = self._key_down(VK_MBUTTON)
                if mbtn and not self.prev_mbtn:
                    self._spawn_middle_click_flourish(mx, my)
                self.prev_mbtn = mbtn

                # Power-Mode Typing VFX: True Edge-Triggered Real Letter Typing (Zero Hold-Repeat / Backspace Spam!)
                if self.kb_sparks_enabled:
                    ctrl_dn = self._key_down(VK_CONTROL)
                    alt_dn = self._key_down(VK_MENU)
                    fresh_vk = None
                    for vk in TRACKED_TYPE_VKS:
                        is_dn = self._key_down(vk)
                        was_dn = self.prev_keys_down.get(vk, False)
                        self.prev_keys_down[vk] = is_dn
                        if is_dn and not was_dn and fresh_vk is None:
                            fresh_vk = vk

                    if fresh_vk is not None and not ctrl_dn and not alt_dn and (now - self.last_kb_spark_t) > 0.035:
                        self.last_kb_spark_t = now
                        caret = ao.get_typing_caret_pos() if HAS_ALPHA else None
                        tx, ty = (caret[0] - self.vx, caret[1] - self.vy) if caret else (mx, my)

                        if fresh_vk == VK_RETURN:
                            # Signature Line-Finish Burst on Enter (does NOT inflate letter streak!)
                            self._spawn_left_click_burst(tx, ty)
                        elif fresh_vk == VK_BACK:
                            # Backspace reduces streak rather than boosting it + emits contrasting shatter
                            self.typing_combo = max(0, self.typing_combo - 1)
                            for _ in range(3):
                                ang = random.uniform(-math.pi, 0.0)
                                spd = random.uniform(35, 78)
                                self._spawn_particle(tx, ty, math.cos(ang) * spd, math.sin(ang) * spd, random.uniform(2.6, 4.4), random.uniform(0.32, 0.55), secondary=True)
                        else:
                            # Real printable letter / digit / space typed -> advance streak (boosted by Forbidden Overdrive!)
                            boost = (1 + self.ritual_overdrive_tier) if now < self.ritual_overdrive_until else 1
                            if (now - self.last_type_combo_t) <= 2.2:
                                self.typing_combo += boost
                            else:
                                self.typing_combo = boost
                            self.last_type_combo_t = now

                            n_sparks = 3 if self.typing_combo >= 30 else (2 if self.typing_combo >= 12 else 1)
                            for _ in range(n_sparks):
                                self._spawn_particle(
                                    tx + random.uniform(-8, 8),
                                    ty + random.uniform(-8, 8),
                                    random.uniform(-42, 42),
                                    random.uniform(-62, -16),
                                    random.uniform(2.4, 4.3),
                                    random.uniform(0.32, 0.58),
                                    secondary=(random.random() < 0.45),
                                )
                            od_now = (now < self.ritual_overdrive_until and self.ritual_overdrive_tier > 0)
                            min_show = 3 if od_now else 6
                            if self.alpha_stage and self.typing_combo >= min_show and not self.in_study_app:
                                self.alpha_stage.show_combo_hud(self.typing_combo, overdrive=od_now)

                        if self.key_foley_enabled and not self.mute_all_audio and not self.ambient_audio_playing and not self.self_test:
                            kt = WORLDS_DIR / self.theme / "sounds" / "key_tap.wav"
                            if kt.exists():
                                try:
                                    winsound.PlaySound(str(kt), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                                except Exception:
                                    pass

                # Tactile Everyday Micro-Echoes:
                # 1. Ctrl+C crisp cursor glint
                # 2. True Screenshot Captured detection via Clipboard Bitmap sequence (fires ONLY AFTER capture completes!)
                if self.micro_echoes_enabled and not self.self_test:
                    ctrl_dn = self._key_down(VK_CONTROL)
                    alt_dn = self._key_down(VK_MENU)
                    copy_now = ctrl_dn and not alt_dn and self._key_down(VK_C)
                    if copy_now and not self.prev_copy_combo and (now - self.last_echo_t) >= 0.5:
                        self.last_echo_t = now
                        self._spawn_right_click_burst(mx, my)
                    self.prev_copy_combo = copy_now

                    if HAS_ALPHA and (now - self.last_clip_check_t) >= 0.45:
                        self.last_clip_check_t = now
                        c_seq, has_bmp = ao.get_clipboard_image_seq()
                        if c_seq != self.last_clip_seq:
                            self.last_clip_seq = c_seq
                            if has_bmp and (now - self.last_echo_t) >= 1.2:
                                self.last_echo_t = now
                                if self.alpha_stage:
                                    el = ao.WORLD_ECHO_LORE.get(self.theme, ("MEMORY CAPTURED", "SNAPSHOT STORED"))
                                    self.alpha_stage.show_lore_banner(el[0], el[1], hold=1.6)

            # Foreground Context Check (every 0.6s, <0.05ms): Desktop-Only Clock & Immediate Study Sanctuary Auto-Calm!
            if HAS_ALPHA and not self.self_test and (now - self.last_fg_check_t) >= 0.6:
                self.last_fg_check_t = now
                fg_exe, is_desk, fg_title = ao.get_foreground_context()
                if fg_exe and fg_exe != "explorer.exe":
                    self.active_fg_app = fg_exe
                now_study = bool(
                    self.study_mode_enabled
                    and (fg_exe in ao.STUDY_APPS or (".pdf" in fg_title))
                )
                if now_study and not self.in_study_app:
                    self.in_study_app = True
                    # Immediately trim ambient particles down to <= 4 quiet edge motes so PDF stays clean right away!
                    while len(self.ambient) > 4:
                        old = self.ambient.pop(0)
                        self.canvas.delete(old.cid)
                    self._show_toast("STUDY SANCTUARY · CALM PDF MODE", self.cfg["toast_fg"], 1.3)
                elif not now_study and self.in_study_app:
                    self.in_study_app = False
                if self.alpha_stage:
                    w_txt = self.weather_str if self.weather_clock_enabled else ""
                    is_crisis_clk = bool((self.alpha_stage.crisis.is_active() and self.alpha_stage.crisis.stage == 3) or (now < self.curse_until))
                    is_warn_clk = bool(not is_crisis_clk and self.ritual_overdrive_tier >= 2 and now < self.ritual_overdrive_until)
                    q_ov = ao.WORLD_CORRUPT_QUOTES.get(self.theme, "THE DARKNESS CLOSES IN") if is_warn_clk else ""
                    self.alpha_stage.update_desktop_clock(
                        is_desk, effective_paused, weather_str=w_txt, quote_override=q_ov,
                        crisis_mode=is_crisis_clk, warn_mode=is_warn_clk,
                    )

            # Live Weather periodic refresh (every 30 minutes) + Daily Rhythm / Top-of-Hour Moments (every 25s)
            if HAS_ALPHA and not self.self_test:
                if self.weather_clock_enabled and (now - self.last_weather_fetch_t) >= 1800.0:
                    self._trigger_weather_refresh()
                if (now - self.last_rhythm_check_t) >= 25.0:
                    self.last_rhythm_check_t = now
                    lt = time.localtime()
                    h_key = time.strftime("%Y-%m-%d %H", lt)
                    if h_key != self.last_rhythm_hour_key and lt.tm_min <= 2:
                        self.last_rhythm_hour_key = h_key
                        rl = ao.WORLD_RHYTHM_LORE.get(self.theme, ("MIDNIGHT", "DAWN", "DUSK", "HOUR TOLLS"))
                        hr_label = time.strftime("%I:00 %p", lt).lstrip("0")
                        if self.daily_rhythm_enabled and lt.tm_hour in (0, 6, 18) and self.alpha_stage:
                            t_title = rl[0] if lt.tm_hour == 0 else (rl[1] if lt.tm_hour == 6 else rl[2])
                            self.alpha_stage.show_lore_banner(t_title, f"{hr_label}  ·  {rl[3]}", hold=2.5)
                            self._play_focus_chime()
                        elif self.hourly_chime_enabled and self.alpha_stage and not self.in_study_app:
                            self.alpha_stage.show_lore_banner(hr_label, rl[3], hold=1.8)
                            self._play_focus_chime()

            # 25-Second Living Cataclysm Aftermath Storm (transitions directly from Stage-3 Climax, Esc cancels anytime!)
            crisis_now = bool(self.alpha_stage and self.alpha_stage.crisis.is_active())
            if now < self.curse_until and not crisis_now:
                if not self.aftermath_active:
                    self.aftermath_active = True
                    self._poss_triggered_fx = False
                    if HAS_ALPHA:
                        ao.desktop_icons_restore()
                    if self.alpha_stage:
                        self.alpha_stage.aftermath.start(max(2.0, self.curse_until - now))
                    self._start_cataclysm_audio()
                    self.next_cataclysm_surge_t = now + 1.5
                    self.last_cataclysm_spawn_t = now
                    for _ in range(10):
                        self._spawn_cataclysm_item(preseed=True)
                if (now - self.last_cataclysm_spawn_t) >= 0.08:
                    self._spawn_cataclysm_item(preseed=False)
                    self.last_cataclysm_spawn_t = now
                if now >= self.next_cataclysm_surge_t:
                    self._trigger_cataclysm_surge()
                    self.next_cataclysm_surge_t = now + random.uniform(4.8, 6.2)

                # Interactive mid-Cataclysm 4th-Wall Possession triggers (quake / slashes / creeping tendrils!)
                if self.alpha_stage and self.alpha_stage.aftermath.is_possession_active():
                    if not self._poss_triggered_fx:
                        self._poss_triggered_fx = True
                        if self.theme in ("doom", "onepiece", "eldenring", "sekiro"):
                            self._shake_active_window(amp=10)
                            self.alpha_stage.aftermath.pulse_surge(backlight_flicker=True)
                        if self.theme in ("sekiro", "winter", "onepiece", "eldenring"):
                            self._trigger_cataclysm_surge()
                    if self.theme == "berserk" and (now - self.last_poss_fx_t) >= 0.42:
                        self.last_poss_fx_t = now
                        self._spawn_berserk_tendril(mx, my)
            elif self.aftermath_active and now >= self.curse_until:
                self._end_cataclysm_all()
                self.last_fg_check_t = 0.0

            # Full-screen ambient world particles (independent of mouse; capped cleanly in Study Sanctuary!)
            if self.ambient_enabled:
                if self.in_study_app:
                    amb_interval = 1.15
                    max_allowed = 4
                else:
                    icfg = INTENSITY_CFG.get(self.intensity, INTENSITY_CFG["balanced"])
                    base_interval = 0.08 if self.theme == "daredevil" else 0.24
                    amb_interval = base_interval * icfg["interval_mult"]
                    max_allowed = icfg["max_amb"]
                if len(self.ambient) < max_allowed and (now - self.last_ambient_spawn_t) >= amb_interval:
                    self._spawn_ambient_item(preseed=False)
                    self.last_ambient_spawn_t = now
                if self.events_auto_enabled and not self.in_study_app and now >= self.next_event_t:
                    self._trigger_world_event()
                    self.next_event_t = now + random.uniform(28.0, 44.0)
                if now - self.last_topmost_t > 3.5:
                    self._raise_topmost()
                    self.last_topmost_t = now

        tb_active = (self.taskbar_glass_mode != "off" or self.taskbar_rim_enabled or self.taskbar_telemetry_enabled) and not effective_paused
        if self.alpha_stage and (self.alpha_stage.has_active_anims() or (self.audio_horizon_enabled and not effective_paused) or tb_active):
            self.alpha_stage.tick(now, dt)

        has_visuals = bool(self.particles or self.ambient or self.rings or self.slashes or self.events or self.cataclysm_fx or self.hold_ids or self.toast_ids)
        if has_visuals:
            self._update_vfx(dt, now)
            has_visuals = bool(self.particles or self.ambient or self.rings or self.slashes or self.events or self.cataclysm_fx or self.hold_ids or self.toast_ids)

        if not has_visuals:
            self._ensure_hidden()

        # Adaptive frame cadence: 60 FPS for snappy mouse/click/alpha fades, 30 FPS for calm ambient/idle!
        if self.rings or self.slashes or lbtn or (self.alpha_stage and self.alpha_stage.has_active_anims()) or (now - self.last_move_t < 0.65 and self.particles):
            delay = ACTIVE_FRAME_MS
        elif self.ambient or self.particles or self.events:
            delay = AMBIENT_FRAME_MS
        elif effective_paused and not self.toast_ids:
            delay = PAUSED_POLL_MS
        else:
            delay = IDLE_POLL_MS

        self.root.after(delay, self._tick)

    def _schedule_self_test(self):
        cx, cy = self.vw // 2, self.vh // 2
        self.root.after(60, lambda: self._spawn_ambient_item(preseed=True))
        self.root.after(100, self._trigger_world_event)
        self.root.after(140, lambda: self._spawn_idle_aura_mote(cx, cy))
        self.root.after(180, lambda: self._spawn_trail(cx - 40, cy - 20, cx, cy, 45.0))
        self.root.after(220, lambda: self._trigger_shake_surge(cx - 60, cy))
        self.root.after(250, lambda: self._spawn_scroll_vfx(cx + 40, cy, up=True))
        self.root.after(280, lambda: self._trigger_circle_vortex(cx, cy, 66.0))
        self.root.after(320, lambda: self._spawn_left_click_burst(cx, cy))
        self.root.after(360, lambda: self._spawn_middle_click_flourish(cx + 25, cy))
        self.root.after(750, self._clean_exit)

    def _clean_exit(self):
        if not self.running:
            return
        self.running = False
        self._stop_cataclysm_audio()
        if HAS_ALPHA:
            ao.desktop_icons_restore()
            ao.cataclysm_wallpaper_restore()
            ao.backlight_restore()
        if self.ambient_audio_playing:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
            self.ambient_audio_playing = False
        if self.vol_watcher:
            self.vol_watcher.close()
        if self.alpha_stage:
            self.alpha_stage.destroy_all()
        if self.tray:
            self.tray.stop()
        if self.swapper:
            self.swapper.cleanup()
        self._clear_all_vfx()
        self._clear_toast()
        try:
            self.root.quit()
        except Exception:
            pass

    def run(self):
        self.root.mainloop()
        try:
            self.root.destroy()
        except Exception:
            pass


def parse_theme(argv: list[str]) -> str:
    if "--theme" in argv:
        idx = argv.index("--theme")
        if idx + 1 < len(argv) and argv[idx + 1].lower() in THEME_CFG:
            return argv[idx + 1].lower()
    if ACTIVE_THEME_FILE.exists():
        saved = ACTIVE_THEME_FILE.read_text(encoding="utf-8").strip().lower()
        if saved in THEME_CFG:
            return saved
    return "berserk"


def main():
    user32, kernel32 = setup_win32()
    if "--stop" in sys.argv:
        signal_existing_to_stop(kernel32)
        user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, 0)
        return

    try:
        enable_dpi_awareness()
        self_test = "--self-test" in sys.argv
        ambient = "--ambient" in sys.argv
        cursor_vfx = "--no-cursor-vfx" not in sys.argv
        theme = parse_theme(sys.argv)

        mutex = None
        stop_event = None
        if not self_test:
            signal_existing_to_stop(kernel32)
            mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
            stop_event = kernel32.CreateEventW(None, True, False, STOP_EVENT_NAME)
            kernel32.ResetEvent(stop_event)
            _write_pid_file()

        app = CursorVFXOverlay(
            theme, user32, kernel32, stop_event,
            self_test=self_test,
            ambient_enabled=ambient,
            cursor_vfx_enabled=cursor_vfx,
        )
        app.run()
    except Exception:
        (ENGINE_DIR / "vfx_error.log").write_text(traceback.format_exc(), encoding="utf-8")
        raise
    finally:
        if not ("self_test" in locals() and self_test):
            _clear_pid_file()
        if "stop_event" in locals() and stop_event:
            kernel32.CloseHandle(stop_event)
        if "mutex" in locals() and mutex:
            kernel32.CloseHandle(mutex)


if __name__ == "__main__":
    main()
