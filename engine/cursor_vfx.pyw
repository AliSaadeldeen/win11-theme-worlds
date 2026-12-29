r"""
Lightweight Background Cursor VFX + Live Click-State Cursor Engine (cursor_vfx.pyw)
-----------------------------------------------------------------------------------
Supports TWO completely separate themes:
  --theme berserk   : Pure Berserk (crimson embers, Brand shockwave, ignited Brand click-cursor)
  --theme winter    : Pure Winter  (drifting frost stars, snowflake burst, crystallized click-cursor)
  --stop            : Cleanly stops any running background instance and restores cursors

Zero screen-darkening architecture:
  - Uses vivid magenta chroma key (#FF00FE) that never collides with dark-mode UI or taskbar.
  - Overlay height is (virtual_height - 1) so Windows 11 DWM never triggers fullscreen dimming.
  - Automatically hides the overlay window (SW_HIDE) whenever idle -> 0% DWM/GPU overhead.

Controls while running in background:
  Ctrl + Alt + S  -> Pause / Resume VFX + click animation (for gaming / PDFs)
  Ctrl + Alt + Q  -> Cleanly exit background engine
"""

import atexit
import ctypes
from ctypes import wintypes
import math
from pathlib import Path
import random
import sys
import time
import traceback
import tkinter as tk

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"
ACTIVE_THEME_FILE = ENGINE_DIR / "active_theme.txt"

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
VK_K = 0x4B
VK_S = 0x53
VK_Q = 0x51

# System cursor IDs for live click-down / release cursor swap
IMAGE_CURSOR = 2
LR_LOADFROMFILE = 0x0010
OCR_NORMAL = 32512
OCR_HAND = 32649
SPI_SETCURSORS = 0x0057

# Named Win32 sync objects for clean single-instance & instant --stop
STOP_EVENT_NAME = "Local\\CursorVFXEngine_StopEvent_v4"
MUTEX_NAME = "Local\\CursorVFXEngine_Mutex_v4"
EVENT_ALL_ACCESS = 0x1F0003
WAIT_OBJECT_0 = 0x00000000
ERROR_ALREADY_EXISTS = 183

# Vivid magenta chroma key (never collides with dark UI / taskbar!)
CHROMA_KEY = "#FF00FE"

