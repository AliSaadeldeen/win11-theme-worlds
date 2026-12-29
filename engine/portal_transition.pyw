r"""
Cinematic 0.95-second World Portal Transition (portal_transition.pyw)
---------------------------------------------------------------------
Plays a sleek, click-through, world-specific portal flash + signature sound cue
when switching worlds, then exits immediately (0 MB RAM left behind).

Usage:
  pythonw.exe engine\portal_transition.pyw --theme berserk
"""

import ctypes
from ctypes import wintypes
import math
from pathlib import Path
import random
import sys
import time
import tkinter as tk
import winsound

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"

GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
CHROMA_KEY = "#FF00FE"

PAL = {
    "berserk":     ("#FF384B", "#A31621", "#FFD6DA"),
    "winter":      ("#FFFFFF", "#6ECBFF", "#3898D6"),
    "doom":        ("#A8FFD0", "#2ECC71", "#1F8A4C"),
    "daredevil":   ("#FF5A5F", "#C81D25", "#FFFFFF"),
    "tva":         ("#FAF0D7", "#F4C95D", "#D48B28"),
    "onepiece":    ("#FFFFFF", "#F5B700", "#9B5DE5"),
    "inscryption": ("#FFE0AD", "#E08E45", "#5C705E"),
}


def enable_dpi():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass


