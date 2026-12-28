"""Ama Dablam from Tengboche, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python ama_dablam.py
References: references/ama-dablam/notes.md, ref-1 (the tooth, the Dablam hanging glacier, the dark spur on the right).
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, stars, render_all, cumulus, cloud_mass)
from everest import facets

PEAK = load_peak("ama-dablam")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 700 + (y - HZ) * 1.05


PAL = {
    "noon": dict(
        sky=[(0, "#143486"), (0.55, "#3a6cbc"), (1, "#a9c6e4")],
        far="#e6ecf8", far_shade="#a9b7da", snow="#fbfbf8", snow_shade="#b8c6e6", rock="#8a8ea6", rock2="#6c6f8a",
        dablam="#e4ecf8", dablam_edge="#9fb2da", spur="#6a5240", spur2="#57422f", spur_lit="#8a6a4a",
        forest="#2c3a34", forest2="#23302b", meadow="#c9a868", meadow2="#b08f52", meadow3="#94763f",
        wall="#f4efe4", roof="#c43a2a", gold="#e2a83a", trim="#7a2a24", fir="#24352e", birch="#e8b23e", birch2="#b8802a",
        flags=["#2f62c4", "#f4f2ea", "#d23a2a", "#3e9a50", "#f2c230"], string="#3a3030", win=None, light="left"),
    "night": dict(
        sky=[(0, "#060822"), (0.6, "#17194e"), (1, "#30306e")],
        far="#a4ade0", far_shade="#5a62a4", snow="#d8def8", snow_shade="#7f88c4", rock="#3a3e78", rock2="#2c2f66",
        dablam="#c8d0f2", dablam_edge="#7880be", spur="#1a1a3c", spur2="#141432", spur_lit="#24244a",
        forest="#0e1028", forest2="#0b0c22", meadow="#2a2850", meadow2="#221f46", meadow3="#1a183a",
        wall="#4a4a7a", roof="#2a1e40", gold="#8a7a5a", trim="#1a1430", fir="#0a0b20", birch="#3a3048", birch2="#2a2238",
        flags=["#24306a", "#5a5e94", "#4a2a50", "#244a50", "#5a5230"], string="#05050f", win="#ffcf6a", light="right"),
    "dusk": dict(
        sky=[(0, "#262e78"), (0.5, "#6a5aa0"), (0.85, "#e29a8c"), (1, "#f4c08c")],
        far="#ffd0b4", far_shade="#9a8ac0", snow="#ffd6c0", snow_shade="#a898cc", rock="#9a6a7a", rock2="#6e5070",
        dablam="#ffe2cc", dablam_edge="#b48cb4", spur="#3e2c3e", spur2="#302232", spur_lit="#5a3e4a",
        forest="#262438", forest2="#1e1c30", meadow="#b07a58", meadow2="#8e5e48", meadow3="#6e4840",
        wall="#f0d4c0", roof="#a83a2e", gold="#f0b04a", trim="#5a2430", fir="#1e2030", birch="#e0903a", birch2="#a0582a",
        flags=["#3a5ab0", "#f2e6d8", "#c8402e", "#3e8a58", "#f0b83a"], string="#1c1420", win="#ffd27a", light="left"),
}


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 680))
    if mode == "night":
        moon = (1325, 138)  # eve c4: app (1060, 110), out of the title sky (right of x 640 with its halo)
        stars(s, random.Random(15), 300, 560, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")
    lt = c["light"]
    base = 760

    # ---- far: the Lhotse-Nuptse wall at the left edge (layer 1), pale and fluted
    far = ridge_pts(PEAK["layers"][1]["ridge"], ymap, tol=3.0)
    fd = path(far + [(1600, base), (0, base)])
    s.p(fd, c["far"])
    fc = s.clip(fd)
    s.add(f'<g clip-path="url(#{fc})">')
    facets(s, far, base, c["far_shade"], lt)
    s.add("</g>")

    # ---- Ama Dablam (layer 2): snow face over grey granite, the Dablam hanging glacier under the summit
    am_raw = PEAK["layers"][2]["ridge"]
    am0 = ridge_pts(am_raw, ymap, tol=2.5)
    sx0 = min(am0, key=lambda p: p[1])[0]
    # a modest lift of the summit tooth (45 px tapering over +-190 px) so the spire reads as sharply as in
    # ref-1; the arms keep their true heights
    am = ridge_pts([v - 45 / 1.05 * max(0.0, 1 - abs(i * 4 - sx0) / 190) ** 1.5 for i, v in enumerate(am_raw)], ymap, tol=2.0)
    sx, sy = min(am, key=lambda p: p[1])
    ad = path(am + [(1600, base + 40), (0, base + 40)])
    s.p(ad, c["rock"])
    ac = s.clip(ad)
    s.add(f'<g clip-path="url(#{ac})">')
    # snow mantle: everything above a ragged snow line that dips down the gullies; the lower massif is
    # grey granite with snow streaks (notes: snow covers the upper face, the lower massif is rock)
    sr = random.Random(3)
    line = []
    x = -10.0
    while x < 1620:
        yb = 395 + 30 * math.sin(x / 140.0) + 70 * max(0.0, 1 - abs(x - sx + 40) / 300)
        line.append((x, yb))
        dip = sr.uniform(30, 90)
        # eve c4 (shared: snow read as spiky fingers): broad blunt tongues (depth <= ~0.45 of their width) with
        # rock between, instead of 8-16 px pointed spikes
        w_ = sr.uniform(40, 70)
        d_ = min(dip * 0.4, w_ * 0.45)
        line += [(x + w_ * 0.12, yb + d_ * 0.75), (x + w_ * 0.35, yb + d_), (x + w_ * 0.68, yb + d_ * 0.9),
                 (x + w_ * 0.9, yb + d_ * 0.4), (x + w_, yb)]
        x += w_ + sr.uniform(30, 60)
    snow = path([(-10, 0)] + line + [(1620, 0)])
    s.p(snow, c["snow"])
    facets(s, am, base + 40, c["snow_shade"], lt, lean=0.18)
    # granite ribs between the flutes: dark wedges down from the crest (eve c4: fewer, broader, shorter -- 16 thin
    # streaks read as scratches/fingers)
    rr = random.Random(5)
    for k in range(16):
        x0 = sx + rr.uniform(-480, 330)
        i = min(400, max(0, int(round(x0 / 4))))
        y0 = ymap(PEAK["layers"][2]["ridge"][i]) + rr.uniform(16, 60)
        ln = rr.uniform(50, 150) * 0.6
        w = rr.uniform(4, 10) * 1.6
        lean = (x0 - sx) * 0.08
        if k % 2:
            continue
        s.p(path([(x0 - 2, y0), (x0 + 2.5, y0), (x0 + w + lean, y0 + ln), (x0 - w * 0.5 + lean, y0 + ln * 0.85)]), c["rock2"])
    # the Dablam: a bulging apron of ice below-left of the summit, seen as white on white, so it is drawn by
    # its blue ice-cliff lip (a crescent) and a faint shadow under the bulge, attached to the face
    dx_, dy_ = sx - 40, sy + 200
    g_ = random.Random(77)
    # the apron's ice-cliff front: a tapered crescent convex downward, its lower edge broken into seracs
    top_, bot_ = [], []
    for k in range(15):
        t = k / 14
        x = dx_ - 85 + 170 * t
        yc = dy_ + 14 * math.sin(math.pi * t)
        th = 1 + 14 * math.sin(math.pi * t) ** 0.8
        top_.append((x, yc))
        bot_.append((x, yc + th * (g_.uniform(0.6, 1.2) if 0 < k < 14 else 1)))
    # The Dablam (ref-1: a white bulge just under the summit, upper middle of the face, shadow and grey rock
    # under its ice cliff). Drawn only in the face's own colours, never as an outlined object: the bulge's
    # shadow (shade-facet blue) whose top edge is the convex ice front and whose foot breaks into two runnels,
    # two granite outcrops inside it, and a thin blue ice-cliff lip along the front.
    face_col = c["snow"] if lt == "left" else c["snow_shade"]
    shadow_col = c["snow_shade"] if lt == "left" else c["rock"]
    gx, gy = sx - 60, sy + 140
    g_ = random.Random(77)
    hw = 64
    # the bulge's shadow: its top edge is the apron's convex front, its foot breaks into flute tails of
    # different length (the ice and rock runnels below the Dablam in ref-1); no outline, face colours only
    top, foot = [], []
    for k in range(15):
        t = k / 14
        x = gx - hw + 2 * hw * t
        bump = math.sin(math.pi * t ** 0.85)
        top.append((x, gy + 18 * bump))
        tail = g_.uniform(6, 16) + (g_.uniform(30, 50) if k in (4, 10) else 0)
        foot.append((x + g_.uniform(-2, 2), gy + 18 * bump + tail * (0.3 + 0.7 * bump)))
    s.p(path(top + foot[::-1]), shadow_col)
    # a few granite outcrops showing inside the shadow
    for (ox, oy, ow, oh) in [(-30, 22, 14, 9), (24, 26, 10, 10)]:
        x0, y0 = gx + ox, gy + oy
        s.p(path([(x0, y0 + oh), (x0 + ow * 0.2, y0), (x0 + ow * 0.7, y0 + oh * 0.2), (x0 + ow, y0 + oh)]), c["rock2"])
    # a thin blue-white ice cliff lip just under the bulge's front
    lip = [(x, y + 2 + 3 * math.sin(math.pi * k / 14)) for k, (x, y) in enumerate(top)]
    s.p(path(top + lip[::-1]), c["dablam_edge"])
    s.add("</g>")

    # a thin cloud bank lying in the gorge between the massif and the near spurs (behind the spur)
    cloud_mass(s, 430, 640, 560, 34, 7, c["far"], c["far_shade"], light=-1 if lt == "left" else 1, aspect=1.5)

    # ---- middle: the spurs across the Imja gorge (layer 3), brown-olive grass above, dark forest below.
    # Lowered by ~40% toward the gorge so the near spur frames the summit instead of rivalling it.
    near_raw = PEAK["layers"][3]["ridge"]
    near = ridge_pts([680 + (v - 680) * 0.6 for v in near_raw], ymap, tol=3.0)
    nd = path(near + [(1600, H + 10), (0, H + 10)])
    s.p(nd, c["spur"])
    nc = s.clip(nd)
    s.add(f'<g clip-path="url(#{nc})">')
    facets(s, near, 900, c["spur2"], lt, lean=0.3)
    # broken grass ledges following the slope at different heights and lengths (ref-1's near spur: tawny
    # grass banded by rock steps)
    lg = random.Random(12)
    for (x0, x1, y0, th) in [(880, 1600, 648, 22), (1040, 1500, 712, 14), (680, 1000, 650, 13), (1200, 1600, 560, 16)]:
        pts_t, pts_b = [], []
        n = 6
        for k in range(n + 1):
            t = k / n
            x = x0 + (x1 - x0) * t
            y = y0 - (x - x0) * 0.24 + lg.uniform(-3, 3)
            w = th * math.sin(math.pi * (0.1 + 0.8 * t)) * lg.uniform(0.6, 1.2) + 1
            pts_t.append((x, y))
            pts_b.append((x, y + w))
        s.p(path(pts_t + pts_b[::-1]), c["spur_lit"])
    # the forest line: fir forest fills the lower part of the spur with a scalloped top edge
    fl = [(x, 770 - 0.08 * x + 6 * math.sin(x / 19.0) + 4 * math.sin(x / 7.0)) for x in range(-20, 1641, 12)]
    s.p(path(fl + [(1640, H + 10), (-20, H + 10)]), c["forest"])
    fl2 = [(x, 820 - 0.05 * x + 4 * math.sin(x / 13.0 + 1)) for x in range(-20, 1641, 12)]
    s.p(path(fl2 + [(1640, H + 10), (-20, H + 10)]), c["forest2"])
    s.add("</g>")

    # ---- near: the Tengboche meadow, a chorten, the gompa's corner, birches and a fir, prayer flags
    m1 = [(-10, 862), (400, 872), (900, 880), (1300, 872), (1610, 856)]
    s.p(smooth_path(m1, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["meadow"])
    s.p(smooth_path([(-10, 930), (600, 940), (1100, 925), (1610, 905)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["meadow2"])
    s.p(smooth_path([(-10, 990), (700, 1000), (1610, 960)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["meadow3"])
    # trail worn through the grass
    s.p(f"M560,{H + 10} C620,960 700,905 820,878 L840,879 C740,910 690,960 680,{H + 10} Z", c["meadow3"])

    # chorten: whitewashed dome on a stepped plinth, gold spire (a ~6 m structure at ~40 m)
    cx, cy = 330, 880
    s.add(f'<g transform="translate({cx},{cy}) scale(1.45) translate({-cx},{-cy})">')
    s.rect(cx - 52, cy - 16, 104, 16, c["wall"])
    s.rect(cx - 40, cy - 30, 80, 14, c["wall"])
    s.p(f"M{cx - 34},{cy - 30} C{cx - 34},{cy - 72} {cx + 34},{cy - 72} {cx + 34},{cy - 30} Z", c["wall"])
    s.rect(cx - 13, cy - 76, 26, 12, c["wall"])
    s.p(path([(cx - 8, cy - 76), (cx, cy - 128), (cx + 8, cy - 76)]), c["gold"])
    s.rect(cx - 6, cy - 72, 4, 5, c["trim"])
    s.rect(cx + 2, cy - 72, 4, 5, c["trim"])
    shade_x = cx if lt == "left" else cx - 52
    s.rect(shade_x, cy - 16, 52, 16, c["trim"], 'fill-opacity="0.18"')
    s.add("</g>")

    # the gompa's corner at the right edge: white walls, a red-trimmed band under a tiered red roof
    gx, gy = 1320, 870
    s.rect(gx, gy - 92, 320, 92, c["wall"])
    s.rect(gx, gy - 92, 320, 16, c["trim"])
    s.p(path([(gx - 24, gy - 92), (gx + 40, gy - 128), (1640, gy - 128), (1640, gy - 92)]), c["roof"])
    s.p(path([(gx + 70, gy - 128), (gx + 110, gy - 150), (1640, gy - 150), (1640, gy - 128)]), c["roof"])
    s.p(path([(gx + 160, gy - 150), (gx + 175, gy - 180), (gx + 190, gy - 150)]), c["gold"])
    for k in range(4):
        wx = gx + 30 + k * 70
        s.rect(wx, gy - 64, 24, 30, c["win"] or c["trim"])
        s.rect(wx - 4, gy - 68, 32, 4, c["trim"])
    if c["win"]:
        s.circle(gx + 150, gy - 50, 140, s.rgrad([(0, c["win"], 0.18), (1, c["win"], 0)], gx + 150, gy - 50, 140))

    # a Himalayan fir framing the left edge (they grow at the meadow's edges, never on the open grass)
    fx, fy = 70, 900
    s.rect(fx - 6, fy - 60, 12, 70, c["trim"])
    for k in range(9):
        w = 20 + k * 11
        y = fy - 420 + k * 42
        s.p(path([(fx, y - 30), (fx + w, y + 34), (fx + w * 0.5, y + 28), (fx, y + 40), (fx - w * 0.5, y + 28), (fx - w, y + 34)]), c["fir"])
    # autumn birches: small golden crowns at the meadow's far edge, one metre scale (~10 m at ~80 m)
    br = random.Random(8)
    for bx in [560, 612, 660, 980, 1034]:
        by = 872 + br.uniform(-3, 3)
        h = br.uniform(60, 78)
        s.p(path([(bx - 2.5, by), (bx + 2.5, by), (bx + 1, by - h * 0.7), (bx - 1, by - h * 0.7)]), c["trim"])
        cumulus(s, bx, by - h * 0.55, 34, 18, int(bx), c["birch"], c["birch2"], light=-1 if lt == "left" else 1,
                flat=0.2, aspect=0.8)

    # prayer flags from a pole by the chorten to the gompa roof
    def string(x0, y0, x1, y1, sag, n, seed):
        g = random.Random(seed)
        pts = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)) for t in [k / n for k in range(n + 1)]]
        s.add(f'<path d="{smooth_path(pts, close=False)}" stroke="{c["string"]}" stroke-width="1.6" fill="none"/>')
        for k in range(1, n):
            x, y = pts[k]
            sk = g.uniform(-2, 2)
            s.p(path([(x - 7, y), (x + 7, y + 1), (x + 7 + sk, y + 17), (x - 7 + sk, y + 16)]), c["flags"][k % 5])
    s.add(f'<path d="M{cx + 100},{cy} L{cx + 100},{cy - 190}" stroke="{c["string"]}" stroke-width="4"/>')
    string(cx + 100, cy - 188, gx + 30, gy - 120, 70, 30, 1)
    string(cx + 100, cy - 180, cx - 75, cy - 20, 10, 8, 2)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "ama-dablam", "dusk")
    print("mean s", sum(t) / len(t))
