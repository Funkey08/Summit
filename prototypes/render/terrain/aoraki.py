"""Aoraki / Mount Cook and Mount Tasman from Lake Matheson as a screen-printed park poster (finished cycle 12:
noon, moonlit night, dusk wallpaper).

references/aoraki/notes.md + ref-1: from the lake's north-west shore (103 m) a low level wall of dark podocarp
forest with kahikatea spires stands on the water; behind it bush-clad foothills open in a V, and inside the V the
Main Divide: Tasman a sharp white pyramid on the left, Aoraki's long tilted summit ridge with its high point at
the right end; snow only on the top 15-25%, dark blue-grey rock below; the brown-black lake a perfect mirror.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python aoraki.py [app] [wall]
"""
import os
import sys
import time

import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
import rainier as R  # noqa: E402  (fir/kahikatea spires along the forest crest)

LAND = dict(
    # c16 (audit: grey rock foothills, no dark V; ref-1/ref-2: bush and dark scrub reach high on the front ranges
    # so only the Divide stays white): dark green up to 1,700 m on slopes under 75 deg (a poster's two tiers)
    treeline=1700, forest_slope=75, grass_slope=0, grass_below=0,
    # late summer: snow and ice above ~2,000 m on the Divide, steep walls and aretes bare rock
    snow=dict(line=2150, amp=150, wavelength_m=2000, slope_lo=34, slope_max=46, slope_m_per_deg=40,
              sun_az=0, aspect_m=150, seed=17),
    ribs=dict(line=2000, above=1700, slope_wall=42, slope_rib=32, conv=4.0, k=0.004, s_min=40, s_max=200),
    rock_elong=4.0, rock_flat_deg=20,
    haze_km=[2.0, 12.0, 20.0], lake_tol=1.5, lake_max_m=1500, mode=7, min_area=1400,
    flat_tone={2: 1},                                   # the forest: one calm ink per haze step
    # c16 (audit: snow masses read as lumpy cumulus): merge only small shade/lit patches into the mid tone (was
    # 0.03/0.012 of the frame, which flattened whole faces into one mid-tone mass), so the faces stay as planes
    shade_clean=dict(area=0.004, elong=3.0, lit_area=0.002),
    forest_smooth=dict(k=0.03, thr=0.5, min_area=0.004, over=150),
    squash=(0.56, 0.45, True), refl_fit=0.975,
)

DAY = dict(
    # cycle 12: a clear-morning sun from the north (ref-1) rakes across the faces we see (sun behind us lit every
    # face alike: flat white cloud-like masses), so the aretes read lit on their left sides as in the photo
    sun_az=20, sun_alt=32, tone_edges=[0.5, 0.8],
    sky=[(226, 232, 236), (204, 220, 234), (176, 204, 230), (150, 186, 226), (124, 166, 218),
         (102, 146, 208), (84, 128, 198), (70, 112, 188)],
    sky_grad=[(230, 236, 236), (180, 208, 232), (112, 160, 216), (68, 110, 190)], sky_stops=[0, 0.12, 0.45, 1],
    haze=(170, 192, 220), haze_amt=[0.0, 0.2, 0.34, 0.42], snow_haze=0.12,
    pal=dict(snow=[(170, 186, 220), (224, 231, 244), (252, 252, 248)],
             rock=[(70, 78, 100), (100, 106, 126), (136, 140, 152)],
             forest=[(20, 44, 40), (28, 58, 50), (44, 74, 58)],
             grass=[(20, 44, 40), (28, 58, 50), (44, 74, 58)]),
    water=(46, 54, 52), water_mix=0.28, water_dark=0.9, ripple=(230, 236, 230), ripple_every=1e9,   # c16: no strokes (ref-1 mirror)
    bank=(26, 40, 32), tuft=(64, 96, 58),
)

