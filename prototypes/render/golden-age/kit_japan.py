"""Japan detail kit after real posters (Track G cycle 2, g-details-a): Fuji from Lake Kawaguchi.

Grammar from the researcher's crops (REF/_poster/details-golden-age/notes.md):
  Yoshida, Kumoi-zakura 1926 (src-16): cherry = dark tapering branches + many small blossom flecks in 2 pinks + mauve,
    hung along the limbs, sky through everywhere, no outline around the crown.
  Broders, Grasse (src-10) jigsaw canopy, read for Japanese maples as horizontal layered tiers of small angular leaf
    patches (3 reds) with sky holes and dark branch lines between the tiers (notes 'Fuji / Kawaguchi').
  Yoshida, Lake Kawaguchi 1926 (src-15): reeds as tufts of fine dark lines; posts as stubs.
  Hasui, Wakasa Kugushi-ko 1920 (src-19) / Amakusa (src-20): lakeside houses with near-black tile roofs carrying fine
    horizontal line grain, white plaster gables in dark timber frames, eaves casting a dark band; embankment stones as
    a bead row of rounded stones with a light top.
  JGR 1930s posters (src-12..14): Fuji over its lake; pagoda, torii, lantern, boats as the culture marks.
Every function only adds flat-ink shapes to a poster.Svg (no alpha, no blur). L = -1: sun from the left.
NO evergreens anywhere near the lake (user rule): this kit has no pine or conifer on purpose.
"""
import math
import random

from poster import path, smooth_path


def _patch(cx, cy, r, g, n=None, flat=0.75):
    """A small angular leaf patch (jigsaw polygon, 5-7 corners)."""
    n = n or g.randint(5, 7)
    a0 = g.uniform(0, 6.28)
    return path([(cx + r * g.uniform(0.6, 1.0) * math.cos(a0 + 6.283 * k / n),
                  cy + r * flat * g.uniform(0.6, 1.0) * math.sin(a0 + 6.283 * k / n)) for k in range(n)])


