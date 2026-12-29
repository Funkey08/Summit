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
        s.p(path(pts), I["mid"] if sun else I["shade"])
        if sun and t < 0.8 and g.random() < lit_share:
            e = 1.6 + 2.6 * t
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


def _brush(s, x, y, hh, wd, I, light, g):
    """Indian paintbrush: a leafy green stem carrying a slim flame-shaped head of bracts (twice as tall as wide),
    its sides broken by two or three short bract tips, green-tinged where it leaves the stem, deep magenta body,
    the sun side mid and the upper tips bright. Never a cup (tulip) and never stacked tiers (a little fir)."""
    lean = g.uniform(-0.08, 0.08) * hh
    sw = max(1.2, hh * 0.03)
    hy = y - hh * 0.3                                    # where the head begins (low: a short stem)
    Hh = hh * 0.7
    wd = hh * 0.26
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


def _raceme(s, x, y, hh, wd, dark, mid, top, light, g):
    """A lupine raceme: a slender spike, nearly cylindrical below and tapering above, its outline softly beaded
    by whorls of florets; dark body, the sun side mid, only the unopened tip pale."""
    m = 9
    bend = g.uniform(-0.08, 0.08) * hh

    def wid(t):
        return wd / 2 * ((1 - 0.16 * t) if t < 0.55 else (0.912 - 1.75 * (t - 0.55) ** 1.25))

    def side(sd):
        pts = []
        for k in range(m + 1):
            t = k / m
            bead = 1.12 if k % 2 else 0.92
            pts.append((x + sd * max(0.4, wid(t) * bead) + bend * t * t, y - hh * t))
        return pts
    R, L = side(1), side(-1)
    tip = (x + bend + g.uniform(-0.4, 0.4), y - hh * 1.05)
    s.p(smooth_path(L + [tip] + R[::-1]), dark)
    S = R if light > 0 else L
    s.p(smooth_path([(x, y)] + [(x + bend * (k / m) ** 2, y - hh * k / m) for k in range(1, m)] + [tip] + S[::-1]), mid)
    c = int(m * 0.86)
    s.p(smooth_path(L[c:] + [tip] + R[c:][::-1]), top)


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
        blades = [(x - w / 2, y + 1)]
        for k in range(8):
            u = k / 7
            bx = x - w * 0.5 + w * u
            blades.append((bx + (u - 0.5) * w * 0.3, y - size * (0.26 + 0.12 * math.sin(math.pi * u)) * g.uniform(0.8, 1.2)))
            blades.append((x - w * 0.44 + w * 0.88 * (k + 0.5) / 8, y - size * 0.1))
        blades.append((x + w / 2, y + 1))
        s.p(path(blades), leaf)
        half = [p for p in blades[1:-1] if (p[0] - x) * light > 0]
        s.p(path([(x, y + 1)] + half + [(x + light * w / 2, y + 1)]), leaf2)
        for j, (dx, hk) in enumerate([(-0.3, 0.9), (0.04, 1.12), (0.3, 0.82)]):
            px = x + dx * w + g.uniform(-2, 2)
            hh = size * hk
            sw = max(1.3, size * 0.026)
            lean = g.uniform(-0.04, 0.04) * hh
            cy = y - hh * 0.58
            s.p(path([(px - sw, y - size * 0.08), (px + lean - sw * 0.6, cy + 2), (px + lean + sw * 0.6, cy + 2), (px + sw, y - size * 0.08)]),
                I["stem"])
            cw, ch = size * 0.22, hh * 0.38
            cx = px + lean
            # a dense raceme: a bulb-shaped club, widest low, rounded top, its outline scalloped by floret clusters
            def prof(t):
                return cw / 2 * (0.62 + 0.38 * math.sin(math.pi * min(1.0, 0.3 + 0.9 * t))) * (1 - 0.55 * t ** 2.2)
            m = 7
            Rr = [(cx + prof(k / m) * (1.12 if k % 2 else 0.94), cy + 2 - ch * k / m) for k in range(m + 1)]
            left = [(2 * cx - px_, py_) for px_, py_ in Rr]
            club = left + [(cx, cy - ch * 1.04)] + Rr[::-1]
            s.p(smooth_path(club), I["shade"])
            sun = Rr[::-1] if light > 0 else left[::-1]
            s.p(smooth_path([(cx, cy + 2), (cx, cy - ch * 1.04)] + sun), I["white"])
        return
    # spikes gathered in two or three clumps of unequal size (never an evenly spaced row), heights falling off
    # from each clump's tallest spike, back spikes drawn first
    rows = []
    n = g.randint(6, 8)
    xs = sorted(g.uniform(-0.44, 0.44) for _ in range(n))
    for j in range(1, n):
        if xs[j] - xs[j - 1] < 0.07:
            xs[j] = xs[j - 1] + 0.07
    peak = g.choice(range(n))
    for j, u in enumerate(xs):
        back = g.random() < 0.5
        fall = 1.0 - 0.06 * abs(j - peak)
        hh = size * max(0.55, fall) * g.uniform(0.78, 1.0) * (1.05 if back else 0.88)
        rows.append((0 if back else 1, x + w * u, hh))
    rows.sort(key=lambda r: r[0])
    for r, px, hh in rows:
        fy = y - size * (0.12 if r == 0 else 0.03)
        if kind == "lupine":
            _raceme(s, px, fy, hh, size * 0.17, I["shade"], I["mid"], I["tip"], light, g)
        else:
            _brush(s, px, fy, hh * 0.85, size * 0.26, I, light, g)
    if kind == "lupine":
        _palm_mound(s, x, y, w * 1.02, size * 0.24, leaf, leaf2, g, light)
        return
    _palm_mound(s, x, y, w * 1.0, size * 0.18, leaf, leaf2, g, light)
