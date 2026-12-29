"""Fuji rebuild (art/golden-age-fuji): the moving and new-built details, in the Matterhorn's drawing language.

Every animated function takes a phase u in [0, 1) and is periodic in u (frame i of n is u = i / n); u = 0 is the
still. Flat inks, crisp edges, no blur (STYLE.md).

- launch: a small wooden sightseeing launch seen side-on (dark hull, cream cabin, red trim), with a short V wake and
  a dim reflection, all inside one sprite so the app can slide it across the lake.
- moored_boat: an empty wooden rowing boat tied at the jetty.
- jetty: a short plank pier on posts.
- big_maple: the corner Japanese maple as a layered umbrella of a few big lobes (2-3 scarlet tones), a dark trunk
  with clean branch joins.
- leaf: one falling maple leaf (a five-point star, foreshortened by its spin).
"""
import math
import random

from poster import path, smooth_path

TAU = 2 * math.pi


def _mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


# ------------------------------------------------------------------------------------------------ boats
LAUNCH_INKS = {
    "noon": dict(hull="#5a3a2c", hull_lit="#7a5238", trim="#c8402a", cabin="#f2ead8", cabin_sh="#c9bfae",
                 roof="#3a3a44", roof_lit="#6a6a78", glass="#2e3446", flag="#c8402a", wake="#e8f2f6", man="#2a2a34"),
    "night": dict(hull="#141230", hull_lit="#201c40", trim="#3a2040", cabin="#3a3a6a", cabin_sh="#2a2a55",
                  roof="#0e0f28", roof_lit="#22244a", glass="#ffcf6a", flag="#3a2040", wake="#5a5e9a", man="#0b0b20"),
    "dusk": dict(hull="#4a2e30", hull_lit="#6a4038", trim="#c04a40", cabin="#ecd0c4", cabin_sh="#b0909a",
                 roof="#3a2e48", roof_lit="#6a5a7a", glass="#3a2e48", flag="#c04a40", wake="#ffd6c0", man="#2a2236"),
}
LAUNCH_L = 52.0   # hull length (design units, before LAUNCH_K)
LAUNCH_K = 1.22   # the whole launch drawn a little larger than true (poster scale, like the Matterhorn train)


def launch(s, x, y, mode, tint, tint_a, wake=True):
    """Anchor (x, y): the hull's waterline centre. Bow to the right (it travels right)."""
    s.add(f'<g transform="translate({x:.2f},{y:.2f}) scale({LAUNCH_K}) translate({-x:.2f},{-y:.2f})">')
    _launch(s, x, y, mode, wake)
    s.add("</g>")


def _launch(s, x, y, mode, wake=True):
    I = LAUNCH_INKS[mode]
    L = LAUNCH_L
    x0, x1 = x - L / 2, x + L / 2
    # wake: two thin lines opening behind the stern, and a short white bow wave
    if wake:
        for sg in (-1, 1):
            s.p(path([(x0 + 4, y + 0.4), (x0 - 26, y + sg * 0.2 + (3.2 if sg > 0 else -1.2)), (x0 - 27, y + sg * 0.2 + (4.2 if sg > 0 else -0.6)),
                      (x0 + 3, y + 1.4)]), I["wake"], 'fill-opacity="0.55"')
        s.p(path([(x1 - 6, y + 0.6), (x1 + 3, y + 0.2), (x1 + 6, y + 1.6), (x1 - 4, y + 1.8)]), I["wake"], 'fill-opacity="0.7"')
    # reflection: the hull and cabin flipped below the waterline, dim and short
    s.add(f'<g transform="translate(0,{1.7 * y + 0.8:.1f}) scale(1,-0.7)" opacity="0.45">')
    _launch_body(s, x, y, I, L)
    s.add("</g>")
    _launch_body(s, x, y, I, L)


