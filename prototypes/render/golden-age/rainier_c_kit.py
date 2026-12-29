"""Rainier alternative C: the scene's own kit (flat planes, 2-4 tones per object, crisp edges, no texture).

- fir: a subalpine fir as a narrow spire with a few stepped tiers, a lit half toward the light.
- fir_bank: a bank of firs as ONE silhouette whose top line is a row of countable spire tips of varied size; lit
  flanks only on the taller spires (lit caps on every tip read as wave crests).
- snag: a white dead trunk with a broken top.
- lodge: a timber lodge in the Paradise Inn manner (stone base, log walls, very steep shingled roof, dormers,
  stone chimney); returns the chimney top and the window lights.
- cabin: a small log ranger cabin with a porch roof.
- deer: a black-tailed deer, side view, grazing or head up.
- lupine_drift: a drift of lupine as one silhouette (a leafy mound and a row of flower spikes), 2-3 tones.
"""
import math
import random

from poster import path, smooth_path


def _r(seed):
    return random.Random(seed * 7919 + 17)


def mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


# ------------------------------------------------------------------------------------------------ trees
def spire_pts(x, y, h, w, g, tiers=4):
    """Outline of a narrow fir spire standing at (x, y): a few stepped tiers, drooping tips, a thin top."""
    left, right = [], []
    for k in range(tiers):
        t0 = k / tiers
        yb = y - h * (0.06 + 0.86 * t0)
        hw = w / 2 * (1 - t0 * 0.82) * g.uniform(0.9, 1.08)
        hw2 = hw * 0.62
        yt = y - h * (0.06 + 0.86 * (k + 1) / tiers) + h * 0.05
        left += [(x - hw, yb + hw * 0.12), (x - hw2, yt + h * 0.02)]
        right += [(x + hw, yb + hw * 0.1), (x + hw2, yt + h * 0.02)]
    top = (x + g.uniform(-0.4, 0.4), y - h)
    return [(x - w * 0.08, y)] + left + [top] + right[::-1] + [(x + w * 0.08, y)]


def fir(s, x, y, h, I, seed, light=-1, w=None, lit=True):
    """A subalpine fir: shade body, a lit half on the light side (one plane), a short trunk. I: shade, mid, lit, trunk."""
    g = _r(seed)
    w = w or h * g.uniform(0.34, 0.4)
    tiers = 4 if h < 60 else 5
    pts = spire_pts(x, y, h, w, g, tiers)
    if I.get("trunk"):
        s.p(path([(x - max(0.8, w * 0.05), y + 1), (x + max(0.8, w * 0.05), y + 1), (x + 0.6, y - h * 0.1), (x - 0.6, y - h * 0.1)]),
            I["trunk"])
        pts = [(px, py if py < y - h * 0.05 else y - h * 0.05) for px, py in pts]
    s.p(path(pts), I["shade"])
    # mid: the core of the crown on the light side
    side = [(px, py) for px, py in pts if (px - x) * light >= -0.01]
    if lit and len(side) > 2:
        core = [(x + (px - x) * 0.92, py) for px, py in side]
        s.p(path(core + [(x, y - h * 0.08)]), I["mid"])
        # lit plane: the upper tiers' light-side edges only (a crescent, not the whole half)
        up = [(px, py) for px, py in side if py < y - h * 0.32]
        if len(up) > 2:
            s.p(path(up + [(x + light * w * 0.04, y - h * 0.4)]), I["lit"])


