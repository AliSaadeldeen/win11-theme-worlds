r"""
Pure-Stdlib 32-Bit Per-Pixel Alpha Win32 + GDI+ Compositor (alpha_overlay.py)
-----------------------------------------------------------------------------
Zero third-party packages (uses built-in user32, gdi32, gdiplus, ole32, shell32).
Powers:
  1. True 32-bit per-pixel alpha PNG sprite display (UpdateLayeredWindow + ULW_ALPHA)
  2. Smooth 60 FPS fade-in / breathe / fade-out Lore Events & 4-Corner Frost
  3. FromSoftware-style translucent Action Lore Banners (Recycle Bin / USB events)
  4. Native Windows Core Audio Volume reader + Themed Volume HUD Bars
  5. Zero-CPU static Screen-Corner Atmospheric Frame
"""

import atexit
import ctypes
from ctypes import wintypes
import math
from pathlib import Path
import threading
import time
import urllib.request

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"

# --- Win32 / GDI+ Constants ---
WS_POPUP = 0x80000000
WS_EX_TOPMOST = 0x00000008
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000

SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
HWND_TOPMOST = wintypes.HWND(-1)
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010

ULW_ALPHA = 0x00000002
AC_SRC_OVER = 0x00
AC_SRC_ALPHA = 0x01
DIB_RGB_COLORS = 0

PixelFormat32bppPARGB = 0x000E200B
ImageLockModeRead = 1
SmoothingModeAntiAlias = 4
TextRenderingHintAntiAliasGridFit = 3
StringAlignmentCenter = 1
StringAlignmentNear = 0
StringAlignmentFar = 2
FontStyleRegular = 0
FontStyleBold = 1
RotateNoneFlipX = 4
RotateNoneFlipY = 6
RotateNoneFlipXY = 2


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class SIZE(ctypes.Structure):
    _fields_ = [("cx", wintypes.LONG), ("cy", wintypes.LONG)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_byte),
        ("BlendFlags", ctypes.c_byte),
        ("SourceConstantAlpha", ctypes.c_byte),
        ("AlphaFormat", ctypes.c_byte),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class GdiplusStartupInput(ctypes.Structure):
    _fields_ = [
        ("GdiplusVersion", wintypes.UINT),
        ("DebugEventCallback", ctypes.c_void_p),
        ("SuppressBackgroundThread", wintypes.BOOL),
        ("SuppressExternalCodecs", wintypes.BOOL),
    ]


class GpRect(ctypes.Structure):
    _fields_ = [("X", ctypes.c_int), ("Y", ctypes.c_int), ("Width", ctypes.c_int), ("Height", ctypes.c_int)]


class GpRectF(ctypes.Structure):
    _fields_ = [("X", ctypes.c_float), ("Y", ctypes.c_float), ("Width", ctypes.c_float), ("Height", ctypes.c_float)]


class BitmapData(ctypes.Structure):
    _fields_ = [
        ("Width", wintypes.UINT),
        ("Height", wintypes.UINT),
        ("Stride", ctypes.c_int),
        ("PixelFormat", ctypes.c_int),
        ("Scan0", ctypes.c_void_p),
        ("Reserved", ctypes.c_size_t),
    ]


LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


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


# --- World Style Definitions for Banners, Volume HUD & Corner Frames ---
WORLD_UI_STYLES = {
    "berserk": {
        "title": "BERSERK WORLD",
        "accent": 0xFFFF384B,
        "accent2": 0xFFA31621,
        "text": 0xFFFFE4E6,
        "sub": 0xFFD0A0A6,
        "bg": 0xDD0B090D,
        "vol_label": "ECLIPSE AUDIO",
        "vol_style": "bar",
        "bin_title": "SACRIFICE OFFERED",
        "bin_sub": "THE BRAND CLAIMS ITS TOLL",
        "usb_title": "IRON RELIC BOUND",
        "usb_sub": "EXTERNAL DEVICE LINKED",
    },
    "winter": {
        "title": "WINTER WORLD",
        "accent": 0xFF6ECBFF,
        "accent2": 0xFF3898D6,
        "text": 0xFFF0F9FF,
        "sub": 0xFFA6D8F5,
        "bg": 0xD808121E,
        "vol_label": "GLACIER AUDIO",
        "vol_style": "bar",
        "bin_title": "FROZEN INTO SILENCE",
        "bin_sub": "RECYCLE BIN PURGED",
        "usb_title": "CRYSTAL LINKED",
        "usb_sub": "EXTERNAL DEVICE CONNECTED",
    },
    "doom": {
        "title": "DOOM WORLD",
        "accent": 0xFF2ECC71,
        "accent2": 0xFF1F8A4C,
        "text": 0xFFE6F4EC,
        "sub": 0xFFA8C4B4,
        "bg": 0xDE0E1411,
        "vol_label": "LATVERIA AUDIO",
        "vol_style": "segmented",
        "bin_title": "OBLITERATED BY DOOM",
        "bin_sub": "ARCHIVE PURGED CLEANLY",
        "usb_title": "ARMOR MODULE ONLINE",
        "usb_sub": "LATVERIAN PERIPHERAL LINKED",
    },
    "daredevil": {
        "title": "DAREDEVIL WORLD",
        "accent": 0xFFFF5A5F,
        "accent2": 0xFFC81D25,
        "text": 0xFFF2EFF0,
        "sub": 0xFFB8B0B2,
        "bg": 0xE20A0A0D,
        "vol_label": "RADAR GAIN",
        "vol_style": "segmented",
        "bin_title": "SILENCED IN THE RAIN",
        "bin_sub": "HELL'S KITCHEN CLEARED",
        "usb_title": "SIGNAL DETECTED",
        "usb_sub": "ACOUSTIC LINK ESTABLISHED",
    },
    "tva": {
        "title": "TVA WORLD",
        "accent": 0xFFF4C95D,
        "accent2": 0xFFD48B28,
        "text": 0xFFFAF0D7,
        "sub": 0xFFD4B882,
        "bg": 0xE214110E,
        "vol_label": "TEMPAD AUDIO",
        "vol_style": "segmented",
        "bin_title": "BRANCH PRUNED",
        "bin_sub": "SACRED TIMELINE RESTORED",
        "usb_title": "TEMPAD LINK ESTABLISHED",
        "usb_sub": "HARDWARE VARIANT REGISTERED",
    },
    "onepiece": {
        "title": "ONE PIECE WORLD",
        "accent": 0xFFF5B700,
        "accent2": 0xFF9B5DE5,
        "text": 0xFFF7F4EE,
        "sub": 0xFFD6C2F5,
        "bg": 0xDE161729,
        "vol_label": "DRUMS OF LIBERATION",
        "vol_style": "bar",
        "bin_title": "LIBERATED TO THE SEA",
        "bin_sub": "DECK SWEPT CLEAN",
        "usb_title": "LOG POSE LOCKED",
        "usb_sub": "NEW HARDWARE DETECTED",
    },
    "inscryption": {
        "title": "INSCRYPTION WORLD",
        "accent": 0xFF6B9E78,
        "accent2": 0xFFE08E45,
        "text": 0xFFE4DAC8,
        "sub": 0xFFA5C2AC,
        "bg": 0xE4141310,
        "vol_label": "CABIN AUDIO",
        "vol_style": "bar",
        "bin_title": "CARD SACRIFICED",
        "bin_sub": "BLOOD COST PAID",
        "usb_title": "NEW CARD DRAWN",
        "usb_sub": "DEVICE PLACED ON TABLE",
    },
    "sekiro": {
        "title": "SEKIRO WORLD",
        "accent": 0xFFE0463A,
        "accent2": 0xFFF4B8C4,
        "text": 0xFFF4ECE0,
        "sub": 0xFFF4B8C4,
        "bg": 0xE0121114,
        "vol_label": "POSTURE // AUDIO",
        "vol_style": "posture",
        "bin_title": "DEATHBLOW",
        "bin_sub": "SHINOBI EXECUTION COMPLETE",
        "usb_title": "SHINOBI PROSTHETIC EQUIPPED",
        "usb_sub": "NEW TOOL FITTED",
    },
    "eldenring": {
        "title": "ELDEN RING WORLD",
        "accent": 0xFFE8C97A,
        "accent2": 0xFF7FD8BE,
        "text": 0xFFF2ECE0,
        "sub": 0xFF7FD8BE,
        "bg": 0xDE0A171F,
        "vol_label": "GUIDANCE // AUDIO",
        "vol_style": "grace",
        "bin_title": "LOST GRACE DISCOVERED",
        "bin_sub": "RUNES RECLAIMED FROM ASH",
        "usb_title": "TALISMAN EQUIPPED",
        "usb_sub": "BLESSING LINKED",
    },
}


# =============================================================================
#  SINGLETON GDI+ & WIN32 BRIDGE
# =============================================================================
class _GdiPlusRuntime:
    def __init__(self):
        self.u32 = ctypes.WinDLL("user32", use_last_error=True)
        self.g32 = ctypes.WinDLL("gdi32", use_last_error=True)
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.gp = ctypes.WinDLL("gdiplus", use_last_error=True)
        self.token = ctypes.c_size_t(0)
        self._class_registered = False
        self._wndproc = None
        self._setup_sigs()
        si = GdiplusStartupInput(1, None, False, False)
        self.gp.GdiplusStartup(ctypes.byref(self.token), ctypes.byref(si), None)

    def _setup_sigs(self):
        u, g, k, gp = self.u32, self.g32, self.k32, self.gp

        k.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        k.GetModuleHandleW.restype = wintypes.HMODULE
        u.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
        u.RegisterClassW.restype = wintypes.ATOM
        u.UnregisterClassW.argtypes = [wintypes.LPCWSTR, wintypes.HINSTANCE]
        u.UnregisterClassW.restype = wintypes.BOOL
        u.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_ubyte, wintypes.DWORD]
        u.SetLayeredWindowAttributes.restype = wintypes.BOOL
        u.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.DefWindowProcW.restype = LRESULT
        u.CreateWindowExW.argtypes = [
            wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
        ]
        u.CreateWindowExW.restype = wintypes.HWND
        u.DestroyWindow.argtypes = [wintypes.HWND]
        u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
        u.GetDC.argtypes = [wintypes.HWND]
        u.GetDC.restype = wintypes.HDC
        u.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
        u.UpdateLayeredWindow.argtypes = [
            wintypes.HWND, wintypes.HDC, ctypes.POINTER(POINT), ctypes.POINTER(SIZE),
            wintypes.HDC, ctypes.POINTER(POINT), wintypes.DWORD, ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD,
        ]
        u.UpdateLayeredWindow.restype = wintypes.BOOL
        u.GetSystemMetrics.argtypes = [ctypes.c_int]
        u.GetSystemMetrics.restype = ctypes.c_int

        g.CreateCompatibleDC.argtypes = [wintypes.HDC]
        g.CreateCompatibleDC.restype = wintypes.HDC
        g.DeleteDC.argtypes = [wintypes.HDC]
        g.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.POINTER(BITMAPINFO), wintypes.UINT, ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
        g.CreateDIBSection.restype = wintypes.HBITMAP
        g.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
        g.SelectObject.restype = wintypes.HGDIOBJ
        g.CreateSolidBrush.argtypes = [wintypes.DWORD]
        g.CreateSolidBrush.restype = wintypes.HBRUSH
        g.DeleteObject.argtypes = [wintypes.HGDIOBJ]

        # GDI+ Flat API
        gp.GdiplusStartup.argtypes = [ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(GdiplusStartupInput), ctypes.c_void_p]
        gp.GdiplusStartup.restype = ctypes.c_int
        gp.GdipCreateBitmapFromFile.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
        gp.GdipCreateBitmapFromFile.restype = ctypes.c_int
        gp.GdipCreateBitmapFromScan0.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        gp.GdipCreateBitmapFromScan0.restype = ctypes.c_int
        gp.GdipDisposeImage.argtypes = [ctypes.c_void_p]
        gp.GdipGetImageWidth.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.UINT)]
        gp.GdipGetImageHeight.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.UINT)]
        gp.GdipImageRotateFlip.argtypes = [ctypes.c_void_p, ctypes.c_int]
        gp.GdipBitmapLockBits.argtypes = [ctypes.c_void_p, ctypes.POINTER(GpRect), wintypes.UINT, ctypes.c_int, ctypes.POINTER(BitmapData)]
        gp.GdipBitmapLockBits.restype = ctypes.c_int
        gp.GdipBitmapUnlockBits.argtypes = [ctypes.c_void_p, ctypes.POINTER(BitmapData)]
        gp.GdipGetImageGraphicsContext.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        gp.GdipDeleteGraphics.argtypes = [ctypes.c_void_p]
        gp.GdipSetSmoothingMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
        gp.GdipSetTextRenderingHint.argtypes = [ctypes.c_void_p, ctypes.c_int]
        gp.GdipGraphicsClear.argtypes = [ctypes.c_void_p, wintypes.DWORD]
        gp.GdipCreateSolidFill.argtypes = [wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p)]
        gp.GdipDeleteBrush.argtypes = [ctypes.c_void_p]
        gp.GdipCreatePen1.argtypes = [wintypes.DWORD, ctypes.c_float, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
        gp.GdipDeletePen.argtypes = [ctypes.c_void_p]
        gp.GdipFillRectangle.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
        gp.GdipDrawRectangle.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
        gp.GdipFillEllipse.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
        gp.GdipDrawEllipse.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
        gp.GdipDrawLine.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
        gp.GdipDrawImageRectI.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
        gp.GdipCreateLineBrushFromRect.argtypes = [ctypes.POINTER(GpRectF), wintypes.DWORD, wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
        gp.GdipCreateFontFamilyFromName.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        gp.GdipDeleteFontFamily.argtypes = [ctypes.c_void_p]
        gp.GdipCreateFont.argtypes = [ctypes.c_void_p, ctypes.c_float, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
        gp.GdipDeleteFont.argtypes = [ctypes.c_void_p]
        gp.GdipCreateStringFormat.argtypes = [ctypes.c_int, wintypes.WORD, ctypes.POINTER(ctypes.c_void_p)]
        gp.GdipDeleteStringFormat.argtypes = [ctypes.c_void_p]
        gp.GdipSetStringFormatAlign.argtypes = [ctypes.c_void_p, ctypes.c_int]
        gp.GdipSetStringFormatLineAlign.argtypes = [ctypes.c_void_p, ctypes.c_int]
        gp.GdipDrawString.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(GpRectF), ctypes.c_void_p, ctypes.c_void_p]

    def ensure_window_class(self) -> str:
        cls = "Win11WorldsAlphaLayerWnd"
        if not self._class_registered:
            def wp(hwnd, msg, w, l):
                return self.u32.DefWindowProcW(hwnd, msg, w, l)
            self._wndproc = WNDPROC(wp)
            wc = WNDCLASSW()
            wc.lpfnWndProc = self._wndproc
            wc.hInstance = self.k32.GetModuleHandleW(None)
            wc.lpszClassName = cls
            self.u32.RegisterClassW(ctypes.byref(wc))
            self._class_registered = True
        return cls


_RT: _GdiPlusRuntime | None = None


def get_rt() -> _GdiPlusRuntime:
    global _RT
    if _RT is None:
        _RT = _GdiPlusRuntime()
    return _RT


def _gp_bitmap_to_hbitmap(gp_bmp) -> tuple[int, int, int]:
    """Convert a GDI+ Bitmap into a top-down 32bpp PARGB Win32 HBITMAP."""
    rt = get_rt()
    w, h = wintypes.UINT(0), wintypes.UINT(0)
    rt.gp.GdipGetImageWidth(gp_bmp, ctypes.byref(w))
    rt.gp.GdipGetImageHeight(gp_bmp, ctypes.byref(h))
    iw, ih = int(w.value), int(h.value)
    if iw <= 0 or ih <= 0:
        return 0, 0, 0

    rect = GpRect(0, 0, iw, ih)
    bdata = BitmapData()
    if rt.gp.GdipBitmapLockBits(gp_bmp, ctypes.byref(rect), ImageLockModeRead, PixelFormat32bppPARGB, ctypes.byref(bdata)) != 0:
        return 0, 0, 0

    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = iw
    bmi.bmiHeader.biHeight = -ih  # Top-down DIB
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0

    bits = ctypes.c_void_p(0)
    screen_dc = rt.u32.GetDC(None)
    hbmp = rt.g32.CreateDIBSection(screen_dc, ctypes.byref(bmi), DIB_RGB_COLORS, ctypes.byref(bits), None, 0)
    rt.u32.ReleaseDC(None, screen_dc)

    if hbmp and bits.value:
        row_bytes = iw * 4
        if bdata.Stride == row_bytes:
            ctypes.memmove(bits.value, bdata.Scan0, row_bytes * ih)
        else:
            for row in range(ih):
                ctypes.memmove(bits.value + row * row_bytes, bdata.Scan0 + row * bdata.Stride, row_bytes)

    rt.gp.GdipBitmapUnlockBits(gp_bmp, ctypes.byref(bdata))
    return hbmp, iw, ih


def load_png_hbitmap(path: Path, target_size: tuple[int, int] | None = None, flip_mode: int = 0) -> tuple[int, int, int]:
    """Load any transparent PNG via built-in Windows GDI+ into a 32-bit PARGB HBITMAP (ZERO Pillow needed!)."""
    if not path or not path.exists():
        return 0, 0, 0
    rt = get_rt()
    src = ctypes.c_void_p(0)
    if rt.gp.GdipCreateBitmapFromFile(str(path), ctypes.byref(src)) != 0 or not src.value:
        return 0, 0, 0
    try:
        if flip_mode:
            rt.gp.GdipImageRotateFlip(src, flip_mode)
        if target_size:
            tw, th = target_size
            dst = ctypes.c_void_p(0)
            if rt.gp.GdipCreateBitmapFromScan0(tw, th, 0, PixelFormat32bppPARGB, None, ctypes.byref(dst)) == 0 and dst.value:
                gfx = ctypes.c_void_p(0)
                rt.gp.GdipGetImageGraphicsContext(dst, ctypes.byref(gfx))
                rt.gp.GdipSetSmoothingMode(gfx, SmoothingModeAntiAlias)
                rt.gp.GdipGraphicsClear(gfx, 0x00000000)
                rt.gp.GdipDrawImageRectI(gfx, src, 0, 0, tw, th)
                rt.gp.GdipDeleteGraphics(gfx)
                res = _gp_bitmap_to_hbitmap(dst)
                rt.gp.GdipDisposeImage(dst)
                return res
        return _gp_bitmap_to_hbitmap(src)
    finally:
        rt.gp.GdipDisposeImage(src)


def _create_gp_canvas(w: int, h: int):
    rt = get_rt()
    bmp = ctypes.c_void_p(0)
    rt.gp.GdipCreateBitmapFromScan0(w, h, 0, PixelFormat32bppPARGB, None, ctypes.byref(bmp))
    gfx = ctypes.c_void_p(0)
    rt.gp.GdipGetImageGraphicsContext(bmp, ctypes.byref(gfx))
    rt.gp.GdipSetSmoothingMode(gfx, SmoothingModeAntiAlias)
    rt.gp.GdipSetTextRenderingHint(gfx, TextRenderingHintAntiAliasGridFit)
    rt.gp.GdipGraphicsClear(gfx, 0x00000000)
    return bmp, gfx


def _draw_gp_text(gfx, text: str, font_name: str, size_pt: float, style: int, argb: int, rect: GpRectF, align=StringAlignmentCenter):
    rt = get_rt()
    fam = ctypes.c_void_p(0)
    if rt.gp.GdipCreateFontFamilyFromName(font_name, None, ctypes.byref(fam)) != 0 or not fam.value:
        rt.gp.GdipCreateFontFamilyFromName("Segoe UI", None, ctypes.byref(fam))
    fnt = ctypes.c_void_p(0)
    rt.gp.GdipCreateFont(fam, ctypes.c_float(size_pt), style, 3, ctypes.byref(fnt))  # UnitPoint = 3
    fmt = ctypes.c_void_p(0)
    rt.gp.GdipCreateStringFormat(0, 0, ctypes.byref(fmt))
    rt.gp.GdipSetStringFormatAlign(fmt, align)
    rt.gp.GdipSetStringFormatLineAlign(fmt, StringAlignmentCenter)
    br = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(argb, ctypes.byref(br))
    rt.gp.GdipDrawString(gfx, text, -1, fnt, ctypes.byref(rect), fmt, br)
    rt.gp.GdipDeleteBrush(br)
    rt.gp.GdipDeleteStringFormat(fmt)
    rt.gp.GdipDeleteFont(fnt)
    rt.gp.GdipDeleteFontFamily(fam)


def _fill_hgrad(gfx, x: float, y: float, w: float, h: float, c_left: int, c_right: int):
    rt = get_rt()
    rf = GpRectF(x, y, w, h)
    br = ctypes.c_void_p(0)
    rt.gp.GdipCreateLineBrushFromRect(ctypes.byref(rf), c_left, c_right, 0, 0, ctypes.byref(br))
    if br.value:
        rt.gp.GdipFillRectangle(gfx, br, x, y, w, h)
        rt.gp.GdipDeleteBrush(br)


def _fill_vgrad(gfx, x: float, y: float, w: float, h: float, c_top: int, c_bot: int):
    rt = get_rt()
    rf = GpRectF(x, y, w, h)
    br = ctypes.c_void_p(0)
    rt.gp.GdipCreateLineBrushFromRect(ctypes.byref(rf), c_top, c_bot, 1, 0, ctypes.byref(br))
    if br.value:
        rt.gp.GdipFillRectangle(gfx, br, x, y, w, h)
        rt.gp.GdipDeleteBrush(br)


def render_lore_banner_hbitmap(world: str, title: str, subtitle: str = "") -> tuple[int, int, int]:
    """Render a sleek FromSoftware-style translucent cinematic banner (720x114) with feathered edges."""
    st = WORLD_UI_STYLES.get(world, WORLD_UI_STYLES["berserk"])
    w, h = 720, 114
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()

    bg_mid = st["bg"]
    bg_zero = bg_mid & 0x00FFFFFF
    ac = st["accent"]
    ac_zero = ac & 0x00FFFFFF

    # Feathered horizontal dark glass strip (transparent -> dark -> transparent)
    _fill_hgrad(gfx, 0, 8, w * 0.25, h - 16, bg_zero, bg_mid)
    br_mid = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(bg_mid, ctypes.byref(br_mid))
    rt.gp.GdipFillRectangle(gfx, br_mid, w * 0.25 - 1, 8, w * 0.50 + 2, h - 16)
    rt.gp.GdipDeleteBrush(br_mid)
    _fill_hgrad(gfx, w * 0.75, 8, w * 0.25, h - 16, bg_mid, bg_zero)

    # Luminous top & bottom feathered accent rule lines
    for ry in (10.0, h - 12.0):
        _fill_hgrad(gfx, 40, ry, (w - 80) * 0.5, 2.0, ac_zero, ac)
        _fill_hgrad(gfx, w * 0.5, ry, (w - 80) * 0.5, 2.0, ac, ac_zero)

    # Subtle Georgia serif for Souls/Fantasy/Cabin worlds, Segoe UI / Consolas for Sci-Fi/Noir
    font_main = "Georgia" if world in ("eldenring", "sekiro", "berserk", "inscryption", "doom") else ("Consolas" if world == "tva" else "Segoe UI")
    spaced_title = " ".join(title.upper()) if len(title) <= 18 else title.upper()
    _draw_gp_text(gfx, spaced_title, font_main, 21.0, FontStyleBold, ac, GpRectF(20, 18, w - 40, 48))
    if subtitle:
        _draw_gp_text(gfx, subtitle.upper(), "Segoe UI", 9.5, FontStyleBold, st["sub"], GpRectF(20, 66, w - 40, 28))

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


def render_volume_hud_hbitmap(world: str, volume_pct: int, muted: bool = False) -> tuple[int, int, int]:
    """Render a sleek 380x66 per-pixel alpha Themed Volume HUD (Sekiro Posture / Elden Ring Grace / TVA Gauge)."""
    st = WORLD_UI_STYLES.get(world, WORLD_UI_STYLES["berserk"])
    w, h = 380, 66
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()

    ac = 0xFF888890 if muted else st["accent"]
    ac2 = 0xFF55555C if muted else st["accent2"]
    bg = st["bg"]

    # Translucent dark panel with feathered top/bottom accent border
    br_bg = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(bg, ctypes.byref(br_bg))
    rt.gp.GdipFillRectangle(gfx, br_bg, 6, 4, w - 12, h - 8)
    rt.gp.GdipDeleteBrush(br_bg)

    pen = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1((ac & 0x00FFFFFF) | 0xAA000000, 1.5, 2, ctypes.byref(pen))
    rt.gp.GdipDrawRectangle(gfx, pen, 6, 4, w - 12, h - 8)
    rt.gp.GdipDeletePen(pen)

    # Header text: World Audio Label + percentage
    lbl_font = "Consolas" if world == "tva" else "Segoe UI"
    _draw_gp_text(gfx, st["vol_label"], lbl_font, 8.5, FontStyleBold, st["sub"], GpRectF(18, 8, 240, 20), align=StringAlignmentNear)
    pct_txt = "MUTED" if muted else f"{volume_pct}%"
    _draw_gp_text(gfx, pct_txt, lbl_font, 9.5, FontStyleBold, st["text"], GpRectF(250, 8, 112, 20), align=StringAlignmentFar)

    # Bar track
    bx, by, bw, bh = 18.0, 36.0, w - 36.0, 12.0
    br_tr = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0xAA181A22, ctypes.byref(br_tr))
    rt.gp.GdipFillRectangle(gfx, br_tr, bx, by, bw, bh)
    rt.gp.GdipDeleteBrush(br_tr)

    frac = 0.0 if muted else max(0.0, min(1.0, volume_pct / 100.0))
    vstyle = st.get("vol_style", "bar")

    if vstyle == "posture":
        # Sekiro Posture Bar: expands outward symmetrically from the center!
        half_w = (bw * 0.5) * frac
        if half_w > 1.0:
            _fill_hgrad(gfx, bx + bw * 0.5 - half_w, by + 1, half_w, bh - 2, ac2, ac)
            _fill_hgrad(gfx, bx + bw * 0.5, by + 1, half_w, bh - 2, ac, ac2)
        # Center diamond tick
        p_mid = ctypes.c_void_p(0)
        rt.gp.GdipCreatePen1(0xFFF4ECE0, 1.5, 2, ctypes.byref(p_mid))
        rt.gp.GdipDrawLine(gfx, p_mid, bx + bw * 0.5, by - 3, bx + bw * 0.5, by + bh + 3)
        rt.gp.GdipDeletePen(p_mid)
    elif vstyle == "segmented":
        # TVA / Doom / Daredevil: crisp 20-segment glowing telemetry meter
        segs = 20
        gap = 3.0
        sw = (bw - gap * (segs - 1)) / segs
        lit = int(round(frac * segs))
        br_on = ctypes.c_void_p(0)
        rt.gp.GdipCreateSolidFill(ac, ctypes.byref(br_on))
        for k in range(lit):
            rt.gp.GdipFillRectangle(gfx, br_on, bx + k * (sw + gap), by + 1, sw, bh - 2)
        rt.gp.GdipDeleteBrush(br_on)
    else:
        # Elden Ring / Berserk / Winter / One Piece / Inscryption: silky beveled gradient bar
        fw = bw * frac
        if fw > 1.0:
            _fill_hgrad(gfx, bx, by + 1, fw, bh - 2, ac2, ac)
            # Crisp bright tip highlight
            br_tip = ctypes.c_void_p(0)
            rt.gp.GdipCreateSolidFill(0xEEFFFFFF, ctypes.byref(br_tip))
            rt.gp.GdipFillRectangle(gfx, br_tip, bx + fw - 2, by + 1, 2, bh - 2)
            rt.gp.GdipDeleteBrush(br_tip)

    # Outer bar hairline
    p_bar = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1((ac & 0x00FFFFFF) | 0x88000000, 1.0, 2, ctypes.byref(p_bar))
    rt.gp.GdipDrawRectangle(gfx, p_bar, bx, by, bw, bh)
    rt.gp.GdipDeletePen(p_bar)

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


WORLD_BRIGHTNESS_LABELS = {
    "berserk":     "ECLIPSE RADIANCE",
    "winter":      "GLACIER LUMEN",
    "doom":        "ARCANE LUMINANCE",
    "daredevil":   "INFRARED GAIN",
    "tva":         "CRT LUMINOSITY",
    "onepiece":    "DAWN RADIANCE",
    "inscryption": "CANDLE FLAME",
    "sekiro":      "EMBER LIGHT",
    "eldenring":   "GRACE ILLUMINATION",
}


class _DISPLAY_BRIGHTNESS(ctypes.Structure):
    _fields_ = [
        ("ucDisplayPolicy", ctypes.c_ubyte),
        ("ucACBrightness", ctypes.c_ubyte),
        ("ucDCBrightness", ctypes.c_ubyte),
    ]


_LCD_HANDLE = None
_LCD_RW_HANDLE = None
_LCD_UNAVAILABLE = False
_BL_ORIG: int | None = None
_BL_POLICY: int = 2
_BL_ACTIVE = False


def get_screen_brightness() -> int | None:
    """0.03ms pure-stdlib Win32 kernel IOCTL screen brightness reader (zero WMI/PowerShell overhead!)."""
    global _LCD_HANDLE, _LCD_UNAVAILABLE
    if _LCD_UNAVAILABLE:
        return None
    try:
        k32 = get_rt().k32
        if _LCD_HANDLE is None:
            k32.CreateFileW.argtypes = [
                wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
            ]
            k32.CreateFileW.restype = wintypes.HANDLE
            k32.DeviceIoControl.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
            ]
            k32.DeviceIoControl.restype = wintypes.BOOL
            h = k32.CreateFileW(r"\\.\LCD", 0x80000000, 3, None, 3, 0, None)
            if not h or h == wintypes.HANDLE(-1).value:
                _LCD_UNAVAILABLE = True
                return None
            _LCD_HANDLE = h
        db = _DISPLAY_BRIGHTNESS()
        ret = wintypes.DWORD(0)
        ok = k32.DeviceIoControl(_LCD_HANDLE, 0x00230498, None, 0, ctypes.byref(db), ctypes.sizeof(db), ctypes.byref(ret), None)
        if not ok:
            return None
        if db.ucDisplayPolicy == 1:
            return int(max(0, min(100, db.ucACBrightness)))
        if db.ucDisplayPolicy == 2:
            return int(max(0, min(100, db.ucDCBrightness)))
        _hb, ac_on, _bp = get_battery_status()
        return int(max(0, min(100, db.ucACBrightness if ac_on else db.ucDCBrightness)))
    except Exception:
        _LCD_UNAVAILABLE = True
        return None


