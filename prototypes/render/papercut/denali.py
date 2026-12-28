"""Denali from Reflection Pond (Wonder Lake) as a paper-cut diorama. Usage: python denali.py <noon> <night> <wallpaper>

From references/denali/notes.md and ref-1: a broad, high, rounded snow mass with two nearly equal summit humps,
wider than tall (about 3:1), blue-grey basins, brown-grey foothills, red and gold late-August tundra, black spruce,
and a partial reflection in the pond; moose, caribou, sandhill cranes, a canoe and a photographer.
"""
import math
import random
import sys
import time

import numpy as np

from paper import Scene, W, H, band, circle, cloud, crescent, rect, scallop, wavy
from everest import runs, slope_shade, smooth

NOON = dict(
    sky0="#cfe0ee", sky1="#b4d0e6", sky2="#92badc", sun="#fae3a0", sun2="#f6d27e", cloud="#fbfaf4",
    far="#c6d0de", snow="#fbfbf8", snow_sh="#d3dceb", snow_sh2="#bcc8dc", rib="#7d8494",
    hill="#8a7f72", hill2="#74695e", hill3="#5f564d", belt="#f2f4f4",
    tundra="#b0703a", tundra2="#c99a3c", tundra3="#8a4a2e", spruce="#2c3f33", spruce2="#24352b",
    pond="#6f9cbc", refl="#9db8cc", refl_snow="#c9d8e4", reed="#a88a4a",
    moose="#3a2a22", antler="#c9b48a", caribou="#8a6e52", caribou2="#efe6d6", crane="#9a9aa0", crane2="#b8402e",
    person="#2f3440", jacket="#d0452f", canoe="#c8372d", lamp="#5f6672", tent="#e0a030", fireweed="#c8408a", moose2="#5a4232",
    shadow=(22, 30, 58), shadow_alpha=80,
)
NIGHT = dict(NOON,
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2", cloud="#3b4775",
    far="#2d3963", snow="#c3cfe6", snow_sh="#97a6c6", snow_sh2="#8392b6", rib="#2a3150",
    hill="#22263a", hill2="#1c2032", hill3="#16192a", belt="#7d8bb0",
    tundra="#2a1e24", tundra2="#33282a", tundra3="#21181c", spruce="#0f141c", spruce2="#0c1018",
    pond="#1f2a50", refl="#3a4670", refl_snow="#6f7fa6", reed="#2a2620",
    moose="#0f0c0c", antler="#4a4436", caribou="#1c1816", caribou2="#55535a", crane="#2a2a30", crane2="#3a1a20",
    person="#0f1014", jacket="#5c2530", canoe="#3a1a20", lamp="#f5c75a", tent="#f5c75a", fireweed="#3a1a30", moose2="#1a1414",
    shadow=(4, 6, 16), shadow_alpha=120,
)
DAWN = dict(NOON,
    sky0="#f7d6b0", sky1="#e8b8b4", sky2="#a3a2cc", sun="#fff0cf", sun2="#ffd99a", cloud="#ffe6d8",
    far="#c7b8c8", snow="#ffe1cc", snow_sh="#e9bfbd", snow_sh2="#d3a8b0", belt="#fde6dc",
    pond="#a59cc4", refl="#c3b0c8", refl_snow="#f0cfc8", shadow=(40, 22, 48), dawn=True)

MOON = (1170.0, 94.0)
TOP = 196.0


def massif(n=900):
    pts = [(-20, 470), (120, 440), (230, 400), (330, 352), (420, 318), (500, 300), (560, 268), (610, 236), (650, 214),
           (690, 204), (714, 194), (738, 208), (760, 226), (784, 210), (806, 196), (832, 208), (870, 232), (930, 258),
           (990, 270), (1050, 296), (1110, 330), (1170, 360), (1240, 392), (1300, 420)]
    xs = np.array([p[0] for p in pts], float)
    ys = np.array([p[1] for p in pts], float)
    nx = np.linspace(-20, W + 20, n)
    return nx, smooth(np.interp(nx, xs, ys), 15)


def spruce(sc, x, y, h, p, tone="spruce"):
    """Black spruce: a narrow spire of short drooping tiers."""
    pts = [(x, y - h)]
    k = 6
    for i in range(k):
        t = (i + 1) / k
        w = h * 0.12 * (0.4 + 0.6 * t)
        yy = y - h + h * t * 0.92
        pts += [(x + w, yy), (x + w * 0.4, yy - h * 0.03)]
    pts += [(x + h * 0.03, y), (x - h * 0.03, y)]
    for i in range(k - 1, -1, -1):
        t = (i + 1) / k
        w = h * 0.12 * (0.4 + 0.6 * t)
        yy = y - h + h * t * 0.92
        pts += [(x - w * 0.4, yy - h * 0.03), (x - w, yy)]
    sc.add(pts, p[tone], sh=1.8)


