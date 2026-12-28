"""Denali from Reflection Pond (Wonder Lake) as a mid-century screen print.

Plates: Y (yellow), R (red by day / violet by night), B (blue), K (key).
Usage: python denali.py <out.png> <W> <H> <noon|night|dusk>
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
    rng = random.Random(6)
    L = [l["ridge"] for l in d["layers"]]
    sx, sy = d["summit"]["x"], d["summit"]["y"]
    PY = 742.0  # the pond's far bank (poster licence: the pond is raised and enlarged)

    def knock(pts, keep=()):
        for k in ("B", "R", "Y", "K"):
            if k not in keep:
                pr.poly(k, pts, 0.0)

    def layer(r, tol):
        pts = sp.stylize(sp.ridge_points(r), tol)
        return pts, [(-10, 900)] + pts + [(1610, 900)]

    # ---- sky -------------------------------------------------------------------------------
    if night:
        pr.rect("B", 0, 0, 1600, 900, 1.0)
        for i in range(170):
            x, y = rng.uniform(0, 1600), rng.uniform(8, 440)
            pr.ellipse("B", x, y, rng.choice([1.1, 1.1, 1.4, 1.9]), val=0.0)
        # aurora: two continuous wavy curtains (blue over yellow = green), with thin brighter rays
        arng = random.Random(17)
        # (an aurora was tried: the night inks only mix it to khaki, so the night keeps moon and stars)
        for (y0, amp, x0, x1, hgt, v) in []:
            top, bot = [], []
            for x in range(x0, x1 + 1, 20):
                t = (x - x0) / (x1 - x0)
                taper = math.sin(math.pi * t) ** 0.5
                yt = y0 + amp * math.sin(x / 140.0)
                top.append((x, yt + (1 - taper) * hgt * 0.5))
                bot.append((x, yt + hgt * (0.5 + 0.5 * taper) + 10 * math.sin(x / 47.0)))
            cur = top + bot[::-1]
            pr.poly("B", cur, 0.0)
            pr.poly("R", cur, 0.0)
            pr.poly("Y", cur, 0.32 * v / 0.7)
            pr.poly("B", cur, 1.0 - 0.6 * v / 0.7)
            x = x0 + 10
            i_ = 0
            while x < x1 - 10:
                i_ = int((x - x0) / 20)
                if 0 < i_ < len(top) - 1:
                    yt0, yb0 = top[i_][1], bot[i_][1]
                    if yb0 - yt0 > 16:
                        w = arng.uniform(2, 5)
                        ray = [(x, yt0 + 4), (x + w, yt0 + 4), (x + w + 2, yb0 - 4), (x + 2, yb0 - 4)]
                        pr.poly("B", ray, 1.0 - 0.75 * v / 0.7)
                        pr.poly("Y", ray, 0.4 * v / 0.7)
                x += arng.uniform(10, 34)
        pr.ellipse("B", 1240, 150, 40, val=0.0)
        pr.ellipse("Y", 1240, 150, 40, val=0.45)
        pr.ellipse("Y", 1226, 140, 8, val=0.7)
        for (x, y) in [(960, 80), (560, 250), (1120, 300)]:
            pr.poly("B", [(x, y - 9), (x + 2, y - 2), (x + 9, y), (x + 2, y + 2), (x, y + 9), (x - 2, y + 2), (x - 9, y), (x - 2, y - 2)], 0.0)
    elif dusk:
        for y0, y1, inks in [(0, 160, dict(B=0.72)), (160, 300, dict(B=0.3, R=0.38)), (300, 450, dict(R=0.36, Y=0.5)), (450, 900, dict(Y=0.7, R=0.25))]:
            for k, v in inks.items():
                pr.rect(k, 0, y0, 1600, y1, v)
    else:
        pr.rect("B", 0, 0, 1600, 900, 0.6)
        pr.ellipse("B", 1240, 120, 42, val=0.0)
        pr.ellipse("Y", 1240, 120, 42, val=1.0)

    # ---- far ranges (70-140 km) -----------------------------------------------------------
    for li, tint in ((0, 0.25), (1, 0.38)):
        p, b = layer(L[li], 2.5)
        knock(b)
        if night:
            pr.poly("B", b, 0.6 + li * 0.2)
            pr.poly("R", b, 0.45)
        elif dusk:
            pr.poly("R", b, 0.3)
            pr.poly("B", b, 0.25)
        else:
            pr.poly("B", b, tint)

    # ---- the Denali massif: paper snow with blue shade facets, a few rock ribs --------------
    p2, b2 = layer(L[2], 1.6)
    knock(b2)
    if night:
        pr.poly("R", b2, 0.55)
        pr.poly("B", b2, 0.25)
    elif dusk:  # alpenglow pink-gold on the snow
        pr.poly("R", b2, 0.32)
        pr.poly("Y", b2, 0.35)

    def rid(x):
        return sp.ridge_y(L[2], x)
    # a faint blue tint over the whole snow mass so the paper-white cloud belt stands apart
    if not night and not dusk:
        pr.poly("B", b2, 0.12)
    # shade facets: from the main high points, blue wedges falling to the right (light from the left)
    for (fx0, w, ln) in [(sx, 120, 230), (sx - 150, 70, 150), (sx - 330, 60, 120), (sx - 540, 50, 100), (sx + 230, 60, 140)]:
        y0 = rid(fx0)
        # run each plane down behind the cloud belt (a flat end mid-face read as a hanging panel)
        fac = [(fx0, y0 + 1), (fx0 + w * 0.5, rid(fx0 + w * 0.5) + 1), (fx0 + w * 1.3, 575), (fx0 + w * 0.2, 575)]
        fac = [(fx, max(fy, rid(fx) + 1)) for fx, fy in fac]
        pr.poly("B", fac, 0.3 if not night else 0.5)
        if dusk:
            pr.poly("R", fac, 0.4)
    for (u, v, ln) in []:
        x, y = sx + u, sy + v
        if y < rid(x) + 20:
            continue
        pr.poly("K", [(x, y), (x + 4, y), (x - 6, y + ln), (x - 10, y + ln)], 0.25 if not night else 0.35)

    # ---- the cloud belt low on the massif (summit clear) ------------------------------------
    belt = []
    brng = random.Random(23)
    x = -10
    prev = 516.0
    while x < 1620:
        w = brng.uniform(40, 170)
        top = 516 + brng.uniform(-18, 14)
        bump = brng.choice([6, 12, 18, 26])
        for i in range(9):  # the base runs from the previous lobe's end to this one's (no vertical steps)
            t = i / 8
            belt.append((x + w * t, prev + (top - prev) * t - bump * math.sin(math.pi * t)))
        prev = top
        x += w
    belt = belt + [(1610, 580), (-10, 580)]
    knock(belt)
    if night:
        pr.poly("B", belt, 0.5)
        pr.poly("R", belt, 0.35)
    elif dusk:
        pr.poly("R", belt, 0.22)
        pr.poly("Y", belt, 0.3)
    # (the flat tint stripe under the belt read as a ruled band; the moraine's hummocky top now breaks the line)
    # the massif's lower slopes under the belt: blue-grey rock and moraine
    low = [(x, 584 - 12 * abs(math.sin(x / 97.0)) - 5 * math.sin(x / 31.0)) for x in range(-10, 1621, 8)]
    low = low + [(1610, 900), (-10, 900)]
    knock(low)
    if night:
        pr.poly("B", low, 1.0)
        pr.poly("R", low, 0.5)
    else:
        pr.poly("B", low, 0.55)
        pr.poly("R", low, 0.18 if not dusk else 0.35)
        pr.poly("Y", low, 0.1)
    # lower spurs of the range below the belt: darker stepped ridges, not a flat wall
    sprng = random.Random(41)
    spur = [(-10, 600)]
    x = -10
    while x < 1620:
        x += sprng.uniform(50, 130)
        spur.append((x, sprng.uniform(584, 612)))
    spur += [(1610, 900), (-10, 900)]
    pr.poly("B", spur, 0.75 if not night else 1.0)
    pr.poly("K", spur, 0.1 if not night else 0.3)

    # ---- the outer foothills (rust, brown, grey) with snow in the gullies ---------------------
    p3, b3 = layer(L[3], 2.0)
    b3 = [(x, y + 8) for x, y in b3]
    knock(b3)
    if night:
        pr.poly("B", b3, 1.0)
        pr.poly("R", b3, 0.6)
        pr.poly("K", b3, 0.3)
    else:
        pr.poly("Y", b3, 0.7)
        pr.poly("R", b3, 0.5 if not dusk else 0.6)
        pr.poly("B", b3, 0.55)
    grng = random.Random(5)
    for i in range(0):
        x = grng.uniform(0, 1600)
        y = sp.ridge_y(L[3], x) + 8 + grng.uniform(4, 16)
        ln = grng.uniform(12, 34)
        gully = [(x, y), (x + 3, y), (x + 10, y + ln), (x + 6, y + ln)]
        knock(gully)
        if night:
            pr.poly("B", gully, 0.45)

    # ---- McKinley River gravel bar: a pale band, braided channels ------------------------------
    bar = [(-10, 690), (1610, 686), (1610, 702), (-10, 704)]
    knock(bar)
    pr.poly("B", bar, 0.2 if not night else 0.7)
    pr.poly("Y", bar, 0.15 if not night else 0.0)
    for i in range(6):
        x0 = rng.uniform(0, 1400)
        pr.line("B", [(x0, 694 + i % 3 * 3), (x0 + 80, 696 + i % 2 * 3), (x0 + 200, 693 + i % 3 * 3)], 1.4, 0.5 if not night else 0.9)

    # ---- autumn tundra: red-gold carpet with thin spruce ---------------------------------------
    tun = [(-10, 702), (1610, 700), (1610, 900), (-10, 900)]
    knock(tun)
    if night:
        pr.poly("B", tun, 1.0)
        pr.poly("R", tun, 0.5)
        pr.poly("K", tun, 0.35)
    else:
        pr.poly("Y", tun, 0.9)
        pr.poly("R", tun, 0.55 if not dusk else 0.65)
        pr.poly("B", tun, 0.15)
    for i in range(70):  # dwarf birch patches: stepped darker red
        x = rng.uniform(-10, 1600)
        y = rng.uniform(708, PY - 4)
        pr.ellipse("R", x, y, rng.uniform(10, 30), rng.uniform(2, 4), 0.85 if not night else 0.7)

    def spruce(x, base, h):
        w = h * 0.13
        sp_ = [(x, base - h)]
        for i in range(5):
            t = (i + 1) / 5
            sp_.append((x + w * t * (1.2 if i % 2 else 0.8), base - h + h * t * 0.95))
        sp_ += [(x + 1.5, base), (x - 1.5, base)]
        for i in range(4, -1, -1):
            t = (i + 1) / 5
            sp_.append((x - w * t * (0.8 if i % 2 else 1.2), base - h + h * t * 0.95))
        pr.poly("B", sp_, 1.0)
        pr.poly("Y", sp_, 0.6 if not night else 0.0)
        pr.poly("K", sp_, 0.6 if not night else 0.8)
    srng = random.Random(31)
    for g in range(9):  # spruce in loose groups
        gx = srng.uniform(0, 1600)
        for j in range(srng.randint(1, 4)):
            spruce(gx + srng.uniform(-30, 30), srng.uniform(712, PY - 2), srng.uniform(20, 46))
    # the green park bus on the gravel road (poster licence: the road is just behind the pond)
    bx, by = 1040, 724
    pr.line("K", [(860, by + 1), (1300, by - 2)], 3.0, 0.25 if not night else 0.4)
    bus = [(bx, by), (bx + 64, by), (bx + 64, by - 20), (bx + 4, by - 20), (bx, by - 14)]
    knock(bus)
    pr.poly("B", bus, 1.0 if not night else 0.8)
    pr.poly("Y", bus, 0.8 if not night else 0.0)
    pr.poly("K", bus, 0.15 if not night else 0.6)
    pr.rect("B", bx + 2, by - 22, bx + 62, by - 19, 0.0)
    pr.rect("Y", bx + 2, by - 22, bx + 62, by - 19, 0.0)  # white roof
    pr.rect("K", bx + 2, by - 22, bx + 62, by - 19, 0.0)
    for i in range(6):
        wx = bx + 8 + i * 9
        for k in ("B", "Y", "K"):
            pr.rect(k, wx, by - 17, wx + 6, by - 11, 0.0)
        if night:
            pr.rect("Y", wx, by - 17, wx + 6, by - 11, 1.0)
        else:
            pr.rect("B", wx, by - 17, wx + 6, by - 11, 0.35)
    for wx in (bx + 12, bx + 50):
        pr.ellipse("K", wx, by, 4.5, val=1.0)
    if night:
        pr.ellipse("Y", bx - 2, by - 6, 2.5, val=1.0)

    # ---- Reflection Pond: still water mirroring the foothills and the massif's base -----------
    pond = [(-10, PY), (1610, PY), (1610, 900), (-10, 900)]
    knock(pond)
    if night:
        pr.poly("B", pond, 1.0)
        pr.poly("K", pond, 0.3)
    else:
        pr.poly("B", pond, 0.7)
        pr.poly("R", pond, 0.08 if not dusk else 0.25)
    # mirror: the band of massif below the cloud belt and the foothills, flipped about the bank
    MIR = PY
    refl_belt = [(x, 2 * MIR - y) for x, y in [(x, 600) for x in range(-10, 1620, 40)]]
    m3 = [(x, 2 * MIR - (y + 8)) for x, y in p3]
    rf = [(-10, MIR)] + [(x, min(900, y)) for x, y in m3] + [(1610, MIR)]
    pr.poly("B", rf, 0.95 if not night else 1.0)
    pr.poly("R", rf, 0.35 if not night else 0.5)
    pr.poly("Y", rf, 0.25 if not night else 0.0)
    # the massif's snowy base peeking below the reflected foothills: paper, cut by ripples
    snowband = [(x, min(900, 2 * MIR - (y + 8) + 6)) for x, y in p3]
    sb = snowband + [(1610, 900), (-10, 900)]
    for k in ("B", "R", "Y"):
        pr.poly(k, [(x, y) for x, y in sb], 0.0 if k != "B" else 0.35)
    if night:
        pr.poly("R", sb, 0.4)
        pr.poly("B", sb, 0.55)
    # ripple cuts (paper lines), wider apart toward the viewer
    y = MIR + 6
    i = 0
    while y < 896:
        x0 = rng.uniform(-10, 1200)
        Lr = rng.uniform(80, 360)
        for k in ("B", "R", "Y"):
            pr.rect(k, x0, y, x0 + Lr, y + 1.4, 0.0 if not night else 0.0)
        if night:
            pr.rect("B", x0, y, x0 + Lr, y + 1.4, 0.6)
        i += 1
        y += 6 + i * 1.6
    # near bank: sedge tufts and dwarf birch in red at the sides, keeping the pond centre calm
    for (cx, cy, n) in [(60, PY + 4, 14), (190, PY + 2, 8), (1440, PY + 4, 12), (1560, PY + 30, 16)]:
        trng = random.Random(int(cx))
        for j in range(n):
            x = cx + trng.uniform(-40, 40)
            h = trng.uniform(16, 40)
            a = -math.pi / 2 + trng.uniform(-0.4, 0.4)
            pr.poly("K", [(x - 1.6, cy), (x + math.cos(a) * h, cy + math.sin(a) * h), (x + 1.6, cy)], 0.75)
        pr.ellipse("R", cx, cy - 4, 34, 8, 0.9 if not night else 0.6)
        pr.ellipse("Y", cx, cy - 4, 34, 8, 0.5 if not night else 0.0)

    # ---- a bull moose wading in the pond, with its broken reflection -------------------------
    def moose(x, base, s, mirror=False):
        f = -0.55 if mirror else 1  # a short, faint mirror (it filled the plan-line strip at the frame foot)

        def P(u, v):
            return (x + u * s, base - v * s * f)
        body = [P(-34, 30), P(-33, 40), P(-26, 46), P(-12, 47), P(4, 50), P(14, 60), P(22, 58), P(28, 48), P(28, 28),
                P(18, 23), P(-24, 23), P(-32, 26)]
        pr.poly("K", body, 1.0 if not mirror else 0.32)
        neck = [P(20, 52), P(32, 54), P(38, 46), P(28, 36)]
        pr.poly("K", neck, 1.0 if not mirror else 0.32)
        head = [P(30, 54), P(38, 53), P(50, 45), P(58, 39), P(57, 33), P(49, 34), P(40, 40), P(32, 44)]
        pr.poly("K", head, 1.0 if not mirror else 0.32)
        pr.poly("K", [P(36, 42), P(40, 40), P(38, 30), P(35, 32)], 1.0 if not mirror else 0.32)  # bell
        for lu in (-24, -15, 16, 23):
            pr.poly("K", [P(lu - 2.6, 24), P(lu + 2.6, 24), P(lu + 1.8, 0), P(lu - 1.8, 0)], 1.0 if not mirror else 0.32)
        # palmate antlers: a broad palm sweeping back and one forward, with short tines on the rims
        for ant in ([P(35, 52), P(27, 60), P(18, 66), P(20, 70), P(25, 67), P(27, 72), P(31, 66), P(34, 71), P(38, 58)],
                    [P(39, 53), P(45, 62), P(51, 70), P(54, 66), P(56, 71), P(58, 64), P(52, 58), P(44, 52)]):
            pr.poly("K", ant, 1.0 if not mirror else 0.32)
    moose(430, PY + 54, 1.5)
    moose(430, PY + 54, 1.5, mirror=True)
    # water line around its legs: paper ripple rings
    for r_ in (40, 60):
        for k in ("B", "R", "Y", "K"):
            pr.ellipse(k, 440, PY + 54, r_, 3, 0.0)
        if night:
            pr.ellipse("B", 440, PY + 54, r_, 3, 0.6)
        else:
            pr.ellipse("B", 440, PY + 54, r_ - 3, 1.6, 0.7)

    # ---- sandhill cranes flying in a loose line ------------------------------------------------
    for (cx, cy) in [(300, 380), (330, 368), (362, 360), (396, 356)]:
        pr.line("K", [(cx - 12, cy - 4), (cx, cy + 1), (cx + 12, cy - 4)], 1.4)
        pr.line("K", [(cx, cy + 1), (cx + 12, cy + 3)], 1.0)


def main():
    out, W, H, tod = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    d = sp.load("denali")
    ink = dict(INKS["night" if tod == "night" else "noon"])
    paper = ink.pop("paper")
    pr = sp.Print(W, H, ink, paper, ss=3 if W <= 1600 else 2, focus_x=d["summit"]["x"])
    scene(pr, tod, d)
    sp.save(pr.render(), out)


if __name__ == "__main__":
    main()
