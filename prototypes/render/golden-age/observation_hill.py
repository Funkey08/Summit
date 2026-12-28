"""Observation Hill (Ob Hill), Ross Island, Antarctica, from Hut Point Ridge above McMurdo Station, as a golden-age
travel poster.

Run: export GA_OUT=$NIGHT/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python observation_hill.py
References: references/observation-hill/notes.md + ref-1 (the viewpoint: a straight-flanked dark cinder cone with a
slightly rounded top, a long shoulder to the right, white fuel tanks on terraces at its foot, the station's boxy
sheds and container yards in front, the flat white ice shelf to a very low horizon), ref-2/3 (tan and green sheds),
ref-4 (tanks with people), ref-5 (late-summer: the cone nearly bare and black, snow only in gullies);
_culture/notes.md (Scott's jarrah cross on the summit, orange/red vehicles, Weddell seals, Adelie penguins, Erebus
with its plume, Scott Base's green huts, skuas; colours: black scoria, white snow, ice blue, USAP red parkas).

Late December: the hill keeps snow only in lee streaks and hollows. Noon: sun high in the north behind the viewer,
deep clean polar blue. "Night" (21:00) is the midnight sun: low gold light from the west behind-left, long blue
shadows, a pale gold-rose horizon -- never darkness, no stars, no moon (the palette is built on galib's dusk ramps).
Poetic licence (noted): Erebus (really behind the viewer) stands low on the far left with its plume, and Scott Base's
green huts sit on the right shore by the sea ice, so both read in one poster.
Moving parts are marked: plume (smoke), skuas (birds), flag, hagglunds (trains), glints, people.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

PEAK = "observation-hill"
SX, SY = 990, 258          # summit (62 %)
FOOT = 700                 # the cone's foot behind the tank terraces
HZ = 640                   # the ice shelf's horizon

# hand-traced from ref-1 (summit at 57 % there; scaled about the summit): straight flanks, a slightly rounded top,
# a long shoulder on the right running out to the ice shelf
PROFILE = [(250, FOOT + 10), (430, 600), (640, 452), (850, 330), (950, 272), (978, 260), (1004, 259), (1036, 270),
           (1130, 330), (1250, 420), (1330, 470), (1420, 500), (1520, 540), (1620, 590)]


def top(x):
    for (xa, ya), (xb, yb) in zip(PROFILE, PROFILE[1:]):
        if xa <= x <= xb:
            t = (x - xa) / (xb - xa)
            return ya + (yb - ya) * t
    return PROFILE[0][1] if x < PROFILE[0][0] else PROFILE[-1][1]


NOON = dict(
    sky=["#2a5a9e", "#4a7cc0", "#7aa4d8", "#b4cce8"],
    rock=["#6e625e", "#4c4240", "#383030", "#282222"],          # charcoal-brown scoria
    snow=["#f8fbff", "#dce8f6", "#b4c8e4", "#8aa4cc"],
    ice=["#eef4fc", "#cddcf0", "#a8bedc"],
    far=["#c8d6ec", "#b0c2e0", "#98aed4"],
    earth=["#5a5250", "#463e3c", "#342e2e", "#242020"],          # gravel roads and pads
    wall=["#d8bc8a", "#b89a6c", "#8a7050", "#5e4a36"],           # tan sheds
    hut=["#6a9a5a", "#4e7c44", "#3a6034", "#284426"],            # Scott Base green
    roof=["#8a8f98", "#6a707a", "#4e5460", "#383c46"],
    tin=["#5a7ca0", "#46648a", "#344c6e", "#243652"],            # blue-grey cladding
)
NIGHT = dict(            # the midnight sun at 21:00, on the dusk base
    sky=["#24407e", "#4a64a0", "#9a9cc0", "#f0c8a4"],
    rock=["#8a5e4a", "#4e3a3c", "#3a2c32", "#2a2028"],           # lit flank warm umber, shade plum
    snow=["#fff0dc", "#f4c8b0", "#a8a4cc", "#7a7aac"],
    ice=["#f8e4d0", "#c8acb8", "#9a9ac4"],
    far=["#f8e4d0", "#c8acb8", "#a8a4cc"],
    earth=["#5a4446", "#44363a", "#32282e", "#221c22"],
    wall=["#e8b47a", "#b4825c", "#7a5444", "#4e3632"],
    hut=["#7a9a5a", "#3c5036", "#3c5036", "#28382a"],
    roof=["#a08c88", "#76686c", "#54485a", "#3a3244"],
    tin=["#7a7aa0", "#5a5a84", "#42426a", "#2e2e50"],
    light="left",
)
NOON["light"] = "left"
# the midnight sun keeps fewer inks (STYLE.md night budget): blue sheds share the tan wall ramp
NIGHT["tin"] = NIGHT["wall"]


def pal(mode):
    if mode == "night":
        return g.palette("dusk", **NIGHT)
    return g.palette(mode, **NOON)


def tank(s, P, x, y, w, h):
    """A squat white fuel tank: lit drum, shade side, a pale lid ellipse (no rim line: it broke into slivers)."""
    s.rect(x - w / 2, y - h, w, h, P.ink("snow", 1))
    s.p(g.path([(x + w * 0.18, y - h), (x + w / 2, y - h), (x + w / 2, y), (x + w * 0.18, y)]), P.ink("snow", 2))
    s.add(f'<ellipse cx="{x:.1f}" cy="{y - h:.1f}" rx="{w / 2:.1f}" ry="{w * 0.12:.1f}" fill="{P.ink("snow", 0)}"/>')
    s.add(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{w / 2:.1f}" ry="{w * 0.12:.1f}" fill="{P.ink("snow", 2)}"/>')


def shed(s, P, x, y, w, h, wall, seed, roof="roof"):
    """A McMurdo shed: a long flat-faced box with a very low gable, small square windows in rows."""
    return g.house(s, P, x, y, w, h, roof="gable", wall=wall, roofk=roof, pitch=0.10, eave=0.02, side=0.18,
                   wins=max(1, int(w / 70)), door=True, seed=seed, light=-1)


def containers(s, x0, y, n, rng, cols):
    """A yard row of shipping containers: coloured blocks with a darker end."""
    x = x0
    for k in range(n):
        w = rng.choice((13, 15, 22, 27))
        c = rng.choice(cols)
        s.rect(x, y - 10, w, 10, c)
        x += w + rng.choice((0, 0, 8))


def hagglunds(s, P, x, y, sc, body, night):
    """A Hagglunds BV206 (nose to the left): two boxy cabs on rubber tracks with rounded ends, joined by the
    articulation; each cab has a lit upper body and a shaded lower band, the front cab a raked windscreen, the
    rear one a roof rack; windows as one dark strip."""
    dark = P.deep("rock")
    shade = g.mix(body, "#000000", 0.28) if not night else P.ink("wall", 2)
    glass = "#2a3448" if not night else P.ink("rock", 2)
    for i, (dx, L, hh) in enumerate(((0, 34, 17), (38, 28, 15))):
        x0 = x + dx * sc
        r = 3.5 * sc
        # the track: one band with rounded ends
        s.p(f"M{x0 + r:.1f},{y - 7 * sc:.1f} L{x0 + L * sc - r:.1f},{y - 7 * sc:.1f} "
            f"A{r:.1f},{r:.1f} 0 0 1 {x0 + L * sc - r:.1f},{y:.1f} L{x0 + r:.1f},{y:.1f} "
            f"A{r:.1f},{r:.1f} 0 0 1 {x0 + r:.1f},{y - 7 * sc:.1f} Z", dark)
        top = y - (7 + hh) * sc
        nose = 6 if i == 0 else 2
        s.p(g.path([(x0 + 1 * sc, y - 7 * sc), (x0 + (L - 1) * sc, y - 7 * sc), (x0 + (L - 1) * sc, top),
                    (x0 + nose * sc, top), (x0 + 1 * sc, y - (7 + hh * 0.45) * sc)]), body)
        s.rect(x0 + 1 * sc, y - 12 * sc, (L - 2) * sc, 5 * sc, shade)
        # windows: a raked windscreen on the front cab, a straight strip on the rear
        wy = top + 2.5 * sc
        if i == 0:
            s.p(g.path([(x0 + (nose + 1.2) * sc, wy), (x0 + (L - 4) * sc, wy), (x0 + (L - 4) * sc, wy + 5 * sc),
                        (x0 + (nose - 1.6) * sc, wy + 5 * sc)]), glass)
        else:
            s.rect(x0 + 4 * sc, wy, (L - 8) * sc, 5 * sc, glass)
            s.rect(x0 + 3 * sc, top - 3 * sc, (L - 6) * sc, 3 * sc, dark)    # roof rack
    s.rect(x + 34 * sc, y - 12 * sc, 4 * sc, 3.5 * sc, dark)                  # articulation


def penguin(s, P, x, y, h, facing=1, night=False):
    """An Adelie penguin: black back, white front on the viewer side, white eye ring as one accent."""
    back = "#1e2230" if not night else P.ink("rock", 3)
    front = P.ink("snow", 0)
    w = h * 0.42
    s.p(g.path([(x - w / 2, y), (x - w * 0.55, y - h * 0.55), (x - w * 0.25, y - h * 0.9), (x + w * 0.1, y - h),
                (x + w * 0.45, y - h * 0.82), (x + w * 0.5, y - h * 0.4), (x + w / 2, y)]), back)
    s.p(g.path([(x - w * 0.1 * facing, y), (x - w * 0.02 * facing, y - h * 0.6), (x + w * 0.4 * facing, y - h * 0.58),
                (x + w * 0.46 * facing, y)]), front)
    s.p(g.path([(x + w * 0.4 * facing, y - h * 0.86), (x + w * 0.85 * facing, y - h * 0.8),
                (x + w * 0.4 * facing, y - h * 0.76)]), back)


def seal(s, P, x, y, L, facing=1, night=False):
    """A Weddell seal hauled out on the ice: a long grey slug, lit back, darker belly, flippers as small wedges."""
    body = "#5a6074" if not night else P.ink("rock", 1)
    lit = "#8a90a4" if not night else P.ink("rock", 0)
    f = facing
    pts = [(x - L / 2 * f, y), (x - L * 0.55 * f, y - L * 0.06), (x - L * 0.3 * f, y - L * 0.2),
           (x + L * 0.15 * f, y - L * 0.22), (x + L * 0.42 * f, y - L * 0.16), (x + L * 0.52 * f, y - L * 0.08),
           (x + L * 0.5 * f, y)]
    s.p(g.path(pts), body)
    s.p(g.path([(x - L * 0.3 * f, y - L * 0.2), (x + L * 0.15 * f, y - L * 0.22), (x + L * 0.42 * f, y - L * 0.16),
                (x + L * 0.1 * f, y - L * 0.14), (x - L * 0.25 * f, y - L * 0.13)]), lit)
    s.p(g.path([(x - L * 0.5 * f, y - L * 0.03), (x - L * 0.68 * f, y - L * 0.12), (x - L * 0.62 * f, y)]), body)


def build(mode, W, H):
    P = pal(mode)
    night = mode == "night"
    s = g.Svg(W, H)
    rng = random.Random(5)
    g.sky(s, P, horizon=HZ)
    # ---- far: the ice shelf's low horizon, White Island as a pale swell on the right; Erebus low on the left
    s.p(g.path([(-10, HZ)] + [(x, HZ - 8 - 10 * math.exp(-((x - 1480) / 90.0) ** 2)) for x in range(1100, 1630, 20)]
               + [(1620, HZ + 60), (-10, HZ + 60)]), P.ink("far", 0))
    # c5: Erebus's summit carries its crater as a flat-floored notch between two rims, and the shade facet starts at
    # the east rim and steps down the flank (a plain straight wedge read as a cut-out)
    def ere_y(x):
        return (HZ - 6 - 128 * math.exp(-((x - 300) / 190.0) ** 2) + 13 * math.exp(-((x - 300) / 20.0) ** 4)
                - 4 * math.exp(-((x - 330) / 10.0) ** 2) - 3 * math.exp(-((x - 268) / 10.0) ** 2))
    ere = [(x, ere_y(x)) for x in range(-10, 760, 4)]
    s.p(g.path(ere + [(760, HZ + 10), (-10, HZ + 10)]), P.ink("far", 1))
    s.p(g.path([(x, ere_y(x) - 0.5) for x in range(326, 541, 4)] +
               [(520, HZ - 4), (452, HZ - 6), (430, HZ - 26), (396, HZ - 40), (380, HZ - 66), (352, HZ - 84), (344, HZ - 108)]),
        P.ink("far", 2) if not night else P.ink("ice", 2))
    with g.mark(s, "plume", "smoke"):
        # a plume leaning right with the wind: one smooth tapered body with a few soft bulges on its upper edge
        up, lo = [], []
        for j in range(0, 41):
            t = j / 40
            x = 300 + 250 * t
            y = HZ - 134 - 92 * t + 14 * t * t
            r = 6 + 26 * t
            up.append((x, y - r * (1 + 0.22 * math.sin(t * 13))))
            lo.append((x, y + r * 0.5))
        s.p(g.path(up + lo[::-1]), P.ink("ice", 0) if night else g.mix(P.ink("far", 0), P.ink("snow", 0), 0.4))
    # ---- the ice shelf plain in front of the horizon, one blue sastrugi band
    s.p(g.path([(-10, HZ + 4), (1620, HZ + 2), (1620, 760), (-10, 760)]), P.ink("ice", 0))
    s.p(g.path([(-10, HZ + 22), (600, HZ + 18), (1620, HZ + 24), (1620, HZ + 32), (-10, HZ + 30)]), P.ink("ice", 1))
    # ---- the hero cone: scoria body, the lit north-west flank, a shaded east face, late-December snow streaks
    sky_line = [(x, top(x)) for x in range(240, 1621, 4)]
    hero = sky_line + [(1620, 760), (240, 760)]
    face = [(SX + 14, SY + 2), (SX + 150, SY + 80), (SX + 360, 760), (SX + 70, 760), (SX + 6, SY + 200)]
    g.rock_face(s, hero, P.ink("rock", 1), P.ink("rock", 2), faces=[face])
    cid = s.clip(g.path(hero))
    s.add(f'<g clip-path="url(#{cid})">')
    # lit west flank: one warm plane from the summit
    s.p(g.path([(SX - 10, SY), (SX - 30, SY + 40), (640, 520), (430, 660), (250, FOOT + 10)] + [(x, top(x) - 3) for x in range(250, int(SX - 10), 4)]),
        P.ink("rock", 0))
    # snow in the lee gullies and hollows: broad blunt patches, wide at the foot, never posts
    # gully shade: a few narrow darker wedges fanning down from below the summit (the ribbed scree of ref-1/5)
    for (xa, xb, w) in [(SX - 40, 700, 30), (SX - 20, 860, 26), (SX + 60, 1180, 34), (SX + 120, 1330, 30)]:
        ya = top(xa) + 50
        s.p(g.path([(xa, ya), (xb + w, 650), (xb - w, 650)]), P.ink("rock", 2 if xb < SX else 3))
    # c5 (ref-1): a few dark basalt crags break through the scoria near the top -- broad ledges whose top edge runs
    # with the flank (rooted in the slope, not pasted blocks), a thin lit lip on the upper edge (existing rock inks
    # only: the night is at its ink limit)
    for (ox, oy, L, t, d) in [(952, 300, 64, 24, -1), (1030, 300, 70, 22, 1), (900, 372, 56, 20, -1)]:
        sl = 0.72 if d < 0 else 0.6
        n = 6
        topE = [(ox + d * L * i / n, oy + sl * L * i / n + (2 if i % 2 else 0)) for i in range(n + 1)]
        botE = [(px - d * 4, py + t * (0.55 + 0.45 * math.sin(math.pi * i / n)) + (3 if i % 2 == 0 else 0))
                for i, (px, py) in enumerate(topE)]
        s.p(g.path(topE + botE[::-1]), P.ink("rock", 2 if d < 0 else 3))
        s.p(g.path(topE + [(px, py + 6) for px, py in topE][::-1]), P.ink("rock", 0 if d < 0 else 1))
    # the lower apron: old drift snow lying along the foot, rising in low rounded fans into the gully mouths
    # (drifts drawn as separate tongues read as white arches with rock pillars between them); c5: fans of uneven
    # height and width with small swells between, so the rim no longer reads as a regular wave
    fans = [(560, 16, 46), (700, 30, 76), (790, 12, 34), (870, 42, 54), (1010, 18, 40), (1170, 50, 92), (1286, 20, 36),
            (1350, 32, 60), (1480, 14, 52)]

    def apron(x):
        return (640 - 6 * math.sin(x / 130.0) - 3 * math.sin(x / 41.0 + 1.3) + 0.02 * abs(x - 900)
                - sum(hh * math.exp(-((x - c) / w) ** 2) for c, hh, w in fans))
    s.p(g.path([(240, 690)] + [(x, apron(x)) for x in range(300, 1621, 8)] + [(1620, 760), (240, 760)]), P.ink("snow", 1))
    s.add("</g>")
    # Scott's cross on the summit (jarrah, dark), bigger than true so it reads
    cx = SX - 2
    s.rect(cx - 3.2, SY - 32, 6.4, 34, P.ink("rock", 3) if night else "#2a1e1a")
    s.rect(cx - 11, SY - 24, 22, 6.4, P.ink("rock", 3) if night else "#2a1e1a")
    # ---- the fuel-tank farm on terraces at the cone's foot (white cylinders, the most eye-catching built thing)
    s.p(g.path([(380, 712), (1180, 700), (1190, 722), (370, 734)]), P.ink("earth", 1))
    for (x, y, w, h) in [(450, 712, 58, 28), (530, 716, 50, 26), (640, 708, 62, 30), (720, 714, 52, 26),
                         (830, 706, 66, 30), (915, 712, 56, 28), (1010, 704, 64, 30), (1100, 708, 52, 26)]:
        tank(s, P, x, y, w, h)
    # ---- the station: gravel ground, long sheds at two depths, container yards, the road
    s.p(g.path([(-10, 738), (600, 728), (1260, 736), (1620, 750), (1620, 1030), (-10, 1030)]), P.ink("earth", 0))
    s.p(g.path([(-10, 820), (500, 806), (900, 770), (980, 770), (700, 830), (-10, 850)]), P.ink("earth", 2))  # road
    lights = []
    cols = ["#c8402e", "#d8742a", "#e0b43a", "#3a62a0", "#c8402e", "#8a8f98"] if not night else ["#e86a3a"]
    for (x0, y, n) in [(170, 760, 16), (560, 752, 10), (720, 790, 12), (260, 800, 9)]:
        containers(s, x0 + 8, y - 10, n - 4, rng, cols)       # a second tier stacked behind (yards, ref-1)
        containers(s, x0, y, n, rng, cols)
    for (x, y, w, h, wall, sd) in [(40, 770, 150, 32, "wall", 1), (420, 776, 120, 30, "tin", 2), (980, 760, 170, 34, "wall", 3),
                                   (100, 842, 190, 44, "wall", 4), (560, 860, 150, 40, "tin", 5), (860, 840, 140, 42, "wall", 6)]:
        lights += shed(s, P, x, y, w, h, wall, sd) or []
    # Crary Lab: stepped tan blocks down the slope
    for k in range(3):
        g.house(s, P, 1180 + k * 56, 792 + k * 12, 60, 26, roof="shed", wall="wall", roofk="roof", pitch=0.08,
                eave=0.02, side=0.15, wins=2, door=False, seed=10 + k, light=-1)
    # utility poles and the pipeline along the road
    for x in (330, 520, 700):
        y = 812 - (x - 330) * 0.05
        s.rect(x, y - 52, 5, 52, P.deep("rock"))
        s.rect(x - 9, y - 50, 23, 5, P.deep("rock"))
    s.p(g.path([(-10, 858), (980, 772), (984, 781), (-10, 868)]), P.ink("roof", 1))
    # ---- right: the shore down to the sea ice of Winter Quarters Bay, Scott Base's green huts on it
    s.p(g.path([(1120, 880), (1320, 846), (1620, 836), (1620, 852), (1330, 866), (1140, 898)]), P.ink("ice", 2))
    for (x, y, w, h, sd) in [(1330, 846, 70, 26, 21), (1410, 842, 90, 30, 22), (1510, 840, 60, 24, 23)]:
        lights += g.house(s, P, x, y, w, h, roof="gable", wall="hut", roofk="hut", pitch=0.22, eave=0.04, side=0.3,
                          wins=1, door=True, seed=sd, light=-1) or []
    g.flag(s, P, 1500, 840 - 24, 46, ["#1a2a6a", "#1a2a6a", "#1a2a6a"], vertical=True, name="flag-nz-pole")
    # ---- the Hagglunds on the road, people in red parkas
    with g.mark(s, "hagglunds", "trains"):
        hagglunds(s, P, 150, 908, 2.2, "#d8402a" if not night else "#e86a3a", night)
    with g.mark(s, "people", "people"):
        for (x, y, h) in [(420, 838, 36), (452, 834, 34), (950, 870, 36)]:
            g.person(s, P, x, y, h, coat="#d8342a", pack=False, light=-1)
    # ---- near: the dark scoria of Hut Point Ridge (calm foot), angular basalt blocks, drift in a hollow
    near = [(x, 930 - 0.05 * x + 10 * math.sin(x / 120.0)) for x in range(-10, 1110, 20)] + [(1090, 1030)]
    s.p(g.path(near + [(-10, 1030)]), P.ink("rock", 2))
    # angular basalt blocks (ref notes: dark lava, never rounded pale boulders): a shade body and a lit top facet
    for (x, y, w, h, sd) in [(40, 1000, 130, 90, 1), (190, 1010, 70, 40, 2), (880, 940, 80, 44, 3), (1000, 975, 110, 70, 4)]:
        q = random.Random(sd)
        body = [(x - w / 2, y), (x - w * 0.45, y - h * q.uniform(0.55, 0.7)), (x - w * 0.12, y - h),
                (x + w * 0.3, y - h * q.uniform(0.8, 0.95)), (x + w / 2, y - h * 0.35), (x + w * 0.48, y)]
        s.p(g.path(body), P.ink("rock", 3))
        s.p(g.path([body[1], body[2], body[3], (x + w * 0.05, y - h * 0.55)]), P.ink("rock", 1))
    # the McMurdo signpost on the ridge: a pole with flat arrow boards pointing to the world (poster colours, no text)
    px, py = 780, 942
    s.rect(px - 3.5, py - 122, 7, 122, P.deep("rock"))
    sc = ["#d8402a", "#e0b43a", "#3a62a0", P.ink("snow", 0), P.ink("hut", 0)] if not night else \
        ["#e86a3a", P.ink("wall", 0), P.ink("snow", 2), P.ink("ice", 0), P.ink("hut", 0)]
    for k, (dy, L, d, c) in enumerate([(114, 70, 1, sc[0]), (96, 60, -1, sc[1]), (78, 76, 1, sc[2]),
                                       (60, 56, -1, sc[3]), (42, 66, 1, sc[4])]):
        y0 = py - dy
        x0 = px + (4 if d > 0 else -4)
        tip = x0 + d * L
        s.p(g.path([(x0, y0), (tip - d * 9, y0), (tip, y0 + 7), (tip - d * 9, y0 + 14), (x0, y0 + 14)]), c)
    # the sea ice of Winter Quarters Bay meeting the ridge in a diagonal shore, one pressure crack
    s.p(g.path([(1040, 1030), (1090, 930), (1140, 884), (1320, 850), (1620, 840), (1620, 1030)]), P.ink("ice", 0))
    s.p(g.path([(1090, 930), (1140, 884), (1170, 880), (1112, 940), (1070, 1030), (1040, 1030)]), P.ink("ice", 2))
    s.p(g.path([(1200, 950), (1330, 930), (1460, 938), (1620, 922), (1620, 928), (1460, 945), (1330, 937),
                (1200, 956)]), P.ink("ice", 1))
    # ---- life on the sea ice: Weddell seals hauled out, Adelie penguins (bigger than true: poster life)
    for (x, y, L, f) in [(1300, 912, 120, 1), (1480, 990, 140, -1)]:
        seal(s, P, x, y, L, f, night)
    for (x, y, h, f) in [(1384, 996, 50, 1), (1424, 1004, 46, -1), (1560, 900, 40, 1), (1590, 906, 36, 1)]:
        penguin(s, P, x, y, h, f, night)
    g.birds(s, P, [(1250, 330), (1284, 314), (1310, 340)], s=11, name="skuas")
    # sea-ice glints by the shore
    if night:
        with g.mark(s, "glints", "glints"):
            for (x, y) in [(1240, 900), (1420, 880), (1560, 990)]:
                s.rect(x, y, 24, 5, P["glint"])
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night"), wall_mode="noon", out=os.environ["GA_OUT"], layers=True)