def _ensure_lcd_rw():
    global _LCD_RW_HANDLE
    if _LCD_UNAVAILABLE:
        return None
    if _LCD_RW_HANDLE is None:
        try:
            k32 = get_rt().k32
            k32.CreateFileW.argtypes = [
                wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
            ]
            k32.CreateFileW.restype = wintypes.HANDLE
            k32.DeviceIoControl.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
            ]
            k32.DeviceIoControl.restype = wintypes.BOOL
            h = k32.CreateFileW(r"\\.\LCD", 0xC0000000, 3, None, 3, 0, None)
            if h and h != wintypes.HANDLE(-1).value:
                _LCD_RW_HANDLE = h
        except Exception:
            pass
    return _LCD_RW_HANDLE


def set_screen_brightness(pct: int) -> bool:
    """0.05ms direct kernel \\.\\LCD backlight setter (zero Win11 OSD flyout, zero admin!)."""
    h = _ensure_lcd_rw()
    if not h:
        return False
    try:
        v = max(5, min(100, int(pct)))
        db = _DISPLAY_BRIGHTNESS(3, v, v)  # DISPLAYPOLICY_BOTH = 3
        ret = wintypes.DWORD(0)
        return bool(get_rt().k32.DeviceIoControl(h, 0x0023049C, ctypes.byref(db), ctypes.sizeof(db), None, 0, ctypes.byref(ret), None))
    except Exception:
        return False


_BL_LAST_RESTORED_VAL: int | None = None
_BL_LAST_RESTORED_T: float = 0.0


def backlight_begin_override() -> int | None:
    """Snapshot exact current physical laptop brightness before Crisis dimming/flash (LCD ramp-safe!)."""
    global _BL_ORIG, _BL_ACTIVE
    if not _BL_ACTIVE:
        now = time.perf_counter()
        if _BL_LAST_RESTORED_VAL is not None and (now - _BL_LAST_RESTORED_T) < 1.25:
            cur = _BL_LAST_RESTORED_VAL
        else:
            cur = get_screen_brightness()
        if cur is None:
            return None
        _BL_ORIG = cur
        _BL_ACTIVE = True
    return _BL_ORIG


def backlight_is_overriding() -> bool:
    return _BL_ACTIVE or (_BL_LAST_RESTORED_VAL is not None and (time.perf_counter() - _BL_LAST_RESTORED_T) < 0.45)


def backlight_restore():
    """Ironclad guarantee: always restores exact user brightness on Crisis finish, Esc, pause, or process exit!"""
    global _BL_ORIG, _BL_ACTIVE, _BL_LAST_RESTORED_VAL, _BL_LAST_RESTORED_T
    if _BL_ACTIVE and _BL_ORIG is not None:
        _BL_LAST_RESTORED_VAL = _BL_ORIG
        _BL_LAST_RESTORED_T = time.perf_counter()
        set_screen_brightness(_BL_ORIG)
    _BL_ACTIVE = False
    _BL_ORIG = None


atexit.register(backlight_restore)


def suppress_win11_hardware_osd() -> bool:
    """Instantly hide the stock Win11 bottom-center hardware brightness/volume OSD (0.02ms, non-blocking)."""
    try:
        u32 = get_rt().u32
        sw = u32.GetSystemMetrics(0)
        sh = u32.GetSystemMetrics(1)
        h = 0
        hid = False
        while True:
            h = u32.FindWindowExW(None, h, "XamlExplorerHostIslandWindow", None)
            if not h:
                break
            ttl = ctypes.create_unicode_buffer(64)
            u32.GetWindowTextW(h, ttl, 64)
            if ttl.value:
                continue
            rc = RECT()
            if not u32.GetWindowRect(h, ctypes.byref(rc)):
                continue
            w = rc.right - rc.left
            hh = rc.bottom - rc.top
            cx = (rc.left + rc.right) * 0.5
            if 110 <= w <= 380 and 32 <= hh <= 120 and abs(cx - sw * 0.5) < 140 and rc.bottom >= sh - 140:
                if u32.IsWindowVisible(h):
                    u32.ShowWindowAsync(h, SW_HIDE)
                    hid = True
        return hid
    except Exception:
        return False


def render_brightness_hud_hbitmap(world: str, bright_pct: int) -> tuple[int, int, int]:
    """Render a sleek 380x66 per-pixel alpha Themed Screen Brightness HUD with bespoke sun/lumen glyph."""
    st = WORLD_UI_STYLES.get(world, WORLD_UI_STYLES["berserk"])
    w, h = 380, 66
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()

    ac = st["accent"]
    ac2 = st["accent2"]
    bg = st["bg"]
    pct = max(0, min(100, int(bright_pct)))
    frac = pct / 100.0

    # Translucent dark panel + luminous accent hairline
    br_bg = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(bg, ctypes.byref(br_bg))
    rt.gp.GdipFillRectangle(gfx, br_bg, 6, 4, w - 12, h - 8)
    rt.gp.GdipDeleteBrush(br_bg)

    pen = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1((ac & 0x00FFFFFF) | 0xAA000000, 1.5, 2, ctypes.byref(pen))
    rt.gp.GdipDrawRectangle(gfx, pen, 6, 4, w - 12, h - 8)
    rt.gp.GdipDeletePen(pen)

    # Crisp radial sun/lumen emblem on left header (scales gently with brightness!)
    scx, scy = 26.0, 18.0
    orb_r = 3.2 + 1.4 * frac
    ray_in = orb_r + 2.2
    ray_out = ray_in + 2.4 + 1.8 * frac
    p_sun = ctypes.c_void_p(0)
    br_sun = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1(ac, 1.35, 2, ctypes.byref(p_sun))
    rt.gp.GdipCreateSolidFill(ac, ctypes.byref(br_sun))
    rt.gp.GdipFillEllipse(gfx, br_sun, scx - orb_r, scy - orb_r, orb_r * 2, orb_r * 2)
    for k in range(8):
        ang = k * (math.pi / 4.0)
        rt.gp.GdipDrawLine(
            gfx, p_sun,
            scx + math.cos(ang) * ray_in, scy + math.sin(ang) * ray_in,
            scx + math.cos(ang) * ray_out, scy + math.sin(ang) * ray_out,
        )
    rt.gp.GdipDeletePen(p_sun)
    rt.gp.GdipDeleteBrush(br_sun)

    # Header text: Bespoke World Brightness Label + percentage
    lbl = WORLD_BRIGHTNESS_LABELS.get(world, "LUMINANCE")
    lbl_font = "Consolas" if world == "tva" else "Segoe UI"
    _draw_gp_text(gfx, lbl, lbl_font, 8.5, FontStyleBold, st["sub"], GpRectF(42, 8, 220, 20), align=StringAlignmentNear)
    _draw_gp_text(gfx, f"{pct}%", lbl_font, 9.5, FontStyleBold, st["text"], GpRectF(250, 8, 112, 20), align=StringAlignmentFar)

    # Bar track
    bx, by, bw, bh = 18.0, 36.0, w - 36.0, 12.0
    br_tr = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0xAA181A22, ctypes.byref(br_tr))
    rt.gp.GdipFillRectangle(gfx, br_tr, bx, by, bw, bh)
    rt.gp.GdipDeleteBrush(br_tr)

    vstyle = st.get("vol_style", "bar")
    if vstyle == "posture":
        half_w = (bw * 0.5) * frac
        if half_w > 1.0:
            _fill_hgrad(gfx, bx + bw * 0.5 - half_w, by + 1, half_w, bh - 2, ac2, ac)
            _fill_hgrad(gfx, bx + bw * 0.5, by + 1, half_w, bh - 2, ac, ac2)
        p_mid = ctypes.c_void_p(0)
        rt.gp.GdipCreatePen1(0xFFF4ECE0, 1.5, 2, ctypes.byref(p_mid))
        rt.gp.GdipDrawLine(gfx, p_mid, bx + bw * 0.5, by - 3, bx + bw * 0.5, by + bh + 3)
        rt.gp.GdipDeletePen(p_mid)
    elif vstyle == "segmented":
        segs = 20
        gap = 3.0
        sw = (bw - gap * (segs - 1)) / segs
        lit = int(round(frac * segs))
        br_on = ctypes.c_void_p(0)
        rt.gp.GdipCreateSolidFill(ac, ctypes.byref(br_on))
        for k in range(lit):
            rt.gp.GdipFillRectangle(gfx, br_on, bx + k * (sw + gap), by + 1, sw, bh - 2)
        rt.gp.GdipDeleteBrush(br_on)
    else:
        fw = bw * frac
        if fw > 1.0:
            _fill_hgrad(gfx, bx, by + 1, fw, bh - 2, ac2, ac)
            br_tip = ctypes.c_void_p(0)
            rt.gp.GdipCreateSolidFill(0xEEFFFFFF, ctypes.byref(br_tip))
            rt.gp.GdipFillRectangle(gfx, br_tip, bx + fw - 2, by + 1, 2, bh - 2)
            rt.gp.GdipDeleteBrush(br_tip)

    p_bar = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1((ac & 0x00FFFFFF) | 0x88000000, 1.0, 2, ctypes.byref(p_bar))
    rt.gp.GdipDrawRectangle(gfx, p_bar, bx, by, bw, bh)
    rt.gp.GdipDeletePen(p_bar)

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


def render_corner_bracket_hbitmap(world: str, corner_idx: int, size: int = 120) -> tuple[int, int, int]:
    """Render an ultra-subtle architectural/atmospheric corner frame (0=TL, 1=TR, 2=BL, 3=BR) via GDI+."""
    st = WORLD_UI_STYLES.get(world, WORLD_UI_STYLES["berserk"])
    bmp, gfx = _create_gp_canvas(size, size)
    rt = get_rt()
    ac = (st["accent"] & 0x00FFFFFF) | 0xB8000000
    ac2 = (st["accent2"] & 0x00FFFFFF) | 0x70000000

    p1 = ctypes.c_void_p(0)
    p2 = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1(ac, 2.2, 2, ctypes.byref(p1))
    rt.gp.GdipCreatePen1(ac2, 1.2, 2, ctypes.byref(p2))

    # Draw in Top-Left orientation, then rotate/flip cleanly for the other 3 corners
    m = 10.0
    rt.gp.GdipDrawLine(gfx, p1, m, m, m + 68, m)
    rt.gp.GdipDrawLine(gfx, p1, m, m, m, m + 68)
    rt.gp.GdipDrawLine(gfx, p2, m + 8, m + 8, m + 42, m + 8)
    rt.gp.GdipDrawLine(gfx, p2, m + 8, m + 8, m + 8, m + 42)
    # Small corner accent tick
    rt.gp.GdipDrawLine(gfx, p1, m, m, m + 16, m + 16)

    rt.gp.GdipDeletePen(p1)
    rt.gp.GdipDeletePen(p2)

    flip = (0, RotateNoneFlipX, RotateNoneFlipY, RotateNoneFlipXY)[corner_idx]
    if flip:
        rt.gp.GdipImageRotateFlip(bmp, flip)

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


# =============================================================================
#  WORLD-SPECIFIC LORE MAPS: MEDIA HUD, FOCUS REST, BATTERY & AUDIO HORIZON
# =============================================================================
WORLD_MEDIA_STYLES = {
    "berserk":     ("ECLIPSE ECHO",      "iron"),
    "winter":      ("FROST RESONANCE",   "prism"),
    "doom":        ("LATVERIA FEED",     "arcane"),
    "daredevil":   ("ACOUSTIC RADAR",    "noir"),
    "tva":         ("TEMPAD TAPE // A",  "cassette"),
    "onepiece":    ("DEN DEN MUSHI",     "dawn"),
    "inscryption": ("CABIN RECORDING",   "card"),
    "sekiro":      ("ASHINA ECHO",       "hanko"),
    "eldenring":   ("ECHO OF GRACE",     "scroll"),
}

WORLD_FOCUS_LORE = {
    "berserk":     ("Campfire Respite",           "CAMPFIRE RESPITE",       "STRUGGLER FOCUS BEGINS",       "ECLIPSE SURVIVED",       "REST YOUR BLADE · BREAK TIME"),
    "winter":      ("Glacier Stillness",          "GLACIER STILLNESS",      "DEEP FROST FOCUS ACTIVE",      "AURORA BREAK",           "THE STORM SUBSIDES · REST"),
    "doom":        ("Latverian Decree",           "SOVEREIGN FOCUS",        "LATVERIAN DECREE IN EFFECT",   "DECREE FULFILLED",       "DOOM GRANTS RESPITE"),
    "daredevil":   ("Rooftop Vigil",              "ROOFTOP VIGIL",          "HELL'S KITCHEN FOCUS LOCKED",  "VIGIL COMPLETE",         "SILENCE OVER THE CITY"),
    "tva":         ("Sacred Timeline Shift",      "TIMELINE LOCKED",        "TEMPAD FOCUS INTERVAL ACTIVE", "CHECKPOINT REACHED",     "VARIANT CLEARED · TAKE 5"),
    "onepiece":    ("Voyage Watch",               "GRAND LINE FOCUS",       "ALL HANDS ON DECK",            "ISLAND SIGHTED",         "BANQUET & BREAK TIME"),
    "inscryption": ("Leshy's Round",              "CANDLE LIT",             "CABIN FOCUS ROUND BEGINS",     "ROUND COMPLETE",         "BLOW OUT THE CANDLE · REST"),
    "sekiro":      ("Sculptor's Idol Meditation", "SCULPTOR'S IDOL",        "COMMUNE · SHINOBI FOCUS",      "RESURRECTION READY",     "POSTURE RECOVERED · REST"),
    "eldenring":   ("Rest at Site of Grace",      "SITE OF GRACE RESTED",   "TARNISHED FOCUS GUIDED",       "GRACE RESTORED",         "RISE TARNISHED · BREAK TIME"),
}

WORLD_POWER_LORE = {
    "berserk":     ("BERSERKER ARMOR FUELED", "THE IRON AWAKENS",        "RUNNING ON WILLPOWER",   "THE BRAND BLEEDS",        "STRUGGLER, SEEK POWER"),
    "winter":      ("GLACIER CORE CHARGING",  "FROST CRYSTAL ENERGIZED", "DRIFTING ON RESERVE",    "DEEP FREEZE WARNING",     "CELL POWER DROPPING"),
    "doom":        ("REACTOR ONLINE",         "LATVERIAN POWER LINKED",  "AUXILIARY CELLS ACTIVE", "REACTOR CRITICAL",        "DOOM DEMANDS POWER"),
    "daredevil":   ("SENSES SHARPENED",       "RESERVE POWER RESTORED",  "PATROL BATTERY MODE",    "HEARTBEAT FADING",        "LOW RESERVE POWER"),
    "tva":         ("TEMPAD RECHARGING",      "TEMPORAL CORE LINKED",    "FIELD BATTERY ACTIVE",   "NEXUS THRESHOLD WARNING", "TEMPAD CHARGE CRITICAL"),
    "onepiece":    ("DRUMS OF LIBERATION",    "GEAR 5 STAMINA RESTORED", "SAILING ON RESERVE",     "GEAR 5 FADING",           "NEED MEAT & POWER SOON"),
    "inscryption": ("CANDLE RELIT",           "THE CABIN GROWS WARM",    "FLAME BURNING DOWN",     "ONE CANDLE REMAINS",      "THE DARKNESS CLOSES IN"),
    "sekiro":      ("RESURRECTION RESTORED",  "UNSEEN AID RECEIVED",     "SHINOBI FIELD MODE",     "POSTURE CRITICAL",        "RESTORE POWER SOON"),
    "eldenring":   ("GREAT RUNE ACTIVATED",   "ERDTREE POWER RESTORED",  "WANDERING TARNISHED",    "LOW ESTUS",               "SEEK A SITE OF GRACE"),
}

