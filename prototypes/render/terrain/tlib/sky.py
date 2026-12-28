"""Sky, stars and cloud belts (STYLE.md sec. 3 and 6). The sky gradient itself is terrain.sky_gradient (one
monotone-cubic gradient + dither); these helpers draw what moves in front of it, each into its own layer.

cloud_belt(): scalloped semicircle lobes of 3 size classes with small shoulder lobes, step < lobe width, lift
tapered toward the ends (lift * q**0.35), lit only in a sun-side crescent, lower lobes dimmer.
"""
import numpy as np
from PIL import Image, ImageDraw

from . import grain


def cloud_belt(layer, x0, x1, base, lift, inks, sun="left", seed=1, lobe=40.0, alpha=255, near=None):
    """Draw a cloud belt into an RGBA `layer` (canvas px; lobe = mean lobe radius in APP px).
    inks = [shade, body, lit]. Returns the belt's top line samples (xs, ys).
    c3: no outline rectangle, no flat slab under the lobes (the underside is the lobes' own scallops), and
    `near` (bool HxW mask of land NEARER than the belt) clips the belt's foot behind that land."""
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
    # body: the lobes only (c3: the 1-px outline rectangle and the flat slab under the lobes are gone)
    for (cx, cy, r) in lobes:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=sh)
    for (cx, cy, r) in lobes:
        dr.ellipse([cx - r * 0.96, cy - r * 0.98, cx + r * 0.9, cy + r * 0.5], fill=body)
    for (cx, cy, r) in lobes:                         # sun-side crescent
        dx = L * r * 0.18
        dr.chord([cx - r * 0.92 + dx, cy - r * 0.98, cx + r * 0.86 + dx, cy + r * 0.1],
                 200 if L < 0 else 270, 270 if L < 0 else 340, fill=lit)
        xs.append(cx)
        ys.append(cy - r)
    if near is not None:                               # foot behind the nearer land
        a = np.asarray(layer)
        a = a.copy()
        a[..., 3][np.asarray(near, bool)] = 0
        layer.paste(Image.fromarray(a, "RGBA"))
    return np.array(xs), np.array(ys)


def moon(layer, x, y, r, phase="full", colour=(252, 246, 222), sky=(30, 30, 70), halo=None, sun="left"):
    """A night moon into an RGBA layer: flat disc (+ optional flat halo ring), phase cut by a sky-coloured disc
    (gibbous / half / crescent) on the side away from the scene's light. Crisp edges, no blur."""
    dr = ImageDraw.Draw(layer)
    if halo is not None:
        dr.ellipse([x - r * 2.2, y - r * 2.2, x + r * 2.2, y + r * 2.2], fill=tuple(halo[:3]) + (255,))
    W, H = layer.size
    m = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(m)
    md.ellipse([x - r, y - r, x + r, y + r], fill=255)
    cut = dict(full=None, gibbous=1.55, half=1.0, crescent=0.55).get(phase)
    if cut is not None:                                # the dark limb is simply not drawn (sky/halo shows through)
        d = (1 if sun == "left" else -1) * r * cut * 1.05
        if phase == "half":
            md.rectangle([x + (0 if d > 0 else -r - 1), y - r - 1, x + (r + 1 if d > 0 else 0), y + r + 1], fill=0)
        else:
            md.ellipse([x + d - r, y - r * 1.02, x + d + r, y + r * 1.02], fill=0)
    layer.paste(Image.new("RGBA", (W, H), tuple(colour[:3]) + (255,)), (0, 0), m)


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


def wisps(layer, x0, x1, y, inks, n=3, length=(160, 320), thick=(6, 12), slope=-0.04, seed=1, sun="left"):
    """Thin high cloud wisps (cirrus / mare's tails, Huayna Picchu / Sigiriya / tropical noons): NOT loaves.
    Each wisp is a long crisp strand tapering to a point at both ends (one end longer: the tail drawn by the
    wind), slightly bowed, in 2-3 tones: the body ink, a lit sliver along its upper sun-side edge and, for the
    thicker ones, a shade sliver under the belly. A strand may carry 1-2 thinner strands branching from it.
    inks = [shade, body, lit] (pass 2 to skip the shade). length / thick in APP px; y = mean row (canvas px);
    slope = rise per run (negative: tails lift to the right). Draw into its own layer (motion: drift)."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(layer)
    dr = ImageDraw.Draw(layer)
    inks = [tuple(c[:3]) + (255,) for c in inks]
    shade, body, lit = (inks if len(inks) == 3 else [None] + inks)
    d = 1 if sun == "left" else -1

    def strand(cx, cy, L, T, bow, k=48):
        t = np.linspace(0, 1, k)
        head = 0.30 + 0.15 * rng.random()             # the thickest point sits near one end (the head)
        prof = np.where(t < head, (t / head) ** 0.6, ((1 - t) / (1 - head)) ** 1.6)
        half = np.maximum(T * prof / 2, 0)
        xs = cx - L / 2 + L * t
        ys = cy + slope * L * (t - 0.5) - bow * np.sin(np.pi * t)
        top = [(float(a), float(b - h)) for a, b, h in zip(xs, ys, half)]
        bot = [(float(a), float(b + h * 0.8)) for a, b, h in zip(xs[::-1], ys[::-1], half[::-1])]
        dr.polygon(top + bot, fill=body)
        if T >= 4 * s:                                  # crisp lit sliver along the top (>= 1.5 app px)
            ins = np.maximum(half * 0.45, 0)
            lt = [(float(a), float(b - h)) for a, b, h in zip(xs, ys, half)]
            lb = [(float(a), float(b - h + max(1.5 * s, i))) for a, b, h, i in zip(xs[::-1], ys[::-1], half[::-1], ins[::-1])]
            dr.polygon(lt + lb, fill=lit)
        if shade is not None and T >= 6 * s:            # shade sliver under the belly, inner 60 % only
            m = (t > 0.2) & (t < 0.8)
            st = [(float(a), float(b + h * 0.8)) for a, b, h in zip(xs[m], ys[m], half[m])]
            sb = [(float(a), float(b + h * 0.8 - max(1.5 * s, h * 0.5))) for a, b, h in zip(xs[m][::-1], ys[m][::-1], half[m][::-1])]
            dr.polygon(st + sb, fill=shade)

    for i in range(n):
        L = rng.uniform(*length) * s
        T = rng.uniform(*thick) * s
        cx = x0 + (x1 - x0) * (i + 0.5) / n + rng.uniform(-0.15, 0.15) * (x1 - x0) / n
        cy = y + rng.uniform(-14, 14) * s
        strand(cx, cy, L, T, bow=rng.uniform(-6, 10) * s)
        for _ in range(int(rng.integers(0, 3))):        # thinner branches trailing off the tail
            strand(cx + d * L * rng.uniform(0.15, 0.4), cy + rng.uniform(5, 12) * s, L * rng.uniform(0.35, 0.6),
                   max(3 * s, T * 0.5), bow=rng.uniform(-3, 5) * s)
