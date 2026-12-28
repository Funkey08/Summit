"""Rucu Pichincha (4,698 m) over Quito, as a golden-age travel poster (galib).

Run: export GA_OUT=$NIGHT/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python rucu_pichincha.py
References: references/rucu-pichincha/notes.md + ref-1 (from the Parque Metropolitano: a long high wall, one dark
jagged andesite crag a little left of the middle, smaller rocky teeth to its right, golden-olive paramo above a dark
eucalyptus/pine band that runs up the quebradas in tongues, the city at its foot), ref-2 (barrios climbing the foot
in fingers), ref-5 (the crag close), ref-6 (sodium-orange city lights at night). Culture (_culture/notes.md):
the colonial city in the poster's liberty -- red-tiled roofs grown in stepped tiers, the Basilica del Voto
Nacional's Gothic towers, a green-tiled dome and the white twin belfries of San Francisco; the TelefériQo up to Cruz
Loma with its antennas, Eucalyptus globulus and penco (agave) in the park, a kite (Quito's August winds), Ecuador's
flag. Distinct from Cotopaxi (snow cone over paramo) and Orizaba (cone over fields): a city mountain, no snow.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from galib import path, smooth_path  # noqa: E402

PEAK = "rucu-pichincha"
SX, SY = 956.0, 164.0         # the crag's top at 60 % of the width
HZ = 600.0                    # the valley floor's far edge (scale: house width ~ (y - HZ) * K)
K = 0.105

# the long wall, hand-traced from ref-1 (lifted: the hero is never small): Cruz Loma's shoulder on the left, the
# crag, its smaller teeth to the right, the ridge sinking slowly to the right edge
RIDGE = [(-20, 380), (140, 362), (300, 344), (380, 336), (520, 318), (680, 290), (800, 258), (870, 226), (904, 198),
         (920, 180), (938, 170), (956, 164), (972, 176), (988, 186), (1004, 206), (1030, 214), (1060, 208),
         (1076, 200), (1092, 216), (1130, 236), (1180, 252), (1300, 280), (1440, 302), (1640, 334)]


def lin(pts):
    def f(x):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return pts[0][1] if x < pts[0][0] else pts[-1][1]
    return f


top = lin(RIDGE)


def forest_top(x):
    """The upper edge of the eucalyptus/pine band: low on the spurs, high in tongues up the quebradas."""
    base = 540 + 14 * math.sin(x / 150.0 + 0.6)
    tongue = 0.0
    for (qx, qw, qh) in [(150, 40, 60), (420, 50, 80), (690, 36, 50), (1180, 50, 90), (1420, 36, 56)]:
        tongue += qh * math.exp(-((x - qx) / qw) ** 2)
    return base - tongue


DAY = dict(
    sky=["#1a4aa0", "#3c78c4", "#86b2de", "#d6e6ee"],
    paramo=["#b0b066", "#8a8c4e", "#6a6c3e"],                   # olive-green paramo (wet season), gully shade
    rock=["#5a5462", "#3e3a48", "#2a2632"],                     # black-grey andesite crag
    conifer=["#3e6458", "#2a4a44", "#1c3432"],                  # eucalyptus / pine plantation band
    roof=["#d0603e", "#ac4632", "#7e3226"],                     # colonial clay tiles
    wall=["#f6eedc", "#dcd0b8", "#aea08a"],                     # whitewash / cream
    stone=["#b4b0b4", "#8a8690", "#5a5462"],                    # the Basilica's grey stone (deep = rock)
    dome=["#3a9a78", "#26745e"],                                # green-glazed dome tiles
    far=["#dcd0b8", "#c4a890"],                                 # the far barrios / city ground
    meadow=["#8eac5a", "#6a8c48"],                              # kikuyu grass in the park
    broadleaf=["#7e9e8e", "#3e6458"],                           # eucalyptus crowns (grey-green; shade = forest)
    cloud=["#fffdf6", "#e8ecf2", "#b8c6dc", "#8e9ec0"],
    win="#2c2a3a", lamp="#ffc060", glow="#ffb24a", smoke="#e8e4dc", bird="#2a2a3a", moon="#fbf3d6", star="#f4efd8",
    flag_yellow="#ffd100", flag_blue="#034ea2", flag_red="#ed1c24", kite="#e8402a",
)
NIGHT = dict(
    sky=["#060a26", "#12184c", "#222a66", "#36387a"],
    paramo=["#5a6098", "#454a80", "#32366a"],                   # moonlit paramo: the brightest land
    rock=["#2a2c56", "#1e2046", "#16183a"],
    conifer=["#1a1e44", "#14183a", "#0e1230"],
    roof=["#4a3a5e", "#3a2e52", "#2a2244"],
    wall=["#6a6c9e", "#4e5084", "#3a3c6c"],
    stone=["#8a8cc0", "#5e6094", "#44467a"],                    # the floodlit Basilica
    dome=["#2a4a62", "#1e3a52"],
    far=["#2a2c58", "#22244c"],
    meadow=["#22284e", "#1c2044", "#161a3a"],
    broadleaf=["#262a54", "#1c2048"],
    cloud=["#8a90c4", "#5a6098", "#383e74", "#262a58"],
    win="#ffc060", lamp="#ffc060", glow="#ffb24a", smoke="#5a5e90", bird="#8a90c4", moon="#fbf3d6", star="#f4efd8",
    flag_yellow="#5a5040", flag_blue="#1c2050", flag_red="#3a2048", kite="#4a2a48",
)


def tod_over(mode):
    if mode == "night":
        return dict(NIGHT)
    if mode in ("dawn", "dusk"):
        tint = "#e8a090" if mode == "dawn" else "#f0a060"
        out = {k: ([g.mix(c, tint, 0.16) for c in v] if isinstance(v, list) else v) for k, v in DAY.items()
               if k not in ("sky", "cloud")}
        out["paramo"] = ["#e0aa78", "#a8806a", "#7a6058"]        # first light on the wall
        return out
    return dict(DAY)


# ------------------------------------------------------------------------------------------------- the mountain
def wall(s, P, lt):
    sky_line = [(x, top(x)) for x in range(-20, 1641, 4)]
    body = sky_line + [(1640, 700), (-20, 700)]
    s.p(path(body), P.ink("paramo", 0))
    cid = s.clip(path(body))
    s.add(f'<g clip-path="url(#{cid})">')
    # the quebradas: shaded gullies of unequal width and reach, cut from the ridge itself (a gully starting
    # mid-face read as a tooth), widening down (sun from the left, so the gully's right-facing side is in shade)
    for (x0, w0, w1, lean) in [(120, 8, 70, -0.10), (420, 10, 120, 0.05), (760, 12, 130, 0.12),
                               (1260, 10, 100, -0.06)]:
        y0 = top(x0) - 2
        y1 = 640
        s.p(path([(x0, y0), (x0 + w0, y0 + 1), (x0 + lean * (y1 - y0) + w1, y1), (x0 + lean * (y1 - y0), y1)]),
            P.ink("paramo", 1))
    # the big shaded flank right of the crag (one calm plane)
    s.p(path([(956, 164), (972, 176), (988, 186), (1004, 206), (1030, 214), (1060, 208), (1076, 200), (1092, 216),
              (1130, 236), (1110, 360), (1060, 470), (1000, 420), (975, 300)]), P.ink("paramo", 1))
    s.add("</g>")
    # the crag: dark andesite grown out of the ridge (c4 draft: cliff_face's vertical ends read as a stuck-on hat):
    # its outline IS the skyline from 812 to 1150, its foot tapers to the skyline at both ends and hangs lowest under
    # the summit in three broad rock bays with grass between
    def cfoot(x):
        taper = max(0.0, min(1.0, (x - 812) / 90.0, (1150 - x) / 70.0))
        return top(x) + taper * (10 + 150 * math.exp(-((x - 952) / 110.0) ** 2) + 14 * math.sin((x - 812) / 34.0))
    xs = list(range(812, 1151, 6))
    outline = [(x, top(x) - 1) for x in xs] + [(x, max(top(x) + 1, cfoot(x))) for x in xs[::-1]]
    s.p(smooth_path(outline), P.ink("rock", 1))
    ccid = s.clip(smooth_path(outline))
    s.add(f'<g clip-path="url(#{ccid})">')
    # lit facets on the sun (left) side of each top, one deep cleft under the summit widening down (c4 draft: a
    # vertical cleft crossed by a ledge read as a cross)
    s.p(path([(812, top(812)), (904, 198), (938, 170), (956, 164), (944, 250), (900, 360), (840, 330)]),
        P.ink("rock", 0))
    s.p(path([(1004, 206), (1030, 214), (1060, 208), (1076, 200), (1070, 280), (1040, 330), (1014, 290)]),
        P.ink("rock", 0))
    s.p(path([(960, 168), (972, 176), (988, 186), (996, 260), (1010, 380), (960, 380), (966, 250)]), P.ink("rock", 2))
    s.add("</g>")


def antennas(s, P, x, y, lights):
    """Cruz Loma: the TelefériQo top station and a cluster of white antenna masts with red lights."""
    s.rect(x - 22, y - 10, 34, 10, P.ink("wall", 0))
    s.p(path([(x + 12, y - 10), (x + 20, y - 13), (x + 20, y - 3), (x + 12, y)]), P.ink("wall", 2))
    for (dx, h) in [(22, 46), (34, 30), (-34, 36)]:
        s.p(path([(x + dx - 3, y), (x + dx + 3, y), (x + dx + 1, y - h), (x + dx - 1, y - h)]), P.ink("stone", 0))
        if P.night:
            lights.append(("red", x + dx, y - h))


def forest(s, P):
    """The eucalyptus/pine band: a scalloped crown edge running up the quebradas in tongues, spur shadows."""
    r = random.Random(7)
    pts = [(-20, 700)]
    x = -20.0
    while x < 1660:
        w = r.uniform(16, 30)
        b = forest_top(x + w / 2)
        pts += [(x, b + 3), (x + w * 0.5, b - r.uniform(5, 11)), (x + w, b + 3)]
        x += w
    pts += [(1660, 700)]
    s.p(smooth_path(pts), P.ink("conifer", 0))
    fc = s.clip(smooth_path(pts))
    s.add(f'<g clip-path="url(#{fc})">')
    for (x0, w0) in [(60, 70), (330, 110), (600, 80), (880, 130), (1250, 90), (1500, 70)]:
        s.p(path([(x0, 380), (x0 + w0 * 0.5, 380), (x0 + w0 + 50, 700), (x0 + 40, 700)]), P.ink("conifer", 1))
    s.add("</g>")


# --------------------------------------------------------------------------------------------------- the city
def far_barrios(s, P, lights):
    """The barrios climbing the foot in irregular fingers (ref-2): roof masses on the lower slope, bounded by the
    quebradas' forest tongues; at night a field of sodium dots."""
    r = random.Random(21)
    # c4 draft: a crenellated roofline read as fortress walls; then far_town's teeth were small shapes: roof masses
    for k, (x0, x1, y, h) in enumerate([(-20, 120, 628, 20), (200, 380, 620, 18), (480, 640, 630, 22),
                                        (780, 1120, 624, 24), (1230, 1380, 628, 20), (1480, 1640, 622, 22)]):
        roof_mass(s, P, x0, x1, y, h, 40 + k, lights, roofk=2)
    if P.night:
        for _ in range(60):
            lights.append((r.uniform(0, 1600), r.uniform(606, 636), 1.6))
    # the valley floor behind the colonial tiers (one calm far-city ground)
    s.p(smooth_path([(-20, 640), (400, 630), (800, 636), (1200, 628), (1640, 634), (1640, 700), (-20, 700)]),
        P.ink("far", 1))