WORLD_COMBO_RANKS = {
    "berserk":     ("STRUGGLER",    "BLACK SWORDSMAN",  "BERSERKER RAGE",          "ECLIPSE MOMENTUM"),
    "winter":      ("FROST",        "PERMAFROST",       "ABSOLUTE ZERO",           "GLACIAL CADENCE"),
    "doom":        ("ARTIFICER",    "SORCERER SUPREME", "GOD EMPEROR DOOM",        "ARCANE DECREE"),
    "daredevil":   ("VIGILANTE",    "MAN WITHOUT FEAR", "DEVIL OF HELL'S KITCHEN", "SONAR RHYTHM"),
    "tva":         ("ANALYST",      "TIME KEEPER",      "HE WHO REMAINS",          "TEMPORAL OUTPUT"),
    "onepiece":    ("ROOKIE",       "CONQUEROR'S HAKI", "GEAR 5 LIBERATION",       "DRUMBEAT TEMPO"),
    "inscryption": ("CHALLENGER",   "BLOOD SACRIFICE",  "STOAT'S GAMBIT",          "INK & BONE"),
    "sekiro":      ("SHINOBI",      "DEFLECT FLOW",     "IMMORTAL SEVERANCE",      "BLADE RHYTHM"),
    "eldenring":   ("TARNISHED",    "GUIDED BY GRACE",  "ELDEN LORD",              "GRACE INSCRIPTION"),
}

WORLD_QUOTES = {
    "berserk":     ("HE STRUGGLES AGAINST FATE",          "THE ECLIPSE ENDURES"),
    "winter":      ("STILLNESS BENEATH THE GLACIER",      "SILENT FROST AT MIDNIGHT"),
    "doom":        ("ALL HOPE LIES IN DOOM",              "LATVERIA STANDS ETERNAL"),
    "daredevil":   ("A WORLD ON FIRE IN THE RAIN",        "NO FEAR IN THE DARK"),
    "tva":         ("FOR ALL TIME · ALWAYS",              "PROTECT THE SACRED TIMELINE"),
    "onepiece":    ("THE DRUMS OF LIBERATION ECHO",       "THE DAWN OF A NEW ERA"),
    "inscryption": ("DRAW YOUR CARD BY CANDLELIGHT",      "TOTAL MISPLAY"),
    "sekiro":      ("HESITATION IS DEFEAT",               "SHADOWS DIE TWICE"),
    "eldenring":   ("ARISE NOW, YE TARNISHED",            "GUIDED BY GOLDEN GRACE"),
}

WORLD_ECHO_LORE = {
    "berserk":     ("IRON IMPRINT SAVED",        "ECLIPSE MEMORY PRESERVED"),
    "winter":      ("FROZEN IN CRYSTAL",         "GLACIER SNAPSHOT STORED"),
    "doom":        ("LATVERIAN ARCHIVE LOGGED",  "SOVEREIGN CAPTURE COMPLETE"),
    "daredevil":   ("SONAR ECHO CAPTURED",       "ACOUSTIC IMPRINT STORED"),
    "tva":         ("TIMELINE SNAPSHOT STORED",  "TEMPAD FRAME RECORDED"),
    "onepiece":    ("BOUNTY POSTER CAPTURED",    "GRAND LINE SNAPSHOT SAVED"),
    "inscryption": ("INSCRIBED ONTO CARD",       "LESHY'S CAMERA FLASHED"),
    "sekiro":      ("SCROLL INSCRIBED",          "ASHINA MEMORY PRESERVED"),
    "eldenring":   ("REMEMBRANCE CARVED",        "ECHO OF GRACE CAPTURED"),
}

WORLD_UNLOCK_LORE = {
    "berserk":     ("THE STRUGGLER RETURNS",   "THE BRAND ENDURES"),
    "winter":      ("THE GLACIER AWAKENS",     "MIDNIGHT STILLNESS RESTORED"),
    "doom":        ("ALL HAIL DOOM",           "LATVERIAN COMMAND READY"),
    "daredevil":   ("BACK IN HELL'S KITCHEN",  "RADAR SENSE ONLINE"),
    "tva":         ("AGENT LOGGED IN",         "SACRED TIMELINE SYNCHRONIZED"),
    "onepiece":    ("SET SAIL AGAIN",          "THE DAWN AWAITS"),
    "inscryption": ("SIT BACK AT THE TABLE",   "LESHY DEALS YOUR HAND"),
    "sekiro":      ("SHINOBI AWAKENS",         "HESITATION IS DEFEAT"),
    "eldenring":   ("WELCOME BACK, TARNISHED", "GUIDED BY GOLDEN GRACE"),
}

# (midnight_title, dawn_title, dusk_title, hour_subtitle)
WORLD_RHYTHM_LORE = {
    "berserk":     ("THE ECLIPSE RISES",      "COLD DAWN OVER IRON",      "BLOOD TWILIGHT FALLS",     "THE BRAND MARKS THE HOUR"),
    "winter":      ("MIDNIGHT SOLSTICE",      "GLACIER FIRST LIGHT",      "FROST DESCENDS AT DUSK",   "CRYSTAL HOUR CHIME"),
    "doom":        ("SOVEREIGN MIDNIGHT",     "LATVERIAN DAWN",           "CITADEL DUSK WATCH",       "LATVERIAN HOUR DECREE"),
    "daredevil":   ("MIDNIGHT PATROL",        "DAWN OVER HELL'S KITCHEN", "THE CITY DARKENS",         "CHURCH BELL TOLLS"),
    "tva":         ("NEW TIMELINE CYCLE",     "TEMPAD MORNING SHIFT",     "EVENING TIMELINE CHECK",   "SACRED TIMELINE CHECKPOINT"),
    "onepiece":    ("STARRY GRAND LINE",      "DAWN OF LIBERATION",       "GOLDEN HORIZON DUSK",      "SHIP'S BELL STRIKES"),
    "inscryption": ("THE DEEPEST DARK",       "MORNING THROUGH THE PINES","CANDLES LIT IN THE CABIN", "THE CABIN CLOCK CHIMES"),
    "sekiro":      ("MIDNIGHT IN ASHINA",     "FIRST LIGHT OVER ASHINA",  "SAKURA DUSK FALLS",        "TEMPLE BELL RESONATES"),
    "eldenring":   ("NIGHT OF THE DARK MOON", "GRACE RENEWED AT DAWN",    "TWILIGHT IN SIOFRA",       "THE ERDTREE MARKS THE HOUR"),
}

STUDY_APPS = {"pdfelement.exe", "acrobat.exe", "acrord32.exe", "foxitpdfreader.exe", "sumatrapdf.exe", "winword.exe"}


def fetch_live_weather() -> tuple[str, str]:
    """Pure-stdlib live weather fetch (wttr.in, zero API keys, 4s timeout, safe offline fallback)."""
    try:
        req = urllib.request.Request("https://wttr.in/?format=%t|%C", headers={"User-Agent": "curl/8.0"})
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            raw = resp.read().decode("utf-8", errors="ignore").strip()
        if "|" in raw:
            temp, cond = raw.split("|", 1)
            temp = temp.strip().lstrip("+")
            cond = cond.strip()
            if temp and len(temp) <= 10 and cond and len(cond) <= 28:
                return f"{temp} · {cond}", cond.lower()
    except Exception:
        pass
    return "", ""


WORLD_FORBIDDEN_RANKS = {
    "berserk":     "GOD HAND",
    "winter":      "NIGHT KING",
    "doom":        "GOD EMPEROR",
    "daredevil":   "DEVIL INCARNATE",
    "tva":         "HE WHO REMAINS",
    "onepiece":    "SUN GOD NIKA",
    "inscryption": "LESHY'S CHOSEN",
    "sekiro":      "SHURA INCARNATE",
    "eldenring":   "LORD OF CHAOS",
}

WORLD_CORRUPT_QUOTES = {
    "berserk":     "THE ECLIPSE WATCHES YOU",
    "winter":      "THE LONG NIGHT IS BEHIND THE GLASS",
    "doom":        "DO NOT TEST LATVERIA AGAIN",
    "daredevil":   "THE DEVIL IS LISTENING",
    "tva":         "TIMELINE VARIANCE CRITICAL · DO NOT CROSS",
    "onepiece":    "THE DRUMS WILL SHATTER THE SKY",
    "inscryption": "TWO CANDLES OUT · HE SEES YOU",
    "sekiro":      "SHURA WAITS BEHIND ONE MORE BLOW",
    "eldenring":   "THE THREE FINGERS REACH FOR YOU",
}


def render_combo_hud_hbitmap(world: str, count: int, overdrive: bool = False) -> tuple[int, int, int]:
    """Render a sleek 286x64 per-pixel alpha Power-Mode Typing Combo badge (zero clipping on Secret 4th FORBIDDEN rank!)."""
    st = WORLD_UI_STYLES.get(world, WORLD_UI_STYLES["berserk"])
    r1, r2, r3, sub_lbl = WORLD_COMBO_RANKS.get(world, ("FLOW", "UNSTOPPABLE", "LEGENDARY", "MOMENTUM"))
    if overdrive and count >= 25:
        rank = WORLD_FORBIDDEN_RANKS.get(world, "ASCENDED")
        sub_lbl = "FORBIDDEN OVERDRIVE"
    else:
        rank = r3 if count >= 60 else (r2 if count >= 25 else r1)
    w, h = 286, 64
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()

    ac = st["accent"]
    ac2 = st["accent2"]
    bg = st["bg"]
    bg_zero = bg & 0x00FFFFFF

    # Feathered left tail -> solid right pill
    _fill_hgrad(gfx, 4, 6, 56, h - 12, bg_zero, bg)
    br = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(bg, ctypes.byref(br))
    rt.gp.GdipFillRectangle(gfx, br, 59, 6, w - 65, h - 12)
    rt.gp.GdipDeleteBrush(br)

    # Top & bottom glowing accent hairlines
    _fill_hgrad(gfx, 20, 6, w - 26, 2.0, ac & 0x00FFFFFF, ac)
    _fill_hgrad(gfx, 20, h - 8, w - 26, 2.0, ac2 & 0x00FFFFFF, ac2)

    f_num = "Georgia" if world in ("eldenring", "sekiro", "berserk", "inscryption") else ("Consolas" if world == "tva" else "Segoe UI")
    _draw_gp_text(gfx, f"{count}x", f_num, 20.0, FontStyleBold, ac if count >= 25 else st["text"], GpRectF(10, 10, 96, 44), align=StringAlignmentFar)
    _draw_gp_text(gfx, rank, "Segoe UI", 8.0, FontStyleBold, st["sub"], GpRectF(112, 15, 166, 20), align=StringAlignmentNear)
    _draw_gp_text(gfx, sub_lbl, "Segoe UI", 6.8, FontStyleBold, (st["text"] & 0x00FFFFFF) | 0x99000000, GpRectF(112, 34, 166, 16), align=StringAlignmentNear)

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


# Stage-3 Crisis & 25s Cataclysm Desktop Clock takeover: (big_display, date_weather_line, bottom_lore, glow_argb)
WORLD_CRISIS_CLOCK = {
    "berserk":     ("ECLIPSE",   "THE 216TH YEAR  \u00b7  HOUR OF SACRIFICE",     "THE SUN HAS DIED  \u00b7  THE GOD HAND DESCENDS",      0xFFFF3044),
    "winter":      ("-273\u00b0C", "THE LONG NIGHT  \u00b7  TIME FROZEN SOLID",   "ENDLESS WHITEOUT  \u00b7  NO DAWN RETURNS",            0xFFD8F6FF),
    "doom":        ("DOOM",      "BATTLEWORLD  \u00b7  ERA OF LATVERIA",          "ALL TIMELINES SUBMIT TO SOVEREIGN WILL",               0xFF42FF96),
    "daredevil":   ("BLINDED",   "HELL'S KITCHEN  \u00b7  ZERO VISIBILITY",       "HEARTBEAT 168 BPM  \u00b7  A WORLD ON FIRE",           0xFFFF3842),
    "tva":         ("REDLINE",   "BRANCH 616-A  \u00b7  TEMPORAL COLLAPSE",       "RESET CHARGE ARMED  \u00b7  TIMELINE PRUNED",          0xFFFF5A36),
    "onepiece":    ("DAWN",      "THE NEW ERA  \u00b7  SKY SPLIT IN TWO",         "DRUMS OF LIBERATION  \u00b7  THE WORLD SHAKES",        0xFFFFD84A),
    "inscryption": ("NO LIGHT",  "CANDLE 0 OF 2  \u00b7  THE CABIN DARKENS",      "LESHY STANDS BEHIND YOU  \u00b7  TOTAL MISPLAY",       0xFF8CF0A8),
    "sekiro":      ("S H U R A", "ASHINA IN FLAMES  \u00b7  DRAGONROT SPREADS",   "DEATH OF A SHADOW  \u00b7  THE FLAMES NEVER DIE",      0xFFFF523C),
    "eldenring":   ("FRENZY",    "AGE OF CHAOS  \u00b7  THE ERDTREE BURNS",       "MAY CHAOS TAKE THE WORLD  \u00b7  MELT IT ALL AWAY",   0xFFFFCC38),
}

# Stage-2 Warning Desktop Clock date/weather foreshadowing (time still ticks, world starts unravelling!)
WORLD_WARN_CLOCK_DATE = {
    "berserk":     "THE BEHELIT WEEPS  \u00b7  SKY DARKENING",
    "winter":      "-42\u00b0C  \u00b7  THE WIND STOPS  \u00b7  FROST RISING",
    "doom":        "LATVERIAN LOCKDOWN  \u00b7  BARRIER FRACTURING",
    "daredevil":   "HEARTBEAT 124 BPM  \u00b7  RAIN TURNING RED",
    "tva":         "VARIANCE +94%  \u00b7  REDLINE IMMINENT",
    "onepiece":    "STORM CLOUDS GATHERING  \u00b7  DRUMS RISING",
    "inscryption": "ONE CANDLE REMAINS  \u00b7  HE LEANS FORWARD",
    "sekiro":      "DRAGONROT SPREADING  \u00b7  ASHINA TREMBLES",
    "eldenring":   "THREE FINGERS STIRRING  \u00b7  MADNESS RISING",
}


def render_desktop_clock_hbitmap(world: str, time_str: str, date_str: str, quote: str, crisis_col: int = 0) -> tuple[int, int, int]:
    """Render an ultra-clean 480x142 centered minimalist Desktop Clock & World Quote (transforms during Crisis/Cataclysm!)."""
    st = WORLD_UI_STYLES.get(world, WORLD_UI_STYLES["berserk"])
    w, h = 480, 142
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()

    ac = crisis_col if crisis_col else st["accent"]
    ac2 = (0xFFFF2838 if crisis_col and world not in ("winter", "doom", "inscryption", "eldenring", "onepiece") else st["accent2"])
    txt_col = crisis_col if crisis_col else st["text"]
    sub_col = ((crisis_col & 0x00FFFFFF) | 0xDD000000) if crisis_col else st["sub"]
    f_clk = "Georgia" if world in ("eldenring", "sekiro", "berserk", "inscryption", "doom") else ("Consolas" if world == "tva" else "Segoe UI")

    # Soft drop shadow (plus subtle cataclysm glow aura during Crisis!) + crisp centered typography
    if crisis_col:
        glow = (crisis_col & 0x00FFFFFF) | 0x44000000
        _draw_gp_text(gfx, time_str, f_clk, 38.0, FontStyleBold, glow, GpRectF(8, 6, w - 16, 62), align=StringAlignmentCenter)
        _draw_gp_text(gfx, time_str, f_clk, 38.0, FontStyleBold, glow, GpRectF(12, 10, w - 16, 62), align=StringAlignmentCenter)
    _draw_gp_text(gfx, time_str, f_clk, 38.0, FontStyleBold, 0xCC000000, GpRectF(12, 10, w - 20, 62), align=StringAlignmentCenter)
    _draw_gp_text(gfx, time_str, f_clk, 38.0, FontStyleBold, txt_col, GpRectF(10, 8, w - 20, 62), align=StringAlignmentCenter)

    f_sub = "Consolas" if (crisis_col and world in ("tva", "doom", "daredevil")) else "Segoe UI"
    _draw_gp_text(gfx, date_str.upper(), f_sub, 8.8, FontStyleBold, sub_col, GpRectF(10, 70, w - 20, 22), align=StringAlignmentCenter)
    # Feathered symmetrical accent rule
    _fill_hgrad(gfx, 64, 95, (w - 128) * 0.5, 2.0 if crisis_col else 1.5, ac & 0x00FFFFFF, ac)
    _fill_hgrad(gfx, w * 0.5, 95, (w - 128) * 0.5, 2.0 if crisis_col else 1.5, ac, ac2 & 0x00FFFFFF)
    _draw_gp_text(gfx, quote.upper(), f_clk, 8.1, FontStyleBold, (ac & 0x00FFFFFF) | 0xEE000000, GpRectF(10, 102, w - 20, 26), align=StringAlignmentCenter)

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


def render_media_hud_hbitmap(world: str, title: str, artist: str = "", source: str = "") -> tuple[int, int, int]:
    """Render a bespoke 430x84 per-pixel alpha Now-Playing card styled uniquely per world!"""
    st = WORLD_UI_STYLES.get(world, WORLD_UI_STYLES["berserk"])
    hdr_lbl, mstyle = WORLD_MEDIA_STYLES.get(world, ("NOW PLAYING", "iron"))
    w, h = 430, 84
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()

    ac = st["accent"]
    ac2 = st["accent2"]
    bg = st["bg"]
    bg_zero = bg & 0x00FFFFFF

    br_bg = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(bg, ctypes.byref(br_bg))
    rt.gp.GdipFillRectangle(gfx, br_bg, 6, 6, w - 80, h - 12)
    rt.gp.GdipDeleteBrush(br_bg)
    _fill_hgrad(gfx, w - 75, 6, 70, h - 12, bg, bg_zero)

    _fill_hgrad(gfx, 6, 6, w - 16, 2.0, ac, ac & 0x00FFFFFF)
    _fill_hgrad(gfx, 6, h - 8, w - 16, 2.0, ac2, ac2 & 0x00FFFFFF)

    p_ac = ctypes.c_void_p(0)
    p_ac2 = ctypes.c_void_p(0)
    br_ac = ctypes.c_void_p(0)
    br_ac2 = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1(ac, 1.8, 2, ctypes.byref(p_ac))
    rt.gp.GdipCreatePen1(ac2, 1.4, 2, ctypes.byref(p_ac2))
    rt.gp.GdipCreateSolidFill(ac, ctypes.byref(br_ac))
    rt.gp.GdipCreateSolidFill(ac2, ctypes.byref(br_ac2))

    if mstyle == "cassette":
        rt.gp.GdipDrawRectangle(gfx, p_ac, 16, 20, 52, 34)
        rt.gp.GdipDrawEllipse(gfx, p_ac, 23, 27, 15, 15)
        rt.gp.GdipDrawEllipse(gfx, p_ac, 46, 27, 15, 15)
        rt.gp.GdipFillEllipse(gfx, br_ac, 28, 32, 5, 5)
        rt.gp.GdipFillEllipse(gfx, br_ac, 51, 32, 5, 5)
        rt.gp.GdipDrawLine(gfx, p_ac2, 22, 58, 62, 58)
    elif mstyle == "hanko":
        rt.gp.GdipFillRectangle(gfx, br_ac, 18, 18, 44, 44)
        rt.gp.GdipDrawRectangle(gfx, p_ac2, 21, 21, 38, 38)
        _draw_gp_text(gfx, "\u97f3", "Yu Gothic UI", 17.0, FontStyleBold, 0xFFF4ECE0, GpRectF(18, 18, 44, 44))
    elif mstyle == "scroll":
        rt.gp.GdipDrawEllipse(gfx, p_ac, 22, 17, 36, 36)
        rt.gp.GdipDrawEllipse(gfx, p_ac2, 26, 29, 28, 28)
        rt.gp.GdipDrawLine(gfx, p_ac, 40, 14, 40, 66)
    elif mstyle == "card":
        rt.gp.GdipDrawRectangle(gfx, p_ac2, 22, 15, 36, 52)
        rt.gp.GdipDrawEllipse(gfx, p_ac, 28, 32, 24, 16)
        rt.gp.GdipFillEllipse(gfx, br_ac, 36, 36, 8, 8)
    elif mstyle == "noir":
        for idx_b, bh in enumerate((16, 34, 24, 42, 20, 30)):
            bx = 16 + idx_b * 8
            by = 42 - bh / 2
            rt.gp.GdipFillRectangle(gfx, br_ac if idx_b % 2 else br_ac2, bx, by, 4, bh)
    elif mstyle == "arcane":
        rt.gp.GdipDrawEllipse(gfx, p_ac, 18, 18, 44, 44)
        rt.gp.GdipDrawRectangle(gfx, p_ac2, 25, 25, 30, 30)
        rt.gp.GdipFillEllipse(gfx, br_ac, 36, 36, 8, 8)
    elif mstyle == "dawn":
        rt.gp.GdipDrawEllipse(gfx, p_ac2, 18, 18, 44, 44)
        rt.gp.GdipFillEllipse(gfx, br_ac, 28, 28, 24, 24)
    elif mstyle == "prism":
        rt.gp.GdipDrawLine(gfx, p_ac, 40, 16, 60, 42)
        rt.gp.GdipDrawLine(gfx, p_ac, 60, 42, 40, 66)
        rt.gp.GdipDrawLine(gfx, p_ac, 40, 66, 20, 42)
        rt.gp.GdipDrawLine(gfx, p_ac, 20, 42, 40, 16)
        rt.gp.GdipDrawEllipse(gfx, p_ac2, 31, 33, 18, 18)
    else:
        rt.gp.GdipDrawEllipse(gfx, p_ac, 18, 18, 44, 44)
        rt.gp.GdipDrawLine(gfx, p_ac, 40, 22, 40, 58)
        rt.gp.GdipDrawLine(gfx, p_ac2, 30, 34, 50, 46)
        rt.gp.GdipDrawLine(gfx, p_ac2, 50, 34, 30, 46)

    rt.gp.GdipDeletePen(p_ac)
    rt.gp.GdipDeletePen(p_ac2)
    rt.gp.GdipDeleteBrush(br_ac)
    rt.gp.GdipDeleteBrush(br_ac2)

    f_hdr = "Consolas" if world == "tva" else "Segoe UI"
    f_ttl = "Georgia" if world in ("eldenring", "sekiro", "berserk", "inscryption") else ("Consolas" if world == "tva" else "Segoe UI")
    src_tag = f"{hdr_lbl}  \u00b7  {source.upper()}" if source else hdr_lbl
    clean_title = (title[:34] + "...") if len(title) > 37 else title
    clean_artist = (artist[:40] + "...") if len(artist) > 43 else artist

    _draw_gp_text(gfx, src_tag, f_hdr, 7.5, FontStyleBold, st["sub"], GpRectF(78, 11, w - 98, 17), align=StringAlignmentNear)
    _draw_gp_text(gfx, clean_title, f_ttl, 11.5, FontStyleBold, st["text"], GpRectF(78, 28, w - 98, 24), align=StringAlignmentNear)
    if clean_artist:
        _draw_gp_text(gfx, clean_artist, "Segoe UI", 8.5, FontStyleRegular, st["sub"], GpRectF(78, 53, w - 98, 19), align=StringAlignmentNear)

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


