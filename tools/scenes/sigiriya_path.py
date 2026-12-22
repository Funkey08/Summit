"""Rebuild Sigiriya's water-garden path and pools in one perspective.

The path is a straight walkway whose edges run to a vanishing point at the foot of the rock, with a flat
far end where it meets the far lawn. The long pools beside it run along the same axis: their inner and
outer sides run to the same vanishing point, their ends are level. Brick rims follow the pools.
"""
import json, sys

path = sys.argv[1]
d = json.load(open(path))
VX, VY = 807.0, 686.0          # vanishing point: the foot of the rock, at eye level
FAR = 750.0                    # the pools' far ends
TOP = 730.0                    # the path's far end, on the far lawn's line
BOTTOM = 990.0


def x_at(x_far, y):
    """x on the line from the vanishing point through (x_far, FAR)."""
    return VX + (x_far - VX) * (y - VY) / (FAR - VY)


def r(v):
    return round(v, 1)


# the path: 70 wide at the pools' far ends
pl, pr = 782.0, 832.0
left = [[r(x_at(pl, BOTTOM)), BOTTOM]]
right = [[r(x_at(pr, BOTTOM)), BOTTOM]]
top = [[r(x_at(pl, TOP)), TOP], [r(x_at(pr, TOP)), TOP]]
path_pts = [[-20, BOTTOM]] + left + top + right + [[1620, BOTTOM]]


def pool(inner, outer, rim=0.0):
    """A pool (or its rim, grown by `rim`) between two lines through the vanishing point, left of the axis
    when inner > outer."""
    lefthand = inner > outer
    yf = FAR - rim
    a, b = (outer - rim, inner + rim) if lefthand else (inner - rim, outer + rim)
    # its two sides, from below the frame up to the far end
    def side(xf):
        return [[r(x_at(xf, y)), y] for y in (960, 900, 840, 790)]
    sa, sb = side(a), side(b)
    if lefthand:
        # the outer side leaves the frame on the left
        y_edge = VY + (-20 - VX) * (FAR - VY) / (a - VX)
        start = [[-20, 960], [-20, r(min(960, y_edge))]]
        sa = [p for p in sa if p[0] > -20]
        line = start + sa + [[r(x_at(a, yf)), yf], [r(x_at(b, yf)), yf]] + list(reversed(sb)) + [[1620, 960]]
    else:
        y_edge = VY + (1620 - VX) * (FAR - VY) / (b - VX)
        sb = [p for p in sb if p[0] < 1620]
        line = [[-20, 960]] + sa + [[r(x_at(a, yf)), yf], [r(x_at(b, yf)), yf]] + list(reversed(sb)) + [[1620, r(min(960, y_edge))], [1620, 960]]
    return line


def box(a, b, top):
    """A pool (or its brick rim) as a sharp bank: near-vertical sides (bank lines are sorted by x, so a side
    can't lean inward) and crisp corners."""
    return [[-20, 960], [a - 0.1, 960], [a, top], [b, top], [b + 0.1, 960], [1620, 960]]


for e in d["elements"]:
    n = e.get("name")
    if n in ("path", "poolL", "brickL", "poolR", "brickR"):
        e["sharp"] = True
    if n == "path":
        e["points"] = path_pts
    elif n == "poolL":
        e["points"] = box(336, 742, FAR)
    elif n == "brickL":
        e["points"] = box(333, 745, FAR - 3)
    elif n == "poolR":
        e["points"] = box(872, 1290, FAR)
    elif n == "brickR":
        e["points"] = box(869, 1293, FAR - 3)

json.dump(d, open(path, "w"), indent=1, ensure_ascii=False)
print("ok")
