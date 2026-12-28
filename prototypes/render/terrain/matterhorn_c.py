"""Matterhorn from the Riffelsee, details drawn fresh (Track T builder C, 2026-12-28 pm, slug t-details-c).

The land (DEM cast, posterizer, sky, lake mirror) is terrain.py with matterhorn.py's LAND/DAY settings; every plant,
stone, building, animal and walker is drawn with tlib/detail_c.py and placed by the DEM: material + altitude + slope
decide what grows or lies where, camera distance decides its size and how much it is articulated (near: single
tufts, boulders, cotton grass; middle: cushions of juniper and alpenrose, scree, strata ledges, sheep, a hamlet on
the flat; far: fine low-contrast turf texture), the DEM normal's light band decides its tones. The near shore where
the viewer stands (the DEM's lake reaches the frame foot) is a drawn bank of turf, boulders and cotton grass.

Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python matterhorn_c.py app
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
import matterhorn as MH  # noqa: E402
from tlib import detail_c as D  # noqa: E402
from tlib import detail_c_print as P  # noqa: E402
from tlib import motion, sky, water  # noqa: E402

PEAK = "matterhorn"
LAND = MH.LAND
DAY = dict(MH.DAY)
NIGHT = T.moonlit_indigo(dict(MH.NIGHT), moon_light=False, sun_az=140, sun_alt=40, tone_edges=[0.45, 0.8])
NIGHT = dict(NIGHT, moon_path_style="shimmer", moon_xy=(0.47, 0.10))   # cycle 5: moon on the lit (left) side, outside the title box
LIT = -1                     # sun az 140 behind the viewer's left (view az 266): every item lit on its left


def decode(lab):
    terr = (lab > 0) & (lab < T.WATER_L)
    v = lab.astype(np.int32) - 1
    mat = np.where(terr, (v // T.NH) // 3, -1)
    tone = np.where(terr, (v // T.NH) % 3, -1)
    return terr, mat, tone


def ppm(sc, d):
    return sc.ppx * 57.2958 / np.maximum(d, 1.0)


def sample(rng, mask, cell, prob):
    """Jittered grid sample over `mask`; `prob(y, x)` -> acceptance array."""
    H, W = mask.shape
    gy, gx = np.mgrid[cell // 2:H:cell, cell // 2:W:cell]
    ys = np.clip(gy + rng.integers(-cell // 2, cell // 2 + 1, gy.shape), 0, H - 1).ravel()
    xs = np.clip(gx + rng.integers(-cell // 2, cell // 2 + 1, gx.shape), 0, W - 1).ravel()
    k = mask[ys, xs]
    ys, xs = ys[k], xs[k]
    p = prob(ys, xs)
    k = rng.random(len(ys)) < p
    return ys[k], xs[k]


def local_ramp(c0, con, night):
    dark = (14, 18, 44) if night else (24, 34, 30)
    light = (96, 104, 164) if night else (236, 232, 170)
    kl = 0.45 if night else 1.0
    return [D.mix(c0, dark, 0.42 * con), D.mix(c0, dark, 0.2 * con), D.mix(c0, light, 0.28 * con * kl),
            D.mix(c0, light, 0.45 * con * kl)]


def bank_top(W, H):
    """The near shore's top line (canvas y per x): high at the left corner, a low gap in the middle for the
    mirror, rising again to the right; an uneven turf lip."""
    x = np.arange(W) / W
    base = 0.905 - 0.105 * np.exp(-((x - 0.0) / 0.22) ** 2) - 0.085 * np.exp(-((x - 1.0) / 0.2) ** 2) \
        + 0.015 * np.exp(-((x - 0.5) / 0.15) ** 2)
    wob = 0.006 * np.sin(x * 37.0 + 1.0) + 0.004 * np.sin(x * 91.0 + 2.0)
    return (base + wob) * H


def extras(style):
    night = style is NIGHT
    hour = "h21.00" if night else "h12.00"

    def fn(img, sc, lab, ss):
        t0 = time.time()
        P.set_land(lab, ss)
        # cycle 4: few strike-following broken ledges instead of 420 horizontal dashes (they read as masonry)
        img = D.hero_grain(img, sc, lab, style, HERO_DMIN, np.random.default_rng(5), n_strata=60, step=0.17,
                           slope_min=32.0, snow_clear=8.0, L_range=(40, 110), lip=0.12, width=(6.0, 4.0),
                           shade_k=0.92, strike=True, rib_k=1.6)
        pre_items = img.copy()
        H, W = lab.shape
        rng = np.random.default_rng(1228)
        inks = D.Inks(night=night, haze=tuple(style["haze"]))
        terr, mat, tone = decode(lab)
        arr = np.asarray(img).copy()
        dist = np.nan_to_num(sc.dist, nan=1e9)
        slope = np.nan_to_num(sc.slope, nan=0)
        hgt = np.nan_to_num(sc.h, nan=0)
        mo = motion.Motion(PEAK, hour)
        ytop = bank_top(W, H)
        under_bank = np.arange(H)[:, None] >= ytop[None, :] - 4
        items = []                                         # (dist, fn)
        sx_ = W / 1280.0

        def in_crag(y, x):                                 # the Riffelhorn (app x 0-330, y 240-600)
            return x < 330 * sx_ and 240 * sx_ < y < 600 * sx_

        def in_slope(y, x):                                # the green slope right of it (app x 300-560, y 480-590)
            return 300 * sx_ < x < 560 * sx_ and 470 * sx_ < y < 600 * sx_

        def gcol(y, x):
            return tuple(int(v) for v in arr[min(H - 1, y + 2), x])

        # ---- middle/far turf texture on grass, by distance -------------------------------------------------
        grass = terr & (mat == T.GRASS) & ~under_bank & (dist < 4000)
        ys, xs = sample(rng, grass, 10, lambda y, x: np.clip((10.0 / np.maximum(1.4 * ppm(sc, dist[y, x]), 9)) ** 2
                                                             * 0.55, 0, 0.6))
        for y, x in zip(ys, xs):
            d = float(dist[y, x])
            con = float(np.clip(1.15 - d / 1500.0, 0.22, 1.0))
            c0 = gcol(y, x)
            rr = local_ramp(c0, con, night)
            sz = float(np.clip(0.55 * ppm(sc, d), 9, 40))
            seed = int(x * 31 + y)
            if d < 700 and slope[y, x] < 34 and seed % 5 == 0:
                items.append((d, lambda dr, x=x, y=y, sz=sz, rr=rr, seed=seed:
                              D.tuft(dr, x, y, sz, rr, np.random.default_rng(seed), LIT)))
            else:
                items.append((d, lambda dr, x=x, y=y, sz=sz, rr=rr, seed=seed:
                              D.turf_patch(dr, x, y, sz * 1.6, [rr[1], rr[2]], np.random.default_rng(seed))))
        # shrubs: juniper / alpenrose cushions on the sunny gentle slopes, middle distance
        shrub = grass & (slope > 8) & (slope < 36) & (dist > 90) & (dist < 1400)
        ys, xs = sample(rng, shrub, 14, lambda y, x: np.clip((14.0 / np.maximum(5.0 * ppm(sc, dist[y, x]), 14)) ** 2, 0, 0.6))
        for y, x in zip(ys, xs):
            d = float(dist[y, x])
            tt = float(np.clip((d - 300) / 4000, 0, 0.35))
            seed = int(x * 17 + y * 3)
            sz = float(np.clip(1.6 * ppm(sc, d), 12, 90))
            rose = (seed % 3 == 0) and not night
            # cushions take their tones from the turf they grow in (one step darker, a lit crown), so they read
            # as low shrubs in the meadow, not as dark balls
            g0 = gcol(y, x)
            jn = inks.ramp("juniper")
            ramp = [D.mix(g0, jn[0], 0.55), D.mix(g0, jn[1], 0.4), D.mix(g0, jn[3], 0.3)]
            ramp = D.hazed(inks, ramp, tt)
            sz *= 1.25
            fl = [inks.ramp("rose")[0], inks.ramp("rose")[1]] if rose else None
            items.append((d, lambda dr, x=x, y=y, sz=sz, ramp=ramp, fl=fl, seed=seed, g=gcol(y, x):
                          D.cushion(dr, x, y, sz, ramp, np.random.default_rng(seed), LIT, fl, g)))
        # flowers on the near-middle turf
        fls = grass & (dist < 350) & (slope < 25)
        ys, xs = sample(rng, fls, 24, lambda y, x: np.full(len(y), 0.08))
        cols = [inks.ramp("yellow"), inks.ramp("gentian")]
        for i, (y, x) in enumerate(zip(ys, xs)):
            d = float(dist[y, x])
            s = float(np.clip(0.25 * ppm(sc, d), 7, 24))
            items.append((d - 1, lambda dr, x=x, y=y, s=s, c=cols[i % 2], seed=int(x + y * 7):
                          D.flower_drift(dr, x, y, s, c, np.random.default_rng(seed), 4)))

        # ---- rock: strata ledges on faces, scree on moraine slopes, boulders ------------------------------
        rock = terr & (mat == T.ROCK) & ~under_bank
        face = rock & (dist < 2200) & (slope > 30)
        ys, xs = sample(rng, face, 20, lambda y, x: np.clip((20.0 / np.maximum(11.0 * ppm(sc, dist[y, x]), 20)) ** 2, 0, 0.25))
        for y, x in zip(ys, xs):
            if in_crag(y, x) or in_slope(y, x):
                continue
            d = float(dist[y, x])
            w = float(np.clip(6.0 * ppm(sc, d), 24, 80))
            if not (terr[y, max(0, int(x - w / 2))] and terr[y, min(W - 1, int(x + w / 2))]):
                continue
            con = float(np.clip(0.8 - d / 3000, 0.25, 0.6))
            rr = local_ramp(gcol(y, x), con, night)
            rlit = inks.ramp("rock")[3]
            rr = [rr[0], rr[1], D.mix(gcol(y, x), rlit, 0.32 * (0.5 if night else 1.0))]   # lit lip over a dark under-cut
            items.append((d, lambda dr, x=x, y=y, w=w, rr=rr, seed=int(x * 5 + y), tl=(0.3 if x < W * 0.4 else 0.0):
                          D.ledges(dr, x, y, w, rr, np.random.default_rng(seed), LIT, tl)))
        # far: fine low-contrast strata on the moraines and ranges under the hero (texture, not objects)
        far = rock & (dist >= 2200) & (dist < 4500) & (slope > 15) & (hgt < 3200)
        ys, xs = sample(rng, far, 14, lambda y, x: np.full(len(y), 0.18))
        for y, x in zip(ys, xs):
            if in_crag(y, x) or in_slope(y, x):
                continue
            d = float(dist[y, x])
            w = float(np.clip(12.0 * ppm(sc, d), 14, 34))
            if not (terr[y, max(0, int(x - w / 2))] and terr[y, min(W - 1, int(x + w / 2))]):
                continue
            rr = local_ramp(gcol(y, x), 0.22, night)
            items.append((d, lambda dr, x=x, y=y, w=w, rr=[rr[0], rr[1], rr[3]], seed=int(x * 5 + y):
                          D.ledges(dr, x, y, w, rr, np.random.default_rng(seed), LIT)))
        mor = terr & ((mat == T.ROCK) | (mat == T.GRASS)) & ~under_bank & (slope > 14) & (slope < 38) & (dist < 1800) \
            & (hgt < 3100)
        ys, xs = sample(rng, mor & (mat == T.ROCK), 22, lambda y, x: np.full(len(y), 0.06))
        for y, x in zip(ys, xs):
            if in_slope(y, x):
                continue
            d = float(dist[y, x])
            w = float(np.clip(3.0 * ppm(sc, d), 16, 90))
            con = float(np.clip(0.85 - d / 2500, 0.3, 0.7))
            g0 = gcol(y, x)
            rk = inks.ramp("rock")
            kn = 0.3 if night else 1.0
            # loose stones paler than the dark wall they fell from (gneiss grey), lit facet toward the sun
            rr = [D.mix(g0, rk[1], 0.6 * kn), D.mix(g0, rk[2], 0.72 * kn), D.mix(g0, rk[3], 0.85 * kn)]
            items.append((d, lambda dr, x=x, y=y, w=w, rr=rr, g=gcol(y, x), seed=int(x * 3 + y * 11):
                          D.scree(dr, x, y, w, inks, rr, np.random.default_rng(seed), 6, LIT, g)))
        bld = terr & ~under_bank & (dist > 60) & (dist < 900) & (slope < 32) & ((mat == T.GRASS) | (mat == T.ROCK))
        ys, xs = sample(rng, bld, 34, lambda y, x: np.full(len(y), 0.11))
        for y, x in zip(ys, xs):
            d = float(dist[y, x])
            s = float(np.clip(1.4 * ppm(sc, d), 14, 120))
            tt = float(np.clip((d - 120) / 1400, 0.1, 0.45))
            g = gcol(y, x)
            items.append((d, lambda dr, x=x, y=y, s=s, g=g, tt=tt, seed=int(x * 13 + y * 7):
                          D.boulder(dr, x, y, s, _HazeInks(inks, tt), np.random.default_rng(seed), LIT, g, "rock",
                                    tufts=local_ramp(g, 0.8, night))))

        # ---- the Riffelhorn as a crag: lit ledges/top planes on the sun-facing rock, shade bands under them,
        # broken uneven lengths, a few fall-line ribbons tapering down (lead fault a) --------------------------
        crag = rock.copy()
        crag[:, int(420 * sx_):] = False
        crag[:int(240 * sx_)] = False
        crag[int(600 * sx_):] = False
        if crag.any():
            serp = inks.ramp("serp")
            kn = 0.55 if night else 1.0
            cys, cxs = sample(rng, crag, 34, lambda y, x: np.full(len(y), 0.5))
            for y, x in list(zip(cys, cxs))[:0]:          # cycle 3: stacked ledges read as pancakes; replaced
                g0 = gcol(y, x)
                x0, x1 = int(x - L * 0.4), int(x + L * 0.6)
                if x0 < 0 or x1 >= W or not (crag[y, x0] and crag[y, x1]):
                    L *= 0.5
                    x0, x1 = int(x - L * 0.4), int(x + L * 0.6)
                    if x0 < 0 or x1 >= W or not (crag[y, x0] and crag[y, x1]):
                        continue
                lt = D.mix(g0, serp[3], (0.55 if tone[y, x] >= 1 else 0.4) * kn)
                sh = D.mix(g0, (10, 14, 26), 0.3)
                tl = float(rng.uniform(-0.12, 0.25))
                th = float(rng.uniform(7, 14))
                seed = int(x * 7 + y)
                items.append((float(dist[y, x]) - 1, lambda dr, x0=x0, x1=x1, y=y, lt=lt, sh=sh, tl=tl, th=th, seed=seed:
                              _crag_ledge(dr, x0, x1, y, th, tl, lt, sh, np.random.default_rng(seed))))
            # a few fall-line ribbons from lit tops, tapering down
            rys, rxs = sample(rng, crag, 90, lambda y, x: np.full(len(y), 0.5))
            for k, (y, x) in enumerate(zip(rys[:5], rxs[:5])):
                g0 = gcol(y, x)
                Lr = float(rng.uniform(50, 110))
                yb = int(min(H - 1, y + Lr))
                if not crag[yb, x]:
                    continue
                lt = D.mix(g0, serp[2], 0.5 * kn)
                items.append((float(dist[y, x]) - 0.5, lambda dr, x=x, y=y, yb=yb, lt=lt, seed=k:
                              _ribbon(dr, x, y, yb, lt, np.random.default_rng(seed))))
            # cycle 3 crag (lead fault): rock structure from the DEM instead of stacked ledges. The pale lit
            # band (it read as a pasted brown blob) is pulled halfway to the mid tone, then the crag gets the
            # hero's grain at near scale: sub-tones along its real faces, broken ledges along the contours on
            # every tone, and a few dark fall-line gullies.
            img_c0 = img.copy()
            a2 = np.asarray(img).astype(np.float32)
            c1 = crag & (tone == 1)
            c2 = crag & (tone == 2)
            if c1.any() and c2.any():
                m1 = a2[c1].mean(0)
                a2[c2] = a2[c2] * 0.2 + m1 * 0.8
                # cycle 5 (audit: pale tan patch on the crag, app x 50-125, y 325-390): any pale crag pixel below
                # the crest is pulled to the crag's mid tone
                Lc = a2.mean(axis=2)
                low = crag.copy()
                low[: int(300 * sx_)] = False
                pale = low & (Lc > float(m1.mean()) + 22)
                a2[pale] = a2[pale] * 0.15 + m1 * 0.85
            img = Image.fromarray(np.clip(a2, 0, 255).astype(np.uint8))
            img = D.hero_grain(img, sc, lab, style, 0.0, np.random.default_rng(31), n_strata=26, step=0.12,
                               mask=crag, tones_min=0, L_range=(34, 90), lip=0.1, width=(9.0, 6.0),
                               shade_k=0.88, strike=True)
            # cycle 4: no straight seam where the crag box ends: fade its tone work out over x 270-330 app
            yy_, xx_ = np.mgrid[0:H, 0:W]
            ey = (412 - 30 * (yy_ / sx_ - 240) / 360 + 8 * np.sin(yy_ / (23 * sx_))) * sx_
            wx = np.clip((ey - xx_) / (80 * sx_), 0, 1)[..., None]
            img = Image.fromarray(np.clip(np.asarray(img).astype(np.float32) * wx
                                          + np.asarray(img_c0).astype(np.float32) * (1 - wx), 0, 255).astype(np.uint8))
            for k, (y, x) in enumerate(zip(rys[5:5], rxs[5:5])):     # cycle 4: dark gullies off (read as vines)
                g0 = gcol(y, x)
                Lr = float(rng.uniform(60, 140))
                yb = int(min(H - 1, y + Lr))
                if not crag[yb, x]:
                    continue
                gc = D.mix(g0, (12, 14, 28), 0.35)
                items.append((float(dist[y, x]) - 0.4, lambda dr, x=x, y=y, yb=yb, gc=gc, seed=k + 50:
                              _gully(dr, x, y, yb, gc, np.random.default_rng(seed))))
        # ---- the green slope: a few graded scree aprons instead of scattered dashes (lead fault b) ----------
        for (ax, ay, aw) in [(380, 540, 70), (470, 520, 55), (520, 570, 45)]:
            x, y = int(ax * sx_), int(ay * sx_)
            if not terr[y, x]:
                continue
            g0 = gcol(y, x)
            rk = inks.ramp("rock")
            kn = 0.3 if night else 1.0
            rr = [D.mix(g0, rk[1], 0.6 * kn), D.mix(g0, rk[2], 0.72 * kn), D.mix(g0, rk[3], 0.85 * kn)]
            items.append((float(dist[y, x]), lambda dr, x=x, y=y, w=aw * sx_, rr=rr, g=g0:
                          _apron(dr, x, y, w, rr, g, np.random.default_rng(int(x)))))

        # ---- life: sheep on the far-shore flats, walkers on the shore path --------------------------------
        flat = terr & (mat == T.GRASS) & ~under_bank & (slope < 14) & (dist > 70) & (dist < 500)
        ys, xs = np.nonzero(flat)
        if len(ys):
            pick = rng.choice(len(ys), min(2, len(ys)), replace=False)
            for j in pick:
                cy, cx = ys[j], xs[j]
                near = np.nonzero((np.abs(xs - cx) < 150) & (np.abs(ys - cy) < 50))[0]
                chosen = []
                for jj in rng.permutation(near):
                    y, x = int(ys[jj]), int(xs[jj])
                    if all(abs(x - a) > 46 or abs(y - b) > 14 for a, b in chosen):
                        chosen.append((x, y))
                    if len(chosen) >= int(rng.integers(3, 6)):
                        break
                for i, (x, y) in enumerate(chosen):
                    d = float(dist[y, x])
                    s = float(np.clip(1.3 * ppm(sc, d), 14, 60)) * (0.8, 1.05, 0.7, 1.15, 0.9)[i % 5]
                    pose = ("graze", "stand", "lie", "graze", "stand")[(i + int(x)) % 5]
                    items.append((d - 2, lambda dr, x=x, y=y, s=s, g=gcol(y, x), seed=int(x + y), pose=pose, i=i:
                                  D.sheep(dr, x, y, s, inks, np.random.default_rng(seed), LIT, g,
                                          face=1 if (seed + i) % 2 else -1, pose=pose)))
        # walkers on the far shore (the lake path), true positions on the lake lip
        shore = np.zeros_like(terr)
        wat = lab == T.WATER_L
        top_w = np.argmax(wat, axis=0)
        for x in range(int(W * 0.3), int(W * 0.95), 4):
            y = top_w[x] - 3
            if wat[:, x].any() and y > 0 and terr[y, x] and mat[y, x] == T.GRASS:
                shore[y, x] = True
        ys, xs = np.nonzero(shore)
        if len(ys):
            for k, j in enumerate(rng.choice(len(ys), min(4, len(ys)), replace=False)):
                y, x = ys[j], xs[j]
                d = float(dist[y, x])
                s = float(np.clip(1.9 * ppm(sc, d), 22, 70))
                items.append((d - 3, lambda dr, x=x, y=y, s=s, g=gcol(y, x), k=k:
                              D.walker(dr, x, y, s, inks, np.random.default_rng(k), LIT, g, jacket=k, face=-1)))

        # ---- the hamlet: a Valais chalet, a Stadel, a chapel on the right-hand flat (poster licence) ---------
        hamlet_items = []
        ham = terr & (mat == T.GRASS) & ~under_bank & (slope < 12) & (dist > 150) & (dist < 900)
        ham[:, : int(W * 0.72)] = False
        ys, xs = np.nonzero(ham)
        if len(ys):
            j = int(np.argmax(xs * 0.0 - np.abs(xs - W * 0.84) - 0.3 * np.abs(ys - np.median(ys))))
            hy, hx = int(ys[j]), int(xs[j])
            d0 = float(dist[hy, hx])
            pm = float(ppm(sc, d0))
            u = float(np.clip(7.5 * pm, 50, 120))           # chalet ~7.5 m wide

            def ground_y(x, y0):
                y = y0
                x = int(np.clip(x, 0, W - 1))
                while y > 0 and terr[y - 1, x] and not wat[y - 1, x] and y > y0 - 20:
                    y -= 1
                while y < H - 1 and not terr[y, x]:
                    y += 1
                return y
            # trees behind, one in front; buildings stepped on the flat at different ground rows
            lay = [("pine", -1.9, -0.06), ("larch", -1.45, -0.1), ("larch", 2.6, -0.05), ("pine", 0.55, -0.12),
                   ("stadel", -1.55, 0.1), ("chalet", 0.0, 0.0), ("chapel", 1.6, 0.06), ("pine", 2.9, 0.1)]
            for kind, ox, oy in lay:
                x = hx + ox * u
                y = ground_y(x, int(hy + oy * u))
                g = gcol(int(y), int(np.clip(x, 0, W - 1)))
                seed = int(x * 3 + y)
                if kind == "chalet":
                    f = (lambda dr, x=x, y=y, g=g, seed=seed, sz=u * (0.95 if oy else 1.0):
                         D.chalet(dr, x - sz / 2, y, sz, inks, np.random.default_rng(seed), LIT, g))
                elif kind == "stadel":
                    f = (lambda dr, x=x, y=y, g=g, seed=seed: D.stadel(dr, x - u * 0.3, y, u * 0.62, inks,
                                                                       np.random.default_rng(seed), LIT, g))
                elif kind == "chapel":
                    f = (lambda dr, x=x, y=y, g=g, seed=seed: D.chapel(dr, x - u * 0.3, y, u * 0.75, inks,
                                                                       np.random.default_rng(seed), LIT, g))
                elif kind == "pine":
                    f = (lambda dr, x=x, y=y, g=g, seed=seed: D.arolla(dr, x, y, u * 1.5, inks,
                                                                       np.random.default_rng(seed), LIT, g))
                else:
                    f = (lambda dr, x=x, y=y, g=g, seed=seed: D.larch(dr, x, y, u * 1.9, inks,
                                                                      np.random.default_rng(seed), LIT, g))
                hamlet_items.append((y, f))
            # fence and path to the doors
            fy = ground_y(hx - 1.9 * u, hy + int(0.3 * u))
            fpts = [(hx - 2.0 * u + i * 0.42 * u, ground_y(hx - 2.0 * u + i * 0.42 * u, hy + int(0.32 * u)) + 6)
                    for i in range(8)]
            # keep only the run of posts that stands on dry ground near the hamlet's row (never into the lake)
            fpts = [p for p in fpts if 0 <= p[0] < W and not wat[int(min(H - 1, p[1])), int(p[0])]
                    and abs(p[1] - (hy + 0.32 * u)) < 0.4 * u]
            if len(fpts) >= 3:
                hamlet_items.append((fy + 40, lambda dr: D.fence(dr, fpts, u * 0.17, inks, rng, LIT)))
            hamlet_items.sort(key=lambda t: t[0])

        # ---- draw far to near ----------------------------------------------------------------------------
        dr = ImageDraw.Draw(img)
        items.sort(key=lambda t: -t[0])
        for _, f in items:
            f(dr)
        if hamlet_items:
            if night:                                       # lit windows as a twinkle mark: with minus without
                base_img = img.copy()
                dr0 = ImageDraw.Draw(base_img)
                frac_save = D.WINDOW_LIT
                for _, f in hamlet_items:
                    f(dr)
                D.WINDOW_LIT = D.nightify(D.DAY["window"])
                for _, f in hamlet_items:
                    f(dr0)
                D.WINDOW_LIT = frac_save
                img = motion.mark_diff(mo, "windows", img, base_img,
                                       dict(kind="twinkle", period_s=7, rate=0.15), depth="foreground")
                dr = ImageDraw.Draw(img)
            else:
                for _, f in hamlet_items:
                    f(dr)
        print(f"    detail_c: {len(items)} DEM items, {len(hamlet_items)} hamlet items, {time.time() - t0:.1f}s")

        # ---- water shimmer (under the bank) -----------------------------------------------------------------
        wat_open = wat & ~under_bank
        lay = mo.layer(img)
        sx = W * sc.summit_x
        water.glints(lay, wat_open, sx, (226, 236, 238) if not night else (190, 196, 240), n=34, spread=0.14,
                     seed=9, depth=(0.08, 1.0))
        img = mo.mark("water-shimmer", lay, img, dict(kind="shimmer", period_s=6, amplitude=3), depth="water")

        # ---- the near shore bank ---------------------------------------------------------------------------
        img = near_bank(img, sc, ytop, inks, night, style)

        # ---- banner cloud and choughs ------------------------------------------------------------------------
        terr_cols = terr.any(axis=0)
        topy = np.where(terr_cols, np.argmax(terr, axis=0), H)
        xs0 = int(W * (sc.summit_x - 0.08))
        xs1 = int(W * (sc.summit_x + 0.1))
        sxp = xs0 + int(np.argmin(topy[xs0:xs1]))
        syp = int(topy[sxp])
        lay = mo.layer(img)
        cinks = [(206, 214, 230), (232, 236, 244), (252, 252, 250)] if not night else \
            [(70, 72, 132), (104, 106, 168), (150, 152, 208)]
        sky.banner(lay, (sxp + 6, syp + 18), 150, 20, cinks, toward="right", seed=4)
        img = mo.mark("banner-cloud", lay, img, dict(kind="puff", period_s=40), depth="sky")
        if not night:                                   # no choughs flying at night
            lay = mo.layer(img)
            bd = ImageDraw.Draw(lay)
            bc = (40, 36, 44, 255)
            pts = [(W * 0.80, H * 0.31, 1.0), (W * 0.835, H * 0.295, 0.8), (W * 0.86, H * 0.325, 0.9),
                   (W * 0.30, H * 0.36, 0.7)]
            D.birds(bd, pts, 22, bc)
            img = mo.mark("choughs", lay, img, dict(kind="cross", period_s=30, path=[[0.78, 0.31], [1.05, 0.2]]),
                          depth="sky")
        mo.save(T.OUT, scale_to=(1280, 820))
        P.set_scope(pre_items, img, lab, dist, HERO_DMIN, exclude=under_bank, ss=ss)
        return img
    return fn


def _crag_ledge(dr, x0, x1, y, th, tilt, lit, shade, rng):
    """A crag ledge: an uneven lit top plane (broken edge, thick at one end) over a shade band of its own length."""
    L = x1 - x0
    n = 6
    top = [(x0 + L * i / (n - 1), y + tilt * (L * i / (n - 1) - L / 2) + rng.uniform(-2, 2)) for i in range(n)]
    prof = [th * (0.35 + 0.65 * math.sin(math.pi * (0.15 + 0.85 * i / (n - 1))) * rng.uniform(0.7, 1.1))
            for i in range(n)]
    D.poly(dr, [(a, b + 2) for a, b in top] + [(a + 3, b + p * 1.9) for (a, b), p in reversed(list(zip(top, prof)))],
           shade)
    D.poly(dr, top + [(a, b + p * 0.7) for (a, b), p in reversed(list(zip(top, prof)))], lit)


def _gully(dr, x, y, yb, col, rng):
    """A fall-line gully: a narrow dark groove widening a little downward, wandering, broken once."""
    n = 7
    pts = [(x + rng.normal(0, 5) * i / n, y + (yb - y) * i / (n - 1)) for i in range(n)]
    w = [6.0 + 6.0 * i / (n - 1) for i in range(n)]
    cut = int(rng.integers(2, 5))
    for seg in (range(0, cut), range(cut + 1, n)):
        seg = list(seg)
        if len(seg) < 2:
            continue
        D.poly(dr, [(pts[i][0] - w[i] / 2, pts[i][1]) for i in seg] +
               [(pts[i][0] + w[i] / 2, pts[i][1]) for i in reversed(seg)], col)


def _ribbon(dr, x, y, yb, col, rng):
    """A fall-line ribbon (lit rib) tapering down from a lit top, slightly wandering."""
    n = 6
    pts = [(x + rng.normal(0, 4) * i / n, y + (yb - y) * i / (n - 1)) for i in range(n)]
    w = [max(4.0, 30 * (1 - i / (n - 1)) ** 0.7 + 4) for i in range(n)]
    D.poly(dr, [(px - wi / 2, py) for (px, py), wi in zip(pts, w)] +
           [(px + wi / 2, py) for (px, py), wi in reversed(list(zip(pts, w)))], col)


def _apron(dr, x, y, w, ramp, ground, rng):
    """A scree apron: a pale fan of ground, stones graded by size (small at the top, bigger at the foot)."""
    D.poly(dr, D.blob(x, y + w * 0.1, w * 0.7, w * 0.22, 12, rng, 0.2), D.mix(ground, ramp[1], 0.35))
    for i in range(12):
        t = rng.random()
        sx = x + rng.normal(0, w * 0.22 * (0.5 + t))
        sy = y - w * 0.05 + t * w * 0.28
        r = max(D.S_MIN * 1.3, w * 0.06 * (0.5 + 1.3 * t))
        D.stone(dr, sx, sy, r, ramp, rng, LIT, ground)


class _HazeInks(D.Inks):
    def __init__(self, base, t):
        super().__init__(base.night, base.haze)
        self.t = t

    def ramp(self, name):
        return [self.at(c, self.t) for c in super().ramp(name)]


def near_bank(img, sc, ytop, inks, night, style):
    """The shore at the viewer's feet: turf over a dark peaty lip, glacier-polished boulders, cotton grass drifts,
    flowers, a stone cairn and the walkers' path. Sizes by the true ground distance of each row."""
    W, H = img.size
    rng = np.random.default_rng(77)
    dr = ImageDraw.Draw(img)
    turf = inks.ramp("turf")
    if night:                                   # the near shore is the night's darkest, quietest band
        turf = [D.mix(c, (10, 12, 34), 0.35) for c in turf[:3]] + [turf[3]]
    lip = [(0, H)] + [(x, float(ytop[x])) for x in range(0, W, 8)] + [(W - 1, float(ytop[-1])), (W, H)]
    # dark peat lip (water's edge), then the turf body in two tone bands following the bank
    # broken bank edge (lead fault d): the wet peaty lip in separate segments of uneven length and depth, the
    # turf body behind, then the turf's darker lower band
    D.poly(dr, [(x, y + 4) for x, y in lip[1:-1]] + [(W, H), (0, H)], turf[1])
    wet = D.mix(turf[0], (10, 14, 30), 0.45)
    xx = 0.0
    while xx < W:
        L = rng.uniform(40, 150)
        x1 = min(W - 1.0, xx + L)
        seg = [(a, float(ytop[int(a)])) for a in np.linspace(xx, x1, 8)]
        th = rng.uniform(5, 12)
        D.poly(dr, [(a, b + 2) for a, b in seg] + [(a, b + 2 + th * math.sin(math.pi * i / 7))
                                                   for i, (a, b) in reversed(list(enumerate(seg)))], wet)
        xx = x1 + rng.uniform(30, 110)
    D.poly(dr, [(x, y + 16 + 0.35 * (H - y)) for x, y in lip[1:-1]] + [(W, H), (0, H)], turf[0])

    def dist_of(y):
        ang = max(0.05, (y - sc.hy) / sc.ppy)
        return 1.7 / math.tan(math.radians(ang))

    def pm(y):
        return sc.ppx * 57.2958 / dist_of(y)

    rows = []
    # turf: tufts on a jittered grid, sun-side lit; bigger and sparser toward the frame foot
    for x in range(0, W, 14):
        yb = float(ytop[x]) + 14
        y = yb
        while y < H + 10:
            s = float(np.clip(0.17 * pm(y), 14, 90))
            if rng.random() < 0.16:
                rows.append((y, "tuft", x + rng.normal(0, 8), y, s * 1.3))
            y += s * rng.uniform(0.7, 1.1)
    # sunny hummocks: a few broad, ragged lit swells one half-step above the turf (not lenses)
    for _ in range(16):
        x = rng.uniform(0, W)
        y = float(ytop[int(x)]) + rng.uniform(30, H - float(ytop[int(x)]))
        w = 0.35 * pm(y) * rng.uniform(1, 2.5)
        D.poly(dr, D.blob(x, y, w, w * 0.16, 16, rng, 0.3), D.mix(turf[1], turf[2], 0.5))
    # path along the shore (left to right, curving toward the foot)
    pts = []
    for i in range(14):
        u = i / 13
        x = W * (0.02 + 0.6 * u)
        y = float(ytop[int(min(W - 1, x))]) + 34 + (H - ytop[int(min(W - 1, x))]) * (0.15 + 0.6 * u ** 2)
        pts.append((x, y, 0.55 * pm(y)))
    rows.append((pts[0][1] - 1, "path", pts))
    # boulders: a big seated one at the left corner, a pair at the right, small stones
    for (bx, by, bs) in [(0.075, 0.99, 1.25), (0.885, 0.94, 0.85), (0.955, 0.965, 0.6), (0.71, 0.905, 0.45),
                         (0.35, 0.93, 0.28), (0.26, 0.975, 0.22)]:
        y = by * H
        rows.append((y, "boulder", bx * W, y, bs * pm(y)))
    rows.append((0.93 * H, "cairn", 0.79 * W, 0.93 * H, 0.75 * pm(0.93 * H)))
    # cotton grass drifts and flowers
    for (cx, cy, n) in [(0.2, 0.93, 7), (0.31, 0.965, 5), (0.43, 0.925, 4), (0.58, 0.95, 6), (0.66, 0.915, 4),
                        (0.83, 0.985, 5), (0.15, 0.86, 4), (0.5, 0.985, 3)]:
        for _ in range(n):
            x = cx * W + rng.normal(0, 30)
            y = min(cy, 0.9) * H + rng.normal(0, 8)
            if y > ytop[int(np.clip(x, 0, W - 1))] + 30:
                rows.append((y, "cotton", x, y, 0.32 * pm(y)))
    for _ in range(26):
        x = rng.uniform(0, W)
        y = rng.uniform(float(ytop[int(x)]) + 30, H)
        rows.append((y, "flower", x, y, 0.06 * pm(y), int(rng.integers(0, 3))))
    # cycle 4 (near ground was flat dark turf): tussock clumps of 3-6 tufts and small stone groups, graded by
    # distance; own rng so the earlier draws stay put
    r4 = np.random.default_rng(4040)
    # the calm foot: broad, low-contrast tone patches (a value step, no tufts) so it is not one flat ink
    for _ in range(70):
        x = r4.uniform(0, W)
        y = r4.uniform(max(float(ytop[int(x)]) + 20, 0.86 * H), H + 10)
        sz = float(np.clip(0.4 * pm(min(y, H - 1)), 40, 110)) * r4.uniform(0.7, 1.3)
        c1 = D.mix(turf[0], turf[1], 0.5)
        c2 = D.mix(turf[0], (8, 12, 20), 0.32)
        pick = r4.random() < 0.5                 # (draw kept so later items stay put)
        if pick or r4.random() < 0.5:            # cycle 5 (audit: dark oval blotches): only every 4th patch, light
            continue
        D.turf_patch(dr, x, y, sz, [D.mix(turf[0], turf[1], 0.25), c1], np.random.default_rng(int(x + y)))
    for _ in range(64):
        x = r4.uniform(0, W)
        y0 = float(ytop[int(x)]) + 12
        if y0 > 0.9 * H:
            continue
        y = r4.uniform(y0, 0.905 * H)
        s = float(np.clip(0.15 * pm(y), 12, 70))
        for j in range(int(r4.integers(3, 7))):
            yy = y + r4.normal(0, s * 0.12)
            rows.append((yy, "tuft", x + r4.normal(0, s * 0.55), yy, s * r4.uniform(0.75, 1.25)))
        if r4.random() < 0.45:
            for j in range(int(r4.integers(1, 4))):
                rows.append((y + 3, "stone", x + r4.normal(0, s * 0.8), y + 3 + r4.normal(0, 3),
                             s * r4.uniform(0.45, 0.8)))
    rows.sort(key=lambda r: r[0])
    # the foot under the plan line stays calm: no tufts, flowers or cotton grass in the bottom 9 % of the frame
    rows = [r for r in rows if r[1] in ("boulder", "path", "cairn") or r[0] < 0.91 * H]
    tufts = [turf[0], turf[1], turf[2]]
    for r in rows:
        k = r[1]
        rr = np.random.default_rng(int(r[0] * 7 + (r[2] if not isinstance(r[2], list) else 0)))
        if k == "tuft":
            D.tuft(dr, r[2], r[3], r[4], tufts if rr.random() < 0.8 else [turf[1], turf[2], turf[3]], rr, LIT)
        elif k == "path":
            D.path(dr, r[2], inks, rr)
            # cycle 4: the path's edge: pebbles and a darker worn rut (path ribbon was one flat ink)
            pr = inks.ramp("path")
            for (x, y, w) in r[2][1:-1]:
                D.poly(dr, D.blob(x + rr.normal(0, w * 0.12), y + w * 0.05, w * 0.22, w * 0.04, 6, rr, 0.2),
                       D.mix(pr[0], pr[1], 0.5))
                for sgn in (-1, 1):
                    if rr.random() < 0.6:
                        D.boulder(dr, x + rr.normal(0, w * 0.3), y + sgn * w * 0.15 + 2, max(10.0, w * 0.09),
                                  inks, rr, LIT, None, kind="rock", form="gneiss", lichen=False)
        elif k == "boulder":
            D.boulder(dr, r[2], r[3], r[4], inks, rr, LIT, turf[1], kind="rock", tufts=tufts,
                      form=("block" if r[4] >= 0.55 * pm(r[3]) else "gneiss"))   # cycle 5: seated blocks
        elif k == "stone":
            D.boulder(dr, r[2], r[3], r[4], inks, rr, LIT, turf[1], kind="rock", form="gneiss", lichen=False)
        elif k == "cairn":
            D.cairn(dr, r[2], r[3], r[4], inks, rr, LIT, turf[1])
        elif k == "cotton":
            D.cottongrass(dr, r[2], r[3], r[4], inks, rr, LIT)
        elif k == "flower":
            c = [inks.ramp("yellow"), inks.ramp("gentian"), [D.mix(inks.ink("pink"), (60, 30, 60), 0.3), inks.ink("pink")]][r[5]]
            D.flower_drift(dr, r[2], r[3], r[4], c, rr, 3)
    return img


