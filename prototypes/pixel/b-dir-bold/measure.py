"""Measures for the record: palette use, outline share, off-palette and half pixels, loop seam.

Run: uv run --with pillow --with numpy python measure.py RENDERDIR [FRAMESDIR]
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene  # noqa: E402

rd = sys.argv[1]
res = {"native": [scene.W, scene.H], "scale": scene.S, "palette_entries": len(scene.NOON)}
for name, key in (("fuji-h12.00-app.png", "noon"), ("fuji-h21.00-app.png", "night")):
    im = np.array(Image.open(os.path.join(rd, name)).convert("RGB")).astype(int)
    res[key + "_size"] = [im.shape[1], im.shape[0]]
    pal = np.array(scene.PAL[key])
    flat = im.reshape(-1, 3)
    inpal = (flat[:, None, :] == pal[None, :, :]).all(-1).any(-1)
    res[key + "_off_palette_px"] = int((~inpal).sum())
    blocks = im.reshape(scene.H, scene.S, scene.W, scene.S, 3)
    nonuni = (blocks != blocks[:, :1, :, :1, :]).any(axis=(1, 3, 4))
    res[key + "_half_pixels"] = int(nonuni.sum())
    res[key + "_colours"] = int(len(np.unique(flat, axis=0)))

for key, night in (("noon", False), ("night", True)):
    fr = scene.compose(0.0, night)
    ol = scene.OUTLINE["mask"]
    res[key + "_outline_px"] = int(ol.sum())
    res[key + "_outline_share_pct"] = round(100.0 * ol.sum() / ol.size, 2)
    res[key + "_ink_px_share_pct"] = round(100.0 * (fr == 0).sum() / fr.size, 2)
    res[key + "_seam_diff_px"] = int((scene.compose(1.0, night) != fr).sum())
    res[key + "_indices_used"] = int(len(np.unique(fr)))

if len(sys.argv) > 2:
    files = sorted(glob.glob(os.path.join(sys.argv[2], "*.png")))
    res["loop_frames"] = len(files)
    res["loop_fps"] = scene.FPS
    res["loop_seconds"] = len(files) / float(scene.FPS)
    cols = set()
    for f in files[:: max(1, len(files) // 12)]:
        a = np.array(Image.open(f).convert("RGB")).reshape(-1, 3)
        cols.update(map(tuple, np.unique(a, axis=0)))
    res["loop_colours_union"] = len(cols)
print(json.dumps(res, indent=1))
