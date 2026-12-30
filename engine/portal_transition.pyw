r"""
Cinematic 1.1-second 32-Bit Per-Pixel Alpha World Portal Transition (portal_transition.pyw)
-------------------------------------------------------------------------------------------
Blooms each world's real Carbon-painted 32-bit RGBA emblem + translucent world banner
+ signature sound cue via native Win32 UpdateLayeredWindow (0% third-party packages),
then exits immediately (0 MB RAM left behind).

Usage:
  pythonw.exe engine\portal_transition.pyw --theme sekiro
"""

import ctypes
import math
from pathlib import Path
import sys
import time
import winsound

ENGINE_DIR = Path(__file__).resolve().parent
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))
import alpha_overlay as ao

WORLDS_DIR = ENGINE_DIR.parent / "worlds"

PORTAL_SUBTITLES = {
    "berserk":     "ECLIPSE & BRAND OF SACRIFICE",
    "winter":      "MIDNIGHT GLACIER & FROST",
    "doom":        "LATVERIA SOVEREIGN CITADEL",
    "daredevil":   "HELL'S KITCHEN RADAR SENSE",
    "tva":         "FOR ALL TIME · ALWAYS",
    "onepiece":    "DRUMS OF LIBERATION · GEAR 5",
    "inscryption": "LESHY'S CABIN · DRAW A CARD",
    "sekiro":      "ASHINA INK & SAKURA",
    "eldenring":   "SIOFRA STARLIGHT & GUIDANCE OF GRACE",
}


def enable_dpi():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass


def play_portal(theme: str, silent: bool = False):
    theme = theme if theme in ao.WORLD_UI_STYLES else "berserk"
    st = ao.WORLD_UI_STYLES[theme]
    rt = ao.get_rt()
    sw = rt.u32.GetSystemMetrics(0)
    sh = rt.u32.GetSystemMetrics(1)

    if not silent:
        wav = WORLDS_DIR / theme / "sounds" / "notify.wav"
        if wav.exists():
            try:
                winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            except Exception:
                pass

    wins: list[tuple[ao.AlphaLayeredWindow, int]] = []

    if theme == "winter":
        # 4-Corner Frost Crystal burst framing the screen!
        cpath = WORLDS_DIR / "winter" / "sprites" / "corner.png"
        sz = 340
        for x, y, flip in (
            (0, 0, 0),
            (sw - sz, 0, ao.RotateNoneFlipX),
            (0, sh - sz, ao.RotateNoneFlipY),
            (sw - sz, sh - sz, ao.RotateNoneFlipXY),
        ):
            hbmp, iw, ih = ao.load_png_hbitmap(cpath, target_size=(sz, sz), flip_mode=flip)
            if hbmp:
                w = ao.AlphaLayeredWindow()
                w.set_bitmap(hbmp, iw, ih, x, y, alpha=1)
                wins.append((w, 235))
    else:
        epath = WORLDS_DIR / theme / "sprites" / "event.png"
        sz = 420
        hbmp, iw, ih = ao.load_png_hbitmap(epath, target_size=(sz, sz))
        if hbmp:
            w = ao.AlphaLayeredWindow()
            w.set_bitmap(hbmp, iw, ih, (sw - iw) // 2, (sh - ih) // 2 - 42, alpha=1)
            wins.append((w, 245))

    # Translucent FromSoftware-style world title banner underneath
    bhbmp, bw, bh = ao.render_lore_banner_hbitmap(theme, st["title"], PORTAL_SUBTITLES.get(theme, ""))
    if bhbmp:
        bw_win = ao.AlphaLayeredWindow()
        by = (sh // 2) + (165 if theme != "winter" else -bh // 2)
        bw_win.set_bitmap(bhbmp, bw, bh, (sw - bw) // 2, min(sh - bh - 60, by), alpha=1)
        wins.append((bw_win, 240))

    t0 = time.perf_counter()
    fade_in, hold, fade_out = 0.24, 0.42, 0.44
    total = fade_in + hold + fade_out

    try:
        while True:
            el = time.perf_counter() - t0
            if el >= total:
                break
            if el < fade_in:
                u = el / fade_in
                frac = 1.0 - (1.0 - u) ** 3
            elif el < fade_in + hold:
                frac = 1.0
            else:
                u = (el - fade_in - hold) / fade_out
                frac = (1.0 - u) ** 2
            for w, max_a in wins:
                w.update(alpha=max(1, int(max_a * frac)))
            time.sleep(0.015)
    finally:
        for w, _ in wins:
            w.destroy()


if __name__ == "__main__":
    enable_dpi()
    theme = "berserk"
    if "--theme" in sys.argv:
        idx = sys.argv.index("--theme")
        if idx + 1 < len(sys.argv):
            theme = sys.argv[idx + 1].lower()
    play_portal(theme, silent="--silent" in sys.argv)
