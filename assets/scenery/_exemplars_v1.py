"""Writes the first exemplar scenery assets (hand-authored path data) and the
manifest. Run from the repo root: python3 assets/scenery/_exemplars_v1.py
The SVG files are the source of truth afterwards; this script only exists so
the first batch could be written in one go."""
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))

A = {}

# ---------------------------------------------------------------- broadleaf
# Summer broadleaf crowns (Japanese zelkova, cherry and maple shapes) for the
# Lake Kawaguchi shore. Lumpy, asymmetric, lit from the upper left.
A["tree/broadleaf-a"] = dict(kind="tree.broadleaf", h=11, box="-56 -112 112 114",
    ref="Zelkova serrata / Prunus, Lake Kawaguchi shore", paths=[
    ("trunk base", "M -4,1.5 C -3.5,-10 -4.5,-22 -3,-34 C -8,-40 -14,-46 -19,-50 L -16,-52.5 C -10,-48 -5,-44 -1,-39 C 1,-46 4,-52 9,-57 L 12,-55 C 8,-50 4,-42 3,-34 C 3,-22 4.5,-10 5.5,1.5 Z"),
    ("trunk shade", "M 1,-36 C 2,-24 3,-10 4,2 L 8,2 L 8,-40 Z"),
    ("foliage base", "M -36,-46 C -49,-48 -53,-62 -44,-70 C -50,-82 -40,-94 -27,-91 C -24,-104 -6,-108 3,-100 C 12,-109 30,-104 33,-92 C 46,-92 52,-78 45,-69 C 53,-60 47,-46 35,-46 C 30,-38 16,-37 9,-42 C 2,-36 -12,-36 -17,-42 C -24,-37 -33,-40 -36,-46 Z"),
    ("foliage shade", "M -56,-52 C -40,-58 -30,-54 -22,-60 C -12,-66 -2,-58 8,-64 C 18,-70 26,-62 34,-70 C 40,-76 48,-74 58,-70 L 58,-30 L -56,-30 Z"),
    ("foliage lit", "M -43,-71 C -38,-84 -28,-90 -20,-86 C -26,-80 -32,-75 -43,-71 Z M -25,-92 C -16,-102 -4,-104 2,-98 C -6,-96 -14,-94 -25,-92 Z M 6,-100 C 12,-105 22,-104 26,-98 C 20,-98 12,-98 6,-100 Z"),
    ("foliage lit", "M -6,-66 C -2,-74 8,-77 15,-73 C 9,-72 2,-70 -6,-66 Z"),
])
A["tree/broadleaf-b"] = dict(kind="tree.broadleaf", h=9, box="-42 -104 84 106",
    ref="Acer palmatum (summer), Lake Kawaguchi", paths=[
    ("trunk base", "M -3,1.5 C -2,-10 -3,-22 -1.5,-32 C -5,-38 -9,-42 -12,-44 L -10,-46.5 C -6,-43 -3,-40 0,-36 C 2,-42 5,-46 8,-49 L 10,-47 C 7,-43 3,-37 2.5,-32 C 3,-22 3.5,-10 4.5,1.5 Z"),
    ("trunk shade", "M 1.5,-32 C 2,-20 2.8,-9 3.5,2 L 6,2 L 6,-34 Z"),
    ("foliage base", "M -24,-34 C -36,-38 -38,-54 -30,-62 C -36,-74 -28,-88 -16,-88 C -12,-100 6,-102 12,-92 C 24,-92 32,-80 28,-70 C 36,-62 34,-44 24,-40 C 18,-30 2,-30 -4,-36 C -10,-30 -20,-30 -24,-34 Z"),
    ("foliage shade", "M -42,-46 C -28,-52 -18,-46 -8,-54 C 2,-62 12,-54 20,-62 C 26,-68 34,-66 42,-62 L 42,-26 L -42,-26 Z"),
    ("foliage lit", "M -32,-62 C -30,-76 -20,-86 -12,-84 C -18,-78 -24,-70 -32,-62 Z M -12,-90 C -6,-98 6,-99 10,-92 C 2,-92 -4,-91 -12,-90 Z"),
    ("foliage lit", "M 2,-66 C 6,-73 14,-75 19,-71 C 13,-70 8,-69 2,-66 Z"),
])
A["tree/broadleaf-c"] = dict(kind="tree.broadleaf", h=7, box="-58 -78 116 80",
    ref="Prunus serrulata in leaf, Kawaguchiko north shore", paths=[
    ("trunk base", "M -2,1.5 C -2,-8 -4,-14 -10,-22 L -24,-30 L -22,-32.5 L -8,-26 C -4,-22 -1,-18 0,-14 C 2,-20 8,-26 18,-30 L 19.5,-27.5 C 10,-24 4,-18 3,-12 C 3,-8 3.5,-4 4,1.5 Z"),
    ("foliage base", "M -44,-30 C -54,-34 -54,-48 -44,-52 C -46,-64 -32,-70 -22,-64 C -16,-74 0,-74 4,-64 C 10,-70 22,-70 26,-62 C 36,-66 48,-58 44,-48 C 52,-42 48,-30 38,-30 C 32,-24 20,-24 14,-28 C 6,-22 -8,-22 -14,-28 C -22,-22 -38,-24 -44,-30 Z"),
    ("foliage shade", "M -58,-38 C -40,-44 -30,-38 -20,-44 C -8,-50 2,-42 12,-48 C 22,-54 34,-46 58,-46 L 58,-18 L -58,-18 Z"),
    ("foliage lit", "M -44,-54 C -40,-64 -30,-68 -22,-64 C -30,-60 -36,-57 -44,-54 Z M -14,-66 C -8,-72 2,-72 4,-66 C -2,-66 -8,-66 -14,-66 Z M 10,-66 C 16,-70 24,-68 26,-63 C 20,-64 15,-65 10,-66 Z"),
    ("foliage lit", "M 12,-50 C 16,-56 24,-57 28,-53 C 22,-53 17,-52 12,-50 Z"),
])

