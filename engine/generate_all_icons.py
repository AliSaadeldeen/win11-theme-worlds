r"""
Generate complete multi-size (16, 32, 48, 256) Windows .ico icon sets for BOTH themes:
  - BerserkTheme/icons/  (Obsidian + Forged Ivory + Deep Crimson #A31621 Brand)
  - WinterTheme/icons/   (Midnight Slate + Snow White + Ice Cyan #6ECBFF Hexagonal Frost)

Icons generated per theme:
  - recycle_empty.ico
  - recycle_full.ico
  - this_pc.ico
  - user_folder.ico
  - network.ico
  - folder_berserk.ico / folder_winter.ico
  - folder_downloads.ico
  - folder_documents.ico
  - folder_pictures.ico
"""

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT_DIR = Path(__file__).resolve().parent.parent
ICO_SIZES = [(16, 16), (32, 32), (48, 48), (256, 256)]

PALETTES = {
    "berserk": {
        "dir": ROOT_DIR / "worlds" / "berserk" / "icons",
        "folder_name": "folder_berserk.ico",
        "bg": (14, 15, 20, 255),
        "mid": (28, 30, 38, 255),
        "hi": (46, 49, 60, 255),
        "rim": (234, 228, 224, 255),
        "rim_dim": (156, 150, 148, 255),
        "accent": (163, 22, 33, 255),
        "accent_bright": (228, 38, 54, 255),
        "glow_rgb": (195, 22, 36),
    },
    "winter": {
        "dir": ROOT_DIR / "worlds" / "winter" / "icons",
        "folder_name": "folder_winter.ico",
        "bg": (12, 22, 36, 255),
        "mid": (22, 40, 64, 255),
        "hi": (38, 66, 98, 255),
        "rim": (244, 251, 255, 255),
        "rim_dim": (148, 194, 224, 255),
        "accent": (56, 152, 214, 255),
        "accent_bright": (132, 214, 255, 255),
        "glow_rgb": (110, 205, 255),
    },
    "doom": {
        "dir": ROOT_DIR / "worlds" / "doom" / "icons",
        "folder_name": "folder_doom.ico",
        "bg": (16, 20, 18, 255),
        "mid": (28, 34, 31, 255),
        "hi": (48, 58, 53, 255),
        "rim": (184, 194, 188, 255),
        "rim_dim": (122, 134, 127, 255),
        "accent": (31, 138, 76, 255),
        "accent_bright": (46, 204, 113, 255),
        "glow_rgb": (46, 204, 113),
    },
    "daredevil": {
        "dir": ROOT_DIR / "worlds" / "daredevil" / "icons",
        "folder_name": "folder_daredevil.ico",
        "bg": (11, 11, 14, 255),
        "mid": (24, 14, 16, 255),
        "hi": (43, 17, 18, 255),
        "rim": (228, 222, 224, 255),
        "rim_dim": (150, 96, 100, 255),
        "accent": (200, 29, 37, 255),
        "accent_bright": (255, 90, 95, 255),
        "glow_rgb": (255, 90, 95),
    },
    "tva": {
        "dir": ROOT_DIR / "worlds" / "tva" / "icons",
        "folder_name": "folder_tva.ico",
        "bg": (20, 17, 14, 255),
        "mid": (33, 28, 22, 255),
        "hi": (54, 44, 34, 255),
        "rim": (244, 232, 206, 255),
        "rim_dim": (166, 140, 104, 255),
        "accent": (212, 139, 40, 255),
        "accent_bright": (244, 201, 93, 255),
        "glow_rgb": (244, 201, 93),
    },
    "onepiece": {
        "dir": ROOT_DIR / "worlds" / "onepiece" / "icons",
        "folder_name": "folder_onepiece.ico",
        "bg": (26, 27, 46, 255),
        "mid": (38, 40, 68, 255),
        "hi": (56, 58, 96, 255),
        "rim": (244, 241, 234, 255),
        "rim_dim": (168, 166, 186, 255),
        "accent": (245, 183, 0, 255),
        "accent_bright": (255, 222, 102, 255),
        "glow_rgb": (245, 183, 0),
    },
    "inscryption": {
        "dir": ROOT_DIR / "worlds" / "inscryption" / "icons",
        "folder_name": "folder_inscryption.ico",
        "bg": (24, 18, 14, 255),
        "mid": (38, 29, 22, 255),
        "hi": (58, 46, 36, 255),
        "rim": (216, 204, 184, 255),
        "rim_dim": (132, 128, 114, 255),
        "accent": (224, 142, 69, 255),
        "accent_bright": (255, 196, 120, 255),
        "glow_rgb": (224, 142, 69),
    },
}