def colonial_house(s, P, x, y, w, seed, lights, roof_kind="hip"):
    """A colonial house as a red-tile roof grown over a short whitewashed wall: lit roof plane, shaded plane, an
    eave line, one or two openings. The roof is most of what shows (tiers overlap: only the fronts peek out)."""
    r = random.Random(seed)
    h = w * r.uniform(0.2, 0.28)                        # wall (short: the roofs carry the city)
    rh = w * r.uniform(0.26, 0.34)                      # roof rise
    walli = 0 if r.random() < 0.75 else 1
    s.rect(x, y - h, w, h, P.ink("wall", walli))
    e = w * 0.06
    ridge_l, ridge_r = x + w * 0.3, x + w * 0.85
    if w >= 44:
        sw = w * 0.22
        s.p(path([(x + w, y - h), (x + w + sw, y - h - sw * 0.2), (x + w + sw, y - sw * 0.2), (x + w, y)]),
            P.ink("wall", 2))
        s.p(path([(x - e, y - h), (x + w + e, y - h), (ridge_r, y - h - rh), (ridge_l, y - h - rh)]), P.ink("roof", 0))
        s.p(path([(x + w + e, y - h), (x + w + sw + e, y - h - sw * 0.2), (ridge_r + sw * 0.4, y - h - rh),
                  (ridge_r, y - h - rh)]), P.ink("roof", 2))
    else:
        # smaller houses: no side wall; the hip's shaded half is one broad triangle (no sub-grain slivers)
        s.p(path([(x - e, y - h), (x + w + e, y - h), (ridge_r, y - h - rh), (ridge_l, y - h - rh)]), P.ink("roof", 0))
        s.p(path([(ridge_r, y - h - rh), (x + w + e, y - h), (x + w * 0.55, y - h)]), P.ink("roof", 1))
    if w >= 50 and r.random() < 0.6:
        n = 1 if w < 64 else 2
        for k in range(n):
            wx = x + w * (0.22 + 0.42 * k)
            lit = P.night and r.random() < 0.7
            s.rect(wx, y - h * 0.82, max(6.0, w * 0.1), h * 0.6, P["lamp"] if lit else P["win"])
            if lit:
                lights.append((wx + 1.5, y - h * 0.5, 2.0))
    elif P.night and r.random() < 0.55:                 # small far houses: one sodium dot by the door
        lights.append((x + w * 0.45, y - h * 0.45, 1.7))

