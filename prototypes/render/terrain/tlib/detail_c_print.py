"""detail_c_print: the screen-print pass for approach C (Track T, 2026-12-28 pm, t-details).

A real screen print has a fixed set of inks and no shape smaller than the stencil allows. After the app-size
downsample, `screen_print(path)` maps every land pixel to one of the image's K dominant inks, runs a 3x3 mode
vote and folds every ink island smaller than `min_px` into its neighbours, so anti-alias slivers, 1-px lines and
stray dots become part of the designed shape they belong to (a crown, a ledge, a roof). The sky (above the
skyline) is untouched. `protect(a)` -> bool mask keeps deliberate tiny marks (lit night windows, stars).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _land(a):
    if LAND_MASK is not None and LAND_MASK.shape == a.shape[:2]:
        return LAND_MASK
    if LAND_MASK is not None and (LAND_MASK.shape[0] * 2, LAND_MASK.shape[1] * 2) == a.shape[:2]:
        # cycle 5: the looks export's @2x canvas (check.skyline there let the moon halo and sky into the land)
        return LAND_MASK.repeat(2, axis=0).repeat(2, axis=1)
    import check
    sk = check.skyline(a)
    rows = np.arange(a.shape[0])[:, None]
    return rows >= sk[None, :]


LAND_MASK = None
SCOPE = None                 # cycle 4: app-size mask of where the print may act (far/middle land + lake)


def set_scope(before, after, lab, dist, hero_dmin, near_d=350.0, item_d=2200.0, exclude=None, ss=2):
    """Cycle 4 (the print pass regressed near detail): the print acts only on far/middle land and the lake.
    Never on the hero (terrain beyond `hero_dmin`), the near ground (closer than `near_d`), `exclude` (the drawn
    bank) or any pixel a drawn item changed closer than `item_d` (items keep their sub-shapes and tones: the
    with-items minus without-items diff is their own layer, composited after the pass)."""
    global SCOPE
    from scipy import ndimage as ndi
    b = np.asarray(before)[..., :3].astype(np.int16)
    a = np.asarray(after)[..., :3].astype(np.int16)
    drawn = np.abs(a - b).sum(-1) > 6
    drawn = ndi.binary_dilation(drawn, iterations=2)
    terr = (lab > 0) & (lab < 200)
    hero = terr & (dist >= hero_dmin)
    ok = terr & ~hero & (dist >= near_d) & ~(drawn & (dist < item_d))
    if exclude is not None:
        ok &= ~exclude
    H, W = ok.shape
    o = ok[:H // ss * ss, :W // ss * ss].reshape(H // ss, ss, W // ss, ss).all(axis=(1, 3))
    SCOPE = o
    return o


def set_land(lab, ss=2):
    """Remember the render's own land mask (DEM label > 0, at app size) so the print never touches the sky,
    clouds or birds (check.skyline's jumps at birds let gradient sky into the land)."""
    global LAND_MASK
    from scipy import ndimage as ndi
    m = (lab[::ss, ::ss] > 0) & (lab[::ss, ::ss] < 200)          # terrain + water (sky labels are 200+)
    LAND_MASK = ndi.binary_erosion(m, iterations=1)


def inks_of(a, land, k, accents=8):
    """The K dominant 12-level colour bins of the land; centre = mean colour of each bin's pixels. `accents`
    of the K slots are reserved for the most used saturated bins (torii vermilion, maple red, blossom pink,
    jackets) so a small accent never collapses into a dominant ink."""
    q = (a // 12).astype(np.int32)
    key = (q[..., 0] * 32 + q[..., 1]) * 32 + q[..., 2]
    kl = key[land]
    u, inv, c = np.unique(kl, return_inverse=True, return_counts=True)
    order = list(np.argsort(-c)[:k - accents])
    ub = np.stack([u // 1024, (u // 32) % 32, u % 32], 1) * 12 + 6
    chroma = ub.max(1) - ub.min(1)
    sat = [j for j in np.argsort(-c) if chroma[j] >= 70 and j not in order and c[j] >= 12]
    order += sat[:accents]
    order += [j for j in np.argsort(-c) if j not in order][:max(0, k - len(order))]
    # distinct colours: a bin far (> 40 RGB) from every chosen ink keeps its own ink (dark larch timber must not
    # become the dark forest green); up to `accents` more
    chosen = ub[order].astype(np.float32)
    extra = 0
    for j in np.argsort(-c):
        if extra >= accents or c[j] < 20:
            break
        if j in order:
            continue
        if np.sqrt(((chosen - ub[j]) ** 2).sum(1)).min() > 40:
            order.append(j)
            chosen = np.vstack([chosen, ub[j][None].astype(np.float32)])
            extra += 1
    pix = a[land].astype(np.float64)
    cents = []
    for j in order:
        m = inv == j
        cents.append(pix[m].mean(0))
    return np.array(cents, np.float32)


def nearest(pix, cents):
    best = np.full(pix.shape[0], 1e12, np.float32)
    lab = np.zeros(pix.shape[0], np.uint8)
    for i, c in enumerate(cents):
        d = ((pix - c) ** 2).sum(1)
        m = d < best
        best[m] = d[m]
        lab[m] = i + 1
    return lab


def fold_small(idx, land, min_px, keep):
    from scipy import ndimage as ndi
    small = np.zeros(idx.shape, bool)
    for v in np.unique(idx[land]):
        if v == 0:
            continue
        comp, n = ndi.label(idx == v)
        if not n:
            continue
        sz = np.bincount(comp.ravel())
        sz[0] = 10 ** 9
        small |= (sz < min_px)[comp]
    small &= land & ~keep
    if small.any():
        src = ~small & land
        _, (iy, ix) = ndi.distance_transform_edt(~src, return_indices=True)
        idx = idx.copy()
        idx[small] = idx[iy[small], ix[small]]
    return idx, int(small.sum())


def screen_print(path, k=40, min_px=12, passes=3, protect=None, land=None, log=print, soft=None):
    """`soft=(k2, min2)` (cycle 4): outside SCOPE (near ground, drawn items, the hero) a gentle pass of its own:
    k2 inks chosen from that region only (so an item's lit/mid/shade sub-tones keep separate inks), no mode vote,
    only islands under `min2` px (anti-alias slivers) folded. Sub-shapes and tones survive."""
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).copy()
    if land is None:
        land = _land(a)
    full_land = land
    scope = SCOPE
    if scope is not None and scope.shape != land.shape and land.shape == (scope.shape[0] * 2, scope.shape[1] * 2):
        # cycle 5: the looks export replays the scene on the unresized @2x canvas; lift the app-size scope to it
        # and scale the island sizes (px areas) with it
        scope = scope.repeat(2, axis=0).repeat(2, axis=1)
        min_px = min_px * 4
        if soft is not None:
            soft = (soft[0], soft[1] * 4)
    if scope is not None and scope.shape == land.shape:
        land = land & scope
    keep = protect(a) if protect is not None else np.zeros(land.shape, bool)
    cents = inks_of(a, land & ~keep, k)
    idx = np.zeros(land.shape, np.uint8)
    idx[land] = nearest(a[land].astype(np.float32), cents)
    for p in range(passes):
        mf = np.asarray(Image.fromarray(idx, "L").filter(ImageFilter.ModeFilter(3)))
        idx = np.where(land & ~keep, mf, idx)
        idx, n = fold_small(idx, land, min_px, keep)
    lut = np.zeros((256, 3), np.uint8)
    lut[1:len(cents) + 1] = np.clip(np.round(cents), 0, 255).astype(np.uint8)
    out = a.copy()
    m = land & ~keep & (idx > 0)
    out[m] = lut[idx[m]]
    if soft is not None and scope is not None and scope.shape == land.shape:
        k2, min2 = soft
        sl = full_land & ~land
        c2 = inks_of(a, sl & ~keep, k2, accents=6)
        i2 = np.zeros(land.shape, np.uint8)
        i2[sl] = nearest(a[sl].astype(np.float32), c2)
        i2, n2 = fold_small(i2, sl, min2, keep)
        lut2 = np.zeros((256, 3), np.uint8)
        lut2[1:len(c2) + 1] = np.clip(np.round(c2), 0, 255).astype(np.uint8)
        m2 = sl & ~keep & (i2 > 0)
        out[m2] = lut2[i2[m2]]
        log(f"    screen_print soft: {len(c2)} inks on {int(sl.mean() * 100)}% of the frame, folded {n2} px")
    Image.fromarray(out).save(path)
    log(f"    screen_print: {len(cents)} inks, last pass folded {n} px -> {os.path.basename(path)}")
    return out


def warm_lights(a):
    """Lit windows/lamps at night: bright warm pixels."""
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    return (r > 170) & (g > 110) & (r - b > 60)


if __name__ == "__main__":
    # trial on copies: python -m tlib.detail_c_print IN OUT [k] [min_px]
    import shutil
    src, dst = sys.argv[1], sys.argv[2]
    shutil.copy(src, dst)
    kk = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    mp = int(sys.argv[4]) if len(sys.argv) > 4 else 12
    night = "-h21" in src
    screen_print(dst, k=kk, min_px=mp, protect=warm_lights if night else None)
