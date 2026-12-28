"""Features several peaks asked for in cycle 2: prayer flags (near and far), a sea of cloud, a windy open
sea, a hero ridge through photo points with fall-line flutes.

All motion takes t in [0, 1) (t = fi / nf) and only uses sin(2*pi*(k*t + ...)) with whole k or
floor(...)-poses with whole cycles per loop, so every loop is seamless by construction; still check
`seam_step` (pixlib.loop).
"""
import math
import numpy as np
from .canvas import W, H, BY, put, rng, vnoise, despeckle

FLAG_COLOURS = ('flagb', 'flagw', 'flagr', 'flagg', 'flagy')     # Tibetan order: blue white red green yellow


# ---------------------------------------------------------------- prayer flags
def catenary_points(a, b, sag, k=2.2):
    """Integer points of a hanging string from a=(x, y) to b=(x, y) with `sag` px of drop at the middle
    (cosh shape), continuous (no gaps on steep strings), one point per step."""
    (ax, ay), (bx, by) = a, b
    n = max(2, int(abs(bx - ax) + abs(by - ay)) * 2)
    c0 = math.cosh(k / 2)
    out = []
    for i in range(n + 1):
        t = i / n
        drop = sag * (math.cosh(k * (t - 0.5)) - c0) / (1 - c0)
        p = (int(round(ax + (bx - ax) * t)), int(round(ay + (by - ay) * t + drop)))
        if not out or out[-1] != p:
            if out and abs(out[-1][0] - p[0]) == 1 and abs(out[-1][1] - p[1]) == 1:
                out.append((p[0], out[-1][1]))          # 4-connected: no diagonal hairline steps
            out.append(p)
    return out


def _flag_pose(t, k, flutter, cycles):
    """0 = hanging, 1 = blown flat, 2 = edge-on. Whole `cycles` per loop -> periodic."""
    if not flutter:
        return 0
    ph = (t * cycles + k * 0.37) % 1.0
    return 0 if ph < 0.5 else 1 if ph < 0.75 else 2


def _flag_string_near(img, P, a, b, sag, flags, line='trail', every=3, fi=0, flutter=True, t=None, cycles=None):
    pts = catenary_points(a, b, sag)
    for (x, y) in pts:
        put(img, x, y, P(line))
    if t is None:                                  # old fi-only call: an 8-frame cycle
        t, cycles = (fi % 8) / 8.0, 1
    cycles = cycles or 1
    xs_done = set()
    k = 0
    for i in range(2, len(pts) - 2):
        x, y = pts[i]
        if x in xs_done or (x - pts[0][0]) % every:
            continue
        xs_done.add(x)
        c = P(flags[k % len(flags)])
        pose = _flag_pose(t, k, flutter, cycles)
        if pose == 0:                              # 2x2 hanging
            cells = ((0, 1), (1, 1), (0, 2), (1, 2))
        elif pose == 1:                            # 2x1 blown out flat
            cells = ((0, 1), (1, 1))
        else:                                      # 1x2 edge-on
            cells = ((0, 1), (0, 2))
        for dx, dy in cells:
            put(img, x + dx, y + dy, c)
        k += 1
    return pts


def prayer_flags(img, P, strings, t=0.0, flags=FLAG_COLOURS, line='trail', cycles=2):
    """Strings of prayer flags, each tied to something.

    strings: list of dicts {'a': (x, y), 'b': (x, y), 'sag': px, 'size': 1|2 (far/near, default 1),
             'every': px between flags (default 2 far, 3 near), 'poles': [(x, top_y, ground_y), ...] optional
             1 px poles drawn in `line` (a cairn or rock anchor is the scene's job)}.
    Flags hang below a catenary, every other pixel, cycling the 5 colours (blue white red green yellow).
    Flutter: each flag steps through hanging / flat / edge-on poses, phase-shifted along the string (a wave
    running down it), `cycles` whole cycles per loop -> periodic for any nf. t = fi / nf.
    Every string must end at an anchor: a pole top, a cairn, a roof ridge or a rock. Returns all line points."""
    allpts = []
    for s in strings:
        for (px_, top, ground) in s.get('poles', ()):
            for y in range(int(top), int(ground) + 1):
                put(img, px_, y, P(line))
        size = s.get('size', 1)
        if size >= 2:
            pts = _flag_string_near(img, P, s['a'], s['b'], s.get('sag', 4), flags, line, s.get('every', 3),
                                    flutter=s.get('flutter', True), t=t, cycles=cycles)
        else:
            pts = catenary_points(s['a'], s['b'], s.get('sag', 4))
            for (x, y) in pts:
                put(img, x, y, P(line))
            every = s.get('every', 2)
            done, k = set(), 0
            for i in range(1, len(pts) - 1):
                x, y = pts[i]
                if x in done or (x - pts[0][0]) % every:
                    continue
                done.add(x)
                lift = 1 if (s.get('flutter', True) and k % 3 == 0 and _flag_pose(t, k, True, cycles) == 1) else 0
                c = P(flags[k % len(flags)])
                put(img, x, y + 1 - lift, c)
                put(img, x, y + 2 - lift, c)
                k += 1
        allpts += pts
    return allpts


