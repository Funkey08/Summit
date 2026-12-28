"""Forests by species (STYLE.md sec. 5): stands, never a flat slab or camouflage blobs.

A stand is drawn back row to front row; every tree is its species' silhouette in the ramp's MID ink with its
shade side (away from the sun) in the DARK ink and a lit sliver toward the sun in the LIGHT ink. The stand's
top edge is ragged (each tree its own height, lower toward a group's ends), there are clearings (noise gaps)
and gullies (dark wedges running down the slope). Sizes come from grain.TREE_H per depth band.

    forests.stand(img, x0, x1, top_fn, base_fn, "spruce", ramp, sun="left", tree_h=10, seed=3)
top_fn(x)/base_fn(x) give the stand's top line and foot line in canvas px.
"""
import numpy as np
from PIL import ImageDraw

from . import grain

SPECIES = ("spruce", "larch", "pine", "cedar", "broadleaf", "cherry", "maple", "tropical", "palm", "acacia",
           "fynbos", "giant_groundsel", "cypress", "birch")


def _poly(dr, pts, fill):
    dr.polygon([(float(a), float(b)) for a, b in pts], fill=fill)


def tree(dr, x, yb, h, species, ramp, sun="left", rng=None, s=1.0):
    """One tree of `species`, foot at (x, yb), height h canvas px. ramp = [dark, mid, light]."""
    rng = rng or np.random.default_rng(int(x * 31 + yb) % 2**31)
    dark, mid, light = ramp[0], ramp[1], ramp[2]
    L = 1 if sun == "left" else -1
    tw = max(grain.MIN_STROKE * s * 0.5, h * 0.035)
    if species in ("spruce", "cedar", "cypress", "larch"):
        wr = dict(spruce=0.30, cedar=0.42, cypress=0.18, larch=0.34)[species]
        tiers = dict(spruce=4, cedar=3, cypress=1, larch=4)[species]
        hw = h * wr / 2
        if tiers == 1:
            _poly(dr, [(x - hw, yb - h * 0.08), (x - hw * 0.8, yb - h * 0.6), (x, yb - h), (x + hw * 0.8, yb - h * 0.6),
                       (x + hw, yb - h * 0.08)], mid)
            _poly(dr, [(x, yb - h), (x + hw * 0.8 * -L * -1, yb - h * 0.6), (x + hw * -L * -1, yb - h * 0.08), (x, yb - h * 0.08)],
                  dark)
            return
        # stepped cone: each tier a wide skirt; shade half away from the sun
        for k in range(tiers):
            f0 = 0.08 + 0.92 * k / tiers
            f1 = 0.08 + 0.92 * (k + 1.25) / tiers
            ww = hw * (1 - 0.72 * k / tiers) * rng.uniform(0.9, 1.1)
            ytop = yb - h * min(1.0, f1)
            ybot = yb - h * f0
            _poly(dr, [(x - ww, ybot), (x, ytop), (x + ww, ybot)], mid)
            _poly(dr, [(x, ytop), (x - L * ww, ybot), (x - L * ww * 0.15, ybot)], dark)
            if k < tiers - 1:
                _poly(dr, [(x, ytop), (x + L * ww * 0.55, ybot - (ybot - ytop) * 0.25), (x + L * ww * 0.85, ybot)], light)
        dr.rectangle([x - tw, yb - h * 0.1, x + tw, yb], fill=dark)
        return
    if species in ("broadleaf", "cherry", "maple", "birch", "tropical"):
        cw = h * dict(broadleaf=0.75, cherry=0.95, maple=0.8, birch=0.45, tropical=0.9)[species]
        dr.rectangle([x - tw, yb - h * 0.45, x + tw, yb], fill=dark)
        cy = yb - h * 0.62
        n = 5 if h > 12 * s else 3
        for i in range(n):
            ox = rng.uniform(-0.32, 0.32) * cw
            oy = rng.uniform(-0.22, 0.18) * h
            r = cw * rng.uniform(0.22, 0.32)
            dr.ellipse([x + ox - r, cy + oy - r * 0.85, x + ox + r, cy + oy + r * 0.85], fill=mid)
        # shade: the lower half away from the sun; light: a cap toward the sun
        r = cw * 0.42
        dr.chord([x - r, cy - r * 0.7, x + r, cy + r * 0.9], 20 if L > 0 else -20, 200 if L > 0 else 160, fill=dark)
        dr.ellipse([x - L * cw * 0.2 - r * 0.45, cy - h * 0.2 - r * 0.35, x - L * cw * 0.2 + r * 0.45, cy - h * 0.2 + r * 0.3],
                   fill=light)
        return
    if species == "pine":                              # umbrella/stone pine or Scots pine crown on a bare trunk
        dr.rectangle([x - tw, yb - h * 0.7, x + tw, yb], fill=dark)
        cw = h * 0.55
        _poly(dr, [(x - cw / 2, yb - h * 0.62), (x - cw * 0.3, yb - h), (x + cw * 0.3, yb - h), (x + cw / 2, yb - h * 0.62)], mid)
        _poly(dr, [(x - L * cw / 2, yb - h * 0.62), (x - L * cw * 0.3, yb - h * 0.95), (x, yb - h * 0.62)], dark)
        return
    if species == "palm":
        dr.rectangle([x - tw, yb - h * 0.8, x + tw, yb], fill=dark)
        for a in (-1.0, -0.5, 0.0, 0.5, 1.0):
            _poly(dr, [(x, yb - h * 0.82), (x + a * h * 0.4, yb - h * (0.72 - 0.08 * abs(a))),
                       (x + a * h * 0.3, yb - h * (0.86 - 0.02 * abs(a)))], mid if a * L < 0 else dark)
        return
    if species == "acacia":                            # umbrella thorn: forked trunk, flat crown 1.6-2x wide
        cw = h * 1.8
        dr.rectangle([x - tw, yb - h * 0.6, x + tw, yb], fill=dark)
        _poly(dr, [(x - cw / 2, yb - h * 0.72), (x - cw * 0.35, yb - h), (x + cw * 0.35, yb - h), (x + cw / 2, yb - h * 0.72)], mid)
        dr.rectangle([x - cw / 2, yb - h * 0.76, x + cw / 2, yb - h * 0.68], fill=dark)
        return
    if species in ("fynbos", "giant_groundsel"):
        if species == "giant_groundsel":
            dr.rectangle([x - h * 0.06, yb - h * 0.75, x + h * 0.06, yb], fill=dark)
            dr.ellipse([x - h * 0.16, yb - h, x + h * 0.16, yb - h * 0.7], fill=mid)
            return
        dr.ellipse([x - h * 0.6, yb - h, x + h * 0.6, yb + h * 0.1], fill=mid)
        dr.chord([x - h * 0.6, yb - h, x + h * 0.6, yb + h * 0.1], 0, 180, fill=dark)


