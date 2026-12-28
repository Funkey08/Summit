"""Poster detail kit sheet (g-details-a): every kit_posters.py element on one strip, noon and night, at 2x, so
builders porting the kit to other mountains can see it first.

    nice uv run --with numpy --with pillow --with skia-python python kit_posters_sheet.py <out_dir>
Writes <out_dir>/g-details-a-kit-noon.png and -night.png (pass the run's media dir; there is no default).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import kit_posters as kp  # noqa: E402
from poster import Svg, path, rasterise  # noqa: E402


def build(mode, W=1600, H=520):
    K = kp.INKS[mode]
    L = 1 if mode == "night" else -1
    s = Svg(W, H)
    s.rect(0, 0, W, H, "#9ec3e6" if mode != "night" else "#1a1d55")
    gd = path([(0, 400), (W, 400), (W, H), (0, H)])
    s.p(gd, K["turf"][1])
    kp.crayon(s, gd, (0, 395, W, H), K["turf"][0], 1, step=12, ln=(16, 30), slope=0.07, density=0.6)
    kp.stone_pine(s, 90, 420, 300, K, 2, L)
    for i, (x, h) in enumerate([(250, 120), (320, 90)]):
        kp.tiered_conifer(s, x, 410, h, K["larch"], K["trunk"], 10 + i, L)
    kp.stand(s, 380, 560, lambda x: 405, (16, 26), K["spruce"], K["trunk"], 3, L, gaps=[(450, 466)])
    kp.chalet(s, 600, 410, 60, K, 4, L, mode == "night", 2, [], [])
    kp.chalet(s, 760, 410, 34, K, 5, L, mode == "night", 2, [], [])
    kp.stadel(s, 860, 410, 34, K, 6, L)
    kp.church_z(s, 960, 410, 54, K, 7, L, mode == "night", [])
    kp.rock(s, 1210, 430, 110, 56, K, 8, L, cracks=3)
    kp.rock(s, 1310, 430, 50, 24, K, 9, L)
    kp.cairn(s, 1380, 430, 50, K, 10, L)
    kp.hummock(s, 1460, 470, 90, 14, K["turf"], "#3e4452", 11, L)
    kp.stone_wall(s, 1140, 1320, lambda x: 470, 7, K, 12)
    kp.rail_fence(s, [(1340, 480), (1370, 479), (1400, 478), (1430, 477)], K, L, h=16)
    kp.path_ribbon(s, [(560, 520), (640, 470), (700, 440)], 24, 8, K["earth"][2])
    kp.flowers(s, 1520, 440, 80, 14, [K["flowers"][1], K["flowers"][3]], 13, n=10)
    kp.hiker(s, 1540, 500, 60, "#c8302a", "#8e2426", "#2e2a2a", "#e8c09a", 14, 1, L, "#6a5a3a", "#3a3a40")
    kp.plume(s, 620, 300, 60, "#f4f1ea", "#c9cfda", 15)
    kp.sedge_row(s, 0, 300, lambda x: 500, K["turf"], 16, L)
    return s.text()


if __name__ == "__main__":
    out = sys.argv[1]
    for mode in ("noon", "night"):
        p = rasterise(build(mode), 1600, 520, 1600, 520, f"{out}/g-details-a-kit-{mode}.png")
        print(p)
