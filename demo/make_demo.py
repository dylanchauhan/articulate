#!/usr/bin/env python3
"""Render the Articulate *concept* demo video (TikTok 9:16, 1080x1920, 30 fps).

The app is not built yet, so every frame carries a "concept prototype ·
illustrative data" badge. Scores are computed with the ARCHITECTURE.md
similarity formula from the illustrative metrics below so they stay
internally consistent. Replace this video with a real screen recording once
Gates 1-3 pass.

Requires: macOS `say`, ffmpeg, numpy, Pillow.
Usage:   python demo/make_demo.py [--preview]   (preview = 12 fps, faster)
"""
from __future__ import annotations

import argparse
import math
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
VOICE, RATE = "Samantha", 170
SR = 24000
LEAD = 0.25  # seconds of silence before each scene's voiceover
TAIL = 0.55

# ---------------------------------------------------------------- palette
BG = (20, 18, 28)
SURF = (31, 27, 46)
SURF2 = (42, 37, 62)
LINE = (62, 56, 88)
LAV = (184, 166, 255)
ACC = (124, 108, 240)
TXT = (236, 233, 247)
MUT = (154, 148, 176)
WARN = (255, 184, 107)
GOOD = (126, 224, 181)
BLUE = (120, 180, 255)

AV = "/System/Library/Fonts/Avenir Next.ttc"
WEIGHT = {"bold": 0, "demi": 2, "med": 5, "reg": 7, "heavy": 8}
_FC: dict = {}


def F(size: int, w: str = "demi") -> ImageFont.FreeTypeFont:
    key = (size, w)
    if key not in _FC:
        _FC[key] = ImageFont.truetype(AV, size, index=WEIGHT[w])
    return _FC[key]


# ---------------------------------------------------------------- illustrative data
DIMS = [  # name, weight, tolerance, unit, key
    ("Speaking pace", 0.25, 35.0, "WPM", "pace"),
    ("Pause patterns", 0.25, None, "/min", "pauses"),
    ("Vocal variety", 0.20, 3.0, "st", "pitch"),
    ("Loudness dynamics", 0.15, 4.0, "dB", "loud"),
    ("Filler control", 0.15, 3.0, "/min", "fill"),
]
REF = dict(pace=148, pause_rate=9.5, pause_med=0.80, pitch=7.8, loud=11.0, fill=0.8)
A1 = dict(pace=171, pause_rate=3.2, pause_med=0.45, pitch=3.9, loud=7.0, fill=9.0)
A2 = dict(pace=152, pause_rate=7.8, pause_med=0.70, pitch=5.9, loud=9.5, fill=3.0)


def _sim(d: float, tol: float) -> float:
    return 100.0 * math.exp(-((d / tol) ** 2))


def dim_scores(u: dict, r: dict = REF) -> dict:
    return {
        "pace": _sim(abs(u["pace"] - r["pace"]), 35),
        "pauses": (_sim(abs(u["pause_rate"] - r["pause_rate"]), 4)
                   + _sim(abs(u["pause_med"] - r["pause_med"]), 0.6)) / 2,
        "pitch": _sim(abs(u["pitch"] - r["pitch"]), 3),
        "loud": _sim(abs(u["loud"] - r["loud"]), 4),
        "fill": _sim(max(0.0, u["fill"] - r["fill"]), 3),  # one-sided
    }


def total(u: dict) -> float:
    s = dim_scores(u)
    return sum(wt * s[k] for _, wt, _, _, k in DIMS)


S1, S2 = round(total(A1)), round(total(A2))


# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def prog(t, start, dur=0.45):
    return ease((t - start) / dur)


def mix(c1, c2, a):
    a = clamp(a)
    return tuple(int(c1[i] + (c2[i] - c1[i]) * a) for i in range(3))


def fade(c, a, base=BG):
    return mix(base, c, a)


def mmss(s: float) -> str:
    s = max(0, int(s))
    return f"{s // 60}:{s % 60:02d}"


def tw(text, font):
    return font.getlength(text)


def wrap(text, font, maxw):
    out, line = [], ""
    for word in text.split():
        cand = (line + " " + word).strip()
        if tw(cand, font) <= maxw or not line:
            line = cand
        else:
            out.append(line)
            line = word
    if line:
        out.append(line)
    return out


def card(d, box, fill=SURF, r=28, outline=None):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=2 if outline else 0)


def ripple(d, x, y, t, start):
    p = (t - start) / 0.6
    if 0 <= p <= 1:
        rad = 20 + 60 * p
        d.ellipse((x - rad, y - rad, x + rad, y + rad), outline=fade(TXT, 1 - p), width=5)
        d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=fade(TXT, 0.6 * (1 - p)))


def check(d, x, y, s, col):
    d.line([(x - s * .45, y), (x - s * .1, y + s * .35), (x + s * .5, y - s * .35)], fill=col, width=6)


def make_bg():
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    glow = np.exp(-(((x - 0.85) ** 2) / 0.12 + ((y - 0.08) ** 2) / 0.05)) * 0.55
    glow2 = np.exp(-(((x - 0.1) ** 2) / 0.15 + ((y - 0.95) ** 2) / 0.06)) * 0.35
    arr = np.zeros((H, W, 3))
    for i in range(3):
        arr[..., i] = BG[i] + (ACC[i] - BG[i]) * 0.22 * glow + (LAV[i] - BG[i]) * 0.10 * glow2
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


TABS = ["Practice", "Analysis", "Timeline", "Progress"]


