"""Mount Rainier from Reflection Lakes as a paper-cut diorama. Usage: python rainier.py <noon> <night> <wallpaper>

From references/rainier/notes.md: a broad heavy volcano dome about three times wider than tall with an almost
flat top and a long gentle left skyline, Little Tahoma the only sharp peak on the right, glaciers white above grey
andesite ribs; a forested ridge of subalpine fir spires across the lake, a partial mirror, and a meadow bank of
lupine and paintbrush with hikers, a marmot and Clark's nutcrackers.
"""
import math
import random
import sys
import time

import numpy as np

from paper import Scene, W, H, band, circle, crescent, rect, scallop, wavy
from everest import runs, slope_shade, smooth
from denali import spruce

NOON = dict(
    sky0="#e4edf0", sky1="#c3dae6", sky2="#9fc2de", sun="#fae3a0", sun2="#f6d27e",
    far="#c6d0de", rock="#9a8f9c", rock_sh="#83788a", snow="#fbfbf8", snow_sh="#d3dceb", tahoma="#7d7282",
    ridge="#4d6a58", ridge2="#3c5848", fir="#2c4636", fir2="#23392c", snag="#e8e2d6",
    lake="#6f9cbc", refl="#9db8cc", refl_snow="#d1dee8", refl_fir="#3f5a4c",
    meadow="#7f9a4a", meadow2="#6a8640", meadow3="#55702f", lupine="#6a5ab0", brush="#d0405a", lily="#f6f2e2",
    person="#2f3440", jacket="#d0452f", jacket2="#e0a030", marmot="#8a6a44", bird="#9a9aa0", bird2="#2a2a30",
    lamp="#5f6672",
    shadow=(22, 30, 58), shadow_alpha=80,
)
NIGHT = dict(NOON,
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2",
    far="#2d3963", rock="#3a3f66", rock_sh="#30355a", snow="#c3cfe6", snow_sh="#97a6c6", tahoma="#2c3152",
    ridge="#161c2a", ridge2="#121724", fir="#0f141c", fir2="#0c1018", snag="#55535a",
    lake="#1f2a50", refl="#3a4670", refl_snow="#7584ab", refl_fir="#141a2a",
    meadow="#1e2430", meadow2="#1a1f2a", meadow3="#151924", lupine="#2a2648", brush="#3a1a24", lily="#55535a",
    person="#0f1014", jacket="#5c2530", jacket2="#7a6a34", marmot="#1a1612", bird="#2a2a30", bird2="#0f1014",
    lamp="#f5c75a",
    shadow=(4, 6, 16), shadow_alpha=120,
)
DAWN = dict(NOON,
    sky0="#f7d6b0", sky1="#e8b8b4", sky2="#a3a2cc", sun="#fff0cf", sun2="#ffd99a",
    far="#c7b8c8", rock="#b8909a", rock_sh="#9c7888", snow="#ffe1cc", snow_sh="#e9bfbd", tahoma="#94707e",
    lake="#a59cc4", refl="#c3b0c8", refl_snow="#f6d8cc", shadow=(40, 22, 48), dawn=True)

MOON = (1170.0, 94.0)


