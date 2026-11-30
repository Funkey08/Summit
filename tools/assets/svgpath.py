"""Tiny SVG path toolkit for the asset scripts: parse any path data (absolute or
relative M L H V C S Q T A Z), convert it to absolute M/L/C/Z only (arcs and
quadratics become cubics), apply affine transforms, and write it back. Assets
and flags ship with absolute M/L/C/Z paths only, so the native renderer needs
no arc or transform support."""
import math
import re

_TOK = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")


def _arc_to_cubics(x1, y1, rx, ry, phi, fa, fs, x2, y2):
    if rx == 0 or ry == 0:
        return [(x1, y1, x2, y2, x2, y2)]
    phi = math.radians(phi)
    cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    rx, ry = abs(rx), abs(ry)
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx ** 2 * ry ** 2 - rx ** 2 * y1p ** 2 - ry ** 2 * x1p ** 2
    den = rx ** 2 * y1p ** 2 + ry ** 2 * x1p ** 2
    co = math.sqrt(max(0, num / den)) if den else 0
    if fa == fs:
        co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx = cp * cxp - sp * cyp + (x1 + x2) / 2
    cy = sp * cxp + cp * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    n = max(1, math.ceil(abs(dt) / (math.pi / 2) - 1e-9))
    d = dt / n
    k = 4 / 3 * math.tan(d / 4)
    out = []
    t = t1
    for _ in range(n):
        c1, s1 = math.cos(t), math.sin(t)
        c2, s2 = math.cos(t + d), math.sin(t + d)
        p1 = (c1 - k * s1, s1 + k * c1)
        p2 = (c2 + k * s2, s2 - k * c2)
        p3 = (c2, s2)
        pts = []
        for ex, ey in (p1, p2, p3):
            ex, ey = ex * rx, ey * ry
            pts += [cx + cp * ex - sp * ey, cy + sp * ex + cp * ey]
        out.append(tuple(pts))
        t += d
    return out


def parse(d):
    """Path data -> list of ('M', x, y) / ('L', x, y) / ('C', x1, y1, x2, y2, x, y) / ('Z',)."""
    toks = _TOK.findall(d)
    i, cmd = 0, None
    x = y = sx = sy = 0.0
    lc = None  # last control point for S/T
    out = []

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                out.append(("Z",))
                x, y = sx, sy
                lc = None
                continue
        rel = cmd.islower()
        C = cmd.upper()
        ox, oy = (x, y) if rel else (0, 0)
        if C == "M":
            x, y = ox + num(), oy + num()
            sx, sy = x, y
            out.append(("M", x, y))
            cmd = "l" if rel else "L"
            lc = None
        elif C == "L":
            x, y = ox + num(), oy + num()
            out.append(("L", x, y))
            lc = None
        elif C == "H":
            x = (x if rel else 0) + num()
            out.append(("L", x, y))
            lc = None
        elif C == "V":
            y = (y if rel else 0) + num()
            out.append(("L", x, y))
            lc = None
        elif C == "C":
            a = [num() for _ in range(6)]
            x1, y1, x2, y2, x3, y3 = a[0] + ox, a[1] + oy, a[2] + ox, a[3] + oy, a[4] + ox, a[5] + oy
            out.append(("C", x1, y1, x2, y2, x3, y3))
            lc = ("C", x2, y2)
            x, y = x3, y3
        elif C == "S":
            a = [num() for _ in range(4)]
            if lc and lc[0] == "C":
                x1, y1 = 2 * x - lc[1], 2 * y - lc[2]
            else:
                x1, y1 = x, y
            x2, y2, x3, y3 = a[0] + ox, a[1] + oy, a[2] + ox, a[3] + oy
            out.append(("C", x1, y1, x2, y2, x3, y3))
            lc = ("C", x2, y2)
            x, y = x3, y3
        elif C in "QT":
            if C == "Q":
                qx, qy = num() + ox, num() + oy
            else:
                qx, qy = (2 * x - lc[1], 2 * y - lc[2]) if lc and lc[0] == "Q" else (x, y)
            x3, y3 = num() + ox, num() + oy
            out.append(("C", x + 2 / 3 * (qx - x), y + 2 / 3 * (qy - y), x3 + 2 / 3 * (qx - x3), y3 + 2 / 3 * (qy - y3), x3, y3))
            lc = ("Q", qx, qy)
            x, y = x3, y3
        elif C == "A":
            rx, ry, phi, fa, fs = num(), num(), num(), num(), num()
            x3, y3 = num() + ox, num() + oy
            for seg in _arc_to_cubics(x, y, rx, ry, phi, int(fa), int(fs), x3, y3):
                out.append(("C",) + seg)
            x, y = x3, y3
            lc = None
    return out


def transform(segs, m):
    """m = (a, b, c, d, e, f) as in SVG matrix()."""
    a, b, c, d, e, f = m
    out = []
    for s in segs:
        if s[0] == "Z":
            out.append(s)
            continue
        pts = s[1:]
        np = []
        for k in range(0, len(pts), 2):
            px, py = pts[k], pts[k + 1]
            np += [a * px + c * py + e, b * px + d * py + f]
        out.append((s[0],) + tuple(np))
    return out


def mat_mul(m1, m2):
    """m1 then... returns m1 * m2 (apply m2 first, then m1)."""
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (a1 * a2 + c1 * b2, b1 * a2 + d1 * b2, a1 * c2 + c1 * d2, b1 * c2 + d1 * d2,
            a1 * e2 + c1 * f2 + e1, b1 * e2 + d1 * f2 + f1)


def rot(deg, cx=0, cy=0):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return (c, s, -s, c, cx - c * cx + s * cy, cy - s * cx - c * cy)


def tr(x, y):
    return (1, 0, 0, 1, x, y)


def sc(sx, sy=None):
    return (sx, 0, 0, sx if sy is None else sy, 0, 0)


def fmt(v, nd=2):
    s = f"{v:.{nd}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def write(segs, nd=2):
    parts = []
    for s in segs:
        if s[0] == "Z":
            parts.append("Z")
        else:
            parts.append(s[0] + " " + " ".join(f"{fmt(s[k], nd)},{fmt(s[k + 1], nd)}" for k in range(1, len(s), 2)))
    return " ".join(parts)


def xf(d, *ms, nd=2):
    """Parse d, apply transforms in the order given (first one first), write."""
    segs = parse(d)
    for m in ms:
        segs = transform(segs, m)
    return write(segs, nd)


def poly(pts, nd=2):
    return "M " + " L ".join(f"{fmt(x, nd)},{fmt(y, nd)}" for x, y in pts) + " Z"


def ellipse(cx, cy, rx, ry=None, nd=2):
    ry = rx if ry is None else ry
    return xf(f"M {cx - rx},{cy} A {rx},{ry} 0 1 1 {cx + rx},{cy} A {rx},{ry} 0 1 1 {cx - rx},{cy} Z", nd=nd)


def star(cx, cy, r, n=5, inner=None, rot_deg=0, nd=3):
    """A regular n-pointed star, first point up (rotated by rot_deg clockwise)."""
    if inner is None:
        inner = r * math.cos(2 * math.pi / n) / math.cos(math.pi / n) if n == 5 else r * 0.5
    pts = []
    for k in range(2 * n):
        rr = r if k % 2 == 0 else inner
        a = math.radians(rot_deg) - math.pi / 2 + math.pi * k / n
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return poly(pts, nd)


def bbox(d):
    xs, ys = [], []
    for s in parse(d):
        for k in range(1, len(s), 2):
            xs.append(s[k])
            ys.append(s[k + 1])
    return min(xs), min(ys), max(xs), max(ys)
