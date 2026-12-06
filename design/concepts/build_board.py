"""Builds the scenery concept boards in design/concepts/, inlining real ridge,
snow, water and trail data for four peaks so each board is one self-contained
HTML file.

- scenery-v2.html          pixel, postcard, faceted and woodblock concepts
- scenery-v3-blocks.html   block-art concepts: the v2 shell (data, palettes,
                           geometry, motion, controls) with the renderers and
                           concept list swapped for scenery-v3-blocks.part.js
- selection-v1.html        notebook / map selection-screen concepts
- polish-v1.html           crafted scenery, three app looks, four begin rituals
- assets-v1.html           the designed scenery assets placed into real views
- stopping-v1.html         four block-page (stopping screen) directions

    python3 design/concepts/build_board.py [board names...]   # default: all
"""
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PEAKS = ["matterhorn", "fuji", "rainier", "kilimanjaro"]


def slim(m):
    return {
        "name": m["name"],
        "elevation": m["elevation"],
        "biome": m["biome"],
        "hz": m["projection"]["horizonY"],
        "peak": m["peakLayer"],
        "km": [L["km"] for L in m["layers"]],
        "ridges": [[round(v, 1) for v in L["ridge"]] for L in m["layers"]],
        "snow": [(-1 if v is None else round(v, 1)) for v in m["snow"]["lower"]] if m.get("snow") else None,
        "water": round(m["water"]["y"], 1) if m.get("water") else None,
        "summit": [m["summit"]["x"], m["summit"]["y"]],
        "trail": [[round(p[0], 1), round(p[1], 1), p[3], round(p[4], 4), round(p[2])] for p in m["trail"]["points"]],
    }


def read(name):
    with open(os.path.join(HERE, name)) as f:
        return f.read()


WANT = set(sys.argv[1:])


