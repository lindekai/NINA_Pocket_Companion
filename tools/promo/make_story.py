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

rm, VW = R.rm, R.VW
CYAN, WHITE, SOFT = R.CYAN, R.WHITE, R.SOFT
OUT = R.OUT / "story"
OUT.mkdir(exist_ok=True)


def head(fr, kicker, title, sub_de=None, y=330):
    if kicker:
        R.text(fr, (VW // 2, y - 80), kicker, 38, CYAN)
    lines = title.split("\n")
    for i, ln in enumerate(lines):
        R.text(fr, (VW // 2, y + i * 92), ln, 82, WHITE)
    if sub_de:
        R.text(fr, (VW // 2, y + len(lines) * 92 + 5), sub_de, 36, SOFT, bold=False)


def screen_tile(img, scale):
    s = img.resize((rm.W * scale // 10, rm.H * scale // 10), Image.NEAREST)
    return R.card(s, 18)


def s1():
    fr = R.sky(0)
    head(fr, "NEW PROJECT", "N.I.N.A.\nPocket Companion", "Neues Projekt")
    R.place(fr, R.card(R.photo_crop(1.45, (660, 880))), VW // 2, 1120)
    R.pill(fr, VW // 2, 1640, "New reel is up")
    return fr


def s2():
    fr = R.sky(3)
    head(fr, None, "Everything\nat a glance", "Alles auf einen Blick", y=300)
    for i, (k, lab) in enumerate((("session", "Session"), ("guiding", "Guiding"), ("altitude", "Altitude"))):
        x = VW // 2 + (i - 1) * 320
        R.place(fr, screen_tile(R.SCREENS[k], 21), x, 840)
        R.text(fr, (x, 1165), lab, 34, SOFT)
    for j, ln in enumerate(("Finds N.I.N.A. on your network by itself",
                            "Read-only: can't touch your sequence",
                            "Battery · display timeout · deep sleep")):
        R.text(fr, (VW // 2, 1290 + j * 72), ln, 40, WHITE if j == 0 else SOFT, bold=j == 0)
    return fr


def s3():
    fr = R.sky(6, tint=0.45)
    head(fr, None, "Red night mode", "Nachtmodus: beide Tasten drücken", y=320)
    for i, (k, lab, col) in enumerate((("altitude", "DAY", CYAN), ("altitude_n", "NIGHT", R.NIGHT_RED))):
        x = VW // 2 + (i * 2 - 1) * 230
        R.place(fr, screen_tile(R.SCREENS[k], 30), x, 900)
        R.text(fr, (x, 1300), lab, 40, col)
    R.text(fr, (VW // 2, 1420), "Press both keys –", 44, WHITE)
    R.text(fr, (VW // 2, 1480), "your eyes stay dark-adapted", 44, WHITE)
    return fr


def s4():
    fr = R.sky(9)
    head(fr, None, "Snap-fit case,\nno screws", "Gehäuse zum Drucken, ohne Schrauben", y=300)
    fr.alpha_composite(R.exploded(1.0, -55), (40, 470))
    R.text(fr, (VW // 2, 1480), "STL files + parametric script included", 38, SOFT, bold=False)
    R.text(fr, (VW // 2, 1535), "PETG / PLA · no supports", 38, SOFT, bold=False)
    return fr


def s5():
    fr = R.sky(12)
    head(fr, "FREE & OPEN SOURCE", "Build your own", "Nachbauen erlaubt – MIT-Lizenz")
    R.place(fr, R.DEV["system"], VW // 2, 900, 0.5)
    for j, ln in enumerate(("Firmware · case · docs", "in English and German")):
        R.text(fr, (VW // 2, 1240 + j * 60), ln, 44, WHITE)
    # free space for the link sticker (y ~1380-1550)
    return fr


def s6():
    fr = R.sky(15)
    head(fr, None, "Would you put one\non your rig?", "Würdest du so einen nutzen?")
    R.place(fr, R.DEV["session"], VW // 2, 960, 0.5)
    # free space for the poll sticker (y ~1330-1590)
    return fr


def main():
    sheet = Image.new("RGB", (360 * 6, 640))
    for i, fn in enumerate((s1, s2, s3, s4, s5, s6)):
        img = fn().convert("RGB")
        img.save(OUT / f"story_{i + 1}.jpg", quality=92)
        sheet.paste(img.resize((360, 640)), (i * 360, 0))
        print("story", i + 1)
    sheet.save(R.OUT / "story_sheet.jpg")


if __name__ == "__main__":
    main()
