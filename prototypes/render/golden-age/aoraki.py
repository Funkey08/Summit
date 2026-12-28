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
    s.add("</g>")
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

    # ---- the tannin-dark lake: a calm crisp mirror (sky included) with a few horizontal breaks
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, H))
    mirror(s, mark, WATER, c["tint"], c["tint_a"])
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
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "aoraki", "dawn")
    print("mean s", sum(t) / len(t))
