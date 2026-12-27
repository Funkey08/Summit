#!/usr/bin/env python3
"""Death Mountain (The Legend of Zelda), a hand-made fictional peak.

There is no elevation data: every ridge, the trail and the composition are drawn by hand
in the 1600 x 900 design frame, after views across Hyrule Field toward Eldin in Breath of
the Wild and Ocarina of Time (references cited in the night record). The art is an original
block-art scene in the app's own vocabulary; nothing is traced from game art.

Writes extension/data/mountains/death-mountain.json, extension/data/scenes/death-mountain.json
and the catalog entry (inserted in build.py order: minutes, then elevation). Run from the repo root:
    python3 tools/scenes/death_mountain.py
"""
import json
import math
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA = os.path.join(ROOT, "extension", "data")

PID = "death-mountain"
ELEV = 4180            # fictional: tall enough to read as the roof of Hyrule
VIEW_ELEV = 520
DIST_KM = 24.0
HORIZON = 660
PX_X = 28.571          # fov 56
PX_Y = 46.0            # exaggeration 1.61: "unnaturally steep" without changing the character
CX = 1035              # crater centre
BASE = 652             # the cone's foot, just above eye level (it stands on the Eldin plateau)
SUMMIT = (992.0, 262.0)

XS = [i * 4 for i in range(401)]


def gauss(x, c, w):
    return math.exp(-((x - c) / w) ** 2)


def lerp_pts(pts, x):
    """Piecewise-linear y through hand points sorted by x (clamped at the ends)."""
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            u = (x - x0) / (x1 - x0)
            return y0 + (y1 - y0) * u
    return pts[-1][1]


def smooth(ys, n=2):
    out = list(ys)
    for _ in range(n):
        out = [out[0]] + [(out[i - 1] + 2 * out[i] + out[i + 1]) / 4 for i in range(1, len(out) - 1)] + [out[-1]]
    return out


# --- ridges, far to near --------------------------------------------------------------

def far_range(x):
    """Distant ranges (40-90 km): the Hyrule Ridge low on the left, Eldin's far ranges right."""
    y = 640
    y -= 22 * gauss(x, 120, 150) + 14 * gauss(x, 380, 120)
    y -= 34 * gauss(x, 1420, 160) + 26 * gauss(x, 1580, 90) + 16 * gauss(x, 620, 90)
    return y


# Crater rim, hand drawn: the summit is the left (west) rim, a shallow notch over the
# crater, a lower right rim. Outside the rim the flanks fall as a concave stratovolcano
# profile, steep under the rim, flaring into a broad apron.
RIM = [(966, 270), (980, 263.5), (992, 262), (1006, 265), (1016, 276), (1030, 284), (1046, 285),
       (1060, 281), (1072, 272), (1084, 268.5), (1098, 272)]
RIM_L, RIM_R = RIM[0], RIM[-1]


def hero(x):
    if RIM_L[0] <= x <= RIM_R[0]:
        return lerp_pts(RIM, x)
    if x < RIM_L[0]:
        d, y0, L = RIM_L[0] - x, RIM_L[1], 205.0
    else:
        d, y0, L = x - RIM_R[0], RIM_R[1], 185.0
    y = BASE - (BASE - y0) * math.exp(-d / L)
    y -= 13 * gauss(x, 770, 34)          # a parasitic cone on the west flank
    y -= 20 * gauss(x, 1335, 70)         # the east shoulder above Goron City
    return y


def foothills(x):
    """Eldin's volcanic foothills (10-18 km): a craggy bank of lava plugs and broken crests
    round the cone's foot (BotW's Eldin edge, ref-1), dipping in a gap below the west flank
    where the trail starts."""
    pts = [(-20, 584), (60, 566), (120, 576), (170, 556), (230, 582), (300, 566), (350, 586),
           (420, 568), (470, 580), (540, 602), (600, 626), (660, 642), (720, 648), (800, 648),
           (880, 642), (960, 634), (1040, 626), (1120, 614), (1190, 598), (1240, 574), (1290, 552),
           (1330, 562), (1370, 548), (1420, 576), (1480, 566), (1540, 586), (1620, 574)]
    return lerp_pts(pts, x)


