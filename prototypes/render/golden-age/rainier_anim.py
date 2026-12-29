"""Rainier rebuild (art/golden-age-rainier): the life cluster and the moving details, in the Matterhorn's language.

Every animated function takes a phase u in [0, 1), periodic, so frame i of n is u = i / n; u = 0 is the still.
Flat inks, crisp edges, no blur (STYLE.md).

- us_flag: a US flag (7 stripes, plain blue canton) waving from a slender pole; the wave and the lit / shaded fold
  bands are copied from matterhorn_anim.flag_shape / swiss_flag, stretched to a 1.9:1 cloth.
- lodge: a rustic national-park lodge in the Paradise Inn manner (steep dark-green shingled roof with dormers,
  cedar walls on a stone footing, a stone chimney).
- cabin: a small log cabin.
- park_bus: a 1930s park tour bus (long hood, roll-back canvas top), dark green with a cream band, side-on.
- beargrass: a tussock of wiry leaves with a tall stalk ending in a white club of flowers.
"""
import math
import random

from poster import path, smooth_path
import matterhorn_anim as MA

TAU = 2 * math.pi
mix = MA._mix


# ------------------------------------------------------------------------------------------------ flag
FLAG_INKS = {
    "noon": dict(red=("#d8463e", "#c0303a", "#8e2230"), white=("#ffffff", "#f2eee8", "#cfc8d4"),
                 blue=("#3a4f96", "#2c3d7c", "#1f2c5c"),
                 pole="#ece9e2", pole_sh="#a9a7b2", ball="#e3b444", ball_lit="#f7dc84", foot="#4a4030"),
    "night": dict(red=("#5e2c4e", "#4a2440", "#341a36"), white=("#a9acdc", "#8a8cc0", "#6a6ca4"),
                  blue=("#262a62", "#1c2054", "#141640"),
                  pole="#5a5e98", pole_sh="#2e3264", ball="#8a7a7a", ball_lit="#b8a890", foot="#14163a"),
    "dawn": dict(red=("#e85a4a", "#cc4440", "#9a3036"), white=("#fff6ee", "#ffe8d8", "#d9bab8"),
                 blue=("#4a4c96", "#3a3c80", "#2a2c62"),
                 pole="#ffe8d8", pole_sh="#b89aa8", ball="#e8a850", ball_lit="#ffd690", foot="#5a4660"),
}


def flag_shape(a, b, Fw, Fh, u):
    """Cloth point (a along the fly 0..Fw, b down from the top 0..Fh) -> offset (dx, dy) at phase u
    (matterhorn_anim.flag_shape with the fly and the drop scaled separately)."""
    t = a / Fw
    th = TAU * (1.1 * t - u) + 0.6 * (b / Fh)
    F = (Fw + Fh) * 0.5
    amp = F * 0.085 * t ** 0.85
    dy = amp * math.sin(th) + F * 0.035 * t * t
    dx = -Fw * 0.05 * t + Fw * 0.024 * t * math.cos(th)
    return dx, dy


