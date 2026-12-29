"""Compose a look phase at the moments a path sprite is at given fractions u of its path, and crop around it.

usage: seam_frames.py LOOKDIR PHASE SPRITE OUTPREFIX u1,u2,... [x0,y0,x1,y1 crop] [scale]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "looks"))
import layers  # noqa: E402

d, phase, name, out = sys.argv[1:5]
us = [float(u) for u in sys.argv[5].split(",")]
crop = tuple(int(v) for v in sys.argv[6].split(",")) if len(sys.argv) > 6 else None
k = float(sys.argv[7]) if len(sys.argv) > 7 else 2.0
doc = layers.load(d)
ph = doc["phases"][phase]
sp = [s for s in ph["sprites"] if s["name"] == name][0]
P, p0 = sp["motion"]["period"], sp["motion"].get("phase", 0.0)
for u in us:
    t = ((u - p0) % 1.0) * P
    im = layers.compose(d, phase, t, scale=1.0, route=False, doc=doc)
    if crop:
        im = im.crop(crop)
        im = im.resize((int(im.width * k), int(im.height * k)))
    p = f"{out}-u{u:.3f}.png"
    im.convert("RGB").save(p)
    print(p, "t", round(t, 2), "points", sp["motion"]["points"][:2])
