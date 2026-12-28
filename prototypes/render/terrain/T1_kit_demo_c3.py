"""Slot 1 c3 demo sheet: the cycle-3 culture presets (kit.house x 9 new cultures), landmarks (meru, candi bentar,
twin-tower church, kasbah, torii, pagoda), sky.moon phases, a clipped cloud belt and person(face=-1, pack).
Noon row on top, night row below. Writes $NIGHT/media/terrain-kit-c3.png (1280x820, drawn @2x)."""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from tlib import kit, life, palettes as P, sky  # noqa: E402

OUT = os.environ.get("KIT_OUT", "/Users/fmava/overnight-runs/summit/nights/2026-12-28/media/terrain-kit-c3.png")
W, H = 2560, 1640
img = Image.new("RGB", (W, H), (168, 200, 226))
dr = ImageDraw.Draw(img)
dr.rectangle([0, 560, W, 820], fill=(122, 150, 88))
dr.rectangle([0, 820, W, H], fill=(36, 38, 84))
dr.rectangle([0, 1380, W, H], fill=(28, 34, 64))
# cloud belt clipped behind a nearer hill (c3: no outline rect, no slab)
hill = Image.new("L", (W, H), 0)
ImageDraw.Draw(hill).pieslice([1700, 420, 2700, 900], 180, 360, fill=255)
import numpy as np  # noqa: E402
near = np.asarray(hill) > 0
lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sky.cloud_belt(lay, 1500, 2560, 600, 60, P.RAMPS["noon"]["cloud"], seed=4, lobe=34, near=near)
dr.pieslice([1700, 420, 2700, 900], 180, 360, fill=(70, 110, 70))
img.paste(lay, (0, 0), lay)
NEW = ["balinese", "mexican", "moroccan", "andean_ecuador", "nz_farm", "chilean_mapuche", "alpine_french",
       "canadian_rockies"]
for tod, yb, night in (("noon", 760, False), ("night", 1340, True)):
    for i, c in enumerate(NEW):
        ink = P.culture_inks(c, tod)
        x = 150 + i * 300
        kit.house(img, x - 40, yb, 110, c, ink, sun="left", night=night, lit=0.75)
        kit.house(img, x + 80, yb, 70, c, ink, sun="left", night=night, lit=0.75, flip=True)
    yl = yb - 200
    b = P.culture_inks("balinese", tod)
    kit.meru(img, 160, yl, 70, 7, b, sun="left")
    kit.candi_bentar(img, 240, yl, 110, 120, b, sun="left")
    kit.twin_church(img, 560, yl, 170, P.culture_inks("mexican", tod), night=night)
    kit.kasbah(img, 860, yl, 210, P.culture_inks("moroccan", tod), night=night)
    j = P.culture_inks("japanese", tod)
    kit.torii(img, 1130, yl, 90, j)
    kit.pagoda(img, 1300, yl, 90, 5, j, night=night)
    for k, (x, f) in enumerate(((1440, 1), (1480, -1))):
        life.person(img, x, yl, 26, (200, 60, 40) if not night else (60, 40, 80), pack=(60, 70, 120), face=f)
    if night:
        for k, ph in enumerate(("full", "gibbous", "half", "crescent")):
            ml = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            sky.moon(ml, 1700 + k * 180, 950, 34, ph, sky=(36, 38, 84), halo=(56, 56, 110))
            img.paste(ml, (0, 0), ml)
img = img.resize((1280, 820), Image.LANCZOS)
img.save(OUT)
print(OUT)
