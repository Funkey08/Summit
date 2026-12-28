"""Table Mountain from Bloubergstrand as a mid-century screen print.

Plates: Y (yellow), R (red by day / violet by night), B (blue), K (key).
Usage: python table-mountain.py <out.png> <W> <H> <noon|night|dusk>
"""
import math
import random
import sys

import sp

INKS = {
    "noon": dict(paper="#FAF7F0", Y="#F0BD48", R="#DA4A2E", B="#3381C4", K="#1D2236"),
    "night": dict(paper="#CFC6B4", Y="#F4C04A", R="#8B6BB8", B="#2C3C7E", K="#121426"),
}


def scene(pr, tod, d):
    night = tod == "night"
    dusk = tod == "dusk"
    rng = random.Random(3)
    L = [l["ridge"] for l in d["layers"]]
    WY = d["water"]["y"]  # 661: the sea horizon / city waterline

    def knock(pts, keep=()):
        for k in ("B", "R", "Y", "K"):
            if k not in keep:
                pr.poly(k, pts, 0.0)

    def layer(r, tol):
        pts = sp.stylize(sp.ridge_points(r), tol)
        return pts, [(-10, 900)] + pts + [(1610, 900)]

    # ---- sky ------------------------------------------------------------------------------
    if night:
        pr.rect("B", 0, 0, 1600, 900, 1.0)
        for i in range(150):
            x, y = rng.uniform(0, 1600), rng.uniform(8, 400)
            pr.ellipse("B", x, y, rng.choice([1.1, 1.1, 1.4, 1.9]), val=0.0)
        for (x, y) in [(960, 80), (520, 250), (1300, 200)]:
            pr.poly("B", [(x, y - 9), (x + 2, y - 2), (x + 9, y), (x + 2, y + 2), (x, y + 9), (x - 2, y + 2), (x - 9, y), (x - 2, y - 2)], 0.0)
        pr.ellipse("B", 1200, 130, 42, val=0.0)
        pr.ellipse("Y", 1200, 130, 42, val=0.45)
        pr.ellipse("Y", 1186, 120, 8, val=0.7)
    elif dusk:
        for y0, y1, inks in [(0, 170, dict(B=0.7)), (170, 320, dict(B=0.28, R=0.38)), (320, 480, dict(R=0.36, Y=0.5)), (480, 900, dict(Y=0.7, R=0.22))]:
            for k, v in inks.items():
                pr.rect(k, 0, y0, 1600, y1, v)
        pr.ellipse("B", 1300, 330, 54, val=0.0)  # low sun clear of the massif (it set behind it, unseen)
        pr.ellipse("R", 1300, 330, 54, val=0.55)
        pr.ellipse("Y", 1300, 330, 54, val=1.0)
    else:
        pr.rect("B", 0, 0, 1600, 900, 0.6)
        pr.ellipse("B", 1230, 120, 44, val=0.0)
        pr.ellipse("Y", 1230, 120, 44, val=1.0)
        for i in range(0):  # (clip-art sun rays dropped: a plain printed disc)
            a = i * math.pi / 6
            c, s_ = math.cos(a), math.sin(a)
            ray = [(1230 + 56 * c - 6 * s_, 120 + 56 * s_ + 6 * c), (1230 + 78 * c, 120 + 78 * s_), (1230 + 56 * c + 6 * s_, 120 + 56 * s_ - 6 * c)]
            pr.poly("B", ray, 0.0)
            pr.poly("Y", ray, 1.0)

    # ---- far hills (Hottentots-Holland, left) ------------------------------------------------
    p1, b1 = layer(L[1], 2.0)
    knock(b1)
    if night:
        pr.poly("B", b1, 0.75)
        pr.poly("R", b1, 0.5)
    else:
        pr.poly("B", b1, 0.38)
        pr.poly("R", b1, 0.12 if not dusk else 0.3)

    # ---- the massif: grey sandstone cliffs above dark olive fynbos slopes ---------------------
    p2, b2 = layer(L[2], 1.4)
    knock(b2)
    if night:
        pr.poly("B", b2, 1.0)
        pr.poly("R", b2, 0.7)
    elif dusk:
        pr.poly("R", b2, 0.42)
        pr.poly("Y", b2, 0.45)
        pr.poly("B", b2, 0.4)
    else:
        pr.poly("B", b2, 0.4)
        pr.poly("R", b2, 0.1)
        pr.poly("Y", b2, 0.14)

    def rid(x):
        return sp.ridge_y(L[2], x)
    # lower slopes: fynbos olive under a wavy cliff foot (stepped, not a straight ruler)
    foot = []
    for x in range(-10, 1620, 20):
        y = max(rid(x) + 30, 300 + 140 + 14 * math.sin(x / 70.0) + 7 * math.sin(x / 23.0))
        foot.append((x, y))
    slope = foot + [(1610, 900), (-10, 900)]
    if night:
        pr.poly("K", slope, 0.45)
    else:
        pr.poly("B", slope, 0.45)
        pr.poly("Y", slope, 0.55)
        pr.poly("K", slope, 0.12)
    # cliff buttresses: lit facets (a lighter blue tint) catching the north-west light, uneven
    grng = random.Random(8)
    for gx in ():
        top = rid(gx) + 22
        w = grng.uniform(16, 30)
        ln = grng.uniform(70, 120)
        fac = [(gx, top), (gx + w, top + 6), (gx + w * 0.8, top + ln), (gx - 4, top + ln * 0.85)]
        if night:
            pr.poly("R", fac, 0.45)
        else:
            pr.poly("B", fac, 0.0)
            pr.poly("B", fac, 0.26)
    # Platteklip Gorge: a shaded cleft right of centre, widening down into the slope
    pg = 905

    def foot_y(x):
        return max(rid(x) + 30, 300 + 140 + 14 * math.sin(x / 70.0) + 7 * math.sin(x / 23.0))
    pr.poly("K", [(pg - 12, rid(pg) + 36), (pg + 10, rid(pg) + 36), (pg + 9, foot_y(pg + 9) - 1), (pg - 9, foot_y(pg - 9) - 1)], 0.1 if not night else 0.12)
    # broad cliff faces turned from the light: the massif's blue plate raised one step (0.40 -> 0.52), run from
    # the cliff top to the wavy cliff foot (panels ending mid-face read as hanging boards)
    for (x0, x1) in [] if dusk else [(690, 742), (812, 846), (968, 1030)]:
        bot = [(x, foot_y(x) - 1) for x in range(int(x1 - 6), int(x0 + 8) - 1, -4)]
        face = [(x0, rid(x0) + 4), (x1, rid(x1) + 4)] + bot
        if night:
            pr.poly("R", face, 0.85)
        else:
            pr.poly("B", face, 0.52)
    # bedding bands dropped: two thin lines across the whole cliff read as ruled lines
    # the tablecloth: paper cloud lying on the plateau, spilling over the front edge
    top_line = [(626, 300), (644, 284), (676, 276), (712, 280), (752, 272), (800, 278), (846, 270), (896, 276), (944, 270),
                (992, 278), (1030, 286), (1052, 298)]
    # the spill: broad rounded lobes pouring over the front edge (depth at most a third of the width: narrow deep
    # lobes read as icicles)
    lobes = []
    lrng = random.Random(21)
    x = 1046
    while x > 640:
        w = min(lrng.uniform(45, 170), x - 632)
        dep = min(lrng.choice([4, 10, 18, 28, 40]), w * 0.34)
        for i in range(11):
            t = i / 10
            lobes.append((x - w * t, 304 + dep * math.sin(math.pi * t) ** 0.6))
        x -= w
    tc = top_line + lobes + [(632, 304)]
    knock(tc)
    if night:
        pr.poly("B", tc, 0.45)
        pr.poly("R", tc, 0.35)
    elif dusk:
        pr.poly("R", tc, 0.25)
        pr.poly("Y", tc, 0.3)
    # a soft shadow tint on the spilling lobes (stepped, no gradient)
    pr.poly("B", [(1046, 300)] + lobes + [(632, 300)], 0.16 if not night else 0.3)

    # ---- the city ribbon at the waterline: houses, CBD towers, cranes, the stadium -----------
    band = [(-10, WY - 10), (1610, WY - 10), (1610, WY + 1), (-10, WY + 1)]
    knock(band)
    if night:
        pr.poly("B", band, 1.0)
        pr.poly("R", band, 0.4)
    else:
        pr.poly("Y", band, 0.3)
        pr.poly("B", band, 0.12)
    x = -10
    while x < 1610:  # houses climbing the slopes as small paper blocks with roofs
        w = rng.uniform(5, 10)
        h = rng.uniform(4, 9) + (14 if 520 < x < 1000 else 0) * rng.random()
        knock([(x, WY - 10 - h), (x + w, WY - 10 - h), (x + w, WY - 9), (x, WY - 9)])
        if night:
            pr.rect("B", x, WY - 10 - h, x + w, WY - 9, 0.8)
            pr.rect("R", x, WY - 10 - h, x + w, WY - 9, 0.4)
            if rng.random() < 0.6:
                pr.rect("B", x + 1.5, WY - 8 - h, x + 3.5, WY - 6 - h, 0.0)
                pr.rect("R", x + 1.5, WY - 8 - h, x + 3.5, WY - 6 - h, 0.0)
                pr.rect("Y", x + 1.5, WY - 8 - h, x + 3.5, WY - 6 - h, 1.0)
        elif rng.random() < 0.35:
            pr.rect("R", x, WY - 12 - h, x + w, WY - 9 - h, 0.7)
        x += w + rng.uniform(1, 6)
    # CBD towers below the left-centre of the table
    for (tx, tw, th) in [(740, 14, 44), (758, 12, 58), (774, 16, 66), (794, 12, 50), (810, 14, 40), (830, 10, 34), (722, 10, 30)]:
        tw_ = [(tx, WY - 10 - th), (tx + tw, WY - 10 - th), (tx + tw, WY - 8), (tx, WY - 8)]
        knock(tw_)
        if night:
            pr.poly("B", tw_, 0.85)
            pr.poly("R", tw_, 0.45)
            for wy in range(int(WY - 6 - th), int(WY - 12), 6):
                if rng.random() < 0.7:
                    pr.rect("B", tx + 3, wy, tx + tw - 3, wy + 2, 0.0)
                    pr.rect("R", tx + 3, wy, tx + tw - 3, wy + 2, 0.0)
                    pr.rect("Y", tx + 3, wy, tx + tw - 3, wy + 2, 1.0)
        else:
            pr.rect("B", tx + tw * 0.6, WY - 10 - th, tx + tw, WY - 8, 0.35)
            for wy in range(int(WY - 6 - th), int(WY - 12), 6):
                pr.rect("B", tx + 2, wy, tx + tw * 0.6 - 1, wy + 1.4, 0.3)
    # harbour cranes (left): red gantries with booms up
    for cx_ in (372, 398, 424):
        pr.line("R" if not night else "K", [(cx_, WY - 8), (cx_, WY - 46)], 2.2)
        pr.line("R" if not night else "K", [(cx_ + 12, WY - 8), (cx_ + 12, WY - 46)], 2.2)
        pr.line("R" if not night else "K", [(cx_ - 4, WY - 46), (cx_ + 22, WY - 46)], 2.4)
        pr.line("R" if not night else "K", [(cx_ + 4, WY - 46), (cx_ + 8, WY - 78)], 1.8)
    # Cape Town Stadium: a white lantern bowl at Green Point (right)
    st = [(1210, WY - 9), (1300, WY - 9), (1292, WY - 30), (1218, WY - 30)]
    knock(st)
    pr.ellipse("B", 1255, WY - 30, 37, 5, 0.25 if not night else 0.6)
    if night:
        pr.poly("Y", st, 0.55)
    else:
        for i in range(8):
            xx = 1218 + i * 10
            pr.line("B", [(xx, WY - 28), (xx + 3, WY - 10)], 0.9, 0.3)

    # ---- Table Bay: stepped bands, deep blue out, turquoise in -------------------------------
    SB = 770  # beach line
    sea = [(-10, WY + 1), (1610, WY + 1), (1610, SB), (-10, SB)]
    knock(sea)
    bands = [(WY + 1, 700, dict(B=0.95, K=0.08)), (700, 735, dict(B=0.8)), (735, SB, dict(B=0.62, Y=0.45))]
    if night:
        bands = [(WY + 1, 700, dict(B=1.0, K=0.4)), (700, 735, dict(B=1.0, K=0.25, R=0.2)), (735, SB, dict(B=1.0, R=0.35))]
    elif dusk:
        bands = [(WY + 1, 700, dict(B=0.8, R=0.3)), (700, 735, dict(B=0.65, R=0.3, Y=0.2)), (735, SB, dict(B=0.5, Y=0.5, R=0.2))]
    for y0, y1, inks in bands:
        for k, v in inks.items():
            pr.rect(k, -10, y0, 1610, y1, v)
    # whitecaps: short paper dashes, sparse and uneven
    for i in range(46):
        y = rng.uniform(WY + 8, SB - 40)
        x = rng.uniform(0, 1600)
        L_ = rng.uniform(4, 10) * (1 + (y - WY) / 60)
        for k in ("B", "Y", "K", "R"):
            pr.rect(k, x, y, x + L_, y + 1.4, 0.0 if not night else 0.0)
        if night:
            pr.rect("B", x, y, x + L_, y + 1.4, 0.5)
    # ships at anchor: dark hulls with red bottoms, white bridge
    for (sx_, sy_, L_) in [(150, WY + 5, 70), (520, WY + 8, 90), (1290, WY + 6, 60)]:  # (right one moved in: the frame cut it)
        hull = [(sx_, sy_ - 6), (sx_ + L_, sy_ - 6), (sx_ + L_ - 5, sy_), (sx_ + 4, sy_)]
        pr.poly("K", hull, 0.85)
        pr.rect("R", sx_ + 4, sy_ - 1.5, sx_ + L_ - 5, sy_, 1.0 if not night else 0.0)
        br = [(sx_ + L_ - 18, sy_ - 13), (sx_ + L_ - 8, sy_ - 13), (sx_ + L_ - 8, sy_ - 6), (sx_ + L_ - 18, sy_ - 6)]
        knock(br)
        if night:
            pr.ellipse("Y", sx_ + L_ - 12, sy_ - 10, 1.6, val=1.0)
            pr.ellipse("Y", sx_ + 4, sy_ - 9, 1.4, val=1.0)
    # Union-Castle liner (poster licence): lavender hull, red funnel with black top
    lx, ly, LL = 990, 712, 220
    hull = [(lx, ly - 22), (lx + LL, ly - 26), (lx + LL - 14, ly), (lx + 10, ly)]
    knock(hull)
    if night:
        pr.poly("K", hull, 0.75)
    else:
        pr.poly("R", hull, 0.45)
        pr.poly("B", hull, 0.45)
    pr.rect("R", lx + 10, ly - 4, lx + LL - 14, ly, 1.0 if not night else 0.0)
    sup = [(lx + 40, ly - 22), (lx + 170, ly - 24), (lx + 160, ly - 40), (lx + 52, ly - 40)]
    knock(sup)
    if night:
        pr.poly("B", sup, 0.45)
    for i in range(10):
        wx = lx + 58 + i * 10
        pr.rect("Y" if night else "K", wx, ly - 34, wx + 4, ly - 30, 1.0 if night else 0.6)
        pr.rect("Y" if night else "K", lx + 20 + i * 18, ly - 16, lx + 24 + i * 18, ly - 12, 1.0 if night else 0.5)
    fun = [(lx + 96, ly - 40), (lx + 118, ly - 40), (lx + 120, ly - 66), (lx + 98, ly - 66)]
    knock(fun)
    pr.poly("R", fun, 1.0 if not night else 0.6)
    pr.poly("Y", fun, 0.25 if not night else 0.0)
    pr.poly("K", [(lx + 98, ly - 66), (lx + 120, ly - 66), (lx + 120, ly - 58), (lx + 98, ly - 58)], 1.0)
    # wake and reflection under the liner: paper dashes
    for i in range(4):
        pr.rect("B", lx + 6 + i * 50, ly + 4 + i % 2 * 3, lx + 30 + i * 50, ly + 5.5 + i % 2 * 3, 0.0)

    # ---- breakers: three stepped lines of paper foam --------------------------------------------
    for (y, amp) in [(746, 3), (756, 4), (764, 5)]:
        pts = []
        for x in range(-10, 1620, 10):
            pts.append((x, y + amp * math.sin(x / (40 + amp * 7) + y)))
        top = pts
        bot = [(x, yy + 2.6) for x, yy in pts][::-1]
        poly = top + bot
        knock(poly)
        if night:
            pr.poly("B", poly, 0.45)

    # ---- the beach: cream sand, dark wet band, black shale rocks, dunes with restios -----------
    sand = [(-10, SB), (1610, SB), (1610, 900), (-10, 900)]
    knock(sand)
    if night:
        pr.poly("B", sand, 0.85)
        pr.poly("R", sand, 0.45)
    else:
        pr.poly("Y", sand, 0.3 if not dusk else 0.45)
        pr.poly("R", sand, 0.05 if not dusk else 0.15)
    wet = [(-10, SB), (1610, SB), (1610, SB + 8), (-10, SB + 5)]
    pr.poly("B", wet, 0.4 if not night else 0.6)
    pr.poly("K", wet, 0.1)
    for (rx, ry, rw, rh) in [(240, SB + 4, 46, 14), (300, SB + 2, 24, 8), (1060, SB + 6, 40, 12)]:
        rock = [(rx - rw, ry + 4), (rx - rw * 0.5, ry - rh), (rx + rw * 0.3, ry - rh - 3), (rx + rw, ry + 4)]
        pr.poly("K", rock, 0.85)
        pr.poly("B", rock, 0.5)
        for k in ("B", "Y", "K", "R"):
            pr.rect(k, rx - rw - 8, ry + 2, rx - rw + 4, ry + 3.4, 0.0)
    # left dune with restios and a protea bush
    dune = [(-10, SB - 30), (80, SB - 40), (190, SB - 12), (260, SB + 30), (300, 900), (-10, 900)]
    knock(dune)
    if night:
        pr.poly("B", dune, 1.0)
        pr.poly("K", dune, 0.5)
    else:
        pr.poly("Y", dune, 0.55)
        pr.poly("B", dune, 0.35)
        pr.poly("R", dune, 0.12)

    def restio(x, base, h, n, seed):
        r = random.Random(seed)
        for j in range(n):
            a = -math.pi / 2 + r.uniform(-0.45, 0.45)
            ln = h * r.uniform(0.6, 1.0)
            xx = x + r.uniform(-10, 10)
            pr.line("K", [(xx, base), (xx + math.cos(a) * ln, base + math.sin(a) * ln)], 1.4, 0.8)
            pr.ellipse("R" if not night else "K", xx + math.cos(a) * ln, base + math.sin(a) * ln, 1.8, 3.2, 0.7)
    for (x, b, h, n, sd) in [(40, SB - 30, 70, 9, 1), (120, SB - 22, 56, 7, 2), (200, SB - 2, 50, 6, 3)]:
        restio(x, b, h, n, sd)
    # king protea: pink bowl of bracts with a cream centre, on a leafy stem
    for (px_, py_, s) in [(84, SB - 74, 1.3), (160, SB - 50, 1.0)]:
        pr.line("K", [(px_, py_ + 40 * s), (px_, py_)], 2.0)
        for a in range(-60, 241, 30):
            ar = math.radians(a + 180)
            pet = [(px_, py_), (px_ + math.cos(ar) * 9 * s - 3 * s, py_ + math.sin(ar) * 12 * s), (px_ + math.cos(ar) * 15 * s, py_ + math.sin(ar) * 18 * s - 4), (px_ + math.cos(ar) * 9 * s + 3 * s, py_ + math.sin(ar) * 12 * s)]
            knock(pet)
            pr.poly("R", pet, 0.55 if not night else 0.7)
        pr.ellipse("Y", px_, py_ - 6 * s, 6 * s, 5 * s, 0.5 if not night else 0.0)

    # ---- right: Ons Huisie, the whitewashed thatched fisherman's cottage ----------------------
    hx, hb = 1250, SB + 34
    wall = [(hx, hb), (hx + 120, hb), (hx + 120, hb - 34), (hx, hb - 34)]
    knock(wall)
    if night:
        pr.poly("B", wall, 0.5)
        pr.poly("R", wall, 0.3)
    else:
        pr.rect("K", hx + 84, hb - 34, hx + 120, hb, 0.12)
    roof = [(hx - 8, hb - 32), (hx + 128, hb - 32), (hx + 112, hb - 62), (hx + 8, hb - 62)]
    knock(roof)
    if night:
        pr.poly("K", roof, 0.8)
    else:
        pr.poly("Y", roof, 0.85)
        pr.poly("R", roof, 0.5)
        pr.poly("B", roof, 0.55)
        for i in range(7):
            pr.line("K", [(hx + i * 18, hb - 33), (hx + 6 + i * 18, hb - 61)], 0.8, 0.3)
    pr.rect("K", hx + 56, hb - 72, hx + 64, hb - 60, 0.8)  # chimney
    for (wx, ww) in [(hx + 14, 16), (hx + 86, 16)]:
        if night:
            for k in ("B", "R", "K"):
                pr.rect(k, wx, hb - 26, wx + ww, hb - 12, 0.0)
            pr.rect("Y", wx, hb - 26, wx + ww, hb - 12, 1.0)
        else:
            pr.rect("B", wx, hb - 26, wx + ww, hb - 12, 0.8)
            pr.rect("K", wx, hb - 26, wx + ww, hb - 12, 0.3)
    pr.rect("B" if not night else "K", hx + 50, hb - 28, hx + 70, hb, 1.0)  # blue door
    pr.rect("K", hx - 6, hb - 1, hx + 126, hb + 3, 0.45)
    # a rowing boat pulled up beside it
    bt = [(hx - 84, hb - 8), (hx - 20, hb - 8), (hx - 28, hb + 2), (hx - 76, hb + 2)]
    knock(bt)
    pr.poly("R", bt, 1.0 if not night else 0.6)
    pr.poly("K", [(hx - 84, hb - 10), (hx - 20, hb - 10), (hx - 20, hb - 8), (hx - 84, hb - 8)], 1.0)

    # ---- kitesurfers: big arc kites over the surf, lines to small riders ----------------------
    def kite(kx, ky, w, rider, inks):
        arc = []
        for i in range(13):
            t = math.pi * (0.1 + 0.8 * i / 12)
            arc.append((kx - math.cos(t) * w, ky - math.sin(t) * w * 0.42))
        inner = [(x, y + w * 0.16) for x, y in arc][::-1]
        poly = arc + inner
        knock(poly)
        for k, v in inks.items():
            pr.poly(k, poly, v)
        pr.line("K", [arc[1], rider], 0.7, 0.8)
        pr.line("K", [arc[-2], rider], 0.7, 0.8)
        rx, ry = rider
        pr.ellipse("K", rx, ry - 13, 2.6, val=1.0)
        pr.poly("K", [(rx - 3, ry - 10), (rx + 3, ry - 10), (rx + 4, ry), (rx - 3, ry)], 1.0)
        pr.poly("K", [(rx - 12, ry + 2), (rx + 12, ry), (rx + 12, ry + 2.5), (rx - 12, ry + 4)], 1.0)
    k1 = {"R": 1.0, "Y": 0.8} if not night else {"K": 0.8}
    k2 = {"Y": 1.0} if not night else {"K": 0.8}
    if not night:  # no kitesurfers after dark
        kite(470, 470, 62, (548, 758), k1)
        kite(1150, 520, 48, (1110, 752), k2)

    # ---- beach walkers with a dog (near, grounded, with shadows) ------------------------------
    for (wx, s, col) in [(600, 1.7, {"R": 1.0}), (630, 1.6, {"B": 1.0, "Y": 0.6})]:
        b = SB + 30
        pr.ellipse("K", wx, b - 40 * s, 4.5 * s, 5 * s, 1.0)
        coat = [(wx - 7 * s, b - 34 * s), (wx + 7 * s, b - 34 * s), (wx + 8 * s, b - 12 * s), (wx - 8 * s, b - 12 * s)]
        knock(coat)
        for k, v in (col if not night else {"K": 1.0}).items():
            pr.poly(k, coat, v)
        pr.rect("K", wx - 5 * s, b - 12 * s, wx - 2 * s, b, 1.0)
        pr.rect("K", wx + 2 * s, b - 12 * s, wx + 5 * s, b, 1.0)
        pr.ellipse("K", wx + 6, b + 1, 18, 2.4, 0.3)
    dx_, db = 672, SB + 30
    pr.ellipse("K", dx_, db - 12, 11, 6, 1.0)
    pr.ellipse("K", dx_ + 11, db - 18, 5, 4, 1.0)
    for lx_ in (-7, -3, 4, 8):
        pr.rect("K", dx_ + lx_, db - 8, dx_ + lx_ + 2, db, 1.0)
    pr.line("K", [(dx_ - 10, db - 14), (dx_ - 17, db - 20)], 1.6)
    # kelp gulls over the surf
    for (gx_, gy_) in [(360, 560), (392, 540), (1020, 590)]:
        pr.line("K", [(gx_ - 9, gy_ - 3), (gx_, gy_ + 1), (gx_ + 9, gy_ - 3)], 1.3)


def main():
    out, W, H, tod = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    d = sp.load("table-mountain")
    ink = dict(INKS["night" if tod == "night" else "noon"])
    paper = ink.pop("paper")
    pr = sp.Print(W, H, ink, paper, ss=3 if W <= 1600 else 2, focus_x=d["summit"]["x"])
    scene(pr, tod, d)
    sp.save(pr.render(), out)


if __name__ == "__main__":
    main()
