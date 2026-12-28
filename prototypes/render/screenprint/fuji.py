"""Fuji from Lake Kawaguchi as a mid-century screen print.

Plates: Y (yellow), R (vermilion by day / violet by night), B (blue), K (key).
Usage: python fuji.py <out.png> <W> <H> <noon|night|dusk>
"""
import math
import random
import sys

import sp

INKS = {
    "noon": dict(paper="#FAF7F0", Y="#F1BE45", R="#E2513A", B="#3A8CCB", K="#1D2236"),
    "dusk": dict(paper="#F0DEC4", Y="#F0A848", R="#D9506A", B="#3E5FA6", K="#1B1A33"),
    "night": dict(paper="#CFC6B4", Y="#F4C04A", R="#8B6BB8", B="#2C3C7E", K="#121426"),
}


K_CONE = 1.32  # the cone is the hero: one factor in x and y about the summit's x at the forest line


def enlarge(d, k, yb):
    """Scale the ridge by one factor k about (summit x, yb): keeps the true shape, larger."""
    r = d["_ridge"]
    n = len(r)
    sx = d["summit"]["x"]
    out = []
    for i in range(n):
        x = i * 1600.0 / (n - 1)
        y0 = sp.ridge_y(r, sx + (x - sx) / k)
        out.append(yb - (yb - y0) * k)
    d["_ridge"] = out
    d["summit"] = dict(d["summit"], y=yb - (yb - d["summit"]["y"]) * k)