def us_flag(s, x, yb, h, Fw, Fh, u, mode, wind=1):
    """Pole foot at (x, yb), pole height h, cloth Fw x Fh hoisted at the top, flying toward +x (wind=1)."""
    I = FLAG_INKS[mode]
    top = yb - h
    s.p(path([(x - 0.9, yb + 0.6), (x + 0.9, yb + 0.6), (x + 0.7, top), (x - 0.7, top)]), I["pole"])
    s.p(path([(x + 0.1, yb + 0.6), (x + 0.9, yb + 0.6), (x + 0.7, top), (x + 0.1, top)]), I["pole_sh"])
    s.p(path([(x - 2.2, yb + 1.2), (x + 2.4, yb + 1.2), (x + 1.6, yb - 0.9), (x - 1.4, yb - 0.9)]), I["foot"])
    s.circle(x, top - 1.4, 1.6, I["ball"])
    s.circle(x - 0.4, top - 1.8, 0.8, I["ball_lit"])
    hx, hy = x + 0.8 * wind, top + 0.6

    def P(a, b):
        dx, dy = flag_shape(a, b, Fw, Fh, u)
        return (hx + wind * (a + dx), hy + b + dy)

    def edge(p, q, n):
        return [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n)]

    def rect_cells(a0, b0, a1, b1, na=12):
        return edge((a0, b0), (a1, b0), na) + edge((a1, b0), (a1, b1), 3) + edge((a1, b1), (a0, b1), na) + \
            edge((a0, b1), (a0, b0), 3)

    def cloth(tone):
        """The whole cloth in one tone set (0 lit, 1 base, 2 shade): red, three white stripes, blue canton."""
        out = [(path([P(a, b) for a, b in rect_cells(0, 0, Fw, Fh, 16)]), I["red"][tone])]
        sh = Fh / 7.0
        for k in (1, 3, 5):
            out.append((path([P(a, b) for a, b in rect_cells(0, k * sh, Fw, (k + 1) * sh, 16)]), I["white"][tone]))
        out.append((path([P(a, b) for a, b in rect_cells(0, 0, Fw * 0.42, sh * 4, 7)]), I["blue"][tone]))
        return out

    for d, ink in cloth(1):
        s.p(d, ink)
    # fold bands where the travelling wave faces the light (lit) or turns away (shade), as in swiss_flag
    kb = 0.6 / (TAU * 1.1) * Fw
    edges_ = []
    for kk in range(-2, 4):
        for c0, tone in ((math.acos(0.42), "lit_end"), (TAU - math.acos(0.42), "lit_start"),
                         (math.pi - math.acos(0.42), "sh_start"), (math.pi + math.acos(0.42), "sh_end")):
            a0 = Fw * (c0 + TAU * kk + TAU * u) / (TAU * 1.1)
            edges_.append((a0, tone))
    edges_.sort()

    def strip(a0, a1, tone):
        bs = [Fh * k / 6 for k in range(7)]
        left = [(min(Fw, max(0.0, a0 - kb * b / Fh)), b) for b in bs]
        right = [(min(Fw, max(0.0, a1 - kb * b / Fh)), b) for b in bs]
        if all(r[0] - l[0] < 0.05 for l, r in zip(left, right)):
            return
        n = 6
        cells = [(left[0][0] + (right[0][0] - left[0][0]) * k / n, 0.0) for k in range(n + 1)]
        cells += right[1:]
        cells += [(right[-1][0] + (left[-1][0] - right[-1][0]) * k / n, Fh) for k in range(1, n + 1)]
        cells += left[-2:0:-1]
        d = path([P(a, b) for a, b in cells])
        cid = s.clip(d)
        s.add(f'<g clip-path="url(#{cid})">')
        for dd, ink in cloth(tone):
            s.p(dd, ink)
        s.add("</g>")

    start = {"lit": None, "sh": None}
    for a0, tone in edges_:
        kind, what = tone.split("_")
        if what == "start":
            start[kind] = a0
        elif start[kind] is not None:
            strip(start[kind], a0, 0 if kind == "lit" else 2)
            start[kind] = None
    s.p(path([P(a, b) for a, b in rect_cells(0, 0, 0.8, Fh, 2)]), I["white"][2])