class PortalSplash:
    def __init__(self, theme: str, silent: bool = False):
        self.theme = theme if theme in PAL else "berserk"
        self.c1, self.c2, self.c3 = PAL[self.theme]
        u = ctypes.windll.user32
        u.GetParent.argtypes = [wintypes.HWND]
        u.GetParent.restype = wintypes.HWND
        u.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        u.GetWindowLongW.restype = ctypes.c_long
        u.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        u.SetWindowLongW.restype = ctypes.c_long

        self.w = u.GetSystemMetrics(0)
        self.h = max(100, u.GetSystemMetrics(1) - 1)
        self.cx, self.cy = self.w / 2.0, self.h / 2.0

        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.geometry(f"{self.w}x{self.h}+0+0")
        self.root.configure(bg=CHROMA_KEY)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", CHROMA_KEY)

        self.canvas = tk.Canvas(self.root, width=self.w, height=self.h, bg=CHROMA_KEY, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)

        self.root.update_idletasks()
        wid = wintypes.HWND(self.root.winfo_id())
        hwnd = u.GetParent(wid) or wid
        ex = u.GetWindowLongW(hwnd, GWL_EXSTYLE)
        u.SetWindowLongW(hwnd, GWL_EXSTYLE, ex | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)

        if not silent:
            wav = WORLDS_DIR / self.theme / "sounds" / "notify.wav"
            if wav.exists():
                try:
                    winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC)
                except Exception:
                    pass

        self.t0 = time.perf_counter()
        self.duration = 0.85
        self.root.after(16, self._frame)

    def _frame(self):
        elapsed = time.perf_counter() - self.t0
        if elapsed >= self.duration:
            self.root.destroy()
            return
        t = elapsed / self.duration
        ease = 1.0 - (1.0 - t) ** 3
        self.canvas.delete("all")
        cx, cy = self.cx, self.cy
        col = self.c1 if t < 0.45 else (self.c2 if t < 0.78 else self.c3)
        lw = max(1, int(5 * (1.0 - t * 0.75)))

        if self.theme == "tva":
            # Iconic Golden TVA Time Door splitting open vertically!
            dw = 18 + 260 * ease
            dh = 40 + 320 * ease
            self.canvas.create_rectangle(cx - dw, cy - dh, cx + dw, cy + dh, outline=col, width=lw)
            self.canvas.create_rectangle(cx - dw * 0.82, cy - dh * 0.88, cx + dw * 0.82, cy + dh * 0.88, outline=self.c3, width=max(1, lw - 1))
            self.canvas.create_line(0, cy, self.w, cy, fill=self.c2 if t < 0.6 else self.c3, width=max(1, lw - 1))

        elif self.theme == "berserk":
            # Eclipse Corona expanding + Brand of Sacrifice pulse
            r = 40 + 340 * ease
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=col, width=lw + 1)
            self.canvas.create_oval(cx - r * 0.86, cy - r * 0.86, cx + r * 0.86, cy + r * 0.86, outline=self.c2, width=max(1, lw - 1))
            s = 50 + 55 * ease
            self.canvas.create_line(cx, cy - s * 1.4, cx, cy + s * 1.4, fill=col, width=lw)
            self.canvas.create_polygon(cx, cy - s * 0.85, cx + s * 0.7, cy - s * 0.14, cx, cy + s * 0.35, cx - s * 0.7, cy - s * 0.14, outline=col, fill="", width=lw)
            self.canvas.create_polygon(cx, cy + s * 0.22, cx + s * 0.56, cy + s * 0.82, cx, cy + s * 1.38, cx - s * 0.56, cy + s * 0.82, outline=col, fill="", width=lw)

        elif self.theme == "winter":
            # Rotating 6-point Frost Iris expanding cleanly
            r = 35 + 340 * ease
            rot = t * 1.2
            pts = []
            for k in range(6):
                a = rot + k * (math.pi / 3.0)
                pts.extend((cx + math.cos(a) * r, cy + math.sin(a) * r))
                self.canvas.create_line(cx, cy, cx + math.cos(a) * r * 1.15, cy + math.sin(a) * r * 1.15, fill=self.c2, width=max(1, lw - 1))
            self.canvas.create_polygon(*pts, outline=col, fill="", width=lw)

        elif self.theme == "doom":
            # Counter-rotating double-octagonal Latverian emerald portal
            r1 = 40 + 320 * ease
            r2 = r1 * 0.72
            p1, p2 = [], []
            for k in range(8):
                a1 = t * 1.4 + k * (math.pi / 4.0)
                a2 = -t * 1.8 + k * (math.pi / 4.0)
                p1.extend((cx + math.cos(a1) * r1, cy + math.sin(a1) * r1))
                p2.extend((cx + math.cos(a2) * r2, cy + math.sin(a2) * r2))
            self.canvas.create_polygon(*p1, outline=col, fill="", width=lw)
            self.canvas.create_polygon(*p2, outline=self.c3, fill="", width=max(1, lw - 1))

        elif self.theme == "daredevil":
            # 4 staggered crimson Radar Sense sonar rings sweeping wide
            for k in range(4):
                tk_ = max(0.0, t - k * 0.12)
                if tk_ > 0:
                    rr = 20 + 520 * (1.0 - (1.0 - min(1.0, tk_ * 1.4)) ** 2)
                    self.canvas.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=col if k < 2 else self.c2, width=max(1, lw - (k // 2)))

        elif self.theme == "onepiece":
            # Gear 5 Nika Dawn golden ring + violet Haki lightning rays
            r = 30 + 360 * ease
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=self.c2, width=lw + 1)
            self.canvas.create_oval(cx - r * 0.75, cy - r * 0.75, cx + r * 0.75, cy + r * 0.75, outline=self.c3, width=max(1, lw - 1))
            for k in range(8):
                a = k * (math.pi / 4.0) + t * 0.6
                x1, y1 = cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55
                xm, ym = cx + math.cos(a + 0.08) * r * 0.85, cy + math.sin(a + 0.08) * r * 0.85
                x2, y2 = cx + math.cos(a) * r * 1.18, cy + math.sin(a) * r * 1.18
                self.canvas.create_line(x1, y1, xm, ym, x2, y2, fill=self.c1 if k % 2 == 0 else self.c3, width=max(1, lw - 1))

        else:
            # Inscryption: 3 carved bone cards fanning open from center + candle ring
            r = 30 + 260 * ease
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=col, width=max(1, lw - 1))
            spread = 150 * ease
            for offset in (-spread, 0, spread):
                self.canvas.create_rectangle(cx + offset - 42, cy - 62, cx + offset + 42, cy + 62, outline=self.c1, width=lw)

        self.root.after(16, self._frame)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    enable_dpi()
    theme = "berserk"
    if "--theme" in sys.argv:
        idx = sys.argv.index("--theme")
        if idx + 1 < len(sys.argv):
            theme = sys.argv[idx + 1].lower()
    silent = "--silent" in sys.argv
    PortalSplash(theme, silent=silent).run()