# ---------------------------------------------------------------- acacia
A["tree/acacia-a"] = dict(kind="tree.acacia", h=8, box="-62 -84 124 86",
    ref="Vachellia tortilis (umbrella thorn), Kilimanjaro foothills", paths=[
    ("trunk base", "M -3,1.5 C -3,-10 -6,-22 -14,-36 C -18,-44 -26,-52 -34,-56 L -32,-59 C -22,-55 -14,-48 -10,-42 C -8,-50 -6,-56 -4,-62 L -1,-61 C -2,-54 -4,-46 -5,-38 C -2,-44 4,-52 14,-58 L 16,-55 C 8,-50 2,-42 0,-34 C 6,-40 18,-46 30,-50 L 31,-47 C 20,-42 8,-36 3,-26 C 2,-16 3,-6 4,1.5 Z"),
    ("trunk shade", "M 0,-30 C 1,-18 2,-8 3,2 L 6,2 L 6,-34 Z"),
    ("foliage base", "M -52,-58 C -56,-62 -50,-68 -42,-68 C -40,-74 -28,-76 -20,-73 C -14,-80 4,-80 10,-76 C 18,-79 32,-78 38,-73 C 48,-74 58,-68 54,-62 C 56,-56 44,-55 36,-57 C 26,-54 10,-56 2,-58 C -8,-54 -24,-55 -32,-57 C -40,-54 -50,-55 -52,-58 Z M -40,-49 C -44,-53 -38,-57 -30,-56 C -24,-59 -14,-57 -12,-53 C -16,-49 -32,-48 -40,-49 Z"),
    ("foliage shade", "M -62,-63 C -40,-61 -20,-66 0,-62.5 C 20,-66 40,-61.5 62,-64 L 62,-40 L -62,-40 Z"),
    ("foliage lit", "M -44,-67 C -36,-74 -22,-75 -14,-72 C -24,-70 -34,-69 -44,-67 Z M 6,-76 C 14,-79 26,-78 32,-74 C 22,-74 14,-75 6,-76 Z"),
])
A["tree/acacia-b"] = dict(kind="tree.acacia", h=6.5, box="-70 -66 140 68",
    ref="Vachellia tortilis, wind-flattened", paths=[
    ("trunk base", "M 6,1.5 C 4,-8 0,-18 -6,-26 C -12,-34 -22,-40 -32,-42 L -31,-45 C -20,-43 -10,-38 -4,-32 C -2,-38 0,-42 4,-46 L 6,-44 C 3,-40 1,-34 0,-28 C 6,-34 16,-40 28,-42 L 29,-39 C 18,-36 8,-30 4,-22 C 6,-14 8,-6 10,1.5 Z"),
    ("foliage base", "M -66,-44 C -68,-49 -60,-52 -50,-51 C -44,-57 -30,-58 -22,-54 C -12,-60 6,-60 14,-55 C 26,-59 46,-57 52,-51 C 62,-52 68,-47 64,-43 C 60,-39 48,-40 40,-42 C 28,-39 10,-41 0,-43 C -12,-39 -30,-40 -40,-42 C -50,-39 -62,-40 -66,-44 Z"),
    ("foliage shade", "M -70,-47 C -46,-45 -20,-49 4,-46 C 26,-49 48,-45 70,-47 L 70,-30 L -70,-30 Z"),
    ("foliage lit", "M -52,-51 C -44,-56 -30,-57 -22,-55 C -32,-53 -42,-52 -52,-51 Z M 14,-56 C 24,-59 40,-58 48,-53 C 36,-54 24,-55 14,-56 Z"),
])