# ------------------------------------------------------------------------------------------------ buildings
def lodge(s, x, y, w, I, night=False, lights=None):
    """Paradise-Inn-manner lodge, seen from the front-right: its long front (x .. x + w) on the ground line y, the
    east gable end to the right. Returns the chimney top (for the smoke)."""
    d = w * 0.30                  # gable end width (foreshortened)
    wh = w * 0.15                 # wall height
    rh = w * 0.36                 # roof rise (steep)
    ey = y - wh                   # eave line
    ov = w * 0.03
    rx0, rx1 = x + d * 0.5, x + w + d * 0.5      # ridge ends
    ry = ey - rh
    # stone footing, cedar walls: front in mid, gable end lit (sun from the right)
    s.p(path([(x, y), (x + w, y), (x + w, ey), (x, ey)]), I["wall"])
    s.p(path([(x + w, y), (x + w + d, y - 1.0), (x + w + d, ey - 0.6), (rx1, ry + 1.5), (x + w, ey)]), I["wall_lit"])
    s.p(path([(x - 0.4, y + 0.6), (x + w, y + 0.6), (x + w, y - wh * 0.28), (x - 0.4, y - wh * 0.28)]), I["stone"])
    s.p(path([(x + w, y + 0.6), (x + w + d, y - 0.4), (x + w + d, y - 1.0 - wh * 0.28), (x + w, y - wh * 0.28)]),
        I["stone_lit"])
    # the timber framing of the gable end: one beam across under the apex
    s.p(path([(x + w + d * 0.18, ey - rh * 0.42), (x + w + d * 0.82, ey - rh * 0.42 - 0.4),
              (x + w + d * 0.82, ey - rh * 0.42 + 1.1), (x + w + d * 0.18, ey - rh * 0.42 + 1.5)]), I["wall"])
    # windows on the front: a row of small paired panes, an entrance under a porch roof in the middle
    win = []
    n = 6
    for k in range(n):
        wx = x + w * (0.08 + 0.84 * k / (n - 1)) - 1.4
        if abs(k - (n - 1) / 2) < 0.6:
            continue
        win.append((wx, ey + wh * 0.22, 2.8, wh * 0.34))
    win.append((x + w + d * 0.4, ey - rh * 0.25, 2.6, rh * 0.16))     # gable window
    for (wx, wy, ww, wh_) in win:
        s.rect(wx, wy, ww, wh_, I["glass"])
        if lights is not None and night:
            lights.append((wx + 0.3, wy + 0.3, ww - 0.6, wh_ - 0.6))
    ex = x + w * 0.5
    s.rect(ex - 2.4, y - wh * 0.62, 4.8, wh * 0.62, I["glass"])
    if lights is not None and night:
        lights.append((ex - 1.8, y - wh * 0.55, 3.6, wh * 0.55))
    s.p(path([(ex - 6, y - wh * 0.62), (ex + 6, y - wh * 0.62), (ex + 4.5, y - wh * 0.9), (ex - 4.5, y - wh * 0.9)]),
        I["roof_sh"])
    # the long roof slope: dark green shingles, a lit band along the ridge, a shaded eave band
    roof = [(x - ov, ey + 0.8), (x + w + ov * 0.5, ey + 0.8), (rx1, ry), (rx0 - ov, ry)]
    s.p(path(roof), I["roof"])
    s.p(path([(rx0 - ov, ry), (rx1, ry), (rx1 - rh * 0.1, ry + rh * 0.2), (rx0 - ov + rh * 0.06, ry + rh * 0.2)]),
        I["roof_lit"])
    s.p(path([(x - ov, ey + 0.8), (x + w + ov * 0.5, ey + 0.8), (x + w + ov * 0.5 - 0.6, ey - 1.2), (x - ov + 0.4, ey - 1.2)]),
        I["roof_sh"])
    # the gable's verge (a thin roof edge along the right slope)
    s.p(path([(x + w + ov * 0.5, ey + 0.8), (rx1, ry - 0.6), (rx1 + 1.6, ry + 0.4), (x + w + d + 1.4, ey + 0.4)]),
        I["roof_sh"])
    # dormers: small gabled windows standing on the slope
    for k, f in enumerate((0.2, 0.47, 0.74)):
        bx = x + w * f + d * 0.22
        by = ey - rh * 0.40
        dw, dh = w * 0.075, rh * 0.26
        s.p(path([(bx - dw / 2, by + dh * 0.5), (bx + dw / 2, by + dh * 0.5), (bx + dw / 2, by - dh * 0.25),
                  (bx - dw / 2, by - dh * 0.25)]), I["wall_lit"])
        s.rect(bx - dw * 0.26, by - dh * 0.12, dw * 0.52, dh * 0.5, I["glass"])
        if lights is not None and night and k != 1:
            lights.append((bx - dw * 0.2, by - dh * 0.06, dw * 0.4, dh * 0.4))
        s.p(path([(bx - dw * 0.72, by - dh * 0.18), (bx, by - dh * 0.95), (bx + dw * 0.72, by - dh * 0.18)]), I["roof"])
        s.p(path([(bx, by - dh * 0.95), (bx + dw * 0.72, by - dh * 0.18), (bx + dw * 0.4, by - dh * 0.2)]), I["roof_lit"])
    # stone chimney at the left end, rising through the slope above the ridge
    cx_ = x + w * 0.12
    cw = w * 0.085                 # a stout fieldstone chimney, standing a little above the ridge
    ctop = ry - rh * 0.1
    s.p(path([(cx_ - cw / 2, ey - rh * 0.25), (cx_ + cw / 2, ey - rh * 0.25), (cx_ + cw / 2, ctop), (cx_ - cw / 2, ctop)]),
        I["stone"])
    s.p(path([(cx_ + cw * 0.05, ey - rh * 0.25), (cx_ + cw / 2, ey - rh * 0.25), (cx_ + cw / 2, ctop),
              (cx_ + cw * 0.05, ctop)]), I["stone_lit"])
    s.p(path([(cx_ - cw * 0.65, ctop + 0.4), (cx_ + cw * 0.65, ctop + 0.4), (cx_ + cw * 0.65, ctop - 1.4),
              (cx_ - cw * 0.65, ctop - 1.4)]), I["stone_dk"])
    return (cx_, ctop - 1.4)


