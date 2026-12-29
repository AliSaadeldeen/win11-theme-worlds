r"""
Generate TWO completely separate, cohesive Windows 11 cursor themes (32x32 + 48x48):
  1. themes/berserk/  -> Pure Berserk (forged obsidian + glowing crimson Brand of Sacrifice, zero winter)
  2. themes/winter/   -> Pure Winter  (crystalline ice shard + glacier snow frost, zero crimson)

Each theme includes all 15 Windows cursor roles PLUS:
  - normal_click.cur  (live-swapped pressed/clenched state for Normal Select)
  - link_click.cur    (live-swapped pressed/sealed state for Link Select)
  - animated link.ani, busy.ani, working.ani
  - preview.png (dark/light contrast preview sheet)
"""

import math
import struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
THEMES_DIR = ROOT_DIR / "themes"

# --- Pure Berserk Palette (ZERO ice/blue) ---
B_OBSIDIAN = (11, 11, 15, 255)
B_IRON = (34, 32, 38, 255)
B_STEEL = (218, 210, 212, 255)      # Warm forged steel edge highlight (NOT ice blue)
B_BONE = (248, 240, 240, 255)       # Pinpoint click-tip highlight
B_CRIMSON_DARK = (110, 10, 20, 255)
B_CRIMSON = (176, 18, 32, 255)      # #B01220 deep Brand crimson
B_SCARLET = (246, 38, 54, 255)      # Glowing scarlet core
B_BLAZE = (255, 198, 204, 255)      # White-hot ignited click core
B_GLOW = (195, 16, 32, 165)
B_GLOW_HOT = (255, 42, 58, 225)

# --- Pure Winter Palette (ZERO red/crimson) ---
W_SLATE = (12, 24, 40, 255)         # Midnight glacier slate backing (contrast on white pages!)
W_DEEP = (34, 96, 164, 255)         # Deep glacial blue
W_ICE = (96, 192, 255, 255)         # Crisp ice cyan-blue
W_MIST = (184, 234, 255, 255)       # Glacier mist
W_SNOW = (250, 253, 255, 255)       # Pure snow white
W_GLOW = (110, 205, 255, 165)
W_GLOW_HOT = (195, 240, 255, 230)