# ---------------------------------------------------------------- sea of cloud
def cloud_belt(P, img, top, bottom, t=0.0, seed=11, ramp='cloud', heap=10.0, cell=(14, 40), gaps=0.0,
               x0=0, x1=W, light='left', roll=1.0, mask=None):
    """A sea of cloud / cloud belt: a flat-topped fill from row `top` down to row `bottom` with rolling
    cumulus heaps on top (irregular cells, widths in `cell` px, heights up to `heap` px).

    Each cell is a rounded heap; neighbouring cells meet in a dark crease, so the top reads as separate
    cumulus, never as one wavy stripe. Motion (t = fi / nf): every heap breathes (rises and sinks) on its
    own phase with one whole cycle per loop, and a low swell (amplitude `roll` px) runs along the top with
    whole cycles per loop: rolling in place, periodic, no sway. gaps (0..1): fraction of cells left out, so
    what is behind (forest, a ridge) shows through. top/bottom may be numbers or per-column arrays.
    Shading: lit cap (2 rows; the down-sun flank of each heap one step darker), body, shaded base with a
    2-row ordered-dither seam (a large soft transition, the only dither allowed). Draws only where `mask`
    is True if given. Returns the bool mask of cloud pixels."""
    c = P.ramp(ramp)
    n = len(c)
    r = rng(seed)
    top_a = np.broadcast_to(np.asarray(top, dtype=float), (W,)).astype(float)
    bot_a = np.broadcast_to(np.asarray(bottom, dtype=float), (W,)).astype(float)
    # irregular cells across the span (a little beyond, so the edges are not cut cells)
    xs = np.arange(W) + 0.5

    def heaps(seed_r, hscale, gap_frac):
        """Envelope of one row of irregular cells: height per column, owning cell per column."""
        cells = []
        x = x0 - seed_r.random() * cell[1]
        while x < x1 + cell[1]:
            w = cell[0] + seed_r.random() * (cell[1] - cell[0])
            gap = seed_r.random() < gap_frac and not any(c[4] for c in cells[-4:])   # gaps at least 4 cells apart
            cells.append((x, w, hscale * (0.4 + 0.6 * seed_r.random()), seed_r.random(), gap))
            x += w * (0.6 + 0.3 * seed_r.random())
        hgt = np.full(W, -1e9)
        owner = np.full(W, -1)
        cut = np.zeros(W)
        for j, (cx0, w, hmax, ph, gap) in enumerate(cells):
            u = (xs - (cx0 + w / 2)) / (w / 2)
            inside = np.abs(u) < 1
            if gap:                                   # a rounded valley down through the belt
                ug = (xs - (cx0 + w / 2)) / (w * 0.8)
                cut = np.maximum(cut, np.clip(1.4 * (1 - ug * ug), 0, 1) ** 2)
                continue
            h = hmax * (0.8 + 0.2 * math.sin(2 * math.pi * (t + ph))) * np.clip(1 - u * u, 0, 1) ** 0.7
            better = inside & (h > hgt)
            hgt[better] = h[better]
            owner[better] = j
        return hgt, owner, cut

    hgt, owner, cut = heaps(r, heap, gaps)
    fr_h, fr_own, _ = heaps(rng(seed + 101), heap * 0.6, 0.0)     # a front row of lower heaps inside the body
    swell = roll * np.sin(2 * math.pi * (xs / 53.0 - t)) + 0.5 * roll * np.sin(2 * math.pi * (xs / 29.0 - 2 * t) + 1.7)
    ytop = np.round(top_a - np.maximum(hgt, 0) + swell + cut * (bot_a - top_a + heap + 2)).astype(int)
    depth = max(4.0, heap * 0.9)
    yfr = np.round(top_a + depth - np.maximum(fr_h, 0) + swell * 0.5 + cut * (bot_a - top_a + heap)).astype(int)
    out = np.zeros((H, W), dtype=bool)
    slope = np.gradient(ytop.astype(float))
    fslope = np.gradient(yfr.astype(float))
    sun = -1 if light == 'left' else 1
    for x in range(max(0, int(x0)), min(W, int(x1))):
        if owner[x] < 0 and cut[x] <= 0:
            continue
        y0, y1 = ytop[x], int(round(bot_a[x]))
        if y1 - y0 < 3:                                           # no 1-2 px remnants at the floor of a gap
            continue
        has_front = fr_own[x] >= 0
        for y in range(max(0, y0), min(H, y1 + 1)):
            if mask is not None and not mask[y, x]:
                continue
            d = y - y0
            if has_front and y >= yfr[x] and y < y1 - 2:          # front heap: its own lit cap, then body
                d2 = y - yfr[x]
                k = (0 if fslope[x] * sun <= 0.35 else 1) if d2 == 0 else 1 if (d2 < 5 or (d2 == 5 and BY[y, x] > 0.5)) else 2
            elif d <= 1:
                k = 0 if slope[x] * sun <= 0.35 else 1
            elif y < yfr[x] - 2 or not has_front:                 # back heap body
                k = 1 if (has_front or d <= 5) else 2
            else:
                k = 2                                             # shadow under the back heap, above the front
            if y >= y1 - 1:
                k = min(n - 1, 3) if (y == y1 or BY[y, x] > 0.5) else 2
            img[y, x] = c[min(n - 1, k)]
            out[y, x] = True
    return out


