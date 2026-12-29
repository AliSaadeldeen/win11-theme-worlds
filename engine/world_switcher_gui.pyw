r"""
Win11 Theme Worlds - Sleek Zero-Bloat Visual World Switcher GUI (world_switcher_gui.pyw)
----------------------------------------------------------------------------------------
Opens fast via Python stdlib Tkinter, shows live preview cards for all 7 worlds,
applies your chosen world cleanly, and exits automatically so 0 MB RAM stays behind.
"""

import os
from pathlib import Path
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"
ACTIVE_THEME_FILE = ENGINE_DIR / "active_theme.txt"

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except Exception:
    HAS_PIL = False

WORLDS = [
    ("berserk",     "Berserk World",     "Eclipse & Brand of Sacrifice",    "#A31621", "#141016", "Rising Crimson Embers & Ash"),
    ("winter",      "Winter World",      "Glacier & Hex Snow Crystal",      "#3898D6", "#0D1826", "Falling Snowflakes"),
    ("doom",        "Doom World",        "Latveria & Arcane Chevron",       "#1F8A4C", "#101914", "Latverian Emerald Arcane Motes"),
    ("daredevil",   "Daredevil World",   "Hell's Kitchen & Radar Sense",    "#C81D25", "#170F12", "Hell's Kitchen Night Rain"),
    ("tva",         "TVA World",         "Sacred Timeline & Pruning Baton", "#D48B28", "#1C1712", "Sacred Timeline Amber Ticks"),
    ("onepiece",    "One Piece World",   "Gear 5 Nika Dawn & Log Pose",     "#F5B700", "#1A1B2E", "Nika Clouds, Dawn Gold & Haki"),
    ("inscryption", "Inscryption World", "Cabin Noir & Carved Bone Quill",  "#E08E45", "#1B140F", "Candle Dust & Sage Fireflies"),
]

BG = "#0D0E12"
CARD_BG = "#15171F"
CARD_SEL = "#1E222E"
TEXT_FG = "#F0EEF2"
SUB_FG = "#9A98A6"
BORDER_IDLE = "#262836"


def get_python_exe(windowless: bool = False) -> str:
    py = Path(sys.executable)
    if windowless:
        pyw = py.with_name("pythonw.exe")
        if pyw.exists():
            return str(pyw)
    else:
        pyc = py.with_name("python.exe")
        if pyc.exists():
            return str(pyc)
    return str(py)


def run_hidden(cmd: list[str]):
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    return subprocess.run(cmd, cwd=str(ROOT_DIR), startupinfo=si, capture_output=True, text=True)


