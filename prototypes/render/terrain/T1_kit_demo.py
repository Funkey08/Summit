"""Slot 1 demo sheet of the cycle-2 library additions: kit.house('inca'), kit.terrace (british terrace +
tenement), life.llama, sky.wisps; noon and night. Writes $NIGHT/media/terrain-kit-c2.png (1280x820 @2x drawn)."""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from tlib import kit, life, palettes as P, sky  # noqa: E402

OUT = os.environ.get("KIT_OUT", "/Users/fmava/overnight-runs/summit/nights/2026-12-28/media/terrain-kit-c2.png")
W, H = 2560, 1640
img = Image.new("RGB", (W, H), (168, 196, 222))
dr = ImageDraw.Draw(img)
dr.rectangle([0, H // 2, W, H], fill=(118, 138, 84))
dr.rectangle([0, H * 3 // 4, W, H], fill=(48, 52, 92))
lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sky.wisps(lay, 100, 2400, 240, [(196, 206, 222), (236, 240, 246), (255, 255, 255)], n=4, seed=3)
img.paste(lay, (0, 0), lay)
for tod, yb, night in (("noon", H // 2 + 260, False), ("night", H - 120, True)):
    inca = P.culture_inks("inca", tod)
    for i, w in enumerate((60, 90, 130)):
        kit.house(img, 160 + i * 200, yb, w, "inca", inca, sun="left", night=night, lit=0.7)
    br = P.culture_inks("british", tod)
    kit.terrace(img, 760, 1260, yb, 44, br, sun="left", night=night, seed=2)
    kit.terrace(img, 1320, 1600, yb, 70, br, sun="left", night=night, seed=3, tenement=True)
    wool = (236, 228, 212) if not night else (98, 98, 140)
    for i, (x, f, h) in enumerate(((1760, 1, 40), (1840, -1, 32), (1940, 1, 24))):
        life.llama(img, x, yb, h, wool, face=f, lit=(250, 246, 236) if not night else None)
    life.llama(img, 2100, yb, 40, (120, 82, 54), face=1)
    kit.town_band(img, 200, 2400, lambda x: yb - 150, 22, br, sun="left", night=night, seed=5)
    kit.town_band(img, 200, 1200, lambda x: yb - 70, 40, P.culture_inks("north_american", tod), night=night, seed=6)
img.save(OUT)
print(OUT)
