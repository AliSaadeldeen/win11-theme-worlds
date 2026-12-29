r"""
Generate subtle, ultra-classy 10-frame breathing animated idle cursors (normal.ani)
for all 7 worlds inside worlds/<world>/cursors/normal.ani, by gently modulating a
delicate aura shimmer around each world's normal cursor without ever distracting the eye.
"""

import math
from pathlib import Path
import sys
from PIL import Image, ImageEnhance, ImageFilter

ENGINE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ENGINE_DIR))
from generate_themes import build_cur_bytes, build_ani_bytes, b_normal, w_normal
from generate_extra_cursors import doom_normal, dd_normal, tva_normal, op_normal, in_normal

ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"

RENDERERS = {
    "berserk":     (b_normal,    (220, 32, 48)),
    "winter":      (w_normal,    (140, 220, 255)),
    "doom":        (doom_normal, (46, 204, 113)),
    "daredevil":   (dd_normal,   (255, 90, 95)),
    "tva":         (tva_normal,  (244, 201, 93)),
    "onepiece":    (op_normal,   (245, 183, 0)),
    "inscryption": (in_normal,   (224, 142, 69)),
}


def make_breathing_frame(base_img: Image.Image, glow_rgb, pulse: float) -> Image.Image:
    """Apply a whisper-subtle breathing brightness & accent halo shimmer."""
    # Gentle brightness lift on peak (1.00 -> 1.14)
    im = ImageEnhance.Brightness(base_img).enhance(1.0 + 0.14 * pulse)
    if pulse > 0.08:
        w, h = im.size
        alpha = base_img.split()[3]
        tint = Image.new("RGBA", (w, h), (*glow_rgb, 255))
        tint.putalpha(alpha.point(lambda a: int(a * 0.24 * pulse)))
        halo = tint.filter(ImageFilter.GaussianBlur(radius=max(1.0, w * 0.04)))
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        out.alpha_composite(halo)
        out.alpha_composite(im)
        return out
    return im


def main():
    sizes = [32, 48]
    n_frames = 10
    for world, (fn, glow_rgb) in RENDERERS.items():
        base_pair = [fn(sz) for sz in sizes]
        ani_frames = []
        for i in range(n_frames):
            pulse = 0.5 + 0.5 * math.sin((i / n_frames) * math.tau)
            multi = [(make_breathing_frame(im, glow_rgb, pulse), hot) for im, hot in base_pair]
            ani_frames.append(build_cur_bytes(multi))
        out_path = WORLDS_DIR / world / "cursors" / "normal.ani"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(build_ani_bytes(ani_frames, jiffies=8))
        print(f"Generated subtle breathing normal.ani -> {out_path}")


if __name__ == "__main__":
    main()
