r"""
Pure-stdlib Win32 System Tray Icon & Right-Click Context Menu (tray_icon.py).
Zero third-party packages (uses ctypes + user32/shell32). Runs on a tiny hidden
message window thread and invokes Tk callbacks safely.
"""

import ctypes
from ctypes import wintypes
from pathlib import Path
import threading
import time

WM_USER = 0x0400
WM_TRAYICON = WM_USER + 20
WM_VOL_KEY = WM_USER + 22
WM_SCROLL_EVT = WM_USER + 23
WM_TIMER = 0x0113
WM_DEVICECHANGE = 0x0219
DBT_DEVICEARRIVAL = 0x8000
WM_POWERBROADCAST = 0x0218
PBT_APMRESUMEAUTOMATIC = 0x0012
WM_WTSSESSION_CHANGE = 0x02B1
WTS_SESSION_UNLOCK = 0x8
WM_COMMAND = 0x0111
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105
WM_MOUSEWHEEL = 0x020A
WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14
VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_CONTEXTMENU = 0x007B
WM_NULL = 0x0000

NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002

NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004

IMAGE_ICON = 1
LR_LOADFROMFILE = 0x0010
LR_DEFAULTSIZE = 0x0040

MF_STRING = 0x00000000
MF_POPUP = 0x00000010
MF_SEPARATOR = 0x00000800
MF_CHECKED = 0x00000008
MF_UNCHECKED = 0x00000000
TPM_RIGHTBUTTON = 0x0002
TPM_NONOTIFY = 0x0080
TPM_RETURNCMD = 0x0100

# Menu Command IDs
CMD_PAUSE = 1001
CMD_CURSOR_VFX = 1008
CMD_AMBIENT = 1002
CMD_INTENSITY = 1009
CMD_EVENTS_TOGGLE = 1010
CMD_EVENT_SOUND = 1011
CMD_EVENT = 1003
CMD_IDLE = 1004
CMD_KEYS = 1005
CMD_SHAKE = 1012
CMD_AUTOPAUSE = 1013
CMD_VOL_HUD = 1014
CMD_ACTION_BANNERS = 1015
CMD_CORNER_FRAME = 1016
CMD_AMBIENT_AUDIO = 1017
CMD_MEDIA_HUD = 1018
CMD_BATTERY_HUD = 1019
CMD_AUDIO_HORIZON = 1020
CMD_WORLD_WHEEL = 1021
CMD_DESKTOP_CLOCK = 1022
CMD_STUDY_MODE = 1023
CMD_KEY_FOLEY = 1024
CMD_MICRO_ECHOES = 1025
CMD_MUTE_ALL_AUDIO = 1026
CMD_UNLOCK_GREETING = 1027
CMD_WEATHER_CLOCK = 1028
CMD_DAILY_RHYTHM = 1029
CMD_HOURLY_CHIME = 1030
CMD_FOCUS_25 = 1031
CMD_FOCUS_50 = 1032
CMD_FOCUS_5 = 1033
CMD_FOCUS_CANCEL = 1034
CMD_BRIGHTNESS_HUD = 1035
CMD_SCROLL_VFX = 1036
CMD_CIRCLE_VORTEX = 1037
CMD_TASKBAR_GLASS = 1038
CMD_TASKBAR_RIM = 1039
CMD_TASKBAR_TELEMETRY = 1040
CMD_INVOKE_RITUAL = 1041
CMD_RITUAL_AUDIO = 1042
CMD_SESSION_UNLOCK = 1098
CMD_USB_ARRIVED = 1099
CMD_VOL_UP = 1101
CMD_VOL_DOWN = 1102
CMD_VOL_MUTE = 1103
CMD_SCROLL_UP = 1104
CMD_SCROLL_DOWN = 1105
CMD_SWITCH_BASE = 1200  # 1200..1208 -> instant Switch World submenu
WORLD_IDS = ("berserk", "winter", "doom", "daredevil", "tva", "onepiece", "inscryption", "sekiro", "eldenring")
WORLD_LABELS = (
    "Berserk World", "Winter World", "Doom World", "Daredevil World", "TVA World",
    "One Piece World", "Inscryption World", "Sekiro World", "Elden Ring World",
)
CMD_SWITCHER = 1006
CMD_QUIT = 1007

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
WINEVENTPROC = ctypes.WINFUNCTYPE(
    None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND,
    wintypes.LONG, wintypes.LONG, wintypes.DWORD, wintypes.DWORD,
)

