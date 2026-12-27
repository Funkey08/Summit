"""Half Dome from Glacier Point as a screen-printed park poster.

references/half-dome/notes.md: the dome cut in half, its sheer north-west face seen almost edge-on as a
straight left side, a broad rounded crown and a long convex shoulder falling right; pale grey granite with
dark water streaks, warm cream/apricot in low sun; Tenaya Canyon's dark conifer floor 1,000 m below; Clouds
Rest's pale ridge behind on the left, the High Sierra beyond (ref-1, ref-2, ref-4). Summer: no snow on the dome.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python half_dome.py [app] [wall]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    treeline=2450, forest_slope=36, grass_slope=0, grass_below=0,   # conifers on the benches, granite above
    haze_km=[3.0, 7.0, 16.0], mode=15, min_area=14000,
    flat_tone={2: 1},                                # the forest one calm ink per haze step
)
# cycle 6: the canyon walls read as a grey/green patchwork: compact light and shade regions on the granite take
# the mid tone (long ledges and faces keep theirs) and regions under 30,000 px at 2x merge into neighbours
# (scratch hd_var_c6.py, variant c)
LAND_CALM = dict(LAND, min_area=30000, shade_clean=dict(area=0.03, elong=3.0, lit_area=0.02, mats=[T.ROCK]))
# cycle 7 (lead review: "blotchy dark-green map shapes ... ragged patches; reads like a traced map"): the forest
# as a few large stands (box vote over 6% of the width, holes filled, stands under 1% of the frame dropped) and
# the granite light/shade as a box vote over 4% of the width, so walls read as 2-3 clean faces (scratch
# hd_var_c7.py, variant b)
LAND_CALM = dict(LAND_CALM, forest_smooth=dict(k=0.06, thr=0.42, min_area=0.01),
                 tone_smooth=dict(k=0.04, mats=[T.ROCK]))
# dusk: a wide vote merged the lit north-west face into the lit walls below it (one apricot mass); a narrow
# vote keeps the dome's face apart
LAND_DUSK = dict(LAND_CALM, tone_smooth=dict(k=0.012, mats=[T.ROCK]))

DAY = dict(
    sun_az=200, sun_alt=62, tone_edges=[0.55, 0.85],       # summer noon: the NW face in its own shadow
    sky=[(226, 232, 236), (204, 220, 234), (176, 204, 230), (150, 186, 226), (124, 166, 218),
         (102, 146, 208), (84, 128, 198), (70, 112, 188)],
    sky_grad=[(222, 230, 234), (170, 200, 228), (104, 150, 210), (66, 108, 186)], sky_stops=[0, 0.12, 0.45, 1],
    haze=(176, 196, 218), haze_amt=[0.0, 0.2, 0.36, 0.5], snow_haze=0.2,
    near=[(56, 66, 70), (90, 98, 102)],
    pal=dict(rock=[(112, 118, 136), (172, 172, 174), (222, 220, 212)],
             forest=[(36, 56, 54), (46, 68, 60), (62, 84, 68)],
             grass=[(36, 56, 54), (46, 68, 60), (62, 84, 68)]),
)

NIGHT = dict(
    sun_az=200, sun_alt=35, tone_edges=[0.5, 0.82], moon_light=True,
    stars=True, star=(250, 246, 226), n_stars=80,
    sky=DAY["sky"], haze=(56, 80, 104), haze_amt=[0.0, 0.18, 0.32, 0.46], snow_haze=0.25,
    near=[(10, 16, 24), (28, 38, 50)],
    pal=dict(rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    moon=(150.0, 20.0, 10.0), moon_xy=(0.14, 0.14),
)
# moonlit granite: the moon over the west rim lights the sheer north-west face pale (the face reads as the
# night's brightest plane), the shoulder and canyon stay deep blue
NIGHT = T.moonlit(NIGHT, pal=dict(rock=[(40, 52, 74), (84, 100, 122), (160, 174, 186)],
                                  forest=[(12, 20, 28), (16, 26, 34), (22, 32, 42)],
                                  grass=[(12, 20, 28), (16, 26, 34), (22, 32, 42)]),
                  tone_edges=[0.38, 0.66])

DUSK = dict(
    # summer sunset from Glacier Point: the low sun from the west lights the north-west face apricot (the
    # famous evening glow), Tenaya Canyon already in shadow
    sun_az=292, sun_alt=6, tone_edges=[0.3, 0.6], shadow_below=2250, shadow_amp=40, shadow_tilt=-400,
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(186, 156, 176), haze_amt=[0.0, 0.16, 0.3, 0.42], snow_haze=0.3,
    near=[(44, 38, 64), (82, 62, 90)],
    pal=dict(rock=[(86, 70, 104), (176, 118, 116), (244, 170, 124)],
             forest=[(40, 38, 64), (48, 46, 72), (60, 54, 80)],
             grass=[(40, 38, 64), (48, 46, 72), (60, 54, 80)]),
)


def near_ground(style, dmax=1400.0):
    """Glacier Point's own granite and the canyon rim under it as ONE dark ink (two values: lit rim, body),
    so the foreground frames the dome instead of competing with it (far light, near dark)."""
    def f(img, sc, lab, ss):
        import numpy as np
        from PIL import Image as _I
        from scipy import ndimage as ndi
        d = np.nan_to_num(sc.dist, nan=1e12)
        terr = lab < 200
        near = (d < dmax) & terr
        k = int(13 * ss)                                   # smooth the outline (edge-safe: mode nearest)
        near = (ndi.uniform_filter(near.astype(np.float32), k, mode="nearest") > 0.5) & terr
        arr = np.asarray(img).copy()
        arr[near] = style["near"][0]
        return _I.fromarray(arr, "RGB")
    return f


def main():
    t0 = time.time()
    sc = T.Scene("half-dome", fov=36.0, exag=1.0, summit_x=0.60, summit_y=0.27, dmax_km=40, d0=30.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND_CALM, (1280, 820), 2, f"{T.OUT}/half-dome-h12.00-app.png", near_ground(DAY))
        T.render(sc, NIGHT, LAND_CALM, (1280, 820), 2, f"{T.OUT}/half-dome-h21.00-app.png", near_ground(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND_DUSK, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/half-dome.png", near_ground(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
