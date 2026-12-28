"""Fuji from Lake Kawaguchi as a paper-cut diorama. Usage: python fuji.py <out_noon> <out_night> <out_wallpaper>"""
import math
import random
import sys
import time

import numpy as np

from paper import (Scene, W, H, band, circle, cloud, crescent, load_peak, rect, resample,
                   ridge_design, scallop, wavy)

NOON = dict(
    sky0="#d6e6e2", sky1="#bfd8de", sky2="#a7c8d7", sun="#fae3a0", sun2="#f6d27e",
    cloud="#fbf7ec", cloud2="#e8eae6",
    range1="#b3c7cf", range2="#9db6c4",
    fuji="#5c7ca3", fuji_shade="#4a6690", snow="#fbfaf4", snow_shade="#d3dde9",
    hill1="#6e9476", hill2="#577f62", knoll="#4f7558", tree="#456b4f", tree2="#7aa071",
    wall="#f2ebd9", roof="#b8473a", roof2="#5f6672", window="#5f6672",
    lake="#6fa2bd", lake2="#87b6cb", refl="#5f8fb0", refl_snow="#94b7cc",
    bank1="#9a8f4e", bank2="#6f7a3c", bank3="#55602d",
    pampas="#ecdcae", pampas2="#d8c08a", blade="#7f8a46",
    maple="#c9412e", maple2="#e2672f", maple3="#a8322a", trunk="#4a3a34",
    pagoda="#b13a2c", pagoda_roof="#3a3940", torii="#d1452f", torii_top="#2e2c31",
    boat="#7a4e36", person="#2f3440", lantern="#9c968a", lit="#5b5e66",
    shadow=(22, 30, 58), shadow_alpha=80,
)
NIGHT = dict(
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2",
    cloud="#3b4775", cloud2="#34406b",
    range1="#2d3962", range2="#283358",
    fuji="#24305a", fuji_shade="#1d2749", snow="#c8d3e8", snow_shade="#9aa8c6",
    hill1="#1f3138", hill2="#1a2a30", knoll="#17252a", tree="#142126", tree2="#1d2f33",
    wall="#2e3442", roof="#3a2a35", roof2="#262a36", window="#f5c75a",
    lake="#1d2b4c", lake2="#2a3b63", refl="#202f55", refl_snow="#4b5d85",
    bank1="#252f2a", bank2="#1c2522", bank3="#151c1a",
    pampas="#8d8667", pampas2="#6f6a53", blade="#27302a",
    maple="#5a2430", maple2="#6e2c33", maple3="#471d28", trunk="#161519",
    pagoda="#4a2229", pagoda_roof="#121219", torii="#6e2a2b", torii_top="#121217",
    boat="#2d2124", person="#111318", lantern="#3a3a40", lit="#f5c75a",
    shadow=(4, 6, 16), shadow_alpha=120,
)

SHORE = 600.0
MOON_X = 885.0


