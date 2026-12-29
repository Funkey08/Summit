"""Before/after sheet: two images side by side at the first image's size.

usage: ba_sheet.py BEFORE.png AFTER.png OUT.png
"""
import sys

from PIL import Image

a = Image.open(sys.argv[1]).convert("RGB")
b = Image.open(sys.argv[2]).convert("RGB").resize(a.size)
s = Image.new("RGB", (a.width * 2 + 16, a.height), (255, 255, 255))
s.paste(a, (0, 0))
s.paste(b, (a.width + 16, 0))
s.save(sys.argv[3], optimize=True)
print(sys.argv[3], s.size)
