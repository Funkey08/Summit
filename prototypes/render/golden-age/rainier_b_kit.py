"""rainier_b_kit: the near shore of Reflection Lakes for Rainier alternative B (FROM THE PHOTOGRAPHS).

Drawn from references/rainier ref-1 (the true viewpoint: a low sedge tongue, a small pale gravel patch with flat
stones at the waterline, a young fir cut by the frame) and ref-3 (a low sedge/heather mat ending in a dark peaty lip
over the water, red-green huckleberry patches, tight groups of very narrow subalpine firs with short drooping tiers).
Imported only by rainier.py. Flat planes, 2-3 tones per object, no texture fields.
`light` = +1: sun from the right (this scene).
"""
import math
import random

from poster import path, smooth_path


def _rng(seed):
    return random.Random(seed * 7919 + 101)


# ------------------------------------------------------------------ the framing firs
def frame_fir(s, x, y, h, I, seed, light=1, lean=0.0, hwk=1.0):
    """A near subalpine fir (Abies lasiocarpa) in the poster language: a narrow ragged spire of many short drooping
    branch tiers and a thin spike leader. The two sides' tiers are spaced independently (never mirrored chevrons).
    Three tones: the shade side in shade, the sun side in mid (one plane, split at the stem), the drooping upper face
    of some sun-side tiers lit (most high in the crown)."""
    g = _rng(seed)
    hw = h * g.uniform(0.08, 0.095) * hwk
    lead = h * g.uniform(0.045, 0.06)
    crown = h - lead
    n = max(8, int(crown / g.uniform(14, 19)))
    top_y = y - h

    def sx(yy):                     # stem x at height yy (a slight lean)
        return x + lean * (y - yy)

    def side(sg):
        pts = []
        tiers = []
        off = g.uniform(0.0, 0.6)
        ys = []
        for i in range(n):
            t = (i + off + g.uniform(-0.38, 0.38)) / (n + 0.6)
            ys.append(min(0.97, max(0.0, t)))
        ys.sort()
        ys.append(1.0)
        for i in range(n):
            t0, t1 = ys[i], ys[i + 1]
            y0 = top_y + lead + crown * t0
            st = crown * (t1 - t0)
            prof = (0.14 + 0.86 * min(1.0, (t0 + 0.03) / 0.55) ** 0.8) * (1 - 0.12 * t0)
            w = hw * prof * g.uniform(0.6, 1.25)
            r_ = g.random()
            if i > 2 and r_ < 0.12:
                w *= 0.6                   # a short tier: a gap in the outline
            elif i > 3 and r_ > 0.88:
                w *= 1.3                   # a longer bough reaching out
            dr = g.uniform(0.5, 1.0)
            c = sx(y0)
            a = (c + sg * w * 0.18, y0)
            b = (c + sg * w * 0.64, y0 + st * (0.06 + 0.1 * dr))
            tip = (c + sg * w, y0 + st * (0.7 + 0.4 * dr))
            u = (c + sg * w * 0.56, y0 + st * 0.92)
            pts += [a, b, tip, u]
            tiers.append((a, b, tip, u, c))
        return pts, tiers

    R, TR = side(1)
    L, TL = side(-1)
    tip = (sx(top_y) + g.uniform(-0.5, 0.5), top_y)
    lw = max(1.4, h * 0.0055)
    foot = [(x + hw * 0.2, y + 2), (x - hw * 0.2, y + 2)]
    s.p(path([tip, (sx(top_y + lead) + lw, top_y + lead)] + R + foot + L[::-1] + [(sx(top_y + lead) - lw, top_y + lead)]),
        I["shade"])
    sun, TS = (R, TR) if light > 0 else (L, TL)
    stem = [(sx(top_y + lead) + light * 0.3, top_y + lead)]
    s.p(path([tip] + stem + sun + [(x + light * hw * 0.2, y + 2), (x + light * 0.3, y + 2)]), I["mid"])
    for i, (a, b, tp, u, c) in enumerate(TS):
        if g.random() > (0.75 - 0.5 * i / n):
            continue
        m = (b[0] + (tp[0] - b[0]) * 0.45, b[1] + (tp[1] - b[1]) * 0.45)
        s.p(path([(c + light * 0.8, a[1] + 1.0), a, b, m, (b[0] - light * 1.0, b[1] + (tp[1] - b[1]) * 0.35 + 1.0),
                  (a[0] + (b[0] - a[0]) * 0.2, a[1] + (b[1] - a[1]) * 0.7 + 1.5)]), I["lit"])
    return tip