def cabin(s, x, y, w, I, night=False, lights=None, flip=False):
    """A small log cabin: front x .. x + w on ground y, gable end to the right, shake roof, one window, a door."""
    d = w * 0.42
    wh = w * 0.34
    rh = w * 0.38
    ey = y - wh
    ov = w * 0.06
    rx0, rx1 = x + d * 0.5, x + w + d * 0.5
    ry = ey - rh
    s.p(path([(x, y), (x + w, y), (x + w, ey), (x, ey)]), I["log"])
    s.p(path([(x + w, y), (x + w + d, y - 0.8), (x + w + d, ey - 0.4), (rx1, ry + 1), (x + w, ey)]), I["log_lit"])
    s.p(path([(x, ey + wh * 0.48), (x + w, ey + wh * 0.48), (x + w, ey + wh * 0.48 + 0.9), (x, ey + wh * 0.48 + 0.9)]),
        I["log_dk"])
    s.rect(x + w * 0.2, ey + wh * 0.2, w * 0.2, wh * 0.36, I["glass"])
    s.rect(x + w * 0.6, ey + wh * 0.26, w * 0.18, wh * 0.74, I["door"])
    if lights is not None and night:
        lights.append((x + w * 0.2 + 0.3, ey + wh * 0.2 + 0.3, w * 0.2 - 0.6, wh * 0.36 - 0.6))
    s.p(path([(x - ov, ey + 0.6), (x + w + ov * 0.5, ey + 0.6), (rx1, ry), (rx0 - ov, ry)]), I["shake"])
    s.p(path([(rx0 - ov, ry), (rx1, ry), (rx1 - rh * 0.12, ry + rh * 0.24), (rx0 - ov + rh * 0.08, ry + rh * 0.24)]),
        I["shake_lit"])
    s.p(path([(x + w + ov * 0.5, ey + 0.6), (rx1, ry - 0.5), (rx1 + 1.2, ry + 0.3), (x + w + d + 1.0, ey + 0.3)]),
        I["shake_sh"])
    # a short stone chimney on the gable end
    s.p(path([(x + w + d * 0.62, ey + 0.2), (x + w + d * 0.9, ey + 0.2), (x + w + d * 0.9, ry + rh * 0.1),
              (x + w + d * 0.62, ry + rh * 0.1)]), I["stone"])


