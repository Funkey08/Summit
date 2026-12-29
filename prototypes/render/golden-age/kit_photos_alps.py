"""Alpine additions for the golden-age kit (g-details-b c3, builder b: from photographs of Zermatt).

New functions live here (not in kit_photos.py, which another branch of this approach also edits) so branches merge
cleanly.

  spruce(svg, x, y, h, I, seed, light)   Norway spruce / arolla seen from the Riffelsee: a ragged spire, tiers of
                                          drooping branch masses (each tier a skirt of hanging sprays), lit sun side,
                                          the trunk showing between the lowest tiers, a contact shadow
"""
import math
import random

from poster import path, smooth_path


def _rng(seed):
    return random.Random(seed * 6151 + 3)


def spruce(svg, x, y, h, I, seed, light=-1):
    """I: trunk, shade, mid, lit, ground_sh (the kit's pine/larch ink dicts work: keys trunk/shade/mid/lit)."""
    g = _rng(seed)
    w = h * g.uniform(0.3, 0.38)
    gsh = I.get("ground_sh", I["shade"])
    svg.p(smooth_path([(x - w * 0.6, y + 1), (x - light * w * 0.1, y - h * 0.02), (x + w * 0.6, y + 1), (x, y + h * 0.03)]), gsh)
    tk = max(1.2, h * 0.03)
    svg.p(path([(x - tk, y), (x - tk * 0.6, y - h * 0.3), (x + tk * 0.6, y - h * 0.3), (x + tk, y)]), I["trunk"])
    ntier = 6 if h > 50 else 5
    base = y - h * 0.12
    for k in range(ntier):
        t0 = k / ntier
        t1 = (k + 1.35) / ntier
        yb = base - (base - (y - h)) * t0
        yt = base - (base - (y - h)) * min(1.0, t1)
        hw = w * (1 - t0) ** 0.9 * g.uniform(0.85, 1.1)
        # a tier: drooping skirt with a ragged lower edge of hanging sprays
        n = 5 if hw > 6 else 3
        edge = []
        for j in range(n + 1):
            u = -1 + 2 * j / n
            edge.append((x + u * hw, yb + (1 - u * u) * hw * 0.12 + g.uniform(-1, 1) * hw * 0.08))
            if j < n:
                um = u + 1.0 / n
                edge.append((x + um * hw, yb + hw * g.uniform(0.12, 0.25)))
        top = (x + g.uniform(-0.6, 0.6), yt)
        pts = [top] + [(edge[0][0] + hw * 0.08, edge[0][1] - hw * 0.15)] + edge + [(edge[-1][0] - hw * 0.08, edge[-1][1] - hw * 0.15)]
        svg.p(path(pts), I["shade"])
        # mid body (the core of the tier) and the sun-side half lit
        svg.p(path([top, (x - light * hw * 0.15, yb - hw * 0.05), (x + light * hw * 0.85, yb - hw * 0.02 + hw * 0.08)]), I["mid"])
        svg.p(path([top, (x + light * hw * 0.25, yb - hw * 0.25), (x + light * hw * 0.8, yb - hw * 0.1),
                    (x + light * hw * 0.45, yb - hw * 0.45)]), I["lit"])
    # ragged spire tip
    svg.p(path([(x - tk * 0.5, y - h * 0.9), (x, y - h * 1.04), (x + tk * 0.5, y - h * 0.9)]), I["shade"])


