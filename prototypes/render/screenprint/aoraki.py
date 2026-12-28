"""Aoraki / Mount Cook and Tasman from Lake Matheson as a mid-century screen print.

Reuses rainier.py's lake machinery (a squashed mirror of the print, masked by a water plate).
Usage: python aoraki.py <out.png> <W> <H> <noon|night|dusk>
"""
import math
import random

import rainier
import sp


def scene(pr, tod, d):
    night = tod == "night"
    dusk = tod == "dusk"
    rng = random.Random(10)
    L = [l["ridge"] for l in d["layers"]]
    sx, sy = d["summit"]["x"], d["summit"]["y"]

    def knock(pts):
        for k in ("B", "R", "Y", "K"):
            pr.poly(k, pts, 0.0)

    def layer(r, tol):
        pts = sp.stylize(sp.ridge_points(r), tol)
        return pts, [(-10, 900)] + pts + [(1610, 900)]

    # ---- sky ------------------------------------------------------------------------------
    if night:
        pr.rect("B", 0, 0, 1600, 900, 1.0)
        for i in range(170):
            x, y = rng.uniform(0, 1600), rng.uniform(8, 420)
            pr.ellipse("B", x, y, rng.choice([1.1, 1.1, 1.4, 1.9]), val=0.0)
        # the Southern Cross, a small kite of brighter stars
        for (x, y) in [(1180, 90), (1200, 150), (1160, 122), (1228, 118)]:
            pr.poly("B", [(x, y - 8), (x + 2, y - 2), (x + 8, y), (x + 2, y + 2), (x, y + 8), (x - 2, y + 2), (x - 8, y), (x - 2, y - 2)], 0.0)
        pr.ellipse("B", 1330, 200, 30, val=0.0)
        pr.ellipse("Y", 1330, 200, 30, val=0.45)
    elif dusk:  # dawn-pink on the Divide is the Matheson classic; printed as stepped bands
        for y0, y1, inks in [(0, 160, dict(B=0.7)), (160, 300, dict(B=0.3, R=0.36)), (300, 440, dict(R=0.34, Y=0.48)), (440, 900, dict(Y=0.66, R=0.24))]:
            for k, v in inks.items():
                pr.rect(k, 0, y0, 1600, y1, v)
    else:
        pr.rect("B", 0, 0, 1600, 900, 0.6)
        pr.ellipse("B", 1300, 110, 40, val=0.0)
        pr.ellipse("Y", 1300, 110, 40, val=1.0)

    traced(pr, tod, sx, rng)
    return


