r"""
Synthesize subtle, atmospheric, non-intrusive 16-bit 44.1 kHz stereo .wav sound schemes
for BOTH the Berserk theme and the Winter theme (0 MB RAM, pure Windows Sound Scheme).
"""

import math
import random
import struct
import wave
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SR = 44100


def write_wav(path: Path, samples_l: list[float], samples_r: list[float]):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Soft peak limiter so sounds are always refined and never loud/harsh
    peak = max(max((abs(x) for x in samples_l), default=0.0), max((abs(x) for x in samples_r), default=0.0), 1e-6)
    gain = min(1.0, 0.42 / peak)
    frames = bytearray()
    for l, r in zip(samples_l, samples_r):
        il = max(-32767, min(32767, int(l * gain * 32767)))
        ir = max(-32767, min(32767, int(r * gain * 32767)))
        frames.extend(struct.pack("<hh", il, ir))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(frames))


def synth_tone(duration: float, partials: list[tuple[float, float, float]], attack: float = 0.008, detune_r: float = 0.003):
    """Synthesize a clean harmonic/inharmonic bell or iron chime with exponential decay."""
    n = int(SR * duration)
    L = [0.0] * n
    R = [0.0] * n
    for i in range(n):
        t = i / SR
        atk = min(1.0, t / max(1e-4, attack))
        fade_out = min(1.0, (duration - t) / 0.03)
        vl = 0.0
        vr = 0.0
        for freq, amp, decay in partials:
            env = atk * math.exp(-t * decay) * fade_out
            vl += amp * env * math.sin(math.tau * freq * t)
            vr += amp * env * math.sin(math.tau * freq * (1.0 + detune_r) * t + 0.18)
        L[i] = vl
        R[i] = vr
    return L, R


def mix_at(dst_l, dst_r, src_l, src_r, offset_s: float):
    off = int(SR * offset_s)
    for i in range(len(src_l)):
        idx = off + i
        if 0 <= idx < len(dst_l):
            dst_l[idx] += src_l[i]
            dst_r[idx] += src_r[i]


def synth_filtered_whoosh(duration: float, center_hz: float, q_smooth: float = 0.92):
    """Subtle airy ash/frost sweep (used for Recycle Bin empty)."""
    n = int(SR * duration)
    L = [0.0] * n
    R = [0.0] * n
    random.seed(42)
    lp_l = lp_r = 0.0
    for i in range(n):
        t = i / SR
        u = t / duration
        env = math.sin(math.pi * u) ** 1.6 * (1.0 - 0.5 * u)
        nl = random.uniform(-1.0, 1.0)
        nr = random.uniform(-1.0, 1.0)
        lp_l = lp_l * q_smooth + nl * (1.0 - q_smooth)
        lp_r = lp_r * q_smooth + nr * (1.0 - q_smooth)
        # Subtle tonal shimmer underneath
        shimmer = 0.18 * math.sin(math.tau * center_hz * (1.0 - 0.18 * u) * t)
        L[i] = (lp_l * 0.75 + shimmer) * env
        R[i] = (lp_r * 0.75 + shimmer * 0.95) * env
    return L, R


