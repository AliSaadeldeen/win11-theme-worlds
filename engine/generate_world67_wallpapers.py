r"""
Generate crisp, painterly 1920x1080 PNG desktop & lock screen wallpapers (plus browser NTP copies)
for World 6 (One Piece: Gear 5 / Nika Dawn & Cloud) and World 7 (Inscryption: Cabin Noir / Wood & Bone).
100% portable (uses relative Path(__file__)).
"""

import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
W, H = 1920, 1080


def vertical_gradient(stops: list[tuple[float, tuple[int, int, int]]]) -> Image.Image:
    grad = Image.new("RGB", (1, H))
    px = grad.load()
    for y in range(H):
        t = y / (H - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                px[0, y] = tuple(int(c0[k] + (c1[k] - c0[k]) * u) for k in range(3))
                break
    return grad.resize((W, H), Image.Resampling.BILINEAR)


def add_grain(img: Image.Image, strength: int = 4, seed: int = 13) -> Image.Image:
    rng = random.Random(seed)
    gw, gh = 480, 270
    noise = Image.new("L", (gw, gh))
    noise.putdata([128 + rng.randint(-strength, strength) for _ in range(gw * gh)])
    noise = noise.resize((W, H), Image.Resampling.BILINEAR)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov.putalpha(Image.eval(noise, lambda v: abs(v - 128) * 3))
    out = img.convert("RGBA")
    out.alpha_composite(ov)
    return out.convert("RGB")


# =============================================================================
#  ONE PIECE: GEAR 5 / NIKA DAWN & CLOUD
# =============================================================================

def render_onepiece_wallpaper() -> Image.Image:
    """
    Left two-thirds: calm deep twilight indigo (#1A1B2E) starry dusk sky for icons.
    Right third: warm dawn-gold moonrise behind stylized billowing parchment-white Nika
    clouds with golden rim light and subtle violet-haki horizon wisps.
    """
    base = vertical_gradient([
        (0.0, (16, 17, 34)),
        (0.55, (24, 25, 46)),
        (0.84, (36, 30, 62)),
        (1.0, (22, 18, 38)),
    ]).convert("RGBA")

    # Subtle distant stars across upper twilight sky
    stars = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stars)
    rng = random.Random(56)
    for _ in range(140):
        sx = rng.randint(20, W - 20)
        sy = rng.randint(15, 680)
        sr = 1 if rng.random() < 0.78 else 2
        a = rng.randint(35, 125)
        col = (244, 241, 234, a) if rng.random() < 0.8 else (245, 183, 0, a)
        sd.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=col)
    base.alpha_composite(stars)

    # Violet-haki atmospheric horizon wisps & dawn-gold moonrise glow on right third
    mx, my = 1480, 445
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    # Violet haki sweep low on horizon
    gd.ellipse([760, 740, 2060, 1140], fill=(155, 93, 229, 54))
    gd.ellipse([1020, 640, 1980, 1020], fill=(155, 93, 229, 44))
    # Warm dawn-gold moon halo
    gd.ellipse([mx - 420, my - 380, mx + 420, my + 420], fill=(245, 183, 0, 56))
    gd.ellipse([mx - 240, my - 240, mx + 240, my + 240], fill=(255, 220, 120, 72))
    base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=95)))

    # Crisp luminous dawn-gold full moon / Nika sun disc
    moon = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    md = ImageDraw.Draw(moon)
    mr = 146
    md.ellipse([mx - mr - 10, my - mr - 10, mx + mr + 10, my + mr + 10], fill=(245, 183, 0, 90))
    base.alpha_composite(moon.filter(ImageFilter.GaussianBlur(radius=14)))
    md2 = ImageDraw.Draw(base)
    md2.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(250, 232, 184, 248))
    md2.ellipse([mx - mr + 8, my - mr + 8, mx + mr - 4, my + mr - 4], fill=(255, 246, 220, 245))
    # Subtle golden crescent rim highlight
    md2.arc([mx - mr, my - mr, mx + mr, my + mr], start=210, end=30, fill=(245, 183, 0, 220), width=4)

    # Soft ethereal violet-gold Nika cloud wisps trailing gently off the moon horizon
    ribbon = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rb = ImageDraw.Draw(ribbon)
    rb.ellipse([mx - 260, my - 90, mx + 290, my + 120], outline=(244, 241, 234, 95), width=26)
    rb.ellipse([mx - 320, my - 40, mx + 310, my + 155], outline=(155, 93, 229, 85), width=22)
    base.alpha_composite(ribbon.filter(ImageFilter.GaussianBlur(radius=22)))

    # Sculpted billowing parchment-white clouds layered across lower-right third
    def draw_cloud_bank(circles, fill_col, rim_col, blur_r=2):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cd = ImageDraw.Draw(layer)
        # Golden rim slightly offset upward toward moon
        for cx, cy, cr in circles:
            cd.ellipse([cx - cr, cy - cr - 5, cx + cr, cy + cr - 5], fill=rim_col)
        for cx, cy, cr in circles:
            cd.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=fill_col)
        if blur_r > 0:
            layer = layer.filter(ImageFilter.GaussianBlur(radius=blur_r))
        base.alpha_composite(layer)

    # Far violet-indigo mist bank
    draw_cloud_bank(
        [(1020, 880, 160), (1180, 830, 195), (1380, 770, 225), (1600, 740, 235), (1820, 760, 220), (1940, 820, 190)],
        fill_col=(44, 38, 76, 210),
        rim_col=(155, 93, 229, 130),
        blur_r=6,
    )
    # Mid warm-lit twilight cloud bank
    draw_cloud_bank(
        [(1120, 940, 145), (1280, 875, 170), (1450, 820, 185), (1640, 800, 190), (1820, 845, 180)],
        fill_col=(74, 68, 108, 225),
        rim_col=(245, 183, 0, 165),
        blur_r=3,
    )
    # Foreground crisp parchment-white billowing Nika clouds with dawn-gold top rim
    draw_cloud_bank(
        [(1220, 985, 115), (1360, 930, 135), (1510, 895, 150), (1675, 890, 148), (1835, 930, 145), (1950, 975, 130)],
        fill_col=(228, 223, 214, 240),
        rim_col=(255, 214, 96, 235),
        blur_r=1,
    )
    # Dark calm twilight sea silhouette along very bottom
    d_sea = ImageDraw.Draw(base)
    d_sea.rectangle([0, 995, W, H], fill=(15, 16, 30, 255))
    # Subtle golden moon reflection shimmer on water under right third
    refl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(refl)
    for ry in range(1004, 1072, 7):
        rw = max(24, int(190 * (1.0 - (ry - 1004) / 85.0)))
        rd.line([(mx - rw, ry), (mx + rw, ry)], fill=(245, 183, 0, 110), width=3)
    base.alpha_composite(refl.filter(ImageFilter.GaussianBlur(radius=3)))

    # Keep left half extra calm & uncluttered for desktop icons
    return add_grain(base.convert("RGB"), strength=3, seed=56)


