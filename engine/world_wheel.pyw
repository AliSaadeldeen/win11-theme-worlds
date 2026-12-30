r"""
Win11 Theme Worlds - Instant 9-World Radial Quick-Switch Wheel (world_wheel.pyw)
--------------------------------------------------------------------------------
Summoned via Ctrl+Alt+W or System Tray -> opens a sleek circular 9-world medallion
wheel in the center of your screen (pure-stdlib Tkinter, ZERO Pillow required!).
Hover any orb to preview its world; click (or press 1-9) to seamlessly switch your
entire desktop + portal + active VFX! Press Esc or click outside to cancel (0 MB RAM).

Usage:
  pythonw.exe engine\world_wheel.pyw [--active berserk] [--relaunch-vfx] [--relaunch-ambient]
"""

import ctypes
from ctypes import wintypes
import math
from pathlib import Path
import subprocess
import sys
import tkinter as tk
import winsound

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"
ACTIVE_THEME_FILE = ENGINE_DIR / "active_theme.txt"
CHROMA = "#FF00FE"

WORLDS = [
    ("berserk",     "Berserk",     "Eclipse & Brand",        "#E62234"),
    ("winter",      "Winter",      "Glacier & Frost",        "#4EE0E8"),
    ("doom",        "Doom",        "Latveria Arcane",        "#2ECC71"),
    ("daredevil",   "Daredevil",   "Noir Radar Sense",       "#FF5A5F"),
    ("tva",         "TVA",         "Sacred Timeline",        "#F4C95D"),
    ("onepiece",    "One Piece",   "Gear 5 Nika Dawn",       "#F5B700"),
    ("inscryption", "Inscryption", "Leshy's Cabin",          "#6B9E78"),
    ("sekiro",      "Sekiro",      "Ashina Ink & Sakura",    "#E89BAE"),
    ("eldenring",   "Elden Ring",  "Siofra Starlight",       "#7FD8BE"),
]


def get_py(windowless: bool = False) -> str:
    p = Path(sys.executable)
    t = p.with_name("pythonw.exe" if windowless else "python.exe")
    return str(t if t.exists() else p)


def switch_world_detached(world: str, relaunch_vfx: bool = True, relaunch_ambient: bool = False):
    """Launch a clean detached silent switch + portal + optional VFX relaunch."""
    pyw = get_py(windowless=True)
    args = [pyw, str(ENGINE_DIR / "switch_world_silent.pyw"), "--world", world, "--portal"]
    if relaunch_vfx:
        args.append("--vfx")
    if relaunch_ambient:
        args.append("--ambient")
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(args, cwd=str(ROOT_DIR), creationflags=flags)


