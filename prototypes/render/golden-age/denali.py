"""Denali from Reflection Pond (Wonder Lake), as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python denali.py
References: references/denali/notes.md; ref-1 (the broad white massif with two near-equal summit humps right of
centre, brown-violet foothills streaked with snow, a dark tundra band, a green sedge edge, the pond mirroring it all).
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, mirror, stars, render_all, cloud_mass, moon_path)
from everest import facets

PEAK = load_peak("denali")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 510 + (y - HZ) * 0.6  # c5: land lifted 80 px so the pond can mirror about the true shoreline


RAW = PEAK["layers"][2]["ridge"]
_SI = min(range(401), key=lambda i: RAW[i])
SX = _SI * 4.0
BASE = 520.0


def lift(x, y):
    """c5 (lead fault: a full-width even snow wall with no focal summit): the massif's height above its foot is
    raised up to 1.2x about Denali's summit, fading to the true line on the wings (poster licence, recorded)."""
    f = 1.0 + 0.2 * math.exp(-((x - SX) / 420.0) ** 2)
    return BASE - (BASE - y) * f


def summit_form(x, y):
    """c9 (auditor set13 'radial volcano dome'; ref-1): break the smooth dome top into Denali's real summit
    outline: the South Peak, a shallow saddle (Denali Pass side) and the North Peak just right of it, a little lower,
    then the steeper fall to the right; and one shoulder step on the long left ridge (Harper side)."""
    d = x - SX
    y += 13.0 * math.exp(-((d - 58) / 20.0) ** 2)    # the saddle; the North Peak beyond it keeps its true height
    y -= 9.0 * math.exp(-((d + 200) / 34.0) ** 2)    # a shoulder bump on the left ridge
    y += 8.0 * math.exp(-((d + 150) / 22.0) ** 2)    # and the notch behind it
    return y


def massif_pts(tol):
    pts = [(i * 4.0, summit_form(i * 4.0, lift(i * 4.0, ymap(RAW[i])))) for i in range(401)]
    from poster import dp
    return dp(pts, tol)


def facets_zig(s, pts, base, col, lean, rng):
    """Shade the left side of every crest (light from the right) like everest.facets, but the fall line from each
    top is a stepped, slightly wandering ridge line (ref-1's ribs and glacier lobes), never a ruler-straight cut."""
    n = len(pts)
    for i in range(1, n - 1):
        x, y = pts[i]
        if y < pts[i - 1][1] and y < pts[i + 1][1]:
            j = i
            while 0 < j < n - 1 and pts[j - 1][1] > pts[j][1]:
                j -= 1
            seg = pts[j: i + 1]
            lx = pts[j][0] - (base - pts[j][1]) * 0.15
            fall = []
            steps = 5
            for k in range(1, steps + 1):
                t = k / steps
                fy = y + (base - y) * t
                fx = x - (fy - y) * lean + rng.uniform(-5, 5) * (k < steps)
                fx = max(fx, lx + 12)
                fall.append((fx, fy))
                if k < steps:
                    fall.append((fx - rng.uniform(4, 11), fy + (base - y) / steps * rng.uniform(0.25, 0.6)))
            s.p(path(seg + fall + [(lx, base)]), col)


def _spur_line(x0, y0, sx, sy, base, rng, step=16.0, fan=260.0):
    """A ridge spur falling from the crest point (x0, y0) to the foot, fanning out from above the summit (ref-1:
    the ribs radiate down the north face), wandering a little and stepping (ice benches)."""
    ax, ay = sx, sy - fan
    dxdy = (x0 - ax) / max(40.0, y0 - ay)
    pts = [(x0, y0)]
    x, y = x0, y0
    while y < base + 12:
        y += step
        x += dxdy * step + rng.uniform(-3.5, 3.5)
        pts.append((x, y))
    return pts


