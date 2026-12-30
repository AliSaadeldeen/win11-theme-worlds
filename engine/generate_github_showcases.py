r"""
GitHub Animated Showcase Generator (generate_github_showcases.py)
-----------------------------------------------------------------
Dev-only generator (uses Pillow at build time; runtime remains 100% pure stdlib).
Renders compact, crisp animated WebP showcases into docs/previews/:
  - docs/previews/switcher_hero.webp       (720x405, 9-world radial wheel hero)
  - docs/previews/<world>_showcase.webp    (640x360, all 9 worlds in live motion)

Each world showcase authentically composites REAL world assets:
  - Real 1920x1080 wallpaper + smoky dark-glass taskbar
  - Real 32-bit per-pixel alpha Portal / Lore Event sprite (and 4-corner Winter frost)
  - Centered open-sky Desktop Clock + Live Weather + World Quote
  - Real custom cursor (.cur) gliding with trail + click burst + ambient particles
  - Living Audio Horizon reacting above the taskbar
  - Bespoke Now-Playing Media Card, Themed Volume Bar HUD, and Power-Mode Combo Badge
"""

import math
import os
from pathlib import Path
import random
import struct
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"
OUT_DIR = ROOT_DIR / "docs" / "previews"

sys.path.insert(0, str(ENGINE_DIR))
import alpha_overlay as ao  # single source of truth for lore, colors & styles

WORLD_ORDER = (
    "berserk",
    "winter",
    "doom",
    "daredevil",
    "tva",
    "onepiece",
    "inscryption",
    "sekiro",
    "eldenring",
)

WORLD_META = {
    "berserk": {
        "name": "Berserk World",
        "tag": "Eclipse & Brand of Sacrifice",
        "track": ("Guts' Theme (Slowed)", "Susumu Hirasawa", "SPOTIFY"),
        "weather": "14°C · Ash Mist",
        "particle": "ember_rise",
    },
    "winter": {
        "name": "Winter World",
        "tag": "Glacier & Hex Snow Crystal",
        "track": ("Aurora Borealis Drift", "Nordic Ambient", "SPOTIFY"),
        "weather": "-4°C · Snowfall",
        "particle": "snow_fall",
    },
    "doom": {
        "name": "Doom World",
        "tag": "Latveria & Arcane Chevron",
        "track": ("Sovereign of Latveria", "Arcane Synth OST", "YOUTUBE"),
        "weather": "9°C · Overcast",
        "particle": "arcane_rise",
    },
    "daredevil": {
        "name": "Daredevil World",
        "tag": "Hell's Kitchen & Radar Sense",
        "track": ("Fogwell's Gym (Rain Mix)", "John Paesano", "SPOTIFY"),
        "weather": "11°C · Night Rain",
        "particle": "radar_rain",
    },
    "tva": {
        "name": "TVA World",
        "tag": "Sacred Timeline & Pruning Baton",
        "track": ("TVA Green Theme", "Natalie Holt", "SPOTIFY"),
        "weather": "21°C · Clear",
        "particle": "timeline_tick",
    },
    "onepiece": {
        "name": "One Piece World",
        "tag": "Gear 5 Nika Dawn & Log Pose",
        "track": ("Drums of Liberation", "Kohei Tanaka", "YOUTUBE"),
        "weather": "26°C · Sea Breeze",
        "particle": "dawn_spark",
    },
    "inscryption": {
        "name": "Inscryption World",
        "tag": "Cabin Noir & Carved Bone Quill",
        "track": ("Deathcard Cabin", "Jonah Senzel", "SPOTIFY"),
        "weather": "7°C · Deep Woods",
        "particle": "cabin_mote",
    },
    "sekiro": {
        "name": "Sekiro World",
        "tag": "Ashina Twilight & Kusabimaru",
        "track": ("Emma, the Gentle Blade", "Yuka Kitamura", "SPOTIFY"),
        "weather": "16°C · Sakura Wind",
        "particle": "sakura_drift",
    },
    "eldenring": {
        "name": "Elden Ring World",
        "tag": "Siofra River & Dark Moon Grace",
        "track": ("Leyndell, Royal Capital", "Tsukasa Saitoh", "SPOTIFY"),
        "weather": "13°C · Starlight",
        "particle": "grace_rise",
    },
}

FONT_DIR = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def get_font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    candidates = {
        "serif_b": ["georgiab.ttf", "timesbd.ttf", "segoeuib.ttf"],
        "serif": ["georgia.ttf", "times.ttf", "segoeui.ttf"],
        "mono_b": ["consolab.ttf", "lucon.ttf", "segoeuib.ttf"],
        "mono": ["consola.ttf", "lucon.ttf", "segoeui.ttf"],
        "sans_b": ["segoeuib.ttf", "arialbd.ttf"],
        "sans": ["segoeui.ttf", "arial.ttf"],
        "jp_b": ["YuGothB.ttc", "yugothb.ttc", "meiryob.ttc", "msyhbd.ttc", "msgothic.ttc", "segoeuib.ttf"],
    }.get(kind, ["segoeui.ttf"])
    font = None
    for fn in candidates:
        p = FONT_DIR / fn
        if p.exists():
            try:
                font = ImageFont.truetype(str(p), size=size)
                break
            except Exception:
                pass
    if font is None:
        font = ImageFont.load_default()
    _FONT_CACHE[key] = font
    return font


def argb_to_rgba(argb: int, alpha_override: int | None = None) -> tuple[int, int, int, int]:
    a = (argb >> 24) & 0xFF
    r = (argb >> 16) & 0xFF
    g = (argb >> 8) & 0xFF
    b = argb & 0xFF
    return (r, g, b, a if alpha_override is None else alpha_override)


