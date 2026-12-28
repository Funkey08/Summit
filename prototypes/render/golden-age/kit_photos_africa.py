"""Tanzania detail kit for the golden-age posters (g-details-b, builder b: from photographs of Moshi/Marangu).

Drawn from references/kilimanjaro/ref-1..6, _culture/notes.md (Tanzania) and Commons photos of Chagga home gardens,
banana groves, coffee rows, umbrella thorns (Vachellia tortilis) and the montane forest. Flat poster inks, 3-5 tones
per object (lit warm, shade cool), irregular silhouettes built from many sub-shapes, a contact shadow.

  banana(svg, x, y, h, I, seed, light)          banana plant: sheathed pseudostem, arching fronds torn into segments,
                                                 old dry leaves hanging, sometimes a bunch with a purple bell
  umbrella_thorn(svg, x, y, h, I, seed, light)  Vachellia tortilis: forked zig-zag trunk, 2-3 flat canopy tiers made of
                                                 many small leaf clusters, shade under, lit tops toward the sun
  shade_tree(svg, x, y, h, I, seed, light)      Grevillea/Albizia shade tree: trunk + crown of many clumps
  coffee_rows(svg, x0, x1, y0, y1, I, seed)     coffee bushes in rows that converge in perspective
  chagga_house(svg, x, y, w, I, seed, light, roof="iron"|"thatch")
                                                 3/4-view mud-brick house (lit front, shaded side, brick courses, framed
                                                 door/window) under a corrugated-iron roof with eaves shadow, or the
                                                 Chagga beehive hut of layered thatch
  forest_stand(svg, x0, x1, top, base, I, seed, light)
                                                 montane forest as a living stand: rows of camphor crowns growing with
                                                 nearness, lit sun-side, dark gullies, emergent podocarps, ragged top
  person(svg, x, y, h, I, seed, load=None)      villager in a kanga/shirt, optional load on the head
  grass_tuft(svg, x, y, h, I, seed, light)      dry savanna tuft of arching blades
"""
import math
import random

from poster import path, smooth_path

A = 1.6


def _rng(seed):
    return random.Random(seed * 7919 + 29)


def _lobe(cx, cy, rx, ry, g, n=9, jit=0.22):
    pts = []
    ph = g.uniform(0, 6.28)
    for k in range(n):
        a = 2 * math.pi * k / n + ph
        r = 1 + g.uniform(-jit, jit)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    return smooth_path(pts)


def _shadow(svg, x, y, w, ink, light):
    svg.p(smooth_path([(x - w * 0.5 - light * w * 0.15, y + 1), (x - light * w * 0.1, y - w * 0.05),
                       (x + w * 0.5 - light * w * 0.25, y + 1), (x - light * w * 0.1, y + w * 0.07)]), ink)


# ------------------------------------------------------------------ banana
def banana(svg, x, y, h, I, seed, light=-1, bunch=None):
    """I: stem, stem_sh, leaf, leaf_sh, leaf_lit, dry, ground_sh."""
    g = _rng(seed)
    _shadow(svg, x, y, h * 0.55, I["ground_sh"], light)
    cw = h * 0.055
    top = y - h * 0.46
    # pseudostem: tapering, shade side, sheath bands
    svg.p(path([(x - cw * 1.25, y), (x - cw * 0.75, top), (x + cw * 0.75, top), (x + cw * 1.25, y)]), I["stem_sh"])
    svg.p(path([(x + light * cw * 1.25, y), (x + light * cw * 0.75, top), (x + light * cw * 0.05, top),
                (x - light * cw * 0.1, y)]), I["stem"])
    for k in range(3):
        yy = y - h * (0.1 + 0.12 * k + g.uniform(-0.02, 0.02))
        svg.p(path([(x - cw * 1.1, yy), (x + cw * 1.1, yy - cw * 0.5), (x + cw * 1.1, yy - cw * 0.15),
                    (x - cw * 1.1, yy + cw * 0.4)]), I["stem_sh"])
    # old dry leaves hanging down the stem
    for sd in (-1, 1):
        if g.random() < 0.7:
            ln = h * g.uniform(0.22, 0.34)
            bx = x + sd * cw * 0.6
            svg.p(path([(bx, top + h * 0.02), (bx + sd * ln * 0.28, top + ln * 0.35), (bx + sd * ln * 0.2, top + ln),
                        (bx + sd * ln * 0.08, top + ln * 0.9), (bx + sd * ln * 0.1, top + ln * 0.35),
                        (bx - sd * cw * 0.2, top + h * 0.05)]), I["dry"])
    # fronds: angle from horizontal, side; each a midrib with blade segments separated by tears
    n = g.choice((6, 7, 8))
    fr = []
    for i in range(n):
        sd = -1 if i % 2 == 0 else 1
        ang = math.radians(g.uniform(10, 78) if i > 1 else g.uniform(55, 85))
        fr.append((sd, ang, h * g.uniform(0.5, 0.66), g.uniform(0.05, 0.35)))
    fr.sort(key=lambda f: -f[1])           # upright fronds behind, drooping in front
    for sd, ang, ln, droop in fr:
        lit = (sd == light)
        col = I["leaf_lit"] if lit else I["leaf"]
        under = I["leaf_sh"]
        # midrib curve: P0 at stem top, rises along ang, sags at the tip
        def at(t):
            px = x + sd * math.cos(ang) * ln * t
            py = top - math.sin(ang) * ln * t + droop * ln * t * t * 1.4
            return px, py
        segs = g.randint(4, 7)
        cuts = sorted(g.uniform(0.2, 0.95) for _ in range(segs - 1))
        bounds = [0.08] + cuts + [1.0]
        for j in range(len(bounds) - 1):
            t0, t1 = bounds[j] + 0.012, bounds[j + 1] - 0.012
            if t1 - t0 < 0.03:
                continue
            p0, p1 = at(t0), at(t1)
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            dl = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / dl, dx / dl
            if ny > 0:
                nx, ny = -nx, -ny
            wid = ln * 0.16 * math.sin(math.pi * min(0.97, (t0 + t1) / 2 + 0.08)) + 1.0
            # upper half-blade (toward the sky) in the frond's ink, lower half in shade; torn edge slants
            sl = g.uniform(0.1, 0.45) * dl
            svg.p(path([p0, p1, (p1[0] + nx * wid - dx / dl * sl, p1[1] + ny * wid - dy / dl * sl),
                        (p0[0] + nx * wid * 0.9 - dx / dl * sl * 0.6, p0[1] + ny * wid * 0.9 - dy / dl * sl * 0.6)]), col)
            w2 = wid * 0.75
            svg.p(path([p0, p1, (p1[0] - nx * w2 - dx / dl * sl * 0.7, p1[1] - ny * w2 - dy / dl * sl * 0.7),
                        (p0[0] - nx * w2 * 0.9, p0[1] - ny * w2 * 0.9)]), under)
        # midrib
        pts = [at(t / 6) for t in range(7)]
        mw = max(0.8, h * 0.008)
        svg.p(path(pts + [(px, py + mw) for px, py in pts[::-1]]), I["stem"] if not lit else I["leaf_sh"])
    if bunch is None:
        bunch = g.random() < 0.45
    if bunch:
        bx = x - light * cw * 1.4
        by = top + h * 0.04
        svg.p(_lobe(bx, by + h * 0.05, cw * 1.3, h * 0.06, g), I["leaf_sh"])
        svg.p(path([(bx - cw * 0.3, by + h * 0.1), (bx + cw * 0.3, by + h * 0.1), (bx, by + h * 0.2)]),
              I.get("bell", I["dry"]))