NIGHT = dict(
    sun_az=330, sun_alt=30, tone_edges=[0.5, 0.8], moon_light=True,
    stars=True, star=(250, 246, 226), n_stars=80,
    sky=DAY["sky"], haze=(56, 80, 104), haze_amt=[0.0, 0.16, 0.3, 0.4], snow_haze=0.25,
    pal=dict(snow=[(0, 0, 0)] * 3, rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    moon=(120.0, 20.0, 10.0), moon_xy=(0.86, 0.14),
    moon_path=False,     # c16: the glitter ladder read as a white conifer; Lake Matheson is a calm mirror (ref-1)
    bank=(12, 18, 24), tuft=(22, 32, 40),
    water=(22, 32, 46), water_mix=0.4, water_dark=1.0, ripple=(150, 170, 190), ripple_every=1e9,   # c16: no strokes (ref-1 mirror)
)
NIGHT = T.moonlit(NIGHT)

DUSK = dict(
    # West Coast sunset: the sun sinking into the Tasman Sea lights the Divide's west faces rose (the classic
    # Lake Matheson evening), the forest and foothills already in shade
    sun_az=290, sun_alt=6, tone_edges=[0.15, 0.4], shadow_below=1700, shadow_amp=0, shadow_tilt=-300,
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(186, 156, 176), haze_amt=[0.0, 0.16, 0.28, 0.38], snow_haze=0.26,
    # cycle 12: shaded snow a soft rose-violet (a deep violet made thin slivers along the aretes read as specks)
    # cycle 16: the mid ink one short step under the lit one (a rose mid band along the lit edges read as a
    # misregistered second print)
    pal=dict(snow=[(190, 150, 176), (250, 212, 192), (255, 226, 200)],
             rock=[(70, 56, 86), (126, 86, 100), (176, 116, 108)],
             forest=[(34, 34, 58), (42, 40, 64), (52, 48, 72)],
             grass=[(34, 34, 58), (42, 40, 64), (52, 48, 72)]),
    bank=(36, 30, 50), tuft=(64, 50, 70),
    water=(80, 76, 120), water_mix=0.42, water_dark=0.92, ripple=(252, 222, 196), ripple_every=1e9,   # c16: no strokes (ref-1 mirror)
)


def mirror_spires(img, before, lab, ss, k, mix=0.3, water=(46, 54, 52), dark=0.9):
    """Cycle 12: the kahikatea spires drawn after the lake mirror stand on the shore with a flat dark band under
    them; mirror every spire pixel (where `img` differs from `before`) about its column's shore row, squeezed by
    the lake's mirror factor k, and tint it like the water."""
    a = np.asarray(img).astype(np.float32)
    b = np.asarray(before).astype(np.float32)
    H, W = lab.shape
    wat = lab == T.WATER_L
    has = wat.any(axis=0)
    shore = np.where(has, np.argmax(wat, axis=0), H)
    diff = np.abs(a - b).sum(axis=2) > 6
    ys, xs = np.nonzero(diff)
    ok = has[xs] & (ys < shore[xs])
    ys, xs = ys[ok], xs[ok]
    yd = np.round(shore[xs] + (shore[xs] - ys) / k).astype(int)
    ok = (yd < H) & wat[np.clip(yd, 0, H - 1), xs]
    out = a.copy()
    col = (a[ys[ok], xs[ok]] * (1 - mix) + np.array(water, np.float32) * mix) * dark
    out[yd[ok], xs[ok]] = col
    from PIL import Image as _I
    return _I.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8), "RGB")