def ease_in_out(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def window_alpha(t: float, t_in: float, t_hold_start: float, t_hold_end: float, t_out: float) -> float:
    if t <= t_in or t >= t_out:
        return 0.0
    if t < t_hold_start:
        return ease_in_out((t - t_in) / max(1e-4, t_hold_start - t_in))
    if t <= t_hold_end:
        return 1.0
    return 1.0 - ease_in_out((t - t_hold_end) / max(1e-4, t_out - t_hold_end))


def load_cursor_rgba(path: Path, size: int = 28) -> Image.Image | None:
    """Decode true 32-bit BGRA alpha directly from Windows .cur DIB payload (no Pillow RGB box!)."""
    if not path.exists():
        return None
    try:
        data = path.read_bytes()
        _res, _typ, count = struct.unpack_from("<HHH", data, 0)
        best = None
        for i in range(count):
            off = 6 + i * 16
            bw, bh, _cc, _r, _hx, _hy, sz, img_off = struct.unpack_from("<BBBBHHII", data, off)
            w = bw or 256
            h = bh or 256
            if best is None or w > best[0]:
                best = (w, h, img_off, sz)
        if best:
            w, h, img_off, sz = best
            if data[img_off:img_off + 8] == b"\x89PNG\r\n\x1a\n":
                import io
                im = Image.open(io.BytesIO(data[img_off:img_off + sz])).convert("RGBA")
            else:
                bi_size, bi_w, bi_h, _pl, bpp = struct.unpack_from("<IiiHH", data, img_off)
                if bpp == 32:
                    px_off = img_off + bi_size
                    rh = abs(bi_h) // 2
                    row_bytes = bi_w * 4
                    raw = data[px_off:px_off + row_bytes * rh]
                    im = Image.frombytes("RGBA", (bi_w, rh), raw, "raw", "BGRA")
                    if bi_h > 0:
                        im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                else:
                    im = Image.open(path).convert("RGBA")
            if im.size != (size, size):
                im = im.resize((size, size), Image.Resampling.LANCZOS)
            return im
    except Exception:
        pass
    try:
        im = Image.open(path).convert("RGBA")
        if im.size != (size, size):
            im = im.resize((size, size), Image.Resampling.LANCZOS)
        return im
    except Exception:
        return None


def load_sprite_rgba(path: Path, size: tuple[int, int]) -> Image.Image | None:
    if not path.exists():
        return None
    try:
        im = Image.open(path).convert("RGBA")
        return im.resize(size, Image.Resampling.LANCZOS)
    except Exception:
        return None


def scale_alpha(img: Image.Image, factor: float) -> Image.Image:
    if factor >= 0.995:
        return img
    if factor <= 0.005:
        return Image.new("RGBA", img.size, (0, 0, 0, 0))
    r, g, b, a = img.split()
    a = a.point(lambda p: int(p * factor))
    return Image.merge("RGBA", (r, g, b, a))


def paste_alpha(dst: Image.Image, src: Image.Image, xy: tuple[int, int], opacity: float = 1.0):
    if opacity <= 0.01:
        return
    layer = scale_alpha(src, opacity)
    dst.alpha_composite(layer, dest=xy)


def draw_taskbar(base: Image.Image, world: str, accent: tuple[int, int, int, int], accent2: tuple[int, int, int, int]):
    """World-tinted frosted glass Win11 taskbar + bespoke luminous world rim + real themed app icons + lore telemetry pill!"""
    w, h = base.size
    tb_h = 26
    tb_y = h - tb_h
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    # World-tinted translucent frosted glass backdrop (matching WORLD_TASKBAR_TINTS)
    acr_abgr = ao.WORLD_TASKBAR_TINTS.get(world, (0x98121216, 0xEC101014))[0]
    tr = acr_abgr & 0xFF
    tg = (acr_abgr >> 8) & 0xFF
    tb = (acr_abgr >> 16) & 0xFF
    d.rectangle([0, tb_y, w, h], fill=(tr, tg, tb, 212))

    # Bespoke Luminous World Taskbar Rim along top edge!
    for x in range(w):
        u = abs(x - w / 2) / (w / 2)
        fade = max(0.08, 1.0 - u * u)
        d.point((x, tb_y), fill=(accent[0], accent[1], accent[2], int(230 * fade)))
        d.point((x, tb_y - 1), fill=(accent2[0], accent2[1], accent2[2], int(125 * fade)))
    if world == "tva":
        for x in range(40, w - 40, 22):
            d.line([(x, tb_y - 2), (x, tb_y + 1)], fill=(accent[0], accent[1], accent[2], 215), width=1)
    elif world == "eldenring":
        for dx in (-110, 0, 110):
            d.ellipse([w // 2 + dx - 3, tb_y - 2, w // 2 + dx + 3, tb_y + 2], fill=(accent[0], accent[1], accent[2], 245))
    elif world == "sekiro":
        d.line([(w // 2 - 110, tb_y), (w // 2 + 110, tb_y)], fill=(accent[0], accent[1], accent[2], 250), width=2)
    elif world == "doom":
        for x in (20, w - 38, w // 2 - 80, w // 2 + 64):
            d.rectangle([x, tb_y - 1, x + 16, tb_y + 1], fill=(accent[0], accent[1], accent[2], 235))

    # Bespoke Lore Telemetry Pill on empty left side of centered taskbar!
    c_lbl, r_lbl, _gk = ao.WORLD_TELEMETRY_LORE.get(world, ("LOAD", "MEM", "oct"))
    f_tel = get_font("mono_b" if world in ("tva", "doom", "daredevil") else "sans_b", 7)
    d.rounded_rectangle([10, tb_y + 5, 140, h - 5], radius=3, fill=(8, 10, 14, 155), outline=(accent[0], accent[1], accent[2], 125), width=1)
    d.ellipse([15, tb_y + 10, 21, tb_y + 16], fill=(accent[0], accent[1], accent[2], 245))
    d.text((26, tb_y + 13), f"{c_lbl} 22% · {r_lbl} 48%", font=f_tel, fill=(235, 240, 248, 232), anchor="lm")

    # Centered real bespoke world-themed pinned app icons from worlds/<world>/icons/apps/*.ico!
    cx = w // 2
    cy = tb_y + tb_h // 2
    sx = cx - 58
    for dx in (0, 5):
        for dy in (-4, 1):
            d.rectangle([sx + dx, cy + dy, sx + dx + 3, cy + dy + 3], fill=(accent[0], accent[1], accent[2], 240))

    apps_dir = WORLDS_DIR / world / "icons" / "apps"
    app_names = ("explorer", "browser", "chat", "code", "terminal", "music")
    for i, aname in enumerate(app_names):
        ix = cx - 38 + i * 18
        ico_p = apps_dir / f"{aname}.ico"
        pasted = False
        if ico_p.exists():
            try:
                ic = Image.open(ico_p).convert("RGBA").resize((14, 14), Image.Resampling.LANCZOS)
                overlay.alpha_composite(ic, (ix, cy - 7))
                pasted = True
            except Exception:
                pass
        if not pasted:
            d.rounded_rectangle([ix, cy - 6, ix + 12, cy + 6], radius=2, fill=(accent[0], accent[1], accent[2], 220))
        if i == 2:
            d.line([(ix + 3, h - 3), (ix + 11, h - 3)], fill=(accent[0], accent[1], accent[2], 255), width=2)

    # Tray area & clock on right
    f_sm = get_font("sans", 8)
    d.ellipse([w - 58, cy - 3, w - 52, cy + 3], fill=(accent[0], accent[1], accent[2], 245))
    d.text((w - 44, cy - 5), "10:42 PM", font=f_sm, fill=(225, 230, 238, 220))
    base.alpha_composite(overlay)


def draw_circle_vortex(world: str, cx: float, cy: float, u: float, w: int, h: int) -> Image.Image:
    """Render each world's bespoke Circular Portal Vortex flourish (u in 0..1)."""
    st = ao.WORLD_UI_STYLES[world]
    ac = argb_to_rgba(st["accent"])
    ac2 = argb_to_rgba(st["accent2"])
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    env = math.sin(max(0.0, min(1.0, u)) * math.pi) ** 0.75
    al = int(242 * env)
    if al < 8:
        return layer
    r = 34.0 * (0.78 + 0.35 * u)
    ang = u * 4.5

    if world == "tva":
        # Golden TVA Timedoor slicing open & glowing!
        dw = max(4.0, 24.0 * env)
        dh = 40.0
        d.rectangle([cx - dw, cy - dh, cx + dw, cy + dh], fill=(34, 22, 8, int(al * 0.85)), outline=(ac[0], ac[1], ac[2], al), width=3)
        d.rectangle([cx - dw + 4, cy - dh + 4, cx + dw - 4, cy + dh - 4], outline=(ac2[0], ac2[1], ac2[2], al), width=1)
        for k in range(6):
            sy = cy - dh + 8 + k * ((dh * 2 - 16) / 5.0)
            d.line([(cx - dw + 6, sy), (cx + dw - 6, sy)], fill=(250, 240, 215, int(al * 0.75)), width=1)
    elif world == "berserk":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(ac[0], ac[1], ac[2], al), width=3)
        d.ellipse([cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7], fill=(10, 8, 12, int(al * 0.9)), outline=(ac2[0], ac2[1], ac2[2], al), width=2)
        for k in range(8):
            a = ang + k * (math.tau / 8.0)
            d.line([(cx + math.cos(a) * r * 0.7, cy + math.sin(a) * r * 0.7), (cx + math.cos(a) * r * 1.25, cy + math.sin(a) * r * 1.25)], fill=(ac[0], ac[1], ac[2], al), width=2)
    elif world == "winter":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(ac[0], ac[1], ac[2], al), width=2)
        h1 = [(cx + math.cos(ang + k * math.pi / 3) * r * 0.92, cy + math.sin(ang + k * math.pi / 3) * r * 0.92) for k in range(6)]
        h2 = [(cx + math.cos(-ang * 1.3 + k * math.pi / 3) * r * 0.62, cy + math.sin(-ang * 1.3 + k * math.pi / 3) * r * 0.62) for k in range(6)]
        d.polygon(h1, outline=(240, 252, 255, al), width=2)
        d.polygon(h2, outline=(ac2[0], ac2[1], ac2[2], al), width=2)
    elif world == "doom":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(ac[0], ac[1], ac[2], al), width=2)
        p1 = [(cx + math.cos(ang + k * math.pi / 4) * r * 0.92, cy + math.sin(ang + k * math.pi / 4) * r * 0.92) for k in range(8)]
        p2 = [(cx + math.cos(-ang * 1.4 + k * math.pi / 4) * r * 0.68, cy + math.sin(-ang * 1.4 + k * math.pi / 4) * r * 0.68) for k in range(8)]
        d.polygon(p1, outline=(ac[0], ac[1], ac[2], al), width=2)
        d.polygon(p2, outline=(220, 236, 226, al), width=1)
    elif world == "daredevil":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(ac[0], ac[1], ac[2], al), width=2)
        d.ellipse([cx - r * 0.6, cy - r, cx + r * 0.6, cy + r], outline=(ac2[0], ac2[1], ac2[2], al), width=1)
        d.ellipse([cx - r, cy - r * 0.55, cx + r, cy + r * 0.55], outline=(ac2[0], ac2[1], ac2[2], al), width=1)
        d.line([(cx, cy), (cx + math.cos(ang * 2) * r, cy + math.sin(ang * 2) * r)], fill=(255, 255, 255, al), width=2)
    elif world == "onepiece":
        for k in range(9):
            a = ang + k * (math.tau / 9.0)
            px, py = cx + math.cos(a) * r * 0.82, cy + math.sin(a) * r * 0.82
            d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=(247, 244, 238, int(al * 0.9)))
        for k in range(3):
            a = -ang + k * (math.tau / 3.0)
            d.line([(cx, cy), (cx + math.cos(a + 0.3) * r * 0.45, cy + math.sin(a + 0.3) * r * 0.45), (cx + math.cos(a - 0.15) * r * 0.85, cy + math.sin(a - 0.15) * r * 0.85)], fill=(ac2[0], ac2[1], ac2[2], al), width=2)
    elif world == "inscryption":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(18, 16, 13, int(al * 0.88)), outline=(228, 218, 200, al), width=2)
        d.ellipse([cx - 16, cy - 5, cx - 3, cy + 5], fill=(ac[0], ac[1], ac[2], al), outline=(180, 240, 195, al))
        d.ellipse([cx + 3, cy - 5, cx + 16, cy + 5], fill=(ac[0], ac[1], ac[2], al), outline=(180, 240, 195, al))
        for k in range(4):
            a = ang + k * (math.pi / 2.0)
            kx, ky = cx + math.cos(a) * r * 0.88, cy + math.sin(a) * r * 0.88
            d.rectangle([kx - 4, ky - 6, kx + 4, ky + 6], outline=(235, 224, 204, al), width=1)
    elif world == "sekiro":
        deg = int(math.degrees(ang * 2.2)) % 360
        d.arc([cx - r, cy - r, cx + r, cy + r], start=deg, end=deg + 240, fill=(ac[0], ac[1], ac[2], al), width=4)
        d.arc([cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72], start=360 - deg, end=360 - deg + 210, fill=(22, 18, 22, al), width=4)
        d.arc([cx - r * 0.48, cy - r * 0.48, cx + r * 0.48, cy + r * 0.48], start=deg + 90, end=deg + 290, fill=(255, 228, 158, al), width=2)
    else:  # eldenring
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(ac2[0], ac2[1], ac2[2], al), width=2)
        d.ellipse([cx - r * 0.6, cy - r * 0.82, cx + r * 0.6, cy + r * 0.36], outline=(ac[0], ac[1], ac[2], al), width=2)
        d.ellipse([cx - r * 0.66, cy - r * 0.28, cx + r * 0.30, cy + r * 0.68], outline=(ac[0], ac[1], ac[2], al), width=2)
        d.ellipse([cx - r * 0.30, cy - r * 0.28, cx + r * 0.66, cy + r * 0.68], outline=(ac[0], ac[1], ac[2], al), width=2)
        d.line([(cx, cy - r * 1.1), (cx, cy + r * 1.1)], fill=(255, 244, 204, al), width=2)
    return layer


