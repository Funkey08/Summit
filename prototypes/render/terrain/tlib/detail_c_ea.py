"""detail_c_ea: East Africa items for the detail_c library (Track T, slot T-5, 2026-12-28 pm, Kilimanjaro from Moshi).

Same grammar as detail_c / detail_c_jp: every item is many jittered sub-shapes in 3-5 tones of one ramp, lit on the
sun side (`lit` -1 = light from the left), seated by a contact shadow; `Inks(night=True)` maps it into the moonlit
indigo family; smallest mark 3 app px (6 canvas px), strokes >= 2 app px (4 canvas px).
Items: banana (segmented, torn fronds on a pseudo-stem), banana grove, coffee shrub rows (dark glossy lobes with lit
glints), Chagga homestead (iron-roofed house, or round thatched hut), Moshi town house (concrete walls, red / rust /
grey corrugated iron roof with ribs), church with a tower, montane forest stand, grevillea, mango, rain tree, flame
tree, jacaranda, umbrella thorn acacia (flat layered canopy of many leaf clusters on a forked trunk), power pole,
red-earth road, people in kangas, boda-boda, smoke puffs, birds.
"""
import math

import numpy as np

from . import detail_c as D
from .detail_c import S_MIN, band, blob, ground_shadow, mix, poly, taper
from . import detail_c_jp as J

D.DAY.update(
    banana=[(38, 74, 40), (62, 108, 46), (104, 148, 58), (158, 186, 84)],
    banana_dry=[(112, 86, 46), (152, 120, 66)],
    bstem=[(70, 82, 44), (110, 120, 62)],
    coffee=[(18, 40, 30), (30, 60, 40), (50, 86, 50), (120, 160, 110)],
    montane=[(16, 44, 34), (28, 64, 42), (48, 90, 52), (82, 122, 64)],
    grevillea=[(46, 70, 48), (72, 100, 60), (112, 136, 76)],
    mango=[(20, 46, 32), (34, 70, 42), (58, 100, 52), (96, 132, 66)],
    raintree=[(40, 74, 40), (66, 106, 50), (104, 142, 62), (150, 176, 84)],
    flame=[(150, 34, 26), (198, 58, 34), (232, 96, 50), (250, 146, 84)],
    jacaranda=[(84, 62, 128), (118, 92, 168), (152, 128, 204), (190, 172, 230)],
    acacia=[(48, 70, 38), (78, 100, 48), (118, 134, 62), (164, 168, 88)],
    bark=[(48, 36, 30), (80, 60, 44), (118, 92, 66)],
    iron_red=[(110, 38, 30), (156, 54, 40), (194, 76, 52), (222, 116, 84)],
    iron_rust=[(98, 52, 34), (142, 78, 44), (180, 108, 62), (210, 146, 92)],
    iron_grey=[(84, 92, 104), (118, 126, 136), (152, 158, 166), (186, 190, 194)],
    thatch=[(96, 72, 42), (138, 106, 60), (178, 146, 88), (212, 184, 120)],
    wall_cream=[(150, 128, 104), (196, 176, 144), (228, 212, 180)],
    wall_pink=[(150, 100, 92), (196, 140, 124), (224, 178, 156)],
    wall_ochre=[(160, 112, 66), (200, 150, 90), (226, 184, 124)],
    wall_white=[(170, 172, 180), (220, 220, 214), (246, 244, 236)],
    wall_teal=[(64, 120, 122), (92, 158, 156), (132, 192, 184)],
    mud=[(110, 70, 48), (150, 100, 66), (186, 136, 92)],
    earth=[(126, 58, 36), (168, 84, 50), (198, 116, 72), (222, 152, 104)],
    savanna=[(118, 104, 52), (160, 140, 70), (196, 172, 96), (226, 204, 132)],
    kanga=[(214, 60, 44), (240, 176, 40), (40, 120, 150), (110, 50, 130), (40, 140, 80)],
    skin_ea=(92, 58, 42), pole=[(70, 52, 40), (110, 86, 62)], tyre=(28, 26, 30),
    smoke=[(186, 186, 192), (222, 222, 224)],
)
# fewer inks (check.py ink_count): the shade trees and coffee share the forest / banana / acacia ramps
D.DAY.update(coffee=list(D.DAY["montane"]), mango=list(D.DAY["montane"]), raintree=list(D.DAY["banana"]),
             grevillea=list(D.DAY["acacia"][:3]))


def _lit_win(night, frac):
    return (lambda rng: night and rng.random() < frac)


def crown(dr, cx, cy, rx, ry, n, ramp, rng, lit, rmin=None, flat=False, gaps=0.1):
    J._crown_clusters(dr, cx, cy, rx, ry, max(2, int(n * 0.6)), ramp, rng, lit, rmin or S_MIN * 1.4, flat=flat, gaps=gaps)


# ---------------------------------------------------------------------------------------------- plants
def _dim(inks, ramp):
    """At night: no pale moon-edge top tone on stems / bark / dry fronds (they read as pale crosses)."""
    if not inks.night:
        return ramp
    return [ramp[0]] + [mix(ramp[0], c, 0.35) for c in ramp[1:]]


def _bn(inks, t):
    """Banana ramp; at night shifted a step down (pale moonlit fronds read as crosses)."""
    bn = D.hazed(inks, inks.ramp("banana"), t)
    if inks.night:
        bn = [mix(bn[0], (0, 0, 0), 0.15), bn[0], mix(bn[0], bn[1], 0.6), bn[1]]
    return bn