# ------------------------------------------------------------------ low shrubs and sedge
def huck_patch(s, x, y, w, h, I, seed, light=1, red=False):
    """A low huckleberry/heather patch (ref-3): a low mound whose top is a run of small uneven crowns (not round
    garden lobes), in three planes of ONE colour family: the shrub's shade body, the sun-side upper face, and a lit
    crest on two or three sunward crowns. `red` draws an autumn-red shrub (ref-3's scarlet huckleberry), else green."""
    g = _rng(seed + 5)
    if red:
        sh, md, lt = I["red_sh"], I["red"], I["red_lit"]
    else:
        sh, md, lt = I["shade"], I["mid"], I["lit"]
    n = g.randint(5, 6)
    top = []
    for i in range(n + 1):
        u = i / n
        env = math.sin(math.pi * (0.04 + 0.92 * u)) ** 0.6
        hh = h * env * g.uniform(0.8, 1.0)
        top.append((x - w / 2 + w * u, y - hh))
        if i < n:          # a shallow dip between crowns
            top.append((x - w / 2 + w * (u + 0.5 / n) + g.uniform(-0.12, 0.12) * w / n, y - hh * g.uniform(0.84, 0.92)))
    out = [(x - w / 2 - 2, y + 1)] + top + [(x + w / 2 + 2, y + 1)]
    s.p(smooth_path(out), sh)
    # the sun-side upper face: the crowns right of the shrub's middle, cut by a gentle lower edge
    sun = [p for p in top[1:-1] if (p[0] - (x - w * 0.2)) * light > 0]
    if len(sun) >= 3:
        lo = [(px, min(y - 1, py + h * g.uniform(0.38, 0.48))) for px, py in sun[::-1]]
        s.p(smooth_path(sun + lo), md)
    # the lit crest: a thin crescent on a couple of sunward crowns
    crowns = [top[j] for j in range(2, len(top) - 2, 2) if (top[j][0] - x) * light > -w * 0.1]
    for (cx, cy) in crowns[:2]:
        cw = w / n * 0.42
        s.p(smooth_path([(cx - cw, cy + h * 0.1), (cx - cw * 0.3, cy + 0.6), (cx + cw * 0.5, cy + 1.2),
                         (cx + cw, cy + h * 0.14), (cx, cy + h * 0.12)]), lt)


def sedge(s, x, y, h, I, seed, light=1, n=9, spread=1.0):
    """A sedge clump at the bank's lip: long narrow arching blades from one foot, unequal in length, leaning
    outward; the shade-side blades in shade, the rest in mid, two or three lit."""
    g = _rng(seed + 11)
    blades = []
    for i in range(n):
        u = (i + g.uniform(0.25, 0.75)) / n - 0.5
        ang = u * 1.5 * spread + g.uniform(-0.1, 0.1)
        L = h * g.uniform(0.6, 1.0) * (1 - abs(u) * 0.6)
        bw = max(1.6, h * g.uniform(0.04, 0.06))
        blades.append((u, ang, L, bw))
    blades.sort(key=lambda b: -abs(b[0]))
    for (u, ang, L, bw) in blades:
        bx = x + u * h * 0.25
        mx, my = bx + math.sin(ang) * L * 0.55, y - math.cos(ang) * L * 0.6
        tx, ty = bx + math.sin(ang * 1.5) * L, y - math.cos(ang * 1.25) * L * 0.92
        ink = I["shade"] if u * light < -0.15 else (I["lit"] if g.random() < 0.3 else I["mid"])
        s.p(smooth_path([(bx - bw, y + 1), (mx - bw * 0.6, my), (tx, ty), (mx + bw * 0.5, my + bw * 0.4), (bx + bw, y + 1)]),
            ink)