def spurs(s, crest, sx, sy, base, c, rng, bite=0.55, fan=260.0):
    """c7 (auditor set04: 'folded paper planes with one dark crease'): the snow is shaded spur by spur. Every spur
    casts a narrow tapering shade band on its left (light from the right), wider lower down, broken where ice
    benches cross; the west face left of the summit is one calm shade face with lit rib crests inside it."""
    # c7b: no separate west-face plane (it read as one flat paper panel): the spurs left of the summit just cast
    # wider shade bands, so the face reads as lit ribs and shaded gullies like the rest
    xs = []
    x = -20.0
    while x < 1620:
        xs.append(x)
        x += rng.uniform(48, 92) if abs(x - sx) > 330 else rng.uniform(44, 64)
    xs.append(sx + 2)
    for x0 in xs:
        y0 = crest(x0) + rng.uniform(4, 16)
        ln = _spur_line(x0, y0, sx, sy, base, rng, 16.0, fan)
        n = len(ln)
        west = sx - 340 < x0 <= sx + 4
        wmax = rng.uniform(12, 34) * (1.0 + 0.8 * math.exp(-((x0 - sx) / 260.0) ** 2))
        if west:
            wmax = rng.uniform(30, 46)
        sh = []
        for i, (px, py) in enumerate(ln):
            t = i / max(1, n - 1)
            w = wmax * (0.15 + 0.85 * t ** 0.7)
            if i % 4 == 2:
                w *= bite  # an ice bench bites into the shade band
            sh.append((px - w, py + 3))
        s.p(path(ln + sh[::-1]), c["snow_shade"])


def flutes(s, crest, sx, sy, base, c, rng, skip_summit=False):
    """c8 (lead: 'a fan of very regular white/blue stripes, zebra'): the north face as in ref-1 -- a few broad
    shaded faces (one wide gully left of the summit, one right of the second hump) and between them fewer flutes of
    very different width and length: some run to the foot, most fade out part way down, a few hairlines."""
    # spur positions: wide, uneven gaps (never a comb)
    xs, x = [], -10.0
    while x < 1620:
        xs.append(x)
        near = abs(x - sx) < 360
        x += rng.uniform(38, 96) if near else rng.uniform(100, 210)
    broad = {min(xs, key=lambda v: abs(v - (sx - 120))), min(xs, key=lambda v: abs(v - (sx + 170)))}
    for x0 in xs:
        y0 = crest(x0) + rng.uniform(4, 14)
        ln = _spur_line(x0, y0, sx, sy, base, rng, 14.0, 260.0)
        n = len(ln)
        k = math.exp(-((x0 - sx) / 300.0) ** 2)
        if x0 in broad:
            wmax, reach = rng.uniform(96, 130), 1.0
        else:
            r = rng.random()
            if r < 0.3:
                wmax, reach = rng.uniform(5, 9), rng.uniform(0.35, 0.65)  # hairline flute
            elif r < 0.7:
                wmax, reach = rng.uniform(14, 30) * (1 + 0.5 * k), rng.uniform(0.45, 0.8)
            else:
                wmax, reach = rng.uniform(24, 44) * (1 + 0.4 * k), 1.0
        m = max(3, int(n * reach))
        sh = []
        bench = rng.randint(2, 5)
        for i, (px, py) in enumerate(ln[:m]):
            t = i / max(1, m - 1)
            w = wmax * (0.12 + 0.88 * t ** 0.6)
            if reach < 1.0:
                w *= min(1.0, (1.0 - t) * 3.2)  # the flute fades to a point part way down
            if i == bench and x0 not in broad:
                w *= 0.6  # one ice bench (not a regular bite rhythm)
                bench += rng.randint(4, 8)
            sh.append((px - w, py + 2))
        if not (skip_summit and abs(x0 - sx) < 40 and x0 not in broad):  # c9 Denali: no zipper down from the summit
            s.p(path(ln[:m] + sh[::-1]), c["snow_shade"])
        if x0 in broad:  # one lit rib crossing the broad face, so it is not a flat paper panel
            rib = _spur_line(x0 - wmax * 0.45, y0 + 50, sx, sy, base, rng, 14.0, 260.0)
            rl = [(px + 1.5, py) for px, py in rib]
            rr = [(px - 4.5 - 4 * i / len(rib), py) for i, (px, py) in enumerate(rib)]
            s.p(path(rl + rr[::-1]), c["snow"])


