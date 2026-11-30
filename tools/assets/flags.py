"""Writes assets/flags/<countryCode>.svg for every countryCode in
extension/data/catalog.json, plus assets/flags/README.md.

Flags are flat: plain <path fill="#rrggbb" d="..."/> elements with absolute
M/L/C/Z data, painted in order, no strokes, transforms, <use>, clips or text,
inside a viewBox in the flag's real aspect ratio. Simple geometry is
constructed here from the official specifications. Some emblems come from the
public-domain Wikimedia Commons drawings (flattened: strokes and fine
outlines dropped, only fills kept); the rest are simplified by hand. The
Wikimedia sources are cached in WM_CACHE (downloaded on first run).

Run: python3 tools/assets/flags.py"""
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgpath import (ellipse, fmt, mat_mul, parse, poly, rot, sc, star, tr, transform, write, xf)  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(REPO, "assets", "flags")
WM_CACHE = os.path.expanduser("~/.hermes/cache/scratch/summit/assets3/wm")
UA = "SummitAssets/1.0 (flag build script)"

FLAGS = {}   # code -> dict(name, ratio, w, h, paths=[(fill, d)], notes)
NOTES = {}


def flag(code, name, w, h, ratio, notes=""):
    def deco(fn):
        FLAGS[code] = dict(name=name, w=w, h=h, ratio=ratio, fn=fn)
        if notes:
            NOTES[code] = notes
        return fn
    return deco


def R(x, y, w, h):
    return poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])


# ------------------------------------------------------------------ geometry helpers
def clip(subject, clipper):
    """Sutherland-Hodgman: clip a polygon by a convex polygon (both point lists)."""
    def inside(p, a, b):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0

    def inter(p, q, a, b):
        x1, y1, x2, y2 = p[0], p[1], q[0], q[1]
        x3, y3, x4, y4 = a[0], a[1], b[0], b[1]
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))

    # make the clipper counter-clockwise in screen coords (positive cross = inside)
    area = sum(clipper[i][0] * clipper[(i + 1) % len(clipper)][1] - clipper[(i + 1) % len(clipper)][0] * clipper[i][1]
               for i in range(len(clipper)))
    if area < 0:
        clipper = clipper[::-1]
    out = subject
    for i in range(len(clipper)):
        a, b = clipper[i], clipper[(i + 1) % len(clipper)]
        inp, out = out, []
        if not inp:
            break
        s = inp[-1]
        for e in inp:
            if inside(e, a, b):
                if not inside(s, a, b):
                    out.append(inter(s, e, a, b))
                out.append(e)
            elif inside(s, a, b):
                out.append(inter(s, e, a, b))
            s = e
    return out


