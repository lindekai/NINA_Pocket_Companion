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
from functools import cache, lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO / "tools"))
import render_mockups as rm  # noqa: E402
import render_case as cad  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)
VW, VH, FPS = 1080, 1920, 30
CYAN = (92, 225, 255)
WHITE = (245, 247, 252)
SOFT = (190, 200, 220)
NIGHT_RED = (255, 90, 80)

rm.LANG = "en"
NOW = rm.demo_time()


# ---------- helpers ----------
def clamp01(x):
    return max(0.0, min(1.0, x))


def ease(x):
    return 1 - (1 - clamp01(x)) ** 3


def screen(draw, night=False):
    s = rm.Screen(cad._glyphs)
    s.night = night
    draw(rm.Pages(s))
    return s.img


def home_status(text, color):
    def d(p):
        p.home()
        p.text(6, 195, text.ljust(21), color)
    return d


SCALE = 4
_DEV_RAW = rm.device(Image.new("RGB", (rm.W, rm.H)), SCALE)
DEV_BASE = rm.with_shadow(_DEV_RAW)
SX, SY = (v + rm.shadow_pad() for v in rm.device_screen_origin(SCALE))
SW, SH = rm.W * SCALE, rm.H * SCALE
SHEEN = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
ImageDraw.Draw(SHEEN).polygon([(0, 0), (SW * 0.6, 0), (0, SH * 0.4)], fill=(255, 255, 255, 12))


def device_with(scr_img):
    dev = DEV_BASE.copy()
    dev.paste(scr_img.resize((SW, SH), Image.NEAREST), (SX, SY))
    dev.alpha_composite(SHEEN, (SX, SY))
    return dev


def place(frame, dev, cx, cy, scale=1.0, alpha=1.0):
    if scale != 1.0:
        dev = dev.resize((int(dev.width * scale), int(dev.height * scale)), Image.BILINEAR)
    if alpha < 1.0:
        a = dev.getchannel("A").point(lambda v: int(v * alpha))
        dev = dev.copy()
        dev.putalpha(a)
    frame.alpha_composite(dev, (int(cx - dev.width / 2), int(cy - dev.height / 2)))


def composite_clipped(frame, layer, x, y):
    """alpha_composite that tolerates a layer hanging over the frame edge."""
    cx, cy = max(0, -x), max(0, -y)
    frame.alpha_composite(layer, (x + cx, y + cy), (cx, cy))


TEXT_PAD = 40  # > reach of the GaussianBlur(8) shadow


@lru_cache(maxsize=256)
def text_sprites(s, size, fill, bold, alpha, anchor):
    """Shadow and text layers just big enough for the line, plus their offset from the anchor point."""
    f = rm.font(size, bold)
    l, t, r, b = f.getbbox(s, anchor=anchor)
    ox, oy = l - TEXT_PAD, t - TEXT_PAD
    box = (r - l + 2 * TEXT_PAD, b - t + 2 * TEXT_PAD + 4)
    shadow = Image.new("RGBA", box, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((-ox, -oy + 4), s, font=f, fill=(0, 0, 0, int(170 * alpha)), anchor=anchor)
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    layer = Image.new("RGBA", box, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((-ox, -oy), s, font=f, fill=fill + (int(255 * alpha),), anchor=anchor)
    return shadow, layer, ox, oy


def text(frame, xy, s, size, fill, bold=True, alpha=1.0, dy=0, anchor="mm"):
    if alpha <= 0:
        return
    shadow, layer, ox, oy = text_sprites(s, size, fill, bold, alpha, anchor)
    x, y = xy[0] + ox, xy[1] + dy + oy
    composite_clipped(frame, shadow, x, y)
    composite_clipped(frame, layer, x, y)


def reveal(t, start, dur=0.45):
    """(alpha, y-offset) for a text line appearing at `start`."""
    k = ease((t - start) / dur)
    return k, int((1 - k) * 40)


def pill(frame, cx, cy, s, alpha=1.0, size=40):
    if alpha <= 0:
        return
    f = rm.font(size, True)
    w, h = f.getlength(s) + 64, size + 34
    layer = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), h / 2,
                        fill=CYAN + (int(40 * alpha),), outline=CYAN + (int(220 * alpha),), width=3)
    d.text((cx, cy), s, font=f, fill=(225, 242, 255, int(255 * alpha)), anchor="mm")
    frame.alpha_composite(layer)


