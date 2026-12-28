"""Detail grain by depth band (STYLE.md 14a): is the foreground as finely drawn as the hero mountain?

    nice uv run --with numpy --with pillow --with scipy python detail.py <png...> [--json out.json]
        [--foot Y | --foots foots.json] [--split 0.4] [--masks DIR] [--debug DIR] [--quiet]
    (--debug DIR writes a band overlay per image: hero red, far yellow, middle green, near blue, sky dimmed)

Style-agnostic (works on any PNG: golden-age, terrain, pixel). Measured on the 1280x820 frame (an @2x image is
halved first, as check.py does), with check.py's inks (16-level bins of flat pixels, 32 at night; sky and water
gradients merged into one ink; anti-alias blends are not inks).

Regions
  sky     flood from the top row through small colour steps (<= 6 per channel; <= 32 between clearly blue
          pixels, for pixel-art sky bands), then per column every pixel down to the lowest flooded one (clouds,
          stars and birds are sky).
  hero    the hero mountain: inks found just under the summit (highest land pixel), flood-filled (8-connected, same
          inks, no blends) from the summit, holes filled, plus all land under the stretch of skyline that keeps
          falling away from the summit on both sides. foot = 98th-percentile row of the flood (clamped to
          summit + 15 % .. 80 % of the height); --foot Y overrides; --foots file.json = {"<file name part>": Y}.
  far     land above the foot that is not hero (side ranges, foothills, distant slopes).
  middle  land rows foot .. foot + split x (H - foot) (default split 0.4); near = the rest below.
  --masks DIR uses DIR/<image stem>-{hero,far,middle,near}.png (white = in) instead, where present.
  Night images (-h21 ... -h04) take sky, hero and foot from their -h12.00 sibling when it exists (same frame; dark
  skies meet dark mountains in steps too small to flood reliably); "geometry_from" in the JSON says which.
  --geometry REF.png takes sky, hero and foot from REF for every image (compare variants of one frame on the SAME
  bands: builders' versions of a scene against last night's; a variant's own hero flood can swallow a new hill).

Per band
  shapes_per_10k  8-connected one-ink components of >= 4 px whose centre lies in the band, per 10,000 band px.
  median_area     median px of those components (smaller = finer grain).
  edge_density    share of band px on an edge (max channel step > 24 to the right/down neighbour, check.py).
  tones_local     distinct inks holding >= 4 % of each 24x24 tile that is >= 80 % band, mean over tiles (flat
                  primitives on flat ground ~1.3-1.5; articulated pixel-set ground ~2-2.6). The most reliable tone measure.
  objects         the band's ground inks (each >= 12 % of the band) removed, the rest split into 8-connected objects
                  of 80 px .. 5 % of the frame. tones / tones_mean = inks per object (>= 6 px and >= 3 %).
  straight_share  share of edge px lying in axis-aligned straight runs >= 16 px (horizontal steps along a row or
                  vertical steps down a column): ruled bands, box walls, flat-topped plates. Nearest-neighbour pixel
                  art (pixel_scale k > 1 detected) needs runs >= 16 x k/2 px, since all its edges are axis-aligned.
  primitive_share EXPERIMENTAL: share of one-ink components (>= 80 px, centred in the band) that are a single flat
                  primitive: filled outline near-convex (solidity > 0.95), at most a window or two inside (filled
                  <= 1.15 x area), and a standalone silhouette (mean colour differs from a 2-px ring around it by
                  > 60 in some channel). `primitives` = their count. It catches planted crude items (the reviewer
                  canary's box house, lollipop tree and grey ellipse rock: near 0 -> 7) but pixel-art flower heads
                  and stones count too (pixel Matterhorn near 10), so it does not rank styles: use it on
                  before/after pairs of one scene.
  blockiness      = straight_share (0 = organic, 1 = all ruled edges).
Grain ratios: near/hero and middle/hero of shapes_per_10k and edge_density (target >= ~1: the near and middle
ground not coarser than the hero), plus blockiness near - hero.
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402

RUN = 16           # straight run length (px at 1280)
OBJ_MIN = 80       # smallest object for the primitive test
TILE = 24
SKY_T = 6          # largest per-channel step inside the sky flood (painted gradients step 1-3 per row)
SKY_BAND_T = 32    # ... between two clearly blue pixels (pixel-art sky bands step by 17-29)
BANDS = ("hero", "far", "middle", "near")
ST8 = np.ones((3, 3), int)


def is_night(path):
    return any(t in os.path.basename(path) for t in ("-h21", "-h22", "-h23", "-h00", "-h01", "-h02", "-h03", "-h04"))


def sky_mask(lab, a):
    """Sky = the edge-free region flood-filled from the top row (pixels joined while every step to the neighbour
    is <= SKY_T per channel: gradients and pixel-art sky bands pass, a silhouette stops it), then per column every
    pixel down to the lowest flooded pixel (so clouds, stars, moon and birds count as sky). Flood is limited to the
    upper 75 % of the rows."""
    H, W = lab.shape
    ai = a.astype(np.int16)
    blue = ((ai[..., 2] >= ai[..., 0] + 60) & (ai[..., 2] >= ai[..., 1] + 15)
            & (ai[..., 1] >= ai[..., 0] + 20))   # clearly sky-blue (cyan-leaning; purple mountain shades are not)
    open_ = np.ones((H, W), bool)
    dh = np.abs(ai[:, 1:] - ai[:, :-1]).max(2) > np.where(blue[:, 1:] & blue[:, :-1], SKY_BAND_T, SKY_T)
    dv = np.abs(ai[1:, :] - ai[:-1, :]).max(2) > np.where(blue[1:, :] & blue[:-1, :], SKY_BAND_T, SKY_T)
    open_[:, :-1] &= ~dh
    open_[:, 1:] &= ~dh
    open_[:-1, :] &= ~dv
    open_[1:, :] &= ~dv
    open_[int(H * 0.75):] = False
    cc, _ = ndi.label(open_, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    ids = np.unique(cc[0][cc[0] > 0])
    sz = np.bincount(cc.ravel())
    ids = [j for j in ids if sz[j] >= H * W * 0.002]
    top = np.isin(cc, ids)
    rows = np.arange(H)[:, None]
    has = top.any(0)
    low = np.where(has, H - 1 - np.argmax(top[::-1], 0), -1)
    sky = rows <= low[None, :]
    return sky, low


def hero_mask(lab, sky, low, foot=None):
    H, W = lab.shape
    land = ~sky
    sy = int(low.min()) + 1                      # summit row: highest land
    xs = np.flatnonzero(low == low.min())
    sx = int(np.median(xs))
    y0, y1 = sy, min(H, sy + int(H * 0.12))
    x0, x1 = max(0, sx - int(W * 0.04)), min(W, sx + int(W * 0.04))
    win = lab[y0:y1, x0:x1][land[y0:y1, x0:x1]]
    win = win[win >= 0]
    inks = [int(i) for i, c in zip(*np.unique(win, return_counts=True)) if c >= max(8, 0.03 * win.size)]
    m = np.isin(lab, inks) & land
    cc, _ = ndi.label(m, structure=ST8)
    seeds = np.unique(cc[y0:y1, x0:x1])
    seeds = seeds[seeds > 0]
    reg = np.isin(cc, seeds)
    # a few px of blend/other ink between same-hero inks should not split the region
    reg = ndi.binary_closing(reg, structure=ST8, iterations=2) & land
    reg = ndi.binary_fill_holes(reg)
    ys = np.nonzero(reg)[0]
    est = int(np.percentile(ys, 98)) if len(ys) else int(H * 0.6)
    est = int(np.clip(est, sy + H * 0.15, H * 0.80))
    f = int(foot) if foot is not None else est
    # widen to the whole silhouette: from the summit, walk the skyline outwards while it keeps falling (bumps of
    # <= 4 px allowed) and stays above the foot; the hero = land above the foot under that stretch of skyline
    sky_row = low + 1
    span = [sx, sx]
    for d, k in ((-1, 0), (1, 1)):
        x, best = sx, sky_row[sx]
        while 0 <= x + d < W and sky_row[x + d] >= best - 4 and sky_row[x + d] < f:
            x += d
            best = max(best, sky_row[x])
        span[k] = x
    cols = np.zeros(W, bool)
    cols[span[0]:span[1] + 1] = True
    reg = reg | (land & cols[None, :])
    reg[f:] = False
    return reg, f, est, (sx, sy)


def components(lab, land):
    """All one-ink 8-connected components >= 4 px on land: arrays of ink, size, cy, cx, plus label maps."""
    out = []
    for i in np.unique(lab[(lab >= 0) & land]):
        cc, n = ndi.label((lab == i) & land, structure=ST8)
        if n == 0:
            continue
        sz = np.bincount(cc.ravel())[1:]
        idx = np.flatnonzero(sz >= 4) + 1
        if len(idx) == 0:
            continue
        com = np.array(ndi.center_of_mass(np.ones_like(cc), cc, idx)).reshape(-1, 2)
        sl = ndi.find_objects(cc)
        for j, (cy, cx) in zip(idx, com):
            out.append((int(i), int(sz[j - 1]), cy, cx, sl[j - 1], cc, int(j)))
    return out


def pixel_scale(a):
    """Integer upscale factor of nearest-neighbour pixel art (4 for the pixel set's 320x205 -> 1280), else 1."""
    for k in (8, 6, 5, 4, 3, 2):
        H, W = a.shape[0] // k * k, a.shape[1] // k * k
        b = a[:H, :W]
        up = np.repeat(np.repeat(b[::k, ::k], k, 0), k, 1)
        if (np.abs(up - b).max(2) <= 2).mean() > 0.97:
            return k
    return 1


def objects(lab, band, a):
    """Objects in a band: the band's ground inks (each covering >= 12 % of the band) are removed; the remaining
    land pixels (any ink, blends included) form 8-connected objects (a rock with all its facets, a tree, a house).
    Returns a list of dicts: px, tones (inks with >= 6 px and >= 3 % of the object), solidity of the filled
    outline, primitive flag (one ink >= 90 % of its px and solidity > 0.95)."""
    H, W = lab.shape
    area = band.sum()
    vals = lab[band]
    cnt = np.bincount(vals[vals >= 0]) if (vals >= 0).any() else np.zeros(1, int)
    ground = np.flatnonzero(cnt >= 0.12 * area)
    m = band & ~np.isin(lab, ground)
    cc, n = ndi.label(m, structure=ST8)
    if n == 0:
        return []
    sz = np.bincount(cc.ravel())
    sl = ndi.find_objects(cc)
    out = []
    for j in np.flatnonzero((sz[1:] >= OBJ_MIN) & (sz[1:] <= H * W * 0.05)) + 1:
        s = sl[j - 1]
        om = cc[s] == j
        ink = lab[s][om]
        ink = ink[ink >= 0]
        c = np.bincount(ink) if ink.size else np.zeros(1, int)
        tones = int(((c >= 6) & (c >= 0.03 * om.sum())).sum())
        filled = ndi.binary_fill_holes(om)
        er = filled & ~ndi.binary_erosion(filled, structure=ST8)
        yy, xx = np.nonzero(er)
        pts = np.concatenate([np.stack([yy + dy, xx + dx], 1) for dy in (0, 1) for dx in (0, 1)])
        try:
            sol = float(filled.sum() / ConvexHull(pts).volume)
        except Exception:
            sol = 1.0
        one = c.max() >= 0.9 * om.sum() if ink.size else True
        out.append({"px": int(om.sum()), "tones": tones, "solidity": sol, "primitive": bool(one and sol > 0.95)})
    return out


def flat_primitives(comps, R, a, H, W):
    """Single flat primitives among one-ink components centred in band R: >= OBJ_MIN px, at most 5 % of the frame,
    filled outline near-convex (solidity > 0.95), little inside it (filled <= 1.15 x area: a window or two), and a
    standalone silhouette: its mean colour differs from the mean of a 2-px ring around it by > 60 in some channel
    (a facet beside its own lit/shade tones does not count). Returns (count, total, px of primitives, px total)."""
    n = t = pn = pt = 0
    for (i, s, cy, cx, sl, cc, j) in comps:
        if s < OBJ_MIN or s > H * W * 0.05 or not R[int(cy), int(cx)]:
            continue
        t += 1
        pt += s
        y0, y1 = max(0, sl[0].start - 3), min(H, sl[0].stop + 3)
        x0, x1 = max(0, sl[1].start - 3), min(W, sl[1].stop + 3)
        m = cc[y0:y1, x0:x1] == j
        filled = ndi.binary_fill_holes(m)
        if filled.sum() > 1.15 * s:
            continue
        er = filled & ~ndi.binary_erosion(filled, structure=ST8)
        yy, xx = np.nonzero(er)
        pts = np.concatenate([np.stack([yy + dy, xx + dx], 1) for dy in (0, 1) for dx in (0, 1)])
        try:
            sol = filled.sum() / ConvexHull(pts).volume
        except Exception:
            sol = 1.0
        if sol <= 0.95:
            continue
        ring = ndi.binary_dilation(filled, structure=ST8, iterations=2) & ~filled
        sub = a[y0:y1, x0:x1]
        if not ring.any() or np.abs(sub[m].mean(0) - sub[ring].mean(0)).max() <= 60:
            continue
        n += 1
        pn += s
    return n, t, pn, pt


def straight_edges(a, run=RUN):
    """Edge maps split by direction, and the share of each lying in axis-aligned runs >= `run` px."""
    eh = np.zeros(a.shape[:2], bool)   # step between row y and y+1 -> a horizontal edge running along x
    ev = np.zeros(a.shape[:2], bool)   # step between col x and x+1 -> a vertical edge running down y
    eh[:-1, :] = np.abs(a[1:, :] - a[:-1, :]).max(2) > check.EDGE_T
    ev[:, :-1] = np.abs(a[:, 1:] - a[:, :-1]).max(2) > check.EDGE_T

    def long_runs(m):           # runs along axis 1
        out = np.zeros_like(m)
        p = np.pad(m.astype(np.int8), ((0, 0), (1, 1)))
        d = np.diff(p, axis=1)
        for r in range(m.shape[0]):
            st, en = np.flatnonzero(d[r] == 1), np.flatnonzero(d[r] == -1)
            for s0, e0 in zip(st, en):
                if e0 - s0 >= run:
                    out[r, s0:e0] = True
        return out
    sh = long_runs(eh)
    sv = long_runs(ev.T).T
    return eh, ev, sh, sv


def tile_tones(lab, band):
    H, W = lab.shape
    vals = []
    for y in range(0, H - TILE + 1, TILE):
        for x in range(0, W - TILE + 1, TILE):
            b = band[y:y + TILE, x:x + TILE]
            if b.mean() < 0.8:
                continue
            t = lab[y:y + TILE, x:x + TILE][b]
            t = t[t >= 0]
            if t.size == 0:
                continue
            c = np.bincount(t - t.min())
            vals.append(int((c >= 0.04 * TILE * TILE).sum()))
    return vals


def load_mask(masks, path, name, shape):
    if not masks:
        return None
    stem = os.path.splitext(os.path.basename(path))[0]
    p = os.path.join(masks, f"{stem}-{name}.png")
    if not os.path.exists(p):
        return None
    m = Image.open(p).convert("L").resize((shape[1], shape[0]), Image.NEAREST)
    return np.asarray(m) > 127


def r4(x):
    return None if x is None else round(float(x), 4)


def measure(path, foot=None, split=0.4, masks=None, debug=None, geo_ref=None):
    a = check.load(path)
    H, W = a.shape[:2]
    lab, _, _ = check.ink_map(a, 32 if is_night(path) else 16)
    geo = path
    if is_night(path):      # night skies meet dark mountains in tiny steps: take the regions from the noon sibling
        for t in ("-h21.00", "-h22.00", "-h23.00", "-h00.00", "-h01.00", "-h02.00", "-h03.00", "-h04.00"):
            sib = path.replace(t, "-h12.00")
            if sib != path and os.path.exists(sib):
                geo = sib
                break
    if geo_ref:
        geo = geo_ref
    if geo != path:
        ga = check.load(geo)
        glab, _, _ = check.ink_map(ga, 16)
        sky, low = sky_mask(glab, ga)
        land = ~sky
        hero, f, est, summit = hero_mask(glab, sky, low, foot)
    else:
        sky, low = sky_mask(lab, a)
        land = ~sky
        hero, f, est, summit = hero_mask(lab, sky, low, foot)
    rows = np.arange(H)[:, None]
    above = (rows < f) & land
    mid_end = f + int(round(split * (H - f)))
    regions = {"hero": hero, "far": above & ~hero,
               "middle": (rows >= f) & (rows < mid_end) & land, "near": (rows >= mid_end) & land}
    for k in BANDS:
        m = load_mask(masks, path, k, (H, W))
        if m is not None:
            regions[k] = m & land
    if debug:
        ov = (a * 0.45).astype(np.uint8)
        for k, col in (("hero", (230, 60, 60)), ("far", (230, 200, 60)), ("middle", (60, 200, 90)),
                       ("near", (70, 110, 230))):
            ov[regions[k]] = (ov[regions[k]] + np.array(col) * 0.55).clip(0, 255).astype(np.uint8)
        os.makedirs(debug, exist_ok=True)
        tag = os.path.basename(os.path.dirname(os.path.abspath(path)))
        Image.fromarray(ov).save(os.path.join(debug, f"{tag}-{os.path.basename(path)}"))
    e = check.edges(a)
    k = pixel_scale(a)
    run = RUN * max(1, k // 2)          # pixel art: every edge is axis-aligned by construction; ask for 2x longer runs
    eh, ev, sh, sv = straight_edges(a, run)
    comps = components(lab, land)
    cy = np.array([c[2] for c in comps]).astype(int).clip(0, H - 1)
    cx = np.array([c[3] for c in comps]).astype(int).clip(0, W - 1)
    sizes = np.array([c[1] for c in comps])
    res = {"file": path, "tod": "night" if is_night(path) else "day", "foot": f, "foot_estimate": est,
           "geometry_from": geo, "pixel_scale": k, "straight_run": run,
           "summit": list(summit), "middle_end": mid_end, "bands": {}}
    for k, R in list(regions.items()) + [("all", land)]:
        area = int(R.sum())
        if area < 500:
            res["bands"][k] = {"area": area}
            continue
        inb = R[cy, cx] if len(comps) else np.zeros(0, bool)
        n = int(inb.sum())
        obj = objects(lab, R, a)
        pn, ptot, ppx, pall = flat_primitives(comps, R, a, H, W)
        etot = int((eh & R).sum() + (ev & R).sum())
        straight = (int((sh & R).sum() + (sv & R).sum()) / etot) if etot else 0.0
        ps = pn / ptot if ptot else 0.0
        tones = tile_tones(lab, R)
        res["bands"][k] = {
            "area": area, "shapes": n, "shapes_per_10k": r4(n / area * 1e4),
            "median_area": float(np.median(sizes[inb])) if n else None,
            "edge_density": r4(e[R].mean()),
            "tones": float(np.median([o["tones"] for o in obj])) if obj else None,
            "tones_mean": r4(np.mean([o["tones"] for o in obj])) if obj else None,
            "tones_local": r4(np.mean(tones)) if tones else None,
            "objects": len(obj), "objects_per_10k": r4(len(obj) / area * 1e4),
            "straight_share": r4(straight), "primitives": pn, "primitive_share": r4(ps),
            "primitive_area_share": r4(ppx / pall) if pall else 0.0, "blockiness": r4(straight)}
    b = res["bands"]

    def ratio(x, y, key):
        try:
            return r4(b[x][key] / b[y][key])
        except (KeyError, TypeError, ZeroDivisionError):
            return None
    res["grain"] = {"near_hero_shapes": ratio("near", "hero", "shapes_per_10k"),
                    "middle_hero_shapes": ratio("middle", "hero", "shapes_per_10k"),
                    "near_hero_edges": ratio("near", "hero", "edge_density"),
                    "middle_hero_edges": ratio("middle", "hero", "edge_density"),
                    "near_minus_hero_blockiness": r4(b["near"].get("blockiness", 0) - b["hero"].get("blockiness", 0))
                    if "blockiness" in b["near"] and "blockiness" in b["hero"] else None}
    return res


def line(r):
    b, g = r["bands"], r["grain"]

    def f(k):
        x = b.get(k, {})
        if "shapes_per_10k" not in x:
            return f"{k[:3]} -"
        return (f"{k[:3]} sh{x['shapes_per_10k']:5.1f} ed{x['edge_density']:.3f} to{x['tones_local'] or 0:.1f} "
                f"bl{x['blockiness']:.2f}")
    return (f"{os.path.basename(os.path.dirname(r['file']))[:16]:16s} {os.path.basename(r['file'])[:22]:22s} "
            f"foot {r['foot']:3d} | " + " | ".join(f(k) for k in BANDS) +
            f" | near/hero sh {g['near_hero_shapes']} ed {g['near_hero_edges']} mid/hero sh {g['middle_hero_shapes']}"
            f" ed {g['middle_hero_edges']}")


def main(argv):
    out, foot, foots, split, masks, quiet, debug, geo_ref, files = None, None, {}, 0.4, None, False, None, None, []
    it = iter(argv)
    for x in it:
        if x == "--json":
            out = next(it)
        elif x == "--foot":
            foot = int(next(it))
        elif x == "--foots":
            with open(next(it)) as fh:
                foots = json.load(fh)
        elif x == "--split":
            split = float(next(it))
        elif x == "--masks":
            masks = next(it)
        elif x == "--quiet":
            quiet = True
        elif x == "--geometry":
            geo_ref = next(it)
        elif x == "--debug":
            debug = next(it)
        else:
            files.append(x)
    res = []
    for p in files:
        fo = foot
        for k, v in foots.items():
            if k in p:
                fo = v
        try:
            r = measure(p, fo, split, masks, debug, geo_ref)
        except (OSError, ValueError) as ex:      # a render still being written: skip it, say so
            print(f"{p}: skipped ({type(ex).__name__}: {ex})", flush=True)
            continue
        res.append(r)
        if not quiet:
            print(line(r), flush=True)
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w") as fh:
            json.dump(res, fh, indent=1)
    return res


if __name__ == "__main__":
    main(sys.argv[1:])