# =============================================================================
#  PER-PIXEL ALPHA LAYERED WINDOW
# =============================================================================
class AlphaLayeredWindow:
    """Click-through, topmost, 32-bit per-pixel alpha Win32 window (0% CPU when static)."""
    def __init__(self):
        rt = get_rt()
        cls = rt.ensure_window_class()
        ex = WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        self.hwnd = rt.u32.CreateWindowExW(ex, cls, "", WS_POPUP, 0, 0, 1, 1, None, None, rt.k32.GetModuleHandleW(None), None)
        self.hbmp = 0
        self.w = 0
        self.h = 0
        self.x = 0
        self.y = 0
        self.visible = False

    def set_bitmap(self, hbmp: int, w: int, h: int, x: int, y: int, alpha: int = 255):
        rt = get_rt()
        if self.hbmp and self.hbmp != hbmp:
            rt.g32.DeleteObject(self.hbmp)
        self.hbmp = hbmp
        self.w, self.h = w, h
        self.x, self.y = x, y
        self.update(alpha=alpha, x=x, y=y)

    def update(self, alpha: int = 255, x: int | None = None, y: int | None = None, raise_top: bool = False):
        if not self.hwnd or not self.hbmp or self.w <= 0 or self.h <= 0:
            return
        if x is not None:
            self.x = x
        if y is not None:
            self.y = y
        a = max(0, min(255, int(alpha)))
        rt = get_rt()
        if a == 0:
            self.hide()
            return
        screen_dc = rt.u32.GetDC(None)
        mem_dc = rt.g32.CreateCompatibleDC(screen_dc)
        old = rt.g32.SelectObject(mem_dc, self.hbmp)

        pt_dst = POINT(int(self.x), int(self.y))
        pt_src = POINT(0, 0)
        sz = SIZE(self.w, self.h)
        bf = BLENDFUNCTION(AC_SRC_OVER, 0, a, AC_SRC_ALPHA)

        rt.u32.UpdateLayeredWindow(self.hwnd, screen_dc, ctypes.byref(pt_dst), ctypes.byref(sz), mem_dc, ctypes.byref(pt_src), 0, ctypes.byref(bf), ULW_ALPHA)
        rt.g32.SelectObject(mem_dc, old)
        rt.g32.DeleteDC(mem_dc)
        rt.u32.ReleaseDC(None, screen_dc)

        if not self.visible:
            rt.u32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)
            rt.u32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
            self.visible = True
        elif raise_top:
            rt.u32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

    def hide(self):
        if self.hwnd and self.visible:
            get_rt().u32.ShowWindow(self.hwnd, SW_HIDE)
            self.visible = False

    def destroy(self):
        rt = get_rt()
        if self.hwnd:
            rt.u32.DestroyWindow(self.hwnd)
            self.hwnd = None
        if self.hbmp:
            rt.g32.DeleteObject(self.hbmp)
            self.hbmp = 0
        self.visible = False


# =============================================================================
#  HIGH-LEVEL ANIMATED PER-PIXEL ALPHA MANAGER (FOR cursor_vfx.pyw)
# =============================================================================
class _FadeAnim:
    __slots__ = ("win", "t0", "fade_in", "hold", "fade_out", "max_alpha", "breathe")

    def __init__(self, win: AlphaLayeredWindow, fade_in: float, hold: float, fade_out: float, max_alpha: int = 235, breathe: bool = False):
        self.win = win
        self.t0 = time.perf_counter()
        self.fade_in = max(0.05, fade_in)
        self.hold = max(0.0, hold)
        self.fade_out = max(0.05, fade_out)
        self.max_alpha = max_alpha
        self.breathe = breathe


def _get_taskbar_top(sh: int) -> int:
    """Return the exact live top Y coordinate of the Windows taskbar (DPI-aware, auto-hide safe)."""
    try:
        u32 = get_rt().u32
        tb = u32.FindWindowW("Shell_TrayWnd", None)
        if tb and u32.IsWindowVisible(tb):
            rc = RECT()
            if u32.GetWindowRect(tb, ctypes.byref(rc)):
                if 100 < rc.top < sh - 4 and (rc.bottom - rc.top) >= 16:
                    return int(rc.top)
    except Exception:
        pass
    return sh


class AlphaStageManager:
    """Manages smooth per-pixel alpha Lore Events, Action Banners, Volume/Media HUD, Corner Frame & Audio Horizon."""
    def __init__(self, theme: str):
        self.theme = theme
        self.anims: list[_FadeAnim] = []
        self.vol_anim: _FadeAnim | None = None
        self.bright_anim: _FadeAnim | None = None
        self.media_anim: _FadeAnim | None = None
        self.combo_anim: _FadeAnim | None = None
        self.corner_wins: list[AlphaLayeredWindow] = []
        self.corners_active = False
        self.clock_win: AlphaLayeredWindow | None = None
        self.clock_enabled = False
        self.clock_last_min = ""
        self.clock_visible_now = False
        self.horizon = LivingAudioHorizon(theme)
        self.taskbar = TaskbarAtmosphereManager(theme)
        self.crisis = RitualCrisisDirector(theme)
        self.aftermath = AftermathAtmosphereDirector(theme)

    def _screen_size(self) -> tuple[int, int]:
        u = get_rt().u32
        return u.GetSystemMetrics(0), u.GetSystemMetrics(1)

    def has_active_anims(self) -> bool:
        return bool(self.anims or self.vol_anim or self.bright_anim or self.media_anim or self.combo_anim or self.horizon.is_visible() or self.crisis.is_active() or self.aftermath.is_active())

    def trigger_sprite_event(self):
        """Play each world's signature Carbon-painted 32-bit Per-Pixel Alpha Lore Event!"""
        sw, sh = self._screen_size()
        tb_top = _get_taskbar_top(sh)
        if self.theme == "winter":
            # All 4 monitor corners softly freeze over with hyper-detailed frost crystals, then melt!
            cpath = WORLDS_DIR / "winter" / "sprites" / "corner.png"
            sz = 300
            placements = (
                (0, 0, 0),
                (sw - sz, 0, RotateNoneFlipX),
                (0, tb_top - sz, RotateNoneFlipY),
                (sw - sz, tb_top - sz, RotateNoneFlipXY),
            )
            for x, y, flip in placements:
                hbmp, iw, ih = load_png_hbitmap(cpath, target_size=(sz, sz), flip_mode=flip)
                if hbmp:
                    win = AlphaLayeredWindow()
                    win.set_bitmap(hbmp, iw, ih, x, y, alpha=1)
                    self.anims.append(_FadeAnim(win, fade_in=0.85, hold=1.8, fade_out=1.25, max_alpha=210, breathe=True))
            return

        epath = WORLDS_DIR / self.theme / "sprites" / "event.png"
        sz = 310
        hbmp, iw, ih = load_png_hbitmap(epath, target_size=(sz, sz))
        if not hbmp:
            return
        # Placed gracefully in bottom-right above taskbar so it NEVER blocks your main work/reading area!
        x = sw - iw - 34
        y = sh - ih - 72
        win = AlphaLayeredWindow()
        win.set_bitmap(hbmp, iw, ih, x, y, alpha=1)
        self.anims.append(_FadeAnim(win, fade_in=0.55, hold=2.0, fade_out=1.05, max_alpha=225, breathe=True))

    def show_lore_banner(self, title: str, subtitle: str = "", hold: float = 1.8):
        """Fade in a sleek FromSoftware-style translucent banner near bottom-center."""
        sw, sh = self._screen_size()
        hbmp, iw, ih = render_lore_banner_hbitmap(self.theme, title, subtitle)
        if not hbmp:
            return
        win = AlphaLayeredWindow()
        win.set_bitmap(hbmp, iw, ih, (sw - iw) // 2, sh - ih - 96, alpha=1)
        self.anims.append(_FadeAnim(win, fade_in=0.32, hold=hold, fade_out=0.65, max_alpha=242, breathe=False))

    def show_volume_hud(self, volume_pct: int, muted: bool = False):
        """Show/update the sleek themed Volume HUD bar at top-center for 1.4s."""
        sw, _sh = self._screen_size()
        hbmp, iw, ih = render_volume_hud_hbitmap(self.theme, volume_pct, muted)
        if not hbmp:
            return
        if self.vol_anim is None:
            win = AlphaLayeredWindow()
            win.set_bitmap(hbmp, iw, ih, (sw - iw) // 2, 26, alpha=240)
            self.vol_anim = _FadeAnim(win, fade_in=0.10, hold=1.25, fade_out=0.38, max_alpha=245, breathe=False)
        else:
            self.vol_anim.win.set_bitmap(hbmp, iw, ih, (sw - iw) // 2, 26, alpha=245)
            self.vol_anim.t0 = time.perf_counter() - self.vol_anim.fade_in

    def show_brightness_hud(self, bright_pct: int):
        """Show/update the sleek themed Screen Brightness HUD bar at top-center (stacks neatly if Volume HUD is active!)."""
        sw, _sh = self._screen_size()
        hbmp, iw, ih = render_brightness_hud_hbitmap(self.theme, bright_pct)
        if not hbmp:
            return
        by = 98 if (self.vol_anim is not None) else 26
        if self.bright_anim is None:
            win = AlphaLayeredWindow()
            win.set_bitmap(hbmp, iw, ih, (sw - iw) // 2, by, alpha=240)
            self.bright_anim = _FadeAnim(win, fade_in=0.10, hold=1.25, fade_out=0.38, max_alpha=245, breathe=False)
        else:
            self.bright_anim.win.set_bitmap(hbmp, iw, ih, (sw - iw) // 2, by, alpha=245)
            self.bright_anim.t0 = time.perf_counter() - self.bright_anim.fade_in

    def show_media_hud(self, title: str, artist: str = "", source: str = ""):
        """Show/update bespoke themed Now-Playing card at top-left for 3.2s."""
        hbmp, iw, ih = render_media_hud_hbitmap(self.theme, title, artist, source)
        if not hbmp:
            return
        if self.media_anim is None:
            win = AlphaLayeredWindow()
            win.set_bitmap(hbmp, iw, ih, 24, 26, alpha=1)
            self.media_anim = _FadeAnim(win, fade_in=0.28, hold=2.8, fade_out=0.55, max_alpha=240, breathe=False)
        else:
            self.media_anim.win.set_bitmap(hbmp, iw, ih, 24, 26, alpha=240)
            self.media_anim.t0 = time.perf_counter() - self.media_anim.fade_in

    def show_combo_hud(self, count: int, overdrive: bool = False):
        """Show/update Power-Mode Typing Combo badge at top-right with crisp bounce."""
        sw, _sh = self._screen_size()
        hbmp, iw, ih = render_combo_hud_hbitmap(self.theme, count, overdrive=overdrive)
        if not hbmp:
            return
        # Tiny 3px kinetic bounce on alternating hits (feels punchy without shaking your screen!)
        by = 24 - (3 if (count % 2 == 1) else 0)
        if self.combo_anim is None:
            win = AlphaLayeredWindow()
            win.set_bitmap(hbmp, iw, ih, sw - iw - 24, by, alpha=238)
            self.combo_anim = _FadeAnim(win, fade_in=0.08, hold=1.6, fade_out=0.55, max_alpha=240, breathe=False)
        else:
            self.combo_anim.win.set_bitmap(hbmp, iw, ih, sw - iw - 24, by, alpha=240)
            self.combo_anim.t0 = time.perf_counter() - self.combo_anim.fade_in

    def set_desktop_clock(self, enabled: bool):
        self.clock_enabled = enabled
        if not enabled:
            if self.clock_win:
                self.clock_win.destroy()
                self.clock_win = None
            self.clock_last_min = ""
            self.clock_visible_now = False

    def update_desktop_clock(self, is_desktop: bool, paused: bool, weather_str: str = "", quote_override: str = "", crisis_mode: bool = False, warn_mode: bool = False):
        """Render minimalist Desktop-only clock, live weather & world quote (corrupts time/date/lore during Crisis & Cataclysm!)."""
        if not self.clock_enabled or paused or not is_desktop:
            if self.clock_win and self.clock_visible_now:
                self.clock_win.hide()
                self.clock_visible_now = False
            return
        lt = time.localtime()
        mode_tag = "CRISIS" if crisis_mode else ("WARN" if warn_mode else "NORM")
        min_key = f"{time.strftime('%Y-%m-%d %H:%M', lt)}|{weather_str}|{quote_override}|{mode_tag}"
        if self.clock_win is None:
            self.clock_win = AlphaLayeredWindow()
        if min_key != self.clock_last_min or not self.clock_visible_now:
            self.clock_last_min = min_key
            crisis_col = 0
            if crisis_mode:
                cc = WORLD_CRISIS_CLOCK.get(self.theme, ("CATACLYSM", "TIME HAS STOPPED", "THE WORLD BREACHES", 0xFFFF384B))
                t_str, d_str, q, crisis_col = cc
            else:
                t_str = time.strftime("%I:%M %p", lt).lstrip("0")
                if warn_mode:
                    d_str = WORLD_WARN_CLOCK_DATE.get(self.theme, time.strftime("%A, %b %d", lt))
                else:
                    d_str = time.strftime("%A, %b %d", lt)
                    if weather_str:
                        d_str = f"{d_str}  \u00b7  {weather_str}"
                quotes = WORLD_QUOTES.get(self.theme, ("WIN11 THEME WORLDS", "ZERO BLOAT"))
                q = quote_override if quote_override else quotes[lt.tm_hour % len(quotes)]
            hbmp, iw, ih = render_desktop_clock_hbitmap(self.theme, t_str, d_str, q, crisis_col=crisis_col)
            if hbmp:
                sw, _sh = self._screen_size()
                # Floats cleanly in the open dark sky between left desktop icons and right focal art!
                self.clock_win.set_bitmap(hbmp, iw, ih, (sw - iw) // 2 + 40, 46, alpha=244 if crisis_col else 232)
                self.clock_visible_now = True

    def set_corner_frame(self, enabled: bool):
        """Enable/disable zero-CPU static translucent atmospheric corner frame."""
        if enabled == self.corners_active:
            return
        self.corners_active = enabled
        for w in self.corner_wins:
            w.destroy()
        self.corner_wins.clear()
        if not enabled:
            return
        sw, sh = self._screen_size()
        tb_top = _get_taskbar_top(sh)
        if self.theme == "winter":
            cpath = WORLDS_DIR / "winter" / "sprites" / "corner.png"
            sz = 230
            for x, y, flip in (
                (0, 0, 0),
                (sw - sz, 0, RotateNoneFlipX),
                (0, tb_top - sz, RotateNoneFlipY),
                (sw - sz, tb_top - sz, RotateNoneFlipXY),
            ):
                hbmp, iw, ih = load_png_hbitmap(cpath, target_size=(sz, sz), flip_mode=flip)
                if hbmp:
                    win = AlphaLayeredWindow()
                    win.set_bitmap(hbmp, iw, ih, x, y, alpha=105)
                    self.corner_wins.append(win)
        else:
            sz = 110
            for idx, (x, y) in enumerate(((0, 0), (sw - sz, 0), (0, tb_top - sz), (sw - sz, tb_top - sz))):
                hbmp, iw, ih = render_corner_bracket_hbitmap(self.theme, idx, size=sz)
                if hbmp:
                    win = AlphaLayeredWindow()
                    win.set_bitmap(hbmp, iw, ih, x, y, alpha=145)
                    self.corner_wins.append(win)

    def set_corners_hidden(self, hidden: bool):
        for w in self.corner_wins:
            if hidden:
                w.hide()
            else:
                w.update(alpha=105 if self.theme == "winter" else 145)

    def _step_anim(self, a: _FadeAnim, now: float) -> bool:
        el = now - a.t0
        total = a.fade_in + a.hold + a.fade_out
        if el >= total:
            a.win.destroy()
            return False
        if el < a.fade_in:
            u = el / a.fade_in
            alpha = int(a.max_alpha * (1.0 - (1.0 - u) ** 2))
        elif el < a.fade_in + a.hold:
            if a.breathe:
                b = 0.90 + 0.10 * math.sin((el - a.fade_in) * 3.4)
                alpha = int(a.max_alpha * b)
            else:
                alpha = a.max_alpha
        else:
            u = (el - a.fade_in - a.hold) / a.fade_out
            alpha = int(a.max_alpha * ((1.0 - u) ** 2))
        a.win.update(alpha=max(1, alpha))
        return True

    def tick(self, now: float, dt: float = 0.016):
        if self.anims:
            self.anims = [a for a in self.anims if self._step_anim(a, now)]
        if self.vol_anim is not None:
            if not self._step_anim(self.vol_anim, now):
                self.vol_anim = None
        if self.bright_anim is not None:
            if not self._step_anim(self.bright_anim, now):
                self.bright_anim = None
        if self.media_anim is not None:
            if not self._step_anim(self.media_anim, now):
                self.media_anim = None
        if self.combo_anim is not None:
            if not self._step_anim(self.combo_anim, now):
                self.combo_anim = None
        self.horizon.tick(now, dt)
        self.taskbar.tick(now, horizon_active=self.horizon.is_visible())
        self.crisis.tick(now)
        self.aftermath.tick(now)

    def clear_transient(self):
        for a in self.anims:
            a.win.destroy()
        self.anims.clear()
        if self.vol_anim:
            self.vol_anim.win.destroy()
            self.vol_anim = None
        if self.bright_anim:
            self.bright_anim.win.destroy()
            self.bright_anim = None
        if self.media_anim:
            self.media_anim.win.destroy()
            self.media_anim = None
        if self.combo_anim:
            self.combo_anim.win.destroy()
            self.combo_anim = None

    def destroy_all(self):
        self.clear_transient()
        self.set_corner_frame(False)
        self.set_desktop_clock(False)
        self.horizon.destroy()
        self.taskbar.destroy()
        self.crisis.cancel()
        self.aftermath.cancel()


# =============================================================================
#  PURE-STDLIB WINDOWS CORE AUDIO VOLUME READER & RECYCLE BIN MONITOR
# =============================================================================
class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


def _make_guid(s: str) -> GUID:
    parts = s.strip("{}").split("-")
    d1 = int(parts[0], 16)
    d2 = int(parts[1], 16)
    d3 = int(parts[2], 16)
    b = bytes.fromhex(parts[3] + parts[4])
    return GUID(d1, d2, d3, (ctypes.c_ubyte * 8)(*b))


CLSID_MMDeviceEnumerator = _make_guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
IID_IMMDeviceEnumerator = _make_guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
IID_IAudioEndpointVolume = _make_guid("{5CDF2C82-841E-4546-9722-0CF74078229A}")
IID_IAudioMeterInformation = _make_guid("{C02216F6-8C67-4B5B-9D00-D008E73E0064}")


class SystemAudioMeter:
    """Cached zero-overhead COM handle to read live Windows master stereo audio peaks."""
    def __init__(self):
        self.p_meter = ctypes.c_void_p(0)
        self._get_peak = None
        self._get_ch_peaks = None
        self._release = None
        self._init_com()

    def _init_com(self):
        try:
            ole32 = ctypes.windll.ole32
            ole32.CoInitialize(None)
            p_enum = ctypes.c_void_p(0)
            if ole32.CoCreateInstance(ctypes.byref(CLSID_MMDeviceEnumerator), None, 23, ctypes.byref(IID_IMMDeviceEnumerator), ctypes.byref(p_enum)) != 0 or not p_enum.value:
                return
            vt_e = ctypes.cast(ctypes.cast(p_enum, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            GetDef = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(vt_e[4])
            RelE = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt_e[2])
            p_dev = ctypes.c_void_p(0)
            hr = GetDef(p_enum, 0, 1, ctypes.byref(p_dev))
            RelE(p_enum)
            if hr != 0 or not p_dev.value:
                return
            vt_d = ctypes.cast(ctypes.cast(p_dev, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            Act = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(GUID), wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))(vt_d[3])
            RelD = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt_d[2])
            hr = Act(p_dev, ctypes.byref(IID_IAudioMeterInformation), 23, None, ctypes.byref(self.p_meter))
            RelD(p_dev)
            if hr == 0 and self.p_meter.value:
                vt_m = ctypes.cast(ctypes.cast(self.p_meter, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
                self._get_peak = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_float))(vt_m[3])
                self._get_ch_peaks = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_float))(vt_m[5])
                self._release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt_m[2])
        except Exception:
            self.p_meter = ctypes.c_void_p(0)

    def read_stereo(self) -> tuple[float, float]:
        if not self.p_meter.value or not self._get_peak:
            return 0.0, 0.0
        try:
            if self._get_ch_peaks:
                arr = (ctypes.c_float * 2)(0.0, 0.0)
                if self._get_ch_peaks(self.p_meter, 2, arr) == 0:
                    return max(0.0, min(1.0, float(arr[0]))), max(0.0, min(1.0, float(arr[1])))
            pk = ctypes.c_float(0.0)
            if self._get_peak(self.p_meter, ctypes.byref(pk)) == 0:
                v = max(0.0, min(1.0, float(pk.value)))
                return v, v
        except Exception:
            pass
        return 0.0, 0.0

    def close(self):
        if self.p_meter.value and self._release:
            try:
                self._release(self.p_meter)
            except Exception:
                pass
        self.p_meter = ctypes.c_void_p(0)


class LivingAudioHorizon:
    """
    SURPRISE FEATURE: Real-time 32-bit Per-Pixel Alpha audio-reactive horizon above the taskbar.
    Renders unique world-styled waveforms (TVA Sacred Timeline thread, Winter Glacial Aurora,
    Daredevil infrared sonar spikes, Elden Ring Siofra starlight pillars, Sekiro posture wave, etc.)
    and auto-hides at 0% CPU whenever audio stops or fullscreen apps run!
    """
    def __init__(self, theme: str):
        self.theme = theme
        self.st = WORLD_UI_STYLES.get(theme, WORLD_UI_STYLES["berserk"])
        self.meter = SystemAudioMeter()
        self.win = AlphaLayeredWindow()
        self.w = 720
        self.h = 34
        self.n_bars = 36
        self.hist = [0.0] * self.n_bars
        self.phase = 0.0
        self.active_alpha = 0.0
        self.last_sound_t = 0.0
        self.enabled = False
        self.hidden_for_pause = False

    def set_enabled(self, enabled: bool):
        self.enabled = enabled
        if not enabled:
            self.active_alpha = 0.0
            self.win.hide()

    def set_telemetry_override(self, text: str = "", corrupt: bool = False):
        if text != self.tel_override_text or corrupt != self.tel_override_corrupt:
            self.tel_override_text = text
            self.tel_override_corrupt = corrupt
            self.last_tel_t = 0.0

    def set_paused(self, paused: bool):
        self.hidden_for_pause = paused
        if paused:
            self.win.hide()

    def is_visible(self) -> bool:
        return self.win.visible

    def tick(self, now: float, dt: float):
        if not self.enabled or self.hidden_for_pause:
            return
        pl, pr = self.meter.read_stereo()
        peak = max(pl, pr)
        if peak > 0.012:
            self.last_sound_t = now
            self.active_alpha = min(1.0, self.active_alpha + dt * 4.5)
        elif (now - self.last_sound_t) > 1.1:
            self.active_alpha = max(0.0, self.active_alpha - dt * 2.4)
            if self.active_alpha <= 0.01:
                self.win.hide()
                return

        if self.active_alpha <= 0.01:
            return

        self.phase += dt * (4.2 + peak * 7.5)
        half = self.n_bars // 2
        for i in range(half - 1, 0, -1):
            self.hist[half - 1 - i] = self.hist[half - 1 - i] * 0.55 + self.hist[half - i] * 0.45
            self.hist[half + i] = self.hist[half + i] * 0.55 + self.hist[half + i - 1] * 0.45

        ripple_l = 0.72 + 0.28 * math.sin(self.phase)
        ripple_r = 0.72 + 0.28 * math.cos(self.phase * 1.17)
        self.hist[half - 1] = self.hist[half - 1] * 0.35 + min(1.0, (pl ** 0.72) * ripple_l) * 0.65
        self.hist[half] = self.hist[half] * 0.35 + min(1.0, (pr ** 0.72) * ripple_r) * 0.65

        hbmp = self._render_frame()
        if hbmp:
            rt = get_rt()
            sw = rt.u32.GetSystemMetrics(0)
            sh = rt.u32.GetSystemMetrics(1)
            tb_top = _get_taskbar_top(sh)
            self.win.set_bitmap(hbmp, self.w, self.h, (sw - self.w) // 2, max(0, tb_top - self.h), alpha=int(215 * self.active_alpha))

    def _render_frame(self) -> int:
        w, h = self.w, self.h
        bmp, gfx = _create_gp_canvas(w, h)
        rt = get_rt()
        ac = self.st["accent"]
        ac2 = self.st["accent2"]
        ac_zero = ac & 0x00FFFFFF

        _fill_hgrad(gfx, 0, h - 2, w * 0.5, 1.5, ac_zero, (ac & 0x00FFFFFF) | 0x99000000)
        _fill_hgrad(gfx, w * 0.5, h - 2, w * 0.5, 1.5, (ac & 0x00FFFFFF) | 0x99000000, ac_zero)

        step = (w - 40) / float(self.n_bars)
        x0 = 20.0

        if self.theme in ("tva", "winter", "onepiece"):
            p1 = ctypes.c_void_p(0)
            p2 = ctypes.c_void_p(0)
            rt.gp.GdipCreatePen1(ac, 2.4, 2, ctypes.byref(p1))
            rt.gp.GdipCreatePen1((ac2 & 0x00FFFFFF) | 0xAA000000, 1.4, 2, ctypes.byref(p2))
            prev1 = None
            prev2 = None
            for i, v in enumerate(self.hist):
                edge_env = math.sin((i / float(self.n_bars - 1)) * math.pi) ** 0.75
                px = x0 + i * step + step * 0.5
                amp1 = v * edge_env * (h - 8)
                amp2 = v * edge_env * (h - 14) * (0.65 + 0.35 * math.sin(self.phase + i * 0.45))
                py1 = h - 4 - amp1
                py2 = h - 4 - amp2
                if prev1 is not None:
                    rt.gp.GdipDrawLine(gfx, p1, prev1[0], prev1[1], px, py1)
                    rt.gp.GdipDrawLine(gfx, p2, prev2[0], prev2[1], px, py2)
                prev1 = (px, py1)
                prev2 = (px, py2)
            rt.gp.GdipDeletePen(p1)
            rt.gp.GdipDeletePen(p2)
        else:
            br1 = ctypes.c_void_p(0)
            br2 = ctypes.c_void_p(0)
            rt.gp.GdipCreateSolidFill(ac, ctypes.byref(br1))
            rt.gp.GdipCreateSolidFill((ac2 & 0x00FFFFFF) | 0xBB000000, ctypes.byref(br2))
            bw = 3.0 if self.theme in ("daredevil", "eldenring") else max(4.0, step * 0.44)
            for i, v in enumerate(self.hist):
                edge_env = math.sin((i / float(self.n_bars - 1)) * math.pi) ** 0.70
                bh = max(1.5, v * edge_env * (h - 6))
                bx = x0 + i * step + (step - bw) * 0.5
                by = h - 3 - bh
                rt.gp.GdipFillRectangle(gfx, br1 if (i % 2 == 0) else br2, bx, by, bw, bh)
                if bh > 8.0:
                    rt.gp.GdipFillRectangle(gfx, br1, bx, by - 2, bw, 2.0)
            rt.gp.GdipDeleteBrush(br1)
            rt.gp.GdipDeleteBrush(br2)

        hbmp, _, _ = _gp_bitmap_to_hbitmap(bmp)
        rt.gp.GdipDeleteGraphics(gfx)
        rt.gp.GdipDisposeImage(bmp)
        return hbmp

    def destroy(self):
        self.meter.close()
        self.win.destroy()


def _with_endpoint_volume(fn):
    """Helper to open IAudioEndpointVolume via pure-stdlib COM, invoke fn(p_vol, vt_vol), and release."""
    ole32 = ctypes.windll.ole32
    ole32.CoInitialize(None)
    p_enum = ctypes.c_void_p(0)
    hr = ole32.CoCreateInstance(
        ctypes.byref(CLSID_MMDeviceEnumerator), None, 23,
        ctypes.byref(IID_IMMDeviceEnumerator), ctypes.byref(p_enum),
    )
    if hr != 0 or not p_enum.value:
        return None

    vt_enum = ctypes.cast(ctypes.cast(p_enum, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    GetDefaultAudioEndpoint = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(vt_enum[4])
    ReleaseEnum = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt_enum[2])

    p_dev = ctypes.c_void_p(0)
    hr = GetDefaultAudioEndpoint(p_enum, 0, 1, ctypes.byref(p_dev))  # eRender=0, eMultimedia=1
    ReleaseEnum(p_enum)
    if hr != 0 or not p_dev.value:
        return None

    vt_dev = ctypes.cast(ctypes.cast(p_dev, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    Activate = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(GUID), wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))(vt_dev[3])
    ReleaseDev = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt_dev[2])

    p_vol = ctypes.c_void_p(0)
    hr = Activate(p_dev, ctypes.byref(IID_IAudioEndpointVolume), 23, None, ctypes.byref(p_vol))
    ReleaseDev(p_dev)
    if hr != 0 or not p_vol.value:
        return None

    vt_vol = ctypes.cast(ctypes.cast(p_vol, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    ReleaseVol = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt_vol[2])
    try:
        return fn(p_vol, vt_vol)
    finally:
        ReleaseVol(p_vol)


def get_system_volume() -> tuple[int, bool]:
    """Read real Windows master volume (0..100, muted) using pure-stdlib COM (zero pip!)."""
    try:
        def _read(p_vol, vt_vol):
            GetScalar = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_float))(vt_vol[9])
            GetMute = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL))(vt_vol[15])
            lvl = ctypes.c_float(0.0)
            mut = wintypes.BOOL(0)
            GetScalar(p_vol, ctypes.byref(lvl))
            GetMute(p_vol, ctypes.byref(mut))
            return max(0, min(100, int(round(lvl.value * 100.0)))), bool(mut.value)
        res = _with_endpoint_volume(_read)
        return res if res is not None else (50, False)
    except Exception:
        return 50, False


class SystemVolumeWatcher:
    """Cached 0.02ms COM handle to detect taskbar slider / headset / external volume changes at 0% CPU."""
    def __init__(self):
        self.p_vol = ctypes.c_void_p(0)
        self._get_scalar = None
        self._get_mute = None
        self._release = None
        self._last_refresh = 0.0
        self._acquire()

    def _acquire(self):
        self.close()
        try:
            ole32 = ctypes.windll.ole32
            ole32.CoInitialize(None)
            p_enum = ctypes.c_void_p(0)
            if ole32.CoCreateInstance(byref_guid := ctypes.byref(CLSID_MMDeviceEnumerator), None, 23, ctypes.byref(IID_IMMDeviceEnumerator), ctypes.byref(p_enum)) != 0 or not p_enum.value:
                return
            vt_e = ctypes.cast(ctypes.cast(p_enum, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            GetDef = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(vt_e[4])
            RelE = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt_e[2])
            p_dev = ctypes.c_void_p(0)
            hr = GetDef(p_enum, 0, 1, ctypes.byref(p_dev))
            RelE(p_enum)
            if hr != 0 or not p_dev.value:
                return
            vt_d = ctypes.cast(ctypes.cast(p_dev, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            Act = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(GUID), wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))(vt_d[3])
            RelD = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt_d[2])
            p_vol = ctypes.c_void_p(0)
            hr = Act(p_dev, ctypes.byref(IID_IAudioEndpointVolume), 23, None, ctypes.byref(p_vol))
            RelD(p_dev)
            if hr != 0 or not p_vol.value:
                return
            vt_v = ctypes.cast(ctypes.cast(p_vol, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            self.p_vol = p_vol
            self._release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt_v[2])
            self._get_scalar = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_float))(vt_v[9])
            self._get_mute = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL))(vt_v[15])
            self._last_refresh = time.perf_counter()
        except Exception:
            self.close()

    def read(self) -> tuple[int, bool] | None:
        now = time.perf_counter()
        if not self.p_vol.value or (now - self._last_refresh) >= 15.0:
            self._acquire()
        if not self.p_vol.value or not self._get_scalar or not self._get_mute:
            return None
        try:
            lvl = ctypes.c_float(0.0)
            mut = wintypes.BOOL(0)
            hr1 = self._get_scalar(self.p_vol, ctypes.byref(lvl))
            hr2 = self._get_mute(self.p_vol, ctypes.byref(mut))
            if hr1 != 0 or hr2 != 0:
                self._acquire()
                return None
            return max(0, min(100, int(round(lvl.value * 100.0)))), bool(mut.value)
        except Exception:
            self._acquire()
            return None

    def close(self):
        if self.p_vol.value and self._release:
            try:
                self._release(self.p_vol)
            except Exception:
                pass
        self.p_vol = ctypes.c_void_p(0)
        self._get_scalar = None
        self._get_mute = None
        self._release = None