def image_to_cur_dib(img: Image.Image) -> bytes:
    img = img.convert("RGBA")
    w, h = img.size
    header = struct.pack("<IIIHHIIIIII", 40, w, h * 2, 1, 32, 0, w * h * 4, 0, 0, 0, 0)
    pixels = img.load()
    xor_rows = bytearray()
    and_rows = bytearray()
    and_stride = ((w + 31) // 32) * 4

    for y in range(h - 1, -1, -1):
        and_row = bytearray(and_stride)
        for x in range(w):
            r, g, b, a = pixels[x, y]
            xor_rows.extend((b, g, r, a))
            if a == 0:
                and_row[x // 8] |= 1 << (7 - (x % 8))
        and_rows.extend(and_row)

    return header + bytes(xor_rows) + bytes(and_rows)


def build_cur_bytes(frames: list[tuple[Image.Image, tuple[int, int]]]) -> bytes:
    count = len(frames)
    header = struct.pack("<HHH", 0, 2, count)
    dibs = [image_to_cur_dib(img) for img, _ in frames]
    offset = 6 + 16 * count
    entries = bytearray()
    for (img, (hx, hy)), dib in zip(frames, dibs):
        w, h = img.size
        entries.extend(
            struct.pack(
                "<BBBBHHII",
                0 if w >= 256 else w,
                0 if h >= 256 else h,
                0, 0, hx, hy, len(dib), offset,
            )
        )
        offset += len(dib)
    return header + bytes(entries) + b"".join(dibs)


def build_ani_bytes(cur_frames: list[bytes], jiffies: int = 5) -> bytes:
    num_frames = len(cur_frames)
    anih_data = struct.pack("<9I", 36, num_frames, num_frames, 0, 0, 0, 1, jiffies, 1)
    anih_chunk = b"anih" + struct.pack("<I", len(anih_data)) + anih_data

    icon_chunks = bytearray()
    for cur in cur_frames:
        icon_chunks.extend(b"icon")
        icon_chunks.extend(struct.pack("<I", len(cur)))
        icon_chunks.extend(cur)
        if len(cur) % 2 == 1:
            icon_chunks.append(0)

    list_payload = b"fram" + bytes(icon_chunks)
    list_chunk = b"LIST" + struct.pack("<I", len(list_payload)) + list_payload
    riff_payload = b"ACON" + anih_chunk + list_chunk
    return b"RIFF" + struct.pack("<I", len(riff_payload)) + riff_payload


def rot_pt(x: float, y: float, cx: float, cy: float, angle_deg: float) -> tuple[float, float]:
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    dx, dy = x - cx, y - cy
    return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)


# =============================================================================
#  THEME 1: PURE BERSERK (Obsidian + Crimson Brand of Sacrifice)
# =============================================================================

def draw_brand(
    base_img: Image.Image,
    cx: float,
    cy: float,
    scale: float,
    angle_deg: float = 0.0,
    steel_tip: bool = True,
    ignited: bool = False,
    clenched: bool = False,
):
    S = base_img.size[0]
    # Clenched/pressed state tightens geometry slightly & blazes brighter
    sx = scale * (0.88 if clenched else 1.0)
    sy = scale * (0.93 if clenched else 1.0)

    def T(lx: float, ly: float) -> tuple[float, float]:
        return rot_pt(cx + lx * sx, cy + ly * sy, cx, cy, angle_deg)

    spine = [T(0.0, -1.78), T(0.0, 1.66)]
    l_horn = [T(-0.74, -1.32), T(0.0, -0.60)]
    r_horn = [T(0.74, -1.32), T(0.0, -0.60)]
    up_diamond = [T(0.0, -0.95), T(0.84, -0.14), T(0.0, 0.44), T(-0.84, -0.14)]
    lo_diamond = [T(0.0, 0.28), T(0.66, 0.90), T(0.0, 1.56), T(-0.66, 0.90)]
    l_barb = [T(-0.84, -0.14), T(-0.52, -0.68)]
    r_barb = [T(0.84, -0.14), T(0.52, -0.68)]

    def stroke(draw: ImageDraw.ImageDraw, color, w: int):
        draw.line(spine, fill=color, width=w, joint="curve")
        draw.line(l_horn, fill=color, width=w)
        draw.line(r_horn, fill=color, width=w)
        draw.line(up_diamond + [up_diamond[0]], fill=color, width=w, joint="curve")
        draw.line(lo_diamond + [lo_diamond[0]], fill=color, width=w, joint="curve")
        draw.line(l_barb, fill=color, width=max(1, int(w * 0.8)))
        draw.line(r_barb, fill=color, width=max(1, int(w * 0.8)))

    w_core = max(2, int(scale * (0.17 if clenched else 0.14)))
    w_mid = max(3, int(scale * 0.26))
    w_back = max(5, int(scale * 0.46))

    # Layer 1: Soft crimson aura
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    stroke(gd, B_GLOW_HOT if (ignited or clenched) else B_GLOW, w_back + max(2, int(scale * (0.24 if clenched else 0.14))))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(1.5, scale * (0.22 if clenched else 0.15))))
    base_img.alpha_composite(glow)

    # Layer 2: Forged obsidian backing
    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    stroke(bd, B_OBSIDIAN, w_back)

    if steel_tip:
        bd.polygon([T(0.0, -1.90), T(-0.22, -1.18), T(0.0, -0.96), T(0.22, -1.18)], fill=B_OBSIDIAN)

    # Layer 3: Deep crimson iron body
    stroke(bd, B_SCARLET if clenched else B_CRIMSON, w_mid)

    # Layer 4: Inner blazing scarlet/white-hot core
    core_col = B_BLAZE if clenched else ((255, 86, 98, 255) if ignited else B_SCARLET)
    stroke(bd, core_col, w_core)

    # Layer 5: Sharp warm-steel pinpoint tip (for click precision)
    if steel_tip:
        bd.polygon(
            [T(0.0, -1.84), T(-0.15, -1.24), T(0.0, -1.06), T(0.15, -1.24)],
            fill=B_BLAZE if clenched else B_BONE,
        )

    # Nexus ember spark on clenched / ignited states
    if ignited or clenched:
        nx, ny = T(0.0, 0.36)
        r = max(2, int(scale * (0.19 if clenched else 0.13)))
        bd.ellipse([nx - r, ny - r, nx + r, ny + r], fill=B_BLAZE)

    # Extra crimson energy flare ring on clenched/pressed cursor!
    if clenched:
        tx, ty = T(0.0, -1.55)
        fr = 0.34 * scale
        bd.ellipse([tx - fr, ty - fr, tx + fr, ty + fr], outline=B_BLAZE, width=max(2, int(scale * 0.08)))

    base_img.alpha_composite(body)


