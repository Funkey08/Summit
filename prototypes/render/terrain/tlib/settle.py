"""Settlements grown on tiers (STYLE.md sec. 7.2): lanes and fields first, trees behind each tier, houses in
clusters of 2-5 on 2-3 stepped tiers, denser toward the centre, thinning to lone roofs. One scale per distance
band: the caller gives the house width for the cluster's ground row (`house_w`, APP px) and every house in the
settlement derives from it (tier k: x (1 - 0.1 k)).

    lit = settle.grow(img, ground, 0.62, 0.95, "alpine", inks, house_w=22, sun="left", seed=5,
                      tree=("spruce", ramp), lane=lane_ink, field=[ink1, ink2], night=False)
ground(x) -> canvas y of the ground at canvas x. Returns lit window rects (night) for glows/streaks.
"""
import numpy as np
from PIL import ImageDraw

from . import forests, grain, kit


def grow(img, ground, fx0, fx1, culture, inks, house_w=20.0, sun="left", seed=1, tiers=3, clusters=1,
         tree=None, lane=None, field=None, night=False, lit=0.7, density=1.0, tier_rise=None, landmark=None,
         inset=0.0, houses_out=None):
    """inset (APP px): push every tier down into the ground so the BACK tier stands below the crest line ground(x)
    (on a knoll, tiers step up the slope toward the crest; the crest itself stays the silhouette).
    houses_out: optional list that receives (x, base, w) per house (for smoke, lamps, checks)."""
    W, H = img.size
    _ground = ground
    ground = lambda x: _ground(x) + inset * grain.scale_of(img)   # noqa: E731
    s = grain.scale_of(img)
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    x0, x1 = fx0 * W, fx1 * W
    hw = house_w * s
    rise = (tier_rise or house_w * 0.55) * s
    lit_rects = []
    # 1. fields: perspective strips on the ground below/around the settlement
    if field:
        xs = np.linspace(x0 - hw, x1 + hw, 6 + int(rng.integers(0, 3)))
        for i in range(len(xs) - 1):
            a, b = xs[i] + rng.uniform(0, hw * 0.3), xs[i + 1] - rng.uniform(0, hw * 0.3)
            if b - a < hw:
                continue
            ya, yb = ground(a), ground(b)
            dpt = hw * rng.uniform(0.25, 0.5)
            dr.polygon([(a, ya - dpt * 0.2), (b, yb - dpt * 0.2), (b, yb + dpt * 0.5), (a, ya + dpt * 0.5)],
                       fill=field[i % len(field)])
    # 2. lane: a winding path climbing through the tiers (drawn before the houses)
    if lane:
        lx = np.linspace(x0, x1, 24)
        wob = np.sin(np.linspace(0, 3.1, 24) + rng.uniform(0, 6)) * rise * 0.5
        pts = [(float(a), float(ground(a) - rise * 0.15 + b * 0.3)) for a, b in zip(lx, wob)]
        dr.line(pts, fill=lane, width=max(int(2 * s), int(hw * 0.12)))
    # 3. tiers back (highest) to front; trees behind each tier; clusters of 2-5 houses
    span = x1 - x0
    for k in reversed(range(tiers)):
        tw = hw * (1 - 0.1 * k)
        cx_tier = x0 + span * (0.5 + rng.uniform(-0.12, 0.12))
        half = span * (0.5 - 0.1 * k)
        base_off = -rise * k
        if tree:
            sp, ramp = tree
            tx = np.sort(rng.uniform(cx_tier - half, cx_tier + half, int(5 * density + 3 * (tiers - k))))
            for x in tx:
                forests.tree(dr, x, ground(x) + base_off - tw * 0.15, tw * rng.uniform(0.9, 1.5), sp, ramp, sun, rng, s)
        # clusters on this tier
        ncl = max(1, clusters + (1 if k == 0 else 0))
        for c in range(ncl):
            ccx = cx_tier + (c - (ncl - 1) / 2) * half * 0.9 + rng.normal(0, tw * 0.4)
            n = int(rng.integers(2, 6)) if k < tiers - 1 else int(rng.integers(1, 4))
            xs = ccx + np.cumsum(rng.uniform(1.05, 1.45, n) * tw) - n * tw * 0.6
            for i, x in enumerate(xs):
                d = abs(x - (x0 + x1) / 2) / max(1.0, span / 2)
                if d > 1.05 or (d > 0.7 and rng.random() < 0.5):
                    continue                          # thinning toward the ends
                ww = tw * rng.uniform(0.85, 1.15) * (0.85 if d > 0.7 else 1.0)
                yb = ground(x) + base_off + rng.uniform(-0.1, 0.1) * rise
                if ww < grain.MIN_HOUSE_W * s:
                    continue
                lit_rects += kit.house(img, x, yb, ww, culture, inks, sun=sun, night=night, lit=lit, rng=rng,
                                       flip=bool(rng.random() < 0.3))
                if houses_out is not None:
                    houses_out.append((float(x), float(yb), float(ww)))
    # 4. a few lone roofs beyond the ends
    for side in (-1, 1):
        if rng.random() < 0.7:
            x = (x0 if side < 0 else x1) + side * hw * rng.uniform(1.2, 2.5)
            if 0 < x < W:
                lit_rects += kit.house(img, x, ground(x) + rise * 0.1, hw * 0.85, culture, inks, sun=sun, night=night,
                                       lit=lit, rng=rng)
    if landmark:
        landmark(img)
    return lit_rects