def moose(sc, x, y, s, p, facing=-1):
    """Bull moose: humped shoulders, long drooping muzzle with a bell, palmate antlers, long legs."""
    f = facing

    def T(pts):
        return [(x + f * px * s, y + py * s) for px, py in pts]
    body = T([(-17, -14), (-18, -22), (-12, -27), (-2, -28), (6, -32), (12, -30), (16, -24), (17, -14), (8, -12), (-10, -12)])
    head = T([(12, -30), (18, -29), (26, -24), (29, -19), (27, -16), (22, -17), (16, -22)])
    bell = T([(19, -19), (21, -12), (18, -12), (17, -19)])
    legs = [T([(dx - 1.6, -13), (dx + 1.6, -13), (dx + 1.2, 0), (dx - 1.2, 0)]) for dx in (-14, -9, 9, 13)]
    sc.add([body, head, bell] + legs, p["moose"], sh=2)
    sc.add(T([(-14, -15), (-15, -21), (-8, -25), (4, -27), (10, -27), (14, -22), (14, -15)]), p["moose2"])
    ant = T([(14, -31), (8, -36), (6, -41), (9, -40), (11, -37), (13, -42), (15, -38), (17, -42), (19, -37), (22, -40),
             (21, -35), (17, -31)])
    sc.add(ant, p["antler"], sh=1.5)


def caribou(sc, x, y, s, p, facing=1):
    f = facing
    body = circle(x, y - 15 * s, 11 * s, n=28, ry=5.5 * s)
    neck = [(x + f * 7 * s, y - 18 * s), (x + f * 12 * s, y - 27 * s), (x + f * 16 * s, y - 25 * s), (x + f * 11 * s, y - 14 * s)]
    head = [(x + f * 12 * s, y - 28 * s), (x + f * 20 * s, y - 24 * s), (x + f * 18 * s, y - 22 * s), (x + f * 12 * s, y - 24 * s)]
    legs = [rect(x + f * dx * s - 1 * s, y - 11 * s, x + f * dx * s + 1 * s, y) for dx in (-8, -5, 6, 9)]
    sc.add([body, neck, head] + legs, p["caribou"], sh=2)
    sc.add([circle(x + f * 9 * s, y - 18 * s, 4 * s, n=14, ry=3 * s)], p["caribou2"])
    ant = [[(x + f * 13 * s, y - 28 * s), (x + f * 9 * s, y - 38 * s), (x + f * 11 * s, y - 39 * s), (x + f * 15 * s, y - 29 * s)],
           [(x + f * 15 * s, y - 28 * s), (x + f * 18 * s, y - 38 * s), (x + f * 20 * s, y - 37 * s), (x + f * 17 * s, y - 28 * s)]]
    sc.add(ant, p["antler"], sh=1.2)


