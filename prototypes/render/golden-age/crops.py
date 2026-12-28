"""2x detail crops of the near and middle ground (and optionally the hero), with frame-coordinate ticks.

    nice uv run --with numpy --with pillow --with scipy python crops.py IMG --out PREFIX [--hero] [--foot Y]
        [--x X] [--w 640]
    nice uv run --with numpy --with pillow --with scipy python crops.py pair BEFORE AFTER --out PREFIX [--hero]
        [--foot Y] [--x X] [--w 640]

Writes PREFIX-near.png, PREFIX-middle.png (and PREFIX-hero.png with --hero). Regions come from detail.py's bands
of the (BEFORE) image: middle = rows foot - 120 .. foot + 100 (the ground around the mountain's foot: villages,
forests, far shore), near = the band below middle_end (capped at 260 rows, from its centre), hero = summit ..
foot (capped at 330 rows). Width `--w` (default 640 of 1280) centred on the band's busiest column span (most edge
pixels) unless --x gives the left edge. The pixels come from the @2x sibling when it exists (true 2x detail),
else a nearest-neighbour 2x enlargement. Ticks and labels every 100 px are in 1280x820 frame coordinates.
pair mode crops the SAME boxes from both images and stacks them, labelled Before / After.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402
import detail  # noqa: E402

M = 26          # margin for ticks/labels (px in the output)
BG = (32, 32, 36)
FG = (232, 228, 216)


def big(path):
    """The image at 2560 wide: the @2x sibling if present, else a nearest 2x enlargement of the 1280 frame."""
    root, ext = os.path.splitext(path)
    if "@2x" in root:
        return Image.open(path).convert("RGB")
    sib = root + "@2x" + ext
    if os.path.exists(sib):
        return Image.open(sib).convert("RGB")
    im = Image.open(path).convert("RGB")
    if im.width != 1280:
        im = im.resize((1280, round(im.height * 1280 / im.width)), Image.LANCZOS)
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


def boxes(path, foot=None, x=None, w=640, hero=False):
    r = detail.measure(path, foot)
    a = check.load(path)
    H, W = a.shape[:2]
    e = check.edges(a)
    f, me = r["foot"], r["middle_end"]
    out = {}
    # middle ground in a poster sits around the mountain's foot (villages, forests, the far shore): centre on it
    spans = {"middle": (max(0, f - 120), min(H, f + 100))}
    nh = min(260, H - me)
    ny0 = me + max(0, (H - me - nh) // 2)
    spans["near"] = (ny0, ny0 + nh)
    if hero:
        sy = r["summit"][1]
        spans["hero"] = (max(0, sy - 20), min(f, sy - 20 + 330))
    for k, (y0, y1) in spans.items():
        if x is not None:
            x0 = int(x)
        elif k == "hero":
            x0 = r["summit"][0] - w // 2
        else:
            col = e[y0:y1].sum(0).astype(float)
            win = np.convolve(col, np.ones(w), mode="valid")
            x0 = int(np.argmax(win))
        x0 = int(np.clip(x0, 0, W - w))
        out[k] = (x0, int(y0), w, int(y1 - y0))
    return out


def crop2x(bigim, box):
    x, y, w, h = box
    return bigim.crop((2 * x, 2 * y, 2 * (x + w), 2 * (y + h)))


def ticked(im, box, label):
    """Frame-coordinate ticks every 100 px (1280 frame) on the top and left margins, label at the top left."""
    x, y, w, h = box
    out = Image.new("RGB", (im.width + M, im.height + M + 18), BG)
    out.paste(im, (M, M + 18))
    d = ImageDraw.Draw(out)
    d.text((4, 2), label, fill=FG)
    for fx in range((x // 100 + 1) * 100 if x % 100 else x, x + w + 1, 100):
        px = M + 2 * (fx - x)
        d.line([(px, M + 10), (px, M + 17)], fill=FG)
        d.text((px + 2, M - 2), str(fx), fill=FG)
    for fy in range((y // 100 + 1) * 100 if y % 100 else y, y + h + 1, 100):
        py = M + 18 + 2 * (fy - y)
        d.line([(M - 7, py), (M - 1, py)], fill=FG)
        d.text((1, py + 1), str(fy), fill=FG)
    return out


def stack(ims):
    W = max(i.width for i in ims)
    out = Image.new("RGB", (W, sum(i.height for i in ims) + 6 * (len(ims) - 1)), BG)
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height + 6
    return out


def save(im, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    im.save(path, optimize=True)
    print(path, im.size)


def main(argv):
    pair = argv and argv[0] == "pair"
    if pair:
        argv = argv[1:]
    out, hero, foot, x, w, files = None, False, None, None, 640, []
    it = iter(argv)
    for a in it:
        if a == "--out":
            out = next(it)
        elif a == "--hero":
            hero = True
        elif a == "--foot":
            foot = int(next(it))
        elif a == "--x":
            x = int(next(it))
        elif a == "--w":
            w = int(next(it))
        else:
            files.append(a)
    if not out or len(files) != (2 if pair else 1):
        print(__doc__)
        sys.exit(2)
    bx = boxes(files[0], foot, x, w, hero)
    ims = [big(p) for p in files]
    for k, box in bx.items():
        tag = f"{k}  x {box[0]}-{box[0] + box[2]}  y {box[1]}-{box[1] + box[3]}  (2x)"
        if pair:
            im = stack([ticked(crop2x(ims[0], box), box, f"Before  {os.path.basename(files[0])}  {tag}"),
                        ticked(crop2x(ims[1], box), box, f"After  {os.path.basename(files[1])}  {tag}")])
        else:
            im = ticked(crop2x(ims[0], box), box, f"{os.path.basename(files[0])}  {tag}")
        save(im, f"{out}-{k}.png")


if __name__ == "__main__":
    main(sys.argv[1:])
