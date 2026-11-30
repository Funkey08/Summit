"""Europe and Caucasus scenery assets (wave 2): Edinburgh tenements for Arthur's Seat, an Alpine ibex
for Mont Blanc, Kazbegi cattle and a Georgian haystack for Kazbek.

Run from the repo root:  python3 assets/scenery/_v4_europe_caucasus.py
It writes only the files named below (it does not touch manifest.json, biomes.json or other
batches). The drawing helpers come from _v3_lib.py; the SVG files are the source of truth.

Style as v3: hand-placed outlines nudged by a seeded jitter, lit from the upper left, three tones
per material, restrained detail, the origin at the ground anchor.
"""
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import _v3_lib as lib  # noqa: E402
from _v3_lib import add, f1, limb, poly, smooth_closed  # noqa: E402

R = random.Random(0)


def J(pts, a=0.2):
    return poly([(x + R.uniform(-a, a), y + R.uniform(-a, a)) for x, y in pts])


def S(pts, a=0.15):
    """A smooth closed outline through jittered points."""
    return smooth_closed([(x + R.uniform(-a, a), y + R.uniform(-a, a)) for x, y in pts])


def lines(*segs):
    return " ".join(f"M {f1(a)},{f1(b)} L {f1(c)},{f1(d)}" for a, b, c, d in segs)


def win(x, y, w, h):
    return J([(x, y), (x + w, y + R.uniform(-0.12, 0.12)), (x + w + R.uniform(-0.1, 0.1), y + h), (x, y + h)], 0.06)


def windows(spec, lit=None):
    """Openings plus their night glow; `lit` picks which windows glow (default: about half, irregular)."""
    d = [win(*s) for s in spec]
    glow = [w for i, w in enumerate(d) if (lit(i) if lit else R.random() < 0.5)]
    return [("opening base", " ".join(d))] + ([("opening glow", " ".join(glow))] if glow else [])


def solid(paths):
    out = list(paths)
    for p in paths:
        mat, tone = p[0].split()[:2]
        if tone == "shade":
            out.insert(0, (f"{mat} base", p[1]))
    return out