def scene(pr, tod, d):
    night = tod == "night"
    rng = random.Random(7)
    ridge = d["_ridge"]
    sx, sy = d["summit"]["x"], d["summit"]["y"]
    HZ = 660.0

    # ---- sky ------------------------------------------------------------------
    if night:
        pr.rect("B", 0, 0, 1600, HZ, 1.0)
        # stars: knocked out of the blue plate (paper shows), a few big four-point
        for i in range(140):
            x, y = rng.uniform(80, 1560), rng.uniform(10, 520)
            if abs(x - 1250) < 70 and abs(y - 150) < 70:
                continue
            r = rng.choice([1.1, 1.1, 1.4, 1.8])
            pr.ellipse("B", x, y, r, val=0.0)
        for (x, y) in [(980, 80), (1460, 330), (560, 420), (1120, 260)]:
            pr.poly("B", [(x, y - 9), (x + 2, y - 2), (x + 9, y), (x + 2, y + 2), (x, y + 9), (x - 2, y + 2), (x - 9, y), (x - 2, y - 2)], 0.0)
        # moon: paper disc with a warm tint
        pr.ellipse("B", 1250, 150, 46, val=0.0)
        pr.ellipse("Y", 1250, 150, 46, val=0.45)
        pr.ellipse("Y", 1235, 140, 9, val=0.75)
        pr.ellipse("Y", 1262, 165, 6, val=0.75)
    elif tod == "dusk":
        # stepped bands of overprint, no gradient: yellow low, red mid, blue high
        bands = [(0, 180, dict(B=0.8)), (180, 330, dict(B=0.22, R=0.45)), (330, 470, dict(R=0.4, Y=0.45)), (470, HZ, dict(Y=0.7, R=0.3))]
        for y0, y1, inks in bands:
            for k, v in inks.items():
                pr.rect(k, 0, y0, 1600, y1, v)
        pr.ellipse("Y", 1290, 300, 56, val=1.0)  # low sun clear of the right flank (it hid as a sliver)
        pr.ellipse("R", 1290, 300, 56, val=0.0)
        pr.ellipse("B", 1290, 300, 56, val=0.0)
    else:
        # a printed sun disc low in the right sky, sitting in the composition (no clip-art rays):
        # a yellow disc with a paper halo ring knocked out of the sky blue
        pr.rect("B", 0, 0, 1600, HZ, 0.40)
        pr.ellipse("B", 1365, 205, 64, val=0.0)
        pr.ellipse("B", 1365, 205, 54, val=0.40)
        pr.ellipse("B", 1365, 205, 46, val=0.0)
        pr.ellipse("Y", 1365, 205, 46, val=0.85)

    # clouds: flat-bottomed mid-century cumulus, knocked out to paper
    def cloud(cx, cy, w, h, ink_vals):
        shapes = [(cx - w * 0.28, cy - h * 0.35, w * 0.26, h * 0.6), (cx + w * 0.05, cy - h * 0.6, w * 0.3, h * 0.85),
                  (cx + w * 0.33, cy - h * 0.3, w * 0.22, h * 0.55)]
        for k, v in ink_vals.items():
            for (ex, ey, rx, ry) in shapes:
                pr.ellipse(k, ex, ey, rx, ry, v)
            pr.rect(k, cx - w * 0.5, cy - h * 0.4, cx + w * 0.52, cy, v)
            pr.ellipse(k, cx - w * 0.5, cy - h * 0.2, h * 0.2, h * 0.2, v)
            pr.ellipse(k, cx + w * 0.52, cy - h * 0.2, h * 0.2, h * 0.2, v)

    if not night:
        cv = {"B": 0.0, "R": 0.0, "Y": 0.0} if tod == "noon" else {"B": 0.0, "R": 0.35, "Y": 0.2}
        cloud(1330, 395, 140, 42, cv)
        cloud(250, 420, 110, 34, cv)
    else:
        cloud(1330, 395, 140, 42, {"B": 0.55})

    # ---- Fuji -------------------------------------------------------------------
    pts = sp.stylize(sp.ridge_points(ridge), 2.5)
    body = [(0, 900)] + [(x, y) for x, y in pts] + [(1600, 900)]
    pr.poly("Y", body, 0.0)  # nothing of the sky's yellow prints through the cone
    if night:
        pr.poly("R", body, 1.0)
        pr.poly("B", body, 1.0)
    else:
        pr.poly("B", body, 1.0)
        pr.poly("R", body, 0.35 if tod == "noon" else 0.55)
    # forest skirt: yellow under the blue makes green; its top is a row of rounded tree crowns
    def skirt(y_top, y_bot, r, seed):
        rr = random.Random(seed)
        top = []
        x = -20.0
        while x < 1620:
            ry = sp.ridge_y(ridge, x)
            top.append((x, max(y_top + rr.uniform(-4, 4), ry)))
            x += r
        return top, [(1620, y_bot), (-20, y_bot)]

    for (yt, val, seed) in ([(545, 0.5, 11), (592, 0.9, 12)] if not night else [(592, 0.0, 12)]):
        top, base = skirt(yt, HZ + 2, 14, seed)
        if not night:
            pr.poly("Y", top + base, val)
            for (x, y) in [p for p in top[::2] if p[1] > sp.ridge_y(ridge, p[0]) + 8]:
                pr.ellipse("Y", x, y, 9, 7, val)
        else:
            pr.poly("K", top + base, 0.3)
            for (x, y) in [p for p in top[::2] if p[1] > sp.ridge_y(ridge, p[0]) + 8]:
                pr.ellipse("K", x, y, 9, 7, 0.3)

    # light facet (the west/right flank in sun): pull red off the right half
    facet = [(sx + 6, sy + 2)] + [(x, y) for x, y in pts if x > sx + 6 and y < 548] + [(1600, 548), (sx + 120, 548)]
    if not night:
        pr.poly("R", facet, 0.12 if tod == "noon" else 0.3)

    # snow cap: paper knocked out of the mountain, lower edge as geometric gully teeth
    snow_y = 600.0 - (600.0 - 405.0) * K_CONE
    dense = sp.densify(pts, 2.0)
    top = [(x, y) for x, y in dense if y < snow_y]
    xl = min(x for x, _ in top)
    xr = max(x for x, _ in top)
    # gentle scalloped lower edge (rounded gully tongues, not spiky fingers)
    teeth = []
    n = 60
    for i in range(n + 1):
        t = i / n
        x = xr - t * (xr - xl)
        w = math.sin(t * math.pi)  # deepest tongues in the middle of the cap
        w = 0.45 + 0.55 * w  # but scalloped to the ends too (a flat stretch read as a ruled cut at the cap's sides)
        teeth.append((x, snow_y - 6 + w * (8 + 12 * abs(math.sin(t * math.pi * 7.0)) ** 0.8 + 7 * abs(math.sin(t * math.pi * 3.1 + 0.6)))))
    snow = top + teeth
    snow_vals = {"B": 0.0, "R": 0.0, "Y": 0.0} if not night else {"B": 0.0, "R": 1.0}
    if tod == "dusk":  # alpenglow: a red tint on the paper snow prints pink
        snow_vals = {"B": 0.0, "R": 0.28, "Y": 0.08}
    for k, v in snow_vals.items():
        pr.poly(k, snow, v)
    # shaded (east, left) facet of the snow: a lavender overprint (red+blue tints)
    shade = [(x, y) for x, y in top if x <= sx - 4] + [(sx - 4, sy + 1), (sx - 60, snow_y - 8)] + [p for p in teeth if p[0] < sx - 60]
    if not night:  # cool blue-grey shade on white snow (the red+blue tint printed beige-pink)
        pr.poly("B", shade, 0.22)
    else:
        pr.poly("B", shade, 0.35)
    # (the kasa cloud across the east flank was dropped: it read as a cloud pasted on the face)

    # ---- left hill with the Chureito pagoda ------------------------------------------
    hill = [(0, HZ + 4), (0, 540), (90, 528), (190, 540), (300, 566), (420, 608), (520, 642), (600, HZ + 4)]
    for k, v in ({"B": 1.0, "Y": 1.0, "R": 0.0} if not night else {"B": 1.0, "R": 1.0, "Y": 0.0}).items():
        pr.poly(k, hill, v)
    # rounded tree masses on the hill (key-plate tint shapes) and maple accents
    for i, (tx, ty, r) in enumerate([(120, 546, 26), (170, 552, 22), (250, 566, 24), (320, 584, 20), (390, 604, 22), (460, 626, 18), (60, 540, 24)]):
        if i % 2 == 1 and not night:  # autumn maples: blue knocked out so red+yellow print orange
            pr.ellipse("B", tx, ty + 4, r, r * 0.8, 0.0)
            pr.ellipse("R", tx, ty + 4, r, r * 0.8, 0.8)
        else:
            pr.ellipse("K", tx, ty + 6, r, r * 0.8, 0.3)
        pr.rect("K", tx - 1.5, ty + 4 + r * 0.6, tx + 1.5, ty + 4 + r * 0.95, 1.0)
    # pagoda: five red tiers with key roofs
    px, py = 232, 556
    if True:
        for k in ("B", "Y"):
            pr.rect(k, px - 10, py - 58, px + 10, py, 0.0)
        for t in range(5):
            yb = py - t * 11
            w = 19 - t * 2.4
            pr.rect("R", px - w * 0.55, yb - 9, px + w * 0.55, yb, 1.0)
            pr.poly("K", [(px - w, yb - 8), (px + w, yb - 8), (px + w * 0.55, yb - 12), (px - w * 0.55, yb - 12)], 1.0)
            if night:
                pr.rect("Y", px - 2, yb - 7, px + 2, yb - 2, 1.0)
        pr.line("K", [(px, py - 58), (px, py - 74)], 1.6)

    # ---- far shore town: white walls, red and slate roofs, hotels to the east -------
    pr.rect("B", 380, HZ - 6, 1600, HZ + 6, 1.0)
    if not night:
        pr.rect("Y", 380, HZ - 6, 1600, HZ + 6, 0.85)
    else:
        pr.rect("R", 380, HZ - 6, 1600, HZ + 6, 1.0)
    # clusters of houses along lanes, with tree groves and open shore between them;
    # ryokan/hotel blocks gather in the east (left) onsen cluster
    clusters = [(470, 7, True), (735, 4, False), (930, 6, False), (1215, 5, False), (1430, 3, False)]
    items = []
    for cx0, n, hotels in clusters:
        x = cx0
        for j in range(n):
            if hotels and j in (1, 3, 4):
                w, h = rng.uniform(26, 40) * 1.2, rng.uniform(28, 42) * 1.2
                items.append((x, w, h, "hotel"))
            else:
                w, h = rng.uniform(12, 18) * 1.3, rng.uniform(9, 15) * 1.3  # (houses read small at 1280 px)
                items.append((x, w, h, "house"))
            x += w + rng.uniform(1, 5)
        # a grove after the cluster
        for t in range(rng.randint(2, 4)):
            items.append((x + 8 + t * 13, 0, rng.uniform(8, 12), "tree"))
    for x, w, h, kind in items:
        y0 = HZ + 3
        if kind == "tree":  # autumn maple / ginkgo groves between the clusters (red or gold)
            r = h
            for k in ("B", "R", "Y", "K"):
                pr.ellipse(k, x, y0 - r, r * 0.8, r, 0.0)
            if night:
                pr.ellipse("B", x, y0 - r, r * 0.8, r, 1.0)
                pr.ellipse("R", x, y0 - r, r * 0.8, r, 0.8)
            else:
                pr.ellipse("Y", x, y0 - r, r * 0.8, r, 1.0)
                pr.ellipse("R", x, y0 - r, r * 0.8, r, 0.85 if int(x) % 3 else 0.25)
            continue
        for k in ("B", "R", "Y"):
            pr.rect(k, x, y0 - h, x + w, y0, 0.0)
        if night:
            pr.rect("B", x, y0 - h, x + w, y0, 0.75)
            pr.rect("R", x, y0 - h, x + w, y0, 0.5)
        if kind == "house":
            roof_ink = "R" if rng.random() < 0.55 else "K"
            pr.poly(roof_ink if not night else "K", [(x - 2, y0 - h), (x + w + 2, y0 - h), (x + w * 0.5, y0 - h - 6)], 1.0)
            if night and rng.random() < 0.75:
                pr.rect("Y", x + w * 0.25, y0 - h + 3, x + w * 0.65, y0 - h + 8, 1.0)
            elif not night:
                pr.rect("K", x + w * 0.4, y0 - h + 3, x + w * 0.6, y0 - h + 6, 1.0)
        else:
            pr.rect("K", x - 1, y0 - h - 3, x + w + 1, y0 - h, 1.0)
            for r_ in range(int(h // 7)):
                for c_ in range(int(w // 7)):
                    lit = (not night) or rng.random() < 0.55
                    ink = "K" if not night else "Y"
                    if lit:
                        pr.rect(ink, x + 3 + c_ * 7, y0 - h + 4 + r_ * 7, x + 6 + c_ * 7, y0 - h + 7 + r_ * 7, 1.0)

    # ---- lake ------------------------------------------------------------------------
    LB = 790.0
    lake = [(0, HZ + 4), (1600, HZ + 4), (1600, LB), (0, LB)]
    for k in ("R", "Y", "K"):
        pr.poly(k, lake, 0.0)
    pr.poly("B", lake, 0.55 if not night else 0.95)
    if night:  # the open water mirrors the night sky (a pale lake read as a light band at the corners)
        pr.poly("R", lake, 0.4)
    # partial mirror of the cone, squashed (a far peak's mirror must fit the lake): dark body, then the
    # snow cap's mirror near the bank, cut by the bank and the ripple lines
    Q = 0.3

    def mir(p):
        return [(x, HZ + 4 + (HZ - y) * Q) for x, y in p]
    refl = [(0, HZ + 4)] + [(x, min(LB, max(HZ + 4, y))) for x, y in mir(pts)] + [(1600, HZ + 4)]
    pr.poly("B", refl, 0.85 if not night else 1.0)
    if night:
        pr.poly("R", refl, 0.85)
    else:
        pr.poly("R", refl, 0.25)
    msnow = [(x, min(LB, y)) for x, y in mir(snow)]
    pr.poly("R", msnow, (0.25 if tod == "dusk" else 0.0) if not night else 0.55)
    pr.poly("B", msnow, 0.3 if not night else 0.6)
    # the forest skirt's mirror under the far shore: a dark green strip with a crowned lower edge
    fr = random.Random(12)
    edge = []
    x = -20.0
    while x < 1620:
        edge.append((x, HZ + 4 + (HZ - 592 + fr.uniform(-3, 3)) * Q * 1.3))
        x += 14
    skm = [(-20, HZ + 4)] + edge + [(1620, HZ + 4)]
    if not night:
        pr.poly("Y", skm, 0.7)
        pr.poly("B", skm, 0.9)
    else:
        pr.poly("K", skm, 0.3)
    # ripple cuts (paper lines) across the lake
    for i in range(18):
        y = HZ + 12 + i * 7
        if y > LB - 6:
            break
        x0 = rng.uniform(100, 1300)
        L = rng.uniform(60, 260)
        for k in ("B", "R", "Y"):
            pr.rect(k, x0, y, x0 + L, y + 1.6, 0.0 if not night else 0.4)
    if night:  # moon path: one continuous tapering streak with broken edges, plus sparse glints
        mrng = random.Random(77)
        top, bot = HZ + 8, LB - 16
        left, right = [], []
        y = top
        while y <= bot:
            t = (y - top) / (bot - top)
            hw = 0.8 + 2.6 * t  # a thin core, narrow at the far shore, wider toward the viewer
            j = 0.8 + 2.4 * t
            left.append((1250 - hw - mrng.uniform(0, j), y))
            right.append((1250 + hw + mrng.uniform(0, j), y))
            y += mrng.uniform(2.5, 6)
        path = left + right[::-1]
        pr.poly("B", path, 0.0)
        pr.poly("R", path, 0.0)
        pr.poly("Y", path, 0.45)
        for i in range(16):  # sparse thin glints scattered wide about the core (no stacked ladder rungs)
            t = mrng.random() ** 0.8
            gy = top + 4 + t * (bot - top - 8)
            gx = 1250 + mrng.choice([-1, 1]) * (8 + abs(mrng.gauss(0, 10 + 34 * t)))
            gw = mrng.uniform(2, 4 + 9 * t)
            pr.rect("B", gx - gw, gy, gx + gw, gy + 1.5, 0.0)
            pr.rect("R", gx - gw, gy, gx + gw, gy + 1.5, 0.0)
            pr.rect("Y", gx - gw, gy, gx + gw, gy + 1.5, 0.7)
    # torii in the water (east shore shrine gate), with its broken reflection
    tx, tb = 1110, 742
    gate_ink = "R"
    if not night:  # knock the lake blue out under the gate so it prints vermilion, not brown
        for (a0, b0, a1, b1) in [(tx - 30, tb - 70, tx - 23, tb), (tx + 23, tb - 70, tx + 30, tb), (tx - 34, tb - 58, tx + 34, tb - 53)]:
            pr.rect("B", a0, b0, a1, b1, 0.0)
        pr.poly("B", [(tx - 46, tb - 74), (tx + 46, tb - 74), (tx + 40, tb - 66), (tx - 40, tb - 66)], 0.0)
    for k, v in ({"R": 1.0, "Y": 0.35} if not night else {"K": 1.0}).items():
        pr.rect(k, tx - 30, tb - 70, tx - 23, tb, v)
        pr.rect(k, tx + 23, tb - 70, tx + 30, tb, v)
        pr.rect(k, tx - 34, tb - 58, tx + 34, tb - 53, v)
        pr.poly(k, [(tx - 46, tb - 74), (tx + 46, tb - 74), (tx + 40, tb - 66), (tx - 40, tb - 66)], v)
    pr.poly("K", [(tx - 46, tb - 80), (tx + 46, tb - 80), (tx + 48, tb - 74), (tx - 48, tb - 74)], 1.0)
    for i in range(4):
        yy = tb + 4 + i * 7
        for xx in (tx - 27, tx + 27):
            pr.rect("R" if not night else "K", xx - 3.5, yy, xx + 3.5, yy + 4, 0.6)
    # rowing boat with a fisherman (key plate)
    bx, by = 560, 728
    pr.poly("K", [(bx - 40, by - 8), (bx + 44, by - 8), (bx + 32, by + 2), (bx - 30, by + 2)], 1.0)
    pr.rect("R", bx - 34, by - 8, bx + 38, by - 5, 1.0 if not night else 0.0)
    pr.ellipse("K", bx + 6, by - 30, 5)
    pr.poly("K", [(bx, by - 24), (bx + 12, by - 24), (bx + 14, by - 8), (bx - 2, by - 8)], 1.0)
    pr.poly("Y" if not night else "K", [(bx - 4, by - 32), (bx + 16, by - 32), (bx + 6, by - 42)], 1.0)  # straw hat
    pr.line("K", [(bx + 12, by - 20), (bx + 70, by - 52)], 1.4)
    pr.line("K", [(bx + 70, by - 52), (bx + 74, by + 4)], 0.8)
    if night:
        pr.ellipse("Y", bx - 34, by - 18, 5, 6, 1.0)  # boat lantern
        pr.line("K", [(bx - 34, by - 8), (bx - 34, by - 12)], 1.2)
        for i in range(4):
            pr.rect("Y", bx - 40 + i, by + 6 + i * 6, bx - 28 - i, by + 8 + i * 6, 1.0)
    # swan pedal boat, far
    for (fbx, fby, fs) in [(790, 676, 0.45), (1300, 682, 0.5), (420, 700, 0.55)]:  # far rowboats with one rower
        pr.poly("K", [(fbx - 30 * fs, fby - 6 * fs), (fbx + 32 * fs, fby - 6 * fs), (fbx + 24 * fs, fby + 2 * fs), (fbx - 22 * fs, fby + 2 * fs)], 1.0)
        pr.ellipse("K", fbx, fby - 22 * fs, 4.5 * fs)
        pr.poly("K", [(fbx - 5 * fs, fby - 17 * fs), (fbx + 5 * fs, fby - 17 * fs), (fbx + 6 * fs, fby - 6 * fs), (fbx - 6 * fs, fby - 6 * fs)], 1.0)
        pr.line("K", [(fbx - 26 * fs, fby + 4 * fs), (fbx + 20 * fs, fby - 14 * fs)], 1.2)
        if night:
            pr.ellipse("Y", fbx + 20 * fs, fby - 12 * fs, 3.2, 3.2, 1.0)
    sbx, sby = 860, 688
    pr.ellipse("B", sbx, sby, 10, 5, 0.0)
    pr.ellipse("R" if night else "K", sbx, sby, 10, 5, 0.2 if not night else 0.0)
    pr.line("K", [(sbx + 7, sby - 2), (sbx + 9, sby - 14), (sbx + 13, sby - 14)], 1.4)

    # ---- near shore: ochre bank, lavender rows, pampas, a red maple, stone lantern -------
    bank = [(0, LB - 6), (300, LB - 12), (700, LB - 4), (1100, LB - 8), (1600, LB - 14), (1600, 900), (0, 900)]
    for k, v in ({"Y": 1.0, "B": 0.45, "R": 0.15} if not night else {"B": 1.0, "R": 0.7, "K": 0.15}).items():
        pr.poly(k, bank, v)
    # depth: darker grassy knolls in both near corners (a third bank value), the middle of the foot stays calm
    for knoll in ([(-10, 788), (110, 780), (230, 788), (300, 830), (340, 900), (-10, 900)],
                  [(1230, 900), (1290, 820), (1380, 790), (1500, 780), (1610, 778), (1610, 900)]):
        pr.poly("K", knoll, 0.22 if not night else 0.35)
    # lavender rows (violet = blue+red tints) receding along the bank: uneven lengths and gaps (an even row of
    # slabs read as a dashed road marking at night)
    # (lavender rows dropped: at app size, as slabs, pills or bead rows, they read as a dashed line on the bank)
    for (x0, w) in []:
        inks_ = {}
        for k, v in inks_.items():
            for j, bx_ in enumerate(range(int(x0 + 5), int(x0 + w - 3), 12)):  # separate domed lavender bushes
                pr.ellipse(k, bx_, LB + 10 - (j % 2), 5.0, 6.5, v)
    # pampas grass (susuki): key stems, plumes as ochre/paper leaves (yellow alone, blue knocked out)
    def susuki(cx, base, hgt, n, seed):
        r = random.Random(seed)
        for j in range(n):
            a = -math.pi / 2 + r.uniform(-0.55, 0.55)
            L = hgt * r.uniform(0.7, 1.0)
            tipx, tipy = cx + math.cos(a) * L, base + math.sin(a) * L
            bend = 0.18 * L * (1 if a > -math.pi / 2 else -1)
            midx, midy = (cx + tipx) / 2 + bend * 0.5, (base + tipy) / 2
            pr.line("K", [(cx, base), (midx, midy), (tipx, tipy)], 1.5)
            # plume: a feather leaf
            dx, dy = tipx - midx, tipy - midy
            nn = math.hypot(dx, dy) or 1
            ux, uy = dx / nn, dy / nn
            px_, py_ = -uy, ux
            plume = [(tipx + ux * 26, tipy + uy * 26), (tipx + px_ * 6 + ux * 8, tipy + py_ * 6 + uy * 8),
                     (tipx - ux * 6, tipy - uy * 6), (tipx - px_ * 6 + ux * 8, tipy - py_ * 6 + uy * 8)]
            for k, v in ({"B": 0.0, "R": 0.0, "Y": 0.55, "K": 0.0} if not night else {"B": 0.0, "R": 1.0, "K": 0.0}).items():
                pr.poly(k, plume, v)
        # leaf blades
        for j in range(n + 3):
            a = -math.pi / 2 + r.uniform(-1.1, 1.1)
            L = hgt * r.uniform(0.35, 0.6)
            pr.poly("K", [(cx - 2, base), (cx + math.cos(a) * L, base + math.sin(a) * L), (cx + 2, base)], 0.85)

    for (cx, hgt, n, seed) in [(140, 120, 8, 1), (215, 90, 6, 2), (880, 80, 5, 3), (1010, 96, 7, 4)]:
        susuki(cx, LB + 22, hgt, n, seed)
    # stone lantern (toro) by the water: key silhouette, lit at night
    lx, lb = 330, LB + 20
    pr.rect("K", lx - 4, lb - 30, lx + 4, lb, 1.0)
    pr.rect("K", lx - 12, lb - 4, lx + 12, lb, 1.0)
    pr.rect("K", lx - 9, lb - 44, lx + 9, lb - 30, 1.0)
    pr.poly("K", [(lx - 18, lb - 44), (lx + 18, lb - 44), (lx, lb - 58)], 1.0)
    pr.ellipse("K", lx, lb - 60, 3)
    pr.rect("K", lx - 5, lb - 41, lx + 5, lb - 33, 0.0)
    pr.rect("Y", lx - 5, lb - 41, lx + 5, lb - 33, 1.0 if night else 0.6)
    # Japanese maple at the right edge: key trunk and branches, layered flat canopies
    mx, mb = 1470, LB + 24
    # layered flat tiers, each fed by a key branch from the trunk
    canopy = [(1395, 560, 85, 28), (1500, 515, 100, 30), (1430, 470, 75, 24), (1545, 590, 75, 24), (1360, 615, 62, 20), (1555, 455, 62, 22)]
    for (cx, cy, rx, ry) in canopy:
        for k, v in ({"R": 1.0, "Y": 0.85, "B": 0.0} if not night else {"R": 1.0, "B": 0.55, "Y": 0.0}).items():
            pr.ellipse(k, cx, cy, rx, ry, v)
            pr.ellipse(k, cx - rx * 0.35, cy - ry * 0.55, rx * 0.5, ry * 0.7, v)
            pr.ellipse(k, cx + rx * 0.3, cy - ry * 0.45, rx * 0.45, ry * 0.6, v)
    for (cx, cy, rx, ry) in canopy[1::2]:  # deeper crimson under-tier
        pr.ellipse("Y" if not night else "K", cx + 10, cy + ry * 0.35, rx * 0.8, ry * 0.45, 0.3 if not night else 0.35)
    pr.poly("K", [(mx - 9, mb), (mx - 5, 600), (mx + 3, 600), (mx + 9, mb)], 1.0)
    for (a, b) in [((mx - 6, 660), (1395, 566)), ((mx - 3, 610), (1500, 522)), ((mx - 4, 600), (1430, 476)), ((mx + 4, 640), (1545, 596)),
                   ((1395, 566), (1360, 618)), ((1500, 522), (1555, 460))]:
        pr.line("K", [a, b], 3.4)
    # a few falling leaves
    for i in range(10):
        x, y = rng.uniform(1240, 1600), rng.uniform(640, 800)
        pr.poly("R" if not night else "K", [(x, y - 4), (x + 4, y), (x, y + 4), (x - 4, y)], 1.0 if not night else 0.6)
    # strollers on the promenade (key)
    for (px_, s_) in [(640, 1.0), (668, 0.9)]:
        b = LB + 22
        pr.ellipse("K", px_, b - 30 * s_, 4.5 * s_)
        pr.poly("K", [(px_ - 6 * s_, b - 24 * s_), (px_ + 6 * s_, b - 24 * s_), (px_ + 8 * s_, b - 6 * s_), (px_ - 8 * s_, b - 6 * s_)], 1.0)
        pr.rect("K", px_ - 5 * s_, b - 6 * s_, px_ - 2 * s_, b, 1.0)
        pr.rect("K", px_ + 2 * s_, b - 6 * s_, px_ + 5 * s_, b, 1.0)
    pr.poly("R", [(632, LB - 6), (648, LB - 6), (640, LB - 16)], 0.0)
    # parasol over the strollers
    pr.poly("R" if not night else "Y", [(620, LB - 6), (662, LB - 6), (641, LB - 20)], 1.0)
    pr.line("K", [(641, LB - 20), (641, LB - 4)], 1.0)
    # the calm foot: a single flat band of the bank, nothing else below LB+30


def main():
    out, W, H, tod = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    d = sp.load("fuji")
    enlarge(d, K_CONE, 600.0)
    ink = dict(INKS[tod])
    paper = ink.pop("paper")
    ss = 3 if W <= 1600 else 2
    pr = sp.Print(W, H, ink, paper, ss=ss)  # (a summit-at-55% focus cut the maple and sun at the right edge)
    scene(pr, tod, d)
    sp.save(pr.render(), out)


if __name__ == "__main__":
    main()
