"""Mt. Fuji from Lake Kawaguchi's north shore, details drawn fresh (Track T builder C, 2026-12-28 pm, t-details-c).

The land (DEM cast, posterizer, squeezed lake mirror, sky) is terrain.py with fuji_eve.py's LAND/DAY settings and
render call; every plant, building, boat and walker is drawn with tlib/detail_c.py + tlib/detail_c_jp.py and placed
by the DEM: the far shore's flats (slope < 7) carry house clusters with field strips and cherries, its slopes and
the forest skirt carry broadleaf/maple/red-pine crowns sized by camera distance and lit by the DEM light band; the
lake carries rowboats; the viewer's own shore is a drawn bank with a red pine, a torii, a cherry, reeds, stones and
walkers (the DEM lake reaches the frame foot).

Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \\
     --with pyproj python fuji_c.py app
"""
import math
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
import fuji_eve as FE  # noqa: E402  (settings + framing only)
from tlib import detail_c as D  # noqa: E402
from tlib import detail_c_print as P  # noqa: E402
from tlib import detail_c_jp as J  # noqa: E402
from tlib import motion, sky, water  # noqa: E402

PEAK = "fuji"
LAND = FE.LAND
DAY = dict(FE.DAY)
NIGHT = T.moonlit_indigo({k: v for k, v in FE.NIGHT.items() if k != "lights"}, moon_light=False, sun_az=120, sun_alt=30)
# cycle 5 (audit-c4): the moon on the lit (left) side of the cone; the cone's mirror dimmer and softer at night
NIGHT = dict(NIGHT, moon_path_style="shimmer", moon_xy=(0.48, 0.12), lights=None,
             water_mix=min(0.75, NIGHT.get("water_mix", 0.4) + 0.24), water_dark=0.84 * NIGHT.get("water_dark", 1.0))
HERO_DMIN = 6000.0
LIT = -1                     # sun az 120, view toward the SSW: items lit from the left


