r"""
Generate complete 17-cursor packs (all 15 Windows styles + normal_click.cur + link_click.cur,
multi-resolution 32x32 and 48x48 + animated .ani) for Worlds 3, 4, and 5:
  - themes/doom/       (Latveria / Arcane-Tech Sovereign)
  - themes/daredevil/  (Hell's Kitchen / Radar Sense)
  - themes/tva/        (Brutalist Retro-Sci-Fi / Sacred Timeline)
"""

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

from generate_themes import (
    rot_pt,
    save_theme,
    generic_resize,
    generic_move,
    generic_cross,
    generic_no,
    generic_pen,
)

# =============================================================================
#  WORLD 3: DOOM (Gunmetal + Brushed Steel + Latverian Emerald)
# =============================================================================
D_GUNMETAL = (16, 20, 18, 255)
D_DARK = (9, 12, 10, 255)
D_STEEL = (184, 194, 188, 255)      # #B8C2BC
D_STEEL_HI = (232, 240, 235, 255)
D_EMERALD = (31, 138, 76, 255)      # #1F8A4C
D_PLASMA = (46, 204, 113, 255)      # #2ECC71
D_FLARE = (176, 255, 208, 255)
D_GLOW = (31, 138, 76, 170)
D_GLOW_HOT = (46, 204, 113, 235)


def draw_doom_chevron(img: Image.Image, cx: float, cy: float, scale: float, angle: float = -28.0, flare: bool = False):
    S = img.size[0]
    sc = scale * (0.94 if flare else 1.0)

    def T(lx, ly):
        return rot_pt(cx + lx * sc, cy + ly * sc, cx, cy, angle)

    # Sharp angular brushed-steel gauntlet chevron
    outer = [
        T(0.0, -1.78),
        T(0.92, 0.56),
        T(0.46, 0.34),
        T(0.26, 1.38),
        T(0.0, 1.08),
        T(-0.26, 1.38),
        T(-0.46, 0.34),
        T(-0.92, 0.56),
    ]
    left_plate = [T(0.0, -1.74), T(0.0, 1.04), T(-0.24, 1.30), T(-0.44, 0.30), T(-0.88, 0.50)]
    right_plate = [T(0.0, -1.74), T(0.88, 0.50), T(0.44, 0.30), T(0.24, 1.30), T(0.0, 1.04)]
    slit = [T(0.0, -1.20), T(0.18, -0.10), T(0.0, 0.86), T(-0.18, -0.10)]

    # Emerald arcane glow
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.polygon(outer if flare else slit, fill=D_GLOW_HOT if flare else D_GLOW)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(1.8, sc * (0.28 if flare else 0.16))))
    img.alpha_composite(glow)

    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    w_out = max(5, int(sc * 0.24))
    bd.polygon(outer, fill=D_DARK)
    bd.line(outer + [outer[0]], fill=D_DARK, width=w_out, joint="curve")

    # Faceted brushed-steel plates
    bd.polygon(left_plate, fill=D_STEEL_HI if flare else D_STEEL)
    bd.polygon(right_plate, fill=(88, 98, 92, 255))
    bd.line([T(0.0, -1.76), T(-0.90, 0.54)], fill=D_STEEL_HI, width=max(2, int(sc * 0.09)))
    bd.line([T(0.0, -1.76), T(0.90, 0.54)], fill=D_STEEL, width=max(2, int(sc * 0.07)))

    # Recessed emerald slit (blazes bright plasma on click flare)
    bd.polygon(slit, fill=D_DARK)
    slit_in = [T(0.0, -1.04), T(0.11, -0.10), T(0.0, 0.72), T(-0.11, -0.10)]
    bd.polygon(slit_in, fill=D_FLARE if flare else D_PLASMA)
    bd.line([T(0.0, -1.24), T(0.0, 0.88)], fill=D_FLARE if flare else D_EMERALD, width=max(2, int(sc * 0.07)))

    if flare:
        # Octagonal emerald energy-sigil flare at tip!
        tx, ty = T(0.0, -1.30)
        oct_pts = [(tx + math.cos(math.radians(k * 45 + 22.5)) * 0.44 * sc,
                    ty + math.sin(math.radians(k * 45 + 22.5)) * 0.44 * sc) for k in range(8)]
        bd.polygon(oct_pts, outline=D_FLARE, width=max(2, int(sc * 0.09)))

    img.alpha_composite(body)


