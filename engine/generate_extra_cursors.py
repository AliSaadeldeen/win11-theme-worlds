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


def draw_tva_arrow(img: Image.Image, cx: float, cy: float, scale: float, angle: float = -28.0, branch: bool = False):
    """
    Creative TVA Temporal Pruning Baton / Brass Chronometer Pointer:
    Twin forked brass calibration prongs framing a glowing CRT phosphor needle at the tip,
    stepped mahogany-brass TemPad dial collar, and an inlaid miniature glowing hourglass core.
    """
    S = img.size[0]
    sc = scale * (0.95 if branch else 1.0)

    def T(lx, ly):
        return rot_pt(cx + lx * sc, cy + ly * sc, cx, cy, angle)

    # Outer dark silhouette for high contrast on white & dark backgrounds
    body_glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(body_glow)
    gd.line([T(0.0, -1.82), T(0.0, 1.48)], fill=T_GLOW_HOT if branch else T_GLOW, width=max(6, int(sc * 0.44)))
    img.alpha_composite(body_glow.filter(ImageFilter.GaussianBlur(radius=max(1.8, sc * (0.26 if branch else 0.16)))))

    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)

    # 1. Twin brass tuning/pruning prongs curving outward near the upper shaft
    l_prong = [T(-0.56, -1.16), T(-0.62, -0.42), T(-0.22, -0.18)]
    r_prong = [T(0.56, -1.16), T(0.62, -0.42), T(0.22, -0.18)]
    bd.line(l_prong, fill=T_DARK, width=max(5, int(sc * 0.28)), joint="curve")
    bd.line(r_prong, fill=T_DARK, width=max(5, int(sc * 0.28)), joint="curve")

    # 2. Stepped mid-century brutalist TemPad chassis body + lower baton grip
    chassis = [
        T(0.0, -1.86),
        T(0.24, -1.04),
        T(0.46, -0.26),
        T(0.50, 0.46),
        T(0.28, 0.72),
        T(0.24, 1.44),
        T(0.0, 1.62),
        T(-0.24, 1.44),
        T(-0.28, 0.72),
        T(-0.50, 0.46),
        T(-0.46, -0.26),
        T(-0.24, -1.04),
    ]
    bd.polygon(chassis, fill=T_DARK)
    bd.line(chassis + [chassis[0]], fill=T_DARK, width=max(5, int(sc * 0.20)), joint="curve")
    bd.polygon(chassis, fill=T_CHARCOAL)
    # Warm mahogany right bevel
    bd.polygon([T(0.0, -1.78), T(0.22, -1.02), T(0.44, -0.24), T(0.48, 0.44), T(0.24, 0.70), T(0.20, 1.40), T(0.0, 1.56)], fill=T_MAHOGANY)

    # Brass prongs metallic finish
    bd.line(l_prong, fill=T_GOLD if branch else T_AMBER, width=max(3, int(sc * 0.14)), joint="curve")
    bd.line(r_prong, fill=T_GOLD if branch else T_AMBER, width=max(3, int(sc * 0.14)), joint="curve")
    bd.line([T(-0.56, -1.16), T(-0.58, -0.78)], fill=T_CREAM, width=max(2, int(sc * 0.08)))
    bd.line([T(0.56, -1.16), T(0.58, -0.78)], fill=T_CREAM, width=max(2, int(sc * 0.08)))

    # Crisp cream-brass outer frame on chassis
    bd.line(chassis + [chassis[0]], fill=T_GOLD if branch else T_CREAM, width=max(2, int(sc * 0.08)), joint="curve")

    # 3. Razor-sharp glowing CRT phosphor needle at the exact click tip
    bd.polygon([T(0.0, -1.84), T(0.16, -1.06), T(0.0, -0.86), T(-0.16, -1.06)], fill=T_CREAM if branch else T_GOLD)

    # 4. Inlaid miniature glowing brass hourglass window in the center of the baton
    hg_top = [T(-0.26, -0.22), T(0.26, -0.22), T(0.0, 0.14)]
    hg_bot = [T(0.0, 0.14), T(0.26, 0.50), T(-0.26, 0.50)]
    bd.polygon(hg_top, fill=T_AMBER, outline=T_GOLD)
    bd.polygon(hg_bot, fill=T_GOLD, outline=T_CREAM)

    # Calibration band rings on lower grip
    for gy in (0.86, 1.14):
        bd.line([T(-0.22, gy), T(0.22, gy)], fill=T_AMBER, width=max(2, int(sc * 0.08)))

    if branch:
        # Crisp golden-amber branching Sacred Timeline split + reticle tick off the tip!
        bd.line([T(0.0, -1.58), T(0.68, -1.24), T(1.06, -1.42)], fill=T_GOLD, width=max(2, int(sc * 0.11)))
        bd.line([T(0.0, -1.58), T(-0.68, -1.24), T(-1.06, -1.42)], fill=T_CREAM, width=max(2, int(sc * 0.11)))
        tx, ty = T(0.0, -1.58)
        rr = 0.36 * sc
        bd.ellipse([tx - rr, ty - rr, tx + rr, ty + rr], outline=T_CREAM, width=max(2, int(sc * 0.08)))

    img.alpha_composite(body)