def fir_bank(s, x0, x1, foot, tips, I, seed, light=-1, lit_share=0.35):
    """A bank of firs as one silhouette. tips = [(x, h), ...] spire positions and heights (above `foot` which may be a
    function of x). The bank's lower body is filled to foot; the top line is the row of spires."""
    g = _r(seed)
    fy = foot if callable(foot) else (lambda _x, f=foot: f)
    body = [(x0, fy(x0) + 40)]
    shapes = []
    for (tx, th) in tips:
        tw = th * g.uniform(0.38, 0.46)
        base = fy(tx)
        pts = spire_pts(tx, base, th, tw, g, 4 if th < 70 else 5)
        shapes.append((tx, th, tw, base, pts))
    # each spire its own shape in the bank's ink (one silhouette once filled), then the shoulder fill
    sh_d = " ".join(path(pts) for (_tx, _th, _tw, _b, pts) in shapes)
    s.p(sh_d, I["shade"])
    # the shoulder fill between the spires' lower tiers (so the bank reads as one forest, not a fence)
    s.p(path([(x0, fy(x0) + 140)] + [(tx, base - th * 0.5) for tx, th, tw, base, _ in shapes] + [(x1, fy(x1) + 140)]),
        I["shade"])
    tall = sorted(range(len(shapes)), key=lambda i: -shapes[i][1])[:max(1, int(len(shapes) * lit_share))]
    for i in tall:
        tx, th, tw, base, pts = shapes[i]
        side = [(px, py) for px, py in pts[1:-1] if (px - tx) * light >= -0.01 and py < base - th * 0.3]
        if len(side) > 2:
            s.p(path(side + [(tx + light * tw * 0.04, base - th * 0.36)]), I["mid"])
            up = [(px, py) for px, py in side if py < base - th * 0.55]
            if len(up) > 2:
                s.p(path(up + [(tx + light * tw * 0.02, base - th * 0.6)]), I["lit"])


def bank_tips(x0, x1, seed, h=(30, 70), gap=(14, 30), tall_every=4):
    """Spire positions for a bank: varied gaps and heights, a taller spire now and then."""
    g = _r(seed)
    out = []
    x = x0 + g.uniform(0, gap[0])
    k = 0
    while x < x1:
        hh = g.uniform(*h)
        if k % tall_every == 0:
            hh *= g.uniform(1.15, 1.35)
        out.append((x, hh))
        x += g.uniform(*gap) * (0.6 + 0.6 * hh / h[1])
        k += 1
    return out


def snag(s, x, y, h, I, seed, light=-1):
    """A white snag: a tapering pale trunk with a broken top and one stub branch."""
    g = _r(seed)
    w = max(1.6, h * 0.035)
    top = y - h
    s.p(path([(x - w, y), (x + w, y), (x + w * 0.4, top + 3), (x + w * 0.1, top), (x - w * 0.3, top + 2)]), I["snag"])
    s.p(path([(x + w * 0.15, y), (x + w, y), (x + w * 0.4, top + 3), (x + w * 0.1, top)] if light < 0 else
             [(x - w, y), (x - w * 0.15, y), (x - w * 0.1, top), (x - w * 0.3, top + 2)]), I["snag_sh"])
    by = y - h * g.uniform(0.55, 0.7)
    d = 1 if g.random() < 0.5 else -1
    s.p(path([(x, by), (x + d * h * 0.12, by - h * 0.06), (x + d * h * 0.12, by - h * 0.045), (x, by + 2)]), I["snag_sh"])


