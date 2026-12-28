"""Per-image checks for the terrain set (STYLE.md sec. 15). Image-only: works on any 1280x820 render.

Usage (in prototypes/render/terrain):
  uv run --with pillow --with numpy --with scipy python check.py IMG [IMG ...] [--json OUT.json]
Prints one line per image with every measure and the STYLE limits it breaks (FAIL list).

Measures
  skyline      per column the first row (from the top) where the colour jumps (> 18 in RGB sum/3) and stays for 3 rows
  ink_count    distinct land inks: colours quantized to 12 levels/channel covering >= 0.2 % of the land
  specks       land components < 9 px after mapping land to its inks and a 3x3 mode filter (eats AA slivers)
  hairlines    1-px-wide runs >= 6 px whose luma differs from BOTH side neighbours by > 40 (same sign)
  title_edge   share of px with a luma step > 24 (x or y) in the title box x 0-45 %, y 0-30 %
  foot_edge    same in the bottom 8 % of rows
  bands        land rows split in thirds (skyline median -> bottom): mean luma, contrast p95-p5, edge density,
               specks per band
  night        (hHH 19-04 only) land L* bins of 10 with >= 3 % share (steps), spread p90-p10, black share (L* < 12)
  summit_x     column of the highest land pixel / width
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageFilter

LIMITS = dict(ink_day=(16, 48), ink_night=(14, 40), specks=2500, hairlines=40, title_edge=0.010, foot_edge=0.08,
              summit_x=(0.55, 0.70), night_steps=3, night_black=0.5)
# calibrated 2026-12-28 03:40 on the 40 images then in renders/terrain (19 peaks): noon inks median 36 (10-63),
# night 29 (19-54), specks median ~1800 (450-5400), hairlines median 11; limits ~ median +-35 %


def luma(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def skyline(a):
    """First land row per column. A colour jump whose rows 20-40 below are mostly sky-coloured again (moon, star,
    bird, banner wisp) is skipped: the search resumes where the column is sky-coloured again."""
    H, W, _ = a.shape
    m = a.astype(np.int32).sum(axis=2) / 3.0
    af = a.astype(np.int32)
    run = np.zeros((H, W), bool)
    run[1:-2] = (np.abs(np.diff(m, axis=0))[:-2] > 18) & (np.abs(m[3:] - m[:-3]) > 18)
    sk = np.full(W, H - 1)
    for x in range(W):
        ys = np.nonzero(run[:, x])[0]
        y0 = 0
        ref = None
        for _ in range(8):
            ys_ = ys[ys >= y0]
            if not len(ys_):
                break
            y = int(ys_[0])
            if ref is None:
                ref = af[max(0, y - 6):max(1, y - 1), x].mean(0) if y >= 2 else af[min(H - 1, y + 8), x]
            seg = af[min(H - 1, y + 20):min(H, y + 40), x]
            skyish = (np.abs(seg - ref).sum(1) < 42).mean() if len(seg) else 0.0
            if skyish < 0.5:
                sk[x] = y
                break
            back = np.nonzero(np.abs(af[y + 1:, x] - ref).sum(1) < 42)[0]
            y0 = y + 1 + (int(back[0]) if len(back) else H)
    return sk


def edge_map(L, thr=24):
    e = np.zeros(L.shape, bool)
    e[:, 1:] |= np.abs(np.diff(L, axis=1)) > thr
    e[1:, :] |= np.abs(np.diff(L, axis=0)) > thr
    return e


def inks_of(a, land):
    q = (a // 12).astype(np.int32)
    key = (q[..., 0] * 32 + q[..., 1]) * 32 + q[..., 2]
    k = key[land]
    u, c = np.unique(k, return_counts=True)
    share = c / max(1, k.size)
    keep = u[share >= 0.002]
    return key, keep, int(len(keep))


def specks_map(a, land, key, keep):
    """Map land px to their nearest kept ink, mode-filter 3x3, return per-pixel 'small component' mask."""
    from scipy import ndimage as ndi
    if not len(keep):
        return np.zeros(land.shape, bool), 0
    qk = np.stack([keep // 1024, (keep // 32) % 32, keep % 32], 1).astype(np.float32) * 12 + 6
    flat = a[land].astype(np.float32)
    idx = np.zeros(land.shape, np.uint8)
    best = np.full(flat.shape[0], 1e12, np.float32)
    lab = np.zeros(flat.shape[0], np.uint8)
    for i, c in enumerate(qk[:250]):
        d = ((flat - c) ** 2).sum(1)
        m = d < best
        best[m] = d[m]
        lab[m] = i + 1
    idx[land] = lab
    idx = np.asarray(Image.fromarray(idx, "L").filter(ImageFilter.ModeFilter(3)))
    small = np.zeros(land.shape, bool)
    for v in np.unique(idx[land]):
        if v == 0:
            continue
        comp, n = ndi.label(idx == v)
        if not n:
            continue
        sz = np.bincount(comp.ravel())
        sz[0] = 10 ** 9
        tiny = sz < 9
        # count each tiny component once: mark its first pixel
        small |= tiny[comp] & land
    comp, n = ndi.label(small)
    return small, n


def hairlines(L, land):
    c = L[1:-1, 1:-1]
    lft, rgt = L[1:-1, :-2], L[1:-1, 2:]
    up, dn = L[:-2, 1:-1], L[2:, 1:-1]
    v = (((c - lft) > 40) & ((c - rgt) > 40)) | (((lft - c) > 40) & ((rgt - c) > 40))
    h = (((c - up) > 40) & ((c - dn) > 40)) | (((up - c) > 40) & ((dn - c) > 40))
    v &= land[1:-1, 1:-1]
    h &= land[1:-1, 1:-1]
    from scipy import ndimage as ndi
    n = 0
    for m, st in ((v, np.array([[0, 1, 0], [0, 1, 0], [0, 1, 0]])), (h, np.array([[0, 0, 0], [1, 1, 1], [0, 0, 0]]))):
        comp, k = ndi.label(m, structure=st)
        if k:
            sz = np.bincount(comp.ravel())[1:]
            n += int((sz >= 6).sum())
    return n


def lstar(L):
    y = (L / 255.0)
    y = np.where(y <= 0.04045, y / 12.92, ((y + 0.055) / 1.055) ** 2.4)
    return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)


def is_night(path):
    m = re.search(r"-h(\d\d)\.(\d\d)", os.path.basename(path))
    return bool(m) and (int(m.group(1)) >= 19 or int(m.group(1)) <= 4)


def summit_x(path, sk, W):
    """The hero's summit column / width, never a cloud, star, moon or tower:
    1. the scene's own trail export (<peak>-trail.json next to the image; its t = 1 point IS the summit as the
       app projects it);
    2. else the land mask's highest pixel after dropping raised skyline segments that are not land: a run of
       columns that jumps UP > 25 px from both neighbours and is narrower than 22 % of the width (cloud belt,
       banner, tower, moon on the skyline) is replaced by the lower of its neighbours, and narrow spikes
       (< 61 px: stars, birds, masts) are removed by a max filter."""
    import json
    import re
    from scipy.ndimage import maximum_filter1d
    m = re.match(r"(.+?)-h\d\d\.\d\d-app(@2x)?\.png$", os.path.basename(path))
    if m:
        tj = os.path.join(os.path.dirname(path), f"{m.group(1)}-trail.json")
        if os.path.exists(tj):
            try:
                pts = json.load(open(tj))["points"]
                top = max(pts, key=lambda p: p[2])
                return round(float(top[0]) / 1280, 3), "trail"
            except Exception:
                pass
    s = maximum_filter1d(sk.astype(float), 61, mode="nearest")
    for _ in range(4):
        d = np.diff(s)
        jumps = np.nonzero(np.abs(d) > 25)[0]
        changed = False
        for a, b in zip(jumps[:-1], jumps[1:]):
            if d[a] < 0 < d[b] and (b - a) < 0.22 * W:   # up at a, down at b: a raised segment
                s[a + 1:b + 1] = min(s[a], s[b + 1])
                changed = True
        if not changed:
            break
    lo = np.nonzero(s == s.min())[0]
    return round(float(lo.mean()) / W, 3), "land"


def check(path):
    im = Image.open(path).convert("RGB")
    if im.size != (1280, 820):
        im = im.resize((1280, 820), Image.LANCZOS)
    a = np.asarray(im)
    H, W, _ = a.shape
    L = luma(a.astype(np.float32))
    sk = skyline(a)
    rows = np.arange(H)[:, None]
    land = rows >= sk[None, :]
    key, keep, nink = inks_of(a, land)
    small, nspeck = specks_map(a, land, key, keep)
    e = edge_map(L)
    out = dict(image=os.path.basename(path), ink_count=nink, specks=int(nspeck), hairlines=hairlines(L, land))
    out["title_edge"] = round(float(e[: int(0.30 * H), : int(0.45 * W)].mean()), 4)
    out["foot_edge"] = round(float(e[int(0.92 * H):, :].mean()), 4)
    top = int(np.median(sk))
    from scipy.ndimage import maximum_filter1d
    sko = maximum_filter1d(sk, 61, mode="nearest")      # drop narrow sky objects (stars, birds, moon) from the skyline
    lo = np.nonzero(sko == sko.min())[0]
    out["summit_x"], out["summit_from"] = summit_x(path, sk, W)
    bands = {}
    edges = np.linspace(top, H, 4).astype(int)
    for name, y0, y1 in zip(("far", "middle", "near"), edges[:-1], edges[1:]):
        m = land[y0:y1]
        if m.sum() < 100:
            bands[name] = None
            continue
        Lb = L[y0:y1][m]
        bands[name] = dict(luma=round(float(Lb.mean()), 1),
                           contrast=round(float(np.percentile(Lb, 95) - np.percentile(Lb, 5)), 1),
                           edge=round(float(e[y0:y1][m].mean()), 4),
                           specks=int(small[y0:y1][m].sum()))
    out["bands"] = bands
    fails = []
    night = is_night(path)
    lo, hi = LIMITS["ink_night"] if night else LIMITS["ink_day"]
    if not lo <= nink <= hi:
        fails.append(f"ink_count {nink} not in {lo}-{hi}")
    if nspeck > LIMITS["specks"]:
        fails.append(f"specks {nspeck} > {LIMITS['specks']}")
    if out["hairlines"] > LIMITS["hairlines"]:
        fails.append(f"hairlines {out['hairlines']} > {LIMITS['hairlines']}")
    if out["title_edge"] > LIMITS["title_edge"]:
        fails.append(f"title_edge {out['title_edge']} > {LIMITS['title_edge']}")
    if out["foot_edge"] > LIMITS["foot_edge"]:
        fails.append(f"foot_edge {out['foot_edge']} > {LIMITS['foot_edge']}")
    sx0, sx1 = LIMITS["summit_x"]
    if not sx0 <= out["summit_x"] <= sx1:
        fails.append(f"summit_x {out['summit_x']} not in {sx0}-{sx1}")
    if night:
        Ls = lstar(L[land])
        hist = np.bincount(np.clip((Ls // 10).astype(int), 0, 10), minlength=11) / max(1, Ls.size)
        nv = dict(steps=int((hist >= 0.03).sum()), spread=round(float(np.percentile(Ls, 90) - np.percentile(Ls, 10)), 1),
                  black=round(float((Ls < 12).mean()), 3))
        out["night"] = nv
        if nv["steps"] < LIMITS["night_steps"]:
            fails.append(f"night steps {nv['steps']} < 3")
        if nv["black"] > LIMITS["night_black"]:
            fails.append(f"night black {nv['black']} > 0.5")
    elif bands.get("far") and bands.get("near") and bands["far"]["luma"] <= bands["near"]["luma"]:
        fails.append("value bands: far not lighter than near")
    out["fail"] = fails
    return out


def main():
    args = sys.argv[1:]
    jout = None
    if "--json" in args:
        i = args.index("--json")
        jout = args[i + 1]
        args = args[:i] + args[i + 2:]
    res = []
    for p in args:
        r = check(p)
        res.append(r)
        b = r["bands"]
        bs = " ".join(f"{k}:L{v['luma']:.0f}/c{v['contrast']:.0f}/e{v['edge']:.3f}" for k, v in b.items() if v)
        nv = f" night steps {r['night']['steps']} spread {r['night']['spread']} black {r['night']['black']}" if "night" in r else ""
        print(f"{r['image']:34s} inks {r['ink_count']:2d} specks {r['specks']:4d} hair {r['hairlines']:3d} "
              f"title {r['title_edge']:.4f} foot {r['foot_edge']:.3f} sx {r['summit_x']:.2f} | {bs}{nv}"
              + (f"\n    FAIL: {'; '.join(r['fail'])}" if r["fail"] else ""))
    if jout:
        with open(jout, "w") as f:
            json.dump(res, f, indent=1)
    return res


if __name__ == "__main__":
    main()