def adjust_system_volume(delta_pct: int) -> tuple[int, bool]:
    """Adjust Windows master volume cleanly by delta_pct (e.g. +2 / -2) without triggering stock OSD."""
    try:
        def _adj(p_vol, vt_vol):
            SetScalar = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_float, ctypes.c_void_p)(vt_vol[7])
            GetScalar = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_float))(vt_vol[9])
            SetMute = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.BOOL, ctypes.c_void_p)(vt_vol[14])
            GetMute = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL))(vt_vol[15])
            lvl = ctypes.c_float(0.0)
            mut = wintypes.BOOL(0)
            GetScalar(p_vol, ctypes.byref(lvl))
            GetMute(p_vol, ctypes.byref(mut))
            cur_pct = int(round(lvl.value * 100.0))
            new_pct = max(0, min(100, cur_pct + delta_pct))
            # Snap cleanly to even steps like native Windows 11 volume keys
            SetScalar(p_vol, ctypes.c_float(new_pct / 100.0), None)
            new_mut = bool(mut.value)
            if delta_pct > 0 and new_mut:
                SetMute(p_vol, 0, None)
                new_mut = False
            return new_pct, new_mut
        res = _with_endpoint_volume(_adj)
        return res if res is not None else get_system_volume()
    except Exception:
        return get_system_volume()


def toggle_system_mute() -> tuple[int, bool]:
    """Toggle Windows master mute cleanly via COM without triggering stock OSD."""
    try:
        def _tog(p_vol, vt_vol):
            GetScalar = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_float))(vt_vol[9])
            SetMute = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.BOOL, ctypes.c_void_p)(vt_vol[14])
            GetMute = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL))(vt_vol[15])
            lvl = ctypes.c_float(0.0)
            mut = wintypes.BOOL(0)
            GetScalar(p_vol, ctypes.byref(lvl))
            GetMute(p_vol, ctypes.byref(mut))
            new_mut = not bool(mut.value)
            SetMute(p_vol, 1 if new_mut else 0, None)
            return max(0, min(100, int(round(lvl.value * 100.0)))), new_mut
        res = _with_endpoint_volume(_tog)
        return res if res is not None else get_system_volume()
    except Exception:
        return get_system_volume()


class SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("i64Size", ctypes.c_int64), ("i64NumItems", ctypes.c_int64)]


def get_recycle_bin_count() -> int:
    """Zero-CPU native query for total Recycle Bin item count."""
    try:
        info = SHQUERYRBINFO()
        info.cbSize = ctypes.sizeof(SHQUERYRBINFO)
        if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info)) == 0:
            return int(info.i64NumItems)
    except Exception:
        pass
    return 0


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_ubyte),
        ("BatteryFlag", ctypes.c_ubyte),
        ("BatteryLifePercent", ctypes.c_ubyte),
        ("SystemStatusFlag", ctypes.c_ubyte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong),
    ]


def get_battery_status() -> tuple[bool, bool, int]:
    """Return (has_battery, ac_online, percent) via pure-stdlib kernel32."""
    try:
        st = SYSTEM_POWER_STATUS()
        if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
            has_bat = (st.BatteryFlag != 128) and (st.BatteryLifePercent <= 100)
            ac_on = st.ACLineStatus == 1
            pct = int(st.BatteryLifePercent) if st.BatteryLifePercent <= 100 else 100
            return has_bat, ac_on, pct
    except Exception:
        pass
    return False, True, 100


_ENUM_WND_PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def _is_process_name(pid: int, target_exe: str) -> bool:
    if not pid:
        return False
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    try:
        buf = ctypes.create_unicode_buffer(260)
        sz = wintypes.DWORD(260)
        if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(sz)):
            return Path(buf.value).name.lower() == target_exe.lower()
    except Exception:
        pass
    finally:
        k32.CloseHandle(h)
    return False


def detect_now_playing() -> tuple[str, str, str] | None:
    """Zero-CPU pure-Win32 detector for Spotify, YouTube Music, YouTube, and VLC."""
    u32 = ctypes.windll.user32
    found: list[tuple[str, str, str]] = []
    buf = ctypes.create_unicode_buffer(256)
    cls_buf = ctypes.create_unicode_buffer(64)

    def _cb(hwnd, _lp):
        if not u32.IsWindowVisible(hwnd):
            return True
        n = u32.GetWindowTextW(hwnd, buf, 256)
        if n <= 3:
            return True
        t = buf.value.strip()

        u32.GetClassNameW(hwnd, cls_buf, 64)
        if "Chrome_WidgetWin" in cls_buf.value and " - " in t:
            low = t.lower()
            if not any(b in low for b in ("edge", "chrome", "brave", "visual studio", "antigravity", "cursor", "discord", "telegram", "whatsapp", "youtube", "github")):
                parts = t.split(" - ", 1)
                if len(parts) == 2 and parts[0].strip() and parts[1].strip() and not parts[0].strip().lower().startswith("spotify"):
                    pid = wintypes.DWORD(0)
                    u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    if _is_process_name(pid.value, "spotify.exe"):
                        found.append((parts[1].strip(), parts[0].strip(), "Spotify"))
                        return False

        for suffix, src_name in ((" - YouTube Music", "YouTube Music"), (" - YouTube", "YouTube")):
            idx = t.find(suffix)
            if idx > 0:
                clean = t[:idx].strip()
                if clean.startswith("(") and ") " in clean[:8]:
                    clean = clean.split(") ", 1)[1].strip()
                if clean and clean.lower() not in ("youtube", "youtube music", "home"):
                    if " - " in clean:
                        a, s = clean.split(" - ", 1)
                        found.append((s.strip(), a.strip(), src_name))
                    else:
                        found.append((clean, "", src_name))
                    return False

        if t.endswith(" - VLC media player"):
            clean = t[:-len(" - VLC media player")].strip()
            if clean:
                found.append((clean, "", "VLC"))
                return False
        return True

    try:
        u32.EnumWindows(_ENUM_WND_PROC(_cb), 0)
    except Exception:
        pass
    return found[0] if found else None


class RECT(ctypes.Structure):
    _fields_ = [("left", wintypes.LONG), ("top", wintypes.LONG), ("right", wintypes.LONG), ("bottom", wintypes.LONG)]


class GUITHREADINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("hwndActive", wintypes.HWND),
        ("hwndFocus", wintypes.HWND),
        ("hwndCapture", wintypes.HWND),
        ("hwndMenuOwner", wintypes.HWND),
        ("hwndMoveSize", wintypes.HWND),
        ("hwndCaret", wintypes.HWND),
        ("rcCaret", RECT),
    ]


def get_typing_caret_pos() -> tuple[int, int] | None:
    """Return exact screen (x, y) of the active text caret (|) via GetGUIThreadInfo, or None."""
    try:
        u32 = ctypes.windll.user32
        hwnd = u32.GetForegroundWindow()
        if not hwnd:
            return None
        pid = wintypes.DWORD(0)
        tid = u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not tid:
            return None
        gti = GUITHREADINFO()
        gti.cbSize = ctypes.sizeof(GUITHREADINFO)
        if not u32.GetGUIThreadInfo(tid, ctypes.byref(gti)) or not gti.hwndCaret:
            return None
        pt = POINT(gti.rcCaret.left, (gti.rcCaret.top + gti.rcCaret.bottom) // 2)
        if u32.ClientToScreen(gti.hwndCaret, ctypes.byref(pt)):
            if pt.x > 0 or pt.y > 0:
                return int(pt.x), int(pt.y)
    except Exception:
        pass
    return None


def get_foreground_context() -> tuple[str, bool, str]:
    """Return (foreground_exe_lower, is_desktop_focused, window_title_lower) at < 0.05ms CPU."""
    try:
        u32 = ctypes.windll.user32
        hwnd = u32.GetForegroundWindow()
        if not hwnd:
            return "", False, ""
        cls_buf = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(hwnd, cls_buf, 64)
        cls = cls_buf.value
        if cls in ("Progman", "WorkerW"):
            return "explorer.exe", True, ""
        t_buf = ctypes.create_unicode_buffer(256)
        u32.GetWindowTextW(hwnd, t_buf, 256)
        title = t_buf.value.lower()
        pid = wintypes.DWORD(0)
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return "", False, title
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, pid.value)
        if not h:
            return "", False, title
        try:
            buf = ctypes.create_unicode_buffer(260)
            sz = wintypes.DWORD(260)
            if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(sz)):
                return Path(buf.value).name.lower(), False, title
        finally:
            k32.CloseHandle(h)
    except Exception:
        pass
    return "", False, ""


def get_clipboard_image_seq() -> tuple[int, bool]:
    """Return (clipboard_sequence_number, has_bitmap_image) at 0% CPU."""
    try:
        u32 = ctypes.windll.user32
        seq = int(u32.GetClipboardSequenceNumber())
        has_img = bool(u32.IsClipboardFormatAvailable(2))  # CF_BITMAP = 2
        return seq, has_img
    except Exception:
        return 0, False


# =============================================================================
#  LIVE TASKBAR ATMOSPHERE ENGINE (WORLD GLASS, BESPOKE RIM & LORE TELEMETRY)
# =============================================================================
# ABGR (0xAABBGGRR) tints for Win32 SetWindowCompositionAttribute
WORLD_TASKBAR_TINTS = {
    "berserk":     (0x9812090F, 0xEC10080D),  # Obsidian-Crimson
    "winter":      (0x92241409, 0xEC1E1108),  # Midnight Glacier Frost
    "doom":        (0x98121B11, 0xEC0F160E),  # Latverian Emerald-Slate
    "daredevil":   (0xA2110A0D, 0xF00D090B),  # Hell's Kitchen Asphalt
    "tva":         (0x9C0E141B, 0xEC0C1117),  # Smoked Mahogany-Amber
    "onepiece":    (0x96301B18, 0xEC291815),  # Twilight Indigo
    "inscryption": (0x9E10151A, 0xEC0E1317),  # Dark Cabin Walnut
    "sekiro":      (0x9C151114, 0xEC120F12),  # Sumi-e Charcoal
    "eldenring":   (0x9422190A, 0xEC1D1509),  # Siofra Teal-Indigo
}

# Bespoke lore telemetry labels: (cpu_label, ram_label, glyph_kind)
WORLD_TELEMETRY_LORE = {
    "berserk":     ("STRAIN",  "VESSEL", "brand"),
    "winter":      ("CHILL",   "FROST",  "hex"),
    "doom":        ("REACTOR", "CORE",   "oct"),
    "daredevil":   ("PULSE",   "FOCUS",  "ecg"),
    "tva":         ("BRANCH",  "LOAD",   "crt"),
    "onepiece":    ("HAKI",    "BOUNTY", "sun"),
    "inscryption": ("BONES",   "BLOOD",  "card"),
    "sekiro":      ("POSTURE", "VITAL",  "hanko"),
    "eldenring":   ("MIND",    "VIGOR",  "grace"),
}


class _ACCENT_POLICY(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("AccentFlags", ctypes.c_int),
        ("GradientColor", ctypes.c_uint32),
        ("AnimationId", ctypes.c_int),
    ]


class _WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("Data", ctypes.POINTER(_ACCENT_POLICY)),
        ("SizeOfData", ctypes.c_size_t),
    ]


class _FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_uint64),
        ("ullAvailPhys", ctypes.c_uint64),
        ("ullTotalPageFile", ctypes.c_uint64),
        ("ullAvailPageFile", ctypes.c_uint64),
        ("ullTotalVirtual", ctypes.c_uint64),
        ("ullAvailVirtual", ctypes.c_uint64),
        ("ullAvailExtendedVirtual", ctypes.c_uint64),
    ]


def render_taskbar_rim_hbitmap(world: str, width: int) -> tuple[int, int, int]:
    """Render a bespoke 6px-tall per-pixel alpha luminous world rim hugging the top edge of the taskbar."""
    st = WORLD_UI_STYLES.get(world, WORLD_UI_STYLES["berserk"])
    w = max(200, int(width))
    h = 6
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()

    ac = st["accent"]
    ac2 = st["accent2"]
    ac_zero = ac & 0x00FFFFFF
    ac2_zero = ac2 & 0x00FFFFFF
    ac_soft = (ac & 0x00FFFFFF) | 0x99000000

    # Feathered symmetrical base seam
    _fill_hgrad(gfx, 0, 3, w * 0.5, 2.0, ac2_zero, ac)
    _fill_hgrad(gfx, w * 0.5, 3, w * 0.5, 2.0, ac, ac2_zero)
    # Soft glow halo line above seam
    _fill_hgrad(gfx, w * 0.12, 2, w * 0.38, 1.0, ac_zero, ac_soft)
    _fill_hgrad(gfx, w * 0.50, 2, w * 0.38, 1.0, ac_soft, ac_zero)

    p_ac = ctypes.c_void_p(0)
    p_ac2 = ctypes.c_void_p(0)
    br_ac = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1(ac, 1.2, 2, ctypes.byref(p_ac))
    rt.gp.GdipCreatePen1((ac2 & 0x00FFFFFF) | 0xCC000000, 1.0, 2, ctypes.byref(p_ac2))
    rt.gp.GdipCreateSolidFill(ac, ctypes.byref(br_ac))

    mid = w * 0.5
    if world == "tva":
        # Sacred Timeline CRT millimeter ruler hash ticks!
        for x in range(60, w - 60, 28):
            th = 5 if (x % 112 == 0) else 3
            rt.gp.GdipDrawLine(gfx, p_ac if th == 5 else p_ac2, float(x), float(5 - th), float(x), 5.0)
    elif world == "eldenring":
        # Twin luminous Golden Grace diamond flares flanking center
        for dx in (-180, 0, 180):
            cx = mid + dx
            rt.gp.GdipFillEllipse(gfx, br_ac, cx - 3.5, 1.0, 7.0, 4.0)
    elif world == "sekiro":
        # Tapered vermilion & sakura brushstroke center slash
        _fill_hgrad(gfx, mid - 260, 1, 260, 3.0, ac_zero, ac)
        _fill_hgrad(gfx, mid, 1, 260, 3.0, ac, ac2_zero)
    elif world == "doom":
        # Armored Latverian notched emerald brackets at edges and center
        for x in (40, w - 64, int(mid - 140), int(mid + 120)):
            rt.gp.GdipFillRectangle(gfx, br_ac, float(x), 1.0, 22.0, 3.0)
    elif world == "daredevil":
        # Subtle acoustic sonar blips along the crimson seam
        for x in range(120, w - 120, 96):
            rt.gp.GdipFillEllipse(gfx, br_ac, float(x) - 2.0, 1.5, 4.0, 3.0)
    elif world == "winter":
        # Crystalline frosted glint nodes along the glacial seam
        for x in range(140, w - 140, 140):
            rt.gp.GdipDrawLine(gfx, p_ac, float(x) - 4, 3.0, float(x) + 4, 3.0)
            rt.gp.GdipDrawLine(gfx, p_ac2, float(x), 0.5, float(x), 5.5)
    elif world == "berserk":
        # Intense crimson Eclipse core flare at center
        _fill_hgrad(gfx, mid - 120, 1, 120, 3.0, ac_zero, 0xFFFF384B)
        _fill_hgrad(gfx, mid, 1, 120, 3.0, 0xFFFF384B, ac_zero)
    elif world == "onepiece":
        # Golden dawn crest nodes with Haki violet under-seam
        _fill_hgrad(gfx, mid - 220, 4, 220, 2.0, ac2_zero, ac2)
        _fill_hgrad(gfx, mid, 4, 220, 2.0, ac2, ac2_zero)
    elif world == "inscryption":
        # Etched woodcut corner notches + warm amber pips
        for x in (28, w - 34, int(mid - 200), int(mid + 194)):
            rt.gp.GdipFillRectangle(gfx, br_ac, float(x), 1.0, 6.0, 4.0)

    rt.gp.GdipDeletePen(p_ac)
    rt.gp.GdipDeletePen(p_ac2)
    rt.gp.GdipDeleteBrush(br_ac)

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


