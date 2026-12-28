"""Kilimanjaro (Kibo) from Moshi in the poster grammar (t-details-a, cycle 3).

Land, framing, cloud belt, sky and night come from last night's kilimanjaro.py (imported, untouched). What changes
is everything under the belt, redrawn after real posters (Berann's forest marks along the land, WPA flat shadows,
Cardinaux's articulated dark foreground) and the Moshi view (references/_culture/notes.md, kilimanjaro/notes.md):
- the montane forest band and the two cultivated foothills as fields of tree marks laid in runs along the rows,
  lit by the DEM normal (rank-lit thirds), sized by camera distance, so no mass is a slab;
- Chagga homesteads (thatch and iron roofs) in banana groves of segmented, torn fronds, with coffee rows on the
  lower foothill;
- Moshi: low houses in three-quarter view with rust/silver iron roofs and painted walls under big shade trees
  (mango, rain tree, flame tree, jacaranda), a church tower, a red-earth road with people;
- umbrella thorn acacias as flat layered canopies of many leaf clusters on a forked trunk.
The Amboseli motifs (boma, giraffes, elephants) are dropped: this view is Moshi (az 355), not Amboseli.
Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python kilimanjaro_a.py app
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kilimanjaro as K  # noqa: E402  (module code only defines styles and extras)
import terrain as T  # noqa: E402
from tlib import grain  # noqa: E402
from tlib import detail_a as D  # noqa: E402

SUN = "right"          # sun az 165 from a north-looking view: light from the front right
K.acacia = lambda *a, **k: None          # last night's flat acacia silhouettes: redrawn below as layered canopies
# c5 (audit-c4: "a row of identical white scallops with a hard outline, like a paper frill", x 0-1280 y 500-590):
# the belt breaks into banks of different lengths (five gaps), heaps swell and thin along it (stronger envelope),
# cusps rounded wider, the underside more ragged, no small lobe standing tall
K.BELT.update(gaps=((0.09, 0.035), (0.27, 0.03), (0.47, 0.02), (0.66, 0.04), (0.86, 0.03)), taper=0.06,
              envelope=0.75, smooth=0.016, rag=0.32, lift_cap=0.35)

DAY = dict(K.DAY, village=None)
NIGHT = dict(K.NIGHT, village=None)

INK = dict(
    noon=dict(forest=[(22, 62, 46), (34, 86, 54), (70, 124, 66)],  # banana: darker lit (c3 polish: pale-lime lumps)
              banana=[(40, 82, 40), (64, 114, 50), (108, 150, 62)],
              coffee=[(30, 64, 40), (52, 92, 48)],
              acacia=[(52, 64, 36), (92, 106, 52), (140, 146, 72)], trunk=(60, 44, 32),
              near=[(30, 26, 20), (48, 44, 30), (86, 84, 48)],
              mango=[(26, 58, 36), (44, 88, 46), (84, 128, 60)],
              flame=[(150, 46, 30), (206, 72, 38), (238, 124, 58)],
              jaca=[(96, 74, 140), (134, 108, 182), (176, 156, 214)],
              walls=[(232, 218, 186), (214, 178, 112), (122, 186, 178), (236, 234, 226)],
              wshade=0.72, roof=[(150, 66, 44), (186, 92, 58)], roof_s=[(150, 154, 156), (192, 194, 190)],
              thatch=[(118, 92, 56), (160, 128, 74)], open=(46, 34, 30), road=[(170, 88, 54), (198, 118, 72)],
              shadow=(96, 78, 46), people=[(196, 40, 40), (40, 92, 170), (236, 190, 40), (240, 236, 226)],
              skin=(70, 44, 32), tower=[(226, 214, 190), (170, 158, 144), (120, 60, 46)]),
    night=dict(forest=[(16, 20, 46), (26, 32, 64), (40, 48, 88)],
               banana=[(16, 20, 46), (26, 32, 64), (40, 48, 88)],
               coffee=[(16, 20, 46), (26, 32, 64)],
               acacia=[(22, 22, 50), (36, 36, 70), (56, 58, 100)], trunk=(16, 16, 36),
               near=[(10, 10, 26), (18, 18, 40), (40, 42, 80)],
               mango=[(16, 20, 44), (26, 32, 62), (44, 50, 92)],
               flame=[(16, 20, 44), (26, 32, 62), (44, 50, 92)],
               jaca=[(16, 20, 44), (26, 32, 62), (44, 50, 92)],
               walls=[(96, 98, 140), (96, 98, 140), (104, 106, 150), (104, 106, 150)],
               wshade=0.7, roof=[(46, 36, 66), (70, 58, 96)], roof_s=[(72, 76, 112), (104, 108, 150)],
               thatch=[(40, 34, 58), (60, 52, 84)], open=(18, 16, 34), road=[(66, 52, 86), (84, 68, 104)],
               shadow=(16, 16, 38), people=[(60, 36, 70), (34, 40, 80), (76, 70, 80), (90, 90, 120)],
               skin=(20, 18, 36), tower=[(104, 106, 150), (66, 66, 104), (40, 32, 62)],
               window=(255, 206, 130)),
)


def _p(dr, pts, fill):
    dr.polygon([(float(a), float(b)) for a, b in pts], fill=fill)


# ---------------------------------------------------------------- plants
def acacia_a(dr, x, yb, w, ramp, trunk, sun=SUN, rng=None, s=2.0, shadow=None):
    """Umbrella thorn after the EAA posters and the photographs: a forked trunk (2-3 limbs leaning out), and a
    flat crown of 2-3 layered tiers, each tier a row of many small leaf clusters, shade ink underneath, mid body,
    lit clusters on top on the sun side. w = crown width."""
    rng = rng or np.random.default_rng(int(x * 13 + yb * 7) % 2**31)
    L = 1 if sun == "left" else -1
    h = w * rng.uniform(0.48, 0.6)                     # trunk height to the crown underside
    ty = yb - h
    tw = max(1.6 * s, w * 0.035)
    if shadow is not None:                             # flat shadow pool under the crown, a little shade-side
        cx = x - L * w * 0.12
        dr.ellipse([cx - w * 0.42, yb - w * 0.025, cx + w * 0.42, yb + w * 0.045], fill=shadow)
    # trunk: stem to a fork at 40-55 %, limbs leaning out to the tiers
    fy = yb - h * rng.uniform(0.4, 0.55)
    fx = x + rng.uniform(-0.04, 0.04) * w
    _p(dr, [(x - tw, yb), (fx - tw * 0.8, fy), (fx + tw * 0.8, fy), (x + tw, yb)], trunk)
    limbs = [(-0.3, 0.9), (0.28, 0.95)] + ([(0.02, 1.05)] if rng.random() < 0.6 else [])
    for dx, k in limbs:
        lx = fx + dx * w * rng.uniform(0.8, 1.1)
        _p(dr, [(fx - tw * 0.6, fy + tw), (lx - tw * 0.45, ty + h * 0.04), (lx + tw * 0.45, ty + h * 0.04),
                (fx + tw * 0.6, fy + tw)], trunk)
    # tiers: widest low, smaller above, offset; each a run of clusters
    tiers = [(0.0, 1.0, 0.0)]
    if w > 18 * s:
        tiers.append((-h * 0.12, rng.uniform(0.55, 0.75), rng.uniform(-0.15, 0.15)))
    if w > 40 * s and rng.random() < 0.7:
        tiers.append((-h * 0.2, rng.uniform(0.3, 0.45), rng.uniform(-0.2, 0.2)))
    th = max(2.2 * s, w * 0.07)                        # tier thickness
    cl = []
    for dy, f, off in tiers:
        tx0 = x + off * w - w * 0.5 * f
        tx1 = x + off * w + w * 0.5 * f
        n = max(3, int((tx1 - tx0) / max(2.6 * s, w * 0.055)))
        for i in range(n):
            u = (i + rng.uniform(0.2, 0.8)) / n
            cx = tx0 + (tx1 - tx0) * u
            edge = 1 - abs(2 * u - 1)
            cy = ty + dy - th * (0.15 + 0.35 * edge ** 0.5) + rng.normal(0, th * 0.12)
            r = th * rng.uniform(0.55, 0.9) * (0.75 + 0.35 * edge ** 0.5)
            cl.append((cx, cy, r, dy))
    for (cx, cy, r, dy) in cl:                          # shade underside of every tier
        dr.ellipse([cx - r * 1.5, cy - r * 0.5, cx + r * 1.5, cy + r * 0.75], fill=ramp[0])
    for (cx, cy, r, dy) in cl:                          # mid body
        dr.ellipse([cx - r * 1.4, cy - r * 0.85, cx + r * 1.4, cy + r * 0.25], fill=ramp[1])
    if w > 10 * s:
        top_dy = min(t[0] for t in tiers)
        for (cx, cy, r, dy) in cl:                      # lit tops: the upper tier's sun side, in one run
            if dy == top_dy and (cx - x) * L < w * 0.2:
                dr.ellipse([cx - r * 1.3 - L * r * 0.2, cy - r * 1.0, cx + r * 1.1 - L * r * 0.2, cy - r * 0.15],
                           fill=ramp[2])


def banana(dr, x, yb, h, ramp, sun=SUN, rng=None, s=2.0):
    """Banana plant after Chagga home gardens: a short pseudostem and 5-8 long fronds arching out and drooping,
    each frond a tapered blade; near plants split their blades into torn segments (gaps across the blade).
    ramp = [shade, mid, lit]."""
    rng = rng or np.random.default_rng(int(x * 17 + yb * 3) % 2**31)
    L = 1 if sun == "left" else -1
    sw = max(1.6 * s, h * 0.07)
    top = yb - h * 0.45
    _p(dr, [(x - sw, yb), (x - sw * 0.7, top), (x + sw * 0.7, top), (x + sw, yb)], ramp[0])
    n = int(rng.integers(5, 9))
    angs = sorted(rng.uniform(-2.7, -0.45, n))         # radians from +x, upward fan
    torn = h >= 34 * s
    for k, a in enumerate(angs):
        ln = h * rng.uniform(0.42, 0.62)
        wd = max(1.4 * s, h * rng.uniform(0.07, 0.1))
        droop = h * rng.uniform(0.12, 0.3) * abs(math.cos(a))
        side = math.cos(a)                             # < 0 left, > 0 right
        col = ramp[2] if (side * -L) > -0.1 and math.sin(a) < -0.45 else ramp[1]
        segs = int(rng.integers(3, 5)) if torn else 1
        pts_c = []
        for j in range(9):
            t = j / 8
            pts_c.append((x + math.cos(a) * ln * t, top + math.sin(a) * ln * t + droop * t * t))
        for sg in range(segs):
            t0, t1 = sg / segs, (sg + 1) / segs - (0.06 if torn and sg < segs - 1 else 0)
            i0, i1 = int(round(t0 * 8)), max(int(round(t0 * 8)) + 1, int(round(t1 * 8)))
            seg = pts_c[i0:i1 + 1]
            up, lo = [], []
            for j, (px, py) in enumerate(seg):
                t = (i0 + j) / 8
                half = wd * (0.35 + 0.65 * math.sin(math.pi * min(1, t * 1.15 + 0.08)))
                nx_, ny_ = -math.sin(a), math.cos(a)
                up.append((px + nx_ * half, py + ny_ * half))
                lo.append((px - nx_ * half * 0.8, py - ny_ * half * 0.8))
            if len(up) >= 2:
                _p(dr, up + lo[::-1], col)


def coffee_rows(dr, x0, x1, y0, y1, ramp, rng, s=2.0, slope=0.0):
    """A coffee plot: rows of small rounded bushes (one merged scalloped strip per row) following the land's
    cross-slope, rows a little uneven in length; dark row gaps of bare red earth left as the ground ink."""
    y = y0
    rh = max(4.0 * s, (y1 - y0) / 3.0)
    while y < y1:
        a = x0 + rng.uniform(0, 0.12) * (x1 - x0)
        b = x1 - rng.uniform(0, 0.12) * (x1 - x0)
        # one merged hedge strip per row: a scalloped shade body, then a continuous lit crest a step up
        r = rh * 0.55
        xs_ = np.arange(a, b, r * 0.9)
        for k, (dyf, col) in enumerate(((0.0, ramp[0]), (-0.35, ramp[1]))):
            for xx in xs_:
                yy = y + slope * (xx - x0) + dyf * r
                rr = r * (1.0 if k == 0 else 0.8)
                dr.ellipse([xx - rr * 1.2, yy - rr, xx + rr * 1.2, yy + rr * 0.6], fill=col)
        y += rh * rng.uniform(1.15, 1.4)


# ---------------------------------------------------------------- buildings
def iron_house(img, x, base, w, ink, wall, sun=SUN, night=False, rng=None, s=2.0, roof="rust", hip=True):
    """A Moshi house in three-quarter view: painted front wall lit, gable/side wall one cooler step in shade, a low
    corrugated-iron hip roof heavier than the walls (lit plane + shade plane, a few corrugation lines on the big
    plane, a dark eave shadow), dark door and windows with frames (lit at night), stone plinth, contact shadow."""
    rng = rng or np.random.default_rng(int(x * 7 + base * 11) % 2**31)
    dr = ImageDraw.Draw(img)
    L = 1 if sun == "left" else -1
    fw = w * rng.uniform(0.62, 0.72)                   # front (lit) wall width
    sw_ = w - fw                                       # side wall width (perspective)
    hw = w * rng.uniform(0.3, 0.38)                    # wall height
    # sun right -> front faces the viewer-right; side wall on the left in shade
    sx0, sx1 = (x - w / 2, x - w / 2 + sw_) if L < 0 else (x + w / 2 - sw_, x + w / 2)
    fx0, fx1 = (sx1, x + w / 2) if L < 0 else (x - w / 2, sx0)
    wl = tuple(wall)
    ws = tuple(int(c * ink["wshade"]) for c in wall)
    dr.polygon([(x - w / 2 - w * 0.04, base + w * 0.03), (x + w / 2 + w * 0.12, base + w * 0.03),
                (x + w / 2 + w * 0.06, base - w * 0.01), (x - w / 2, base - w * 0.01)], fill=ink["shadow"])
    dr.rectangle([fx0, base - hw, fx1, base], fill=wl)
    dr.polygon([(sx0, base - hw + sw_ * 0.18), (sx1, base - hw), (sx1, base), (sx0, base - sw_ * 0.02)], fill=ws)
    rc = ink["roof"] if roof == "rust" else ink["roof_s"]
    ov = w * 0.06                                      # eaves overhang
    ry = base - hw
    rh = w * rng.uniform(0.2, 0.27)                    # roof rise
    # big front plane (lit), hip/side plane (shade)
    front = [(fx0 - ov * 0.2, ry + ov * 0.3), (fx1 + ov, ry + ov * 0.3), (fx1 - fw * 0.18, ry - rh),
             (fx0 + fw * 0.1, ry - rh)] if L < 0 else \
            [(fx0 - ov, ry + ov * 0.3), (fx1 + ov * 0.2, ry + ov * 0.3), (fx1 - fw * 0.1, ry - rh),
             (fx0 + fw * 0.18, ry - rh)]
    if L < 0:
        side = [(sx0 - ov, ry + sw_ * 0.18 + ov * 0.3), (fx0 - ov * 0.2, ry + ov * 0.3), (fx0 + fw * 0.1, ry - rh)]
    else:
        side = [(fx1 + ov * 0.2, ry + ov * 0.3), (sx1 + ov, ry + sw_ * 0.18 + ov * 0.3), (fx1 - fw * 0.1, ry - rh)]
    dr.polygon(side, fill=rc[0])
    dr.polygon(front, fill=rc[1])
    if w >= 40 * s:                                    # corrugation: a few darker lines down the lit plane
        n = int(w / (5 * s))
        for i in range(1, n):
            t = i / n
            xa = front[3][0] + (front[2][0] - front[3][0]) * t
            xb = front[0][0] + (front[1][0] - front[0][0]) * t
            _p(dr, [(xa - s * 0.5, ry - rh), (xa + s * 0.5, ry - rh), (xb + s * 0.6, ry + ov * 0.3),
                    (xb - s * 0.6, ry + ov * 0.3)], D.mix(rc[1], rc[0], 0.55))
    # eave shadow on the wall
    dr.rectangle([fx0, ry + ov * 0.3, fx1, ry + ov * 0.3 + max(2.2 * s, hw * 0.16)], fill=D.mix(wl, ink["open"], 0.45))
    # openings: door + 1-2 windows on the front wall
    win = ink.get("window") if night else None
    dwid = max(2.2 * s, fw * 0.14)
    dx = fx0 + fw * rng.uniform(0.35, 0.6)
    dr.rectangle([dx - dwid / 2, base - hw * 0.62, dx + dwid / 2, base], fill=ink["open"] if not win else D.mix(win, ink["open"], 0.35))
    if fw > 14 * s:
        for wx in (fx0 + fw * 0.18, fx1 - fw * 0.18):
            if abs(wx - dx) > dwid * 1.4:
                ww = max(2.8 * s, fw * 0.1)
                dr.rectangle([wx - ww / 2, base - hw * 0.66, wx + ww / 2, base - hw * 0.3],
                             fill=win if (win and rng.random() < 0.75) else ink["open"])


def round_hut(img, x, base, w, ink, sun=SUN, night=False, s=2.0):
    """Chagga thatched house: a tall beehive-ish thatch cone over a short wall, lit sun side, shade side, a dark
    door, a contact shadow."""
    dr = ImageDraw.Draw(img)
    L = 1 if sun == "left" else -1
    th = ink["thatch"]
    dr.ellipse([x - w * 0.6, base - w * 0.06, x + w * 0.6, base + w * 0.08], fill=ink["shadow"])
    hw = w * 0.22
    dr.rectangle([x - w * 0.42, base - hw, x + w * 0.42, base], fill=tuple(int(c * 0.9) for c in ink["walls"][1]))
    _p(dr, [(x - w * 0.55, base - hw + w * 0.04), (x - w * 0.18, base - w * 0.85), (x, base - w * 0.95),
            (x + w * 0.18, base - w * 0.85), (x + w * 0.55, base - hw + w * 0.04)], th[0])
    _p(dr, [(x - L * w * 0.02, base - w * 0.93), (x - L * w * 0.18, base - w * 0.84),
            (x - L * w * 0.55, base - hw + w * 0.04), (x - L * w * 0.08, base - hw + w * 0.04)], th[1])
    dw = max(2.2 * s, w * 0.14)
    win = ink.get("window") if night else None
    dr.rectangle([x + L * w * 0.12 - dw / 2, base - hw * 0.95, x + L * w * 0.12 + dw / 2, base],
                 fill=win if win else ink["open"])


def church(img, x, base, h, ink, sun=SUN, night=False, s=2.0):
    """A Moshi church: a nave with an iron roof and a square tower with a pyramid cap, belfry slits, a cross."""
    dr = ImageDraw.Draw(img)
    L = 1 if sun == "left" else -1
    tw = h * 0.2
    lit, shd, cap = ink["tower"]
    win = ink.get("window") if night else None
    nave_w, nave_h = h * 0.75, h * 0.32
    nx0 = x + (tw * 0.5 if L < 0 else -tw * 0.5 - nave_w)
    dr.polygon([(nx0 - h * 0.05, base + h * 0.03), (nx0 + nave_w + h * 0.1, base + h * 0.03),
                (nx0 + nave_w, base), (nx0, base)], fill=ink["shadow"])
    dr.rectangle([nx0, base - nave_h, nx0 + nave_w, base], fill=lit)
    _p(dr, [(nx0 - h * 0.03, base - nave_h), (nx0 + nave_w + h * 0.03, base - nave_h),
            (nx0 + nave_w - h * 0.08, base - nave_h - h * 0.14), (nx0 + h * 0.08, base - nave_h - h * 0.14)], ink["roof"][1])
    for i in range(3):
        wx = nx0 + nave_w * (0.25 + 0.25 * i)
        dr.rectangle([wx - max(1.6 * s, h * 0.025), base - nave_h * 0.75, wx + max(1.6 * s, h * 0.025), base - nave_h * 0.25],
                     fill=win if win else ink["open"])
    # tower: lit face toward the sun, shade face
    t0, t1 = x - tw / 2, x + tw / 2
    dr.rectangle([t0, base - h, t1, base], fill=lit)
    sh = [t0, base - h, x - L * tw * 0.05, base] if L < 0 else [x - L * tw * 0.05, base - h, t1, base]
    dr.rectangle(sh, fill=shd)
    _p(dr, [(t0 - tw * 0.1, base - h), (t1 + tw * 0.1, base - h), (x, base - h - tw * 1.1)], cap)
    _p(dr, [(x, base - h - tw * 1.1), (t1 + tw * 0.1, base - h), (x, base - h)] if L > 0 else
       [(x, base - h - tw * 1.1), (t0 - tw * 0.1, base - h), (x, base - h)], D.mix(cap, (0, 0, 0), 0.3))
    bw = max(2.0 * s, tw * 0.22)
    dr.rectangle([x - bw * 1.2, base - h * 0.85, x - bw * 0.2, base - h * 0.7], fill=win if win else ink["open"])
    dr.rectangle([x + bw * 0.2, base - h * 0.85, x + bw * 1.2, base - h * 0.7], fill=win if win else ink["open"])
    cw = max(1.6 * s, tw * 0.1)
    cy = base - h - tw * 1.1
    dr.rectangle([x - cw / 2, cy - tw * 0.45, x + cw / 2, cy], fill=cap)
    dr.rectangle([x - tw * 0.18, cy - tw * 0.33, x + tw * 0.18, cy - tw * 0.33 + cw], fill=cap)


def person(dr, x, yb, h, cloth, skin, s=2.0, load=None):
    """A walker: kanga/shirt body as a tapered block, darker legs, a head; optional head load (basket)."""
    w = max(2.0 * s, h * 0.32)
    _p(dr, [(x - w * 0.35, yb), (x - w * 0.1, yb - h * 0.42), (x + w * 0.1, yb - h * 0.42), (x + w * 0.35, yb)], skin)
    _p(dr, [(x - w * 0.55, yb - h * 0.3), (x - w * 0.42, yb - h * 0.78), (x + w * 0.42, yb - h * 0.78),
            (x + w * 0.55, yb - h * 0.3)], cloth)
    hr = max(1.2 * s, h * 0.12)
    dr.ellipse([x - hr, yb - h * 0.78 - hr * 2, x + hr, yb - h * 0.78], fill=skin)
    if load is not None:
        dr.ellipse([x - hr * 1.6, yb - h * 0.78 - hr * 3.1, x + hr * 1.6, yb - h * 0.78 - hr * 1.8], fill=load)


# ---------------------------------------------------------------- the passes
def _mask_of(a, col, tol=7):
    return (np.abs(a.astype(np.int16) - np.array(col, np.int16)[None, None, :]).sum(axis=2) <= tol)


def mid_marks(img, sc, style, tod, s):
    """Forest band + the two foothills (painted flat masses last night) as Berann mark fields on their own ink."""
    W, H = img.size
    if sc.dist.shape != (H, W):
        return img
    mp = style["mid"]
    a = np.asarray(img.convert("RGB"))
    yy = np.arange(H)[:, None]
    lim = (yy < 0.845 * H) & (yy > 0.6 * H)           # below the belt only (night halo inks match the masses)
    masses = [[mp["forest"], mp["rims"][0]], [mp["ridges"][0], mp["rims"][1]], [mp["ridges"][1], mp["rims"][2]]]
    masks = []
    for cols in masses:
        m = np.zeros((H, W), bool)
        for c in cols:
            m |= _mask_of(a, c)
        masks.append(m & lim)
    nl0 = T.light(sc, style["sun_az"], style["sun_alt"])
    d = np.nan_to_num(sc.dist, nan=1e9)
    ppr = sc.ppy * 180.0 / np.pi
    I = INK[tod]
    nt = tod == "night"

    def ranked(m):
        if not m.any():
            return nl0
        p = np.percentile(nl0[m], [33, 66])
        return np.where(nl0 > p[1], 0.5, np.where(nl0 > p[0], 0.15, -0.2)).astype(np.float32)

    # 1) montane forest: stands of round crowns in runs, the shadow ink under them
    f = I["forest"]
    m0 = masks[0]
    a2 = np.array(img.convert("RGB"))
    a2[m0] = (a2[m0].astype(np.float32) * 0.4 + np.array(f[0], np.float32) * 0.6).astype(np.uint8)
    img = Image.fromarray(a2)
    img = D.dab_field(img, m0, d, ranked(m0), ppr, f, sun=SUN, seed=31, tree_m=40.0, min_h=12.0, max_h=18.0,
                      fade_km=(10.0, 30.0), density=0.85, run=(4, 9), shade_lobe=False)
    # 2) upper foothill (Chagga belt): banana-green stands on the ridge's ink
    b = I["banana"]
    m1 = masks[1]
    img = D.dab_field(img, m1, d, ranked(m1), ppr, [mp["ridges"][0] if not nt else b[0], b[1],
                                                    D.mix(b[2], b[1], 0.35)], sun=SUN,
                      seed=37, tree_m=60.0, min_h=17.0, max_h=26.0, fade_km=(8.0, 25.0), density=0.55, run=(3, 6),
                      shade_lobe=False)
    # merge slivers between overlapping crowns (designed shapes only)
    for m in (m0, m1):
        rws = np.nonzero(m.any(axis=1))[0]
        if len(rws):
            y0_, y1_ = int(rws.min()), int(rws.max()) + 1
            crop = img.crop((0, y0_, W, y1_)).filter(ImageFilter.ModeFilter(7))
            a3 = np.array(img.convert("RGB"))
            a3[y0_:y1_][m[y0_:y1_]] = np.asarray(crop.convert("RGB"))[m[y0_:y1_]]
            img = Image.fromarray(a3)
    # crest crowns along the forest top + ridge crests (Hatsusaburo rows), in each mass's own ink
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(53)
    for m, col, lit in ((m0, f[1], f[2]), (m1, b[1], b[2])):
        top = np.where(m.any(axis=0), np.argmax(m, axis=0), -1)
        x = 0.0
        run_left, cls = 0, 1.0
        while x < W:
            xi = int(x)
            if run_left <= 0:                         # c5 (audit: even carpet): runs of 3-8 crowns, one size class
                run_left = int(rng.integers(3, 9))     # per run (3 classes), open gaps between runs
                cls = float(rng.choice([0.7, 1.0, 1.45], p=[0.35, 0.4, 0.25]))
            if top[xi] > 0:
                h = s * rng.uniform(6.0, 9.5) * cls
                r = h * rng.uniform(0.7, 0.95)
                dr.ellipse([x - r, top[xi] - h * 0.8, x + r, top[xi] + h * 0.5], fill=col)
                if not nt and rng.random() < 0.6:
                    dr.ellipse([x - r * 0.2, top[xi] - h * 0.8, x + r * 0.9, top[xi] - h * 0.15], fill=lit)
            run_left -= 1
            x += s * rng.uniform(8, 14) * cls * (1 if run_left > 0 else rng.uniform(2.5, 5))
    # 3) Chagga homesteads on the upper foothill: banana groves around thatch and iron-roof houses
    hr = np.random.default_rng(61)
    rows1 = np.nonzero(m1.any(axis=1))[0]
    if len(rows1):
        for k in range(9):
            for _ in range(40):
                x = hr.uniform(0.04, 0.96) * W
                col_m = np.nonzero(m1[:, int(x)])[0]
                if len(col_m) < 30 * s:
                    continue
                yb = col_m.min() + (col_m.max() - col_m.min()) * hr.uniform(0.35, 0.85)
                break
            else:
                continue
            hb = s * hr.uniform(15, 20) * (0.8 + 0.4 * (yb / H - 0.72) / 0.1)
            for j in range(int(hr.integers(3, 6))):
                bx = x + hr.normal(0, hb * 1.3)
                by = yb + hr.normal(0, hb * 0.15) - hb * 0.1
                banana(dr, bx, by, hb * hr.uniform(0.85, 1.15), b, rng=hr, s=s)
            hx = x + hr.uniform(-0.5, 0.5) * hb
            if hr.random() < 0.5:
                round_hut(img, hx, yb + hb * 0.25, hb * 0.75, I, night=nt, s=s)
            else:
                iron_house(img, hx, yb + hb * 0.25, hb * 1.2, I, I["walls"][int(hr.integers(0, 4))], night=nt,
                           rng=hr, s=s, roof="rust" if hr.random() < 0.6 else "silver")
            for j in range(int(hr.integers(1, 4))):    # a few banana plants in front of the house
                bx = hx + hr.uniform(-1.4, 1.4) * hb
                banana(dr, bx, yb + hb * 0.45, hb * hr.uniform(0.8, 1.0), b, rng=hr, s=s)
    # 4) lower foothill (ochre-green): coffee plots and scattered acacias / grevillea shade trees
    m2 = masks[2]
    cr = np.random.default_rng(71)
    cof = I["coffee"]
    for k in range(7):
        for _ in range(40):
            x = cr.uniform(0.05, 0.95) * W
            col_m = np.nonzero(m2[:, int(x)])[0]
            if len(col_m) < 26 * s:
                continue
            break
        else:
            continue
        y0 = col_m.min() + 6 * s
        y1 = min(col_m.max(), y0 + cr.uniform(14, 22) * s)
        pw = cr.uniform(40, 80) * s
        coffee_rows(dr, x - pw / 2, x + pw / 2, y0, y1, cof, cr, s=s, slope=cr.uniform(-0.04, 0.04))
        for _ in range(int(cr.integers(1, 3))):
            acacia_a(dr, x + cr.uniform(-0.6, 0.6) * pw, y1 + cr.uniform(0, 6) * s, cr.uniform(18, 26) * s,
                     I["mango"], I["trunk"], rng=cr, s=s)
    rws = np.nonzero(m2.any(axis=1))[0]                 # merge slivers in the coffee plots too
    if len(rws):
        y0_, y1_ = int(rws.min()), int(rws.max()) + 1
        crop = img.crop((0, y0_, W, y1_)).filter(ImageFilter.ModeFilter(5))
        a3 = np.array(img.convert("RGB"))
        a3[y0_:y1_][m2[y0_:y1_]] = np.asarray(crop.convert("RGB"))[m2[y0_:y1_]]
        img = Image.fromarray(a3)
    return img


def plain_town(img, style, tod, s):
    """Moshi on the plain: a red-earth road from the foot to the town, house clusters stepping with ground rows
    under big shade trees, a church tower, acacias on the plain, people on the road."""
    W, H = img.size
    I = INK[tod]
    nt = tod == "night"
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(83)
    hz = 0.815 * H                                     # plain's horizon row for the size rule

    def ppm(y):
        return (y - hz) * 0.075

    # road: winding lens from the bank (x ~0.58) up to the town (x ~0.40, y 0.865), widening with nearness
    ys = np.linspace(0.866 * H, 0.95 * H, 30)
    cx = W * (0.41 + 0.17 * ((ys - ys[0]) / (ys[-1] - ys[0])) ** 1.4) + W * 0.012 * np.sin(ys / H * 60)
    hw = np.maximum(2.5 * s, ppm(ys) * 3.2)
    _p(dr, list(zip(cx - hw, ys)) + list(zip(cx[::-1] + hw[::-1], ys[::-1])), I["road"][0])
    _p(dr, list(zip(cx - hw * 0.6 + hw * 0.25, ys)) + list(zip(cx[::-1] + hw[::-1] * 0.55, ys[::-1])), I["road"][1])

    trees = []
    houses = []
    # clusters: (centre x frac, ground y frac, n houses, spread frac)
    for fx, fy, n, sp in [(0.30, 0.872, 5, 0.06), (0.44, 0.866, 7, 0.07), (0.62, 0.878, 5, 0.05),
                          (0.53, 0.902, 3, 0.04), (0.18, 0.89, 3, 0.035), (0.07, 0.912, 2, 0.02),
                          (0.80, 0.912, 3, 0.03)]:
        yb0 = fy * H
        for i in range(n):
            x = fx * W + rng.uniform(-1, 1) * sp * W
            yb = yb0 + rng.uniform(-0.006, 0.008) * H
            houses.append((yb, x, ppm(yb) * rng.uniform(9, 13)))
        for i in range(max(2, n // 2 + 1)):                # big shade trees behind and between the houses
            x = fx * W + rng.uniform(-1.1, 1.1) * sp * W
            yb = yb0 - rng.uniform(0.0, 0.006) * H
            kind = rng.choice(["mango", "mango", "rain", "flame", "jaca"])
            trees.append((yb, x, kind, ppm(yb) * rng.uniform(12, 17)))
    # plain acacias at the row scale
    for fx, fy in [(0.08, 0.862), (0.235, 0.858), (0.36, 0.905), (0.70, 0.897), (0.775, 0.868), (0.86, 0.884)]:
        trees.append((fy * H, fx * W, "acacia", ppm(fy * H) * rng.uniform(14, 18)))
    # draw far to near: trees behind houses of the same row first
    items = [(t[0] - 2, "tree", t) for t in trees] + [(hh[0], "house", hh) for hh in houses]
    items.sort(key=lambda z: z[0])
    church_done = False
    for _, kind, it in items:
        if kind == "tree":
            yb, x, sp_, w = it
            if sp_ == "acacia":
                acacia_a(dr, x, yb, w, I["acacia"], I["trunk"], rng=rng, s=s, shadow=I["shadow"] if not nt else None)
            elif sp_ == "rain":
                acacia_a(dr, x, yb, w * 1.15, I["mango"], I["trunk"], rng=rng, s=s, shadow=I["shadow"] if not nt else None)
            else:
                ramp = I[{"mango": "mango", "flame": "flame", "jaca": "jaca"}[sp_]]
                D.leaf_tree(dr, x, yb, w * 0.8, ramp, sun=SUN, rng=rng, s=s, trunk=I["trunk"],
                            shadow=I["shadow"] if not nt else None, tall=0.85)
        else:
            yb, x, w = it
            if not church_done and abs(x - 0.45 * W) < 0.05 * W:
                church(img, x, yb, ppm(yb) * 24, I, night=nt, s=s)
                church_done = True
                continue
            iron_house(img, x, yb, w, I, I["walls"][int(rng.integers(0, 4))], night=nt, rng=rng, s=s,
                       roof="rust" if rng.random() < 0.7 else "silver")
    # people on the road and by the houses
    for t in (0.25, 0.42, 0.6, 0.83):
        j = int(t * (len(ys) - 1))
        y = ys[j]
        h = max(7 * s, ppm(y) * 2.6)
        person(dr, cx[j] + rng.uniform(-0.5, 0.5) * hw[j], y, h, I["people"][int(rng.integers(0, 4))], I["skin"], s=s,
               load=I["thatch"][1] if rng.random() < 0.4 else None)
    return img


def near_acacias(img, style, tod, s):
    """The dark framing acacias of the near bank (Cardinaux: articulated silhouettes, a few lit accents)."""
    W, H = img.size
    I = INK[tod]
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(97)
    # the bank's edge: irregular clusters of grass tufts (blades >= 2.5 app px at the base) in the bank's lit ink,
    # so the dark band has a living top edge (reviewers: "flat dark bottom band"); its body stays calm
    a = np.asarray(img.convert("RGB"))
    bank = np.array(style["bank"], np.int16)
    is_bank = np.abs(a.astype(np.int16) - bank[None, None, :]).sum(axis=2) <= 8
    top = np.where(is_bank[int(0.9 * H):].any(axis=0), np.argmax(is_bank[int(0.9 * H):], axis=0) + int(0.9 * H), H)
    x = W * 0.01
    while x < W * 0.99:
        cl = int(rng.integers(3, 8))
        for k in range(cl):
            xi = int(np.clip(x, 0, W - 1))
            yb = top[xi] + s * rng.uniform(2, 5)
            h = s * rng.uniform(7, 13)
            for j in range(int(rng.integers(4, 7))):
                ang = rng.uniform(-0.6, 0.6)
                bw = s * rng.uniform(2.4, 3.2)
                tx, ty = x + math.sin(ang) * h, yb - math.cos(ang) * h * rng.uniform(0.7, 1.0)
                col = D.mix(style["bank"], I["near"][2], 0.55)
                _p(dr, [(x - bw + j * s * 0.5, yb), (tx, ty), (x + bw + j * s * 0.5, yb)], col)
            x += s * rng.uniform(5, 9)
        x += W * rng.uniform(0.05, 0.12)
    for x, w, yb in [(0.06, 0.19, 0.95), (0.165, 0.11, 0.946), (0.865, 0.23, 0.956), (0.965, 0.12, 0.95)]:
        acacia_a(dr, x * W, yb * H, w * W * 0.62, I["near"], I["near"][0], rng=rng, s=s)
    return img


def extras(style, tod, hour=None):
    base = K._base_extras(style)
    col, amt = style.get("heath", (None, 0))

    def full(img, sc, lab, ss, belt=True):
        s = grain.scale_of(img)
        if col is not None:                            # last evening's heath ink (kilimanjaro.py eve c2)
            a = np.asarray(img).astype(np.float32)
            h = np.nan_to_num(sc.h, nan=-1)
            m = ((lab >= 1) & (lab < T.SKY0) & (lab != T.WATER_L) & ((lab - 1) // (3 * T.NH) == T.GRASS)
                 & (h > 2600) & (h < 3700))
            a[m] = a[m] * (1 - amt) + np.array(col, np.float32) * amt
            img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
        # c5 (audit-c4: Kibo was flat planes, coarser than the town): Berann's calm fine detail on Kibo and its
        # shoulders from the DEM (lit rib crests, gully shade steps, sparse strata; moorland ribs below)
        from tlib import hero_a
        img = hero_a.hero_detail(img, sc, lab, style, box=(0.10, 0.30, 1.0, 0.615), dmin=15000.0, seed=9, snow_lit=True, rib_q=(18.0, 80.0),
                                 extra=(T.GRASS,), log=print)
        st = style if belt else dict(style, cloud_belt=False)
        img = K._base_extras(st)(img, sc, lab, ss)
        if belt:
            img = mid_marks(img, sc, style, tod, s)
        img = plain_town(img, style, tod, s)
        img = near_acacias(img, style, tod, s)
        return img

    if hour is None:
        return full

    def f(img, sc, lab, ss):
        from tlib import motion
        a = full(img.copy(), sc, lab, ss)
        b = full(img.copy(), sc, lab, ss, belt=False)
        mo = motion.Motion("kilimanjaro", hour)
        return motion.mark_diff(mo, "cloud-belt", a, b, dict(kind="puff", period_s=7.2), depth="hero",
                                inks=style["cloud"])
    return f


def main():
    t0 = time.time()
    sc = T.Scene("kilimanjaro", fov=K.FRAME["fov"], exag=K.EXAG, summit_x=K.FRAME["summit_x"], summit_y=0.36,
                 dmax_km=90, d0=40.0)
    sc.cast(2560, 1640)
    T.render(sc, DAY, K.LAND, (1280, 820), 2, f"{T.OUT}/kilimanjaro-h12.00-app.png", extras(DAY, "noon", hour="h12.00"))
    from tlib import print_a                           # c5: fold sub-9-px islands on Kibo's rows (hero detail AA)
    print_a.print_pass(f"{T.OUT}/kilimanjaro-h12.00-app.png", carpet=False, y_min=230, y_max=520)
    T.render(sc, NIGHT, K.LAND, (1280, 820), 2, f"{T.OUT}/kilimanjaro-h21.00-app.png", extras(NIGHT, "night", hour="h21.00"))
    print(f"app done {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