def volcano(n=900):
    pts = [(-20, 520), (100, 470), (220, 420), (340, 372), (440, 330), (520, 296), (580, 268), (630, 246), (680, 232),
           (730, 226), (780, 224), (820, 228), (860, 240), (900, 262), (940, 290), (968, 300), (990, 286), (1004, 268),
           (1014, 262), (1026, 276), (1050, 312), (1100, 360), (1170, 400), (1240, 432), (1300, 456)]
    xs = np.array([p[0] for p in pts], float)
    ys = np.array([p[1] for p in pts], float)
    nx = np.linspace(-20, W + 20, n)
    return nx, smooth(np.interp(nx, xs, ys), 7)


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 300, 6, 1.1, seed=121)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 140, 7, 1.5, phase=2.0, seed=123)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        sc.add(crescent(MOON[0], MOON[1], 32, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(39)
        stars = []
        for i in range(60):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 250)
            if sx < 600 and sy < 250 and rnd.random() < 0.6:
                continue
            if math.hypot(sx - MOON[0], sy - MOON[1]) < 60 or (380 < sx < 1150 and sy > 210):
                continue
            r = rnd.uniform(1.5, 3.0)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    elif p.get("dawn"):
        sc.add(circle(1180, 410, 90, n=90), p["sky0"])
        sc.add(circle(1180, 410, 46, n=72), p["sun2"], sh=2)
        sc.add(circle(1180, 410, 33, n=60), p["sun"])
    else:
        sc.add(circle(1190, 92, 30), p["sun"], sh=3.5)
        sc.add(circle(1190, 92, 20), p["sun2"], sh=1.5)
    # the volcano: grey-purple rock sheet, a snow mantle parallel to the skyline with broad glacier tongues,
    # shade cut along the right flank, Little Tahoma as a darker crag on the right shoulder
    vx, vy = volcano()
    sc.add(band(vx, vy, 640.0), p["rock"], sh=4.5)
    d = 208 + 60 * np.clip(1 - np.abs(vx - 760) / 420, 0, 1)
    for gx, gd, gw in ((560, 50, 40), (700, 66, 46), (850, 58, 42), (1000, 40, 36)):
        d = d + gd * np.maximum(0.0, 1 - np.abs(vx - gx) / gw)
    tah = (vx > 950) & (vx < 1060)
    bot = np.minimum(vy + d, 600.0)
    sc.add(band(vx, vy, bot), p["snow"], sh=2)
    # one straight shade plane down the right flank (east side), its lower edge a straight cut
    m = vx > 820
    ramp = np.clip((vx[m] - 820) / 300.0, 0, 1)
    sc.add(band(vx[m], vy[m], np.minimum(vy[m] + 110 * ramp ** 0.8, bot[m])), p["snow_sh"])
    sel = tah
    for r in runs(sel):
        env = np.sin(np.linspace(0, math.pi, len(r))) ** 0.9
        sc.add(band(vx[r], vy[r] + 1, vy[r] + 1 + env * 46), p["tahoma"], sh=1.2)
    # (no separate rock-rib cards: lens-shaped ribs read as tombstones on the snow edge)
    # forested ridge across the lake: two sheets of fir spires, white snags
    rx, ry = wavy(-20, W + 20, 520, 14, 1.6, seed=127)
    sc.add(band(rx, ry, 700.0), p["ridge"], sh=3.5)
    rnd = random.Random(131)
    firs = []
    for i in range(70):
        x = rnd.uniform(-10, 1290)
        y = float(np.interp(x, rx, ry)) + rnd.uniform(4, 40)
        firs.append((x, y, rnd.uniform(24, 44)))
    for x, y, h in sorted(firs, key=lambda t: t[1]):
        spruce(sc, x, y, h, p, tone="fir" if int(x) % 3 else "fir2")
    sc.add([[(x - 1.2, y), (x - 0.6, y - h), (x + 0.6, y - h), (x + 1.2, y)] for x, y, h in
            ((180, 580, 34), (720, 576, 30), (1010, 582, 36))], p["snag"], sh=1.2)
    rx2, ry2 = wavy(-20, W + 20, 596, 8, 2.3, seed=133)
    sc.add(band(rx2, ry2, 700.0), p["ridge2"], sh=3)
    # nearer row of firs on the lake's far shore, bigger, with a few silver snags
    firs = []
    for i in range(44):
        x = rnd.uniform(-10, 1290)
        y = float(np.interp(x, rx2, ry2)) + rnd.uniform(8, 30)
        firs.append((x, y, rnd.uniform(36, 58)))
    for x, y, h in sorted(firs, key=lambda t: t[1]):
        spruce(sc, x, y, h, p, tone="fir2" if int(x) % 3 else "fir")
    sc.add([[(x - 1.5, y), (x - 0.7, y - h), (x + 0.7, y - h), (x + 1.5, y)] for x, y, h in
            ((330, 622, 46), (880, 618, 40), (1130, 624, 50))], p["snag"], sh=1.2)
    # Reflection Lake: partial mirror (dark fir band, then the snowy top squeezed), ripples
    ly0 = 630.0
    sc.add(rect(-20, ly0, W + 20, 724), p["lake"], sh=0)
    dep = np.maximum(0.0, 330 - vy) * 0.55
    sc.add(band(vx, np.full_like(vx, ly0 + 22), ly0 + 22 + dep), p["refl_snow"], sh=0)
    fx, fy = wavy(-20, W + 20, ly0 + 22, 4, 4, seed=137)
    sc.add(band(fx, np.full_like(fx, ly0), fy), p["refl_fir"], sh=0)
    rnd = random.Random(139)
    rip = []
    for i in range(7):
        y = rnd.uniform(650, 716)
        x0 = rnd.uniform(-20, 900)
        L = rnd.uniform(200, 420)
        rip.append([(x0, y), (x0 + L / 2, y - 1.1), (x0 + L, y), (x0 + L / 2, y + 0.8)])
    sc.add(rip, p["lake"])
    # meadow bank: lupine and paintbrush drifts, avalanche lilies, hikers, a marmot on a rock, nutcrackers
    bx, by = wavy(-20, W + 20, 724, 5, 2.0, seed=141)
    sc.add(band(bx, by, H + 20), p["meadow"], sh=4)
    rnd = random.Random(143)
    lup, brush, lily = [], [], []
    for i in range(240):
        x = rnd.uniform(-10, 1290)
        if 480 < x < 720 and rnd.random() < 0.7:
            continue
        y = float(np.interp(x, bx, by)) + rnd.uniform(6, 70)
        r = rnd.uniform(2.2, 4.0)
        kind = rnd.random()
        if kind < 0.5:
            lup.append([(x - r * 0.6, y), (x, y - r * 3.2), (x + r * 0.6, y)])
        elif kind < 0.8:
            brush.append([(x - r * 0.5, y), (x, y - r * 2.4), (x + r * 0.5, y)])
        else:
            lily.append(circle(x, y - r, r * 0.7, n=8))
    sc.add(lup, p["lupine"], sh=0.8)
    sc.add(brush, p["brush"], sh=0.8)
    sc.add(lily, p["lily"], sh=0.6)
    # tree islands framing the meadow
    for x, h, t in ((36, 190, "fir2"), (92, 130, "fir"), (128, 92, "fir2"), (1196, 120, "fir"), (1246, 176, "fir2")):
        spruce(sc, x, float(np.interp(x, bx, by)) + 16, h, p, tone=t)
    sc.add([[(x - 2, y), (x - 1, y - h), (x + 1, y - h), (x + 2, y)] for x, y, h in ((160, 742, 80),)], p["snag"], sh=1.5)
    for x, col, k in ((560, "jacket", 1.8), (590, "jacket2", 1.6)):
        y = float(np.interp(x, bx, by)) + 18
        sc.add([rect(x - 2.6 * k, y - 12 * k, x - 0.6 * k, y), rect(x + 0.6 * k, y - 12 * k, x + 2.6 * k, y),
                circle(x, y - 27 * k, 3.6 * k, n=16), rect(x + 6 * k, y - 20 * k, x + 6.8 * k, y)], p["person"], sh=2)
        sc.add(rect(x - 8.5 * k, y - 22 * k, x - 4 * k, y - 12 * k), p["meadow3"], sh=1.5)
        sc.add([(x - 5 * k, y - 23 * k), (x + 5 * k, y - 23 * k), (x + 5.5 * k, y - 11 * k), (x - 5.5 * k, y - 11 * k)], p[col], sh=2)
        if night:
            sc.add(circle(x, y - 28 * k, 1.8, n=8), p["lamp"])
    sc.add(circle(980, 760, 30, n=30, ry=13), p["rock_sh"], sh=3)
    m = 1.6
    sc.add([circle(978, 742, 7 * m, n=20, ry=5 * m), circle(984, 732, 4 * m, n=16), rect(972, 742, 976, 748)], p["marmot"], sh=1.5)
    if not night:
        for x, y, s in ((380, 470, 1.4), (420, 452, 1.1)):
            sc.add([(x - 10 * s, y - 2 * s), (x - 4 * s, y - 6 * s), (x, y), (x + 4 * s, y - 6 * s), (x + 10 * s, y - 2 * s),
                    (x + 2 * s, y + 1 * s), (x - 2 * s, y + 1 * s)], p["bird"], sh=1.2)
    fy2 = 800 + 2 * np.sin(bx / 60.0)
    sc.add(band(bx, fy2, H + 20), p["meadow3"], sh=3)
    if night:
        # Camp Muir's huts lit on the snow and a line of climbers' headlamps heading for the summit
        sc.add([rect(630, 368, 644, 378), rect(647, 366, 658, 377), [(628, 369), (637, 362), (646, 369)],
                [(645, 367), (652.5, 360), (660, 367)]], p["tahoma"], sh=1)
        sc.add([rect(634, 371, 637, 374), rect(650, 369, 653, 372)], p["lamp"])
        sc.add([circle(x, y, 1.9, n=8) for x, y in ((668, 356), (680, 344), (692, 333), (705, 321), (716, 309))], p["lamp"])
    return sc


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
