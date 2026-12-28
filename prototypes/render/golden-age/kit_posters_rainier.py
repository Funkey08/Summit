"""Rainier detail kit after real 1920s-30s Northwest posters (Track G cycle 3, g-details-a-rainier).

Grammar taken from the posters (REF/_poster/details-golden-age): Krollmann's Northern Pacific *Rainier National
Park* (src-27: Cascade slopes as layered stands of narrow spires, lit tips on the sun side, gullies between stands),
C. Don Powell's WPA *Lassen* (src-24: a dark conifer wall carried by lit trunk/edge marks), the 1912 railroad ad
(src-23: framing fir boughs), Krollmann's *Mt. St. Helens* (src-28: shore bushes over a mirror lake), and the
Reflection Lakes photos (REF/rainier ref-1..4: subalpine fir/mountain hemlock islands, lupine, paintbrush,
avalanche lilies, boulders, the Wonderland Trail at the shore).
New functions only (kit_posters.py is edited on another branch); all shapes are flat inks, no alpha.
"""
import math
import random

from poster import path, smooth_path, blob
from galib import mix
import kit_posters as kp

# subalpine fir (lit, mid, shade, deep) + hemlock (bluer) + meadow ramps per time of day
RINKS = {
    "noon": dict(
        fir=["#6c9056", "#44664a", "#2c4a3c", "#1a2e2a"],
        fir_far=["#5e8064", "#4a6a5a", "#3a5650", "#2e4646"],
        fir_sun=["#8aa45a", "#62804a", "#3e5c40", "#24382c"],
        hemlock=["#5f8268", "#3e5e52", "#2a4442", "#182c2e"],
        meadow=["#9cac52", "#7e9040", "#627334", "#46542a"],
        lupine=["#8c78cc", "#5f4f9e"], brush=["#d0466a", "#a03054"], lily=["#fbf8ec", "#f0cc48"],
        board=["#c8a272", "#9c764e", "#6c4e36", "#43302a"],
        marmot=["#c89a66", "#9a6e48", "#5e4232", "#2e2220"],
        deer=["#b07a4c", "#875a38", "#5a3c2c", "#2e2220"],
        coat="#c0503a", coat2="#8a3428", skin="#e8b890", lamp=None),
    "night": dict(
        fir=["#3c4c80", "#252e5c", "#181d44", "#0e112e"],
        fir_far=["#343e70", "#283062", "#1e2452", "#161a44"],
        fir_sun=["#46548a", "#2c3462", "#1c2148", "#10132e"],
        hemlock=["#384678", "#222a56", "#161a40", "#0d102a"],
        meadow=["#30386a", "#242a5a", "#1a1f4a", "#12153a"],
        lupine=["#55559a", "#3a3a78"], brush=["#5c3e7a", "#43305e"], lily=["#b8bee8", "#8a8cbc"],
        board=["#5a5c8c", "#40426e", "#2a2c52", "#1a1c3c"],
        marmot=["#4e4e80", "#36386a", "#242650", "#14163a"],
        deer=["#4a4a7c", "#323468", "#22244c", "#14163a"],
        coat="#4a3e6e", coat2="#2e2a52", skin="#8a86b0", lamp="#ffd27a"),
}


def _dawn():
    from galib import mix
    out = {}
    for k, v in RINKS["noon"].items():
        if isinstance(v, list):
            out[k] = [mix(c, "#4e3a6a", 0.42) for c in v]
        elif isinstance(v, str):
            out[k] = mix(v, "#4e3a6a", 0.3)
        else:
            out[k] = v
    return out


RINKS["dawn"] = _dawn()