def basilica(s, P, x, y, lights):
    """The Basilica del Voto Nacional: a grey Gothic nave with a rose window and the two tall square front towers
    with pointed spires, the clock tower behind (one landmark, poster scale)."""
    st0, st1, st2 = P.ink("stone", 0), P.ink("stone", 1), P.ink("stone", 2)
    # nave behind
    s.rect(x + 40, y - 120, 190, 120, st1)
    s.p(path([(x + 40, y - 120), (x + 230, y - 120), (x + 220, y - 150), (x + 50, y - 150)]), P.ink("roof", 2))
    s.rect(x + 196, y - 200, 26, 80, st1)                                         # crossing tower
    s.p(path([(x + 194, y - 200), (x + 224, y - 200), (x + 209, y - 236)]), st2)
    # facade between the twin towers
    s.rect(x + 30, y - 150, 60, 150, st0)
    s.p(path([(x + 30, y - 150), (x + 60, y - 182), (x + 90, y - 150)]), st0)
    s.circle(x + 60, y - 120, 12, P["win"] if not P.night else P["lamp"])
    s.p(smooth_path([(x + 50, y), (x + 50, y - 40), (x + 60, y - 56), (x + 70, y - 40), (x + 70, y)]),
        P["win"] if not P.night else P.ink("stone", 2))
    for tx in (x, x + 90):
        s.rect(tx, y - 230, 30, 230, st0)
        s.rect(tx + 20, y - 230, 10, 230, st1)
        s.p(path([(tx - 2, y - 230), (tx + 32, y - 230), (tx + 15, y - 300)]), st1)
        s.p(path([(tx - 2, y - 230), (tx + 15, y - 300), (tx + 12, y - 230)]), st0)
        for oy in (196, 150):
            s.p(smooth_path([(tx + 9, y - oy + 22), (tx + 9, y - oy + 5), (tx + 14, y - oy), (tx + 19, y - oy + 5),
                             (tx + 19, y - oy + 22)]), P["win"] if not P.night else P["lamp"])
    if P.night:
        lights += [(x + 14, y - 180, 2.4), (x + 104, y - 180, 2.4)]


