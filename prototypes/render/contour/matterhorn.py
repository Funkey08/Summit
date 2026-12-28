"""The Matterhorn from Riffelsee as colour contour-line art.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python matterhorn.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contour as C  # noqa: E402
from glyphs import cluster  # noqa: E402

HYPS_DAY = [(1600, (70, 126, 84)), (2200, (90, 146, 86)), (2600, (118, 164, 92)), (2850, (156, 178, 98)),
            (3000, (204, 184, 104)), (3200, (212, 156, 92)), (3450, (190, 118, 92)), (3700, (150, 116, 140)),
            (4100, (160, 148, 184)), (4478, (204, 200, 222))]
HYPS_NIGHT = [(1600, (24, 50, 66)), (2600, (32, 64, 78)), (3000, (56, 70, 94)), (3450, (76, 68, 106)),
              (4100, (104, 100, 150)), (4478, (140, 140, 190))]

DAY = dict(
    step=100, hyps=HYPS_DAY, sun_az=135, sun_alt=45,
    shade=(92, 92, 150), light=(255, 246, 220), shade_amt=0.45, light_amt=0.28,
    snowrule=(3300, 24, (246, 248, 252), 0.85),
    water=(70, 130, 170), water_line=(190, 222, 236), water_k=18.0, water_alpha=0.6, lake_tol=3.0, lake_max_m=600,
    haze=(196, 214, 230), haze_km=[3, 9, 18], haze_amt=[0.0, 0.06, 0.14, 0.24],
    line_mul=0.68, index_mul=0.56, lw=0.85, lw_index=1.25, ridge_mul=0.55, line_alpha=0.9, sky_steps=14,
    sky=[(96, 150, 214), (112, 164, 220), (132, 178, 226), (154, 194, 230), (178, 208, 232), (200, 220, 232),
         (222, 230, 230)], sky_bot=0.5,
    g_wall=(238, 230, 214), g_window=(60, 56, 64), g_stone=(150, 146, 140), g_timber=(110, 64, 40),
    g_roof_ch=(96, 92, 96), g_tree=[(60, 112, 66)], g_larch=[(56, 104, 64), (78, 122, 66), (196, 162, 60)],
    g_trunk=(80, 56, 44), g_cow=(120, 72, 48), g_train=(196, 40, 36), g_pole=(220, 220, 220),
    g_shadow=(30, 40, 60, 70), g_size=16,
    # the Riffelhorn above the lake is a dark rock crag in the photos, not a green slope (audit c2)
    calm_near=dict(frac=0.3, h_min=2790, col=(98, 88, 86), amt=0.7))

NIGHT = dict(DAY, calm_near=dict(frac=0.3, h_min=2790, col=(30, 32, 50), amt=0.6),
             hyps=HYPS_NIGHT, sun_az=240, sun_alt=35, g_flag_red=(150, 40, 48), g_flag_white=(206, 208, 226),
             shade=(18, 20, 50), light=(170, 190, 232), shade_amt=0.5, light_amt=0.3,
             snowrule=(3300, 24, (176, 190, 230), 0.8),
             water=(26, 40, 80), water_line=(110, 130, 196), water_alpha=0.55,
             haze=(52, 60, 108), haze_amt=[0.0, 0.06, 0.14, 0.22],
             line_mul=1.25, line_add=(14, 22, 34), index_mul=1.45, index_add=(30, 40, 60), ridge_mul=1.0,
             ridge_add=(40, 50, 80), line_alpha=0.7,
             sky=[(12, 16, 44), (16, 22, 56), (22, 28, 68), (28, 36, 82), (38, 46, 96), (50, 58, 110), (64, 72, 122)],
             stars=480, moon=(0.85, 0.13, 14), moon_col=(252, 244, 214), moon_rings=[(36, 44, 92), (46, 54, 104)],
             g_wall=(64, 64, 92), g_window=(255, 206, 120), g_stone=(56, 56, 78), g_timber=(46, 34, 44),
             g_roof_ch=(40, 40, 60), g_larch=[(20, 38, 50), (26, 46, 56)], g_trunk=(30, 26, 40), g_cow=(50, 40, 50),
             g_train=(120, 40, 50), g_pole=(120, 120, 150), g_shadow=(0, 0, 20, 70))

DUSK = dict(DAY, sun_az=255, sun_alt=16, shade=(110, 96, 160), light=(255, 206, 160), light_amt=0.4, shade_amt=0.3,
            snowrule=(3300, 24, (255, 230, 220), 0.8),
            sky=[(92, 112, 176), (130, 132, 190), (176, 152, 196), (220, 170, 186), (244, 190, 170), (250, 212, 176),
                 (252, 230, 196)], water=(96, 110, 170), water_line=(250, 210, 196), haze=(214, 190, 206))


def glyphs():
    g = []
    # Riffelberg hotel and the Gornergrat rack railway near Riffelsee (real places)
    g += [dict(kind="train", lat=45.9850, lon=7.7700, size=0.9), dict(kind="chalet", lat=45.9880, lon=7.7745, size=1.1)]
    # Zermatt-side hamlets, larch stands (hidden automatically where the ridge in front covers them)
    g += cluster(45.9940, 7.7350, 14, 350, ["chalet", "larch", "chalet", "larch"], seed=3)
    g += cluster(46.0000, 7.7300, 12, 400, ["larch", "chalet", "larch"], seed=4)
    # framing larches at the bottom corners only; the life sits on the far meadow and shores, grouped and bigger
    g += [dict(kind="larch", fx=0.03, fy=0.99, size=3.2, check=False, seed=1),
          dict(kind="larch", fx=0.075, fy=0.995, size=2.5, check=False, seed=2),
          dict(kind="larch", fx=0.97, fy=0.99, size=3.0, check=False, seed=5)]
    # far-shore meadow (the Riffelalp side): a chalet hamlet on stone plinths with the Swiss flag, a herd of cows,
    # golden and green larches; back items smaller
    mead = [(0.20, 0.835, "larch", 1.0), (0.225, 0.838, "larch", 0.8), (0.30, 0.83, "cow", 0.75),
            (0.335, 0.835, "cow", 0.7), (0.36, 0.828, "cow", 0.6), (0.43, 0.818, "chalet", 1.0),
            (0.465, 0.822, "chalet", 1.15), (0.50, 0.816, "chalet", 0.9), (0.535, 0.822, "flag", 1.2),
            (0.455, 0.805, "larch", 0.9), (0.40, 0.81, "larch", 0.8), (0.58, 0.82, "larch", 1.0),
            (0.615, 0.818, "cow", 0.55), (0.64, 0.815, "cow", 0.5), (0.66, 0.812, "larch", 0.75)]
    for i, (fx, fy, k, s) in enumerate(sorted(mead, key=lambda t: t[1])):
        g.append(dict(kind=k, fx=fx, fy=fy, size=s, seed=20 + i))
    # right shore: a chalet pair with cows; left slope: a larch stand and the Gornergrat train on the hillside
    for i, (fx, fy, k, s) in enumerate([(0.905, 0.862, "chalet", 1.2), (0.94, 0.858, "chalet", 1.0),
                                         (0.875, 0.868, "cow", 0.7), (0.12, 0.74, "larch", 0.8),
                                         (0.15, 0.745, "larch", 0.7), (0.135, 0.735, "larch", 0.6)]):
        g.append(dict(kind=k, fx=fx, fy=fy, size=s, seed=60 + i))
    return g


# c4: the near Riffelhorn slope is cut below a gentle shoulder line so the title corner (left 45% x top 30%) is sky
_CEIL = [(0.0, 0.37), (0.12, 0.41), (0.24, 0.47), (0.33, 0.54), (0.42, 0.62)]


def bank(img, sc, st, ss, terr, wat):
    from PIL import ImageDraw
    W, H = img.size
    d = ImageDraw.Draw(img)
    y0 = int(H * 0.965)
    c = (66, 108, 70) if st is not NIGHT else (14, 24, 36)
    pts = [(0, H)] + [(x, y0 + 5 * ss * math.sin(x / (110.0 * ss) + 0.7)) for x in range(0, W + 8, 8)] + [(W, H)]
    d.polygon(pts, fill=c)
    return img


NIGHT["snow_hyps"] = HYPS_DAY   # c5: judge snow on the day ramp (no lines or band steps on night snow)


def main():
    t0 = time.time()
    # framed right of the Riffelhorn shoulder so the title corner (upper left) stays open sky
    sc = C.F.Scene("matterhorn", fov=32.0, exag=1.0, summit_x=0.53, summit_y=0.2, dmax_km=40, d0=4.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        C.ceiling(sc, _CEIL, 0.3)
        C.render(sc, DAY, 2, (1280, 820), f"{C.OUT}/matterhorn-h12.00-app.png", glyphs(), bank)
        C.render(sc, NIGHT, 2, (1280, 820), f"{C.OUT}/matterhorn-h21.00-app.png", glyphs(), bank)
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.25
        sc.cast(3840, 2400)
        C.ceiling(sc, _CEIL, 0.3)
        C.render(sc, DUSK, 1.5, (2560, 1600), f"{C.OUT}/wallpaper/matterhorn.png", glyphs(), bank)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