def boulder(svg, x, y, w, h, I, seed, light=-1, sink=0.18, lichen=True, tufts=None, crack=None):
    """kit_photos.boulder with varied marks (c2 review: 'every boulder carries the same black slash and lichen blob'):
    each block picks its own structure from the photos - a forked crack, a bedding ledge across the lit face (a lit
    step over a thin shade line), a chipped corner, or no mark - and lichen as 1-4 crusts of different sizes and two
    tones, or none. `crack` (optional) inks the crack and ledge lines (default the deep ink)."""
    import galib
    from poster import blob
    ck = crack or I["deep"]
    g = _rng(seed + 909)
    base = y + h * sink
    n = g.choice((6, 7, 8))
    outline = [(x - w / 2, base)]
    for i in range(1, n):
        t = i / n
        ang = math.pi * (1 - t)
        r = g.uniform(0.78, 1.1)
        outline.append((x + math.cos(ang) * w / 2 * r, base - math.sin(ang) ** g.uniform(0.6, 0.9) * h * r * (1 + 0.2 * (t - 0.5))))
    outline.append((x + w / 2, base))
    svg.p(smooth_path([(x - w * 0.54, base + 1), (x - w * 0.2, base - h * 0.05), (x + w * 0.5, base - h * 0.04),
                       (x + w * 0.56 - light * w * 0.04, base + h * 0.1), (x - w * 0.4, base + h * 0.09)]), I["deep"])
    svg.p(path(outline), I["mid"])
    split = x - light * w * g.uniform(0.0, 0.25)
    off = [(px, py) for px, py in outline if (px - split) * light < 0]
    if len(off) >= 2:
        svg.p(path(off + [(split - light * w * 0.04, base), (split + light * w * 0.06, off[0][1] if light > 0 else off[-1][1])]),
              I["shade"])
    top = outline[1:-1]
    hi = min(py for _, py in top)
    top_plane = [(px, py) for px, py in top if py < hi + h * g.uniform(0.35, 0.55)]
    if len(top_plane) >= 2:
        a, b = top_plane[0], top_plane[-1]
        svg.p(path(top_plane + [(b[0] - w * 0.08, b[1] + h * 0.18), (a[0] + w * 0.12 + light * w * 0.05, a[1] + h * 0.22)]), I["lit"])
    kind = g.choice(("fork", "ledge", "chip", "none", "ledge", "fork"))
    cw = min(1.6, max(0.9, w * 0.012))
    if kind == "fork":
        cx, cy0 = x + g.uniform(-0.25, 0.2) * w, hi + h * g.uniform(0.08, 0.2)
        j1 = g.uniform(-0.08, 0.08) * w
        mx, my = cx + j1, cy0 + h * g.uniform(0.2, 0.3)
        svg.p(path([(cx - cw, cy0), (cx + cw, cy0), (mx + cw * 0.6, my), (mx + g.uniform(0.06, 0.12) * w, my + h * 0.2),
                    (mx, my + cw), (mx - g.uniform(0.04, 0.1) * w, my + h * 0.25), (mx - cw * 0.6, my)]), ck)
    elif kind == "ledge":
        ly = hi + h * g.uniform(0.35, 0.55)
        x0, x1 = x - w * g.uniform(0.3, 0.42), x + w * g.uniform(0.2, 0.4)
        tilt = g.uniform(-0.08, 0.08) * w
        svg.p(path([(x0, ly), (x1, ly + tilt), (x1 - w * 0.04, ly + tilt + cw * 1.6), (x0 + w * 0.03, ly + cw * 1.8)]), ck)
        svg.p(path([(x0 + w * 0.04, ly - h * 0.08), (x1 - w * 0.06, ly + tilt - h * 0.07), (x1 - w * 0.05, ly + tilt),
                    (x0 + w * 0.03, ly)]), I["lit"])
    elif kind == "chip":
        px, py = outline[g.randint(2, n - 2)]
        svg.p(path([(px, py), (px - light * w * 0.12, py + h * 0.05), (px - light * w * 0.04, py + h * 0.22)]), I["shade"])
    if lichen and w > 30 and g.random() < 0.7:
        for _ in range(g.randint(1, 4)):
            lx = x + g.uniform(-0.38, 0.32) * w
            ly = hi + g.uniform(0.2, 0.6) * h
            r = max(1.9, w * g.uniform(0.015, 0.045))
            svg.p(blob(lx, ly, r * g.uniform(1.1, 2.0), r * 0.7, g, n=7, jitter=0.35),
                  I.get("lichen", I["lit"]) if g.random() < 0.6 else I["lit"])
    if tufts:
        lit_t, sh_t = tufts
        for j in range(g.randint(1, 4)):
            tx = x + g.uniform(-0.55, 0.55) * w
            galib.tussock(svg, tx, base + 2, max(2.5, h * g.uniform(0.25, 0.45)), lit_t, sh_t, seed * 13 + j, light=light,
                          culture="alpine")


def cotton_grass(svg, x, y, h, I, seed, n=5, spread=26, light=-1):
    """Scheuchzer's cotton grass (ref-2) after the c2 review ('tulips', 'white balls on straws'): hair-thin stems of
    different heights leaning apart, each with a SMALL wispy head (2-4 uneven lobes, a cool shade lobe under), some
    heads nodding; a low sedge tuft at the foot. I: leaf, leaf2, stem, head, head2."""
    import galib
    from poster import blob
    g = _rng(seed + 77)
    galib.tussock(svg, x, y + 2, h * 0.3, I["leaf"], I["leaf2"], seed * 3 + 1, light=light, culture="alpine")
    for i in range(n):
        x0 = x + g.uniform(-spread, spread) * 0.45
        hh = h * g.uniform(0.45, 0.9)
        bend = g.uniform(0.05, 0.22) * (1 if (i % 2 == 0) else -1)
        tx, ty = x0 + bend * hh, y - hh
        sw = max(0.8, h * 0.006)
        svg.p(f"M{x0 - sw:.1f},{y:.1f} Q{x0 + bend * hh * 0.15:.1f},{y - hh * 0.6:.1f} {tx - sw * 0.5:.1f},{ty:.1f} "
              f"L{tx + sw * 0.5:.1f},{ty:.1f} Q{x0 + bend * hh * 0.15 + sw:.1f},{y - hh * 0.6:.1f} {x0 + sw:.1f},{y:.1f} Z",
              I["stem"])
        r = h * g.uniform(0.022, 0.036)
        d = 1 if bend > 0 else -1
        nod = g.random() < 0.5
        hx, hy = (tx + d * r * 0.8, ty + r * 0.9) if nod else (tx, ty - r * 0.3)
        svg.p(blob(hx + d * r * 0.2, hy + r * 0.45, r * 1.0, r * 0.7, g, n=7, jitter=0.3), I["head2"])
        for k in range(g.randint(2, 4)):
            ox, oy = g.uniform(-0.7, 0.7) * r, g.uniform(-0.6, 0.5) * r
            svg.p(blob(hx + ox, hy + oy, r * g.uniform(0.55, 0.85), r * g.uniform(0.45, 0.7), g, n=6, jitter=0.35), I["head"])
