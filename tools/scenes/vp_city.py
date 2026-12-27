"""Victoria Peak: Hong Kong Island's skyline and the harbour boats at their true size. Usage: python3 vp_city.py <repo>

The view (extension/data/mountains/victoria-peak.json): eye at 1 m on the Tsim Sha Tsui waterfront, looking at
azimuth 235.28 with 36.364 px/deg across and 41.178 px/deg up (1600x900 frame, horizon y 660). The Peak (552 m) is
3.55 km away, so its summit stands about 368 px above the water; Two IFC (412 m) is only 1.84 km away, so it stands
about 518 px tall and rises above the summit, as every photograph from the Avenue of Stars shows (references
victoria-peak/ref-1..6, notes.md). Each district is sized at its own distance from the real heights of its towers:

    px = atan(metres / distance) in degrees * 41.178

There are no houses at the city's distance, so nothing to exaggerate against: the scale rule
(tower = house x (metres / 7) ** 0.75) leaves things of 100 m and more at their true size; only the small things
(waterfront sheds, the sampan) keep a little extra size so they read. Boats are sized the same way at a distance
per lane (far lanes higher in the frame). Widths follow real footprints (30-55 m towers).
"""
import json, math, os, sys

repo = sys.argv[1]
P = os.path.join(repo, "extension/data/scenes/victoria-peak.json")
PX_DEG_Y, PX_DEG_X = 41.178, 36.364


def px(metres, km):
    return math.degrees(math.atan(metres / (km * 1000))) * PX_DEG_Y


def wpx(metres, km):
    return math.degrees(math.atan(metres / (km * 1000))) * PX_DEG_X


def r1(v):
    return round(v, 1)


s = open(P).read()
d = json.loads(s)
sky = next(e for e in d["elements"] if e["type"] == "skyline")
L = sky["layers"]

# districts: (layer index, distance km, [[x, typical tower height m]...]); the renderer draws each building at
# 0.6-1.0 of the profile and a few 20-45 % taller, so the profile is the district's upper run of towers
DISTRICTS = {
    2: (2.15, [[-20, 150], [80, 175], [180, 130]]),                       # Wan Chai west / Admiralty east
    3: (2.05, [[180, 150], [240, 190], [300, 200], [360, 170], [420, 120]]),  # Admiralty (Lippo, Far East Finance)
    4: (1.75, [[430, 110], [520, 125], [600, 30], [880, 40]]),            # Tamar: CGO, then the open harbourfront
    5: (1.95, [[890, 150], [950, 225], [1020, 215], [1110, 165]]),        # Central (Exchange Sq, Jardine House)
    6: (2.2, [[1120, 170], [1170, 195], [1240, 160], [1300, 130]]),       # Sheung Wan
    7: (2.6, [[1310, 130], [1460, 115], [1620, 95]]),                     # lower Western
}
for li, (km, prof) in DISTRICTS.items():
    L[li]["profile"] = [[x, r1(px(m, km))] for x, m in prof]
    # towers 28-50 m across, a few wider podiums; gaps are streets
    L[li]["width"] = [r1(wpx(28, km)), r1(wpx(50, km))]
    L[li]["gap"] = [2, 12] if li != 4 else [10, 40]
    # at true size a floor is about 4 px, so the punched windows would turn into a speckle; keep the facades as
    # calm as the small skyline was (the user's ideal): coarser window rows, and fewer facades with day windows
    L[li]["windows"] = 1.8
    # the profile is the upper run already; few extra-tall blocks, so no plain block outgrows the summit
    L[li]["tall"] = 0.03
sky["dayWindows"] = 0.45
# Mid-Levels: residential towers of 100-200 m standing 100-250 m up the slope, a hazed carpet to about half the
# mountain's height above the water (notes.md); each tower ~30 m across at about 2.6 km
for li in (0, 1):
    L[li]["climb"] = 0.5
    L[li]["width"] = [r1(wpx(26, 2.6)), r1(wpx(42, 2.6))]
# the waterfront sheds and piers (8-15 m at 1.7 km, drawn a little larger so they read)
L[8]["height"] = [r1(px(12, 1.7)), r1(px(22, 1.7))]

LANDMARKS = {  # asset: (x from the bearing, distance km, asset height m)
    "city/highrise-b": (277, 2.05, 367),        # Bank of China Tower to the mast tips
    "city/ifc-a": (1020, 1.84, 412),            # Two IFC, bearing 241.5
    "city/the-center-a": (1164, 2.23, 346),     # The Center, bearing 245.3
    "structure/observation-wheel-a": (790, 1.56, 60),
}
for lm in sky["landmarks"]:
    x, km, m = LANDMARKS[lm["asset"]]
    lm["x"], lm["h"] = x, r1(px(m, km))

# boats: a distance per lane (Star Ferry 40 m long, 10 m tall in the asset; the asset is drawn 1.5 x size px tall)
LANES = {  # y: (distance m, true height m of the asset drawn)
    682: (1700, 14),   # a coaster near the far shore
    700: (1300, 10),
    716: (1000, 10),
    726: (900, 2.4),   # sampan, drawn twice its height so it reads
    758: (650, 10),
    822: (520, 20),    # the red-sailed junk
}
for lane in next(e for e in d["elements"] if e["type"] == "boats")["lanes"]:
    dist, hm = LANES[lane["y"]]
    if lane["asset"] == "boat/ferry-a":
        # the ferry asset is stubbier than a Star Ferry (72 x 30): size it by its 40 m length, drawn 3.6 x size long
        lane["size"] = r1(wpx(40, dist / 1000) / 3.6)
    else:
        lane["size"] = r1(px(hm, dist / 1000) / 1.5)

open(P, "w").write(json.dumps(d, indent=1, ensure_ascii=False) + ("\n" if s.endswith("\n") else ""))
for li in DISTRICTS:
    print(li, L[li]["profile"], L[li]["width"])
print("landmarks", [(lm["asset"], lm["x"], lm["h"]) for lm in sky["landmarks"]])
print("boats", [(l["y"], l["size"]) for l in next(e for e in d["elements"] if e["type"] == "boats")["lanes"]])