# ------------------------------------------------------------------------------------------------ buildings
def lodge(s, x, y, w, I, night=False, light=-1):
    """A timber lodge standing at ground (x .. x + w, y): the lit gable end on the left (toward the light), the long
    side to its right, a very steep shingled roof with two dormers, a stone base and a stone chimney.
    Returns (chimney_top, lights)."""
    lights = []
    ge = w * 0.34                      # gable end width
    wall_h = w * 0.2
    base_h = w * 0.055
    roof_h = w * 0.36
    xl, xr = x, x + w
    xg = x + ge
    apex = (x + ge * 0.5, y - wall_h - roof_h)
    ridge_r = (xr - ge * 0.18, apex[1] + w * 0.012)
    # stone base along both walls
    s.p(path([(xl, y), (xr, y + 1), (xr, y - base_h), (xl, y - base_h)]), I["stone_sh"])
    s.p(path([(xl, y), (xg, y), (xg, y - base_h), (xl, y - base_h)]), I["stone"])
    # long side wall (shade) and gable end wall (lit)
    s.p(path([(xg, y - base_h), (xr, y - base_h + 0.5), (xr, y - wall_h), (xg, y - wall_h)]), I["log_sh"])
    s.p(path([(xl, y - base_h), (xg, y - base_h), (xg, y - wall_h), apex, (xl, y - wall_h)]), I["log"])
    # gable end: a darker band under the eave (the timber gable boards) so the end reads as a facade
    s.p(path([(xl + 1.5, y - wall_h - 1), apex, (xg - 1.5, y - wall_h - 1), (xg - 1.5, y - wall_h + 2.5),
              (xl + 1.5, y - wall_h + 2.5)]), I["log_dk"])
    s.p(path([(xl + ge * 0.18, y - wall_h - 1.5), (apex[0], apex[1] + roof_h * 0.32), (xg - ge * 0.18, y - wall_h - 1.5)]),
        I["log"])
    # roof: the long front plane (from the ridge down to the long wall's eave), the gable's barge edge
    eave = w * 0.04
    s.p(path([(apex[0] - 1, apex[1] - 1), ridge_r, (xr + eave, y - wall_h + eave * 0.8), (xg - 0.5, y - wall_h + eave * 0.8)]),
        I["roof"])
    # lower roof run in a darker step (the shingles turning away) and a lit run under the ridge
    s.p(path([(xg + (ridge_r[0] - xg) * 0.02, y - wall_h - roof_h * 0.35), (xr + eave * 0.6, y - wall_h - roof_h * 0.32),
              (xr + eave, y - wall_h + eave * 0.8), (xg - 0.5, y - wall_h + eave * 0.8)]), I["roof_sh"])
    s.p(path([(apex[0] + 2, apex[1] + 1.5), (ridge_r[0] - 2, ridge_r[1] + 1.5), (ridge_r[0] - 4, ridge_r[1] + roof_h * 0.16),
              (apex[0] + roof_h * 0.18, apex[1] + roof_h * 0.18)]), I["roof_lit"])
    # barge board along the gable's right rake (the roof's thickness seen end-on)
    s.p(path([apex, (apex[0] - 1.6, apex[1] - 1.2), (xl - eave, y - wall_h + eave * 0.6), (xl - eave + 2.2, y - wall_h + eave * 0.6)]),
        I["roof_sh"])
    s.p(path([apex, (apex[0] + 1.2, apex[1] - 0.6), (xg + eave * 0.4, y - wall_h + eave * 0.8), (xg - 1.2, y - wall_h + eave * 0.8)]),
        I["roof_edge"])
    # dormers on the front roof plane
    for f in (0.42, 0.72):
        dx = xg + (xr - xg) * f
        dy = y - wall_h - roof_h * 0.42
        dw, dh = w * 0.075, w * 0.06
        s.p(path([(dx - dw / 2, dy + dh * 0.6), (dx - dw / 2, dy), (dx, dy - dh * 0.75), (dx + dw / 2, dy), (dx + dw / 2, dy + dh * 0.6)]),
            I["log"])
        s.p(path([(dx - dw / 2 - 1, dy + 0.5), (dx, dy - dh * 0.95), (dx + dw / 2 + 1, dy + 0.5), (dx + dw / 2 + 1, dy - 0.8),
                  (dx, dy - dh * 1.25), (dx - dw / 2 - 1, dy - 0.8)]), I["roof_edge"])
        win = (dx - dw * 0.22, dy - dh * 0.05, dw * 0.44, dh * 0.5)
        s.rect(*win, I["glass"])
        if night:
            lights.append(win)
    # windows: a row along the long wall, two on the gable end, the door on the gable end
    nwin = 6
    for k in range(nwin):
        wx = xg + (xr - xg) * (k + 0.5) / nwin - w * 0.018
        win = (wx, y - wall_h * 0.78, w * 0.036, wall_h * 0.36)
        s.rect(*win, I["glass"])
        if night and k % 3 != 1:
            lights.append(win)
    for f in (0.18, 0.66):
        win = (xl + ge * f, y - wall_h * 0.78, ge * 0.16, wall_h * 0.36)
        s.rect(*win, I["glass"])
        if night:
            lights.append(win)
    door = (xl + ge * 0.4, y - wall_h * 0.62, ge * 0.2, wall_h * 0.62 - base_h * 0.2)
    s.rect(*door, I["door"])
    # the stone chimney on the ridge, near the right end
    cx = xg + (ridge_r[0] - xg) * 0.8
    cy = apex[1] + (ridge_r[1] - apex[1]) * ((cx - apex[0]) / max(1, ridge_r[0] - apex[0]))
    cw = w * 0.04
    s.p(path([(cx - cw / 2, cy + 3), (cx - cw / 2, cy - roof_h * 0.2), (cx + cw / 2, cy - roof_h * 0.2), (cx + cw / 2, cy + 3)]), I["stone"])
    s.p(path([(cx + cw * 0.1, cy + 3), (cx + cw * 0.1, cy - roof_h * 0.2), (cx + cw / 2, cy - roof_h * 0.2), (cx + cw / 2, cy + 3)]), I["stone_sh"])
    s.p(path([(cx - cw * 0.65, cy - roof_h * 0.2), (cx + cw * 0.65, cy - roof_h * 0.2), (cx + cw * 0.65, cy - roof_h * 0.2 - 1.6),
              (cx - cw * 0.65, cy - roof_h * 0.2 - 1.6)]), I["stone_sh"])
    return (cx, cy - roof_h * 0.2 - 1.6), lights