def tva_normal(size: int, branch: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.45 * S, 0.49 * S, 0.245 * S, -28.0
    draw_tva_arrow(img, cx, cy, scale, angle=ang, branch=branch)
    tx, ty = rot_pt(cx, cy - 1.84 * scale, cx, cy, ang)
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


# =============================================================================
#  WORLD 6: ONE PIECE (Gear 5 / Nika Dawn Indigo + Cloud White + Gold + Haki Violet)
# =============================================================================
OP_INDIGO = (26, 27, 46, 255)       # #1A1B2E
OP_DARK = (12, 13, 24, 255)
OP_CLOUD = (244, 241, 234, 255)     # #F4F1EA
OP_GOLD = (245, 183, 0, 255)        # #F5B700
OP_GOLD_HOT = (255, 234, 152, 255)
OP_VIOLET = (155, 93, 229, 255)     # #9B5DE5
OP_GLOW = (245, 183, 0, 175)
OP_GLOW_HOT = (255, 234, 152, 235)


def draw_onepiece_logpose(img: Image.Image, cx: float, cy: float, scale: float, angle: float = -30.0, burst: bool = False):
    """
    Creative Gear 5 / Log Pose Compass Chevron:
    Floating dawn-gold & parchment-ivory Log Pose needle spire rising out of a sleek
    twilight-indigo compass dome wrapped in twin stylized white Nika cloud-curls + violet haki glint.
    """
    S = img.size[0]
    sc = scale * (0.95 if burst else 1.0)

    def T(lx, ly):
        return rot_pt(cx + lx * sc, cy + ly * sc, cx, cy, angle)

    # Outer golden-violet aura
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.line([T(0.0, -1.78), T(0.0, 0.90)], fill=OP_GLOW_HOT if burst else OP_GLOW, width=max(6, int(sc * 0.45)))
    if burst:
        tx, ty = T(0.0, -1.30)
        gd.ellipse([tx - 0.72 * sc, ty - 0.72 * sc, tx + 0.72 * sc, ty + 0.72 * sc], outline=(155, 93, 229, 220), width=max(5, int(sc * 0.24)))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(1.8, sc * (0.26 if burst else 0.16)))))

    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)

    # Sleek Log Pose chevron / needle silhouette
    needle = [
        T(0.0, -1.84),
        T(0.68, 0.26),
        T(0.28, 0.14),
        T(0.56, 0.86),
        T(0.0, 1.38),
        T(-0.56, 0.86),
        T(-0.28, 0.14),
        T(-0.68, 0.26),
    ]
    bd.polygon(needle, fill=OP_DARK)
    bd.line(needle + [needle[0]], fill=OP_DARK, width=max(5, int(sc * 0.24)), joint="curve")

    # Twilight indigo body + bright parchment-white left bevel + golden right trim
    bd.polygon(needle, fill=OP_INDIGO)
    bd.polygon([T(0.0, -1.78), T(0.0, 1.30), T(-0.52, 0.82), T(-0.26, 0.12), T(-0.62, 0.22)], fill=OP_CLOUD)
    bd.polygon([T(0.0, -1.78), T(0.62, 0.22), T(0.26, 0.12), T(0.52, 0.82), T(0.0, 1.30)], fill=(44, 46, 78, 255))

    # Crisp dawn-gold outer crest trim
    bd.line([T(0.0, -1.82), T(0.68, 0.26), T(0.28, 0.14)], fill=OP_GOLD_HOT if burst else OP_GOLD, width=max(3, int(sc * 0.12)), joint="curve")
    bd.line([T(0.0, -1.82), T(-0.68, 0.26), T(-0.28, 0.14)], fill=OP_CLOUD, width=max(2, int(sc * 0.09)), joint="curve")

    # Stylized Nika cloud-curl arcs hugging the lower dome + violet Haki core jewel
    dx, dy = T(0.0, 0.56)
    dr = 0.44 * sc
    bd.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=OP_INDIGO, outline=OP_GOLD, width=max(3, int(sc * 0.11)))
    jr = 0.20 * sc
    bd.ellipse([dx - jr, dy - jr, dx + jr, dy + jr], fill=OP_GOLD_HOT if burst else OP_VIOLET, outline=OP_CLOUD, width=max(2, int(sc * 0.06)))

    # Center dawn-gold compass spine
    bd.line([T(0.0, -1.66), T(0.0, 0.12)], fill=OP_GOLD_HOT if burst else OP_GOLD, width=max(2, int(sc * 0.10)))

    if burst:
        # Bright white-gold rubber/Haki shockwave burst ring at the tip!
        tx, ty = T(0.0, -1.36)
        for rr, col in ((0.52 * sc, OP_CLOUD), (0.86 * sc, OP_GOLD), (1.06 * sc, OP_VIOLET)):
            bd.ellipse([tx - rr, ty - rr, tx + rr, ty + rr], outline=col, width=max(2, int(sc * 0.08)))

    img.alpha_composite(body)


