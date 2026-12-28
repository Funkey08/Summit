"""Mount Kenya from the upper Mackinder Valley as a paper-cut diorama. Usage: python mount-kenya.py <noon> <night> <wallpaper>

From references/mount-kenya/notes.md: Batian and Nelion as twin rock towers split by the Gate of the Mists, Point
Lenana lower on the left, dark brown-grey organ-pipe walls with ice only in gullies, pale scree and moraines below;
the valley with giant groundsels (fat shaggy stems, cabbage rosettes), lobelias, Shipton's Camp, porters and tents.
"""
import math
import random
import sys
import time

import numpy as np

from paper import Scene, W, H, band, circle, crescent, rect, scallop, wavy
from everest import runs, slope_shade, smooth

NOON = dict(
    sky0="#e4edf0", sky1="#c3dae6", sky2="#9fc2de", sun="#fae3a0", sun2="#f6d27e", cloud="#fbfaf4",
    far="#b9c2cf", rock="#6e6260", rock_lit="#8a7a70", rock_sh="#564c4c", ice="#eef3f7", ice_sh="#cbd6e4",
    scree="#bdb3a4", scree2="#a89e90", moraine="#9a9080", valley="#9a9a5a", valley2="#86884c", tussock="#b5a45c",
    stem="#5a4a3c", stem2="#7a6650", rosette="#6f8a4a", rosette2="#58733a", lobelia="#7a8a5a", lobelia2="#5f6f46",
    hut="#9a8e80", roof="#3f6a4a", window="#3a3430", tent="#e0a030", tent2="#2f63b8",
    person="#2f3440", jacket="#d0452f", jacket2="#3f9a55", load="#c9a24a",
    k_black="#1c1c1c", k_red="#bb2a2a", k_green="#2f7a3a", k_white="#f4f2ec", pole="#5a4a3c", hyrax="#7a6450",
    lamp="#5f6672",
    shadow=(22, 30, 58), shadow_alpha=80,
)
NIGHT = dict(NOON,
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2", cloud="#3b4775",
    far="#2d3963", rock="#262a44", rock_lit="#2e3350", rock_sh="#1e2138", ice="#b9c6e0", ice_sh="#8c9ac0",
    scree="#3a3d52", scree2="#32354a", moraine="#2a2d40", valley="#1c2028", valley2="#181b22", tussock="#262a2a",
    stem="#141214", stem2="#1c1a1a", rosette="#16201a", rosette2="#121a14", lobelia="#1a2018", lobelia2="#141a12",
    hut="#3a3a46", roof="#1a2620", window="#f5c75a", tent="#f5c75a", tent2="#3a4a7a",
    person="#0f1014", jacket="#5c2530", jacket2="#244034", load="#4a4028",
    k_black="#0c0c0c", k_red="#4a1a1e", k_green="#1a3020", k_white="#6a6a72", pole="#121216", hyrax="#1c1816",
    lamp="#f5c75a",
    shadow=(4, 6, 16), shadow_alpha=120,
)
DAWN = dict(NOON,
    sky0="#f7d6b0", sky1="#e8b8b4", sky2="#a3a2cc", sun="#fff0cf", sun2="#ffd99a", cloud="#ffe6d8",
    far="#c7b8c8", rock="#8a6460", rock_lit="#b07a64", rock_sh="#6a4c50", ice="#ffe1cc", ice_sh="#e9bfbd",
    scree="#d4b8a4", scree2="#c0a492", shadow=(40, 22, 48))

MOON = (1170.0, 94.0)


def towers(n=1000):
    pts = [(-20, 470), (120, 440), (220, 410), (300, 372), (350, 330), (380, 300), (402, 280), (420, 272), (440, 280),
           (470, 310), (520, 330), (580, 320), (620, 290), (646, 250), (660, 236), (676, 238), (690, 208), (706, 176),
           (718, 160), (728, 156), (738, 166), (748, 190), (756, 196), (766, 172), (778, 146), (790, 136), (802, 140),
           (814, 160), (826, 196), (844, 224), (870, 236), (900, 262), (930, 270), (960, 300), (1010, 330), (1080, 356),
           (1160, 380), (1240, 400), (1300, 412)]
    xs = np.array([p[0] for p in pts], float)
    ys = np.array([p[1] for p in pts], float)
    nx = np.linspace(-20, W + 20, n)
    return nx, smooth(np.interp(nx, xs, ys), 3)


