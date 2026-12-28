"""Aoraki / Mount Cook and Mount Tasman from Lake Matheson, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python aoraki.py
References: references/aoraki/notes.md; ref-1/ref-2 (two white summits close together, Tasman a sharp pyramid on the
left, Aoraki's long tilted ridge with its high point at the right end; the snow a narrow band above blue-grey rock;
a dark bush-clad foothill on the left and the forest wall rising on the right make a V around the peaks; a dark
tannin lake mirrors it all), ref-3/ref-5 (harakeke flax fans at the water), ref-6 (kahikatea: tall straight
trunk, small dark crown in clumps).
The Divide is the data ridge (layer 2) at 0.8x vertical about the waterline so its mirror fits in the frame.
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, mirror, stars, render_all, cloud_mass)
from everest import facets

PEAK = load_peak("aoraki")
WATER = 560.0
WY = PEAK["water"]["y"]


def ymap(y):
    return WATER + (y - WY) * 0.8


# c4 poster framing: the Divide drawn 1.35x about Aoraki's summit (same proportions), Aoraki at ~59% width, Tasman
# at ~24%, so the snow peaks are the focus instead of a thin strip over the foothills (a lead fault on Rainier)
# c5 (lead fault: the peaks were a thin band, foothills and forest two thirds of the frame): 1.7x about the summit,
# and the foothills and forest wall pressed lower, so the snow and rock of the Divide fill the upper half.
XS, X0, DX, Y0 = 1.7, 950.0, 820.0, 150.0


def dxm(x):
    return X0 + (x - DX) * XS


def dym(y):
    return Y0 + (y - 232.0) * 0.8 * XS


def _div_raw(raw, tol):
    return [(dxm(x), y) for x, y in ridge_pts(raw, dym, tol=tol)]


_R = PEAK["layers"][2]["ridge"]
SXA = min(_div_raw(_R, 1.0), key=lambda p: p[1])[0]
FOOT = 470.0


def focal(x, y):
    """c7 (auditor set11: 'a full-width jagged wall with no focal summit'): heights above the Divide's foot are
    scaled by a bell about Aoraki's summit (1.12x there, 0.8x on the far wings), so Aoraki stands clear as the one
    focal peak and Tasman and the outer Divide step down from it (poster licence, recorded)."""
    f = 0.8 + 0.32 * math.exp(-((x - SXA) / 430.0) ** 2)
    return FOOT - (FOOT - y) * f


def div_pts(raw, tol):
    return [(x, focal(x, y)) for x, y in _div_raw(raw, tol)]


# c9 (auditor set12 + lead: 'a single central pyramid; the Lake Matheson view shows Tasman left and Aoraki right with
# its long tilted summit ridge'): the Divide is hand-traced from ref-1/ref-2 (ref px -> frame) instead of the scaled
# data ridge. Tasman a sharp pyramid at ~40% width; a col; Aoraki's long summit ridge rising gently to the right over
# Low and Middle Peak to High Peak (~63% width, the highest point) and dropping steeply to the right; lower Divide
# peaks (Lendenfeld, Dampier, La Perouse) stepping down on the wings.
DIV = [(-10, 282), (100, 272), (200, 262), (300, 252), (380, 240), (430, 222), (462, 212), (500, 226), (540, 214),
       (566, 196), (600, 168), (622, 152), (640, 138), (656, 150), (680, 170), (712, 194), (748, 210), (782, 216),
       (812, 200), (846, 176), (876, 152), (900, 140), (928, 146), (958, 126), (982, 130), (1010, 112), (1034, 136),
       (1060, 162), (1100, 196), (1140, 210), (1176, 202), (1206, 196), (1236, 214), (1280, 226), (1340, 232),
       (1400, 248), (1480, 256), (1610, 266)]
# G-s1 c4 (balance-c3 sev 2: "the peaks are a thin strip in the top quarter"): the traced Divide 1.15x taller
# about its foot (same proportions vertically, the summits rise; the foothill V is unchanged)
DIV = [(x, 470 - (470 - y) * (1.0 + 0.15 * min(1.0, max(0.0, (x - 300) / 260)))) for x, y in DIV]  # full 1.15 from Tasman right; the title-box end unchanged


def div_y(x):
    for (xa, ya), (xb, yb) in zip(DIV, DIV[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
    return DIV[-1][1]


PAL = {
    "noon": dict(
        sky=[(0, "#2a5ca8"), (0.6, "#6fa2d4"), (1, "#cfe0ea")],
        snow="#fbfaf4", snow_shade="#b6c2de", rock="#5e6a88", rock2="#4a5474", hill="#3a6658", hill2="#2c5446",
        forest="#2a5634", forest2="#204528", canopy="#2f5236", kahi="#173020", lake=[(0, "#2a3436"), (1, "#141a1c")],
        tint="#2a2418", tint_a=0.38, streak="#9fb8c8", flax="#3e5a2a", flax2="#2a4220", stalk="#3a2a22",
        cloud="#fbfaf6", cloud_under="#c8d2e2", light="right", moon=None),
    "night": dict(  # c3: land lifted into 3 value steps (was 1 step, black share 0.75)
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3a3c7c")],
        snow="#d4daf6", snow_shade="#878fc6", rock="#33366e", rock2="#272a5c", hill="#34387c", hill2="#2d3172",
        forest="#15183e", forest2="#111434", canopy="#1c1f4c", kahi="#10122e", lake=[(0, "#23275e"), (1, "#161a46")],
        tint="#0e1030", tint_a=0.45, streak="#f2e2ac", flax="#232860", flax2="#1a1e4c", stalk="#141634",
        cloud="#8e94cc", cloud_under="#5c629e", light="right", moon=(1430, 176)),  # c10: lower and right so its lake disc sits clear of the bottom edge
    "dawn": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        snow="#ffd4c0", snow_shade="#a898cc", rock="#6c5274", rock2="#56405e", hill="#3e3858", hill2="#322e4c",
        forest="#1e1e30", forest2="#171726", canopy="#28283c", kahi="#121220", lake=[(0, "#3a2e44"), (1, "#16141e")],
        tint="#2a1e26", tint_a=0.36, streak="#ffd8aa", flax="#3a3a2e", flax2="#2a2a24", stalk="#2a1a1e",
        cloud="#ffd6b8", cloud_under="#c08ea4", light="right", moon=None),
}


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    mark = s.mark()  # the lake mirrors the sky too (ref-1: blue sky in the water under the peaks)
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if c["moon"]:
        moon = c["moon"]
        stars(s, random.Random(37), 240, 400, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70 or __import__("galib").in_title(x, y))
        __import__("galib").glow(s, *moon, 120, "#c9c3ef", 0.35)
        s.circle(*moon, 42, "#fbf3d6")
    lt = c["light"]

    # ---- the Main Divide (layer 2): blue-grey greywacke with a narrow snow band on the high peaks only
    base = 470
    dd = path(DIV + [(1610, base), (-10, base)])
    s.p(dd, c["rock"])
    dc = s.clip(dd)
    s.add(f'<g clip-path="url(#{dc})">')
    facets(s, DIV, base, c["rock2"], lt, lean=0.3)

    def env(x):  # the snow fades out toward both frame ends (dark rock and bush there, notes fault 1)
        a = min(1.0, max(0.0, (x - 170) / 200))
        b = min(1.0, max(0.0, (1480 - x) / 260))
        return (a * a * (3 - 2 * a)) * (b * b * (3 - 2 * b))
    r2 = random.Random(11)
    top, bot = [], []
    x = -10.0
    while x <= 1612:
        crest = div_y(x)
        depth = max(0.0, 272 - crest) * (0.6 + 0.16 * math.sin(x / 83.0) + 0.08 * math.sin(x / 31.0 + 1.3)) * env(x)
        top.append((x, crest - 6))
        bot.append((x, crest + depth))
        x += r2.uniform(30, 46)
    # ragged lower edge: couloir tongues (down) and rock ribs (up) of varied width, cosine-wide (>= 15 px)
    edge = []
    for k, (x, y) in enumerate(bot):
        d = y - div_y(x)
        u = r2.random()
        if d > 24 and u < 0.3:  # blunt couloir tongue (angular trapezoid: pointed tongues read as icicles)
            dd = d * r2.uniform(0.25, 0.45)  # kept within +-15 px of its sample so neighbours never cross (holes)
            edge += [(x - 15, y), (x - 8, y + dd), (x + 6, y + dd * 0.85), (x + 13, y)]
        elif d > 24 and u < 0.42:  # rock rib pushing up into the snow, flat-shouldered
            dd = d * r2.uniform(0.15, 0.25)
            edge += [(x - 15, y), (x - 6, y - dd), (x + 5, y - dd * 0.8), (x + 13, y)]
        else:
            edge.append((x, y))
    # c9: the snow's top follows the traced crest vertex by vertex (sampling it cut the sharp summits and left
    # dark rock tips showing above the snow)
    top = [(x, y - 2) for x, y in DIV]
    snow = path(top + edge[::-1])
    s.p(snow, c["snow"])
    sc = s.clip(snow)
    s.add(f'<g clip-path="url(#{sc})">')
    facets(s, DIV, base, c["snow_shade"], lt, lean=0.3)
    s.add("</g>")
    s.add("</g>")

    # ---- the bush-clad foothills: a big dark mass on the left falling into the V under the peaks, rising
    # again on the right (ref-1, ref-2)
    FL = 75  # c5: foothills lowered so the Divide's rock shows to its foot
    # c9: the V of ref-1/ref-2: a big dark bush-clad foothill high on the left (nearly as high as the snow peaks),
    # falling into the V under Tasman and Aoraki, rising again to the right, so the low Divide wings hide behind it
    fh = [(-10, 176), (80, 170), (170, 186), (270, 222), (380, 272), (500, 326), (620, 366), (740, 382), (860, 384),
          (980, 372), (1100, 348), (1220, 316), (1340, 284), (1460, 258), (1610, 240)]
    fd = smooth_path(fh, close=False) + f" L1610,{WATER + 2} L-10,{WATER + 2} Z"
    s.p(fd, c["hill"])
    fcl = s.clip(fd)
    s.add(f'<g clip-path="url(#{fcl})">')
    # c9: the big left hill's west flank in shade (light from the right), one clean edge from its top down a spur
    s.p(path([(80, 168), (-20, 160), (-20, WATER + 2), (120, WATER + 2), (150, 420), (118, 300), (96, 220)]),
        c["hill2"])
    # nearer spurs: a second, lower foothill ridge on each side in the shadow tone (layered depth, no lens shapes)
    for pts_ in [[(-10, 318 + FL), (140, 306 + FL), (320, 334 + FL), (470, 384 + FL * 0.6), (600, 440 + FL * 0.3), (700, WATER + 2)],
                 [(1610, 322 + FL), (1460, 318 + FL), (1300, 344 + FL), (1160, 390 + FL * 0.6), (1040, 440 + FL * 0.3), (940, WATER + 2)]]:
        s.p(smooth_path(pts_, close=False) + f" L{pts_[-1][0]},{WATER + 2} L{pts_[0][0]},{WATER + 2} Z", c["hill2"])
    # (c4 tried: two shade spurs on the right foothill from mid-slope; read as dark fingers pointing up, removed)
    s.add("</g>")
    # G-s1 c4 (sparsest of the set): the bush on the right foothill's crest as groups of rounded crowns standing
    # on the skyline against the Divide's rock, a lit cap on each (light from the right); the left hill stays calm
    hl = dict(noon="#4e8068", dawn="#4a4466", night="#3e4488")[mode]
    cg_ = random.Random(61)

    def fh_y(x):
        for (xa, ya), (xb, yb_) in zip(fh, fh[1:]):
            if xa <= x <= xb:
                return ya + (yb_ - ya) * (x - xa) / max(1e-6, xb - xa)
        return fh[-1][1]
    x = 900.0
    while x < 1600:
        for k in range(cg_.randint(3, 6)):
            xx = x + k * cg_.uniform(14, 20)
            r = cg_.uniform(9, 14)
            cy_ = fh_y(xx) + r * 0.2
            pts_ = []
            for j in range(9):
                a = math.pi + math.pi * j / 8
                rr = r * cg_.uniform(0.85, 1.08)
                pts_.append((xx + rr * math.cos(a) * 1.1, cy_ + rr * math.sin(a)))
            pts_ += [(xx + r * 1.1, cy_ + r * 0.9), (xx - r * 1.1, cy_ + r * 0.9)]
            s.p(path(pts_), c["hill"])
            s.p(path([p for p in pts_[:9] if p[0] > xx - r * 0.1] + [(xx + r * 1.05, cy_ - r * 0.1), (xx + r * 0.15, cy_ - r * 0.2)]), hl)
        x += cg_.uniform(150, 230)
    # (no mist lens: at this size a thin white wisp in the V read as a floating disc)

    # ---- the far-shore forest wall (layer 3, rising to the right): rounded podocarp canopy, emergent kahikatea
    near = ridge_pts(PEAK["layers"][3]["ridge"], lambda y: WATER - (WY - y) * 0.62, tol=3.0)

    def near_y(x):
        for (xa, ya), (xb, yb) in zip(near, near[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return near[-1][1]
    fr = random.Random(5)
    # emergent kahikatea first (their feet hide in the canopy drawn over them): narrow columns of stacked clumps in
    # loose groups, varied heights, taller on the nearer right-hand wall
    groups = [(40, 4), (170, 2), (430, 3), (700, 2), (930, 5), (1240, 4), (1480, 6)]
    for (gx, n) in groups:
        for k in range(n):
            x = gx + fr.uniform(-45, 45)
            yb = near_y(x) + 30
            h = fr.uniform(45, 85) * (1.0 + max(0.0, (x - 900) / 1500))
            wid = fr.uniform(8, 13)
            pts_l, pts_r = [], []
            nn = 6
            for j in range(nn + 1):
                t = j / nn
                yy = yb - h * t
                bump = wid * (0.5 + 0.5 * math.sin(math.pi * min(1, 0.35 + t * 0.75))) * fr.uniform(0.7, 1.2)
                pts_l.append((x - bump, yy))
                pts_r.append((x + bump * fr.uniform(0.8, 1.1), yy))
            s.p(smooth_path(pts_l + [(x, yb - h - wid * 0.8)] + pts_r[::-1]), c["kahi"])
            # G-s1 c4: the lit (right) half of each kahikatea column
            s.p(smooth_path([(x + wid * 0.1, yb)] + [(px_ + (x - px_) * 0.0, py_) for px_, py_ in pts_r[1:]] +
                            [(x, yb - h - wid * 0.8), (x + wid * 0.15, yb - h * 0.6)]),
                dict(noon="#2c5034", dawn="#2a2436", night="#1e2250")[mode])
    for (dy, col, amp, seed) in [(0, "forest", 16, 5), (40, "forest2", 10, 6)]:
        g = random.Random(seed)
        top = []
        x = -10.0
        while x < 1620:
            yb = near_y(x) + dy + (WATER - 8 - near_y(x) - dy) * (0.0 if dy == 0 else 0.45)
            top.append((x, yb - g.uniform(0, amp)))
            x += g.uniform(16, 34)
        s.p(smooth_path(top, close=False) + f" L1620,{WATER + 2} L-10,{WATER + 2} Z", c[col])
    # (lit canopy lenses were dropped: they read as floating lily pads)
    s.rect(0, WATER - 3, W, 5, c["forest2"])
    # G-s1 c4 (balance -0.74, the set's sparsest; balance-c3: forest a flat slab): the far-shore podocarp wall as
    # STANDS with lit and shaded sides: kahikatea crown clumps and drooping rimu cones grouped along the shore
    # with gaps of plain canopy between them; light from the right, a slanted terminator on every crown.
    T = dict(noon=dict(lit="#3f7444", rimu="#24482c", rimu_lit="#3a6a3e", kahi_lit="#2c5034"),
             dawn=dict(lit="#3a3446", rimu="#1c1c2c", rimu_lit="#4a3c4a", kahi_lit="#2a2436"),
             night=dict(lit="#2a2e62", rimu="#13163a", rimu_lit="#262a5a", kahi_lit="#1e2250"))[mode]
    tg = random.Random(44)

    def crown(cx, cy, r, base_col, lit_col, foot=None):
        n = 11
        pts_ = []
        for j in range(n):
            a = math.pi + math.pi * j / (n - 1)
            rr = r * tg.uniform(0.82, 1.08)
            pts_.append((cx + rr * math.cos(a) * 1.15, cy + rr * math.sin(a)))
        fy = max(cy + r * 0.5, foot) if foot else cy + r * 0.5  # shore stands: the foot runs down to the shore
        fl_ = 1.1 if not foot else 1.9  # shore stands flare to a wide foot (vertical sides read as hedge blocks)
        pts_ += [(cx + r * 1.15, cy + r * 0.3), (cx + r * fl_, fy), (cx - r * fl_, fy), (cx - r * 1.15, cy + r * 0.3)]
        s.p(path(pts_), base_col)
        # lit: the upper-right of the crown, cut by a slanted terminator
        lit = [p for p in pts_[:n] if p[0] > cx - r * 0.15] + [(cx + r * 1.1, cy + r * 0.2), (cx + r * 0.2, cy + r * 0.05)]
        s.p(path(lit), lit_col)

    def rimu(cx, yb, h):
        # weeping cone: a narrow drooping crown, ragged tiers, lit on the right
        w = h * 0.28
        left_, right_ = [], []
        for j in range(5):
            t = j / 4
            yy = yb - h * (1 - t)
            ww = w * (0.25 + 0.75 * t) * tg.uniform(0.85, 1.1)
            left_.append((cx - ww, yy + 4))
            right_.append((cx + ww, yy + 4))
        body = [(cx, yb - h - 4)] + right_ + [(cx + w * 0.6, yb + 6), (cx - w * 0.6, yb + 6)] + left_[::-1]
        s.p(path(body), T["rimu"])
        s.p(path([(cx, yb - h - 4)] + right_ + [(cx + w * 0.5, yb + 6), (cx + w * 0.08, yb - h * 0.35)]), T["rimu_lit"])

    for (gx, n, kind) in [(90, 4, "crown"), (330, 3, "rimu"), (560, 5, "crown"), (820, 3, "rimu"),
                          (1010, 4, "crown"), (1200, 4, "rimu"), (1380, 5, "crown")]:
        for k in range(n):
            x = gx + k * tg.uniform(30, 44) + tg.uniform(-6, 6)
            yb = near_y(x) + 18
            if kind == "crown":
                r = tg.uniform(22, 32) * (1.0 + max(0.0, (x - 900) / 1800))
                crown(x, yb - r * 0.35, r, T["rimu"], T["lit"], foot=WATER - 2)
            else:
                rimu(x, yb, tg.uniform(42, 62) * (1.0 + max(0.0, (x - 900) / 1800)))
    # bush stands along the two near spur crests (rata/kamahi canopy as bumps with lit tops), in loose groups
    for sp in [[(-10, 393), (140, 381), (320, 409), (470, 429), (600, 462)],
               [(1610, 397), (1460, 393), (1300, 419), (1160, 435), (1040, 462)]]:
        def sp_y(x, sp=sp):
            q = sorted(sp)
            for (xa, ya), (xb, yb_) in zip(q, q[1:]):
                if xa <= x <= xb:
                    return ya + (yb_ - ya) * (x - xa) / max(1e-6, xb - xa)
            return q[-1][1]
        xs_ = sorted(p[0] for p in sp)
        x = xs_[0] + 20
        while x < xs_[-1] - 30:
            for k in range(tg.randint(2, 4)):
                xx = x + k * tg.uniform(22, 30)
                r = tg.uniform(16, 24)
                crown(xx, sp_y(xx) + r * 0.45, r, c["hill2"], c["hill"])
            x += tg.uniform(170, 240)
    s.rect(0, WATER - 3, W, 5, c["forest2"])

    # ---- the tannin-dark lake: a calm crisp mirror (sky included) with a few horizontal breaks
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, H))
    mirror(s, mark, WATER, c["tint"], c["tint_a"])
    if c["moon"]:  # G-s1 c4: the mirrored moon read as a grey coin under the tint; a pale moon tint instead
        s.circle(c["moon"][0], 2 * WATER - c["moon"][1], 42, "#d8d2b4")
    rp = random.Random(9)
    # (c7: the random pale streaks were dropped: they read as stray white lines on the water)
    # (the moon's reflection comes from the mirror itself: one crisp disc on the calm lake, notes fault 9)
    # eve c4 (culture/life: an empty dark lake): the Lake Matheson viewing jetty -- a timber deck on piles running in
    # from the right, rails, and two visitors at its end taking in the "view of views"
    jy = WATER + 236
    s.add(f'<g transform="translate(1610,{jy}) scale(1.9) translate(-1610,{-jy})">')  # near, poster-scale
    deck = c["kahi"] if mode == "night" else "#8a6a48"
    deck_sh = c["forest2"] if mode == "night" else "#5e4630"
    for px in range(1300, 1611, 38):  # piles with short dark reflections
        s.rect(px, jy, 4, 22, deck_sh)
        s.rect(px, jy + 22, 4, 10, deck_sh, 'fill-opacity="0.45"')
    s.p(path([(1290, jy - 2), (1610, jy - 6), (1610, jy + 4), (1290, jy + 6)]), deck)
    s.p(path([(1290, jy + 6), (1610, jy + 4), (1610, jy + 8), (1290, jy + 9)]), deck_sh)
    s.p(path([(1292, jy - 16), (1610, jy - 20), (1610, jy - 18), (1292, jy - 14)]), deck_sh)  # rail
    for px in range(1294, 1611, 34):
        s.rect(px, jy - 16, 2, 14, deck_sh)
    pc = {"noon": ("#c8402e", "#2a5a8a", "#2a2a30"), "dawn": ("#c8503a", "#3a4a8a", "#2a2030"),
          "night": (c["kahi"], c["kahi"], c["kahi"])}[mode]
    for (hx, col) in [(1318, pc[0]), (1336, pc[1])]:
        s.rect(hx - 3.5, jy - 26, 7, 14, col)
        s.rect(hx - 3, jy - 12, 2.6, 11, pc[2])
        s.rect(hx + 0.4, jy - 12, 2.6, 11, pc[2])
        s.circle(hx, jy - 30, 3.6, pc[2])
    s.add("</g>")

    # G-s1 c4 (culture/life, balance -0.74): the Lake Matheson cafe on the far shore (timber walls, a green
    # corrugated roof, verandah; lit windows at night with their streaks on the black water), a third visitor
    # walking out on the jetty, a tui on a flax stalk and a kereru crossing the lake.
    cafe = dict(noon=("#c8b48a", "#8e7a5a", "#3e6a4a", "#2a4a34", "#3a2a22"),
                dawn=("#d0a088", "#7a5a5e", "#3e4a4a", "#2a3434", "#2a1a1e"),
                night=("#3a3a6a", "#24244a", "#262a58", "#181a40", "#ffcf6a"))[mode]
    cx0, cw, ch_ = 236, 86, 26
    cb = WATER + 1
    s.p(path([(cx0, cb), (cx0, cb - ch_), (cx0 + cw, cb - ch_), (cx0 + cw, cb)]), cafe[0])
    s.p(path([(cx0 + cw * 0.7, cb), (cx0 + cw * 0.7, cb - ch_), (cx0 + cw, cb - ch_), (cx0 + cw, cb)]), cafe[1])
    s.p(path([(cx0 - 8, cb - ch_ + 2), (cx0 + 6, cb - ch_ - 18), (cx0 + cw - 6, cb - ch_ - 18), (cx0 + cw + 8, cb - ch_ + 2)]), cafe[2])
    s.p(path([(cx0 + cw * 0.66, cb - ch_ + 2), (cx0 + cw * 0.72, cb - ch_ - 18), (cx0 + cw - 6, cb - ch_ - 18), (cx0 + cw + 8, cb - ch_ + 2)]), cafe[3])
    for wx in (cx0 + 10, cx0 + 26, cx0 + 42):
        s.rect(wx, cb - 18, 9, 9, cafe[4])
    # its reflection: walls and roof flipped, tinted into the water
    s.p(path([(cx0, cb), (cx0, cb + ch_ * 0.7), (cx0 + cw, cb + ch_ * 0.7), (cx0 + cw, cb)]), cafe[1], 'fill-opacity="0.45"')
    if mode == "night":
        for wx in (cx0 + 10, cx0 + 26, cx0 + 42):
            s.rect(wx + 1, cb + 9, 7, 3, "#ffcf6a", 'fill-opacity="0.7"')
            s.rect(wx + 2, cb + 17, 5, 2, "#ffcf6a", 'fill-opacity="0.45"')
    # third visitor walking out along the jetty (same 1.9x scale group as the pair)
    s.add(f'<g transform="translate(1610,{jy}) scale(1.9) translate(-1610,{-jy})">')
    hx = 1420
    s.rect(hx - 3.5, jy - 26, 7, 14, {"noon": "#e0b030", "dawn": "#e0a040", "night": c["kahi"]}[mode])
    s.p(path([(hx - 3, jy - 12), (hx - 6, jy - 1), (hx - 3.5, jy - 1), (hx, jy - 10)]), pc[2])
    s.p(path([(hx, jy - 10), (hx + 4, jy - 1), (hx + 6.5, jy - 1), (hx + 3, jy - 12)]), pc[2])
    s.circle(hx, jy - 30, 3.6, pc[2])
    if mode == "night":  # a torch beam point on the deck
        s.circle(hx + 6, jy - 18, 2.2, "#ffe09a")
    s.add("</g>")
    if mode != "night":
        # kereru: the big NZ wood pigeon, iridescent green above, white breast, slow wingbeats over the lake
        with __import__("galib").mark(s, "kereru", "birds"):
            kx, ky = 1250, 150
            kc, kw_ = ("#2f5a44", "#f2efe6") if mode == "noon" else ("#3a3448", "#e8c8c0")
            s.p(path([(kx - 30, ky - 6), (kx - 8, ky - 2), (kx, ky - 10), (kx + 8, ky - 2), (kx + 30, ky - 8),
                      (kx + 10, ky + 4), (kx - 10, ky + 4)]), kc)
            s.p(f"M{kx - 7},{ky - 1} Q{kx},{ky + 8} {kx + 7},{ky - 1} Z", kw_)
            s.p(path([(kx + 7, ky - 3), (kx + 14, ky - 6), (kx + 12, ky)]), kc)

    # ---- near shore: harakeke (flax) fans of varied size in the bottom-left corner, with dark flower stalks
    s.p(smooth_path([(-10, 900), (160, 912), (330, 950), (450, H + 10)], close=False) + f" L-10,{H + 10} Z", c["flax2"])
    fl = random.Random(21)

    def fan(cx, cy, hgt, n, col):
        for j in range(n):
            a = -math.pi / 2 + (j - (n - 1) / 2) * (0.95 / n) * 1.6 + fl.uniform(-0.08, 0.08)
            ln = hgt * fl.uniform(0.7, 1.0) * (1 - 0.25 * abs(j - (n - 1) / 2) / n)
            bend = fl.uniform(0.05, 0.22) * (1 if a > -math.pi / 2 else -1)
            tx, ty = cx + ln * math.cos(a), cy + ln * math.sin(a)
            mx_, my_ = cx + ln * 0.55 * math.cos(a - bend), cy + ln * 0.55 * math.sin(a - bend)
            w = hgt * 0.06
            s.p(f"M{cx - w:.1f},{cy:.1f} Q{mx_ - w:.1f},{my_:.1f} {tx:.1f},{ty:.1f} Q{mx_ + w:.1f},{my_:.1f} {cx + w:.1f},{cy:.1f} Z",
                col)
    for (cx, cy, hgt, n) in [(70, H + 20, 300, 9), (230, H + 30, 210, 8), (350, H + 40, 140, 6), (-30, 940, 170, 6)]:
        fan(cx, cy, hgt, n, c["flax2"])
        fan(cx + 8, cy + 6, hgt * 0.82, n - 2, c["flax"])
    for (x, y0, hgt) in [(135, H, 400), (262, H, 300)]:  # flower stalks up to 4-5 m, flowers along the top third
        s.p(path([(x - 3.5, y0), (x + 8, y0 - hgt), (x + 12, y0 - hgt), (x + 3.5, y0)]), c["stalk"])
        for j in range(4):
            t = 0.7 + 0.08 * j
            yy = y0 - hgt * t
            xx = x + 10 * t
            side = 1 if j % 2 else -1
            s.p(smooth_path([(xx, yy), (xx + side * 12, yy - 12), (xx + side * 14, yy - 4)]), c["stalk"])
    # G-s1 c4: a tui perched on the tallest flax stalk (dark, blue-green sheen, the white throat tuft)
    tx_, ty_ = 135 + 12, H - 400 - 4
    tui = dict(noon=("#1e2a30", "#f6f2ea"), dawn=("#1e1a26", "#f2dcd0"), night=("#0c0e26", "#6a70a8"))[mode]
    s.p(f"M{tx_ - 12},{ty_ + 2} Q{tx_ - 10},{ty_ - 14} {tx_ + 2},{ty_ - 16} Q{tx_ + 10},{ty_ - 14} {tx_ + 9},{ty_ - 4} "
        f"L{tx_ + 3},{ty_ + 6} L{tx_ - 10},{ty_ + 16} L{tx_ - 13},{ty_ + 14} Z", tui[0])
    s.p(path([(tx_ + 8, ty_ - 12), (tx_ + 15, ty_ - 11), (tx_ + 8, ty_ - 9)]), tui[0])
    s.circle(tx_ + 5, ty_ - 6, 2.6, tui[1])
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "aoraki", "dawn")
    print("mean s", sum(t) / len(t))
