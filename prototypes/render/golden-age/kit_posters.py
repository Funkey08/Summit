"""Detail kit after real golden-age posters (Track G cycle 1, g-details-a).

Grammar taken from the posters (Cardinaux: Zermatt 1908 REF/_poster/ex-1, Summer in the Grisons 1909; the
Viege-Zermatt railway poster 1898; Yoshida/Hasui larches ex-6, ex-13):
- stone pines (Arven) = a bent trunk with a lit streak and a few dark branch arms carrying FLAT DROOPING CLUMPS
  (each clump: dark belly, shade body, mid top, a few lit lobes on the sun side = 4 tones), ragged open crown;
- larches/spruces = narrow spires of DROOPING BRANCH TIERS alternating left/right, sun-side tiers lit, trunk
  showing in the gaps; far stands = their ragged tops only;
- chalets (Zermatt): white masonry base, sun-blackened larch timber upper storey with log courses, low stone-slab
  roof with deep eaves and a dark eaves shadow, three-quarter view (lit gable front, shaded long side), small
  framed windows, a balcony rail, chimney; granaries (Stadel) on mushroom stones;
- rocks = flat-topped faceted blocks: lit top plane, mid front plane, cool shade side, dark cracks, a cast shadow,
  grass tufts at the foot;
- meadows = flat ink + a second crayon ink in short slanted strokes following the slope (litho crayon grain),
  flower drifts as clusters of tiny marks, tufts as small blade fans; paths as pale ribbons; dry-stone walls,
  split-rail fences.
Every function only adds shapes (flat inks, no alpha) to a poster.Svg; units are design units (in matterhorn.py's
reframed view 1 unit ~ 1 app px at 1280).
"""
import math
import random

from poster import path, smooth_path

# ---------------------------------------------------------------- inks (lit, mid, shade, deep) per time of day
INKS = {
    "noon": dict(
        larch=["#a3ac4c", "#76833a", "#4a5a36", "#2f3c2c"],
        spruce=["#5f7a48", "#3f5a3e", "#2a4038", "#1b2a2a"],
        arve=["#5f7c46", "#3e5c3e", "#274238", "#172a2a"],
        trunk=["#a06e44", "#6e4630", "#47302a", "#2e2020"],
        hill=["#6a7838", "#55622f", "#434f2c", "#323c26"],
        alp=["#8c9846", "#77843c", "#606d36", "#4b5830"],
        turf=["#727e3a", "#5d6930", "#485229", "#343c20"],
        rock=["#aab3a2", "#838d82", "#5e6676", "#3c4256"],
        lichen=["#c2c49a", "#9a9258"],
        mason=["#f6f0e2", "#ddd5c6", "#b4b2bc", "#8a8a98"],
        timber=["#8c5634", "#6a3e26", "#4a2c22", "#2e1c1a"],
        slab=["#b0aca6", "#8c8a8c", "#686874", "#4a4a56"],
        earth=["#d2bc8c", "#b89e70", "#8e7652", "#6a5640"],
        win="#22191a", winlit="#ffcf6a", frame="#efe8da",
        flowers=["#fbf8f0", "#f2c63c", "#c8508c", "#6a7ed0"],
        cotton="#fbf8f0", stem="#c9b98a", smoke="#e8e4dc"),
    "night": dict(
        larch=["#3e4a7a", "#262c58", "#1a1d44", "#111232"],
        spruce=["#33406e", "#20264e", "#161a3c", "#0e102c"],
        arve=["#3a4a78", "#232a54", "#171b40", "#0e102c"],
        trunk=["#4a4a78", "#2a2a50", "#1c1c3c", "#121230"],
        hill=["#2a3060", "#1e2250", "#171a42", "#111334"],
        alp=["#3a4274", "#2a3062", "#202552", "#181c44"],
        turf=["#262c5a", "#1d2150", "#161942", "#101234"],
        rock=["#7a80b4", "#4a4f84", "#2e3262", "#1e2048"],
        lichen=["#565c8c", "#444a7a"],
        mason=["#a4aad8", "#6e74a8", "#3e4276", "#2a2d5c"],
        timber=["#3a3460", "#272448", "#1c1a3a", "#12112a"],
        slab=["#7c82b6", "#545a8e", "#363a6c", "#24274e"],
        earth=["#5a5c8c", "#44467a", "#33355e", "#24264a"],
        win="#14122a", winlit="#ffcf6a", frame="#565a8a",
        flowers=["#9aa0d4", "#8a86b8", "#6a6aa0", "#5a64a4"],
        cotton="#a8aee0", stem="#4a4a80", smoke="#5a5e90"),
}
def _dawn(noon):
    """Dawn ground: the noon ramps pulled toward the dusky violet of the dawn shade (the ground is still in the
    valley shadow while the peak glows), accents kept."""
    from galib import mix
    out = {}
    for k, v in noon.items():
        if isinstance(v, list):
            out[k] = [mix(c, "#4e3a6a", 0.42) for c in v]
        elif k in ("win", "winlit"):
            out[k] = v
        else:
            out[k] = mix(v, "#4e3a6a", 0.3)
    return out


INKS["dawn"] = _dawn(INKS["noon"])


def _lens(x0, y0, x1, y1, wd):
    """A crayon stroke: a thin lens from (x0, y0) to (x1, y1), widest (wd) in the middle."""
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / n * wd / 2, dx / n * wd / 2
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    return (f"M{x0:.1f},{y0:.1f} Q{mx + 2 * nx:.1f},{my + 2 * ny:.1f} {x1:.1f},{y1:.1f} "
            f"Q{mx - 2 * nx:.1f},{my - 2 * ny:.1f} {x0:.1f},{y0:.1f} Z")


def crayon(s, d, box, ink, seed, step=11.0, ln=(16, 30), wd=3.0, slope=-0.18, density=0.7, fade=None):
    """Lithographic crayon grain: short slanted strokes of a second ink (designed, on a jittered grid, never noise)
    clipped to the area `d`. `slope` = dy/dx of the strokes (follow the land), `fade(x, y)` -> 0..1 keeps a share."""
    g = random.Random(seed)
    x0, y0, x1, y1 = box
    out = []
    row = 0
    y = y0
    while y < y1:
        x = x0 - (row % 2) * step * 0.8 + g.uniform(0, step)
        while x < x1:
            keep = density * (fade(x, y) if fade else 1.0)
            if g.random() < keep:
                L = g.uniform(*ln)
                a = math.atan(slope + g.uniform(-0.08, 0.08))
                xa, ya = x + g.uniform(-3, 3), y + g.uniform(-2.5, 2.5)
                out.append(_lens(xa, ya, xa + L * math.cos(a), ya + L * math.sin(a), wd * g.uniform(0.85, 1.2)))
            x += step * 1.7 + g.uniform(-2, 4)
        y += step * 0.62
        row += 1
    if not out:
        return
    cid = s.clip(d)
    s.add(f'<g clip-path="url(#{cid})">')
    s.p(" ".join(out), ink)
    s.add("</g>")