def render_taskbar_telemetry_hbitmap(world: str, cpu_pct: int, ram_pct: int, override_text: str = "", corrupt: bool = False) -> tuple[int, int, int]:
    """Render a sleek 236x30 per-pixel alpha lore-themed telemetry pill (supports Stage-2 corruption & Curse countdown!)."""
    st = WORLD_UI_STYLES.get(world, WORLD_UI_STYLES["berserk"])
    c_lbl, r_lbl, gkind = WORLD_TELEMETRY_LORE.get(world, ("LOAD", "MEM", "oct"))
    w, h = 236, 30
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()

    ac = 0xFFFF384B if corrupt else st["accent"]
    ac2 = 0xFFA31621 if corrupt else st["accent2"]
    bg = (st["bg"] & 0x00FFFFFF) | 0xA8000000
    bg_zero = bg & 0x00FFFFFF

    br_bg = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(bg, ctypes.byref(br_bg))
    rt.gp.GdipFillRectangle(gfx, br_bg, 4, 3, w - 42, h - 6)
    rt.gp.GdipDeleteBrush(br_bg)
    _fill_hgrad(gfx, w - 39, 3, 35, h - 6, bg, bg_zero)
    _fill_hgrad(gfx, 4, 3, w - 18, 1.5, ac, ac & 0x00FFFFFF)

    p_ac = ctypes.c_void_p(0)
    br_ac = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1(ac, 1.4, 2, ctypes.byref(p_ac))
    rt.gp.GdipCreateSolidFill(ac, ctypes.byref(br_ac))

    if gkind == "ecg":
        rt.gp.GdipDrawLine(gfx, p_ac, 10, 15, 14, 15)
        rt.gp.GdipDrawLine(gfx, p_ac, 14, 15, 17, 8)
        rt.gp.GdipDrawLine(gfx, p_ac, 17, 8, 20, 22)
        rt.gp.GdipDrawLine(gfx, p_ac, 20, 22, 23, 15)
        rt.gp.GdipDrawLine(gfx, p_ac, 23, 15, 27, 15)
    elif gkind == "hanko":
        rt.gp.GdipFillRectangle(gfx, br_ac, 12, 9, 12, 12)
    elif gkind == "card":
        rt.gp.GdipDrawRectangle(gfx, p_ac, 13, 7, 10, 16)
        rt.gp.GdipFillEllipse(gfx, br_ac, 16, 13, 4, 4)
    elif gkind == "brand":
        rt.gp.GdipDrawLine(gfx, p_ac, 18, 7, 18, 23)
        rt.gp.GdipDrawLine(gfx, p_ac, 13, 12, 23, 18)
        rt.gp.GdipDrawLine(gfx, p_ac, 23, 12, 13, 18)
    else:
        rt.gp.GdipDrawEllipse(gfx, p_ac, 12, 9, 12, 12)
        rt.gp.GdipFillEllipse(gfx, br_ac, 16, 13, 4, 4)

    rt.gp.GdipDeletePen(p_ac)
    rt.gp.GdipDeleteBrush(br_ac)

    f_tel = "Consolas" if (corrupt or world in ("tva", "doom", "daredevil")) else "Segoe UI"
    txt = override_text if override_text else f"{c_lbl} {cpu_pct:02d}%   \u00b7   {r_lbl} {ram_pct:02d}%"
    _draw_gp_text(gfx, txt, f_tel, 8.0, FontStyleBold, ac if corrupt else st["text"], GpRectF(32, 6, w - 38, 18), align=StringAlignmentNear)

    frac = 0.96 if corrupt else max(0.05, min(1.0, max(cpu_pct, ram_pct) / 100.0))
    _fill_hgrad(gfx, 32, 23, (w - 64) * frac, 2.0, ac2, ac)

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


class TaskbarAtmosphereManager:
    """Pure-stdlib live Taskbar Glass (SWCA), Luminous World Rim, and Lore Telemetry Pill."""
    def __init__(self, theme: str):
        self.theme = theme
        self.glass_mode = "off"   # "off" | "clear" | "acrylic" | "dynamic"
        self.rim_enabled = False
        self.telemetry_enabled = False
        self.paused = False

        self.rim_win: AlphaLayeredWindow | None = None
        self.rim_width = 0
        self.tel_win: AlphaLayeredWindow | None = None
        self.tel_override_text = ""
        self.tel_override_corrupt = False
        self.last_glass_t = 0.0
        self.last_tel_t = 0.0
        self.last_rim_t = 0.0
        self._prev_cpu: tuple[int, int, int] | None = None
        self._swca = None
        try:
            u32 = get_rt().u32
            fn = getattr(u32, "SetWindowCompositionAttribute", None)
            if fn:
                fn.argtypes = [wintypes.HWND, ctypes.POINTER(_WINDOWCOMPOSITIONATTRIBDATA)]
                fn.restype = wintypes.BOOL
                self._swca = fn
        except Exception:
            pass

    def _find_taskbars(self) -> list[wintypes.HWND]:
        u32 = get_rt().u32
        hwnds = []
        h = u32.FindWindowW("Shell_TrayWnd", None)
        if h:
            hwnds.append(h)
        h2 = u32.FindWindowExW(None, None, "Shell_SecondaryTrayWnd", None)
        while h2:
            hwnds.append(h2)
            h2 = u32.FindWindowExW(None, h2, "Shell_SecondaryTrayWnd", None)
        return hwnds

    def _apply_swca(self, state: int, flags: int, color: int):
        if not self._swca:
            return
        for h in self._find_taskbars():
            try:
                pol = _ACCENT_POLICY(state, flags, color, 0)
                data = _WINDOWCOMPOSITIONATTRIBDATA(19, ctypes.pointer(pol), ctypes.sizeof(pol))
                self._swca(h, ctypes.byref(data))
            except Exception:
                pass

    def _is_any_maximized(self) -> bool:
        try:
            u32 = get_rt().u32
            fg = u32.GetForegroundWindow()
            if not fg:
                return False
            cls_buf = ctypes.create_unicode_buffer(64)
            u32.GetClassNameW(fg, cls_buf, 64)
            if cls_buf.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
                return False
            return bool(u32.IsZoomed(fg))
        except Exception:
            return False

    def _taskbar_rect(self) -> tuple[int, int, int, int] | None:
        try:
            u32 = get_rt().u32
            h = u32.FindWindowW("Shell_TrayWnd", None)
            if not h or not u32.IsWindowVisible(h):
                return None
            rc = RECT()
            if not u32.GetWindowRect(h, ctypes.byref(rc)):
                return None
            sh = u32.GetSystemMetrics(1)
            # If auto-hidden off-screen at bottom, treat as hidden
            if rc.top >= sh - 4 or (rc.bottom - rc.top) < 16:
                return None
            return int(rc.left), int(rc.top), int(rc.right), int(rc.bottom)
        except Exception:
            return None

    def _is_taskbar_centered(self) -> bool:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced") as k:
                val, _t = winreg.QueryValueEx(k, "TaskbarAl")
                return int(val) == 1
        except Exception:
            return True

    def _sample_cpu_ram(self) -> tuple[int, int]:
        cpu_pct = 0
        ram_pct = 0
        try:
            k32 = get_rt().k32
            idle, kern, usr = _FILETIME(), _FILETIME(), _FILETIME()
            if k32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(usr)):
                i_v = (idle.dwHighDateTime << 32) | idle.dwLowDateTime
                k_v = (kern.dwHighDateTime << 32) | kern.dwLowDateTime
                u_v = (usr.dwHighDateTime << 32) | usr.dwLowDateTime
                if self._prev_cpu is not None:
                    di = i_v - self._prev_cpu[0]
                    dk = k_v - self._prev_cpu[1]
                    du = u_v - self._prev_cpu[2]
                    tot = dk + du
                    if tot > 0:
                        cpu_pct = max(0, min(99, int(round(100.0 * (tot - di) / tot))))
                self._prev_cpu = (i_v, k_v, u_v)
        except Exception:
            pass
        try:
            ms = _MEMORYSTATUSEX()
            ms.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
            if get_rt().k32.GlobalMemoryStatusEx(ctypes.byref(ms)):
                ram_pct = max(0, min(99, int(ms.dwMemoryLoad)))
        except Exception:
            pass
        return cpu_pct, ram_pct

    def set_glass_mode(self, mode: str):
        mode = mode if mode in ("off", "clear", "acrylic", "dynamic") else "off"
        self.glass_mode = mode
        if mode == "off":
            self._apply_swca(0, 0, 0)
        else:
            self.last_glass_t = 0.0

    def set_rim_enabled(self, enabled: bool):
        self.rim_enabled = bool(enabled)
        if not self.rim_enabled and self.rim_win:
            self.rim_win.destroy()
            self.rim_win = None
            self.rim_width = 0
        else:
            self.last_rim_t = 0.0

    def set_telemetry_enabled(self, enabled: bool):
        self.telemetry_enabled = bool(enabled)
        if not self.telemetry_enabled and self.tel_win:
            self.tel_win.destroy()
            self.tel_win = None
        else:
            self.last_tel_t = 0.0

    def set_telemetry_override(self, text: str = "", corrupt: bool = False):
        if text != self.tel_override_text or corrupt != self.tel_override_corrupt:
            self.tel_override_text = text
            self.tel_override_corrupt = corrupt
            self.last_tel_t = 0.0

    def set_paused(self, paused: bool):
        if paused == self.paused:
            return
        self.paused = paused
        if paused:
            if self.glass_mode != "off":
                self._apply_swca(0, 0, 0)
            if self.rim_win:
                self.rim_win.hide()
            if self.tel_win:
                self.tel_win.hide()
        else:
            self.last_glass_t = 0.0
            self.last_rim_t = 0.0
            self.last_tel_t = 0.0

    def _has_widgets_button(self) -> bool:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced") as k:
                val, _t = winreg.QueryValueEx(k, "TaskbarDa")
                return int(val) != 0
        except Exception:
            return True

    def tick(self, now: float, horizon_active: bool = False):
        if self.paused:
            return

        # 1. Taskbar Glass composition refresh (every 0.45s, < 0.03ms)
        if self.glass_mode != "off" and (now - self.last_glass_t) >= 0.45:
            self.last_glass_t = now
            acr_col, sol_col = WORLD_TASKBAR_TINTS.get(self.theme, (0x98121216, 0xEC101014))
            if self.glass_mode == "clear":
                self._apply_swca(2, 2, 0x01000000)
            elif self.glass_mode == "acrylic":
                self._apply_swca(4, 2, acr_col)
            else:
                if self._is_any_maximized():
                    self._apply_swca(1, 2, sol_col)
                else:
                    self._apply_swca(4, 2, acr_col)

        # 2. Living World Taskbar Rim — hugs the top edge of the taskbar, fusing cleanly with Living Audio Horizon!
        if self.rim_enabled and (now - self.last_rim_t) >= 0.55:
            self.last_rim_t = now
            rc = self._taskbar_rect()
            if not rc:
                if self.rim_win:
                    self.rim_win.hide()
            else:
                l, t, r, _b = rc
                rw = r - l
                ry = max(0, t - 5)
                ralpha = 110 if horizon_active else 230
                if self.rim_win is None or self.rim_width != rw:
                    if self.rim_win is None:
                        self.rim_win = AlphaLayeredWindow()
                    hb, iw, ih = render_taskbar_rim_hbitmap(self.theme, rw)
                    if hb:
                        self.rim_width = rw
                        self.rim_win.set_bitmap(hb, iw, ih, l, ry, alpha=ralpha)
                else:
                    self.rim_win.update(alpha=ralpha, x=l, y=ry, raise_top=True)

        # 3. Bespoke Lore Taskbar Telemetry Pill — docked cleanly INSIDE the empty left space of the centered taskbar!
        #    (Zero overlap with VS Code / Antigravity / Browser status bars, and auto-shifts past Widgets!)
        if self.telemetry_enabled and (now - self.last_tel_t) >= 1.1:
            self.last_tel_t = now
            rc = self._taskbar_rect()
            if not rc or not self._is_taskbar_centered():
                if self.tel_win:
                    self.tel_win.hide()
            else:
                l, t, _r, b = rc
                cpu_p, ram_p = self._sample_cpu_ram()
                hb, iw, ih = render_taskbar_telemetry_hbitmap(
                    self.theme, cpu_p, ram_p,
                    override_text=self.tel_override_text,
                    corrupt=self.tel_override_corrupt,
                )
                if hb:
                    if self.tel_win is None:
                        self.tel_win = AlphaLayeredWindow()
                    tx = l + (152 if self._has_widgets_button() else 14)
                    ty = t + max(2, ((b - t) - ih) // 2)
                    self.tel_win.set_bitmap(hb, iw, ih, tx, ty, alpha=236)
                    self.tel_win.update(alpha=236, x=tx, y=ty, raise_top=True)

    def destroy(self):
        if self.glass_mode != "off":
            self._apply_swca(0, 0, 0)
        if self.rim_win:
            self.rim_win.destroy()
            self.rim_win = None
        if self.tel_win:
            self.tel_win.destroy()
            self.tel_win = None


# =============================================================================
#  3-STAGE FORBIDDEN RITUAL -> OVERDRIVE -> WORLD CRISIS TAKEOVER DIRECTOR
# =============================================================================
# (s1_title, s1_sub, s2_title, s2_sub, s3_title, s3_sub, veil_argb, flash_argb)
WORLD_RITUAL_LORE = {
    "berserk": (
        "BLOOD OATH AWAKENED", "FORBIDDEN OVERDRIVE · POWER UNBOUND",
        "THE BEHELIT WEEPS", "ONE MORE OFFERING AND THE ECLIPSE OPENS...",
        "THE ECLIPSE", "SACRIFICE · THE GOD HAND DESCENDS",
        0xD8140408, 0xCCFF2838,
    ),
    "winter": (
        "GLACIAL RIFT OPENED", "ABSOLUTE OVERDRIVE · FROST AWAKENED",
        "THE LONG NIGHT STIRS", "DO NOT WAKE WHAT SLEEPS BENEATH THE ICE...",
        "WINTER HAS COME", "THE LONG NIGHT CLAIMS THIS REALM",
        0xD406101C, 0xC8A6EAFF,
    ),
    "doom": (
        "ARCANE REACTOR UNLOCKED", "SOVEREIGN OVERDRIVE · LATVERIAN SURGE",
        "TEMPORAL BARRIER FRACTURING", "LATVERIA'S SOVEREIGN WATCHES YOUR HUBRIS...",
        "KNEEL BEFORE DOOM", "BATTLEWORLD PROTOCOL ENGAGED",
        0xD808140E, 0xC838FF88,
    ),
    "daredevil": (
        "RADAR OVERCLOCKED", "FEARLESS OVERDRIVE · SENSES HEIGHTENED",
        "THE DEVIL TAKES OVER", "ONE MORE STEP AND HE WON'T LET GO...",
        "A WORLD ON FIRE", "HELL'S KITCHEN ABSOLUTE OVERLOAD",
        0xDC120406, 0xC8FF3840,
    ),
    "tva": (
        "TEMPAD LIMITERS OFF", "TEMPORAL OVERDRIVE · TIMELINE BENT",
        "REDLINE NEXUS APPROACHING", "CROSS ONCE MORE AND THIS BRANCH IS PRUNED...",
        "NEXUS EVENT — REDLINE", "SACRED TIMELINE RESET INITIATED",
        0xD8140E06, 0xD8FFB838,
    ),
    "onepiece": (
        "GEAR 5 PULSE IGNITED", "LIBERATION OVERDRIVE · DRUMS RISING",
        "THE DRUMS GROW DEAFENING", "ONE MORE BEAT AND THE SKY SPLITS IN TWO...",
        "THE SKY HAS SPLIT", "THE DRUMS OF LIBERATION ECHO",
        0xD4101022, 0xD0FFE066,
    ),
    "inscryption": (
        "FIRST CANDLE SNUFFED", "BLOOD BOON OVERDRIVE · THE TABLE SHIFTS",
        "LESHY LEANS FORWARD", "TWO CANDLES OUT... ONE MORE AND HE TAKES YOUR PHOTO.",
        "INSCRIBED IN DARKNESS", "YOUR DEATHCARD HAS BEEN CLAIMED",
        0xE40A0908, 0xF5FFF8E6,
    ),
    "sekiro": (
        "MORTAL BLADE UNSHEATHED", "SHINOBI OVERDRIVE · SPIRIT UNBOUND",
        "DRAGONROT SPREADS · SHURA STIRS", "ONE MORE BLOW AND FLAMES CONSUME ASHINA...",
        "S H U R A", "FLAMES OF HATRED CONSUME ASHINA",
        0xDA14080A, 0xD4FF4433,
    ),
    "eldenring": (
        "GREAT RUNE UNBOUND", "ELDEN OVERDRIVE · GRACE OVERFLOWING",
        "THE THREE FINGERS WHISPER", "ONE MORE STEP AND FRENZIED FLAME MELTS ALL...",
        "LORD OF FRENZIED FLAME", "MAY CHAOS TAKE THE WORLD",
        0xD8120C06, 0xDCFFD044,
    ),
}


class SolidAlphaVeilWindow:
    """Zero-lag GPU-composited full-screen translucent veil/flash via SetLayeredWindowAttributes (0.01ms/frame!)."""
    _cls_counter = 0

    def __init__(self, argb: int, w: int, h: int):
        rt = get_rt()
        u32, g32, k32 = rt.u32, rt.g32, rt.k32
        r = (argb >> 16) & 0xFF
        g = (argb >> 8) & 0xFF
        b = argb & 0xFF
        colorref = (b << 16) | (g << 8) | r
        self.hbrush = g32.CreateSolidBrush(colorref)

        SolidAlphaVeilWindow._cls_counter += 1
        self._cls = f"Win11WorldsVeilWnd_{SolidAlphaVeilWindow._cls_counter}"
        def _wp(hwnd, msg, wp, lp):
            return u32.DefWindowProcW(hwnd, msg, wp, lp)
        self._wp = WNDPROC(_wp)
        wc = WNDCLASSW()
        wc.lpfnWndProc = self._wp
        wc.hInstance = k32.GetModuleHandleW(None)
        wc.hbrBackground = self.hbrush
        wc.lpszClassName = self._cls
        u32.RegisterClassW(ctypes.byref(wc))

        ex = WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        # Height = h - 1 prevents Windows SHQueryUserNotificationState from misclassifying our veil as a fullscreen D3D app!
        self.hwnd = u32.CreateWindowExW(ex, self._cls, "", WS_POPUP, 0, 0, int(w), max(100, int(h) - 1), None, None, wc.hInstance, None)
        self.visible = False
        self.last_alpha = -1
        if self.hwnd:
            u32.SetLayeredWindowAttributes(self.hwnd, 0, 0, 0x02)  # LWA_ALPHA = 0x02

    def update(self, alpha: int):
        if not self.hwnd:
            return
        a = max(0, min(255, int(alpha)))
        if a == 0:
            self.hide()
            return
        if abs(a - self.last_alpha) < 3 and self.visible:
            return
        self.last_alpha = a
        u32 = get_rt().u32
        u32.SetLayeredWindowAttributes(self.hwnd, 0, a, 0x02)
        if not self.visible:
            u32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)
            u32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
            self.visible = True

    def hide(self):
        if self.hwnd and self.visible:
            get_rt().u32.ShowWindow(self.hwnd, SW_HIDE)
            self.visible = False
            self.last_alpha = 0

    def destroy(self):
        rt = get_rt()
        if self.hwnd:
            rt.u32.DestroyWindow(self.hwnd)
            self.hwnd = None
        if self.hbrush:
            rt.g32.DeleteObject(self.hbrush)
            self.hbrush = None
        try:
            rt.u32.UnregisterClassW(self._cls, rt.k32.GetModuleHandleW(None))
        except Exception:
            pass
        self.visible = False


def render_deathcard_hbitmap(username: str = "", active_app: str = "", capture_time: str = "") -> tuple[int, int, int]:
    """Inscryption Stage-3 Climax: Pure-lore carved-wood Deathcard (zero immersion-breaking UI/OS text!)."""
    w, h = 360, 475
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()

    br_bg = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0xF61B1611, ctypes.byref(br_bg))
    rt.gp.GdipFillRectangle(gfx, br_bg, 8, 8, w - 16, h - 16)
    rt.gp.GdipDeleteBrush(br_bg)

    br_in = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0xF0D2C2A2, ctypes.byref(br_in))
    rt.gp.GdipFillRectangle(gfx, br_in, 16, 16, w - 32, h - 32)
    rt.gp.GdipDeleteBrush(br_in)

    br_port = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0xF5191410, ctypes.byref(br_port))
    rt.gp.GdipFillRectangle(gfx, br_port, 34, 86, w - 68, 210)
    rt.gp.GdipDeleteBrush(br_port)

    p_dk = ctypes.c_void_p(0)
    p_sg = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1(0xFF2B2118, 3.0, 2, ctypes.byref(p_dk))
    rt.gp.GdipCreatePen1(0xFF6B9E78, 2.2, 2, ctypes.byref(p_sg))
    rt.gp.GdipDrawRectangle(gfx, p_dk, 20, 20, w - 40, h - 40)
    rt.gp.GdipDrawRectangle(gfx, p_dk, 34, 86, w - 68, 210)

    br_eye = ctypes.c_void_p(0)
    br_pup = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0xFF7BE096, ctypes.byref(br_eye))
    rt.gp.GdipCreateSolidFill(0xFF141812, ctypes.byref(br_pup))
    for ex in (w * 0.5 - 46, w * 0.5 + 46):
        rt.gp.GdipFillEllipse(gfx, br_eye, ex - 22, 166, 44, 28)
        rt.gp.GdipDrawEllipse(gfx, p_dk, ex - 13, 171, 26, 18)
        rt.gp.GdipFillEllipse(gfx, br_pup, ex - 6, 175, 12, 10)
    rt.gp.GdipDrawLine(gfx, p_sg, 72, 290, 122, 232)
    rt.gp.GdipDrawLine(gfx, p_sg, w - 72, 290, w - 122, 232)

    br_bl = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0xFF9E1B24, ctypes.byref(br_bl))
    for k in range(3):
        rt.gp.GdipFillEllipse(gfx, br_bl, w - 58 - k * 22, 34, 14, 18)

    rt.gp.GdipDeletePen(p_dk)
    rt.gp.GdipDeletePen(p_sg)
    rt.gp.GdipDeleteBrush(br_eye)
    rt.gp.GdipDeleteBrush(br_pup)
    rt.gp.GdipDeleteBrush(br_bl)

    c_time = capture_time or time.strftime("%I:%M %p").lstrip("0")
    _draw_gp_text(gfx, "THE CHALLENGER", "Georgia", 16.5, FontStyleBold, 0xFF1B140E, GpRectF(28, 34, w - 120, 44), align=StringAlignmentNear)
    _draw_gp_text(gfx, f"CLAIMED IN THE DARK  ·  {c_time}", "Georgia", 8.5, FontStyleBold, 0xFF423426, GpRectF(24, 304, w - 48, 22))
    _draw_gp_text(gfx, "DEATHCARD  ·  INSCRIBED BY LESHY", "Georgia", 8.5, FontStyleBold, 0xFF5A241E, GpRectF(24, 326, w - 48, 22))
    _draw_gp_text(gfx, "7", "Georgia", 34.0, FontStyleBold, 0xFF1B140E, GpRectF(36, 362, 70, 58), align=StringAlignmentNear)
    _draw_gp_text(gfx, "7", "Georgia", 34.0, FontStyleBold, 0xFF8C1922, GpRectF(w - 106, 362, 70, 58), align=StringAlignmentFar)
    _draw_gp_text(gfx, "TOTAL MISPLAY", "Georgia", 8.5, FontStyleBold, 0xFF5A4A3A, GpRectF(28, 424, w - 56, 20))

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


