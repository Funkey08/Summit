"""Set balance for the terrain posters (STYLE.md sec. 4.3 / 15) + contact sheets.

For every finished mountain in the renders folder (a peak with both -h12.00-app.png and -h21.00-app.png): per depth
band (thirds of the land rows below the skyline median, check.py's bands) edge density and small-shape counts,
ink count and motif count, each compared with the set's MEDIAN; values beyond +-35 % are flagged as outliers.
Motifs = motion items in <peak>-h12.00-motion.json when the scene has one, else painted objects found in the
image: compact components (60-6000 px at 1280) of rare inks (< 0.2 % of the land each) in the lower 60 % of
the frame (houses, boats, animals, trees drawn as objects). Writes JSON and, with --sheets, contact sheets of
noon and night (8 per row) with the peak name under each thumbnail.

Usage (in prototypes/render/terrain):
  uv run --with pillow --with numpy --with scipy python balance.py RENDERS_DIR OUT.json [--sheets MEDIA_DIR]
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402

TOL = 0.35


def motifs_in(path):
    from scipy import ndimage as ndi
    a = np.asarray(Image.open(path).convert("RGB"))
    H, W, _ = a.shape
    sk = check.skyline(a)
    land = np.arange(H)[:, None] >= sk[None, :]
    key, keep, _ = check.inks_of(a, land)
    rare = land & ~np.isin(key, keep)
    rare[: int(0.4 * H)] = False
    comp, n = ndi.label(rare)
    if not n:
        return 0
    sz = np.bincount(comp.ravel())[1:]
    sl = ndi.find_objects(comp)
    cnt = 0
    for i, s in enumerate(sl):
        if 60 <= sz[i] <= 6000:
            h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
            if sz[i] / max(1, h * w) > 0.25 and max(h, w) < 160:
                cnt += 1
    return cnt


def peaks_in(d):
    noons = sorted(glob.glob(os.path.join(d, "*-h12.00-app.png")))
    out = []
    for p in noons:
        pid = os.path.basename(p)[: -len("-h12.00-app.png")]
        n = os.path.join(d, f"{pid}-h21.00-app.png")
        if os.path.exists(n):
            out.append((pid, p, n))
    return out


def measure(pid, noon, night, d):
    rn = check.check(noon)
    rt = check.check(night)
    m = dict(peak=pid, ink_noon=rn["ink_count"], ink_night=rt["ink_count"], specks_noon=rn["specks"])
    for band in ("far", "middle", "near"):
        b = rn["bands"].get(band) or {}
        m[f"edge_{band}"] = b.get("edge")
        m[f"small_{band}"] = b.get("specks")
    mj = os.path.join(d, f"{pid}-h12.00-motion.json")
    if os.path.exists(mj):
        with open(mj) as f:
            m["motion_items"] = len(json.load(f).get("items", []))
    m["motifs"] = motifs_in(noon)
    m["check_fail_noon"] = rn["fail"]
    m["check_fail_night"] = rt["fail"]
    m["grain_noon"] = rn.get("grain")
    m["warn_noon"] = rn.get("warn", [])
    m["noon_mtime"] = os.path.getmtime(noon)
    return m


KEYS = ["ink_noon", "ink_night", "specks_noon", "edge_far", "edge_middle", "edge_near", "small_far", "small_middle",
        "small_near", "motifs"]


def sheet(items, out, label_h=18, tw=320, th=205, per_row=8):
    rows = (len(items) + per_row - 1) // per_row
    S = Image.new("RGB", (per_row * tw, rows * (th + label_h)), (24, 24, 28))
    dr = ImageDraw.Draw(S)
    for i, (pid, p) in enumerate(items):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (i % per_row) * tw, (i // per_row) * (th + label_h)
        S.paste(im, (x, y))
        dr.text((x + 4, y + th + 3), pid, fill=(230, 230, 230))
    S.save(out)
    return out


def main():
    d, jout = sys.argv[1], sys.argv[2]
    media = sys.argv[sys.argv.index("--sheets") + 1] if "--sheets" in sys.argv else None
    peaks = peaks_in(d)
    rows, skipped = [], []
    for pid, n, t in peaks:
        try:                       # a builder may be writing a render right now: skip it, never die
            rows.append(measure(pid, n, t, d))
        except Exception as ex:
            skipped.append(f"{pid}: {type(ex).__name__}")
            print("skip", pid, ex)
    peaks = [p for p in peaks if p[0] in {r["peak"] for r in rows}]
    med = {}
    for k in KEYS:
        v = [r[k] for r in rows if r.get(k) is not None]
        med[k] = float(np.median(v)) if v else None
    for r in rows:
        r["outliers"] = []
        for k in KEYS:
            if r.get(k) is None or not med[k]:
                continue
            dev = (r[k] - med[k]) / med[k]
            r[f"{k}_dev"] = round(dev, 3)
            if abs(dev) > TOL:
                r["outliers"].append(f"{k} {r[k]} vs median {med[k]:.3g} ({dev:+.0%})")
    res = dict(format="terrain-balance/1", renders=d, tolerance=TOL, median=med, peaks=rows,
               n_peaks=len(rows), skipped=skipped, n_outlier_flags=sum(len(r["outliers"]) for r in rows))
    with open(jout, "w") as f:
        json.dump(res, f, indent=1)
    for r in rows:
        print(f"{r['peak']:18s} inks {r['ink_noon']:2d}/{r['ink_night']:2d} edge f/m/n "
              f"{r['edge_far']}/{r['edge_middle']}/{r['edge_near']} motifs {r['motifs']:3d}  "
              f"outliers {len(r['outliers'])}: {'; '.join(r['outliers'])}")
    print("median", {k: (round(v, 4) if v else v) for k, v in med.items()})
    if media:
        os.makedirs(media, exist_ok=True)
        print(sheet([(pid, n) for pid, n, _ in peaks], os.path.join(media, "terrain-sheet-noon.png")))
        print(sheet([(pid, t) for pid, _, t in peaks], os.path.join(media, "terrain-sheet-night.png")))


if __name__ == "__main__":
    main()
