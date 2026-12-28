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
    cell = 30
    n = 0
    for gy in range(cell, H - cell, cell):
        for gx in range(cell, W - cell, cell):
            y = gy + int(rng.integers(-cell // 3, cell // 3 + 1))
            x = gx + int(rng.integers(-cell // 3, cell // 3 + 1))
            hh = hgt[y, x]
            if not (2500 < hh < 3900 and 10 < slope[y, x] < 38):
                continue
            if not snow[y - 10:y + 10, x - 40:x + 40].all():
                continue
            band_ph = (hh / 260.0) % 1.0
            if band_ph > 0.3 or nz[y, x] < 0.42:
                continue
            c = tuple(int(v) for v in arr[y, x])
            shade = D.mix(c, (40, 44, 120) if night else (118, 138, 188), 0.17)
            lip = D.mix(c, (255, 255, 255), 0.3)
            L = rng.uniform(44, 76)
            bow = rng.uniform(3, 6)
            tilt = rng.uniform(-0.08, 0.08)
            pieces = 2
            seg = L / pieces
            for k in range(pieces):
                x0 = x - L / 2 + k * seg + rng.uniform(0, 3)
                x1 = x0 + seg * rng.uniform(0.55, 0.8)
                def yy(xx):
                    u = (xx - x) / (L / 2)
                    return y + tilt * (xx - x) + bow * (1 - u * u)
                D.band(dr, (x0, yy(x0) - 3), (x1, yy(x1) - 3), 4.0, lip)
                D.band(dr, (x0, yy(x0) + 1), (x1, yy(x1) + 1), 5.0, shade)
            n += 1
    return n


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

        # ---- the mountain: crevasse bands on the glaciers -----------------------------------------------------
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
            return float(np.clip(17.0 * ppm(sc, d) * 0.75, 22, 124))

        def t_of(y, x):
            d = float(dist[min(H - 1, y), min(W - 1, x)])
            return round(float(np.clip((d - 400) / 7000, 0, 0.45)) / 0.15) * 0.15   # 4 haze steps: no ink drift

        wall = fo & (rows < top_w[None, :] - 6)
        # the wall's ground under the crowns: a deep shade of the fir ramp, so gaps read as gullies, not lawns
        base = np.asarray(img).astype(np.float32)
        fr0 = np.array(D.mix(inks.ramp("fir")[0], (6, 16, 22) if not night else (8, 8, 26), 0.3), np.float32)
        fr1 = np.array(D.mix(inks.ramp("fir")[0], inks.ramp("fir")[1], 0.55), np.float32)
        vn = U.value_noise(W, H, cell=110, seed=3)
        two = np.where((vn > 0.55)[..., None], fr1[None, None, :], fr0[None, None, :])
        base[wall] = base[wall] * 0.3 + two[wall] * 0.7
        img = Image.fromarray(base.astype(np.uint8))
        dr = ImageDraw.Draw(img)
        nt = U.stands(dr, wall, height_of, inks, np.random.default_rng(11), LIT, t_of, seed=7)
        print(f"    rainier_c: {nc} crevasse bands, {nt} trees, {time.time() - t0:.1f}s")

        # ---- the lake: shimmer --------------------------------------------------------------------------------
        under_bank = rows >= ytop[None, :] - 4
        wat_open = wat & ~under_bank
        lay = mo.layer(img)
        water.glints(lay, wat_open, W * sc.summit_x, (232, 240, 238) if not night else (190, 196, 240), n=30,
                     spread=0.14, seed=9, depth=(0.15, 1.0))
        img = mo.mark("water-shimmer", lay, img, dict(kind="shimmer", period_s=6, amplitude=3), depth="water")

        # ---- the viewer's meadow shore ------------------------------------------------------------------------
        img = near_bank(img, sc, ytop, inks, night, style)

        # ---- sky life: lenticular + wisps, ravens by day, stars by night ---------------------------------------
        lay = mo.layer(img)
        ld = ImageDraw.Draw(lay)
        cinks = [(196, 206, 226, 255), (234, 238, 246, 255), (252, 252, 250, 255)] if not night else \
            [(54, 56, 118, 255), (84, 86, 152, 255), (132, 134, 198, 255)]
        U.lenticular(ld, W * 0.79, H * 0.17, W * 0.15, H * 0.05, cinks, np.random.default_rng(3))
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
        return 34 + 90 * f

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
            items.append((y + 1, "walker", x + k * 30, y + 2, 70.0, k))
    x, y, _ = pts[4]
    items.append((y + 2, "photo", x, y + 2, 74.0, 1))
    # ---- life: a deer grazing at the right rise, a jay on the big boulder (day)
    x = 0.82 * W
    items.append((float(ytop[int(x)]) + 40, "deer", x, float(ytop[int(x)]) + 40, 120.0, 0))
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
            D.walker(dr, r[2], r[3], r[4], inks, rr, LIT, g, jacket=r[5] * 2, face=1, pole=True)
        elif k == "photo":
            U.photographer(dr, r[2], r[3], r[4], inks, rr, LIT, g, jacket=1, face=1)
        elif k == "deer":
            U.deer(dr, r[2], r[3], r[4], inks, rr, LIT, g, face=-1, grazing=False)
        elif k in ("fir", "hemlock"):
            U.fir(dr, r[2], r[3], r[4], inks, rr, LIT, g, 0.0, k)
    return img


def scene():
    # summit_x 0.50 -> 0.62: check.py's summit_x rule (0.55-0.70); the frame slides right, the skyline is unchanged
    return T.Scene("rainier", fov=56.0, exag=1.0, summit_x=0.62, summit_y=0.27, dmax_km=30, d0=150.0)


def main():
    t0 = time.time()
    sc = scene()
    sc.cast(2560, 1640)
    os.makedirs(T.OUT, exist_ok=True)
    which = sys.argv[1:] or ["app"]
    if "noon" in which or "app" in which:
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/rainier-h12.00-app.png", extras(DAY))
    if "night" in which or "app" in which:
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/rainier-h21.00-app.png", extras(NIGHT))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