def write(name, html):
    if WANT and name.split(".")[0] not in WANT:
        return
    out = os.path.join(HERE, name)
    with open(out, "w") as f:
        f.write(html)
    print("wrote", out, len(html) // 1024, "KB")


def swap(src, old, new):
    assert src.count(old) == 1, ("marker not unique", old[:70])
    return src.replace(old, new)


data = {}
for pid in PEAKS:
    with open(os.path.join(ROOT, "extension", "data", "mountains", pid + ".json")) as f:
        data[pid] = slim(json.load(f))
payload = json.dumps(data, separators=(",", ":"))

v2 = read("scenery-v2.template.html").replace("/*DATA*/null", payload)
write("scenery-v2.html", v2)

start, end = "// ================= vector renderer", "const board = document.getElementById('board'), cards = [];"
i, j = v2.index(start), v2.index(end)
v3 = v2[:i] + read("scenery-v3-blocks.part.js") + "\n" + v2[j:]
v3 = swap(v3, "<title>Summit scenery concepts</title>", "<title>Summit block-art scenery concepts</title>")
v3 = swap(v3, "grid-template-columns:repeat(auto-fill,minmax(380px,1fr))", "grid-template-columns:repeat(auto-fill,minmax(280px,1fr))")
v3 = swap(v3, "Every scene is drawn live from the real ridge, snow, lake and trail data. Click a scene to enlarge it.",
          "Six block-art directions, each drawn live from the real ridge, lake and trail data with crisp edges only. Click a scene to enlarge it.")
v3 = v3.replace('scenery concept for Summit.">Use this style', 'block-art concept for Summit.">Use this style')
write("scenery-v3-blocks.html", v3)

# selection-screen concepts: shared core (utilities, palettes, geometry, motion) + block
# renderers (for ColorBlock) + the selection board, with all eight peaks, the catalog
# and the world dot map inlined
with open(os.path.join(ROOT, "extension", "data", "catalog.json")) as f:
    catalog = json.load(f)["mountains"]
with open(os.path.join(ROOT, "extension", "data", "world-dots.json")) as f:
    world = json.load(f)
all_data = {}
for m in catalog:
    with open(os.path.join(ROOT, "extension", "data", "mountains", m["id"] + ".json")) as f:
        all_data[m["id"]] = slim(json.load(f))
shell = read("scenery-v2.template.html")
core = shell[shell.index("const W0 = 1600, H0 = 900;"):shell.index("// ================= pixel renderer")]
blocks = read("scenery-v3-blocks.part.js")
blocks = blocks[:blocks.index("// ================= board =================")]
sel = read("selection-v1.template.html")
sel = swap(sel, "/*DATA*/null", json.dumps(all_data, separators=(",", ":")))
sel = swap(sel, "/*CATALOG*/null", json.dumps(catalog, separators=(",", ":")))
sel = swap(sel, "/*WORLD*/null", json.dumps(world, separators=(",", ":")))
sel = swap(sel, "/*CORE*/", core + blocks + read("selection-v1.part.js"))
write("selection-v1.html", sel)

# polish round: crafted scenery prototype (four peaks), app looks and begin rituals.
# The "before" frames are the shipped renderer at midday (assets/polish-before/).
pol = read("polish-v1.template.html")
pol_ids = ["fuji", "matterhorn", "kilimanjaro", "everest"]
pol = swap(pol, "/*DATA*/null", json.dumps({k: all_data[k] for k in pol_ids}, separators=(",", ":")))
before = {}
for k in pol_ids:
    with open(os.path.join(HERE, "assets", "polish-before", k + ".jpg"), "rb") as f:
        before[k] = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
pol = swap(pol, "/*BEFORE*/null", json.dumps(before))
pol = swap(pol, "/*WORLD*/null", json.dumps(world, separators=(",", ":")))
pol = swap(pol, "/*CATALOG*/null", json.dumps(catalog, separators=(",", ":")))
with open(os.path.join(ROOT, "extension", "lib", "fonts", "caveat.woff2"), "rb") as f:
    pol = swap(pol, "/*CAVEAT*/", base64.b64encode(f.read()).decode())
pol = swap(pol, "/*PART*/", read("polish-v1.part.js"))
write("polish-v1.html", pol)

# asset sheet: the designed scenery assets placed into three real views
import glob as _glob
av = read("assets-v1.template.html")
_assets = {}
for _p in sorted(_glob.glob(os.path.join(ROOT, "assets", "scenery", "*", "*.svg"))):
    _assets[os.path.relpath(_p, os.path.join(ROOT, "assets", "scenery"))[:-4]] = open(_p).read()
av = swap(av, "/*ASSETS*/null", json.dumps(_assets))
av = swap(av, "/*PEAKS*/null", json.dumps({k: all_data[k] for k in ["fuji", "kilimanjaro", "everest"]}, separators=(",", ":")))
_snow = {}
for _k in ["fuji", "kilimanjaro", "everest"]:
    with open(os.path.join(ROOT, "extension", "data", "landscapes", _k + ".json")) as _f:
        _snow[_k] = json.load(_f).get("snowline", 0)
av = swap(av, "/*SNOW*/null", json.dumps(_snow))
_meta = {}
for _k in ["fuji", "kilimanjaro", "everest"]:
    with open(os.path.join(ROOT, "extension", "data", "mountains", _k + ".json")) as _f:
        _m = json.load(_f)
    _meta[_k] = {"elev": _m["elevation"], "view": _m["view"]["elevation"]}
av = swap(av, "/*META*/null", json.dumps(_meta))
av = swap(av, "/*PART*/", read("assets-v1.part.js"))
write("assets-v1.html", av)

# stopping screens: four block-page directions over real app renders of Fuji
# (assets/stopping/: summit-scene-snap, climb at p=0.45 and the summit at 05:36, no trail)
import re as _re
st = read("stopping-v1.template.html")
_imgs = {}
for _k, _f in [("climb", "fuji-climb.jpg"), ("dawn", "fuji-summit-dawn.jpg")]:
    with open(os.path.join(HERE, "assets", "stopping", _f), "rb") as f:
        _imgs[_k] = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
_sites = {}
for _d in ["reddit.com", "youtube.com", "x.com", "instagram.com"]:
    _svg = open(os.path.join(ROOT, "assets", "sites", _d + ".svg")).read().strip()
    _color = _re.search(r'data-color="([^"]+)"', _svg).group(1)
    _title = _re.search(r'data-title="([^"]+)"', _svg).group(1).replace(" (Twitter)", "")
    _svg = _svg.replace("<svg ", '<svg fill="%s" ' % _color, 1)
    _sites[_d] = {"title": _title, "color": _color, "svg": _svg}
st = swap(st, "/*IMAGES*/null", json.dumps(_imgs))
st = swap(st, "/*SITES*/null", json.dumps(_sites))
st = swap(st, "/*FLAG*/null", json.dumps(open(os.path.join(ROOT, "assets", "flags", "JP.svg")).read().strip()))
write("stopping-v1.html", st)