def _limb(s, x0, y0, x1, y1, w0, w1, ink, bend=0.0):
    """A tapered limb from (x0, y0) to (x1, y1), slightly bent."""
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    mx, my = (x0 + x1) / 2 + nx * bend * ln, (y0 + y1) / 2 + ny * bend * ln
    wm = (w0 + w1) / 2
    s.p(smooth_path([(x0 + nx * w0 / 2, y0 + ny * w0 / 2), (mx + nx * wm / 2, my + ny * wm / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2),
                     (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (mx - nx * wm / 2, my - ny * wm / 2), (x0 - nx * w0 / 2, y0 - ny * w0 / 2)]), ink)


def momiji(s, x, y, h, R, T, seed, L=-1, tiers=5, spread=1.5):
    """Japanese maple (Acer palmatum): a short leaning trunk forking into 3-4 limbs; the crown as 4-6 horizontal
    umbrella tiers of small angular leaf patches (deep underside, shade, mid, lit sun-side top), sky gaps and dark
    branch lines between the tiers. R = [lit, mid, shade, deep] leaves, T = [trunk lit, trunk shade]. (x, y) = foot."""
    g = random.Random(seed)
    W = h * spread
    lean = g.uniform(-0.12, 0.12) * h
    # shadow pool (trunk-shade ink: a leaf-red pool read as a red stain)
    if h > 60:
        s.p(smooth_path([(x - h * 0.35, y + 1), (x, y - 3), (x + h * 0.4, y + 1), (x, y + 5)]), T[1])
    # trunk and limbs (drawn first: the tiers cover most of them, the gaps show them)
    fork = (x + lean * 0.4, y - h * 0.32)
    _limb(s, x, y + 2, fork[0], fork[1], h * 0.075, h * 0.05, T[1], 0.04)
    _limb(s, x - L * h * 0.012, y + 2, fork[0] - L * h * 0.01, fork[1], h * 0.035, h * 0.022, T[0], 0.04)
    tier_ys = [y - h * (0.42 + 0.58 * k / (tiers - 1)) for k in range(tiers)]
    tips = []
    for k, ty in enumerate(tier_ys):
        wk = W * (1.0 - 0.55 * (k / (tiers - 1)) ** 1.3) * g.uniform(0.85, 1.1)
        cx = x + lean * (0.5 + 0.5 * k / tiers) + g.uniform(-0.08, 0.08) * W
        tips.append((cx, ty, wk))
    for (cx, ty, wk) in tips:   # limbs from the fork out to each tier, both sides, dark lines in the gaps
        for side in (-1, 1):
            ex = cx + side * wk * g.uniform(0.18, 0.34)
            _limb(s, fork[0], fork[1], ex, ty + h * 0.03, h * 0.032, h * 0.008, T[1], 0.08 * side)
    for (cx, ty, wk) in tips:
        th = max(5.0, h * g.uniform(0.08, 0.11))
        cells = []
        n = int(wk / (h * 0.0036)) + 30
        nc = g.randint(3, 5)
        cents = sorted(g.uniform(-0.85, 0.85) for _ in range(nc))
        for q in range(n):
            u0 = cents[q % nc]
            u = max(-1.0, min(1.0, u0 + g.gauss(0, 0.13)))
            v = g.uniform(-1, 1) * (1 - 0.6 * u * u) ** 0.5
            r = max(1.5, h * g.uniform(0.011, 0.02))
            cells.append((cx + u * wk / 2, ty + v * th * 0.5 - th * 0.15 * (1 - u * u), r, g.randint(0, 99999)))
        s.p(" ".join(_patch(px, py + th * 0.28, r, random.Random(sd), flat=0.55) for px, py, r, sd in cells), R[3])
        s.p(" ".join(_patch(px, py, r, random.Random(sd), flat=0.55) for px, py, r, sd in cells), R[2])
        s.p(" ".join(_patch(px + L * r * 0.1, py - th * 0.12, r * 0.92, random.Random(sd + 1), flat=0.55) for px, py, r, sd in cells
                     if py < ty + th * 0.1), R[1])
        lit = [cel for cel in cells if (cel[0] - cx) * L >= -wk * 0.12 and cel[1] < ty]
        s.p(" ".join(_patch(px + L * r * 0.2, py - th * 0.22, r * 0.8, random.Random(sd + 2), flat=0.5) for px, py, r, sd in lit), R[0])
        for q in range(2):   # twigs crossing the tier's underside (dark lines between the tiers)
            u = g.uniform(-0.4, 0.4)
            _limb(s, cx + u * wk * 0.5, ty + th * 0.55, cx + (u + g.uniform(-0.25, 0.25)) * wk * 0.5, ty + th * 0.05,
                  h * 0.01, h * 0.004, T[1])


def autumn_crown(s, x, y, h, R, T, seed, L=-1, spread=1.3, n_limbs=5, lean=0.0):
    """g-details-a c4 (audit: the stacked-tier maple read as a stair-stepped pagoda conifer): an autumn broadleaf
    (maple / zelkova / ginkgo by its inks) as a rounded crown of several leaf clusters of different sizes, each a dome
    of small leaf patches (deep underside, shade, mid, lit sun-side cap), hung on a forked trunk whose limbs and twigs
    show through the gaps between the clusters. R = [lit, mid, shade, deep], T = [trunk lit, trunk shade]. (x, y) = foot."""
    g = random.Random(seed)
    W = h * spread
    if h > 60:
        s.p(smooth_path([(x - h * 0.38, y + 1), (x, y - 3), (x + h * 0.42, y + 1), (x, y + 5)]), T[1])
    fork = (x + lean * h * 0.3, y - h * g.uniform(0.3, 0.36))
    _limb(s, x, y + 2, fork[0], fork[1], h * 0.08, h * 0.05, T[1], 0.05)
    _limb(s, x - L * h * 0.014, y + 2, fork[0] - L * h * 0.012, fork[1], h * 0.032, h * 0.02, T[0], 0.05)
    clusters = []
    for k in range(n_limbs):
        u = (k / (n_limbs - 1) - 0.5) * 2 if n_limbs > 1 else 0.0
        ex = fork[0] + u * W * 0.33 + g.uniform(-0.05, 0.05) * W + lean * h * 0.2
        ey = fork[1] - h * (0.30 + 0.32 * (1 - abs(u)) ** 1.2) + g.uniform(-0.05, 0.05) * h
        _limb(s, fork[0], fork[1], ex, ey, h * 0.045, h * 0.012, T[1], g.uniform(-0.12, 0.12))
        r0 = h * g.uniform(0.2, 0.27) * (1.0 - 0.2 * abs(u))
        clusters.append((ex, ey, r0))
        for q in range(g.randint(1, 2)):   # side clusters on twigs
            a = -math.pi / 2 + u * 1.2 + g.uniform(-0.9, 0.9)
            d = r0 * g.uniform(0.9, 1.4)
            sx_, sy_ = ex + math.cos(a) * d, ey + math.sin(a) * d * 0.7
            _limb(s, ex, ey, sx_, sy_, h * 0.012, h * 0.005, T[1], 0.1)
            clusters.append((sx_, sy_, r0 * g.uniform(0.5, 0.75)))
    clusters.sort(key=lambda c_: -c_[1])   # lower clusters first; upper ones overlap them
    for (cx, cy, rc) in clusters:
        cells = []
        n = int(24 + 1.8 * (rc / max(1.0, h * 0.012)) ** 1.6)
        for q in range(n):
            a = g.uniform(0, 6.283)
            d = rc * g.random() ** 0.6
            px, py = cx + math.cos(a) * d, cy + math.sin(a) * d * 0.8
            r = max(1.5, h * g.uniform(0.012, 0.022))
            cells.append((px, py, r, g.randint(0, 99999)))
        # underside first, then the shade dome, mid, lit cap on the sun side (no flat tier edges)
        s.p(" ".join(_patch(px, py + rc * 0.16, r, random.Random(sd), flat=0.7) for px, py, r, sd in cells
                     if py > cy - rc * 0.1), R[3])
        s.p(" ".join(_patch(px, py, r, random.Random(sd), flat=0.7) for px, py, r, sd in cells), R[2])
        mid = [cl for cl in cells if (cl[1] - cy) + L * (cl[0] - cx) * -0.6 < -rc * 0.02]
        s.p(" ".join(_patch(px - L * r * 0.1, py - r * 0.3, r * 0.9, random.Random(sd + 1), flat=0.7) for px, py, r, sd in mid), R[1])
        lit = [cl for cl in cells if (cl[1] - cy) - L * (cl[0] - cx) * 0.7 < -rc * 0.42]
        s.p(" ".join(_patch(px - L * -r * 0.15, py - r * 0.5, r * 0.75, random.Random(sd + 2), flat=0.65) for px, py, r, sd in lit), R[0])
    # a few twigs crossing the lower clusters (branches showing through the crown)
    for (cx, cy, rc) in clusters[:3]:
        _limb(s, cx - rc * 0.3, cy + rc * 0.5, cx + g.uniform(-0.3, 0.3) * rc, cy - rc * 0.05, h * 0.01, h * 0.004, T[1])


def broadleaf_stand(s, x0, x1, base_fn, h_rng, R, seed, L=-1, density=1.0, gaps=(), autumn=None, conifer=0.12):
    """g-details-a c4 (audit: the skirt's spiky conifer tips ringed the lake as an evergreen forest): a mixed
    deciduous stand on a dark bench, two rows of rounded crowns (2-4 lobes each, shade body, lit cap on the sun side,
    dark notch between lobes), uneven sizes and spacing, a few autumn crowns (autumn = [lit, body] inks) and only an
    occasional dark spire. R = [lit, mid, shade, deep]; gaps left open (gullies)."""
    g = random.Random(seed)
    edges = [x0] + [v for ab in gaps for v in ab] + [x1]
    for a, b in zip(edges[::2], edges[1::2]):
        if b - a < 8:
            continue
        xs_ = [a + (b - a) * i / 12 for i in range(13)]
        top = [(xx, base_fn(xx) - h_rng[0] * g.uniform(0.3, 0.55)) for xx in xs_]
        s.p(smooth_path([(a - 2, base_fn(a) + 3)] + top + [(b + 2, base_fn(b) + 3)] +
                        [(xx, base_fn(xx) + 4) for xx in xs_[::-1]]), R[3])
    for row in range(2):
        x = x0 + g.uniform(0, 8)
        while x < x1:
            hh = g.uniform(*h_rng) * (0.8 if row == 0 else 1.0)
            if not any(a <= x <= b for a, b in gaps):
                yb = base_fn(x) - (7 if row == 0 else 0) + g.uniform(-2, 2)
                u = g.random()
                if u < conifer:   # an occasional dark spire among the broadleaves
                    s.p(path([(x - hh * 0.22, yb), (x, yb - hh * 1.15), (x + hh * 0.22, yb)]), R[3] if row == 0 else R[2])
                else:
                    body, lit = (R[2], R[1]) if row == 0 else (R[1], R[0])
                    if autumn and u > 1 - 0.09:
                        lit, body = autumn
                    rw = hh * g.uniform(0.5, 0.7)
                    nl = g.randint(2, 4)
                    lobes = [(x + (k - (nl - 1) / 2) * rw * 0.7 + g.uniform(-1, 1), yb - hh * g.uniform(0.42, 0.62), rw * g.uniform(0.6, 0.8))
                             for k in range(nl)]
                    for (lx, ly, lr) in lobes:   # shade body of each lobe, down to the bench
                        s.p(smooth_path([(lx - lr, yb), (lx - lr, ly + lr * 0.2), (lx - lr * 0.55, ly - lr * 0.7), (lx, ly - lr),
                                         (lx + lr * 0.6, ly - lr * 0.65), (lx + lr, ly + lr * 0.2), (lx + lr, yb)]), body)
                    for (lx, ly, lr) in lobes:   # lit cap on the sun side of each lobe
                        cx_ = lx + L * lr * 0.22
                        s.p(smooth_path([(cx_ - lr * 0.62, ly - lr * 0.05), (cx_ - lr * 0.4, ly - lr * 0.62), (cx_ + lr * 0.05, ly - lr * 0.85),
                                         (cx_ + lr * 0.4, ly - lr * 0.5), (cx_ + lr * 0.1, ly - lr * 0.2)]), lit)
            x += hh * g.uniform(0.55, 1.1) / density
    return g


def cherry(s, x, y, h, P, T, seed, L=-1, spread=1.6, n_limbs=6, droop=0.25):
    """Yoshino cherry after Yoshida (src-16): dark branches thick at the trunk tapering to thin drooping strands,
    visible through the blossom; blossom = many small flecks in 2 pinks + a mauve shade, hung along the strands.
    P = [light, mid, mauve, deep]; T = [trunk lit, trunk shade]. (x, y) = foot."""
    g = random.Random(seed)
    if h > 60:
        s.p(smooth_path([(x - h * 0.4, y + 1), (x, y - 3), (x + h * 0.45, y + 1), (x, y + 5)]), T[1])
    top = (x + g.uniform(-0.05, 0.05) * h, y - h * 0.4)
    _limb(s, x, y + 2, top[0], top[1], h * 0.08, h * 0.05, T[1], 0.05)
    _limb(s, x - L * h * 0.015, y + 2, top[0] - L * h * 0.012, top[1], h * 0.03, h * 0.02, T[0], 0.05)
    strands = []
    for k in range(n_limbs):
        a = -math.pi / 2 + (k / (n_limbs - 1) - 0.5) * 2.4 + g.uniform(-0.15, 0.15)
        ln = h * g.uniform(0.42, 0.62) * (1.0 - 0.25 * abs(k / (n_limbs - 1) - 0.5))
        ex, ey = top[0] + math.cos(a) * ln * spread * 0.62, top[1] + math.sin(a) * ln * 0.9
        _limb(s, top[0], top[1], ex, ey, h * 0.035, h * 0.012, T[1], g.uniform(-0.12, 0.12))
        # drooping strands from the limb's outer half
        for q in range(3):
            t = g.uniform(0.45, 1.0)
            sx_, sy_ = top[0] + (ex - top[0]) * t, top[1] + (ey - top[1]) * t
            dx = math.cos(a) * h * g.uniform(0.1, 0.22)
            sx1, sy1 = sx_ + dx, sy_ + h * droop * g.uniform(0.4, 1.0)
            _limb(s, sx_, sy_, sx1, sy1, h * 0.012, h * 0.004, T[1], 0.15 * (1 if dx > 0 else -1))
            strands.append((sx_, sy_, sx1, sy1))
        strands.append((top[0] + (ex - top[0]) * 0.5, top[1] + (ey - top[1]) * 0.5, ex, ey))
    shade, mid, light = [], [], []
    for (ax, ay, bx, by) in strands:
        # blossom hangs in tight clusters along each strand (Yoshida's curtains), each cluster a mauve underside,
        # mid-pink body and a light-pink sun-side top; sky between the clusters
        for q in range(g.randint(7, 10)):
            t = g.random()
            cx_ = ax + (bx - ax) * t + g.gauss(0, h * 0.012)
            cy_ = ay + (by - ay) * t + g.gauss(0, h * 0.01)
            cr = h * g.uniform(0.022, 0.04)
            for j in range(g.randint(9, 15)):
                px = cx_ + g.gauss(0, cr * 0.55)
                py = cy_ + g.gauss(0, cr * 0.42)
                r = max(1.2, h * g.uniform(0.0075, 0.013))
                d = _patch(px, py, r, g, n=g.randint(4, 6), flat=0.85)
                if py > cy_ + cr * 0.18:
                    shade.append(d)
                elif (px - cx_) * L > -cr * 0.1 and py < cy_:
                    light.append(d)
                else:
                    mid.append(d)
    s.p(" ".join(shade), P[2])
    s.p(" ".join(mid), P[1])
    s.p(" ".join(light), P[0])


def kochia(s, x, y, r, R, seed, L=-1):
    """A kochia (summer cypress) bush, Oishi Park: a round dome built from many small flat leaf patches (deep base,
    mid body, lit sun-side cap), seated on a contact shadow. R = [lit, mid, shade, deep]. (x, y) = foot centre."""
    g = random.Random(seed)
    s.p(smooth_path([(x - r * 1.1, y + 1), (x - r * 0.3, y - 2), (x - L * r * 1.5, y + 1), (x - L * r * 0.6, y + 4), (x, y + 4)]), R[3])
    cells = []
    for q in range(int(r * 2.2) + 12):
        a = g.uniform(math.pi, 2 * math.pi)
        d = g.random() ** 0.5
        cells.append((x + math.cos(a) * r * d, y - r * 0.15 + math.sin(a) * r * 1.05 * d, r * g.uniform(0.14, 0.24), g.randint(0, 99999)))
    s.p(" ".join(_patch(px, py, rr, random.Random(sd), flat=0.8) for px, py, rr, sd in cells), R[2])
    s.p(" ".join(_patch(px + L * rr * 0.2, py - rr * 0.4, rr * 0.85, random.Random(sd + 1), flat=0.8) for px, py, rr, sd in cells
                 if py < y - r * 0.35), R[1])
    s.p(" ".join(_patch(px + L * rr * 0.3, py - rr * 0.6, rr * 0.7, random.Random(sd + 2), flat=0.7) for px, py, rr, sd in cells
                 if py < y - r * 0.6 and (px - x) * L > -r * 0.2), R[0])


def walker(s, x, y, h, robe, robe_shade, dark, skin, L=-1, facing=1, parasol=None, towel=None):
    """A Hasui-style figure (src-20): a long kimono as a tapered robe in a lit and a shade half with a dark obi, a
    small head, a white head towel or a paper parasol (wagasa: ribbed canopy in two tones over a thin shaft), sandals,
    a short cast shadow. (x, y) = feet."""
    u = h / 36.0
    f = facing
    s.p(path([(x - 3 * u, y + 0.5), (x - L * 13 * u, y + 1), (x - L * 11 * u, y + 2.6), (x - 2 * u, y + 2.6)]), dark)  # shadow
    s.p(path([(x - 4.6 * u, y), (x - 3.2 * u, y - 24 * u), (x + 3.2 * u, y - 24 * u), (x + 4.2 * u + f * 1.5 * u, y)]), robe_shade)
    lit = [(x, y), (x, y - 24 * u), ((-3.2 if L < 0 else 3.2) * u + x, y - 24 * u), ((-4.6 if L < 0 else 4.2) * u + x, y)]
    s.p(path(lit), robe)
    s.rect(x - 3.6 * u, y - 17 * u, 7.2 * u, 2.6 * u, dark)        # obi
    s.p(path([(x - 3.6 * u, y - 24 * u), (x, y - 20.5 * u), (x + 3.6 * u, y - 24 * u)]), robe_shade)  # collar V
    s.rect(x - 2.6 * u, y - 0.8 * u, 2.2 * u, 1.2 * u, dark)         # sandals
    s.rect(x + 0.6 * u, y - 0.8 * u, 2.2 * u, 1.2 * u, dark)
    s.circle(x + f * 0.4 * u, y - 27 * u, 2.7 * u, skin)
    if towel:
        s.p(path([(x - 3 * u, y - 27.5 * u), (x - 2.2 * u, y - 30.6 * u), (x + 2.6 * u, y - 30.6 * u), (x + 3.2 * u, y - 27.5 * u)]), towel)
    if parasol:
        pc, ps = parasol
        px = x - f * 2 * u
        s.p(path([(px - 0.5, y - 14 * u), (px - 0.5, y - 40 * u), (px + 0.5, y - 40 * u), (px + 0.5, y - 14 * u)]), dark)
        s.p(path([(px - 13 * u, y - 34 * u), (px, y - 42 * u), (px + 13 * u, y - 34 * u)]), pc)
        s.p(path([(px, y - 42 * u), (px + 13 * u * (1 if L < 0 else -1), y - 34 * u), (px + 6 * u * (1 if L < 0 else -1), y - 33.2 * u)]), ps)
        for r in (-8, -3, 3, 8):   # ribs
            s.p(path([(px, y - 42 * u), (px + r * u - 0.4, y - 34 * u + abs(r) * 0.05 * u), (px + r * u + 0.4, y - 34 * u + abs(r) * 0.05 * u)]), ps)


def susuki(s, x, y, h, grass, plume, dark, seed, n=9):
    """Japanese silver grass (Yoshida src-15 fine lines): a fountain of fine tapered blades (dark lower, pale upper)
    with buff feathery plumes as narrow drooping wedges of 3 strands."""
    g = random.Random(seed)
    for q in range(n):
        a = g.uniform(-0.7, 0.7)
        hh = h * g.uniform(0.55, 1.0) * (1 - 0.3 * abs(a))
        tx, ty = x + math.sin(a) * hh * 0.8 + a * hh * 0.25, y - math.cos(a * 0.8) * hh
        bx = x + g.uniform(-h * 0.06, h * 0.06)
        w = max(1.6, h * 0.018)
        ink = dark if q % 3 == 0 else grass
        s.p(smooth_path([(bx - w, y), (bx + (tx - bx) * 0.4 - w * 0.6, y - hh * 0.55), (tx, ty), (bx + (tx - bx) * 0.4 + w * 0.6, y - hh * 0.55),
                         (bx + w, y)]), ink)
        if q % 2 == 0:   # plume
            side = 1 if a >= 0 else -1
            k = h / 100.0
            for j in range(3):   # three slim strands fanning down from the tip (a fat wedge read as a petal)
                s.p(smooth_path([(tx, ty), (tx + side * (2.5 + 2 * j) * k, ty + (2 + j) * k), (tx + side * (4 + 3.2 * j) * k, ty + (15 + 4 * j) * k),
                                 (tx + side * (2 + 1.6 * j) * k, ty + (5 + 2 * j) * k)]), plume)


def reeds(s, x0, x1, y_fn, ink, ink2, seed, h=(14, 30), step=(8, 20)):
    """Reed tufts of 5-12 fine dark strokes standing in the shallows (Yoshida src-15), uneven spacing."""
    g = random.Random(seed)
    x = x0 + g.uniform(0, step[0])
    while x < x1:
        y = y_fn(x) + 1
        hh = g.uniform(*h)
        for q in range(g.randint(5, 12)):
            a = g.uniform(-0.35, 0.35)
            bh = hh * g.uniform(0.55, 1.0)
            bx = x + g.uniform(-3, 3)
            s.p(path([(bx - 1.0, y), (bx + math.sin(a) * bh, y - bh), (bx + 1.0, y)]), ink if q % 3 else ink2)
        x += g.uniform(*step) * (2.5 if g.random() < 0.2 else 1.0)


def shore_stones(s, x0, x1, y_fn, R, seed, size=(6, 11)):
    """A bead row of rounded embankment stones following the shore (Hasui src-19): body, lit top, dark joints."""
    g = random.Random(seed)
    x = x0
    while x < x1:
        w = g.uniform(*size) * (1.6 if g.random() < 0.15 else 1.0)   # c4 (audit: a row of equal ovals): a few big stones
        hh = w * g.uniform(0.5, 0.75)
        y = y_fn(x + w / 2) + g.uniform(0, 2.2)   # seated at different depths
        s.p(smooth_path([(x - 0.5, y + 1.5), (x, y - hh * 0.6), (x + w * 0.35, y - hh), (x + w * 0.75, y - hh * 0.9), (x + w + 0.5, y - hh * 0.3),
                         (x + w + 0.5, y + 1.5)]), R[3])
        s.p(smooth_path([(x + 0.8, y + 0.5), (x + 0.8, y - hh * 0.55), (x + w * 0.35, y - hh * 0.92), (x + w * 0.72, y - hh * 0.82),
                         (x + w - 0.6, y - hh * 0.25), (x + w - 0.6, y + 0.5)]), R[1])
        s.p(smooth_path([(x + w * 0.15, y - hh * 0.6), (x + w * 0.38, y - hh * 0.88), (x + w * 0.7, y - hh * 0.8), (x + w * 0.55, y - hh * 0.55)]), R[0])
        x += w + g.uniform(0.6, 1.8) + (g.uniform(6, 16) if g.random() < 0.14 else 0.0)   # and a few gaps


def toro(s, x, y, h, S, seed, L=-1, light=None):
    """A stone lantern (kasuga-doro) in 3/4 view: plinth, post, platform, fire box with its window, a hipped cap
    with upturned corners and a jewel finial; lit plane on the sun side, shade plane on the other, a cast shadow.
    S = [lit, mid, shade, deep]; light = warm window colour (night) or None. (x, y) = foot centre."""
    u = h / 120.0
    f = -L   # +1: shade side to the right

    def block(cy0, cy1, w, sw):
        # front face (lit) + side face (shade) of a hexagonal block seen 3/4
        s.p(path([(x - w / 2, cy1), (x - w / 2, cy0), (x + w / 2 - sw * (f > 0), cy0), (x + w / 2 - sw * (f > 0), cy1)]), S[0] if f > 0 else S[2])
        if f > 0:
            s.p(path([(x + w / 2 - sw, cy1), (x + w / 2 - sw, cy0), (x + w / 2, cy0 - 1.5 * u), (x + w / 2, cy1 - 1.5 * u)]), S[2])
        s.p(path([(x - w / 2, cy0), (x + w / 2 - sw, cy0), (x + w / 2, cy0 - 1.5 * u), (x - w / 2 + sw, cy0 - 1.5 * u)]), S[0])
    s.p(smooth_path([(x - 30 * u, y + 1), (x, y - 4 * u), (x + f * 55 * u, y), (x + f * 30 * u, y + 5 * u), (x - 10 * u, y + 4 * u)]), S[3])
    block(y - 10 * u, y + 1, 52 * u, 14 * u)                # plinth
    block(y - 14 * u, y - 10 * u, 40 * u, 10 * u)
    block(y - 58 * u, y - 14 * u, 15 * u, 5 * u)           # post
    s.rect(x - 7.5 * u, y - 44 * u, 15 * u, 2.2 * u, S[3])  # carved ring
    block(y - 66 * u, y - 58 * u, 44 * u, 12 * u)           # platform
    block(y - 94 * u, y - 66 * u, 32 * u, 9 * u)            # fire box
    s.rect(x - 10 * u, y - 89 * u, 13 * u, 16 * u, light or S[3])
    if light:
        s.rect(x - 10 * u, y - 82 * u, 13 * u, 1.6 * u, S[3])
    # the cap: a wide hipped roof with upturned corners, lit slope + shade slope, then the finial
    cy = y - 94 * u
    s.p(path([(x - 34 * u, cy - 1 * u), (x - 39 * u, cy - 6 * u), (x - 30 * u, cy - 5 * u), (x - 6 * u, cy - 22 * u), (x + 6 * u, cy - 22 * u),
              (x + 30 * u, cy - 5 * u), (x + 39 * u, cy - 6 * u), (x + 34 * u, cy - 1 * u)]), S[2])
    s.p(path([(x - 30 * u * (f > 0) - 0 * u, cy - 5 * u), (x - 6 * u, cy - 22 * u), (x + 1 * u, cy - 22 * u), (x - 8 * u + 30 * u * (f < 0), cy - 4 * u)]
             if f > 0 else [(x + 30 * u, cy - 5 * u), (x + 6 * u, cy - 22 * u), (x - 1 * u, cy - 22 * u), (x + 8 * u, cy - 4 * u)]), S[0])
    s.p(smooth_path([(x - 5 * u, cy - 22 * u), (x - 5 * u, cy - 26 * u), (x, cy - 33 * u), (x + 5 * u, cy - 26 * u), (x + 5 * u, cy - 22 * u)]), S[1])
    s.p(path([(x - 34 * u, cy - 1 * u), (x + 34 * u, cy - 1 * u), (x + 30 * u, cy + 1.5 * u), (x - 30 * u, cy + 1.5 * u)]), S[3])


def pagoda(s, x, y, h, V, Rf, D, L=-1, light=None, seed=5):
    """Chureito-style five-storey pagoda in 3/4 view: vermilion storeys (lit front, shade side), each under a wide
    dark-tiled roof whose eaves sweep up at the corners (lit roof slope + shade slope + dark underside band), a
    balcony rail line, then the sorin spire with rings. V = [verm lit, verm mid, verm shade], Rf = [roof lit, roof
    shade], D = deep ink; light = window glow (night) or None. (x, y) = foot centre; h = total height."""
    u = h / 100.0
    f = -L
    base_w = 22 * u
    yy = y
    s.p(path([(x - base_w * 0.9, y + 1), (x - base_w * 0.8, y - 3 * u), (x + base_w * 0.8, y - 3 * u), (x + base_w * 0.9, y + 1)]), D)  # stone podium
    yy -= 3 * u
    for i in range(5):
        w = base_w * (1 - 0.13 * i)
        sh = 9.5 * u * (1 - 0.06 * i)
        sw = w * 0.3
        fx0, fx1 = (x - w / 2, x + w / 2 - sw) if f > 0 else (x - w / 2 + sw, x + w / 2)
        s.rect(fx0, yy - sh, fx1 - fx0, sh, V[0])                        # lit front wall
        s.rect(fx1 if f > 0 else x - w / 2, yy - sh, sw, sh, V[2])        # shade side wall
        s.rect(fx0, yy - sh * 0.42, fx1 - fx0, max(0.8, 0.9 * u), V[2])  # balcony rail line
        # door/window bays: dark (lit at night)
        bw = (fx1 - fx0) / 3
        for b in range(3):
            if b == 1 or i == 0:
                s.rect(fx0 + bw * b + bw * 0.25, yy - sh * 0.92, bw * 0.5, sh * 0.42, light if (light and b == 1) else D)
        yy -= sh
        # the roof: eave line sweeping up at both ends, lit/shade slopes, dark underside band
        ew = w * 0.9 + 8 * u
        rise = 5.0 * u
        tip = 4.6 * u
        # c2: angular, concave eaves with sharp upturned corners (the smoothed outline read as grey saucers)
        s.p(path([(x - ew, yy - tip), (x - ew * 0.82, yy - 0.3 * u), (x + ew * 0.82, yy - 0.3 * u), (x + ew, yy - tip),
                  (x + ew * 0.86, yy + 1.5 * u), (x - ew * 0.86, yy + 1.5 * u)]), D)
        top = yy - rise - tip * 0.3
        s.p(path([(x - ew - 0.8 * u, yy - tip - 0.9 * u), (x - ew * 0.8, yy - tip * 0.42), (x - w * 0.34, top), (x + w * 0.34, top),
                  (x + ew * 0.8, yy - tip * 0.42), (x + ew + 0.8 * u, yy - tip - 0.9 * u), (x + ew * 0.82, yy - 0.3 * u),
                  (x - ew * 0.82, yy - 0.3 * u)]), Rf[1])
        ridge = x + f * w * 0.1
        s.p(path([(x - f * (ew + 0.8 * u), yy - tip - 0.9 * u), (x - f * ew * 0.8, yy - tip * 0.42), (x - f * w * 0.34, top),
                  (ridge, top), (ridge + f * ew * 0.12, yy - 0.5 * u), (x - f * ew * 0.82, yy - 0.3 * u)]), Rf[0])
        yy = top
    # sorin spire: base, nine rings, finial
    s.rect(x - 1.6 * u, yy - 24 * u, 3.2 * u, 24 * u, D)
    for r in range(9):
        s.rect(x - 2.8 * u, yy - 4 * u - r * 2.2 * u, 5.6 * u, 0.9 * u, D)
    s.p(smooth_path([(x - 1.8 * u, yy - 24 * u), (x, yy - 29 * u), (x + 1.8 * u, yy - 24 * u)]), D)


def torii(s, x, y, h, V, D, L=-1, refl=None, top="#4a4a58"):
    """A vermilion torii: two slightly splayed pillars (lit/shade halves) on black footings, the nuki tie beam, the
    gakuzuka strut, the shimaki under the black kasagi lintel whose ends sweep up. V = [lit, mid, shade]."""
    u = h / 100.0
    f = -L
    half = 34 * u
    pw = 7.5 * u
    for sgn in (-1, 1):
        bx = x + sgn * half
        tx = x + sgn * (half - 2.5 * u)
        s.p(path([(bx - pw / 2, y), (tx - pw * 0.42, y - h + 12 * u), (tx + pw * 0.42, y - h + 12 * u), (bx + pw / 2, y)]), V[0])
        s.p(path([(bx + f * pw * 0.05, y), (tx + f * pw * 0.05, y - h + 12 * u), (tx + f * pw * 0.42, y - h + 12 * u), (bx + f * pw / 2, y)]), V[2])
        s.p(path([(bx - pw * 0.62, y + 1), (bx - pw * 0.55, y - 7 * u), (bx + pw * 0.55, y - 7 * u), (bx + pw * 0.62, y + 1)]), D)
        if refl:   # a reflection broken by ripple gaps (a solid bar read as the pillar standing on a post)
            for (a_, b_, dx_) in ((0.0, 0.17, 0.0), (0.19, 0.3, 1.0)):
                s.p(path([(bx - pw / 2 + dx_, y + 2 + h * a_), (bx + pw / 2 + dx_, y + 2 + h * a_), (bx + pw * 0.45 + dx_, y + 2 + h * b_),
                          (bx - pw * 0.45 + dx_, y + 2 + h * b_)]), refl)
    # nuki tie beam (ends poke out), lit top edge
    ny = y - h + 30 * u
    s.rect(x - half - 9 * u, ny, 2 * (half + 9 * u), 5.5 * u, V[1])
    s.rect(x - half - 9 * u, ny, 2 * (half + 9 * u), 1.6 * u, V[0])
    s.rect(x - 3 * u, y - h + 16 * u, 6 * u, ny - (y - h + 16 * u), V[2])   # gakuzuka strut
    # shimaki (vermilion) under the kasagi (black), both sweeping up at the ends
    ky = y - h + 12 * u
    s.p(smooth_path([(x - half - 13 * u, ky - 3 * u), (x, ky + 0.5 * u), (x + half + 13 * u, ky - 3 * u), (x + half + 12 * u, ky + 2.5 * u),
                     (x, ky + 5 * u), (x - half - 12 * u, ky + 2.5 * u)]), V[1])
    # c2: the kasagi as a heavy black beam whose ends sweep up to sharp tips (the smooth curve read as a banana),
    # with a lit top edge
    s.p(path([(x - half - 22 * u, ky - 13 * u), (x - half - 10 * u, ky - 7.5 * u), (x, ky - 5.5 * u), (x + half + 10 * u, ky - 7.5 * u),
              (x + half + 22 * u, ky - 13 * u), (x + half + 19 * u, ky - 5.5 * u), (x + half + 8 * u, ky - 1.5 * u), (x, ky + 0.2 * u),
              (x - half - 8 * u, ky - 1.5 * u), (x - half - 19 * u, ky - 5.5 * u)]), D)
    s.p(path([(x - half - 20 * u, ky - 12.2 * u), (x - half - 10 * u, ky - 7.5 * u), (x, ky - 5.5 * u), (x + half + 10 * u, ky - 7.5 * u),
              (x + half + 20 * u, ky - 12.2 * u), (x + half + 10 * u, ky - 6.0 * u), (x, ky - 4.2 * u), (x - half - 10 * u, ky - 6.0 * u)]), top)


def rowboat(s, x, y, w, Wd, D, seed, flip=1, rower=None, refl=None):
    """A wooden rowboat in 3/4 view: dark hull with a lit plank line and gunwale, the pale inside showing, a thwart,
    a rower (coat + hat) and an oar in the water. Wd = [wood lit, wood mid, wood shade]. (x, y) = waterline centre."""
    g = random.Random(seed)
    k = w / 40.0
    bow, stern = x + flip * w / 2, x - flip * w / 2
    # c2: a wasen-like hull: sheer rising to a raised pointed bow, a low square stern, a rounded bottom; the rower sits
    # INSIDE (drawn before the hull side, so the gunwale hides his lower body; he floated above it before)
    gun = [(stern, y - 6 * k), (x, y - 6.8 * k), (x + flip * w * 0.32, y - 8.0 * k), (bow + flip * 4 * k, y - 12 * k)]
    hull = gun + [(bow - flip * 1 * k, y - 4.5 * k), (x + flip * w * 0.3, y + 0.6 * k), (x - flip * w * 0.36, y + 0.8 * k),
                  (stern + flip * 0.5 * k, y - 1.5 * k)]
    if refl:   # the hull's dark reflection, short and broken
        s.p(path([(x - w * 0.42, y + 1.2), (x + w * 0.4, y + 1.2), (x + w * 0.32, y + 3.6 * k), (x - w * 0.34, y + 3.6 * k)]), refl)
        s.p(path([(x - w * 0.22, y + 4.6 * k), (x + w * 0.2, y + 4.6 * k), (x + w * 0.14, y + 5.8 * k), (x - w * 0.16, y + 5.8 * k)]), refl)
    s.p(path([(stern, y - 6 * k), (x, y - 6.8 * k), (x + flip * w * 0.32, y - 8.0 * k), (bow + flip * 2 * k, y - 10 * k),
              (x + flip * w * 0.25, y - 10.2 * k), (x - flip * w * 0.38, y - 8.4 * k)]), Wd[0])  # the pale inside
    if rower:
        coat, hat = rower
        rx = x - flip * w * 0.08
        s.p(path([(rx + flip * 1 * k, y - 14 * k), (rx + flip * 2.4 * k, y - 15 * k), (x + flip * w * 0.62, y + 3 * k), (x + flip * w * 0.6, y + 3.8 * k)]), D)
        s.p(smooth_path([(rx - 3.5 * k, y - 6 * k), (rx - 3 * k, y - 16 * k), (rx, y - 18 * k), (rx + 3 * k, y - 16 * k), (rx + 3.5 * k, y - 6 * k)]), coat)
        s.circle(rx, y - 20 * k, 2.3 * k, D)
        s.p(path([(rx - 5.5 * k, y - 20 * k), (rx, y - 24.5 * k), (rx + 5.5 * k, y - 20 * k)]), hat)
    s.p(path(hull), Wd[2])
    s.p(path(gun + [(bow + flip * 2.2 * k, y - 9.4 * k), (x + flip * w * 0.32, y - 5.8 * k), (x, y - 4.6 * k), (stern + flip * 0.6 * k, y - 3.9 * k)]), Wd[1])  # gunwale strake
    s.p(path([(stern + flip * 1.5 * k, y - 2.2 * k), (x, y - 2.8 * k), (x + flip * w * 0.34, y - 3.4 * k), (x + flip * w * 0.33, y - 2.4 * k),
              (x, y - 1.8 * k), (stern + flip * 1.8 * k, y - 1.3 * k)]), Wd[1])  # a lower plank line


def minka(s, x, y, w, K, seed, L=-1, light=None, storeys=1):
    """A lake-shore house in 3/4 view (Hasui src-19): white plaster walls in a dark timber frame (lit gable end +
    shaded long side), a grey-tiled irimoya (hip-and-gable) roof: hipped lower slopes with upturned eave corners,
    a small gable on top, fine horizontal tile grain, a dark ridge cap, and the eave's shadow band on the wall.
    K: dict with plaster [lit, shade], timber, tile [lit, mid, shade], deep. (x, y) = front-left foot."""
    g = random.Random(seed)
    f = -L
    P, Tm, Tl, D = K["plaster"], K["timber"], K["tile"], K["deep"]
    ge = w * 0.42            # gable-end width (front, lit when sun from the left)
    ls = w * 0.58            # long side (shade)
    hh = w * (0.32 + 0.22 * (storeys - 1))
    dep = w * 0.12           # 3/4 depth offset of the far corner
    gx0, gx1 = x, x + ge
    lx1 = gx1 + ls
    s.p(path([(x - 3, y + 1), (lx1 + w * 0.2, y + 1), (lx1 + w * 0.1, y + 4), (x, y + 4)]), D)  # contact shadow
    # walls: gable end (lit), long side (shade, recedes up by dep)
    s.p(path([(gx0, y), (gx0, y - hh), (gx1, y - hh), (gx1, y)]), P[0] if f > 0 else P[1])
    s.p(path([(gx1, y), (gx1, y - hh), (lx1, y - hh - dep), (lx1, y - dep)]), P[1] if f > 0 else P[0])
    # timber frame: posts, a sill and a mid rail (dark lines)
    tw = max(1.2, w * 0.028)
    for px in (gx0, gx1 - tw):
        s.rect(px, y - hh, tw, hh, Tm)
    for t in (0.33, 0.66, 1.0):
        px = gx1 + ls * t - tw
        s.p(path([(px, y - dep * t), (px, y - hh - dep * t), (px + tw, y - hh - dep * t), (px + tw, y - dep * t)]), Tm)
    s.p(path([(gx0, y - 1), (gx1, y - 1), (lx1, y - dep - 1), (lx1, y - dep + tw * 0.8), (gx1, y + tw * 0.8), (gx0, y + tw * 0.8)]), Tm)
    for r in range(storeys):
        ry = y - hh * (r + 0.55) / storeys
        s.rect(gx0, ry, ge, tw * 0.8, Tm)
        # windows on the long side: dark (night: warm) lattice openings, and a door on the gable end
        for q in range(2):
            t0 = 0.12 + q * 0.42
            wx0 = gx1 + ls * t0
            ww = ls * 0.22
            wy = ry - hh / storeys * 0.32
            s.p(path([(wx0, wy - dep * t0), (wx0 + ww, wy - dep * (t0 + 0.22)), (wx0 + ww, wy + hh / storeys * 0.22 - dep * (t0 + 0.22)),
                      (wx0, wy + hh / storeys * 0.22 - dep * t0)]), light if (light and g.random() < 0.8) else D)
    s.rect(gx0 + ge * 0.3, y - hh * 0.48 / storeys, ge * 0.32, hh * 0.48 / storeys, D)
    # roof: hipped lower part over both walls, eaves overhanging, corners swept up
    ov = w * 0.13
    ey = y - hh
    rh = w * 0.4
    A = (gx0 - ov, ey + ov * 0.2)            # front-left eave corner (swept up)
    B = (gx1 + ov * 0.3, ey + ov * 0.35)     # front corner (nearest)
    C = (lx1 + ov, ey - dep + ov * 0.1)      # far eave corner
    R1 = (gx0 + ge * 0.5, ey - rh)           # ridge start over the gable end
    R2 = (lx1 - ls * 0.25, ey - dep - rh)    # ridge end
    s.p(path([(A[0], A[1] + w * 0.035), (B[0], B[1] + w * 0.035), (C[0], C[1] + w * 0.035), C, B, A]), D)   # eave underside/shadow band
    s.p(path([A, (A[0] - ov * 0.25, A[1] - ov * 0.35), R1, (gx1 - ge * 0.05, ey - rh * 0.55), B]), Tl[0] if f > 0 else Tl[2])   # hip end
    s.p(path([B, (gx1 - ge * 0.05, ey - rh * 0.55), R1, R2, (C[0] + ov * 0.25, C[1] - ov * 0.35), C]), Tl[1] if f > 0 else Tl[0])
    # small gable (irimoya) on the hip end: a white triangle with a dark timber edge
    s.p(path([(R1[0] - ge * 0.16, R1[1] + rh * 0.42), R1, (R1[0] + ge * 0.16, R1[1] + rh * 0.42)]), Tm)
    s.p(path([(R1[0] - ge * 0.12, R1[1] + rh * 0.38), (R1[0], R1[1] + rh * 0.06), (R1[0] + ge * 0.12, R1[1] + rh * 0.38)]), Tl[2])
    # tile grain: fine horizontal lines on the long slope, parallel to the eave
    for q in range(1, 5):
        t = q / 5.0
        p0 = (B[0] + (R1[0] - B[0]) * t * 0.9 + ge * 0.04, B[1] + (R1[1] - B[1]) * t)
        p1 = (C[0] + (R2[0] - C[0]) * t, C[1] + (R2[1] - C[1]) * t)
        s.p(path([p0, p1, (p1[0], p1[1] + max(0.7, w * 0.012)), (p0[0], p0[1] + max(0.7, w * 0.012))]), Tl[2])
    s.p(path([(R1[0] - 1, R1[1] - w * 0.02), (R2[0] + 1, R2[1] - w * 0.02), (R2[0] + 1, R2[1] + w * 0.012), (R1[0] - 1, R1[1] + w * 0.012)]), D)  # ridge cap