# ---------------------------------------------------------------- trees
def fir_spire(s, x, y, h, R, seed, L=1, w=0.2, nod=0.0):
    """Subalpine fir (Krollmann src-27, ref-1): a very narrow spire of short drooping branch tiers, dense, the sun
    side lit; a ragged leader. `nod` > 0 bends the leader over (mountain hemlock's drooping top)."""
    g = random.Random(seed)
    if h < 26:
        kp.tiered_conifer(s, x, y, h, R, R, seed, L, w=w * 1.25, tiers=max(3, int(h / 6)), trunk=False)
        return
    n = max(5, min(14, int(h / 7)))
    hw = h * w
    # the silhouette first (shade), so tier gaps never show sky through the spire
    right = [(x, y - h)]
    for i in range(n):
        t = (i + 1) / n
        yt = y - h + h * t
        ww = hw * (0.18 + 0.82 * t ** 0.85) * g.uniform(0.82, 1.12)
        right += [(x + ww, yt + g.uniform(0, 2.2)), (x + ww * g.uniform(0.5, 0.7), yt - h / n * 0.2)]
    right = right[:-1] + [(x + hw * 0.3, y + 1)]
    left = [(2 * x - px + g.uniform(-1.5, 1.5) * (i % 2), py + g.uniform(-1, 1)) for i, (px, py) in enumerate(right[1:][::-1])]
    s.p(path(right + left), R[2])
    # lit tiers on the sun side and mid tiers on the far side (drooping wings, each its own size)
    for i in range(n):
        t = (i + 1) / n
        yt = y - h + h * t - h / n * 0.9
        th = h / n * g.uniform(1.0, 1.35)
        ww = hw * (0.18 + 0.82 * t ** 0.85) * g.uniform(0.75, 1.0)
        for side in (-1, 1):
            lit = side == (1 if L > 0 else -1)
            if not lit and g.random() < 0.45:
                continue
            wx = ww * (g.uniform(0.85, 1.05) if lit else g.uniform(0.5, 0.8))
            tip = (x + side * wx, yt + th * g.uniform(0.85, 1.05))
            s.p(path([(x + side * 0.6, yt), (x + side * wx * 0.5, yt + th * 0.3), tip,
                      (x + side * wx * 0.55, yt + th * 0.72), (x + side * 0.6, yt + th * 0.55)]), R[0] if lit else R[1])
    # deep underside notches on the shade side (the drooping tier shadows)
    for i in range(1, n, 2):
        t = (i + 1) / n
        yt = y - h + h * t
        ww = hw * (0.18 + 0.82 * t ** 0.85) * 0.8
        sd = -1 if L > 0 else 1
        s.p(path([(x + sd * 0.5, yt - h / n * 0.4), (x + sd * ww, yt + 1), (x + sd * ww * 0.45, yt + h / n * 0.25)]), R[3])
    # leader: ragged spike; hemlock nods over
    lw = max(1.6, h * 0.018)
    tipx = x + nod * h * 0.07
    s.p(path([(x - lw, y - h + h * 0.06), (x - lw * 0.3, y - h - h * 0.04), (tipx, y - h - h * 0.07),
              (tipx + nod * h * 0.03 + 0.8, y - h - h * 0.05 + nod * h * 0.03), (x + lw, y - h + h * 0.07)]), R[2])


