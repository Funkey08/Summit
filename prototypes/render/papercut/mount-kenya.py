"""Mount Kenya up the Mackinder Valley as a paper-cut diorama. Usage: python mount-kenya.py <noon> <night> <wallpaper>

From references/mount-kenya/notes.md and ref-1.jpg: Batian and Nelion as jagged twin rock towers split by the Gate of
the Mists, Point Lenana and Point Thomson lower on the left, snow dusting the ledges and the Lewis Glacier under them,
a long grey-brown scree slope sweeping down to the valley head; the U-shaped Mackinder Valley with green walls and
crags on both sides, a winding stream, giant groundsels (fat shaggy stems, upright cabbage rosettes), lobelias,
silver Helichrysum bushes, a lichen boulder with a rock hyrax, Shipton's Camp (stone hut, green tin roof, tents),
porters with loads and the Kenya flag. Night: moon, stars, hut windows, tents and a headlamp line up the scree
(climbers leave for Point Lenana before dawn).
"""
import math
import random
import sys
import time

import numpy as np

from paper import Scene, W, H, band, circle, cloud, crescent, rect, scallop, wavy
from everest import runs, slope_shade, smooth

NOON = dict(
    sky0="#e6eef0", sky1="#c6dcea", sky2="#9fc3e0", sun="#fae3a0", sun2="#f6d27e", cloud="#fbfaf4", cloud2="#e3e8ee",
    rock="#5d5458", rock_lit="#8c7f7a", rock_sh="#433d45", snow="#f6f8fa", snow_sh="#cfd9e6",
    scree="#a99a8c", scree2="#938577", scree3="#bdb0a0",
    wall_l="#6f7a48", wall_l2="#5c6740", wall_r="#97a05a", wall_r2="#828c4c", crag="#5e5850", crag_r="#7d7466",
    floor="#a7aa62", floor2="#8f9550", near_l="#4f5a34", near_r="#6c7a3c", fg="#5c6a34", fg2="#4c5a2c",
    stream="#cfe3ee", stream2="#a9cbe0", tussock="#c0ae62", tussock2="#9a9448",
    stem="#5a4a3c", stem2="#7a6650", rosette="#7f9a52", rosette2="#5f7a3e", rosette3="#a8c070",
    lobelia="#8a9a62", lobelia2="#5f6f46", heli="#c9d1c4", heli2="#a6b2a4",
    boulder="#8e8a84", boulder2="#6f6b66", lichen="#c48a3a",
    hut="#a39a8c", hut2="#8a8274", roof="#3f6a4a", window="#3a3430", tent="#e0a030", tent2="#2f63b8", tent3="#3f9a55",
    person="#2f3440", jacket="#d0452f", jacket2="#3f9a55", load="#c9a24a",
    k_black="#1c1c1c", k_red="#bb2a2a", k_green="#2f7a3a", k_white="#f4f2ec", pole="#5a4a3c", hyrax="#7a6450",
    lamp="#5f6672", bird="#2a2a30", bird2="#d04030",
    shadow=(22, 30, 58), shadow_alpha=80,
)
NIGHT = dict(NOON,
    sky0="#33406f", sky1="#283462", sky2="#1d2650", sun="#f4e8c2", sun2="#f4e8c2", cloud="#46527e", cloud2="#3a4572",
    rock="#262a46", rock_lit="#3a4064", rock_sh="#1c1f36", snow="#c4d0ea", snow_sh="#8e9cc4",
    scree="#3c3f58", scree2="#33364e", scree3="#45486a",
    wall_l="#1e2530", wall_l2="#1a2029", wall_r="#283244", wall_r2="#232c3c", crag="#1a1c26", crag_r="#22252f",
    floor="#232a34", floor2="#1e242c", near_l="#141820", near_r="#181d26", fg="#12161c", fg2="#0e1116",
    stream="#7d8cb8", stream2="#5c6a98", tussock="#2a3038", tussock2="#232830",
    stem="#141214", stem2="#1e1c1e", rosette="#1c2620", rosette2="#151d18", rosette3="#26322a",
    lobelia="#1e2620", lobelia2="#161c16", heli="#3a4258", heli2="#2c3346",
    boulder="#2e3040", boulder2="#23252f", lichen="#3a3430",
    hut="#3a3a48", hut2="#30303c", roof="#1a2620", window="#f5c75a", tent="#f5c75a", tent2="#e8b04a", tent3="#d9a040",
    person="#0f1014", jacket="#5c2530", jacket2="#244034", load="#4a4028",
    k_black="#0c0c0c", k_red="#4a1a1e", k_green="#1a3020", k_white="#6a6a72", pole="#121216", hyrax="#1c1816",
    lamp="#f5c75a", bird="#0f1014", bird2="#3a1a1e",
    shadow=(4, 6, 16), shadow_alpha=120,
)
DAWN = dict(NOON,
    sky0="#f9dcb2", sky1="#eebfae", sky2="#a9a6cf", sun="#fff3d6", sun2="#ffdc9e", cloud="#ffe8da", cloud2="#f2cfc8",
    rock="#7a5a5e", rock_lit="#c08470", rock_sh="#5a4452", snow="#ffe6d2", snow_sh="#e8c0c2",
    scree="#c4a696", scree2="#ad9282", scree3="#d6bba6",
    wall_l="#6a6a4c", wall_l2="#5a5a44", wall_r="#a8a060", wall_r2="#928a52",
    shadow=(40, 22, 48))