def traced(pr, tod, sx, rng):
    """Hand-traced Lake Matheson view (ref-1/ref-2): Tasman a sharp pyramid left, Aoraki's long tilted ridge with
    its high point at the right end, snow only on the central cluster, a dark bush foothill on the left and the
    podocarp wall climbing high on the right (the dark V)."""
    night = tod == "night"
    dusk = tod == "dusk"

    def A(ax, ay):  # app-crop px (1280x820, summit at 704) -> frame units
        return (sx + (ax - 704) / 0.9111, ay / 0.9111)

    def AP(pts):
        return [A(x, y) for x, y in pts]

    def knock(pts):
        for k in ("B", "R", "Y", "K"):
            pr.poly(k, pts, 0.0)

    def fill(pts, inks):
        knock(pts)
        for k, v in inks.items():
            pr.poly(k, pts, v)

    sky_pts = [(-400, 330), (150, 312), (230, 292), (300, 266), (345, 252), (392, 270), (440, 250), (470, 262),
               (520, 206), (566, 250), (600, 252), (640, 226), (680, 208), (712, 192), (742, 228), (790, 258),
               (830, 250), (870, 262), (905, 246), (950, 268), (1000, 262), (1060, 286), (1130, 298), (1700, 320)]

    def sky_y(ax):
        for (x0, y0), (x1, y1) in zip(sky_pts, sky_pts[1:]):
            if x0 <= ax <= x1:
                return y0 + (y1 - y0) * (ax - x0) / (x1 - x0)
        return 320

    # greywacke body of the Divide
    body = sky_pts + [(1700, 820), (-400, 820)]
    fill(AP(body), {"B": 1.0, "R": 0.55, "K": 0.25} if night else {"B": 0.66, "R": 0.3 if dusk else 0.18, "Y": 0.08, "K": 0.06})
    # snow on the central cluster only: lower edge with broad blunt lobes, deeper under the two summits
    srng = random.Random(4)
    top = [(x, sky_y(x) - 1) for x in range(250, 1092, 6)]
    low = []
    for x in range(1090, 249, -14):
        taper = min(1.0, (x - 250) / 90.0, (1090 - x) / 110.0)
        dep = 40 + 70 * math.exp(-((x - 700) / 70.0) ** 2) + 58 * math.exp(-((x - 520) / 55.0) ** 2) \
            + 22 * math.cos((x - 250) / 41.0) ** 2 + srng.uniform(-4, 4)
        low.append((x, sky_y(x) + max(2, dep * taper)))
    snow = top + low
    snow_inks = {"R": 0.5, "B": 0.38} if night else ({"R": 0.38, "Y": 0.34} if dusk else {})
    fill(AP(snow), snow_inks)
    # snow shade faces (sun from the right: faces left of each summit spur are in shade), straight-edged planes
    for (lx, px, depth) in [(470, 520, 95), (600, 712, 98), (870, 905, 50), (790, 830, 46), (392, 440, 50), (300, 345, 40)]:
        py, ly = sky_y(px), sky_y(lx)
        face = [(lx, ly + 1), (px, py + 1), (px - 8, py + depth), (lx + (px - lx) * 0.35, ly + depth * 0.55)]
        pr.poly("B", AP(face), 0.5 if night else 0.3)
    # (rock ribs dropped: free-standing ribs under the snow read as hanging posts)
    # greywacke spurs below the snow: lit wedges hanging from the snow foot, widening down behind the bush
    def snow_low(x):
        taper = min(1.0, max(0.0, (x - 250) / 90.0), max(0.0, (1090 - x) / 110.0))
        dep = 40 + 70 * math.exp(-((x - 700) / 70.0) ** 2) + 58 * math.exp(-((x - 520) / 55.0) ** 2) \
            + 22 * math.cos((x - 250) / 41.0) ** 2
        return sky_y(x) + max(2, dep * taper)
    # (lit spur wedges dropped: pointed wedges under the snow read as searchlight beams)
    # a far bush ridge stepping in front of the greywacke (rounded crests, palest bush tone)
    f0 = [(-400, 400), (330, 392), (380, 372), (440, 384), (520, 410), (600, 396), (660, 412), (760, 430), (830, 404),
          (880, 388), (960, 398), (1040, 372), (1110, 360), (1700, 350), (1700, 820), (-400, 820)]
    fill(AP(f0), {"B": 1.0, "R": 0.3, "K": 0.32} if night else {"B": 0.68, "Y": 0.24, "R": 0.08, "K": 0.06})

    # bush-clad foothills in front of the Divide: lighter far, darker near
    f1 = [(-400, 430), (150, 404), (300, 436), (450, 470), (600, 452), (760, 484), (900, 446), (1050, 418), (1700, 400), (1700, 820), (-400, 820)]
    fill(AP(f1), {"B": 1.0, "K": 0.42} if night else {"B": 0.74, "Y": 0.32, "K": 0.1})
    f2 = [(-400, 510), (250, 522), (500, 540), (700, 566), (900, 548), (1700, 520), (1700, 820), (-400, 820)]
    fill(AP(f2), {"B": 1.0, "K": 0.5} if night else {"B": 0.85, "Y": 0.48, "K": 0.2})
    # the big dark bush foothill framing the left (ref-1)
    lf = [(-400, 250), (40, 240), (90, 232), (140, 250), (210, 302), (300, 378), (390, 452), (470, 528), (540, 600), (560, 820), (-400, 820)]
    fill(AP(lf), {"B": 1.0, "K": 0.62} if night else {"B": 0.92, "Y": 0.5, "K": 0.38})
    # its lit spur faces (stepped planes, flat inks)
    for spur in [[(90, 232), (140, 250), (205, 330), (150, 372)], [(210, 302), (300, 378), (300, 450), (225, 425)]]:
        if not night:
            fill(AP(spur), {"B": 0.86, "Y": 0.6, "K": 0.26})
    # the podocarp wall rising on the right, canopy lumps + kahikatea spires
    rw = [(720, 646), (780, 600), (860, 560), (960, 500), (1060, 440), (1150, 386), (1230, 336), (1700, 300), (1700, 820), (720, 820)]
    wall_inks = {"B": 1.0, "K": 0.72} if night else {"B": 0.96, "Y": 0.62, "K": 0.48}
    fill(AP(rw), wall_inks)
    shore_band = [(-400, 606), (1700, 596), (1700, 700), (-400, 700)]
    fill(AP(shore_band), wall_inks)
    frng = random.Random(6)

    def crown_line(ax):
        if ax < 720:
            return 606
        for (x0, y0), (x1, y1) in zip(rw, rw[1:7]):
            if x0 <= ax <= x1:
                return min(606, y0 + (y1 - y0) * (ax - x0) / (x1 - x0))
        return 330
    ax = -380
    while ax < 1700:
        y = crown_line(ax)
        r = frng.uniform(9, 18)
        for k, v in wall_inks.items():
            pr.ellipse(k, *A(ax, y + 3), r, r * 0.72, v)
        if frng.random() < 0.34:  # kahikatea: tall straight trunk, small tiered dark crowns
            h = frng.uniform(46, 96) * (1.25 if ax > 800 else 1.0)
            for t, (ox, rx_, ry_) in enumerate([(0, 4, 0.07), (-5, 6, 0.07), (5, 6, 0.07), (-4, 7, 0.08), (4, 7, 0.08), (0, 8, 0.09)]):
                cy = y - h + 5 + t * h * 0.085
                for k, v in wall_inks.items():
                    pr.ellipse(k, *A(ax + ox, cy), rx_, max(5, h * ry_), min(1.0, v + 0.05))
            pr.line("K", AP([(ax, y), (ax, y - h * 0.75)]), 2.2, 0.8)
        ax += frng.uniform(13, 26)
    # a pale morning mist strip at the forest foot (flat band, crisp edge)
    if not night:
        mist = AP([(-400, 634), (200, 630), (600, 636), (1000, 631), (1700, 634), (1700, 644), (-400, 644)])
        knock(mist)
        pr.poly("B", mist, 0.38)
        pr.poly("Y", mist, 0.18)
    # the far shore line: raupo reeds on the water
    shore = AP([(-400, 640), (1700, 638), (1700, 648), (-400, 648)])
    fill(shore, {"B": 1.0, "K": 0.4} if night else {"Y": 0.75, "R": 0.3, "B": 0.35})
    # kahu (swamp harrier) gliding, wings in a shallow V, right of the summit (day only)
    hx, hy = 1010, 150
    if not night:
        pr.poly("K", AP([(hx - 30, hy - 8), (hx - 6, hy + 2), (hx, hy - 1), (hx + 6, hy + 2), (hx + 30, hy - 8), (hx + 4, hy + 5), (hx, hy + 9), (hx - 4, hy + 5)]), 0.85)
    return


