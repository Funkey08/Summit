"""Where a path sprite is visible at its path ends: bbox of uncovered sprite pixels, against the cover layer.

usage: seam_dbg.py LOOKDIR PHASE SPRITE COVERLAYER[,COVER2]
"""
import json
import os
import sys

import numpy as np
from PIL import Image

d, phase, name, covers = sys.argv[1:5]
doc = json.load(open(os.path.join(d, "layers.json")))
ph = doc["phases"][phase]
sp = [s for s in ph["sprites"] if s["name"] == name][0]
img = np.asarray(Image.open(os.path.join(d, sp["frames"][0])).convert("RGBA"))
cov = None
for c in covers.split(","):
    L = [l for l in ph["layers"] if l["name"] == c][0]
    a = np.asarray(Image.open(os.path.join(d, L["file"])).convert("RGBA"))[..., 3] > 128
    full = np.zeros((1640, 2560), bool)
    x, y = int(L.get("x", 0)), int(L.get("y", 0))
    full[y:y + a.shape[0], x:x + a.shape[1]] = a
    cov = full if cov is None else (cov | full)
pts = sp["motion"]["points"]
for u, lab in ((0.0, "start"), (0.9999, "end")):
    px = pts[0][0] + (pts[-1][0] - pts[0][0]) * u
    py = pts[0][1] + (pts[-1][1] - pts[0][1]) * u
    ys, xs = np.nonzero(img[..., 3] > 8)
    X = np.round(xs + px - img.shape[1] / 2.0).astype(int)
    Y = np.round(ys + py - img.shape[0] / 2.0).astype(int)
    on = (X >= 0) & (X < 2560) & (Y >= 0) & (Y < 1640)
    vis = on.copy()
    vis[on] = ~cov[Y[on], X[on]]
    if vis.sum():
        print(lab, int(vis.sum()), "canvas bbox", X[vis].min(), Y[vis].min(), X[vis].max(), Y[vis].max(),
              "sprite-local bbox", xs[vis].min(), ys[vis].min(), xs[vis].max(), ys[vis].max(), "size", img.shape[1], img.shape[0])
    else:
        print(lab, 0)
