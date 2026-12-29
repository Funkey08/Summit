"""Rainier alternative A (the standard's recipe): the near meadow's kit, drawn in the Matterhorn's language.

Flat planes, 2-3 tones per object, crisp edges, no texture fields: a framing subalpine fir of drooping tiers, a seated
boulder with no cracks, a flower drift drawn as ONE silhouette (a leaf mound and a few flower spikes), a sedge tuft.
"""
import math
import random

from poster import path, smooth_path


def _g(seed):
    return random.Random(seed * 7919 + 13)


# ------------------------------------------------------------------ the framing fir
def frame_fir(s, x, y, h, I, seed, light=1, hw_k=0.12, lit_share=0.4):
    """Abies lasiocarpa as a framing spire of drooping tiers: a narrow dark core, then one drooping bough per tier
    and side (whorls offset between the sides, lengths and spacing varied, never a stack of chevrons), drawn top
    down so each bough's upper edge lies over the one above it. Shade-side boughs in the dark tone, sun-side
    boughs in the mid tone, a thin lit upper edge on a few sun-side boughs. Returns the leader tip."""
    g = _g(seed)
    hw = h * hw_k
    top = (x + g.uniform(-1, 1), y - h)
    s.p(path([top, (x + hw * 0.07, y - h * 0.55), (x + hw * 0.12, y + 2), (x - hw * 0.12, y + 2), (x - hw * 0.07, y - h * 0.55)]),
        I["shade"])
    boughs = []
    for sd in (-1, 1):
        yy = y - h * (0.9 if sd == light else 0.92) + (h * 0.012 if sd > 0 else 0)
        while True:
            t = (yy - (y - h)) / h
            st = h * g.uniform(0.04, 0.062) * (0.8 + 0.45 * t)
            if yy + st * 0.8 > y - 4:
                break
            w = hw * (0.16 + 0.84 * t ** 0.75) * g.uniform(0.8, 1.15)
            if g.random() < 0.15:
                w *= 0.75
            boughs.append((yy, sd, w, st, t))
            yy += st * g.uniform(0.82, 1.0)
    boughs.sort()
    for (yy, sd, w, st, t) in boughs:
        droop = st * g.uniform(0.6, 0.9)
        th = st * g.uniform(0.85, 1.05)
        pts = [(x - sd * hw * 0.06, yy - st * 0.25), (x + sd * w * 0.45, yy - st * 0.05), (x + sd * w * 0.82, yy + droop * 0.5),
               (x + sd * w * 1.04, yy + droop * 1.1), (x + sd * w * 0.8, yy + droop + th * 0.2), (x + sd * w * 0.62, yy + th * 0.62 + droop * 0.4),
               (x + sd * w * 0.48, yy + th * 0.8), (x + sd * w * 0.26, yy + th * 0.74), (x - sd * hw * 0.06, yy + th)]
        sun = sd == light
        if g.random() < 0.4:       # a notch under the tip: the bough's spray splits in two (breaks the paddle look)
            pts.insert(5, (x + sd * w * 0.7, yy + droop * 0.62 + th * 0.12))
        s.p(path(pts), I["mid"] if sun else I["shade"])
        if sun and t < 0.8 and g.random() < lit_share:
            e = 2.4 + 3.2 * t
            s.p(path(pts[:4] + [(x + sd * w * 0.8, yy + droop * 0.45 + e), (x + sd * w * 0.42, yy - st * 0.05 + e),
                                (x, yy - st * 0.25 + e * 0.8)]), I["lit"])
    lw = hw * 0.07
    s.p(path([top, (x + lw, y - h * 0.84), (x - lw, y - h * 0.84)]), I["shade"])
    s.p(path([top, (x + light * lw, y - h * 0.84), (x + light * lw * 0.2, y - h * 0.84)]), I["mid"])
    s.p(path([top, (x + light * hw * 0.06, y - h * 0.95), (x + light * hw * 0.015, y - h * 0.95)]), I["lit"])
    return top


