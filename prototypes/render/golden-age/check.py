"""Golden-age image checker (STYLE.md section 13): grain, inks, specks, hairlines, title/foot calm.

    nice uv run --with numpy --with pillow --with scipy python check.py <png...> [scene.py ...] [--json out.json] [--quiet]
    (a .py argument is linted for soft radial glows: `.rgrad(` outside sky/water, STYLE.md 3)

Every number is measured on the 1280x820 frame; an @2x image (2560 wide) is measured after a Lanczos halving so
both sizes give comparable numbers (STYLE.md sets the @2x grain as twice the 1280 grain).

ink:      colours of FLAT pixels (>= 4 of 8 neighbours in the same bin) binned at 16 levels per channel (32 at night);
          bins that grade into each other across many neighbouring pixel pairs (a sky or water gradient) are merged
          into one ink. `inks` = merged groups holding >= 0.01 % of the frame. Anti-alias blends are not inks.
shapes:   8-connected components of each ink. `small` = components of 4..(grain^2 - 1) px (grain = 5 px at 1280),
          `specks` = 1..3 px components lying inside another ink (a stray fleck), per depth band.
hairlines: strict 1-px runs (pixel's ink differs from both side neighbours, which share one ink): vertical runs
          >= 6 px and horizontal runs >= 12 px.
calm:     edge density (share of pixels whose max channel step to the right/down neighbour > 24) in the title box
          (upper-left 40 % x 35 %) and the foot (bottom 12 %, middle 70 % of the width); plus per row band.
stripes:  (c3) repeated parallel strips (organ pipes, combed walls, palisade crags): per 320x160 land window the
          high-passed column profile of vertical edges is autocorrelated; score = min(ac[L], ac[2L]) at a periodic
          peak; flag > 0.35. Radial/diagonal stripes are not caught (judge those by eye); legit periodic things
          also score (prayer-flag strings: Ama Dablam 0.40; fence posts: Half Dome 0.44), so look at the window.
repeats:  (c3) identical repeated shapes (stamps): per-ink components of 40-4000 px, not rectangles, keyed by bbox
          (3-px steps) + 6x6 occupancy; flag a group of >= 5.
"""
import json
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

GRAIN = 5            # smallest shape side at 1280x820 (STYLE.md); @2x = 10
BANDS = {"sky": (0.00, 0.30), "far": (0.30, 0.50), "mid": (0.50, 0.72), "near": (0.72, 1.00)}
EDGE_T = 24


def load(path):
    im = Image.open(path).convert("RGB")
    if im.width > 1280:
        im = im.resize((1280, round(im.height * 1280 / im.width)), Image.LANCZOS)
    return np.asarray(im).astype(np.int16)


def edges(a):
    e = np.zeros(a.shape[:2], bool)
    e[:, :-1] |= np.abs(a[:, 1:] - a[:, :-1]).max(2) > EDGE_T
    e[:-1, :] |= np.abs(a[1:, :] - a[:-1, :]).max(2) > EDGE_T
    return e