def chrome(d, tab):
    # concept badge (always on)
    label = "CONCEPT PROTOTYPE · ILLUSTRATIVE DATA"
    f = F(24, "demi")
    wdt = tw(label, f) + 44
    d.rounded_rectangle(((W - wdt) / 2, 62, (W + wdt) / 2, 106), 22, fill=(60, 40, 30), outline=WARN, width=2)
    d.text((W / 2, 84), label, font=f, fill=WARN, anchor="mm")
    if tab is None:
        return
    d.text((70, 178), "Articulate", font=F(46, "heavy"), fill=LAV, anchor="lm")
    d.text((1010, 178), "Mentor A", font=F(28, "med"), fill=MUT, anchor="rm")
    x = 70
    for name in TABS:
        f = F(30, "demi")
        wd = tw(name, f) + 48
        on = name == tab
        d.rounded_rectangle((x, 228, x + wd, 284), 28, fill=ACC if on else SURF, outline=None if on else LINE, width=2)
        d.text((x + wd / 2, 256), name, font=f, fill=TXT if on else MUT, anchor="mm")
        x += wd + 14


def waveform(d, cx, cy, width, t, amp=90, n=48, col=LAV, a=1.0, seed=0.0):
    bw = width / n
    for i in range(n):
        v = abs(math.sin(i * 0.55 + t * 7 + seed)) * 0.6 + abs(math.sin(i * 0.23 - t * 3.1)) * 0.4
        v *= 0.25 + 0.75 * abs(math.sin(i / n * math.pi))
        h = 8 + amp * v
        x = cx - width / 2 + i * bw
        d.rounded_rectangle((x + 3, cy - h / 2, x + bw - 3, cy + h / 2), 5, fill=fade(col, a))


def mic(d, cx, cy, t, r=90):
    pulse = (math.sin(t * 5) + 1) / 2
    rr = r + 18 + 18 * pulse
    d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=mix(SURF, (120, 40, 60), 0.5))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(230, 72, 96))
    d.rounded_rectangle((cx - 18, cy - 44, cx + 18, cy + 14), 18, fill=TXT)
    d.arc((cx - 34, cy - 20, cx + 34, cy + 34), 0, 180, fill=TXT, width=6)
    d.line((cx, cy + 34, cx, cy + 50), fill=TXT, width=6)


# ---------------------------------------------------------------- scenes
def s_hook(d, t, T):
    lines = [("1 minute.", 0.15), ("1 interview answer.", 1.1), ("1 speaker I admire.", 2.3)]
    for i, (s, st) in enumerate(lines):
        p = prog(t, st, 0.5)
        d.text((W / 2, 560 + i * 130 + 30 * (1 - p)), s, font=F(92, "heavy"), fill=fade(TXT if i < 2 else LAV, p), anchor="mm")
    p = prog(t, 3.6, 0.6)
    d.text((W / 2, 1000), "Here's what I learned.", font=F(54, "med"), fill=fade(MUT, p), anchor="mm")
    waveform(d, W / 2, 1180, 820, t, amp=120, a=0.8)


def s_intro(d, t, T):
    p = prog(t, 0.1, 0.6)
    d.text((W / 2, 520 + 30 * (1 - p)), "Articulate", font=F(140, "heavy"), fill=fade(LAV, p), anchor="mm")
    d.text((W / 2, 650), "Speak like the people who inspire you.", font=F(44, "med"), fill=fade(TXT, prog(t, 0.6)), anchor="mm")
    chips = ["Pace", "Pauses", "Pitch", "Volume", "Fillers"]
    f = F(40, "demi")
    rows = [chips[:3], chips[3:]]
    k = 0
    for ri, row in enumerate(rows):
        widths = [tw(c, f) + 64 for c in row]
        x = (W - (sum(widths) + 20 * (len(row) - 1))) / 2
        for c, wd in zip(row, widths):
            a = prog(t, 2.4 + 0.35 * k)
            y = 790 + ri * 110 + 20 * (1 - a)
            d.rounded_rectangle((x, y, x + wd, y + 80), 40, fill=fade(SURF2, a), outline=fade(LAV, a), width=2)
            d.text((x + wd / 2, y + 40), c, font=f, fill=fade(TXT, a), anchor="mm")
            x += wd + 20
            k += 1
    a = prog(t, T - 4.2, 0.6)
    d.text((W / 2, 1080), "No voice cloning.", font=F(48, "demi"), fill=fade(WARN, a), anchor="mm")
    d.text((W / 2, 1150), "Just technique you can practise.", font=F(48, "demi"), fill=fade(GOOD, prog(t, T - 3.2, 0.6)), anchor="mm")


def s_practice(d, t, T):
    chrome(d, "Practice")
    a = prog(t, 0.1)
    card(d, (70, 330, 1010, 610), fill=fade(SURF, a))
    d.text((110, 380), "REFERENCE SPEAKER", font=F(26, "demi"), fill=fade(MUT, a), anchor="lm")
    d.rounded_rectangle((110, 420, 970, 490), 16, fill=fade(SURF2, a))
    name = "Mentor A — keynote (consented)"
    shown = name[: int(len(name) * clamp((t - 0.4) / 1.2))]
    d.text((134, 455), shown, font=F(34, "med"), fill=fade(TXT, a), anchor="lm")
    b = prog(t, 1.8)
    d.text((110, 550), "reference_keynote.m4a  ·  2:41", font=F(30, "med"), fill=fade(TXT, b), anchor="lm")
    d.text((970, 550), "saved for retries", font=F(28, "demi"), fill=fade(GOOD, b), anchor="rm")
    c = prog(t, 3.0)
    card(d, (70, 650, 1010, 1010), fill=fade(SURF, c))
    d.text((110, 700), "YOUR ATTEMPT  ·  interview answer", font=F(26, "demi"), fill=fade(MUT, c), anchor="lm")
    if c > 0.5:
        mic(d, 230, 840, t)
        rec = clamp((t - 3.2) / (T - 5.0)) * 42
        d.text((360, 800), f"Recording  {mmss(rec)}", font=F(40, "demi"), fill=TXT, anchor="lm")
        waveform(d, 660, 880, 600, t, amp=70, n=32, col=LAV, seed=1)
    pressed = t > T - 1.6
    bc = LAV if pressed else ACC
    d.rounded_rectangle((70, 1050, 1010, 1150), 50, fill=fade(bc, prog(t, 3.4)))
    d.text((W / 2, 1100), "Analyze both recordings", font=F(40, "bold"), fill=fade(BG if pressed else TXT, prog(t, 3.4)), anchor="mm")
    ripple(d, 700, 1100, t, T - 1.6)