# ------------------------------------------------------------------ boulders
def boulder(s, x, y, w, h, I, seed, light=1, ground=None):
    """A seated boulder in three tones: a rounded-angular body in the mid tone, the off-sun side in shade, one big
    lit top plane; its foot sunk under a lip of turf (`ground`) so it sits IN the grass. No cracks."""
    g = _g(seed + 5)
    n = 7
    out = [(x - w / 2, y)]
    for i in range(1, n):
        t = i / n
        a = math.pi * (1 - t)
        r = g.uniform(0.86, 1.06)
        out.append((x + math.cos(a) * w / 2 * r, y - math.sin(a) ** 0.8 * h * r))
    out.append((x + w / 2, y))
    s.p(path(out), I["mid"])
    split = x + light * w * g.uniform(-0.22, -0.05)
    off = [(px, py) for px, py in out if (px - split) * light <= 0]
    s.p(path(off + [(split + light * w * 0.06, y)]), I["shade"])
    hi = min(py for _, py in out)
    topp = [(px, py) for px, py in out[1:-1] if py < hi + h * 0.4 and (px - split) * light > -w * 0.12]
    if len(topp) >= 2:
        a_, b_ = topp[0], topp[-1]
        s.p(path(topp + [(b_[0] - light * w * 0.05, b_[1] + h * 0.2), (x + light * w * 0.1, hi + h * 0.36),
                         (a_[0] + light * w * 0.06, a_[1] + h * 0.16)]), I["lit"])
    if ground:
        # the turf lip over the foot: a gentle lens with a few blunt grass points
        pts = [(x - w * 0.62, y + 2)]
        for k in range(7):
            u = (k + 0.5) / 7
            pts.append((x - w * 0.58 + w * 1.16 * u, y - h * (0.06 + 0.06 * (k % 2)) * g.uniform(0.7, 1.3)))
        pts.append((x + w * 0.62, y + 2))
        pts.append((x, y + h * 0.12))
        s.p(smooth_path(pts), ground)


# ------------------------------------------------------------------ flower drifts (one silhouette each)
def sedge(s, x, y, h, lit, shade, seed, light=1):
    """A sedge tuft as one fountain: 7-9 arching blades of unequal length fanning from one foot, the back blades in
    the shade tone, the sun-side front blades lit. Reads as one clump, never a row of spikes."""
    g = _g(seed + 31)
    n = g.randint(7, 9)
    blades = []
    for k in range(n):
        u = (k + g.uniform(0.2, 0.8)) / n - 0.5          # -0.5 left .. 0.5 right
        L = h * (1.0 - 0.75 * abs(u) ** 1.4) * g.uniform(0.75, 1.05)
        blades.append((u, L))
    order = sorted(blades, key=lambda b: (b[0] * light > 0.05, g.random()))
    for u, L in order:
        ang = u * 2.8                                       # lean outward, more at the flanks
        tx = x + math.sin(ang) * L * 0.9
        ty = y - math.cos(ang * 0.75) * L
        bw = max(1.6, h * 0.06)
        mx, my = x + u * h * 0.3 + math.sin(ang) * L * 0.38, y - L * 0.55
        pts = [(x - bw * 0.6 + u * h * 0.32, y + 1), (mx - bw * 0.5, my), (tx, ty), (mx + bw * 0.5, my + bw * 0.4),
               (x + bw * 0.6 + u * h * 0.32, y + 1)]
        ink = lit if u * light > 0.05 and g.random() < 0.85 else shade
        s.p(smooth_path(pts), ink)