def draw_emblem(img: Image.Image, theme: str, cx: float, cy: float, s: float, glow_alpha: int = 160):
    p = PALETTES[theme]
    S = img.size[0]
    if theme == "berserk":
        spine = [(cx, cy - 1.45 * s), (cx, cy + 1.45 * s)]
        l_horn = [(cx - 0.68 * s, cy - 1.25 * s), (cx, cy - 0.56 * s)]
        r_horn = [(cx + 0.68 * s, cy - 1.25 * s), (cx, cy - 0.56 * s)]
        d1 = [(cx, cy - 0.88 * s), (cx + 0.74 * s, cy - 0.14 * s), (cx, cy + 0.36 * s), (cx - 0.74 * s, cy - 0.14 * s)]
        d2 = [(cx, cy + 0.22 * s), (cx + 0.58 * s, cy + 0.82 * s), (cx, cy + 1.40 * s), (cx - 0.58 * s, cy + 0.82 * s)]

        def stroke(draw, col, w):
            draw.line(spine, fill=col, width=w)
            draw.line(l_horn, fill=col, width=w)
            draw.line(r_horn, fill=col, width=w)
            draw.line(d1 + [d1[0]], fill=col, width=w, joint="curve")
            draw.line(d2 + [d2[0]], fill=col, width=w, joint="curve")

        glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        stroke(ImageDraw.Draw(glow), (*p["glow_rgb"], glow_alpha), max(4, int(s * 0.34)))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(2.0, s * 0.22))))
        d = ImageDraw.Draw(img)
        stroke(d, p["accent"], max(3, int(s * 0.22)))
        stroke(d, p["accent_bright"], max(2, int(s * 0.10)))
    elif theme == "winter":
        # Hexagonal snow crystal emblem
        hex_pts = [(cx + math.cos(math.radians(-90 + k * 60)) * s * 0.72,
                    cy + math.sin(math.radians(-90 + k * 60)) * s * 0.72) for k in range(6)]
        arms = []
        branches = []
        for k in range(6):
            a = math.radians(-90 + k * 60)
            ca, sa = math.cos(a), math.sin(a)
            arms.append([(cx, cy), (cx + ca * s * 1.38, cy + sa * s * 1.38)])
            bx, by = cx + ca * s * 0.88, cy + sa * s * 0.88
            for side in (-1, 1):
                ba = a + side * math.radians(52)
                branches.append([(bx, by), (bx + math.cos(ba) * s * 0.36, by + math.sin(ba) * s * 0.36)])

        glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.polygon(hex_pts, fill=(*p["glow_rgb"], glow_alpha))
        for seg in arms:
            gd.line(seg, fill=(*p["glow_rgb"], glow_alpha), width=max(4, int(s * 0.28)))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(2.0, s * 0.22))))

        d = ImageDraw.Draw(img)
        d.polygon(hex_pts, fill=p["accent"], outline=p["rim"])
        for seg in arms:
            d.line(seg, fill=p["accent_bright"], width=max(3, int(s * 0.18)))
            d.line(seg, fill=p["rim"], width=max(2, int(s * 0.08)))
        for seg in branches:
            d.line(seg, fill=p["rim"], width=max(2, int(s * 0.10)))
        r0 = s * 0.28
        d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=p["rim"])
    elif theme == "doom":
        # Octagonal arcane-tech Latverian seal + vertical emerald slit
        oct1 = [(cx + math.cos(math.radians(22.5 + k * 45)) * s * 1.15,
                 cy + math.sin(math.radians(22.5 + k * 45)) * s * 1.15) for k in range(8)]
        oct2 = [(cx + math.cos(math.radians(k * 45)) * s * 0.72,
                 cy + math.sin(math.radians(k * 45)) * s * 0.72) for k in range(8)]
        glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(glow).line(oct1 + [oct1[0]], fill=(*p["glow_rgb"], glow_alpha), width=max(5, int(s * 0.30)))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(2.0, s * 0.22))))
        d = ImageDraw.Draw(img)
        d.line(oct1 + [oct1[0]], fill=p["accent_bright"], width=max(3, int(s * 0.16)), joint="curve")
        d.line(oct2 + [oct2[0]], fill=p["rim"], width=max(2, int(s * 0.11)), joint="curve")
        slit = [(cx, cy - 0.65 * s), (cx + 0.16 * s, cy), (cx, cy + 0.65 * s), (cx - 0.16 * s, cy)]
        d.polygon(slit, fill=p["accent_bright"])
    elif theme == "daredevil":
        # Concentric radar-sense sonar rings + crimson pulse core
        glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        for mult in (1.15, 0.74):
            r = s * mult
            gd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(*p["glow_rgb"], glow_alpha), width=max(4, int(s * 0.24)))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(2.0, s * 0.20))))
        d = ImageDraw.Draw(img)
        for mult, col in ((1.15, p["accent"]), (0.76, p["accent_bright"]), (0.40, p["rim"])):
            r = s * mult
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=max(2, int(s * 0.12)))
        r0 = s * 0.18
        d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=p["accent_bright"])
    elif theme == "tva":
        # Brutalist Sacred Timeline thread + hourglass diamond nexus
        glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.line([(cx - 1.25 * s, cy), (cx + 1.25 * s, cy)], fill=(*p["glow_rgb"], glow_alpha), width=max(5, int(s * 0.30)))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(2.0, s * 0.22))))
        d = ImageDraw.Draw(img)
        top_t = [(cx - 0.65 * s, cy - 0.95 * s), (cx + 0.65 * s, cy - 0.95 * s), (cx, cy)]
        bot_t = [(cx, cy), (cx + 0.65 * s, cy + 0.95 * s), (cx - 0.65 * s, cy + 0.95 * s)]
        d.line(top_t + [top_t[0]], fill=p["accent_bright"], width=max(3, int(s * 0.14)), joint="curve")
        d.line(bot_t + [bot_t[0]], fill=p["accent"], width=max(3, int(s * 0.14)), joint="curve")
        d.line([(cx - 1.20 * s, cy), (cx + 1.20 * s, cy)], fill=p["rim"], width=max(3, int(s * 0.12)))
        d.line([(cx + 0.45 * s, cy), (cx + 1.05 * s, cy - 0.48 * s)], fill=p["accent_bright"], width=max(2, int(s * 0.10)))
    elif theme == "onepiece":
        # Radiant Nika Dawn Sun + Cloud-Curl Log Pose ring
        glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse([cx - s, cy - s, cx + s, cy + s], fill=(*p["glow_rgb"], glow_alpha))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(2.0, s * 0.24))))
        d = ImageDraw.Draw(img)
        # 8 golden sun-dawn rays
        for k in range(8):
            a = math.radians(k * 45)
            d.line([(cx + math.cos(a) * s * 0.65, cy + math.sin(a) * s * 0.65),
                    (cx + math.cos(a) * s * 1.18, cy + math.sin(a) * s * 1.18)],
                   fill=p["accent_bright"], width=max(2, int(s * 0.13)))
        r_sun = s * 0.56
        d.ellipse([cx - r_sun, cy - r_sun, cx + r_sun, cy + r_sun], fill=p["accent"], outline=p["rim"], width=max(2, int(s * 0.10)))
        r_in = s * 0.24
        d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=(155, 93, 229, 255), outline=p["rim"], width=max(1, int(s * 0.06)))
    elif theme == "inscryption":
        # Carved Bone Playing Card + Glowing Candle Flame / Eye sigil
        glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse([cx - s * 0.85, cy - s * 0.85, cx + s * 0.85, cy + s * 0.85], fill=(*p["glow_rgb"], glow_alpha))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=max(2.0, s * 0.22))))
        d = ImageDraw.Draw(img)
        cw, ch = s * 0.72, s * 1.05
        d.rounded_rectangle([cx - cw, cy - ch, cx + cw, cy + ch], radius=max(3, int(s * 0.12)), fill=p["bg"], outline=p["rim"], width=max(3, int(s * 0.11)))
        # Glowing candle-amber eye / flame sigil inside card
        eye = [(cx - s * 0.48, cy), (cx, cy - s * 0.34), (cx + s * 0.48, cy), (cx, cy + s * 0.34)]
        d.polygon(eye, fill=p["accent_bright"], outline=p["rim"])
        pr = s * 0.16
        d.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], fill=p["bg"])
        # Eerie sage dot beneath
        sr = s * 0.11
        d.ellipse([cx - sr, cy + s * 0.64 - sr, cx + sr, cy + s * 0.64 + sr], fill=(146, 186, 150, 255))