def _unused(pr, tod, d, L, sx, sy, night, dusk, layer, knock):
    p2, b2 = layer(L[2], 1.4)
    knock(b2)
    if night:
        pr.poly("B", b2, 1.0)
        pr.poly("R", b2, 0.7)
    else:
        pr.poly("B", b2, 0.62)
        pr.poly("R", b2, 0.22 if not dusk else 0.35)
        pr.poly("Y", b2, 0.1)

    def rid(x):
        return sp.ridge_y(L[2], x)
    # snow: hangs from the crest in a jagged band (narrow, not a cap), deeper under the two summits
    srng = random.Random(4)
    top = [(x, rid(x) + 0.5) for x in range(-10, 1620, 8)]
    low = []
    for x in range(1610, -11, -16):
        dep = 46 + 30 * math.exp(-((x - sx) / 120.0) ** 2) + 26 * math.exp(-((x - 384) / 90.0) ** 2)
        low.append((x, rid(x) + dep + srng.uniform(-14, 14) + (18 if (x // 16) % 3 == 0 else 0)))
    snow = top + low
    knock(snow)
    if night:
        pr.poly("R", snow, 0.55)
        pr.poly("B", snow, 0.3)
    elif dusk:
        pr.poly("R", snow, 0.35)
        pr.poly("Y", snow, 0.3)
    # shade faces: blue wedges right of Tasman and Aoraki
    for (fx0, w, ln) in []:
        y0 = rid(fx0)
        fac = [(fx0, y0 + 1), (fx0 + w * 0.6, rid(fx0 + w * 0.6) + 1), (fx0 + w, y0 + ln), (fx0 + 10, y0 + ln * 0.85)]
        fac = [(fx, max(fy, rid(fx) + 1)) for fx, fy in fac]
        pr.poly("B", fac, 0.3 if not night else 0.5)

    # lower spurs of the Divide: stepped blue-grey ridges falling toward the bush, lighter far, darker near
    for (base, amp, val, seed) in [(400, 26, 0.72, 1), (450, 22, 0.82, 2)]:
        sr = random.Random(seed)
        spur = [(-10, base)]
        x = -10
        while x < 1620:
            x += sr.uniform(40, 110)
            spur.append((x, base + sr.uniform(-amp, amp)))
        spur += [(1610, 900), (-10, 900)]
        pr.poly("B", spur, val if not night else 1.0)
        pr.poly("K", spur, 0.06 if not night else 0.25)

    # ---- bush-clad foothills (blue-green), then the dark podocarp wall with kahikatea spires --
    p1, b1 = layer(L[1], 2.0)
    knock(b1)
    if night:
        pr.poly("B", b1, 1.0)
        pr.poly("K", b1, 0.4)
    else:
        pr.poly("B", b1, 0.85)
        pr.poly("Y", b1, 0.45)
        pr.poly("K", b1, 0.15)
    p3, b3 = layer(L[3], 2.0)
    knock(b3)
    if night:
        pr.poly("B", b3, 1.0)
        pr.poly("K", b3, 0.6)
    else:
        pr.poly("B", b3, 0.95)
        pr.poly("Y", b3, 0.7)
        pr.poly("K", b3, 0.42)
    frng = random.Random(6)
    x = -10
    while x < 1620:  # rounded canopy lumps along the crest, kahikatea spires above them
        y = sp.ridge_y(L[3], x)
        r = frng.uniform(10, 22)
        inks = {"B": 0.95, "Y": 0.7, "K": 0.42} if not night else {"B": 1.0, "K": 0.6}
        for k, v in inks.items():
            pr.ellipse(k, x, y + 4, r, r * 0.7, v)
        if frng.random() < 0.3:
            h = frng.uniform(40, 90)
            w = h * 0.08
            spire = [(x, y - h), (x + w, y - h * 0.5), (x + w * 1.4, y), (x - w * 1.4, y), (x - w, y - h * 0.5)]
            for k, v in ({"B": 1.0, "Y": 0.6, "K": 0.6} if not night else {"B": 1.0, "K": 0.75}).items():
                pr.poly(k, spire, v)
        x += frng.uniform(14, 30)
    # the far shore line: a thin band of raupo reeds sitting on the water
    shore = [(-10, 700), (1610, 698), (1610, 711), (-10, 711)]
    knock(shore)
    pr.poly("Y", shore, 0.75 if not night else 0.0)
    pr.poly("R", shore, 0.3 if not night else 0.0)
    pr.poly("B", shore, 0.35 if not night else 1.0)
    if night:
        pr.poly("K", shore, 0.4)


def bank(pr, tod):
    """Near shore: flax fans and tree ferns at the sides, the jetty with visitors at the right."""
    night = tod == "night"
    poly = [(-10, 846), (360, 840), (760, 850), (1610, 842), (1610, 900), (-10, 900)]
    for k in ("B", "R", "Y", "K"):
        pr.poly(k, poly, 0.0)
    if night:
        pr.poly("B", poly, 1.0)
        pr.poly("K", poly, 0.5)
    else:
        pr.poly("Y", poly, 0.7)
        pr.poly("B", poly, 0.55)
        pr.poly("K", poly, 0.18)
    # harakeke (flax): fans of long sword leaves with a few dark flower stalks
    rng = random.Random(3)
    for (cx, cb, s) in [(70, 870, 1.5), (210, 860, 1.1), (1500, 866, 1.3)]:
        for j in range(11):
            a = math.radians(-90 + (j - 5) * 11 + rng.uniform(-4, 4))
            ln = 120 * s * rng.uniform(0.7, 1.0)
            tip = (cx + math.cos(a) * ln, cb + math.sin(a) * ln)
            leaf = [(cx - 3 * s, cb), (tip[0], tip[1]), (cx + 3 * s, cb)]
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, leaf, 0.0)
            pr.poly("B", leaf, 1.0)
            pr.poly("Y", leaf, 0.75 if not night else 0.0)
            pr.poly("K", leaf, 0.35 if j % 2 else 0.5)
        pr.line("K", [(cx + 4, cb), (cx + 10, cb - 150 * s)], 2.0, 0.9)
        for i in range(4):
            pr.ellipse("R" if not night else "K", cx + 9, cb - 110 * s - i * 9 * s, 3, 4, 0.9)
    # ponga (silver tree fern): a straight shaggy trunk and a flat, lacy crown of fronds (each frond a tapering
    # blade with serrated pinnae, so it reads as fern, not palm)
    fx, fb, fh = 120, 870, 300
    trunk = [(fx - 8, fb), (fx + 8, fb), (fx + 11, fb - fh), (fx + 1, fb - fh)]
    for k in ("B", "R", "Y", "K"):
        pr.poly(k, trunk, 0.0)
    for k, v in ({"R": 0.35, "Y": 0.4, "K": 0.78} if not night else {"B": 1.0, "K": 0.7}).items():
        pr.poly(k, trunk, v)
    for i in range(10):  # old frond bases on the trunk
        yy = fb - 40 - i * 26
        pr.line("K", [(fx - 7, yy), (fx + 9, yy - 6)], 2.0, 0.95)
    for j in range(11):
        a = math.radians(-172 + j * 16.4)
        ln = 140 + 26 * math.sin(j * 1.7)
        cx0, cy0 = fx + 6, fb - fh
        cen = []
        for t in range(13):
            u = t / 12
            cen.append((cx0 + math.cos(a) * ln * u, cy0 + math.sin(a) * ln * u * 0.55 + 52 * u * u))
        lft, rgt = [], []
        for t in range(1, 13):
            (x0, y0), (x1, y1) = cen[t - 1], cen[t]
            dx, dy = x1 - x0, y1 - y0
            n = math.hypot(dx, dy) or 1
            px_, py_ = -dy / n, dx / n
            u = t / 12
            w = (9 if t % 2 else 5) * (1 - u) + 1
            lft.append((x1 + px_ * w, y1 + py_ * w))
            rgt.append((x1 - px_ * w, y1 - py_ * w))
        blade = [cen[0]] + lft + rgt[::-1]
        for k, v in ({"B": 1.0, "Y": 0.6, "K": 0.42 if j % 2 else 0.55} if not night else {"B": 1.0, "K": 0.75}).items():
            pr.poly(k, blade, v)
        if not night:
            pr.line("K", cen, 1.2, 0.6)
    # koru: young fronds uncurling in the crown's centre (the NZ fern spiral)
    for (kx, kh, sgn) in [(fx - 4, 46, 1), (fx + 18, 38, -1), (fx + 6, 56, 1)]:
        pts = [(kx, fb - fh)]
        for t in range(1, 9):
            pts.append((kx + sgn * t * 0.6, fb - fh - kh * t / 8))
        cxk, cyk, rk = pts[-1][0] + sgn * 6, pts[-1][1], 6.0
        for t in range(16):
            ang = math.pi + sgn * t * 0.5
            r_ = rk * (1 - t / 22)
            pts.append((cxk + math.cos(ang) * r_ * sgn, cyk + math.sin(ang) * r_))
        pr.line("B", pts, 3.0, 1.0)
        pr.line("Y", pts, 3.0, 0.75 if not night else 0.0)
        pr.line("K", pts, 3.0, 0.3 if not night else 0.7)
    # the jetty ("View of Views") on the right with two visitors
    jx0, jx1, jy = 1080, 1520, 800  # (raised out of the plan-line strip; runs off the right edge toward the shore)
    deck = [(jx0, jy - 6), (jx1, jy - 10), (jx1, jy - 2), (jx0, jy + 2)]
    for k in ("B", "R", "Y", "K"):
        pr.poly(k, deck, 0.0)
    pr.poly("R", deck, 0.55 if not night else 0.0)
    pr.poly("Y", deck, 0.7 if not night else 0.0)
    pr.poly("K", deck, 0.3 if not night else 0.7)
    for px in range(jx0 + 10, jx1, 40):
        pr.line("K", [(px, jy - 2), (px, jy + 22)], 3, 0.7)
    pr.line("K", [(jx0, jy - 30), (jx1, jy - 34)], 2.0, 0.8)
    for px in range(jx0 + 10, jx1, 60):
        pr.line("K", [(px, jy - 6), (px, jy - 32)], 1.6, 0.8)
    for (vx, s, inks) in [(1250, 1.5, {"R": 1.0}), (1280, 1.4, {"B": 1.0, "Y": 0.5})]:
        b = jy - 6
        pr.ellipse("K", vx, b - 40 * s, 4.5 * s, 5 * s, 1.0)
        coat = [(vx - 7 * s, b - 34 * s), (vx + 7 * s, b - 34 * s), (vx + 8 * s, b - 12 * s), (vx - 8 * s, b - 12 * s)]
        for k in ("B", "R", "Y", "K"):
            pr.poly(k, coat, 0.0)
        for k, v in (inks if not night else {"K": 1.0}).items():
            pr.poly(k, coat, v)
        pr.poly("K", [(vx - 5 * s, b - 12 * s), (vx - 2 * s, b - 12 * s), (vx - 2 * s, b), (vx - 5 * s, b)], 1.0)
        pr.poly("K", [(vx + 2 * s, b - 12 * s), (vx + 5 * s, b - 12 * s), (vx + 5 * s, b), (vx + 2 * s, b)], 1.0)
    if night:
        pr.ellipse("Y", 1256, jy - 6 - 42 * 1.5, 2.6, 2.6, 1.0)
    # paradise shelducks on the dark water: drake dark grey, duck chestnut with a white head, wake lines
    if night:  # sparse thin moon glints under the moon (no ladder), and the visitor's torch on the deck
        grng = random.Random(9)
        for i, gy in enumerate([724, 741, 752, 774, 790, 818]):
            gw = grng.uniform(8, 24) * (1 - i / 9)
            gx = 1330 + grng.uniform(-34, 34)
            g = [(gx - gw, gy), (gx + gw, gy - 0.6), (gx + gw, gy + 1.4), (gx - gw, gy + 1.6)]
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, g, 0.0)
            pr.poly("Y", g, 0.4)
            pr.poly("B", g, 0.12)
    for (dx, dy, body, head) in [(548, 790, {"K": 0.85}, {"K": 0.9}), (606, 798, {"R": 0.9, "Y": 0.7, "K": 0.25}, {})]:
        S_ = 1.5  # drawn 1.5x so the pair reads at app size

        def D(u, v):
            return (dx + u * S_, dy + v * S_)
        pr.line("B", [D(-40, 9), D(16, 9)], 1.4, 0.0 if night else 0.35)
        hull = [D(-19, -4), D(-10, -5), D(2, -6), D(10, -5), D(15, 0), D(14, 5), D(-12, 6), D(-17, 2)]
        pr.poly("K" if not body.get("R") else "R", hull, 1.0)
        for k, v in body.items():
            pr.poly(k, hull, v)
        pr.line("K" if not body.get("R") else "R", [D(9, -3), D(10.5, -10)], 5.0 * S_, 0.9)
        hx_, hy_ = D(11.5, -12.5)
        if head:
            pr.ellipse("K", hx_, hy_, 4.6 * S_, 3.6 * S_, 0.95)
        else:
            for k in ("B", "R", "Y", "K"):
                pr.ellipse(k, hx_, hy_, 4.6 * S_, 3.6 * S_, 0.0)
            pr.ellipse("K", hx_, hy_, 4.6 * S_, 3.6 * S_, 0.08)
        pr.poly("Y" if not night else "K", [D(15.5, -13.5), D(20, -12), D(15.5, -11)], 0.9)
    # a kererū (wood pigeon) on a flax stalk: green back, white breast
    kx, ky = 216, 700
    pr.ellipse("B", kx, ky, 11, 8, 1.0)
    pr.ellipse("Y", kx, ky, 11, 8, 0.7 if not night else 0.0)
    pr.ellipse("K", kx + 8, ky - 7, 4.5, 4.5, 0.8)
    for k in ("B", "Y", "K"):
        pr.ellipse(k, kx + 3, ky + 3, 6, 4, 0.0)


if __name__ == "__main__":
    rainier.main(peak="aoraki", scene_fn=scene, bank_fn=bank, WY=709.6, BY=842.0, tint_day=(0.5, 0.54, 0.6), squash=0.24)