# ---------------------------------------------------------------- banana
A["plant/banana-a"] = dict(kind="plant.banana", h=4, box="-34 -54 68 56",
    ref="Musa (East African highland banana), Chagga home gardens", paths=[
    ("stem base", "M -2.5,1.5 C -2.6,-8 -2.1,-16 -1.6,-22.5 L 1.6,-22.5 C 2.1,-16 2.6,-8 3,1.5 Z"),
    ("stem shade", "M 0.6,-22 L 0.9,2 L 3.5,2 L 3,-22 Z"),
    ("leaf base", "M 0,-22 C -6,-30 -12,-38 -14,-46 C -10,-44 -4,-36 1,-24 Z M 0,-22 C -10,-24 -22,-24 -30,-18 C -32,-14 -28,-14 -26,-16 C -22,-18 -20,-17 -17,-19.5 C -12,-21 -6,-22 0,-21 Z M 0,-22 C 10,-26 22,-26 30,-20 C 32,-16 28,-16 26,-18 C 18,-22 8,-22 1,-21 Z M 0,-23 C 6,-32 10,-40 16,-46 C 16,-42 10,-34 2,-22 Z M 0,-20 C 8,-18 16,-12 20,-4 L 18,-4 C 16,-8 14,-6 12,-10 C 9,-12 6,-14 0,-19 Z M -0.5,-23 C -2,-32 -1,-42 2,-51 C 4,-42 3,-32 1,-23 Z"),
    ("leaf shade", "M -40,-20.5 L 40,-21.5 L 40,2 L -40,2 Z"),
    ("leaf lit", "M -1,-24 C -2,-33 -1,-42 1.5,-50 C 1,-42 0.5,-33 0,-24 Z M -2,-25 C -7,-32 -11,-39 -13,-45 C -9,-40 -5,-33 -1,-25 Z"),
    ("leaf line", "M 0,-22 C -10,-23 -20,-22 -28,-17 M 0,-22 C 10,-24 20,-24 28,-19 M 0,-23 C 5,-31 10,-38 15,-45", 0.7),
])
A["plant/banana-b"] = dict(kind="plant.banana", h=3.4, box="-30 -46 60 48",
    ref="Musa, young plant with a torn leaf", paths=[
    ("stem base", "M -2,1.5 C -2,-6 -1.8,-12 -1.4,-17.5 L 1.4,-17.5 C 1.8,-12 2.2,-6 2.6,1.5 Z"),
    ("leaf base", "M 0,-17 C -8,-24 -16,-26 -26,-22 C -24,-19 -20,-20 -16,-19 C -10,-19 -5,-18 0,-16 Z M 0,-17.5 C 4,-26 10,-34 18,-40 C 18,-36 14,-32 12,-30 C 14,-29 12,-27 9,-25 C 6,-22 3,-19 1,-16.5 Z M 0,-16 C 8,-14 16,-8 22,0 L 20,0.5 C 15,-6 8,-11 0,-14.5 Z M -0.5,-18 C -3,-26 -4,-34 -2,-43 C 0,-36 1,-26 0.8,-18 Z"),
    ("leaf shade", "M -34,-15 L 34,-15 L 34,2 L -34,2 Z"),
    ("leaf line", "M 0,-17 C -8,-20 -16,-22 -24,-21 M 0,-17.5 C 5,-25 11,-32 17,-38", 0.6),
])