def render_recycle(theme: str, full: bool) -> Image.Image:
    p = PALETTES[theme]
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    if full:
        aura = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(aura).ellipse([110, 60, 402, 260], fill=(*p["glow_rgb"], 175))
        img.alpha_composite(aura.filter(ImageFilter.GaussianBlur(radius=28)))

    body_pts = [(114, 134), (398, 134), (356, 444), (256, 468), (156, 444)]
    d.polygon(body_pts, fill=p["bg"])
    d.polygon([(256, 134), (394, 134), (352, 440), (256, 462)], fill=p["mid"])
    for x_top, x_bot in ((184, 198), (256, 256), (328, 314)):
        d.line([(x_top, 172), (x_bot, 424)], fill=p["hi"], width=7)

    d.line(body_pts + [body_pts[0]], fill=p["rim_dim"], width=8, joint="curve")
    d.rounded_rectangle([96, 112, 416, 144], radius=10, fill=p["hi"], outline=p["rim"], width=6)

    if full:
        shards = [
            [(156, 112), (204, 54), (242, 112)],
            [(224, 112), (266, 38), (314, 112)],
            [(292, 112), (344, 60), (368, 112)],
        ]
        for sh in shards:
            d.polygon(sh, fill=p["accent"], outline=p["accent_bright"])
        for ex, ey, er in ((174, 48, 8), (258, 26, 10), (336, 46, 7), (222, 72, 6), (300, 68, 7)):
            d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=p["accent_bright"])
        draw_emblem(img, theme, 256, 300, 60, glow_alpha=210)
    else:
        draw_emblem(img, theme, 256, 300, 46, glow_alpha=70)
        d.line([(132, 128), (380, 128)], fill=p["bg"], width=5)

    return img.resize((256, 256), Image.Resampling.LANCZOS)