def op_normal(size: int, burst: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.45 * S, 0.49 * S, 0.245 * S, -30.0
    draw_onepiece_logpose(img, cx, cy, scale, angle=ang, burst=burst)
    tx, ty = rot_pt(cx, cy - 1.84 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def op_link_frame(size: int, idx: int = 0, total: int = 12, burst: bool = False):
    """Pulsing golden-white Gear 5 shockwave halo orbiting the upright Log Pose tip."""
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    phase = (idx / total) * math.tau
    pulse = 0.5 + 0.5 * math.sin(phase)
    cx, cy = 0.50 * S, 0.52 * S
    deg = math.degrees(phase)

    d = ImageDraw.Draw(img)
    rr = (0.31 + 0.03 * pulse) * S * (0.86 if burst else 1.0)
    box = [cx - rr, cy - rr, cx + rr, cy + rr]
    d.arc(box, start=deg, end=deg + 140, fill=OP_CLOUD, width=max(3, int(0.038 * S)))
    d.arc(box, start=deg + 180, end=deg + 310, fill=OP_GOLD, width=max(3, int(0.034 * S)))
    d.arc(box, start=deg + 140, end=deg + 180, fill=OP_VIOLET, width=max(2, int(0.024 * S)))

    scale = 0.215 * S
    draw_onepiece_logpose(img, cx, cy, scale, angle=0.0, burst=burst)
    tx, ty = cx, cy - 1.84 * scale
    return img.resize((size, size), Image.Resampling.LANCZOS), (round(tx / ss), max(0, round(ty / ss)))


def op_beam(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 0.5 * S
    top_y, bot_y = 0.12 * S, 0.88 * S
    w_out, w_in = max(4, int(0.08 * S)), max(2, int(0.035 * S))
    d.line([(cx, top_y), (cx, bot_y)], fill=OP_DARK, width=w_out)
    d.line([(cx - 0.14 * S, top_y), (cx + 0.14 * S, top_y)], fill=OP_DARK, width=w_out)
    d.line([(cx - 0.14 * S, bot_y), (cx + 0.14 * S, bot_y)], fill=OP_DARK, width=w_out)
    d.line([(cx, top_y), (cx, bot_y)], fill=OP_GOLD, width=w_in)
    d.line([(cx - 0.13 * S, top_y), (cx + 0.13 * S, top_y)], fill=OP_CLOUD, width=w_in)
    d.line([(cx - 0.13 * S, bot_y), (cx + 0.13 * S, bot_y)], fill=OP_CLOUD, width=w_in)
    r = 0.06 * S
    d.ellipse([cx - r, 0.5 * S - r, cx + r, 0.5 * S + r], fill=OP_VIOLET, outline=OP_CLOUD)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def op_busy_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx = cy = 0.5 * S
    deg = math.degrees((idx / total) * math.tau)
    d = ImageDraw.Draw(img)
    box = [cx - 0.39 * S, cy - 0.39 * S, cx + 0.39 * S, cy + 0.39 * S]
    d.ellipse(box, outline=OP_DARK, width=max(5, int(0.085 * S)))
    d.arc(box, start=deg, end=deg + 140, fill=OP_CLOUD, width=max(3, int(0.048 * S)))
    d.arc(box, start=deg + 180, end=deg + 310, fill=OP_GOLD, width=max(3, int(0.044 * S)))
    d.arc(box, start=deg + 310, end=deg + 350, fill=OP_VIOLET, width=max(2, int(0.032 * S)))
    r0 = 0.14 * S
    d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=OP_GOLD, outline=OP_CLOUD, width=max(2, int(0.028 * S)))
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def op_working_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.39 * S, 0.20 * S, -30.0
    draw_onepiece_logpose(img, cx, cy, scale, angle=ang)
    rcx, rcy, rr = 0.74 * S, 0.74 * S, 0.17 * S
    deg = math.degrees((idx / total) * math.tau)
    d = ImageDraw.Draw(img)
    box = [rcx - rr, rcy - rr, rcx + rr, rcy + rr]
    d.ellipse(box, outline=OP_DARK, width=max(4, int(0.065 * S)))
    d.arc(box, start=deg, end=deg + 150, fill=OP_CLOUD, width=max(2, int(0.036 * S)))
    d.arc(box, start=deg + 185, end=deg + 310, fill=OP_GOLD, width=max(2, int(0.034 * S)))
    tx, ty = rot_pt(cx, cy - 1.84 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def op_help(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.40 * S, 0.20 * S, -30.0
    draw_onepiece_logpose(img, cx, cy, scale, angle=ang)
    d = ImageDraw.Draw(img)
    qx, qy, r = 0.74 * S, 0.70 * S, 0.15 * S
    d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=OP_INDIGO, outline=OP_GOLD, width=max(2, int(0.03 * S)))
    d.arc([qx - r * 0.45, qy - r * 0.65, qx + r * 0.45, qy + r * 0.15], start=190, end=70, fill=OP_CLOUD, width=max(2, int(0.035 * S)))
    d.line([(qx, qy + r * 0.08), (qx, qy + r * 0.28)], fill=OP_CLOUD, width=max(2, int(0.035 * S)))
    dr = max(2, int(0.028 * S))
    d.ellipse([qx - dr, qy + r * 0.48 - dr, qx + dr, qy + r * 0.48 + dr], fill=OP_GOLD)
    tx, ty = rot_pt(cx, cy - 1.84 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


# =============================================================================
#  WORLD 7: INSCRYPTION (Dark Walnut + Carved Bone + Candle Amber + Eerie Sage)
# =============================================================================
IN_WALNUT = (24, 18, 14, 255)       # #18120E
IN_DARK = (12, 9, 7, 255)
IN_BONE = (216, 204, 184, 255)      # #D8CCB8
IN_BONE_HI = (242, 234, 218, 255)
IN_AMBER = (224, 142, 69, 255)      # #E08E45
IN_FLAME = (255, 208, 132, 255)
IN_SAGE = (92, 112, 94, 255)        # #5C705E
IN_SAGE_HI = (146, 186, 150, 255)
IN_GLOW = (224, 142, 69, 170)


def draw_inscryption_quill(img: Image.Image, cx: float, cy: float, scale: float, angle: float = -30.0, snap: bool = False):
    """
    Creative Carved-Bone Quill Nib / Cabin Noir Pointer:
    Bevelled aged-bone fountain/quill nib with dark walnut outline, carved ink-slit,
    candle-amber ink bead at the exact click tip, and bone tally notches on the collar.
    """
    S = img.size[0]
    sc = scale * (0.94 if snap else 1.0)

    def T(lx, ly):
        return rot_pt(cx + lx * sc, cy + ly * sc, cx, cy, angle)

    # Subtle candle-amber glow on click snap
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    tx, ty = T(0.0, -1.62)
    ImageDraw.Draw(glow).ellipse([tx - 0.55 * sc, ty - 0.55 * sc, tx + 0.55 * sc, ty + 0.55 * sc],
                                 fill=(224, 142, 69, 220 if snap else 110))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(1.8, sc * 0.22))))

    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)

    # Carved bone quill nib silhouette (flares like a classic calligraphic nib with bone base)
    nib = [
        T(0.0, -1.86),
        T(0.56, -0.34),
        T(0.32, 0.44),
        T(0.42, 1.18),
        T(0.0, 1.54),
        T(-0.42, 1.18),
        T(-0.32, 0.44),
        T(-0.56, -0.34),
    ]
    bd.polygon(nib, fill=IN_DARK)
    bd.line(nib + [nib[0]], fill=IN_DARK, width=max(5, int(sc * 0.26)), joint="curve")

    # Left bright bone bevel, right aged shaded bone
    bd.polygon([T(0.0, -1.80), T(0.0, 1.46), T(-0.38, 1.14), T(-0.28, 0.42), T(-0.52, -0.32)], fill=IN_BONE_HI if snap else IN_BONE)
    bd.polygon([T(0.0, -1.80), T(0.52, -0.32), T(0.28, 0.42), T(0.38, 1.14), T(0.0, 1.46)], fill=(158, 144, 124, 255))

    # Dark walnut ink slit + breathing keyhole in the bone nib
    bd.line([T(0.0, -1.78), T(0.0, -0.18)], fill=IN_WALNUT, width=max(2, int(sc * 0.09)))
    hx, hy = T(0.0, -0.14)
    hr = 0.16 * sc
    bd.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=IN_WALNUT, outline=IN_AMBER, width=max(2, int(sc * 0.06)))

    # Carved walnut collar with bone tally mark & sage phosphor dot
    bd.line([T(-0.30, 0.48), T(0.30, 0.48)], fill=IN_WALNUT, width=max(3, int(sc * 0.14)))
    bd.line([T(-0.34, 0.78), T(0.34, 0.78)], fill=IN_AMBER, width=max(2, int(sc * 0.08)))

    # Tiny glowing candle-amber ink drop right at tip
    bd.polygon([T(0.0, -1.84), T(0.14, -1.32), T(0.0, -1.16), T(-0.14, -1.32)], fill=IN_FLAME if snap else IN_AMBER)

    if snap:
        # Crisp tiny bone-parchment card-corner snap + wax-seal flash!
        card = [T(-0.62, -1.58), T(0.62, -1.58), T(0.62, -0.68), T(-0.62, -0.68)]
        bd.line(card + [card[0]], fill=IN_BONE_HI, width=max(2, int(sc * 0.08)), joint="curve")
        sx, sy = T(0.0, -1.13)
        sr = 0.24 * sc
        bd.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=IN_AMBER, outline=IN_FLAME, width=max(2, int(sc * 0.06)))

    img.alpha_composite(body)


