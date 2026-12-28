"""detail_c_us: Pacific Northwest items in detail_c's grammar (Track T, builder T-3, 2026-12-28 pm, t-details-r).

Mount Rainier from Reflection Lakes (references/rainier/notes.md, ref-1..4; _culture/notes.md USA/PNW):
- subalpine fir (narrow spire, short drooping tiers, ragged leader) and mountain hemlock (broader skirt, lobed
  pendulous tiers, the leader nodding to one side), white snags, stands with gaps graded by distance;
- Paradise-style subalpine meadow: broadleaf lupine spikes, magenta paintbrush, avalanche lily, bistort, pink
  mountain heather mats, sedge tufts, each drawn as a clump with internal tone and gathered into drifts;
- rounded andesite boulders seated in the meadow with moss and tufts (no faceted low-poly planes, no straight cracks);
- life: hikers, a photographer at a tripod, a black-tailed deer, a Steller's jay, ravens.
Every item: many sub-shapes, 3-5 tones from one ramp, lit on the `lit` side (-1 = from the left), a seat shadow.
Ramps are registered into detail_c.DAY at import so detail_c.Inks (day / moonlit night) handles them.
"""
import math

import numpy as np

from . import detail_c as D
from .detail_c import blob, poly, band, taper, mix, ground_shadow, S_MIN, hazed

D.DAY.update(
    fir=[(16, 40, 38), (26, 58, 48), (44, 82, 58), (78, 112, 70)],
    hemlock=[(20, 44, 42), (34, 64, 52), (56, 90, 62), (92, 120, 76)],
    snag=[(110, 104, 100), (170, 164, 154), (214, 208, 196)],
    andesite=[(84, 70, 78), (120, 104, 108), (160, 142, 138), (196, 180, 168)],
    moss=[(70, 96, 44), (104, 128, 56)],
    meadow=[(34, 64, 38), (56, 94, 46), (88, 128, 58), (134, 162, 78)],
    lupine=[(70, 56, 140), (104, 90, 190), (150, 138, 222), (196, 188, 240)],
    paintbrush=[(150, 30, 80), (200, 50, 110), (236, 110, 156)],
    lily=[(196, 196, 186), (238, 236, 226), (254, 252, 244)], lily_eye=(232, 184, 52),
    bistort=[(190, 186, 170), (232, 228, 214), (250, 248, 238)],
    heather=[(30, 52, 40), (50, 78, 48), (80, 104, 58)], bell=[(186, 70, 130), (226, 128, 176)],
    leaf=[(38, 72, 40), (62, 104, 50), (96, 136, 62)],
    deer=[(84, 60, 44), (124, 92, 64), (164, 128, 90), (210, 190, 160)],
    jay=[(22, 26, 46), (40, 64, 140), (70, 110, 196)],
    sedge=[(64, 90, 44), (98, 124, 56), (142, 156, 80)],
)


# ---------------------------------------------------------------------------------------------- conifers
def fir(dr, x, y, h, inks, rng, lit=-1, ground=None, t=0.0, kind="fir"):
    """Subalpine fir / mountain hemlock: a narrow spire of drooping branch tiers. Far (h < 30 canvas px): one
    ragged-edged silhouette with a lit half. Near: per tier a shade fan, a mid fan and a lit upper rim on the sun
    side; trunk between the low tiers; a ragged leader (fir) or a nodding leader (hemlock)."""
    ramp = hazed(inks, inks.ramp(kind), t)
    hem = kind == "hemlock"
    w = h * (rng.uniform(0.34, 0.4) if hem else rng.uniform(0.26, 0.32))
    if ground is not None:
        ground_shadow(dr, x, y, w * 1.2, ground, lit, h=max(S_MIN * 0.5, h * 0.035))
    if h < 34:
        # far spire: zigzag silhouette (tier notches) + lit half; >= 3 app px wide
        w = max(w, S_MIN)
        n = max(3, int(h / 7))
        L, R = [], []
        for i in range(n + 1):
            u = i / n
            yy = y - h * u
            half = w * 0.5 * (1 - u) ** 0.9
            j = rng.uniform(0.75, 1.1)
            L.append((x - half * j, yy))
            R.append((x + half * rng.uniform(0.75, 1.1), yy))
            if i < n:
                L.append((x - half * 0.55, yy - h / n * 0.45))
                R.append((x + half * 0.55, yy - h / n * 0.45))
        tip = (x + (lit * -1.5 if hem else rng.normal(0, 0.8)), y - h * 1.04)
        poly(dr, L + [tip] + R[::-1], ramp[1])
        return
    tr = hazed(inks, inks.ramp("trunk"), t)
    tw = max(4.0, w * 0.08)
    if h > 90:
        taper(dr, (x, y), (x, y - h * 0.5), tw, 4.0, tr[0])
    nt = max(5, int(h / (9 if hem else 8)))
    tiers = []
    for i in range(nt):
        u = i / (nt - 1)
        ty = y - h * (0.08 + 0.86 * u)
        half = w * 0.5 * ((1 - u) ** (0.75 if hem else 0.95)) * rng.uniform(0.7, 1.15) + w * 0.05
        if rng.random() < 0.12 and 0.2 < u < 0.8:
            half *= 0.55                                    # a broken / short tier: ragged outline
        droop = h * (0.05 if hem else 0.035) * (1 - u * 0.4)
        th = h * (0.075 if hem else 0.06)
        tiers.append((ty, half, droop, th, u))
    for side_pass in (0, 1, 2):
        if side_pass == 1:
            # the sun side as ONE continuous mass (tier tips joined), not a pile of small pieces
            side = lit
            pts = [(x + side * 1.0, y - h * 0.08 + tiers[0][3] * 0.3)]
            for ty, half, droop, th, u in tiers:
                pts += [(x + side * half * 0.92, ty + droop * 0.9), (x + side * half * 0.4, ty + th * 0.1)]
            pts += [(x + side * 1.0, y - h * 0.97)]
            poly(dr, pts, ramp[1])
            continue
        if side_pass == 2 and h < 110:
            continue
        for ty, half, droop, th, u in tiers:
            for side in (-1, 1):
                sun = side == lit
                tip = (x + side * half, ty + droop)
                mid = (x + side * half * 0.5, ty + droop * 0.15 - th * 0.25)
                if side_pass == 0:
                    body = [(x, ty - th * 0.7), mid, tip, (tip[0] - side * half * 0.18, tip[1] + th * 0.5),
                            (x + side * half * 0.45, ty + th * 0.55), (x, ty + th * 0.35)]
                    if hem:                                  # pendulous lobes along the lower edge
                        body.insert(4, (x + side * half * 0.7, ty + droop + th * 0.75))
                    poly(dr, body, ramp[0])
                elif side_pass == 1 and sun:
                    poly(dr, [(x + side * 1.0, ty - th * 0.6), mid, (tip[0] - side * half * 0.08, tip[1] - th * 0.05),
                              (x + side * half * 0.5, ty + th * 0.3), (x + side * 1.0, ty + th * 0.15)], ramp[1])
                elif side_pass == 2 and sun and half * 0.35 >= S_MIN * 0.6:
                    poly(dr, [(x + side * half * 0.15, ty - th * 0.55), mid,
                              (tip[0] - side * half * 0.2, tip[1] - th * 0.2), (x + side * half * 0.4, ty)], ramp[2])
                    if h > 160 and rng.random() < 0.4:
                        poly(dr, blob(mid[0], mid[1] - th * 0.05, half * 0.14, th * 0.2, 6, rng, 0.2), ramp[3])
    # leader
    if hem:
        lx = x + lit * -1 * h * 0.035
        taper(dr, (x, y - h * 0.9), (lx, y - h * 1.03), max(4.0, tw * 0.8), 4.0, ramp[1])
        poly(dr, blob(lx, y - h * 1.02, max(S_MIN * 0.5, h * 0.012), max(S_MIN * 0.5, h * 0.018), 5, rng, 0.2), ramp[1])
    else:
        lw = max(4.0, w * 0.1)
        poly(dr, [(x - lw, y - h * 0.9), (x - lw * 0.3, y - h * 0.97), (x + rng.normal(0, 1), y - h * 1.06),
                  (x + lw * 0.4, y - h * 0.96), (x + lw, y - h * 0.9)], ramp[1])