def render_this_pc(theme: str) -> Image.Image:
    p = PALETTES[theme]
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle([54, 72, 458, 356], radius=24, fill=(*p["glow_rgb"], 100))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=20)))

    d.polygon([(224, 352), (288, 352), (304, 424), (208, 424)], fill=p["mid"], outline=p["rim_dim"])
    d.rounded_rectangle([144, 418, 368, 446], radius=8, fill=p["bg"], outline=p["rim"], width=6)
    d.line([(190, 432), (322, 432)], fill=p["accent_bright"], width=5)

    d.rounded_rectangle([56, 74, 456, 356], radius=20, fill=p["bg"], outline=p["rim"], width=9)
    d.rounded_rectangle([80, 98, 432, 332], radius=10, fill=p["mid"], outline=p["hi"], width=3)
    d.polygon([(82, 100), (260, 100), (160, 330), (82, 330)], fill=(*p["hi"][:3], 120))
    d.ellipse([166, 126, 346, 306], outline=(*p["accent"][:3], 200), width=5)
    draw_emblem(img, theme, 256, 216, 52, glow_alpha=185)
    return img.resize((256, 256), Image.Resampling.LANCZOS)


def render_user_folder(theme: str) -> Image.Image:
    p = PALETTES[theme]
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Shield / medallion silhouette with clean minimalist cloak/user bust + theme crest
    shield = [(256, 52), (416, 114), (398, 326), (256, 458), (114, 326), (96, 114)]
    d.polygon(shield, fill=p["bg"])
    d.polygon([(256, 52), (416, 114), (398, 326), (256, 458)], fill=p["mid"])
    d.line(shield + [shield[0]], fill=p["rim"], width=9, joint="curve")

    # Minimalist user head & shoulders inside shield
    d.ellipse([204, 134, 308, 238], fill=p["hi"], outline=p["rim"], width=7)
    d.pieslice([144, 248, 368, 444], start=180, end=360, fill=p["hi"], outline=p["rim"], width=7)
    # Accent emblem inlaid on chest
    draw_emblem(img, theme, 256, 332, 36, glow_alpha=190)
    return img.resize((256, 256), Image.Resampling.LANCZOS)


def render_network(theme: str) -> Image.Image:
    p = PALETTES[theme]
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([88, 88, 424, 424], fill=(*p["glow_rgb"], 95))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=22)))

    # Dark celestial orb with latitude/longitude arcs & glowing accent node
    d.ellipse([86, 86, 426, 426], fill=p["bg"], outline=p["rim"], width=9)
    d.ellipse([162, 86, 350, 426], outline=p["rim_dim"], width=6)
    d.line([(86, 256), (426, 256)], fill=p["rim_dim"], width=6)
    d.arc([104, 146, 408, 236], start=0, end=180, fill=p["rim_dim"], width=5)
    d.arc([104, 276, 408, 366], start=180, end=360, fill=p["rim_dim"], width=5)
    # Accent orbital ring + node sparks
    d.ellipse([120, 212, 392, 300], outline=p["accent_bright"], width=7)
    for nx, ny in ((162, 224), (256, 256), (346, 286)):
        d.ellipse([nx - 14, ny - 14, nx + 14, ny + 14], fill=p["accent_bright"], outline=p["rim"], width=3)
    return img.resize((256, 256), Image.Resampling.LANCZOS)