def ribs_foot(s, crest, sx, sy, base, c, rng):
    """Dark rock ribs rising from the rock foot into the snow: tapered, leaning with the fan, with a lit right edge."""
    x = 10.0
    while x < 1600:
        cy = crest(x)
        k = math.exp(-((x - sx) / 300.0) ** 2)
        snowfoot = cy + 26 + (base + 10 - cy - 26) * k * 1.05
        h = min(base - cy - 10, rng.uniform(16, 34) + 30 * k)
        if h > 14:
            ax, ay = sx, sy - 260.0
            dxdy = (x - ax) / max(40.0, base - ay)
            w = rng.uniform(16, 28) + 8 * k
            top = (x - dxdy * h, base - h)
            tw = w * 0.32  # blunt buttress tops (thin peaks read as fangs)
            pts = [(x - w, base + 20), (top[0] - tw, top[1] + h * 0.25), (top[0] - tw * 0.3, top[1]),
                   (top[0] + tw * 0.6, top[1] + h * 0.1), (x + w * 0.8, base + 20)]
            if base - h < snowfoot + 40:
                s.p(path(pts), c["rib"])
                s.p(path([(top[0] + tw * 0.6, top[1] + h * 0.1), (x + w * 0.8, base + 20), (x + w * 0.1, base + 20),
                          (top[0] + tw * 0.1, top[1] + h * 0.3)]), c["mrock"])
        x += rng.uniform(44, 90)


