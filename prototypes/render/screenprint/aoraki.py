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

    # ---- the Main Divide: white snow band above blue-grey greywacke ------------------------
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
    # ponga (silver tree fern): a dark trunk and a crown of arching fronds, framing the left edge
    fx, fb, fh = 120, 870, 300
    pr.line("K", [(fx, fb), (fx + 6, fb - fh)], 9, 0.85)
    for j in range(9):
        a = math.radians(-170 + j * 20)
        ln = 150 + 30 * math.sin(j)
        pts = []
        for t in range(9):
            u = t / 8
            pts.append((fx + 6 + math.cos(a) * ln * u, fb - fh + math.sin(a) * ln * u * 0.7 + 60 * u * u))
        pr.line("B", pts, 7, 1.0)
        pr.line("Y", pts, 7, 0.6 if not night else 0.0)
        pr.line("K", pts, 7, 0.45 if not night else 0.75)
    # the jetty ("View of Views") on the right with two visitors
    jx0, jx1, jy = 1080, 1400, 852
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
    # a kererū (wood pigeon) on a flax stalk: green back, white breast
    kx, ky = 216, 700
    pr.ellipse("B", kx, ky, 11, 8, 1.0)
    pr.ellipse("Y", kx, ky, 11, 8, 0.7 if not night else 0.0)
    pr.ellipse("K", kx + 8, ky - 7, 4.5, 4.5, 0.8)
    for k in ("B", "Y", "K"):
        pr.ellipse(k, kx + 3, ky + 3, 6, 4, 0.0)


if __name__ == "__main__":
    rainier.main(peak="aoraki", scene_fn=scene, bank_fn=bank, WY=709.6, BY=842.0, tint_day=(0.5, 0.48, 0.46))