def doom_normal(size: int, flare: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.45 * S, 0.49 * S, 0.25 * S, -28.0
    draw_doom_chevron(img, cx, cy, scale, angle=ang, flare=flare)
    tx, ty = rot_pt(cx, cy - 1.78 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def doom_link_frame(size: int, idx: int = 0, total: int = 12, flare: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    phase = (idx / total) * math.tau
    pulse = 0.5 + 0.5 * math.sin(phase)
    cx, cy = 0.50 * S, 0.52 * S

    # Rotating octagonal emerald arcane seal behind upright sovereign tip
    rot_deg = math.degrees(phase) * 0.5
    r_oct = (0.31 + 0.025 * pulse) * S * (0.86 if flare else 1.0)
    oct1 = [(cx + math.cos(math.radians(rot_deg + k * 45)) * r_oct,
             cy + math.sin(math.radians(rot_deg + k * 45)) * r_oct) for k in range(8)]
    oct2 = [(cx + math.cos(math.radians(-rot_deg + k * 45 + 22.5)) * r_oct * 0.78,
             cy + math.sin(math.radians(-rot_deg + k * 45 + 22.5)) * r_oct * 0.78) for k in range(8)]

    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).line(oct1 + [oct1[0]], fill=D_GLOW_HOT, width=max(5, int(0.05 * S)))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(2.0, 0.025 * S))))

    d = ImageDraw.Draw(img)
    d.line(oct1 + [oct1[0]], fill=D_DARK, width=max(5, int(0.055 * S)), joint="curve")
    d.line(oct1 + [oct1[0]], fill=D_FLARE if flare else D_PLASMA, width=max(2, int(0.026 * S)), joint="curve")
    d.line(oct2 + [oct2[0]], fill=D_EMERALD, width=max(2, int(0.020 * S)), joint="curve")

    # Sharp upright brushed-steel spire at center
    scale = 0.21 * S
    draw_doom_chevron(img, cx, cy, scale, angle=0.0, flare=flare)
    tx, ty = cx, cy - 1.78 * scale
    return img.resize((size, size), Image.Resampling.LANCZOS), (round(tx / ss), max(0, round(ty / ss)))


