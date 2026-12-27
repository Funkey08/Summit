"""Contact sheets for review.

  python contact_sheet.py                  -> thumbs.png: 320x205 thumbnails of every render (checklist item 6)
  python contact_sheet.py big fuji everest -> big-<peaks>.png: noon/night/wallpaper at 640 px wide, one row per peak
"""
import os
import sys
from PIL import Image

R = "/Users/fmava/overnight-runs/summit/nights/2026-12-27/renders/f-golden-age"
S = "/Users/fmava/.hermes/cache/scratch/summit-night/F-golden-age"
ALL = ["fuji", "matterhorn", "kilimanjaro", "everest", "ama-dablam", "table-mountain", "half-dome", "denali", "rainier"]


def files_for(p):
    return [f for f in [f"{R}/{p}-h12.00-app.png", f"{R}/{p}-h21.00-app.png", f"{R}/wallpaper/{p}.png"]
            if os.path.exists(f)]


def sheet(peaks, tw, th, out):
    rows = [files_for(p) for p in peaks]
    im_ = Image.new("RGB", (3 * (tw + 10), (th + 10) * len(rows)), "white")
    for r, fs in enumerate(rows):
        for i, f in enumerate(fs):
            im = Image.open(f).convert("RGB").resize((tw, th), Image.LANCZOS)
            im_.paste(im, (i * (tw + 10), r * (th + 10)))
    im_.save(out)
    print(out)


if len(sys.argv) > 1 and sys.argv[1] == "big":
    ps = sys.argv[2:]
    sheet(ps, 640, 410, f"{S}/big-{'-'.join(ps)}.png")
else:
    sheet([p for p in ALL if files_for(p)], 320, 205, f"{S}/thumbs.png")