STEPS = [("Ingest", "decode · validate · hash"), ("Transcribe", "word-level timestamps"),
         ("Signals", "pitch (Praat) · loudness (RMS)"), ("Align", "words · sentences · gaps"),
         ("Metrics", "pace · pauses · fillers"), ("Compare", "similarity · coverage")]


def s_pipeline(d, t, T):
    chrome(d, "Practice")
    d.text((70, 360), "Same pipeline for both clips", font=F(48, "bold"), fill=TXT, anchor="lm")
    span = (T - 1.2) / len(STEPS)
    for i, (name, sub) in enumerate(STEPS):
        y = 450 + i * 112
        a = prog(t, 0.2 + i * 0.12)
        card(d, (70, y, 1010, y + 96), fill=fade(SURF, a), r=22)
        done = t > 0.6 + (i + 1) * span
        active = not done and t > 0.6 + i * span
        cx, cy = 130, y + 48
        if done:
            d.ellipse((cx - 26, cy - 26, cx + 26, cy + 26), fill=LAV)
            check(d, cx, cy, 30, BG)
        else:
            d.ellipse((cx - 26, cy - 26, cx + 26, cy + 26), outline=fade(LAV if active else LINE, a), width=4)
            if active:
                ang = (t * 360) % 360
                d.arc((cx - 26, cy - 26, cx + 26, cy + 26), ang, ang + 90, fill=TXT, width=6)
        d.text((180, cy - 16), name, font=F(36, "demi"), fill=fade(TXT, a), anchor="lm")
        d.text((180, cy + 22), sub, font=F(26, "med"), fill=fade(MUT, a), anchor="lm")
        for j, who in enumerate(["Ref", "You"]):
            x = 820 + j * 90
            d.rounded_rectangle((x, cy - 20, x + 74, cy + 20), 20, fill=fade(SURF2 if not done else mix(SURF2, ACC, .6), a))
            d.text((x + 37, cy), who, font=F(22, "demi"), fill=fade(TXT, a), anchor="mm")
    p = clamp((t - 0.6) / (T - 1.2))
    d.rounded_rectangle((70, 1150, 1010, 1166), 8, fill=SURF2)
    d.rounded_rectangle((70, 1150, 70 + 940 * p, 1166), 8, fill=LAV)


def s_score(d, t, T):
    chrome(d, "Analysis")
    cx, cy, r = W / 2, 700, 250
    p = ease((t - 0.3) / 2.2)
    val = S1 * p
    d.arc((cx - r, cy - r, cx + r, cy + r), 0, 360, fill=SURF2, width=36)
    if val > 0.5:
        d.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * val / 100, fill=WARN, width=36)
    d.text((cx, cy - 20), f"{val:.0f}", font=F(170, "heavy"), fill=TXT, anchor="mm")
    d.text((cx, cy + 90), "/ 100", font=F(40, "med"), fill=MUT, anchor="mm")
    d.text((cx, 380), "Delivery similarity  (heuristic)", font=F(38, "demi"), fill=TXT, anchor="mm")
    a = prog(t, 2.8)
    card(d, (120, 1010, 960, 1150), fill=fade(SURF, a), r=24)
    d.text((cx, 1055), "Coverage 100%  ·  5 of 5 dimensions", font=F(36, "demi"), fill=fade(GOOD, a), anchor="mm")
    d.text((cx, 1105), "vs Mentor A  ·  analysis v1  ·  score v1", font=F(28, "med"), fill=fade(MUT, a), anchor="mm")


def _dim_val(key, u):
    return {"pace": f"{u['pace']:.0f}", "pauses": f"{u['pause_rate']:.1f}/min",
            "pitch": f"{u['pitch']:.1f} st", "loud": f"{u['loud']:.1f} dB", "fill": f"{u['fill']:.1f}/min"}[key]


def s_dims(d, t, T):
    chrome(d, "Analysis")
    d.text((70, 360), "Breakdown", font=F(48, "bold"), fill=TXT, anchor="lm")
    sc = dim_scores(A1)
    for i, (name, wt, _, unit, key) in enumerate(DIMS):
        y = 430 + i * 150
        a = prog(t, 0.3 + i * 0.35)
        card(d, (70, y, 1010, y + 132), fill=fade(SURF, a), r=22)
        d.text((104, y + 36), f"{name}", font=F(34, "demi"), fill=fade(TXT, a), anchor="lm")
        d.text((976, y + 36), f"{wt * 100:.0f}%", font=F(26, "med"), fill=fade(MUT, a), anchor="rm")
        u = _dim_val(key, A1) + (" WPM" if key == "pace" else "")
        r = _dim_val(key, REF) + (" WPM" if key == "pace" else "")
        d.text((104, y + 78), f"You {u}   ·   Ref {r}", font=F(27, "med"), fill=fade(MUT, a), anchor="lm")
        s = sc[key]
        bp = ease((t - 0.6 - i * 0.35) / 1.0)
        col = GOOD if s >= 70 else (LAV if s >= 40 else WARN)
        d.rounded_rectangle((104, y + 104, 850, y + 116), 6, fill=fade(SURF2, a))
        if bp > 0 and s > 1:
            d.rounded_rectangle((104, y + 104, 104 + 746 * s / 100 * bp, y + 116), 6, fill=col)
        d.text((976, y + 104), f"{s * bp:.0f}", font=F(34, "bold"), fill=fade(col, a), anchor="rm")


