"""Contact sheet of the method's renders (and a 320x205 thumbnail row) for review."""
import os
import sys

from PIL import Image

R = "/Users/fmava/overnight-runs/summit/nights/2026-12-27/renders/f-woodblock"
peaks = sys.argv[1:] or ["fuji", "matterhorn"]
mode = os.environ.get("SHEET", "thumb")
if mode == "thumb":
    tiles = []
    for pk in peaks:
        for h in ("12.00", "21.00"):
            tiles.append(Image.open(f"{R}/{pk}-h{h}-app.png").convert("RGB").resize((320, 205), Image.LANCZOS))
        tiles.append(Image.open(f"{R}/wallpaper/{pk}.png").convert("RGB").resize((328, 205), Image.LANCZOS))
    W = 3 * 336
    sheet = Image.new("RGB", (W, len(peaks) * 215), "white")
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 3) * 336, (i // 3) * 215))
    out = "/Users/fmava/.hermes/cache/scratch/summit-night/F-woodblock/thumbs.png"
    sheet.save(out)
    print(out)
