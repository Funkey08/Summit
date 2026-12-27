"""Cycle-2 fault measures on a delivered still (1280x820, x4).

uv run --with pillow --with numpy python c2measure.py <fuji-h12.00-app.png> [<fuji-h21.00-app.png>]
- sky_dither_rows: rows 0-59 of the clear sky strip x 125-199 (no cloud, sun or cone there) that hold
  more than one colour (dither). Flat bands with narrow seams -> few rows.
- sun_glow_px: pixels in the ring r < d <= 2.6 r around the sun (day) that differ from their row's
  majority colour in the strip around it (a dithered halo counts; a crisp disc gives ~0).
- waterline_run_px: longest run of one colour along the far-shore water row (native y 151, x 45-319).
- waterline_mode_share: share of that row taken by its most common colour (1.0 = ruled line).
- colours: distinct colours in the frame.
"""
import json, sys
import numpy as np
from PIL import Image


def measure(path, day):
    a = np.array(Image.open(path).convert('RGB'))[::4, ::4].astype(np.int64)
    c = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    res = {'colours': int(len(np.unique(c)))}
    res['sky_dither_rows'] = int(sum(1 for y in range(60) if len(np.unique(c[y, 125:200])) > 1))
    if day:
        cx, cy, r = 276, 9, 5.5
        n = 0
        for y in range(0, 26):
            row = c[y, 240:320]
            vals, cnt = np.unique(row, return_counts=True)
            maj = vals[cnt.argmax()]
            for x in range(240, 320):
                d = np.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if 6.0 < d <= 2.6 * r and c[y, x] != maj:
                    n += 1
        res['sun_glow_px'] = n
    row = c[151, 45:320]
    best = run = 1
    for i in range(1, len(row)):
        run = run + 1 if row[i] == row[i - 1] else 1
        best = max(best, run)
    vals, cnt = np.unique(row, return_counts=True)
    res['waterline_run_px'] = int(best)
    res['waterline_mode_share'] = round(float(cnt.max() / len(row)), 3)
    return res


out = {}
for i, p in enumerate(sys.argv[1:]):
    out[p] = measure(p, 'h12' in p)
print(json.dumps(out, indent=1))
