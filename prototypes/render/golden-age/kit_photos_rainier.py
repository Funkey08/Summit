"""kit_photos_rainier: Rainier / Reflection Lakes detail kit, drawn from photographs (Track G cycle 3, g-details-b-rainier).

Imports kit_photos (approach b's shared kit, never edited here). Every item is several sub-shapes in 3-5 inks of
one ramp (lit, mid, shade, deep, accent) with a contact shadow, varied per seed (no stamps).
Photos: REF/rainier ref-1 (Reflection Lake, Sept: dense wall of narrow fir spires on a thin meadow strip, grassy
spits and stones on the near shore, young firs), ref-2 (snags, mirror), ref-3 (huckleberry bank), ref-4 (June snow),
plus the species habits in notes.md (subalpine fir: narrow spire, crown 2-4 m on 15-25 m; mountain hemlock:
drooping branch tiers and a nodding leader; broadleaf lupine, magenta paintbrush, avalanche lily; hoary marmot,
black-tailed deer).
Inks: dicts; `light` = +1 sun from the right (this scene), -1 from the left.
"""
import math
import random

import kit_photos as kp  # noqa: F401  (approach b's shared kit: turf_texture, path_strip ...)
import galib
from poster import path, smooth_path, blob

G = galib.GRAIN_D
A = galib.ACCENT_D


def _rng(seed):
    return random.Random(seed * 6151 + 29)


def night_ink(hexc, k=0.74, to="#0c1036"):
    """A designed moonlit version of a day ink: pulled toward the night blue; lit inks use a smaller k."""
    return galib.mix(hexc, to, k)


def night_set(I, k=0.74, lit_k=0.58):
    return {key: night_ink(v, lit_k if key.startswith("lit") else k) for key, v in I.items()}


# ------------------------------------------------------------------ conifers
def _tiers(g, x, y, h, hw, n, droop, side, wpow=0.85):
    """Points down one side of a conifer: for each branch tier a notch near the stem and a drooping tip."""
    pts = []
    for i in range(1, n + 1):
        t = i / n
        yt = y - h + h * 0.96 * t
        w = hw * (0.18 + 0.82 * t ** wpow) * g.uniform(0.78, 1.18)
        st = h * 0.96 / n
        pts.append((x + side * w * g.uniform(0.38, 0.55), yt - st * g.uniform(0.55, 0.8)))
        pts.append((x + side * w, yt + droop * st * g.uniform(0.2, 0.5)))
    return pts


def subalpine_fir(svg, x, y, h, I, seed, light=1, lean=0.0):
    """Abies lasiocarpa: a very narrow spire of short drooping branch tiers, ragged, with a sharp leader (ref-1).
    Whole silhouette in shade, the sun-side half in mid, the upper face of sun-side tiers lit."""
    g = _rng(seed)
    hw = h * g.uniform(0.085, 0.13)
    n = max(4, min(16, int(h / g.uniform(7.5, 10.5))))
    tx = x + lean * h
    R = _tiers(g, x, y, h, hw, n, 1.0, 1)
    L = _tiers(g, x, y, h, hw, n, 1.0, -1)
    top = (tx + g.uniform(-1, 1), y - h * g.uniform(1.0, 1.05))
    foot = [(x + hw * 0.5, y + 1), (x - hw * 0.5, y + 1)]
    svg.p(path([top] + R + foot + L[::-1]), I["shade"])
    sideL = R if light > 0 else L
    mid = [(x + light * hw * 0.05, y - h * 0.97)] + sideL + [(x + light * hw * 0.45, y + 1), (x - light * hw * 0.08, y + 1)]
    svg.p(path(mid), I["mid"])
    # lit: the upper face of every second sun-side tier (alternate, not all) + the leader's sun side
    for i in range(0, len(sideL) - 2, 2):
        if g.random() < 0.65:
            (nx, ny), (px_, py_) = sideL[i], sideL[i + 1]
            svg.p(path([(x + light * 0.6, ny - 0.5), (nx, ny), (px_, py_), (x + (px_ - x) * 0.45, py_ - (py_ - ny) * 0.15)]),
                  I["lit"])
    svg.p(path([top, (x + light * hw * 0.25, y - h * 0.84), (x + light * 0.4, y - h * 0.82)]), I["lit"])
    if h >= 110:
        _sprays(svg, x, y, h, R if light > 0 else L, L if light > 0 else R, I, g, light)
    return top


def _sprays(svg, x, y, h, lit_side, shade_side, I, g, light):
    """Near trees (c3, 2x crops: big flat lit lenses on the tiers): needle sprays along each tier: small drooping
    tufts in lit on the sun side (cut by a shade notch), mid tufts on the shade side, so a near tree carries the
    grain of the stand behind it."""
    s = h / 300.0
    for side, ink, notch in ((lit_side, I["lit"], I["shade"]), (shade_side, I["mid"], None)):
        for i in range(0, len(side) - 1, 2):
            (nx, ny), (px_, py_) = side[i], side[i + 1]
            for u in (0.35, 0.62, 0.88):
                if g.random() < 0.25:
                    continue
                tx = x + (px_ - x) * u
                ty = ny + (py_ - ny) * u
                d = 1 if px_ > x else -1
                ln = (5 + 7 * u) * (0.6 + s)
                svg.p(path([(tx - d * ln * 0.3, ty - 1), (tx + d * ln * 0.55, ty + ln * 0.35), (tx + d * ln * 0.3, ty + ln * 0.55),
                            (tx - d * ln * 0.1, ty + ln * 0.25)]), ink)
                if notch and g.random() < 0.45:
                    svg.p(path([(tx + d * ln * 0.2, ty + ln * 0.5), (tx + d * ln * 0.65, ty + ln * 0.75),
                                (tx + d * ln * 0.35, ty + ln * 0.85)]), notch)


