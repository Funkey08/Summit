"""Half Dome from Glacier Point as a mid-century screen print (a nod to the 1930s NPS/WPA silkscreens).

Plates: Y (yellow), R (red by day / violet by night), B (blue), K (key).
Usage: python half-dome.py <out.png> <W> <H> <noon|night|dusk>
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
    rng = random.Random(4)
    L = [l["ridge"] for l in d["layers"]]
    sx, sy = d["summit"]["x"], d["summit"]["y"]

    def knock(pts, keep=()):
        for k in ("B", "R", "Y", "K"):
            if k not in keep:
                pr.poly(k, pts, 0.0)

    def layer(r, tol):
        pts = sp.stylize(sp.ridge_points(r), tol)
        return pts, [(-10, 900)] + pts + [(1610, 900)]

    # ---- sky (with two flat cumulus at noon) -----------------------------------------------
    if night:
        pr.rect("B", 0, 0, 1600, 900, 1.0)
        for i in range(160):
            x, y = rng.uniform(0, 1600), rng.uniform(8, 420)
            pr.ellipse("B", x, y, rng.choice([1.1, 1.1, 1.4, 1.9]), val=0.0)
        for (x, y) in [(980, 70), (520, 220), (1260, 250)]:
            pr.poly("B", [(x, y - 9), (x + 2, y - 2), (x + 9, y), (x + 2, y + 2), (x, y + 9), (x - 2, y + 2), (x - 9, y), (x - 2, y - 2)], 0.0)
        pr.ellipse("B", 1150, 130, 40, val=0.0)
        pr.ellipse("Y", 1150, 130, 40, val=0.45)
        pr.ellipse("B", 1166, 120, 36, val=1.0)
        pr.ellipse("Y", 1166, 120, 36, val=0.0)
    elif dusk:
        for y0, y1, inks in [(0, 170, dict(B=0.72)), (170, 320, dict(B=0.3, R=0.38)), (320, 470, dict(R=0.36, Y=0.5)), (470, 900, dict(Y=0.7, R=0.25))]:
            for k, v in inks.items():
                pr.rect(k, 0, y0, 1600, y1, v)
    else:
        pr.rect("B", 0, 0, 1600, 900, 0.62)
        for (cx, cy, w) in [(1080, 150, 120), (1290, 230, 80)]:
            # flat-bottomed mid-century cumulus with rounded lobes (a single angular lens read as a sticker)
            h = w * 0.42
            for (ex, ey, rx, ry) in [(cx - w * 0.45, cy - h * 0.35, w * 0.32, h * 0.6), (cx - w * 0.05, cy - h * 0.7, w * 0.36, h * 0.9),
                                     (cx + w * 0.42, cy - h * 0.38, w * 0.3, h * 0.6)]:
                for k in ("B", "R", "Y", "K"):
                    pr.ellipse(k, ex, ey, rx, ry, 0.0)
            cl = [(cx - w * 0.78, cy - h * 0.3), (cx + w * 0.72, cy - h * 0.3), (cx + w * 0.72, cy + 6), (cx - w * 0.78, cy + 6)]
            knock(cl)
            pr.poly("B", [(cx - w * 0.78, cy), (cx + w * 0.72, cy), (cx + w * 0.72, cy + 6), (cx - w * 0.78, cy + 6)], 0.2)
            pr.rect("B", cx - w, cy + 6, cx + w, cy + h, 0.62)  # trim lobes under the flat base back to sky

    # ---- far High Sierra and Clouds Rest (9-60 km) -------------------------------------------
    for li, tint in ((0, 0.3), (1, 0.45)):
        p, b = layer(L[li], 2.0)
        knock(b)
        if night:
            pr.poly("B", b, 0.6 + li * 0.2)
            pr.poly("R", b, 0.45)
        elif dusk:
            pr.poly("R", b, 0.3 + li * 0.1)
            pr.poly("Y", b, 0.2)
            pr.poly("B", b, 0.2 + li * 0.1)
        else:
            pr.poly("B", b, tint)
            pr.poly("R", b, 0.08)
        if li == 1 and False:  # (snow patches dropped: they floated off the crop's ridge)
            for x in (480, 540, 610):
                y = sp.ridge_y(L[1], x)
                knock([(x - 20, y + 3), (x + 18, y + 4), (x + 4, y + 16)])

    # ---- Half Dome: granite dome, sheer north-west face on the left -------------------------
    p2, b2 = layer(L[2], 1.2)
    knock(b2)
    if night:
        pr.poly("B", b2, 1.0)
        pr.poly("R", b2, 0.75)
    elif dusk:  # alpenglow: warm orange granite (the NPS poster light)
        pr.poly("R", b2, 0.5)
        pr.poly("Y", b2, 0.85)
        pr.poly("B", b2, 0.12)
    else:
        pr.poly("B", b2, 0.3)
        pr.poly("R", b2, 0.1)
        pr.poly("Y", b2, 0.24)

    def rid(x):
        return sp.ridge_y(L[2], x)
    # the sheer face: a shaded plane from the summit edge down, with dark water streaks
    face = [(x, rid(x)) for x in range(560, int(sx) - 2, 4)] + [(sx - 2, rid(sx - 2)), (sx + 30, 640), (560, 640)]
    pr.poly("K", face, 0.22 if not dusk else 0.12)
    if dusk:
        pr.poly("R", face, 0.25)
    srng = random.Random(14)
    x = sx - 10
    while x > 590:
        top = rid(x) + srng.uniform(10, 60)
        ln = srng.uniform(60, 220)
        w = srng.uniform(2, 6)
        pr.poly("K", [(x, top), (x + w, top), (x + w * 0.7, top + ln), (x, top + ln)], 0.2 if not night else 0.3)
        x -= srng.uniform(8, 26)
    # exfoliation shells: thin paper arcs on the rounded dome (right of the summit)
    for k_ in range(4):
        r_ = 70 + k_ * 46
        arc = []
        for i in range(16):
            a = math.radians(-80 + i * 6)
            arc.append((sx + 30 + r_ * math.cos(a) * 1.3, sy + 120 + r_ * math.sin(a)))
        arc = [(x, y) for x, y in arc if y > rid(x) + 8]
        if len(arc) > 2:
            pr.line("K", arc, 1.4, 0.18 if not night else 0.3)

    # ---- forested shoulders and Tenaya Canyon (dark fir green), stepped value ----------------
    forest = []
    for x in range(-10, 1620, 16):
        y = max(rid(x) + 20, 590 + 26 * math.sin(x / 90.0) + 10 * math.sin(x / 31.0))
        forest.append((x, y))
    fpoly = forest + [(1610, 900), (-10, 900)]
    knock(fpoly)
    if night:
        pr.poly("B", fpoly, 1.0)
        pr.poly("K", fpoly, 0.55)
    else:
        pr.poly("B", fpoly, 0.85)
        pr.poly("Y", fpoly, 0.8)
        pr.poly("K", fpoly, 0.35 if not dusk else 0.45)
    for x, y in forest[::1]:  # fir spires along the forest edge
        if rng.random() < 0.8:
            h = rng.uniform(10, 22)
            spire = [(x - 4, y + 3), (x + 4, y + 3), (x, y - h)]
            pr.poly("B", spire, 0.85 if not night else 1.0)
            pr.poly("Y", spire, 0.8 if not night else 0.0)
            pr.poly("K", spire, 0.35 if not night else 0.55)

    # ---- the granite shoulder below Glacier Point (right, near) ------------------------------
    p3 = [(x, y) for x, y in sp.stylize(sp.ridge_points(L[3]), 2.0) if x >= 700]
    sh = [(700, 900)] + [(x, y - 10) for x, y in p3] + [(1610, 900)]
    knock(sh)
    if night:
        pr.poly("B", sh, 1.0)
        pr.poly("R", sh, 0.55)
        pr.poly("K", sh, 0.25)
    elif dusk:
        pr.poly("R", sh, 0.4)
        pr.poly("Y", sh, 0.6)
        pr.poly("B", sh, 0.3)
    else:
        pr.poly("B", sh, 0.38)
        pr.poly("Y", sh, 0.3)
        pr.poly("R", sh, 0.1)
    # Geology Hut on the shoulder: stone walls, shingle roof, lit at night
    gx, gb = 1170, sp.ridge_y(L[3], 1170) - 4
    hut = [(gx, gb), (gx + 64, gb), (gx + 64, gb - 26), (gx, gb - 26)]
    knock(hut)
    pr.poly("B", hut, 0.35 if not night else 0.8)
    pr.poly("R", hut, 0.2 if not night else 0.4)
    pr.poly("Y", hut, 0.3 if not night else 0.0)
    for i in range(5):
        pr.rect("K", gx + 3 + i * 12, gb - 22 + (i % 2) * 8, gx + 11 + i * 12, gb - 18 + (i % 2) * 8, 0.3)
    roof = [(gx - 6, gb - 26), (gx + 70, gb - 26), (gx + 32, gb - 46)]
    pr.poly("K", roof, 0.8)
    pr.poly("R", roof, 0.6 if not night else 0.0)
    if night:
        for k in ("B", "R", "K"):
            pr.rect(k, gx + 24, gb - 18, gx + 38, gb - 8, 0.0)
        pr.rect("Y", gx + 24, gb - 18, gx + 38, gb - 8, 1.0)
    # US flag on a pole by the hut (flat stripes and canton)
    fx, fy = gx + 92, gb
    pr.line("K", [(fx, fy), (fx, fy - 92)], 2.0)
    fl_x0, fl_y0, fw, fh = fx + 1, fy - 92, 40, 26
    for k in ("B", "Y", "K", "R"):
        pr.rect(k, fl_x0, fl_y0, fl_x0 + fw, fl_y0 + fh, 0.0)
    for i in range(7):
        y0 = fl_y0 + i * fh / 7 * 1.0
        if i % 2 == 0:
            pr.rect("R", fl_x0, y0, fl_x0 + fw, y0 + fh / 7, 1.0)
    pr.rect("B", fl_x0, fl_y0, fl_x0 + fw * 0.42, fl_y0 + fh * 0.55, 1.0)
    for k in ("R",):
        pr.rect(k, fl_x0, fl_y0, fl_x0 + fw * 0.42, fl_y0 + fh * 0.55, 0.0)
    if night:
        pr.rect("K", fl_x0, fl_y0, fl_x0 + fw, fl_y0 + fh, 0.15)

    # ---- Glacier Point overlook: granite apron, stone parapet and brown steel railing -------
    AY = 724
    apron = [(-10, AY + 4), (300, AY - 6), (700, AY + 2), (1000, AY - 2), (1610, AY + 6), (1610, 900), (-10, 900)]
    knock(apron)
    if night:
        pr.poly("B", apron, 1.0)
        pr.poly("R", apron, 0.45)
        pr.poly("K", apron, 0.35)
    else:
        pr.poly("B", apron, 0.32)
        pr.poly("Y", apron, 0.36 if not dusk else 0.55)
        pr.poly("R", apron, 0.1 if not dusk else 0.3)
    # parapet: a low wall of fitted granite blocks
    wall = [(120, AY - 2), (980, AY - 4), (980, AY - 24), (120, AY - 22)]
    knock(wall)
    pr.poly("B", wall, 0.42 if not night else 0.9)
    pr.poly("Y", wall, 0.25 if not night else 0.0)
    pr.poly("R", wall, 0.12 if not night else 0.4)
    bx = 120
    row = 0
    while bx < 980:
        w = rng.uniform(22, 40)
        pr.line("K", [(bx, AY - 23), (bx, AY - 3)], 1.0, 0.35)
        bx += w
    pr.line("K", [(120, AY - 13), (980, AY - 14)], 1.0, 0.3)
    # brown steel railing on the wall
    for px_ in range(140, 980, 70):
        pr.line("K", [(px_, AY - 24), (px_, AY - 58)], 2.4, 0.9)
    for ry in (AY - 58, AY - 42):
        pr.line("K", [(130, ry), (975, ry - 1)], 2.2, 0.9)
        pr.line("R", [(130, ry), (975, ry - 1)], 2.2, 0.5 if not night else 0.0)

    # granite boulders and exfoliation slabs on the apron (lit top, key shadow side)
    for (bx_, by_, bw, bh) in [(260, AY + 56, 58, 26), (760, AY + 62, 44, 18), (1010, AY + 50, 70, 30), (1130, AY + 72, 36, 14)]:
        bp = [(bx_ - bw, by_ + 4), (bx_ - bw * 0.7, by_ - bh * 0.7), (bx_ - bw * 0.1, by_ - bh), (bx_ + bw * 0.6, by_ - bh * 0.8), (bx_ + bw, by_ + 4)]
        knock(bp)
        pr.poly("B", bp, 0.28 if not night else 0.9)
        pr.poly("Y", bp, 0.2 if not night else 0.0)
        pr.poly("R", bp, 0.06 if not night else 0.4)
        pr.poly("K", [(bx_ + bw * 0.1, by_ - bh * 0.95), (bx_ + bw * 0.6, by_ - bh * 0.8), (bx_ + bw, by_ + 4), (bx_ + bw * 0.1, by_ + 4)], 0.22)
        pr.ellipse("K", bx_ + 8, by_ + 5, bw * 1.05, 3, 0.25)
        pr.line("K", [(bx_ - bw * 0.6, by_ - bh * 0.4), (bx_ + bw * 0.2, by_ - bh * 0.55)], 1.0, 0.25)

    # a mule deer doe and fawn crossing the apron (big ears, black-tipped tail)
    for (dx, db, s) in [(826, AY + 92, 2.6), (738, AY + 98, 1.8)]:
        def P(u, v):
            return (dx + u * s, db - v * s)
        pr.ellipse("K", dx + 6, db + 1, 14 * s, 2.2, 0.25)
        tawny = {"R": 0.55, "Y": 0.75, "B": 0.35} if not night else {"K": 0.85}
        body = [P(-11, 12.5), P(-12, 16), P(-9, 19.5), P(0, 19.5), P(7, 20.5), P(10.5, 18.5), P(11, 14), P(8, 11.5), P(-8, 11.5)]
        neck = [P(6, 19.5), P(9.5, 21), P(14.5, 27.5), P(12, 29.5), P(8.5, 26.5), P(5, 19)]
        head = [P(11, 29.5), P(14, 31), P(19.5, 28.5), P(20.5, 27), P(18.5, 26), P(13, 27)]
        for part in (body, neck, head):
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, part, 0.0)
            for k, v in tawny.items():
                pr.poly(k, part, v)
        for lx, kx in ((-9, -9.5), (-6, -6.8), (7, 7.6), (9.5, 10)):  # slim legs with a slight knee
            pr.line("K", [P(lx, 12), P(kx, 6), P(lx, 0)], 0.9 * s, 0.85)
        for ear in ([P(11.5, 29.5), P(6.5, 32.5), P(7.5, 34.5), P(12.8, 31.8)],
                    [P(13.2, 30.8), P(15.2, 35.2), P(17, 34.5), P(15.2, 30.5)]):  # big mule ears, broad leaves
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, ear, 0.0)
            for k, v in tawny.items():
                pr.poly(k, ear, v)
            pr.poly("K", ear, 0.35 if not night else 0.85)
        if not night:  # pale rump patch and the black-tipped tail hanging down
            for k in ("B", "R", "Y"):
                pr.ellipse(k, dx - 9.8 * s, db - 15.5 * s, 1.3 * s, 3.0 * s, 0.0)
        pr.line("K", [P(-11.6, 18.5), P(-12.2, 13.5)], 1.0 * s, 0.9)
        pr.ellipse("K", dx + 19.8 * s, db - 27.4 * s, 0.9 * s, 0.9 * s, 1.0)  # nose

    # ---- visitors at the rail: a family with binoculars and a ranger in the flat hat --------
    def person(x, base, s, coat, hat=None):
        pr.ellipse("K", x, base - 40 * s, 4.5 * s, 5.5 * s, 1.0)
        c = [(x - 7 * s, base - 34 * s), (x + 7 * s, base - 34 * s), (x + 8 * s, base - 12 * s), (x - 8 * s, base - 12 * s)]
        knock(c)
        for k, v in (coat if not night else {"K": 1.0}).items():
            pr.poly(k, c, v)
        pr.rect("K", x - 5 * s, base - 12 * s, x - 2 * s, base, 1.0)
        pr.rect("K", x + 2 * s, base - 12 * s, x + 5 * s, base, 1.0)
        if hat == "ranger":  # flat-brimmed campaign hat
            pr.poly("K", [(x - 10 * s, base - 44 * s), (x + 10 * s, base - 44 * s), (x + 9 * s, base - 46 * s), (x - 9 * s, base - 46 * s)], 1.0)
            pr.poly("K", [(x - 4 * s, base - 46 * s), (x + 4 * s, base - 46 * s), (x + 3 * s, base - 53 * s), (x, base - 55 * s), (x - 3 * s, base - 53 * s)], 1.0)
        pr.ellipse("K", x + 6, base + 1, 16 * s, 2.2, 0.3)
    person(420, AY + 40, 1.6, {"R": 1.0})
    person(452, AY + 42, 1.25, {"Y": 1.0, "R": 0.3})
    person(488, AY + 40, 1.55, {"B": 1.0})
    pr.rect("K", 482, AY + 40 - 40 * 1.55, 500, AY + 40 - 36 * 1.55, 1.0)  # binoculars
    person(640, AY + 46, 1.7, {"B": 0.6, "Y": 0.9, "R": 0.2}, hat="ranger")
    if night:  # stargazers' red torch
        pr.ellipse("R", 648, AY + 20, 3, 3, 1.0)

    # ---- Jeffrey pines framing left and right, manzanita and a Steller's jay -----------------
    def pine(x, base, h, lean=0.0):
        # cinnamon trunk (red over yellow), dark tufted crown in flat tiers
        tw = h * 0.035
        pr.poly("K", [(x - tw, base), (x + tw, base), (x + tw * 0.5 + lean * h, base - h), (x - tw * 0.5 + lean * h, base - h)], 0.6)
        pr.poly("R", [(x - tw, base), (x + tw, base), (x + tw * 0.5 + lean * h, base - h), (x - tw * 0.5 + lean * h, base - h)], 0.7 if not night else 0.0)
        pr.poly("Y", [(x - tw, base), (x + tw, base), (x + tw * 0.5 + lean * h, base - h), (x - tw * 0.5 + lean * h, base - h)], 0.6 if not night else 0.0)
        prng = random.Random(int(x * 7 + h))
        for i in range(11):  # crown: clumps of tufted needles along the upper trunk, flat tones
            t = prng.uniform(0.35, 0.98)
            cy = base - h * t
            cx = x + lean * h * t + prng.uniform(-h * 0.12, h * 0.12) * (1.1 - t)
            rx = h * prng.uniform(0.06, 0.11) * (1.3 - t * 0.6)
            ry = rx * 0.6
            pr.ellipse("B", cx, cy, rx, ry, 1.0)
            pr.ellipse("Y", cx, cy, rx, ry, 0.7 if not night else 0.0)
            pr.ellipse("K", cx, cy, rx, ry, 0.5 if not night else 0.8)
            pr.ellipse("K", cx + rx * 0.2, cy + ry * 0.3, rx * 0.8, ry * 0.6, 0.7 if not night else 0.9)
        if False:
            t = 0.25 + i * 0.13
            cy = base - h * t
            cx = x + lean * h * t
            w = h * (0.3 - i * 0.035) * (1 if i % 2 else 0.85)
            side = 1 if i % 2 else -1
            tier = [(cx - w * (0.6 if side > 0 else 1.0), cy + 6), (cx + w * (1.0 if side > 0 else 0.6), cy + 6),
                    (cx + w * 0.7 * (1 if side > 0 else 0.6), cy - 12), (cx - w * 0.7 * (0.6 if side > 0 else 1), cy - 12)]
            pr.poly("B", tier, 1.0)
            pr.poly("Y", tier, 0.7 if not night else 0.0)
            pr.poly("K", tier, 0.55 if not night else 0.8)
    pine(40, 900, 520, 0.02)
    pine(1380, 860, 430, -0.03)
    for (mx, my, r) in [(170, AY + 30, 34), (1240, AY + 40, 40), (930, AY + 24, 26)]:
        pr.ellipse("B", mx, my, r, r * 0.55, 0.9)
        pr.ellipse("Y", mx, my, r, r * 0.55, 0.7 if not night else 0.0)
        pr.ellipse("K", mx, my, r, r * 0.55, 0.3 if not night else 0.7)
        for j in range(5):  # manzanita's red stems
            a = math.radians(200 + j * 30)
            pr.line("R" if not night else "K", [(mx, my + r * 0.4), (mx + math.cos(a) * r * 0.8, my + math.sin(a) * r * 0.45)], 1.4, 0.9)
    # Steller's jay on the railing
    jx, jy = 860, AY - 60
    pr.ellipse("B", jx, jy - 6, 9, 6, 1.0)
    pr.ellipse("K", jx + 7, jy - 12, 5, 5, 1.0)
    pr.poly("K", [(jx + 6, jy - 16), (jx + 9, jy - 24), (jx + 11, jy - 15)], 1.0)
    pr.poly("B", [(jx - 8, jy - 6), (jx - 22, jy - 2), (jx - 8, jy - 2)], 1.0)
    # ravens over the canyon
    for (rx, ry) in [(420, 470), (452, 448), (980, 400)]:
        pr.line("K", [(rx - 10, ry - 3), (rx, ry + 1), (rx + 10, ry - 3)], 1.4)


def main():
    out, W, H, tod = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    d = sp.load("half-dome")
    ink = dict(INKS["night" if tod == "night" else "noon"])
    paper = ink.pop("paper")
    pr = sp.Print(W, H, ink, paper, ss=3 if W <= 1600 else 2, focus_x=d["summit"]["x"])
    scene(pr, tod, d)
    sp.save(pr.render(), out)


if __name__ == "__main__":
    main()
