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
from pathlib import Path
import random
import subprocess
import sys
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
        CMD_IDLE, CMD_KEYS, CMD_SHAKE, CMD_AUTOPAUSE, CMD_SWITCHER, CMD_QUIT,
    )
    HAS_TRAY = True
except Exception:
    HAS_TRAY = False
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
VK_Q = 0x51

# Common typing VKs for lightweight keyboard micro-sparks
TYPING_VKS = (
    0x08, 0x0D, 0x20,
    0x41, 0x42, 0x43, 0x44, 0x45, 0x46, 0x47, 0x48, 0x49, 0x4A, 0x4B, 0x4C, 0x4D,
    0x4E, 0x4F, 0x50, 0x51, 0x52, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59, 0x5A,
)

IMAGE_CURSOR = 2
LR_LOADFROMFILE = 0x0010
OCR_NORMAL = 32512
OCR_HAND = 32649
SPI_SETCURSORS = 0x0057

STOP_EVENT_NAME = "Local\\CursorVFXEngine_StopEvent_v4"
MUTEX_NAME = "Local\\CursorVFXEngine_Mutex_v4"
EVENT_ALL_ACCESS = 0x1F0003
WAIT_OBJECT_0 = 0x00000000

CHROMA_KEY = "#FF00FE"

THEME_CFG = {
    "berserk": {
        "label": "BERSERK VFX",
        "ambient_label": "Rising Crimson Embers & Ash",
        "toast_fg": "#FFD6DA",
        "toast_border": "#E62234",
        "primary_ramp": ("#FF384B", "#D61F32", "#A31621", "#6E0D16", "#38070B"),
        "secondary_ramp": ("#FF8C94", "#E62234", "#99121E", "#5E0B13", "#2E0509"),
        "ring_ramp": ("#FF3044", "#D61F32", "#A31621", "#6E0E17", "#38070B"),
        "rclick_ramp": ("#D61F32", "#A31621", "#6E0E17", "#42080E", "#240407"),
        "slash_ramp": ("#E62234", "#A31621", "#660E16", "#33070B"),
        "hold_outer": "#FF3044",
        "hold_inner": "#FFD6DA",
    },
    "winter": {
        "label": "WINTER VFX",
        "ambient_label": "Falling Snowflakes",
        "toast_fg": "#EBF7FF",
        "toast_border": "#6ECBFF",
        "primary_ramp": ("#FFFFFF", "#E6F5FF", "#B8E4FF", "#6EB5E6", "#365F7D"),
        "secondary_ramp": ("#D6F2FF", "#9AD8FF", "#63B8F2", "#3A7CA8", "#1F445E"),
        "ring_ramp": ("#FFFFFF", "#B8E8FF", "#6ECBFF", "#3E86B8", "#204763"),
        "rclick_ramp": ("#EBF7FF", "#9EDBFF", "#5CB3ED", "#34729E", "#1D4059"),
        "slash_ramp": ("#FFFFFF", "#A3DCFF", "#59ADE6", "#2B5B7D"),
        "hold_outer": "#6ECBFF",
        "hold_inner": "#FFFFFF",
    },
    "doom": {
        "label": "DOOM VFX",
        "ambient_label": "Latverian Emerald Arcane Motes",
        "toast_fg": "#D6F5E3",
        "toast_border": "#2ECC71",
        "primary_ramp": ("#A8FFD0", "#2ECC71", "#1F8A4C", "#135730", "#0A2E1A"),
        "secondary_ramp": ("#E6F0EA", "#B8C2BC", "#6E8278", "#3B4A42", "#1B2420"),
        "ring_ramp": ("#A8FFD0", "#2ECC71", "#1F8A4C", "#135730", "#0A2E1A"),
        "rclick_ramp": ("#D6DFDA", "#96B8A4", "#1F8A4C", "#124D2B", "#092616"),
        "slash_ramp": ("#2ECC71", "#1F8A4C", "#135730", "#0A2E1A"),
        "hold_outer": "#2ECC71",
        "hold_inner": "#D6F5E3",
    },
    "daredevil": {
        "label": "DAREDEVIL VFX",
        "ambient_label": "Hell's Kitchen Night Rain & Sonar",
        "toast_fg": "#FFD8DA",
        "toast_border": "#FF5A5F",
        "primary_ramp": ("#FF5A5F", "#E0313A", "#C81D25", "#7A1217", "#3D090C"),
        "secondary_ramp": ("#FFA3A6", "#FF5A5F", "#B31920", "#660E12", "#2E0608"),
        "ring_ramp": ("#FF5A5F", "#E0313A", "#C81D25", "#7A1217", "#3D090C"),
        "rclick_ramp": ("#FF8C90", "#C81D25", "#8A141A", "#4D0B0F", "#240507"),
        "slash_ramp": ("#FF5A5F", "#C81D25", "#7A1217", "#38080A"),
        "hold_outer": "#FF5A5F",
        "hold_inner": "#FFFFFF",
    },
    "tva": {
        "label": "TVA VFX",
        "ambient_label": "Sacred Timeline Amber Ticks",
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
        "ambient_label": "Nika Clouds, Dawn Gold & Haki",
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
        "ambient_label": "Candle Dust & Sage Fireflies",
        "toast_fg": "#D8CCB8",
        "toast_border": "#E08E45",
        "primary_ramp": ("#FFE0AD", "#E08E45", "#AD6528", "#6B3D17", "#331D0B"),
        "secondary_ramp": ("#D8CCB8", "#98AD9A", "#5C705E", "#3B473C", "#1F2620"),
        "ring_ramp": ("#FFE0AD", "#E08E45", "#B86E2E", "#6B3D17", "#301B0B"),
        "rclick_ramp": ("#D8CCB8", "#8BA68D", "#5C705E", "#3B473C", "#1D241E"),
        "slash_ramp": ("#E08E45", "#B0692A", "#6B3D17", "#331D0B"),
        "hold_outer": "#E08E45",
        "hold_inner": "#D8CCB8",
    },
}

