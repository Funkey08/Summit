"""New scenery assets for the wave-3 Oceania and polar scenes (kosciuszko, carstensz,
observation-hill, vinson, aoraki, taranaki).

Run from the repo root: python3 assets/scenery/_wave3_oceania_polar.py
It only writes its own SVG files (listed when it runs); it does not touch
manifest.json or any other batch. Drawing helpers come from _v3_lib.py
(read-only): hand-placed parts jittered by a seeded generator, three tones per
material, lit from the upper left, origin at the ground anchor.
"""
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import _v3_lib as lib  # noqa: E402
from _v3_lib import add, blob, blade, f1, limb, poly, smooth_closed  # noqa: E402


def squircle(cx, cy, rx, ry, rnd, p=3.2, n=22, wob=0.05, floor=None):
    """A rounded block (weathered granite corestone): between an ellipse and a box,
    every point jittered, the bottom flattened onto the ground when `floor` is set."""
    pts = []
    off = rnd.uniform(-0.2, 0.2)
    for i in range(n):
        a = off + 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        k = 1 + rnd.uniform(-wob, wob)
        x = cx + rx * k * math.copysign(abs(c) ** (2 / p), c)
        y = cy + ry * k * math.copysign(abs(s) ** (2 / p), s)
        if floor is not None:
            y = min(y, floor)
        pts.append((x, y))
    return pts


def right_of(xs, y0, y1, rnd, far=400, wig=1.6):
    """Everything right of a wavy, slightly leaning line (the shade side, light from the left)."""
    pts = []
    steps = 8
    for i in range(steps + 1):
        y = y0 + (y1 - y0) * i / steps
        x = xs[0] + (xs[1] - xs[0]) * i / steps + rnd.uniform(-wig, wig)
        pts.append((x, y))
    return poly(pts + [(far, y1), (far, y0)])


# ================================================================ Kosciuszko
def granite_tors():
    """Granite tors of the Main Range (Ramshead, Etheridge Ridge, the tors above Rawson
    Pass): rounded corestones stacked on a broad base block, split by joints, lichen-grey."""
    specs = (
        ("rock/granite-tor-a", 5.5, 1201, [  # (cx, cy, rx, ry) bottom up
            (-6, -9, 30, 10.5), (12, -24, 15, 7.5), (-12, -25.5, 12, 8.5), (-3, -38, 9, 6.0)]),
        ("rock/granite-tor-b", 3.6, 1202, [
            (2, -8, 26, 9.5), (-8, -22, 14, 7.0), (10, -20, 9, 5.5)]),
        ("rock/granite-tor-c", 2.4, 1203, [
            (0, -7, 22, 8.5), (5, -18, 10, 5.5)]),
    )
    for name, h_m, seed, blocks in specs:
        rnd = random.Random(seed)
        base, shade, lit, lines = [], [], [], []
        for k, (cx, cy, rx, ry) in enumerate(blocks):
            floor = 1.5 if k == 0 else cy + ry * 0.92
            pts = squircle(cx, cy, rx, ry, rnd, p=3.0 + rnd.uniform(-0.4, 0.5), floor=floor)
            base.append(smooth_closed(pts))
            # shade: the right third of each block and its underside
            sx = cx + rx * rnd.uniform(0.18, 0.36)
            shade.append(poly([(sx, cy - ry * 1.2), (sx + rnd.uniform(-2, 2), cy - ry * 0.2), (sx - rx * 0.25, cy + ry * 0.55),
                               (cx - rx * 1.3, cy + ry * 0.72), (cx - rx * 1.3, cy + ry * 1.3), (cx + rx * 1.4, cy + ry * 1.3),
                               (cx + rx * 1.4, cy - ry * 1.2)]))
            # lit: a cap on the upper left
            d, _ = blob(cx - rx * 0.38, cy - ry * 0.55, rx * 0.42, ry * 0.32, rnd, 0.15)
            lit.append(d)
            # one joint crack in the bigger blocks
            if rx > 12:
                jx = cx + rnd.uniform(-0.25, 0.1) * rx
                lines.append(f"M {f1(jx)},{f1(cy - ry * 0.85)} L {f1(jx + rnd.uniform(-1.5, 1.5))},{f1(cy - ry * 0.1)} L {f1(jx + rnd.uniform(-2, 2))},{f1(cy + ry * 0.6)}")
        paths = [("rock base", " ".join(base)), ("rock shade", " ".join(shade)), ("rock lit", " ".join(lit)),
                 ("rock line", " ".join(lines), 0.7)]
        add(name, "rock.granite", h_m, "Granite tors of the Kosciuszko Main Range (Ramshead Range, Etheridge Ridge)", paths,
            extra={"rock": "granite"})


