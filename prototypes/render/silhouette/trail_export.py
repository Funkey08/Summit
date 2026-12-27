"""Export the app route + its visibility mask for the silhouette renders (summit-trail/1).

    SIL_OUT=<night>/renders/f-silhouette SIL_MEDIA=<night>/media \
    nice uv run --with numpy --with pillow --with scipy python trail_export.py fuji ...

Per peak writes <OUT>/<peak>-trail.json ({"format": "summit-trail/1", "points": [[x, y, t], ...]} in 1280x820
app px), <OUT>/<peak>-trail-mask.png (white = the peak's own visible faces) and a check image
<MEDIA>/f-silhouette-trail-<peak>.png (accent route over the noon render through the mask).
The route uses the same camera as the bands: the data's trail frame points (app projection), moved into the
bands' projection when bands.py overrode it (Kilimanjaro, Table Mountain), squashed like the near layer it lies
on, then through the app crop (crop_for: app_frac, zoom, y_shift). The mask is a key render: the noon scene with
the peak layer painted magenta, so every nearer ridge, shoulder, cloud, motif and foreground paints over it.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

import silhouette as S
import scene
import render

OUT = os.environ["SIL_OUT"]
MEDIA = os.environ["SIL_MEDIA"]
W, H = 1280, 820
ACCENT = (255, 107, 61)


def wrap180(a):
    return (np.asarray(a) + 180.0) % 360.0 - 180.0


def project(pid, cfg, d0, bd):
    pts = np.array([[p[0], p[1], p[3], p[4]] for p in d0["trail"]["points"]], np.float64)
    x, y, vis, t = pts.T
    pj0 = d0["projection"]
    pj1 = {**pj0, **bd["projection"]}
    ppx0 = S.FW / pj0["fov"]
    ppx1 = S.FW / pj1["fov"]
    az = pj0["azimuth"] + (x - S.FW / 2) / ppx0
    ang = (pj0["horizonY"] - y) / pj0["pxPerDegY"]
    x = S.FW / 2 + wrap180(az - pj1["azimuth"]) * ppx1
    y = pj1["horizonY"] - ang * pj1["pxPerDegY"]
    # squash: a visible point under a squashed near ridge lies on that layer and moves with it
    layers = bd["layers"]
    pk = bd["peakLayer"]
    fine = [S.ridge_fine(L["ridge"]) for L in layers]
    for j in range(len(x)):
        if vis[j] < 0.5:
            continue
        for i in range(len(layers) - 1, pk, -1):
            lx, ly = fine[i]
            if y[j] > np.interp(x[j], lx, ly) + 6.0:      # clearly on that layer's face, not grazing its crest
                sq = cfg.get("squash", {}).get(i)
                if sq:
                    k, base = sq
                    if y[j] < base:
                        y[j] = base - (base - y[j]) * k
                break
    return x, y, t


def main(pid):
    cfg = dict(render.PEAKS[pid])
    import culture_specs as CS
    cfg["culture"] = getattr(CS, pid.replace("-", "_"), None)
    cfg["pal"] = cfg.get("pal") or {}
    d = S.load(pid)
    bd = scene.load_bands(pid)[0]
    d_frame = d
    if bd.get("proj_override"):
        d_frame = {**d, "summit": bd["summit"], "projection": {**d["projection"], **bd["projection"]}}
    zoom, ysh = cfg.get("zoom", 1.0), cfg.get("y_shift", 0.0)
    x0, y0, s = S.crop_for(d_frame, W, H, cfg.get("app_frac", 0.6), zoom, ysh)
    fx, fy, t = project(pid, cfg, d, bd)
    ix, iy = (fx - x0) * s, (fy - y0) * s
    pts = [[round(float(a), 1), round(float(b), 1), round(float(c), 4)] for a, b, c in zip(ix, iy, t)]
    with open(os.path.join(OUT, f"{pid}-trail.json"), "w") as f:
        json.dump({"format": "summit-trail/1", "points": pts}, f)
    # key render -> mask
    kc = dict(cfg, key_peak=True)
    cv = S.Canvas(W, H, x0, y0, s, 2)
    scene.scene(pid, d_frame, "noon", kc)(cv)
    a = cv.img.reshape(H, 2, W, 2, 3).mean(axis=(1, 3))
    del cv
    dist = np.abs(a - np.array([255.0, 0.0, 255.0])).max(axis=2)
    mask = (dist < 110).astype(np.uint8) * 255
    Image.fromarray(mask, "L").save(os.path.join(OUT, f"{pid}-trail-mask.png"))
    # check image: route over noon through the mask, plus where it would run in sky
    noon = Image.open(os.path.join(OUT, f"{pid}-h12.00-app.png")).convert("RGB")
    line = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(line)
    xy = list(zip(ix.tolist(), iy.tolist()))
    dr.line(xy, fill=255, width=4)
    lm = np.asarray(line) > 0
    shown = lm & (mask > 0)
    out = np.asarray(noon).copy()
    out[shown] = ACCENT
    ghost = lm & ~(mask > 0)
    out[ghost] = (out[ghost] * 0.75 + np.array([255, 255, 255]) * 0.25).astype(np.uint8)   # faint: hidden part
    Image.fromarray(out).save(os.path.join(MEDIA, f"f-silhouette-trail-{pid}.png"))
    inside = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
    ii = np.clip(iy.astype(int), 0, H - 1)
    jj = np.clip(ix.astype(int), 0, W - 1)
    on_mask = inside & (mask[ii, jj] > 0)
    # sky test: route pixels shown through the mask on sky-like (key not drawn) are impossible by construction;
    # report how many points lie above the drawn skyline of every layer instead
    sky = 0
    fine = [S.ridge_fine(L["ridge"]) for L in bd["layers"]]
    for j in range(len(fx)):
        top = min(float(np.interp(fx[j], lx, ly)) for lx, ly in fine)
        sky += fy[j] < top - 2.0
    st = dict(peak=pid, points=len(pts), in_frame=int(inside.sum()), on_mask=int(on_mask.sum()),
              above_skyline=int(sky), shown_px=int(shown.sum()), mask_white=round(float((mask > 0).mean()), 3),
              summit_px=[round(float(ix[-1]), 1), round(float(iy[-1]), 1)],
              start_px=[round(float(ix[0]), 1), round(float(iy[0]), 1)])
    print(json.dumps(st))
    with open(os.path.join(OUT, f"{pid}-trail-stats.json"), "w") as f:
        json.dump(st, f)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