# ---------------------------------------------------------------- cloud masses (a broken belt)
def cloud_masses(P, seed, x0, x1, base, gaps=(), size=(14, 38), height=(5, 12), step=(0.42, 0.3),
                 front='auto', scraps=(), ramp='cloud', jitter=4):
    """A cloud belt of SEPARATE cumulus masses of very different size (lifted from kilimanjaro.py
    belt_masses; Kilimanjaro's belt, ref-1): a back row of cell-sprite masses whose feet sit on row `base`
    (+-jitter/2), x from x0 to x1, overlapping by ~half their width; `gaps` [(g0, g1), ...] are columns kept
    open (forest shows through; no mass runs into a gap); a lower front row of smaller masses over the back
    row's feet; optional loose `scraps` [(x, y, w, h)] lower down, in front of the land.
    front: 'auto' (one small mass every ~60 px, outside gaps), None, or [(x, w, h), ...] explicit.
    Returns a list of dicts (spr, x, y, ph, depth[, scrap]) sorted back to front: draw with
    paint_masses(img, masses, t) and, after the land in front, paint_masses(img, masses, t, scraps=True).
    Motion: each mass rises/sinks 1 px on its own phase, one cycle per loop (no drift, no sway, no boil).
    kilimanjaro.py: cloud_masses(P, 611, -14, W + 4, BELT_BOT, [(54, 74), (252, 266)],
    front=[(8, 22, 7), (96, 30, 8), (150, 18, 6), (205, 34, 8), (284, 26, 7)],
    scraps=[(30, 131, 16, 5), (182, 135, 12, 4)]) gives its masses exactly."""
    from .sky import cloud_sprite
    r = rng(seed)
    out = []
    gaps = [tuple(g) for g in gaps]
    x = x0
    while x < x1:
        if any(g0 - 6 <= x < g1 for g0, g1 in gaps):
            x = next(g1 for g0, g1 in gaps if g0 - 6 <= x < g1) + int(r.random() * 3)
            continue
        big = r.random() ** 1.3
        w = int(size[0] + big * size[1])
        h = int(height[0] + big * height[1] + r.random() * 3)
        for g0, g1 in gaps:                              # never run a mass into a gap
            if x < g0 < x + w:
                w = max(10, g0 - x + 2)
        yb = int(round(base + 1 + (r.random() - 0.6) * jitter))
        spr = cloud_sprite(P, r, w, h, ramp=ramp)
        out.append(dict(spr=spr, x=x, y=yb - h + 1, ph=r.random(), depth=r.random()))
        x += int(w * (step[0] + r.random() * step[1]))
    if front == 'auto':
        front = []
        fx = x0 + 22
        while fx < x1 - 10:
            fw = 18 + int(r.random() * 16)
            if not any(fx - 4 < g1 and g0 < fx + fw + 4 for g0, g1 in gaps):
                front.append((fx, fw, 6 + int(r.random() * 3)))
            fx += 50 + int(r.random() * 30)
    for fx, fw, fh in (front or ()):
        spr = cloud_sprite(P, r, fw, fh, ramp=ramp)
        out.append(dict(spr=spr, x=fx, y=int(base + 3 - fh), ph=r.random(), depth=1.0 + r.random()))
    for sx, sy, sw, sh in scraps:
        spr = cloud_sprite(P, r, sw, sh, ramp=ramp)
        out.append(dict(spr=spr, x=sx, y=sy, ph=r.random(), depth=3.0, scrap=True))
    out.sort(key=lambda m: m['depth'])
    return out