def billy_buttons():
    """Craspedia (billy buttons): a low tuft of grey-green leaves and a few yellow
    drumstick heads on stiff stalks of different heights; snow daisies (Celmisia) beside."""
    for name, seed, heads in (
            ("plant/billy-button-a", 1301, [(-6, -30), (-1, -36), (4, -27), (9, -33), (-11, -23), (2, -20)]),
            ("plant/billy-button-b", 1302, [(-4, -26), (3, -33), (8, -24), (-9, -30)])):
        rnd = random.Random(seed)
        leaves = []
        for k in range(9):
            a = math.radians(-70 + 140 * k / 8 + rnd.uniform(-8, 8))
            L = rnd.uniform(9, 14)
            p0 = (rnd.uniform(-2, 2), 1.4)
            p2 = (p0[0] + math.sin(a) * L, 1.4 - math.cos(a) * L * 0.55)
            p1 = (p0[0] + math.sin(a) * L * 0.4, p2[1] - 3)
            leaves.append(blade(p0, p1, p2, rnd.uniform(1.6, 2.4), rnd))
        stems, flowers, fshade = [], [], []
        for hx, hy in heads:
            hx += rnd.uniform(-1, 1)
            stems.append(limb([(hx * 0.25, 0), (hx * 0.6, hy * 0.5), (hx, hy)], 0.75, 0.45))
            r = rnd.uniform(2.6, 3.4)
            d, _ = blob(hx, hy - r * 0.6, r, r * 0.92, rnd, 0.08, 9)
            flowers.append(d)
            fshade.append(poly([(hx + r * 0.1, hy - r * 1.8), (hx + r * 1.4, hy - r * 1.8), (hx + r * 1.4, hy + r), (hx - r * 1.2, hy + r),
                                (hx - r * 0.6, hy)]))
        paths = [("stem base", " ".join(stems)), ("foliage base", " ".join(leaves)),
                 ("foliage shade", right_of((2, 4), -16, 3, rnd)), ("flower base", " ".join(flowers)),
                 ("flower shade", " ".join(fshade))]
        add(name, "plant.wildflowers", 0.45, "Craspedia (billy buttons), Kosciuszko alpine herbfield", paths,
            species="billy-button", leaf="sage", flower="billyButton")


# ================================================================ Carstensz
def karst_blocks():
    """Grey limestone of the Lakes Valley: big angular blocks fallen from the wall, their
    tops cut into sharp karren and their faces fluted by rain (vertical rillen)."""
    for name, h_m, seed, outline in (
            ("rock/karst-a", 4.0, 1401, [(-30, 1.5), (-31, -12), (-29, -24), (-26, -31), (-21, -33), (-18, -30), (-14, -35), (-10, -33),
                                         (-6, -38), (-2, -35), (3, -36), (6, -33), (11, -35), (17, -32), (22, -33), (27, -27), (29, -14), (31, 1.5)]),
            ("rock/karst-b", 2.6, 1402, [(-27, 1.5), (-28, -8), (-25, -17), (-20, -21), (-15, -19), (-11, -24), (-6, -22), (-1, -25),
                                         (4, -21), (9, -23), (15, -20), (21, -17), (25, -9), (27, 1.5)]),
            ("rock/karst-c", 1.5, 1403, [(-21, 1.5), (-21, -6), (-17, -11), (-12, -12), (-8, -10), (-3, -14), (2, -12), (7, -13), (13, -10), (18, -7), (21, 1.5)])):
        rnd = random.Random(seed)
        pts = [(x + rnd.uniform(-0.5, 0.5), y + (rnd.uniform(-0.6, 0.6) if y < 0 else 0)) for x, y in outline]
        top = min(pts, key=lambda p: p[1])
        # shade: the right-hand face, split by a crooked edge from the highest point down
        shade = poly([top, (top[0] + 2.5, top[1] * 0.6), (top[0] + 0.8, top[1] * 0.25), (top[0] + 3.2, 2), (60, 2), (60, top[1] - 6)])
        # lit: the top planes on the left, a thin sliver under the crest
        lit = poly([pts[1], pts[2], pts[3], pts[4], pts[5], (pts[5][0] + 1, pts[5][1] + 6), (pts[2][0] + 2, pts[2][1] + 9)])
        # rillen: a few vertical flutes of different lengths, never evenly spaced
        flutes = []
        xs = sorted(rnd.uniform(pts[2][0] + 2, pts[-3][0] - 2) for _ in range(5))
        for x in xs:
            ytop = max(p[1] for p in pts if abs(p[0] - x) < 6) + 2
            ytop = min(ytop, -4)
            L = rnd.uniform(0.3, 0.7) * -ytop
            flutes.append(f"M {f1(x)},{f1(ytop)} L {f1(x + rnd.uniform(-0.8, 0.8))},{f1(ytop + L)}")
        add(name, "rock.limestone", h_m, "Fluted limestone blocks of the Lakes Valley below Carstensz Pyramid",
            [("rock base", poly(pts)), ("rock shade", shade), ("rock lit", lit), ("rock line", " ".join(flutes), 0.55)],
            extra={"rock": "limestone"})


