"""Drawing helpers for the third batch of scenery assets (_exemplars_v3.py).

Same approach as _exemplars_v2.py: shapes are composed from hand-placed parts
(lobes, tiers, fronds, limbs, wall and roof outlines) and every part is
jittered with a seeded random generator, so no two edges repeat and nothing is
a perfect circle or rectangle. Output paths use absolute M/L/C/Z only.
"""
import math
import random

f1 = lambda v: f"{v:.1f}".replace("-0.0", "0.0")

A = {}  # name -> asset dict


# ---------------------------------------------------------------- primitives
def smooth_closed(pts):
    n = len(pts)
    d = f"M {f1(pts[0][0])},{f1(pts[0][1])}"
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C {f1(c1[0])},{f1(c1[1])} {f1(c2[0])},{f1(c2[1])} {f1(p2[0])},{f1(p2[1])}"
    return d + " Z"


def smooth_open(pts):
    """Catmull-Rom through the points, ends clamped; returns path data without M/Z handling of closing."""
    n = len(pts)
    d = f"M {f1(pts[0][0])},{f1(pts[0][1])}"
    for i in range(n - 1):
        p0, p1, p2 = pts[max(0, i - 1)], pts[i], pts[i + 1]
        p3 = pts[min(n - 1, i + 2)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C {f1(c1[0])},{f1(c1[1])} {f1(c2[0])},{f1(c2[1])} {f1(p2[0])},{f1(p2[1])}"
    return d


def poly(pts):
    return "M " + " L ".join(f"{f1(x)},{f1(y)}" for x, y in pts) + " Z"


def jit(pts, rnd, a=0.4):
    return [(x + rnd.uniform(-a, a), y + rnd.uniform(-a, a)) for x, y in pts]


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


def curve_pts(p0, p1, p2, n=10):
    """Points along a quadratic bezier."""
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    return out


def smooth_limb(p0, p1, p2, w0, w1, n=10):
    return limb(curve_pts(p0, p1, p2, n), w0, w1)


def blade(p0, p1, p2, w, rnd=None, teeth=0, tooth=0.0, n=14, side_bias=0.0, both=False):
    """A leaf or grass blade along a quadratic curve: widest a third of the way,
    pointed at the tip. teeth > 0 cuts notches into the lower edge (palm and
    fern fronds)."""
    pts = curve_pts(p0, p1, p2, n)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        t = i / n
        a = pts[max(0, i - 1)]
        b = pts[min(n, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        prof = math.sin(math.pi * min(1, t * 1.25 if t < 0.4 else 0.5 + (t - 0.4) / 1.2)) if t < 1 else 0
        prof = (t ** 0.45) * (1 - t) ** 0.9 * 2.2
        wl = w * prof * (1 + side_bias)
        wr = w * prof * (1 - side_bias)
        nx, ny = -dy / L, dx / L
        if teeth and 0.12 < t < 0.92 and (int(t * teeth * 2) % 2 == 1):
            wr *= (1 - tooth)
            if both:
                wl *= (1 - tooth)
        left.append((x + nx * wl, y + ny * wl))
        right.append((x - nx * wr, y - ny * wr))
    out = left + right[::-1][1:]
    return "M " + " L ".join(f"{f1(x)},{f1(y)}" for x, y in out) + " Z"


def crown(lobes, seed, mat="foliage", lit_top=0.5, shade_at=0.55, wob=0.13, lit_scale=1.0):
    """lobes: (cx, cy, rx, ry). Base, shade and lit paths plus the extent (as in v2)."""
    rnd = random.Random(seed)
    base, allpts = [], []
    for cx, cy, rx, ry in lobes:
        d, pts = blob(cx, cy, rx, ry, rnd, wob)
        base.append(d)
        allpts += pts
    xs = [p[0] for p in allpts]
    ys = [p[1] for p in allpts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    line_y = y0 + (y1 - y0) * shade_at
    wave = []
    steps = 14
    for i in range(steps + 1):
        x = x0 - 6 + (x1 - x0 + 12) * i / steps
        wave.append((x, line_y + rnd.uniform(-1, 1) * (y1 - y0) * 0.07 + (x - (x0 + x1) / 2) / max(1, (x1 - x0)) * (y1 - y0) * -0.12))
    shade = "M " + " L ".join(f"{f1(x)},{f1(y)}" for x, y in wave) + f" L {f1(x1 + 6)},{f1(y1 + 8)} L {f1(x0 - 6)},{f1(y1 + 8)} Z"
    lit = []
    for cx, cy, rx, ry in lobes:
        if cy < y0 + (y1 - y0) * lit_top:
            d, _ = blob(cx - rx * 0.42, cy - ry * 0.48, rx * 0.62 * lit_scale, ry * 0.55 * lit_scale, rnd, wob)
            lit.append(d)
    return [(f"{mat} base", " ".join(base)), (f"{mat} shade", shade), (f"{mat} lit", " ".join(lit))], (x0, x1, y0, y1)


def side_shade(x_axis, y0, y1, rnd, mat="foliage", lean=0.0, wig=2.0, far=200):
    """A shade region: everything right of a wavy near-vertical line (light from the upper left)."""
    pts = []
    steps = 10
    for i in range(steps + 1):
        y = y0 + (y1 - y0) * i / steps
        pts.append((x_axis + lean * (y - y1) + rnd.uniform(-wig, wig), y))
    return (f"{mat} shade", "M " + " L ".join(f"{f1(x)},{f1(y)}" for x, y in pts)
            + f" L {f1(x_axis + far)},{f1(y1)} L {f1(x_axis + far)},{f1(y0)} Z")


# ---------------------------------------------------------------- conifers
def skirt(cx, top, bot, wl, wr, droop_l, droop_r, rnd, scallops=3):
    """One whorl of a conifer: concave upper edges down to drooping tips, a scalloped underside."""
    lt = (cx - wl, bot + droop_l)
    rt = (cx + wr, bot + droop_r)
    d = f"M {f1(cx + rnd.uniform(-0.3, 0.3))},{f1(top)}"
    # left upper edge, slightly concave
    d += f" C {f1(cx - wl * 0.25)},{f1(top + (bot - top) * 0.45)} {f1(cx - wl * 0.7)},{f1(bot - (bot - top) * 0.1)} {f1(lt[0])},{f1(lt[1])}"
    # underside scallops from left tip to right tip
    xs = [lt[0] + (rt[0] - lt[0]) * k / scallops for k in range(scallops + 1)]
    for k in range(scallops):
        xa, xb = xs[k], xs[k + 1]
        ya = lt[1] + (rt[1] - lt[1]) * k / scallops
        yb = lt[1] + (rt[1] - lt[1]) * (k + 1) / scallops
        up = (bot - top) * rnd.uniform(0.12, 0.22)
        d += f" C {f1(xa + (xb - xa) * 0.3)},{f1(ya - up)} {f1(xa + (xb - xa) * 0.7)},{f1(yb - up)} {f1(xb)},{f1(yb)}"
    d += f" C {f1(cx + wr * 0.7)},{f1(bot - (bot - top) * 0.1)} {f1(cx + wr * 0.25)},{f1(top + (bot - top) * 0.45)} {f1(cx)},{f1(top)} Z"
    return d, lt


def conifer(tiers, seed, axis_lean=0.0, top_y=None, lit_w=0.35, mat="foliage"):
    """tiers: list of (y_bottom, height, w_left, w_right, droop) from the bottom up.
    Returns base, shade and lit paths."""
    rnd = random.Random(seed)
    base, lit = [], []
    ys = []
    for yb, h, wl, wr, dr in tiers:
        cx = axis_lean * yb
        d, lt = skirt(cx, yb - h, yb, wl, wr, dr * rnd.uniform(0.7, 1.2), dr * rnd.uniform(0.6, 1.1), rnd,
                      scallops=2 if wl + wr < 18 else 3)
        base.append(d)
        ys += [yb - h, yb + dr]
        # lit: a sliver along the left upper edge of the whorl
        t = (cx, yb - h)
        m = (cx - wl * 0.55, yb - h * 0.35)
        lit.append(poly([t, (lt[0] + 1, lt[1] - 0.5), (lt[0] + wl * lit_w + 1, lt[1] - h * 0.18), (m[0] + wl * lit_w * 0.8, m[1] + h * 0.08)]))
    y0, y1 = min(ys), max(ys)
    sh = side_shade(axis_lean * (y0 + y1) / 2 + rnd.uniform(0, 1.2), y0 - 4, y1 + 6, rnd, mat, lean=axis_lean, wig=1.2)
    return [(f"{mat} base", " ".join(base)), sh, (f"{mat} lit", " ".join(lit))]


# ---------------------------------------------------------------- palms and fronds
def frond_fan(cx, cy, specs, rnd, w, teeth=6, tooth=0.5, mat="leaf", both=False, n=14):
    """specs: (angle_deg from up, clockwise; length; droop). Returns a list of blade paths."""
    out = []
    for ang, L, droop in specs:
        a = math.radians(ang)
        ux, uy = math.sin(a), -math.cos(a)
        tip = (cx + ux * L + (droop * 0.25 if ux > 0 else -droop * 0.25), cy + uy * L + droop)
        mid = (cx + ux * L * 0.55, cy + uy * L * 0.55 - L * 0.12)
        out.append(blade((cx, cy), mid, tip, w * rnd.uniform(0.85, 1.1), teeth=teeth, tooth=tooth, both=both, n=n))
    return out


# ---------------------------------------------------------------- asset registry
def add(name, kind, h, ref, paths, species=None, anchor=None, tip=None, leaf=None, flower=None, extra=None):
    A[name] = dict(kind=kind, h=h, ref=ref, paths=[p for p in paths if p and p[1]], species=species,
                   anchor=anchor, tip=tip, leaf=leaf, flower=flower, extra=extra or {})


def bbox_of(paths):
    import re
    xs, ys = [], []
    for p in paths:
        nums = [float(v) for v in re.findall(r"-?\d+\.?\d*", p[1])]
        xs += nums[0::2]
        ys += nums[1::2]
    return min(xs), max(xs), min(ys), max(ys)


def _subpaths(d):
    """Split absolute M/L/C/Z data into subpaths of (start, [segments])."""
    import re
    toks = re.findall(r"[MLCZ]|-?\d+\.?\d*", d)
    subs, i, cur, start = [], 0, None, None
    while i < len(toks):
        t = toks[i]
        if t == "M":
            if cur is not None:
                subs.append((start, cur))
            start = (float(toks[i + 1]), float(toks[i + 2]))
            cur = []
            i += 3
        elif t == "L":
            cur.append(("L", float(toks[i + 1]), float(toks[i + 2])))
            i += 3
        elif t == "C":
            v = [float(x) for x in toks[i + 1:i + 7]]
            cur.append(("C",) + tuple(v))
            i += 7
        elif t == "Z":
            i += 1
        else:  # implicit L after M
            cur.append(("L", float(toks[i]), float(toks[i + 1])))
            i += 2
    if cur is not None:
        subs.append((start, cur))
    return subs


def uniform_winding(d, floor=None):
    """Rewrite every subpath clockwise (on screen), so overlapping parts of one
    shape never cancel out under the nonzero fill rule."""
    out = []
    subs = _subpaths(d)
    if floor is not None:  # nothing may reach more than `floor` units below the ground line
        clamp = lambda v: min(v, floor)
        subs = [((st[0], clamp(st[1])), [(sg[0],) + tuple(clamp(c) if i % 2 == 1 else c for i, c in enumerate(sg[1:])) for sg in segs]) for st, segs in subs]
    for start, segs in subs:
        pts = [start] + [(s[-2], s[-1]) for s in segs]
        area = sum(pts[k][0] * pts[(k + 1) % len(pts)][1] - pts[(k + 1) % len(pts)][0] * pts[k][1] for k in range(len(pts)))
        if area < 0:  # counter-clockwise on screen: reverse
            nodes = pts
            rev = []
            for k in range(len(segs) - 1, -1, -1):
                sgm = segs[k]
                prev = nodes[k]
                if sgm[0] == "L":
                    rev.append(("L", prev[0], prev[1]))
                else:
                    rev.append(("C", sgm[3], sgm[4], sgm[1], sgm[2], prev[0], prev[1]))
            start, segs = nodes[-1], rev
        dd = f"M {f1(start[0])},{f1(start[1])}"
        for sgm in segs:
            if sgm[0] == "L":
                dd += f" L {f1(sgm[1])},{f1(sgm[2])}"
            else:
                dd += f" C {f1(sgm[1])},{f1(sgm[2])} {f1(sgm[3])},{f1(sgm[4])} {f1(sgm[5])},{f1(sgm[6])}"
        out.append(dd + " Z")
    return " ".join(out)


def svg(a):
    x0, x1, y0, y1 = bbox_of([p for p in a["paths"] if not p[0].endswith(" shade") and not p[0].endswith(" lit")])
    pad = 1.5
    if a.get("anchor") == "top":
        box = f"{math.floor(x0 - pad)} {math.floor(y0 - pad)} {math.ceil(x1 - x0 + 2 * pad)} {math.ceil(y1 - y0 + 2 * pad)}"
    else:
        bx0, bx1 = math.floor(x0 - pad), math.ceil(x1 + pad)
        top = math.floor(y0 - pad)
        box = f"{bx0} {top} {bx1 - bx0} {2 - top}"
    attrs = f'viewBox="{box}" data-kind="{a["kind"]}" data-height-m="{a["h"]}" data-lighting="left"'
    if a.get("species"):
        attrs += f' data-species="{a["species"]}"'
    if a.get("leaf"):
        attrs += f' data-leaf="{a["leaf"]}"'
    if a.get("flower"):
        attrs += f' data-flower="{a["flower"]}"'
    if a.get("anchor"):
        attrs += f' data-anchor="{a["anchor"]}"'
    if a.get("tip"):
        attrs += f' data-tip="{a["tip"].replace(",", " ")}"'  # "x y", as in v1/v2
    for k, v in a["extra"].items():
        attrs += f' data-{k}="{v}"'
    attrs += f' data-ref="{a["ref"]}"'
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" {attrs}>']
    for p in a["paths"]:
        cls, d = p[0], p[1]
        if cls.endswith(" line"):
            sw = p[2] if len(p) > 2 else 1
            lines.append(f'  <path class="{cls}" d="{d}" fill="none" stroke-width="{sw}" stroke-linecap="round"/>')
        else:
            grounded = a.get("anchor") not in ("top", "free")
            lines.append(f'  <path class="{cls}" d="{uniform_winding(d, 2.0 if grounded else None)}"/>')
    lines.append("</svg>\n")
    return "\n".join(lines)
