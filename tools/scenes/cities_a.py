"""Cities in look A ("blocks"), sized against their neighbours. Usage: python3 cities_a.py <repo>

Every skyline gets look "blocks" (each building drawn like a town's block). Where a city stands among a town's
houses (Grouse: Lonsdale among North Vancouver's houses) its towers are sized by the town's own metre scale, so a
tower is a tower next to a house:

    town floor = 8.5 * f(y) * size frame units, f(y) = (y - horizon) / unit, one floor = 3 m
    house (2 floors, ~7 m)  ->  h_house(y)
    tower of m metres       ->  h_house(y) * (m / 7) ** 0.75

Small things are drawn larger than true so they stay readable from far away (the towns already are); the
exaggeration fades for big things (the 0.75 power), so a 25-storey tower is about six houses tall and still modest
against the mountain behind it.
"""
import json, os, sys

repo = sys.argv[1]
SC = os.path.join(repo, "extension/data/scenes")
GAMMA = 0.75


FORMAT = {}


def load(p):
    s = open(os.path.join(SC, p + ".json")).read()
    d = json.loads(s)
    # keep each file's own formatting (indent 1 or 2, trailing newline), so diffs show only real changes
    FORMAT[p] = next(((k, nl) for k in (1, 2) for nl in ("", "\n") if s == json.dumps(d, indent=k, ensure_ascii=False) + nl), (1, ""))
    return d


def save(p, d):
    k, nl = FORMAT.get(p, (1, ""))
    open(os.path.join(SC, p + ".json"), "w").write(json.dumps(d, indent=k, ensure_ascii=False) + nl)


def skylines(d):
    return [e for e in d["elements"] if e["type"] == "skyline"]


def town_house_px(town, y, floors=2):
    f = max(0.02, (y - town["horizon"]) / town["unit"])
    return floors * 8.5 * f * town.get("size", 1)


def tower_px(house_px, metres, house_m=7.0):
    return house_px * (metres / house_m) ** GAMMA


# --- Grouse: Lonsdale's towers among North Vancouver's houses -------------------------------------------------
d = load("grouse-mountain")
town = next(e for e in d["elements"] if e["type"] == "town")
plain = next(e for e in d["elements"] if e.get("name") == town["on"])


def plain_t(y):
    # the plain is linear (power 1, small wobble): t from its far edge y0 to y1
    return (y - plain["y0"]) / (plain["y1"] - plain["y0"])


old = skylines(d)[0]
i = d["elements"].index(old)
tones = [["glass", 3], ["wall.concrete", 3], ["wall.cream", 1.6], ["wall.white", 1.2], ["wall.stone", 0.8]]
layers = []
# Lower Lonsdale at the Quay (shore row) and Central Lonsdale up the hill (a farther row): towers of 25-75 m,
# a few at 90-110 m
for (y, x0, x1, gap) in [(656.0, 945, 1070, (4, 14)), (673.0, 885, 1105, (2, 10))]:
    hp = town_house_px(town, y)
    lo, hi = tower_px(hp, 25), tower_px(hp, 75)
    w_lo, w_hi = tower_px(hp, 22) * 0.55, tower_px(hp, 35) * 0.6
    layers.append({"on": town["on"], "t": round(plain_t(y), 3), "from": x0, "to": x1,
                   "height": [round(lo, 1), round(hi, 1)], "tall": 0.14, "width": [round(w_lo, 1), round(w_hi, 1)],
                   "gap": list(gap), "sink": [0.5, 1.5], "haze": 0.1 if y > 665 else 0.14, "lit": 0.7, "windows": 0.8,
                   "roofs": {"flat": 0.7, "setback": 0.3}})
    print(f"grouse y={y}: house {hp:.1f}px, towers {lo:.0f}-{hi:.0f}px (x1.3 for the tallest)")
d["elements"][i] = {"type": "skyline", "name": "lonsdale", "look": "blocks", "vanish": town["vanish"], "horizon": town["horizon"],
                    "y": old["y"], "from": 885, "to": 1105, "lights": 0.45, "dayWindows": 0.8, "tones": tones,
                    "layers": layers, "landmarks": []}
# clear the town's lots where the towers stand
town["plazas"] = [[1008, 656, 70, 3.2], [995, 674, 118, 5.5]]
# the Lonsdale shipyard cranes (60-70 m) by the same rule
for e in d["elements"]:
    if e.get("asset") == "structure/crane-a":
        e["h"] = round(tower_px(town_house_px(town, 674), {760: 62, 792: 52, 1260: 56}.get(e["x"], 56)))
save("grouse-mountain", d)

# --- the harbour skylines: look A on every layer that is drawn in detail --------------------------------------
for p in ["victoria-peak", "diamond-head", "fuji", "table-mountain", "rucu-pichincha"]:
    d = load(p)
    for e in skylines(d):
        e["look"] = "blocks"
        e.setdefault("dayWindows", 0.75)
    if p == "diamond-head":
        # Kapiolani Park's palms and monkeypods stood taller than the Gold Coast condos behind them (palms at ~2.8-5
        # frame units per metre). One scale for the far shore, 2 units per metre for a 22 m palm (44 units), and the
        # towers by the same rule as Lonsdale: Kaimana ~9-11 storeys, the Gold Coast 10-15
        band = next(e for e in d["elements"] if e.get("name") == "kapiolani")
        band["scale"] = [2.0, 3.4]
        ref = 2.0 * 7  # a 7 m house at 2 units per metre
        k = next(e for e in skylines(d) if e["name"] == "kaimana")
        k["layers"][0]["height"] = [round(tower_px(ref, 26)), round(tower_px(ref, 34))]
        g = next(e for e in skylines(d) if e["name"] == "goldcoast")
        g["layers"][0]["height"] = [round(tower_px(ref, 30)), round(tower_px(ref, 42))]
        g["layers"][1]["profile"] = [[1250, round(tower_px(ref, 18))], [1330, round(tower_px(ref, 45))], [1400, round(tower_px(ref, 39))],
                                     [1460, round(tower_px(ref, 32))], [1500, round(tower_px(ref, 16))]]
    if p == "rucu-pichincha":
        # La Carolina's 15-25 storey towers stood barely twice as tall as the houses on the slope around them (about
        # 14 units): the same rule makes a 60 m tower about five houses tall
        q = next(e for e in skylines(d) if e["name"] == "quito")
        hp = 14.0
        q["layers"][0]["profile"] = [[1000, round(tower_px(hp, 18))], [1120, round(tower_px(hp, 45))], [1250, round(tower_px(hp, 80))],
                                     [1350, round(tower_px(hp, 65))], [1500, round(tower_px(hp, 20))]]
        # wider with the height, or they read as matchsticks
        q["layers"][0]["width"] = [16, 30]
        q["layers"][0]["gap"] = [10, 40]
    save(p, d)
print("ok")