def mass_dy(m, t):
    """-1, 0 or +1 rows for mass m at loop phase t (one cycle per loop, own phase)."""
    return int(round(0.75 * math.sin(2 * math.pi * (t + m['ph']))))


def paint_masses(img, masses, t=0.0, scraps=False, mask=None):
    """Draw cloud_masses() (the belt, or with scraps=True only the loose scraps) at loop phase t."""
    from .sky import blit
    for m in masses:
        if bool(m.get('scrap')) != scraps:
            continue
        blit(img, m['spr'], m['x'], m['y'] + mass_dy(m, t), mask=mask)


# ---------------------------------------------------------------- windy open sea
def paint_sea(P, img, hz, shore0, t=0.0, seed=51, sea='sea', foam='foam', night=False, breakers=4, spacing=6,
              wash=True, breathe=0.9):
    """An open, windy bay (lifted from table-mountain.py): no mirror. Value bands darken -> lighten from the
    horizon row `hz` to the shore; one-row light streaks and whitecaps blink on seeded phases; `breakers`
    rolling foam lines `spacing` px apart move toward the shore one spacing per loop (each builds out of the
    swell far out and dies into the wash, so the seam has no pop); a wash of foam lace over pale water along
    the shore, its edge breathing `breathe` px per loop.
    shore0: per-column shore row (array of W floats, or a function x -> row). sea: ramp dark (far) -> light
    (near), 5-7 steps; foam: [white, light, pale]. Night: no whitecaps (add moon/city glitter yourself).
    Returns the per-column shore rows at t."""
    sw_ = sea
    sea, foam = P.ramp(sea), P.ramp(foam)
    ns = len(sea)
    if callable(shore0):
        shore0 = np.array([shore0(x) for x in range(W)], dtype=float)
    shore0 = np.asarray(shore0, dtype=float)

    def shore(x):
        return shore0[x] + breathe * math.sin(2 * math.pi * t + x * 0.07)

    sw = vnoise(seed)
    r = rng(seed + 2)
    for x in range(W):
        sh = shore(x)
        for y in range(hz, min(H, int(math.ceil(sh)) + 1)):
            d = (y - hz) / max(1.0, shore0[x] - hz)
            v = d * (ns - 0.4) + (float(sw(x * 0.07 + y * 1.3)) - 0.5) * 1.1
            img[y, x] = sea[int(min(ns - 1, max(0, v)))]
    for i in range(150):
        x, y = int(r.random() * W), hz + 1 + int((r.random() ** 1.4) * 26)
        ln = 2 + int(r.random() * (2 + (y - hz) * 0.18))
        ph = r.random()
        on = ((t + ph) % 1.0) < 0.6
        whitecap = r.random() < (0.04 + (y - hz) * 0.006) and not night
        if whitecap:
            ln = 2 + int(r.random() * 2)
        if not on or y >= H:
            continue
        for xx in range(x, min(W, x + ln)):
            if y < shore0[xx] - 22:
                cur = int(img[y, xx])
                if whitecap:
                    img[y, xx] = foam[0] if xx < x + ln - 1 else foam[1]
                elif cur in sea[:-1]:
                    img[y, xx] = sea[sea.index(cur) + 1]
    bn = vnoise(seed + 6)
    far = spacing * breakers
    for k in range(breakers):
        off = far - spacing * (k + t)
        if off < 1.5:
            continue
        thr = 0.36 + max(0.0, off - 15) * 0.075 + max(0.0, 5 - off) * 0.18
        for x in range(W):
            yb = int(round(shore0[x] - off + 0.9 * math.sin(x * 0.05 + off * 0.7)))
            seg = float(bn(x * 0.022 + off * 0.53))
            if seg < thr or yb <= hz or yb + 3 >= H:
                continue
            stag = float(bn(x * 0.045 + 300))
            th = 1 if (off > 10.5 + 3 * stag or seg < 0.45) else 2
            if off < 11.5 + 3 * stag:
                img[yb - 1, x] = sea[min(2, ns - 1)]
            for j in range(th):
                img[yb + j, x] = foam[0]
            img[yb + th, x] = foam[1]
    if wash:
        ln = vnoise(seed + 8)
        for x in range(W):
            sh = shore(x)
            for y in range(int(sh) - 3, int(math.ceil(sh)) + 1):
                if not 0 <= y < H:
                    continue
                v = float(ln(x * 0.15 + y * 0.9 + 3 * math.sin(2 * math.pi * t)))
                img[y, x] = foam[0] if v > 0.66 else foam[1] if v > 0.4 else foam[min(2, len(foam) - 1)] \
                    if y > sh - 2 else sea[-1]
    return np.array([shore(x) for x in range(W)])


