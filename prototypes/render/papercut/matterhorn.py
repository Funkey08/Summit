"""Matterhorn from the Riffelsee as a paper-cut diorama. Usage: python matterhorn.py <noon> <night> <wallpaper>"""
import math
import random
import sys
import time

import numpy as np

from paper import (Scene, W, H, band, circle, cloud, crescent, hexc, load_peak, rect, resample,
                   ridge_design, wavy)

NOON = dict(
    sky0="#dbe7e6", sky1="#c3dbe2", sky2="#a9cbdc", sun="#fae3a0", sun2="#f6d27e",
    cloud="#fbf7ec", cloud2="#e9ecea",
    far="#bccbd6", far_snow="#eef2f4", mid="#9fb3c4", mid_snow="#e4ebf1",
    rock="#9a7f6a", rock_shade="#6e5f5e", rock_band="#86705f", snow="#fbfaf4", snow_shade="#cfd9e6",
    glacier="#e8eef2", foot="#7f7068",
    lip="#8a7a5c", riff="#3f4a44", riff2="#4f5c52",
    slope="#8f9a4c", slope2="#a3ab5a", meadow="#6f8a3d", meadow2="#5d7733",
    lake="#5d93b4", refl="#4f7f9f", refl_snow="#9fbfd2", refl_shade="#45708f",
    bank="#5b6b30", bank2="#47562a", boulder="#a09a8c", boulder2="#857f74",
    cotton="#fbf8ee", sedge="#7c7a3c",
    timber="#6a4630", timber2="#4f3324", plinth="#d8d2c4", slate="#5b5f66", window="#3d2e28",
    larch="#c9a23a", larch2="#d9b54e", trunk="#4a3a30",
    train="#c8372d", train2="#f1ece0", rail="#5a5450",
    flag="#d52b1e", flagw="#ffffff", pole="#6a6460",
    cow="#3a2f2c", cow2="#f2ede2", bell="#d9b54e", lit="#3d2e28",
    shadow=(26, 28, 44), shadow_alpha=80,
)
NIGHT = dict(
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2",
    cloud="#3b4775", cloud2="#34406b",
    far="#2d3963", far_snow="#7f8fb4", mid="#283359", mid_snow="#6b7ba3",
    rock="#2e3152", rock_shade="#232644", rock_band="#282b4a", snow="#c8d3e8", snow_shade="#9aa8c6",
    ledge="#6a76a0", ledge_sh="#525d86",
    glacier="#8e9cbd", foot="#262946",
    lip="#22262f", riff="#141a1c", riff2="#1a2124",
    slope="#1f2a2a", slope2="#243131", meadow="#1a2423", meadow2="#151e1d",
    lake="#1d2b4c", refl="#272c4c", refl_snow="#56688e", refl_shade="#20243f",
    bank="#151c1a", bank2="#101614", boulder="#3a3d48", boulder2="#2c2f38",
    cotton="#a9a9a0", sedge="#252b22",
    timber="#2a1f22", timber2="#1d1619", plinth="#3a3c46", slate="#1b1c24", window="#f5c75a",
    larch="#3d3a2a", larch2="#4a4632", trunk="#151316",
    train="#5c2530", train2="#f5c75a", rail="#1c1c22",
    flag="#6a2430", flagw="#a8a4a0", pole="#2a2a30",
    cow="#121214", cow2="#4a4a4c", bell="#8a7a40", lit="#f5c75a",
    shadow=(4, 6, 16), shadow_alpha=120,
)
SHORE = 622.0
MOON_X = 1060.0


def chalet(sc, x, y, w, p, lit=False):
    """Valais timber chalet: pale stone plinth, dark larch-wood upper storey, low grey slate gable."""
    h1, h2 = w * 0.32, w * 0.52
    sc.add(rect(x, y - h1, x + w, y), p["plinth"], sh=2)
    sc.add(rect(x + w * 0.03, y - h1 - h2, x + w * 0.97, y - h1), p["timber"], sh=1.5)
    sc.add([(x - w * 0.14, y - h1 - h2 + 1), (x + w * 0.5, y - h1 - h2 - w * 0.36), (x + w * 1.14, y - h1 - h2 + 1),
            (x + w * 1.08, y - h1 - h2 + w * 0.05), (x + w * 0.5, y - h1 - h2 - w * 0.29), (x - w * 0.08, y - h1 - h2 + w * 0.05)],
           p["slate"], sh=2.5)
    wins = []
    for i in range(3):
        wx = x + w * (0.16 + i * 0.27)
        wins.append(rect(wx, y - h1 - h2 * 0.68, wx + w * 0.13, y - h1 - h2 * 0.36))
    sc.add(wins, p["window"] if lit else p["plinth"])
    sc.add(rect(x + w * 0.4, y - h1 * 0.85, x + w * 0.58, y), p["timber2"])