def cabin(s, x, y, w, I, night=False, light=-1):
    """A small log ranger cabin at ground (x .. x + w, y): lit gable end left, a porch roof on the long side."""
    lights = []
    ge = w * 0.48
    wall_h = w * 0.34
    roof_h = w * 0.36
    xg = x + ge
    apex = (x + ge * 0.5, y - wall_h - roof_h)
    xr = x + w
    s.p(path([(xg, y), (xr, y + 0.5), (xr, y - wall_h), (xg, y - wall_h)]), I["log_sh"])
    s.p(path([(x, y), (xg, y), (xg, y - wall_h), apex, (x, y - wall_h)]), I["log"])
    # log courses on the lit gable end: two thin darker lines (countable, not a texture)
    for f in (0.36, 0.68):
        s.p(path([(x + 1, y - wall_h * f), (xg - 1, y - wall_h * f), (xg - 1, y - wall_h * f + 1.1), (x + 1, y - wall_h * f + 1.1)]),
            I["log_dk"])
    eave = w * 0.06
    s.p(path([apex, (apex[0] + (xr - xg), apex[1] + 0.5), (xr + eave, y - wall_h + eave), (xg, y - wall_h + eave)]), I["roof"])
    s.p(path([(apex[0] + 2, apex[1] + 1.2), (apex[0] + (xr - xg) - 2, apex[1] + 1.6),
              (apex[0] + (xr - xg) - 4, apex[1] + roof_h * 0.28), (apex[0] + roof_h * 0.3, apex[1] + roof_h * 0.28)]), I["roof_lit"])
    s.p(path([apex, (apex[0] + 1.2, apex[1] - 0.6), (xg + eave * 0.4, y - wall_h + eave), (xg - 1.2, y - wall_h + eave)]),
        I["roof_edge"])
    s.p(path([apex, (apex[0] - 1.4, apex[1] - 1), (x - eave, y - wall_h + eave * 0.8), (x - eave + 2, y - wall_h + eave * 0.8)]),
        I["roof_sh"])
    # window and door
    win = (x + ge * 0.32, y - wall_h * 0.72, ge * 0.34, wall_h * 0.34)
    s.rect(*win, I["glass"])
    if night:
        lights.append(win)
    s.rect(xg + (xr - xg) * 0.35, y - wall_h * 0.72, (xr - xg) * 0.28, wall_h * 0.72, I["door"])
    # stovepipe
    px = apex[0] + (xr - xg) * 0.7
    s.p(path([(px - 0.9, apex[1] + 2), (px - 0.9, apex[1] - 5), (px + 0.9, apex[1] - 5), (px + 0.9, apex[1] + 2)]), I["pipe"])
    return (px, apex[1] - 5), lights


def woodshed(s, x, y, w, I, light=-1):
    """A small open woodshed at ground (x .. x + w, y): log end wall (lit), a mono-pitch shingle roof falling to the
    right, the open front dark with a stacked-wood face in two warm tones."""
    h0, h1 = w * 0.62, w * 0.42          # wall heights, back (left) and front (right)
    d = w * 0.3                          # the lit end wall's depth
    s.p(path([(x + d, y), (x + w, y), (x + w, y - h1), (x + d, y - h0 + (h0 - h1) * d / w)]), I["door"])
    # stacked wood in the open front: two rows of log ends as one silhouette, lit and shade halves
    s.p(path([(x + d + 2, y), (x + w - 2, y), (x + w - 2, y - h1 * 0.62), (x + d + 2, y - h1 * 0.7)]), I["log_dk"])
    s.p(path([(x + d + 2, y - h1 * 0.36), (x + w - 2, y - h1 * 0.32), (x + w - 2, y - h1 * 0.62), (x + d + 2, y - h1 * 0.7)]),
        I["log"])
    s.p(path([(x, y), (x + d, y), (x + d, y - h0 + (h0 - h1) * d / w), (x, y - h0)]), I["log"])
    eave = w * 0.08
    s.p(path([(x - eave, y - h0 - 1), (x + w + eave, y - h1 + eave * 0.4), (x + w + eave, y - h1 + eave * 0.4 + 2.2),
              (x - eave, y - h0 + 1.2)]), I["roof"])
    s.p(path([(x - eave, y - h0 - 1), (x + w * 0.5, y - (h0 + h1) / 2 - 0.6), (x + w * 0.5, y - (h0 + h1) / 2 + 0.6),
              (x - eave, y - h0 + 0.2)]), I["roof_lit"])


