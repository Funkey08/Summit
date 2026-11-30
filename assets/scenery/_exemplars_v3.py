"""Third batch of scenery assets: trees, plants, buildings, landmarks, boats,
trains, tents and rocks for every peak's biome and landscape features.
Run from the repo root: python3 assets/scenery/_exemplars_v3.py

The drawing code lives in _v3_lib.py (helpers), _v3_trees.py, _v3_plants.py,
_v3_buildings.py and _v3_things.py. Like v1 and v2, the SVG files are the
source of truth afterwards; this script only writes the batch in one go and
merges its entries into manifest.json (v1/v2 entries are kept untouched).
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import _v3_lib as lib  # noqa: E402
import _v3_trees  # noqa: E402
import _v3_plants  # noqa: E402
import _v3_buildings  # noqa: E402
import _v3_things  # noqa: E402


def main():
    for mod in (_v3_trees, _v3_plants, _v3_buildings, _v3_things):
        mod.build()
    mpath = os.path.join(ROOT, "manifest.json")
    manifest = json.load(open(mpath))
    for name, a in lib.A.items():
        path = os.path.join(ROOT, name + ".svg")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(lib.svg(a))
        lst = manifest["kinds"].setdefault(a["kind"], [])
        lst[:] = [e for e in lst if e["file"] != name + ".svg"]
        entry = {"file": name + ".svg", "heightM": a["h"], "ref": a["ref"]}
        for k in ("species", "leaf", "flower", "anchor"):
            if a.get(k):
                entry[k] = a[k]
        lst.append(entry)
    with open(mpath, "w") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(len(lib.A), "assets written,", len(manifest["kinds"]), "kinds in the manifest")


if __name__ == "__main__":
    main()
