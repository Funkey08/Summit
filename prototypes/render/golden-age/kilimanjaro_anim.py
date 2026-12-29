"""Kilimanjaro rebuild (art/golden-age-kilimanjaro): the moving details, each periodic in its phase u (u = 0 is the
still). Flat inks, crisp edges, no blur.

- tz_flag: the Tanzanian flag (green upper-left triangle, blue lower-right triangle, a black diagonal band with
  yellow edges from the lower hoist to the upper fly) waving from a white pole; the cloth carries travelling folds as
  crisp lit / base / shade strips (the Matterhorn flag's method, matterhorn_anim.swiss_flag).
- dala_dala: a Moshi minibus seen side-on, driving right (white body, one coloured band, dark windows, roof rack).
- dala_probe: the whole swept band of the minibus as one magenta polygon (the export's PROBE).
"""
import math

from poster import path
from matterhorn_anim import flag_shape

TAU = 2 * math.pi

FLAG_INKS = {
    "noon": dict(green=("#3cc455", "#1eb53a", "#178a2e"), blue=("#33b6ea", "#00a3dd", "#0a7aa8"),
                 black=("#2a2a2e", "#141416", "#060608"), yellow=("#ffe04a", "#fcd116", "#c9a512"),
                 pole="#ece9e2", pole_sh="#a9a7b2", ball="#e3b444", ball_lit="#f7dc84", foot="#6d5a40"),
    "night": dict(green=("#24405a", "#1c3450", "#142640"), blue=("#22386a", "#1a2c5c", "#12204a"),
                  black=("#0e0e24", "#0a0a1c", "#060614"), yellow=("#4c4a68", "#3e3c5c", "#2e2c4a"),
                  pole="#5a5e98", pole_sh="#2e3264", ball="#6a6070", ball_lit="#8a8090", foot="#14163a"),
}
FLAG_INKS["dawn"] = FLAG_INKS["dusk"] = FLAG_INKS["noon"]


