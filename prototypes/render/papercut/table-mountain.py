"""Table Mountain from Bloubergstrand as a paper-cut diorama. Usage: python table-mountain.py <noon> <night> <wallpaper>

Skyline hand-drawn from references/table-mountain/ref-2 and notes.md: Devil's Peak (left bookend), the dead-flat
front table under its tablecloth cloud, Kloof Nek, Lion's Head cone and Signal Hill; across Table Bay the city
ribbon with CBD towers, harbour cranes and the stadium; Blouberg beach with breakers, kitesurfers and gulls.
"""
import math
import random
import sys
import time

import numpy as np

from paper import Scene, W, H, band, circle, crescent, rect, scallop, wavy
from everest import runs, smooth

NOON = dict(
    sky0="#e6eeec", sky1="#c4dce6", sky2="#a0c6de", sun="#fae3a0", sun2="#f6d27e",
    cliff="#9aa3ad", cliff_lit="#b3bac2", cliff_sh="#848d99", slope="#6f7d5a", slope2="#5f6c4c", pine="#3e5440",
    lion="#7f8a66", lion_rock="#a3a6a2", lion_sh="#6a7456",
    cloud="#fbfaf6", cloud_sh="#dfe3e8",
    city="#e9e4da", city2="#d3ccc0", tower="#f2efe8", tower2="#c9cdd3", glass="#8fa9c0", crane="#6f7f92", stadium="#f6f4ef",
    sea_far="#3f7aa6", sea_mid="#4f95b3", sea_near="#5fb3bc", cap="#f4f8f8", hull="#2f3440", hull_red="#a8402f",
    foam="#f7f9f8", wet="#c9b99a", sand="#eadcbc", sand2="#e0cfa9", rock="#2e3036",
    restio="#8a8a4a", restio2="#6f7040", fig="#c0508a", scrub="#7f8f6e", protea="#e07888", protea_c="#f4e6d6",
    kite1="#e0452f", kite2="#f0c43a", kite3="#2f63b8", line="#4a4a50", person="#2f3440", wetsuit="#1f2a3a",
    gull="#f6f6f2", gull2="#5a5f66", window="#5f6672", lamp="#5f6672",
    shadow=(22, 30, 58), shadow_alpha=80,
)
NIGHT = dict(NOON,
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2",
    cliff="#2c3458", cliff_lit="#353e66", cliff_sh="#262d4e", slope="#1d2233", slope2="#191d2c", pine="#141824",
    lion="#20263a", lion_rock="#2a3150", lion_sh="#1a1f30",
    cloud="#a9b5d0", cloud_sh="#8592b2",
    city="#2a2c3a", city2="#24262f", tower="#33364a", tower2="#2a2d3d", glass="#f5c75a", crane="#2a2d3d", stadium="#c9c8d8",
    sea_far="#1c2648", sea_mid="#1f2a50", sea_near="#243258", cap="#6f7fa6", hull="#101218", hull_red="#3a1a20",
    foam="#8a97b8", wet="#2e3040", sand="#3a3c4c", sand2="#33354a", rock="#121318",
    restio="#22241e", restio2="#1c1e18", fig="#3a2238", scrub="#20241c", protea="#4a2a3a", protea_c="#5a5260",
    kite1="#5c2530", kite2="#7a6a34", kite3="#24386a", line="#121216", person="#0f1014", wetsuit="#0f1014",
    gull="#8a8fa0", gull2="#2a2e38", window="#f5c75a", lamp="#f5c75a",
    shadow=(4, 6, 16), shadow_alpha=120,
)
DAWN = dict(NOON,
    sky0="#f7d6b0", sky1="#e8b8b4", sky2="#a3a2cc", sun="#fff0cf", sun2="#ffd99a",
    cliff="#b39a9e", cliff_lit="#c9aea8", cliff_sh="#957f8c", slope="#7a6f5c", slope2="#685e50", lion="#8a7a66",
    lion_rock="#b8a29c", lion_sh="#76675a", pine="#4f5444",
    cloud="#ffe9db", cloud_sh="#ecc9c6", sea_far="#6f78a8", sea_mid="#8a8fb8", sea_near="#a7a5c4", cap="#fbe6dc",
    city="#f2dccc", sand="#f0d6b6", sand2="#e6c8a6", wet="#c9a690", shadow=(40, 22, 48), dawn=True)

