r"""
Generate complete assets for Worlds 8 & 9:
  - Sekiro: Ashina Ink & Sakura (worlds/sekiro/)
  - Elden Ring: Siofra Starlight & Grace (worlds/eldenring/)
Plus seamless quiet procedural ambient soundscapes (ambient_loop.wav) for ALL 9 worlds!
"""

import json
import math
from pathlib import Path
import random
import struct
import sys
import wave
from PIL import Image, ImageDraw, ImageFilter

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from generate_themes import (
    rot_pt,
    save_theme,
    build_cur_bytes,
    build_ani_bytes,
    generic_resize,
    generic_move,
    generic_cross,
    generic_no,
    generic_pen,
)
from generate_sounds import write_wav, synth_tone, mix_at, synth_filtered_whoosh, SR

ICO_SIZES = [(16, 16), (32, 32), (48, 48), (256, 256)]

# =============================================================================
#  WORLD 8: SEKIRO (Sumi-e Ink + Pale Sakura Pink + Vermilion + Forged Steel)
# =============================================================================
SK_INK = (18, 17, 20, 255)          # #121114
SK_DARK = (9, 8, 11, 255)
SK_STEEL = (232, 228, 224, 255)     # Forged Kusabimaru edge
SK_WASHI = (240, 230, 210, 255)     # #F0E6D2
SK_SAKURA = (232, 155, 174, 255)    # #E89BAE
SK_VERMILION = (224, 70, 58, 255)   # #E0463A
SK_DEFLECT = (255, 220, 128, 255)   # Golden katana deflect spark
SK_GLOW = (224, 70, 58, 155)
SK_GLOW_HOT = (255, 215, 110, 235)


def draw_kusabimaru(img: Image.Image, cx: float, cy: float, scale: float, angle: float = -30.0, deflect: bool = False):
    """Minimalist curved Kusabimaru katana blade-tip with vermilion hilt wrap & sakura glint."""
    S = img.size[0]
    sc = scale * (0.94 if deflect else 1.0)

    def T(lx, ly):
        return rot_pt(cx + lx * sc, cy + ly * sc, cx, cy, angle)

    # Graceful slightly-curved katana blade silhouette
    blade = [
        T(0.0, -1.86),
        T(0.30, -1.12),
        T(0.40, 0.42),
        T(0.18, 0.78),
        T(0.24, 1.48),
        T(0.0, 1.62),
        T(-0.24, 1.48),
        T(-0.18, 0.78),
        T(-0.32, 0.42),
        T(-0.22, -1.05),
    ]
    edge_half = [T(0.0, -1.86), T(0.30, -1.12), T(0.40, 0.42), T(0.04, 0.72), T(0.0, -1.86)]
    spine_half = [T(0.0, -1.86), T(0.04, 0.72), T(-0.32, 0.42), T(-0.22, -1.05)]
    tsuba = [T(-0.48, 0.68), T(0.48, 0.68), T(0.44, 0.84), T(-0.44, 0.84)]
    hilt = [T(-0.20, 0.84), T(0.20, 0.84), T(0.22, 1.48), T(0.0, 1.60), T(-0.22, 1.48)]

    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.polygon(blade, fill=SK_GLOW_HOT if deflect else SK_GLOW)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(1.8, sc * (0.28 if deflect else 0.14)))))

    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.polygon(blade, fill=SK_DARK)
    bd.line(blade + [blade[0]], fill=SK_DARK, width=max(5, int(sc * 0.24)), joint="curve")
    bd.polygon(edge_half, fill=SK_DEFLECT if deflect else SK_STEEL)
    bd.polygon(spine_half, fill=(58, 56, 66, 255))
    bd.line([T(0.0, -1.84), T(0.28, -1.10), T(0.38, 0.40)], fill=(255, 255, 255, 255), width=max(2, int(sc * 0.08)))
    # Tsuba guard + vermilion cord-wrapped hilt
    bd.polygon(tsuba, fill=SK_DEFLECT if deflect else SK_SAKURA, outline=SK_DARK)
    bd.polygon(hilt, fill=SK_VERMILION, outline=SK_DARK)
    # Diamond cord-wrap inlays
    for ly in (1.02, 1.26):
        bd.line([T(-0.16, ly), T(0.16, ly + 0.10)], fill=SK_INK, width=max(2, int(sc * 0.07)))

    if deflect:
        # Crisp golden katana deflect cross-spark at tip!
        tx, ty = T(0.0, -1.42)
        for deg in (-35, 35, 90, 0):
            a = math.radians(deg)
            ln = 0.62 * sc
            bd.line([(tx - math.cos(a) * ln, ty - math.sin(a) * ln), (tx + math.cos(a) * ln, ty + math.sin(a) * ln)],
                    fill=SK_DEFLECT, width=max(2, int(sc * 0.10)))

    img.alpha_composite(body)


