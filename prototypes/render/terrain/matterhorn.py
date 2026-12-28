"""Matterhorn from the Riffelsee (east shore) as a screen-printed park poster.

Run: nice uv run --with numpy --with pillow --with tifffile --with imagecodecs --with pyproj python matterhorn.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    treeline=2250, forest_slope=40, grass_slope=3.0, grass_below=2300,
    grass_above=(2300, 3050, 28),                 # alpine turf on the gentle ground below the moraines
    # August snowline (scene config): glaciers and gentle high slopes white, steep faces bare
    snow=dict(line=3300, amp=140, wavelength_m=1100, slope_lo=30, slope_max=52, slope_m_per_deg=24,
              sun_az=180, aspect_m=180, seed=11),
    haze_km=[1.2, 6.0, 11.0], lake_tol=1.2, lake_max_m=600, mode=9, min_area=700,
)

SKY_EDGES = [1.5, 4.5, 8.0, 11.5, 15.0, 18.5, 22.0]

DAY = dict(
    sun_az=140, sun_alt=50, tone_edges=[0.55, 0.84],
    sky_edges=SKY_EDGES,
    sky=[(240, 234, 214), (222, 230, 226), (196, 220, 230), (168, 204, 228), (140, 186, 222),
         (116, 166, 214), (96, 146, 204), (80, 128, 192)],
    haze=(160, 182, 212), haze_amt=[0.0, 0.2, 0.36, 0.5], snow_haze=0.2,
    pal=dict(snow=[(164, 182, 216), (226, 234, 244), (252, 251, 244)],
             rock=[(66, 64, 86), (110, 98, 104), (160, 138, 122)],
             forest=[(36, 60, 62), (52, 80, 70), (76, 104, 78)],
             grass=[(84, 98, 74), (116, 122, 82), (152, 150, 96)]),
    water=(56, 106, 150), water_mix=0.42, water_dark=0.94, ripple=(240, 240, 230),
    bank=(42, 50, 50), tuft=(60, 72, 62), heads=(246, 244, 232),
)

NIGHT = dict(
    sun_az=150, sun_alt=30, tone_edges=[0.5, 0.84], moon_light=True,     # moon-side face lit
    sky_edges=SKY_EDGES,
    sky=[(92, 86, 140), (78, 74, 130), (64, 62, 118), (52, 50, 104), (42, 42, 90), (34, 34, 78),
         (26, 28, 66), (20, 22, 56)],
    haze=(80, 78, 132), haze_amt=[0.0, 0.16, 0.32, 0.44], snow_haze=0.25,
    pal=dict(snow=[(118, 126, 184), (172, 178, 222), (224, 228, 248)],
             rock=[(30, 28, 60), (44, 40, 78), (62, 56, 100)],
             forest=[(18, 24, 48), (24, 32, 58), (32, 42, 70)],
             grass=[(26, 30, 58), (34, 40, 70), (44, 50, 82)]),
    water=(28, 32, 72), water_mix=0.42, water_dark=0.92, ripple=(176, 180, 226),
    stars=True, star=(250, 246, 226),
    moon=(283.0, 16.5, 11.0), moon_col=(248, 242, 216), moon_halo=(60, 58, 112),
    bank=(14, 16, 36), tuft=(22, 24, 48), heads=(150, 152, 196),
    lights=dict(clusters=0, groups=[(0.86, 0.733, 9, 0.035), (0.73, 0.742, 5, 0.02)], seed=6,
                colour=(255, 212, 140), glow=(52, 50, 92)),          # Riffelalp / Zermatt-side hotel windows
)

NIGHT = T.moonlit(NIGHT, tone_edges=[0.45, 0.8],  # cycle 4: house moonlit palette; Matterhorn keeps its own
                  # cycle 14: light from the day's south-east side (moon-side light from the frame's right put the
                  # pyramid in mid-violet shade); now its east face and snow field are the night's lightest values
                  # and the revealed left ridge stays dark
                  moon_light=False, sun_az=140, sun_alt=40)
NIGHT = dict(NIGHT, moon_path_style="shimmer")   # c17: the glitter column read as a white conifer in the lake
# tone edges so the near Riffelhorn wall stays dark and the pyramid is the lit focal shape

DAWN = dict(
    sun_az=75, sun_alt=6, tone_edges=[0.25, 0.55], shadow_below=3500, shadow_amp=170,
    sky_edges=SKY_EDGES,
    sky=[(250, 222, 186), (246, 208, 182), (232, 196, 186), (208, 184, 194), (176, 170, 198),
         (146, 154, 196), (118, 136, 188), (96, 118, 178)],
    haze=(170, 160, 194), haze_amt=[0.0, 0.2, 0.36, 0.48], snow_haze=0.25,
    pal=dict(snow=[(150, 150, 200), (246, 200, 190), (255, 228, 204)],
             rock=[(62, 56, 92), (168, 96, 92), (214, 130, 104)],
             forest=[(34, 40, 70), (48, 54, 80), (70, 70, 90)],
             grass=[(60, 62, 90), (84, 82, 100), (110, 104, 108)]),
    water=(80, 88, 150), water_mix=0.4, water_dark=0.95, ripple=(252, 222, 196),
    bank=(36, 32, 58), tuft=(52, 46, 74), heads=(250, 226, 214),
)


def cottongrass(img, style, seed=21):
    """Cottongrass in clumps of uneven size and depth along the shore (cycle 13; was heads on 12% of the
    grass-blade tips = one even row of dots): a few dense clumps, some sparse ones, nearer (lower) stems taller
    with bigger heads, each head a small upright tuft on a thin stem rooted in the bank."""
    W, H = img.size
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    stem = style["tuft"]
    head = style["heads"]
    shade = tuple(int(a * 0.82 + b * 0.18) for a, b in zip(head, stem))
    centres = []
    x = rng.uniform(0.0, 0.06)
    while x < 1.0:
        centres.append(x)
        x += rng.choice([rng.uniform(0.03, 0.07), rng.uniform(0.10, 0.22)], p=[0.45, 0.55])
    for cx in centres:
        size = rng.choice([3, 5, 8, 14], p=[0.3, 0.3, 0.25, 0.15])
        depth = rng.uniform(0.0, 1.0)                  # 0 = back of the bank, 1 = nearest
        for _ in range(size):
            dz = float(np.clip(depth + rng.normal(0, 0.12), 0, 1))
            bx = (cx + rng.normal(0, 0.012 + 0.004 * size / 8)) * W
            by = H * (0.978 + 0.03 * dz)
            hgt = H * (0.03 + 0.045 * dz) * rng.uniform(0.7, 1.15)
            lean = rng.normal(0.06, 0.12) * hgt
            tx, ty = bx + lean, by - hgt
            sw = max(1.0, H * 0.0016)
            dr.line([(bx, by), ((bx + tx) / 2 + lean * 0.1, (by + ty) / 2), (tx, ty)], fill=stem, width=int(sw))
            r = H * (0.0026 + 0.0026 * dz) * rng.uniform(0.85, 1.2)
            dr.ellipse([tx - r * 0.9, ty - r * 1.35, tx + r * 0.9, ty + r * 0.75], fill=shade)
            dr.ellipse([tx - r * 0.8, ty - r * 1.45, tx + r * 0.6, ty + r * 0.45], fill=head)
    return img


def extras(style):
    def f(img, sc, lab, ss):
        if COTTON and style.get("heads"):
            img = T.shore_bank(img, style["bank"], 0.95, seed=8, tuft_color=style["tuft"])
            return cottongrass(img, style)
        return T.shore_bank(img, style["bank"], 0.95, seed=8, tuft_color=style["tuft"], heads=style.get("heads"))
    return f


COTTON = True


class NearFlat:
    """Poster licence (cycle 13): the near ground (the Riffelhorn wall on the left) lowered toward the lake
    level so the wall frames the picture instead of filling a third of it (ref-1/ref-3: the left slope rises
    only to about mid-frame). Height above the lake is scaled by k inside d1 m of the eye, ramping back to the
    true height at d2 m; the far terrain (the Matterhorn, the ranges) is untouched."""

    def __init__(self, D, lat0, lon0, base, k=0.5, d1=1200.0, d2=3000.0):
        self.D, self.lat0, self.lon0, self.base = D, lat0, lon0, base
        self.k, self.d1, self.d2 = k, d1, d2
        self.lifts = D.lifts
        self.coslat = math.cos(math.radians(lat0))

    def __call__(self, la, lo):
        h = self.D(la, lo)
        dy = (np.asarray(la) - self.lat0) * 111195.0
        dx = (np.asarray(lo) - self.lon0) * 111195.0 * self.coslat
        d = np.hypot(dx, dy)
        t = np.clip((d - self.d1) / (self.d2 - self.d1), 0.0, 1.0)
        f = self.k + (1.0 - self.k) * (t * t * (3 - 2 * t))
        above = np.maximum(h - self.base, 0.0)
        return h - above * (1.0 - f)


NEAR = dict(k=0.5, d1=1200.0, d2=3000.0)


def scene():
    sc = T.Scene("matterhorn", fov=42.0, exag=1.0, summit_x=0.46, summit_y=0.27, dmax_km=40, d0=4.0)
    if NEAR:
        base = sc.lake if sc.lake is not None else sc.h0 - 1.7
        sc.D = NearFlat(sc.D, sc.view["lat"], sc.view["lon"], base + 2.0, **NEAR)
    return sc


# ---- evening cycle 1: the colours of the place + motifs. Summer Zermatt: grey-ochre gneiss on the Horn,
# bright alpine meadow greens, dark spruce/larch, a turquoise tarn; a hamlet of Valais chalets (dark larch wood
# on white stone, slate roofs) with a small white chapel and larches on the meadow at right.
import motifs as M  # noqa: E402

DAY = dict(DAY,
           sky=[(246, 238, 214), (226, 232, 226), (198, 222, 234), (166, 204, 232), (136, 184, 226),
                (110, 164, 218), (90, 144, 208), (72, 124, 196)],
           pal=dict(snow=[(168, 186, 222), (228, 236, 246), (254, 252, 244)],
                    rock=[(78, 70, 76), (132, 112, 100), (184, 160, 128)],
                    forest=[(28, 64, 50), (40, 86, 56), (66, 112, 60)],
                    grass=[(82, 124, 58), (122, 160, 66), (170, 192, 92)]),
           water=(40, 132, 156), bank=(36, 62, 38), tuft=(70, 108, 48),
           cult=dict(meadow=(92, 136, 58), wood=(112, 62, 40), wood_shade=(80, 44, 32), stone=(236, 230, 214),
                     roof=(86, 84, 92), window=(40, 30, 28), chapel=(246, 242, 230), chapel_shade=(204, 200, 196),
                     larch=(44, 86, 52), larch_lit=(92, 132, 60)))
NIGHT = dict(NIGHT,
             pal=dict(NIGHT["pal"], grass=[(20, 40, 50), (28, 52, 62), (40, 66, 74)],
                      forest=[(12, 28, 40), (18, 38, 50), (26, 50, 60)]),
             water=(26, 36, 90), bank=(10, 20, 28), tuft=(18, 34, 44),
             cult=dict(meadow=(22, 42, 52), wood=(36, 28, 44), wood_shade=(26, 20, 36), stone=(90, 92, 140),
                       roof=(30, 30, 62), window=(255, 204, 128), chapel=(150, 152, 204), chapel_shade=(96, 98, 150),
                       larch=(14, 26, 38), larch_lit=(24, 40, 54)))
DAWN = dict(DAWN,
            pal=dict(DAWN["pal"], forest=[(34, 56, 58), (48, 74, 64), (74, 96, 72)],
                     grass=[(62, 88, 66), (96, 116, 76), (150, 140, 96)]),
            water=(64, 104, 150), bank=(30, 40, 44), tuft=(48, 64, 58),
            cult=dict(meadow=(58, 80, 60), wood=(92, 52, 50), wood_shade=(66, 38, 44), stone=(236, 206, 196),
                      roof=(76, 66, 90), window=(40, 30, 40), chapel=(248, 224, 214), chapel_shade=(196, 170, 182),
                      larch=(48, 56, 66), larch_lit=(84, 84, 86)))

_base_extras = extras


def extras(style):
    base = _base_extras(style)

    def f(img, sc, lab, ss):
        c = style["cult"]
        top = M.knoll(img, 0.66, 1.08, 0.855, 0.97, c["meadow"], seed=4)
        for x, h in [(0.69, 0.09), (0.995, 0.12)]:
            M.conifer(img, x, top(x) + 0.01, h, c["larch"], c["larch_lit"])
        M.chalet(img, 0.79, top(0.79) + 0.012, 0.06, c["wood"], c["wood_shade"], c["stone"], c["roof"], c["window"])
        M.chapel(img, 0.86, top(0.86) + 0.008, 0.11, c["chapel"], c["chapel_shade"], c["roof"])
        M.chalet(img, 0.94, top(0.94) + 0.012, 0.07, c["wood"], c["wood_shade"], c["stone"], c["roof"], c["window"])
        M.chalet(img, 0.735, top(0.735) + 0.014, 0.045, c["wood"], c["wood_shade"], c["stone"], c["roof"], c["window"])
        M.conifer(img, 0.83, top(0.83) + 0.02, 0.07, c["larch"], c["larch_lit"])
        return base(img, sc, lab, ss)
    return f


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/matterhorn-h12.00-app.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/matterhorn-h21.00-app.png", extras(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.28
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/matterhorn.png", extras(DAWN))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
