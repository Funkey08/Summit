"""Compare app-size stills (1280x820) pairwise: differing art pixels (4x4 blocks).
usage: cmp_stills.py DIR_A DIR_B name1.png name2.png ..."""
import sys, os
import numpy as np
from PIL import Image

a, b = sys.argv[1], sys.argv[2]
tot = 0
for n in sys.argv[3:]:
    pa, pb = os.path.join(a, n), os.path.join(b, n)
    if not (os.path.exists(pa) and os.path.exists(pb)):
        print(n, 'MISSING', os.path.exists(pa), os.path.exists(pb)); tot += 1; continue
    x = np.array(Image.open(pa).convert('RGB')).astype(int)
    y = np.array(Image.open(pb).convert('RGB')).astype(int)
    if x.shape != y.shape:
        print(n, 'shape', x.shape, y.shape); tot += 1; continue
    d = (x != y).any(axis=2)
    art = d.reshape(d.shape[0] // 4, 4, d.shape[1] // 4, 4).any(axis=(1, 3)).sum()
    print(n, 'differing art px', int(art))
    tot += int(art)
print('TOTAL', tot)