MOON = (1150.0, 92.0)
SUMMIT = (800.0, 128.0)


def towers(n=1200):
    # traced from ref-1 (Mackinder Valley): Lenana/Thomson left, Nelion and Batian as twin towers, Point John,
    # then the long right shoulder; summit at 62% of the width
    pts = [(-20, 520), (200, 470), (330, 412), (420, 352), (470, 318), (515, 286), (540, 268), (556, 262), (570, 270),
           (596, 288), (622, 270), (640, 250), (658, 246), (672, 232), (690, 214), (704, 196), (716, 184), (728, 166),
           (738, 158), (748, 148), (758, 154), (768, 170), (776, 176), (784, 160), (792, 140), (800, 128), (810, 132),
           (820, 150), (828, 166), (840, 172), (852, 196), (866, 206), (878, 200), (890, 214), (904, 236), (930, 252),
           (970, 270), (1020, 292), (1080, 318), (1150, 340), (1220, 356), (1300, 366)]
    xs = np.array([p[0] for p in pts], float)
    ys = np.array([p[1] for p in pts], float)
    nx = np.linspace(-20, W + 20, n)
    return nx, smooth(np.interp(nx, xs, ys), 3)


def facet(sc, apex, left, foot, col):
    """A lit facet: summit point, a point down the left crest, and a foot on the base, cut as one card."""
    sc.add([apex, left, foot], col)