FIXES = [
    ("Replace fillers with silence", "9.0/min vs ref 0.8 · cluster 0:12–0:19", "Pause one beat where you'd say 'um'.", "0:12"),
    ("Slow down the middle", "188 WPM at 0:20–0:40 vs ref 148", "Read it at a walking pace, breathe at commas.", "0:20"),
    ("Hold energy to sentence ends", "last words −7 dB vs sentence · 4 times", "Land the final word like it matters.", "0:33"),
]


def s_fixes(d, t, T):
    chrome(d, "Analysis")
    d.text((70, 360), "Top 3 changes to try", font=F(48, "bold"), fill=TXT, anchor="lm")
    starts = [0.4, T * 0.36, T * 0.62]
    for i, (title, ev, ex, ts) in enumerate(FIXES):
        y = 430 + i * 250
        a = prog(t, starts[i], 0.5)
        if a <= 0:
            continue
        off = 80 * (1 - a)
        card(d, (70 + off, y, 1010 + off, y + 228), fill=fade(SURF, a), r=26, outline=fade(LINE, a))
        d.ellipse((104 + off, y + 30, 160 + off, y + 86), fill=fade(ACC, a))
        d.text((132 + off, y + 58), str(i + 1), font=F(32, "bold"), fill=fade(TXT, a), anchor="mm")
        d.text((184 + off, y + 58), title, font=F(36, "demi"), fill=fade(TXT, a), anchor="lm")
        d.text((104 + off, y + 125), ev, font=F(28, "med"), fill=fade(WARN, a), anchor="lm")
        d.text((104 + off, y + 180), ex, font=F(28, "med"), fill=fade(MUT, a), anchor="lm")
        d.rounded_rectangle((850 + off, y + 36, 980 + off, y + 82), 23, fill=fade(SURF2, a), outline=fade(LAV, a), width=2)
        d.text((915 + off, y + 59), ts, font=F(26, "demi"), fill=fade(LAV, a), anchor="mm")


TRANSCRIPT = ("So, um, last year I was leading a five person team, and uh, our launch was, um, slipping. "
              "So I, like, sat everyone down and, uh, we rebuilt the plan in one week. "
              "We shipped on time, and the team still talks about it.")
FILLERS = {"um,", "uh,", "um"}
CANDIDATES = {"like,"}


def _player(d, y, pos, playing, dur=45):
    card(d, (70, y, 1010, y + 220), fill=(12, 11, 18), r=26)
    waveform(d, W / 2, y + 85, 760, pos * 0.4, amp=60, n=40, col=mix(LAV, BG, 0.4))
    cx = 130
    if playing:
        d.rectangle((cx - 14, y + 170, cx - 4, y + 200), fill=TXT)
        d.rectangle((cx + 4, y + 170, cx + 14, y + 200), fill=TXT)
    else:
        d.polygon([(cx - 12, y + 168), (cx - 12, y + 202), (cx + 16, y + 185)], fill=TXT)
    x0, x1 = 180, 860
    d.rounded_rectangle((x0, y + 180, x1, y + 190), 5, fill=SURF2)
    px = x0 + (x1 - x0) * pos / dur
    d.rounded_rectangle((x0, y + 180, px, y + 190), 5, fill=LAV)
    d.ellipse((px - 12, y + 173, px + 12, y + 197), fill=TXT)
    d.text((975, y + 185), f"{mmss(pos)} / {mmss(dur)}", font=F(24, "med"), fill=MUT, anchor="rm")


def s_timeline(d, t, T):
    chrome(d, "Timeline")
    tap_t = T * 0.42
    jumped = t >= tap_t
    pos = 3 + t * 0.4 if not jumped else 12 + (t - tap_t)
    _player(d, 330, pos, playing=True)
    card(d, (70, 590, 1010, 1180), r=26)
    d.text((104, 635), "TRANSCRIPT", font=F(24, "demi"), fill=MUT, anchor="lm")
    f = F(38, "med")
    x, y = 104, 690
    tap_xy = None
    um_seen = 0
    for word in TRANSCRIPT.split():
        wd = tw(word, f)
        if x + wd > 976:
            x, y = 104, y + 64
        key = word.lower()
        if key in FILLERS:
            um_seen += 1
            hl = jumped and um_seen == 2
            d.rounded_rectangle((x - 8, y - 6, x + wd + 8, y + 50), 12, fill=mix(BG, WARN, 0.35 if not hl else 0.8),
                                outline=TXT if hl else None, width=3)
            d.text((x, y), word, font=f, fill=TXT if not hl else BG)
            if um_seen == 2:
                tap_xy = (x + wd / 2, y + 22)
        elif key in CANDIDATES:
            d.rounded_rectangle((x - 8, y - 6, x + wd + 8, y + 50), 12, outline=LAV, width=2)
            d.text((x, y), word, font=f, fill=LAV)
        else:
            d.text((x, y), word, font=f, fill=TXT)
        x += wd + tw(" ", f)
    # legend
    ly = 1120
    d.rounded_rectangle((104, ly - 16, 136, ly + 16), 8, fill=mix(BG, WARN, 0.35))
    d.text((150, ly), "filler", font=F(26, "med"), fill=MUT, anchor="lm")
    d.rounded_rectangle((270, ly - 16, 302, ly + 16), 8, outline=LAV, width=2)
    d.text((316, ly), "candidate (needs context)", font=F(26, "med"), fill=MUT, anchor="lm")
    if tap_xy:
        ripple(d, tap_xy[0], tap_xy[1], t, tap_t - 0.15)


