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
