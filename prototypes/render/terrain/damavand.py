"""Damavand from the south shore of the Lar reservoir (Alborz, Iran) as a terrain screen print (tlib, STYLE.md).

references/damavand/notes.md + ref-1..6, references/_culture/notes.md (damavand): the lone, nearly symmetrical
stratovolcano far above the brown-green Alborz ridges, warm reddish-brown / purple-grey lava with radial snow
streaks in early summer (white to ~4,000 m, long gully streaks lower); the turquoise-milky Lar reservoir with its
pale drawdown ("bathtub") ring; green June steppe of the Lar plain, no trees anywhere; nomads' long low black
goat-hair tents (siah chador), flocks of sheep and goats, a shepherd; Astragalus thorn cushions, red poppies and
purple Acantholimon on the near rise; rusty volcanic boulders; lammergeier / choughs; a cap-cloud wisp on the cone.

Motion (tlib.motion): flock drift, shepherd walk, cap-cloud wisp drift, birds cross (day); tent-fire flicker (night).
Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \\
     --with pyproj python damavand.py [app|noon] [wall]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import grain, life, motion, night, palettes as P, sky, water  # noqa: E402,F401

PEAK = "damavand"
CULTURE = "middle_eastern"
SUN = "right"                  # June morning-to-noon sun from the south-east: rakes the cone from the right

FRAME = dict(fov=float(os.environ.get("DV_FOV", 42.0)), exag=float(os.environ.get("DV_EXAG", 1.25)),
             summit_x=0.60, summit_y=float(os.environ.get("DV_SY", 0.25)), dmax_km=45, d0=0.1)

LAND = dict(
    treeline=1500, forest_slope=90, grass_slope=24.0, grass_below=3600,
    snow=dict(line=float(os.environ.get("DV_SNOW", 4050)), amp=float(os.environ.get("DV_AMP", 120)),
              wavelength_m=1400, slope_lo=38, slope_max=62, slope_m_per_deg=20, sun_az=200, aspect_m=160, seed=int(os.environ.get("DV_SEED", 18))),
    haze_km=[2.0, 7.0, 16.0], lake_tol=1.2, lake_max_m=8000, mode=9, min_area=900,
    tone_smooth=dict(k=float(os.environ.get("DV_TS", 0.05)), mats=[T.ROCK, T.GRASS]),
    shade_clean=dict(area=0.01, lit_area=0.004),
)
MATS = dict(snow="snow", rock="rock_volcanic", forest="meadow_alpine", grass="meadow_alpine")

LAVA = [(104, 70, 66), (146, 100, 86), (188, 140, 116)]            # warm reddish-brown / purple-grey trachyandesite
STEPPE = [(92, 112, 60), (126, 146, 74), (166, 176, 98)]           # June steppe, green going gold on the ridges
SHORE = [(170, 156, 128), (206, 194, 164), (230, 222, 196)]        # pale drawdown sediment
CUSHION = [(86, 100, 58), (122, 136, 76), (160, 168, 98)]          # Astragalus thorn cushions
TENT = [(30, 26, 28), (52, 46, 48), (78, 70, 70)]                  # black goat-hair cloth
WOOL = [(206, 198, 180), (232, 226, 210)]
GOAT = [(46, 38, 36), (96, 72, 54)]


def day_style(tod="noon"):
    pal = P.style_pal(tod, **MATS)
    pal["rock"] = list(LAVA)
    pal["grass"] = list(STEPPE)
    pal["forest"] = list(STEPPE)
    return dict(
        sun_az=150, sun_alt=58, tone_edges=[0.50, 0.82],
        sky_grad=[(232, 230, 214), (178, 208, 232), (96, 150, 214), (44, 92, 184)], sky_stops=[0, 0.08, 0.42, 1],
        sky=[(232, 230, 214)] * 8, haze=(176, 186, 206), haze_amt=[0.0, 0.14, 0.32, 0.46], snow_haze=0.08,
        pal=pal, water=(64, 176, 178), water_mix=0.55, water_dark=0.96, ripple=(226, 246, 240), tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=90, moon=(0.0, 20.0, 10.0), moon_xy=(0.84, 0.13)),
                  moon_light=False, tod="night")


def nightify(c):
    return P.mix((int(c[0] * 0.30), int(c[1] * 0.30), int(c[2] * 0.42) + 18), (40, 40, 92), 0.35)


def px_m(sc, d):
    return math.degrees(1.0 / d) * sc.ppy


def surface_y(land, x, y_hint, W):
    x = int(min(W - 1, max(0, x)))
    col = land[:, x]
    ys = np.nonzero(col[int(max(0, y_hint)):])[0]
    return float(y_hint + ys[0]) if len(ys) else float(y_hint)


def tent(dr, x, yb, w, inks, lit_side=1, door=None):
    """Siah chador: long, low, flat-topped black goat-hair tent with a slightly sagging ridge and guy poles."""
    h = w * 0.24
    pts = [(x - w / 2, yb), (x - w * 0.44, yb - h * 0.8), (x - w * 0.2, yb - h), (x, yb - h * 0.9),
           (x + w * 0.2, yb - h), (x + w * 0.44, yb - h * 0.8), (x + w / 2, yb)]
    dr.polygon(pts, fill=inks[1])
    half = [(x, yb - h * 0.9), (x + lit_side * w * 0.2, yb - h), (x + lit_side * w * 0.44, yb - h * 0.8),
            (x + lit_side * w / 2, yb), (x, yb)]
    dr.polygon(half, fill=inks[2])
    dr.rectangle([x - w / 2, yb - max(1.0, h * 0.18), x + w / 2, yb], fill=inks[0])   # open front, dark inside
    if door is not None:
        dr.rectangle([x - w * 0.08, yb - h * 0.55, x + w * 0.08, yb], fill=door)


def cushion(dr, x, yb, w, inks, lit_side=1):
    h = w * 0.5
    dr.ellipse([x - w / 2, yb - h, x + w / 2, yb + h * 0.25], fill=inks[1])
    o = lit_side * w * 0.12
    dr.ellipse([x - w * 0.3 + o, yb - h * 0.95, x + w * 0.3 + o, yb - h * 0.3], fill=inks[2])
    dr.rectangle([x - w / 2, yb, x + w / 2, yb + h * 0.3], fill=inks[0])


def extras(style, mo):
    tod = style.get("tod", "noon")
    nt = tod == "night"

    def tr(r):
        return [nightify(c) for c in r] if nt else list(r)

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        rng = np.random.default_rng(23)
        a = np.asarray(img).copy()
        land = (lab < T.SKY0) & (lab != T.WATER_L)
        wat = lab == T.WATER_L
        dist = np.nan_to_num(sc.dist, nan=1e9)
        hh = np.nan_to_num(sc.h, nan=1e9)
        from scipy import ndimage
        # (a) the drawdown ring: land within a few metres above the water, close to the reservoir
        lake = sc.lake if sc.lake is not None else 2488.0
        # (0) repaint (half_dome.recompose idea): the DEM's green/brown patchwork on the plain and the cone's
        # lower flanks read as camouflage; vote light/shade per distance zone over ~5% of the width into 3 tones
        # of ONE family per zone (steppe below a wavy altitude line, warm lava above), hazed with distance.
        lum = a[..., :3].astype(np.float32) @ np.array([0.3, 0.55, 0.15], np.float32)
        snowy = a[..., :3].min(axis=2) > (150 if nt else 196)
        bare = land & ~snowy
        zone = np.digitize(dist, [4000.0, 11000.0])
        k = max(5, int(float(os.environ.get("DV_KX", 0.08)) * W))     # wide along x, short in y: strata, not ovals
        ky = max(3, int(float(os.environ.get("DV_KY", 0.012)) * W))
        tone = np.zeros(lum.shape, np.float32)
        for z in range(3):
            m = (bare & (zone == z)).astype(np.float32)
            if m.sum() == 0:
                continue
            num = ndimage.uniform_filter(lum * m, (ky, k))
            den = ndimage.uniform_filter(m, (ky, k))
            v = num / np.maximum(den, 1e-3)
            tone[zone == z] = v[zone == z]
        xs_ = np.arange(W)[None, :] / W
        hline = 3350.0 + 180.0 * np.sin(xs_ * 17.0 + 0.7) + 90.0 * np.sin(xs_ * 41.0)
        lava = bare & (hh > hline)
        haze = np.array(style["haze"], np.float32)
        for z, hz in ((0, 0.0), (1, 0.16), (2, 0.30)):
            mz = bare & (zone == z)
            if not mz.any():
                continue
            q = np.quantile(tone[mz], [0.33, 0.7])
            t3 = np.digitize(tone, q)
            for fam, sel in ((LAVA, lava), (STEPPE, ~lava)):
                ink = np.array(tr(fam), np.float32)
                if z in (0, 1):                              # plain + hills: soft shade (dark pools read as lakes)
                    ink = np.stack([ink[0] * 0.45 + ink[1] * 0.55, ink[1], ink[2]])
                for ti in range(3):
                    mm = mz & sel & (t3 == ti)
                    a[mm, :3] = (ink[ti] * (1 - hz) + haze * hz).astype(np.uint8)
        land2 = land.copy()
        del land2
        near_w = ndimage.binary_dilation(wat, iterations=int(40 * s))
        xx_ = np.arange(W)[None, :]
        wob = 0.5 + 0.5 * np.sin(xx_ / (97.0 * s) + 1.3) * np.sin(xx_ / (41.0 * s) + 0.4)   # bays and headlands
        ring = land & (hh < lake + 2.0 + 9.0 * wob) & (dist < 9000) & near_w
        ring = ndimage.binary_opening(ring, iterations=int(s)) & land
        a[ring] = tr(SHORE)[1]
        top = ring & ~np.roll(ring, int(2 * s), axis=0)                      # high-water line: a lighter lip
        a[top & land] = tr(SHORE)[2]
        img = Image.fromarray(a)
        wl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        water.waterline(wl, wat, tr([(226, 246, 240)])[0], tr([(40, 120, 124)])[0], seed=5, dark=True)
        img.paste(wl, (0, 0), wl)
        dr = ImageDraw.Draw(img)
        lit = []
        # (b) nomad camps on the far meadow beyond the lake: black tents 2-5 km, sized by distance (x1.5 licence)
        camp = land & ~ring & (dist > 1800) & (dist < 5500) & (hh < lake + 160) & (np.nan_to_num(sc.slope, nan=90) < 10)
        ys, xs = np.nonzero(camp)
        flock_pts = []
        if len(xs):
            pick = []
            for _ in range(400):
                i = int(rng.integers(len(xs)))
                x, y = xs[i], ys[i]
                if 0.06 * W < x < 0.94 * W and all(abs(x - px_) > 150 * s for px_, _, _ in pick):
                    pick.append((x, y, dist[y, x]))
                if len(pick) >= 4:
                    break
            for x, y, d in sorted(pick, key=lambda t: -t[2]):
                yb = surface_y(land, x, y - 4 * s, W)
                for k in range(2 if rng.random() < 0.6 else 1):
                    w = 9.0 * px_m(sc, d) * 3.0 * (0.8 + 0.3 * k)          # x3 poster licence (people-size)
                    tx = x + k * w * 1.4
                    tent(dr, tx, yb + k * 2 * s, max(w, 9 * s), tr(TENT), lit_side=1)
                    if nt:
                        lit.append((tx - 1.5 * s, yb - 3 * s, tx + 1.5 * s, yb))
                flock_pts.append((x + 40 * s, yb + 6 * s, d))
        # (c) grazing flocks on the meadow: loose clusters of white sheep and black goats
        if not nt:
            lay = mo.layer(img)
            ld = ImageDraw.Draw(lay)
            for (fx, fy, d) in flock_pts[:2]:
                hs = max(3.0 * s, 0.7 * px_m(sc, d) * 3.0)
                for j in range(14):
                    xx = fx + rng.normal(0, 26 * s)
                    yy = surface_y(land, xx, fy + rng.normal(0, 4 * s) - 6 * s, W) + hs * 0.2
                    if rng.random() < 0.7:
                        life.sheep(lay, xx, yy, hs, WOOL[j % 2], (60, 52, 50), face=1 if j % 3 else -1)
                    else:
                        life.sheep(lay, xx, yy, hs, GOAT[0], GOAT[1], face=-1)
            img = mo.mark("flock", lay, img, dict(kind="sway", period_s=40, amplitude_px=6), depth="land")
            dr = ImageDraw.Draw(img)
        # (d) the near steppe rise on our shore: a calm foot bank with cushions, poppies, boulders, a shepherd
        foot = lambda x: H * (0.905 - 0.022 * math.sin(x / W * 3.4 + 0.6) - 0.012 * math.sin(x / W * 9.0))  # noqa: E731
        dr.polygon([(0, H)] + [(x, foot(x)) for x in np.linspace(0, W, 60)] + [(W, H)], fill=tr(STEPPE)[0])
        lip = [(x, foot(x)) for x in np.linspace(0, W, 60)]
        dr.line(lip, fill=tr(STEPPE)[1], width=int(3 * s))
        # boulders (rusty volcanic and grey limestone), half sunk, lit on the sun side
        for bx, bw in ((0.07, 46), (0.13, 22), (0.31, 30), (0.83, 58), (0.91, 26)):
            x = bx * W
            yb = foot(x) + 26 * s
            w = bw * s
            ink = tr(LAVA if bx < 0.5 else [(110, 104, 98), (150, 144, 134), (186, 180, 168)])
            dr.polygon([(x - w / 2, yb), (x - w * 0.38, yb - w * 0.5), (x - w * 0.05, yb - w * 0.62),
                        (x + w * 0.36, yb - w * 0.45), (x + w / 2, yb)], fill=ink[1])
            dr.polygon([(x - w * 0.05, yb - w * 0.62), (x + w * 0.36, yb - w * 0.45), (x + w / 2, yb),
                        (x + w * 0.05, yb)], fill=ink[2])
        # thorn cushions in loose drifts, bigger toward the frame foot
        cush = tr(CUSHION)
        for i in range(70):
            x = rng.uniform(0, W)
            if 0.40 * W < x < 0.62 * W and rng.random() < 0.6:
                continue                                        # keep the middle of the foot calm for the plan line
            v = rng.random()
            yb = foot(x) + (8 + v * 70) * s
            cushion(dr, x, yb, (10 + v * 26) * s, cush, lit_side=1)
        # poppies and purple Acantholimon in drifts on the left and right of the rise (June)
        if not nt:
            for cx, cw, col in ((0.16, 0.14, (206, 44, 40)), (0.78, 0.12, (206, 44, 40)), (0.27, 0.07, (150, 92, 170))):
                for i in range(90):
                    x = rng.normal(cx, cw / 2.5) * W
                    v = rng.random()
                    yb = foot(x) + (6 + v * 60) * s
                    r = (1.6 + v * 2.2) * s
                    dr.ellipse([x - r, yb - r, x + r, yb + r * 0.7], fill=col)
        # (e) shepherd with a crook (moves slowly; own layer)
        if not nt:
            lay = mo.layer(img)
            x = 0.70 * W
            yb = foot(x) + 18 * s
            life.person(lay, x, yb, 46 * s, (60, 70, 96), legs=(52, 44, 40), face=-1)
            ImageDraw.Draw(lay).line([(x - 12 * s, yb), (x - 14 * s, yb - 52 * s)], fill=(92, 70, 50), width=int(2 * s))
            img = mo.mark("shepherd", lay, img, dict(kind="cross", period_s=120, path=[[0.70, 0.93], [0.64, 0.93]]),
                          depth="foreground")
            # cap-cloud wisp drifting off the cone's lee side (ref-3)
            lay = mo.layer(img)
            sx = sc.summit_x * W
            sky.wisps(lay, sx + 30 * s, sx + 330 * s, sc.summit_y * H + 34 * s, [(230, 232, 236), (250, 250, 252)],
                      n=2, length=(150, 260), thick=(6, 10), slope=-0.02, seed=4, sun=SUN)
            img = mo.mark("cap-wisp", lay, img, dict(kind="puff", period_s=90, path=dict(dx=0.02)), depth="sky")
            lay = mo.layer(img)
            for bx_, by_, bs in ((0.84, 0.18, 22), (0.88, 0.22, 15)):
                life.bird(lay, bx_ * W, by_ * H, bs * s, (34, 30, 32))
            img = mo.mark("lammergeier", lay, img, dict(kind="cross", period_s=40, path=[[0.80, 0.20], [0.95, 0.14]]),
                          depth="sky")
        if nt:
            lay = mo.layer(img)
            night.glows(lay, lit, k=2.4)
            img = mo.mark("tent-fires", lay, img, dict(kind="twinkle", period_s=3.0), depth="land")
        return img
    return f


def scene():
    """Poster licence (toubkal/matterhorn NearFlat): the Alborz ridges across the lake (within ~4-9 km) lowered
    toward the lake so they frame the cone's foot instead of walling off the left half (ref-1/ref-2)."""
    from toubkal import NearFlat
    sc = T.Scene(PEAK, **FRAME)
    sc.D = NearFlat(sc.D, sc.view["lat"], sc.view["lon"], 2500.0,
                    k=float(os.environ.get("DV_K", 0.5)), d1=float(os.environ.get("DV_D1", 5000)),
                    d2=float(os.environ.get("DV_D2", 10000)))
    return sc


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    shots = [("h12.00", DAY), ("h21.00", NIGHT)]
    if "noon" in which:
        shots, which = shots[:1], which + ["app"]
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            if mo.items:
                mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAY, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAY, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