def b_normal(size: int, clenched: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy = 0.43 * S, 0.49 * S
    scale = 0.255 * S
    angle = -28.0
    draw_brand(img, cx, cy, scale, angle_deg=angle, steel_tip=True, ignited=clenched, clenched=clenched)
    tx, ty = rot_pt(cx, cy - 1.82 * scale, cx, cy, angle)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def b_link_frame(size: int, idx: int = 0, total: int = 12, clenched: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    phase = (idx / total) * math.tau
    pulse = 0.5 + 0.5 * math.sin(phase)
    cx, cy = 0.50 * S, 0.52 * S
    scale = (0.245 + 0.014 * pulse) * S
    draw_brand(img, cx, cy, scale, angle_deg=0.0, steel_tip=True, ignited=(pulse > 0.35 or clenched), clenched=clenched)

    # Orbiting pure crimson embers (NO blue/winter)
    d = ImageDraw.Draw(img)
    for k in (0, 1):
        ang = phase + k * math.pi
        sx = cx + math.cos(ang) * 0.36 * S
        sy = cy + math.sin(ang) * 0.29 * S
        sr = max(2, int((0.030 + 0.012 * pulse) * S))
        col = B_BLAZE if (k == 0 and clenched) else (B_SCARLET if k == 0 else B_CRIMSON)
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=col)

    tx, ty = cx, cy - 1.82 * (0.255 * S)
    return img.resize((size, size), Image.Resampling.LANCZOS), (round(tx / ss), max(0, round(ty / ss)))


def b_beam(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 0.5 * S
    top_y, bot_y = 0.12 * S, 0.88 * S
    w_out, w_in = max(4, int(0.08 * S)), max(2, int(0.035 * S))

    d.line([(cx, top_y), (cx, bot_y)], fill=B_OBSIDIAN, width=w_out)
    d.line([(cx - 0.14 * S, top_y), (cx, top_y + 0.08 * S), (cx + 0.14 * S, top_y)], fill=B_OBSIDIAN, width=w_out)
    d.line([(cx - 0.14 * S, bot_y), (cx, bot_y - 0.08 * S), (cx + 0.14 * S, bot_y)], fill=B_OBSIDIAN, width=w_out)

    d.line([(cx, top_y + 0.06 * S), (cx, bot_y - 0.06 * S)], fill=B_SCARLET, width=w_in)
    d.line([(cx - 0.13 * S, top_y), (cx, top_y + 0.08 * S), (cx + 0.13 * S, top_y)], fill=B_STEEL, width=w_in)
    d.line([(cx - 0.13 * S, bot_y), (cx, bot_y - 0.08 * S), (cx + 0.13 * S, bot_y)], fill=B_STEEL, width=w_in)

    r = 0.06 * S
    d.polygon([(cx, 0.5 * S - r), (cx + r * 0.7, 0.5 * S), (cx, 0.5 * S + r), (cx - r * 0.7, 0.5 * S)],
              fill=B_SCARLET, outline=B_OBSIDIAN)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def b_busy_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx = cy = 0.5 * S
    phase = (idx / total) * math.tau
    pulse = 0.5 + 0.5 * math.sin(phase)
    deg = math.degrees(phase)

    d = ImageDraw.Draw(img)
    box = [cx - 0.39 * S, cy - 0.39 * S, cx + 0.39 * S, cy + 0.39 * S]
    d.ellipse(box, outline=B_OBSIDIAN, width=max(5, int(0.085 * S)))
    # Twin crimson + forged steel eclipse arcs (pure Berserk!)
    d.arc(box, start=deg, end=deg + 145, fill=B_SCARLET, width=max(3, int(0.048 * S)))
    d.arc(box, start=deg + 180, end=deg + 295, fill=B_STEEL, width=max(2, int(0.036 * S)))
    d.arc(box, start=deg + 295, end=deg + 335, fill=B_CRIMSON_DARK, width=max(2, int(0.030 * S)))

    draw_brand(img, cx, cy, scale=0.165 * S, angle_deg=0.0, steel_tip=False, ignited=(pulse > 0.55))
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def b_working_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy = 0.34 * S, 0.39 * S
    scale = 0.205 * S
    angle = -28.0
    draw_brand(img, cx, cy, scale, angle_deg=angle, steel_tip=True, ignited=False)

    rcx, rcy, rr = 0.74 * S, 0.74 * S, 0.17 * S
    deg = math.degrees((idx / total) * math.tau)
    d = ImageDraw.Draw(img)
    box = [rcx - rr, rcy - rr, rcx + rr, rcy + rr]
    d.ellipse(box, outline=B_OBSIDIAN, width=max(4, int(0.065 * S)))
    d.arc(box, start=deg, end=deg + 150, fill=B_SCARLET, width=max(2, int(0.038 * S)))
    d.arc(box, start=deg + 185, end=deg + 305, fill=B_STEEL, width=max(2, int(0.030 * S)))

    tx, ty = rot_pt(cx, cy - 1.82 * scale, cx, cy, angle)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def generic_resize(size: int, angle_deg: float, bg_col, edge_col, core_col):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = 0.5 * S

    def T(lx, ly):
        return rot_pt(cx + lx * S, cy + ly * S, cx, cy, angle_deg)

    poly = [
        T(0.0, -0.43), T(0.14, -0.22), T(0.055, -0.22), T(0.055, 0.22), T(0.14, 0.22),
        T(0.0, 0.43), T(-0.14, 0.22), T(-0.055, 0.22), T(-0.055, -0.22), T(-0.14, -0.22),
    ]
    d.polygon(poly, fill=bg_col, outline=bg_col)
    d.line(poly + [poly[0]], fill=edge_col, width=max(2, int(0.022 * S)), joint="curve")
    d.line([T(0.0, -0.28), T(0.0, 0.28)], fill=core_col, width=max(2, int(0.032 * S)))
    dia = [T(0.0, -0.10), T(0.08, 0.0), T(0.0, 0.10), T(-0.08, 0.0)]
    d.polygon(dia, fill=core_col, outline=edge_col)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def generic_move(size: int, bg_col, edge1, edge2, core_col):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = 0.5 * S
    for ang in (0, 90, 180, 270):
        def T(lx, ly):
            return rot_pt(cx + lx * S, cy + ly * S, cx, cy, ang)
        arm = [T(0.0, -0.44), T(0.12, -0.24), T(0.045, -0.24), T(0.045, 0.0),
               T(-0.045, 0.0), T(-0.045, -0.24), T(-0.12, -0.24)]
        d.polygon(arm, fill=bg_col)
        d.line([T(0.0, -0.44), T(0.12, -0.24), T(0.045, -0.24)], fill=edge1, width=max(2, int(0.02 * S)))
        d.line([T(0.0, -0.44), T(-0.12, -0.24), T(-0.045, -0.24)], fill=edge2, width=max(2, int(0.02 * S)))
        d.line([T(0.0, -0.30), T(0.0, 0.0)], fill=core_col, width=max(2, int(0.028 * S)))
    r = 0.10 * S
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=core_col, outline=edge1)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def generic_cross(size: int, bg_col, edge_col, core_col):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = 0.5 * S
    w_out, w_in = max(4, int(0.075 * S)), max(2, int(0.03 * S))
    for seg in (
        [(cx, 0.10 * S), (cx, 0.36 * S)],
        [(cx, 0.64 * S), (cx, 0.90 * S)],
        [(0.10 * S, cy), (0.36 * S, cy)],
        [(0.64 * S, cy), (0.90 * S, cy)],
    ):
        d.line(seg, fill=bg_col, width=w_out)
        d.line(seg, fill=edge_col, width=w_in)
    r = 0.065 * S
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=core_col, outline=bg_col)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def generic_no(size: int, bg_col, ring_col, slash_col):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = 0.5 * S
    r = 0.36 * S
    box = [cx - r, cy - r, cx + r, cy + r]
    d.ellipse(box, outline=bg_col, width=max(6, int(0.11 * S)))
    d.ellipse(box, outline=ring_col, width=max(3, int(0.055 * S)))
    d.line([(cx - r * 0.68, cy - r * 0.68), (cx + r * 0.68, cy + r * 0.68)], fill=bg_col, width=max(6, int(0.10 * S)))
    d.line([(cx - r * 0.68, cy - r * 0.68), (cx + r * 0.68, cy + r * 0.68)], fill=slash_col, width=max(3, int(0.045 * S)))
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def generic_pen(size: int, bg_col, edge_col, core_col, tip_col):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(0.10 * S, 0.10 * S), (0.36 * S, 0.22 * S), (0.86 * S, 0.72 * S), (0.72 * S, 0.86 * S), (0.22 * S, 0.36 * S)]
    d.polygon(pts, fill=bg_col, outline=edge_col)
    d.line([(0.24 * S, 0.24 * S), (0.76 * S, 0.76 * S)], fill=core_col, width=max(3, int(0.05 * S)))
    d.polygon([(0.10 * S, 0.10 * S), (0.26 * S, 0.18 * S), (0.18 * S, 0.26 * S)], fill=tip_col)
    return img.resize((size, size), Image.Resampling.LANCZOS), (round(0.10 * size), round(0.10 * size))


