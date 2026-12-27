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
    # calm centre: index changes between horizontal neighbours in the mirrored forest band
    band = fr[scene.HY:scene.HY + 28]
    res[key + "_midwater_h_changes"] = int((band[:, 1:] != band[:, :-1]).sum())
    res[key + "_midwater_v_changes"] = int((band[1:] != band[:-1]).sum())
    if not night:
        # cone foot: dithered haze = isolated pixel flips between forest and scoria in the skirt
        sk = scene.LAND[scene.HY - 18:scene.HY - 6]
        res["cone_foot_h_changes"] = int((sk[:, 1:] != sk[:, :-1]).sum())
        # far-shore buildings: rows above the embankment that hold pale facade pixels (4/15)
        shore = scene.LAND[scene.HY - 12:scene.HY - 1]
        pale = np.isin(shore, (4, 15))
        rows = np.where(pale.any(axis=1))[0]
        res["tallest_pale_building_rows"] = int(rows.max() - rows.min() + 1) if len(rows) else 0
        cols = pale.any(axis=0).astype(int)
        res["pale_facade_runs"] = int(((cols[1:] == 1) & (cols[:-1] == 0)).sum() + cols[0])
        res["pale_facade_columns"] = int(cols.sum())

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
