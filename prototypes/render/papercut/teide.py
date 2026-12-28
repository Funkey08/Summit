"""Pico del Teide from El Portillo as a paper-cut diorama. Usage: python teide.py <noon> <night> <wallpaper>

From references/teide/notes.md: a dark chocolate-brown stratovolcano with a two-step summit (La Rambleta shoulder
plus the small Piton tip, pale pumice cap), Montana Blanca's low pale dome at its left foot, ochre caldera floor;
red tajinaste spires, white retama broom, a lava flow, a cyclist and hikers on the road, and the observatory domes.
"""
import math
import random
import sys
import time

import numpy as np

from paper import Scene, W, H, band, circle, crescent, rect, scallop, wavy
from everest import runs, slope_shade, smooth

NOON = dict(
    sky0="#e6eef0", sky1="#c3dae8", sky2="#9cc2e0", sun="#fae3a0", sun2="#f6d27e",
    far="#c9c2c8", cone="#6a5048", cone_sh="#523c38", pumice="#e2d2b0", pumice_sh="#c9b690", blanca="#dccaa4",
    lava="#3a302e", lava2="#4a3c38", floor="#c99a5c", floor2="#b8854a", floor3="#a3703e",
    retama="#f2efe4", retama2="#7a8a4a", taji="#c8372d", taji2="#8a2a2a", stem="#6a7a3a",
    road="#4a4648", line="#f2efe4", dome="#f4f4f0", dome2="#c9ccd2",
    person="#2f3440", jacket="#d0452f", jacket2="#2f63b8", bike="#2a2a30", lizard="#3a5a3a", lamp="#5f6672",
    shadow=(30, 26, 48), shadow_alpha=80,
    cone_lit="#7a5e52", rust="#8a4a32", rust2="#6a3a2a", pine="#3f5a3a", pine2="#2f4630", trail="#c8b48c",
    heli="#b8bca8", cloud="#fbfaf4", taji_lit="#e2685a",
)
NIGHT = dict(NOON,
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2",
    far="#2d3963", cone="#22233a", cone_sh="#1a1b30", pumice="#7a7e9c", pumice_sh="#5e6280", blanca="#4a4e6a",
    lava="#121218", lava2="#18181f", floor="#2e2a36", floor2="#28242f", floor3="#211e28",
    retama="#6a6e80", retama2="#1e2420", taji="#3a1a24", taji2="#2a1218", stem="#1a2018",
    road="#16161c", line="#4a4a58", dome="#9fa3b4", dome2="#5a5e70",
    person="#0f1014", jacket="#5c2530", jacket2="#24386a", bike="#0c0c10", lizard="#141a14", lamp="#f5c75a",
    shadow=(4, 6, 16), shadow_alpha=120,
    cone_lit="#26273f", rust="#2a2028", rust2="#201820", pine="#141a1a", pine2="#101414", trail="#5a5e78",
    heli="#3a3e4c", cloud="#3b4775", taji_lit="#4a2430",
)
DAWN = dict(NOON,
    sky0="#f7d6b0", sky1="#e8b8b4", sky2="#a3a2cc", sun="#fff0cf", sun2="#ffd99a",
    far="#c7b0c0", cone="#8a5a50", cone_sh="#6a4448", pumice="#f6d6b8", pumice_sh="#e0b89c", blanca="#f0d0b0",
    floor="#d8a06a", floor2="#c88c58", shadow=(40, 22, 48), cone_lit="#97604f", cloud="#ffe6d8", dawn=True)

MOON = (1170.0, 94.0)


def cone(n=900):
    pts = [(-20, 560), (120, 548), (260, 520), (380, 470), (480, 410), (560, 350), (620, 296), (668, 252), (700, 228),
           (724, 216), (752, 212), (772, 206), (780, 190), (788, 176), (800, 172), (812, 178), (822, 196), (840, 214),
           (880, 236), (940, 276), (1010, 324), (1090, 376), (1180, 430), (1300, 480)]
    xs = np.array([p[0] for p in pts], float)
    ys = np.array([p[1] for p in pts], float)
    nx = np.linspace(-20, W + 20, n)
    return nx, smooth(np.interp(nx, xs, ys), 5)


