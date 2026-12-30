r"""
Bespoke 9-World Taskbar App Icon Generator (generate_app_icons.py)
------------------------------------------------------------------
Dev-only Pillow generator (runtime remains 100% pure stdlib).
Creates 7 minimalist multi-size (16/32/48/256) .ico files for each of the 9 worlds
in worlds/<world>/icons/apps/:
  explorer.ico, browser.ico, chat.ico, code.ico, terminal.ico, music.ico, media.ico

Each world has its own distinct frame geometry (obsidian iron plate, hex crystal,
Latverian octagon, noir radar ring, CRT amber bezel, dawn crest, cabin woodcut card,
sumi-e hanko plate, celestial grace circle) so zero worlds feel generic or repetitive.
"""

import math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT_DIR = Path(__file__).resolve().parent.parent
WORLDS_DIR = ROOT_DIR / "worlds"

WORLD_STYLES = {
    "berserk":     {"bg": (14, 11, 15, 255), "fg": (244, 232, 234, 255), "ac": (228, 36, 52, 255),  "ac2": (163, 22, 33, 255),  "shape": "bevel"},
    "winter":      {"bg": (10, 21, 34, 255), "fg": (240, 249, 255, 255), "ac": (110, 203, 255, 255),"ac2": (78, 224, 232, 255), "shape": "hex"},
    "doom":        {"bg": (15, 21, 18, 255), "fg": (228, 242, 234, 255), "ac": (46, 204, 113, 255), "ac2": (31, 138, 76, 255),  "shape": "oct"},
    "daredevil":   {"bg": (11, 10, 14, 255), "fg": (242, 238, 240, 255), "ac": (255, 74, 82, 255),  "ac2": (200, 29, 37, 255),  "shape": "radar"},
    "tva":         {"bg": (22, 18, 13, 255), "fg": (250, 240, 215, 255), "ac": (244, 201, 93, 255), "ac2": (212, 139, 40, 255), "shape": "crt"},
    "onepiece":    {"bg": (22, 24, 44, 255), "fg": (247, 244, 238, 255), "ac": (245, 183, 0, 255),  "ac2": (155, 93, 229, 255), "shape": "crest"},
    "inscryption": {"bg": (23, 19, 15, 255), "fg": (228, 218, 200, 255), "ac": (107, 158, 120, 255),"ac2": (224, 142, 69, 255), "shape": "card"},
    "sekiro":      {"bg": (19, 17, 20, 255), "fg": (244, 236, 224, 255), "ac": (224, 70, 58, 255),  "ac2": (244, 184, 196, 255),"shape": "hanko"},
    "eldenring":   {"bg": (11, 24, 32, 255), "fg": (242, 236, 224, 255), "ac": (232, 201, 122, 255),"ac2": (127, 216, 190, 255),"shape": "celestial"},
}

APP_KINDS = ("explorer", "browser", "chat", "code", "terminal", "music", "media")


def _reg_poly(cx: float, cy: float, r: float, n: int, rot: float = 0.0) -> list[tuple[float, float]]:
    return [(cx + math.cos(rot + i * math.tau / n) * r, cy + math.sin(rot + i * math.tau / n) * r) for i in range(n)]


