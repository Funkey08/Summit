"""Golden-age set balance (STYLE.md 6-7): measure every finished mountain in a renders dir, compare each with the
set median, flag outliers beyond +-35 %, and write contact sheets of all mountains (noon and night, 8 per row).

    nice uv run --with numpy --with pillow --with scipy python balance.py [renders_dir] [--out json] [--media dir]

Defaults: renders_dir = $GA_OUT or the night's renders/golden-age; json = $NIGHT/tracks/G/balance-auto.json;
sheets = $NIGHT/media/golden-age-sheet-noon.png / -night.png.
A mountain is finished when both <peak>-h12.00-app.png and <peak>-h21.00-app.png exist.
Per image: edge density per depth band (sky 0-30 %, far 30-50 %, mid 50-72 %, near 72-100 % of the rows), small
shapes (4-24 px) per band, ink count, and a motif proxy (connected one-ink shapes of 25-1500 px below 50 % of the
rows: houses, trees, animals, stones, boats at poster size).
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(__file__))
import check  # noqa: E402

NIGHT = "/Users/fmava/overnight-runs/summit/nights/2026-12-28"
TOL = 0.35
METRICS = ["edge", "edge_sky", "edge_far", "edge_mid", "edge_near", "small", "small_far", "small_mid", "small_near",
           "inks", "motifs"]


def motifs(lab):
    H = lab.shape[0]
    sub = lab[int(H * 0.5):]
    n = 0
    for i in np.unique(sub[sub >= 0]):
        cc, k = ndi.label(sub == i, structure=np.ones((3, 3), int))
        if k:
            sz = np.bincount(cc.ravel())[1:]
            n += int(((sz >= 25) & (sz <= 1500)).sum())
    return n


def measure(path):
    r = check.check(path)
    a = check.load(path)
    lab, _, _ = check.ink_map(a, 32 if r["tod"] == "night" else 16)   # same bins as check.py
    m = {"edge": r["edge"], "inks": r["inks"], "small": r["small_shapes"], "motifs": motifs(lab),
         "title_edge": r["title_edge"], "foot_edge": r["foot_edge"], "specks": r["specks"], "check_flags": r["flags"]}
    for k, v in r["edge_by_band"].items():
        m["edge_" + k] = v
    for k, v in r["small_by_band"].items():
        m["small_" + k] = v
    if "night_values" in r:
        m["night_values"] = r["night_values"]
    return m


def sheet(paths, names, out, per_row=8, tw=320, th=205):
    rows = (len(paths) + per_row - 1) // per_row
    im = Image.new("RGB", (per_row * (tw + 6) + 6, rows * (th + 22) + 6), "#202024")
    d = ImageDraw.Draw(im)
    for k, (p, n) in enumerate(zip(paths, names)):
        x, y = 6 + (k % per_row) * (tw + 6), 6 + (k // per_row) * (th + 22)
        im.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y))
        d.text((x + 2, y + th + 4), n, fill="#e8e4d8")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, optimize=True)
    return out


def main(argv):
    rdir = os.environ.get("GA_OUT", f"{NIGHT}/renders/golden-age")
    out = f"{NIGHT}/tracks/G/balance-auto.json"
    media = f"{NIGHT}/media"
    it = iter(argv)
    for x in it:
        if x == "--out":
            out = next(it)
        elif x == "--media":
            media = next(it)
        else:
            rdir = x
    peaks = sorted(os.path.basename(p)[:-len("-h12.00-app.png")] for p in glob.glob(f"{rdir}/*-h12.00-app.png"))
    peaks = [p for p in peaks if os.path.exists(f"{rdir}/{p}-h21.00-app.png")]
    res = {"renders": rdir, "tolerance": TOL, "peaks": {}, "median": {}, "outliers": []}
    for p in peaks:
        res["peaks"][p] = {"noon": measure(f"{rdir}/{p}-h12.00-app.png"), "night": measure(f"{rdir}/{p}-h21.00-app.png")}
        print(p, {k: res["peaks"][p]["noon"][k] for k in ("edge", "small", "inks", "motifs")}, flush=True)
    for tod in ("noon", "night"):
        med = {k: float(np.median([res["peaks"][p][tod][k] for p in peaks])) for k in METRICS}
        res["median"][tod] = med
        for p in peaks:
            m = res["peaks"][p][tod]
            dev = {}
            for k in METRICS:
                if med[k] <= 0:
                    continue
                d = (m[k] - med[k]) / med[k]
                if abs(d) > TOL:
                    dev[k] = round(d, 2)
            m["deviation"] = dev
            if dev:
                res["outliers"].append({"peak": p, "tod": tod, "deviation": dev,
                                        "values": {k: m[k] for k in dev}})
    # one-line summary per peak: busier or sparser than the set overall (edge + small + motifs at noon)
    res["summary"] = {}
    for p in peaks:
        m, med = res["peaks"][p]["noon"], res["median"]["noon"]
        score = np.mean([(m[k] - med[k]) / med[k] for k in ("edge", "small", "motifs") if med[k] > 0])
        res["summary"][p] = {"detail_vs_median": round(float(score), 2),
                             "verdict": "busy" if score > TOL else "sparse" if score < -TOL else "in range"}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(res, f, indent=1)
    sheet([f"{rdir}/{p}-h12.00-app.png" for p in peaks], peaks, f"{media}/golden-age-sheet-noon.png")
    sheet([f"{rdir}/{p}-h21.00-app.png" for p in peaks], peaks, f"{media}/golden-age-sheet-night.png")
    print("median noon", {k: round(v, 4) for k, v in res["median"]["noon"].items()})
    for p, sm in res["summary"].items():
        print(f"{p:16s} {sm['detail_vs_median']:+.2f} {sm['verdict']}")
    print(f"{len(res['outliers'])} outlier entries -> {out}")
    return res


if __name__ == "__main__":
    main(sys.argv[1:])
