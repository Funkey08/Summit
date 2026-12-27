"""Export the paper-cut renders as an app look (summit-looks/1, see docs/looks-format.md).

Usage: python export_look.py <renders dir> [<repo root>]
Reads <renders>/<peak>-hHH.MM-app.png (exactly 1280x820) and writes
<repo>/assets/looks/g-papercut/<peak>/hHH.MM.jpg (JPEG q90, 4:4:4, sRGB, no alpha) + look.json.
"""
import glob
import json
import os
import re
import sys

from PIL import Image

LOOK = {"format": "summit-looks/1", "id": "g-papercut", "name": "Paper cut", "frame": "app-1280x820",
        "projection": False, "order": 63}


def main():
    src = sys.argv[1]
    repo = sys.argv[2] if len(sys.argv) > 2 else os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
    out = os.path.join(repo, "assets", "looks", LOOK["id"])
    os.makedirs(out, exist_ok=True)
    total, peaks = 0, {}
    for f in sorted(glob.glob(os.path.join(src, "*-h[0-9]*-app.png"))):
        m = re.match(r"(.+)-h(\d\d\.\d\d)-app\.png$", os.path.basename(f))
        if not m:
            continue
        peak, hour = m.groups()
        im = Image.open(f)
        if im.size != (1280, 820):
            print("skip (size %s): %s" % (im.size, f))
            continue
        d = os.path.join(out, peak)
        os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, "h%s.jpg" % hour)
        im.convert("RGB").save(dst, "JPEG", quality=90, subsampling=0, progressive=False, optimize=True)
        total += os.path.getsize(dst)
        peaks.setdefault(peak, []).append(hour)
    with open(os.path.join(out, "look.json"), "w") as fh:
        json.dump(LOOK, fh, indent=1)
        fh.write("\n")
    for p, hs in sorted(peaks.items()):
        ok = "12.00" in hs and "21.00" in hs
        print("%-14s %s%s" % (p, " ".join(sorted(hs)), "" if ok else "  (missing a required phase)"))
    print("total %.1f KB" % (total / 1024))


if __name__ == "__main__":
    main()