def grove_mass(dr, x0, x1, ybase, h, inks, rng, lit=-1, t=0.0, plants=0, ground=None):
    """A banana / home-garden grove as ONE mass: a dark seated body, a ragged top of frond clumps of graded sizes
    (bigger toward the sun side and the foot), the sun-side caps lit, a few torn frond tips breaking the outline,
    a cool contact shadow; `plants` articulated bananas stand at its front edge."""
    bn = _bn(inks, t)
    span = max(h, x1 - x0)
    if ground is not None:
        poly(dr, [(x0 - h * 0.1, ybase - 2), (x1 + h * 0.2, ybase - 2), (x1 + h * 0.5, ybase + h * 0.12),
                  (x0 + h * 0.2, ybase + h * 0.12)], mix(tuple(int(c * 0.6) for c in ground), (40, 50, 90), 0.2))
    lobes = []
    x = x0 + rng.uniform(0, h * 0.2)
    while x < x1:
        e = min(x - x0, x1 - x) / max(1.0, span * 0.5)            # 0 at the ends .. 1 in the middle
        r = h * rng.choice([rng.uniform(0.22, 0.3), rng.uniform(0.3, 0.4), rng.uniform(0.42, 0.55)], p=[0.35, 0.45, 0.2])
        top = ybase - h * (0.45 + 0.55 * min(1.0, e * 2.5) ** 0.6) * rng.choice([rng.uniform(0.6, 0.85), rng.uniform(0.85, 1.05), rng.uniform(1.1, 1.3)], p=[0.3, 0.5, 0.2])
        lobes.append((x, top + r * 0.6, r))
        x += r * rng.uniform(1.0, 1.5)
    # body down to the base
    pts = [(x0, ybase)] + [(lx, ly) for lx, ly, _ in lobes] + [(x1, ybase)]
    poly(dr, pts, bn[0])
    for lx, ly, r in lobes:
        poly(dr, blob(lx, ly, r * 1.15, r * 0.85, 9, rng, 0.28), bn[0])
    for lx, ly, r in lobes:
        side = (lx - (x0 + x1) / 2) * lit / max(1.0, span)
        if r * 0.7 >= S_MIN * 1.3:
            # the clump's lit leaves as 2 drooping paddles (banana blades), not a round cap
            for sgn in (1, -1):
                a = -math.pi / 2 + sgn * rng.uniform(0.7, 1.2)
                L = r * rng.uniform(1.0, 1.3)
                p0 = (lx + lit * r * 0.15, ly - r * 0.35)
                p1 = (p0[0] + math.cos(a) * L, p0[1] + math.sin(a) * L + L * 0.35)
                taper(dr, p0, p1, max(S_MIN, r * 0.5), max(S_MIN * 0.8, r * 0.25), bn[1] if sgn * lit > 0 else bn[0])
        if side > -0.15 and r * 0.4 >= S_MIN * 1.1:
            poly(dr, blob(lx + lit * r * 0.45, ly - r * 0.45, r * 0.42, r * 0.28, 7, rng, 0.2), bn[2])
    # torn frond tips breaking the top outline (two segments with a tear)
    for lx, ly, r in lobes:
        if r < S_MIN * 2.6 or rng.random() > 0.7:
            continue
        a = -math.pi / 2 + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1)
        L, w = r * 1.7, max(S_MIN, r * 0.4)
        p0 = (lx, ly - r * 0.5)
        for s, (f0, f1) in enumerate(((0.0, 0.48), (0.58, 1.0))):
            q0 = (p0[0] + math.cos(a) * L * f0, p0[1] + math.sin(a) * L * f0 + (f0 ** 2) * L * 0.4)
            q1 = (p0[0] + math.cos(a) * L * f1, p0[1] + math.sin(a) * L * f1 + (f1 ** 2) * L * 0.4)
            ww = w * (1.0 - 0.45 * f0)
            taper(dr, q0, q1, ww, ww * 0.7, bn[1] if (math.cos(a) * lit > 0) else bn[0])
    for j in range(plants):
        px = x0 + span * (0.15 + 0.7 * (j + rng.uniform(0.1, 0.9)) / max(1, plants))
        banana(dr, px, ybase + h * 0.05, h * rng.uniform(1.05, 1.35), inks, rng, lit, ground, t)