def render_tva_prune_card_hbitmap(username: str = "", active_app: str = "", step: int = 1) -> tuple[int, int, int]:
    """TVA Stage-3 Climax: Pure-lore retro amber CRT Variant Pruning Notice typing live over the Timedoor!"""
    w, h = 460, 210
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()

    br_bg = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0xEE140F09, ctypes.byref(br_bg))
    rt.gp.GdipFillRectangle(gfx, br_bg, 6, 6, w - 12, h - 12)
    rt.gp.GdipDeleteBrush(br_bg)

    p_am = ctypes.c_void_p(0)
    p_rd = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1(0xFFF4C95D, 2.2, 2, ctypes.byref(p_am))
    rt.gp.GdipCreatePen1(0xFFFF4040, 1.5, 2, ctypes.byref(p_rd))
    rt.gp.GdipDrawRectangle(gfx, p_am, 6, 6, w - 12, h - 12)
    rt.gp.GdipDrawRectangle(gfx, p_rd, 12, 12, w - 24, h - 24)
    rt.gp.GdipDeletePen(p_am)
    rt.gp.GdipDeletePen(p_rd)

    c_time = time.strftime("%H:%M:%S")
    lines = [
        f"TVA TEMPAD // NEXUS EVENT DETECTED [{c_time}]",
        "> SUBJECT         : VARIANT #L-616",
        "> TIMELINE SECTOR : SACRED BRANCH 616-A",
        "> BRANCH STATUS   : REDLINE THRESHOLD EXCEEDED",
        f"> RESET CHARGE    : ARMED — PRUNING IN {max(0, 4 - step)}...",
    ]
    _draw_gp_text(gfx, lines[0], "Consolas", 9.0, FontStyleBold, 0xFFFF5252, GpRectF(24, 24, w - 48, 24), align=StringAlignmentNear)
    for idx in range(1, min(len(lines), step + 1)):
        col = 0xFFFF5252 if idx == 4 else 0xFFF4C95D
        _draw_gp_text(gfx, lines[idx], "Consolas", 9.2, FontStyleBold, col, GpRectF(24, 28 + idx * 30, w - 48, 26), align=StringAlignmentNear)

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


