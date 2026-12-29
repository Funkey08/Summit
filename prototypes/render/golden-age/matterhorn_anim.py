"""Matterhorn clean-up (art/golden-age-matterhorn-clean): the moving details drawn as frames of one design.

Every function takes a phase u in [0, 1) and is periodic in u, so frame i of n is u = i / n and the loop is
seamless; u = 0 is the still. Flat inks, crisp edges, no blur (STYLE.md).

- swiss_flag: a square Swiss flag waving from a slender white pole with a gilt ball; the cloth carries travelling
  folds as crisp lit / base / shade bands, and the cross (official 6:7 arms, 20/32 of the side) follows the folds.
- smoke_ribbon: chimney smoke as one ribbon whose billows travel up it while it sways downwind, fading in three
  steps toward the tip, with a wisp that detaches and thins away.
- gornergrat_train: a two-car Gornergrat rack train in the railway's red, seen side-on on its gradient.
- ripple: a thin lens of light on the lake (a sprite of its own; it drifts).
- stone: a small two-tone stone with no crack (tiny stones with a dark crack read as specks).
"""
import math
import random

from poster import path, smooth_path

TAU = 2 * math.pi


def _mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


# ------------------------------------------------------------------------------------------------ flag
FLAG_INKS = {
    "noon": dict(red=("#e5463b", "#d22a2a", "#a11f28"), white=("#ffffff", "#f4f0ea", "#d3ccd6"),
                 pole="#ece9e2", pole_sh="#a9a7b2", ball="#e3b444", ball_lit="#f7dc84", foot="#6d6a72"),
    "night": dict(red=("#5e2c4e", "#4a2440", "#341a36"), white=("#a9acdc", "#8a8cc0", "#6a6ca4"),
                  pole="#5a5e98", pole_sh="#2e3264", ball="#8a7a7a", ball_lit="#b8a890", foot="#14163a"),
    "dawn": dict(red=("#ec5c46", "#d0443a", "#a23434"), white=("#fff6ee", "#ffe8d8", "#d9bab8"),
                 pole="#ffe8d8", pole_sh="#b89aa8", ball="#e8a850", ball_lit="#ffd690", foot="#5a4660"),
}


def flag_shape(a, b, F, u):
    """Cloth point (a along the fly, b down from the top, both 0..F) -> offset (dx, dy) at phase u."""
    t = a / F
    th = TAU * (1.1 * t - u) + 0.6 * (b / F)
    amp = F * 0.085 * t ** 0.85
    dy = amp * math.sin(th) + F * 0.035 * t * t
    dx = -F * 0.055 * t + F * 0.028 * t * math.cos(th)
    return dx, dy


