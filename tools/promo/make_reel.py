#!/usr/bin/env python3
"""
Instagram reel (1080 x 1920, 30 fps, no audio) for the N.I.N.A. Pocket Companion.

Everything is drawn from the project itself: the screens come from
render_mockups.py, the case animation and drawing from render_case.py (STL
files), the photo from docs/images/photos/.

Usage:
  python3 tools/promo/make_reel.py                  # writes tools/promo/out/reel.mp4
  python3 tools/promo/make_reel.py stills 1.5 12.9  # single frames for checking

Requires numpy, Pillow and ffmpeg, plus the Adafruit GFX font like
render_mockups.py. NINA_PHOTO=/path/to/photo.jpg uses a different (e.g.
full-resolution) photo; it should be portrait 3:4.

Copyright (c) 2026 Kai Linde - MIT License, see LICENSE.
"""
import os
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO / "tools"))
import render_mockups as rm  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)
VW, VH, FPS = 1080, 1920, 30
CYAN = (92, 225, 255)
WHITE = (245, 247, 252)
SOFT = (190, 200, 220)

rm.LANG = "en"
GLYPHS = rm.load_font("~/Documents/Arduino/libraries/Adafruit_GFX_Library/glcdfont.c")
NOW = rm.demo_time()


# ---------- helpers ----------
def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def clamp01(x):
    return max(0.0, min(1.0, x))


def screen(draw, night=False):
    s = rm.Screen(GLYPHS)
    s.night = night
    draw(rm.Pages(s))
    return s.img


def home_status(text, color):
    def d(p):
        p.home()
        p.text(6, 195, text.ljust(21), color)
    return d


SCALE = 4
DEV_BASE = rm.with_shadow(rm.device(Image.new("RGB", (rm.W, rm.H)), SCALE))
GLASS, SIDE, TOP = 22 * SCALE // 3, 26 * SCALE // 3, 30 * SCALE // 3
PAD = 28 * 3
SX, SY = PAD + SIDE + GLASS, PAD + TOP + GLASS
SW, SH = rm.W * SCALE, rm.H * SCALE


def device_with(scr_img):
    dev = DEV_BASE.copy()
    dev.paste(scr_img.resize((SW, SH), Image.NEAREST), (SX, SY))
    sheen = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    ImageDraw.Draw(sheen).polygon([(0, 0), (SW * 0.6, 0), (0, SH * 0.4)], fill=(255, 255, 255, 12))
    dev.alpha_composite(sheen, (SX, SY))
    return dev


def place(frame, dev, cx, cy, scale=1.0, alpha=1.0):
    if scale != 1.0:
        dev = dev.resize((int(dev.width * scale), int(dev.height * scale)), Image.BILINEAR)
    if alpha < 1.0:
        a = dev.getchannel("A").point(lambda v: int(v * alpha))
        dev = dev.copy()
        dev.putalpha(a)
    frame.alpha_composite(dev, (int(cx - dev.width / 2), int(cy - dev.height / 2)))


def text(frame, xy, s, size, fill, bold=True, alpha=1.0, dy=0, anchor="mm"):
    if alpha <= 0:
        return
    layer = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = rm.font(size, bold)
    x, y = xy[0], xy[1] + dy
    shadow = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((x, y + 4), s, font=f, fill=(0, 0, 0, int(170 * alpha)), anchor=anchor)
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    frame.alpha_composite(shadow)
    d.text((x, y), s, font=f, fill=fill + (int(255 * alpha),), anchor=anchor)
    frame.alpha_composite(layer)


def reveal(t, start, dur=0.45):
    """(alpha, y-offset) for a text line appearing at `start`."""
    k = ease((t - start) / dur)
    return k, int((1 - k) * 40)


def pill(frame, cx, cy, s, alpha=1.0, size=40):
    if alpha <= 0:
        return
    f = rm.font(size, True)
    d0 = ImageDraw.Draw(frame)
    tw = d0.textlength(s, font=f)
    layer = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = tw + 64, size + 34
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), h / 2,
                        fill=(92, 225, 255, int(40 * alpha)), outline=CYAN + (int(220 * alpha),), width=3)
    d.text((cx, cy), s, font=f, fill=(225, 242, 255, int(255 * alpha)), anchor="mm")
    frame.alpha_composite(layer)


