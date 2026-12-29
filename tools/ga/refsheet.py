import sys
from PIL import Image
files = sys.argv[2:]
ims = [Image.open(f).convert("RGB") for f in files]
H = 300
ims = [im.resize((int(im.width * H / im.height), H)) for im in ims]
W = sum(i.width for i in ims) + 6 * (len(ims) - 1)
rows, cur, row = [], [], 0
s = Image.new("RGB", (min(W, 1800), H * ((W // 1800) + 2)), (255, 255, 255))
x = y = 0
for im in ims:
    if x + im.width > 1800:
        x = 0; y += H + 6
    s.paste(im, (x, y)); x += im.width + 6
s = s.crop((0, 0, 1800, y + H))
s.save(sys.argv[1]); print(sys.argv[1], s.size)