def banana(dr, x, y, h, inks, rng, lit=-1, ground=None, t=0.0):
    """Highland banana: a tapering pseudo-stem, 5-8 long arching fronds, each frond a midrib with segments of
    leaf blade split by tears (gaps), the inner fronds dark, sun-side fronds lit; one dry brown frond hanging."""
    bn = _bn(inks, t)
    st = _dim(inks, D.hazed(inks, inks.ramp("bstem"), t))
    dry = _dim(inks, D.hazed(inks, inks.ramp("banana_dry"), t))
    if inks.night:                       # night: dark silhouettes (pale stems read as bones)
        st = [mix(st[0], (8, 8, 20), 0.45), mix(st[0], (8, 8, 20), 0.3)]
        dry = [mix(dry[0], (8, 8, 20), 0.4), mix(dry[0], (8, 8, 20), 0.3)]
        bn = [mix(c, (8, 8, 20), 0.3) for c in bn]
    if ground is not None:
        ground_shadow(dr, x, y + 2, h * 0.7, ground, lit, h=max(4, h * 0.05))
    top = (x + rng.normal(0, h * 0.03), y - h * 0.55)
    taper(dr, (x, y), top, max(5.0, h * 0.1), max(4.0, h * 0.07), st[0])
    band(dr, (x + lit * h * 0.02, y), (top[0] + lit * h * 0.015, top[1]), max(4.0, h * 0.035), st[1])
    nf = int(rng.integers(7, 11))
    fronds = []
    for i in range(nf):
        u = (i + 0.5) / nf - 0.5
        ang = -math.pi / 2 + u * 2.8 + rng.uniform(-0.2, 0.2)
        L = h * rng.uniform(0.42, 0.6) * (1 - 0.2 * abs(u))
        fronds.append((abs(u), ang, L, u))
    fronds.sort(key=lambda f: f[0])     # upright fronds first (behind), outer fronds over them
    if rng.random() < 0.7:               # a dry frond hanging down along the stem
        a = math.pi / 2 + rng.choice([-1, 1]) * 0.35
        p1 = (top[0] + math.cos(a) * h * 0.28, top[1] + math.sin(a) * h * 0.28)
        taper(dr, top, p1, max(5.0, h * 0.08), 4.0, dry[0])
        band(dr, top, ((top[0] + p1[0]) / 2, (top[1] + p1[1]) / 2), max(4.0, h * 0.03), dry[1])
    for k, (_, ang, L, u) in enumerate(fronds):
        side = u * -lit
        col_back = bn[0] if abs(u) < 0.15 else bn[1]
        col_lit = bn[2] if side > -0.05 else bn[1]
        col_hi = bn[3] if side > 0.15 else bn[2]
        nseg = 5
        prev = top
        w = max(S_MIN, h * 0.15)
        for s in range(nseg):
            f = (s + 1) / nseg
            droop = (f ** 2) * 0.9 * (1 if abs(u) > 0.1 else 0.4)
            a = ang + droop * (1 if math.cos(ang) >= 0 else -1) * 0.9
            p = (top[0] + math.cos(ang) * L * f + math.cos(a) * 0.0,
                 top[1] + math.sin(ang) * L * f + droop * L * 0.35)
            ww = w * (1.0 - 0.55 * f) * (0.7 + 0.3 * math.sin(math.pi * f))
            dx, dy = p[0] - prev[0], p[1] - prev[1]
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / ln, dx / ln
            gap = 0.18 if (rng.random() < 0.45 and s > 0) else 0.0          # a tear between segments
            a0 = (prev[0] + dx * gap, prev[1] + dy * gap)
            # blade on both sides of the midrib, the upper half lit, the lower half in the frond's shade
            poly(dr, [a0, p, (p[0] + nx * ww * 0.6, p[1] + ny * ww * 0.6), (a0[0] + nx * ww, a0[1] + ny * ww)], col_back)
            poly(dr, [a0, p, (p[0] - nx * ww * 0.6, p[1] - ny * ww * 0.6), (a0[0] - nx * ww, a0[1] - ny * ww)], col_lit)
            if s in (1, 2) and ww > S_MIN * 0.9:
                poly(dr, [a0, ((a0[0] + p[0]) / 2, (a0[1] + p[1]) / 2),
                          (a0[0] - nx * ww * 0.7, a0[1] - ny * ww * 0.7)], col_hi)
            prev = p
        band(dr, top, prev, 4.0, bn[0] if k % 2 else st[1])
    # a hanging purple bell / fruit bunch on some
    if rng.random() < 0.3 and h > 40:
        bx, by = top[0] + lit * -h * 0.06, top[1] + h * 0.1
        poly(dr, blob(bx, by, h * 0.05, h * 0.08, 7, rng, 0.15), bn[1])
        poly(dr, blob(bx, by + h * 0.09, h * 0.03, h * 0.045, 6, rng, 0.15), (110, 46, 70) if not inks.night else D.nightify((110, 46, 70)))


def banana_grove(dr, x0, x1, y_of, h, inks, rng, lit=-1, t=0.0, density=0.8):
    """A grove: bananas in two or three overlapping rows, graded sizes, back rows hazier and darker."""
    span = max(1.0, x1 - x0)
    n = max(2, int(span / (h * 0.42) * density))
    pts = []
    for _ in range(n):
        x = rng.uniform(x0, x1)
        row = rng.random()
        pts.append((y_of(x) - row * h * 0.18, x, row))
    pts.sort()
    # the grove's seated body: a dark mass of back leaves with a ragged top, so the plants read as one clump
    bn = D.hazed(inks, inks.ramp("banana"), t + 0.05)
    xm, ym = (x0 + x1) / 2, y_of((x0 + x1) / 2)
    poly(dr, blob(xm, ym - h * 0.28, span * 0.55 + h * 0.2, h * 0.3, 14, rng, 0.25, flat=ym + 2), bn[0])
    poly(dr, blob(xm + lit * span * 0.12, ym - h * 0.38, span * 0.35 + h * 0.1, h * 0.16, 10, rng, 0.3), bn[1])
    for y, x, row in pts:
        banana(dr, x, y, h * rng.uniform(0.75, 1.15) * (1 - 0.2 * row), inks, rng, lit, None, t + row * 0.08)


