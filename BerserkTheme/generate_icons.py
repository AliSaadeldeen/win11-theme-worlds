r"""
Generate crisp multi-size (16, 32, 48, 256) minimalist Berserk-inspired Windows .ico files:
  - recycle_empty.ico
  - recycle_full.ico
  - this_pc.ico
  - folder_berserk.ico
Palette: Obsidian / Charcoal (#121318, #20222B), Forged Ivory (#EAE4E0), Deep Crimson (#A31621 / #DF2636).
"""

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

THEME_DIR = Path(__file__).resolve().parent
ICONS_DIR = THEME_DIR / "icons"

OBSIDIAN = (14, 15, 20, 255)
CHARCOAL = (28, 30, 38, 255)
CHARCOAL_HI = (46, 49, 60, 255)
IVORY = (234, 228, 224, 255)
IVORY_DIM = (156, 150, 148, 255)
CRIMSON = (163, 22, 33, 255)         # #A31621
CRIMSON_BRIGHT = (224, 36, 52, 255)
CRIMSON_GLOW = (176, 20, 34, 150)

ICO_SIZES = [(16, 16), (32, 32), (48, 48), (256, 256)]


def draw_brand_emblem(img: Image.Image, cx: float, cy: float, s: float, glow_alpha: int = 150):
    S = img.size[0]
    spine = [(cx, cy - 1.45 * s), (cx, cy + 1.45 * s)]
    l_horn = [(cx - 0.68 * s, cy - 1.25 * s), (cx, cy - 0.56 * s)]
    r_horn = [(cx + 0.68 * s, cy - 1.25 * s), (cx, cy - 0.56 * s)]
    d1 = [(cx, cy - 0.88 * s), (cx + 0.74 * s, cy - 0.14 * s), (cx, cy + 0.36 * s), (cx - 0.74 * s, cy - 0.14 * s)]
    d2 = [(cx, cy + 0.22 * s), (cx + 0.58 * s, cy + 0.82 * s), (cx, cy + 1.40 * s), (cx - 0.58 * s, cy + 0.82 * s)]

    def stroke(draw: ImageDraw.ImageDraw, col, w: int):
        draw.line(spine, fill=col, width=w)
        draw.line(l_horn, fill=col, width=w)
        draw.line(r_horn, fill=col, width=w)
        draw.line(d1 + [d1[0]], fill=col, width=w, joint="curve")
        draw.line(d2 + [d2[0]], fill=col, width=w, joint="curve")

    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    stroke(gd, (200, 22, 36, glow_alpha), max(4, int(s * 0.34)))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(2.0, s * 0.22)))
    img.alpha_composite(glow)

    d = ImageDraw.Draw(img)
    stroke(d, CRIMSON, max(3, int(s * 0.22)))
    stroke(d, CRIMSON_BRIGHT, max(2, int(s * 0.10)))


def render_recycle(full: bool) -> Image.Image:
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Subtle crimson aura behind full urn
    if full:
        aura = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ad = ImageDraw.Draw(aura)
        ad.ellipse([110, 60, 402, 260], fill=(185, 22, 36, 175))
        aura = aura.filter(ImageFilter.GaussianBlur(radius=28))
        img.alpha_composite(aura)

    # Forged obsidian tapered vessel / chalice silhouette
    body_pts = [
        (114, 134),
        (398, 134),
        (356, 444),
        (256, 468),
        (156, 444),
    ]
    d.polygon(body_pts, fill=OBSIDIAN)
    # Right subtle steel bevel facet
    d.polygon([(256, 134), (394, 134), (352, 440), (256, 462)], fill=CHARCOAL)

    # Recessed dark vertical ribs
    for x_top, x_bot in ((184, 198), (256, 256), (328, 314)):
        d.line([(x_top, 172), (x_bot, 424)], fill=(42, 44, 54, 255), width=7)

    # Crisp forged ivory outer frame & top rim
    d.line(body_pts + [body_pts[0]], fill=IVORY_DIM, width=8, joint="curve")
    d.rounded_rectangle([96, 112, 416, 144], radius=10, fill=CHARCOAL_HI, outline=IVORY, width=6)

    if full:
        # Overflowing crimson embers & shard fragments
        shards = [
            [(156, 112), (204, 54), (242, 112)],
            [(224, 112), (266, 38), (314, 112)],
            [(292, 112), (344, 60), (368, 112)],
        ]
        for sh in shards:
            d.polygon(sh, fill=CRIMSON, outline=CRIMSON_BRIGHT)
        # Floating crimson embers above rim
        for ex, ey, er in ((174, 48, 8), (258, 26, 10), (336, 46, 7), (222, 72, 6), (300, 68, 7)):
            d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=CRIMSON_BRIGHT)
        # Glowing Brand seal on front of full urn
        draw_brand_emblem(img, 256, 300, 62, glow_alpha=210)
    else:
        # Quiet subtle etched ivory Brand outline on empty urn
        draw_brand_emblem(img, 256, 300, 48, glow_alpha=60)
        # Thin dark inner lid line emphasizing emptiness
        d.line([(132, 128), (380, 128)], fill=OBSIDIAN, width=5)

    return img.resize((256, 256), Image.Resampling.LANCZOS)


