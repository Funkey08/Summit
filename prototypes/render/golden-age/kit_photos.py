"""kit_photos: detail kit drawn from photographs of Zermatt / the Riffelsee (Track G cycle 1, g-details-b).

Every item is several sub-shapes in 3-5 inks of one ramp (lit warm, mid, shade cool, accent) with a contact
shadow, so plants, rocks and buildings carry the same grain as the mountain (STYLE.md 6, brief rules 1-5).
Photos used (REF/matterhorn ref-1..6, Commons: Findeln and Matterhorn (Alagna), Findeln Matterhorn,
Zermatt Hinterdorfstrasse (A. Bossi), Pinus cembra Zermatt, Aletschgletscher mit Pinus cembra (Jo Simon)).

Inks are passed as dicts so a scene can hand in noon or night values:
  I = dict(lit=, mid=, shade=, deep=, acc=)   (acc optional)
`light` = -1 sun from the left (noon here), +1 from the right (the night moon).
"""
import math
import random

from poster import path, smooth_path, blob  # noqa: F401
import galib

G = galib.GRAIN_D
A = galib.ACCENT_D


def _rng(seed):
    return random.Random(seed * 7919 + 17)


# ------------------------------------------------------------------ trees
def larch(svg, x, y, h, I, seed, light=-1):
    """European larch (Larix decidua): a tall open cone of DROOPING branch sprays on a visible red-brown trunk,
    the sprays alternating and thinning to a ragged leader; summer needles soft yellow-green (lit) over a cooler
    green shade. Photos: Findeln slopes (Commons 'Findeln Matterhorn')."""
    g = _rng(seed)
    hw = h * g.uniform(0.2, 0.25)
    tw = max(A * 1.1, h * 0.028)
    svg.p(path([(x - tw, y), (x - tw * 0.3, y - h * 0.97), (x + tw * 0.3, y - h * 0.97), (x + tw, y)]), I["trunk"])
    # a sparse shade underlay: the cone the sprays hang in, narrower than the sprays, broken at the foot
    svg.p(path([(x, y - h * 0.92), (x + hw * 0.55, y - h * 0.18), (x + hw * 0.2, y - h * 0.12), (x, y - h * 0.2),
                (x - hw * 0.2, y - h * 0.12), (x - hw * 0.55, y - h * 0.18)]), I["shade"])
    n = max(6, int(h / 10))
    for i in range(n):
        t = (i + 0.6) / n                         # 0 top -> 1 bottom
        yy = y - h * (0.95 - 0.8 * t)
        side = 1 if (i + seed) % 2 else -1
        L = hw * (0.3 + 0.8 * t) * g.uniform(0.8, 1.1)
        th = max(G * 0.85, h * 0.06 * (0.6 + 0.5 * t))
        droop = th * g.uniform(0.6, 1.0)
        for sd in (side, -side):
            LL = L * (1.0 if sd == side else g.uniform(0.6, 0.85))
            yy2 = yy + (0 if sd == side else th * 0.5)
            spray = [(x, yy2 - th * 0.55), (x + sd * LL * 0.55, yy2 - th * 0.35), (x + sd * LL, yy2 + droop * 0.4),
                     (x + sd * LL * 1.04, yy2 + droop), (x + sd * LL * 0.6, yy2 + th * 0.55), (x, yy2 + th * 0.4)]
            lit = (sd == light)
            svg.p(smooth_path(spray), I["mid"] if lit else I["shade"])
            if lit and LL > G * 1.5:   # lit upper half of a sun-side spray (only where big enough to read)
                svg.p(smooth_path([(x + sd * 1, yy2 - th * 0.5), (x + sd * LL * 0.55, yy2 - th * 0.33),
                                   (x + sd * LL * 0.95, yy2 + droop * 0.35), (x + sd * LL * 0.45, yy2 + th * 0.05)]), I["lit"])
    # ragged leader
    svg.p(path([(x, y - h * 1.03), (x + hw * 0.16, y - h * 0.86), (x - hw * 0.16, y - h * 0.86)]),
          I["lit"] if light < 0 else I["mid"])


def stone_pine(svg, x, y, h, I, seed, light=-1):
    """Swiss stone pine / Arolla pine (Pinus cembra): a dense dark blue-green column of rounded foliage clouds,
    often with two or three blunt leaders and a stout trunk showing between the lower clouds (Commons
    'Pinus cembra, Zermatt'; Aletsch photo). Lit tops of every cloud toward the sun, cool undersides."""
    g = _rng(seed + 101)
    w = h * g.uniform(0.36, 0.44)
    tw = max(A * 1.4, h * 0.045)
    svg.p(path([(x - tw, y), (x - tw * 0.5, y - h * 0.8), (x + tw * 0.5, y - h * 0.8), (x + tw, y)]), I["trunk"])
    # ONE crown silhouette: a dense column with a rounded, slightly flat top, its flanks scalloped by the branch
    # clouds (unequal bumps per side), starting above a bare stretch of trunk
    c0 = 0.16 + g.uniform(0, 0.06)
    def prof(t):  # half-width, t 0 (crown foot) -> 1 (top)
        return w * 0.5 * (0.82 + 0.25 * math.sin(math.pi * min(1, t * 1.25)) ** 0.6) * (1 - max(0, t - 0.72) ** 2 * 3.2)
    left, right = [], []
    m = 9
    for i in range(m + 1):
        t = i / m
        yy = y - h * (c0 + (1 - c0) * t)
        bl = 1 + (0.16 if i % 2 else -0.06) * g.uniform(0.5, 1.3)
        br = 1 + (0.16 if (i + 1) % 2 else -0.06) * g.uniform(0.5, 1.3)
        left.append((x - prof(t) * bl, yy))
        right.append((x + prof(t) * br, yy))
    crown = smooth_path([(x - w * 0.25, y - h * c0 + 2)] + left + [(x + g.uniform(-2, 2), y - h * 1.01)] + right[::-1]
                        + [(x + w * 0.25, y - h * c0 + 2)])
    svg.p(crown, I["shade"])
    cid = svg.clip(crown)
    svg.add(f'<g clip-path="url(#{cid})">')
    # branch clouds: flat lens tiers, mid over the whole width, lit on the sun side; a dark gap under each
    for i in range(g.randint(4, 6)):
        t = (i + 0.5) / 5.2
        yy = y - h * (c0 + (1 - c0) * t)
        rx = prof(min(1, t)) * g.uniform(0.75, 1.0)
        ry = max(G * 0.9, h * 0.065)
        cx = x + light * rx * g.uniform(0.15, 0.35)
        svg.p(blob(cx, yy - ry * 0.2, rx, ry, g, n=7, jitter=0.14), I["mid"])
        svg.p(blob(cx + light * rx * 0.35, yy - ry * 0.5, rx * 0.55, ry * 0.6, g, n=6, jitter=0.18), I["lit"])
    svg.add("</g>")