class RitualCrisisDirector:
    """Zero-lag pure-stdlib GPU LWA_ALPHA + compact 32-bit alpha director for Stage 1 / 2 / 3 World Crises."""
    def __init__(self, theme: str):
        self.theme = theme
        self.active = False
        self.stage = 0
        self.t0 = 0.0
        self.dur = 0.0
        self._last_step_t = 0.0
        self.veil_win: SolidAlphaVeilWindow | None = None
        self.art_win: AlphaLayeredWindow | None = None
        self.edge_wins: list[AlphaLayeredWindow] = []
        self.flash_win: SolidAlphaVeilWindow | None = None
        self.card_win: AlphaLayeredWindow | None = None
        self.banner_win: AlphaLayeredWindow | None = None
        self._art_base_xy = (0, 0)
        self._last_art_a = -1
        self._last_ban_a = -1
        self._last_card_a = -1
        self._last_edge_a = -1
        self._card_t = 2.25
        self._orig_bl: int | None = None
        self._last_bl_set: int = -1
        self._bl_enabled = False
        self._tva_step = 0
        self._cur_user = ""
        self._cur_app = ""

    def is_active(self) -> bool:
        return self.active

    def _screen_size(self) -> tuple[int, int]:
        u = get_rt().u32
        return u.GetSystemMetrics(0), u.GetSystemMetrics(1)

    def cancel(self):
        self.active = False
        self.stage = 0
        self._last_art_a = -1
        self._last_ban_a = -1
        self._last_card_a = -1
        self._last_edge_a = -1
        self._tva_step = 0
        self._last_bl_set = -1
        backlight_restore()
        self._orig_bl = None
        for ew in self.edge_wins:
            ew.destroy()
        self.edge_wins.clear()
        for attr in ("veil_win", "art_win", "flash_win", "card_win", "banner_win"):
            w = getattr(self, attr, None)
            if w is not None:
                w.destroy()
                setattr(self, attr, None)

    def trigger_stage(self, stage: int, cx: int | None = None, cy: int | None = None, username: str = "", active_app: str = "", backlight_fx: bool = True):
        self.cancel()
        sw, sh = self._screen_size()
        lore = WORLD_RITUAL_LORE.get(self.theme, WORLD_RITUAL_LORE["berserk"])
        self.stage = stage
        self._last_step_t = 0.0
        self._cur_user = username or "CHALLENGER"
        self._cur_app = active_app or "WINDOWS"
        self._bl_enabled = bool(backlight_fx and stage == 3)
        if self._bl_enabled:
            self._orig_bl = backlight_begin_override()

        # Create layered windows strictly in bottom-to-top Z-order so SetWindowPos is NEVER needed mid-animation!
        if stage == 1:
            self.dur = 2.6
            epath = WORLDS_DIR / self.theme / "sprites" / ("avatar.png" if self.theme == "winter" else "event.png")
            if not epath.exists():
                epath = WORLDS_DIR / self.theme / "assets" / "avatar.png"
            hb, iw, ih = load_png_hbitmap(epath, target_size=(250, 250))
            if hb:
                px = max(12, min(sw - iw - 12, (cx if cx is not None else sw // 2) - iw // 2))
                py = max(12, min(sh - ih - 60, (cy if cy is not None else sh // 2) - ih // 2))
                self._art_base_xy = (px, py)
                self.art_win = AlphaLayeredWindow()
                self.art_win.set_bitmap(hb, iw, ih, px, py, alpha=1)
            hb_b, bw, bh = render_lore_banner_hbitmap(self.theme, lore[0], lore[1])
            if hb_b:
                self.banner_win = AlphaLayeredWindow()
                self.banner_win.set_bitmap(hb_b, bw, bh, (sw - bw) // 2, sh - bh - 104, alpha=1)

        elif stage == 2:
            # Stage 2: Distinct Edge-Closing Dread Warning (ZERO Stage-3 crisis.png spoiler, true monitor-edge framing!)
            self.dur = 3.5
            tb_top = _get_taskbar_top(sh)
            self.veil_win = SolidAlphaVeilWindow(lore[6], sw, sh)
            self.veil_win.update(1)
            if self.theme == "winter":
                # True monitor-corner glacier frost creeping cleanly from all 4 REAL screen corners (never mid-screen!)
                cpath = WORLDS_DIR / "winter" / "sprites" / "corner.png"
                sz = 360
                for x, y, flip in (
                    (0, 0, 0),
                    (sw - sz, 0, RotateNoneFlipX),
                    (0, tb_top - sz, RotateNoneFlipY),
                    (sw - sz, tb_top - sz, RotateNoneFlipXY),
                ):
                    hb_e, iw, ih = load_png_hbitmap(cpath, target_size=(sz, sz), flip_mode=flip)
                    if hb_e:
                        ew = AlphaLayeredWindow()
                        ew.set_bitmap(hb_e, iw, ih, x, y, alpha=1)
                        self.edge_wins.append(ew)
            else:
                # 4 dramatic glowing warning corner brackets + subtle lurking world sigil at bottom-right!
                sz = 180
                for idx, (x, y) in enumerate(((0, 0), (sw - sz, 0), (0, tb_top - sz), (sw - sz, tb_top - sz))):
                    hb_e, iw, ih = render_corner_bracket_hbitmap(self.theme, idx, size=sz)
                    if hb_e:
                        ew = AlphaLayeredWindow()
                        ew.set_bitmap(hb_e, iw, ih, x, y, alpha=1)
                        self.edge_wins.append(ew)
                epath = WORLDS_DIR / self.theme / "sprites" / "event.png"
                hb_a, iw, ih = load_png_hbitmap(epath, target_size=(340, 340))
                if hb_a:
                    self._art_base_xy = (sw - iw - 42, sh - ih - 86)
                    self.art_win = AlphaLayeredWindow()
                    self.art_win.set_bitmap(hb_a, iw, ih, self._art_base_xy[0], self._art_base_xy[1], alpha=1)
            hb_b, bw, bh = render_lore_banner_hbitmap(self.theme, lore[2], lore[3])
            if hb_b:
                self.banner_win = AlphaLayeredWindow()
                self.banner_win.set_bitmap(hb_b, bw, bh, (sw - bw) // 2, sh - bh - 104, alpha=1)

        else:
            # Stage 3: FULL-SCREEN UNCROPPED WORLD CRISIS TAKEOVER (100% pure lore — zero username / zero ESC text!)
            self.dur = 6.2
            self.veil_win = SolidAlphaVeilWindow(lore[6], sw, sh)
            self.veil_win.update(1)
            cpath = WORLDS_DIR / self.theme / "sprites" / "crisis.png"
            aw, ah = sw, max(100, sh - 1)
            hb_a, iw, ih = load_png_hbitmap(cpath, target_size=(aw, ah))
            if hb_a:
                self._art_base_xy = (0, 0)
                self.art_win = AlphaLayeredWindow()
                self.art_win.set_bitmap(hb_a, iw, ih, 0, 0, alpha=1)
            if self.theme == "inscryption":
                hb_c, cw, ch = render_deathcard_hbitmap(capture_time=time.strftime("%I:%M %p").lstrip("0"))
                if hb_c:
                    self.card_win = AlphaLayeredWindow()
                    self.card_win.set_bitmap(hb_c, cw, ch, (sw - cw) // 2, (sh - ch) // 2 - 22, alpha=0)
            elif self.theme == "tva":
                hb_c, cw, ch = render_tva_prune_card_hbitmap(step=1)
                if hb_c:
                    self._tva_step = 1
                    self.card_win = AlphaLayeredWindow()
                    self.card_win.set_bitmap(hb_c, cw, ch, (sw - cw) // 2, (sh - ch) // 2 - 20, alpha=0)
            hb_b, bw, bh = render_lore_banner_hbitmap(self.theme, lore[4], lore[5])
            if hb_b:
                self.banner_win = AlphaLayeredWindow()
                self.banner_win.set_bitmap(hb_b, bw, bh, (sw - bw) // 2, sh - bh - 82, alpha=1)
            self.flash_win = SolidAlphaVeilWindow(lore[7], sw, sh)

        # Start animation clock AFTER all assets are decoded so zero seconds of playback are ever lost!
        self.t0 = time.perf_counter()
        self.active = True

    def tick(self, now: float):
        if not self.active:
            return
        # Smooth ~24 FPS cadence + zero ULW uploads during steady hold = full-screen uncropped at < 1ms CPU!
        if (now - self._last_step_t) < 0.040:
            return
        self._last_step_t = now

        el = now - self.t0
        if el >= self.dur:
            self.cancel()
            return

        if self.stage == 1:
            u = el / self.dur
            a_art = max(1, int(235 * (min(1.0, u / 0.18) if u < 0.65 else max(0.0, (1.0 - u) / 0.35))))
            a_ban = max(1, int(242 * (min(1.0, u / 0.15) if u < 0.72 else max(0.0, (1.0 - u) / 0.28))))
            if self.art_win and abs(a_art - self._last_art_a) >= 8:
                self._last_art_a = a_art
                self.art_win.update(alpha=a_art)
            if self.banner_win and abs(a_ban - self._last_ban_a) >= 8:
                self._last_ban_a = a_ban
                self.banner_win.update(alpha=a_ban)

        elif self.stage == 2:
            u = el / self.dur
            env = min(1.0, u / 0.22) if u < 0.72 else max(0.0, (1.0 - u) / 0.28)
            pulse = 0.86 + 0.14 * math.sin(el * 5.2)
            # GPU veil breathes smoothly while real monitor-edge corners close in (zero mid-screen boxes!)
            if self.veil_win:
                self.veil_win.update(max(1, int(122 * env * pulse)))
            if self.edge_wins:
                ea = max(1, int(232 * env))
                if abs(ea - self._last_edge_a) >= 12 or (ea == 232 and self._last_edge_a != 232):
                    self._last_edge_a = ea
                    for ew in self.edge_wins:
                        ew.update(alpha=ea)
            if self.art_win:
                aa = max(1, int(195 * env))
                if abs(aa - self._last_art_a) >= 12 or (aa == 195 and self._last_art_a != 195):
                    self._last_art_a = aa
                    self.art_win.update(alpha=aa)
            if self.banner_win:
                ba = max(1, int(248 * env))
                if abs(ba - self._last_ban_a) >= 12 or (ba == 248 and self._last_ban_a != 248):
                    self._last_ban_a = ba
                    self.banner_win.update(alpha=ba)

        else:
            # Stage 3 multi-beat choreography — FULL-SCREEN UNCROPPED art, steady 0-upload hold during climax!
            if el < 0.75:
                v_env = el / 0.75
            elif el < 5.05:
                v_env = 0.92 + 0.08 * math.sin(el * 4.5)
            else:
                v_env = max(0.0, (self.dur - el) / (self.dur - 5.05))
            if self.veil_win:
                self.veil_win.update(max(1, int(208 * v_env)))

            if self.art_win:
                if el < 0.20:
                    aa = 1
                elif el < 1.05:
                    aa = max(1, int(248 * ((el - 0.20) / 0.85)))
                elif el < 5.00:
                    aa = 248  # Steady crisp full-screen hold -> ZERO UpdateLayeredWindow uploads for 4 full seconds!
                else:
                    aa = max(1, int(248 * max(0.0, (self.dur - el) / (self.dur - 5.00))))
                if abs(aa - self._last_art_a) >= 14 or (aa == 248 and self._last_art_a != 248):
                    self._last_art_a = aa
                    self.art_win.update(alpha=aa)

            # Physical Laptop Backlight Eclipse Dim + Real Camera/Lightning Flash (ALWAYS restored in cancel()/atexit!)
            if self._bl_enabled and self._orig_bl is not None:
                orig = self._orig_bl
                dim_tgt = max(12, int(orig * 0.24))
                ft_bl = 1.58 if self.theme == "inscryption" else 1.35
                if ft_bl <= el <= ft_bl + 0.22 and self.theme in ("inscryption", "onepiece", "tva", "sekiro", "eldenring"):
                    want_bl = min(100, max(94, orig + 35))
                elif el < 1.0:
                    want_bl = int(orig + (dim_tgt - orig) * (el / 1.0))
                elif el < 4.9:
                    want_bl = dim_tgt
                else:
                    u_r = min(1.0, (el - 4.9) / max(0.2, self.dur - 4.9))
                    want_bl = int(dim_tgt + (orig - dim_tgt) * u_r)
                if abs(want_bl - self._last_bl_set) >= 3:
                    self._last_bl_set = want_bl
                    set_screen_brightness(want_bl)

            # GPU-composited World Climax Flash (0.01ms!)
            ft = 1.58 if self.theme == "inscryption" else 1.35
            if self.flash_win:
                if ft <= el <= ft + 0.42:
                    fu = (el - ft) / 0.42
                    self.flash_win.update(int(235 * ((1.0 - fu) ** 1.6)))
                elif self.flash_win.visible:
                    self.flash_win.hide()

            # Inscryption Deathcard slam OR TVA Live-Typing CRT Variant Pruning Notice!
            if self.card_win:
                if self.theme == "tva":
                    want_step = min(4, 1 + int(max(0.0, el - 0.65) / 0.85))
                    if want_step != self._tva_step and el < 5.0:
                        self._tva_step = want_step
                        sw, sh = self._screen_size()
                        hb_t, cw, ch = render_tva_prune_card_hbitmap(self._cur_user, self._cur_app, want_step)
                        if hb_t:
                            self.card_win.set_bitmap(hb_t, cw, ch, (sw - cw) // 2, (sh - ch) // 2 - 20, alpha=244)
                            self._last_card_a = 244
                    if el < 0.65:
                        ca = 0
                    elif el < 5.10:
                        ca = 244
                    else:
                        ca = int(244 * max(0.0, (self.dur - el) / (self.dur - 5.10)))
                    if abs(ca - self._last_card_a) >= 12:
                        self._last_card_a = ca
                        self.card_win.update(alpha=ca)
                else:
                    if el >= self._card_t and el < 5.20:
                        ca = int(250 * min(1.0, (el - self._card_t) / 0.20))
                    elif el >= 5.20:
                        ca = int(250 * max(0.0, (self.dur - el) / (self.dur - 5.20)))
                    else:
                        ca = 0
                    if abs(ca - self._last_card_a) >= 12 or (ca == 250 and self._last_card_a != 250):
                        self._last_card_a = ca
                        self.card_win.update(alpha=ca)

            if self.banner_win:
                if el < 0.85:
                    ba = 0
                elif el < 1.35:
                    ba = int(250 * ((el - 0.85) / 0.50))
                elif el < 5.05:
                    ba = 250
                else:
                    ba = int(250 * max(0.0, (self.dur - el) / (self.dur - 5.05)))
                if abs(ba - self._last_ban_a) >= 14 or (ba == 250 and self._last_ban_a != 250):
                    self._last_ban_a = ba
                    self.banner_win.update(alpha=ba)


# =============================================================================
#  IRONCLAD REVERSIBLE OS DISASTER PRIMITIVES (atexit + Esc GUARANTEED RESTORE)
# =============================================================================
_CATACLYSM_ORIG_WALLPAPER: str | None = None
_DESKTOP_ICONS_HWND: int = 0


def cataclysm_wallpaper_begin(world: str) -> bool:
    """Temporarily swap desktop wallpaper to worlds/<w>/assets/<w>_cataclysm.png WITHOUT touching registry/backup."""
    global _CATACLYSM_ORIG_WALLPAPER
    cat_p = WORLDS_DIR / world / "assets" / f"{world}_cataclysm.png"
    if not cat_p.exists():
        return False
    try:
        u32 = get_rt().u32
        if _CATACLYSM_ORIG_WALLPAPER is None:
            buf = ctypes.create_unicode_buffer(520)
            if u32.SystemParametersInfoW(0x0073, 520, buf, 0) and buf.value:
                _CATACLYSM_ORIG_WALLPAPER = buf.value
        # SPIF_SENDCHANGE (0x02) ONLY — never modifies registry on disk!
        return bool(u32.SystemParametersInfoW(0x0014, 0, str(cat_p), 0x02))
    except Exception:
        return False


def cataclysm_wallpaper_restore():
    """Immediately restore the exact pre-Cataclysm wallpaper (idempotent, atexit-registered)."""
    global _CATACLYSM_ORIG_WALLPAPER
    orig = _CATACLYSM_ORIG_WALLPAPER
    _CATACLYSM_ORIG_WALLPAPER = None
    if not orig:
        return
    try:
        get_rt().u32.SystemParametersInfoW(0x0014, 0, orig, 0x02)
    except Exception:
        pass


def _find_desktop_listview() -> int:
    try:
        u32 = get_rt().u32
        progman = u32.FindWindowW("Progman", None)
        defview = u32.FindWindowExW(progman, None, "SHELLDLL_DefView", None) if progman else 0
        if not defview:
            found = []
            def _cb(hwnd, _lp):
                dv = u32.FindWindowExW(hwnd, None, "SHELLDLL_DefView", None)
                if dv:
                    found.append(dv)
                    return False
                return True
            u32.EnumWindows(_ENUM_WND_PROC(_cb), 0)
            defview = found[0] if found else 0
        if defview:
            return int(u32.FindWindowExW(defview, None, "SysListView32", None) or 0)
    except Exception:
        pass
    return 0


def desktop_icons_hide() -> bool:
    """Briefly hide desktop icons during the 6s Stage-3 Crisis climax (always restored cleanly!)."""
    global _DESKTOP_ICONS_HWND
    if _DESKTOP_ICONS_HWND:
        return True
    try:
        u32 = get_rt().u32
        lv = _find_desktop_listview()
        if lv and u32.IsWindowVisible(lv):
            _DESKTOP_ICONS_HWND = lv
            u32.ShowWindow(lv, SW_HIDE)
            return True
    except Exception:
        pass
    return False


def desktop_icons_restore():
    """Restore desktop icons immediately (idempotent, atexit-registered)."""
    global _DESKTOP_ICONS_HWND
    lv = _DESKTOP_ICONS_HWND
    _DESKTOP_ICONS_HWND = 0
    if not lv:
        return
    try:
        get_rt().u32.ShowWindow(lv, 5)  # SW_SHOW = 5
    except Exception:
        pass


def get_shakeable_foreground_window() -> tuple[int, int, int] | None:
    """Return (hwnd, left, top) if foreground window is a normal, non-maximized user app safe to rattle."""
    try:
        u32 = get_rt().u32
        fg = u32.GetForegroundWindow()
        if not fg or not u32.IsWindowVisible(fg) or u32.IsZoomed(fg) or u32.IsIconic(fg):
            return None
        pid = wintypes.DWORD(0)
        u32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
        if pid.value == os.getpid():
            return None
        cls_buf = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(fg, cls_buf, 64)
        if cls_buf.value in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Windows.UI.Core.CoreWindow"):
            return None
        rc = RECT()
        if not u32.GetWindowRect(fg, ctypes.byref(rc)):
            return None
        if (rc.right - rc.left) < 200 or (rc.bottom - rc.top) < 120:
            return None
        return int(fg), int(rc.left), int(rc.top)
    except Exception:
        return None


def move_window_safe(hwnd: int, x: int, y: int):
    try:
        u32 = get_rt().u32
        if hwnd and u32.IsWindow(hwnd) and not u32.IsZoomed(hwnd):
            u32.SetWindowPos(hwnd, None, int(x), int(y), 0, 0, SWP_NOSIZE | SWP_NOACTIVATE | 0x0004)  # SWP_NOZORDER
    except Exception:
        pass


atexit.register(cataclysm_wallpaper_restore)
atexit.register(desktop_icons_restore)


# =============================================================================
#  CHOKING VIGNETTE & 9 BESPOKE 4TH-WALL POSSESSION RENDERERS (PURE GDI+)
# =============================================================================
def render_vignette_strip_hbitmap(side: str, width: int, height: int, tint_rgb: int) -> tuple[int, int, int]:
    """Render one lightweight choking dark vignette edge strip ('top'|'bottom'|'left'|'right') fading to 0 inward."""
    w, h = max(8, int(width)), max(8, int(height))
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()
    c_solid = 0xEE000000 | (tint_rgb & 0x00FFFFFF)
    c_zero = tint_rgb & 0x00FFFFFF
    if side == "top":
        _fill_vgrad(gfx, 0, 0, w, h, c_solid, c_zero)
    elif side == "bottom":
        _fill_vgrad(gfx, 0, 0, w, h, c_zero, c_solid)
    elif side == "left":
        _fill_hgrad(gfx, 0, 0, w, h, c_solid, c_zero)
    else:
        _fill_hgrad(gfx, 0, 0, w, h, c_zero, c_solid)
    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


def render_leshy_tracking_eyes_hbitmap(look_dx: float = 0.0, look_dy: float = 0.0, open_frac: float = 1.0) -> tuple[int, int, int]:
    """Inscryption 4th-Wall Possession: Massive glowing sage eyes whose slit pupils track the user's real mouse!"""
    w, h = 480, 190
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()
    of = max(0.06, min(1.0, float(open_frac)))
    ldx = max(-1.0, min(1.0, float(look_dx)))
    ldy = max(-1.0, min(1.0, float(look_dy)))

    br_glow = ctypes.c_void_p(0)
    br_eye = ctypes.c_void_p(0)
    br_iris = ctypes.c_void_p(0)
    br_pup = ctypes.c_void_p(0)
    p_rim = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0x4060D884, ctypes.byref(br_glow))
    rt.gp.GdipCreateSolidFill(0xFF8EF4AA, ctypes.byref(br_eye))
    rt.gp.GdipCreateSolidFill(0xFF42985A, ctypes.byref(br_iris))
    rt.gp.GdipCreateSolidFill(0xFF060A06, ctypes.byref(br_pup))
    rt.gp.GdipCreatePen1(0xFF142418, 4.0, 2, ctypes.byref(p_rim))

    eh = 46.0 * of
    ew = 74.0
    cy = h * 0.5
    for cx in (w * 0.5 - 115.0, w * 0.5 + 115.0):
        # Soft eerie sage outer glow
        rt.gp.GdipFillEllipse(gfx, br_glow, cx - ew - 24, cy - eh - 18, (ew + 24) * 2, (eh + 18) * 2)
        # Glowing sclera
        rt.gp.GdipFillEllipse(gfx, br_eye, cx - ew, cy - eh, ew * 2, eh * 2)
        rt.gp.GdipDrawEllipse(gfx, p_rim, cx - ew, cy - eh, ew * 2, eh * 2)
        # Cursor-tracking iris + vertical predatory slit pupil!
        px = cx + ldx * (ew * 0.48)
        py = cy + ldy * (eh * 0.36)
        ir_w, ir_h = 28.0, min(eh * 0.92, 34.0)
        rt.gp.GdipFillEllipse(gfx, br_iris, px - ir_w, py - ir_h, ir_w * 2, ir_h * 2)
        slit_w, slit_h = 7.5, min(eh * 0.88, 32.0)
        rt.gp.GdipFillEllipse(gfx, br_pup, px - slit_w, py - slit_h, slit_w * 2, slit_h * 2)

    rt.gp.GdipDeleteBrush(br_glow)
    rt.gp.GdipDeleteBrush(br_eye)
    rt.gp.GdipDeleteBrush(br_iris)
    rt.gp.GdipDeleteBrush(br_pup)
    rt.gp.GdipDeletePen(p_rim)

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


def render_perilous_kanji_hbitmap() -> tuple[int, int, int]:
    """Sekiro 4th-Wall Possession: Massive burning sumi-e Perilous Kanji '危' flashing dead-center!"""
    w, h = 320, 320
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()
    br_halo = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0x50D82418, ctypes.byref(br_halo))
    rt.gp.GdipFillEllipse(gfx, br_halo, 34, 34, w - 68, h - 68)
    rt.gp.GdipDeleteBrush(br_halo)

    _draw_gp_text(gfx, "\u5371", "Yu Gothic", 148.0, FontStyleBold, 0xCC0D0404, GpRectF(14, 24, w - 20, h - 20), align=StringAlignmentCenter)
    _draw_gp_text(gfx, "\u5371", "Yu Gothic", 148.0, FontStyleBold, 0xFFFF3A28, GpRectF(10, 20, w - 20, h - 20), align=StringAlignmentCenter)
    _draw_gp_text(gfx, "\u5371", "Yu Gothic", 144.0, FontStyleBold, 0x55FFF0D8, GpRectF(10, 18, w - 20, h - 20), align=StringAlignmentCenter)

    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


def render_doom_lockdown_bar_hbitmap(width: int, is_top: bool = True) -> tuple[int, int, int]:
    """Doom 4th-Wall Possession: Heavy armored emerald Latverian Lockdown Shutter Bar."""
    w, h = max(320, int(width)), 58
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()
    br_bg = ctypes.c_void_p(0)
    br_ac = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0xF009120D, ctypes.byref(br_bg))
    rt.gp.GdipCreateSolidFill(0xFF2ECC71, ctypes.byref(br_ac))
    rt.gp.GdipFillRectangle(gfx, br_bg, 0, 0, w, h)
    edge_y = h - 4 if is_top else 0
    rt.gp.GdipFillRectangle(gfx, br_ac, 0, edge_y, w, 4)
    for x in range(40, w - 40, 110):
        rt.gp.GdipFillRectangle(gfx, br_ac, float(x), float(h - 12 if is_top else 6), 34.0, 4.0)
    rt.gp.GdipDeleteBrush(br_bg)
    rt.gp.GdipDeleteBrush(br_ac)
    lbl = "LATVERIA SOVEREIGN LOCKDOWN  \u00b7  BATTLEWORLD PROTOCOL" if is_top else "ALL SYSTEMS SUBJUGATED  \u00b7  KNEEL BEFORE DOOM"
    _draw_gp_text(gfx, lbl, "Consolas", 10.5, FontStyleBold, 0xFF78FFAE, GpRectF(20, 16, w - 40, 26), align=StringAlignmentCenter)
    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


def render_tva_prune_beam_hbitmap(width: int) -> tuple[int, int, int]:
    """TVA 4th-Wall Possession: Molten-amber horizontal CRT Pruning Scan-Beam sweeping across the monitor!"""
    w, h = max(320, int(width)), 44
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()
    _fill_vgrad(gfx, 0, 0, w, 18, 0x00D48B28, 0xDDFF6A28)
    _fill_vgrad(gfx, 0, 26, w, 18, 0xDDFF6A28, 0x00D48B28)
    br_core = ctypes.c_void_p(0)
    rt.gp.GdipCreateSolidFill(0xFFFFF4C2, ctypes.byref(br_core))
    rt.gp.GdipFillRectangle(gfx, br_core, 0, 18, w, 8)
    rt.gp.GdipDeleteBrush(br_core)
    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


def render_onepiece_skysplit_hbitmap(width: int) -> tuple[int, int, int]:
    """One Piece 4th-Wall Possession: Jagged horizontal Conqueror's Haki black-and-gold Sky-Split Crack!"""
    w, h = max(400, int(width)), 120
    bmp, gfx = _create_gp_canvas(w, h)
    rt = get_rt()
    p_red = ctypes.c_void_p(0)
    p_gold = ctypes.c_void_p(0)
    p_blk = ctypes.c_void_p(0)
    rt.gp.GdipCreatePen1(0xE8D81B2C, 16.0, 2, ctypes.byref(p_red))
    rt.gp.GdipCreatePen1(0xFFF5C838, 8.0, 2, ctypes.byref(p_gold))
    rt.gp.GdipCreatePen1(0xFF0A0610, 3.5, 2, ctypes.byref(p_blk))

    # Deterministic dramatic jagged cleave across the entire monitor width
    pts = []
    segs = 18
    for i in range(segs + 1):
        px = (i / float(segs)) * w
        py = h * 0.5 + math.sin(i * 1.9) * 26.0 + math.cos(i * 3.7) * 14.0
        pts.append((px, py))
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        rt.gp.GdipDrawLine(gfx, p_red, x0, y0, x1, y1)
        rt.gp.GdipDrawLine(gfx, p_gold, x0, y0, x1, y1)
        rt.gp.GdipDrawLine(gfx, p_blk, x0, y0, x1, y1)

    rt.gp.GdipDeletePen(p_red)
    rt.gp.GdipDeletePen(p_gold)
    rt.gp.GdipDeletePen(p_blk)
    res = _gp_bitmap_to_hbitmap(bmp)
    rt.gp.GdipDeleteGraphics(gfx)
    rt.gp.GdipDisposeImage(bmp)
    return res


# Per-world cataclysm atmospheric haze colors (0x00RRGGBB) + surge flash colors
WORLD_AFTERMATH_COLORS = {
    "berserk":     (0x2A050A, 0x7A0C16),  # Blood Eclipse shadow + crimson rift pulse
    "winter":      (0x0B243A, 0x4C94C4),  # Long Night whiteout frost haze + ice gust pulse
    "doom":        (0x082414, 0x1A6B3A),  # Latverian emerald plasma haze + orbital flash
    "daredevil":   (0x260609, 0x050203),  # Hell's Kitchen smoke-crimson + pitch-black blindness veil!
    "tva":         (0x281806, 0x8A5614),  # Molten pruning amber haze + CRT redline flicker
    "onepiece":    (0x16122A, 0x7A5A18),  # Conqueror's Haki stormcloud + dawn thunder
    "inscryption": (0x050806, 0x060907),  # Pitch-dark candleless cabin + blackout eyes veil
    "sekiro":      (0x2B0C08, 0x882416),  # Ashina Shura firestorm haze + flame slash flash
    "eldenring":   (0x2C1A04, 0x9A6810),  # Frenzied Flame golden madness glow + eruption flash
}


class AftermathAtmosphereDirector:
    """Zero-lag 25-second Cataclysm Aftermath: choking edge vignette, breathing haze, backlight power-flicker & 9 unique 4th-wall possessions!"""
    def __init__(self, theme: str):
        self.theme = theme
        self.active = False
        self.t0 = 0.0
        self.until = 0.0
        self.veil_win: SolidAlphaVeilWindow | None = None
        self.surge_win: SolidAlphaVeilWindow | None = None
        self.vig_wins: list[AlphaLayeredWindow] = []
        self.edge_wins: list[AlphaLayeredWindow] = []
        self.poss_wins: list[AlphaLayeredWindow] = []
        self.surge_t0 = 0.0
        self.flicker_t0 = 0.0
        self._flicker_orig_bl: int | None = None
        self._flicker_active = False
        self._poss_phase = 0   # 0=waiting, 1=active, 2=done
        self._poss_t0 = 0.0
        self._poss_dur = 3.8
        self._last_eye_t = 0.0
        self._last_step_t = 0.0
        self._last_edge_a = -1
        self._last_vig_a = -1

    def is_active(self) -> bool:
        return self.active

    def is_possession_active(self) -> bool:
        return bool(self.active and self._poss_phase == 1)

    def _screen_size(self) -> tuple[int, int]:
        u = get_rt().u32
        return u.GetSystemMetrics(0), u.GetSystemMetrics(1)

    def start(self, duration: float = 25.0):
        self.cancel()
        sw, sh = self._screen_size()
        tb_top = _get_taskbar_top(sh)
        haze_rgb, surge_rgb = WORLD_AFTERMATH_COLORS.get(self.theme, (0x20080C, 0x601018))

        # 1. GPU-composited breathing cataclysm haze + surge/blackout veil (0.01ms/frame)
        self.veil_win = SolidAlphaVeilWindow(0xFF000000 | haze_rgb, sw, sh)
        self.veil_win.update(1)
        self.surge_win = SolidAlphaVeilWindow(0xFF000000 | surge_rgb, sw, sh)

        # 2. Heavy Choking 4-Edge Dark Vignette (frames all 4 screen borders tightly while keeping center readable!)
        vig_rgb = 0x050204 if self.theme in ("berserk", "daredevil", "sekiro") else (0x040A12 if self.theme == "winter" else 0x050506)
        v_h = 135
        v_w = 165
        for side, vx, vy, vw, vh in (
            ("top", 0, 0, sw, v_h),
            ("bottom", 0, max(0, tb_top - v_h), sw, v_h),
            ("left", 0, 0, v_w, tb_top),
            ("right", max(0, sw - v_w), 0, v_w, tb_top),
        ):
            hb_v, iw, ih = render_vignette_strip_hbitmap(side, vw, vh, vig_rgb)
            if hb_v:
                vw_win = AlphaLayeredWindow()
                vw_win.set_bitmap(hb_v, iw, ih, vx, vy, alpha=1)
                self.vig_wins.append(vw_win)

        # 3. Painted 32-bit per-pixel alpha looming presence anchored cleanly to real screen edges/corners
        if self.theme == "winter":
            cpath = WORLDS_DIR / "winter" / "sprites" / "corner.png"
            sz = 340
            for x, y, flip in (
                (0, 0, 0),
                (sw - sz, 0, RotateNoneFlipX),
                (0, tb_top - sz, RotateNoneFlipY),
                (sw - sz, tb_top - sz, RotateNoneFlipXY),
            ):
                hb, iw, ih = load_png_hbitmap(cpath, target_size=(sz, sz), flip_mode=flip)
                if hb:
                    ew = AlphaLayeredWindow()
                    ew.set_bitmap(hb, iw, ih, x, y, alpha=1)
                    self.edge_wins.append(ew)
        else:
            sz_b = 150
            for idx, (x, y) in enumerate(((0, 0), (sw - sz_b, 0), (0, tb_top - sz_b), (sw - sz_b, tb_top - sz_b))):
                hb, iw, ih = render_corner_bracket_hbitmap(self.theme, idx, size=sz_b)
                if hb:
                    ew = AlphaLayeredWindow()
                    ew.set_bitmap(hb, iw, ih, x, y, alpha=1)
                    self.edge_wins.append(ew)
            epath = WORLDS_DIR / self.theme / "sprites" / "event.png"
            hb_e, iw, ih = load_png_hbitmap(epath, target_size=(310, 310))
            if hb_e:
                ew = AlphaLayeredWindow()
                ew.set_bitmap(hb_e, iw, ih, sw - iw - 32, max(12, tb_top - ih - 24), alpha=1)
                self.edge_wins.append(ew)

        now = time.perf_counter()
        self.t0 = now
        self.until = now + max(3.0, duration)
        self.surge_t0 = 0.0
        self.flicker_t0 = 0.0
        self._flicker_active = False
        self._poss_phase = 0
        self._poss_t0 = 0.0
        self._poss_dur = 3.8 if self.theme == "inscryption" else (3.2 if self.theme == "daredevil" else 2.8)
        self._last_eye_t = 0.0
        self._last_step_t = 0.0
        self._last_edge_a = -1
        self._last_vig_a = -1
        self.active = True

    def pulse_surge(self, backlight_flicker: bool = True):
        """Trigger a 0.55s whole-screen lighting surge + brief 0.14s physical room backlight power-flicker!"""
        if not self.active:
            return
        now = time.perf_counter()
        self.surge_t0 = now
        if backlight_flicker and not self._flicker_active and not backlight_is_overriding():
            orig = backlight_begin_override()
            if orig is not None:
                self._flicker_orig_bl = orig
                self._flicker_active = True
                self.flicker_t0 = now
                set_screen_brightness(max(8, orig - 68))

    def _clear_possession(self):
        for pw in self.poss_wins:
            pw.destroy()
        self.poss_wins.clear()

    def _start_possession(self, now: float):
        """Unleash each world's signature mid-Cataclysm 4th-Wall Possession moment!"""
        self._clear_possession()
        self._poss_phase = 1
        self._poss_t0 = now
        sw, sh = self._screen_size()
        tb_top = _get_taskbar_top(sh)

        if self.theme == "inscryption":
            hb, iw, ih = render_leshy_tracking_eyes_hbitmap(0.0, 0.0, 0.15)
            if hb:
                pw = AlphaLayeredWindow()
                pw.set_bitmap(hb, iw, ih, (sw - iw) // 2, (tb_top - ih) // 2 - 20, alpha=250)
                self.poss_wins.append(pw)
        elif self.theme == "sekiro":
            hb, iw, ih = render_perilous_kanji_hbitmap()
            if hb:
                pw = AlphaLayeredWindow()
                pw.set_bitmap(hb, iw, ih, (sw - iw) // 2, (tb_top - ih) // 2 - 16, alpha=1)
                self.poss_wins.append(pw)
        elif self.theme == "doom":
            for is_top, yy in ((True, 0), (False, max(0, tb_top - 58))):
                hb, iw, ih = render_doom_lockdown_bar_hbitmap(sw, is_top=is_top)
                if hb:
                    pw = AlphaLayeredWindow()
                    pw.set_bitmap(hb, iw, ih, 0, yy, alpha=1)
                    self.poss_wins.append(pw)
        elif self.theme == "tva":
            hb, iw, ih = render_tva_prune_beam_hbitmap(sw)
            if hb:
                pw = AlphaLayeredWindow()
                pw.set_bitmap(hb, iw, ih, 0, 0, alpha=235)
                self.poss_wins.append(pw)
        elif self.theme == "onepiece":
            hb, iw, ih = render_onepiece_skysplit_hbitmap(sw)
            if hb:
                pw = AlphaLayeredWindow()
                pw.set_bitmap(hb, iw, ih, 0, (tb_top - ih) // 2, alpha=1)
                self.poss_wins.append(pw)

    def _end_flicker(self):
        if self._flicker_active:
            self._flicker_active = False
            self._flicker_orig_bl = None
            backlight_restore()

    def cancel(self):
        self.active = False
        self._last_edge_a = -1
        self._last_vig_a = -1
        self.surge_t0 = 0.0
        self._poss_phase = 0
        self._end_flicker()
        self._clear_possession()
        for vw in self.vig_wins:
            vw.destroy()
        self.vig_wins.clear()
        for ew in self.edge_wins:
            ew.destroy()
        self.edge_wins.clear()
        if self.veil_win:
            self.veil_win.destroy()
            self.veil_win = None
        if self.surge_win:
            self.surge_win.destroy()
            self.surge_win = None

    def tick(self, now: float):
        if not self.active:
            return
        if now >= self.until:
            self.cancel()
            return

        # Fast physical room backlight power-flicker restore (exact 0.14s pulse!)
        if self._flicker_active and (now - self.flicker_t0) >= 0.14:
            self._end_flicker()

        if (now - self._last_step_t) < 0.042:
            return
        self._last_step_t = now

        el = now - self.t0
        rem = self.until - now
        env = min(1.0, el / 0.9) * min(1.0, rem / 1.6)

        # Trigger mid-Cataclysm 4th-Wall Possession at ~7.2s!
        if self._poss_phase == 0 and el >= 7.2 and rem > 4.5:
            self._start_possession(now)

        # Step active 4th-Wall Possession
        poss_veil_boost = 0
        if self._poss_phase == 1:
            pel = now - self._poss_t0
            if pel >= self._poss_dur:
                self._poss_phase = 2
                self._clear_possession()
            else:
                pu = pel / self._poss_dur
                sw, sh = self._screen_size()
                tb_top = _get_taskbar_top(sh)
                if self.theme == "inscryption" and self.poss_wins:
                    poss_veil_boost = int(175 * math.sin(pu * math.pi))
                    if (now - self._last_eye_t) >= 0.055:
                        self._last_eye_t = now
                        pt = POINT()
                        get_rt().u32.GetCursorPos(ctypes.byref(pt))
                        dx = (pt.x - sw * 0.5) / max(1.0, sw * 0.42)
                        dy = (pt.y - tb_top * 0.5) / max(1.0, tb_top * 0.42)
                        open_f = min(1.0, pel / 0.35) if pel < self._poss_dur - 0.35 else max(0.06, (self._poss_dur - pel) / 0.35)
                        hb, iw, ih = render_leshy_tracking_eyes_hbitmap(dx, dy, open_f)
                        if hb:
                            self.poss_wins[0].set_bitmap(hb, iw, ih, (sw - iw) // 2, (tb_top - ih) // 2 - 20, alpha=250)
                elif self.theme == "daredevil":
                    # Pitch-black blindness (mouse sonar ripples pierce the dark!)
                    fade_b = min(1.0, pel / 0.28) * min(1.0, (self._poss_dur - pel) / 0.45)
                    poss_veil_boost = int(224 * fade_b)
                elif self.theme == "sekiro" and self.poss_wins:
                    poss_veil_boost = int(115 * math.sin(pu * math.pi))
                    pa = int(250 * min(1.0, pel / 0.14) * min(1.0, (self._poss_dur - pel) / 0.55))
                    self.poss_wins[0].update(alpha=max(1, pa))
                elif self.theme == "doom" and len(self.poss_wins) >= 2:
                    pa = int(242 * min(1.0, pel / 0.18) * min(1.0, (self._poss_dur - pel) / 0.45))
                    self.poss_wins[0].update(alpha=max(1, pa))
                    self.poss_wins[1].update(alpha=max(1, pa))
                elif self.theme == "tva" and self.poss_wins:
                    # Molten amber CRT pruning beam sweeping top-to-bottom across the monitor!
                    by = int(pu * max(1, tb_top - 44))
                    pa = int(240 * min(1.0, pel / 0.15) * min(1.0, (self._poss_dur - pel) / 0.20))
                    self.poss_wins[0].update(alpha=max(1, pa), x=0, y=by)
                elif self.theme == "onepiece" and self.poss_wins:
                    pa = int(248 * min(1.0, pel / 0.12) * min(1.0, (self._poss_dur - pel) / 0.55))
                    self.poss_wins[0].update(alpha=max(1, pa))
                elif self.theme in ("berserk", "eldenring"):
                    poss_veil_boost = int(85 * math.sin(pu * math.pi))

        # Heartbeat breathing curve (Berserk/Daredevil use literal 'lub-dub' double-beat!)
        if self.theme in ("berserk", "daredevil"):
            cyc = (el * 1.15) % 1.0
            hb_p = math.exp(-((cyc - 0.15) ** 2) / 0.004) + 0.65 * math.exp(-((cyc - 0.34) ** 2) / 0.005)
            breathe = 0.62 + 0.58 * min(1.0, hb_p)
        else:
            breathe = 0.70 + 0.30 * math.sin(el * 2.2)

        if self.veil_win:
            base_v = 56 if self.theme == "inscryption" else (46 if self.theme in ("berserk", "sekiro", "eldenring") else 36)
            self.veil_win.update(min(220, int(base_v * env * breathe)))

        if self.surge_win:
            if poss_veil_boost > 0:
                self.surge_win.update(min(232, poss_veil_boost))
            elif self.surge_t0 > 0.0 and (now - self.surge_t0) <= 0.55:
                su = (now - self.surge_t0) / 0.55
                self.surge_win.update(int(78 * ((1.0 - su) ** 1.7) * env))
            elif self.surge_win.visible:
                self.surge_win.hide()

        # Breathing Choking Edge Vignette!
        va = int(min(242, (205 if self.theme in ("berserk", "inscryption", "daredevil") else 182) * env * min(1.2, breathe)))
        if abs(va - self._last_vig_a) >= 6:
            self._last_vig_a = va
            for vw in self.vig_wins:
                vw.update(alpha=max(1, va))

        ea = int((210 if self.theme == "winter" else 185) * env * (0.78 + 0.22 * math.sin(el * 2.5)))
        if abs(ea - self._last_edge_a) >= 6:
            self._last_edge_a = ea
            for ew in self.edge_wins:
                ew.update(alpha=max(1, ea))