MAX_PARTICLES = 64
MAX_RINGS = 10
MAX_SLASHES = 10

INTENSITY_LEVELS = ("whisper", "balanced", "storm")
INTENSITY_CFG = {
    "whisper":  {"max_amb": 12, "interval_mult": 2.10, "speed_mult": 0.78},
    "balanced": {"max_amb": 28, "interval_mult": 1.00, "speed_mult": 1.00},
    "storm":    {"max_amb": 48, "interval_mult": 0.52, "speed_mult": 1.32},
}

DEFAULT_PREFS = {
    "intensity": "balanced",
    "events_auto": True,
    "event_sound": False,
    "shake": True,
    "autopause": True,
}


def load_vfx_prefs() -> dict:
    prefs = dict(DEFAULT_PREFS)
    try:
        if PREFS_FILE.exists():
            data = json.loads(PREFS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                if data.get("intensity") in INTENSITY_CFG:
                    prefs["intensity"] = data["intensity"]
                for k in ("events_auto", "event_sound", "shake", "autopause"):
                    if isinstance(data.get(k), bool):
                        prefs[k] = data[k]
    except Exception:
        pass
    return prefs


def save_vfx_prefs(prefs: dict):
    try:
        PREFS_FILE.parent.mkdir(parents=True, exist_ok=True)
        PREFS_FILE.write_text(json.dumps(prefs, indent=2), encoding="utf-8")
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

    return u, k


def signal_existing_to_stop(k):
    ev = k.OpenEventW(EVENT_ALL_ACCESS, False, STOP_EVENT_NAME)
    if ev:
        k.SetEvent(ev)
        k.CloseHandle(ev)
        time.sleep(0.25)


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
        self.fullscreen_paused = False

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

        # Shake-to-Awaken gesture state
        self.shake_dir = 0
        self.shake_anchor_x = self.last_mx
        self.shake_flips: list[float] = []
        self.last_shake_t = 0.0

        # Pure-stdlib Win32 System Tray Icon (zero extra processes)
        self.tray = None
        if HAS_TRAY and not self_test:
            ico = WORLDS_DIR / theme / "icons" / "this_pc.ico"
            self.tray = NativeTrayIcon(
                f"Win11 Worlds - {self.cfg['label']}",
                ico if ico.exists() else None,
                self._get_tray_state,
                lambda cmd: self.root.after(0, lambda c=cmd: self._handle_tray_cmd(c)),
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

    def _persist_prefs(self):
        if self.self_test:
            return
        save_vfx_prefs({
            "intensity": self.intensity,
            "events_auto": self.events_auto_enabled,
            "event_sound": self.event_sound_enabled,
            "shake": self.shake_enabled,
            "autopause": self.autopause_enabled,
        })

    def _play_event_sound(self):
        if self.self_test or not self.event_sound_enabled:
            return
        wav = WORLDS_DIR / self.theme / "sounds" / "notify.wav"
        if wav.exists():
            try:
                winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            except Exception:
                pass

    def _get_tray_state(self) -> dict:
        return {
            "paused": self.paused,
            "cursor_vfx": self.cursor_vfx_enabled,
            "ambient": self.ambient_enabled,
            "ambient_label": self.cfg["ambient_label"],
            "intensity": self.intensity,
            "events_auto": self.events_auto_enabled,
            "event_sound": self.event_sound_enabled,
            "idle": self.idle_aura_enabled,
            "keys": self.kb_sparks_enabled,
            "shake": self.shake_enabled,
            "autopause": self.autopause_enabled,
        }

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
            self._show_toast(f"{self.cfg['label']} · PAUSED  (Ctrl+Alt+S)", "#FF5E6C", 1.3)
        else:
            self.last_mx, self.last_my = self._get_cursor_local()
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

    # --- RARE CINEMATIC WORLD EVENTS (UNMISTAKABLE FULL-IMMERSION MOMENTS) ---
    def _trigger_world_event(self):
        self._ensure_visible()
        self._raise_topmost()
        self._play_event_sound()
        pw = self.user32.GetSystemMetrics(0)
        ph = self.user32.GetSystemMetrics(1)
        # Choose a dramatic, clearly visible position in the upper-right / mid-right third
        cx = (pw - self.vx) - random.randint(210, 340)
        cy = (0 - self.vy) + random.randint(155, 270)

        if self.theme == "berserk":
            # THE ECLIPSE AWAKENING & BEAST OF DARKNESS:
            # A large burning Brand of Sacrifice + Eclipse solar ring + glowing Beast of Darkness wolf-eyes & fangs!
            cids = []
            # 1. Dark Solar Eclipse corona ring behind the Brand
            er = 86.0
            cids.append(self.canvas.create_oval(cx - er, cy - er, cx + er, cy + er, outline="#A31621", width=4))
            cids.append(self.canvas.create_oval(cx - er + 4, cy - er + 4, cx + er - 4, cy + er - 4, outline="#FF384B", width=2))
            # 2. Large blazing Brand of Sacrifice centerpiece (s = 46px)
            s = 44.0
            cids.extend([
                self.canvas.create_line(cx, cy - s * 1.55, cx, cy + s * 1.55, fill="#FF3044", width=4),
                self.canvas.create_line(cx - s * 0.68, cy - s * 1.32, cx, cy - s * 0.58, fill="#FF3044", width=4),
                self.canvas.create_line(cx + s * 0.68, cy - s * 1.32, cx, cy - s * 0.58, fill="#FF3044", width=4),
                self.canvas.create_polygon(
                    cx, cy - s * 0.90, cx + s * 0.78, cy - s * 0.14,
                    cx, cy + s * 0.40, cx - s * 0.78, cy - s * 0.14,
                    outline="#FF384B", fill="", width=3,
                ),
                self.canvas.create_polygon(
                    cx, cy + s * 0.26, cx + s * 0.62, cy + s * 0.88,
                    cx, cy + s * 1.48, cx - s * 0.62, cy + s * 0.88,
                    outline="#FF384B", fill="", width=3,
                ),
            ])
            # 3. Menacing Beast of Darkness jagged wolf-eyes & fangs flanking the Eclipse!
            l_eye = [cx - 118, cy - 34, cx - 72, cy - 18, cx - 96, cy - 8]
            r_eye = [cx + 118, cy - 34, cx + 72, cy - 18, cx + 96, cy - 8]
            cids.append(self.canvas.create_polygon(*l_eye, fill="#FF3044", outline="#FFD6DA", width=2))
            cids.append(self.canvas.create_polygon(*r_eye, fill="#FF3044", outline="#FFD6DA", width=2))
            # Jagged spectral beast jaw fangs underneath
            fangs = [
                cx - 98, cy + 56, cx - 74, cy + 92, cx - 50, cy + 64,
                cx - 24, cy + 102, cx, cy + 70, cx + 24, cy + 102,
                cx + 50, cy + 64, cx + 74, cy + 92, cx + 98, cy + 56,
            ]
            cids.append(self.canvas.create_line(*fangs, fill="#D61F32", width=3, joinstyle=tk.MITER))
            self.events.append(WorldEventEffect("berserk_awakening", cids, cx, cy, life=3.2))
            # Burst of crimson embers erupting outward
            for i in range(16):
                ang = (i / 16.0) * math.tau + random.uniform(-0.15, 0.15)
                spd = random.uniform(55, 145)
                self._spawn_particle(cx, cy, math.cos(ang) * spd, math.sin(ang) * spd - 30, random.uniform(2.8, 5.0), random.uniform(0.9, 1.6), secondary=(i % 3 == 0))

        elif self.theme == "winter":
            # GLACIAL AURORA RIBBON + ROTATING FROST MANDALA + BLIZZARD GUST!
            self.wind_gust_until = time.perf_counter() + 3.0
            cids = []
            # Sweeping glacial aurora arc across upper-right sky
            a_pts1 = [cx - 220, cy - 30, cx - 90, cy - 75, cx + 50, cy - 42, cx + 190, cy - 82]
            a_pts2 = [cx - 200, cy - 12, cx - 70, cy - 52, cx + 70, cy - 22, cx + 200, cy - 60]
            cids.append(self.canvas.create_line(*a_pts1, fill="#6ECBFF", width=5, smooth=True))
            cids.append(self.canvas.create_line(*a_pts2, fill="#FFFFFF", width=2, smooth=True))
            # Large rotating 6-point crystalline frost mandala
            r = 56.0
            for k in range(6):
                ang = math.radians(k * 60)
                cids.append(self.canvas.create_line(cx, cy, cx + math.cos(ang) * r, cy + math.sin(ang) * r, fill="#E6F5FF", width=2))
            hex_pts = []
            for k in range(6):
                ang = math.radians(k * 60)
                hex_pts.extend((cx + math.cos(ang) * (r * 0.52), cy + math.sin(ang) * (r * 0.52)))
            cids.append(self.canvas.create_polygon(*hex_pts, outline="#FFFFFF", fill="", width=2))
            self.events.append(WorldEventEffect("winter_aurora", cids, cx, cy, life=3.2, extra={"r": r}))
            for _ in range(10):
                self._spawn_ambient_item(preseed=False)
                if self.ambient:
                    self.ambient[-1].vx += 95.0

        elif self.theme == "daredevil":
            # FULL-SCREEN RADAR SENSE SONAR SWEEP (5 giant concentric waves + targeting crosshair!)
            for idx_w, (delay_ms, max_r) in enumerate(((0, 180.0), (140, 260.0), (280, 340.0), (420, 420.0), (560, 500.0))):
                def spawn_wave(mr=max_r):
                    if not self.running or self.paused:
                        return
                    self._ensure_visible()
                    rid = self.canvas.create_oval(cx - 10, cy - 10, cx + 10, cy + 10, outline="#FF5A5F", width=3)
                    self.rings.append(ShockRing(rid, [], float(cx), float(cy), max_r=mr, life=1.15, ramp=self.cfg["ring_ramp"]))
                self.root.after(delay_ms, spawn_wave)
            # Crisp glowing radar origin crosshair
            cids = [
                self.canvas.create_line(cx - 42, cy, cx + 42, cy, fill="#FF5A5F", width=2),
                self.canvas.create_line(cx, cy - 42, cx, cy + 42, fill="#FF5A5F", width=2),
                self.canvas.create_oval(cx - 14, cy - 14, cx + 14, cy + 14, outline="#FFFFFF", width=2),
            ]
            self.events.append(WorldEventEffect("dd_beacon", cids, cx, cy, life=1.9))

        elif self.theme == "tva":
            # NEXUS EVENT DETECTED - WIDE SACRED TIMELINE SPLITS INTO RED BRANCH & PRUNES!
            x0, x1 = cx - 260, cx + 220
            cids = [
                self.canvas.create_line(x0, cy - 64, x1, cy - 64, fill="#A31621", width=1, dash=(6, 6)),  # Red threshold line
                self.canvas.create_line(x0, cy, x1, cy, fill="#F4C95D", width=4),                         # Main Sacred Timeline
                self.canvas.create_line(x0 + 140, cy, x0 + 240, cy - 42, x0 + 340, cy - 58, x0 + 410, cy - 72, fill="#FF5252", width=3),  # Rogue branch
                self.canvas.create_oval(x0 + 132, cy - 8, x0 + 148, cy + 8, fill="#FAF0D7", outline="#D48B28", width=2),
                self.canvas.create_text(x0 + 270, cy - 82, text="NEXUS EVENT // PRUNING", fill="#F4C95D", font=("Consolas", 9, "bold")),
            ]
            self.events.append(WorldEventEffect("tva_branch", cids, x0 + 140, cy, life=3.0))

        elif self.theme == "onepiece":
            # GEAR 5 CONQUEROR'S HAKI CLASH: Dramatic jagged violet-white lightning + Nika sun shockwave!
            pts1 = [cx - 150, cy - 65, cx - 70, cy - 15, cx - 95, cy + 25, cx + 10, cy + 62, cx + 85, cy + 12, cx + 165, cy + 58]
            pts2 = [cx - 40, cy - 110, cx - 10, cy - 35, cx + 35, cy - 52, cx + 15, cy + 35, cx + 65, cy + 105]
            cids = [
                self.canvas.create_line(*pts1, fill="#9B5DE5", width=6, joinstyle=tk.MITER),
                self.canvas.create_line(*pts1, fill="#FFFFFF", width=2, joinstyle=tk.MITER),
                self.canvas.create_line(*pts2, fill="#F5B700", width=5, joinstyle=tk.MITER),
                self.canvas.create_line(*pts2, fill="#FFFFFF", width=2, joinstyle=tk.MITER),
            ]
            self.events.append(WorldEventEffect("haki_bolt", cids, cx, cy, life=0.85))
            rid = self.canvas.create_oval(cx - 12, cy - 12, cx + 12, cy + 12, outline="#F5B700", width=4)
            self.rings.append(ShockRing(rid, [], float(cx), float(cy), max_r=150.0, life=0.75, ramp=self.cfg["ring_ramp"]))
            for i in range(14):
                ang = (i / 14.0) * math.tau
                spd = random.uniform(70, 155)
                self._spawn_particle(cx, cy, math.cos(ang) * spd, math.sin(ang) * spd, random.uniform(3.4, 5.8), random.uniform(0.6, 1.1), secondary=(i % 2 == 0))

        elif self.theme == "doom":
            # SOVEREIGN ARCANE CITADEL SIGIL: Large counter-rotating double-octagonal magic circle + emerald visor core!
            r1, r2 = 78.0, 52.0
            p1, p2 = [], []
            for k in range(8):
                a1, a2 = math.radians(k * 45), math.radians(22.5 + k * 45)
                p1.extend((cx + math.cos(a1) * r1, cy + math.sin(a1) * r1))
                p2.extend((cx + math.cos(a2) * r2, cy + math.sin(a2) * r2))
            cids = [
                self.canvas.create_polygon(*p1, outline="#2ECC71", fill="", width=3),
                self.canvas.create_polygon(*p2, outline="#B8C2BC", fill="", width=2),
                self.canvas.create_oval(cx - r1 * 1.12, cy - r1 * 1.12, cx + r1 * 1.12, cy + r1 * 1.12, outline="#1F8A4C", width=2),
                # Doom glowing emerald visor slits in the center!
                self.canvas.create_polygon(cx - 28, cy - 6, cx - 8, cy - 2, cx - 22, cy + 7, fill="#A8FFD0", outline="#2ECC71"),
                self.canvas.create_polygon(cx + 28, cy - 6, cx + 8, cy - 2, cx + 22, cy + 7, fill="#A8FFD0", outline="#2ECC71"),
            ]
            self.events.append(WorldEventEffect("doom_seal", cids, cx, cy, life=3.2, extra={"r1": r1, "r2": r2}))
            for i in range(12):
                ang = (i / 12.0) * math.tau
                self._spawn_particle(cx, cy, math.cos(ang) * 75, math.sin(ang) * 75 - 20, 3.6, 0.9, secondary=(i % 3 == 0))

        elif self.theme == "inscryption":
            # LESHY AWAKENS IN THE SHADOWS: Large glowing spiral amber eyes blinking + spectral etched-bone card!
            cids = []
            for dx in (-48, 48):
                ex, ey = cx + dx, cy - 26
                cids.append(self.canvas.create_oval(ex - 24, ey - 13, ex + 24, ey + 13, fill="#E08E45", outline="#FFE0AD", width=2))
                cids.append(self.canvas.create_oval(ex - 11, ey - 9, ex + 11, ey + 9, outline="#5C705E", fill="", width=2))
                cids.append(self.canvas.create_oval(ex - 5, ey - 6, ex + 5, ey + 6, fill="#120D0A", outline=""))
            # Spectral etched-bone card materializing below Leshy's gaze
            cw, ch = 36, 52
            card_y = cy + 62
            cids.append(self.canvas.create_rectangle(cx - cw, card_y - ch, cx + cw, card_y + ch, outline="#D8CCB8", fill="#18120E", width=2))
            cids.append(self.canvas.create_polygon(cx - 20, card_y, cx, card_y - 14, cx + 20, card_y, cx, card_y + 14, outline="#E08E45", fill="", width=2))
            self.events.append(WorldEventEffect("leshy_eyes", cids, cx, cy - 26, life=3.4))

    # --- SHAKE-TO-AWAKEN GESTURE (Rapid Side-to-Side Mouse Shake -> Power Surge!) ---
    def _check_mouse_shake(self, mx: int, my: int, now: float):
        dx = mx - self.shake_anchor_x
        if abs(dx) >= 18:
            d = 1 if dx > 0 else -1
            self.shake_anchor_x = mx
            if self.shake_dir != 0 and d != self.shake_dir:
                self.shake_flips.append(now)
                self.shake_flips = [t for t in self.shake_flips if (now - t) <= 0.48]
                if len(self.shake_flips) >= 4 and (now - self.last_shake_t) >= 2.2:
                    self.shake_flips.clear()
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
            # Triple concentric radar sense ping waves right from the cursor
            for delay_ms, mr in ((0, 72.0), (110, 118.0), (220, 165.0)):
                def _ping(rad=mr, x=cx, y=cy):
                    if not self.running or self.paused:
                        return
                    self._ensure_visible()
                    rid = self.canvas.create_oval(x - 8, y - 8, x + 8, y + 8, outline="#FF5A5F", width=3)
                    self.rings.append(ShockRing(rid, [], x, y, max_r=rad, life=0.60, ramp=self.cfg["ring_ramp"]))
                self.root.after(delay_ms, _ping)
            cids = [
                self.canvas.create_line(cx - 28, cy, cx + 28, cy, fill="#FFFFFF", width=2),
                self.canvas.create_line(cx, cy - 28, cx, cy + 28, fill="#FFFFFF", width=2),
            ]
            self.events.append(WorldEventEffect("shake_fade", cids, cx, cy, life=0.65))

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
            for ox, oy, col in ((-34, 8, "#D8CCB8"), (0, -8, "#FFE0AD"), (34, 8, "#98AD9A")):
                cids.append(self.canvas.create_rectangle(cx + ox - 16, cy + oy - 24, cx + ox + 16, cy + oy + 24, outline=col, fill="#18120E", width=2))
                cids.append(self.canvas.create_oval(cx + ox - 5, cy + oy - 5, cx + ox + 5, cy + oy + 5, outline="#E08E45", width=2))
            self.events.append(WorldEventEffect("shake_fade", cids, cx, cy, life=0.95))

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
        else:
            # Berserk & Doom: calm rising ember / arcane mote off cursor tip
            self._spawn_particle(ox, oy, random.uniform(-10, 10), random.uniform(-26, -10), random.uniform(1.9, 3.2), random.uniform(0.65, 1.05), secondary=(random.random() < 0.35))

    # --- TIER 3: Full-Screen Ambient World Particles (Full-Height Lifespan & Distinct Shapes) ---
    def _spawn_ambient_item(self, preseed: bool = False):
        icfg = INTENSITY_CFG.get(self.intensity, INTENSITY_CFG["balanced"])
        if len(self.ambient) >= icfg["max_amb"]:
            return
        spd_m = icfg["speed_mult"]
        self._ensure_visible()
        ramp = self.cfg["primary_ramp"] if random.random() < 0.65 else self.cfg["secondary_ramp"]

        if self.theme == "winter":
            # Multi-depth falling 4-point snowflakes traversing full screen top -> bottom
            x = random.uniform(0, self.vw)
            y = random.uniform(0, self.vh) if preseed else random.uniform(-24, -4)
            sz = random.uniform(3.2, 6.8)
            vx, vy = random.uniform(-14, 14) * spd_m, random.uniform(44, 88) * spd_m
            cid, kind = self._create_shape(x, y, sz, ramp[0], secondary=False)
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(14.0, 24.0), kind, ramp, sway_amp=26.0))

        elif self.theme == "daredevil":
            # Angled Hell's Kitchen night rain + occasional crimson sonar splash near bottom!
            if random.random() < 0.14 and len(self.rings) < MAX_RINGS:
                rx, ry = random.uniform(80, self.vw - 80), random.uniform(self.vh - 140, self.vh - 25)
                rid = self.canvas.create_oval(rx - 4, ry - 4, rx + 4, ry + 4, outline="#C81D25", width=1)
                self.rings.append(ShockRing(rid, [], rx, ry, max_r=38.0, life=0.65, ramp=self.cfg["rclick_ramp"]))
            x = random.uniform(0, self.vw + 200)
            y = random.uniform(0, self.vh) if preseed else random.uniform(-60, -10)
            length = random.uniform(18, 36)
            col = "#504A58" if random.random() < 0.70 else "#C81D25"
            cid = self.canvas.create_line(x, y, x - length * 0.25, y + length, fill=col, width=1)
            self.ambient.append(AmbientItem(cid, x, y, -110.0 * spd_m, 440.0 * spd_m, length, random.uniform(2.6, 4.0), "rain", (col, col), sway_amp=0.0))

        elif self.theme == "tva":
            # Streaming golden-amber Sacred Timeline telemetry bars gliding cleanly left -> right
            x = random.uniform(0, self.vw) if preseed else random.uniform(-40, -6)
            y = random.uniform(40, self.vh - 40)
            sz = random.uniform(3.2, 6.2)
            vx, vy = random.uniform(55, 115) * spd_m, random.uniform(-4, 4)
            cid, kind = self._create_shape(x, y, sz, ramp[1], secondary=(random.random() < 0.45))
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(14.0, 24.0), "tick", ramp, sway_amp=2.0))

        elif self.theme == "onepiece":
            # Stylized Nika cloud wisps, golden dawn glints & tiny violet Haki sparks drifting full-screen
            x = random.uniform(0, self.vw) if preseed else random.uniform(-20, self.vw * 0.85)
            y = random.uniform(0, self.vh) if preseed else random.uniform(self.vh - 15, self.vh + 10)
            sec = random.random() < 0.30
            sz = random.uniform(3.8, 7.2)
            vx, vy = random.uniform(24, 58) * spd_m, random.uniform(-62, -32) * spd_m
            cid, kind = self._create_shape(x, y, sz, ramp[0], secondary=sec)
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(14.0, 24.0), kind, ramp, sway_amp=22.0))

        elif self.theme == "inscryption":
            # Full-height drifting warm candlelit dust, amber embers & glowing sage fireflies
            x = random.uniform(0, self.vw)
            y = random.uniform(0, self.vh) if preseed else random.uniform(self.vh - 15, self.vh + 10)
            sec = random.random() < 0.38
            sz = random.uniform(2.4, 4.5)
            vx, vy = random.uniform(-16, 16) * spd_m, random.uniform(-58, -28) * spd_m
            cid, kind = self._create_shape(x, y, sz, ramp[0], secondary=sec)
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(16.0, 26.0), kind, ramp, sway_amp=24.0))

        elif self.theme == "doom":
            # Rising Latverian emerald plasma diamonds & hollow arcane mini-octagons traveling full-height!
            x = random.uniform(0, self.vw)
            y = random.uniform(0, self.vh) if preseed else random.uniform(self.vh - 12, self.vh + 10)
            sz = random.uniform(3.4, 6.4)
            vx, vy = random.uniform(-18, 18) * spd_m, random.uniform(-95, -52) * spd_m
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
            # Berserk: Jagged crimson Eclipse embers & tumbling ash shards rising ALL THE WAY to the top!
            x = random.uniform(0, self.vw)
            y = random.uniform(0, self.vh) if preseed else random.uniform(self.vh - 12, self.vh + 10)
            sz = random.uniform(3.0, 6.0)
            vx, vy = random.uniform(-24, 24) * spd_m, random.uniform(-125, -68) * spd_m
            if random.random() < 0.55:
                # Sharp jagged Eclipse ember / cinder shard (NOT a plain dot!)
                pts = (x, y - sz * 1.4, x + sz * 0.75, y - sz * 0.2, x + sz * 0.35, y + sz * 1.1, x - sz * 0.65, y + sz * 0.4)
                cid = self.canvas.create_polygon(*pts, fill=ramp[0], outline="")
                kind = "ember"
            else:
                cid, kind = self._create_shape(x, y, sz * 0.85, ramp[0], secondary=True)
            self.ambient.append(AmbientItem(cid, x, y, vx, vy, sz, random.uniform(12.0, 20.0), kind, ramp, sway_amp=28.0))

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
                self.canvas.create_rectangle(mx - cw, my - ch, mx + cw, my + ch, outline="#D8CCB8", fill="", width=2),
                self.canvas.create_oval(mx - 4, my - 4, mx + 4, my + 4, outline="#E08E45", fill="", width=2),
            ]
        else:
            s = 13.0
            for k in range(3):
                ang = k * (math.pi / 3.0)
                dx, dy = math.cos(ang) * s, math.sin(ang) * s
                rune_ids.append(self.canvas.create_line(mx - dx, my - dy, mx + dx, my + dy, fill=col0, width=2))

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
            alive_ev.append(ev)
        self.events = alive_ev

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

        # Smart Fullscreen Game & Video Auto-Pause (checked every 1.5s, 0% CPU)
        if self.autopause_enabled and not self.self_test and (now - self.last_fs_check_t) >= 1.5:
            self.last_fs_check_t = now
            fs_busy = is_fullscreen_busy()
            if fs_busy and not self.fullscreen_paused:
                self.fullscreen_paused = True
                if self.swapper:
                    self.swapper.set_pressed(False)
                self._clear_all_vfx()
                self._clear_toast()
                self._ensure_hidden()
            elif not fs_busy and self.fullscreen_paused:
                self.fullscreen_paused = False
                self.last_mx, self.last_my = self._get_cursor_local()
                if self.ambient_enabled and not self.paused:
                    for _ in range(min(6, INTENSITY_CFG[self.intensity]["max_amb"])):
                        self._spawn_ambient_item(preseed=True)

        effective_paused = self.paused or self.fullscreen_paused
        lbtn = False
        if not effective_paused:
            mx, my = self._get_cursor_local()

            if self.cursor_vfx_enabled:
                dist = math.hypot(mx - self.last_mx, my - self.last_my)
                if dist >= MOVE_THRESHOLD_PX and (now - self.last_spawn_t) >= SPAWN_COOLDOWN_S:
                    self._spawn_trail(self.last_mx, self.last_my, mx, my, dist)
                    if self.shake_enabled:
                        self._check_mouse_shake(mx, my, now)
                    self.last_mx, self.last_my = mx, my
                    self.last_spawn_t = now
                    self.last_move_t = now
                elif (now - self.last_move_t) >= 0.35:
                    self.shake_dir = 0
                    self.shake_anchor_x = mx
                    if self.idle_aura_enabled and (now - self.last_idle_spawn_t) >= 0.42:
                        self._spawn_idle_aura_mote(mx, my)
                        self.last_idle_spawn_t = now

                lbtn = self._key_down(VK_LBUTTON)
                if lbtn and not self.prev_lbtn:
                    if self.swapper:
                        self.swapper.set_pressed(True)
                    self.hold_age = 0.0
                    self._spawn_left_click_burst(mx, my)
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

                # Typing micro-sparks near cursor (ON by default, Ctrl+Alt+K toggle)
                if self.kb_sparks_enabled and (now - self.last_kb_spark_t) > 0.055:
                    for vk in TYPING_VKS:
                        if self.user32.GetAsyncKeyState(vk) & 1:
                            self._spawn_particle(
                                mx + random.uniform(-14, 14),
                                my + random.uniform(-14, 14),
                                random.uniform(-28, 28),
                                random.uniform(-42, -12),
                                random.uniform(2.4, 4.0),
                                random.uniform(0.35, 0.58),
                                secondary=(random.random() < 0.4),
                            )
                            self.last_kb_spark_t = now
                            break

            # Full-screen ambient world particles (independent of mouse!)
            if self.ambient_enabled:
                icfg = INTENSITY_CFG.get(self.intensity, INTENSITY_CFG["balanced"])
                base_interval = 0.08 if self.theme == "daredevil" else 0.24
                amb_interval = base_interval * icfg["interval_mult"]
                if (now - self.last_ambient_spawn_t) >= amb_interval:
                    self._spawn_ambient_item(preseed=False)
                    self.last_ambient_spawn_t = now
                if self.events_auto_enabled and now >= self.next_event_t:
                    self._trigger_world_event()
                    self.next_event_t = now + random.uniform(28.0, 44.0)
                if now - self.last_topmost_t > 3.5:
                    self._raise_topmost()
                    self.last_topmost_t = now

        has_visuals = bool(self.particles or self.ambient or self.rings or self.slashes or self.events or self.hold_ids or self.toast_ids)
        if has_visuals:
            self._update_vfx(dt, now)
            has_visuals = bool(self.particles or self.ambient or self.rings or self.slashes or self.events or self.hold_ids or self.toast_ids)

        if not has_visuals:
            self._ensure_hidden()

        # Adaptive frame cadence: 60 FPS for snappy mouse/click motion, 30 FPS for calm ambient/idle!
        if self.rings or self.slashes or lbtn or (now - self.last_move_t < 0.65 and self.particles):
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
        self.root.after(270, lambda: self._spawn_left_click_burst(cx, cy))
        self.root.after(330, lambda: self._spawn_middle_click_flourish(cx + 25, cy))
        self.root.after(700, self._clean_exit)

    def _clean_exit(self):
        if not self.running:
            return
        self.running = False
        if self.tray:
            self.tray.stop()
        if self.swapper:
            self.swapper.cleanup()
        self._clear_all_vfx()
        self._clear_toast()
        try:
            self.root.destroy()
        except Exception:
            pass

    def run(self):
        self.root.mainloop()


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
        if "stop_event" in locals() and stop_event:
            kernel32.CloseHandle(stop_event)
        if "mutex" in locals() and mutex:
            kernel32.CloseHandle(mutex)


if __name__ == "__main__":
    main()