# ---------------------------------------------------------------- hero ridge from photo points
def hero_from_points(pts, rough=1.0, seed=7, lock=3.0, x0=0, x1=W):
    """A hero ridge (row per column, floats; H outside [x0, x1)) through measured photo points.

    pts: [(x, y), ...] in art pixels, read off a reference photo scaled to the frame (summit, shoulders,
    notches, the ends at the frame edges). Between points the ridge is straight (crisp, like the photo's
    edges), plus `rough` px of crisp roughness: two octaves of value noise, quantised to whole pixels and
    faded to 0 within `lock` px of every measured point, so the measured points stay exact.
    Build the hero mask with `rows >= ridge` (np.arange(H)[:, None] >= ridge[None, :])."""
    pts = sorted((float(x), float(y)) for x, y in pts)
    px = np.array([p[0] for p in pts])
    py = np.array([p[1] for p in pts])
    xs = np.arange(W) + 0.5
    base = np.interp(xs, px, py)
    n1, n2 = vnoise(seed), vnoise(seed + 1)
    noise = (n1(xs / 5.0) - 0.5) * 1.4 + (n2(xs / 1.7) - 0.5) * 0.6
    dist = np.min(np.abs(xs[:, None] - px[None, :]), axis=1)
    fade = np.clip(dist / max(lock, 1e-6), 0, 1)
    ridge = np.round(base + rough * noise * fade)
    for x, y in pts:                                     # measured points exact
        xi = int(x)
        if 0 <= xi < W:
            ridge[xi] = round(y)
    ridge[: max(0, int(x0))] = H
    ridge[int(x1):] = H
    return ridge


def hero_flutes(img, mask, summit, lit, shade, n=11, spread=1.1, seed=5, start=4, length=(0.45, 1.0),
                light='left', only=None, reach=None, clean=True):
    """Fall-line flutes / ribs from the summit (spires: Ama Dablam, Matterhorn, Machapuchare).

    Ribs radiate down from `summit` (x, y) at irregular angles within +-`spread` rad of straight down,
    each wiggling a little with distance (noise in angle space) and ending at a random fraction `length`
    of `reach` px (default: the mask's depth). Each rib is a crisp lit line (index `lit`) on its sun side
    and a shade line (index `shade`) on the other, widths growing with distance (1 px near the summit,
    2-3 px low down). Only pixels inside `mask` (and, if `only` is given, whose colour is in `only`, e.g.
    the snow ramp) are changed. Single-pixel leftovers are despeckled. Returns pixels changed."""
    sx, sy = summit
    r = rng(seed)
    ys, xs = np.nonzero(mask)
    if reach is None:
        reach = float(ys.max() - sy) if len(ys) else 50.0
    angs = np.sort(r.uniform(-spread, spread, n))
    lens = r.uniform(length[0], length[1], n) * reach
    wig = [vnoise(seed * 31 + j) for j in range(n)]
    sel = ys > sy + start
    ys, xs = ys[sel], xs[sel]
    if only is not None:
        keep = np.isin(img[ys, xs], np.asarray(list(only)))
        ys, xs = ys[keep], xs[keep]
    dx, dy = xs + 0.5 - sx, ys + 0.5 - sy
    rad = np.hypot(dx, dy)
    th = np.arctan2(dx, dy)                               # 0 = straight down, + = to the right
    sun = -1 if light == 'left' else 1
    changed = 0
    before = img.copy()
    for j in range(n):
        a = angs[j] + (wig[j](rad / 7.0) - 0.5) * 0.12
        off = (th - a) * rad                              # signed px distance across the rib
        w = 1 + rad * 0.025
        on = rad < lens[j]
        litm = on & (off * sun >= 0) & (np.abs(off) < w)
        shm = on & (off * sun < 0) & (np.abs(off) < w * 0.9)
        img[ys[litm], xs[litm]] = lit
        img[ys[shm], xs[shm]] = shade
    if clean:
        m = np.zeros(img.shape, dtype=bool)
        m[ys, xs] = True
        despeckle(img, m)
    changed = int((img != before).sum())
    return changed
