"""Cycle-4 builder helpers: mask clean-up, forest edges, a near bank's reflection.

drop_small(mask, min_px)        4-connected components under min_px removed (camouflage blobs, stray plots)
conifer_edge(img, x0, x1, base, ink, ...)
                                a forest band's top as GROUPED spires: per-tree heights, groups with gaps,
                                taller in a group's middle; never a regular zigzag
bank_reflection(img, bank_top, wy, ink, rows=9, ...)
                                a near bank's own dark reflection band just above the bank's top edge in a
                                lake (where high sky objects would otherwise mirror)
"""
import math
import numpy as np

from .canvas import W, H, rng, vnoise


def drop_small(mask, min_px):
    """Copy of `mask` (2-D bool) with every 4-connected component smaller than min_px removed. Threshold noise
    into stands first, then drop the crumbs (half-dome.py: forest 'camouflage' -> stands). Pure numpy/python,
    ~10 ms on a 320x205 mask."""
    mask = np.asarray(mask, dtype=bool)
    lab = np.zeros(mask.shape, dtype=np.int32)
    out = mask.copy()
    hh, ww = mask.shape
    cur = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        cur += 1
        stack, comp = [(y0, x0)], []
        lab[y0, x0] = cur
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < hh and 0 <= xx < ww and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur
                    stack.append((yy, xx))
        if len(comp) < min_px:
            ys, xs = zip(*comp)
            out[list(ys), list(xs)] = False
    return out


def _row(v, n):
    """Scalar or per-column array -> float array of length n (W)."""
    if np.isscalar(v):
        return np.full(n, float(v))
    return np.asarray(v, dtype=float)


def conifer_edge(img, x0, x1, base, ink, seed=1, height=(3, 7), width=3, group=(3, 7), gap=(2, 7),
                 spacing=(2, 4), lit=None, lit_side=-1, envelope=0.5, mask=None, fill=0):
    """Draw the top edge of a conifer band from x0 to x1 as groups of spires.

    base:     the canopy line (row) the spires rise from: int or per-column array (W,). The band below it is
              yours to paint (fill=k also fills k rows under each spire with ink, to close the gap).
    ink:      palette index of the crowns (the dark mass); lit: optional index for a 1-col lit flank on the
              lit_side (-1 = left) of trees >= 5 px tall (kept >= 2 rows away from the tip, so no 1-px sticks).
    height:   (min, max) spire height in px for a mid-group tree; envelope (0..1) lowers trees toward a
              group's ends (0.5 = ends at about half height). Every tree draws its own height.
    width:    crown base width (3 = narrow fir/spruce, 5 = broad); the top 1-2 rows are 1 px, widening by 1 px
              per side every ~h/(width//2+1) rows.
    group:    (min, max) trees per group; gap: (min, max) px of bare canopy line between groups;
              spacing: (min, max) px between neighbouring tree axes inside a group (< width = trees touch).
    mask:     optional bool (H, W): paint only where True (keep spires off the sky above a ridge, etc.).
    Returns tops (W,) int: the highest painted row per column (H where nothing was painted), so later code can
    seat snow, mist or a mirror against the real ragged edge. Deterministic for a seed.
    """
    r = rng(seed)
    b = _row(base, W)
    tops = np.full(W, H, dtype=int)
    lit_px = []
    x = x0 + int(r.integers(0, max(1, gap[1] // 2 + 1)))
    while x < x1:
        n = int(r.integers(group[0], group[1] + 1))
        axes = []
        for i in range(n):
            axes.append(x)
            x += int(r.integers(spacing[0], spacing[1] + 1))
        for i, ax in enumerate(axes):
            if not (0 <= ax < W) or ax >= x1:
                continue
            u = (i + 0.5) / n * 2 - 1                     # -1..1 across the group
            env = 1.0 - envelope * u * u
            h = max(2, int(round((height[0] + r.random() * (height[1] - height[0])) * env)))
            half = width // 2
            step = max(1.0, (h - 1) / (half + 0.5)) if half else h
            by = int(round(b[ax]))
            for k in range(h + fill):                     # k = 0 at the tip
                y = by - h + k
                if not (0 <= y < H):
                    continue
                hw = 0 if k < 2 else min(half, int((k - 1) / step) + 1) if half else 0
                if k >= h:
                    hw = half
                for dx in range(-hw, hw + 1):
                    xx = ax + dx
                    if not (x0 <= xx < x1) or not (0 <= xx < W):
                        continue
                    if mask is not None and not mask[y, xx]:
                        continue
                    if lit is not None and h >= 5 and k >= 2 and hw >= 1 and dx == lit_side * hw:
                        lit_px.append((y, xx))
                    img[y, xx] = ink
                    tops[xx] = min(tops[xx], y)
        x += int(r.integers(gap[0], gap[1] + 1))
    # lit flanks last, and only on a group's open side: a lit column squeezed between two crowns would be a
    # 1-px stick (hairlines v_strict)
    for y, xx in lit_px:
        xo = xx + lit_side
        if not (0 <= xo < W) or img[y, xo] != ink:
            img[y, xx] = lit
    return tops


def bank_reflection(img, bank_top, wy, ink, rows=9, rough=2.0, seed=91, ink2=None, mask=None):
    """A near bank's own dark reflection in a lake: for each column, rows [bank_top - depth, bank_top) are set
    to ink (depth = rows + ragged noise of +-rough), never above the waterline row wy + 1. Use it where the
    plain mirror would show high sky objects (clouds, moon) right at the near shore (aoraki.py mirror()).
    bank_top: int or per-column array (W,) = the bank's first row; ink2: optional second (lighter) index for
    the band's upper 2 rows on columns where the noise is high (a broken, not ruled, edge).
    Returns the bool mask of painted pixels (H, W)."""
    bt = np.rint(_row(bank_top, W)).astype(int)
    n1, n2 = vnoise(seed), vnoise(seed + 1)
    out = np.zeros((H, W), dtype=bool)
    for x in range(W):
        d = rows + rough * (n1(x * 0.09) * 2 - 1) + 0.5 * rough * (n2(x * 0.31) * 2 - 1)
        top = max(wy + 1, int(round(bt[x] - d)))
        for y in range(top, min(H, bt[x])):
            if mask is not None and not mask[y, x]:
                continue
            img[y, x] = ink2 if (ink2 is not None and y < top + 2 and n2(x * 0.5 + 7) > 0.6) else ink
            out[y, x] = True
    return out