def swiss_flag(s, x, yb, h, F, u, mode, wind=1):
    """Pole foot at (x, yb), pole height h, flag side F hoisted at the top, flying toward +x (wind=1)."""
    I = FLAG_INKS[mode]
    top = yb - h
    # pole: white with a shaded right edge, a gilt ball, a small dark foot in the turf
    s.p(path([(x - 1.0, yb + 0.6), (x + 1.0, yb + 0.6), (x + 0.8, top), (x - 0.8, top)]), I["pole"])
    s.p(path([(x + 0.15, yb + 0.6), (x + 1.0, yb + 0.6), (x + 0.8, top), (x + 0.15, top)]), I["pole_sh"])
    s.p(path([(x - 2.4, yb + 1.2), (x + 2.6, yb + 1.2), (x + 1.8, yb - 1.0), (x - 1.6, yb - 1.0)]), I["foot"])
    s.circle(x, top - 1.5, 1.75, I["ball"])
    s.circle(x - 0.45, top - 1.95, 0.85, I["ball_lit"])
    hx, hy = x + 0.9 * wind, top + 0.6

    def P(a, b):
        dx, dy = flag_shape(a, b, F, u)
        return (hx + wind * (a + dx), hy + b + dy)

    def poly(cells):
        """cells: list of (a, b) on the flat cloth -> deformed points."""
        return [P(a, b) for a, b in cells]

    def edge(p, q, n):
        return [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n)]

    # the whole cloth in the base red, then the base white cross
    square = edge((0, 0), (F, 0), 16) + edge((F, 0), (F, F), 8) + edge((F, F), (0, F), 16) + edge((0, F), (0, 0), 8)
    s.p(path(poly(square)), I["red"][1])
    c, hw, hl = F / 2, F * 3 / 32, F * 10 / 32
    cross_pts = [(c - hw, c - hl), (c + hw, c - hl), (c + hw, c - hw), (c + hl, c - hw), (c + hl, c + hw), (c + hw, c + hw),
                 (c + hw, c + hl), (c - hw, c + hl), (c - hw, c + hw), (c - hl, c + hw), (c - hl, c - hw), (c - hw, c - hw)]
    cross = []
    for p, q in zip(cross_pts, cross_pts[1:] + cross_pts[:1]):
        cross += edge(p, q, 4)
    cross_d = path(poly(cross))
    s.p(cross_d, I["white"][1])
    # folds: bands where the travelling wave faces the light (lit) or turns away (shade). The band edges are the
    # lines where cos(theta) = +-0.42, straight in (a, b), so each band is a slanted strip of the flat cloth
    kb = 0.6 / (TAU * 1.1) * F          # how far a band edge leans per unit of b
    edges_ = []
    for kk in range(-2, 4):
        for c0, tone in ((math.acos(0.42), "lit_end"), (TAU - math.acos(0.42), "lit_start"),
                         (math.pi - math.acos(0.42), "sh_start"), (math.pi + math.acos(0.42), "sh_end")):
            a0 = F * (c0 + TAU * kk + TAU * u) / (TAU * 1.1)   # edge at b = 0: a = a0 - kb * b / F
            edges_.append((a0, tone))
    edges_.sort()

    def strip(a0, a1, ink):
        bs = [F * k / 6 for k in range(7)]
        left = [(min(F, max(0.0, a0 - kb * b / F)), b) for b in bs]
        right = [(min(F, max(0.0, a1 - kb * b / F)), b) for b in bs]
        if all(r[0] - l[0] < 0.05 for l, r in zip(left, right)):
            return
        cells = []
        n = 6
        cells += [(left[0][0] + (right[0][0] - left[0][0]) * k / n, 0.0) for k in range(n + 1)]
        cells += right[1:]
        cells += [(right[-1][0] + (left[-1][0] - right[-1][0]) * k / n, F) for k in range(1, n + 1)]
        cells += left[-2:0:-1]
        d = path(poly(cells))
        s.p(d, I["red"][ink])
        cid = s.clip(d)
        s.add(f'<g clip-path="url(#{cid})">')
        s.p(cross_d, I["white"][ink])
        s.add("</g>")

    start = {"lit": None, "sh": None}
    for a0, tone in edges_:
        kind, what = tone.split("_")
        if what == "start":
            start[kind] = a0
        elif start[kind] is not None:
            strip(start[kind], a0, 0 if kind == "lit" else 2)
            start[kind] = None
    # the hoist hem: a thin pale strip where the cloth meets the pole
    s.p(path(poly(edge((0, 0), (0.9, 0), 2) + edge((0.9, 0), (0.9, F), 6) + edge((0.9, F), (0, F), 2) + edge((0, F), (0, 0), 6))),
        I["red"][2])


# ------------------------------------------------------------------------------------------------ smoke
def smoke_ribbon(s, x, y, h, u, col, lit, wind=1, seed=0, light=-1):
    """Chimney top at (x, y); the ribbon rises h and bends downwind. Billows travel up it with u."""
    g = random.Random(seed)
    ph = g.uniform(0, 1)
    n = 22

    def centre(t):
        sway = 1.4 * t * math.sin(TAU * (1.1 * t - u) + ph)
        return (x + wind * (h * 0.75) * t ** 1.45 + sway, y - h * t ** 0.9)

    def width(t):
        w = 1.6 + 7.0 * t ** 1.05
        # two billows climbing the ribbon (round swellings with waists between), so it reads as smoke, not a pipe
        bill = 0.5 + 0.5 * math.sin(TAU * (1.6 * t - u) + ph * 2)
        w *= 0.72 + 0.62 * bill * min(1.0, t * 2.5) + 0.28 * (1 - min(1.0, t * 2.5))
        if t > 0.8:
            w *= 1 - 0.6 * ((t - 0.8) / 0.2) ** 1.3
        return w

    def outline(t0, t1):
        ts = [t0 + (t1 - t0) * k / n for k in range(n + 1)]
        L, R = [], []
        for t in ts:
            cx, cy = centre(t)
            dt = 0.01
            ax, ay = centre(min(1.0, t + dt))
            bx, by = centre(max(0.0, t - dt))
            tx, ty = ax - bx, ay - by
            m = math.hypot(tx, ty) or 1
            nx, ny = -ty / m, tx / m            # left normal of the travel direction
            w = width(t) * 0.5
            L.append((cx + nx * w, cy + ny * w))
            R.append((cx - nx * w, cy - ny * w))
        return L, R

    # stepped fade: the whole ribbon faint, the lower two thirds denser, the base densest (nested, one ink)
    for (t1, op) in ((1.0, 0.3), (0.72, 0.29), (0.42, 0.36)):
        L, R = outline(0.0, t1)
        s.p(smooth_path(L + R[::-1], close=True), col, f'fill-opacity="{op}"')
    if lit:
        # the lit side: a thin strip along the side toward the light
        L, R = outline(0.12, 0.9)
        side = R if light < 0 else L     # R is the upper-left side of a plume bending right
        cl = [centre(0.12 + 0.78 * k / n) for k in range(n + 1)]
        s.p(smooth_path(side + cl[::-1], close=True), lit, 'fill-opacity="0.42"')
    # puffs leaving the tip: round, growing and thinning away as they rise downwind (gone by the end of the loop,
    # so the seam is invisible)
    for k in range(2):
        v = (u + 0.5 * k) % 1.0
        ex, ey = centre(0.95)
        cx_ = ex + wind * (2 + 13 * v)
        cy_ = ey - 2 - 10 * v
        r = 2.2 + 3.2 * v
        op = 0.34 * (1 - v) ** 1.1
        if op > 0.02:
            pts = [(cx_ + r * 1.15 * math.cos(a), cy_ + r * 0.8 * math.sin(a) * (1.1 if math.sin(a) < 0 else 0.85))
                   for a in [TAU * j / 7 + 0.4 for j in range(7)]]
            s.p(smooth_path(pts, close=True), col, f'fill-opacity="{op:.3f}"')


