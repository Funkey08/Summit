"""Matterhorn from the Riffelsee as a mid-century screen print.

Plates: Y (yellow), R (red by day / violet by night), B (blue), K (key).
Usage: python matterhorn.py <out.png> <W> <H> <noon|night>
"""
import math
import random
import sys

import sp

INKS = {
    "noon": dict(paper="#FAF7F0", Y="#F0BD48", R="#DE3B30", B="#3A8CCB", K="#1D2236"),
    "night": dict(paper="#CFC6B4", Y="#F4C04A", R="#8B6BB8", B="#2C3C7E", K="#121426"),
}


def scene(pr, tod, d):
    night = tod == "night"
    rng = random.Random(3)
    L = [l["ridge"] for l in d["layers"]]
    sx, sy = d["summit"]["x"], d["summit"]["y"]
    LIP = 706.0   # far lip of the lake
    LB = 792.0    # near shore
    RF = 0.42     # mirror squash: the reflection shows the lower faces, never the whole peak

    # ---- sky ------------------------------------------------------------------
    if night:
        pr.rect("B", 0, 0, 1600, LIP, 1.0)
        for i in range(150):
            x, y = rng.uniform(0, 1600), rng.uniform(8, 470)
            pr.ellipse("B", x, y, rng.choice([1.1, 1.1, 1.4, 1.8]), val=0.0)
        for (x, y) in [(1010, 90), (360, 380), (1220, 300)]:
            pr.poly("B", [(x, y - 9), (x + 2, y - 2), (x + 9, y), (x + 2, y + 2), (x, y + 9), (x - 2, y + 2), (x - 9, y), (x - 2, y - 2)], 0.0)
        pr.ellipse("B", 1120, 225, 40, val=0.0)  # (lowered with the 1.15x zoom so it stays in the frame)
        pr.ellipse("Y", 1120, 225, 40, val=0.45)
        pr.ellipse("B", 1138, 213, 36, val=1.0)   # crescent: blue plate covers part of the disc
        pr.ellipse("Y", 1138, 213, 36, val=0.0)
    elif tod == "dawn":
        pr.rect("Y", 0, 0, 1600, LIP, 0.0)
        for y0, y1, inks in [(0, 200, dict(B=0.7)), (200, 380, dict(B=0.2, R=0.42)), (380, 540, dict(R=0.3, Y=0.35)), (540, LIP, dict(Y=0.55, R=0.2))]:
            for k, v in inks.items():
                pr.rect(k, 0, y0, 1600, y1, v)
        for (x, y) in [(980, 210), (1010, 196), (1040, 220), (1300, 260)]:
            pr.line("K", [(x - 8, y - 3), (x, y + 1), (x + 8, y - 3)], 1.6)
    else:
        pr.rect("B", 0, 0, 1600, LIP, 0.42)
        pr.ellipse("B", 1120, 215, 40, val=0.0)  # a plain printed sun disc (no clip-art rays), inside the zoomed frame
        pr.ellipse("Y", 1120, 215, 40, val=0.9)
        # alpine choughs (key plate)
        for (x, y) in [(980, 210), (1010, 196), (1040, 220), (1300, 260)]:
            pr.line("K", [(x - 8, y - 3), (x, y + 1), (x + 8, y - 3)], 1.6)

    # banner cloud streaming from the lee (right) side of the summit
    bc = [(sx + 8, sy + 22), (sx + 60, sy + 4), (sx + 150, sy + 6), (sx + 240, sy + 22), (sx + 300, sy + 30),
          (sx + 200, sy + 40), (sx + 90, sy + 46), (sx + 20, sy + 40)]

    def ridgepoly(r, tol=2.0):
        pts = sp.stylize(sp.ridge_points(r), tol)
        return pts, [(-10, 900)] + pts + [(1610, 900)]

    # ---- far range (25-60 km): pale blue tint with paper snow tops ------------------
    p0, b0 = ridgepoly(L[0], 3)
    pr.poly("B", b0, 0.62 if not night else 1.0)
    if night:
        pr.poly("R", b0, 0.5)
    # ---- 13-25 km: Breithorn / Dent d'Herens side: snowy, blue shadow --------------
    p1, b1 = ridgepoly(L[1], 2.5)
    for k in ("B", "R", "Y"):
        pr.poly(k, b1, 0.0)
    if night:
        pr.poly("R", b1, 0.75)
        pr.poly("B", b1, 0.35)
    else:
        pr.poly("B", b1, 0.18)
    # rock bands under the snow on that range
    rb = [(x, y + 34 + 10 * math.sin(x / 37.0)) for x, y in sp.densify(p1, 8)]
    band = rb + [(1610, 900), (-10, 900)]
    pr.poly("B", band, 0.75 if not night else 1.0)
    if not night:
        pr.poly("R", band, 0.2)
    else:
        pr.poly("R", band, 1.0)

    # ---- the Matterhorn (peak layer): lit east face left, shaded north face right ---
    p2, b2 = ridgepoly(L[2], 1.6)
    for k in ("B", "R", "Y"):
        pr.poly(k, b2, 0.0)
    if night:
        pr.poly("B", b2, 1.0)
        pr.poly("R", b2, 0.85)
    elif tod == "dawn":  # alpenglow on the east face: warm red+yellow over a little blue
        pr.poly("Y", b2, 0.65)
        pr.poly("R", b2, 0.6)
        pr.poly("B", b2, 0.3)
    else:
        pr.poly("Y", b2, 0.5)
        pr.poly("R", b2, 0.32)
        pr.poly("B", b2, 0.55)
    # Hörnli ridge: the edge between the faces runs from the summit down to the right
    hx = [(sx, sy), (sx + 20, sy + 40), (sx + 34, sy + 110), (sx + 60, sy + 170), (sx + 82, sy + 260), (sx + 130, 660), (sx + 220, 900)]
    rside = [p for p in p2 if p[0] > sx]
    north = hx + [(1610, 900)] + [p for p in rside[::-1]]
    if night:
        pr.poly("B", north, 1.0)
        pr.poly("K", north, 0.35)
    else:
        pr.poly("B", north, 1.0)
        pr.poly("Y", north, 0.0)
        pr.poly("R", north, 0.18)
    # snow: a few paper ledges on the east face of uneven spacing, length and slant (an even stack of six read as a
    # ladder at thumbnail size), blue-white bands on the north face
    for i, (yy, x_l, x_r, t, sl) in enumerate([(sy + 30, -14, 0, 6, 10), (sy + 92, -36, 18, 9, 16), (sy + 116, -44, -14, 5, 6),
                                               (sy + 214, -96, 66, 11, 22), (sy + 248, -110, 20, 6, 8)]):
        # ledge across the east face: thin slanted paper strip, clipped to the face by construction
        xl = sx + x_l + 6
        xr = sx + x_r + (34 + i * 10) * 0.6 - 30
        if xr <= xl + 8:
            xr = xl + 20
        pts = [(xl, yy), (xr, yy + sl), (xr - 6, yy + sl + t), (xl + 4, yy + t + 2)]
        for k in ("B", "R", "Y"):
            pr.poly(k, pts, 0.0 if not night else (1.0 if k == "R" else 0.0))
        if tod == "dawn":
            pr.poly("R", pts, 0.3)
    # north-face snow bands (shade tint over paper)
    for i, (y0, h, Lb, sl) in enumerate([(sy + 64, 12, 110, 0.42), (sy + 168, 20, 190, 0.36), (sy + 262, 14, 150, 0.48)]):
        xa = sx + 30 + i * 22
        top_e = [(x, max(y, sp.ridge_y(L[2], x) + 2)) for x, y in sp.densify([(xa, y0), (xa + Lb, y0 + Lb * sl)], 6)]
        pts = top_e + [(xa - 4, y0 + h)]
        for k in ("B", "R", "Y", "K"):
            pr.poly(k, pts, 0.0)
        pr.poly("B", pts, 0.45 if not night else 0.6)
        if night:
            pr.poly("R", pts, 1.0)
    # summit snow crest: paper along the top edge
    crest = [p for p in sp.densify(p2, 2) if p[1] < sy + 60]
    crest_lo = [(x, y + 7) for x, y in crest[::-1]]
    for k in ("B", "R", "Y", "K"):
        pr.poly(k, crest + crest_lo, 0.0)
    if night:
        pr.poly("R", crest + crest_lo, 1.0)
    elif tod == "dawn":
        pr.poly("R", crest + crest_lo, 0.3)
    # Theodul glacier shoulder at the foot (paper) with blue crevasse lines
    gl = [(470, 610), (560, 585), (660, 598), (760, 590), (860, 612), (905, 680), (930, 740), (430, 740)]
    gl = [(x, max(y, sp.ridge_y(L[2], x) + 2)) for x, y in gl]
    for k in ("B", "R", "Y", "K"):
        pr.poly(k, gl, 0.0)
    pr.poly("B", gl, 0.15 if not night else 0.7)
    if night:
        pr.poly("R", gl, 0.9)
    # (the six parallel crevasse ticks read as pasted dashes; the glacier now runs down behind the lake bank)
    # Hörnli hut on the ridge foot (key with windows)
    hux, huy = sx + 84, 588
    if night:
        pr.rect("K", hux - 5, huy - 4, hux + 5, huy, 1.0)
        pr.rect("Y", hux - 3, huy - 3, hux + 3, huy - 1.5, 1.0)
    if night:  # headlamp line climbing the Hörnli ridge
        for t in [0.18, 0.3, 0.42, 0.55, 0.68, 0.8]:
            i = t * (len(hx) - 1)
            a, b = hx[int(i)], hx[min(len(hx) - 1, int(i) + 1)]
            f = i - int(i)
            x, y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            pr.ellipse("B", x, y, 2.6, val=0.0)
            pr.ellipse("R", x, y, 2.6, val=0.0)
            pr.ellipse("Y", x, y, 2.6, val=1.0)
    # banner cloud on top of everything in the sky band
    for k in ("B", "R", "Y"):
        pr.poly(k, bc, 0.0 if not night else (0.55 if k == "B" else 0.0))
        for (ex, ey, rx, ry) in [(sx + 70, sy + 18, 44, 18), (sx + 130, sy + 14, 50, 16), (sx + 190, sy + 24, 46, 14)]:
            pr.ellipse(k, ex, ey, rx, ry, 0.0 if not night else (0.55 if k == "B" else 0.0))

    # ---- lake with the mirror (partial, broken by ripple cuts) ------------------------
    lake = [(-10, LIP), (1610, LIP), (1610, LB), (-10, LB)]
    for k in ("B", "R", "Y", "K"):
        pr.poly(k, lake, 0.0)
    pr.poly("B", lake, 0.6 if not night else 1.0)
    pr.poly("Y", lake, 0.25 if not night else 0.0)   # green-blue water
    mir = [(x, LIP + (LIP - y) * RF) for x, y in p2]
    mirpoly = [(-10, LIP)] + [(x, min(LB, max(LIP, y))) for x, y in mir] + [(1610, LIP)]
    pr.poly("B", mirpoly, 0.95)
    pr.poly("R", mirpoly, 0.3 if not night else 0.8)
    if not night:  # the lit east face mirrored warm, the north face blue
        pr.poly("Y", mirpoly, 0.45 if tod != "dawn" else 0.6)
        if tod == "dawn":
            pr.poly("R", mirpoly, 0.5)
            pr.poly("B", mirpoly, 0.45)
        else:  # noon: the mirrored east face in the rock's own overprint, a step darker
            pr.poly("Y", mirpoly, 0.5)
            pr.poly("R", mirpoly, 0.36)
            pr.poly("B", mirpoly, 0.68)
        nmir = [(x, LIP + (LIP - y) * RF) for x, y in north]
        pr.poly("Y", [(x, min(LB, max(LIP, y))) for x, y in nmir], 0.12)
        if tod in ("dawn", "noon"):
            pr.poly("B", [(x, min(LB, max(LIP, y))) for x, y in nmir], 0.95)
            pr.poly("R", [(x, min(LB, max(LIP, y))) for x, y in nmir], 0.2)
    # the summit snow crest in the mirror (cut by the near shore: a partial reflection)
    cm = [(x, LIP + (LIP - y) * RF) for x, y in crest + crest_lo]
    for k in ("B", "R", "Y"):
        pr.poly(k, cm, 0.0 if not night else (0.8 if k == "R" else 0.3))
    # mirrored summit snow: paper bands inside the mirror (only the lower faces show)
    for i in range(9):
        y = LIP + 8 + i * 9
        x0 = rng.uniform(-10, 1300)
        Lr = rng.uniform(80, 300)
        for k in ("B", "R", "Y"):
            pr.rect(k, x0, y, x0 + Lr, y + 1.8, 0.0 if not night else 0.3)
    if night:  # the chalet's light on the water: a few uneven, offset glints (an even stack read as a ladder)
        grng = random.Random(23)
        for i, dy in enumerate([10, 21, 27, 44, 58]):
            y = LIP + dy
            w = grng.uniform(5, 16) * (1 - i / 8)
            cx_ = 1150 + grng.uniform(-14, 14)
            pr.rect("B", cx_ - w, y, cx_ + w, y + 1.6, 0.0)
            pr.rect("Y", cx_ - w, y, cx_ + w, y + 1.6, 0.85)

    # ---- near ground (0.1-3.2 km): Riffelhorn left (held low for the title), Gornergrat slope right
    p3 = sp.ridge_points(L[3], 4)
    p3 = [(x, max(y, 470 + 0.25 * max(0, 300 - x))) if x < 520 else (x, y) for x, y in p3]
    # the Gornergrat slope rises on the right (stylised, carries the railway, chalet and larches)
    p3 = [(x, min(y, LIP - max(0.0, x - 960) * 0.2 - max(0.0, x - 1150) * 0.08)) if x > 960 else (x, y) for x, y in p3]
    p3 = [(x, min(y, LIP + 2)) for x, y in p3]
    p3 = sp.stylize(p3, 2.0)
    g3 = [(-10, LIP + 2)] + p3 + [(1610, LIP + 2)]
    g3 = [(-10, 900)] + [(x, y) for x, y in p3] + [(1610, 900)]
    lake_cut = [(x, y) for x, y in g3]
    # only above the lip: the ground mass on the sides
    for k in ("B", "R", "Y", "K"):
        pr.poly(k, [(x, min(y, LIP + 1)) for x, y in g3[1:-1]] + [(1610, LIP + 1), (-10, LIP + 1)], 0.0)
    side = [(x, min(y, LIP + 1)) for x, y in g3[1:-1]] + [(1610, LIP + 1), (-10, LIP + 1)]
    if night:
        pr.poly("B", side, 1.0)
        pr.poly("K", side, 0.55)
    else:
        pr.poly("Y", side, 0.85)
        pr.poly("R", side, 0.4)
        pr.poly("B", side, 0.62)
        # sunlit turf facets on the right slope
        lit = [(x, y) for x, y in p3 if x > 1180]
        if lit:
            facet = lit + [(1610, LIP + 1), (lit[0][0] + 120, LIP + 1)]
            pr.poly("B", facet, 0.0)
            pr.poly("B", facet, 0.3)
    # Gornergrat rack railway along the right slope, red two-car train, lit at night
    def gy(x):
        return min(sp.ridge_y(L[3], x), LIP - max(0.0, x - 960) * 0.2 - max(0.0, x - 1150) * 0.08)
    trk = [(1180, 700), (1250, 672), (1380, 630), (1610, 570)]
    trk = [(x, gy(x) + 14) for x, y in trk]
    pr.line("K", trk, 2.2)
    # the train runs alone, higher up the slope (further away, smaller), apart from the chalet group
    tx0 = 1240  # (moved left so the cars stay inside the 1.15x-zoomed frame)
    ty0 = trk[1][1] + (trk[2][1] - trk[1][1]) * (tx0 - trk[1][0]) / (trk[2][0] - trk[1][0])
    ang = math.atan2(trk[2][1] - trk[1][1], trk[2][0] - trk[1][0])
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(u, v):
        u, v = u * 0.78, v * 0.78
        return (tx0 + u * ca - v * sa, ty0 + u * sa + v * ca)
    for car in (0, 1):
        u0 = car * 44
        body = [rot(u0, -2), rot(u0 + 42, -2), rot(u0 + 42, -20), rot(u0, -20)]
        for k in ("B", "Y"):
            pr.poly(k, body, 0.0)
        pr.poly("R" if not night else "K", body, 1.0)
        for w in range(4):
            win = [rot(u0 + 5 + w * 9, -11), rot(u0 + 11 + w * 9, -11), rot(u0 + 11 + w * 9, -16), rot(u0 + 5 + w * 9, -16)]
            for k in ("R", "K"):
                pr.poly(k, win, 0.0)
            if night:
                pr.poly("Y", win, 1.0)
    # pantograph
    pr.line("K", [rot(20, -20), rot(28, -28), rot(36, -20)], 1.2)
    # chalet with stone plinth (Riffelberg) and two larches on the right slope
    # one cluster on the lower slope by the lake: larches, the chalet on its stone plinth, the flag
    cx = 1078
    cyb = gy(cx) + 8
    pr.rect("K", cx - 30, cyb - 12, cx + 30, cyb, 0.5)           # stone plinth (key tint)
    for k in ("B", "R", "Y", "K"):
        pr.rect(k, cx - 26, cyb - 44, cx + 26, cyb - 12, 0.0)
    if night:
        pr.rect("K", cx - 26, cyb - 44, cx + 26, cyb - 12, 0.8)
    else:
        pr.rect("R", cx - 26, cyb - 44, cx + 26, cyb - 12, 0.85)
        pr.rect("K", cx - 26, cyb - 44, cx + 26, cyb - 12, 0.55)  # dark larch timber
    pr.poly("K", [(cx - 36, cyb - 42), (cx + 36, cyb - 42), (cx, cyb - 66)], 1.0)
    for wx in (-16, -2, 12):
        for wy in (-36, -24):
            pr.rect("K", cx + wx, cyb + wy, cx + wx + 7, cyb + wy + 7, 0.0)
            pr.rect("Y" if night else "R", cx + wx, cyb + wy, cx + wx + 7, cyb + wy + 7, 1.0 if night else 0.0)
            if not night:
                pr.rect("B", cx + wx, cyb + wy, cx + wx + 7, cyb + wy + 7, 0.0)
    pr.rect("R", cx - 26, cyb - 20, cx + 26, cyb - 17, 0.0 if night else 1.0)  # geranium balcony
    # Swiss flag on a pole beside the chalet
    fx, fy = cx + 50, cyb
    pr.line("K", [(fx, fy), (fx, fy - 86)], 2.0)
    for k in ("B", "Y", "K"):
        pr.rect(k, fx + 1, fy - 86, fx + 31, fy - 56, 0.0)
    pr.rect("R", fx + 1, fy - 86, fx + 31, fy - 56, 1.0 if not night else 0.0)
    if night:
        pr.rect("K", fx + 1, fy - 86, fx + 31, fy - 56, 0.7)
    for k in ("R", "K"):
        pr.rect(k, fx + 13, fy - 80, fx + 19, fy - 62, 0.0)
        pr.rect(k, fx + 7, fy - 74, fx + 25, fy - 68, 0.0)

    def larch(x, base, h):
        # tiered golden larch: yellow + a touch of red over the green slope
        for i in range(5):
            yy = base - h * (0.2 + i * 0.17)
            w = h * (0.26 - i * 0.045)
            tri = [(x - w, yy + h * 0.12), (x + w, yy + h * 0.12), (x, yy - h * 0.12)]
            for k in ("B", "K"):
                pr.poly(k, tri, 0.0)
            pr.poly("Y", tri, 1.0)
            pr.poly("R", tri, 0.25 if not night else 0.0)
            if night:
                pr.poly("B", tri, 1.0)
                pr.poly("K", tri, 0.7)
        pr.line("K", [(x, base), (x, base - h * 0.95)], max(1.5, h * 0.03))

    larch(958, 706, 104)
    larch(1004, 706, 140)
    larch(1200, 700, 84)
    # a Valais hamlet on the left bank under the Riffelhorn: white chapel with a steeple, two dark timber
    # chalets on stone plinths, golden larches between them (the left hill was an empty brown mass)
    def chalet(x, base, w, h):
        pr.rect("K", x - w * 0.55, base - h * 0.25, x + w * 0.55, base, 0.5)  # plinth
        for k in ("B", "R", "Y", "K"):
            pr.rect(k, x - w * 0.5, base - h, x + w * 0.5, base - h * 0.25, 0.0)
        if night:
            pr.rect("K", x - w * 0.5, base - h, x + w * 0.5, base - h * 0.25, 0.8)
        else:
            pr.rect("R", x - w * 0.5, base - h, x + w * 0.5, base - h * 0.25, 0.85)
            pr.rect("K", x - w * 0.5, base - h, x + w * 0.5, base - h * 0.25, 0.55)
        pr.poly("K", [(x - w * 0.68, base - h + 2), (x + w * 0.68, base - h + 2), (x, base - h - w * 0.42)], 1.0)
        for wx in (-0.28, 0.08):
            win = (x + wx * w, base - h * 0.78, x + wx * w + w * 0.18, base - h * 0.55)
            for k in ("R", "K"):
                pr.rect(k, *win, val=0.0)
            pr.rect("Y" if night else "K", *win, val=1.0 if night else 0.0)

    chalet(205, LIP + 2, 34, 36)
    chalet(420, LIP + 2, 30, 32)
    larch(250, LIP + 2, 70)
    larch(470, LIP + 2, 58)
    larch(150, LIP + 2, 52)
    chx, chb = 330, LIP + 2  # chapel: paper walls, steeple, slate roof
    for k in ("B", "R", "Y", "K"):
        pr.rect(k, chx - 18, chb - 34, chx + 18, chb, 0.0)
        pr.rect(k, chx - 30, chb - 62, chx - 16, chb, 0.0)
    if night:
        pr.rect("B", chx - 30, chb - 62, chx + 18, chb, 0.55)
        pr.rect("R", chx - 30, chb - 62, chx + 18, chb, 0.5)
    pr.poly("K", [(chx - 22, chb - 32), (chx + 22, chb - 32), (chx + 14, chb - 48), (chx - 14, chb - 48)], 0.8)
    pr.poly("K", [(chx - 32, chb - 60), (chx - 14, chb - 60), (chx - 23, chb - 86)], 1.0)
    pr.rect("K", chx - 4, chb - 16, chx + 4, chb, 1.0)  # door
    pr.rect("Y" if night else "K", chx - 26, chb - 52, chx - 20, chb - 44, 1.0)  # belfry window
    shore = [(-10, LB - 4), (400, LB - 10), (800, LB - 2), (1200, LB - 8), (1610, LB - 14), (1610, 900), (-10, 900)]
    for k in ("B", "R", "Y", "K"):
        pr.poly(k, shore, 0.0)
    if night:
        pr.poly("B", shore, 1.0)
        pr.poly("R", shore, 0.6)
        pr.poly("K", shore, 0.25)
    else:
        pr.poly("Y", shore, 1.0)
        pr.poly("B", shore, 0.55)
        pr.poly("R", shore, 0.1)
    # Hérens cows grazing on the near shore (key, with a yellow bell)
    for (x, y, s) in [(430, LB + 14, 1.5), (492, LB + 12, 1.35)]:
        pr.ellipse("K", x, y - 12 * s, 16 * s, 8 * s)
        pr.ellipse("K", x + 16 * s, y - 16 * s, 6 * s, 5 * s)
        pr.line("K", [(x + 13 * s, y - 21 * s), (x + 10 * s, y - 25 * s)], 1.4)
        pr.line("K", [(x + 19 * s, y - 21 * s), (x + 22 * s, y - 25 * s)], 1.4)
        for lx in (-11, -5, 6, 11):
            pr.rect("K", x + lx * s - 1.5, y - 6 * s, x + lx * s + 1.5, y, 1.0)
        pr.ellipse("Y", x + 14 * s, y - 9 * s, 2.4 * s, 1.0)

    # ---- near shore: turf, boulders, cotton grass, cairn, hikers ----------------------
    # boulders: blue-grey slabs with a key shadow facet
    for (x, y, w, h) in [(205, LB + 4, 62, 24), (560, LB + 2, 50, 18), (1040, LB + 2, 60, 22)]:  # (left one moved in: the zoom cut it)
        bp = [(x - w, y + 6), (x - w * 0.6, y - h), (x + w * 0.3, y - h - 4), (x + w, y + 6)]
        for k in ("Y", "R"):
            pr.poly(k, bp, 0.0)
        pr.poly("B", bp, 0.45 if not night else 1.0)
        pr.poly("K", [(x + w * 0.3, y - h - 4), (x + w, y + 6), (x + w * 0.1, y + 6)], 0.5)
    # cairn
    cx2, cb = 640, LB + 10
    for i, (w, h) in enumerate([(16, 9), (13, 8), (10, 7), (7, 6), (4, 5)]):
        yb = cb - sum(hh for _, hh in [(16, 9), (13, 8), (10, 7), (7, 6), (4, 5)][:i])
        pr.ellipse("K", cx2 + (i % 2) * 2 - 1, yb - h / 2, w, h / 2, 0.75)
    # hikers with red jackets and a walking pole
    for (x, s) in [(820, 1.0), (850, 0.92)]:
        b = LB + 18
        pr.ellipse("K", x, b - 38 * s, 4.5 * s)
        jacket = [(x - 6 * s, b - 32 * s), (x + 6 * s, b - 32 * s), (x + 7 * s, b - 14 * s), (x - 7 * s, b - 14 * s)]
        pr.poly("B", jacket, 0.0)
        pr.poly("Y", jacket, 0.0)
        pr.poly("R" if not night else "K", jacket, 1.0)
        pr.rect("K", x - 9 * s, b - 34 * s, x - 4 * s, b - 18 * s, 1.0)   # rucksack
        pr.rect("K", x - 5 * s, b - 14 * s, x - 2 * s, b, 1.0)
        pr.rect("K", x + 2 * s, b - 14 * s, x + 5 * s, b, 1.0)
        pr.line("K", [(x + 9 * s, b - 24 * s), (x + 14 * s, b)], 1.0)
        if night:
            pr.ellipse("Y", x + 4 * s, b - 40 * s, 2.2 * s, 1.0)
    # cotton grass tufts: key stems, paper heads (all inks knocked out)
    def cotton(cx, base, n, h, seed):
        r = random.Random(seed)
        for j in range(n):
            x = cx + r.uniform(-28, 28)
            top = base - h * r.uniform(0.6, 1.0)
            pr.line("K", [(x, base), (x + r.uniform(-4, 4), top)], 1.2)
            for k in ("B", "R", "Y", "K"):
                pr.ellipse(k, x, top - 5, 5.5, 6.0, 0.0)
            if night:
                pr.ellipse("B", x, top - 5, 5.5, 6.0, 0.35)
        for j in range(n + 4):
            x = cx + r.uniform(-30, 30)
            a = -math.pi / 2 + r.uniform(-0.6, 0.6)
            Lh = h * r.uniform(0.25, 0.45)
            pr.poly("K", [(x - 1.5, base), (x + math.cos(a) * Lh, base + math.sin(a) * Lh), (x + 1.5, base)], 0.75)

    for (cx, n, h, seed) in [(260, 9, 70, 1), (340, 6, 56, 2), (720, 6, 50, 3), (960, 8, 64, 4), (1180, 9, 74, 5), (1290, 6, 58, 6)]:
        cotton(cx, LB + 20, n, h, seed)


def main():
    # the mountain is the hero: the whole print zoomed 1.15x about a point on the frame foot right of the
    # summit (the foreground grows with it, the foot stays anchored)
    MZ = 1.15
    out, W, H, tod = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    d = sp.load("matterhorn")
    ink = dict(INKS["night" if tod == "night" else "noon"])
    paper = ink.pop("paper")
    pr = sp.Print(W, H, ink, paper, ss=3 if W <= 1600 else 2, focus_x=d["summit"]["x"],
                  zoom=(MZ, d["summit"]["x"] + 60, 900.0))
    scene(pr, tod, d)
    sp.save(pr.render(), out)


if __name__ == "__main__":
    main()