def b_help(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, angle = 0.34 * S, 0.40 * S, 0.21 * S, -28.0
    draw_brand(img, cx, cy, scale, angle_deg=angle, steel_tip=True)
    d = ImageDraw.Draw(img)
    qx, qy, r = 0.74 * S, 0.70 * S, 0.15 * S
    d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=B_OBSIDIAN, outline=B_SCARLET, width=max(2, int(0.03 * S)))
    d.arc([qx - r * 0.45, qy - r * 0.65, qx + r * 0.45, qy + r * 0.15], start=190, end=70, fill=B_BONE, width=max(2, int(0.035 * S)))
    d.line([(qx, qy + r * 0.08), (qx, qy + r * 0.28)], fill=B_BONE, width=max(2, int(0.035 * S)))
    dr = max(2, int(0.028 * S))
    d.ellipse([qx - dr, qy + r * 0.48 - dr, qx + dr, qy + r * 0.48 + dr], fill=B_SCARLET)
    tx, ty = rot_pt(cx, cy - 1.82 * scale, cx, cy, angle)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


# =============================================================================
#  THEME 2: PURE WINTER (Crystalline Ice Shard + Snow Frost, ZERO red)
# =============================================================================

def draw_ice_shard(
    base_img: Image.Image,
    cx: float,
    cy: float,
    scale: float,
    angle_deg: float = -30.0,
    crystallized: bool = False,
):
    """
    Sculpted Hexagonal Snow Crystal cursor:
    A crisp 6-pointed geometric snowflake prism with a slightly elongated snow-white
    leading crystal point at the top hotspot so clicking is pinpoint-accurate while
    keeping an unmistakable hexagonal snow-crystal silhouette.
    """
    S = base_img.size[0]
    sc = scale * (0.93 if crystallized else 1.0)

    def T(lx: float, ly: float) -> tuple[float, float]:
        return rot_pt(cx + lx * sc, cy + ly * sc, cx, cy, angle_deg)

    # 6-sided hexagonal crystal core + 6 radiating snowflake arms (arm 0 slightly elongated as click point)
    hex_r = 0.74
    hex_pts = []
    for k in range(6):
        a = math.radians(-90 + k * 60)
        hex_pts.append(T(math.cos(a) * hex_r, math.sin(a) * hex_r))

    inner_hex = []
    for k in range(6):
        a = math.radians(-90 + k * 60)
        inner_hex.append(T(math.cos(a) * 0.40, math.sin(a) * 0.40))

    arm_tips = []
    arm_branches = []
    for k in range(6):
        a = math.radians(-90 + k * 60)
        # Arm 0 (leading click spire) extends cleanly to 1.72; the other 5 symmetrical arms to 1.32
        length = 1.72 if k == 0 else 1.32
        ca, sa = math.cos(a), math.sin(a)
        tip = T(ca * length, sa * length)
        arm_tips.append((T(0.0, 0.0), tip))
        # Crisp geometric chevron branches on each hexagonal arm
        b_dist = 0.96 if k == 0 else 0.84
        bx, by = ca * b_dist, sa * b_dist
        b_len = 0.36 if k == 0 else 0.32
        for side in (-1, 1):
            ba = a + side * math.radians(52)
            arm_branches.append((T(bx, by), T(bx + math.cos(ba) * b_len, by + math.sin(ba) * b_len)))

    # Layer 1: Soft frost glow halo
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.polygon(hex_pts, fill=W_GLOW_HOT if crystallized else W_GLOW)
    for p0, p1 in arm_tips:
        gd.line([p0, p1], fill=W_GLOW_HOT if crystallized else W_GLOW, width=max(5, int(sc * 0.34)))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(1.8, sc * (0.24 if crystallized else 0.16))))
    base_img.alpha_composite(glow)

    # Layer 2: Midnight glacial-slate backing (guarantees crisp visibility on bright white screens!)
    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    w_back = max(5, int(sc * 0.34))
    w_arm = max(3, int(sc * 0.17))
    w_br_back = max(4, int(sc * 0.24))
    w_br = max(2, int(sc * 0.11))

    for p0, p1 in arm_tips:
        bd.line([p0, p1], fill=W_SLATE, width=w_back)
    for p0, p1 in arm_branches:
        bd.line([p0, p1], fill=W_SLATE, width=w_br_back)
    bd.polygon(hex_pts, fill=W_SLATE)
    bd.line(hex_pts + [hex_pts[0]], fill=W_SLATE, width=max(5, int(sc * 0.26)), joint="curve")

    # Layer 3: Faceted hexagonal crystal body (glacier blue + ice mist + snow facets)
    bd.polygon(hex_pts, fill=W_ICE if crystallized else W_DEEP)
    # Alternate 3 bright snow/mist crystal facets inside the hexagon for 3D gem depth
    center = T(0.0, 0.0)
    for k in range(6):
        tri = [center, hex_pts[k], hex_pts[(k + 1) % 6]]
        if crystallized:
            fcol = W_SNOW if k % 2 == 0 else W_MIST
        else:
            fcol = W_MIST if k in (0, 5, 2) else W_ICE if k in (1, 4) else W_DEEP
        bd.polygon(tri, fill=fcol)

    # Hexagonal outer rim highlight
    bd.line(hex_pts + [hex_pts[0]], fill=W_SNOW, width=max(2, int(sc * 0.11)), joint="curve")

    # Layer 4: Crisp radiating snow arms & branches
    for idx, (p0, p1) in enumerate(arm_tips):
        col = W_SNOW if (idx == 0 or crystallized) else W_MIST
        bd.line([p0, p1], fill=col, width=w_arm)
    for p0, p1 in arm_branches:
        bd.line([p0, p1], fill=W_SNOW if crystallized else W_MIST, width=w_br)

    # Inner hexagonal core jewel
    bd.polygon(inner_hex, fill=W_SNOW if crystallized else W_ICE, outline=W_SNOW)

    # Sharp pure-snow crystal diamond right at the leading click tip (arm 0)
    tip_poly = [T(0.0, -1.78), T(0.16, -1.32), T(0.0, -1.08), T(-0.16, -1.32)]
    bd.polygon(tip_poly, fill=W_SNOW)

    if crystallized:
        tx, ty = T(0.0, -1.52)
        fr = 0.34 * sc
        bd.ellipse([tx - fr, ty - fr, tx + fr, ty + fr], outline=W_SNOW, width=max(2, int(sc * 0.08)))

    base_img.alpha_composite(body)