def render_onepiece_lockscreen() -> Image.Image:
    """Clean dark-indigo open sky above a faint golden-violet horizon cloud band for the clock."""
    base = vertical_gradient([
        (0.0, (13, 14, 28)),
        (0.65, (22, 23, 44)),
        (0.88, (38, 32, 64)),
        (1.0, (18, 17, 34)),
    ]).convert("RGBA")

    # Faint stars
    stars = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stars)
    rng = random.Random(57)
    for _ in range(95):
        sx, sy = rng.randint(20, W - 20), rng.randint(20, 740)
        sd.ellipse([sx - 1, sy - 1, sx + 1, sy + 1], fill=(244, 241, 234, rng.randint(35, 105)))
    base.alpha_composite(stars)

    # Soft golden dawn horizon band + violet wisp
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([260, 790, 1660, 1120], fill=(245, 183, 0, 58))
    gd.ellipse([120, 830, 1800, 1160], fill=(155, 93, 229, 44))
    base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=85)))

    # Low horizontal stylized cloud silhouettes along bottom
    clouds = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(clouds)
    for cx, cy, cr in ((140, 990, 150), (380, 975, 170), (660, 985, 160), (960, 960, 185),
                       (1260, 975, 175), (1560, 985, 165), (1820, 975, 160)):
        cd.ellipse([cx - cr, cy - cr - 4, cx + cr, cy + cr - 4], fill=(245, 183, 0, 145))
        cd.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(24, 24, 44, 245))
    base.alpha_composite(clouds.filter(ImageFilter.GaussianBlur(radius=3)))

    return add_grain(base.convert("RGB"), strength=3, seed=57)