def tajinaste(sc, x, y, h, p):
    """Tajinaste rojo: a narrow, round-topped cone of red florets on a silver-green leaf rosette."""
    w = h * 0.12
    spire = [(x - w, y - h * 0.16), (x - w * 0.98, y - h * 0.55), (x - w * 0.75, y - h * 0.82), (x - w * 0.42, y - h * 0.95),
             (x, y - h), (x + w * 0.42, y - h * 0.95), (x + w * 0.75, y - h * 0.82), (x + w * 0.98, y - h * 0.55),
             (x + w, y - h * 0.16)]
    ros = []
    for i in range(9):
        a = math.pi * (0.08 + 0.84 * i / 8)
        L = w * 2.2
        ros.append([(x - w * 0.3, y), (x + math.cos(a) * L - 2, y - math.sin(a) * L * 0.55),
                    (x + math.cos(a) * L + 2, y - math.sin(a) * L * 0.55), (x + w * 0.3, y)])
    sc.add(ros, p["heli"] if "heli" in p else p["stem"], sh=1.2)
    sc.add(spire, p["taji"], sh=1.8)
    # florets: offset rows of small dark notches, a lit column of paler florets on the sun side
    fl, lit = [], []
    rows = int(h / 9)
    for k in range(rows):
        t = 0.2 + 0.72 * k / max(1, rows - 1)
        yy = y - h * t
        half = w * (1.0 - max(0.0, t - 0.55) * 1.6)
        n = 3 if half > w * 0.5 else 2
        for j in range(n):
            xx = x - half * 0.7 + (j + 0.5 * (k % 2)) * (1.4 * half / max(1, n - 0.5))
            if abs(xx - x) > half * 0.85:
                continue
            fl.append([(xx - 2.2, yy), (xx, yy + 2.6), (xx + 2.2, yy), (xx, yy + 1.0)])
        lit.append([(x + half * 0.35, yy - 1.5), (x + half * 0.7, yy), (x + half * 0.35, yy + 1.5)])
    sc.add(fl, p["taji2"])
    sc.add(lit, p["taji_lit"])


def retama(sc, x, y, r, p, seed=0):
    sc.add(scallop(x, y - r * 0.55, r, r * 0.6, lobes=8, phase=seed, depth=0.18), p["retama2"], sh=1.8)
    rnd = random.Random(seed)
    sc.add([circle(x + rnd.uniform(-0.8, 0.8) * r, y - r * 0.55 + rnd.uniform(-0.45, 0.3) * r, r * 0.12, n=8) for _ in range(14)],
           p["retama"])