def decode(lab):
    terr = (lab > 0) & (lab < T.WATER_L)
    v = lab.astype(np.int32) - 1
    mat = np.where(terr, (v // T.NH) // 3, -1)
    tone = np.where(terr, (v // T.NH) % 3, -1)
    return terr, mat, tone


def ppm(sc, d):
    return sc.ppx * 57.2958 / np.maximum(d, 1.0)


def bank_top(W, H):
    """The viewer's shore: a low headland at the left (red pine, torii), a low gap in the middle for the mirror,
    a rise to the right under the cherry; an uneven lip."""
    x = np.arange(W) / W
    base = 0.95 - 0.13 * np.exp(-((x - 0.02) / 0.2) ** 2) - 0.08 * np.exp(-((x - 1.0) / 0.16) ** 2)
    wob = 0.005 * np.sin(x * 41.0 + 1.0) + 0.003 * np.sin(x * 97.0 + 2.0)
    return (base + wob) * H


class _HazeInks(D.Inks):
    def __init__(self, base, t):
        super().__init__(base.night, base.haze)
        self.t = t

    def ramp(self, name):
        return [self.at(c, self.t) for c in super().ramp(name)]

    def ink(self, name):
        return self.at(super().ink(name), self.t)


def extras(style):
    night = style is NIGHT
    hour = "h21.00" if night else "h12.00"

    def fn(img, sc, lab, ss):
        t0 = time.time()
        P.set_land(lab, ss)
        # cycle 4: few strike-following broken ledges (no uniform dashes), calm DEM tone steps
        img = D.hero_grain(img, sc, lab, style, HERO_DMIN, np.random.default_rng(5), n_strata=70, step=0.14, tones_min=0, snow_clear=14.0,
                           slope_min=16.0, L_range=(40, 110), lip=0.1, width=(6.0, 4.0), shade_k=0.95, strike=True)
        pre_items = img.copy()
        H, W = lab.shape
        rng = np.random.default_rng(1228)
        inks = D.Inks(night=night, haze=tuple(style["haze"]))
        terr, mat, tone = decode(lab)
        arr = np.asarray(img).copy()
        dist = np.nan_to_num(sc.dist, nan=1e9)
        slope = np.nan_to_num(sc.slope, nan=0)
        mo = motion.Motion(PEAK, hour)
        wat = lab == T.WATER_L
        ytop = bank_top(W, H)
        has_w = wat.any(axis=0)
        top_w = np.where(has_w, np.argmax(wat, axis=0), H)
        # the far shore band: land rows just above the lake's far edge
        rows = np.arange(H)[:, None]
        shore_band = terr & (rows < top_w[None, :]) & (rows > top_w[None, :] - 0.07 * H)
        skirt = terr & (rows <= top_w[None, :] - 0.07 * H) & (rows > top_w[None, :] - 0.2 * H) & \
            ((mat == T.FOREST) | (mat == T.GRASS))
        items, bld = [], []

        def gcol(y, x):
            return tuple(int(v) for v in arr[int(np.clip(y + 2, 0, H - 1)), int(np.clip(x, 0, W - 1))])

        def haze_t(d):
            return float(np.clip((d - 1500) / 9000, 0, 0.55))

        # ---- forest skirt and far-shore slopes: STANDS (cycle 3), not an even carpet --------------------------
        # a low-frequency 2-D value noise cuts the belt into stands with clearings; crowns are graded by camera
        # distance (spacing ~ crown size), the ragged top thins out, the DEM light band (tone) picks lit or
        # shaded crowns, gullies (DEM tone 0 runs) stay crownless, and maples/cherries come in groups (a
        # second noise patch), never as single dots. Under each stand a dark canopy mass joins the crowns.
        def vnoise(scale, seed):
            r = np.random.default_rng(seed)
            gh, gw = H // scale + 3, W // scale + 3
            g = r.random((gh, gw))
            yy, xx = np.mgrid[0:H, 0:W] / scale
            y0, x0 = yy.astype(int), xx.astype(int)
            fy, fx = yy - y0, xx - x0
            fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
            a = g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx
            b = g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx
            return a * (1 - fy) + b * fy
        stand_n = 0.65 * vnoise(70, 11) + 0.35 * vnoise(26, 12)
        group_n = vnoise(90, 13)
        belt = skirt | (shore_band & (slope >= 7))
        stands = belt & (stand_n > 0.42)
        # canopy masses under the stands: one dark silhouette per stand (crowns sit on it)
        can = D.hazed(inks, inks.ramp("pine"), 0.25)
        y = 0
        mass_items = []
        cols_b = np.nonzero(stands.any(axis=0))[0]
        for x0 in range(0, W, 10):
            col = stands[:, x0]
            ys_ = np.nonzero(col)[0]
            if not len(ys_):
                continue
            # vertical runs in this column
            br = np.split(ys_, np.nonzero(np.diff(ys_) > 1)[0] + 1)
            for run in br:
                if len(run) < 6:
                    continue
                mass_items.append((x0, int(run[0]), int(run[-1])))
        for x0, ya, yb in mass_items[:0]:          # (cycle 3 trial: rectangle masses read as blocks; off)
            d = float(dist[yb, x0])
            items.append((d + 50, lambda dr, x0=x0, ya=ya, yb=yb, c=can[0]:
                          D.poly(dr, [(x0 - 1, ya + 4), (x0 + 11, ya + 4), (x0 + 11, yb), (x0 - 1, yb)], c)))
        yy = 0
        while yy < H:
            row_y = yy
            xx = float(rng.uniform(0, 8))
            hrow = None
            while xx < W:
                x = int(xx)
                y = int(np.clip(row_y + rng.integers(-3, 4), 0, H - 1))
                d = float(dist[y, x])
                h = float(np.clip(16.0 * ppm(sc, d), 34, 58))       # cycle 4: no crowns under ~11 app px (carpet)
                step = h * rng.uniform(0.55, 0.85)
                if belt[y, x] and stands[y, x]:
                    edge = stand_n[y, x] < 0.48                  # ragged stand edges thin out
                    if not (edge and rng.random() < 0.5):
                        t = haze_t(d) * 0.45 + (0.0 if tone[y, x] >= 1 else 0.12)
                        hh = h * (0.75 if edge else 1.0) * rng.uniform(0.85, 1.15)
                        gsel = group_n[y, x]
                        if gsel > 0.84 and rng.random() < 0.6:
                            kind = "maple"
                        elif gsel < 0.16 and rng.random() < 0.6 and shore_band[y, x]:
                            kind = "cherry"
                        else:
                            kind = "pine" if (stand_n[y, x] > 0.62 and rng.random() < 0.35) else "broad"
                            if kind == "pine":       # cycle 5: the owner's rule, no evergreens around the lake
                                kind = "broad"
                        seed = int(x * 31 + y * 7)
                        rmp = D.hazed(inks, inks.ramp(kind if kind != "cherry" else "broad"), t)
                        if kind == "maple":          # cycle 4: maples as crowns with a clear shade and lit cap
                            rmp = [D.mix(rmp[0], (50, 16, 24), 0.4), rmp[1], D.mix(rmp[2], (255, 214, 150), 0.35)]
                        if night:                    # cycle 4: at night a stand is one mass with moonlit caps
                            rmp = [rmp[1], rmp[1], rmp[2]]
                        if kind == "cherry":
                            items.append((d, lambda dr, x=x, y=y, h=hh, t=t, seed=seed:
                                          J.cherry(dr, x, y, h, inks, np.random.default_rng(seed), LIT, None, t)))
                        else:                    # cycle 4: crowns as 3-tone domes fused into stands (no fragments)
                            items.append((d, lambda dr, x=x, y=y, h=hh * (1.15 if kind == "pine" else 1.0), r_=rmp,
                                          seed=seed, nar=(kind == "pine"):
                                          _stand_crown(dr, x, y, h, r_, np.random.default_rng(seed), nar)))
                xx += step
                hrow = h
            yy += max(6, int((hrow or 16) * 0.38))

        # ---- far-shore flats: house clusters with field strips, cherries among them ----------------------
        flat = shore_band & (slope < 7)
        cols = np.nonzero(flat.any(axis=0))[0]
        n_cl = 7
        if len(cols):
            centres = np.linspace(cols.min() + 30, cols.max() - 30, n_cl) + rng.normal(0, 25, n_cl)
            for ci, cx in enumerate(centres):
                cx = int(np.clip(cx, 0, W - 1))
                ys = np.nonzero(flat[:, cx])[0]
                if not len(ys):
                    continue
                gy0 = int(ys.max())
                d0 = float(dist[gy0, cx])
                pm = float(ppm(sc, d0))
                s = float(np.clip(12.0 * pm, 28, 48))     # cycle 5: far houses a little larger (readable)
                nh = int(rng.integers(3, 7))
                fr = np.random.default_rng(ci + 40)
                # field strips first (behind/beside the houses), on the flat ground in perspective
                for k in range(2):
                    fx = cx + fr.uniform(-4, 4) * s
                    fx = int(np.clip(fx, 0, W - 1))
                    fys = np.nonzero(flat[:, fx])[0]
                    if not len(fys):
                        continue
                    fy = int(fys.max()) - 2
                    fw, fh = s * fr.uniform(1.6, 2.8), max(6.0, s * 0.18)
                    sk = fr.uniform(-0.3, 0.3) * fh
                    pts = [(fx - fw / 2, fy - fh), (fx + fw / 2, fy - fh + sk), (fx + fw / 2 + fh, fy + sk), (fx - fw / 2 + fh, fy)]
                    rp = D.hazed(inks, inks.ramp("field"), haze_t(d0))
                    rp = [rp[0], rp[1 + (k + ci) % 3]]
                    items.append((d0 + 5, lambda dr, pts=pts, rp=rp, seed=ci * 10 + k:
                                  J.field_strip(dr, pts, rp, np.random.default_rng(seed))))
                for k in range(nh):
                    hx = cx + fr.normal(0, s * 1.3)
                    hx = int(np.clip(hx, 0, W - 1))
                    hys = np.nonzero(shore_band[:, hx])[0]
                    if not len(hys):
                        continue
                    hy = int(hys.max()) - int(fr.uniform(0, 0.6) * s)
                    if not terr[hy, hx]:
                        continue
                    d = float(dist[hy, hx])
                    ss_ = s * fr.uniform(0.8, 1.15)
                    hz = _HazeInks(inks, haze_t(d) * 0.7)
                    g = gcol(hy, hx)
                    seed = int(hx * 13 + hy)
                    bld.append((hy, lambda dr, hx=hx, hy=hy, ss_=ss_, hz=hz, g=g, seed=seed:
                                _far_house(dr, hx - ss_ / 2, hy, ss_, hz, np.random.default_rng(seed), LIT, g)))
                    if fr.random() < 0.55:
                        tx = hx + fr.choice([-1, 1]) * ss_ * fr.uniform(0.7, 1.2)
                        ty = hy - fr.uniform(2, 0.3 * s)
                        kind = "cherry" if fr.random() < 0.6 else "broad"
                        th = ss_ * fr.uniform(1.0, 1.4)
                        bld.append((ty - 0.5, lambda dr, tx=tx, ty=ty, th=th, hz=hz, seed=seed + 1, kind=kind:
                                    (J.cherry(dr, tx, ty, th, hz, np.random.default_rng(seed), LIT, None)
                                     if kind == "cherry" else
                                     J.broadleaf(dr, tx, ty, th, hz, np.random.default_rng(seed), LIT, None))))
        # ---- draw far to near ---------------------------------------------------------------------------
        dr = ImageDraw.Draw(img)
        items.sort(key=lambda t: -t[0])
        for _, f in items:
            f(dr)
        bld.sort(key=lambda t: t[0])
        if night:
            base_img = img.copy()
            dr0 = ImageDraw.Draw(base_img)
            for _, f in bld:
                f(dr)
            save = D.WINDOW_LIT
            D.WINDOW_LIT = D.nightify(D.DAY["window"])
            for _, f in bld:
                f(dr0)
            D.WINDOW_LIT = save
            img = motion.mark_diff(mo, "windows", img, base_img, dict(kind="twinkle", period_s=7, rate=0.15),
                                   depth="foreground")
            dr = ImageDraw.Draw(img)
        else:
            for _, f in bld:
                f(dr)
        print(f"    fuji_c: {len(items)} land items, {len(bld)} village items, {time.time() - t0:.1f}s")

        # ---- the lake: shimmer, rowboats --------------------------------------------------------------------
        under_bank = rows >= ytop[None, :] - 4
        wat_open = wat & ~under_bank
        lay = mo.layer(img)
        water.glints(lay, wat_open, W * sc.summit_x, (232, 240, 238) if not night else (190, 196, 240), n=30,
                     spread=0.14, seed=9, depth=(0.15, 1.0))
        img = mo.mark("water-shimmer", lay, img, dict(kind="shimmer", period_s=6, amplitude=3), depth="water")
        lay = mo.layer(img)
        bd = ImageDraw.Draw(lay)
        wcol = tuple(int(v) for v in style["water"])
        for (bx, fy, bs) in [(0.33, 0.35, 34), (0.71, 0.6, 46), (0.5, 0.18, 28), (0.88, 0.42, 38)]:
            x = int(W * bx)
            y0 = top_w[x]
            y1 = int(ytop[x]) - 10
            if y0 >= y1:
                continue
            y = int(y0 + (y1 - y0) * fy)
            J.rowboat(bd, x, y, bs * (0.6 + 0.8 * fy), inks, np.random.default_rng(x), LIT, True, wcol)
        img = mo.mark("boats", lay, img, dict(kind="drift", period_s=60, dx=0.02), depth="water")

        # ---- the viewer's shore -----------------------------------------------------------------------------
        img = near_bank(img, sc, ytop, inks, night, style)

        # ---- clouds and birds -------------------------------------------------------------------------------
        lay = mo.layer(img)
        cinks = [(206, 216, 232), (234, 238, 246), (252, 252, 250)] if not night else \
            [(66, 66, 130), (96, 98, 164), (140, 142, 204)]
        sky.wisps(lay, int(W * 0.68), int(W * 0.98), int(H * 0.2), cinks, n=3, seed=5)
        img = mo.mark("clouds", lay, img, dict(kind="drift", period_s=90, dx=0.03), depth="sky")
        if not night:                                   # no birds flying at night
            lay = mo.layer(img)
            bd = ImageDraw.Draw(lay)
            bc = (40, 36, 44, 255)
            D.birds(bd, [(W * 0.22, H * 0.44, 0.8), (W * 0.25, H * 0.425, 0.7), (W * 0.27, H * 0.45, 0.6)], 20, bc)
            img = mo.mark("birds", lay, img, dict(kind="cross", period_s=30, path=[[0.2, 0.44], [0.5, 0.36]]),
                          depth="sky")
        mo.save(T.OUT, scale_to=(1280, 820))
        under = np.arange(H)[:, None] >= ytop[None, :] - 4
        P.set_scope(pre_items, img, lab, dist, HERO_DMIN, near_d=300.0, item_d=HERO_DMIN, exclude=under, ss=ss)
        return img
    return fn


def _stand_crown(dr, x, y, h, ramp, rng, narrow=False):
    """Cycle 4 (lead fault: the forest belt read as camouflage with red smears): one crown of a stand as a
    seated dome in three tones (shade underside, mid body, lit cap on the sun side), every part >= 3 app px,
    so neighbouring crowns fuse into a stand silhouette with a row of lit crowns along its top."""
    rx = h * (0.36 if narrow else 0.52)
    ry = h * (0.55 if narrow else 0.42)
    cy = y - ry
    D.poly(dr, D.blob(x, cy, rx, ry, 9, rng, 0.16, flat=y), ramp[1])
    D.poly(dr, D.blob(x - LIT * rx * 0.25, y - ry * 0.45, rx * 0.8, ry * 0.5, 8, rng, 0.15, flat=y), ramp[0])
    D.poly(dr, D.blob(x + LIT * rx * 0.28, cy - ry * 0.3, max(8.0, rx * 0.55), max(7.0, ry * 0.45), 7, rng, 0.15),
           ramp[2])


def near_bank(img, sc, ytop, inks, night, style):
    """The shore at the viewer's feet: grass over a dark wet lip with broken bank edge, shore stones, reeds, a
    leaning red pine and a torii on the left headland, a cherry in bloom on the right, walkers on the lane."""
    W, H = img.size
    rng = np.random.default_rng(77)
    dr = ImageDraw.Draw(img)
    turf = inks.ramp("turf")
    if night:
        turf = [D.mix(c, (10, 12, 34), 0.35) for c in turf[:3]] + [turf[3]]
    lip = [(x, float(ytop[x])) for x in range(0, W, 8)] + [(W - 1, float(ytop[-1]))]
    # broken bank edge: a dark wet lip in separate segments (not one outline), then the turf body
    wet = D.mix(turf[0], (10, 14, 30), 0.4)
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
    D.poly(dr, [(x, y + 26 + 0.4 * (H - y)) for x, y in lip] + [(W, H), (0, H)], turf[0])
    # lit sunny swells
    for _ in range(9):
        x = rng.uniform(0, W)
        y = float(ytop[int(x)]) + rng.uniform(16, 0.45 * (H - float(ytop[int(x)])))
        w = rng.uniform(60, 180)
        D.poly(dr, D.blob(x, y, w, w * 0.08, 14, rng, 0.25), D.mix(turf[1], turf[2], 0.55))

    def pm(y):
        ang = max(0.05, (y - sc.hy) / sc.ppy)
        return sc.ppx * 57.2958 / (1.7 / math.tan(math.radians(ang)))

    rows = []
    # lane along the shore with two walkers
    pts = []
    for i in range(12):
        u = i / 11
        x = W * (0.12 + 0.62 * u)
        y = float(ytop[int(x)]) + 22 + (H - ytop[int(x)]) * (0.12 + 0.35 * u)
        pts.append((x, y, 0.5 * pm(y)))
    rows.append((pts[0][1] - 1, "path", pts))
    # shore stones on the lip, graded
    for _ in range(16):
        x = rng.uniform(0.1, 0.95) * W
        y = float(ytop[int(x)]) + rng.uniform(2, 14)
        rows.append((y, "stone", x, y, rng.uniform(6, 14)))
    for (bx, bs) in [(0.47, 1.0), (0.58, 0.7), (0.86, 0.9)]:
        x = bx * W
        y = float(ytop[int(x)]) + 10
        rows.append((y, "boulder", x, y, 46 * bs))
    # reeds along the water's edge, in clumps
    for cx in [0.22, 0.27, 0.38, 0.52, 0.64, 0.69, 0.8, 0.31, 0.45, 0.75]:
        for _ in range(int(rng.integers(3, 6))):
            x = cx * W + rng.normal(0, 18)
            y = float(ytop[int(np.clip(x, 0, W - 1))]) + rng.uniform(4, 12)
            rows.append((y, "reeds", x, y, rng.uniform(40, 80)))
    # shore stones in small groups at the reed feet
    for cx in [0.25, 0.41, 0.56, 0.73]:
        for _ in range(4):
            x = cx * W + rng.normal(0, 16)
            y = float(ytop[int(np.clip(x, 0, W - 1))]) + rng.uniform(6, 16)
            rows.append((y + 0.5, "stone", x, y, rng.uniform(7, 15)))
    # a small timber jetty with a moored boat (lake life at the near shore)
    jx = 0.34 * W
    # (the jetty trial read as a tilted slab at app size: off; the lake gets two more boats instead)
    # grouped tufts (cycle 3): clumps of 4-8 tufts graded by nearness, on the turf between the lip and the foot
    for _ in range(26):
        cx_ = rng.uniform(0.02, 0.98) * W
        yl = float(ytop[int(cx_)])
        cy_ = yl + rng.uniform(18, max(24.0, 0.96 * H - yl))
        if cy_ > 0.9 * H:                     # cycle 4: the foot stays calm
            continue
        for _k in range(int(rng.integers(4, 9))):
            s_ = float(np.clip(0.2 * pm(cy_), 14, 70)) * rng.uniform(0.7, 1.3)
            x_ = cx_ + rng.normal(0, s_ * 1.1)
            y_ = cy_ + rng.normal(0, s_ * 0.25)
            rows.append((y_, "tuft", x_, y_, s_))
    # walkers
    # cycle 4 (near bank was flat dark turf): broad low-contrast tone patches on the calm foot (one value step),
    # tussock clumps and stone groups between the lip and the foot; own rng so earlier draws stay put
    r4 = np.random.default_rng(4041)
    for _ in range(70):
        x = r4.uniform(0, W)
        lo_ = max(float(ytop[int(x)]) + 30, 0.8 * H)
        if lo_ >= 0.915 * H:
            continue
        y = r4.uniform(lo_, 0.915 * H)
        sz = float(np.clip(0.4 * pm(min(y, H - 1)), 40, 110)) * r4.uniform(0.7, 1.3)
        c1 = D.mix(turf[0], turf[1], 0.34)
        c2 = D.mix(turf[0], (8, 12, 20), 0.2)
        D.turf_patch(dr, x, y, sz, [c2, c1] if r4.random() < 0.5 else [c1, c2], np.random.default_rng(int(x + y)))
    # turf body between the lip and the foot: broad sun/shade swells (one value step, low contrast)
    r5 = np.random.default_rng(4042)
    for _ in range(80):
        x = r5.uniform(0, W)
        lo_ = float(ytop[int(x)]) + 20
        if lo_ >= 0.88 * H:
            continue
        y = r5.uniform(lo_, 0.88 * H)
        sz = float(np.clip(0.3 * pm(y), 30, 80)) * r5.uniform(0.7, 1.3)
        c1 = D.mix(turf[1], turf[2], 0.4)
        c2 = D.mix(turf[1], turf[0], 0.4)
        D.turf_patch(dr, x, y, sz, [c2, c1] if r5.random() < 0.5 else [c1, c2], np.random.default_rng(int(x * 3 + y)))
    for _ in range(60):
        x = r4.uniform(0.03, 0.97) * W
        y0 = float(ytop[int(x)]) + 16
        if y0 > 0.91 * H:
            continue
        y = r4.uniform(y0, 0.915 * H)
        s = float(np.clip(0.24 * pm(y), 18, 80))
        for j in range(int(r4.integers(3, 7))):
            yy = y + r4.normal(0, s * 0.12)
            rows.append((yy, "tuft", x + r4.normal(0, s * 0.55), yy, s * r4.uniform(0.75, 1.25)))
        if r4.random() < 0.4:
            for j in range(int(r4.integers(1, 4))):
                rows.append((y + 3, "stone", x + r4.normal(0, s * 0.8), y + 3 + r4.normal(0, 3),
                             s * r4.uniform(0.45, 0.8)))
    for k, u in enumerate([0.55, 0.6]):
        i = int(u * 11)
        x, y, _ = pts[i]
        rows.append((y + 1, "walker", x + k * 26, y + 4, 0.0, k))
    # headland: red pine leaning over the water, torii, a small maple; the cherry on the right rise
    x = 0.07 * W
    # cycle 5: the owner's standing rule for this scene, NO evergreens around Lake Kawaguchi: the framing tree on
    # the headland is a big autumn maple (the small one at the edge becomes a green broadleaf beside it)
    rows.append((float(ytop[int(x)]) + 40, "nmaple", x, float(ytop[int(x)]) + 40, 300.0))
    x = 0.17 * W
    rows.append((float(ytop[int(x)]) + 30, "torii", x, float(ytop[int(x)]) + 30, 96.0))
    x = 0.015 * W
    rows.append((float(ytop[int(x)]) + 70, "broad", x, float(ytop[int(x)]) + 70, 190.0))
    x = 0.92 * W
    rows.append((float(ytop[int(x)]) + 50, "cherry", x, float(ytop[int(x)]) + 50, 290.0))
    x = 0.985 * W
    rows.append((float(ytop[int(x)]) + 30, "willow", x, float(ytop[int(x)]) + 30, 200.0))
    rows.sort(key=lambda r: r[0])
    g = turf[1]
    for r in rows:
        k = r[1]
        rr = np.random.default_rng(int(r[0] * 7) + int(r[2] if not isinstance(r[2], list) else 0))
        if k == "path":
            D.path(dr, r[2], inks, rr)
            # cycle 4: the lane's edge: a worn darker rut and pebbles along both edges
            pr = inks.ramp("path")
            for (x, y, w) in r[2][1:-1]:
                D.poly(dr, D.blob(x + rr.normal(0, w * 0.12), y + w * 0.05, w * 0.22, w * 0.04, 6, rr, 0.2),
                       D.mix(pr[0], pr[1], 0.5))
                for sgn in (-1, 1):
                    if rr.random() < 0.6:
                        D.stone(dr, x + rr.normal(0, w * 0.3), y + sgn * w * 0.15 + 2, max(8.0, w * 0.08),
                                inks.ramp("rock"), rr, LIT, g)
        elif k == "stone":
            D.stone(dr, r[2], r[3], r[4], inks.ramp("rock"), rr, LIT, g)
        elif k == "boulder":
            D.boulder(dr, r[2], r[3], r[4], inks, rr, LIT, g, kind="rock", tufts=turf[:3])
        elif k == "reeds":
            J.reeds(dr, r[2], r[3], r[4], inks, rr, LIT)
        elif k == "walker":
            D.walker(dr, r[2], r[3], 0.9 * pm(r[3]) * 1.2, inks, rr, LIT, g, jacket=r[5], face=1, pole=False)
        elif k == "pine":
            J.redpine(dr, r[2], r[3], r[4], inks, rr, LIT, g, 0.0, lean=0.16, bold=True)
        elif k == "torii":
            J.torii(dr, r[2], r[3], r[4], inks, rr, LIT, g)
        elif k == "maple":
            J.broadleaf(dr, r[2], r[3], r[4], inks, rr, LIT, g, 0.0, "maple")
        elif k == "nmaple":
            _near_maple(dr, r[2], r[3], r[4], inks, rr, LIT, g)
        elif k == "broad":
            J.broadleaf(dr, r[2], r[3], r[4], inks, rr, LIT, g, 0.0, "broad")
        elif k == "cherry":
            J.cherry(dr, r[2], r[3], r[4], inks, rr, LIT, g)
        elif k == "willow":
            J.willow(dr, r[2], r[3], r[4], inks, rr, LIT, g)
        elif k == "jetty":
            _jetty(dr, r[2], r[3], inks, rr, night)
        elif k == "tuft":
            D.tuft(dr, r[2], r[3], r[4], turf[1:4], rr, LIT)
    return img


def _near_maple(dr, x, y, h, inks, rng, lit, ground):
    """cycle 5: the headland's framing maple (it replaced the banned red pine): a stout forked trunk, three crown
    masses (low on the water side, high, back) of many leaf clusters with a deep red shade under each, so the
    crown reads as clumps with gaps where branches show, not one red disc."""
    rp = inks.ramp("maple")
    tk = inks.ramp("trunk")
    rp2 = [D.mix(rp[0], (50, 16, 24), 0.4)] + list(rp[1:])
    D.ground_shadow(dr, x, y + 2, h * 0.8, ground, lit, h=max(5, h * 0.06))
    top, tips = J._branches(dr, x, y, h, h * 0.34, tk[0], tk[1], rng, 4, w0=max(7.0, h * 0.065))
    for (dx, dy, rx, ry, n) in [(-0.2, -0.54, 0.24, 0.17, 24), (0.16, -0.64, 0.26, 0.18, 26),
                                (-0.02, -0.8, 0.24, 0.15, 22)]:
        J._crown_clusters(dr, x + dx * h, y + dy * h, rx * h, ry * h, n, rp2, rng, lit, D.S_MIN * 0.9, gaps=0.1)


def _far_house(dr, x, y, s, inks, rng, lit, ground):
    """cycle 5 (audit: far-shore houses read as grey smudges): a far Japanese house drawn in few, clear values:
    a white plaster front, a shaded end wall, a dark eave line, a hipped tile roof in two values (lit front
    plane, dark end hip + ridge), one or two dark windows (lit at night), a dark seat line on the ground. No
    tile courses or posts at this size (they blurred into stripes)."""
    pl, tl, tb = inks.ramp("plaster"), inks.ramp("tile"), inks.ramp("timber")
    w = s
    hw = max(7.0, s * rng.uniform(0.3, 0.42))
    rx, ry = s * rng.uniform(0.3, 0.4), -s * 0.12
    xl, xr, yt = x, x + w, y - hw
    if ground is not None:
        D.poly(dr, [(xl - 3, y - 1), (xr + rx + 3, y + ry - 1), (xr + rx + 4, y + ry + 4), (xl - 2, y + 4)],
               D.mix(ground, (18, 24, 40), 0.45))
    D.poly(dr, [(xr, y), (xr + rx, y + ry), (xr + rx, yt + ry), (xr, yt)], pl[0])
    D.poly(dr, [(xl, y), (xr, y), (xr, yt), (xl, yt)], pl[-1])
    eh = max(4.0, hw * 0.22)
    D.poly(dr, [(xl, yt), (xr, yt), (xr + rx, yt + ry), (xr + rx, yt + ry + eh), (xr, yt + eh), (xl, yt + eh)],
           D.mix(pl[0], (30, 36, 70), 0.5))
    lw = J._lit_win(inks.night, 0.75)
    if not inks.night:                       # by day one dark sliding door (two squares read as eyes)
        fx = xl + w * rng.uniform(0.15, 0.3)
        D.poly(dr, [(fx - 3, y - hw * 0.62), (fx + 4, y - hw * 0.62), (fx + 4, y), (fx - 3, y)], tb[0])
    for i in range((1 if w < 34 else 2) if inks.night else 0):
        fx = xl + w * (0.25 + 0.45 * i) + rng.uniform(-2, 2)
        fy = y - hw * 0.45
        c = D.WINDOW_LIT if lw(rng) else tb[0]
        D.poly(dr, [(fx - 3, fy - 3), (fx + 4, fy - 3), (fx + 4, fy + 4), (fx - 3, fy + 4)], c)
    o = max(5.0, s * 0.12)
    rh = s * rng.uniform(0.26, 0.34)
    el, er = (xl - o, yt + o * 0.3), (xr + o, yt + o * 0.3)
    erb = (xr + o + rx, yt + o * 0.3 + ry)
    rl = (xl + w * 0.22, yt - rh)
    rr = (xr - w * 0.08 + rx * 0.5, yt - rh + ry * 0.5)
    D.poly(dr, [er, erb, rr], tl[0])
    D.poly(dr, [(el[0] - o * 0.3, el[1] - o * 0.4), el, er, (er[0] + o * 0.3, er[1] - o * 0.3), rr, rl], tl[-1])
    D.poly(dr, [(rl[0] - 2, rl[1] - 3), (rr[0] + 2, rr[1] - 3), (rr[0] + 2, rr[1] + 2), (rl[0] - 2, rl[1] + 2)],
           tl[0])


def _jetty(dr, x, y, inks, rng, night):
    """A timber jetty running out from the shore: plank deck (lit top, dark front edge), posts into the water,
    a rowboat moored at its side."""
    wood = inks.ramp("pinebark") if hasattr(inks, "ramp") else None
    dk, md, lt = [D.mix(c, (118, 116, 112), 0.55) for c in wood[:3]]
    L = 170.0
    w0, w1 = 52.0, 28.0
    yb, yt = y, y - L * 0.55
    xt = x + 30
    # posts first (under the deck), pairs at three stations
    for f in (0.15, 0.5, 0.85):
        px = x + (xt - x) * f
        py = yb + (yt - yb) * f
        w = w0 + (w1 - w0) * f
        for s in (-0.5, 0.5):
            D.band(dr, (px + s * w, py), (px + s * w, py + 18 - 8 * f), max(4.0, 7 - 3 * f), dk)
    deck = [(x - w0 / 2, yb), (x + w0 / 2, yb), (xt + w1 / 2, yt), (xt - w1 / 2, yt)]
    D.poly(dr, [(a, b + 6) for a, b in deck], dk)              # front edge / shadow
    D.poly(dr, deck, md)
    for i in range(1, 7):                                       # plank joints as lit/mid alternating strips
        f0, f1 = (i - 1) / 6, (i - 0.5) / 6
        q = [(x + (xt - x) * f - (w0 + (w1 - w0) * f) / 2 + 2, yb + (yt - yb) * f) for f in (f0, f1)]
        r_ = [(x + (xt - x) * f + (w0 + (w1 - w0) * f) / 2 - 2, yb + (yt - yb) * f) for f in (f1, f0)]
        if i % 2:
            D.poly(dr, q + r_, lt)
    J.rowboat(dr, xt + 34, yt + 26, 52, inks, rng, LIT, False, None)


def scene():
    return T.Scene("fuji", fov=28.0, exag=1.3, summit_x=0.62, summit_y=0.20)


def main():
    t0 = time.time()
    sc = scene()
    sc.cast(2560, 1640)
    os.makedirs(T.OUT, exist_ok=True)
    which = sys.argv[1:] or ["app"]
    if "noon" in which or "app" in which:
        p = f"{T.OUT}/fuji-h12.00-app.png"
        T.render(sc, DAY, LAND, (1280, 820), 2, p, extras(DAY))
        P.screen_print(p, k=28, min_px=9, soft=(26, 5))
    if "night" in which or "app" in which:
        p = f"{T.OUT}/fuji-h21.00-app.png"
        T.render(sc, NIGHT, LAND, (1280, 820), 2, p, extras(NIGHT))
        P.screen_print(p, k=22, min_px=9, protect=P.warm_lights, soft=(16, 5))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