def groundsel(sc, x, y, h, p, seed=0, branches=2):
    """Giant groundsel: fat shaggy brown columns (dead-leaf skirt) topped by upright domed cabbage rosettes."""
    rnd = random.Random(seed)
    w = h * 0.085
    fork = y - h * 0.38
    tops = [(x, y - h)]
    for b in range(branches - 1):
        dx = (b + 1) * h * 0.22 * (1 if b % 2 == 0 else -1)
        tops.append((x + dx, y - h * rnd.uniform(0.7, 0.84)))
    stems = []
    # main column with a ragged (shaggy) outline
    left, right = [], []
    steps = max(6, int(h / 9))
    for i in range(steps + 1):
        t = i / steps
        yy = y - (h - w) * t
        j = (1.0 if i % 2 else 0.55) * w * 0.28
        left.append((x - w - j, yy))
        right.append((x + w + j, yy))
    stems.append(left + right[::-1])
    for tx, ty in tops[1:]:
        s = 1 if tx > x else -1
        stems.append([(x, fork - w * 0.7), (tx - s * w * 0.9, fork - w * 0.7), (tx - s * w * 0.95, ty + w),
                      (tx + s * w * 0.95, ty + w), (tx + s * w * 0.95, fork + w * 1.0), (x, fork + w * 1.0)])
    sc.add(stems, p["stem"], sh=2)
    # skirt texture: short pale chevrons down each column (dead leaves)
    marks = []
    for tx, ty in tops:
        top_y = ty + w * 1.5
        bot_y = y - h * 0.05 if tx == x else fork
        k = top_y + 6
        while k < bot_y - 4:
            marks.append([(tx - w * 0.7, k), (tx, k + w * 0.55), (tx + w * 0.7, k), (tx, k + w * 0.25)])
            k += max(5.0, w * 1.15)
    sc.add(marks, p["stem2"])
    # rosettes: an upright cup of pointed leaves, dark outer ring, lit inner dome
    outer, inner, core = [], [], []
    for tx, ty in tops:
        rw = w * 2.1
        pts = []
        n = 11
        for i in range(n + 1):
            a = math.pi + math.pi * i / n
            r = rw * (1.0 if i % 2 == 0 else 0.72)
            pts.append((tx + r * math.cos(a), ty + w * 0.6 + r * 0.95 * math.sin(a)))
        pts += [(tx + rw * 0.75, ty + w * 1.4), (tx - rw * 0.75, ty + w * 1.4)]
        outer.append(pts)
        pts = []
        for i in range(9 + 1):
            a = math.pi + math.pi * i / 9
            r = rw * (0.68 if i % 2 == 0 else 0.5)
            pts.append((tx + r * math.cos(a), ty + w * 0.3 + r * 0.95 * math.sin(a)))
        pts += [(tx + rw * 0.5, ty + w * 0.9), (tx - rw * 0.5, ty + w * 0.9)]
        inner.append(pts)
        core.append(circle(tx, ty - rw * 0.05, rw * 0.22, n=14, ry=rw * 0.2))
    sc.add(outer, p["rosette2"], sh=2)
    sc.add(inner, p["rosette"], sh=1)
    sc.add(core, p["rosette3"])


def lobelia(sc, x, y, h, p):
    w = h * 0.13
    body = [(x - w, y), (x - w * 1.05, y - h * 0.6), (x - w * 0.7, y - h * 0.9), (x, y - h), (x + w * 0.7, y - h * 0.9),
            (x + w * 1.05, y - h * 0.6), (x + w, y)]
    sc.add(body, p["lobelia2"], sh=1.8)
    sc.add([[(x - w * 0.6, y - h * (0.16 + 0.16 * k)), (x, y - h * (0.25 + 0.16 * k)), (x + w * 0.6, y - h * (0.16 + 0.16 * k)),
             (x, y - h * (0.2 + 0.16 * k))] for k in range(5)], p["lobelia"])


def helichrysum(sc, x, y, r, p, seed):
    rnd = random.Random(seed)
    sc.add(scallop(x, y - r * 0.45, r, r * 0.55, lobes=9, phase=rnd.random() * 3, depth=0.22), p["heli2"], sh=1.5)
    sc.add(scallop(x - r * 0.15, y - r * 0.6, r * 0.7, r * 0.38, lobes=7, phase=rnd.random() * 3, depth=0.25), p["heli"])


def person(sc, x, y, k, p, col, load=False):
    sc.add([rect(x - 2.6 * k, y - 12 * k, x - 0.6 * k, y), rect(x + 0.6 * k, y - 12 * k, x + 2.6 * k, y),
            circle(x, y - 27 * k, 3.6 * k, n=16)], p["person"], sh=2)
    sc.add([(x - 5 * k, y - 23 * k), (x + 5 * k, y - 23 * k), (x + 5.5 * k, y - 11 * k), (x - 5.5 * k, y - 11 * k)], p[col], sh=2)
    if load:
        sc.add(rect(x - 6 * k, y - 37 * k, x + 6 * k, y - 29.5 * k), p["load"], sh=1.5)


def tent(sc, x, y, s, col, p):
    sc.add([(x - s, y), (x - s * 0.15, y - s * 0.95), (x + s * 0.15, y - s * 0.95), (x + s, y)], p[col], sh=1.8)