# ============================================================ Edinburgh (Arthur's Seat from Calton Hill)
# 4 units per metre. Old Town and Canongate tenements: rubble sandstone, small-paned windows in
# irregular bays (no two floors alike), steep slate roofs with long chimney stacks and clay pots,
# crow-stepped gables. Seen from Regent Road they are roofs and upper floors over the trees.
def edinburgh():
    global R
    R = random.Random(9101)
    # a: a long four-storey tenement, eaves to the street, a stack on each party wall
    W0, W1, E = -26, 22, -60           # front wall from x W0 to W1, eaves height E (15 m)
    sideR = 29                          # the gable seen in shade on the right
    paths = [
        ("stone base", J([(W0, 1.5), (W0 + 0.4, E), (W1, E - 0.6), (W1, 1.5)])),
        ("stone shade", J([(W1, 1.5), (W1, E - 0.6), (sideR - 2.6, E - 13), (sideR, E - 13.6), (sideR + 0.4, 1)])),
        ("slate base", J([(W0 - 1.6, E + 0.8), (W0 + 4.6, E - 14.4), (W1 + 2.2, E - 14.8), (sideR - 1.4, E - 13.4), (W1 + 1.6, E + 0.4)])),
        ("slate lit", J([(W0 - 1.6, E + 0.8), (W0 + 4.6, E - 14.4), (W0 + 8.8, E - 14.4), (W0 + 3, E + 0.8)])),
        # a string course under the eaves and above the ground floor: the one line detail
        ("stone line", lines((W0 + 0.6, E + 3.2, W1 - 0.4, E + 2.7), (W0 + 0.5, -15.6, W1 - 0.3, -16.0)), 0.5),
        # chimney stacks: a long one on the left party wall, a squat one right of the ridge
        ("stone base", J([(W0 + 1.2, E - 9), (W0 + 1.4, E - 22), (W0 + 9.2, E - 22.4), (W0 + 9, E - 12)]) + " "
         + J([(W1 - 6.2, E - 14.2), (W1 - 6.0, E - 20.4), (W1 + 0.6, E - 20.6), (W1 + 0.6, E - 14.4)])),
        ("stone shade", J([(W0 + 6.6, E - 12), (W0 + 6.8, E - 22.2), (W0 + 9.2, E - 22.4), (W0 + 9, E - 12)]) + " "
         + J([(W1 - 1.4, E - 14.2), (W1 - 1.2, E - 20.4), (W1 + 0.6, E - 20.6), (W1 + 0.6, E - 14.4)])),
        ("tile base", " ".join(J([(x - 0.7, E - 22.2), (x - 0.6, E - 24.4), (x + 0.6, E - 24.6), (x + 0.7, E - 22.2)], 0.06)
                               for x in (W0 + 2.6, W0 + 4.6, W0 + 6.8, W0 + 8.2)) + " "
         + " ".join(J([(x - 0.7, E - 20.4), (x - 0.6, E - 22.2), (x + 0.6, E - 22.4), (x + 0.7, E - 20.4)], 0.06)
                    for x in (W1 - 4.8, W1 - 2.6, W1 - 0.6))),
    ]
    spec = []
    # four floors, bays not quite regular, the top floor smaller; a pend (close entry) on the ground floor
    # bays drift from floor to floor (the house was rebuilt piecemeal); some windows were blocked up
    bays = [W0 + 3.6, W0 + 12.8, W0 + 25.0, W0 + 36.4]
    for f, (y, h) in enumerate([(-13.0, 7.0), (-28.6, 8.4), (-42.2, 7.6), (-55.2, 6.0)]):
        for i, x in enumerate(bays):
            if (f, i) in ((0, 2), (1, 3), (2, 0), (3, 2)):
                continue
            spec.append((x + R.uniform(-1.2, 1.2) + (2.4 if f == 3 and i == 1 else 0), y + R.uniform(-0.4, 0.4), 4.0 if f == 1 else 3.4, h))
    lit = lambda i: i in (1, 4, 5, 9)
    paths += windows(spec, lit)
    paths += [("opening base", J([(W0 + 17.4, 1.5), (W0 + 17.4, -9.6), (W0 + 19.6, -11.2), (W0 + 22, -9.6), (W0 + 22, 1.5)], 0.08))]
    add("house/edinburgh-tenement-a", "house.edinburgh", 20,
        "Old Town / Canongate tenement, Edinburgh: four storeys of rubble sandstone, slate roof, long chimney stacks with clay pots",
        solid(paths))

    R = random.Random(9102)
    # b: a gable-fronted house with crow steps (17th-century Canongate style), five storeys in the gable
    paths = []
    x0, x1, E = -12, 12, -52
    steps = []
    # crow-stepped gable: up the left, a chimney at the apex, down the right, each step a little different
    n = 5
    for k in range(n):
        x = x0 + (k * (12 - 1.6)) / n
        y = E - k * 5.2
        steps += [(x + R.uniform(-0.2, 0.2), y), (x + R.uniform(-0.2, 0.2), y - 2.6), ((x + (12 - 1.6) / n) + R.uniform(-0.2, 0.2), y - 2.6)]
    apex_l, apex_r = -1.8, 1.8
    steps += [(apex_l, E - n * 5.2), (apex_l, E - n * 5.2 - 9), (apex_r, E - n * 5.2 - 9.2), (apex_r, E - n * 5.2)]
    for k in range(n - 1, -1, -1):
        x = x1 - (k * (12 - 1.6)) / n
        y = E - k * 5.2
        steps += [((x - (12 - 1.6) / n) + R.uniform(-0.2, 0.2), y - 2.6), (x + R.uniform(-0.2, 0.2), y - 2.6), (x + R.uniform(-0.2, 0.2), y)]
    front = [(x0, 1.5)] + steps + [(x1, 1.5)]
    paths += [("stone base", poly(front))]
    # the side wall in shade and the roof running back, seen past the right edge
    paths += [("stone shade", J([(x1, 1.5), (x1, E), (x1 + 8, E - 3.6), (x1 + 8.4, 1.2)])),
              # the roof runs back from the gable: its right-hand slope seen receding, eaves to the ridge
              ("slate base", J([(apex_r - 0.4, E - n * 5.2 + 0.6), (x1 - 0.2, E + 0.4), (x1 + 8.4, E - 3.4), (apex_r + 7.6, E - n * 5.2 - 3.0)])),
              ("slate shade", J([(apex_r + 3.6, E - n * 5.2 - 1.4), (x1 + 4.0, E - 1.4), (x1 + 8.4, E - 3.4), (apex_r + 7.6, E - n * 5.2 - 3.0)])),
              ("stone lit", J([(x0, -2), (x0, E + 2), (x0 + 1.6, E + 2), (x0 + 1.6, -2)], 0.1)),
              ("tile base", J([(apex_l + 0.4, E - n * 5.2 - 9), (apex_l + 0.5, E - n * 5.2 - 11.2), (apex_l + 1.5, E - n * 5.2 - 11.3), (apex_l + 1.6, E - n * 5.2 - 9)], 0.05) + " "
               + J([(apex_r - 1.6, E - n * 5.2 - 9.2), (apex_r - 1.5, E - n * 5.2 - 11), (apex_r - 0.5, E - n * 5.2 - 11.1), (apex_r - 0.4, E - n * 5.2 - 9.2)], 0.05)),
              ("stone line", lines((x0 + 0.4, -14.0, x1 - 0.3, -14.4)), 0.5)]
    spec = []
    for f, (y, h) in enumerate([(-11.0, 6.4), (-25.4, 7.4), (-38.4, 7.0), (-50.6, 6.4), (-62.6, 5.6), (-73.4, 4.6)]):
        xs = [-8.6, -1.8, 4.8] if f < 4 else ([-5.4, 2.2] if f == 4 else [-1.4])
        for i, x in enumerate(xs):
            if (f, i) in ((0, 1), (2, 2)):
                continue
            spec.append((x + R.uniform(-0.4, 0.4), y + R.uniform(-0.3, 0.3), 3.2, h))
    paths += windows(spec, lambda i: i in (1, 3, 4, 7, 9, 11))
    paths += [("opening base", J([(-2.8, 1.5), (-2.8, -8.4), (0.6, -8.6), (0.6, 1.5)], 0.08))]
    add("house/edinburgh-gable-a", "house.edinburgh", 25,
        "Canongate house with a crow-stepped gable to the street (17th-century Edinburgh), sandstone, slate roof behind",
        solid(paths))

    R = random.Random(9103)
    # c: a lower two-storey sandstone row with a pantiled roof and dormers (Calton Road, Abbeyhill)
    paths = []
    W0, W1, E = -22, 18, -28
    paths += [("stone base", J([(W0, 1.5), (W0, E), (W1, E - 0.4), (W1, 1.5)])),
              ("stone shade", J([(W1, 1.5), (W1, E - 0.4), (W1 + 6.4, E - 9.4), (W1 + 6.8, 1.2)])),
              ("tile base", J([(W0 - 1.4, E + 0.8), (W0 + 4.8, E - 12.6), (W1 + 1.2, E - 13.0), (W1 + 7, E - 9.6), (W1 + 1.4, E + 0.4)])),
              ("tile lit", J([(W0 - 1.4, E + 0.8), (W0 + 4.8, E - 12.6), (W0 + 8.4, E - 12.6), (W0 + 2.6, E + 0.8)])),
              ("tile line", lines((W0 + 3, E - 3.4, W1 - 0.6, E - 3.8), (W0 + 5.6, E - 8.2, W1 + 1.4, E - 8.6)), 0.4),
              # two dormers with their own little slate roofs
              ("stone base", J([(W0 + 9, E - 2), (W0 + 9, E - 8.4), (W0 + 15, E - 8.6), (W0 + 15, E - 2)]) + " " + J([(W0 + 26, E - 2.2), (W0 + 26, E - 8.6), (W0 + 32, E - 8.8), (W0 + 32, E - 2.2)])),
              ("slate base", J([(W0 + 8.2, E - 8.2), (W0 + 12, E - 11.8), (W0 + 15.8, E - 8.4)]) + " " + J([(W0 + 25.2, E - 8.4), (W0 + 29, E - 12.2), (W0 + 32.8, E - 8.6)])),
              ("stone base", J([(W1 - 6, E - 10), (W1 - 5.8, E - 18), (W1 + 0.2, E - 18.2), (W1, E - 11)])),
              ("stone shade", J([(W1 - 2, E - 10.6), (W1 - 1.8, E - 18.1), (W1 + 0.2, E - 18.2), (W1, E - 11)])),
              ("tile base", " ".join(J([(x - 0.6, E - 18), (x - 0.5, E - 19.8), (x + 0.5, E - 19.9), (x + 0.6, E - 18)], 0.05) for x in (W1 - 4.4, W1 - 2.6, W1 - 0.8)))]
    spec = [(W0 + 3.4, -11.4, 3.6, 6.4), (W0 + 11.8, -11.0, 3.6, 6.6), (W0 + 28.4, -11.6, 3.6, 6.4), (W0 + 35, -11.2, 3.4, 6.2),
            (W0 + 3.6, -24.6, 3.4, 5.6), (W0 + 20.6, -24.4, 3.4, 5.6), (W0 + 35.2, -24.8, 3.2, 5.4),
            (W0 + 10.6, E - 6.6, 2.8, 3.4), (W0 + 27.6, E - 6.8, 2.8, 3.4)]
    paths += windows(spec, lambda i: i in (0, 3, 5, 8))
    paths += [("opening base", J([(W0 + 20.2, 1.5), (W0 + 20.2, -8.8), (W0 + 23.4, -9.0), (W0 + 23.4, 1.5)], 0.08))]
    add("house/edinburgh-row-a", "house.edinburgh", 10,
        "Two-storey sandstone row with a red pantiled roof and dormers (Calton Road and Abbeyhill, Edinburgh)",
        solid(paths))


