"""2x crops of the near and middle ground (detail.py's depth bands) with frame-coordinate ticks.

Usage (in prototypes/render/terrain):
  uv run --with numpy --with pillow --with scipy python detail_crops.py IMG --out DIR [--before IMG] [--prefix NAME]
         [--bands near,middle,far,hero] [--tiles]

Writes DIR/<prefix>-<band>-x<x0>.png: three windows per band across the frame (x 0-460, 410-870, 820-1280),
each scaled 2x (nearest, so app pixels stay crisp) with red ticks + labels every 100 frame px on the top and
left margins; every file is <= 960 px wide, so vision_analyze shows it unscaled. With --before, the same window
of the before image is stacked above (BEFORE) the image (AFTER). Bands are taken from IMG (the after image).
--tiles adds DIR/<prefix>-tile<i>-<score>.png: the 3 blockiest 96x96 foreground tiles of IMG (detail.py
blocky_tiles) with 48 px of context, 2x.
--carpets adds DIR/<prefix>-carpet-<band><i>-n<marks>.png: up to 2 flagged carpet tiles per band (detail.py carpet,
STYLE 17.5), or the band's densest tile ("densest-...") when none is flagged, 48 px of context, 2x.
Use --bands none to write only the tile crops.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402
import detail  # noqa: E402

S = 2
WIN = 460
XS = (0, 410, 820)
ML, MT = 36, 20       # left / top margins for ticks
RED = (220, 30, 30)


def load(p):
    im = Image.open(p).convert("RGB")
    return im if im.size == (1280, 820) else im.resize((1280, 820), Image.LANCZOS)


def ticked(im, x0, y0, x1, y1, tag=None):
    crop = im.crop((x0, y0, x1, y1)).resize(((x1 - x0) * S, (y1 - y0) * S), Image.NEAREST)
    out = Image.new("RGB", (crop.width + ML, crop.height + MT), (255, 255, 255))
    out.paste(crop, (ML, MT))
    d = ImageDraw.Draw(out)
    for x in range((x0 // 100 + 1) * 100 if x0 % 100 else x0, x1 + 1, 100):
        px = ML + (x - x0) * S
        d.line([(px, MT - 6), (px, MT + 6)], fill=RED, width=2)
        d.text((px + 2, 2), str(x), fill=RED)
    for y in range((y0 // 50 + 1) * 50 if y0 % 50 else y0, y1 + 1, 50):
        py = MT + (y - y0) * S
        d.line([(ML - 6, py), (ML + 6, py)], fill=RED, width=2 if y % 100 == 0 else 1)
        d.text((2, py - 5), str(y), fill=RED)
    if tag:
        d.rectangle([ML + 4, MT + 4, ML + 8 + 7 * len(tag), MT + 18], fill=(0, 0, 0))
        d.text((ML + 6, MT + 5), tag, fill=(255, 255, 0))
    return out


def main():
    args = sys.argv[1:]

    def opt(name, default=None):
        if name in args:
            i = args.index(name)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return default
    out_dir = opt("--out")
    before = opt("--before")
    prefix = opt("--prefix", "detail")
    bands = opt("--bands", "near,middle").split(",")
    tiles = "--tiles" in args
    if tiles:
        args.remove("--tiles")
    carpets = "--carpets" in args
    if carpets:
        args.remove("--carpets")
    img = args[0]
    os.makedirs(out_dir, exist_ok=True)
    im = load(img)
    a = np.asarray(im)
    sk = check.skyline(a)
    lab, foot, src = detail.region_map(img, sk, 820, 1280)
    bim = load(before) if before else None
    written = []
    windows = []
    r = detail.measure(img) if (tiles or carpets) else None
    if tiles:                                   # the 3 blockiest 96x96 foreground tiles, 48 px of context around
        for i, (x, y, s) in enumerate(r["blocky_tiles"]):
            x0, y0 = max(0, x - 48), max(0, y - 48)
            windows.append((f"tile{i + 1}-{s:.2f}", x0, y0, min(1280, x + 144), min(820, y + 144)))
    if carpets:                                 # up to 2 flagged carpet tiles per band (else its densest tile)
        for b, v in (r.get("carpet") or {}).items():
            for i, row in enumerate((v["at"] or ([v["densest"]] if v.get("densest") else []))[:2]):
                x, y = row[0], row[1]
                x0, y0 = max(0, x - 48), max(0, y - 48)
                tag = "carpet" if v["at"] else "densest"
                windows.append((f"{tag}-{b}{i + 1}-n{row[2]}", x0, y0, min(1280, x + 144), min(820, y + 144)))
    for b in bands:
        if b not in detail.REGIONS:
            continue
        reg = lab == detail.REGIONS.index(b) + 1
        rows = np.nonzero(reg.any(1))[0]
        if not len(rows):
            continue
        y0, y1 = int(rows.min()), int(rows.max()) + 1
        for x0 in XS:
            windows.append((f"{b}-x{x0}", x0, y0, min(1280, x0 + WIN), y1))
    for name, x0, y0, x1, y1 in windows:
        if True:
            if bim is not None:
                top = ticked(bim, x0, y0, x1, y1, "BEFORE")
                bot = ticked(im, x0, y0, x1, y1, "AFTER")
                pair = Image.new("RGB", (top.width, top.height + bot.height + 6), (255, 255, 255))
                pair.paste(top, (0, 0))
                pair.paste(bot, (0, top.height + 6))
                res = pair
            else:
                res = ticked(im, x0, y0, x1, y1, name.split("-")[0].upper())
            p = os.path.join(out_dir, f"{prefix}-{name}.png")
            res.save(p)
            written.append(p)
            print(p, res.size, f"window {name} x {x0}-{x1} y {y0}-{y1} ({src}, foot {foot})")
    return written


if __name__ == "__main__":
    main()
