"""Water: reflections inside the palette (LUT), whole-pixel mirror, broken waterline, ripples, glitter by
colour cycling, light streaks at night. Everything periodic in the loop (nf frames)."""
import math
import numpy as np
from .canvas import W, H, rng, vnoise


MIRROR_RAMPS = ('water', 'snow', 'ice', 'glacier', 'rock', 'forest', 'hill', 'far', 'sky', 'cloud')
PALE_OK = ('water', 'snow', 'ice', 'glacier', 'sky', 'cloud', 'glint', 'far')


def make_lut(P, cand_ramps, tint_ramp='water', tint_step=4, mix=0.42, dark=0.92, flatten=None, cand=None,
             pale_guard=None, pale_ok=PALE_OK):
    """Map every palette index to its reflection colour, chosen from the candidate ramps (no alpha).
    reflection = (colour * (1-mix) + water[tint_step] * mix) * dark, snapped to the nearest candidate.

    Pick candidates with care: a pale non-water ramp (snags, meadow, sand, lichen) among the candidates
    can win over snow, so a white peak mirrors as beige blotches. Pass only water/snow/rock/forest/sky/
    cloud ramps (MIRROR_RAMPS), or:
      cand=[indices]   explicit candidate palette indices (overrides cand_ramps);
      pale_guard=L     drop candidate entries brighter than luma L (0-255, e.g. 150) unless they belong to
                       a ramp in pale_ok (water/snow/ice/sky/cloud/...). Default None = no guard (existing
                       scenes identical).

    flatten: {ramp name: group size} (or a list of names = group size 2) merges neighbouring steps of a ramp
    before the mapping, so fine texture on the source (a snow lattice on rock, lit/dark rock speckle) reflects
    as one calm tone per group instead of a busy copy. E.g. flatten={'rock': 2, 'snow': 3}."""
    cols = np.array(P.cols, dtype=float)
    if flatten:
        if not isinstance(flatten, dict):
            flatten = {k: 2 for k in flatten}
        for name, g in flatten.items():
            rp = P.ramp(name)
            for s in range(0, len(rp), max(1, g)):
                grp = rp[s:s + g]
                cols[grp] = cols[grp].mean(0)
    tint = np.array(P.cols[P.ramp(tint_ramp)[min(tint_step, len(P.ramp(tint_ramp)) - 1)]], dtype=float)
    if cand is not None:
        cand = sorted({int(i) for i in cand})
    else:
        cand = sorted({i for r in cand_ramps for i in P.ramp(r)})
    if pale_guard is not None:
        ok = {i for r in pale_ok if P.has(r) for i in P.ramp(r)}
        luma = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
        cand = [i for i in cand if i in ok or luma(P.cols[i]) <= pale_guard] or cand
    cc = np.array([P.cols[i] for i in cand], dtype=float)
    lut = np.zeros(len(cols), dtype=np.int16)
    for i, c in enumerate(cols):
        t = (c * (1 - mix) + tint * mix) * dark
        lut[i] = cand[int(((cc - t) ** 2).sum(1).argmin())]
    return lut


def waterline(P, water_ramp='water', seed=97, night=False):
    """A broken edge row: short calm sky-lit runs where sheltered, -1 (= the shore's own dark reflection)
    elsewhere. Never one ruled pale line across the frame. Callers add jetties into the returned row."""
    wr = P.ramp(water_ramp)
    en = vnoise(seed)
    row = np.full(W, -1, dtype=np.int16)
    for x in range(W):
        v = en(x * 0.18)
        if v > 0.74 and not night:
            row[x] = wr[1]
        elif v > 0.72:
            row[x] = wr[2]
    return row