# ============================================================ animals (10 units per metre)
def leg(x0, y0, x1, w0, w1, bend=0.0):
    """A tapered leg from the body (x0, y0) to the ground at x1, with a slight knee."""
    mid = ((x0 + x1) / 2 + bend, y0 * 0.45)
    return limb([(x0, y0), mid, (x1, -0.3), (x1 + 0.15, 1.2)], w0, w1)


def ibex():
    """Alpine ibex (Capra ibex), a male in summer coat seen side-on, head toward the left (the light)."""
    global R
    R = random.Random(9201)
    body = S([(-6.6, -7.6), (-5.6, -9.6), (-3.2, -10.2), (0.6, -9.7), (4.4, -9.9), (7.0, -9.4), (8.2, -7.6), (7.6, -5.4),
              (5.4, -4.8), (1.0, -4.6), (-3.2, -4.8), (-5.8, -5.6)], 0.12)
    neck_head = S([(-5.0, -9.4), (-6.4, -10.8), (-7.6, -12.4), (-8.6, -13.3), (-10.2, -12.4), (-11.4, -10.6), (-11.0, -9.8),
                   (-9.6, -10.0), (-8.4, -9.4), (-7.4, -7.6), (-5.8, -6.6)], 0.08)
    beard = S([(-10.6, -10.2), (-10.2, -9.0), (-9.6, -8.6), (-9.8, -9.8)], 0.04)
    near_legs = leg(-4.6, -5.6, -5.2, 1.5, 0.75, -0.3) + " " + leg(5.6, -6.0, 6.4, 1.8, 0.8, 0.6)
    far_legs = leg(-3.0, -5.4, -2.8, 1.3, 0.7, 0.3) + " " + leg(4.0, -5.8, 3.6, 1.6, 0.75, -0.5)
    # the horns: two thick ridged scimitars sweeping up and back over the shoulders
    horn = limb([(-8.4, -13.0), (-7.8, -15.4), (-6.2, -17.4), (-4.0, -18.4), (-1.8, -18.4), (-0.4, -17.6)], 1.25, 0.45)
    horn2 = limb([(-7.9, -12.7), (-7.0, -15.0), (-5.3, -16.8), (-3.0, -17.6), (-1.0, -17.4)], 1.0, 0.35)
    ridges = lines(*[(-8.6 + 0.9 * k - (0.3 if k > 2 else 0), -14.6 - 0.9 * k + (0.6 if k > 3 else 0),
                      -7.6 + 0.9 * k, -14.9 - 0.8 * k + (0.6 if k > 3 else 0)) for k in range(6)])
    paths = [
        ("trunk shade", far_legs),
        ("trunk base", body + " " + neck_head + " " + near_legs),
        ("trunk shade", S([(-5.0, -5.0), (0.0, -4.6), (5.4, -4.8), (7.6, -5.6), (7.8, -6.6), (3.0, -6.0), (-2.6, -6.2), (-5.8, -6.6)], 0.08)),
        ("trunk lit", S([(-5.2, -9.2), (-3.0, -10.0), (1.0, -9.6), (4.6, -9.8), (4.2, -9.0), (0.6, -8.8), (-3.2, -9.2)], 0.05)),
        ("bark base", S([(6.4, -9.0), (7.8, -8.6), (8.3, -7.2), (7.6, -6.6), (6.8, -7.6)], 0.05) + " " + beard),
        ("branch base", horn2 + " " + horn),
        ("branch lit", limb([(-8.3, -13.4), (-7.6, -15.6), (-6.1, -17.4), (-4.2, -18.1)], 0.5, 0.25)),
        ("branch line", ridges, 0.35),
        ("opening base", S([(-9.0, -12.2), (-8.6, -12.4), (-8.5, -12.0), (-8.9, -11.9)], 0.02)),
    ]
    add("animal/ibex-a", "animal.ibex", 1.85, "Alpine ibex (Capra ibex), a male in summer coat: the ibex of the Aiguilles Rouges around Lac Blanc",
        paths, species="ibex")

    R = random.Random(9202)
    # b: a female (nanny) grazing, head down, short horns
    body = S([(-5.4, -6.8), (-4.4, -8.4), (-1.6, -8.9), (2.0, -8.5), (5.0, -8.7), (6.6, -7.8), (7.0, -6.2), (6.2, -4.6),
              (3.6, -4.2), (-0.4, -4.1), (-3.6, -4.4), (-5.2, -5.2)], 0.1)
    neck_head = S([(-4.6, -7.9), (-6.0, -7.4), (-7.2, -5.8), (-8.0, -3.8), (-8.6, -2.6), (-7.6, -2.0), (-6.6, -3.0),
                   (-5.4, -4.6), (-4.4, -5.0)], 0.05)
    near_legs = leg(-3.8, -5.0, -4.6, 1.3, 0.65, -0.2) + " " + leg(4.6, -5.4, 5.2, 1.5, 0.7, 0.5)
    far_legs = leg(-2.4, -4.8, -2.0, 1.1, 0.6, 0.3) + " " + leg(3.2, -5.2, 3.0, 1.3, 0.65, -0.4)
    horns = limb([(-6.8, -5.0), (-6.0, -6.6), (-4.9, -7.2)], 0.7, 0.3)
    paths = [
        ("trunk shade", far_legs),
        ("trunk base", body + " " + neck_head + " " + near_legs),
        ("trunk shade", S([(-4.0, -4.6), (0.0, -4.2), (4.8, -4.4), (6.6, -5.0), (6.8, -5.8), (2.6, -5.4), (-2.2, -5.6), (-4.6, -6.0)], 0.06)),
        ("trunk lit", S([(-4.2, -8.0), (-1.6, -8.7), (2.0, -8.3), (4.6, -8.4), (4.2, -7.8), (1.6, -7.6), (-1.8, -7.9)], 0.05)),
        ("bark base", S([(5.4, -8.2), (6.6, -7.8), (7.0, -6.4), (6.4, -6.0), (5.8, -7.0)], 0.04)),
        ("branch base", horns),
    ]
    add("animal/ibex-b", "animal.ibex", 0.95, "Alpine ibex (Capra ibex), a female grazing with her head down (Lac Blanc)",
        paths, species="ibex")