# ------------------------------------------------------------------ umbrella thorn
def umbrella_thorn(svg, x, y, h, I, seed, light=-1, spread=1.0):
    """Vachellia tortilis. I: trunk, trunk_lit, shade, mid, lit, ground_sh."""
    g = _rng(seed)
    w = h * 1.5 * spread
    svg.p(smooth_path([(x - w * 0.45, y + 2), (x - light * w * 0.1, y - h * 0.02), (x + w * 0.45, y + 2),
                       (x, y + h * 0.04)]), I["ground_sh"])
    tk = h * 0.045
    fork = y - h * g.uniform(0.25, 0.38)
    cy = y - h * 0.86
    # main trunk with a slight kink
    kx = x + g.uniform(-1, 1) * tk
    svg.p(path([(x - tk, y), (kx - tk * 0.8, fork), (kx + tk * 0.8, fork), (x + tk, y)]), I["trunk"])
    svg.p(path([(x + light * tk, y), (kx + light * tk * 0.8, fork), (kx + light * tk * 0.15, fork),
                (x + light * tk * 0.2, y)]), I["trunk_lit"])
    # limbs: zig-zag from the fork to the canopy
    nl = g.choice((3, 4))
    ends = []
    for i in range(nl):
        u = -1 + 2 * (i + g.uniform(0.2, 0.8)) / nl
        ex, ey = x + u * w * 0.38, cy + h * g.uniform(0.02, 0.1)
        mx_, my_ = kx + (ex - kx) * g.uniform(0.35, 0.6) + g.uniform(-1, 1) * h * 0.05, fork + (ey - fork) * 0.55
        bw = tk * (0.7 if abs(u) < 0.5 else 0.55)
        svg.p(path([(kx - bw, fork), (mx_ - bw * 0.8, my_), (ex - bw * 0.4, ey), (ex + bw * 0.4, ey),
                    (mx_ + bw * 0.8, my_), (kx + bw, fork + bw)]), I["trunk"])
        ends.append((ex, ey))
    # canopy tiers: 2-3 flat layers, each a row of many small clusters
    tiers = [(cy, w * 0.5, h * 0.09), (cy - h * 0.09, w * 0.36, h * 0.075)]
    if h > 60:
        tiers.append((cy - h * 0.17, w * 0.2, h * 0.06))
    for (ty, hw, th) in tiers:
        big = h > 200                       # a near framing tree: many smaller clusters, not a few big pads
        nclu = max(6, int(hw / max(3.0, h * (0.018 if big else 0.035))))
        cl = []
        for k in range(nclu):
            u = -1 + 2 * (k + g.uniform(0.1, 0.9)) / nclu
            cx = x + u * hw
            r = th * g.uniform(0.55, 0.95) * (1 - 0.35 * u * u) * (g.uniform(0.4, 0.7) if big else 1.0)
            cl.append((cx, ty + g.uniform(-0.25, 0.2) * th * (1 - u * u) + (g.uniform(-0.3, 0.3) * th if big else 0), r * 1.6, r))
        # underside shade mass (flat-ish bottom), then the mid body, then lit tops on the sun side
        for cx, cy_, rx, ry in cl:
            svg.p(_lobe(cx, cy_ + ry * 0.35, rx * 1.05, ry * 0.7, g, n=8), I["shade"])
        for cx, cy_, rx, ry in cl:
            svg.p(_lobe(cx, cy_ - ry * 0.05, rx * 0.85, ry * 0.55, g, n=8), I["mid"])
        for cx, cy_, rx, ry in cl:
            if (cx - x) * light > -hw * 0.25 and g.random() < 0.8:
                svg.p(_lobe(cx + light * rx * 0.2, cy_ - ry * 0.35, rx * 0.5, ry * 0.3, g, n=7), I["lit"])


