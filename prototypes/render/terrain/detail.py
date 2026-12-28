"""Detail per depth band: is the foreground drawn at the same grain as the mountain? (STYLE.md "Measuring detail")

Image-only: works on any 1280x820 app render (terrain, golden-age, pixel set...).

Usage (in prototypes/render/terrain):
  uv run --with numpy --with pillow --with scipy python detail.py IMG [IMG ...] [--json OUT.json] [--label NAME]

Regions (rows of the app frame)
  sky      above check.py's skyline (per column)
  hero     land above the FOOT row. foot = the lowest open skyline (95th percentile of the per-column skyline,
           ignoring 4 % at each frame edge), but at least 22 % of (H - summit row) below the summit row, at most
           0.70 H. So the hero is the mountain mass the skyline draws (hero + its flanking ranges).
  far / middle / near
           the land rows from the foot to the frame bottom in equal thirds.
  If a depth-label PNG sits next to the image (<peak>-hHH.MM-depth.png, one byte per px: 1 hero, 2 far,
  3 middle, 4 near, 5 water (left out of every band), 0 sky) it replaces the row split.

Pixel art: an image that is an exact k x k block upscale (pixel set: k = 4) is measured at app pixels like the
others, but straight-run lengths are counted in grain units (>= 6 k px), so staircase diagonals are not "straight".

Measures per region (hero, far, middle, near)
  shapes_10k   connected components of one ink per 10,000 land px. Inks = check.py's land inks (colours
               quantized to 12 levels, >= 0.2 % share), every land px mapped to its nearest ink, then a 3x3 mode
               filter (AA slivers do not count). A component belongs to the region holding its centroid.
  med_area     the GRAIN: pixel-weighted median area (px) of the region's one-ink shapes (cut at the region's
               borders) of 9 px .. 2 % of the region's land: the size of the mark a typical px sits in. Specks
               (< 9 px, AA and dither) and big fills (lake, sky-like slabs > 2 %) are left out. (A plain median
               over all components is dominated by AA slivers and dither: med_area_plain, for reference only.)
  edge         share of land px with a luma step > 24 to a 4-neighbour that is also land in the same region
               (band borders and the skyline do not count)
  tones        objects: the region's background inks are those covering >= 8 % of its land (ground, forest,
               water fills); an object is an 8-connected group of non-background px, 60 k^2 - 20,000 px (a house
               with its roof, a tree with its lit and shade sides, a rock with its planes; k = pixel-art block).
               tones = mean number of inks holding >= 4 k^2 px inside an object.
  straight     share of ink-border length (unit edges between two different inks) lying in horizontal or
               vertical runs >= 6 grain px
  flat_prims   area share of the region's one-ink marks (60 k^2 px .. 2 % of the region) that are a single flat
               primitive: solidity (area / convex hull area) > 0.93 and a bbox fill of a rectangle (>= 0.90),
               ellipse (pi/4 +- 0.05) or triangle (0.5 +- 0.05): box walls, bar roofs, lollipop crowns, domes
  blocky       0.5 * straight + 0.5 * flat_prims
  ink_max      the largest single ink's share of the region's land; fill_max the largest one-ink patch's share
               (STYLE 17.2: <= 0.35 near/middle, <= 0.45 far; lakes count unless a depth PNG marks them water)
Ratios
  grain_ratio  near med_area / hero med_area (1 = same grain; > 1 = the foreground is coarser); also middle/hero
  edge_near_hero, edge_middle_hero  edge density ratios (< 1 = the foreground is plainer than the mountain)
  blocky_near_hero  near blocky / hero blocky;  blocky_fg = mean blocky of middle and near (absolute)
  blocky_tiles the 3 blockiest non-overlapping 96x96 tiles of the far/middle/near land [x, y, score]: where to look
  coarse_tiles the 3 coarsest such tiles [x, y, median px of the 9-6000 px marks there] (tiles >= 80 % foreground,
               >= 30 % covered by marks, so open water/fills are skipped)
  carpet       per band: share of 96x96 tiles (step 48, >= 70 % in the band) that are an even field of tiny alike
               marks: >= 150 one-ink marks of 4-400 px, median area <= 24 px, nearest-neighbour spacing IQR/median
               < 0.55 (an even crown carpet is noise even when the grain looks fine; STYLE 17.5). Target <= 0.10.
               Rows in `at`: [x, y, marks, median area, spacing spread, cover (marks' area / tile)]. It also flags
               dense fields of tiny FRAGMENTS of bigger items (t-details Kilimanjaro noon middle 0.28: banana fans on
               a slope, varied at 2x): always look at the tiles (`detail_crops.py --carpets`); cover does not
               separate the two (0.5-0.67 both).
  hero2        the hero bounded by the mountain, not by rows (STYLE 17.3): `--hero-box x,y,w,h` (app px), else
               `hero_auto` = the bright (top 20 % luma) land connected to the skyline within 0.25 W of the summit,
               down by 0.35 x its own height, within the columns where the skyline stands above it. A non-noon image
               with a `<peak>-h12.00-app.png` sibling uses the noon's box (`noon-box`: moonlit land is bright
               everywhere). Reported next to
               the row hero (both kept): grain_ratio_hero2, edge_near_hero2, edge_middle_hero2, shapes_near_hero2
               (hero2 shapes_10k counts components cut at the box, so compare it only with itself before/after).
               On Fuji the row hero ran down into the foothill forest, so finer forest detail LOWERED the hero grain
               and raised grain_ratio; hero2 stops at the snow cone's flanks.
Calibration (2026-12-28 pm, 4 peaks x noon/night): terrain-1228 grain_ratio 0.58-4.99, blocky_fg 0.16-0.55;
  pixel set grain_ratio 0.24-0.74, blocky_fg 0.07-0.19; terrain > pixel on both for every peak and hour.
  Validation on Denali and Everest (noon + night): blocky_fg still separates (terrain 0.22-0.38, pixel
  0.11-0.15, 4 of 4 pairs) but grain_ratio does NOT (terrain 0.35-1.82, pixel 0.66-1.38: the pixel set's near
  ground there is big lake and spruce masses). So blocky_fg is the primary measure; grain_ratio compares an
  image with its own before, never across styles.
  Edge density does NOT separate them (posterized heroes are flat planes; near houses and shores add edges),
  so read edge with the grain, not alone.
"""
import json
import os
import re
import sys
import time

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402