def generate_berserk_sounds(out_dir: Path):
    # 1. Notification: Deep muted obsidian-iron bell + dark fifth
    L, R = synth_tone(0.75, [(220.0, 0.70, 4.2), (329.6, 0.40, 5.5), (661.0, 0.14, 9.0), (110.0, 0.35, 3.8)], attack=0.012)
    write_wav(out_dir / "notify.wav", L, R)

    # 2. Device Connect: Quiet ascending dark iron fifth (D3 -> A3)
    n = int(SR * 0.65)
    L, R = [0.0] * n, [0.0] * n
    a_l, a_r = synth_tone(0.42, [(146.8, 0.65, 5.8), (293.7, 0.30, 7.5), (440.0, 0.12, 10.0)], attack=0.01)
    b_l, b_r = synth_tone(0.50, [(220.0, 0.70, 4.8), (329.6, 0.32, 6.2), (659.2, 0.10, 9.5)], attack=0.01)
    mix_at(L, R, a_l, a_r, 0.0)
    mix_at(L, R, b_l, b_r, 0.13)
    write_wav(out_dir / "device_connect.wav", L, R)

    # 3. Device Disconnect: Quiet descending dark fifth (A3 -> D3)
    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, b_l, b_r, 0.0)
    mix_at(L, R, a_l, a_r, 0.13)
    write_wav(out_dir / "device_disconnect.wav", L, R)

    # 4. Exclamation / Warning: Low solemn bronze/iron resonance
    L, R = synth_tone(0.85, [(164.8, 0.75, 3.4), (246.9, 0.38, 4.8), (392.0, 0.15, 7.0), (82.4, 0.45, 3.0)], attack=0.015)
    write_wav(out_dir / "exclamation.wav", L, R)

    # 5. Error: Muted heavy dark double-thud (never harsh)
    n = int(SR * 0.55)
    L, R = [0.0] * n, [0.0] * n
    t1_l, t1_r = synth_tone(0.24, [(110.0, 0.80, 11.0), (155.6, 0.35, 13.0), (73.4, 0.55, 9.5)], attack=0.006)
    t2_l, t2_r = synth_tone(0.32, [(98.0, 0.85, 8.5), (146.8, 0.30, 10.5), (65.4, 0.60, 7.5)], attack=0.006)
    mix_at(L, R, t1_l, t1_r, 0.0)
    mix_at(L, R, t2_l, t2_r, 0.14)
    write_wav(out_dir / "error.wav", L, R)

    # 6. Empty Recycle Bin: Quiet ember-ash whisper fade
    L, R = synth_filtered_whoosh(0.60, center_hz=185.0, q_smooth=0.93)
    write_wav(out_dir / "recycle_empty.wav", L, R)
    print(f"Synthesized 6 Berserk sounds -> {out_dir}")


def generate_winter_sounds(out_dir: Path):
    # 1. Notification: Delicate crystalline frost glass chime
    L, R = synth_tone(0.75, [(587.3, 0.55, 4.8), (880.0, 0.38, 6.0), (1760.0, 0.16, 9.5), (293.7, 0.25, 4.2)], attack=0.006, detune_r=0.002)
    write_wav(out_dir / "notify.wav", L, R)

    # 2. Device Connect: Ascending crystalline frost triad (D5 -> F#5 -> A5)
    n = int(SR * 0.72)
    L, R = [0.0] * n, [0.0] * n
    c1 = synth_tone(0.36, [(587.3, 0.55, 6.5), (1174.6, 0.22, 9.0)], attack=0.005)
    c2 = synth_tone(0.38, [(740.0, 0.52, 6.2), (1480.0, 0.20, 9.0)], attack=0.005)
    c3 = synth_tone(0.48, [(880.0, 0.58, 4.8), (1760.0, 0.22, 7.5)], attack=0.005)
    mix_at(L, R, c1[0], c1[1], 0.0)
    mix_at(L, R, c2[0], c2[1], 0.09)
    mix_at(L, R, c3[0], c3[1], 0.18)
    write_wav(out_dir / "device_connect.wav", L, R)

    # 3. Device Disconnect: Descending gentle ice-bell cadence (A5 -> D5)
    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, c3[0], c3[1], 0.0)
    mix_at(L, R, c1[0], c1[1], 0.12)
    write_wav(out_dir / "device_disconnect.wav", L, R)

    # 4. Exclamation: Soft frosted chime chord
    L, R = synth_tone(0.75, [(440.0, 0.55, 4.5), (659.3, 0.42, 5.2), (1318.5, 0.16, 8.5)], attack=0.008)
    write_wav(out_dir / "exclamation.wav", L, R)

    # 5. Error: Low muted frozen-glass double tap
    n = int(SR * 0.52)
    L, R = [0.0] * n, [0.0] * n
    e1 = synth_tone(0.22, [(329.6, 0.65, 11.0), (493.9, 0.25, 13.0)], attack=0.005)
    e2 = synth_tone(0.30, [(261.6, 0.70, 9.0), (392.0, 0.25, 11.0)], attack=0.005)
    mix_at(L, R, e1[0], e1[1], 0.0)
    mix_at(L, R, e2[0], e2[1], 0.13)
    write_wav(out_dir / "error.wav", L, R)

    # 6. Empty Recycle Bin: Crisp airy winter breeze fade
    L, R = synth_filtered_whoosh(0.60, center_hz=620.0, q_smooth=0.86)
    write_wav(out_dir / "recycle_empty.wav", L, R)
    print(f"Synthesized 6 Winter sounds -> {out_dir}")