def spire_stand(s, x0, x1, base_fn, h_rng, R, seed, L=1, step=(6, 13), w=(0.17, 0.24), gaps=(), clump=0.0,
                hemlock=None, bench=True, groups=None):
    """A layered stand of spires (src-27/src-24): a bench mass under the crowns, then spires of uneven spacing and
    height in two sub-rows; trees cluster into groups with clearings when `clump` > 0; every ~5th is a hemlock."""
    g = random.Random(seed)
    if bench:
        edges = [x0] + [v for ab in gaps for v in ab] + [x1]
        for a, b in zip(edges[::2], edges[1::2]):
            if b - a < 10:
                continue
            xs_ = [a + (b - a) * i / 16 for i in range(17)]
            top = [(xx, base_fn(xx) - h_rng[0] * g.uniform(0.35, 0.75)) for xx in xs_]
            s.p(smooth_path([(a - 2, base_fn(a) + 4)] + top + [(b + 2, base_fn(b) + 4)] +
                            [(xx, base_fn(xx) + 6) for xx in xs_[::-1]]), R[3])
    trees = []
    for row in range(2):
        x = x0 + g.uniform(0, step[1])
        grp = g.uniform(0, 6.28)
        while x < x1:
            dens = 1.0 if clump <= 0 else (0.5 + 0.5 * math.sin(x / 47.0 + grp + row)) ** (1 + clump * 2)
            if not any(a <= x <= b for a, b in gaps) and g.random() < 0.35 + 0.65 * dens:
                hh = g.uniform(*h_rng) * (0.78 if row == 0 else 1.0) * (g.uniform(1.25, 1.5) if g.random() < 0.08 else 1.0)
                hh *= 0.7 + 0.3 * dens
                yb = base_fn(x) - (h_rng[0] * 0.25 if row == 0 else 0) + g.uniform(-2, 2)
                trees.append((row, x, yb, hh, g.randint(0, 999999), g.random()))
            x += g.uniform(*step)
    for row, x, yb, hh, sd, r in trees:
        Rr = R if row else [R[1], R[2], R[3], R[3]]
        if groups is not None:   # stands by species/light in groups along the slope, not per-tree confetti
            gv = math.sin(x / 83.0 + seed * 1.7) + 0.6 * math.sin(x / 31.0 + seed)
            if gv > 1.05 and groups.get("sunlit"):
                Rr = groups["sunlit"] if row else [groups["sunlit"][1], R[2], R[3], R[3]]
            hem = hemlock is not None and (gv < -0.95 or r < 0.06)
        else:
            hem = hemlock is not None and r < 0.2
        fir_spire(s, x, yb, hh, (hemlock if row else [hemlock[1], hemlock[2], hemlock[3], hemlock[3]]) if hem else Rr,
                  sd, L, w=random.Random(sd).uniform(*w), nod=(1.0 if hem else 0.0))
    return trees


# ---------------------------------------------------------------- meadow plants
def lupine(s, x, y, h, cols, leaf, seed, L=1):
    """Broadleaf lupine clump: a palmate leaf mound and 3-6 tapering flower spikes of stacked whorls."""
    g = random.Random(seed)
    s.p(smooth_path([(x - h * 0.55, y + 1), (x - h * 0.35, y - h * 0.3), (x, y - h * 0.38), (x + h * 0.38, y - h * 0.28),
                     (x + h * 0.6, y + 1)]), leaf[2])
    s.p(smooth_path([(x + L * h * 0.05, y - h * 0.34), (x + L * h * 0.35, y - h * 0.3), (x + L * h * 0.55, y),
                     (x + L * h * 0.1, y - h * 0.1)]), leaf[1])
    for j in range(g.randint(3, 6)):
        sx = x + g.uniform(-0.4, 0.4) * h
        sh = h * g.uniform(0.7, 1.1)
        base = y - h * 0.25
        k = max(3, int(sh / 4))
        for q in range(k):   # whorls: narrowing toward the tip, lit on the sun side
            t = q / k
            yy = base - sh * t
            ww = (h * 0.11) * (1 - 0.7 * t) + 1.2
            s.p(smooth_path([(sx - ww, yy), (sx, yy - sh / k * 1.3), (sx + ww, yy), (sx, yy + 1.2)]), cols[1])
            s.p(smooth_path([(sx + L * 0.2, yy - sh / k * 1.1), (sx + L * ww, yy - 0.3), (sx + L * 0.4, yy + 0.5)]), cols[0])


def paintbrush(s, x, y, h, cols, leaf, seed, L=1):
    """Magenta paintbrush: 2-4 upright stems with a ragged bract head (lit side + shade side)."""
    g = random.Random(seed)
    for j in range(g.randint(2, 4)):
        sx = x + g.uniform(-0.35, 0.35) * h
        sh = h * g.uniform(0.75, 1.1)
        s.p(path([(sx - 1.2, y), (sx - 0.6, y - sh * 0.62), (sx + 0.6, y - sh * 0.62), (sx + 1.2, y)]), leaf[2])
        hw = h * 0.05 + 1.2
        top = y - sh
        hl = sh * 0.55   # head: an upright ragged spike of bracts (a smooth cup read as a tulip)
        lft, rgt = [], []
        for q in range(7):
            u = q / 6.0
            yy = top + hl * u
            ww = hw * (0.3 + 0.7 * math.sin(math.pi * min(1.0, 0.2 + u * 0.6)))
            lft.append((sx - ww - (1.6 if q % 2 else 0), yy))
            rgt.append((sx + ww + (1.6 if q % 2 == 0 else 0), yy + 0.8))
        s.p(path([(sx, top - 2)] + rgt + [(sx, top + hl + 1)] + lft[::-1]), cols[1])
        s.p(path([(sx, top - 2)] + ([(x_, y_) for x_, y_ in (rgt if L > 0 else lft)][:4]) + [(sx + L * 0.3, top + hl * 0.8)]), cols[0])


