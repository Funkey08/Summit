"""Mount Kinabalu from Kundasang (Sabah) as a terrain poster.

references/kinabalu/notes.md: the grey granite crown of jagged spires (Low's Peak, South Peak, the Donkey's Ears)
above dark rainforest ridges; in front Kundasang's farm hills: small contour beds of bright green vegetables and
brown soil, white rain shelters, clusters of houses with red, green and blue tin roofs; Caribbean pines and
Araucaria on the near hill.

Run: TERRAIN_OUT=<dir> nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python kinabalu.py [app] [wall]
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    # montane rainforest up to ~3,300 m, then the bare granite crown; farm hills (grass) near Kundasang
    treeline=3300, forest_slope=55, grass_slope=30, grass_below=1900,
    snow=dict(line=6000, amp=60, wavelength_m=600, slope_lo=46, slope_max=58, slope_m_per_deg=20,
              sun_az=180, aspect_m=120, seed=3),
    haze_km=[3.0, 8.0, 14.0], mode=9, min_area=3000,
    flat_tone={2: 1, 3: 1},
    # (forest_smooth k 0.05 was tried: dropped stands turned to grey rock blotches on the farm hills; not kept)
    shade_clean=dict(area=0.01, elong=3.0, mats=[1]),
)

DAY = dict(
    # clear tropical morning (the crown is clear before the late-morning cloud)
    sun_az=110, sun_alt=50, tone_edges=[0.5, 0.82],
    sky_grad=[(236, 238, 226), (186, 214, 232), (108, 164, 218), (46, 104, 192)], sky_stops=[0, 0.1, 0.45, 1],
    sky=[(236, 238, 226), (210, 226, 230), (176, 206, 228), (146, 186, 224), (118, 164, 216),
         (96, 144, 206), (76, 126, 196), (60, 110, 188)],
    haze=(176, 200, 214), haze_amt=[0.0, 0.12, 0.24, 0.34], snow_haze=0.1,
    pal=dict(snow=[(196, 196, 206), (236, 236, 240), (252, 250, 244)],
             rock=[(96, 100, 110), (140, 144, 150), (190, 192, 192)],      # grey granite
             forest=[(24, 70, 48), (36, 92, 56), (58, 118, 64)],          # deep rainforest green
             grass=[(96, 150, 64), (128, 176, 76), (166, 198, 98)]),      # farm hills
    bank=(30, 66, 40), tuft=(92, 150, 70),
    cult=dict(beds=[(84, 150, 60), (120, 180, 70), (150, 110, 74), (100, 164, 80)], shelter=(236, 238, 236),
              wall=(240, 234, 222), roofs=[(196, 58, 48), (52, 130, 84), (58, 104, 172), (210, 120, 52)],
              window=None, pine=(30, 58, 40), pine_lit=(52, 86, 52)),
)

NIGHT = dict(
    sun_az=110, sun_alt=45, tone_edges=[0.5, 0.82], moon_light=False,
    stars=True, star=(250, 246, 226), n_stars=150,
    sky=DAY["sky"], haze=(56, 64, 110), haze_amt=[0.0, 0.14, 0.26, 0.36], snow_haze=0.2,
    pal=dict(snow=[(0, 0, 0)] * 3, rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    moon=(110.0, 40.0, 10.0), moon_xy=(0.84, 0.13),
    bank=(12, 16, 30), tuft=(24, 34, 52),
)
NIGHT = T.moonlit(NIGHT, tone_edges=[0.45, 0.78], moon_light=False, sun_az=110, sun_alt=45)
NIGHT = dict(NIGHT, pal=dict(NIGHT["pal"], rock=[(54, 56, 100), (96, 100, 152), (150, 154, 204)]),
             cult=dict(beds=[(30, 44, 64), (36, 52, 72), (40, 38, 62), (34, 48, 68)], shelter=(92, 96, 136),
                       wall=(56, 58, 88), roofs=[(60, 36, 60), (28, 50, 60), (34, 44, 84), (64, 46, 60)],
                       window=(255, 206, 132), pine=(10, 16, 30), pine_lit=(20, 28, 44)))

DUSK = dict(
    sun_az=260, sun_alt=6, tone_edges=[0.3, 0.6],
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(186, 156, 176), haze_amt=[0.0, 0.14, 0.26, 0.36], snow_haze=0.25,
    pal=dict(snow=[(150, 132, 180), (244, 196, 184), (255, 230, 206)],
             rock=[(84, 70, 100), (160, 120, 130), (230, 170, 140)],
             forest=[(36, 44, 60), (46, 56, 66), (60, 68, 72)],
             grass=[(70, 84, 70), (100, 108, 80), (136, 130, 92)]),
    bank=(30, 32, 46), tuft=(70, 80, 70),
    cult=dict(beds=[(70, 96, 66), (96, 116, 74), (118, 92, 80), (82, 106, 74)], shelter=(240, 214, 204),
              wall=(226, 200, 192), roofs=[(176, 70, 66), (60, 110, 86), (70, 96, 150), (200, 120, 70)],
              window=None, pine=(30, 32, 46), pine_lit=(50, 48, 60)),
)


def araucaria(dr, x, yb, h, c):
    """Norfolk/Cook pine: a tall narrow trunk with short level tiers (the near-hill landmark trees)."""
    tw = max(1.0, h * 0.03)
    dr.rectangle([x - tw, yb - h, x + tw, yb], fill=c["pine"])
    for i in range(7):
        f = 0.25 + 0.75 * i / 6
        y = yb - h * f
        hw = h * 0.16 * (1 - 0.8 * (f - 0.25) / 0.75)
        dr.polygon([(x - hw, y + h * 0.03), (x + hw, y + h * 0.03), (x, y - h * 0.035)],
                   fill=c["pine_lit"] if i % 2 else c["pine"])


def extras(style):
    c = style["cult"]

    def f(img, sc, lab, ss):
        W, H = img.size
        L = lab.astype(np.int32)
        mat = np.where((L >= 1) & (L < T.SKY0) & (L != T.WATER_L), (L - 1) // (3 * T.NH), -1)
        d = np.nan_to_num(sc.dist, nan=1e9)
        farm = (mat == T.GRASS) & (d < 6000)
        dr = ImageDraw.Draw(img)
        rng = np.random.default_rng(13)
        # contour vegetable beds: short wide parcels in rows, only where the whole parcel lies on farm ground
        fh = 0.006 * H
        ys = np.nonzero(farm.any(axis=1))[0]
        if len(ys):
            y = ys.min() + 0.01 * H
            while y < min(ys.max(), 0.93 * H) - fh:
                x = rng.uniform(0, 0.03) * W
                hrow = fh * (0.8 + 1.4 * (y - ys.min()) / max(1, ys.max() - ys.min()))
                while x < W:
                    w = W * rng.uniform(0.02, 0.05)
                    xa, xb, ya, yb_ = int(x), int(min(W - 1, x + w)), int(y), int(min(H - 1, y + hrow))
                    if rng.random() < 0.32 and xb > xa and farm[ya:yb_ + 1, xa:xb + 1].all():
                        col = c["shelter"] if rng.random() < 0.05 else c["beds"][int(rng.integers(len(c["beds"])))]
                        dr.rectangle([x, y, x + w - max(1, W * 0.0015), y + hrow - max(1, H * 0.001)], fill=col)
                    x += w
                y += hrow
        # Kundasang's houses: clusters of coloured tin roofs on the farm hills (nearest drawn last)
        yy, xx = np.nonzero(farm & (np.arange(H)[:, None] < 0.9 * H))
        houses = []
        if len(yy):
            for ci in rng.choice(len(yy), size=min(len(yy), 9), replace=False):
                cy, cx = yy[ci], xx[ci]
                s = 0.006 + 0.012 * (cy / H - 0.5)              # nearer (lower) clusters are bigger
                for _ in range(int(rng.integers(4, 10))):
                    houses.append((cy + rng.normal(0, 0.006 * H), cx + rng.normal(0, 0.018 * W), max(0.006, s) * W))
        for hy, hx, hw in sorted(houses):
            hx, hy = float(hx), float(hy)
            if not (0 <= int(hy) < H and 0 <= int(hx) < W and farm[int(hy), int(hx)]):
                continue
            wh, rh = hw * 0.55, hw * 0.35
            dr.rectangle([hx - hw / 2, hy - wh, hx + hw / 2, hy], fill=c["wall"])
            dr.polygon([(hx - hw * 0.6, hy - wh), (hx + hw * 0.6, hy - wh), (hx + hw * 0.35, hy - wh - rh),
                        (hx - hw * 0.35, hy - wh - rh)], fill=c["roofs"][int(rng.integers(len(c["roofs"])))])
            if c["window"] and rng.random() < 0.8:
                s_ = max(1.0, hw * 0.12)
                dr.rectangle([hx - s_, hy - wh * 0.7, hx + s_, hy - wh * 0.7 + s_ * 1.4], fill=c["window"])
        # Araucaria and pines framing the near hill at the left edge
        for x, h in [(0.04, 0.34), (0.1, 0.26), (0.92, 0.22)]:
            araucaria(dr, x * W, 0.985 * H, h * H, c)
        img = T.shore_bank(img, style["bank"], 0.975, seed=11, tufts=False)
        return T.clumped_tufts(img, style["tuft"], 0.975, seed=11)
    return f


FRAME = dict(fov=42.0, exag=1.2, summit_x=0.46, summit_y=0.30)


def main():
    t0 = time.time()
    sc = T.Scene("kinabalu", fov=FRAME["fov"], exag=FRAME["exag"], summit_x=FRAME["summit_x"],
                 summit_y=FRAME["summit_y"], dmax_km=40, d0=0.3)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/kinabalu-h12.00-app.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/kinabalu-h21.00-app.png", extras(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/kinabalu.png", extras(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