REGIONS = ("hero", "far", "middle", "near")


def block_factor(a):
    for k in (8, 6, 5, 4, 3, 2):
        H, W = a.shape[:2]
        if H % k or W % k:
            continue
        small = a[::k, ::k]
        up = np.repeat(np.repeat(small, k, 0), k, 1)
        if (up == a).all(axis=2).mean() > 0.97:
            return k
    return 1


def ink_index(a, land):
    """Every land px -> nearest kept ink (1..n), 3x3 mode filtered; 0 = sky (check.specks_map)."""
    key, keep, nink = check.inks_of(a, land)
    _, _, idx = check.specks_map(a, land, key, keep)
    idx = idx.copy()
    idx[~land] = 0
    return idx, nink


def foot_row(sk, H, W, summit_row):
    e = int(0.04 * W)
    f = int(np.percentile(sk[e:W - e], 95))
    f = max(f, int(summit_row + 0.22 * (H - summit_row)))
    return min(f, int(0.70 * H))


def region_map(path, sk, H, W):
    """Per-px region label: 0 sky, 1 hero, 2 far, 3 middle, 4 near. Returns (labels, foot, source)."""
    rows = np.arange(H)[:, None]
    land = rows >= sk[None, :]
    m = re.match(r"(.+-h\d\d\.\d\d)-app(@2x)?\.png$", os.path.basename(path))
    if m:
        dp = os.path.join(os.path.dirname(path), m.group(1) + "-depth.png")
        if os.path.exists(dp):
            lab = np.asarray(Image.open(dp).convert("L").resize((W, H), Image.NEAREST)).astype(np.uint8)
            lab = np.where(land & (lab >= 1) & (lab <= 4), lab, 0).astype(np.uint8)   # 5 = water: left out
            hero_rows = np.nonzero((lab == 1).any(1))[0]
            return lab, int(hero_rows.max()) if len(hero_rows) else 0, "depth-png"
    from scipy.ndimage import maximum_filter1d
    sko = maximum_filter1d(sk, 61, mode="nearest")
    summit_row = int(sko.min())
    foot = foot_row(sk, H, W, summit_row)
    edges = np.linspace(foot, H, 4).astype(int)
    lab = np.zeros((H, W), np.uint8)
    lab[:foot] = 1
    for i, (y0, y1) in enumerate(zip(edges[:-1], edges[1:])):
        lab[y0:y1] = 2 + i
    lab[~land] = 0
    return lab, foot, "rows"


