"""Contact sheet: 320x205 thumbnails of every render (checklist item 6) + 2 full-res crops for edge checks."""
import os
from PIL import Image

R = "/Users/fmava/overnight-runs/summit/nights/2026-12-27/renders/f-golden-age"
S = "/Users/fmava/.hermes/cache/scratch/summit-night/F-golden-age"
files = []
for p in ["fuji", "matterhorn", "kilimanjaro", "everest"]:
    for f in [f"{R}/{p}-h12.00-app.png", f"{R}/{p}-h21.00-app.png", f"{R}/wallpaper/{p}.png"]:
        if os.path.exists(f):
            files.append(f)
sheet = Image.new("RGB", (3 * 330, 215 * ((len(files) + 2) // 3)), "white")
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB").resize((320, 205), Image.LANCZOS)
    sheet.paste(im, ((i % 3) * 330, (i // 3) * 215))
sheet.save(f"{S}/thumbs.png")
for p in ["kilimanjaro", "everest"]:
    im = Image.open(f"{R}/wallpaper/{p}.png")
    im.crop((700, 350, 1980, 1150)).save(f"{S}/{p}-crop.png")
print(len(files), "thumbs")