def tz_flag(s, x, yb, h, F, u, mode, wind=1):
    """Pole foot at (x, yb), pole height h; the cloth is F long (fly) and 2F/3 high, flying toward +x."""
    I = FLAG_INKS[mode]
    Fh = F * 2 / 3
    top = yb - h
    s.p(path([(x - 1.0, yb + 0.6), (x + 1.0, yb + 0.6), (x + 0.8, top), (x - 0.8, top)]), I["pole"])
    s.p(path([(x + 0.15, yb + 0.6), (x + 1.0, yb + 0.6), (x + 0.8, top), (x + 0.15, top)]), I["pole_sh"])
    s.p(path([(x - 2.4, yb + 1.2), (x + 2.6, yb + 1.2), (x + 1.8, yb - 1.0), (x - 1.6, yb - 1.0)]), I["foot"])
    s.circle(x, top - 1.5, 1.6, I["ball"])
    s.circle(x - 0.4, top - 1.9, 0.8, I["ball_lit"])
    hx, hy = x + 0.9 * wind, top + 0.6

    def P(a, b):
        dx, dy = flag_shape(min(max(a, 0.0), F), b, F, u)   # (band corners overshoot the cloth: clamp the wave)
        return (hx + wind * (a + dx), hy + b + dy)

    def edge(p, q, n):
        return [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n)]

    def poly(pts, n=6):
        out = []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            out += edge(p, q, n)
        return path([P(a, b) for a, b in out])

    # the diagonal band: from the lower hoist corner to the upper fly corner; yellow edges then black core
    # (official: band 1/4 of the height wide across, yellow fimbriation 1/16 each side)
    L = math.hypot(F, Fh)
    nx, ny = Fh / L, F / L            # unit normal of the diagonal (the band is symmetric about it)
    band = Fh * 0.2 * L / F
    yel = band * 0.25

    def offset_band(w):
        # the parallelogram |dist to the diagonal| <= w/2, clipped by the cloth via its clip group
        a0, b0 = (0, Fh), (F, 0)
        ox, oy = -nx * w / 2, -ny * w / 2
        ex, ey = (b0[0] - a0[0]) * 0.3, (b0[1] - a0[1]) * 0.3
        return [(a0[0] - ex + ox, a0[1] - ey + oy), (b0[0] + ex + ox, b0[1] + ey + oy),
                (b0[0] + ex - ox, b0[1] + ey - oy), (a0[0] - ex - ox, a0[1] - ey - oy)]

    cloth = [(0, 0), (F, 0), (F, Fh), (0, Fh)]
    regions = [([(0, 0), (F, 0), (0, Fh)], "green"), ([(F, 0), (F, Fh), (0, Fh)], "blue"),
               (offset_band(band + 2 * yel), "yellow"), (offset_band(band), "black")]
    cloth_d = poly(cloth, 10)
    cid = s.clip(cloth_d)

    def paint(tone):
        s.add(f'<g clip-path="url(#{cid})">')
        for pts, ink in regions:
            s.p(poly(pts, 10), I[ink][tone])
        s.add("</g>")
    paint(1)
    # folds: strips of the flat cloth where the travelling wave faces the light (lit) or turns away (shade)
    kb = 0.6 / (TAU * 1.1) * F
    edges_ = []
    for kk in range(-2, 4):
        for c0, tone in ((math.acos(0.42), "lit_end"), (TAU - math.acos(0.42), "lit_start"),
                         (math.pi - math.acos(0.42), "sh_start"), (math.pi + math.acos(0.42), "sh_end")):
            edges_.append((F * (c0 + TAU * kk + TAU * u) / (TAU * 1.1), tone))
    edges_.sort()

    def strip(a0, a1, tone):
        bs = [Fh * k / 6 for k in range(7)]
        left = [(min(F, max(0.0, a0 - kb * b / F)), b) for b in bs]
        right = [(min(F, max(0.0, a1 - kb * b / F)), b) for b in bs]
        if all(r[0] - l_[0] < 0.05 for l_, r in zip(left, right)):
            return
        cells = [(left[0][0] + (right[0][0] - left[0][0]) * k / 6, 0.0) for k in range(7)] + right[1:]
        cells += [(right[-1][0] + (left[-1][0] - right[-1][0]) * k / 6, Fh) for k in range(1, 7)] + left[-2:0:-1]
        d = path([P(a, b) for a, b in cells])
        sid = s.clip(d)
        s.add(f'<g clip-path="url(#{sid})">')
        paint(tone)
        s.add("</g>")
    start = {"lit": None, "sh": None}
    for a0, tone in edges_:
        kind, what = tone.split("_")
        if what == "start":
            start[kind] = a0
        elif start[kind] is not None:
            strip(start[kind], a0, 0 if kind == "lit" else 2)
            start[kind] = None
    s.p(poly([(0, 0), (0.8, 0), (0.8, Fh), (0, Fh)], 4), I["green"][2])


# ------------------------------------------------------------------------------------------------ dala-dala
DALA_INKS = {
    "noon": dict(body="#f4f1e8", body_sh="#c9c6c4", band="#2a78c0", band2="#e0b020", glass="#2c3442", glass_hi="#6a7a92",
                 rack="#4a4a52", under="#2a2628", wheel="#1e1c20", hub="#a8a6a8", lamp="#fff4c8", tail="#c83a2a"),
    "night": dict(body="#4c4e86", body_sh="#30325e", band="#24306a", band2="#3c3a5a", glass="#ffcf6a", glass_hi="#ffe6a6",
                  rack="#1a1a38", under="#0c0c20", wheel="#0a0a1a", hub="#2a2a4a", lamp="#fff1c4", tail="#a8343a"),
}
DALA_INKS["dawn"] = DALA_INKS["dusk"] = DALA_INKS["noon"]
DALA_L = 34.0       # design units (5 m at the road's depth, a little poster licence)
DALA_H = 15.0