# ---------- backgrounds ----------
SKY = rm.night_sky((VW, VH + 400), seed=11)
RED = Image.new("RGBA", (VW, VH), (60, 0, 4, 255))


def sky(t, tint=0.0):
    y = int(400 - t * 14) % 400
    bg = SKY.crop((0, y, VW, y + VH))
    if tint > 0:
        bg = Image.blend(bg, RED, 0.55 * tint)
    return bg


PHOTO = Image.open(os.environ.get("NINA_PHOTO") or REPO / "docs/images/photos/companion-gehaeuse.jpg").convert("RGB")
CW, CH = 840, 1120  # portrait card, same 3:4 aspect as the photo


def card_outline(img, radius):
    ImageDraw.Draw(img).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius,
                                          outline=CYAN + (90,), width=3)


@cache
def card_frame(size, radius):
    """Rounded mask and the drop shadow of the outlined card; both only depend on size and radius."""
    mask = rm.rounded_mask(size, radius)
    shape = Image.new("RGBA", size, (0, 0, 0, 0))
    shape.putalpha(mask)
    card_outline(shape, radius)
    return mask, rm.drop_shadow(shape.getchannel("A"))


def card(img, radius=36):
    mask, shadow = card_frame(img.size, radius)
    img = img.convert("RGBA")
    img.putalpha(mask)
    card_outline(img, radius)
    out = shadow.copy()
    out.alpha_composite(img, (rm.shadow_pad(),) * 2)
    return out


def photo_crop(z, size=(CW, CH), cy_shift=0.02):
    """The photo zoomed in by z around its centre (shifted down by cy_shift of its height)."""
    w, h = PHOTO.width / z, PHOTO.height / z
    x0 = (PHOTO.width - w) / 2
    y0 = (PHOTO.height - h) / 2 + cy_shift * PHOTO.height
    y0 = max(0, min(PHOTO.height - h, y0))
    return PHOTO.resize(size, Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h))


