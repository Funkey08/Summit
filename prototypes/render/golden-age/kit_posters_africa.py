"""East-African detail kit in the golden-age poster grammar (Track G cycle 3, g-details-a, Kilimanjaro from Moshi).

No free Kilimanjaro railway/airline poster survives (researcher notes, REF/_poster/details-golden-age/notes.md), so
the recipes are borrowed from the masters and applied to the Chagga belt's real plants and houses:
- umbrella thorn = Broders' Grasse trunk (src-10: lit warm side, purple-brown shade, crease) + a crown of 2-3 FLAT
  STACKED LAYERS of many small leaf-cluster polygons with sky gaps (jigsaw language), dark underside, lit tops;
- banana = torn flat paddles in 3 greens with a lit edge: each frond a midrib carrying SEGMENTS, some torn apart to
  the rib (the slit fronds of a real plant), a brown dead frond hanging on the stem;
- coffee = Hasui field rows: dark rounded bushes of small lobes with lit flecks on the sun side, rows in perspective;
- montane forest = Cardinaux stands (src-3): one dark bench mass carrying many crowns, each lit on the sun side,
  back rows smaller and duller, darker crownless gullies, a few emergent tiered crowns;
- houses = 3/4 view (src-9, ex-13): two wall tones, roof lit + shade planes, corrugation as fine shade lines,
  eave shadow, framed dark windows; round thatched huts with layered thatch courses and a deep eave shadow;
- people in flat shapes with one bright cloth accent (kanga, shuka) and a contact shadow.
Every function only adds flat-ink shapes to a poster.Svg. `lx` = -1 when the light comes from the left.
"""
import math
import random

from poster import path, smooth_path
from galib import mix
import kit_posters  # noqa: F401  (shared poster kit: plume, crayon, tuft; re-exported for the scene)
from kit_posters import plume, crayon  # noqa: F401

# ---------------------------------------------------------------- inks (lit, mid, shade, deep) per time of day
AF = {
    "noon": dict(
        banana=["#9cbf4e", "#6f9a3c", "#4b7232", "#30502a"],
        dead=["#b8904a", "#8a6234"],
        coffee=["#5e8a44", "#3f6a36", "#2a4c2e", "#1c3424"],
        acacia=["#8aa04a", "#64803c", "#455e34", "#2c3e2a"],
        trunk=["#b08458", "#7e5a3e", "#5a3e34", "#3a2a2a"],
        forest=["#6f9446", "#4f7840", "#355a38", "#22402e", "#172c24"],
        farm=["#a8b85a", "#8aa04c", "#c9b46a", "#7c8a44"],
        thatch=["#e0c27a", "#c09a56", "#8e6a3e", "#5e4430"],
        tin=["#c9ccc8", "#9ea4a6", "#b5452a", "#8a3a26", "#6e7478"],
        mud=["#e6c79a", "#c49a6a", "#9a6e4a", "#6a4a36"],
        plaster=["#f4ecd8", "#d6c6a8", "#a89478"],
        earth=["#c8643a", "#a84e2e", "#86402a", "#e08a58"],
        grass=["#e2c77a", "#c9a85a", "#a8843e", "#866a34"],
        stone=["#d2c4a8", "#a8967a", "#7a6a5c", "#54483e"],
        cloth=["#c8302a", "#2a5a9a", "#e8b030", "#6a2a7a", "#f2ece0"],
        skin=["#5a3a2a", "#3a2620"],
        win="#2a1e1a", winlit="#ffcf6a", smoke=("#ece6da", "#c8c2bc")),
    "night": dict(
        banana=["#3a4a7c", "#26305e", "#1a2048", "#111434"],
        dead=["#3a3a66", "#2a2a52"],
        coffee=["#2e3a6a", "#1e2650", "#151a40", "#0e1030"],
        acacia=["#3a4676", "#262e5a", "#1a2046", "#101330"],
        trunk=["#4a4a7a", "#2e2e58", "#1e1e42", "#121230"],
        forest=["#33407a", "#232c5e", "#181e48", "#111538", "#0b0d28"],
        farm=["#2e3666", "#262c5a", "#343660", "#22285a"],
        thatch=["#5a5a8c", "#3e3e70", "#2a2a56", "#1c1c40"],
        tin=["#8a90c2", "#5c6296", "#3a3a6c", "#2a2a54", "#3c4276"],
        mud=["#4a4a7e", "#34346a", "#262654", "#1a1a40"],
        plaster=["#7a80b4", "#4e5486", "#34386a"],
        earth=["#3e3a66", "#322e58", "#26244a", "#4a4674"],
        grass=["#3e3e70", "#323264", "#262856", "#1e2048"],
        stone=["#6a6e9e", "#4a4e80", "#30325e", "#20224a"],
        cloth=["#4a2a4a", "#2a3470", "#5a5070", "#3a2a5a", "#7a7eb0"],
        skin=["#1a1830", "#121024"],
        win="#14122a", winlit="#ffcf6a", smoke=("#5a5e90", "#40447a")),
}


def _dawn(noon):
    out = {}
    for k, v in noon.items():
        if isinstance(v, list):
            out[k] = [mix(c, "#5a3a62", 0.45) for c in v]   # c3: dawn ground in the valley shadow (0.35 stayed noon-green)
        elif isinstance(v, tuple):
            out[k] = tuple(mix(c, "#f0b090", 0.3) for c in v)
        elif k in ("win", "winlit"):
            out[k] = v
        else:
            out[k] = mix(v, "#5a3a62", 0.3)
    return out


AF["dawn"] = _dawn(AF["noon"])


def _quad(p):
    return path(p)