def dome_church(s, P, x, y, w, lights):
    """A church with a green-glazed dome on a drum, a lantern and cross; white facade with one belfry."""
    s.rect(x, y - w * 0.5, w, w * 0.5, P.ink("wall", 0))
    s.p(path([(x + w, y - w * 0.5), (x + w * 1.2, y - w * 0.54), (x + w * 1.2, y - w * 0.04), (x + w, y)]),
        P.ink("wall", 2))
    dx, dy = x + w * 0.6, y - w * 0.5
    s.rect(dx - w * 0.22, dy - w * 0.14, w * 0.44, w * 0.14, P.ink("wall", 1))
    s.p(smooth_path([(dx - w * 0.26, dy - w * 0.14), (dx - w * 0.2, dy - w * 0.36), (dx, dy - w * 0.46),
                     (dx + w * 0.2, dy - w * 0.36), (dx + w * 0.26, dy - w * 0.14)]), P.ink("dome", 0))
    s.p(smooth_path([(dx + 2, dy - w * 0.46), (dx + w * 0.2, dy - w * 0.36), (dx + w * 0.26, dy - w * 0.14),
                     (dx + w * 0.06, dy - w * 0.14)]), P.ink("dome", 1))
    s.rect(dx - 3, dy - w * 0.56, 6, w * 0.1, P.ink("wall", 0))
    s.rect(dx - 1.5, dy - w * 0.68, 3, w * 0.12, P["win"] if not P.night else P.ink("stone", 1))
    # belfry on the left
    bx = x + w * 0.04
    s.rect(bx, y - w * 0.95, w * 0.22, w * 0.95, P.ink("wall", 0))
    s.p(path([(bx - 2, y - w * 0.95), (bx + w * 0.24, y - w * 0.95), (bx + w * 0.11, y - w * 1.12)]), P.ink("dome", 0))
    s.p(smooth_path([(bx + w * 0.06, y - w * 0.68), (bx + w * 0.06, y - w * 0.8), (bx + w * 0.11, y - w * 0.85),
                     (bx + w * 0.16, y - w * 0.8), (bx + w * 0.16, y - w * 0.68)]), P["win"] if not P.night else P["lamp"])
    if P.night:
        lights.append((bx + w * 0.11, y - w * 0.75, 2.2))