class Glitter:
    """A glitter path under the sun/moon by colour cycling: fixed glint cells, each cycling through
    (glint, light water, off) with its own phase, every 2 frames. Periodic if nf % (2*len(cycle)) == 0."""

    def __init__(self, P, x, y0, y1, n=40, seed=1000, spread0=5, spread_k=0.9, water_ramp='water'):
        r = rng(seed)
        self.cells = []
        for _ in range(n):
            yy = y0 + int(r.random() ** 1.3 * (y1 - y0))
            sp = spread0 + (yy - y0) * spread_k
            xx = int(round(x + (r.random() - 0.5) * 2 * sp))
            ln = 1 + int(r.random() * 3 + (yy - y0) * 0.04)
            self.cells.append((xx, yy, ln, int(r.random() * 8)))
        wr = P.ramp(water_ramp)
        self.cycle = [P('glint'), P('glint'), wr[0], -1, -1, wr[0], -1, -1]

    def draw(self, img, fi):
        L = len(self.cycle)
        for xx, yy, ln, ph in self.cells:
            c = self.cycle[(fi // 2 + ph) % L]
            if c < 0:
                continue
            for j in range(ln):
                if 0 <= xx + j < W and 0 <= yy < H:
                    img[yy, xx + j] = c if (j < ln - 1 or ln == 1) else self.cycle[2]


def lake_shift(y, wy, fi, nf, calm=10, shimmer=0.35, shimmer_grow=0.05):
    """paint_lake's whole-pixel row shift for row y at loop frame fi (np.roll amount)."""
    ph = 2 * math.pi * fi / nf
    dy = y - wy
    return int(round(math.sin(y * 1.3 + ph * 4) * (shimmer + max(0, dy - calm) * shimmer_grow)))


def paint_lake(P, img, upper, wy, lut, fi, nf, edge=None, night=False, water_ramp='water',
               calm=10, ripple_seed=11, shimmer=0.35, shimmer_grow=0.05, ripples=True, mirror_rows=None):
    """Paint rows wy..H-1 as the lake: whole-pixel mirror of `upper` about row wy (tinted via lut), a row
    shimmer that grows with distance from the shore, sparse irregular ripple dashes that drift exactly
    their 64 px period per loop (seamless), none in the first `calm` rows so the mountain's reflection
    reads. edge: optional row (W,) for the waterline (-1 keeps the reflection).
    ripples=False: a glassy pond, no ripple dashes at all (the row shimmer stays; shimmer=0 for none).
    mirror_rows: which row of `upper` each lake row reflects, instead of the plain mirror 2*wy - y - 1:
    a sequence of H - wy source rows (row wy first; < 0 = open water fill) or a function y -> source
    row. Use it to drop a tall near bank from the reflection (Denali: after a 2-3 row bank edge, take the
    rows above the far land's foot), without copying `upper` by hand.
    When pixlib.export is recording, the plain mirror is exported as a `reflect` item (lut + shift table) and
    the ripples/waterline as a sprite on top; with mirror_rows the lake is exported as an ordinary stage.
    A water ramp shorter than 7 steps uses its last step wherever step 5 is asked for."""
    wr = P.ramp(water_ramp)
    w5 = wr[min(5, len(wr) - 1)]
    from .export import mark_reflect
    if mirror_rows is None:
        mark_reflect('water', img, wy, lut, int(w5),
                     [lake_shift(y, wy, fi, nf, calm, shimmer, shimmer_grow) for y in range(wy, H)])
    r = rng(ripple_seed)
    for y in range(wy, H):
        if mirror_rows is None:
            src = 2 * wy - y - 1
        elif callable(mirror_rows):
            src = int(mirror_rows(y))
        else:
            src = int(mirror_rows[y - wy])
        dy = y - wy
        sh = lake_shift(y, wy, fi, nf, calm, shimmer, shimmer_grow)
        row = lut[np.roll(upper[src], sh)] if src >= 0 else np.full(W, w5, dtype=np.int16)
        img[y] = row
        # ripples: each row gets 1-2 dashes per 64 px at its own phase and length
        if not ripples:
            pass
        elif dy > calm:
            drift = (fi * 64 // nf) * (1 if y % 2 else -1)
            k = 1 + (dy > 30)
            starts = (r.random(k) * 64).astype(int)
            lens = 2 + (r.random(k) * (dy / 12)).astype(int)
            dark = r.random() < 0.35
            for s, ln in zip(starts, lens):
                for x0 in range(-64, W + 64, 64):
                    for j in range(ln):
                        xx = (x0 + s + j + drift)
                        if 0 <= xx < W:
                            img[y, xx] = (w5 if dark else (wr[1] if not night else wr[2]))
        else:
            r.random(5)
        if dy == 0 and edge is not None:
            e = edge >= 0
            img[y, e] = edge[e]


def light_streaks(P, img, lights, wy, fi, nf, water_ramp='water'):
    """Night: broken vertical streaks under each light (x, y): short 2-3 px dashes with 1-2 px gaps that
    thin out with distance (no single-pixel rain), re-seeded every 3 frames (periodic)."""
    wr = P.ramp(water_ramp)
    ph = 2 * math.pi * fi / nf
    lr = rng(3000 + (fi // 3) % max(1, nf // 3))
    for (lx, ly) in lights:
        ln = 6 + 2 * (wy - ly) + int(lr.random() * 7)
        yy = wy + 1
        while yy < min(H, wy + 1 + ln):
            seg = 2 + int(lr.random() * 2)
            on = lr.random() < 0.9 - 0.5 * (yy - wy) / ln
            xx = lx + int(round(math.sin(yy * 1.3 + ph * 4) * 0.6))
            for j in range(seg):
                y2 = yy + j
                if on and 0 <= xx < W and y2 < H:
                    img[y2, xx] = P('lamp') if (y2 - wy) < 4 else P('win') if (y2 - wy) < ln * 0.6 else wr[0]
            yy += seg + 1 + int(lr.random() * 2)