def person(sc, x, y, k, p, col):
    sc.add([rect(x - 2.6 * k, y - 12 * k, x - 0.6 * k, y), rect(x + 0.6 * k, y - 12 * k, x + 2.6 * k, y),
            circle(x, y - 27 * k, 3.6 * k, n=16)], p["person"], sh=2)
    sc.add([(x - 5 * k, y - 23 * k), (x + 5 * k, y - 23 * k), (x + 5.5 * k, y - 11 * k), (x - 5.5 * k, y - 11 * k)], p[col], sh=2)


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 300, 6, 1.1, seed=201)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 140, 7, 1.5, phase=2.0, seed=203)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        # the Milky Way over Las Canadas (one of Europe's darkest skies): a soft pale band of cut tissue, stepped
        # in two layers, rising from behind the cone toward the upper right, with a dust of tiny stars
        for wid, alpha in ((70, 34), (34, 40)):
            t = np.linspace(0, 1, 60)
            mx_ = 1080 - 250 * t
            my_ = 420 - 460 * t + 10 * np.sin(t * 7.0)
            ww = wid * (0.5 + 0.5 * np.sin(t * math.pi)) * (1 + 0.18 * np.sin(t * 17.0 + wid) + 0.1 * np.sin(t * 41.0))
            sc.add(list(zip(mx_ - ww * 0.88, my_ + ww * 0.48)) + list(zip((mx_ + ww * 0.88)[::-1], (my_ - ww * 0.48)[::-1])),
                   (190, 200, 235), alpha=alpha)
        rmw = random.Random(53)
        dust = []
        for i in range(90):
            t = rmw.random()
            x0, y0 = 1080 - 250 * t, 420 - 460 * t + 10 * math.sin(t * 7.0)
            x0 += rmw.gauss(0, 22)
            y0 += rmw.gauss(0, 10)
            if math.hypot(x0 - MOON[0], y0 - MOON[1]) < 50:
                continue
            dust.append(circle(x0, y0, rmw.uniform(0.6, 1.2), n=6))
        sc.add(dust, p["sun"])
        sc.add(crescent(MOON[0], MOON[1], 32, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(47)
        stars = []
        for i in range(90):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 330)
            if sx < 600 and sy < 250 and rnd.random() < 0.5:
                continue
            if math.hypot(sx - MOON[0], sy - MOON[1]) < 60 or (sy > 160 and 560 < sx < 1050):
                continue
            r = rnd.uniform(1.4, 3.0)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    elif p.get("dawn"):
        # low sun glowing just above the horizon, half behind the cone's right flank
        sc.add(circle(1185, 392, 92, n=90), p["cloud"])
        sc.add(circle(1185, 392, 48, n=72), p["sun2"], sh=2)
        sc.add(circle(1185, 392, 34, n=60), p["sun"])
    else:
        sc.add(circle(1190, 92, 30), p["sun"], sh=3.5)
        sc.add(circle(1190, 92, 20), p["sun2"], sh=1.5)
    # caldera wall far behind (low), then the cone: brown sheet, pale pumice cap on the two-step summit, a few broad
    # dark lava fingers from below the cap (blunt, not stripes), shade on the right flank
    fx, fy = wavy(-20, W + 20, 500, 10, 2.0, seed=205)
    sc.add(band(fx, fy, 700.0), p["far"], sh=2.5)
    cx, cy = cone()
    sc.add(band(cx, cy, 700.0), p["cone"], sh=4.5)
    # radial lava ribs: broad lit wedges fanning down the left flank from under the shoulder (low contrast)
    ribs = []
    for ax, wb in ((600, 46), (668, 60), (724, 52), (770, 40)):
        ay = float(np.interp(ax, cx, cy)) + 34
        bc = 800 + (ax - 800) * 2.4
        ribs.append([(ax - 4, ay), (ax + 4, ay), ((ax + bc) / 2 + wb * 0.22 + 6, (ay + 600) / 2), (bc + wb * 0.5, 600),
                     (bc - wb * 0.5, 600), ((ax + bc) / 2 - wb * 0.1 + 6, (ay + 600) / 2 + 8)])
    sc.add(ribs, p["cone_lit"])
    rgt = cx > 800
    for r in runs(rgt):
        env = np.sin(np.linspace(0, math.pi, len(r))) ** 0.5
        sc.add(band(cx[r], cy[r], cy[r] + env * 70), p["cone_sh"])
    capm = (cx > 690) & (cx < 860)
    for r in runs(capm):
        env = np.sin(np.linspace(0, math.pi, len(r))) ** 0.7
        sc.add(band(cx[r], cy[r], cy[r] + env * 34), p["pumice"], sh=1.5)
    # (no separate lava fingers on the cone: small dark wedges read as stickers)
    # Montana Blanca: low pale dome at the left foot (cosine profile, no vertical sides)
    bx = np.linspace(360, 820, 200)
    by = 562 - 122 * np.cos(np.clip((bx - 590) / 230, -1, 1) * math.pi / 2) ** 1.6
    sc.add(band(bx, by, 700.0), p["blanca"], sh=3)
    # the pale zigzag of the Montana Blanca trail
    zz = [(470, 556), (560, 520), (520, 500), (600, 472), (566, 458), (624, 446)]
    sc.add([[(x0, y0), (x1, y1), (x1, y1 + 3), (x0, y0 + 3)] for (x0, y0), (x1, y1) in zip(zz[:-1], zz[1:])], p["trail"])
    # Canary pines along the caldera rim at the far left, round the observatory
    pines = []
    for x in (10, 34, 58, 84, 108, 128):
        y0 = float(np.interp(x, fx, fy)) + 4
        hh = 26 + (x * 7 % 11)
        pines.append([(x - 7, y0), (x - 2, y0 - hh * 0.5), (x - 6, y0 - hh * 0.5), (x, y0 - hh), (x + 6, y0 - hh * 0.5),
                      (x + 2, y0 - hh * 0.5), (x + 7, y0)])
    sc.add(pines, p["pine"], sh=1.2)
    # caldera floor: ochre plains, a black lava flow tongue, observatory-free (they're behind) — then the road
    px, py = wavy(-20, W + 20, 540, 6, 2.2, seed=207)
    sc.add(band(px, py, H + 20), p["floor"], sh=3.5)
    lx = np.linspace(700, 1300, 200)
    ly = 560 + 10 * np.sin(lx / 40.0)
    env = np.clip((lx - 700) / 140, 0, 1) ** 0.8
    sc.add(band(lx, ly + 13 * (1 - env), ly + 13 + env * (13 + 12 * np.sin(lx / 23.0) ** 2)), p["lava"], sh=2)
    # malpais: a lumpy dark lava band with rusty tops across the left plain, ending in blocks
    mxs = np.linspace(-20, 660, 240)
    mtop = 560 - 9 * np.abs(np.sin(mxs / 17.0)) - 5 * np.abs(np.sin(mxs / 7.3 + 1.0))
    mbot = 576 + 4 * np.sin(mxs / 29.0)
    tap = np.clip((660 - mxs) / 80.0, 0, 1)
    sc.add(band(mxs, mbot - (mbot - mtop) * tap, mbot), p["lava2"], sh=2)
    rnd = random.Random(213)
    rt = []
    for i in range(16):
        x = rnd.uniform(0, 600)
        y = float(np.interp(x, mxs, mtop)) + 2
        w = rnd.uniform(8, 16)
        rt.append([(x - w, y + 4), (x - w * 0.4, y - 2), (x + w * 0.5, y - 1), (x + w, y + 4)])
    sc.add(rt, p["rust2"])
    # rust lava blocks strewn over the floor (two sizes by depth)
    blocks = []
    for i in range(12):
        x = rnd.uniform(20, 1260)
        y = rnd.uniform(600, 646)
        s = 6 + (y - 600) * 0.2 + rnd.uniform(0, 4)
        blocks.append([(x - s, y), (x - s * 0.7, y - s * 0.8), (x + s * 0.1, y - s), (x + s * 0.9, y - s * 0.5), (x + s, y)])
    sc.add(blocks, p["rust"], sh=1.5)
    rnd = random.Random(209)
    for i in range(40):
        x = rnd.uniform(-10, 1290)
        y = rnd.uniform(580, 650)
        retama(sc, x, y, 7 + (y - 580) * 0.16 + rnd.uniform(0, 4), p, seed=i)
    # road with a centre line, a cyclist and two hikers, the far observatory domes on the left ridge
    rx = np.linspace(-20, W + 20, 200)
    ry = 662 + 6 * np.sin(rx / 90.0)
    sc.add(band(rx, ry, ry + 18), p["road"], sh=1.5)
    sc.add([rect(x, float(np.interp(x, rx, ry)) + 8, x + 18, float(np.interp(x, rx, ry)) + 10) for x in range(0, 1280, 40)], p["line"])
    bxk = 520.0
    byk = float(np.interp(bxk, rx, ry)) + 12
    sc.add([circle(bxk - 12, byk - 6, 7, n=20), circle(bxk + 12, byk - 6, 7, n=20)], p["bike"], sh=1.2)
    sc.add([circle(bxk - 12, byk - 6, 4.5, n=20), circle(bxk + 12, byk - 6, 4.5, n=20)], p["road"])
    sc.add([(bxk - 12, byk - 6), (bxk, byk - 16), (bxk + 12, byk - 6), (bxk + 10, byk - 8), (bxk, byk - 13), (bxk - 10, byk - 8)], p["bike"])
    sc.add([circle(bxk + 2, byk - 34, 3.6, n=14), [(bxk - 4, byk - 30), (bxk + 6, byk - 30), (bxk + 2, byk - 16), (bxk - 4, byk - 16)]],
           p["jacket"], sh=1.5)
    # El Portillo visitor centre: a white Canarian house with a terracotta roof and wooden balcony by the road
    vx0 = 1000.0
    vy0 = float(np.interp(vx0 + 40, rx, ry)) - 2
    sc.add(rect(vx0, vy0 - 34, vx0 + 80, vy0), p["dome"], sh=2.5)
    sc.add([(vx0 - 5, vy0 - 33), (vx0 + 40, vy0 - 50), (vx0 + 85, vy0 - 33)], p["taji2"], sh=2.5)
    sc.add(rect(vx0 + 10, vy0 - 26, vx0 + 70, vy0 - 22), p["lava2"])
    sc.add([rect(vx0 + 14 + i * 20, vy0 - 20, vx0 + 22 + i * 20, vy0 - 10) for i in range(3)], p["lamp"] if night else p["lava2"])
    for x, col, k in ((860, "jacket2", 1.6), (884, "jacket", 1.5)):
        person(sc, x, float(np.interp(x, rx, ry)) - 2, k, p, col)
        if night:
            sc.add(circle(x, float(np.interp(x, rx, ry)) - 2 - 28 * k, 1.8, n=8), p["lamp"])
    for x in (150, 190):
        dy_ = float(np.interp(x, fx, fy))
        sc.add([band(np.linspace(x - 12, x + 12, 20), dy_ - 12 * np.sqrt(np.clip(1 - (np.linspace(x - 12, x + 12, 20) - x) ** 2 / 144, 0, 1)),
                     np.full(20, dy_ + 2))], p["dome"], sh=1.2)
        if night:
            sc.add(circle(x + 8, dy_ - 2, 1.6, n=8), p["lamp"])
    # near ground: rusty pumice bank with tajinaste spires and retama, a lizard on a rock
    nx, ny = wavy(-20, W + 20, 720, 5, 2.0, seed=211)
    sc.add(band(nx, ny, H + 20), p["floor2"], sh=4)
    for x, h in ((70, 210), (130, 150), (176, 110), (1150, 180), (1218, 230)):
        tajinaste(sc, x, float(np.interp(x, nx, ny)) + 20, h, p)
    for i, x in enumerate((300, 380, 980, 1060)):
        retama(sc, x, float(np.interp(x, nx, ny)) + 16, 34, p, seed=40 + i)
    for i, (x, r) in enumerate(((470, 46), (560, 30), (860, 40), (250, 26), (760, 28))):
        retama(sc, x, float(np.interp(x, nx, ny)) + 24, r, p, seed=60 + i)
    # big rust lava blocks on the near bank
    nb = []
    for x, s in ((620, 34), (660, 22), (1000, 26), (340, 20)):
        y = float(np.interp(x, nx, ny)) + 16
        nb.append([(x - s, y), (x - s * 0.8, y - s * 0.7), (x - s * 0.1, y - s * 1.05), (x + s * 0.7, y - s * 0.8),
                   (x + s, y - s * 0.2), (x + s * 0.9, y)])
    sc.add(nb, p["rust"], sh=2.5)
    sc.add([[(x - s * 0.1, float(np.interp(x, nx, ny)) + 16 - s * 1.05), (x + s * 0.7, float(np.interp(x, nx, ny)) + 16 - s * 0.8),
             (x + s, float(np.interp(x, nx, ny)) + 16 - s * 0.2), (x + s * 0.2, float(np.interp(x, nx, ny)) + 16 - s * 0.4)]
            for x, s in ((620, 34), (660, 22), (1000, 26), (340, 20))], p["rust2"])
    # Canary lizard basking on a dark rock (big enough to read)
    LZ = -24.0
    sc.add([circle(720, 772 + LZ, 44, n=32, ry=15)], p["lava2"], sh=2.5)
    lz = [(678, 764), (696, 758), (720, 756), (742, 754), (760, 750), (774, 748), (766, 753), (746, 759), (724, 762),
          (700, 766)]
    sc.add([(x, y + LZ) for x, y in lz], p["lizard"], sh=1)
    legs = [[(704, 760), (700, 752), (703, 751), (708, 759)], [(738, 756), (742, 748), (745, 749), (742, 757)],
            [(708, 764), (704, 770), (707, 771), (712, 764)], [(740, 760), (746, 766), (748, 764), (744, 758)]]
    sc.add([[(x, y + LZ) for x, y in g] for g in legs], p["lizard"])
    fy2 = 800 + 2 * np.sin(nx / 60.0)
    sc.add(band(nx, fy2, H + 20), p["floor3"], sh=3)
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
