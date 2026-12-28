"""TEMPLATE: a new golden-age mountain on galib + STYLE.md. Copy to <peak_id>.py and work through the steps.

Run (ALWAYS export GA_OUT first; never write into an older night):
    export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age
    nice uv run --with numpy --with pillow --with skia-python python <peak>.py
    nice uv run --with numpy --with pillow --with scipy python check.py $GA_OUT/<peak>-h*-app.png
Outputs: <peak>-h12.00-app.png + @2x, <peak>-h21.00-app.png + @2x, wallpaper/<peak>.png (STYLE.md 1).

Design frame: 1600 wide x 1025 tall (app view; x0.8 = app px). Wallpaper view 1600x1000. Every y below is design
units. Grain: no land shape under galib.GRAIN_D (6.25 units = 5 app px), no accent under galib.ACCENT_D.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

PEAK = "template"           # the app id (file names use it): e.g. "aconcagua"
DATA_ID = "mont-blanc"      # extension/data/mountains/<id>.json (usually == PEAK)

# ---- STEP 1. Viewpoint and skyline. Read references/<peak>/notes.md and every ref photo. Take the data ridge
# (far -> near layers, 401 samples over 1600 units) as the start, then CORRECT it against the viewpoint photo: a
# skyline hand-traced from the photo (ref px mapped by the summit point + one scale) beats tuning the data.
# Put the summit at 55-70 % of the width; the mountain is the hero (never small: bring the foreground up and
# nearer, or scale the ridge about its summit by ONE factor in x and y -- never stretch y alone).
D = g.load_peak(DATA_ID)
HERO = D["layers"][2]["ridge"]          # pick the hero layer by looking at the data
SI = min(range(len(HERO)), key=lambda i: HERO[i])
K = 1.0                                  # scale about the summit (x and y together)
SX, SY = SI * 4.0, HERO[SI]
HERO_Y = g.ridge_fn(HERO)                # interpolated: never sample a ridge with a rounded index
# a hand-traced profile in design units overrides the data where the photo disagrees (None = use the data)
PROFILE = None                           # e.g. [(600, 420), (820, 190), (980, 300), ...]


def top(x):
    """The hero's skyline y at design x."""
    if PROFILE:
        for (xa, ya), (xb, yb) in zip(PROFILE, PROFILE[1:]):
            if xa <= x <= xb:
                t = (x - xa) / (xb - xa)
                return ya + (yb - ya) * (0.5 - 0.5 * math.cos(math.pi * t))
        return PROFILE[0][1] if x < PROFILE[0][0] else PROFILE[-1][1]
    xs = SX + (x - SX) / K
    return SY + (HERO_Y(xs) - SY) * K + 40   # +40: the data frame is 900 tall, the app view 1025


# ---- STEP 2. Snow by the climb's season (notes.md: when is it climbed? what does the photo show then?).
# A calm cap hung from the skyline; lower edge in blunt tongues, never icicles, never a ruled band.
def snow_depth(x):
    return 18 + 110 * math.exp(-((x - SX) / 220.0) ** 2)


# ---- STEP 3. Vegetation by altitude: which species at which band (culture notes: a pine in Canada is not the pine
# in Japan). Register the place's own species once; the far band carries silhouettes only, the middle band stands,
# the near band individual plants.
g.species("local-conifer", g.conifer, "conifer", w=0.27, tiers=0)

# ---- STEP 4. Culture: the buildings (galib.CULTURES or your own culture_kit), the landmark, the animals, transport,
# flag colours. 2-4 settlement clusters (none if wild), ONE hero landmark, 3-6 kinds of life (STYLE.md 13).
CULTURE = "alpine_chalet"
FLAG = ["#2a4aa8", "#ffffff", "#d22a2a"]   # vertical stripes; real colours, flat, no emoji


# ---- STEP 5. Palettes: start from the base ramps and hue-shift toward the photos. Same keys every hour.
OVER = {"noon": dict(), "night": dict(), "dawn": dict(), "dusk": dict()}