def draw_vessel(d: ImageDraw.ImageDraw, st: dict, sz: int):
    cx = cy = sz / 2.0
    bg, ac, ac2 = st["bg"], st["ac"], st["ac2"]
    sh = st["shape"]
    m = sz * 0.08
    w_out = max(3, int(sz * 0.032))

    if sh == "hex":
        pts = _reg_poly(cx, cy, sz * 0.45, 6, -math.pi / 2)
        d.polygon(pts, fill=bg, outline=ac, width=w_out)
        d.polygon(_reg_poly(cx, cy, sz * 0.39, 6, -math.pi / 2), outline=(ac2[0], ac2[1], ac2[2], 140), width=max(2, w_out // 2))
    elif sh == "oct":
        pts = _reg_poly(cx, cy, sz * 0.45, 8, math.pi / 8)
        d.polygon(pts, fill=bg, outline=ac, width=w_out)
        d.polygon(_reg_poly(cx, cy, sz * 0.38, 8, math.pi / 8), outline=(ac2[0], ac2[1], ac2[2], 160), width=max(2, w_out // 2))
    elif sh == "radar":
        d.ellipse([m, m, sz - m, sz - m], fill=bg, outline=ac, width=w_out)
        d.ellipse([m * 2.1, m * 2.1, sz - m * 2.1, sz - m * 2.1], outline=(ac2[0], ac2[1], ac2[2], 130), width=max(2, w_out // 2))
    elif sh == "celestial":
        d.ellipse([m, m, sz - m, sz - m], fill=bg, outline=ac, width=w_out)
        d.ellipse([m * 1.9, m * 1.9, sz - m * 1.9, sz - m * 1.9], outline=(ac2[0], ac2[1], ac2[2], 150), width=max(2, w_out // 2))
        # Tiny top & bottom grace diamond pips
        for py in (m, sz - m):
            d.polygon([(cx, py - 8), (cx + 8, py), (cx, py + 8), (cx - 8, py)], fill=ac)
    elif sh == "crt":
        d.rounded_rectangle([m, m, sz - m, sz - m], radius=int(sz * 0.14), fill=bg, outline=ac, width=w_out)
        # Vintage horizontal scanline ticks on sides
        for frac in (0.30, 0.50, 0.70):
            yy = sz * frac
            d.line([(m + 4, yy), (m + 18, yy)], fill=ac2, width=3)
            d.line([(sz - m - 18, yy), (sz - m - 4, yy)], fill=ac2, width=3)
    elif sh == "card":
        mx = sz * 0.13
        my = sz * 0.06
        d.rounded_rectangle([mx, my, sz - mx, sz - my], radius=int(sz * 0.07), fill=bg, outline=ac2, width=w_out)
        d.rounded_rectangle([mx + 10, my + 10, sz - mx - 10, sz - my - 10], radius=int(sz * 0.04), outline=(ac[0], ac[1], ac[2], 165), width=max(2, w_out // 2))
    elif sh == "hanko":
        d.rounded_rectangle([m, m, sz - m, sz - m], radius=int(sz * 0.06), fill=bg, outline=ac, width=w_out)
        # Vermilion hanko corner seal stamp
        d.rectangle([sz - m - 34, m + 12, sz - m - 12, m + 34], fill=ac)
        d.line([(m + 14, sz - m - 14), (sz - m - 14, sz - m - 14)], fill=ac2, width=4)
    elif sh == "crest":
        d.ellipse([m, m, sz - m, sz - m], fill=bg, outline=ac, width=w_out)
        d.arc([m + 10, m + 10, sz - m - 10, sz - m - 10], start=200, end=340, fill=ac2, width=5)
    else:  # bevel (Berserk forged iron plate)
        c = sz * 0.18
        pts = [(c, m), (sz - c, m), (sz - m, c), (sz - m, sz - c), (sz - c, sz - m), (c, sz - m), (m, sz - c), (m, c)]
        d.polygon(pts, fill=bg, outline=ac, width=w_out)
        d.line([(cx, m + 10), (cx, m + 32)], fill=ac2, width=5)


def draw_app_glyph(d: ImageDraw.ImageDraw, kind: str, st: dict, sz: int):
    cx = cy = sz / 2.0
    fg, ac, ac2 = st["fg"], st["ac"], st["ac2"]
    sw = max(7, int(sz * 0.048))

    if kind == "explorer":
        # Minimalist folder silhouette with luminous accent tab
        d.rounded_rectangle([cx - 56, cy - 30, cx + 56, cy + 46], radius=10, outline=fg, width=sw)
        d.polygon([(cx - 56, cy - 26), (cx - 56, cy - 44), (cx - 10, cy - 44), (cx + 4, cy - 26)], fill=ac)
        d.line([(cx - 38, cy + 12), (cx + 38, cy + 12)], fill=ac2, width=sw)
    elif kind == "browser":
        # Stylized compass / globe orbit
        r = 48
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=fg, width=sw)
        d.ellipse([cx - r * 0.45, cy - r, cx + r * 0.45, cy + r], outline=ac2, width=max(4, sw // 2))
        d.line([(cx - r, cy), (cx + r, cy)], fill=ac2, width=max(4, sw // 2))
        # Compass needle tip in accent
        d.polygon([(cx + 26, cy - 26), (cx + 6, cy + 6), (cx - 26, cy + 26), (cx - 6, cy - 6)], fill=ac)
    elif kind == "chat":
        # Sleek origami paper-plane / dispatch crest
        pts = [(cx - 52, cy - 4), (cx + 50, cy - 42), (cx + 20, cy + 48), (cx - 4, cy + 14)]
        d.polygon(pts, fill=fg)
        d.polygon([(cx - 4, cy + 14), (cx + 50, cy - 42), (cx - 14, cy + 6)], fill=ac)
        d.line([(cx - 4, cy + 14), (cx + 12, cy + 28)], fill=ac2, width=sw)
    elif kind == "code":
        # Sharp angled brackets < / >
        d.line([(cx - 24, cy - 34), (cx - 56, cy), (cx - 24, cy + 34)], fill=fg, width=sw, joint="curve")
        d.line([(cx + 24, cy - 34), (cx + 56, cy), (cx + 24, cy + 34)], fill=fg, width=sw, joint="curve")
        d.line([(cx + 10, cy - 42), (cx - 10, cy + 42)], fill=ac, width=sw)
    elif kind == "terminal":
        # Crisp prompt chevron >_
        d.line([(cx - 48, cy - 34), (cx - 8, cy), (cx - 48, cy + 34)], fill=ac, width=sw + 2, joint="curve")
        d.line([(cx + 4, cy + 30), (cx + 50, cy + 30)], fill=fg, width=sw + 2)
    elif kind == "music":
        # Three rhythmic sound-wave bars + luminous resonance arcs
        for dx, bh, col in ((-30, 50, ac2), (0, 82, ac), (30, 58, fg)):
            d.rounded_rectangle([cx + dx - 10, cy - bh // 2, cx + dx + 10, cy + bh // 2], radius=8, fill=col)
    elif kind == "media":
        # Crisp play triangle inside minimal ring
        d.ellipse([cx - 50, cy - 50, cx + 50, cy + 50], outline=ac2, width=max(5, sw // 2))
        d.polygon([(cx - 18, cy - 30), (cx + 34, cy), (cx - 18, cy + 30)], fill=ac)
        d.polygon([(cx - 18, cy - 30), (cx + 18, cy), (cx - 18, cy + 16)], fill=fg)


def generate_all():
    count = 0
    for world, st in WORLD_STYLES.items():
        out_dir = WORLDS_DIR / world / "icons" / "apps"
        out_dir.mkdir(parents=True, exist_ok=True)
        for kind in APP_KINDS:
            im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            draw_vessel(d, st, 256)
            draw_app_glyph(d, kind, st, 256)
            ico_path = out_dir / f"{kind}.ico"
            im.save(ico_path, format="ICO", sizes=[(256, 256), (48, 48), (32, 32), (16, 16)])
            count += 1
    print(f"[OK] Generated {count} bespoke multi-size taskbar app icons across {len(WORLD_STYLES)} worlds.")


if __name__ == "__main__":
    generate_all()
