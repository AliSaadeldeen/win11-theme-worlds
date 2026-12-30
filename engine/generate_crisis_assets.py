r"""
World Crisis 32-Bit Alpha Sprite Compositor & Cinematic Audio Synthesizer (generate_crisis_assets.py)
-----------------------------------------------------------------------------------------------------
Dev-only generator (runtime remains 100% pure stdlib).
Creates for ALL 9 worlds:
  - worlds/<world>/sprites/crisis.png      (1280x720 true 32-bit per-pixel alpha cinematic centerpiece)
  - worlds/<world>/sounds/ritual_warn.wav  (~1.85s ominous Stage-2 warning swell)
  - worlds/<world>/sounds/crisis.wav       (~4.6s cinematic Stage-3 World Crisis audio)
"""

import math
from pathlib import Path
import random
import struct
import sys
import wave

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

ROOT_DIR = Path(__file__).resolve().parent.parent
WORLDS_DIR = ROOT_DIR / "worlds"
TVA_GENERATED = Path(r"C:\Users\Elnour Tech\.gemini\antigravity\brain\960e05e2-0cc5-4dc5-996d-16b44358349c\crisis_amber_portal_1798647252302.jpg")

SR = 22050
W, H = 1280, 720


def feather_dark_to_alpha(im_rgb: Image.Image, edge_margin: float = 0.22, dark_cut: float = 0.045, max_alpha: int = 248) -> Image.Image:
    """Convert dark-background painting into smooth 32-bit per-pixel alpha with soft edge dissolution."""
    im = im_rgb.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    px = im.load()
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    opx = out.load()

    cx, cy = W * 0.5, H * 0.5
    inv_rx = 1.0 / (W * 0.5)
    inv_ry = 1.0 / (H * 0.5)
    thr = 1.0 - edge_margin

    for y in range(H):
        ny = abs((y - cy) * inv_ry)
        vy = 1.0 if ny < thr else max(0.0, (1.0 - ny) / edge_margin)
        vy = vy * vy * (3.0 - 2.0 * vy)
        for x in range(W):
            nx = abs((x - cx) * inv_rx)
            vx = 1.0 if nx < thr else max(0.0, (1.0 - nx) / edge_margin)
            vx = vx * vx * (3.0 - 2.0 * vx)
            rd = math.hypot(nx * 0.90, ny * 0.90)
            vr = 1.0 if rd < 0.72 else max(0.0, (1.06 - rd) / 0.34)
            vr = vr * vr * (3.0 - 2.0 * vr)

            r, g, b = px[x, y]
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            mx = max(r, g, b) / 255.0
            sig = max(lum, mx * 0.88)
            if sig < dark_cut:
                la = 0.0
            elif sig < 0.25:
                la = ((sig - dark_cut) / (0.25 - dark_cut)) ** 0.80
            else:
                la = 1.0

            a = int(max(0, min(255, round(max_alpha * la * vx * vy * vr))))
            opx[x, y] = (r, g, b, a)
    return out


def radial_glow(size: tuple[int, int], center: tuple[float, float], radius: float, color: tuple[int, int, int], strength: float = 1.0) -> Image.Image:
    """Painterly soft radial volumetric glow layer (fast quarter-res upsampled smoothly!)."""
    qw, qh = size[0] // 4, size[1] // 4
    qcx, qcy = center[0] / 4.0, center[1] / 4.0
    qr = max(4.0, radius / 4.0)
    im = Image.new("RGBA", (qw, qh), (0, 0, 0, 0))
    px = im.load()
    r, g, b = color
    for y in range(qh):
        dy = (y - qcy) / qr
        dy2 = dy * dy
        for x in range(qw):
            dx = (x - qcx) / qr
            d2 = dx * dx + dy2
            if d2 < 1.0:
                u = 1.0 - math.sqrt(d2)
                a = int(255 * strength * (u ** 1.85))
                if a > 0:
                    px[x, y] = (r, g, b, a)
    return im.resize(size, Image.Resampling.BILINEAR)


