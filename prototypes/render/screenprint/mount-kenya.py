"""Mount Kenya from the upper Mackinder Valley as a mid-century screen print.

Plates: Y (yellow), R (red by day / violet by night), B (blue), K (key).
Usage: python mount-kenya.py <out.png> <W> <H> <noon|night|dusk>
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

    # ---- the peaks: rust and grey organ-pipe rock towers, small ice patches ------------------
    p2, b2 = layer(L[2], 1.0)
    knock(b2)
    if night:
        pr.poly("B", b2, 1.0)
        pr.poly("R", b2, 0.8)
    elif dusk:
        pr.poly("R", b2, 0.6)
        pr.poly("Y", b2, 0.75)
        pr.poly("B", b2, 0.3)
    else:
        pr.poly("Y", b2, 0.5)
        pr.poly("R", b2, 0.36)
        pr.poly("B", b2, 0.55)

    def rid(x):
        return sp.ridge_y(L[2], x)
    # vertical columns: darker key pipes of uneven width with shadow on the right
    crng = random.Random(7)
    x = 300
    while x < 1100:
        top = rid(x) + crng.uniform(4, 40)
        w = crng.uniform(3, 20)
        ln = crng.uniform(30, 150)
        if crng.random() < 0.7:
            pr.poly("K", [(x, top), (x + w, top + 3), (x + w * 0.5, top + ln), (x + 1, top + ln * 0.8)], crng.choice([0.14, 0.22, 0.3]) if not night else 0.35)
        x += crng.uniform(16, 60)
    # Batian and Nelion: twin rock spires with the notch (Gate of the Mists), plus smaller pinnacles
    spires = [(sx - 26, 70, 22), (sx + 22, 58, 20), (sx - 110, 30, 14), (sx - 170, 22, 12), (sx + 100, 34, 14),
              (sx + 150, 20, 10), (sx - 240, 18, 10), (sx + 210, 24, 12)]
    for (cx_, hh, ww) in spires:
        base_y = min(rid(cx_ - ww), rid(cx_ + ww)) + 6
        sp_ = [(cx_ - ww * 1.8, base_y + 4), (cx_ - ww * 0.4, base_y - hh * 0.7), (cx_ - ww * 0.1, base_y - hh), (cx_ + ww * 0.3, base_y - hh * 0.8), (cx_ + ww * 1.6, base_y + 4)]
        knock(sp_)
        if night:
            pr.poly("B", sp_, 1.0)
            pr.poly("R", sp_, 0.8)
        elif dusk:
            pr.poly("R", sp_, 0.6)
            pr.poly("Y", sp_, 0.75)
            pr.poly("B", sp_, 0.3)
        else:
            pr.poly("Y", sp_, 0.5)
            pr.poly("R", sp_, 0.36)
            pr.poly("B", sp_, 0.55)
        pr.poly("K", [(cx_ - ww * 0.1, base_y - hh), (cx_ + ww * 0.3, base_y - hh * 0.8), (cx_ + ww, base_y), (cx_, base_y)], 0.28 if not night else 0.35)
    # the Lewis/Darwin ice: small paper patches tucked under the towers
    for (u, v, w, h) in [(-4, 14, 40, 12), (-70, 22, 34, 10), (60, 20, 30, 9)]:
        x0, y0 = sx + u, sy + v
        if y0 < rid(x0) + 6:
            y0 = rid(x0) + 6
        ice = [(x0 - w / 2, y0 + h), (x0 - w * 0.3, y0), (x0 + w * 0.4, y0 + 2), (x0 + w / 2, y0 + h)]
        knock(ice)
        if night:
            pr.poly("R", ice, 0.5)
        elif dusk:
            pr.poly("R", ice, 0.35)
            pr.poly("Y", ice, 0.3)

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
        # a stout trunk forking into 2-4 arms, each ending in a cabbage rosette
        pr.poly("K", [(x - 5 * s, base), (x + 5 * s, base), (x + 4 * s, base - h * 0.55), (x - 4 * s, base - h * 0.55)], 0.75)
        pr.poly("Y", [(x - 5 * s, base), (x + 5 * s, base), (x + 4 * s, base - h * 0.55), (x - 4 * s, base - h * 0.55)], 0.5 if not night else 0.0)
        arms = [(-0.14, 0.9), (0.02, 1.0), (0.16, 0.84)]
        for (dx, dy) in arms:
            ex, ey = x + dx * h, base - dy * h
            # thick shaggy stems (the dead-leaf skirt), not thin tree branches
            pr.line("K", [(x, base - h * 0.55), (x + dx * h * 0.6, base - h * 0.72), (ex, ey + 10 * s)], 11 * s, 0.6)
            pr.line("Y", [(x, base - h * 0.55), (x + dx * h * 0.6, base - h * 0.72), (ex, ey + 10 * s)], 11 * s, 0.45 if not night else 0.0)
            for r_, v_ in [(28 * s, 0.0), (19 * s, 0.4)]:
                pr.ellipse("B", ex, ey, r_, r_ * 0.55, (0.7 if v_ == 0 else 0.9) if not night else 1.0)
                pr.ellipse("Y", ex, ey, r_, r_ * 0.55, (0.7 if v_ == 0 else 0.9) if not night else 0.0)
                pr.ellipse("K", ex, ey, r_, r_ * 0.55, (0.05 if v_ == 0 else 0.25) if not night else 0.7)

    def lobelia(x, base, h, s=1.0):
        w = 8 * s
        col = [(x - w, base), (x + w, base), (x + w * 0.8, base - h * 0.9), (x, base - h), (x - w * 0.8, base - h * 0.9)]
        pr.poly("B", col, 0.8 if not night else 1.0)
        pr.poly("Y", col, 0.55 if not night else 0.0)
        pr.poly("K", col, 0.2 if not night else 0.6)
        for j in range(int(h / 9)):
            y = base - 6 - j * 9
            pr.line("K", [(x - w * 0.8, y), (x + w * 0.8, y - 3)], 1.0, 0.35)
        pr.ellipse("B", x, base - 4, w * 1.8, 6, 0.8 if not night else 1.0)
        pr.ellipse("Y", x, base - 4, w * 1.8, 6, 0.55 if not night else 0.0)
    groundsel(170, 790, 210, 1.4)
    groundsel(330, 760, 150, 1.0)
    groundsel(1260, 780, 190, 1.3)
    groundsel(1180, 720, 110, 0.8)
    lobelia(430, 770, 90, 1.2)
    lobelia(1350, 772, 100, 1.2)
    lobelia(1100, 740, 70, 0.9)
    # silver helichrysum bushes: pale paper mounds with blue-grey dabs
    for (bx, by, r) in [(520, 772, 26), (600, 780, 20), (1420, 786, 30)]:
        knock([(bx - r, by), (bx + r, by), (bx + r * 0.6, by - r * 0.6), (bx - r * 0.6, by - r * 0.6)])
        pr.ellipse("B", bx, by - r * 0.3, r, r * 0.5, 0.3 if not night else 0.7)

    # ---- porters with loads on their heads, walking up the valley; a rock hyrax --------------
    for (px, pb, s, inks) in [(760, 760, 1.6, {"R": 1.0}), (800, 752, 1.45, {"B": 1.0, "Y": 0.4})]:
        pr.ellipse("K", px, pb - 40 * s, 4.5 * s, 5 * s, 1.0)
        coat = [(px - 7 * s, pb - 34 * s), (px + 7 * s, pb - 34 * s), (px + 8 * s, pb - 12 * s), (px - 8 * s, pb - 12 * s)]
        knock(coat)
        for k, v in (inks if not night else {"K": 1.0}).items():
            pr.poly(k, coat, v)
        pr.poly("K", [(px - 5 * s, pb - 12 * s), (px - 2 * s, pb - 12 * s), (px - 3 * s, pb), (px - 6 * s, pb)], 1.0)
        pr.poly("K", [(px + 2 * s, pb - 12 * s), (px + 5 * s, pb - 12 * s), (px + 6 * s, pb), (px + 3 * s, pb)], 1.0)
        load = [(px - 9 * s, pb - 46 * s), (px + 9 * s, pb - 46 * s), (px + 8 * s, pb - 56 * s), (px - 8 * s, pb - 56 * s)]
        knock(load)
        pr.poly("Y", load, 0.9 if not night else 0.4)
        pr.poly("B", load, 0.5 if not night else 0.6)
        pr.ellipse("K", px + 6, pb + 1, 14 * s, 2.2, 0.3)
        if night:
            pr.ellipse("Y", px + 3 * s, pb - 42 * s, 2.6, 2.6, 1.0)
    hx2, hy2 = 620, 742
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