# ------------------------------------------------------------------ rocks
def boulder(svg, x, y, w, h, I, seed, light=-1, sink=0.18, lichen=True, tufts=None):
    """A glacier-polished gneiss/serpentinite block seated in the turf (ref-2, ref-3 shore stones): an irregular
    rounded-angular outline, a lit top plane, a shaded side plane on the off-sun side, one crack in the deep ink,
    lichen patches (pale green / ochre accents), a dark contact shadow and grass tufts at its feet."""
    g = _rng(seed + 303)
    base = y + h * sink
    n = 7
    outline = [(x - w / 2, base)]
    for i in range(1, n):
        t = i / n
        ang = math.pi * (1 - t)
        r = g.uniform(0.82, 1.08)
        outline.append((x + math.cos(ang) * w / 2 * r, base - math.sin(ang) ** 0.75 * h * r * (1 + 0.15 * (t - 0.5))))
    outline.append((x + w / 2, base))
    # contact shadow
    svg.p(smooth_path([(x - w * 0.54, base + 1), (x - w * 0.2, base - h * 0.05), (x + w * 0.5, base - h * 0.04),
                       (x + w * 0.56 - light * w * 0.04, base + h * 0.1), (x - w * 0.4, base + h * 0.09)]), I["deep"])
    svg.p(path(outline), I["mid"])
    # off-sun side plane in shade: outline points beyond a slanted split line
    split = x - light * w * g.uniform(0.08, 0.2)
    off = [(px, py) for px, py in outline if (px - split) * light < 0]
    if len(off) >= 2:
        svg.p(path(off + [(split - light * w * 0.04, base), (split + light * w * 0.06, off[0][1] if light > 0 else off[-1][1])]),
              I["shade"])
    top = [(px, py) for px, py in outline[1:-1]]
    ty = [py for _, py in top]
    hi = min(ty)
    top_plane = [(px, py) for px, py in top if py < hi + h * 0.45]
    if len(top_plane) >= 2:
        a, b = top_plane[0], top_plane[-1]
        svg.p(path(top_plane + [(b[0] - w * 0.08, b[1] + h * 0.18), (a[0] + w * 0.12 + light * w * 0.05, a[1] + h * 0.22)]), I["lit"])
    # crack: a short zigzag wedge from the top edge into the body, tapering (never a straight stick through the stone)
    cx = x + g.uniform(-0.05, 0.25) * w
    cy0 = hi + h * 0.1
    cw = min(1.6, max(0.9, w * 0.012))
    j1, j2 = g.uniform(0.03, 0.07) * w, g.uniform(-0.06, -0.02) * w
    svg.p(path([(cx - cw, cy0), (cx + cw, cy0), (cx + j1 + cw * 0.7, cy0 + h * 0.2), (cx + j1 + j2 + cw * 0.4, cy0 + h * 0.42),
                (cx + j1 + j2, cy0 + h * 0.45), (cx + j1 - cw * 0.5, cy0 + h * 0.2)]), I["deep"])
    if lichen and w > 30:
        for _ in range(g.randint(2, 3)):
            lx = x + g.uniform(-0.35, 0.3) * w
            ly = hi + g.uniform(0.25, 0.55) * h
            r = max(A * 1.2, w * g.uniform(0.022, 0.034))
            svg.p(blob(lx, ly, r * 1.6, r * 0.7, g, n=7, jitter=0.3), I.get("lichen", I["lit"]))
    if tufts:
        lit_t, sh_t = tufts
        for j in range(g.randint(2, 3)):
            tx = x + (j - 1) * w * 0.42 + g.uniform(-w * 0.1, w * 0.1)
            galib.tussock(svg, tx, base + 2, max(G * 1.4, h * 0.38), lit_t, sh_t, seed * 13 + j, light=light,
                          culture="alpine")