SEA = 586.0     # horizon / waterline under the city
PLAT = 318.0    # the table's level skyline
MOON = (1150.0, 92.0)


def skyline(n=1000):
    pts = [(-20, 520), (60, 486), (140, 440), (200, 396), (240, 350), (268, 300), (284, 268), (294, 262), (304, 272),
           (322, 300), (346, 324), (372, 330), (396, 322), (418, 318), (520, 317), (640, 319), (760, 316), (850, 318),
           (884, 322), (900, 336), (930, 352), (968, 380), (1000, 410), (1020, 424)]
    xs = np.array([p[0] for p in pts], float)
    ys = np.array([p[1] for p in pts], float)
    nx = np.linspace(-20, 1040, n)
    return nx, np.interp(nx, xs, ys)


def lion_head(n=400):
    pts = [(960, 560), (990, 490), (1018, 450), (1040, 418), (1062, 386), (1082, 362), (1100, 352), (1116, 356),
           (1128, 372), (1140, 400), (1156, 430), (1190, 458), (1240, 474), (1300, 486)]
    xs = np.array([p[0] for p in pts], float)
    ys = np.array([p[1] for p in pts], float)
    nx = np.linspace(960, 1300, n)
    return nx, np.interp(nx, xs, ys)


def gull(sc, x, y, s, p):
    sc.add([(x - 10 * s, y - 2 * s), (x - 4 * s, y - 5 * s), (x, y), (x + 4 * s, y - 5 * s), (x + 10 * s, y - 2 * s),
            (x + 4 * s, y - 3 * s), (x, y + 1.6 * s), (x - 4 * s, y - 3 * s)], p["gull"], sh=1.5)


def kite(sc, x, y, w, p, col, rider_x, rider_y, lean=1):
    """Kitesurf kite: a thick arc (not a dome) with two lines to the rider."""
    pts = []
    for t in np.linspace(0, 1, 40):
        a = math.pi * (0.12 + 0.76 * t)
        pts.append((x - w / 2 * math.cos(a), y - w * 0.32 * math.sin(a)))
    for t in np.linspace(1, 0, 40):
        a = math.pi * (0.12 + 0.76 * t)
        pts.append((x - w / 2 * 0.86 * math.cos(a), y - w * 0.32 * math.sin(a) + w * 0.1))
    sc.add(pts, p[col], sh=2)
    lx0, ly0 = x - w * 0.42, y - w * 0.02
    lx1, ly1 = x + w * 0.42, y - w * 0.02
    for (ax_, ay_) in ((lx0, ly0), (lx1, ly1)):
        sc.add([(ax_, ay_), (rider_x, rider_y), (rider_x + 0.8, rider_y), (ax_ + 0.8, ay_)], p["line"])


def person(sc, x, y, k, p, col):
    sc.add([rect(x - 2.6 * k, y - 12 * k, x - 0.6 * k, y), rect(x + 0.6 * k, y - 12 * k, x + 2.6 * k, y),
            circle(x, y - 27 * k, 3.6 * k, n=16)], p["person"], sh=2)
    sc.add([(x - 5 * k, y - 23 * k), (x + 5 * k, y - 23 * k), (x + 5.5 * k, y - 11 * k), (x - 5.5 * k, y - 11 * k)], p[col], sh=2)