# ------------------------------------------------------------------------------------------------ bus
BUS_INKS = {
    "noon": dict(body="#2f5a3e", body_dk="#1f3f2c", band="#efe2c2", top="#d9cfb4", top_lit="#f1e9d4", top_sh="#a99f88",
                 glass="#26303a", glass_hi="#7f93a4", fender="#1c2026", wheel="#22242a", hub="#cfc6b0",
                 grille="#b9b2a2", lamp="#fff1c4", pillar="#efe2c2"),
    "night": dict(body="#16283a", body_dk="#0e1a2a", band="#5e5c88", top="#3e4072", top_lit="#545890", top_sh="#262850",
                  glass="#ffcf6a", glass_hi="#ffe6a6", fender="#0a0b1c", wheel="#0e0f22", hub="#4a4c80",
                  grille="#3a3c6a", lamp="#ffe6a6", pillar="#4a4a7a"),
    "dawn": dict(body="#3a5a4a", body_dk="#28403a", band="#ffe2c8", top="#e8cdbc", top_lit="#ffe8d8", top_sh="#b89aa0",
                 glass="#3a3050", glass_hi="#c49ab0", fender="#2a2230", wheel="#2e2834", hub="#e0c4b4",
                 grille="#c8aaa0", lamp="#fff1c4", pillar="#ffe2c8"),
}
BUS_LEN = 46.0
BUS_H = 17.0
BUS_K = 1.6


def park_bus(s, x, y, mode, k=BUS_K):
    """The bus with its rear end at x and its wheels on the road at y, driving right (+x), drawn k times its
    nominal size (aesthetics over realism: big enough to read beside the lodge)."""
    s.add(f'<g transform="translate({x:.2f},{y:.2f}) scale({k}) translate({-x:.2f},{-y:.2f})">')
    _bus(s, x, y, mode)
    s.add("</g>")


def _bus(s, x, y, mode):
    I = BUS_INKS[mode]
    L = BUS_LEN
    night = mode == "night"

    def P(pts, ink):
        s.p(path([(x + a, y + b) for a, b in pts]), ink)

    def R(a, b, w, h, ink):
        s.rect(x + a, y + b, w, h, ink)
    hood0 = L - 11.0           # the hood starts here (the cab's front)
    # body: the passenger box (rounded rear), the cab, the long hood sloping to the grille
    P([(0.6, -3.2), (0.0, -7.0), (0.4, -11.4), (1.6, -12.4), (hood0, -12.4), (hood0 + 0.6, -8.6), (L - 1.2, -8.2),
       (L - 0.3, -7.2), (L, -3.4), (L - 1.4, -3.0)], I["body"])
    P([(0.6, -3.2), (L - 1.4, -3.0), (L, -3.4), (L - 0.2, -4.6), (0.3, -4.8)], I["body_dk"])
    # the cream belt band under the windows, running onto the hood
    P([(0.2, -7.4), (hood0 + 0.4, -7.4), (L - 0.9, -6.9), (L - 0.7, -6.0), (hood0 + 0.4, -6.3), (0.2, -6.3)], I["band"])
    # open window bays with cream pillars (night: lit), the windscreen
    nb = 5
    for k in range(nb):
        wx = 2.2 + k * (hood0 - 3.0) / nb
        ww = (hood0 - 3.0) / nb - 1.0
        R(wx, -11.6, ww, 3.8, I["glass"])
        if not night:
            P([(wx, -11.6), (wx + ww * 0.45, -11.6), (wx, -9.4)], I["glass_hi"])
    P([(hood0 - 0.2, -11.8), (hood0 + 0.3, -11.8), (hood0 + 1.3, -8.6), (hood0 + 0.2, -8.6)], I["glass"])
    # the roll-back canvas top: pale, a lit run toward the sun, a shaded rear roll
    P([(0.8, -12.4), (1.6, -14.6), (3.2, -15.2), (hood0 - 1.0, -15.2), (hood0 + 0.4, -14.2), (hood0 + 0.2, -12.4)], I["top"])
    P([(L * 0.35, -15.2), (hood0 - 1.0, -15.2), (hood0 + 0.4, -14.2), (L * 0.35, -14.4)], I["top_lit"])
    P([(0.8, -12.4), (1.6, -14.6), (3.0, -14.9), (2.6, -12.4)], I["top_sh"])
    # grille and headlamp, a front bumper
    P([(L - 1.0, -7.8), (L - 0.2, -7.0), (L + 0.2, -3.6), (L - 0.8, -3.6)], I["grille"])
    s.circle(x + L - 1.2, y - 8.6, 1.1, I["lamp"])
    R(L - 2.0, -3.4, 3.0, 1.0, I["fender"])
    # fenders over the wheels and the wheels (dark tyre, pale hub)
    for wx, r in ((7.0, 2.7), (L - 7.0, 2.7)):
        P([(wx - r * 1.5, -3.0), (wx - r * 1.1, -5.6), (wx, -6.3), (wx + r * 1.1, -5.6), (wx + r * 1.5, -3.0)], I["fender"])
        s.circle(x + wx, y - r + 0.2, r, I["wheel"])
        s.circle(x + wx, y - r + 0.2, r * 0.42, I["hub"])
    if night:
        # the headlamp's beam as a faint flat wedge on the road ahead
        s.p(path([(x + a, y + b) for a, b in [(L + 0.2, -8.0), (L + 8.0, -5.6), (L + 8.0, -3.4), (L + 0.2, -6.4)]]),
            I["lamp"], 'fill-opacity="0.14"')