# ---------- backgrounds ----------
SKY = rm.night_sky((VW, VH + 400), seed=11)


def sky(t, tint=0.0):
    y = int(400 - t * 14) % 400
    bg = SKY.crop((0, y, VW, y + VH)).copy()
    if tint > 0:
        red = Image.new("RGBA", bg.size, (60, 0, 4, 255))
        bg = Image.blend(bg, red, 0.55 * tint)
    return bg


PHOTO = Image.open(os.environ.get("NINA_PHOTO") or REPO / "docs/images/photos/companion-gehaeuse.jpg").convert("RGB")
CW, CH = 840, 1120  # portrait card, same 3:4 aspect as the photo


def card(img, cx, cy, radius=36):
    img = img.convert("RGBA")
    img.putalpha(rm.rounded_mask(img.size, radius))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius,
                                          outline=(92, 225, 255, 90), width=3)
    return rm.with_shadow(img)


def photo(t, dur, z0, z1, cy_shift=0.0, sky_t=0.0):
    """The real photo as a rounded card with a slow zoom, on the night sky."""
    fr = sky(sky_t + t)
    k = clamp01(t / dur)
    z = z0 + (z1 - z0) * k
    w, h = PHOTO.width / z, PHOTO.height / z
    x0 = (PHOTO.width - w) / 2
    y0 = (PHOTO.height - h) / 2 + cy_shift * PHOTO.height
    y0 = max(0, min(PHOTO.height - h, y0))
    img = PHOTO.resize((CW, CH), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h))
    place(fr, card(img, 0, 0), VW // 2, 1120)
    return fr


# ---------- CAD (from the STL files) ----------
import render_case as cad  # noqa: E402

DRAWING = card(cad.drawing("en").convert("RGB").resize((1000, 667), Image.LANCZOS), 0, 0, 24)
CAD_PARTS = [cad.parts[k] for k in cad.EXPLODE]


def exploded(k, az):
    for name, p in cad.parts.items():
        p.offset = np.array([0, 0, cad.EXPLODE.get(name, 0) * k])
    img = cad.render(CAD_PARTS, az, 24, (1000, 1000), 10.0, cad.CENTER + np.array([0, 0, 21 * k - 2]))
    for p in cad.parts.values():
        p.offset = np.zeros(3)
    return img


# ---------- pre-rendered screens ----------
P = rm.Pages
SCREENS = {
    "home": screen(P.home),
    "system": screen(P.system),
    "session": screen(P.session),
    "camera": screen(P.camera),
    "guiding": screen(P.guiding),
    "altitude": screen(lambda p: p.altitude(NOW)),
    "altitude_n": screen(lambda p: p.altitude(NOW), night=True),
}
DEV = {k: device_with(v) for k, v in SCREENS.items()}
SCAN = {}
for pct in range(0, 101, 4):
    SCAN[pct] = device_with(screen(home_status(f"FINDING N.I.N.A. {pct}%", rm.YELLOW)))
DEV_CX, DEV_CY, DEV_S = VW // 2, 1080, 0.86


def slide_device(a, b, k):
    """Device showing screen a sliding out to the left and b sliding in."""
    sa, sb = SCREENS[a], SCREENS[b]
    off = int(rm.W * ease(k))
    mix = Image.new("RGB", (rm.W, rm.H))
    mix.paste(sa, (-off, 0))
    mix.paste(sb, (rm.W - off, 0))
    return device_with(mix)


# ---------- scenes (local time t) ----------
def s_hook(t):
    fr = photo(t, 3.2, 1.35, 1.5, 0.02)
    a, dy = reveal(t, -1)
    text(fr, (VW // 2, 270), "ASTROPHOTOGRAPHERS:", 40, CYAN, alpha=a, dy=dy)
    a, dy = reveal(t, -1)
    text(fr, (VW // 2, 360), "Stop walking back", 84, WHITE, alpha=a, dy=dy)
    a, dy = reveal(t, -1)
    text(fr, (VW // 2, 455), "to your PC.", 84, WHITE, alpha=a, dy=dy)
    return fr


def s_pocket(t):
    fr = sky(t)
    k = ease(t / 0.9)
    place(fr, DEV["home"], DEV_CX, DEV_CY + (1 - k) * 900, DEV_S * (0.9 + 0.1 * k))
    a, dy = reveal(t, 0.25)
    text(fr, (VW // 2, 300), "Your N.I.N.A. session", 76, WHITE, alpha=a, dy=dy)
    a, dy = reveal(t, 0.45)
    text(fr, (VW // 2, 395), "in your pocket.", 76, CYAN, alpha=a, dy=dy)
    return fr


PAGES = [("system", "System status"), ("session", "Session"), ("camera", "Camera & cooling"),
         ("guiding", "Guiding RMS"), ("altitude", "Altitude curve")]
PAGE_DUR, SLIDE = 1.15, 0.28


def s_pages(t):
    fr = sky(t + 3)
    i = min(int(t // PAGE_DUR), len(PAGES) - 1)
    lt = t - i * PAGE_DUR
    if i > 0 and lt < SLIDE:
        dev = slide_device(PAGES[i - 1][0], PAGES[i][0], lt / SLIDE)
    elif i == 0 and lt < SLIDE:
        dev = slide_device("home", PAGES[0][0], lt / SLIDE)
    else:
        dev = DEV[PAGES[i][0]]
    bob = math.sin(t * 2.0) * 8
    place(fr, dev, DEV_CX, DEV_CY + bob, DEV_S)
    text(fr, (VW // 2, 300), "Everything at a glance", 72, WHITE)
    text(fr, (VW // 2, 390), "read-only, live from N.I.N.A.", 46, SOFT, bold=False)
    pa = ease(lt / 0.3)
    pill(fr, VW // 2, 1640, PAGES[i][1], alpha=pa)
    return fr


def s_scan(t):
    fr = sky(t + 9)
    pct = min(100, int(t / 1.5 * 100))
    if t < 1.6:
        dev = SCAN[min(100, pct // 4 * 4)]
    else:
        dev = DEV["home"]
    place(fr, dev, DEV_CX, DEV_CY, DEV_S)
    a, dy = reveal(t, 0.1)
    text(fr, (VW // 2, 300), "Finds your N.I.N.A. PC", 72, WHITE, alpha=a, dy=dy)
    a, dy = reveal(t, 0.3)
    text(fr, (VW // 2, 390), "on the network by itself", 72, CYAN, alpha=a, dy=dy)
    if t >= 1.6:
        pill(fr, VW // 2, 1640, "Connected", alpha=ease((t - 1.6) / 0.3))
    return fr


def s_night(t):
    k = ease((t - 0.9) / 0.6)
    fr = sky(t + 12, tint=k)
    day, night = DEV["altitude"], DEV["altitude_n"]
    dev = Image.blend(day, night, k) if 0 < k < 1 else (night if k >= 1 else day)
    place(fr, dev, DEV_CX, DEV_CY, DEV_S)
    a, dy = reveal(t, 0.1)
    text(fr, (VW // 2, 300), "Red night mode", 80, WHITE, alpha=a, dy=dy)
    red = tuple(int(CYAN[i] + ((255, 90, 80)[i] - CYAN[i]) * k) for i in range(3))
    a, dy = reveal(t, 0.3)
    text(fr, (VW // 2, 395), "keeps your eyes dark-adapted", 56, red, alpha=a, dy=dy)
    pill(fr, VW // 2, 1640, "Press both keys", alpha=ease((t - 0.6) / 0.3))
    return fr


CASE_A, CASE_B, CASE_DUR = 1.6, 3.9, 6.2
CASE_TEXT = [("Designed in CAD", "parametric · open source"),
             ("Snaps together", "no screws · LiPo inside"),
             ("3D-printed & ready", "ESP32 · battery · deep sleep")]


def case_phase(t, ph):
    if ph == 0:
        fr = sky(t + 15)
        place(fr, DRAWING, VW // 2, 1100, 1.0 + 0.04 * clamp01(t / CASE_A))
    elif ph == 1:
        fr = sky(t + 15)
        lt = t - CASE_A
        k = 1 - ease_io((lt - 0.7) / 1.4)
        fr.alpha_composite(exploded(k, -75 + 40 * clamp01(lt / (CASE_B - CASE_A))), (40, 600))
    else:
        fr = photo(t - CASE_B, CASE_DUR - CASE_B, 1.5, 1.32, 0.02, sky_t=15)
    title, sub = CASE_TEXT[ph]
    start = 0.1 if ph == 0 else (CASE_A if ph == 1 else CASE_B)
    a, dy = reveal(t, start + 0.05)
    text(fr, (VW // 2, 300), title, 80, WHITE, alpha=a, dy=dy)
    a, dy = reveal(t, start + 0.2)
    text(fr, (VW // 2, 395), sub, 52, CYAN, alpha=a, dy=dy)
    return fr


def ease_io(x):
    x = clamp01(x)
    return 0.5 - 0.5 * math.cos(math.pi * x)


def s_case(t):
    ph = 0 if t < CASE_A else (1 if t < CASE_B else 2)
    fr = case_phase(t, ph)
    edge = (0, CASE_A, CASE_B)[ph]
    if ph > 0 and t - edge < XF:
        fr = Image.blend(case_phase(edge - 0.001, ph - 1), fr, ease((t - edge) / XF))
    return fr


def s_outro(t):
    fr = sky(t + 18)
    place(fr, DEV["altitude"], DEV_CX, 1130 + math.sin(t * 1.6) * 6, 0.62, alpha=ease(t / 0.6))
    a, dy = reveal(t, 0.1)
    text(fr, (VW // 2, 290), "N.I.N.A.", 70, CYAN, alpha=a, dy=dy)
    a, dy = reveal(t, 0.25)
    text(fr, (VW // 2, 385), "Pocket Companion", 96, WHITE, alpha=a, dy=dy)
    a, dy = reveal(t, 0.5)
    text(fr, (VW // 2, 480), "Open source · free · EN / DE", 46, SOFT, bold=False, alpha=a, dy=dy)
    pill(fr, VW // 2, 1600, "Link in bio", alpha=ease((t - 0.9) / 0.4), size=48)
    text(fr, (VW // 2, 1700), "github.com/lindekai/NINA_Pocket_Companion", 34, SOFT, bold=False,
         alpha=ease((t - 1.1) / 0.4))
    return fr


SCENES = [(s_hook, 3.0), (s_pocket, 3.0), (s_pages, PAGE_DUR * len(PAGES)), (s_scan, 2.6),
          (s_night, 3.0), (s_case, CASE_DUR), (s_outro, 4.2)]
XF = 0.3  # crossfade


def frame_at(t):
    start = 0.0
    for i, (fn, dur) in enumerate(SCENES):
        if t < start + dur or i == len(SCENES) - 1:
            lt = t - start
            img = fn(lt)
            if i > 0 and lt < XF:
                prev, pdur = SCENES[i - 1]
                img = Image.blend(prev(pdur + lt), img, ease(lt / XF))
            return img
        start += dur


def main():
    total = sum(d for _, d in SCENES)
    n = int(total * FPS)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for t in map(float, sys.argv[2:]):
            frame_at(t).convert("RGB").save(OUT / f"still_{t:05.2f}.jpg", quality=88)
        return
    out = OUT / "reel.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{VW}x{VH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                           "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                           str(out)], stdin=subprocess.PIPE)
    for i in range(n):
        ff.stdin.write(frame_at(i / FPS).convert("RGB").tobytes())
        if i % 60 == 0:
            print(f"{i}/{n}", flush=True)
    ff.stdin.close()
    ff.wait()
    print("done", out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
