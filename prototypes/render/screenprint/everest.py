"""Everest from Kala Patthar as a mid-century screen print.

Plates: Y (yellow), R (red by day / violet by night), B (blue), K (key).
Usage: python everest.py <out.png> <W> <H> <noon|night>
"""
import math
import random
import sys

import sp

INKS = {
    "noon": dict(paper="#F2E8D0", Y="#F0BD48", R="#DA4A2E", B="#3381C4", K="#1D2236"),
    "night": dict(paper="#CFC6B4", Y="#F4C04A", R="#8B6BB8", B="#2C3C7E", K="#121426"),
}


def scene(pr, tod, d):
    night = tod == "night"
    rng = random.Random(9)
    L = [l["ridge"] for l in d["layers"]]
    sx, sy = d["summit"]["x"], d["summit"]["y"]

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
        pr.rect("B", 0, 0, 1600, 900, 0.66)
        pr.ellipse("B", 1220, 110, 46, val=0.0)
        pr.ellipse("Y", 1220, 110, 46, val=1.0)
        for i in range(12):
            a = i * math.pi / 6
            c, s_ = math.cos(a), math.sin(a)
            pr.poly("B", [(1220 + 58 * c - 6 * s_, 110 + 58 * s_ + 6 * c), (1220 + 80 * c, 110 + 80 * s_), (1220 + 58 * c + 6 * s_, 110 + 58 * s_ - 6 * c)], 0.0)
            pr.poly("Y", [(1220 + 58 * c - 6 * s_, 110 + 58 * s_ + 6 * c), (1220 + 80 * c, 110 + 80 * s_), (1220 + 58 * c + 6 * s_, 110 + 58 * s_ - 6 * c)], 1.0)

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
    lit = [(sx, sy)] + [(x, y) for x, y in p2 if sx < x < sx + 220 and y < sy + 190] + [(sx + 40, sy + 190)]
    pr.poly("R", lit, 0.12 if not night else 0.55)
    if tod == "dusk":  # last light on the summit pyramid: gold over the blue
        pr.poly("B", lit, 0.3)
        pr.poly("R", lit, 0.45)
        pr.poly("Y", lit, 0.55)
    # snow: broad paper facets lying on the lit face's ledges, never a cap
    for (pts_) in [[(sx + 8, sy + 40), (sx + 30, sy + 52), (sx + 14, sy + 70)],
                   [(sx + 30, sy + 100), (sx + 78, sy + 122), (sx + 40, sy + 136)],
                   [(sx + 50, sy + 150), (sx + 120, sy + 168), (sx + 60, sy + 186)]]:
        pts_ = [(x, max(y, sp.ridge_y(L[2], x) + 2)) for x, y in pts_]
        knock(pts_)
        if night:
            pr.poly("R", pts_, 1.0)
    # left (north-west) face in shadow: a key tint facet
    shadow = [(sx, sy)] + [(x, y) for x, y in p2 if sx - 150 < x < sx and y < sy + 200] + [(sx - 150, sy + 260), (sx - 20, sy + 260)]
    pr.poly("K", shadow, 0.3 if not night else 0.4)
    # summit plume streaming east (right)
    plume = [(sx + 6, sy + 4), (sx + 60, sy - 10), (sx + 170, sy - 4), (sx + 260, sy + 8), (sx + 190, sy + 18), (sx + 80, sy + 22), (sx + 16, sy + 16)]
    knock(plume)
    if night:
        pr.poly("B", plume, 0.55)
    for (ex, ey, rx, ry) in [(sx + 60, sy + 4, 40, 14), (sx + 130, sy + 2, 48, 12)]:
        for k in ("B", "R", "Y", "K"):
            pr.ellipse(k, ex, ey, rx, ry, 0.0 if not (night and k == "B") else 0.55)

    # ---- the Nuptse wall and Lho La / Changtse side (layer 3, 0.1-7.2 km): white flutes ----
    p3, b3 = layer_poly(L[3], 1.8)
    knock(b3)
    if night:
        pr.poly("R", b3, 0.75)
        pr.poly("B", b3, 0.45)
    else:
        pr.poly("B", b3, 0.14)
        if tod == "dusk":  # alpenglow on the Nuptse wall
            pr.poly("B", b3, 0.0)
            pr.poly("R", b3, 0.32)
            pr.poly("Y", b3, 0.2)
    # rock bands and flutes: blue/violet stripes falling from the ridge
    dense = sp.densify(p3, 4)
    for i in range(0, len(dense), 5):
        x, y = dense[i]
        if y > 560:
            continue
        ln = 60 + 40 * abs(math.sin(i * 0.7))
        w = 5 + 3 * abs(math.sin(i * 1.3))
        fl = [(x - w / 2, y + 4), (x + w / 2, y + 4), (x + w * 0.3 + 6, y + ln), (x - w * 0.3 + 6, y + ln)]
        pr.poly("B", fl, 0.35 if not night else 0.7)
        if tod == "dusk":
            pr.poly("R", fl, 0.5)
    # dark rock band across the wall (the Yellow Band analogue): stepped key tint
    rock = [(x, y + 110 + 14 * math.sin(x / 40.0)) for x, y in dense]
    rock = rock + [(1610, 900), (-10, 900)]
    pr.poly("B", rock, 0.85 if not night else 1.0)
    pr.poly("R", rock, 0.4 if not night else 0.9)
    pr.poly("Y", rock, 0.25 if not night else 0.0)

    # ---- the Khumbu glacier and Gorak Shep: grey rubble plain, lodges with blue/green roofs --
    gl = [(-10, 640), (400, 630), (900, 622), (1300, 630), (1610, 640), (1610, 900), (-10, 900)]
    knock(gl)
    if night:
        pr.poly("B", gl, 1.0)
        pr.poly("R", gl, 0.5)
    else:
        pr.poly("B", gl, 0.4)
        pr.poly("R", gl, 0.2)
        pr.poly("Y", gl, 0.3)
    for i in range(40):  # rubble ridges: short key-tint dashes
        x, y = rng.uniform(-10, 1600), rng.uniform(640, 690)
        pr.rect("K", x, y, x + rng.uniform(10, 30), y + 2, 0.3)
    # lodges: white walls (paper), blue/green roofs (blue, blue over yellow), lit at night
    for i, x in enumerate([980, 1030, 1075, 1130, 1180]):
        y = 660 + (i % 2) * 6
        w, h = 36, 16
        knock([(x, y - h), (x + w, y - h), (x + w, y), (x, y)])
        if night:
            pr.rect("B", x, y - h, x + w, y, 0.7)
            pr.rect("R", x, y - h, x + w, y, 0.6)
        roof = [(x - 3, y - h), (x + w + 3, y - h), (x + w - 4, y - h - 7), (x + 4, y - h - 7)]
        pr.poly("B", roof, 1.0)
        if i % 2 and not night:
            pr.poly("Y", roof, 1.0)
        for wx in (6, 16, 26):
            pr.rect("Y" if night else "K", x + wx, y - h + 5, x + wx + 5, y - h + 10, 1.0)

    # ---- Kala Patthar summit: brown rock knoll with cairn, prayer flags, chorten, yaks -----
    hill = [(-10, 720), (150, 706), (360, 700), (520, 712), (760, 734), (1000, 742), (1300, 736), (1610, 724), (1610, 900), (-10, 900)]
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
    for (x, y, w, h) in [(90, 734, 60, 30), (300, 720, 46, 22), (620, 742, 52, 22), (1160, 756, 50, 22), (1520, 740, 40, 20)]:
        bp = [(x - w, y + 8), (x - w * 0.6, y - h), (x + w * 0.2, y - h - 6), (x + w, y + 8)]
        knock(bp)
        pr.poly("B", bp, 0.55 if not night else 1.0)
        pr.poly("R", bp, 0.25 if not night else 0.6)
        pr.poly("K", [(x + w * 0.2, y - h - 6), (x + w, y + 8), (x, y + 8)], 0.45)
    # cairn on the left knoll, prayer-flag lines to a pole on the right
    cx, cb = 360, 702
    for i, (w, h) in enumerate([(22, 12), (18, 11), (15, 10), (11, 8), (7, 7)]):
        yb = cb - sum(hh for _, hh in [(22, 12), (18, 11), (15, 10), (11, 8), (7, 7)][:i])
        pr.ellipse("K", cx + (i % 2) * 3 - 1, yb - h / 2, w, h / 2, 0.85)
    pr.line("K", [(cx, cb - 48), (cx, cb - 120)], 2.2)
    px, pb = 760, 734
    pr.line("K", [(px, pb), (px, pb - 150)], 2.4)
    # flags in the five colours: blue, white(paper), red, green(blue over yellow), yellow
    colours = [{"B": 1.0}, {}, {"R": 1.0}, {"B": 1.0, "Y": 1.0}, {"Y": 1.0}]
    if night:
        colours = [{"B": 0.0, "R": 1.0}, {"B": 0.0}, {"B": 0.0, "R": 0.6}, {"B": 0.0, "K": 0.5}, {"B": 0.0, "Y": 1.0}]
    for line_i, (sag, y_off) in enumerate([(70, 0), (52, 26)]):
        a = (cx, cb - 120 + y_off)
        b = (px, pb - 150 + y_off * 1.1)
        n = 18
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
            flag = [(x - 8, y), (x + 8, y + 0.5), (x + 9, y + 18), (x - 7, y + 17)]
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, flag, cfg.get(k, 0.0))
    # chorten (stupa) with eyes: white dome, gold spire, key eyes
    stx, stb = 1300, 742
    base_pts = [(stx - 44, stb), (stx + 44, stb), (stx + 40, stb - 14), (stx - 40, stb - 14)]
    knock(base_pts)
    pr.rect("K", stx - 46, stb - 2, stx + 46, stb + 2, 0.6)
    pr.poly("B", [(stx - 30, stb - 14), (stx + 30, stb - 14), (stx + 26, stb - 24), (stx - 26, stb - 24)], 0.0)
    knock([(stx - 30, stb - 14), (stx + 30, stb - 14), (stx + 26, stb - 24), (stx - 26, stb - 24)])
    for k in ("B", "R", "Y", "K"):
        pr.ellipse(k, stx, stb - 30, 28, 20, 0.0)
        pr.rect(k, stx - 14, stb - 62, stx + 14, stb - 46, 0.0)
    if night:
        pr.ellipse("B", stx, stb - 30, 28, 20, 0.35)
        pr.rect("B", stx - 14, stb - 62, stx + 14, stb - 46, 0.35)
        pr.poly("B", base_pts, 0.35)
    pr.rect("K", stx - 14, stb - 62, stx + 14, stb - 46, 0.0)
    # eyes on the harmika
    for ex in (-7, 7):
        pr.poly("K", [(stx + ex - 5, stb - 54), (stx + ex, stb - 57), (stx + ex + 5, stb - 54), (stx + ex, stb - 52)], 1.0)
    pr.poly("K", [(stx - 1, stb - 50), (stx + 1, stb - 50), (stx + 2, stb - 47), (stx - 2, stb - 47)], 1.0)
    # gold spire: stacked rings in yellow (+red = gold)
    for i in range(6):
        w = 10 - i * 1.3
        y = stb - 64 - i * 7
        pr.rect("Y", stx - w, y - 5, stx + w, y, 1.0)
        pr.rect("R", stx - w, y - 5, stx + w, y, 0.25 if not night else 0.0)
    pr.ellipse("Y", stx, stb - 110, 4, val=1.0)
    # small flag strings from the spire to the ground
    for (ex, ey) in [(stx - 90, stb + 4), (stx + 90, stb + 4)]:
        pts = [(stx, stb - 108), ((stx + ex) / 2, (stb - 108 + ey) / 2 + 12), (ex, ey)]
        pr.line("K", pts, 0.8)
        for j in range(1, 6):
            t = j / 6
            x = stx + (ex - stx) * t
            y = (stb - 108) + (ey - stb + 108) * t + 10 * math.sin(t * math.pi)
            cfg = colours[j % 5]
            fl = [(x - 4, y), (x + 4, y), (x + 4, y + 9), (x - 4, y + 9)]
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

    yak(780, 790, 1.15, -1)
    yak(870, 796, 1.0, -1)
    yak(950, 800, 0.95, -1)
    # herder with a headlamp at night
    hx, hb = 1020, 804
    pr.ellipse("K", hx, hb - 40, 5, 6, 1.0)
    coat = [(hx - 8, hb - 34), (hx + 8, hb - 34), (hx + 9, hb - 10), (hx - 9, hb - 10)]
    knock(coat)
    pr.poly("B" if not night else "K", coat, 1.0)
    if not night:
        pr.poly("Y", coat, 1.0)  # green down jacket (blue over yellow)
    pr.rect("K", hx - 5, hb - 10, hx - 2, hb, 1.0)
    pr.rect("K", hx + 2, hb - 10, hx + 5, hb, 1.0)
    pr.line("K", [(hx - 12, hb), (hx - 10, hb - 38)], 1.2)
    if night:
        pr.ellipse("Y", hx + 4, hb - 42, 2.4, 2.4, 1.0)
        # headlamp line of trekkers on the Kala Patthar path
        for (tx, ty) in [(1120, 770), (1170, 760), (1215, 752), (1300, 746), (1345, 742)]:
            pr.ellipse("Y", tx, ty, 2.4, val=1.0)
            pr.ellipse("K", tx, ty, 2.4, val=0.0)
            pr.ellipse("B", tx, ty, 2.4, val=0.0)
    # rhododendron-free scree: a few lichen flecks (yellow) for texture by marks, not noise
    for i in range(24):
        x, y = rng.uniform(0, 1600), rng.uniform(760, 800)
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