def in_normal(size: int, snap: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.45 * S, 0.49 * S, 0.245 * S, -30.0
    draw_inscryption_quill(img, cx, cy, scale, angle=ang, snap=snap)
    tx, ty = rot_pt(cx, cy - 1.84 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def in_link_frame(size: int, idx: int = 0, total: int = 12, snap: bool = False):
    """Subtle flickering candle-amber & eerie sage-green eye-glint inside a carved card frame."""
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    phase = (idx / total) * math.tau
    pulse = 0.5 + 0.5 * math.sin(phase)
    cx, cy = 0.50 * S, 0.52 * S
    d = ImageDraw.Draw(img)

    # Carved dark-walnut card silhouette with bone parchment border
    cw, ch = 0.26 * S, 0.36 * S
    card_box = [cx - cw, cy - ch, cx + cw, cy + ch]
    d.rounded_rectangle(card_box, radius=max(3, int(0.04 * S)), fill=IN_WALNUT, outline=IN_DARK, width=max(5, int(0.055 * S)))
    d.rounded_rectangle(card_box, radius=max(3, int(0.04 * S)), fill=IN_WALNUT, outline=IN_FLAME if snap else IN_BONE, width=max(2, int(0.028 * S)))

    # Eerie glowing eye-glint (alternating warm candle-amber & faint sage-green phosphor)
    eye_col = IN_FLAME if snap else (IN_AMBER if pulse > 0.35 else IN_SAGE_HI)
    ew = (0.16 + 0.02 * pulse) * S
    eh = (0.08 + 0.025 * pulse) * S
    eye_pts = [(cx - ew, cy), (cx, cy - eh), (cx + ew, cy), (cx, cy + eh)]
    d.polygon(eye_pts, fill=eye_col, outline=IN_BONE)
    pr = 0.045 * S
    d.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], fill=IN_DARK)
    # Tiny pinpoint catchlight
    gr = max(1, int(0.018 * S))
    d.ellipse([cx - pr * 0.4 - gr, cy - pr * 0.4 - gr, cx - pr * 0.4 + gr, cy - pr * 0.4 + gr], fill=IN_BONE_HI)

    # Top pointer arrow notch on card so click tip is obvious
    d.polygon([(cx, cy - ch - 0.10 * S), (cx + 0.09 * S, cy - ch + 0.02 * S), (cx - 0.09 * S, cy - ch + 0.02 * S)],
              fill=IN_FLAME if snap else IN_AMBER, outline=IN_DARK)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, max(1, round((cy - ch - 0.10 * S) / ss)))


