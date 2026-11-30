"""Builds design/concepts/scenery-v2.html: the scenery concept board, with real
ridge, snow, water and trail data for four peaks inlined so the board is a
single self-contained file.

    python3 design/concepts/build_board.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PEAKS = ["matterhorn", "fuji", "rainier", "kilimanjaro"]


def slim(m):
    return {
        "name": m["name"],
        "biome": m["biome"],
        "hz": m["projection"]["horizonY"],
        "peak": m["peakLayer"],
        "km": [L["km"] for L in m["layers"]],
        "ridges": [[round(v, 1) for v in L["ridge"]] for L in m["layers"]],
        "snow": [(-1 if v is None else round(v, 1)) for v in m["snow"]["lower"]] if m.get("snow") else None,
        "water": round(m["water"]["y"], 1) if m.get("water") else None,
        "summit": [m["summit"]["x"], m["summit"]["y"]],
        "trail": [[round(p[0], 1), round(p[1], 1), p[3], round(p[4], 4)] for p in m["trail"]["points"]],
    }


data = {}
for pid in PEAKS:
    with open(os.path.join(ROOT, "extension", "data", "mountains", pid + ".json")) as f:
        data[pid] = slim(json.load(f))

with open(os.path.join(HERE, "scenery-v2.template.html")) as f:
    html = f.read()
html = html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
out = os.path.join(HERE, "scenery-v2.html")
with open(out, "w") as f:
    f.write(html)
print("wrote", out, len(html) // 1024, "KB")