# ---------------------------------------------------------------- houses (Moshi)
REF_MOSHI = "Moshi and Kilimanjaro foothills: plastered single-storey houses under corrugated iron roofs"
A["house/moshi-a"] = dict(kind="house.moshi", h=5.2, box="-19 -20 38 22", ref=REF_MOSHI, paths=[
    ("wall base", "M -15,1.5 L -15,-10.6 L 5.5,-11.2 L 13.2,-9.4 L 13.4,0.8 L 5.8,1.5 Z"),
    ("wall shade", "M 5.8,2 L 5.5,-11.4 L 14,-9.4 L 14,2 Z"),
    ("roof base", "M -17,-10.2 L -9.5,-17.6 L 6.2,-18 L 7.6,-11.6 Z M 7.6,-11.6 L 6.2,-18 L 15,-9 Z"),
    ("roof shade", "M 7.6,-11.6 L 6.2,-18 L 15,-9 Z"),
    ("roof line", "M -12,-11.2 L -6.6,-17.3 M -7,-11.4 L -2.2,-17.5 M -2,-11.5 L 2.4,-17.7 M 3,-11.6 L 5.8,-17.6", 0.45),
    ("opening base", "M -3.5,1.5 L -3.6,-6.8 L -0.6,-6.9 L -0.5,1.5 Z M -12,-4.2 L -12,-7.6 L -8.6,-7.7 L -8.6,-4.3 Z M 8.4,-3.6 L 8.3,-6.6 L 10.6,-6.2 L 10.7,-3.3 Z"),
    ("opening glow", "M -12,-4.2 L -12,-7.6 L -8.6,-7.7 L -8.6,-4.3 Z M 8.4,-3.6 L 8.3,-6.6 L 10.6,-6.2 L 10.7,-3.3 Z"),
])
A["house/moshi-b"] = dict(kind="house.moshi", h=5.6, box="-22 -19 44 21", ref=REF_MOSHI, paths=[
    ("wall base", "M -11,1.5 L -11,-9 L -0.5,-15.5 L 10,-9.4 L 18.5,-8 L 18.6,1 L 10.2,1.5 Z"),
    ("wall shade", "M 10.2,2 L 10,-9.6 L 19,-8 L 19,2 Z"),
    ("roof base", "M -0.5,-15.8 L 10.6,-9 L 19.5,-7.6 L 9,-14.6 Z M -12.4,-8.4 L -0.5,-16.2 L 0.4,-15.4 L -11.2,-7.8 Z M -11,-6.6 L -19,-4.6 L -19.2,-3.6 L -11,-5.4 Z"),
    ("roof line", "M 2.6,-14.6 L 13,-8.5 M 5.6,-14.6 L 15.8,-8.1", 0.45),
    ("wall line", "M -18.4,-4 L -18.4,1.5 M -14.6,-5 L -14.6,1.5", 0.7),
    ("opening base", "M 1,1.5 L 1,-6.5 L 4,-6.6 L 4.1,1.5 Z M -7.5,-3.5 L -7.5,-7 L -4.6,-7.1 L -4.6,-3.6 Z M 12.4,-3.2 L 12.3,-6.2 L 15.2,-5.8 L 15.3,-2.9 Z"),
    ("opening glow", "M -7.5,-3.5 L -7.5,-7 L -4.6,-7.1 L -4.6,-3.6 Z"),
])
A["house/moshi-c"] = dict(kind="house.moshi", h=4.6, box="-23 -15 46 17",
    ref=REF_MOSHI + " (a duka: a small shop with a painted band)", paths=[
    ("wall base", "M -20,1.5 L -20,-9.2 L 12,-9.8 L 17.6,-8.8 L 17.8,1 L 12.2,1.5 Z"),
    ("wall shade", "M 12.2,2 L 12,-10 L 18,-8.8 L 18,2 Z"),
    ("paint base", "M -20,-2.6 L 12.2,-2.9 L 12.2,1.5 L -20,1.5 Z"),
    ("roof base", "M -21.6,-9 L -20.2,-12.6 L 13.4,-13.2 L 13.2,-9.8 Z M 13.2,-9.8 L 13.4,-13.2 L 19,-9.6 L 18.6,-8.6 Z"),
    ("roof shade", "M 13.2,-9.8 L 13.4,-13.2 L 19,-9.6 L 18.6,-8.6 Z"),
    ("roof line", "M -16,-9.1 L -15,-12.6 M -9,-9.3 L -8.2,-12.8 M -2,-9.5 L -1.4,-12.9 M 5,-9.6 L 5.6,-13", 0.45),
    ("opening base", "M -16,1.5 L -16,-6.4 L -11.6,-6.5 L -11.6,1.5 Z M -5,1.5 L -5,-6.6 L -0.8,-6.7 L -0.8,1.5 Z M 5,-4 L 5,-7 L 8.6,-7.1 L 8.6,-4.1 Z"),
    ("opening glow", "M -16,1.5 L -16,-6.4 L -11.6,-6.5 L -11.6,1.5 Z M 5,-4 L 5,-7 L 8.6,-7.1 L 8.6,-4.1 Z"),
])