def coffee_row(dr, x0, x1, y, h, inks, rng, lit=-1, t=0.0, ground=None):
    """A row of pruned coffee bushes: each a dark glossy mound of 4-6 lobes, a mid layer, a few bright leaf glints
    on the sun side; bushes touch in a hedge-like row with notches between them and a shadow strip under them."""
    cf = D.hazed(inks, inks.ramp("coffee"), t)
    if ground is not None:
        poly(dr, [(x0, y - 1), (x1, y - 1), (x1 + h * 0.3, y + h * 0.16), (x0 + h * 0.3, y + h * 0.16)],
             mix(tuple(int(c * 0.62) for c in ground), (40, 50, 90), 0.18))
    x = x0
    while x < x1:                                  # each bush one dark mound + one lit cap (no sub-3-px glints)
        w = h * rng.uniform(0.8, 1.1)
        cx = x + w / 2
        poly(dr, blob(cx, y - h * 0.4, w * 0.6, h * 0.45, 9, rng, 0.2, flat=y), cf[0])
        if w * 0.3 >= S_MIN * 1.2:
            poly(dr, blob(cx + lit * w * 0.15, y - h * 0.62, w * 0.36, h * 0.2, 8, rng, 0.2), cf[1])
        if w * 0.16 >= S_MIN * 1.2:
            poly(dr, blob(cx + lit * w * 0.25, y - h * 0.7, w * 0.16, h * 0.1, 6, rng, 0.2), cf[2])
        x += w * rng.uniform(0.85, 1.0)


def montane_stand(dr, x0, x1, ytop_of, ybot, h, inks, rng, lit=-1, t=0.0):
    """Montane forest stand: a dark mass seated low, a ragged top of crowns of graded sizes (bigger emergent
    camphor crowns, smaller under-crowns), crowns lit on the sun side, a dark gully where the stand splits."""
    mf = D.hazed(inks, inks.ramp("montane"), t)
    y0 = ytop_of((x0 + x1) / 2)
    rows = []
    y = y0
    while y < ybot:
        f = (y - y0) / max(1.0, ybot - y0)
        rows.append((y, h * (0.55 + 0.9 * f)))
        y += h * (0.5 + 0.7 * f)
    for y, r0 in rows:                       # far rows first; the stand narrows (ragged sides) toward its foot
        x = x0 + rng.uniform(0, r0)
        while x < x1 - r0 * 0.5:
            if rng.random() < 0.22:          # a clearing / gully gap
                x += r0 * rng.uniform(1.2, 2.2)
                continue
            r = r0 * rng.choice([rng.uniform(0.6, 0.85), rng.uniform(0.85, 1.1), rng.uniform(1.2, 1.5)], p=[0.35, 0.45, 0.2])
            cy = y + rng.normal(0, r0 * 0.15)
            crown(dr, x, cy, r, r * 0.7, max(2, int(r / 10)), mf, rng, lit, rmin=S_MIN * 1.6, gaps=0.05)
            x += r * rng.uniform(1.0, 1.5)


def grevillea(dr, x, y, h, inks, rng, lit=-1, ground=None, t=0.0):
    """Silky oak shading the coffee: a tall straight grey trunk, a narrow ragged column of clusters."""
    gv = D.hazed(inks, inks.ramp("grevillea"), t)
    bk = _dim(inks, D.hazed(inks, inks.ramp("bark"), t))
    if ground is not None:
        ground_shadow(dr, x, y + 2, h * 0.3, ground, lit, h=max(4, h * 0.03))
    taper(dr, (x, y), (x, y - h * 0.95), max(5.0, h * 0.045), 4.0, bk[1])
    for k in range(5):
        f = 0.3 + k * 0.15
        crown(dr, x + rng.normal(0, h * 0.03), y - h * f - h * 0.08, h * 0.13 * (1.1 - f * 0.6), h * 0.08,
              3, gv, rng, lit, gaps=0.15)


def acacia(dr, x, y, h, inks, rng, lit=-1, ground=None, t=0.0, tiers=None):
    """Umbrella thorn: a short trunk forking into 3-4 limbs that spread up and out, a flat layered canopy of many
    small leaf clusters in 2-3 tiers (dark undersides, lit flat tops), limbs showing in the gaps between tiers."""
    ac = D.hazed(inks, inks.ramp("acacia"), t)
    bk = _dim(inks, D.hazed(inks, inks.ramp("bark"), t))
    W = h * rng.uniform(1.5, 1.9)
    if ground is not None:
        ground_shadow(dr, x, y + 2, W * 0.8, ground, lit, h=max(4, h * 0.05))
    fork = (x + rng.normal(0, h * 0.03), y - h * 0.32)
    tw = max(5.0, h * 0.07)
    taper(dr, (x, y), fork, tw, tw * 0.75, bk[0])
    band(dr, (x + lit * tw * 0.2, y), (fork[0] + lit * tw * 0.2, fork[1]), max(4.0, tw * 0.3), bk[2])
    tiers = tiers or int(rng.integers(2, 4))
    ctop = y - h
    limbs = []
    for k in range(int(rng.integers(3, 5))):
        u = (k + 0.5) / 4 - 0.5
        end = (x + u * W * 0.8 + rng.normal(0, W * 0.04), ctop + h * rng.uniform(0.12, 0.3))
        mid = ((fork[0] + end[0]) / 2 + u * W * 0.1, (fork[1] + end[1]) / 2 - h * 0.02)
        taper(dr, fork, mid, tw * 0.6, tw * 0.45, bk[0])
        taper(dr, mid, end, tw * 0.45, 4.0, bk[0])
        limbs.append(end)
    for i in range(tiers):
        f = i / max(1, tiers - 1) if tiers > 1 else 0
        ty = ctop + h * 0.22 - f * h * 0.2
        tw_ = W * (0.55 - 0.13 * f) * rng.uniform(0.9, 1.1)
        tx = x + rng.normal(0, W * 0.05)
        th = h * 0.09
        n = max(5, int(tw_ / max(S_MIN * 1.4, h * 0.11)))
        cl = []
        for _ in range(n):
            px = tx + rng.uniform(-1, 1) * tw_ * (1 - 0.15 * rng.random())
            py = ty + rng.normal(0, th * 0.35)
            r = max(S_MIN * 0.9, h * rng.uniform(0.06, 0.11))
            cl.append((px, py, r))
        for px, py, r in cl:
            poly(dr, blob(px, py + r * 0.25, r * 1.5, r * 0.62, 8, rng, 0.25), ac[0])
        for px, py, r in cl:
            poly(dr, blob(px + lit * r * 0.15, py - r * 0.05, r * 1.25, r * 0.45, 8, rng, 0.25), ac[1])
        for px, py, r in cl:
            if (px - tx) * -lit > -tw_ * 0.4 and r * 0.4 >= S_MIN * 0.5:
                poly(dr, blob(px + lit * r * 0.35, py - r * 0.3, r * 0.8, r * 0.25, 7, rng, 0.2), ac[2])
        for px, py, r in cl[::3]:
            if (px - tx) * -lit > 0 and r * 0.3 >= S_MIN * 0.5:
                poly(dr, blob(px + lit * r * 0.5, py - r * 0.4, r * 0.45, max(3.0, r * 0.16), 6, rng, 0.2), ac[3])


