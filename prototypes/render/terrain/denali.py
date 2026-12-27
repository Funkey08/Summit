"""Denali from Reflection Pond (Wonder Lake) as a screen-printed park poster.

references/denali/notes.md: from 46 km the massif is a broad snowy wall ~30 km wide filling the upper half,
the summit a little right of centre, ridges stepping down gently left and falling more steeply right; its
base hidden behind rounded brown/rust foothills streaked with snow, so the snow floats above them; a flat
tundra lowland (red and gold in late August) with the McKinley River's pale gravel bar in front (ref-1, ref-3).

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python denali.py [app] [wall]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    # cycle 6: tundra on EVERY slope below 1,300 m (a slope rule left red-gold blotches on the grey foothills),
    # so the foothills read as calm bands: grey rock ridges above, red-gold tundra below
    treeline=900, forest_slope=8, grass_slope=90, grass_below=1300,
    # late August: the massif white down to ~2,300 m, foothills bare with snow only in the high gullies
    snow=dict(line=2300, amp=160, wavelength_m=1500, slope_lo=48, slope_max=75, slope_m_per_deg=30,
              sun_az=180, aspect_m=150, seed=7),
    haze_km=[10.0, 30.0, 60.0], mode=11, min_area=6000, lake_tol=0.0,   # Reflection Pond: no mirror yet
    flat_tone={1: 1, 2: 1, 3: 1},                            # foothill rock, forest, tundra: one calm ink per haze step
    shade_clean=dict(area=0.03, elong=3.0, lit_area=0.012),  # snow light/shade as long facets (cycle 6 rule)
)

DAY = dict(
    sun_az=55, sun_alt=24, tone_edges=[0.45, 0.78],   # summer morning sun low in the north-east lights the north faces
    sky=[(226, 232, 236), (204, 220, 234), (176, 204, 230), (150, 186, 226), (124, 166, 218),
         (102, 146, 208), (84, 128, 198), (70, 112, 188)],
    sky_grad=[(232, 236, 234), (184, 208, 230), (118, 160, 214), (74, 112, 190)], sky_stops=[0, 0.12, 0.45, 1],
    haze=(176, 196, 222), haze_amt=[0.0, 0.12, 0.2, 0.28], snow_haze=0.15,
    pal=dict(snow=[(186, 202, 232), (226, 234, 246), (252, 252, 248)],
             rock=[(92, 84, 100), (130, 112, 112), (166, 140, 126)],
             forest=[(40, 58, 52), (52, 70, 58), (66, 84, 64)],
             grass=[(132, 70, 52), (164, 96, 58), (192, 132, 72)]),   # red-gold autumn tundra
    bank=(70, 46, 40), tuft=(150, 96, 60),
    water=(70, 112, 150), water_mix=0.36, water_dark=0.95, ripple=(240, 240, 228),
)

NIGHT = dict(
    sun_az=95, sun_alt=30, tone_edges=[0.55, 0.85], moon_light=True,
    stars=True, star=(250, 246, 226), n_stars=80,
    sky=DAY["sky"], haze=(56, 80, 104), haze_amt=[0.0, 0.16, 0.3, 0.4], snow_haze=0.25,
    pal=dict(snow=[(0, 0, 0)] * 3, rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    # moon upper left; moon_spread 150 swings its light round to the north-east (az ~60) so it falls on the
    # north faces we see (with the default spread it came from the south-east, behind the massif)
    moon=(120.0, 20.0, 10.0), moon_xy=(0.14, 0.14), moon_spread=150.0,
    bank=(14, 18, 28), tuft=(24, 30, 42),
    water=(30, 44, 64), water_mix=0.4, water_dark=1.0, ripple=(150, 170, 190),
)
NIGHT = T.moonlit(NIGHT, tone_edges=[0.22, 0.5])

DUSK = dict(
    # late-summer evening: the sun low in the north-west paints the massif rose and apricot over shadowed flats
    sun_az=300, sun_alt=5, tone_edges=[0.28, 0.58], shadow_below=2100, shadow_amp=150,   # foothills in shade
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(186, 156, 176), haze_amt=[0.0, 0.16, 0.28, 0.38], snow_haze=0.28,
    pal=dict(snow=[(126, 116, 170), (244, 190, 176), (255, 226, 200)],
             rock=[(70, 56, 86), (126, 86, 100), (176, 116, 108)],
             forest=[(40, 38, 64), (48, 46, 72), (60, 54, 80)],
             grass=[(70, 50, 72), (96, 64, 80), (126, 84, 88)]),
    bank=(42, 32, 54), tuft=(72, 52, 72),
    water=(96, 98, 156), water_mix=0.42, water_dark=0.95, ripple=(252, 222, 196),
)


def extras(style):
    def f(img, sc, lab, ss):
        return T.shore_bank(img, style["bank"], 0.965, seed=17, tuft_color=style["tuft"])
    return f


# ---- evening cycle 2: Denali culture at a glance (culture notes: moose in the pond, autumn tundra, black spruce):
# slender black spruce on the bank at right and magenta fireweed drifts along it.
import motifs as M  # noqa: E402
from PIL import ImageDraw  # noqa: E402

CULT = dict(day=dict(spruce=(28, 44, 36), spruce_lit=(52, 70, 50), moose=(52, 36, 30), antler=(176, 150, 110),
                     fire=[(206, 60, 140), (232, 96, 170)]),
            night=dict(spruce=(8, 12, 24), spruce_lit=(18, 26, 40), moose=(10, 10, 22), antler=(60, 62, 92),
                       fire=[(70, 40, 92), (90, 56, 110)]),
            dusk=dict(spruce=(34, 26, 44), spruce_lit=(60, 44, 62), moose=(36, 24, 34), antler=(170, 120, 110),
                      fire=[(196, 70, 130), (226, 110, 150)]))
_base_extras = extras


def moose(img, x, base, h, body, antler, face=1):
    W, H = img.size
    dr = ImageDraw.Draw(img)
    cx, yb, hh, s = x * W, base * H, h * H, face
    dr.polygon([(cx - 0.55 * hh * s, yb - 0.5 * hh), (cx - 0.5 * hh * s, yb - 0.85 * hh), (cx + 0.1 * hh * s, yb - 0.98 * hh),
                (cx + 0.35 * hh * s, yb - 0.85 * hh), (cx + 0.4 * hh * s, yb - 0.5 * hh)], fill=body)
    for lx in (-0.45, -0.3, 0.22, 0.34):
        dr.rectangle([cx + lx * hh * s - 0.035 * hh, yb - 0.55 * hh, cx + lx * hh * s + 0.035 * hh, yb], fill=body)
    hx = cx + 0.5 * hh * s
    dr.polygon([(cx + 0.3 * hh * s, yb - 0.9 * hh), (hx + 0.2 * hh * s, yb - 0.72 * hh), (hx + 0.26 * hh * s, yb - 0.6 * hh),
                (hx + 0.08 * hh * s, yb - 0.58 * hh), (cx + 0.32 * hh * s, yb - 0.66 * hh)], fill=body)
    for sgn in (-1, 1):
        ax = hx + sgn * 0.14 * hh
        dr.polygon([(hx, yb - 0.92 * hh), (ax - 0.08 * hh, yb - 1.08 * hh), (ax + 0.08 * hh, yb - 1.1 * hh),
                    (ax + 0.04 * hh, yb - 0.98 * hh)], fill=antler)


def extras(style):
    base = _base_extras(style)
    c = CULT["night"] if style.get("stars") else (CULT["dusk"] if style.get("sun_alt", 30) < 10 else CULT["day"])

    def f(img, sc, lab, ss):
        import numpy as np
        img = base(img, sc, lab, ss)
        W, H = img.size
        dr = ImageDraw.Draw(img)
        rng = np.random.default_rng(23)
        for cx in (0.18, 0.42, 0.63, 0.78):
            for _ in range(40):
                x = (cx + rng.normal(0, 0.035)) * W
                y = rng.uniform(0.972, 0.996) * H
                hs = H * rng.uniform(0.012, 0.022)
                dr.line([(x, y), (x, y - hs)], fill=c["fire"][int(rng.integers(2))], width=max(2, int(H / 330)))
        for x, h in [(0.90, 0.20), (0.955, 0.26), (0.985, 0.16)]:
            M.conifer(img, x, 0.99, h, c["spruce"], c["spruce_lit"], w=0.16)
        # (a moose was tried at x 0.10: at 50 px it read as a table; left out)
        return img
    return f


def main():
    t0 = time.time()
    # cycle 7 (lead review: "orange tundra bands heavy, fill the lower third"): zoom 17 -> 15.5 deg and put the
    # summit lower (0.26 -> 0.33), so the massif is bigger and the tundra is one thin band (scratch dn_var_c7.py, b)
    # cycle 9 (auditor set06: "fills the full width and is cut by the right edge"): fov 15.5 -> 20, summit
    # 0.58/0.33 -> 0.47/0.42: the wall falls to the foothills before the right edge with sky on both sides, and
    # the open sky above leaves room for a title (scratch c9_frame_var.py)
    sc = T.Scene("denali", fov=20.0, exag=1.0, summit_x=0.47, summit_y=0.42, dmax_km=70, d0=200.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/denali-h12.00-app.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/denali-h21.00-app.png", extras(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/denali.png", extras(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
