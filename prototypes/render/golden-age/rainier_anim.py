"""Rainier alternative C: the moving details, each periodic in a phase u in [0, 1) (u = 0 is the still).

- us_flag: the Stars and Stripes on a slender pole (poster licence: seven stripes and a plain blue canton, readable
  at this size), the cloth carrying travelling folds as crisp lit / base / shade cells.
- park_bus: a 1930s park touring coach (maroon body, cream belt and roll-back top), side-on on its road; lit
  windows and a headlamp at night. Drawn at the rear end's road point, climbing at the road's slope.
- smoke is matterhorn_anim.smoke_ribbon, ripples matterhorn_anim.ripple (shared, read-only).
"""
import math

from poster import path

TAU = 2 * math.pi

FLAG = {
    "noon": dict(red=("#e0503f", "#c8322e", "#93252a"), white=("#ffffff", "#f1ede6", "#c9c4cf"),
                 blue=("#3b4f9a", "#2b3c80", "#1f2c60"), pole="#ece9e2", pole_sh="#9a98a6", ball="#e3b444", foot="#4a4a3a"),
    "night": dict(red=("#5e2c4e", "#4a2440", "#341a36"), white=("#a3a6d6", "#8a8cc0", "#64669e"),
                  blue=("#262a62", "#1e2152", "#161842"), pole="#5a5e98", pole_sh="#2e3264", ball="#8a7a7a", foot="#0e1030"),
}


def _shape(a, b, F, u):
    t = a / F
    th = TAU * (1.1 * t - u) + 0.6 * (b / F)
    amp = F * 0.085 * t ** 0.85
    dy = amp * math.sin(th) + F * 0.035 * t * t
    dx = -F * 0.05 * t + F * 0.025 * t * math.cos(th)
    return dx, dy, math.cos(th)


def us_flag(s, x, yb, h, F, u, mode, wind=1):
    """Pole foot at (x, yb), pole height h; cloth F long and 0.62 F high hoisted at the top, flying toward +x."""
    I = FLAG["night" if mode == "night" else "noon"]
    top = yb - h
    Hc = F * 0.62
    s.p(path([(x - 0.9, yb + 0.6), (x + 0.9, yb + 0.6), (x + 0.7, top), (x - 0.7, top)]), I["pole"])
    s.p(path([(x + 0.1, yb + 0.6), (x + 0.9, yb + 0.6), (x + 0.7, top), (x + 0.1, top)]), I["pole_sh"])
    s.p(path([(x - 2.2, yb + 1.1), (x + 2.4, yb + 1.1), (x + 1.6, yb - 0.9), (x - 1.5, yb - 0.9)]), I["foot"])
    s.circle(x, top - 1.3, 1.5, I["ball"])
    hx, hy = x + 0.8 * wind, top + 0.5

    def P(a, b):
        dx, dy, _ = _shape(a, b, F, u)
        return (hx + wind * (a + dx), hy + b + dy)
    ncol = 12
    nstr = 7
    canton_a, canton_b = F * 0.42, Hc * 4 / 7
    for i in range(ncol):
        a0, a1 = F * i / ncol, F * (i + 1) / ncol
        am = (a0 + a1) / 2
        for j in range(nstr):
            b0, b1 = Hc * j / nstr, Hc * (j + 1) / nstr
            bm = (b0 + b1) / 2
            c = _shape(am, bm, F, u)[2]
            tone = 0 if c > 0.42 else (2 if c < -0.42 else 1)
            if am < canton_a and bm < canton_b:
                ink = I["blue"][tone]
            else:
                ink = I["red"][tone] if j % 2 == 0 else I["white"][tone]
            e = 0.06   # a hair of overlap so no seams show between cells
            pts = [P(a0 - e, b0 - e), P(a1 + e, b0 - e), P(a1 + e, b1 + e), P(a0 - e, b1 + e)]
            s.p(path(pts), ink)
    s.p(path([P(0, 0), P(0.8, 0), P(0.8, Hc), P(0, Hc)]), I["white"][2])


BUS = {
    "noon": dict(body="#8a2a2a", body_sh="#5e1c22", belt="#efe2c4", top="#e9dcc0", top_sh="#b9a890", glass="#2c3446",
                 glass_hi="#7f93a8", wheel="#1d1a1e", hub="#b8b0a0", fender="#2a2226", lamp="#f3e6b0"),
    "night": dict(body="#3a1a2c", body_sh="#26122a", belt="#5a5a8a", top="#4e5084", top_sh="#30325e", glass="#ffcf6a",
                  glass_hi="#ffe7a8", wheel="#0b0b1e", hub="#3a3c6a", fender="#121230", lamp="#ffe7a8"),
}
BUS_L = 46.0
BUS_H = 15.0


def park_bus(s, rx, ry, slope, mode, L=BUS_L):
    """Rear end at road point (rx, ry), the road climbing at dy/dx = -slope toward +x (the bus faces right)."""
    I = BUS["night" if mode == "night" else "noon"]
    ang = math.degrees(math.atan2(-slope, 1.0))
    o = []

    def P(pts, ink):
        o.append(f'<path d="{path(pts)}" fill="{ink}"/>')

    def C(cx, cy, r, ink):
        o.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{ink}"/>')
    H = BUS_H
    P([(0.6, -2.6), (0.2, -9.5), (1.4, -11.6), (L - 9.0, -11.6), (L - 8.6, -8.6), (L - 1.2, -7.6), (L - 0.4, -6.4),
       (L - 0.6, -2.6)], I["body"])
    P([(0.6, -2.6), (0.4, -5.0), (L - 0.5, -5.0), (L - 0.6, -2.6)], I["body_sh"])
    P([(0.3, -6.6), (L - 8.8, -6.6), (L - 8.8, -5.6), (0.4, -5.6)], I["belt"])
    P([(1.0, -11.6), (1.8, -H + 0.6), (3.4, -H), (L - 10.6, -H), (L - 9.2, -H + 0.8), (L - 9.0, -11.6)], I["top"])
    P([(1.0, -11.6), (1.4, -12.6), (L - 9.0, -12.6), (L - 9.0, -11.6)], I["top_sh"])
    nb = 4
    x0, x1 = 2.6, L - 11.0
    bay = (x1 - x0) / nb
    for k in range(nb):
        wx = x0 + k * bay + 0.5
        P([(wx, -11.0), (wx + bay - 1.0, -11.0), (wx + bay - 1.0, -7.4), (wx, -7.4)], I["glass"])
        if mode != "night":
            P([(wx, -11.0), (wx + (bay - 1.0) * 0.45, -11.0), (wx, -8.8)], I["glass_hi"])
    P([(L - 10.2, -11.0), (L - 8.9, -11.0), (L - 8.9, -7.6), (L - 10.2, -7.6)], I["glass"])
    for wx in (8.0, L - 7.5):
        P([(wx - 4.6, -2.4), (wx - 3.6, -5.2), (wx + 3.6, -5.2), (wx + 4.6, -2.4)], I["fender"])
        C(wx, -2.5, 2.5, I["wheel"])
        C(wx, -2.5, 1.0, I["hub"])
    C(L - 1.0, -6.6, 0.9, I["lamp"])
    s.add(f'<g transform="translate({rx:.2f},{ry:.2f}) rotate({ang:.3f})">{"".join(o)}</g>')