def shrub_mound(s, x, y, w, h, dark, mid, seed, light=1):
    """A low undergrowth mound at a stand's foot: 4-5 rounded humps of unequal size (never a row of teeth), the
    sun-side humps' upper half in the mid tone."""
    g = _g(seed + 77)
    n = 5
    pts = [(x - w / 2, y + 2)]
    humps = []
    for k in range(n):
        u = (k + 0.5) / n
        hx = x - w / 2 + w * u + g.uniform(-0.04, 0.04) * w
        hh = h * (0.55 + 0.45 * math.sin(math.pi * (0.15 + 0.7 * u))) * g.uniform(0.75, 1.15)
        humps.append((hx, hh))
        pts.append((hx - w / n * 0.42, y - hh * 0.72))
        pts.append((hx, y - hh))
        pts.append((hx + w / n * 0.42, y - hh * 0.74))
    pts.append((x + w / 2, y + 2))
    s.p(smooth_path(pts), dark)
    for hx, hh in humps:
        if (hx - x) * light > -w * 0.1:
            r = w / n * 0.5
            # a lit cap: the sun-side shoulder of the hump, a crescent following its top
            s.p(smooth_path([(hx - light * r * 0.25, y - hh * 0.97), (hx + light * r * 0.35, y - hh * 0.93),
                             (hx + light * r * 0.75, y - hh * 0.74), (hx + light * r * 0.45, y - hh * 0.8),
                             (hx, y - hh * 0.88)]), mid)


def _leaf_mound(s, x, y, w, h, ink, ink2, g, light):
    """A low mound of leaves with a softly toothed top (palmate leaflets), the sun-side half lighter."""
    pts = [(x - w / 2, y + 1)]
    m = 9
    for k in range(m):
        u = (k + 0.5) / m
        hh = h * math.sin(math.pi * u) ** 0.6 * g.uniform(0.85, 1.12)
        pts.append((x - w / 2 + w * (u - 0.04), y - hh * 0.8))
        pts.append((x - w / 2 + w * u, y - hh))
    pts.append((x + w / 2, y + 1))
    s.p(path(pts), ink)
    half = [(px, py) for px, py in pts[1:-1] if (px - x) * light > w * 0.04]
    if half:
        s.p(path([(x + light * w * 0.04, y + 1)] + (half if light > 0 else half[::-1]) + [(x + light * w / 2, y + 1)]), ink2)


def _palm_mound(s, x, y, w, h, ink, ink2, g, light):
    """Lupine's leaves as ONE low mound: a softly lobed top (the hand-shaped leaves seen from the side, 6-8 lobes
    of unequal height), the sun-side half one step lighter. One silhouette, never separate pillows or confetti."""
    n = g.randint(6, 8)
    top = []
    for k in range(n):
        u = (k + 0.5) / n
        hk = h * (0.5 + 0.5 * math.sin(math.pi * u) ** 0.8) * g.uniform(0.8, 1.12)
        cx = x - w / 2 + w * u
        top.append((cx - w / n * 0.42, y - hk * 0.78))
        top.append((cx, y - hk))
        top.append((cx + w / n * 0.42, y - hk * 0.8))
    s.p(smooth_path([(x - w / 2, y + 1)] + top + [(x + w / 2, y + 1)]), ink)
    sun = [p for p in top if (p[0] - x) * light > 0]
    if light < 0:
        sun = sun[::-1]
    if len(sun) >= 3:
        s.p(smooth_path([(x, y + 1), (x, sun[0][1] + h * 0.1)] + sun + [(x + light * w / 2, y + 1)]), ink2)


