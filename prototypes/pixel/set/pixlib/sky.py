"""Sky: flat bands with a calm title area, crisp sun/moon, stars, hard-edged irregular cloud sprites."""
import math
import numpy as np
from .canvas import W, H, BY, BAYER, rng, put


def paint_sky(P, img, bottom, calm=70, ramp='sky', seam=4, gamma=0.9, wave=(2.2, 0.9), clamp=False):
    """Fill img[0:H] with the sky ramp in flat bands (ramp[0] at the top, last at `bottom`).

    Band edges undulate slowly. Above row `calm` (the title area) edges are hard: no dither at all.
    Below it, the seam between two bands gets a `seam`-row ordered dither (the only dither in a sky).
    clamp=True (recommended for new scenes): a band whose bound lies just below `calm` can still put its
    seam dither (bound -/+ seam/2 + wave) into rows < calm; with clamp those rows get the hard band edge,
    so the title rows are dither-free whatever `bottom` is. Default False keeps existing stills identical.
    """
    rp = np.array(P.ramp(ramp))
    n = len(rp) - 1
    bounds = [(k / n) ** (1 / gamma) * (bottom - 2) for k in range(1, n + 1)]
    xs = np.arange(W) + 0.5
    bx = [b + wave[0] * np.sin(xs * 0.031 + bi * 1.9) + wave[1] * np.sin(xs * 0.087 + bi * 0.7)
          for bi, b in enumerate(bounds)]
    for y in range(H):
        k = sum((y + 0.5 >= b).astype(int) for b in bx)
        row = rp[np.minimum(n, k)]
        for bi, b in enumerate(bx):
            if bounds[bi] < calm or (clamp and y < calm):
                continue
            f = (y + 0.5 - (b - seam / 2)) / seam
            inseam = np.abs(y + 0.5 - b) < seam / 2
            row = np.where(inseam, np.where(f > BY[y], rp[bi + 1], rp[bi]), row)
        img[y] = row


def paint_orb(P, img, cx, cy, r, crescent=False, colour='sun'):
    """A crisp flat disc (crescent if crescent=True). Never a halo or dithered glow."""
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= r:
                if crescent and math.hypot(x + 0.5 - cx - r * 0.5, y + 0.5 - cy + r * 0.25) < r * 0.82:
                    continue
                put(img, x, y, P(colour))


def star_field(seed, n=110, ymax=120):
    """Star list [(x, y, brightness 0..1, phase)]."""
    rs = rng(seed)
    return [(int(rs.random() * W), int(rs.random() * ymax), rs.random(), rs.random() * 6.283) for _ in range(n)]


def draw_stars(P, img, stars, fi, nf, below=None, sky=None):
    """Twinkle on whole-loop harmonics (seamless). Skip where `below[x]` (a ridge) is above the star,
    or where img is not a sky colour (sky = set of sky indices)."""
    ph = 2 * math.pi * fi / nf
    for (x, y, b, sp) in stars:
        if below is not None and y >= below[x] - 1:
            continue
        if sky is not None and int(img[y, x]) not in sky:
            continue
        tw = math.sin(ph * (1 + int(b * 3)) + sp) > 0.3
        if b > 0.55 or tw:
            img[y, x] = P('star') if (b > 0.8 and tw) else P('star2')


def cloud_sprite(P, r, w, h, ramp='cloud', cells=None, flat=0.55):
    """Hard-edged cumulus made of irregular cells (craft): every cell is its own lump with a lit
    top-left rim, a body and a shaded underside; the base is flat. 3-4 tones, no dither, no outline.
    Returns an int16 sprite (-1 = transparent), every cell kept inside the sprite box."""
    rp = P.ramp(ramp)
    spr = np.full((h, w), -1, dtype=np.int16)
    n = cells or (6 + int(r.random() * 4) + w // 10)
    cs = []
    for i in range(n):
        u = (i + 0.5 + (r.random() - 0.5) * 0.9) / n
        cr = h * (0.2 + 0.32 * math.sin(math.pi * u) ** 0.7) * (0.7 + r.random() * 0.6)
        cr = min(h * 0.48, cr, w / 2.6)
        ex = 1.0 + r.random() * 0.35                # cells are a little wider than tall
        cx = cr * ex + u * (w - 2 * cr * ex)
        cy = h - cr * flat - r.random() * h * 0.3 - math.sin(math.pi * u) * h * 0.18
        cs.append((cx, max(cr, cy), cr, ex, r.random()))
    base = h - 1
    for y in range(h):
        for x in range(w):
            best = None
            for cx, cy, cr, ex, sd in cs:
                nx, ny = (x + 0.5 - cx) / (cr * ex), (y + 0.5 - cy) / cr
                d = nx * nx + ny * ny
                if d <= 1 and (best is None or cy > best[0]):     # the lower (nearer) cell lies in front
                    best = (cy, nx, ny, d, sd)
            if best is None:
                continue
            _, nx, ny, d, sd = best
            # each cell: lit rim on its upper-left edge, body, shaded lower part; the cell in front cuts a
            # clear edge into the shaded underside of the cell behind, so every cell reads on its own
            rim = d > 0.45 + sd * 0.15 and (ny * 0.85 + nx * 0.5) < -0.25
            if rim:
                k = 0
            elif ny > 0.35 - sd * 0.2:
                k = 2
            else:
                k = 1
            if y >= base - 1:
                k = max(k, 2 if y < base else 3)
            spr[y, x] = rp[min(len(rp) - 1, k)]
    return spr


def blit(img, spr, x0, y0, mask=None, wrap=False):
    """Draw sprite at (x0, y0); mask (H x W bool) blocks pixels; wrap=True wraps horizontally."""
    h, w = spr.shape
    ys, xs = np.nonzero(spr >= 0)
    X, Y = xs + int(x0), ys + int(y0)
    if wrap:
        X = X % W
    ok = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
    X, Y, v = X[ok], Y[ok], spr[ys[ok], xs[ok]]
    if mask is not None:
        keep = ~mask[Y, X]
        X, Y, v = X[keep], Y[keep], v[keep]
    img[Y, X] = v


def belt_offset(fi, nf, period):
    """Whole-pixel offset of a belt that drifts exactly `period` px per loop (seamless: offset(nf) == 0 mod
    period). Use for tileable cloud belts / ripple patterns whose pattern repeats every `period` px."""
    return (fi * period) // nf