def hemlock(svg, x, y, h, I, seed, light=1):
    """Tsuga mertensiana: a broader, softer cone of strongly drooping branch tiers and a nodding leader."""
    g = _rng(seed + 71)
    hw = h * g.uniform(0.15, 0.2)
    n = max(4, min(13, int(h / g.uniform(9, 13))))
    R = _tiers(g, x, y, h * 0.9, hw, n, 2.2, 1, wpow=0.7)
    L = _tiers(g, x, y, h * 0.9, hw, n, 2.2, -1, wpow=0.7)
    nod = 1 if g.random() < 0.5 else -1
    lead = [(x - 1.2, y - h * 0.86), (x + nod * h * 0.025, y - h * 0.97), (x + nod * h * 0.07, y - h * 0.955),
            (x + nod * h * 0.075, y - h * 0.94), (x + nod * h * 0.03, y - h * 0.945), (x + 1.2, y - h * 0.86)]
    foot = [(x + hw * 0.4, y + 1), (x - hw * 0.4, y + 1)]
    svg.p(smooth_path(R + foot + L[::-1], close=True), I["shade"])
    svg.p(path(lead), I["shade"])
    sideL = R if light > 0 else L
    svg.p(smooth_path([(x, y - h * 0.87)] + sideL + [(x + light * hw * 0.35, y + 1), (x, y + 1)]), I["mid"])
    for i in range(0, len(sideL) - 2, 2):
        if g.random() < 0.55:
            (nx, ny), (px_, py_) = sideL[i], sideL[i + 1]
            svg.p(smooth_path([(x + light, ny), (nx, ny), (px_, py_), (x + (px_ - x) * 0.5, py_ - 1)]), I["lit"])
    if h >= 110:
        _sprays(svg, x, y, h * 0.9, sideL, L if light > 0 else R, I, g, light)


def snag(svg, x, y, h, I, seed):
    """A silver snag (ref-2): a tapering pale trunk with a broken top and two or three short stubs."""
    g = _rng(seed + 91)
    w = max(A * 1.3, h * 0.035)
    top = y - h
    svg.p(path([(x - w, y), (x - w * 0.35, top + 3), (x + w * 0.1, top - 2), (x + w * 0.35, top + 4), (x + w, y)]), I["snag"])
    svg.p(path([(x + w * 0.2, y), (x + w * 0.15, top + 6), (x + w * 0.35, top + 4), (x + w, y)]), I["snag2"])
    for k in range(g.randint(2, 3)):
        sy = top + h * g.uniform(0.15, 0.55)
        d = 1 if k % 2 else -1
        ln = h * g.uniform(0.06, 0.11)
        svg.p(path([(x + d * w * 0.3, sy), (x + d * (w + ln), sy + ln * 0.5), (x + d * (w + ln * 0.9), sy + ln * 0.5 + 2.2),
                    (x + d * w * 0.3, sy + 3)]), I["snag"])


def stand(svg, x0, x1, base, I, seed, light=1, h=(40, 90), step=(9, 18), hemlock_share=0.3, gaps=0.08, snags=0,
          Isnag=None, taper=40):
    """A row of the stand: firs (narrow) and hemlocks (nodding) of mixed heights in clumps with gaps, seated on
    `base(x)`. Clumps: heights swell and fall over a few trees; now and then a tall one; edges taper."""
    g = _rng(seed + 5)
    x = x0 + g.uniform(0, step[1])
    k = 0
    clump = g.uniform(0.7, 1.15)
    trees = []
    while x < x1:
        if g.random() < 0.18:
            clump = g.uniform(0.62, 1.18)
        if g.random() < gaps:
            x += g.uniform(*step) * 1.6
            continue
        edge = max(0.35, min(1.0, min(x - x0, x1 - x) / max(1.0, taper)))
        hh = g.uniform(*h) * clump * edge * (g.uniform(1.15, 1.35) if g.random() < 0.08 else 1.0)
        kind = "h" if g.random() < hemlock_share else "f"
        trees.append((x + g.uniform(-2, 2), base(x) + g.uniform(-1, 3), hh, kind, seed * 1000 + k))
        x += g.uniform(*step) * (1.25 if kind == "h" else 1.0)
        k += 1
    snag_at = set(g.sample(range(len(trees)), min(snags, len(trees)))) if snags and trees else set()
    for j, (tx, ty, hh, kind, sd) in enumerate(trees):
        if j in snag_at and Isnag:
            snag(svg, tx, ty, hh * 0.72, Isnag, sd)
            continue
        if kind == "h":
            hemlock(svg, tx, ty, hh, I, sd, light)
        else:
            subalpine_fir(svg, tx, ty, hh, I, sd, light, lean=g.uniform(-0.015, 0.015))
    return trees


