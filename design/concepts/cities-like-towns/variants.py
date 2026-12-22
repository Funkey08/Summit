"""Make the data variants for the cities-like-towns board.

Usage: python3 variants.py REPO OUT
Writes OUT/<variant>/data and OUT/<variant>/scenery (real copies, as summit-scene-snap needs siblings).
"""
import json, os, shutil, sys

repo, out = sys.argv[1], sys.argv[2]
PEAKS = ["grouse-mountain", "victoria-peak", "diamond-head"]


def skyline(d, **kv):
    for e in d["elements"]:
        if e["type"] == "skyline":
            e.update(kv)


def towns(d, **kv):
    for e in d["elements"]:
        if e["type"] == "town":
            e.update(kv)


VARIANTS = {
    "current": lambda d: None,
    # A: every skyline building drawn as a town block (front, side toward the vanishing point, cornice, windows)
    "a-blocks": lambda d: skyline(d, look="blocks"),
    # B: the flat skyline keeps its look, plus the towns' day detail (punched windows, parapet lips)
    "b-daywindows": lambda d: skyline(d, dayWindows=0.6),
    # C: meet in the middle: skylines get B, towns get the simple look
    "c-middle": lambda d: (skyline(d, dayWindows=0.6), d.__setitem__("artDetail", "simple")),
}

for name, fn in VARIANTS.items():
    root = os.path.join(out, name)
    if os.path.exists(root):
        shutil.rmtree(root)
    shutil.copytree(os.path.join(repo, "extension/data"), os.path.join(root, "data"))
    shutil.copytree(os.path.join(repo, "assets/scenery"), os.path.join(root, "scenery"))
    for p in PEAKS:
        f = os.path.join(root, "data/scenes", p + ".json")
        d = json.load(open(f))
        fn(d)
        json.dump(d, open(f, "w"), indent=1, ensure_ascii=False)
    print(name)