def in_beam(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 0.5 * S
    top_y, bot_y = 0.12 * S, 0.88 * S
    w_out, w_in = max(4, int(0.08 * S)), max(2, int(0.035 * S))
    d.line([(cx, top_y), (cx, bot_y)], fill=IN_DARK, width=w_out)
    d.line([(cx - 0.14 * S, top_y), (cx + 0.14 * S, top_y)], fill=IN_DARK, width=w_out)
    d.line([(cx - 0.14 * S, bot_y), (cx + 0.14 * S, bot_y)], fill=IN_DARK, width=w_out)
    d.line([(cx, top_y), (cx, bot_y)], fill=IN_AMBER, width=w_in)
    d.line([(cx - 0.13 * S, top_y), (cx + 0.13 * S, top_y)], fill=IN_BONE_HI, width=w_in)
    d.line([(cx - 0.13 * S, bot_y), (cx + 0.13 * S, bot_y)], fill=IN_BONE_HI, width=w_in)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def in_busy_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx = cy = 0.5 * S
    deg = math.degrees((idx / total) * math.tau)
    d = ImageDraw.Draw(img)
    box = [cx - 0.39 * S, cy - 0.39 * S, cx + 0.39 * S, cy + 0.39 * S]
    d.ellipse(box, outline=IN_DARK, width=max(5, int(0.085 * S)))
    d.arc(box, start=deg, end=deg + 145, fill=IN_AMBER, width=max(3, int(0.045 * S)))
    d.arc(box, start=deg + 180, end=deg + 305, fill=IN_SAGE_HI, width=max(3, int(0.040 * S)))
    # Flickering candle flame drop in center
    flame = [(cx, cy - 0.18 * S), (cx + 0.11 * S, cy + 0.04 * S), (cx, cy + 0.16 * S), (cx - 0.11 * S, cy + 0.04 * S)]
    d.polygon(flame, fill=IN_FLAME, outline=IN_DARK)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def in_working_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.39 * S, 0.20 * S, -30.0
    draw_inscryption_quill(img, cx, cy, scale, angle=ang)
    rcx, rcy, rr = 0.74 * S, 0.74 * S, 0.17 * S
    deg = math.degrees((idx / total) * math.tau)
    d = ImageDraw.Draw(img)
    box = [rcx - rr, rcy - rr, rcx + rr, rcy + rr]
    d.ellipse(box, outline=IN_DARK, width=max(4, int(0.065 * S)))
    d.arc(box, start=deg, end=deg + 150, fill=IN_AMBER, width=max(2, int(0.036 * S)))
    d.arc(box, start=deg + 185, end=deg + 310, fill=IN_SAGE_HI, width=max(2, int(0.032 * S)))
    tx, ty = rot_pt(cx, cy - 1.84 * scale, cx, cy, ang)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def in_help(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, ang = 0.35 * S, 0.40 * S, 0.20 * S, -30.0
    draw_inscryption_quill(img, cx, cy, scale, angle=ang)
    d = ImageDraw.Draw(img)
    qx, qy, r = 0.74 * S, 0.70 * S, 0.15 * S
    d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=IN_WALNUT, outline=IN_AMBER, width=max(2, int(0.03 * S)))
    d.arc([qx - r * 0.45, qy - r * 0.65, qx + r * 0.45, qy + r * 0.15], start=190, end=70, fill=IN_BONE_HI, width=max(2, int(0.035 * S)))
    d.line([(qx, qy + r * 0.08), (qx, qy + r * 0.28)], fill=IN_BONE_HI, width=max(2, int(0.035 * S)))
    dr = max(2, int(0.028 * S))
    d.ellipse([qx - dr, qy + r * 0.48 - dr, qx + dr, qy + r * 0.48 + dr], fill=IN_AMBER)
    tx, ty = rot_pt(cx, cy - 1.84 * scale, cx, cy, ang)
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

    # World 6: One Piece (Gear 5 / Nika Dawn & Cloud)
    save_theme(
        "onepiece",
        static_specs=[
            ("normal.cur", lambda sz: op_normal(sz, burst=False)),
            ("normal_click.cur", lambda sz: op_normal(sz, burst=True)),
            ("link_click.cur", lambda sz: op_link_frame(sz, 0, 12, burst=True)),
            ("beam.cur", op_beam),
            ("cross.cur", lambda sz: generic_cross(sz, OP_DARK, OP_CLOUD, OP_GOLD)),
            ("help.cur", op_help),
            ("no.cur", lambda sz: generic_no(sz, OP_DARK, OP_VIOLET, OP_CLOUD)),
            ("ns.cur", lambda sz: generic_resize(sz, 0, OP_DARK, OP_CLOUD, OP_GOLD)),
            ("ew.cur", lambda sz: generic_resize(sz, 90, OP_DARK, OP_CLOUD, OP_GOLD)),
            ("nwse.cur", lambda sz: generic_resize(sz, -45, OP_DARK, OP_CLOUD, OP_GOLD)),
            ("nesw.cur", lambda sz: generic_resize(sz, 45, OP_DARK, OP_CLOUD, OP_GOLD)),
            ("move.cur", lambda sz: generic_move(sz, OP_DARK, OP_CLOUD, OP_GOLD, OP_VIOLET)),
            ("up.cur", lambda sz: op_link_frame(sz, 0, 12, burst=False)),
            ("pen.cur", lambda sz: generic_pen(sz, OP_DARK, OP_CLOUD, OP_GOLD, OP_CLOUD)),
        ],
        ani_specs=[
            ("link.ani", lambda sz, i, n: op_link_frame(sz, i, n, burst=False), 6),
            ("busy.ani", op_busy_frame, 5),
            ("working.ani", op_working_frame, 5),
        ],
    )

    # World 7: Inscryption (Cabin Noir / Wood & Bone)
    save_theme(
        "inscryption",
        static_specs=[
            ("normal.cur", lambda sz: in_normal(sz, snap=False)),
            ("normal_click.cur", lambda sz: in_normal(sz, snap=True)),
            ("link_click.cur", lambda sz: in_link_frame(sz, 0, 12, snap=True)),
            ("beam.cur", in_beam),
            ("cross.cur", lambda sz: generic_cross(sz, IN_DARK, IN_BONE_HI, IN_AMBER)),
            ("help.cur", in_help),
            ("no.cur", lambda sz: generic_no(sz, IN_DARK, IN_AMBER, IN_BONE_HI)),
            ("ns.cur", lambda sz: generic_resize(sz, 0, IN_DARK, IN_BONE_HI, IN_AMBER)),
            ("ew.cur", lambda sz: generic_resize(sz, 90, IN_DARK, IN_BONE_HI, IN_AMBER)),
            ("nwse.cur", lambda sz: generic_resize(sz, -45, IN_DARK, IN_BONE_HI, IN_AMBER)),
            ("nesw.cur", lambda sz: generic_resize(sz, 45, IN_DARK, IN_BONE_HI, IN_AMBER)),
            ("move.cur", lambda sz: generic_move(sz, IN_DARK, IN_BONE_HI, IN_AMBER, IN_SAGE_HI)),
            ("up.cur", lambda sz: in_link_frame(sz, 0, 12, snap=False)),
            ("pen.cur", lambda sz: generic_pen(sz, IN_DARK, IN_BONE_HI, IN_AMBER, IN_BONE_HI)),
        ],
        ani_specs=[
            ("link.ani", lambda sz, i, n: in_link_frame(sz, i, n, snap=False), 7),
            ("busy.ani", in_busy_frame, 5),
            ("working.ani", in_working_frame, 5),
        ],
    )


if __name__ == "__main__":
    main()