def larch(sc, x, y, h, p, tone="larch"):
    """Autumn larch: narrow golden cone with stepped tiers, thin dark trunk."""
    sc.add(rect(x - h * 0.025, y - h * 0.3, x + h * 0.025, y), p["trunk"])
    pts = []
    tiers = 5
    for i in range(tiers + 1):
        t = i / tiers
        yy = y - h * 0.12 - t * h * 0.88
        ww = h * 0.2 * (1 - t) + 1
        pts.append((x - ww, yy))
        if i < tiers:
            pts.append((x - ww * 0.55, yy - h * 0.88 / tiers * 0.4))
    right = [(2 * x - px, py) for px, py in pts[::-1]]
    sc.add(pts + right, p[tone], sh=2.5)


def cow(sc, x, y, s, p, facing=1, spotted=True):
    f = facing
    body = rect(x - 14 * s, y - 16 * s, x + 14 * s, y - 6 * s)
    legs = [rect(x + f * dx * s - 1.4 * s, y - 7 * s, x + f * dx * s + 1.4 * s, y) for dx in (-11, -7, 8, 12)]
    head = [(x + f * 13 * s, y - 17 * s), (x + f * 21 * s, y - 14 * s), (x + f * 21 * s, y - 9 * s), (x + f * 15 * s, y - 10 * s)]
    horns = [(x + f * 14 * s, y - 17 * s), (x + f * 12 * s, y - 21 * s), (x + f * 16 * s, y - 17.5 * s)]
    tail = rect(x - f * 15.5 * s - 0.6 * s, y - 15 * s, x - f * 15.5 * s + 0.6 * s, y - 6 * s)
    sc.add([body, head, horns, tail] + legs, p["cow"], sh=2)
    if spotted:
        sc.add([circle(x - 4 * s, y - 12 * s, 4 * s, n=20, ry=3 * s), circle(x + 7 * s, y - 10 * s, 3 * s, n=20, ry=2.2 * s)], p["cow2"])
    sc.add(circle(x + f * 13 * s, y - 8.5 * s, 1.6 * s, n=14), p["bell"])


def swiss_flag(sc, x, y, h, p):
    sc.add(rect(x - 1.2, y - h, x + 1.2, y), p["pole"], sh=2)
    fw = h * 0.32
    fx0, fy0 = x + 1.2, y - h
    sc.add(rect(fx0, fy0, fx0 + fw, fy0 + fw), p["flag"], sh=2)
    c = fw / 2
    a, b = fw * 0.12, fw * 0.32
    sc.add([rect(fx0 + c - a, fy0 + c - b, fx0 + c + a, fy0 + c + b), rect(fx0 + c - b, fy0 + c - a, fx0 + c + b, fy0 + c + a)], p["flagw"])


def cotton_tuft(sc, x, y, h, p, seed):
    rnd = random.Random(seed)
    stems, heads = [], []
    for i in range(rnd.randint(3, 5)):
        a = rnd.uniform(-0.25, 0.25)
        hh = h * rnd.uniform(0.6, 1.0)
        tx, ty = x + math.sin(a) * hh, y - math.cos(a) * hh
        stems.append([(x - 0.8, y), (tx - 0.5, ty), (tx + 0.5, ty), (x + 0.8, y)])
        r = h * 0.1 * rnd.uniform(0.8, 1.2)
        heads.append(circle(tx, ty - r * 0.6, r, n=18, ry=r * 1.1))
    for i in range(4):
        a = rnd.uniform(-0.7, 0.7)
        L = h * rnd.uniform(0.3, 0.55)
        stems.append([(x - 1.6, y), (x + math.sin(a) * L, y - math.cos(a) * L), (x + 1.6, y)])
    sc.add(stems, p["sedge"], sh=1.8)
    sc.add(heads, p["cotton"], sh=1.8)