class WorldSwitcherApp:
    def __init__(self, self_test: bool = False):
        self.self_test = self_test
        self.root = tk.Tk()
        self.root.title("Win11 Theme Worlds - 7-World Switcher")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)

        self.active_world = self._read_active_world()
        self.selected = tk.StringVar(value=self.active_world)
        self.with_vfx = tk.BooleanVar(value=False)
        self.with_ambient = tk.BooleanVar(value=False)
        self.ambient_lbl_var = tk.StringVar(value="")
        self.busy = False
        self.thumbs: dict[str, object] = {}
        self.card_frames: dict[str, tk.Frame] = {}

        self._build_ui()
        self._highlight_selected()
        self._center_window()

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
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    def _load_thumb(self, world_id: str, fallback_bg: str):
        if not HAS_PIL:
            return None
        wall = WORLDS_DIR / world_id / "assets" / f"{world_id}_wallpaper.png"
        if not wall.exists():
            return None
        try:
            im = Image.open(wall).convert("RGB").resize((200, 108), Image.Resampling.LANCZOS)
            tk_im = ImageTk.PhotoImage(im)
            self.thumbs[world_id] = tk_im
            return tk_im
        except Exception:
            return None

    def _build_ui(self):
        # Header
        hdr = tk.Frame(self.root, bg=BG, padx=22, pady=16)
        hdr.pack(fill="x")
        tk.Label(
            hdr, text="WIN11 THEME WORLDS", bg=BG, fg=TEXT_FG,
            font=("Segoe UI", 16, "bold"),
        ).pack(side="left")
        tk.Label(
            hdr, text="0 MB RAM Base  |  100% Native  |  1-Click Reversible",
            bg=BG, fg=SUB_FG, font=("Segoe UI", 9),
        ).pack(side="right", pady=(6, 0))

        # 7-World Grid (4 top, 3 bottom)
        grid = tk.Frame(self.root, bg=BG, padx=18, pady=4)
        grid.pack()

        for idx, (wid, title, subtitle, accent, tint_bg, _amb_desc) in enumerate(WORLDS):
            row, col = divmod(idx, 4)
            outer = tk.Frame(grid, bg=BORDER_IDLE, padx=2, pady=2, cursor="hand2")
            outer.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            self.card_frames[wid] = outer

            card = tk.Frame(outer, bg=CARD_BG, width=212, height=176)
            card.pack_propagate(False)
            card.pack()

            # Accent top bar
            tk.Frame(card, bg=accent, height=3).pack(fill="x")

            # Thumbnail or tinted swatch
            thumb = self._load_thumb(wid, tint_bg)
            if thumb is not None:
                img_lbl = tk.Label(card, image=thumb, bg=tint_bg, bd=0)
                img_lbl.pack(padx=5, pady=(6, 4))
            else:
                img_lbl = tk.Frame(card, bg=tint_bg, width=200, height=108)
                img_lbl.pack(padx=5, pady=(6, 4))

            # Title row + active badge
            trow = tk.Frame(card, bg=CARD_BG)
            trow.pack(fill="x", padx=8)
            tlbl = tk.Label(trow, text=title, bg=CARD_BG, fg=TEXT_FG, font=("Segoe UI", 10, "bold"))
            tlbl.pack(side="left")
            if wid == self.active_world:
                tk.Label(trow, text="ACTIVE", bg=accent, fg="#FFFFFF", font=("Segoe UI", 7, "bold"), padx=5, pady=1).pack(side="right")

            slbl = tk.Label(card, text=subtitle, bg=CARD_BG, fg=SUB_FG, font=("Segoe UI", 8), anchor="w")
            slbl.pack(fill="x", padx=8, pady=(1, 6))

            # Bind click across all widgets on the card
            for w in (outer, card, img_lbl, trow, tlbl, slbl):
                w.bind("<Button-1>", lambda _e, k=wid: self._select(k))
                w.bind("<Double-Button-1>", lambda _e, k=wid: (self._select(k), self._apply_selected()))

        # Controls bar
        ctrl = tk.Frame(self.root, bg="#12141B", padx=22, pady=14)
        ctrl.pack(fill="x", pady=(10, 0))

        top_row = tk.Frame(ctrl, bg="#12141B")
        top_row.pack(fill="x")

        self.apply_btn = tk.Button(
            top_row, text="Activate Selected World", command=self._apply_selected,
            bg="#A31621", fg="#FFFFFF", activebackground="#C91D2B", activeforeground="#FFFFFF",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=18, pady=8, cursor="hand2",
        )
        self.apply_btn.pack(side="left")

        tk.Checkbutton(
            top_row, text="Cursor VFX (Idle Aura + Trails + Clicks + Keys)",
            variable=self.with_vfx, bg="#12141B", fg=TEXT_FG, selectcolor="#1E222E",
            activebackground="#12141B", activeforeground=TEXT_FG, font=("Segoe UI", 9),
        ).pack(side="left", padx=(14, 6))

        self.revert_btn = tk.Button(
            top_row, text="Revert All to Stock Windows", command=self._revert_all,
            bg="#262836", fg="#E6DCDC", activebackground="#36394C", activeforeground="#FFFFFF",
            font=("Segoe UI", 9, "bold"), relief="flat", padx=14, pady=8, cursor="hand2",
        )
        self.revert_btn.pack(side="right")

        # Dedicated Ambient World Particles row (mouse-independent screen atmosphere!)
        amb_row = tk.Frame(ctrl, bg="#181B24", padx=10, pady=7)
        amb_row.pack(fill="x", pady=(10, 0))

        tk.Checkbutton(
            amb_row, text="Ambient World Particles (Screen Atmosphere):",
            variable=self.with_ambient, bg="#181B24", fg=TEXT_FG, selectcolor="#252A38",
            activebackground="#181B24", activeforeground=TEXT_FG, font=("Segoe UI", 9, "bold"),
        ).pack(side="left")

        tk.Label(
            amb_row, textvariable=self.ambient_lbl_var, bg="#181B24", fg="#D8D6E4",
            font=("Segoe UI", 9, "italic"),
        ).pack(side="left", padx=(6, 12))

        amb_btn_style = dict(
            bg="#232736", fg="#EFEFF5", activebackground="#31364A", activeforeground="#FFFFFF",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=4, cursor="hand2",
        )
        tk.Button(amb_row, text="Launch Selected Effects Now", command=self._launch_effects_only, **amb_btn_style).pack(side="right", padx=(6, 0))
        tk.Button(amb_row, text="Stop All Effects", command=self._stop_vfx, **amb_btn_style).pack(side="right")

        # Utility row
        util = tk.Frame(ctrl, bg="#12141B")
        util.pack(fill="x", pady=(9, 0))

        btn_style = dict(
            bg="#1B1E28", fg="#D4D2DC", activebackground="#272B38", activeforeground="#FFFFFF",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=10, pady=5, cursor="hand2",
        )
        tk.Button(util, text="Open Browser Theme Folder", command=self._open_browser_folder, **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(util, text="Open Avatar & Wallpapers", command=self._open_assets_folder, **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(util, text="Import Wallpapers ZIP", command=self._import_zip, **btn_style).pack(side="left")

        self.status_var = tk.StringVar(value="Hotkeys while running: Ctrl+Alt+S pause | Ctrl+Alt+A ambient | Ctrl+Alt+K key sparks | Ctrl+Alt+I idle aura | Ctrl+Alt+Q quit")
        tk.Label(ctrl, textvariable=self.status_var, bg="#12141B", fg=SUB_FG, font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(8, 0))

    def _select(self, world_id: str):
        if self.busy:
            return
        self.selected.set(world_id)
        self._highlight_selected()

    def _highlight_selected(self):
        sel = self.selected.get()
        accent_map = {w[0]: w[3] for w in WORLDS}
        amb_map = {w[0]: w[5] for w in WORLDS}
        for wid, frame in self.card_frames.items():
            frame.configure(bg=accent_map[wid] if wid == sel else BORDER_IDLE)
        self.apply_btn.configure(bg=accent_map.get(sel, "#A31621"))
        self.ambient_lbl_var.set(amb_map.get(sel, ""))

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
        subprocess.Popen(args, cwd=str(ROOT_DIR))

    def _apply_selected(self):
        if self.busy:
            return
        world = self.selected.get()
        launch_vfx = self.with_vfx.get()
        launch_amb = self.with_ambient.get()
        self._set_busy(True, f"Applying {world.title()} World (wallpapers, accent, icons, sounds, editors, cursors)...")

        def worker():
            py = get_python_exe(windowless=False)
            run_hidden([py, str(ENGINE_DIR / "cursor_vfx.pyw"), "--stop"])
            r1 = run_hidden(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ENGINE_DIR / "apply_world.ps1"), "-World", world])
            r2 = run_hidden([py, str(ENGINE_DIR / "world_extras.py"), world])
            r3 = run_hidden([py, str(ENGINE_DIR / "cursor_manager.py"), world])
            if launch_vfx or launch_amb:
                self._spawn_vfx_process(world, launch_vfx, launch_amb)

            err = ""
            for r in (r1, r2, r3):
                if r.returncode != 0:
                    err += (r.stderr or r.stdout or "") + "\n"

            def done():
                if err.strip():
                    self._set_busy(False, "Finished with warnings - check details.")
                    messagebox.showwarning("World Switcher Notice", err.strip()[:900])
                else:
                    # Close GUI automatically so 0 MB RAM stays behind!
                    self.root.destroy()

            self.root.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def _revert_all(self):
        if self.busy:
            return
        if not messagebox.askyesno("Revert to Stock Windows", "Restore your original Windows wallpaper, lock screen, accent, icons, sounds, editors, PowerShell prompt, and default cursors?"):
            return
        self._set_busy(True, "Restoring stock Windows 11 appearance...")

        def worker():
            py = get_python_exe(windowless=False)
            run_hidden([py, str(ENGINE_DIR / "cursor_vfx.pyw"), "--stop"])
            run_hidden([py, str(ENGINE_DIR / "cursor_manager.py"), "restore"])
            run_hidden([py, str(ENGINE_DIR / "world_extras.py"), "revert"])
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
            parts.append("Ambient Particles")
        self.status_var.set(f"Started {world.title()}: {' + '.join(parts)} (Ctrl+Alt+S pause, Ctrl+Alt+A ambient, Ctrl+Alt+Q quit).")

    def _stop_vfx(self):
        py = get_python_exe(windowless=False)
        run_hidden([py, str(ENGINE_DIR / "cursor_vfx.pyw"), "--stop"])
        self.status_var.set("Stopped background VFX cleanly.")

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
        zpath = filedialog.askopenfilename(
            title="Select Wallpapers ZIP Archive",
            filetypes=[("ZIP archives", "*.zip"), ("All files", "*.*")],
        )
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
