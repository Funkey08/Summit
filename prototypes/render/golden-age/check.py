"""Golden-age image checker (STYLE.md section 13): grain, inks, specks, hairlines, title/foot calm.

    nice uv run --with numpy --with pillow --with scipy python check.py <png...> [--json out.json] [--quiet]

Every number is measured on the 1280x820 frame; an @2x image (2560 wide) is measured after a Lanczos halving so
both sizes give comparable numbers (STYLE.md sets the @2x grain as twice the 1280 grain).

ink:      colours of FLAT pixels (>= 4 of 8 neighbours in the same 16-level bin) binned at 16 levels per channel;
          bins that grade into each other across many neighbouring pixel pairs (a sky or water gradient) are merged
          into one ink. `inks` = merged groups holding >= 0.01 % of the frame. Anti-alias blends are not inks.
shapes:   8-connected components of each ink. `small` = components of 4..(grain^2 - 1) px (grain = 5 px at 1280),
          `specks` = 1..3 px components lying inside another ink (a stray fleck), per depth band.
hairlines: strict 1-px runs (pixel's ink differs from both side neighbours, which share one ink): vertical runs
          >= 6 px and horizontal runs >= 12 px.
calm:     edge density (share of pixels whose max channel step to the right/down neighbour > 24) in the title box
          (upper-left 40 % x 35 %) and the foot (bottom 12 %, middle 70 % of the width); plus per row band.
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


def ink_map(a):
    """Returns (label map of inks, -1 = blend/rare; number of inks; per-ink pixel counts)."""
    q = (a >> 4).astype(np.int32)
    b = q[..., 0] * 256 + q[..., 1] * 16 + q[..., 2]
    H, W = b.shape
    pad = np.pad(b, 1, mode="edge")
    same = np.zeros_like(b)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                same += pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] == b
    flat = same >= 4
    cnt = np.bincount(b[flat], minlength=4096)
    major = cnt >= max(40, int(H * W * 0.0001))
    # union bins that grade into each other (neighbouring pixels one step apart, many times)
    parent = np.arange(4096)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for s0, s1 in ((b[:, :-1], b[:, 1:]), (b[:-1, :], b[1:, :])):
        m = (s0 != s1) & major[s0] & major[s1]
        x0, x1 = s0[m], s1[m]
        d = np.maximum.reduce([np.abs(x0 // 256 - x1 // 256), np.abs(x0 // 16 % 16 - x1 // 16 % 16),
                               np.abs(x0 % 16 - x1 % 16)])
        x0, x1 = x0[d <= 1], x1[d <= 1]
        if len(x0) == 0:
            continue
        pairs, n = np.unique(np.stack([np.minimum(x0, x1), np.maximum(x0, x1)], 1), axis=0, return_counts=True)
        for (u, v), k in zip(pairs, n):
            if k >= 30:
                ru, rv = find(u), find(v)
                if ru != rv:
                    parent[rv] = ru
    roots = np.array([find(i) for i in range(4096)])
    lab = np.where(major[b], roots[b], -1)
    tot = np.bincount(lab[lab >= 0], minlength=4096)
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


def check(path):
    a = load(path)
    H, W = a.shape[:2]
    e = edges(a)
    lab, inks, _ = ink_map(a)
    small, specks = shapes(lab)
    t = e[: int(H * 0.35), : int(W * 0.40)].mean()
    f = e[int(H * 0.88):, int(W * 0.15): int(W * 0.85)].mean()
    bands = {k: round(float(e[int(H * a0): int(H * a1)].mean()), 4) for k, (a0, a1) in BANDS.items()}
    return {"file": path, "inks": inks, "small_shapes": sum(small.values()), "small_by_band": small,
            "specks": sum(specks.values()), "specks_by_band": specks, "hairlines": hairlines(lab),
            "title_edge": round(float(t), 4), "foot_edge": round(float(f), 4), "edge": round(float(e.mean()), 4),
            "edge_by_band": bands,
            "flags": flags(inks, small, specks, t, f)}


# limits (STYLE.md section 13); measured on last evening's 19 noon/night images
LIMITS = {"inks": (18, 48), "small_shapes": 900, "specks": 1200, "title_edge": 0.010, "foot_edge": 0.10}


def flags(inks, small, specks, t, f):
    out = []
    if not LIMITS["inks"][0] <= inks <= LIMITS["inks"][1]:
        out.append(f"inks {inks} outside {LIMITS['inks']}")
    if sum(small.values()) > LIMITS["small_shapes"]:
        out.append(f"small shapes {sum(small.values())} > {LIMITS['small_shapes']}")
    if sum(specks.values()) > LIMITS["specks"]:
        out.append(f"specks {sum(specks.values())} > {LIMITS['specks']}")
    if t > LIMITS["title_edge"]:
        out.append(f"title area busy {t:.4f} > {LIMITS['title_edge']}")
    if f > LIMITS["foot_edge"]:
        out.append(f"foot busy {f:.4f} > {LIMITS['foot_edge']}")
    return out


def main(argv):
    out, quiet, files = None, False, []
    it = iter(argv)
    for x in it:
        if x == "--json":
            out = next(it)
        elif x == "--quiet":
            quiet = True
        else:
            files.append(x)
    res = []
    for p in files:
        r = check(p)
        res.append(r)
        if not quiet:
            print(f"{p.split('/')[-1]:34s} inks {r['inks']:3d} small {r['small_shapes']:4d} specks {r['specks']:4d} "
                  f"hair v{r['hairlines']['v']:3d} h{r['hairlines']['h']:3d} title {r['title_edge']:.4f} "
                  f"foot {r['foot_edge']:.4f} edge {r['edge']:.4f} {'; '.join(r['flags'])}")
    if out:
        with open(out, "w") as f:
            json.dump(res, f, indent=1)
    return res


if __name__ == "__main__":
    main(sys.argv[1:])
