r"""
Generate crisp 512x512 circular Windows Account / Profile Avatars (assets/avatar.png)
for all 7 worlds inside worlds/<world>/assets/avatar.png.
"""

from pathlib import Path
from PIL import Image, ImageDraw
import sys

ENGINE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ENGINE_DIR))
from generate_all_icons import PALETTES, draw_emblem

ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"


def build_avatar(world: str):
    p = PALETTES[world]
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Dark circular obsidian/world medallion with subtle concentric ring & theme emblem
    d.ellipse([14, 14, S - 14, S - 14], fill=p["bg"], outline=p["rim"], width=10)
    d.ellipse([36, 36, S - 36, S - 36], fill=p["mid"], outline=p["accent"], width=6)
    d.ellipse([54, 54, S - 54, S - 54], fill=p["bg"], outline=p["hi"], width=3)
    draw_emblem(img, world, S / 2, S / 2, 118, glow_alpha=205)

    out = WORLDS_DIR / world / "assets" / "avatar.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)
    print(f"Generated avatar -> {out}")


def main():
    for w in ("berserk", "winter", "doom", "daredevil", "tva", "onepiece", "inscryption"):
        build_avatar(w)


if __name__ == "__main__":
    main()