HERO_DMIN = 2500.0         # the hero face starts beyond the Riffelhorn (cycle 3 hero grain)
SUMMIT_X = 0.60              # the before's framing (check.py summit_x 0.55-0.70), so the compare slider lines up


def scene():
    sc = MH.scene()
    sc.summit_x = SUMMIT_X
    return sc


def _calm_crag_patch(p):
    """cycle 5 (audit: a pale tan patch on the crag, app x 50-125, y 325-390): pale non-green pixels in that box
    are pulled to the crag's own rock tone."""
    if not os.path.exists(p):
        return
    im = Image.open(p).convert("RGB")
    f = im.size[0] // 1280                    # 1 for the app render, 2 for the looks export's @2x canvas
    if im.size != (1280 * f, 820 * f) or f < 1:
        return
    a = np.asarray(im).astype(np.float32)
    box = a[300 * f:410 * f, 30 * f:160 * f]
    L = box.mean(axis=2)
    rock = (L < np.percentile(L, 60)) & (box[..., 1] <= box[..., 0] + 6)
    if rock.sum() < 50:
        return
    ref = np.median(box[rock], axis=0)
    pale = ((L > float(ref.mean()) + 20) | (box[..., 0] - box[..., 2] > 18)) & (box[..., 1] <= box[..., 0] + 10)
    box[pale] = box[pale] * 0.12 + ref * 0.88
    a[300 * f:410 * f, 30 * f:160 * f] = box
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8)).save(p)


def main():
    t0 = time.time()
    sc = scene()
    sc.cast(2560, 1640)
    os.makedirs(T.OUT, exist_ok=True)
    which = sys.argv[1:] or ["app"]
    if "noon" in which or "app" in which:
        p = f"{T.OUT}/matterhorn-h12.00-app.png"
        T.render(sc, DAY, LAND, (1280, 820), 2, p, extras(DAY))
        _calm_crag_patch(p)
        P.screen_print(p, k=28, min_px=9, soft=(26, 5))
    if "night" in which or "app" in which:
        p = f"{T.OUT}/matterhorn-h21.00-app.png"
        T.render(sc, NIGHT, LAND, (1280, 820), 2, p, extras(NIGHT))
        _calm_crag_patch(p)
        P.screen_print(p, k=22, min_px=9, protect=P.warm_lights, soft=(16, 5))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