def scree(svg, x0, x1, ytop, ybot, I, seed, light=-1, n=60, s0=3.0, s1=14.0, top=None):
    """Talus graded by size: small chips at the top, blocks near the foot; each stone a lit top facet over a
    shade body. `top(x)` (optional) bounds the field from above."""
    g = _rng(seed + 505)
    pts = []
    for _ in range(n):
        u = g.random() ** 0.8
        yy = ytop + (ybot - ytop) * u
        xx = g.uniform(x0, x1)
        if top and yy < top(xx) + 4:
            continue
        pts.append((yy, xx, u))
    pts.sort()
    for yy, xx, u in pts:
        s = max(G * 0.8, s0 + (s1 - s0) * u) * g.uniform(0.7, 1.2)
        hgt = s * g.uniform(0.45, 0.7)
        body = [(xx - s / 2, yy), (xx - s * 0.38, yy - hgt * 0.8), (xx + s * 0.1, yy - hgt), (xx + s * 0.48, yy - hgt * 0.55),
                (xx + s / 2, yy)]
        svg.p(path(body), I["shade"])
        svg.p(path([(xx - s * 0.38, yy - hgt * 0.8), (xx + s * 0.1, yy - hgt), (xx + s * 0.48 * (1 if light > 0 else 0.3), yy - hgt * 0.5),
                    (xx - s * 0.1, yy - hgt * 0.35)]), I["lit"])


# ------------------------------------------------------------------ ground
def turf_texture(svg, x0, x1, y0, y1, ink, seed, slope=0.0, n=40, ln=(30, 90), th=(3.2, 5.5), grow=1.0):
    """Lithographic crayon texture for a turf band: long thin lens strokes laid ALONG the slope (`slope` = dy/dx),
    longer and thicker toward the viewer (`grow`), in one second ink. Designed shapes, never noise."""
    g = _rng(seed + 707)
    for _ in range(n):
        u = g.random()
        yy = y0 + (y1 - y0) * u
        k = 1 + (grow - 1) * u
        L = g.uniform(*ln) * k
        t = g.uniform(*th) * k
        xx = g.uniform(x0 - L * 0.5, x1)
        dy = slope * L
        svg.p(smooth_path([(xx, yy), (xx + L * 0.5, yy + dy * 0.5 - t * 0.5), (xx + L, yy + dy),
                           (xx + L * 0.5, yy + dy * 0.5 + t * 0.5)]), ink)


def flower_drift(svg, cx, cy, w, h, colours, seed, n=18, size=3.2, light=-1):
    """A drift of alpine flowers (gentian blue, Geum yellow, alpine-rose pink): many tiny 4-point marks thinning
    from the drift's core, sized >= the accent grain."""
    g = _rng(seed + 909)
    main = colours[seed % len(colours)]
    for i in range(n):
        r = g.random() ** 0.7
        a = g.uniform(0, 2 * math.pi)
        x = cx + math.cos(a) * r * w / 2
        y = cy + math.sin(a) * r * h / 2
        s = max(A, size * g.uniform(0.8, 1.25) * (1 + 0.3 * (y - cy) / max(h, 1)))
        c = main if g.random() < 0.75 else colours[g.randrange(len(colours))]
        svg.p(path([(x - s * 0.6, y), (x, y - s * 0.75), (x + s * 0.6, y), (x, y + s * 0.45)]), c)


def cotton_grass(svg, x, y, h, I, seed, n=5, spread=26, light=-1):
    """Scheuchzer's cotton grass (ref-2): a sedge tuft with thin stems carrying ONE drooping, fluffy white head
    each (a tear-drop of 3 lobes with a cool shade lobe underneath), never a lollipop."""
    g = _rng(seed + 1111)
    galib.tussock(svg, x, y + 2, h * 0.32, I["leaf"], I["leaf2"], seed * 3 + 1, light=light, culture="alpine")
    for i in range(n):
        x0 = x + g.uniform(-spread, spread) * 0.5
        hh = h * g.uniform(0.6, 1.0)
        bend = g.uniform(0.08, 0.2) * (1 if g.random() < 0.6 else -1)
        tx, ty = x0 + bend * hh, y - hh
        sw = max(A * 0.55, 1.4)
        svg.p(f"M{x0 - sw:.1f},{y:.1f} Q{x0 + bend * hh * 0.2:.1f},{y - hh * 0.6:.1f} {tx - sw * 0.6:.1f},{ty:.1f} "
              f"L{tx + sw * 0.6:.1f},{ty:.1f} Q{x0 + bend * hh * 0.2 + sw * 1.6:.1f},{y - hh * 0.6:.1f} {x0 + sw:.1f},{y:.1f} Z",
              I["stem"])
        r = h * g.uniform(0.042, 0.055)
        d = 1 if bend > 0 else -1
        # a drooping cotton tuft: a long soft wisp hanging off the stem tip (shade wisp behind, white wisp front)
        hx, hy = tx + d * r * 0.4, ty + r * 0.4
        svg.p(smooth_path([(tx - d * r * 0.6, ty - r * 0.5), (tx + d * r * 1.2, ty - r * 1.0), (hx + d * r * 1.9, hy + r * 0.6),
                           (hx + d * r * 1.3, hy + r * 2.6), (hx + d * r * 0.1, hy + r * 1.8), (tx - d * r * 0.9, ty + r * 0.6)]), I["head2"])
        # c2 (2x crops: one smooth tear-drop read as a white spoon): the tuft is a cluster of small fluffy lobes of
        # uneven size hanging off the tip, the lowest one wispy
        for (ox, oy, rr) in [(-0.2, -0.3, 0.95), (0.8, -0.4, 0.8), (1.2, 0.6, 0.75), (0.35, 0.75, 0.85), (1.0, 1.6, 0.55)]:
            svg.p(blob(tx + d * r * ox, ty + r * oy, r * rr, r * rr * 0.85, g, n=7, jitter=0.25), I["head"])


