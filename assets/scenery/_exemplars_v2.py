"""Second batch of scenery assets: more tree species (so scenes are not green
everywhere) and clouds. Run from the repo root: python3 assets/scenery/_exemplars_v2.py

Crowns and clouds are composed from hand-placed lobes (position and size chosen
per species, so each keeps its silhouette: tiered maples, umbrella sakura,
narrow ginkgo, airy jacaranda, flat flame trees, dense mango domes). Each lobe
is drawn as a wobbly blob, so no two edges repeat. The SVG files are the source
of truth afterwards; edit them freely.
"""
import json
import math
import os
import random

ROOT = os.path.dirname(os.path.abspath(__file__))
f1 = lambda v: f"{v:.1f}".replace("-0.0", "0.0")


def smooth_closed(pts):
    n = len(pts)
    d = f"M {f1(pts[0][0])},{f1(pts[0][1])}"
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C {f1(c1[0])},{f1(c1[1])} {f1(c2[0])},{f1(c2[1])} {f1(p2[0])},{f1(p2[1])}"
    return d + " Z"


def blob(cx, cy, rx, ry, rnd, wob=0.13, n=8):
    off = rnd.uniform(0, 2 * math.pi)
    pts = []
    for i in range(n):
        a = off + 2 * math.pi * i / n + rnd.uniform(-0.18, 0.18)
        k = 1 + rnd.uniform(-wob, wob)
        pts.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k))
    return smooth_closed(pts), pts


def limb(pts, w0, w1):
    """A tapered branch along a polyline, as one filled outline."""
    left, right = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        nx, ny = -dy / L * w, dx / L * w
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    out = left + right[::-1]
    return "M " + " L ".join(f"{f1(x)},{f1(y)}" for x, y in out) + " Z"


