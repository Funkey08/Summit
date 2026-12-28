"""Jbel Toubkal from Imlil (High Atlas, Morocco) as a terrain screen print (tlib, STYLE.md).

references/toubkal/notes.md + ref-1..6, references/_culture/notes.md (toubkal): the Mizane valley closing on the
Toubkal massif as a long serrated dark wall, snowed in couloirs and ledges with dark ribs between (late December);
bare sunburnt ochre/rust slopes with grey scree and dark thuriferous junipers / holm oaks as dots; the irrigated
valley floor: terraces held by dry-stone walls (brown stubble + green winter barley), bare walnut groves and bare
Lombardy poplar columns (winter), the wide grey-pink boulder bed of the Mizane; Aroumd's flat-roofed pink-earth
houses stacked in tiers on its spur, the crenellated Kasbah du Toubkal on its knoll above the trees, Imlil's
ochre/pink blocks at the foot; mules with packs, choughs, hearth smoke, the Moroccan flag on the kasbah.

Motion (tlib.motion): mule train cross, choughs cross, hearth smoke, flag flutter (day); window twinkle (night).
Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python toubkal.py [app|noon] [wall]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from geo import elevation_angle, inverse  # noqa: E402
from tlib import forests, grain, kit, landmarks, life, motion, night, palettes as P, sky  # noqa: E402,F401

PEAK = "toubkal"
CULTURE = "moroccan"
SUN = "left"                   # December noon at 31 N: sun low-ish in the south, ahead and slightly left (raked)

FRAME = dict(fov=float(os.environ.get("TB_FOV", 46.0)), exag=float(os.environ.get("TB_EXAG", 1.25)),
             summit_x=0.60, summit_y=float(os.environ.get("TB_SY", 0.292)), dmax_km=25, d0=0.25)

LAND = dict(
    treeline=1880, forest_slope=14, grass_slope=7.0, grass_below=1950,
    snow=dict(line=3440, amp=45, wavelength_m=1300, slope_lo=38, slope_max=60, slope_m_per_deg=26,
              sun_az=180, aspect_m=220, seed=5),
    haze_km=[1.5, 5.0, 12.0], mode=9, min_area=700,
    forest_smooth=dict(k=0.03, thr=0.5),
    tone_smooth=dict(k=0.02, mats=[T.ROCK, T.GRASS]),
    shade_clean=dict(area=0.006, lit_area=0.002),
)
MATS = dict(snow="snow", rock="rock_volcanic", forest="forest_acacia", grass="moor")

OCHRE = [(128, 84, 60), (184, 128, 82), (222, 174, 118)]           # sunburnt ochre/rust slopes
TERRACE = [(104, 82, 58), (140, 112, 76), (170, 142, 96)]          # winter stubble terraces


def day_style(tod="noon"):
    pal = P.style_pal(tod, **MATS)
    pal["rock"] = list(OCHRE)
    pal["grass"] = list(TERRACE)
    pal["forest"] = [(58, 66, 44), (82, 88, 58), (110, 112, 74)]   # holm oak / walnut ground
    return dict(
        sun_az=215, sun_alt=30, tone_edges=[0.48, 0.80],
        sky_grad=[(226, 222, 206), (172, 200, 226), (90, 142, 208), (40, 86, 176)], sky_stops=[0, 0.08, 0.40, 1],
        sky=[(226, 222, 206)] * 8, haze=(176, 178, 196), haze_amt=[0.0, 0.12, 0.3, 0.46], snow_haze=0.1,
        pal=pal, water=P.RAMPS[tod]["water_lake"][1], water_mix=0.42, water_dark=0.94, ripple=(240, 240, 230), tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=80, moon=(0.0, 20.0, 10.0), moon_xy=(0.86, 0.12)),
                  moon_light=False, tod="night")

JUNIPER = [(52, 60, 40), (74, 84, 52), (100, 106, 66)]
WALNUT_BARE = [(76, 64, 58), (100, 86, 76), (126, 110, 96)]      # bare winter crowns read as grey-violet domes
POPLAR_BARE = [(140, 122, 100), (176, 158, 128), (206, 190, 156)]
BARLEY = [(84, 118, 54), (112, 146, 66), (140, 170, 84)]
BED = [(150, 136, 132), (186, 172, 164), (214, 202, 192)]          # grey-pink boulder bed
PISE = ["#b8785a", "#c88a64", "#a86c52", "#c89a78"]                # pink-brown earth


def nightify(c):
    return P.mix((int(c[0] * 0.30), int(c[1] * 0.30), int(c[2] * 0.42) + 18), (40, 40, 92), 0.35)


def px_m(sc, d):
    return math.degrees(1.0 / d) * sc.ppy


def geo_px(sc, lat, lon):
    az, d = inverse(sc.view["lat"], sc.view["lon"], lat, lon)
    az, d = float(az), float(d)
    h = float(sc.D(np.array([lat]), np.array([lon]))[0])
    x = sc.W / 2 + ((az - sc.az_c + 180) % 360 - 180) * sc.ppx
    return x, sc.hy - float(elevation_angle(h, d, sc.h0)) * sc.ppy, d


def surface_y(land, x, y_hint, W):
    """First land row at or below y_hint in column x (seat things on the visible ground)."""
    x = int(min(W - 1, max(0, x)))
    col = land[:, x]
    ys = np.nonzero(col[int(max(0, y_hint)):])[0]
    return float(y_hint + ys[0]) if len(ys) else float(y_hint)


def mule(dr, x, yb, h, body, pack, face=1):
    w = h * 1.25
    dr.rectangle([x - w / 2, yb - h * 0.72, x + w / 2, yb - h * 0.38], fill=body)
    for lx in (x - w * 0.42, x - w * 0.22, x + w * 0.24, x + w * 0.42):
        dr.rectangle([lx - h * 0.05, yb - h * 0.4, lx + h * 0.05, yb], fill=body)
    hx = x + face * w * 0.5
    dr.polygon([(hx, yb - h * 0.70), (hx + face * h * 0.38, yb - h * 0.95), (hx + face * h * 0.48, yb - h * 0.82),
                (hx + face * h * 0.1, yb - h * 0.52)], fill=body)
    dr.rectangle([x - w * 0.32, yb - h * 0.98, x + w * 0.28, yb - h * 0.62], fill=pack)


def extras(style, mo):
    tod = style.get("tod", "noon")
    nt = tod == "night"

    def tr(r):
        return [nightify(c) for c in r] if nt else r

    def pise_inks(hexc):
        d = dict(P.culture_inks(CULTURE, tod))
        w = P.ramp(hexc, 3, 0.12, 0.08)
        d["wall"] = [nightify(c) for c in w] if nt else w
        return d

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        rng = np.random.default_rng(11)
        a = np.asarray(img).copy()
        land = (lab < T.SKY0) & (lab != T.WATER_L)
        dist = np.nan_to_num(sc.dist, nan=1e9)
        hh = np.nan_to_num(sc.h, nan=1e9)
        sl = np.nan_to_num(sc.slope, nan=90)
        # (a) the Mizane boulder bed: lowest ground of each row within 3 km, widening toward the viewer
        near = land & (dist < 3200)
        rows = np.nonzero(near.any(axis=1))[0]
        bed = np.zeros_like(land)
        for y in rows:
            xs = np.nonzero(near[y])[0]
            hrow = hh[y, xs]
            m = hrow.min()
            tol = 3.0
            dr_ = dist[y, xs]
            bed[y, xs[(hrow < m + tol) & (hrow < 1750.0 + 0.075 * dr_ + 3.0)]] = True
        from scipy import ndimage
        bed = ndimage.binary_opening(bed, iterations=int(2 * s)) & land
        lb = ndimage.label(bed)[0]
        if lb.max():
            sizes = ndimage.sum(bed, lb, range(1, lb.max() + 1))
            bed = np.isin(lb, 1 + np.nonzero(sizes > 400 * s * s)[0])
        a[bed] = tr(BED)[1]
        edge = bed & ~np.roll(bed, -int(4 * s), axis=0)
        # (b) terraces on the gentle valley ground near the floor: green winter barley strips among stubble,
        # dry-stone wall lines (2 px) along contours
        ter = land & (hh < 2050) & (sl < 22) & (dist < 1900) & ~bed
        wall_c = np.array(tr([(196, 170, 132)])[0], np.uint8)
        hq = np.floor(hh / 9.0)
        step = (hq != np.roll(hq, 1, axis=0)) & ter & (hq % 2 == 0)
        stepw = step | np.roll(step, 1, axis=0) | np.roll(step, 2, axis=0) | np.roll(step, 3, axis=0)
        bar = ter & (((np.floor(hh / 7.0) * 7 + np.floor(np.nan_to_num(sc.lon, nan=0) * 4000)) % 5) < 1)
        bar = ndimage.binary_closing(ndimage.binary_opening(bar, iterations=int(2 * s)), iterations=int(s)) & ter
        a[bar] = tr(BARLEY)[1]
        a[stepw & ter & (dist < 900)] = wall_c          # stone-wall lines only where >= 2 app px apart
        from PIL import Image
        img = Image.fromarray(a)
        dr = ImageDraw.Draw(img)
        # (c) junipers / holm oaks as dark dots on the ochre slopes (middle band clusters), seated on their ground
        ys, xs = np.nonzero(land & (dist > 900) & (dist < 5200) & (hh > 1950) & (hh < 2900) & (sl < 42) & ~bed)
        if len(xs):
            idx = rng.choice(len(xs), size=min(260, len(xs)), replace=False)
            pts = sorted(((xs[i], ys[i], dist[ys[i], xs[i]]) for i in idx), key=lambda t: -t[2])
            for x, y, d in pts:
                n2 = math.sin(x / (55 * s)) + math.sin(y / (31 * s) + x / (90 * s))
                if n2 < 0.3:                                       # clustered, not an even sprinkle
                    continue
                th = max(6 * s, 8.0 * px_m(sc, d) * 2.0)
                forests.tree(dr, x, y + 1, th, "broadleaf", tr(JUNIPER), sun=SUN, rng=rng, s=s)
        # (d) Aroumd: pink-earth flat-roofed houses stacked in tiers up its spur (~1.8 km)
        lit = []
        ax, ay, ad = geo_px(sc, 31.1247, -7.9120)
        hp = 9.0 * px_m(sc, ad) * 1.4
        for t in range(6):
            yb = ay + (2 - t) * hp * 0.62
            w = (220 - 22 * t) * s
            x0 = ax - w / 2 + rng.uniform(-10, 10) * s
            gy = surface_y(land, x0 + w / 2, yb - 2 * hp, W)
            yb = max(yb, gy + hp * 0.5)
            lit += kit.town_band(img, x0, x0 + w, lambda _x, _y=yb: _y, hp, pise_inks(PISE[t % len(PISE)]), sun=SUN,
                                 night=nt, lit=0.6, seed=40 + t, blocks=(4, 9))
        # (e) valley floor groves: bare walnuts (grey-violet domes) and bare poplar columns along the river
        dr = ImageDraw.Draw(img)
        by, bx = np.nonzero(bed & (dist < 2200) & (dist > 300))
        if len(bx):
            idx = rng.choice(len(bx), size=min(55, len(bx)), replace=False)
            pts = sorted(((bx[i], by[i], dist[by[i], bx[i]]) for i in idx), key=lambda t: -t[2])
            for x, y, d in pts:
                side = 1 if rng.random() < 0.5 else -1
                xx = x + side * rng.uniform(12, 40) * s
                yy = surface_y(land, xx, y - 6 * s, W)
                if rng.random() < 0.45:
                    th = 25.0 * px_m(sc, d) * 1.2
                    forests.tree(dr, xx, yy + 1, th, "cypress", tr(POPLAR_BARE), sun=SUN, rng=rng, s=s)
                else:
                    th = 14.0 * px_m(sc, d) * 1.1
                    forests.tree(dr, xx, yy + 1, th, "broadleaf", tr(WALNUT_BARE), sun=SUN, rng=rng, s=s)
        # (f) Kasbah du Toubkal on its knoll above the trees (~0.7 km) with the Moroccan flag
        kx, ky, kd = geo_px(sc, 31.1352, -7.9189)
        ky = surface_y(land, kx, ky - 30 * s, W)
        kw = 34.0 * px_m(sc, kd) * 1.25
        lit += landmarks.kasbah(img, kx, ky + 2 * s, kw, pise_inks("#b47a56"), sun=SUN, night=nt, lit=0.8) or []
        # (g) Imlil at the foot: a few ochre/pink blocks in two clusters, trees between
        foot = lambda x: H * (0.975 - 0.012 * math.sin(x / W * 5.0))     # noqa: E731
        tb = lambda x: H * (0.905 - 0.01 * math.sin(x / W * 5.0))       # noqa: E731  Imlil's tier line
        dr = ImageDraw.Draw(img)
        dr.polygon([(0, H)] + [(x, foot(x)) for x in np.linspace(0, W, 40)] + [(W, H)], fill=tr(TERRACE)[0])
        for x0, x1, sd in ((0.02, 0.20, 3), (0.875, 0.995, 4)):
            for i in range(2):
                yb = tb((x0 + x1) / 2 * W) - i * 22 * s
                lit += kit.town_band(img, (x0 + 0.02 * i) * W, (x1 - 0.03 * i) * W, lambda _x, _y=yb: _y, 20 * s,
                                     pise_inks(PISE[(sd + i) % len(PISE)]), sun=SUN, night=nt, lit=0.7,
                                     seed=sd * 10 + i, blocks=(14, 30))
        dr = ImageDraw.Draw(img)
        for fx in (0.23, 0.26, 0.76, 0.985):
            forests.tree(dr, fx * W, foot(fx * W) + 4 * s, 120 * s, "cypress", tr(POPLAR_BARE), sun=SUN, rng=rng, s=s)
        # (h) life
        if not nt:
            lay = mo.layer(img)
            for i, fx in enumerate((0.40, 0.43, 0.465)):
                mule(ImageDraw.Draw(lay), fx * W, tb(fx * W) + 2 * s, 15 * s, (92, 72, 60),
                     [(196, 60, 52), (60, 110, 150), (220, 170, 70)][i])
            life.person(lay, 0.49 * W, tb(0.49 * W) + 2 * s, 20 * s, (226, 214, 190))
            img = mo.mark("mule-train", lay, img, dict(kind="cross", period_s=72, path=[[0.40, 0.905], [0.56, 0.90]]),
                          depth="foreground")
            lay = mo.layer(img)
            for bx_, by_, bs in ((0.78, 0.13, 18), (0.83, 0.10, 14), (0.74, 0.16, 12)):
                life.bird(lay, bx_ * W, by_ * H, bs * s, (24, 22, 26))
            img = mo.mark("choughs", lay, img, dict(kind="cross", period_s=36, path=[[0.72, 0.16], [0.92, 0.10]]),
                          depth="sky")
            lay = mo.layer(img)
            life.smoke(lay, 0.12 * W, tb(0.12 * W) - 40 * s, 60 * s, (226, 222, 214), seed=3)
            img = mo.mark("hearth-smoke", lay, img, dict(kind="smoke", period_s=7.2), depth="land")
        lay = mo.layer(img)
        life.flag(lay, kx + kw * 0.38, ky - kw * 0.62, 14 * s, [(193, 39, 45)] if not nt else [(90, 30, 50)])
        img = mo.mark("flag", lay, img, dict(kind="flutter", period_s=1.8), depth="land")
        if nt:
            night.glows(img, lit)
        return img
    return f


class NearFlat:
    """Poster licence (matterhorn.NearFlat): the steep valley sides near Imlil lowered toward the valley floor so
    they frame the massif instead of filling the upper left (ref-1: the side slopes rise to about mid-frame).
    Height above `base` scaled by k inside d1 m of the eye, back to true at d2 m; the massif is untouched."""

    def __init__(self, D, lat0, lon0, base, k=0.45, d1=1500.0, d2=4500.0):
        self.D, self.lat0, self.lon0, self.base = D, lat0, lon0, base
        self.k, self.d1, self.d2 = k, d1, d2
        self.lifts = D.lifts
        self.coslat = math.cos(math.radians(lat0))

    def __call__(self, la, lo):
        h = self.D(la, lo)
        dy = (np.asarray(la) - self.lat0) * 111195.0
        dx = (np.asarray(lo) - self.lon0) * 111195.0 * self.coslat
        d = np.hypot(dx, dy)
        t = np.clip((d - self.d1) / (self.d2 - self.d1), 0.0, 1.0)
        f = self.k + (1.0 - self.k) * (t * t * (3 - 2 * t))
        above = np.maximum(h - self.base, 0.0)
        return h - above * (1.0 - f)


def scene():
    sc = T.Scene(PEAK, **FRAME)
    sc.D = NearFlat(sc.D, sc.view["lat"], sc.view["lon"], 1760.0,
                    k=float(os.environ.get("TB_K", 0.3)), d1=2500.0, d2=6500.0)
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
