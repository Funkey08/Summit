"""Aoraki / Mount Cook and Mount Tasman from Lake Matheson as a paper-cut diorama.
Usage: python aoraki.py <noon> <night> <wallpaper>

From references/aoraki/notes.md: two high white summits close together (Tasman left, Aoraki right and highest)
above a rim of dark rainforest, mirrored in a small black tannin lake; harakeke flax, tree ferns, raupo, a jetty
with visitors, a pukeko and a tui.
"""
import math
import random
import sys
import time

import numpy as np

from paper import Scene, W, H, band, circle, crescent, rect, scallop, wavy
from everest import runs, slope_shade, smooth

NOON = dict(
    sky0="#e4edf0", sky1="#c3dae6", sky2="#9fc2de", sun="#fae3a0", sun2="#f6d27e",
    far="#c6d0de", snow="#fbfbf8", snow_sh="#d0dbea", snow_sh2="#b9c6da", rock="#7c8496",
    bush="#2f4a36", bush2="#24402e", bush3="#1c3424", canopy="#3d5c40",
    lake="#2a2520", refl_snow="#8a8f98", refl_sh="#6f7580", refl_bush="#1a2018",
    flax="#4f6a32", flax2="#3f5828", stalk="#5a3a2a", flower="#c8372d", fern="#4f7e46", fern2="#3a6436", trunk="#3a2a22",
    boards="#8a6a4c", boards2="#6a4e38", person="#2f3440", jacket="#d0452f", jacket2="#e0a030",
    pukeko="#3a3f8a", beak="#d0302a", tui="#1f2a2a", tui2="#f4f4ee", lamp="#5f6672", raupo="#8a7a4a",
    shadow=(22, 30, 58), shadow_alpha=80,
    rock_lit="#8a90a0", sky_refl="#46525e", emergent="#263e2c",
)
NIGHT = dict(NOON,
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2",
    far="#2d3963", snow="#c3cfe6", snow_sh="#97a6c6", snow_sh2="#8392b6", rock="#2a3150",
    bush="#10161c", bush2="#0d1218", bush3="#0a0e12", canopy="#141c22",
    lake="#0c0e16", refl_snow="#4a5680", refl_sh="#3a4570", refl_bush="#080a0e",
    flax="#141a14", flax2="#101510", stalk="#1a1414", flower="#3a1a20", fern="#121a14", fern2="#0e150f", trunk="#0f0c0c",
    boards="#2a2626", boards2="#201c1c", person="#0f1014", jacket="#5c2530", jacket2="#7a6a34",
    pukeko="#1a1c30", beak="#3a1a20", tui="#0c0e0e", tui2="#55535a", lamp="#f5c75a", raupo="#22201a",
    shadow=(4, 6, 16), shadow_alpha=120,
    rock_lit="#323a5a", sky_refl="#161c30", emergent="#0c1014",
)
DAWN = dict(NOON,
    sky0="#f7d6b0", sky1="#e8b8b4", sky2="#a3a2cc", sun="#fff0cf", sun2="#ffd99a",
    far="#c7b8c8", snow="#ffe1cc", snow_sh="#e9bfbd", snow_sh2="#d3a8b0", refl_snow="#9a8088", refl_sh="#7a6a74",
    shadow=(40, 22, 48), rock_lit="#a08a98", rock="#7a6a80", sky_refl="#6a5a66", dawn=True)

MOON = (1170.0, 94.0)


def divide(n=900):
    pts = [(-20, 400), (80, 380), (180, 352), (280, 330), (360, 300), (430, 270), (480, 246), (520, 222), (546, 204),
           (566, 186), (584, 204), (606, 224), (640, 238), (672, 232), (700, 214), (728, 194), (752, 174), (774, 156),
           (794, 172), (824, 190), (870, 214), (920, 244), (980, 276), (1050, 304), (1130, 330), (1220, 352), (1300, 366)]
    xs = np.array([p[0] for p in pts], float)
    ys = np.array([p[1] for p in pts], float)
    nx = np.linspace(-20, W + 20, n)
    return nx, smooth(np.interp(nx, xs, ys), 3)


