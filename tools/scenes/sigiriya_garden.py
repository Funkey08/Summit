"""Sigiriya from the western entrance, rebuilt from photographs of the water gardens.

Usage: python3 sigiriya_garden.py <sigiriya.json>

References (Wikimedia Commons): "Water Garden, Sigiriya, Sri Lanka - panoramio (2)" (the axial path between brick
pavilion bases, sunken pools in the lawns, the rock at the end of the axis) and "Sigiriya WaterGardens" (a pool's
brick walls). What they show, and what this builds:

- The rock is a sheer-sided block with a flat, slightly domed top and a forested apron at its foot; the 30 m DEM
  smears it into a dome, so `mountain.profile` redraws the outline. Grey-brown granite with ochre streaks down the
  west face and the pale orange band of the Mirror Wall gallery at the foot of the cliff (`mountain.bands`).
- The gardens are seen from eye level (1.7 m): one flat plain in true perspective, so the lawns, the laterite path,
  the sunken pools and the trees share one scale. y = horizon + 1.7 * fy / D and x = vx + X * fx / D for a point
  X metres right of the axis and D metres ahead (fx, fy from the projection: 28.571 and 49.268 px per degree).
- Sunken pools show their far brick wall and a strip of water below the near rim; brick pavilion bases flank the
  path at the entrance, with two brick steps and flagstones on the path between them.
"""
import json, math, sys

path = sys.argv[1]
s = open(path).read()
d = json.loads(s)
indent = 1 if s.startswith('{\n "') else 2

HZ, VX, EYE = 690.0, 807.0, 1.7
FX, FY = 28.571 * 180 / math.pi, 49.268 * 180 / math.pi   # px per radian
Y0, Y1 = 692.0, 940.0                                    # the garden plain, far edge to below the frame


def sy(D, h=0.0):
    """Screen y of a point h metres above the ground D metres ahead."""
    return HZ + (EYE - h) * FY / D


def sx(X, D):
    return VX + X * FX / D


def P(X, D, h=0.0):
    return [round(sx(X, D), 1), round(sy(D, h), 1)]


def t_of(D):
    return round((sy(D) - Y0) / (Y1 - Y0), 4)


def quad(X0, X1, D0, D1, h=0.0):
    """A flat rectangle on the ground (or h above it): X0..X1 across, D0 (near)..D1 (far) ahead."""
    return [P(X0, D0, h), P(X0, D1, h), P(X1, D1, h), P(X1, D0, h)]


shapes = []


def add(points, ink, mix=None, shift=0.0):
    sh = {"ink": ink, "points": points}
    if mix:
        sh["mix"] = mix
    if shift:
        sh["shift"] = shift
    shapes.append(sh)


BRICK = ("mat.roofBrown", ["mat.roofRust", 0.35])        # weathered brick
BRICK_DARK = ("mat.roofBrown", ["mat.roofDark", 0.25])
COPING = ("mat.wall3", ["mat.roofRust", 0.25])
LATERITE = ("mat.roofRust", ["mat.desert", 0.45])
WATER = ("water", None)

# --- the path: 5 m of laterite on the axis, to the far end of the gardens --------------------------------------
add([P(-2.5, 24), P(-2.5, 900), P(2.5, 900), P(2.5, 24)], LATERITE[0], LATERITE[1])
# its soft verges: a slightly darker edge strip each side
for side in (-1, 1):
    a, b = side * 2.5, side * 2.85
    add([P(min(a, b), 24), P(min(a, b), 600), P(max(a, b), 600), P(max(a, b), 24)], LATERITE[0], ["ground", 0.45])


# --- sunken pools in the lawns, either side of the path -------------------------------------------------------
def pool(Xa, Xb, Dn, Df, depth=1.1, rim=0.45):
    """A brick-lined basin from Xa to Xb (metres across), Dn (near rim) to Df (far rim)."""
    # the far inner wall, seen across the basin: from the far rim down to the water
    add([P(Xa, Df), P(Xb, Df), P(Xb, Df, -depth), P(Xa, Df, -depth)], BRICK[0], BRICK[1])
    # the side walls' inner faces: the outer one faces the path and shows as a receding brick strip
    outer, inner = (Xa, Xb) if abs(Xa) > abs(Xb) else (Xb, Xa)
    add([P(outer, Dn), P(outer, Df), P(outer, Df, -depth), P(outer, Dn, -depth)], BRICK_DARK[0], BRICK_DARK[1])
    # the water, from the foot of the far wall to the near rim
    lo, hi = min(Xa, Xb), max(Xa, Xb)
    add([P(lo, Dn), P(lo, Df, -depth), P(hi, Df, -depth), P(hi, Dn)], WATER[0], ["sky1", 0.18])
    # the copings: a pale lip along the near and far rims and the inner side
    add(quad(lo - rim, hi + rim, Dn - rim * 2, Dn), COPING[0], COPING[1])
    add(quad(lo - rim, hi + rim, Df, Df + rim * 2), COPING[0], COPING[1], -0.04)
    add(quad(inner - rim if inner < outer else inner, inner if inner < outer else inner + rim, Dn, Df), COPING[0], COPING[1])