def region_components(idx, reg):
    """Areas of the one-ink components inside one region (cut at its borders)."""
    sub_rows = np.nonzero(reg.any(1))[0]
    sl = slice(int(sub_rows.min()), int(sub_rows.max()) + 1)
    I, R = idx[sl], reg[sl]
    out = []
    for v in np.unique(I[R]):
        comp, n = ndi.label((I == v) & R)
        if n:
            out.append(np.bincount(comp.ravel(), minlength=n + 1)[1:])
    return np.concatenate(out) if out else np.zeros(0, int)


def wmedian(areas):
    """Pixel-weighted median component area: the size of the shape a typical px sits in."""
    if not len(areas):
        return None
    s = np.sort(areas)
    c = np.cumsum(s)
    return float(s[np.searchsorted(c, c[-1] / 2)])


def components(idx, lab):
    """All one-ink components: arrays (area, region of centroid)."""
    areas, regs = [], []
    H, W = idx.shape
    yy = np.arange(H)[:, None].repeat(W, 1)
    xx = np.arange(W)[None, :].repeat(H, 0)
    for v in np.unique(idx):
        if v == 0:
            continue
        comp, n = ndi.label(idx == v)
        if not n:
            continue
        cnt = np.bincount(comp.ravel(), minlength=n + 1)[1:]
        sy = np.bincount(comp.ravel(), weights=yy.ravel(), minlength=n + 1)[1:]
        sx = np.bincount(comp.ravel(), weights=xx.ravel(), minlength=n + 1)[1:]
        cy = np.clip((sy / cnt).astype(int), 0, H - 1)
        cx = np.clip((sx / cnt).astype(int), 0, W - 1)
        r = lab[cy, cx]
        # a centroid outside its own (curved) component may fall in sky: use the region of its first px
        bad = r == 0
        if bad.any():
            for j in np.nonzero(bad)[0]:
                ys, xs = np.nonzero(comp == j + 1)
                r[j] = lab[ys[0], xs[0]]
        areas.append(cnt)
        regs.append(r)
    return np.concatenate(areas), np.concatenate(regs)


def edge_density(L, reg):
    num = np.zeros(L.shape, bool)
    dx = (np.abs(np.diff(L, axis=1)) > 24) & reg[:, 1:] & reg[:, :-1]
    dy = (np.abs(np.diff(L, axis=0)) > 24) & reg[1:, :] & reg[:-1, :]
    num[:, 1:] |= dx
    num[:, :-1] |= dx
    num[1:, :] |= dy
    num[:-1, :] |= dy
    return float((num & reg).sum() / max(1, reg.sum()))


def straight_share(idx, reg, k):
    T = 6 * k
    tot, straight = 0, 0
    # horizontal border segments (between rows y and y+1): runs along x
    bh = (idx[1:, :] != idx[:-1, :]) & reg[1:, :] & reg[:-1, :]
    bv = (idx[:, 1:] != idx[:, :-1]) & reg[:, 1:] & reg[:, :-1]
    for b, st in ((bh, np.array([[0, 0, 0], [1, 1, 1], [0, 0, 0]])), (bv, np.array([[0, 1, 0], [0, 1, 0], [0, 1, 0]]))):
        comp, n = ndi.label(b, structure=st)
        if not n:
            continue
        sz = np.bincount(comp.ravel())[1:]
        tot += int(sz.sum())
        straight += int(sz[sz >= T].sum())
    return straight / max(1, tot), tot


def solidity(mask):
    from scipy.spatial import ConvexHull
    area = int(mask.sum())
    # boundary px corners give the hull of the pixel squares
    er = ndi.binary_erosion(mask)
    ys, xs = np.nonzero(mask & ~er)
    if len(ys) < 3:
        return 1.0
    pts = np.concatenate([np.stack([xs + dx, ys + dy], 1) for dx in (0, 1) for dy in (0, 1)])
    try:
        hull = ConvexHull(pts)
    except Exception:
        return 1.0
    return area / max(1.0, hull.volume)


