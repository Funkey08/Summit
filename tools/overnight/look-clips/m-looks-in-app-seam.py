"""Seam test: changed px per step (frame i -> i+1) and last -> first; PASS if seam <= max ordinary step.
uv run --with pillow --with numpy python m-looks-in-app-seam.py <frames dir>"""
import glob, sys
import numpy as np
from PIL import Image

fs = sorted(glob.glob(sys.argv[1] + "/f*.png"))
if len(fs) < 3:
    print(f"frames {len(fs)} FAIL (no frames)")
    sys.exit(0)
arr = [np.asarray(Image.open(f).convert("RGB").resize((640, 410)), dtype=np.int16) for f in fs]
steps = [int((np.abs(arr[i + 1] - arr[i]).sum(-1) > 24).sum()) for i in range(len(arr) - 1)]
seam = int((np.abs(arr[0] - arr[-1]).sum(-1) > 24).sum())
ok = "PASS" if seam <= max(steps) else "FAIL"
print(f"frames {len(fs)} steps median {int(np.median(steps))} max {max(steps)} min {min(steps)} seam(last->first) {seam} {ok}")
