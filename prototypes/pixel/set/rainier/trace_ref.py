"""Trace Mount Rainier from ref-1 (Reflection Lake, Sept 2008, at the viewpoint) into native art pixels.

Writes rainier/trace.json: the skyline row per column, the forest top row per column, and a per-pixel class
grid for the mountain (snow / firn / rock, by value) so the glaciers and cleavers sit where they really are.
Native mapping (scale 0.32, summit at (SX, SY), far shore at row SHORE):
    photo fx = 410 + (nx - SX) / K ;  photo fy = 357 - (SHORE - ny) / K
Run once (needs the reference photo):  uv run --with pillow --with numpy python trace_ref.py REF1.jpg
"""
import json, os, sys
import numpy as np
from PIL import Image

K = 0.32
SX, SHORE = 180, 108          # native column of Columbia Crest, native row of the far shore
PSX, PSHORE = 410, 357        # the same points in ref-1 (960 x 640)
W, H = 320, 205


def main():
    src = sys.argv[1]
    im = np.asarray(Image.open(src).convert('RGB'), dtype=float)
    ph, pw, _ = im.shape
    out = dict(K=K, SX=SX, SHORE=SHORE, skyline=[], forest=[], cls=[])
    grid = np.full((H, W), -1, dtype=int)
    lumg = np.full((H, W), -1, dtype=int)
    warmg = np.zeros((H, W), dtype=int)
    stats = {}
    for nx in range(W):
        fx0 = PSX + (nx - SX) / K
        sky_end, forest_top = None, None
        for ny in range(0, SHORE):
            fy0 = PSHORE - (SHORE - ny) / K
            x0, x1 = int(fx0), int(fx0 + 1 / K)
            y0, y1 = int(fy0), int(fy0 + 1 / K)
            if x0 < 0 or x1 > pw or y0 < 0 or y1 > ph:
                continue
            c = im[y0:y1, x0:x1].reshape(-1, 3).mean(0)
            r, g, b = c
            lum = 0.3 * r + 0.59 * g + 0.11 * b
            is_sky = b > r + 45 and b > 150 and lum < 200
            is_forest = lum < 95 and g >= b - 10
            if sky_end is None:
                if not is_sky:
                    sky_end = ny
                else:
                    continue
            if forest_top is None and is_forest:
                # forest = two dark samples in a row
                fy1 = PSHORE - (SHORE - ny - 1) / K
                c2 = im[int(fy1):int(fy1 + 1 / K), x0:x1].reshape(-1, 3).mean(0)
                if 0.3 * c2[0] + 0.59 * c2[1] + 0.11 * c2[2] < 100:
                    forest_top = ny
            if forest_top is None:
                # mountain pixel: class by value; rock vs ice by warmth (rock is pink/purple-grey, ice blue-white)
                warm = r - b
                if lum > 222:
                    k = 0
                elif lum > 200:
                    k = 1 if warm < 8 else 4
                elif lum > 170:
                    k = 2 if warm < -2 else 4
                elif lum > 140:
                    k = 5 if warm > -8 else 3
                elif lum > 110:
                    k = 6
                else:
                    k = 7
                grid[ny, nx] = k
                stats[k] = stats.get(k, 0) + 1
                lumg[ny, nx] = int(round(lum))
                warmg[ny, nx] = int(round(warm))
        out['skyline'].append(sky_end if sky_end is not None else SHORE)
        out['forest'].append(forest_top if forest_top is not None else SHORE)
    out['cls'] = [''.join('.' if v < 0 else str(v) for v in row) for row in grid[:SHORE]]
    out['lum'] = lumg[:SHORE].tolist()
    out['warm'] = warmg[:SHORE].tolist()
    m = lumg >= 0
    print('lum pct', np.percentile(lumg[m], [5, 20, 40, 60, 80, 95]).round().tolist(),
          'warm pct', np.percentile(warmg[m], [5, 25, 50, 75, 95]).round().tolist())
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trace.json')
    json.dump(out, open(path, 'w'))
    print('classes', dict(sorted(stats.items())))
    print('skyline min', min(out['skyline']), 'at', out['skyline'].index(min(out['skyline'])))
    print('skyline', out['skyline'][::10])
    print('forest', out['forest'][::10])
    for row in out['cls'][15:75]:
        print(row[60:310])


if __name__ == '__main__':
    main()
