"""Kilimanjaro (Kibo) above its cloud belt, savanna in front, as a mid-century screen print.

Plates: Y (yellow), R (red by day / violet by night), B (blue), K (key).
Usage: python kilimanjaro.py <out.png> <W> <H> <noon|night>
"""
import math
import random
import sys

import sp

INKS = {
    "noon": dict(paper="#FAF7F0", Y="#F0BD48", R="#DA4A2E", B="#3A8CCB", K="#1D2236"),
    "night": dict(paper="#CFC6B4", Y="#F4C04A", R="#8B6BB8", B="#2C3C7E", K="#121426"),
}


def scene(pr, tod, d):
    night = tod == "night"
    rng = random.Random(5)
    L = [l["ridge"] for l in d["layers"]]
    sx, sy = d["summit"]["x"], d["summit"]["y"]
    HZ = 640.0
    # the mountain is the hero: Kibo scaled 1.5x about (summit x, the cloud belt), true shape kept
    KZ, YB = 1.5, 500.0
    r2 = L[2]
    L[2] = [YB - (YB - sp.ridge_y(r2, sx + (i * 1600.0 / (len(r2) - 1) - sx) / KZ)) * KZ for i in range(len(r2))]
    sy = YB - (YB - sy) * KZ

    def knock(pts, keep=()):
        for k in ("B", "R", "Y", "K"):
            if k not in keep:
                pr.poly(k, pts, 0.0)

    # ---- sky --------------------------------------------------------------------------
    if night:
        pr.rect("B", 0, 0, 1600, HZ + 40, 1.0)
        for i in range(160):
            x, y = rng.uniform(150, 1600), rng.uniform(8, 440)
            pr.ellipse("B", x, y, rng.choice([1.1, 1.1, 1.4, 1.9]), val=0.0)
        for (x, y) in [(1340, 70), (700, 300), (1500, 330)]:
            pr.poly("B", [(x, y - 9), (x + 2, y - 2), (x + 9, y), (x + 2, y + 2), (x, y + 9), (x - 2, y + 2), (x - 9, y), (x - 2, y - 2)], 0.0)
        pr.ellipse("B", 1460, 140, 44, val=0.0)
        pr.ellipse("Y", 1460, 140, 44, val=0.5)
        pr.ellipse("Y", 1448, 130, 8, val=0.8)
    elif tod == "dusk":
        for y0, y1, inks in [(0, 170, dict(B=0.75)), (170, 320, dict(B=0.22, R=0.45)), (320, 450, dict(R=0.4, Y=0.5)), (450, HZ + 40, dict(Y=0.75, R=0.25))]:
            for k, v in inks.items():
                pr.rect(k, 0, y0, 1600, y1, v)
        pr.ellipse("Y", 300, 365, 46, val=1.0)  # low sun clear of the (enlarged) west flank
        pr.ellipse("R", 300, 365, 46, val=0.45)
        pr.ellipse("B", 300, 365, 46, val=0.0)
        for (x, y, w) in []:  # (the flat dusk wisps read as sticker strips and were dropped)
            wisp = [(x - w, y), (x + w, y - 6), (x + w * 0.8, y + 6), (x - w * 0.7, y + 8)]
            pr.poly("B", wisp, 0.0)
            pr.poly("Y", wisp, 0.3)
            pr.poly("R", wisp, 0.35)
    else:
        pr.rect("B", 0, 0, 1600, HZ + 40, 0.42)
        pr.ellipse("B", 1470, 130, 42, val=0.0)  # a plain printed sun disc (no clip-art rays)
        pr.ellipse("Y", 1470, 130, 42, val=0.9)
        # (the two flat paper wisps read as stickers in the sky and were dropped)

    # ---- distant plateau (40-100 km): flat blue tints -----------------------------------
    for i, (r, v) in enumerate([]):
        pts = sp.stylize(sp.ridge_points(r), 3)
        poly = [(-10, 900)] + pts + [(1610, 900)]
        pr.poly("B", poly, v if not night else 1.0)
        if night:
            pr.poly("R", poly, 0.5)

    # ---- Kibo -------------------------------------------------------------------------
    p2 = sp.stylize(sp.ridge_points(L[2]), 2.0)
    body = [(-10, 900)] + p2 + [(1610, 900)]
    knock(body)
    pr.poly("B", body, 1.0)
    pr.poly("R", body, (0.4 if tod != "dusk" else 0.62) if not night else 0.9)
    # light (west/left) facet pulled lighter: less red on the long west flank
    west = [(x, y) for x, y in p2 if x < sx - 60]
    if not night:
        pr.poly("B", west + [(sx - 60, sp.ridge_y(L[2], sx - 60)), (sx - 330, 520), (-10, 520)], 0.78)
    # glaciers: rim line plus separate broad tongues down the south face (paper, blunt ends)
    dense = sp.densify(p2, 3)
    rim = [(x, y) for x, y in dense if y < sy + 26 * KZ and abs(x - sx) < 190 * KZ]
    rim_lo = [(x, y + 7) for x, y in rim[::-1]]
    gl_vals = {"B": 0.0, "R": 0.0} if not night else {"B": 0.45, "R": 0.75}
    if tod == "dusk":  # alpenglow on the ice
        gl_vals = {"B": 0.0, "R": 0.3, "Y": 0.1}
    for k, v in gl_vals.items():
        pr.poly(k, rim + rim_lo, v)
    for (u0, w, ln, sk) in [(-50, 40, 34, -0.2), (30, 46, 38, 0.1), (110, 30, 24, 0.35)]:  # (the far-left tongue sat off the rim and read as a pasted flag)
        x0, w, ln = sx + u0 * KZ, w * KZ, ln * KZ
        y0 = sp.ridge_y(L[2], x0) + 2
        tongue = [(x0 - w / 2, sp.ridge_y(L[2], x0 - w / 2) + 2), (x0 + w / 2, sp.ridge_y(L[2], x0 + w / 2) + 2), (x0 + w * 0.3 + sk * ln, y0 + ln), (x0 - w * 0.05 + sk * ln, y0 + ln + 4),
                  (x0 - w * 0.35 + sk * ln, y0 + ln * 0.8)]
        for k, v in gl_vals.items():
            pr.poly(k, tongue, v)
        # small blue shade side on each tongue
        pr.poly("B", [(x0 + w * 0.15, sp.ridge_y(L[2], x0 + w * 0.15) + 2), (x0 + w / 2, sp.ridge_y(L[2], x0 + w / 2) + 2), (x0 + w * 0.3 + sk * ln, y0 + ln), (x0 + w * 0.05 + sk * ln, y0 + ln + 2)], 0.25 if not night else 0.5)

    # ---- the cloud belt: one long band with lumpy tops, the dome floats above it --------
    cb_top = 470.0
    belt = [(-10, cb_top + 30)]
    x = -10.0
    lumps = []
    while x < 1620:
        r = rng.uniform(22, 44)
        lumps.append((x, cb_top + rng.uniform(-6, 14), r))
        x += r * 1.4
    # (the loop above only keeps rng's draw sequence for later items) billowed belt: three lobe size classes,
    # uneven steps, big lobes lifted higher, so the belt does not read as one even row of scallops
    lrng = random.Random(41)
    lumps = []
    x = -30.0
    while x < 1640:
        cls = lrng.random()
        r = lrng.uniform(14, 20) if cls < 0.35 else (lrng.uniform(26, 36) if cls < 0.75 else lrng.uniform(44, 62))
        lift = (r - 14) * lrng.uniform(0.35, 0.7)
        lumps.append((x, cb_top + 12 - lift + lrng.uniform(-4, 4), r))
        x += r * lrng.uniform(0.8, 1.35)
    belt = [(-10, cb_top + 20), (1610, cb_top + 20), (1610, 548), (-10, 548)]
    vals = {"B": 0.0, "R": 0.0, "Y": 0.0} if not night else {"B": 0.6, "R": 0.0, "Y": 0.0}
    if tod == "dusk":  # the belt catches the low sun: a warm pink-apricot tint, not bare paper
        vals = {"B": 0.0, "R": 0.22, "Y": 0.3}
    for k, v in vals.items():
        pr.poly(k, belt, v)
        for (lx, ly, r) in lumps:
            pr.ellipse(k, lx, ly + r * 0.5, r, r * 0.7, v)
    # cloud belt's shaded underside: a blue tint step
    under = [(-10, 530), (1610, 530), (1610, 548), (-10, 548)]
    pr.poly("B", under, 0.0 if not night else 0.75)

    # ---- forest / farm belt (layer 3) under the clouds: green = blue over yellow ----------
    p3 = sp.stylize(sp.ridge_points(L[3], 4), 3)
    p3 = [(x, 547.0) for x, y in p3]
    band = [(-10, 900)] + p3 + [(1610, 900)]
    knock(band)
    if night:
        pr.poly("B", band, 1.0)
        pr.poly("K", band, 0.4)
    else:
        pr.poly("B", band, 0.75)
        pr.poly("Y", band, 0.9)
    # rows of round crowns along its top (shade trees, banana groves)
    for i in range(70):
        x = -10 + i * 24 + rng.uniform(-5, 5)
        y = 552 + rng.uniform(-2, 6)
        r = rng.uniform(9, 15)
        if night:
            pr.ellipse("K", x, y, r, r * 0.8, 0.4)
            pr.ellipse("B", x, y, r, r * 0.8, 1.0)
        else:
            pr.ellipse("B", x, y, r, r * 0.8, 0.75)
            pr.ellipse("Y", x, y, r, r * 0.8, 0.9)
            pr.ellipse("K", x + r * 0.3, y + r * 0.25, r * 0.6, r * 0.4, 0.25)

    # ---- the savanna: golden grass plain, red earth road -----------------------------------
    plain = [(-10, 612), (500, 606), (1000, 612), (1610, 604), (1610, 900), (-10, 900)]
    knock(plain)
    if night:
        pr.poly("B", plain, 1.0)
        pr.poly("R", plain, 0.55)
        pr.poly("K", plain, 0.2)
    else:
        pr.poly("Y", plain, 0.92)
        pr.poly("R", plain, 0.18 if tod != "dusk" else 0.32)
    # far bush line: a key-tint strip of low thorn scrub
    for i in range(80):
        x = -10 + i * 21 + rng.uniform(-4, 4)
        y = 612 + rng.uniform(-2, 2)
        pr.ellipse("B", x, y, rng.uniform(8, 13), 4.5, 0.75 if not night else 1.0)
        if night:
            pr.ellipse("K", x, y, 10, 4.5, 0.5)
    # grass strokes in bands (stepped value: a second yellow pass + red flecks)
    for row in range(5):
        y0 = 640 + row * 34
        for i in range(40):
            x = rng.uniform(-10, 1610)
            pr.poly("R", [(x, y0 + 10), (x + 3, y0), (x + 6, y0 + 10)], 0.35 if not night else 0.0)
            if night:
                pr.poly("K", [(x, y0 + 10), (x + 3, y0), (x + 6, y0 + 10)], 0.25)
    # red laterite track: a thin curving ribbon from the bush line down to the Maasai, ending
    # in the grass well above the foot of the frame
    def bez(t):
        p0, p1, p2 = (1000, 614), (700, 676), (912, 786)
        a, b, c = (1 - t) ** 2, 2 * t * (1 - t), t * t
        return (a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1])
    lft, rgt = [], []
    N = 40
    for i in range(N + 1):
        t = i / N
        x, y = bez(t)
        x2, y2 = bez(min(1, t + 0.01))
        x1, y1 = bez(max(0, t - 0.01))
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        w = 1.0 + 7.5 * t * t
        lft.append((x + nx * w, y + ny * w))
        rgt.append((x - nx * w, y - ny * w))
    road = lft + rgt[::-1]
    for k, v in ({"R": 0.62, "Y": 1.0, "B": 0.0} if not night else {"R": 0.3, "B": 1.0, "K": 0.25}).items():
        pr.poly(k, road, v)

    # ---- acacias (umbrella thorn): key trunks, flat layered crowns --------------------------
    def acacia(x, base, h, w):
        crown_y = base - h
        # trunk forks into a vase
        pr.poly("K", [(x - h * 0.03, base), (x + h * 0.03, base), (x + h * 0.02, base - h * 0.45), (x - h * 0.02, base - h * 0.45)], 1.0)
        for dx in (-w * 0.35, -w * 0.1, w * 0.2, w * 0.38):
            pr.line("K", [(x, base - h * 0.42), (x + dx, crown_y + h * 0.05)], max(1.2, h * 0.022))
        tiers = [(0.0, w, h * 0.10), (h * 0.08, w * 0.62, h * 0.08)]
        for (oy, ww, hh) in tiers:
            cy = crown_y - oy
            lobes = [(x - ww * 0.36, cy - hh * 0.1, ww * 0.16), (x - ww * 0.14, cy - hh * 0.35, ww * 0.18), (x + ww * 0.1, cy - hh * 0.3, ww * 0.18),
                     (x + ww * 0.34, cy - hh * 0.05, ww * 0.16)]
            base_r = [x - ww / 2, cy - hh * 0.2, x + ww / 2, cy + hh * 0.5]
            if night:
                pr.rect("K", *base_r, 1.0)
                for (lx, ly, rr) in lobes:
                    pr.ellipse("K", lx, ly, rr, hh * 0.6, 1.0)
            else:
                for k, v in (("B", 0.85), ("Y", 1.0), ("R", 0.0)):
                    pr.rect(k, *base_r, v)
                    for (lx, ly, rr) in lobes:
                        pr.ellipse(k, lx, ly, rr, hh * 0.6, v)
                pr.rect("K", x - ww / 2, cy + hh * 0.2, x + ww / 2, cy + hh * 0.5, 0.6)

    acacia(380, 770, 220, 280)
    acacia(420, 640, 70, 100)
    acacia(1210, 650, 90, 130)
    acacia(1560, 770, 200, 260)
    acacia(985, 628, 46, 64)

    # ---- elephants: blue-grey herd in the middle distance ----------------------------------
    def elephant(x, base, s, face=1):
        f = face
        body = [(x - 34 * s * f, base - 14 * s), (x - 30 * s * f, base - 40 * s), (x + 4 * s * f, base - 46 * s), (x + 26 * s * f, base - 36 * s),
                (x + 30 * s * f, base - 14 * s)]
        ink = {"B": 0.55, "R": 0.3, "Y": 0.0, "K": 0.35} if not night else {"K": 1.0, "B": 0.0, "R": 0.0}
        legs = [(x - 28 * s * f, x - 18 * s * f), (x - 12 * s * f, x - 3 * s * f), (x + 12 * s * f, x + 21 * s * f)]
        for k, v in ink.items():
            pr.poly(k, body, v)
            for (a, b) in legs:
                pr.rect(k, min(a, b), base - 18 * s, max(a, b), base, v)
            # head and ear
            pr.ellipse(k, x + 30 * s * f, base - 36 * s, 13 * s, 14 * s, v)
            pr.poly(k, [(x + 36 * s * f, base - 30 * s), (x + 44 * s * f, base - 12 * s), (x + 40 * s * f, base - 2 * s), (x + 34 * s * f, base - 2 * s),
                        (x + 36 * s * f, base - 14 * s), (x + 28 * s * f, base - 26 * s)], v)
        pr.poly("K", [(x + 18 * s * f, base - 46 * s), (x + 28 * s * f, base - 20 * s), (x + 16 * s * f, base - 22 * s)], 0.6 if not night else 0.0)  # ear
        pr.ellipse("K", x + 34 * s * f, base - 38 * s, 1.6 * s, 1.6 * s, 1.0)
        tusk = [(x + 34 * s * f, base - 22 * s), (x + 46 * s * f, base - 18 * s), (x + 34 * s * f, base - 19 * s)]
        knock(tusk)
        pr.line("K", [(x - 34 * s * f, base - 34 * s), (x - 38 * s * f, base - 18 * s)], 1.2)

    elephant(560, 690, 1.25, 1)
    elephant(660, 682, 1.0, 1)
    elephant(730, 676, 0.62, 1)   # calf
    elephant(450, 676, 0.9, -1)

    # ---- giraffes by the acacia on the right -------------------------------------------------
    # a few plains zebras grazing below the elephants (paper bodies with key-plate stripes; moonlit at night)
    def zebra(x, base, s, face=1, graze=False):
        def Z(u, v):
            return (x + face * u * s, base - v * s)
        body = [Z(-15, 14), Z(-14, 22), Z(-4, 24), Z(8, 23.5), Z(13, 20), Z(13, 14), Z(-13, 12.5)]
        hy = 10 if graze else 30
        neck = [Z(8, 23), Z(12, 23.5), Z(20, hy + 2), Z(17, hy - 1), Z(10, 17)]
        head = [Z(17, hy + 2), Z(22, hy + 1), Z(25, hy - 5), Z(22, hy - 6), Z(17, hy - 2)]
        for part in (body, neck, head):
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, part, 0.0)
            if tod == "dusk":
                pr.poly("Y", part, 0.35)
        for i, u in enumerate((-12, -8, -4, 0, 4, 8)):  # body stripes, slightly bent
            pr.line("K", [Z(u, 23.5), Z(u + 1.5, 18), Z(u, 13)], 1.3 * s, 0.9)
        pr.line("K", [Z(12, 22), Z(17, hy + 1)], 1.1 * s, 0.9)  # mane
        pr.ellipse("K", *Z(24, hy - 5), 1.4 * s, 1.4 * s, 0.9)  # muzzle
        for lu in (-11, -8, 8, 11):
            pr.line("K", [Z(lu, 13), Z(lu, 0)], 1.3 * s, 0.9)
        pr.line("K", [Z(-14.5, 21), Z(-17, 12)], 0.9 * s, 0.9)  # tail
        pr.ellipse("K", x, base + 1, 16 * s, 1.6, 0.25)
    zebra(636, 758, 1.6, 1, graze=True)
    zebra(712, 750, 1.5, -1)
    zebra(778, 762, 1.65, 1)
    def giraffe(x, base, s, face=-1):
        f = face
        ink = {"Y": 1.0, "R": 0.45, "B": 0.0} if not night else {"K": 1.0}
        legs = [(x - 20 * s, x - 16 * s), (x - 12 * s, x - 8 * s), (x + 10 * s, x + 14 * s), (x + 18 * s, x + 22 * s)]
        bodyp = [(x - 24 * s, base - 60 * s), (x + 26 * s, base - 66 * s), (x + 26 * s, base - 50 * s), (x - 22 * s, base - 46 * s)]
        neck = [(x + 18 * s * (1 if f > 0 else -1) * -1 if False else x + 18 * s * f, base - 62 * s), (x + 30 * s * f, base - 130 * s),
                (x + 38 * s * f, base - 128 * s), (x + 28 * s * f, base - 58 * s)]
        neck = [(x + 14 * s * f, base - 62 * s), (x + 30 * s * f, base - 128 * s), (x + 40 * s * f, base - 126 * s), (x + 28 * s * f, base - 56 * s)]
        head = [(x + 28 * s * f, base - 132 * s), (x + 50 * s * f, base - 126 * s), (x + 50 * s * f, base - 120 * s), (x + 36 * s * f, base - 122 * s)]
        for k, v in ink.items():
            for (a, b) in legs:
                pr.rect(k, a, base - 50 * s, b, base, v)
            pr.poly(k, bodyp, v)
            pr.poly(k, neck, v)
            pr.poly(k, head, v)
        if not night:  # patches: key-tint blocks, mid-century style
            for (px, py) in [(-14, -56), (0, -58), (14, -60), (-6, -50), (8, -52), (20, -56)]:
                pr.poly("K", [(x + px * s, base + py * s), (x + (px + 6) * s, base + (py - 1) * s), (x + (px + 5) * s, base + (py + 5) * s), (x + (px - 1) * s, base + (py + 5) * s)], 0.45)
            for t in (0.25, 0.5, 0.75):
                nx = x + (16 + 16 * t) * s * f
                ny = base - (62 + 64 * t) * s
                pr.poly("K", [(nx, ny), (nx + 5 * s * f, ny - 2 * s), (nx + 5 * s * f, ny + 4 * s), (nx, ny + 5 * s)], 0.45)
        pr.line("K", [(x + 32 * s * f, base - 132 * s), (x + 32 * s * f, base - 140 * s)], 1.2)
        pr.line("K", [(x + 36 * s * f, base - 132 * s), (x + 37 * s * f, base - 140 * s)], 1.2)
        pr.line("K", [(x - 24 * s * f * -1 if False else x - 24 * s, base - 58 * s), (x - 30 * s, base - 36 * s)], 1.0)

    def giraffe(x, base, s, face=1):
        f = face

        def P(u, v):  # local coords: u forward, v up
            return (x + u * s * f, base - v * s)
        ink = {"Y": 1.0, "R": 0.45, "B": 0.0} if not night else {"K": 1.0}
        if tod == "dusk":  # backlit at sunset: giraffes print as deep brown against the gold plain
            ink = {"Y": 1.0, "R": 0.8, "B": 0.45}
        body = [P(-26, 66), P(10, 74), P(24, 72), P(28, 60), P(20, 52), P(-22, 50), P(-28, 58)]
        neck = [P(12, 72), P(34, 138), P(44, 140), P(28, 62)]
        head = [P(34, 136), P(40, 146), P(58, 138), P(58, 132), P(42, 132)]
        legs = [(-24, -20), (-15, -11), (14, 18), (22, 26)]
        for k, v in ink.items():
            pr.poly(k, body, v)
            pr.poly(k, neck, v)
            pr.poly(k, head, v)
            for (a, b) in legs:
                pr.poly(k, [P(a, 54), P(b, 54), P(b - 0.5, 0), P(a + 0.5, 0)], v)
        if not night:  # patches: key-tint polygons in a loose grid
            for (pu, pv) in [(-20, 62), (-8, 66), (4, 68), (16, 66), (-14, 56), (0, 58), (12, 58), (20, 62)]:
                pr.poly("K", [P(pu, pv), P(pu + 7, pv + 1), P(pu + 6, pv - 5), P(pu, pv - 5)], 0.5)
            for t in (0.2, 0.42, 0.64, 0.84):
                nu, nv = 20 + 18 * t, 70 + 64 * t
                pr.poly("K", [P(nu, nv), P(nu + 6, nv + 1), P(nu + 6, nv - 4), P(nu, nv - 4)], 0.5)
        pr.line("K", [P(40, 145), P(39, 154)], 1.3)
        pr.line("K", [P(45, 145), P(46, 154)], 1.3)
        pr.line("K", [P(-27, 62), P(-33, 38)], 1.1)
        pr.ellipse("K", *P(48, 139), 1.4 * s, 1.4 * s, 1.0)
        pr.line("K", [P(30, 66), P(42, 134)], 1.0)  # mane

    giraffe(1290, 700, 1.0, 1)
    giraffe(1370, 694, 0.85, -1)

    # ---- Maasai walking in red shuka (foreground, grounded on the track's verge) -------------
    def maasai(x, base, s, lit=False):
        pr.ellipse("K", x, base - 62 * s, 5 * s, 6 * s, 1.0)
        shuka = [(x - 8 * s, base - 54 * s), (x + 8 * s, base - 54 * s), (x + 10 * s, base - 16 * s), (x - 9 * s, base - 16 * s)]
        knock(shuka)
        if night:
            pr.poly("K", shuka, 1.0)
        else:
            pr.poly("R", shuka, 1.0)
            pr.poly("Y", shuka, 0.35)
            # checked shuka: key stripes
            for j in range(3):
                pr.rect("K", x - 8 * s, base - (48 - j * 12) * s, x + 9 * s, base - (46 - j * 12) * s, 0.7)
        pr.rect("K", x - 5 * s, base - 16 * s, x - 2 * s, base, 1.0)
        pr.rect("K", x + 2 * s, base - 16 * s, x + 5 * s, base, 1.0)
        pr.line("K", [(x + 13 * s, base + 2), (x + 13 * s, base - 84 * s)], 1.4)  # staff / spear
        pr.ellipse("Y" if not night else "K", x, base - 56 * s, 6 * s, 2 * s, 1.0)  # beaded collar

    for (x, s) in [(884, 1.1), (918, 1.04), (952, 1.12)]:
        maasai(x, 792, s)
    if night:  # a boma fire with its glow, the walkers become silhouettes by it
        fx, fy = 1010, 790
        pr.ellipse("B", fx, fy - 6, 46, 16, 0.4)
        pr.ellipse("R", fx, fy - 6, 46, 16, 0.0)
        pr.ellipse("Y", fx, fy - 6, 46, 16, 0.55)
        pr.poly("Y", [(fx - 10, fy), (fx, fy - 30), (fx + 10, fy)], 1.0)
        pr.poly("B", [(fx - 10, fy), (fx, fy - 30), (fx + 10, fy)], 0.0)
        pr.poly("K", [(fx - 4, fy), (fx, fy - 14), (fx + 4, fy)], 0.0)
        pr.line("K", [(fx - 16, fy + 2), (fx + 16, fy - 2)], 2.0)
        # manyatta huts with a lit doorway
        for hx in (1080, 1140):
            pr.ellipse("K", hx, fy - 4, 26, 22, 0.8)
            pr.rect("K", hx - 26, fy - 4, hx + 26, fy + 2, 0.8)
            pr.rect("B", hx - 4, fy - 12, hx + 4, fy, 0.0)
            pr.rect("R", hx - 4, fy - 12, hx + 4, fy, 0.0)
            pr.rect("Y", hx - 4, fy - 12, hx + 4, fy, 1.0)
            pr.rect("K", hx - 4, fy - 12, hx + 4, fy, 0.0)
    else:  # by day the same Maasai manyatta: low mud-and-dung huts inside a thorn boma, a few goats
        fy = 790
        for (hx, hw, hh) in [(1076, 34, 28), (1150, 38, 31), (1222, 30, 26)]:
            hut = [(hx - hw, fy + 2)] + [(hx + hw * math.cos(math.pi * (1 - t / 10)), fy - 4 - hh * math.sin(math.pi * t / 10)) for t in range(11)] + [(hx + hw, fy + 2)]
            knock(hut)
            pr.poly("Y", hut, 0.75)
            pr.poly("R", hut, 0.4)
            pr.poly("B", hut, 0.3)
            pr.poly("K", [(hx + hw * 0.2, fy - 4 - hh * 0.98)] + [(hx + hw * math.cos(math.pi * (1 - t / 10)), fy - 4 - hh * math.sin(math.pi * t / 10)) for t in range(6, 11)] + [(hx + hw, fy + 2), (hx + hw * 0.35, fy + 2)], 0.25)  # shade side
            pr.rect("K", hx - 4, fy - 12, hx + 4, fy + 1, 0.9)  # doorway
        fence = []
        frng = random.Random(23)
        x = 1036.0
        while x < 1258:
            fence.append((x, fy + 4 - frng.uniform(0, 3)))
            fence.append((x + 4, fy - 6 - frng.uniform(0, 5)))
            x += 8
        pr.line("K", fence, 1.2, 0.85)
        for (gx, gs) in [(1280, 1.2), (1306, 1.05)]:  # goats
            pr.ellipse("K", gx, fy - 8 * gs, 8 * gs, 4.5 * gs, 1.0)
            pr.ellipse("K", gx + 8 * gs, fy - 12 * gs, 3 * gs, 2.5 * gs, 1.0)
            for lx in (-5, -2, 3, 6):
                pr.rect("K", gx + lx * gs - 0.8, fy - 5 * gs, gx + lx * gs + 0.8, fy, 1.0)


def main():
    out, W, H, tod = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    d = sp.load("kilimanjaro")
    ink = dict(INKS["night" if tod == "night" else "noon"])
    paper = ink.pop("paper")
    pr = sp.Print(W, H, ink, paper, ss=3 if W <= 1600 else 2, focus_x=d["summit"]["x"])
    scene(pr, tod, d)
    sp.save(pr.render(), out)


if __name__ == "__main__":
    main()
