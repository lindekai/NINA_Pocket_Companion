#!/usr/bin/env python3
"""
Six Instagram story slides (1080 x 1920) for the N.I.N.A. Pocket Companion,
built with the same helpers as make_reel.py.

Usage:
  python3 tools/promo/make_story.py   # writes tools/promo/out/story/story_1-6.jpg

Slides 5 and 6 leave room at the bottom for a link sticker and a poll sticker.

Copyright (c) 2026 Kai Linde - MIT License, see LICENSE.
"""
from PIL import Image

import make_reel as R

rm, VW, VH = R.rm, R.VW, R.VH
CYAN, WHITE, SOFT = R.CYAN, R.WHITE, R.SOFT
OUT = R.OUT / "story"
OUT.mkdir(exist_ok=True)


def base(seed_t):
    return R.sky(seed_t)


def head(fr, kicker, title, sub_de=None, y=330):
    if kicker:
        R.text(fr, (VW // 2, y - 80), kicker, 38, CYAN)
    lines = title.split("\n")
    for i, ln in enumerate(lines):
        R.text(fr, (VW // 2, y + i * 92), ln, 82, WHITE)
    yy = y + len(lines) * 92
    if sub_de:
        R.text(fr, (VW // 2, yy + 5), sub_de, 36, SOFT, bold=False)
    return yy


def screen_tile(img, scale):
    s = img.resize((rm.W * scale // 10, rm.H * scale // 10), Image.NEAREST)
    return R.card(s, 0, 0, 18)


def label(fr, x, y, s, size=34, col=SOFT, bold=True):
    R.text(fr, (x, y), s, size, col, bold=bold)


def s1():
    fr = base(0)
    head(fr, "NEW PROJECT", "N.I.N.A.\nPocket Companion", "Neues Projekt", y=330)
    P = R.PHOTO
    w, h = P.width / 1.45, P.height / 1.45
    x0, y0 = (P.width - w) / 2, (P.height - h) / 2 + 0.02 * P.height
    img = P.resize((660, 880), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h))
    R.place(fr, R.card(img, 0, 0), VW // 2, 1120)
    R.pill(fr, VW // 2, 1640, "New reel is up", size=40)
    return fr


def s2():
    fr = base(3)
    head(fr, None, "Everything\nat a glance", "Alles auf einen Blick", y=300)
    for i, (k, lab) in enumerate((("session", "Session"), ("guiding", "Guiding"), ("altitude", "Altitude"))):
        x = VW // 2 + (i - 1) * 320
        R.place(fr, screen_tile(R.SCREENS[k], 21), x, 840)
        label(fr, x, 1165, lab)
    for j, ln in enumerate(("Finds N.I.N.A. on your network by itself",
                            "Read-only: can't touch your sequence",
                            "Battery · display timeout · deep sleep")):
        R.text(fr, (VW // 2, 1290 + j * 72), ln, 40, WHITE if j == 0 else SOFT, bold=j == 0)
    return fr


def s3():
    fr = R.sky(6, tint=0.45)
    head(fr, None, "Red night mode", "Nachtmodus: beide Tasten drücken", y=320)
    for i, (k, lab, col) in enumerate((("altitude", "DAY", CYAN), ("altitude_n", "NIGHT", (255, 90, 80)))):
        x = VW // 2 + (i * 2 - 1) * 230
        R.place(fr, screen_tile(R.SCREENS[k], 30), x, 900)
        label(fr, x, 1300, lab, 40, col)
    R.text(fr, (VW // 2, 1420), "Press both keys –", 44, WHITE)
    R.text(fr, (VW // 2, 1480), "your eyes stay dark-adapted", 44, WHITE)
    return fr


def s4():
    fr = base(9)
    head(fr, None, "Snap-fit case,\nno screws", "Gehäuse zum Drucken, ohne Schrauben", y=300)
    fr.alpha_composite(R.exploded(1.0, -55), (40, 470))
    R.text(fr, (VW // 2, 1480), "STL files + parametric script included", 38, SOFT, bold=False)
    R.text(fr, (VW // 2, 1535), "PETG / PLA · no supports", 38, SOFT, bold=False)
    return fr


def s5():
    fr = base(12)
    head(fr, "FREE & OPEN SOURCE", "Build your own", "Nachbauen erlaubt – MIT-Lizenz", y=330)
    R.place(fr, R.DEV["system"], VW // 2, 900, 0.5)
    for j, ln in enumerate(("Firmware · case · docs", "in English and German")):
        R.text(fr, (VW // 2, 1240 + j * 60), ln, 44, WHITE)
    # free space for the link sticker (y ~1380-1550)
    return fr


def s6():
    fr = base(15)
    head(fr, None, "Would you put one\non your rig?", "Würdest du so einen nutzen?", y=330)
    R.place(fr, R.DEV["session"], VW // 2, 960, 0.5)
    # free space for the poll sticker (y ~1330-1590)
    return fr


def main():
    for i, fn in enumerate((s1, s2, s3, s4, s5, s6), 1):
        fn().convert("RGB").save(OUT / f"story_{i}.jpg", quality=92)
        print("story", i)
    ims = [Image.open(OUT / f"story_{i}.jpg").resize((360, 640)) for i in range(1, 7)]
    sheet = Image.new("RGB", (360 * 6, 640))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * 360, 0))
    sheet.save(R.OUT / "story_sheet.jpg")


if __name__ == "__main__":
    main()