def cows():
    """Kazbegi cattle: the small hardy mountain cows that graze the meadows around Stepantsminda and Gergeti."""
    global R
    R = random.Random(9301)
    # a: a brown cow grazing, head down to the left
    body = S([(-7.6, -10.6), (-6.4, -12.8), (-3.0, -13.0), (1.0, -12.6), (4.6, -12.8), (7.4, -13.4), (9.2, -12.2), (9.6, -9.6),
              (9.0, -6.6), (6.4, -5.4), (1.0, -5.0), (-4.0, -5.4), (-6.8, -6.4), (-7.9, -8.4)], 0.14)
    neck_head = S([(-6.4, -12.8), (-8.6, -11.0), (-10.2, -8.8), (-11.4, -6.2), (-11.9, -3.4), (-12.0, -1.2), (-11.0, -0.5),
                   (-9.9, -0.9), (-9.6, -2.8), (-9.0, -4.6), (-8.2, -5.9), (-7.0, -6.8)], 0.06)
    ears = S([(-10.4, -8.4), (-8.8, -9.6), (-8.4, -8.8), (-9.8, -7.8)], 0.03)
    tail = limb([(9.2, -12.0), (10.0, -9.4), (10.2, -6.4), (10.0, -4.4)], 0.6, 0.4) + " " + S([(9.4, -4.8), (10.6, -4.6), (10.4, -2.8), (9.6, -3.0)], 0.04)
    near_legs = leg(-5.0, -6.4, -5.6, 2.0, 1.0, -0.3) + " " + leg(6.6, -6.8, 7.2, 2.2, 1.0, 0.6)
    far_legs = leg(-3.2, -6.2, -2.8, 1.8, 0.9, 0.3) + " " + leg(4.8, -6.6, 4.4, 2.0, 0.95, -0.5)
    paths = [
        ("wood shade", far_legs),
        ("wood base", body + " " + neck_head + " " + ears + " " + near_legs + " " + tail),
        ("wood shade", S([(-6.0, -6.2), (0.0, -5.6), (6.6, -6.0), (8.8, -7.2), (8.8, -8.4), (3.0, -7.4), (-3.4, -7.6), (-6.8, -8.2)], 0.08)),
        ("wood lit", S([(-6.0, -12.2), (-2.0, -12.6), (2.6, -12.2), (6.4, -12.6), (6.0, -11.6), (2.0, -11.2), (-2.6, -11.6)], 0.05)),
        ("wall base", S([(-12.0, -2.2), (-11.8, -0.8), (-10.6, -0.7), (-10.8, -2.2)], 0.03)),
        ("pole base", limb([(-10.6, -8.6), (-10.4, -10.2), (-9.4, -10.8)], 0.6, 0.25)),
    ]
    add("animal/cow-kazbegi-a", "animal.cow", 1.3, "Georgian mountain cow grazing (Kazbegi: brown cattle on the meadows of Gergeti and Stepantsminda)",
        paths, species="cow")

    R = random.Random(9302)
    # b: a darker cow standing, head up, a white blaze
    body = S([(-7.0, -10.8), (-5.6, -12.9), (-1.6, -13.0), (2.6, -12.6), (6.6, -13.2), (8.8, -12.0), (9.2, -9.4),
              (8.6, -6.6), (5.8, -5.6), (0.6, -5.2), (-4.4, -5.6), (-6.8, -6.8), (-7.6, -8.8)], 0.14)
    neck_head = S([(-6.2, -12.6), (-7.8, -13.8), (-9.2, -15.0), (-11.0, -15.4), (-12.4, -14.6), (-13.4, -12.2), (-13.6, -10.4),
                   (-12.4, -9.6), (-11.0, -10.4), (-9.6, -9.6), (-8.4, -8.0), (-7.0, -7.2)], 0.08)
    ears = S([(-9.4, -14.8), (-7.8, -15.6), (-7.6, -14.8), (-9.0, -14.2)], 0.03)
    tail = limb([(8.8, -11.8), (9.6, -9.2), (9.8, -6.4), (9.6, -4.4)], 0.6, 0.4) + " " + S([(9.0, -4.8), (10.2, -4.6), (10.0, -2.8), (9.2, -3.0)], 0.04)
    near_legs = leg(-4.6, -6.6, -5.0, 2.0, 1.0, -0.2) + " " + leg(6.4, -6.8, 6.6, 2.2, 1.0, 0.5)
    far_legs = leg(-2.8, -6.4, -2.2, 1.8, 0.9, 0.3) + " " + leg(4.4, -6.6, 4.0, 2.0, 0.95, -0.4)
    paths = [
        ("branch shade", far_legs),
        ("branch base", body + " " + neck_head + " " + ears + " " + near_legs + " " + tail),
        ("branch shade", S([(-5.8, -6.4), (0.0, -5.8), (6.4, -6.0), (8.6, -7.2), (8.6, -8.4), (3.0, -7.6), (-3.4, -7.8), (-6.4, -8.4)], 0.08)),
        ("branch lit", S([(-5.0, -12.4), (-1.0, -12.7), (3.0, -12.3), (6.6, -12.7), (6.2, -11.8), (2.4, -11.4), (-2.0, -11.8)], 0.05)),
        ("wall base", S([(-11.6, -14.8), (-12.6, -13.0), (-13.2, -10.8), (-12.4, -10.2), (-11.8, -12.4), (-11.0, -14.4)], 0.03) + " "
         + S([(-1.0, -8.0), (1.8, -8.6), (3.2, -7.2), (1.0, -6.2), (-0.8, -6.6)], 0.06)),
        ("pole base", limb([(-10.0, -15.2), (-9.4, -16.8), (-8.2, -17.4)], 0.6, 0.25) + " " + limb([(-11.4, -15.4), (-12.4, -16.8), (-13.4, -17.0)], 0.55, 0.22)),
    ]
    add("animal/cow-kazbegi-b", "animal.cow", 1.6, "Georgian mountain cow standing, dark coat with a white blaze (Kazbegi meadows)",
        paths, species="cow")


