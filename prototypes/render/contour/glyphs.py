"""Flat map-style glyphs (small pictograms) drawn in perspective on the contour scene.

Each glyph is drawn into its own 4x patch and downsampled (crisp anti-aliased edges, no blur), then
composited onto the supersampled image. Placement by lat/lon (real places, hidden when the terrain
in front occludes them) or by screen fraction (foreground props sitting on the terrain pixel).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from contour import project

UP = 4


def cluster(lat, lon, n, spread_m, kinds, seed=1, size=1.0):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        dy, dx = rng.normal(0, spread_m, 2)
        out.append(dict(kind=kinds[i % len(kinds)], lat=lat + dy / 111195.0,
                        lon=lon + dx / (111195.0 * math.cos(math.radians(lat))), size=size * rng.uniform(0.85, 1.15),
                        seed=int(rng.integers(1e6))))
    return out


# ---------------------------------------------------------------- shapes (coords in patch px)
def _P(d, pts, c):
    d.polygon([(float(x), float(y)) for x, y in pts], fill=tuple(int(v) for v in c))


def _R(d, x0, y0, x1, y1, c):
    d.rectangle([x0, y0, x1, y1], fill=tuple(int(v) for v in c))


def _E(d, x0, y0, x1, y1, c):
    d.ellipse([x0, y0, x1, y1], fill=tuple(int(v) for v in c))


def g_house_jp(d, x, y, s, st, rng):
    # c5: varied houses (width, wall height, roof pitch and colour, gable or hipped, some with an upper storey), so a
    # town never reads as one icon repeated in rows
    s = s * rng.uniform(0.82, 1.15)
    w = s * rng.uniform(1.05, 1.75)
    wh = s * rng.uniform(0.48, 0.7)
    rh = s * rng.uniform(0.3, 0.52)
    wall = st["g_wall"]
    if rng.random() < 0.3:                           # some timber/plaster walls one tone darker
        wall = tuple(int(v * 0.86) for v in wall)
    roofs = st["g_roof_jp"]
    roof = roofs[rng.integers(len(roofs))]
    _R(d, x - w / 2, y - wh, x + w / 2, y, wall)
    ov = s * 0.15
    top = y - wh - rh
    if rng.random() < 0.45:                          # hipped roof (short ridge)
        _P(d, [(x - w / 2 - ov, y - wh + s * 0.05), (x - w * 0.18, top), (x + w * 0.18, top),
               (x + w / 2 + ov, y - wh + s * 0.05)], roof)
    else:                                            # gable seen from the eaves side (long ridge)
        _P(d, [(x - w / 2 - ov, y - wh + s * 0.05), (x - w / 2 + rh * 0.55, top), (x + w / 2 - rh * 0.55, top),
               (x + w / 2 + ov, y - wh + s * 0.05)], roof)
    if w > s * 1.4 and rng.random() < 0.5:           # an upper storey on the wider houses
        uw = w * 0.5
        ux = x + rng.uniform(-0.15, 0.15) * w
        _R(d, ux - uw / 2, top - s * 0.32, ux + uw / 2, top + s * 0.05, wall)
        _P(d, [(ux - uw / 2 - ov * 0.8, top - s * 0.27), (ux - uw * 0.15, top - s * 0.32 - rh * 0.8),
               (ux + uw * 0.15, top - s * 0.32 - rh * 0.8), (ux + uw / 2 + ov * 0.8, top - s * 0.27)], roof)
    win = st["g_window"]
    nwin = 1 if w < s * 1.3 else 2
    for i in range(nwin):
        cx = x + (0 if nwin == 1 else (-0.22 if i == 0 else 0.22)) * w
        _R(d, cx - w * 0.08, y - wh * 0.7, cx + w * 0.08, y - wh * 0.32, win)


def g_torii(d, x, y, s, st, rng):
    c = st["g_torii"]
    w = s * 1.1
    _R(d, x - w * 0.36, y - s, x - w * 0.24, y, c)
    _R(d, x + w * 0.24, y - s, x + w * 0.36, y, c)
    _P(d, [(x - w * 0.62, y - s * 1.0), (x + w * 0.62, y - s * 1.0), (x + w * 0.56, y - s * 0.86), (x - w * 0.56, y - s * 0.86)], st.get("g_torii_top", (40, 30, 30)))
    _P(d, [(x - w * 0.6, y - s * 0.86), (x + w * 0.6, y - s * 0.86), (x + w * 0.52, y - s * 0.78), (x - w * 0.52, y - s * 0.78)], c)
    _R(d, x - w * 0.46, y - s * 0.66, x + w * 0.46, y - s * 0.58, c)


def g_pagoda(d, x, y, s, st, rng):
    c, r = st["g_torii"], st.get("g_pagoda_roof", (60, 44, 44))
    tiers = 5
    for i in range(tiers):
        yb = y - s * (0.2 * i)
        w = s * (0.55 - 0.06 * i)
        _R(d, x - w * 0.55, yb - s * 0.16, x + w * 0.55, yb, c)
        _P(d, [(x - w, yb - s * 0.13), (x + w, yb - s * 0.13), (x + w * 0.6, yb - s * 0.22), (x - w * 0.6, yb - s * 0.22)], r)
    _R(d, x - s * 0.02, y - s * 1.25, x + s * 0.02, y - s * 0.95, r)


def g_tree(d, x, y, s, st, rng, col=None):
    c = col or st["g_tree"][rng.integers(len(st["g_tree"]))]
    _R(d, x - s * 0.06, y - s * 0.4, x + s * 0.06, y, st["g_trunk"])
    _E(d, x - s * 0.36, y - s * 1.05, x + s * 0.36, y - s * 0.3, c)


def g_maple(d, x, y, s, st, rng):
    g_tree(d, x, y, s, st, rng, st["g_maple"][rng.integers(len(st["g_maple"]))])


def g_pine(d, x, y, s, st, rng, col=None):
    c = col or st["g_pine"]
    _R(d, x - s * 0.05, y - s * 0.2, x + s * 0.05, y, st["g_trunk"])
    _P(d, [(x, y - s * 1.2), (x + s * 0.3, y - s * 0.15), (x - s * 0.3, y - s * 0.15)], c)


def g_larch(d, x, y, s, st, rng):
    g_pine(d, x, y, s, st, rng, st["g_larch"][rng.integers(len(st["g_larch"]))])


def g_pampas(d, x, y, s, st, rng):
    c = st["g_pampas"]
    for i in range(5):
        a = math.radians(-30 + 15 * i + rng.uniform(-5, 5))
        L = s * rng.uniform(0.8, 1.1)
        tx, ty = x + math.sin(a) * L, y - math.cos(a) * L
        d.line([(x, y), (tx, ty)], fill=st["g_pampas_stem"], width=max(1, int(s * 0.04)))
        _E(d, tx - s * 0.06, ty - s * 0.16, tx + s * 0.06, ty + s * 0.05, c)


def g_boat(d, x, y, s, st, rng):
    w = s * 1.6
    _P(d, [(x - w / 2, y - s * 0.3), (x + w / 2, y - s * 0.3), (x + w * 0.38, y), (x - w * 0.38, y)], st["g_boat"])
    _R(d, x - w * 0.3, y - s * 0.38, x + w * 0.3, y - s * 0.3, st.get("g_boat_rim", (230, 220, 200)))


def g_chalet(d, x, y, s, st, rng):
    w = s * 1.1
    _R(d, x - w / 2, y - s * 0.25, x + w / 2, y, st["g_stone"])
    _R(d, x - w / 2, y - s * 0.75, x + w / 2, y - s * 0.25, st["g_timber"])
    _P(d, [(x - w * 0.62, y - s * 0.72), (x, y - s * 1.1), (x + w * 0.62, y - s * 0.72)], st["g_roof_ch"])
    win = st["g_window"]
    _R(d, x - w * 0.3, y - s * 0.6, x - w * 0.1, y - s * 0.42, win)
    _R(d, x + w * 0.1, y - s * 0.6, x + w * 0.3, y - s * 0.42, win)


def g_church(d, x, y, s, st, rng):
    w = s * 0.9
    _R(d, x - w / 2, y - s * 0.6, x + w / 2, y, st["g_wall"])
    _P(d, [(x - w * 0.6, y - s * 0.58), (x, y - s * 0.9), (x + w * 0.6, y - s * 0.58)], st["g_roof_ch"])
    _R(d, x + w * 0.25, y - s * 1.3, x + w * 0.55, y - s * 0.3, st["g_wall"])
    _P(d, [(x + w * 0.22, y - s * 1.3), (x + w * 0.4, y - s * 1.75), (x + w * 0.58, y - s * 1.3)], st["g_roof_ch"])


def g_flag(d, x, y, s, st, rng):
    _R(d, x - s * 0.03, y - s * 1.3, x + s * 0.03, y, st.get("g_pole", (200, 200, 200)))
    fx0, fy0, fs = x + s * 0.03, y - s * 1.3, s * 0.5
    _R(d, fx0, fy0, fx0 + fs, fy0 + fs, st.get("g_flag_red", (218, 41, 28)))
    a, b = fs * 0.2, fs * 0.4
    _R(d, fx0 + b, fy0 + a, fx0 + fs - b, fy0 + fs - a, st.get("g_flag_white", (255, 255, 255)))
    _R(d, fx0 + a, fy0 + b, fx0 + fs - a, fy0 + fs - b, st.get("g_flag_white", (255, 255, 255)))


def g_cow(d, x, y, s, st, rng, col=None, spots=True):
    c = col or st.get("g_cow", (120, 72, 48))
    w = s * 1.0
    _R(d, x - w * 0.4, y - s * 0.32, x - w * 0.32, y, c)
    _R(d, x + w * 0.28, y - s * 0.32, x + w * 0.36, y, c)
    _E(d, x - w * 0.5, y - s * 0.62, x + w * 0.45, y - s * 0.25, c)
    _E(d, x + w * 0.35, y - s * 0.7, x + w * 0.62, y - s * 0.42, c)


def g_yak(d, x, y, s, st, rng):
    c = st.get("g_yak", (52, 40, 36))
    g_cow(d, x, y, s, st, rng, c)
    _P(d, [(x - s * 0.5, y - s * 0.4), (x + s * 0.4, y - s * 0.4), (x + s * 0.3, y - s * 0.18), (x - s * 0.45, y - s * 0.18)], c)
    _R(d, x - s * 0.05, y - s * 0.72, x + s * 0.2, y - s * 0.58, st.get("g_yak_pack", (180, 40, 40)))


def g_acacia(d, x, y, s, st, rng):
    t = st["g_trunk"]
    d.line([(x, y), (x - s * 0.05, y - s * 0.6), (x - s * 0.35, y - s * 0.85)], fill=t, width=max(1, int(s * 0.07)))
    d.line([(x - s * 0.05, y - s * 0.6), (x + s * 0.3, y - s * 0.86)], fill=t, width=max(1, int(s * 0.07)))
    _E(d, x - s * 0.85, y - s * 1.05, x + s * 0.85, y - s * 0.78, st["g_acacia"])


def g_elephant(d, x, y, s, st, rng):
    c = st["g_elephant"]
    w = s * 1.3
    for xx in (-0.38, -0.2, 0.12, 0.3):
        _R(d, x + w * xx, y - s * 0.4, x + w * (xx + 0.11), y, c)
    _E(d, x - w * 0.45, y - s * 0.95, x + w * 0.45, y - s * 0.3, c)
    _E(d, x + w * 0.3, y - s * 1.0, x + w * 0.62, y - s * 0.55, c)
    d.line([(x + w * 0.58, y - s * 0.7), (x + w * 0.66, y - s * 0.3), (x + w * 0.7, y - s * 0.12)], fill=c, width=max(1, int(s * 0.1)))


def g_giraffe(d, x, y, s, st, rng):
    c = st["g_giraffe"]
    _R(d, x - s * 0.25, y - s * 0.5, x - s * 0.2, y, c)
    _R(d, x + s * 0.12, y - s * 0.5, x + s * 0.17, y, c)
    _E(d, x - s * 0.3, y - s * 0.72, x + s * 0.24, y - s * 0.46, c)
    _P(d, [(x + s * 0.1, y - s * 0.65), (x + s * 0.3, y - s * 1.5), (x + s * 0.38, y - s * 1.45), (x + s * 0.24, y - s * 0.6)], c)
    _E(d, x + s * 0.28, y - s * 1.6, x + s * 0.48, y - s * 1.46, c)


def g_zebra(d, x, y, s, st, rng):
    g_cow(d, x, y, s * 0.8, st, rng, st.get("g_zebra", (236, 232, 222)))
    k = st.get("g_zebra_stripe", (30, 30, 34))
    for i in range(4):
        xx = x - s * 0.3 + i * s * 0.14
        _R(d, xx, y - s * 0.48, xx + s * 0.04, y - s * 0.24, k)


def g_maasai(d, x, y, s, st, rng):
    _R(d, x - s * 0.06, y - s * 0.3, x - s * 0.01, y, st.get("g_skin", (70, 44, 34)))
    _R(d, x + s * 0.02, y - s * 0.3, x + s * 0.07, y, st.get("g_skin", (70, 44, 34)))
    _P(d, [(x - s * 0.12, y - s * 0.3), (x + s * 0.12, y - s * 0.3), (x + s * 0.09, y - s * 0.8), (x - s * 0.09, y - s * 0.8)], st.get("g_shuka", (200, 40, 36)))
    _E(d, x - s * 0.07, y - s * 0.95, x + s * 0.07, y - s * 0.8, st.get("g_skin", (70, 44, 34)))
    d.line([(x + s * 0.18, y), (x + s * 0.18, y - s * 1.15)], fill=st.get("g_trunk"), width=max(1, int(s * 0.03)))


def g_hut(d, x, y, s, st, rng):
    w = s * 1.0
    _R(d, x - w / 2, y - s * 0.45, x + w / 2, y, st.get("g_mud", (150, 96, 64)))
    _P(d, [(x - w * 0.62, y - s * 0.42), (x, y - s * 0.95), (x + w * 0.62, y - s * 0.42)], st.get("g_thatch", (196, 160, 90)))
    _R(d, x - w * 0.1, y - s * 0.3, x + w * 0.1, y, st["g_window"])


def g_stupa(d, x, y, s, st, rng):
    w = st.get("g_stupa", (244, 240, 230))
    _R(d, x - s * 0.6, y - s * 0.2, x + s * 0.6, y, w)
    _E(d, x - s * 0.45, y - s * 0.65, x + s * 0.45, y - s * 0.05, w)
    _R(d, x - s * 0.16, y - s * 0.85, x + s * 0.16, y - s * 0.55, w)
    _E(d, x - s * 0.1, y - s * 0.76, x - s * 0.02, y - s * 0.7, (40, 50, 110))
    _E(d, x + s * 0.02, y - s * 0.76, x + s * 0.1, y - s * 0.7, (40, 50, 110))
    _P(d, [(x - s * 0.12, y - s * 0.85), (x + s * 0.12, y - s * 0.85), (x, y - s * 1.35)], st.get("g_gold", (220, 170, 60)))


def g_lodge(d, x, y, s, st, rng):
    w = s * 1.4
    _R(d, x - w / 2, y - s * 0.55, x + w / 2, y, st["g_stone"])
    roof = st["g_roof_np"][rng.integers(len(st["g_roof_np"]))]
    _P(d, [(x - w * 0.56, y - s * 0.52), (x - w * 0.4, y - s * 0.8), (x + w * 0.4, y - s * 0.8), (x + w * 0.56, y - s * 0.52)], roof)
    for xx in (-0.3, 0.0, 0.25):
        _R(d, x + w * xx, y - s * 0.4, x + w * (xx + 0.1), y - s * 0.2, st["g_window"])


def g_cairn(d, x, y, s, st, rng):
    c = st["g_stone"]
    for i, w in enumerate((0.45, 0.35, 0.26, 0.17)):
        _E(d, x - s * w, y - s * (0.22 * i + 0.26), x + s * w, y - s * 0.22 * i, c)
    # prayer-flag strings fanning from a pole on the cairn
    _R(d, x - s * 0.02, y - s * 1.6, x + s * 0.02, y - s * 0.8, st["g_trunk"])
    cols = st.get("g_flag_cols", [(40, 90, 200), (240, 240, 236), (220, 50, 40), (60, 160, 80), (240, 200, 40)])
    for side in (-1, 1):
        cord = []
        for j in range(8):
            t = j / 7
            cord.append((x + side * s * 1.4 * t, y - s * 1.6 + s * 1.3 * t + s * 0.15 * math.sin(t * math.pi)))
        d.line(cord, fill=st.get("g_cord", (90, 80, 70)), width=max(1, int(s * 0.025)))
        for j in range(7):
            t = (j + 0.5) / 7
            fx = x + side * s * 1.4 * t
            fy = y - s * 1.6 + s * 1.3 * t + s * 0.15 * math.sin(t * math.pi)
            _R(d, fx - s * 0.06, fy, fx + s * 0.06, fy + s * 0.14, cols[j % 5])


def g_rhodo(d, x, y, s, st, rng):
    _E(d, x - s * 0.45, y - s * 0.55, x + s * 0.45, y, st.get("g_rhodo_leaf", (50, 90, 60)))
    for _ in range(5):
        fx, fy = x + rng.uniform(-0.3, 0.3) * s, y - rng.uniform(0.15, 0.45) * s
        _E(d, fx - s * 0.08, fy - s * 0.08, fx + s * 0.08, fy + s * 0.08, st.get("g_rhodo", (210, 50, 70)))


def g_train(d, x, y, s, st, rng):
    w = s * 2.2
    _R(d, x - w / 2, y - s * 0.6, x + w / 2, y - s * 0.08, st.get("g_train", (200, 40, 40)))
    for i in range(5):
        xx = x - w / 2 + w * (0.1 + 0.17 * i)
        _R(d, xx, y - s * 0.5, xx + w * 0.1, y - s * 0.32, st["g_window"])
    _R(d, x - w / 2, y - s * 0.08, x + w / 2, y, (40, 40, 44))


def g_banana(d, x, y, s, st, rng):
    """Banana plant: a short stem and broad drooping leaf blades (Chagga home gardens)."""
    t = st.get("g_banana_stem", (110, 120, 60))
    lf = st.get("g_banana", (70, 140, 60))
    lf2 = st.get("g_banana2", (100, 166, 70))
    _R(d, x - s * 0.05, y - s * 0.6, x + s * 0.05, y, t)
    for i, (ang, ln) in enumerate([(-2.6, 0.62), (-2.0, 0.55), (-1.15, 0.5), (-0.55, 0.6), (-0.15, 0.5)]):
        ang += rng.uniform(-0.12, 0.12)
        bx, by = x, y - s * 0.6
        ex, ey = bx + math.cos(ang) * s * ln, by + math.sin(ang) * s * ln * 0.9 + s * 0.12
        nx, ny = -math.sin(ang) * s * 0.09, math.cos(ang) * s * 0.09
        mx, my = (bx + ex) / 2, (by + ey) / 2 - s * 0.08
        _P(d, [(bx, by), (mx + nx, my + ny), (ex, ey), (mx - nx, my - ny)], lf if i % 2 else lf2)


def g_chagga(d, x, y, s, st, rng):
    """Chagga farm house: whitewashed or mud walls under a corrugated tin roof. c5: varied width, wall height, roof
    pitch and tin colour (new grey, rusted red-brown, painted blue/green), some with a lean-to."""
    s = s * rng.uniform(0.8, 1.15)
    w = s * rng.uniform(0.95, 1.7)
    wh = s * rng.uniform(0.42, 0.6)
    rh = s * rng.uniform(0.2, 0.36)
    walls = st.get("g_wall_tz", [(226, 214, 190), (176, 120, 84)])
    wall = walls[int(rng.integers(len(walls)))]
    tins = st.get("g_tins", [st.get("g_tin", (150, 156, 164))])
    tin = tins[int(rng.integers(len(tins)))]
    _R(d, x - w / 2, y - wh, x + w / 2, y, wall)
    _P(d, [(x - w * 0.6, y - wh + s * 0.02), (x - w * 0.42, y - wh - rh), (x + w * 0.42, y - wh - rh),
           (x + w * 0.6, y - wh + s * 0.02)], tin)
    if rng.random() < 0.35:                          # lean-to on one side
        sd = 1 if rng.random() < 0.5 else -1
        x0 = x + sd * w / 2
        x1 = x0 + sd * w * 0.45
        _R(d, min(x0, x1), y - wh * 0.7, max(x0, x1), y, wall)
        _P(d, [(x0, y - wh - s * 0.02), (x1 + sd * s * 0.06, y - wh * 0.62), (x0, y - wh * 0.62)], tin)
    _R(d, x - w * 0.08, y - wh * 0.64, x + w * 0.08, y, st["g_window"])


def g_gompa(d, x, y, s, st, rng):
    """Tengboche gompa: whitewashed base, maroon upper storey, gold-trimmed hipped roof with a finial."""
    w = s * 1.6
    _R(d, x - w / 2, y - s * 0.55, x + w / 2, y, st.get("g_whitewash", (242, 238, 228)))
    _R(d, x - w * 0.42, y - s * 0.9, x + w * 0.42, y - s * 0.55, st.get("g_maroon", (130, 40, 40)))
    _P(d, [(x - w * 0.55, y - s * 0.88), (x - w * 0.3, y - s * 1.12), (x + w * 0.3, y - s * 1.12),
           (x + w * 0.55, y - s * 0.88)], st.get("g_roof_gompa", (190, 60, 40)))
    _R(d, x - w * 0.32, y - s * 1.14, x + w * 0.32, y - s * 1.09, st.get("g_gold", (220, 170, 60)))
    _P(d, [(x - s * 0.06, y - s * 1.12), (x + s * 0.06, y - s * 1.12), (x, y - s * 1.42)], st.get("g_gold", (220, 170, 60)))
    for xx in (-0.3, -0.1, 0.1, 0.3):
        _R(d, x + w * xx - s * 0.04, y - s * 0.8, x + w * xx + s * 0.04, y - s * 0.66, st["g_window"])
    _R(d, x - s * 0.1, y - s * 0.35, x + s * 0.1, y, st.get("g_door", (120, 40, 36)))


def g_flagline(d, x, y, s, st, rng):
    """Two wooden poles with a sagging string of prayer flags (lung-ta order) between them."""
    t = st["g_trunk"]
    w = s * 1.6
    _R(d, x - w / 2 - s * 0.02, y - s * 1.3, x - w / 2 + s * 0.02, y, t)
    _R(d, x + w / 2 - s * 0.02, y - s * 1.1, x + w / 2 + s * 0.02, y, t)
    cols = st.get("g_flag_cols", [(40, 90, 200), (240, 240, 236), (220, 50, 40), (60, 160, 80), (240, 200, 40)])
    pts = []
    for j in range(11):
        u = j / 10
        pts.append((x - w / 2 + w * u, y - s * 1.3 + s * 0.2 * u - s * 0.25 * math.sin(math.pi * u)))
    d.line(pts, fill=st.get("g_cord", (90, 80, 70)), width=max(1, int(s * 0.025)))
    for j in range(1, 10):
        fx, fy = pts[j]
        _R(d, fx - s * 0.05, fy, fx + s * 0.05, fy + s * 0.13, cols[j % 5])


def g_protea(d, x, y, s, st, rng):
    """King protea shrub: grey-green leaves and a big pink cup flower with a pale crown."""
    _E(d, x - s * 0.45, y - s * 0.45, x + s * 0.45, y, st.get("g_protea_leaf", (110, 130, 100)))
    for fx in (-0.18, 0.2):
        cx, cy = x + s * fx, y - s * 0.5
        _P(d, [(cx - s * 0.2, cy - s * 0.25), (cx - s * 0.12, cy + s * 0.08), (cx + s * 0.12, cy + s * 0.08),
               (cx + s * 0.2, cy - s * 0.25), (cx + s * 0.08, cy - s * 0.12), (cx, cy - s * 0.28),
               (cx - s * 0.08, cy - s * 0.12)], st.get("g_protea", (226, 120, 150)))
        _E(d, cx - s * 0.08, cy - s * 0.12, cx + s * 0.08, cy + s * 0.02, st.get("g_protea_core", (246, 226, 214)))


def g_deer(d, x, y, s, st, rng):
    """Mule deer: tawny body on thin legs, raised neck, big ears, pale rump."""
    c = st.get("g_deer", (150, 110, 74))
    w = s * 0.9
    for lx in (-0.32, -0.22, 0.2, 0.3):
        _R(d, x + w * lx - s * 0.025, y - s * 0.42, x + w * lx + s * 0.025, y, c)
    _E(d, x - w * 0.42, y - s * 0.68, x + w * 0.38, y - s * 0.36, c)
    _E(d, x - w * 0.48, y - s * 0.62, x - w * 0.3, y - s * 0.44, st.get("g_deer_rump", (226, 214, 196)))
    _P(d, [(x + w * 0.22, y - s * 0.6), (x + w * 0.32, y - s * 0.98), (x + w * 0.42, y - s * 0.96), (x + w * 0.38, y - s * 0.55)], c)
    _E(d, x + w * 0.3, y - s * 1.06, x + w * 0.56, y - s * 0.9, c)
    _P(d, [(x + w * 0.3, y - s * 1.0), (x + w * 0.18, y - s * 1.16), (x + w * 0.34, y - s * 1.06)], c)


def g_oak(d, x, y, s, st, rng):
    """California black oak: a broad, lobed crown on a short stout trunk."""
    c = st.get("g_oak", (88, 120, 60))
    _R(d, x - s * 0.07, y - s * 0.45, x + s * 0.07, y, st["g_trunk"])
    for ox, oy, r in ((-0.28, -0.62, 0.3), (0.26, -0.64, 0.32), (0.0, -0.86, 0.34), (-0.05, -0.55, 0.3)):
        _E(d, x + s * (ox - r), y + s * (oy - r * 0.8), x + s * (ox + r), y + s * (oy + r * 0.8), c)


def g_usflag(d, x, y, s, st, rng):
    """US flag on a pole (park ranger station): flat red/white stripes and a blue canton, no stars at this size."""
    _R(d, x - s * 0.03, y - s * 1.5, x + s * 0.03, y, st.get("g_pole", (200, 200, 200)))
    fx0, fy0, fw, fh = x + s * 0.03, y - s * 1.5, s * 0.75, s * 0.42
    red, white = st.get("g_flag_red", (190, 40, 50)), st.get("g_flag_white", (250, 250, 250))
    for i in range(5):
        _R(d, fx0, fy0 + fh * i / 5, fx0 + fw, fy0 + fh * (i + 1) / 5, red if i % 2 == 0 else white)
    _R(d, fx0, fy0, fx0 + fw * 0.42, fy0 + fh * 0.6, st.get("g_flag_blue", (40, 56, 120)))


SHAPES = {k[2:]: v for k, v in globals().items() if k.startswith("g_")}


def draw_glyphs(img, sc, st, ss, glyphs, terr, wat=None):
    W, H = img.size
    base = img.convert("RGBA")
    shadow = st.get("g_shadow", (0, 0, 0, 60))
    for g in glyphs:
        if "lat" in g:
            x, y, d = project(sc, g["lat"], g["lon"])
            xi, yi = int(x), int(y)
            if not (0 <= xi < W and 0 <= yi < H):
                continue
            if g.get("check", True):
                # visible only if the terrain at that pixel is (about) the same place
                yy = min(H - 1, yi + 1)
                dd = sc.dist[yy, xi]
                if np.isnan(dd) or abs(dd - d) > 0.25 * d + 150:
                    continue
            sz = g.get("size", 1.0) * st.get("g_size", 14) * float(np.clip((st.get("g_ref_m", 4000) / d) ** 0.5, 0.45, 1.8))
        else:
            x, y = g["fx"] * W, g["fy"] * H
            sz = g.get("size", 1.0) * st.get("g_size", 14) * 2.0
            xi, yi = int(x), int(y)
            if g.get("check", True) and not terr[min(H - 1, yi), min(W - 1, xi)]:
                continue
        if wat is not None and g.get("check", True):
            on_w = bool(wat[min(H - 1, yi + 1), min(W - 1, max(0, xi))])
            if on_w != (g["kind"] == "boat"):
                continue
        s = sz * ss / 2.0 * 2.0
        box = int(s * 3.6) + 4
        P = Image.new("RGBA", (box * UP, box * UP), (0, 0, 0, 0))
        dd_ = ImageDraw.Draw(P)
        cx, by = box * UP / 2, box * UP * 0.8
        rng = np.random.default_rng(g.get("seed", 1))
        if g.get("shadow", True):
            dd_.ellipse([cx - s * UP * 0.6, by - s * UP * 0.06, cx + s * UP * 0.6, by + s * UP * 0.08], fill=shadow)
        SHAPES[g["kind"]](dd_, cx, by, s * UP, st, rng)
        P = P.resize((box, box), Image.LANCZOS)
        base.alpha_composite(P, (int(x - box / 2), int(y - box * 0.8)))
    return base.convert("RGB")