def knolls(x):
    """Hyrule Field's far edge (4-10 km): a lower bank of rounded green-brown knolls in front
    of the foothills (the soft hills of ref-1's middle ground), clear of the trail's gap."""
    y = 664
    y -= 40 * gauss(x, 140, 120) + 26 * gauss(x, 420, 95) + 12 * gauss(x, 600, 60)
    y -= 30 * gauss(x, 1170, 110) + 40 * gauss(x, 1470, 130) + 22 * gauss(x, 1640, 90)
    return y


def near_field(x):
    """Hyrule Field's nearest swells (0.5-8 km): green rolls, higher on the left."""
    pts = [(-20, 664), (120, 660), (260, 668), (420, 680), (560, 688), (700, 692), (860, 690),
           (1000, 686), (1160, 690), (1320, 684), (1460, 676), (1620, 672)]
    return lerp_pts(pts, x)


def ridge(fn, n=2):
    return [round(v, 1) for v in smooth([fn(x) for x in XS], n)]


# --- trail: the spiral up the outer slope ---------------------------------------------

def elev_at(y):
    return VIEW_ELEV + 180 + (BASE - y) / (BASE - SUMMIT[1]) * (ELEV - VIEW_ELEV - 180)


# (x, y, visible): Foothill Stable in the gap, east across the apron to Goron City on the
# east shoulder, a switchback, west up to the Bridge of Eldin, a long traverse back east
# across the face (drawn dashed like every other leg), out onto the cannon terraces on the
# east face, switchbacks to the west rim.
WAY = [
    (688, 634, 1), (730, 618, 1), (800, 596, 1), (900, 566, 1), (1010, 536, 1), (1120, 510, 1),
    (1212, 492, 1),                                     # Goron City
    (1188, 474, 1), (1120, 462, 1), (1030, 448, 1), (950, 436, 1),
    (902, 430, 1),                                      # Bridge of Eldin
    (884, 422, 1), (878, 414, 1), (930, 398, 1), (1010, 384, 1), (1080, 372, 1), (1112, 364, 1),
    (1118, 352, 1),                                     # cannon terraces
    (1080, 338, 1), (1044, 326, 1), (1074, 312, 1), (1060, 298, 1), (1020, 292, 1),
    (1000, 276, 1), (SUMMIT[0], SUMMIT[1] + 1, 1),
]
CAMPS = [("Foothill Stable", 0), ("Goron City", 6), ("Bridge of Eldin", 11), ("Cannon terraces", 18)]
M_PER_PX = DIST_KM * 1000 * math.radians(1 / PX_X)


def trail():
    # resample along the polyline every ~3 frame units
    pts = []
    for (x0, y0, v0), (x1, y1, v1) in zip(WAY, WAY[1:]):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 4))
        for k in range(n):
            u = k / n
            pts.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, v0 if u < 0.5 else v1))
    pts.append(WAY[-1])
    # 3-D length: horizontal from the frame, vertical from the elevation
    dist = [0.0]
    for a, b in zip(pts, pts[1:]):
        h = math.hypot(b[0] - a[0], 0.0) * M_PER_PX * 2.2   # traverses wind round the cone
        dz = elev_at(b[1]) - elev_at(a[1])
        dist.append(dist[-1] + math.hypot(h, dz, 40))
    tot = dist[-1]
    out = []
    for (x, y, v), d in zip(pts, dist):
        e = ELEV if (x, y) == (SUMMIT[0], SUMMIT[1] + 1) else round(elev_at(y))
        out.append([round(x, 1), round(y, 1), e, v, round(d / tot, 5)])
    out[-1][2] = ELEV
    out[-1][4] = 1.0
    # camp t from the waypoint index
    wt = []
    acc = 0
    idx = [0]
    for (x0, y0, _), (x1, y1, _) in zip(WAY, WAY[1:]):
        acc += max(2, int(math.hypot(x1 - x0, y1 - y0) / 4))
        idx.append(acc)
    camps = [{"name": n, "elevation": out[idx[i]][2], "t": out[idx[i]][4]} for n, i in CAMPS]
    camps[0]["t"] = 0.0
    return out, camps