def primitives(idx, reg, k=1):
    """Area share of the region's one-ink marks (60 k^2 px .. 2 % of the region) that are a single flat
    primitive: solidity > 0.93 and a bbox fill of a rectangle (>= 0.90), an ellipse (pi/4 +- 0.05) or a
    triangle (0.5 +- 0.05)."""
    n = int(reg.sum())
    rows = np.nonzero(reg.any(1))[0]
    sl0 = slice(int(rows.min()), int(rows.max()) + 1)
    I, R = idx[sl0], reg[sl0]
    tot, prim = 0, 0
    for v in np.unique(I[R]):
        comp, m = ndi.label((I == v) & R)
        if not m:
            continue
        sz = np.bincount(comp.ravel())
        for j, sl in enumerate(ndi.find_objects(comp)):
            a_ = int(sz[j + 1])
            if sl is None or not 60 * k * k <= a_ <= 0.02 * n:
                continue
            tot += a_
            fill = a_ / ((sl[0].stop - sl[0].start) * (sl[1].stop - sl[1].start))
            if fill >= 0.90 or abs(fill - np.pi / 4) <= 0.05 or abs(fill - 0.5) <= 0.05:
                if solidity(comp[sl] == j + 1) > 0.93:
                    prim += a_
    return prim / tot if tot else None