def _series():
    rng = np.random.default_rng(7)
    tt = np.linspace(0, 45, 450)
    pitch = 3.2 * np.sin(tt * 0.9) + 1.8 * np.sin(tt * 2.3 + 1) + rng.normal(0, 0.5, tt.size)
    flat = (tt > 24) & (tt < 31)
    pitch[flat] = 0.6 * np.sin(tt[flat] * 3) + rng.normal(0, 0.2, flat.sum())
    pitch[(np.sin(tt * 1.7) > 0.93)] = np.nan  # unvoiced gaps
    loud = 4 * np.sin(tt * 0.7) + 2 * np.sin(tt * 2.1) + rng.normal(0, 0.6, tt.size)
    for e in (9.5, 18, 33, 41):
        loud -= 7 * np.exp(-((tt - e) ** 2) / 0.4)
    pace = 160 + 22 * np.exp(-((tt - 30) ** 2) / 60) + 8 * np.sin(tt * 0.3)
    return tt, pitch, loud, pace


TT, PITCH, LOUD, PACE = _series()


def _chart(d, y, h, label, unit, ys, lo, hi, col, t, T, highlight=None):
    card(d, (70, y, 1010, y + h), r=22)
    d.text((100, y + 34), label, font=F(28, "demi"), fill=TXT, anchor="lm")
    d.text((100 + tw(label, F(28, "demi")) + 16, y + 36), unit, font=F(22, "med"), fill=MUT, anchor="lm")
    x0, x1, y0, y1 = 100, 980, y + 64, y + h - 24
    d.line((x0, (y0 + y1) / 2, x1, (y0 + y1) / 2), fill=SURF2, width=2)
    X = x0 + (x1 - x0) * TT / 45
    Y = y1 - (y1 - y0) * (ys - lo) / (hi - lo)
    seg = []
    for xv, yv in zip(X, Y):
        if np.isnan(yv):
            if len(seg) > 1:
                d.line(seg, fill=col, width=4)
            seg = []
        else:
            seg.append((float(xv), float(yv)))
    if len(seg) > 1:
        d.line(seg, fill=col, width=4)
    if highlight:
        a, s0, s1, text = highlight
        if a > 0:
            hx0, hx1 = x0 + (x1 - x0) * s0 / 45, x0 + (x1 - x0) * s1 / 45
            d.rounded_rectangle((hx0, y0 - 6, hx1, y1 + 6), 10, outline=fade(WARN, a), width=4)
            d.text((hx1, y + 34), text, font=F(24, "demi"), fill=fade(WARN, a), anchor="rm")
    ph = x0 + (x1 - x0) * clamp(t / T)
    d.line((ph, y + 56, ph, y + h - 16), fill=LAV, width=3)


def s_charts(d, t, T):
    chrome(d, "Timeline")
    hp = prog(t, T * 0.45, 0.5)
    _chart(d, 330, 270, "Pitch", "st", PITCH, -7, 7, LAV, t, T,
           highlight=(hp, 24, 31, "Monotone candidate 0:24–0:31"))
    _chart(d, 620, 270, "Relative loudness", "dB vs speech median", LOUD, -12, 9, BLUE, t, T)
    _chart(d, 910, 270, "Pace (20 s window)", "WPM", PACE, 120, 200, GOOD, t, T)
    d.text((W / 2, 1220), "Shared time axis · gaps = unvoiced, not zero", font=F(26, "med"), fill=MUT, anchor="mm")


def s_retry(d, t, T):
    chrome(d, "Practice")
    card(d, (70, 330, 1010, 520), r=26)
    d.text((110, 385), "REFERENCE", font=F(26, "demi"), fill=MUT, anchor="lm")
    d.text((110, 450), "Mentor A — reused, no re-upload", font=F(36, "demi"), fill=GOOD, anchor="lm")
    card(d, (70, 560, 1010, 960), r=26)
    d.text((110, 615), "ATTEMPT 2  ·  interview answer", font=F(26, "demi"), fill=MUT, anchor="lm")
    mic(d, 230, 770, t)
    d.text((360, 730), f"Recording  {mmss(clamp(t / T) * 45)}", font=F(40, "demi"), fill=TXT, anchor="lm")
    waveform(d, 660, 810, 600, t, amp=80, n=32, seed=2)


