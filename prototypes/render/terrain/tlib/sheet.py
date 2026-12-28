"""Library smoke test + visual sheet: every culture's house (noon/night), forest species, a grown settlement.
Run in prototypes/render/terrain: uv run --with pillow --with numpy python tlib/sheet.py OUT.png"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tlib import forests, kit, palettes as P, settle  # noqa: E402

W, H = 2560, 1640
img = Image.new("RGB", (W, H), (200, 214, 226))
names = kit.CULTURE_NAMES
col_w = W / len(names)
for row, tod in enumerate(("noon", "night")):
    yb = 260 + row * 300
    bg = (120, 150, 90) if tod == "noon" else (30, 34, 70)
    img.paste(bg, (0, yb - 200, W, yb + 40))
    for i, c in enumerate(names):
        inks = P.culture_inks(c, tod)
        x = col_w * (i + 0.5)
        kit.house(img, x - 40, yb, 110, c, inks, sun="left", night=(tod == "night"), lit=0.75)
        kit.house(img, x + 70, yb, 40, c, inks, sun="left", night=(tod == "night"), lit=0.75)
# forests
yb = 1000
img.paste((110, 140, 80), (0, 760, W, 1060))
sp = ["spruce", "larch", "pine", "cedar", "broadleaf", "cherry", "maple", "tropical", "palm", "acacia", "cypress", "birch"]
for i, s in enumerate(sp):
    key = {"cypress": "forest_cedar", "birch": "forest_broadleaf", "palm": "forest_tropical"}.get(s, "forest_" + s)
    ramp = P.RAMPS["noon"].get(key, P.RAMPS["noon"]["forest_spruce"])
    x0 = i * W / len(sp) + 10
    forests.stand(img, x0, x0 + W / len(sp) - 20, lambda x: 860, lambda x: 1040, s, ramp, sun="left",
                  tree_h=18, seed=i, gullies=1)
# settlement
img.paste((96, 140, 70), (0, 1100, W, H))
inks = P.culture_inks("alpine", "noon")
settle.grow(img, lambda x: 1500 + 40 * np.sin(x / 300), 0.05, 0.45, "alpine", inks, house_w=26, sun="left", seed=3,
            tree=("spruce", P.RAMPS["noon"]["forest_spruce"]), lane=P.RAMPS["noon"]["lane"][2],
            field=[P.RAMPS["noon"]["meadow_alpine"][2], P.RAMPS["noon"]["field_gold"][1]])
inks = P.culture_inks("nepali", "night")
settle.grow(img, lambda x: 1500 + 40 * np.sin(x / 300), 0.55, 0.95, "nepali", inks, house_w=22, sun="left", seed=4,
            tree=("pine", P.RAMPS["night"]["forest_pine"]), night=True)
img.resize((1280, 820), Image.LANCZOS).save(sys.argv[1])
if len(sys.argv) > 2:                                  # zoom strip: the Stadel granary next to a chalet
    z = Image.new("RGB", (800, 300), (120, 150, 90))
    ai = P.culture_inks("alpine", "noon")
    kit.house(z, 220, 260, 180, "alpine", ai, sun="left")
    kit.stadel(z, 520, 260, 150, ai, sun="left")
    kit.stadel(z, 700, 260, 60, ai, sun="left")
    z.save(sys.argv[2])
print("ok", sys.argv[1])
