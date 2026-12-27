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
    g_shadow=(30, 40, 60, 70), g_size=16)

NIGHT = dict(DAY, hyps=HYPS_NIGHT, sun_az=240, sun_alt=35,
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

DUSK = dict(DAY, sun_az=260, sun_alt=8, shade=(96, 80, 150), light=(255, 196, 150), light_amt=0.45, shade_amt=0.5,
            snowrule=(2950, 34, (255, 226, 214), 0.8),
            sky=[(92, 112, 176), (130, 132, 190), (176, 152, 196), (220, 170, 186), (244, 190, 170), (250, 212, 176),
                 (252, 230, 196)], water=(96, 110, 170), water_line=(250, 210, 196), haze=(214, 190, 206))


def glyphs():
    g = []
    # Riffelberg hotel and the Gornergrat rack railway near Riffelsee (real places)
    g += [dict(kind="train", lat=45.9850, lon=7.7700, size=0.9), dict(kind="chalet", lat=45.9880, lon=7.7745, size=1.1)]
    # Zermatt-side hamlets, larch stands (hidden automatically where the ridge in front covers them)
    g += cluster(45.9940, 7.7350, 14, 350, ["chalet", "larch", "chalet", "larch"], seed=3)
    g += cluster(46.0000, 7.7300, 12, 400, ["larch", "chalet", "larch"], seed=4)
    # foreground (screen placed): chalets on stone plinths, a Swiss flag, cows, larches at the frame edges
    g += [dict(kind="larch", fx=0.03, fy=0.99, size=3.2, check=False, seed=1),
          dict(kind="larch", fx=0.075, fy=0.995, size=2.5, check=False, seed=2),
          dict(kind="larch", fx=0.97, fy=0.99, size=3.0, check=False, seed=5),
          dict(kind="chalet", fx=0.14, fy=0.975, size=1.8, check=False),
          dict(kind="flag", fx=0.19, fy=0.975, size=1.6, check=False),
          dict(kind="cow", fx=0.26, fy=0.985, size=0.8, check=False),
          dict(kind="cow", fx=0.29, fy=0.98, size=0.7, check=False),
          dict(kind="cow", fx=0.86, fy=0.985, size=0.8, check=False),
          dict(kind="chalet", fx=0.91, fy=0.975, size=1.6, check=False)]
    # far shore meadow: grazing cows, a hut and larches (screen placed, kept only on dry ground)
    for i, (fx, fy, k) in enumerate([(0.24, 0.835, "cow"), (0.27, 0.83, "cow"), (0.33, 0.825, "larch"),
                                      (0.40, 0.82, "chalet"), (0.44, 0.825, "larch"), (0.52, 0.815, "cow"),
                                      (0.58, 0.82, "larch"), (0.62, 0.82, "chalet"), (0.47, 0.72, "larch"),
                                      (0.95, 0.86, "cow"), (0.12, 0.74, "larch"), (0.15, 0.745, "larch")]):
        g.append(dict(kind=k, fx=fx, fy=fy, size=0.45 if k != "cow" else 0.32, seed=20 + i))
    return g


def bank(img, sc, st, ss, terr, wat):
    from PIL import ImageDraw
    W, H = img.size
    d = ImageDraw.Draw(img)
    y0 = int(H * 0.965)
    c = (66, 108, 70) if st is not NIGHT else (14, 24, 36)
    pts = [(0, H)] + [(x, y0 + 5 * ss * math.sin(x / (110.0 * ss) + 0.7)) for x in range(0, W + 8, 8)] + [(W, H)]
    d.polygon(pts, fill=c)
    return img


def main():
    t0 = time.time()
    # framed right of the Riffelhorn shoulder so the title corner (upper left) stays open sky
    sc = C.F.Scene("matterhorn", fov=32.0, exag=1.0, summit_x=0.53, summit_y=0.2, dmax_km=40, d0=4.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        C.render(sc, DAY, 2, (1280, 820), f"{C.OUT}/matterhorn-h12.00-app.png", glyphs(), bank)
        C.render(sc, NIGHT, 2, (1280, 820), f"{C.OUT}/matterhorn-h21.00-app.png", glyphs(), bank)
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.25
        sc.cast(3840, 2400)
        C.render(sc, DUSK, 1.5, (2560, 1600), f"{C.OUT}/wallpaper/matterhorn.png", glyphs(), bank)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