def render_folder(theme: str, variant: str = "main") -> Image.Image:
    p = PALETTES[theme]
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    back_pts = [(48, 118), (206, 118), (246, 158), (464, 158), (464, 426), (48, 426)]
    d.polygon(back_pts, fill=p["hi"], outline=p["rim_dim"])
    d.line(back_pts + [back_pts[0]], fill=p["rim_dim"], width=6, joint="curve")
    d.rectangle([58, 166, 454, 184], fill=p["accent"])

    d.rounded_rectangle([46, 178, 466, 432], radius=16, fill=p["bg"], outline=p["rim"], width=8)
    d.rounded_rectangle([54, 186, 458, 424], radius=12, fill=p["mid"])
    d.polygon([(54, 186), (458, 186), (458, 290), (54, 330)], fill=(*p["hi"][:3], 130))

    if variant == "main":
        draw_emblem(img, theme, 256, 306, 56, glow_alpha=185)
    elif variant == "downloads":
        # Crisp downward arrow + tray in accent color
        d.line([(256, 224), (256, 344)], fill=p["accent_bright"], width=18)
        d.polygon([(192, 304), (320, 304), (256, 368)], fill=p["accent_bright"], outline=p["rim"])
        d.line([(168, 386), (344, 386)], fill=p["rim"], width=12)
    elif variant == "documents":
        # Minimalist parchment page lines + crimson/ice accent header
        d.rounded_rectangle([180, 224, 332, 392], radius=10, fill=p["bg"], outline=p["rim"], width=7)
        d.line([(206, 264), (306, 264)], fill=p["accent_bright"], width=10)
        d.line([(206, 304), (306, 304)], fill=p["rim_dim"], width=8)
        d.line([(206, 342), (278, 342)], fill=p["rim_dim"], width=8)
    elif variant == "pictures":
        # Minimalist framed horizon & eclipse/moon
        d.rounded_rectangle([144, 228, 368, 388], radius=10, fill=p["bg"], outline=p["rim"], width=7)
        d.polygon([(158, 376), (222, 296), (272, 346), (314, 310), (354, 376)], fill=p["hi"], outline=p["rim_dim"])
        d.ellipse([284, 248, 334, 298], fill=p["bg"], outline=p["accent_bright"], width=7)

    return img.resize((256, 256), Image.Resampling.LANCZOS)


def build_theme_icons(theme: str):
    p = PALETTES[theme]
    out_dir = p["dir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    specs = [
        ("recycle_empty.ico", render_recycle(theme, full=False)),
        ("recycle_full.ico", render_recycle(theme, full=True)),
        ("this_pc.ico", render_this_pc(theme)),
        ("user_folder.ico", render_user_folder(theme)),
        ("network.ico", render_network(theme)),
        (p["folder_name"], render_folder(theme, "main")),
        ("folder_downloads.ico", render_folder(theme, "downloads")),
        ("folder_documents.ico", render_folder(theme, "documents")),
        ("folder_pictures.ico", render_folder(theme, "pictures")),
    ]

    cols = 5
    rows = 2
    preview = Image.new("RGBA", (cols * 136 + 24, rows * 136 + 24), p["bg"])
    for idx, (fname, im256) in enumerate(specs):
        out_path = out_dir / fname
        im256.save(out_path, format="ICO", sizes=ICO_SIZES)
        r, c = divmod(idx, cols)
        thumb = im256.resize((112, 112), Image.Resampling.LANCZOS)
        preview.paste(thumb, (24 + c * 136, 24 + r * 136), thumb)

    preview.save(out_dir / "preview_icons.png")
    print(f"Generated {len(specs)} icons for '{theme}' -> {out_dir}")


def main():
    build_theme_icons("berserk")
    build_theme_icons("winter")
    build_theme_icons("doom")
    build_theme_icons("daredevil")
    build_theme_icons("tva")
    build_theme_icons("onepiece")
    build_theme_icons("inscryption")


if __name__ == "__main__":
    main()