def shade_tree(dr, x, y, h, inks, rng, lit=-1, ground=None, t=0.0, kind="mango"):
    """Town shade trees. mango: a dense dark dome; raintree: a wide flat umbrella on spreading limbs; flame: an
    umbrella crown of green with clusters of scarlet flowers on top; jacaranda: an open crown of violet clusters."""
    bk = _dim(inks, D.hazed(inks, inks.ramp("bark"), t))
    if ground is not None:
        ground_shadow(dr, x, y + 2, h * 0.95, ground, lit, h=max(4, h * 0.06))
    if kind == "mango":
        J._branches(dr, x, y, h * 0.7, h * 0.18, bk[0], bk[1], rng, 3, w0=max(5.0, h * 0.07))
        rp = D.hazed(inks, inks.ramp("mango"), t)
        crown(dr, x, y - h * 0.62, h * 0.42, h * 0.34, max(6, int(h / 5)), rp, rng, lit, gaps=0.04)
        return
    spread = h * (0.75 if kind == "raintree" else 0.55)
    J._branches(dr, x, y, h * 0.85, spread * 0.5, bk[0], bk[1], rng, 4, w0=max(5.0, h * 0.065))
    green = D.hazed(inks, inks.ramp("raintree" if kind != "jacaranda" else "acacia"), t)
    cy = y - h * 0.72
    if kind == "jacaranda":
        vi = D.hazed(inks, inks.ramp("jacaranda"), t)
        crown(dr, x, cy, spread * 0.8, h * 0.24, max(6, int(h / 5)), green, rng, lit, flat=True, gaps=0.3)
        crown(dr, x, cy - h * 0.04, spread * 0.85, h * 0.22, max(6, int(h / 4)), vi, rng, lit, flat=True, gaps=0.2)
        return
    crown(dr, x, cy, spread, h * 0.2, max(7, int(h / 4)), green, rng, lit, flat=True, gaps=0.15)
    if kind == "flame":
        fl = D.hazed(inks, inks.ramp("flame"), t)
        for _ in range(max(4, int(h / 9))):
            fx = x + rng.uniform(-0.85, 0.85) * spread
            fy = cy - h * rng.uniform(0.02, 0.16)
            r = max(S_MIN, h * rng.uniform(0.06, 0.1))
            poly(dr, blob(fx, fy + r * 0.2, r * 1.3, r * 0.7, 8, rng, 0.25), fl[0])
            poly(dr, blob(fx + lit * r * 0.2, fy - r * 0.1, r, r * 0.5, 7, rng, 0.25), fl[1])
            if r * 0.5 >= S_MIN * 0.6:
                poly(dr, blob(fx + lit * r * 0.4, fy - r * 0.3, r * 0.5, r * 0.28, 6, rng, 0.2), fl[2])


# ---------------------------------------------------------------------------------------------- buildings
def _iron_roof(dr, pts_lit, pts_shade, ramp, rng, ribs_from, ribs_to, n, rust=None):
    """A corrugated sheet: the lit plane, the shade plane, rib bands across the lit plane, a few rust patches."""
    poly(dr, pts_shade, ramp[0])
    poly(dr, pts_lit, ramp[2])
    (ax, ay), (bx, by) = ribs_from
    (cx, cy), (dx, dy) = ribs_to
    for i in range(1, n):
        f = i / n
        p0 = (ax + (bx - ax) * f, ay + (by - ay) * f)
        p1 = (cx + (dx - cx) * f, cy + (dy - cy) * f)
        band(dr, p0, p1, 4.0, ramp[1])
    if rust is not None and rng.random() < 0.6:
        f = rng.uniform(0.2, 0.7)
        p0 = (ax + (bx - ax) * f, ay + (by - ay) * f)
        p1 = (cx + (dx - cx) * f, cy + (dy - cy) * f)
        mx, my = (p0[0] * 0.6 + p1[0] * 0.4), (p0[1] * 0.6 + p1[1] * 0.4)
        r = max(S_MIN, math.hypot(bx - ax, by - ay) * 0.12)
        poly(dr, blob(mx, my, r * 1.4, r * 0.7, 7, rng, 0.25), rust)