# ------------------------------------------------------------------ rocks
def rock(svg, x, y, w, h, I, seed, light=1, sink=0.2, tufts=None, moss=None):
    """An andesite boulder: angular outline of unequal facets, lit top plane, shaded off-sun side, a mid facet, and
    ONE of several crack habits (none / zigzag / ledge / forked) and lichen only on some stones."""
    g = _rng(seed + 303)
    base = y + h * sink
    n = g.randint(5, 8)
    out = [(x - w / 2, base)]
    for i in range(1, n):
        t = i / n
        ang = math.pi * (1 - t)
        r = g.uniform(0.78, 1.1)
        flat = 1 + g.uniform(-0.15, 0.25) * (1 if i == n // 2 else 0)
        out.append((x + math.cos(ang) * w / 2 * r, base - math.sin(ang) ** g.uniform(0.5, 0.9) * h * r * flat))
    out.append((x + w / 2, base))
    svg.p(smooth_path([(x - w * 0.56, base + 1), (x - w * 0.2, base - h * 0.06), (x + w * 0.52, base - h * 0.05),
                       (x + w * 0.62 + light * w * 0.06, base + h * 0.1), (x - w * 0.42, base + h * 0.1)]), I["deep"])
    svg.p(path(out), I["mid"])
    split = x + light * w * g.uniform(-0.25, 0.05)
    off = [(px, py) for px, py in out if (px - split) * light < 0]
    if len(off) >= 2:
        svg.p(path(off + [(split - light * w * 0.03, base)]), I["shade"])
    hi = min(py for _, py in out)
    topp = [(px, py) for px, py in out[1:-1] if py < hi + h * g.uniform(0.3, 0.5)]
    if len(topp) >= 2:
        a, b = topp[0], topp[-1]
        svg.p(path(topp + [(b[0] - light * w * 0.05, b[1] + h * 0.2), (a[0] + w * 0.1, a[1] + h * g.uniform(0.15, 0.3))]),
              I["lit"])
    # (Rainier rebuild: cracks in the rock's shade ink; black cracks read as scribbles)
    habit = g.randrange(4)
    cw = max(1.1, min(2.0, w * 0.014))
    if habit == 1:   # zigzag down from the top edge
        cx = x + g.uniform(-0.2, 0.3) * w
        cy = hi + h * 0.12
        pts = [(cx, cy)]
        for k in range(3):
            pts.append((pts[-1][0] + g.uniform(-0.07, 0.07) * w, pts[-1][1] + h * g.uniform(0.12, 0.2)))
        svg.p(path([(px - cw * (1 - k / 4), py) for k, (px, py) in enumerate(pts)]
                   + [(px + cw * (1 - k / 4), py) for k, (px, py) in list(enumerate(pts))[::-1]]), I["shade"])
    elif habit == 2:  # a ledge: a thin shade lens across the face, tilted
        ly = hi + h * g.uniform(0.35, 0.55)
        lx0, lx1 = x - w * g.uniform(0.15, 0.35), x + w * g.uniform(0.15, 0.4)
        tilt = g.uniform(-0.12, 0.12) * w
        svg.p(path([(lx0, ly), (lx1, ly + tilt * 0.3), (lx1 - 3, ly + tilt * 0.3 + cw * 1.6), (lx0 + 4, ly + cw * 1.4)]), I["shade"])
    elif habit == 3:  # forked crack
        cx, cy = x + g.uniform(-0.1, 0.2) * w, hi + h * 0.15
        mx, my = cx + g.uniform(-0.05, 0.05) * w, cy + h * 0.25
        for ex in (-1, 1):
            ex_, ey_ = mx + ex * w * g.uniform(0.08, 0.16), my + h * g.uniform(0.15, 0.3)
            svg.p(path([(mx - cw * 0.6, my), (ex_, ey_), (mx + cw * 0.6, my)]), I["shade"])
        svg.p(path([(cx - cw, cy), (cx + cw, cy), (mx + cw * 0.6, my), (mx - cw * 0.6, my)]), I["shade"])
    if w > 26 and g.random() < 0.45:
        for _ in range(g.randint(1, 3)):
            lx = x + g.uniform(-0.3, 0.3) * w
            ly = hi + g.uniform(0.1, 0.45) * h
            r = max(A, w * g.uniform(0.02, 0.045))
            svg.p(blob(lx, ly, r * g.uniform(1.1, 1.9), r * g.uniform(0.5, 0.8), g, n=7, jitter=0.3),
                  I.get("lichen", I["lit"]) if g.random() < 0.7 else I.get("lichen2", I["lit"]))
    if moss and g.random() < 0.6:
        svg.p(smooth_path([(x - w * 0.45, base - 1), (x - w * 0.3, base - h * 0.18), (x - w * 0.05, base - h * 0.12),
                           (x + w * 0.1, base)]), moss)
    if tufts:
        lit_t, sh_t = tufts
        for j in range(g.randint(1, 3)):
            tx = x + g.uniform(-0.55, 0.55) * w
            galib.tussock(svg, tx, base + 2, max(G * 1.3, h * g.uniform(0.25, 0.45)), lit_t, sh_t, seed * 17 + j,
                          light=-light, culture="alpine")


# ------------------------------------------------------------------ meadow plants (by species, from notes.md)
def lupine(svg, x, y, h, I, seed, light=1):
    """Broadleaf lupine: a mound of palmate leaves and 2-5 tapering spikes of florets, blue-violet, paler at the tip."""
    g = _rng(seed + 401)
    lw = h * g.uniform(0.5, 0.75)
    for k in range(g.randint(3, 5)):  # palmate leaves: small fans of 5 leaflets
        cx = x + g.uniform(-0.5, 0.5) * lw
        cy = y - h * g.uniform(0.04, 0.18)
        r = h * g.uniform(0.09, 0.14)
        ink = I["leaf"] if (cx - x) * light > 0 else I["leaf2"]
        for j in range(5):
            a = -math.pi * (0.1 + 0.8 * j / 4)
            svg.p(blob(cx + math.cos(a) * r * 0.7, cy + math.sin(a) * r * 0.6, r * 0.55, r * 0.22, g, n=6, jitter=0.15), ink)
    for j in range(g.randint(2, 5)):
        sx = x + g.uniform(-0.35, 0.35) * lw
        hh = h * g.uniform(0.55, 1.0)
        bend = g.uniform(-0.08, 0.08) * hh
        sb = y - h * 0.12
        nf = max(4, int(hh / max(G * 0.7, hh * 0.09)))
        for k in range(nf):
            t = k / nf                             # 0 bottom of the spike -> 1 tip
            fy = sb - hh * (0.35 + 0.65 * t)
            fx = sx + bend * t ** 2
            r = hh * 0.085 * (1.0 - 0.55 * t)
            for side in (-1, 1):
                ink = I["lit"] if side == light and t > 0.25 else (I["mid"] if side == light else I["shade"])
                if t > 0.82:
                    ink = I["tip"]
                svg.p(blob(fx + side * r * 0.55, fy + (k % 2) * r * 0.3, r * 0.8, r * 0.6, g, n=6, jitter=0.15), ink)


def paintbrush(svg, x, y, h, I, seed, light=1):
    """Magenta paintbrush: 2-5 leafy stems each tipped with a cluster of bracts, deeper below, bright at the top."""
    g = _rng(seed + 503)
    for j in range(g.randint(2, 5)):
        sx = x + g.uniform(-0.25, 0.25) * h
        hh = h * g.uniform(0.6, 1.0)
        tx = sx + g.uniform(-0.12, 0.12) * hh
        sw = max(1.2, hh * 0.035)
        svg.p(f"M{sx - sw:.1f},{y:.1f} Q{sx:.1f},{y - hh * 0.5:.1f} {tx - sw * 0.7:.1f},{y - hh * 0.7:.1f} "
              f"L{tx + sw * 0.7:.1f},{y - hh * 0.7:.1f} Q{sx + sw * 1.4:.1f},{y - hh * 0.5:.1f} {sx + sw:.1f},{y:.1f} Z", I["leaf"])
        for k in range(2):
            ly = y - hh * g.uniform(0.2, 0.5)
            d = 1 if (j + k) % 2 else -1
            svg.p(path([(sx, ly), (sx + d * hh * 0.16, ly - hh * 0.12), (sx + d * hh * 0.05, ly - hh * 0.02)]), I["leaf2"])
        # c3 (2x look: round bract heads read as tulips): a slim spike of small pointed bracts in tiers, green
        # below turning magenta upward, the top tuft brightest
        bw = hh * 0.075
        nb = 5
        for k in range(nb):
            t = k / (nb - 1)
            by = y - hh * (0.62 + 0.36 * t)
            ww = bw * (1.0 - 0.45 * t)
            bl = hh * 0.13 * (1.0 - 0.3 * t)
            for d in (-1, 1):
                ink = I["shade"] if t < 0.3 else (I["lit"] if d == light else I["mid"])
                ax = tx + d * ww * 0.25
                svg.p(path([(ax - ww * 0.5, by + bl * 0.3), (ax + d * ww * 0.8, by - bl * 0.75), (ax + ww * 0.5, by + bl * 0.3)]), ink)
        svg.p(path([(tx - bw * 0.35, y - hh * 0.95), (tx, y - hh * 1.06), (tx + bw * 0.35, y - hh * 0.95)]), I["lit"])


def avalanche_lily(svg, x, y, h, I, seed, light=1):
    """Erythronium montanum: two broad basal leaves and 1-3 nodding white flowers with swept-back petals."""
    g = _rng(seed + 607)
    for d in (-1, 1):
        L = h * g.uniform(0.35, 0.5)
        svg.p(smooth_path([(x, y), (x + d * L * 0.45, y - L * 0.32), (x + d * L, y - L * 0.12), (x + d * L * 0.45, y + 1)]),
              I["leaf"] if d == light else I["leaf2"])
    for j in range(g.randint(1, 3)):
        hh = h * g.uniform(0.7, 1.0)
        d = 1 if g.random() < 0.5 else -1
        sx = x + g.uniform(-0.15, 0.15) * h
        tx, ty = sx + d * hh * 0.18, y - hh
        sw = max(1.0, hh * 0.03)
        svg.p(f"M{sx - sw:.1f},{y:.1f} Q{sx:.1f},{ty - hh * 0.05:.1f} {tx:.1f},{ty + sw:.1f} L{tx:.1f},{ty - sw:.1f} "
              f"Q{sx + sw * 1.5:.1f},{ty - hh * 0.08:.1f} {sx + sw:.1f},{y:.1f} Z", I["leaf2"])
        r = hh * g.uniform(0.17, 0.22)
        fx, fy = tx + d * r * 0.2, ty + r * 0.55
        for (a, ink) in [(-0.9, "shade"), (0.0, "white"), (0.9, "white")]:   # reflexed petals sweeping up
            px_, py_ = fx + d * a * r * 0.7, fy
            svg.p(smooth_path([(fx - 1, fy), (px_ - r * 0.25, py_ - r * 0.55), (px_ + r * 0.05, py_ - r * 0.95),
                               (px_ + r * 0.3, py_ - r * 0.5), (fx + 1, fy)]), I[ink])
        svg.p(path([(fx - r * 0.12, fy), (fx, fy + r * 0.45), (fx + r * 0.12, fy)]), I["centre"])


def huckleberry(svg, x, y, w, h, I, seed, light=1):
    """A low twiggy huckleberry shrub: a dark body of small leaf clusters, lit clusters on the sun side, a few red
    leaves where the shrub has begun to turn (late summer)."""
    g = _rng(seed + 709)
    svg.p(smooth_path([(x - w / 2, y + 1), (x - w * 0.35, y - h * 0.55), (x - w * 0.05, y - h * 0.9), (x + w * 0.3, y - h * 0.7),
                       (x + w / 2, y + 1)]), I["shade"])
    for k in range(int(6 + w / 6)):
        u = g.uniform(-0.45, 0.45)
        cx = x + u * w
        cy = y - h * (0.85 - 1.2 * abs(u)) * g.uniform(0.4, 1.0)
        r = max(G * 0.6, h * g.uniform(0.12, 0.2))
        ink = I["lit"] if u * light > 0.05 and g.random() < 0.75 else I["mid"]
        if g.random() < 0.14:
            ink = I["red"]
        svg.p(blob(cx, cy, r, r * 0.65, g, n=6, jitter=0.25), ink)


def plants_drift(svg, kind, cx, cy, w, h, size, I, seed, n=12, light=1, floor=None):
    """A drift of one species: plants scattered in an ellipse, thinning from the core, drawn far to near with the
    plant size growing toward the viewer (`size(y)`). `floor(x)` (optional) keeps every foot on the ground: a
    plant whose foot would fall above the bank's edge (on the water) is pushed down onto the bank."""
    g = _rng(seed + 811)
    pts = []
    for _ in range(n):
        r = g.random() ** 0.75
        a = g.uniform(0, 2 * math.pi)
        px_, py_ = cx + math.cos(a) * r * w / 2, cy + math.sin(a) * r * h / 2
        if floor is not None:
            py_ = max(py_, floor(px_) + 5)
        pts.append((py_, px_))
    pts.sort()
    fn = {"lupine": lupine, "paintbrush": paintbrush, "lily": avalanche_lily}[kind]
    for k, (py, px) in enumerate(pts):
        fn(svg, px, py, size(py) * g.uniform(0.75, 1.2), I, seed * 100 + k, light)


# ------------------------------------------------------------------ animals and people
def marmot(svg, x, y, s, I, seed, facing=1, light=1):
    """A hoary marmot sitting up as a sentinel on a rock: grizzled silver shoulders, brown-black rump and tail,
    black-and-white face, small paws held in front. `s` = sitting height."""
    g = _rng(seed + 919)
    f = facing
    svg.p(smooth_path([(x - s * 0.32, y + 1), (x - s * 0.15, y - s * 0.04), (x + s * 0.22, y - s * 0.03), (x + s * 0.34, y + 1.5),
                       (x, y + s * 0.04)]), I["deep"])
    # tail behind
    svg.p(smooth_path([(x - f * s * 0.2, y - s * 0.08), (x - f * s * 0.55, y - s * 0.02), (x - f * s * 0.62, y + s * 0.04),
                       (x - f * s * 0.2, y + s * 0.02)]), I.get("tail", I["dark"]))
    body = [(x - s * 0.3, y), (x - s * 0.34, y - s * 0.35), (x - s * 0.22, y - s * 0.68), (x + f * s * 0.02, y - s * 0.8),
            (x + s * 0.2, y - s * 0.66), (x + s * 0.32, y - s * 0.3), (x + s * 0.28, y)]
    svg.p(smooth_path(body), I["mid"])
    svg.p(smooth_path([(x - s * 0.3, y), (x - s * 0.33, y - s * 0.3), (x - f * s * 0.05, y - s * 0.38), (x + s * 0.28, y - s * 0.2),
                       (x + s * 0.28, y)]), I.get("rump", I["dark"]))
    svg.p(smooth_path([(x + light * s * 0.05, y - s * 0.75), (x + light * s * 0.28, y - s * 0.55), (x + light * s * 0.26, y - s * 0.32),
                       (x + light * s * 0.08, y - s * 0.5)]), I["lit"])
    hx, hy = x + f * s * 0.1, y - s * 0.9
    svg.p(blob(hx, hy, s * 0.17, s * 0.14, g, n=8, jitter=0.06), I["mid"])
    svg.p(path([(hx - f * s * 0.08, hy - s * 0.11), (hx - f * s * 0.13, hy - s * 0.18), (hx - f * s * 0.02, hy - s * 0.13)]), I["dark"])
    # c3 (blob face band + paws read as spots): a dark mask over the front of the face and a white muzzle/brow
    svg.p(smooth_path([(hx + f * s * 0.02, hy - s * 0.1), (hx + f * s * 0.17, hy - s * 0.04), (hx + f * s * 0.17, hy + s * 0.05),
                       (hx + f * s * 0.04, hy + s * 0.06)]), I["dark"])
    svg.p(smooth_path([(hx + f * s * 0.08, hy + s * 0.03), (hx + f * s * 0.19, hy + s * 0.04), (hx + f * s * 0.16, hy + s * 0.1),
                       (hx + f * s * 0.06, hy + s * 0.09)]), I["white"])
    svg.p(path([(hx + f * s * 0.0, hy - s * 0.12), (hx + f * s * 0.12, hy - s * 0.1), (hx + f * s * 0.03, hy - s * 0.07)]), I["white"])
    svg.p(smooth_path([(x + f * s * 0.05, y - s * 0.6), (x + f * s * 0.26, y - s * 0.52), (x + f * s * 0.22, y - s * 0.44),
                       (x + f * s * 0.06, y - s * 0.5)]), I.get("rump", I["dark"]))  # forearms held in front


def nutcracker(svg, x, y, s, I, seed, facing=1):
    """A Clark's nutcracker perched on a fir leader: pale grey body, black wings with a white flash, black tail
    with white edges, long dark bill. (x, y) = the perch point under its feet; `s` = body length."""
    g = _rng(seed + 1601)
    f = facing
    svg.p(smooth_path([(x - f * s * 0.45, y - s * 0.3), (x - f * s * 0.1, y - s * 0.62), (x + f * s * 0.3, y - s * 0.6),
                       (x + f * s * 0.36, y - s * 0.32), (x + f * s * 0.05, y - s * 0.05), (x - f * s * 0.3, y - s * 0.12)]), I["body"])
    svg.p(path([(x - f * s * 0.35, y - s * 0.4), (x + f * s * 0.15, y - s * 0.5), (x + f * s * 0.05, y - s * 0.25),
                (x - f * s * 0.55, y - s * 0.05)]), I["wing"])
    svg.p(path([(x - f * s * 0.05, y - s * 0.36), (x + f * s * 0.08, y - s * 0.4), (x + f * s * 0.02, y - s * 0.3)]), I["flash"])
    svg.p(path([(x - f * s * 0.45, y - s * 0.12), (x - f * s * 0.8, y + s * 0.15), (x - f * s * 0.7, y + s * 0.22),
                (x - f * s * 0.35, y - s * 0.02)]), I["wing"])
    hx, hy = x + f * s * 0.32, y - s * 0.62
    svg.p(blob(hx, hy, s * 0.16, s * 0.14, g, n=7, jitter=0.05), I["body"])
    svg.p(path([(hx + f * s * 0.12, hy - s * 0.03), (hx + f * s * 0.42, hy + s * 0.02), (hx + f * s * 0.12, hy + s * 0.05)]), I["wing"])
    svg.p(blob(hx + f * s * 0.05, hy - s * 0.02, s * 0.035, s * 0.035, g, n=5, jitter=0.0), I["wing"])
    for d in (-1, 1):
        svg.p(path([(x + d * s * 0.05, y - s * 0.08), (x + d * s * 0.08 + 0.8, y), (x + d * s * 0.08 - 0.8, y)]), I["wing"])


def deer(svg, x, y, s, I, seed, facing=1, light=1, grazing=False):
    """A black-tailed deer standing: grey-brown body, lit back, big ears, black tail, thin legs; `s` = shoulder ht."""
    g = _rng(seed + 1021)
    f = facing
    bl = s * 1.15
    svg.p(smooth_path([(x - bl * 0.55, y + 1), (x, y - s * 0.03), (x + bl * 0.55, y + 1), (x, y + s * 0.06)]), I["deep"])
    lw = max(A * 1.0, s * 0.055)
    # c4 b2 (lead: the deer read as a wooden table): jointed legs from deer photos: hind legs with a thick thigh,
    # a hock bent backward and a thin cannon; front legs with a forearm, a knee and a slim cannon; the far pair
    # darker and set a step back, hooves pointed
    for (lx, far, hind) in [(-0.34, True, True), (0.3, True, False), (-0.4, False, True), (0.36, False, False)]:
        px_ = x + f * lx * bl + (f * s * 0.03 if far else 0)
        ink = I["dark"] if far else I["mid"]
        if hind:
            j = [(px_ + f * s * 0.06, y - s * 0.62, lw * 2.2), (px_ - f * s * 0.08, y - s * 0.3, lw * 0.9),
                 (px_ - f * s * 0.02, y - s * 0.04, lw * 0.6)]
        else:
            j = [(px_, y - s * 0.58, lw * 1.5), (px_ + f * s * 0.02, y - s * 0.28, lw * 0.85),
                 (px_ + f * s * 0.01, y - s * 0.04, lw * 0.6)]
        foot = (j[-1][0] + f * s * 0.02, y)
        lpts = [(jx - jw, jy) for (jx, jy, jw) in j] + [(foot[0] - lw * 0.5, foot[1])]
        rpts = [(jx + jw, jy) for (jx, jy, jw) in j] + [(foot[0] + lw * 0.5, foot[1])]
        svg.p(path(lpts + rpts[::-1]), ink)
        svg.p(path([(foot[0] - lw * 0.6, y - s * 0.05), (foot[0] + lw * 0.6, y - s * 0.05),
                    (foot[0] + f * lw * 1.0, y), (foot[0] - lw * 0.6, y)]), I["deep"])
    if False:
      for (lx, k) in [(-0.38, 0.0), (-0.3, 0.1), (0.3, 0.0), (0.38, -0.1)]:
        px_ = x + f * lx * bl
        ink = I["dark"] if k else I["mid"]
        svg.p(path([(px_ - lw, y - s * 0.55), (px_ + lw, y - s * 0.55), (px_ + lw * 0.6 + f * k * s * 0.1, y),
                    (px_ - lw * 0.6 + f * k * s * 0.1, y)]), ink)
    # c3 (a flat slab read as a table): a barrel body with a dipped back, a deep chest and a rounded rump
    body = [(x - f * bl * 0.5, y - s * 0.92), (x - f * bl * 0.2, y - s * 1.0), (x + f * bl * 0.1, y - s * 0.94),
            (x + f * bl * 0.36, y - s * 1.0), (x + f * bl * 0.5, y - s * 0.82), (x + f * bl * 0.36, y - s * 0.5),
            (x + f * bl * 0.05, y - s * 0.54), (x - f * bl * 0.3, y - s * 0.56), (x - f * bl * 0.52, y - s * 0.72)]
    svg.p(smooth_path(body), I["mid"])
    svg.p(smooth_path([(x - f * bl * 0.45, y - s * 0.94), (x + f * bl * 0.38, y - s * 1.0), (x + f * bl * 0.3, y - s * 0.86),
                       (x - f * bl * 0.35, y - s * 0.84)]), I["lit"])
    svg.p(smooth_path([(x - f * bl * 0.3, y - s * 0.6), (x + f * bl * 0.25, y - s * 0.56), (x + f * bl * 0.1, y - s * 0.52),
                       (x - f * bl * 0.28, y - s * 0.53)]), I["dark"])
    # neck + head (raised, or lowered when grazing)
    nx, ny = x + f * bl * 0.4, y - s * 0.9
    hx, hy = (nx + f * s * 0.22, ny - s * 0.5) if not grazing else (nx + f * s * 0.35, y - s * 0.2)
    svg.p(smooth_path([(nx - f * s * 0.14, ny + s * 0.02), (nx + f * s * 0.16, ny + s * 0.2), (hx + f * s * 0.07, hy + s * 0.1),
                       (hx - f * s * 0.06, hy - s * 0.04), (nx - f * s * 0.04, ny - s * 0.12)]), I["mid"])
    # c4 b2: the full-length dark neck strip read as a scarf; a pale throat patch under the jaw instead (mule deer)
    svg.p(smooth_path([(hx + f * s * 0.02, hy + s * 0.12), (hx + f * s * 0.1, hy + s * 0.16), (hx + f * s * 0.03, hy + s * 0.3),
                       (hx - f * s * 0.03, hy + s * 0.2)]), I["lit"])
    svg.p(path([(hx - f * s * 0.08, hy - s * 0.06), (hx + f * s * 0.28, hy + s * 0.04), (hx + f * s * 0.27, hy + s * 0.1),
                (hx - f * s * 0.02, hy + s * 0.12)]), I["mid"])
    svg.p(blob(hx + f * s * 0.28, hy + s * 0.07, s * 0.035, s * 0.03, g, n=6, jitter=0.05), I["dark"])
    for e in (0, 1):  # big mule-deer ears
        ex = hx - f * s * (0.02 + e * 0.07)
        svg.p(path([(ex, hy - s * 0.02), (ex - f * s * 0.14, hy - s * 0.2), (ex - f * s * 0.02, hy - s * 0.16),
                    (ex + f * s * 0.04, hy - s * 0.04)]), I["dark"] if e else I["mid"])
    tx, ty = x - f * bl * 0.5, y - s * 0.92
    svg.p(path([(tx, ty), (tx - f * s * 0.1, ty + s * 0.06), (tx - f * s * 0.07, ty + s * 0.2), (tx + f * s * 0.02, ty + s * 0.1)]),
          I["deep"])


def hiker(svg, x, y, h, I, seed, coat, coat_shade, facing=1, light=1, pole=True):
    """A day hiker walking: legs in stride, coat with a lit and a shade side, a day pack, hat, a trekking pole,
    seated by a small contact shadow (no offset bar)."""
    g = _rng(seed + 1123)
    f = facing
    svg.p(smooth_path([(x - h * 0.2, y + 1), (x, y - h * 0.02), (x + h * 0.22, y + 1), (x, y + h * 0.035)]), I["deep"])
    lw = max(A * 1.1, h * 0.07)
    stride = h * g.uniform(0.12, 0.18)
    for d, ink in ((-1, I["trouser2"]), (1, I["trouser"])):
        fx = x + d * f * stride
        svg.p(path([(x - lw, y - h * 0.48), (x + lw, y - h * 0.48), (fx + lw * 0.7, y), (fx - lw * 0.7, y)]), ink)
        svg.p(path([(fx - lw, y - 1.5), (fx + f * lw * 1.6, y - 1.2), (fx + f * lw * 1.5, y + 1), (fx - lw, y + 1)]), I["deep"])
    tw = h * 0.16
    torso = [(x - tw, y - h * 0.46), (x - tw * 0.95, y - h * 0.8), (x + tw * 0.95, y - h * 0.8), (x + tw, y - h * 0.46)]
    svg.p(path(torso), coat_shade)
    svg.p(path([(x + light * tw * 0.05, y - h * 0.46), (x + light * tw * 0.05, y - h * 0.8), (x + light * tw * 0.95, y - h * 0.8),
                (x + light * tw, y - h * 0.46)]), coat)
    px_ = x - f * tw * 1.05
    svg.p(smooth_path([(px_ - f * tw * 0.1, y - h * 0.5), (px_ - f * tw * 0.55, y - h * 0.56), (px_ - f * tw * 0.6, y - h * 0.82),
                       (px_ - f * tw * 0.05, y - h * 0.86)]), I["pack"])
    hx, hy = x + f * h * 0.02, y - h * 0.89
    svg.p(blob(hx, hy, h * 0.075, h * 0.085, g, n=8, jitter=0.04), I["skin"])
    svg.p(path([(hx - h * 0.11, hy - h * 0.04), (hx + h * 0.11, hy - h * 0.04), (hx + h * 0.06, hy - h * 0.1),
                (hx + h * 0.02, hy - h * 0.15), (hx - h * 0.07, hy - h * 0.1)]), I["hat"])
    if pole:
        ax, ay = x + f * tw * 1.1, y - h * 0.55
        bx = x + f * h * 0.32
        pw = max(0.9, h * 0.018)
        svg.p(path([(ax - pw, ay), (ax + pw, ay), (bx + pw * 0.5, y), (bx - pw * 0.5, y)]), I["deep"])
        svg.p(blob(ax, ay + h * 0.02, h * 0.04, h * 0.035, g, n=6, jitter=0.05), I["skin"])


def boardwalk(svg, pts, w0, w1, I, seed, plank=None):
    """A plank boardwalk along `pts` (far -> near), widening toward the viewer: a dark side edge and posts, then
    planks laid across in alternating warm tones with thin gaps, the near planks longer and wider."""
    g = _rng(seed + 1229)
    n = len(pts)
    L, R = [], []
    for i, (px_, py_) in enumerate(pts):
        t = i / max(1, n - 1)
        w = w0 + (w1 - w0) * t
        qx, qy = pts[min(n - 1, i + 1)]
        rx, ry = pts[max(0, i - 1)]
        dx, dy = qx - rx, qy - ry
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        L.append((px_ + nx * w / 2, py_ + ny * w / 2))
        R.append((px_ - nx * w / 2, py_ - ny * w / 2))
    th = [max(3.0, (w0 + (w1 - w0) * i / max(1, n - 1)) * 0.16) for i in range(n)]
    svg.p(path([(x, y + th[i] * 1.6) for i, (x, y) in enumerate(L)] + [(x, y + th[i] * 1.6) for i, (x, y) in list(enumerate(R))[::-1]]),
          I["deep"])
    svg.p(path(L + R[::-1]), I["gap"])
    # planks: sample along the walk with spacing growing toward the viewer
    tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
    s = 0.0
    k = 0
    while s < tot:
        t = s / tot
        w = w0 + (w1 - w0) * t
        pw = max(3.0, w * 0.15)

        def at(u):
            d = u * tot
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                seg = math.hypot(b[0] - a[0], b[1] - a[1])
                if d <= seg or i == n - 2:
                    v = min(1.0, d / max(seg, 1e-6))
                    return a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v, (b[0] - a[0]) / max(seg, 1e-6), (b[1] - a[1]) / max(seg, 1e-6)
                d -= seg
        cx, cy, ux, uy = at(t)
        nx, ny = -uy, ux
        hw = w / 2 + g.uniform(-0.5, 1.5)
        a1 = (cx + nx * hw, cy + ny * hw)
        a2 = (cx - nx * hw, cy - ny * hw)
        ink = I["lit"] if k % 3 else I["mid"]
        if g.random() < 0.12:
            ink = I["mid2"]
        svg.p(path([a1, a2, (a2[0] + ux * pw * 0.78, a2[1] + uy * pw * 0.78), (a1[0] + ux * pw * 0.78, a1[1] + uy * pw * 0.78)]), ink)
        s += pw
        k += 1


# ------------------------------------------------------------------ the mountain's grain
def crevasse_field(svg, cx, cy, w, h, ink, seed, rows=4, bow=0.12, lean=0.0, thick=(2.4, 3.6)):
    """Crevasse bands across a glacier: rows of short arcs bowed downhill, of unequal length with gaps, thinner
    and shorter higher up (designed marks, never speckle)."""
    g = _rng(seed + 1301)
    for r in range(rows):
        t = (r + 0.5) / rows
        yy = cy - h / 2 + h * t
        xx = cx - w / 2 + lean * (yy - cy)
        end = cx + w / 2 + lean * (yy - cy)
        while xx < end:
            # c3 (lead look: short deep arcs read as rows of smiles): long, shallow, tapering slits of unequal
            # length, each with a slight tilt, their row y jittered so they never line up
            L = g.uniform(0.3, 0.65) * w * (0.7 + 0.5 * t)
            if xx + L > end:
                L = end - xx
            if L > 10:
                th = g.uniform(*thick) * (0.7 + 0.4 * t)
                b = bow * 0.15 * L * g.uniform(0.5, 1.2)
                y0_ = yy + g.uniform(-4, 4)
                tl = g.uniform(-0.06, 0.06) * L
                svg.p(f"M{xx:.1f},{y0_:.1f} Q{xx + L / 2:.1f},{y0_ + b * 2:.1f} {xx + L:.1f},{y0_ + tl:.1f} "
                      f"Q{xx + L * 0.55:.1f},{y0_ + b * 2 + th * 2:.1f} {xx:.1f},{y0_:.1f} Z", ink)
            xx += L + g.uniform(0.1, 0.3) * w


def icefall(svg, cx, y0, y1, w0, w1, lit, shade, seed):
    """An ice fall where a glacier steepens: stepped serac rows, each a lit top over a shade front, the steps
    growing larger downhill and broken into blocks of unequal width."""
    g = _rng(seed + 1409)
    y = y0
    r = 0
    while y < y1:
        t = (y - y0) / max(1, y1 - y0)
        w = w0 + (w1 - w0) * t
        sh = 4 + 6 * t
        x = cx - w / 2 + g.uniform(-4, 4)
        while x < cx + w / 2:
            bw = g.uniform(8, 18) * (0.8 + 0.6 * t)
            bx1 = min(cx + w / 2, x + bw)
            if bx1 - x > 4:
                svg.p(path([(x, y), (bx1, y + g.uniform(-1.5, 1.5)), (bx1 - 1.5, y + sh), (x + 1.5, y + sh * g.uniform(0.7, 1.0))]), shade)
                svg.p(path([(x + 1, y - 1.2), (bx1 - 1, y - 1.5), (bx1 - 2, y + sh * 0.3), (x + 2, y + sh * 0.25)]), lit)
            x = bx1 + g.uniform(2, 6)
        y += sh * g.uniform(1.6, 2.2)
        r += 1


def rib(svg, pts, w0, w1, ink, seed, lit=None, light=1):
    """A rock rib / cleaver crest down the fall line: a tapering ragged strip along `pts` (top -> foot), with an
    optional lit flank on the sun side."""
    g = _rng(seed + 1511)
    n = len(pts)
    L, R = [], []
    for i, (x, y) in enumerate(pts):
        t = i / max(1, n - 1)
        w = (w0 + (w1 - w0) * t) * g.uniform(0.75, 1.25)
        L.append((x - w / 2 + g.uniform(-1.5, 1.5), y))
        R.append((x + w / 2 + g.uniform(-1.5, 1.5), y))
    svg.p(path(L + R[::-1]), ink)
    if lit:
        S = R if light > 0 else L
        svg.p(path([((a[0] + b[0]) / 2 + light * 0.5, a[1]) for a, b in zip(L, R)] + S[::-1]), lit)
