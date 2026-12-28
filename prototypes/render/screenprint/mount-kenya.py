"""Mount Kenya from the upper Mackinder Valley as a mid-century screen print.

Plates: Y (yellow), R (red by day / violet by night), B (blue), K (key).
Usage: python mount-kenya.py <out.png> <W> <H> <noon|night|dusk>
"""
import math
import random
import sys

import sp
from kenya_massif import massif
INKS = {
    "noon": dict(paper="#FAF7F0", Y="#F0BD48", R="#DA4A2E", B="#3381C4", K="#1D2236"),
    "night": dict(paper="#CFC6B4", Y="#F4C04A", R="#8B6BB8", B="#2C3C7E", K="#121426"),
}


def scene(pr, tod, d):
    night = tod == "night"
    dusk = tod == "dusk"
    rng = random.Random(11)
    L = [l["ridge"] for l in d["layers"]]
    sx, sy = d["summit"]["x"], d["summit"]["y"]
    # poster licence: the towers enlarged about the summit and the near valley walls lowered toward the
    # floor (one factor each), so the peak rises clear above the moorland as the hero
    F = 1.35
    n = len(L[2])
    L[2] = [sy + (sp.ridge_y(d["layers"][2]["ridge"], sx + (i * 1600.0 / (n - 1) - sx) / F) - sy) * F for i in range(n)]
    L[3] = [640 - (640 - y) * 0.42 for y in L[3]]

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
        for (x, y) in [(980, 70), (520, 230)]:
            pr.poly("B", [(x, y - 9), (x + 2, y - 2), (x + 9, y), (x + 2, y + 2), (x, y + 9), (x - 2, y + 2), (x - 9, y), (x - 2, y - 2)], 0.0)
        pr.ellipse("B", 1020, 150, 34, val=0.0)
        pr.ellipse("Y", 1020, 150, 34, val=0.45)
    elif dusk:
        for y0, y1, inks in [(0, 160, dict(B=0.7)), (160, 300, dict(B=0.3, R=0.36)), (300, 440, dict(R=0.34, Y=0.48)), (440, 900, dict(Y=0.66, R=0.24))]:
            for k, v in inks.items():
                pr.rect(k, 0, y0, 1600, y1, v)
    else:
        pr.rect("B", 0, 0, 1600, 900, 0.62)
        # afternoon mist puffs rising in the valley head (paper)
        for (cx, cy, w) in [(980, 120, 90)]:
            pr.ellipse("B", 1060, 110, 38, val=0.0)
            pr.ellipse("Y", 1060, 110, 38, val=1.0)

    # ---- far ridge --------------------------------------------------------------------------
    p1, b1 = layer(L[1], 2.0)
    knock(b1)
    pr.poly("B", b1, 0.4 if not night else 0.8)
    pr.poly("R", b1, 0.1 if not night else 0.45)

    # ---- the peaks: hand-traced Batian/Nelion block from ref-1/ref-3 (see massif) ----------
    massif(pr, tod, sx, knock)

    # ---- the valley walls: olive-brown tussock moorland with dark rock bands ---------------
    p3, b3 = layer(L[3], 2.0)
    b3 = [(x, y + 30) for x, y in b3]
    knock(b3)
    if night:
        pr.poly("B", b3, 1.0)
        pr.poly("R", b3, 0.5)
        pr.poly("K", b3, 0.35)
    else:
        pr.poly("Y", b3, 0.75)
        pr.poly("R", b3, 0.38 if not dusk else 0.5)
        pr.poly("B", b3, 0.6)
    for (x0, x1, yo) in []:  # (rock bands dropped: they read as roads/scribbles)
        band = [(x, sp.ridge_y(L[3], x) + 30 + yo + 8 * math.sin(x / 40.0)) for x in range(int(x0), int(x1), 20)]
        band = band + [(x, y + 10) for x, y in band[::-1]]
        pr.poly("K", band, 0.3 if not night else 0.4)

    # ---- the valley floor: tussock, a winding stream ------------------------------------------
    FY = 640
    floor = [(-10, FY + 10), (400, FY), (800, FY - 6), (1200, FY + 4), (1610, FY + 12), (1610, 900), (-10, 900)]
    knock(floor)
    if night:
        pr.poly("B", floor, 1.0)
        pr.poly("R", floor, 0.5)
        pr.poly("K", floor, 0.3)
    else:
        pr.poly("Y", floor, 0.85)
        pr.poly("R", floor, 0.3 if not dusk else 0.42)
        pr.poly("B", floor, 0.38)
    # stream: a paper-blue ribbon winding toward the viewer, ending before the foot
    sl, sr = [], []
    for i in range(30):
        t = i / 29
        y = FY + 2 + t * 150
        x = 700 + 90 * math.sin(t * 5.0) - 60 * t
        w = 3 + 16 * t
        sl.append((x - w, y))
        sr.append((x + w, y))
    stream = sl + sr[::-1]
    knock(stream)
    pr.poly("B", stream, 0.45 if not night else 0.7)
    ex, ey = sl[-1][0] + (sr[-1][0] - sl[-1][0]) / 2, sl[-1][1]  # the stream ends in a small rounded pool, not a cut
    pool = [(ex + 40 * math.cos(a / 16 * math.pi * 2), ey + 2 + 10 * math.sin(a / 16 * math.pi * 2)) for a in range(16)]
    knock(pool)
    pr.poly("B", pool, 0.45 if not night else 0.7)
    for i in range(40):  # tussock marks
        x, y = rng.uniform(-10, 1610), rng.uniform(FY + 14, 790)
        pr.poly("R", [(x, y + 7), (x + 3, y), (x + 6, y + 7)], 0.45 if not night else 0.0)
        if night:
            pr.poly("K", [(x, y + 7), (x + 3, y), (x + 6, y + 7)], 0.3)

    # ---- Shipton's Camp: stone hut with a green tin roof, climbers' tents ----------------------
    hx, hb = 900, FY + 14
    hut = [(hx, hb), (hx + 90, hb), (hx + 90, hb - 28), (hx, hb - 28)]
    knock(hut)
    pr.poly("B", hut, 0.3 if not night else 0.7)
    pr.poly("Y", hut, 0.2 if not night else 0.0)
    roof = [(hx - 6, hb - 28), (hx + 96, hb - 28), (hx + 84, hb - 44), (hx + 6, hb - 44)]
    knock(roof)
    pr.poly("B", roof, 1.0)
    pr.poly("Y", roof, 0.9 if not night else 0.0)
    for wx in (hx + 12, hx + 40, hx + 68):
        for k in ("B", "Y"):
            pr.rect(k, wx, hb - 22, wx + 10, hb - 12, 0.0)
        pr.rect("Y" if night else "K", wx, hb - 22, wx + 10, hb - 12, 1.0 if night else 0.8)
    for (tx, inks) in [(1010, {"Y": 1.0}), (1050, {"R": 1.0}), (1085, {"B": 1.0, "Y": 1.0}), (1120, {"R": 1.0, "Y": 1.0})]:
        tent = [(tx - 16, hb + 2), (tx + 16, hb + 2), (tx, hb - 18)]
        knock(tent)
        for k, v in (inks if not night else {"Y": 0.8, "R": 0.4}).items():
            pr.poly(k, tent, v)
        pr.poly("K", [(tx, hb - 18), (tx + 16, hb + 2), (tx + 4, hb + 2)], 0.25)

    # ---- giant groundsels and lobelias (the Afro-alpine signature), big in the foreground -----
    def groundsel(x, base, h, s=1.0):
        # Dendrosenecio: a fat shaggy brown column (dead-leaf skirt) splitting into 2-3 upright stems, each
        # topped by a domed cabbage rosette about twice the stem width with pointed leaves
        cw = 9 * s
        shag = {"R": 0.55, "Y": 0.6, "K": 0.45} if not night else {"B": 1.0, "R": 0.6, "K": 0.35}
        rose = {"B": 0.75, "Y": 0.8, "K": 0.08} if not night else {"B": 0.9, "R": 0.15, "Y": 0.35}
        rose_d = {"B": 0.9, "Y": 0.75, "K": 0.3} if not night else {"B": 1.0, "R": 0.3, "K": 0.25}
        trunk = [(x - cw * 1.2, base), (x + cw * 1.2, base), (x + cw, base - h * 0.45), (x - cw, base - h * 0.45)]
        for k, v in shag.items():
            pr.poly(k, trunk, v)
        stems = [(-1.0, 0.92), (1.1, 1.0)] if h < 140 else [(-1.5, 0.86), (0.2, 1.0), (1.7, 0.8)]
        for (dx, dy) in stems:
            sx_ = x + dx * cw * 1.3
            top = base - dy * h
            st = [(x + dx * cw * 0.4 - cw * 0.7, base - h * 0.42), (x + dx * cw * 0.4 + cw * 0.7, base - h * 0.42),
                  (sx_ + cw * 0.75, top + cw), (sx_ - cw * 0.75, top + cw)]
            for k, v in shag.items():
                pr.poly(k, st, v)
            for j in range(3):  # shaggy skirt marks
                yy = base - h * 0.5 - j * (h * dy - h * 0.5) / 3.0
                pr.line("K", [(sx_ - cw * 0.6, yy), (sx_ + cw * 0.5, yy + 5 * s)], 1.6 * s, 0.3)
            r = cw * 2.1
            ccy = top + cw * 0.6
            for k in ("B", "R", "Y", "K"):
                pr.ellipse(k, sx_, ccy, r, r * 0.62, 0.0)
            for k, v in rose_d.items():
                pr.ellipse(k, sx_, ccy, r, r * 0.62, v)
            leaves = []
            for i in range(11):
                a = math.pi * (0.08 + 0.84 * i / 10.0)
                ln = r * (1.12 if i % 2 else 0.92)
                leaves.append((sx_ - ln * math.cos(a), ccy - ln * 0.82 * math.sin(a)))
            dome = [(sx_ - r, ccy)] + leaves + [(sx_ + r, ccy)]
            for k, v in rose_d.items():
                pr.poly(k, dome, v)
            for k, v in rose.items():
                pr.ellipse(k, sx_, ccy - r * 0.18, r * 0.6, r * 0.42, v)
                pr.poly(k, [(sx_ - r * 0.25, ccy - r * 0.3), (sx_, ccy - r * 0.86), (sx_ + r * 0.25, ccy - r * 0.3)], v)

    def lobelia(x, base, h, s=1.0):
        # Lobelia telekii: a woolly silver-green column (hairy bracts), fat in the middle, on a star rosette
        w = 9 * s
        col = [(x - w * 0.8, base - 4), (x - w, base - h * 0.45), (x - w * 0.75, base - h * 0.85), (x, base - h),
               (x + w * 0.75, base - h * 0.85), (x + w, base - h * 0.45), (x + w * 0.8, base - 4)]
        for k in ("B", "R", "Y", "K"):
            pr.poly(k, col, 0.0)
        for k, v in ({"B": 0.42, "Y": 0.4, "K": 0.08} if not night else {"B": 0.85, "R": 0.3, "Y": 0.2}).items():
            pr.poly(k, col, v)
        for j in range(int(h / 8)):  # bract tufts: short slanted dashes alternating sides
            y = base - 10 - j * 8
            sd = -1 if j % 2 else 1
            pr.line("K", [(x + sd * w * 0.1, y), (x + sd * w * 0.7, y - 4)], 1.4, 0.28 if not night else 0.4)
        for i in range(9):  # the leaf rosette at the foot
            a = math.pi * (0.05 + 0.9 * i / 8.0)
            ln = w * (2.4 if i % 2 else 1.7)
            leaf = [(x - 3 * s, base), (x - math.cos(a) * ln, base - math.sin(a) * ln * 0.55), (x + 3 * s, base)]
            for k, v in ({"B": 0.8, "Y": 0.6, "K": 0.2} if not night else {"B": 1.0, "K": 0.5}).items():
                pr.poly(k, leaf, v)
    # a grove of smaller groundsels across the valley floor (depth band between camp and foreground)
    grng = random.Random(31)
    for i in range(16):
        gx = grng.uniform(380, 1500)
        if 860 < gx < 1150:
            continue
        gb = FY + grng.uniform(18, 50)
        groundsel(gx, gb, grng.uniform(34, 56), grng.uniform(0.32, 0.42))
    groundsel(170, 790, 210, 1.4)
    groundsel(330, 760, 150, 1.0)
    groundsel(1260, 780, 190, 1.3)
    groundsel(1180, 720, 110, 0.8)
    lobelia(430, 770, 90, 1.2)
    lobelia(1350, 772, 100, 1.2)
    lobelia(1100, 740, 70, 0.9)
    # silver helichrysum bushes: sage-silver domed cushions (pale blue ones read as foam bubbles)
    for (bx, by, r) in [(520, 772, 26), (600, 780, 20), (1255, 788, 28), (470, 794, 32)]:
        lobes = [(bx - r * 0.5, by - r * 0.32, r * 0.55), (bx + r * 0.45, by - r * 0.3, r * 0.58), (bx, by - r * 0.5, r * 0.62)]
        base_ = [(bx - r, by), (bx + r, by), (bx + r * 0.9, by - r * 0.3), (bx - r * 0.9, by - r * 0.3)]
        knock(base_)
        pr.poly("B", base_, 0.3 if not night else 0.7)
        if not night:
            pr.poly("Y", base_, 0.35)
            pr.poly("K", base_, 0.25)
        for (lx_, ly_, lr) in lobes:
            for k in ("B", "R", "Y", "K"):
                pr.ellipse(k, lx_, ly_, lr, lr * 0.75, 0.0)
            pr.ellipse("B", lx_, ly_, lr, lr * 0.75, 0.24 if not night else 0.7)
            if not night:
                pr.ellipse("Y", lx_, ly_, lr, lr * 0.75, 0.32)
                pr.ellipse("K", lx_, ly_, lr, lr * 0.75, 0.1)
            pr.ellipse("B", lx_ + lr * 0.2, ly_ + lr * 0.25, lr * 0.55, lr * 0.4, 0.4 if not night else 0.85)

    # ---- porters with loads on their heads, walking up the valley; a rock hyrax --------------
    # the trail they walk: a pale footpath from the frame foot up to Shipton's Camp
    pl, prr = [], []
    for i in range(24):
        t = i / 23
        y = 905 - t * (905 - (FY + 16))
        x = 690 + 40 * math.sin(t * 3.2) + t * 220
        w = 11 * (1 - t) + 2.5
        pl.append((x - w, y))
        prr.append((x + w, y))
    path = pl + prr[::-1]
    knock(path)
    pr.poly("Y", path, 0.62 if not night else 0.0)
    pr.poly("R", path, 0.22 if not night else 0.3)
    pr.poly("B", path, 0.14 if not night else 0.75)
    for (px, pb, s, inks) in [(846, 760, 1.6, {"R": 1.0}), (881, 722, 1.4, {"B": 1.0, "Y": 0.4})]:
        pr.ellipse("K", px, pb - 40 * s, 4.5 * s, 5 * s, 1.0)
        coat = [(px - 7 * s, pb - 34 * s), (px + 7 * s, pb - 34 * s), (px + 8 * s, pb - 12 * s), (px - 8 * s, pb - 12 * s)]
        knock(coat)
        for k, v in (inks if not night else ({"R": 0.85, "B": 0.6} if "R" in inks else {"B": 1.0, "Y": 0.35})).items():
            pr.poly(k, coat, v)
        pr.poly("K", [(px - 5 * s, pb - 12 * s), (px - 2 * s, pb - 12 * s), (px - 3 * s, pb), (px - 6 * s, pb)], 1.0)
        pr.poly("K", [(px + 2 * s, pb - 12 * s), (px + 5 * s, pb - 12 * s), (px + 6 * s, pb), (px + 3 * s, pb)], 1.0)
        load = [(px - 9 * s, pb - 46 * s), (px + 9 * s, pb - 46 * s), (px + 8 * s, pb - 56 * s), (px - 8 * s, pb - 56 * s)]
        knock(load)
        pr.poly("Y", load, 0.9 if not night else 0.4)
        pr.poly("B", load, 0.5 if not night else 0.6)
        pr.ellipse("K", px + 6, pb + 1, 14 * s, 2.2, 0.3)
        if night:  # head torch: a lit lamp and a short pale beam on the path ahead (up toward camp)
            lx, ly = px + 4 * s, pb - 42 * s  # (beam dropped: at app size it read as a grey pole)
            for k in ("B", "R", "K"):
                pr.ellipse(k, lx, ly, 3.0, 3.0, 0.0)
            pr.ellipse("Y", lx, ly, 3.0, 3.0, 1.0)
    hx2, hy2 = 664, 744  # rock hyrax sunning on a moraine boulder (clear of the stream)
    rock_ = [(636, 768), (694, 768), (688, 752), (668, 742), (646, 748)]
    knock(rock_)
    pr.poly("B", rock_, 0.45 if not night else 0.8)
    pr.poly("K", rock_, 0.12 if not night else 0.3)
    pr.poly("K", [(668, 742), (688, 752), (694, 768), (676, 768)], 0.25 if not night else 0.45)
    pr.ellipse("K", hx2, hy2, 12, 7, 0.7)
    pr.ellipse("K", hx2 + 10, hy2 - 4, 5, 4.5, 0.7)


def main():
    out, W, H, tod = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    d = sp.load("mount-kenya")
    ink = dict(INKS["night" if tod == "night" else "noon"])
    paper = ink.pop("paper")
    pr = sp.Print(W, H, ink, paper, ss=3 if W <= 1600 else 2, focus_x=d["summit"]["x"])
    scene(pr, tod, d)
    sp.save(pr.render(), out)


if __name__ == "__main__":
    main()