def bus_probe(s, x0, x1, y):
    """The bus's whole swept band (rear end from x0 to x1): one solid magenta polygon, full height + 2."""
    s.p(path([(x0 - 1, y + 2), (x1 + BUS_LEN * BUS_K + 2, y + 2), (x1 + BUS_LEN * BUS_K + 2, y - BUS_H * BUS_K - 2), (x0 - 1, y - BUS_H * BUS_K - 2)]),
        "#ff00ff")


# ------------------------------------------------------------------------------------------------ plants
def beargrass(s, x, y, h, I, seed, light=1):
    """A beargrass tussock (wiry arching leaves) with one or two tall stalks, each ending in a white club of
    flowers (lit side, shade side and a creamy tip)."""
    g = random.Random(seed)
    n = g.randint(6, 9)
    for k in range(n):
        a = -1 + 2 * k / (n - 1)
        L = h * g.uniform(0.25, 0.38)
        tipx, tipy = x + a * L * 0.9, y - L * (1 - abs(a) * 0.55)
        ink = I["leaf"] if a * light > 0 else I["leaf2"]
        s.p(path([(x - 1.2 + a * 1.5, y), (x + a * L * 0.45, y - L * 0.75), (tipx, tipy), (x + a * L * 0.5 + 0.8, y - L * 0.6),
                  (x + 1.2 + a * 1.5, y)]), ink)
    for j in range(g.randint(1, 2)):
        sx = x + g.uniform(-0.12, 0.12) * h
        hh = h * g.uniform(0.75, 1.0)
        bend = g.uniform(-0.06, 0.06) * hh
        top = (sx + bend, y - hh)
        s.p(path([(sx - 0.7, y - h * 0.1), (top[0] - 0.5, top[1] + hh * 0.2), (top[0] + 0.5, top[1] + hh * 0.2),
                  (sx + 0.7, y - h * 0.1)]), I["stem"])
        # the raceme: a tapering white torch, broad at its foot, rounded at the tip, its edge stepped by floret
        # bumps (two tones split down the middle and a creamy cap)
        cw, ch = hh * 0.095, hh * 0.3
        cx, cyb = top[0], top[1] + ch * 0.82
        L_, R_ = [], []
        nb = 7
        for i in range(nb + 1):
            f = i / nb                                    # 0 foot -> 1 tip
            body = math.sin(math.pi * (0.18 + 0.72 * f)) ** 0.7     # a club: swelling above its foot, rounding off
            wv = cw * body * (1.0 if i % 2 == 0 else 0.84) + cw * 0.1
            yy = cyb - ch * f
            L_.append((cx - wv, yy))
            R_.append((cx + wv, yy))
        tipp = (cx, cyb - ch * 1.06)
        s.p(path(L_ + [tipp] + R_[::-1]), I["white"])
        side = L_ if light > 0 else R_
        s.p(path([(cx, cyb)] + side + [tipp]), I["shade"])
        s.p(path([L_[-2], tipp, R_[-2], (cx, cyb - ch * 0.7)]), I["tip"])


