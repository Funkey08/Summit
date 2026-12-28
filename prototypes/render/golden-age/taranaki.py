"""Taranaki Maunga, New Zealand, from the Stratford farmland (east), as a golden-age travel poster (NZ Railways /
Tourist Department posters of the 1930s).

Run: export GA_OUT=$NIGHT/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python taranaki.py
References: references/taranaki/notes.md + ref-1..6 (the symmetrical cone, Fanthams Peak / Panitahi as a shoulder on
the south (left) flank seen from the east, the circular national-park bush boundary, dairy pasture); _culture/notes.md
(dairy farms, woolsheds, carved pou, red tussock, flax, rimu/kahikatea bush, tui; colours: snow cone, tussock
gold-red, bush dark green, pasture emerald, sky blue).

Composition: summit at 60 %, the cone the hero with a calm cap (galib.snow_edge), the bush ring as one forest band at
its foot, then emerald paddocks cut by shelter belts, one dairy farm (homestead + red-roofed woolshed), a herd, and a
carved pou with harakeke (flax) framing the left foreground. Moving parts are marked (cloud, birds, smoke, lights).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

PEAK = "taranaki"
SX, SY = 960, 236
HZ = 700          # the plain's horizon under the cone


def top(x):
    """The cone traced from the farmland photos: a small flat crater top, concave flanks flaring into the plain,
    Fanthams Peak (Panitahi) as a shoulder low on the left flank."""
    d = abs(x - SX)
    d = max(0.0, d - 10)
    y = SY + 600 * (1 - math.exp(-d / 520.0)) + 0.00004 * d * d
    if x < SX:
        y -= 44 * math.exp(-((x - (SX - 300)) / 70.0) ** 2)
    return min(y, HZ + 10)


def snow_depth(x):
    return (20 + 96 * math.exp(-((x - SX) / 200.0) ** 2)) * max(0.0, 1 - (abs(x - SX) / 330.0) ** 3)


g.species("rimu", g.conifer, "conifer", w=0.30, tiers=4)
g.species("cabbage-tree", g.palm, "palm")

OVER = {
    "noon": dict(meadow=["#9cc860", "#74ac4c", "#548c40", "#3c6a36"], conifer=["#4a6a40", "#2e5034", "#20402e", "#163024"],
                 rock=["#8a8a9e", "#66687e", "#4a4c64", "#34364c"]),
    # designed night: moonlit snow brightest, the cone's andesite a mid blue, the paddocks a pale moonlit sea-green
    # (three steps), the bush ring and the near bank the darkest
    "night": dict(rock=["#4e5488", "#3a3f72", "#2c305e", "#20244c"],
                  meadow=["#4c6284", "#3e5276", "#324468", "#26365a"],
                  conifer=["#1c2248", "#141a3e", "#0e1434", "#0a0e2a"],
                  earth=["#24264c", "#1c1e42", "#16183a", "#101230"]),
    "dusk": dict(meadow=["#a8a060", "#86844e", "#646440", "#484a36"]),
}
OVER["dawn"] = OVER["dusk"]


def pou(s, P, x, y, h, night):
    """A carved pou whenua in poster shapes: a red-ochre post with two stacked figures -- a big head with paua-shell
    eyes in dark rings and an out-thrust tongue, hands on the belly drawn as dark chevrons, bent legs at the foot --
    a shade side toward the light's far side; no fine carving texture."""
    wood = "#8a2e22" if not night else "#3a2440"
    dark = "#3a1a16" if not night else "#140e24"
    paua = "#4aa89a" if not night else "#5a6aa0"
    w = h * 0.2
    L, R = x - w / 2, x + w / 2
    # the post with a rounded head-top and a narrow pointed crest
    s.p(g.path([(L, y), (R, y), (R, y - h * 0.82), (x + w * 0.42, y - h * 0.9), (x + w * 0.12, y - h * 0.94),
                (x, y - h), (x - w * 0.12, y - h * 0.94), (x - w * 0.42, y - h * 0.9), (L, y - h * 0.82)]), wood)
    s.p(g.path([(x + w * 0.18, y), (R, y), (R, y - h * 0.82), (x + w * 0.42, y - h * 0.9), (x + w * 0.18, y - h * 0.92)]),
        g.mix(wood, dark, 0.45))
    for (top, hs) in ((0.9, 1.0), (0.46, 0.8)):
        hy = y - h * top                     # the head's top
        er, pr = w * 0.15 * hs, w * 0.075 * hs
        ey = hy + w * 0.34 * hs
        for ex in (-1, 1):                   # eyes: a dark ring and a paua centre
            s.circle(x + ex * w * 0.22, ey, er, dark)
            s.circle(x + ex * w * 0.22, ey, pr, paua)
        my = ey + w * 0.38 * hs              # mouth: a wide dark figure-eight with the tongue out
        s.p(g.path([(x - w * 0.36 * hs, my), (x + w * 0.36 * hs, my), (x + w * 0.26 * hs, my + w * 0.18 * hs),
                    (x - w * 0.26 * hs, my + w * 0.18 * hs)]), dark)
        s.p(g.path([(x - w * 0.1 * hs, my + w * 0.1 * hs), (x + w * 0.1 * hs, my + w * 0.1 * hs),
                    (x + w * 0.06 * hs, my + w * 0.42 * hs), (x - w * 0.06 * hs, my + w * 0.42 * hs)]),
            "#c8402e" if not night else wood)
        by = my + w * 0.6 * hs               # hands on the belly: two dark chevrons meeting at the middle
        # c5: the figure's silhouette -- shoulders and elbows swell out past the post -- so the pou reads as carved
        # figures, not a post with faces painted on
        for ex in (-1, 1):
            col = wood if (ex < 0 or night) else g.mix(wood, dark, 0.45)
            s.p(g.smooth_path([(x + ex * w * 0.5, by - w * 0.32 * hs), (x + ex * w * 0.68, by - w * 0.12 * hs),
                               (x + ex * w * 0.7, by + w * 0.22 * hs), (x + ex * w * 0.5, by + w * 0.42 * hs)]), col)
        for ex in (-1, 1):
            s.p(g.path([(x + ex * w * 0.5, by), (x + ex * w * 0.06, by + w * 0.34 * hs), (x + ex * w * 0.06, by + w * 0.5 * hs),
                        (x + ex * w * 0.5, by + w * 0.18 * hs)]), dark)
    # bent legs at the foot: two dark notches
    for ex in (-1, 1):
        s.p(g.path([(x + ex * w * 0.5, y - h * 0.12), (x + ex * w * 0.12, y - h * 0.06), (x + ex * w * 0.12, y),
                    (x + ex * w * 0.3, y), (x + ex * w * 0.5, y - h * 0.05)]), dark)


