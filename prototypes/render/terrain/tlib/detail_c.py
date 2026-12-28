"""detail_c: a fresh detail library for the terrain posters (Track T, builder C, 2026-12-28 pm).

Every item is drawn straight onto the 2x canvas (the ss=2 app render) with PIL polygons and is LANCZOS-downsampled
with the land, so edges are crisp and vector-like, never pixel blocks. Rules kept by every item:
- an irregular silhouette built from many sub-shapes (jittered polygons, lobes, tiers), never one primitive;
- 3-5 tones from one ramp (shade, mid, lit, accent): lights warm, shadows cool; lit on the sun side `lit`
  (-1 = light from the left, +1 = from the right);
- a contact or cast shadow that seats it on the ground;
- a night variant: `Inks(night=True)` maps every ramp into the moonlit indigo family, keeps the tone order and
  gives the sun side a pale moonlit edge; windows are lit warm (60-80 %).
Smallest mark: 3x3 app px (6 canvas px); strokes >= 2 app px (4 canvas px).
"""
import math

import numpy as np
from PIL import ImageDraw

S_MIN = 6.0          # smallest mark in canvas px (3 app px at ss=2)


def mix(c, d, t):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c, d))


def luma(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


# ---------------------------------------------------------------------------------------------- inks
DAY = dict(
    turf=[(40, 70, 38), (66, 102, 46), (98, 138, 58), (146, 172, 84)],
    turf_dry=[(92, 92, 56), (132, 124, 70), (174, 162, 96)],
    rock=[(66, 70, 78), (102, 104, 106), (142, 142, 136), (186, 182, 166)],
    serp=[(40, 50, 50), (62, 72, 66), (92, 100, 86), (128, 132, 110)],       # Riffelhorn serpentinite
    lichen=[(176, 150, 70), (206, 184, 96)], rust=(146, 90, 58),
    juniper=[(28, 54, 46), (42, 76, 52), (70, 104, 58), (104, 132, 66)],
    rose=[(196, 54, 92), (232, 110, 140)],
    arolla=[(22, 44, 40), (32, 64, 48), (54, 90, 56), (88, 120, 66)],
    larch=[(46, 78, 44), (74, 112, 50), (118, 150, 66), (168, 184, 92)],
    trunk=[(44, 32, 30), (74, 52, 40), (108, 80, 58)],
    wood=[(46, 30, 28), (78, 48, 34), (112, 72, 46), (150, 104, 66)],
    stone=[(150, 152, 160), (198, 196, 190), (232, 228, 216), (248, 244, 232)],
    slab=[(70, 72, 84), (104, 104, 112), (140, 138, 140), (176, 172, 168)],
    chapel=[(176, 178, 190), (222, 220, 214), (246, 242, 232)],
    window=(36, 30, 34), frame=(224, 216, 198), geranium=(204, 50, 46), flag=(214, 40, 40),
    wool=[(150, 146, 140), (200, 196, 184), (236, 232, 220), (252, 250, 242)], black=(32, 28, 32),
    jacket=[(176, 44, 40), (52, 82, 150), (226, 170, 40)], skin=(214, 168, 136), pack=(60, 58, 62),
    cotton=[(196, 200, 206), (240, 240, 234), (254, 254, 250)], stem=[(96, 100, 58), (132, 130, 72)],
    yellow=[(214, 170, 40), (246, 212, 70)], gentian=[(40, 64, 170), (70, 104, 214)], pink=(222, 120, 168),
    path=[(150, 132, 102), (186, 170, 136), (210, 196, 162)],
    shadow_k=0.62, shadow_tint=(40, 50, 90),
)

NIGHT_LO, NIGHT_HI = (16, 18, 44), (132, 138, 200)
MOON_EDGE = (176, 184, 232)
WINDOW_LIT = (255, 206, 128)
WINDOW_GLOW = (110, 84, 92)


def nightify(c):
    """Day ink -> moonlit indigo: keep the value order, compress into the night range, push hue to indigo."""
    l = (luma(c) / 255.0) ** 0.9
    base = mix(NIGHT_LO, NIGHT_HI, l * 0.85)
    return mix(base, mix(c, NIGHT_LO, 0.55), 0.22)


class Inks:
    def __init__(self, night=False, haze=None):
        self.night = night
        self.haze = haze

    def ramp(self, name):
        r = DAY[name]
        if not self.night:
            return list(r)
        out = [nightify(c) for c in r]
        out[-1] = mix(out[-1], MOON_EDGE, 0.45)        # the moon side keeps a pale moonlit edge
        return out

    def ink(self, name):
        c = DAY[name]
        return nightify(c) if self.night else c

    def at(self, c, t):
        """Haze an ink by aerial depth t (0 near .. 1 far)."""
        if not self.haze or t <= 0:
            return c
        return mix(c, self.haze, min(0.7, t))


def hazed(inks, ramp, t):
    return [inks.at(c, t) for c in ramp]


# ---------------------------------------------------------------------------------------------- shapes
def blob(cx, cy, rx, ry, n, rng, jit=0.2, flat=None, a0=None):
    """Irregular closed outline around an ellipse (radial jitter); `flat` clamps y (a seated base)."""
    a0 = rng.uniform(0, 2 * math.pi) if a0 is None else a0
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + rng.uniform(-0.25, 0.25) * 2 * math.pi / n
        r = 1 + rng.uniform(-jit, jit)
        x, y = cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)
        if flat is not None:
            y = min(y, flat)
        pts.append((x, y))
    return pts


def poly(dr, pts, fill):
    if len(pts) >= 3:
        dr.polygon([(float(x), float(y)) for x, y in pts], fill=tuple(fill))


def band(dr, p0, p1, w, fill):
    """A stroke as a polygon (no hairlines: w >= 4 canvas px)."""
    w = max(4.0, w)
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    poly(dr, [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], fill)