def crane_bird(sc, x, y, s, p):
    sc.add([(x - 16 * s, y - 4 * s), (x - 5 * s, y - 2 * s), (x - 2 * s, y - 9 * s), (x + 2 * s, y - 2 * s), (x + 14 * s, y),
            (x + 2 * s, y + 1.5 * s), (x - 5 * s, y + 1 * s)], p["crane"], sh=1.5)
    sc.add(circle(x + 13 * s, y - 0.5 * s, 1.4 * s, n=8), p["crane2"])


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 300, 6, 1.1, seed=91)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 140, 7, 1.5, phase=2.0, seed=93)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        sc.add(crescent(MOON[0], MOON[1], 32, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(37)
        stars = []
        for i in range(60):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 260)
            if sx < 600 and sy < 250 and rnd.random() < 0.6:
                continue
            if math.hypot(sx - MOON[0], sy - MOON[1]) < 60 or (300 < sx < 1200 and sy > 180):
                continue
            r = rnd.uniform(1.5, 3.0)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    elif p.get("dawn"):
        sc.add(circle(1150, 352, 90, n=90), p["cloud"])
        sc.add(circle(1150, 352, 46, n=72), p["sun2"], sh=2)
        sc.add(circle(1150, 352, 33, n=60), p["sun"])
    else:
        sc.add(circle(1190, 92, 30), p["sun"], sh=3.5)
        sc.add(circle(1190, 92, 20), p["sun2"], sh=1.5)
    # far white range
    fx, fy = wavy(-20, W + 20, 420, 10, 2.6, seed=95)
    sc.add(band(fx, fy, 640.0), p["far"], sh=2.5)
    # the massif: one white sheet, blue-grey basins cut along falling edges, two stacked lower snow ridges
    mx, my = massif()
    sc.add(band(mx, my, 640.0), p["snow"], sh=4.5)
    # shade cut as straight-edged planes on the right-falling faces (one per summit and spur), no round basins
    sc.add([(806, 199), (832, 208), (870, 232), (930, 258), (990, 270), (1050, 296), (1010, 318), (940, 336),
            (880, 322), (842, 276)], p["snow_sh"])
    # (no shade wedge between the two summits: a narrow V reads as a crack)
    sc.add([(1110, 330), (1170, 360), (1240, 392), (1300, 420), (1300, 452), (1230, 440), (1160, 400)], p["snow_sh"])
    sc.add([(940, 336), (1010, 318), (1050, 296), (1080, 316), (1040, 352), (980, 366)], p["snow_sh2"])
    t2 = smooth(my, 81) + 90 + 10 * np.sin(mx / 47.0)
    t2 = np.maximum(t2, my + 50)
    sc.add(band(mx, t2, 640.0), p["snow"], sh=3)
    t3 = smooth(my, 161) + 170 + 12 * np.sin(mx / 61.0 + 1.0)
    t3 = np.maximum(t3, t2 + 40)
    sc.add(band(mx, t3, 640.0), p["snow_sh"], sh=3)
    # (no separate rock ribs: short dark strips on the white massif read as floating posts)
    # cloud belt low on the massif, summit clear
    cx = np.linspace(-20, W + 20, 300)
    ctop = 452 - 10 * np.cos(cx / 38.0) ** 2 + 4 * np.sin(cx / 13.0)
    sc.add(band(cx, ctop, ctop + 26), p["belt"], sh=2)
    # brown-grey foothills, then the McKinley bar and tundra
    hx, hy = wavy(-20, W + 20, 486, 16, 2.0, seed=99)
    sc.add(band(hx, hy, H + 20), p["hill"], sh=4)
    hx2, hy2 = wavy(-20, W + 20, 530, 12, 2.8, seed=101)
    sc.add(band(hx2, hy2, H + 20), p["hill2"], sh=4)
    tx, ty = wavy(-20, W + 20, 576, 6, 3.4, seed=103)
    sc.add(band(tx, ty, H + 20), p["tundra2"], sh=4)
    rnd = random.Random(105)
    sp = []
    for i in range(46):
        x = rnd.uniform(-10, 1290)
        y = float(np.interp(x, tx, ty)) + rnd.uniform(6, 30)
        sp.append((x, y, rnd.uniform(18, 34)))
    for x, y, h in sorted(sp, key=lambda t: t[1]):
        spruce(sc, x, y, h, p, tone="spruce2" if int(x) % 2 else "spruce")
    # Reflection Pond: water sheet with a partial squeezed mirror of the massif (top only), reeds on the lips
    py0 = 640.0
    sc.add(band(np.linspace(-20, W + 20, 50), np.full(50, py0), np.full(50, 724.0)), p["pond"], sh=0)
    k = 0.42
    depth = np.maximum(0.0, 360 - my) * k
    sc.add(band(mx, np.full_like(mx, py0 + 3), py0 + 3 + depth), p["refl_snow"], sh=0)
    rx, ry = wavy(-20, W + 20, py0 + 3, 2, 3, seed=107)
    sc.add(band(rx, np.full_like(rx, py0 - 2), ry), p["tundra3"], sh=0)
    rnd = random.Random(109)
    rip = []
    for i in range(7):
        y = rnd.uniform(652, 716)
        x0 = rnd.uniform(-20, 900)
        L = rnd.uniform(200, 420)
        rip.append([(x0, y), (x0 + L / 2, y - 1.1), (x0 + L, y), (x0 + L / 2, y + 0.8)])
    sc.add(rip, p["pond"])
    # canoe with a paddler on the pond
    sc.add([(520, 690), (600, 688), (590, 698), (530, 698)], p["canoe"], sh=1.5)
    sc.add([circle(560, 674, 4.5, n=14), rect(556, 678, 564, 690)], p["person"], sh=1.2)
    sc.add([(548, 700), (551, 698), (575, 676), (572, 674)], p["person"])
    # near bank: red and gold tundra with blueberry red, reeds, moose wading, caribou, photographer + tripod
    bx, by = wavy(-20, W + 20, 724, 4, 2.2, seed=111)
    sc.add(band(bx, by, H + 20), p["tundra"], sh=4)
    rnd = random.Random(113)
    # fireweed stands (magenta spikes) and dwarf-birch red along the bank top; the foot below stays calm
    birch = [scallop(x, float(np.interp(x, bx, by)) + 6, r, r * 0.45, lobes=7, phase=x * 0.01, depth=0.2)
             for x, r in ((60, 30), (200, 22), (420, 26), (640, 20), (790, 28), (1240, 24))]
    sc.add(birch, p["tundra3"], sh=1.5)
    fw_s, fw_f = [], []
    for cx_, n in ((120, 7), (470, 5), (720, 6), (860, 5), (1220, 6)):
        for j in range(n):
            x = cx_ + (j - n / 2) * 9 + rnd.uniform(-2, 2)
            y = float(np.interp(x, bx, by)) + 10
            h = rnd.uniform(34, 52)
            fw_s.append([(x - 1.2, y), (x - 0.6, y - h * 0.55), (x + 0.6, y - h * 0.55), (x + 1.2, y)])
            fw_f.append([(x - 3.2, y - h * 0.5), (x - 1.0, y - h), (x + 1.0, y - h), (x + 3.2, y - h * 0.5)])
    sc.add(fw_s, p["reed"], sh=1)
    sc.add(fw_f, p["fireweed"], sh=1)
    reeds = []
    for i in range(40):
        x = rnd.uniform(-10, 1290)
        if 980 < x < 1120:
            continue
        y = float(np.interp(x, bx, by)) + 3
        h = rnd.uniform(14, 28)
        lean = rnd.uniform(-4, 4)
        reeds.append([(x - 1.2, y), (x + lean - 0.5, y - h), (x + lean + 0.5, y - h), (x + 1.2, y)])
    sc.add(reeds, p["reed"], sh=1)
    moose(sc, 300, 708, 2.2, p, facing=1)
    for i, (x, f) in enumerate(((900, -1), (940, 1), (972, -1))):
        caribou(sc, x, 600 + i * 2, 1.5, p, facing=f)
    # photographer with a tripod and a lit tent at night
    px = 1060
    py = float(np.interp(px, bx, by)) + 12
    sc.add([rect(px - 3.5, py - 20, px - 1, py), rect(px + 1, py - 20, px + 3.5, py), circle(px, py - 45, 6, n=16)], p["person"], sh=2)
    sc.add([(px - 8, py - 38), (px + 8, py - 38), (px + 9, py - 18), (px - 9, py - 18)], p["jacket"], sh=2)
    sc.add([[(px + 26, py - 40), (px + 18, py), (px + 20, py)], [(px + 26, py - 40), (px + 34, py), (px + 32, py)],
            rect(px + 20, py - 48, px + 34, py - 38)], p["person"], sh=1.5)
    tx0 = 1170
    ty0 = float(np.interp(tx0, bx, by)) + 10
    sc.add([(tx0 - 30, ty0), (tx0, ty0 - 30), (tx0 + 30, ty0)], p["tent"], sh=2)
    if night:
        # a small campfire by the tent and the photographer's headlamp
        fx1, fy1 = tx0 + 52, ty0 + 2
        sc.add([(fx1 - 9, fy1), (fx1 - 5, fy1 - 9), (fx1 - 2, fy1 - 5), (fx1, fy1 - 15), (fx1 + 3, fy1 - 6), (fx1 + 6, fy1 - 10),
                (fx1 + 9, fy1)], p["lamp"])
        sc.add([(fx1 - 4, fy1), (fx1 - 1, fy1 - 7), (fx1 + 2, fy1 - 3), (fx1 + 4, fy1)], (250, 140, 60))
        sc.add([rect(fx1 - 12, fy1, fx1 + 12, fy1 + 3)], p["moose"])
        sc.add(circle(px, py - 46, 2.0, n=8), p["lamp"])
    if not night:
        for x, y, s in ((400, 360, 1.5), (440, 340, 1.3), (480, 352, 1.4), (520, 334, 1.2)):
            crane_bird(sc, x, y + 140, s, p)
    fy = 800 + 2 * np.sin(bx / 60.0)
    sc.add(band(bx, fy, H + 20), p["tundra3"], sh=3)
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