for side in (-1, 1):
    # the long pools of the second garden, then the first garden's ponds farther on
    pool(side * 7.0, side * 30.0, 46, 112)
    pool(side * 7.0, side * 24.0, 150, 205, depth=1.0, rim=0.6)
    pool(side * 30.0, side * 46.0, 150, 205, depth=1.0, rim=0.6)
    # low brick terrace edges across the lawns beyond (the fountain garden, the boulder-garden terraces)
    for (Dn, Df, Xo) in [(118, 123, 34.0), (260, 270, 60.0), (380, 395, 90.0)]:
        lo, hi = sorted((side * 3.4, side * Xo))
        add(quad(lo, hi, Dn, Df, 0.0), BRICK_DARK[0], BRICK_DARK[1], 0.05)
        add([P(lo, Dn), P(lo, Dn, 0.5), P(hi, Dn, 0.5), P(hi, Dn)], BRICK[0], BRICK[1])

# --- the entrance: two brick steps and flagstones on the path, brick pavilion bases each side --------------------
add(quad(-2.9, 2.9, 23.0, 24.2), "mat.roofRust", ["mat.wall3", 0.2])
add([P(-2.9, 24.2), P(-2.9, 24.2, 0.18), P(2.9, 24.2, 0.18), P(2.9, 24.2)], "mat.roofRust", ["mat.roofDark", 0.15])
add(quad(-2.6, 2.6, 24.2, 25.4, 0.18), "mat.roofRust", ["mat.wall3", 0.3])
add([P(-2.6, 25.4, 0.18), P(-2.6, 25.4, 0.36), P(2.6, 25.4, 0.36), P(2.6, 25.4, 0.18)], "mat.roofRust", ["mat.roofDark", 0.2])
# flagstones: a pale field with a few joints left as darker gaps
add(quad(-2.2, 2.2, 25.6, 33.0, 0.0), "mat.wall2", ["mat.granite", 0.4])
for (a, b, c, e) in [(-2.2, -0.4, 27.0, 27.25), (0.2, 2.2, 28.6, 28.85), (-2.2, 0.9, 30.4, 30.65), (-0.8, 2.2, 31.8, 32.05)]:
    add(quad(a, b, c, e), LATERITE[0], LATERITE[1], -0.05)
for side in (-1, 1):
    # a 1.2 m brick base from the path's edge out past the frame, 23-31 m ahead: its top, its face toward the
    # path, and the front face (cut by the frame's bottom edge)
    near, far, h = 23.0, 31.0, 0.8
    Xi, Xo = side * 3.1, side * 40.0
    lo, hi = sorted((Xi, Xo))
    add([P(lo, near, h), P(lo, far, h), P(hi, far, h), P(hi, near, h)], BRICK_DARK[0], BRICK_DARK[1], 0.04)
    add([P(Xi, near), P(Xi, far), P(Xi, far, h), P(Xi, near, h)], BRICK_DARK[0], BRICK_DARK[1], -0.04)
    add([P(lo, near), P(lo, near, h), P(hi, near, h), P(hi, near)], BRICK[0], BRICK[1], -0.06)
    # brick courses: darker bands on the faces, a little uneven
    for k in (0.16, 0.38, 0.6):
        add([P(Xi, near, k), P(Xi, far, k + 0.03), P(Xi, far, k + 0.09), P(Xi, near, k + 0.06)], BRICK_DARK[0], BRICK_DARK[1], -0.14)
        add([P(lo, near, k), P(lo, near, k + 0.06), P(hi, near, k + 0.07), P(hi, near, k)], BRICK_DARK[0], BRICK_DARK[1], -0.06)
    # the worn top: a few lighter brick patches and grass in the gaps
    for (a, b, c, e2, ink) in [(4.5, 7.5, 24.5, 26.0, "brick"), (9.0, 13.0, 27.0, 29.5, "grass"), (5.0, 6.5, 28.5, 30.5, "brick"),
                               (15.0, 21.0, 24.0, 25.5, "grass"), (24.0, 30.0, 27.5, 30.0, "brick")]:
        lo2, hi2 = sorted((side * a, side * b))
        if ink == "brick":
            add(quad(lo2, hi2, c, e2, h), BRICK[0], BRICK[1], 0.05)
        else:
            add(quad(lo2, hi2, c, e2, h), "mat.grass", ["ground1", 0.3], -0.05)

garden = {"type": "plain", "name": "gardens", "stage": "mid", "y0": Y0, "y1": Y1, "power": 1.0, "wobble": 0, "depth": 30,
          "scale": [round((Y0 - HZ) / EYE, 3), round((Y1 - HZ) / EYE, 3)], "ink": "mat.grass", "mix": ["ground1", 0.25],
          "edge": [[-20, Y0], [1620, Y0]]}
plan = {"type": "plan", "on": "gardens", "shapes": shapes}


def clump(X, D, species, n=1, spread=0.0, tSpread=0.0, sink=(0, 2)):
    return {"type": "clump", "on": "gardens", "x": round(sx(X, D)), "t": t_of(D), "n": n, "spread": spread,
            "tSpread": tSpread, "species": species, "sink": list(sink)}