def generate_doom_sounds(out_dir: Path):
    # 1. Notify: Deep armored metal latch settling + faint arcane resonant hum
    n = int(SR * 0.78)
    L, R = [0.0] * n, [0.0] * n
    latch = synth_tone(0.18, [(130.8, 0.75, 16.0), (277.2, 0.42, 18.0), (622.0, 0.20, 22.0)], attack=0.003)
    hum = synth_tone(0.72, [(146.8, 0.55, 3.6), (220.0, 0.35, 4.4), (440.0, 0.14, 6.2)], attack=0.025)
    mix_at(L, R, latch[0], latch[1], 0.0)
    mix_at(L, R, hum[0], hum[1], 0.04)
    write_wav(out_dir / "notify.wav", L, R)

    # 2. USB Connect / Disconnect: Crisp ascending/descending energy-capacitor harmonic tones
    n = int(SR * 0.65)
    c1 = synth_tone(0.32, [(196.0, 0.60, 6.5), (392.0, 0.34, 8.0), (784.0, 0.14, 11.0)], attack=0.006)
    c2 = synth_tone(0.45, [(293.7, 0.65, 5.0), (587.3, 0.34, 6.8), (1174.6, 0.12, 9.5)], attack=0.006)
    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, c1[0], c1[1], 0.0)
    mix_at(L, R, c2[0], c2[1], 0.11)
    write_wav(out_dir / "device_connect.wav", L, R)

    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, c2[0], c2[1], 0.0)
    mix_at(L, R, c1[0], c1[1], 0.11)
    write_wav(out_dir / "device_disconnect.wav", L, R)

    # 3. Warning: Heavy hollow steel resonance
    L, R = synth_tone(0.85, [(123.5, 0.78, 3.2), (185.0, 0.42, 4.5), (311.1, 0.22, 6.5), (61.7, 0.48, 2.8)], attack=0.008)
    write_wav(out_dir / "exclamation.wav", L, R)

    # 4. Error: Dull hydraulic double-thud
    n = int(SR * 0.56)
    L, R = [0.0] * n, [0.0] * n
    h1 = synth_tone(0.22, [(92.5, 0.85, 13.0), (138.6, 0.35, 15.0), (55.0, 0.65, 10.5)], attack=0.004)
    h2 = synth_tone(0.32, [(82.4, 0.88, 9.5), (123.5, 0.32, 11.5), (49.0, 0.68, 8.0)], attack=0.004)
    mix_at(L, R, h1[0], h1[1], 0.0)
    mix_at(L, R, h2[0], h2[1], 0.15)
    write_wav(out_dir / "error.wav", L, R)

    # 5. Recycle Bin Empty: Low echoing stone-chamber door seal
    L, R = synth_filtered_whoosh(0.68, center_hz=115.0, q_smooth=0.95)
    write_wav(out_dir / "recycle_empty.wav", L, R)
    print(f"Synthesized 6 Doom sounds -> {out_dir}")


