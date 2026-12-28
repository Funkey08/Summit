"""Mount Rainier from Reflection Lakes as a screen-printed park poster (cycle 7, work in progress).

references/rainier/notes.md + ref-1: from the lake's south shore (1,482 m) the upper half of the mountain stands
above a dense dark conifer wall across the water: Success Cleaver rising left to Point Success, a flattish
summit dome, Gibraltar Rock's dark wedge, the Nisqually and Wilson glaciers between dark cleavers, Little Tahoma's
sharp dark pyramid on the right; the calm lake mirrors mountain and forest.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python rainier.py [app] [wall]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    treeline=1900, forest_slope=42, grass_slope=0, grass_below=0,
    # late summer: glaciers white above ~2,100 m, the cleavers and Little Tahoma bare dark rock
    snow=dict(line=2150, amp=160, wavelength_m=1500, slope_lo=34, slope_max=50, slope_m_per_deg=40,
              sun_az=180, aspect_m=120, seed=5),
    haze_km=[1.5, 6.0, 12.0], lake_tol=1.0, lake_max_m=1500, mode=13, min_area=5000,
    flat_tone={2: 1},                                   # the conifer wall: one calm ink per haze step
    # cleavers: steep walls and convex ribs bare rock between the glaciers (Success, Gibraltar, Cowlitz), long
    # narrow strips only (compact rock patches go back to snow)
    ribs=dict(line=2200, above=1900, slope_wall=42, slope_rib=30, conv=5.0, k=0.006, s_min=40, s_max=200),
    rock_elong=4.5, snow_above=(3850, 36),             # the summit dome white (ref-1)
    # cycle 9 (lead review c8: "rounded rock outcrops round the summit"): wide rock runs above 3,300 m keep
    # only their middle 70%, so small round patches melt into the ice and the rest narrow toward the fall line
    # (scratch c9_rn_var.py 3300 0.7 0.02)
    rock_runs=dict(above=3300, keep=0.7, min_w=0.02),
    # poster licence (as Fuji): the forest wall squeezed, the freed rows given to the lake for the mirror
    squash=(0.56, 0.45, True),
    shade_clean=dict(area=0.03, elong=3.0, lit_area=0.012),
    forest_smooth=dict(k=0.03, thr=0.5, min_area=0.004, over=150),
    refl_fit=0.975,
)

DAY = dict(
    sun_az=215, sun_alt=42, tone_edges=[0.5, 0.82],     # early-afternoon sun from the south-west: facets
    sky=[(226, 232, 236), (204, 220, 234), (176, 204, 230), (150, 186, 226), (124, 166, 218),
         (102, 146, 208), (84, 128, 198), (70, 112, 188)],
    sky_grad=[(230, 236, 236), (180, 208, 232), (112, 160, 216), (68, 110, 190)], sky_stops=[0, 0.12, 0.45, 1],
    haze=(176, 196, 222), haze_amt=[0.0, 0.14, 0.26, 0.34], snow_haze=0.12,
    pal=dict(snow=[(176, 192, 224), (226, 234, 246), (252, 252, 248)],
             rock=[(86, 80, 100), (122, 108, 118), (160, 140, 138)],
             forest=[(22, 48, 46), (32, 62, 54), (48, 78, 60)],
             grass=[(22, 48, 46), (32, 62, 54), (48, 78, 60)]),
    water=(60, 110, 140), water_mix=0.4, water_dark=0.95, ripple=(240, 240, 228),
    bank=(30, 50, 40), tuft=(70, 110, 64),
)

NIGHT = dict(
    sun_az=150, sun_alt=30, tone_edges=[0.5, 0.8], moon_light=True,
    stars=True, star=(250, 246, 226), n_stars=80,
    sky=DAY["sky"], haze=(56, 80, 104), haze_amt=[0.0, 0.16, 0.3, 0.4], snow_haze=0.25,
    pal=dict(snow=[(0, 0, 0)] * 3, rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    moon=(120.0, 20.0, 10.0), moon_xy=(0.86, 0.14),
    # cycle 11 (night had many dark round patches on the summit: the default spread lit the dome from behind,
    # north-west): swing the moon's light round to the west-south-west (az ~235, near the day's 215), so the
    # faces we see take the moonlit snow ink, as Denali does (poster licence)
    moon_spread=190.0,
    bank=(12, 18, 24), tuft=(22, 32, 40),
    water=(26, 40, 60), water_mix=0.4, water_dark=1.0, ripple=(150, 170, 190),
)
NIGHT = T.moonlit(NIGHT)
NIGHT = dict(NIGHT, moon_path_style="shimmer")   # c17: the glitter column read as a white conifer in the lake

DUSK = dict(
    # summer evening alpenglow: the low sun from the west paints the glaciers rose over a dark forest wall
    sun_az=240, sun_alt=8, tone_edges=[0.15, 0.4], shadow_below=2700, shadow_amp=0, shadow_tilt=-300,
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(186, 156, 176), haze_amt=[0.0, 0.14, 0.26, 0.36], snow_haze=0.26,
    pal=dict(snow=[(126, 116, 170), (244, 190, 176), (255, 226, 200)],
             rock=[(70, 56, 86), (126, 86, 100), (176, 116, 108)],
             forest=[(34, 34, 58), (42, 40, 64), (52, 48, 72)],
             grass=[(34, 34, 58), (42, 40, 64), (52, 48, 72)]),
    bank=(36, 30, 50), tuft=(64, 50, 70),
    water=(96, 98, 156), water_mix=0.42, water_dark=0.95, ripple=(252, 222, 196),
)


def spires(img, lab, ss, seed=5, near=None, hr=(0.018, 0.045), gap=(0.007, 0.016), forest_col=False):
    """The conifer wall's crest as narrow subalpine-fir spires (ref-1: a dense wall of dark spires rises from the
    far shore): along the forest's top edge, tapered triangles in the forest's own colour, ~2-5% of the frame
    high, irregular spacing; drawn at render scale and anti-aliased by the downsample. `near` (bool mask)
    limits the crest to forest close enough for trees of that size (one metre scale per distance).
    `hr`/`gap` (fractions of H) set heights and spacing; `forest_col` samples the colour from the column's own
    forest pixels (a thin forest strip otherwise samples the water below, e.g. a moonlit path: Aoraki c12)."""
    import numpy as np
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
        if has[xi] and top[xi] < H * 0.8:
            y0 = int(top[xi]) + int(6 * ss)
            col = tuple(int(v) for v in arr[min(H - 1, y0 + int(4 * ss)), xi])
            if forest_col:
                fy = np.nonzero(fo[:, xi])[0]
                col = tuple(int(v) for v in arr[int(fy[min(len(fy) - 1, int(4 * ss))]), xi])
            h = H * rng.uniform(*hr) * (1.3 if rng.random() < 0.15 else 1.0)
            w = h * rng.uniform(0.16, 0.24)
            dr.polygon([(xi - w, y0), (xi - w * 0.25, y0 - h * 0.55), (xi, y0 - h), (xi + w * 0.25, y0 - h * 0.55),
                        (xi + w, y0)], fill=col)
        x += H * rng.uniform(*gap)
    return img


def extras(style):
    def f(img, sc, lab, ss):
        img = spires(img, lab, ss)
        return T.shore_bank(img, style["bank"], 0.965, seed=21, tuft_color=style["tuft"])
    return f


# ---- evening cycle 1: the colours of the place (noon only): reddish-grey andesite, deep fir green, a jade lake
DAY = dict(DAY,
           pal=dict(DAY["pal"], rock=[(92, 70, 76), (134, 104, 100), (174, 140, 122)],
                    forest=[(20, 58, 44), (30, 76, 52), (50, 98, 60)],
                    grass=[(20, 58, 44), (30, 76, 52), (50, 98, 60)]),
           water=(40, 118, 140), bank=(32, 60, 40), tuft=(96, 132, 60))

_base_extras = extras


def extras(style):
    """Noon adds the Reflection Lakes summer wildflowers (lupine, paintbrush, bistort) in drifts on the bank."""
    base = _base_extras(style)
    if style is not DAY:
        return base

    def f(img, sc, lab, ss):
        import numpy as np
        from PIL import ImageDraw
        img = base(img, sc, lab, ss)
        W, H = img.size
        dr = ImageDraw.Draw(img)
        rng = np.random.default_rng(41)
        cols = [(124, 96, 196), (124, 96, 196), (222, 72, 58), (244, 242, 230)]
        for cx in rng.uniform(0.0, 1.0, 9):
            col = cols[rng.integers(len(cols))]
            for _ in range(26):
                x = (cx + rng.normal(0, 0.03)) * W
                y = rng.uniform(0.968, 0.995) * H
                r = H * rng.uniform(0.0028, 0.0045)
                dr.ellipse([x - r * 0.7, y - r * 1.6, x + r * 0.7, y + r * 0.4], fill=col)
        return img
    return f


# ---- evening cycle 2: the night and the dusk wallpaper carry the same Reflection Lakes wildflower drifts as the
# noon (lupine, paintbrush, bistort) in each time's own inks (moonlit violet / warm dusk), seeded identically so the
# drifts stay where they are at noon.
FLOWERS = dict(night=[(70, 62, 132), (70, 62, 132), (120, 60, 86), (168, 170, 214)],
               dusk=[(120, 92, 170), (120, 92, 170), (226, 92, 74), (246, 222, 206)])
_eve1_extras = extras


def extras(style):
    base = _eve1_extras(style)
    if style is DAY:
        return base
    cols = FLOWERS["night"] if style.get("stars") else FLOWERS["dusk"]

    def f(img, sc, lab, ss):
        import numpy as np
        from PIL import ImageDraw
        img = base(img, sc, lab, ss)
        W, H = img.size
        dr = ImageDraw.Draw(img)
        rng = np.random.default_rng(41)
        for cx in rng.uniform(0.0, 1.0, 9):
            col = cols[rng.integers(len(cols))]
            for _ in range(26):
                x = (cx + rng.normal(0, 0.03)) * W
                y = rng.uniform(0.968, 0.995) * H
                r = H * rng.uniform(0.0028, 0.0045)
                dr.ellipse([x - r * 0.7, y - r * 1.6, x + r * 0.7, y + r * 0.4], fill=col)
        return img
    return f


def main():
    t0 = time.time()
    # cycle 9 (auditor set08: "lopsided wedge cut by the right edge"): fov 44 -> 56, summit 0.55 -> 0.50: the
    # dome is centred and both flanks come down to the forest crest inside the frame, Little Tahoma's white
    # shoulder on the right (scratch c9_frame_var.py)
    sc = T.Scene("rainier", fov=56.0, exag=1.0, summit_x=0.50, summit_y=0.27, dmax_km=30, d0=150.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/rainier-h12.00-app.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/rainier-h21.00-app.png", extras(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/rainier.png", extras(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
