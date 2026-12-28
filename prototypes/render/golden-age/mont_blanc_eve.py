"""Mont Blanc from the Refuge du Lac Blanc (July), as a golden-age travel poster (Broders' PLM 'Chamonix Mont-Blanc').

Run: GA_OUT=<dir> nice uv run --with numpy --with pillow --with skia-python python mont_blanc.py
References: references/mont-blanc/notes.md + ref-1 (dark granite needles of the Aiguilles de Chamonix on the left, the
long white slopes of Tacul and Maudit rising to Mont Blanc's broad snow dome, the Bossons glacier pouring down into a
steep dark spruce wall, the grey-green gneiss slope of the Aiguilles Rouges in front with snow patches);
_culture/notes.md (the wooden refuge, ibex, alpenrose, the Aiguille du Midi station, French tricolour).
The massif is the data ridge (layer 2) raised 1.12x about its foot; the near slope (layer 3) is pressed 0.55x toward
the frame foot so the whole massif shows; the poster is reframed 1.27x so the summit sits at ~56% of the width.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, path, smooth_path, stars, render_all, dp, mirror)

LW = 912.0  # Lac Blanc's near shore (ref-2: the milky turquoise lake fills the foot)

PEAK = load_peak("mont-blanc")
RAW2 = list(PEAK["layers"][2]["ridge"])
RAW3 = PEAK["layers"][3]["ridge"]
FOOT = 640.0
SI = min(range(401), key=lambda i: RAW2[i])
SX = SI * 4.0

# eve c3 (lead: no single summit, a white slab running off the right edge): right of the summit the skyline is
# hand-traced in app px from ref-1 -- the summit dome rounds off, the Bosses ridge steps down to the Dôme du Goûter's
# broad shoulder, then the Aiguille du Goûter's rock falls away to the right (the snow ends before the edge).
_PROF = [(708, 152), (728, 154), (750, 160), (772, 170), (790, 182), (800, 186), (812, 188), (830, 198), (852, 212),
         (872, 220), (896, 222), (920, 224), (944, 232), (968, 246), (990, 262), (1006, 268), (1018, 272), (1036, 292),
         (1060, 318), (1100, 354), (1150, 396), (1200, 432), (1260, 466), (1320, 500)]


def _prof_raw(x):
    xa_ = x * 1.016
    for (xa, ya), (xb, yb) in zip(_PROF, _PROF[1:]):
        if xa <= xa_ <= xb:
            t = (xa_ - xa) / (xb - xa)
            t = 0.5 - 0.5 * math.cos(math.pi * t)
            yapp = ya + (yb - ya) * t
            yd = 800 + (yapp / 0.8 - 800) / 1.27
            return FOOT - (FOOT + 60 - yd) / 1.12
    return None


for _i in range(SI + 1, 401):
    _v = _prof_raw(_i * 4.0)
    if _v is not None:
        RAW2[_i] = max(_v, RAW2[SI] + 0.5)

# eve c4 (lead: the Aiguilles were dark slabs with ruled stripes): the Chamonix Aiguilles as a row of granite needles
# on a common plinth -- (centre index, half width in indices, height in raw px); the tallest near the snow is the
# Aiguille du Midi (station on top), then Plan, Blaitière, Grépon, Charmoz to the left
RAW_SMOOTH = list(RAW2)
NEEDLES = [(12, 5, 22), (24, 7, 44), (36, 3, 20), (47, 6, 58), (58, 3, 26), (68, 5, 40), (80, 7, 62), (92, 4, 30),
           (103, 6, 48), (113, 3, 24), (124, 5, 70)]
for _c, _hw, _h in NEEDLES:
    for _i in range(max(0, _c - _hw), min(401, _c + _hw + 1)):
        _u = abs(_i - _c) / (_hw + 0.5)
        RAW2[_i] = min(RAW2[_i], RAW_SMOOTH[_c] - _h * (0.55 + 0.45 * _c / 124) * (1 - _u) ** 1.15)  # rising to the Midi


def my(y):
    """massif: raised 1.12x about the foot, whole frame shifted down 60 (1600x900 data -> 1600x1025 view)."""
    return FOOT + 60 - (FOOT - y) * 1.12


def near_y(i):
    x = i * 4.0
    # hand-shaped from ref-1: the gneiss slope fills the foot on the left and rises to the right
    ctrl = [(-10, 842), (400, 830), (800, 806), (1100, 762), (1300, 690), (1610, 560)]
    for (xa, ya), (xb, yb) in zip(ctrl, ctrl[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return ctrl[-1][1]


PAL = {
    "noon": dict(sky=[(0, "#1c4c9c"), (0.6, "#6c9fd4"), (1, "#dde8ee")],
                 rock="#4a4f66", rock_sh="#2e3148", snow="#fbfaf4", snow_sh="#b9c6e2", ice="#d6e4f2",
                 forest="#2c4a3c", forest2="#1f3a30", aval="#5f7a5c", gneiss="#7d8578", gneiss2="#5f675e",
                 gneiss3="#9aa294", grass="#6d7d4a", patch="#f4f6f4", wood="#5a3a28", roofc="#5e6270",
                 stonec="#9a9484", win=None, rose="#d8507a", ibex="#3a3028", light="left",
                 gran="#b48e74", gran_sh="#5e4a5a", meadow="#7d9450", wall="#ece2cc", roof2="#8a4a3a"),
    "night": dict(sky=[(0, "#070a26"), (0.6, "#1a1d55"), (1, "#3a3a7a")],
                  rock="#23264e", rock_sh="#15173a", snow="#c4cbf0", snow_sh="#6a72b0", ice="#9aa4d8",
                  forest="#0e1030", forest2="#0a0b26", aval="#1a1c44", gneiss="#1c1e44", gneiss2="#121434",
                  gneiss3="#2a2c5c", grass="#15173a", patch="#8a90c8", wood="#14122e", roofc="#24264e",
                  stonec="#2a2a54", win="#ffcf6a", rose="#3a2a50", ibex="#08081a", light="left",
                  gran="#3a3a6c", gran_sh="#1c1c46", meadow="#16183e", wall="#3a3c6c", roof2="#2a2448"),
    "dawn": dict(sky=[(0, "#2a2f7c"), (0.5, "#7a62a6"), (0.85, "#e8a090"), (1, "#f7c891")],
                 rock="#6a4a62", rock_sh="#3e3052", snow="#ffe0cc", snow_sh="#a596c8", ice="#f0c8c0",
                 forest="#2c2c4a", forest2="#22223e", aval="#4a4462", gneiss="#6a5a6a", gneiss2="#4e4458",
                 gneiss3="#8a7684", grass="#5a5260", patch="#ffe6d8", wood="#4a2c30", roofc="#4a4060",
                 stonec="#8a7478", win=None, rose="#e0607a", ibex="#2a1e2a", light="left",
                 gran="#b0786e", gran_sh="#4e3a56", meadow="#5e5a5e", wall="#e8c8c0", roof2="#6a3a44"),
}


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 760))
    if mode == "night":
        moon = (768, 236)  # eve c4: app (780, 70), high over the summit, halo right of app x 640 (title area clear)
        stars(s, random.Random(21), 260, 560, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")

    # ---- the massif: data ridge raised about its foot; needles left of x 560 stay dark granite
    pts = dp([(i * 4.0, my(RAW2[i])) for i in range(401)], 2.0)
    sky_line = pts
    s.p(path([(-10, sky_line[0][1])] + sky_line + [(1610, sky_line[-1][1]), (1610, 900), (-10, 900)]), c["rock"])

    def top(x):
        i = min(400, max(0, int(round(x / 4))))
        return my(RAW2[i])

    # eve c4: the needles in warm granite above a darker plinth; each needle's right flank in shade down to the col,
    # converging into a short gully (a spire body, not a ruled stripe to the forest)
    def plinth(x):
        base = 588 + 12 * math.sin(x / 53.0) + 7 * math.sin(x / 17.0 + 1.0)
        if x > 500:  # the granite narrows to a ridge toward the Midi col (rock and snow beyond)
            base = max(top(x) + 4, min(base, top(x) + 70 - (x - 500) * 0.66))
        return base
    GX1 = 604
    gr_pts = [(x, top(x)) for x in range(-10, GX1, 4)]
    s.p(path(gr_pts + [(x, plinth(x)) for x in range(GX1, -14, -8)]), c["gran"])
    gcl_ = s.clip(path(gr_pts + [(x, plinth(x)) for x in range(GX1, -14, -8)]))
    s.add(f'<g clip-path="url(#{gcl_})">')
    for ci, hw, h in NEEDLES:
        px_ = ci * 4.0
        py_ = top(px_)
        rx_ = (ci + hw + 1) * 4.0
        ry_ = top(rx_)
        seg = [(xx, top(xx)) for xx in range(int(px_), int(rx_) + 1, 4)]
        # shade = the spire's own body: from the col it closes back under the tip half-way down the wall
        foot = ry_ + 0.72 * (plinth(rx_) - ry_)
        s.p(path(seg + [(rx_ + 2, foot), (px_ + 4, foot + 14), (px_ + 1, py_ + 0.5 * (foot - py_))]), c["gran_sh"])
    s.add("</g>")

    # shade facets on the rock: from each local peak a fall line down-right (light from the left)
    for i in range(2, len(pts) - 2):
        x, y = pts[i]
        if y < pts[i - 1][1] and y < pts[i + 1][1] and x > 1110:
            j = i
            while j < len(pts) - 1 and pts[j + 1][1] > pts[j][1]:
                j += 1
            seg = pts[i:j + 1]
            s.p(path(seg + [(pts[j][0] + 0.32 * (760 - pts[j][1]), 760), (x + 0.32 * (760 - y) - 30, 760)]), c["rock_sh"])

    # the Bossons glacier: one tongue in the snow's own colours, narrowing to a blunt foot, its right side in shade,
    # short curved crevasse arcs; drawn under the snow mantle (so its head merges into the snow) and again, clipped,
    # in front of the forest
    gx = SX + 290
    gtop = top(gx) + 24 + 250 * math.exp(-((gx - (SX + 80)) / 300.0) ** 2) - 70

    def glacier():
        # eve c4 (lead: a melting tooth dripping into the forest): a broad tongue that keeps its width and ends just
        # above the forest line in a blunt serac front in ice blues; its foot hides behind the spruce tips
        gt = [(gx - 70, gtop), (gx + 30, gtop + 6), (gx + 54, gtop + 40), (gx + 60, 560), (gx + 66, 620), (gx + 62, 700),
              (gx - 50, 700), (gx - 58, 640), (gx - 70, 580), (gx - 76, 520)]
        s.p(smooth_path(gt), c["snow"])  # lit like the dome above it, so its head merges into the snow
        gcl = s.clip(smooth_path(gt))
        s.add(f'<g clip-path="url(#{gcl})">')
        s.p(path([(gx + 22, gtop + 40), (gx + 90, gtop), (gx + 90, 720), (gx + 34, 720)]), midc)
        # the serac front: a calm stepped ice front, lit tops in ice, shaded faces below
        sr = random.Random(15)
        xs = gx - 70.0
        while xs < gx + 70:
            bw = sr.uniform(22, 34)
            ty = 642 + sr.uniform(-3, 3) + 0.06 * (xs - gx)
            s.p(path([(xs, ty + 3), (xs + 4, ty), (xs + bw - 3, ty), (xs + bw, ty + 3), (xs + bw, 720), (xs, 720)]),
                c["ice"])
            s.p(path([(xs, ty + 9), (xs + bw, ty + 10), (xs + bw, 720), (xs, 720)]), c["snow_sh"])
            xs += bw
        for k in range(3):
            yy = 578 + k * 20
            hw = 52 - k * 4
            x0 = gx - hw * sr.uniform(0.5, 0.9)
            x1 = gx + hw * sr.uniform(0.3, 0.6)
            s.add(f'<path d="M{x0:.1f},{yy} Q{(x0 + x1) / 2:.1f},{yy + 7} {x1:.1f},{yy - 2}" '
                  f'stroke="{c["ice"] if k % 2 else c["snow_sh"]}" stroke-width="3" fill="none" stroke-linecap="round"/>')
        s.add("</g>")

    # snow: a mantle under the skyline, thin on the needles, deep on the domes (Tacul, Maudit, Mont Blanc, Goûter)
    def depth(x):
        dome = 250 * math.exp(-((x - (SX + 80)) / 300.0) ** 2) + 90 * math.exp(-((x - 1180) / 170.0) ** 2)
        d = 1 + (dome + 24) / (1 + math.exp(-(x - 610) / 22.0))  # the needles (x < 600) stay bare granite
        d = (1 + (d - 1)) / (1 + math.exp((x - 1075) / 16.0))  # eve c3: the Goûter rock right of x ~1100 stays bare
        return d
    sn = random.Random(4)
    # eve c3: the mantle stops at x 1146 (the Goûter rock beyond stays bare; a sliver rim showed to the edge)
    snow_top = [(x, top(x) - 1) for x in range(540, 1147, 8)]
    edge = []
    x = 1146.0
    while x > 540:
        d = depth(x)
        w = sn.uniform(30, 90)
        # blunt tongues: a short drop, a flat foot, a short rise (never pointed)
        bare = 1 / (1 + math.exp((x - 1075) / 16.0))  # eve c3: tongues shrink with the mantle on the Goûter rock
        bare *= min(1.0, max(0.0, (d - 1) / 30.0))  # eve c4: no snow tongues on the bare needles
        edge += [(x, top(x) + d), (x - w * 0.25, top(x - w * 0.25) + d + sn.uniform(8, 26) * bare),
                 (x - w * 0.7, top(x - w * 0.7) + d + sn.uniform(6, 24) * bare), (x - w, top(x - w) + d)]
        x -= w + sn.uniform(20, 70)
    edge = [(max(540.0, ex), ey) for ex, ey in edge]  # eve c4: no wedge back over the Midi needle
    snow_poly = snow_top + edge
    s.p(path(snow_poly), c["snow"])
    sc = s.clip(path(snow_poly))
    s.add(f'<g clip-path="url(#{sc})">')
    # the domes' shaded sides: like the needles, a fall line from each local top down to the right (light from the
    # left), so the snow faces share the rock's diagonal shading instead of one pasted plane
    for i in range(2, len(pts) - 2):
        x, y = pts[i]
        # only prominent tops (>= 14 px over the lowest point within 90 px on each side): fewer, broader faces
        lo_l = max(yy for xx, yy in pts if x - 90 <= xx < x)
        lo_r = max(yy for xx, yy in pts if x < xx <= x + 90)
        if y < pts[i - 1][1] and y < pts[i + 1][1] and x >= 560 and min(lo_l, lo_r) - y >= 14:
            j = i
            # eve c3: faces from the summit end at the Bosses (the Dôme du Goûter and the Bossons head stay lit)
            while j < len(pts) - 1 and pts[j + 1][1] > pts[j][1] - 3 and pts[j + 1][0] - x < (190 if x > 640 else 300):
                j += 1
            seg = pts[i:j + 1]
            s.p(path(seg + [(pts[j][0] + 0.25 * (760 - pts[j][1]), 760), (x + 0.12 * (760 - y) + 10, 760)]), c["snow_sh"])
    # eve c2 (lead: plain lit dome field): two broad faint faces drawn as solid shapes in one mid tone between the
    # lit snow and its shade -- a spur face on Tacul's slope and one on the Goûter side -- tops above the skyline
    # (clipped by the snow), feet in the forest, so no edge floats
    def mix(a, b, t):
        a, b = a.lstrip("#"), b.lstrip("#")
        return "#" + "".join(f"{round(int(a[k:k + 2], 16) * (1 - t) + int(b[k:k + 2], 16) * t):02x}" for k in (0, 2, 4))
    midc = mix(c["snow"], c["snow_sh"], 0.38)
    # eve c3: the Tacul face dropped -- between two lit strips it made the massif read as parallel stripes
    s.p(path([(984, 410), (1046, 412), (1142, 633), (1150, 760), (1080, 760), (1073, 652)]), midc)
    s.add("</g>")
    glacier()  # over the snow's shade (same colour), so its head merges with no edge line

    # ---- the Bossons glacier pouring down into the forest (a broad tongue with crevasse bands)
    gx = SX + 290  # the Bossons lies below and right of the summit (ref-1), clear of the dome shade facet
    gtop = top(gx) + 24 + 250 * math.exp(-((gx - (SX + 80)) / 300.0) ** 2) - 70
    gl = [(gx - 80, 520), (gx + 50, 520), (gx + 46, 600), (gx + 36, 680), (gx + 22, 750), (gx + 4, 768), (gx - 16, 752),
          (gx - 40, 640)]
    # ---- the forest wall (spruce and larch) under the massif, with pale avalanche paths
    fr = random.Random(9)
    ftop = []
    x = -10.0
    while x < 1620:
        base = 690 + 30 * math.sin(x / 260.0) + 0.04 * (x - 800)
        ftop += [(x, base), (x + 4, base - fr.uniform(8, 16)), (x + 8, base)]
        x += fr.uniform(9, 14)
    forest = ftop + [(1620, 1025), (-10, 1025)]
    s.p(path(forest), c["forest"])
    fc = s.clip(path(forest))
    s.add(f'<g clip-path="url(#{fc})">')
    for ax in []:  # avalanche paths read as sticks; dropped
        w = fr.uniform(10, 18)
        s.p(path([(ax, 640), (ax + w, 640), (ax + w * 0.6 + 30, 900), (ax + 22, 900)]), c["aval"], 'fill-opacity="0.8"')
    # c-eve v3: depth in the wall: the lower forest one value darker under a wavy edge (the valley's shadow),
    # and a few larch stands lighter along the top
    wv = []
    xw = -10.0
    tw = random.Random(17)
    while xw < 1630:  # a lower tier of spruce tips (the valley side falling away), not a smooth band
        bw = 760 + 26 * math.sin(xw / 170.0 + 1.3) + 0.05 * (xw - 800)
        wv += [(xw, bw), (xw + 4, bw - tw.uniform(7, 13)), (xw + 8, bw)]
        xw += tw.uniform(9, 14)
    s.p(path(wv + [(1630, 1030), (-10, 1030)]), c["forest2"])
    # eve c4 (lead: a few chalets is thin): Chamonix on the valley floor below the forest wall -- a meadow strip, the
    # main lane, chalet clusters grown along it with spruces in the gaps, and the Saint-Michel church with its
    # Savoyard bulb spire; smaller toward the back row
    tr = random.Random(77)
    vt = [(x_, 776 + 5 * math.sin(x_ / 70.0) + 3 * math.sin(x_ / 23.0)) for x_ in range(-10, 1000, 10)]
    s.p(path(vt + [(990, 830), (990, 900), (-10, 900)]), c["meadow"])
    s.p(path([(-10, 801), (300, 797), (620, 795), (990, 793), (990, 797), (620, 799), (300, 801), (-10, 805)]),
        c["gneiss3"])

    def spruce(x_, y_, h_):
        s.p(path([(x_ - h_ * 0.28, y_), (x_, y_ - h_), (x_ + h_ * 0.28, y_)]), c["forest2"])

    def house(x_, y_, w_, h_, roofcol):
        s.rect(x_ - w_ / 2, y_ - h_, w_, h_, c["wall"])
        s.rect(x_ + w_ * 0.1, y_ - h_, w_ * 0.4, h_, "#000000", 'fill-opacity="0.16"')
        s.p(path([(x_ - w_ / 2 - 2, y_ - h_ + 1), (x_, y_ - h_ - w_ * 0.38), (x_ + w_ / 2 + 2, y_ - h_ + 1)]), roofcol)
        if c["win"] and tr.random() < 0.7:
            s.rect(x_ - w_ * 0.25, y_ - h_ * 0.6, 2.2, 2.2, c["win"])
            s.rect(x_ + w_ * 0.12, y_ - h_ * 0.6, 2.2, 2.2, c["win"])
    clusters = [(90, 7), (230, 9), (380, 12), (520, 10), (660, 8), (800, 6), (900, 4)]
    for cx_, n_ in clusters:
        items = []
        for _ in range(n_):
            row = tr.random()
            yb = 786 + row * 22
            sc_ = 0.75 + row * 0.5
            items.append((yb, cx_ + tr.uniform(-55, 55), sc_, tr.random()))
        for _ in range(n_ // 2 + 2):
            row = tr.random()
            items.append((784 + row * 22, cx_ + tr.uniform(-75, 75), 0.75 + row * 0.5, -1))
        for yb, x_, sc_, kind in sorted(items):
            if kind < 0:
                spruce(x_, yb, 22 * sc_)
            else:
                house(x_, yb, 14 * sc_, 8 * sc_, c["roofc"] if kind < 0.75 else c["roof2"])
    # Saint-Michel church: nave, tower, onion bulb and needle
    chx, chy = 590, 798
    s.rect(chx - 16, chy - 12, 30, 12, c["wall"])
    s.p(path([(chx - 18, chy - 11), (chx - 2, chy - 20), (chx + 16, chy - 11)]), c["roofc"])
    s.rect(chx + 10, chy - 30, 8, 30, c["wall"])
    s.rect(chx + 14, chy - 30, 4, 30, "#000000", 'fill-opacity="0.16"')
    s.p(smooth_path([(chx + 9, chy - 30), (chx + 9, chy - 34), (chx + 14, chy - 40), (chx + 19, chy - 34), (chx + 19, chy - 30)]),
        c["roofc"])
    s.p(path([(chx + 12.5, chy - 39), (chx + 14, chy - 50), (chx + 15.5, chy - 39)]), c["roofc"])
    if c["win"]:
        s.rect(chx + 12.5, chy - 24, 3, 4, c["win"])
    for lx0 in []:  # larch patches read as lenses; dropped
        s.p(smooth_path([(lx0, 700 + 0.04 * (lx0 - 800)), (lx0 + 50, 690 + 0.04 * (lx0 - 800)), (lx0 + 110, 702 + 0.04 * (lx0 - 800)),
                         (lx0 + 80, 730 + 0.04 * (lx0 - 800)), (lx0 + 20, 728 + 0.04 * (lx0 - 800))]), c["aval"])
    s.add("</g>")
    # eve c4: the glacier is no longer redrawn in front of the forest (its snout stops above the tree line)
    if False:
        yy = 600 + k * 38
        s.p(path([(gx - 55 + k * 8, yy), (gx + 50 - k * 4, yy - 6), (gx + 48 - k * 4, yy - 2), (gx - 52 + k * 8, yy + 4)]),
            c["snow_sh"])

    # ---- Aiguille du Midi station on its needle (left of the summit) with a light at night
    mi = min(range(118, 133), key=lambda i: RAW2[i]) * 4.0
    my_ = top(mi)
    s.rect(mi - 5, my_ - 8, 10, 9, c["rock_sh"])
    s.rect(mi - 1, my_ - 22, 2, 14, c["rock_sh"])
    if c["win"]:
        s.circle(mi, my_ - 4, 10, s.rgrad([(0, c["win"], 0.6), (1, c["win"], 0)], mi, my_ - 4, 10))

    nmark = s.mark()
    # ---- the near slope of the Aiguilles Rouges (gneiss slabs, grass, snow patches), pressed down
    npts = [(i * 4.0, near_y(i)) for i in range(401)]
    nr = random.Random(12)
    ns = [(x, y + nr.uniform(-4, 4)) for x, y in npts[::3]]
    nearp = [(-10, 1030)] + ns + [(1610, ns[-1][1]), (1610, 1030)]
    s.p(path(nearp), c["gneiss"])
    nc = s.clip(path(nearp))
    s.add(f'<g clip-path="url(#{nc})">')
    # c-eve v3: rounded gneiss slabs (opaque, a lit top over a shaded body) lying along the slope, solid grass
    # patches between them; no translucent overlays
    for k in range(6):
        x0 = 120 + k * 230 + nr.uniform(-40, 40)
        y0 = near_y(min(400, int(x0 / 4))) + nr.uniform(22, 60)
        w = nr.uniform(130, 210)
        dy_ = (near_y(min(400, int((x0 + w) / 4))) - near_y(min(400, int(x0 / 4))))
        body = [(x0, y0 + 18), (x0 + 12, y0), (x0 + w * 0.5, y0 + dy_ * 0.5 - 10), (x0 + w, y0 + dy_ - 6),
                (x0 + w + 10, y0 + dy_ + 14), (x0 + w * 0.6, y0 + dy_ * 0.6 + 34), (x0 + 20, y0 + 40)]
        s.p(path(body), c["gneiss2"])
        s.p(path([(x0 + 12, y0 + 2), (x0 + w * 0.5, y0 + dy_ * 0.5 - 8), (x0 + w - 4, y0 + dy_ - 4),
                         (x0 + w * 0.6, y0 + dy_ * 0.6 + 20), (x0 + 18, y0 + 24)]), c["gneiss3"])
    for (x0, w) in [(-10, 260), (540, 200), (900, 160)]:
        y0 = near_y(min(400, max(0, int(x0 / 4)))) + 4
        s.p(smooth_path([(x0, y0 + 12), (x0 + w * 0.3, y0), (x0 + w * 0.7, y0 + (near_y(min(400, int((x0 + w) / 4))) - y0) * 0.7),
                         (x0 + w, near_y(min(400, int((x0 + w) / 4))) + 14), (x0 + w * 0.5, y0 + 30)]), c["grass"])
    for (x0, y0, w) in [(820, 880, 90), (1060, 842, 70), (300, 880, 60)]:
        s.p(smooth_path([(x0, y0), (x0 + w * 0.5, y0 - 10), (x0 + w, y0 - 16), (x0 + w * 0.7, y0 - 4)]), c["patch"])
    # loose gneiss boulders of one scale scattered over the slope (a lit top facet each), smaller uphill
    br = random.Random(23)
    for _ in range(26):
        x0 = br.uniform(0, 1300)
        y0 = near_y(min(400, int(x0 / 4))) + br.uniform(20, 200)
        if y0 > LW - 8:
            continue
        r = 5 + 0.045 * (y0 - 800) + br.uniform(0, 4)
        r = max(4, r)
        # eve c2 (one boulder recipe): each stone gets its own aspect and outline from a per-stone rng (the main
        # draws are unchanged, so positions/sizes stay put): flat slab, tall block or rounded lump
        rv = random.Random(int(x0 * 7) + 1)
        kind = rv.randrange(3)
        sx_, sy_ = [(1.35, 0.6), (0.85, 1.3), (1.0, 1.0)][kind]
        sx_ *= rv.uniform(0.85, 1.15)
        sy_ *= rv.uniform(0.85, 1.15)
        if kind == 2:
            outline = [(-1.2, 0), (-1.1, -0.5), (-0.5, -0.95), (0.4, -1.0), (1.1, -0.6), (1.3, 0)]
            top = [(-1.1, -0.5), (-0.5, -0.95), (0.4, -1.0), (1.1, -0.6), (0.1, -0.45)]
        else:
            outline = [(-1.3, 0), (-1, -0.7), (0.2, -1), (1.2, -0.5), (1.4, 0)]
            top = [(-1, -0.7), (0.2, -1), (1.2, -0.5), (0, -0.4)]
        s.p(path([(x0 + a * r * sx_, y0 + b * r * sy_) for a, b in outline]), c["gneiss2"])
        s.p(path([(x0 + a * r * sx_, y0 + b * r * sy_) for a, b in top]), c["gneiss3"])
    s.add("</g>")

    # ---- Lac Blanc in the foot: milky turquoise, mirroring the near shore (partial reflection), a dark stony lip
    lake = {"noon": [(0, "#6cbab4"), (1, "#3d8f94")], "night": [(0, "#1e2c62"), (1, "#0c143a")],
            "dawn": [(0, "#8c94c4"), (1, "#5a5a92")]}[mode]
    s.rect(-10, LW, W + 20, H - LW + 10, s.vgrad(lake, LW, H))
    mirror(s, nmark, LW, lake[1][1], 0.93)  # eve c4: calmer water (the slabs' mirror read as stripes at 0.72)
    lp = random.Random(41)
    lip = [(-10, LW + 2)]
    x = -10.0
    while x < 1620:
        lip.append((x, LW - lp.uniform(0, 3)))
        x += lp.uniform(10, 26)
    lip += [(1620, LW + 2)]
    s.p(path(lip + [(1620, LW + 4), (-10, LW + 4)]), c["gneiss2"])

    # ---- the hikers' path up to the refuge (a pale worn trail across the slope) with two hikers on it
    trail = [(120, 900), (360, 884), (560, 866), (700, 852), (860, 838), (980, 822), (1030, 812)]
    left = [(x - 9 * (1 - i / 6) - 2, y) for i, (x, y) in enumerate(trail)]
    right = [(x + 9 * (1 - i / 6) + 2, y + 3) for i, (x, y) in enumerate(trail)]
    s.p(smooth_path(left + right[::-1]), c["gneiss3"])
    hk = {"noon": ("#c8302a", "#2a4aa8", "#3a3030"), "night": ("#1c1e44", "#1c1e44", "#0c0d24"),
          "dawn": ("#c8403a", "#3a4aa0", "#2a2030")}[mode]
    for (hx, hy, col, sc_) in [(560, 866, hk[0], 1.0), (720, 851, hk[1], 0.9)]:
        s.add(f'<g transform="translate({hx},{hy}) scale({sc_})">')
        s.rect(-3, -22, 7, 12, col)
        s.rect(-6, -21, 4, 9, hk[2])  # rucksack
        s.rect(-2.5, -10, 2.4, 10, hk[2])
        s.rect(1, -10, 2.4, 10, hk[2])
        s.circle(0.5, -25.5, 3.4, hk[2])
        s.add(f'<path d="M5,-18 L9,0" stroke="{hk[2]}" stroke-width="1.2"/>')
        s.add("</g>")

    # ---- the refuge: two dark wooden chalets on stone footings with grey roofs, and the French tricolour
    def chalet(x, w, h):
        gy = near_y(min(400, int((x - w / 2) / 4))) + 10  # seated at the downhill corner, so no side floats
        s.rect(x - w / 2, gy - h * 0.3, w, h * 0.3 + 6, c["stonec"])
        s.rect(x - w / 2, gy - h, w, h * 0.7, c["wood"])
        s.p(path([(x - w / 2 - 8, gy - h + 2), (x - w * 0.1, gy - h - w * 0.36), (x + w / 2 + 8, gy - h + 2)]), c["roofc"])
        for j in range(3):
            s.rect(x - w * 0.38 + j * w * 0.3, gy - h * 0.72, w * 0.14, h * 0.18, c["win"] or c["stonec"])
        # eve c2 (plain chalet boxes): shade side of the wooden storey, a gable window, and a wooden balcony with
        # balusters along the front under the eaves (Savoyard refuge)
        s.rect(x + w * 0.22, gy - h, w * 0.28, h * 0.7, "#000000", 'fill-opacity="0.18"')
        by_ = gy - h * 0.42
        s.rect(x - w / 2 - 3, by_, w + 6, 3, c["roofc"])
        for k in range(int((w + 6) / 5) + 1):
            s.rect(x - w / 2 - 3 + k * 5, by_ - 9, 1.6, 9, c["roofc"])
        s.rect(x - w / 2 - 3, by_ - 10, w + 6, 2, c["roofc"])
        if c["win"]:
            s.circle(x, gy - h * 0.6, w * 0.9, s.rgrad([(0, c["win"], 0.22), (1, c["win"], 0)], x, gy - h * 0.6, w * 0.9))
        return gy
    chalet(1040, 64, 48)
    gy2 = chalet(1120, 50, 40)
    fx = 1175
    fgy = near_y(int(fx / 4)) + 8
    s.rect(fx - 1.5, fgy - 92, 3, 92, c["wood"])
    bl, wh, rd = {"noon": ("#2a4aa8", "#ffffff", "#d22a2a"), "night": ("#1c2050", "#7a7eb8", "#3a2048"),
                  "dawn": ("#3a4aa0", "#ffe8d8", "#d0443a")}[mode]
    for k, col in enumerate((bl, wh, rd)):
        s.rect(fx + 1.5 + k * 10, fgy - 92, 10, 20, col)

    # ---- an ibex on a boulder and alpenrose clumps in the foreground
    bx, by = 400, 850
    s.p(smooth_path([(bx - 70, by + 40), (bx - 60, by - 10), (bx - 10, by - 30), (bx + 50, by - 22), (bx + 80, by + 40)]), c["gneiss2"])
    s.p(smooth_path([(bx - 60, by - 8), (bx - 10, by - 28), (bx + 50, by - 20), (bx + 20, by - 12)]), c["gneiss3"])
    ix, iy = bx + 4, by - 26
    s.add(f'<g transform="translate({ix},{iy}) scale(1.15) translate({-ix},{-iy})">')  # poster licence: bigger than true
    s.p(path([(ix - 20, iy - 14), (ix + 12, iy - 16), (ix + 16, iy - 8), (ix + 14, iy - 2), (ix + 11, iy), (ix + 9, iy - 6),
              (ix - 12, iy - 6), (ix - 14, iy), (ix - 17, iy), (ix - 19, iy - 7), (ix - 23, iy - 11)]), c["ibex"])
    s.p(path([(ix + 10, iy - 15), (ix + 16, iy - 26), (ix + 22, iy - 24), (ix + 19, iy - 17), (ix + 14, iy - 12)]), c["ibex"])
    s.add(f'<path d="M{ix + 15},{iy - 24} C{ix + 6},{iy - 38} {ix - 8},{iy - 36} {ix - 10},{iy - 26}" stroke="{c["ibex"]}" '
          f'stroke-width="3.2" fill="none" stroke-linecap="round"/>')
    s.add("</g>")
    for (rx, ry_, n) in [(200, 880, 9), (640, 878, 7), (880, 852, 6)]:
        g = random.Random(rx)
        s.p(smooth_path([(rx - 40, ry_ + 6), (rx - 30, ry_ - 14), (rx, ry_ - 20), (rx + 32, ry_ - 12), (rx + 42, ry_ + 6)]), c["forest"])
        for _ in range(n):
            s.circle(rx + g.uniform(-30, 30), ry_ + g.uniform(-16, 0), g.uniform(2.5, 4), c["rose"])
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("set GA_OUT")
    # kept for comparison only (the set's Mont Blanc is the galib rebuild in mont_blanc.py)
    render_all(build, "mont-blanc-eve", "dawn", frame=(1.27, 800))
