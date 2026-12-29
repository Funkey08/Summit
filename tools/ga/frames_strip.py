"""Stack the same crop of several images (e.g. video frames) into one tall strip.

usage: frames_strip.py OUT.png x0,y0,x1,y1 frame1.png frame2.png ...
Extract frames first, e.g.: ffmpeg -loglevel error -y -ss 12 -i noon.mp4 -frames:v 1 frames/t12.png
"""
import sys

from PIL import Image

out, box, files = sys.argv[1], tuple(int(v) for v in sys.argv[2].split(",")), sys.argv[3:]
ims = [Image.open(f).convert("RGB").crop(box) for f in files]
w, h = ims[0].size
s = Image.new("RGB", (w, (h + 6) * len(ims)), (255, 255, 255))
for i, im in enumerate(ims):
    s.paste(im, (0, i * (h + 6)))
s.save(out)
print(out, s.size)