# ---------------------------------------------------------------- trees
def _clump_flat(s, cx, cy, w, hgt, R, g, L, lit_share=0.45):
    """(first pass, read as umbrellas) One flat drooping foliage clump of a stone pine: deep belly, shade body, mid top, lit sun-side lobes."""
    n = 14
    k = g.randint(3, 5)
    ph = g.uniform(0, 3)
    amp = hgt * g.uniform(0.12, 0.2)
    xs = [cx - w / 2 + w * i / n for i in range(n + 1)]
    ts = [i / n for i in range(n + 1)]
    top = [(x, cy - hgt * 0.55 * math.sin(math.pi * t) ** 0.6 - amp * abs(math.sin(math.pi * k * t + ph)))
           for x, t in zip(xs, ts)]
    droop = [hgt * 0.42 * abs(2 * t - 1) ** 3 for t in ts]
    bot = [(x, cy + hgt * 0.22 + dr) for x, dr in zip(xs, droop)]
    s.p(smooth_path([(x, y + 3.5) for x, y in top] + bot[::-1]), R[3])
    s.p(smooth_path(top + [(x, y - 1.5) for x, y in bot[::-1]]), R[2])
    # mid: the upper part of the clump, the sun side wider
    ii = range(n + 1) if L < 0 else range(n, -1, -1)
    sel = [i for i in ii][: int(n * 0.85) + 1]
    sel.sort()
    mid = [top[i] for i in sel] + [(xs[i], top[i][1] + hgt * 0.34 + droop[i] * 0.4) for i in sel[::-1]]
    s.p(smooth_path(mid), R[1])
    sel = [i for i in ii][: max(3, int(n * lit_share)) + 1]
    sel.sort()
    lit = [(top[i][0], top[i][1] + 0.6) for i in sel] + [(xs[i], top[i][1] + hgt * 0.2) for i in sel[::-1]]
    s.p(smooth_path(lit), R[0])


def _clump(s, cx, cy, w, hgt, R, g, L, lit_share=0.45):
    """One drooping foliage clump of a stone pine (Cardinaux, Grisons 1909): a cluster of 4-6 needle-tuft lobes
    along a drooping arc; dark belly, shade body, mid upper lobes, lit lobes on the sun side (4 tones)."""
    from poster import blob
    n = g.randint(6, 8)
    lobes = []
    for i in range(n):
        t = (i + 0.5) / n
        lx = cx - w / 2 + w * t + g.uniform(-2, 2)
        ly = cy - hgt * 0.3 * math.sin(math.pi * t) + hgt * 0.45 * abs(2 * t - 1) ** 2 + g.uniform(-1.5, 1.5)
        rx = w / n * g.uniform(0.95, 1.25) * (1.05 - 0.3 * abs(2 * t - 1))
        ry = hgt * 0.42 * g.uniform(0.8, 1.05) * (1.0 - 0.4 * abs(2 * t - 1))
        lobes.append((lx, ly, rx, ry))
    seeds = [g.randint(0, 999999) for _ in lobes]
    J = 0.26
    s.p(" ".join(blob(lx, ly + 3.2, rx, ry, random.Random(sd), n=12, jitter=J) for (lx, ly, rx, ry), sd in zip(lobes, seeds)), R[3])
    s.p(" ".join(blob(lx, ly, rx, ry, random.Random(sd), n=12, jitter=J) for (lx, ly, rx, ry), sd in zip(lobes, seeds)), R[2])
    s.p(" ".join(blob(lx + L * rx * 0.1, ly - ry * 0.3, rx * 0.85, ry * 0.55, random.Random(sd + 1), n=11, jitter=J)
                 for (lx, ly, rx, ry), sd in zip(lobes, seeds)), R[1])
    sun = sorted(lobes, key=lambda q: q[0] * (1 if L < 0 else -1))[: max(2, int(n * lit_share + 0.5))]
    s.p(" ".join(blob(lx + L * rx * 0.2, ly - ry * 0.5, rx * 0.75, ry * 0.32, random.Random(int(lx * 7)), n=10, jitter=J)
                 for (lx, ly, rx, ry) in sun), R[0])


def stone_pine(s, x, y, h, K, seed, L=-1, lean=0.0):
    """Arve (Pinus cembra) as Cardinaux drew it: bent trunk, dark arms, 5-8 flat drooping clumps, open crown."""
    g = random.Random(seed)
    R, T = K["arve"], K["trunk"]
    tw = max(3.0, h * 0.055)
    top = (x + lean * h, y - h * 0.86)
    bend = (x + lean * h * 0.4 + g.uniform(-1, 1) * h * 0.05, y - h * 0.45)
    # trunk: shade body, lit streak on the sun side, flared root foot
    tr = [(x - tw * 1.6, y + 2), (x - tw * 0.7, y - h * 0.08), (bend[0] - tw * 0.55, bend[1]), (top[0] - tw * 0.3, top[1]),
          (top[0] + tw * 0.3, top[1]), (bend[0] + tw * 0.55, bend[1]), (x + tw * 0.7, y - h * 0.08), (x + tw * 1.7, y + 2)]
    s.p(smooth_path(tr), T[2])
    sgn = -1 if L < 0 else 1
    s.p(smooth_path([(x + sgn * tw * 1.1, y), (x + sgn * tw * 0.55, y - h * 0.1), (bend[0] + sgn * tw * 0.45, bend[1]),
                     (top[0] + sgn * tw * 0.2, top[1] + 4), (bend[0] + sgn * tw * 0.1, bend[1] + 2), (x + sgn * tw * 0.2, y - h * 0.1)]), T[0])
    # clump layout: tiers from y-h*0.38 up to the top, alternating sides, the top clump centred
    n = g.randint(6, 8)
    clumps = []
    for i in range(n):
        t = i / (n - 1)
        cy = y - h * (0.36 + 0.6 * t) + g.uniform(-3, 3)
        side = (-1) ** i
        reach = h * (0.32 - 0.22 * t) * g.uniform(0.8, 1.15)
        ax = x + lean * h * (0.36 + 0.6 * t) / 0.86
        cx = ax + side * reach * g.uniform(0.35, 0.75) if i < n - 1 else ax
        w = h * (0.34 - 0.18 * t) * g.uniform(0.85, 1.2)
        clumps.append((cx, cy, w, h * (0.15 - 0.045 * t) * g.uniform(0.85, 1.15), ax))
    for cx, cy, w, hh, ax in clumps:  # arms first (dark, >= 2.5 wide)
        aw = max(2.6, tw * 0.45)
        s.p(path([(ax, cy + hh * 0.9 + aw), (ax, cy + hh * 0.9 - aw * 0.2), (cx, cy + hh * 0.1), (cx, cy + hh * 0.1 + aw)]), T[3])
    for cx, cy, w, hh, ax in clumps:
        _clump(s, cx, cy, w, hh, R, g, L)


