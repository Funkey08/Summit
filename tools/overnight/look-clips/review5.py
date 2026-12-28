"""Track M slot 2 (c5): per clip review images.
uv run --with pillow --with numpy python review5.py <look> <peak> <hour> [tag]
-> review/<peak>-<look>-h<hour>-<tag>-f0.png   frame 0 at 1280x820
   review/<peak>-<look>-h<hour>-<tag>-mot.png  frame 0 with every pixel that moves during the clip tinted red
   review/<peak>-<look>-h<hour>-<tag>-f40.png  frame 40 at 1280x820
prints moving-pixel share and bbox of motion.
"""
import sys, os, glob
import numpy as np
from PIL import Image

S = "/Users/fmava/.hermes/cache/scratch/M-2-c5"
look, peak, hour = sys.argv[1:4]
tag = sys.argv[4] if len(sys.argv) > 4 else "a"
d = f"{S}/snap/frames-{look}-{peak}-h{hour}/frames"
fs = sorted(glob.glob(d + "/f*.png"))
os.makedirs(f"{S}/review", exist_ok=True)
base = f"{S}/review/{peak}-{look}-h{hour}-{tag}"
ims = [Image.open(f).convert("RGB").resize((1280, 820), Image.LANCZOS) for f in fs[::4]]
arr = np.stack([np.asarray(i, dtype=np.int16) for i in ims])
mov = (np.abs(arr - arr[0]).sum(-1) > 30).any(0)
f0 = arr[0].astype(np.uint8).copy()
t = f0.copy()
t[mov] = (0.45 * t[mov] + 0.55 * np.array([255, 0, 0])).astype(np.uint8)
ims[0].save(base + "-f0.png")
Image.fromarray(t).save(base + "-mot.png")
ims[min(10, len(ims) - 1)].save(base + "-f40.png")
ys, xs = np.nonzero(mov)
print(f"{peak} {look} h{hour}: frames {len(fs)} moving {mov.mean() * 100:.2f}% bbox x {xs.min() if len(xs) else '-'}-{xs.max() if len(xs) else '-'} y {ys.min() if len(ys) else '-'}-{ys.max() if len(ys) else '-'}")