def draw_desktop_clock(world: str, w: int, h: int) -> Image.Image:
    """Centered open-sky Desktop Clock + Live Weather + World Quote."""
    st = ao.WORLD_UI_STYLES[world]
    meta = WORLD_META[world]
    ac = argb_to_rgba(st["accent"])
    ac2 = argb_to_rgba(st["accent2"])
    tx = argb_to_rgba(st["text"])
    sub = argb_to_rgba(st["sub"])
    quotes = ao.WORLD_QUOTES.get(world, ("WIN11 THEME WORLDS",))
    quote = quotes[0].upper()

    serif_worlds = ("eldenring", "sekiro", "berserk", "inscryption", "doom")
    f_clk = get_font("serif_b" if world in serif_worlds else ("mono_b" if world == "tva" else "sans_b"), 26)
    f_date = get_font("sans_b", 8)
    f_q = get_font("serif_b" if world in serif_worlds else ("mono_b" if world == "tva" else "sans_b"), 7)

    cw, ch = 300, 68
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Time with soft shadow
    t_str = "10:42 PM"
    d.text((cw // 2 + 1, 14), t_str, font=f_clk, fill=(0, 0, 0, 175), anchor="mm")
    d.text((cw // 2, 13), t_str, font=f_clk, fill=(tx[0], tx[1], tx[2], 240), anchor="mm")

    # Date + Live Weather line
    date_line = f"WEDNESDAY, DEC 30  ·  {meta['weather'].upper()}"
    d.text((cw // 2 + 1, 35), date_line, font=f_date, fill=(0, 0, 0, 160), anchor="mm")
    d.text((cw // 2, 34), date_line, font=f_date, fill=(sub[0], sub[1], sub[2], 230), anchor="mm")

    # Feathered symmetrical accent line
    for x in range(44, cw - 44):
        u = abs(x - cw / 2) / (cw / 2 - 44)
        a = int(210 * max(0.0, 1.0 - u * u))
        r = int(ac[0] * (1 - u) + ac2[0] * u)
        g = int(ac[1] * (1 - u) + ac2[1] * u)
        b = int(ac[2] * (1 - u) + ac2[2] * u)
        d.point((x, 45), fill=(r, g, b, a))

    # World Quote
    d.text((cw // 2 + 1, 56), quote, font=f_q, fill=(0, 0, 0, 155), anchor="mm")
    d.text((cw // 2, 55), quote, font=f_q, fill=(ac[0], ac[1], ac[2], 225), anchor="mm")
    return img


def draw_lore_banner(world: str, title: str, subtitle: str) -> Image.Image:
    """FromSoftware-style feathered translucent action/unlock banner."""
    st = ao.WORLD_UI_STYLES[world]
    ac = argb_to_rgba(st["accent"])
    ac2 = argb_to_rgba(st["accent2"])
    tx = argb_to_rgba(st["text"])
    sub = argb_to_rgba(st["sub"])
    bg = argb_to_rgba(st["bg"])

    bw, bh = 360, 56
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Feathered horizontal dark backdrop
    for x in range(bw):
        u = abs(x - bw / 2) / (bw / 2)
        fade = max(0.0, 1.0 - (u ** 2.2))
        d.line([(x, 4), (x, bh - 5)], fill=(bg[0], bg[1], bg[2], int(218 * fade)))
        la = int(215 * fade)
        d.point((x, 4), fill=(ac[0], ac[1], ac[2], la))
        d.point((x, bh - 5), fill=(ac2[0], ac2[1], ac2[2], la))

    serif_worlds = ("eldenring", "sekiro", "berserk", "inscryption", "doom")
    f_t = get_font("serif_b" if world in serif_worlds else ("mono_b" if world == "tva" else "sans_b"), 15)
    f_s = get_font("mono_b" if world == "tva" else "sans_b", 8)

    d.text((bw // 2 + 1, 21), title.upper(), font=f_t, fill=(0, 0, 0, 180), anchor="mm")
    d.text((bw // 2, 20), title.upper(), font=f_t, fill=(tx[0], tx[1], tx[2], 248), anchor="mm")
    d.text((bw // 2, 39), subtitle.upper(), font=f_s, fill=(sub[0], sub[1], sub[2], 230), anchor="mm")
    return img


def draw_media_card(world: str) -> Image.Image:
    """Bespoke Now-Playing Media Card scaled cleanly for 640x360."""
    st = ao.WORLD_UI_STYLES[world]
    hdr_lbl, mstyle = ao.WORLD_MEDIA_STYLES.get(world, ("NOW PLAYING", "iron"))
    title, artist, src = WORLD_META[world]["track"]
    ac = argb_to_rgba(st["accent"])
    ac2 = argb_to_rgba(st["accent2"])
    tx = argb_to_rgba(st["text"])
    sub = argb_to_rgba(st["sub"])
    bg = argb_to_rgba(st["bg"])

    mw, mh = 204, 44
    img = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Backdrop with feathered right tail
    for x in range(mw):
        fade = 1.0 if x < mw - 38 else max(0.0, (mw - x) / 38.0)
        d.line([(x, 2), (x, mh - 3)], fill=(bg[0], bg[1], bg[2], int(218 * fade)))
        d.point((x, 2), fill=(ac[0], ac[1], ac[2], int(225 * fade)))
        d.point((x, mh - 3), fill=(ac2[0], ac2[1], ac2[2], int(200 * fade)))

    # Bespoke left glyph matching alpha_overlay.py!
    if mstyle == "cassette":
        d.rectangle([8, 10, 34, 28], outline=ac, width=1)
        d.ellipse([12, 14, 19, 21], outline=ac, width=1)
        d.ellipse([23, 14, 30, 21], outline=ac, width=1)
        d.line([(12, 32), (30, 32)], fill=ac2, width=1)
    elif mstyle == "hanko":
        d.rectangle([9, 9, 32, 33], fill=(ac[0], ac[1], ac[2], 235), outline=ac2, width=1)
        d.text((20, 21), "音", font=get_font("jp_b", 13), fill=(245, 236, 224, 255), anchor="mm")
    elif mstyle == "scroll":
        d.ellipse([11, 8, 30, 27], outline=ac, width=1)
        d.ellipse([13, 15, 28, 30], outline=ac2, width=1)
        d.line([(20, 7), (20, 35)], fill=ac, width=1)
    elif mstyle == "card":
        d.rectangle([12, 7, 29, 35], outline=ac2, width=1)
        d.ellipse([15, 16, 26, 25], outline=ac, width=1)
        d.ellipse([19, 19, 22, 22], fill=ac)
    elif mstyle == "noir":
        for i, bh in enumerate((9, 19, 13, 23, 11, 16)):
            bx = 8 + i * 4
            d.rectangle([bx, 21 - bh // 2, bx + 2, 21 + bh // 2], fill=ac if i % 2 else ac2)
    elif mstyle == "arcane":
        d.ellipse([9, 9, 32, 32], outline=ac, width=1)
        d.rectangle([13, 13, 28, 28], outline=ac2, width=1)
        d.ellipse([18, 18, 23, 23], fill=ac)
    elif mstyle == "dawn":
        d.ellipse([9, 9, 32, 32], outline=ac2, width=1)
        d.ellipse([14, 14, 27, 27], fill=ac)
    elif mstyle == "prism":
        d.polygon([(20, 8), (31, 21), (20, 34), (9, 21)], outline=ac)
        d.ellipse([15, 16, 25, 26], outline=ac2, width=1)
    else:
        d.ellipse([9, 9, 32, 32], outline=ac, width=1)
        d.line([(20, 11), (20, 30)], fill=ac, width=1)
        d.line([(15, 17), (26, 24)], fill=ac2, width=1)
        d.line([(26, 17), (15, 24)], fill=ac2, width=1)

    f_hdr = get_font("mono_b" if world == "tva" else "sans_b", 6)
    f_ttl = get_font("serif_b" if world in ("eldenring", "sekiro", "berserk", "inscryption") else ("mono_b" if world == "tva" else "sans_b"), 9)
    f_art = get_font("sans", 7)

    d.text((40, 8), f"{hdr_lbl} · {src}", font=f_hdr, fill=(sub[0], sub[1], sub[2], 235))
    d.text((40, 17), title, font=f_ttl, fill=(tx[0], tx[1], tx[2], 248))
    d.text((40, 30), artist, font=f_art, fill=(sub[0], sub[1], sub[2], 210))
    return img


def draw_volume_hud(world: str, pct: int) -> Image.Image:
    """Bespoke Themed Volume Bar HUD (Posture, Grace, Segmented, or Bar)."""
    st = ao.WORLD_UI_STYLES[world]
    ac = argb_to_rgba(st["accent"])
    ac2 = argb_to_rgba(st["accent2"])
    tx = argb_to_rgba(st["text"])
    sub = argb_to_rgba(st["sub"])
    bg = argb_to_rgba(st["bg"])
    vstyle = st.get("vol_style", "bar")

    vw, vh = 178, 34
    img = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([1, 1, vw - 2, vh - 2], radius=4, fill=(bg[0], bg[1], bg[2], 222), outline=(ac[0], ac[1], ac[2], 140), width=1)

    f_lbl = get_font("mono_b" if world == "tva" else "sans_b", 7)
    d.text((10, 6), st["vol_label"], font=f_lbl, fill=(sub[0], sub[1], sub[2], 235))
    d.text((vw - 10, 6), f"{pct}%", font=f_lbl, fill=(tx[0], tx[1], tx[2], 248), anchor="ra")

    bx, by, bw, bh = 10, 20, vw - 20, 6
    d.rectangle([bx, by, bx + bw, by + bh], fill=(255, 255, 255, 32))
    frac = max(0.0, min(1.0, pct / 100.0))

    if vstyle == "posture":
        # Center-out Sekiro Posture gauge!
        mid = bx + bw // 2
        half = int((bw / 2) * frac)
        d.rectangle([mid - half, by, mid + half, by + bh], fill=(ac[0], ac[1], ac[2], 245))
        d.line([(mid, by - 2), (mid, by + bh + 2)], fill=(ac2[0], ac2[1], ac2[2], 255), width=2)
    elif vstyle == "grace":
        fw = int(bw * frac)
        if fw > 0:
            d.rectangle([bx, by + 1, bx + fw, by + bh - 1], fill=(ac[0], ac[1], ac[2], 245))
            # Diamond tip
            txp = bx + fw
            cy = by + bh // 2
            d.polygon([(txp, cy - 4), (txp + 4, cy), (txp, cy + 4), (txp - 4, cy)], fill=(ac2[0], ac2[1], ac2[2], 255))
    elif vstyle == "segmented":
        segs = 14
        lit = int(round(segs * frac))
        gap = 2
        sw = (bw - gap * (segs - 1)) / segs
        for i in range(segs):
            sx0 = int(bx + i * (sw + gap))
            sx1 = int(sx0 + sw)
            col = (ac[0], ac[1], ac[2], 240) if i < lit else (255, 255, 255, 28)
            d.rectangle([sx0, by, sx1, by + bh], fill=col)
    else:
        fw = int(bw * frac)
        if fw > 0:
            d.rectangle([bx, by, bx + fw, by + bh], fill=(ac[0], ac[1], ac[2], 245))
    return img


def draw_combo_hud(world: str, count: int) -> Image.Image:
    """Power-Mode Typing Combo Badge with authentic per-world rank & lore subtitle."""
    st = ao.WORLD_UI_STYLES[world]
    ac = argb_to_rgba(st["accent"])
    ac2 = argb_to_rgba(st["accent2"])
    tx = argb_to_rgba(st["text"])
    sub = argb_to_rgba(st["sub"])
    bg = argb_to_rgba(st["bg"])

    r1, r2, r3, sub_lbl = ao.WORLD_COMBO_RANKS.get(world, ("FLOW", "UNSTOPPABLE", "LEGENDARY", "MOMENTUM"))
    rank = r3 if count >= 42 else r2

    cw, ch = 154, 34
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Feathered left entry fading into solid right card
    for x in range(cw):
        fade = 1.0 if x > 22 else max(0.0, x / 22.0)
        d.line([(x, 2), (x, ch - 3)], fill=(bg[0], bg[1], bg[2], int(222 * fade)))
        d.point((x, 2), fill=(ac[0], ac[1], ac[2], int(235 * fade)))
        d.point((x, ch - 3), fill=(ac2[0], ac2[1], ac2[2], int(210 * fade)))
    d.rectangle([cw - 3, 2, cw - 1, ch - 3], fill=(ac[0], ac[1], ac[2], 255))

    f_num = get_font("mono_b" if world == "tva" else "sans_b", 15)
    f_rk = get_font("serif_b" if world in ("eldenring", "sekiro", "berserk", "inscryption") else "sans_b", 7)
    f_sub = get_font("sans", 6)

    d.text((16, 17), f"{count}x", font=f_num, fill=(ac[0], ac[1], ac[2], 255), anchor="lm")
    d.text((cw - 9, 11), rank, font=f_rk, fill=(tx[0], tx[1], tx[2], 248), anchor="rm")
    d.text((cw - 9, 23), sub_lbl, font=f_sub, fill=(sub[0], sub[1], sub[2], 220), anchor="rm")
    return img


def draw_audio_horizon(world: str, frame_idx: int, w: int, h: int) -> Image.Image:
    """Living Audio Horizon waveform dancing gracefully right above the 22px taskbar."""
    st = ao.WORLD_UI_STYLES[world]
    ac = argb_to_rgba(st["accent"])
    ac2 = argb_to_rgba(st["accent2"])
    tb_y = h - 26
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    t = frame_idx * 0.24
    # Horizontal span centered nicely (never touches corners)
    x0, x1 = 90, w - 90
    span = x1 - x0

    if world in ("tva", "winter", "onepiece"):
        # Smooth harmonic luminous ribbon wave
        pts_top = []
        pts_mid = []
        for x in range(x0, x1 + 1, 4):
            u = (x - x0) / span
            env = math.sin(u * math.pi) ** 1.3
            amp = (
                4.0
                + 8.5 * abs(math.sin(t + u * 8.0))
                + 4.5 * abs(math.cos(t * 1.4 - u * 13.0))
            ) * env
            pts_top.append((x, tb_y - 1 - amp))
            pts_mid.append((x, tb_y - 1 - amp * 0.55))
        if len(pts_top) > 1:
            d.line(pts_top, fill=(ac[0], ac[1], ac[2], 215), width=2)
            d.line(pts_mid, fill=(ac2[0], ac2[1], ac2[2], 140), width=1)
    else:
        # Sleek symmetric rising spectral pillars (Daredevil sonar / Doom / Sekiro / Elden Ring / Berserk / Inscryption)
        bars = 42
        step = span / bars
        for i in range(bars):
            u = (i + 0.5) / bars
            env = math.sin(u * math.pi) ** 1.25
            bh = (
                3.0
                + 13.0 * (0.5 + 0.5 * math.sin(t * 1.15 + i * 0.55))
                + 6.0 * (0.5 + 0.5 * math.cos(t * 1.7 - i * 0.9))
            ) * env
            bx = int(x0 + i * step)
            bw = max(2, int(step * 0.55))
            col = ac if (i % 2 == 0) else ac2
            alpha = int(175 + 65 * env)
            d.rounded_rectangle([bx, int(tb_y - 1 - bh), bx + bw, tb_y - 1], radius=1, fill=(col[0], col[1], col[2], alpha))
    return layer


def draw_particles(world: str, particles: list[dict], frame_idx: int, w: int, h: int) -> Image.Image:
    """Subtle margin-respecting world ambient particles."""
    st = ao.WORLD_UI_STYLES[world]
    ac = argb_to_rgba(st["accent"])
    ac2 = argb_to_rgba(st["accent2"])
    kind = WORLD_META[world]["particle"]
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    total = 64

    for p in particles:
        # Seamless looping position across 64 frames!
        phase = (p["seed"] + frame_idx / total) % 1.0
        if kind in ("ember_rise", "arcane_rise", "grace_rise", "dawn_spark", "cabin_mote"):
            px = (p["x"] + math.sin(phase * math.tau * 2 + p["seed"] * 9) * 14) % w
            py = (h - 24) - phase * (h - 24)
        elif kind == "radar_rain":
            px = (p["x"] + phase * 38) % w
            py = phase * (h - 24)
        elif kind == "timeline_tick":
            px = (p["x"] + phase * 90) % w
            py = p["y"] + math.sin(phase * math.tau) * 5
        else:  # snow_fall, sakura_drift
            px = (p["x"] + math.sin(phase * math.tau + p["seed"] * 6) * 24 + phase * 42) % w
            py = phase * (h - 24)

        # Gentle fade near edges & seamless wrap
        a_env = math.sin(phase * math.pi)
        al = int(p["alpha"] * a_env)
        if al < 10:
            continue
        col = ac if p["alt"] else ac2
        sz = p["size"]
        if kind == "radar_rain":
            d.line([(px, py), (px + 2, py + 7)], fill=(col[0], col[1], col[2], al), width=1)
        elif kind == "timeline_tick":
            d.rectangle([px - sz * 2, py, px + sz * 2, py + 1.5], fill=(col[0], col[1], col[2], al))
        elif kind == "sakura_drift":
            d.ellipse([px - sz * 1.4, py - sz * 0.8, px + sz * 1.4, py + sz * 0.8], fill=(col[0], col[1], col[2], al))
        else:
            d.ellipse([px - sz, py - sz, px + sz, py + sz], fill=(col[0], col[1], col[2], al))
    return layer


def build_world_showcase(world: str) -> Path:
    W, H = 640, 360
    FRAMES = 64
    FPS = 14
    DUR_MS = int(round(1000 / FPS))

    st = ao.WORLD_UI_STYLES[world]
    ac = argb_to_rgba(st["accent"])
    ac2 = argb_to_rgba(st["accent2"])

    # 1. Real Wallpaper Backdrop
    wp_path = WORLDS_DIR / world / "assets" / f"{world}_wallpaper.png"
    bg = Image.open(wp_path).convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)

    # 2. Static subtle corner vignette/frame + taskbar + Desktop Clock (baked cleanly into base)
    if world == "winter":
        corner_im = load_sprite_rgba(WORLDS_DIR / "winter" / "sprites" / "corner.png", (100, 100))
        if corner_im:
            paste_alpha(bg, corner_im, (0, 0), 0.35)
            paste_alpha(bg, corner_im.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (W - 100, 0), 0.35)
            paste_alpha(bg, corner_im.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (0, H - 122), 0.35)
            paste_alpha(bg, corner_im.transpose(Image.Transpose.ROTATE_180), (W - 100, H - 122), 0.35)
    else:
        # Crisp subtle 4-corner geometric L-brackets
        cd = ImageDraw.Draw(bg)
        L = 22
        c_col = (ac[0], ac[1], ac[2], 120)
        cd.line([(6, 6), (6 + L, 6)], fill=c_col, width=2)
        cd.line([(6, 6), (6, 6 + L)], fill=c_col, width=2)
        cd.line([(W - 7, 6), (W - 7 - L, 6)], fill=c_col, width=2)
        cd.line([(W - 7, 6), (W - 7, 6 + L)], fill=c_col, width=2)
        cd.line([(6, H - 28), (6 + L, H - 28)], fill=c_col, width=2)
        cd.line([(6, H - 28), (6, H - 28 - L)], fill=c_col, width=2)
        cd.line([(W - 7, H - 28), (W - 7 - L, H - 28)], fill=c_col, width=2)
        cd.line([(W - 7, H - 28), (W - 7, H - 28 - L)], fill=c_col, width=2)

    draw_taskbar(bg, world, ac, ac2)

    clock_img = draw_desktop_clock(world, W, H)
    # Centered in open sky (matching live app's centered open-sky placement)
    paste_alpha(bg, clock_img, ((W - clock_img.width) // 2 + 8, 56), 0.96)

    # 3. Load real Portal / Event sprite + real cursors
    event_sprite = load_sprite_rgba(WORLDS_DIR / world / "sprites" / "event.png", (164, 164))
    winter_corner_big = load_sprite_rgba(WORLDS_DIR / "winter" / "sprites" / "corner.png", (135, 135)) if world == "winter" else None
    cur_norm = load_cursor_rgba(WORLDS_DIR / world / "cursors" / "normal.cur", 26)
    cur_click = load_cursor_rgba(WORLDS_DIR / world / "cursors" / "normal_click.cur", 26) or cur_norm

    # Pre-render static HUD cards
    unlock_title, unlock_sub = ao.WORLD_UNLOCK_LORE.get(world, (st["title"], WORLD_META[world]["tag"]))
    banner_img = draw_lore_banner(world, unlock_title, unlock_sub)
    media_img = draw_media_card(world)

    # Deterministic ambient particles for clean loop
    rng = random.Random(hash(world) & 0xFFFFFFFF)
    particles = [
        {
            "x": rng.uniform(14, W - 14),
            "y": rng.uniform(20, H - 40),
            "seed": rng.random(),
            "size": rng.uniform(1.3, 2.8),
            "alpha": rng.randint(120, 215),
            "alt": rng.random() > 0.38,
        }
        for _ in range(22)
    ]

    # Cursor glide path across open left-center canvas (cubic bezier!)
    def cursor_pos(u: float) -> tuple[float, float]:
        p0 = (115.0, 260.0)
        p1 = (175.0, 140.0)
        p2 = (290.0, 175.0)
        p3 = (255.0, 245.0)
        mu = 1.0 - u
        x = (mu**3) * p0[0] + 3 * (mu**2) * u * p1[0] + 3 * mu * (u**2) * p2[0] + (u**3) * p3[0]
        y = (mu**3) * p0[1] + 3 * (mu**2) * u * p1[1] + 3 * mu * (u**2) * p2[1] + (u**3) * p3[1]
        return x, y

    frames: list[Image.Image] = []
    trail_hist: list[tuple[float, float]] = []

    for fi in range(FRAMES):
        t = fi / FRAMES  # 0.0 -> 1.0
        frame = bg.copy()

        # Ambient drifting particles
        frame.alpha_composite(draw_particles(world, particles, fi, W, H))

        # Living Audio Horizon above taskbar
        frame.alpha_composite(draw_audio_horizon(world, fi, W, H))

        # ACT 1 (0.02 -> 0.42): Portal / Lore Art Event bloom + Unlock Lore Banner
        ev_alpha = window_alpha(t, 0.02, 0.13, 0.28, 0.43)
        if ev_alpha > 0.01:
            if world == "winter" and winter_corner_big is not None:
                paste_alpha(frame, winter_corner_big, (0, 0), ev_alpha * 0.85)
                paste_alpha(frame, winter_corner_big.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (W - 135, 0), ev_alpha * 0.85)
                paste_alpha(frame, winter_corner_big.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (0, H - 157), ev_alpha * 0.85)
                paste_alpha(frame, winter_corner_big.transpose(Image.Transpose.ROTATE_180), (W - 135, H - 157), ev_alpha * 0.85)
            elif event_sprite is not None:
                paste_alpha(frame, event_sprite, (W - 182, H - 200), ev_alpha * 0.92)
            # Feathered lore banner near lower-center
            paste_alpha(frame, banner_img, ((W - banner_img.width) // 2, H - 96), ev_alpha * 0.96)

        # ACT 2 (0.20 -> 0.80): Custom Cursor Glide + Luminous Trail + Click Burst at fi=31
        cur_alpha = window_alpha(t, 0.18, 0.26, 0.72, 0.84)
        if cur_alpha > 0.01 and cur_norm is not None:
            cu = max(0.0, min(1.0, (t - 0.18) / 0.66))
            cx, cy = cursor_pos(ease_in_out(cu))
            trail_hist.append((cx, cy))
            if len(trail_hist) > 10:
                trail_hist.pop(0)

            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            # Luminous contrasting trail dots
            for ti, (txp, typ) in enumerate(trail_hist[:-1]):
                tu = (ti + 1) / len(trail_hist)
                rad = 1.5 + 2.6 * tu
                od.ellipse([txp - rad, typ - rad, txp + rad, typ + rad], fill=(ac[0], ac[1], ac[2], int(190 * tu * cur_alpha)))

            # Click Burst around frame 26..36, then Bespoke Circular Portal Vortex around frame 38..56!
            if 25 <= fi <= 35:
                bu = (fi - 25) / 10.0
                bx, by = cursor_pos(ease_in_out((26 / FRAMES - 0.18) / 0.66))
                ring_r = 6 + bu * 32
                ring_a = int(245 * (1.0 - bu) ** 1.3)
                od.ellipse([bx - ring_r, by - ring_r, bx + ring_r, by + ring_r], outline=(ac[0], ac[1], ac[2], ring_a), width=2)
                ring_r2 = 3 + bu * 20
                od.ellipse([bx - ring_r2, by - ring_r2, bx + ring_r2, by + ring_r2], outline=(ac2[0], ac2[1], ac2[2], int(ring_a * 0.8)), width=1)
                for sp in range(8):
                    ang = sp * (math.tau / 8.0) + 0.3
                    sd = 8 + bu * 28
                    sx = bx + math.cos(ang) * sd
                    sy = by + math.sin(ang) * sd
                    od.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(ac[0], ac[1], ac[2], ring_a))

            frame.alpha_composite(ov)
            if 36 <= fi <= 54:
                vu = (fi - 36) / 18.0
                vx_c, vy_c = 175.0, 218.0
                frame.alpha_composite(draw_circle_vortex(world, vx_c, vy_c, vu, W, H))
            active_cur = cur_click if (25 <= fi <= 29) else cur_norm
            paste_alpha(frame, active_cur, (int(cx) - 4, int(cy) - 4), cur_alpha)
        else:
            trail_hist.clear()

        # ACT 3 (0.40 -> 0.96): Live HUD Suite (Media Card + Volume Bar + Power-Mode Combo!)
        hud_alpha = window_alpha(t, 0.39, 0.48, 0.86, 0.97)
        if hud_alpha > 0.01:
            # Top-Left: Bespoke Now-Playing Media Card
            slide_x = int(-14 * (1.0 - hud_alpha))
            paste_alpha(frame, media_img, (12 + slide_x, 10), hud_alpha * 0.97)

            # Top-Center: Animated Volume Bar HUD (sweeps cleanly 54% -> 74%)
            vol_u = max(0.0, min(1.0, (t - 0.44) / 0.38))
            vol_pct = int(54 + 20 * ease_in_out(vol_u))
            vol_img = draw_volume_hud(world, vol_pct)
            paste_alpha(frame, vol_img, ((W - vol_img.width) // 2 + 12, 10), hud_alpha * 0.97)

            # Top-Right: Power-Mode Typing Combo Badge ticking 39x -> 42x with crisp micro-bounce!
            step = min(3, max(0, int((fi - 28) // 6)))
            combo_cnt = 39 + step
            bounce_y = -2 if (step % 2 == 1 and (fi - 28) % 6 < 2) else 0
            combo_img = draw_combo_hud(world, combo_cnt)
            paste_alpha(frame, combo_img, (W - combo_img.width - 10 - slide_x, 10 + bounce_y), hud_alpha * 0.97)

        frames.append(frame.convert("RGB"))

    out_path = OUT_DIR / f"{world}_showcase.webp"
    frames[0].save(
        out_path,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=DUR_MS,
        loop=0,
        quality=76,
        method=4,
    )
    return out_path


def build_switcher_hero() -> Path:
    """Sleek animated 9-World Radial Quick-Switch Wheel hero showcase (720x405)."""
    W, H = 720, 405
    PER_WORLD = 7
    FRAMES = len(WORLD_ORDER) * PER_WORLD  # 63 frames (~4.5s loop)
    DUR_MS = 72

    # Preload dimmed wallpapers & real circular avatars
    wps: dict[str, Image.Image] = {}
    avs: dict[str, Image.Image] = {}
    for w in WORLD_ORDER:
        wp = Image.open(WORLDS_DIR / w / "assets" / f"{w}_wallpaper.png").convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
        # Subtle dark atmospheric veil so radial wheel pops crisply
        veil = Image.new("RGBA", (W, H), (8, 10, 15, 148))
        wp.alpha_composite(veil)
        wps[w] = wp

        av = Image.open(WORLDS_DIR / w / "assets" / "avatar.png").convert("RGBA").resize((60, 60), Image.Resampling.LANCZOS)
        # Circular alpha mask
        mask = Image.new("L", (60, 60), 0)
        ImageDraw.Draw(mask).ellipse([1, 1, 58, 58], fill=255)
        av.putalpha(mask)
        avs[w] = av

    cx, cy = W // 2, H // 2 + 4
    ring_r = 136

    f_top = get_font("sans_b", 10)
    f_title = get_font("serif_b", 19)
    f_tag = get_font("sans", 9)
    f_pill = get_font("mono_b", 9)

    frames: list[Image.Image] = []
    for fi in range(FRAMES):
        w_idx = fi // PER_WORLD
        sub_u = (fi % PER_WORLD) / PER_WORLD
        cur_w = WORLD_ORDER[w_idx]
        nxt_w = WORLD_ORDER[(w_idx + 1) % len(WORLD_ORDER)]
        st = ao.WORLD_UI_STYLES[cur_w]
        ac = argb_to_rgba(st["accent"])
        ac2 = argb_to_rgba(st["accent2"])

        # Smooth background crossfade near end of each world's slice
        if sub_u > 0.70:
            blend_u = ease_in_out((sub_u - 0.70) / 0.30)
            frame = Image.blend(wps[cur_w], wps[nxt_w], blend_u)
        else:
            frame = wps[cur_w].copy()

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Header badge
        d.text((W // 2, 19), "WIN11 THEME WORLDS  ·  9 NATIVE WORLDS  ·  0 MB BASE RAM", font=f_top, fill=(235, 240, 248, 225), anchor="mm")

        # Subtle orbital ring + rotating dashed glow
        d.ellipse([cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r], outline=(ac[0], ac[1], ac[2], 70), width=2)
        d.ellipse([cx - 76, cy - 76, cx + 76, cy + 76], fill=(10, 12, 18, 215), outline=(ac[0], ac[1], ac[2], 195), width=2)

        # Draw all 9 world medallions
        for i, wname in enumerate(WORLD_ORDER):
            ang = -math.pi / 2 + i * (math.tau / len(WORLD_ORDER))
            mx = int(cx + math.cos(ang) * ring_r)
            my = int(cy + math.sin(ang) * ring_r)
            is_sel = (i == w_idx)
            wst = ao.WORLD_UI_STYLES[wname]
            wac = argb_to_rgba(wst["accent"])

            if is_sel:
                # Glowing halo + connecting spoke to center
                pulse = 1.0 + 0.08 * math.sin(sub_u * math.tau)
                hr = int(38 * pulse)
                d.line([(cx + math.cos(ang) * 76, cy + math.sin(ang) * 76), (mx - math.cos(ang) * 34, my - math.sin(ang) * 34)], fill=(ac[0], ac[1], ac[2], 195), width=2)
                d.ellipse([mx - hr, my - hr, mx + hr, my + hr], fill=(ac[0], ac[1], ac[2], 62), outline=(ac[0], ac[1], ac[2], 245), width=2)
            else:
                d.ellipse([mx - 32, my - 32, mx + 32, my + 32], fill=(12, 14, 20, 180), outline=(wac[0], wac[1], wac[2], 105), width=1)

            ov.alpha_composite(avs[wname], (mx - 30, my - 30))

        # Center text inside medallion hub
        d.text((cx, cy - 16), WORLD_META[cur_w]["name"].replace(" World", "").upper(), font=f_title, fill=(248, 248, 250, 255), anchor="mm")
        d.text((cx, cy + 5), WORLD_META[cur_w]["tag"], font=f_tag, fill=(ac[0], ac[1], ac[2], 240), anchor="mm")
        d.rounded_rectangle([cx - 46, cy + 20, cx + 46, cy + 36], radius=8, fill=(ac[0], ac[1], ac[2], 45), outline=(ac[0], ac[1], ac[2], 170), width=1)
        d.text((cx, cy + 28), "CTRL + ALT + W", font=f_pill, fill=(240, 244, 248, 235), anchor="mm")

        # Bottom subtle Living Audio Horizon across hero
        frame.alpha_composite(ov)
        frame.alpha_composite(draw_audio_horizon(cur_w, fi, W, H + 12))
        frames.append(frame.convert("RGB"))

    out_path = OUT_DIR / "switcher_hero.webp"
    frames[0].save(
        out_path,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=DUR_MS,
        loop=0,
        quality=78,
        method=4,
    )
    return out_path


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    hero = build_switcher_hero()
    sz = hero.stat().st_size
    total_bytes += sz
    print(f"[OK] {hero.name:28s} {sz / 1024:6.1f} KB")
    for w in WORLD_ORDER:
        p = build_world_showcase(w)
        sz = p.stat().st_size
        total_bytes += sz
        print(f"[OK] {p.name:28s} {sz / 1024:6.1f} KB")
    print(f"[DONE] Total size: {total_bytes / (1024 * 1024):.2f} MB ({len(WORLD_ORDER) + 1} animated WebP showcases)")


if __name__ == "__main__":
    main()
