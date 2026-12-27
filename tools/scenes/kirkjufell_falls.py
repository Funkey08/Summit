"""Kirkjufell from the knoll above Kirkjufellsfoss: writes extension/data/scenes/kirkjufell.json.

Frame facts (extension/data/mountains/kirkjufell.json): summit (760, 280), horizon 660, sea line 663.4,
hero ridge 600->466, 700->330, 900->367, 1000->443, 1100->522, 1200->577; near DEM layer (the lowland
between the falls and the mountain's foot) 597 under the summit, falling to 711-724 on the right, where the
bay shows between it and the far shore. Photo -> frame: x' = 760 + (x - 540) * 1.75, y' = 280 + (y - 120) * 1.75
for salomon10's 'Kirkjufell mit Kirkjufellfoss' (1280 px wide); the falls sit below the frame's bottom in
that mapping, so the foreground (terrace, falls, pool, stream) is compressed into the frame's lowest 170 units.
"""
import json
import os

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
OUT = os.path.join(ROOT, "extension", "data", "scenes", "kirkjufell.json")
MOUNTAIN = json.load(open(os.path.join(ROOT, "extension", "data", "mountains", "kirkjufell.json")))
GRASS = {"summer": "mat.meadow", "default": "mat.moor"}       # Iceland greens late: brown heath outside summer
HERB = {"summer": "meadow", "default": "moor"}
# winter: the whole mountain white with its basalt bands standing out dark (a snow cap would paint over them)
HERO = {"summer": "meadow", "winter": "snowfield", "default": "moor"}


def ridge_y(x):
    r = MOUNTAIN["layers"][MOUNTAIN["peakLayer"]]["ridge"]
    j = x / 4.0
    i = int(j)
    return round(r[i] + (r[min(i + 1, len(r) - 1)] - r[i]) * (j - i), 1)


def near_y(x):
    r = MOUNTAIN["layers"][-1]["ridge"]
    j = x / 4.0
    i = int(j)
    return r[i] + (r[min(i + 1, len(r) - 1)] - r[i]) * (j - i)


# the lowland's edge: the old line (661 west, falling to the bay east), lifted 2 units over the near layer
# wherever that layer stands above it, so none of the layer shows
_OLD = [[-20, 661], [300, 661], [700, 661.5], [940, 662], [1060, 676], [1200, 697], [1360, 706], [1620, 711]]


