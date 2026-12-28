"""Mount Elbrus from the Peak of Three Seas crest above Azau, as a golden-age travel poster (night 2026-12-28, slot 3,
cycle 5: rebuilt on galib from the photos; last evening's poster.py meadow/forest version replaced).

Run: export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age
     nice uv run --with numpy --with pillow --with skia-python python elbrus.py
References: references/elbrus/notes.md (near: a dark scree crest of broken volcanic rock with flat angular slabs, a
cairn of stacked slabs, old snow patches, no vegetation but lichen and moss campion; middle: the Azau trough filled
with cloud, the dark Azaubashi ridge, the black-brown lava south slopes with the Mir station, the Garabashi "Bochki"
barrel huts and Priyut 11; far: the twin snow domes of almost equal height on a wide saddle, a dark lava-and-ash
lower half), ref-1 (domes, shaded east faces, crevassed glacier on the left, snow line in lobes), ref-2 (clean white
summits, deep blue sky), ref-4 (angular dark slabs and old snow on the crest). _culture/notes.md: red gondolas, the
barrel huts, a red piste-basher, choughs, a lammergeier, Caucasian tur, the Russian tricolour, Intourist posters.
Elbrus is climbed at night: headlamps on the south route above the Barrels. Moving parts marked: clouds, birds,
flag, lights, headlamps, stars, gondola, snowcat.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from poster import smooth_path  # noqa: E402

PEAK = "elbrus"
WEST = (880.0, 174.0)   # West summit (5,642 m): the focal point at 55 % of the width
EAST = (1166.0, 184.0)  # East summit (5,621 m)
# skyline hand-traced from ref-1/ref-2 (the wide "M": two broad rounded domes, a saddle ~70 units down, long shoulders)
PROFILE = [(-10, 528), (140, 500), (300, 462), (430, 418), (540, 366), (640, 304), (720, 250), (780, 212),
           (830, 188), (880, 174), (926, 180), (966, 200), (1000, 226), (1022, 240), (1048, 238), (1078, 220),
           (1112, 198), (1140, 187), (1166, 184), (1200, 190), (1250, 210), (1320, 248), (1400, 296), (1480, 344),
           (1560, 388), (1640, 424)]
# the south route (design units): Barrels -> Priyut 11 -> Pastukhov rocks -> traverse under the East dome -> saddle
# -> West dome
ROUTE = [(1300, 540), (1264, 484), (1226, 430), (1186, 374), (1138, 322), (1088, 288), (1046, 264), (1004, 246),
         (962, 216), (920, 192), (882, 178)]

_ROCK_DAY = ["#7a6662", "#5a4846", "#3e3236", "#2a2228"]     # black-brown lava and ash (ref-1)
_STONE_DAY = ["#8e847e", "#665c5c", "#4a4246", "#322c32"]    # the crest's dark grey-brown schist (ref-4)
OVER = {
    "noon": dict(rock=_ROCK_DAY, stone=_STONE_DAY, sky=["#173f94", "#3a72c0", "#8db6de", "#d8e6ee"]),
    "night": dict(sky=["#090a2c", "#1a1a56", "#2e2c6e", "#463e84"]),           # navy-violet
    "dawn": dict(rock=[g.mix(c, "#9a5a78", 0.3) for c in _ROCK_DAY],
                 stone=[g.mix(c, "#9a5a78", 0.3) for c in _STONE_DAY]),
}


def _lin(x):
    for (xa, ya), (xb, yb) in zip(PROFILE, PROFILE[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return PROFILE[0][1] if x < PROFILE[0][0] else PROFILE[-1][1]


# c5: the traced polyline smoothed by a moving average (cosine easing between close vertices made stair-steps)
_TOP = {x: sum(_lin(x + d) for d in range(-36, 37, 4)) / 19.0 for x in range(-60, 1700, 2)}


def top(x):
    x0 = int(math.floor(x / 2.0) * 2)
    x0 = max(-60, min(1696, x0))
    t = (x - x0) / 2.0
    return _TOP[x0] * (1 - t) + _TOP[x0 + 2] * t


def snow_line(x):
    """Summer snow line (~3,900 m): higher on the lava ribs, lower in the glacier (Bolshoi Azau, left)."""
    return 500 + 22 * math.sin(x / 140.0 + 0.6) + 12 * math.sin(x / 61.0) - 26 * math.exp(-((x - 420) / 160.0) ** 2)


def slab(s, x, y, w, h, lit, front, rng, lt=-1):
    """One flat angular slab: a lit top plane and a shaded front, tilted a little (ref-4)."""
    a = rng.uniform(-0.18, 0.18)
    t0 = (x, y)
    t1 = (x + w * 0.55, y - h * 0.38 + a * w * 0.3)
    t2 = (x + w, y - h * 0.08 + a * w * 0.5)
    t3 = (x + w * 0.42, y + h * 0.22)
    s.p(g.path([t0, t1, t2, (t2[0] - 2, t2[1] + h * 0.55), (x + w * 0.38, y + h * 0.82), (x + 2, y + h * 0.5)]), front)
    s.p(g.path([t0, t1, t2, t3]), lit)


def snow_patch(s, P, x, y, w, rng):
    """Old snow lying in a hollow: a flat-bottomed lens with a scalloped top and a shaded underside."""
    hgt = w * rng.uniform(0.16, 0.22)
    top_ = [(x + w * t, y - hgt * math.sin(math.pi * t) ** 0.7 * rng.uniform(0.8, 1.0)) for t in (0, .2, .4, .6, .8, 1)]
    s.p(smooth_path(top_ + [(x + w * 0.8, y + 4), (x + w * 0.2, y + 5)]), P.ink("snow", 1))
    s.p(g.path([(x + w * 0.12, y), (x + w * 0.9, y - 1), (x + w * 0.78, y + 4), (x + w * 0.22, y + 5)]),
        P.ink("snow", 2))


def build(mode, W, H):
    P = g.palette(mode, **OVER[mode])
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    night = P.night
    g.sky(s, P, horizon=700)
    moon = (700, 110)   # c5: right of the title box, on the lit side
    if night:
        g.night_sky(s, P, seed=23, n=190, ymax=520, moon_xy=moon,
                    avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 80 or y > top(x) - 8
                    or (x < 620 and y < 340 and int(x * 7 + y) % 3 != 0))
    else:
        # the banner cloud streaming east off the East dome (wind; ref-1), low and long, never a round puff
        g.cloud(s, P, 1440, 150, 360, 34, seed=12, name="banner-cloud", light=lt)

    # ---- the far ridge of the Main Caucasus at the left edge (pale, low contrast, under the hero's west flank)
    far = [(x, 548 - 60 * math.exp(-((x - 140) / 120.0) ** 2) - 30 * math.exp(-((x - 330) / 80.0) ** 2)
            + 6 * math.sin(x / 23.0)) for x in range(-10, 520, 6)]
    s.p(g.path(far + [(520, 720), (-10, 720)]), P.ink("far", 1))
    s.p(g.path([(x, y - 1) for x, y in far] + [(x, y + 18 + 8 * math.sin(x / 37.0)) for x, y in far[::-1]]),
        P.ink("far", 0) if not night else P.ink("snow", 2))

    # ---- Elbrus: the dark lava-and-ash body, the snow mantle with blunt lobes
    sky_line = [(x, top(x)) for x in range(-10, 1650, 4)]
    hero = sky_line + [(1650, 1030), (-10, 1030)]
    s.p(g.path(hero), P.ink("rock", 1))
    hc = s.clip(g.path(hero))
    s.add(f'<g clip-path="url(#{hc})">')
    g.cliff_face(s, lambda x: snow_line(x) - 10, 140, 1640, lambda x: 1030, P.ink("rock", 1), P.ink("rock", 2),
                 seed=8, light=lt, n=5, dip=0.06, beds=1)
    # grey moraine ridges low on the slope (paler ash, broad shapes)
    for (xa, xb, y0) in [(560, 900, 640)]:
        s.p(smooth_path([(xa, y0 + 30), (xa + (xb - xa) * 0.3, y0 - 6), (xa + (xb - xa) * 0.7, y0 + 2),
                         (xb, y0 + 34), (xa + (xb - xa) * 0.5, y0 + 40)]), P.ink("rock", 0))
    cap = g.snow_edge(s, top, -10, 1650, lambda x: max(16.0, snow_line(x) - top(x)), P.ink("snow", 0), seed=6,
                      lobe=(90, 170), maxamp=24)
    cc = s.clip(g.path(cap))
    s.add(f'<g clip-path="url(#{cc})">')
    # the lower snow slope one step under the domes (the domes keep the purest white): a wavy terrace line
    low = [(x, 372 + 30 * math.sin(x / 170.0 + 1.2) + 10 * math.sin(x / 53.0)) for x in range(-10, 1660, 10)]
    s.p(smooth_path(low + [(1660, 760), (-10, 760)]), P.ink("snow", 1))
    # the Bolshoi Azau glacier on the left: crevasse bands as broad blue arcs (ice), calm and few
    for k, (cx, cy, w) in enumerate([(330, 470, 150), (470, 430, 130), (250, 500, 110), (600, 410, 90)]):
        s.p(smooth_path([(cx - w / 2, cy + 6), (cx, cy - 4), (cx + w / 2, cy + 8), (cx + w / 2 - 6, cy + 15),
                         (cx, cy + 6), (cx - w / 2 + 6, cy + 14)]), P.ink("ice", 1))
    # West dome: only a saddle wedge on its east side (shade), broad and blunt (c5: a pointed tongue read as a drip)
    wedge = [(x, top(x)) for x in range(920, 1040, 4)] + [(1044, 268), (1026, 300), (992, 306), (968, 270),
                                                            (946, 222)]
    s.p(g.path(wedge), P.ink("snow", 2))
    # East dome: one broad shaded east face (zigzag terminator down to the snow line)
    face = [(EAST[0] + 2, EAST[1] - 4), (EAST[0] + 16, EAST[1] + 56), (EAST[0] + 6, EAST[1] + 120),
            (EAST[0] + 40, EAST[1] + 190), (EAST[0] + 30, EAST[1] + 260), (EAST[0] + 70, 560), (1700, 560),
            (1700, 60)]
    s.p(g.path(face), P.ink("snow", 2))
    # the shaded face's lower half one step deeper (ref-1: the east flank's blue shadow under the ridge)
    s.p(g.path([(EAST[0] + 120, 330), (EAST[0] + 96, 400), (EAST[0] + 130, 470), (EAST[0] + 112, 560), (1700, 560),
                (1700, 300), (1400, 296)]), P.ink("snow", 3))
    # (c5: a separate Pastukhov rock island read as a floating blob: the rocks show in the snow-edge bays instead)
    s.add("</g>")
    s.add("</g>")

    # ---- the huts on the south slope: Priyut 11 on the snow, the Bochki (Garabashi) on a levelled shelf, Mir lower
    lights = []
    px, py = 1246, 446   # Priyut 11 / Diesel hut: a three-storey stone hut
    s.p(g.path([(px - 26, py + 6), (px + 24, py + 6), (px + 18, py + 10), (px - 20, py + 10)]), P.ink("snow", 2))
    s.rect(px - 18, py - 20, 34, 24, P.ink("stone", 1))
    s.rect(px + (5 if lt < 0 else -18), py - 20, 13, 24, P.ink("stone", 2))
    s.p(g.path([(px - 21, py - 20), (px + 19, py - 20), (px + 12, py - 29), (px - 14, py - 29)]), P.ink("tin", 1))
    for wx in (px - 12, px - 3):
        s.rect(wx, py - 13, 5, 4, P["win"])
        lights.append((wx + 2, py - 11))
    # the Bochki: barrel huts lying on a levelled ash shelf, lit tops, shaded bellies, a contact shadow
    bx, by = 1300, 548
    s.p(smooth_path([(bx - 74, by + 10), (bx - 40, by - 2), (bx + 30, by - 4), (bx + 78, by + 8), (bx + 10, by + 16)]),
        P.ink("rock", 0))
    rg = random.Random(5)
    for k, (dx, dy) in enumerate([(-50, 2), (-24, -1), (2, -2), (28, 0), (54, 4), (-36, 12), (-8, 11), (20, 12)]):
        x0, y0 = bx + dx, by + dy
        s.p(g.path([(x0 - 11, y0 + 1), (x0 + 12, y0 + 1), (x0 + 10, y0 + 4), (x0 - 9, y0 + 4)]), P.ink("rock", 3))
        s.p(f"M{x0 - 11},{y0 - 9} L{x0 + 11},{y0 - 9} A4,5 0 0 1 {x0 + 11},{y0} L{x0 - 11},{y0} "
            f"A4,5 0 0 1 {x0 - 11},{y0 - 9} Z", P.ink("tin", 2))
        s.rect(x0 - 11, y0 - 9, 22, 4.2, P.ink("tin", 0))
        if k % 3 != 1:
            s.rect(x0 - 2, y0 - 4, 4, 3, P["win"])
            lights.append((x0, y0 - 2))
    # a red piste-basher on the snow above the Barrels (marked: it crawls)
    with g.mark(s, "snowcat", "trains"):
        sx_, sy_ = 1226, 506
        s.rect(sx_ - 16, sy_ - 6, 32, 7, P.ink("rock", 3))
        s.rect(sx_ - 12, sy_ - 16, 22, 10, "#c8302a" if not night else g.mix("#c8302a", "#1a1e52", 0.6))
        s.rect(sx_ - 8, sy_ - 14, 9, 5, P["win"] if night else "#e8eef4")
        s.rect(sx_ + 10, sy_ - 9, 10, 4, P.ink("tin", 1))
    # Mir station: two-three storey concrete and glass on a rock step, the gondola line falling to Azau (lower right)
    mx, my = 1452, 622
    s.p(smooth_path([(mx - 60, my + 10), (mx - 20, my - 2), (mx + 40, my - 2), (mx + 70, my + 12), (mx, my + 18)]),
        P.ink("rock", 2))
    s.p(g.path([(mx - 44, my), (mx + 44, my), (mx + 56, my + 7), (mx - 50, my + 8)]), P.ink("rock", 0))  # c5: ledge
    s.rect(mx - 32, my - 28, 64, 28, P.ink("stone", 0) if not night else P.ink("wall", 2))
    s.rect(mx + (10 if lt < 0 else -32), my - 28, 22, 28, P.ink("stone", 1) if not night else P.ink("wall", 3))
    s.rect(mx - 34, my - 32, 68, 5, P.ink("slate", 2))
    for k in range(4):
        s.rect(mx - 26 + k * 13, my - 20, 8, 6, P["win"])
        if k != 2:
            lights.append((mx - 22 + k * 13, my - 17))
    # pylons and the gondola up to the Barrels and down to Azau (red cabins)
    for (qx, qy, qh) in [(1378, 586, 34), (1560, 700, 46)]:
        s.p(g.path([(qx - 6, qy), (qx - 1.6, qy - qh), (qx + 1.6, qy - qh), (qx + 6, qy)]), P.deep("rock"))
        s.rect(qx - 9, qy - qh - 3, 18, 3.4, P.deep("rock"))
    g.cable_car(s, P, (mx + 30, my - 30), (1650, 742), cabins=(0.45,), sag=0.04, cabin=14, body="#c8302a",
                name="gondola-azau")
    g.cable_car(s, P, (bx + 70, by - 8), (mx - 30, my - 30), cabins=(0.5,), sag=0.03, cabin=12, body="#2a4aa8",
                name="gondola-mir")

    # ---- the Azaubashi ridge beyond the trough: dark ash-brown, one lit plane on its left-facing slopes, old snow
    # in two gullies; its right end dives into the valley cloud (no cut end)
    def az(x):
        return 610 + 0.10 * x + 14 * math.sin(x / 70.0) + 8 * math.sin(x / 29.0 + 2) + 0.0009 * max(0.0, x - 640) ** 2
    azr = [(x, az(x)) for x in range(-10, 1100, 6)] + [(1100, 900), (-10, 900)]
    s.p(g.path(azr), P.ink("rock", 2))
    ac = s.clip(g.path(azr))
    s.add(f'<g clip-path="url(#{ac})">')
    lit_pl = [(x, az(x) - 1) for x in range(-10, 520, 6)] + [(520, az(520) + 14), (380, 700), (240, 760), (-10, 800)]
    s.p(g.path(lit_pl), P.ink("rock", 1))
    for (xg, yg, w) in [(230, 650, 44), (560, 700, 38)]:
        s.p(g.path([(xg - w / 2, yg - 4), (xg + w / 2, yg + 2), (xg + w * 0.3, yg + 10), (xg - w * 0.3, yg + 6)]),
            P.ink("snow", 1) if not night else P.ink("snow", 2))
    s.add("</g>")

    # ---- the Azau trough filled with afternoon cloud (one belt edge to edge, its body hidden by the near crest)
    g.belt(s, P, 694, x0=-60, x1=1660, h=30, seed=9, light=lt, fill_to=800, name="azau-cloud")

    # ---- the near scree crest (3,479 m): dark broken volcanic rock, flat angular slabs, old snow, a cairn
    def crest(x):   # c5: raised (the belt's flat body showed under it; a bigger foreground frames the domes)
        return (712 + 0.012 * x + 20 * math.sin(x / 210.0 + 0.4) + 5 * math.sin(x / 47.0)
                - 44 * min(1.0, max(0.0, (x - 950) / 500.0)) - 16 * max(0.0, (320 - x) / 320.0))  # c5: ends raised over the belt body
    cr = [(x, crest(x)) for x in range(-10, 1620, 6)]
    s.p(g.path(cr + [(1620, 1030), (-10, 1030)]), P.ink("stone", 2))
    s.p(g.path([(x, y + 96 + 14 * math.sin(x / 90.0)) for x, y in cr] + [(1620, 1030), (-10, 1030)]),
        P.ink("stone", 3))
    # rusty scree aprons (ref-4: rust and purple-grey)
    for (xa, w) in [(120, 220), (880, 260)]:
        s.p(smooth_path([(xa, crest(xa) + 6), (xa + w * 0.5, crest(xa + w * 0.5) + 2), (xa + w, crest(xa + w) + 8),
                         (xa + w * 0.7, crest(xa + w * 0.7) + 40), (xa + w * 0.25, crest(xa + w * 0.25) + 36)]),
            g.mix(P.ink("stone", 2), P.ink("earth", 2), 0.55 if not night else 0.2))
    for (x, w) in [(560, 120), (1060, 150), (1330, 100), (40, 110)]:
        snow_patch(s, P, x, crest(x + w / 2) + 30, w, random.Random(int(x) + 1))
    sr = random.Random(17)
    for k in range(26):
        x = sr.uniform(-10, 1560)
        if 250 < x < 470:
            continue     # room for the cairn
        y = crest(x) + sr.uniform(10, 190)
        w = sr.uniform(40, 96) * (0.7 + (y - 720) / 260)
        deep_band = y > crest(x) + 96 + 14 * math.sin(x / 90.0) - 6
        # c5 polish: the front is always a step darker than the ground under it (a lit top alone floated)
        front = g.mix(P.ink("stone", 3), "#0c0a14", 0.35) if deep_band else P.ink("stone", 3)
        slab(s, x, y, w, w * sr.uniform(0.34, 0.5), P.ink("stone", 1), front, sr, lt)
    # moss campion cushions (the only flowers at 3,500 m), a few, noon/dawn only
    if not night:
        for (cx_, dy_) in [(720, 70), (1180, 100), (180, 110), (980, 150)]:
            cy_ = crest(cx_) + dy_
            s.p(smooth_path([(cx_ - 10, cy_), (cx_, cy_ - 7), (cx_ + 10, cy_), (cx_, cy_ + 2)]), "#c86a92")
    # the cairn: stacked flat slabs narrowing upward, lit from the left, with the Russian tricolour on a pole
    cx, cy = 360, crest(360) + 40
    widths = [124, 108, 92, 76, 58, 40]
    yy = cy
    cg = random.Random(3)
    # c5 polish: each course of 1-3 irregular stones (tilted tops, a lit top edge, a shaded right end), so the
    # cairn reads as stacked slabs, not a stepped tower
    s.p(g.path([(cx - 78, cy + 2), (cx + 92, cy + 2), (cx + 70, cy + 10), (cx - 60, cy + 10)]), P.ink("stone", 3))
    for k, w in enumerate(widths):
        hgt = cg.uniform(20, 30)
        off = cg.uniform(-10, 10)
        x0 = cx - w / 2 + off
        nst = 3 if k < 2 else (2 if k < 4 else 1)
        cuts = sorted(cg.uniform(0.3, 0.7) for _ in range(nst - 1))
        bounds = [0.0] + cuts + [1.0]
        for a_, b_ in zip(bounds, bounds[1:]):
            xa, xb = x0 + w * a_ + 1.5, x0 + w * b_ - 1.5
            ta, tb = yy - hgt + cg.uniform(-4, 3), yy - hgt + cg.uniform(-4, 3)
            s.p(g.path([(xa - 2, yy), (xa, ta + 3), (xa + 4, ta), (xb - 3, tb), (xb + 2, tb + 6), (xb + 1, yy)]),
                P.ink("stone", 2))
            s.p(g.path([(xa + 4, ta), (xb - 3, tb), (xb - 6, tb + 5), (xa + 6, ta + 5)]), P.ink("stone", 1))
            s.p(g.path([(xb - (xb - xa) * 0.28, tb + 5), (xb - 4, tb + 5), (xb + 2, tb + 6), (xb + 1, yy),
                        (xb - (xb - xa) * 0.32, yy)]), P.ink("stone", 3))
        yy -= hgt - 2
    with g.mark(s, "tricolour", "flags"):
        fx, fy = cx + 2, yy - 70
        s.rect(fx - 2, fy, 4, 74, P.deep("rock"))
        fw, fh = 60, 39
        s.rect(fx + 2, fy, fw, fh / 3, P["flag_white"])
        s.rect(fx + 2, fy + fh / 3, fw, fh / 3, P["flag_blue"])
        s.rect(fx + 2, fy + 2 * fh / 3, fw, fh / 3, P["flag_red"])
    # two climbers resting on the crest (packs, poles), a third arriving
    with g.mark(s, "climbers", "people"):
        g.person(s, P, 640, crest(640) + 34, 58, coat="#c8302a" if not night else P.ink("wall", 2), light=lt)
        g.person(s, P, 690, crest(690) + 30, 52, coat="#2a4aa8" if not night else P.ink("wall", 3), light=lt)
        g.person(s, P, 1460, crest(1460) + 52, 48, coat="#e0b040" if not night else P.ink("wall", 2), light=lt)
    # Caucasian tur on a slab at the right, heavy back-curved horns (bigger than true)
    with g.mark(s, "tur", "animals"):
        g.quadruped(s, P, 1240, crest(1240) + 4, 26, P.ink("wood", 1), "ibex", facing=-1, lit=P.ink("wood", 0))
        g.quadruped(s, P, 1290, crest(1290) + 10, 21, P.ink("wood", 2), "ibex", facing=-1, lit=P.ink("wood", 1))
    # birds: a lammergeier soaring over the saddle and choughs over the crest (bigger than true)
    if not night:
        g.birds(s, P, [(1010, 330), (720, 600), (752, 588), (786, 604)], name="choughs")
    if night:
        with g.mark(s, "hut-lights", "lights"):
            for x, y in lights:
                g.lamp(s, P, x, y, r=2.4)
        g.headlamps(s, P, [(1270, 494), (1258, 476), (1240, 452), (1216, 418), (1204, 402), (1178, 366),
                           (1160, 346)])
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    if "2026-12-28" not in os.environ["GA_OUT"]:
        sys.exit("GA_OUT must point at tonight's folder (2026-12-28)")
    g.render_set(build, PEAK, hours=("noon", "night", "dawn"), wall_mode="noon", layers=True)