def taper(dr, p0, p1, w0, w1, fill):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    poly(dr, [(x0 + nx * w0 / 2, y0 + ny * w0 / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2),
              (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (x0 - nx * w0 / 2, y0 - ny * w0 / 2)], fill)


def ground_shadow(dr, x, y, w, ground, lit, k=None, h=None):
    """Contact shadow: a flat ragged lens on the ground, thrown away from the light, in a cool dark of the ground."""
    k = DAY["shadow_k"] if k is None else k
    col = mix(tuple(int(c * k) for c in ground), DAY["shadow_tint"], 0.18)
    rng = np.random.default_rng(int(x * 7 + y * 13) & 0xFFFF)
    hh = max(S_MIN * 0.5, (h or w * 0.16))
    poly(dr, blob(x - lit * w * 0.22, y - hh * 0.15, w * 0.62, hh, 10, rng, 0.12), col)


def _arc(pts, cx, cy, a_from, a_to):
    """Outline vertices whose angle about (cx, cy) lies in [a_from, a_to] (radians, may wrap)."""
    out = []
    for x, y in pts:
        a = math.atan2(y - cy, x - cx)
        d = (a - a_from) % (2 * math.pi)
        if d <= (a_to - a_from) % (2 * math.pi):
            out.append((d, (x, y)))
    out.sort()
    return [p for _, p in out]


# ---------------------------------------------------------------------------------------------- ground
def tuft(dr, x, y, s, ramp, rng, lit=-1):
    """Grass tuft: a fan of 5-9 tapered blades in 2-3 tones (darker inner blades, lit blades on the sun side)."""
    n = int(rng.integers(5, 10))
    for i in range(n):
        t = (i + 0.5) / n - 0.5
        ang = -math.pi / 2 + t * 1.6 + rng.uniform(-0.15, 0.15)
        L = s * rng.uniform(0.55, 1.0) * (1 - abs(t) * 0.6)
        tip = (x + math.cos(ang) * L, y + math.sin(ang) * L)
        side = t * -lit
        c = ramp[2] if side > 0.12 else (ramp[0] if abs(t) < 0.15 else ramp[1])
        w = max(S_MIN * 0.7, s * 0.16)
        poly(dr, [(x - w / 2 + t * w, y), tip, (x + w / 2 + t * w, y)], c)


def turf_patch(dr, x, y, w, ramp, rng):
    """Far/middle turf texture: a low flat clump of 2 tones (a darker underside, a lit crown), no speckle."""
    h = max(S_MIN, w * 0.32)
    poly(dr, blob(x, y - h * 0.4, w / 2, h / 2, 7, rng, 0.18, flat=y), ramp[0])
    if w * 0.36 >= S_MIN * 1.2:                     # the lit crown only where it stays >= 3 app px (no speckle)
        poly(dr, blob(x - w * 0.08, y - h * 0.62, w * 0.36, h * 0.3, 6, rng, 0.2), ramp[1])


def flower_drift(dr, x, y, s, cols, rng, n=6):
    """Meadow flowers as a drift of tiny marks (>= 3 app px), each with a darker underside."""
    for _ in range(n):
        fx, fy = x + rng.normal(0, s), y + rng.normal(0, s * 0.3)
        r = max(S_MIN * 0.8, s * 0.12)
        poly(dr, blob(fx, fy + r * 0.3, r, r * 0.8, 6, rng, 0.15), cols[0])
        poly(dr, blob(fx - r * 0.2, fy, r * 0.75, r * 0.6, 6, rng, 0.15), cols[1])


def cottongrass(dr, x, y, s, inks, rng, lit=-1, n=None):
    """Scheuchzer's cotton grass: a clump of thin stems (>= 2 app px) with white heads, each head a woolly blob of
    3-4 lobes, the lit lobes on the sun side and a cool shaded underside."""
    cot, stem = inks.ramp("cotton"), inks.ramp("stem")
    n = n or int(rng.integers(3, 7))
    for i in range(n):
        hx = x + rng.normal(0, s * 0.35)
        hh = s * rng.uniform(0.7, 1.15)
        top = (hx + rng.normal(0, s * 0.08), y - hh)
        band(dr, (hx, y), top, max(4.0, s * 0.045), stem[i % 2])
        r = max(S_MIN * 0.6, s * rng.uniform(0.1, 0.15))
        poly(dr, blob(top[0], top[1] + r * 0.2, r * 1.1, r, 8, rng, 0.25), cot[0])
        poly(dr, blob(top[0] + lit * r * 0.25, top[1] - r * 0.1, r * 0.8, r * 0.7, 7, rng, 0.25), cot[1])
        poly(dr, blob(top[0] + lit * r * 0.45, top[1] - r * 0.3, r * 0.4, r * 0.35, 6, rng, 0.2), cot[2])


def scree(dr, x, y, w, inks, ramp, rng, n=8, lit=-1, ground=None):
    """Scree: a scatter of small angular stones graded in size (bigger lower), each lit plane + shade plane."""
    for i in range(n):
        t = rng.random()
        sx, sy = x + rng.normal(0, w * 0.5), y + (t - 0.5) * w * 0.25
        r = max(S_MIN, w * 0.07 * (0.5 + t))
        stone(dr, sx, sy, r, ramp, rng, lit, ground)


def stone(dr, x, y, r, ramp, rng, lit=-1, ground=None):
    """A small angular stone: 5-7 sided body, a lit facet toward the light, a seat shadow."""
    if ground is not None:
        ground_shadow(dr, x + r * 0.2 * -lit, y, r * 2.2, ground, lit, h=r * 0.35)
    pts = blob(x, y - r * 0.55, r, r * 0.65, int(rng.integers(5, 8)), rng, 0.22, flat=y)
    poly(dr, pts, ramp[1])
    cx, cy = x, y - r * 0.55
    a0 = math.pi * (0.75 if lit < 0 else 1.6)
    arc = _arc(pts, cx, cy, a0, a0 + math.pi * 0.85)
    if arc and r > S_MIN * 1.5:
        poly(dr, arc + [(cx + lit * -r * 0.05, cy + r * 0.05)], ramp[2])
    arc2 = _arc(pts, cx, cy, -0.2 * math.pi if lit < 0 else 0.6 * math.pi,
                0.55 * math.pi if lit < 0 else 1.2 * math.pi)
    if arc2 and r > S_MIN * 2:
        poly(dr, arc2 + [(cx, cy)], ramp[0])


def gneiss_block(dr, x, y, s, inks, rng, lit=-1, ground=None, kind="rock", tufts=None, lichen=True):
    """A rounded-angular gneiss block seated in the turf (cycle 3: the faceted low-poly boulders with straight
    slash strokes read as polygons). Body = a superellipse (rounded corners, nearly flat faces) with a slow
    wobble and a flat seat; a lit top plane following the upper outline; the shade side as a soft crescent on
    the side away from the light; 2-3 foliation bands bending with the form; cracks that run around the form
    (curved, broken); lichen patches; tufts at the foot."""
    ramp = inks.ramp(kind)
    w, h = s, s * rng.uniform(0.55, 0.72)
    if ground is not None:
        ground_shadow(dr, x - lit * w * 0.08, y + h * 0.03, w * 1.4, ground, lit, h=h * 0.16)
    cx, cy = x + rng.uniform(-0.04, 0.04) * w, y - h * 0.5
    th = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    p = rng.uniform(0.7, 0.88)
    wob = 1 + 0.07 * np.sin(th * 2 + rng.uniform(0, 6)) + 0.05 * np.sin(th * 3 + rng.uniform(0, 6)) + \
        0.03 * np.sin(th * 5 + rng.uniform(0, 6))
    shear = rng.uniform(-0.16, 0.16)
    ct, st = np.cos(th), np.sin(th)
    up = np.clip(-st, 0, 1)                                       # 0 at the waist, 1 at the crown
    ox = cx + w / 2 * np.sign(ct) * np.abs(ct) ** p * wob * (1 - 0.18 * up) + shear * w * up
    oy = cy + h / 2 * np.sign(st) * np.abs(st) ** p * wob
    oy = np.minimum(oy, y)
    pts = list(zip(ox.tolist(), oy.tolist()))
    poly(dr, pts, ramp[1])

    def ring(k, dx, dy, a0, a1):
        """Outline arc a0..a1 (radians, 0 = right, pi/2 = down) scaled by k about the centre, shifted."""
        tt = np.linspace(a0, a1, 16)
        c, s_ = np.cos(tt), np.sin(tt)
        wb = 1 + 0.05 * np.sin(tt * 2)
        u_ = np.clip(-s_, 0, 1)
        return list(zip((cx + dx + k * w / 2 * np.sign(c) * np.abs(c) ** p * wb * (1 - 0.18 * u_)
                         + shear * w * u_ * k).tolist(),
                        np.minimum(cy + dy + k * h / 2 * np.sign(s_) * np.abs(s_) ** p * wb, y).tolist()))
    # shade side: a crescent on the side away from the light (lit = -1: the right side is in shade)
    sgn = -lit
    a0, a1 = (-0.45 * math.pi, 0.55 * math.pi) if sgn > 0 else (0.45 * math.pi, 1.45 * math.pi)
    outer = ring(1.0, 0, 0, a0, a1)
    inner = ring(0.78, -sgn * w * 0.06, -h * 0.02, a1, a0)
    poly(dr, outer + inner, ramp[0])
    # lit top plane: the upper outline toward the light, closed by a gently curved lower edge
    t0, t1 = (1.0 * math.pi, 1.9 * math.pi) if lit < 0 else (1.1 * math.pi, 2.0 * math.pi)
    top = ring(0.98, 0, 0, t0, t1)
    edge = ring(0.62, lit * w * 0.06, -h * 0.12, t1, t0)
    poly(dr, top + edge, ramp[2])
    if len(ramp) > 3 and w > 30:
        poly(dr, ring(0.96, 0, 0, t0 + 0.1, t0 + 0.55) + ring(0.75, lit * w * 0.05, -h * 0.1, t0 + 0.55, t0 + 0.1),
             ramp[3])
    # cycle 4 (lead fault: the broken arcs and short bands read as a face): no foliation dashes, no rings.
    # Cracks follow the form as meridians: from the crown's edge down the body, roughly parallel to the shade
    # crescent, continuous, tapering, one with a short branch; one faint long joint across the whole block.
    fol = mix(ramp[1], ramp[0], 0.35)
    if w > 40:
        jy = cy + h * rng.uniform(0.08, 0.2)
        xs_ = np.linspace(cx - w * 0.47, cx + w * 0.47, 11)
        ys_ = jy + rng.uniform(-0.08, 0.08) * (xs_ - cx) + h * 0.12 * ((xs_ - cx) / (w * 0.47)) ** 2
        th_ = max(4.0, h * 0.035) * np.sin(np.linspace(0.1, math.pi - 0.1, 11)) ** 0.5
        poly(dr, list(zip(xs_.tolist(), ys_.tolist())) + list(zip(xs_[::-1].tolist(), (ys_ + th_)[::-1].tolist())),
             fol)
    for kc in range(int(rng.integers(1, 3)) if w > 40 else 0):
        u0 = rng.uniform(-0.3, 0.25) + 0.15 * kc * (-lit)
        tt = np.linspace(0, 1, 9)
        bow = 0.10 * np.sign(u0 or 1) * np.sin(tt * math.pi * 0.9)          # bows out with the form
        xs_ = cx + w * u0 + w * (bow + tt * rng.uniform(-0.03, 0.03))
        ys_ = cy - h * 0.38 + tt * h * rng.uniform(0.4, 0.6)
        wd = max(4.0, w * 0.024) * np.linspace(1.0, 0.55, 9)
        poly(dr, list(zip((xs_ - wd / 2).tolist(), ys_.tolist())) + list(zip((xs_ + wd / 2)[::-1].tolist(),
                                                                          ys_[::-1].tolist())), ramp[0])
        if kc == 0:
            bi = 4
            bx = np.linspace(xs_[bi], xs_[bi] - lit * w * 0.14, 4)
            by = np.linspace(ys_[bi], ys_[bi] + h * 0.16, 4)
            bw = max(4.0, w * 0.018) * np.linspace(1.0, 0.6, 4)
            poly(dr, list(zip(bx.tolist(), (by - bw / 2).tolist())) + list(zip(bx[::-1].tolist(),
                                                                          (by + bw / 2)[::-1].tolist())), ramp[0])
    if lichen and w > 36:
        li = [mix(c, ramp[2], 0.55) for c in inks.ramp("lichen")]
        for _ in range(int(rng.integers(3, 6))):
            lx = cx + rng.uniform(-0.3, 0.25) * w + lit * w * 0.08
            ly = cy + rng.uniform(-0.42, -0.2) * h                  # on the lit top plane
            r = max(S_MIN * 0.8, w * rng.uniform(0.02, 0.038))
            poly(dr, blob(lx, ly, r * 1.6, r * 0.9, 7, rng, 0.3), li[int(rng.integers(0, len(li)))])
    if tufts is not None:
        for k in range(int(rng.integers(4, 8))):
            tx = x + rng.uniform(-0.6, 0.6) * w
            tuft(dr, tx, y + rng.uniform(0, h * 0.06), max(S_MIN * 1.3, w * rng.uniform(0.1, 0.2)), tufts, rng, lit)


def seated_block(dr, x, y, s, inks, rng, lit=-1, ground=None, kind="rock", tufts=None, lichen=True):
    """A seated gneiss block in three-quarter view (cycle 5, audit-c4: the near boulder read as a flat round grey
    blob). Three planes with glacier-rounded edges: a lit top plane tilted toward the light, the front face in the
    mid tone, the side away from the light in shade; a pale lip along the top's lit edge, a dark undercut where it
    sits in the turf, 2-3 tapered cracks that follow the planes (one runs over the top edge), lichen on the top,
    tufts over the foot."""
    ramp = inks.ramp(kind)
    sg = -lit                                    # +1: shade side on the right
    w, h = s, s * rng.uniform(0.50, 0.56)

    def P(u, v):                                 # u across (-0.5..0.5, toward the shade side), v up (0 ground..1)
        return (x + sg * u * w, y - v * h)

    def edge(a, b, n=5, amp=0.02):
        (ax, ay), (bx, by) = P(*a), P(*b)
        dx, dy = bx - ax, by - ay
        L = max(1.0, math.hypot(dx, dy))
        nx, ny = -dy / L, dx / L
        out = []
        for i in range(n):
            t = i / n
            bulge = math.sin(math.pi * t) * amp * w * (1 + rng.uniform(-0.4, 0.4))
            out.append((ax + dx * t + nx * bulge, ay + dy * t + ny * bulge))
        return out
    j = lambda a: (a[0] + rng.uniform(-0.03, 0.03), a[1] + rng.uniform(-0.04, 0.04))
    FL, FR, BR, BL = j((-0.46, 0.50)), j((0.14, 0.58)), j((0.40, 0.95)), j((-0.22, 1.0))
    FLb, FRb, BRb = (-0.50, -0.02), (0.22, -0.03), (0.50, -0.02)
    if ground is not None:
        ground_shadow(dr, x + sg * w * 0.12, y + h * 0.02, w * 1.5, ground, lit, h=h * 0.15)
    # body silhouette (front + side) in the mid tone, then the planes (edges bulge: glacier-rounded arrises)
    front = edge(FLb, FL, 4, -0.05) + edge(FL, FR, 5, 0.03) + edge(FR, FRb, 4, 0.03) + edge(FRb, FLb, 4, 0.0)
    poly(dr, front, ramp[1])
    side = edge(FRb, FR, 4, -0.03) + edge(FR, BR, 4, 0.03) + edge(BR, BRb, 4, 0.07) + edge(BRb, FRb, 3, 0.0)
    poly(dr, side, ramp[0])
    top = edge(FL, BL, 4, 0.07) + edge(BL, BR, 5, 0.05) + edge(BR, FR, 4, -0.03) + edge(FR, FL, 5, -0.03)
    poly(dr, top, mix(ramp[2], ramp[3], 0.45) if len(ramp) > 3 else ramp[2])
    # a broad lit band on the top plane's far half toward the light (the plane tilts to the sun)
    if len(ramp) > 3:
        poly(dr, edge(BL, (-0.05, 0.98), 4, 0.03) + edge((-0.05, 0.98), (-0.20, 0.62), 4, 0.03)
             + edge((-0.20, 0.62), (-0.40, 0.58), 3, 0.0) + edge((-0.40, 0.58), BL, 4, -0.05), ramp[3])
    # the front face's lower third a half-step darker (curving away under the bulge), dark undercut at the seat
    poly(dr, edge(FLb, (-0.49, 0.26), 3, -0.02) + edge((-0.49, 0.26), (0.20, 0.22), 4, -0.03)
         + edge((0.20, 0.22), FRb, 2, 0.0) + edge(FRb, FLb, 3, 0.0), mix(ramp[1], ramp[0], 0.45))
    poly(dr, edge(FLb, (0.05, 0.09), 4, -0.01) + edge((0.05, 0.09), BRb, 4, -0.01) + [P(0.5, -0.05), P(-0.5, -0.05)],
         mix(ramp[0], (12, 14, 24), 0.35))
    # cracks: tapered wedges following the planes; the first runs over the top edge and down the front
    dk = mix(ramp[0], (12, 14, 24), 0.25)
    for kc, (u0, v0, u1, v1) in enumerate([(-0.10, 0.93, -0.16, 0.18), (0.06, 0.78, 0.12, 0.30),
                                           (0.33, 0.88, 0.36, 0.20)][: 2 + int(rng.random() < 0.7)]):
        tt = np.linspace(0, 1, 8)
        uu = u0 + (u1 - u0) * tt + 0.025 * np.sin(tt * math.pi * rng.uniform(1.2, 2.2))
        vv = v0 + (v1 - v0) * tt
        wd = max(4.0, w * (0.022 if kc < 2 else 0.016)) * np.linspace(1.0, 0.4, 8)
        pts = [P(a, b) for a, b in zip(uu, vv)]
        poly(dr, [(px - d / 2, py) for (px, py), d in zip(pts, wd)] +
             [(px + d / 2, py) for (px, py), d in zip(pts, wd)][::-1], ramp[0] if kc < 2 else dk)
        if kc == 0:                                  # a short branch toward the lit side
            bi = 3
            b0 = pts[bi]
            b1 = P(uu[bi] - 0.12, vv[bi] - 0.12)
            poly(dr, [(b0[0] - 2.5, b0[1]), (b0[0] + 2.5, b0[1]), (b1[0] + 1.5, b1[1]), (b1[0] - 1.5, b1[1])],
                 ramp[0])
    # lichen: pale green-grey and ochre crusts on the top plane and the upper front
    if lichen:
        li = [mix(c, ramp[2], 0.6) for c in inks.ramp("lichen")]
        for _ in range(int(rng.integers(4, 7))):
            u, v = rng.uniform(-0.36, 0.2), rng.uniform(0.66, 0.92)
            lx, ly = P(u, v)
            r = max(S_MIN * 0.9, w * rng.uniform(0.018, 0.03))
            poly(dr, blob(lx, ly, r * 2.0, r * 0.7, 9, rng, 0.35), li[int(rng.integers(0, len(li)))])
    if tufts is not None:
        for k in range(int(rng.integers(6, 10))):
            tx = x + rng.uniform(-0.62, 0.62) * w
            tuft(dr, tx, y + rng.uniform(0, h * 0.06), max(S_MIN * 1.3, w * rng.uniform(0.08, 0.16)), tufts, rng, lit)


def boulder(dr, x, y, s, inks, rng, lit=-1, ground=None, kind="rock", tufts=None, lichen=True, form="facet"):
    """A glacier-polished boulder seated in the turf: irregular 9-12 sided body, a lit top plane, a shaded side
    plane, a darker under-band, 1-2 cracks in the dark ink, lichen accents, a contact shadow, grass at its feet.
    form="gneiss": the rounded-angular gneiss block (cycle 3)."""
    if form == "block":
        return seated_block(dr, x, y, s, inks, rng, lit, ground, kind, tufts, lichen)
    if form == "gneiss":
        return gneiss_block(dr, x, y, s, inks, rng, lit, ground, kind, tufts, lichen)
    ramp = inks.ramp(kind)
    w, h = s, s * rng.uniform(0.5, 0.75)
    if ground is not None:
        ground_shadow(dr, x, y + h * 0.04, w * 1.35, ground, lit, h=h * 0.16)
    cx, cy = x, y - h * 0.48
    pts = blob(cx, cy, w / 2, h / 2, int(rng.integers(9, 13)), rng, 0.12, flat=y)
    poly(dr, pts, ramp[1])
    # shade side + underside (away from the light)
    a_sh = 0.0 if lit < 0 else math.pi * 0.5
    sh = _arc(pts, cx, cy, -0.35 * math.pi if lit < 0 else 0.5 * math.pi, 0.95 * math.pi if lit < 0 else 1.35 * math.pi)
    if sh:
        poly(dr, sh + [(cx - lit * w * 0.12, cy + h * 0.05), (cx - lit * w * 0.02, cy - h * 0.3)], ramp[0])
    # lit top plane: the upper arc toward the light, a facet edge across the top
    top = _arc(pts, cx, cy, 1.05 * math.pi if lit < 0 else 1.45 * math.pi, 1.75 * math.pi if lit < 0 else 1.95 * math.pi)
    if top:
        poly(dr, top + [(cx - lit * w * 0.05, cy - h * 0.12), (cx + lit * w * 0.28, cy - h * 0.02)], ramp[2])
        if len(ramp) > 3 and w > 30:
            t2 = top[: max(2, len(top) // 2 + 1)]
            poly(dr, t2 + [(cx + lit * w * 0.18, cy - h * 0.2)], ramp[3])
    # cracks
    for _ in range(int(rng.integers(1, 3)) if w > 40 else 0):
        x0 = cx + rng.uniform(-0.3, 0.3) * w
        y0 = cy - h * rng.uniform(0.25, 0.4)
        x1, y1 = x0 + rng.uniform(-0.15, 0.15) * w, y0 + h * rng.uniform(0.35, 0.6)
        taper(dr, (x0, y0), (x1, y1), max(4.0, w * 0.025), 4.0, ramp[0])
    # lichen / moss accents
    if lichen and w > 36:
        li = [mix(c, ramp[1], 0.45) for c in inks.ramp("lichen")]     # lichen sits IN the stone, not on it
        for _ in range(int(rng.integers(2, 4))):
            lx = cx + rng.uniform(-0.3, 0.3) * w
            ly = cy + rng.uniform(-0.25, 0.1) * h
            r = max(S_MIN * 0.75, w * rng.uniform(0.02, 0.04))
            poly(dr, blob(lx, ly, r * 1.4, r, 6, rng, 0.25), li[int(rng.integers(0, 2))])
    if tufts is not None:
        for k in range(int(rng.integers(2, 5))):
            tx = x + rng.uniform(-0.55, 0.55) * w
            tuft(dr, tx, y + rng.uniform(0, h * 0.06), max(S_MIN * 1.3, w * rng.uniform(0.12, 0.22)), tufts, rng, lit)


def ledges(dr, x, y, w, ramp, rng, lit=-1, tilt=0.0):
    """Rock strata on a face: a short slanted ledge = a lit top lip over a dark under-cut, slightly bowed;
    `tilt` (dy/dx) lays it along the face's dip."""
    sl = tilt + rng.uniform(-0.06, 0.06)
    t = max(S_MIN * 0.7, w * 0.07)
    p = [(x - w / 2, y + sl * -w / 2), (x, y - t * 0.3), (x + w / 2, y + sl * w / 2)]
    poly(dr, [p[0], p[1], p[2], (p[2][0] - w * 0.08, p[2][1] + t), (p[1][0], p[1][1] + t * 1.25),
              (p[0][0] + w * 0.08, p[0][1] + t)], ramp[0])
    poly(dr, [p[0], p[1], p[2], (p[2][0] - w * 0.15, p[2][1] - t * 0.55), (p[0][0] + w * 0.12, p[0][1] - t * 0.6)],
         ramp[2])


# ---------------------------------------------------------------------------------------------- shrubs & trees
def cushion(dr, x, y, s, ramp, rng, lit=-1, flowers=None, ground=None):
    """Juniper / alpenrose: a low spreading cushion of many overlapping lobes; shade lobes low and away from the
    light, mid lobes, lit lobes on the sun side, dark gaps; alpenrose adds clusters of pink-red flowers."""
    w, h = s, s * rng.uniform(0.38, 0.55)
    if ground is not None:
        ground_shadow(dr, x, y, w * 1.2, ground, lit, h=h * 0.2)
    n = int(rng.integers(7, 12))
    lobes = []
    for i in range(n):
        u = (i + rng.random()) / n - 0.5
        lx = x + u * w * 0.9
        ly = y - h * (0.35 + 0.45 * (1 - (2 * u) ** 2)) + rng.normal(0, h * 0.06)
        r = w * rng.uniform(0.13, 0.2)
        lobes.append((lx, ly, r))
    for lx, ly, r in lobes:
        poly(dr, blob(lx, ly + r * 0.25, r * 1.1, r * 0.85, 8, rng, 0.2, flat=y), ramp[0])
    for lx, ly, r in lobes:
        poly(dr, blob(lx + lit * r * 0.15, ly - r * 0.1, r * 0.85, r * 0.65, 8, rng, 0.22), ramp[1])
    for lx, ly, r in lobes:
        if (lx - x) * lit > -w * 0.1 and r * 0.5 >= S_MIN * 0.8:
            poly(dr, blob(lx + lit * r * 0.35, ly - r * 0.3, r * 0.5, r * 0.35, 7, rng, 0.25), ramp[2])
    if flowers:
        for lx, ly, r in lobes[:: 2]:
            for _ in range(int(rng.integers(1, 3))):
                fx, fy = lx + rng.normal(0, r * 0.4), ly - r * rng.uniform(0.2, 0.6)
                rr = max(S_MIN * 0.8, r * 0.18)
                poly(dr, blob(fx, fy, rr, rr * 0.8, 6, rng, 0.2), flowers[0])
                poly(dr, blob(fx + lit * rr * 0.3, fy - rr * 0.25, rr * 0.55, rr * 0.45, 5, rng, 0.2), flowers[1])


def arolla(dr, x, y, h, inks, rng, lit=-1, ground=None, t=0.0):
    """Arolla (Swiss stone) pine: a dense, rounded-columnar crown of dark clumps on a stout trunk; the clumps grow
    in tiers, trunk and branches show through dark gaps, the sun side of each clump lit, a ragged broken top."""
    ramp = hazed(inks, inks.ramp("arolla"), t)
    tr = hazed(inks, inks.ramp("trunk"), t)
    w = h * rng.uniform(0.42, 0.55)
    if ground is not None:
        ground_shadow(dr, x, y, w * 1.1, ground, lit, h=h * 0.05)
    tw = max(4.0, w * 0.1)
    taper(dr, (x, y), (x + rng.normal(0, w * 0.04), y - h * 0.9), tw, tw * 0.45, tr[1])
    taper(dr, (x - lit * tw * 0.25, y), (x - lit * tw * 0.1, y - h * 0.5), tw * 0.45, 4.0, tr[0])
    clumps = []
    nt = max(4, int(h / 14))
    for i in range(nt):
        u = i / (nt - 1)
        cy = y - h * (0.22 + 0.74 * u)
        cw = w * (0.5 + 0.5 * math.sin(math.pi * min(1, 0.25 + u * 0.85))) * rng.uniform(0.8, 1.1)
        for k in range(int(rng.integers(2, 4))):
            cx = x + rng.uniform(-0.5, 0.5) * cw
            r = cw * rng.uniform(0.2, 0.32)
            clumps.append((cx, cy + rng.normal(0, h * 0.02), r))
            if rng.random() < 0.5:                       # a branch reaching into the clump through a gap
                taper(dr, (x, cy + r * 0.6), (cx, cy + r * 0.2), max(4.0, tw * 0.4), 4.0, tr[0])
    for cx, cy, r in clumps:
        poly(dr, blob(cx, cy, r * 1.15, r * 0.8, 9, rng, 0.28), ramp[0])
    for cx, cy, r in clumps:
        poly(dr, blob(cx + lit * r * 0.2, cy - r * 0.12, r * 0.85, r * 0.55, 8, rng, 0.3), ramp[1])
    for cx, cy, r in clumps:
        if (cx - x) * lit > -w * 0.12:
            poly(dr, blob(cx + lit * r * 0.45, cy - r * 0.28, r * 0.45, r * 0.3, 7, rng, 0.3), ramp[2])
    if h > 120:
        for cx, cy, r in clumps[-3:]:
            if (cx - x) * lit > 0:
                poly(dr, blob(cx + lit * r * 0.55, cy - r * 0.38, r * 0.22, r * 0.16, 6, rng, 0.3), ramp[3])


def larch(dr, x, y, h, inks, rng, lit=-1, ground=None, t=0.0, gold=False):
    """European larch: a slender ragged spire of drooping branch tiers (each tier a down-turned fan of needle
    tufts), lighter and more open than the pines, the trunk visible between tiers, lit on the sun side."""
    ramp = hazed(inks, inks.ramp("larch"), t)
    if gold:
        ramp = [mix(c, g, 0.6) for c, g in zip(ramp, [(120, 86, 30), (196, 140, 40), (228, 180, 60), (246, 214, 110)])]
    tr = hazed(inks, inks.ramp("trunk"), t)
    w = h * rng.uniform(0.34, 0.42)
    if ground is not None:
        ground_shadow(dr, x, y, w * 1.0, ground, lit, h=h * 0.045)
    tw = max(4.0, w * 0.08)
    taper(dr, (x, y), (x, y - h), tw, 4.0, tr[1])
    nt = max(5, int(h / 11))
    for i in range(nt):
        u = i / (nt - 1)
        ty = y - h * (0.12 + 0.86 * u)
        half = w * 0.5 * (1 - u) ** 0.85 * rng.uniform(0.75, 1.15) + w * 0.06
        droop = h * 0.06 * (1 - u * 0.5)
        th = h * 0.07
        for side in (-1, 1):
            tip = (x + side * half, ty + droop)
            mid = (x + side * half * 0.55, ty + droop * 0.2 - th * 0.15)
            shade = side != lit
            c0 = ramp[0] if shade else ramp[1]
            poly(dr, [(x, ty - th * 0.6), mid, tip, (tip[0] - side * half * 0.15, tip[1] + th * 0.45),
                      (x + side * half * 0.4, ty + th * 0.5), (x, ty + th * 0.3)], c0)
            if not shade:
                poly(dr, [(x + side * half * 0.1, ty - th * 0.55), mid, (tip[0] - side * half * 0.1, tip[1] - th * 0.1),
                          (x + side * half * 0.45, ty + droop * 0.1)], ramp[2])
                if h > 140 and rng.random() < 0.5:
                    poly(dr, blob(mid[0], mid[1] - th * 0.1, half * 0.16, th * 0.25, 6, rng, 0.2), ramp[3])
    poly(dr, [(x - tw, y - h * 0.94), (x, y - h * 1.04), (x + tw, y - h * 0.94)], ramp[1])


def stand(dr, x0, x1, y_of, h, inks, rng, lit=-1, t=0.0, kinds=("arolla", "larch"), density=0.5):
    """A stand of individual crowns along a ground line y_of(x): back row first, crowns overlap, a few gaps."""
    xs = np.sort(rng.uniform(x0, x1, int((x1 - x0) / (h * density))))
    for x in xs:
        k = kinds[int(rng.integers(0, len(kinds)))]
        hh = h * rng.uniform(0.7, 1.15)
        (arolla if k == "arolla" else larch)(dr, x, y_of(x), hh, inks, rng, lit, None, t)


# ---------------------------------------------------------------------------------------------- buildings
def _gable_house(dr, x, y, w, dp, hb, ht, rh, inks, rng, lit, walls, upper, roof, windows, ground, lit_win,
                 logs=True, balcony=True, chimney=True):
    """Three-quarter view: the gable end faces the viewer (left, lit), the long side recedes up-right (shade).
    Stone base `hb`, timber upper `ht`, roof rise `rh`, overhanging eaves with a shadow band under them."""
    rx, ry = dp * 0.62, -dp * 0.22                          # receding axis
    if ground is not None:
        ground_shadow(dr, x + w * 0.75 + rx * 0.5, y + 2, (w + rx) * 1.15, ground, lit, h=max(6, (hb + ht) * 0.18))
    xl, xr = x, x + w
    yb, ym, yt = y, y - hb, y - hb - ht
    apex = (x + w / 2, yt - rh)
    # side wall (shade) -------------------------------------------------------------
    poly(dr, [(xr, yb), (xr + rx, yb + ry), (xr + rx, ym + ry), (xr, ym)], walls[0])
    poly(dr, [(xr, ym), (xr + rx, ym + ry), (xr + rx, yt + ry), (xr, yt)], upper[0])
    # front gable (lit) -------------------------------------------------------------
    poly(dr, [(xl, yb), (xr, yb), (xr, ym), (xl, ym)], walls[2])
    poly(dr, [(xl, ym), (xr, ym), (xr, yt), apex, (xl, yt)], upper[1])
    if logs and ht > 24:
        n = int(ht / 9)
        for i in range(1, n):
            yy = ym - ht * i / n
            wl = max(4.0, ht / n * 0.28)
            # log joints: a darker groove on the front; the gable's slope cuts the upper logs
            band(dr, (xl + 2, yy), (xr - 2, yy), wl, upper[0])
        for i in range(1, max(2, int(rh / 9))):
            yy = yt - rh * i / max(2, int(rh / 9))
            f = (yt - yy) / rh
            band(dr, (xl + w * f / 2 + 3, yy), (xr - w * f / 2 - 3, yy), 4.0, upper[0])
    # a thin lit edge on the corner post and the base's top course
    band(dr, (xl + 2, ym), (xr, ym), max(4.0, hb * 0.08), walls[3] if len(walls) > 3 else walls[2])
    band(dr, (xr - 2, yb), (xr - 2, yt), 4.0, upper[2])
    # windows: front (lit wall) and side; dark panes with light frames; night: 60-80 % lit
    win_rects = []
    fw = max(8.0, w * 0.17)
    fh = max(8.0, ht * 0.26)
    for fx in (xl + w * 0.2, xr - w * 0.2 - fw):
        win_rects.append((fx, ym - ht * 0.42 - fh / 2, fw, fh))
    if ht > 40:
        win_rects.append((x + w / 2 - fw / 2, yt - rh * 0.25 - fh * 0.5, fw, fh * 0.85))
    for k in range(int(max(1, dp / 30))):
        u = (k + 0.6) / (max(1, dp / 30) + 0.2)
        sx = xr + rx * u
        win_rects.append(("side", sx, ym + ry * u - ht * 0.42, fw * 0.6, fh))
    base_win = (xl + w * 0.62, ym + hb * 0.25, fw * 0.8, max(8.0, hb * 0.35))
    if windows is None:                                     # a granary has no windows
        win_rects = []
    for r in win_rects:
        if r[0] == "side":
            _, sx, sy, ww, hh = r
            poly(dr, [(sx - 3, sy - hh / 2 - 3 + ry * 0), (sx + ww + 3, sy - hh / 2 - 3 + ry * ww / rx),
                      (sx + ww + 3, sy + hh / 2 + 3 + ry * ww / rx), (sx - 3, sy + hh / 2 + 3)], mix(upper[1], walls[2], 0.4))
            c = windows[1] if lit_win(rng) else windows[0]
            poly(dr, [(sx, sy - hh / 2), (sx + ww, sy - hh / 2 + ry * ww / rx), (sx + ww, sy + hh / 2 + ry * ww / rx),
                      (sx, sy + hh / 2)], c)
        else:
            fx, fy, ww, hh = r
            poly(dr, [(fx - 3, fy - 3), (fx + ww + 3, fy - 3), (fx + ww + 3, fy + hh + 3), (fx - 3, fy + hh + 3)],
                 windows[2])
            c = windows[1] if lit_win(rng) else windows[0]
            poly(dr, [(fx, fy), (fx + ww, fy), (fx + ww, fy + hh), (fx, fy + hh)], c)
            if not inks.night and ww > 12 and fy > yt:      # geranium box under the storey windows
                poly(dr, blob(fx + ww / 2, fy + hh + 5, ww * 0.6, 4, 7, rng, 0.25), DAY["geranium"])
    bx, by, bw, bh = base_win
    if windows is not None and hb > 0:
        poly(dr, [(bx, by), (bx + bw, by), (bx + bw, by + bh), (bx, by + bh)], windows[0])
    # door in the stone base, a step
    dw = max(8.0, w * 0.18)
    poly(dr, [(xl + w * 0.16, yb), (xl + w * 0.16, ym + hb * 0.15), (xl + w * 0.16 + dw, ym + hb * 0.15),
              (xl + w * 0.16 + dw, yb)], upper[0])
    if balcony and ht > 30:
        by_ = ym - ht * 0.08
        poly(dr, [(xl - 4, by_ - 8), (xr + 4, by_ - 8), (xr + 4, by_ + 2), (xl - 4, by_ + 2)], upper[2])
        for i in range(int(w / 9)):
            xx = xl + 2 + i * 9
            band(dr, (xx, by_ - 8), (xx, by_ - 18), 4.0, upper[0])
        band(dr, (xl - 4, by_ - 19), (xr + 4, by_ - 19), 4.0, upper[2])
    # roof: the right plane runs back along the side; eaves overhang front and side; slab courses
    o = max(6.0, w * 0.12)
    ef = (xr + o, yt + o * 0.6)                             # front eave corner (right)
    eb = (xr + o + rx, yt + o * 0.6 + ry)
    ab = (apex[0] + rx, apex[1] + ry)
    ap = (apex[0], apex[1] - o * 0.3)
    poly(dr, [(xr, yt + 4), (xr + rx, yt + ry + 4), (xr + rx, yt + ry + 4 + max(6, ht * 0.14)),
              (xr, yt + 4 + max(6, ht * 0.14))], mix(upper[0], (0, 0, 0), 0.35))     # eave shadow on the side
    poly(dr, [ap, ab, eb, ef], roof[1])
    for i in range(1, 4):                                   # stone-slab courses
        f = i / 4
        p0 = (ap[0] + (ef[0] - ap[0]) * f, ap[1] + (ef[1] - ap[1]) * f)
        p1 = (ab[0] + (eb[0] - ab[0]) * f, ab[1] + (eb[1] - ab[1]) * f)
        band(dr, p0, p1, max(4.0, rh * 0.06), roof[0])
    # the left (lit) roof plane shows only as a thick lit barge edge over the gable
    el = (xl - o, yt + o * 0.6)
    poly(dr, [ap, (ap[0] - 2, ap[1] - o * 0.45), (el[0] - 2, el[1] - o * 0.45), el], roof[2])
    poly(dr, [ap, (ap[0] + 2, ap[1] - o * 0.45), (ef[0] + 2, ef[1] - o * 0.45), ef], roof[2])
    band(dr, (ap[0], ap[1] - o * 0.2), (ab[0], ab[1] - o * 0.2), max(4.0, o * 0.45), roof[3] if len(roof) > 3 else roof[2])
    poly(dr, [(xl + 2, yt + 2), (apex[0], apex[1] + 2), (xr - 2, yt + 2), (xr - 2, yt + o * 0.7), (apex[0], apex[1] + o * 0.9),
              (xl + 2, yt + o * 0.7)], mix(upper[0], (0, 0, 0), 0.3))           # eave shadow on the gable
    if chimney:
        cx, cy = ap[0] + rx * 0.6, ap[1] + ry * 0.6
        ch = max(10.0, rh * 0.5)
        cw = max(6.0, w * 0.09)
        poly(dr, [(cx, cy + 6), (cx, cy - ch), (cx + cw, cy - ch), (cx + cw, cy + 4)], walls[1])
        poly(dr, [(cx - 3, cy - ch), (cx + cw + 3, cy - ch), (cx + cw + 3, cy - ch - 5), (cx - 3, cy - ch - 5)], roof[0])
        return win_rects, (cx + cw / 2, cy - ch - 5)
    return win_rects, None


def _lit_win(night, frac):
    return (lambda rng: night and rng.random() < frac)


def chalet(dr, x, y, s, inks, rng, lit=-1, ground=None, frac=0.7):
    """Valais chalet: dark sun-blackened larch timber on a white masonry base, grey stone-slab roof."""
    w = s
    wins = [inks.ink("window"), WINDOW_LIT, inks.ink("frame")]
    return _gable_house(dr, x, y, w, s * 1.05, s * 0.36, s * 0.62, s * 0.36, inks, rng, lit,
                        inks.ramp("stone"), inks.ramp("wood"), inks.ramp("slab"), wins, ground,
                        _lit_win(inks.night, frac))


def stadel(dr, x, y, s, inks, rng, lit=-1, ground=None):
    """Stadel granary: a timber box on 4-6 wooden stilts capped with round stone discs (the mushroom stones),
    on a low stone plinth, stone-slab roof; no windows."""
    wood, stone, slab = inks.ramp("wood"), inks.ramp("stone"), inks.ramp("slab")
    w, dp = s, s * 0.9
    rx, ry = dp * 0.62, -dp * 0.22
    if ground is not None:
        ground_shadow(dr, x + w * 0.6 + rx * 0.5, y + 2, (w + rx) * 1.1, ground, lit, h=s * 0.12)
    plinth = s * 0.14
    poly(dr, [(x, y), (x + w, y), (x + w + rx, y + ry), (x + w + rx, y + ry - plinth), (x + w, y - plinth),
              (x, y - plinth)], stone[1])
    poly(dr, [(x, y), (x + w, y), (x + w, y - plinth), (x, y - plinth)], stone[2])
    yy = y - plinth
    stilt = s * 0.32
    for u in (0.08, 0.5, 0.92):
        for v in (0.0, 1.0):
            sx = x + w * u + rx * v
            sy = yy + ry * v
            c = wood[1] if v == 0 else wood[0]
            band(dr, (sx, sy), (sx, sy - stilt), max(4.0, s * 0.07), c)
            poly(dr, blob(sx, sy - stilt - 3, max(6.0, s * 0.11), max(4.0, s * 0.045), 8, rng, 0.1),
                 stone[2] if v == 0 else stone[1])
    _gable_house(dr, x, yy - stilt - 6, w, dp, 0, s * 0.6, s * 0.34, inks, rng, lit,
                 wood, wood, slab, None, None, lambda r: False,
                 logs=True, balcony=False, chimney=False)


def chapel(dr, x, y, s, inks, rng, lit=-1, ground=None, frac=0.7):
    """Small Alpine chapel: white walls, grey roof, a slim tower with a pointed shingle spire and a dark belfry."""
    ch, slab = inks.ramp("chapel"), inks.ramp("slab")
    wins = [inks.ink("window"), WINDOW_LIT, ch[0]]
    wr, top = _gable_house(dr, x, y, s * 0.8, s * 1.2, s * 0.62, 0, s * 0.42, inks, rng, lit,
                           ch + [ch[2]], ch, slab, wins, ground, _lit_win(inks.night, frac), logs=False,
                           balcony=False, chimney=False)
    # tower at the front gable
    tw = s * 0.34
    tx = x + s * 0.4 - tw / 2
    th = s * 1.15
    poly(dr, [(tx, y), (tx + tw, y), (tx + tw, y - th), (tx, y - th)], ch[2])
    poly(dr, [(tx + tw * 0.62, y), (tx + tw, y), (tx + tw, y - th), (tx + tw * 0.62, y - th)], ch[1])
    poly(dr, [(tx + tw * 0.25, y - th * 0.82), (tx + tw * 0.75, y - th * 0.82), (tx + tw * 0.75, y - th * 0.68),
              (tx + tw * 0.25, y - th * 0.68)], inks.ink("window"))
    poly(dr, [(tx - 3, y - th), (tx + tw * 0.5, y - th - s * 0.55), (tx + tw * 0.5, y - th)], slab[2])
    poly(dr, [(tx + tw * 0.5, y - th), (tx + tw * 0.5, y - th - s * 0.55), (tx + tw + 3, y - th)], slab[0])
    band(dr, (tx + tw * 0.5, y - th - s * 0.55), (tx + tw * 0.5, y - th - s * 0.7), 4.0, slab[0])
    band(dr, (tx + tw * 0.5 - 6, y - th - s * 0.64), (tx + tw * 0.5 + 6, y - th - s * 0.64), 4.0, slab[0])
    return wr


def fence(dr, pts, h, inks, rng, lit=-1):
    """Split-rail fence along ground points: posts every few metres, two rails, lit tops."""
    wood = inks.ramp("wood")
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        for k in (0.45, 0.8):
            band(dr, (x0, y0 - h * k), (x1, y1 - h * k), max(4.0, h * 0.09), wood[2] if k > 0.5 else wood[1])
    for x, y in pts:
        band(dr, (x, y + 2), (x, y - h), max(4.0, h * 0.12), wood[1])
        band(dr, (x - lit * 1.0, y - h + 4), (x - lit * 1.0, y - h * 0.6), 4.0, wood[3])


def path(dr, pts_w, inks, rng):
    """A worn foot path: a ribbon of varying width along (x, y, w) points with a lit centre and stones in it."""
    pr = inks.ramp("path")
    L = [(x, y - w * 0.12) for x, y, w in pts_w]
    R = [(x, y + w * 0.12) for x, y, w in pts_w]
    left = [(x - w / 2, y) for x, y, w in pts_w]
    right = [(x + w / 2, y) for x, y, w in pts_w]
    poly(dr, [(x, y - w * 0.14) for x, y, w in pts_w] + [(x, y + w * 0.14) for x, y, w in pts_w[::-1]], pr[1])
    for (x, y, w) in pts_w[1:-1:2]:
        poly(dr, blob(x + rng.normal(0, w * 0.1), y, w * 0.28, w * 0.05, 6, rng, 0.2), pr[2])
    return left, right, L, R


def sheep(dr, x, y, s, inks, rng, lit=-1, ground=None, face=1, pose="stand"):
    """Valais Blacknose sheep: a woolly body of many lobes (shade underside, mid, lit sun-side curls), black face,
    black knees and feet, curled horns. pose: "stand", "graze" (head down to the turf) or "lie" (no legs)."""
    wool = inks.ramp("wool")
    blk = inks.ink("black")
    if ground is not None:
        ground_shadow(dr, x, y, s * 1.3, ground, lit, h=s * 0.12)
    bw, bh = s, s * 0.55
    by = y - (s * 0.06 if pose == "lie" else s * 0.32)
    if pose != "lie":
        for lx in (-0.3, -0.15, 0.2, 0.32):                     # legs
            band(dr, (x + lx * bw, by), (x + lx * bw, y), max(4.0, s * 0.08), blk)
    if pose == "graze":
        hx, hy = x + face * bw * 0.62, y - s * 0.12
        band(dr, (x + face * bw * 0.36, by - bh * 0.55), (hx, hy), max(5.0, s * 0.16), blk)
    lobes = [(x + u * bw * 0.42, by - bh * 0.5 + rng.normal(0, bh * 0.08), bh * rng.uniform(0.35, 0.48))
             for u in np.linspace(-1, 1, 6)]
    for lx, ly, r in lobes:
        poly(dr, blob(lx, ly + r * 0.15, r, r * 0.95, 8, rng, 0.2), wool[0])
    for lx, ly, r in lobes:
        poly(dr, blob(lx + lit * r * 0.12, ly - r * 0.12, r * 0.8, r * 0.7, 8, rng, 0.2), wool[1])
    for lx, ly, r in lobes:
        if (lx - x) * lit > -bw * 0.1:
            poly(dr, blob(lx + lit * r * 0.3, ly - r * 0.35, r * 0.4, r * 0.32, 6, rng, 0.2), wool[3] if len(wool) > 3 else wool[2])
    if pose == "graze":
        hx, hy = x + face * bw * 0.62, y - s * 0.12
    else:
        hx = x + face * bw * 0.58
        hy = by - bh * 0.62
    poly(dr, blob(hx, hy, s * 0.17, s * 0.14, 8, rng, 0.12), blk)
    poly(dr, [(hx + face * s * 0.1, hy - s * 0.04), (hx + face * s * 0.26, hy + s * 0.08), (hx + face * s * 0.06, hy + s * 0.12)], blk)
    poly(dr, blob(hx - face * s * 0.04, hy - s * 0.1, s * 0.11, s * 0.07, 7, rng, 0.2), wool[0])     # horn curl


def walker(dr, x, y, s, inks, rng, lit=-1, ground=None, jacket=0, face=1, pole=True):
    """A hiker: legs in stride, red/blue/ochre jacket with a lit side, backpack, head with cap, trekking pole."""
    jk = inks.ramp("jacket")[jacket % 3]
    jk_l = mix(jk, (255, 240, 220), 0.25) if not inks.night else mix(jk, MOON_EDGE, 0.35)
    jk_d = mix(jk, (20, 20, 50), 0.35)
    skin = inks.ink("skin")
    pants = inks.ink("pack")
    if ground is not None:
        ground_shadow(dr, x, y, s * 0.55, ground, lit, h=s * 0.05)
    hip = (x, y - s * 0.46)
    taper(dr, hip, (x + face * s * 0.13, y), max(4.0, s * 0.1), max(4.0, s * 0.07), pants)
    taper(dr, hip, (x - face * s * 0.1, y), max(4.0, s * 0.1), max(4.0, s * 0.07), mix(pants, (0, 0, 0), 0.3))
    sh = (x + face * s * 0.04, y - s * 0.82)
    poly(dr, [(hip[0] - s * 0.11, hip[1] + 2), (sh[0] - s * 0.12, sh[1]), (sh[0] + s * 0.12, sh[1]),
              (hip[0] + s * 0.11, hip[1] + 2)], jk)
    poly(dr, [(hip[0] + lit * s * 0.11, hip[1] + 2), (sh[0] + lit * s * 0.12, sh[1]), (sh[0] + lit * s * 0.02, sh[1]),
              (hip[0] + lit * s * 0.01, hip[1])], jk_l)
    pk = (x - face * s * 0.14, y - s * 0.66)
    poly(dr, blob(pk[0], pk[1], s * 0.1, s * 0.17, 7, rng, 0.08), jk_d if inks.night else inks.ink("pack"))
    poly(dr, blob(sh[0] + face * s * 0.02, sh[1] - s * 0.09, s * 0.075, s * 0.085, 8, rng, 0.05), skin)
    poly(dr, blob(sh[0] + face * s * 0.0, sh[1] - s * 0.15, s * 0.08, s * 0.04, 6, rng, 0.05), jk_d)
    if pole:
        band(dr, (sh[0] + face * s * 0.1, sh[1] + s * 0.18), (x + face * s * 0.3, y), 4.0, inks.ink("pack"))


def cairn(dr, x, y, s, inks, rng, lit=-1, ground=None):
    """A path cairn: 5-7 stacked flat stones, each with lit top and shade side, narrowing upward."""
    ramp = inks.ramp("rock")
    if ground is not None:
        ground_shadow(dr, x, y, s * 0.9, ground, lit, h=s * 0.08)
    yy = y
    w = s * 0.5
    for i in range(int(rng.integers(5, 8))):
        h = w * rng.uniform(0.28, 0.4)
        stone(dr, x + rng.normal(0, w * 0.06), yy, w / 2, ramp, rng, lit)
        yy -= h * 0.85
        w *= rng.uniform(0.78, 0.9)


# ---------------------------------------------------------------------------------------------- moving things
def birds(dr, pts, s, col):
    """Alpine choughs: small black gliding V shapes (two tapered wings, a body), crisp."""
    for x, y, k in pts:
        w = s * k
        taper(dr, (x, y), (x - w, y - w * 0.32), max(4.0, w * 0.22), 4.0, col)
        taper(dr, (x, y), (x + w, y - w * 0.28), max(4.0, w * 0.22), 4.0, col)
        poly(dr, blob(x, y + 1, w * 0.18, w * 0.12, 6, np.random.default_rng(int(x)), 0.1), col)


# ---------------------------------------------------------------------------------------------- the hero's own grain
def hero_grain(img, sc, lab, style, dmin, rng, n_strata=260, step=0.09, strata=True, snow_step=True, log=print,
               mask=None, tones_min=1, L_range=(10, 30), lip=0.16, width=(6.0, 4.0), shade_k=0.92, slope_min=0.0,
               snow_clear=0.0, strike=False, rib_k=0.6):
    """Fine, calm detail on the hero mountain from the DEM (cycle 3, lead + reviewers' fault: the hero read
    coarser than the foreground). Returns a new image.
    1. tone steps along the real ribs and faces: inside each posterized light band, the brightest third of the
       DEM light (same sun as the posterizer) is lifted one small step and the darkest third lowered one small
       step, so ribs and faces gain two calm sub-tones that follow the real relief (smoothed, never speckle);
    2. rock ledges/strata on the LIT rock faces: short broken marks along the contour (perpendicular to the
       screen fall line), each a slightly darker under-band with a pale lip, uneven lengths, low contrast;
    3. snow keeps one soft shade step from the same light (no dark slashes, no spikes)."""
    import terrain as T
    from scipy import ndimage as ndi
    from PIL import Image as _I
    t0 = __import__("time").time()
    if style.get("stars"):                    # night: moonlit lips stay faint (no scattered white dashes)
        lip *= 0.25
        n_strata = int(n_strata * 0.6)
    H, W = lab.shape
    terr = (lab > 0) & (lab < T.WATER_L)
    v = lab.astype(np.int32) - 1
    mat = np.where(terr, (v // T.NH) // 3, -1)
    tone = np.where(terr, (v // T.NH) % 3, -1)
    dist = np.nan_to_num(sc.dist, nan=0)
    hero = terr & ((mat == T.ROCK) | (mat == T.SNOW)) & (dist > dmin)
    if mask is not None:
        hero &= mask
    if not hero.any():
        return img
    lam = ndi.uniform_filter(T.light(sc, style["sun_az"], style["sun_alt"]).astype(np.float32), 5)
    e0, e1 = style["tone_edges"]
    lo = np.where(tone == 0, lam.min(), np.where(tone == 1, e0, e1))
    hi = np.where(tone == 0, e0, np.where(tone == 1, e1, lam.max()))
    p = np.clip((lam - lo) / np.maximum(hi - lo, 1e-3), 0, 1)
    up = hero & (p > 0.66)
    dn = hero & (p < 0.30)
    if not snow_step:
        up &= mat != T.SNOW
        dn &= mat != T.SNOW
    # keep the sub-steps as shapes: drop islands under ~60 canvas px (15 app px)
    for m in (up, dn):
        comp, n = ndi.label(m)
        if n:
            sz = np.bincount(comp.ravel())
            sz[0] = 0
            m &= (sz >= 60)[comp]
    a = np.asarray(img).astype(np.float32)
    k_up = np.where(mat == T.SNOW, step * 0.6, step)[..., None]
    k_dn = np.where(mat == T.SNOW, step * 0.7, step)[..., None]
    cool = np.array([60, 70, 120], np.float32)
    a = np.where(up[..., None], a + (255 - a) * k_up, a)
    a = np.where(dn[..., None], a + (cool - a) * k_dn, a)
    if strike:                    # cycle 4: one more calm sub-step at each end of a band (follows the DEM ribs)
        for thr, sgn in ((0.86, 1), (0.14, -1)):
            m = hero & ((p > thr) if sgn > 0 else (p < thr)) & (mat != T.SNOW)
            comp, n = ndi.label(m)
            if n:
                sz = np.bincount(comp.ravel())
                sz[0] = 0
                m &= (sz >= 48)[comp]
            a = np.where(m[..., None], (a + (255 - a) * step * rib_k) if sgn > 0 else (a + (cool - a) * step * 0.6), a)
    out = _I.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if strata:
        dr = ImageDraw.Draw(out)
        hh = np.nan_to_num(sc.h, nan=0).astype(np.float32)
        gy, gx = np.gradient(ndi.uniform_filter(hh, 9))
        rock_lit = hero & (mat == T.ROCK) & (tone >= tones_min) & (np.nan_to_num(sc.slope) >= slope_min)
        if snow_clear > 0:                                  # keep the snow edge clean (no notched rock tops)
            rock_lit &= ndi.distance_transform_edt(mat != T.SNOW) > snow_clear
        ys, xs = np.nonzero(rock_lit)
        if len(ys) and strike:
            _strike_ledges(dr, rng, ys, xs, a, hh, dist, dmin, n_strata, L_range, lip, width, shade_k, cool)
        elif len(ys):
            pick = rng.choice(len(ys), min(n_strata, len(ys)), replace=False)
            for j in pick:
                y, x = int(ys[j]), int(xs[j])
                g = np.array([gx[y, x], gy[y, x]])
                gn = float(np.hypot(*g)) or 1.0
                ux, uy = -g[1] / gn, g[0] / gn             # along the contour
                if uy * ux > 0.0 and abs(uy) > 0.6:        # keep ledges from standing up as posts
                    ux, uy = 0.8 * np.sign(ux or 1), 0.6 * np.sign(uy)
                L = float(rng.uniform(*L_range)) * (1.0 if dist[y, x] < 2 * dmin + 3000 else 0.7)
                c = a[y, x]
                sh = tuple(int(v) for v in (c * 0.8 + cool * 0.2) * shade_k)
                li = tuple(int(v) for v in c + (255 - c) * lip)
                x0, y0 = x - ux * L / 2, y - uy * L / 2
                x1, y1 = x + ux * L / 2, y + uy * L / 2
                # broken: two segments with a gap
                f = rng.uniform(0.35, 0.65)
                for (sa, sb) in ((0.0, f - 0.08), (f + 0.06, 1.0)):
                    pa = (x0 + (x1 - x0) * sa, y0 + (y1 - y0) * sa)
                    pb = (x0 + (x1 - x0) * sb, y0 + (y1 - y0) * sb)
                    if math.hypot(pb[0] - pa[0], pb[1] - pa[1]) < 6:
                        continue
                    band(dr, (pa[0], pa[1] + width[0] / 2), (pb[0], pb[1] + width[0] / 2), width[0], sh)
                    band(dr, pa, pb, width[1], li)
    log(f"    hero_grain: {int(up.sum())} up / {int(dn.sum())} down px, {time_ms(t0)}")
    return out


def _strike_ledges(dr, rng, ys, xs, a, hh, dist, dmin, n, L_range, lip, width, shade_k, cool):
    """Cycle 4 (lead fault: uniform horizontal dashes read as masonry). A FEW broken ledges of uneven length that
    follow the face's own strike: the contour of the broadly smoothed DEM, dipped 8-22 degrees toward the side
    the face falls to (a face falling right dips right), tapered at both ends (no bricks), mostly a low-contrast
    shade band, a pale lip on about a third; spaced apart (no rows)."""
    from scipy import ndimage as ndi
    hs = ndi.uniform_filter(hh, 41)
    gy, gx = np.gradient(hs)
    placed = []
    order = rng.permutation(len(ys))
    k = 0
    for j in order:
        if k >= n:
            break
        y, x = int(ys[j]), int(xs[j])
        if any(abs(x - px) < 80 and abs(y - py) < 30 for px, py in placed):
            continue
        g = np.array([gx[y, x], gy[y, x]])
        gn = float(np.hypot(*g)) or 1.0
        ux, uy = -g[1] / gn, g[0] / gn
        if ux < 0:
            ux, uy = -ux, -uy
        th0 = float(np.clip(math.atan2(uy, ux), -0.45, 0.45)) * 0.5
        fall_right = gx[y, x] < 0
        dip = math.radians(float(rng.uniform(8, 22))) * (1 if fall_right else -1)
        th = th0 + dip
        ux, uy = math.cos(th), math.sin(th)
        L = float(np.clip(rng.lognormal(math.log(sum(L_range) / 2), 0.45), L_range[0] * 0.6, L_range[1] * 1.6))
        if dist[y, x] > 2 * dmin + 3000:
            L *= 0.7
        c = a[y, x]
        sh = tuple(int(v) for v in (c * 0.93 + cool * 0.07) * shade_k)
        li = tuple(int(v) for v in c + (255 - c) * lip)
        with_lip = rng.random() < 0.35
        # one to three segments with uneven gaps
        nseg = int(rng.choice([1, 2, 2, 3]))
        cuts = np.sort(rng.uniform(0.15, 0.85, nseg - 1)) if nseg > 1 else np.array([])
        bounds = [0.0] + list(cuts) + [1.0]
        x0, y0 = x - ux * L / 2, y - uy * L / 2
        for si in range(nseg):
            sa, sb = bounds[si] + (0.05 if si else 0.0), bounds[si + 1] - (0.05 if si < nseg - 1 else 0.0)
            if (sb - sa) * L < 8:
                continue
            m = 7
            ts = np.linspace(sa, sb, m)
            w = width[0] * (0.55 + 0.45 * np.clip(np.sin(np.pi * (ts - sa) / max(sb - sa, 1e-3)), 0, 1) ** 0.6)
            w *= rng.uniform(0.8, 1.15)
            px_ = x0 + ux * L * ts
            py_ = y0 + uy * L * ts + rng.normal(0, 0.8, m)
            top = list(zip(px_, py_))
            bot = list(zip(px_[::-1], (py_ + w)[::-1]))
            dr.polygon(top + bot, fill=sh)
            if with_lip:
                wl = np.maximum(width[1] * 0.5 * np.clip(np.sin(np.pi * (ts - sa) / max(sb - sa, 1e-3)), 0, 1) ** 0.8, 0)
                lt = list(zip(px_, py_ - wl))
                dr.polygon(lt + list(zip(px_[::-1], py_[::-1])), fill=li)
        placed.append((x, y))
        k += 1


def time_ms(t0):
    return f"{(__import__('time').time() - t0):.1f}s"