def build(mode, W, H):
    P = g.palette(mode, **OVER[mode])
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    sky_mark = s.mark()                    # mark BEFORE the sky if a lake should mirror the sky too
    g.sky(s, P, horizon=760)
    # ---- sky objects: night = own palette, moon on the lit side, stars outside the title box (STYLE.md 10)
    if P.night:
        g.night_sky(s, P, seed=11, n=200, ymax=520, moon_xy=(SX - 260, 150),
                    avoid=lambda x, y: math.hypot(x - (SX - 260), y - 150) < 90)
    # ---- far band: silhouettes only, light and low-contrast (STYLE.md 5)
    far = [(x, 560 + 30 * math.sin(x / 210.0)) for x in range(-10, 1620, 40)]
    s.p(g.path(far + [(1620, 1030), (-10, 1030)]), P.ink("far", 1))
    # ---- the hero: rock body, lit/shade facets, the snow cap, its shade planes (most contrast, purest white)
    sky_line = [(x, top(x)) for x in range(-10, 1620, 4)]
    hero = sky_line + [(1620, 760), (-10, 760)]
    g.rock_face(s, hero, P.ink("rock", 1), P.ink("rock", 2), faces=[
        [(SX, SY), (SX + 400, 760), (SX + 120, 760)]])        # hand-traced from the photo, feet hidden lower
    cap = g.snow_cap(s, top, SX - 420, SX + 420, snow_depth, P.ink("snow", 0), seed=3)
    cid = s.clip(g.path(cap))
    s.add(f'<g clip-path="url(#{cid})">')
    s.p(g.path([(SX, SY), (SX + 420, 760), (SX + 140, 760)] if lt < 0 else [(SX, SY), (SX - 420, 760), (SX - 140, 760)]),
        P.ink("snow", 2))
    s.add("</g>")
    # ---- motion: a cloud belt below the summit (marked; edge to edge, its body hidden behind the next land)
    g.belt(s, P, 640, h=40, seed=5, light=lt, fill_to=700, name="valley-belt")
    # ---- middle band: forest stands with lit/shade sides, gullies, clearings
    g.forest_band(s, P, -10, 1620, lambda x: 690 + 20 * math.sin(x / 190.0), lambda x: 1030, seed=7, step=1,
                  light=lt)
    # ---- a settlement grown on tiers (lanes first, trees behind, clusters of 2-5, thinning to lone roofs)
    lights = g.settlement(s, P, CULTURE, [dict(y=780, x0=200, x1=700, w=16, n=12),
                                          dict(y=800, x0=260, x1=640, w=19, n=7)], seed=9, tree_kind="local-conifer",
                          landmark=lambda s_, P_: g.church(s_, P_, 470, 800, 34, "alpine"))
    # ---- near band: dark, high contrast, individual plants, stones, people (bigger than true is allowed)
    near = [(x, 880 - 0.06 * x + 8 * math.sin(x / 60.0)) for x in range(-10, 1620, 20)]
    s.p(g.path(near + [(1620, 1030), (-10, 1030)]), P.ink("meadow", 2))
    for k, x in enumerate((140, 260, 1280, 1440)):
        g.boulder(s, x, 900 - 0.06 * x + 30, 16, P.ink("stone", 0), P.ink("stone", 2), seed=k, light=lt)
    g.person(s, P, 900, 846, 34, light=lt)
    g.quadruped(s, P, 1120, 842, 22, P.deep("earth"), "cow", facing=-1, lit=P.ink("earth", 1))
    g.flag(s, P, 1360, 836, 90, FLAG, vertical=True, name="flag")
    g.birds(s, P, [(1180, 260), (1210, 248), (1236, 266)])
    # ---- night lights: 60-80 % of windows lit (settlement does it), lamps, headlamps where the climb is at night
    if P.night:
        with g.mark(s, "lamps", "lights"):
            for x in (300, 420, 560):
                g.lamp(s, P, x, 772)
        g.headlamps(s, P, [(SX + 60, SY + 120), (SX + 90, SY + 170)])
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    out = os.environ["GA_OUT"]
    if PEAK == "template":
        out = "/Users/fmava/.hermes/cache/scratch/G-1/template"   # the template never writes into the night
    g.render_set(build, PEAK, hours=("noon", "night"), wall_mode="noon", out=out, layers=True)