def s_progress(d, t, T):
    chrome(d, "Progress")
    d.text((70, 350), "Mentor A  ·  analysis v1  ·  comparable", font=F(30, "demi"), fill=GOOD, anchor="lm")
    for i, (lab, s, col, st) in enumerate([("Attempt 1", S1, WARN, 0.2), ("Attempt 2", S2, GOOD, 1.0)]):
        x = 70 + i * 480
        a = prog(t, st)
        card(d, (x, 400, x + 460, 640), fill=fade(SURF, a), r=26)
        d.text((x + 230, 450), lab, font=F(30, "demi"), fill=fade(MUT, a), anchor="mm")
        v = s * ease((t - st) / 1.4)
        d.text((x + 230, 560), f"{v:.0f}", font=F(120, "heavy"), fill=fade(col, a), anchor="mm")
    rows = [("Fillers /min", f"{A1['fill']:.1f}", f"{A2['fill']:.1f}"),
            ("Pauses /min", f"{A1['pause_rate']:.1f}", f"{A2['pause_rate']:.1f}"),
            ("Pitch range (st)", f"{A1['pitch']:.1f}", f"{A2['pitch']:.1f}"),
            ("Pace (WPM)", f"{A1['pace']}", f"{A2['pace']}"),
            ("Loudness range (dB)", f"{A1['loud']:.1f}", f"{A2['loud']:.1f}")]
    for i, (k, v0, v1) in enumerate(rows):
        y = 680 + i * 96
        a = prog(t, 2.4 + i * 0.4)
        card(d, (70, y, 1010, y + 80), fill=fade(SURF, a), r=18)
        d.text((104, y + 40), k, font=F(32, "demi"), fill=fade(TXT, a), anchor="lm")
        d.text((976, y + 40), v1, font=F(32, "bold"), fill=fade(LAV, a), anchor="rm")
        ax = 976 - tw(v1, F(32, "bold")) - 24
        d.line((ax - 40, y + 40, ax, y + 40), fill=fade(MUT, a), width=4)
        d.polygon([(ax + 4, y + 40), (ax - 10, y + 31), (ax - 10, y + 49)], fill=fade(MUT, a))
        d.text((ax - 56, y + 40), v0, font=F(32, "med"), fill=fade(MUT, a), anchor="rm")
    d.text((W / 2, 1180), "Real attempts only · same reference & versions", font=F(26, "med"), fill=MUT, anchor="mm")


def s_trust(d, t, T):
    chrome(d, None)
    items = [("A score = similarity", 500, TXT, 54, 0.2), ("to measured technique.", 575, TXT, 54, 0.4),
             ("Not intelligence.", 720, MUT, 60, 2.6), ("Not confidence.", 805, MUT, 60, 3.3),
             ("Not identity.", 890, MUT, 60, 4.0),
             ("Missing data is shown,", 1040, LAV, 56, T - 3.0), ("never invented.", 1115, LAV, 56, T - 2.4)]
    for s, y, c, size, st in items:
        a = prog(t, st, 0.5)
        d.text((W / 2, y + 20 * (1 - a)), s, font=F(size, "bold"), fill=fade(c, a), anchor="mm")


SCRIPT = [
    [("Good", None), ("evening.", "fall"), ("|", "pause")],
    [("Tonight,", "loud"), ("the", None), ("city", None), ("council", None), ("voted", "enun"), ("|", "pause")],
    [("to", None), ("rebuild", "loud"), ("the", None), ("harbour", None), ("bridge.", "fall")],
    [("But", "rise"), ("will", None), ("it", None), ("be", None), ("ready", "enun"), ("in", None), ("time?", "rise")],
    [("Residents", None), ("are", None), ("hopeful,", "soft"), ("|", "pause")],
    [("and", None), ("work", "loud"), ("starts", None), ("Monday.", "fall")],
    [("Officials", None), ("expect", None), ("delays", "enun"), ("|", "pause")],
    [("but", "rise"), ("no", None), ("closures.", "fall")],
    [("Back", None), ("to", None), ("you.", "fall")],
]
CUE_COL = {"loud": WARN, "soft": BLUE, "rise": GOOD, "fall": (255, 140, 170), "enun": LAV, "pause": MUT}


def _arrow(d, x, y, up, col):
    if up:
        d.line((x, y + 14, x + 22, y - 10), fill=col, width=5)
        d.polygon([(x + 26, y - 16), (x + 10, y - 12), (x + 24, y + 2)], fill=col)
    else:
        d.line((x, y - 14, x + 22, y + 10), fill=col, width=5)
        d.polygon([(x + 26, y + 16), (x + 10, y + 12), (x + 24, y - 2)], fill=col)


def s_anchor(d, t, T):
    chrome(d, None)
    d.text((W / 2, 200), "COMING NEXT", font=F(28, "demi"), fill=WARN, anchor="mm")
    d.text((W / 2, 262), "Anchor Mode", font=F(76, "heavy"), fill=LAV, anchor="mm")
    card(d, (60, 330, 1020, 1060), fill=(10, 9, 16), r=30, outline=LINE)
    cur = clamp(t / (T - 0.5)) * 5.0
    li = int(cur)
    f = F(52, "bold")
    for i, line in enumerate(SCRIPT):
        y = 560 + (i - cur) * 110
        if not (380 < y < 920):
            continue
        dist = abs(i - li)
        a = 1.0 if dist == 0 else (0.45 if dist == 1 else 0.2)
        if i == li:
            d.rounded_rectangle((80, y - 50, 1000, y + 50), 18, fill=SURF)
        x = 110
        for word, cue in line:
            if cue == "pause":
                d.rectangle((x + 4, y - 26, x + 10, y + 26), fill=fade(MUT, a))
                d.rectangle((x + 20, y - 26, x + 26, y + 26), fill=fade(MUT, a))
                x += 50
                continue
            ff = F(58, "heavy") if cue == "loud" else (F(44, "med") if cue == "soft" else f)
            col = CUE_COL.get(cue, TXT) if cue in ("loud", "soft", "enun") else TXT
            d.text((x, y), word, font=ff, fill=fade(col, a), anchor="lm")
            wd = tw(word, ff)
            if cue == "enun":
                for dx in range(0, int(wd), 14):
                    d.ellipse((x + dx, y + 34, x + dx + 6, y + 40), fill=fade(LAV, a))
            if cue in ("rise", "fall"):
                _arrow(d, x + wd + 8, y, cue == "rise", fade(CUE_COL[cue], a))
                wd += 36
            x += wd + 20
    # live meter
    lvl = 0.55 + 0.25 * math.sin(t * 4) + 0.1 * math.sin(t * 11)
    d.rounded_rectangle((70, 1000, 1010, 1040), 14, fill=SURF2)
    d.rounded_rectangle((70 + 940 * 0.45, 1000, 70 + 940 * 0.75, 1040), 14, fill=mix(SURF2, GOOD, 0.35))
    d.ellipse((70 + 940 * lvl - 16, 1004, 70 + 940 * lvl + 16, 1036), fill=TXT)
    d.text((76, 980), "LIVE VOLUME vs TARGET BAND", font=F(20, "demi"), fill=MUT, anchor="ls")
    legend = [("louder", WARN), ("softer", BLUE), ("rise", GOOD), ("fall", CUE_COL["fall"]), ("enunciate", LAV), ("|| pause", MUT)]
    x = 70
    for name, c in legend:
        d.ellipse((x, 1092, x + 22, 1114), fill=c)
        d.text((x + 30, 1103), name, font=F(26, "med"), fill=MUT, anchor="lm")
        x += 46 + tw(name, F(26, "med")) + 10