def wall_crags(sc, xs, top, items, col, lit=None):
    """Crag outcrops on a valley wall: short angular rock cards seated in the slope (x centre, depth below the
    wall top, width, height), each with a flat lit top facet when `lit` is given."""
    cr, tops = [], []
    for cx, off, w, h in items:
        yt = float(np.interp(cx, xs, top)) + off
        sl = float(np.interp(cx + w / 2, xs, top) - np.interp(cx - w / 2, xs, top)) / w
        x0, x1 = cx - w / 2, cx + w / 2
        y0, y1 = yt - sl * w / 2, yt + sl * w / 2
        cr.append([(x0, y0 + h * 0.5), (x0 + w * 0.12, y0), (x0 + w * 0.55, y0 + sl * w * 0.05 - h * 0.1),
                   (x1 - w * 0.1, y1), (x1, y1 + h * 0.6), (x1 - w * 0.3, y1 + h), (x0 + w * 0.35, y0 + h * 1.05)])
        tops.append([(x0 + w * 0.12, y0), (x0 + w * 0.55, y0 + sl * w * 0.05 - h * 0.1), (x1 - w * 0.1, y1),
                     (x1 - w * 0.2, y1 + h * 0.28), (x0 + w * 0.2, y0 + h * 0.3)])
    sc.add(cr, col, sh=1.8)
    if lit:
        sc.add(tops, lit)


def tuft(x, y, h, seed):
    """A tussock tuft: a small fan of pointed grass blades (cut as one piece)."""
    rnd = random.Random(seed)
    pts = [(x - h * 0.45, y)]
    n = 5
    for i in range(n):
        a = math.pi * (0.2 + 0.6 * i / (n - 1)) + rnd.uniform(-0.08, 0.08)
        L = h * rnd.uniform(0.75, 1.0)
        bx_ = x - h * 0.3 + h * 0.6 * i / (n - 1)
        pts += [(bx_ - h * 0.06, y - h * 0.25), (x + math.cos(a) * L * -1, y - math.sin(a) * L), (bx_ + h * 0.06, y - h * 0.25)]
    pts.append((x + h * 0.45, y))
    return pts


