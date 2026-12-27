"""Give the set's Fuji (assets/pixel/fuji-set) a progress-driven trail: dump the scene's mapped route (Mountain.trail:
art-pixel x, y, visible, progress) to prototypes/pixel/set/fuji/route.json and the visibility mask (the route's
visible segments on Fuji's own face above the shore, not under clouds) to the folder's layers/trail-mask.png.
Then trail.py add (with --mask and --drop trail) replaces the baked 0.55 trail layer by a `trail` item.

Run from the repo root:
  uv run --with pillow --with numpy python prototypes/pixel/export/fuji_trail.py assets/pixel/fuji-set
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SET = os.path.join(HERE, '..', 'set')
sys.path.insert(0, SET)
sys.path.insert(0, HERE)
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location('fuji_scene', os.path.join(SET, 'fuji.py'))
fuji = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fuji)
from trail import raster  # noqa: E402

folder = sys.argv[1]
sc = fuji.Fuji('noon')
M, P = sc.M, sc.P
H, W = sc.fmask.shape
pts = [[round(float(x), 2), round(float(y), 2), int(v), float(p)] for (x, y, v, p) in M.trail]
os.makedirs(os.path.join(SET, 'fuji'), exist_ok=True)
json.dump({'source': 'extension/data/mountains/fuji.json trail.points mapped by pixlib Mountain.to_native (fuji.py)',
           'points': pts}, open(os.path.join(SET, 'fuji', 'route.json'), 'w'))

# visible = on a segment whose both ends are visible, on Fuji's face (fmask), above the shore, not under a cloud
ipts = [(int(np.floor(x + 0.5)), int(np.floor(y + 0.5))) for x, y, _, _ in pts]
vis = np.zeros((H, W), bool)
for i in range(1, len(pts)):
    if pts[i - 1][2] and pts[i][2]:
        for (x, y, _) in raster([(*ipts[i - 1], 0.0), (*ipts[i], 1.0)]):
            if 0 <= x < W and 0 <= y < H:
                vis[y, x] = True
f0 = sc.frame(0)
cloud = np.isin(f0, list(P.ramp('cloud')))
ok = vis & (sc.fmask > 0) & ~cloud
ok[sc.wy:, :] = False
mask = np.where(ok, 0, 255).astype(np.uint8)
from PIL import Image  # noqa: E402
out = '/Users/fmava/.hermes/cache/scratch/summit-night/B-7/fuji-trail-mask.png' if len(sys.argv) < 3 else sys.argv[2]
im = Image.fromarray(mask, 'P')
im.putpalette([255, 255, 255] + [0] * 765)
im.save(out)
print(len(pts), 'points; visible mask pixels', int(ok.sum()), '->', out)