def restio(sc, x, y, h, p, seed, n=9):
    rnd = random.Random(seed)
    blades = []
    for i in range(n):
        a = (i / (n - 1) - 0.5) * 0.9 + rnd.uniform(-0.08, 0.08)
        hh = h * rnd.uniform(0.7, 1.0)
        tx, ty = x + math.sin(a) * hh, y - math.cos(a) * hh
        blades.append([(x - 1.6, y), (tx - 0.8, ty), (tx + 0.8, ty), (x + 1.6, y)])
    sc.add(blades, p["restio"] if seed % 2 else p["restio2"], sh=1.5)


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 300, 6, 1.1, seed=21)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 150, 7, 1.5, phase=2.0, seed=23)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        sc.add(crescent(MOON[0], MOON[1], 32, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(33)
        stars = []
        for i in range(60):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 280)
            if sx < 600 and sy < 250 and rnd.random() < 0.6:
                continue
            if math.hypot(sx - MOON[0], sy - MOON[1]) < 60:
                continue
            r = rnd.uniform(1.5, 3.0)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    elif p.get("dawn"):
        sc.add(circle(1150, 380, 90, n=90), p["sky0"])
        sc.add(circle(1150, 380, 46, n=72), p["sun2"], sh=2)
        sc.add(circle(1150, 380, 33, n=60), p["sun"])
    else:
        sc.add(circle(1180, 96, 32), p["sun"], sh=3.5)
        sc.add(circle(1180, 96, 21), p["sun2"], sh=1.5)

    # the massif: grey sandstone cliffs over olive fynbos slopes
    mx, my = skyline()
    sc.add(band(mx, my, SEA + 4), p["cliff"], sh=4.5)
    # cliff foot: where the sheer cliffs give way to the slopes (a calm wavy line, slopes as one card)
    foot = 432 + 10 * np.sin(mx / 61.0) + 5 * np.sin(mx / 17.0) + np.clip((260 - mx) / 260, 0, 1) * 60
    foot = np.maximum(foot, my + 30)
    sc.add(band(mx, foot, SEA + 4), p["slope"], sh=3)
    # buttresses: a few broad lit cards on the front face, tapered into the slope (no bedding stripes)
    rnd = random.Random(6)
    for x0, wd in ((440, 70), (560, 54), (650, 90), (790, 60)):
        sel = (mx > x0) & (mx < x0 + wd)
        for r in runs(sel):
            tt = np.linspace(0, 1, len(r))
            top_ = my[r] + 18 + 10 * tt
            bot_ = foot[r] - 6 - 8 * tt
            sc.add(band(mx[r], top_, np.maximum(bot_, top_ + 4)), p["cliff_lit"])
    # Platteklip Gorge: one shaded notch, centre-right
    gx = 700.0
    sc.add([(gx - 12, PLAT + 12), (gx + 10, PLAT + 12), (gx + 22, 440), (gx - 20, 446)], p["cliff_sh"])
    # Devil's Peak shade flank
    sel = (mx > 294) & (mx < 372)
    for r in runs(sel):
        sc.add(band(mx[r], my[r], np.minimum(my[r] + (mx[r] - 294) * 1.6, foot[r])), p["cliff_sh"])
    # pine stands low on the slopes above the city
    rnd = random.Random(12)
    pines = []
    for i in range(34):
        x = rnd.uniform(120, 960)
        y = rnd.uniform(500, 560)
        r = rnd.uniform(7, 13)
        pines.append(scallop(x, y, r, r * 0.62, lobes=5, phase=rnd.random() * 3, depth=0.16))
    sc.add(pines, p["pine"], sh=1.5)
    # tablecloth: a flat cloud lying on the table and pouring over the front edge in broad lobes, greyer underside
    tx = np.linspace(400, 880, 300)
    ttop = PLAT - 16 - 6 * np.sin((tx - 400) / 480 * math.pi) - 4 * np.sin(tx / 23.0) ** 2
    drop = 34 + 26 * np.cos((tx - 400) / 37.0) ** 2 * np.sin((tx - 400) / 480 * math.pi) ** 0.5
    env = np.sin((tx - 400) / 480 * math.pi) ** 0.35
    tbot = PLAT + drop * env
    sc.add(band(tx, tbot - 8, tbot + 6 * env), p["cloud_sh"], sh=0)
    sc.add(band(tx, ttop, tbot - 3), p["cloud"], sh=2.5)

    # Lion's Head and Signal Hill (a nearer sheet on the right)
    lx, ly = lion_head()
    sc.add(band(lx, ly, SEA + 4), p["lion"], sh=4)
    cap = (lx > 1062) & (lx < 1150)
    sc.add(band(lx[cap], ly[cap], ly[cap] + 26 * np.sin(np.linspace(0, math.pi, cap.sum())) ** 0.7 + 4), p["lion_rock"], sh=1.2)
    sh_ = (lx > 1104) & (lx < 1240)
    sc.add(band(lx[sh_], ly[sh_], ly[sh_] + 10 + 24 * np.sin(np.linspace(0, math.pi, sh_.sum()))), p["lion_sh"])

    # city ribbon along the waterline: houses, CBD towers left of centre, harbour cranes, the stadium bowl
    cx_ = np.linspace(-20, W + 20, 300)
    cy_ = SEA - 14 + 3 * np.sin(cx_ / 13.0) + 2 * np.sin(cx_ / 5.0)
    sc.add(band(cx_, cy_, SEA + 2), p["city"], sh=1.5)
    rnd = random.Random(19)
    towers, towers2, wins = [], [], []
    for i in range(16):
        x = 700 + rnd.uniform(-90, 90)
        w_ = rnd.uniform(9, 16)
        h_ = rnd.uniform(26, 62) * (1 - abs(x - 700) / 220)
        (towers if i % 2 else towers2).append(rect(x - w_ / 2, SEA - 10 - h_, x + w_ / 2, SEA))
        for k in range(int(h_ // 9)):
            if rnd.random() < (0.55 if night else 0.35):
                wins.append(rect(x - w_ * 0.25, SEA - 16 - k * 9, x + w_ * 0.25, SEA - 13 - k * 9))
    sc.add(towers2, p["tower2"], sh=1.5)
    sc.add(towers, p["tower"], sh=1.5)
    sc.add(wins, p["glass"])
    houses = []
    for i in range(90):
        x = rnd.uniform(-10, 1290)
        if abs(x - 700) < 60:
            continue
        w_, h_ = rnd.uniform(5, 10), rnd.uniform(4, 8)
        houses.append(rect(x, SEA - 8 - h_, x + w_, SEA - 6))
    sc.add(houses, p["city2"], sh=0.8)
    if night:
        lights = [circle(rnd.uniform(-10, 1290), SEA - rnd.uniform(4, 16), rnd.uniform(1.0, 1.8), n=8) for _ in range(150)]
        sc.add(lights, p["lamp"])
    cranes = []
    for x in (418, 470, 522):
        cranes += [rect(x, SEA - 40, x + 3, SEA - 6), rect(x + 16, SEA - 40, x + 19, SEA - 6), rect(x - 4, SEA - 44, x + 23, SEA - 39),
                   [(x + 10, SEA - 44), (x + 30, SEA - 76), (x + 33, SEA - 74), (x + 15, SEA - 42)]]
    sc.add(cranes, p["crane"], sh=1.5)
    sc.add([band(np.linspace(1150, 1236, 30), SEA - 12 - 14 * np.sqrt(np.clip(1 - ((np.linspace(1150, 1236, 30) - 1193) / 43) ** 2, 0, 1)),
                 SEA - 4)], p["stadium"], sh=1.5)

    # Table Bay: far deep blue, turquoise nearer, sparse whitecaps and ships at anchor
    sc.add(rect(-20, SEA, W + 20, H + 20), p["sea_far"], sh=0)
    wx, wy = wavy(-20, W + 20, 628, 2.5, 3, seed=41)
    sc.add(band(wx, wy, H + 20), p["sea_mid"], sh=0)
    wx, wy = wavy(-20, W + 20, 672, 3, 2.4, seed=43)
    sc.add(band(wx, wy, H + 20), p["sea_near"], sh=0)
    for (sx, sy, L) in ((240, 602, 70), (880, 606, 96), (1060, 600, 60)):
        sc.add([(sx, sy - 7), (sx + L, sy - 7), (sx + L - 6, sy), (sx + 4, sy)], p["hull"], sh=1.2)
        sc.add(rect(sx + 5, sy - 2.5, sx + L - 6, sy), p["hull_red"])
        sc.add(rect(sx + L * 0.75, sy - 15, sx + L * 0.88, sy - 7), p["hull"])
        if night:
            sc.add(circle(sx + L * 0.8, sy - 17, 1.8, n=8), p["lamp"])
    rnd = random.Random(51)
    caps = []
    for i in range(26):
        x = rnd.uniform(0, W)
        y = 612 + 100 * rnd.random() ** 1.4
        w_ = 3 + (y - 600) * 0.12 * rnd.uniform(0.6, 1.3)
        caps.append([(x - w_, y), (x, y - 1.2), (x + w_, y), (x, y + 0.8)])
    sc.add(caps, p["cap"])
    # sail yacht
    sc.add([(560, 652), (602, 652), (596, 660), (566, 660)], p["hull"], sh=1.5)
    sc.add([(580, 600), (580, 650), (604, 650)], p["foam"], sh=1.5)
    sc.add([(577, 608), (577, 650), (560, 650)], p["foam"], sh=1.5)

    # breakers: two uneven foam lines, then wet sand and the beach
    bx = np.linspace(-20, W + 20, 300)
    b1 = 706 + 3 * np.sin(bx / 41.0) + 2 * np.sin(bx / 13.0)
    sc.add(band(bx, b1, b1 + 5 + 2 * np.sin(bx / 29.0) ** 2), p["foam"], sh=1.2)
    b2 = 722 + 4 * np.sin(bx / 53.0 + 1) + 2 * np.sin(bx / 11.0)
    sc.add(band(bx, b2, H + 20), p["wet"], sh=0)
    sc.add(band(bx, b2 - 4, b2 + 3 + 3 * np.sin(bx / 37.0) ** 2), p["foam"], sh=1.2)
    sy_ = 738 + 4 * np.sin(bx / 70.0) + 2 * np.sin(bx / 19.0)
    sc.add(band(bx, sy_, H + 20), p["sand"], sh=3)
    # black shale rocks awash in foam at the left
    sc.add([circle(150, 726, 26, n=30, ry=10), circle(196, 730, 14, n=24, ry=6)], p["rock"], sh=2)
    sc.add([circle(130, 734, 18, n=24, ry=3), circle(214, 736, 10, n=20, ry=2.5)], p["foam"])
    # kitesurfers on the bay with arc kites (day only)
    if not night:
        kite(sc, 360, 540, 66, p, "kite1", 392, 690)
        sc.add([rect(389, 676, 395, 690), circle(392, 671, 3.2, n=12)], p["wetsuit"], sh=1.2)
        sc.add([(380, 690), (404, 690), (402, 694), (382, 694)], p["kite2"], sh=1)
        kite(sc, 1000, 560, 54, p, "kite3", 980, 684)
        sc.add([rect(977, 672, 983, 684), circle(980, 667, 2.8, n=12)], p["wetsuit"], sh=1.2)
    # beach life: people walking, a family with a red-white beach umbrella, gulls
    for x, col in ((612, "kite1"), (640, "kite3")):
        person(sc, x, 760, 1.7, p, col)
    sc.add([rect(864, 702, 867, 762)], p["line"], sh=1.5)
    sc.add([(830, 708), (865, 690), (900, 708)], p["kite1"], sh=2)
    sc.add([(848, 699), (865, 690), (882, 699), (865, 708)], p["foam"])
    person(sc, 890, 764, 1.5, p, "kite2")
    person(sc, 910, 764, 1.0, p, "kite1")
    for (x, y, s) in (() if night else ((300, 470, 1.4), (336, 452, 1.1), (520, 640, 1.6), (1140, 520, 1.2))):
        gull(sc, x, y, s, p)
    if night:
        # a beach bonfire glow for the strollers and a lighthouse beam point at Green Point
        sc.add([(744, 768), (750, 752), (756, 758), (761, 734), (767, 754), (773, 744), (782, 768)], "#e8822f", sh=1.5)
        sc.add([(752, 768), (758, 756), (763, 746), (768, 758), (774, 768)], p["glass"])
        sc.add([rect(738, 766, 790, 771)], p["rock"], sh=1)
    # dune corners with restios and sour figs
    dx = np.linspace(-20, 400, 140)
    dy = 770 - 40 * np.clip(1 - (dx + 20) / 350, 0, 1) ** 0.8 + 4 * np.sin(dx / 17.0) + 70 * np.clip((dx - 300) / 100, 0, 1) ** 1.5
    sc.add(band(dx, dy, H + 20), p["sand2"], sh=3)
    for i, x in enumerate((20, 62, 110, 170, 232)):
        restio(sc, x, float(np.interp(x, dx, dy)) + 6, 46 - i * 4, p, seed=i)
    sc.add([scallop(80 + i * 46, float(np.interp(80 + i * 46, dx, dy)) + 4, 14, 5, lobes=6, phase=i, depth=0.2) for i in range(4)],
           p["fig"], sh=1.5)
    ex = np.linspace(990, W + 20, 120)
    ey = 772 - 30 * np.clip((ex - 1060) / 240, 0, 1) ** 0.9 + 3 * np.sin(ex / 13.0) + 70 * np.clip((1070 - ex) / 80, 0, 1) ** 1.5
    sc.add(band(ex, ey, H + 20), p["sand2"], sh=3)
    for i, x in enumerate((1120, 1180, 1236, 1268)):
        restio(sc, x, float(np.interp(x, ex, ey)) + 6, 40 + i * 3, p, seed=i + 7)
    # king proteas (South Africa's national flower) among the restios
    for x, yb, r in ((146, float(np.interp(146, dx, dy)) + 4, 15), (1152, float(np.interp(1152, ex, ey)) + 4, 17),
                     (1208, float(np.interp(1208, ex, ey)) + 6, 13)):
        top = yb - r * 2.2
        sc.add([(x - 1.5, yb), (x - 1.2, top + r * 0.6), (x + 1.2, top + r * 0.6), (x + 1.5, yb)], p["restio2"], sh=1)
        sc.add([[(x, yb - r * 0.7), (x - r * 0.9, yb - r * 1.1), (x - r * 0.2, yb - r * 0.9)],
                [(x, yb - r * 0.9), (x + r * 0.9, yb - r * 1.3), (x + r * 0.2, yb - r * 1.05)]], p["restio2"], sh=1)
        bracts = []
        for k in range(9):
            a = math.pi * (1.05 + 0.9 * k / 8)
            L = r * (1.05 if k % 2 == 0 else 0.85)
            bracts += [(x + math.cos(a - 0.2) * r * 0.55, top + r * 0.55 + math.sin(a - 0.2) * r * 0.35),
                       (x + math.cos(a) * L, top + r * 0.5 + math.sin(a) * L),
                       (x + math.cos(a + 0.2) * r * 0.55, top + r * 0.55 + math.sin(a + 0.2) * r * 0.35)]
        cup = [(x - r * 0.75, top + r * 0.3)] + bracts + [(x + r * 0.75, top + r * 0.3), (x + r * 0.45, top + r * 1.05),
                                                          (x - r * 0.45, top + r * 1.05)]
        sc.add(cup, p["protea"], sh=1.5)
        sc.add(circle(x, top + r * 0.15, r * 0.5, n=20, ry=r * 0.4), p["protea_c"])
    # calm foot
    fy = 800 + 2 * np.sin(bx / 60.0)
    sc.add(band(bx, fy, H + 20), p["sand2"], sh=2)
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