def _launch_body(s, x, y, I, L):
    x0, x1 = x - L / 2, x + L / 2
    # hull: a raked bow on the right, a rounded stern on the left; lit sheer strake over the dark body
    s.p(path([(x0 + 1, y - 7.5), (x1 + 4, y - 8.5), (x1 - 3, y), (x0 + 4, y), (x0, y - 3)]), I["hull"])
    s.p(path([(x0 + 1, y - 7.5), (x1 + 4, y - 8.5), (x1 + 2.2, y - 5.8), (x0 + 0.6, y - 5.2)]), I["hull_lit"])
    s.p(path([(x0 + 1, y - 7.5), (x1 + 4, y - 8.5), (x1 + 3.4, y - 7.4), (x0 + 1, y - 6.5)]), I["trim"])
    # cabin: cream walls with a dark window band, a flat roof with a lit edge
    cx0, cx1 = x - L * 0.3, x + L * 0.16
    s.p(path([(cx0, y - 7.6), (cx1, y - 7.9), (cx1, y - 16.5), (cx0, y - 16.2)]), I["cabin"])
    s.p(path([(cx1 - 4, y - 7.9), (cx1, y - 7.9), (cx1, y - 16.5), (cx1 - 4, y - 16.4)]), I["cabin_sh"])
    for k in range(4):
        wx = cx0 + 2.2 + k * (cx1 - cx0 - 4) / 4
        s.p(path([(wx, y - 11.0), (wx + 4.2, y - 11.1), (wx + 4.2, y - 14.2), (wx, y - 14.1)]), I["glass"])
    s.p(path([(cx0 - 2.5, y - 16.0), (cx1 + 2.5, y - 16.4), (cx1 + 2, y - 18.4), (cx0 - 2, y - 18.0)]), I["roof"])
    s.p(path([(cx0 - 2.5, y - 16.0), (cx1 + 2.5, y - 16.4), (cx1 + 2.3, y - 17.2), (cx0 - 2.3, y - 16.8)]), I["roof_lit"])
    # helmsman at the open stern deck and a small red pennant on a staff at the stern
    mx = x - L * 0.38
    s.p(path([(mx - 1.8, y - 7.4), (mx - 1.4, y - 13.2), (mx + 1.4, y - 13.2), (mx + 1.8, y - 7.4)]), I["man"])
    s.circle(mx, y - 14.6, 1.6, I["man"])
    sx = x0 + 2.0
    s.p(path([(sx - 0.45, y - 6), (sx + 0.45, y - 6), (sx + 0.45, y - 21), (sx - 0.45, y - 21)]), I["roof"])
    s.p(path([(sx + 0.4, y - 21), (sx - 6.5, y - 19.4), (sx + 0.4, y - 17.6)]), I["flag"])


def launch_bbox(x, y):
    """(x0, y0, x1, y1) of everything launch() draws at anchor (x, y)."""
    k = LAUNCH_K
    return (x - (LAUNCH_L / 2 + 28) * k, y - 22 * k, x + (LAUNCH_L / 2 + 7) * k, y + 13 * k)


def moored_boat(s, x, y, L, I, flip=1):
    """An empty wooden rowing boat at its mooring: hull with a lit sheer, two thwarts. I: hull, hull2, gunwale."""
    f = flip
    s.p(path([(x - f * L / 2, y - 5.2), (x + f * L / 2, y - 6.4), (x + f * L * 0.42, y), (x - f * L * 0.44, y)]), I["hull2"])
    s.p(path([(x - f * L / 2, y - 5.2), (x + f * L / 2, y - 6.4), (x + f * L * 0.47, y - 4.0), (x - f * L * 0.47, y - 3.2)]), I["hull"])
    s.p(path([(x - f * L / 2, y - 5.2), (x + f * L / 2, y - 6.4), (x + f * L * 0.49, y - 5.5), (x - f * L * 0.49, y - 4.5)]), I["gunwale"])


def jetty(s, x0, x1, y, I, posts=4):
    """A plank pier from the shore (x0) out over the water (x1) at deck height y: posts, deck, lit deck edge.
    I: deck, deck_lit, post."""
    for k in range(posts):
        px = x0 + 6 + (x1 - x0 - 10) * k / max(1, posts - 1)
        s.p(path([(px - 1.3, y), (px + 1.3, y), (px + 1.3, y + 9), (px - 1.3, y + 9)]), I["post"])
    s.p(path([(x0, y - 2.6), (x1, y - 2.6), (x1 + 1, y + 0.8), (x0, y + 0.8)]), I["deck"])
    s.p(path([(x0, y - 2.6), (x1, y - 2.6), (x1 + 0.4, y - 1.4), (x0, y - 1.4)]), I["deck_lit"])
    s.p(path([(x1 - 1.4, y - 7.5), (x1 + 0.4, y - 7.5), (x1 + 0.4, y + 2), (x1 - 1.4, y + 2)]), I["post"])