def tiered_conifer(s, x, y, h, R, T, seed, L=-1, w=0.36, tiers=None, trunk=True):
    """Larch/spruce of drooping branch tiers: each tier is a left and a right wing hanging from the trunk with
    downturned tips; the sun-side wing lit, the other shaded, a mid underside; trunk shows in the gaps."""
    g = random.Random(seed)
    n = tiers or max(3, min(9, int(h / 9)))
    hw = h * w
    if h < 30:
        # mid-distance tree: ONE notched silhouette (shade) + its sun half (lit); per-tier wings would break into
        # sub-grain flecks at this size (check.py small shapes / specks)
        right = [(x, y - h - 3)]
        for i in range(n):
            t = (i + 1) / n
            yt = y - h + h * t
            ww = hw * (0.3 + 0.7 * t) * g.uniform(0.85, 1.1)
            right += [(x + ww, yt + g.uniform(-0.5, 1.0)), (x + ww * 0.62, yt - h / n * 0.25)]
        right = right[:-1] + [(x + hw * 0.4, y + 1)]
        left = [(2 * x - px, py) for px, py in right[1:][::-1]]
        s.p(path(right + left), R[2])
        half = right if L > 0 else [(2 * x - px, py) for px, py in right]
        s.p(path(half + [(x, y + 1)]), R[1])
        # Cardinaux chevron stand (researcher notes rule 1, src-3): the top tiers carry lit inverted-V chevrons,
        # the brightest on top, so the stand reads as many lit tips over a dark mass
        for i, ink in ((0, R[0]), (1, R[0]), (2, R[1])):
            if i >= n - 1:
                break
            t = (i + 1) / n
            yt = y - h + h * t - h / n * 0.55
            ww = hw * (0.3 + 0.7 * t) * 0.9
            th = 2.8
            s.p(path([(x - ww, yt + h / n * 0.5), (x, yt - 1), (x + ww, yt + h / n * 0.5), (x + ww - 1.6, yt + h / n * 0.5 + th * 0.6),
                      (x, yt - 1 + th), (x - ww + 1.6, yt + h / n * 0.5 + th * 0.6)]), ink)
        return
    if trunk:
        s.p(path([(x - max(1.4, h * 0.02), y + 1), (x, y - h * 0.97), (x + max(1.4, h * 0.02), y + 1)]), T[2])
    for i in range(n):
        t = (i + 1) / n
        yt = y - h + h * 0.94 * t ** 0.95 - h * 0.06
        th = h / n * g.uniform(1.25, 1.6)
        ww = hw * (0.25 + 0.75 * t) * g.uniform(0.82, 1.12)
        for side in (-1, 1):
            lit = side == (-1 if L < 0 else 1)
            wx = ww * g.uniform(0.8, 1.05)
            tip = (x + side * wx, yt + th * g.uniform(0.75, 1.0))
            pts = [(x, yt - th * 0.1), (x + side * wx * 0.55, yt + th * 0.25), tip,
                   (x + side * wx * 0.7, yt + th * 0.82), (x + side * wx * 0.35, yt + th * 0.62), (x, yt + th * 0.7)]
            s.p(path(pts), R[0] if lit else R[2])
            if th > 6 and wx > 6:   # mid underside band of the wing (a third tone)
                s.p(path([(x + side * wx * 0.2, yt + th * 0.42), tip, (x + side * wx * 0.7, yt + th * 0.82),
                          (x + side * wx * 0.35, yt + th * 0.62), (x, yt + th * 0.7)]), R[1] if lit else R[3])
    s.p(path([(x - 2.2, y - h - 1), (x, y - h - 6), (x + 2.2, y - h - 1), (x, y - h + 8)]), R[2])  # ragged leader


def stand(s, x0, x1, base_fn, h_rng, R, T, seed, L=-1, density=1.0, gaps=(), kinds=None):
    """A mid-distance stand: back row darker and smaller, front row lit; gullies (gaps) left open."""
    g = random.Random(seed)
    # the stand's body: a dark bench mass under the crowns, broken at the gullies (never a slab: crowns ride on it)
    edges = [x0] + [v for ab in gaps for v in ab] + [x1]
    for a, b in zip(edges[::2], edges[1::2]):
        if b - a < 8:
            continue
        xs_ = [a + (b - a) * i / 10 for i in range(11)]
        top = [(xx, base_fn(xx) - h_rng[0] * g.uniform(0.35, 0.6)) for xx in xs_]
        s.p(smooth_path([(a - 2, base_fn(a) + 3)] + top + [(b + 2, base_fn(b) + 3)] +
                        [(xx, base_fn(xx) + 4) for xx in xs_[::-1]]), R[3])
    for row in range(2):
        x = x0 + g.uniform(0, 6)
        while x < x1:
            if not any(a <= x <= b for a, b in gaps):
                hh = g.uniform(*h_rng) * (0.8 if row == 0 else 1.0)
                yb = base_fn(x) - (8 if row == 0 else 0) + g.uniform(-2, 2)
                Rr = R if row else [R[1], R[2], R[3], R[3]]
                tiered_conifer(s, x, yb, hh, Rr, T, g.randint(0, 99999), L, w=g.uniform(0.28, 0.36),
                               tiers=max(3, int(hh / 8)), trunk=hh > 26)
            x += g.uniform(5, 10) / density
    return g