# ------------------------------------------------------------------ shade tree
def shade_tree(svg, x, y, h, I, seed, light=-1, slim=False):
    """Grevillea / Albizia over the coffee: trunk, crown of many clumps. I: trunk, shade, mid, lit, ground_sh."""
    g = _rng(seed)
    w = h * (0.45 if slim else 0.8)
    _shadow(svg, x, y, w * 0.8, I["ground_sh"], light)
    tk = max(1.2, h * 0.035)
    svg.p(path([(x - tk, y), (x - tk * 0.5, y - h * 0.6), (x + tk * 0.5, y - h * 0.6), (x + tk, y)]), I["trunk"])
    nc = 10 if h > 40 else 5
    cl = []
    for i in range(nc):
        t = g.uniform(0, 1)
        cy = y - h * (0.4 + 0.52 * t)
        cx = x + g.uniform(-1, 1) * w * 0.5 * (1 - 0.5 * t)
        r = h * g.uniform(0.14, 0.21) * (1 - 0.3 * t)
        cl.append((cx, cy, r))
    for cx, cy, r in cl:
        svg.p(_lobe(cx, cy + r * 0.25, r * 1.05, r * 0.85, g), I["shade"])
    for cx, cy, r in cl:
        svg.p(_lobe(cx - light * r * 0.05, cy - r * 0.05, r * 0.82, r * 0.68, g), I["mid"])
    for cx, cy, r in sorted(cl, key=lambda q: q[1])[: max(2, nc // 2)]:
        svg.p(_lobe(cx + light * r * 0.3, cy - r * 0.3, r * 0.45, r * 0.35, g, n=7), I["lit"])


# ------------------------------------------------------------------ coffee rows
def coffee_rows(svg, x0, x1, y0, y1, I, seed, light=-1, rows=5, vx=None):
    """Rows of coffee bushes between y0 (far) and y1 (near); rows run toward a vanishing x (vx).
    I: shade, mid, lit, berry (optional), ground_sh."""
    g = _rng(seed)
    vx = (x0 + x1) / 2 if vx is None else vx
    for r in range(rows):
        t = r / max(1, rows - 1)
        yy = y0 + (y1 - y0) * t
        s = 3.0 + 6.0 * t  # bush radius grows with nearness
        xa, xb = x0 + (vx - x0) * (1 - t) * 0.1, x1 - (x1 - vx) * (1 - t) * 0.1
        x = xa + g.uniform(0, s)
        while x < xb:
            rr = s * g.uniform(0.85, 1.15)
            svg.p(smooth_path([(x - rr * 1.2, yy + 1), (x, yy - rr * 0.1), (x + rr * 1.2, yy + 1), (x, yy + rr * 0.3)]),
                  I["ground_sh"])
            svg.p(_lobe(x, yy - rr * 0.7, rr * 1.05, rr * 0.85, g, n=8), I["shade"])
            svg.p(_lobe(x - light * rr * 0.1, yy - rr * 0.95, rr * 0.78, rr * 0.6, g, n=8), I["mid"])
            svg.p(_lobe(x + light * rr * 0.35, yy - rr * 1.2, rr * 0.4, rr * 0.3, g, n=6), I["lit"])
            if "berry" in I and s > 6 and g.random() < 0.5:
                bx, by = x - light * rr * 0.2, yy - rr * 0.5
                svg.circle(bx, by, max(A * 0.6, rr * 0.1), I["berry"])
            x += rr * g.uniform(1.7, 2.3)


# ------------------------------------------------------------------ houses
def chagga_house(svg, x, y, w, I, seed, light=-1, roof="iron", night=False, lights=None, side=1):
    """x, y = front-left ground corner; w = front wall width. side=+1 shows the right side wall.
    I: wall, wall_sh, brick, door, frame, roof, roof_sh, roof_rib, rust, thatch, thatch_sh, thatch_dk, ground_sh, win."""
    g = _rng(seed)
    if roof == "thatch":
        return _beehive(svg, x + w / 2, y, w, I, g, light)
    h = w * g.uniform(0.42, 0.5)
    d = w * g.uniform(0.42, 0.55)       # side depth
    dx, dy = side * d * 0.62, -d * 0.3  # receding side direction
    fx0, fx1 = (x, x + w) if side > 0 else (x - w, x)
    # ground shadow
    svg.p(path([(fx0 - 2, y + 1), (fx1 + dx * 1.1 + 3, y + dy + 1), (fx1 + dx + 6 * -light, y + 3), (fx0 - 4 * light, y + 4)]),
          I["ground_sh"])
    lit_front = (light < 0) == (side > 0)   # sun from the left lights the front when the side recedes right
    front_col = I["wall"] if lit_front else I["wall_sh"]
    side_col = I["wall_sh"] if lit_front else I["wall"]
    sx0 = fx1 if side > 0 else fx0
    # side wall (with gable)
    gable = h * 0.55
    svg.p(path([(sx0, y), (sx0, y - h), (sx0 + dx * 0.5, y - h + dy * 0.5 - gable), (sx0 + dx, y - h + dy),
                (sx0 + dx, y + dy)]), side_col)
    svg.p(path([(fx0, y), (fx0, y - h), (fx1, y - h), (fx1, y)]), front_col)
    # brick courses on both walls (short offset strokes, not ruled lines)
    for row in range(1, 5):
        yy = y - h * row / 5
        xx = fx0 + (row % 2) * w * 0.07
        while xx < fx1 - w * 0.06:
            ln = w * g.uniform(0.08, 0.16)
            if g.random() < 0.55:
                svg.rect(xx, yy, min(ln, fx1 - xx - 1), max(A * 0.6, h * 0.025), I["brick"])
            xx += ln + w * g.uniform(0.04, 0.1)
    # door and window with frames on the front
    dw, dh = w * 0.16, h * 0.62
    dxp = fx0 + w * g.uniform(0.18, 0.3)
    svg.rect(dxp - A * 0.6, y - dh - A * 0.6, dw + A * 1.2, dh + A * 0.6, I["frame"])
    svg.rect(dxp, y - dh, dw, dh, I["door"])
    wx = fx0 + w * g.uniform(0.6, 0.7)
    ww, wh = w * 0.14, h * 0.26
    svg.rect(wx - A * 0.6, y - h * 0.68 - A * 0.6, ww + A * 1.2, wh + A * 1.2, I["frame"])
    lit_win = night and lights is not None
    svg.rect(wx, y - h * 0.68, ww, wh, I["win"] if lit_win else I["door"])
    if lit_win:
        lights.append((wx + ww / 2, y - h * 0.68 + wh / 2, ww * 1.6))
    # roof: front slope (parallelogram over the front with eaves overhang) + ridge receding
    ov = w * 0.07
    rh = gable
    p_front = [(fx0 - ov, y - h + ov * 0.3), (fx1 + ov * 0.5 * side if side > 0 else fx1 + ov, y - h + ov * 0.3),
               (sx0 + dx * 0.5 + (ov * 0.3 if side > 0 else -ov * 0.3), y - h + dy * 0.5 - rh - ov * 0.2),
               (fx0 + dx * 0.5 - ov * 0.3 * side if side > 0 else fx0 + dx * 0.5 - ov, y - h + dy * 0.5 - rh - ov * 0.2)]
    if side < 0:
        p_front = [(fx0 - ov, y - h + ov * 0.3), (fx1 + ov, y - h + ov * 0.3),
                   (fx1 + dx * 0.5 + ov * 0.3, y - h + dy * 0.5 - rh - ov * 0.2),
                   (fx0 + dx * 0.5 - ov, y - h + dy * 0.5 - rh - ov * 0.2)]
    # eaves shadow on the front wall
    svg.p(path([(fx0, y - h), (fx1, y - h), (fx1, y - h + h * 0.12), (fx0, y - h + h * 0.12)]), I["wall_sh"] if lit_front else I["brick"])
    roof_lit = light < 0 if True else False
    svg.p(path(p_front), I["roof"] if (roof_lit or side < 0) else I["roof_sh"])
    # back slope sliver past the gable
    gx, gy = sx0 + dx * 0.5, y - h + dy * 0.5 - rh
    svg.p(path([(gx, gy - ov * 0.2), (sx0 + dx + side * ov * 0.5, y - h + dy + ov * 0.2), (sx0 + dx, y - h + dy),
                (gx, gy + 1)]), I["roof_sh"])
    # corrugation ribs along the slope, rust patches
    (ax, ay), (bx, by), (cx_, cy_), (ex, ey) = p_front
    nr = max(3, int(w / 4.5))
    for k in range(1, nr):
        if k % 2:
            continue
        t = k / nr
        t2 = (k + 0.6) / nr
        svg.p(path([(ax + (bx - ax) * t, ay + (by - ay) * t), (ex + (cx_ - ex) * t, ey + (cy_ - ey) * t),
                    (ex + (cx_ - ex) * t2, ey + (cy_ - ey) * t2), (ax + (bx - ax) * t2, ay + (by - ay) * t2)]), I["roof_rib"])
    if g.random() < 0.7:
        t, t2 = g.uniform(0.1, 0.6), 0.0
        t2 = t + g.uniform(0.15, 0.3)
        u = g.uniform(0.3, 0.7)
        svg.p(path([(ax + (bx - ax) * t, ay + (by - ay) * t),
                    (ax + (bx - ax) * t + (ex - ax) * u, ay + (by - ay) * t + (ey - ay) * u),
                    (ax + (bx - ax) * t2 + (ex - ax) * u * 0.7, ay + (by - ay) * t2 + (ey - ay) * u * 0.7),
                    (ax + (bx - ax) * t2, ay + (by - ay) * t2)]), I["rust"])


def _beehive(svg, cx, y, w, I, g, light):
    """Traditional Chagga hut: a tall beehive of layered grass thatch to the ground, a low dark door."""
    h = w * 1.05
    svg.p(smooth_path([(cx - w * 0.6, y + 1), (cx, y - w * 0.06), (cx + w * 0.62, y + 1), (cx - light * w * 0.1, y + w * 0.09)]),
          I["ground_sh"])
    prof = []
    for k in range(13):
        t = k / 12
        a = math.pi * t
        prof.append((cx - math.cos(a) * w * 0.5 * (1.0 - 0.15 * math.sin(a)), y - math.sin(a) ** 0.85 * h * (0.75 + 0.25 * math.sin(a))))
    prof = [(cx - w * 0.5, y)] + prof + [(cx + w * 0.5, y)]
    svg.p(smooth_path(prof), I["thatch_sh"])
    cid = svg.clip(smooth_path(prof))
    svg.add(f'<g clip-path="url(#{cid})">')
    # lit side
    svg.p(path([(cx + light * w * 0.7, y + 2), (cx + light * w * 0.7, y - h * 1.2), (cx - light * w * 0.08, y - h * 1.2),
                (cx + light * w * 0.05, y - h * 0.5), (cx - light * w * 0.02, y + 2)]), I["thatch"])
    # thatch courses: scalloped fringes stepping up
    for r in range(1, 6):
        yy = y - h * r / 6.2
        xx = cx - w * 0.6
        while xx < cx + w * 0.6:
            ln = w * g.uniform(0.1, 0.17)
            svg.p(path([(xx, yy), (xx + ln, yy), (xx + ln * 0.75, yy + h * 0.04), (xx + ln * 0.25, yy + h * 0.05)]), I["thatch_dk"])
            xx += ln * g.uniform(0.9, 1.3)
    svg.add("</g>")
    # the finial and door
    svg.p(path([(cx - w * 0.03, y - h * 0.98), (cx, y - h * 1.12), (cx + w * 0.03, y - h * 0.98)]), I["thatch_dk"])
    svg.p(smooth_path([(cx - w * 0.1, y), (cx - w * 0.1, y - h * 0.22), (cx, y - h * 0.27), (cx + w * 0.1, y - h * 0.22), (cx + w * 0.1, y)]), I["door"])


# ------------------------------------------------------------------ forest
def forest_stand(svg, x0, x1, top_at, base, I, seed, light=-1, r0=7.0, r1=16.0, rows=6, gullies=()):
    """A montane forest stand between top_at(x) (ragged far edge) and base (near foot).
    Rows of broadleaf crowns (camphor, Ocotea) grow from r0 (far) to r1 (near); emergent podocarp umbrellas; dark
    gullies (x, width) left crownless. I: dark, shade, mid, lit, emergent."""
    g = _rng(seed)

    def in_gully(x, t):
        for gx, gw in gullies:
            if abs(x - gx - (t - 0.5) * gw * 0.6) < gw * (0.4 + 0.6 * t) * 0.5:
                return True
        return False

    for r in range(rows):
        t = r / max(1, rows - 1)
        rad = r0 + (r1 - r0) * t
        x = x0 - rad + g.uniform(0, rad)
        while x < x1 + rad:
            ty = top_at(x)
            yy = ty + (base - ty) * (0.05 + 0.85 * t) + g.uniform(-0.35, 0.35) * rad
            if in_gully(x, t):
                x += rad * 1.3
                continue
            # stands: a slow field decides lighter (younger, sunlit) stands and darker hollows, and crown size
            fld = math.sin(x / 83.0 + seed) + 0.6 * math.sin(x / 31.0 + 2 * seed) + 0.4 * math.sin(x / 13.0 + r)
            rr = rad * g.uniform(0.7, 1.25) * (1.0 + 0.18 * fld)
            svg.p(_lobe(x, yy + rr * 0.15, rr * 1.15, rr * 0.75, g, n=9), I["shade"])
            if fld > -0.9:
                svg.p(_lobe(x - light * rr * 0.12, yy - rr * 0.12, rr * 0.85, rr * 0.55, g, n=8), I["mid"])
            if g.random() < 0.35 + 0.3 * fld:
                svg.p(_lobe(x + light * rr * 0.4, yy - rr * 0.35, rr * 0.42, rr * 0.27, g, n=7), I["lit"])
            # an emergent podocarp: a short stem with a flat umbrella crown inside the canopy (never a lollipop
            # sticking out of the top edge)
            if 0.2 < t < 0.7 and g.random() < 0.05:
                eh = rr * g.uniform(0.7, 1.0)
                svg.rect(x - A * 0.6, yy - eh, A * 1.2, eh, I["dark"])
                svg.p(_lobe(x, yy - eh, rr * 1.2, rr * 0.4, g, n=8), I["emergent"])
                svg.p(_lobe(x + light * rr * 0.3, yy - eh - rr * 0.12, rr * 0.55, rr * 0.2, g, n=6), I["lit"])
            x += rr * g.uniform(1.15, 1.6)


# ------------------------------------------------------------------ people and tufts
def person(svg, x, y, h, I, seed, load=None, facing=1):
    """A villager: head, kanga/shirt (I['cloth']), wrap or trousers (I['wrap']), legs, optional head load.
    I: skin, cloth, wrap, load, ground_sh."""
    g = _rng(seed)
    svg.p(smooth_path([(x - h * 0.22, y + 0.5), (x, y - h * 0.03), (x + h * 0.3, y + 0.5), (x, y + h * 0.05)]), I["ground_sh"])
    lw = max(A * 0.7, h * 0.07)
    stride = h * 0.08 * g.choice((0.6, 1.0))
    svg.p(path([(x - stride - lw, y), (x - lw * 0.6, y - h * 0.42), (x + lw * 0.6, y - h * 0.42), (x - stride + lw, y)]), I["skin"])
    svg.p(path([(x + stride - lw, y), (x - lw * 0.4, y - h * 0.42), (x + lw * 0.8, y - h * 0.42), (x + stride + lw, y)]), I["skin"])
    # wrap (kanga) to the shins, torso
    svg.p(path([(x - h * 0.13, y - h * 0.18), (x - h * 0.1, y - h * 0.5), (x + h * 0.1, y - h * 0.5), (x + h * 0.14, y - h * 0.18)]), I["wrap"])
    svg.p(path([(x - h * 0.11, y - h * 0.48), (x - h * 0.09, y - h * 0.78), (x + h * 0.09, y - h * 0.78), (x + h * 0.11, y - h * 0.48)]), I["cloth"])
    # arm
    svg.p(path([(x + facing * h * 0.08, y - h * 0.76), (x + facing * h * 0.13, y - h * 0.52), (x + facing * h * 0.1, y - h * 0.5),
                (x + facing * h * 0.04, y - h * 0.74)]), I["skin"])
    svg.circle(x, y - h * 0.86, h * 0.085, I["skin"])
    if load == "bananas":
        svg.p(_lobe(x, y - h * 1.0, h * 0.17, h * 0.08, g), I["load"])
    elif load == "basket":
        svg.p(path([(x - h * 0.14, y - h * 0.95), (x + h * 0.14, y - h * 0.95), (x + h * 0.11, y - h * 1.07), (x - h * 0.11, y - h * 1.07)]), I["load"])


def enkaji(svg, x, y, w, I, seed, light=-1):
    """Maasai enkaji: a low loaf-shaped hut of mud and dung over a stick frame, rounded ends, flat-ish top, a small
    dark doorway in a short entrance lobe, the plaster patched in two tones. I: wall, wall_sh, patch, door, ground_sh."""
    g = _rng(seed)
    h = w * g.uniform(0.32, 0.4)
    _shadow(svg, x, y, w * 1.1, I["ground_sh"], light)
    top = []
    for k in range(15):
        t = k / 14
        a = math.pi * t
        yy = y - h * (math.sin(a) ** 0.45) * (1 + g.uniform(-0.04, 0.04))
        top.append((x - w / 2 + w * t, yy))
    body = smooth_path([(x - w / 2, y)] + top + [(x + w / 2, y)])
    svg.p(body, I["wall_sh"])
    cid = svg.clip(body)
    svg.add(f'<g clip-path="url(#{cid})">')
    # lit side and crown: the sun-facing half and the top catch the light, the far end stays in shade
    svg.p(path([(x + light * w * 0.7, y + 2), (x + light * w * 0.7, y - h * 1.2), (x - light * w * 0.25, y - h * 1.2),
                (x - light * w * 0.05, y - h * 0.55), (x + light * w * 0.08, y + 2)]), I["wall"])
    for _ in range(3):   # plaster patches
        px, py = x + g.uniform(-0.35, 0.35) * w, y - g.uniform(0.2, 0.75) * h
        svg.p(_lobe(px, py, w * g.uniform(0.06, 0.1), h * g.uniform(0.08, 0.14), g, n=7), I["patch"])
    svg.add("</g>")
    dx = x - light * w * 0.18
    svg.p(smooth_path([(dx - w * 0.07, y), (dx - w * 0.07, y - h * 0.45), (dx, y - h * 0.55), (dx + w * 0.07, y - h * 0.45),
                       (dx + w * 0.07, y)]), I["door"])


def giraffe(svg, x, y, h, I, seed, facing=1, browse=False):
    """Masai giraffe (Commons photos, Arusha/Amboseli): sloping back, long neck, ossicones, mane; the coat as a
    network of jagged leaf-shaped patches on a cream ground (not dots); far legs in shade; contact shadow.
    I: coat, patch, patch_sh, shade, mane, hoof, ground_sh. h = height to the ossicones."""
    g = _rng(seed)
    f = facing
    s = h / 100.0
    def P(px, py):
        return (x + f * px * s, y + py * s)
    svg.p(smooth_path([P(-34, 1), P(0, -2), P(34, 1), P(0, 3)]), I["ground_sh"])
    # legs: far pair in shade first, then near pair; slightly knobbed knees, dark hooves
    for (lx, far) in [(-16, True), (17, True), (-21, False), (12, False)]:
        col = I["shade"] if far else I["coat"]
        dx = 2 if far else 0
        svg.p(path([P(lx - 2.6 + dx, -44), P(lx + 2.6 + dx, -44), P(lx + 1.9 + dx, -24), P(lx + 2.3 + dx, -20),
                    P(lx + 1.6 + dx, -2), P(lx - 1.4 + dx, -2), P(lx - 1.9 + dx, -20), P(lx - 1.6 + dx, -24)]), col)
        svg.p(path([P(lx - 1.6 + dx, -2.5), P(lx + 1.8 + dx, -2.5), P(lx + 2.0 + dx, 0), P(lx - 1.8 + dx, 0)]), I["hoof"])
    # body (sloping from withers to rump) and neck
    body = [P(-27, -46), P(-25, -54), P(-10, -58), P(8, -62), P(20, -64), P(26, -58), P(24, -46), P(10, -42), P(-14, -42)]
    nt = (44, -96) if not browse else (50, -90)
    neck = [P(16, -60), P(22, -72), P(30, -84), P(nt[0] - 6, nt[1]), P(nt[0] + 2, nt[1] + 2), P(38, -80), P(30, -64), P(26, -54)]
    svg.p(smooth_path(body), I["coat"])
    svg.p(smooth_path(neck), I["coat"])
    # mane along the back of the neck
    svg.p(path([P(16, -61), P(22, -73), P(30, -85), P(nt[0] - 6, nt[1] - 1), P(nt[0] - 7, nt[1] + 2), P(28, -82),
                P(20, -70), P(14, -60)]), I["mane"])
    # head, ossicones, ear
    hx, hy = nt
    svg.p(smooth_path([P(hx - 6, hy - 1), P(hx, hy - 5), P(hx + 10, hy - 1), P(hx + 14, hy + 3), P(hx + 11, hy + 6),
                       P(hx + 1, hy + 4)]), I["coat"])
    for ox in (-2, 2):
        svg.p(path([P(hx + ox - 0.8, hy - 4), P(hx + ox + 0.8, hy - 4), P(hx + ox + 0.9, hy - 10), P(hx + ox - 0.9, hy - 10)]), I["mane"])
    svg.p(path([P(hx - 4, hy - 2), P(hx - 9, hy - 5), P(hx - 5, hy + 1)]), I["patch"])
    # coat: jagged patches tiled over body and neck (clipped), cream gaps between them
    clip = svg.clip(smooth_path(body) + " " + smooth_path(neck))
    svg.add(f'<g clip-path="url(#{clip})">')
    for py in range(-100, -38, 8):
        off = (py // 8) % 2 * 4
        for px in range(-30, 50, 8):
            cx, cy = px + off + g.uniform(-0.8, 0.8), py + g.uniform(-0.8, 0.8)
            r = 3.1 * g.uniform(0.85, 1.15)
            pts = [P(cx + r * math.cos(a) * g.uniform(0.75, 1.1), cy + r * math.sin(a) * g.uniform(0.75, 1.1))
                   for a in [k * math.pi / 3 + 0.3 for k in range(6)]]
            svg.p(path(pts), I["patch"] if cy > -58 or g.random() < 0.85 else I["patch_sh"])
    # belly shade
    svg.p(path([P(-30, -40), P(30, -40), P(26, -47), P(-24, -46)]), I["shade"], 'fill-opacity="0.55"')
    svg.add("</g>")
    # tail
    svg.p(path([P(-26, -54), P(-30, -40), P(-29, -36), P(-27.5, -40), P(-25, -52)]), I["mane"])


def zebu(svg, x, y, L, I, seed, facing=1):
    """East African zebu (Maasai cattle, Commons photos): humped back, deep dewlap, lyre horns, thin legs, coat in
    one of several colours with a shaded belly and far legs, a contact shadow. I: coat, coat_sh, horn, hoof, ground_sh."""
    g = _rng(seed)
    f = facing
    s = L / 40.0
    def P(px, py):
        return (x + f * px * s, y + py * s)
    svg.p(smooth_path([P(-20, 0.8), P(0, -1), P(20, 0.8), P(0, 2)]), I["ground_sh"])
    for (lx, far) in [(-12, True), (11, True), (-15, False), (8, False)]:
        col = I["coat_sh"] if far else I["coat"]
        dx = 1.2 if far else 0
        svg.p(path([P(lx - 1.3 + dx, -12), P(lx + 1.3 + dx, -12), P(lx + 1.0 + dx, -1), P(lx - 0.9 + dx, -1)]), col)
        svg.p(path([P(lx - 1.0 + dx, -1.2), P(lx + 1.1 + dx, -1.2), P(lx + 1.2 + dx, 0), P(lx - 1.1 + dx, 0)]), I["hoof"])
    body = [P(-18, -13), P(-18, -20), P(-10, -22), P(4, -22), P(8, -26), P(12, -25), P(14, -21), P(17, -19), P(16, -11),
            P(12, -9), P(0, -10), P(-12, -10)]
    svg.p(smooth_path(body), I["coat"])
    svg.p(path([P(-17, -13), P(14, -12), P(12, -9), P(0, -10), P(-12, -10)]), I["coat_sh"])
    # head and dewlap
    svg.p(smooth_path([P(15, -20), P(21, -21), P(25, -16), P(23, -13), P(18, -14), P(16, -11)]), I["coat"])
    svg.p(path([P(15, -14), P(17, -8), P(14, -9)]), I["coat_sh"])
    # lyre horns
    svg.p(f"M{P(20, -21)[0]:.1f},{P(20, -21)[1]:.1f} Q{P(17, -27)[0]:.1f},{P(17, -27)[1]:.1f} {P(20, -29)[0]:.1f},{P(20, -29)[1]:.1f} "
          f"L{P(21, -28.5)[0]:.1f},{P(21, -28.5)[1]:.1f} Q{P(19, -26)[0]:.1f},{P(19, -26)[1]:.1f} {P(21.5, -21)[0]:.1f},{P(21.5, -21)[1]:.1f} Z", I["horn"])
    # tail
    svg.p(path([P(-18, -19), P(-20, -10), P(-19, -8), P(-18.5, -11), P(-17, -18)]), I["coat_sh"])


def field_stone(svg, x, y, w, I, seed, light=-1):
    """c4 b2: a laterite/lava stone seated in the dry grass (Moshi plain photos): faceted outline, lit top plane on
    the sun side, shaded flank, a cast shadow on the ground and two grass blades at its foot.
    I: lit, mid, shade, ground_sh, blade."""
    g = _rng(seed)
    h = w * g.uniform(0.45, 0.7)
    sd = -light  # shadow falls away from the light
    svg.p(smooth_path([(x - w * 0.5, y + 0.5), (x + sd * w * 0.4, y - 0.6), (x + sd * w * 0.9, y + 0.8),
                       (x, y + w * 0.16)]), I["ground_sh"])
    out = [(x - w * 0.5, y), (x - w * g.uniform(0.42, 0.5), y - h * 0.55), (x - w * 0.18, y - h),
           (x + w * g.uniform(0.1, 0.25), y - h * g.uniform(0.85, 1.0)), (x + w * 0.5, y - h * 0.45), (x + w * 0.5, y)]
    svg.p(path(out), I["mid"])
    svg.p(path([(x + sd * w * 0.08, y - h * 0.9), (x + sd * w * 0.5, y - h * 0.45), (x + sd * w * 0.5, y),
                (x + sd * w * 0.02, y)]), I["shade"])
    svg.p(path([out[1], out[2], out[3], (x + w * 0.05, y - h * 0.62), (x - w * 0.3, y - h * 0.45)]), I["lit"])
    for k in (-0.55, 0.4):
        bx = x + k * w
        svg.p(path([(bx - 0.8, y + 0.4), (bx + k * 2, y - w * 0.35), (bx + 0.8, y + 0.4)]), I["blade"])


def termite_mound(svg, x, y, h, I, seed, light=-1):
    """c4 b2: an East African termite mound (Commons savanna photos): a lumpy laterite spire with one or two side
    turrets, lit on the sun side, a shaded flank with vertical runnels, a cast shadow and grass at its foot.
    I: lit, mid, shade, ground_sh, blade."""
    g = _rng(seed)
    w = h * g.uniform(0.55, 0.75)
    sd = -light
    svg.p(smooth_path([(x - w * 0.6, y + 0.5), (x + sd * w * 0.5, y - 0.8), (x + sd * w * 1.4, y + 1.0),
                       (x, y + h * 0.08)]), I["ground_sh"])
    tx = x + g.uniform(-0.1, 0.1) * w
    out = [(x - w * 0.55, y), (x - w * 0.42, y - h * 0.35), (x - w * 0.5, y - h * 0.52), (x - w * 0.36, y - h * 0.6),
           (x - w * 0.22, y - h * 0.82), (tx - w * 0.08, y - h), (tx + w * 0.1, y - h * 0.97), (x + w * 0.2, y - h * 0.7),
           (x + w * 0.38, y - h * 0.45), (x + w * 0.5, y - h * 0.2), (x + w * 0.58, y)]
    out = [(px + g.uniform(-0.6, 0.6), py) for px, py in out]
    svg.p(path(out), I["mid"])
    # shaded flank (away from the light) and the lit flank, both following the lumps
    half = [p for p in out if (p[0] - tx) * sd >= -w * 0.05]
    svg.p(path([(tx + sd * w * 0.02, y - h * 0.96)] + sorted(half, key=lambda p: p[1]) + [(tx + sd * w * 0.05, y)]),
          I["shade"])
    svg.p(path([(tx - sd * w * 0.04, y - h * 0.95), (x - sd * w * 0.3, y - h * 0.62), (x - sd * w * 0.42, y - h * 0.3),
                (x - sd * w * 0.2, y - h * 0.45)]), I["lit"])
    for k in range(2):
        rx = tx + sd * w * (0.15 + 0.15 * k)
        svg.p(path([(rx, y - h * (0.7 - 0.1 * k)), (rx + 0.9, y - h * (0.7 - 0.1 * k)), (rx + 1.4, y - h * 0.12),
                    (rx + 0.3, y - h * 0.12)]), I["mid"])
    for k in (-0.6, -0.35, 0.45, 0.62):
        bx = x + k * w
        svg.p(path([(bx - 0.9, y + 0.5), (bx + k * 3, y - h * 0.16), (bx + 0.9, y + 0.5)]), I["blade"])


def thorn_bush(svg, x0, x1, ybase, h, I, seed, light=-1):
    """A low thorn/euphorbia hedge along a field edge: a ragged shade mass of small twiggy clusters with dark gaps,
    lit clusters on top toward the sun. I: shade, mid, lit."""
    g = _rng(seed)
    x = x0
    while x < x1:
        r = h * g.uniform(0.3, 0.55)
        yy = ybase(x) - r * g.uniform(0.4, 0.9)
        svg.p(_lobe(x, yy + r * 0.3, r * 1.25, r * 0.75, g, n=8, jit=0.35), I["shade"])
        if g.random() < 0.8:
            svg.p(_lobe(x - light * r * 0.1, yy, r * 0.85, r * 0.5, g, n=7, jit=0.35), I["mid"])
        if g.random() < 0.5:
            svg.p(_lobe(x + light * r * 0.35, yy - r * 0.3, r * 0.4, r * 0.25, g, n=6), I["lit"])
        x += r * g.uniform(1.0, 1.7)


def church_tz(svg, x, y, w, I, seed, light=-1, night=False, lights=None):
    """A Kilimanjaro Lutheran/Catholic mission church (Moshi, Marangu): a white rendered nave under a red iron roof in
    3/4 view (chagga_house) and a square west tower with lit/shade faces, a belfry opening, a pyramid roof and a cross.
    I: chagga_house keys + tower, tower_sh."""
    nave = dict(I)
    nave["wall"], nave["wall_sh"], nave["brick"] = I["tower"], I["tower_sh"], I["tower"]
    chagga_house(svg, x, y, w, nave, seed, light=light, night=night, lights=lights, side=1)
    tw, th = w * 0.32, w * 0.95
    tx = x - tw * 0.6
    svg.p(path([(tx, y), (tx, y - th), (tx + tw, y - th), (tx + tw, y)]), I["tower"] if light < 0 else I["tower_sh"])
    svg.p(path([(tx + tw, y), (tx + tw, y - th), (tx + tw * 1.45, y - th - tw * 0.12), (tx + tw * 1.45, y - tw * 0.12)]),
          I["tower_sh"] if light < 0 else I["tower"])
    # belfry opening and door
    svg.p(smooth_path([(tx + tw * 0.32, y - th * 0.72), (tx + tw * 0.32, y - th * 0.84), (tx + tw * 0.5, y - th * 0.88),
                       (tx + tw * 0.68, y - th * 0.84), (tx + tw * 0.68, y - th * 0.72)]), I["door"])
    svg.p(smooth_path([(tx + tw * 0.3, y), (tx + tw * 0.3, y - th * 0.2), (tx + tw * 0.5, y - th * 0.24), (tx + tw * 0.7, y - th * 0.2),
                       (tx + tw * 0.7, y)]), I["door"])
    # pyramid roof (lit and shade halves) and a cross
    ap = (tx + tw * 0.72, y - th - tw * 1.1)
    svg.p(path([(tx - tw * 0.08, y - th), (tx + tw * 1.0, y - th), ap]), I["roof"])
    svg.p(path([(tx + tw * 1.0, y - th), (tx + tw * 1.52, y - th - tw * 0.14), ap]), I["roof_sh"])
    cw = max(1.0, tw * 0.06)
    svg.rect(ap[0] - cw / 2, ap[1] - tw * 0.4, cw, tw * 0.4, I["door"])
    svg.rect(ap[0] - tw * 0.13, ap[1] - tw * 0.3, tw * 0.26, cw, I["door"])


def grass_tuft(svg, x, y, h, I, seed, light=-1, n=7):
    """Dry savanna tuft: arching filled blades in two tones over a small shadow. I: blade, blade_sh, ground_sh."""
    g = _rng(seed)
    svg.p(smooth_path([(x - h * 0.5, y + 0.5), (x, y - h * 0.06), (x + h * 0.55, y + 0.5), (x, y + h * 0.08)]), I["ground_sh"])
    for k in range(n):
        u = -1 + 2 * (k + g.uniform(0.2, 0.8)) / n
        ln = h * g.uniform(0.6, 1.0) * (1 - 0.3 * abs(u))
        tx = x + u * h * 0.55
        ty = y - ln
        bw = max(A * 0.7, h * 0.05)
        bx = x + u * h * 0.12
        col = I["blade"] if (u * light >= -0.2) else I["blade_sh"]
        svg.p(f"M{bx - bw:.1f},{y:.1f} Q{bx + (tx - bx) * 0.2:.1f},{ty + ln * 0.2:.1f} {tx:.1f},{ty:.1f} "
              f"Q{bx + (tx - bx) * 0.3 + bw:.1f},{ty + ln * 0.35:.1f} {bx + bw:.1f},{y:.1f} Z", col)
