#!/usr/bin/env python3
"""
CAD-style images of the N.I.N.A. Pocket Companion case, rendered from the STL files.

Small numpy rasterizer: orthographic camera, z-buffer, flat shading, feature and
silhouette edges with hidden-line removal. Board, display (showing a mockup
screen from render_mockups.py), USB socket and battery are simple blocks placed
as in hardware/gehaeuse/gehaeuse.py.

Usage:
  python3 tools/render_case.py

Requires numpy and Pillow, plus the Adafruit GFX font like render_mockups.py.
Writes docs/images/case/ (renders, turntable GIF, drawing) and the German
drawing to docs/images/de/case/.

Copyright (c) 2026 Kai Linde - MIT License, see LICENSE.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO = Path(__file__).resolve().parent.parent
CASE = REPO / "hardware" / "gehaeuse"
sys.path.insert(0, str(REPO / "tools"))
import render_mockups as rm  # noqa: E402

OUT = REPO / "docs" / "images"

# ---- geometry constants (derived as in gehaeuse.py) ----
OUT_L, OUT_W, Z_RIM, LID_T = 57.3, 32.8, 16.3, 1.4
LID_TOP = Z_RIM + LID_T
PCB_X0, PCB_Y0, PCB_L, PCB_W, PCB_T = 3.4, 3.4, 50.0, 26.0, 1.6
Z_PCB_BOT, Z_PCB_TOP = 12.8, 14.4
FRONT_H, WIN_CX = 1.8, 19.5
USB_OUT, USB_LEN, USB_TOP = 2.0, 7.0, 1.2
BAT = (8.4, 1.9, 1.2, 55.4, 30.9, 9.2)


def load_stl(path):
    d = np.fromfile(path, dtype=np.uint8)
    n = int.from_bytes(d[80:84].tobytes(), "little")
    t = np.frombuffer(d[84:84 + n * 50].tobytes(),
                      dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return t["v"].reshape(-1, 3, 3).astype(np.float64)


def box(x0, y0, z0, x1, y1, z1):
    v = np.array([[x, y, z] for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], float)
    quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    tris = []
    c = v.mean(0)
    for a, b, cc, d in quads:
        for t in ((a, b, cc), (a, cc, d)):
            tri = v[list(t)]
            n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            if np.dot(n, tri.mean(0) - c) < 0:
                tri = tri[[0, 2, 1]]
            tris.append(tri)
    return np.array(tris)


class Part:
    def __init__(self, tris, color, texture=None, tex_rect=None, edges=True):
        self.tris = tris
        self.color = np.array(color, float)
        self.texture = texture      # PIL image mapped onto the top face (tex_rect)
        self.tex_rect = tex_rect    # (x0, y0, x1, y1, z) in model space
        self.offset = np.zeros(3)
        self.edges = edges
        self._adjacency()

    def _adjacency(self):
        v = self.tris.reshape(-1, 3)
        keys = np.round(v / 1e-3).astype(np.int64)
        _, idx = np.unique(keys, axis=0, return_inverse=True)
        idx = idx.reshape(-1, 3)
        n = np.cross(self.tris[:, 1] - self.tris[:, 0], self.tris[:, 2] - self.tris[:, 0])
        ln = np.linalg.norm(n, axis=1, keepdims=True)
        self.normals = n / np.where(ln == 0, 1, ln)
        emap = {}
        for f, (a, b, c) in enumerate(idx):
            for e in ((a, b), (b, c), (c, a)):
                k = (min(e), max(e))
                emap.setdefault(k, []).append((f, e))
        ea, eb, f1, f2 = [], [], [], []
        for k, lst in emap.items():
            f, (a, b) = lst[0]
            tri = self.tris[f]
            ia = list(idx[f]).index(a)
            ib = list(idx[f]).index(b)
            ea.append(tri[ia])
            eb.append(tri[ib])
            f1.append(lst[0][0])
            f2.append(lst[1][0] if len(lst) > 1 else -1)
        self.ea, self.eb = np.array(ea), np.array(eb)
        self.f1, self.f2 = np.array(f1), np.array(f2)
        cosang = np.where(self.f2 >= 0, np.einsum("ij,ij->i", self.normals[self.f1],
                                                  self.normals[np.maximum(self.f2, 0)]), -1)
        self.feature = cosang < math.cos(math.radians(28))


def camera(az, el):
    a, e = math.radians(az), math.radians(el)
    f = -np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    up = np.array([0, 0, 1.0])
    if abs(np.dot(f, up)) > 0.999:
        up = np.array([0, 1.0, 0])
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r, u, f


def render(parts, az, el, size, scale, center, bg=None, light=None, edge_col=(14, 20, 34),
           ss=2, edge_w=1, flat_fill=None, silhouette=True):
    W, H = size[0] * ss, size[1] * ss
    sc = scale * ss
    r, u, f = camera(az, el)
    L = light if light is not None else -(f * 0.55) + u * 0.6 - r * 0.45
    L = L / np.linalg.norm(L)
    zb = np.full((H, W), np.inf)
    img = np.zeros((H, W, 3))
    cov = np.zeros((H, W), bool)

    def proj(p):
        q = p - center
        return np.stack([W / 2 + q[..., 0] * r[0] * sc + q[..., 1] * r[1] * sc + q[..., 2] * r[2] * sc,
                         H / 2 - (q @ u) * sc, q @ f], -1)

    edge_jobs = []
    for part in parts:
        tris = part.tris + part.offset
        n = part.normals
        front = n @ f < 0
        P = proj(tris)
        shade = 0.38 + 0.62 * np.clip(n @ L, 0, 1)
        spec = np.clip(n @ (L - f) / np.linalg.norm(L - f), 0, 1) ** 24 * 0.25
        if part.texture is not None:
            tx0, ty0, tx1, ty1, tz = part.tex_rect
            tex = np.asarray(part.texture.convert("RGB"), float)
        for i in np.nonzero(front)[0]:
            (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = P[i]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(area) < 1e-9:
                continue
            bx0, bx1 = max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 1, W)
            by0, by1 = max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 1, H)
            if bx0 >= bx1 or by0 >= by1:
                continue
            xs = np.arange(bx0, bx1) + 0.5
            ys = (np.arange(by0, by1) + 0.5)[:, None]
            w0 = ((x1 - xs) * (y2 - ys) - (x2 - xs) * (y1 - ys)) / area
            w1 = ((x2 - xs) * (y0 - ys) - (x0 - xs) * (y2 - ys)) / area
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not m.any():
                continue
            z = w0 * z0 + w1 * z1 + w2 * z2
            sub = zb[by0:by1, bx0:bx1]
            m &= z < sub
            if not m.any():
                continue
            sub[m] = z[m]
            cov[by0:by1, bx0:bx1] |= m
            col = part.color * shade[i] + 255 * spec[i]
            region = img[by0:by1, bx0:bx1]
            if part.texture is not None and n[i] @ np.array([0, 0, 1.0]) > 0.99 and \
                    abs(tris[i][:, 2].mean() - part.offset[2] - tz) < 1e-3:
                wx = w0 * tris[i][0, 0] + w1 * tris[i][1, 0] + w2 * tris[i][2, 0] - part.offset[0]
                wy = w0 * tris[i][0, 1] + w1 * tris[i][1, 1] + w2 * tris[i][2, 1] - part.offset[1]
                th, tw = tex.shape[:2]
                # screen rows run along +x (header at the TTGO end), columns along +y
                tr_ = np.clip(((wx - tx0) / (tx1 - tx0) * th).astype(int), 0, th - 1)
                tc = np.clip(((wy - ty0) / (ty1 - ty0) * tw).astype(int), 0, tw - 1)
                region[m] = tex[tr_[m], tc[m]] * 0.92 + 255 * spec[i] * 0.4
            else:
                region[m] = col if flat_fill is None else flat_fill(part)
        if part.edges:
            nf1 = n[part.f1] @ f
            nf2 = np.where(part.f2 >= 0, n[np.maximum(part.f2, 0)] @ f, 1)
            sil = (np.sign(nf1) != np.sign(nf2)) if silhouette else np.zeros_like(part.feature)
            sel = part.feature | sil
            edge_jobs.append((proj(part.ea[sel] + part.offset), proj(part.eb[sel] + part.offset)))

    # hidden-line-removed edges
    eps = 0.12  # mm in depth
    for A, B in edge_jobs:
        if not len(A):
            continue
        ln = np.linalg.norm(B[:, :2] - A[:, :2], axis=1)
        for k in range(len(A)):
            cnt = max(2, int(ln[k] / 0.6))
            t = np.linspace(0, 1, cnt)[:, None]
            p = A[k] * (1 - t) + B[k] * t
            xi, yi = p[:, 0].astype(int), p[:, 1].astype(int)
            ok = (xi >= 1) & (xi < W - 1) & (yi >= 1) & (yi < H - 1)
            xi, yi, d = xi[ok], yi[ok], p[ok, 2]
            near = np.minimum.reduce([zb[yi, xi], zb[yi, xi - 1], zb[yi, xi + 1],
                                      zb[yi - 1, xi], zb[yi + 1, xi]])
            vis = d <= near + eps
            for dx in range(edge_w):
                for dy in range(edge_w):
                    img[np.clip(yi[vis] + dy, 0, H - 1), np.clip(xi[vis] + dx, 0, W - 1)] = edge_col
                    cov[np.clip(yi[vis] + dy, 0, H - 1), np.clip(xi[vis] + dx, 0, W - 1)] = True

    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = np.clip(img, 0, 255)
    rgba[..., 3] = cov * 255
    out = Image.fromarray(rgba).resize(size, Image.LANCZOS)
    if bg is not None:
        frame = bg.copy()
        frame.alpha_composite(out)
        return frame
    return out


# ---- scene ----
shell = load_stl(CASE / "gehaeuse_unterteil.stl")
lid = load_stl(CASE / "gehaeuse_deckel.stl")
lid[..., 1] = OUT_W - lid[..., 1]       # undo the print flip (rotate 180 deg about x)
lid[..., 2] = LID_TOP - lid[..., 2]
# both axes flipped = a rotation, so the triangle winding stays outward

rm.LANG = "en"
_glyphs = rm.load_font("~/Documents/Arduino/libraries/Adafruit_GFX_Library/glcdfont.c")


def screen_img(draw):
    s = rm.Screen(_glyphs)
    draw(rm.Pages(s))
    return s.img


SCREENS = {}
for rm.LANG in ("de", "en"):
    SCREENS[rm.LANG] = screen_img(lambda p: p.system())
SCREEN = SCREENS["en"]
scx, scy = PCB_X0 + WIN_CX, PCB_Y0 + PCB_W / 2
DISP_TOP = Z_PCB_TOP + FRONT_H
screen_rect = (scx - 12.45, scy - 7.45, scx + 12.45, scy + 7.45, DISP_TOP + 0.01)

parts = {
    "shell": Part(shell, (118, 128, 150)),
    "lid": Part(lid, (150, 160, 182)),
    "battery": Part(box(*BAT), (70, 92, 120)),
    "pcb": Part(np.concatenate([
        box(PCB_X0, PCB_Y0, Z_PCB_BOT, PCB_X0 + PCB_L, PCB_Y0 + PCB_W, Z_PCB_TOP),
        box(PCB_X0 + 9, PCB_Y0 + 4, Z_PCB_BOT - 2.4, PCB_X0 + 27, PCB_Y0 + 22, Z_PCB_BOT)]),
        (24, 40, 110)),
    "display": Part(np.concatenate([
        box(scx - 15.5, scy - 9.5, Z_PCB_TOP, scx + 15.5, scy + 9.5, DISP_TOP - 0.01),
        box(*screen_rect[:2], DISP_TOP - 0.02, *screen_rect[2:4], DISP_TOP + 0.01)]),
        (20, 22, 28), texture=SCREEN, tex_rect=screen_rect),
    "usb": Part(box(PCB_X0 + PCB_L - USB_LEN, scy - 4.5, Z_PCB_BOT, PCB_X0 + PCB_L + USB_OUT, scy + 4.5,
                    Z_PCB_TOP + USB_TOP), (175, 180, 190)),
}
CENTER = np.array([OUT_L / 2, OUT_W / 2, LID_TOP / 2])


# ---- backgrounds and labels ----
def backdrop(size, grid=True):
    w, h = size
    img = Image.new("RGBA", size)
    d = ImageDraw.Draw(img)
    for y in range(h):
        k = y / h
        d.line([(0, y), (w, y)], fill=(int(8 + 10 * k), int(13 + 14 * k), int(30 + 22 * k), 255))
    if grid:
        g = Image.new("RGBA", size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        for x in range(0, w, 40):
            gd.line([(x, 0), (x, h)], fill=(92, 225, 255, 14 if x % 200 else 28))
        for y in range(0, h, 40):
            gd.line([(0, y), (w, y)], fill=(92, 225, 255, 14 if y % 200 else 28))
        img.alpha_composite(g)
    return img


def caption(img, title, sub, y=70):
    d = ImageDraw.Draw(img)
    d.text((img.width // 2, y), title, font=rm.font(54, True), fill=(245, 247, 252), anchor="mm")
    d.text((img.width // 2, y + 58), sub, font=rm.font(30), fill=(92, 225, 255), anchor="mm")


def soft_shadow(frame, cx, cy, w, h, alpha=120):
    sh = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), fill=(0, 0, 0, alpha))
    frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30)))


def ease_io(x):
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


SIZE = (1080, 1080)
BG = backdrop(SIZE)


def turntable_frame(i, n=180, label=True):
    az = -60 + 360 * i / n
    fr = BG.copy()
    soft_shadow(fr, 540, 760, 640, 120)
    sel = [parts[k] for k in ("shell", "lid", "display", "pcb", "usb")]
    fr.alpha_composite(render(sel, az, 28, SIZE, 13.5, CENTER + np.array([0, 0, 1.5])))
    if label:
        caption(fr, "3D-printable case", "57.3 × 32.8 × 17.7 mm  ·  snap-fit lid  ·  flexible keys")
    return fr


EXPLODE = {"shell": 0, "battery": 6, "pcb": 22, "display": 22, "usb": 22, "lid": 40}


def exploded_view(k, az, size=SIZE):
    """Parts in EXPLODE pulled apart by k (0 = assembled, 1 = fully exploded), seen from azimuth az."""
    sel = []
    for name, dz in EXPLODE.items():
        p = parts[name]
        p.offset = np.array([0, 0, dz * k])
        sel.append(p)
    img = render(sel, az, 24, size, 10.0, CENTER + np.array([0, 0, 21 * k - 2]))
    for p in sel:
        p.offset = np.zeros(3)
    return img


def exploded_frame(i, n=210, label=True):
    t = i / n
    k = ease_io(min(t / 0.4, 1)) if t < 0.7 else ease_io(1 - (t - 0.7) / 0.3)
    az = -50 + 40 * math.sin(2 * math.pi * t)
    fr = BG.copy()
    fr.alpha_composite(exploded_view(k, az))
    if label:
        caption(fr, "Exploded view", "shell · LiPo 1100 mAh · T-Display · lid")
    return fr


# ---- engineering drawing ----
def drawing(lang="en"):
    rm.LANG = lang
    tr = rm.tr
    parts["display"].texture = SCREENS[lang]
    w, h = 1620, 1080
    img = Image.new("RGBA", (w, h), (12, 34, 70, 255))
    d = ImageDraw.Draw(img)
    for x in range(0, w, 30):
        d.line([(x, 0), (x, h)], fill=(40, 80, 130, 255) if x % 150 else (55, 100, 155, 255))
    for y in range(0, h, 30):
        d.line([(0, y), (w, y)], fill=(40, 80, 130, 255) if y % 150 else (55, 100, 155, 255))
    d.rectangle((24, 24, w - 24, h - 24), outline=(220, 235, 255, 255), width=3)
    line_col = (235, 244, 255)
    sc = 12.0
    sel = [parts[k] for k in ("shell", "lid", "display", "pcb", "usb")]

    def view(az, el, cx, cy, cw, ch):
        v = render(sel, az, el, (cw, ch), sc, CENTER, edge_col=line_col, ss=3, edge_w=2,
                   flat_fill=lambda p: (12, 34, 70), silhouette=True)
        img.alpha_composite(v, (int(cx - cw / 2), int(cy - ch / 2)))

    # top view (looking down, x to the right), front view (from -y), side view (from +x)
    tx, ty = 470, 330
    view(-90, 89.999, tx, ty, 800, 520)
    fx, fy = 470, 740
    view(-90, 0, fx, fy, 800, 300)
    sx, sy = 1130, 740
    view(0, 0, sx, sy, 520, 300)
    f = rm.font(26, True)
    small = rm.font(22)

    def dim_h(x0, x1, y, text, ext_from):
        d.line([(x0, ext_from), (x0, y + 8)], fill=line_col, width=1)
        d.line([(x1, ext_from), (x1, y + 8)], fill=line_col, width=1)
        d.line([(x0, y), (x1, y)], fill=line_col, width=2)
        for x, s in ((x0, 1), (x1, -1)):
            d.polygon([(x, y), (x + 14 * s, y - 5), (x + 14 * s, y + 5)], fill=line_col)
        d.text(((x0 + x1) / 2, y - 18), text, font=f, fill=line_col, anchor="mm")

    def dim_v(y0, y1, x, text, ext_from):
        d.line([(ext_from, y0), (x - 8, y0)], fill=line_col, width=1)
        d.line([(ext_from, y1), (x - 8, y1)], fill=line_col, width=1)
        d.line([(x, y0), (x, y1)], fill=line_col, width=2)
        for y, s in ((y0, 1), (y1, -1)):
            d.polygon([(x, y), (x - 5, y + 14 * s), (x + 5, y + 14 * s)], fill=line_col)
        tl = Image.new("RGBA", (200, 40), (0, 0, 0, 0))
        ImageDraw.Draw(tl).text((100, 20), text, font=f, fill=line_col, anchor="mm")
        tl = tl.rotate(90, expand=True)
        img.alpha_composite(tl, (int(x + 6), int((y0 + y1) / 2 - 100)))

    L, Wd, Ht = OUT_L * sc, OUT_W * sc, LID_TOP * sc
    dim_h(tx - L / 2, tx + L / 2, ty - Wd / 2 - 50, "57.3", ty - Wd / 2 - 10)
    dim_v(ty - Wd / 2, ty + Wd / 2, tx + L / 2 + 50, "32.8", tx + L / 2 + 10)
    dim_v(fy - Ht / 2, fy + Ht / 2, fx + L / 2 + 50, "17.7", fx + L / 2 + 10)
    dim_h(sx - Wd / 2, sx + Wd / 2, sy + Ht / 2 + 55, "32.8", sy + Ht / 2 + 10)
    for (x, y, t) in ((tx, ty + Wd / 2 + 40, tr("DRAUFSICHT", "TOP")),
                      (fx, fy + Ht / 2 + 45, tr("VORDERANSICHT", "FRONT")),
                      (sx, sy - Ht / 2 - 45, tr("SEITE (USB-C)", "SIDE (USB-C)"))):
        d.text((x, y), t, font=small, fill=(150, 200, 240), anchor="mm")
    # title block
    bx0, by0 = 1040, 150
    d.rectangle((bx0, by0, w - 60, by0 + 300), outline=line_col, width=2)
    rows = [("N.I.N.A. Pocket Companion", 34, True),
            (tr("Gehäuse · Unterteil + Schnappdeckel", "Case · shell + snap-fit lid"), 24, False),
            ("LilyGO T-Display + LiPo 1100 mAh", 24, False),
            (tr("Maße in mm  ·  PETG / PLA  ·  ohne Stützen", "Units: mm  ·  PETG / PLA  ·  no supports"), 22, False),
            ("© 2026 Kai Linde  ·  MIT", 22, False)]
    y = by0 + 40
    for t, s, b in rows:
        d.text((bx0 + 24, y), t, font=rm.font(s, b), fill=line_col, anchor="lm")
        y += 56 if b else 50
    return img


def main():
    out = OUT / "case"
    out.mkdir(parents=True, exist_ok=True)
    (OUT / "de" / "case").mkdir(parents=True, exist_ok=True)
    drawing("de").convert("RGB").save(OUT / "de" / "case" / "drawing.png", optimize=True)
    drawing("en").convert("RGB").save(out / "drawing.png", optimize=True)
    turntable_frame(10, label=False).convert("RGB").save(out / "case.png", optimize=True)
    exploded_frame(105, label=False).convert("RGB").save(out / "exploded.png", optimize=True)
    # turntable as GIF for the README (GitHub doesn't play videos from the repo inline)
    n = 72
    frames = [turntable_frame(i, n, label=False).convert("RGB").resize((540, 540), Image.LANCZOS)
              for i in range(n)]
    pal = frames[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    gif = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    gif[0].save(out / "turntable.gif", save_all=True, append_images=gif[1:], duration=66, loop=0,
                optimize=True)
    print("case images ->", out.relative_to(REPO))


if __name__ == "__main__":
    main()