def slab(s, x, y, w, I, seed, light=1, wet=None):
    """A flat water-worn stone at the waterline (ref-1's gravel patch): a low slab, its lit top a broad plane, a
    narrow shade side, a short dark wet line where it meets the water."""
    g = _rng(seed + 23)
    hgt = w * g.uniform(0.2, 0.3)
    top = [(x - w * 0.5, y), (x - w * 0.42, y - hgt * 0.7), (x - w * 0.1, y - hgt), (x + w * 0.3, y - hgt * 0.95),
           (x + w * 0.5, y - hgt * 0.4), (x + w * 0.48, y)]
    if wet:
        s.p(smooth_path([(x - w * 0.56, y + 0.5), (x, y - 1), (x + w * 0.56, y + 0.5), (x, y + hgt * 0.35)]), wet)
    s.p(path(top), I["shade"])
    s.p(path([(x - w * 0.42, y - hgt * 0.7), (x - w * 0.1, y - hgt), (x + w * 0.3, y - hgt * 0.95),
              (x + w * 0.38, y - hgt * 0.5), (x - w * 0.3, y - hgt * 0.42)]), I["lit"])


def huck_mound(s, x, y, w, h, I, seed, light=1, blush=False, ground=None):
    # A summer huckleberry mound (notes.md: green in summer, scarlet only in autumn): a rounded dome seated into
    # the bank. Planes: a ground-toned contact shadow wider than the foot, the green body, a shade flank and
    # underside, a lit cap on the sunward upper dome, and (blush) two small red-green crowns of new growth.
    g = _rng(seed + 5)
    sh, md, lt = I["shade"], I["mid"], I["lit"]
    n = 4
    top = []
    for i in range(n * 4 + 1):
        u = i / (n * 4)
        ang = math.pi * u
        lobe = 1.0 - 0.15 * abs(math.sin(math.pi * n * u + g.uniform(-0.2, 0.2))) ** 0.5
        top.append((x - w / 2 * math.cos(ang), y - h * math.sin(ang) ** 0.7 * lobe))
    if ground:
        s.p(smooth_path([(x - w * 0.64, y + 2), (x - w * 0.2, y - h * 0.14), (x + w * 0.3, y - h * 0.12),
                         (x + w * 0.64, y + 2), (x + w * 0.1, y + h * 0.2), (x - w * 0.3, y + h * 0.18)]), ground)
    s.p(smooth_path(top + [(x + w / 2, y + 2), (x - w / 2, y + 2)]), md)
    shade = [p for p in top if (p[0] - x) * light < -w * 0.1]
    if light < 0:
        shade = shade[::-1]
    s.p(smooth_path(shade + [(x - light * w * 0.02, y - h * 0.34), (x + light * w * 0.3, y - h * 0.2),
                             (x + light * w / 2, y + 2), (x - light * w / 2, y + 2)]), sh)
    cap = [p for p in top if p[1] < y - h * 0.6 and (p[0] - x) * light > -w * 0.24]
    # a crescent of mid tone on the shade-side lobe's top edge: the dome reads as foliage, not a boulder
    sl = top[3:7] if light > 0 else top[10:14]
    s.p(smooth_path(sl + [(sl[-1][0], sl[-1][1] + h * 0.1), ((sl[0][0] + sl[-1][0]) / 2, sl[1][1] + h * 0.2),
                          (sl[0][0], sl[0][1] + h * 0.12)]), md)
    if len(cap) >= 3:
        cx0, cx1 = cap[0][0], cap[-1][0]
        s.p(smooth_path(cap + [(cx1 - w * 0.08, y - h * 0.6), ((cx0 + cx1) / 2, y - h * 0.52),
                               (cx0 + w * 0.05, y - h * 0.66)]), lt)
        if blush and "red" in I:
            # a little red new growth: the sunward end of the lit cap turns red-green (not spots)
            from galib import mix as _mix
            k = max(3, len(cap) // 2)
            rc = cap[-k:]
            s.p(smooth_path(rc + [(rc[-1][0] - w * 0.06, y - h * 0.62), ((rc[0][0] + rc[-1][0]) / 2 + w * 0.02, y - h * 0.6),
                                  (rc[0][0] + w * 0.03, rc[0][1] + h * 0.05)]), _mix(I["red_lit"], lt, 0.45))
    return


def seat_lip(s, x, y, w, ink, seed, dip=0.0):
    # A plane of the ground in front of a stone's foot, so the stone reads as partly sunk (a wavy top edge).
    g = _rng(seed + 31)
    pts = [(x - w * 0.6, y + 6)]
    for i in range(7):
        u = i / 6
        pts.append((x - w * 0.55 + w * 1.1 * u, y - dip - g.uniform(0.0, 2.5) * math.sin(math.pi * u)))
    pts += [(x + w * 0.6, y + 6), (x + w * 0.6, y + 20), (x - w * 0.6, y + 20)]
    s.p(smooth_path(pts), ink)
