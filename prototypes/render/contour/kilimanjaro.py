"""Kilimanjaro from the Moshi plains as colour contour-line art.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python kilimanjaro.py [app] [wall]
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contour as C  # noqa: E402

# farmland and savanna greens, montane forest, heath olive, alpine-desert ochre and rust, violet lava, white ice
HYPS_DAY = [(700, (150, 170, 92)), (1400, (110, 150, 80)), (2000, (62, 120, 74)), (2800, (56, 108, 76)),
            (3300, (150, 160, 94)), (3800, (206, 176, 102)), (4300, (214, 148, 88)), (4800, (184, 110, 92)),
            (5300, (146, 116, 146)), (5700, (176, 168, 200)), (5900, (236, 238, 246))]
HYPS_NIGHT = [(700, (34, 50, 62)), (2000, (24, 50, 66)), (3300, (44, 62, 82)), (4300, (70, 66, 100)),
              (5300, (88, 84, 132)), (5900, (150, 156, 200))]

DAY = dict(
    step=100, hyps=HYPS_DAY, sun_az=80, sun_alt=50, sub=True, occ_ratio=1.6, occ_add=2000,
    shade=(96, 92, 150), light=(255, 244, 214), shade_amt=0.4, light_amt=0.25,
    snowrule=(5450, 30, (248, 250, 252), 0.9),
    haze=(200, 214, 226), haze_km=[8, 20, 40], haze_amt=[0.0, 0.06, 0.14, 0.24],
    line_mul=0.68, index_mul=0.56, lw=0.85, lw_index=1.25, ridge_mul=0.55, line_alpha=0.9, sky_steps=14,
    sky=[(96, 150, 210), (114, 164, 216), (136, 180, 222), (160, 196, 226), (186, 210, 228), (210, 222, 226),
         (232, 230, 216)], sky_bot=0.55,
    g_window=(60, 50, 50), g_trunk=(70, 52, 40), g_acacia=(92, 120, 60), g_elephant=(118, 112, 116),
    g_giraffe=(204, 150, 70), g_mud=(160, 104, 70), g_thatch=(200, 166, 96), g_shuka=(204, 40, 36),
    g_shadow=(40, 40, 30, 70), g_size=16)

NIGHT = dict(DAY, hyps=HYPS_NIGHT, sun_az=250, sun_alt=35,
             shade=(18, 20, 50), light=(170, 190, 232), shade_amt=0.45, light_amt=0.3,
             snowrule=(5450, 30, (196, 206, 240), 0.9),
             haze=(52, 60, 108), haze_amt=[0.0, 0.06, 0.14, 0.22],
             line_mul=1.25, line_add=(14, 22, 34), index_mul=1.45, index_add=(30, 40, 60), ridge_mul=1.0,
             ridge_add=(40, 50, 80), line_alpha=0.7,
             sky=[(12, 16, 44), (16, 22, 56), (22, 28, 68), (28, 36, 82), (38, 46, 96), (50, 58, 110), (64, 72, 122)],
             stars=520, moon=(0.86, 0.12, 14), moon_col=(252, 244, 214), moon_rings=[(36, 44, 92), (46, 54, 104)],
             g_window=(255, 200, 110), g_trunk=(26, 24, 36), g_acacia=(22, 34, 46), g_elephant=(40, 40, 58),
             g_giraffe=(60, 50, 60), g_mud=(54, 44, 60), g_thatch=(70, 62, 70), g_shuka=(110, 36, 50),
             g_zebra=(110, 110, 130), g_zebra_stripe=(20, 20, 30), g_shadow=(0, 0, 20, 70))

DAWN = dict(DAY, sun_az=95, sun_alt=10, shade=(110, 90, 150), light=(255, 210, 170), light_amt=0.4, shade_amt=0.35,
            snowrule=(5450, 30, (255, 226, 214), 0.9),
            sky=[(110, 124, 186), (150, 146, 196), (196, 166, 194), (236, 184, 176), (250, 204, 166), (252, 224, 182),
                 (252, 238, 206)], haze=(218, 196, 204))


def glyphs():
    g = []
    # the savanna foreground: an acacia at each frame edge, elephants, giraffes, zebras, a Maasai herder and huts
    fg = [("acacia", 0.06, 0.975, 3.0), ("acacia", 0.94, 0.975, 2.6), ("elephant", 0.22, 0.975, 1.3),
          ("elephant", 0.29, 0.98, 1.0), ("elephant", 0.34, 0.985, 0.7), ("giraffe", 0.80, 0.975, 1.5),
          ("giraffe", 0.85, 0.98, 1.2), ("zebra", 0.70, 0.985, 1.15), ("zebra", 0.735, 0.98, 1.05),
          ("maasai", 0.42, 0.985, 1.4), ("maasai", 0.44, 0.985, 1.3), ("hut", 0.13, 0.97, 1.1), ("hut", 0.16, 0.975, 0.9)]
    for i, (k, fx, fy, s) in enumerate(fg):
        g.append(dict(kind=k, fx=fx, fy=fy, size=s, check=False, seed=i + 1))
    # mid plain: scattered acacias, a herd and huts (kept only where ground is under them)
    mid = [("acacia", 0.10, 0.86, 0.9), ("acacia", 0.26, 0.85, 0.8), ("acacia", 0.47, 0.855, 0.7),
           ("acacia", 0.60, 0.85, 0.85), ("acacia", 0.74, 0.86, 0.8), ("acacia", 0.90, 0.855, 0.9),
           ("elephant", 0.53, 0.87, 0.5), ("elephant", 0.56, 0.872, 0.45), ("zebra", 0.36, 0.875, 0.6),
           ("hut", 0.66, 0.865, 0.5), ("hut", 0.68, 0.868, 0.45), ("acacia", 0.18, 0.80, 0.5), ("acacia", 0.83, 0.80, 0.5)]
    for i, (k, fx, fy, s) in enumerate(mid):
        g.append(dict(kind=k, fx=fx, fy=fy, size=s, seed=40 + i))
    return g


def bank(img, sc, st, ss, terr, wat):
    from PIL import ImageDraw
    W, H = img.size
    d = ImageDraw.Draw(img)
    y0 = int(H * 0.962)
    c = (176, 150, 84) if st is not NIGHT else (20, 24, 38)
    pts = [(0, H)] + [(x, y0 + 4 * ss * math.sin(x / (130.0 * ss) + 1.1)) for x in range(0, W + 8, 8)] + [(W, H)]
    d.polygon(pts, fill=c)
    return img


def main():
    t0 = time.time()
    # poster licence: heights x1.3 so Kibo stands as the hero over the plain
    sc = C.F.Scene("kilimanjaro", fov=26.0, exag=1.3, summit_x=0.56, summit_y=0.26, dmax_km=90, d0=25.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        C.render(sc, DAY, 2, (1280, 820), f"{C.OUT}/kilimanjaro-h12.00-app.png", glyphs(), bank)
        C.render(sc, NIGHT, 2, (1280, 820), f"{C.OUT}/kilimanjaro-h21.00-app.png", glyphs(), bank)
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.27
        sc.cast(3840, 2400)
        C.render(sc, DAWN, 1.5, (2560, 1600), f"{C.OUT}/wallpaper/kilimanjaro.png", glyphs(), bank)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