def _old_y(x):
    for (x0, y0), (x1, y1) in zip(_OLD, _OLD[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return _OLD[-1][1]


LOWLAND = [[x, round(min(_old_y(x), near_y(min(max(x, 0), 1596)) - 2), 1)] for x in range(-20, 1621, 20)]


# The steeple's east side. GLO-30 (30 m cells, plus the summit lift) smears the top into a broad cone; both
# photographs from the falls (Jernberg, salomon10, mapped into the frame by their own summit and foot) put the
# east side 40-60 units lower between x 830 and 1050, with the ledge at the top of the lower cliff band at about
# (935, 446). The west side already matches them within about 10 units, so only x 772..1260 is redrawn.
#
# Cycle 2: the west side is redrawn too (x 120..760). Jernberg's photo (CC0) measured at its own scale (summit
# (565, 42), foot line y 235, so 1 photo px = 1.99 units) gives a steep, nearly straight upper cone to a waist at
# 45 % of the height, then a concave brim; the west side is the steeper, shorter one and the east side keeps its
# ledge, so the hat leans. The DEM's west side was broader than the photo above the waist and longer at the foot.
# The east side follows the photo's convex shoulder above the ledge (photo (320, 60) -> (869, 353), (330, 80) ->
# (889, 392), (360, 105) -> (949, 442)), which also keeps the OSM trail on the rock (it reached x 891 at y 379
# and x 922 at y 430, outside the cycle-1 outline).
WEST = [[120, ridge_y(120)], [240, 652], [330, 636], [400, 614], [470, 588], [540, 556], [600, 520], [640, 490],
        [664, 462], [682, 432], [698, 396], [714, 356], [731, 318], [746, 292], [757, 279]]
PROFILE = WEST + [[763, 278], [772, 283], [790, 293], [812, 312], [850, 334], [872, 350], [890, 368], [902, 390],
                  [916, 414], [936, 428], [958, 442], [985, 460], [1030, 494], [1100, 535], [1180, 568],
                  [1260, ridge_y(1260)]]


# hand-set steps in the foot of each stratum (rock breaks off in ledges, never a ruler line)
CAP_STEPS = {720: 3, 760: -2, 800: 4}
S1_STEPS = {700: -2, 740: 3, 800: 3, 840: -2}
S2_STEPS = {680: 2, 720: 4, 780: -3, 860: 3}
S3_STEPS = {660: -2, 700: 3, 760: 3, 840: -3, 900: 2}
WAIST_STEPS = {620: 2, 660: 4, 720: -3, 800: 3, 880: 5, 940: 4, 1000: -2}


def band(y_top, y_bot, x0, x1, bow=8.0, step=20, steps=None):
    """A horizontal stratum across the cone: contours seen from below bow up where the face is nearest."""
    steps = steps or {}

    def y(base, x):
        u = (x - 760) / 240.0
        return round(base + bow * u * u, 1)
    xs = list(range(x0, x1 + 1, step))
    top = [[x, y(y_top, x)] for x in xs]
    bot = [[x, round(y(y_bot, x) + steps.get(x, 0), 1)] for x in reversed(xs)]
    return top + bot


def curtain(lip, foot, wl, wf):
    """A fall of water: a lip (x, y) and a foot (x, y); it pours over the lip, hangs nearly straight, and
    spreads into spray at the foot (the sides bow out low down)."""
    (lx, ly), (fx, fy) = lip, foot
    h = fy - ly
    pts_r, pts_l = [], []
    for k, (t, w) in enumerate([(0.0, wl), (0.12, wl * 1.04), (0.55, wl * 1.08 + (wf - wl) * 0.2),
                                (0.85, wl + (wf - wl) * 0.6), (1.0, wf)]):
        x = lx + (fx - lx) * t
        y = ly + h * t
        pts_r.append([round(x + w / 2, 1), round(y, 1)])
        pts_l.append([round(x - w / 2, 1), round(y, 1)])
    return pts_r + pts_l[::-1]


def fall(lip, foot, wl, wf, shade=0.38):
    """A curtain and its shaded side: the left strip (the light comes from the right in this view) in a
    deeper water tone, as a second flat shape over the lit curtain."""
    lit = curtain(lip, foot, wl, wf)
    n = len(lit) // 2
    right, left = lit[:n], lit[n:][::-1]
    inner = [[round(l[0] + (r[0] - l[0]) * shade, 1), l[1]] for l, r in zip(left, right)]
    # the water bulges over the lip: the top edge arches 3 units up in the middle
    bulge = [round((right[0][0] + left[0][0]) / 2, 1), round(lip[1] - 3, 1)]
    lit = right + left[::-1] + [bulge]
    return [{"ink": "snow0", "mix": ["water", 0.18], "points": lit},
            {"ink": "snow0", "mix": ["water", 0.5], "points": inner + left[::-1]}]


# Kirkjufellsfoss (Jernberg, salomon10, ref-1..4): the broad fall drops over the lip, lands on a basalt step
# and falls again, wider, into the pool; the narrow fall beside it does the same in two short drops.
# A spray band hangs at the foot of both. Frame: lip 785, step 810..816, pool 856.
FALLS = (fall((404, 785), (400, 810), 74, 96) + fall((566, 788), (566, 810), 18, 24)
         + fall((402, 816), (400, 862), 94, 122)
         + fall((566, 816), (570, 856), 24, 42))
# where the upper tier lands on the step: white water across the ledge, wider than the curtain above it
FOAM = "snow0"
FALLS += [{"ink": FOAM, "mix": ["water", 0.12], "points": [[348, 819], [350, 811], [368, 808], [390, 810], [412, 807],
                                                       [436, 809], [450, 811], [454, 819], [430, 817], [400, 818], [370, 817]]},
          {"ink": FOAM, "mix": ["water", 0.12], "points": [[553, 818], [556, 810], [566, 808], [578, 810], [582, 818], [568, 821]]}]
SPRAY = [[300, 868], [302, 856], [318, 851], [340, 848], [364, 845], [392, 849], [414, 851], [430, 848], [452, 845],
         [474, 849], [494, 852], [526, 852], [550, 849], [570, 846], [592, 848], [608, 853], [612, 860], [580, 868],
         [450, 872]]
# the spray's crown rises over the curtains' feet; plans are clipped to their bank, so the part above the pool's
# edge is drawn on the gorge (same ink: the two read as one band)
FALLS += [{"ink": "snow0", "mix": ["water", 0.3], "points": SPRAY[:18] + [[612, 866], [300, 866]]}]


scene = {
    "note": ("Kirkjufell from the knoll on the east bank just above Kirkjufellsfoss (the postcard view, looking "
             "north): the steeple of the mountain's narrow south end, green grass slopes with dark layered basalt "
             "bands and green ledges near the top; the lowland of grass and moss-brown heath between the falls "
             "and its foot, no trees; Grundarfjordur bay at the right, with the far shore's hills; in front, "
             "Kirkjufellsa running in from the left over the dark rock lip of the falls (a broad fall and a "
             "narrow one beside it) into the pool, which drains right toward the estuary; the near grass bank "
             "the photographers stand on. Grundarfjordur town lies east, out of this frame. A midsummer night "
             "climb: the sun sets about midnight."),
    "winterGround": "snow",
    "mountain": {
        "profile": PROFILE,
        "material": HERO,
        "materialHaze": 0.02,
        "snow": {"line": 0},
        "near": {"material": HERO, "rock": False},
        "shade": 0.35,
        "faces": [{"x": 760, "side": "auto", "strength": 0.35, "depth": 0.55}],
        # the layered basalt across the upper half (Jernberg, salomon10): a dark top, three thinner strata with
        # green ledges between, and the thick waist band where the steep cone meets the brim
        "bands": [
            {"points": band(250, 292, 680, 840, step=20, steps=CAP_STEPS), "material": "ash", "haze": 0.0},
            {"points": band(314, 326, 660, 860, steps=S1_STEPS), "material": "ash", "haze": 0.0},
            {"points": band(348, 366, 640, 900, steps=S2_STEPS), "material": "ash", "haze": 0.0},
            {"points": band(392, 402, 620, 940, steps=S3_STEPS), "material": "ash", "haze": 0.0},
            {"points": band(428, 456, 580, 1040, bow=10, steps=WAIST_STEPS), "material": "ash", "haze": 0.0},
        ],
    },
    "water": {"reflect": False, "wind": 4, "glitter": True},
    "clouds": [
        {"asset": "cloud/stratus-a", "alt": 900, "f": 4, "x": 1320, "night": True},
        {"asset": "cloud/cumulus-a", "alt": 1300, "f": 8, "x": 260, "day": True},
        {"asset": "cloud/stratus-b", "alt": 1100, "f": 6, "x": 1520},
    ],
    "birds": [
        {"kind": "soar", "cx": 1120, "cy": 470, "R": 70, "om": 0.2, "a0": 0.6, "w": 14},
        {"kind": "flock", "n": 5, "x0": 1250, "y0": 640, "v": 30, "spread": 22, "w": 7, "seed": 3},
    ],
    "elements": [
        # the heath between the falls and the mountain's foot; it hides the sea except on the right, where the
        # lowland falls to the estuary and Grundarfjordur bay opens behind it. Cycle 2: its edge climbs over the
        # DEM's near layer (x 320..1080, top 595 under the summit), which showed as a darker lens with a ruler-
        # straight foot on the 661 line; the heath now rises to the mountain's foot in one tone.
        {"type": "bank", "name": "lowland", "ink": GRASS, "mix": ["ground0", 0.12], "points": LOWLAND},
        # the terrace the river crosses before the falls
        {"type": "bank", "name": "terrace", "ink": GRASS, "mix": ["ground1", 0.25],
         "points": [[-20, 744], [200, 741], [420, 746], [640, 752], [860, 754], [1080, 749], [1320, 742], [1620, 736]]},
        {"type": "river", "on": "terrace", "points": [[-20, 6], [150, 10], [290, 20], [370, 32], [420, 40]],
         "width": [8, 34], "reflect": True},
        # the dark basalt step the river falls over, only round the falls
        # (depth -24: banks draw by their highest point, and the pool's far end rises above this lip)
        {"type": "bank", "name": "gorge", "ink": "rock2", "mix": ["leaf.moss.2", 0.3], "depth": -24,
         "points": [[-20, 792], [120, 790], [240, 786], [340, 783], [400, 787], [470, 784], [530, 787], [590, 790],
                    [615, 818], [640, 852], [680, 930], [1620, 950]]},
        {"type": "plan", "on": "gorge", "shapes": FALLS},
        # the pool under the falls and the stream draining right, away toward the estuary
        {"type": "bank", "name": "pool", "ink": "water", "mix": ["glitter", 0.1],
         "points": [[-20, 960], [240, 950], [300, 858], [420, 853], [560, 847], [740, 846], [940, 838],
                    [1140, 822], [1320, 800], [1480, 782], [1620, 774]]},
        {"type": "plan", "on": "pool", "shapes": [
            {"ink": "snow0", "mix": ["water", 0.3], "points": SPRAY},
        ]},
        # the near grass bank the photographers stand on
        {"type": "bank", "name": "near", "ink": GRASS, "mix": ["ground2", 0.3],
         "points": [[-20, 900], [200, 906], [380, 944], [560, 902], [760, 886], [960, 868], [1160, 842], [1360, 813], [1620, 796]]},
        {"type": "rocks", "on": "near", "species": [["rock/boulder-a", None, 1], ["rock/boulder-b", None, 1]],
         "at": [[905, 4.5], [1180, 3.5]], "sink": [3, 6]},
        {"type": "foreground", "side": "right", "rise": 120, "reach": 0.3, "ink": GRASS, "mix": ["ground2", 0.45],
         "points": [[0, 128], [120, 118], [260, 86], [380, 40], [460, 0]],
         "items": [{"asset": "rock/boulder-c", "h": 96, "x": 120}, {"asset": "rock/boulder-a", "h": 34, "x": 250}]},
        {"type": "grass", "count": 14, "h": 22, "material": "tussock"},
    ],
}

with open(OUT, "w") as f:
    json.dump(scene, f, indent=1, ensure_ascii=False)
    f.write("\n")
print("wrote", os.path.normpath(OUT))