def lily_drift(s, cx, cy, w, h, cols, seed, n=10):
    """Avalanche lily drift: small nodding six-petal stars (white, yellow heart) in touching clusters."""
    g = random.Random(seed)
    for k in range(n):
        u, v = g.uniform(-1, 1), g.uniform(-1, 1)
        if u * u + v * v > 1:
            continue
        x, y = cx + u * w / 2, cy + v * h / 2
        for q in range(g.randint(2, 4)):
            px, py = x + g.uniform(-5, 5), y + g.uniform(-1.5, 1.5)
            r = g.uniform(2.2, 3.4)
            pts = []
            for a in range(6):
                ang = a * math.pi / 3 + g.uniform(-0.2, 0.2) + math.pi / 2
                pts += [(px + r * math.cos(ang), py + r * 0.75 * math.sin(ang)),
                        (px + r * 0.35 * math.cos(ang + 0.52), py + r * 0.3 * math.sin(ang + 0.52))]
            s.p(path(pts), cols[0])
            s.circle(px, py - 0.4, r * 0.3, cols[1])


# ---------------------------------------------------------------- ground and life
def boulder(s, x, y, w, h, K, seed, L=1, shadow_ink=None):
    """kit_posters.rock without its one repeated crack slash (reviewers: 'same slash on every boulder'): each
    boulder gets its own crack set: a forked crack, a bedding ledge with a lit lip, or a notch at the top edge."""
    kp.rock(s, x, y, w, h, K, seed, L, tufts=True, cracks=0, shadow_ink=shadow_ink)
    g = random.Random(seed * 7 + 3)
    R = K["rock"]
    kinds = g.sample(["fork", "ledge", "notch"], g.randint(1, 2))
    for kind in kinds:
        if kind == "fork":
            cx, cy = x + g.uniform(-0.25, 0.2) * w, y - h * g.uniform(0.25, 0.4)
            for ex, ey in ((cx + g.uniform(-0.18, -0.05) * w, y - h * g.uniform(0.72, 0.85)),
                           (cx + g.uniform(0.05, 0.2) * w, y - h * g.uniform(0.65, 0.8)),
                           (cx + g.uniform(-0.05, 0.08) * w, y - 2)):
                s.p(path([(cx - 1.2, cy), (ex, ey), (cx + 1.4, cy + 0.6)]), R[3])
        elif kind == "ledge":   # a bedding step on the front plane: a tapering dark wedge under a tapering lit lip
            ly = y - h * g.uniform(0.38, 0.52)
            x0_ = x - w * g.uniform(0.38, 0.45)
            x1_ = x0_ + w * g.uniform(0.28, 0.4)
            tl = g.uniform(-0.1, 0.02)
            y1_ = ly + (x1_ - x0_) * tl
            s.p(path([(x0_, ly - 0.5), ((x0_ + x1_) / 2, (ly + y1_) / 2 + 0.6), (x1_, y1_ + 1.2),
                      ((x0_ + x1_) / 2 - 2, (ly + y1_) / 2 + 3.4), (x0_ + 1, ly + 4.6)]), R[2])
            s.p(path([(x0_ + 1, ly - 0.6), (x1_ - 2, y1_ + 0.4), ((x0_ + x1_) / 2, (ly + y1_) / 2 - 1.8),
                      (x0_ + 2, ly - 2.6)]), R[0])
        else:
            nx = x + g.uniform(-0.15, 0.15) * w
            ny = y - h * g.uniform(0.8, 0.92)
            s.p(path([(nx - 4, ny), (nx + 1, ny + h * 0.22), (nx + 4, ny + 0.5)]), R[3])