def sekiro_normal(size: int, deflect: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.46 * S, 0.50 * S, 0.25 * S, -32.0
    draw_kusabimaru(img, cx, cy, scale, angle=ang, deflect=deflect)
    tx, ty = rot_pt(cx, cy - 1.86 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def sekiro_link_frame(size: int, idx: int = 0, total: int = 12, deflect: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    phase = (idx / total) * math.tau
    cx, cy = 0.50 * S, 0.53 * S
    # 5 drifting sakura petals orbiting upright Kusabimaru tip
    d = ImageDraw.Draw(img)
    r_orb = (0.31 if not deflect else 0.25) * S
    for k in range(5):
        a = phase + k * (math.tau / 5.0)
        px, py = cx + math.cos(a) * r_orb, cy + math.sin(a) * r_orb
        pr = 0.055 * S
        col = SK_DEFLECT if deflect else (SK_SAKURA if k % 2 == 0 else SK_VERMILION)
        d.ellipse([px - pr, py - pr * 0.72, px + pr, py + pr * 0.72], fill=col, outline=SK_DARK, width=max(2, int(0.018 * S)))
    scale = 0.21 * S
    draw_kusabimaru(img, cx, cy, scale, angle=0.0, deflect=deflect)
    tx, ty = cx, cy - 1.86 * scale
    return img.resize((size, size), Image.Resampling.LANCZOS), (round(tx / ss), max(0, round(ty / ss)))


def sekiro_beam(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 0.5 * S
    w_out, w_in = max(4, int(0.08 * S)), max(2, int(0.036 * S))
    d.line([(cx, 0.12 * S), (cx, 0.88 * S)], fill=SK_DARK, width=w_out)
    d.line([(cx - 0.13 * S, 0.12 * S), (cx + 0.13 * S, 0.12 * S)], fill=SK_DARK, width=w_out)
    d.line([(cx - 0.13 * S, 0.88 * S), (cx + 0.13 * S, 0.88 * S)], fill=SK_DARK, width=w_out)
    d.line([(cx, 0.12 * S), (cx, 0.88 * S)], fill=SK_SAKURA, width=w_in)
    d.line([(cx - 0.12 * S, 0.12 * S), (cx + 0.12 * S, 0.12 * S)], fill=SK_WASHI, width=w_in)
    d.line([(cx - 0.12 * S, 0.88 * S), (cx + 0.12 * S, 0.88 * S)], fill=SK_WASHI, width=w_in)
    r = 0.055 * S
    d.ellipse([cx - r, 0.5 * S - r, cx + r, 0.5 * S + r], fill=SK_VERMILION, outline=SK_DARK)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def sekiro_busy_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx = cy = 0.5 * S
    phase = (idx / total) * math.tau
    d = ImageDraw.Draw(img)
    r = 0.36 * S
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=SK_DARK, width=max(7, int(0.085 * S)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=SK_VERMILION, width=max(3, int(0.04 * S)))
    for k in range(5):
        a = phase + k * (math.tau / 5.0)
        px, py = cx + math.cos(a) * r, cy + math.sin(a) * r
        pr = 0.07 * S
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=SK_SAKURA, outline=SK_DARK, width=2)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def sekiro_working_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.39 * S, 0.20 * S, -32.0
    draw_kusabimaru(img, cx, cy, scale, angle=ang, deflect=False)
    rcx, rcy, rr = 0.74 * S, 0.74 * S, 0.16 * S
    phase = (idx / total) * math.tau
    d = ImageDraw.Draw(img)
    d.ellipse([rcx - rr, rcy - rr, rcx + rr, rcy + rr], outline=SK_DARK, width=max(5, int(0.06 * S)))
    d.ellipse([rcx - rr, rcy - rr, rcx + rr, rcy + rr], outline=SK_SAKURA, width=max(2, int(0.03 * S)))
    px, py = rcx + math.cos(phase) * rr, rcy + math.sin(phase) * rr
    d.ellipse([px - 0.045 * S, py - 0.045 * S, px + 0.045 * S, py + 0.045 * S], fill=SK_VERMILION)
    tx, ty = rot_pt(cx, cy - 1.86 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def sekiro_help(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.40 * S, 0.20 * S, -32.0
    draw_kusabimaru(img, cx, cy, scale, angle=ang)
    d = ImageDraw.Draw(img)
    qx, qy, r = 0.74 * S, 0.70 * S, 0.15 * S
    d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=SK_INK, outline=SK_SAKURA, width=max(2, int(0.03 * S)))
    d.arc([qx - r * 0.45, qy - r * 0.65, qx + r * 0.45, qy + r * 0.15], start=190, end=70, fill=SK_WASHI, width=max(2, int(0.035 * S)))
    d.line([(qx, qy + r * 0.08), (qx, qy + r * 0.28)], fill=SK_WASHI, width=max(2, int(0.035 * S)))
    dr = max(2, int(0.028 * S))
    d.ellipse([qx - dr, qy + r * 0.48 - dr, qx + dr, qy + r * 0.48 + dr], fill=SK_VERMILION)
    tx, ty = rot_pt(cx, cy - 1.86 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


# =============================================================================
#  WORLD 9: ELDEN RING (Siofra Teal-Indigo + Starlight Mint + Grace Gold)
# =============================================================================
ER_VOID = (10, 23, 31, 255)         # #0A171F
ER_DARK = (5, 11, 16, 255)
ER_MINT = (127, 216, 190, 255)      # #7FD8BE
ER_MINT_HI = (206, 250, 236, 255)
ER_GOLD = (232, 201, 122, 255)      # #E8C97A
ER_FLARE = (255, 245, 204, 255)
ER_GLOW = (127, 216, 190, 165)
ER_GLOW_HOT = (232, 201, 122, 235)


def draw_grace_spear(img: Image.Image, cx: float, cy: float, scale: float, angle: float = -30.0, bloom: bool = False):
    """Ethereal Elden Ring Dark Moon / Guidance of Grace celestial spear pointer."""
    S = img.size[0]
    sc = scale * (0.94 if bloom else 1.0)

    def T(lx, ly):
        return rot_pt(cx + lx * sc, cy + ly * sc, cx, cy, angle)

    spear = [
        T(0.0, -1.86),
        T(0.56, -0.35),
        T(0.92, 0.34),
        T(0.32, 0.44),
        T(0.0, 1.56),
        T(-0.32, 0.44),
        T(-0.92, 0.34),
        T(-0.56, -0.35),
    ]
    inner_flame = [T(0.0, -1.24), T(0.28, -0.10), T(0.0, 0.92), T(-0.28, -0.10)]

    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.polygon(spear, fill=ER_GLOW_HOT if bloom else ER_GLOW)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(1.8, sc * (0.30 if bloom else 0.16)))))

    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.polygon(spear, fill=ER_DARK)
    bd.line(spear + [spear[0]], fill=ER_DARK, width=max(5, int(sc * 0.24)), joint="curve")
    # Left starlight facet, right deep teal facet
    bd.polygon([T(0.0, -1.82), T(0.0, 1.50), T(-0.30, 0.42), T(-0.88, 0.32), T(-0.54, -0.34)], fill=ER_MINT_HI if bloom else ER_MINT)
    bd.polygon([T(0.0, -1.82), T(0.54, -0.34), T(0.88, 0.32), T(0.30, 0.42), T(0.0, 1.50)], fill=(38, 86, 94, 255))
    # Luminous Site of Grace golden flame core
    bd.polygon(inner_flame, fill=ER_FLARE if bloom else ER_GOLD, outline=ER_DARK)
    # Tiny cross-runes across shaft
    bd.line([T(-0.48, -0.10), T(0.48, -0.10)], fill=ER_FLARE if bloom else ER_GOLD, width=max(2, int(sc * 0.08)))

    if bloom:
        tx, ty = T(0.0, -1.25)
        r = 0.48 * sc
        bd.ellipse([tx - r, ty - r, tx + r, ty + r], outline=ER_FLARE, width=max(2, int(sc * 0.09)))

    img.alpha_composite(body)


def eldenring_normal(size: int, bloom: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.46 * S, 0.50 * S, 0.25 * S, -30.0
    draw_grace_spear(img, cx, cy, scale, angle=ang, bloom=bloom)
    tx, ty = rot_pt(cx, cy - 1.86 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def eldenring_link_frame(size: int, idx: int = 0, total: int = 12, bloom: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    phase = (idx / total) * math.tau
    cx, cy = 0.50 * S, 0.52 * S
    d = ImageDraw.Draw(img)
    r1 = (0.32 if not bloom else 0.27) * S
    d.ellipse([cx - r1, cy - r1, cx + r1, cy + r1], outline=ER_DARK, width=max(6, int(0.055 * S)))
    d.ellipse([cx - r1, cy - r1, cx + r1, cy + r1], outline=ER_FLARE if bloom else ER_GOLD, width=max(2, int(0.025 * S)))
    # Orbiting starlight-mint motes
    for k in range(3):
        a = phase + k * (math.tau / 3.0)
        px, py = cx + math.cos(a) * r1, cy + math.sin(a) * r1
        pr = 0.045 * S
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=ER_MINT_HI, outline=ER_DARK, width=2)
    scale = 0.20 * S
    draw_grace_spear(img, cx, cy, scale, angle=0.0, bloom=bloom)
    tx, ty = cx, cy - 1.86 * scale
    return img.resize((size, size), Image.Resampling.LANCZOS), (round(tx / ss), max(0, round(ty / ss)))


def eldenring_beam(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 0.5 * S
    w_out, w_in = max(4, int(0.08 * S)), max(2, int(0.036 * S))
    d.line([(cx, 0.12 * S), (cx, 0.88 * S)], fill=ER_DARK, width=w_out)
    d.line([(cx - 0.13 * S, 0.12 * S), (cx + 0.13 * S, 0.12 * S)], fill=ER_DARK, width=w_out)
    d.line([(cx - 0.13 * S, 0.88 * S), (cx + 0.13 * S, 0.88 * S)], fill=ER_DARK, width=w_out)
    d.line([(cx, 0.12 * S), (cx, 0.88 * S)], fill=ER_GOLD, width=w_in)
    d.line([(cx - 0.12 * S, 0.12 * S), (cx + 0.12 * S, 0.12 * S)], fill=ER_MINT_HI, width=w_in)
    d.line([(cx - 0.12 * S, 0.88 * S), (cx + 0.12 * S, 0.88 * S)], fill=ER_MINT_HI, width=w_in)
    r = 0.055 * S
    d.polygon([(cx, 0.5 * S - r), (cx + r * 0.8, 0.5 * S), (cx, 0.5 * S + r), (cx - r * 0.8, 0.5 * S)], fill=ER_GOLD, outline=ER_DARK)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def eldenring_busy_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx = cy = 0.5 * S
    phase = (idx / total) * math.tau
    d = ImageDraw.Draw(img)
    r = 0.36 * S
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ER_DARK, width=max(7, int(0.08 * S)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ER_GOLD, width=max(3, int(0.036 * S)))
    # Interlocking inner runic ring
    ox = math.cos(phase) * 0.08 * S
    oy = math.sin(phase) * 0.08 * S
    r2 = 0.22 * S
    d.ellipse([cx + ox - r2, cy + oy - r2, cx + ox + r2, cy + oy + r2], outline=ER_MINT, width=max(3, int(0.034 * S)))
    d.line([(cx, cy - r), (cx, cy + r)], fill=ER_FLARE, width=max(2, int(0.025 * S)))
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def eldenring_working_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.39 * S, 0.20 * S, -30.0
    draw_grace_spear(img, cx, cy, scale, angle=ang, bloom=False)
    rcx, rcy, rr = 0.74 * S, 0.74 * S, 0.16 * S
    phase = (idx / total) * math.tau
    d = ImageDraw.Draw(img)
    d.ellipse([rcx - rr, rcy - rr, rcx + rr, rcy + rr], outline=ER_DARK, width=max(5, int(0.06 * S)))
    d.ellipse([rcx - rr, rcy - rr, rcx + rr, rcy + rr], outline=ER_GOLD, width=max(2, int(0.03 * S)))
    px, py = rcx + math.cos(phase) * rr, rcy + math.sin(phase) * rr
    d.ellipse([px - 0.045 * S, py - 0.045 * S, px + 0.045 * S, py + 0.045 * S], fill=ER_MINT_HI)
    tx, ty = rot_pt(cx, cy - 1.86 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def eldenring_help(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.40 * S, 0.20 * S, -30.0
    draw_grace_spear(img, cx, cy, scale, angle=ang)
    d = ImageDraw.Draw(img)
    qx, qy, r = 0.74 * S, 0.70 * S, 0.15 * S
    d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=ER_VOID, outline=ER_GOLD, width=max(2, int(0.03 * S)))
    d.arc([qx - r * 0.45, qy - r * 0.65, qx + r * 0.45, qy + r * 0.15], start=190, end=70, fill=ER_MINT_HI, width=max(2, int(0.035 * S)))
    d.line([(qx, qy + r * 0.08), (qx, qy + r * 0.28)], fill=ER_MINT_HI, width=max(2, int(0.035 * S)))
    dr = max(2, int(0.028 * S))
    d.ellipse([qx - dr, qy + r * 0.48 - dr, qx + dr, qy + r * 0.48 + dr], fill=ER_GOLD)
    tx, ty = rot_pt(cx, cy - 1.86 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def build_breathing_normal(world: str, draw_fn, glow_rgba):
    """Create subtle 10-frame multi-size (32/48) breathing normal.ani for crisp living cursor."""
    from PIL import ImageEnhance
    base_pair = [draw_fn(sz) for sz in (32, 48)]
    ani_frames = []
    for i in range(10):
        pulse = 0.5 + 0.5 * math.sin((i / 10.0) * math.tau)
        multi = []
        for base_img, hot in base_pair:
            im = ImageEnhance.Brightness(base_img).enhance(1.0 + 0.14 * pulse)
            if pulse > 0.08:
                w, h = im.size
                alpha = base_img.split()[3]
                tint = Image.new("RGBA", (w, h), (*glow_rgba[:3], 255))
                tint.putalpha(alpha.point(lambda a: int(a * 0.24 * pulse)))
                halo = tint.filter(ImageFilter.GaussianBlur(radius=max(1.0, w * 0.04)))
                out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                out.alpha_composite(halo)
                out.alpha_composite(im)
                im = out
            multi.append((im, hot))
        ani_frames.append(build_cur_bytes(multi))
    ani_path = WORLDS_DIR / world / "cursors" / "normal.ani"
    ani_path.write_bytes(build_ani_bytes(ani_frames, jiffies=8))


def generate_souls_cursors():
    # SEKIRO
    sk_dir = WORLDS_DIR / "sekiro" / "cursors"
    save_theme(
        "sekiro",
        static_specs=[
            ("normal.cur", lambda sz: sekiro_normal(sz, deflect=False)),
            ("normal_click.cur", lambda sz: sekiro_normal(sz, deflect=True)),
            ("link_click.cur", lambda sz: sekiro_link_frame(sz, 0, 12, deflect=True)),
            ("beam.cur", sekiro_beam),
            ("cross.cur", lambda sz: generic_cross(sz, SK_DARK, SK_WASHI, SK_VERMILION)),
            ("help.cur", sekiro_help),
            ("no.cur", lambda sz: generic_no(sz, SK_DARK, SK_VERMILION, SK_WASHI)),
            ("ns.cur", lambda sz: generic_resize(sz, 0, SK_DARK, SK_WASHI, SK_SAKURA)),
            ("ew.cur", lambda sz: generic_resize(sz, 90, SK_DARK, SK_WASHI, SK_SAKURA)),
            ("nwse.cur", lambda sz: generic_resize(sz, -45, SK_DARK, SK_WASHI, SK_SAKURA)),
            ("nesw.cur", lambda sz: generic_resize(sz, 45, SK_DARK, SK_WASHI, SK_SAKURA)),
            ("move.cur", lambda sz: generic_move(sz, SK_DARK, SK_WASHI, SK_SAKURA, SK_VERMILION)),
            ("up.cur", lambda sz: sekiro_link_frame(sz, 0, 12, deflect=False)),
            ("pen.cur", lambda sz: generic_pen(sz, SK_DARK, SK_STEEL, SK_VERMILION, SK_SAKURA)),
        ],
        ani_specs=[
            ("link.ani", lambda sz, i, n: sekiro_link_frame(sz, i, n, deflect=False), 5),
            ("busy.ani", sekiro_busy_frame, 5),
            ("working.ani", sekiro_working_frame, 5),
        ],
    )
    build_breathing_normal("sekiro", lambda sz: sekiro_normal(sz, False), SK_SAKURA)
    Image.open(sk_dir / "preview.png").convert("RGBA").resize((128, 62), Image.Resampling.LANCZOS).save(sk_dir / "preview_sm.png", "PNG", optimize=True)

    # ELDEN RING
    er_dir = WORLDS_DIR / "eldenring" / "cursors"
    save_theme(
        "eldenring",
        static_specs=[
            ("normal.cur", lambda sz: eldenring_normal(sz, bloom=False)),
            ("normal_click.cur", lambda sz: eldenring_normal(sz, bloom=True)),
            ("link_click.cur", lambda sz: eldenring_link_frame(sz, 0, 12, bloom=True)),
            ("beam.cur", eldenring_beam),
            ("cross.cur", lambda sz: generic_cross(sz, ER_DARK, ER_MINT_HI, ER_GOLD)),
            ("help.cur", eldenring_help),
            ("no.cur", lambda sz: generic_no(sz, ER_DARK, ER_GOLD, ER_MINT_HI)),
            ("ns.cur", lambda sz: generic_resize(sz, 0, ER_DARK, ER_MINT_HI, ER_GOLD)),
            ("ew.cur", lambda sz: generic_resize(sz, 90, ER_DARK, ER_MINT_HI, ER_GOLD)),
            ("nwse.cur", lambda sz: generic_resize(sz, -45, ER_DARK, ER_MINT_HI, ER_GOLD)),
            ("nesw.cur", lambda sz: generic_resize(sz, 45, ER_DARK, ER_MINT_HI, ER_GOLD)),
            ("move.cur", lambda sz: generic_move(sz, ER_DARK, ER_MINT_HI, ER_GOLD, ER_MINT)),
            ("up.cur", lambda sz: eldenring_link_frame(sz, 0, 12, bloom=False)),
            ("pen.cur", lambda sz: generic_pen(sz, ER_DARK, ER_MINT_HI, ER_GOLD, ER_MINT)),
        ],
        ani_specs=[
            ("link.ani", lambda sz, i, n: eldenring_link_frame(sz, i, n, bloom=False), 5),
            ("busy.ani", eldenring_busy_frame, 5),
            ("working.ani", eldenring_working_frame, 5),
        ],
    )
    build_breathing_normal("eldenring", lambda sz: eldenring_normal(sz, False), ER_GOLD)
    Image.open(er_dir / "preview.png").convert("RGBA").resize((128, 62), Image.Resampling.LANCZOS).save(er_dir / "preview_sm.png", "PNG", optimize=True)
    print("Generated Sekiro & Elden Ring 18-cursor packs!")


# =============================================================================
#  ICONS & AVATARS FOR SEKIRO & ELDEN RING
# =============================================================================
SOULS_PALETTES = {
    "sekiro": {
        "dir": WORLDS_DIR / "sekiro" / "icons",
        "folder_name": "folder_sekiro.ico",
        "bg": (18, 17, 20, 255),
        "mid": (32, 29, 36, 255),
        "hi": (52, 46, 56, 255),
        "rim": (240, 230, 210, 255),
        "rim_dim": (166, 154, 148, 255),
        "accent": (224, 70, 58, 255),
        "accent_bright": (244, 184, 196, 255),
        "glow_rgb": (232, 155, 174),
    },
    "eldenring": {
        "dir": WORLDS_DIR / "eldenring" / "icons",
        "folder_name": "folder_eldenring.ico",
        "bg": (10, 23, 31, 255),
        "mid": (18, 38, 50, 255),
        "hi": (30, 60, 74, 255),
        "rim": (214, 244, 234, 255),
        "rim_dim": (127, 178, 166, 255),
        "accent": (232, 201, 122, 255),
        "accent_bright": (255, 238, 178, 255),
        "glow_rgb": (127, 216, 190),
    },
}


def draw_souls_emblem(img: Image.Image, world: str, cx: float, cy: float, s: float, glow_alpha: int = 180):
    p = SOULS_PALETTES[world]
    S = img.size[0]
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([cx - s, cy - s, cx + s, cy + s], fill=(*p["glow_rgb"], glow_alpha))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(2.0, s * 0.24))))
    d = ImageDraw.Draw(img)

    if world == "sekiro":
        # 5-petal stylized Sakura Blossom + Crimson Katana Slash!
        for k in range(5):
            a = math.radians(-90 + k * 72)
            px, py = cx + math.cos(a) * s * 0.62, cy + math.sin(a) * s * 0.62
            r = s * 0.42
            d.ellipse([px - r, py - r, px + r, py + r], fill=p["accent_bright"], outline=p["bg"], width=max(2, int(s * 0.06)))
        rc = s * 0.24
        d.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=p["accent"], outline=p["rim"], width=max(2, int(s * 0.05)))
        # Crisp diagonal steel katana cut across blossom
        d.line([(cx - s * 1.15, cy + s * 0.95), (cx + s * 1.15, cy - s * 0.95)], fill=p["rim"], width=max(3, int(s * 0.13)))
        d.line([(cx - s * 1.05, cy + s * 0.85), (cx + s * 1.05, cy - s * 0.85)], fill=p["accent"], width=max(2, int(s * 0.06)))
    else:
        # Interlocking Golden Elden Ring Great Rune + Starlight Mint Arc + Grace Flame
        w_ring = max(3, int(s * 0.12))
        r = s * 0.66
        d.ellipse([cx - r, cy - r * 1.10, cx + r, cy + r * 0.90], outline=p["accent"], width=w_ring)
        d.ellipse([cx - r * 0.82, cy - r * 0.55, cx + r * 0.82, cy + r * 1.10], outline=(127, 216, 190, 255), width=max(2, int(s * 0.09)))
        d.line([(cx, cy - s * 1.18), (cx, cy + s * 1.18)], fill=p["accent_bright"], width=w_ring)
        # Grace diamond flame at center
        fl = [(cx, cy - s * 0.42), (cx + s * 0.24, cy), (cx, cy + s * 0.42), (cx - s * 0.24, cy)]
        d.polygon(fl, fill=p["accent_bright"], outline=p["bg"])


def generate_souls_icons_and_avatars():
    import generate_all_icons as gai
    # Register Sekiro & Elden Ring temporarily into generate_all_icons so all 9 icon renderers work identically!
    orig_draw = gai.draw_emblem

    def patched_draw(img, theme, cx, cy, s, glow_alpha=160):
        if theme in SOULS_PALETTES:
            draw_souls_emblem(img, theme, cx, cy, s, glow_alpha)
        else:
            orig_draw(img, theme, cx, cy, s, glow_alpha)

    gai.draw_emblem = patched_draw
    for w, pal in SOULS_PALETTES.items():
        gai.PALETTES[w] = pal
        out_dir = pal["dir"]
        out_dir.mkdir(parents=True, exist_ok=True)
        icons = {
            "recycle_empty.ico": gai.render_recycle(w, full=False),
            "recycle_full.ico": gai.render_recycle(w, full=True),
            "this_pc.ico": gai.render_this_pc(w),
            "user_folder.ico": gai.render_user_folder(w),
            "network.ico": gai.render_network(w),
            pal["folder_name"]: gai.render_folder(w, "main"),
            "folder_downloads.ico": gai.render_folder(w, "downloads"),
            "folder_documents.ico": gai.render_folder(w, "documents"),
            "folder_pictures.ico": gai.render_folder(w, "pictures"),
        }
        for name, im in icons.items():
            im.save(out_dir / name, format="ICO", sizes=ICO_SIZES)

        # Preview sheet
        sheet = Image.new("RGBA", (9 * 100 + 20, 120), (14, 15, 20, 255))
        for idx, im in enumerate(icons.values()):
            sheet.alpha_composite(im.resize((84, 84), Image.Resampling.LANCZOS), (18 + idx * 100, 18))
        sheet.save(out_dir / "preview_icons.png", "PNG", optimize=True)

        # 512x512 + 56x56 circular avatar
        S = 512
        av = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(av)
        d.ellipse([14, 14, S - 14, S - 14], fill=pal["bg"], outline=pal["rim"], width=10)
        d.ellipse([36, 36, S - 36, S - 36], fill=pal["mid"], outline=pal["accent"], width=6)
        d.ellipse([54, 54, S - 54, S - 54], fill=pal["bg"], outline=pal["hi"], width=3)
        draw_souls_emblem(av, w, S / 2, S / 2, 118, glow_alpha=210)
        av.save(WORLDS_DIR / w / "assets" / "avatar.png", "PNG", optimize=True)
        av.resize((56, 56), Image.Resampling.LANCZOS).save(WORLDS_DIR / w / "assets" / "avatar_sm.png", "PNG", optimize=True)
    print("Generated Sekiro & Elden Ring icons + circular avatars!")


# =============================================================================
#  BROWSER THEMES FOR SEKIRO & ELDEN RING (Clean, No button_background!)
# =============================================================================
def generate_souls_browser_themes():
    manifests = {
        "sekiro": {
            "manifest_version": 3,
            "version": "1.0",
            "name": "Sekiro World - Ashina Ink & Sakura",
            "description": "Minimalist sumi-e ink charcoal browser theme with pale sakura accents and Ashina moonlit new-tab art.",
            "theme": {
                "images": {"theme_ntp_background": "images/ntp_background.png"},
                "colors": {
                    "frame": [18, 17, 20],
                    "frame_inactive": [12, 11, 14],
                    "toolbar": [28, 25, 30],
                    "tab_text": [240, 230, 210],
                    "tab_background_text": [168, 156, 152],
                    "bookmark_text": [240, 230, 210],
                    "ntp_background": [18, 17, 20],
                    "ntp_text": [240, 230, 210],
                    "ntp_link": [244, 184, 196],
                    "omnibox_background": [14, 13, 16],
                    "omnibox_text": [240, 230, 210],
                },
                "tints": {"buttons": [0.96, 0.45, 0.78]},
                "properties": {
                    "ntp_background_alignment": "center",
                    "ntp_background_repeat": "no-repeat",
                },
            },
        },
        "eldenring": {
            "manifest_version": 3,
            "version": "1.0",
            "name": "Elden Ring World - Siofra Starlight & Grace",
            "description": "Deep cosmic teal-indigo browser theme with starlight mint & Guidance of Grace gold accents.",
            "theme": {
                "images": {"theme_ntp_background": "images/ntp_background.png"},
                "colors": {
                    "frame": [10, 23, 31],
                    "frame_inactive": [7, 15, 22],
                    "toolbar": [16, 34, 46],
                    "tab_text": [226, 245, 238],
                    "tab_background_text": [132, 176, 168],
                    "bookmark_text": [226, 245, 238],
                    "ntp_background": [10, 23, 31],
                    "ntp_text": [226, 245, 238],
                    "ntp_link": [232, 201, 122],
                    "omnibox_background": [8, 18, 25],
                    "omnibox_text": [226, 245, 238],
                },
                "tints": {"buttons": [0.12, 0.58, 0.72]},
                "properties": {
                    "ntp_background_alignment": "center",
                    "ntp_background_repeat": "no-repeat",
                },
            },
        },
    }
    for w, data in manifests.items():
        p = WORLDS_DIR / w / "browser_theme" / "manifest.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("Generated Sekiro & Elden Ring browser themes!")


# =============================================================================
#  SYNTHESIZED SOUNDS FOR SEKIRO, ELDEN RING + 9 AMBIENT SOUNDSCAPES
# =============================================================================
def generate_souls_sounds():
    # SEKIRO: Metallic katana deflect, shinobi latch, perilous kanji gong, bamboo knock, katana sheath
    sk = WORLDS_DIR / "sekiro" / "sounds"
    # 1. Notify: Crisp katana deflect metallic clang + bright overtone shimmer!
    n = int(SR * 0.72)
    L, R = [0.0] * n, [0.0] * n
    clang = synth_tone(0.65, [(1180.0, 0.65, 7.5), (1790.0, 0.48, 9.0), (2640.0, 0.30, 12.0), (3910.0, 0.16, 16.0), (590.0, 0.28, 5.5)], attack=0.002)
    mix_at(L, R, clang[0], clang[1], 0.0)
    write_wav(sk / "notify.wav", L, R)

    # 2. Device Connect / Disconnect: Shinobi prosthetic metallic click + sakura bell
    n = int(SR * 0.62)
    c1 = synth_tone(0.24, [(660.0, 0.55, 11.0), (1320.0, 0.28, 14.0)], attack=0.002)
    c2 = synth_tone(0.42, [(990.0, 0.58, 6.2), (1980.0, 0.24, 9.0)], attack=0.002)
    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, c1[0], c1[1], 0.0)
    mix_at(L, R, c2[0], c2[1], 0.10)
    write_wav(sk / "device_connect.wav", L, R)

    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, c2[0], c2[1], 0.0)
    mix_at(L, R, c1[0], c1[1], 0.10)
    write_wav(sk / "device_disconnect.wav", L, R)

    # 3. Exclamation: Iconic Perilous Attack tense low shamisen/gong strike
    L, R = synth_tone(0.88, [(138.6, 0.80, 3.2), (277.2, 0.45, 4.5), (415.3, 0.24, 6.5), (92.5, 0.40, 2.8)], attack=0.004)
    write_wav(sk / "exclamation.wav", L, R)

    # 4. Error: Crisp Japanese bamboo hyoshigi double-clack
    n = int(SR * 0.45)
    L, R = [0.0] * n, [0.0] * n
    k1 = synth_tone(0.14, [(720.0, 0.65, 28.0), (1480.0, 0.30, 32.0)], attack=0.001)
    k2 = synth_tone(0.18, [(620.0, 0.65, 22.0), (1260.0, 0.28, 26.0)], attack=0.001)
    mix_at(L, R, k1[0], k1[1], 0.0)
    mix_at(L, R, k2[0], k2[1], 0.12)
    write_wav(sk / "error.wav", L, R)

    # 5. Recycle Bin Empty: Crisp katana sheath *shing* + breeze
    n = int(SR * 0.62)
    L, R = [0.0] * n, [0.0] * n
    sh = synth_filtered_whoosh(0.55, center_hz=1100.0, q_smooth=0.76)
    ring = synth_tone(0.35, [(1568.0, 0.24, 9.0), (2349.0, 0.14, 12.0)], attack=0.01)
    mix_at(L, R, sh[0], sh[1], 0.0)
    mix_at(L, R, ring[0], ring[1], 0.06)
    write_wav(sk / "recycle_empty.wav", L, R)

    # ELDEN RING: Site of Grace crystalline shimmer, celestial triad, cathedral toll, golden dissolve
    er = WORLDS_DIR / "eldenring" / "sounds"
    # 1. Notify: Haunting luminous Site of Grace chime (C#5 + G#5 + E6 shimmering swell)
    L, R = synth_tone(0.95, [(277.2, 0.45, 3.0), (554.4, 0.52, 3.4), (830.6, 0.38, 4.0), (1318.5, 0.22, 5.2), (1661.2, 0.12, 6.8)], attack=0.035, detune_r=0.004)
    write_wav(er / "notify.wav", L, R)

    # 2. Device Connect / Disconnect: Celestial Siofra starlight arpeggio
    n = int(SR * 0.80)
    g1 = synth_tone(0.45, [(415.3, 0.48, 5.0), (830.6, 0.24, 6.5)], attack=0.012)
    g2 = synth_tone(0.48, [(554.4, 0.50, 4.6), (1108.7, 0.22, 6.2)], attack=0.012)
    g3 = synth_tone(0.58, [(659.3, 0.56, 3.6), (1318.5, 0.24, 5.0)], attack=0.012)
    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, g1[0], g1[1], 0.0)
    mix_at(L, R, g2[0], g2[1], 0.09)
    mix_at(L, R, g3[0], g3[1], 0.18)
    write_wav(er / "device_connect.wav", L, R)

    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, g3[0], g3[1], 0.0)
    mix_at(L, R, g2[0], g2[1], 0.09)
    mix_at(L, R, g1[0], g1[1], 0.18)
    write_wav(er / "device_disconnect.wav", L, R)

    # 3. Exclamation: Deep Lands Between cathedral bell toll
    L, R = synth_tone(0.95, [(146.8, 0.72, 2.8), (220.0, 0.44, 3.6), (440.0, 0.18, 5.5), (73.4, 0.45, 2.5)], attack=0.018)
    write_wav(er / "exclamation.wav", L, R)

    # 4. Error: Muted hollow stone echo
    n = int(SR * 0.56)
    L, R = [0.0] * n, [0.0] * n
    e1 = synth_tone(0.24, [(196.0, 0.65, 9.5), (293.7, 0.25, 11.0)], attack=0.006)
    e2 = synth_tone(0.32, [(164.8, 0.70, 7.5), (246.9, 0.24, 9.5)], attack=0.006)
    mix_at(L, R, e1[0], e1[1], 0.0)
    mix_at(L, R, e2[0], e2[1], 0.14)
    write_wav(er / "error.wav", L, R)

    # 5. Recycle Bin Empty: Ethereal golden stardust dissolve
    L, R = synth_filtered_whoosh(0.72, center_hz=520.0, q_smooth=0.89)
    write_wav(er / "recycle_empty.wav", L, R)
    print("Synthesized Sekiro & Elden Ring sound schemes!")


