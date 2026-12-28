"""Kilimanjaro (Kibo) from Moshi, details drawn in builder C's grammar (Track T, slot T-5, 2026-12-28 pm, t-details-k).

Land, framing, sky, cloud belt, forest band and night palette are last night's kilimanjaro.py (its DEM cast, fov 26,
exaggeration 1.3, BELT, midground ridges, moonlit night). Every plant, building, road and person is drawn with
tlib/detail_c_ea.py (East Africa) on top, zoned by height above the plain and sized by the row's metre scale:
montane forest stands under the belt, the Chagga home-garden belt on the forested spur (banana groves, coffee rows
under grevillea, iron-roofed houses and thatched huts with smoke), coffee and banana on the lower savanna foothill,
Moshi town on the plain (low concrete houses with red / rust / grey iron roofs under mango, rain tree, flame tree and
jacaranda, a church tower, power poles, a red-earth road with people in kangas and a boda-boda), umbrella thorns.
Last night's acacia silhouettes, lime-washed boxes, boma and giraffes are not drawn.

Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \\
     --with pyproj python kilimanjaro_c.py app
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
import kilimanjaro as K  # noqa: E402  (land, framing, belt, night)
from tlib import detail_c as D  # noqa: E402
from tlib import detail_c_ea as E  # noqa: E402
from tlib import detail_c_jp as J  # noqa: E402
from tlib import motion  # noqa: E402

PEAK = "kilimanjaro"
LAND = K.LAND
DAY = {k: v for k, v in K.DAY.items() if k not in ("village", "cult")}
NIGHT = dict({k: v for k, v in K.NIGHT.items() if k not in ("village", "cult")}, lights=None)
LIT = 1                      # sun az 165 behind the viewer's right (view to the north): items lit from the right


def _heath(style, img, sc, lab):
    if "heath" not in style:
        return img
    col, amt = style["heath"]
    a = np.asarray(img).astype(np.float32)
    h = np.nan_to_num(sc.h, nan=-1)
    m = ((lab >= 1) & (lab < T.SKY0) & (lab != T.WATER_L) & ((lab - 1) // (3 * T.NH) == T.GRASS)
         & (h > 2600) & (h < 3700))
    a[m] = a[m] * (1 - amt) + np.array(col, np.float32) * amt
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def crests(W, H):
    """The two foothill crests of kilimanjaro.midground (without their crown tips)."""
    xs = np.arange(W, dtype=np.float64)
    out = []
    for (yf, amp, ph, seed, tilt, fall) in K.RIDGE_GEO:
        c = H * yf + H * tilt * (xs / W - 0.5) + H * amp * (np.sin(xs / W * 3.1 + ph) + 0.45 * np.sin(xs / W * 8.3 + ph * 1.7))
        if fall:
            a, b = fall
            t = np.clip((xs / W - a) / (b - a), 0, 1)
            c = c + H * 0.2 * t * t * (3 - 2 * t)
        out.append(c)
    return out


def extras(style):
    night = style is NIGHT
    hour = "h21.00" if night else "h12.00"
    base_on = K._base_extras(style)
    base_off = K._base_extras(dict(style, cloud_belt=False))

    def fn(img, sc, lab, ss):
        t0 = time.time()
        W, H = img.size
        save_ac = K.acacia
        K.acacia = lambda *a, **k: None              # last night's silhouette acacias are replaced below
        try:
            img = _heath(style, img, sc, lab)
            a = base_on(img.copy(), sc, lab, ss)
            b = base_off(img.copy(), sc, lab, ss)
        finally:
            K.acacia = save_ac
        mo = motion.Motion(PEAK, hour)
        img = motion.mark_diff(mo, "cloud-belt", a, b, dict(kind="puff", period_s=7.2), depth="hero", inks=style["cloud"])
        inks = D.Inks(night=night, haze=tuple(style["haze"]))
        arr = np.asarray(img)

        def g(x, y):
            return tuple(int(v) for v in arr[int(np.clip(y + 3, 0, H - 1)), int(np.clip(x, 0, W - 1))])

        c1, c2 = crests(W, H)
        rng = np.random.default_rng(1228)
        far, mid, bld, near, smokes, lamps = [], [], [], [], [], []

        # ---- 1. montane forest under the belt: stands with gaps where the spur's crest falls away (right) ----
        f_top = lambda x: H * 0.705 + H * 0.006 * math.sin(x / W * 9.1 + 0.4)
        x = -20.0
        while x < W:
            w = W * rng.uniform(0.04, 0.11)
            xm = int(np.clip(x + w / 2, 0, W - 1))
            if c1[xm] - f_top(xm) > H * 0.02:
                h = H * 0.016
                far.append(lambda dr, x0=x, x1=x + w, h=h, s=int(x): E.montane_stand(
                    dr, x0, x1, lambda q: f_top(q) + h * 0.3,
                    min(f_top(x0) + H * 0.075, c1[int(np.clip(x1, 0, W - 1))] - h * 0.3, c1[int(np.clip(x0, 0, W - 1))] - h * 0.3), h,
                    inks, np.random.default_rng(s), LIT, 0.25))
            x += w + W * rng.choice([0.008, 0.02, 0.035])

        # ---- 2. the Chagga home-garden belt on the forested spur (ridge 1): bananas, coffee, homesteads ---
        def spur_rows(crest, y_lo_fn, scale0, scale1, seed, dens, items):
            r = np.random.default_rng(seed)
            for xi in range(0, W, 6):
                pass
            x = 10.0
            while x < W - 10:
                xi = int(x)
                top = crest[xi] + H * 0.012
                bot = y_lo_fn(xi)
                if bot - top < H * 0.015:
                    x += W * 0.03
                    continue
                f = r.uniform(0.1, 0.9)
                y = top + (bot - top) * f
                k = scale0 + (scale1 - scale0) * f
                kind = r.choice(["grove", "grove", "coffee", "home", "grev", "gap"], p=[0.3, 0.12, 0.22, 0.16, 0.08, 0.12])
                s = int(x * 3 + y)
                if kind == "grove":
                    ww = k * r.uniform(2.5, 5.0)
                    items.append((y, lambda dr, x=x, y=y, ww=ww, k=k, s=s: E.banana_grove(
                        dr, x - ww / 2, x + ww / 2, lambda q: y, k * 1.6, inks, np.random.default_rng(s), LIT, 0.1, 0.6)))
                elif kind == "coffee":
                    for j in range(int(r.integers(2, 4))):
                        yy = y + j * k * 0.32
                        ww = k * r.uniform(2.5, 4.5)
                        items.append((yy, lambda dr, x=x + j * k * 0.3, yy=yy, ww=ww, k=k, s=s + j: E.coffee_row(
                            dr, x - ww / 2, x + ww / 2, yy, k * 0.6, inks, np.random.default_rng(s), LIT, 0.05, g(x, yy))))
                elif kind == "home":
                    hk = "hut" if r.random() < 0.4 else "house"
                    roof = r.choice(["iron_rust", "iron_red", "iron_grey", "iron_rust"])
                    items.append((y, lambda dr, x=x, y=y, k=k, s=s, hk=hk, roof=roof: (
                        E.hut(dr, x, y, k * 0.9, inks, np.random.default_rng(s), LIT, g(x, y)) if hk == "hut" else
                        E.house(dr, x, y, k * 1.2, inks, np.random.default_rng(s), LIT, g(x, y), roof=roof,
                                wall=("wall_ochre" if s % 2 else "mud")))))
                    # bananas wrap the homestead (behind and beside)
                    items.append((y - 1, lambda dr, x=x, y=y, k=k, s=s: E.banana_grove(
                        dr, x - k * 1.6, x + k * 2.2, lambda q: y - k * 0.1, k * 1.25, inks, np.random.default_rng(s + 5), LIT, 0.1, 0.6)))
                    if r.random() < 0.5:
                        smokes.append((x + k * 0.3, y - k * 0.6, k * 1.4))
                elif kind == "grev":
                    items.append((y, lambda dr, x=x, y=y, k=k, s=s: E.grevillea(
                        dr, x, y, k * 4.0, inks, np.random.default_rng(s), LIT, g(x, y), 0.08)))
                x += k * r.uniform(1.6, 3.2) * dens

        spur_rows(c1, lambda xi: min(c2[xi], H * 0.835), 24.0, 40.0, 11, 0.75, mid)
        spur_rows(c2, lambda xi: H * 0.835, 28.0, 44.0, 23, 1.5, mid)

        # ---- 3. Moshi town on the plain (rows y 0.835-0.94): ppm = H * 0.40 * (y/H - 0.815) / 7 ---------------
        def ppm(y):
            return 1.5 * max(0.8, H * 0.40 * (y / H - 0.815) / 7.0)     # poster licence: town drawn 1.5x

        # field strips (maize, cane) between the town clusters, in perspective lanes
        fsv = inks.ramp("savanna")
        fgr = inks.ramp("banana")
        for k, (fx, fy, fw) in enumerate([(0.2, 0.848, 0.08), (0.4, 0.862, 0.07), (0.6, 0.846, 0.06), (0.77, 0.852, 0.07),
                                          (0.95, 0.875, 0.06), (0.05, 0.87, 0.05)]):
            x, y = fx * W, fy * H
            w_, h_ = fw * W, ppm(y) * 2.2
            pts = [(x - w_ / 2, y - h_), (x + w_ / 2, y - h_), (x + w_ / 2 + h_ * 0.6, y), (x - w_ / 2 + h_ * 0.6, y)]
            rp = [fgr[1], fgr[2]] if k % 2 else [fsv[1], fsv[2]]
            bld.append((y - 40, lambda dr, pts=pts, rp=rp, k=k: J.field_strip(dr, pts, rp, np.random.default_rng(k))))

        town = [(0.12, 0.86, 0.07), (0.30, 0.875, 0.09), (0.50, 0.855, 0.06), (0.66, 0.88, 0.1), (0.86, 0.862, 0.07)]
        for ci, (fx, fy, rx) in enumerate(town):
            r = np.random.default_rng(300 + ci)
            # shade trees mostly behind the roofs
            for k in range(int(r.integers(3, 6))):
                x = (fx + r.uniform(-rx, rx)) * W
                y = (fy - r.uniform(0.004, 0.012)) * H
                kind = r.choice(["mango", "raintree", "flame", "jacaranda"], p=[0.35, 0.3, 0.2, 0.15])
                hm = {"mango": 13, "raintree": 16, "flame": 10, "jacaranda": 12}[kind] * r.uniform(0.8, 1.1)
                s = int(x + y)
                bld.append((y, lambda dr, x=x, y=y, hm=hm, kind=kind, s=s: E.shade_tree(
                    dr, x, y, hm * ppm(y), inks, np.random.default_rng(s), LIT, g(x, y), 0.0, kind)))
            nh = int(r.integers(5, 9))
            for k in range(nh):
                x = (fx + r.uniform(-rx, rx)) * W
                y = (fy + r.uniform(-0.006, 0.01)) * H
                pm = ppm(y)
                roof = r.choice(["iron_red", "iron_rust", "iron_rust", "iron_grey", "iron_red"])
                wall = r.choice(["wall_cream", "wall_white", "wall_ochre", "wall_teal", "wall_cream"])
                st = 2 if r.random() < 0.2 else 1
                s = int(x * 7 + y)
                bld.append((y, lambda dr, x=x, y=y, pm=pm, roof=roof, wall=wall, st=st, s=s: E.house(
                    dr, x, y, pm * 7.5, inks, np.random.default_rng(s), LIT, g(x, y), 0.72, roof, wall, st)))
                if night and r.random() < 0.35:
                    lamps.append((x + pm * 3, y - pm * 2.4, pm))
            # a front tree among the houses
            x = (fx + r.uniform(-rx, rx) * 0.6) * W
            y = (fy + 0.014) * H
            kind = r.choice(["mango", "flame", "raintree"])
            bld.append((y, lambda dr, x=x, y=y, kind=kind, s=ci: E.shade_tree(
                dr, x, y, 11 * ppm(y), inks, np.random.default_rng(s + 900), LIT, g(x, y), 0.0, kind)))
        # the church on the middle cluster
        cx, cy = 0.53 * W, 0.868 * H
        bld.append((cy, lambda dr: E.church(dr, cx, cy, 9 * ppm(cy), inks, np.random.default_rng(7), LIT, g(cx, cy))))

        # ---- 4. red-earth road across the plain toward the viewer, poles, people, a boda-boda --------------
        road_pts = []
        for i in range(16):
            u = i / 15
            x = W * (0.40 + 0.5 * u ** 1.3 - 0.95 * u)
            y = H * (0.845 + 0.12 * u ** 1.2)
            road_pts.append((x, y, ppm(y) * 3.2))
        near.append((road_pts[0][1] - 1, lambda dr: E.road(dr, road_pts, inks, np.random.default_rng(3))))
        for i in (3, 6, 9, 12):
            x, y, w = road_pts[i]
            near.append((y - 0.5, lambda dr, x=x + w * 1.4, y=y, i=i: E.power_pole(
                dr, x, y, 9 * ppm(y), inks, np.random.default_rng(i), LIT)))
            if night:
                lamps.append((x + w * 1.4, y - 9 * ppm(y), ppm(y)))
        for k, (i, du, ld) in enumerate([(7, -0.5, True), (8, 0.3, False), (11, -0.2, False), (13, 0.5, True)]):
            x, y, w = road_pts[i]
            near.append((y + 0.6, lambda dr, x=x + du * w, y=y, k=k, ld=ld: E.person(
                dr, x, y, 1.8 * ppm(y) * 1.5, inks, np.random.default_rng(k + 40), LIT, g(x, y), kanga=k, load=ld,
                face=1 if k % 2 else -1)))
        x, y, w = road_pts[10]
        near.append((y + 0.7, lambda dr: E.boda(dr, x + w * 0.1, y, 2.0 * ppm(y) * 1.4, inks, np.random.default_rng(5),
                                               LIT, g(x, y), face=-1)))
        # savanna tufts and grass patches on the plain (graded by row, clumped, not a carpet)
        sv = inks.ramp("savanna")
        for _ in range(28):
            x = rng.uniform(0, W)
            y = H * rng.uniform(0.845, 0.935)
            sz = ppm(y) * rng.uniform(1.0, 2.2)
            if sz < 7:
                continue
            near.append((y - 2, lambda dr, x=x, y=y, sz=sz, s=int(x): [D.tuft(
                dr, x + j * sz * 0.8, y + (j % 2) * 2, sz, sv, np.random.default_rng(s + j), LIT) for j in range(3)]))
        # umbrella thorns: two framing trees on the bank, three on the plain at the row scale
        for fx, fy, hm in [(0.055, 0.985, 9.0), (0.93, 0.99, 8.5), (0.21, 0.905, 7.5), (0.76, 0.915, 8.0), (0.42, 0.895, 7.0)]:
            x, y = fx * W, fy * H
            hh = hm * ppm(min(y, H * 0.94)) * (1.6 if fy > 0.95 else 1.0)
            near.append((y, lambda dr, x=x, y=y, hh=hh, s=int(x): E.acacia(
                dr, x, y, hh, inks, np.random.default_rng(s), LIT, g(x, y - 6), 0.0)))
        # bananas framing the lower right corner, by the near acacia
        near.append((H * 0.975, lambda dr: [E.banana(dr, W * (0.80 + 0.035 * j), H * (0.965 + 0.01 * (j % 2)),
                                                    H * (0.09 + 0.02 * (j % 3)), inks, np.random.default_rng(60 + j), LIT,
                                                    g(W * 0.8, H * 0.96)) for j in range(3)]))

        dr = ImageDraw.Draw(img)
        for _, f in sorted([(0, f) for f in far], key=lambda t: t[0]):
            f(dr)
        for _, f in sorted(mid, key=lambda t: t[0]):
            f(dr)

        def draw_bld(d):
            for _, f in sorted(bld, key=lambda t: t[0]):
                f(d)
        if night:
            base_img = img.copy()
            draw_bld(dr)
            save = D.WINDOW_LIT
            D.WINDOW_LIT = D.nightify(D.DAY["window"])
            draw_bld(ImageDraw.Draw(base_img))
            D.WINDOW_LIT = save
            img = motion.mark_diff(mo, "windows", img, base_img, dict(kind="twinkle", period_s=7, rate=0.15), depth="foreground")
            dr = ImageDraw.Draw(img)
        else:
            draw_bld(dr)
        for _, f in sorted(near, key=lambda t: t[0]):
            f(dr)
        # town lights (night): warm lamp glows on poles and porches
        if night and lamps:
            lay = mo.layer(img)
            ld = ImageDraw.Draw(lay)
            for (x, y, pm) in lamps:
                r = float(np.clip(pm * 0.5, 5.0, 8.0))
                ld.ellipse([x - r * 2.2, y - r * 1.6, x + r * 2.2, y + r * 1.6], fill=(140, 110, 110, 110))
                ld.ellipse([x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6], fill=(255, 214, 140, 255))
            img = mo.mark("town-lights", lay, img, dict(kind="twinkle", period_s=5, rate=0.1), depth="foreground")
        # smoke from homestead hearths (day) and birds
        if not night and smokes:
            lay = mo.layer(img)
            sd = ImageDraw.Draw(lay)
            for (x, y, s) in smokes[:6]:
                E.smoke(sd, x, y, s, inks, np.random.default_rng(int(x)), LIT)
            img = mo.mark("smoke", lay, img, dict(kind="smoke", period_s=8), depth="middle")
        if not night:
            lay = mo.layer(img)
            bd = ImageDraw.Draw(lay)
            D.birds(bd, [(W * 0.30, H * 0.47, 0.9), (W * 0.33, H * 0.455, 0.75), (W * 0.35, H * 0.48, 0.65)], 22,
                    (44, 38, 40, 255))
            img = mo.mark("birds", lay, img, dict(kind="cross", period_s=30, path=[[0.25, 0.47], [0.6, 0.38]]), depth="sky")
        mo.save(T.OUT, scale_to=(1280, 820))
        print(f"    kilimanjaro_c: far {len(far)} mid {len(mid)} town {len(bld)} near {len(near)}, {time.time() - t0:.1f}s")
        return img
    return fn


def main():
    t0 = time.time()
    sc = T.Scene(PEAK, fov=K.FRAME["fov"], exag=K.EXAG, summit_x=0.56, summit_y=0.36, dmax_km=90, d0=40.0)
    sc.cast(2560, 1640)
    os.makedirs(T.OUT, exist_ok=True)
    which = sys.argv[1:] or ["app"]
    if "noon" in which or "app" in which:
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-h12.00-app.png", extras(DAY))
    if "night" in which or "app" in which:
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-h21.00-app.png", extras(NIGHT))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