def render_this_pc() -> Image.Image:
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Subtle ambient crimson glow behind screen
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rounded_rectangle([54, 72, 458, 356], radius=24, fill=(163, 22, 33, 95))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=20))
    img.alpha_composite(glow)

    # Stand neck & angular obsidian base
    d.polygon([(224, 352), (288, 352), (304, 424), (208, 424)], fill=CHARCOAL, outline=IVORY_DIM)
    d.rounded_rectangle([144, 418, 368, 446], radius=8, fill=OBSIDIAN, outline=IVORY, width=6)
    d.line([(190, 432), (322, 432)], fill=CRIMSON, width=5)

    # Sleek obsidian monitor frame with forged ivory trim
    d.rounded_rectangle([56, 74, 456, 356], radius=20, fill=OBSIDIAN, outline=IVORY, width=9)
    # Inner screen cavity
    d.rounded_rectangle([80, 98, 432, 332], radius=10, fill=(18, 19, 26, 255), outline=(52, 54, 66, 255), width=3)

    # Subtle diagonal obsidian reflection sheen on screen
    d.polygon([(82, 100), (260, 100), (160, 330), (82, 330)], fill=(25, 27, 36, 170))

    # Crisp crimson eclipse ring + Brand of Sacrifice centerpiece on screen
    d.ellipse([166, 126, 346, 306], outline=(110, 14, 24, 200), width=5)
    draw_brand_emblem(img, 256, 216, 54, glow_alpha=185)

    return img.resize((256, 256), Image.Resampling.LANCZOS)


def render_folder() -> Image.Image:
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Back folder tab silhouette
    back_pts = [
        (48, 118),
        (206, 118),
        (246, 158),
        (464, 158),
        (464, 426),
        (48, 426),
    ]
    d.polygon(back_pts, fill=CHARCOAL_HI, outline=IVORY_DIM)
    d.line(back_pts + [back_pts[0]], fill=IVORY_DIM, width=6, joint="curve")

    # Crimson accent strip tucked under the tab
    d.rectangle([58, 166, 454, 184], fill=CRIMSON)

    # Front obsidian folder plate
    d.rounded_rectangle([46, 178, 466, 432], radius=16, fill=OBSIDIAN, outline=IVORY, width=8)
    # Subtle beveled lower half
    d.rounded_rectangle([54, 186, 458, 424], radius=12, fill=(20, 21, 28, 255))
    d.polygon([(54, 186), (458, 186), (458, 290), (54, 330)], fill=(26, 28, 36, 180))

    # Centered crimson Brand of Sacrifice seal
    draw_brand_emblem(img, 256, 306, 58, glow_alpha=185)

    return img.resize((256, 256), Image.Resampling.LANCZOS)


def main():
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    specs = [
        ("recycle_empty.ico", render_recycle(full=False)),
        ("recycle_full.ico", render_recycle(full=True)),
        ("this_pc.ico", render_this_pc()),
        ("folder_berserk.ico", render_folder()),
    ]

    preview = Image.new("RGBA", (600, 180), (16, 17, 22, 255))
    for idx, (fname, im256) in enumerate(specs):
        out_path = ICONS_DIR / fname
        im256.save(out_path, format="ICO", sizes=ICO_SIZES)
        thumb = im256.resize((120, 120), Image.Resampling.LANCZOS)
        preview.paste(thumb, (24 + idx * 144, 30), thumb)
        print(f"Generated {fname} ({out_path.stat().st_size:,} bytes)")

    preview.save(ICONS_DIR / "preview_icons.png")


if __name__ == "__main__":
    main()