def snag(dr, x, y, h, inks, rng, lit=-1, t=0.0):
    """A silver snag: a bleached trunk with a broken top and a few stub branches, lit side pale."""
    r = hazed(inks, inks.ramp("snag"), t)
    w = max(5.0, h * 0.045)
    top = y - h
    taper(dr, (x, y), (x + rng.normal(0, w * 0.3), top), w, max(4.0, w * 0.5), r[0])
    taper(dr, (x + lit * w * 0.22, y), (x + lit * w * 0.1, top + h * 0.06), w * 0.45, 4.0, r[1])
    for _ in range(int(rng.integers(2, 5))):
        u = rng.uniform(0.25, 0.85)
        s = rng.choice([-1, 1])
        by = y - h * u
        band(dr, (x, by), (x + s * h * rng.uniform(0.05, 0.11), by - h * 0.04), 4.0, r[0 if s != lit else 1])
    if h > 60:
        taper(dr, (x + lit * w * 0.25, y - h * 0.3), (x + lit * w * 0.18, y - h * 0.8), w * 0.22, 4.0, r[2])


def stands(dr, mask, height_of, inks, rng, lit=-1, t_of=None, seed=7, x_step=0.26, y_step=0.22,
           gap_thr=0.22, snag_p=0.006, ytop=None):
    """The conifer wall as stands: rows from the wall's crest down to the shore, tree height from `height_of(y,x)`
    (camera distance), x/y spacing proportional to that height. A low-frequency value noise groups trees into
    stands (core trees taller), gaps below `gap_thr` leave dark gullies and clearings; fir:hemlock ~ 6:4, a few
    snags. Returns the number of trees."""
    H, W = mask.shape
    noise = value_noise(W, H, cell=170, seed=seed) * 0.65 + value_noise(W, H, cell=60, seed=seed + 1) * 0.35
    has = mask.any(axis=0)
    rows = np.nonzero(mask.any(axis=1))[0]
    if not len(rows):
        return 0
    y = float(rows.min()) + 4
    n = 0
    trees = []
    while y < rows.max():
        yi = int(y)
        h0 = height_of(yi, W // 2)
        x = rng.uniform(0, h0 * x_step)
        while x < W:
            xi = int(x)
            hh = height_of(yi, xi)
            yy = int(min(H - 1, yi + rng.normal(0, hh * 0.06)))
            if mask[yy, xi] and has[xi]:
                nv = noise[yy, xi]
                if nv >= gap_thr or rng.random() < 0.06:
                    k = "fir" if rng.random() < 0.6 else "hemlock"
                    hk = hh * (0.62 + 0.75 * min(1.0, max(0.0, (nv - gap_thr) / 0.45))) * rng.uniform(0.85, 1.12)
                    tt = t_of(yy, xi) if t_of else 0.0
                    if rng.random() < snag_p and hk > 50:
                        trees.append((yy, "snag", xi, hk * 1.05, tt, int(rng.integers(1 << 30))))
                    else:
                        trees.append((yy, k, xi + rng.normal(0, hh * 0.05), hk, tt, int(rng.integers(1 << 30))))
            x += hh * x_step * rng.uniform(0.7, 1.3)
        y += max(4.0, h0 * y_step)
    trees.sort(key=lambda r: r[0])
    for yy, k, xx, hk, tt, s in trees:
        r = np.random.default_rng(s)
        if k == "snag":
            snag(dr, xx, yy, hk, inks, r, lit, tt)
        else:
            fir(dr, xx, yy, hk, inks, r, lit, None, tt, k)
        n += 1
    return n


def stand_wall(dr, mask, height_of, inks, rng, lit=-1, night=False, nrows=4):
    """The conifer wall as merged STANDS (no carpet of single spires): rows from the crest (far, small, hazy)
    down to the shore (near, big, clear). Each stand is ONE silhouette with a ragged spire top, its sun-side part
    in a lit tone and the rest in shade; dark gullies between stands; a few taller emergent spires with a lit
    flank and white snags in the near rows. The crest row has low blunt teeth: a calm ragged line on the snow."""
    H, W = mask.shape
    has = mask.any(axis=0)
    xs = np.nonzero(has)[0]
    if not len(xs):
        return 0
    crest = np.where(has, np.argmax(mask, axis=0), H).astype(np.float64)
    shore = np.where(has, H - 1 - np.argmax(mask[::-1], axis=0), 0).astype(np.float64)
    # calm crest: running mean over ~60 canvas px of the valid columns
    k = 61
    cv = np.interp(np.arange(W), xs, crest[xs])
    sv = np.interp(np.arange(W), xs, shore[xs])
    cv = np.convolve(np.pad(cv, k // 2, mode="edge"), np.ones(k) / k, mode="valid")
    fr = hazed(inks, inks.ramp("fir"), 0.0)
    gully = mix(fr[0], (4, 10, 18) if not night else (6, 6, 22), 0.35)
    sn = inks.ramp("snag")
    n = 0
    # row values from inks the wall already uses: far rows one step lighter, the nearest row one step darker
    trip = []
    for r in range(nrows):
        f = r / nrows
        rp = hazed(inks, inks.ramp("fir" if r % 2 == 0 else "hemlock"), 0.24 * (1 - f))
        trip.append(tuple(tuple(int(v) for v in c) for c in
                          (rp[0], mix(rp[0], rp[1], 0.55), rp[2] if r >= 1 else mix(rp[1], rp[2], 0.5))))
    ladder = sorted({c for t3 in trip for c in t3} | {tuple(int(v) for v in gully)}, key=lambda c: sum(c))

    def step(c, k):
        i = ladder.index(c)
        return ladder[int(np.clip(i + k, 0, len(ladder) - 1))]
    for r in range(nrows):
        f = r / nrows
        shade, body, litc = trip[r]
        if r == 0:                                                  # far rows: one light value (+ lit flanks)
            shade, body, litc = litc, litc, step(litc, 1)
        elif r == nrows - 1:                                        # nearest row: one dark value (+ lit flanks)
            shade, body, litc = shade, shade, body
        else:                                                       # middle rows: one mid value (+ lit flanks)
            shade = body
        def rowy(x):
            xi = int(np.clip(x, 0, W - 1))
            return cv[xi] + (sv[xi] - cv[xi]) * f * 0.92 + (4 if r == 0 else 0)
        x = -rng.uniform(0, 80)
        while x < W:
            yi = int(np.clip(rowy(x), 0, H - 1))
            h = height_of(yi, int(np.clip(x, 0, W - 1))) * (0.45 if r == 0 else 0.8 + 0.25 * f)
            sw = rng.uniform(6, 14) * h * 0.3                     # stand width: 6-14 spires
            gap = rng.uniform(0.0, 0.25) * h * 0.32 if r > 0 else rng.uniform(0, 0.4) * h * 0.3
            a, b = x, min(W + 20, x + sw)
            # the ragged spire top
            top = []
            spires = []
            xx = a
            while xx < b:
                if r == 0:                                          # crest row: broad low crowns, a calm line
                    w = rng.uniform(22, 40)
                else:
                    w = max(14.0, h * 0.3 * rng.uniform(0.8, 1.25))
                u = (xx + w / 2 - a) / max(1.0, b - a)
                core = 0.72 + 0.4 * math.sin(math.pi * min(1.0, max(0.0, u)))
                hh = h * core * rng.uniform(0.75, 1.1) if r else rng.uniform(7, 15)
                emerg = r >= 1 and rng.random() < 0.06
                if emerg:
                    hh *= 1.5
                    w *= 1.5
                by = rowy(xx + w / 2)
                tipw = 3.0 if r else 1.5
                top += [(xx, by - hh * 0.25), (xx + w / 2 - tipw, by - hh), (xx + w / 2 + tipw, by - hh)]
                spires.append((xx, w, by, hh, emerg))
                xx += w * rng.uniform(0.75, 0.95)
            top.append((xx, rowy(xx) - h * 0.2))
            bot_y = [rowy(p[0]) + (h * 1.6 if r < nrows - 1 else 0) for p in top]
            if r == nrows - 1:
                bot_y = [sv[int(np.clip(p[0], 0, W - 1))] + 2 for p in top]
            body_pts = top + [(p[0], yb) for p, yb in zip(top[::-1], bot_y[::-1])]
            poly(dr, body_pts, body)
            # nearer rows: a second tier of spires inside the stand (trees in front of trees), each >= 7 app px
            # wide, in the body/shade tone of its side, so the stand reads as layered crowns and not a flat slab
            if r == nrows - 1:
                inner = []
                for x0, w, by, hh, emerg in spires:
                    if hh >= 48 and rng.random() < 0.75:
                        ix = x0 + w * rng.uniform(0.3, 0.7)
                        iy = by + hh * rng.uniform(0.5, 0.8)
                        ih = hh * rng.uniform(0.7, 0.95)
                        iw = max(14.0, w * rng.uniform(0.9, 1.2))
                        inner.append((ix, iy, ih, iw))
            else:
                inner = []
            # shade side: the stand's lee part (away from the light), a ragged slanting boundary
            cut = a + (b - a) * rng.uniform(0.4, 0.6)
            sh_pts = [p for p in top if (p[0] - cut) * lit < 0]
            if len(sh_pts) >= 2:
                y0 = min(p[1] for p in sh_pts)
                if lit < 0:
                    yb = bot_y[-1]
                    poly(dr, sh_pts + [(sh_pts[-1][0], yb), (cut - h * 0.9, yb),
                                       (cut - h * 0.45 + rng.normal(0, h * 0.08), (y0 + yb) / 2),
                                       (cut, y0 + h * 0.2)], shade)
            # inner tier drawn over the lit/shade split: dark spires on the lit side, mid spires on the shade side
            for ix, iy, ih, iw in inner:
                c_in = mix(shade, body, 0.35) if (ix - cut) * lit >= 0 else mix(body, shade, 0.35)
                poly(dr, [(ix - iw / 2, iy), (ix - iw * 0.18, iy - ih * 0.55), (ix - 1.5, iy - ih), (ix + 1.5, iy - ih),
                          (ix + iw * 0.18, iy - ih * 0.55), (ix + iw / 2, iy)], c_in)
            # lit flanks on the bigger spires (>= 4 app px wide), in the lit tone: the spire's sun-side half
            for x0, w, by, hh, emerg in spires:
                if (w * 0.5 >= 13 and (x0 - cut) * lit >= 0 and rng.random() < 0.7) or emerg:
                    tip = (x0 + w / 2, by - hh)
                    poly(dr, [tip, (x0 - (2 if emerg else 0), by - hh * 0.22), (x0 + w * 0.2, by - hh * 0.1),
                              (x0 + w * 0.5, by - hh * 0.3)], litc)
            # snags: none (thin pale verticals read as streaks across the wall)
            if False:
                sx = a + rng.uniform(0.2, 0.8) * (b - a)
                sy = rowy(sx)
                shh = h * rng.uniform(0.9, 1.25)
                taper(dr, (sx, sy + h * 0.1), (sx + rng.normal(0, 2), sy - shh), 8.0, 6.0, sn[1])
            # the gully to the next stand: a shade wedge narrowing downward
            if r > 0 and gap > 14 and rng.random() < 0.3:
                gy = rowy(b + gap / 2)
                poly(dr, [(b - 2, gy - h * 0.2), (b + gap + 2, gy - h * 0.2), (b + gap * 0.62, gy + h * 0.9),
                          (b + gap * 0.38, gy + h * 0.9)], mix(gully, shade, 0.5))
            n += 1
            x = b + gap
    return n


def value_noise(W, H, cell=64, seed=1):
    r = np.random.default_rng(seed)
    gw, gh = W // cell + 3, H // cell + 3
    g = r.random((gh, gw))
    ys = np.arange(H) / cell
    xs = np.arange(W) / cell
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = ys - y0, xs - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]
    b = g[y0][:, x0 + 1]
    c = g[y0 + 1][:, x0]
    d = g[y0 + 1][:, x0 + 1]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


# ---------------------------------------------------------------------------------------------- meadow
def sedge(dr, x, y, s, inks, rng, lit=-1):
    D.tuft(dr, x, y, s, inks.ramp("sedge"), rng, lit)


def lupine(dr, x, y, s, inks, rng, lit=-1):
    """Broadleaf lupine: a rosette of palmate leaves, 1-4 tapering flower spikes of stacked florets (shade, mid,
    lit side, pale buds at the tip)."""
    lp, lf = inks.ramp("lupine"), inks.ramp("leaf")
    for k in range(int(rng.integers(3, 6))):                # palmate leaves: little star-fans
        lx, ly = x + rng.normal(0, s * 0.18), y - s * rng.uniform(0.02, 0.18)
        r = max(S_MIN * 0.8, s * rng.uniform(0.1, 0.15))
        poly(dr, blob(lx, ly, r * 1.3, r * 0.6, 8, rng, 0.35), lf[0])
        if r >= S_MIN * 1.6:
            poly(dr, blob(lx + lit * r * 0.3, ly - r * 0.2, r * 0.8, r * 0.35, 7, rng, 0.3), lf[1 + (k % 2)])
    for k in range(int(rng.integers(1, 5))):
        sx = x + rng.normal(0, s * 0.16)
        sh = s * rng.uniform(0.6, 1.0)
        sw = max(S_MIN * 1.2, s * rng.uniform(0.13, 0.18))
        base = y - s * 0.12
        lean = rng.normal(0, sw * 0.3)
        # one spike silhouette with scalloped floret edges (one ink), one lit strip, a pale bud tip: no flecks
        nf = max(3, int(sh / max(S_MIN * 1.2, sw * 0.6)))
        Lp, Rp = [], []
        for i in range(nf + 1):
            u = i / nf
            fy = base - sh * (0.12 + 0.88 * u)
            fx = sx + lean * u
            ww = sw * (1 - 0.65 * u) * 0.5 * (1.15 if i % 2 else 0.9)
            Lp.append((fx - ww, fy))
            Rp.append((fx + ww, fy))
        poly(dr, Lp + Rp[::-1], lp[0])
        if sw * 0.45 >= S_MIN:
            strip = [(p[0] if lit < 0 else q[0] - (q[0] - p[0]) * 0.45, p[1]) for p, q in zip(Lp[1:-1], Rp[1:-1])]
            strip2 = [((p[0] + (q[0] - p[0]) * 0.45) if lit < 0 else q[0], p[1]) for p, q in zip(Lp[1:-1], Rp[1:-1])]
            poly(dr, strip + strip2[::-1], lp[2])
        tx, ty = Lp[-1][0] + (Rp[-1][0] - Lp[-1][0]) / 2, Lp[-1][1]
        poly(dr, blob(tx, ty + S_MIN * 0.4, max(S_MIN * 0.6, sw * 0.25), max(S_MIN * 0.8, sw * 0.4), 6, rng, 0.15), lp[3])


def paintbrush(dr, x, y, s, inks, rng, lit=-1):
    """Magenta paintbrush: 3-6 stems, each topped by a pointed bract head (shade core, mid bracts, lit tips)."""
    pb, lf = inks.ramp("paintbrush"), inks.ramp("leaf")
    for k in range(int(rng.integers(3, 7))):
        sx = x + rng.normal(0, s * 0.2)
        sh = s * rng.uniform(0.45, 0.85)
        top = (sx + rng.normal(0, s * 0.05), y - sh)
        band(dr, (sx, y), top, max(4.0, s * 0.05), lf[0])
        r = max(S_MIN * 0.9, s * rng.uniform(0.09, 0.13))
        poly(dr, blob(top[0], top[1] + r * 0.3, r, r * 1.4, 7, rng, 0.3), pb[0])
        if r < S_MIN * 1.4:
            poly(dr, blob(top[0] + lit * r * 0.25, top[1] - r * 0.1, r * 0.6, r * 1.0, 6, rng, 0.2), pb[2])
            continue
        for j in range(3):
            a = -math.pi / 2 + (j - 1) * 0.7
            px, py = top[0] + math.cos(a) * r * 0.7, top[1] + math.sin(a) * r * 0.9
            poly(dr, [(top[0] - r * 0.3, top[1]), (px, py - r * 0.3), (top[0] + r * 0.3, top[1])],
                 pb[1] if (px - top[0]) * lit <= 0 else pb[2])


def lily(dr, x, y, s, inks, rng, lit=-1):
    """Avalanche lily: two broad basal leaves, 1-3 nodding white flowers with swept-back tepals, a yellow eye."""
    li, lf = inks.ramp("lily"), inks.ramp("leaf")
    for sd in (-1, 1):
        poly(dr, [(x, y), (x + sd * s * 0.35, y - s * 0.16), (x + sd * s * 0.12, y - s * 0.05)], lf[1 if sd == lit else 0])
    for k in range(int(rng.integers(1, 4))):
        fx = x + rng.normal(0, s * 0.15)
        fy = y - s * rng.uniform(0.45, 0.75)
        band(dr, (fx, y), (fx + s * 0.05, fy), 4.0, lf[0])
        r = max(S_MIN * 0.8, s * 0.13)
        for j in range(3):                                   # swept-back tepals
            a = math.pi * (1.15 + 0.35 * j)
            tip = (fx + math.cos(a) * r * 1.3, fy + math.sin(a) * r)
            poly(dr, [(fx - r * 0.3, fy + r * 0.3), tip, (fx + r * 0.3, fy + r * 0.3)], li[1 if j == 1 else (2 if (tip[0] - fx) * lit > 0 else 0)])
        poly(dr, blob(fx, fy + r * 0.45, r * 0.45, r * 0.4, 6, rng, 0.15), li[0])
        poly(dr, blob(fx, fy + r * 0.25, max(S_MIN * 0.5, r * 0.22), max(S_MIN * 0.5, r * 0.2), 5, rng, 0.1),
             inks.ink("lily_eye"))


def bistort(dr, x, y, s, inks, rng, lit=-1):
    """American bistort: slender stems with white bottlebrush heads (shade underside, lit side)."""
    bi, lf = inks.ramp("bistort"), inks.ramp("leaf")
    poly(dr, blob(x, y - s * 0.05, s * 0.18, s * 0.06, 7, rng, 0.3), lf[0])
    for k in range(int(rng.integers(2, 5))):
        sx = x + rng.normal(0, s * 0.15)
        top = (sx + rng.normal(0, s * 0.04), y - s * rng.uniform(0.6, 1.0))
        band(dr, (sx, y), top, 4.0, lf[1])
        r = max(S_MIN * 0.9, s * 0.07)
        poly(dr, blob(top[0], top[1], r, r * 1.6, 7, rng, 0.15), bi[0])
        poly(dr, blob(top[0] + lit * r * 0.3, top[1] - r * 0.3, r * 0.65, r * 1.1, 6, rng, 0.15), bi[1 if k % 2 else 2])


def heather(dr, x, y, s, inks, rng, lit=-1, ground=None):
    """Pink mountain heather: a low mat of many small needle lobes, dark under, lit on the sun side, pink bells."""
    hr, bl = inks.ramp("heather"), inks.ramp("bell")
    if ground is not None:
        ground_shadow(dr, x, y, s * 1.1, ground, lit, h=s * 0.06)
    n = int(rng.integers(8, 13))
    lobes = []
    for i in range(n):
        u = (i + rng.random()) / n - 0.5
        lx = x + u * s
        ly = y - s * 0.22 * (1 - (2 * u) ** 2) - rng.uniform(0, s * 0.06)
        lobes.append((lx, ly, s * rng.uniform(0.08, 0.13)))
    for lx, ly, r in lobes:
        poly(dr, blob(lx, ly, r * 1.3, r, 7, rng, 0.3, flat=y), hr[0])
    for lx, ly, r in lobes:
        poly(dr, blob(lx + lit * r * 0.25, ly - r * 0.25, r * 0.9, r * 0.6, 6, rng, 0.3), hr[1])
    for lx, ly, r in lobes[:: 2]:
        if (lx - x) * lit > -s * 0.2 and r * 0.5 >= S_MIN * 0.5:
            poly(dr, blob(lx + lit * r * 0.4, ly - r * 0.4, r * 0.5, r * 0.3, 5, rng, 0.3), hr[2])
    for lx, ly, r in lobes[1:: 2]:
        rr = max(S_MIN * 0.6, r * 0.35)
        poly(dr, blob(lx, ly - r * 0.5, rr, rr * 0.8, 5, rng, 0.2), bl[0])
        poly(dr, blob(lx + lit * rr * 0.3, ly - r * 0.6, rr * 0.55, rr * 0.45, 5, rng, 0.2), bl[1])


FLOWERS = dict(lupine=lupine, paintbrush=paintbrush, lily=lily, bistort=bistort, sedge=sedge)


def drift(items, cx, cy, w, kind, s, rng, n, size_of=None, ymin=None):
    """A drift of one species: clumps scattered around (cx, cy), denser and bigger in the core, smaller at the
    ragged edge; appends (y, fn) to items so the caller draws by row."""
    for _ in range(n):
        dx, dy = rng.normal(0, 0.5), rng.normal(0, 0.5)
        x, y = cx + dx * w, cy + dy * w * 0.12
        if ymin is not None and y < ymin(x) + 6:
            continue
        core = math.exp(-(dx * dx + dy * dy) * 1.5)
        ss = (size_of(y) if size_of else s) * (0.6 + 0.6 * core) * rng.uniform(0.85, 1.15)
        sd = int(rng.integers(1 << 30))
        items.append((y, kind, x, y, ss, sd))


# ---------------------------------------------------------------------------------------------- rocks
def boulder(dr, x, y, s, inks, rng, lit=-1, ground=None, tufts=None):
    """A rounded andesite boulder seated in the meadow: a lumpy body (two or three merged lobes), a broad lit
    cap toward the sun, a cool shaded flank and under-band, curved joint lines in short broken pieces, moss and
    lichen accents, tufts and flowers at its foot."""
    rp = inks.ramp("andesite")
    w, h = s, s * rng.uniform(0.48, 0.62)
    if ground is not None:
        ground_shadow(dr, x, y + h * 0.02, w * 1.3, ground, lit, h=h * 0.14)
    lobes = [(x + rng.uniform(-0.15, 0.15) * w, y - h * 0.5, w * 0.5, h * 0.5)]
    for _ in range(int(rng.integers(1, 3))):
        lobes.append((x + rng.uniform(-0.3, 0.3) * w, y - h * rng.uniform(0.3, 0.45), w * rng.uniform(0.25, 0.35),
                      h * rng.uniform(0.3, 0.42)))
    for cx, cy, rx, ry in lobes:
        poly(dr, blob(cx, cy, rx, ry, 14, rng, 0.07, flat=y), rp[1])
    for cx, cy, rx, ry in lobes:                              # shaded flank away from the light + under-band
        poly(dr, blob(cx - lit * rx * 0.32, cy + ry * 0.18, rx * 0.72, ry * 0.8, 12, rng, 0.08, flat=y), rp[0])
    for cx, cy, rx, ry in lobes:                              # lit cap
        poly(dr, blob(cx + lit * rx * 0.2, cy - ry * 0.35, rx * 0.68, ry * 0.5, 12, rng, 0.08), rp[2])
    cx, cy, rx, ry = lobes[0]
    if rx > 20:
        poly(dr, blob(cx + lit * rx * 0.35, cy - ry * 0.55, rx * 0.32, ry * 0.2, 9, rng, 0.1), rp[3])
        # a curved joint line in two broken pieces
        a0 = rng.uniform(0.2, 0.6)
        pts = [(cx + rx * 0.7 * math.cos(math.pi * (a0 + 0.12 * i)) * (-lit), cy + ry * 0.75 * math.sin(math.pi * (a0 + 0.12 * i)) - ry * 0.25)
               for i in range(6)]
        for i in (0, 1, 3):
            band(dr, pts[i], pts[i + 1], max(4.0, rx * 0.04), mix(rp[0], rp[1], 0.3))
    if rx > 18:
        mo = inks.ramp("moss")
        li = [mix(c, rp[1], 0.45) for c in inks.ramp("lichen")]
        for _ in range(int(rng.integers(2, 4))):
            mx_, my_ = cx + rng.uniform(-0.5, 0.5) * rx, cy + rng.uniform(-0.1, 0.5) * ry
            r = max(S_MIN * 0.7, rx * rng.uniform(0.07, 0.12))
            poly(dr, blob(mx_, my_, r * 1.5, r * 0.8, 7, rng, 0.3, flat=y), mo[int(rng.integers(0, 2))])
        poly(dr, blob(cx + rng.uniform(-0.3, 0.3) * rx, cy - ry * 0.3, max(S_MIN * 0.7, rx * 0.07),
                      max(S_MIN * 0.5, rx * 0.05), 6, rng, 0.25), li[0])
    if tufts is not None:
        for k in range(int(rng.integers(3, 6))):
            tx = x + rng.uniform(-0.6, 0.6) * w
            D.tuft(dr, tx, y + rng.uniform(0, h * 0.08), max(S_MIN * 1.3, w * rng.uniform(0.1, 0.18)), tufts, rng, lit)


# ---------------------------------------------------------------------------------------------- life
def hiker(dr, x, y, s, inks, rng, lit=-1, ground=None, jacket=0, face=1, stride=0.0):
    """A walking hiker (4 tones): legs mid-stride (far leg in shade, knee bent), boots, a jacket with a lit side
    and a shaded back, a day pack with a lit flap, an arm swinging a trekking pole, a head with a sun hat."""
    jk = inks.ramp("jacket")[jacket % 3]
    jk_l = mix(jk, (255, 240, 220), 0.3) if not inks.night else mix(jk, D.MOON_EDGE, 0.35)
    jk_d = mix(jk, (20, 20, 50), 0.4)
    pants, skin, blk = inks.ink("pack"), inks.ink("skin"), inks.ink("black")
    pk = mix(inks.ramp("jacket")[(jacket + 1) % 3], (40, 40, 60), 0.35)
    if ground is not None:
        ground_shadow(dr, x, y, s * 0.6, ground, lit, h=max(S_MIN * 0.5, s * 0.04))
    hip = (x, y - s * 0.47)
    st = 0.13 + 0.05 * stride
    for k, c in ((-1, mix(pants, (0, 0, 0), 0.3)), (1, pants)):          # far leg (shade) first
        knee = (x + face * k * s * st * 0.6 + face * s * 0.03, y - s * 0.24)
        foot = (x + face * k * s * st, y - s * 0.02)
        taper(dr, hip, knee, max(4.0, s * 0.1), max(4.0, s * 0.08), c)
        taper(dr, knee, foot, max(4.0, s * 0.08), max(4.0, s * 0.07), c)
        poly(dr, blob(foot[0] + face * s * 0.03, foot[1], max(S_MIN * 0.6, s * 0.06), max(S_MIN * 0.5, s * 0.03),
                      6, rng, 0.1, flat=y), blk)
    sh = (x + face * s * 0.05, y - s * 0.82)
    poly(dr, [(hip[0] - s * 0.11, hip[1] + 3), (sh[0] - s * 0.12, sh[1]), (sh[0] + s * 0.12, sh[1] + 2),
              (hip[0] + s * 0.11, hip[1] + 3)], jk)
    poly(dr, [(hip[0] + lit * s * 0.11, hip[1] + 3), (sh[0] + lit * s * 0.12, sh[1] + 1),
              (sh[0] + lit * s * 0.03, sh[1]), (hip[0] + lit * s * 0.02, hip[1] + 2)], jk_l)
    # pack on the back (away from the walking direction)
    bx = sh[0] - face * s * 0.16
    poly(dr, blob(bx, y - s * 0.66, s * 0.1, s * 0.17, 9, rng, 0.06), pk)
    poly(dr, blob(bx + lit * s * 0.03, y - s * 0.78, s * 0.07, s * 0.05, 6, rng, 0.06), mix(pk, (255, 250, 235), 0.3))
    # swinging arm + pole
    hand = (sh[0] + face * s * 0.16, y - s * 0.5)
    taper(dr, (sh[0] + face * s * 0.04, sh[1] + s * 0.04), hand, max(4.0, s * 0.08), max(4.0, s * 0.06), jk_d)
    band(dr, hand, (hand[0] + face * s * 0.12, y), 4.0, mix(blk, pants, 0.4))
    # head + hat
    hx, hy = sh[0] + face * s * 0.02, sh[1] - s * 0.09
    poly(dr, blob(hx, hy, s * 0.07, s * 0.08, 8, rng, 0.05), skin)
    poly(dr, blob(hx, hy - s * 0.06, s * 0.11, max(S_MIN * 0.5, s * 0.025), 7, rng, 0.05), mix(pants, (220, 200, 160), 0.5))
    poly(dr, blob(hx - face * s * 0.005, hy - s * 0.09, s * 0.06, s * 0.04, 6, rng, 0.05), mix(pants, (220, 200, 160), 0.35))


def photographer(dr, x, y, s, inks, rng, lit=-1, ground=None, jacket=1, face=1):
    """A photographer at a tripod facing the mountain: straight legs, jacket with a lit side, cap, arms to the
    camera, a dark camera body on three splayed legs."""
    jk = inks.ramp("jacket")[jacket % 3]
    jk_l = mix(jk, (255, 240, 220), 0.25) if not inks.night else mix(jk, D.MOON_EDGE, 0.35)
    jk_d = mix(jk, (20, 20, 50), 0.35)
    pants, skin = inks.ink("pack"), inks.ink("skin")
    if ground is not None:
        ground_shadow(dr, x + face * s * 0.15, y, s * 0.9, ground, lit, h=s * 0.05)
    hip = (x, y - s * 0.46)
    # a relaxed stance: feet apart, knees a touch forward (toward the camera), far leg in shade
    for k, c in ((1, mix(pants, (0, 0, 0), 0.3)), (-1, pants)):
        foot = (x + k * s * 0.08, y)
        knee = (x + k * s * 0.035 + face * s * 0.045, y - s * 0.24)
        taper(dr, (hip[0] + k * s * 0.03, hip[1]), knee, max(4.0, s * 0.1), max(4.0, s * 0.085), c)
        taper(dr, knee, foot, max(4.0, s * 0.085), max(4.0, s * 0.07), c)
    for dx in (-0.08, 0.08):                                 # boots
        poly(dr, blob(x + dx * s + face * s * 0.02, y, max(S_MIN * 0.6, s * 0.06), max(S_MIN * 0.5, s * 0.03), 6, rng,
                      0.1, flat=y), inks.ink("black"))
    sh = (x + face * s * 0.03, y - s * 0.82)
    # day pack on the back: shade body + lit flap
    pk = mix(inks.ramp("jacket")[(jacket + 1) % 3], (40, 40, 60), 0.35)
    poly(dr, blob(sh[0] - face * s * 0.15, y - s * 0.66, s * 0.1, s * 0.16, 9, rng, 0.06), pk)
    poly(dr, blob(sh[0] - face * s * 0.15 + lit * s * 0.03, y - s * 0.77, s * 0.07, s * 0.05, 6, rng, 0.06),
         mix(pk, (255, 250, 235), 0.3))
    poly(dr, [(hip[0] - s * 0.12, hip[1] + 2), (sh[0] - s * 0.12, sh[1]), (sh[0] + s * 0.12, sh[1]),
              (hip[0] + s * 0.12, hip[1] + 2)], jk)
    poly(dr, [(hip[0] + lit * s * 0.12, hip[1] + 2), (sh[0] + lit * s * 0.12, sh[1]), (sh[0] + lit * s * 0.02, sh[1]),
              (hip[0] + lit * s * 0.01, hip[1])], jk_l)
    cam = (x + face * s * 0.34, y - s * 0.72)
    taper(dr, (sh[0], sh[1] + s * 0.1), cam, max(4.0, s * 0.07), max(4.0, s * 0.06), jk_d)
    blk = inks.ink("black")
    for dx in (-0.16, 0.0, 0.17):                            # tripod
        band(dr, (cam[0], cam[1] + s * 0.06), (cam[0] + dx * s, y), 4.0, mix(blk, pants, 0.4))
    poly(dr, [(cam[0] - s * 0.07, cam[1] - s * 0.06), (cam[0] + s * 0.09, cam[1] - s * 0.06),
              (cam[0] + s * 0.09, cam[1] + s * 0.06), (cam[0] - s * 0.07, cam[1] + s * 0.06)], blk)
    poly(dr, blob(sh[0] + face * s * 0.03, sh[1] - s * 0.09, s * 0.075, s * 0.085, 8, rng, 0.05), skin)
    poly(dr, blob(sh[0] - face * s * 0.01, sh[1] - s * 0.15, s * 0.085, s * 0.045, 6, rng, 0.05), jk_d)


def deer(dr, x, y, s, inks, rng, lit=-1, ground=None, face=1, grazing=False):
    """Black-tailed deer: a barrel body (shade belly, mid flank, lit back), thin legs in two tones, a neck to a
    narrow head with big ears, pale rump and the black tail."""
    dp = inks.ramp("deer")
    blk = inks.ink("black")
    if ground is not None:
        ground_shadow(dr, x, y, s * 1.2, ground, lit, h=s * 0.06)
    bw, bh = s, s * 0.34
    by = y - s * 0.64
    # slender jointed legs: upper leg (thigh/forearm) + cannon + small dark hoof; far legs in shade
    for lx, c, fwd in ((-0.33, 0, 1), (-0.22, 1, -1), (0.26, 0, -1), (0.36, 1, 1)):
        hip = (x + face * lx * bw, by + bh * 0.15)
        knee = (hip[0] + face * fwd * s * 0.03 - face * (s * 0.04 if lx * face < 0 else 0), y - s * 0.3)
        foot = (knee[0] + face * fwd * s * 0.02, y - s * 0.02)
        taper(dr, hip, knee, max(4.0, s * 0.09), max(4.0, s * 0.045), dp[c])
        taper(dr, knee, foot, max(4.0, s * 0.045), 4.0, dp[c])
        poly(dr, blob(foot[0], foot[1], max(3.0, s * 0.025), max(3.0, s * 0.02), 5, rng, 0.1), blk)
    poly(dr, blob(x, by, bw * 0.47, bh * 0.5, 16, rng, 0.04), dp[1])
    poly(dr, blob(x - lit * bw * 0.04, by + bh * 0.24, bw * 0.4, bh * 0.24, 12, rng, 0.05), dp[0])     # shaded belly
    poly(dr, blob(x + lit * bw * 0.05, by - bh * 0.3, bw * 0.38, bh * 0.16, 12, rng, 0.05), dp[2])     # lit back
    rump = (x - face * bw * 0.44, by - bh * 0.12)
    poly(dr, blob(rump[0], rump[1], s * 0.08, s * 0.12, 7, rng, 0.1), dp[3])
    poly(dr, blob(rump[0] - face * s * 0.05, rump[1] - s * 0.02, s * 0.04, s * 0.09, 6, rng, 0.1), blk)
    # curved neck: three tapered segments bending up and forward
    nk = [(x + face * bw * 0.32, by - bh * 0.15)]
    head = (x + face * bw * 0.6, y - s * 0.12) if grazing else (x + face * bw * 0.56, by - s * 0.46)
    for i, k in enumerate((0.35, 0.7, 1.0)):
        bend = math.sin(math.pi * k) * s * 0.06
        nk.append((nk[0][0] + (head[0] - nk[0][0]) * k - face * bend * 0.4, nk[0][1] + (head[1] - nk[0][1]) * k ** 0.8 - bend))
    for i in range(3):
        w0 = s * (0.17 - 0.03 * i)
        taper(dr, nk[i], nk[i + 1], max(4.0, w0), max(4.0, w0 - s * 0.03), dp[1])
    taper(dr, (nk[0][0] + lit * s * 0.02, nk[0][1] - s * 0.04), (nk[2][0] + lit * s * 0.02, nk[2][1] - s * 0.02),
          max(4.0, s * 0.06), 4.0, dp[2])                                                              # lit nape
    poly(dr, [(head[0] - face * s * 0.05, head[1] - s * 0.06), (head[0] + face * s * 0.16, head[1] + s * 0.03),
              (head[0] + face * s * 0.14, head[1] + s * 0.07), (head[0] - face * s * 0.05, head[1] + s * 0.06)], dp[1])
    poly(dr, blob(head[0] + face * s * 0.15, head[1] + s * 0.05, max(S_MIN * 0.5, s * 0.03), max(S_MIN * 0.5, s * 0.025), 5, rng, 0.1), blk)
    for k in (-1, 1):
        ex = head[0] - face * s * 0.04 + k * s * 0.05
        poly(dr, [(ex - s * 0.03, head[1] - s * 0.04), (ex + k * s * 0.07 - face * s * 0.03, head[1] - s * 0.16),
                  (ex + s * 0.03, head[1] - s * 0.04)], dp[2 if k == lit else 0])


def jay(dr, x, y, s, inks, rng, lit=-1, face=-1):
    """Steller's jay perched: charcoal head with a tall crest, blue body and long tail, a lit sliver on the back."""
    jy = inks.ramp("jay")
    poly(dr, [(x - face * s * 0.1, y - s * 0.35), (x - face * s * 0.75, y + s * 0.05), (x - face * s * 0.6, y + s * 0.12),
              (x - face * s * 0.05, y - s * 0.18)], jy[1])                         # tail
    poly(dr, blob(x, y - s * 0.38, s * 0.28, s * 0.2, 9, rng, 0.06), jy[1])
    poly(dr, blob(x + lit * s * 0.05, y - s * 0.46, s * 0.18, s * 0.08, 7, rng, 0.08), jy[2])
    hx, hy = x + face * s * 0.24, y - s * 0.55
    poly(dr, blob(hx, hy, s * 0.13, s * 0.12, 8, rng, 0.05), jy[0])
    poly(dr, [(hx - face * s * 0.08, hy - s * 0.06), (hx - face * s * 0.16, hy - s * 0.36), (hx + face * s * 0.04, hy - s * 0.08)], jy[0])
    poly(dr, [(hx + face * s * 0.1, hy - s * 0.02), (hx + face * s * 0.24, hy + s * 0.02), (hx + face * s * 0.1, hy + s * 0.05)], jy[0])
    band(dr, (x, y - s * 0.2), (x + face * s * 0.04, y), 4.0, jy[0])


def lenticular(dr, cx, cy, w, h, inks3, rng):
    """A stacked lenticular cap cloud: 3 smooth lenses, each lens a shade underside, a body and a lit top rim."""
    sh, body, lit = inks3
    for i, (k, dy) in enumerate(((1.0, 0.0), (0.82, -0.55), (0.55, -1.0))):
        ww, hh = w * k * 0.5, h * 0.42
        yc = cy + dy * h
        xc = cx + rng.normal(0, w * 0.03)
        top = [(xc + ww * math.cos(a), yc - hh * math.sin(a) ** 0.8) for a in np.linspace(0, math.pi, 24)]
        bot = [(xc + ww * math.cos(a), yc + hh * 0.35 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 24)]
        poly(dr, top + [(p[0], p[1]) for p in bot[::-1]][::-1], body)
        poly(dr, [(xc + ww * 0.95 * math.cos(a), yc + hh * 0.05) for a in np.linspace(math.pi, 0, 2)] +
             [(xc + ww * 0.9 * math.cos(a), yc + hh * 0.32 * math.sin(a)) for a in np.linspace(0, math.pi, 20)], sh)
        poly(dr, [(xc + ww * 0.92 * math.cos(a), yc - hh * 0.92 * math.sin(a) ** 0.8) for a in np.linspace(math.pi * 0.25, math.pi * 0.95, 16)] +
             [(xc - ww * 0.6, yc - hh * 0.45), (xc + ww * 0.2, yc - hh * 0.62)], lit)
