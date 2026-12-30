r"""
Generate:
  1. Native 1-click Telegram Desktop themes (worlds/<world>/app_themes/telegram_<world>.tdesktop-theme)
     for all 9 worlds (colors.tdesktop-theme + subtle dark watermarked chat background.png).
  2. Clean Discord CSS themes (worlds/<world>/app_themes/discord_<world>.theme.css) for all 9 worlds.
  3. Ultra-quiet world-specific tactile keystroke foley (worlds/<world>/sounds/key_tap.wav) for Power-Mode typing!
"""

import io
import math
from pathlib import Path
import random
import struct
import sys
import wave
import zipfile
from PIL import Image, ImageDraw

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"

# (bg, surface, accent, accent_hi, text, sub, msg_out_bg, msg_in_bg)
APP_PALETTES = {
    "berserk":     ("#0B0C10", "#13141B", "#A31621", "#FF384B", "#EFEAE6", "#9E9498", "#2B1016", "#161720"),
    "winter":      ("#08111D", "#0E1C2E", "#3898D6", "#6BF0F5", "#EBF7FF", "#8EB4CF", "#13304A", "#101E30"),
    "doom":        ("#101412", "#161D19", "#1F8A4C", "#2ECC71", "#E0EBE4", "#8FA398", "#143522", "#171F1B"),
    "daredevil":   ("#0A0A0D", "#121217", "#C81D25", "#FF5A5F", "#EFECEE", "#9A949A", "#2A1114", "#15141A"),
    "tva":         ("#14110E", "#1D1813", "#D48B28", "#F4C95D", "#F4EAD6", "#A8987E", "#342412", "#1E1914"),
    "onepiece":    ("#1A1B2E", "#22243D", "#F5B700", "#9B5DE5", "#F4F1EA", "#A8A4C2", "#2F2852", "#21233B"),
    "inscryption": ("#151412", "#1D1C18", "#5E9E72", "#98D4A8", "#E4DCCB", "#9AA89C", "#203326", "#1E1D19"),
    "sekiro":      ("#121114", "#1A181E", "#E0463A", "#F4B8C4", "#F2EAE0", "#B09CA4", "#331920", "#1B1920"),
    "eldenring":   ("#0A171F", "#10232E", "#7FD8BE", "#E8C97A", "#E8F5F0", "#8CB5AC", "#16383D", "#112430"),
}


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def make_telegram_bg(world: str, bg_hex: str) -> bytes:
    """Create a subtle, ultra-readable dark Telegram chat background with whisper-faint world emblem."""
    W, H = 960, 960
    r, g, b = hex_rgb(bg_hex)
    im = Image.new("RGBA", (W, H), (r, g, b, 255))
    # Subtle radial depth gradient
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for k in range(18):
        rad = int(460 - k * 24)
        a = int(3 + k * 0.6)
        gd.ellipse([W // 2 - rad, H // 2 - rad, W // 2 + rad, H // 2 + rad], fill=(min(255, r + 14), min(255, g + 14), min(255, b + 14), a))
    im.alpha_composite(grad)

    wm_path = WORLDS_DIR / world / "sprites" / "watermark.png"
    if wm_path.exists():
        wm = Image.open(wm_path).convert("RGBA").resize((360, 360), Image.Resampling.LANCZOS)
        # Whisper-soft 14% opacity so chat bubbles always read effortlessly
        alpha = wm.split()[3].point(lambda v: int(v * 0.14))
        wm.putalpha(alpha)
        im.alpha_composite(wm, ((W - 360) // 2, (H - 360) // 2))

    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def build_telegram_theme(world: str):
    bg, surf, ac, ac_hi, txt, sub, msg_out, msg_in = APP_PALETTES[world]
    colors_txt = f"""// Win11 Theme Worlds - Native Telegram Desktop Theme ({world.title()} World)
windowBg: {bg};
windowFg: {txt};
windowBgOver: {surf};
windowBgRipple: {msg_out};
windowFgOver: {txt};
windowSubTextFg: {sub};
windowSubTextFgOver: {txt};
windowBoldFg: {txt};
windowBoldFgOver: {txt};
windowBgActive: {ac};
windowFgActive: #ffffff;
windowActiveTextFg: {ac_hi};
windowShadowFg: #000000;
windowShadowFgFallback: #000000;
shadowFg: #00000040;
slideFadeOutBg: #00000040;
slideFadeOutShadowFg: #000000;
imageBg: {bg};
imageBgTransparent: #ffffff;
activeButtonBg: {ac};
activeButtonBgOver: {ac_hi};
activeButtonBgRipple: {ac};
activeButtonFg: #ffffff;
activeButtonFgOver: #ffffff;
activeButtonSecondaryFg: #ffffffcc;
activeButtonSecondaryFgOver: #ffffff;
lightButtonBg: {bg};
lightButtonBgOver: {surf};
lightButtonBgRipple: {msg_out};
lightButtonFg: {ac_hi};
lightButtonFgOver: {ac_hi};
topBarBg: {bg};
titleBg: {bg};
titleBgActive: {bg};
titleFg: {sub};
titleFgActive: {txt};
titleButtonBg: {bg};
titleButtonFg: {sub};
titleButtonBgOver: {surf};
titleButtonFgOver: {txt};
titleButtonBgActive: {bg};
titleButtonFgActive: {sub};
titleButtonBgActiveOver: {surf};
titleButtonFgActiveOver: {txt};
titleButtonCloseBg: {bg};
titleButtonCloseFg: {sub};
titleButtonCloseBgOver: #c81d25;
titleButtonCloseFgOver: #ffffff;
dialogsBg: {bg};
dialogsNameFg: {txt};
dialogsTextFg: {sub};
dialogsTextFgService: {ac_hi};
dialogsDateFg: {sub};
dialogsBgOver: {surf};
dialogsBgActive: {msg_out};
dialogsNameFgActive: {txt};
dialogsTextFgActive: {txt};
dialogsUnreadBg: {ac};
dialogsUnreadBgMuted: {surf};
dialogsUnreadFg: #ffffff;
dialogsOnlineBadgeFg: {ac_hi};
historyComposeAreaBg: {bg};
historyComposeAreaFg: {txt};
historyComposeAreaFgService: {sub};
historyComposeIconFg: {sub};
historyComposeIconFgOver: {ac_hi};
historySendIconFg: {ac_hi};
historySendIconFgOver: {ac};
historyPinnedBg: {surf};
historyReplyBg: {surf};
historyReplyIconFg: {ac_hi};
historyReplyCancelFg: {sub};
historyReplyCancelFgOver: {txt};
msgInBg: {msg_in};
msgInBgSelected: {msg_out};
msgOutBg: {msg_out};
msgOutBgSelected: {ac}66;
msgSelectOverlay: {ac}44;
msgStickerOverlay: {ac}55;
msgInServiceFg: {ac_hi};
msgInServiceFgSelected: {ac_hi};
msgOutServiceFg: {ac_hi};
msgOutServiceFgSelected: {ac_hi};
msgInShadow: #00000000;
msgOutShadow: #00000000;
msgInDateFg: {sub};
msgOutDateFg: {sub};
msgServiceBg: {surf}cc;
msgServiceFg: {txt};
historyFileInIconFg: {ac_hi};
historyFileOutIconFg: {ac_hi};
historyLinkInFg: {ac_hi};
historyLinkOutFg: {ac_hi};
historyScrollBarBg: {ac}66;
historyScrollBarBgOver: {ac_hi}99;
historyScrollBg: #00000000;
historyScrollBgOver: #00000022;
menuBg: {surf};
menuBgOver: {msg_out};
menuBgRipple: {ac}44;
menuIconFg: {sub};
menuIconFgOver: {ac_hi};
menuSeparatorFg: {sub}33;
scrollBarBg: {sub}44;
scrollBarBgOver: {ac_hi}88;
scrollBg: #00000000;
scrollBgOver: #00000022;
"""
    out_dir = WORLDS_DIR / world / "app_themes"
    out_dir.mkdir(parents=True, exist_ok=True)
    td_path = out_dir / f"telegram_{world}.tdesktop-theme"
    bg_bytes = make_telegram_bg(world, bg)
    with zipfile.ZipFile(td_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("colors.tdesktop-theme", colors_txt.encode("utf-8"))
        zf.writestr("background.png", bg_bytes)

    # Also generate a clean Discord CSS theme (for Vencord / BetterDiscord users)
    discord_css = f"""/**
 * @name Win11 Theme Worlds - {world.title()} World
 * @description Zero-bloat matching Discord dark palette for {world.title()} World.
 * @version 1.0.0
 */
.theme-dark {{
  --background-primary: {bg};
  --background-secondary: {surf};
  --background-secondary-alt: {bg};
  --background-tertiary: {bg};
  --background-floating: {surf};
  --channeltextarea-background: {msg_in};
  --brand-experiment: {ac};
  --brand-experiment-560: {ac_hi};
  --text-normal: {txt};
  --text-muted: {sub};
  --text-link: {ac_hi};
  --interactive-active: {ac_hi};
}}
"""
    (out_dir / f"discord_{world}.theme.css").write_text(discord_css, encoding="utf-8")


def write_mono_wav(path: Path, samples: list[float], sr: int = 22050, max_gain: float = 0.22):
    peak = max((abs(x) for x in samples), default=1e-6)
    scale = max_gain / max(peak, 1e-6)
    frames = bytearray()
    for x in samples:
        iv = max(-32767, min(32767, int(x * scale * 32767)))
        frames.extend(struct.pack("<h", iv))
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))


def build_key_foley():
    """Synthesize subtle 35ms world-specific tactile keystroke foley (key_tap.wav) for all 9 worlds."""
    sr = 22050
    dur = 0.042
    n = int(sr * dur)
    specs = {
        # (seed, [(freq, amp, decay), ...], noise_amt)
        "berserk":     (1, [(190.0, 0.7, 95.0), (540.0, 0.4, 130.0)], 0.30),    # Muted iron click
        "winter":      (2, [(1680.0, 0.6, 110.0), (2950.0, 0.3, 150.0)], 0.15), # Ice crystal tap
        "doom":        (3, [(260.0, 0.7, 100.0), (780.0, 0.4, 140.0)], 0.22),   # Armored switch snap
        "daredevil":   (4, [(920.0, 0.5, 135.0), (1840.0, 0.25, 160.0)], 0.25), # Crisp acoustic click
        "tva":         (5, [(460.0, 0.7, 120.0), (1340.0, 0.45, 150.0)], 0.35), # Vintage mechanical relay
        "onepiece":    (6, [(310.0, 0.7, 105.0), (620.0, 0.35, 135.0)], 0.25),  # Warm wooden deck tap
        "inscryption": (7, [(240.0, 0.75, 115.0), (510.0, 0.35, 145.0)], 0.38), # Wood tile / card tap
        "sekiro":      (8, [(880.0, 0.65, 115.0), (1760.0, 0.35, 145.0)], 0.20),# Bamboo / katana tick
        "eldenring":   (9, [(1108.7, 0.55, 85.0), (1661.2, 0.30, 110.0)], 0.10),# Whisper Grace chime
    }
    for world, (seed, partials, n_amt) in specs.items():
        rng = random.Random(seed)
        buf = [0.0] * n
        lp = 0.0
        for i in range(n):
            t = i / sr
            atk = min(1.0, t / 0.0015)
            v = 0.0
            for f, amp, dec in partials:
                v += amp * math.exp(-t * dec) * math.sin(math.tau * f * t)
            lp = lp * 0.65 + rng.uniform(-1.0, 1.0) * 0.35
            v += n_amt * lp * math.exp(-t * 140.0)
            buf[i] = v * atk * (1.0 - t / dur)
        write_mono_wav(WORLDS_DIR / world / "sounds" / "key_tap.wav", buf, sr=sr, max_gain=0.18)


if __name__ == "__main__":
    for w in APP_PALETTES:
        build_telegram_theme(w)
    build_key_foley()
    print("Generated 9 Telegram (.tdesktop-theme), 9 Discord (.theme.css), and 9 key_tap.wav foley sounds!")