def crown(lobes, seed, mat="foliage", lit_top=0.5, shade_at=0.55, wob=0.13):
    """lobes: (cx, cy, rx, ry). Returns base, shade and lit paths and the extent."""
    rnd = random.Random(seed)
    base, allpts = [], []
    for cx, cy, rx, ry in lobes:
        d, pts = blob(cx, cy, rx, ry, rnd, wob)
        base.append(d)
        allpts += pts
    xs = [p[0] for p in allpts]
    ys = [p[1] for p in allpts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    # shade: everything below a wavy line through the lower part of the crown
    line_y = y0 + (y1 - y0) * shade_at
    wave = []
    steps = 14
    for i in range(steps + 1):
        x = x0 - 6 + (x1 - x0 + 12) * i / steps
        wave.append((x, line_y + rnd.uniform(-1, 1) * (y1 - y0) * 0.07 + (x - (x0 + x1) / 2) / (x1 - x0) * (y1 - y0) * -0.12))
    shade = "M " + " L ".join(f"{f1(x)},{f1(y)}" for x, y in wave) + f" L {f1(x1 + 6)},{f1(y1 + 8)} L {f1(x0 - 6)},{f1(y1 + 8)} Z"
    # lit: rim crescents on the upper-left of the upper lobes
    lit = []
    for cx, cy, rx, ry in lobes:
        if cy < y0 + (y1 - y0) * lit_top:
            d, _ = blob(cx - rx * 0.42, cy - ry * 0.48, rx * 0.62, ry * 0.55, rnd, wob)
            lit.append(d)
    return [(f"{mat} base", " ".join(base)), (f"{mat} shade", shade), (f"{mat} lit", " ".join(lit))], (x0, x1, y0, y1)


def box_of(ext, trunk_w=8):
    x0, x1, y0, _ = ext
    w = max(abs(x0), abs(x1)) + 2
    top = math.ceil(-y0 + 2)
    return f"{-math.ceil(w)} {-top} {2 * math.ceil(w)} {top + 2}"


A = {}


def tree(name, species, h, ref, lobes, trunk, branches=(), seed=1, **kw):
    paths, ext = crown(lobes, seed, **kw)
    out = [("trunk base", " ".join(trunk))]
    out.append(("trunk shade", limb([(2, 2), (2.5, -ext[3] * 0.0 - 14)], 3, 1.5)))
    out += paths
    if branches:
        out.append(("branch base", " ".join(branches)))
    A[name] = dict(kind="tree." + species.split("-")[0], species=species, h=h, box=box_of(ext), ref=ref, paths=out)


# --- Japanese maple (Acer palmatum): low-branching, wide, layered tiers
tree("tree/maple-a", "maple", 6, "Acer palmatum, layered crown, Kawaguchiko momiji corridor",
     lobes=[(-44, -34, 16, 8), (-24, -36, 17, 9), (-3, -33, 17, 8), (19, -36, 16, 9), (40, -33, 15, 8),
            (-33, -50, 16, 9), (-11, -52, 18, 10), (13, -51, 17, 10), (33, -49, 14, 8),
            (-18, -65, 14, 8), (4, -67, 16, 9), (23, -63, 12, 7), (-2, -77, 11, 6)],
     trunk=[limb([(-1, 2), (-2, -14), (-12, -30), (-26, -38)], 6, 1.6), limb([(1, 2), (3, -16), (14, -30), (30, -40)], 6, 1.6),
            limb([(0, -12), (2, -34), (0, -56)], 3.5, 1.2)], seed=11, shade_at=0.6)
tree("tree/maple-b", "maple", 4.5, "Acer palmatum, young rounded tree",
     lobes=[(-26, -30, 14, 9), (-6, -28, 16, 9), (16, -30, 14, 9), (-18, -44, 15, 10), (6, -46, 16, 10),
            (24, -42, 11, 8), (-6, -59, 14, 9), (12, -57, 10, 7)],
     trunk=[limb([(0, 2), (-1, -12), (-10, -26)], 4.5, 1.4), limb([(0, -8), (4, -20), (14, -30)], 3, 1.2)], seed=12)
# --- Yoshino cherry (Prunus x yedoensis): broad umbrella of blossom, dark limbs showing through
tree("tree/sakura-a", "sakura", 7, "Prunus x yedoensis (Somei-yoshino), lakeside promenade",
     lobes=[(-62, -40, 18, 12), (-44, -50, 20, 14), (-22, -58, 22, 15), (2, -62, 22, 15), (26, -60, 22, 15),
            (48, -52, 20, 13), (66, -42, 16, 11), (-30, -40, 16, 10), (12, -44, 18, 11), (40, -38, 15, 9),
            (-8, -74, 16, 10), (18, -76, 14, 9)],
     trunk=[limb([(-2, 2), (-4, -12), (-10, -26)], 9, 5), limb([(-9, -24), (-28, -36), (-50, -44)], 4.5, 1.4),
            limb([(-8, -24), (8, -40), (30, -52)], 4.5, 1.4), limb([(-8, -26), (-4, -46), (4, -62)], 3.2, 1.2)],
     branches=[limb([(-34, -38), (-46, -46), (-58, -46)], 1.8, 0.8), limb([(20, -46), (38, -50), (56, -48)], 1.8, 0.8),
               limb([(-4, -48), (-18, -56)], 1.4, 0.7)], seed=13, shade_at=0.62, wob=0.16)
tree("tree/sakura-b", "sakura", 5.5, "Prunus serrulata, smaller, leaning toward the water",
     lobes=[(-40, -36, 15, 10), (-22, -46, 18, 13), (0, -50, 18, 13), (22, -46, 17, 12), (40, -38, 14, 9),
            (-10, -34, 15, 9), (14, -32, 13, 8), (-6, -62, 13, 9)],
     trunk=[limb([(0, 2), (3, -12), (8, -24)], 7, 4), limb([(7, -22), (-6, -34), (-26, -40)], 3.6, 1.2),
            limb([(8, -22), (20, -34), (34, -38)], 3.4, 1.2)],
     branches=[limb([(-14, -38), (-30, -42)], 1.5, 0.7), limb([(18, -36), (30, -40)], 1.4, 0.7)], seed=14, wob=0.16)
# --- Ginkgo: tall and narrow, gold in autumn
tree("tree/ginkgo-a", "ginkgo", 12, "Ginkgo biloba, Fujikawaguchiko town",
     lobes=[(-6, -40, 17, 16), (8, -48, 15, 17), (-5, -62, 15, 17), (6, -74, 13, 16), (-3, -88, 11, 15),
            (2, -100, 7, 10)],
     trunk=[limb([(0, 2), (0, -40), (1, -90)], 5, 1.4)], seed=15, lit_top=0.7)
# --- Jacaranda: airy umbrella, purple, branches visible
tree("tree/jacaranda-a", "jacaranda", 9, "Jacaranda mimosifolia, street tree in Moshi",
     lobes=[(-52, -58, 17, 10), (-30, -66, 18, 11), (-6, -70, 18, 11), (18, -68, 18, 11), (42, -60, 16, 10),
            (-40, -48, 12, 7), (30, -48, 12, 7), (6, -54, 13, 7)],
     trunk=[limb([(0, 2), (-1, -22), (-4, -34)], 6, 3.5), limb([(-4, -32), (-22, -46), (-42, -54)], 3, 1),
            limb([(-3, -32), (14, -46), (36, -54)], 3, 1), limb([(-3, -34), (-2, -52), (-4, -64)], 2.4, 1)],
     branches=[limb([(-22, -48), (-34, -58)], 1.4, 0.6), limb([(16, -48), (24, -60)], 1.4, 0.6)], seed=16, wob=0.18)
# --- Flame tree (Delonix regia): very wide and flat-topped
tree("tree/flame-a", "flame", 8, "Delonix regia, flowering, Kilimanjaro region",
     lobes=[(-66, -46, 18, 8), (-44, -52, 20, 9), (-20, -56, 22, 9), (6, -57, 22, 9), (32, -55, 21, 9),
            (56, -50, 19, 8), (74, -44, 13, 7), (-50, -40, 14, 6), (20, -42, 18, 6), (-14, -44, 16, 6)],
     trunk=[limb([(0, 2), (1, -14), (-2, -26)], 6, 4), limb([(-2, -24), (-26, -34), (-56, -40)], 3.2, 1),
            limb([(-1, -24), (24, -36), (56, -42)], 3.2, 1)], seed=17, shade_at=0.6)
# --- Mango: dense dark dome, the shade tree of every village yard
tree("tree/mango-a", "mango", 11, "Mangifera indica, village shade tree",
     lobes=[(-40, -36, 20, 15), (-14, -34, 22, 16), (14, -35, 22, 16), (40, -38, 19, 14), (-30, -58, 22, 17),
            (0, -62, 24, 18), (28, -58, 21, 16), (-14, -80, 18, 13), (12, -82, 18, 13), (0, -94, 12, 8)],
     trunk=[limb([(0, 2), (0, -16), (-2, -26)], 8, 5)], seed=18, shade_at=0.5)


# --- clouds: units are 10 m; the origin is the middle of the cloud base
def cloud(name, kind, ref, lobes, seed, flat=None):
    rnd = random.Random(seed)
    paths, ext = crown(lobes, seed, mat="cloud", lit_top=0.55, shade_at=0.66, wob=0.1)
    if flat:  # a flat base that reads as the condensation level
        d, _ = blob(0, -flat[1], flat[0], flat[1], rnd, 0.04, 10)
        paths[0] = ("cloud base", paths[0][1] + " " + d)
    x0, x1, y0, y1 = ext
    h = round(-y0 * 10)
    w = max(abs(x0), abs(x1)) + 2
    A[name] = dict(kind="cloud." + kind, h=h, box=f"{-math.ceil(w)} {-math.ceil(-y0 + 2)} {2 * math.ceil(w)} {math.ceil(-y0 + 4)}", ref=ref, paths=paths)


cloud("cloud/cumulus-a", "cumulus", "fair-weather cumulus, flat base",
      [(-56, -16, 24, 14), (-32, -28, 26, 22), (-2, -40, 30, 30), (30, -30, 26, 22), (56, -17, 22, 14), (12, -20, 26, 16)], 21, flat=(74, 7))
cloud("cloud/cumulus-b", "cumulus", "small cumulus",
      [(-34, -12, 18, 11), (-12, -22, 20, 18), (14, -20, 18, 16), (34, -11, 15, 10)], 22, flat=(46, 5))
cloud("cloud/cumulus-c", "cumulus", "towering cumulus (cumulus congestus)",
      [(-50, -18, 24, 16), (-24, -34, 26, 24), (4, -56, 28, 28), (-8, -84, 22, 22), (14, -100, 16, 16), (30, -36, 26, 22), (54, -18, 20, 14)], 23, flat=(70, 7))
cloud("cloud/stratus-a", "stratocumulus", "cloud belt on a mountain flank: a long base with uneven heaps on top",
      [(-196, -12, 36, 11), (-150, -22, 34, 20), (-104, -16, 36, 15), (-58, -30, 38, 28), (-14, -20, 34, 17),
       (30, -34, 36, 30), (76, -22, 36, 19), (118, -14, 32, 12), (160, -24, 30, 20), (200, -12, 30, 10)], 24, flat=(230, 8))
cloud("cloud/stratus-b", "stratocumulus", "shorter, broken piece of a cloud belt",
      [(-90, -10, 28, 9), (-58, -20, 30, 18), (-18, -26, 32, 24), (22, -16, 30, 14), (60, -22, 26, 18), (92, -10, 22, 8)], 25, flat=(104, 6))


def svg(a):
    attrs = (f'viewBox="{a["box"]}" data-kind="{a["kind"]}" data-height-m="{a["h"]}" data-lighting="left"'
             + (f' data-species="{a["species"]}"' if a.get("species") else "") + f' data-ref="{a["ref"]}"')
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" {attrs}>']
    for cls, d in a["paths"]:
        if d:
            lines.append(f'  <path class="{cls}" d="{d}"/>')
    lines.append("</svg>\n")
    return "\n".join(lines)


mpath = os.path.join(ROOT, "manifest.json")
manifest = json.load(open(mpath))
for name, a in A.items():
    path = os.path.join(ROOT, name + ".svg")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(svg(a))
    lst = manifest["kinds"].setdefault(a["kind"], [])
    lst[:] = [e for e in lst if e["file"] != name + ".svg"]
    lst.append({"file": name + ".svg", "heightM": a["h"], "ref": a["ref"], **({"species": a["species"]} if a.get("species") else {})})
with open(mpath, "w") as f:
    json.dump(manifest, f, indent=1, ensure_ascii=False)
    f.write("\n")
print(len(A), "assets written")