def soft_vignette_mask(size: tuple[int, int], inner: float = 0.30, outer: float = 0.94, peak: int = 235) -> Image.Image:
    qw, qh = size[0] // 4, size[1] // 4
    m = Image.new("L", (qw, qh), 0)
    px = m.load()
    cx, cy = qw * 0.5, qh * 0.5
    for y in range(qh):
        ny = (y - cy) / (qh * 0.5)
        for x in range(qw):
            nx = (x - cx) / (qw * 0.5)
            d = math.hypot(nx * 0.92, ny * 0.98)
            if d <= inner:
                v = 1.0
            elif d >= outer:
                v = 0.0
            else:
                u = 1.0 - (d - inner) / max(1e-4, outer - inner)
                v = u * u * (3.0 - 2.0 * u)
            px[x, y] = int(peak * v)
    return m.resize(size, Image.Resampling.BILINEAR)


def add_bloom(layer: Image.Image, radius: float = 14.0, boost: float = 0.85) -> Image.Image:
    glow = layer.filter(ImageFilter.GaussianBlur(radius))
    r, g, b, a = glow.split()
    a = a.point(lambda p: min(255, int(p * boost)))
    glow = Image.merge("RGBA", (r, g, b, a))
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(layer)
    return out


def composite_painted_backdrop(world: str, filename: str, tint: tuple[int, int, int] | None = None, sat: float = 1.35, con: float = 1.25, peak_alpha: int = 215) -> Image.Image:
    p = WORLDS_DIR / world / filename
    if not p.exists():
        return Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im = Image.open(p).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(con)
    if tint:
        t_img = Image.new("RGB", (W, H), tint)
        im = Image.blend(im, ImageChops.multiply(im, t_img), 0.35)
    rgba = im.convert("RGBA")
    rgba.putalpha(soft_vignette_mask((W, H), inner=0.22, outer=0.92, peak=peak_alpha))
    return rgba


def load_event_sprite(world: str, sz: int) -> Image.Image | None:
    p = WORLDS_DIR / world / "sprites" / "event.png"
    if not p.exists():
        return None
    return Image.open(p).convert("RGBA").resize((sz, sz), Image.Resampling.LANCZOS)


def draw_jagged_bolt(d: ImageDraw.ImageDraw, x0, y0, x1, y1, color, width, rng: random.Random, jitter: float = 28.0, steps: int = 10):
    pts = [(x0, y0)]
    for i in range(1, steps):
        u = i / steps
        px = x0 + (x1 - x0) * u + rng.uniform(-jitter, jitter)
        py = y0 + (y1 - y0) * u + rng.uniform(-jitter * 0.7, jitter * 0.7)
        pts.append((px, py))
    pts.append((x1, y1))
    d.line(pts, fill=color, width=width, joint="curve")