trees = [
    # the far tree line around the gardens and the boulder gardens, under the rock (small at 300-600 m)
    clump(-120, 420, "forest", 9, 140, 0.004), clump(120, 420, "forest", 9, 140, 0.004),
    clump(-40, 520, "forest", 5, 60, 0.002), clump(45, 520, "forest", 5, 60, 0.002),
    # mid-ground trees framing the axis: mangoes, ironwoods, palms, frangipani by the pools
    clump(-62, 140, "shade", 3, 90, 0.01), clump(66, 150, "shade", 3, 80, 0.01),
    clump(-44, 95, "palms", 2, 50, 0.01), clump(52, 100, "palms", 2, 40, 0.01),
    clump(-36, 130, "frangipani", 1), clump(40, 128, "frangipani", 1),
    clump(-95, 75, "shade", 1), clump(100, 80, "mango", 1),
]
fg_right = {"type": "foreground", "side": "right", "rise": 18, "reach": 0.2, "ink": "mat.grass", "mix": ["ground2", 0.3],
            "points": [[0, 20], [160, 12], [300, 0]], "items": [{"species": "banyan", "h": 470, "x": 60}]}
fg_left = {"type": "foreground", "name": "fgL", "side": "left", "rise": 16, "reach": 0.16, "ink": "mat.grass", "mix": ["ground2", 0.3],
           "points": [[0, 18], [140, 10], [250, 0]], "items": [{"species": "mango", "h": 400, "x": 40}]}
band = next(e for e in d["elements"] if e.get("name") == "boulderwood")
band.update({"y": 688, "depth": 6, "amp": 10, "jitter": 8, "sink": 26, "scale": [2.2, 3.2], "haze": 0.16, "crownHaze": 0.14})
d["elements"] = [band, garden, plan] + trees + [fg_right, fg_left]

# --- the rock ---------------------------------------------------------------------------------------------------
mo = d["mountain"]
mo["profile"] = [[330, 606], [400, 598], [460, 582], [510, 560], [548, 532], [576, 504], [594, 486], [604, 470],
                 [608, 400], [611, 330], [615, 306], [624, 294], [650, 287], [700, 280], [750, 274], [800, 270],
                 [850, 271], [900, 275], [940, 281], [970, 290], [992, 306], [1006, 340], [1018, 400], [1030, 452],
                 [1040, 492], [1056, 522], [1090, 548], [1150, 572], [1210, 592], [1270, 612]]
mo["material"] = "rock"
mo["materialHaze"] = 0.1
streaks = []
# ochre and dark stains down the west face: irregular, wider where they leave the top, a few long and most short
for (x, w, top, bottom, mat) in [(642, 16, 296, 430, "soil"), (676, 7, 290, 360, "soil"), (731, 22, 280, 470, "soil"),
                                 (770, 6, 276, 330, "cinder"), (842, 14, 272, 420, "soil"), (884, 9, 276, 520, "soil"),
                                 (930, 18, 282, 400, "soil"), (958, 6, 288, 350, "cinder")]:
    streaks.append({"points": [[x - w / 2, top - 4], [x + w / 2, top - 4], [x + w * 0.3, (top + bottom) / 2],
                               [x + w * 0.12, bottom], [x - w * 0.15, bottom - 10], [x - w * 0.4, (top + bottom) / 2 + 6]],
                    "material": mat, "haze": 0.18})
# the pale orange band of the Mirror Wall gallery along the foot of the west face, just above the trees at its foot
top_line = [[618, 482], [700, 478], [780, 476], [860, 474], [940, 475], [1012, 478]]
streaks.append({"points": top_line + [[1014, 489], [940, 486], [860, 485], [780, 487], [700, 489], [618, 493]],
                "material": "desert", "haze": 0.14})
streaks.append({"points": [[618, 493], [700, 489], [780, 487], [860, 485], [940, 486], [1014, 489],
                           [1014, 493], [940, 490], [860, 489], [780, 491], [700, 493], [618, 497]],
                "material": "roofRust", "haze": 0.14})
mo["bands"] = streaks
# the forest at the rock's foot: up the apron and the lowest part of the cliffs, to just under the gallery
mo["forest"] = {"from": 0.355, "to": 1.0, "leaf": "leafDark", "crown": 15, "grow": 0.12, "wander": 10, "haze": 0.12}
mo["faces"] = [{"x": 800, "side": "auto", "strength": 0.38}]
d["note"] = ("Sigiriya (Lion Rock) from the western entrance, after photographs of the water gardens: the sheer-sided "
             "granite block with its flat top, ochre streaks down the west face and the pale band of the Mirror Wall "
             "gallery at the foot of the cliff, over a forested apron; in front, seen from eye level, the laterite path "
             "on the garden axis between brick pavilion bases, then lawns with sunken brick-lined pools, mangoes, "
             "palms and frangipani framing the axis, and the tree line of the boulder gardens under the rock.")
open(path, "w").write(json.dumps(d, indent=indent, ensure_ascii=False) + ("\n" if s.endswith("\n") else ""))
print("ok", len(shapes), "plan shapes")
