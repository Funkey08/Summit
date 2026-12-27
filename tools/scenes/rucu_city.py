"""Quito under Rucu Pichincha on one metre scale. Usage: python3 rucu_city.py <repo> [--measure]

The view is from Bellavista (2,858 m) across the Quito valley floor (about 2,790 m at La Carolina), so the eye is
about 70 m above the plain the city stands on. In true eye-level perspective a plain point at distance D lies
H * fy / D below the horizon (fy = pxPerDegY * 180 / pi, frame units per radian), and one metre there is
(y - horizonY) / H frame units tall. Everything on the valley floor is sized from that:

    town floor (3 m) = 8.5 * f(y) * size,  f(y) = (y - horizon) / unit
    => drawn / true  = 8.5 * size / 3 * H / unit  =: K (the town's exaggeration, the same at every row)

Before this script the grid town's `horizon` was 636, 14 units above the projection's horizon (650), so its far
rows were drawn 2.5-5x larger than its near rows relative to the truth, and the skyline stood on a fixed base line
at y 650, the horizon itself (infinitely far), in front of nothing and behind everything. Now:

- the town's horizon is the projection's horizon, and `unit` gives one exaggeration K for the whole town;
- its rows are laid at real distances (9 km to 0.9 km), the far edge follows at about 9 km;
- the towers of La Carolina stand ON the valley plain at their real distance (3-4.5 km), in the town's drawing
  order, and are sized from the town's house at that row by the scale rule tower = house * (m / 7) ** 0.75.
"""
import json, math, os, sys

repo = sys.argv[1]
MEASURE = "--measure" in sys.argv
P = os.path.join(repo, "extension/data/scenes/rucu-pichincha.json")
M = os.path.join(repo, "extension/data/mountains/rucu-pichincha.json")

proj = json.load(open(M))["projection"]
HOR = proj["horizonY"]                      # 650
FY = proj["pxPerDegY"] * 180 / math.pi      # frame units per radian, vertical
EYE = 70.0                                  # metres above the valley floor
K = 1.75                                    # houses drawn 1.75x true (small things larger than true)
GAMMA = 0.75


def true_px_per_m(y):
    return max(0.0, (y - HOR) / EYE)


def y_at(d):
    return HOR + EYE * FY / d


def house_px(town, y, floors=2):
    f = max(0.0, (y - town["horizon"]) / town["unit"])
    return floors * 8.5 * f * town.get("size", 1)


def tower_px(hp, metres, house_m=7.0):
    return hp * (metres / house_m) ** GAMMA


def plain_t(plain, y):
    return ((y - plain["y0"]) / (plain["y1"] - plain["y0"])) ** (1 / plain["power"])


src = open(P).read()
d = json.loads(src)
els = d["elements"]
town = next(e for e in els if e["type"] == "town" and e.get("layout") == "grid")
plain = next(e for e in els if e.get("name") == town["on"])
sky = next(e for e in els if e["type"] == "skyline" and e.get("name") == "quito")


def report(tag):
    print(f"[{tag}] grid town horizon {town['horizon']} unit {town['unit']} size {town['size']}")
    for y in (668, 680, 690, 700, 720, 740):
        hp = house_px(town, y)
        tp = 7 * true_px_per_m(y)
        print(f"  y {y}: 2-storey house drawn {hp:5.1f} px, true {tp:4.1f} px at {EYE * FY / (y - HOR) / 1000:4.1f} km"
              f" -> x{hp / tp:4.2f}")
    for L in sky["layers"]:
        y = plain["y0"] + (plain["y1"] - plain["y0"]) * L["t"] ** plain["power"] if "on" in L else sky["y"]
        hs = [h for _, h in L["profile"]] if "profile" in L else L.get("height")
        hp = house_px(town, y) if y > town["horizon"] else 0
        print(f"  skyline layer base y {y:.1f} ({'on ' + L['on'] if 'on' in L else 'fixed base line'}), heights {hs},"
              f" house there {hp:.1f} px, towers/house {min(hs) / max(hp, 0.1):.1f}-{max(hs) / max(hp, 0.1):.1f}")


report("before")
if MEASURE:
    sys.exit(0)

# --- the grid town on the true horizon, one exaggeration K -----------------------------------------------------
town["horizon"] = float(HOR)
town["unit"] = round(8.5 * town["size"] / 3 * EYE / K, 1)
# 14 km (the far barrios, specks that read as the city's texture) .. ~0.8 km, gaps growing toward the viewer;
# the far edge stays where it was, at the foot of the slope town
dists = [14000 * 0.84 ** i for i in range(20)]
town["rows"] = [round(y_at(dd), 1) for dd in dists if y_at(dd) < 830]
# rows behind the near slope bank are culled anyway; the avenue and windbreaks follow the new depth range
town["windbreaks"] = [[k, round(y_at(6500), 1), round(y_at(2200), 1)] for k, _, _ in town["windbreaks"]]
town["avenue"] = [town["avenue"][0], round(y_at(5000), 1), round(y_at(1500), 1), town["avenue"][3]]