def generate_daredevil_sounds(out_dir: Path):
    # 1. Notify: Crisp subtle sonar/radar echo ping with receding echo
    n = int(SR * 0.82)
    L, R = [0.0] * n, [0.0] * n
    p1 = synth_tone(0.36, [(1046.5, 0.62, 8.5), (2093.0, 0.20, 12.0), (523.2, 0.18, 7.5)], attack=0.003)
    p2 = synth_tone(0.32, [(1046.5, 0.26, 9.5), (2093.0, 0.08, 13.0)], attack=0.004)
    p3 = synth_tone(0.28, [(1046.5, 0.10, 11.0)], attack=0.004)
    mix_at(L, R, p1[0], p1[1], 0.0)
    mix_at(L, R, p2[0], p2[1], 0.18)
    mix_at(L, R, p3[0], p3[1], 0.36)
    write_wav(out_dir / "notify.wav", L, R)

    # 2. USB Connect / Disconnect: Muffled rooftop-cable snap + soft acoustic click
    n = int(SR * 0.55)
    s1 = synth_tone(0.18, [(392.0, 0.55, 16.0), (784.0, 0.26, 20.0)], attack=0.002)
    s2 = synth_tone(0.26, [(587.3, 0.60, 12.0), (1174.6, 0.22, 16.0)], attack=0.002)
    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, s1[0], s1[1], 0.0)
    mix_at(L, R, s2[0], s2[1], 0.09)
    write_wav(out_dir / "device_connect.wav", L, R)

    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, s2[0], s2[1], 0.0)
    mix_at(L, R, s1[0], s1[1], 0.09)
    write_wav(out_dir / "device_disconnect.wav", L, R)

    # 3. Warning: Low distant subway bass thrum
    L, R = synth_tone(0.80, [(73.4, 0.80, 3.2), (110.0, 0.42, 4.0), (146.8, 0.18, 5.2)], attack=0.03)
    write_wav(out_dir / "exclamation.wav", L, R)

    # 4. Error: Tense muted glass chime
    n = int(SR * 0.55)
    L, R = [0.0] * n, [0.0] * n
    g1 = synth_tone(0.24, [(659.3, 0.55, 11.0), (932.3, 0.22, 14.0)], attack=0.004)
    g2 = synth_tone(0.32, [(587.3, 0.60, 9.0), (830.6, 0.20, 12.0)], attack=0.004)
    mix_at(L, R, g1[0], g1[1], 0.0)
    mix_at(L, R, g2[0], g2[1], 0.13)
    write_wav(out_dir / "error.wav", L, R)

    # 5. Recycle Bin Empty: Soft fading rain-wash / echo hush
    L, R = synth_filtered_whoosh(0.62, center_hz=420.0, q_smooth=0.84)
    write_wav(out_dir / "recycle_empty.wav", L, R)
    print(f"Synthesized 6 Daredevil sounds -> {out_dir}")


def generate_tva_sounds(out_dir: Path):
    # 1. Notify: Tactile vintage mechanical relay click + warm muted vacuum-tube chime
    n = int(SR * 0.72)
    L, R = [0.0] * n, [0.0] * n
    click = synth_tone(0.05, [(420.0, 0.65, 55.0), (1280.0, 0.35, 65.0)], attack=0.001)
    tube = synth_tone(0.64, [(349.2, 0.62, 4.8), (523.3, 0.34, 6.2), (174.6, 0.28, 4.2)], attack=0.012)
    mix_at(L, R, click[0], click[1], 0.0)
    mix_at(L, R, tube[0], tube[1], 0.035)
    write_wav(out_dir / "notify.wav", L, R)

    # 2. USB Connect / Disconnect: Soft analog tape-deck engage/disengage clicks + warm tones
    n = int(SR * 0.62)
    t1 = synth_tone(0.28, [(293.7, 0.58, 7.0), (440.0, 0.28, 8.8)], attack=0.005)
    t2 = synth_tone(0.38, [(440.0, 0.62, 5.6), (659.3, 0.26, 7.5)], attack=0.005)
    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, click[0], click[1], 0.0)
    mix_at(L, R, t1[0], t1[1], 0.02)
    mix_at(L, R, t2[0], t2[1], 0.13)
    write_wav(out_dir / "device_connect.wav", L, R)

    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, click[0], click[1], 0.0)
    mix_at(L, R, t2[0], t2[1], 0.02)
    mix_at(L, R, t1[0], t1[1], 0.13)
    write_wav(out_dir / "device_disconnect.wav", L, R)

    # 3. Warning / Error: Classic subtle amber-monitor dual beep (warm sine, never harsh)
    n = int(SR * 0.52)
    L, R = [0.0] * n, [0.0] * n
    b1 = synth_tone(0.16, [(523.3, 0.58, 9.0), (261.6, 0.22, 9.5)], attack=0.006)
    b2 = synth_tone(0.22, [(440.0, 0.62, 7.8), (220.0, 0.22, 8.5)], attack=0.006)
    mix_at(L, R, b1[0], b1[1], 0.0)
    mix_at(L, R, b2[0], b2[1], 0.16)
    write_wav(out_dir / "exclamation.wav", L, R)

    L, R = [0.0] * n, [0.0] * n
    e1 = synth_tone(0.16, [(392.0, 0.60, 10.0), (196.0, 0.25, 10.0)], attack=0.006)
    e2 = synth_tone(0.24, [(311.1, 0.64, 8.5), (155.6, 0.25, 8.5)], attack=0.006)
    mix_at(L, R, e1[0], e1[1], 0.0)
    mix_at(L, R, e2[0], e2[1], 0.16)
    write_wav(out_dir / "error.wav", L, R)

    # 4. Recycle Bin Empty: Brief soft CRT degauss / pruning whoosh fading to silence
    L, R = synth_filtered_whoosh(0.64, center_hz=260.0, q_smooth=0.90)
    write_wav(out_dir / "recycle_empty.wav", L, R)
    print(f"Synthesized 6 TVA sounds -> {out_dir}")