def s_cta(d, t, T):
    chrome(d, None)
    p = prog(t, 0.1, 0.6)
    d.text((W / 2, 640 + 30 * (1 - p)), "Articulate", font=F(140, "heavy"), fill=fade(LAV, p), anchor="mm")
    d.text((W / 2, 770), "Speak like the people", font=F(56, "demi"), fill=fade(TXT, prog(t, 0.6)), anchor="mm")
    d.text((W / 2, 845), "who inspire you.", font=F(56, "demi"), fill=fade(TXT, prog(t, 0.8)), anchor="mm")
    a = prog(t, 2.0)
    d.rounded_rectangle((260, 960, 820, 1060), 50, fill=fade(ACC, a))
    d.text((W / 2, 1010), "Follow the build", font=F(42, "bold"), fill=fade(TXT, a), anchor="mm")


def s_audience(d, t, T):
    chrome(d, None)
    d.text((W / 2, 330), "Built for", font=F(46, "med"), fill=MUT, anchor="mm")
    who = [("Interview candidates", "answers that land"), ("Founders", "pitches with energy"),
           ("Students & researchers", "talks people follow"), ("Presenters", "less um, more impact")]
    for i, (a_, b_) in enumerate(who):
        y = 420 + i * 175
        a = prog(t, 0.6 + i * 0.9)
        off = 60 * (1 - a)
        card(d, (110 + off, y, 970 + off, y + 145), fill=fade(SURF, a), r=28, outline=fade(LINE, a))
        d.text((150 + off, y + 52), a_, font=F(44, "bold"), fill=fade(TXT, a), anchor="lm")
        d.text((150 + off, y + 104), b_, font=F(32, "med"), fill=fade(LAV, a), anchor="lm")


def s_formula(d, t, T):
    chrome(d, "Analysis")
    d.text((70, 360), "How the score works", font=F(48, "bold"), fill=TXT, anchor="lm")
    a = prog(t, 0.3)
    card(d, (70, 420, 1010, 600), fill=fade(SURF, a), r=26)
    d.text((W / 2, 490), "similarity = 100 · e^-(gap / tolerance)²", font=F(44, "demi"), fill=fade(LAV, a), anchor="mm")
    d.text((W / 2, 555), "per dimension, then a weighted mean", font=F(30, "med"), fill=fade(MUT, a), anchor="mm")
    pts = [("Fillers are one-sided:", "cleaner than the reference is never penalised", 2.0),
           ("Missing dimension?", "re-weighted, never scored 0 or 100", 3.6),
           ("Coverage below 60%?", "no overall score at all", 5.2),
           ("Every number", "links back to a real timestamp", 6.8)]
    for i, (h, b_, st) in enumerate(pts):
        y = 650 + i * 130
        a = prog(t, st)
        d.ellipse((90, y + 14, 118, y + 42), fill=fade(GOOD, a))
        d.text((140, y + 28), h, font=F(36, "demi"), fill=fade(TXT, a), anchor="lm")
        d.text((140, y + 76), b_, font=F(30, "med"), fill=fade(MUT, a), anchor="lm")


def s_privacy(d, t, T):
    chrome(d, None)
    d.text((W / 2, 380), "Your voice stays yours", font=F(62, "heavy"), fill=LAV, anchor="mm")
    pts = [("Analysis only starts when you press Analyze", 0.8),
           ("Raw audio & transcripts not stored by default", 2.2),
           ("History is private to your session", 3.6),
           ("Reference clips: consented or licensed only", 5.0)]
    for i, (s_, st) in enumerate(pts):
        y = 500 + i * 150
        a = prog(t, st)
        card(d, (90, y, 990, y + 120), fill=fade(SURF, a), r=24)
        check(d, 150, y + 60, 34, fade(GOOD, a))
        for j, line in enumerate(wrap(s_, F(34, "demi"), 760)):
            d.text((200, y + 60 + (j - (len(wrap(s_, F(34, "demi"), 760)) - 1) / 2) * 44), line,
                   font=F(34, "demi"), fill=fade(TXT, a), anchor="lm")