EVENT_OBJECT_SHOW = 0x8002
EVENT_OBJECT_UNCLOAKED = 0x8018
WINEVENT_OUTOFCONTEXT = 0x0000
WINEVENT_SKIPOWNPROCESS = 0x0002


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    """Exact Win32 NOTIFYICONDATAW_V1 layout (szTip = 64 WCHARs) accepted by all Windows versions."""
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 64),
    ]


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", POINT),
    ]


class NativeTrayIcon:
    def __init__(self, tooltip: str, icon_path: Path | None, get_state_fn, on_command_fn):
        self.tooltip = tooltip[:60]
        self.icon_path = icon_path
        self.get_state_fn = get_state_fn
        self.on_command_fn = on_command_fn
        self.hwnd = None
        self.hicon = None
        self.hhook = None
        self._mouse_hook_proc = None
        self.hmhook = None
        self._winevent_proc = None
        self.hwe_hook = None
        self.hwe_uncloak_hook = None
        self._last_scroll_t = 0.0
        self.added_ok = False
        self._thread = None
        self._stopped = False

        self.u32 = ctypes.WinDLL("user32", use_last_error=True)
        self.s32 = ctypes.WinDLL("shell32", use_last_error=True)
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._setup_sigs()

    def _setup_sigs(self):
        u, s, k = self.u32, self.s32, self.k32
        k.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        k.GetModuleHandleW.restype = wintypes.HMODULE
        u.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
        u.RegisterClassW.restype = wintypes.ATOM
        u.CreateWindowExW.argtypes = [
            wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
        ]
        u.CreateWindowExW.restype = wintypes.HWND
        u.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.DefWindowProcW.restype = LRESULT
        u.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        u.LoadImageW.restype = wintypes.HANDLE
        u.LoadIconW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR]
        u.LoadIconW.restype = wintypes.HICON
        u.DestroyIcon.argtypes = [wintypes.HICON]
        u.CreatePopupMenu.restype = wintypes.HMENU
        u.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
        u.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.LPVOID]
        u.TrackPopupMenu.restype = wintypes.BOOL
        u.DestroyMenu.argtypes = [wintypes.HMENU]
        u.SetForegroundWindow.argtypes = [wintypes.HWND]
        u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.PostQuitMessage.argtypes = [ctypes.c_int]
        u.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
        u.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        u.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
        u.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
        u.DestroyWindow.argtypes = [wintypes.HWND]
        u.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
        u.RegisterWindowMessageW.restype = wintypes.UINT
        u.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, wintypes.LPVOID]
        u.SetTimer.restype = ctypes.c_size_t
        u.KillTimer.argtypes = [wintypes.HWND, ctypes.c_size_t]
        u.KillTimer.restype = wintypes.BOOL
        u.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
        u.SetWindowsHookExW.restype = wintypes.HANDLE
        u.UnhookWindowsHookEx.argtypes = [wintypes.HANDLE]
        u.UnhookWindowsHookEx.restype = wintypes.BOOL
        u.CallNextHookEx.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
        u.CallNextHookEx.restype = LRESULT
        s.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
        s.Shell_NotifyIconW.restype = wintypes.BOOL

    def start(self):
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self):
        if self._stopped:
            return
        self._stopped = True
        if self.hwnd:
            try:
                nid = NOTIFYICONDATAW()
                nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
                nid.hWnd = self.hwnd
                nid.uID = 1
                self.s32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
                self.u32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)
            except Exception:
                pass
        if self._thread and self._thread.is_alive():
            try:
                self._thread.join(timeout=0.8)
            except Exception:
                pass

    def _show_menu(self):
        st = self.get_state_fn()
        hmenu = self.u32.CreatePopupMenu()
        if not hmenu:
            return

        def add_chk(menu, cid, label, checked):
            flags = MF_STRING | (MF_CHECKED if checked else MF_UNCHECKED)
            self.u32.AppendMenuW(menu, flags, cid, label)

        add_chk(hmenu, CMD_PAUSE, "Pause All VFX (Ctrl+Alt+S)", st.get("paused", False))
        self.u32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)

        # 1. Instant Switch World -> Submenu (all 9 worlds!)
        h_worlds = self.u32.CreatePopupMenu()
        cur_w = st.get("theme", "berserk")
        for idx, (wid, wlbl) in enumerate(zip(WORLD_IDS, WORLD_LABELS)):
            add_chk(h_worlds, CMD_SWITCH_BASE + idx, wlbl, wid == cur_w)
        self.u32.AppendMenuW(hmenu, MF_POPUP, int(h_worlds), "Switch World")
        self.u32.AppendMenuW(hmenu, MF_STRING, CMD_WORLD_WHEEL, "Quick-Switch Radial Wheel (Ctrl+Alt+W)")

        # 2. World-Themed Focus Rest -> Submenu
        h_focus = self.u32.CreatePopupMenu()
        focus_lbl = st.get("focus_menu_label", "Focus Rest Timer")
        rem_min = st.get("focus_rem_min", 0)
        if rem_min > 0:
            self.u32.AppendMenuW(h_focus, MF_STRING, CMD_FOCUS_CANCEL, f"Cancel Active Focus ({rem_min}m left)")
            self.u32.AppendMenuW(h_focus, MF_SEPARATOR, 0, None)
        self.u32.AppendMenuW(h_focus, MF_STRING, CMD_FOCUS_25, f"{focus_lbl} (25 min)")
        self.u32.AppendMenuW(h_focus, MF_STRING, CMD_FOCUS_50, f"Deep {focus_lbl} (50 min)")
        self.u32.AppendMenuW(h_focus, MF_STRING, CMD_FOCUS_5, "Short Respite (5 min)")
        self.u32.AppendMenuW(hmenu, MF_POPUP, int(h_focus), f"{focus_lbl} [{rem_min}m]" if rem_min > 0 else focus_lbl)

        self.u32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)

        # 3. Visuals & Atmosphere -> Submenu
        h_vis = self.u32.CreatePopupMenu()
        add_chk(h_vis, CMD_CURSOR_VFX, "Cursor VFX: Trails + Clicks (Ctrl+Alt+C)", st.get("cursor_vfx", True))
        add_chk(h_vis, CMD_AMBIENT, f"Ambient: {st.get('ambient_label', 'Screen Particles')} (Ctrl+Alt+A)", st.get("ambient", False))
        inten = st.get("intensity", "balanced").title()
        self.u32.AppendMenuW(h_vis, MF_STRING, CMD_INTENSITY, f"Intensity: {inten}  (Click to Cycle)")
        self.u32.AppendMenuW(h_vis, MF_SEPARATOR, 0, None)
        add_chk(h_vis, CMD_EVENTS_TOGGLE, "Auto Rare Art Events (Ctrl+Alt+E)", st.get("events_auto", True))
        self.u32.AppendMenuW(h_vis, MF_STRING, CMD_EVENT, "Trigger World Event Now!")
        self.u32.AppendMenuW(h_vis, MF_SEPARATOR, 0, None)
        add_chk(h_vis, CMD_CORNER_FRAME, "Atmospheric Corner Frame", st.get("corner_frame", False))
        add_chk(h_vis, CMD_DESKTOP_CLOCK, "Desktop Clock & World Quote", st.get("desktop_clock", True))
        add_chk(h_vis, CMD_WEATHER_CLOCK, "Live Weather on Desktop Clock", st.get("weather_clock", True))
        add_chk(h_vis, CMD_STUDY_MODE, "Study Sanctuary Auto-Calm (PDFs)", st.get("study_mode", True))
        self.u32.AppendMenuW(hmenu, MF_POPUP, int(h_vis), "Visuals & Atmosphere")

        # 4. Typing & Micro-Echoes -> Submenu
        h_typ = self.u32.CreatePopupMenu()
        add_chk(h_typ, CMD_KEYS, "Power-Mode Typing & Combos (Ctrl+Alt+K)", st.get("keys", True))
        add_chk(h_typ, CMD_KEY_FOLEY, "Quiet Keystroke Foley", st.get("key_foley", False))
        add_chk(h_typ, CMD_IDLE, "Idle Cursor Aura (Ctrl+Alt+I)", st.get("idle", True))
        add_chk(h_typ, CMD_SCROLL_VFX, "Lore Scroll-Wheel Trail VFX", st.get("scroll_vfx", True))
        add_chk(h_typ, CMD_SHAKE, "Shake-to-Awaken Mouse Surge", st.get("shake", True))
        add_chk(h_typ, CMD_CIRCLE_VORTEX, "Forbidden Ritual (Infinity x2 / Alt+Circle)", st.get("circle_vortex", True))
        self.u32.AppendMenuW(h_typ, MF_STRING, CMD_INVOKE_RITUAL, "Invoke Forbidden Ritual  (Ctrl+Alt+R)")
        add_chk(h_typ, CMD_MICRO_ECHOES, "Copy & Screenshot Micro-Echoes", st.get("micro_echoes", True))
        self.u32.AppendMenuW(hmenu, MF_POPUP, int(h_typ), "Typing & Interactions")

        # 5. HUDs & Audio -> Submenu
        h_hud = self.u32.CreatePopupMenu()
        add_chk(h_hud, CMD_MUTE_ALL_AUDIO, "Mute All VFX Sounds (Master)", st.get("mute_all_audio", False))
        self.u32.AppendMenuW(h_hud, MF_SEPARATOR, 0, None)
        tglass = st.get("taskbar_glass", "dynamic").title()
        self.u32.AppendMenuW(h_hud, MF_STRING, CMD_TASKBAR_GLASS, f"Taskbar Glass: {tglass}  (Click to Cycle)")
        add_chk(h_hud, CMD_TASKBAR_RIM, "Taskbar Luminous World Rim", st.get("taskbar_rim", True))
        add_chk(h_hud, CMD_TASKBAR_TELEMETRY, "Taskbar Lore Telemetry Pill", st.get("taskbar_telemetry", True))
        self.u32.AppendMenuW(h_hud, MF_SEPARATOR, 0, None)
        add_chk(h_hud, CMD_VOL_HUD, "Themed Volume Bar HUD", st.get("vol_hud", True))
        add_chk(h_hud, CMD_BRIGHTNESS_HUD, "Themed Brightness Bar HUD", st.get("brightness_hud", True))
        add_chk(h_hud, CMD_MEDIA_HUD, "Now-Playing Media Card", st.get("media_hud", True))
        add_chk(h_hud, CMD_AUDIO_HORIZON, "Living Audio Horizon (Visualizer)", st.get("audio_horizon", True))
        add_chk(h_hud, CMD_BATTERY_HUD, "Battery & Charger Lore Alerts", st.get("battery_hud", True))
        add_chk(h_hud, CMD_ACTION_BANNERS, "Action Lore Banners (Bin / USB)", st.get("action_banners", True))
        add_chk(h_hud, CMD_UNLOCK_GREETING, "Welcome-Back Unlock Greeting", st.get("unlock_greeting", True))
        add_chk(h_hud, CMD_DAILY_RHYTHM, "Daily Rhythm Moments (Dawn/Dusk/Midnight)", st.get("daily_rhythm", True))
        self.u32.AppendMenuW(h_hud, MF_SEPARATOR, 0, None)
        add_chk(h_hud, CMD_HOURLY_CHIME, "Quiet Top-of-the-Hour Chime", st.get("hourly_chime", False))
        add_chk(h_hud, CMD_EVENT_SOUND, "Quiet Event Sound Cues", st.get("event_sound", False))
        add_chk(h_hud, CMD_RITUAL_AUDIO, "Ritual & World Crisis Audio", st.get("ritual_audio", True))
        add_chk(h_hud, CMD_AMBIENT_AUDIO, "Quiet Ambient Soundscape (Loop)", st.get("ambient_audio", False))
        self.u32.AppendMenuW(h_hud, MF_SEPARATOR, 0, None)
        add_chk(h_hud, CMD_AUTOPAUSE, "Auto-Pause in Fullscreen Games/Videos", st.get("autopause", True))
        self.u32.AppendMenuW(hmenu, MF_POPUP, int(h_hud), "HUDs & Audio")

        self.u32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
        self.u32.AppendMenuW(hmenu, MF_STRING, CMD_SWITCHER, "Open World Switcher...")
        self.u32.AppendMenuW(hmenu, MF_STRING, CMD_QUIT, "Quit VFX (Ctrl+Alt+Q)")

        pt = POINT()
        self.u32.GetCursorPos(ctypes.byref(pt))
        self.u32.SetForegroundWindow(self.hwnd)
        cmd = self.u32.TrackPopupMenu(hmenu, TPM_RIGHTBUTTON | TPM_NONOTIFY | TPM_RETURNCMD, pt.x, pt.y, 0, self.hwnd, None)
        self.u32.PostMessageW(self.hwnd, WM_NULL, 0, 0)
        self.u32.DestroyMenu(hmenu)
        if cmd:
            self.on_command_fn(int(cmd))

    def _make_nid(self) -> NOTIFYICONDATAW:
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self.hwnd
        nid.uID = 1
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = WM_TRAYICON
        nid.hIcon = self.hicon
        nid.szTip = self.tooltip
        return nid

    def _ensure_tray_icon(self) -> bool:
        """Flicker-free check: keeps icon alive without redraw if present, re-adds if Explorer reset."""
        if not self.hwnd or not self.hicon:
            return False
        nid = self._make_nid()
        if self.s32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid)):
            self.added_ok = True
            return True
        self.added_ok = bool(self.s32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid)))
        return self.added_ok

    def _run_loop(self):
        hinst = self.k32.GetModuleHandleW(None)
        cls_name = f"Win11WorldsTray_{id(self)}"
        wm_taskbar_created = self.u32.RegisterWindowMessageW("TaskbarCreated")

        def wndproc(hwnd, msg, wp, lp):
            if msg == WM_TRAYICON:
                ev = lp & 0xFFFF
                if ev in (WM_RBUTTONUP, WM_LBUTTONUP, WM_CONTEXTMENU):
                    self._show_menu()
                    return 0
                if ev == WM_LBUTTONDBLCLK:
                    self.on_command_fn(CMD_SWITCHER)
                    return 0
            elif msg == WM_TIMER and wp == 1:
                self._ensure_tray_icon()
                return 0
            elif msg == WM_DEVICECHANGE and wp == DBT_DEVICEARRIVAL:
                self.on_command_fn(CMD_USB_ARRIVED)
                return 0
            elif (msg == WM_WTSSESSION_CHANGE and wp == WTS_SESSION_UNLOCK) or (msg == WM_POWERBROADCAST and wp == PBT_APMRESUMEAUTOMATIC):
                self.on_command_fn(CMD_SESSION_UNLOCK)
                return 0
            elif msg == WM_VOL_KEY:
                if wp == VK_VOLUME_UP:
                    self.on_command_fn(CMD_VOL_UP)
                elif wp == VK_VOLUME_DOWN:
                    self.on_command_fn(CMD_VOL_DOWN)
                elif wp == VK_VOLUME_MUTE:
                    self.on_command_fn(CMD_VOL_MUTE)
                return 0
            elif msg == WM_SCROLL_EVT:
                self.on_command_fn(CMD_SCROLL_UP if wp else CMD_SCROLL_DOWN)
                return 0
            elif wm_taskbar_created and msg == wm_taskbar_created:
                # Explorer / Taskbar restarted (e.g. after switching worlds) -> re-register tray icon!
                self._ensure_tray_icon()
                return 0
            elif msg == WM_CLOSE:
                self.u32.KillTimer(hwnd, 1)
                self.u32.DestroyWindow(hwnd)
                return 0
            elif msg == WM_DESTROY:
                self.u32.PostQuitMessage(0)
                return 0
            return self.u32.DefWindowProcW(hwnd, msg, wp, lp)

        # Keep strong reference to WNDPROC callback
        self._wndproc = WNDPROC(wndproc)

        wc = WNDCLASSW()
        wc.lpfnWndProc = self._wndproc
        wc.hInstance = hinst
        wc.lpszClassName = cls_name
        self.u32.RegisterClassW(ctypes.byref(wc))

        self.hwnd = self.u32.CreateWindowExW(0, cls_name, "Win11WorldsTray", 0, 0, 0, 0, 0, None, None, hinst, None)
        if not self.hwnd:
            return

        if self.icon_path and self.icon_path.exists():
            self.hicon = self.u32.LoadImageW(None, str(self.icon_path), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
        if not self.hicon:
            self.hicon = self.u32.LoadIconW(None, ctypes.cast(32512, wintypes.LPCWSTR))

        # Retry registration while Explorer's taskbar finishes booting after a world switch
        for _ in range(20):
            if self._stopped or self._ensure_tray_icon():
                break
            time.sleep(0.35)

        # Register native Windows Screen-Unlock notification (0% CPU!)
        wts_ok = False
        try:
            wts = ctypes.windll.wtsapi32
            wts.WTSRegisterSessionNotification.argtypes = [wintypes.HWND, wintypes.DWORD]
            wts.WTSRegisterSessionNotification.restype = wintypes.BOOL
            wts.WTSUnRegisterSessionNotification.argtypes = [wintypes.HWND]
            wts.WTSUnRegisterSessionNotification.restype = wintypes.BOOL
            wts_ok = bool(wts.WTSRegisterSessionNotification(self.hwnd, 0))
        except Exception:
            wts = None

        # Lightweight 5s self-healing watchdog (0% CPU): re-adds tray icon if Explorer ever drops it
        self.u32.SetTimer(self.hwnd, 1, 5000, None)

        # Clean low-level volume-key hook: suppresses duplicate stock Win11 volume OSD
        # ONLY while Themed Volume Bar HUD is enabled & active (100% pass-through when OFF/paused/fullscreen!)
        def ll_kbd_proc(nCode, wParam, lParam):
            if nCode == 0 and lParam:
                kb = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                vk = kb.vkCode
                if vk in (VK_VOLUME_MUTE, VK_VOLUME_DOWN, VK_VOLUME_UP):
                    try:
                        st = self.get_state_fn()
                        intercept = bool(st.get("vol_hud", False)) and not st.get("paused", False) and not st.get("fullscreen_paused", False)
                    except Exception:
                        intercept = False
                    if intercept:
                        if wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                            self.u32.PostMessageW(self.hwnd, WM_VOL_KEY, vk, 0)
                        return 1  # Consume so stock Win11 bottom volume flyout doesn't double-show!
            return self.u32.CallNextHookEx(self.hhook, nCode, wParam, lParam)

        self._kbd_hook_proc = HOOKPROC(ll_kbd_proc)
        self.hhook = self.u32.SetWindowsHookExW(WH_KEYBOARD_LL, self._kbd_hook_proc, None, 0)

        # Ultra-lightweight pass-through scroll wheel hook (never blocks scrolling; throttled >= 45ms!)
        def ll_mouse_proc(nCode, wParam, lParam):
            if nCode == 0 and wParam == WM_MOUSEWHEEL and lParam:
                now_m = time.perf_counter()
                if (now_m - self._last_scroll_t) >= 0.045:
                    ms = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                    delta = ctypes.c_short((ms.mouseData >> 16) & 0xFFFF).value
                    if delta != 0:
                        self._last_scroll_t = now_m
                        self.u32.PostMessageW(self.hwnd, WM_SCROLL_EVT, 1 if delta > 0 else 0, 0)
            return self.u32.CallNextHookEx(self.hmhook, nCode, wParam, lParam)

        self._mouse_hook_proc = HOOKPROC(ll_mouse_proc)
        self.hmhook = self.u32.SetWindowsHookExW(WH_MOUSE_LL, self._mouse_hook_proc, None, 0)

        # Zero-flicker native Win11 Hardware Brightness/Volume OSD suppressor (0% CPU event-driven!)
        # Hides ONLY the small centered bottom XamlExplorerHostIslandWindow when our Brightness/Volume HUD is ON.
        self.u32.SetWinEventHook.argtypes = [
            wintypes.DWORD, wintypes.DWORD, wintypes.HMODULE, WINEVENTPROC,
            wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
        ]
        self.u32.SetWinEventHook.restype = wintypes.HANDLE
        self.u32.UnhookWinEvent.argtypes = [wintypes.HANDLE]
        self.u32.UnhookWinEvent.restype = wintypes.BOOL
        self.u32.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
        self.u32.ShowWindowAsync.restype = wintypes.BOOL
        self.u32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        self.u32.GetSystemMetrics.argtypes = [ctypes.c_int]

        def winevent_cb(_h_hook, _evt, hwnd_ev, id_obj, _id_child, _tid, _time):
            if id_obj != 0 or not hwnd_ev:
                return
            try:
                cls_b = ctypes.create_unicode_buffer(64)
                self.u32.GetClassNameW(hwnd_ev, cls_b, 64)
                if cls_b.value != "XamlExplorerHostIslandWindow":
                    return
                ttl_b = ctypes.create_unicode_buffer(64)
                self.u32.GetWindowTextW(hwnd_ev, ttl_b, 64)
                if ttl_b.value:
                    return
                rc = wintypes.RECT()
                if not self.u32.GetWindowRect(hwnd_ev, ctypes.byref(rc)):
                    return
                w = rc.right - rc.left
                hh = rc.bottom - rc.top
                sw = self.u32.GetSystemMetrics(0)
                sh = self.u32.GetSystemMetrics(1)
                cx = (rc.left + rc.right) * 0.5
                if not (110 <= w <= 380 and 32 <= hh <= 120 and abs(cx - sw * 0.5) < 140 and rc.bottom >= sh - 140):
                    return
                st = self.get_state_fn()
                if (st.get("brightness_hud", False) or st.get("vol_hud", False)) and not st.get("paused", False) and not st.get("fullscreen_paused", False):
                    self.u32.ShowWindowAsync(hwnd_ev, 0)
            except Exception:
                pass

        self._winevent_proc = WINEVENTPROC(winevent_cb)
        self.hwe_hook = self.u32.SetWinEventHook(
            EVENT_OBJECT_SHOW, EVENT_OBJECT_SHOW, None, self._winevent_proc,
            0, 0, WINEVENT_OUTOFCONTEXT | WINEVENT_SKIPOWNPROCESS,
        )
        self.hwe_uncloak_hook = self.u32.SetWinEventHook(
            EVENT_OBJECT_UNCLOAKED, EVENT_OBJECT_UNCLOAKED, None, self._winevent_proc,
            0, 0, WINEVENT_OUTOFCONTEXT | WINEVENT_SKIPOWNPROCESS,
        )

        msg = MSG()
        while self.u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            self.u32.TranslateMessage(ctypes.byref(msg))
            self.u32.DispatchMessageW(ctypes.byref(msg))

        if self.hwe_uncloak_hook:
            self.u32.UnhookWinEvent(self.hwe_uncloak_hook)
            self.hwe_uncloak_hook = None
        if self.hwe_hook:
            self.u32.UnhookWinEvent(self.hwe_hook)
            self.hwe_hook = None
        if self.hmhook:
            self.u32.UnhookWindowsHookEx(self.hmhook)
            self.hmhook = None
        if self.hhook:
            self.u32.UnhookWindowsHookEx(self.hhook)
            self.hhook = None
        if wts_ok and wts:
            try:
                wts.WTSUnRegisterSessionNotification(self.hwnd)
            except Exception:
                pass

        nid_del = NOTIFYICONDATAW()
        nid_del.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid_del.hWnd = self.hwnd
        nid_del.uID = 1
        self.s32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid_del))
        if self.hicon and self.icon_path and self.icon_path.exists():
            self.u32.DestroyIcon(self.hicon)