def blocky_tiles(idx, lab, k=1, T=96, top=3):
    """Where the foreground is blockiest: 96x96 tiles (step 48) of the far/middle/near land, each scored like
    `blocky` (0.5 straight share of its ink borders + 0.5 area share of flat primitives among its 60 k^2 - 6000 px
    one-ink marks); tiles with < 150 border units are skipped. Returns the `top` tiles as [x, y, score]."""
    fgm = lab >= 2
    st = np.array([[0, 0, 0], [1, 1, 1], [0, 0, 0]])
    bh = np.zeros(idx.shape, bool)
    bh[:-1] = (idx[1:] != idx[:-1]) & fgm[1:] & fgm[:-1]
    bv = np.zeros(idx.shape, bool)
    bv[:, :-1] = (idx[:, 1:] != idx[:, :-1]) & fgm[:, 1:] & fgm[:, :-1]
    straight = np.zeros(idx.shape, bool)
    for b, s in ((bh, st), (bv, st.T)):
        comp, n = ndi.label(b, structure=s)
        if n:
            sz = np.bincount(comp.ravel())
            sz[0] = 0
            straight |= (sz >= 6 * k)[comp] & b
    border = bh.astype(np.int32) + bv
    strl = (straight & bh).astype(np.int32) + (straight & bv)
    cand = np.zeros(idx.shape, bool)
    prim = np.zeros(idx.shape, bool)
    amap = np.zeros(idx.shape, np.float32)      # area of the mark (9..6000 px) each px sits in, 0 elsewhere
    for v in np.unique(idx[fgm]):
        comp, n = ndi.label((idx == v) & fgm)
        if not n:
            continue
        sz = np.bincount(comp.ravel())
        keep = (sz >= 9) & (sz <= 6000)
        keep[0] = False
        amap += np.where(keep[comp], sz[comp], 0).astype(np.float32)
        for j, sl in enumerate(ndi.find_objects(comp)):
            a_ = int(sz[j + 1])
            if sl is None or not 60 * k * k <= a_ <= 6000:
                continue
            m = comp[sl] == j + 1
            cand[sl] |= m
            fill = a_ / m.size
            if (fill >= 0.90 or abs(fill - np.pi / 4) <= 0.05 or abs(fill - 0.5) <= 0.05) and solidity(m) > 0.93:
                prim[sl] |= m
    H, W = idx.shape
    res, coarse = [], []
    for y in range(0, H - T + 1, T // 2):
        for x in range(0, W - T + 1, T // 2):
            am = amap[y:y + T, x:x + T]
            if (am > 0).mean() >= 0.3 and fgm[y:y + T, x:x + T].mean() >= 0.8:
                coarse.append([x, y, float(np.median(am[am > 0]))])
            b = border[y:y + T, x:x + T].sum()
            if b < 150:
                continue
            c = cand[y:y + T, x:x + T].sum()
            p = prim[y:y + T, x:x + T].sum() / c if c else 0.0
            res.append([x, y, round(float(0.5 * strl[y:y + T, x:x + T].sum() / b + 0.5 * p), 3)])

    def best(lst):
        lst.sort(key=lambda r: -r[2])
        out = []
        for r in lst:                      # non-overlapping best tiles
            if all(abs(r[0] - o[0]) >= T or abs(r[1] - o[1]) >= T for o in out):
                out.append(r)
            if len(out) == top:
                break
        return out
    return best(res), best(coarse)


def objects(idx, reg, k=1):
    """Objects in one region: tones per object and single flat primitive share (see module doc)."""
    inks = idx[reg]
    if inks.size == 0:
        return None, None, 0
    u, c = np.unique(inks, return_counts=True)
    bg = u[c / inks.size >= 0.08]
    fg = reg & ~np.isin(idx, bg)
    comp, n = ndi.label(fg, structure=np.ones((3, 3)))
    if not n:
        return None, None, 0
    sz = np.bincount(comp.ravel())
    tones, prim_px, obj_px = [], 0, 0
    for j, sl in enumerate(ndi.find_objects(comp)):
        if sl is None or not 60 * k * k <= sz[j + 1] <= 20000:
            continue
        m = comp[sl] == j + 1
        vals = idx[sl][m]
        vu, vc = np.unique(vals, return_counts=True)
        tones.append(int((vc >= 4 * k * k).sum()))
        obj_px += int(sz[j + 1])
        if vc.max() / vc.sum() >= 0.90 and solidity(m) > 0.93:
            prim_px += int(sz[j + 1])
    if not tones:
        return None, None, 0
    return float(np.mean(tones)), prim_px / obj_px, len(tones)


def mark_table(idx, lab, amin=9, amax=400):
    """All one-ink marks of amin..amax px on the land: arrays (area, cy, cx, region of centroid)."""
    H, W = idx.shape
    yy = np.arange(H)[:, None].repeat(W, 1).ravel()
    xx = np.arange(W)[None, :].repeat(H, 0).ravel()
    A, Y, X = [], [], []
    for v in np.unique(idx):
        if v == 0:
            continue
        comp, n = ndi.label(idx == v)
        if not n:
            continue
        c = comp.ravel()
        cnt = np.bincount(c, minlength=n + 1)[1:]
        sy = np.bincount(c, weights=yy, minlength=n + 1)[1:]
        sx = np.bincount(c, weights=xx, minlength=n + 1)[1:]
        k = (cnt >= amin) & (cnt <= amax)
        A.append(cnt[k])
        Y.append(sy[k] / cnt[k])
        X.append(sx[k] / cnt[k])
    A, Y, X = (np.concatenate(v) if v else np.zeros(0) for v in (A, Y, X))
    R = lab[np.clip(Y.astype(int), 0, H - 1), np.clip(X.astype(int), 0, W - 1)]
    return A, Y, X, R


CARPET = dict(T=96, step=48, nmin=150, med_area=24, cv_nn=0.55, band=0.7, amin=4, amax=400, cover=0.0)


def carpet_bands(idx, lab, marks=None):
    """Even fields of same-size tiny marks per band (STYLE 17.5). A 96x96 tile (step 48) with >= 70 % of its px in
    one band is a CARPET tile when it holds >= 150 one-ink marks of 4-400 px (centroids inside; ~1 mark per 60 px2),
    their median area is <= 24 px (tiny, alike) and their nearest-neighbour spacing is even (IQR / median < 0.55).
    Calibrated 2026-12-28 pm: C's Fuji crown carpet 250-300 marks/tile (median 8 px, spacing spread 0.38-0.49);
    the pixel set's densest tiles <= 102 marks; terrain-1228 Rainier's near meadow <= 120. Marks' AREA spread does
    not separate (every crown's lit/shade fragments widen it), so size is read from the median.
    Returns {band: dict(share, tiles, carpet, at=[[x, y, n, med_area, nn_spread]...], densest)}."""
    from scipy.spatial import cKDTree
    A, Y, X, R = marks if marks is not None else mark_table(idx, lab, CARPET["amin"], CARPET["amax"])
    H, W = idx.shape
    T, S = CARPET["T"], CARPET["step"]
    out = {}
    for i, name in enumerate(REGIONS):
        rid = i + 1
        tiles, hits, worst = 0, [], None
        for y in range(0, H - T + 1, S):
            for x in range(0, W - T + 1, S):
                if (lab[y:y + T, x:x + T] == rid).mean() < CARPET["band"]:
                    continue
                tiles += 1
                k = (Y >= y) & (Y < y + T) & (X >= x) & (X < x + T) & (R > 0)
                n = int(k.sum())
                if n < 3:
                    continue
                a = A[k].astype(float)
                pts = np.stack([X[k], Y[k]], 1)
                d, _ = cKDTree(pts).query(pts, k=2)
                nn = d[:, 1]
                qn = np.percentile(nn, [25, 50, 75])
                cvn = float((qn[2] - qn[0]) / max(1e-6, qn[1]))
                row = [x, y, n, float(np.median(a)), round(cvn, 2), round(float(a.sum()) / (T * T), 2)]
                if (n >= CARPET["nmin"] and row[3] <= CARPET["med_area"] and cvn < CARPET["cv_nn"]
                        and row[5] >= CARPET["cover"]):
                    hits.append(row)
                if worst is None or n > worst[2]:
                    worst = row
        out[name] = dict(share=round(len(hits) / tiles, 3) if tiles else None, tiles=tiles, carpet=len(hits),
                         at=hits[:6], densest=worst)
    return out


def hero_auto(L, land, sk, foot, H, W):
    """The hero bounded by the mountain itself, not by rows: the bright (snow/lit rock) land connected to the
    skyline near the summit, then down by 0.35 x its own height (the flanks under the snow), within the columns
    where the skyline stands above the bright region's foot. Returns (mask, box [x, y, w, h])."""
    from scipy.ndimage import median_filter
    e = int(0.04 * W)
    skm = median_filter(sk.astype(float), 9, mode="nearest")
    sx = e + int(np.argmin(skm[e:W - e]))
    srow = int(skm[sx])
    upper = land & (np.arange(H)[:, None] < max(foot, srow + 40))
    if upper.sum() < 500:
        return None, None
    thr = np.percentile(L[upper], 80)
    br = ndi.binary_closing(upper & (L >= thr), np.ones((5, 5)))
    comp, n = ndi.label(br)
    if not n:
        return None, None
    # components that reach within 25 px of the skyline within 0.25 W of the summit column
    near_sk = np.zeros((H, W), bool)
    for x in range(max(0, sx - W // 4), min(W, sx + W // 4)):
        near_sk[int(sk[x]):int(sk[x]) + 25, x] = True
    ids = np.unique(comp[near_sk & br])
    ids = ids[ids > 0]
    if not len(ids):
        return None, None
    sz = np.bincount(comp.ravel())
    ids = ids[sz[ids] >= 0.15 * sz[ids].max()]
    m = np.isin(comp, ids)
    ys, xs = np.nonzero(m)
    bb = int(np.percentile(ys, 97))
    bottom = min(foot, int(bb + 0.35 * (bb - srow)))
    cols = sk < bb
    xs_ok = np.nonzero(cols)[0]
    x0, x1 = int(max(xs.min() - 0.05 * W, xs_ok.min())), int(min(xs.max() + 0.05 * W, xs_ok.max() + 1))
    mask = land & (np.arange(H)[:, None] < bottom)
    mask[:, :x0] = False
    mask[:, x1:] = False
    return mask, [x0, srow, x1 - x0, bottom - srow]


def region_stats(idx, L, reg, areas_reg, k):
    n = int(reg.sum())
    ys = np.nonzero(reg.any(1))[0]
    st, blen = straight_share(idx, reg, k)
    tones, _, nobj = objects(idx, reg, k)
    prims = primitives(idx, reg, k)
    ra = region_components(idx, reg)
    r9 = ra[ra >= 9]
    rc = r9[r9 <= 0.02 * n]
    r = dict(rows=[int(ys.min()), int(ys.max()) + 1], land_px=n,
             shapes_10k=round(len(areas_reg) / n * 1e4, 2) if areas_reg is not None else round(len(r9) / n * 1e4, 2),
             med_area=wmedian(rc),
             med_area_plain=float(np.median(r9)) if len(r9) else None,
             edge=round(edge_density(L, reg), 4),
             tones=None if tones is None else round(tones, 2),
             objects=nobj,
             straight=round(st, 3),
             flat_prims=None if prims is None else round(prims, 3))
    r["blocky"] = round(0.5 * st + 0.5 * (prims or 0.0), 3)
    return r


def noon_box(path):
    """For a non-noon image (<peak>-hHH.MM-app.png, HH != 12) whose noon sibling sits next to it: the noon's
    hero_auto box (moonlit land is bright everywhere, so a night's own bright region over-reaches)."""
    m = re.match(r"(.+)-h(\d\d)\.(\d\d)-app(@2x)?\.png$", os.path.basename(path))
    if not m or m.group(2) == "12":
        return None
    sib = os.path.join(os.path.dirname(path), f"{m.group(1)}-h12.00-app.png")
    if not os.path.exists(sib):
        return None
    im = Image.open(sib).convert("RGB")
    if im.size != (1280, 820):
        im = im.resize((1280, 820), Image.LANCZOS)
    a = np.asarray(im)
    H, W, _ = a.shape
    L = check.luma(a.astype(np.float32))
    sk = check.skyline(a)
    land = np.arange(H)[:, None] >= sk[None, :]
    _, foot, _ = region_map(sib, sk, H, W)
    _, box = hero_auto(L, land, sk, foot, H, W)
    return box


def measure(path, label=None, hero_box=None):
    t0 = time.time()
    im = Image.open(path).convert("RGB")
    if im.size != (1280, 820):
        im = im.resize((1280, 820), Image.LANCZOS)
    a = np.asarray(im)
    H, W, _ = a.shape
    k = block_factor(a)
    L = check.luma(a.astype(np.float32))
    sk = check.skyline(a)
    land = np.arange(H)[:, None] >= sk[None, :]
    idx, nink = ink_index(a, land)
    lab, foot, src = region_map(path, sk, H, W)
    areas, regs = components(idx, lab)
    out = dict(image=os.path.basename(path), label=label, path=path, block=k, inks=nink, foot=foot,
               regions_from=src, regions={})
    for i, name in enumerate(REGIONS):
        reg = lab == i + 1
        n = int(reg.sum())
        if n < 6000:                       # a sliver (e.g. a depth band mostly under water) says nothing
            out["regions"][name] = None
            continue
        ys = np.nonzero(reg.any(1))[0]
        ar = areas[regs == i + 1]
        st, blen = straight_share(idx, reg, k)
        tones, _, nobj = objects(idx, reg, k)
        prims = primitives(idx, reg, k)
        ra = region_components(idx, reg)
        r9 = ra[ra >= 9]
        rc = r9[r9 <= 0.02 * n]
        r = dict(rows=[int(ys.min()), int(ys.max()) + 1], land_px=n,
                 shapes_10k=round(len(ar) / n * 1e4, 2),
                 med_area=wmedian(rc),
                 med_area_plain=float(np.median(r9)) if len(r9) else None,
                 edge=round(edge_density(L, reg), 4),
                 tones=None if tones is None else round(tones, 2),
                 objects=nobj,
                 straight=round(st, 3),
                 flat_prims=None if prims is None else round(prims, 3))
        r["blocky"] = round(0.5 * st + 0.5 * (prims or 0.0), 3)
        # flat ink (STYLE 17.2): the largest single ink's share of the band, and the largest one-ink patch's share
        vals, cnts = np.unique(idx[reg], return_counts=True)
        r["ink_max"] = round(float(cnts.max() / n), 3)
        r["fill_max"] = round(float(ra.max() / n), 3) if len(ra) else None
        out["regions"][name] = r
    R = out["regions"]

    def ratio(a_, b_, key):
        if not R.get(a_) or not R.get(b_) or not R[b_].get(key) or R[a_].get(key) is None:
            return None
        return round(R[a_][key] / R[b_][key], 3)
    out["grain_ratio"] = ratio("near", "hero", "med_area")
    out["grain_middle_hero"] = ratio("middle", "hero", "med_area")
    out["edge_near_hero"] = ratio("near", "hero", "edge")
    out["edge_middle_hero"] = ratio("middle", "hero", "edge")
    out["blocky_near_hero"] = ratio("near", "hero", "blocky")
    fg = [R[b]["blocky"] for b in ("middle", "near") if R.get(b)]
    out["blocky_fg"] = round(float(np.mean(fg)), 3) if fg else None
    out["blocky_tiles"], out["coarse_tiles"] = blocky_tiles(idx, lab, k)
    # carpets per band (STYLE 17.5)
    out["carpet"] = carpet_bands(idx, lab)
    # the hero bounded by the mountain itself (STYLE 17.3): --hero-box x,y,w,h, else (a night/dawn image with a noon
    # sibling) the noon's bright hero box, else the bright/skyline hero of this image
    hsrc = "box"
    if not hero_box:
        nb = noon_box(path)
        if nb:
            hero_box, hsrc = nb, "noon-box"
    if hero_box:
        x, y, w, h = hero_box
        hm = land.copy()
        hm[:y] = False
        hm[y + h:] = False
        hm[:, :x] = False
        hm[:, x + w:] = False
        box = list(hero_box)
    else:
        hm, box = hero_auto(L, land, sk, foot, H, W)
        hsrc = "auto"
    out["hero2"] = None
    if hm is not None and hm.sum() >= 6000:
        h2 = region_stats(idx, L, hm, None, k)
        h2.update(source=hsrc, box=box)
        out["hero2"] = h2

        def ratio2(b, key):
            if not R.get(b) or R[b].get(key) is None or not h2.get(key):
                return None
            return round(R[b][key] / h2[key], 3)
        out["grain_ratio_hero2"] = ratio2("near", "med_area")
        out["edge_near_hero2"] = ratio2("near", "edge")
        out["edge_middle_hero2"] = ratio2("middle", "edge")
        out["shapes_near_hero2"] = ratio2("near", "shapes_10k")
    out["seconds"] = round(time.time() - t0, 1)
    return out


def table(rows):
    lines = []
    hdr = (f"{'image':32s} {'region':6s} {'rows':9s} {'sh/10k':>6s} {'medA':>5s} {'edge':>6s} {'tones':>5s} "
           f"{'obj':>4s} {'strt':>5s} {'prim':>5s} {'blocky':>6s}")
    lines.append(hdr)
    for r in rows:
        for name in REGIONS:
            v = r["regions"].get(name)
            if not v:
                continue
            lines.append(f"{(r['label'] + ':' if r['label'] else '') + r['image']:32.32s} {name:6s} "
                         f"{v['rows'][0]:3d}-{v['rows'][1]:<5d} {v['shapes_10k']:6.1f} {v['med_area'] or 0:5.0f} "
                         f"{v['edge']:6.3f} {v['tones'] or 0:5.2f} {v['objects']:4d} {v['straight']:5.3f} "
                         f"{v['flat_prims'] or 0:5.3f} {v['blocky']:6.3f}")
        lines.append(f"{'':32s} -> grain_ratio {r['grain_ratio']} (middle {r['grain_middle_hero']})  "
                     f"edge near/hero {r['edge_near_hero']}  middle/hero {r['edge_middle_hero']}  "
                     f"blocky fg {r['blocky_fg']} near/hero {r['blocky_near_hero']}  "
                     f"(block {r['block']}, foot {r['foot']} {r['regions_from']}, {r['seconds']} s)")
        lines.append(f"{'':32s} -> blockiest foreground tiles (x, y, score; 96x96): {r['blocky_tiles']}")
        lines.append(f"{'':32s} -> coarsest foreground tiles (x, y, median mark px): {r['coarse_tiles']}")
        cp = r.get("carpet") or {}
        lines.append(f"{'':32s} -> carpet share per band (96x96 tiles of even same-size marks): " + "  ".join(
            f"{b} {v['share']} ({v['carpet']}/{v['tiles']})" for b, v in cp.items() if v and v["tiles"]))
        h2 = r.get("hero2")
        if h2:
            lines.append(f"{'':32s} -> hero2 ({h2['source']} box {h2['box']}): medA {h2['med_area']} edge {h2['edge']} "
                         f"sh/10k {h2['shapes_10k']}  grain_ratio {r['grain_ratio_hero2']}  edge near/hero2 "
                         f"{r['edge_near_hero2']}  middle/hero2 {r['edge_middle_hero2']}")
    return "\n".join(lines)


def main():
    args = sys.argv[1:]
    jout, label, hbox = None, None, None
    if "--hero-box" in args:
        i = args.index("--hero-box")
        hbox = [int(v) for v in args[i + 1].split(",")]
        args = args[:i] + args[i + 2:]
    if "--json" in args:
        i = args.index("--json")
        jout = args[i + 1]
        args = args[:i] + args[i + 2:]
    if "--label" in args:
        i = args.index("--label")
        label = args[i + 1]
        args = args[:i] + args[i + 2:]
    rows = [measure(p, label, hbox) for p in args]
    print(table(rows))
    if jout:
        with open(jout, "w") as f:
            json.dump(dict(format="terrain-detail/1", images=rows), f, indent=1)
    return rows


if __name__ == "__main__":
    main()