def bank_band(s, x0, x1, top_fn, y_bot, M, seed, L=1, calm=None):
    """Meadow bank: flat meadow ink, rolling swells with lit sun-side caps and a crayon grain along the slope.
    `calm(x, y)` -> True keeps a region plain (the poster's calm foot under the plan line)."""
    g = random.Random(seed)
    calm = calm or (lambda x, y: False)
    xs = [x0 + (x1 - x0) * i / 40 for i in range(41)]
    d = smooth_path([(x, top_fn(x)) for x in xs], close=False) + f" L{x1},{y_bot} L{x0},{y_bot} Z"
    s.p(d, M[1])
    for q in range(int((x1 - x0) / 55)):
        x = x0 + g.uniform(0, x1 - x0)
        yt = top_fn(x)
        t = g.uniform(0.05, 0.95)
        y = yt + (y_bot - yt) * t
        if calm(x, y):
            continue
        kp.hummock(s, x, y, g.uniform(40, 80) * (0.6 + t), g.uniform(5, 9) * (0.6 + t), M, M[2], g.randint(0, 99999), -L)
    kp.crayon(s, d, (x0, min(top_fn(x0), top_fn(x1)) - 60, x1, y_bot), M[2], seed + 1, step=13, ln=(12, 26), wd=3.0,
              slope=0.05, density=0.45, fade=lambda x, y: 0.0 if calm(x, y) else 1.0)
    return d