# ------------------------------------------------------------------------------------------------ train
TRAIN_INKS = {
    "noon": dict(red="#c92f29", red_dk="#9b2226", eave="#7a1a22", cream="#f1e4cc", roof="#d4cfc6", roof_lit="#f1ede5",
                 roof_box="#8e8a94", glass="#2e3446", glass_hi="#8592ae", under="#25232b", wheel="#3c3a46",
                 lamp="#fff1c4", door="#b2282a"),
    "night": dict(red="#4c1f36", red_dk="#36172a", eave="#260e20", cream="#5e5478", roof="#3a3d72", roof_lit="#4e528c",
                  roof_box="#22244e", glass="#ffcf6a", glass_hi="#ffe6a6", under="#0b0b20", wheel="#16162e",
                  lamp="#ffe6a6", door="#3e1a2e"),
    "dawn": dict(red="#d4473b", red_dk="#a63334", eave="#80262c", cream="#ffe4cc", roof="#e6c4b4", roof_lit="#ffe8d8",
                 roof_box="#9a7c8a", glass="#3a3050", glass_hi="#c49ab0", under="#2e2232", wheel="#46384e",
                 lamp="#fff1c4", door="#b8363a"),
}


def _car(Lc, I, lead, night, wind=1):
    """One car in local units: x along the track (0..Lc), y up is negative, rail top at y = 0. SVG text."""
    o = []

    def P(d, ink):
        o.append(f'<path d="{d}" fill="{ink}"/>')

    def R(x, y, w, h, ink):
        o.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{ink}"/>')
    # bogies and wheels
    for bx in (7.0, Lc - 7.0):
        P(f"M{bx - 4.6:.2f},-1.2 L{bx + 4.6:.2f},-1.2 L{bx + 3.8:.2f},-3.0 L{bx - 3.8:.2f},-3.0 Z", I["under"])
        for wx in (bx - 2.4, bx + 2.4):
            o.append(f'<circle cx="{wx:.2f}" cy="-1.25" r="1.25" fill="{I["wheel"]}"/>')
    # underframe
    R(1.6, -4.4, Lc - 3.2, 1.6, I["under"])
    # body with rounded upper corners; the lead car's front end is a raked cab
    fr = 2.2 if lead else 1.2
    P(f"M0.7,-4.0 L0.7,-12.6 Q0.7,-14.0 2.1,-14.0 L{Lc - 0.7 - fr:.2f},-14.0 Q{Lc - 0.7:.2f},-14.0 {Lc - 0.5:.2f},-{14.0 - fr:.2f} "
      f"L{Lc - 0.5:.2f},-4.0 Z", I["red"])
    R(0.7, -5.6, Lc - 1.2, 1.6, I["red_dk"])            # skirt
    R(0.7, -13.2, Lc - 1.2, 0.8, I["eave"])             # shadow under the roof
    R(0.7, -7.3, Lc - 1.2, 0.8, I["cream"])             # the cream line under the windows
    # doors near both ends, a little darker, each with a small window
    for dx in (3.0, Lc - 6.4):
        R(dx, -12.2, 3.0, 7.9, I["door"])
        R(dx + 0.6, -11.6, 1.8, 2.8, I["glass"])
    # windows: equal bays between the doors, each a glass pane with a pale reflection (night: lit, warm)
    nw = 5
    x0, x1 = 7.6, Lc - 8.0
    bay = (x1 - x0) / nw
    for k in range(nw):
        wx = x0 + k * bay + 0.5
        ww = bay - 1.0
        R(wx, -12.0, ww, 3.9, I["glass"])
        if not night:
            P(f"M{wx:.2f},-12.0 L{wx + ww * 0.45:.2f},-12.0 L{wx:.2f},-9.6 Z", I["glass_hi"])
        else:
            R(wx, -12.0, ww, 1.0, I["glass_hi"])
    # roof: pale with a lit run toward the light, equipment boxes
    P(f"M1.2,-14.0 Q1.6,-15.6 3.4,-15.8 L{Lc - 3.4:.2f},-15.8 Q{Lc - 1.6:.2f},-15.6 {Lc - 1.2:.2f},-14.0 Z", I["roof"])
    P(f"M1.2,-14.0 Q1.6,-15.6 3.4,-15.8 L{Lc * 0.55:.2f},-15.8 L{Lc * 0.55:.2f},-15.1 L3.6,-15.0 Z", I["roof_lit"])
    R(Lc * 0.3, -16.9, 6.0, 1.2, I["roof_box"])
    if lead:
        # cab: windscreen and a headlamp at the front end; a folded pantograph on the roof
        P(f"M{Lc - 4.6:.2f},-12.2 L{Lc - 1.0:.2f},-12.2 L{Lc - 0.6:.2f},-9.0 L{Lc - 4.6:.2f},-9.0 Z", I["glass"])
        o.append(f'<circle cx="{Lc - 1.6:.2f}" cy="-6.2" r="0.9" fill="{I["lamp"]}"/>')
        px = Lc * 0.66
        P(f"M{px - 5:.2f},-16.0 L{px + 1:.2f},-19.2 L{px + 5:.2f},-19.2 L{px + 5:.2f},-18.4 L{px + 1.3:.2f},-18.4 "
          f"L{px - 4.0:.2f},-15.8 Z", I["under"])
        R(px + 2.2, -16.9, 1.0, 1.0, I["under"])
    else:
        o.append(f'<circle cx="1.6" cy="-6.2" r="0.75" fill="{I["red_dk"]}"/>')
    return "".join(o)


