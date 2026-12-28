"""Screen-print clean-up at app size for the poster-grammar scenes (t-details-a, STYLE 17.4).

print_pass: one-ink islands under 9 px (check.py's specks) and carpet-size islands (bbox under 6 x 6 px) take the
colour of their nearest non-island neighbour (rings of 1-3 px), so anti-aliased spire tips and tier points fold into
the shape they belong to; protected boxes (people, animals) and a protected colour (lamps) are left alone.
merge_inks: near-identical inks (12-level bins next to each other, the smaller one under `max_share` of the land)
are pulled into their bigger neighbour's bin (a shift of at most ~12 per channel), so a ramp split by a bin edge
counts as one ink.
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _land(a):
    import check as C
    H = a.shape[0]
    sk = C.skyline(a)
    return np.arange(H)[:, None] >= sk[None, :]


def _sk_min(a):
    import check as C
    return C.skyline(a).min()


def print_pass(path, iters=3, protect_rgb=None, boxes=(), y_min=0, tip=24, carpet=True, y_max=None):
    import check as C
    from scipy import ndimage as ndi
    a = np.array(Image.open(path).convert("RGB"))
    H, W, _ = a.shape
    for _ in range(iters):
        land = _land(a)
        key, keep, nink = C.inks_of(a, land)
        small, n, idx = C.specks_map(a, land, key, keep)
        for v in (np.unique(idx[land]) if carpet else []):
            if v == 0:
                continue
            comp, k = ndi.label(idx == v)
            for i, sl in enumerate(ndi.find_objects(comp)):
                if sl is None:
                    continue
                hh_, ww_ = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
                if carpet == "thin":       # anti-aliased fringe only: thinner than the 3 px smallest designed mark
                    if min(hh_, ww_) <= 2 and hh_ * ww_ <= 12:
                        small[sl] |= comp[sl] == i + 1
                elif hh_ < 6 and ww_ < 6:
                    small[sl] |= comp[sl] == i + 1
        small &= land
        small[:y_min] = False
        if y_max is not None:
            small[y_max:] = False
        small[:int(_sk_min(a)) + tip] = False            # the summit tip stays (summit_x)
        for (bx0, by0, bx1, by1) in (boxes or []):
            small[by0:by1, bx0:bx1] = False
        if protect_rgb is not None:
            small &= np.abs(a.astype(np.int16) - np.array(protect_rgb, np.int16)).sum(axis=2) > 60
        idx2 = idx.copy()
        idx2[small] = 0
        out = a.copy()
        done = np.zeros((H, W), bool)
        for r in (1, 2, 3):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if max(abs(dy), abs(dx)) != r:
                        continue
                    sh_i = np.roll(np.roll(idx2, dy, 0), dx, 1)
                    sh_a = np.roll(np.roll(a, dy, 0), dx, 1)
                    ok = small & ~done & (sh_i > 0)
                    out[ok] = sh_a[ok]
                    done |= ok
        a = out
    Image.fromarray(a).save(path)


def merge_inks(path, max_share=0.02, target=None):
    """Pull small inks into an adjacent bigger bin until the land ink count is at most `target` (or no pair left)."""
    import check as C
    a = np.array(Image.open(path).convert("RGB"))
    for _ in range(40):
        land = _land(a)
        q = (a // 12).astype(np.int32)
        key = (q[..., 0] * 32 + q[..., 1]) * 32 + q[..., 2]
        k = key[land]
        u, c = np.unique(k, return_counts=True)
        share = c / max(1, k.size)
        kept = u[share >= 0.002]
        ks = share[share >= 0.002]
        if target is not None and len(kept) <= target:
            break
        qs = np.stack([kept // 1024, (kept // 32) % 32, kept % 32], 1)
        best = None
        for i in np.argsort(ks):
            if ks[i] > max_share:
                break
            d = np.abs(qs - qs[i]).max(axis=1)
            nb = [j for j in np.nonzero(d == 1)[0] if ks[j] > ks[i]]
            if nb:
                best = (i, max(nb, key=lambda j: ks[j]))
                break
        if best is None:
            break
        i, j = best
        m = (key == kept[i]) & land
        lo = qs[j] * 12
        a[m] = np.clip(a[m].astype(np.int32), lo, lo + 11).astype(np.uint8)
    Image.fromarray(a).save(path)
