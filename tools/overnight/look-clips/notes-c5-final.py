#!/usr/bin/env python3
# Track M slot 2 (c5) final notes: drop superseded entries, mark old faults re-checked on the cb097fe3 app, summary,
# tests, measures_extra, costs.
import json, glob, os, re
P = "/Users/fmava/.hermes/cache/scratch/M-2-c5/record-notes.json"
S5 = "/Users/fmava/.hermes/cache/scratch/M-2-c5"
WT = "/Users/fmava/Code/summit-night/2026-12-28-M-2"
NIGHT = "/Users/fmava/overnight-runs/summit/nights/2026-12-28"
n = json.load(open(P))
fl = n["faults"]
fl[:] = [f for f in fl if not f.startswith("[c3, STILL OPEN (seen on the eced154b capture")]

# old faults re-checked on the new app this cycle: (match substring in the old text, new status tag)
recheck = [
    ("Everest Terrain climb noon+night: the readout block sits on the stupa", "STILL OPEN on the cb097fe3 app (c5)"),
    ("Everest Terrain: the hiker is now a hollow orange ring", "STILL OPEN on the cb097fe3 app (c5): same ring, now the hidden-walker marker"),
    ("Diamond Head Terrain noon climb: on the rebuilt app", "STILL OPEN on the cb097fe3 app (c5): palm trunks cross the numerals"),
    ("Ama Dablam Terrain: the readout still sits on the monastery", "STILL OPEN on the cb097fe3 app (c5)"),
    ("Ama Dablam Terrain: the readout and ticket sit on the monastery", "STILL OPEN on the cb097fe3 app (c5)"),
    ("Fuji Terrain climb noon: the walked line runs as a level", "PARTLY FIXED on the cb097fe3 app (c5): short and attached, small level hook at the cloud"),
    ("Fuji Terrain: the noon readout is still placed high", "PARTLY FIXED on the cb097fe3 app (c5): walked line attached; readout re-check at noon not done"),
    ("Ben Nevis Golden Age: the moored boat sits behind", "STILL OPEN on the cb097fe3 app (c5)"),
    ("Manaslu Golden Age noon (new): a tall white prayer banner", "STILL OPEN on the cb097fe3 app (c5)"),
    ("Matterhorn Golden Age night: the moon's glitter column", "STILL OPEN on the cb097fe3 app (c5)"),
    ("Diamond Head Golden Age: beach umbrellas and surfboards", "STILL OPEN on the cb097fe3 app (c5)"),
    ("Huayna Picchu Terrain: the route's lower switchbacks", "STILL OPEN on the eced154b clips (c5)"),
    ("Kilimanjaro Golden Age noon ticket", "climb re-checked on the cb097fe3 app (c5): huts still behind the readout; ticket not re-checked"),
]
for i, f in enumerate(fl):
    for key, tag in recheck:
        if key in f and not f.startswith("[" + tag):
            fl[i] = f"[{tag}] " + f
            break

ga = sorted(os.path.basename(p) for p in glob.glob(f"{WT}/assets/looks/golden-age/*") if os.path.isdir(p))
te = sorted(os.path.basename(p) for p in glob.glob(f"{WT}/assets/looks/terrain/*") if os.path.isdir(p))
def moves(look, p):
    d = json.load(open(f"{WT}/assets/looks/{look}/{p}/layers.json"))
    return any((s.get("motion") or {}).get("type", "static") != "static"
               for ph in d.get("phases", {}).values() for s in ph.get("sprites", []))
gam = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(f"{WT}/assets/looks/golden-age/*/layers.json")
             if moves("golden-age", os.path.basename(os.path.dirname(p))))
tem = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(f"{WT}/assets/looks/terrain/*/layers.json")
             if moves("terrain", os.path.basename(os.path.dirname(p))))
names = json.load(open(f"{S5}/names.json")) if os.path.exists(f"{S5}/names.json") else {}
nm = lambda ps: ", ".join(names.get(p, p.replace("-", " ").title()) for p in ps)
gif = sorted(os.path.basename(p) for p in glob.glob(f"{NIGHT}/media/m-looks-in-app-*.gif"))
clips = {l: sorted({re.sub(r"-(golden-age|terrain)(-h\d\d)?\.gif$", "", g[len("m-looks-in-app-"):]) for g in gif if f"-{l}" in g})
         for l in ("golden-age", "terrain")}
n["summary"] = (f"Both looks as the app itself (climb and ticket screens, noon and night, with the trail and walker), on a demo "
                f"app rebuilt this morning. Golden Age has {len(ga)} mountains, {len(gam)} of them move: {nm(gam)}. "
                f"Terrain has {len(te)} mountains, {len(tem)} of them move: {nm(tem)}; the other Terrain mountains, "
                f"including Kilimanjaro and Everest, are still pictures. Moving parts are drifting clouds, birds, boats, "
                f"trains, flags, water glints and twinkling stars and windows; every clip loops without a jump. "
                f"Open faults are mostly the walker and route (missing on Golden Age Diamond Head, Manaslu, Rucu "
                f"Pichincha and Ojos del Salado; off the path or crossing water and town on several others) and busy "
                f"art behind the readout. Which look to settle on is your call: both are in the app under Settings > Look.")
n["measures_extra"] = [
    {"name": "Golden Age mountains with motion clips", "before": None, "after": len(clips["golden-age"]), "better": "higher"},
    {"name": "Terrain mountains with motion clips", "before": None, "after": len(clips["terrain"]), "better": "higher"},
    {"name": "clips listed (GIF + MP4 pairs)", "before": 126, "after": len(gif), "better": "higher"},
    {"name": "badly named or seam-failing clip files removed", "before": None, "after": 92, "better": "higher"},
]
prev_t = n.setdefault("tests_prev", n.get("tests", ""))
prev_c = n.setdefault("costs_prev", n.get("costs", ""))
t = open(f"{S5}/test.log").read() if os.path.exists(f"{S5}/test.log") else ""
lines = [l.strip() for l in t.splitlines() if "Test run with" in l or "test_measures" in l or "TEST_DONE" in l or "failed" in l.lower()]
n["tests"] = ("test.sh test-M-2 at cb097fe3 (cycle 5): " + " | ".join(lines)) if lines else \
             "test.sh test-M-2 at cb097fe3 (cycle 5) still running at record time; see ~/.hermes/cache/scratch/M-2-c5/test.log. Earlier: " + prev_t
n["costs"] = ("Cycle 5 merged the engine (title band, hidden-walker marker, ticket keyline) and the Golden Age re-import "
              "(48 mountains, 9 more moving) with no conflicts; look assets in the app are now about 79 MB (Golden Age 35 MB, "
              "Terrain 41 MB). Terrain Diamond Head still exceeds the decode budget. Earlier: " + prev_c)[:1500]
json.dump(n, open(P, "w"), indent=2)
print("ok faults", len(fl), "GA", len(ga), len(gam), "T", len(te), len(tem), "clips", {k: len(v) for k, v in clips.items()})
print(n["summary"])
print(n["tests"][:400])