# Pure theme palettes (strictly separated!)
THEME_CFG = {
    "berserk": {
        "label": "BERSERK VFX",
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

MAX_PARTICLES = 56
MAX_RINGS = 5
MAX_SLASHES = 10
ACTIVE_FRAME_MS = 16
IDLE_POLL_MS = 28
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
    """Signal any running VFX instance to exit cleanly and wait briefly for it."""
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
        dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_TRANSITIONS_FORCEDISABLED,
            ctypes.byref(val), ctypes.sizeof(val),
        )
    except Exception:
        pass


class LiveClickCursorSwapper:
    """Safely swaps Windows Normal & Link cursors to their clicked/pressed state on mouse-down."""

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


class CursorVFXOverlay:
    def __init__(self, theme: str, user32, kernel32, stop_event, self_test: bool = False):
        self.theme = theme
        self.cfg = THEME_CFG[theme]
        self.user32 = user32
        self.kernel32 = kernel32
        self.stop_event = stop_event
        self.self_test = self_test
        self.pt = POINT()

        # Live click-down / release system cursor swapper (skip in self-test)
        self.swapper = None if self_test else LiveClickCursorSwapper(user32, theme)

        self.vx = self.user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
        self.vy = self.user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
        self.vw = self.user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
        # Subtract 1px height so Windows 11 DWM NEVER treats overlay as fullscreen/darkens taskbar!
        self.vh = max(100, self.user32.GetSystemMetrics(SM_CYVIRTUALSCREEN) - 1)

        self.root = tk.Tk()
        self.root.title(f"Cursor VFX ({theme})")
        self.root.overrideredirect(True)
        self.root.geometry(f"{self.vw}x{self.vh}+{self.vx}+{self.vy}")
        self.root.configure(bg=CHROMA_KEY)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", CHROMA_KEY)

        self.canvas = tk.Canvas(
            self.root,
            width=self.vw,
            height=self.vh,
            bg=CHROMA_KEY,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.root.update_idletasks()
        win_id = wintypes.HWND(self.root.winfo_id())
        parent = self.user32.GetParent(win_id)
        self.hwnd = parent if parent else win_id

        ex_style = self.user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
        ex_style |= (
            WS_EX_LAYERED
            | WS_EX_TRANSPARENT
            | WS_EX_TOPMOST
            | WS_EX_TOOLWINDOW
            | WS_EX_NOACTIVATE
        )
        self.user32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, ex_style)
        disable_dwm_transitions(self.hwnd)
        self._raise_topmost()

        self.overlay_visible = True
        self.paused = False
        self.running = True
        self.particles: list[Particle] = []
        self.rings: list[ShockRing] = []
        self.slashes: list[SlashSegment] = []
        self.hold_ids: list[int] = []
        self.hold_age = 0.0

        self.last_mx, self.last_my = self._get_cursor_local()
        self.last_spawn_t = 0.0
        self.last_tick_t = time.perf_counter()

        self.prev_lbtn = False
        self.prev_rbtn = False
        self.prev_mbtn = False
        self.prev_toggle_hotkey = False
        self.prev_quit_hotkey = False
        self.prev_kb_hotkey = False
        self.kb_sparks_enabled = False
        self.last_kb_spark_t = 0.0

        self.toast_ids: list[int] = []
        self.toast_expire_t = 0.0

        self._show_toast(
            f"{self.cfg['label']} · ON  (Ctrl+Alt+S pause · Ctrl+Alt+K keys · Ctrl+Alt+Q quit)",
            self.cfg["toast_fg"],
            2.4,
        )

        if self.self_test:
            self._schedule_self_test()

        self.root.after(16, self._tick)

    def _raise_topmost(self):
        self.user32.SetWindowPos(
            self.hwnd, HWND_TOPMOST, 0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
        )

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

    def _show_toast(self, text: str, fg: str, duration: float = 1.2):
        self._ensure_visible()
        self._clear_toast()
        pw = self.user32.GetSystemMetrics(0)
        x = (pw - self.vx) - 24
        y = (0 - self.vy) + 24

        bg_id = self.canvas.create_rectangle(
            x - 340, y, x, y + 32,
            fill="#101218", outline=self.cfg["toast_border"], width=1,
        )
        txt_id = self.canvas.create_text(
            x - 170, y + 16,
            text=text, fill=fg, font=("Segoe UI", 9, "bold"),
        )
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
        self._clear_hold_seal()

    def _update_hold_seal(self, mx: int, my: int, dt: float):
        self._ensure_visible()
        self.hold_age += dt
        if self.hold_age < 0.08:
            r = 16.0 - (self.hold_age / 0.08) * 7.5
        else:
            r = 8.5 + 1.4 * math.sin(self.hold_age * 12.0)

        ang = self.hold_age * 4.5
        pts = []
        for k in range(4):
            a = ang + k * (math.pi / 2.0)
            pts.extend((mx + math.cos(a) * r, my + math.sin(a) * r))

        r_in = r * 0.56
        in_pts = []
        for k in range(4):
            a = -ang + k * (math.pi / 2.0) + math.pi / 4.0
            in_pts.extend((mx + math.cos(a) * r_in, my + math.sin(a) * r_in))

        if not self.hold_ids:
            outer_id = self.canvas.create_polygon(pts, outline=self.cfg["hold_outer"], fill="", width=2)
            inner_id = self.canvas.create_polygon(in_pts, outline=self.cfg["hold_inner"], fill="", width=1)
            self.hold_ids = [outer_id, inner_id]
        else:
            self.canvas.coords(self.hold_ids[0], *pts)
            self.canvas.coords(self.hold_ids[1], *in_pts)

    def _spawn_particle(self, x: float, y: float, vx: float, vy: float, size: float, life: float, secondary: bool = False):
        self._ensure_visible()
        if len(self.particles) >= MAX_PARTICLES:
            oldest = self.particles.pop(0)
            self.canvas.delete(oldest.cid)

        ramp = self.cfg["secondary_ramp"] if secondary else self.cfg["primary_ramp"]
        if self.theme == "winter":
            # Crisp 4-point frost star crystal
            inner = size * 0.34
            pts = (
                x, y - size, x + inner, y - inner,
                x + size, y, x + inner, y + inner,
                x, y + size, x - inner, y + inner,
                x - size, y, x - inner, y - inner,
            )
            cid = self.canvas.create_polygon(pts, fill=ramp[0], outline="")
            kind = "snow"
        elif self.theme == "doom":
            # Sharp emerald arcane plasma diamond / hexagonal spark
            pts = (x, y - size * 1.15, x + size * 0.8, y, x, y + size * 1.15, x - size * 0.8, y)
            cid = self.canvas.create_polygon(pts, fill=ramp[0], outline="")
            kind = "ember"
        elif self.theme == "daredevil":
            # Crisp crimson radar sonar pulse dot / micro-ring
            if secondary:
                cid = self.canvas.create_oval(x - size * 1.4, y - size * 1.4, x + size * 1.4, y + size * 1.4, outline=ramp[0], fill="", width=1)
                kind = "sonar_ring"
            else:
                cid = self.canvas.create_oval(x - size, y - size, x + size, y + size, fill=ramp[0], outline="")
                kind = "ember"
        elif self.theme == "tva":
            # Tiny golden-amber analog timeline-glitch horizontal tick bar
            w = size * (2.2 if not secondary else 1.4)
            h = max(1.2, size * 0.48)
            cid = self.canvas.create_rectangle(x - w, y - h, x + w, y + h, fill=ramp[0], outline="")
            kind = "tick"
        elif self.theme == "onepiece":
            # Billowing tiny white-gold cloud puff or violet-haki lightning spark
            if secondary:
                pts = (x, y - size * 1.25, x + size * 0.55, y, x, y + size * 1.25, x - size * 0.55, y)
                cid = self.canvas.create_polygon(pts, fill=ramp[0], outline="")
            else:
                cid = self.canvas.create_oval(x - size * 1.1, y - size * 0.85, x + size * 1.1, y + size * 0.85, fill=ramp[0], outline="")
            kind = "ember"
        elif self.theme == "inscryption":
            # Faint drifting candle ember or pale cabin dust mote
            cid = self.canvas.create_oval(x - size * 0.9, y - size * 0.9, x + size * 0.9, y + size * 0.9, fill=ramp[0], outline="")
            kind = "ember"
        else:
            # Pure Berserk: glowing crimson ember / jagged spark diamond
            if secondary:
                pts = (x, y - size, x + size * 0.75, y, x, y + size, x - size * 0.75, y)
                cid = self.canvas.create_polygon(pts, fill=ramp[0], outline="")
            else:
                cid = self.canvas.create_oval(x - size, y - size, x + size, y + size, fill=ramp[0], outline="")
            kind = "ember"

        self.particles.append(Particle(cid, x, y, vx, vy, size, life, kind, ramp))

    def _spawn_slash(self, x1: float, y1: float, x2: float, y2: float):
        self._ensure_visible()
        if len(self.slashes) >= MAX_SLASHES:
            old = self.slashes.pop(0)
            self.canvas.delete(old.cid)
        cid = self.canvas.create_line(x1, y1, x2, y2, fill=self.cfg["slash_ramp"][0], width=2, capstyle=tk.ROUND)
        self.slashes.append(SlashSegment(cid, life=0.14))

    def _spawn_trail(self, old_x: int, old_y: int, mx: int, my: int, dist: float):
        if dist >= 16:
            self._spawn_slash(old_x, old_y, mx, my)

        count = 2 if dist > 26 else 1
        for _ in range(count):
            t = random.uniform(0.0, 1.0)
            ox = old_x + (mx - old_x) * t + random.uniform(-5.0, 5.0)
            oy = old_y + (my - old_y) * t + random.uniform(-5.0, 5.0)
            sec = random.random() < 0.35
            if self.theme == "winter":
                self._spawn_particle(
                    ox, oy,
                    vx=random.uniform(-18.0, 18.0),
                    vy=random.uniform(18.0, 48.0),
                    size=random.uniform(3.0, 5.4),
                    life=random.uniform(0.45, 0.78),
                    secondary=sec,
                )
            else:
                self._spawn_particle(
                    ox, oy,
                    vx=random.uniform(-22.0, 22.0),
                    vy=random.uniform(-38.0, -10.0),
                    size=random.uniform(2.0, 3.6),
                    life=random.uniform(0.42, 0.70),
                    secondary=sec,
                )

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
            # Crisp glowing Brand of Sacrifice sigil flash
            s = 11.0
            rune_ids = [
                self.canvas.create_line(mx, my - s * 1.45, mx, my + s * 1.45, fill=col0, width=2),
                self.canvas.create_line(mx - s * 0.62, my - s * 1.25, mx, my - s * 0.58, fill=col0, width=2),
                self.canvas.create_line(mx + s * 0.62, my - s * 1.25, mx, my - s * 0.58, fill=col0, width=2),
                self.canvas.create_polygon(
                    mx, my - s * 0.85, mx + s * 0.72, my - s * 0.14,
                    mx, my + s * 0.36, mx - s * 0.72, my - s * 0.14,
                    outline=col0, fill="", width=2,
                ),
                self.canvas.create_polygon(
                    mx, my + s * 0.24, mx + s * 0.56, my + s * 0.82,
                    mx, my + s * 1.38, mx - s * 0.56, my + s * 0.82,
                    outline=col0, fill="", width=2,
                ),
            ]
        elif self.theme == "doom":
            # Octagonal emerald arcane seal flash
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
            # Inner secondary radar sonar ring + crisp crosshair ping
            s = 12.0
            rune_ids = [
                self.canvas.create_oval(mx - s, my - s, mx + s, my + s, outline=col0, width=2),
                self.canvas.create_line(mx - s * 1.4, my, mx - s * 0.5, my, fill="#FFFFFF", width=1.5),
                self.canvas.create_line(mx + s * 0.5, my, mx + s * 1.4, my, fill="#FFFFFF", width=1.5),
                self.canvas.create_line(mx, my - s * 1.4, mx, my - s * 0.5, fill="#FFFFFF", width=1.5),
                self.canvas.create_line(mx, my + s * 0.5, mx, my + s * 1.4, fill="#FFFFFF", width=1.5),
            ]
        elif self.theme == "tva":
            # Golden-amber branching Sacred Timeline flash tick
            s = 16.0
            rune_ids = [
                self.canvas.create_line(mx - s, my, mx + s, my, fill=col0, width=2),
                self.canvas.create_line(mx, my, mx + s * 0.85, my - s * 0.65, fill="#FAF0D7", width=2),
                self.canvas.create_line(mx - s * 0.3, my, mx - s * 0.9, my + s * 0.55, fill=col0, width=1.5),
            ]
        elif self.theme == "onepiece":
            # White-gold Gear 5 rubber/Haki shockwave burst + 4-way star flash
            s = 15.0
            rune_ids = [
                self.canvas.create_oval(mx - s * 0.65, my - s * 0.65, mx + s * 0.65, my + s * 0.65, outline="#9B5DE5", width=2),
                self.canvas.create_line(mx - s, my, mx + s, my, fill="#F4F1EA", width=2),
                self.canvas.create_line(mx, my - s, mx, my + s, fill="#F5B700", width=2),
            ]
        elif self.theme == "inscryption":
            # Crisp tiny carved bone-card outline snap + amber wax seal dot
            cw, ch = 10.0, 14.0
            rune_ids = [
                self.canvas.create_rectangle(mx - cw, my - ch, mx + cw, my + ch, outline="#D8CCB8", fill="", width=2),
                self.canvas.create_oval(mx - 4, my - 4, mx + 4, my + 4, outline="#E08E45", fill="", width=2),
            ]
        else:
            # Crisp 6-point snowflake flash
            s = 13.0
            for k in range(3):
                ang = k * (math.pi / 3.0)
                dx, dy = math.cos(ang) * s, math.sin(ang) * s
                rune_ids.append(self.canvas.create_line(mx - dx, my - dy, mx + dx, my + dy, fill=col0, width=2))

        self.rings.append(ShockRing(ring_id, rune_ids, float(mx), float(my), max_r=42.0, life=0.35, ramp=self.cfg["ring_ramp"]))

        # Pure theme burst (10 particles)
        for i in range(10):
            ang = (i / 10.0) * math.tau + random.uniform(-0.2, 0.2)
            spd = random.uniform(44.0, 92.0)
            vy_bias = -14.0 if self.theme == "berserk" else 8.0
            sz = random.uniform(2.2, 3.8) if self.theme == "berserk" else random.uniform(3.2, 5.4)
            self._spawn_particle(
                mx + math.cos(ang) * 5.0,
                my + math.sin(ang) * 5.0,
                vx=math.cos(ang) * spd,
                vy=math.sin(ang) * spd + vy_bias,
                size=sz,
                life=random.uniform(0.34, 0.56),
                secondary=(i % 3 == 0),
            )

    def _spawn_release_pop(self, mx: int, my: int):
        for i in range(4):
            ang = (i / 4.0) * math.tau + math.pi / 4.0 + random.uniform(-0.2, 0.2)
            spd = random.uniform(38.0, 68.0)
            sz = random.uniform(2.0, 3.0) if self.theme == "berserk" else random.uniform(2.6, 4.0)
            self._spawn_particle(
                mx + math.cos(ang) * 4.0,
                my + math.sin(ang) * 4.0,
                vx=math.cos(ang) * spd,
                vy=math.sin(ang) * spd,
                size=sz,
                life=random.uniform(0.20, 0.32),
                secondary=True,
            )

    def _spawn_right_click_burst(self, mx: int, my: int):
        self._ensure_visible()
        self._raise_topmost()
        if len(self.rings) >= MAX_RINGS:
            old = self.rings.pop(0)
            self.canvas.delete(old.ring_id)
            for rid in old.rune_ids:
                self.canvas.delete(rid)

        r0 = 5.0
        ring_id = self.canvas.create_oval(
            mx - r0, my - r0, mx + r0, my + r0,
            outline=self.cfg["rclick_ramp"][0], width=2,
        )
        self.rings.append(ShockRing(ring_id, [], float(mx), float(my), max_r=34.0, life=0.30, ramp=self.cfg["rclick_ramp"]))
        for i in range(6):
            ang = (i / 6.0) * math.tau + random.uniform(-0.2, 0.2)
            spd = random.uniform(36.0, 72.0)
            sz = random.uniform(2.0, 3.2) if self.theme == "berserk" else random.uniform(3.0, 4.8)
            self._spawn_particle(
                mx, my,
                vx=math.cos(ang) * spd,
                vy=math.sin(ang) * spd,
                size=sz,
                life=random.uniform(0.32, 0.50),
                secondary=(i % 2 == 0),
            )

    def _spawn_middle_click_flourish(self, mx: int, my: int):
        """Signature dramatic double-ring world burst on middle-click."""
        self._spawn_left_click_burst(mx, my)
        r0 = 10.0
        ring_id = self.canvas.create_oval(
            mx - r0, my - r0, mx + r0, my + r0,
            outline=self.cfg["rclick_ramp"][0], width=3,
        )
        self.rings.append(ShockRing(ring_id, [], float(mx), float(my), max_r=64.0, life=0.45, ramp=self.cfg["rclick_ramp"]))
        for i in range(12):
            ang = (i / 12.0) * math.tau
            spd = random.uniform(75.0, 130.0)
            self._spawn_particle(
                mx, my,
                vx=math.cos(ang) * spd,
                vy=math.sin(ang) * spd,
                size=random.uniform(3.0, 5.2),
                life=random.uniform(0.42, 0.68),
                secondary=(i % 2 == 0),
            )

    def _check_stop_and_hotkeys(self) -> bool:
        if self.stop_event:
            if self.kernel32.WaitForSingleObject(self.stop_event, 0) == WAIT_OBJECT_0:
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
            self.paused = not self.paused
            if self.paused:
                if self.swapper:
                    self.swapper.set_pressed(False)
                self._clear_all_vfx()
                self._show_toast(f"{self.cfg['label']} · PAUSED  (Ctrl+Alt+S)", "#FF5E6C", 1.3)
            else:
                self.last_mx, self.last_my = self._get_cursor_local()
                self._show_toast(f"{self.cfg['label']} · RESUMED", self.cfg["toast_fg"], 1.1)
        self.prev_toggle_hotkey = toggle_combo

        # Ctrl + Alt + K -> Toggle optional typing micro-sparks near cursor
        kb_combo = ctrl and alt and self._key_down(VK_K)
        if kb_combo and not self.prev_kb_hotkey:
            self.kb_sparks_enabled = not self.kb_sparks_enabled
            state_str = "ON" if self.kb_sparks_enabled else "OFF"
            self._show_toast(f"{self.cfg['label']} · KEY SPARKS {state_str}  (Ctrl+Alt+K)", self.cfg["toast_fg"], 1.3)
        self.prev_kb_hotkey = kb_combo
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
                sway = math.sin(p.sway_phase + p.age * 7.0) * 16.0
                dx = (p.vx + sway) * dt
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
            col = s_ramp[min(len(s_ramp) - 1, int(t * len(s_ramp)))]
            self.canvas.itemconfigure(s.cid, fill=col)
            alive_s.append(s)
        self.slashes = alive_s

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

        lbtn = False
        if not self.paused:
            mx, my = self._get_cursor_local()
            dist = math.hypot(mx - self.last_mx, my - self.last_my)
            if dist >= MOVE_THRESHOLD_PX and (now - self.last_spawn_t) >= SPAWN_COOLDOWN_S:
                self._spawn_trail(self.last_mx, self.last_my, mx, my, dist)
                self.last_mx, self.last_my = mx, my
                self.last_spawn_t = now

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

            # Optional subtle keyboard micro-sparks near cursor when toggled on (Ctrl+Alt+K)
            if self.kb_sparks_enabled and (now - self.last_kb_spark_t) > 0.065:
                for vk in (0x20, 0x0D, 0x08, 0x41, 0x45, 0x49, 0x4F, 0x55, 0x53, 0x54, 0x4E, 0x52):
                    if self.user32.GetAsyncKeyState(vk) & 1:
                        self._spawn_particle(
                            mx + random.uniform(-12, 12),
                            my + random.uniform(-12, 12),
                            vx=random.uniform(-24, 24),
                            vy=random.uniform(-36, -12),
                            size=random.uniform(2.2, 3.8),
                            life=random.uniform(0.32, 0.52),
                            secondary=(random.random() < 0.4),
                        )
                        self.last_kb_spark_t = now
                        break

        has_visuals = bool(self.particles or self.rings or self.slashes or self.hold_ids or self.toast_ids)
        if has_visuals:
            self._update_vfx(dt, now)
            has_visuals = bool(self.particles or self.rings or self.slashes or self.hold_ids or self.toast_ids)

        # Hide overlay completely from Windows DWM whenever nothing is on screen!
        if not has_visuals:
            self._ensure_hidden()

        if self.particles or self.rings or self.slashes or lbtn:
            delay = ACTIVE_FRAME_MS
        elif self.paused and not self.toast_ids:
            delay = PAUSED_POLL_MS
        else:
            delay = IDLE_POLL_MS

        self.root.after(delay, self._tick)

    def _schedule_self_test(self):
        cx, cy = self.vw // 2, self.vh // 2
        self.root.after(80, lambda: self._spawn_trail(cx - 40, cy - 20, cx, cy, 45.0))
        self.root.after(160, lambda: self._spawn_left_click_burst(cx, cy))
        self.root.after(200, lambda: self._update_hold_seal(cx, cy, 0.04))
        self.root.after(300, lambda: (self._clear_hold_seal(), self._spawn_release_pop(cx + 15, cy)))
        self.root.after(620, self._clean_exit)

    def _clean_exit(self):
        if not self.running:
            return
        self.running = False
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
        theme = parse_theme(sys.argv)

        mutex = None
        stop_event = None
        if not self_test:
            # Cleanly stop any previous running VFX instance before starting the new theme
            signal_existing_to_stop(kernel32)
            mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
            stop_event = kernel32.CreateEventW(None, True, False, STOP_EVENT_NAME)
            kernel32.ResetEvent(stop_event)

        app = CursorVFXOverlay(theme, user32, kernel32, stop_event, self_test=self_test)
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