def doom_beam(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 0.5 * S
    top_y, bot_y = 0.12 * S, 0.88 * S
    w_out, w_in = max(4, int(0.08 * S)), max(2, int(0.035 * S))
    d.line([(cx, top_y), (cx, bot_y)], fill=D_DARK, width=w_out)
    d.line([(cx - 0.14 * S, top_y), (cx + 0.14 * S, top_y)], fill=D_DARK, width=w_out)
    d.line([(cx - 0.14 * S, bot_y), (cx + 0.14 * S, bot_y)], fill=D_DARK, width=w_out)
    d.line([(cx, top_y), (cx, bot_y)], fill=D_PLASMA, width=w_in)
    d.line([(cx - 0.13 * S, top_y), (cx + 0.13 * S, top_y)], fill=D_STEEL_HI, width=w_in)
    d.line([(cx - 0.13 * S, bot_y), (cx + 0.13 * S, bot_y)], fill=D_STEEL_HI, width=w_in)
    r = 0.06 * S
    d.polygon([(cx, 0.5 * S - r), (cx + r * 0.8, 0.5 * S), (cx, 0.5 * S + r), (cx - r * 0.8, 0.5 * S)], fill=D_PLASMA, outline=D_DARK)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def doom_busy_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx = cy = 0.5 * S
    phase = (idx / total) * math.tau
    deg = math.degrees(phase)
    d = ImageDraw.Draw(img)
    r1, r2 = 0.39 * S, 0.25 * S
    o1 = [(cx + math.cos(math.radians(deg + k * 45)) * r1, cy + math.sin(math.radians(deg + k * 45)) * r1) for k in range(8)]
    o2 = [(cx + math.cos(math.radians(-deg + k * 45)) * r2, cy + math.sin(math.radians(-deg + k * 45)) * r2) for k in range(8)]
    d.line(o1 + [o1[0]], fill=D_DARK, width=max(6, int(0.08 * S)), joint="curve")
    d.line(o1 + [o1[0]], fill=D_STEEL, width=max(3, int(0.036 * S)), joint="curve")
    d.line(o2 + [o2[0]], fill=D_DARK, width=max(5, int(0.065 * S)), joint="curve")
    d.line(o2 + [o2[0]], fill=D_PLASMA, width=max(3, int(0.036 * S)), joint="curve")
    r0 = 0.08 * S
    d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=D_FLARE, outline=D_DARK)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def doom_working_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.39 * S, 0.20 * S, -28.0
    draw_doom_chevron(img, cx, cy, scale, angle=ang, flare=False)
    rcx, rcy, rr = 0.74 * S, 0.74 * S, 0.17 * S
    deg = math.degrees((idx / total) * math.tau)
    d = ImageDraw.Draw(img)
    o = [(rcx + math.cos(math.radians(deg + k * 45)) * rr, rcy + math.sin(math.radians(deg + k * 45)) * rr) for k in range(8)]
    d.line(o + [o[0]], fill=D_DARK, width=max(4, int(0.06 * S)), joint="curve")
    d.line(o + [o[0]], fill=D_PLASMA, width=max(2, int(0.032 * S)), joint="curve")
    tx, ty = rot_pt(cx, cy - 1.78 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def doom_help(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.40 * S, 0.20 * S, -28.0
    draw_doom_chevron(img, cx, cy, scale, angle=ang)
    d = ImageDraw.Draw(img)
    qx, qy, r = 0.74 * S, 0.70 * S, 0.15 * S
    d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=D_GUNMETAL, outline=D_PLASMA, width=max(2, int(0.03 * S)))
    d.arc([qx - r * 0.45, qy - r * 0.65, qx + r * 0.45, qy + r * 0.15], start=190, end=70, fill=D_STEEL_HI, width=max(2, int(0.035 * S)))
    d.line([(qx, qy + r * 0.08), (qx, qy + r * 0.28)], fill=D_STEEL_HI, width=max(2, int(0.035 * S)))
    dr = max(2, int(0.028 * S))
    d.ellipse([qx - dr, qy + r * 0.48 - dr, qx + dr, qy + r * 0.48 + dr], fill=D_PLASMA)
    tx, ty = rot_pt(cx, cy - 1.78 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


# =============================================================================
#  WORLD 4: DAREDEVIL (Wet Asphalt Black + Radar Crimson + Sonar Pulse)
# =============================================================================
DD_BLACK = (11, 11, 14, 255)        # #0B0B0E
DD_BRICK = (43, 17, 18, 255)        # #2B1112
DD_CRIMSON = (200, 29, 37, 255)     # #C81D25
DD_SONAR = (255, 90, 95, 255)       # #FF5A5F
DD_ASH = (228, 222, 224, 255)
DD_GLOW = (200, 29, 37, 180)
DD_GLOW_HOT = (255, 90, 95, 235)


def draw_dd_spire(img: Image.Image, cx: float, cy: float, scale: float, angle: float = -34.0, burst: bool = False):
    """Sleek minimalist billy-club / sonar crosshair spire with crisp crimson tip."""
    S = img.size[0]
    sc = scale * (0.95 if burst else 1.0)

    def T(lx, ly):
        return rot_pt(cx + lx * sc, cy + ly * sc, cx, cy, angle)

    # Tapered billy-club spire silhouette
    spire = [
        T(0.0, -1.84),
        T(0.32, -0.78),
        T(0.38, 1.38),
        T(0.0, 1.66),
        T(-0.38, 1.38),
        T(-0.32, -0.78),
    ]
    tip_tri = [T(0.0, -1.84), T(0.30, -0.82), T(-0.30, -0.82)]

    # Sonar ring glow
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    tx, ty = T(0.0, -1.48)
    gd.ellipse([tx - 0.52 * sc, ty - 0.52 * sc, tx + 0.52 * sc, ty + 0.52 * sc],
               outline=DD_GLOW_HOT if burst else DD_GLOW, width=max(4, int(sc * 0.24)))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(1.8, sc * 0.18))))

    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    w_out = max(5, int(sc * 0.22))
    bd.polygon(spire, fill=DD_BLACK)
    bd.line(spire + [spire[0]], fill=DD_BLACK, width=w_out, joint="curve")

    # Dark asphalt body + thin sonar wireframe contour
    bd.polygon(spire, fill=DD_BLACK)
    bd.line(spire + [spire[0]], fill=DD_ASH, width=max(2, int(sc * 0.075)), joint="curve")
    # Crimson baton tip & tactical grip bands
    bd.polygon(tip_tri, fill=DD_SONAR if burst else DD_CRIMSON)
    bd.line([T(0.0, -1.82), T(0.0, -0.80)], fill=DD_ASH if burst else DD_SONAR, width=max(2, int(sc * 0.08)))
    for gy in (-0.30, 0.16, 0.62, 1.04):
        bd.line([T(-0.34, gy), T(0.34, gy)], fill=DD_CRIMSON, width=max(2, int(sc * 0.10)))

    # Minimalist sonar crosshair ticks around the tip
    for side in (-1, 1):
        bd.line([T(side * 0.48, -1.20), T(side * 0.84, -1.20)], fill=DD_SONAR, width=max(2, int(sc * 0.085)))

    if burst:
        # Sharp expanding crimson sonar rings bursting from the tip!
        for rr, col in ((0.62 * sc, DD_SONAR), (1.02 * sc, DD_CRIMSON)):
            bd.ellipse([tx - rr, ty - rr, tx + rr, ty + rr], outline=col, width=max(2, int(sc * 0.09)))

    img.alpha_composite(body)


