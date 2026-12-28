"""Ama Dablam from Tengboche as a mid-century screen print.

Plates: Y (yellow), R (red by day / violet by night), B (blue), K (key).
Usage: python ama-dablam.py <out.png> <W> <H> <noon|night|dusk>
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
    rng = random.Random(5)
    L = [l["ridge"] for l in d["layers"]]
    sx, sy = d["summit"]["x"], d["summit"]["y"]
    # poster licence: Ama Dablam enlarged a little about its summit (one factor, true shape)
    F, LIFT = 1.2, 20.0

    def grow(r):
        n = len(r)
        out = []
        for i in range(n):
            x = i * 1600.0 / (n - 1)
            xo = sx + (x - sx) / F
            out.append(sy + (sp.ridge_y(r, xo) - sy) * F - LIFT)
        return out
    L[2] = grow(L[2])
    sy -= LIFT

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
        for i in range(160):
            x, y = rng.uniform(0, 1600), rng.uniform(8, 420)
            pr.ellipse("B", x, y, rng.choice([1.1, 1.1, 1.4, 1.9]), val=0.0)
        for (x, y) in [(1010, 90), (560, 300), (1300, 260)]:
            pr.poly("B", [(x, y - 9), (x + 2, y - 2), (x + 9, y), (x + 2, y + 2), (x, y + 9), (x - 2, y + 2), (x - 9, y), (x - 2, y - 2)], 0.0)
        pr.ellipse("B", 1180, 120, 40, val=0.0)
        pr.ellipse("Y", 1180, 120, 40, val=0.45)
        pr.ellipse("B", 1196, 110, 36, val=1.0)
        pr.ellipse("Y", 1196, 110, 36, val=0.0)
    elif dusk:
        for y0, y1, inks in [(0, 170, dict(B=0.75)), (170, 330, dict(B=0.3, R=0.4)), (330, 500, dict(R=0.38, Y=0.5)), (500, 900, dict(Y=0.7, R=0.25))]:
            for k, v in inks.items():
                pr.rect(k, 0, y0, 1600, y1, v)
    else:
        pr.rect("B", 0, 0, 1600, 900, 0.62)
        pr.ellipse("B", 1230, 120, 44, val=0.0)
        pr.ellipse("Y", 1230, 120, 44, val=1.0)
        for i in range(0):  # (clip-art sun rays dropped: a plain printed disc)
            a = i * math.pi / 6
            c, s_ = math.cos(a), math.sin(a)
            ray = [(1230 + 56 * c - 6 * s_, 120 + 56 * s_ + 6 * c), (1230 + 78 * c, 120 + 78 * s_), (1230 + 56 * c + 6 * s_, 120 + 56 * s_ - 6 * c)]
            pr.poly("B", ray, 0.0)
            pr.poly("Y", ray, 1.0)

    # ---- far: the Lhotse-Nuptse wall on the left (14-80 km), pale and fluted ---------------
    for li, tint in ((0, 0.22), (1, 0.34)):
        p, b = layer(L[li], 2.5)
        knock(b)
        if night:
            pr.poly("B", b, 0.6 + li * 0.15)
            pr.poly("R", b, 0.5)
        elif dusk:
            pr.poly("R", b, 0.25 + li * 0.1)
            pr.poly("Y", b, 0.2)
            pr.poly("B", b, 0.12)
        else:
            pr.poly("B", b, tint)
        if li == 1:  # a few uneven flutes on the far wall
            dense = sp.densify(p, 4)
            frng = random.Random(12)
            i = 0
            while i < len(dense):
                x, y = dense[i]
                if y < 560 and frng.random() < 0.6:
                    ln = frng.uniform(25, 80)
                    w = frng.uniform(2, 5)
                    pr.poly("B", [(x - w / 2, y + 4), (x + w / 2, y + 4), (x + 5, y + ln), (x + 3, y + ln)], 0.25 if not night else 0.5)
                i += frng.choice([2, 3, 3, 5, 8])

    # ---- Ama Dablam (5-14 km): grey-blue rock, paper snow and the Dablam ice apron ---------
    p2, b2 = layer(L[2], 1.6)
    knock(b2)
    if night:
        pr.poly("B", b2, 1.0)
        pr.poly("R", b2, 0.85)
    elif dusk:
        pr.poly("B", b2, 0.55)
        pr.poly("R", b2, 0.45)
        pr.poly("Y", b2, 0.3)
    else:
        pr.poly("B", b2, 0.62)
        pr.poly("R", b2, 0.22)
        pr.poly("Y", b2, 0.12)

    def rid(x):
        return sp.ridge_y(L[2], x)

    snow_ink = {"R": 0.55} if night else ({"R": 0.3, "Y": 0.35} if dusk else {})

    def snow(pts):
        knock(pts)
        for k, v in snow_ink.items():
            pr.poly(k, pts, v)

    # summit tooth and upper face: snow hanging from the ridge
    top = [(x, rid(x) + 1) for x in range(int(sx - 150), int(sx + 150), 6)]
    low = [(sx + 150, rid(sx + 150) + 30), (sx + 120, sy + 150), (sx + 70, sy + 120), (sx + 40, sy + 175),
           (sx - 10, sy + 130), (sx - 50, sy + 160), (sx - 90, sy + 105), (sx - 150, rid(sx - 150) + 26)]
    snow(top + low)
    # the Dablam: a bulging hanging-glacier apron under the summit
    apron = [(sx - 70, sy + 140), (sx + 10, sy + 124), (sx + 80, sy + 140), (sx + 96, sy + 196), (sx + 60, sy + 226),
             (sx - 10, sy + 232), (sx - 70, sy + 212), (sx - 92, sy + 180)]
    snow(apron)
    pr.poly("B", [(sx - 70, sy + 212), (sx - 10, sy + 232), (sx + 60, sy + 226), (sx + 40, sy + 214), (sx - 20, sy + 218)], 0.35 if not night else 0.6)
    # left arm: snowy steps on the long stepped ridge, tapered facets
    for x0 in (sx - 210, sx - 300, sx - 380, sx - 470):
        y0 = rid(x0)
        w = rng.uniform(40, 70)
        snow([(x0 - w, rid(x0 - w) + 2), (x0, y0 + 1), (x0 + w * 0.7, rid(x0 + w * 0.7) + 2), (x0 + 10, y0 + rng.uniform(30, 55)), (x0 - w * 0.6, rid(x0 - w * 0.6) + 22)])
    # shaded right (south-east) face: a key tint facet; rock ribs on the lit face
    shade = [(sx, sy)] + [(x, y) for x, y in p2 if sx < x < sx + 260] + [(sx + 170, sy + 330), (sx + 70, sy + 330)]
    pr.poly("K", shade, 0.22 if not night else 0.35)
    # (rock ribs as shards on the lit face read as slashes in two tries: the lit face stays calm white snow,
    # per "over-realistic snow, dark patches, looks scary")
    for (u, v, ln, w) in []:
        if sy + v < rid(sx + u) + 8:
            continue
        shard = [(sx + u, sy + v), (sx + u + w, sy + v + 6), (sx + u - 8, sy + v + ln), (sx + u - 11, sy + v + ln - 8)]
        if night:
            pr.poly("B", shard, 0.7)
        else:
            pr.poly("B", shard, 0.5)
            pr.poly("R", shard, 0.18)
    for (u, v, ln) in []:
        if sy + v < rid(sx + u) + 12:
            continue
        pr.poly("K", [(sx + u, sy + v), (sx + u + 5, sy + v), (sx + u - 10, sy + v + ln), (sx + u - 16, sy + v + ln)], 0.3)

    # ---- the near spur across the Imja gorge (0.1-5 km): olive-brown, dark shrub dots -------
    p3, b3 = layer(L[3], 2.0)
    b3 = [(x, y) for x, y in b3]
    knock(b3)
    if night:
        pr.poly("B", b3, 1.0)
        pr.poly("R", b3, 0.6)
        pr.poly("K", b3, 0.45)
    else:
        pr.poly("Y", b3, 0.75)
        pr.poly("R", b3, 0.42 if not dusk else 0.55)
        pr.poly("B", b3, 0.7)
        # a shaded gully running down the spur (diagonal, no vertical seams)
        g0 = 1180
        gully = [(g0, sp.ridge_y(L[3], g0) + 4), (g0 + 30, sp.ridge_y(L[3], g0 + 30) + 4), (g0 - 120, 700), (g0 - 210, 700)]
        pr.poly("K", gully, 0.18)
    for i in range(34):  # juniper/rhododendron shrubs: small key clumps on the spur
        x = rng.uniform(820, 1600)
        y = sp.ridge_y(L[3], x) + rng.uniform(20, 200)
        for j in range(3):
            pr.ellipse("K", x + j * 5 - 5, y - (j % 2) * 3, rng.uniform(2.5, 4), rng.uniform(2, 3), 0.5)

    # ---- the gorge rim forest: dark firs (blue over yellow + key) ---------------------------
    rim = [(-10, 640), (200, 632), (420, 646), (700, 660), (900, 654), (1200, 646), (1610, 640), (1610, 900), (-10, 900)]
    knock(rim)
    if night:
        pr.poly("B", rim, 1.0)
        pr.poly("K", rim, 0.6)
    else:
        pr.poly("B", rim, 1.0)
        pr.poly("Y", rim, 0.85)
        pr.poly("K", rim, 0.45)

    def fir(x, base, h):
        w = h * 0.22
        for i in range(4):
            yy = base - h * (0.15 + i * 0.22)
            ww = w * (1 - i * 0.2)
            tri = [(x - ww, yy + h * 0.1), (x + ww, yy + h * 0.1), (x, yy - h * 0.22)]
            pr.poly("B", tri, 1.0)
            pr.poly("Y", tri, 0.0 if night else 0.8)
            pr.poly("K", tri, 0.65 if not night else 0.8)
        pr.line("K", [(x, base), (x, base - h * 0.9)], max(1.2, h * 0.03))
    for i in range(46):
        x = -10 + i * 36 + rng.uniform(-10, 10)
        fir(x, 660 + rng.uniform(-6, 10), rng.uniform(40, 70))

    # ---- Tengboche meadow (lifted): tawny grass, worn trail --------------------------------
    MY = 700
    meadow = [(-10, MY + 6), (300, MY - 4), (700, MY + 2), (1100, MY - 6), (1610, MY + 4), (1610, 900), (-10, 900)]
    knock(meadow)
    if night:
        pr.poly("B", meadow, 1.0)
        pr.poly("R", meadow, 0.55)
        pr.poly("K", meadow, 0.3)
    else:
        pr.poly("Y", meadow, 0.85)
        pr.poly("R", meadow, 0.3 if not dusk else 0.42)
        pr.poly("B", meadow, 0.18)
    for row in range(3):  # grass marks
        y0 = MY + 22 + row * 26
        for i in range(30):
            x = rng.uniform(-10, 1610)
            pr.poly("R", [(x, y0 + 8), (x + 3, y0), (x + 6, y0 + 8)], 0.4 if not night else 0.0)
            if night:
                pr.poly("K", [(x, y0 + 8), (x + 3, y0), (x + 6, y0 + 8)], 0.3)

    # ---- the gompa (left): whitewashed two-storey hall, maroon band, gold roof and finial ---
    gx, gb, gw, gh = 200, MY + 18, 210, 92
    hall = [(gx, gb), (gx + gw, gb), (gx + gw, gb - gh), (gx, gb - gh)]
    knock(hall)
    if night:
        pr.poly("B", hall, 0.55)
        pr.poly("R", hall, 0.4)
    pr.poly("K", [(gx + gw * 0.7, gb), (gx + gw, gb), (gx + gw, gb - gh), (gx + gw * 0.7, gb - gh)], 0.12)  # shade side
    band = [(gx - 2, gb - gh), (gx + gw + 2, gb - gh), (gx + gw + 2, gb - gh + 14), (gx - 2, gb - gh + 14)]
    knock(band)
    pr.poly("R", band, 1.0)
    pr.poly("B", band, 0.55)
    pr.poly("K", band, 0.25 if not night else 0.4)
    # windows: dark key at day, lamp yellow at night, in two rows with painted frames
    for row, wy in enumerate((gb - gh + 26, gb - gh + 56)):
        for c in range(7):
            wx = gx + 16 + c * 27
            if row == 1 and c == 3:
                continue
            if night:
                for k in ("B", "R", "K"):
                    pr.rect(k, wx, wy, wx + 12, wy + 16, 0.0)
                pr.rect("Y", wx, wy, wx + 12, wy + 16, 1.0 if (c + row) % 3 else 0.6)
            else:
                pr.rect("K", wx - 2, wy - 2, wx + 14, wy + 18, 0.35)
                pr.rect("K", wx, wy, wx + 12, wy + 16, 1.0)
    # door with red frame
    dx = gx + gw / 2
    pr.rect("R", dx - 14, gb - 34, dx + 14, gb, 1.0)
    pr.rect("K", dx - 9, gb - 30, dx + 9, gb, 1.0 if not night else 0.6)
    # golden roof (two tiers) and the ganjira finial
    for (rw, ry, rh) in [(gw * 0.66, gb - gh, 18), (gw * 0.34, gb - gh - 30, 14)]:
        roof = [(dx - rw / 2 - 10, ry), (dx + rw / 2 + 10, ry), (dx + rw / 2 - 4, ry - rh), (dx - rw / 2 + 4, ry - rh)]
        drum = [(dx - rw / 2 + 6, ry - rh), (dx + rw / 2 - 6, ry - rh), (dx + rw / 2 - 6, ry - rh - 12), (dx - rw / 2 + 6, ry - rh - 12)] if ry > gb - gh - 1 else []
        knock(roof)
        pr.poly("Y", roof, 1.0)
        pr.poly("R", roof, 0.35 if not night else 0.0)
        if night:
            pr.poly("B", roof, 0.45)
        if drum:
            knock(drum)
            pr.poly("R", drum, 1.0)
            pr.poly("B", drum, 0.5)
    fin = [(dx - 5, gb - gh - 44), (dx + 5, gb - gh - 44), (dx + 2, gb - gh - 70), (dx - 2, gb - gh - 70)]
    knock(fin)
    pr.poly("Y", fin, 1.0)
    pr.poly("R", fin, 0.3 if not night else 0.0)
    pr.ellipse("Y", dx, gb - gh - 72, 4, val=1.0)
    pr.rect("K", gx - 6, gb - 1, gx + gw + 6, gb + 3, 0.5)  # contact shadow
    # stone wall around the yard
    pr.rect("K", gx + gw + 6, gb - 14, gx + gw + 120, gb, 0.35)
    for i in range(8):
        pr.rect("K", gx + gw + 8 + i * 14, gb - 14, gx + gw + 9 + i * 14, gb, 0.6)

    # ---- prayer flags from a tall pole to the gompa roof -------------------------------------
    colours = [{"B": 1.0}, {}, {"R": 1.0}, {"B": 1.0, "Y": 1.0}, {"Y": 1.0}]
    if night:
        colours = [{"B": 0.0, "R": 1.0}, {"B": 0.0}, {"B": 0.0, "R": 0.6}, {"B": 0.0, "K": 0.5}, {"B": 0.0, "Y": 1.0}]
    px, pb = 560, MY + 22
    pr.line("K", [(px, pb), (px, pb - 190)], 2.6)

    def flagline(a, b, sag, n, fw, fh, shift=0):
        pts = []
        for j in range(n + 1):
            t = j / n
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + sag * 4 * t * (1 - t)))
        pr.line("K", pts, 1.0)
        for j in range(1, n):
            x, y = pts[j]
            cfg = colours[(j + shift) % 5]
            fl = [(x - fw / 2, y), (x + fw / 2, y + 0.5), (x + fw / 2 + 1, y + fh), (x - fw / 2 + 1, y + fh - 1)]
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, fl, cfg.get(k, 0.0))
    flagline((dx, gb - gh - 66), (px, pb - 190), 40, 9, 20, 24)
    flagline((px, pb - 190), (px + 70, pb - 2), 20, 5, 18, 22, 2)

    # ---- chorten in front of Ama Dablam (right of centre), the classic Tengboche shot --------
    cx, cb, S = 1000, MY + 40, 1.7

    def Q(u, v):
        return (cx + u * S, cb + v * S)
    plinth = [Q(-46, 0), Q(46, 0), Q(46, -14), Q(-46, -14)]
    knock(plinth)
    pr.poly("K", plinth, 0.28)
    for (w0, v0, v1) in [(38, -14, -24), (30, -24, -32)]:
        step = [Q(-w0, v0), Q(w0, v0), Q(w0 - 2, v1), Q(-w0 + 2, v1)]
        knock(step)
        pr.poly("K", [Q(w0 * 0.4, v0), Q(w0, v0), Q(w0 - 2, v1), Q(w0 * 0.4, v1)], 0.12)
    for k in ("B", "R", "Y", "K"):
        pr.ellipse(k, cx, cb - 44 * S, 26 * S, 16 * S, 0.0)
        pr.poly(k, [Q(-12, -58), Q(12, -58), Q(12, -72), Q(-12, -72)], 0.0)
    pr.ellipse("K", cx + 10 * S, cb - 40 * S, 14 * S, 12 * S, 0.1)
    if night:
        pr.ellipse("B", cx, cb - 44 * S, 26 * S, 16 * S, 0.35)
        for p_ in (plinth,):
            pr.poly("B", p_, 0.35)
    for ex in (-6, 6):
        pr.poly("K", [Q(ex - 4.5, -66), Q(ex, -69), Q(ex + 4.5, -66), Q(ex, -64)], 1.0)
    pr.poly("K", [Q(-1, -62), Q(1, -62), Q(2, -59), Q(-2, -59)], 1.0)
    for i in range(7):
        w = 9 - i * 1.0
        y = -74 - i * 7
        rp = [Q(-w, y - 5), Q(w, y - 5), Q(w, y), Q(-w, y)]
        knock(rp)
        pr.poly("Y", rp, 1.0)
        pr.poly("R", rp, 0.3 if not night else 0.0)
    pr.ellipse("Y", cx, cb - 128 * S, 4 * S, val=1.0)
    topc = Q(0, -124)
    for (ex, ey) in [Q(-110, 6), Q(110, 6)]:
        pts = [topc, ((topc[0] + ex) / 2, (topc[1] + ey) / 2 + 16), (ex, ey)]
        pr.line("K", pts, 0.9)
        for j in range(1, 7):
            t = j / 7
            x = topc[0] + (ex - topc[0]) * t
            y = topc[1] + (ey - topc[1]) * t + 16 * math.sin(t * math.pi)
            cfg = colours[j % 5]
            fl = [(x - 7, y), (x + 7, y), (x + 7, y + 15), (x - 7, y + 15)]
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, fl, cfg.get(k, 0.0))

    # ---- lodges on the meadow's far side (right): stone walls, red/green/blue roofs ---------
    for i, (x, y, w, h, roof_inks) in enumerate([(1205, MY + 8, 70, 40, {"R": 1.0}), (1283, MY + 2, 54, 32, {"B": 1.0, "Y": 1.0}),
                                                 (1345, MY + 10, 52, 36, {"B": 1.0})]):
        knock([(x, y - h), (x + w, y - h), (x + w, y), (x, y)])
        if night:
            pr.rect("B", x, y - h, x + w, y, 0.7)
            pr.rect("R", x, y - h, x + w, y, 0.6)
        else:
            pr.rect("K", x + w * 0.62, y - h, x + w, y, 0.14)
        roof = [(x - 5, y - h), (x + w + 5, y - h), (x + w - 6, y - h - h * 0.4), (x + 6, y - h - h * 0.4)]
        knock(roof)
        for k, v in roof_inks.items():
            pr.poly(k, roof, v)
        if night:
            pr.poly("K", roof, 0.5)
        for wy in (y - h + 8, y - h + 22):
            for wx in range(8, int(w) - 8, 15):
                if night:
                    for k in ("B", "R", "K"):
                        pr.rect(k, x + wx, wy, x + wx + 7, wy + 8, 0.0)
                pr.rect("Y" if night else "K", x + wx, wy, x + wx + 7, wy + 8, 1.0)
        pr.rect("K", x - 5, y - 1, x + w + 5, y + 2, 0.5)

    # ---- rhododendron in bloom at the left edge, a big fir at the right edge ------------------
    for (bx, by, r) in [(40, MY + 30, 46), (110, MY + 44, 34), (-10, MY - 10, 40)]:
        pr.ellipse("B", bx, by, r, r * 0.75, 1.0)
        pr.ellipse("Y", bx, by, r, r * 0.75, 0.0 if night else 0.85)
        pr.ellipse("K", bx, by, r, r * 0.75, 0.45 if not night else 0.75)
        for j in range(int(r / 3)):
            fx_ = bx + rng.uniform(-r * 0.8, r * 0.8)
            fy_ = by + rng.uniform(-r * 0.55, r * 0.5)
            for k in ("B", "Y", "K"):
                pr.ellipse(k, fx_, fy_, 4.5, 4, 0.0)
            pr.ellipse("R", fx_, fy_, 4.5, 4, 1.0 if not night else 0.6)
            if night:
                pr.ellipse("B", fx_, fy_, 4.5, 4, 0.6)

    # low juniper and rhododendron shrubs scattered across the meadow (it read plain below the yaks)
    srng = random.Random(61)
    for (bx, by, r) in [(360, MY + 84, 28), (585, MY + 90, 22), (1000, MY + 86, 30), (1150, MY + 92, 20)]:
        for (ex_, ey_, rx_, ry_) in [(bx, by, r, r * 0.5), (bx - r * 0.35, by - r * 0.3, r * 0.5, r * 0.35),
                                     (bx + r * 0.3, by - r * 0.25, r * 0.45, r * 0.3)]:
            pr.ellipse("B", ex_, ey_, rx_, ry_, 1.0)
            pr.ellipse("Y", ex_, ey_, rx_, ry_, 0.0 if night else 0.85)
            pr.ellipse("K", ex_, ey_, rx_, ry_, 0.45 if not night else 0.75)
        pr.rect("K", bx - r, by + r * 0.38, bx + r, by + r * 0.5, 0.3)  # contact shadow
        for j in range(int(r / 4)):
            fx_ = bx + srng.uniform(-r * 0.7, r * 0.7)
            fy_ = by + srng.uniform(-r * 0.4, r * 0.25)
            for k in ("B", "Y", "K"):
                pr.ellipse(k, fx_, fy_, 3.5, 3, 0.0)
            pr.ellipse("R", fx_, fy_, 3.5, 3, 1.0 if not night else 0.6)
            if night:
                pr.ellipse("B", fx_, fy_, 3.5, 3, 0.6)

    # ---- yaks grazing, a trekker with a red jacket ------------------------------------------
    def yak(x, base, s, face=1):
        f = face

        def P(u, v):
            return (x + u * s * f, base - v * s)
        body = [P(-26, 12), P(-24, 34), P(-6, 40), P(14, 42), P(24, 34), P(26, 16), P(16, 10), P(-18, 10)]
        pr.poly("K", body, 1.0)
        pr.poly("K", [P(24, 30), P(36, 20), P(38, 8), P(28, 10)], 1.0)  # head down, grazing
        pr.line("K", [P(30, 26), P(26, 34), P(32, 36)], 1.6)
        for lu in (-20, -12, 10, 18):
            pr.poly("K", [P(lu - 2.5, 14), P(lu + 2.5, 14), P(lu + 2, 0), P(lu - 2, 0)], 1.0)
        pr.poly("K", [P(-24, 14), P(24, 14), P(20, 8), P(-20, 8)], 1.0)
        # red tassel collar with a bell (yellow), the herders' decoration
        col = [P(22, 32), P(26, 34), P(28, 16), P(24, 14)]
        pr.poly("K", col, 0.0)
        pr.poly("R", col, 1.0 if not night else 0.0)
        pr.poly("K", col, 0.0 if not night else 0.8)
        pr.ellipse("Y", *P(26, 12), 2.6 * s, val=1.0)
    yak(660, MY + 62, 1.6, 1)
    yak(790, MY + 52, 1.3, -1)
    yak(1262, MY + 76, 1.5, -1)
    hx, hb, s = 486, MY + 64, 1.6
    pr.ellipse("K", hx, hb - 40 * s, 5 * s, 6 * s, 1.0)
    coat = [(hx - 8 * s, hb - 34 * s), (hx + 8 * s, hb - 34 * s), (hx + 9 * s, hb - 10 * s), (hx - 9 * s, hb - 10 * s)]
    knock(coat)
    pr.poly("R" if not night else "K", coat, 1.0)
    pr.rect("K", hx - 12 * s, hb - 36 * s, hx - 7 * s, hb - 16 * s, 1.0)
    pr.rect("K", hx - 5 * s, hb - 10 * s, hx - 2 * s, hb, 1.0)
    pr.rect("K", hx + 2 * s, hb - 10 * s, hx + 5 * s, hb, 1.0)
    pr.line("K", [(hx + 12 * s, hb), (hx + 10 * s, hb - 36 * s)], 1.4)
    if night:
        pr.ellipse("Y", hx + 4 * s, hb - 42 * s, 3.2, 3.2, 1.0)
    # a mani wall: a low stone wall of carved prayer stones beside the trail (pass it on the left)
    mx0, mx1, mb = 880, 1060, MY + 70
    wall = [(mx0, mb), (mx1, mb), (mx1 - 8, mb - 20), (mx0 + 8, mb - 20)]
    knock(wall)
    pr.poly("B", wall, 0.4 if not night else 0.9)
    pr.poly("R", wall, 0.12 if not night else 0.4)
    pr.poly("Y", wall, 0.2 if not night else 0.0)
    pr.poly("K", [(mx0 + 8, mb - 20), (mx1 - 8, mb - 20), (mx1 - 8, mb - 16), (mx0 + 8, mb - 16)], 0.4)
    for i in range(8):
        sx_ = mx0 + 16 + i * 20
        pr.rect("K", sx_, mb - 13, sx_ + 12, mb - 5, 0.55 if i % 2 else 0.35)
        pr.rect("B" if i % 3 else "R", sx_ + 2, mb - 11, sx_ + 10, mb - 9, 0.0)
    pr.ellipse("K", (mx0 + mx1) / 2 + 6, mb + 2, (mx1 - mx0) / 2 + 6, 3, 0.3)


def main():
    out, W, H, tod = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    d = sp.load("ama-dablam")
    ink = dict(INKS["night" if tod == "night" else "noon"])
    paper = ink.pop("paper")
    pr = sp.Print(W, H, ink, paper, ss=3 if W <= 1600 else 2, focus_x=d["summit"]["x"])
    scene(pr, tod, d)
    sp.save(pr.render(), out)


if __name__ == "__main__":
    main()