def _brush(s, x, y, hh, wd, I, light, g, lean=None):
    """Indian paintbrush: a leafy green stem carrying a slim flame-shaped head of bracts (twice as tall as wide),
    its sides broken by two or three short bract tips, green-tinged where it leaves the stem, deep magenta body,
    the sun side mid and the upper tips bright. Never a cup (tulip) and never stacked tiers (a little fir)."""
    if lean is None:
        lean = g.uniform(-0.08, 0.08) * hh
    sw = max(1.2, hh * 0.03)
    hy = y - hh * 0.3                                    # where the head begins (low: a short stem)
    Hh = hh * 0.62
    wd = hh * 0.19
    s.p(path([(x - sw, y), (x + lean * 0.4 - sw * 0.7, hy + 2), (x + lean * 0.4 + sw * 0.7, hy + 2), (x + sw, y)]), I["leaf"])
    for d, ly in ((-1, 0.16), (1, 0.28)):                # two narrow stem leaves
        bx, by = x + lean * ly, y - hh * ly
        s.p(path([(bx, by), (bx + d * wd * 0.6, by - hh * 0.14), (bx + d * wd * 0.15, by - hh * 0.04)]), I["leaf2"])
    cx = x + lean * 0.5
    j = [g.uniform(0.85, 1.15) for _ in range(6)]

    def side(sd):
        return [(cx + sd * wd * 0.16, hy + 2), (cx + sd * wd * 0.4, hy - Hh * 0.22), (cx + sd * wd * 0.56 * j[0 if sd > 0 else 3], hy - Hh * 0.36),
                (cx + sd * wd * 0.42, hy - Hh * 0.44), (cx + sd * wd * 0.5 * j[1 if sd > 0 else 4], hy - Hh * 0.62),
                (cx + sd * wd * 0.3, hy - Hh * 0.7), (cx + sd * wd * 0.32 * j[2 if sd > 0 else 5], hy - Hh * 0.86),
                (cx + sd * wd * 0.12, hy - Hh * 0.9)]
    R, L = side(1), side(-1)
    tip = (cx + g.uniform(-0.5, 0.5), hy - Hh)
    s.p(path(L + [tip] + R[::-1]), I["shade"])
    S = R if light > 0 else L
    s.p(path([(cx, hy + 2)] + S + [tip]), I["mid"])
    s.p(path(L[4:] + [tip] + R[4:][::-1]), I["lit"])
    s.p(path([L[0], L[1], (cx, hy - Hh * 0.16), R[1], R[0]]), I["leaf2"])     # green-tinged bracts at the base


def _lobed(s, x, y, hh, wd, prof, lean, nb, dark, mid, top, light, g, bump=0.14, cap=None):
    """A flower head as ONE soft silhouette: width profile prof(t) (t = 0 foot .. 1 crown), its outline scalloped by
    nb floret lobes per side, a ROUNDED crown (a half-ellipse of radius wd/2*prof(1), never a point), leaning by
    `lean` px at the top. Dark body; a sun-side strip mid; the crown's sun quarter in the paler tone (if cap)."""
    m = 2 * nb
    ph = g.randint(0, 1)
    tc = 0.86                                   # the scalloped sides stop here; the rounded crown closes above

    def cx(t):
        return x + lean * t

    def side(sd):
        pts = []
        for k in range(m + 1):
            t = tc * k / m
            b = 1 + bump * (1 if (k + ph + (sd > 0)) % 2 else -0.7)
            pts.append((cx(t) + sd * wd / 2 * prof(t) * b, y - hh * t))
        return pts
    R, L = side(1), side(-1)
    rx = wd / 2 * prof(tc)
    ry = hh * (1 - tc) + rx * 0.25
    ccx, ccy = cx(tc), y - hh * tc
    arc = [(ccx + lean * (1 - tc) * math.sin(math.pi / 2 * (i / 6)) * 0.0 - rx * math.cos(math.pi * i / 6),
            ccy - ry * math.sin(math.pi * i / 6)) for i in range(1, 6)]
    s.p(smooth_path(L + arc + R[::-1]), dark)
    # the sun-side strip: from a line a little inside the centre out to the sun edge and the sun half of the crown
    inner = [(cx(tc * k / m) + light * wd * 0.1 * prof(tc * k / m), y - hh * tc * k / m) for k in range(m + 1)]
    S = R if light > 0 else L
    sun_arc = [p for p in arc if (p[0] - ccx) * light > 0]
    if light > 0:
        sun_arc = sun_arc[::-1]
    s.p(smooth_path(inner + [(ccx + light * rx * 0.1, ccy - ry * 0.98)] + sun_arc[::-1] + S[::-1]), mid)
    if cap:
        # a small paler crescent on the sun shoulder of the crown (unopened florets / bright bract tips)
        s.p(smooth_path([(ccx + light * rx * 0.15, ccy - ry * 0.95), (ccx + light * rx * 0.75, ccy - ry * 0.62),
                         (ccx + light * rx * 0.95, ccy - ry * 0.05), (ccx + light * rx * 0.55, ccy - ry * 0.45)]), top)


