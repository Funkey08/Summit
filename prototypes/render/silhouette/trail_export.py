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


# app-px polygons where the route runs over ground that reads as nearer land / haze, not the hero's own faces
MASK_HIDE = {
    # the Khumbu approach under Nuptse: valley haze and the hazed spurs (lead fault, cycle 20)
    "everest": [[(600, 820), (600, 455), (870, 455), (960, 545), (960, 820)]],
    # the walk-in across the hazed lower slab below the Dablam wall (reads as a nearer foothill); the SW ridge
    # crest above stays shown
    "ama-dablam": [[(560, 820), (560, 520), (900, 422), (1160, 438), (1280, 454), (1280, 820)]],
    # the cables route climbs the hidden east side (the data marks the face stretch hidden): the sheer NW face and
    # the lit flank are hidden, only the arrival on the summit crown shows
    "half-dome": [[(540, 302), (960, 302), (990, 640), (540, 640)]],
    # Paradise and the Skyline Trail lie on the pressed-down lower slope that reads as hazy foothills (and the
    # squash bends that stretch into a vertical jump): show the route from the snow line up
    "rainier": [[(600, 560), (600, 405), (980, 405), (1000, 393), (1180, 393), (1180, 560)]],
    # c22: Reflection Pond mirrors the key colour; the water is never the peak's own face
    "denali": [[(0, 676), (1280, 676), (1280, 820), (0, 820)]],
}
MIN_RUN = 60.0   # px: a shown stretch shorter than this, apart from the summit run, reads as a stray stroke


def clean_mask(pid, mask, ix, iy):
    m = Image.fromarray(mask, "L")
    dr = ImageDraw.Draw(m)
    for poly in MASK_HIDE.get(pid, []):
        dr.polygon(poly, fill=0)
    a = np.asarray(m)
    inside = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
    ii = np.clip(iy.astype(int), 0, H - 1)
    jj = np.clip(ix.astype(int), 0, W - 1)
    on = inside & (a[ii, jj] > 0)
    runs, cur = [], []
    for j in range(len(ix)):
        if on[j]:
            cur.append(j)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    for r in runs[:-1]:      # the last run reaches the summit
        ln = float(np.hypot(np.diff(ix[r]), np.diff(iy[r])).sum()) if len(r) > 1 else 0.0
        near_top = np.hypot(ix[r] - ix[-1], iy[r] - iy[-1]).min() < 120.0   # summit ridge grazing the skyline
        if ln < MIN_RUN and not near_top:
            seg = [(float(ix[k]), float(iy[k])) for k in r]
            if r[0] > 0:
                seg.insert(0, ((ix[r[0]] + ix[r[0] - 1]) / 2.0, (iy[r[0]] + iy[r[0] - 1]) / 2.0))
            if r[-1] + 1 < len(ix):
                seg.append(((ix[r[-1]] + ix[r[-1] + 1]) / 2.0, (iy[r[-1]] + iy[r[-1] + 1]) / 2.0))
            seg = [(float(x), float(y)) for x, y in seg]
            dr.line(seg, fill=0, width=18)
            for x, y in seg:
                dr.ellipse((x - 9, y - 9, x + 9, y + 9), fill=0)
            print(f"{pid}: hid a {ln:.0f} px stray run at {seg[1] if len(seg) > 1 else seg[0]}")
    return np.asarray(m).copy()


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
    mask = clean_mask(pid, mask, ix, iy)
    Image.fromarray(mask, "L").save(os.path.join(OUT, f"{pid}-trail-mask.png"))
    # check images: route through the mask over the noon AND the night render (faint white = hidden part)
    line = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(line)
    xy = list(zip(ix.tolist(), iy.tolist()))
    dr.line(xy, fill=255, width=4)
    lm = np.asarray(line) > 0
    shown = lm & (mask > 0)
    ghost = lm & ~(mask > 0)
    for hh, suf in (("12.00", ""), ("21.00", "-night")):
        src = os.path.join(OUT, f"{pid}-h{hh}-app.png")
        if not os.path.exists(src):
            continue
        out = np.asarray(Image.open(src).convert("RGB")).copy()
        out[shown] = ACCENT
        out[ghost] = (out[ghost] * 0.75 + np.array([255, 255, 255]) * 0.25).astype(np.uint8)
        Image.fromarray(out).save(os.path.join(MEDIA, f"f-silhouette-trail-{pid}{suf}.png"))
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