def flax(s, P, x, y, h, seed):
    v = g.vary(seed)
    gg = v["g"]
    for k in range(v["lobes"] + 2):
        a = -1.1 + 2.2 * k / (v["lobes"] + 1) + gg.uniform(-0.12, 0.12)
        hh = h * v["k"] * gg.uniform(0.7, 1.0)
        tx, ty = x + math.sin(a) * hh * 0.6, y - math.cos(a) * hh
        s.p(g.path([(x - 4, y), (tx, ty), (x + 4, y)]), P.ink("conifer", 1 + (k % 2)))
    if not P.night:
        s.p(g.path([(x + 2, y - h * 0.5), (x + 4, y - h * 1.25), (x + 6, y - h * 0.5)]), P.ink("wood", 2))
        s.circle(x + 4, y - h * 1.25, 4, "#b8402e")


def build(mode, W, H):
    P = g.palette(mode, **OVER[mode])
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    night = P.night
    g.sky(s, P, horizon=HZ)
    if night:
        g.night_sky(s, P, seed=11, n=200, ymax=520, moon_xy=(SX - 380, 170),
                    avoid=lambda x, y: math.hypot(x - (SX - 380), y - 170) < 90)
    else:
        g.cloud(s, P, 1360, 300, 260, 54, seed=4, name="cloud", light=lt)
    # far: the Pouākai range low on the right, hazy
    far = [(x, HZ - 40 - 50 * math.exp(-((x - 1420) / 160.0) ** 2) + 6 * math.sin(x / 70.0)) for x in range(1100, 1620, 20)]
    s.p(g.path([(1100, HZ + 10)] + far + [(1620, HZ + 10)]), P.ink("far", 1))
    # the hero cone
    sky_line = [(x, top(x)) for x in range(-10, 1621, 4)]
    hero = sky_line + [(1620, HZ + 30), (-10, HZ + 30)]
    g.rock_face(s, hero, P.ink("rock", 1), P.ink("rock", 2), faces=[
        [(SX + 6, SY + 2), (SX + 230, HZ + 30), (SX + 60, HZ + 30), (SX + 20, SY + 160)],
        [(SX - 300, top(SX - 300)), (SX - 250, HZ + 30), (SX - 420, HZ + 30)]] if lt > 0 else [
        [(SX - 6, SY + 2), (SX - 230, HZ + 30), (SX - 60, HZ + 30), (SX - 20, SY + 160)],
        [(SX + 120, top(SX + 120) + 4), (SX + 330, HZ + 30), (SX + 200, HZ + 30)]])
    cap = g.snow_edge(s, lambda x: top(x) - 1, SX - 330, SX + 330, snow_depth, P.ink("snow", 0), seed=3)
    cid = s.clip(g.path(cap))
    s.add(f'<g clip-path="url(#{cid})">')
    if lt < 0:
        s.p(g.path([(SX + 4, SY), (SX + 420, HZ), (SX + 150, HZ), (SX + 40, SY + 120)]), P.ink("snow", 2))
    else:
        s.p(g.path([(SX - 4, SY), (SX - 420, HZ), (SX - 150, HZ), (SX - 40, SY + 120)]), P.ink("snow", 2))
    s.add("</g>")
    # the bush ring: rimu/kahikatea and kamahi as one dark band round the cone's foot (the park boundary)
    g.forest_band(s, P, -10, 1620, lambda x: 612 + 0.00012 * (x - SX) ** 2, lambda x: HZ + 40, seed=7, step=1,
                  light=lt, ramp="conifer", gullies=3, name=None)
    # paddocks: emerald fields in perspective bands, shelter belts as dark strips of varied length
    # c5: at night the bands step DOWN toward the viewer (far moonlit, near dark), so depth reads by value
    steps = [(1, 0, 1), (0, 1, 2)][1 if night else 0]
    for k, (y0, step) in enumerate(zip([HZ - 4, 760, 840], steps)):
        s.p(g.path([(-10, y0 + 6 * math.sin(k)), (1620, y0 - 4), (1620, 1040), (-10, 1040)]), P.ink("meadow", step))
    belts = [(-10, 380, 712, 20), (620, 940, 720, 18), (120, 560, 790, 30)]  # few, tall macrocarpa shelter belts
    for (xa, xb, y, h) in belts:
        pts = g.stand_edge(xa, xb, lambda x, y=y: y, int(xa + y), height=(h * 0.8, h * 1.6), width=(10, 16),
                           group=(3, 8), gap=(6, 24))
        s.p(g.path(pts + [(xb, y + 4), (xa, y + 4)]), P.ink("conifer", 2))
    # the dairy farm: homestead (hip roof, verandah) and the red-roofed woolshed, cabbage trees beside them
    lights = []
    g.house(s, P, 1130, 812, 70, 30, culture="homestead", seed=2, light=lt)
    g.house(s, P, 1240, 820, 110, 34, roof="gable", wall="wood", roofk="roof", pitch=0.3, eave=0.06, side=0.4, wins=1,
            door=True, seed=3, light=lt)
    if night:
        lights += [(1150, 800), (1175, 800)]
    for (x, y, h, sd) in [(1100, 818, 70, 1), (1380, 826, 60, 2)]:
        g.tree(s, P, "cabbage-tree", x, y, h, seed=sd)
    if not night:
        g.smoke(s, P, 1150, 770, h=40, seed=2, name="smoke")
    # the herd on the near paddock (Friesians as one silhouette each, lit back)
    for k, (x, y, f) in enumerate([(700, 890, 1), (760, 900, -1), (830, 884, 1), (520, 906, -1)]):
        g.quadruped(s, P, x, y, 26, P.ink("slate", 3), "cow", facing=f, lit=P.ink("wall", 0))
    # near bank: red tussock and flax, the pou standing over it at the left
    near = [(x, 950 + 22 * math.sin(x / 140.0)) for x in range(-10, 1630, 20)]
    s.p(g.path(near + [(1620, 1040), (-10, 1040)]), P.ink("earth", 2))
    s.p(g.path([(x, y + 26) for x, y in near] + [(1620, 1040), (-10, 1040)]), P.ink("earth", 3))
    pou(s, P, 230, 990, 230, night)
    for k, (x, h) in enumerate([(150, 90), (320, 110), (1480, 120)]):
        flax(s, P, x, 980, h, seed=k + 5)
    g.birds(s, P, [(1180, 240), (1212, 228), (1236, 250)], name="tui")
    if night:
        with g.mark(s, "lamps", "lights"):
            for (x, y) in lights:
                g.lamp(s, P, x, y, r=3)
            g.lamp(s, P, 1300, 806, r=3)
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night", "dusk"), wall_mode="noon", out=os.environ["GA_OUT"], layers=True)