def dd_normal(size: int, burst: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.46 * S, 0.48 * S, 0.245 * S, -34.0
    draw_dd_spire(img, cx, cy, scale, angle=ang, burst=burst)
    tx, ty = rot_pt(cx, cy - 1.84 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def dd_link_frame(size: int, idx: int = 0, total: int = 12, burst: bool = False):
    """Animated concentric radar ping rings radiating subtly outward."""
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy = 0.50 * S, 0.50 * S
    d = ImageDraw.Draw(img)

    t1 = (idx / total)
    t2 = ((idx + total // 2) % total) / total
    for t in (t1, t2):
        r = (0.12 + 0.34 * t) * S
        alpha = int(245 * (1.0 - t * 0.85))
        ring_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring_layer)
        rd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(11, 11, 14, alpha), width=max(4, int(0.05 * S)))
        col = (*DD_SONAR[:3], alpha) if (burst or t < 0.45) else (*DD_CRIMSON[:3], alpha)
        rd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=max(2, int(0.026 * S)))
        img.alpha_composite(ring_layer)

    # Central crisp crosshair & crimson ping core
    w = max(2, int(0.025 * S))
    for seg in ([(cx, cy - 0.16 * S), (cx, cy - 0.06 * S)], [(cx, cy + 0.06 * S), (cx, cy + 0.16 * S)],
                [(cx - 0.16 * S, cy), (cx - 0.06 * S, cy)], [(cx + 0.06 * S, cy), (cx + 0.16 * S, cy)]):
        d.line(seg, fill=DD_BLACK, width=w + 3)
        d.line(seg, fill=DD_ASH, width=w)
    r0 = (0.065 if burst else 0.052) * S
    d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=DD_SONAR if burst else DD_CRIMSON, outline=DD_BLACK)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def dd_beam(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 0.5 * S
    top_y, bot_y = 0.12 * S, 0.88 * S
    w_out, w_in = max(4, int(0.08 * S)), max(2, int(0.032 * S))
    d.line([(cx, top_y), (cx, bot_y)], fill=DD_BLACK, width=w_out)
    d.line([(cx - 0.13 * S, top_y), (cx + 0.13 * S, top_y)], fill=DD_BLACK, width=w_out)
    d.line([(cx - 0.13 * S, bot_y), (cx + 0.13 * S, bot_y)], fill=DD_BLACK, width=w_out)
    d.line([(cx, top_y), (cx, bot_y)], fill=DD_SONAR, width=w_in)
    d.line([(cx - 0.12 * S, top_y), (cx + 0.12 * S, top_y)], fill=DD_ASH, width=w_in)
    d.line([(cx - 0.12 * S, bot_y), (cx + 0.12 * S, bot_y)], fill=DD_ASH, width=w_in)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def dd_busy_frame(size: int, idx: int, total: int):
    return dd_link_frame(size, idx, total, burst=True)


def dd_working_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.36 * S, 0.39 * S, 0.20 * S, -34.0
    draw_dd_spire(img, cx, cy, scale, angle=ang, burst=False)
    rcx, rcy = 0.74 * S, 0.74 * S
    t = idx / total
    r = (0.05 + 0.15 * t) * S
    d = ImageDraw.Draw(img)
    d.ellipse([rcx - r, rcy - r, rcx + r, rcy + r], outline=DD_SONAR, width=max(2, int(0.03 * S)))
    d.ellipse([rcx - 0.04 * S, rcy - 0.04 * S, rcx + 0.04 * S, rcy + 0.04 * S], fill=DD_CRIMSON)
    tx, ty = rot_pt(cx, cy - 1.84 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def dd_help(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.36 * S, 0.40 * S, 0.20 * S, -34.0
    draw_dd_spire(img, cx, cy, scale, angle=ang)
    d = ImageDraw.Draw(img)
    qx, qy, r = 0.74 * S, 0.70 * S, 0.15 * S
    d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=DD_BLACK, outline=DD_SONAR, width=max(2, int(0.03 * S)))
    d.arc([qx - r * 0.45, qy - r * 0.65, qx + r * 0.45, qy + r * 0.15], start=190, end=70, fill=DD_ASH, width=max(2, int(0.035 * S)))
    d.line([(qx, qy + r * 0.08), (qx, qy + r * 0.28)], fill=DD_ASH, width=max(2, int(0.035 * S)))
    dr = max(2, int(0.028 * S))
    d.ellipse([qx - dr, qy + r * 0.48 - dr, qx + dr, qy + r * 0.48 + dr], fill=DD_SONAR)
    tx, ty = rot_pt(cx, cy - 1.84 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


# =============================================================================
#  WORLD 5: TVA (Warm Charcoal + Mahogany + Brass Amber + CRT Phosphor Gold)
# =============================================================================
T_CHARCOAL = (20, 17, 14, 255)      # #14110E
T_MAHOGANY = (33, 28, 22, 255)      # #211C16
T_DARK = (12, 10, 8, 255)
T_AMBER = (212, 139, 40, 255)       # #D48B28
T_GOLD = (244, 201, 93, 255)        # #F4C95D
T_CREAM = (246, 236, 214, 255)
T_GLOW = (212, 139, 40, 165)
T_GLOW_HOT = (244, 201, 93, 235)


def draw_tva_arrow(img: Image.Image, cx: float, cy: float, scale: float, angle: float = -24.0, branch: bool = False):
    """Sharp mid-century brutalist angled arrow with clean brass-amber inlay line."""
    S = img.size[0]
    sc = scale * (0.94 if branch else 1.0)

    def T(lx, ly):
        return rot_pt(cx + lx * sc, cy + ly * sc, cx, cy, angle)

    # Mid-century brutalist geometric arrow (stepped architectural notch)
    outer = [
        T(0.0, -1.78),
        T(0.86, 0.34),
        T(0.32, 0.34),
        T(0.32, 1.38),
        T(-0.32, 1.38),
        T(-0.32, 0.34),
        T(-0.86, 0.34),
    ]
    right_side = [T(0.0, -1.76), T(0.84, 0.32), T(0.30, 0.32), T(0.30, 1.36), T(0.0, 1.36)]

    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).polygon(outer, fill=T_GLOW_HOT if branch else T_GLOW)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(1.6, sc * (0.24 if branch else 0.14)))))

    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.polygon(outer, fill=T_CHARCOAL)
    bd.polygon(right_side, fill=T_MAHOGANY)
    bd.line(outer + [outer[0]], fill=T_GOLD if branch else T_CREAM, width=max(2, int(sc * 0.10)), joint="curve")

    # Clean brass-amber Sacred Timeline inlay line down the spine
    bd.line([T(0.0, -1.46), T(0.0, 1.18)], fill=T_GOLD if branch else T_AMBER, width=max(3, int(sc * 0.14)))
    # Horizontal mid-century calibration tick
    bd.line([T(-0.34, 0.08), T(0.34, 0.08)], fill=T_GOLD, width=max(2, int(sc * 0.08)))

    if branch:
        # Crisp golden-amber branching-timeline flash tick off the tip!
        bd.line([T(0.0, -1.62), T(0.56, -1.16), T(0.92, -1.32)], fill=T_GOLD, width=max(2, int(sc * 0.10)))
        bd.line([T(0.0, -1.62), T(-0.56, -1.16), T(-0.92, -1.32)], fill=T_CREAM, width=max(2, int(sc * 0.10)))

    img.alpha_composite(body)