def groundsel(sc, x, y, h, p, seed=0, branches=2):
    """Giant groundsel: fat shaggy stems (candelabra), each topped by an upright cabbage rosette ~2x stem width."""
    rnd = random.Random(seed)
    stems, ros, ros2 = [], [], []
    w = h * 0.075
    fork = y - h * 0.34
    tops = [(x, y - h)]
    for b in range(branches - 1):
        dx = (b + 1) * h * 0.2 * (1 if b % 2 == 0 else -1)
        tops.append((x + dx, y - h * rnd.uniform(0.72, 0.86)))
    stems.append([(x - w, y), (x - w * 0.95, y - h + w), (x + w * 0.95, y - h + w), (x + w, y)])
    for tx, ty in tops[1:]:
        s = 1 if tx > x else -1
        # candelabra arm: a short elbow out of the trunk, then a fat vertical column
        stems.append([(x, fork - w * 0.6), (tx - s * w * 0.9, fork - w * 0.6), (tx - s * w * 0.9, ty + w),
                      (tx + s * w * 0.9, ty + w), (tx + s * w * 0.9, fork + w * 0.9), (x, fork + w * 0.9)])
    for tx, ty in tops:
        rw = w * 2.0
        ros.append(scallop(tx, ty - rw * 0.2, rw, rw * 0.95, lobes=9, phase=rnd.random() * 3, depth=0.2))
        ros2.append(scallop(tx, ty - rw * 0.5, rw * 0.55, rw * 0.55, lobes=7, phase=rnd.random() * 3, depth=0.2))
    sc.add(stems, p["stem"], sh=2)
    sc.add([[(x - w * 0.9, y - h * k), (x + w * 0.9, y - h * k - 3), (x + w * 0.9, y - h * k + 2), (x - w * 0.9, y - h * k + 5)]
            for k in (0.12, 0.24, 0.36)], p["stem2"])
    sc.add(ros, p["rosette2"], sh=2)
    sc.add(ros2, p["rosette"], sh=1)


def lobelia(sc, x, y, h, p):
    w = h * 0.12
    body = [(x - w, y), (x - w * 1.05, y - h * 0.6), (x - w * 0.7, y - h * 0.9), (x, y - h), (x + w * 0.7, y - h * 0.9),
            (x + w * 1.05, y - h * 0.6), (x + w, y)]
    sc.add(body, p["lobelia2"], sh=1.8)
    sc.add([[(x - w * 0.5, y - h * (0.2 + 0.18 * k)), (x, y - h * (0.28 + 0.18 * k)), (x + w * 0.5, y - h * (0.2 + 0.18 * k))]
            for k in range(4)], p["lobelia"])


