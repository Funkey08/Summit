"""Alpine near-tree kit for the golden-age Matterhorn (g-details-a cycle 4; imports nothing from other builders' kits).

larch_near: a European larch for the framing corner (Zermatt larch, Cardinaux/Viege-Zermatt 1898 tiers): a slightly
bent tapering trunk visible between the tiers, 10-14 drooping branch sprays alternating sides, each spray a row of
small needle tufts hanging from a curved limb (deep underside, shade body, mid, lit tops on the sun side), so the
tree is many marks at the near grain instead of a stack of flat chevrons.
"""
import math
import random

from poster import path, smooth_path


def _tuft(cx, cy, r, g, hang=1.0):
    """A small hanging needle tuft: a rounded top and a ragged fringe hanging down (5-8 points)."""
    n = g.randint(6, 8)
    pts = []
    for k in range(n):
        a = math.pi + math.pi * k / (n - 1)          # top half (pi..2pi), left to right
        pts.append((cx + r * math.cos(a) * g.uniform(0.85, 1.05), cy + r * 0.6 * math.sin(a) * g.uniform(0.8, 1.0)))
    for k in range(3):                                # fringe teeth hanging down, right to left
        u = 1 - (k + 0.5) / 3
        pts.append((cx - r + 2 * r * u + g.uniform(-0.15, 0.15) * r, cy + r * hang * g.uniform(0.55, 1.0)))
        pts.append((cx - r + 2 * r * (u - 1 / 6), cy + r * 0.25))
    return path(pts)


def larch_near(s, x, y, h, R, T, seed, L=-1, w=0.34, tiers=12):
    """(x, y) = trunk foot. R = [lit, mid, shade, deep] needles, T = [trunk lit, trunk shade]."""
    g = random.Random(seed)
    top = (x + g.uniform(-0.02, 0.02) * h, y - h)
    bend = g.uniform(-0.03, 0.03) * h
    tw = max(3.0, h * 0.045)
    # contact shadow, trunk (shade body + lit sun-side strip)
    s.p(smooth_path([(x - h * 0.16, y + 2), (x, y - 2), (x + h * 0.2, y + 2), (x, y + 5)]), T[1])
    trunk = [(x - tw / 2, y + 2), (x - tw * 0.3 + bend, y - h * 0.5), (top[0] - 0.6, top[1] + 4), (top[0] + 0.6, top[1] + 4),
             (x + tw * 0.3 + bend, y - h * 0.5), (x + tw / 2, y + 2)]
    s.p(smooth_path(trunk), T[1])
    s.p(smooth_path([(x + L * tw * 0.45, y + 2), (x + L * tw * 0.25 + bend, y - h * 0.5), (top[0] + L * 0.3, top[1] + 8),
                     (x + L * tw * 0.05 + bend * 0.9, y - h * 0.5), (x + L * tw * 0.12, y + 2)]), T[0])
    trunk_x = lambda yy: x + bend * math.sin(math.pi * (y - yy) / h) + (top[0] - x) * (y - yy) / h
    sprays = []
    y_lo, y_hi = y - h * 0.2, y - h * 0.97
    for k in range(tiers):
        t = k / (tiers - 1)
        yy = y_lo + (y_hi - y_lo) * t + g.uniform(-0.012, 0.012) * h
        reach = h * w * (1.0 - 0.82 * t) ** 0.95 * g.uniform(0.75, 1.1)
        for side in ((-1, 1) if g.random() < 0.7 else ((-1,) if k % 2 else (1,))):
            sprays.append((yy, side, reach * g.uniform(0.8, 1.05), t))
    sprays.sort(key=lambda q: q[0])   # upper sprays first: lower sprays overlap them (nearer the eye at the bottom)
    sprays.reverse()
    for (yy, side, reach, t) in sprays:
        bx = trunk_x(yy)
        droop = reach * g.uniform(0.32, 0.5)
        limb = [(bx + side * reach * u, yy - reach * 0.12 * math.sin(math.pi * u * 0.8) + droop * u ** 2.2) for u in [i / 8 for i in range(9)]]
        # the limb itself (dark line, tapering), shown through gaps between tufts
        s.p(path([(px, py - 1.2 * (1 - i / 8)) for i, (px, py) in enumerate(limb)] +
                 [(px, py + 1.4 * (1 - i / 8) + 0.4) for i, (px, py) in reversed(list(enumerate(limb)))]), T[1])
        r0 = max(3.0, h * 0.028 * (1.1 - 0.5 * t))
        tufts = []
        for i in range(1, 9):
            px, py = limb[i]
            for q in range(g.randint(1, 2)):
                rr = r0 * g.uniform(0.75, 1.15) * (1.0 - 0.35 * i / 8)
                tufts.append((px + g.uniform(-0.4, 0.4) * rr, py + g.uniform(-0.2, 0.5) * rr, rr, g.randint(0, 99999)))
        sun = (side == L)   # the spray on the sun side gets more lit tops
        s.p(" ".join(_tuft(px, py + rr * 0.45, rr, random.Random(sd)) for px, py, rr, sd in tufts), R[3])
        s.p(" ".join(_tuft(px, py, rr, random.Random(sd)) for px, py, rr, sd in tufts), R[2])
        mids = [tf for j, tf in enumerate(tufts) if sun or j % 2 == 0]
        s.p(" ".join(_tuft(px + L * rr * 0.12, py - rr * 0.22, rr * 0.82, random.Random(sd + 1), hang=0.7) for px, py, rr, sd in mids), R[1])
        lits = [tf for j, tf in enumerate(tufts) if (sun and j % 3 != 2) or (not sun and j % 4 == 0)]
        s.p(" ".join(_tuft(px + L * rr * 0.22, py - rr * 0.38, rr * 0.55, random.Random(sd + 2), hang=0.5) for px, py, rr, sd in lits), R[0])
    # leader: a thin lit tip above the top spray
    s.p(path([(top[0] - 1.2, top[1] + 10), (top[0], top[1] - 4), (top[0] + 1.2, top[1] + 10)]), R[1])
