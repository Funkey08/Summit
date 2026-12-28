"""Volcán Villarrica (Rucapillán) from the Muelle La Poza, Pucón, looking SSE across the bay (terrain style, tlib).

Summer (the climb's season, Jan-Mar, date 01-20): the glacier cap covers the top of the cone, broken into radial
streaks between dark lava ribs; bare dark scoria below; coigue/roble rainforest on the foothills up to ~1,600 m.
A constant white gas plume streams from the crater, bending east (left in this south-facing view); at night the
lava lake lights the plume's underside red-orange. La Poza: calm dark-green bay with moored motorboats, a few
sailing yachts and the timber pier; the far shore 300-800 m away: timber chalets with steep dark roofs among tall
Lombardy poplars and coigues (refs 1-3), black volcanic sand + reeds at our feet.
Culture (references/_culture/notes.md): timber chalets, boats at La Poza, black sand, poplars, plume + crater glow.
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, life, motion, night, palettes as P, settle, sky, water  # noqa: E402,F401

PEAK = "villarrica"
CULTURE = "alpine"            # German-Chilean timber chalets: steep gables, dark-stained boards, stone chimney
SUN = "left"                  # summer morning sun from the north-east: lights the cone's east (left) flank

# the cone ~9 deg above the bay; fov 30 makes it the hero (true shape, no extra stretch beyond exag 1.08)
FRAME = dict(fov=30.0, exag=1.08, summit_x=0.62, summit_y=0.25, dmax_km=45, d0=0.25)

LAND = dict(
    treeline=1600, forest_slope=42, grass_slope=89, grass_below=0,
    # January: snow/glacier on the upper cone in radial streaks (slope + aspect), scoria bare below ~1,900 m
    snow=dict(line=1950, amp=160, wavelength_m=380, slope_lo=31, slope_max=48, slope_m_per_deg=26,
              sun_az=0, aspect_m=160, seed=21),
    haze_km=[1.0, 6.0, 14.0], lake_tol=1.5, lake_max_m=260, mode=9, min_area=700,
    forest_smooth=dict(k=0.03, thr=0.5),
    shade_clean=dict(area=0.006, lit_area=0.002),
    refl_fit=0.97,
    # poster licence (ben_nevis/fuji): the forested foothills between the cone's foot and La Poza's far shore
    # squeezed, the freed rows given to the bay so it carries the cone's mirror
    squash=(0.50, 0.42, True),
)

MATS = dict(snow="snow", rock="rock_volcanic", forest="forest_broadleaf", grass="forest_spruce")


def day_style(tod="noon"):
    R = P.RAMPS[tod]
    pal = P.style_pal(tod, **MATS)
    if tod == "noon":                       # darker scoria (notes: dark grey-brown to black basaltic andesite)
        pal["rock"] = P.ramp("#4e4446", 3, 0.12, 0.08)
        pal["forest"] = P.ramp("#2f5a34", 3, 0.10, 0.12)     # coigue/roble rainforest, deep green
        pal["grass"] = P.ramp("#3c6a3a", 3, 0.10, 0.12)
    return dict(
        sun_az=62, sun_alt=40, tone_edges=[0.50, 0.80],
        sky_grad=[(234, 236, 226), (180, 212, 232), (112, 164, 218), (62, 114, 192)], sky_stops=[0, 0.12, 0.45, 1],
        sky=[(234, 236, 226)] * 8, haze=(170, 190, 210), haze_amt=[0.0, 0.16, 0.30, 0.44], snow_haze=0.08,
        pal=pal, water=(40, 84, 88), water_mix=0.38, water_dark=0.90, ripple=(214, 232, 230), tod=tod,
        ripple_every=260,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, moon=(0.0, 24.0, 11.0), moon_xy=(0.86, 0.14)), moon_light=False, tod="night")

INK = {
    "noon": dict(hull=(244, 244, 240), hull_shade=(196, 200, 206), band=(40, 70, 130), cabin=(60, 70, 84),
                 mast=(70, 70, 78), sail=(250, 250, 246), pier=(118, 92, 70), pier_dark=(72, 56, 46),
                 sand=(58, 54, 56), sand_lit=(86, 80, 78), reed=[(96, 116, 58), (138, 150, 76)],
                 swan=(250, 250, 248), neck=(24, 24, 28), beak=(214, 60, 50), poplar=P.ramp("#4c7a3a", 3, 0.10, 0.12),
                 coigue=P.ramp("#2c5230", 3, 0.10, 0.12), plume=[(186, 194, 206), (226, 230, 236), (250, 250, 250)],
                 flag=[(214, 40, 48), (250, 250, 250), (30, 60, 150)]),
    "night": dict(hull=(150, 154, 196), hull_shade=(92, 96, 140), band=(30, 30, 70), cabin=(30, 32, 60),
                  mast=(40, 42, 76), sail=(140, 144, 190), pier=(46, 40, 66), pier_dark=(26, 24, 44),
                  sand=(18, 18, 34), sand_lit=(34, 34, 60), reed=[(22, 26, 50), (36, 42, 70)],
                  swan=(150, 154, 196), neck=(14, 14, 30), beak=(80, 40, 60), poplar=P.RAMPS["night"]["forest_broadleaf"],
                  coigue=P.RAMPS["night"]["forest_spruce"], plume=[(70, 56, 92), (112, 98, 140), (150, 140, 186)],
                  flag=[(80, 30, 60), (140, 140, 180), (30, 30, 80)]),
}


def _shore_fn(wat, W, H):
    """Far-shore line: the top water row per column, smoothed; the bay's far edge."""
    from scipy import ndimage as ndi
    top = water.shore_rows(wat).astype(np.float32)
    top[top < 0] = np.nan
    good = ~np.isnan(top)
    if not good.any():
        return lambda x: 0.72 * H, None
    xs = np.arange(W)
    top = np.interp(xs, xs[good], top[good])
    top = ndi.uniform_filter1d(top, max(3, W // 160))
    return (lambda x: float(top[int(np.clip(x, 0, W - 1))])), top


def poplar(dr, x, base, h, ramp, sun="left"):
    """Lombardy poplar: a tall narrow spindle, lit side + shade side, short trunk."""
    w = h * 0.16
    L = -1 if sun == "left" else 1
    pts = [(x, base - h)]
    for k in range(1, 9):
        t = k / 8.0
        ww = w * np.sin(np.pi * min(1, t * 1.15)) ** 0.7
        pts.append((x + ww, base - h + t * h * 0.92))
    pts.append((x, base - h * 0.06))
    for k in range(8, 0, -1):
        t = k / 8.0
        ww = w * np.sin(np.pi * min(1, t * 1.15)) ** 0.7
        pts.append((x - ww, base - h + t * h * 0.92))
    dr.polygon(pts, fill=tuple(ramp[1]))
    half = [p for p in pts if (p[0] - x) * L >= 0] + [(x, base - h * 0.06)]
    dr.polygon(half, fill=tuple(ramp[2]))
    dr.rectangle([x - w * 0.12, base - h * 0.08, x + w * 0.12, base], fill=tuple(ramp[0]))


def motorboat(dr, x, yw, w, ink, face=1):
    h = w * 0.22
    hull = [(x - w / 2, yw - h), (x + w / 2, yw - h), (x + w / 2 - face * w * 0.0, yw - h),
            (x + face * w * 0.42, yw), (x - face * w * 0.5, yw)]
    dr.polygon([(x - w / 2, yw - h), (x + w / 2, yw - h), (x + face * w * 0.38, yw), (x - face * w * 0.5 + face * 0.0, yw)],
               fill=ink["hull"])
    dr.rectangle([x - w / 2, yw - h * 0.45, x + w / 2 - w * 0.08, yw - h * 0.25], fill=ink["band"])
    cx = x - face * w * 0.12
    dr.polygon([(cx - w * 0.16, yw - h), (cx + w * 0.14, yw - h), (cx + w * 0.08, yw - h * 1.8),
                (cx - w * 0.14, yw - h * 1.8)], fill=ink["cabin"])
    dr.rectangle([x - w / 2, yw - h, x + w / 2, yw - h * 0.85], fill=ink["hull_shade"])


def yacht(dr, x, yw, w, ink, sail=False):
    h = w * 0.2
    dr.polygon([(x - w / 2, yw - h), (x + w / 2, yw - h), (x + w * 0.36, yw), (x - w * 0.42, yw)], fill=ink["hull"])
    dr.rectangle([x - w / 2, yw - h, x + w / 2, yw - h * 0.8], fill=ink["hull_shade"])
    mh = w * 1.35
    mw = max(1.6 * w / 44.0, w * 0.03)
    dr.rectangle([x - mw, yw - h - mh, x + mw, yw - h], fill=ink["mast"])
    if sail:
        dr.polygon([(x + w * 0.04, yw - h - mh * 0.95), (x + w * 0.04, yw - h * 1.3), (x + w * 0.46, yw - h * 1.3)],
                   fill=ink["sail"])
    else:                                       # furled sail along the boom
        dr.rectangle([x, yw - h * 1.7, x + w * 0.42, yw - h * 1.3], fill=ink["sail"])


def swan(dr, x, yw, s, ink, face=-1):
    dr.ellipse([x - s, yw - s * 0.55, x + s, yw + s * 0.1], fill=ink["swan"])
    nx = x + face * s * 0.75
    dr.rectangle([nx - s * 0.1, yw - s * 1.3, nx + s * 0.1, yw - s * 0.35], fill=ink["neck"])
    dr.ellipse([nx - s * 0.18, yw - s * 1.45, nx + s * 0.18, yw - s * 1.15], fill=ink["neck"])
    bx0, bx1 = sorted((nx + face * s * 0.15, nx + face * s * 0.4))
    dr.rectangle([bx0, yw - s * 1.36, bx1, yw - s * 1.26], fill=ink["beak"])


def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"
    ink = INK["night" if is_night else "noon"]

    def f(img, sc, lab, ss):
        W, H = img.size
        u = W / 1280.0
        rng = np.random.default_rng(5)
        wat = lab == T.WATER_L
        # the mirror's +-1 LSB dither = thousands of check.py specks (ben_nevis.py): a 5-px median on the water
        from scipy import ndimage as ndi
        arr = np.asarray(img).copy()
        for ch in range(3):
            med = ndi.median_filter(arr[..., ch], size=5)
            arr[..., ch][wat] = med[wat]
        img = Image.fromarray(arr)
        sc.paint_base = np.asarray(img).copy()
        sx, sy = sc.summit_x * W, sc.summit_y * H
        shore, top = _shore_fn(wat, W, H)
        # (a) the gas plume from the crater, bending east (left), drifting; at night lit red from the lava lake
        lay = mo.layer(img)
        sky.banner(lay, (sx - 4 * u, sy - 8 * u), 250, 40, ink["plume"], toward="left", seed=4)
        if is_night:
            g = Image.new("L", lay.size, 0)
            gd = ImageDraw.Draw(g)
            for k, (r, a) in enumerate([(30, 110), (16, 190)]):
                gd.ellipse([sx - r * u * 1.6, sy - r * u * 0.9, sx + r * u * 1.0, sy + r * u * 0.5], fill=a)
            glow = Image.new("RGBA", lay.size, (255, 120, 60, 255))
            lay = Image.composite(glow, lay, g) if False else lay
            gl = np.asarray(lay).copy()
            ga = np.asarray(g).astype(np.float32)[..., None] / 255.0
            gl[..., :3] = (gl[..., :3] * (1 - ga) + np.array([255, 120, 64]) * ga).astype(np.uint8)
            gl[..., 3] = np.maximum(gl[..., 3], (ga[..., 0] * 255 * 0.8).astype(np.uint8))
            lay = Image.fromarray(gl, "RGBA")
        img = mo.mark("plume", lay, img, dict(kind="drift", period_s=120, path=dict(dx=-0.03)), depth="hero")
        dr = ImageDraw.Draw(img)
        # (b) the far shore of La Poza: coigue stand + poplars + chalets grown along the shore (one scale)
        if top is not None:
            ground = lambda x: shore(x) - 1 * u                 # noqa: E731
            forests.stand(img, 0.0, W, lambda x: ground(x) - 70 * u, ground, "broadleaf", ink["coigue"], sun=SUN,
                          tree_h=44, seed=3, density=0.55)
            dr = ImageDraw.Draw(img)
            for k in range(22):
                px = rng.uniform(0.02, 0.98) * W
                if abs(px - 0.62 * W) < 40 * u and rng.random() < 0.7:
                    continue
                poplar(dr, px, ground(px) + 1 * u, rng.uniform(46, 70) * u, ink["poplar"], SUN)
            lit = settle.grow(img, ground, 0.08, 0.52, CULTURE, P.culture_inks(CULTURE, tod), house_w=15, sun=SUN,
                              seed=5, tiers=2, clusters=2, night=is_night, lit=0.7)
            lit += settle.grow(img, ground, 0.74, 0.97, CULTURE, P.culture_inks(CULTURE, tod), house_w=14, sun=SUN,
                               seed=8, tiers=2, clusters=1, night=is_night, lit=0.7)
            dr = ImageDraw.Draw(img)
            # Chilean flag on a pole at the far marina: white over red, blue canton with a white star
            fx_, fb_ = 0.555 * W, ground(0.555 * W)
            dr.rectangle([fx_ - 1.2 * u, fb_ - 34 * u, fx_ + 1.2 * u, fb_], fill=ink["mast"])
            fw_, fh_ = 15 * u, 10 * u
            dr.rectangle([fx_ + 1.2 * u, fb_ - 34 * u, fx_ + 1.2 * u + fw_, fb_ - 34 * u + fh_ / 2], fill=ink["flag"][1])
            dr.rectangle([fx_ + 1.2 * u, fb_ - 34 * u + fh_ / 2, fx_ + 1.2 * u + fw_, fb_ - 34 * u + fh_], fill=ink["flag"][0])
            dr.rectangle([fx_ + 1.2 * u, fb_ - 34 * u, fx_ + 1.2 * u + fh_ / 2, fb_ - 34 * u + fh_ / 2], fill=ink["flag"][2])
        else:
            lit = []
        # (c) the bay: moored boats in two rows (nearer = bigger), one sail out, swans
        y_s = float(np.nanmedian(top)) if top is not None else 0.7 * H
        y_n = 0.90 * H
        boats = []
        for row, (fy, bw, n) in enumerate([(0.16, 28, 8), (0.40, 44, 5)]):
            yy = y_s + (y_n - y_s) * fy
            xs_ = np.sort(rng.uniform(0.04, 0.50, n)) * W
            for i, bx in enumerate(xs_):
                boats.append((bx, yy + rng.uniform(-2, 2) * u, bw * u * rng.uniform(0.85, 1.15), i % 3 == 1, row))
        lay = mo.layer(img)
        ld = ImageDraw.Draw(lay)
        for bx, by, bw, yt, row in boats:
            if yt:
                yacht(ld, bx, by, bw, {k: (tuple(v) + (255,) if isinstance(v, tuple) else v) for k, v in ink.items()})
            else:
                motorboat(ld, bx, by, bw, {k: (tuple(v) + (255,) if isinstance(v, tuple) else v) for k, v in ink.items()},
                          face=1 if rng.random() < 0.5 else -1)
        img = mo.mark("moored-boats", lay, img, dict(kind="bob", period_s=4), depth="water")
        lay = mo.layer(img)
        ld = ImageDraw.Draw(lay)
        yacht(ld, 0.86 * W, y_s + (y_n - y_s) * 0.30, 30 * u, {k: (tuple(v) + (255,) if isinstance(v, tuple) else v)
                                                              for k, v in ink.items()}, sail=True)
        img = mo.mark("sailing-yacht", lay, img, dict(kind="cross", period_s=72, path=dict(dx=-0.2)), depth="water")
        if not is_night:
            lay = mo.layer(img)
            ld = ImageDraw.Draw(lay)
            for k, (fx, fy) in enumerate([(0.70, 0.55), (0.735, 0.60), (0.76, 0.53)]):
                swan(ld, fx * W, y_s + (y_n - y_s) * fy, (8 - k) * u,
                     {k2: (tuple(v) + (255,) if isinstance(v, tuple) else v) for k2, v in ink.items()})
            img = mo.mark("swans", lay, img, dict(kind="cross", period_s=72, path=dict(dx=0.1)), depth="water")
            lay = mo.layer(img)
            water.glints(lay, wat, 0.30 * W, (250, 250, 240), n=14, spread=0.10, seed=5, depth=(0.3, 0.9))
            img = mo.mark("glints", lay, img, dict(kind="glint", period_s=3.6), depth="water")
        # (d) the near shore: black volcanic sand, reeds, the pier going out at the left
        dr = ImageDraw.Draw(img)
        base = lambda x: H * 0.925 + 0.012 * H * np.sin(x / W * 5.0 + 1.0)   # noqa: E731
        pts = [(x, base(x)) for x in np.linspace(0, W, 80)] + [(W, H), (0, H)]
        dr.polygon(pts, fill=ink["sand"])
        for x in np.linspace(0, W, 40):
            dr.polygon([(x, base(x) + 2 * u), (x + 22 * u, base(x + 22 * u) + 1 * u), (x + 16 * u, base(x) + 5 * u)],
                       fill=ink["sand_lit"])
        for k in range(26):                                     # reed clumps along the waterline
            rx = rng.uniform(0.30, 1.0) * W
            rb = base(rx) + 3 * u
            for j in range(7):
                hh = rng.uniform(16, 34) * u
                lean = rng.uniform(-4, 4) * u
                dr.line([(rx + j * 2.2 * u, rb), (rx + j * 2.2 * u + lean, rb - hh)],
                        fill=ink["reed"][j % 2], width=max(3, int(3 * u)))
        # the pier: timber deck from the bottom-left out over the water, posts below
        dk = [(0, 0.86 * H), (0.30 * W, 0.80 * H), (0.30 * W, 0.805 * H + 3 * u), (0, 0.875 * H)]
        for k in range(9):
            t = k / 8.0
            px_ = 0.30 * W * t
            py_ = 0.86 * H + (0.80 * H - 0.86 * H) * t
            dr.rectangle([px_ - 3 * u, py_, px_ + 3 * u, py_ + (24 - 12 * t) * u], fill=ink["pier_dark"])
        dr.polygon(dk, fill=ink["pier"])
        dr.line([(0, 0.86 * H - 9 * u), (0.30 * W, 0.80 * H - 6 * u)], fill=ink["pier_dark"], width=max(2, int(2 * u)))
        for k in range(7):
            t = k / 6.0
            dr.rectangle([0.30 * W * t - 1 * u, 0.86 * H + (0.80 * H - 0.86 * H) * t - 9 * u + 3 * u * t,
                          0.30 * W * t + 1 * u, 0.86 * H + (0.80 * H - 0.86 * H) * t], fill=ink["pier_dark"])
        if not is_night:
            life.person(img, 0.20 * W, 0.82 * H - 2 * u, 22 * u, (196, 60, 48), face=1)
            life.person(img, 0.225 * W, 0.818 * H - 2 * u, 20 * u, (50, 90, 150), face=-1)
        # (e) night: chalet windows, their streaks on the bay, lamps on the pier
        if is_night:
            night.glows(img, lit)
            lay = mo.layer(img)
            d = ImageDraw.Draw(lay)
            for (a, b_, c, e) in lit:
                d.rectangle([a, b_, c, e], fill=tuple(night.WINDOW) + (255,))
            img = mo.mark("windows", lay, img, dict(kind="twinkle", period_s=5), depth="middle")
            lay = mo.layer(img)
            lights = [((a + c) / 2, e) for a, b_, c, e in lit][::7]
            water.streaks(lay, wat, lights, night.WINDOW, length=0.25)
            img = mo.mark("window-streaks", lay, img, dict(kind="shimmer", period_s=4), depth="water")
            for k in range(3):
                t = (k + 0.5) / 3.0
                night.lamp(img, 0.30 * W * t, 0.86 * H + (0.80 * H - 0.86 * H) * t - 9 * u, 26 * u)
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    shots = [("h12.00", DAY), ("h21.00", NIGHT)]
    if "noon" in which:
        shots = shots[:1]
        which = which + ["app"]
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAY, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAY, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