# ------------------------------------------------------------------------------------------------ boardwalk
def deck(s, pts, w0, w1, I):
    """The lakeside boardwalk as a flat deck (the Matterhorn's path language): a shaded side edge, the deck in one lit
    tone with a mid band along its far edge, and a few joints across it, spaced wider toward the viewer (never a
    ladder of slats). pts run far -> near; the width grows from w0 to w1."""
    n = len(pts)
    L, R, W = [], [], []
    for i, (px_, py_) in enumerate(pts):
        t = i / max(1, n - 1)
        w = w0 + (w1 - w0) * t
        qx, qy = pts[min(n - 1, i + 1)]
        rx, ry = pts[max(0, i - 1)]
        dx, dy = qx - rx, qy - ry
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        L.append((px_ + nx * w / 2, py_ + ny * w / 2))
        R.append((px_ - nx * w / 2, py_ - ny * w / 2))
        W.append(w)
    th = [max(3.0, w * 0.16) for w in W]
    s.p(path([(x, y + th[i] * 1.6) for i, (x, y) in enumerate(L)] + [(x, y + th[i] * 1.6) for i, (x, y) in list(enumerate(R))[::-1]]),
        I["deep"])
    s.p(path(L + R[::-1]), I["lit"])
    # the far edge's band (the deck's upper boards in the mid tone)
    far = [(a[0] + (b[0] - a[0]) * 0.22, a[1] + (b[1] - a[1]) * 0.22) for a, b in zip(R, L)]
    upper = R if sum(y for _, y in R) < sum(y for _, y in L) else L
    lower_frac = [(a[0] + (b[0] - a[0]) * 0.22, a[1] + (b[1] - a[1]) * 0.22) for a, b in zip(upper, (L if upper is R else R))]
    s.p(path(upper + lower_frac[::-1]), I["mid"])
    # joints: a thin gap line across the deck every ~1.2 deck widths
    tot = [0.0]
    for a, b in zip(pts, pts[1:]):
        tot.append(tot[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    d = 6.0
    while d < tot[-1] - 4:
        i = max(0, min(n - 2, next(k for k in range(n - 1) if tot[k + 1] >= d)))
        v = (d - tot[i]) / max(1e-6, tot[i + 1] - tot[i])
        a1 = (L[i][0] + (L[i + 1][0] - L[i][0]) * v, L[i][1] + (L[i + 1][1] - L[i][1]) * v)
        a2 = (R[i][0] + (R[i + 1][0] - R[i][0]) * v, R[i][1] + (R[i + 1][1] - R[i][1]) * v)
        w = W[i] + (W[i + 1] - W[i]) * v
        ux, uy = (pts[i + 1][0] - pts[i][0]), (pts[i + 1][1] - pts[i][1])
        m = math.hypot(ux, uy) or 1
        ux, uy = ux / m, uy / m
        g_ = max(1.2, w * 0.03)
        s.p(path([a1, a2, (a2[0] + ux * g_, a2[1] + uy * g_), (a1[0] + ux * g_, a1[1] + uy * g_)]), I["gap"])
        d += max(10.0, w * 0.55)