def house(sc, x, y, w, h, p, roof_kind=0, lit_seed=None):
    """Small lakeside house sitting on y: wall + gable/hip roof; lit window holes at night."""
    roof = p["roof"] if roof_kind == 0 else p["roof2"]
    sc.add(rect(x, y - h, x + w, y), p["wall"], sh=1.2)
    rh = h * 0.6
    sc.add([(x - w * 0.12, y - h + 0.5), (x + w * 0.22, y - h - rh), (x + w * 0.78, y - h - rh),
            (x + w * 1.12, y - h + 0.5)], roof, sh=1.2)
    nwin = max(1, int(w // 7))
    rnd = random.Random(lit_seed if lit_seed is not None else int(x * 7))
    for i in range(nwin):
        if lit_seed is not None and rnd.random() < 0.3:
            continue
        wx = x + (i + 0.5) * w / nwin - 1.3
        sc.add(rect(wx, y - h * 0.68, wx + 2.6, y - h * 0.68 + 2.8), p["window"])


def hotel(sc, x, y, w, h, p, lit=False):
    sc.add(rect(x, y - h, x + w, y), p["wall"], sh=1.5)
    sc.add(rect(x - 1.5, y - h - 3, x + w + 1.5, y - h + 0.5), p["roof2"], sh=1.2)
    rnd = random.Random(int(x))
    rows = int((h - 5) // 5)
    cols = int(w // 6)
    for r in range(rows):
        for c in range(cols):
            if lit and rnd.random() < 0.45:
                continue
            wx = x + 2.5 + c * (w - 5) / cols
            wy = y - h + 3 + r * 5
            sc.add(rect(wx, wy, wx + 2.6, wy + 2.4), p["window"])


def round_tree(sc, x, y, r, color, trunk):
    sc.add(rect(x - r * 0.12, y - r * 0.9, x + r * 0.12, y), trunk)
    sc.add(circle(x, y - r * 1.4, r, n=28, ry=r * 1.1), color, sh=1.3)


def pagoda(sc, x, y, h, p, night=False):
    """Five-storey pagoda (Chureito): stacked bodies with wide upturned dark roofs and a spire."""
    tiers = 5
    base_w = h * 0.34
    th = h * 0.75 / tiers
    cy = y
    sc.add(rect(x - base_w * 0.62, y - th * 0.25, x + base_w * 0.62, y), p["lantern"], sh=2)
    cy = y - th * 0.25
    for i in range(tiers):
        bw = base_w * (1 - 0.11 * i)
        sc.add(rect(x - bw / 2, cy - th * 0.62, x + bw / 2, cy), p["pagoda"], sh=1.6)
        if night and i < 4:
            sc.add(rect(x - bw * 0.14, cy - th * 0.48, x + bw * 0.14, cy - th * 0.12), p["lit"])
        ry = cy - th * 0.62
        rw = bw * 1.0 + h * 0.12
        sc.add([(x - rw / 2 - 3, ry - th * 0.06), (x - rw / 2 + 1, ry - th * 0.2),
                (x - bw * 0.3, ry - th * 0.42), (x + bw * 0.3, ry - th * 0.42),
                (x + rw / 2 - 1, ry - th * 0.2), (x + rw / 2 + 3, ry - th * 0.06),
                (x + rw / 2 - 2, ry + 0.5), (x - rw / 2 + 2, ry + 0.5)], p["pagoda_roof"], sh=2.2)
        cy = ry - th * 0.38
    sc.add(rect(x - 1.6, cy - h * 0.2, x + 1.6, cy + 1), p["pagoda_roof"], sh=1.5)
    for j in range(4):
        sc.add(rect(x - 4, cy - h * 0.04 * (j + 1) - 1, x + 4, cy - h * 0.04 * (j + 1) + 1), p["pagoda_roof"])


def torii(sc, x, y, h, p, sh=3):
    w = h * 1.05
    pw = h * 0.085
    parts = [
        rect(x - w * 0.36 - pw / 2, y - h * 0.86, x - w * 0.36 + pw / 2, y),
        rect(x + w * 0.36 - pw / 2, y - h * 0.86, x + w * 0.36 + pw / 2, y),
        rect(x - w * 0.47, y - h * 0.68, x + w * 0.47, y - h * 0.6),
        rect(x - 2, y - h * 0.86, x + 2, y - h * 0.68),
        [(x - w * 0.58, y - h * 0.92), (x - w * 0.5, y - h * 0.82), (x + w * 0.5, y - h * 0.82),
         (x + w * 0.58, y - h * 0.92), (x + w * 0.5, y - h * 0.9), (x - w * 0.5, y - h * 0.9)],
    ]
    sc.add(parts, p["torii"], sh=sh)
    sc.add([(x - w * 0.6, y - h * 1.0), (x - w * 0.56, y - h * 0.91), (x + w * 0.56, y - h * 0.91),
            (x + w * 0.6, y - h * 1.0), (x + w * 0.5, y - h * 0.96), (x - w * 0.5, y - h * 0.96)],
           p["torii_top"], sh=sh)


def stone_lantern(sc, x, y, h, p, night):
    sc.add([rect(x - h * 0.22, y - h * 0.12, x + h * 0.22, y), rect(x - h * 0.07, y - h * 0.5, x + h * 0.07, y - h * 0.12),
            rect(x - h * 0.2, y - h * 0.58, x + h * 0.2, y - h * 0.5), rect(x - h * 0.16, y - h * 0.82, x + h * 0.16, y - h * 0.58),
            [(x - h * 0.32, y - h * 0.8), (x, y - h * 1.0), (x + h * 0.32, y - h * 0.8)]], p["lantern"], sh=2.5)
    sc.add(rect(x - h * 0.08, y - h * 0.76, x + h * 0.08, y - h * 0.63), p["lit"])


def boat(sc, x, y, w, p, rower=True):
    sc.add([(x - w / 2, y - w * 0.16), (x + w / 2, y - w * 0.2), (x + w * 0.36, y), (x - w * 0.38, y)], p["boat"], sh=2)
    if rower:
        sc.add([circle(x - w * 0.05, y - w * 0.42, w * 0.085, n=20), rect(x - w * 0.12, y - w * 0.35, x + w * 0.03, y - w * 0.15)],
               p["person"])
        sc.add([(x - w * 0.12, y - w * 0.27), (x - w * 0.1, y - w * 0.3), (x + w * 0.42, y + w * 0.1), (x + w * 0.39, y + w * 0.12)],
               p["person"])


def pampas(sc, x, y, h, p, seed, lean=1.0, n=7):
    rnd = random.Random(seed)
    blades = []
    plumes = []
    for i in range(n):
        a = (i - (n - 1) / 2) * 0.16 + lean * 0.12 + rnd.uniform(-0.05, 0.05)
        hh = h * rnd.uniform(0.7, 1.0)
        tx, ty = x + math.sin(a) * hh, y - math.cos(a) * hh
        bw = 1.4
        blades.append([(x - bw, y), (tx, ty), (x + bw, y)])
        # plume: a curved leaf shape near the top, leaning
        L = hh * 0.36
        a2 = a + 0.25 * lean
        px, py = tx, ty
        ex, ey = px + math.sin(a2) * L, py - math.cos(a2) * L
        nx_, ny_ = math.cos(a2) * L * 0.13, math.sin(a2) * L * 0.13
        pts = []
        for t in np.linspace(0, 1, 14):
            s = math.sin(math.pi * t) ** 0.8
            pts.append((px + (ex - px) * t + nx_ * s, py + (ey - py) * t + ny_ * s))
        for t in np.linspace(1, 0, 14):
            s = math.sin(math.pi * t) ** 0.8 * 0.5
            pts.append((px + (ex - px) * t - nx_ * s, py + (ey - py) * t - ny_ * s))
        plumes.append(pts)
        # long arching leaves at the base
    for i in range(5):
        a = rnd.uniform(-1.1, 1.1)
        L = h * rnd.uniform(0.35, 0.55)
        ex, ey = x + math.sin(a) * L, y - math.cos(a) * L * 0.6
        blades.append([(x - 2, y), (ex, ey), (x + 2, y)])
    sc.add(blades, p["blade"], sh=2.5)
    sc.add(plumes[::2], p["pampas"], sh=2.5)
    sc.add(plumes[1::2], p["pampas2"], sh=2.5)


def maple(sc, x, y, scale, p, seed):
    """Japanese maple: dark trunk with branches, canopy of three cut paper tones."""
    rnd = random.Random(seed)
    s = scale
    trunk = [[(x - 12 * s, y), (x - 6 * s, y - 120 * s), (x - 30 * s, y - 210 * s), (x - 24 * s, y - 214 * s),
              (x + 2 * s, y - 140 * s), (x + 20 * s, y - 220 * s), (x + 27 * s, y - 216 * s), (x + 8 * s, y - 120 * s),
              (x + 12 * s, y)]]
    sc.add(trunk, p["trunk"], sh=4)
    for tone, k in ((p["maple3"], 0), (p["maple"], 1), (p["maple2"], 2)):
        blobs = []
        for i in range(9 - 2 * k):
            bx = x + rnd.uniform(-150, 150) * s - k * 10 * s
            by = y - (250 + rnd.uniform(-60, 70)) * s - k * 18 * s
            r = rnd.uniform(48, 74) * s * (1 - 0.15 * k)
            blobs.append(scallop(bx, by, r, r * 0.78, lobes=rnd.choice([7, 8, 9]), phase=rnd.random() * 6))
        sc.add(blobs, tone, sh=4.5)


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    peak = load_peak("fuji")
    xshift, stretch = 30.0, 1.32
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    # stepped sky: two hanging sheets with gentle wavy cut edges
    xs, ys = wavy(-20, W + 20, 300, 6, 1.2, seed=3)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 150, 7, 1.6, phase=1.0, seed=5)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    # sun / moon (right of the summit, clear of the title corner)
    if night:
        sc.add(crescent(MOON_X, 118, 40, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(11)
        stars = []
        for i in range(46):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 330)
            if abs(sx - MOON_X) < 60 and abs(sy - 118) < 60:
                continue
            if sx < 600 and sy < 250 and rnd.random() < 0.6:
                continue
            r = rnd.uniform(1.6, 3.4)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    elif p.get("dawn"):
        sc.add(circle(250, 430, 90, n=90), p["sky0"])
        sc.add(circle(250, 430, 46, n=72), p["sun2"], sh=2)
        sc.add(circle(250, 430, 33, n=60), p["sun"])
    else:
        sc.add(circle(1060, 120, 44), p["sun"], sh=3.5)
        sc.add(circle(1060, 120, 30), p["sun2"], sh=1.5)
    # far ranges peeking behind Fuji's flanks (Misaka range left, Tenshi right)
    xr = np.linspace(-20, W + 20, 300)
    yr = 455 + 18 * np.sin(xr / 95.0) + 9 * np.sin(xr / 37.0 + 1) + np.where(xr < 640, (xr / 640) * 40, (W - xr) / 640 * 30)
    sc.add(band(xr, yr, 640.0), p["range1"], sh=2.5)
    yr2 = 478 + 14 * np.sin(xr / 70.0 + 2) + 7 * np.sin(xr / 23.0) + np.where(xr < 640, (xr / 640) * 30, (W - xr) / 640 * 40)
    sc.add(band(xr, yr2, 640.0), p["range2"], sh=2.5)
    # Fuji sheet
    fx, fy = ridge_design(peak, 2, xshift=xshift, stretch=stretch, base=SHORE)
    fx, fy = resample(fx, fy)
    i_top = int(np.argmin(fy))
    cx = fx[i_top]
    # flat crater rim (ref-1): clip the rounded data peak to a level top with two small notches
    fy = np.maximum(fy, fy[i_top] + 9)
    fy = fy + np.where(np.abs(fx - cx - 12) < 4, 2.0, 0) + np.where(np.abs(fx - cx + 20) < 3, 1.5, 0)
    ytop = float(fy.min())
    sc.add(band(fx, fy, 640.0), p["fuji"], sh=4)
    # shade face (right/west flank), a separately cut darker piece
    yline = ytop + (fx - (cx + 8)) * 3.2
    m = fx > cx + 8
    bot = np.minimum(640.0, yline)
    sc.add(band(fx[m], fy[m], bot[m]), p["fuji_shade"], sh=0)
    # snow cap: rounded fingers, gentle, one sheet with its own shadow
    snowline = ytop + 110 + 26 * np.clip(np.cos((fx - cx) / 17.0), 0, 1) ** 2 + 10 * np.sin((fx - cx) / 41.0) \
        + 7 * np.clip(np.cos((fx - cx) / 9.0 + 1.3), 0, 1) ** 2 * (np.abs(fx - cx) > 30)
    snowline = snowline + np.where(np.abs(fx - cx) < 45, 0, (np.abs(fx - cx) - 45) * 0.05)
    ms = snowline > fy + 1
    # keep only the contiguous run around the summit
    idx = np.where(ms)[0]
    run = idx[(idx > i_top - 200) & (idx < i_top + 200)]
    if len(run):
        a, b = run.min(), run.max() + 1
        sxs, stop, sbot = fx[a:b], fy[a:b], np.maximum(snowline[a:b], fy[a:b])
        sc.add(band(sxs, stop, sbot), p["snow"], sh=2.5)
        mm = sxs > cx + 8
        sb2 = np.minimum(sbot, yline[a:b])
        mm = mm & (sb2 > stop)
        if mm.any():
            sc.add(band(sxs[mm], stop[mm], sb2[mm]), p["snow_shade"], sh=0)
    # paper cloud crossing the right flank, and a small one left
    sc.add(cloud(880, 420, 230, 46, seed=2, n=5), p["cloud2"] if not night else p["cloud"], sh=4)
    sc.add(cloud(955, 436, 150, 30, seed=8, n=4), p["cloud"] if not night else p["cloud2"], sh=4)
    sc.add(cloud(300, 352, 170, 40, seed=4, n=4), p["cloud"], sh=4)
    # far shore hills (Kodachi, Funatsu knolls) from the near ridge layer
    hx, hy = ridge_design(peak, 3, xshift=xshift, stretch=1.6, base=SHORE)
    hx, hy = resample(hx, hy)
    hy = np.minimum(hy, SHORE - 3)
    sc.add(band(hx, hy, SHORE + 8), p["hill1"], sh=3)
    rnd = random.Random(31)
    clumps = []
    for i in range(60):
        cxp = rnd.uniform(0, W)
        cyp = float(np.interp(cxp, hx, hy)) + rnd.uniform(4, 30)
        if cyp > SHORE - 14:
            continue
        r = rnd.uniform(5, 9)
        clumps.append(circle(cxp, cyp, r, n=24, ry=r * 0.8))
    sc.add(clumps, p["hill2"], sh=1.5)
    # wooded knoll in the lake left of Fuji (ref-1) and a second green band
    kx = np.linspace(470, 640, 80)
    ky = SHORE - 30 * np.sqrt(np.clip(1 - ((kx - 555) / 85) ** 2, 0, 1)) ** 0.8
    sc.add(band(kx, ky, SHORE + 4), p["knoll"], sh=3)
    tx = np.linspace(-20, W + 20, 300)
    ty = SHORE - 9 - 3 * np.sin(tx / 13.0) - 2 * np.sin(tx / 5.3)
    sc.add(band(tx, ty, SHORE + 6), p["hill2"], sh=2)
    # lakeside town: houses with red and grey roofs, two hotels, trees (consistent scale)
    rnd = random.Random(21)
    x = 640
    while x < 1060:
        if rnd.random() < 0.12:
            hotel(sc, x, SHORE, 26, 17, p, lit=night)
            x += 32
        elif rnd.random() < 0.25:
            round_tree(sc, x + 4, SHORE, 5, p["tree2"], p["trunk"])
            x += 11
        else:
            house(sc, x, SHORE, rnd.choice([11, 13, 15]), 7, p, roof_kind=0 if rnd.random() < 0.6 else 1,
                  lit_seed=int(x) if night else None)
            x += rnd.choice([16, 18, 21])
    x = 30
    while x < 450:
        if rnd.random() < 0.3:
            round_tree(sc, x + 4, SHORE, 5, p["tree2"], p["trunk"])
            x += 12
        else:
            house(sc, x, SHORE, rnd.choice([11, 13]), 7, p, roof_kind=0 if rnd.random() < 0.6 else 1,
                  lit_seed=int(x) if night else None)
            x += rnd.choice([17, 22, 26])
    # lake sheet
    sc.add(rect(-20, SHORE, W + 20, H + 20), p["lake"], sh=0)
    # partial cut reflection: compressed mirror of the mountain and its snow, broken by ripple cuts
    k, foot = 0.62, 425.0
    mc = fy < foot
    ry = SHORE + 6 + (foot - fy) * k
    sc.add(band(fx[mc], np.full(mc.sum(), SHORE + 6), np.minimum(ry[mc], 770)), p["refl"], sh=0)
    if len(run):
        ry_top = SHORE + 6 + (foot - sbot) * k
        ry_bot = SHORE + 6 + (foot - stop) * k
        sc.add(band(sxs, ry_top, np.minimum(ry_bot, 770)), p["refl_snow"], sh=0)
    rip = []
    rnd = random.Random(5)
    yys = sorted(rnd.uniform(616, 758) for _ in range(8))
    for i, yy in enumerate(yys):
        x0 = rnd.uniform(-40, 500) if i % 2 else rnd.uniform(300, 700)
        L = rnd.uniform(260, 700)
        t = 1.0 + 0.1 * (yy - 612) / 10
        rip.append([(x0, yy), (x0 + L * 0.5, yy - t), (x0 + L, yy), (x0 + L * 0.5, yy + t * 0.6)])
    sc.add(rip, p["lake"], sh=0)
    if night:
        # moonlight: a few sparse thin glints scattered in a widening cone under the moon (no stacked bars)
        rnd = random.Random(41)
        gl = []
        for i in range(13):
            yy = 612 + 126 * rnd.random() ** 1.15
            spread = 5 + (yy - 608) * 0.2
            x = MOON_X + rnd.uniform(-1, 1) * spread
            w = (3 + (yy - 608) * 0.09) * rnd.uniform(0.5, 1.3)
            th = 0.8 + (yy - 608) * 0.006
            gl.append([(x - w, yy), (x - w * 0.2, yy - th), (x + w, yy), (x + w * 0.2, yy + th)])
        sc.add(gl, p["sun"], alpha=190)
    # boats on the lake
    boat(sc, 770, 648, 46, p)
    boat(sc, 640, 694, 58, p)
    boat(sc, 300, 632, 32, p, rower=False)
    # torii standing in the shallows, with a stone lantern on the bank
    torii(sc, 470, 716, 92, p)
    # near left bank with the pagoda on its knoll (Chureito)
    lx = np.linspace(-20, 540, 220)
    ly = 575 + 18 * np.clip((lx - 60) / 120, 0, 1) ** 2 + 180 * np.clip((lx - 170) / 370, 0, 1) ** 1.3 \
        + 4 * np.sin(lx / 31.0)
    ly = np.minimum(ly, 770)
    sc.add(band(lx, ly, H + 20), p["bank1"], sh=4)
    sc.add([circle(28, 572, 26, n=30, ry=22), circle(232, 616, 20, n=30, ry=17), circle(268, 632, 15, n=30, ry=13)],
           p["tree"], sh=3)
    pagoda(sc, 135, 592, 170, p, night=night)
    sc.add([circle(70, 590, 22, n=30, ry=17), circle(196, 606, 19, n=30, ry=15), circle(300, 660, 14, n=30, ry=12)],
           p["maple3"], sh=3)
    sc.add([circle(84, 584, 13, n=24, ry=10), circle(212, 600, 11, n=24, ry=9)], p["maple2"], sh=2)
    # near right bank
    rx = np.linspace(780, W + 20, 200)
    ryb = 760 - 150 * ((rx - 780) / 520) ** 1.5 + 5 * np.sin(rx / 27.0)
    sc.add(band(rx, ryb, H + 20), p["bank1"], sh=4)
    stone_lantern(sc, 1010, 722, 44, p, night)
    # foreground bank: calm flat strip at the foot
    fxs = np.linspace(-20, W + 20, 400)
    fys = 748 + 5 * np.sin(fxs / 40.0) + 3 * np.sin(fxs / 13.0) - np.clip((260 - fxs) / 260, 0, 1) * 40 \
        - np.clip((fxs - 1000) / 280, 0, 1) * 60
    sc.add(band(fxs, fys, H + 20), p["bank2"], sh=5)
    pampas(sc, 40, 726, 140, p, seed=1, lean=0.8, n=8)
    pampas(sc, 250, 748, 96, p, seed=2, lean=1.0, n=6)
    pampas(sc, 360, 754, 76, p, seed=3, lean=1.1, n=5)
    pampas(sc, 860, 752, 82, p, seed=4, lean=-0.4, n=5)
    pampas(sc, 980, 740, 104, p, seed=5, lean=-0.6, n=6)
    maple(sc, 1195, 735, 1.05, p, seed=7)
    fys2 = 788 + 4 * np.sin(fxs / 50.0) - np.clip((180 - fxs) / 180, 0, 1) * 30 - np.clip((fxs - 1100) / 180, 0, 1) * 30
    sc.add(band(fxs, fys2, H + 20), p["bank3"], sh=5)
    return sc


DAWN = dict(NOON, sky0="#f6d2a8", sky1="#e8b3a6", sky2="#a6a3c9", sun="#fff0cf", sun2="#ffd99a",
            cloud="#fde6d2", cloud2="#efcabf", range1="#b9a9c3", range2="#9d95b6",
            fuji="#5b5f8f", fuji_shade="#4a4c7c", snow="#ffe2cc", snow_shade="#e6b9b6",
            lake="#a99fc4", lake2="#c2b2cf", refl="#8f88b4", refl_snow="#d6bccc", shadow=(40, 26, 56), dawn=True)


def main():
    outs = sys.argv[1:4]
    t0 = time.time()
    build(NOON, False).render(outs[0], (W, H), ss=3)
    t1 = time.time()
    build(NIGHT, True).render(outs[1], (W, H), ss=3)
    # wallpaper: best time = noon autumn; 2560x1600 from a 2560x1640 canvas cropped 20 design px at the top
    build(DAWN, False).render(outs[2], (2560, 1600), ss=2, crop_top=20)
    print("noon %.1fs total %.1fs" % (t1 - t0, time.time() - t0))


if __name__ == "__main__":
    main()
