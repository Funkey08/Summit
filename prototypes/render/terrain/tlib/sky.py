"""Sky, stars and cloud belts (STYLE.md sec. 3 and 6). The sky gradient itself is terrain.sky_gradient (one
monotone-cubic gradient + dither); these helpers draw what moves in front of it, each into its own layer.

cloud_belt(): scalloped semicircle lobes of 3 size classes with small shoulder lobes, step < lobe width, lift
tapered toward the ends (lift * q**0.35), lit only in a sun-side crescent, lower lobes dimmer.
"""
import numpy as np
from PIL import ImageDraw

from . import grain


def cloud_belt(layer, x0, x1, base, lift, inks, sun="left", seed=1, lobe=40.0, alpha=255):
    """Draw a cloud belt into an RGBA `layer` (canvas px; lobe = mean lobe radius in APP px).
    inks = [shade, body, lit]. Returns the belt's top line samples (xs, ys)."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(layer)
    dr = ImageDraw.Draw(layer)
    R = lobe * s
    L = -1 if sun == "left" else 1
    xs, ys = [], []
    x = x0 - R
    lobes = []
    while x < x1 + R:
        cls = rng.choice([0.45, 0.75, 1.15], p=[0.35, 0.4, 0.25])
        r = R * cls * rng.uniform(0.85, 1.15)
        q = np.clip(min(x - x0, x1 - x) / max(1.0, (x1 - x0) * 0.25), 0, 1)
        lift_here = lift * s * q ** 0.35
        cy = base - lift_here + r * 0.35
        lobes.append((x, cy, r))
        if rng.random() < 0.45:                       # shoulder lobe
            lobes.append((x + r * 0.6, cy + r * 0.45, r * 0.45))
        x += r * rng.uniform(0.7, 0.95)
    sh, body, lit = [tuple(c) + (alpha,) for c in inks]
    # body: the lobes + a flat fill down to the base
    dr.rectangle([x0 - R, min(c for _, c, _ in lobes), x1 + R, base + R * 2], fill=None)
    for (cx, cy, r) in lobes:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=sh)
    dr.rectangle([x0 - R, base - lift * s * 0.2, x1 + R, base + R], fill=sh)
    for (cx, cy, r) in lobes:
        dr.ellipse([cx - r * 0.96, cy - r * 0.98, cx + r * 0.9, cy + r * 0.5], fill=body)
    for (cx, cy, r) in lobes:                         # sun-side crescent
        dx = L * r * 0.18
        dr.chord([cx - r * 0.92 + dx, cy - r * 0.98, cx + r * 0.86 + dx, cy + r * 0.1],
                 200 if L < 0 else 270, 270 if L < 0 else 340, fill=lit)
        xs.append(cx)
        ys.append(cy - r)
    return np.array(xs), np.array(ys)


def banner(layer, summit_xy, length, height, inks, toward="right", seed=1):
    """A banner cloud streaming from a summit (Matterhorn, Everest): lobes shrinking and thinning downwind."""
    # ONE tapering mass (separate puffs read as a string of beads): a lobed top envelope, a flatter underside,
    # thick at the summit and thinning downwind, the underside in the shade ink, a lit crescent on the top lobes
    rng = np.random.default_rng(seed)
    s = grain.scale_of(layer)
    dr = ImageDraw.Draw(layer)
    sx, sy = summit_xy
    d = 1 if toward == "right" else -1
    n = 60
    t = np.linspace(0, 1, n)
    hh = height * s * (1 - t) ** 0.8 * (0.35 + 0.65 * np.minimum(1, t * 8))
    lobes = 0.25 * np.abs(np.sin(t * np.pi * rng.uniform(4.5, 6.5) + rng.uniform(0, 3)))
    top = sy - hh * (0.75 + lobes) + height * s * 0.9 * t
    bot = sy + hh * 0.45 + height * s * 0.9 * t + height * s * 0.15 * t
    xs = sx + d * length * s * t
    poly = [(float(x), float(y)) for x, y in zip(xs, top)] + [(float(x), float(y)) for x, y in zip(xs[::-1], bot[::-1])]
    dr.polygon(poly, fill=tuple(inks[0]) + (255,))
    mid = top + (bot - top) * 0.55
    poly2 = [(float(x), float(y)) for x, y in zip(xs, top)] + [(float(x), float(y)) for x, y in zip(xs[::-1], mid[::-1])]
    dr.polygon(poly2, fill=tuple(inks[1]) + (255,))
    lit = top + (bot - top) * 0.22
    k = int(n * 0.7)
    poly3 = [(float(x), float(y)) for x, y in zip(xs[:k], top[:k])] + [(float(x), float(y)) for x, y in zip(xs[:k][::-1], lit[:k][::-1])]
    dr.polygon(poly3, fill=tuple(inks[2]) + (255,))


def stars(layer, sky_mask, n, colour, seed=11, top=0.75):
    """Twinkling stars into their own layer (sky only, sparser near the horizon), >= 2 app px each."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(layer)
    W, H = layer.size
    dr = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y = rng.integers(0, W), int(rng.random() ** 1.6 * H * top)
        r = s * (0.7 + 0.8 * rng.random() ** 3)
        if sky_mask[min(H - 1, int(y + r + 1)), x] and sky_mask[max(0, int(y - r - 1)), x]:
            dr.ellipse([x - r, y - r, x + r, y + r], fill=tuple(colour) + (int(150 + 105 * rng.random()),))
