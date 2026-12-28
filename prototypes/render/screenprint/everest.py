"""Everest from Kala Patthar as a mid-century screen print.

Plates: Y (yellow), R (red by day / violet by night), B (blue), K (key).
Usage: python everest.py <out.png> <W> <H> <noon|night>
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
    rng = random.Random(9)
    L = [l["ridge"] for l in d["layers"]]
    sx, sy = d["summit"]["x"], d["summit"]["y"]
    # poster licence: enlarge Everest + Nuptse about the summit (one factor in x and y, true
    # shape kept) and lift them a little, so the pyramid is the hero and Nuptse's top runs
    # off the right edge instead of out-topping Everest.
    F, LIFT = 1.5, 30.0

    def grow(r):
        n = len(r)
        out = []
        for i in range(n):
            x = i * 1600.0 / (n - 1)
            xo = sx + (x - sx) / F
            out.append(sy + (sp.ridge_y(r, xo) - sy) * F - LIFT)
        return out
    L[2], L[3] = grow(L[2]), grow(L[3])
    sy = sy - LIFT
    G = F  # scale for facet offsets on the pyramid

    def knock(pts, keep=()):
        for k in ("B", "R", "Y", "K"):
            if k not in keep:
                pr.poly(k, pts, 0.0)

    # ---- sky: a deeper Himalayan blue (stepped: two flat tints, no gradient) -------------
    if night:
        pr.rect("B", 0, 0, 1600, 900, 1.0)
        for i in range(170):
            x, y = rng.uniform(0, 1600), rng.uniform(8, 400)
            pr.ellipse("B", x, y, rng.choice([1.1, 1.1, 1.4, 1.9]), val=0.0)
        for (x, y) in [(980, 70), (560, 330), (1240, 150)]:
            pr.poly("B", [(x, y - 9), (x + 2, y - 2), (x + 9, y), (x + 2, y + 2), (x, y + 9), (x - 2, y + 2), (x - 9, y), (x - 2, y - 2)], 0.0)
        pr.ellipse("B", 1150, 120, 40, val=0.0)
        pr.ellipse("Y", 1150, 120, 40, val=0.45)
        pr.ellipse("B", 1166, 110, 36, val=1.0)
        pr.ellipse("Y", 1166, 110, 36, val=0.0)
    elif tod == "dusk":
        for y0, y1, inks in [(0, 170, dict(B=0.75)), (170, 330, dict(B=0.3, R=0.4)), (330, 500, dict(R=0.38, Y=0.5)), (500, 900, dict(Y=0.7, R=0.25))]:
            for k, v in inks.items():
                pr.rect(k, 0, y0, 1600, y1, v)
    else:
        # a plain printed sun disc (no clip-art rays), small and high so the pyramid stays the hero
        pr.rect("B", 0, 0, 1600, 900, 0.66)
        pr.ellipse("B", 1250, 120, 40, val=0.0)
        pr.ellipse("Y", 1250, 120, 40, val=0.9)

    def layer_poly(r, tol):
        pts = sp.stylize(sp.ridge_points(r), tol)
        return pts, [(-10, 900)] + pts + [(1610, 900)]

    # ---- far ranges (16-40 km) as pale snowy blue ---------------------------------------
    p1, b1 = layer_poly(L[1], 2.5)
    knock(b1)
    pr.poly("B", b1, 0.3 if not night else 0.7)
    if night:
        pr.poly("R", b1, 0.6)

    # ---- Everest: dark rock pyramid, snow on the lit (right/south-west) ledges, plume ------
    p2, b2 = layer_poly(L[2], 1.8)
    knock(b2)
    pr.poly("B", b2, 1.0)
    pr.poly("R", b2, 0.5 if not night else 0.9)
    if night:
        pr.poly("K", b2, 0.2)
    # lit (south-west, right) face: less red, so it prints a lighter blue
    lit = [(sx, sy)] + [(x, y) for x, y in p2 if sx < x < sx + 220 * G and y < sy + 190 * G] + [(sx + 40 * G, sy + 190 * G)]
    pr.poly("R", lit, 0.12 if not night else 0.55)
    if tod == "dusk":  # last light on the summit pyramid: gold over the blue
        pr.poly("B", lit, 0.3)
        pr.poly("R", lit, 0.45)
        pr.poly("Y", lit, 0.55)
    # identity marks: the dark summit pyramid above a slanting Yellow Band (ochre limestone),
    # both clipped to the pyramid's own skyline (columns where the band lies below the ridge)
    def yb(x):  # band top: slants down to the left (north), as seen from Kala Patthar
        return sy + 58 * G + (sx - x) * 0.30

    th = 13 * G
    xs = [sx - 170 * G + i * 3 for i in range(int(400 * G / 3))]
    top_e, bot_e = [], []
    for x in xs:
        ry = sp.ridge_y(L[2], x) + 1
        top_e.append((x, max(ry, yb(x))))
        bot_e.append((x, max(ry, yb(x) + th + 4 * math.sin(x / 17.0))))
    band = top_e + bot_e[::-1]
    cap = [(x, sp.ridge_y(L[2], x) + 1) for x in xs] + top_e[::-1]  # rock above the band
    if not night:
        pr.poly("K", cap, 0.38)
        pr.poly("B", band, 0.25)
        pr.poly("R", band, 0.18)
        pr.poly("K", band, 0.0)
        pr.poly("Y", band, 1.0)
    else:
        pr.poly("K", cap, 0.4)
        pr.poly("B", band, 0.45)
        pr.poly("R", band, 0.6)
        pr.poly("Y", band, 1.0)
    # snow: ledge bands anchored on the lit right skyline, slanting down-left into the face and tapering (free
    # triangles read as pasted stickers at night)
    for (ua, ln, wd, sl) in [(24, 48, 8, 0.62), (76, 128, 12, 0.36), (146, 78, 10, 0.5)]:
        xa = sx + ua * G
        ya = sp.ridge_y(L[2], xa)
        ln, wd = ln * G, wd * G
        pts_ = [(xa + 2, ya + 1), (xa - ln * 0.55, ya + ln * sl * 0.68), (xa - ln, ya + ln * sl),
                (xa - ln * 0.5, ya + ln * sl * 0.68 + wd), (xa + 2, ya + wd * 1.6)]
        pts_ = [(x, max(y, sp.ridge_y(L[2], x) + 2)) for x, y in pts_]
        knock(pts_)
        if night:
            pr.poly("R", pts_, 0.8)
            pr.poly("B", pts_, 0.35)
    # left (north-west) face in shadow: a key tint facet
    shadow = [(sx, sy)] + [(x, y) for x, y in p2 if sx - 150 * G < x < sx and y < sy + 200 * G] + [(sx - 150 * G, sy + 260 * G), (sx - 20 * G, sy + 260 * G)]
    pr.poly("K", shadow, 0.3 if not night else 0.4)
    # summit plume streaming east (right)
    plume = [(sx + u * G, sy + v * G) for u, v in [(6, 4), (60, -10), (170, -4), (260, 8), (190, 18), (80, 22), (16, 16)]]
    knock(plume)
    if night:
        pr.poly("B", plume, 0.55)
    for (ex, ey, rx, ry) in [(sx + 60 * G, sy + 4 * G, 40 * G, 14 * G), (sx + 130 * G, sy + 2 * G, 48 * G, 12 * G)]:
        for k in ("B", "R", "Y", "K"):
            pr.ellipse(k, ex, ey, rx, ry, 0.0 if not (night and k == "B") else 0.55)

    # ---- the Nuptse wall and Lho La / Changtse side (layer 3, 0.1-7.2 km): white flutes ----
    p3, b3 = layer_poly(L[3], 1.8)
    knock(b3)
    if night:
        pr.poly("R", b3, 0.75)
        pr.poly("B", b3, 0.45)
    else:
        pr.poly("B", b3, 0.2)
        if tod == "dusk":  # alpenglow on the Nuptse wall
            pr.poly("B", b3, 0.0)
            pr.poly("R", b3, 0.32)
            pr.poly("Y", b3, 0.2)
    # rock buttresses and flutes falling from the ridge: uneven rhythm (thin flutes in
    # bunches, a few broad buttresses, open snow gaps), never an even curtain
    dense = sp.densify(p3, 4)
    # broad flat planes in two overprinted inks (a combed curtain of flutes lost the blind pair): each
    # ridge segment that falls to the right casts one shade plane down the wall; where two planes overlap
    # the blue prints twice (a third value), and a few lit buttress planes get a pale warm tint
    coarse = sp.stylize(sp.ridge_points(L[3]), 14.0)
    prng = random.Random(47)
    for (xa, ya), (xb, yb_) in zip(coarse, coarse[1:]):
        if ya > 560 or xb - xa < 18:
            continue
        foot = 720 + prng.uniform(-10, 20)  # below the glacier's edge, so no plane ends in a ruled line
        drift = prng.uniform(20, 70)
        if yb_ > ya + 6:  # face turned away from the sun: shade plane
            pl = [(xa, ya + 2), (xb, yb_ + 2), (xb + drift * 0.4, foot), (xa + drift, foot)]
            pr.poly("B", pl, 0.34 if not night else 0.6)
            if tod == "dusk":
                pr.poly("R", pl, 0.45)
        elif yb_ < ya - 6 and prng.random() < 0.6:  # sun-side buttress: a narrower second-ink plane
            mid = xa + (xb - xa) * prng.uniform(0.35, 0.6)
            pl = [(mid, sp.ridge_y(L[3], mid) + 3), (xb, yb_ + 3), (xb + drift * 0.3, foot), (mid + drift * 0.6, foot)]
            pr.poly("B", pl, 0.18 if not night else 0.35)
            pr.poly("R", pl, 0.1 if not night else 0.3)
    # dark rock band across the wall (the Yellow Band analogue): stepped key tint
    rock = [(x, max(y + 150 + 26 * math.sin(x / 90.0) + 10 * math.sin(x / 23.0), 556 + 16 * math.sin(x / 70.0))) for x, y in dense]
    rock = rock + [(1610, 900), (-10, 900)]
    pr.poly("B", rock, 0.85 if not night else 1.0)
    pr.poly("R", rock, 0.4 if not night else 0.9)
    pr.poly("Y", rock, 0.25 if not night else 0.0)

    # ---- the Khumbu glacier and Gorak Shep: grey rubble plain, lodges with blue/green roofs --
    gl = [(-10, 622), (400, 614), (900, 608), (1300, 614), (1610, 622), (1610, 900), (-10, 900)]
    knock(gl)
    if night:
        pr.poly("B", gl, 1.0)
        pr.poly("R", gl, 0.5)
    else:
        pr.poly("B", gl, 0.4)
        pr.poly("R", gl, 0.2)
        pr.poly("Y", gl, 0.3)
    for i in range(26):  # rubble ridges: short key-tint dashes
        x, y = rng.uniform(-10, 1600), rng.uniform(624, 660)
        pr.rect("K", x, y, x + rng.uniform(10, 30), y + 2, 0.3)
    # Gorak Shep lodges, grouped on the moraine edge: stone walls (paper), blue/green roofs
    # (blue, blue over yellow), two storeys for the big lodge, lit windows at night
    for i, (x, y, w, h) in enumerate([(800, 672, 70, 34), (878, 664, 54, 28), (940, 676, 92, 40),
                                      (1042, 668, 58, 30), (1110, 678, 48, 26)]):
        knock([(x, y - h), (x + w, y - h), (x + w, y), (x, y)])
        if night:
            pr.rect("B", x, y - h, x + w, y, 0.7)
            pr.rect("R", x, y - h, x + w, y, 0.6)
        else:
            pr.rect("K", x + w * 0.62, y - h, x + w, y, 0.14)  # shade side
        rh = h * 0.45
        roof = [(x - 4, y - h), (x + w + 4, y - h), (x + w - 6, y - h - rh), (x + 6, y - h - rh)]
        pr.poly("B", roof, 1.0)
        if i % 2 and not night:
            pr.poly("Y", roof, 1.0)
        if night:  # roofs catch the moon: a lighter violet-grey plane so they part from the dark ground
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, roof, 0.0)
            pr.poly("B", roof, 0.55)
            pr.poly("R", roof, 0.6)
        rows = [y - h + 7] if h < 34 else [y - h + 7, y - h + 22]
        for wy in rows:
            for wx in range(7, int(w) - 8, 14):
                if night:
                    for k in ("B", "R", "K"):
                        pr.rect(k, x + wx, wy, x + wx + 6, wy + 7, 0.0)
                pr.rect("Y" if night else "K", x + wx, wy, x + wx + 6, wy + 7, 1.0)
        pr.rect("K", x - 4, y - 1, x + w + 4, y + 2, 0.5)  # contact shadow

    # ---- Kala Patthar summit: brown rock knoll with cairn, prayer flags, chorten, yaks -----
    hill = [(-10, 694), (150, 680), (360, 672), (520, 684), (760, 702), (1000, 708), (1300, 704), (1610, 694), (1610, 900), (-10, 900)]
    knock(hill)
    if night:
        pr.poly("B", hill, 1.0)
        pr.poly("R", hill, 0.6)
        pr.poly("K", hill, 0.35)
    else:
        pr.poly("Y", hill, 0.8)
        pr.poly("R", hill, 0.42)
        pr.poly("B", hill, 0.5)
    # boulders with a lit face (red+yellow) and a key shadow
    for (x, y, w, h) in [(90, 712, 70, 34), (560, 716, 52, 24), (1160, 730, 56, 24), (1520, 716, 46, 22)]:
        bp = [(x - w, y + 8), (x - w * 0.6, y - h), (x + w * 0.2, y - h - 6), (x + w, y + 8)]
        knock(bp)
        pr.poly("B", bp, 0.55 if not night else 1.0)
        pr.poly("R", bp, 0.25 if not night else 0.6)
        pr.poly("K", [(x + w * 0.2, y - h - 6), (x + w, y + 8), (x, y + 8)], 0.45)
    # cairn on the left knoll, prayer-flag lines to a pole on the right
    cx, cb = 330, 676
    stones = [(34, 18), (28, 16), (23, 15), (17, 12), (11, 10)]
    for i, (w, h) in enumerate(stones):
        yb = cb - sum(hh for _, hh in stones[:i])
        pr.ellipse("K", cx + (i % 2) * 4 - 2, yb - h / 2, w, h / 2, 0.85)
    pr.line("K", [(cx, cb - 70), (cx, cb - 170)], 2.6)
    px, pb = 640, 700
    pr.line("K", [(px, pb), (px, pb - 170)], 2.6)
    # flags in the five colours: blue, white(paper), red, green(blue over yellow), yellow
    colours = [{"B": 1.0}, {}, {"R": 1.0}, {"B": 1.0, "Y": 1.0}, {"Y": 1.0}]
    if night:
        colours = [{"B": 0.0, "R": 1.0}, {"B": 0.0}, {"B": 0.0, "R": 0.6}, {"B": 0.0, "K": 0.5}, {"B": 0.0, "Y": 1.0}]
    for line_i, (sag, y_off) in enumerate([(60, 0), (44, 34)]):
        a = (cx, cb - 170 + y_off)
        b = (px, pb - 170 + y_off * 1.1)
        n = 11
        pts = []
        for j in range(n + 1):
            t = j / n
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t + sag * 4 * t * (1 - t)
            pts.append((x, y))
        pr.line("K", pts, 1.0)
        for j in range(1, n):
            x, y = pts[j]
            cfg = colours[(j + line_i * 2) % 5]
            flag = [(x - 11, y), (x + 11, y + 0.5), (x + 12, y + 25), (x - 10, y + 24)]
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, flag, cfg.get(k, 0.0))
    # chorten (stupa) with eyes: white dome, gold spire, key eyes (drawn at scale S)
    stx, stb, S = 1262, 712, 1.5

    def Q(u, v):
        return (stx + u * S, stb + v * S)
    base_pts = [Q(-44, 0), Q(44, 0), Q(40, -14), Q(-40, -14)]
    knock(base_pts)
    pr.poly("K", [Q(-48, -2), Q(48, -2), Q(52, 3), Q(-52, 3)], 0.6)
    step2 = [Q(-30, -14), Q(30, -14), Q(26, -24), Q(-26, -24)]
    knock(step2)
    pr.poly("K", [Q(14, -14), Q(30, -14), Q(26, -24), Q(12, -24)], 0.12)
    for k in ("B", "R", "Y", "K"):
        pr.ellipse(k, stx, stb - 30 * S, 28 * S, 20 * S, 0.0)
        pr.poly(k, [Q(-14, -62), Q(14, -62), Q(14, -46), Q(-14, -46)], 0.0)
    pr.poly("K", [Q(8, -46), Q(28, -30), Q(26, -22), Q(12, -14)], 0.0)
    if night:
        pr.ellipse("B", stx, stb - 30 * S, 28 * S, 20 * S, 0.35)
        pr.poly("B", [Q(-14, -62), Q(14, -62), Q(14, -46), Q(-14, -46)], 0.35)
        pr.poly("B", base_pts, 0.35)
    # eyes on the harmika
    for ex in (-7, 7):
        pr.poly("K", [Q(ex - 5, -54), Q(ex, -57), Q(ex + 5, -54), Q(ex, -52)], 1.0)
    pr.poly("K", [Q(-1, -50), Q(1, -50), Q(2, -47), Q(-2, -47)], 1.0)
    # gold spire: stacked rings in yellow (+red = gold)
    for i in range(6):
        w = 10 - i * 1.3
        y = -64 - i * 7
        rp = [Q(-w, y - 5), Q(w, y - 5), Q(w, y), Q(-w, y)]
        pr.poly("Y", rp, 1.0)
        pr.poly("R", rp, 0.25 if not night else 0.0)
    pr.ellipse("Y", stx, stb - 110 * S, 4 * S, val=1.0)
    # small flag strings from the spire to the ground
    top = Q(0, -108)
    for (ex, ey) in [Q(-90, 4), Q(90, 4)]:
        pts = [top, ((top[0] + ex) / 2, (top[1] + ey) / 2 + 14), (ex, ey)]
        pr.line("K", pts, 0.9)
        for j in range(1, 6):
            t = j / 6
            x = top[0] + (ex - top[0]) * t
            y = top[1] + (ey - top[1]) * t + 14 * math.sin(t * math.pi)
            cfg = colours[j % 5]
            fl = [(x - 6, y), (x + 6, y), (x + 6, y + 13), (x - 6, y + 13)]
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, fl, cfg.get(k, 0.0))

    # yaks on the trail: key bodies, red saddle blankets, a herder
    def yak(x, base, s, face=1):
        f = face

        def P(u, v):
            return (x + u * s * f, base - v * s)
        body = [P(-26, 12), P(-24, 34), P(-6, 40), P(14, 42), P(24, 34), P(26, 16), P(16, 10), P(-18, 10)]
        pr.poly("K", body, 1.0)
        pr.poly("K", [P(24, 34), P(36, 30), P(38, 20), P(28, 16)], 1.0)  # head
        pr.line("K", [P(30, 32), P(26, 40), P(32, 42)], 1.6)  # horn
        for lu in (-20, -12, 10, 18):
            pr.poly("K", [P(lu - 2.5, 14), P(lu + 2.5, 14), P(lu + 2, 0), P(lu - 2, 0)], 1.0)
        fringe = [P(-24, 14), P(24, 14), P(20, 8), P(-20, 8)]
        pr.poly("K", fringe, 1.0)
        blanket = [P(-10, 38), P(8, 41), P(10, 24), P(-12, 22)]
        knock(blanket)
        pr.poly("R" if not night else "K", blanket, 1.0)
        pr.poly("Y", [P(-10, 38), P(8, 41), P(8, 37), P(-10, 34)], 1.0 if not night else 0.0)
        pr.poly("K", blanket, 0.0 if not night else 0.6)

    yak(790, 766, 1.7, -1)
    yak(930, 772, 1.5, -1)
    yak(1050, 770, 1.35, -1)
    # herder with a headlamp at night (drawn at scale 1.6 about his feet)
    hx, hb, s = 1150, 776, 1.6

    def H(u, v):
        return (hx + u * s, hb + v * s)
    pr.ellipse("K", hx, hb - 40 * s, 5 * s, 6 * s, 1.0)
    coat = [H(-8, -34), H(8, -34), H(9, -10), H(-9, -10)]
    knock(coat)
    pr.poly("B" if not night else "K", coat, 1.0)
    if not night:
        pr.poly("Y", coat, 1.0)  # green down jacket (blue over yellow)
    pr.poly("K", [H(-5, -10), H(-2, -10), H(-2, 0), H(-5, 0)], 1.0)
    pr.poly("K", [H(2, -10), H(5, -10), H(5, 0), H(2, 0)], 1.0)
    pr.line("K", [H(-12, 0), H(-10, -38)], 1.6)
    if night:
        pr.ellipse("Y", hx + 4 * s, hb - 42 * s, 3.2, 3.2, 1.0)
        # headlamp line of trekkers on the Kala Patthar path
        for (tx, ty) in [(1330, 716), (1352, 711), (1374, 706), (1394, 701)]:
            pr.ellipse("Y", tx, ty, 2.4, val=1.0)
            pr.ellipse("K", tx, ty, 2.4, val=0.0)
            pr.ellipse("B", tx, ty, 2.4, val=0.0)
    # trekkers in bright down jackets with packs, climbing toward the cairn (left), and mani stones
    for (tx_, tb_, s_, jk) in [(420, 742, 1.45, {"R": 1.0}), (468, 736, 1.35, {"B": 1.0}), (505, 732, 1.25, {"Y": 1.0, "R": 0.5})]:
        def T(u, v):
            return (tx_ + u * s_, tb_ + v * s_)
        pr.ellipse("K", tx_, tb_ - 38 * s_, 4.5 * s_, 5 * s_, 1.0)
        jacket = [T(-8, -32), T(7, -32), T(8, -12), T(-8, -12)]
        knock(jacket)
        for k, v in (jk.items() if not night else {"K": 0.92}.items()):
            pr.poly(k, jacket, v)
        pr.poly("K", [T(-15, -32), T(-7, -32), T(-7, -16), T(-15, -18)], 1.0)  # pack (they walk left)
        pr.poly("K", [T(-5, -12), T(-1, -12), T(-3, 0), T(-7, 0)], 1.0)
        pr.poly("K", [T(1, -12), T(5, -12), T(7, 0), T(3, 0)], 1.0)
        pr.line("K", [T(-11, 0), T(-12, -26)], 1.2)
        if night:
            pr.ellipse("Y", tx_ - 4 * s_, tb_ - 40 * s_, 2.6, 2.6, 1.0)
    for (mx_, mb_) in [(205, 728), (232, 730), (258, 727)]:  # mani stones: flat slabs with carved paper lines
        slab = [(mx_ - 13, mb_), (mx_ - 11, mb_ - 16), (mx_ + 12, mb_ - 18), (mx_ + 14, mb_)]
        knock(slab)
        pr.poly("B", slab, 0.55 if not night else 1.0)
        pr.poly("R", slab, 0.25 if not night else 0.6)
        pr.poly("K", slab, 0.25)
        for j in range(2):
            pr.rect("K", mx_ - 7, mb_ - 12 + j * 5, mx_ + 8, mb_ - 11 + j * 5, 0.0)
            pr.rect("B", mx_ - 7, mb_ - 12 + j * 5, mx_ + 8, mb_ - 11 + j * 5, 0.0)
    # trekkers' camp on the moraine flat (left): dome tents in orange and yellow with key doors and guy lines
    for (tx_, tb_, w_, col) in [(90, 784, 44, {"R": 0.8, "Y": 1.0}), (190, 790, 50, {"Y": 1.0}), (290, 782, 40, {"R": 1.0, "Y": 0.6})]:
        dome = [(tx_ - w_, tb_)] + [(tx_ + w_ * math.cos(math.pi * (1 - t / 12)), tb_ - w_ * 0.85 * math.sin(math.pi * t / 12)) for t in range(13)]
        knock(dome)
        for k, v in (col.items() if not night else {"R": 0.5, "Y": 0.9}.items()):
            pr.poly(k, dome, v)
        pr.poly("K", [(tx_ - w_ * 0.2, tb_), (tx_, tb_ - w_ * 0.55), (tx_ + w_ * 0.2, tb_)], 0.85)  # door
        pr.line("K", [(tx_ - w_ * 0.7, tb_ - w_ * 0.55), (tx_ - w_ * 1.25, tb_)], 0.8)
        pr.line("K", [(tx_ + w_ * 0.7, tb_ - w_ * 0.55), (tx_ + w_ * 1.25, tb_)], 0.8)
        pr.rect("K", tx_ - w_ - 2, tb_ - 1, tx_ + w_ + 2, tb_ + 2, 0.4)  # contact shadow
    # rhododendron-free scree: a few lichen flecks (yellow) for texture by marks, not noise
    for i in range(24):
        x, y = rng.uniform(0, 1600), rng.uniform(706, 760)
        pr.ellipse("Y", x, y, rng.uniform(2, 4), 1.5, 1.0 if not night else 0.0)


def main():
    out, W, H, tod = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    d = sp.load("everest")
    ink = dict(INKS["night" if tod == "night" else "noon"])
    paper = ink.pop("paper")
    pr = sp.Print(W, H, ink, paper, ss=3 if W <= 1600 else 2, focus_x=d["summit"]["x"])
    scene(pr, tod, d)
    sp.save(pr.render(), out)


if __name__ == "__main__":
    main()
