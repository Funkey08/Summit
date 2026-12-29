"""Crop regions of a render for inspection.

usage: mcrop.py IMG OUTDIR name:x0,y0,x1,y1[:scale] ...   (coords in the IMAGE's own pixels)
"""
import os
import sys

from PIL import Image

img = Image.open(sys.argv[1]).convert("RGB")
out = sys.argv[2]
os.makedirs(out, exist_ok=True)
for spec in sys.argv[3:]:
    parts = spec.split(":")
    name, box = parts[0], tuple(int(v) for v in parts[1].split(","))
    k = float(parts[2]) if len(parts) > 2 else 1.0
    c = img.crop(box)
    if k != 1.0:
        c = c.resize((int(c.width * k), int(c.height * k)), Image.NEAREST if k >= 2 else Image.LANCZOS)
    p = os.path.join(out, name + ".png")
    c.save(p)
    print(p, c.size)
