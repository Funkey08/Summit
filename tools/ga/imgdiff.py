"""Compare two images pixel by pixel: identical, or the mean and max channel difference and the share of pixels differing.

usage: uv run -q --with pillow --with numpy python tools/ga/imgdiff.py A.png B.png
"""
import sys

import numpy as np
from PIL import Image

a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
b = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(int)
if a.shape != b.shape:
    sys.exit(f"different sizes: {a.shape} vs {b.shape}")
d = np.abs(a - b)
if not d.any():
    print("identical")
else:
    print(f"differ: mean {d.mean():.4f}, max {d.max()}, pixels differing {100 * d.max(axis=2).astype(bool).mean():.3f}%")
