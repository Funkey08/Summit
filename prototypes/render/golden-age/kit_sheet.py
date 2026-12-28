"""Golden-age kit sheet: every galib culture house, landmark, tree species, animal and prop on one poster strip, at
noon and night, so builders can see the kit before using it (and the style keeper can check it after changes).

    nice uv run --with numpy --with pillow --with skia-python python kit_sheet.py [out_dir]
Writes <out_dir>/golden-age-kit-noon.png and -night.png (default $NIGHT/media).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "/Users/fmava/overnight-runs/summit/nights/2026-12-28/media"


def build(mode, W, H):
    P = g.palette(mode)
    s = g.Svg(W, H)
    g.sky(s, P, horizon=H)
    if P.night:
        g.night_sky(s, P, seed=3, n=80, ymax=200, moon_xy=(1450, 90))
    # row 1: culture houses on a meadow strip
    s.rect(0, 300, W, 30, P.ink("meadow", 1))
    x = 20
    for name in g.CULTURES:
        g.building(s, P, name, x, 300, 44, seed=len(name))
        x += 78
    # row 1b (c3): cliff_face (unequal facets), snow_edge (calm lobes), tussocks by habit (seeded, never stamps)
    g.cliff_face(s, lambda x: 380 + 30 * math.sin(x / 60.0) - 0.08 * x, 20, 420, 545, P.body("rock"), P.shade("rock"),
                 seed=3)
    cone = lambda x: 360 + abs(x - 610) * 0.75
    s.p(g.path([(460, 545)] + [(x, cone(x)) for x in range(460, 761, 4)] + [(760, 545)]), P.body("rock"))
    g.snow_edge(s, cone, 480, 740, lambda x: 40 + 0.3 * abs(x - 610), P.lit("snow"), seed=5)
    for k, hab in enumerate(["puna", "alpine", "tropic", "heath"] * 3):
        g.tussock(s, 820 + k * 62, 545, 40, P.ink("meadow", 0), P.ink("meadow", 2), seed=k, culture=hab)
    # row 2: landmarks + far town + cable car
    s.rect(0, 560, W, 40, P.ink("meadow", 2))
    g.church(s, P, 30, 560, 70, "alpine")
    g.church(s, P, 150, 560, 70, "armenian")
    g.church(s, P, 270, 560, 70, "british")
    g.church(s, P, 390, 560, 50, "andean")
    g.gompa(s, P, 480, 560, 90)
    g.chorten(s, P, 640, 560, 70)
    g.stupa(s, P, 740, 560, 90)
    g.pagoda(s, P, 830, 560, 60)
    g.meru(s, P, 930, 560, 50)
    g.far_town(s, P, 1020, 1300, 560, 26, seed=4)
    g.cable_car(s, P, (1320, 560), (1580, 380), cabins=(0.4,), cabin=14)
    # row 3: trees by species, animals, people, props, water
    s.rect(0, 820, W, 205, P.ink("meadow", 2))
    x = 30
    for k, sp in enumerate(["spruce", "fir", "larch", "cedar", "oak", "maple", "birch"]):
        g.tree(s, P, sp, x, 820, 90, seed=k)
        x += 70
    g.palm(s, x, 820, 110, P.ink("palm", 0), P.ink("palm", 2), P.body("wood"), seed=1)
    g.acacia(s, x + 120, 820, 70, P.ink("broadleaf", 0), P.ink("broadleaf", 2), P.deep("wood"), seed=2)
    g.bare_tree(s, x + 230, 820, 80, P.deep("wood"), seed=3)
    x += 300
    for k, kind in enumerate(["yak", "cow", "sheep", "llama", "goat", "ibex", "horse"]):
        g.quadruped(s, P, x + k * 60, 820, 22, P.deep("earth"), kind, lit=P.ink("earth", 1))
    x += 6 * 70
    g.person(s, P, x, 820, 36)
    g.flag(s, P, x + 40, 820, 90, ["#2a4aa8", "#ffffff", "#d22a2a"])
    g.prayer_flags(s, P, (x + 90, 740), (x + 200, 760))
    g.smoke(s, P, x + 230, 790)
    g.sea(s, P, 900, 1025)
    g.train(s, P, 40, 890, cars=3)
    g.boat(s, P, 700, 980, 60, sail="#f6ecd6")
    g.glints(s, P, 1100, 905, 1020, 40, 160, seed=2)
    if P.night:
        g.moon_glitter(s, P, 1250, 905, 1020, seed=4)
        g.lamp(s, P, 1400, 800)
        g.headlamps(s, P, [(1450, 760), (1470, 744)])
    return s.text()


if __name__ == "__main__":
    for mode in ("noon", "night"):
        g.rasterise(build(mode, 1600, 1025), 1600, 1025, 1600, 1025, f"{OUT}/golden-age-kit-{mode}.png")
        print(f"{OUT}/golden-age-kit-{mode}.png")