class WorldRadialWheel:
    def __init__(self, active_world: str, relaunch_vfx: bool, relaunch_ambient: bool, self_test: bool = False):
        self.active_world = active_world
        self.relaunch_vfx = relaunch_vfx
        self.relaunch_ambient = relaunch_ambient
        self.self_test = self_test
        self.hovered = active_world
        self._closing = False
        self._chosen_world: str | None = None

        self.size = 460
        self.cx = self.cy = self.size // 2
        self.ring_r = 162

        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.configure(bg=CHROMA)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", CHROMA)

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{self.size}x{self.size}+{(sw - self.size) // 2}+{(sh - self.size) // 2}")

        self.canvas = tk.Canvas(self.root, width=self.size, height=self.size, bg=CHROMA, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)

        self.avatars: dict[str, tk.PhotoImage] = {}
        self.orb_rings: dict[str, int] = {}
        self.orb_centers: dict[str, tuple[float, float]] = {}

        self._draw_wheel()
        self._bind_events()

        if self.self_test:
            self.root.after(280, self._safe_close)
        else:
            self.root.after(10, lambda: self.root.focus_force())

    def _draw_wheel(self):
        c = self.canvas
        cx, cy = self.cx, self.cy

        # Subtle dark connecting orbit ring
        c.create_oval(cx - self.ring_r, cy - self.ring_r, cx + self.ring_r, cy + self.ring_r, outline="#262A38", width=2)

        # Center hub disc
        hub_r = 74
        self.hub_ring = c.create_oval(cx - hub_r, cy - hub_r, cx + hub_r, cy + hub_r, fill="#0E1016", outline="#A31621", width=3)
        self.hub_title = c.create_text(cx, cy - 14, text="", fill="#F2F0F5", font=("Segoe UI", 12, "bold"))
        self.hub_sub = c.create_text(cx, cy + 8, text="", fill="#A6A4B4", font=("Segoe UI", 8))
        c.create_text(cx, cy + 32, text="1-9 or Click · Esc", fill="#66687A", font=("Segoe UI", 7))

        # 9 World Medallion Orbs evenly placed around the ring
        n = len(WORLDS)
        for idx, (wid, name, _sub, accent) in enumerate(WORLDS):
            ang = -math.pi / 2.0 + (idx / float(n)) * math.tau
            ox = cx + math.cos(ang) * self.ring_r
            oy = cy + math.sin(ang) * self.ring_r
            self.orb_centers[wid] = (ox, oy)

            r_orb = 33
            tag = f"orb_{wid}"
            outline_col = accent if wid == self.active_world else "#2A2E3E"
            w_out = 3 if wid == self.active_world else 2
            ring_id = c.create_oval(ox - r_orb, oy - r_orb, ox + r_orb, oy + r_orb, fill="#12141C", outline=outline_col, width=w_out, tags=(tag,))
            self.orb_rings[wid] = ring_id

            av_path = WORLDS_DIR / wid / "assets" / "avatar_sm.png"
            if av_path.exists():
                try:
                    im = tk.PhotoImage(file=str(av_path))
                    self.avatars[wid] = im
                    c.create_image(ox, oy, image=im, tags=(tag,))
                except Exception:
                    c.create_text(ox, oy, text=str(idx + 1), fill=accent, font=("Segoe UI", 11, "bold"), tags=(tag,))
            else:
                c.create_text(ox, oy, text=str(idx + 1), fill=accent, font=("Segoe UI", 11, "bold"), tags=(tag,))

            # Crisp tiny shortcut number badge on outer edge
            bx = cx + math.cos(ang) * (self.ring_r + 44)
            by = cy + math.sin(ang) * (self.ring_r + 44)
            c.create_text(bx, by, text=f"{idx + 1}", fill="#8C8E9E", font=("Segoe UI", 8, "bold"), tags=(tag,))

            c.tag_bind(tag, "<Enter>", lambda _e, w=wid: self._set_hover(w))
            c.tag_bind(tag, "<Button-1>", lambda _e, w=wid: self._choose(w))

        self._set_hover(self.active_world)

    def _set_hover(self, wid: str):
        self.hovered = wid
        meta = {w[0]: w for w in WORLDS}
        _, name, sub, accent = meta.get(wid, WORLDS[0])
        self.canvas.itemconfigure(self.hub_ring, outline=accent)
        self.canvas.itemconfigure(self.hub_title, text=name.upper())
        self.canvas.itemconfigure(self.hub_sub, text=sub)
        for k, rid in self.orb_rings.items():
            if k == wid:
                self.canvas.itemconfigure(rid, outline=meta[k][3], width=4)
            elif k == self.active_world:
                self.canvas.itemconfigure(rid, outline=meta[k][3], width=2)
            else:
                self.canvas.itemconfigure(rid, outline="#2A2E3E", width=2)

    def _safe_close(self):
        """Re-entrancy-safe exit: unbinds events & lets Tcl finish unwinding before quitting."""
        if self._closing:
            return
        self._closing = True
        try:
            self.root.unbind("<FocusOut>")
            self.root.unbind("<Escape>")
            self.root.withdraw()
        except Exception:
            pass
        self.root.after(15, self.root.quit)

    def _choose(self, wid: str):
        if self._closing:
            return
        self._chosen_world = wid
        self._safe_close()

    def _bind_events(self):
        self.root.bind("<Escape>", lambda _e: self._safe_close())
        self.root.bind("<FocusOut>", lambda _e: self._safe_close())
        for idx, (wid, *_rest) in enumerate(WORLDS):
            self.root.bind(str(idx + 1), lambda _e, w=wid: self._choose(w))

    def run(self):
        self.root.mainloop()
        try:
            self.root.destroy()
        except Exception:
            pass
        if self._chosen_world and not self.self_test:
            switch_world_detached(self._chosen_world, self.relaunch_vfx, self.relaunch_ambient)


if __name__ == "__main__":
    active = "berserk"
    if "--active" in sys.argv:
        i = sys.argv.index("--active")
        if i + 1 < len(sys.argv):
            active = sys.argv[i + 1].lower()
    elif ACTIVE_THEME_FILE.exists():
        saved = ACTIVE_THEME_FILE.read_text(encoding="utf-8", errors="ignore").strip().lower()
        if any(w[0] == saved for w in WORLDS):
            active = saved

    WorldRadialWheel(
        active_world=active,
        relaunch_vfx="--relaunch-vfx" in sys.argv,
        relaunch_ambient="--relaunch-ambient" in sys.argv,
        self_test="--self-test" in sys.argv,
    ).run()