# ---------------------------------------------------------------- rocks and ground
def rock(s, x, y, w, h, K, seed, L=-1, tufts=True, cracks=2, shadow=True, shadow_ink=None):
    """A faceted boulder: lit top plane, mid front plane on the sun side, cool shade plane, dark cracks, cast
    shadow, tufts at the foot. (x, y) = centre of the foot."""
    g = random.Random(seed)
    R = K["rock"]
    f = -1 if L < 0 else 1  # f * dx toward the shade side
    j = lambda a: a * g.uniform(0.85, 1.15)
    lf, rf = (x - w / 2, y + 2), (x + w / 2, y + 2)
    ls = (x - w / 2 + j(w * 0.06), y - j(h * 0.55))
    tl = (x - j(w * 0.24), y - h)
    tr = (x + j(w * 0.18), y - j(h * 0.92))
    rs = (x + w / 2 - j(w * 0.04), y - j(h * 0.45))
    if f < 0:  # mirror the template so the shade side is left at night
        ls, rs = (2 * x - rs[0], rs[1]), (2 * x - ls[0], ls[1])
        tl, tr = (2 * x - tr[0], tr[1]), (2 * x - tl[0], tl[1])
    ridge = (x + f * j(w * 0.12), y - j(h * 0.6))
    if shadow:
        s.p(smooth_path([(x - w * 0.45, y + 2), (x + f * w * 0.1, y - 2), (x + f * w * 0.78, y + 1.5), (x + f * w * 0.5, y + 5), (x, y + 5)]), shadow_ink or R[3])
    s.p(path([lf, ls, tl, tr, rs, rf]), R[1])
    shade_poly = [ridge, tr if f > 0 else tl, rs if f > 0 else ls, rf if f > 0 else lf, (x + f * w * 0.05, y + 2)]
    s.p(path(shade_poly), R[2])
    s.p(path([ls if f > 0 else rs, tl, tr, ridge, (x - f * w * 0.3, y - h * 0.58)]), R[0])
    for k in range(cracks):   # cracks: tapering dark wedges from the top edge down the face (never slits)
        cx_ = x + g.uniform(-0.3, 0.3) * w
        cy_ = y - h * g.uniform(0.62, 0.8)
        ln = h * g.uniform(0.45, 0.7)
        ex = cx_ + g.uniform(-0.35, 0.35) * ln
        s.p(path([(cx_ - 1.7, cy_), (cx_ + 1.7, cy_ - 0.6), ((cx_ + ex) / 2 + 0.9, cy_ + ln * 0.5), (ex, cy_ + ln)]), R[3])
    if w > 40 and g.random() < 0.7:   # a lichen crust on the lit top: ragged, low contrast
        lx, ly = x - f * w * 0.12, y - h * 0.82
        s.p(path([(lx - 7, ly + 0.5), (lx - 4, ly - 2.5), (lx - 1, ly - 1), (lx + 3, ly - 3), (lx + 8, ly - 0.5), (lx + 4, ly + 2.5), (lx - 1, ly + 1.5), (lx - 4, ly + 2.8)]), K["lichen"][0])
    if tufts:
        for k in range(g.randint(2, 4)):
            tx = x + g.uniform(-0.55, 0.55) * w
            tuft(s, tx, y + 3, g.uniform(6, 11), K["turf"], g.randint(0, 9999), L)


def tuft(s, x, y, h, R, seed, L=-1):
    """A grass tuft: 3-5 tapering blades, sun-side blades lit, others mid/shade (no stamps: own seed)."""
    g = random.Random(seed)
    n = g.randint(3, 5)
    for i in range(n):
        u = (i + 0.5) / n - 0.5
        a = u * 1.1 + g.uniform(-0.15, 0.15)
        bh = h * g.uniform(0.6, 1.0) * (1 - abs(u) * 0.4)
        bw = g.uniform(2.6, 3.4)
        bx = x + u * h * 0.5
        tx, ty = bx + math.sin(a) * bh, y - math.cos(a) * bh
        ink = R[0] if (u * L) <= 0 and g.random() < 0.75 else (R[2] if g.random() < 0.6 else R[1])
        s.p(path([(bx - bw / 2, y), (tx, ty), (bx + bw / 2, y)]), ink)


def flowers(s, cx, cy, w, h, cols, seed, n=8, r=(1.6, 2.4)):
    """A flower drift: clusters of tiny marks in one or two colours within a lens (not scattered noise); each
    cluster is 4-7 touching marks so it reads as one drift, not confetti."""
    g = random.Random(seed)
    for k in range(n):
        u, v = g.uniform(-1, 1), g.uniform(-1, 1)
        if u * u + v * v > 1:
            continue
        x, y = cx + u * w / 2, cy + v * h / 2
        c = cols[0] if g.random() < 0.75 else cols[-1]
        for q in range(g.randint(4, 7)):
            s.circle(x + g.uniform(-3.5, 3.5), y + g.uniform(-1.2, 1.2), g.uniform(*r), c)


