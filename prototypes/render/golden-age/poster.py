"""Golden-age travel-poster renderer: hand-composed SVG, rasterised with skia-python.

Design frame: 1600 wide. App images use a 1600x1025 view (-> 1280x820), wallpapers 1600x1000 (-> 2560x1600).
Everything is drawn at 2x and downsampled with Lanczos so edges stay crisp but anti-aliased.
"""
import json
import math
import os
import random

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.environ.get("GA_OUT", "/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age")

APP = (1600, 1025, 1280, 820)
WALL = (1600, 1000, 2560, 1600)


def load_peak(pid):
    with open(os.path.join(REPO, "extension", "data", "mountains", pid + ".json")) as f:
        return json.load(f)


# ---------------------------------------------------------------- geometry
def dp(points, tol):
    """Douglas-Peucker simplification: the deliberate poster simplification of the true ridge."""
    if len(points) < 3:
        return list(points)
    (x0, y0), (x1, y1) = points[0], points[-1]
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy) or 1.0
    best, idx = -1.0, 0
    for i in range(1, len(points) - 1):
        px, py = points[i]
        d = abs(dy * px - dx * py + x1 * y0 - y1 * x0) / n
        if d > best:
            best, idx = d, i
    if best <= tol:
        return [points[0], points[-1]]
    a = dp(points[: idx + 1], tol)
    b = dp(points[idx:], tol)
    return a[:-1] + b


def ridge_pts(ridge, ymap, tol=4.0, x0=0, x1=400):
    pts = [(i * 4.0, ymap(ridge[i])) for i in range(x0, x1 + 1)]
    return dp(pts, tol)


def path(pts, close=True):
    s = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return s + (" Z" if close else "")