def draw_snowflake(base_img: Image.Image, cx: float, cy: float, radius: float, rot_deg: float = 0.0, bright: bool = False):
    S = base_img.size[0]
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w_back = max(4, int(radius * 0.24))
    w_in = max(2, int(radius * 0.11))

    for col, w in ((W_SLATE, w_back), (W_SNOW if bright else W_MIST, w_in)):
        for k in range(6):
            ang = math.radians(rot_deg + k * 60.0)
            ca, sa = math.cos(ang), math.sin(ang)
            ex, ey = cx + ca * radius, cy + sa * radius
            d.line([(cx, cy), (ex, ey)], fill=col, width=w)
            # Tiny V-branches along each arm
            bx, by = cx + ca * radius * 0.56, cy + sa * radius * 0.56
            for side in (-1, 1):
                ba = ang + side * math.radians(48)
                d.line([(bx, by), (bx + math.cos(ba) * radius * 0.30, by + math.sin(ba) * radius * 0.30)], fill=col, width=max(1, int(w * 0.78)))

    r0 = radius * 0.20
    d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=W_SNOW if bright else W_ICE, outline=W_SLATE)
    base_img.alpha_composite(layer)


def w_normal(size: int, crystallized: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, angle = 0.48 * S, 0.50 * S, 0.245 * S, -32.0
    draw_ice_shard(img, cx, cy, scale, angle_deg=angle, crystallized=crystallized)
    tx, ty = rot_pt(cx, cy - 1.74 * scale, cx, cy, angle)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def w_link_frame(size: int, idx: int = 0, total: int = 12, crystallized: bool = False):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    phase = (idx / total) * math.tau
    pulse = 0.5 + 0.5 * math.sin(phase)
    cx, cy = 0.50 * S, 0.52 * S
    scale = (0.232 + 0.014 * pulse) * S
    draw_ice_shard(img, cx, cy, scale, angle_deg=0.0, crystallized=(pulse > 0.45 or crystallized))

    d = ImageDraw.Draw(img)
    for k in (0, 1):
        ang = phase + k * math.pi
        sx = cx + math.cos(ang) * 0.40 * S
        sy = cy + math.sin(ang) * 0.32 * S
        sr = max(2, int((0.032 + 0.012 * pulse) * S))
        col = W_SNOW if k == 0 else W_ICE
        d.polygon([(sx, sy - sr), (sx + sr, sy), (sx, sy + sr), (sx - sr, sy)], fill=col)

    tx, ty = cx, cy - 1.74 * (0.245 * S)
    return img.resize((size, size), Image.Resampling.LANCZOS), (round(tx / ss), max(0, round(ty / ss)))


def w_beam(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 0.5 * S
    top_y, bot_y = 0.12 * S, 0.88 * S
    w_out, w_in = max(4, int(0.08 * S)), max(2, int(0.035 * S))

    d.line([(cx, top_y), (cx, bot_y)], fill=W_SLATE, width=w_out)
    d.line([(cx - 0.14 * S, top_y), (cx, top_y + 0.08 * S), (cx + 0.14 * S, top_y)], fill=W_SLATE, width=w_out)
    d.line([(cx - 0.14 * S, bot_y), (cx, bot_y - 0.08 * S), (cx + 0.14 * S, bot_y)], fill=W_SLATE, width=w_out)

    d.line([(cx, top_y + 0.06 * S), (cx, bot_y - 0.06 * S)], fill=W_ICE, width=w_in)
    d.line([(cx - 0.13 * S, top_y), (cx, top_y + 0.08 * S), (cx + 0.13 * S, top_y)], fill=W_SNOW, width=w_in)
    d.line([(cx - 0.13 * S, bot_y), (cx, bot_y - 0.08 * S), (cx + 0.13 * S, bot_y)], fill=W_SNOW, width=w_in)

    r = 0.06 * S
    d.polygon([(cx, 0.5 * S - r), (cx + r * 0.7, 0.5 * S), (cx, 0.5 * S + r), (cx - r * 0.7, 0.5 * S)],
              fill=W_SNOW, outline=W_SLATE)
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def w_busy_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx = cy = 0.5 * S
    phase = (idx / total) * math.tau
    deg = math.degrees(phase)
    pulse = 0.5 + 0.5 * math.sin(phase)

    d = ImageDraw.Draw(img)
    box = [cx - 0.40 * S, cy - 0.40 * S, cx + 0.40 * S, cy + 0.40 * S]
    d.ellipse(box, outline=W_SLATE, width=max(5, int(0.085 * S)))
    d.arc(box, start=deg, end=deg + 140, fill=W_SNOW, width=max(3, int(0.045 * S)))
    d.arc(box, start=deg + 180, end=deg + 320, fill=W_ICE, width=max(3, int(0.045 * S)))

    draw_snowflake(img, cx, cy, radius=0.25 * S, rot_deg=deg * 0.5, bright=(pulse > 0.5))
    return img.resize((size, size), Image.Resampling.LANCZOS), (size // 2, size // 2)


def w_working_frame(size: int, idx: int, total: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, angle = 0.34 * S, 0.39 * S, 0.205 * S, -26.0
    draw_ice_shard(img, cx, cy, scale, angle_deg=angle)

    rcx, rcy, rr = 0.74 * S, 0.74 * S, 0.17 * S
    deg = math.degrees((idx / total) * math.tau)
    d = ImageDraw.Draw(img)
    box = [rcx - rr, rcy - rr, rcx + rr, rcy + rr]
    d.ellipse(box, outline=W_SLATE, width=max(4, int(0.065 * S)))
    d.arc(box, start=deg, end=deg + 145, fill=W_SNOW, width=max(2, int(0.036 * S)))
    d.arc(box, start=deg + 180, end=deg + 320, fill=W_ICE, width=max(2, int(0.036 * S)))

    tx, ty = rot_pt(cx, cy - 1.78 * scale, cx, cy, angle)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def w_help(size: int):
    ss = 4
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx, cy, scale, angle = 0.34 * S, 0.40 * S, 0.21 * S, -26.0
    draw_ice_shard(img, cx, cy, scale, angle_deg=angle)
    d = ImageDraw.Draw(img)
    qx, qy, r = 0.74 * S, 0.70 * S, 0.15 * S
    d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=W_SLATE, outline=W_ICE, width=max(2, int(0.03 * S)))
    d.arc([qx - r * 0.45, qy - r * 0.65, qx + r * 0.45, qy + r * 0.15], start=190, end=70, fill=W_SNOW, width=max(2, int(0.035 * S)))
    d.line([(qx, qy + r * 0.08), (qx, qy + r * 0.28)], fill=W_SNOW, width=max(2, int(0.035 * S)))
    dr = max(2, int(0.028 * S))
    d.ellipse([qx - dr, qy + r * 0.48 - dr, qx + dr, qy + r * 0.48 + dr], fill=W_ICE)
    tx, ty = rot_pt(cx, cy - 1.78 * scale, cx, cy, angle)
    return img.resize((size, size), Image.Resampling.LANCZOS), (max(0, round(tx / ss)), max(0, round(ty / ss)))


def save_theme(theme_name: str, static_specs, ani_specs):
    out_dir = ROOT_DIR / "worlds" / theme_name / "cursors"
    out_dir.mkdir(parents=True, exist_ok=True)
    sizes = [32, 48]
    previews = []

    for fname, fn in static_specs:
        frames = [fn(sz) for sz in sizes]
        (out_dir / fname).write_bytes(build_cur_bytes(frames))
        previews.append((fname, frames[1][0]))

    n_ani = 12
    for fname, fn, jiffies in ani_specs:
        ani_frames = []
        for i in range(n_ani):
            mf = [fn(sz, i, n_ani) for sz in sizes]
            cur_b = build_cur_bytes(mf)
            ani_frames.append(cur_b)
            if i == 0:
                previews.append((fname, mf[1][0]))
        (out_dir / fname).write_bytes(build_ani_bytes(ani_frames, jiffies=jiffies))

    # Build a dark/light split preview sheet
    cols = 6
    rows = math.ceil(len(previews) / cols)
    cell = 74
    sheet = Image.new("RGBA", (cols * cell, rows * cell), (16, 18, 24, 255))
    sd = ImageDraw.Draw(sheet)
    for idx, (_, im) in enumerate(previews):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell, r * cell
        sd.rectangle([x0 + cell // 2, y0 + 4, x0 + cell - 4, y0 + cell - 4], fill=(234, 238, 244, 255))
        sheet.paste(im, (x0 + (cell - 48) // 2, y0 + (cell - 48) // 2), im)
    sheet.save(out_dir / "preview.png")
    print(f"Generated theme '{theme_name}' ({len(previews)} cursors) -> {out_dir}")


def main():
    # 1. Pure Berserk Theme
    save_theme(
        "berserk",
        static_specs=[
            ("normal.cur", lambda sz: b_normal(sz, clenched=False)),
            ("normal_click.cur", lambda sz: b_normal(sz, clenched=True)),
            ("link_click.cur", lambda sz: b_link_frame(sz, 0, 12, clenched=True)),
            ("beam.cur", b_beam),
            ("cross.cur", lambda sz: generic_cross(sz, B_OBSIDIAN, B_STEEL, B_SCARLET)),
            ("help.cur", b_help),
            ("no.cur", lambda sz: generic_no(sz, B_OBSIDIAN, B_SCARLET, B_STEEL)),
            ("ns.cur", lambda sz: generic_resize(sz, 0, B_OBSIDIAN, B_STEEL, B_SCARLET)),
            ("ew.cur", lambda sz: generic_resize(sz, 90, B_OBSIDIAN, B_STEEL, B_SCARLET)),
            ("nwse.cur", lambda sz: generic_resize(sz, -45, B_OBSIDIAN, B_STEEL, B_SCARLET)),
            ("nesw.cur", lambda sz: generic_resize(sz, 45, B_OBSIDIAN, B_STEEL, B_SCARLET)),
            ("move.cur", lambda sz: generic_move(sz, B_OBSIDIAN, B_BONE, B_STEEL, B_SCARLET)),
            ("up.cur", lambda sz: b_link_frame(sz, 0, 12, clenched=False)),
            ("pen.cur", lambda sz: generic_pen(sz, B_OBSIDIAN, B_STEEL, B_SCARLET, B_BONE)),
        ],
        ani_specs=[
            ("link.ani", lambda sz, i, n: b_link_frame(sz, i, n, clenched=False), 6),
            ("busy.ani", b_busy_frame, 5),
            ("working.ani", b_working_frame, 5),
        ],
    )

    # 2. Pure Winter Theme
    save_theme(
        "winter",
        static_specs=[
            ("normal.cur", lambda sz: w_normal(sz, crystallized=False)),
            ("normal_click.cur", lambda sz: w_normal(sz, crystallized=True)),
            ("link_click.cur", lambda sz: w_link_frame(sz, 0, 12, crystallized=True)),
            ("beam.cur", w_beam),
            ("cross.cur", lambda sz: generic_cross(sz, W_SLATE, W_SNOW, W_ICE)),
            ("help.cur", w_help),
            ("no.cur", lambda sz: generic_no(sz, W_SLATE, W_ICE, W_SNOW)),
            ("ns.cur", lambda sz: generic_resize(sz, 0, W_SLATE, W_SNOW, W_ICE)),
            ("ew.cur", lambda sz: generic_resize(sz, 90, W_SLATE, W_SNOW, W_ICE)),
            ("nwse.cur", lambda sz: generic_resize(sz, -45, W_SLATE, W_SNOW, W_ICE)),
            ("nesw.cur", lambda sz: generic_resize(sz, 45, W_SLATE, W_SNOW, W_ICE)),
            ("move.cur", lambda sz: generic_move(sz, W_SLATE, W_SNOW, W_MIST, W_ICE)),
            ("up.cur", lambda sz: w_link_frame(sz, 0, 12, crystallized=False)),
            ("pen.cur", lambda sz: generic_pen(sz, W_SLATE, W_SNOW, W_ICE, W_SNOW)),
        ],
        ani_specs=[
            ("link.ani", lambda sz, i, n: w_link_frame(sz, i, n, crystallized=False), 6),
            ("busy.ani", w_busy_frame, 5),
            ("working.ani", w_working_frame, 5),
        ],
    )


if __name__ == "__main__":
    main()