def san_francisco(s, P, x, y, w, lights):
    """San Francisco's white facade with twin belfries (small dark caps), a plaza in front."""
    s.rect(x, y - w * 0.42, w, w * 0.42, P.ink("wall", 0))
    s.p(path([(x + w * 0.3, y - w * 0.42), (x + w * 0.5, y - w * 0.56), (x + w * 0.7, y - w * 0.42)]), P.ink("wall", 0))
    s.p(smooth_path([(x + w * 0.42, y), (x + w * 0.42, y - w * 0.18), (x + w * 0.5, y - w * 0.25),
                     (x + w * 0.58, y - w * 0.18), (x + w * 0.58, y)]), P["win"] if not P.night else P["lamp"])
    for tx in (x, x + w * 0.8):
        s.rect(tx, y - w * 0.78, w * 0.2, w * 0.78, P.ink("wall", 0))
        s.rect(tx + w * 0.14, y - w * 0.78, w * 0.06, w * 0.78, P.ink("wall", 2))
        s.p(smooth_path([(tx - 1, y - w * 0.78), (tx + w * 0.1, y - w * 0.92), (tx + w * 0.21, y - w * 0.78)]),
            P.ink("stone", 2))
        s.p(smooth_path([(tx + w * 0.05, y - w * 0.56), (tx + w * 0.05, y - w * 0.66), (tx + w * 0.1, y - w * 0.7),
                         (tx + w * 0.15, y - w * 0.66), (tx + w * 0.15, y - w * 0.56)]),
            P["win"] if not P.night else P["lamp"])
    if P.night:
        lights += [(x + w * 0.1, y - w * 0.6, 2.2), (x + w * 0.9, y - w * 0.6, 2.2)]