def flax(sc, x, y, h, p, seed=0):
    rnd = random.Random(seed)
    leaves = []
    for i in range(9):
        a = (i / 8 - 0.5) * 1.1 + rnd.uniform(-0.06, 0.06)
        hh = h * rnd.uniform(0.7, 1.0)
        tx, ty = x + math.sin(a) * hh, y - math.cos(a) * hh
        w = h * 0.045
        leaves.append([(x - w, y), (tx - w * 0.2, ty), (tx + w * 0.2, ty), (x + w, y)])
    sc.add(leaves[::2], p["flax"], sh=1.6)
    sc.add(leaves[1::2], p["flax2"], sh=1.6)
    sx = x + h * 0.1
    sc.add([(sx - 1.2, y - h * 0.4), (sx + h * 0.12 - 1.2, y - h * 1.35), (sx + h * 0.12 + 1.2, y - h * 1.35), (sx + 1.2, y - h * 0.4)],
           p["stalk"], sh=1.2)
    sc.add([circle(sx + h * 0.12 + (2.5 if k % 2 else -2.5), y - h * (1.0 + 0.1 * k), 2.6, n=10) for k in range(4)], p["flower"])


def tree_fern(sc, x, y, h, p, seed=0):
    rnd = random.Random(seed)
    sc.add([(x - h * 0.03, y), (x - h * 0.025, y - h), (x + h * 0.025, y - h), (x + h * 0.03, y)], p["trunk"], sh=2)
    # skirt of dead brown fronds hanging under the crown (says tree fern, not palm)
    sk = []
    for i in range(7):
        a = -math.pi / 2 + (i / 6 - 0.5) * 0.9
        L = h * 0.24
        sk.append([(x - h * 0.03, y - h), (x + math.cos(a) * L * 0.6, y - h - math.sin(a) * L), (x + h * 0.03, y - h)])
    sc.add(sk, p["stalk"], sh=1.2)
    fronds = []
    for i in range(12):
        a = math.pi * (0.06 + 0.88 * i / 11) + rnd.uniform(-0.04, 0.04)
        L = h * rnd.uniform(0.48, 0.62)
        cxs, cys = [], []
        for k in range(17):
            t = k / 16
            # arch: out along the angle, rising a little, then drooping at the tip
            cxs.append(x + math.cos(a) * L * t)
            cys.append(y - h - math.sin(a) * L * 0.55 * t + L * 0.55 * t * t * (0.4 + 0.6 * (1 - math.sin(a))))
        side1, side2 = [], []
        for k in range(17):
            t = k / 16
            w = h * 0.05 * (1 - t) ** 0.6 * (1.0 if k % 2 else 0.45)
            if k < 16:
                dx_, dy_ = cxs[k + 1] - cxs[k], cys[k + 1] - cys[k]
            n_ = math.hypot(dx_, dy_) or 1
            nx_, ny_ = -dy_ / n_, dx_ / n_
            side1.append((cxs[k] + nx_ * w, cys[k] + ny_ * w))
            side2.append((cxs[k] - nx_ * w, cys[k] - ny_ * w))
        fronds.append(side1 + side2[::-1])
    sc.add(fronds[::2], p["fern"], sh=1.8)
    sc.add(fronds[1::2], p["fern2"], sh=1.8)
    # a koru (uncurling frond) rising from the crown centre
    kx, ky = x + h * 0.02, y - h - h * 0.05
    sp = []
    for k in range(40):
        th = 4.2 * math.pi * k / 39
        r = h * 0.045 * (1 - k / 44)
        sp.append((kx + r * math.cos(th), ky - h * 0.04 - r * math.sin(th)))
    inner = [(px_ + (kx - px_) * 0.28, py_ + (ky - h * 0.04 - py_) * 0.28) for px_, py_ in sp]
    sc.add([(kx - 1.5, y - h), (kx - 1.0, ky - h * 0.02), (kx + 1.0, ky - h * 0.02), (kx + 1.5, y - h)], p["fern"])
    sc.add(sp + inner[::-1], p["fern"], sh=1)