def _raceme(s, x, y, hh, wd, dark, mid, top, light, g, lean=0.0):
    """A lupine raceme: a slender spike leaning a little, nearly cylindrical, softly beaded by whorls of florets,
    ending in a ROUNDED tip (never a crystal point); dark body, a narrow mid strip on the sun edge, a small pale
    tip. The whole stalk leans (lean = top offset in px) and bows a little its own way."""
    m = 10
    bend = g.uniform(-0.05, 0.05) * hh

    def cx(t):
        return x + lean * t + bend * t * t

    def wid(t):
        return wd / 2 * ((1 - 0.22 * t) if t < 0.72 else 0.84 * max(0.0, 1 - ((t - 0.72) / 0.28) ** 2) ** 0.5)

    def side(sd, k_out=1.0):
        pts = []
        for k in range(m + 1):
            t = k / m
            bead = 1.08 if k % 2 else 0.95
            pts.append((cx(t) + sd * max(0.3, wid(t) * bead * k_out), y - hh * t))
        return pts
    R, L = side(1), side(-1)
    s.p(smooth_path(L + R[::-1]), dark)
    S = R if light > 0 else L
    inner = [(cx(k / m) + light * wid(k / m) * 0.15, y - hh * k / m) for k in range(m + 1)]
    s.p(smooth_path(inner + S[::-1]), mid)
    c = int(m * 0.8)
    s.p(smooth_path(L[c:] + R[c:][::-1]), top)


def _spike(s, x, y, hh, wd, dark, mid, top, light, g, bumps=6, sharp=1.0):
    """A flower spike as one silhouette with a floret edge: a tapering cone whose sides step out in small rounded
    bumps (florets), the whole in the dark tone, the sun side mid, the top in a paler tone."""
    def edge(sd):
        pts = []
        for k in range(bumps):
            t0, t1 = k / bumps, (k + 0.5) / bumps
            w0 = wd / 2 * (1 - 0.82 * t0)
            w1 = wd / 2 * (1 - 0.82 * t1) * (1.18 + 0.1 * sharp)
            pts.append((x + sd * w0 * 0.8, y - hh * t0))
            pts.append((x + sd * w1, y - hh * (t1 - 0.02)))
        return pts
    bend = g.uniform(-0.09, 0.09) * hh               # each spike curves a little its own way

    def bent(pts):
        return [(px + bend * max(0.0, (y - py) / hh) ** 2, py) for px, py in pts]
    tipp = (x + g.uniform(-0.6, 0.6), y - hh * (1.02 + 0.04 * sharp))
    R, L = edge(1), edge(-1)
    s.p(path(bent(L + [tipp] + R[::-1])), dark)
    S = R if light > 0 else L
    s.p(path(bent([(x, y)] + S + [tipp])), mid)
    # the top third in the paler tone (lupine: unopened pale tip; paintbrush: bright bract tuft)
    cut = int(len(S) * 0.6)
    s.p(path(bent([(x - wd * 0.12, y - hh * 0.62)] + L[cut:] + [tipp] + R[cut:][::-1] + [(x + wd * 0.12, y - hh * 0.62)])), top)