# =============================================================================
#  INSCRYPTION: CABIN NOIR / CANDLELIT WOOD & BONE
# =============================================================================

def render_inscryption_wallpaper() -> Image.Image:
    """
    Left two-thirds: dark shadowed walnut cabin wood grain / deep vignette for icons.
    Right third: atmospheric candlelit wooden table silhouette with warm amber candle
    glow, stylized carved-bone playing cards emerging from shadow, and eerie sage mist.
    """
    base = vertical_gradient([
        (0.0, (14, 10, 8)),
        (0.6, (22, 16, 12)),
        (1.0, (16, 12, 9)),
    ]).convert("RGBA")

    # Subtle vertical/horizontal dark walnut cabin wood grain texture
    wood = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wood)
    rng = random.Random(88)
    for y in range(0, H, 5):
        a = rng.randint(6, 18)
        col = (38, 28, 20, a) if rng.random() < 0.6 else (10, 7, 5, a)
        wd.line([(0, y), (W, y + rng.randint(-2, 2))], fill=col, width=2)
    # Subtle plank seams on the table surface (lower third)
    for py in (760, 875, 995):
        wd.line([(0, py), (W, py)], fill=(8, 6, 4, 140), width=3)
    base.alpha_composite(wood)

    # Warm candlelit amber pool + faint eerie sage-green cabin forest mist on right third
    cx, cy = 1520, 560
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    # Faint eerie sage-green shadow mist behind right edge
    gd.ellipse([960, 120, 1980, 760], fill=(92, 112, 94, 34))
    # Warm dim candle amber illumination pool
    gd.ellipse([cx - 440, cy - 340, cx + 440, cy + 440], fill=(224, 142, 69, 64))
    gd.ellipse([cx - 190, cy - 170, cx + 190, cy + 210], fill=(255, 192, 112, 82))
    base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=95)))

    # Candle silhouette & flickering flame at (1540, 540)
    scene = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scene)
    # Dark wrought-iron candlestick holder resting on table (y=790)
    sd.ellipse([1485, 765, 1615, 805], fill=(14, 10, 8, 255), outline=(92, 64, 42, 180), width=2)
    sd.rectangle([1526, 565, 1574, 780], fill=(214, 198, 172, 235))
    # Shaded left side of wax candle + melting drips
    sd.rectangle([1526, 565, 1546, 780], fill=(146, 130, 108, 235))
    sd.rounded_rectangle([1558, 575, 1568, 635], radius=4, fill=(235, 222, 198, 230))
    sd.line([(1550, 548), (1550, 566)], fill=(20, 15, 12, 255), width=3)
    # Glowing teardrop candle flame
    flame_glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(flame_glow).ellipse([1518, 490, 1582, 570], fill=(255, 184, 92, 175))
    base.alpha_composite(flame_glow.filter(ImageFilter.GaussianBlur(radius=18)))
    sd.polygon([(1550, 496), (1564, 534), (1550, 552), (1536, 534)], fill=(255, 210, 128, 250))
    sd.polygon([(1550, 514), (1557, 536), (1550, 548), (1543, 536)], fill=(255, 246, 220, 255))

    # Stylized fanned bone-parchment card deck geometry emerging from shadow on the table
    def draw_card(center_x, center_y, cw, ch, rot_deg, rim_alpha=185, sigil="eye"):
        card = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        x0, y0, x1, y1 = 20, 20, 20 + cw, 20 + ch
        cd.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=(26, 20, 15, 245), outline=(216, 204, 184, rim_alpha), width=3)
        cd.rounded_rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], radius=6, outline=(140, 124, 104, int(rim_alpha * 0.65)), width=1)
        mcx, mcy = (x0 + x1) // 2, (y0 + y1) // 2
        if sigil == "eye":
            cd.polygon([(mcx - 34, mcy), (mcx, mcy - 22), (mcx + 34, mcy), (mcx, mcy + 22)],
                       outline=(224, 142, 69, rim_alpha), fill=(36, 24, 16, 220), width=2)
            cd.ellipse([mcx - 10, mcy - 10, mcx + 10, mcy + 10], fill=(224, 142, 69, rim_alpha))
        elif sigil == "diamond":
            cd.polygon([(mcx, mcy - 34), (mcx + 24, mcy), (mcx, mcy + 34), (mcx - 24, mcy)],
                       outline=(146, 186, 150, rim_alpha), width=2)
        elif sigil == "flame":
            cd.polygon([(mcx, mcy - 28), (mcx + 18, mcy + 8), (mcx, mcy + 24), (mcx - 18, mcy + 8)],
                       outline=(216, 204, 184, rim_alpha), width=2)
        rot = card.rotate(rot_deg, resample=Image.Resampling.BICUBIC, expand=True)
        base.alpha_composite(rot, (int(center_x - rot.width // 2), int(center_y - rot.height // 2)))

    draw_card(1260, 820, 118, 168, 18, rim_alpha=125, sigil="diamond")
    draw_card(1345, 795, 124, 176, 6, rim_alpha=175, sigil="flame")
    draw_card(1425, 810, 126, 180, -9, rim_alpha=225, sigil="eye")

    base.alpha_composite(scene)

    # Strong quiet dark vignette on the left half so desktop icons pop effortlessly
    vig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    for x in range(0, 1080, 10):
        a = int(175 * (1.0 - x / 1080.0))
        vd.line([(x, 0), (x, H)], fill=(12, 9, 7, a), width=10)
    base.alpha_composite(vig)

    return add_grain(base.convert("RGB"), strength=4, seed=88)


def render_inscryption_lockscreen() -> Image.Image:
    """Minimalist pitch-dark pine forest & dim candle-amber fog beneath quiet dark sky for clock."""
    base = vertical_gradient([
        (0.0, (11, 8, 6)),
        (0.62, (18, 14, 10)),
        (0.86, (28, 22, 16)),
        (1.0, (12, 9, 7)),
    ]).convert("RGBA")

    # Faint eerie sage-green & dim candle-amber mist along lower third
    fog = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fog)
    fd.ellipse([220, 720, 1700, 1140], fill=(92, 112, 94, 42))
    fd.ellipse([660, 770, 1260, 1090], fill=(224, 142, 69, 64))
    base.alpha_composite(fog.filter(ImageFilter.GaussianBlur(radius=90)))

    # Pitch-dark minimalist pine forest silhouettes along bottom horizon
    trees = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(trees)
    rng = random.Random(91)
    for tx in range(-20, W + 40, 44):
        # Leave slight breathing gap in center for tiny dim cabin window glow
        if 910 < tx < 1010:
            continue
        th = rng.randint(140, 290)
        tw = rng.randint(28, 56)
        ty = H - th
        td.polygon([(tx, ty), (tx + tw, H), (tx - tw, H)], fill=(9, 7, 5, 255))
    # Tiny distant glowing candlelit cabin window silhouette at center-bottom (x=960, y=935)
    td.rectangle([944, 916, 976, 954], fill=(224, 142, 69, 215))
    td.line([(960, 916), (960, 954)], fill=(14, 10, 8, 255), width=3)
    td.line([(944, 935), (976, 935)], fill=(14, 10, 8, 255), width=3)
    base.alpha_composite(trees)

    return add_grain(base.convert("RGB"), strength=4, seed=91)


def main():
    op_w = render_onepiece_wallpaper()
    op_w.save(ROOT / "worlds/onepiece/assets/onepiece_wallpaper.png", "PNG", optimize=True)
    op_w.save(ROOT / "worlds/onepiece/browser_theme/images/ntp_background.png", "PNG")
    render_onepiece_lockscreen().save(ROOT / "worlds/onepiece/assets/onepiece_lockscreen.png", "PNG", optimize=True)

    in_w = render_inscryption_wallpaper()
    in_w.save(ROOT / "worlds/inscryption/assets/inscryption_wallpaper.png", "PNG", optimize=True)
    in_w.save(ROOT / "worlds/inscryption/browser_theme/images/ntp_background.png", "PNG")
    render_inscryption_lockscreen().save(ROOT / "worlds/inscryption/assets/inscryption_lockscreen.png", "PNG", optimize=True)
    print("Generated One Piece & Inscryption 1920x1080 PNG wallpapers & browser NTP copies!")


if __name__ == "__main__":
    main()
