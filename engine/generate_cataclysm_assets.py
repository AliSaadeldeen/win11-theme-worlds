r"""
Dev-only generator for the 9 Ruined/Cataclysm Desktop Wallpapers (worlds/<w>/assets/<w>_cataclysm.png)
and 9 Continuous 25s Cataclysm Disaster Soundscape Loops (worlds/<w>/sounds/cataclysm_loop.wav).

Runtime remains 100% pure Python stdlib (zero Pillow / zero ffmpeg needed on end-user PCs!).
"""

from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
WORLDS_DIR = ROOT / "worlds"
FFMPEG = Path(r"C:\ffmpeg\bin\ffmpeg.exe")

# (tint_rgb, dark_mult, contrast_mult, crisis_blend, glow_rgb, vignette_strength)
CATACLYSM_WALL_SPECS = {
    "berserk":     ((130, 10, 18),  0.42, 1.48, 0.52, (215, 22, 36),  0.88),
    "winter":      ((18, 44, 72),   0.46, 1.38, 0.48, (150, 220, 255), 0.85),
    "doom":        ((10, 62, 30),   0.40, 1.46, 0.50, (46, 220, 118), 0.86),
    "daredevil":   ((110, 8, 12),   0.34, 1.55, 0.52, (220, 28, 38),  0.92),
    "tva":         ((120, 56, 8),   0.42, 1.45, 0.55, (244, 168, 44), 0.86),
    "onepiece":    ((42, 18, 68),   0.44, 1.48, 0.52, (245, 190, 28), 0.84),
    "inscryption": ((12, 22, 16),   0.26, 1.55, 0.46, (104, 210, 134), 0.96),
    "sekiro":      ((136, 26, 14),  0.42, 1.50, 0.54, (255, 92, 46),  0.88),
    "eldenring":   ((142, 74, 8),   0.44, 1.52, 0.55, (255, 200, 48), 0.86),
}

# Seamless 7-second brooding disaster loop filters derived from each world's real Wikimedia acoustic crisis.wav!
CATACLYSM_AUDIO_FILTERS = {
    "berserk":     "aloop=loop=2:size=220500,atrim=0:7.0,lowpass=f=240,bass=g=8,aecho=0.8:0.88:120|280:0.45|0.35,afade=t=in:st=0:d=0.45,afade=t=out:st=6.55:d=0.45,volume=0.58",
    "winter":      "aloop=loop=2:size=220500,atrim=0:7.0,bandpass=f=520:w=620,aecho=0.75:0.8:90:0.35,afade=t=in:st=0:d=0.45,afade=t=out:st=6.55:d=0.45,volume=0.52",
    "doom":        "aloop=loop=2:size=220500,atrim=0:7.0,lowpass=f=280,bass=g=7,tremolo=f=1.6:d=0.35,afade=t=in:st=0:d=0.45,afade=t=out:st=6.55:d=0.45,volume=0.55",
    "daredevil":   "aloop=loop=2:size=220500,atrim=0:7.0,lowpass=f=190,bass=g=10,afade=t=in:st=0:d=0.35,afade=t=out:st=6.65:d=0.35,volume=0.68",
    "tva":         "aloop=loop=2:size=220500,atrim=0:7.0,highpass=f=140,lowpass=f=2200,aecho=0.7:0.75:80:0.3,afade=t=in:st=0:d=0.4,afade=t=out:st=6.6:d=0.4,volume=0.46",
    "onepiece":    "aloop=loop=2:size=220500,atrim=0:7.0,lowpass=f=320,bass=g=7,aecho=0.8:0.82:180:0.4,afade=t=in:st=0:d=0.45,afade=t=out:st=6.55:d=0.45,volume=0.56",
    "inscryption": "aloop=loop=3:size=220500,atrim=0:7.0,lowpass=f=210,bass=g=6,aecho=0.85:0.9:220|410:0.5|0.35,afade=t=in:st=0:d=0.5,afade=t=out:st=6.5:d=0.5,volume=0.50",
    "sekiro":      "aloop=loop=2:size=220500,atrim=0:7.0,lowpass=f=480,bass=g=6,aecho=0.8:0.85:160:0.4,afade=t=in:st=0:d=0.45,afade=t=out:st=6.55:d=0.45,volume=0.54",
    "eldenring":   "aloop=loop=2:size=220500,atrim=0:7.0,bandpass=f=420:w=580,bass=g=6,aecho=0.75:0.8:110:0.35,afade=t=in:st=0:d=0.45,afade=t=out:st=6.55:d=0.45,volume=0.55",
}


