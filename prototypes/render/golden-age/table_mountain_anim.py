"""Table Mountain (Golden Age rebuild): the moving details, each periodic in a phase u in [0, 1) (u = 0 = the still).

- kitesurfer: Blouberg's icon, a rider on a board with a white spray wake and an arched kite up-left on two lines.
- surf: the breaker lines and the wash sheet sliding onto the wet sand (a frames mark; the box stays fixed).
"""
import math
import random

from poster import path, smooth_path

TAU = 2 * math.pi

KITE_DX, KITE_DY = -62.0, -100.0   # the kite's centre relative to the rider's feet (local units)
SC = 1.4                           # local units -> design units


def kite_box(x, y):
    """The kitesurfer's whole drawn box around the rider's feet at (x, y): wake, rider, lines, kite."""
    return (x + SC * (KITE_DX - 46), y + SC * (KITE_DY - 26), x + SC * 20, y + SC * 10)


def kitesurfer(s, x, y, I, u=0.0):
    """Rider's board centre at (x, y), riding to the right; the kite flies up-left (downwind)."""
    bob = 2.0 * math.sin(TAU * u)
    s.add(f'<g transform="translate({x:.2f},{y:.2f}) scale({SC}) translate({-x:.2f},{-y:.2f})">')
    kx, ky = x + KITE_DX + 3.0 * math.sin(TAU * u + 1.0), y + KITE_DY + bob
    # spray wake: a white skin thick at the board's tail, tapering to a thin broken point astern, a shade under its lip
    s.p(smooth_path([(x - 1, y + 0.5), (x - 9, y - 4.0), (x - 22, y - 2.2), (x - 38, y + 0.6), (x - 58, y + 2.4),
                     (x - 40, y + 2.9), (x - 20, y + 3.8), (x - 5, y + 3.8)]), I["spray"])
    s.p(smooth_path([(x - 6, y + 2.8), (x - 24, y + 2.4), (x - 44, y + 2.6), (x - 24, y + 4.0)]), I["spray_sh"])
    s.p(smooth_path([(x - 62, y + 2.2), (x - 68, y + 1.8), (x - 74, y + 2.6), (x - 68, y + 3.0)]), I["spray_sh"])
    # board
    s.p(path([(x - 9, y + 1.5), (x + 10, y - 0.5), (x + 11, y + 1.5), (x - 8, y + 3.5)]), I["board"])
    # rider: legs braced, body leaning back toward the kite, arms to the bar
    s.p(path([(x - 4, y + 1), (x - 1, y + 1), (x - 3.5, y - 7), (x - 6.5, y - 7)]), I["suit"])
    s.p(path([(x + 3, y), (x + 6, y), (x + 1.5, y - 7.5), (x - 1.5, y - 7.5)]), I["suit"])
    s.p(path([(x - 6.5, y - 7), (x + 1.5, y - 7.5), (x - 1.0, y - 17), (x - 6.5, y - 16.5)]), I["suit"])
    s.p(path([(x - 4.5, y - 9), (x - 2.5, y - 9), (x - 1.8, y - 16.5), (x - 3.4, y - 16.5)]), I["suit_lit"])
    s.circle(x - 4.2, y - 19.6, 2.9, I["suit"])
    hx, hy = x - 9.5, y - 14
    s.p(path([(x - 4, y - 15), (x - 3, y - 13), (hx, hy + 1.2), (hx, hy - 1.2)]), I["suit"])
    s.p(path([(hx - 0.8, hy - 4), (hx + 0.8, hy - 4), (hx + 0.8, hy + 4), (hx - 0.8, hy + 4)]), I["board"])
    # the two lines (not hairlines) from the bar ends to the kite's wing tips
    lw = 1.8
    tipl = (kx + 44 * math.cos(math.pi * 1.07), ky + 4 + 26 * math.sin(math.pi * 1.07))
    tipr = (kx + 44 * math.cos(math.pi * 1.93), ky + 4 + 26 * math.sin(math.pi * 1.93))
    for (ax, ay), (bx, by) in [((hx, hy - 4), tipr), ((hx, hy + 4), tipl)]:
        s.add(f'<path d="M{ax:.1f},{ay:.1f} L{bx:.1f},{by:.1f}" stroke="{I["line"]}" stroke-width="{lw}" '
              f'stroke-linecap="round" fill="none" stroke-opacity="0.75"/>')
    # the kite: an arched C (leading edge lit, the underside a step darker), its tips pointing down
    outer, inner = [], []
    for k in range(13):
        t = k / 12
        a = math.pi * (1.05 + 0.9 * t)       # arc from left tip over the top to right tip
        outer.append((kx + 44 * math.cos(a), ky + 4 + 26 * math.sin(a)))
        th = 6.5 * math.sin(math.pi * t) ** 0.6 + 1.2
        inner.append((kx + (44 - th) * math.cos(a), ky + 4 + (26 - th * 1.3) * math.sin(a)))
    s.p(smooth_path(outer + inner[::-1]), I["kite"])
    sh_in = [(px, py + 2.2) for px, py in inner]
    s.p(smooth_path(sh_in + inner[::-1]), I["kite_sh"])
    # the inflated leading edge, a lit strip along the top
    lead = outer[2:11]
    s.p(smooth_path(lead + [(px, py + 2.4) for px, py in lead[::-1]]), I["kite_lit"])
    s.add("</g>")