def boardwalk(s, pts, w0, w1, B, L=1):
    """The Wonderland Trail boardwalk along the shore: a plank ribbon with plank joints (>= 2 units), a lit edge
    and a dark shadow under its near side."""
    n = len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        t = i / (n - 1)
        w = w0 + (w1 - w0) * t
        a, b = pts[min(i + 1, n - 1)], pts[max(i - 1, 0)]
        dx, dy = a[0] - b[0], a[1] - b[1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        left.append((x + nx * w / 2, y + ny * w / 2))
        right.append((x - nx * w / 2, y - ny * w / 2))
    lo = left if left[0][1] > right[0][1] else right
    hi = right if lo is left else left
    s.p(path([(x, y + 1) for x, y in lo] + [(x, y + 3 + w0 * 0.06) for x, y in lo[::-1]]), B[2])
    s.p(path(left + right[::-1]), B[1])
    # plank joints across the ribbon, spaced by its width (perspective)
    tot = 0.0
    segs = []
    for i in range(n - 1):
        segs.append(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    acc, i, out = 0.0, 0, []
    pos = 0.0
    while i < n - 1:
        t = i / (n - 1)
        w = w0 + (w1 - w0) * t
        pos += max(7.0, w * 0.95)   # c3 foot measure: plank joints every ~one plank width (0.42 read as a comb)
        while i < n - 1 and acc + segs[i] < pos:
            acc += segs[i]
            i += 1
        if i >= n - 1:
            break
        u = (pos - acc) / segs[i]
        lx, ly = left[i][0] + (left[i + 1][0] - left[i][0]) * u, left[i][1] + (left[i + 1][1] - left[i][1]) * u
        rx, ry = right[i][0] + (right[i + 1][0] - right[i][0]) * u, right[i][1] + (right[i + 1][1] - right[i][1]) * u
        jw = max(1.2, w * 0.06)
        out.append(path([(lx, ly), (rx, ry), (rx + jw, ry), (lx + jw, ly)]))
    from galib import mix
    s.p(" ".join(out), mix(B[1], B[2], 0.55))
    s.p(path(hi + [(x + (lx - x) * 0.18, y + (ly - y) * 0.18) for (x, y), (lx, ly) in zip(hi[::-1], lo[::-1])]), B[0])
    return left, right


def marmot(s, x, y, h, R, seed, L=1, facing=1, upright=True):
    """Hoary marmot sitting up on a rock (bigger than true): pear body, head, ears, a lit back/flank, dark tail."""
    f = facing
    u = h / 20.0
    s.p(smooth_path([(x - f * 5 * u, y), (x - f * 9 * u, y - 2 * u), (x - f * 10 * u, y + 1)]), R[3])  # tail
    body = [(x - 5.5 * u, y + 0.5), (x - 6 * u, y - 7 * u), (x - 3.5 * u, y - 14 * u), (x + f * 0.5 * u, y - 15 * u),
            (x + 4 * u, y - 10 * u), (x + 5.5 * u, y - 3 * u), (x + 4.5 * u, y + 0.5)]
    s.p(smooth_path(body), R[1])
    s.p(smooth_path([(x + L * 1 * u, y - 14.5 * u), (x + L * 4 * u, y - 10 * u), (x + L * 5.5 * u, y - 3 * u),
                     (x + L * 3.5 * u, y), (x + L * 2 * u, y - 7 * u)]), R[0])
    s.p(smooth_path([(x - L * 5.6 * u, y), (x - L * 5.8 * u, y - 6 * u), (x - L * 3 * u, y - 4 * u), (x - L * 2 * u, y)]), R[2])
    hx, hy = x + f * 1.5 * u, y - 17.5 * u
    s.p(blob(hx, hy, 3.6 * u, 3.0 * u, random.Random(seed), n=10, jitter=0.08), R[1])
    s.p(path([(hx - 2.6 * u, hy - 1.5 * u), (hx - 2.2 * u, hy - 4 * u), (hx - 0.8 * u, hy - 2.6 * u)]), R[2])
    s.p(path([(hx + 2.6 * u, hy - 1.5 * u), (hx + 2.2 * u, hy - 4 * u), (hx + 0.8 * u, hy - 2.6 * u)]), R[2])
    s.p(smooth_path([(hx + f * 1.5 * u, hy - 0.5 * u), (hx + f * 4.4 * u, hy + 0.8 * u), (hx + f * 2 * u, hy + 2.6 * u)]), R[0])
    s.circle(hx + f * 1.6 * u, hy - 0.6 * u, max(0.9, 0.7 * u), R[3])


def deer(s, x, y, h, R, seed, L=1, facing=-1, grazing=False):
    """Black-tailed deer (Cardinaux src-5 flat horse grammar): body with lit back, four tapering legs, neck and
    head (up or grazing), ears, dark tail. (x, y) = foot line under the body's middle; h = shoulder height."""
    f = facing
    u = h / 30.0
    bl = 30 * u
    s.p(path([(x - bl * 0.5, y + 0.5), (x + bl * 0.6, y + 1), (x + bl * 0.5, y + 3), (x - bl * 0.4, y + 3)]), R[3])
    for lx, back in ((-0.38, True), (-0.28, False), (0.3, True), (0.4, False)):
        px = x + f * lx * bl
        s.p(path([(px - 1.6 * u, y - 14 * u), (px + 1.6 * u, y - 14 * u), (px + 0.7 * u, y), (px - 0.7 * u, y)]), R[2] if back else R[1])
    body = [(x - bl * 0.5, y - 14 * u), (x - bl * 0.52, y - 22 * u), (x - bl * 0.3, y - 27 * u), (x + bl * 0.35, y - 28 * u),
            (x + bl * 0.52, y - 22 * u), (x + bl * 0.45, y - 14 * u)]
    if f < 0:
        body = [(2 * x - px, py) for px, py in body]
    s.p(smooth_path(body), R[1])
    s.p(smooth_path([(x - bl * 0.45, y - 24 * u), (x - bl * 0.25, y - 27.5 * u), (x + bl * 0.35, y - 28 * u),
                     (x + bl * 0.45, y - 24 * u), (x, y - 23 * u)]), R[0])
    nx = x + f * bl * 0.45
    if grazing:
        head = (nx + f * 9 * u, y - 6 * u)
    else:
        head = (nx + f * 6 * u, y - 40 * u)
    s.p(path([(nx - f * 2 * u, y - 26 * u), (nx + f * 3 * u, y - 25 * u), (head[0] + f * 1 * u, head[1] + 3 * u),
              (head[0] - f * 2.5 * u, head[1])]), R[1])
    s.p(smooth_path([(head[0] - f * 2.5 * u, head[1] - 2.5 * u), (head[0] + f * 6 * u, head[1] + 1 * u),
                     (head[0] + f * 5 * u, head[1] + 3 * u), (head[0] - f * 2 * u, head[1] + 3 * u)]), R[1])
    s.p(path([(head[0] - f * 1 * u, head[1] - 2 * u), (head[0] - f * 4.5 * u, head[1] - 7 * u), (head[0] - f * 2.5 * u, head[1] - 1 * u)]), R[2])
    s.p(path([(head[0] + f * 0.5 * u, head[1] - 2.4 * u), (head[0] - f * 0.5 * u, head[1] - 7.5 * u), (head[0] + f * 1.8 * u, head[1] - 2 * u)]), R[2])
    tx = x - f * bl * 0.52
    s.p(path([(tx, y - 25 * u), (tx - f * 3 * u, y - 20 * u), (tx - f * 1 * u, y - 19 * u)]), R[3])


# ---------------------------------------------------------------- g-details-a c4: the near meadow articulated
def _sedge_drift(s, x, y, w, h, ink, seed, tilt=0.0):
    """A meadow drift (sedge / heather mass): a low body whose top is a fringe of blade tips, foot gently wavy;
    `tilt` (dy/dx) lays it along a knoll's slope."""
    g = random.Random(seed)
    n = max(8, int(w / max(3.0, h * 0.42)))
    top, bot = [], []
    for k in range(n + 1):
        t = k / n
        env = math.sin(math.pi * t) ** 0.6
        hh = h * env * (g.uniform(0.75, 1.0) if k % 2 == 0 else g.uniform(0.3, 0.55))
        px = x - w / 2 + w * t + g.uniform(-0.3, 0.3) * w / n + (h * 0.2 if k % 2 == 0 else 0)
        top.append((px, y - hh + tilt * (px - x)))
    m = max(6, int(w / 9))
    ph = g.uniform(0, 6.3)
    for k in range(m + 1):
        t = k / m
        px = x - w / 2 + w * t
        bot.append((px, y + h * 0.1 * math.sin(math.pi * t) + (0.12 * h + 1.6) * math.sin(t * 9 + ph) + tilt * (px - x)))
    s.p(path(top + bot[::-1]), ink)


def meadow_drifts(s, x0, x1, top_fn, y_bot, M, seed, calm, heather=None, n=70):
    """Subalpine meadow ground: drifts of lit sedge, dark rush and (optional) heather in perspective (small and thin
    near the shore, long and tall toward the viewer), each over a darker foot lip; nothing where calm(x, y)."""
    g = random.Random(seed)
    tones = [M[0], mix(M[2], M[3], 0.3), heather or mix(M[1], "#8a6a5a", 0.35)]
    for _ in range(n):
        x = g.uniform(x0, x1)
        yt = top_fn(x)
        t = g.random() ** 0.8
        y = yt + 10 + (y_bot - yt - 14) * t
        w = (36 + 200 * t) * g.uniform(0.5, 1.2)
        h = (4 + 26 * t) * g.uniform(0.6, 1.3)
        if calm(x, y) or calm(x - w / 2, y) or calm(x + w / 2, y) or y - h < top_fn(x) + 2:
            continue
        ink = tones[g.choices([0, 1, 2], [4, 3, 2])[0]]
        tl = max(-0.25, min(0.25, (top_fn(x + 30) - top_fn(x - 30)) / 60.0 * (1 - t) * 0.4))   # gentle: steep tilts read as shingles
        _sedge_drift(s, x + w * 0.04, y + h * 0.22, w * 1.02, h * 0.5, M[3], g.randint(0, 99999), tl)
        _sedge_drift(s, x, y, w, h, ink, g.randint(0, 99999), tl)
