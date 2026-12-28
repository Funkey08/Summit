"""Where does a step change? uv run --with pillow --with numpy python stepdiff.py <frames dir> i j [out.png]
prints changed px (640 px scale) and bbox at 1280 scale; writes frame j at 1280 with changed px tinted."""
import sys
import numpy as np
from PIL import Image
d, i, j = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
a = np.asarray(Image.open(f"{d}/f{i:04d}.png").convert("RGB").resize((1280, 820)), dtype=np.int16)
b = np.asarray(Image.open(f"{d}/f{j:04d}.png").convert("RGB").resize((1280, 820)), dtype=np.int16)
m = np.abs(a - b).sum(-1) > 24
ys, xs = np.nonzero(m)
print(f"{i}->{j}: {m.sum()} px; bbox x {xs.min()}-{xs.max()} y {ys.min()}-{ys.max()}" if m.any() else "no change")
# row histogram of change, 20 px bands
for y0 in range(0, 820, 40):
    c = int(m[y0:y0 + 40].sum())
    if c > 200:
        print(f"  y {y0}-{y0 + 40}: {c}")
if len(sys.argv) > 4:
    t = b.astype(np.uint8).copy()
    t[m] = (0.4 * t[m] + 0.6 * np.array([255, 0, 0])).astype(np.uint8)
    Image.fromarray(t).save(sys.argv[4])