def main():
    pts, camps = trail()
    tg = {c["name"]: c["t"] for c in camps}
    # a night push: leave the stable late afternoon, supper and a rest at Goron City, cross the
    # Bridge of Eldin by lamplight and reach the rim after midnight, under the crater's glow
    clock = [[0.0, 16.0], [tg["Goron City"], 19.2], [round(tg["Goron City"] + 0.001, 5), 21.0],
             [tg["Bridge of Eldin"], 22.4], [tg["Cannon terraces"], 24.0], [1.0, 25.5]]
    layers = [
        {"km": [40.0, 90.0], "ridge": ridge(far_range, 3)},
        {"km": [18.0, 30.0], "ridge": ridge(hero, 1)},
        {"km": [8.0, 18.0], "ridge": ridge(foothills, 1)},
        {"km": [0.5, 8.0], "ridge": ridge(near_field, 4)},
    ]
    m = {
        "schema": 1, "id": PID, "name": "Death Mountain",
        "country": "Hyrule", "countryCode": "XH", "region": "Fictional",
        "lat": 35.0, "lon": -140.0, "elevation": ELEV, "minutes": 60, "biome": "volcanic",
        "custom": False, "fictional": True,
        "source": "Hand-drawn after The Legend of Zelda (Breath of the Wild, Ocarina of Time); no elevation data",
        "view": {"name": "Hyrule Field", "lat": 34.8344, "lon": -140.1697, "elevation": VIEW_ELEV, "distanceKm": DIST_KM},
        "projection": {"azimuth": 40.0, "fov": 56.0, "pxPerDegX": PX_X, "pxPerDegY": PX_Y, "horizonY": HORIZON},
        "layers": layers, "peakLayer": 1, "snow": None, "water": None,
        "summit": {"x": SUMMIT[0], "y": SUMMIT[1]},
        "trail": {"name": "Death Mountain Trail", "source": "waypoints", "points": pts, "camps": camps,
                  "clock": clock, "date": "08-20"},
        "attribution": ["Fictional peak drawn by hand after Death Mountain in The Legend of Zelda (Nintendo); "
                        "an original block-art homage, no game assets or elevation data"],
    }
    # sanity: trail points that claim to be visible must lie on the hero and above the foothills
    hr, fr = layers[1]["ridge"], layers[2]["ridge"]
    kr = [knolls(x) for x in XS]
    bad = []
    for x, y, e, v, t in pts:
        i = min(400, max(0, round(x / 4)))
        if y < hr[i] - 0.5 or (v and y > min(fr[i], kr[i]) + 0.5):
            bad.append((x, y, hr[i], fr[i], v))
    print("trail points", len(pts), "camps", camps, "bad", bad[:6], len(bad))
    print("hero min", min(hr), "at x", hr.index(min(hr)) * 4)
    with open(os.path.join(DATA, "mountains", PID + ".json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(m, ensure_ascii=False, separators=(",", ":")))

    entry = {"id": PID, "name": m["name"], "country": m["country"], "countryCode": m["countryCode"],
             "region": m["region"], "lat": m["lat"], "lon": m["lon"], "elevation": ELEV, "minutes": m["minutes"],
             "trail": m["trail"]["name"], "startElevation": camps[0]["elevation"], "biome": m["biome"],
             "view": m["view"]["name"], "clockStart": clock[0][1], "clockEnd": clock[-1][1]}
    cpath = os.path.join(DATA, "catalog.json")
    with open(cpath, encoding="utf-8") as f:
        cat = json.load(f)
    ms = [e for e in cat["mountains"] if e["id"] != PID]
    key = (entry["minutes"], ELEV)  # build.py sorts by (minutes, elevation)
    at = next((i for i, e in enumerate(ms) if (e["minutes"], e["elevation"]) > key), len(ms))
    ms.insert(at, entry)
    cat["mountains"] = ms
    with open(cpath, "w", encoding="utf-8") as f:
        f.write(json.dumps(cat, ensure_ascii=False, indent=2) + "\n")

    with open(os.path.join(DATA, "scenes", PID + ".json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(scene(), ensure_ascii=False, indent=1) + "\n")


# --- composition ------------------------------------------------------------------------

def band(left, right):
    """A stream polygon from a left edge and a right edge (both top to bottom)."""
    return left + list(reversed(right))


def scene():
    # lava streams from the crater notch: thin at the lip, a little wider on the apron
    # (tapering to a point where each flow has cooled, never a cut-off end)
    # Crimson flows (trainRed) with a yellow-hot core (bloomYellow), both far from the trail's
    # accent orange; each flow runs in a gap between trail legs and cools above the next leg,
    # so no flow crosses the trail: west from the rim notch left of the summit path, east from
    # the crater's east lip, right of the upper switchbacks.
    west = band([(982, 266), (972, 290), (958, 318), (944, 346), (936, 370)],
                [(989, 268), (982, 292), (969, 320), (953, 348), (937, 372)])
    west_core = band([(985, 270), (977, 292), (964, 318), (954, 336)], [(987, 271), (980, 293), (966, 320), (955, 337)])
    east = band([(1066, 281), (1086, 296), (1099, 312), (1110, 330)],
                [(1074, 279), (1094, 293), (1107, 310), (1111, 332)])
    east_core = band([(1070, 282), (1089, 296), (1101, 312)], [(1072, 281), (1091, 295), (1103, 311)])
    lip = [(1018, 279), (1040, 283), (1066, 277), (1062, 286), (1040, 289), (1022, 286)]
    # the reddish-brown upper slopes: a smooth lower edge, two long tongues down the spurs
    edge = [(x, 336 + 9 * math.sin((x - 900) / 41) + 22 * gauss(x, 968, 26) + 26 * gauss(x, 1112, 30))
            for x in range(900, 1181, 10)]
    upper = [(900, 250), (1180, 250)] + [(round(x), round(y, 1)) for x, y in reversed(edge)]
    return {
        "note": ("Death Mountain (The Legend of Zelda), a fictional peak drawn by hand: the view across Hyrule "
                 "Field toward Eldin, as in Breath of the Wild and Ocarina of Time. A steep dark basalt cone "
                 "(cinder) with reddish-brown upper slopes, a yellow-hot lip on the crater notch and two short "
                 "crimson lava streams with yellow cores, set between the trail's legs so none crosses it; "
                 "grey-brown volcanic smoke rises out of the crater in a column (five small stacked "
                 "puffs, `smoke: true`, lit by the lava from below at night); Eldin's dark craggy foothills "
                 "round its foot, then a lower bank of rounded olive knolls; in front the green rolls of "
                 "Hyrule Field with broadleaf clumps and a road toward the mountain. Original "
                 "block art; generator tools/scenes/death_mountain.py."),
        "mountain": {
            "material": "cinder", "materialHaze": 0.06,
            "snow": {"line": 0},
            "shade": 0.55, "farShade": 0.5,
            "faces": [{"x": 992, "side": "auto", "strength": 0.5, "depth": 0.75}],
            "facets": False,
            "bands": [
                {"points": upper, "material": "roofRust", "haze": 0.22},
                {"points": west, "material": "trainRed", "haze": 0.0, "glow": 1},
                {"points": east, "material": "trainRed", "haze": 0.0, "glow": 1},
                {"points": west_core, "material": "bloomYellow", "haze": 0.0, "glow": 1},
                {"points": east_core, "material": "bloomYellow", "haze": 0.0, "glow": 1},
                {"points": lip, "material": "bloomYellow", "haze": 0.0, "glow": 1},
            ],
            "near": {"material": "cinder", "rock": False},
        },
        "species": {
            "field": [["tree/broadleaf", "deep", 3], ["tree/broadleaf", "green", 2], ["tree/walnut", "deep", 1.2],
                      ["tree/maple", "green", 0.6]],
            "lone": [["tree/broadleaf", "green", 2], ["tree/walnut", "deep", 1]],
        },
        "clouds": [
            # volcanic smoke rising from the crater (BotW's plume, ref-1; OoT's summit cloud, ref-2):
            # a column of small ash puffs stacked over the crater, narrow at the vent, widening and
            # leaning a little downwind as it rises; grey-brown, lit by the lava from below at night
            {"asset": "cloud/cumulus-b", "alt": 4020, "f": 1, "x": 1040, "scale": 0.4, "smoke": True, "night": True},
            {"asset": "cloud/cumulus-a", "alt": 4160, "f": 1, "x": 1043, "scale": 0.44, "smoke": True, "night": True},
            {"asset": "cloud/cumulus-b", "alt": 4300, "f": 1, "x": 1047, "scale": 0.49, "smoke": True, "night": True},
            {"asset": "cloud/cumulus-a", "alt": 4450, "f": 1, "x": 1053, "scale": 0.55, "smoke": True, "night": True},
            {"asset": "cloud/cumulus-b", "alt": 4610, "f": 1, "x": 1062, "scale": 0.62, "smoke": True, "night": True},
            {"asset": "cloud/cumulus-b", "alt": 3000, "f": 2.6, "x": 260, "day": True, "scale": 0.6},
        ],
        "birds": [
            {"kind": "soar", "cx": 1260, "cy": 470, "R": 90, "om": 0.14, "a0": 0.7, "w": 20},
            {"kind": "flock", "n": 6, "x0": 360, "y0": 620, "v": 38, "spread": 24, "w": 8, "seed": 5},
        ],
        "elements": [
            # the knolls: a lower bank of rounded olive hills between Eldin's dark crags and the green
            # field (ref-1's middle ground), a second value step in depth
            {"type": "bank", "name": "knolls", "ink": "ground2", "mix": ["rock1", 0.4],
             "points": [[x, round(knolls(x), 1)] for x in range(-20, 1641, 40)]},
            {"type": "plain", "name": "field", "y0": 692, "y1": 940, "power": 1.5, "wobble": 6,
             "edge": [[x, round(683 - 5 * math.sin(x / 170) - 4 * gauss(x, 1250, 160) + 3 * gauss(x, 760, 120), 1)]
                      for x in range(-20, 1641, 60)],
             "scale": [1.6, 13.6], "ink": "leaf.green.1", "mix": ["ground0", 0.4]},
            {"type": "meadows", "on": "field", "patches": [[1180, 0.2, 120, 4, "hay", 0.3]]},
            {"type": "road", "on": "field", "points": [[1000, 0.0], [1090, 0.15], [1010, 0.38], [860, 0.7], [760, 1.0]],
             "width": [1.2, 26], "ink": "road"},
            {"type": "clump", "on": "field", "x": 1215, "t": 0.12, "tSpread": 0.02, "n": 6, "spread": 46, "species": "field"},
            {"type": "clump", "on": "field", "x": 880, "t": 0.22, "tSpread": 0.03, "n": 4, "spread": 34, "species": "field"},
            {"type": "clump", "on": "field", "x": 1450, "t": 0.3, "tSpread": 0.03, "n": 3, "spread": 30, "species": "field"},
            {"type": "clump", "on": "field", "x": 640, "t": 0.42, "tSpread": 0.03, "n": 5, "spread": 50, "species": "field"},
            {"type": "scatter", "on": "field", "species": "lone", "n": 9, "power": 1.6, "t": [0.02, 0.7], "haze": 0.15,
             "avoid": [[1215, 0.12, 90], [880, 0.22, 70], [1450, 0.3, 70], [640, 0.42, 90], [1300, 0.16, 60]]},
            {"type": "foreground", "side": "right", "rise": 70, "reach": 0.34, "ink": "ground2",
             "points": [[0, 96], [120, 86], [240, 64], [380, 32], [520, 0]],
             "items": [{"asset": "tree/broadleaf-b", "h": 290, "x": 110, "lean": -2},
                       {"asset": "rock/boulder-b", "h": 46, "x": 300}]},
        ],
    }


if __name__ == "__main__":
    main()