def gornergrat_train(s, rail_x, rail_y, slope, mode, Lc=42.0, gap=2.6):
    """The train with its rear car's rear end at rail point (rail_x, rail_y), climbing at dy/dx = -slope
    (to the right). Two cars: rear, then the lead car with cab and pantograph."""
    I = TRAIN_INKS[mode]
    night = mode == "night"
    ang = math.degrees(math.atan2(-slope, 1.0))
    body = (_car(Lc, I, False, night) + f'<g transform="translate({Lc + gap:.2f},0)">' + _car(Lc, I, True, night) + "</g>"
            + f'<rect x="{Lc - 0.6:.2f}" y="-6.4" width="{gap + 1.2:.2f}" height="1.1" fill="{I["under"]}"/>')
    s.add(f'<g transform="translate({rail_x:.2f},{rail_y:.2f}) rotate({ang:.3f})">{body}</g>')


def train_length(Lc=42.0, gap=2.6):
    return 2 * Lc + gap


# ------------------------------------------------------------------------------------------------ water
def ripple(s, x, y, L, th, ink, op):
    """A thin lens of light lying on the water, centred at (x, y)."""
    s.p(f"M{x - L / 2:.2f},{y:.2f} Q{x - L * 0.1:.2f},{y - th:.2f} {x + L / 2:.2f},{y:.2f} "
        f"Q{x + L * 0.15:.2f},{y + th * 0.75:.2f} {x - L / 2:.2f},{y:.2f} Z", ink, f'fill-opacity="{op}"')


# ------------------------------------------------------------------------------------------------ stones
def np_interp(x, pts):
    """y on the polyline pts (sorted by x) at x, held flat past its ends."""
    if x <= pts[0][0]:
        return pts[0][1]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        if ax <= x <= bx:
            return ay + (by - ay) * (x - ax) / max(1e-6, bx - ax)
    return pts[-1][1]


def stone(s, x, y, w, I, seed, light=-1, ground=None, flat=1.0):
    """A small stone seated at (x, y): a shade body, a lit top facet, an optional short contact shadow in the
    ground's own shade (never black). flat < 1 lowers it (a slab rather than a block)."""
    g = random.Random(seed)
    hgt = w * g.uniform(0.42, 0.62) * flat
    if ground:
        s.p(smooth_path([(x - w * 0.55, y + 0.6), (x, y - hgt * 0.1), (x + w * 0.6, y + 0.4), (x, y + hgt * 0.22)]), ground)
    body = [(x - w / 2, y), (x - w * 0.36, y - hgt * 0.8), (x + w * 0.08, y - hgt), (x + w * 0.46, y - hgt * 0.55), (x + w / 2, y)]
    s.p(path(body), I["shade"])
    lx = 1 if light > 0 else 0.3
    s.p(path([(x - w * 0.36, y - hgt * 0.8), (x + w * 0.08, y - hgt), (x + w * 0.46 * lx, y - hgt * 0.5),
              (x - w * 0.1, y - hgt * 0.34)]), I["lit"])