def generate_onepiece_sounds(out_dir: Path):
    # 1. Notify: Soft muted Drums of Liberation warm low-mid tom double-pulse
    n = int(SR * 0.72)
    L, R = [0.0] * n, [0.0] * n
    d1 = synth_tone(0.28, [(128.0, 0.78, 10.5), (192.0, 0.36, 13.0), (85.0, 0.50, 9.0)], attack=0.005)
    d2 = synth_tone(0.38, [(148.0, 0.72, 8.2), (222.0, 0.34, 10.5), (98.0, 0.45, 7.5)], attack=0.005)
    mix_at(L, R, d1[0], d1[1], 0.0)
    mix_at(L, R, d2[0], d2[1], 0.16)
    write_wav(out_dir / "notify.wav", L, R)

    # 2. USB Connect / Disconnect: Bright ascending/descending nautical wind-chime rush
    n = int(SR * 0.75)
    c1 = synth_tone(0.34, [(523.3, 0.50, 6.2), (1046.5, 0.22, 8.5)], attack=0.004)
    c2 = synth_tone(0.36, [(659.3, 0.50, 5.8), (1318.5, 0.20, 8.2)], attack=0.004)
    c3 = synth_tone(0.46, [(784.0, 0.55, 4.8), (1568.0, 0.22, 7.2)], attack=0.004)
    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, c1[0], c1[1], 0.0)
    mix_at(L, R, c2[0], c2[1], 0.08)
    mix_at(L, R, c3[0], c3[1], 0.16)
    write_wav(out_dir / "device_connect.wav", L, R)

    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, c3[0], c3[1], 0.0)
    mix_at(L, R, c2[0], c2[1], 0.08)
    mix_at(L, R, c1[0], c1[1], 0.16)
    write_wav(out_dir / "device_disconnect.wav", L, R)

    # 3. Warning: Dull wooden ship-hull knock
    n = int(SR * 0.45)
    L, R = [0.0] * n, [0.0] * n
    k1 = synth_tone(0.18, [(165.0, 0.75, 18.0), (247.5, 0.35, 22.0), (110.0, 0.45, 16.0)], attack=0.002)
    k2 = synth_tone(0.22, [(155.0, 0.70, 15.0), (232.0, 0.30, 19.0)], attack=0.002)
    mix_at(L, R, k1[0], k1[1], 0.0)
    mix_at(L, R, k2[0], k2[1], 0.12)
    write_wav(out_dir / "exclamation.wav", L, R)

    # 4. Error: Muffled brass ship's bell tone
    L, R = synth_tone(0.75, [(330.0, 0.62, 4.4), (495.0, 0.34, 5.8), (825.0, 0.16, 8.5), (165.0, 0.30, 4.0)], attack=0.006)
    write_wav(out_dir / "error.wav", L, R)

    # 5. Recycle Bin Empty: Soft distant ocean wave hush fading to silence
    L, R = synth_filtered_whoosh(0.72, center_hz=240.0, q_smooth=0.92)
    write_wav(out_dir / "recycle_empty.wav", L, R)
    print(f"Synthesized 6 One Piece sounds -> {out_dir}")