def ink_map(a, levels=16):
    """Returns (label map of inks, -1 = blend/rare; number of inks; per-ink pixel counts).
    `levels` per channel: 16 by day; 32 at night, where the moonlit inks sit close together in the dark and 16-level
    bins merged them into the sky gradient (Diamond Head night read 3 inks with 4 clear value steps)."""
    sh = {16: 4, 32: 3}[levels]
    NB = levels ** 3
    q = (a >> sh).astype(np.int32)
    b = q[..., 0] * levels * levels + q[..., 1] * levels + q[..., 2]
    H, W = b.shape
    pad = np.pad(b, 1, mode="edge")
    same = np.zeros_like(b)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                same += pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] == b
    flat = same >= 4
    cnt = np.bincount(b[flat], minlength=NB)
    major = cnt >= max(40, int(H * W * 0.0001))
    # union bins that grade into each other (neighbouring pixels one step apart, many times)
    parent = np.arange(NB)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for s0, s1 in ((b[:, :-1], b[:, 1:]), (b[:-1, :], b[1:, :])):
        m = (s0 != s1) & major[s0] & major[s1]
        x0, x1 = s0[m], s1[m]
        d = np.maximum.reduce([np.abs(x0 // (levels * levels) - x1 // (levels * levels)), np.abs(x0 // levels % levels - x1 // levels % levels),
                               np.abs(x0 % levels - x1 % levels)])
        x0, x1 = x0[d <= 1], x1[d <= 1]
        if len(x0) == 0:
            continue
        pairs, n = np.unique(np.stack([np.minimum(x0, x1), np.maximum(x0, x1)], 1), axis=0, return_counts=True)
        for (u, v), k in zip(pairs, n):
            if k >= 30:
                ru, rv = find(u), find(v)
                if ru != rv:
                    parent[rv] = ru
    roots = np.array([find(i) for i in range(NB)])
    lab = np.where(major[b], roots[b], -1)
    tot = np.bincount(lab[lab >= 0], minlength=NB)
    keep = tot >= max(40, int(H * W * 0.0001))
    lab = np.where((lab >= 0) & keep[np.maximum(lab, 0)], lab, -1)
    ids = np.flatnonzero(keep)
    return lab, len(ids), {int(i): int(tot[i]) for i in ids}


def shapes(lab, grain=GRAIN):
    H, W = lab.shape
    small = {k: 0 for k in BANDS}
    specks = {k: 0 for k in BANDS}
    st = np.ones((3, 3), int)
    for i in np.unique(lab[lab >= 0]):
        cc, n = ndi.label(lab == i, structure=st)
        if n == 0:
            continue
        sizes = np.bincount(cc.ravel())[1:]
        idx = np.flatnonzero(sizes < grain * grain) + 1
        if len(idx) == 0:
            continue
        com = ndi.center_of_mass(lab == i, cc, idx)
        for j, (cy, cx) in zip(idx, com):
            s = sizes[j - 1]
            band = next(k for k, (a, b2) in BANDS.items() if cy / H < b2 or k == "near")
            if s >= 4:
                small[band] += 1
            else:
                specks[band] += 1
    return small, specks


def hairlines(lab):
    v = (lab[:, 1:-1] >= 0) & (lab[:, 1:-1] != lab[:, :-2]) & (lab[:, :-2] == lab[:, 2:]) & (lab[:, :-2] >= 0)
    h = (lab[1:-1, :] >= 0) & (lab[1:-1, :] != lab[:-2, :]) & (lab[:-2, :] == lab[2:, :]) & (lab[:-2, :] >= 0)

    def runs(m, axis, minlen):
        m = m if axis == 0 else m.T
        n = 0
        for col in m.T:
            d = np.diff(np.concatenate([[0], col.astype(np.int8), [0]]))
            st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
            n += int(((en - st) >= minlen).sum())
        return n
    return {"v": runs(v, 0, 6), "h": runs(h, 1, 12)}


def stripes(a, win=(160, 320), lag=(10, 90), shears=(0.0,)):
    """c3: repeated parallel strips (organ pipes, combed walls, palisade crags, radial stripes). In each land window
    (rows 22-92 %) the per-column count of vertical-edge pixels is autocorrelated; a comb of near-equal parallel
    strips gives a strong peak at its period AND at twice it. score = min(ac[L], ac[2L]) at the best L (0 = none,
    ~1 = ruled comb). Returns {"score", "period", "where": [x, y, w, h], "lean"} for the worst window. `shears`
    (px per row) also scans leaning strips; tried with +-0.3/0.6 on the set: it lifted every scene ~0.05-0.1
    (more false flags) and still missed Damavand's few wide radial ribs, so the default stays vertical."""
    H, W = a.shape[:2]
    ev = np.zeros(a.shape[:2], bool)
    ev[:, :-1] = np.abs(a[:, 1:] - a[:, :-1]).max(2) > EDGE_T
    best = (0.0, 0, [0, 0, 0, 0], 0.0)
    wh, ww = win
    yy = np.arange(wh)[:, None]
    xx = np.arange(ww)[None, :]
    for y0 in range(int(H * 0.22), int(H * 0.92) - wh + 1, wh // 2):
        for x0 in range(0, W - ww + 1, ww // 2):
          ew = ev[y0:y0 + wh, x0:x0 + ww]
          for k in shears:
            # profile along lines leaning k px per row (k = 0: vertical; else diagonal/radial ribs)
            idx = (xx + k * (yy - wh / 2)).astype(int)
            ok = (idx >= 0) & (idx < ww)
            p = (np.take_along_axis(ew, np.clip(idx, 0, ww - 1), 1) & ok).sum(0).astype(float)
            if p.sum() < ww * 2:          # too few edges to be a comb
                continue
            p = p - np.convolve(p, np.ones(61) / 61, mode="same")   # high-pass: broad slopes are not strips
            p = p[30:-30]
            den = (p * p).sum()
            if den <= 0:
                continue
            ac = np.array([(p[:-L] * p[L:]).sum() / den if L else 1.0 for L in range(0, 2 * lag[1] + 4)])
            for L in range(lag[0], lag[1]):
                if 2 * L + 3 >= len(p) - 20:
                    break
                if not (ac[L] >= ac[L - 3] and ac[L] >= ac[L + 3]):    # a real periodic peak, not short-lag smoothness
                    continue
                s = min(ac[L], ac[2 * L])
                if s > best[0]:
                    best = (s, L, [x0, y0, ww, wh], k)
    return {"score": round(float(best[0]), 3), "period": best[1], "where": best[2], "lean": best[3]}


def repeats(lab, a=None, amin=40, amax=4000):
    """c3: identical repeated shapes (stamped tussocks, chalets, animals). Components of each ink of `amin`..`amax`
    px that are not plain rectangles are reduced to a signature (bbox size in 2-px steps + 8x8 occupancy); groups
    of >= 3 equal signatures are stamps. Returns {'groups': n, 'items': total, 'worst': [x, y, count]}."""
    st = np.ones((3, 3), int)
    sig = {}
    for i in np.unique(lab[lab >= 0]):
        cc, n = ndi.label(lab == i, structure=st)
        if n == 0:
            continue
        sizes = np.bincount(cc.ravel())[1:]
        idx = np.flatnonzero((sizes >= amin) & (sizes <= amax)) + 1
        if len(idx) == 0:
            continue
        sl = ndi.find_objects(cc)
        for j in idx:
            s = sl[j - 1]
            m = cc[s] == j
            h, w = m.shape
            if m.mean() > 0.88 or h < 6 or w < 6:       # rectangles (windows, walls) and slivers are not stamps
                continue
            ys = (np.arange(6) * h / 6 + h / 12).astype(int)
            xs = (np.arange(6) * w / 6 + w / 12).astype(int)
            key = (int(i), h // 3, w // 3, m[np.ix_(ys, xs)].tobytes())
            sig.setdefault(key, []).append((s[1].start, s[0].start))
    groups = [v for v in sig.values() if len(v) >= 3]
    worst = max(groups, key=len) if groups else []
    return {"groups": len(groups), "items": int(sum(len(v) for v in groups)),
            "worst": [int(worst[0][0]), int(worst[0][1]), len(worst)] if worst else []}


def ink_list(a, lab):
    """Each ink's mean colour, pixel count and centre (x, y), largest first: find the minor inks to merge."""
    out = []
    for i in np.unique(lab[lab >= 0]):
        m = lab == i
        ys, xs = np.nonzero(m)
        c = a[m].mean(0)
        out.append({"hex": "#" + "".join(f"{int(v):02x}" for v in c), "px": int(m.sum()),
                    "at": [int(np.median(xs)), int(np.median(ys))]})
    return sorted(out, key=lambda d: -d["px"])


def night_values(a):
    """Night land values (STYLE.md 13): L* of the land (rows below 30 %), `steps` = value clusters holding >= 3 %
    of the land (>= 3 required), `spread` = p90 - p10, far_L (rows 30-50 %) vs near_L (rows 72-100 %)."""
    H = a.shape[0]
    rgb = a.astype(np.float64) / 255
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    Y = lin @ np.array([0.2126, 0.7152, 0.0722])
    L = np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)
    land = L[int(H * 0.30):]
    hist = np.bincount(np.clip(land.astype(int) // 2, 0, 50).ravel(), minlength=51).astype(float)
    hist /= hist.sum()
    sm = np.convolve(hist, [0.25, 0.5, 0.25], mode="same")
    steps = 0
    for i in range(51):
        lo, hi = max(0, i - 2), min(51, i + 3)
        if sm[i] == sm[lo:hi].max() and sm[lo:hi].sum() >= 0.03 and sm[i] > 0:
            steps += 1
    p10, p90 = np.percentile(land, [10, 90])
    return {"steps": int(steps), "spread": round(float(p90 - p10), 1),
            "far_L": round(float(np.median(L[int(H * 0.30):int(H * 0.50)])), 1),
            "near_L": round(float(np.median(L[int(H * 0.72):])), 1),
            "black_share": round(float((land < 12).mean()), 3)}


def check(path):
    a = load(path)
    H, W = a.shape[:2]
    night = "-h21" in path or "-h00" in path or "-h03" in path
    big = Image.open(path).width > 1280   # @2x/wallpaper: measured halved; limits x1.15 for halving residue
    e = edges(a)
    lab, inks, _ = ink_map(a, 32 if night else 16)
    small, specks = shapes(lab)
    t = e[: int(H * 0.35), : int(W * 0.40)].mean()
    f = e[int(H * 0.88):, int(W * 0.15): int(W * 0.85)].mean()
    bands = {k: round(float(e[int(H * a0): int(H * a1)].mean()), 4) for k, (a0, a1) in BANDS.items()}
    r = {"file": path, "tod": "night" if night else "day", "inks": inks, "small_shapes": sum(small.values()),
         "small_by_band": small, "specks": sum(specks.values()), "specks_by_band": specks, "hairlines": hairlines(lab),
         "title_edge": round(float(t), 4), "foot_edge": round(float(f), 4), "edge": round(float(e.mean()), 4),
         "edge_by_band": bands, "ink_list": ink_list(a, lab), "stripes": stripes(a), "repeats": repeats(lab)}
    if night:
        r["night_values"] = night_values(a)
    r["flags"] = flags(r, night, big)
    return r


# limits (STYLE.md sections 2, 3, 6, 13); measured on last evening's 19 noon/night images
LIMITS = {"day": {"inks": (15, 26), "small_shapes": 125, "specks": 800, "title_edge": 0.010, "foot_edge": 0.06},
          "night": {"inks": (6, 20), "small_shapes": 125, "specks": 800, "title_edge": 0.015, "foot_edge": 0.06}}


def flags(r, night, big=False):
    L = dict(LIMITS["night" if night else "day"])
    if big:
        L["small_shapes"] = int(L["small_shapes"] * 1.15)
        L["specks"] = int(L["specks"] * 1.15)
    out = []
    if not L["inks"][0] <= r["inks"] <= L["inks"][1]:
        out.append(f"inks {r['inks']} outside {L['inks']}")
    if r["small_shapes"] > L["small_shapes"]:
        out.append(f"small shapes {r['small_shapes']} > {L['small_shapes']}")
    if r["specks"] > L["specks"]:
        out.append(f"specks {r['specks']} > {L['specks']}")
    if r["hairlines"]["v"] + r["hairlines"]["h"] > 3:
        out.append(f"hairlines {r['hairlines']}")
    if r["title_edge"] > L["title_edge"]:
        out.append(f"title area busy {r['title_edge']:.4f} > {L['title_edge']}")
    if r["foot_edge"] > L["foot_edge"]:
        out.append(f"foot busy {r['foot_edge']:.4f} > {L['foot_edge']}")
    nv = r.get("night_values")
    if r.get("stripes", {}).get("score", 0) > 0.35:
        out.append(f"parallel strips {r['stripes']['score']} (period {r['stripes']['period']} px at {r['stripes']['where']})")
    rp = r.get("repeats", {}).get("worst") or []
    if len(rp) == 3 and rp[2] >= 5:
        out.append(f"stamped shape x{rp[2]} near ({rp[0]}, {rp[1]})")
    if nv:
        if nv["steps"] < 3:
            out.append(f"night land value steps {nv['steps']} < 3")
        if nv["black_share"] > 0.5:
            out.append(f"night land black share {nv['black_share']}")
    return out


def lint_source(py):
    """Source lint (STYLE.md 2/3): radial-gradient glows (`.rgrad(`) are soft glows, banned in scenery; use
    `galib.glow` (stepped crisp rings). Returns [(line number, text)]."""
    out = []
    with open(py) as f:
        for i, line in enumerate(f, 1):
            if ".rgrad(" in line and "def rgrad" not in line and not line.lstrip().startswith("#"):
                out.append((i, line.strip()[:110]))
    return out


def main(argv):
    out, quiet, files = None, False, []
    it = iter(argv)
    for x in it:
        if x == "--json":
            out = next(it)
        elif x == "--quiet":
            quiet = True
        elif x.endswith(".py"):
            hits = lint_source(x)
            print(f"{x}: {len(hits)} soft radial glow(s) (STYLE.md 3: use galib.glow)")
            for i, t in hits:
                print(f"  {i}: {t}")
        else:
            files.append(x)
    res = []
    for p in files:
        r = check(p)
        res.append(r)
        if not quiet:
            nv = r.get("night_values")
            nvs = f" night steps {nv['steps']} spread {nv['spread']} far {nv['far_L']} near {nv['near_L']}" if nv else ""
            print(f"{p.split('/')[-1]:34s} inks {r['inks']:3d} small {r['small_shapes']:4d} specks {r['specks']:4d} "
                  f"hair v{r['hairlines']['v']:3d} h{r['hairlines']['h']:3d} title {r['title_edge']:.4f} "
                  f"foot {r['foot_edge']:.4f} edge {r['edge']:.4f}{nvs} {'; '.join(r['flags'])}")
    if out:
        with open(out, "w") as f:
            json.dump(res, f, indent=1)
    return res


if __name__ == "__main__":
    main(sys.argv[1:])