def drift(s, kind, x, y, w, size, I, seed, light=1):
    """A flat flower drift: a leaf mound and 5-8 flower spikes of one species standing out of it in two staggered
    rows (overlapping, so the drift reads as one silhouette). Beargrass: a grass fountain and 3 cream plumes."""
    g = _g(seed)
    leaf, leaf2 = I["leaf2"], I["leaf"]
    if kind == "beargrass":
        # the grassy basal clump: two overlapping arching fountains of long thin leaves (beargrass is a grass-like
        # lily), the back one in the shade tone only
        sedge(s, x - w * 0.18, y, size * 0.56, leaf2, leaf, seed * 3 + 1, light)
        # three plumes of different heights, each a broad soft cone of creamy florets on a short stalk, leaning
        # outward a little; the front fountain is drawn after them and hides their feet
        for j, (dx, hk, bh) in enumerate([(-0.24, 0.26, 0.32), (0.06, 0.34, 0.38), (0.3, 0.2, 0.28)]):
            px = x + dx * w + g.uniform(-2, 2)
            lean = dx * size * 0.22
            by = y - size * hk
            sw = max(1.2, size * 0.022)
            s.p(path([(px - sw, y), (px + lean * 0.3 - sw * 0.7, by + 2), (px + lean * 0.3 + sw * 0.7, by + 2), (px + sw, y)]),
                I["stem"])
            _lobed(s, px + lean * 0.3, by + 2, size * bh, size * 0.3,
                   lambda t: 1.0 - 0.38 * t,
                   lean * 0.5, 3, I["shade"], I["white"], I["white"], light, g, bump=0.1)
        sedge(s, x + w * 0.1, y + 1, size * 0.5, leaf2, leaf, seed * 3 + 2, light)
        return
    # a FEW heads (lupine 4-5, paintbrush 3-4) of clearly different heights, each leaning its own way, standing
    # out of a soft low leaf mound drawn in front of their feet (never a picket row of equal cones)
    n = g.randint(3, 4) if kind == "lupine" else 3
    hs = [1.0, 0.74, 0.58, 0.86, 0.5][:n]
    g.shuffle(hs)
    xs = [-0.34 + 0.68 * (j + g.uniform(-0.2, 0.2)) / max(1, n - 1) for j in range(n)]
    for j, (u, hk) in enumerate(zip(xs, hs)):
        hh = size * hk * g.uniform(0.92, 1.04)
        lean = (u * 0.55 + g.uniform(-0.12, 0.12)) * hh          # outer heads lean outward a little, like a bouquet
        px = x + w * u
        if kind == "lupine":
            # a short green stalk, then the raceme: a soft cone of floret whorls, broad below, rounded crown
            fy = y - size * 0.16
            sw = max(1.1, size * 0.018)
            s.p(path([(px - sw, y), (px + lean * 0.12 - sw, fy), (px + lean * 0.12 + sw, fy), (px + sw, y)]), leaf)
            _lobed(s, px + lean * 0.12, fy + 1, hh * 0.78, size * 0.2,
                   lambda t: 1 - 0.62 * t,
                   lean * 0.78, 5, I["shade"], I["mid"], I["tip"], light, g, bump=0.2, cap=True)
        else:
            # paintbrush: a short flame-shaped bract head sitting just above the leaves (stalk hidden in the mound)
            fy = y - size * 0.17
            _lobed(s, px, fy, hh * 0.4, size * 0.14,
                   lambda t: 0.62 + 0.42 * t,
                   lean * 0.4, 2, I["shade"], I["mid"], I["lit"], light, g, bump=0.24, cap=True)
            # two narrow green leaves clasping the head's foot (the brush sits in its leaves, not on a stick)
            for d in (-1, 1):
                s.p(path([(px + d * size * 0.01, fy + 3), (px + d * size * 0.11, fy - hh * 0.12),
                          (px + d * size * 0.03, fy - hh * 0.04)]), leaf2 if d == light else leaf)
    if kind == "lupine":
        _palm_mound(s, x, y, w * 1.12, size * 0.34, leaf, leaf2, g, light)
        return
    _palm_mound(s, x, y, w * 1.0, size * 0.3, leaf, leaf2, g, light)