def generate_inscryption_sounds(out_dir: Path):
    # 1. Notify: Crisp tactile parchment-card flick + soft wooden table tap
    n = int(SR * 0.48)
    L, R = [0.0] * n, [0.0] * n
    flick = synth_filtered_whoosh(0.09, center_hz=920.0, q_smooth=0.72)
    tap = synth_tone(0.22, [(185.0, 0.72, 19.0), (277.5, 0.32, 22.0), (118.0, 0.42, 16.0)], attack=0.002)
    mix_at(L, R, flick[0], flick[1], 0.0)
    mix_at(L, R, tap[0], tap[1], 0.055)
    write_wav(out_dir / "notify.wav", L, R)

    # 2. USB Connect / Disconnect: Mechanical brass scale-weight / wooden card-snap clicks
    n = int(SR * 0.56)
    w1 = synth_tone(0.18, [(261.6, 0.62, 16.0), (523.3, 0.28, 20.0)], attack=0.002)
    w2 = synth_tone(0.26, [(349.2, 0.66, 12.5), (698.5, 0.26, 16.0)], attack=0.002)
    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, w1[0], w1[1], 0.0)
    mix_at(L, R, w2[0], w2[1], 0.11)
    write_wav(out_dir / "device_connect.wav", L, R)

    L, R = [0.0] * n, [0.0] * n
    mix_at(L, R, w2[0], w2[1], 0.0)
    mix_at(L, R, w1[0], w1[1], 0.11)
    write_wav(out_dir / "device_disconnect.wav", L, R)

    # 3. Warning: Low muted cello-like dark wood drone
    L, R = synth_tone(0.82, [(110.0, 0.72, 3.2), (165.0, 0.40, 4.2), (220.0, 0.24, 5.2), (73.4, 0.45, 2.8)], attack=0.04)
    write_wav(out_dir / "exclamation.wav", L, R)

    # 4. Error: Dull iron cabin latch knock
    n = int(SR * 0.48)
    L, R = [0.0] * n, [0.0] * n
    k1 = synth_tone(0.16, [(120.0, 0.80, 18.0), (180.0, 0.36, 22.0)], attack=0.002)
    k2 = synth_tone(0.24, [(98.0, 0.82, 13.5), (147.0, 0.34, 17.0)], attack=0.002)
    mix_at(L, R, k1[0], k1[1], 0.0)
    mix_at(L, R, k2[0], k2[1], 0.13)
    write_wav(out_dir / "error.wav", L, R)

    # 5. Recycle Bin Empty: Soft match-strike hiss fading into quiet ash hush
    L, R = synth_filtered_whoosh(0.58, center_hz=780.0, q_smooth=0.78)
    write_wav(out_dir / "recycle_empty.wav", L, R)
    print(f"Synthesized 6 Inscryption sounds -> {out_dir}")


def main():
    generate_berserk_sounds(ROOT_DIR / "worlds" / "berserk" / "sounds")
    generate_winter_sounds(ROOT_DIR / "worlds" / "winter" / "sounds")
    generate_doom_sounds(ROOT_DIR / "worlds" / "doom" / "sounds")
    generate_daredevil_sounds(ROOT_DIR / "worlds" / "daredevil" / "sounds")
    generate_tva_sounds(ROOT_DIR / "worlds" / "tva" / "sounds")
    generate_onepiece_sounds(ROOT_DIR / "worlds" / "onepiece" / "sounds")
    generate_inscryption_sounds(ROOT_DIR / "worlds" / "inscryption" / "sounds")


if __name__ == "__main__":
    main()
