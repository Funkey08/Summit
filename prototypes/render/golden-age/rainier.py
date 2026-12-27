"""Mount Rainier from Reflection Lakes, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python rainier.py
References: references/rainier/notes.md; ref-1/ref-2 (the broad flat-topped dome above a wall of narrow conifer
spires, Gibraltar Rock and Little Tahoma the darkest masses, glaciers between rock cleavers, the lake mirroring it).
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, mirror, stars, render_all, cloud_mass, moon_path)
from everest import facets

PEAK = load_peak("rainier")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 600 + (y - HZ) * 0.8


# c4 (lead review: "a small band over a large forest and lake"): the dome is drawn 1.2x larger about the summit
# (same 0.96 = 0.8 x 1.2 vertical-to-horizontal ratio as before, so the true broad shape is kept), the summit moved
# to ~60% width, and the forest wall pressed down so the glaciated flanks show to the tree line.
XS, X0, DX, Y0, YS = 1.2, 880.0, 820.0, 212.0, 0.93  # c8 (lead: 'the dome very large'): ~40 px lower


def dxm(x):
    return X0 + (x - DX) * XS


def dym(y):
    return Y0 + (y - 228.0) * YS


def dome_pts(raw, tol):
    """c5 (lead fault: the west flank was one straight ramp to a sharp summit corner): the crest is lifted onto a
    broad convex dome about the summit (flat crown, shoulders that round over), never lowered, so Point Success and
    the rounded crown of ref-1/ref-2 read; the outer flanks keep the true data line."""
    pts = [(dxm(i * 4.0), dym(raw[i])) for i in range(401)]
    sx, sy = min(pts, key=lambda p: p[1])
    out = []
    for x, y in pts:
        span, hh = (640.0, 262.0) if x < sx else (780.0, 300.0)
        u = abs(x - sx) / span
        if u < 1:
            d = sy + 3 + hh * (max(0.0, u - 0.07) / 0.93) ** 1.75
            y = min(y, d)
        out.append((x, y))
    from poster import dp
    return dp(out, tol)


def crest_fn(pts):
    def f(x):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return pts[0][1] if x < pts[0][0] else pts[-1][1]
    return f


PAL = {
    "noon": dict(
        sky=[(0, "#285ca8"), (0.6, "#70a4d6"), (1, "#d6e6ee")],
        snow="#fbfbf6", snow_shade="#b8c4e0", rock="#7e7486", rock_lit="#a2969e", rock2="#5e5468", far="#8a9ac0",
        fir="#34584a", fir2="#1a3024", snag="#d8d2c2", meadow="#8a9a4a", lake=[(0, "#2e6aa8"), (1, "#163e74")],
        tint="#173f78", tint_a=0.42, streak="#a6c8e6", bank="#6e7a36", bank2="#566028", berry="#a4523a",
        lupine="#7a62b0", cloud="#fcfbf6", cloud_under="#cad4e6", lamp=None, light="right"),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        snow="#d4daf6", snow_shade="#8890c6", rock="#3a3a70", rock_lit="#4e5088", rock2="#2a2a5a", far="#2e3266",
        fir="#151a3e", fir2="#080a20", snag="#4a4c80", meadow="#1c1e46", lake=[(0, "#181d52"), (1, "#090c2c")],
        tint="#0a0d2e", tint_a=0.45, streak="#f2e2ac", bank="#14163a", bank2="#0e1030", berry="#3a1c3a",
        lupine="#2c2856", cloud="#a2a8da", cloud_under="#6a70ac", lamp="#ffcf6a", light="right"),
    "dawn": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        snow="#ffd6c4", snow_shade="#a898cc", rock="#8a5a6e", rock_lit="#b07a82", rock2="#64425a", far="#7c6a9e",
        fir="#302a46", fir2="#1a162a", snag="#c8a0a0", meadow="#6a5a48", lake=[(0, "#8a72aa"), (1, "#3a3c80")],
        tint="#3a3c7e", tint_a=0.38, streak="#ffd8aa", bank="#5a4438", bank2="#44322e", berry="#a84a36",
        lupine="#6a4e8a", cloud="#ffd8b8", cloud_under="#c890a6", lamp=None, light="right"),
}


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    WATER = 640.0
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if mode == "night":
        moon = (1330, 130)
        stars(s, random.Random(29), 240, 420, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")
    lt = c["light"]
    mark = s.mark()

    # ---- far Tatoosh/Cascade ridges low behind the shore (layer 1)
    far = ridge_pts(PEAK["layers"][1]["ridge"], lambda y: 470 + (y - HZ) * 0.8, tol=3.0)
    s.p(path(far + [(1600, WATER + 2), (0, WATER + 2)]), c["far"])

    # ---- the dome (layer 2): snow over grey-purple andesite, glaciers tonguing down between rock cleavers
    raw = PEAK["layers"][2]["ridge"]
    pts = dome_pts(raw, 2.0)
    base = 600
    dd = path(pts + [(1910, base), (-40, base)])
    s.p(dd, c["rock"])
    dc = s.clip(dd)
    s.add(f'<g clip-path="url(#{dc})">')
    sx, sy = min(pts, key=lambda p: p[1])
    # snow above a ragged line: long glacier tongues (Nisqually, Wilson, Kautz) with rock ribs between
    r2 = random.Random(6)
    edge = []
    ribs = []
    x = 1610.0
    cf = crest_fn(dome_pts(raw, 0.5))
    # c7 (auditor set09: 'below the snow one flat mauve block'): as in ref-1 the glaciers (Nisqually, Wilson,
    # Kautz...) run in long wide tongues nearly down to the forest, with narrower rock cleavers between them that
    # rise as ridges into the snow; each tongue leans away from the summit and narrows to a blunt snout.
    while x >= -10:
        crest = cf(x)
        # c8 (lead: 'rows of teeth along the dome'): fewer, broader cleavers whose snow line sits at varied heights
        line = crest + 96 + 50 * max(0.0, 1 - abs(x - sx) / 600) + r2.uniform(-34, 46)
        tip = r2.uniform(10, 34) * (r2.uniform(0.3, 0.7) if r2.random() < 0.4 else 1.0)
        tpx, tpy = x - (x - sx) * tip / 900.0, line - tip
        # asymmetric shoulder: a long gentle rise on the shaded (left) side, a short steep drop on the lit side
        edge.append((x + 8, line + 6))
        edge.append((tpx + 2, tpy))
        edge.append((x - 10, line - tip * 0.45))
        edge.append((x - 22, line + 4))
        gap = r2.uniform(120, 250)
        fx = x - gap * r2.uniform(0.42, 0.58)
        floor = 508.0  # the forest wall's tops
        if r2.random() < 0.85 or abs(fx - sx) < 380:
            fw = r2.uniform(40, 64) * max(0.6, 1 - abs(fx - sx) / 1400)
            depth = max(30.0, (floor - line) * r2.uniform(0.55, 1.05))
            lean = (fx - sx) * 0.12
            ribs.append((fx, fw, lean, line, tpx, tpy))
            # tapering tongue (wide where it leaves the snowfield, narrowing to a blunt snout; no parallel drip sides)
            edge += [(fx + fw, line + 2), (fx + fw * 0.62 + lean * 0.4, line + depth * 0.4),
                     (fx + fw * 0.3 + lean * 0.8, line + depth * 0.85), (fx + fw * 0.05 + lean, line + depth),
                     (fx - fw * 0.2 + lean * 0.85, line + depth * 0.92), (fx - fw * 0.55 + lean * 0.4, line + depth * 0.42),
                     (fx - fw, line + 3)]
        else:
            fw = r2.uniform(8, 15)
            edge += [(fx + fw, line), (fx, line - r2.uniform(17, 36)), (fx - fw, line + 1)]
        x -= gap
    snow = path([(1620, -10)] + edge + [(-20, -10)])
    # lit faces of the rock cleavers between the tongues (light from the right): each cleaver's right half is a paler
    # rock from its crest line to the next tongue, kinked once, so the rock reads as ridges, not one flat block
    rl = random.Random(14)
    for (ax_, aw, al, ay_, _, _), (bx_, bw, bl, by_, tx_, ty_) in zip(ribs, ribs[1:]):
        cx = ((ax_ - aw) + (bx_ + bw)) / 2.0
        if ax_ - cx > 360:
            continue
        cl = (cx - sx) * 0.13
        mid = (cx + cl * 0.5 + rl.uniform(-6, 6), ay_ + (520 - ay_) * 0.5)
        s.p(path([(tx_ + 3, ty_ + 6), (ax_ + aw * 0.3, ay_), (ax_ + al, 520), (cx + cl, 520), mid, (cx, ay_ + 4)]),
            c["rock_lit"])
    s.p(snow, c["snow"])
    sc = s.clip(snow)
    s.add(f'<g clip-path="url(#{sc})">')
    # c5 (lead fault: a ruler-straight vertical light/shade cut from the summit): the west flank's shade is bounded
    # by a curving, stepped glacier edge that falls down-left from the crown (as the ridges and lobes in ref-1), and
    # three cleaver shadows lean down-right on the lit side, each widening as it falls.
    rs = random.Random(12)
    bnd = []
    for k in range(12):
        t = k / 11.0
        bx = sx - 6 - 330 * t ** 1.25 + rs.uniform(-9, 9) * (k > 0)
        by = sy - 8 + (base - sy + 20) * t
        bnd.append((bx, by))
        if 0 < k < 11:
            bnd.append((bx - rs.uniform(10, 22), by + rs.uniform(10, 20)))
    s.p(smooth_path([(-60, sy - 40)] + bnd + [(-60, base + 30)]), c["snow_shade"])
    for (cx0, ln, ang, w0) in [(sx + 150, 170, 0.55, 26), (sx + 330, 150, 0.6, 30), (sx + 520, 120, 0.5, 24)]:
        cy0 = cf(cx0) + 2
        ex, ey = cx0 + ln * ang, cy0 + ln
        s.p(smooth_path([(cx0 - 3, cy0 - 4), (cx0 + 5, cy0 - 2), (cx0 + ln * ang * 0.5 + 4, cy0 + ln * 0.5),
                         (ex + w0 * 0.3, ey), (ex - w0, ey + 4), (cx0 + ln * ang * 0.45 - w0 * 0.55, cy0 + ln * 0.55)]),
            c["snow_shade"])
    s.add("</g>")
    # Gibraltar Rock: a ragged dark rock band right of the crown, falling along its cleaver (no pasted slab)
    gx = dxm(875)
    gy = cf(gx)
    rg = random.Random(3)
    left_e, right_e = [], []
    for k in range(9):
        t = k / 8.0
        px, py = gx + 6 + 62 * t, gy + 6 + 118 * t
        w = (9 + 12 * math.sin(math.pi * min(1.0, t * 1.4))) * (1 - 0.6 * t)
        left_e.append((px - w * 0.7 + rg.uniform(-3, 3), py + rg.uniform(-3, 3)))
        right_e.append((px + w + rg.uniform(-3, 3), py - 4 + rg.uniform(-3, 3)))
    s.p(path(left_e + right_e[::-1]), c["rock2"])
    for (ox, oy, ln) in []:  # c8: the two small outcrops read as floating slashes in the snow; dropped
        px0, py0 = gx + ox, cf(gx + ox) + oy
        s.p(path([(px0, py0), (px0 + 8, py0 - 3), (px0 + ln * 0.5 + 5, py0 + ln * 0.6), (px0 + ln * 0.45 + 1, py0 + ln),
                  (px0 + ln * 0.3 - 4, py0 + ln * 0.55), (px0 - 3, py0 + 8)]), c["rock2"])
    # (separate cleaver strokes read as ruler-straight scratches at this size; the snow line's rock ribs carry them)
    # Little Tahoma: the sharp dark pyramid on the right shoulder
    # c15: was one flat dark triangle; now a ragged rock peak (ref-1) with a lit east face and a shaded west face,
    # snow ledges across it and a broken snow hem where it rises out of the Emmons/Ingraham snow
    li = dxm(1327)
    ly = dym(raw[int(round(1327 / 4))])
    lt_ = random.Random(77)
    outline = [(li - 52, ly + 62), (li - 38, ly + 40), (li - 30, ly + 34), (li - 18, ly + 14), (li - 12, ly + 9),
               (li - 3, ly - 3), (li + 4, ly - 4), (li + 12, ly + 8), (li + 22, ly + 18), (li + 28, ly + 30),
               (li + 40, ly + 44), (li + 56, ly + 68)]
    od = path(outline)
    s.p(od, c["rock2"])
    lc = s.clip(od)
    s.add(f'<g clip-path="url(#{lc})">')
    # lit face: right of a kinked fall line from the summit
    s.p(path([(li + 1, ly - 4), (li - 2, ly + 16), (li + 4, ly + 30), (li - 1, ly + 48), (li + 6, ly + 74),
              (li + 70, ly + 74), (li + 70, ly - 10)]), c["rock_lit"])
    # snow ledges lying across both faces (tilted with the strata), and the ragged hem at the foot
    for (dy_, x0, x1, wd) in [(16, -14, 10, 2.5), (28, -24, -4, 3.0), (33, 6, 26, 2.5), (44, -30, 0, 3.5)]:
        y0 = ly + dy_
        s.p(path([(li + x0, y0), (li + (x0 + x1) / 2, y0 - wd * 0.6), (li + x1, y0 - 2), (li + x1 - 3, y0 + wd * 0.5),
                  (li + (x0 + x1) / 2, y0 + wd)]), c["snow"])
    hem = [(li - 80, ly + 90)]
    for k in range(15):
        x = li - 60 + k * 9
        hem.append((x, ly + 52 + 9 * math.sin(k * 1.9) + lt_.uniform(-5, 5) - (12 if k % 4 == 1 else 0)))
    hem.append((li + 85, ly + 90))
    s.add("</g>")
    # hem drawn outside the clip (snow on snow beyond the outline) so the clip edge leaves no seam at the foot
    s.p(path(hem), c["snow"])
    if c["lamp"]:
        # Camp Muir's huts lit high on the snowfield left of Gibraltar Rock (~3,100 m)
        mx, my = gx - 35, gy + 132
        for dx in (0, 7, 15):
            s.circle(mx + dx, my, 8, s.rgrad([(0, c["lamp"], 0.4), (1, c["lamp"], 0)], mx + dx, my, 8))
            s.rect(mx + dx - 1.5, my - 1.5, 3, 3, c["lamp"])
    s.add("</g>")
    # no flank cloud: a thin cloud_mass across the rock read as a floating white lens (cycle 11 review)

    # ---- the forested ridge across the water (layer 3): a wall of narrow subalpine fir spires, pressed low
    near = ridge_pts(PEAK["layers"][3]["ridge"], lambda y: 486 + (y - 432) * 0.55, tol=2.0)

    def near_y(x):
        for (xa, ya), (xb, yb) in zip(near, near[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return near[-1][1]

    # c5 (auditor set01: a uniform comb; lone spikes cut by the frame edges): spires of mixed heights, now and then a
    # taller one, tapering to the forest height near both edges; the far row is lighter so the rows separate.
    for (shift, col, hmin, hmax, seed) in [(0, "fir", 12, 34, 41), (46, "fir2", 18, 52, 42)]:
        fr = random.Random(seed)
        top = []
        x = -10.0
        while x < 1620:
            y = near_y(x) + shift + (WATER - 30 - near_y(x) - shift) * (0.0 if shift == 0 else 0.6)
            step = fr.uniform(6, 17)
            edge_k = max(0.25, min(1.0, min(x, 1600 - x) / 40.0))
            hh = fr.uniform(hmin, hmax) * (fr.uniform(1.3, 1.7) if fr.random() < 0.12 else fr.uniform(0.7, 1.0))
            top.append((x, y - fr.uniform(0, 4)))
            top.append((x + step * 0.5, y - hh * edge_k))
            x += step
        s.p(path(top + [(1620, WATER + 2), (-10, WATER + 2)]), c[col])
    # (white snags were dropped: at this size they read as stray vertical lines)
    # the thin far-shore meadow at the water
    s.p(path([(-10, WATER - 6)] + [(x, WATER - 7 + 1.5 * math.sin(x / 31.0)) for x in range(0, 1601, 40)]
             + [(1610, WATER - 6), (1610, WATER + 2), (-10, WATER + 2)]), c["meadow"])

    # ---- the lake mirrors the forest and the mountain
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, H))
    mirror(s, mark, WATER, c["tint"], c["tint_a"])
    # (c7: the random pale day streaks were dropped: they read as stray white lines on the water)
    if mode == "night":
        # c10: one continuous broken moon path (the separate bars read as a ladder)
        moon_path(s, 1300, WATER + 10, WATER + 170, 18, 60, c["streak"], 0.6, random.Random(99))

    # ---- near bank: a meadow strip with huckleberry turning red, lupine, and one small subalpine fir
    bk = [(-10, 948), (400, 962), (900, 972), (1300, 962), (1610, 948)]
    s.p(smooth_path(bk, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank"])
    s.p(smooth_path([(-10, 985), (600, 996), (1200, 992), (1610, 980)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z",
        c["bank2"])
    hb = random.Random(33)

    def bank_y(x):
        for (xa, ya), (xb, yb) in zip(bk, bk[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return bk[-1][1]
    for (x0, x1) in [(60, 330), (1010, 1150), (1380, 1560)]:  # huckleberry thickets in three patches
        x = x0
        while x < x1:
            w = hb.uniform(30, 80)
            y = bank_y(x) + hb.uniform(8, 22)
            h = w * hb.uniform(0.3, 0.55)
            # c5 (auditor: the most saturated thing in the frame): muted red with a darker underside
            s.p(smooth_path([(x - w / 2, y), (x - w * 0.3, y - h * 0.8), (x, y - h), (x + w * 0.3, y - h * 0.75), (x + w / 2, y)]),
                c["berry"])
            s.p(smooth_path([(x - w * 0.45, y), (x - w * 0.1, y - h * 0.3), (x + w * 0.35, y - h * 0.25), (x + w * 0.48, y)]),
                c["bank2"], 'fill-opacity="0.55"')
            x += w * hb.uniform(0.35, 0.6)
    for k in range(7):  # lupine in clumps: a leafy base and a few tapered flower spikes
        cx = 440 + k * 72 + hb.uniform(-18, 18)
        cy = bank_y(cx) + hb.uniform(14, 28)
        s.p(smooth_path([(cx - 16, cy), (cx - 8, cy - 9), (cx + 6, cy - 10), (cx + 16, cy)]), c["bank2"])
        for j in range(hb.randint(3, 5)):
            x = cx + hb.uniform(-11, 11)
            y = cy - 6
            h = hb.uniform(18, 30)
            s.p(smooth_path([(x - 4, y), (x - 3.5, y - h * 0.6), (x, y - h), (x + 3.5, y - h * 0.6), (x + 4, y)]), c["lupine"])
    # one young subalpine fir on the bank at the right (a narrow spire, ~4 m at ~25 m away)
    fx, fy = 1480, bank_y(1480) + 8
    s.p(path([(fx - 34, fy), (fx - 6, fy - 120), (fx, fy - 150), (fx + 6, fy - 120), (fx + 34, fy)]), c["fir2"])
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "rainier", "dawn")
    print("mean s", sum(t) / len(t))