# ------------------------------------------------------------------------------------------------ maple
def _lobe_pts(cx, cy, rx, ry, g, flat=0.35, n=11):
    """A foliage lobe: a rounded top with a few blunt scallops, a flatter underside (a maple tier seen side-on)."""
    pts = []
    ph = g.uniform(0, TAU)
    for k in range(n):
        a = math.pi + math.pi * k / (n - 1)        # pi .. 2pi: the upper half, left to right
        sc = 1 + 0.09 * math.sin(5 * a + ph) + g.uniform(-0.035, 0.035)
        pts.append((cx + rx * math.cos(a) * sc, cy + ry * math.sin(a) * sc))
    # the underside: a few blunt drooping scallops (leaf sprays hanging from the tier), never one flat line
    m = 7
    for k in range(m + 1):
        t = k / m
        xx = cx + rx * (0.86 - 1.72 * t)
        dro = ry * flat * (0.75 + 0.25 * math.sin(math.pi * t)) + (ry * 0.16 if k % 2 else 0.0)
        pts.append((xx, cy + dro))
    return pts


def big_maple(s, x, y, h, I, seed, light=-1, lobes=None):
    """Corner Japanese maple, base of the trunk at (x, y), height h. A short trunk forking into three limbs (each
    one tapering polygon that starts inside the trunk, so the joins are clean), carrying an umbrella of big
    foliage lobes in tiers: shade lobes under, mid lobes, lit lobes toward the sun. Returns the lobe list
    (cx, cy, rx, ry) so falling leaves can start inside the crown. I: trunk, bark, shade, mid, lit, ground_sh."""
    g = random.Random(seed)
    s.p(smooth_path([(x - h * 0.34, y + 3), (x, y - h * 0.025), (x + h * 0.36, y + 3), (x, y + h * 0.035)]), I["ground_sh"])
    tk = h * 0.045
    fork = (x + h * 0.02, y - h * 0.4)
    # the trunk: slightly leaning, flared at the foot
    trunk = [(x - tk * 1.6, y + 2), (x - tk * 0.95, y - h * 0.08), (fork[0] - tk * 0.75, fork[1]),
             (fork[0] + tk * 0.75, fork[1]), (x + tk * 0.95, y - h * 0.1), (x + tk * 1.5, y + 2)]
    s.p(path(trunk), I["trunk"])
    # limbs: (end dx, end dy as fractions of h, base width)
    limbs = [(-0.4, -0.72, 0.7), (-0.1, -0.84, 0.55), (0.14, -0.86, 0.6), (0.4, -0.72, 0.6)]
    for (ex, ey, wk) in limbs:
        bx, by = fork[0] + ex * 0.12 * h, fork[1] + 0.03 * h        # start inside the trunk top
        tx, ty = x + ex * h, y + ey * h
        w0 = tk * wk * 1.1
        nx, ny = ty - by, -(tx - bx)
        m = math.hypot(nx, ny) or 1
        nx, ny = nx / m, ny / m
        mx, my = (bx + tx) / 2 + ex * h * 0.05, (by + ty) / 2 + h * 0.02
        s.p(f"M{bx - nx * w0:.1f},{by - ny * w0:.1f} Q{mx - nx * w0 * 0.6:.1f},{my - ny * w0 * 0.6:.1f} {tx:.1f},{ty:.1f} "
            f"Q{mx + nx * w0 * 0.6:.1f},{my + ny * w0 * 0.6:.1f} {bx + nx * w0:.1f},{by + ny * w0:.1f} Z", I["trunk"])
    # bark: a lit strip on the sun side of the trunk
    sg = light
    s.p(path([(x + sg * tk * 1.3, y + 2), (x + sg * tk * 0.8, y - h * 0.09), (fork[0] + sg * tk * 0.55, fork[1] + h * 0.02),
              (fork[0] + sg * tk * 0.15, fork[1] + h * 0.04), (x + sg * tk * 0.3, y - h * 0.08), (x + sg * tk * 0.6, y + 2)]), I["bark"])
    # crown: tiers of big lobes (cx, cy, rx, ry) in units of h, around the limb ends
    # three overlapping tiers (a layered umbrella): each lobe a shade underside, a mid body, a lit cap toward the sun
    lobes = lobes or [(-0.4, -0.7, 0.19, 0.14), (-0.12, -0.74, 0.2, 0.15), (0.16, -0.75, 0.19, 0.14),
                      (0.42, -0.7, 0.18, 0.13),
                      (-0.26, -0.87, 0.19, 0.15), (0.03, -0.91, 0.21, 0.16), (0.3, -0.86, 0.18, 0.14),
                      (-0.1, -1.03, 0.16, 0.13), (0.16, -1.01, 0.15, 0.12)]
    L = [(x + a * h, y + b * h, rx * h, ry * h) for a, b, rx, ry in lobes]
    # all the shade first, then all the mid, then the lit caps on the upper, sunward lobes only: the crown reads as
    # one layered mass with a dark underside, never as a stack of separate discs
    for (cx, cy, rx, ry) in L:
        gg = random.Random(int(cx * 3 + cy * 7) + seed)
        s.p(smooth_path(_lobe_pts(cx, cy + ry * 0.15, rx * 1.04, ry * 1.04, gg, flat=0.55, n=13)), I["shade"])
    ymid = sorted(t[1] for t in L)[len(L) // 2]
    # lead pass: each lobe's mid body and then its lit cap, lowest tier first, so a higher tier covers the caps of
    # the tier below (caps drawn over everything showed through the upper lobes)
    for (cx, cy, rx, ry) in sorted(L, key=lambda t: -t[1]):
        gg = random.Random(int(cx * 3 + cy * 7) + seed)
        mid = _lobe_pts(cx + light * rx * 0.05, cy - ry * 0.12, rx * 0.93, ry * 0.86, gg, flat=0.1, n=13)
        s.p(smooth_path(mid), I["mid"])
        if cy > ymid + 1 and (cx - x) * light < 0:
            continue
        # the lit cap hugs the lobe's sunward top edge as a crescent (an inset blob read as a patch stuck on a
        # cushion): the mid lobe's own top arc on the sun side, back along a scalloped inner line
        arc = mid[:9] if light < 0 else mid[4:13][::-1]
        gl = random.Random(int(cx * 5 + cy * 11) + seed)
        th = ry * gl.uniform(0.22, 0.32)
        ccx, ccy = cx, cy + ry * 0.2
        inner = []
        for k, (px, py) in enumerate(arc[::-1]):
            vx, vy = ccx - px, ccy - py
            m = math.hypot(vx, vy) or 1.0
            f = th * (0.35 if k in (0, len(arc) - 1) else (1.0 + 0.18 * (k % 2)))
            inner.append((px + vx / m * f, py + vy / m * f))
        s.p(smooth_path(arc + inner), I["lit"])
    return L


SMALL_MAPLE = [(-0.3, -0.68, 0.26, 0.2), (0.28, -0.68, 0.26, 0.19), (0.0, -0.9, 0.3, 0.23)]
# a broader, lopsided crown (a big lobe leaning out to one side, a smaller one on top)
SMALL_MAPLE_B = [(-0.36, -0.62, 0.3, 0.18), (0.12, -0.7, 0.32, 0.2), (0.44, -0.6, 0.22, 0.15), (-0.06, -0.88, 0.24, 0.18)]


def leaf(s, x, y, r, rot, squash, ink):
    """A five-pointed maple leaf at (x, y), radius r, turned by rot, foreshortened by squash (0..1)."""
    pts = []
    for q in range(10):
        a = rot + q * math.pi / 5
        rad = r if q % 2 == 0 else r * 0.46
        dx, dy = math.cos(a) * rad, math.sin(a) * rad
        pts.append((x + dx, y + dy * squash))
    s.p(path(pts), ink)


def falling_leaf(s, x0, y0, x1, y1, u, ph, r, ink, sway=18.0):
    """A leaf falling from (x0, y0) to (x1, y1) along a swaying path; t = (u + ph) % 1 is its progress. It fades
    in over the first tenth and out over the last tenth, so the loop seam is invisible."""
    t = (u + ph) % 1.0
    x = x0 + (x1 - x0) * t + sway * math.sin(TAU * 2 * t + ph * 5)
    y = y0 + (y1 - y0) * t
    rot = TAU * 1.5 * t + ph * 3
    squash = 0.35 + 0.6 * abs(math.cos(TAU * 2 * t + ph * 5))
    a = min(1.0, t / 0.1, (1 - t) / 0.1)
    if a <= 0.02:
        return
    if a < 1:
        s.add(f'<g opacity="{a:.2f}">')
    leaf(s, x, y, r, rot, squash, ink)
    if a < 1:
        s.add("</g>")