def house(dr, x, y, s, inks, rng, lit=-1, ground=None, frac=0.7, roof="iron_red", wall="wall_cream",
          storeys=1, hip=None):
    """Low concrete house in three-quarter view: lit long front, shaded receding end wall, shallow corrugated
    iron roof (hip or gable) with overhanging eaves, rib bands and rust patches, a cool eave shadow on the
    walls, framed windows and a door (windows lit 60-80 % at night), a step and a contact shadow."""
    wl = inks.ramp(wall)
    rf = inks.ramp(roof)
    rust = inks.ramp("iron_rust")[1]
    w = s
    dp = s * rng.uniform(0.4, 0.6)
    rx, ry = dp * 0.62, -dp * 0.26
    if lit > 0:
        rx = -rx
    hw = s * (0.32 if storeys == 1 else 0.58)
    if ground is not None:
        ground_shadow(dr, x + w * 0.5 + rx * 0.4, y + 2, (w + abs(rx)) * 1.15, ground, lit, h=max(5, hw * 0.2))
    xl, xr = x, x + w
    yt = y - hw
    xe = xr if rx > 0 else xl          # the receding end is on the shade side
    poly(dr, [(xe, y), (xe + rx, y + ry), (xe + rx, yt + ry), (xe, yt)], wl[0])
    poly(dr, [(xl, y), (xr, y), (xr, yt), (xl, yt)], wl[2])
    # plinth band
    pl = max(4.0, hw * 0.12)
    poly(dr, [(xl, y), (xr, y), (xr, y - pl), (xl, y - pl)], mix(wl[1], inks.ramp("earth")[1], 0.45))
    # windows and door
    lw = _lit_win(inks.night, frac)
    nb = max(2, int(w / max(14.0, s * 0.24)))
    fw, fh = max(7.0, w * 0.1), max(8.0, hw * (0.32 if storeys == 1 else 0.18))
    di = int(rng.integers(0, nb))
    for row in range(storeys):
        wy = y - hw * (0.5 if storeys == 1 else (0.28 + 0.48 * row))
        for i in range(nb):
            fx = xl + w * (i + 0.5) / nb - fw / 2
            if row == 0 and i == di:
                dc = inks.ramp("iron_grey")[0] if not inks.night else (D.WINDOW_LIT if lw(rng) else D.nightify((40, 34, 30)))
                poly(dr, [(fx - 2, y - pl), (fx + fw + 2, y - pl), (fx + fw + 2, y - hw * 0.68), (fx - 2, y - hw * 0.68)],
                     mix(wl[0], (30, 30, 40), 0.3))
                poly(dr, [(fx + 1, y - pl), (fx + fw + 1, y - pl), (fx + fw + 1, y - hw * 0.64), (fx + 1, y - hw * 0.64)], dc)
                continue
            if rng.random() < 0.3:
                continue
            poly(dr, [(fx - 3, wy - fh / 2 - 3), (fx + fw + 3, wy - fh / 2 - 3), (fx + fw + 3, wy + fh / 2 + 3),
                      (fx - 3, wy + fh / 2 + 3)], wl[0])
            c = D.WINDOW_LIT if lw(rng) else inks.ink("window")
            poly(dr, [(fx, wy - fh / 2), (fx + fw, wy - fh / 2), (fx + fw, wy + fh / 2), (fx, wy + fh / 2)], c)
    # roof
    o = max(5.0, s * 0.08)
    rh = s * (0.26 if hip is None else 0.3)
    el, er = (xl - o, yt + o * 0.3), (xr + o, yt + o * 0.3)
    ee = (xe + rx + (o if rx > 0 else -o), yt + o * 0.3 + ry)
    rl = (xl + w * 0.22 + rx * 0.5, yt - rh + ry * 0.5)
    rr = (xr - w * 0.22 + rx * 0.5, yt - rh + ry * 0.5)
    # veranda: a deep shadow under the front eave over the left part of the front, lit posts, a floor slab
    if w >= 30:
        vx0, vx1 = (xl, xl + w * 0.55) if rx > 0 else (xr - w * 0.55, xr)
        vh = hw * 0.62
        poly(dr, [(vx0, y - pl), (vx1, y - pl), (vx1, yt), (vx0, yt)], mix(wl[0], (24, 26, 48), 0.5))
        for k in range(2):
            px = vx0 + (vx1 - vx0) * (0.1 + 0.8 * k)
            band(dr, (px, y - pl), (px, yt), max(4.0, w * 0.035), wl[1])
        poly(dr, [(vx0 - 2, y), (vx1 + 2, y), (vx1 + 2, y - pl), (vx0 - 2, y - pl)], mix(wl[1], (90, 90, 90), 0.3))
        del vh
    # eave shadow on the walls
    es = max(5.0, hw * 0.16)
    poly(dr, [(xl, yt), (xr, yt), (xr, yt + es), (xl, yt + es)], mix(wl[0], (30, 36, 70), 0.4))
    poly(dr, [(xe, yt), (xe + rx, yt + ry), (xe + rx, yt + ry + es), (xe, yt + es)], mix(wl[0], (30, 36, 70), 0.55))
    # back (end) hip plane in shade, the front plane lit with ribs
    end_tip = rr if rx > 0 else rl
    end_e = er if rx > 0 else el
    poly(dr, [end_e, ee, end_tip], rf[0])
    _iron_roof(dr, [el, er, rr, rl], [end_e, ee, end_tip], rf, rng, (el, rl), (er, rr), max(3, int(w / 10)), rust)
    # eave lip
    band(dr, el, er, max(4.0, o * 0.4), rf[3])
    return dict(chimney=(rr[0], rr[1]))