# ------------------------------------------------------------------------------------------------ animals
def deer(s, x, y, L, I, facing=1, grazing=False):
    """A black-tailed deer standing at (x, y) (hoof line), body length L, facing +x (1) or -x (-1)."""
    f = facing

    def P(pts):
        return [(x + f * px * L, y + py * L) for px, py in pts]
    leg = 0.4
    # legs: thin, tapering, the near pair a little apart from the far pair, hind legs angled at the hock
    for (lx, k_) in ((-0.3, 0), (-0.2, 1), (0.22, 0), (0.3, 1)):
        ink = I["leg"] if k_ else I["coat_sh"]
        if lx < 0:
            s.p(path(P([(lx - 0.04, -leg - 0.02), (lx + 0.04, -leg - 0.02), (lx + 0.03, -leg * 0.45), (lx + 0.012, 0),
                        (lx - 0.012, 0), (lx - 0.006, -leg * 0.45)])), ink)
        else:
            s.p(path(P([(lx - 0.03, -leg - 0.02), (lx + 0.03, -leg - 0.02), (lx + 0.014, 0), (lx - 0.012, 0)])), ink)
    # body: a rounded barrel, deeper at the chest, the back dipping slightly behind the withers
    body = [(-0.44, -leg - 0.12), (-0.4, -leg - 0.3), (-0.24, -leg - 0.36), (0.0, -leg - 0.33), (0.22, -leg - 0.37),
            (0.36, -leg - 0.32), (0.42, -leg - 0.14), (0.34, -leg + 0.01), (0.0, -leg + 0.02), (-0.34, -leg + 0.0)]
    s.p(smooth_path(P(body)), I["coat"])
    s.p(smooth_path(P([(-0.42, -leg - 0.1), (0.0, -leg - 0.1), (0.4, -leg - 0.12), (0.34, -leg + 0.01), (0.0, -leg + 0.02),
                       (-0.34, -leg + 0.0)])), I["coat_sh"])
    # tail (dark, the black-tailed deer)
    s.p(path(P([(-0.4, -leg - 0.3), (-0.5, -leg - 0.24), (-0.48, -leg - 0.14), (-0.42, -leg - 0.18)])), I["tail"])
    # neck, head with a tapering muzzle, and the big mule-deer ears
    if grazing:
        neck = [(0.26, -leg - 0.34), (0.4, -leg - 0.3), (0.58, -leg - 0.02), (0.6, -leg + 0.12), (0.5, -leg + 0.1),
                (0.36, -leg - 0.12), (0.28, -leg - 0.14)]
        head = [(0.5, -leg + 0.04), (0.62, -leg + 0.06), (0.7, -leg + 0.2), (0.66, -leg + 0.24), (0.56, -leg + 0.16)]
        ear = [(0.52, -leg + 0.02), (0.42, -leg - 0.06), (0.47, -leg + 0.05)]
    else:
        neck = [(0.26, -leg - 0.32), (0.36, -leg - 0.38), (0.5, -leg - 0.58), (0.44, -leg - 0.64), (0.34, -leg - 0.52),
                (0.26, -leg - 0.4)]
        head = [(0.42, -leg - 0.6), (0.52, -leg - 0.68), (0.62, -leg - 0.6), (0.7, -leg - 0.54), (0.66, -leg - 0.5),
                (0.5, -leg - 0.52)]
        ear = [(0.46, -leg - 0.64), (0.34, -leg - 0.76), (0.42, -leg - 0.78), (0.5, -leg - 0.68)]
    s.p(path(P(neck)), I["coat"])
    s.p(path(P(head)), I["coat"])
    s.p(path(P(ear)), I["coat_sh"])
    return
    # (old drawing below, unused)
    s.p(path(P(body)), I["coat"])
    s.p(path(P([(-0.4, -leg - 0.12), (0.4, -leg - 0.12), (0.42, -leg - 0.05), (0.2, -leg + 0.04), (-0.2, -leg + 0.04),
                (-0.42, -leg - 0.02)])), I["coat_sh"])
    # tail (dark, the black-tailed deer)
    s.p(path(P([(-0.42, -leg - 0.3), (-0.5, -leg - 0.22), (-0.47, -leg - 0.14), (-0.41, -leg - 0.2)])), I["tail"])
    # neck and head
    if grazing:
        neck = [(0.3, -leg - 0.34), (0.42, -leg - 0.3), (0.62, -leg + 0.12), (0.55, -leg + 0.16), (0.36, -leg - 0.1)]
        head = [(0.55, -leg + 0.08), (0.7, -leg + 0.12), (0.74, -leg + 0.24), (0.66, -leg + 0.26), (0.53, -leg + 0.18)]
        ear = [(0.56, -leg + 0.06), (0.5, -leg - 0.04), (0.6, -leg + 0.04)]
    else:
        neck = [(0.28, -leg - 0.3), (0.4, -leg - 0.36), (0.5, -leg - 0.58), (0.42, -leg - 0.62), (0.3, -leg - 0.4)]
        head = [(0.42, -leg - 0.58), (0.5, -leg - 0.67), (0.68, -leg - 0.56), (0.66, -leg - 0.5), (0.48, -leg - 0.5)]
        ear = [(0.44, -leg - 0.63), (0.37, -leg - 0.78), (0.5, -leg - 0.67)]
    s.p(path(P(neck)), I["coat"])
    s.p(path(P(head)), I["coat"])
    s.p(path(P(ear)), I["coat_sh"])