def build_crisis_image(world: str) -> Path:
    """Build 100% authentic painterly 1280x720 32-bit alpha Crisis artwork from real painted world assets (zero cartoon polygons!)."""
    dst = WORLDS_DIR / world / "sprites" / "crisis.png"
    dst.parent.mkdir(parents=True, exist_ok=True)

    # TVA: Use our freshly painted Nano Banana molten-amber Timedoor masterpiece!
    if world == "tva" and TVA_GENERATED.exists():
        im = Image.open(TVA_GENERATED).convert("RGB")
        rgba = feather_dark_to_alpha(im, edge_margin=0.16, dark_cut=0.04, max_alpha=250)
        rgba.save(dst, format="PNG", optimize=True)
        return dst

    # World-specific painterly recipes combining REAL painted scenes + Carbon 32-bit sprites + volumetric bloom!
    recipes = {
        "berserk":   ("browser_theme/images/ntp_background.png", "assets/berserk_wallpaper.png", (255, 58, 72),  (220, 20, 36),  (255, 90, 100), 470, 1.65, 1.38),
        "winter":    ("assets/winter_wallpaper.png",             "browser_theme/images/ntp_background.png", (125, 220, 255), (42, 165, 240), (140, 245, 255), 420, 1.38, 1.32),
        "doom":      ("browser_theme/images/ntp_background.png", "assets/doom_wallpaper.png",    (68, 255, 145), (28, 185, 96),  (90, 255, 165), 500, 1.55, 1.36),
        "daredevil": ("assets/daredevil_wallpaper.png",          "browser_theme/images/ntp_background.png", (255, 48, 56),  (225, 24, 36),  (255, 96, 104), 480, 1.85, 1.48),
        "onepiece":  ("assets/onepiece_wallpaper.png",           "browser_theme/images/ntp_background.png", (255, 215, 115), (245, 180, 35), (170, 105, 250), 470, 1.50, 1.32),
        "inscryption": ("browser_theme/images/ntp_background.png", "assets/inscryption_wallpaper.png", (130, 215, 155), (76, 158, 102), (235, 155, 78), 470, 1.35, 1.42),
        "sekiro":    ("browser_theme/images/ntp_background.png", "assets/sekiro_wallpaper.png",  (255, 88, 76),  (235, 56, 42),  (255, 195, 145), 480, 1.62, 1.38),
        "eldenring": ("browser_theme/images/ntp_background.png", "assets/eldenring_wallpaper.png", (255, 205, 92), (255, 180, 48), (130, 232, 202), 500, 1.58, 1.36),
    }
    bg1, bg2, tint, glow1, glow2, spr_sz, sat, con = recipes[world]

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Layer 1: Primary painted second-scene bathed in rich dramatic contrast & elliptical vignette
    canvas.alpha_composite(composite_painted_backdrop(world, bg1, tint=tint, sat=sat, con=con, peak_alpha=225))
    # Layer 2: Subtle atmospheric secondary scene blend near horizon for cinematic depth
    sec_im = composite_painted_backdrop(world, bg2, tint=tint, sat=sat * 0.9, con=con, peak_alpha=95)
    canvas.alpha_composite(sec_im)
    # Layer 3: Dual volumetric Gaussian radial lighting aura
    canvas.alpha_composite(radial_glow((W, H), (W * 0.5, H * 0.48), 520, glow1, 0.72))
    canvas.alpha_composite(radial_glow((W, H), (W * 0.5, H * 0.48), 260, glow2, 0.62))

    # Winter special: heavy 4-corner hyper-detailed Carbon glacial frost crystals encrusting the whole screen!
    if world == "winter":
        cpath = WORLDS_DIR / "winter" / "sprites" / "corner.png"
        if cpath.exists():
            cim = Image.open(cpath).convert("RGBA").resize((520, 520), Image.Resampling.LANCZOS)
            canvas.alpha_composite(cim, (0, 0))
            canvas.alpha_composite(cim.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (W - 520, 0))
            canvas.alpha_composite(cim.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (0, H - 520))
            canvas.alpha_composite(cim.transpose(Image.Transpose.ROTATE_180), (W - 520, H - 520))
        av_p = WORLDS_DIR / "winter" / "assets" / "avatar.png"
        if av_p.exists():
            av = Image.open(av_p).convert("RGBA").resize((360, 360), Image.Resampling.LANCZOS)
            # Soft radial alpha mask so avatar crystal blooms seamlessly into the blizzard!
            m = soft_vignette_mask((360, 360), inner=0.35, outer=0.92, peak=245)
            av.putalpha(m)
            canvas.alpha_composite(add_bloom(av, 16.0, 0.95), (W // 2 - 180, H // 2 - 180))
    else:
        # Layer 4: Colossal Carbon-painted 32-bit transparent focal emblem with double Gaussian bloom!
        ev = load_event_sprite(world, spr_sz)
        if ev:
            ev_bloomed = add_bloom(ev, 14.0, 0.95)
            canvas.alpha_composite(ev_bloomed, (W // 2 - spr_sz // 2, H // 2 - spr_sz // 2))

    # Final soft elliptical border dissolution (except Winter frost corners which organically hug the monitor edges!)
    if world != "winter":
        r, g, b, a = canvas.split()
        edge_m = soft_vignette_mask((W, H), inner=0.38, outer=0.97, peak=255)
        a = ImageChops.multiply(a, edge_m)
        canvas = Image.merge("RGBA", (r, g, b, a))

    canvas.save(dst, format="PNG", optimize=True)
    return dst


def _save_wav(path: Path, samples: list[float]):
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(s) for s in samples), default=1.0)
    scale = 0.78 / max(peak, 0.001)
    pcm = bytearray()
    for s in samples:
        v = max(-32767, min(32767, int(s * scale * 32767)))
        pcm.extend(struct.pack("<h", v))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(pcm))


def _env(t: float, dur: float, atk: float = 0.15, rel: float = 0.45) -> float:
    a = min(1.0, t / max(1e-4, atk))
    r = min(1.0, (dur - t) / max(1e-4, rel))
    return max(0.0, a * r)


def synth_warn(world: str) -> list[float]:
    dur = 1.85
    n = int(SR * dur)
    rng = random.Random(hash(world + "_warn") & 0xFFFFFFFF)
    out = [0.0] * n
    base_f = {
        "berserk": 65.0, "winter": 110.0, "doom": 58.0, "daredevil": 72.0,
        "tva": 146.0, "onepiece": 88.0, "inscryption": 62.0, "sekiro": 98.0, "eldenring": 82.0,
    }.get(world, 75.0)
    lp = 0.0
    for i in range(n):
        t = i / SR
        e = _env(t, dur, 0.30, 0.65)
        f = base_f * (1.0 + 0.08 * (t / dur))
        tone = 0.55 * math.sin(math.tau * f * t) + 0.30 * math.sin(math.tau * f * 1.414 * t) + 0.18 * math.sin(math.tau * f * 2.01 * t)
        nz = rng.uniform(-1.0, 1.0)
        lp = lp * 0.94 + nz * 0.06
        if world == "tva":
            beep = math.sin(math.tau * 520.0 * t) * (1.0 if (0.25 < t < 0.45 or 0.75 < t < 0.95) else 0.0) * 0.35
            out[i] = (tone * 0.5 + beep) * e
        elif world == "daredevil":
            hb = math.exp(-((t - 0.30) * 18) ** 2) + 0.85 * math.exp(-((t - 0.55) * 18) ** 2) + math.exp(-((t - 1.05) * 18) ** 2)
            ping = math.sin(math.tau * 1180.0 * t) * math.exp(-max(0.0, t - 0.7) * 5.0) * (1.0 if t >= 0.7 else 0.0) * 0.30
            out[i] = (hb * math.sin(math.tau * 52.0 * t) * 0.8 + ping + lp * 0.25) * e
        else:
            out[i] = (tone * 0.72 + lp * 0.38) * e
    return out


def synth_crisis(world: str) -> list[float]:
    dur = 4.6
    n = int(SR * dur)
    rng = random.Random(hash(world + "_crisis") & 0xFFFFFFFF)
    out = [0.0] * n
    lp = 0.0
    lp2 = 0.0

    for i in range(n):
        t = i / SR
        e = _env(t, dur, 0.20, 0.85)
        nz = rng.uniform(-1.0, 1.0)
        lp = lp * 0.92 + nz * 0.08
        lp2 = lp2 * 0.985 + nz * 0.015

        if world == "inscryption":
            hum = (math.sin(math.tau * 58 * t) + 0.4 * math.sin(math.tau * 87 * t)) * 0.35 * (1.0 if t < 1.65 else math.exp(-(t - 1.65) * 1.4))
            shutter = 0.0
            if 1.62 <= t <= 1.95:
                dt = t - 1.62
                shutter = (nz * math.exp(-dt * 28.0) * 1.3 + math.sin(math.tau * 1850 * dt) * math.exp(-dt * 42.0) * 0.8)
            slap = 0.0
            if 2.30 <= t <= 2.70:
                dt = t - 2.30
                slap = (math.sin(math.tau * 115 * dt) * math.exp(-dt * 18.0) + lp * math.exp(-dt * 22.0)) * 1.15
            out[i] = (hum + shutter + slap + lp2 * 0.25) * e
        elif world == "onepiece":
            beats = (0.18, 0.56, 0.78, 1.00, 1.36, 1.72)
            drum = 0.0
            for idx_b, bt in enumerate(beats):
                if t >= bt:
                    dt = t - bt
                    f0 = 112.0 if idx_b in (0, 4) else 148.0
                    drum += math.sin(math.tau * (f0 * math.exp(-dt * 6.0) + 46.0) * dt) * math.exp(-dt * 10.5) * (1.15 if idx_b in (0, 4) else 0.72)
            crack = 0.0
            if t >= 2.02:
                dt = t - 2.02
                crack = (nz * math.exp(-dt * 9.0) * 0.9 + lp * math.exp(-dt * 1.6) * 1.2 + math.sin(math.tau * 55 * dt) * math.exp(-dt * 1.8) * 0.8)
            out[i] = (drum * 0.78 + crack * 0.85) * e
        elif world == "winter":
            wind_mod = 0.55 + 0.45 * math.sin(math.tau * 0.45 * t)
            wind = lp * wind_mod * 1.1 + math.sin(math.tau * (380 + 140 * math.sin(t * 2.1)) * t) * 0.08 * wind_mod
            boom = 0.0
            if t >= 1.15:
                dt = t - 1.15
                boom = math.sin(math.tau * (62 * math.exp(-dt * 2.0) + 34) * dt) * math.exp(-dt * 1.4) * 1.1
                boom += (math.sin(math.tau * 1320 * dt) + 0.5 * math.sin(math.tau * 1980 * dt)) * math.exp(-dt * 2.2) * 0.28
            out[i] = (wind * 0.65 + boom * 0.85) * e
        elif world == "sekiro":
            gong = (math.sin(math.tau * 92 * t) + 0.6 * math.sin(math.tau * 141 * t) + 0.35 * math.sin(math.tau * 238 * t)) * math.exp(-t * 0.85) * 0.85
            slash = 0.0
            if t >= 1.30:
                dt = t - 1.30
                slash = (math.sin(math.tau * (2400 - 1100 * min(1.0, dt * 3.0)) * dt) * math.exp(-dt * 7.5) * 0.65 + lp * math.exp(-dt * 1.4) * 0.85)
            out[i] = (gong + slash) * e
        elif world == "tva":
            alarm = math.sin(math.tau * 660 * t) * (1.0 if (0.1 < t < 0.32 or 0.55 < t < 0.77 or 1.0 < t < 1.22) else 0.0) * 0.42
            sweep = 0.0
            if t >= 1.35:
                dt = t - 1.35
                f_sw = 240 * math.exp(-dt * 1.1) + 42
                sweep = (math.sin(math.tau * f_sw * dt) * 0.75 + math.sin(math.tau * f_sw * 1.5 * dt) * 0.45 + lp * 0.65) * math.exp(-dt * 0.75)
            out[i] = (alarm + sweep) * e
        elif world == "eldenring":
            chord = (math.sin(math.tau * 73.4 * t) * 0.65 + math.sin(math.tau * 110.0 * t) * 0.45 + math.sin(math.tau * 146.8 * t) * 0.35 + math.sin(math.tau * 174.6 * t) * 0.25) * min(1.0, t / 0.8)
            flame = (lp * 0.75 + (nz * 0.45 if rng.random() < 0.08 else 0.0)) * min(1.0, max(0.0, (t - 0.6) / 0.8))
            out[i] = (chord * 0.72 + flame * 0.55) * e
        elif world == "doom":
            brass = math.tanh((math.sin(math.tau * 55 * t) + 0.65 * math.sin(math.tau * 82.4 * t) + 0.5 * math.sin(math.tau * 110 * t) + 0.3 * math.sin(math.tau * 165 * t)) * 1.4) * 0.75
            zap = (nz * math.sin(math.tau * 320 * t) * 0.55) if (1.1 < t < 2.6) else 0.0
            out[i] = (brass + zap) * e
        elif world == "daredevil":
            rain = lp * 0.55
            hb = sum(math.exp(-((t - bt) * 16) ** 2) for bt in (0.25, 0.50, 1.05, 1.28, 1.80, 2.02)) * math.sin(math.tau * 48 * t) * 0.9
            sonar = sum(math.sin(math.tau * 1046 * (t - st)) * math.exp(-(t - st) * 3.8) * 0.42 for st in (0.95, 1.75, 2.55) if t >= st)
            out[i] = (rain + hb + sonar) * e
        else:  # berserk
            bell = (math.sin(math.tau * 69 * t) + 0.6 * math.sin(math.tau * 138 * t) + 0.45 * math.sin(math.tau * 207 * t) + 0.25 * math.sin(math.tau * 345 * t)) * math.exp(-t * 0.65)
            dread = (math.sin(math.tau * 46 * t) + 0.5 * math.sin(math.tau * 65 * t)) * min(1.0, t / 0.7) * 0.65
            out[i] = (bell * 0.8 + dread + lp2 * 0.45) * e
    return out


def main():
    worlds = ("berserk", "winter", "doom", "daredevil", "tva", "onepiece", "inscryption", "sekiro", "eldenring")
    for w in worlds:
        p = build_crisis_image(w)
        _save_wav(WORLDS_DIR / w / "sounds" / "ritual_warn.wav", synth_warn(w))
        _save_wav(WORLDS_DIR / w / "sounds" / "crisis.wav", synth_crisis(w))
        print(f"[OK] {w:12s} crisis.png ({p.stat().st_size / 1024:6.1f} KB) + ritual_warn.wav + crisis.wav")
    print("[DONE] All 9 World Crisis 32-bit alpha sprites & cinematic soundscapes generated.")


if __name__ == "__main__":
    main()