def boulder(sc, x, y, w, h, p, seed):
    rnd = random.Random(seed)
    pts = [(x - w / 2, y)]
    n = 7
    for i in range(n + 1):
        t = i / n
        ang = math.pi * (1 - t)
        rr = 1 + rnd.uniform(-0.12, 0.1)
        pts.append((x + math.cos(ang) * w / 2 * rr, y - math.sin(ang) * h * rr))
    pts.append((x + w / 2, y))
    sc.add(pts, p["boulder"], sh=3)
    sc.add([(x + w * 0.05, y - h * 0.9), (x + w * 0.4, y - h * 0.5), (x + w / 2, y), (x + w * 0.1, y)], p["boulder2"])


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    peak = load_peak("matterhorn")
    xshift, stretch, base = 110.0, 1.25, 620.0
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 290, 6, 1.2, seed=3)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 140, 7, 1.6, phase=1.0, seed=5)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        sc.add(crescent(MOON_X, 112, 38, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(17)
        stars = []
        for i in range(48):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 360)
            if sx < 600 and sy < 250 and rnd.random() < 0.6:
                continue
            if abs(sx - MOON_X) < 60 and abs(sy - 112) < 60:
                continue
            r = rnd.uniform(1.6, 3.4)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    elif p.get("dawn"):
        sc.add(circle(1150, 410, 90, n=90), p["sky0"])
        sc.add(circle(1150, 410, 46, n=72), p["sun2"], sh=2)
        sc.add(circle(1150, 410, 33, n=60), p["sun"])
    else:
        sc.add(circle(1080, 112, 42), p["sun"], sh=3.5)
        sc.add(circle(1080, 112, 28), p["sun2"], sh=1.5)
        sc.add(cloud(1000, 250, 190, 38, seed=6, n=4), p["cloud"], sh=4)
    sc.add(cloud(300, 330, 170, 34, seed=4, n=4), p["cloud"], sh=4)
    # far ranges (Dent Blanche / Gabelhorn side): pale sheets with cut snow caps
    for li, col, scol, st in ((0, "far", "far_snow", 1.6), (1, "mid", "mid_snow", 1.45)):
        rx, ry = ridge_design(peak, li, xshift=xshift, stretch=st, base=base)
        rx, ry = resample(rx, ry)
        sc.add(band(rx, ry, 700.0), p[col], sh=2.5)
        top = ry.min()
        dep = np.clip((np.percentile(ry, 40) - ry) / 25, 0, 1) * (11 + 5 * np.sin(rx / 9.0))
        sc.add(band(rx, ry, ry + dep), p[scol], sh=1.5)
    # Matterhorn sheet
    mx, my = ridge_design(peak, 2, xshift=xshift, stretch=stretch, base=base)
    mx, my = resample(mx, my, n=900)
    sc.add(band(mx, my, 720.0), p["rock"], sh=4)
    it = int(np.argmin(my))
    cx, ytop = mx[it], my[it]
    # north face in shade: right of the Hornli ridge line from the summit down-right
    SL = 3.0
    yline = ytop + (mx - cx) * SL
    m = mx > cx
    sc.add(band(mx[m], my[m], np.minimum(720.0, yline[m])), p["rock_shade"], sh=0)
    # rock strata: dropped (regular bands read as a ladder); the face stays one calm lit sheet
    strata = []
    sc.add(strata, p["rock_band"])
    # snow lattice: small snow patches scattered on a jittered grid (no rows), low contrast against the rock,
    # bigger and denser high on the face, every patch inside the silhouette
    rnd = random.Random(9)
    ledges, ledges_sh = [], []

    def mix(a, b, t):
        a, b = hexc(a), hexc(b)
        return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))

    yy = ytop + 22
    row = 0
    while yy < ytop + 240:
        xl = float(np.interp(yy, my[:it][::-1], mx[:it][::-1]))
        xr = float(np.interp(yy, my[it:], mx[it:]))
        f = (yy - ytop) / 260
        step = 40 + 26 * f
        x = xl + rnd.uniform(2, step * 0.8) + (row % 2) * step * 0.5
        while x < xr - 8:
            if rnd.random() < 0.75 - 0.5 * f:
                L = rnd.uniform(24, 48) * (1 - 0.35 * f)
                t = rnd.uniform(3.0, 5.0) * (1 - 0.4 * f)
                y0 = yy + rnd.uniform(-10, 10)
                xl0 = float(np.interp(y0, my[:it][::-1], mx[:it][::-1]))
                xr0 = float(np.interp(y0, my[it:], mx[it:]))
                a, b = max(x, xl0 + 2), min(x + L, xr0 - 3)
                if b - a > 10:
                    sk = rnd.uniform(0.12, 0.25) * (1 if a < cx else -1)
                    w_ = b - a
                    piece = [(a, y0), (a + w_ * 0.2, y0 - t * 0.8), (a + w_ * 0.6, y0 - t - w_ * sk * 0.5), (b, y0 - w_ * sk - t * 0.3),
                             (b - w_ * 0.15, y0 - w_ * sk + t * 0.2), (a + w_ * 0.4, y0 + t * 0.25)]
                    (ledges_sh if (a + b) / 2 > cx + (y0 - ytop) / SL else ledges).append(piece)
            x += step * rnd.uniform(0.7, 1.3)
        yy += rnd.uniform(14, 24)
        row += 1
    lit_mix = 0.8 if "ledge" not in p else 1.0
    sc.add(ledges, mix(p["rock"], p.get("ledge", p["snow"]), lit_mix), sh=1.2)
    sc.add(ledges_sh, mix(p["rock_shade"], p.get("ledge_sh", p["snow_shade"]), 0.7 if "ledge_sh" not in p else 1.0), sh=1.2)
    # summit snow: thin cut pieces along the upper skyline
    for side, col in ((-1, "snow"), (1, "snow_shade")):
        sel = (mx > cx - 70) & (mx < cx) if side < 0 else (mx >= cx) & (mx < cx + 120)
        xs_, ys_ = mx[sel], my[sel]
        thick = 5 + 3 * np.sin(xs_ / 4.0)
        sc.add(band(xs_, ys_, ys_ + thick), p[col], sh=1.5)
    # glacier shoulders at the foot (Theodul / Furgg) : rounded white sheet
    fl = 478 + 12 * np.sin(mx / 37.0) + 5 * np.sin(mx / 13.0)
    sc.add(band(mx, np.maximum(my, fl), 720.0), p.get("foot", p["rock_band"]), sh=3)
    gx = np.linspace(-20, W + 20, 400)
    gy = 540 - 26 * np.exp(-((gx - 420) / 160) ** 2) - 18 * np.exp(-((gx - 900) / 120) ** 2) + 9 * np.sin(gx / 41.0) + 4 * np.sin(gx / 13.0)
    sc.add(band(gx, gy, 720.0), p["glacier"], sh=3)
    # near ridge layer (Riffel foreground terrain beyond the lake lip)
    nx, ny = ridge_design(peak, 3, xshift=xshift, stretch=1.0, base=base)
    nx, ny = resample(nx, ny)
    ny = np.clip(ny, 548.0, 584.0) + 6 * np.sin(nx / 29.0) + 3 * np.sin(nx / 9.0)
    sc.add(band(nx, ny, 720.0), p["lip"], sh=3)
    # lake
    sc.add(rect(-20, SHORE, W + 20, H + 20), p["lake"])
    k = 0.5
    foot = 400.0
    mc = my < foot
    rb = SHORE + 3 + (foot - my) * k
    sc.add(band(mx[mc], np.full(mc.sum(), SHORE + 3), np.minimum(rb[mc], 735)), p["refl"])
    m2 = mc & (mx > cx)
    yl2 = SHORE + 3 + (foot - np.minimum(720, yline)) * k
    sc.add(band(mx[m2], np.minimum(np.maximum(yl2[m2], SHORE + 3), rb[m2]), np.minimum(rb[m2], 735)), p["refl_shade"])
    sel = (mx > cx - 70) & (mx < cx + 120)
    sc.add(band(mx[sel], np.minimum(SHORE + 3 + (foot - my[sel] - 8) * k, 735), np.minimum(SHORE + 3 + (foot - my[sel]) * k, 735)),
           p["refl_snow"])
    rip = []
    rnd = random.Random(5)
    for i, yy in enumerate(range(632, 730, 8)):
        x0 = rnd.uniform(200, 600)
        L = rnd.uniform(300, 700)
        rip.append([(x0, yy), (x0 + L * 0.5, yy - 1.1), (x0 + L, yy), (x0 + L * 0.5, yy + 0.7)])
    sc.add(rip, p["lake"])
    if night:
        mp = []
        for i, yy in enumerate(range(632, 726, 9)):
            L = 24 + i * 4
            mp.append([(MOON_X - L / 2, yy), (MOON_X, yy - 1.5), (MOON_X + L / 2, yy), (MOON_X, yy + 1.5)])
        sc.add(mp, p["sun"])
    # Riffelhorn: dark serpentinite crag on the left
    rx = np.linspace(-20, 600, 300)
    ry = 345 + 0.9 * np.clip(rx - 60, 0, None) + 30 * np.exp(-((rx - 40) / 30) ** 2) * 0 \
        + np.where(rx < 60, (60 - rx) * 0.4, 0) + 8 * np.sin(rx / 11.0) + 5 * np.sin(rx / 4.3)
    pass
    sc.add(band(rx, ry, H + 20), p["riff"], sh=5)
    sc.add([[(20, 395), (90, 400), (120, 450), (40, 440)], [(120, 470), (200, 500), (230, 560), (150, 530)],
            [(10, 500), (70, 510), (90, 570), (20, 550)]], p["riff2"])
    # right slope with the Gornergrat railway, larches, chalets and a Swiss flag
    sx = np.linspace(760, W + 20, 260)
    sy = SHORE + 4 - 150 * (np.clip(sx - 860, 0, None) / 440) ** 1.4 + np.clip(860 - sx, 0, None) * 0.9 + 4 * np.sin(sx / 17.0)
    sc.add(band(sx, sy, H + 20), p["slope"], sh=5)
    # rail line and train climbing the slope
    def slope_y(x):
        return SHORE + 4 - 150 * ((x - 860) / 440) ** 1.4
    tr = []
    for x0 in np.arange(960, 1300, 4):
        tr.append((x0, slope_y(x0) + 16))
    rail = tr + [(x, y + 6) for x, y in tr[::-1]]
    sc.add(rail, p["rail"])
    for j, x0 in enumerate((1135, 1172)):
        ya, yb = slope_y(x0) + 16, slope_y(x0 + 34) + 16
        car = [(x0, ya), (x0 + 34, yb), (x0 + 34, yb - 15), (x0, ya - 15)]
        sc.add(car, p["train"], sh=2.5)
        sc.add([(x0 - 1, ya - 15), (x0 + 35, yb - 15), (x0 + 35, yb - 18), (x0 - 1, ya - 18)], p["rail"], sh=1.2)
        wins = []
        for q in range(3):
            wx = x0 + 4 + q * 10
            wy = ya + (yb - ya) * (wx - x0) / 34
            wins.append(rect(wx, wy - 12, wx + 6, wy - 7))
        sc.add(wins, p["train2"])
    # near meadow with chalets and larches (right), cows
    mxs = np.linspace(700, W + 20, 260)
    mys = 700 - 90 * (np.clip(mxs - 800, 0, None) / 480) ** 1.2 + np.clip(800 - mxs, 0, None) * 0.8 + 4 * np.sin(mxs / 23.0)
    sc.add(band(mxs, mys, H + 20), p["meadow"], sh=5)

    def meadow_y(x):
        return 700 - 90 * ((x - 800) / 480) ** 1.2 + 4 * math.sin(x / 23.0)
    larch(sc, 1240, meadow_y(1240) + 6, 150, p)
    larch(sc, 1180, meadow_y(1180) + 6, 110, p, tone="larch2")
    chalet(sc, 1030, meadow_y(1030) + 5, 60, p, lit=night)
    chalet(sc, 1110, meadow_y(1110) + 5, 44, p, lit=night)
    swiss_flag(sc, 998, meadow_y(998) + 4, 80, p)
    larch(sc, 960, meadow_y(960) + 5, 84, p, tone="larch2")
    larch(sc, 905, meadow_y(905) + 5, 64, p)
    cow(sc, 830, meadow_y(830) + 4, 1.0, p, facing=-1)
    # foreground shore: calm dark turf, boulders, cairn, cotton grass, cows
    fxs = np.linspace(-20, W + 20, 400)
    fys = 742 + 4 * np.sin(fxs / 37.0) + 3 * np.sin(fxs / 11.0) - np.clip((300 - fxs) / 300, 0, 1) * 30
    sc.add(band(fxs, fys, H + 20), p["bank"], sh=5)
    boulder(sc, 330, 748, 70, 30, p, 1)
    boulder(sc, 380, 750, 34, 16, p, 2)
    boulder(sc, 1140, 748, 54, 24, p, 3)
    # cairn
    cairn = []
    yb = 745
    for i, w in enumerate((30, 24, 19, 14, 9)):
        hh = 8 - i * 0.6
        cairn.append(circle(250, yb - hh / 2, w / 2, n=20, ry=hh / 2))
        yb -= hh - 1
    sc.add(cairn, p["boulder"], sh=3)
    cow(sc, 610, 744, 2.3, p, facing=1)
    cow(sc, 735, 748, 2.0, p, facing=-1, spotted=False)
    # two hikers with poles and packs on the shore path
    for hx_, col, s in ((800, "train", 1.0), (828, "flag", 0.94)):
        hy0 = 746
        k = 1.9 * s
        sc.add([rect(hx_ - 2.6 * k, hy0 - 12 * k, hx_ - 0.6 * k, hy0), rect(hx_ + 0.6 * k, hy0 - 12 * k, hx_ + 2.6 * k, hy0),
                circle(hx_, hy0 - 26.5 * k, 3.4 * k, n=16), rect(hx_ + 6 * k, hy0 - 18 * k, hx_ + 6.8 * k, hy0)], p["cow"], sh=2)
        sc.add(rect(hx_ - 8.5 * k, hy0 - 22 * k, hx_ - 4 * k, hy0 - 12 * k), p["timber"], sh=1.5)
        sc.add([(hx_ - 5 * k, hy0 - 23 * k), (hx_ + 5 * k, hy0 - 23 * k), (hx_ + 5.5 * k, hy0 - 11 * k), (hx_ - 5.5 * k, hy0 - 11 * k)],
               p["train"] if col == "train" else p["larch"], sh=2)
    for i, (x, h) in enumerate(((40, 70), (110, 56), (175, 62), (470, 48), (520, 58), (575, 44), (860, 52), (930, 64),
                                 (1000, 50), (1210, 66), (1265, 54))):
        cotton_tuft(sc, x, 760 if x < 300 else 752, h, p, seed=i)
    fys2 = 790 + 4 * np.sin(fxs / 50.0) - np.clip((160 - fxs) / 160, 0, 1) * 20
    sc.add(band(fxs, fys2, H + 20), p["bank2"], sh=5)
    return sc


DAWN = dict(NOON, sky0="#f6d7b8", sky1="#d8b1c0", sky2="#9c9fcc", sun="#fff0cf", sun2="#ffe1a6",
            cloud="#fde6d6", cloud2="#efcfc8", far="#c7b8c8", far_snow="#fbe0cf", mid="#a99bb4", mid_snow="#efd0cb",
            rock="#c58a6a", rock_shade="#7d5e66", rock_band="#a87460", snow="#ffd7bf", snow_shade="#e0aeb0",
            glacier="#f4dcd6", foot="#8a6e6a", lake="#8f8fb8", refl="#7a7aa6", refl_snow="#e6c0c4", refl_shade="#6c6c98",
            shadow=(40, 22, 48), dawn=True)


def main():
    outs = sys.argv[1:4]
    t0 = time.time()
    build(NOON, False).render(outs[0], (W, H), ss=3)
    t1 = time.time()
    build(NIGHT, True).render(outs[1], (W, H), ss=3)
    build(DAWN, False).render(outs[2], (2560, 1600), ss=2, crop_top=20)
    print("noon %.1fs total %.1fs" % (t1 - t0, time.time() - t0))


if __name__ == "__main__":
    main()