PAL = {
    "noon": dict(
        sky=[(0, "#2a5ea8"), (0.6, "#73a6d6"), (1, "#d4e4ec")],
        snow="#fbfbf6", snow_shade="#b9c6e2", rib="#6c7086", mrock="#8e86a2", hill="#8a7286", hill2="#6e5a72", hill_snow="#e8ecf4",
        tundra="#5a5a34", tundra2="#6e4a2c", spruce="#2a3a2c", sedge="#a2b04e", bank="#7a5a30", bank2="#5e4426",
        red="#b8462c", gold="#d6a23a", lake=[(0, "#3a74b4"), (1, "#1c4a86")], tint="#1f4f8a", tint_a=0.4,
        streak="#a8cbe8", cloud="#fcfbf6", cloud_under="#cad4e6", tent="#d8662e", lamp=None, light="right"),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        snow="#d6dcf6", snow_shade="#8a92c8", rib="#3c4078", mrock="#3a3c72", hill="#2e2e62", hill2="#232352", hill_snow="#7c84bc",
        tundra="#191a3e", tundra2="#121334", spruce="#0b0c26", sedge="#2c3058", bank="#16142e", bank2="#100e26",
        red="#3a1c3a", gold="#4a3a40", lake=[(0, "#1a1f56"), (1, "#0a0d30")], tint="#0b0e30", tint_a=0.45,
        streak="#f2e2ac", cloud="#a4aadc", cloud_under="#6c72ae", tent="#ffb45a", lamp="#ffcf6a", light="right"),
    "dawn": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        snow="#ffd8c6", snow_shade="#a99ad0", rib="#6a5078", mrock="#7c6488", hill="#6e5078", hill2="#54406a", hill_snow="#e8b8c0",
        tundra="#4a3a40", tundra2="#5a3432", spruce="#241e30", sedge="#8a7a4a", bank="#5e3a30", bank2="#462a28",
        red="#b0402c", gold="#d09038", lake=[(0, "#8a72aa"), (1, "#3c3e82")], tint="#3a3c7e", tint_a=0.38,
        streak="#ffd8aa", cloud="#ffd8b8", cloud_under="#c890a6", tent="#d8662e", lamp=None, light="right"),
}


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    WATER = 560.0
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if mode == "night":
        moon = (1250, 130)
        stars(s, random.Random(23), 260, 420, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 44, "#fbf3d6")
    lt = c["light"]
    mark = s.mark()

    # ---- the massif (layer 2, 28-70 km): Denali raised as the one focal summit; the wings of the Alaska Range
    # in a grey-violet rock tone with only their crests snowed, the snow running down to the foot under Denali
    pts = massif_pts(1.5)
    base = BASE
    md = path(pts + [(1600, base + 30), (0, base + 30)])
    s.p(md, c["mrock"])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    # flutes fan from the summit of the un-notched outline (keeps the c8 flute layout the saddle would reshuffle)
    sx = SX
    sy = lift(SX, ymap(RAW[_SI]))
    dense = massif_pts(0.3)

    def crest(x):
        for (xa, ya), (xb, yb) in zip(dense, dense[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return dense[-1][1]
    r2 = random.Random(8)
    edge = []
    x = -10.0
    while x <= 1615:
        cy = crest(x)
        k = math.exp(-((x - sx) / 300.0) ** 2)
        depth = 26 + (base + 10 - cy - 26) * k * 1.05
        depth = min(depth, base + 10 - cy)
        y = cy + depth
        gap = r2.uniform(34, 70)
        if depth > 40 and r2.random() < 0.45:  # glacier tongue down or a rock rib up, angular (no round bubbles)
            w = r2.uniform(16, 26)
            d = r2.uniform(0.18, 0.4) * min(depth, 120) * (1 if r2.random() < 0.7 else -0.6)
            edge += [(x - w, y), (x - w * 0.15, y + d), (x + w * 0.3, y + d * 0.85), (x + w, y)]
        else:
            edge.append((x, y))
        x += gap
    snow = path([(-20, -10)] + edge + [(1620, -10)])
    s.p(snow, c["snow"])
    sc = s.clip(snow)
    s.add(f'<g clip-path="url(#{sc})">')
    flutes(s, crest, sx, sy, base, c, random.Random(17), skip_summit=True)
    s.add("</g>")
    # (c7: blunt rock buttresses at the snow's foot were tried and read as small tombstones; the rock wings and
    # the foothills carry the rock)
    s.add("</g>")
    # c9: the two cloud lenses on the foothills were dropped: they read as floating white lenses / snow mounds
    # (lead + auditor faults 'floating shapes'); the summit stays clear, the sky carries the weather

    # ---- foothills (layer 3): brown-violet rounded ridges streaked with snow in the gullies
    fh = ridge_pts(PEAK["layers"][3]["ridge"], ymap, tol=2.0)
    fd = path(fh + [(1600, WATER + 2), (0, WATER + 2)])
    s.p(fd, c["hill"])
    fc = s.clip(fd)
    s.add(f'<g clip-path="url(#{fc})">')
    facets(s, fh, WATER, c["hill2"], lt, lean=0.9)
    # (c5: the small white gully streaks were dropped: at this size they read as stray hanging teeth)
    s.add("</g>")
    # (c7: the pale river-bar band and the random pale streaks on the water were dropped: they read as stray
    # white lines across the foot and on the pond)
    # ---- tundra: a dark band of dwarf birch and willow, loose groups of thin black spruce (kept thin, as from the
    # low bank in ref-1, so the massif's foot sits near the water)
    s.p(smooth_path([(-10, 512), (300, 509), (700, 514), (1100, 508), (1610, 512)], close=False)
        + f" L1610,{WATER + 2} L-10,{WATER + 2} Z", c["tundra"])
    s.p(smooth_path([(-10, 536), (400, 532), (900, 538), (1300, 533), (1610, 537)], close=False)
        + f" L1610,{WATER + 2} L-10,{WATER + 2} Z", c["tundra2"])
    sp = random.Random(13)
    for (x0, x1, n, yb) in [(80, 360, 9, 533), (560, 700, 5, 531), (980, 1260, 8, 534), (1400, 1560, 5, 533)]:
        for _ in range(n):
            x = sp.uniform(x0, x1)
            h = sp.uniform(10, 20)  # ~6-12 m spruce at ~3-5 km: thin spires
            y = yb + sp.uniform(-3, 5)
            s.p(path([(x - h * 0.13, y), (x, y - h), (x + h * 0.13, y)]), c["spruce"])
    # the bright green sedge edge at the water (ref-1)
    s.p(path([(-10, WATER - 4)] + [(x, WATER - 5 + 1.2 * math.sin(x / 23.0)) for x in range(0, 1601, 40)]
             + [(1610, WATER - 4), (1610, WATER + 2), (-10, WATER + 2)]), c["sedge"])
    if c["lamp"]:
        # a lit tent at the Wonder Lake campground shore (designed night light)
        tx, ty = 470, WATER - 3
        s.circle(tx, ty - 8, 34, s.rgrad([(0, c["lamp"], 0.35), (1, c["lamp"], 0)], tx, ty - 8, 34))
    tx, ty = 470, WATER - 3
    s.p(path([(tx - 13, ty), (tx, ty - 15), (tx + 13, ty)]), c["tent"])
    s.p(path([(tx - 3, ty), (tx, ty - 7), (tx + 3, ty)]), c["tundra2"] if not c["lamp"] else "#fff0c0")

    # eve c3 (lead: Denali refresh -- Wonder Lake, a park bus, caribou, fireweed): autumn-red dwarf birch patches on
    # the tundra, the gravel park road along the far shore with a green park bus, and three caribou grazing; all
    # drawn before the mirror, so they reflect in Wonder Lake (poster licence: bus and caribou bigger than true)
    ev = {"noon": dict(red=["#b5532e", "#c98a2e"], road="#9a8a68", bus="#3f6e3a", bus2="#2e5430", roof="#e8e2cc",
                       win="#2a3038", wheel="#1c1c22", car="#7d6450", car2="#e8e0cc", ant="#4a3424"),
          "night": dict(red=["#3a2a4a", "#3e3050"], road="#3a3a64", bus="#1c2a3a", bus2="#14202e", roof="#4a4e7a",
                        win="#ffcf6a", wheel="#0a0a1c", car="#2e305c", car2="#4a4e80", ant="#22244a"),
          "dawn": dict(red=["#b04a34", "#c0783a"], road="#a88a7a", bus="#3a5a44", bus2="#2c4636", roof="#e8c8b8",
                       win="#3a3040", wheel="#1c1622", car="#7a5a50", car2="#d8b8a8", ant="#3a2428")}[mode]
    rr = random.Random(41)
    def tundra_top(x):
        ctl = [(-10, 512), (300, 509), (700, 514), (1100, 508), (1610, 512)]
        for (xa, ya), (xb, yb) in zip(ctl, ctl[1:]):
            if xa <= x <= xb:
                t = (x - xa) / (xb - xa)
                return ya + (yb - ya) * (0.5 - 0.5 * math.cos(math.pi * t))
        return 512
    # autumn dwarf birch: long ragged stretches of red/orange hanging from the tundra's top edge (separate flat
    # patches read as lens stickers)
    for (x0, x1, dep, ci) in [(-10, 150, 13, 0), (330, 520, 10, 1), (600, 760, 14, 0), (1150, 1330, 12, 1),
                              (1380, 1610, 15, 0), (820, 900, 8, 1)]:
        topl = [(x, tundra_top(x) + 1.5 - rr.uniform(0, 3.2)) for x in range(int(x0), int(x1) + 1, 7)]
        bot = [(x, tundra_top(x) + 2 + dep * (0.35 + 0.45 * math.sin(math.pi * (x - x0) / (x1 - x0))) * rr.uniform(0.5, 1.25))
               for x in range(int(x1), int(x0) - 1, -9)]
        s.p(path(topl + bot), ev["red"][ci])
    # the park bus on a short gravel pull-out by the shore
    s.p(path([(906, 549), (958, 549), (962, 552), (902, 552)]), ev["road"])
    bx, by = 930.0, 550.0
    bw, bh = 46.0, 15.0
    s.rect(bx - bw / 2, by - bh, bw, bh, ev["bus"])
    s.rect(bx - bw / 2, by - bh, bw, 3, ev["roof"])
    s.p(path([(bx + bw / 2, by - bh + 3), (bx + bw / 2 + 6, by - bh + 7), (bx + bw / 2 + 6, by), (bx + bw / 2, by)]), ev["bus2"])
    for k in range(6):
        s.rect(bx - bw / 2 + 3 + k * 6.8, by - bh + 5, 4.6, 4, ev["win"])
    for wx in (bx - bw / 2 + 8, bx + bw / 2 - 4):
        s.circle(wx, by + 0.5, 2.6, ev["wheel"])

    def caribou(x, y, sc, flip, graze):
        f = -1 if flip else 1
        s.add(f'<g transform="translate({x},{y}) scale({sc * f},{sc})">')
        for lx in (-7, -4.5, 5, 7.5):
            s.rect(lx - 0.6, -8, 1.3, 8, ev["car"])
        s.p(smooth_path([(-9.5, -11), (-8, -15), (-1, -16.2), (6, -17), (9.5, -13), (8.5, -8.5), (0, -8), (-8, -8.5)]), ev["car"])
        s.p(smooth_path([(-9.5, -11), (-8.6, -14.2), (-6.5, -14.6), (-6.4, -10), (-8.6, -9)]), ev["car2"])  # pale rump
        if graze:
            s.p(path([(7, -15), (11, -14), (15, -4), (12, -3)]), ev["car"])
            s.p(path([(8, -14), (11, -13), (13, -8), (10, -9)]), ev["car2"])  # pale neck
            s.add(f'<path d="M13,-6 q2,-6 -1,-10 M13,-6 q4,-4 4,-9" stroke="{ev["ant"]}" stroke-width="0.9" fill="none"/>')
        else:
            s.p(path([(7, -15), (11, -22), (15, -21), (11, -13)]), ev["car"])
            s.p(path([(8, -15), (11, -20), (12, -18), (10, -13)]), ev["car2"])
            s.add(f'<path d="M12,-22 q-1,-6 -5,-9 M12,-22 q3,-6 1,-11 M13,-22 q4,-4 6,-4" stroke="{ev["ant"]}" '
                  f'stroke-width="0.9" fill="none"/>')
        s.add("</g>")
    caribou(178, 531, 2.3, False, True)
    caribou(236, 535, 2.5, True, False)
    caribou(296, 530, 2.1, False, True)
    # ---- the pond: everything mirrored about the shoreline itself (c5: the axis is the waterline)
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, H))
    mirror(s, mark, WATER, c["tint"], c["tint_a"])
    s.rect(0, WATER, W, 8, c["tundra2"], 'fill-opacity="0.55"')  # the bank's own dark reflection at the edge
    if mode == "night":
        # c10: one continuous broken moon path (the separate bars read as a ladder)
        moon_path(s, 1250, WATER + 10, WATER + 150, 18, 60, c["streak"], 0.6, random.Random(97))
        s.rect(466, WATER + 6, 8, 1.6, c["lamp"], 'fill-opacity="0.7"')
    # ---- near bank: a low tussocky sedge shore in the bottom-left corner with fireweed gone to seed
    # eve c4 (lead: the near bank was a small corner over a lake that filled the lower half): a wider shore sweeping
    # in from the left with clumps of autumn dwarf willow on it, a few shore stones, sedge and fireweed
    bk = [(-10, 878), (200, 892), (420, 922), (600, 962), (720, H + 10)]

    def bank_top(x):
        for (xa, ya), (xb, yb_) in zip(bk, bk[1:]):
            if xa <= x <= xb:
                return ya + (yb_ - ya) * (x - xa) / (xb - xa)
        return H + 10
    s.p(smooth_path(bk, close=False) + f" L-10,{H + 10} Z", c["bank"])
    s.p(smooth_path([(-10, 950), (260, 968), (520, H + 10)], close=False) + f" L-10,{H + 10} Z", c["bank2"])
    # shore stones at the water's edge (flat, half sunk)
    for (x, w) in [(470, 16), (512, 10), (560, 22), (640, 12)]:
        y = bank_top(x) + 3
        s.p(path([(x - w, y + 2), (x - w * 0.7, y - w * 0.45), (x + w * 0.4, y - w * 0.55), (x + w, y + 2)]), c["bank2"])
    # dwarf willow clumps: bumpy-topped low masses, flat feet on the bank, lit top-left, shade below
    wr = random.Random(57)
    for (x0, w, hgt, col) in [(40, 150, 46, "gold"), (230, 110, 36, "sedge"), (330, 90, 30, "gold"), (150, 70, 26, "red")]:
        yb = bank_top(x0 + w / 2) + 14
        top = []
        n = 14
        for k in range(n + 1):
            u = k / n
            env = math.sin(math.pi * u) ** 0.45
            lobe = 0.82 + 0.18 * (k % 2) + wr.uniform(-0.08, 0.08)  # small twiggy lobes, not one smooth dome
            top.append((x0 + w * u, yb - hgt * env * lobe))
        s.p(path([(x0, yb)] + top + [(x0 + w, yb)]), c[col])
        sh = [(x0 + w * k / 10, yb - hgt * (0.28 + 0.08 * math.sin(k * 1.9)) * math.sin(math.pi * k / 10) ** 0.45)
              for k in range(11)]
        s.p(path(sh + [(x0 + w, yb), (x0, yb)]), c["tundra"])  # the shaded lower stems, one solid tone
    gr = random.Random(31)
    for _ in range(46):
        x = gr.uniform(0, 560)
        yb = bank_top(x) + gr.uniform(10, 46)
        if yb > H:
            continue
        h = gr.uniform(16, 40)
        lean = gr.uniform(-6, 8)
        col = c["sedge"] if gr.random() < 0.6 else c["gold"]
        s.p(path([(x - 1.3, yb), (x + lean, yb - h), (x + 1.3, yb)]), col)
    for _ in range(14):  # fireweed stems with red tops (late August); eve c3: a fuller stand
        x = gr.uniform(30, 480)
        yb = bank_top(x) + gr.uniform(24, 50)
        h = gr.uniform(50, 80)
        s.rect(x - 1, yb - h, 2, h, c["bank2"])
        s.p(smooth_path([(x - 4, yb - h + 18), (x, yb - h - 4), (x + 4, yb - h + 18)]), c["red"])
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "denali", "dawn")
    print("mean s", sum(t) / len(t))
