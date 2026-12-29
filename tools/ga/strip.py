import sys, glob
from PIL import Image
files = sorted(glob.glob(sys.argv[1]))
k = float(sys.argv[3]) if len(sys.argv) > 3 else 4
ims = [Image.open(f).convert("RGBA") for f in files]
w, h = ims[0].size
W = int(w * k); H = int(h * k)
cols = min(12, len(ims))
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGBA", (cols * (W + 6), rows * (H + 6)), (70, 80, 120, 255))
for i, im in enumerate(ims):
    sheet.alpha_composite(im.resize((W, H), Image.NEAREST), ((i % cols) * (W + 6), (i // cols) * (H + 6)))
sheet.convert("RGB").save(sys.argv[2])
print(sys.argv[2], len(ims), sheet.size)