def build_cataclysm_wallpaper(world: str):
    wdir = WORLDS_DIR / world
    wall_p = wdir / "assets" / f"{world}_wallpaper.png"
    crisis_p = wdir / "sprites" / "crisis.png"
    out_p = wdir / "assets" / f"{world}_cataclysm.png"

    tint, dark_m, cont_m, c_blend, glow, vig_str = CATACLYSM_WALL_SPECS[world]
    base = Image.open(wall_p).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)

    # Darken & dramatically crank contrast + desaturate base into storm-ravaged atmosphere
    base = ImageEnhance.Color(base).enhance(0.55)
    base = ImageEnhance.Brightness(base).enhance(dark_m)
    base = ImageEnhance.Contrast(base).enhance(cont_m)

    # Deep world disaster color wash
    tint_img = Image.new("RGB", (1920, 1080), tint)
    base = Image.blend(base, ImageChops.multiply(base, tint_img), 0.36)
    base = Image.blend(base, tint_img, 0.22)

    # Composite the world's real painted Crisis centerpiece subtly into the ruined horizon!
    if crisis_p.exists():
        cr = Image.open(crisis_p).convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
        r, g, b, a = cr.split()
        a = a.point(lambda p: int(p * c_blend))
        cr = Image.merge("RGBA", (r, g, b, a))
        b_rgba = base.convert("RGBA")
        b_rgba.alpha_composite(cr)
        base = b_rgba.convert("RGB")

    # Heavy choking dark vignette + ominous horizon glow
    ov = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for step in range(28):
        u = step / 27.0
        pad_x = int(u * 420)
        pad_y = int(u * 250)
        alpha = int(((1.0 - u) ** 2.1) * 215 * vig_str)
        if alpha > 2:
            d.rectangle([pad_x, pad_y, 1920 - pad_x, 1080 - pad_y], outline=(4, 3, 6, alpha), width=22)

    # Subtle glowing horizon flare in world's disaster color
    d.ellipse([660, 180, 1860, 1020], fill=(glow[0], glow[1], glow[2], 32))
    ov = ov.filter(ImageFilter.GaussianBlur(radius=28))

    final = base.convert("RGBA")
    final.alpha_composite(ov)
    final.convert("RGB").save(out_p, format="PNG", optimize=True)
    return out_p.stat().st_size


def build_cataclysm_audio(world: str):
    sdir = WORLDS_DIR / world / "sounds"
    src = sdir / "crisis.wav"
    out = sdir / "cataclysm_loop.wav"
    if not src.exists() or not FFMPEG.exists():
        return 0
    filt = CATACLYSM_AUDIO_FILTERS[world]
    cmd = [
        str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src),
        "-af", filt,
        "-ac", "1", "-ar", "16000", "-sample_fmt", "s16",
        str(out),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed for {world}: {res.stderr}")
    return out.stat().st_size


def main():
    for w in CATACLYSM_WALL_SPECS:
        ws = build_cataclysm_wallpaper(w)
        as_ = build_cataclysm_audio(w)
        print(f"  [{w:11s}] cataclysm.png={ws // 1024:4d} KB | cataclysm_loop.wav={as_ // 1024:3d} KB")


if __name__ == "__main__":
    main()