# ------------------------------------------------------------------------------------------------ flowers
def lupine_drift(s, cx, cy, w, h, I, seed, n=7, light=-1):
    """A drift of broadleaf lupine as one silhouette: the flower spikes merged into one violet mass whose top line
    is a row of spike tips of varied height (filled down to the leaves), lit facets on the taller spikes only, pale
    unopened tips, and a leafy mound in front covering the mass's foot."""
    g = _r(seed)
    spikes = []
    # a few heads only, of clearly different heights, leaning apart (never a picket): they rise from different
    # depths of the leaf mound, the tallest near the middle, the outer ones leaning outward
    hs = [0.8, 0.4, 0.64, 0.32, 0.54, 0.44][:n]
    for k in range(n):
        u = (k + 0.5 + g.uniform(-0.2, 0.2)) / n
        sx = cx - w * 0.3 + w * 0.6 * u
        sh = h * hs[(k * 2 + seed) % len(hs)] * g.uniform(0.9, 1.05)
        sw = max(5.0, sh * g.uniform(0.44, 0.52))
        lean = ((u - 0.5) * 0.6 + g.uniform(-0.1, 0.1)) * sh
        spikes.append((sx, cy - h * g.uniform(0.22, 0.34), sh, sw, lean))

    def spike(sx, b, sh, sw, lean):
        # a raceme: a plump spike, whorls as two soft steps on each side, a blunt rounded tip (never a cone)
        pts_l, pts_r = [], []
        for j, f in enumerate((0.0, 0.34, 0.66)):
            wj = sw / 2 * (1 - f * 0.45)
            yj = b - sh * f
            pts_l += [(sx - wj + lean * f, yj), (sx - wj * 0.86 + lean * (f + 0.12), yj - sh * 0.15)]
            pts_r += [(sx + wj + lean * f, yj), (sx + wj * 0.86 + lean * (f + 0.12), yj - sh * 0.15)]
        top = [(sx + lean * 0.95 - sw * 0.2, b - sh * 0.94), (sx + lean, b - sh), (sx + lean * 0.95 + sw * 0.2, b - sh * 0.94)]
        return pts_l + top + pts_r[::-1]
    mass = " ".join(smooth_path(spike(*sp)) for sp in spikes)
    s.p(mass, I["flower"])
    tall = sorted(range(n), key=lambda i: -spikes[i][2])[:max(2, n // 2)]
    for i in tall:
        sx, b, sh, sw, lean = spikes[i]
        tip = (sx + lean, b - sh)
        s.p(smooth_path([(sx + light * sw * 0.44 + lean * 0.4, b - sh * 0.48), (sx + lean * 0.96 + light * sw * 0.12, b - sh * 0.95),
                  (sx + light * sw * 0.05 + lean * 0.5, b - sh * 0.5),
                  (sx + light * sw * 0.1 + lean * 0.2, b - sh * 0.25), (sx + light * sw * 0.48, b - sh * 0.2)]), I["flower_lit"])
    # the leafy mound: palmate leaves as one low scalloped silhouette, a lit top on the light side
    mound = [(cx - w / 2 - 4, cy + 1)]
    for k in range(1, 10):
        u = k / 10
        mound.append((cx - w / 2 - 4 + (w + 8) * u, cy - h * 0.5 * math.sin(math.pi * u) ** 0.7 * (1.0 if k % 2 else 0.84)
                      * g.uniform(0.9, 1.1)))
    mound.append((cx + w / 2 + 4, cy + 1))
    s.p(smooth_path(mound + [(cx + w * 0.3, cy + 3), (cx - w * 0.3, cy + 3)]), I["leaf_sh"])
    s.p(smooth_path([(cx - w / 2, cy - 1)] + [(px, py + 2) for px, py in mound[1:6]] + [(cx + w * 0.02, cy - h * 0.1),
                                                                                       (cx - w * 0.3, cy - h * 0.04)]), I["leaf"])


def _old_lupine_drift(s, cx, cy, w, h, I, seed, n=7, light=-1):
    """A drift of broadleaf lupine: a low leafy mound (one silhouette, lit top) carrying n flower spikes merged into
    one purple silhouette (tapering cones of varied height), with a lit edge on each spike's light side."""
    g = _r(seed)
    mound = [(cx - w / 2, cy)]
    for k in range(1, 8):
        u = k / 8
        mound.append((cx - w / 2 + w * u, cy - h * 0.28 * math.sin(math.pi * u) ** 0.7 * g.uniform(0.85, 1.15)))
    mound.append((cx + w / 2, cy))
    s.p(smooth_path(mound + [(cx + w * 0.3, cy + 2), (cx - w * 0.3, cy + 2)]), I["leaf_sh"])
    s.p(smooth_path([(cx - w * 0.46, cy - 1)] + [(px, py + 1.5) for px, py in mound[1:-1]][: 5] +
                    [(cx + w * 0.05, cy - h * 0.12), (cx - w * 0.3, cy - h * 0.06)]), I["leaf"])
    spikes = []
    for k in range(n):
        u = (k + g.uniform(0.25, 0.75)) / n
        sx = cx - w / 2 + w * u
        base = cy - h * 0.22 * math.sin(math.pi * u) ** 0.7
        sh = h * g.uniform(0.6, 1.0) * (0.7 + 0.3 * math.sin(math.pi * u))
        sw = max(3.0, sh * g.uniform(0.24, 0.3))
        lean = g.uniform(-0.08, 0.08) * sh
        spikes.append((sx, base, sh, sw, lean))
    for (sx, base, sh, sw, lean) in spikes:
        tip = (sx + lean, base - sh)
        s.p(path([(sx - sw / 2, base + 1), (sx - sw * 0.5 + lean * 0.4, base - sh * 0.5), tip,
                  (sx + sw * 0.5 + lean * 0.4, base - sh * 0.5), (sx + sw / 2, base + 1)]), I["flower"])
    for (sx, base, sh, sw, lean) in spikes:
        tip = (sx + lean, base - sh)
        side = light
        s.p(path([(sx + side * sw * 0.5, base - sh * 0.05), (sx + side * sw * 0.5 + lean * 0.4, base - sh * 0.5), tip,
                  (sx + side * sw * 0.08 + lean * 0.5, base - sh * 0.5), (sx + side * sw * 0.1, base - sh * 0.1)]), I["flower_lit"])
        # the pale unopened tip
        s.p(path([(sx + lean * 0.82 - sw * 0.2, base - sh * 0.82), tip, (sx + lean * 0.82 + sw * 0.2, base - sh * 0.82)]), I["tip"])