def build(p, night, dawn=False):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 290, 6, 1.1, seed=181)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 130, 7, 1.5, phase=2.0, seed=183)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        sc.add(crescent(MOON[0], MOON[1], 30, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(43)
        stars = []
        for i in range(80):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 300)
            if sx < 560 and sy < 240 and rnd.random() < 0.7:
                continue
            if math.hypot(sx - MOON[0], sy - MOON[1]) < 60 or (sy > 110 and 480 < sx < 1100):
                continue
            r = rnd.uniform(1.4, 2.8)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    elif dawn:
        # low sun glowing over the right shoulder (half hidden by it), stepped glow rings
        sc.add(circle(1120, 318, 110, n=90), p["sky1"])
        sc.add(circle(1120, 318, 78, n=90), p["cloud2"])
        sc.add(circle(1120, 318, 48, n=72), p["sun2"], sh=2)
        sc.add(circle(1120, 318, 34, n=60), p["sun"])
    else:
        sc.add(circle(1180, 92, 28), p["sun"], sh=3.5)
        sc.add(circle(1180, 92, 19), p["sun2"], sh=1.5)
    # afternoon cloud banks behind the towers (photo: mist rising round the peak)
    sc.add([cloud(1010, 232, 300, 50, seed=3, n=6), cloud(560, 262, 220, 38, seed=5, n=5)], p["cloud2"], sh=2.5, sha=40)
    sc.add([cloud(1060, 248, 230, 34, seed=7, n=5), cloud(520, 272, 150, 26, seed=9, n=4)], p["cloud"], sh=2, sha=40)

    # ---- the massif: dark rock card, lit facets on the sun side of each tower, shade strips, snow on the ledges
    tx, ty = towers()
    sc.add(band(tx, ty, 640.0), p["rock"], sh=4.5)
    base = 430.0
    for apex, left, foot in (((800, 128), (744, 150), (700, 300)), ((748, 148), (706, 194), (660, 290)),
                             ((640, 250), (600, 286), (585, 320)), ((556, 262), (520, 284), (500, 340)),
                             ((878, 200), (858, 198), (850, 300))):
        facet(sc, apex, left, foot, p["rock_lit"])
    sc.add([(800, 128), (700, 300), (760, 330), (812, 250)], p["rock_lit"])
    slope_shade(sc, tx, ty, 70, p["rock_sh"], thresh=0.45)
    # snow: a thin mantle on the upper crests plus a few ledges and the Lewis Glacier under Nelion
    m = ty < 300
    sn = []
    for r in runs(m):
        d = 7 + 4 * np.sin(tx[r] / 11.0) ** 2
        sn.append(band(tx[r], ty[r] + 1, ty[r] + d))
    sc.add(sn, p["snow"], sh=1.2)
    rnd = random.Random(201)
    ledges = []
    for cx, cy in ((724, 206), (812, 180), (760, 244), (690, 252), (842, 232)):
        cx += rnd.uniform(-4, 4)
        w = rnd.uniform(16, 24)
        tilt = rnd.uniform(-0.25, 0.1)
        ledges.append([(cx - w, cy + w * tilt), (cx + w * 0.2, cy - 3 + w * tilt * 0.3), (cx + w, cy - w * tilt),
                       (cx + w * 0.5, cy + 4), (cx - w * 0.6, cy + 5 + w * tilt)])
    sc.add(ledges, p["snow"], sh=1)
    lew = [(610, 304), (650, 292), (700, 300), (730, 312), (712, 322), (668, 324), (626, 320)]
    sc.add(lew, p["snow"], sh=1.5)
    sc.add([(650, 312), (700, 306), (724, 314), (708, 321), (664, 322)], p["snow_sh"])
    # ---- scree slope sweeping down from the towers to the valley head, with broad fans
    st = np.maximum(smooth(ty, 181) + 120, ty + 60)
    st = st + 8 * np.sin(tx / 37.0)
    sc.add(band(tx, st, 640.0), p["scree"], sh=3)
    # (no pale scree fans: two straight fans read as spotlight beams)
    sc.add([(600, 500), (640, 440), (700, 410), (780, 400), (860, 420), (930, 470), (960, 500)], p["scree2"], sh=1.5)
    # ---- valley floor (far): pale meadow at the valley head
    fx_, fy_ = wavy(-20, W + 20, 486, 4, 1.4, seed=203)
    sc.add(band(fx_, fy_, H + 20), p["floor"], sh=3)
    # ---- valley walls: right wall lit, left wall in shade, each with crag bands; then nearer spurs
    rx = np.linspace(560, W + 20, 400)
    rtop = 500 - 230 * (np.maximum(rx - 600, 0) / 700.0) ** 0.8 + 6 * np.sin(rx / 23.0) + 3 * np.sin(rx / 7.0)
    rtop = rtop + 0.006 * np.maximum(800 - rx, 0) ** 2
    rtop = np.minimum(rtop, 700)
    sc.add(band(rx, rtop, np.full_like(rx, 700.0)), p["wall_r"], sh=3.5)
    wall_crags(sc, rx, rtop, ((1180, 22, 120, 26), (1060, 30, 90, 20), (1230, 96, 90, 24), (1120, 120, 70, 18),
                              (960, 50, 60, 14)), p["crag_r"], p["wall_r2"])
    lx = np.linspace(-20, 760, 400)
    ltop = 300 + 196 * ((lx + 20) / 660.0) ** 1.25 + 7 * np.sin(lx / 19.0) + 3 * np.sin(lx / 6.5)
    ltop = ltop + 0.012 * np.maximum(lx - 500, 0) ** 2
    ltop = np.minimum(ltop, 720)
    sc.add(band(lx, ltop, np.full_like(lx, 720.0)), p["wall_l"], sh=3.5)
    slope_shade(sc, lx, ltop, 40, p["wall_l2"], thresh=0.5)
    wall_crags(sc, lx, ltop, ((60, 24, 110, 30), (200, 34, 120, 26), (330, 30, 90, 22), (110, 110, 100, 24),
                              (270, 120, 80, 20), (420, 40, 60, 16)), p["crag"], p["wall_l2"])
    # winding stream from the valley head down the floor
    sy = np.linspace(498, 690, 60)
    sxc = 700 - (sy - 498) * 0.55 + 26 * np.sin((sy - 498) / 34.0)
    wid = 2 + (sy - 498) / 30.0
    sc.add(list(zip(sxc - wid, sy)) + list(zip((sxc + wid)[::-1], sy[::-1])), p["stream2"])
    sc.add(list(zip(sxc - wid * 0.45, sy)) + list(zip((sxc + wid * 0.45)[::-1], sy[::-1])), p["stream"])
    # mid floor tussocks
    rnd = random.Random(193)
    tus = []
    for i in range(40):
        x, y = rnd.uniform(420, 1100), rnd.uniform(520, 600)
        tus.append(tuft(x, y, 7 + (y - 520) * 0.08 + rnd.uniform(0, 3), i))
    sc.add(tus, p["tussock2"], sh=0.8)
    # far groundsels on the valley floor (small, first depth band)
    for x, y, h, b, sd in ((520, 560, 34, 2, 21), (556, 566, 26, 1, 22), (980, 552, 30, 2, 23), (1020, 548, 22, 1, 24),
                           (880, 580, 30, 2, 25), (760, 600, 36, 3, 26)):
        groundsel(sc, x, y, h, p, seed=sd, branches=b)
    # Shipton's Camp: stone hut with a green tin roof, tents, a Kenya flag
    hx0, hy0 = 870.0, 612.0
    sc.add(rect(hx0, hy0 - 32, hx0 + 104, hy0), p["hut"], sh=2.5)
    sc.add(rect(hx0 + 104, hy0 - 32, hx0 + 124, hy0), p["hut2"], sh=1)
    sc.add([(hx0 - 5, hy0 - 31), (hx0 + 18, hy0 - 52), (hx0 + 110, hy0 - 52), (hx0 + 128, hy0 - 31)], p["roof"], sh=2.5)
    sc.add([rect(hx0 + 12 + i * 22, hy0 - 24, hx0 + 22 + i * 22, hy0 - 13) for i in range(4)], p["window"])
    sc.add(rect(hx0 + 98, hy0 - 22, hx0 + 108, hy0), p["window"])
    for i, (x, c) in enumerate(((1010, "tent"), (1046, "tent2"), (1086, "tent3"), (1124, "tent"))):
        tent(sc, x, hy0 + 2 + i * 2, 15, c, p)
    fx0 = 852.0
    sc.add(rect(fx0 - 1.5, hy0 - 96, fx0 + 1.5, hy0), p["pole"], sh=1.5)
    fw, fh = 42.0, 28.0
    fy0 = hy0 - 96
    sc.add(rect(fx0 + 1.5, fy0, fx0 + 1.5 + fw, fy0 + fh), p["k_white"], sh=1.5)
    sc.add(rect(fx0 + 1.5, fy0, fx0 + 1.5 + fw, fy0 + fh * 0.3), p["k_black"])
    sc.add(rect(fx0 + 1.5, fy0 + fh * 0.36, fx0 + 1.5 + fw, fy0 + fh * 0.64), p["k_red"])
    sc.add(rect(fx0 + 1.5, fy0 + fh * 0.7, fx0 + 1.5 + fw, fy0 + fh), p["k_green"])
    # ---- nearer spurs framing the U of the valley
    nx = np.linspace(-20, 420, 200)
    ntop = 520 + 160 * ((nx + 20) / 440.0) ** 1.6 + 5 * np.sin(nx / 13.0)
    sc.add(band(nx, ntop, np.full_like(nx, H + 20)), p["near_l"], sh=4)
    wall_crags(sc, nx, ntop, ((40, 30, 90, 24), (190, 26, 70, 18)), p["crag"], p["near_l"])
    mx = np.linspace(1000, W + 20, 200)
    mtop = 660 - 130 * ((mx - 1000) / 300.0) ** 0.9 + 5 * np.sin(mx / 11.0)
    sc.add(band(mx, mtop, np.full_like(mx, H + 20)), p["near_r"], sh=4)
    # porters on the path past the hut, with loads (second depth band)
    for x, col, k, ld in ((640, "jacket", 1.55, True), (672, "jacket2", 1.5, True), (704, "jacket", 1.45, False)):
        y = 650 + (x - 640) * -0.12
        person(sc, x, y, k, p, col, load=ld)
        if night:
            sc.add(circle(x, y - 28 * k, 2.0, n=8), p["lamp"])
    # ---- foreground floor: tussock, helichrysum, lobelias, the lichen boulder with a hyrax
    gx, gy = wavy(-20, W + 20, 690, 5, 2.0, seed=197)
    sc.add(band(gx, gy, H + 20), p["fg"], sh=4)
    rnd = random.Random(199)
    tus = [tuft(rnd.uniform(0, 1280), rnd.uniform(704, 726), rnd.uniform(14, 22), 100 + i) for i in range(26)]
    sc.add(tus, p["tussock"], sh=1)
    # boulder (ref-1's lichen boulder) left of centre, hyrax on top
    bx, by = 330.0, 726.0
    sc.add(scallop(bx, by - 46, 78, 50, lobes=5, phase=0.6, depth=0.07), p["boulder"], sh=4)
    sc.add([(bx + 6, by - 92), (bx + 70, by - 64), (bx + 78, by - 34), (bx + 40, by - 2), (bx + 4, by - 40)], p["boulder2"])
    sc.add([scallop(bx - 30, by - 70, 14, 7, lobes=5, depth=0.3), scallop(bx + 22, by - 50, 10, 6, lobes=5, depth=0.3),
            scallop(bx - 46, by - 34, 9, 5, lobes=5, depth=0.3)], p["lichen"])
    sc.add([circle(bx - 8, by - 99, 13, n=24, ry=8), circle(bx + 5, by - 106, 6.5, n=16)], p["hyrax"], sh=1.5)
    for x, y, r, sd in ((240, 730, 28, 1), (420, 734, 34, 2), (520, 726, 22, 3), (880, 732, 30, 4), (980, 724, 24, 5),
                        (190, 712, 18, 6), (760, 716, 18, 7)):
        helichrysum(sc, x, y, r, p, sd)
    for x, h in ((470, 70), (500, 52), (1110, 96), (840, 58)):
        lobelia(sc, x, 734 if x != 840 else 724, h, p)
    # malachite sunbird on the tall lobelia
    sc.add([(1110, 632), (1124, 626), (1132, 630), (1126, 636), (1114, 638)], p["bird"], sh=1)
    sc.add(circle(1118, 634, 2.2, n=8), p["bird2"])
    # near groundsels framing the foreground (third depth band)
    gb, gy2 = wavy(-20, W + 20, 760, 3, 1.5, seed=207)
    sc.add(band(gb, gy2, H + 20), p["fg2"], sh=3)
    groundsel(sc, 70, 800, 270, p, seed=7, branches=2)
    groundsel(sc, 214, 776, 140, p, seed=9, branches=1)
    groundsel(sc, 1214, 800, 250, p, seed=8, branches=2)
    groundsel(sc, 1100, 774, 120, p, seed=10, branches=1)
    if night:
        # headlamp line of climbers on the scree path toward Point Lenana
        lamps = []
        for i, (lx_, ly_) in enumerate(((610, 470), (596, 448), (586, 426), (578, 404), (570, 382))):
            lamps.append(circle(lx_, ly_, 2.2, n=8))
        sc.add(lamps, p["lamp"])
        sc.add([circle(1010, hy0 - 6, 3.0, n=8)], p["window"])
    return sc


def main():
    outs = sys.argv[1:4]
    t0 = time.time()
    build(NOON, False).render(outs[0], (W, H), ss=3)
    t1 = time.time()
    build(NIGHT, True).render(outs[1], (W, H), ss=3)
    build(DAWN, False, dawn=True).render(outs[2], (2560, 1600), ss=2, crop_top=20)
    print("noon %.1fs total %.1fs" % (t1 - t0, time.time() - t0))


if __name__ == "__main__":
    main()