# ---------------------------------------------------------------- banana (segmented, torn fronds)
def _frond(s, x, y, ang, ln, droop, wd, R, g, lit, torn=0.45):
    """One banana frond: a midrib curving out and down carrying a broad oblong blade (blunt tip); each half blade is
    ONE shape whose outer edge is torn in 1-3 places by V slits running in to the rib (the wind-torn leaves of a real
    plant), the upper half lit, the lower half mid/shade, the midrib pale. (c3: per-segment quads read as palm pleats)"""
    ca, sa = math.cos(ang), math.sin(ang)
    n = 16
    cen = []
    for k in range(n + 1):
        t = k / n
        px = x + ca * ln * t
        py = y - sa * ln * t + droop * ln * t * t
        cen.append((px, py))
    up_ink = R[0] if lit else R[1]
    lo_ink = R[1] if lit else R[2]
    for side, ink in ((1, up_ink), (-1, lo_ink)):
        tears = set(k for k in range(3, n - 2) if g.random() < torn * 0.28)
        outer = []
        for k in range(n + 1):
            t = k / n
            a = cen[max(0, k - 1)]
            b = cen[min(n, k + 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            dl = math.hypot(dx, dy) or 1.0
            nx, ny = dy / dl, -dx / dl
            if ca < 0:
                nx, ny = -nx, -ny
            # oblong blade: full width for most of its length, rounding off at both ends (blunt tip)
            w = wd * min(1.0, (t / 0.18)) ** 0.6 * min(1.0, ((1 - t) / 0.22)) ** 0.5
            px, py = cen[k]
            if k in tears:   # a V slit: the edge dives to near the rib, then springs back out, slightly offset
                outer.append((px + side * nx * w * 0.12 - dx / dl * 1.5, py + side * ny * w * 0.12 - dy / dl * 1.5))
                outer.append((px + side * nx * w * 0.95 + dx / dl * 2.0, py + side * ny * w * 0.95 + dy / dl * 2.0))
            else:
                outer.append((px + side * nx * w, py + side * ny * w))
        s.p(path(cen + outer[::-1]), ink)
    # midrib: a thin tapering lens in the pale ink
    rib = [(px, py - 0.6) for px, py in cen] + [(px, py + 0.6) for px, py in cen[::-1]]
    s.p(path(rib), R[0] if not lit else mix(R[0], "#f4f0c8", 0.35))


def banana(s, x, y, h, R, D, seed, lx=-1, shadow=None):
    """A banana plant (3-6 m): a tapering pseudostem in a lit and a shade half, 6-8 segmented fronds (some torn),
    the youngest frond upright and rolled, a dead brown frond hanging down the stem, a contact shadow."""
    g = random.Random(seed)
    sw = h * 0.07
    cy = y - h * 0.48
    if shadow:
        s.p(smooth_path([(x - h * 0.22, y + 1), (x - lx * h * 0.05, y - 2.5), (x - lx * h * 0.42, y + 1.5),
                         (x - lx * h * 0.25, y + 4), (x, y + 4)]), shadow)
    s.p(path([(x - sw, y), (x - sw * 0.55, cy), (x + sw * 0.55, cy), (x + sw, y)]), R[2])
    s.p(path([(x + lx * sw, y), (x + lx * sw * 0.55, cy), (x, cy), (x, y)]), R[1])
    # dead frond hanging along the stem (shade side)
    dxs = -lx
    s.p(smooth_path([(x + dxs * sw * 0.3, cy + 2), (x + dxs * sw * 1.6, cy + h * 0.06), (x + dxs * sw * 2.2, cy + h * 0.2),
                     (x + dxs * sw * 1.7, cy + h * 0.3), (x + dxs * sw * 0.8, cy + h * 0.14)]), D[1])
    s.p(smooth_path([(x + dxs * sw * 0.3, cy + 2), (x + dxs * sw * 1.3, cy + h * 0.05), (x + dxs * sw * 1.6, cy + h * 0.16),
                     (x + dxs * sw * 0.8, cy + h * 0.08)]), D[0])
    L = h * 0.64
    fr = [(-1, 56, 0.5), (1, 50, 0.55), (-1, 30, 0.72), (1, 24, 0.78), (-1, 80, 0.22)]
    if g.random() < 0.5:
        fr.append((1, 72, 0.3))
    fr.sort(key=lambda f: -f[1])  # upright ones behind, drooping ones in front
    for (sd, adeg, droop) in fr:
        ln = L * g.uniform(0.82, 1.05)
        a = math.radians(adeg + g.uniform(-6, 6))
        ang = a if sd > 0 else math.pi - a
        lit = (sd < 0) == (lx < 0)
        _frond(s, x, cy, ang, ln, droop * g.uniform(0.8, 1.2), ln * 0.19, R, g, lit, torn=g.uniform(0.35, 0.65))
    # the young rolled leaf: a narrow upright spike
    s.p(path([(x - sw * 0.25, cy), (x + lx * 1.5, cy - h * 0.42), (x + sw * 0.35, cy)]), R[0])


# ---------------------------------------------------------------- coffee rows
def coffee_bush(s, x, y, h, R, seed, lx=-1, berries=None):
    """A coffee bush (1.5-2.5 m): a rounded heap of small leaf lobes, deep underside, mid body, lit flecks on the sun
    side, a few red cherries."""
    g = random.Random(seed)
    w = h * g.uniform(0.85, 1.1)
    s.p(smooth_path([(x - w * 0.55, y + 1), (x - w * 0.5, y - h * 0.45), (x - w * 0.2, y - h * 0.95), (x + w * 0.15, y - h),
                     (x + w * 0.48, y - h * 0.55), (x + w * 0.55, y + 1)]), R[2])
    s.p(smooth_path([(x - w * 0.52, y + 1), (x - w * 0.3, y - h * 0.22), (x + w * 0.3, y - h * 0.2), (x + w * 0.52, y + 1)]), R[3])
    n = max(5, int(h / 2.2))
    for _ in range(n):
        u, v = g.uniform(-0.45, 0.45), g.uniform(0.25, 0.85)
        cx, cy = x + u * w, y - v * h
        r = h * g.uniform(0.13, 0.2)
        sun = (u * lx) < 0.05
        ink = R[1] if (sun and g.random() < 0.7) else R[2]
        s.p(path([(cx - r, cy + r * 0.3), (cx - r * 0.4, cy - r * 0.6), (cx + r * 0.5, cy - r * 0.5), (cx + r, cy + r * 0.2),
                  (cx + r * 0.2, cy + r * 0.6)]), ink)
    for _ in range(max(2, int(h / 4))):
        u = g.uniform(0.05, 0.45) * (-1 if lx < 0 else 1)
        cx, cy = x + u * w, y - g.uniform(0.5, 0.95) * h
        r = h * g.uniform(0.07, 0.11)
        s.p(path([(cx - r, cy), (cx, cy - r * 0.7), (cx + r, cy - r * 0.1), (cx + r * 0.1, cy + r * 0.5)]), R[0])
    if berries and h > 9:
        for _ in range(2):
            s.circle(x + g.uniform(-0.3, 0.3) * w, y - g.uniform(0.2, 0.5) * h, max(0.9, h * 0.04), berries)


def coffee_row(s, a, b, h0, h1, R, seed, lx=-1, shadow=None, berries=None, gap=0.85, vary=False):
    """A row of coffee bushes from a (far) to b (near), sizes and spacing growing with nearness; a ground shadow
    strip under the row. `vary` (c4): bush sizes 0.6-1.25x, a few gaps and pairs, small set-backs, so a long row
    never reads as a string of identical beads."""
    g = random.Random(seed)
    (ax, ay), (bx, by) = a, b
    t = 0.0
    pts = []
    while t <= 1.0:
        h = h0 + (h1 - h0) * t
        if vary:
            hv = h * g.uniform(0.6, 1.25)
            if g.random() > 0.12:
                pts.append((ax + (bx - ax) * t + g.uniform(-1.5, 1.5), ay + (by - ay) * t + g.uniform(-2.0, 1.5), hv))
            L = math.hypot(bx - ax, by - ay) or 1.0
            t += hv * gap * (g.uniform(0.55, 0.9) if g.random() < 0.3 else g.uniform(0.9, 1.4)) / L
            continue
        pts.append((ax + (bx - ax) * t, ay + (by - ay) * t, h * g.uniform(0.85, 1.1)))
        L = math.hypot(bx - ax, by - ay) or 1.0
        t += h * gap * g.uniform(0.85, 1.15) / L
    if shadow:
        s.p(path([(ax, ay + 1), (bx, by + 1), (bx - lx * h1 * 0.5, by + h1 * 0.12), (ax - lx * h0 * 0.5, ay + h0 * 0.12)]), shadow)
    for (x, y, h) in sorted(pts, key=lambda p: p[1]):
        coffee_bush(s, x, y, h, R, g.randint(0, 99999), lx, berries)


# ---------------------------------------------------------------- umbrella thorn acacia
def umbrella_thorn(s, x, y, h, R, T, seed, lx=-1, wide=1.9, layers=3, shadow=None, quiet=False,
                   crown_off=0.22, crown_step=0.16, leaf=1.0, th_k=0.11, trunk_k=0.045, fork=None, bend=0.0):
    """Vachellia tortilis: a short trunk forking into 3-4 spreading limbs, crown 1.5-2x as wide as tall made of 2-3 FLAT
    STACKED LAYERS, each a jigsaw of many small leaf clusters with sky gaps; deep underside, mid body, lit tops on the
    sun side; twig lines visible in the gaps. (x, y) = foot of the trunk."""
    g = random.Random(seed)
    W = h * wide
    tw = max(2.0, h * trunk_k)
    fy = y - h * g.uniform(0.32, 0.42)        # fork
    if fork:
        fy = y - h * fork
    top = y - h
    if shadow:
        s.p(smooth_path([(x - W * 0.42, y + 3), (x - lx * W * 0.1, y - 3), (x - lx * W * 0.5, y + 2), (x - lx * W * 0.3, y + 7),
                         (x + lx * W * 0.2, y + 6)]), shadow)
    # limbs: from the fork to points under the crown layers
    layer_y = [top + h * crown_off + i * h * crown_step for i in range(layers)][::-1]   # lowest first
    limbs = []
    for k in range(g.randint(3, 4)):
        u = (k + 0.5) / 4 - 0.5 + g.uniform(-0.08, 0.08)
        ex = x + u * W * 0.7
        ey = layer_y[min(layers - 1, g.randint(0, layers - 1))] + h * 0.05
        limbs.append((ex, ey))
    # trunk: lit half toward the light, a crease line
    lean = g.uniform(-0.06, 0.06) * h
    s.p(path([(x - tw * 1.3, y + 1), (x - tw * 0.8 + lean, fy), (x + tw * 0.8 + lean, fy), (x + tw * 1.3, y + 1)]), T[2])
    s.p(path([(x + lx * tw * 1.3, y + 1), (x + lx * tw * 0.8 + lean, fy), (x + lean, fy), (x, y + 1)]), T[1] if quiet else T[0])
    for (ex, ey) in limbs:
        lw = tw * (0.85 if bend else 0.55)
        mx, my = (x + lean + ex) / 2 + g.uniform(-6, 6), (fy + ey) / 2 - h * 0.03
        if bend:   # gnarled limbs: they first spread outward, then rise to the crown (Broders' bent trunks)
            mx += (ex - x) * bend
            my += h * bend * 0.4
        s.p(f"M{x + lean - lw:.1f},{fy + 4:.1f} Q{mx - lw:.1f},{my:.1f} {ex - 0.8:.1f},{ey:.1f} L{ex + 0.8:.1f},{ey:.1f} "
            f"Q{mx + lw:.1f},{my:.1f} {x + lean + lw:.1f},{fy + 4:.1f} Z", T[2])
        if (ex - x) * lx < 0:    # sun-side limbs get a lit streak
            s.p(f"M{x + lean - lw * 0.2:.1f},{fy + 2:.1f} Q{mx:.1f},{my - 1:.1f} {ex:.1f},{ey:.1f} "
                f"Q{mx + lw * 0.6:.1f},{my:.1f} {x + lean + lw * 0.5:.1f},{fy + 2:.1f} Z", T[1] if quiet else T[0])
        if bend:   # two short side branches off each limb, forking up toward the plates (no straight sticks)
            for tt in (0.45, 0.7):
                bx_ = (1 - tt) ** 2 * (x + lean) + 2 * (1 - tt) * tt * mx + tt * tt * ex
                by_ = (1 - tt) ** 2 * fy + 2 * (1 - tt) * tt * my + tt * tt * ey
                ox = (ex - x) * 0.18 + (12 if ex >= x else -12)
                tx_, ty_ = bx_ + ox, ey + h * 0.02
                bw = lw * 0.45
                s.p(f"M{bx_ - bw:.1f},{by_:.1f} Q{bx_ + ox * 0.6:.1f},{by_ - (by_ - ty_) * 0.3:.1f} {tx_:.1f},{ty_:.1f} "
                    f"Q{bx_ + ox * 0.6 + bw:.1f},{by_ - (by_ - ty_) * 0.3:.1f} {bx_ + bw:.1f},{by_:.1f} Z", T[2])
    if bend:   # bark: a crease and two knots on the trunk in the deep ink
        s.p(path([(x - tw * 0.1, y + 1), (x - tw * 0.05 + lean * 0.6, (y + fy) / 2), (x + tw * 0.12 + lean, fy + 6),
                  (x + tw * 0.25 + lean, fy + 6), (x + tw * 0.1 + lean * 0.6, (y + fy) / 2), (x + tw * 0.08, y + 1)]), T[3])
    # crown layers, lowest (largest, behind) first? The upper layer sits behind/above; draw upper first so the
    # lower, wider layer overlaps its underside like the photos' stacked plates.
    for i, ly in sorted(enumerate(layer_y), key=lambda q: q[1]):
        lw_ = W * (0.62 + 0.38 * (i / max(1, layers - 1))) * g.uniform(0.88, 1.05)
        if i == 0:
            lw_ = W * g.uniform(0.95, 1.05)
        cx = x + g.uniform(-0.06, 0.06) * W
        th = h * th_k
        n = max(8, int(lw_ / (h * 0.07 * leaf)))
        clusters = []
        for k in range(n):
            u = (k + g.uniform(0.1, 0.9)) / n - 0.5
            edge = 1 - (2 * u) ** 2
            cw = h * leaf * g.uniform(0.09, 0.15)
            cxk = cx + u * lw_
            cyk = ly - th * edge ** 0.5 * g.uniform(0.3, 1.0)
            clusters.append((cxk, cyk, cw, cw * g.uniform(0.32, 0.45), u))
        # deep underside: the clusters shifted down, merged by a flat belly lens
        s.p(smooth_path([(cx - lw_ * 0.5, ly + th * 0.15), (cx - lw_ * 0.3, ly - th * 0.3), (cx + lw_ * 0.3, ly - th * 0.3),
                         (cx + lw_ * 0.5, ly + th * 0.1), (cx + lw_ * 0.25, ly + th * 0.55), (cx - lw_ * 0.25, ly + th * 0.55)]), R[3])
        for (cxk, cyk, cw, ch, u) in clusters:
            j = [g.uniform(0.75, 1.2) for _ in range(6)]
            s.p(path([(cxk - cw * 0.5 * j[0], cyk + ch * 0.45), (cxk - cw * 0.35, cyk - ch * 0.5 * j[1]), (cxk - cw * 0.05, cyk - ch * 0.75 * j[2]),
                      (cxk + cw * 0.3, cyk - ch * 0.6 * j[3]), (cxk + cw * 0.5 * j[4], cyk + ch * 0.3), (cxk, cyk + ch * 0.75 * j[5])]), R[2])
        for (cxk, cyk, cw, ch, u) in clusters:
            sun = u * lx > -0.15
            ink = R[1] if not sun else (R[0] if not quiet and g.random() < 0.75 else R[1])
            if g.random() < 0.85:
                tx = cxk + lx * cw * 0.08
                s.p(path([(tx - cw * 0.38, cyk - ch * 0.05), (tx - cw * 0.18, cyk - ch * 0.62), (tx + cw * 0.15, cyk - ch * 0.7),
                          (tx + cw * 0.36, cyk - ch * 0.25), (tx + cw * 0.05, cyk + ch * 0.1)]), ink)


# ---------------------------------------------------------------- montane forest stand
def forest_crown(s, x, y, r, R, g, lx, emergent=False):
    """A cloud-forest crown: a deep lobed mass with a mid body and a lit cap of 2-4 lobes on the sun side; emergents
    (podocarp, camphor) as 2-3 flat tiers on a visible stem."""
    if emergent:
        s.p(path([(x - r * 0.08, y + r * 0.9), (x - r * 0.05, y - r * 1.6), (x + r * 0.05, y - r * 1.6), (x + r * 0.08, y + r * 0.9)]), R[4])
        for k, (ty, tw) in enumerate([(-1.5, 0.55), (-0.9, 0.8), (-0.25, 1.0)]):
            yy = y + ty * r
            ww = r * tw
            s.p(smooth_path([(x - ww, yy + r * 0.18), (x - ww * 0.5, yy - r * 0.22), (x + ww * 0.4, yy - r * 0.25), (x + ww, yy + r * 0.15),
                             (x, yy + r * 0.3)]), R[3])
            s.p(smooth_path([(x + lx * ww * 0.95, yy + r * 0.1), (x + lx * ww * 0.45, yy - r * 0.22), (x, yy - r * 0.2), (x + lx * ww * 0.2, yy + r * 0.05)]), R[1])
        return
    lobes = []
    for k in range(g.randint(3, 5)):
        a = g.uniform(-2.6, -0.5)
        d = r * g.uniform(0.25, 0.6)
        lobes.append((x + math.cos(a) * d, y + math.sin(a) * d * 0.8, r * g.uniform(0.45, 0.65)))
    for (cx, cy, rr) in lobes:
        s.circle(cx, cy + rr * 0.15, rr, R[3])
    for (cx, cy, rr) in lobes:
        if (cx - x) * lx >= -r * 0.2:
            s.circle(cx + lx * rr * 0.12, cy - rr * 0.1, rr * 0.82, R[2])
    for (cx, cy, rr) in lobes:
        if (cx - x) * lx <= r * 0.1 and cy < y:
            s.circle(cx + lx * rr * 0.25, cy - rr * 0.25, rr * 0.55, R[1])
            if g.random() < 0.4:
                s.circle(cx + lx * rr * 0.4, cy - rr * 0.4, rr * 0.28, R[0])


def montane_stand(s, x0, x1, top_fn, foot_fn, R, seed, lx=-1, r_far=5.0, r_near=10.0, rows=6, gullies=(), clearings=(),
                  gully_lean=0.0):
    """The montane forest belt as a living stand: rows of crowns from the top edge (small, dull, under the cloud
    belt) down to the foot (larger, lit), darker crownless gullies, a few emergents, field clearings left open.
    top_fn/foot_fn(x) -> y."""
    g = random.Random(seed)
    for r in range(rows):
        t = r / max(1, rows - 1)
        rad = r_far + (r_near - r_far) * t
        Rr = [R[2], R[2], R[3], R[4], R[4]] if r == 0 else ([R[1], R[2], R[3], R[4], R[4]] if r < rows // 2 else R)
        x = x0 - g.uniform(0, rad)
        while x < x1 + rad:
            yt, yf = top_fn(x), foot_fn(x)
            y = yt + (yf - yt) * (0.08 + 0.92 * t) + g.uniform(-rad * 0.3, rad * 0.3)
            # gullies lean down the slope (they curve with depth, never vertical stripes); spurs vs hollows by a slow
            # wave: crowns in hollows a tone darker, so the belt is modelled at the large scale too
            yq = top_fn(x)
            in_g = any(a + gully_lean * (y - yq) <= x <= b + gully_lean * (y - yq) * 1.15 for a, b in gullies)
            hollow = math.sin(x / 83.0 + seed) + 0.6 * math.sin(x / 31.0 + seed * 0.3) < -0.7
            in_c = any(a <= x <= b and ya <= y <= yb for a, b, ya, yb in clearings)
            if not in_c and (not in_g or g.random() < 0.25):
                rr = rad * g.uniform(0.7, 1.35) * (0.7 if in_g else 1.0)
                Rh = [Rr[1], Rr[2], Rr[3], Rr[4], Rr[4]] if hollow else Rr
                forest_crown(s, x, y, rr, Rh if not in_g else [R[3], R[3], R[4], R[4], R[4]], g, lx,
                             emergent=(r < rows - 1 and g.random() < 0.035))
            x += rad * g.uniform(1.0, 1.5)
    return g


# ---------------------------------------------------------------- houses
def tin_house(s, x, y, w, P, seed, lx=-1, night=False, roof="tin", wall="mud", lit_win=True, door=True):
    """A Chagga farm house in 3/4 view: a long side wall (facing us, lit or shaded by the light) and a gable end;
    mud-brick or plastered walls with brick courses in the shade tone; a shallow corrugated-iron roof (grey or
    rust) with a lit and a shade plane, corrugation lines, a dark eave shadow; framed dark windows, a door.
    (x, y) = foot of the front corner; w = long side width."""
    g = random.Random(seed)
    Wl = P["mud"] if wall == "mud" else P["plaster"] + [P["plaster"][-1]]
    tin = P["tin"]
    hgt = w * 0.42
    gw = w * 0.42                      # gable end width (foreshortened)
    gs = -lx                           # gable on the shade side? the gable faces the light half the time
    if g.random() < 0.5:
        gs = lx
    dep = gw * 0.35                    # perspective rise of the receding side
    # long wall: from (x, y) to (x + w * d, y - small) where d = -gs (long wall on the other side of the gable)
    d = -gs
    lw = [(x, y), (x + d * w, y - dep * 0.25), (x + d * w, y - dep * 0.25 - hgt), (x, y - hgt)]
    gwall = [(x, y), (x + gs * gw, y - dep), (x + gs * gw, y - dep - hgt), (x + gs * gw * 0.5, y - dep * 0.5 - hgt - gw * 0.42), (x, y - hgt)]
    long_lit = (d * lx) < 0          # long wall faces the light if it extends away from the light... (flat: pick)
    long_ink, gable_ink = (Wl[0], Wl[1]) if long_lit else (Wl[1], Wl[2])
    # contact shadow
    s.p(path([(x - gs * 4, y + 2), (x + d * w + d * 4, y + 1), (x + d * w - lx * w * 0.15, y + 5), (x - lx * w * 0.1, y + 6)]), P["grass"][3] if not night else P["grass"][3])
    s.p(path(lw), long_ink)
    s.p(path(gwall), gable_ink)
    if wall == "mud":   # brick courses on the walls: short broken lines in the shade tone
        for k in range(1, 4):
            yy = y - hgt * k / 4
            for j in range(3):
                u0, u1 = j / 3 + 0.04, (j + 1) / 3 - 0.08
                if g.random() < 0.7:
                    p0 = (x + d * w * u0, yy - dep * 0.25 * u0)
                    p1 = (x + d * w * u1, yy - dep * 0.25 * u1)
                    s.p(path([p0, p1, (p1[0], p1[1] + 1.0), (p0[0], p0[1] + 1.0)]), Wl[2])
    # windows and door on the long wall (framed)
    wins = [0.22, 0.62] if w > 28 else [0.5]
    for u in wins:
        wx = x + d * w * u
        wy = y - dep * 0.25 * u - hgt * 0.72
        ww_, wh_ = max(2.2, w * 0.1), max(2.2, hgt * 0.3)
        s.p(path([(wx - 0.8, wy - 0.8), (wx + d * (ww_ + 1.6), wy - 0.8 - dep * 0.01), (wx + d * (ww_ + 1.6), wy + wh_ + 0.8), (wx - 0.8 * d, wy + wh_ + 0.8)]),
            P["plaster"][0] if not night else P["plaster"][1])
        s.p(path([(wx, wy), (wx + d * ww_, wy), (wx + d * ww_, wy + wh_), (wx, wy + wh_)]),
            P["winlit"] if (night and lit_win and g.random() < 0.75) else P["win"])
    if door:
        u = 0.42 if len(wins) > 1 else 0.2
        dx_ = x + d * w * u
        dy_ = y - dep * 0.25 * u
        s.p(path([(dx_, dy_), (dx_ + d * w * 0.12, dy_), (dx_ + d * w * 0.12, dy_ - hgt * 0.62), (dx_, dy_ - hgt * 0.62)]), Wl[3])
    # roof: hipped-gable, shallow; two planes (front plane over the long wall, small plane over the gable)
    ov = w * 0.06
    rh = gw * 0.42
    ridge_a = (x + gs * gw * 0.5, y - dep * 0.5 - hgt - rh)
    ridge_b = (ridge_a[0] + d * w, ridge_a[1] - dep * 0.25)
    eave_a = (x - gs * ov, y - hgt + ov * 0.5)
    eave_b = (x + d * (w + ov), y - dep * 0.25 - hgt + ov * 0.5)
    if roof == "tin":
        r_lit, r_sh = (tin[0], tin[1]) if g.random() < 0.6 else (tin[2], tin[3])
    else:
        r_lit, r_sh = P["thatch"][0], P["thatch"][2]
    front = [eave_a, eave_b, (ridge_b[0] + d * ov, ridge_b[1]), (ridge_a[0] - d * ov * 0.3, ridge_a[1])]
    s.p(path([(eave_a[0], eave_a[1] + 2.2), (eave_b[0], eave_b[1] + 2.2), eave_b, eave_a]), Wl[3])   # eave shadow
    s.p(path(front), r_lit if long_lit else r_sh)
    # corrugation: fine lines in the roof's shade tone running down the slope
    n = max(4, int(w / 5))
    for k in range(1, n):
        u = k / n
        p0 = (eave_a[0] + (eave_b[0] - eave_a[0]) * u, eave_a[1] + (eave_b[1] - eave_a[1]) * u)
        p1 = (ridge_a[0] + (ridge_b[0] - ridge_a[0]) * u, ridge_a[1] + (ridge_b[1] - ridge_a[1]) * u)
        lw_ = 0.45 if w < 40 else 0.7
        s.p(path([(p0[0] - lw_, p0[1]), (p1[0] - lw_, p1[1]), (p1[0] + lw_, p1[1]), (p0[0] + lw_, p0[1])]), r_sh if long_lit else tin[4])
    # gable-end roof plane (the overhang over the gable triangle)
    gp = [(x + gs * gw * 0.5 - d * ov * 0.3, y - dep * 0.5 - hgt - rh), (x - gs * ov, y - hgt + ov * 0.5),
          (x + gs * (gw + ov * 0.6), y - dep - hgt + ov * 0.4)]
    s.p(path(gp), r_sh if long_lit else r_lit)
    # ridge cap
    s.p(path([(ridge_a[0], ridge_a[1] - 0.8), (ridge_b[0], ridge_b[1] - 0.8), (ridge_b[0], ridge_b[1] + 0.8), (ridge_a[0], ridge_a[1] + 0.8)]), tin[4])
    return (ridge_a[0] + d * w * 0.7, ridge_b[1])


def round_hut(s, x, y, r, P, seed, lx=-1, night=False, lit_door=False):
    """A round Chagga/Maasai hut: a mud wall drum (lit side, shade side, a dark door), a conical thatch roof in
    layered courses (lit plane, shade plane, course lines), a deep eave shadow, a pole finial."""
    g = random.Random(seed)
    M, T = P["mud"], P["thatch"]
    hw = r * 0.62
    s.p(smooth_path([(x - r * 1.1, y + 1.5), (x, y - 1.5), (x - lx * r * 1.6, y + 1.5), (x - lx * r, y + 4), (x, y + 4)]), P["grass"][3])
    s.p(f"M{x - r},{y - hw} L{x + r},{y - hw} L{x + r},{y} Q{x},{y + r * 0.22} {x - r},{y} Z", M[1])
    s.p(f"M{x + lx * r},{y - hw} L{x + lx * r * 0.2},{y - hw} L{x + lx * r * 0.2},{y + r * 0.2} Q{x + lx * r * 0.7},{y + r * 0.15} {x + lx * r},{y} Z", M[0])
    s.p(f"M{x - lx * r},{y - hw} L{x - lx * r * 0.55},{y - hw} L{x - lx * r * 0.55},{y + r * 0.13} Q{x - lx * r * 0.8},{y + r * 0.08} {x - lx * r},{y} Z", M[2])
    dw = r * 0.32
    s.p(path([(x - dw * 0.5, y + r * 0.18), (x - dw * 0.5, y - hw * 0.72), (x + dw * 0.5, y - hw * 0.72), (x + dw * 0.5, y + r * 0.18)]),
        P["winlit"] if lit_door else M[3])
    # roof: cone with an overhanging eave
    ey = y - hw + r * 0.08
    ap = (x + g.uniform(-0.04, 0.04) * r, ey - r * 1.15)
    eave = [(x - r * 1.22, ey), (x - r * 0.6, ey + r * 0.16), (x + r * 0.6, ey + r * 0.16), (x + r * 1.22, ey)]
    s.p(path([(x - r * 1.1, ey - 0.5), (x + r * 1.1, ey - 0.5), (x + r * 1.0, ey + r * 0.28), (x - r * 1.0, ey + r * 0.28)]), M[3])  # eave shadow on the wall
    s.p(path([ap] + eave), T[1])
    s.p(path([ap, (x + lx * r * 1.22, ey), (x + lx * r * 0.6, ey + r * 0.16), (x + lx * r * 0.1, ey + r * 0.18)]), T[0])
    s.p(path([ap, (x - lx * r * 1.22, ey), (x - lx * r * 0.6, ey + r * 0.16), (x - lx * r * 0.45, ey + r * 0.17)]), T[2])
    # thatch courses: 3 ragged steps across the cone
    for k in (0.38, 0.62, 0.84):
        yy = ap[1] + (ey - ap[1]) * k
        hw2 = r * 1.22 * k
        pts = []
        m = 7
        for j in range(m + 1):
            u = j / m
            xx = x - hw2 + 2 * hw2 * u
            pts.append((xx, yy + r * 0.16 * k * math.sin(math.pi * u) + (1.2 if j % 2 else 0)))
        s.p(path(pts + [(px, py - 1.3) for px, py in pts[::-1]]), T[3] if k > 0.5 else T[2])
    s.p(path([(ap[0] - 0.8, ap[1] + 2), (ap[0] - 0.5, ap[1] - r * 0.25), (ap[0] + 0.5, ap[1] - r * 0.25), (ap[0] + 0.8, ap[1] + 2)]), T[3])
    return ap


# ---------------------------------------------------------------- people
def person(s, x, y, h, P, seed, lx=-1, kind="kanga", facing=1, load=None):
    """A figure in flat shapes (bigger than true is fine): a kanga-wrapped woman with a load on her head, or a man
    in a shuka with a staff / a farmer with a hoe; lit half on the sun side, contact shadow."""
    g = random.Random(seed)
    u = h / 30.0
    sk = P["skin"]
    cl = P["cloth"]
    c1 = cl[g.choice([0, 1, 2, 3])] if kind != "shuka" else cl[0]
    c2 = mix(c1, "#1a1020", 0.35)
    s.p(path([(x - 3 * u, y + 0.5), (x - lx * 12 * u, y + 1.2), (x - lx * 10 * u, y + 2.8), (x - 2 * u, y + 2.6)]), P["grass"][3])
    st = g.uniform(0.6, 1.0)
    s.p(path([(x - 1.5 * u, y - 9 * u), (x + 0.2 * u, y - 9 * u), (x - 2.6 * u * st * facing, y), (x - 4.2 * u * st * facing, y)]), sk[1])
    s.p(path([(x - 0.2 * u, y - 9 * u), (x + 1.6 * u, y - 9 * u), (x + 3.6 * u * st * facing, y), (x + 2.0 * u * st * facing, y)]), sk[0])
    body = [(x - 4.0 * u, y - 8 * u), (x - 3.0 * u, y - 22 * u), (x + 3.0 * u, y - 22 * u), (x + 4.2 * u, y - 8 * u)]
    s.p(path(body), c2)
    s.p(path([(x, y - 22 * u), (x + lx * 3.0 * u, y - 22 * u), (x + lx * 4.1 * u, y - 8 * u), (x, y - 8 * u)]), c1)
    # a kanga border band
    s.p(path([(x - 4.0 * u, y - 10 * u), (x + 4.2 * u, y - 10 * u), (x + 4.1 * u, y - 8.2 * u), (x - 4.0 * u, y - 8.2 * u)]), cl[4] if kind == "kanga" else c2)
    s.circle(x + facing * 0.4 * u, y - 25 * u, 2.7 * u, sk[0])
    s.circle(x + facing * 0.4 * u - lx * 0.9 * u, y - 25.4 * u, 1.6 * u, sk[1])
    if kind == "kanga" and load:
        # a basket / bundle of bananas on the head
        s.p(smooth_path([(x - 4.5 * u, y - 27 * u), (x - 3.5 * u, y - 31 * u), (x + 3.8 * u, y - 31.5 * u), (x + 4.6 * u, y - 27.3 * u)]), load[0])
        s.p(path([(x - 4.5 * u, y - 27 * u), (x + 4.6 * u, y - 27.3 * u), (x + 4.2 * u, y - 28.5 * u), (x - 4.2 * u, y - 28.4 * u)]), load[1])
    if kind in ("shuka", "hoe"):
        sx_ = x + facing * 5.5 * u
        top = (sx_ + facing * 1.5 * u, y - 30 * u)
        s.p(path([(sx_ - 0.7, y + 0.5), (top[0] - 0.7, top[1]), (top[0] + 0.7, top[1]), (sx_ + 0.7, y + 0.5)]), P["trunk"][2])
        if kind == "hoe":
            s.p(path([(top[0] - 0.5, top[1]), (top[0] + facing * 4 * u, top[1] + 2.5 * u), (top[0] + facing * 3.4 * u, top[1] + 4 * u)]), P["stone"][2])


# ---------------------------------------------------------------- ground
def ribbon(s, pts, w0, w1, ink):
    n = len(pts)
    left, right = [], []
    for k, (px, py) in enumerate(pts):
        a = pts[max(0, k - 1)]
        b = pts[min(n - 1, k + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dy) or 1.0
        ww = (w0 + (w1 - w0) * k / (n - 1)) / 2
        left.append((px - dy / dl * ww, py + dx / dl * ww))
        right.append((px + dy / dl * ww, py - dx / dl * ww))
    s.p(smooth_path(left + right[::-1]), ink)


def earth_road(s, pts, w0, w1, E, seed):
    """A red laterite road: a shade-edged ribbon, a paler crown, two darker wheel ruts that break and rejoin."""
    g = random.Random(seed)
    ribbon(s, pts, w0 * 1.18, w1 * 1.18, E[2])
    ribbon(s, pts, w0, w1, E[0])
    ribbon(s, [(x, y - 0.3) for x, y in pts], w0 * 0.42, w1 * 0.42, E[3])
    for off in (-0.28, 0.28):
        segs = []
        cur = []
        for k, (x, y) in enumerate(pts):
            if g.random() < 0.8:
                cur.append((x, y + off * (w0 + (w1 - w0) * k / (len(pts) - 1))))
            elif len(cur) > 1:
                segs.append(cur)
                cur = []
        if len(cur) > 1:
            segs.append(cur)
        for sg in segs:
            k0 = pts.index(min(pts, key=lambda p: abs(p[0] - sg[0][0])))
            wq = max(0.8, (w0 + (w1 - w0) * k0 / (len(pts) - 1)) * 0.09)
            ribbon(s, sg, wq, wq, E[1])


def field_patch(s, quad, rows, inks, seed, row_ink=None, furrow=0.3):
    """A field in perspective: quad = far-left, far-right, near-right, near-left; filled in inks[0] and crossed by
    `rows` crop rows (lines from the far edge to the near edge, converging with distance) in row_ink."""
    g = random.Random(seed)
    fl, fr, nr, nl = quad
    s.p(path([fl, fr, nr, nl]), inks[0])
    if row_ink:
        for k in range(rows):
            u0 = (k + 0.5 - furrow / 2) / rows
            u1 = (k + 0.5 + furrow / 2) / rows
            a0 = (fl[0] + (fr[0] - fl[0]) * u0, fl[1] + (fr[1] - fl[1]) * u0)
            a1 = (fl[0] + (fr[0] - fl[0]) * u1, fl[1] + (fr[1] - fl[1]) * u1)
            b0 = (nl[0] + (nr[0] - nl[0]) * u0, nl[1] + (nr[1] - nl[1]) * u0)
            b1 = (nl[0] + (nr[0] - nl[0]) * u1, nl[1] + (nr[1] - nl[1]) * u1)
            s.p(path([a0, a1, b1, b0]), row_ink)


def grass_tuft(s, x, y, h, G, seed, lx=-1):
    """Dry savanna grass: 4-7 long blades leaning with the wind, a seed head on the tallest, lit blades sun side."""
    g = random.Random(seed)
    n = g.randint(4, 7)
    for i in range(n):
        u = (i + 0.5) / n - 0.5
        a = u * 0.9 + 0.25 + g.uniform(-0.12, 0.12)
        bh = h * g.uniform(0.6, 1.0) * (1 - abs(u) * 0.35)
        bw = max(1.4, h * 0.11) * g.uniform(0.8, 1.1)
        bx = x + u * h * 0.35
        tx, ty = bx + math.sin(a) * bh, y - math.cos(a) * bh
        ink = G[0] if (u * lx) <= 0.05 and g.random() < 0.8 else G[2]
        s.p(path([(bx - bw / 2, y), (tx, ty), (bx + bw / 2, y)]), ink)


def stone(s, x, y, w, St, seed, lx=-1, shadow=None):
    """A small laterite/lava stone: lit top plane, shade side, a crack, contact shadow."""
    g = random.Random(seed)
    h = w * g.uniform(0.45, 0.65)
    if shadow:
        s.p(smooth_path([(x - w * 0.5, y + 1), (x - lx * w * 0.2, y - 1), (x - lx * w * 0.9, y + 1.5), (x - lx * w * 0.4, y + 3)]), shadow)
    s.p(path([(x - w / 2, y + 1), (x - w * 0.42, y - h * 0.6), (x - w * 0.1, y - h), (x + w * 0.3, y - h * 0.9), (x + w / 2, y - h * 0.3), (x + w * 0.45, y + 1)]), St[1])
    s.p(path([(x - lx * w * 0.05, y - h * 0.55), (x - lx * w * 0.32, y - h * 0.92), (x - lx * w * 0.5, y - h * 0.3), (x - lx * w * 0.45, y + 1), (x, y + 1)]), St[2])
    s.p(path([(x + lx * w * 0.42, y - h * 0.6), (x + lx * w * 0.1, y - h), (x - lx * w * 0.3, y - h * 0.9), (x - lx * w * 0.05, y - h * 0.55)]), St[0])


def termite_mound(s, x, y, h, E, seed, lx=-1, shadow=None):
    """A red termite mound: a tall lumpy spire with 1-2 side turrets, lit flank, shade flank, a few vent pits."""
    g = random.Random(seed)
    w = h * 0.55
    if shadow:
        s.p(smooth_path([(x - w * 0.5, y + 1), (x - lx * w * 0.3, y - 1), (x - lx * w * 1.6, y + 2), (x - lx * w * 0.8, y + 4)]), shadow)
    pts = [(x - w * 0.5, y + 1), (x - w * 0.42, y - h * 0.35), (x - w * 0.22, y - h * 0.55), (x - w * 0.18, y - h * 0.8),
           (x - w * 0.05, y - h), (x + w * 0.1, y - h * 0.92), (x + w * 0.16, y - h * 0.6), (x + w * 0.32, y - h * 0.62),
           (x + w * 0.36, y - h * 0.4), (x + w * 0.5, y + 1)]
    s.p(smooth_path(pts), E[1])
    s.p(smooth_path([(x + lx * w * 0.5, y + 1), (x + lx * w * 0.42, y - h * 0.35), (x + lx * w * 0.2, y - h * 0.6),
                     (x + lx * w * 0.08, y - h * 0.97), (x, y - h * 0.5), (x - lx * w * 0.05, y + 1)]), E[0] if lx < 0 else E[2])
    for _ in range(3):
        vx, vy = x + g.uniform(-0.25, 0.25) * w, y - g.uniform(0.2, 0.7) * h
        s.p(path([(vx - 1.2, vy), (vx, vy - 1.6), (vx + 1.2, vy), (vx, vy + 1.2)]), E[2])


def walker_seated(s, x, y, h, coat, coat_shade, dark, skin, seed, ground_shade, staff, facing=1, L=-1, pack=None, hat=None):
    """kit_posters.hiker re-drawn so it sits on the ground (review-c2: the black bar shadows looked pasted/offset):
    a soft contact shadow in the ground's own shade ink that starts under both feet and fades away from the light,
    a thinner alpenstock in a wood ink instead of a black post. Same figure otherwise. (x, y) = feet."""
    g = random.Random(seed)
    u = h / 34.0
    f = facing
    st = g.uniform(0.6, 1.0)
    s.p(smooth_path([(x - 6.0 * u, y + 0.6), (x - 2 * u, y - 0.6), (x - L * 11 * u, y + 0.4), (x - L * 9 * u, y + 2.2),
                     (x - 1 * u, y + 2.4)]), ground_shade)
    s.p(path([(x - 1.8 * u, y - 14 * u), (x + 0.4 * u, y - 14 * u), (x - 3.5 * u * st * f, y), (x - 5.6 * u * st * f, y)]), dark)
    s.p(path([(x - 0.4 * u, y - 14 * u), (x + 2.0 * u, y - 14 * u), (x + 4.6 * u * st * f, y), (x + 2.6 * u * st * f, y)]), coat_shade)
    body = [(x - 4.2 * u, y - 13 * u), (x - 3.4 * u, y - 25 * u), (x + 3.4 * u, y - 25 * u), (x + 4.4 * u, y - 13 * u)]
    s.p(path(body), coat_shade)
    half = [(x, y - 25 * u), ((-3.4 * u if L < 0 else 3.4 * u) + x, y - 25 * u), ((-4.2 * u if L < 0 else 4.4 * u) + x, y - 13 * u), (x, y - 13 * u)]
    s.p(path(half), coat)
    s.rect(x - 4.2 * u, y - 17 * u, 8.6 * u, 1.8 * u, dark)
    bx = x - f * 6.2 * u
    s.p(smooth_path([(bx - 2.6 * u, y - 15 * u), (bx - 3.0 * u, y - 22 * u), (bx + 2.6 * u, y - 24 * u), (bx + 3.0 * u, y - 15.5 * u)]), pack or dark)
    s.circle(x + f * 0.6 * u, y - 28 * u, 2.9 * u, skin)
    s.p(path([(x - 4.4 * u + f * 0.6 * u, y - 29.2 * u), (x + 5.0 * u + f * 0.6 * u, y - 29.2 * u), (x + 3.0 * u + f * 0.6 * u, y - 31 * u),
              (x + 2.0 * u + f * 0.6 * u, y - 34 * u), (x - 2.2 * u + f * 0.6 * u, y - 34 * u), (x - 2.8 * u + f * 0.6 * u, y - 31 * u)]), hat or dark)
    sx_ = x + f * 6.5 * u
    s.p(path([(sx_ - 0.55, y + 0.3), (sx_ + f * 2 * u - 0.5, y - 26 * u), (sx_ + f * 2 * u + 0.5, y - 26 * u), (sx_ + 0.55, y + 0.3)]), staff)


# ---------------------------------------------------------------- g-details-a c4: the near savanna articulated
def _drift(s, x, y, w, h, ink, seed):
    """A grass drift: a long low lens with a ragged, tufted top edge and a flat-ish foot (poster grass masses)."""
    g = random.Random(seed)
    top, bot = [], []
    # a fringe of blade tips along the top (grass, not a smooth lens): tips every few units, valleys between
    n = max(8, int(w / max(3.0, h * 0.45)))
    for k in range(n + 1):
        t = k / n
        env = math.sin(math.pi * t) ** 0.6
        hh = h * env * (g.uniform(0.75, 1.0) if k % 2 == 0 else g.uniform(0.35, 0.6))
        top.append((x - w / 2 + w * t + g.uniform(-0.3, 0.3) * w / n + (h * 0.25 if k % 2 == 0 else 0), y - hh))
    m = max(6, int(w / 9))
    for k in range(m + 1):
        t = k / m
        bot.append((x - w / 2 + w * t, y + h * 0.12 * math.sin(math.pi * t) + g.uniform(-1.2, 1.2) * min(1.0, h / 8)))
    s.p(path(top + bot[::-1]), ink)


def wildebeest(s, x, y, sz, ink, lit, seed, facing=1, graze=False):
    """A far wildebeest/zebra-sized grazer as the posters draw herds: dark body, humped shoulders, head down, 4 legs."""
    g = random.Random(seed)
    f = facing
    bl, bh = sz, sz * 0.42
    ly = y - sz * 0.42
    for lxo in (-0.38, -0.22, 0.24, 0.4):
        lx_ = x + f * lxo * bl + g.uniform(-0.4, 0.4)
        s.p(path([(lx_ - sz * 0.05, ly), (lx_ + sz * 0.05, ly), (lx_ + sz * 0.03, y), (lx_ - sz * 0.03, y)]), ink)
    s.p(smooth_path([(x - f * bl * 0.5, ly - bh * 0.2), (x - f * bl * 0.3, ly - bh * 0.9), (x + f * bl * 0.25, ly - bh * 1.15),
                     (x + f * bl * 0.45, ly - bh * 0.6), (x + f * bl * 0.4, ly + bh * 0.05), (x - f * bl * 0.45, ly + bh * 0.05)]), ink)
    hy = ly + (bh * 0.4 if graze else -bh * 0.6)
    s.p(path([(x + f * bl * 0.38, ly - bh * 0.9), (x + f * bl * 0.62, hy - sz * 0.06), (x + f * bl * 0.66, hy + sz * 0.1),
              (x + f * bl * 0.4, ly - bh * 0.2)]), ink)
    s.p(path([(x - f * bl * 0.3, ly - bh * 0.85), (x + f * bl * 0.25, ly - bh * 1.12), (x + f * bl * 0.1, ly - bh * 0.85)]), lit)


def savanna_ground(s, P, G, E, St, lx, calm, seed=4, horizon=730, foot=1025, night=False):
    """The dry-season plain as a designed ground: grass drifts in three tones (pale lit, straw, olive) in perspective
    rows with a shade lip, worn footpaths, bare red-earth patches, stones with shadows and termite mounds of
    different sizes. `calm(x, y)` is True where the calm foot must stay open (nothing is drawn there)."""
    g = random.Random(seed)
    tones = [mix(G[0], "#fff4cc", 0.25), mix(G[1], G[2], 0.25), mix(G[2], "#6f7a3a", 0.5)]
    if night:   # moonlit: drifts only a step off the plain (pale and olive drifts glowed at night)
        tones = [mix(P["plain"], "#8a88c0", 0.5), mix(P["plain"], "#1c1a40", 0.6), mix(P["plain"], "#8a88c0", 0.5)]
    # drifts: far ones thin and short, near ones long and tall; never in the calm strip
    for k in range(110):
        y = horizon + 14 + (foot - horizon - 20) * (g.random() ** 1.25)
        d = (y - horizon) / (foot - horizon)
        w = (50 + 380 * d) * g.uniform(0.5, 1.3)
        h = (3.5 + 30 * d) * g.uniform(0.6, 1.3)
        x = g.uniform(-60, 1660)
        if calm(x - w / 2, y) or calm(x + w / 2, y) or calm(x, y):
            continue
        ink = tones[g.choices([0, 1, 2], [3, 4, 2])[0]]
        _drift(s, x + lx * w * 0.04, y + h * 0.22, w * 1.02, h * 0.5, mix(P["plain2"], G[3], 0.4), g.randint(0, 99999))
        _drift(s, x, y, w, h, ink, g.randint(0, 99999))
    # bare red-earth scrapes (game wallows, cattle paths' ends)
    for k in range(9):
        y = horizon + 30 + (foot - horizon - 140) * g.random()
        d = (y - horizon) / (foot - horizon)
        x = g.uniform(0, 1600)
        w = (40 + 200 * d) * g.uniform(0.6, 1.2)
        if calm(x - w / 2, y) or calm(x + w / 2, y):
            continue
        _drift(s, x, y, w, 3 + 10 * d, mix(E[3], P["plain"], 0.55), g.randint(0, 99999))
    return g