def smooth_path(pts, close=True):
    """Catmull-Rom through points -> cubic Beziers (for soft organic masses)."""
    n = len(pts)
    if n < 3:
        return path(pts, close)
    P = pts + pts[:2] if close else [pts[0]] + pts + [pts[-1]]
    s = f"M{P[1][0]:.1f},{P[1][1]:.1f}" if not close else f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    rng = range(n) if close else range(1, n)
    for k in rng:
        if close:
            p0, p1, p2, p3 = pts[(k - 1) % n], pts[k], pts[(k + 1) % n], pts[(k + 2) % n]
        else:
            p0, p1, p2, p3 = P[k - 1], P[k], P[k + 1], P[k + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        s += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return s + (" Z" if close else "")


def blob(cx, cy, rx, ry, rng, n=9, jitter=0.18):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        r = 1 + rng.uniform(-jitter, jitter)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    return smooth_path(pts)


def cumulus(svg, cx, cy, w, h, seed, lit, shade, mid=None, light=-1, flat=0.35, aspect=1.0):
    """A poster cumulus: a union of lobes of varied size (bigger in the middle), drawn as a shadow mass with
    a lit mass offset toward the light and clipped to it, so the underside is a shaded, bulging rim rather than
    a ruler-straight line. `flat` squashes the lower lobes toward the base. Returns the union path."""
    g = random.Random(seed)
    n = max(3, int(w / (h * 0.8)))
    lobes = []
    for i in range(n):
        t = (i + 0.5) / n
        bell = math.sin(math.pi * t) ** 0.6
        r = h * (0.3 + 0.8 * bell) * g.uniform(0.6, 1.2)
        x = cx - w / 2 + t * w + g.uniform(-0.15, 0.15) * w / n
        y = cy - r * g.uniform(0.25, 0.6)
        lobes.append((x, y, r))
    # a row of small base lobes: the underside bulges unevenly instead of being straight
    for i in range(n + 1):
        t = (i + 0.3) / (n + 1)
        r = h * g.uniform(0.25, 0.42) * math.sin(math.pi * t) ** 0.4
        lobes.append((cx - w / 2 + t * w, cy + r * (1 - flat) * 0.6, r))

    def union(ls, dx=0.0, dy=0.0, k=1.0):
        return " ".join(
            f"M{x + dx - r * k * aspect:.1f},{y + dy:.1f} a{r * k * aspect:.1f},{r * k:.1f} 0 1,0 {2 * r * k * aspect:.1f},0 "
            f"a{r * k * aspect:.1f},{r * k:.1f} 0 1,0 {-2 * r * k * aspect:.1f},0 Z" for x, y, r in ls)
    d = union(lobes)
    svg.p(d, shade, 'fill-rule="nonzero"')
    cid = svg.clip(d)
    svg.add(f'<g clip-path="url(#{cid})">')
    if mid:
        svg.p(union(lobes, light * h * 0.08, -h * 0.16, 0.97), mid)
    svg.p(union(lobes, light * h * 0.16, -h * 0.3, 0.95), lit)
    svg.add("</g>")
    return d


def cloud_mass(svg, cx, cy, w, h, seed, lit, shade, light=-1, aspect=1.35, lobes_n=None):
    """A poster cloud with no visible circle construction: the lobes' upper envelope is sampled, its cusps
    rounded by averaging, and redrawn as one smooth Catmull-Rom outline over a gently bulging underside.
    The lit mass is the same top shifted toward the light, ending in a slow wave (not a row of arcs)."""
    g = random.Random(seed)
    n = lobes_n or max(3, int(w / (h * 1.1)))
    lobes = []
    for i in range(n):
        t = (i + 0.5) / n
        bell = math.sin(math.pi * t) ** 0.6
        r = h * (0.35 + 0.75 * bell) * g.uniform(0.65, 1.15)
        lobes.append((cx - w / 2 + t * w + g.uniform(-0.15, 0.15) * w / n, cy - r * g.uniform(0.2, 0.5), r))
    x0, x1 = cx - w / 2 - h * 0.2, cx + w / 2 + h * 0.2
    m = 64
    xs = [x0 + (x1 - x0) * k / m for k in range(m + 1)]

    def top_at(x):
        best = cy
        for lx, ly, r in lobes:
            u = (x - lx) / (r * aspect)
            if abs(u) < 1:
                best = min(best, ly - r * math.sqrt(1 - u * u))
        return best
    ys = [top_at(x) for x in xs]
    for _ in range(3):  # round the cusps between lobes
        ys = [ys[0]] + [(ys[k - 1] + 2 * ys[k] + ys[k + 1]) / 4 for k in range(1, m)] + [ys[-1]]
    # taper both ends into the base so the mass never ends in a cut, vertical side
    ys = [cy - (cy - ys[k]) * math.sin(math.pi * k / m) ** 0.45 for k in range(m + 1)]
    top = [(xs[k], min(ys[k], cy - 1)) for k in range(0, m + 1, 2)]
    ph = g.uniform(0, 6)
    bot = []
    for k in range(m, -1, -4):
        t = k / m
        bot.append((xs[k], cy + h * 0.22 * math.sin(math.pi * t) ** 1.2 + h * 0.06 * math.sin(t * 7 + ph)))
    d = smooth_path(top + bot)
    svg.p(d, shade)
    cid = svg.clip(d)
    dx, dy = light * h * 0.14, -h * 0.22
    wave = []
    for k in range(m, -1, -4):
        t = k / m
        wave.append((xs[k] + dx, cy - h * 0.08 + h * 0.1 * math.sin(t * 5.3 + ph) * math.sin(math.pi * t)))
    svg.add(f'<g clip-path="url(#{cid})">')
    svg.p(smooth_path([(x + dx, y + dy) for x, y in top] + wave), lit)
    svg.add("</g>")
    return d


# ---------------------------------------------------------------- svg document
class Svg:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.defs = []
        self.body = []
        self._id = 0

    def uid(self, p="g"):
        self._id += 1
        return f"{p}{self._id}"

    def vgrad(self, stops, y0=0, y1=None):
        gid = self.uid("lg")
        y1 = self.h if y1 is None else y1
        st = "".join(f'<stop offset="{s_[0]}" stop-color="{s_[1]}"'
                     + (f' stop-opacity="{s_[2]}"' if len(s_) > 2 else "") + "/>" for s_ in stops)
        self.defs.append(
            f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{y0}" x2="0" y2="{y1}">{st}</linearGradient>')
        return f"url(#{gid})"

    def lgrad(self, stops, x0, y0, x1, y1):
        gid = self.uid("lg")
        st = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
        self.defs.append(
            f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}">{st}</linearGradient>')
        return f"url(#{gid})"

    def rgrad(self, stops, cx, cy, r):
        gid = self.uid("rg")
        st = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
        self.defs.append(
            f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{r}">{st}</radialGradient>')
        return f"url(#{gid})"

    def clip(self, d):
        cid = self.uid("cp")
        self.defs.append(f'<clipPath id="{cid}"><path d="{d}"/></clipPath>')
        return cid

    def add(self, s):
        self.body.append(s)

    def p(self, d, fill, extra=""):
        self.body.append(f'<path d="{d}" fill="{fill}" {extra}/>')

    def rect(self, x, y, w, h, fill, extra=""):
        self.body.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" {extra}/>')

    def circle(self, x, y, r, fill, extra=""):
        self.body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{fill}" {extra}/>')

    def open_group(self, attrs=""):
        self.body.append(f"<g {attrs}>")

    def close_group(self):
        self.body.append("</g>")

    def mark(self):
        return len(self.body)

    def since(self, m):
        return "".join(self.body[m:])

    def text(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}"><defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>')


def mirror(svg, mark, water_y, tint, alpha, clip_top=None):
    """Mirror everything drawn since `mark` about water_y (the lake reflects the mountain), then tint it."""
    content = svg.since(mark)
    cid = svg.clip(f"M0,{water_y} H{svg.w} V{svg.h} H0 Z")
    svg.add(f'<g clip-path="url(#{cid})"><g transform="translate(0,{2 * water_y}) scale(1,-1)">{content}</g>'
            f'<rect x="0" y="{water_y}" width="{svg.w}" height="{svg.h - water_y}" fill="{tint}" fill-opacity="{alpha}"/></g>')


def moon_path(svg, cx, y0, y1, w0, w1, col, alpha, rng, row=5.0):
    """c3 golden-age (audit-c2: long tapering moon columns on Diamond Head/Grouse read as a stray pillar): the moon on
    the water as SPARSE THIN GLINTS only (STYLE.md 9, same look as galib.moon_glitter): ~14-20 flat dashes in a
    narrow cone, shorter far, many gaps, no body. The old tapering version is `moon_path_c13`."""
    n = max(10, min(20, int((y1 - y0) / 9)))
    for _ in range(n):
        t = rng.random() ** 0.8
        y = y0 + 3 + (y1 - y0 - 6) * t
        hw = (w0 + (w1 - w0) * t) * 0.5
        x = cx + rng.uniform(-1, 1) * hw * (0.35 + 0.65 * rng.random())
        ln = max(6.0, (6 + 24 * t) * rng.uniform(0.5, 1.2))
        th = 2.2 + 0.9 * t
        a = min(1.0, alpha * rng.uniform(0.8, 1.4))
        svg.p(f"M{x - ln / 2:.1f},{y:.1f} L{x + ln / 2:.1f},{y:.1f} L{x + ln / 2 - 1.5:.1f},{y + th:.1f} "
              f"L{x - ln / 2 + 1.5:.1f},{y + th:.1f} Z", col, f'fill-opacity="{a:.2f}"')


def moon_path_c13(svg, cx, y0, y1, w0, w1, col, alpha, rng, row=5.0):
    """c13 (audit: the c10 single stepped shape still read as a stack of bricks/ladder): the moon's path as a
    faint continuous tapering body plus many small pointed glints, scattered (not in rows), packed close and
    small at the far shore, sparser, longer and dimmer toward the viewer; more glints near the axis."""
    # the faint body: one smooth tapering shape
    n = 12
    left, right = [], []
    for i in range(n + 1):
        t = i / n
        y = y0 + (y1 - y0) * t
        hw = (w0 + (w1 - w0) * t) * 0.26 * (0.2 + 0.8 * t ** 0.6) * (1 + 0.12 * math.sin(i * 1.7))
        left.append((cx - hw, y))
        right.append((cx + hw * 0.9, y))
    svg.p(smooth_path([(cx, y0 - 1)] + left + right[::-1]), svg.vgrad([(0, col, alpha * 0.22), (1, col, 0.0)], y0, y1))
    # the glints
    m = int((y1 - y0) * 0.9)
    for k in range(m):
        u = rng.random()
        t = u ** 1.5  # denser toward the far shore (top)
        y = y0 + 1 + (y1 - y0 - 2) * t
        hw = (w0 + (w1 - w0) * t) / 2
        x = cx + rng.gauss(0, 0.45) * hw
        if abs(x - cx) > hw * 1.1:
            continue
        ln = (2.5 + 11 * t) * rng.uniform(0.5, 1.4)
        th = 0.7 + 1.3 * t * rng.uniform(0.6, 1.2)
        a = alpha * (1.05 - 0.55 * t) * rng.uniform(0.55, 1.0) * (1 - 0.5 * abs(x - cx) / max(hw, 1))
        svg.p(f"M{x - ln / 2:.1f},{y:.1f} Q{x:.1f},{y - th:.1f} {x + ln / 2:.1f},{y:.1f} Q{x:.1f},{y + th * 0.7:.1f} "
              f"{x - ln / 2:.1f},{y:.1f} Z", col, f'fill-opacity="{min(1.0, a):.2f}"')


def moon_path_c10(svg, cx, y0, y1, w0, w1, col, alpha, rng, row=5.0):
    """c10 (blind review: 'moon glitter as a ladder of separate bars'): the moon's path on the water as ONE
    continuous shape -- narrow at the far shore, widening toward the viewer, its edges broken into short stepped
    ripples, a few thin dark troughs cut inside (even-odd) so it shimmers, and its light fading toward the viewer."""
    n = max(2, int((y1 - y0) / row))
    left, right, holes = [], [], []
    for i in range(n):
        t = i / (n - 1)
        ya, yb = y0 + i * row, y0 + (i + 1) * row
        hw = (w0 + (w1 - w0) * t) / 2 * rng.uniform(0.35, 1.0)
        off = rng.uniform(-0.25, 0.25) * hw
        left += [(cx + off - hw, ya), (cx + off - hw, yb)]
        right += [(cx + off + hw * rng.uniform(0.7, 1.0), ya), (cx + off + hw * rng.uniform(0.7, 1.0), yb)]
        if hw > 9:
            hx = cx + off + rng.uniform(-0.4, 0.2) * hw
            holes.append(f"M{hx:.1f},{ya + row * 0.45:.1f} h{hw * rng.uniform(0.3, 0.6):.1f} v{row * 0.22:.1f} "
                         f"h{-hw * 0.45:.1f} Z")
    d = path(right + left[::-1]) + " " + " ".join(holes)
    svg.p(d, svg.vgrad([(0, col, alpha), (1, col, alpha * 0.25)], y0, y1), 'fill-rule="evenodd"')


def stars(svg, rng, n, ymax, col="#f4efd8", avoid=None):
    for _ in range(n):
        x, y = rng.uniform(0, svg.w), rng.uniform(0, ymax) ** 1.0
        y = ymax * (rng.random() ** 1.6)
        if avoid and avoid(x, y):
            continue
        r = rng.choice([0.9, 1.1, 1.3, 1.6, 2.2])
        a = rng.uniform(0.45, 1.0)
        svg.circle(x, y, r, col, f'fill-opacity="{a:.2f}"')
        if r > 2:
            # four-point sparkle, as on the posters' printed stars
            svg.p(f"M{x - 6},{y} L{x},{y - 0.8} L{x + 6},{y} L{x},{y + 0.8} Z M{x},{y - 6} L{x + 0.8},{y} L{x},{y + 6} L{x - 0.8},{y} Z",
                  col, f'fill-opacity="{a * 0.8:.2f}"')


# ---------------------------------------------------------------- raster
def rasterise(svg_text, vw, vh, ow, oh, out_png, frame=None):
    """frame=(k, py): eve c1 app reframing -- the whole design is scaled k about (0, py) so the summit moves right
    (toward 55-70% of the width) and the frame's left edge, sky and ground still cover the view (no gaps)."""
    import numpy as np
    import skia
    from PIL import Image

    ss = 2
    W, H = ow * ss, oh * ss
    dom = skia.SVGDOM.MakeFromStream(skia.MemoryStream(svg_text.encode()))
    surf = skia.Surface(W, H)
    with surf as c:
        c.clear(skia.ColorWHITE)
        c.scale(W / vw, H / vh)
        if frame:
            k, py = frame
            c.translate(0, py)
            c.scale(k, k)
            c.translate(0, -py)
        dom.render(c)
    img = surf.makeImageSnapshot()
    arr = img.toarray(colorType=skia.kRGBA_8888_ColorType)
    im = Image.fromarray(np.ascontiguousarray(arr[:, :, :3]), "RGB")
    del arr, img, surf
    im = im.resize((ow, oh), Image.LANCZOS)
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    im.save(out_png, optimize=True)
    return out_png


def render_2x(build, peak, modes=("noon", "night"), frame=None):
    """The @2x app exports (2560x1640) next to the 1280x820 ones."""
    vw, vh, ow, oh = APP
    for mode in modes:
        hh = {"noon": "12.00", "night": "21.00", "dawn": "06.00", "dusk": "18.00"}[mode]
        out = f"{OUT}/{peak}-h{hh}-app@2x.png"
        rasterise(build(mode, vw, vh), vw, vh, ow * 2, oh * 2, out, frame)
        print(out)


def render_all(build, peak, wall_mode, frame=None):
    import time
    times = []
    # 2026-12-28 (STYLE.md): the @2x app image (2560x1640) is always written next to the 1280 one
    jobs = [("noon", APP, f"{OUT}/{peak}-h12.00-app.png"),
            ("noon", (APP[0], APP[1], 2560, 1640), f"{OUT}/{peak}-h12.00-app@2x.png"),
            ("night", APP, f"{OUT}/{peak}-h21.00-app.png"),
            ("night", (APP[0], APP[1], 2560, 1640), f"{OUT}/{peak}-h21.00-app@2x.png"),
            (wall_mode, WALL, f"{OUT}/wallpaper/{peak}.png")]
    scr = "/Users/fmava/.hermes/cache/scratch/G-svg"
    os.makedirs(scr, exist_ok=True)
    for mode, (vw, vh, ow, oh), out in jobs:
        t = time.time()
        svg = build(mode, vw, vh)
        with open(f"{scr}/{peak}-{mode}-{ow}.svg", "w") as f:
            f.write(svg)
        rasterise(svg, vw, vh, ow, oh, out, frame)
        times.append(time.time() - t)
        print(f"{out}  {times[-1]:.1f}s")
    return times