def dala_dala(s, x, y, mode, night=False):
    """Rear end at x, wheels on the road at y; drives toward +x."""
    I = DALA_INKS[mode]
    L, H = DALA_L, DALA_H
    x0, x1 = x, x + L
    yb = y - 2.2           # body bottom
    yt = yb - H + 3.0      # roof line
    # body: boxy, the nose slopes back a little at the windscreen
    s.p(path([(x0, yb), (x0, yt + 1.2), (x0 + 1.2, yt), (x1 - 4.5, yt), (x1 - 1.2, yt + 5.5), (x1, yt + 6.5), (x1, yb)]),
        I["body"])
    s.p(path([(x0, yb - 3.2), (x1, yb - 3.2), (x1, yb), (x0, yb)]), I["body_sh"])
    # the coloured band along the waist, and a thin second band
    s.p(path([(x0, yb - 6.4), (x1, yb - 6.4), (x1, yb - 4.2), (x0, yb - 4.2)]), I["band"])
    s.p(path([(x0, yb - 3.6), (x1, yb - 3.6), (x1, yb - 3.0), (x0, yb - 3.0)]), I["band2"])
    # windows: a dark strip broken by pillars; the windscreen slanted
    wy0, wy1 = yt + 1.8, yt + 5.6
    xx = x0 + 2.0
    while xx < x1 - 9:
        s.p(path([(xx, wy0), (xx + 4.6, wy0), (xx + 4.6, wy1), (xx, wy1)]), I["glass"])
        xx += 5.8
    s.p(path([(x1 - 4.6, wy0), (x1 - 2.2, wy0), (x1 - 0.6, yt + 6.2), (x1 - 4.6, yt + 6.2)]), I["glass"])
    s.p(path([(x1 - 4.2, wy0 + 0.4), (x1 - 3.0, wy0 + 0.4), (x1 - 2.0, wy0 + 2.2), (x1 - 4.2, wy0 + 2.2)]), I["glass_hi"])
    # roof rack with a little luggage
    s.p(path([(x0 + 2, yt - 0.2), (x1 - 6, yt - 0.2), (x1 - 6, yt - 1.4), (x0 + 2, yt - 1.4)]), I["rack"])
    s.p(path([(x0 + 6, yt - 1.4), (x0 + 14, yt - 1.4), (x0 + 13, yt - 3.6), (x0 + 7, yt - 3.6)]), I["band2"])
    s.p(path([(x0 + 15, yt - 1.4), (x0 + 20, yt - 1.4), (x0 + 19.5, yt - 3.0), (x0 + 15.5, yt - 3.0)]), I["rack"])
    # underbody and wheels
    s.p(path([(x0 + 1, yb), (x1 - 1, yb), (x1 - 2, yb + 1.2), (x0 + 2, yb + 1.2)]), I["under"])
    for wx in (x0 + 7.0, x1 - 7.5):
        s.circle(wx, y - 2.2, 2.6, I["wheel"])
        s.circle(wx, y - 2.2, 1.0, I["hub"])
    # lamps: a tail lamp at the rear, the headlamp at the nose
    s.p(path([(x0, yb - 3.0), (x0 + 1.0, yb - 3.0), (x0 + 1.0, yb - 1.4), (x0, yb - 1.4)]), I["tail"])
    s.p(path([(x1 - 1.4, yb - 3.0), (x1, yb - 3.0), (x1, yb - 1.4), (x1 - 1.4, yb - 1.4)]), I["lamp"])
    if night:
        # two headlamps (the near one and the far one peeking past the nose) and a short pale beam on the road
        s.p(path([(x1 + 0.2, yb - 2.8), (x1 + 1.4, yb - 2.8), (x1 + 1.4, yb - 1.6), (x1 + 0.2, yb - 1.6)]), I["lamp"])
        s.p(path([(x1 + 1.2, yb - 2.4), (x1 + 16, yb - 0.6), (x1 + 16, y + 0.8), (x1 + 1.2, yb - 1.4)]), I["lamp"],
            'fill-opacity="0.22"')


def dala_probe(s, x_start, x_end, yfn):
    """The whole swept band (body, rack, lamps, night beam) along the road y = yfn(x)."""
    xs = [x_start - 4 + k * 20 for k in range(int((x_end + DALA_L + 24 - x_start) / 20) + 2)]
    s.p(path([(x, yfn(x) - DALA_H - 6) for x in xs] + [(x, yfn(x) + 2.0) for x in xs[::-1]]), "#ff00ff")
