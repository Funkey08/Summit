"""Everest from Kala Patthar as colour contour-line art.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python everest.py [app] [wall]
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contour as C  # noqa: E402
from glyphs import cluster  # noqa: E402

# moraine olive and ochre, rust scree, violet-grey rock, pale violet high rock; snow and ice from the snow rule
HYPS_DAY = [(4800, (132, 150, 92)), (5100, (186, 170, 104)), (5400, (206, 148, 90)), (5700, (178, 116, 100)),
            (6000, (150, 128, 156)), (6300, (200, 198, 222)), (6700, (236, 238, 246)), (8849, (250, 250, 252))]
HYPS_NIGHT = [(4800, (34, 52, 62)), (5400, (60, 64, 88)), (5900, (74, 70, 110)), (6300, (130, 138, 186)),
              (6700, (170, 180, 222)), (8849, (196, 204, 238))]

DAY = dict(
    step=100, hyps=HYPS_DAY, sun_az=150, sun_alt=50, sub=True, occ_ratio=1.3, occ_add=400, snow_smooth=0.025, snow_min=0.004,
    shade=(90, 96, 160), light=(255, 246, 224), shade_amt=0.45, light_amt=0.25,
    # rock-by-slope (snow_smooth or rockrule) gave camouflage blobs here: plain hypsometric bands instead;
    # only the steep summit pyramid above 7600 m is bare dark rock (the black pyramid of the photos)
    rockrule=(7600, 38, (92, 80, 118), 0.8, 0.02),
    haze=(196, 212, 232), haze_km=[6, 12, 25], haze_amt=[0.0, 0.05, 0.1, 0.18],
    line_mul=0.68, index_mul=0.56, lw=0.85, lw_index=1.25, ridge_mul=0.55, line_alpha=0.9, sky_steps=14,
    sky=[(70, 120, 200), (86, 136, 208), (104, 152, 216), (126, 170, 222), (152, 190, 228), (180, 208, 232),
         (206, 222, 234)], sky_bot=0.45,
    g_window=(60, 56, 64), g_stone=(150, 140, 130), g_roof_np=[(60, 110, 170), (70, 140, 100), (180, 60, 50)],
    g_trunk=(70, 52, 40), g_yak=(52, 40, 36), g_stupa=(246, 242, 232), g_gold=(222, 170, 60),
    g_shadow=(30, 40, 60, 70), g_size=16)

NIGHT = dict(DAY, hyps=HYPS_NIGHT, sun_az=230, sun_alt=35, rockrule=(7600, 38, (40, 40, 72), 0.8, 0.02),
             shade=(18, 20, 50), light=(170, 190, 232), shade_amt=0.5, light_amt=0.3,
             
             haze=(52, 60, 108), haze_amt=[0.0, 0.05, 0.1, 0.16],
             line_mul=1.25, line_add=(14, 22, 34), index_mul=1.45, index_add=(30, 40, 60), ridge_mul=1.0,
             ridge_add=(40, 50, 80), line_alpha=0.7,
             sky=[(10, 14, 40), (14, 20, 52), (20, 26, 64), (26, 34, 78), (36, 44, 92), (48, 56, 106), (62, 70, 118)],
             stars=600, moon=(0.88, 0.1, 13), moon_col=(252, 244, 214), moon_rings=[(34, 42, 90), (44, 52, 102)],
             g_window=(255, 200, 110), g_stone=(56, 56, 78), g_roof_np=[(36, 52, 90), (36, 64, 70), (90, 40, 50)],
             g_trunk=(26, 24, 36), g_yak=(28, 26, 36), g_stupa=(150, 156, 190), g_gold=(150, 130, 90),
             g_shadow=(0, 0, 20, 70))

DUSK = dict(DAY, sun_az=260, sun_alt=10, rockrule=(7600, 38, (110, 74, 104), 0.8, 0.02), shade=(100, 90, 160), light=(255, 196, 150), light_amt=0.45, shade_amt=0.35,
            
            sky=[(80, 96, 170), (118, 120, 186), (166, 140, 190), (214, 160, 180), (240, 184, 166), (250, 206, 172),
                 (252, 226, 194)], haze=(212, 186, 204))


def glyphs():
    g = []
    # Gorak Shep lodges below Kala Patthar (real place; hidden if the slope in front covers it)
    g += cluster(27.9806, 86.8290, 8, 60, ["lodge"], seed=3, size=0.9)
    # foreground (screen placed): a cairn with prayer-flag strings, a small stupa, a yak caravan, lodges
    fg = [("cairn", 0.12, 0.975, 2.2), ("stupa", 0.27, 0.975, 1.6), ("yak", 0.70, 0.98, 0.9), ("yak", 0.75, 0.985, 0.85),
          ("yak", 0.80, 0.98, 0.8), ("lodge", 0.90, 0.975, 1.5), ("lodge", 0.36, 0.97, 1.2), ("cairn", 0.96, 0.98, 1.4)]
    for i, (k, fx, fy, s) in enumerate(fg):
        g.append(dict(kind=k, fx=fx, fy=fy, size=s, check=False, seed=i + 1))
    return g


def bank(img, sc, st, ss, terr, wat):
    from PIL import ImageDraw
    W, H = img.size
    d = ImageDraw.Draw(img)
    y0 = int(H * 0.962)
    c = (110, 100, 84) if st is not NIGHT else (20, 22, 36)
    pts = [(0, H)] + [(x, y0 + 4 * ss * math.sin(x / (100.0 * ss) + 0.3)) for x in range(0, W + 8, 8)] + [(W, H)]
    d.polygon(pts, fill=c)
    return img


def main():
    t0 = time.time()
    sc = C.F.Scene("everest", fov=37.0, exag=1.0, summit_x=0.55, summit_y=0.27, dmax_km=45, d0=25.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        C.render(sc, DAY, 2, (1280, 820), f"{C.OUT}/everest-h12.00-app.png", glyphs(), bank)
        C.render(sc, NIGHT, 2, (1280, 820), f"{C.OUT}/everest-h21.00-app.png", glyphs(), bank)
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.28
        sc.cast(3840, 2400)
        C.render(sc, DUSK, 1.5, (2560, 1600), f"{C.OUT}/wallpaper/everest.png", glyphs(), bank)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