def tva_normal(size: int, branch: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.44 * S, 0.49 * S, 0.25 * S, -24.0
    draw_tva_arrow(img, cx, cy, scale, angle=ang, branch=branch)
    tx, ty = rot_pt(cx, cy - 1.78 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def tva_link_frame(size: int, idx: int = 0, total: int = 12, branch: bool = False):
    """Subtle flickering analog hourglass / timeline-node tick animation."""
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy = 0.50 * S, 0.50 * S
    d = ImageDraw.Draw(img)
    tick = (idx % 4) in (0, 1)
    pulse = 0.5 + 0.5 * math.sin((idx / total) * math.tau)

    # Analog brutalist hourglass silhouette
    w_top = 0.24 * S
    h_half = 0.34 * S
    top_tri = [(cx - w_top, cy - h_half), (cx + w_top, cy - h_half), (cx, cy)]
    bot_tri = [(cx, cy), (cx + w_top, cy + h_half), (cx - w_top, cy + h_half)]

    d.polygon(top_tri, fill=T_CHARCOAL)
    d.polygon(bot_tri, fill=T_CHARCOAL)
    # Glowing amber sand level pulsing inside hourglass
    fill_h = (0.14 + 0.12 * pulse) * S
    d.polygon([(cx, cy), (cx + w_top * 0.55, cy - fill_h), (cx - w_top * 0.55, cy - fill_h)], fill=T_AMBER)
    d.polygon([(cx - w_top * 0.72, cy + h_half), (cx + w_top * 0.72, cy + h_half), (cx, cy + h_half - fill_h)], fill=T_GOLD)

    rim = T_GOLD if (tick or branch) else T_AMBER
    d.line(top_tri + [top_tri[0]], fill=rim, width=max(3, int(0.036 * S)), joint="curve")
    d.line(bot_tri + [bot_tri[0]], fill=rim, width=max(3, int(0.036 * S)), joint="curve")
    # Horizontal top/bottom brass endcaps
    d.line([(cx - w_top * 1.15, cy - h_half), (cx + w_top * 1.15, cy - h_half)], fill=T_CREAM, width=max(3, int(0.04 * S)))
    d.line([(cx - w_top * 1.15, cy + h_half), (cx + w_top * 1.15, cy + h_half)], fill=T_CREAM, width=max(3, int(0.04 * S)))
    # Flickering timeline-node side ticks
    if tick or branch:
        d.line([(cx - 0.39 * S, cy), (cx - 0.24 * S, cy)], fill=T_GOLD, width=max(2, int(0.028 * S)))
        d.line([(cx + 0.24 * S, cy), (cx + 0.39 * S, cy)], fill=T_GOLD, width=max(2, int(0.028 * S)))

    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, max(1, round((cy - h_half) / ss)))


def tva_beam(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 0.5 * S
    top_y, bot_y = 0.12 * S, 0.88 * S
    w_out, w_in = max(4, int(0.08 * S)), max(2, int(0.035 * S))
    d.line([(cx, top_y), (cx, bot_y)], fill=T_DARK, width=w_out)
    d.line([(cx - 0.14 * S, top_y), (cx + 0.14 * S, top_y)], fill=T_DARK, width=w_out)
    d.line([(cx - 0.14 * S, bot_y), (cx + 0.14 * S, bot_y)], fill=T_DARK, width=w_out)
    d.line([(cx, top_y), (cx, bot_y)], fill=T_GOLD, width=w_in)
    d.line([(cx - 0.13 * S, top_y), (cx + 0.13 * S, top_y)], fill=T_CREAM, width=w_in)
    d.line([(cx - 0.13 * S, bot_y), (cx + 0.13 * S, bot_y)], fill=T_CREAM, width=w_in)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def tva_busy_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx = cy = 0.5 * S
    deg = math.degrees((idx / total) * math.tau)
    d = ImageDraw.Draw(img)
    box = [cx - 0.39 * S, cy - 0.39 * S, cx + 0.39 * S, cy + 0.39 * S]
    d.ellipse(box, outline=T_DARK, width=max(5, int(0.085 * S)))
    d.arc(box, start=deg, end=deg + 145, fill=T_GOLD, width=max(3, int(0.045 * S)))
    d.arc(box, start=deg + 180, end=deg + 305, fill=T_AMBER, width=max(3, int(0.040 * S)))
    # Horizontal Sacred Timeline bar + center clockwork node
    d.line([(cx - 0.24 * S, cy), (cx + 0.24 * S, cy)], fill=T_CREAM, width=max(2, int(0.032 * S)))
    r0 = 0.08 * S
    d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=T_GOLD, outline=T_DARK)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def tva_working_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.39 * S, 0.20 * S, -24.0
    draw_tva_arrow(img, cx, cy, scale, angle=ang)
    rcx, rcy, rr = 0.74 * S, 0.74 * S, 0.17 * S
    deg = math.degrees((idx / total) * math.tau)
    d = ImageDraw.Draw(img)
    box = [rcx - rr, rcy - rr, rcx + rr, rcy + rr]
    d.ellipse(box, outline=T_DARK, width=max(4, int(0.065 * S)))
    d.arc(box, start=deg, end=deg + 150, fill=T_GOLD, width=max(2, int(0.036 * S)))
    d.arc(box, start=deg + 185, end=deg + 310, fill=T_AMBER, width=max(2, int(0.030 * S)))
    tx, ty = rot_pt(cx, cy - 1.78 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def tva_help(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.40 * S, 0.20 * S, -24.0
    draw_tva_arrow(img, cx, cy, scale, angle=ang)
    d = ImageDraw.Draw(img)
    qx, qy, r = 0.74 * S, 0.70 * S, 0.15 * S
    d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=T_CHARCOAL, outline=T_GOLD, width=max(2, int(0.03 * S)))
    d.arc([qx - r * 0.45, qy - r * 0.65, qx + r * 0.45, qy + r * 0.15], start=190, end=70, fill=T_CREAM, width=max(2, int(0.035 * S)))
    d.line([(qx, qy + r * 0.08), (qx, qy + r * 0.28)], fill=T_CREAM, width=max(2, int(0.035 * S)))
    dr = max(2, int(0.028 * S))
    d.ellipse([qx - dr, qy + r * 0.48 - dr, qx + dr, qy + r * 0.48 + dr], fill=T_GOLD)
    tx, ty = rot_pt(cx, cy - 1.78 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def main():
    # World 3: Doom
    save_theme(
        "doom",
        static_specs=[
            ("normal.cur", lambda sz: doom_normal(sz, flare=False)),
            ("normal_click.cur", lambda sz: doom_normal(sz, flare=True)),
            ("link_click.cur", lambda sz: doom_link_frame(sz, 0, 12, flare=True)),
            ("beam.cur", doom_beam),
            ("cross.cur", lambda sz: generic_cross(sz, D_DARK, D_STEEL_HI, D_PLASMA)),
            ("help.cur", doom_help),
            ("no.cur", lambda sz: generic_no(sz, D_DARK, D_PLASMA, D_STEEL_HI)),
            ("ns.cur", lambda sz: generic_resize(sz, 0, D_DARK, D_STEEL_HI, D_PLASMA)),
            ("ew.cur", lambda sz: generic_resize(sz, 90, D_DARK, D_STEEL_HI, D_PLASMA)),
            ("nwse.cur", lambda sz: generic_resize(sz, -45, D_DARK, D_STEEL_HI, D_PLASMA)),
            ("nesw.cur", lambda sz: generic_resize(sz, 45, D_DARK, D_STEEL_HI, D_PLASMA)),
            ("move.cur", lambda sz: generic_move(sz, D_DARK, D_STEEL_HI, D_STEEL, D_PLASMA)),
            ("up.cur", lambda sz: doom_link_frame(sz, 0, 12, flare=False)),
            ("pen.cur", lambda sz: generic_pen(sz, D_DARK, D_STEEL_HI, D_PLASMA, D_STEEL_HI)),
        ],
        ani_specs=[
            ("link.ani", lambda sz, i, n: doom_link_frame(sz, i, n, flare=False), 6),
            ("busy.ani", doom_busy_frame, 5),
            ("working.ani", doom_working_frame, 5),
        ],
    )

    # World 4: Daredevil
    save_theme(
        "daredevil",
        static_specs=[
            ("normal.cur", lambda sz: dd_normal(sz, burst=False)),
            ("normal_click.cur", lambda sz: dd_normal(sz, burst=True)),
            ("link_click.cur", lambda sz: dd_link_frame(sz, 0, 12, burst=True)),
            ("beam.cur", dd_beam),
            ("cross.cur", lambda sz: generic_cross(sz, DD_BLACK, DD_ASH, DD_SONAR)),
            ("help.cur", dd_help),
            ("no.cur", lambda sz: generic_no(sz, DD_BLACK, DD_CRIMSON, DD_SONAR)),
            ("ns.cur", lambda sz: generic_resize(sz, 0, DD_BLACK, DD_ASH, DD_SONAR)),
            ("ew.cur", lambda sz: generic_resize(sz, 90, DD_BLACK, DD_ASH, DD_SONAR)),
            ("nwse.cur", lambda sz: generic_resize(sz, -45, DD_BLACK, DD_ASH, DD_SONAR)),
            ("nesw.cur", lambda sz: generic_resize(sz, 45, DD_BLACK, DD_ASH, DD_SONAR)),
            ("move.cur", lambda sz: generic_move(sz, DD_BLACK, DD_ASH, DD_SONAR, DD_CRIMSON)),
            ("up.cur", lambda sz: dd_link_frame(sz, 0, 12, burst=False)),
            ("pen.cur", lambda sz: generic_pen(sz, DD_BLACK, DD_ASH, DD_SONAR, DD_SONAR)),
        ],
        ani_specs=[
            ("link.ani", lambda sz, i, n: dd_link_frame(sz, i, n, burst=False), 5),
            ("busy.ani", dd_busy_frame, 5),
            ("working.ani", dd_working_frame, 5),
        ],
    )

    # World 5: TVA
    save_theme(
        "tva",
        static_specs=[
            ("normal.cur", lambda sz: tva_normal(sz, branch=False)),
            ("normal_click.cur", lambda sz: tva_normal(sz, branch=True)),
            ("link_click.cur", lambda sz: tva_link_frame(sz, 0, 12, branch=True)),
            ("beam.cur", tva_beam),
            ("cross.cur", lambda sz: generic_cross(sz, T_DARK, T_CREAM, T_GOLD)),
            ("help.cur", tva_help),
            ("no.cur", lambda sz: generic_no(sz, T_DARK, T_AMBER, T_CREAM)),
            ("ns.cur", lambda sz: generic_resize(sz, 0, T_DARK, T_CREAM, T_GOLD)),
            ("ew.cur", lambda sz: generic_resize(sz, 90, T_DARK, T_CREAM, T_GOLD)),
            ("nwse.cur", lambda sz: generic_resize(sz, -45, T_DARK, T_CREAM, T_GOLD)),
            ("nesw.cur", lambda sz: generic_resize(sz, 45, T_DARK, T_CREAM, T_GOLD)),
            ("move.cur", lambda sz: generic_move(sz, T_DARK, T_CREAM, T_GOLD, T_AMBER)),
            ("up.cur", lambda sz: tva_link_frame(sz, 0, 12, branch=False)),
            ("pen.cur", lambda sz: generic_pen(sz, T_DARK, T_CREAM, T_GOLD, T_CREAM)),
        ],
        ani_specs=[
            ("link.ani", lambda sz, i, n: tva_link_frame(sz, i, n, branch=False), 7),
            ("busy.ani", tva_busy_frame, 5),
            ("working.ani", tva_working_frame, 5),
        ],
    )


if __name__ == "__main__":
    main()
