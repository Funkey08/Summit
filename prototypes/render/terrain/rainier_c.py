"""Mount Rainier from Reflection Lakes, details drawn in builder C's grammar (Track T, T-3, 2026-12-28 pm, t-details-r).

The land, framing, lake mirror, sky and night come from rainier.py (DEM cast, fov 56, rib-rule cleavers, forest
squeeze, lake fit); every plant, rock and living thing is drawn with tlib/detail_c.py + tlib/detail_c_us.py and
placed by the DEM: the conifer wall across the lake becomes stands of subalpine fir and mountain hemlock sized by
camera distance (gaps from a stand noise, a few snags), the far shore keeps a thin sedge strip, the glaciers get
broken crevasse bands on the snow between 2,500 and 3,900 m, and the viewer's shore is a Paradise-style meadow with
lupine / paintbrush / avalanche lily / bistort drifts, heather mats, andesite boulders, framing firs, hikers, a
photographer at a tripod, a black-tailed deer and a Steller's jay.

Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \\
     --with pyproj python rainier_c.py app
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
import rainier as R  # noqa: E402  (land, framing and palettes only)
from tlib import detail_c as D  # noqa: E402
from tlib import detail_c_us as U  # noqa: E402
from tlib import motion, sky, water  # noqa: E402

PEAK = "rainier"
LAND = R.LAND
DAY = dict(R.DAY)
NIGHT = T.moonlit_indigo(dict(R.NIGHT), moon_light=False, sun_az=215, sun_alt=30)
NIGHT = dict(NIGHT, moon_path_style="shimmer", moon_xy=(0.86, 0.14))
LIT = -1                    # sun az 215 behind-left of a view toward 345: items lit from the left


def decode(lab):
    terr = (lab > 0) & (lab < T.WATER_L)
    v = lab.astype(np.int32) - 1
    mat = np.where(terr, (v // T.NH) // 3, -1)
    tone = np.where(terr, (v // T.NH) % 3, -1)
    return terr, mat, tone


def ppm(sc, d):
    return sc.ppx * 57.2958 / np.maximum(d, 1.0)


def bank_top(W, H):
    """The viewer's meadow shore: a low lip in the middle (the mirror shows), rising at the left under the framing
    fir and at the right under the hemlocks."""
    x = np.arange(W) / W
    base = 0.89 - 0.10 * np.exp(-((x - 0.0) / 0.16) ** 2) - 0.09 * np.exp(-((x - 1.0) / 0.13) ** 2)
    wob = 0.004 * np.sin(x * 37.0 + 1.0) + 0.003 * np.sin(x * 91.0 + 2.0)
    return (base + wob) * H


def crevasses(dr, arr, terr, mat, hgt, slope, rng, night):
    """Glacier texture: broken crevasse bands on the snow between 2,500 and 3,900 m, each a short bowed shade
    dash in 2-3 pieces under a paler lip, a low step from the snow's own tone (calm, never a dark slash)."""
    H, W = mat.shape
    snow = terr & (mat == T.SNOW)
    nz = U.value_noise(W, H, cell=90, seed=31)
    cell = 64
    n = 0
    for gy in range(cell, H - cell, cell):
        for gx in range(cell, W - cell, cell):
            y = gy + int(rng.integers(-cell // 3, cell // 3 + 1))
            x = gx + int(rng.integers(-cell // 3, cell // 3 + 1))
            hh = hgt[y, x]
            pick = rng.random()
            if not (2300 < hh < 4100 and 8 < slope[y, x] < 40):
                continue
            if not snow[y - 8:y + 8, x - 30:x + 30].all():
                continue
            # scattered, not in rows: a noise-gated sparse set (no contour-phase bands)
            if nz[y, x] < 0.5 or pick > 0.45:
                continue
            c = tuple(int(v) for v in arr[y, x])
            shade = D.mix(c, (40, 44, 120) if night else (110, 130, 184), 0.24)
            lip = D.mix(c, (255, 255, 255), 0.3)
            L = rng.uniform(26, 52)
            # follow the DEM contour through the seed (crevasses open across the flow = along the contour)
            h0 = hh
            pts = []
            yc = y
            for xx in np.arange(x - L / 2, x + L / 2 + 1, 4.0):
                xi = int(xx)
                if not (0 <= xi < W):
                    break
                lo_, hi_ = max(0, yc - 10), min(H, yc + 11)
                col = np.abs(hgt[lo_:hi_, xi] - h0)
                yc = lo_ + int(np.argmin(col))
                if not snow[yc, xi] or col.min() > 25:
                    break
                pts.append((float(xx), float(yc)))
            if len(pts) < 6:
                continue
            # 1-2 short broken pieces along the traced arc: a pale lip above a cool shade lens
            k0 = 0
            while k0 < len(pts) - 3:
                k1 = min(len(pts), k0 + int(rng.integers(3, 6)))
                seg = pts[k0:k1]
                if len(seg) >= 3:
                    D.poly(dr, [(p[0], p[1] - 4) for p in seg] + [(p[0], p[1] - 1) for p in seg[::-1]], lip)
                    mid = len(seg) // 2
                    D.poly(dr, [(p[0], p[1] - 1) for p in seg] +
                           [(p[0], p[1] + 2 + 3 * math.sin(math.pi * (i + 0.5) / len(seg)))
                            for i, p in reversed(list(enumerate(seg)))], shade)
                k0 = k1 + int(rng.integers(1, 3))
            n += 1
    return n


def hero_planes(img, sc, terr, mat, hgt, slope, top_w, night):
    """Fine calm drawing on the mountain from the DEM: the light (sun az 215) on each face from slope + aspect,
    smoothed and voted into lit / mid / lee, small islands folded away; snow gets one cool shade step on the lee
    faces and a brighter lit step on the cleaver flanks; rock gets a lit plane and a shade plane (Gibraltar Rock,
    Success Cleaver read as stepped buttresses, not flat patches). No dark slashes: steps stay within the tone."""
    from scipy import ndimage as ndi
    H, W = mat.shape
    rows = np.arange(H)[:, None]
    hero = terr & ((mat == T.SNOW) | (mat == T.ROCK)) & (hgt > 1700) & (rows < top_w[None, :] - 40)
    asp = np.radians(np.nan_to_num(sc.aspect, nan=0.0))
    sl = np.radians(np.clip(slope, 0, 70))
    il = np.sin(sl) * np.cos(asp - math.radians(215))
    il = ndi.uniform_filter(np.where(hero, il, 0.0), 5) / np.maximum(ndi.uniform_filter(hero.astype(float), 5), 1e-3)
    lit = hero & (il > 0.22)
    lee = hero & (il < -0.06)
    deep = hero & (il < -0.3)

    def clean(m, mn):
        lab, n = ndi.label(m)
        if n == 0:
            return m
        sz = ndi.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sz >= mn
        return ndi.binary_opening(keep[lab], iterations=2)

    lit, lee, deep = clean(lit, 110), clean(lee, 110), clean(deep, 110)
    if night:
        deep = np.zeros_like(deep)                       # night keeps fewer inks (check: 14-40)
    a = np.asarray(img).astype(np.float32)
    snow, rock = mat == T.SNOW, mat == T.ROCK
    # calm the base rock first: thin ruled rib lines (<= 3 rows) vote away into their plane (vertical median),
    # so the cleavers read as a few lit / shade planes, not hatching
    hr = hero & rock
    if hr.any():
        med = np.stack([ndi.median_filter(a[..., k], size=(9, 3)) for k in range(3)], -1)
        a[hr] = med[hr]
    cool = np.array((40, 44, 120) if night else (128, 150, 206), np.float32)
    warm = np.array((150, 156, 220) if night else (255, 252, 244), np.float32)
    dark = np.array((24, 20, 54) if night else (64, 50, 66), np.float32)
    for m, c, k in ((lee & snow, cool, 0.18), (deep & snow, cool, 0.14), (lit & snow, warm, 0.3),
                    (lee & rock, dark, 0.28), (deep & rock, dark, 0.18), (lit & rock, warm, 0.22)):
        a[m] = a[m] * (1 - k) + c * k
    # glacier troughs / cleaver crests from the DEM curvature: troughs one cool step, crests one warm step
    hs = ndi.gaussian_filter(np.where(hero, hgt, 0.0), 3)
    cv = ndi.laplace(hs)
    hs_in = hero & snow
    if hs_in.any():
        hi, lo = np.percentile(cv[hs_in], 82), np.percentile(cv[hs_in], 18)
        trough = clean(hs_in & (cv > hi), 110)
        crest = clean(hs_in & (cv < lo), 110)
        a[trough] = a[trough] * 0.88 + cool * 0.12
        if not night:
            a[crest] = a[crest] * 0.8 + warm * 0.2
    # rock strata: broken ledges along the DEM contours (lit lip over a dark undercut), cut into pieces by a
    # noise so they read as ledges, not ruled lines; >= 3 canvas rows each
    # sparse broken ledges: a few per cleaver (180 m apart), short pieces only
    rk = hero & rock & (slope > 24)
    ph = (hgt / 180.0) % 1.0
    brk = U.value_noise(W, H, cell=26, seed=4) > 0.56
    def keep_big(m, mn):
        lab_, n_ = ndi.label(m)
        if n_ == 0:
            return m
        sz_ = ndi.sum(np.ones_like(lab_), lab_, index=np.arange(1, n_ + 1))
        return np.concatenate([[False], sz_ >= mn])[lab_]
    lip = keep_big(rk & (ph < 0.045) & brk, 40)
    und = keep_big(rk & (ph >= 0.045) & (ph < 0.095) & brk, 40)
    a[lip] = a[lip] * 0.72 + warm * 0.28
    a[und] = a[und] * 0.7 + dark * 0.3
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def lake_detail(img, wall, top_w, has_w, wat_open, H, W, night, rng):
    """The upper water: the mirror of the drawn forest stands under the far shore (darkened, squeezed), a broken
    sky-lit waterline right under the shore, and a few tapered wind lanes."""
    a = np.asarray(img).astype(np.float32)
    for x in range(W):
        if not has_w[x]:
            continue
        s = int(top_w[x])
        wl = np.nonzero(wall[:, x])[0]
        if not len(wl):
            continue
        # ragged lower end of the mirror (slow wobble, never a ruled edge)
        depth = int(min((s - wl.min()) * 0.7, 150) * (0.8 + 0.2 * math.sin(x * 0.011) + 0.08 * math.sin(x * 0.047)))
        for dy in range(2, depth):
            y = s + dy
            if y >= H or not wat_open[y, x]:
                break
            src = s - int(dy / 0.7) - 2
            if src < 0:
                break
            # two-tone mirror (no new inks): dark stands / their lit flanks and the sky-lit gaps
            lum = float(a[src, x].mean())
            a[y, x] = a[y, x] * (0.62 if lum < 60 else 0.8)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(out)
    sky = (150, 186, 200) if not night else (70, 74, 140)
    x = rng.uniform(0, 60)
    while x < W:
        L = rng.uniform(40, 220)
        if has_w[int(min(W - 1, x))]:
            y = float(top_w[int(min(W - 1, x))]) + 3
            D.poly(dr, [(x, y), (x + L, y), (x + L - 8, y + 6), (x + 6, y + 6)], sky)
        x += L + rng.uniform(30, 160)
    lane = (60, 110, 116) if not night else (40, 44, 96)
    for _ in range(5):
        x0 = rng.uniform(0.05, 0.75) * W
        L = rng.uniform(0.12, 0.3) * W
        xc = int(min(W - 1, x0 + L / 2))
        if not has_w[xc]:
            continue
        y = float(top_w[xc]) + rng.uniform(60, 200)
        if y >= H or not wat_open[int(y), xc]:
            continue
        D.poly(dr, [(x0, y + 3), (x0 + L * 0.2, y), (x0 + L * 0.8, y), (x0 + L, y + 3), (x0 + L * 0.8, y + 7),
                    (x0 + L * 0.2, y + 7)], lane)
    return out


def dim_mirror(img, wat_open):
    """Night: the snow's mirror in the lake is a dim ghost, well under the moonlit peak. Each bright water colour
    goes ~45 % toward the dark water and snaps to the nearest ink already in the picture (no new inks)."""
    a = np.asarray(img).copy()
    code = (a[..., 0].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 2]
    u, cnt = np.unique(code, return_counts=True)
    pal = u[cnt > 400]
    prgb = np.stack([(pal >> 16) & 255, (pal >> 8) & 255, pal & 255], -1).astype(np.float32)
    wv = a[wat_open].astype(np.float32)
    lum = wv.sum(-1)
    if not len(wv):
        return img
    dark = np.percentile(wv, 25, axis=0)
    bright = lum > dark.sum() + 90
    wc = code[wat_open]
    out = wv.copy()
    uc, inv = np.unique(wc, return_inverse=True)
    urgb = np.stack([(uc >> 16) & 255, (uc >> 8) & 255, uc & 255], -1).astype(np.float32)
    tgt = urgb * 0.55 + dark[None] * 0.45
    j = np.argmin(((prgb[None] - tgt[:, None]) ** 2).sum(-1), axis=1)
    out[bright] = prgb[j[inv.reshape(-1)[bright]]]
    a[wat_open] = out.astype(np.uint8)
    return Image.fromarray(a)


def extras(style):
    night = style is NIGHT
    hour = "h21.00" if night else "h12.00"

    def fn(img, sc, lab, ss):
        t0 = time.time()
        H, W = lab.shape
        rng = np.random.default_rng(1228)
        inks = D.Inks(night=night, haze=tuple(style["haze"]))
        terr, mat, tone = decode(lab)
        arr = np.asarray(img).copy()
        dist = np.nan_to_num(sc.dist, nan=1e9)
        slope = np.nan_to_num(sc.slope, nan=0)
        hgt = np.nan_to_num(sc.h, nan=0)
        mo = motion.Motion(PEAK, hour)
        wat = lab == T.WATER_L
        ytop = bank_top(W, H)
        has_w = wat.any(axis=0)
        top_w = np.where(has_w, np.argmax(wat, axis=0), H)
        rows = np.arange(H)[:, None]
        dr = ImageDraw.Draw(img)

        # ---- the mountain: calm DEM planes (cleavers lit / lee faces in one shade step), then crevasses -------
        img = hero_planes(img, sc, terr, mat, hgt, slope, top_w, night)
        arr = np.asarray(img).copy()
        dr = ImageDraw.Draw(img)
        nc = crevasses(dr, arr, terr, mat, hgt, slope, np.random.default_rng(5), night)

        # ---- far shore: a thin sedge/meadow strip at the water's edge -----------------------------------------
        fo = terr & (mat == T.FOREST) & (rows < top_w[None, :])
        strip_c = inks.ramp("sedge")
        if night:
            strip_c = [D.mix(c, (16, 18, 44), 0.2) for c in strip_c]
        xs = np.arange(0, W, 6)
        sy = [(x, float(top_w[min(W - 1, x)])) for x in xs if has_w[min(W - 1, x)]]
        if sy:
            D.poly(dr, [(x, y - 7 - 3 * math.sin(x * 0.013)) for x, y in sy] + [(x, y + 1) for x, y in sy[::-1]],
                   inks.at(strip_c[0], 0.3))
            D.poly(dr, [(x, y - 6 - 3 * math.sin(x * 0.013)) for x, y in sy] + [(x, y - 3) for x, y in sy[::-1]],
                   inks.at(strip_c[1], 0.3))

        # ---- the conifer wall: stands of fir and hemlock by camera distance ----------------------------------
        def height_of(y, x):
            d = float(dist[min(H - 1, y), min(W - 1, x)])
            return float(np.clip(17.0 * ppm(sc, d) * 0.75, 30, 124))

        def t_of(y, x):
            d = float(dist[min(H - 1, y), min(W - 1, x)])
            return 0.12      # one haze step for the whole wall: overlapping crowns share inks (no sliver specks)

        wall = fo & (rows < top_w[None, :] - 6)
        # the wall's ground under the crowns: a deep shade of the fir ramp, so gaps read as gullies, not lawns
        base = np.asarray(img).astype(np.float32)
        fir_r = D.hazed(inks, inks.ramp("fir"), 0.12)
        fr0 = np.array(D.mix(fir_r[0], (6, 16, 22) if not night else (8, 8, 26), 0.3), np.float32)
        fr1 = np.array(fir_r[0], np.float32)
        vn = U.value_noise(W, H, cell=110, seed=3)
        two = np.where((vn > 0.5)[..., None], fr1[None, None, :], fr0[None, None, :])
        base[wall] = two[wall]
        img = Image.fromarray(base.astype(np.uint8))
        dr = ImageDraw.Draw(img)
        nt = U.stand_wall(dr, wall, height_of, inks, np.random.default_rng(11), LIT, night, nrows=3)
        print(f"    rainier_c: {nc} crevasse bands, {nt} stands, {time.time() - t0:.1f}s")

        # ---- the lake: mirror of the stands, broken waterline, wind lanes, shimmer ---------------------------
        under_bank = rows >= ytop[None, :] - 4
        wat_open = wat & ~under_bank
        img = lake_detail(img, wall, top_w, has_w, wat_open, H, W, night, np.random.default_rng(21))
        if night:
            img = dim_mirror(img, wat_open)
        dr = ImageDraw.Draw(img)
        lay = mo.layer(img)
        water.glints(lay, wat_open, W * sc.summit_x, (232, 240, 238) if not night else (190, 196, 240), n=18,
                     spread=0.14, seed=9, depth=(0.15, 1.0))
        img = mo.mark("water-shimmer", lay, img, dict(kind="shimmer", period_s=6, amplitude=3), depth="water")

        # ---- the viewer's meadow shore ------------------------------------------------------------------------
        img = near_bank(img, sc, ytop, inks, night, style)

        # ---- sky life: lenticular + wisps, ravens by day, stars by night ---------------------------------------
        lay = mo.layer(img)
        ld = ImageDraw.Draw(lay)
        cinks = [(196, 206, 226, 255), (234, 238, 246, 255), (252, 252, 250, 255)] if not night else \
            [(54, 56, 118, 255), (84, 86, 152, 255), (132, 134, 198, 255)]
        U.lenticular(ld, W * (0.66 if night else 0.79), H * 0.17, W * 0.15, H * 0.05, cinks, np.random.default_rng(3))
        img = mo.mark("lenticular", lay, img, dict(kind="puff", period_s=40), depth="sky")
        lay = mo.layer(img)
        sky.wisps(lay, int(W * 0.55), int(W * 0.95), int(H * 0.08), [c[:3] for c in cinks], n=2, seed=5)
        img = mo.mark("clouds", lay, img, dict(kind="drift", period_s=90, dx=0.03), depth="sky")
        if not night:
            lay = mo.layer(img)
            bd = ImageDraw.Draw(lay)
            D.birds(bd, [(W * 0.62, H * 0.2, 1.0), (W * 0.655, H * 0.215, 0.8), (W * 0.27, H * 0.36, 0.7)], 22,
                    (30, 28, 36, 255))
            img = mo.mark("ravens", lay, img, dict(kind="cross", period_s=30, path=[[0.6, 0.2], [0.95, 0.12]]),
                          depth="sky")
        else:
            lay = mo.layer(img)
            sky.stars(lay, lab >= T.SKY0, 40, (252, 248, 228), seed=17, top=0.6)
            img = mo.mark("stars", lay, img, dict(kind="twinkle", period_s=5, rate=0.2), depth="sky")
        mo.save(T.OUT, scale_to=(1280, 820))
        print(f"    rainier_c total extras {time.time() - t0:.1f}s")
        return img
    return fn


def near_bank(img, sc, ytop, inks, night, style):
    """The meadow at the viewer's feet: turf over a dark wet lip in broken segments, sunny swells, drifts of
    lupine, paintbrush, avalanche lily and bistort, heather mats, andesite boulders, a shore trail with hikers,
    a photographer, a deer, a jay, framing firs."""
    W, H = img.size
    rng = np.random.default_rng(77)
    dr = ImageDraw.Draw(img)
    turf = inks.ramp("meadow")
    if night:
        turf = [D.mix(c, (10, 12, 34), 0.3) for c in turf[:3]] + [turf[3]]
    lip = [(x, float(ytop[x])) for x in range(0, W, 8)] + [(W - 1, float(ytop[-1]))]
    wet = D.mix(turf[0], (10, 14, 30), 0.45)
    D.poly(dr, [(x, y + 3) for x, y in lip] + [(W, H), (0, H)], turf[1])
    x = 0
    while x < W:
        L = rng.uniform(40, 160)
        x1 = min(W - 1, x + L)
        seg = [(xx, float(ytop[int(xx)])) for xx in np.linspace(x, x1, 8)]
        th = rng.uniform(5, 11)
        D.poly(dr, [(a, b + 1) for a, b in seg] + [(a, b + th * (0.4 + 0.6 * math.sin(math.pi * i / 7)))
                                                   for i, (a, b) in reversed(list(enumerate(seg)))], wet)
        x = x1 + rng.uniform(25, 90)
    D.poly(dr, [(x, y + 40 + 0.45 * (H - y)) for x, y in lip] + [(W, H), (0, H)], turf[0])
    for _ in range(10):
        x = rng.uniform(0, W)
        y = float(ytop[int(x)]) + rng.uniform(14, 0.4 * (H - float(ytop[int(x)])))
        w = rng.uniform(70, 200)
        D.poly(dr, D.blob(x, y, w, w * 0.07, 14, rng, 0.25), D.mix(turf[1], turf[2], 0.5))

    def ground(x):
        return turf[1]

    def size_of(y):
        x = W / 2
        f = float(np.clip((y - ytop[int(W / 2)]) / (H - ytop[int(W / 2)]), 0, 1))
        return 46 + 80 * f

    def ymin(x):
        return float(ytop[int(np.clip(x, 0, W - 1))])

    items = []
    # ---- drifts: lupine dominant, paintbrush and lily/bistort accents, heather mats near the boulders
    spec = [("lupine", 0.08, 0.95, 110, 16), ("lupine", 0.33, 0.93, 160, 22), ("paintbrush", 0.24, 0.955, 90, 9),
            ("lupine", 0.6, 0.94, 140, 18), ("lily", 0.47, 0.96, 70, 8), ("bistort", 0.53, 0.945, 80, 8),
            ("paintbrush", 0.72, 0.96, 90, 9), ("lupine", 0.86, 0.93, 120, 16), ("bistort", 0.15, 0.965, 70, 7),
            ("lily", 0.92, 0.955, 60, 6), ("paintbrush", 0.42, 0.975, 80, 7), ("sedge", 0.2, 0.94, 300, 14),
            ("sedge", 0.68, 0.95, 300, 14)]
    for kind, fx, fy, w, n in spec:
        U.drift(items, fx * W, (fy - 0.035) * H, w * 2, kind, 30, np.random.default_rng(int(fx * 1000) + n), n, size_of, ymin)
    # second, smaller drifts near the shore (graded: small at the waterline) and bigger ones toward the foot
    for i, (kind, fx) in enumerate((("lupine", 0.18), ("bistort", 0.29), ("paintbrush", 0.36), ("lupine", 0.5),
                                    ("lily", 0.58), ("lupine", 0.66), ("paintbrush", 0.78), ("bistort", 0.88),
                                    ("lupine", 0.45), ("paintbrush", 0.12))):
        fy = 0.905 if i < 8 else 0.935
        U.drift(items, fx * W, fy * H, 150 * 2, kind, 30, np.random.default_rng(500 + i), 7 if not night else 4, size_of, ymin)
    # the foot (bottom 8 %) stays calm: thin the drifts there
    items[:] = [it for it in items if it[0] < H * 0.915 or rng.random() < 0.3]
    for fx in (0.12, 0.38, 0.56, 0.8):
        x = fx * W
        y = max(float(ytop[int(x)]) + 30, H * rng.uniform(0.905, 0.93))
        items.append((y, "heather", x, y, rng.uniform(90, 140), int(rng.integers(1 << 30))))
    # ---- boulders seated in the meadow
    for fx, s in ((0.36, 120), (0.405, 64), (0.7, 150), (0.95, 90)):
        x = fx * W
        y = float(ytop[int(x)]) + 26 + s * 0.15
        items.append((y, "boulder", x, y, s, int(rng.integers(1 << 30))))

    def pm(y):
        ang = max(0.05, (y - sc.hy) / sc.ppy)
        return sc.ppx * 57.2958 / (1.7 / math.tan(math.radians(ang)))

    # ---- shore trail with hikers and a photographer
    pts = []
    for i in range(14):
        u = i / 13
        x = W * (0.14 + 0.7 * u)
        y = float(ytop[int(x)]) + 16 + 8 * math.sin(u * 5)
        pts.append((x, y, 26 + 10 * u))
    D.path(dr, pts, inks, rng)
    if not night:
        for k, u in enumerate((0.62, 0.66)):
            i = int(u * 13)
            x, y, _ = pts[i]
            items.append((y + 1, "walker", x + k * 44, y + 2, 84.0 - 6 * k, k))
    x, y, _ = pts[3]                                     # clear of the big boulder (it hid the photographer)
    items.append((y + 2, "photo", x, y + 2, 74.0, 1))
    # ---- life: a deer at the right rise (black-tailed deer ~1 m at the shoulder vs hikers ~1.75 m: drawn a
    # little big, shoulder ~0.7 of a hiker), a jay on the big boulder (day)
    x = 0.82 * W
    items.append((float(ytop[int(x)]) + 40, "deer", x, float(ytop[int(x)]) + 40, 74.0, 0))
    # keep the trail clear in front of the people and the deer (flowers there hid them)
    ppl = [(it[2], it[3]) for it in items if it[1] in ("walker", "photo", "deer")]
    items[:] = [it for it in items if not (it[1] in U.FLOWERS and
                                           any(abs(it[2] - px) < 56 and it[3] > py - 12 for px, py in ppl))]
    # ---- framing conifers
    x = 0.035 * W
    items.append((H + 5, "fir", x, H - 10, 0.62 * H, 0))
    x = 0.965 * W
    items.append((H + 4, "hemlock", x, H - 6, 0.5 * H, 0))
    x = 0.915 * W
    items.append((H + 3, "fir", x, float(ytop[int(x)]) + 70, 0.3 * H, 0))
    x = 0.1 * W
    items.append((float(ytop[int(x)]) + 50, "fir", x, float(ytop[int(x)]) + 50, 0.2 * H, 0))
    items.sort(key=lambda r: r[0])
    tufts = inks.ramp("sedge")
    for r in items:
        k = r[1]
        rr = np.random.default_rng(int(r[5]) if k in U.FLOWERS or k in ("heather", "boulder") else int(r[2] * 3 + r[3]))
        g = ground(r[2])
        if k in U.FLOWERS:
            U.FLOWERS[k](dr, r[2], r[3], r[4], inks, rr, LIT)
        elif k == "heather":
            U.heather(dr, r[2], r[3], r[4], inks, rr, LIT, g)
        elif k == "boulder":
            U.boulder(dr, r[2], r[3], r[4], inks, rr, LIT, g, tufts=tufts)
            if r[4] >= 150 and not night:
                U.jay(dr, r[2] + 10, r[3] - r[4] * 0.55, 34, inks, rr, LIT, face=-1)
        elif k == "walker":
            U.hiker(dr, r[2], r[3], r[4], inks, rr, LIT, g, jacket=r[5] * 2, face=1, stride=float(r[5]))
        elif k == "photo":
            U.photographer(dr, r[2], r[3], r[4], inks, rr, LIT, g, jacket=1, face=1)
        elif k == "deer":
            U.deer(dr, r[2], r[3], r[4], inks, rr, LIT, g, face=-1, grazing=False)
        elif k in ("fir", "hemlock"):
            U.fir(dr, r[2], r[3], r[4], inks, rr, LIT, g, 0.0, k)
    return img


def scene():
    # reframed: summit at 0.56 (check.py 0.55-0.70); the trail is re-exported from this scene (trail_export wrapper)
    return T.Scene("rainier", fov=56.0, exag=1.0, summit_x=0.56, summit_y=0.27, dmax_km=30, d0=150.0)


def fringe_snap(path, passes=4, keep_lum=330, extra=2):
    """Anti-alias fringe clean-up on the app image (not a print pass: no ink mapping, no island folding): a pixel
    whose colour matches at most one of its 8 neighbours is a 1-px blend between two drawn shapes; it takes its
    neighbours' most common colour. Items, strokes >= 2 px and every designed mark keep their shapes."""
    im = np.asarray(Image.open(path).convert("RGB")).astype(np.int32)
    code = (im[..., 0] << 16) | (im[..., 1] << 8) | im[..., 2]
    H, W = code.shape
    for it in range(passes + extra):
        p = np.pad(code, 1, mode="edge")
        nb = np.stack([p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                       if dy or dx])
        same = (nb == code[None]).sum(0)
        cnt = np.stack([(nb == nb[i][None]).sum(0) for i in range(8)])
        mode = np.take_along_axis(nb, cnt.argmax(0)[None], 0)[0]
        fix = (same <= 1) & (cnt.max(0) >= 3)
        fix[: int(H * 0.25)] = False                     # sky clouds/birds keep their anti-aliased edges
        if it >= passes:                                 # extra passes only on the far wall + far water rows
            fix[int(H * 0.66):] = False                  # (the meadow's drifts and tufts keep their shapes)
        lum = ((code >> 16) & 255) + ((code >> 8) & 255) + (code & 255)
        fix[: int(H * 0.58)] &= lum[: int(H * 0.58)] < keep_lum   # the snowy mountain keeps its fine drawing
        code = np.where(fix, mode, code)
    out = np.stack([(code >> 16) & 255, (code >> 8) & 255, code & 255], -1).astype(np.uint8)
    Image.fromarray(out).save(path)


def main():
    t0 = time.time()
    sc = scene()
    sc.cast(2560, 1640)
    os.makedirs(T.OUT, exist_ok=True)
    which = sys.argv[1:] or ["app"]
    if "noon" in which or "app" in which:
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/rainier-h12.00-app.png", extras(DAY))
        if not os.environ.get("TRAIL_CAPTURE"):
            fringe_snap(f"{T.OUT}/rainier-h12.00-app.png")
    if "night" in which or "app" in which:
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/rainier-h21.00-app.png", extras(NIGHT))
        if not os.environ.get("TRAIL_CAPTURE"):
            fringe_snap(f"{T.OUT}/rainier-h21.00-app.png", keep_lum=999)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