def canopy(img, lab, ss, seed=31, near=None):
    """Cycle 16 (audit: "a row of identical evenly spaced spruce-like triangles"; ref-1/ref-2: a continuous
    rounded dark podocarp canopy with occasional emergents): along the forest's top edge, overlapping rounded
    crowns of varied width and height in the column's own forest ink, so the crest reads as broadleaf bush."""
    from PIL import ImageDraw
    H, W = lab.shape
    land = (lab > 0) & (lab < T.SKY0) & (lab != T.WATER_L)
    matl = np.where(land, ((lab.astype(np.int32) - 1) // T.NH) // 3, -1)
    fo = matl == T.FOREST
    if near is not None:
        fo &= near
    has = fo.any(axis=0)
    top = np.where(has, np.argmax(fo, axis=0), H)
    arr = np.asarray(img)
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    x = 0.0
    while x < W:
        xi = int(x)
        r = H * float(np.clip(rng.lognormal(np.log(0.009), 0.45), 0.004, 0.024))
        if has[xi] and top[xi] < H * 0.8:
            fy = np.nonzero(fo[:, xi])[0]
            col = tuple(int(v) for v in arr[int(fy[min(len(fy) - 1, int(4 * ss))]), xi])
            y0 = int(top[xi]) + int(3 * ss)
            ry = r * rng.uniform(0.5, 0.9)
            lift = H * rng.uniform(0.0, 0.004) + r * rng.uniform(0.0, 0.6)
            dr.ellipse([xi - r, y0 - lift - ry, xi + r, y0 - lift + ry], fill=col)
            dr.rectangle([xi - r, y0 - lift, xi + r, y0 + int(6 * ss)], fill=col)
        x += r * rng.uniform(0.7, 1.8)
    return img


def extras(style):
    def f(img, sc, lab, ss):
        near = np.nan_to_num(sc.dist, nan=1e12) < 2500.0       # trees on the near shore only (metre scale)
        before = img.copy()
        img = canopy(img, lab, ss, near=near)
        # cycle 12: kahikatea stand well above the canopy (notes: 50-60 m), sparser and more uneven than firs;
        # cycle 16: only a few emergents of varied height over the rounded canopy (not a row of triangles)
        img = R.spires(img, lab, ss, seed=9, near=near, hr=(0.02, 0.07), gap=(0.03, 0.11), forest_col=True)
        img = mirror_spires(img, before, lab, ss, 1.0, style.get("water_mix", 0.3), style["water"],
                            style.get("water_dark", 0.92))
        return T.shore_bank(img, style["bank"], 0.965, seed=23, tuft_color=style["tuft"])
    return f


# ---- evening cycle 2: New Zealand at a glance on the near bank (culture notes: flax/harakeke [V]): two harakeke
# clumps, fans of long pointed blades with a few dark flower stalks, framing the bank at both edges.
FLAX = dict(day=((40, 74, 46), (74, 108, 58), (70, 40, 34)), night=((10, 18, 24), (20, 32, 40), (14, 12, 20)),
            dusk=((40, 38, 50), (70, 62, 70), (50, 30, 38)))
_eve1_extras = extras


def extras(style):
    base = _eve1_extras(style)
    dark, lit, stalk = FLAX["night"] if style.get("stars") else (FLAX["dusk"] if style.get("sun_alt", 30) < 10
                                                                 else FLAX["day"])

    def f(img, sc, lab, ss):
        from PIL import ImageDraw
        img = base(img, sc, lab, ss)
        W, H = img.size
        dr = ImageDraw.Draw(img)
        rng = np.random.default_rng(31)
        for cx, hh in [(0.045, 0.15), (0.955, 0.12)]:
            x0, y0, h = cx * W, 1.0 * H, hh * H
            for k in range(2):
                sx = x0 + rng.normal(0, 0.01 * W)
                dr.line([(sx, y0), (sx + rng.normal(0, 0.01) * W, y0 - h * 1.35)], fill=stalk, width=max(2, int(H / 300)))
            for i, a in enumerate(np.linspace(-62, 62, 13)):
                t = np.radians(a + rng.normal(0, 5))
                L = h * (1.0 - 0.35 * abs(a) / 62) * rng.uniform(0.85, 1.05)
                tip = (x0 + np.sin(t) * L, y0 - np.cos(t) * L)
                bw = 0.012 * W
                col = lit if i % 3 == 1 else dark
                dr.polygon([(x0 - bw / 2, y0), tip, (x0 + bw / 2, y0)], fill=col)
        return img
    return f


def fold(sc, H_out, ya_frac, c):
    """Cycle 12 poster licence: the lake lies ~9 deg x exag below the summit, out of a frame where the Divide is
    big. Cast a taller frame, keep the rows above ya_frac*H_out, and compress every row below by c so the forest
    and the lake fit (per-pixel arrays and row angles follow one row map, like squash_land)."""
    ya = int(ya_frac * H_out)
    y = np.arange(H_out)
    idx = y.copy()
    low = y >= ya
    idx[low] = ya + ((y[low] - ya) / c).astype(int)
    idx = np.clip(idx, 0, sc.H - 1)
    for a in ("dist", "h", "slope", "aspect", "lat", "lon"):
        setattr(sc, a, getattr(sc, a)[idx])
    sc.rows_ang = sc.rows_ang[idx]
    sc.H = H_out
    return sc


GEOM = dict(fov=24.0, exag=1.3, sy=0.30, cast_k=1.46, ya=0.55, c=0.42)


def scene(W, H):
    g = GEOM
    Hc = int(H * g["cast_k"])
    sc = T.Scene("aoraki", fov=g["fov"], exag=g["exag"], summit_x=0.62, summit_y=g["sy"] * H / Hc,
                 dmax_km=40, d0=150.0)
    sc.cast(W, Hc)
    return fold(sc, H, g["ya"], g["c"])


def main():
    t0 = time.time()
    # geometry (cycle 12): exag 1.3 gives the Divide its photo height and the dark foothill V; the lake, ~12 deg
    # below the summit, is brought into the frame by `fold` (taller cast, lower rows compressed)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc = scene(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/aoraki-h12.00-app.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/aoraki-h21.00-app.png", extras(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc = scene(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/aoraki.png", extras(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