SCENES = [
    ("hook", s_hook, "I recorded a one minute interview answer, and compared it to a speaker I admire. Here's what I learned."),
    ("intro", s_intro, "This is Articulate. It measures how you speak. Pace, pauses, pitch, volume and fillers. Then it compares you to a reference speaker. No voice cloning. Just technique you can practise."),
    ("audience", s_audience, "It's built for interview candidates, founders, students and researchers, and anyone who presents. Basically, anyone who wants fewer ums and more impact."),
    ("practice", s_practice, "First, name your reference speaker and upload their clip. It's saved for every retry. Then record yourself, right in the browser, and hit analyze."),
    ("pipeline", s_pipeline, "Both recordings go through the exact same pipeline. Transcription with word level timestamps, pitch and loudness tracking, alignment, then metrics."),
    ("score", s_score, f"You get a delivery similarity score. Mine was {S1}. Plus coverage, so you know exactly which measurements it's built on."),
    ("dims", s_dims, "Here's the breakdown. My pace was in range. But I paused far less than my reference, my pitch was flatter, and I used way more fillers."),
    ("formula", s_formula, "And the score is explainable. Each dimension compares the gap to a tolerance. Fillers are one sided, so being cleaner than your reference never costs you. Missing data gets re-weighted, not faked. If coverage is too low, you get no score at all. And every number links back to a real moment."),
    ("fixes", s_fixes, "Then, up to three fixes, each backed by evidence. Replace the um with silence. Slow down the middle. Hold your energy to the end of each sentence."),
    ("timeline", s_timeline, "The timeline shows exactly where it happened. Tap a filler, and the recording jumps right to that moment."),
    ("charts", s_charts, "Pitch, loudness and pace share one time axis. See this flat stretch? That's where I went monotone."),
    ("retry", s_retry, "So I tried again, against the same reference."),
    ("progress", s_progress, f"Attempt two scored {S2}. The progress view only compares real attempts. Fewer fillers, more pauses, more vocal variety."),
    ("privacy", s_privacy, "And your voice stays yours. Nothing is analyzed until you press the button. Raw audio and transcripts aren't stored by default. And reference clips must be consented or licensed."),
    ("trust", s_trust, "A score here means similarity to measured technique. Not intelligence. Not confidence. Not identity. And missing data is shown, never invented."),
    ("anchor", s_anchor, "Coming next, Anchor Mode. A teleprompter that cues volume, tone and enunciation, live, while you read."),
    ("cta", s_cta, "Articulate. Speak like the people who inspire you. Follow the build."),
]


# ---------------------------------------------------------------- audio + captions
def synth(name: str, text: str) -> np.ndarray:
    vo = BUILD / "vo"
    vo.mkdir(parents=True, exist_ok=True)
    aiff, wav = vo / f"{name}.aiff", vo / f"{name}.wav"
    subprocess.run(["say", "-v", VOICE, "-r", str(RATE), "-o", str(aiff), text], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(aiff), "-ac", "1", "-ar", str(SR),
                    "-sample_fmt", "s16", str(wav)], check=True)
    with wave.open(str(wav)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)


def chunks(text: str, maxw: int = 6):
    out = []
    for sent in re.split(r"(?<=[.,?!])\s+", text):
        words = sent.split()
        for i in range(0, len(words), maxw):
            out.append(" ".join(words[i:i + maxw]))
    return [c for c in out if c]


def caption(d, text):
    f = F(50, "bold")
    lines = wrap(text, f, 820)
    h = 70 * len(lines) + 30
    y0 = 1330
    wd = max(tw(l, f) for l in lines) + 60
    d.rounded_rectangle(((W - wd) / 2, y0, (W + wd) / 2, y0 + h), 24, fill=(8, 7, 12))
    for i, l in enumerate(lines):
        d.text((W / 2, y0 + 50 + 70 * i), l, font=f, fill=TXT, anchor="mm")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stills", action="store_true", help="write one PNG per scene and exit")
    args = ap.parse_args()
    fps = 12 if args.preview else 30
    BUILD.mkdir(exist_ok=True)

    timeline, audio = [], []
    for name, fn, text in SCENES:
        pcm = synth(name, text)
        vdur = len(pcm) / SR
        T = LEAD + vdur + TAIL
        caps, cs = [], chunks(text)
        total_chars = sum(len(c) for c in cs)
        cur = LEAD
        for c in cs:
            dt = vdur * len(c) / total_chars
            caps.append((cur, cur + dt, c))
            cur += dt
        timeline.append((name, fn, T, caps))
        audio += [np.zeros(int(LEAD * SR), np.int16), pcm, np.zeros(int(TAIL * SR), np.int16)]
    total_s = sum(x[2] for x in timeline)
    print(f"scenes={len(timeline)} duration={total_s:.1f}s  scores: attempt1={S1} attempt2={S2}")

    bg = make_bg()
    if args.stills:
        for name, fn, T, caps in timeline:
            img = bg.copy()
            d = ImageDraw.Draw(img)
            fn(d, T * 0.8, T)
            caption(d, caps[len(caps) // 2][2])
            img.save(BUILD / f"still_{name}.png")
        return

    wav_path = BUILD / "voiceover.wav"
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes(np.concatenate(audio).tobytes())

    out = BUILD / ("articulate_concept_demo_preview.mp4" if args.preview else "articulate_concept_demo.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", str(wav_path),
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
                           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out)],
                          stdin=subprocess.PIPE)
    for name, fn, T, caps in timeline:
        for k in range(int(round(T * fps))):
            t = k / fps
            img = bg.copy()
            d = ImageDraw.Draw(img)
            fn(d, t, T)
            for s, e, c in caps:
                if s <= t < e:
                    caption(d, c)
            ff.stdin.write(img.tobytes())
    ff.stdin.close()
    ff.wait()
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