def path_ribbon(s, pts, w0, w1, ink, edge=None):
    """A footpath: a ribbon narrowing from w0 (near) to w1 (far) along pts, optional lit edge ink."""
    n = len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        t = i / (n - 1)
        w = w0 + (w1 - w0) * t
        a = pts[min(i + 1, n - 1)]
        b = pts[max(i - 1, 0)]
        dx, dy = a[0] - b[0], a[1] - b[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        left.append((x + nx * w / 2, y + ny * w / 2))
        right.append((x - nx * w / 2, y - ny * w / 2))
    s.p(smooth_path(left + right[::-1]), ink)
    if edge:
        s.p(smooth_path(left + [(x + (rx - x) * 0.35, y + (ry - y) * 0.35) for (x, y), (rx, ry) in zip(left[::-1], right[::-1])]), edge)


def stone_wall(s, x0, x1, y_fn, h, K, seed):
    """A dry-stone wall: a shade band with rounded stones whose tops are lit."""
    g = random.Random(seed)
    R = K["rock"]
    pts = [(x, y_fn(x)) for x in [x0 + (x1 - x0) * i / 12 for i in range(13)]]
    s.p(path(pts + [(x, y - h) for x, y in pts[::-1]]), R[2])
    x = x0 + 2
    while x < x1 - 3:
        sw = g.uniform(8, 13)
        y = y_fn(x)
        s.p(smooth_path([(x, y - h * 0.45), (x + sw * 0.2, y - h - 0.8), (x + sw * 0.8, y - h - 0.5), (x + sw, y - h * 0.5)]), R[0] if g.random() < 0.7 else R[1])
        x += sw + g.uniform(0.5, 2)


def rail_fence(s, pts, K, L=-1, h=11):
    """A Swiss split-rail fence: posts and diagonal rails in weathered timber (two tones)."""
    T = K["trunk"]
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        s.p(path([(x0 - 1.3, y0 + 1), (x0 - 1.3, y0 - h), (x0 + 1.3, y0 - h - 1), (x0 + 1.3, y0 + 1)]), T[2])
        s.p(path([(x0, y0 - h * 0.85), (x1, y1 - h * 0.35), (x1, y1 - h * 0.35 + 2.6), (x0, y0 - h * 0.85 + 2.6)]), T[0])
        s.p(path([(x0, y0 - h * 0.45), (x1, y1 - h * 0.85), (x1, y1 - h * 0.85 + 2.6), (x0, y0 - h * 0.45 + 2.6)]), T[1])
    x0, y0 = pts[-1]
    s.p(path([(x0 - 1.3, y0 + 1), (x0 - 1.3, y0 - h), (x0 + 1.3, y0 - h - 1), (x0 + 1.3, y0 + 1)]), T[2])


# ---------------------------------------------------------------- buildings
def chalet(s, x, y, w, K, seed, L=-1, night=False, storeys=2, lights=None, smoke=None):
    """A Zermatt chalet in three-quarter view. (x, y) = front-left foot of the gable front (width w); the long side
    recedes on the right (shade at noon; lit by the moon at night). Masonry base, timber storeys with log courses,
    stone-slab roof with deep eaves and an eaves shadow, framed windows, balcony, chimney."""
    g = random.Random(seed)
    M, Tm, S = K["mason"], K["timber"], K["slab"]
    sw = w * g.uniform(0.7, 0.95)            # long side, foreshortened
    rise = sw * 0.14                          # perspective rise of the far end
    hb = w * g.uniform(0.32, 0.42)            # masonry base
    ht = w * (0.36 * storeys) * g.uniform(0.92, 1.08)
    H = hb + ht
    ph = w * g.uniform(0.27, 0.33)            # low Valais pitch
    e = w * 0.16
    front_lit = L < 0
    fM, sM = (M[0], M[2]) if front_lit else (M[1], M[0])
    fT, sT = (Tm[1], Tm[2]) if front_lit else (Tm[2], Tm[0])
    # cast shadow / contact on the ground
    s.p(path([(x + w * 0.5, y + 0.5), (x + w + sw + 5, y + 0.5 - rise), (x + w + sw + 1, y + 3.2 - rise * 0.5), (x + w * 0.5, y + 3.2)]), K["turf"][3])
    s.p(path([(x + w, y), (x + w + sw, y - rise), (x + w + sw, y - rise - hb), (x + w, y - hb)]), sM)
    s.p(path([(x + w, y - hb), (x + w + sw, y - rise - hb), (x + w + sw, y - rise - H), (x + w, y - H)]), sT)
    # front: masonry base and timber gable
    s.rect(x, y - hb, w, hb, fM)
    s.p(path([(x, y - hb), (x + w, y - hb), (x + w, y - H), (x + w / 2, y - H - ph * 0.92), (x, y - H)]), fT)
    # log courses on the front timber (darker lines >= 2 units, every ~5.5)
    yy = y - hb - 5
    lines = []
    while yy > y - H - ph * 0.6 and w >= 30:
        k = (y - H - yy) / (ph * 0.92) if yy < y - H else 0
        half = w / 2 * (1 - max(0, k))
        if half > 4:
            lines.append(path([(x + w / 2 - half, yy), (x + w / 2 + half, yy), (x + w / 2 + half, yy + 2.4), (x + w / 2 - half, yy + 2.4)]))
        yy -= g.uniform(7.0, 8.5)
    if lines:
        s.p(" ".join(lines), Tm[3])
    # masonry edge shade under the timber (the overhang of the upper storey)
    s.rect(x, y - hb, w, 2.6, M[3] if front_lit else M[2])
    # balcony on the upper storey: rail (lit) with a shadow under it
    if storeys >= 2 and w > 24:
        by = y - hb - ht * 0.48
        s.rect(x - 2, by + 3, w + 4, 2.6, Tm[3])
        s.rect(x - 2, by, w + 4, 3.0, Tm[0])
    # windows: framed dark (or warm lit at night) squares
    wins = []
    ww = max(3.2, w * 0.12)
    for row, yw in enumerate([y - hb - ht * 0.28, y - hb - ht * 0.78] if storeys >= 2 else [y - hb - ht * 0.5]):
        for k in ((0.28, 0.72) if row == 0 else (0.5,)):   # upper storey: one gable window
            wins.append((x + w * k - ww / 2, yw - ww / 2))
    if w < 30:   # small chalets: one storey line instead of log courses
        s.rect(x, y - hb - ht * 0.55, w, 2.6, Tm[3])
    wins.append((x + w * 0.22, y - hb * 0.62))
    for wx, wy in wins:
        if w >= 30:   # frames only where they stay >= 2 px (framed at 24-28 they read as eyes and add specks: 780 -> 807)
            s.rect(wx - 1.6, wy - 1.6, ww + 3.2, ww + 3.2, K["frame"])
        litw = night and g.random() < 0.72
        s.rect(wx, wy, ww, ww, K["winlit"] if litw else K["win"])
        if litw and lights is not None:
            lights.append((wx + ww / 2, wy + ww / 2))
    # side windows (dashes in the shade timber)
    for k in (0.3, 0.7):
        sx_ = x + w + sw * k
        sy_ = y - hb - ht * 0.45 - rise * k
        litw = night and g.random() < 0.6
        s.p(path([(sx_ - 2, sy_), (sx_ + 2.2, sy_ - 0.6), (sx_ + 2.2, sy_ + 3.8), (sx_ - 2, sy_ + 4.4)]), K["winlit"] if litw else Tm[3])
        if litw and lights is not None:
            lights.append((sx_, sy_ + 2))
    # door in the masonry
    s.rect(x + w * 0.6, y - hb * 0.72, max(3.6, w * 0.15), hb * 0.72, Tm[2])
    # roof: the long slab plane over the side (seen from above), then the front verge slab with its thickness
    apex = (x + w / 2, y - H - ph)
    eL, eR = (x - e, y - H + ph * 0.18), (x + w + e, y - H + ph * 0.18)
    far_apex = (apex[0] + sw, apex[1] - rise)
    far_eR = (eR[0] + sw + e * 0.4, eR[1] - rise)
    plane = [apex, far_apex, far_eR, eR]
    s.p(path(plane), S[1] if front_lit else S[0])
    # slab courses on the roof plane (stepped darker bands parallel to the eave)
    for t in (0.3, 0.55, 0.8):
        a = (apex[0] + (eR[0] - apex[0]) * t, apex[1] + (eR[1] - apex[1]) * t)
        b = (far_apex[0] + (far_eR[0] - far_apex[0]) * t, far_apex[1] + (far_eR[1] - far_apex[1]) * t)
        s.p(path([a, b, (b[0] + 0.8, b[1] + 2.4), (a[0] + 0.8, a[1] + 2.4)]), S[2])
    # eaves shadow on the side wall top and under the front verges
    s.p(path([(x + w, y - H), (x + w + sw, y - H - rise), (x + w + sw, y - H - rise + 4.5), (x + w, y - H + 4.5)]), Tm[3])
    s.p(path([(x - e, y - H + ph * 0.18), apex, (x + w + e, y - H + ph * 0.18), (x + w, y - H + ph * 0.18 + 4),
              (x + w / 2, apex[1] + 7), (x, y - H + ph * 0.18 + 4)]), Tm[3])
    # the front verge slabs (thickness band) lit / shade halves
    s.p(path([(x - e, y - H + ph * 0.18), apex, (apex[0], apex[1] + 3.2), (x - e + 1, y - H + ph * 0.18 + 3.2)]), S[0] if front_lit else S[2])
    s.p(path([apex, (x + w + e, y - H + ph * 0.18), (x + w + e - 1, y - H + ph * 0.18 + 3.2), (apex[0], apex[1] + 3.2)]), S[1] if front_lit else S[0])
    # chimney
    cx_ = apex[0] + sw * 0.62
    cy_ = apex[1] - rise * 0.62 + (eR[1] - apex[1]) * 0.25
    s.rect(cx_ - 2.6, cy_ - 9, 5.2, 9, M[1] if front_lit else M[0])
    s.rect(cx_ - 3.6, cy_ - 10.5, 7.2, 2.6, S[2])
    if smoke is not None:
        smoke.append((cx_, cy_ - 11))
    return (x + w + sw, y)


def stadel(s, x, y, w, K, seed, L=-1):
    """A Valais granary (Stadel): a dark timber box on wooden legs capped by stone discs, slab roof."""
    g = random.Random(seed)
    M, Tm, S = K["mason"], K["timber"], K["slab"]
    leg = w * 0.32
    for k in (0.15, 0.5, 0.85):
        lx = x + w * k
        s.rect(lx - 1.6, y - leg, 3.2, leg, Tm[2])
        s.p(path([(lx - 4.5, y - leg), (lx + 4.5, y - leg), (lx + 3.5, y - leg - 2.8), (lx - 3.5, y - leg - 2.8)]), K["rock"][0])
    bh = w * 0.55
    sw = w * 0.5
    s.p(path([(x + w, y - leg - 2.8), (x + w + sw, y - leg - 2.8 - sw * 0.14), (x + w + sw, y - leg - 2.8 - sw * 0.14 - bh), (x + w, y - leg - 2.8 - bh)]), Tm[2] if L < 0 else Tm[0])
    s.rect(x, y - leg - 2.8 - bh, w, bh, Tm[1] if L < 0 else Tm[2])
    top = y - leg - 2.8 - bh
    ph = w * 0.3
    s.p(path([(x + w / 2, top - ph), (x + w / 2 + sw, top - ph - sw * 0.14), (x + w + sw + 3, top + 2 - sw * 0.14), (x + w + 3, top + 2)]), K["slab"][1])
    s.p(path([(x - 3, top + 2), (x + w / 2, top - ph), (x + w + 3, top + 2), (x + w, top + 5), (x + w / 2, top - ph + 6), (x, top + 5)]), Tm[3])
    s.p(path([(x - 3, top + 2), (x + w / 2, top - ph), (x + w / 2, top - ph + 3), (x - 2, top + 5)]), S[0])
    s.p(path([(x + w / 2, top - ph), (x + w + 3, top + 2), (x + w + 2, top + 5), (x + w / 2, top - ph + 3)]), S[1])


def church_z(s, x, y, w, K, seed, L=-1, night=False, lights=None):
    """Zermatt's church in three-quarter view: white nave (lit gable, shade side), slate roof with eaves shadow,
    a tall white tower with belfry openings and clock, a pointed slate spire in two planes."""
    M, S, Tm = K["mason"], K["slab"], K["timber"]
    front_lit = L < 0
    fM, sM = (M[0], M[2]) if front_lit else (M[1], M[0])
    sw = w * 1.15
    rise = sw * 0.12
    h = w * 0.62
    ph = w * 0.42
    s.p(path([(x - 3, y + 1.5), (x + w + sw + 8, y + 1.5 - rise), (x + w + sw + 4, y + 5), (x - 1, y + 5)]), K["turf"][3])
    s.p(path([(x + w, y), (x + w + sw, y - rise), (x + w + sw, y - rise - h), (x + w, y - h)]), sM)
    s.p(path([(x, y), (x + w, y), (x + w, y - h), (x + w / 2, y - h - ph), (x, y - h)]), fM)
    apex = (x + w / 2, y - h - ph)
    e = w * 0.08
    s.p(path([apex, (apex[0] + sw, apex[1] - rise), (x + w + e + sw, y - h + 2 - rise), (x + w + e, y - h + 2)]), S[1] if front_lit else S[0])
    s.p(path([(x + w, y - h), (x + w + sw, y - h - rise), (x + w + sw, y - h - rise + 4), (x + w, y - h + 4)]), M[3])
    s.p(path([(x - e, y - h + 2), apex, (x + w + e, y - h + 2), (x + w + e - 1, y - h + 5), apex[:1] + (apex[1] + 3.5,), (x - e + 1, y - h + 5)]), S[2])
    # arched door + round window
    dw = w * 0.22
    s.p(f"M{x + w / 2 - dw / 2:.1f},{y:.1f} L{x + w / 2 - dw / 2:.1f},{y - h * 0.38:.1f} Q{x + w / 2:.1f},{y - h * 0.55:.1f} "
        f"{x + w / 2 + dw / 2:.1f},{y - h * 0.38:.1f} L{x + w / 2 + dw / 2:.1f},{y:.1f} Z", Tm[2])
    s.circle(x + w / 2, y - h - ph * 0.35, max(2.2, w * 0.07), K["winlit"] if night else K["win"])
    if night and lights is not None:
        lights.append((x + w / 2, y - h - ph * 0.35))
    for k in (0.3, 0.7):   # tall side windows
        wx = x + w + sw * k
        wy = y - h * 0.75 - rise * k
        s.p(path([(wx - 2, wy), (wx + 2, wy - 0.5), (wx + 2, wy + h * 0.38), (wx - 2, wy + h * 0.38 + 0.5)]), K["winlit"] if night else M[3])
        if night and lights is not None:
            lights.append((wx, wy + h * 0.2))
    # tower at the far end of the nave
    tx = x + w + sw * 0.78
    tw = w * 0.42
    ty = y - rise * 0.78 + 2
    th = w * 1.75
    s.rect(tx, ty - th, tw * 0.55, th, M[0] if front_lit else M[1])
    s.rect(tx + tw * 0.55, ty - th - tw * 0.06, tw * 0.45, th + tw * 0.06, M[2] if front_lit else M[0])
    for k in (0.12, 0.33):   # belfry openings
        s.p(f"M{tx + tw * k:.1f},{ty - th + tw * 0.75:.1f} L{tx + tw * k:.1f},{ty - th + tw * 0.38:.1f} Q{tx + tw * (k + 0.06):.1f},{ty - th + tw * 0.26:.1f} "
            f"{tx + tw * (k + 0.12):.1f},{ty - th + tw * 0.38:.1f} L{tx + tw * (k + 0.12):.1f},{ty - th + tw * 0.75:.1f} Z", M[3])
    s.circle(tx + tw * 0.28, ty - th + tw * 1.25, max(2.4, tw * 0.13), S[3])
    # spire: lit + shade planes, a small cornice
    s.rect(tx - 1.5, ty - th - 2.5, tw + 3, 3, S[2])
    sh = tw * 2.3
    s.p(path([(tx - 1.5, ty - th - 2.5), (tx + tw * 0.45, ty - th - sh), (tx + tw * 0.55, ty - th - 2.5)]), S[0] if front_lit else S[1])
    s.p(path([(tx + tw * 0.45, ty - th - sh), (tx + tw + 1.5, ty - th - 2.5 - tw * 0.06), (tx + tw * 0.55, ty - th - 2.5)]), S[2] if front_lit else S[0])
    return tx + tw / 2, ty - th - sh


# ---------------------------------------------------------------- figures
def hiker(s, x, y, h, coat, coat_shade, dark, skin, seed, facing=1, L=-1, pack=None, hat=None):
    """A 1920s walker in the posters' flat language (Broders/Cardinaux): hat, head, a belted coat in a lit and a
    shade half, a rucksack, legs mid-stride, an alpenstock, a short cast shadow. (x, y) = feet."""
    g = random.Random(seed)
    u = h / 34.0
    f = facing
    st = g.uniform(0.6, 1.0)
    # cast shadow on the ground (away from the light)
    s.p(path([(x - 4 * u, y + 0.5), (x - L * 14 * u, y + 1), (x - L * 12 * u, y + 2.8), (x - 3 * u, y + 2.8)]), dark)
    # legs (breeches + socks), striding
    s.p(path([(x - 1.8 * u, y - 14 * u), (x + 0.4 * u, y - 14 * u), (x - 3.5 * u * st * f, y), (x - 5.6 * u * st * f, y)]), dark)
    s.p(path([(x - 0.4 * u, y - 14 * u), (x + 2.0 * u, y - 14 * u), (x + 4.6 * u * st * f, y), (x + 2.6 * u * st * f, y)]), coat_shade)
    # coat: a tapered body, lit half toward the light
    body = [(x - 4.2 * u, y - 13 * u), (x - 3.4 * u, y - 25 * u), (x + 3.4 * u, y - 25 * u), (x + 4.4 * u, y - 13 * u)]
    s.p(path(body), coat_shade)
    half = [(x, y - 25 * u), (x - L * -3.4 * u * 0 + (-3.4 * u if L < 0 else 3.4 * u), y - 25 * u),
            ((-4.2 * u if L < 0 else 4.4 * u) + x, y - 13 * u), (x, y - 13 * u)]
    s.p(path(half), coat)
    s.rect(x - 4.2 * u, y - 17 * u, 8.6 * u, 1.8 * u, dark)  # belt
    # rucksack on the back
    bx = x - f * 6.2 * u
    s.p(smooth_path([(bx - 2.6 * u, y - 15 * u), (bx - 3.0 * u, y - 22 * u), (bx + 2.6 * u, y - 24 * u), (bx + 3.0 * u, y - 15.5 * u)]), pack or dark)
    # head + hat
    s.circle(x + f * 0.6 * u, y - 28 * u, 2.9 * u, skin)
    s.p(path([(x - 4.4 * u + f * 0.6 * u, y - 29.2 * u), (x + 5.0 * u + f * 0.6 * u, y - 29.2 * u), (x + 3.0 * u + f * 0.6 * u, y - 31 * u),
              (x + 2.0 * u + f * 0.6 * u, y - 34 * u), (x - 2.2 * u + f * 0.6 * u, y - 34 * u), (x - 2.8 * u + f * 0.6 * u, y - 31 * u)]), hat or dark)
    # alpenstock in the forward hand
    sx_ = x + f * 6.5 * u
    s.p(path([(sx_ - 0.9, y + 0.5), (sx_ + f * 2 * u - 0.9, y - 27 * u), (sx_ + f * 2 * u + 0.9, y - 27 * u), (sx_ + 0.9, y + 0.5)]), dark)


def plume(s, x, y, h, lit, shade, seed, drift=1):
    """Chimney smoke as one flat wavy ribbon that widens and bends downwind (shade underside + lit upper side),
    instead of stacked translucent puffs (they read as soap bubbles at 2x)."""
    g = random.Random(seed)
    n = 12
    ph = g.uniform(0, 6.28)
    cs, ws = [], []
    for i in range(n + 1):
        t = i / n
        # c2: a billowing ribbon that widens fast, bulges unevenly and thins at its torn end, offset along its
        # normal (x-only offsets made the downwind part a thin horn at 2x)
        cs.append((x + drift * (h * 0.8 * t ** 1.7) + 2.2 * math.sin(t * 7 + g.uniform(0, 1)), y - h * t * (1 - 0.18 * t)))
        ws.append((1.8 + 8.5 * t ** 0.8) * (1 + 0.28 * math.sin(t * 13 + ph)) * (1 - 0.8 * max(0.0, (t - 0.7) / 0.3)))
    left, right = [], []
    for i, ((cx, cy), w) in enumerate(zip(cs, ws)):
        a, b = cs[min(i + 1, n)], cs[max(i - 1, 0)]
        dx, dy = a[0] - b[0], a[1] - b[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        left.append((cx - nx * w / 2, cy - ny * w / 2))
        right.append((cx + nx * w / 2, cy + ny * w / 2))
    s.p(smooth_path(left + right[::-1]), shade)
    s.p(smooth_path(left[1:] + [((a[0] * 0.45 + b[0] * 0.55), (a[1] * 0.45 + b[1] * 0.55)) for a, b in zip(left[::-1][:-1], right[::-1][:-1])]), lit)


def hummock(s, x, y, w, h, R, shadow, seed, L=-1):
    """A turf hummock (Broders contour recipe): a low bump with a lit cap on the sun side and a cool shadow
    crescent under its far side, so the meadow reads as rolling ground, not a flat band."""
    g = random.Random(seed)
    k = g.uniform(0.85, 1.15)
    w, h = w * k, h * k
    s.p(smooth_path([(x - w * 0.45, y + 1), (x - L * w * 0.1, y - h * 0.15), (x - L * w * 0.55, y + 0.5),
                     (x - L * w * 0.5, y + h * 0.35), (x, y + h * 0.45)]), shadow)
    s.p(smooth_path([(x - w / 2, y + 1), (x - w * 0.25, y - h * 0.8), (x + w * 0.1, y - h), (x + w * 0.35, y - h * 0.6), (x + w / 2, y + 1)]), R[1])
    s.p(smooth_path([(x + L * w * 0.42, y - 0.5), (x + L * w * 0.2, y - h * 0.82), (x - L * w * 0.05, y - h * 0.95),
                     (x - L * w * 0.12, y - h * 0.7), (x + L * w * 0.1, y - h * 0.35)]), R[0])


def cairn(s, x, y, h, K, seed, L=-1):
    """A stone cairn (steinmann): 5-7 flat stones stacked, narrowing upward, each with a shade body, a mid front and
    a lit top edge, slightly offset so the stack leans by its own seed."""
    g = random.Random(seed)
    R = K["rock"]
    n = g.randint(5, 7)
    yy = y
    off = 0.0
    for i in range(n):
        t = i / (n - 1)
        w = h * (0.62 - 0.38 * t) * g.uniform(0.85, 1.12)
        th = h / n * g.uniform(0.85, 1.15)
        off += g.uniform(-0.06, 0.06) * w
        cx = x + off
        s.p(smooth_path([(cx - w / 2, yy), (cx - w * 0.45, yy - th * 0.7), (cx, yy - th), (cx + w * 0.48, yy - th * 0.65), (cx + w / 2, yy)]), R[2])
        s.p(smooth_path([(cx + L * w * 0.48, yy - 0.5), (cx + L * w * 0.42, yy - th * 0.7), (cx, yy - th), (cx - L * w * 0.1, yy - th * 0.55), (cx, yy - 0.5)]), R[1])
        s.p(smooth_path([(cx - w * 0.38, yy - th * 0.72), (cx, yy - th - 0.4), (cx + w * 0.4, yy - th * 0.68), (cx, yy - th * 0.62)]), R[0])
        yy -= th * 0.88


def sedge_row(s, x0, x1, y_fn, R, seed, L=-1, step=(10, 18), h=(7, 12)):
    """Sedge tufts along a waterline: uneven spacing and heights, each its own seed (never a comb)."""
    g = random.Random(seed)
    x = x0 + g.uniform(0, step[0])
    while x < x1:
        tuft(s, x, y_fn(x) + 1, g.uniform(*h), R, g.randint(0, 99999), L)
        x += g.uniform(*step) * (2.2 if g.random() < 0.25 else 1.0)


def near_meadow(s, x0, x1, top_fn, y_bot, K, seed, L=-1, night=False):
    """g-details-a c2: an articulated near meadow patch (Broders src-8 contour turf + Cardinaux ex-2 dash tufts):
    turf hummocks with lit tops and cool shadow crescents, dash tufts and flower drifts, stones graded by nearness
    (bigger and more faceted toward the frame bottom). Mark size grows with t = (y - top) / (y_bot - top).
    top_fn(x) = the patch's upper ground line; everything is seated on or below it."""
    g = random.Random(seed)
    Tf = K["turf"]
    sh = Tf[2]   # (blue-grey or deepest-turf crescents on the lit near turf read as puddles/holes)
    fl = K["flowers"]
    span = x1 - x0
    rows = 5
    for r in range(rows):   # hummock rows, each nearer and bigger (jittered, never a ruled row; none on the top
        t = 0.3 + 0.7 * (r + 0.5) / rows   # line, where their shadow crescents read as shelves)
        for q in range(int(2 + span / 70)):
            x = x0 + g.uniform(0, span)
            yt = top_fn(x)
            y = yt + (y_bot - yt) * (t + g.uniform(-0.08, 0.08))
            k = 0.5 + 1.1 * t
            hummock(s, x, y, g.uniform(34, 60) * k, g.uniform(6, 10) * k, Tf, sh, g.randint(0, 99999), L)
    if True:   # flower drifts: yellow geum, white, blue gentian, pink campion (night: the kit's moonlit flower inks)
        for q in range(int(span / 30) + 2):
            x = x0 + g.uniform(0.05, 0.95) * span
            yt = top_fn(x)
            t = g.uniform(0.15, 0.9)
            y = yt + (y_bot - yt) * t
            cols = [fl[1], fl[0]] if g.random() < 0.5 else ([fl[3], fl[2]] if g.random() < 0.5 else [fl[2], fl[1]])
            flowers(s, x, y, 22 + 30 * t, 5 + 6 * t, cols, g.randint(0, 99999), n=3 + int(4 * t),
                    r=(1.3 + 0.5 * t, 1.8 + 0.7 * t))
    for q in range(int(span / 60) + 2):   # stones graded by nearness: pebbles up the slope, seated blocks low
        x = x0 + g.uniform(0.05, 0.95) * span
        yt = top_fn(x)
        t = g.uniform(0.1, 1.0) ** 0.8
        y = yt + (y_bot - yt) * t
        w = 8 + 34 * t ** 1.4
        rock(s, x, y, w, w * g.uniform(0.42, 0.6), K, g.randint(0, 99999), L, tufts=t > 0.35,
             cracks=1 if w > 18 else 0, shadow_ink=Tf[3])
    for q in range(int(span / 9)):   # dash tufts last (over the stones' feet), denser and larger toward the viewer
        x = x0 + g.uniform(0, span)
        yt = top_fn(x)
        t = g.random() ** 0.7
        y = yt + 2 + (y_bot - yt) * t
        tuft(s, x, y, 6 + 14 * t, Tf, g.randint(0, 99999), L)


def snow_ledge(s, x, y, w, tilt, t, snow, step, lip, seed):
    """g-details-a c2: one snow ledge seated on its rock step (Yoshida ex-5 / Cardinaux src-7): a dark undercut step
    deeper at the windward end and overshooting the snow a little, a lit lip along the step's top, and a snow
    cushion with a lumpy top and tapering ends. Every ledge has its own outline (no stamped lens)."""
    g = random.Random(seed)
    n = g.randint(7, 10)
    top, bot = [], []
    for i in range(n + 1):
        u = i / n
        px = x + w * u
        base = y + w * u * tilt
        # blunt windward (left) end, thinning lee end; angular top (crayon-cut, not a smooth lens)
        thick = t * g.uniform(0.72, 1.12) * (1.0 - 0.7 * u ** 1.4) if i < n else 0.6
        top.append((px, base - thick))
        bot.append((px, base))
    # the rock step under the snow: a dark riser 2-3x the snow's thickness with a jagged foot, overshooting both ends
    st = [(x - 3, y + 0.5)] + bot[1:-1] + [(x + w + 4, y + w * tilt)]
    sd = []
    for px, py in st[::-1]:
        u = (px - x) / w
        sd.append((px + g.uniform(-2, 2), py + max(2.0, t * g.uniform(1.4, 2.4) * (1.1 - 0.6 * u))))
    s.p(path(st + sd), step)
    s.p(path([(x - 3, y + 0.5)] + [(px, py + 0.3) for px, py in bot[1:]] + [(px, py + 1.8) for px, py in bot[:0:-1]] +
             [(x - 2, y + 2.2)]), lip)
    s.p(smooth_path(top + bot[::-1]), snow)