def hut(dr, x, y, s, inks, rng, lit=-1, ground=None, frac=0.7):
    """Round Chagga hut: mud walls (lit side / shade side), a tall conical thatch in overlapping courses with a
    finial, a dark doorway."""
    md, th = inks.ramp("mud"), inks.ramp("thatch")
    w = s
    hw = s * 0.32
    if ground is not None:
        ground_shadow(dr, x, y + 2, w * 1.25, ground, lit, h=max(5, hw * 0.2))
    poly(dr, [(x - w / 2, y), (x + w / 2, y), (x + w / 2, y - hw), (x - w / 2, y - hw)], md[1])
    poly(dr, [(x - lit * w / 2, y), (x - lit * w * 0.1, y), (x - lit * w * 0.1, y - hw), (x - lit * w / 2, y - hw)], md[0])
    dc = (D.WINDOW_LIT if (inks.night and rng.random() < frac) else inks.ink("window"))
    poly(dr, [(x - w * 0.08, y), (x + w * 0.08, y), (x + w * 0.08, y - hw * 0.75), (x - w * 0.08, y - hw * 0.75)], dc)
    ty = y - hw
    apex = (x, ty - s * 0.6)
    poly(dr, [(x - w * 0.62, ty + s * 0.05), (x + w * 0.62, ty + s * 0.05), apex], th[1])
    poly(dr, [(x + lit * w * 0.62, ty + s * 0.05), (x + lit * w * 0.05, ty + s * 0.05), apex], th[2])
    poly(dr, [(x - lit * w * 0.62, ty + s * 0.05), (x - lit * w * 0.25, ty + s * 0.05), apex], th[0])
    for k in range(1, 3):
        f = k / 3
        yy = ty + s * 0.05 - f * s * 0.6 * 0.95
        ww = w * 0.62 * (1 - f)
        band(dr, (x - ww, yy + 2), (x + ww, yy + 2), 4.0, th[0])
        band(dr, (x + lit * ww, yy), (x + lit * ww * 0.1, yy), 4.0, th[3])
    band(dr, apex, (apex[0], apex[1] - s * 0.1), max(4.0, s * 0.05), th[0])
    return dict(chimney=apex)


def church(dr, x, y, s, inks, rng, lit=-1, ground=None, frac=0.7):
    """Church: a white nave with a red iron gable roof, tall arched windows, and a square tower with belfry
    openings, a pyramid roof and a cross."""
    house(dr, x, y, s * 1.4, inks, rng, lit, ground, frac, roof="iron_red", wall="wall_white")
    wl = inks.ramp("wall_white")
    rf = inks.ramp("iron_red")
    tw = s * 0.34
    tx = x - tw * 0.2 if lit < 0 else x + s * 1.4 - tw * 0.8
    th = s * 1.25
    poly(dr, [(tx, y), (tx + tw, y), (tx + tw, y - th), (tx, y - th)], wl[2])
    sx = tx + tw if lit < 0 else tx
    poly(dr, [(sx, y), (sx - lit * tw * 0.35, y - tw * 0.12), (sx - lit * tw * 0.35, y - th - tw * 0.12), (sx, y - th)], wl[0])
    for k, f in enumerate((0.45, 0.82)):
        yy = y - th * f
        poly(dr, [(tx + tw * 0.3, yy), (tx + tw * 0.7, yy), (tx + tw * 0.7, yy - th * 0.1), (tx + tw * 0.5, yy - th * 0.14),
                  (tx + tw * 0.3, yy - th * 0.1)],
             (D.WINDOW_LIT if (inks.night and k == 0) else inks.ink("window")))
    band(dr, (tx - 3, y - th), (tx + tw + 3, y - th), max(4.0, s * 0.04), wl[1])
    apex = (tx + tw / 2 - lit * tw * 0.12, y - th - tw * 0.85)
    poly(dr, [(tx - 3, y - th), (tx + tw + 3, y - th), apex], rf[1])
    poly(dr, [(tx + (tw + 3 if lit > 0 else -3), y - th), (tx + tw / 2, y - th), apex], rf[2])
    band(dr, apex, (apex[0], apex[1] - s * 0.22), 4.0, wl[0])
    band(dr, (apex[0] - s * 0.06, apex[1] - s * 0.15), (apex[0] + s * 0.06, apex[1] - s * 0.15), 4.0, wl[0])


def power_pole(dr, x, y, h, inks, rng, lit=-1):
    pc = inks.ramp("pole")
    taper(dr, (x, y), (x, y - h), max(4.0, h * 0.05), 4.0, pc[0])
    band(dr, (x + lit * 2, y), (x + lit * 2, y - h), 4.0, pc[1]) if h * 0.05 > 6 else None
    band(dr, (x - h * 0.16, y - h * 0.92), (x + h * 0.16, y - h * 0.92), max(4.0, h * 0.035), pc[0])
    for dx in (-0.13, 0.0, 0.13):
        poly(dr, blob(x + dx * h, y - h * 0.95, max(3.0, h * 0.025), max(3.0, h * 0.03), 5, rng, 0.1),
             inks.ramp("iron_grey")[2])


def road(dr, pts_w, inks, rng):
    """Red laterite road: (x, y, half width) points; a darker body, a lit crown band, rut lines and gravel."""
    er = inks.ramp("earth")
    poly(dr, [(x, y - w * 0.18) for x, y, w in pts_w] + [(x + w, y + w * 0.12) for x, y, w in pts_w[::-1]], er[0])
    poly(dr, [(x - w, y - w * 0.12) for x, y, w in pts_w] + [(x + w * 0.9, y + w * 0.08) for x, y, w in pts_w[::-1]], er[1])
    poly(dr, [(x - w * 0.5, y - w * 0.06) for x, y, w in pts_w] + [(x + w * 0.35, y + w * 0.02) for x, y, w in pts_w[::-1]], er[2])
    for (x, y, w) in pts_w[1:-1]:
        if rng.random() < 0.7:
            poly(dr, blob(x + rng.normal(0, w * 0.4), y + rng.normal(0, w * 0.04), max(S_MIN, w * 0.16),
                          max(S_MIN * 0.5, w * 0.035), 6, rng, 0.2), er[3] if rng.random() < 0.5 else er[0])