def roof_mass(s, P, x0, x1, yb, h, seed, lights, roofk=1):
    """A far quarter as one roof mass (c4 polish: galib.far_town's narrow gable teeth were half the scene's small
    shapes): broad low hip humps 30-70 units wide over a whitewashed wall strip; at night a scatter of sodium dots."""
    r = random.Random(seed)
    s.rect(x0, yb - h * 0.45, x1 - x0, h * 0.45 + 4, P.ink("wall", 1))
    pts = [(x0, yb - h * 0.4)]
    x = x0
    while x < x1:
        w = r.uniform(30, 70)
        hh = h * r.uniform(0.75, 1.0)
        pts += [(x + w * 0.22, yb - hh), (x + w * 0.78, yb - hh), (x + w, yb - h * 0.4)]
        x += w
    s.p(path(pts + [(x1, yb - h * 0.4)]), P.ink("roof", roofk))
    if P.night:
        for _ in range(int((x1 - x0) / 9)):
            if r.random() < 0.7:
                lights.append((r.uniform(x0 + 4, x1 - 4), yb - r.uniform(0.1, 0.35) * h, 1.7))


def tiers(s, P, lights, landmarks):
    """The colonial city on stepped tiers, back to front: rows closer than a house is tall, so each row's roofs
    cover the walls behind and the city reads as grown-in roofs (c4 draft: box rows with full white walls); house
    width by distance, clusters with garden gaps, the landmarks drawn in their row order."""
    r = random.Random(33)
    # the city ground (c4 polish: the deep tile colour read as a mud slab; beige + tighter clusters instead)
    s.rect(-20, 636, 1680, 420, P.ink("far", 1))
    # the far rows as roof-cluster masses (c4 draft: rows of 13-20 unit houses doubled the small-shape count)
    for k, (x0, x1, yb, hh) in enumerate([(-20, 520, 696, 40), (560, 960, 690, 36), (1010, 1640, 696, 40)]):
        roof_mass(s, P, x0, x1, yb, hh, 60 + k, lights)
    pending = sorted(landmarks, key=lambda t: t[0])
    y = 700.0
    while y < 872:
        w = (y - HZ) * K * 3.6                           # c4 polish: bigger, fewer houses (small 251 at 3.0)
        x = -30 + r.uniform(0, w * 2)
        while x < 1640:
            k = r.randint(3, 7)                          # a cluster
            for j in range(k):
                xx = x + j * w * r.uniform(0.9, 1.08)
                yy = y + r.uniform(-w * 0.06, w * 0.06)
                if any(x0 <= xx <= x1 and ly - 150 < y <= ly + 6 for (ly, x0, x1, _) in pending):
                    continue
                colonial_house(s, P, xx, yy, w * r.uniform(0.85, 1.2), r.randrange(99999), lights)
            x += k * w * 0.98
            gw = w * r.uniform(0.3, 1.3)
            if r.random() < 0.35:                        # a garden tree in the gap
                cx = x + gw / 2
                th = w * r.uniform(0.8, 1.1)
                s.p(smooth_path([(cx - th * 0.4, y), (cx - th * 0.46, y - th * 0.6), (cx, y - th),
                                 (cx + th * 0.46, y - th * 0.6), (cx + th * 0.4, y)]), P.ink("conifer", 0))
                s.p(smooth_path([(cx, y - th), (cx + th * 0.46, y - th * 0.6), (cx + th * 0.4, y), (cx + th * 0.1, y)]),
                    P.ink("conifer", 1))
            x += gw
        while pending and pending[0][0] <= y + w * 0.45:
            pending.pop(0)[3](s, P, lights)
        y += w * 0.44
    for p_ in pending:
        p_[3](s, P, lights)