def person(sc, x, y, k, p, col, load=False):
    sc.add([rect(x - 2.6 * k, y - 12 * k, x - 0.6 * k, y), rect(x + 0.6 * k, y - 12 * k, x + 2.6 * k, y),
            circle(x, y - 27 * k, 3.6 * k, n=16)], p["person"], sh=2)
    sc.add([(x - 5 * k, y - 23 * k), (x + 5 * k, y - 23 * k), (x + 5.5 * k, y - 11 * k), (x - 5.5 * k, y - 11 * k)], p[col], sh=2)
    if load:
        sc.add(rect(x - 6 * k, y - 36 * k, x + 6 * k, y - 29.5 * k), p["load"], sh=1.5)


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 300, 6, 1.1, seed=181)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 140, 7, 1.5, phase=2.0, seed=183)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        sc.add(crescent(MOON[0], MOON[1], 32, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(43)
        stars = []
        for i in range(70):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 300)
            if sx < 600 and sy < 250 and rnd.random() < 0.6:
                continue
            if math.hypot(sx - MOON[0], sy - MOON[1]) < 60 or (sy > 120 and 330 < sx < 1000):
                continue
            r = rnd.uniform(1.5, 3.0)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    else:
        sc.add(circle(1190, 92, 30), p["sun"], sh=3.5)
        sc.add(circle(1190, 92, 20), p["sun2"], sh=1.5)
    # the rock towers: one dark sheet, lit columns on the left of each tower, ice only in two gullies
    tx, ty = towers()
    sc.add(band(tx, ty, 600.0), p["rock"], sh=4.5)
    slope_shade(sc, tx, ty, 60, p["rock_sh"], thresh=0.5)
    # (no separate lit columns or ice strips: on a paper face they read as pasted posts and stickers)
    # lower buttresses: a stacked lighter card in front of the towers' foot for depth
    t2 = smooth(ty, 141) + 150 + 14 * np.sin(tx / 47.0 + 0.6)
    t2 = np.maximum(t2, ty + 60)
    sc.add(band(tx, t2, 600.0), p["rock_lit"], sh=3)
    slope_shade(sc, tx, t2, 30, p["rock"], thresh=0.3)
    gl = float(np.interp(424, tx, ty))
    sc.add([(408, gl + 4), (440, gl + 6), (452, gl + 26), (420, gl + 30)], p["ice"], sh=1.2)
    # pale scree apron under the walls, tongues up the gullies, then moraines
    sx, sy = wavy(-20, W + 20, 470, 10, 2.0, seed=187)
    sy = sy - 30 * np.exp(-((sx - 752) / 40.0) ** 2) - 24 * np.exp(-((sx - 838) / 30.0) ** 2)
    sc.add(band(sx, sy, 700.0), p["scree"], sh=3)
    mx, my = wavy(-20, W + 20, 530, 12, 2.6, seed=189)
    sc.add(band(mx, my, 700.0), p["moraine"], sh=3)
    vx, vy = wavy(-20, W + 20, 580, 6, 2.0, seed=191)
    sc.add(band(vx, vy, H + 20), p["valley"], sh=3.5)
    rnd = random.Random(193)
    tus = [scallop(rnd.uniform(0, 1280), rnd.uniform(600, 690), r, r * 0.5, lobes=6, phase=rnd.random() * 3, depth=0.2)
           for r in [rnd.uniform(6, 11) for _ in range(60)]]
    sc.add(tus, p["tussock"], sh=1)
    # Shipton's Camp: stone hut with a green roof, tents, a Kenya flag, porters with loads, a hyrax
    hx0, hy0 = 880.0, 640.0
    sc.add(rect(hx0, hy0 - 30, hx0 + 90, hy0), p["hut"], sh=2.5)
    sc.add([(hx0 - 4, hy0 - 29), (hx0 + 45, hy0 - 48), (hx0 + 94, hy0 - 29)], p["roof"], sh=2.5)
    sc.add([rect(hx0 + 12 + i * 24, hy0 - 22, hx0 + 22 + i * 24, hy0 - 12) for i in range(3)], p["window"])
    for i, (x, c) in enumerate(((1000, "tent"), (1040, "tent2"), (1082, "tent"))):
        sc.add([(x - 18, hy0 + 4 + i), (x, hy0 - 20 + i), (x + 18, hy0 + 4 + i)], p[c], sh=2)
    fx0 = 860.0
    sc.add(rect(fx0 - 1.5, hy0 - 90, fx0 + 1.5, hy0), p["pole"], sh=1.5)
    fw, fh = 42.0, 28.0
    fy0 = hy0 - 90
    sc.add(rect(fx0 + 1.5, fy0, fx0 + 1.5 + fw, fy0 + fh), p["k_white"], sh=1.5)
    sc.add(rect(fx0 + 1.5, fy0, fx0 + 1.5 + fw, fy0 + fh * 0.3), p["k_black"])
    sc.add(rect(fx0 + 1.5, fy0 + fh * 0.36, fx0 + 1.5 + fw, fy0 + fh * 0.64), p["k_red"])
    sc.add(rect(fx0 + 1.5, fy0 + fh * 0.7, fx0 + 1.5 + fw, fy0 + fh), p["k_green"])
    for x, col, k, ld in ((560, "jacket", 1.8, True), (600, "jacket2", 1.7, True), (640, "jacket", 1.6, False)):
        y = float(np.interp(x, vx, vy)) + 70
        person(sc, x, y, k, p, col, load=ld)
        if night:
            sc.add(circle(x, y - 28 * k, 1.9, n=8), p["lamp"])
    # groundsel groves and lobelias in two depth bands, big ones framing the foreground
    for x, h, b, sd in ((150, 120, 3, 1), (240, 80, 2, 2), (330, 60, 1, 3), (1000, 70, 2, 4), (1150, 110, 3, 5)):
        groundsel(sc, x, float(np.interp(x, vx, vy)) + 60, h, p, seed=sd, branches=b)
    for x, h in ((420, 40), (460, 30), (760, 36), (800, 28)):
        lobelia(sc, x, float(np.interp(x, vx, vy)) + 70, h, p)
    gx, gy = wavy(-20, W + 20, 740, 4, 2.0, seed=197)
    sc.add(band(gx, gy, H + 20), p["valley2"], sh=4)
    groundsel(sc, 50, 790, 250, p, seed=7, branches=3)
    groundsel(sc, 1230, 792, 220, p, seed=8, branches=2)
    lobelia(sc, 1110, 772, 80, p)
    sc.add([circle(330, 752, 22, n=24, ry=11)], p["scree2"], sh=2)
    sc.add([circle(330, 736, 8, n=16, ry=6), circle(338, 730, 4.5, n=12)], p["hyrax"], sh=1.5)
    fy2 = 800 + 2 * np.sin(gx / 60.0)
    sc.add(band(gx, fy2, H + 20), p["valley2"], sh=3)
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