# ================================================================ Taranaki
def leatherwood():
    """Leatherwood (Olearia colensoi) and mountain neinei thicket of the Pouākai subalpine scrub:
    a dense, wind-shorn, flat-topped bush of leathery leaves on a few gnarled grey stems."""
    for name, h_m, seed, lobes, stems in (
            ("shrub/leatherwood-a", 2.2, 1511,
             [(-27, -14, 12, 9), (-15, -23, 13, 10), (0, -27, 14, 10), (15, -24, 13, 9.5), (28, -15, 11, 8.5),
              (-22, -6, 10, 6), (8, -12, 15, 9), (-5, -12, 13, 8), (24, -6, 9, 5.5), (-32, -5, 6, 4.5)],
             [[(-12, 1.4), (-13, -3), (-15, -6)], [(3, 1.4), (4, -3), (2, -6)], [(14, 1.4), (16, -2), (18, -5)]]),
            ("shrub/leatherwood-b", 1.5, 1512,
             [(-17, -10, 10, 7.5), (-4, -16, 11, 8), (10, -14, 11, 7.5), (20, -7, 8, 5.5), (0, -7, 12, 6.5), (-22, -4, 6, 4)],
             [[(-8, 1.4), (-9, -2), (-11, -4)], [(6, 1.4), (7, -2), (9, -4)]])):
        parts, (x0, x1, y0, y1) = lib.crown(lobes, seed, lit_top=0.45, shade_at=0.5, wob=0.16)
        trunks = " ".join(limb(st, 2.2, 1.0) for st in stems)
        add(name, "shrub.leatherwood", h_m, "Olearia colensoi (leatherwood) scrub, Pouākai Range, Taranaki", [("trunk base", trunks)] + parts,
            species="leatherwood", leaf="leafDark")


# ================================================================ Vinson
def sastrugi():
    """Sastrugi: hard ridges of wind-packed snow on the glacier, carved by the katabatic
    wind into long, low prows that overhang toward the wind."""
    for name, h_m, seed, top in (
            ("rock/sastrugi-a", 0.7, 1701, [(-40, 1.5), (-34, -1.5), (-24, -3.5), (-12, -6.5), (-2, -9.5), (8, -12.5), (15, -13.4),
                                           (17.5, -12.0), (16.6, -9.6), (19.5, -8.2), (26, -4.2), (34, -1.4), (40, 1.5)]),
            ("rock/sastrugi-b", 0.5, 1702, [(-32, 1.5), (-24, -2.4), (-14, -4.6), (-6, -7.6), (2, -9.6), (6.8, -9.0), (6.0, -7.0),
                                           (11, -5.6), (18, -3.6), (26, -1.6), (32, 1.5)])):
        rnd = random.Random(seed)
        pts = [(x + rnd.uniform(-0.3, 0.3), y) for x, y in top]
        hi = min(range(len(pts)), key=lambda i: pts[i][1])
        shade = poly([pts[hi], pts[hi + 1], pts[hi + 2], (pts[hi + 2][0] + 4, 2), (60, 2), (60, -30), (pts[hi][0], -30)])
        under = poly([(pts[hi][0] + 0.5, pts[hi][1] + 1), (pts[hi + 1][0] + 0.4, pts[hi + 1][1] + 0.8),
                      (pts[hi + 2][0] - 1.5, pts[hi + 2][1] + 1.5), (pts[hi][0] - 6, pts[hi][1] + 5)])
        lit = poly([pts[2], pts[3], pts[4], pts[5], (pts[5][0] - 1, pts[5][1] + 2.5), (pts[3][0], pts[3][1] + 2), (pts[2][0], pts[2][1] + 1)])
        add(name, "rock.snow", h_m, "Sastrugi, wind-carved snow ridges on the glaciers of the Sentinel Range",
            [("snow base", poly(pts)), ("snow shade", shade + " " + under), ("snow lit", lit)])


def main():
    for f in (granite_tors, billy_buttons, karst_blocks, leatherwood, sastrugi):
        f()
    names = []
    for name, a in lib.A.items():
        path = os.path.join(ROOT, name + ".svg")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write(lib.svg(a))
        names.append(name)
    print(len(names), "assets written:", ", ".join(names))


if __name__ == "__main__":
    main()
