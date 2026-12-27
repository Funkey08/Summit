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


# The steeple's east side. GLO-30 (30 m cells, plus the summit lift) smears the top into a broad cone; both
# photographs from the falls (Jernberg, salomon10, mapped into the frame by their own summit and foot) put the
# east side 40-60 units lower between x 830 and 1050, with the ledge at the top of the lower cliff band at about
# (935, 446). The west side already matches them within about 10 units, so only x 772..1260 is redrawn.
PROFILE = [[772, ridge_y(772)], [790, 291], [815, 316], [845, 360], [875, 401], [905, 430], [935, 444],
           [975, 462], [1030, 497], [1100, 535], [1180, 568], [1260, ridge_y(1260)]]


# hand-set steps in the foot of each stratum (rock breaks off in ledges, never a ruler line)
CAP_STEPS = {640: 3, 680: 6, 700: 6, 740: -2, 800: 4, 820: 4, 860: -3, 900: 2}
MID_STEPS = {600: -2, 660: 3, 700: 3, 760: -3, 840: 2, 880: 5, 920: 5}
LOW_STEPS = {620: 2, 700: -2, 740: 1}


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
        # the layered basalt: a rock cap with two thinner bands and green ledges between, and the low cliff
        # band on the east shoulder (both photographs)
        "bands": [
            {"points": band(250, 318, 600, 920, steps=CAP_STEPS), "material": "ash", "haze": 0.0},
            {"points": band(330, 349, 560, 960, steps=MID_STEPS), "material": "ash", "haze": 0.0},
            {"points": band(362, 370, 560, 770, bow=10, steps=LOW_STEPS), "material": "ash", "haze": 0.02},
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
        # lowland falls to the estuary and Grundarfjordur bay opens behind it
        {"type": "bank", "name": "lowland", "ink": GRASS, "mix": ["ground0", 0.12],
         "points": [[-20, 666], [300, 667], [700, 668], [960, 670], [1080, 680], [1200, 697], [1360, 706], [1620, 711]]},
        {"type": "meadows", "on": "lowland", "seasons": ["spring", "summer", "autumn"],
         "patches": [[520, 22, 160, 6, "dry", 0.4], [980, 30, 130, 5, "dry", 0.3], [240, 50, 120, 6, "hay", 0.3]]},
        # the terrace the river crosses before the falls
        {"type": "bank", "name": "terrace", "ink": GRASS, "mix": ["ground1", 0.25],
         "points": [[-20, 744], [200, 741], [420, 746], [640, 752], [860, 754], [1080, 749], [1320, 742], [1620, 736]]},
        {"type": "meadows", "on": "terrace", "seasons": ["spring", "summer", "autumn"],
         "patches": [[1040, 12, 120, 6, "dry", 0.45], [1380, 9, 90, 4, "dry", 0.35]]},
        {"type": "river", "on": "terrace", "points": [[-20, 12], [140, 16], [300, 24], [420, 31]],
         "width": [10, 24], "reflect": True},
        # the dark basalt step the river falls over, only round the falls
        # (depth -24: banks draw by their highest point, and the pool's far end rises above this lip)
        {"type": "bank", "name": "gorge", "ink": "rock2", "mix": ["leaf.moss.2", 0.3], "depth": -24,
         "points": [[-20, 792], [120, 790], [240, 786], [340, 783], [400, 787], [470, 784], [530, 787], [590, 790],
                    [615, 818], [640, 852], [680, 930], [1620, 950]]},
        {"type": "plan", "on": "gorge", "shapes": [
            {"ink": "snow0", "mix": ["water", 0.2], "points": curtain((370, 785), (366, 858), 50, 76)},
            {"ink": "snow0", "mix": ["water", 0.2], "points": curtain((437, 786), (444, 856), 44, 70)},
            {"ink": "snow0", "mix": ["water", 0.2], "points": curtain((560, 790), (566, 850), 24, 40)},
        ]},
        # the pool under the falls and the stream draining right, away toward the estuary
        {"type": "bank", "name": "pool", "ink": "water", "mix": ["glitter", 0.1],
         "points": [[-20, 960], [240, 950], [300, 858], [420, 853], [560, 847], [740, 846], [940, 838],
                    [1140, 822], [1320, 800], [1480, 782], [1620, 774]]},
        {"type": "plan", "on": "pool", "shapes": [
            {"ink": "snow0", "mix": ["water", 0.35], "points": [[318, 859], [370, 854], [460, 853], [500, 858], [460, 866], [350, 867]]},
            {"ink": "snow0", "mix": ["water", 0.35], "points": [[538, 850], [566, 848], [598, 851], [580, 857], [548, 857]]},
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