def stand(img, x0, x1, top_fn, base_fn, species, ramp, sun="left", tree_h=10.0, seed=1, density=1.0,
          clearings=0.18, gullies=2, rows=None, mix=None):
    """A forest stand of `species` between x0..x1 (canvas px). tree_h in APP px (grain-scaled here).
    mix: optional [(species, ramp, share)] for mixed stands (larch among spruce)."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(img)
    dr = ImageDraw.Draw(img)
    h0 = tree_h * s
    # fill the stand body in the dark ink first (the stand's shade mass), so the trees read as a stand
    xs = np.arange(x0, x1 + 1, max(2.0, s * 2))
    top = np.array([top_fn(x) for x in xs])
    bot = np.array([base_fn(x) for x in xs])
    body = [(float(a), float(b) + h0 * 0.45) for a, b in zip(xs, top)] + [(float(a), float(b)) for a, b in zip(xs[::-1], bot[::-1])]
    _poly(dr, body, ramp[0])
    # clearings: low-frequency noise over x; gullies: chosen x positions where trees step down
    ph = rng.uniform(0, 6.28, 3)
    gx = rng.uniform(x0 + (x1 - x0) * 0.1, x1 - (x1 - x0) * 0.1, gullies) if gullies else []
    nrows = rows or max(1, int((np.median(bot - top)) / (h0 * 0.55)))
    for r in range(nrows):
        t = r / max(1, nrows)
        step = h0 * (0.42 if species not in ("acacia",) else 1.6) / density
        x = x0 + rng.uniform(0, step)
        while x < x1:
            u = (x - x0) / max(1.0, x1 - x0)
            nz = 0.5 + 0.25 * np.sin(u * 7.1 + ph[0]) + 0.25 * np.sin(u * 17.3 + ph[1])
            gap = nz < clearings and r < nrows - 1
            gully = any(abs(x - g) < h0 * (0.4 + 0.6 * t) for g in gx)
            yt, yb = top_fn(x), base_fn(x)
            y = yt + (yb - yt) * t + h0 * 0.85
            if not gap and y <= yb + h0 * 0.2:
                hh = h0 * rng.uniform(0.75, 1.25) * (0.7 if gully else 1.0)
                sp, rp = species, ramp
                if mix:
                    rr = rng.random()
                    acc = 0
                    for msp, mramp, share in mix:
                        acc += share
                        if rr < acc:
                            sp, rp = msp, mramp
                            break
                tree(dr, x + rng.normal(0, step * 0.15), y, hh, sp, rp, sun, rng, s)
            x += step * rng.uniform(0.75, 1.3)
    return img


def edge_spires(img, x0, x1, base_fn, species, ramp, sun="left", tree_h=8.0, seed=1, group=(3, 7), gap=(1, 4)):
    """A ragged conifer edge along a band top: spires in groups with bare gaps (never an even zigzag)."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(img)
    dr = ImageDraw.Draw(img)
    h0 = tree_h * s
    x = x0
    while x < x1:
        n = rng.integers(group[0], group[1] + 1)
        for i in range(n):
            mid = 1 - abs(i - (n - 1) / 2) / max(1, n / 2)
            tree(dr, x, base_fn(x) + h0 * 0.15, h0 * (0.6 + 0.5 * mid) * rng.uniform(0.85, 1.15), species, ramp, sun, rng, s)
            x += h0 * 0.26 * rng.uniform(0.8, 1.2)
        x += h0 * 0.26 * rng.integers(gap[0], gap[1] + 1)
