"""Mt. Fuji from Lake Kawaguchi (north shore) as a screen-printed park poster.

Run: nice uv run --with numpy --with pillow --with tifffile --with imagecodecs --with pyproj python fuji.py [app] [wall]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    treeline=2450, forest_slope=42, grass_slope=0.6, grass_below=1000,
    # late-spring snow (May, ref-2): cap above ~3000 m, fingers down the gullies
    snow=dict(line=3150, amp=60, wavelength_m=700, slope_lo=34, slope_max=48, slope_m_per_deg=30,
              sun_az=180, aspect_m=120, seed=5,
              # cycle 14: radial gully stripes instead of round noise blobs (ref photos: long fall-line fingers)
              radial=dict(n=46, amp=430, sharp=5.0, twist=2.0, seed=3)),
    haze_km=[2.5, 9.0, 14.0], lake_tol=2.0, lake_max_m=6000, mode=9, min_area=900,
    # the forest skirt is one calm ink per haze step (no shadow mottling): T.FOREST, T.GRASS -> mid tone
    # poster licence: a squeezed mirror fitted so the lake always shows the whole cone (refl_fit = bank top)
    flat_tone={2: 1, 3: 1}, refl_fit=0.975,
    # poster licence: the foothill bands between the cone foot and the far shore squeezed to half, the
    # freed rows given to the lake (photos from the north shore show a wide lake under a dominant cone)
    squash=(0.45, 0.5, True),
)

SKY_EDGES = [1.2, 3.5, 6.5, 9.5, 12.5, 15.5, 18.5]

DAY = dict(
    sun_az=120, sun_alt=40, tone_edges=[0.6, 0.86],
    sky_edges=SKY_EDGES,
    # cycle 13: the sky deepens faster behind the cap (was 184/158/132/110/92 blue steps) and the snow carries
    # less haze, so the cap reads clearly lighter than the sky at thumbnail size (ref-2: white snow, deep blue sky)
    sky=[(244, 232, 206), (226, 228, 214), (196, 218, 224), (156, 196, 222), (124, 174, 214),
         (100, 154, 204), (82, 136, 194), (68, 120, 184)],
    haze=(150, 172, 204), haze_amt=[0.0, 0.22, 0.42, 0.52], snow_haze=0.1,
    pal=dict(snow=[(186, 200, 230), (228, 236, 246), (252, 250, 242)],
             rock=[(70, 62, 104), (104, 82, 112), (146, 108, 120)],
             forest=[(30, 62, 70), (44, 82, 78), (70, 108, 84)],
             grass=[(74, 104, 80), (104, 130, 88), (140, 156, 100)]),
    water=(70, 128, 166), water_mix=0.36, water_dark=0.95, ripple=(240, 240, 228),
    bank=(30, 52, 50), tuft=(44, 70, 58),
)

NIGHT = dict(
    # designed night: the moon (upper right) lights the cone's right face; left face in moon-shadow
    sun_az=120, sun_alt=25, tone_edges=[0.55, 0.85], moon_light=True,
    sky_edges=SKY_EDGES,
    sky=[(92, 86, 140), (78, 74, 130), (64, 62, 118), (52, 50, 104), (42, 42, 90), (34, 34, 78),
         (26, 28, 66), (20, 22, 56)],
    haze=(80, 78, 132), haze_amt=[0.0, 0.18, 0.36, 0.46], snow_haze=0.3,
    pal=dict(snow=[(110, 116, 172), (172, 178, 220), (234, 236, 250)],
             rock=[(34, 30, 64), (52, 46, 88), (84, 76, 128)],
             forest=[(18, 24, 48), (24, 32, 58), (32, 42, 70)],
             grass=[(26, 32, 56), (34, 42, 68), (44, 52, 80)]),
    water=(44, 50, 104), water_mix=0.4, water_dark=1.0, ripple=(176, 180, 226),
    stars=True, star=(250, 246, 226),
    moon=(110.0, 11.6, 11.0), moon_xy=(0.12, 0.14), moon_col=(248, 242, 216), moon_halo=(60, 58, 112),
    bank=(14, 16, 36), tuft=(22, 24, 48),
    # Fujikawaguchiko's lake-shore houses: a few warm windows in irregular clusters on the far shore
    lights=dict(n=46, clusters=6, dmin=900, dmax=7000, hmax=1050, slope_max=9, radius=34, seed=4,
                colour=(255, 212, 140), glow=(70, 64, 92)),
)

NIGHT = T.moonlit(NIGHT)                  # cycle 4: the house moonlit palette (blue-teal, warm windows)
NIGHT = dict(NIGHT, moon_path_style="shimmer")   # c17: the glitter column read as a white conifer in the lake

DAWN = dict(
    sun_az=78, sun_alt=8, tone_edges=[0.3, 0.6],
    sky_edges=SKY_EDGES,
    sky=[(252, 216, 168), (248, 200, 162), (238, 186, 164), (218, 172, 172), (188, 160, 180),
         (154, 146, 182), (122, 128, 176), (96, 110, 164)],
    haze=(206, 170, 182), haze_amt=[0.0, 0.22, 0.42, 0.5], snow_haze=0.3,
    pal=dict(snow=[(162, 150, 198), (238, 196, 198), (255, 232, 214)],
             rock=[(70, 54, 96), (116, 70, 102), (176, 100, 108)],
             forest=[(32, 40, 70), (46, 54, 78), (70, 72, 88)],
             grass=[(64, 64, 86), (92, 86, 96), (130, 110, 108)]),
    water=(96, 98, 156), water_mix=0.42, water_dark=0.95, ripple=(252, 222, 196),
    bank=(36, 30, 56), tuft=(52, 42, 70),
)


CLUMPS = True    # cycle 13: shore grass in uneven clumps (terrain.clumped_tufts) instead of an even row of tufts


def extras(style):
    def f(img, sc, lab, ss):
        if CLUMPS:
            img = T.shore_bank(img, style["bank"], 0.968, seed=3, tufts=False)
            return T.clumped_tufts(img, style["tuft"], 0.968, seed=3)
        return T.shore_bank(img, style["bank"], 0.968, seed=3, tuft_color=style["tuft"])
    return f


def main():
    t0 = time.time()
    pass
    sc = T.Scene("fuji", fov=28.0, exag=1.3, summit_x=0.62, summit_y=0.20)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/fuji-h12.00-app.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/fuji-h21.00-app.png", extras(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.21
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/fuji.png", extras(DAWN))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