def surf_far(s, I):
    """The swell line beyond the shore break: two short broken pieces only (static: a full-bay frames mark was too
    heavy for the look; four full-width lines read as a stripe ladder)."""
    ph = 0.0
    for (xa, xb, yb, th, sd) in [(520, 860, 798, 4.2, 4), (1040, 1290, 792, 3.6, 5)]:
        pts_t, pts_b = [], []
        for k in range(17):
            t = k / 16
            x = xa + (xb - xa) * t
            env = math.sin(math.pi * t) ** 0.5
            y = yb + 2.5 * math.sin(x / 55.0 - ph + sd)
            lump = 1 + 0.35 * math.sin(x / 23.0 + ph * 2 + sd)
            pts_t.append((x, y - th * env * lump))
            pts_b.append((x, y + th * 0.5 * env))
        # the wave face under the foam: a short darker band, so the line reads as a breaking wave, not a stripe
        s.p(smooth_path([(x, y - 1) for x, y in pts_b] + [(x, y + 5.5 * math.sin(math.pi * k / 16) ** 0.8)
                                                          for k, (x, y) in list(enumerate(pts_b))[::-1]]), I["curl"])
        s.p(smooth_path(pts_t + pts_b[::-1]), I["foam"])


def surf_near(s, u, I):
    """The near breaker and the wash sheet: the animated part of the surf (a frames mark with a small fixed box)."""
    ph = TAU * u
    # near breaker: broad and white edge to edge with a turquoise curl under it
    xs = [-30 + 1660 * k / 32 for k in range(33)]
    # the wash sheet: a thin white skin sliding up the wet sand, its lobed edge advancing and falling back
    reach = 6.0 * math.sin(ph)
    lob = [(x, 896 + reach + 5 * math.sin(x / 70.0 + 0.4) + 3 * math.sin(x / 23.0 + 1.1)) for x in xs]
    s.p(smooth_path([(x, 868 + 2 * math.sin(x / 50.0)) for x in xs] + lob[::-1], close=True), I["wash"])
    s.p(smooth_path([(x, y - 3) for x, y in lob] + [(x, y) for x, y in lob[::-1]], close=True), I["wash_edge"])
    crest = [(x, 862 + 4 * math.sin(x / 90.0 + 0.6) + 1.5 * math.sin(x / 31.0 - ph)) for x in xs]
    s.p(path([(x, y + 2) for x, y in crest] + [(x, y + 16 + 2 * math.sin(x / 47.0 + ph)) for x, y in crest[::-1]]),
        I["curl"])
    top = [(x, y - 7 - 2.5 * (1 + math.sin(x / 26.0 + ph * 2 + 1.3))) for x, y in crest]
    s.p(smooth_path(top + [(x, y + 4) for x, y in crest[::-1]], close=True), I["foam"])
    s.p(smooth_path([(x, y + 1) for x, y in crest] + [(x, y + 5) for x, y in crest[::-1]], close=True), I["foam_sh"])