def path_strip(svg, pts, w0, w1, ink, edge=None):
    """A walkers' path: a ribbon along `pts` (far -> near) widening from w0 to w1, with an optional darker worn
    edge on its lower side."""
    n = len(pts)
    left, right = [], []
    for i, (px, py) in enumerate(pts):
        t = i / max(1, n - 1)
        w = w0 + (w1 - w0) * t
        qx, qy = pts[min(n - 1, i + 1)] if i < n - 1 else pts[i]
        rx, ry = pts[max(0, i - 1)] if i == n - 1 else (px, py)
        dx, dy = qx - rx, qy - ry
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        left.append((px + nx * w / 2, py + ny * w / 2))
        right.append((px - nx * w / 2, py - ny * w / 2))
    if edge:
        svg.p(smooth_path([(x, y + 2.5) for x, y in left] + [(x, y + 2.5) for x, y in right[::-1]]), edge)
    svg.p(smooth_path(left + right[::-1]), ink)


def dry_wall(svg, pts, h, I, seed, light=-1):
    """A dry-stone wall (Valais field walls): two courses of rounded stones along `pts`, each stone a shade body
    with a lit top, the wall's foot in the deep ink."""
    g = _rng(seed + 1313)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        x = 0.0
        while x < L:
            s = g.uniform(0.9, 1.5) * h * 0.9
            t0, t1 = x / L, min(1, (x + s) / L)
            px0, py0 = ax + (bx - ax) * t0, ay + (by - ay) * t0
            px1, py1 = ax + (bx - ax) * t1, ay + (by - ay) * t1
            for row in (0, 1):
                off = row * h * 0.5
                sh = (s * 0.3) if row else 0
                q0 = (px0 + sh, py0 - off)
                q1 = (px1 + sh, py1 - off)
                hh = h * 0.5 * g.uniform(0.85, 1.1)
                stone = [(q0[0], q0[1]), (q0[0] + 1, q0[1] - hh * 0.8), ((q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2 - hh),
                         (q1[0] - 1, q1[1] - hh * 0.75), (q1[0], q1[1])]
                svg.p(smooth_path(stone), I["shade"])
                svg.p(smooth_path([stone[1], stone[2], stone[3], ((q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2 - hh * 0.55)]), I["lit"])
            x += s + 1.2
        svg.p(path([(ax, ay + 1), (bx, by + 1), (bx, by + 3.5), (ax, ay + 3.5)]), I["deep"])


def cairn(svg, x, y, h, I, seed, light=-1):
    """A shore cairn (ref-2's path): 4-6 flat stones stacked, getting smaller, each lit on top."""
    g = _rng(seed + 1515)
    yy = y
    w = h * 0.55
    while w > G * 0.9 and yy > y - h:
        th = max(G * 0.8, w * g.uniform(0.32, 0.45))
        cx = x + g.uniform(-0.08, 0.08) * h
        st = [(cx - w / 2, yy), (cx - w * 0.45, yy - th * 0.8), (cx + w * 0.1, yy - th), (cx + w * 0.5, yy - th * 0.6), (cx + w / 2, yy)]
        svg.p(smooth_path(st), I["shade"])
        svg.p(smooth_path([st[1], st[2], st[3], (cx, yy - th * 0.55)]), I["lit"])
        yy -= th * 0.88
        w *= g.uniform(0.7, 0.82)


# ------------------------------------------------------------------ buildings (three-quarter view)
def _win(svg, x, y, w, h, frame, glass, lights=None, lit=False, lit_ink=None):
    svg.rect(x - 1.2, y - 1.2, w + 2.4, h + 2.4, frame)
    if lit and lit_ink and lights is not None:
        lights.append((x, y, w, h))
    else:
        svg.rect(x, y, w, h, glass)


def chalet(svg, x, y, w, I, seed, light=-1, depth=None, storeys=2, night=False, lights=None, side=1):
    """A Zermatt chalet in three-quarter view (Commons 'Findeln and Matterhorn', Hinterdorfstrasse): white
    masonry base storey, sun-blackened larch-log storeys above (log courses as darker bands), a shallow gable of
    grey gneiss slabs with deep eaves, the slab rows showing, a dark eaves shadow on both walls, small windows
    in white frames, a balcony on the gable. `side` = +1 shows the right side wall, -1 the left.
    Returns the list of window rects to light at night (drawn by the caller inside a motion mark)."""
    g = _rng(seed + 2121)
    lights = [] if lights is None else lights
    d = (depth if depth is not None else w * g.uniform(0.8, 1.1)) * 0.62
    dy = d * 0.22
    hb = w * g.uniform(0.32, 0.4)                                  # masonry base
    ht = w * g.uniform(0.34, 0.42) * storeys                        # timber
    H = hb + ht
    p = g.uniform(0.28, 0.36)                                      # roof pitch (low Valais gables)
    e = w * 0.14                                                    # eave overhang
    fx0 = x if side > 0 else x + d                                  # gable front left corner
    sx = side
    # walls: gable front (lit when the sun is on the opposite side of the side wall)
    front_lit = (light == -sx)
    fw, fwsh = (I["wall"], I["wall2"]) if front_lit else (I["wall2"], I["wall"])
    tw, twsh = (I["wood"], I["wood2"]) if front_lit else (I["wood2"], I["wood"])
    gx0, gx1 = (fx0, fx0 + w) if sx > 0 else (fx0 - w, fx0)
    if sx < 0:
        gx0, gx1 = x + d - w + w, x + d + w  # unused branch guard
    gx0, gx1 = (x, x + w) if sx > 0 else (x + d, x + d + w)
    apex = ((gx0 + gx1) / 2, y - H - w * p)
    # side wall corner offsets
    if sx > 0:
        s0, s1 = (gx1, y), (gx1 + d, y - dy)
    else:
        s0, s1 = (gx0, y), (gx0 - d, y - dy)
    # contact shadow on the ground behind/under the off-sun side
    svg.p(smooth_path([(gx0 - 4, y + 2), (gx1 + 4, y + 2), (s1[0] + sx * 8, s1[1] + 5), (s1[0] + sx * 2, s1[1] + 1)]), I["ground_sh"])
    # side wall: base + timber
    svg.p(path([s0, s1, (s1[0], s1[1] - hb), (s0[0], s0[1] - hb)]), fwsh)
    svg.p(path([(s0[0], s0[1] - hb), (s1[0], s1[1] - hb), (s1[0], s1[1] - H), (s0[0], s0[1] - H)]), twsh)
    # log courses on the side wall
    for k in range(1, int(ht / 7)):
        yy = hb + k * 7
        svg.p(path([(s0[0], s0[1] - yy), (s1[0], s1[1] - yy), (s1[0], s1[1] - yy + 2.4), (s0[0], s0[1] - yy + 2.4)]), I["wood3"])
    # gable front
    svg.p(path([(gx0, y), (gx1, y), (gx1, y - hb), (gx0, y - hb)]), fw)
    svg.p(path([(gx0, y - hb), (gx1, y - hb), (gx1, y - H), apex, (gx0, y - H)]), tw)
    for k in range(1, int((ht + w * p) / 9)):
        yy = y - hb - k * 9
        if yy < apex[1] + 3:
            break
        # course spans the gable width at that height
        if yy < y - H:
            f = (yy - apex[1]) / (y - H - apex[1])
            half = (gx1 - gx0) / 2 * f
            ax, bx = apex[0] - half, apex[0] + half
        else:
            ax, bx = gx0, gx1
        svg.rect(ax, yy, bx - ax, 2.4, I["wood3"])
    # windows: base storey one small, timber storeys two each; side wall two
    lit_ink = I.get("lamp")
    wy = y - hb * 0.62
    _win(svg, gx0 + w * 0.2, wy, w * 0.14, w * 0.12, I["frame"], I["glass"], lights, night and g.random() < 0.6, lit_ink)
    for st in range(storeys):
        yy = y - hb - (st + 0.72) * ht / storeys
        for j in (0.18, 0.62):
            _win(svg, gx0 + w * j, yy, w * 0.17, w * 0.15, I["frame"], I["glass"], lights, night and g.random() < 0.7, lit_ink)
    # balcony on the gable at the upper storey floor
    by = y - hb - ht / storeys * (storeys - 1) - 1 if storeys > 1 else y - hb - 2
    svg.rect(gx0 - 2, by - 5, w + 4, 5, I["balcony"])
    svg.rect(gx0 - 2, by, w + 4, 2.6, I["wood3"])
    for j in (0.5,):
        tt = j
        qx = s0[0] + (s1[0] - s0[0]) * tt
        qy = s0[1] + (s1[1] - s0[1]) * tt - hb - ht * 0.55
        sw = d * 0.24
        svg.p(path([(qx - sw / 2, qy), (qx + sw / 2, qy - dy * 0.24), (qx + sw / 2, qy - dy * 0.24 + w * 0.14), (qx - sw / 2, qy + w * 0.14)]),
              I["frame"])
        if night and g.random() < 0.75:
            lights.append(("poly", [(qx - sw / 2 + 1.2, qy + 1.2), (qx + sw / 2 - 1.2, qy - dy * 0.24 + 1.2),
                                    (qx + sw / 2 - 1.2, qy - dy * 0.24 + w * 0.14 - 1.2), (qx - sw / 2 + 1.2, qy + w * 0.14 - 1.2)]))
        else:
            svg.p(path([(qx - sw / 2 + 1.2, qy + 1.2), (qx + sw / 2 - 1.2, qy - dy * 0.24 + 1.2),
                        (qx + sw / 2 - 1.2, qy - dy * 0.24 + w * 0.14 - 1.2), (qx - sw / 2 + 1.2, qy + w * 0.14 - 1.2)]), I["glass"])
    # eaves shadow under the roof on the gable (a band following both rafters) and along the side wall top
    sh = w * 0.09
    svg.p(path([(gx0, y - H), apex, (gx1, y - H), (gx1, y - H + sh), (apex[0], apex[1] + sh * 1.2), (gx0, y - H + sh)]), I["eave_sh"])
    svg.p(path([(s0[0], s0[1] - H), (s1[0], s1[1] - H), (s1[0], s1[1] - H + sh), (s0[0], s0[1] - H + sh)]), I["eave_sh"])
    # roof: the visible slope plane (toward the side wall) + the front rafter edge (slab thickness)
    ex = gx1 + e if sx > 0 else gx0 - e
    ey = y - H + e * p * 0.9
    back = (sx * (d + e * 0.6), -dy - e * 0.1)
    ap_f = (apex[0], apex[1] - 2)
    plane = [ap_f, (ex, ey), (ex + back[0], ey + back[1]), (ap_f[0] + back[0], ap_f[1] + back[1])]
    roof_lit = (light == sx) or True  # roof planes tilt to the sky: the lit slab grey either way, shaded when off-sun
    svg.p(path(plane), I["roof"] if light == sx else I["roof2"])
    # slab rows: staggered darker courses across the plane
    rc = svg.clip(path(plane))
    svg.add(f'<g clip-path="url(#{rc})">')
    rows = 4
    for r_ in range(1, rows):
        t = r_ / rows
        a = (ap_f[0] + (ex - ap_f[0]) * t, ap_f[1] + (ey - ap_f[1]) * t)
        b = (a[0] + back[0], a[1] + back[1])
        svg.p(path([a, b, (b[0], b[1] + 2.6), (a[0], a[1] + 2.6)]), I["roof3"])
        # a few slab joints along the course
        for q in range(1, 4 if w >= 30 else 1):
            u = (q + g.uniform(-0.2, 0.2) + (0.5 if r_ % 2 else 0)) / 4
            jx, jy = a[0] + back[0] * u, a[1] + back[1] * u
            nx, ny = (ex - ap_f[0]) / rows, (ey - ap_f[1]) / rows
            svg.p(path([(jx, jy), (jx + 2.4, jy), (jx + 2.4 - nx, jy - ny), (jx - nx, jy - ny)]), I["roof3"])
    svg.add("</g>")
    # front rafter edges (the slab roof's thickness, overhanging both sides of the gable)
    ox = gx0 - e if sx > 0 else gx1 + e
    oy = y - H + e * p * 0.9
    th = 3.6
    svg.p(path([(ox, oy), ap_f, (ex, ey), (ex, ey + th), (ap_f[0], ap_f[1] + th), (ox, oy + th)]), I["roof_edge"])
    svg.p(path([(ox, oy - 2.2), ap_f, (ap_f[0], ap_f[1] + 1.2), (ox, oy)]), I["roof"])
    # chimney on the ridge
    cxp = ap_f[0] + back[0] * 0.55
    cyp = ap_f[1] + back[1] * 0.55
    svg.p(path([(cxp - 3, cyp + 2), (cxp - 3, cyp - 9), (cxp + 3, cyp - 9), (cxp + 3, cyp + 2)]), I["wall2"])
    svg.p(path([(cxp - 4.4, cyp - 9), (cxp + 4.4, cyp - 9), (cxp + 4.4, cyp - 11.6), (cxp - 4.4, cyp - 11.6)]), I["roof3"])
    return lights, (cxp, cyp - 12)


def stadel(svg, x, y, w, I, seed, light=-1, side=1):
    """A Walliser Stadel / granary (Zermatt Hinterdorf): a small larch-log box on wooden posts each capped by a
    round flat stone slab (the 'mushrooms' that keep mice out), on a low stone footing, under a grey slab gable.
    Three-quarter view; the gap under the box in deep shadow."""
    g = _rng(seed + 3131)
    d = w * 0.62
    dy = d * 0.22
    foot = w * 0.16
    post = w * 0.2
    box = w * 0.62
    sx = side
    gx0, gx1 = (x, x + w) if sx > 0 else (x + d, x + d + w)
    s0x = gx1 if sx > 0 else gx0
    # ground shadow
    svg.p(smooth_path([(gx0 - 3, y + 2), (gx1 + 3, y + 2), (s0x + sx * (d + 6), y - dy + 4), (s0x + sx * d, y - dy)]), I["ground_sh"])
    # stone footing (front + side)
    svg.p(path([(gx0, y), (gx1, y), (gx1, y - foot), (gx0, y - foot)]), I["stone"])
    svg.p(path([(s0x, y), (s0x + sx * d, y - dy), (s0x + sx * d, y - dy - foot), (s0x, y - foot)]), I["stone2"])
    # dark gap with posts + mushroom slabs
    yb = y - foot
    svg.p(path([(gx0 + 2, yb), (gx1 - 2, yb), (s0x + sx * d - 2 * sx, yb - dy), (s0x + sx * d - 2 * sx, yb - dy - post),
                (gx1 - 2, yb - post), (gx0 + 2, yb - post)]), I["deep"])
    for px in (gx0 + w * 0.12, gx1 - w * 0.12, s0x + sx * d * 0.85):
        py = yb - (dy * 0.85 if abs(px - (s0x + sx * d * 0.85)) < 0.1 else 0)
        svg.rect(px - 2.4, py - post, 4.8, post, I["wood2"])
        svg.p(smooth_path([(px - w * 0.12, py - post), (px - w * 0.08, py - post - 3.6), (px + w * 0.08, py - post - 3.6),
                           (px + w * 0.12, py - post)]), I["stone"])
        svg.rect(px - w * 0.12, py - post, w * 0.24, 2.4, I["stone2"])
    yb2 = yb - post - 3.6
    # log box
    front_lit = (light == -sx)
    tw, twsh = (I["wood"], I["wood2"]) if front_lit else (I["wood2"], I["wood"])
    p = 0.34
    apex = ((gx0 + gx1) / 2, yb2 - box - w * p)
    svg.p(path([(s0x, yb2), (s0x + sx * d, yb2 - dy), (s0x + sx * d, yb2 - dy - box), (s0x, yb2 - box)]), twsh)
    svg.p(path([(gx0, yb2), (gx1, yb2), (gx1, yb2 - box), apex, (gx0, yb2 - box)]), tw)
    for k in range(1, int(box / 6.5) + 3):
        yy = yb2 - k * 6.5
        if yy < apex[1] + 4:
            break
        if yy < yb2 - box:
            f = (yy - apex[1]) / (yb2 - box - apex[1])
            half = w / 2 * f
            ax, bx = apex[0] - half, apex[0] + half
        else:
            ax, bx = gx0, gx1
        svg.rect(ax, yy, bx - ax, 2.4, I["wood3"])
        svg.p(path([(s0x, yy + (0 if True else 0)), (s0x + sx * d, yy - dy), (s0x + sx * d, yy - dy + 2.4), (s0x, yy + 2.4)]), I["wood3"])
    # small door on the gable
    svg.rect(apex[0] - w * 0.09, yb2 - box * 0.7, w * 0.18, box * 0.62, I["wood3"])
    e = w * 0.12
    sh = w * 0.08
    svg.p(path([(gx0, yb2 - box), apex, (gx1, yb2 - box), (gx1, yb2 - box + sh), (apex[0], apex[1] + sh), (gx0, yb2 - box + sh)]), I["eave_sh"])
    ex = gx1 + e if sx > 0 else gx0 - e
    ey = yb2 - box + e * p
    back = (sx * (d + e * 0.5), -dy)
    ap = (apex[0], apex[1] - 2)
    plane = [ap, (ex, ey), (ex + back[0], ey + back[1]), (ap[0] + back[0], ap[1] + back[1])]
    svg.p(path(plane), I["roof"] if light == sx else I["roof2"])
    for t in (0.36, 0.7):
        a = (ap[0] + (ex - ap[0]) * t, ap[1] + (ey - ap[1]) * t)
        svg.p(path([a, (a[0] + back[0], a[1] + back[1]), (a[0] + back[0], a[1] + back[1] + 2.5), (a[0], a[1] + 2.5)]), I["roof3"])
    ox = gx0 - e if sx > 0 else gx1 + e
    svg.p(path([(ox, ey), ap, (ex, ey), (ex, ey + 3.4), (ap[0], ap[1] + 3.4), (ox, ey + 3.4)]), I["roof_edge"])


def chapel(svg, x, y, w, I, seed, light=-1, night=False, lights=None, side=1, spire=True):
    """A Valais hamlet chapel after Findeln's St. Jakob (Commons 'Findeln and Matterhorn'): a white-washed nave
    in three-quarter view with an arched door in an ochre stone frame and a round-arched window, a grey slab
    gable, and a tower at the back with louvred belfry openings and a slender dark spire (as Zermatt's
    St. Mauritius). Returns (lights)."""
    lights = [] if lights is None else lights
    d = w * 1.25 * 0.62
    dy = d * 0.22
    H = w * 0.78
    p = 0.5
    sx = side
    gx0, gx1 = (x, x + w) if sx > 0 else (x + d, x + d + w)
    s0x = gx1 if sx > 0 else gx0
    front_lit = (light == -sx)
    fw, fwsh = (I["wall"], I["wall2"]) if front_lit else (I["wall2"], I["wall"])
    svg.p(smooth_path([(gx0 - 4, y + 2), (gx1 + 4, y + 2), (s0x + sx * (d + 10), y - dy + 5), (s0x + sx * d, y - dy)]), I["ground_sh"])
    # tower behind the nave's far end (drawn first)
    tx = s0x + sx * d * 0.72
    ty = y - dy * 0.72
    tw_ = w * 0.42
    th_ = H + w * 0.95
    t0, t1 = (tx - tw_ * 0.5, tx + tw_ * 0.5)
    svg.p(path([(t0, ty), (tx + tw_ * 0.1 * sx, ty), (tx + tw_ * 0.1 * sx, ty - th_), (t0, ty - th_)]) if sx > 0 else
          path([(tx, ty), (t1, ty), (t1, ty - th_), (tx, ty - th_)]), fw)
    svg.p(path([(tx + tw_ * 0.1 * sx, ty), (t1 + tw_ * 0.15, ty - tw_ * 0.08), (t1 + tw_ * 0.15, ty - th_ - tw_ * 0.08),
                (tx + tw_ * 0.1 * sx, ty - th_)]) if sx > 0 else path([(t0 - tw_ * 0.15, ty - tw_ * 0.08), (tx, ty), (tx, ty - th_), (t0 - tw_ * 0.15, ty - th_ - tw_ * 0.08)]), fwsh)
    # belfry openings
    by = ty - th_ + w * 0.12
    svg.p(f"M{t0 + tw_ * 0.18:.1f},{by + w * 0.2:.1f} L{t0 + tw_ * 0.18:.1f},{by + w * 0.06:.1f} "
          f"Q{t0 + tw_ * 0.3:.1f},{by - w * 0.02:.1f} {t0 + tw_ * 0.42:.1f},{by + w * 0.06:.1f} L{t0 + tw_ * 0.42:.1f},{by + w * 0.2:.1f} Z", I["glass"])
    svg.rect(t0 - 1, ty - th_ - 1, (t1 + tw_ * 0.15) - t0 + 2, 3.2, I["eave_sh"])
    # spire: lit half + shade half
    top = (tx + tw_ * 0.05, ty - th_ - w * (1.0 if spire else 0.35))
    svg.p(path([(t0 - 2, ty - th_), top, (tx + tw_ * 0.1, ty - th_)]), I["roof"] if light < 0 else I["roof2"])
    svg.p(path([(tx + tw_ * 0.1, ty - th_), top, (t1 + tw_ * 0.17 + 2, ty - th_ - tw_ * 0.08)]), I["roof2"] if light < 0 else I["roof"])
    svg.rect(top[0] - 1.2, top[1] - 8, 2.4, 8, I["roof_edge"])
    svg.rect(top[0] - 3.6, top[1] - 6, 7.2, 2.4, I["roof_edge"])
    # nave side + front
    apex = ((gx0 + gx1) / 2, y - H - w * p * 0.5)
    svg.p(path([(s0x, y), (s0x + sx * d, y - dy), (s0x + sx * d, y - dy - H), (s0x, y - H)]), fwsh)
    svg.p(path([(gx0, y), (gx1, y), (gx1, y - H), apex, (gx0, y - H)]), fw)
    # side window (round-arched) and front: arched door in an ochre frame, round window above
    qx = s0x + sx * d * 0.5
    qy = y - dy * 0.5 - H * 0.72
    svg.p(f"M{qx - w * 0.07:.1f},{qy + w * 0.24:.1f} L{qx - w * 0.07:.1f},{qy + w * 0.06:.1f} Q{qx:.1f},{qy - w * 0.04:.1f} "
          f"{qx + w * 0.07:.1f},{qy + w * 0.04:.1f} L{qx + w * 0.07:.1f},{qy + w * 0.22:.1f} Z", I["glass"])
    dx_, dw, dh = apex[0], w * 0.32, H * 0.6
    svg.p(f"M{dx_ - dw / 2 - 2.4:.1f},{y:.1f} L{dx_ - dw / 2 - 2.4:.1f},{y - dh:.1f} Q{dx_:.1f},{y - dh - dw * 0.75:.1f} "
          f"{dx_ + dw / 2 + 2.4:.1f},{y - dh:.1f} L{dx_ + dw / 2 + 2.4:.1f},{y:.1f} Z", I["ochre"])
    door = (f"M{dx_ - dw / 2:.1f},{y:.1f} L{dx_ - dw / 2:.1f},{y - dh:.1f} Q{dx_:.1f},{y - dh - dw * 0.6:.1f} "
            f"{dx_ + dw / 2:.1f},{y - dh:.1f} L{dx_ + dw / 2:.1f},{y:.1f} Z")
    svg.p(door, I["door"])
    if night:
        lights.append(("door", door))
    svg.circle(dx_, y - H * 0.98, w * 0.07, I["glass"])
    # eaves shadow + roof plane + front edge
    sh = w * 0.08
    svg.p(path([(gx0, y - H), apex, (gx1, y - H), (gx1, y - H + sh), (apex[0], apex[1] + sh), (gx0, y - H + sh)]), I["eave_sh"])
    svg.p(path([(s0x, y - H), (s0x + sx * d, y - dy - H), (s0x + sx * d, y - dy - H + sh), (s0x, y - H + sh)]), I["eave_sh"])
    e = w * 0.1
    ex = gx1 + e if sx > 0 else gx0 - e
    ey = y - H + e * p * 0.5
    back = (sx * (d + e * 0.4), -dy)
    ap = (apex[0], apex[1] - 2)
    plane = [ap, (ex, ey), (ex + back[0], ey + back[1]), (ap[0] + back[0], ap[1] + back[1])]
    svg.p(path(plane), I["roof"] if light == sx else I["roof2"])
    for t in (0.33, 0.66):
        a = (ap[0] + (ex - ap[0]) * t, ap[1] + (ey - ap[1]) * t)
        svg.p(path([a, (a[0] + back[0], a[1] + back[1]), (a[0] + back[0], a[1] + back[1] + 2.5), (a[0], a[1] + 2.5)]), I["roof3"])
    ox = gx0 - e if sx > 0 else gx1 + e
    svg.p(path([(ox, ey), ap, (ex, ey), (ex, ey + 3.4), (ap[0], ap[1] + 3.4), (ox, ey + 3.4)]), I["roof_edge"])
    # small ridge belfry (Findeln) on the gable front
    svg.rect(apex[0] - 3, ap[1] - 10, 6, 9, fw)
    svg.p(path([(apex[0] - 4.6, ap[1] - 10), (apex[0], ap[1] - 17), (apex[0] + 4.6, ap[1] - 10)]), I["roof2"])
    return lights


def valais_sheep(svg, x, y, L, I, seed, facing=1, light=-1):
    """A Valais Blacknose sheep (culture notes: Zermatt's breed): a shaggy cream fleece of overlapping lobes (lit
    lobes toward the sun over a cool shade fleece), black face, black ears and black knees/feet, a contact shadow.
    `L` = body length in design units."""
    g = _rng(seed + 4141)
    h = L * 0.55
    svg.p(smooth_path([(x - L * 0.55, y + 1), (x, y - h * 0.08), (x + L * 0.55, y + 1), (x, y + h * 0.16)]), I["ground_sh"])
    # legs (black, >= accent width)
    lw = max(A, L * 0.09)
    for fx in (-0.3, 0.28):
        lx = x + fx * L
        svg.rect(lx - lw / 2, y - h * 0.42, lw, h * 0.42, I["face"])
    # fleece: shade body, then lit lobes on the sun side
    body = blob(x, y - h * 0.62, L * 0.5, h * 0.36, g, n=9, jitter=0.12)
    svg.p(body, I["fleece2"])
    cid = svg.clip(body)
    svg.add(f'<g clip-path="url(#{cid})">')
    for k in range(3):
        bx = x + light * L * (0.12 + 0.12 * k) * g.uniform(0.6, 1.1) - light * L * 0.12
        svg.p(blob(bx, y - h * (0.78 - 0.04 * k), L * 0.22, h * 0.22, g, n=7, jitter=0.2), I["fleece"])
    svg.add("</g>")
    # head: black, held low (grazing) or up by seed
    hx = x + facing * L * 0.52
    hy = y - h * (0.55 if g.random() < 0.5 else 0.3)
    svg.p(path([(hx - facing * L * 0.06, hy - h * 0.2), (hx + facing * L * 0.2, hy + h * 0.02), (hx + facing * L * 0.16, hy + h * 0.16),
                (hx - facing * L * 0.08, hy + h * 0.12)]), I["face"])
    svg.p(path([(hx - facing * L * 0.02, hy - h * 0.16), (hx - facing * L * 0.14, hy - h * 0.02), (hx - facing * L * 0.04, hy - h * 0.04)]),
          I["face"])  # ear
    svg.p(blob(hx - facing * L * 0.04, hy - h * 0.2, L * 0.08, h * 0.08, g, n=6, jitter=0.2), I["fleece"])  # fleece topknot


def draw_lights(svg, lights, ink):
    """Paint the window list a building returned, as flat warm dashes (call inside a galib.mark 'lights')."""
    for L in lights:
        if L[0] == "poly":
            svg.p(path(L[1]), ink)
        elif L[0] == "door":
            svg.p(L[1], ink)
        else:
            x, y, w, h = L
            svg.rect(x, y, w, h, ink)
