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
import galib
import kit_posters as kp
import kit_posters_rainier as kr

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
        moon = (1180, 120)  # c3: moved left so its glitter falls on open water, not behind the right tree island
        stars(s, random.Random(29), 240, 420, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        __import__("galib").glow(s, *moon, 120, "#c9c3ef", 0.35)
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
        # c4 (lead: the fins read as a row of near-identical pyramids): each cleaver head gets its own form: a tall
        # buttress, a broad shoulder with a notch, a twin head, or a low knob half buried in the ice
        kind = r2.choices(["peak", "shoulder", "twin", "buried"], [3, 3, 2, 2])[0]
        tip = r2.uniform(10, 34) * (r2.uniform(0.3, 0.7) if r2.random() < 0.4 else 1.0)
        if kind == "peak":
            tip *= r2.uniform(1.0, 1.4)
        elif kind == "buried":
            line += r2.uniform(24, 46)
            tip = r2.uniform(6, 14)
        tpx, tpy = x - (x - sx) * tip / 900.0, line - tip
        ws = r2.uniform(0.6, 1.8)   # head width
        if kind == "shoulder":
            # a long, nearly level shoulder ending in a notch before the head (asymmetric, broad)
            edge.append((x + 8 * ws, line + 6))
            edge.append((tpx + 2, tpy))
            edge.append((x - 14 * ws, tpy + tip * 0.22))
            edge.append((x - 26 * ws, tpy + tip * 0.38))
            edge.append((x - 34 * ws, tpy + tip * 0.3))
            edge.append((x - 48 * ws, line + 4))
        elif kind == "twin":
            t2 = tip * r2.uniform(0.45, 0.75)
            edge.append((x + 10 * ws, line + 6))
            edge.append((tpx + 2, tpy))
            edge.append((x - 9 * ws, line - tip * 0.35))
            edge.append((x - 18 * ws, line - t2))
            edge.append((x - 30 * ws, line + 4))
        else:
            # asymmetric shoulder: a long gentle rise on the shaded (left) side, a short steep drop on the lit side
            edge.append((x + 8 * ws, line + 6))
            edge.append((tpx + 2, tpy))
            edge.append((x - 10 * ws, line - tip * 0.45))
            edge.append((x - 22 * ws, line + 4))
        gap = r2.uniform(100, 290)
        fx = x - gap * r2.uniform(0.42, 0.58)
        floor = 508.0  # the forest wall's tops
        # c4 polish: the snow edge between a head and the next tongue was a level ruled run (read as a flat-topped
        # box); it now falls toward the tongue in a low step (own rng, so the cleaver layout is unchanged)
        _rj = random.Random(int(x * 7) + 3)
        _xa = x - 50 * ws
        _xb = fx + 100
        if _xa - _xb > 30:
            _u = _rj.uniform(0.3, 0.6)
            edge.append((_xa - (_xa - _xb) * _u, line - _rj.uniform(-6, 12)))
            edge.append((_xa - (_xa - _xb) * min(0.95, _u + 0.15), line + _rj.uniform(4, 12)))
        if r2.random() < 0.85 or abs(fx - sx) < 380:
            fw = r2.uniform(26, 96) * max(0.6, 1 - abs(fx - sx) / 1400)   # c4: tongues of very different widths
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
        mid = (cx + cl * 0.5 + rl.uniform(-22, 22), ay_ + (520 - ay_) * rl.uniform(0.35, 0.65))
        s.p(path([(tx_ + 3, ty_ + 6), (ax_ + aw * 0.3, ay_), (ax_ + al, 520), (cx + cl, 520), mid, (cx, ay_ + 4)]),
            c["rock_lit"])
    # g-details-a-rainier: the cleavers' own grain (Krollmann src-27 rock as fall-line crayon ribs): rock ribs in the
    # dark ink following the fall line away from the summit, then ledge steps across them (lit lip over a shade step)
    # c4 polish (reviewers: the same comma stroke everywhere reads as a stamp): the strokes gather in gully patches
    # of uneven length and leave bare rock between (a 2-D clumping field), instead of an even sprinkle
    def _clump(x, y):
        v = math.sin(x / 41.0 + y / 29.0) * math.sin(x / 17.0 - y / 53.0) + 0.35 * math.sin(x / 9.0 + y / 13.0)
        return max(0.0, min(1.0, (v + 0.1) * 1.6))
    for side, x0_, x1_, slope_ in ((-1, -40, sx, -1.9), (1, sx, 1640, 1.9)):
        kp.crayon(s, dd, (x0_, sy + 60, x1_, 560), c["rock2"], 71 + side, step=11, ln=(8, 46), wd=3.0,
                  slope=slope_, density=0.85, fade=_clump)
    # (c3: ledge steps across the cleavers read as pasted shelves at app size; the fall-line ribs carry the grain)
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
    shd = smooth_path([(-60, sy - 40)] + bnd + [(-60, base + 30)])
    s.p(shd, c["snow_shade"])
    # c3 (lead: the hero had become the flat part): the shaded west flank gets its own structure, spur by spur. Each
    # spur falls from the crest down-left: a paler sunlit crest strip on its summit side, a deeper shade gully on
    # the other, widening as it falls (no straight cuts; each spur its own length, lean and width)
    shc = s.clip(shd)
    s.add(f'<g clip-path="url(#{shc})">')
    deep = galib.mix(c["snow_shade"], c["rock2"], 0.2)
    pale = galib.mix(c["snow_shade"], c["snow"], 0.3)
    rsp = random.Random(17)
    # c3 polish: long straight parallel spurs read as stripes; now a few short spurs whose centre line steepens as it
    # falls (radiating from the crown, curving to the fall line), widening from a point, kept out of the title area
    for d in (60, 175, 300):
        x0s = sx - d + rsp.uniform(-12, 12)
        y0s = cf(x0s) + 4
        ln = rsp.uniform(110, 170)
        ang = rsp.uniform(0.5, 0.75) + d / 900
        wd = rsp.uniform(16, 26)
        cl = [(x0s - ln * ang * (t - 0.45 * t * t), y0s + ln * t) for t in [i / 8 for i in range(9)]]
        wl = [wd * (i / 8) ** 0.7 for i in range(9)]
        left = [(x - w, y + w * 0.2) for (x, y), w in zip(cl, wl)]
        right = [(x + w * 0.45, y - w * 0.1) for (x, y), w in zip(cl, wl)]
        s.p(smooth_path(cl + left[::-1]), deep)
        s.p(smooth_path(right + [(x + 2, y + 1) for x, y in cl[::-1]]), pale)
    out = []
    for k in range(9):   # crevasse rows on the shaded flank, in the deep shade ink (outside the title area)
        ax = sx - rsp.uniform(40, 300)
        ay = cf(ax) + rsp.uniform(60, 170)
        ww, bow, th = rsp.uniform(18, 34), rsp.uniform(4, 8), rsp.uniform(2.6, 3.4)
        out.append(f"M{ax - ww:.1f},{ay + ww * 0.25:.1f} Q{ax:.1f},{ay + bow * 2:.1f} {ax + ww:.1f},{ay - ww * 0.25:.1f} "
                   f"Q{ax:.1f},{ay + bow * 2 - th * 2:.1f} {ax - ww:.1f},{ay + ww * 0.25:.1f} Z")
    s.p(" ".join(out), deep)
    s.add("</g>")
    # g-details-a-rainier: the three lit-side cleaver shadows were straight wedges (read as pasted stripes); each is
    # now a spur whose centre line steepens as it falls, its shade on the side away from the sun widening downhill,
    # with a thin pale crest strip on the lit side
    for (cx0, ln, ang, w0) in [(sx + 150, 170, 0.45, 26), (sx + 330, 125, 0.78, 30), (sx + 520, 150, 0.32, 22)]:
        cy0 = cf(cx0) + 2
        ln *= 1.9   # run each spur down to the rock below (ends mid-face read as hanging claws)
        cl = [(cx0 + ln * ang * 0.8 * (t - 0.25 * t * t), cy0 + ln * t) for t in [i / 8 for i in range(9)]]
        wl = [w0 * 1.2 * (i / 8) ** 0.6 for i in range(9)]
        s.p(smooth_path(cl + [(x - w, y + w * 0.15) for (x, y), w in zip(cl[::-1], wl[::-1])]), c["snow_shade"])
        s.p(smooth_path([(x - w * 0.45, y + w * 0.1) for (x, y), w in zip(cl, wl)] +
                        [(x - 2, y) for x, y in cl[::-1]]), galib.mix(c["snow_shade"], c["rock2"], 0.2))
    # g-details-a-rainier: glacier grain. Crevasse arcs bowed downhill in staggered rows on each tongue (ice falls
    # where the tongue steepens) and a bergschrund under the crown; each arc a tapering lens (>= 3 units thick),
    # in the snow-shade ink, sized by its own seed (no stamped comma).
    rc = random.Random(31)
    arcs = []
    for (fx_, fw_, ln_, line_, _, _) in ribs:
        depth_ = 508.0 - line_
        for q in range(rc.randint(3, 6)):
            t = rc.uniform(-0.6, 0.85)
            ay = line_ + depth_ * t
            if ay < cf(fx_) + 30 or ay > 505:
                continue
            ww = fw_ * (1.2 - 0.6 * max(0.0, t)) * rc.uniform(0.5, 0.9)
            ax = fx_ + ln_ * max(0.0, t) + rc.uniform(-0.25, 0.25) * fw_
            arcs.append((ax, ay, ww, rc.uniform(5, 10), rc.uniform(2.6, 3.8), max(-0.3, min(0.3, (ax - sx) * 0.002))))
    for k in range(5):   # bergschrund + the upper ice-fall rows under the crown (Nisqually / Ingraham heads)
        ax = sx + rc.uniform(-260, 380)
        arcs.append((ax, cf(ax) + rc.uniform(40, 80), rc.uniform(26, 48), rc.uniform(5, 9), rc.uniform(2.8, 3.6),
                     max(-0.3, min(0.3, (ax - sx) * 0.002))))
    for k in range(8):   # c3 polish: the Emmons / Fryingpan snow under Little Tahoma was a flat white field
        ax = rc.uniform(1330, 1600)
        arcs.append((ax, cf(ax) + rc.uniform(45, 135), rc.uniform(18, 36), rc.uniform(4, 8), rc.uniform(2.6, 3.4),
                     0.12 + 0.08 * math.sin(ax)))   # gentle tilt (far from the summit the radial tilt made scratches)
    out = []
    for ax, ay, ww, bow, th, tilt in arcs:
        p0, p1 = (ax - ww, ay - ww * tilt), (ax + ww, ay + ww * tilt)
        out.append(f"M{p0[0]:.1f},{p0[1]:.1f} Q{ax:.1f},{ay + bow * 2:.1f} {p1[0]:.1f},{p1[1]:.1f} "
                   f"Q{ax:.1f},{ay + bow * 2 - th * 2:.1f} {p0[0]:.1f},{p0[1]:.1f} Z")
    s.p(" ".join(out), c["snow_shade"])
    s.add("</g>")
    # Gibraltar Rock: a ragged dark rock band right of the crown, falling along its cleaver (no pasted slab)
    gx = dxm(875)
    gy = cf(gx)
    rg = random.Random(3)
    left_e, right_e = [], []
    for k in range(9):
        t = k / 8.0
        px, py = gx + 6 + 62 * t, gy + 6 + 118 * t
        w = (9 + 12 * math.sin(math.pi * min(1.0, t * 1.4))) * (1 - 0.6 * t) * 1.35   # c4: broader (read as a blade)
        left_e.append((px - w * 0.7 + rg.uniform(-3, 3), py + rg.uniform(-3, 3)))
        right_e.append((px + w + rg.uniform(-3, 3), py - 4 + rg.uniform(-3, 3)))
    s.p(path(left_e + right_e[::-1]), c["rock2"])
    # g-details-a-rainier: Gibraltar Rock was one flat dark blade; its sun-facing (right) third is now a lit rock
    # plane with a kinked edge, and two snow ledges lie across the band (seated on the rock, tilted with it)
    mid_e = [((l[0] + r_[0] * 2) / 3 + rg.uniform(-1.5, 1.5), (l[1] + r_[1] * 2) / 3) for l, r_ in zip(left_e, right_e)]
    s.p(path(mid_e + right_e[::-1]), c["rock_lit"])
    for k_, t_, th_ in ((2, 0.7, 5.0), (4, 0.5, 3.5), (6, 0.75, 4.5)):   # c4: three thicker ledges (read at app size)
        (lx0, ly0), (rx0, ry0) = left_e[k_], right_e[k_]
        wx = (rx0 - lx0) * t_
        s.p(path([(lx0 + 1, ly0 - 1), (lx0 + wx, ly0 + (ry0 - ly0) * t_ - th_), (lx0 + wx - 3, ly0 + (ry0 - ly0) * t_ + 1.0),
                  (lx0 + 2, ly0 + th_)]), c["snow"])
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
            __import__("galib").glow(s, mx + dx, my, 8, c["lamp"], 0.4)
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

    # g-details-a-rainier: the forest across the water as layered stands of subalpine fir and mountain hemlock
    # spires (Krollmann src-27 / Powell src-24): a far stand of small notched spires with lit chevron tips riding a
    # dark bench rooted at the dome's foot, then a nearer, taller stand in groups with clearings, lit on the sun side.
    K = kr.RINKS[mode]
    s.p(path([(x, near_y(x) + 3) for x in range(-20, 1641, 20)] + [(1640, WATER + 2), (-20, WATER + 2)]), K["fir_far"][2])
    kr.spire_stand(s, -20, 1630, lambda x: near_y(x) + 4, (13, 25), K["fir_far"], 41, L=1, step=(5, 10),
                   w=(0.22, 0.3), gaps=())
    base2 = lambda x: WATER - 18 + 5 * math.sin(x / 83.0) + 3 * math.sin(x / 29.0)
    # mid stands between the two (c3: an empty dark slab lay between the far and the near stand): three rows of
    # spires stepping down the slope, each nearer row taller and greener, dense enough that crowns ride on crowns
    gul = [(205, 0.6), (575, -0.4), (930, 0.5), (1290, -0.3), (1530, 0.4)]   # avalanche gullies down the slope
    for k, f in enumerate((0.22, 0.47, 0.72)):
        bf = (lambda f_: (lambda x: near_y(x) + 4 + (base2(x) - near_y(x) - 4) * f_ + 4 * math.sin(x / (41.0 + 17 * f_))))(f)
        Rk = [galib.mix(a, b, f * 0.8) for a, b in zip(K["fir_far"], K["fir"])]
        gaps = [(gx_ + lean * 60 * f - (5 + 16 * f), gx_ + lean * 60 * f + (5 + 16 * f)) for gx_, lean in gul]
        kr.spire_stand(s, -20, 1630, bf, (15 + 18 * f, 27 + 30 * f), Rk, 43 + k, L=1, step=(4, 8 + 3 * f),
                       w=(0.2, 0.27), clump=0.15, bench=False, gaps=gaps,
                       hemlock=[galib.mix(a, b, 0.5) for a, b in zip(K["hemlock"], Rk)],
                       groups={"sunlit": [galib.mix(a, b, 0.4 + 0.5 * f) for a, b in zip(Rk, K["fir_sun"])]})
    s.p(path([(x, base2(x) - 20) for x in range(-20, 1641, 40)] + [(1640, WATER + 2), (-20, WATER + 2)]), K["fir"][3])
    kr.spire_stand(s, -20, 1630, base2, (30, 62), K["fir"], 42, L=1, step=(5, 11), w=(0.17, 0.24), clump=0.3,
                   hemlock=K["hemlock"], bench=False, groups={"sunlit": K["fir_sun"]})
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
        moon_path(s, 1160, WATER + 10, WATER + 170, 18, 60, c["streak"], 0.6, random.Random(99))

    # ---- near bank (g-details-a-rainier): the Reflection Lakes shore as the posters draw it. A meadow bank rising
    # into both corners (calm low strip in the middle), tree islands of fir and hemlock spires on the knolls,
    # boulders with lit tops and tufts, lupine / paintbrush / avalanche-lily drifts, the Wonderland Trail boardwalk
    # along the shore with two hikers, a marmot on the left boulder and a deer at the right island.
    KP = kp.INKS[mode]
    night = mode == "night"
    L = 1
    M = K["meadow"]

    def bank_top(x):
        # rounded knolls (smoothstep shoulders), not straight ramps
        sm = lambda t: t * t * (3 - 2 * t)
        lk = sm(max(0.0, min(1.0, 1 - x / 520.0)))
        rk = sm(max(0.0, min(1.0, (x - 1080) / 520.0)))
        # c3 polish (calm foot 0.081 > 0.06): the middle shore raised 40 units so the boardwalk and walkers sit
        # above the plan-line strip; the corners keep their heights
        return 908 + 6 * math.sin(x / 140.0) - 110 * lk - 160 * rk + (9 * math.sin(x / 37.0) + 6 * math.sin(x / 13.0 + 1)) * (lk + rk) ** 0.5

    calm = lambda x, y: 240 < x < 1360 and y > 896
    bd = kr.bank_band(s, -10, 1610, bank_top, H + 10, M, 33, L, calm=calm)
    # the calm strip keeps a quiet litho grain in a near ink (a flat empty field read as unfinished)
    kp.crayon(s, bd, (230, 896, 1370, H + 10), galib.mix(M[1], M[2], 0.75), 37, step=14, ln=(14, 30), wd=3.0,
              slope=0.04, density=0.5)
    # sedge and a lit lip along the knolls' waterline, so the shore edge is a living line, not a ruled ramp
    kp.sedge_row(s, -10, 240, lambda x: bank_top(x) + 2, M, 35, L, step=(9, 16), h=(8, 15))
    kp.sedge_row(s, 1360, 1610, lambda x: bank_top(x) + 2, M, 36, L, step=(9, 16), h=(8, 15))
    # c4 (lead: the near meadow read flat green with tiny dots): sedge, rush and heather drifts in perspective on
    # the knolls and corners, outside the calm strip
    kr.meadow_drifts(s, -10, 1610, bank_top, H, M, 44, calm, n=320,
                     heather=galib.mix(M[0], "#8a8cc4", 0.35) if night else "#9a8048")
    # the boardwalk along the shore from the left knoll onto the right knoll (drawn before the islands and rocks,
    # which overlap it), narrowing into the distance
    bw_pts = [(-10, 880), (160, 893), (360, 908), (560, 916), (760, 919), (960, 916), (1120, 902), (1230, 880),
              (1320, 856), (1380, 834)]
    kr.boardwalk(s, bw_pts, 22, 9, K["board"], L)
    # tree islands: big spires on the knolls (right island taller, nearer), each seated by its own ground shadow
    for (x0_, x1_, hr, sd) in [(-30, 250, (150, 260), 61), (1260, 1640, (210, 360), 62)]:
        g_ = random.Random(sd)
        xs_ = sorted(g_.uniform(x0_ + 20, x1_ - 20) for _ in range(5))
        for i, x in enumerate(xs_):
            hh = g_.uniform(*hr) * (0.65 if i % 2 else 1.0)
            hem = i == 2
            yb = bank_top(x) + g_.uniform(4, 12)
            sw = hh * 0.2
            s.p(smooth_path([(x - sw, yb + 1), (x - sw * 0.2, yb - 4), (x + sw * 1.6, yb - 1), (x + sw * 1.2, yb + 5),
                             (x - sw * 0.4, yb + 5)]), M[3])
            kr.fir_spire(s, x, yb, hh, K["hemlock"] if hem else K["fir"], g_.randint(0, 99999),
                         L, w=g_.uniform(0.17, 0.22), nod=1.0 if hem else 0.0)
    # boulders seated in the bank (bigger toward the corners and the viewer)
    # (c3 measure: the calm foot under the plan line was busy 0.156 > 0.06, so rocks, tufts, flowers and sedge keep
    # out of x 240-1360 below y 902; only the boardwalk and its hikers cross it)
    # c3 polish: rocks, flowers and corner tufts are drawn in one pass sorted by their foot y, so a drift behind a
    # boulder no longer sits on top of it; the lower corners get near tufts and lily drifts (they were empty turf)
    items = []
    for (bx, dy, bw, sd) in [(200, 36, 74, 71), (120, 74, 40, 72), (1400, 26, 56, 73), (1580, 60, 70, 74),
                             (60, 150, 120, 75), (1500, 170, 130, 76), (46, 16, 80, 78)]:
        items.append((bank_top(bx) + dy, "rock", (bx, bw, sd)))
    rf = random.Random(81)
    for (x0_, x1_, n_) in [(0, 470, 24), (1150, 1600, 26)]:
        for q in range(n_):
            x = rf.uniform(x0_, x1_)
            y = bank_top(x) + rf.uniform(25, 120) * (1.0 + 0.6 * abs(x - 800) / 800)
            r = rf.random()
            sd = rf.randint(0, 99999)
            if y > H - 30 or calm(x, y):
                continue
            items.append((y, "flower", (x, r, sd)))
    for q in range(60):   # tufts over the feet, denser and larger toward the viewer
        x = rf.uniform(-10, 1610)
        t = rf.random() ** 0.7
        y = bank_top(x) + 4 + (H - 20 - bank_top(x)) * t * (0.35 if 320 < x < 1150 else 1.0)
        sd = rf.randint(0, 99999)
        if not calm(x, y):
            items.append((y, "tuft", (x, 7 + 13 * t, sd)))
    rc_ = random.Random(83)
    for (x0_, x1_) in [(-10, 240), (1360, 1610)]:   # near corners: big tufts and lily drifts
        for q in range(22):
            x = rc_.uniform(x0_, x1_)
            y = rc_.uniform(max(bank_top(x) + 60, 930), H - 8)
            sd = rc_.randint(0, 99999)
            if rc_.random() < 0.3:
                items.append((y, "lily", (x, sd)))
            else:
                items.append((y, "tuft", (x, rc_.uniform(16, 26), sd)))
    for y, kind, a_ in sorted(items, key=lambda q: q[0]):
        if kind == "rock":
            bx, bw, sd = a_
            kr.boulder(s, bx, y, bw, bw * 0.55, KP, sd, L, shadow_ink=M[3])
        elif kind == "flower":
            x, r, sd = a_
            sz = 22 + 26 * (y - 760) / 260
            if r < 0.45:
                kr.lupine(s, x, y, sz, K["lupine"], M, sd, L)
            elif r < 0.75:
                kr.paintbrush(s, x, y, sz * 1.7, K["brush"], M, sd, L)   # c4: larger (small at app size)
            else:
                kr.lily_drift(s, x, y, 40 + sz, 8 + sz * 0.3, K["lily"], sd, n=6)
        elif kind == "lily":
            x, sd = a_
            kr.lily_drift(s, x, y, 60, 14, K["lily"], sd, n=7)
        else:
            x, hh, sd = a_
            kp.tuft(s, x, y, hh, M, sd, L)
    # the boardwalk along the shore from the left knoll toward the right island, narrowing into the distance
    # (the boardwalk is drawn above, under the islands)
    with galib.mark(s, "trail-hikers", "people"):
        for (hx, hy, hh, f, sd) in [(620, 916, 58, 1, 91), (690, 917, 52, 1, 92)]:
            kp.hiker(s, hx, hy, hh, K["coat"], K["coat2"], KP["trunk"][3], K["skin"], sd, facing=f, L=L,
                     pack=KP["timber"][1], hat=KP["trunk"][2])
    if night:
        with galib.mark(s, "hiker-headlamps", "lights"):
            for (hx, hy, hh) in [(620, 916, 58), (690, 917, 52)]:
                galib.glow(s, hx + 1.5, hy - hh * 0.83, 12, K["lamp"], 0.45)
                s.circle(hx + 2, hy - hh * 0.83, 2.2, K["lamp"])
        # climbers' headlamps strung up the Disappointment Cleaver route above Camp Muir (summit pushes start
        # near midnight): a short broken line of tiny lamps, never a ruled row
        with galib.mark(s, "route-headlamps", "lights"):
            rh = random.Random(5)
            for k in range(6):
                t = k / 5.0
                lx_ = gx - 22 + 40 * t + rh.uniform(-3, 3)
                ly_ = gy + 112 - 70 * t + rh.uniform(-2, 2)
                galib.glow(s, lx_, ly_, 5, K["lamp"], 0.4)
                s.circle(lx_, ly_, 1.4, K["lamp"])
    with galib.mark(s, "marmot", "animals"):
        # sits on the near corner boulder's lit top (on the small knoll boulder, drifts in front hid its seat)
        kr.marmot(s, 52, bank_top(60) + 150 - 120 * 0.55 + 7, 52, K["marmot"], 5, L, facing=1)
    # (a grazing deer was tried and dropped: its flat-topped body read as a table at app size)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "rainier", "dawn")
    print("mean s", sum(t) / len(t))