def person(sc, x, y, k, p, col):
    sc.add([rect(x - 2.6 * k, y - 12 * k, x - 0.6 * k, y), rect(x + 0.6 * k, y - 12 * k, x + 2.6 * k, y),
            circle(x, y - 27 * k, 3.6 * k, n=16)], p["person"], sh=2)
    sc.add([(x - 5 * k, y - 23 * k), (x + 5 * k, y - 23 * k), (x + 5.5 * k, y - 11 * k), (x - 5.5 * k, y - 11 * k)], p[col], sh=2)


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 300, 6, 1.1, seed=151)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 140, 7, 1.5, phase=2.0, seed=153)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        sc.add(crescent(MOON[0], MOON[1], 32, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(41)
        stars = []
        for i in range(70):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 300)
            if sx < 600 and sy < 250 and rnd.random() < 0.6:
                continue
            if math.hypot(sx - MOON[0], sy - MOON[1]) < 60 or (sy > 150 and 380 < sx < 1100):
                continue
            r = rnd.uniform(1.5, 3.0)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    elif p.get("dawn"):
        sc.add(circle(1196, 326, 84, n=90), p["sky0"])
        sc.add(circle(1196, 326, 46, n=72), p["sun2"], sh=2)
        sc.add(circle(1196, 326, 33, n=60), p["sun"])
    else:
        sc.add(circle(1190, 92, 30), p["sun"], sh=3.5)
        sc.add(circle(1190, 92, 20), p["sun2"], sh=1.5)
    # the Divide: rock card, a snow mantle whose lower edge runs parallel to the skyline with broad glacier tongues
    # down to the bush (Fox/Franz Josef side), shade faces cut as one plane per summit
    dx, dy = divide()
    sc.add(band(dx, dy, 560.0), p["rock"], sh=4.5)
    sl = smooth(dy, 151) + 146 + 5 * np.sin(dx / 41.0) + 2 * np.sin(dx / 13.0)
    for gx, gd, gw in ((470, 60, 46), (690, 70, 52), (905, 64, 48), (1120, 50, 40)):
        sl = sl + gd * np.maximum(0.0, 1 - np.abs(dx - gx) / gw)
    sc.add(band(dx, dy, sl), p["snow"], sh=2)
    sc.add([(774, 156), (824, 190), (870, 214), (920, 244), (980, 276), (1050, 304), (990, 316), (900, 296),
            (830, 258)], p["snow_sh"])
    sc.add([(566, 186), (584, 204), (606, 224), (640, 238), (626, 262), (600, 284), (586, 240)], p["snow_sh"])
    # dark rainforest foothills: two sheets with scalloped canopy tops
    for k, (base, col, amp, seed) in enumerate(((440, "bush", 22, 157), (488, "bush2", 14, 159))):
        fx, fy = wavy(-20, W + 20, base, amp, 1.8 + k, seed=seed)
        fy = fy - 5 * np.abs(np.sin(fx / (11.0 + 4 * k)))
        sc.add(band(fx, fy, 600.0), p[col], sh=3.5)
    rnd = random.Random(161)
    crowns = [scallop(rnd.uniform(-10, 1290), rnd.uniform(500, 548), r, r * 0.6, lobes=6, phase=rnd.random() * 3, depth=0.16)
              for r in [rnd.uniform(10, 18) for _ in range(46)]]
    sc.add(crowns, p["canopy"], sh=1.2)
    # emergent kahikatea/rimu poking above the bush rim (narrow, round-topped columns)
    em = []
    fx0, fy0 = wavy(-20, W + 20, 440, 22, 1.8, seed=157)
    fy0 = fy0 - 5 * np.abs(np.sin(fx0 / 11.0))
    for x, hh in ((150, 46), (176, 34), (392, 40), (860, 52), (884, 38), (1180, 44), (640, 36)):
        y0 = float(np.interp(x, fx0, fy0)) + 14
        w = hh * 0.2
        em.append([(x - w, y0), (x - w * 1.1, y0 - hh * 0.6), (x - w * 0.6, y0 - hh * 0.92), (x, y0 - hh),
                   (x + w * 0.6, y0 - hh * 0.92), (x + w * 1.1, y0 - hh * 0.6), (x + w, y0)])
    sc.add(em, p["emergent"], sh=1.5)
    sx_, sy_ = wavy(-20, W + 20, 556, 4, 3, seed=163)
    sc.add(band(sx_, sy_, 600.0), p["bush3"], sh=2)
    # Lake Matheson: black mirror with the bush band and the two white peaks squeezed upside down
    ly0 = 566.0
    sc.add(rect(-20, ly0, W + 20, 745), p["sky_refl"], sh=0)
    sc.add(band(sx_, np.full_like(sx_, ly0), ly0 + 30 + 4 * np.sin(sx_ / 23.0)), p["refl_bush"], sh=0)
    dep = np.maximum(0.0, 300 - dy) * 0.9
    top_ = ly0 + 30 + 4 * np.sin(dx / 23.0)
    sc.add(band(dx, top_, top_ + dep), p["refl_snow"], sh=0)
    rnd = random.Random(167)
    rip = []
    for i in range(6):
        y = rnd.uniform(640, 716)
        x0 = rnd.uniform(-20, 900)
        L = rnd.uniform(180, 380)
        rip.append([(x0, y), (x0 + L / 2, y - 1.0), (x0 + L, y), (x0 + L / 2, y + 0.7)])
    sc.add(rip, p["refl_bush"])
    if night:
        # sparse moon glints on the black water under the moon
        sc.add([[(1150 + d, y), (1172 + d * 0.5, y - 1.2), (1196 - d, y), (1172 + d * 0.5, y + 1.2)]
                for d, y in ((0, 626), (8, 648), (14, 672), (6, 700))], p["sun"])
    # jetty / viewing platform into the lake with visitors
    jx0, jx1 = 470.0, 760.0
    sc.add([(jx0, 716), (jx1, 708), (jx1, 714), (jx0, 724)], p["boards"], sh=2.5)
    sc.add([rect(x, 712 - (x - jx0) * 0.028, x + 4, 736) for x in np.linspace(jx0 + 10, jx1 - 10, 7)], p["boards2"], sh=1.5)
    # lantern post at the jetty's end (lit at night)
    sc.add(rect(jx1 - 8, 668, jx1 - 5, 712), p["boards2"], sh=1.5)
    sc.add(rect(jx1 - 12, 660, jx1 - 1, 671), p["lamp"] if night else p["boards"], sh=1.2)
    if night:
        sc.add([[(jx1 - 14, 724), (jx1 + 1, 724), (jx1 - 3, 760), (jx1 - 10, 760)]], p["lamp"], alpha=90)
    for x, col, k in ((600, "jacket", 1.8), (626, "jacket2", 1.6), (700, "jacket", 1.4)):
        y = 718 - (x - jx0) * 0.028
        person(sc, x, y, k, p, col)
        if night:
            sc.add(circle(x, y - 28 * k, 1.8, n=8), p["lamp"])
    # near shore: raupo, flax with flower stalks, tree ferns framing, pukeko and a tui
    bx, by = wavy(-20, W + 20, 730, 4, 2.0, seed=171)
    sc.add(band(bx, by, H + 20), p["bush3"], sh=4)
    rnd = random.Random(173)
    raupo = []
    for i in range(30):
        x = rnd.uniform(380, 1000)
        if jx0 - 10 < x < jx1 + 10 and rnd.random() < 0.6:
            continue
        y = float(np.interp(x, bx, by)) + 4
        h = rnd.uniform(26, 44)
        raupo.append([(x - 1.2, y), (x - 0.4, y - h), (x + 0.4, y - h), (x + 1.2, y)])
        raupo.append(rect(x - 2, y - h * 0.85, x + 2, y - h * 0.65))
    sc.add(raupo, p["raupo"], sh=1)
    tree_fern(sc, 70, 790, 300, p, seed=1)
    tree_fern(sc, 1210, 790, 270, p, seed=2)
    for x, h, sd in ((190, 120, 3), (300, 90, 4), (1040, 110, 5), (1110, 80, 6)):
        flax(sc, x, float(np.interp(x, bx, by)) + 14, h, p, seed=sd)
    # pukeko on the shore by the reeds
    px, py = 880.0, float(np.interp(880, bx, by)) + 8
    sc.add([circle(px, py - 18, 11, n=24, ry=8), circle(px + 10, py - 30, 5, n=16), rect(px - 3, py - 10, px - 1, py),
            rect(px + 2, py - 10, px + 4, py)], p["pukeko"], sh=1.8)
    sc.add([(px + 13, py - 33), (px + 21, py - 30), (px + 13, py - 27)], p["beak"])
    if not night:
        tx, ty = 236.0, 470.0
        sc.add([[(tx - 12, ty - 2), (tx - 4, ty - 6), (tx, ty), (tx + 4, ty - 6), (tx + 12, ty - 2), (tx + 2, ty + 2), (tx - 2, ty + 2)]],
               p["tui"], sh=1.2)
    fy2 = 800 + 2 * np.sin(bx / 60.0)
    sc.add(band(bx, fy2, H + 20), p["bush3"], sh=3)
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