def haystack():
    """A Georgian mountain haystack: hay built up round a tall stake into a tapering cone (Kazbegi, Khevi)."""
    global R
    R = random.Random(9401)
    cone = S([(-5.6, 1.4), (-6.2, -3.0), (-5.6, -9.0), (-4.6, -15.6), (-3.0, -22.0), (-1.4, -26.4), (0.2, -27.8), (1.6, -26.0),
              (3.2, -21.4), (4.8, -15.0), (5.8, -8.6), (6.4, -2.6), (5.8, 1.4)], 0.2)
    paths = [
        ("pole base", limb([(0.1, -26), (0.3, -33.6)], 0.9, 0.6)),
        ("thatch base", cone),
        ("thatch shade", S([(1.2, -26.4), (3.4, -21.2), (5.0, -14.6), (6.2, -8.4), (6.8, -2.6), (6.2, 1.6), (2.0, 1.6), (2.4, -8.0), (2.0, -18.0)], 0.12)),
        ("thatch lit", S([(-1.2, -26.2), (-2.8, -21.6), (-4.2, -15.0), (-5.0, -9.2), (-3.6, -9.4), (-2.6, -15.4), (-1.4, -21.4)], 0.1)),
        ("thatch line", lines((-5.2, -6.0, 5.6, -6.6), (-4.0, -13.0, 4.2, -13.6), (-2.6, -19.6, 2.8, -20.0)), 0.4),
    ]
    add("structure/haystack-kazbegi-a", "structure.haystack", 3.4, "Haystack built round a stake (Kazbegi and the Khevi valley, Georgia)", paths, species="haystack")
    R = random.Random(9402)
    cone = S([(-4.6, 1.4), (-5.0, -3.6), (-4.4, -9.6), (-3.2, -15.4), (-1.6, -19.6), (0.0, -20.8), (1.6, -19.2), (3.4, -14.8),
              (4.6, -9.0), (5.2, -3.0), (4.6, 1.4)], 0.2)
    paths = [
        ("pole base", limb([(0.0, -19.6), (-0.3, -25.6)], 0.8, 0.55)),
        ("thatch base", cone),
        ("thatch shade", S([(1.0, -19.8), (3.2, -14.6), (4.6, -8.6), (5.4, -3.0), (4.8, 1.6), (1.6, 1.6), (2.0, -8.4), (1.6, -15.0)], 0.1)),
        ("thatch lit", S([(-1.0, -19.6), (-2.6, -15.2), (-3.8, -9.6), (-2.6, -9.8), (-1.6, -15.2)], 0.08)),
        ("thatch line", lines((-4.2, -5.0, 4.6, -5.4), (-3.0, -11.6, 3.4, -12.0)), 0.4),
    ]
    add("structure/haystack-kazbegi-b", "structure.haystack", 2.6, "A smaller haystack round its stake (Kazbegi, Georgia)", paths, species="haystack")


def main():
    edinburgh()
    ibex()
    cows()
    haystack()
    mine = [n for n in lib.A if n.startswith(("house/edinburgh", "animal/", "structure/haystack-kazbegi"))]
    for name in mine:
        path = os.path.join(ROOT, name + ".svg")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(lib.svg(lib.A[name]))
        print("wrote", name)


if __name__ == "__main__":
    main()