def eucalyptus(s, P, x, y, h, seed):
    """Eucalyptus globulus: a tall pale trunk forking high, a ragged crown of hanging grey-green lobes, its
    shaded side a crescent (the park at Bellavista)."""
    r = random.Random(seed)
    tw = h * 0.032
    s.p(path([(x - tw, y), (x - tw * 0.5, y - h * 0.7), (x + tw * 0.5, y - h * 0.7), (x + tw, y)]), P.ink("wall", 1))
    s.p(path([(x, y - h * 0.62), (x - h * 0.12, y - h * 0.82), (x - h * 0.1, y - h * 0.84), (x + 1, y - h * 0.66)]),
        P.ink("wall", 1))
    for (cx, cy, cw, ch) in [(x - h * 0.08, y - h * 0.82, h * 0.16, h * 0.13), (x + h * 0.05, y - h * 0.7, h * 0.2,
                                                                                h * 0.16)]:
        pts = []
        for i in range(12):
            a = 2 * math.pi * i / 12
            rr = r.uniform(0.78, 1.08)
            py = cy + math.sin(a) * ch * rr + (ch * 0.2 if math.sin(a) > 0.4 else 0)
            pts.append((cx + math.cos(a) * cw * rr, py))
        s.p(smooth_path(pts), P.ink("broadleaf", 0))
        s.p(smooth_path([p for p in pts if p[0] > cx + cw * 0.25] + [(cx + cw * 0.4, cy + ch * 0.4)]),
            P.ink("broadleaf", 1))


def penco(s, P, x, y, h, seed):
    """A penco (Agave americana) rosette: broad pointed leaves, outer ones arching."""
    r = random.Random(seed)
    for a0 in sorted([r.uniform(-70, 70) for _ in range(7)], key=abs, reverse=True):
        a = math.radians(a0)
        L = h * (1.0 - 0.3 * abs(a0) / 70) * r.uniform(0.85, 1.05)
        w = h * 0.13
        tx, ty = x + math.sin(a) * L, y - math.cos(a) * L
        s.p(path([(x - math.cos(a) * w, y), (tx, ty), (x + math.cos(a) * w, y)]),
            P.ink("broadleaf", 0) if a0 < 10 else P.ink("broadleaf", 1))