# ---------------------------------------------------------------- rocks
A["rock/boulder-a"] = dict(kind="rock.boulder", h=1.6, box="-20 -18 40 20", ref="granite boulder", paths=[
    ("rock base", "M -16,1.5 C -18,-4 -14,-10 -8,-12 C -4,-16 6,-15 10,-10 C 16,-8 18,-2 16,1.5 Z"),
    ("rock lit", "M -15,-5 C -10,-12 -2,-15 6,-12 C 0,-10 -8,-8 -15,-5 Z"),
    ("rock shade", "M 2,2 C 6,-4 12,-6 20,-6 L 20,2 Z"),
    ("rock line", "M -4,-10 c 1,3 0,6 -2,8", 0.8),
])
A["rock/boulder-b"] = dict(kind="rock.boulder", h=1.1, box="-26 -13 52 15", ref="split boulder", paths=[
    ("rock base", "M -24,1.5 C -24,-3 -20,-7 -12,-8 C -8,-12 2,-12 6,-8 L 8,-9 C 14,-9 22,-5 22,1.5 Z"),
    ("rock lit", "M -22,-2 C -18,-6 -12,-8 -6,-9.5 C -12,-6 -16,-4 -22,-2 Z M 7,-8.6 C 12,-9 17,-7 19,-4 C 15,-6 11,-7.5 7,-8.6 Z"),
    ("rock shade", "M 6,-8 L 4,2 L 24,2 L 24,-2 Z"),
])

# ---------------------------------------------------------------- prayer flags
# Hang from the top edge: anchor (0,0) is the top-left corner on the string.
A["cloth/prayer-flag-a"] = dict(kind="cloth.prayerflag", h=0.3, box="-1 -1 13 14", anchor="top",
    ref="lungta (Tibetan prayer flag), Khumbu", paths=[
    ("cloth base", "M 0,0 L 10,0.4 L 10.3,11 C 8.4,10.4 6.4,11.4 4.2,10.7 C 2.4,11.3 1.2,10.6 -0.2,11.1 Z"),
    ("cloth shade", "M 6.5,0 L 11,0 L 11,12 L 7.6,12 C 8,8 7.4,4 6.5,0 Z"),
    ("cloth line", "M 2,3.2 L 8.2,3.4 M 2,5.2 L 7.4,5.3 M 2.2,7.2 L 8,7.3", 0.45),
])
A["cloth/prayer-flag-b"] = dict(kind="cloth.prayerflag", h=0.3, box="-1 -1 13 15", anchor="top",
    ref="lungta, weathered and frayed", paths=[
    ("cloth base", "M 0,0 L 10.2,0.2 L 10,9.8 L 9,11.6 L 8.2,9.9 L 6.8,12 L 5.8,10.2 L 4.4,11.8 L 3.4,10.1 L 2,11.4 L 1.2,10 L 0,11 Z"),
    ("cloth shade", "M 0,6 C 3,5 7,7 11,6 L 11,13 L 0,13 Z"),
    ("cloth line", "M 2,3 L 8,3.1 M 2.2,5 L 7.6,5.1", 0.45),
])


def svg(name, a):
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{a["box"]}" data-kind="{a["kind"]}" '
             f'data-height-m="{a["h"]}" data-lighting="left"'
             + (f' data-anchor="{a["anchor"]}"' if a.get("anchor") else "")
             + f' data-ref="{a["ref"]}">']
    for p in a["paths"]:
        cls, d = p[0], p[1]
        if cls.endswith(" line"):
            sw = p[2] if len(p) > 2 else 1
            lines.append(f'  <path class="{cls}" d="{d}" fill="none" stroke-width="{sw}" stroke-linecap="round"/>')
        else:
            lines.append(f'  <path class="{cls}" d="{d}"/>')
    lines.append("</svg>\n")
    return "\n".join(lines)


manifest = {}
for name, a in A.items():
    path = os.path.join(ROOT, name + ".svg")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(svg(name, a))
    manifest.setdefault(a["kind"], []).append({"file": name + ".svg", "heightM": a["h"], "ref": a["ref"]})
with open(os.path.join(ROOT, "manifest.json"), "w") as f:
    json.dump({"schema": 1, "kinds": manifest}, f, indent=1, ensure_ascii=False)
    f.write("\n")
print(len(A), "assets,", len(manifest), "kinds")