def person(dr, x, y, s, inks, rng, lit=-1, ground=None, kanga=0, load=False, face=1):
    """A walker in a kanga: legs in stride, a wrapped cloth of two kanga colours with a border band, a lit side,
    a head with a headscarf; some carry a bundle or a basket on the head."""
    kc = inks.ramp("kanga")
    c1, c2 = kc[kanga % len(kc)], kc[(kanga + 2) % len(kc)]
    sk = inks.ink("skin_ea")
    if ground is not None:
        ground_shadow(dr, x, y, s * 0.5, ground, lit, h=s * 0.05)
    hip = (x, y - s * 0.45)
    taper(dr, (x, y - s * 0.3), (x + face * s * 0.11, y), max(4.0, s * 0.08), 4.0, sk)
    taper(dr, (x, y - s * 0.3), (x - face * s * 0.08, y), max(4.0, s * 0.08), 4.0, mix(sk, (0, 0, 0), 0.3))
    sh = (x + face * s * 0.03, y - s * 0.82)
    poly(dr, [(x - s * 0.15, y - s * 0.22), (x + s * 0.15, y - s * 0.22), (sh[0] + s * 0.12, sh[1]), (sh[0] - s * 0.12, sh[1])], c1)
    band(dr, (x - s * 0.15, y - s * 0.27), (x + s * 0.15, y - s * 0.27), max(4.0, s * 0.06), c2)
    poly(dr, [(x + lit * s * 0.15, y - s * 0.22), (sh[0] + lit * s * 0.12, sh[1]), (sh[0] + lit * s * 0.03, sh[1]),
              (x + lit * s * 0.04, y - s * 0.22)], mix(c1, (255, 240, 220) if not inks.night else D.MOON_EDGE, 0.3))
    poly(dr, blob(sh[0], sh[1] - s * 0.09, s * 0.075, s * 0.085, 8, rng, 0.05), sk)
    poly(dr, blob(sh[0], sh[1] - s * 0.15, s * 0.09, s * 0.05, 6, rng, 0.08), c2)
    if load:
        poly(dr, blob(sh[0], sh[1] - s * 0.24, s * 0.14, s * 0.07, 7, rng, 0.15), inks.ramp("thatch")[2])


def boda(dr, x, y, s, inks, rng, lit=-1, ground=None, face=1):
    """Boda-boda: a motorbike (two wheels with lit hubs, tank, seat, headlamp) with a rider and a passenger."""
    ty = inks.ink("tyre")
    gr = inks.ramp("iron_grey")
    rd = inks.ramp("iron_red")
    if ground is not None:
        ground_shadow(dr, x, y, s * 1.2, ground, lit, h=s * 0.06)
    r = s * 0.18
    for wx in (x - face * s * 0.38, x + face * s * 0.38):
        poly(dr, blob(wx, y - r, r, r, 10, rng, 0.03), ty)
        poly(dr, blob(wx, y - r, r * 0.42, r * 0.42, 8, rng, 0.03), gr[2])
    poly(dr, [(x - face * s * 0.35, y - r * 1.2), (x + face * s * 0.3, y - r * 1.2), (x + face * s * 0.2, y - s * 0.42),
              (x - face * s * 0.25, y - s * 0.42)], rd[1])
    band(dr, (x + face * s * 0.38, y - r), (x + face * s * 0.28, y - s * 0.55), 4.0, gr[1])
    poly(dr, blob(x + face * s * 0.3, y - s * 0.5, s * 0.05, s * 0.04, 6, rng, 0.1),
         D.WINDOW_LIT if inks.night else gr[3])
    for k, (dx, c) in enumerate(((0.05, 1), (-0.22, 3))):
        px = x + face * s * dx
        kc = inks.ramp("kanga")[c]
        poly(dr, [(px - s * 0.1, y - s * 0.42), (px + s * 0.1, y - s * 0.42), (px + face * s * 0.06, y - s * 0.85),
                  (px - s * 0.1, y - s * 0.82)], kc)
        poly(dr, blob(px + face * s * 0.02, y - s * 0.93, s * 0.07, s * 0.08, 8, rng, 0.05),
             inks.ink("skin_ea") if k else gr[0])
        taper(dr, (px, y - s * 0.42), (px + face * s * 0.1, y - s * 0.12), max(4.0, s * 0.06), 4.0, (40, 40, 56))


def smoke(dr, x, y, s, inks, rng, lit=-1):
    """A plume of 3-4 rising puffs (shade body, lit side) drifting right."""
    sm = inks.ramp("smoke")
    for k in range(4):
        f = k / 3
        px, py = x + f * s * 0.5 + rng.normal(0, s * 0.03), y - f * s
        r = max(S_MIN, s * (0.1 + 0.08 * f))
        poly(dr, blob(px, py, r, r * 0.8, 8, rng, 0.2), sm[0])
        if r * 0.6 >= S_MIN:
            poly(dr, blob(px + lit * r * 0.25, py - r * 0.2, r * 0.6, r * 0.45, 7, rng, 0.2), sm[1])