def build(mode, W, H):
    P = g.palette(mode, **tod_over(mode))
    s = g.Svg(W, H)
    lt = -1
    g.sky(s, P, horizon=600)
    moon_xy = (700, 120)
    if P.night:
        g.night_sky(s, P, seed=29, n=170, ymax=520, moon_xy=moon_xy,
                    avoid=lambda x, y: math.hypot(x - moon_xy[0], y - moon_xy[1]) < 90 or y > top(x) - 6)
    lights, reds = [], []
    wall(s, P, lt)
    alights = []
    antennas(s, P, 380, 332, alights)
    if not P.night:
        g.birds(s, P, [(600, 240), (628, 228)], s=10, name="condor-pair")
    forest(s, P)
    far_barrios(s, P, lights)
    # the TelefériQo: from the station at the forest edge up to Cruz Loma
    s.rect(196, 578, 30, 14, P.ink("wall", 0))
    s.p(path([(196, 578), (230, 578), (220, 570), (200, 570)]), P.ink("roof", 1))
    g.cable_car(s, P, (212, 572), (372, 326), cabins=(0.28, 0.62), sag=0.04, cabin=12, body="#d8402a",
                name="teleferiqo")
    landmarks = [
        (712, 970, 1070, lambda s_, P_, L: dome_church(s_, P_, 980, 712, 64, L)),
        (780, 290, 520, lambda s_, P_, L: basilica(s_, P_, 300, 780, L)),
        (820, 1170, 1290, lambda s_, P_, L: san_francisco(s_, P_, 1180, 820, 90, L)),
    ]
    tiers(s, P, lights, landmarks)
    # the park at Bellavista: kikuyu slope, the lookout rail, eucalyptus framing, pencos, a kite, people, the flag
    s.p(smooth_path([(-20, 880), (300, 866), (700, 900), (1100, 884), (1640, 860), (1640, 1040), (-20, 1040)]),
        P.ink("meadow", 0))
    s.p(smooth_path([(-20, 940), (500, 930), (1000, 956), (1640, 930), (1640, 1040), (-20, 1040)]), P.ink("meadow", 1))
    s.p(smooth_path([(560, 1040), (640, 960), (760, 900), (800, 892), (700, 960), (660, 1040)]), P.ink("far", 0))
    for k, (x, y, h) in enumerate([(1470, 900, 420), (1560, 920, 360), (60, 900, 380)]):
        eucalyptus(s, P, x, y, h, seed=k + 3)
    for k, (x, y, h) in enumerate([(200, 960, 60), (1360, 950, 54), (1240, 990, 40)]):
        penco(s, P, x, y, h, seed=k)
    with g.mark(s, "lookout-people", "people"):
        g.person(s, P, 860, 904, 56, coat=P["flag_red"] if not P.night else P.ink("roof", 1), pack=False, light=lt)
        g.person(s, P, 900, 908, 40, coat=P["flag_yellow"] if not P.night else P.ink("wall", 2), pack=False, light=lt)
    if not P.night:
        with g.mark(s, "kite", "flags"):
            kx, ky = 640, 500
            s.p(path([(kx, ky - 22), (kx + 16, ky), (kx, ky + 26), (kx - 16, ky)]), P["kite"])
            s.p(path([(kx, ky - 22), (kx + 16, ky), (kx, ky + 26)]), P["flag_yellow"])
            s.add(f'<path d="M{kx},{ky + 26} Q{kx + 140},{ky + 240} 904,{878}" stroke="{P.deep("rock")}" '
                  f'stroke-width="2.5" fill="none"/>')
    # Ecuador's flag (yellow double, blue, red) on the lookout
    with g.mark(s, "ecuador-flag", "flags"):
        fx, fy, fh = 1000, 902, 150
        s.rect(fx - 1.5, fy - fh, 3, fh, P.deep("rock"))
        fw = 62
        s.rect(fx + 1.5, fy - fh, fw, 20, P["flag_yellow"])
        s.rect(fx + 1.5, fy - fh + 20, fw, 10, P["flag_blue"])
        s.rect(fx + 1.5, fy - fh + 30, fw, 10, P["flag_red"])
    if P.night:
        # the city as a field of sodium lights in lines up the slopes (ref-6), red lights on Cruz Loma
        with g.mark(s, "city-lights", "lights"):
            for (lx, ly, rr) in lights:
                s.circle(lx, ly, rr, P["lamp"])
            r = random.Random(8)
            for (ax, ay, bx, by) in [(40, 860, 360, 650), (520, 880, 760, 640), (880, 870, 1100, 650),
                                     (1300, 860, 1520, 640)]:
                for k in range(12):
                    t = k / 11.0
                    g.lamp(s, P, ax + (bx - ax) * t + r.uniform(-3, 3), ay + (by - ay) * t, r=2.2)
        with g.mark(s, "antenna-lights", "lights"):
            for (_, ax, ay) in alights:
                g.glow(s, ax, ay, 7, "#ff3a2a", 0.4, steps=2)
                s.circle(ax, ay, 2.4, "#ff4a3a")
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    hours = tuple(sys.argv[1:]) or ("noon", "night", "dawn")
    g.render_set(build, PEAK, hours=hours, wall_mode="noon" if "noon" in hours else None,
                 out=os.environ["GA_OUT"], layers=True)