def photo(t, dur, z0, z1, sky_t=0.0):
    """The real photo as a rounded card with a slow zoom, on the night sky."""
    fr = sky(sky_t + t)
    place(fr, card(photo_crop(z0 + (z1 - z0) * clamp01(t / dur))), VW // 2, 1120)
    return fr


# ---------- CAD (from the STL files) ----------
@cache
def drawing():
    return card(cad.drawing("en").convert("RGB").resize((1000, 667), Image.LANCZOS), 24)


@lru_cache(maxsize=4)
def exploded(k, az):
    return cad.exploded_view(k, az, (1000, 1000))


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
    fr = photo(t, 3.2, 1.35, 1.5)
    text(fr, (VW // 2, 270), "ASTROPHOTOGRAPHERS:", 40, CYAN)
    text(fr, (VW // 2, 360), "Stop walking back", 84, WHITE)
    text(fr, (VW // 2, 455), "to your PC.", 84, WHITE)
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
    if lt < SLIDE:
        dev = slide_device(PAGES[i - 1][0] if i else "home", PAGES[i][0], lt / SLIDE)
    else:
        dev = DEV[PAGES[i][0]]
    bob = math.sin(t * 2.0) * 8
    place(fr, dev, DEV_CX, DEV_CY + bob, DEV_S)
    text(fr, (VW // 2, 300), "Everything at a glance", 72, WHITE)
    text(fr, (VW // 2, 390), "read-only, live from N.I.N.A.", 46, SOFT, bold=False)
    pill(fr, VW // 2, 1640, PAGES[i][1], alpha=ease(lt / 0.3))
    return fr


SCAN_DUR, SCAN_DONE, SCAN_STEP = 1.5, 1.6, 4  # 0-100 % in SCAN_DUR s, "Connected" from SCAN_DONE s


@cache
def scan_dev(pct):
    return device_with(screen(home_status(f"FINDING N.I.N.A. {pct}%", rm.YELLOW)))


def s_scan(t):
    fr = sky(t + 9)
    if t < SCAN_DONE:
        pct = min(100, int(t / SCAN_DUR * 100))
        dev = scan_dev(pct // SCAN_STEP * SCAN_STEP)
    else:
        dev = DEV["home"]
    place(fr, dev, DEV_CX, DEV_CY, DEV_S)
    a, dy = reveal(t, 0.1)
    text(fr, (VW // 2, 300), "Finds your N.I.N.A. PC", 72, WHITE, alpha=a, dy=dy)
    a, dy = reveal(t, 0.3)
    text(fr, (VW // 2, 390), "on the network by itself", 72, CYAN, alpha=a, dy=dy)
    if t >= SCAN_DONE:
        pill(fr, VW // 2, 1640, "Connected", alpha=ease((t - SCAN_DONE) / 0.3))
    return fr


def s_night(t):
    k = ease((t - 0.9) / 0.6)
    fr = sky(t + 12, tint=k)
    day, night = DEV["altitude"], DEV["altitude_n"]
    dev = Image.blend(day, night, k) if 0 < k < 1 else (night if k >= 1 else day)
    place(fr, dev, DEV_CX, DEV_CY, DEV_S)
    a, dy = reveal(t, 0.1)
    text(fr, (VW // 2, 300), "Red night mode", 80, WHITE, alpha=a, dy=dy)
    red = tuple(int(CYAN[i] + (NIGHT_RED[i] - CYAN[i]) * k) for i in range(3))
    a, dy = reveal(t, 0.3)
    text(fr, (VW // 2, 395), "keeps your eyes dark-adapted", 56, red, alpha=a, dy=dy)
    pill(fr, VW // 2, 1640, "Press both keys", alpha=ease((t - 0.6) / 0.3))
    return fr


# The case part: drawing, exploded view, photo; frame_at crossfades between them.
CASE_DRAW, CASE_EXPL, CASE_PHOTO = 1.6, 2.3, 2.3


def case_title(fr, t, title, sub, start=0.0):
    a, dy = reveal(t, start + 0.05)
    text(fr, (VW // 2, 300), title, 80, WHITE, alpha=a, dy=dy)
    a, dy = reveal(t, start + 0.2)
    text(fr, (VW // 2, 395), sub, 52, CYAN, alpha=a, dy=dy)
    return fr


def s_case_drawing(t):
    fr = sky(t + 15)
    place(fr, drawing(), VW // 2, 1100, 1.0 + 0.04 * clamp01(t / CASE_DRAW))
    return case_title(fr, t, "Designed in CAD", "parametric · open source", 0.1)


def s_case_exploded(t):
    fr = sky(t + 15 + CASE_DRAW)
    k = 1 - cad.ease_io((t - 0.7) / 1.4)
    fr.alpha_composite(exploded(k, -75 + 40 * clamp01(t / CASE_EXPL)), (40, 600))
    return case_title(fr, t, "Snaps together", "no screws · LiPo inside")


def s_case_photo(t):
    fr = photo(t, CASE_PHOTO, 1.5, 1.32, sky_t=15)
    return case_title(fr, t, "3D-printed & ready", "ESP32 · battery · deep sleep")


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
          (s_night, 3.0), (s_case_drawing, CASE_DRAW), (s_case_exploded, CASE_EXPL),
          (s_case_photo, CASE_PHOTO), (s_outro, 4.2)]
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
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for t in map(float, sys.argv[2:]):
            frame_at(t).convert("RGB").save(OUT / f"still_{t:05.2f}.jpg", quality=88)
        return
    total = sum(d for _, d in SCENES)
    n = int(total * FPS)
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