# --- La Carolina's towers on the valley floor at 3-4.5 km, sized from the house at their row ---------------------
real = {1080: 18, 1160: 45, 1250: 80, 1330: 128, 1400: 65, 1480: 22}   # metres (IQON ~128 m near La Carolina)
layers = []
for d_km, x0, x1, gap, scale_m, haze in [(4.4, 1060, 1500, (6, 30), 0.8, 0.16), (3.3, 1120, 1480, (10, 40), 1.0, 0.1)]:
    y = y_at(d_km * 1000)
    hp = house_px(town, y)
    prof = [[x, round(tower_px(hp, m * scale_m), 1)] for x, m in sorted(real.items()) if x0 <= x <= x1]
    prof = [[x0, round(tower_px(hp, 15), 1)]] + [p for p in prof if x0 < p[0] < x1] + [[x1, round(tower_px(hp, 15), 1)]]
    w = [round(tower_px(hp, 20) * 0.55, 1), round(tower_px(hp, 35) * 0.6, 1)]
    layers.append({"on": "valley", "t": round(plain_t(plain, y), 4), "from": x0, "to": x1, "profile": prof,
                   "width": w, "gap": list(gap), "sink": [0.3, 1.2], "haze": haze, "detail": 0.6, "tall": 0.2,
                   "windows": 0.9, "lit": 0.7, "roofs": {"flat": 0.6, "setback": 0.3, "boxes": 0.1}})
sky.pop("y", None)
sky["y"] = round(y_at(4400 * 1000 / 1000), 1)                 # base of the (unused) flat surface: the far row
sky["horizon"] = town["horizon"]
sky["vanish"] = town["vanish"]
sky["layers"] = layers
# clear the town's lots where the towers stand
town["plazas"] = [[1280, round(y_at(4400), 1), 220, 2.0], [1300, round(y_at(3300), 1), 180, 2.6]]
# the skyline must come after the plain it stands on: put it right after the grid town
els.remove(sky)
els.insert(els.index(town) + 1, sky)

# --- the barrios on Pichincha's foot (slope town on the near ridge, 7-9 km) on the same scale -------------------
# a slope house is about 0.85 w tall (walls 0.42-0.62 w, roof 0.2-0.3 w) with w about 10.5 * size; a 7 m house at
# 8 km is 7 * FY / 8000 = 1.9 units true; the ridge is drawn with the mountain's exaggeration (1.45), so the same
# K on the stretched slope gives 1.9 * 1.45 * K = 4.1 units -> size 0.46. 0.5 keeps the lanes filled.
slope = next(e for e in els if e["type"] == "town" and e.get("layout") == "slope")
SLOPE_KM = 8.0
slope_true = 7 * FY / (SLOPE_KM * 1000)
print(f"  slope town before: house ~{0.85 * 10.5 * slope['size']:.1f} units, true {slope_true:.1f}, "
      f"x{0.85 * 10.5 * slope['size'] / slope_true:.1f} (x{0.85 * 10.5 * slope['size'] / slope_true / 1.45:.1f} on the stretched slope)")
slope["size"] = 0.5
print(f"  slope town after:  house ~{0.85 * 10.5 * slope['size']:.1f} units, "
      f"x{0.85 * 10.5 * slope['size'] / slope_true:.1f} (x{0.85 * 10.5 * slope['size'] / slope_true / 1.45:.1f} on the stretched slope)")

# --- the valley's loose trees on the same metre scale, and in front of nothing nearer ------------------------------
# plain.scale (units per metre, far..near with the plain's power) follows the same perspective: (y - HOR) / EYE * K.
# The scatter's t stops where the near park slope (bank top ~684 on the right) starts, or trees on the valley are
# painted over the nearer slope (the depth audit's two "over-nearer-ground" trees).
plain["scale"] = [round((plain["y0"] - HOR) / EYE * K, 3), round((plain["y1"] - HOR) / EYE * K, 2)]
for e in els:
    if e["type"] == "scatter" and e.get("on") == plain["name"]:
        e["t"] = [e["t"][0], round(plain_t(plain, 681.0), 3)]

report("after")
open(P, "w").write(json.dumps(d, indent=1, ensure_ascii=False) + ("\n" if src.endswith("\n") else ""))
print("ok")