def write_loop_wav(path: Path, samples: list[float], sr: int = 22050, max_gain: float = 0.13):
    """Write a quiet, seamless looping mono 16-bit WAV (tiny file size, zero click on loop)."""
    n = len(samples)
    # Cross-fade last 0.6s into first 0.6s for 100% seamless zero-click looping
    xf = min(int(sr * 0.6), n // 4)
    loop_len = n - xf
    out = [0.0] * loop_len
    for i in range(loop_len):
        if i < xf:
            u = i / xf
            out[i] = samples[i] * u + samples[loop_len + i] * (1.0 - u)
        else:
            out[i] = samples[i]
    peak = max((abs(x) for x in out), default=1e-6)
    scale = max_gain / max(peak, 1e-6)
    frames = bytearray()
    for x in out:
        iv = max(-32767, min(32767, int(x * scale * 32767)))
        frames.extend(struct.pack("<h", iv))
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))


def generate_all_ambient_loops():
    """Synthesize subtle 7-second procedural ambient beds for all 9 worlds (OFF by default, tray toggle)."""
    sr = 22050
    dur = 7.6  # 7.0s seamless loop after 0.6s crossfade
    n = int(sr * dur)

    specs = {
        # (seed, lp_alpha, mod_hz, drone_freqs, crackle_prob)
        "berserk":     (11, 0.965, 0.28, [(55.0, 0.35), (82.4, 0.22)], 0.0005),
        "winter":      (22, 0.940, 0.35, [(293.7, 0.08), (440.0, 0.05)], 0.0),
        "doom":        (33, 0.975, 0.18, [(61.7, 0.45), (92.5, 0.30), (123.5, 0.18)], 0.0),
        "daredevil":   (44, 0.780, 0.22, [(73.4, 0.10)], 0.0012),             # Gentle steady rain
        "tva":         (55, 0.960, 0.50, [(120.0, 0.32), (180.0, 0.18), (360.0, 0.08)], 0.0),
        "onepiece":    (66, 0.935, 0.22, [(196.0, 0.12), (293.7, 0.08)], 0.0), # Ocean breeze swell
        "inscryption": (77, 0.955, 0.30, [(65.4, 0.16)], 0.0022),             # Cozy cabin hearth crackle
        "sekiro":      (88, 0.950, 0.26, [(146.8, 0.14), (220.0, 0.10)], 0.0003),
        "eldenring":   (99, 0.970, 0.20, [(138.6, 0.28), (207.7, 0.22), (277.2, 0.14), (415.3, 0.08)], 0.0),
    }

    for world, (seed, lp_a, mod_hz, drones, crackle_p) in specs.items():
        rng = random.Random(seed)
        buf = [0.0] * n
        lp = 0.0
        lp2 = 0.0
        for i in range(n):
            t = i / sr
            noise = rng.uniform(-1.0, 1.0)
            lp = lp * lp_a + noise * (1.0 - lp_a)
            lp2 = lp2 * 0.92 + lp * 0.08
            swell = 0.65 + 0.35 * math.sin(math.tau * mod_hz * t)
            v = lp2 * swell
            for f, amp in drones:
                v += amp * 0.18 * math.sin(math.tau * f * t)
            if crackle_p > 0.0 and rng.random() < crackle_p:
                v += rng.uniform(-0.55, 0.55)
            buf[i] = v
        write_loop_wav(WORLDS_DIR / world / "sounds" / "ambient_loop.wav", buf, sr=sr, max_gain=0.11)
    print("Synthesized quiet seamless ambient_loop.wav soundscapes for all 9 worlds!")


if __name__ == "__main__":
    generate_souls_cursors()
    generate_souls_icons_and_avatars()
    generate_souls_browser_themes()
    generate_souls_sounds()
    generate_all_ambient_loops()