def band(p, q, w, ext=0):
    """Rectangle of width w along segment p-q (butt ends, optionally extended)."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy * w / 2, ux * w / 2
    p = (p[0] - ux * ext, p[1] - uy * ext)
    q = (q[0] + ux * ext, q[1] + uy * ext)
    return [(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny), (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)]


def offset_closed(pts, d):
    """Miter offset of a closed polygon by d (positive = to the left of travel in screen coords)."""
    n = len(pts)
    lines = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        nx, ny = dy / L * d, -dx / L * d
        lines.append(((a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny)))
    out = []
    for i in range(n):
        (p1, p2), (p3, p4) = lines[i - 1], lines[i]
        den = (p1[0] - p2[0]) * (p3[1] - p4[1]) - (p1[1] - p2[1]) * (p3[0] - p4[0])
        if abs(den) < 1e-12:
            out.append(p3)
            continue
        t = ((p1[0] - p3[0]) * (p3[1] - p4[1]) - (p1[1] - p3[1]) * (p3[0] - p4[0])) / den
        out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
    return out


def stroke_closed(pts, w):
    """Quads that tile a mitered stroke of width w along a closed polyline."""
    outer, inner = offset_closed(pts, w / 2), offset_closed(pts, -w / 2)
    n = len(pts)
    return [[outer[i], outer[(i + 1) % n], inner[(i + 1) % n], inner[i]] for i in range(n)]


def P(pts):
    return poly(pts, 3)


def grow(paths, k, cx, cy, start):
    """Scale the paths from index `start` on by k about (cx, cy)."""
    m = mat_mul(tr(cx, cy), mat_mul(sc(k), tr(-cx, -cy)))
    return paths[:start] + [(f, xf(d, m)) for f, d in paths[start:]]


# ------------------------------------------------------------------ Wikimedia flattener
def wm_file(name):
    os.makedirs(WM_CACHE, exist_ok=True)
    path = os.path.join(WM_CACHE, urllib.parse.unquote(name.rsplit("/", 1)[-1]))
    if not os.path.exists(path) or os.path.getsize(path) < 300:
        url = ("https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(name)
               if not name.startswith("http") else name)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            open(path, "wb").write(r.read())
    return open(path).read()


def parse_transform(s):
    m = (1, 0, 0, 1, 0, 0)
    for fn, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
        a = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", args)]
        if fn == "translate":
            t = tr(a[0], a[1] if len(a) > 1 else 0)
        elif fn == "scale":
            t = sc(a[0], a[1] if len(a) > 1 else a[0])
        elif fn == "rotate":
            t = rot(a[0], a[1], a[2]) if len(a) == 3 else rot(a[0])
        elif fn == "matrix":
            t = tuple(a)
        else:
            continue
        m = mat_mul(m, t)
    return m


def flatten(svg_text, base=(1, 0, 0, 1, 0, 0), keep=lambda fill, el: True, strokes=True):
    """Returns [(fill, d)] for every filled shape, with stroked straight lines as rectangles."""
    svg_text = re.sub(r"<\?xml[^>]*>|<!DOCTYPE[^>]*>", "", svg_text)
    root = ET.fromstring(svg_text)
    ns = "{http://www.w3.org/2000/svg}"
    XL = "{http://www.w3.org/1999/xlink}href"
    ids = {el.get("id"): el for el in root.iter() if el.get("id")}
    out = []

    def shape_d(el, tag):
        if tag == "path":
            return el.get("d")
        if tag == "rect":
            x, y = float(el.get("x", 0)), float(el.get("y", 0))
            return R(x, y, float(el.get("width")), float(el.get("height")))
        if tag in ("circle", "ellipse"):
            cx, cy = float(el.get("cx", 0)), float(el.get("cy", 0))
            rx = float(el.get("r") or el.get("rx"))
            ry = float(el.get("r") or el.get("ry"))
            return ellipse(cx, cy, rx, ry, 4)
        if tag == "polygon":
            nums = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", el.get("points"))]
            return poly(list(zip(nums[0::2], nums[1::2])), 6)
        return None

    def walk(el, m, fill, stroke, sw, in_defs=False):
        tag = el.tag.replace(ns, "")
        if tag in ("defs", "clipPath", "title", "style", "metadata", "desc"):
            return
        m = mat_mul(m, parse_transform(el.get("transform")))
        fill = el.get("fill", fill)
        stroke = el.get("stroke", stroke)
        sw = float(el.get("stroke-width", sw))
        if tag == "use":
            ref = ids.get((el.get(XL) or el.get("href") or "")[1:])
            if ref is not None:
                m2 = mat_mul(m, tr(float(el.get("x", 0)), float(el.get("y", 0))))
                walk(ref, m2, fill, stroke, sw)
            return
        if tag in ("svg", "g"):
            for c in el:
                walk(c, m, fill, stroke, sw)
            return
        d = shape_d(el, tag)
        if not d:
            return
        if fill != "none" and keep(fill, el):
            out.append((fill or "#000000", write(transform(parse(d), m), 3)))
        if strokes and stroke and stroke != "none" and fill == "none":
            segs = parse(d)
            if all(s[0] in "MLZ" for s in segs):
                start = prev = None
                for s in segs:
                    if s[0] == "M":
                        prev = start = (s[1], s[2])
                    elif s[0] == "L":
                        q = (s[1], s[2])
                        out.append((stroke, write(transform(parse(P(band(prev, q, sw))), m), 3)))
                        prev = q
                    elif s[0] == "Z" and prev and start and prev != start:
                        out.append((stroke, write(transform(parse(P(band(prev, start, sw))), m), 3)))

    # a root that is referenced by <use> must not be walked twice: defs are skipped; ids outside defs are fine
    walk(root, base, None, None, 1.0)
    return out


# ------------------------------------------------------------------ Union Jack
def union_jack(x0, y0, w, h, blue="#012169", red="#C8102E"):
    """The Union Flag in the box (x0, y0, w, h), constructed on its 60x30 grid."""
    sx, sy = w / 60, h / 30
    T = lambda pts: [(x0 + x * sx, y0 + y * sy) for x, y in pts]
    box = [(0, 0), (60, 0), (60, 30), (0, 30)]
    out = [(blue, P(T(box)))]
    for a, b in (((0, 0), (60, 30)), ((60, 0), (0, 30))):
        out.append(("#FFFFFF", P(T(clip(band(a, b, 6, 2), box)))))
    # counterchanged red saltire: in each quadrant a band of width 2 on one side of the diagonal
    for corner, quad in (((0, 0), [(30, 15), (0, 15), (0, 0)]), ((60, 0), [(30, 15), (30, 0), (60, 0)]),
                         ((60, 30), [(30, 15), (60, 15), (60, 30)]), ((0, 30), [(30, 15), (30, 30), (0, 30)])):
        out.append((red, P(T(clip(band(corner, (30, 15), 4, 2), quad)))))
    out.append(("#FFFFFF", P(T([(25, 0), (35, 0), (35, 30), (25, 30)]))))
    out.append(("#FFFFFF", P(T([(0, 10), (60, 10), (60, 20), (0, 20)]))))
    out.append((red, P(T([(27, 0), (33, 0), (33, 30), (27, 30)]))))
    out.append((red, P(T([(0, 12), (60, 12), (60, 18), (0, 18)]))))
    return out


# ------------------------------------------------------------------ the flags
@flag("AQ", "Antarctica", 900, 600, "2:3", "No official flag: Graham Bartram's 'Antarctica' design (the most widely used), from the Wikimedia Commons drawing; the map outline is kept as drawn.")
def _aq():
    return flatten(wm_file("https://upload.wikimedia.org/wikipedia/commons/b/bb/Proposed_flag_of_Antarctica_%28Graham_Bartram%29.svg"))


@flag("AR", "Argentina", 800, 500, "5:8", "Sun of May simplified: 16 straight and 16 wavy rays around a plain disc, no face or brown outline.")
def _ar():
    out = [("#74ACDF", R(0, 0, 800, 500)), ("#FFFFFF", R(0, 500 / 3, 800, 500 / 3))]
    cx, cy, g = 400, 250, "#F6B40E"
    for k in range(32):
        a = math.radians(k * 11.25) - math.pi / 2
        ux, uy, nx, ny = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
        r0, r1 = 24, (62 if k % 2 == 0 else 58)
        hw = 6.5 if k % 2 == 0 else 5
        p = lambda r, s: (cx + ux * r + nx * s, cy + uy * r + ny * s)
        if k % 2 == 0:  # straight ray
            out.append((g, P([p(r0, -hw), p(r1, 0), p(r0, hw)])))
        else:           # wavy (flamboyant) ray: an S-shaped flame
            a0, a1, tip = p(r0, -hw), p(r0, hw), p(r1, 0)
            c1, c2 = p(r0 + (r1 - r0) * 0.35, hw * 1.6), p(r0 + (r1 - r0) * 0.7, -hw * 1.2)
            c3, c4 = p(r0 + (r1 - r0) * 0.7, -hw * 0.2), p(r0 + (r1 - r0) * 0.35, hw * 2.4)
            d = (f"M {fmt(a0[0])},{fmt(a0[1])} C {fmt(c1[0])},{fmt(c1[1])} {fmt(c2[0])},{fmt(c2[1])} {fmt(tip[0])},{fmt(tip[1])} "
                 f"C {fmt(c3[0])},{fmt(c3[1])} {fmt(c4[0])},{fmt(c4[1])} {fmt(a1[0])},{fmt(a1[1])} Z")
            out.append((g, d))
    out.append((g, ellipse(cx, cy, 27.8)))
    return out


@flag("AU", "Australia", 1008, 504, "1:2")
def _au():
    out = [("#012169", R(0, 0, 1008, 504))] + union_jack(0, 0, 504, 252, "#012169", "#E4002B")[1:]
    s7 = "M0,-360 69.421398,-144.155019 281.459334,-224.456329 155.988466,-35.603349 350.974048,80.107536 125.093037,99.758368 156.198146,324.348792 0,160 -156.198146,324.348792 -125.093037,99.758368 -350.974048,80.107536 -155.988466,-35.603349 -281.459334,-224.456329 -69.421398,-144.155019z"
    s5 = "M0,-210 54.859957,-75.508253 199.721868,-64.893569 88.765275,28.841586 123.434903,169.893569 0,93.333333 -123.434903,169.893569 -88.765275,28.841586 -199.721868,-64.893569 -54.859957,-75.508253z"
    k = 0.1  # 10080 -> 1008
    out.append(("#FFFFFF", xf(s7, sc(2.1), tr(2520, 3780), sc(k))))
    for x, y in ((7560, 4200), (6300, 2205), (7560, 840), (8680, 1869)):
        out.append(("#FFFFFF", xf(s7, tr(x, y), sc(k))))
    out.append(("#FFFFFF", xf(s5, tr(8064, 2730), sc(k))))
    return out


@flag("BO", "Bolivia", 660, 450, "15:22", "Civil flag (no coat of arms), which is the official everyday flag.")
def _bo():
    return [("#D52B1E", R(0, 0, 660, 150)), ("#F9E300", R(0, 150, 660, 150)), ("#007934", R(0, 300, 660, 150))]


@flag("CA", "Canada", 960, 480, "1:2")
def _ca():
    leaf = ("m4890 4430-45-863a95 95 0 0 1 111-98l859 151-116-320a65 65 0 0 1 20-73l941-762-212-99a65 65 0 0 1-34-79"
            "l186-572-542 115a65 65 0 0 1-73-38l-105-247-423 454a65 65 0 0 1-111-57l204-1052-327 189a65 65 0 0 1-91-27"
            "l-332-652-332 652a65 65 0 0 1-91 27l-327-189 204 1052a65 65 0 0 1-111 57l-423-454-105 247a65 65 0 0 1-73 38"
            "l-542-115 186 572a65 65 0 0 1-34 79l-212 99 941 762a65 65 0 0 1 20 73l-116 320 859-151a95 95 0 0 1 111 98l-45 863z")
    return [("#FF0000", R(0, 0, 960, 480)), ("#FFFFFF", R(240, 0, 480, 480)), ("#FF0000", xf(leaf, sc(0.1)))]


@flag("CH", "Switzerland", 320, 320, "1:1")
def _ch():
    return [("#DA291C", R(0, 0, 320, 320)), ("#FFFFFF", R(130, 60, 60, 200)), ("#FFFFFF", R(60, 130, 200, 60))]


@flag("CL", "Chile", 900, 600, "2:3")
def _cl():
    return [("#FFFFFF", R(0, 0, 900, 300)), ("#DA291C", R(0, 300, 900, 300)), ("#0032A0", R(0, 0, 300, 300)),
            ("#FFFFFF", star(150, 150, 75))]


@flag("CN", "China", 900, 600, "2:3")
def _cn():
    u = 30
    out = [("#EE1C25", R(0, 0, 900, 600)), ("#FFFF00", star(5 * u, 5 * u, 3 * u))]
    for x, y in ((10, 2), (12, 4), (12, 7), (10, 9)):
        ang = math.degrees(math.atan2(5 - y, 5 - x)) + 90
        out.append(("#FFFF00", star(x * u, y * u, u, rot_deg=ang)))
    return out


@flag("EC", "Ecuador", 900, 600, "2:3", "Coat of arms simplified to flat shapes: the condor, the draped flags, an oval with sky, Chimborazo and the sun; the ship, zodiac band, fasces and laurel are left out.")
def _ec():
    out = [("#FFDD00", R(0, 0, 900, 300)), ("#034EA2", R(0, 300, 900, 150)), ("#ED1C24", R(0, 450, 900, 150))]
    cx, cy = 450, 300
    # draped flags behind the oval (yellow-blue-red fans), both sides
    for s in (-1, 1):
        for col, off in (("#ED1C24", 0), ("#034EA2", 12), ("#FFDD00", 24)):
            pts = [(cx + s * 14, cy - 66 + off * 0.3), (cx + s * (70 - off), cy - 70 + off),
                   (cx + s * (78 - off), cy + 30 - off * 0.5), (cx + s * 20, cy + 74)]
            out.append((col, P(pts)))
        out.append(("#5B3A1E", P([(cx + s * 70, cy - 76), (cx + s * 74, cy - 74), (cx + s * 22, cy + 88), (cx + s * 18, cy + 86)])))
    # the oval shield: gold rim, sky, mountain, sun
    out.append(("#C8A23C", ellipse(cx, cy, 44, 60)))
    out.append(("#8EC8F0", ellipse(cx, cy, 38, 54)))
    out.append(("#F2C230", ellipse(cx, cy - 30, 11, 11)))
    out.append(("#FFFFFF", P([(cx - 36, cy + 14), (cx - 8, cy - 20), (cx + 4, cy - 10), (cx + 16, cy - 16), (cx + 37, cy + 12)])))
    out.append(("#3E8E3E", xf(f"M {cx - 38},{cy + 10} C {cx - 20},{cy + 4} {cx + 18},{cy + 2} {cx + 38},{cy + 8} "
                              f"L {cx + 30},{cy + 40} C {cx + 10},{cy + 56} {cx - 10},{cy + 56} {cx - 30},{cy + 40} Z")))
    out.append(("#3D7CC9", xf(f"M {cx - 26},{cy + 34} C {cx - 8},{cy + 28} {cx + 10},{cy + 30} {cx + 26},{cy + 36} "
                              f"C {cx + 12},{cy + 50} {cx - 12},{cy + 50} {cx - 26},{cy + 34} Z")))
    # the condor on top, wings spread
    out.append(("#3B2A1E", xf(f"M {cx},{cy - 64} C {cx - 20},{cy - 76} {cx - 44},{cy - 98} {cx - 76},{cy - 104} "
                              f"C {cx - 58},{cy - 92} {cx - 50},{cy - 84} {cx - 44},{cy - 76} C {cx - 30},{cy - 72} {cx - 16},{cy - 66} {cx - 8},{cy - 58} "
                              f"L {cx + 8},{cy - 58} C {cx + 16},{cy - 66} {cx + 30},{cy - 72} {cx + 44},{cy - 76} "
                              f"C {cx + 50},{cy - 84} {cx + 58},{cy - 92} {cx + 76},{cy - 104} C {cx + 44},{cy - 98} {cx + 20},{cy - 76} {cx},{cy - 64} Z")))
    out.append(("#3B2A1E", xf(f"M {cx - 6},{cy - 60} C {cx - 10},{cy - 74} {cx - 6},{cy - 84} {cx + 2},{cy - 86} "
                              f"C {cx + 9},{cy - 86} {cx + 12},{cy - 80} {cx + 16},{cy - 78} C {cx + 10},{cy - 76} {cx + 8},{cy - 72} {cx + 8},{cy - 60} Z")))
    out.append(("#FFFFFF", xf(f"M {cx - 6},{cy - 74} C {cx - 2},{cy - 77} {cx + 4},{cy - 77} {cx + 8},{cy - 74} L {cx + 7},{cy - 71} C {cx + 3},{cy - 73} {cx - 2},{cy - 73} {cx - 5},{cy - 71} Z")))
    return grow(out, 1.45, cx, cy - 10, 3)


@flag("EG", "Egypt", 900, 600, "2:3", "Eagle of Saladin simplified to one flat gold shape (wings, head, shield and the cartouche), without the inscription.")
def _eg():
    out = [("#CE1126", R(0, 0, 900, 200)), ("#FFFFFF", R(0, 200, 900, 200)), ("#000000", R(0, 400, 900, 200))]
    g = "#C09300"
    cx = 450
    for s in (-1, 1):  # wings: feathered edge as three steps
        out.append((g, xf(f"M {cx + s * 14},{240} C {cx + s * 30},{232} {cx + s * 46},{236} {cx + s * 54},{252} "
                          f"L {cx + s * 58},{300} L {cx + s * 50},{296} L {cx + s * 52},{322} L {cx + s * 44},{316} L {cx + s * 44},{340} "
                          f"L {cx + s * 34},{330} L {cx + s * 22},{346} L {cx + s * 14},{300} Z")))
    out.append((g, xf(f"M {cx - 8},{232} C {cx - 10},{220} {cx - 2},{212} {cx + 6},{214} C {cx + 12},{216} {cx + 14},{224} {cx + 10},{232} "
                      f"C {cx + 16},{236} {cx + 18},{246} {cx + 18},{256} L {cx - 18},{256} C {cx - 18},{246} {cx - 14},{236} {cx - 8},{232} Z")))
    out.append((g, xf(f"M {cx - 22},{256} L {cx + 22},{256} L {cx + 20},{312} C {cx + 14},{328} {cx + 6},{334} {cx},{338} "
                      f"C {cx - 6},{334} {cx - 14},{328} {cx - 20},{312} Z")))
    out.append(("#FFFFFF", R(cx - 14, 262, 7, 54)))
    out.append(("#CE1126", R(cx - 5, 262, 10, 54)))
    out.append(("#000000", R(cx + 7, 262, 7, 54)))
    for s in (-1, 1):  # legs
        out.append((g, P([(cx + s * 10, 330), (cx + s * 16, 330), (cx + s * 22, 352), (cx + s * 14, 352)])))
    out.append((g, xf(f"M {cx - 54},{352} C {cx - 20},{348} {cx + 20},{348} {cx + 54},{352} L {cx + 52},{366} C {cx + 20},{362} {cx - 20},{362} {cx - 52},{366} Z")))
    return grow(out, 1.22, cx, 290, 3)


@flag("ES", "Spain", 750, 500, "2:3", "Civil flag: the red-yellow-red bicolour without the coat of arms (an official form for civil use).")
def _es():
    return [("#AA151B", R(0, 0, 750, 500)), ("#F1BF00", R(0, 125, 750, 250))]


@flag("FR", "France", 900, 600, "2:3")
def _fr():
    return [("#002654", R(0, 0, 300, 600)), ("#FFFFFF", R(300, 0, 300, 600)), ("#CE1126", R(600, 0, 300, 600))]


@flag("GB", "United Kingdom", 1200, 600, "1:2")
def _gb():
    return union_jack(0, 0, 1200, 600)


@flag("GE", "Georgia", 900, 600, "2:3", "Bolnur-katskhuri crosses as in the Wikimedia drawing.")
def _ge():
    return flatten(wm_file("Flag_of_Georgia.svg"), base=sc(30))


@flag("HK", "Hong Kong", 900, 600, "2:3")
def _hk():
    return flatten(wm_file("Flag_of_Hong_Kong.svg"))


@flag("ID", "Indonesia", 900, 600, "2:3")
def _id():
    return [("#FF0000", R(0, 0, 900, 300)), ("#FFFFFF", R(0, 300, 900, 300))]


@flag("IR", "Iran", 700, 400, "4:7", "Emblem and the 22 Kufic 'Allahu akbar' motifs as in the Wikimedia drawing (motif strokes turned into flat bars).")
def _ir():
    return flatten(wm_file("Flag_of_Iran.svg"), base=sc(700 / 630, 400 / 360))


@flag("JP", "Japan", 900, 600, "2:3")
def _jp():
    return [("#FFFFFF", R(0, 0, 900, 600)), ("#BC002D", ellipse(450, 300, 180))]


@flag("KE", "Kenya", 900, 600, "2:3", "Shield and spears flat, from the Wikimedia drawing; the spears' thin black outline is a solid black under-shape.")
def _ke():
    base = mat_mul(tr(450, 300), sc(3.75))
    spear = "M-1 55.426h2V-38c2-2 2-5 2-8 0-2 0-10-3-18.663C-3-56-3-48-3-46c0 3 0 6 2 8z"
    out = [("#FFFFFF", R(0, 0, 900, 600)), ("#000000", R(0, 0, 900, 180)), ("#006600", R(0, 420, 900, 180))]
    for s in (1, -1):
        m = mat_mul(base, mat_mul(sc(s, 1), rot(30)))
        out.append(("#000000", xf(spear, sc(1.7, 1.03), m)))
        out.append(("#FFFFFF", xf(spear, m)))
    out.append(("#BB0000", xf("M-120-24v48h101c3 8 13 24 19 24s16-16 19-24h101v-48H19C16-32 6-48 0-48s-16 16-19 24z", base)))
    c = "M19 24c3-8 5-16 5-24s-2-16-5-24c-3 8-5 16-5 24s2 16 5 24"
    out.append(("#000000", xf(c, base)))
    out.append(("#000000", xf(c, sc(-1, 1), base)))
    out.append(("#FFFFFF", ellipse(450, 300, 4 * 3.75, 6 * 3.75)))
    d = "M1 5.85s4 8 4 21-4 21-4 21z"
    for m in ((1, 1), (-1, -1), (-1, 1), (1, -1)):
        out.append(("#FFFFFF", xf(d, sc(*m), base)))
    return out


@flag("KR", "South Korea", 900, 600, "2:3")
def _kr():
    base = mat_mul(tr(450, 300), sc(6.25))
    out = [("#FFFFFF", R(0, 0, 900, 600))]
    # trigrams: bars of width 4 (strokes in the reference), positions per the official construction
    for ang, d in ((33.69006752598, "M-50-12v24m6 0v-24m6 0v24m76 0V1m0-2v-11m6 0v11m0 2v11m6 0V1m0-2v-11"),
                   (-33.69006752598, "M-50-12v24m6 0V1m0-2v-11m6 0v24m76 0V1m0-2v-11m6 0v24m6 0V1m0-2v-11")):
        m = mat_mul(base, rot(ang))
        segs = parse(d)
        for i in range(0, len(segs) - 1):
            if segs[i][0] == "M" and segs[i + 1][0] == "L":
                p, q = (segs[i][1], segs[i][2]), (segs[i + 1][1], segs[i + 1][2])
                out.append(("#000000", xf(P(band(p, q, 4)), m)))
    m = mat_mul(base, rot(33.69006752598))
    out.append(("#CD2E3A", xf("M 12 0 a 18 18 0 1 1 -36 0 a 24 24 0 1 1 48 0 Z", m)))
    out.append(("#0047A0", xf("M -24 0 a 24 24 0 1 0 48 0 A 12 12 0 1 0 0 0 a 12 12 0 1 1 -24 0 Z", m)))
    return out


@flag("LK", "Sri Lanka", 1200, 600, "1:2", "Lion and bo leaves as flat gold shapes (the black outlines and the lion's inner detail are dropped).")
def _lk():
    return flatten(wm_file("Flag_of_Sri_Lanka.svg"), keep=lambda fill, el: fill.lower() != "#000")


@flag("MA", "Morocco", 900, 600, "2:3")
def _ma():
    out = [("#C1272D", R(0, 0, 900, 600))]
    pts = [(450, 173.08), (524.6, 402.68), (329.29, 260.78), (570.71, 260.78), (375.4, 402.68)]
    for q in stroke_closed(pts, 14.26):
        out.append(("#006233", P(q)))
    return out


@flag("MX", "Mexico", 700, 400, "4:7", "Coat of arms simplified: a flat eagle on a prickly pear over the lake, with the snake and a plain wreath.")
def _mx():
    out = [("#006847", R(0, 0, 700 / 3, 400)), ("#FFFFFF", R(700 / 3, 0, 700 / 3, 400)), ("#CE1126", R(1400 / 3, 0, 700 / 3, 400))]
    cx, cy = 350, 200
    # wreath (oak and laurel) as two green crescents meeting under the eagle
    for s in (-1, 1):
        out.append(("#3E7D2E", xf(f"M {cx + s * 4},{cy + 70} C {cx + s * 40},{cy + 66} {cx + s * 64},{cy + 36} {cx + s * 66},{cy - 8} "
                                  f"C {cx + s * 58},{cy + 30} {cx + s * 36},{cy + 56} {cx + s * 4},{cy + 62} Z")))
    out.append(("#4A6FA5", xf(f"M {cx - 30},{cy + 62} C {cx - 10},{cy + 56} {cx + 10},{cy + 56} {cx + 30},{cy + 62} C {cx + 10},{cy + 68} {cx - 10},{cy + 68} {cx - 30},{cy + 62} Z")))
    # prickly pear: pads
    for x, y, rx, ry in ((0, 50, 10, 12), (-14, 36, 9, 11), (14, 34, 9, 11), (-4, 22, 8, 10), (22, 18, 7, 9)):
        out.append(("#4F8A2B", ellipse(cx + x, cy + y, rx, ry)))
    out.append(("#C8102E", ellipse(cx + 26, cy + 9, 3, 3.5)))
    # eagle in profile facing the hoist, wings raised
    br = "#6B4423"
    out.append((br, xf(f"M {cx + 6},{cy + 14} C {cx + 22},{cy - 10} {cx + 36},{cy - 34} {cx + 40},{cy - 66} "
                       f"L {cx + 30},{cy - 52} L {cx + 30},{cy - 70} L {cx + 20},{cy - 52} L {cx + 16},{cy - 66} L {cx + 10},{cy - 40} "
                       f"C {cx + 4},{cy - 24} {cx - 2},{cy - 8} {cx - 4},{cy + 6} Z")))
    out.append((br, xf(f"M {cx - 16},{cy - 30} C {cx - 24},{cy - 36} {cx - 34},{cy - 36} {cx - 40},{cy - 28} L {cx - 30},{cy - 26} "
                       f"C {cx - 26},{cy - 12} {cx - 22},{cy + 6} {cx - 10},{cy + 18} C {cx},{cy + 24} {cx + 12},{cy + 24} {cx + 16},{cy + 14} "
                       f"L {cx + 30},{cy + 28} L {cx + 20},{cy + 6} C {cx + 10},{cy - 10} {cx - 2},{cy - 24} {cx - 16},{cy - 30} Z")))
    out.append(("#E0A526", P([(cx - 40, cy - 28), (cx - 48, cy - 24), (cx - 38, cy - 22)])))
    out.append(("#3E7D2E", xf(f"M {cx - 44},{cy - 22} C {cx - 50},{cy - 10} {cx - 40},{cy - 4} {cx - 46},{cy + 6} "
                              f"L {cx - 42},{cy + 7} C {cx - 36},{cy - 4} {cx - 46},{cy - 10} {cx - 40},{cy - 21} Z")))
    return grow(out, 1.55, cx, cy + 4, 3)


@flag("MY", "Malaysia", 1120, 560, "1:2")
def _my():
    u = 40
    out = [("#FFFFFF", R(0, 0, 28 * u, 14 * u))]
    for k in range(7):
        out.append(("#CC0001", R(0, 2 * k * u, 28 * u, u)))
    out.append(("#010066", R(0, 0, 14 * u, 8 * u)))
    star14 = ("m4200 720 107 732 414-613-222 706 639-373-506 540 738-59-690 267 690 267-738-59 506 540-639-373 222 706"
              "-414-613-107 732-107-732-414 613 222-706-639 373 506-540-738 59 690-267-690-267 738 59-506-540 639 373"
              "-222-706 414 613z")
    moon_out = "M 3600 750 A 1280 1280 0 1 0 3600 3090 A 1440 1440 0 1 1 3600 750 Z"
    k = u / 480 * 1.0
    out.append(("#FFCC00", xf(star14, sc(k))))
    out.append(("#FFCC00", xf(moon_out, sc(k))))
    return out


@flag("NP", "Nepal", 71.571, 87.246, "non-rectangular (about 1:1.22)", "Built from the constitutional construction (as in the Wikimedia drawing); the blue border is a solid shape behind the crimson pennants. The SVG background outside the pennants is transparent.")
def _np():
    T = tr(17.582, 4.664)
    outline = [(-15, 0), (45, 37.5735931288), (2.5735931288, 37.5735931288), (45, 80), (-15, 80)]
    # outline runs clockwise on screen, so a positive offset grows it
    blue = offset_closed(outline, 5.165 / 2)
    out = [("#003893", xf(P(blue), T)), ("#DC143C", xf(P(outline), T))]
    moon = ("M -11.9502769431,23.4834957055 A 12.8400974233,12.8400974233 0 0 0 11.9502769431,23.4834957055 "
            "A 11.9502769431 11.9502769431 0 0 1 -11.9502769431,23.4834957055 Z")
    out.append(("#FFFFFF", xf(moon, T)))
    m = mat_mul(T, mat_mul(tr(0, 29.045), sc(5.56106)))
    out.append(("#FFFFFF", xf(ellipse(0, 0, 1, 1, 5), m)))
    ray = "M 0.195090322016,-0.980785280403 L 0,-1.388784109750 L -0.195090322016,-0.980785280403 Z"
    for a in (11.25, 33.75, 56.25, 78.75, 101.25, 123.75):
        for s in (1, -1):
            out.append(("#FFFFFF", xf(ray, rot(a), sc(s, 1), m)))
    m = mat_mul(T, mat_mul(tr(0, 58.787), sc(8.1434)))
    out.append(("#FFFFFF", xf(ellipse(0, 0, 1, 1, 5), m)))
    ray = "M 0.258819045103,0.965925826289 L 0,1.576749285537 L -0.258819045103,0.965925826289 Z"
    for a in range(0, 360, 30):
        out.append(("#FFFFFF", xf(ray, rot(a), m)))
    return out


@flag("NZ", "New Zealand", 1200, 600, "1:2")
def _nz():
    out = [("#012169", R(0, 0, 1200, 600))] + union_jack(0, 0, 600, 300, "#012169", "#C8102E")[1:]

    def pent(x, y, r_white, r_red, ang=0):
        return [("#FFFFFF", star(x, y, r_white, rot_deg=ang)), ("#C8102E", star(x, y, r_red, rot_deg=ang))]

    def rp(x, y):  # rotate (x, y) by 82 deg about (900, 240)
        a = math.radians(82)
        dx, dy = x - 900, y - 240
        return 900 + dx * math.cos(a) - dy * math.sin(a), 240 + dx * math.sin(a) + dy * math.cos(a)

    out += pent(900, 120, 45.4, 30)
    out += pent(*rp(900, 120), 40.4, 25)
    out += pent(*rp(900, 380), 45.4, 30)
    out += pent(900, 480, 50.4, 35)
    return out


@flag("PE", "Peru", 900, 600, "2:3", "Civil flag (no coat of arms), the official form for civil use.")
def _pe():
    return [("#D91023", R(0, 0, 900, 600)), ("#FFFFFF", R(300, 0, 300, 600))]


@flag("PK", "Pakistan", 900, 600, "2:3")
def _pk():
    return flatten(wm_file("Flag_of_Pakistan.svg"), base=mat_mul(sc(7.5), tr(75, 40)))


@flag("RU", "Russia", 900, 600, "2:3")
def _ru():
    return [("#FFFFFF", R(0, 0, 900, 200)), ("#0039A6", R(0, 200, 900, 200)), ("#D52B1E", R(0, 400, 900, 200))]


@flag("TR", "Turkey", 1200, 800, "2:3")
def _tr():
    return [("#E30A17", R(0, 0, 1200, 800)), ("#FFFFFF", ellipse(425, 400, 200)), ("#E30A17", ellipse(475, 400, 160)),
            ("#FFFFFF", star(683.334, 400, 100, rot_deg=-90))]


@flag("TZ", "Tanzania", 720, 480, "2:3")
def _tz():
    box = [(0, 0), (72, 0), (72, 48), (0, 48)]
    S = lambda pts: [(x * 10, y * 10) for x, y in pts]
    return [("#1EB53A", P(S([(0, 48), (0, 0), (72, 0)]))), ("#00A3DD", P(S([(72, 0), (72, 48), (0, 48)]))),
            ("#FCD116", P(S(clip(band((0, 48), (72, 0), 19, 10), box)))),
            ("#000000", P(S(clip(band((0, 48), (72, 0), 13, 10), box))))]


@flag("UG", "Uganda", 900, 600, "2:3", "Grey crowned crane from the Wikimedia drawing, flattened (fills only, no outline strokes).")
def _ug():
    return flatten(wm_file("Flag_of_Uganda.svg"), strokes=False)


@flag("US", "United States", 1235, 650, "10:19")
def _us():
    H, W = 650, 1235
    out = [("#FFFFFF", R(0, 0, W, H))]
    for k in range(7):
        out.append(("#B22234", R(0, 2 * k * H / 13, W, H / 13)))
    out.append(("#3C3B6E", R(0, 0, W * 0.4, H * 7 / 13)))
    r = 0.0616 * H / 2
    for row in range(9):
        y = 0.054 * H * (row + 1)
        cols = range(6) if row % 2 == 0 else range(5)
        for c in cols:
            x = 0.063 * H * (2 * c + (1 if row % 2 == 0 else 2))
            out.append(("#FFFFFF", star(x, y, r)))
    return out


@flag("ZA", "South Africa", 900, 600, "2:3")
def _za():
    box = [(0, 0), (90, 0), (90, 60), (0, 60)]
    S = lambda pts: [(x * 10, y * 10) for x, y in pts]
    out = [("#E03C31", P(S([(0, 0), (90, 0), (90, 30), (45, 30)]))), ("#001489", P(S([(0, 60), (90, 60), (90, 30), (45, 30)])))]
    arms = (((45, 30), (90, 30)), ((0, 0), (45, 30)), ((0, 60), (45, 30)))
    for p, q in arms:
        out.append(("#FFFFFF", P(S(clip(band(p, q, 20, 5), box)))))
    tri = [(0, 0), (45, 30), (0, 60)]
    out.append(("#FFB81C", P(S(tri))))
    k = 10 * math.sqrt(13) / 3
    out.append(("#000000", P(S([(0, k), ((30 - k) * 1.5, 30), (0, 60 - k)]))))
    for p, q in arms:
        out.append(("#007749", P(S(clip(band(p, q, 12, 4), box)))))
    return out


def main():
    cat = json.load(open(os.path.join(REPO, "extension", "data", "catalog.json")))
    codes = sorted({m["countryCode"] for m in cat["mountains"]})
    missing = [c for c in codes if c not in FLAGS]
    if missing:
        raise SystemExit(f"no flag for {missing}")
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for code in codes:
        f = FLAGS[code]
        paths = f["fn"]()
        W, H = f["w"], f["h"]
        lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fmt(W, 3)} {fmt(H, 3)}" data-country="{code}" '
                 f'data-name="{f["name"]}" data-ratio="{f["ratio"]}">']
        for fill, d in paths:
            fill = fill.upper() if fill.startswith("#") else fill
            if len(fill) == 4 and fill.startswith("#"):
                fill = "#" + "".join(ch * 2 for ch in fill[1:])
            lines.append(f'  <path fill="{fill}" d="{d}"/>')
        lines.append("</svg>\n")
        open(os.path.join(OUT, code + ".svg"), "w").write("\n".join(lines))
        rows.append(f"| {code} | {f['name']} | {f['ratio']} | {NOTES.get(code, '')} |")
    readme = """# Country flags

One flat SVG per country code used in `extension/data/catalog.json`:
`<countryCode>.svg`. Regenerate with `python3 tools/assets/flags.py`.

## Format

- `viewBox="0 0 W H"` in the flag's real aspect ratio (`data-ratio`, height:width).
- Only `<path fill="#RRGGBB" d="..."/>` elements, painted in document order,
  with absolute `M L C Z` data: no strokes, transforms, `<use>`, clips or text,
  so any renderer can draw them. Show them as clean rectangles (a hairline
  border in the UI is fine; no gloss, no waving).
- Nepal is the one non-rectangular flag; its viewBox is the pennants' bounding
  box and the rest is transparent.

## Sources

Simple flags are constructed here from their official specifications. Emblem
drawings for AQ, GE, HK, IR, LK, PK and UG are flattened from the
public-domain drawings on Wikimedia Commons (`Flag_of_<Country>.svg`); KE, KR,
NP and CA take their geometry from the same files. Emblems marked below are
simplified to flat shapes.

| Code | Country | Ratio | Notes / simplifications |
|---|---|---|---|
""" + "\n".join(rows) + "\n"
    open(os.path.join(OUT, "README.md"), "w").write(readme)
    print(len(codes), "flags written")


if __name__ == "__main__":
    main()
