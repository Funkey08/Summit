"""Table Mountain from Bloubergstrand across Table Bay as a screen-printed park poster.

references/table-mountain/notes.md: a dead-flat table of grey sandstone cliffs over dark olive-blue lower
slopes, Devil's Peak sharp on the left, Lion's Head a pointed cone on the right beyond Kloof Nek; 12-16 km
of open bay (turquoise near the shore, deep blue out); the city a thin pale ribbon on the far waterline;
a pale cream beach with white breakers in front (ref-2, ref-3, ref-6).

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python table_mountain.py [app] [wall]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    treeline=0, forest_slope=0,
    grass_slope=31, grass_below=1200,               # fynbos on everything but the cliffs (one calm ink)
    haze_km=[8.0, 16.0, 22.0], lake_tol=1.5, lake_max_m=40000, mode=9, min_area=1400,
    flat_tone={3: 1},
)
# cycle 7 (auditor: "blotchy patches like a traced photo"): fynbos as clean stands (box vote over 3% of the width,
# holes filled), cliff light/shade as a box vote over 3.5% (the face reads as one plane cut by Platteklip Gorge),
# regions under 4,000 px at 2x merged (scratch tm_var_c7.py, variant c)
LAND = dict(LAND, forest_smooth=dict(mat=T.GRASS, k=0.03, thr=0.5, min_area=0.002),
            tone_smooth=dict(k=0.035, mats=[T.ROCK]), min_area=4000)
# cycle 9 (lead review c8: "front ridge with a curled hook spur at x 175-200, y 440-470"): open the fynbos
# stands with a disk of 0.8% of the width, so thin tongues along the ridges go back to the cliff rock
LAND["forest_smooth"] = dict(LAND["forest_smooth"], open=0.008)
# night: the moon-lit tone left one pale round spot and one dark round patch on the table face; compact
# light/shade regions on the cliffs take the mid tone
LAND_NIGHT = dict(LAND, shade_clean=dict(area=0.01, elong=2.5, lit_area=0.01, mats=[T.ROCK]))

DAY = dict(
    sun_az=40, sun_alt=55, tone_edges=[0.55, 0.85],     # January noon sun from the north: the face is lit
    sky=[(236, 232, 214), (214, 226, 230), (186, 212, 230), (158, 196, 226), (132, 178, 220),
         (110, 160, 212), (92, 142, 202), (78, 126, 192)],
    sky_grad=[(232, 230, 214), (186, 212, 230), (124, 172, 218), (82, 130, 196)], sky_stops=[0, 0.1, 0.4, 1],
    haze=(168, 190, 214), haze_amt=[0.0, 0.25, 0.42, 0.52], snow_haze=0.2,
    pal=dict(rock=[(80, 90, 116), (102, 110, 134), (126, 132, 150)],
             forest=[(52, 70, 76), (62, 82, 80), (80, 98, 84)],
             grass=[(52, 72, 82), (66, 88, 86), (86, 104, 88)]),
    water=(44, 122, 156), water_mix=0.9, water_dark=1.0, ripple=(236, 244, 240),
    sand=(232, 218, 186), foam=(248, 248, 240), wet=(196, 180, 150),
)
# cycle 9 (auditor set10: "the lavender table is close in value to the sky at thumbnail size; darken the
# cliffs"): less haze at the table's distance and darker, warmer grey sandstone, so the table stands as one
# mid-dark plane against the pale horizon sky
DAY = dict(DAY, haze_amt=[0.0, 0.14, 0.2, 0.4],
           pal=dict(DAY["pal"], rock=[(62, 66, 84), (82, 84, 100), (108, 108, 120)],
                    grass=[(44, 62, 70), (56, 76, 76), (74, 92, 80)]))

NIGHT = dict(
    sun_az=40, sun_alt=35, tone_edges=[0.5, 0.82], moon_light=True,
    stars=True, star=(250, 246, 226), n_stars=70,
    sky=DAY["sky"], haze=(56, 80, 104), haze_amt=[0.0, 0.2, 0.36, 0.48], snow_haze=0.25,
    pal=dict(rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    water_mix=0.88, water_dark=1.0,
    moon=(150.0, 20.0, 10.0), moon_xy=(0.88, 0.14),
    # the city: a ribbon of warm windows on the low ground along the far shore (notes: the city as a thin
    # ribbon from the harbour to Sea Point), plus the cable-car top station's light is left out
    lights=dict(n=150, clusters=14, dmin=12000, dmax=24000, hmax=90, slope_max=8, radius=46, seed=8,
                colour=(255, 208, 136)),
    sand=(44, 44, 80), foam=(132, 134, 186), wet=(30, 30, 64),
)
NIGHT = T.moonlit(NIGHT, pal=dict(rock=[(44, 46, 92), (76, 80, 132), (122, 126, 178)],
                                  forest=[(16, 18, 44), (22, 24, 54), (28, 32, 64)],
                                  grass=[(22, 24, 54), (28, 32, 64), (38, 42, 78)]),
                  water=(28, 30, 82), ripple=(170, 172, 230))
# cycle 15 (lead c14: "dim, low contrast at thumbnail size"): the moonlit sandstone two steps lighter (the shade
# half of the table a clear mid violet, the lit half near the moon's halo) and a denser, brighter city ribbon
NIGHT = dict(NIGHT, pal=dict(NIGHT["pal"], rock=[(100, 102, 162), (134, 138, 198), (172, 176, 226)]),
             lights=dict(NIGHT["lights"], n=320, clusters=24))
NIGHT = dict(NIGHT, moon_path_style="shimmer")   # c17: the glitter column read as a white conifer in the bay

DUSK = dict(
    # summer evening: low sun from the west-north-west warms the table's front cliffs, the bay goes pink
    sun_az=290, sun_alt=6, tone_edges=[0.3, 0.6],
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(190, 156, 176), haze_amt=[0.0, 0.18, 0.32, 0.42], snow_haze=0.3,
    pal=dict(rock=[(84, 66, 104), (150, 96, 112), (218, 140, 116)],
             forest=[(54, 48, 78), (64, 56, 84), (78, 66, 90)],
             grass=[(56, 50, 80), (70, 60, 88), (88, 72, 94)]),
    water=(118, 112, 166), water_mix=0.8, water_dark=1.0, ripple=(252, 222, 196),
    sand=(214, 176, 160), foam=(252, 232, 214), wet=(170, 136, 140),
)


def beach(style):
    def f(img, sc, lab, ss):
        # the beach at Bloubergstrand: a wet-sand lip and a line of foam, then pale dry sand (no tufts)
        img = T.shore_bank(img, style["foam"], 0.905, seed=31, tufts=False)
        img = T.shore_bank(img, style["wet"], 0.925, seed=32, tufts=False)
        return T.shore_bank(img, style["sand"], 0.945, seed=33, tufts=False)
    return f


# ---- evening cycle 1: the colours of the place: warm grey-ochre Table Mountain sandstone, olive fynbos,
# Atlantic blue bay (the night and dusk keep their palettes)
DAY = dict(DAY,
           pal=dict(DAY["pal"], rock=[(80, 70, 72), (116, 100, 90), (156, 136, 110)],
                    forest=[(58, 80, 52), (80, 100, 60), (112, 122, 74)],
                    grass=[(58, 80, 52), (80, 100, 60), (112, 122, 74)]),
           water=(28, 116, 152), sand=(238, 216, 172), wet=(204, 178, 138))

import motifs as M  # noqa: E402
from PIL import ImageDraw  # noqa: E402

_base_beach = beach


def beach(style):
    """Noon adds Bloubergstrand's kitesurfers on the bay (kites as flat crescents, two lines to a rider on a board)
    and a red-and-white lifeguard hut on the sand: the beach the view is famous for."""
    base = _base_beach(style)
    if style is not DAY:
        return base

    def f(img, sc, lab, ss):
        img = base(img, sc, lab, ss)
        W, H = img.size
        dr = ImageDraw.Draw(img)
        lw = max(1, int(H / 900))
        for kx, ky, kw, col, rx, ry in [(0.22, 0.60, 0.05, (226, 70, 60), 0.25, 0.80),
                                         (0.47, 0.645, 0.035, (250, 196, 60), 0.49, 0.835),
                                         (0.78, 0.585, 0.045, (40, 170, 150), 0.74, 0.815)]:
            cx, cy, w = kx * W, ky * H, kw * W
            dr.arc([cx - w, cy - w * 0.35, cx + w, cy + w * 0.75], 195, 345, fill=col, width=max(2, int(0.011 * H)))
            px, py = rx * W, ry * H
            for sgn in (-1, 1):
                dr.line([(cx + sgn * w * 0.92, cy + w * 0.12), (px, py - 0.012 * H)], fill=(40, 44, 52), width=lw)
            dr.rectangle([px - 0.0025 * H, py - 0.016 * H, px + 0.0025 * H, py], fill=(30, 34, 40))       # rider
            dr.ellipse([px - 0.003 * H, py - 0.022 * H, px + 0.003 * H, py - 0.016 * H], fill=(30, 34, 40))
            dr.line([(px - 0.01 * H, py + 0.001 * H), (px + 0.01 * H, py - 0.001 * H)], fill=(250, 250, 244), width=lw * 2)
        # lifeguard hut on stilts on the dry sand
        hx, hy, hw = 0.86 * W, 0.985 * H, 0.05 * H
        for sx in (-0.4, 0.4):
            dr.line([(hx + sx * hw, hy), (hx + sx * hw, hy - 0.9 * hw)], fill=(120, 96, 70), width=lw * 2)
        dr.rectangle([hx - hw * 0.55, hy - 1.6 * hw, hx + hw * 0.55, hy - 0.9 * hw], fill=(244, 240, 230))
        dr.rectangle([hx - hw * 0.55, hy - 1.35 * hw, hx + hw * 0.55, hy - 1.15 * hw], fill=(214, 60, 50))
        dr.polygon([(hx - hw * 0.7, hy - 1.6 * hw), (hx, hy - 1.95 * hw), (hx + hw * 0.7, hy - 1.6 * hw)], fill=(214, 60, 50))
        return img
    return f


# ---- evening cycle 2: the night and the dusk wallpaper were empty bays. Both now carry Table Bay's ships at anchor
# (bulk carriers waiting for the harbour, notes [V]) and Bloubergstrand's lifeguard hut; the dusk keeps two late
# kitesurfers and its land in warm fynbos olive under the pink cliffs; at night the ships show deck lights.
DUSK = dict(DUSK, pal=dict(DUSK["pal"], forest=[(70, 62, 72), (92, 80, 78), (118, 100, 86)],
                           grass=[(70, 62, 72), (92, 80, 78), (118, 100, 86)]),
            water=(100, 110, 164),
            ship=dict(hull=(58, 46, 70), deck=(236, 206, 196), light=None),
            hut=dict(post=(96, 72, 74), wall=(240, 216, 206), red=(196, 76, 70)),
            kites=[(0.30, 0.79, 0.04, (226, 90, 80), 0.32, 0.88), (0.66, 0.765, 0.032, (250, 196, 90), 0.64, 0.87)])
NIGHT = dict(NIGHT, ship=dict(hull=(18, 18, 44), deck=(60, 62, 104), light=(255, 210, 140)),
             hut=dict(post=(30, 30, 56), wall=(92, 96, 146), red=(78, 46, 76)), kites=[])
_eve1_beach = beach
import numpy as np  # noqa: E402


def beach(style):
    base = _eve1_beach(style)
    if "ship" not in style:
        return base

    def f(img, sc, lab, ss):
        img = base(img, sc, lab, ss)
        W, H = img.size
        dr = ImageDraw.Draw(img)
        lw = max(1, int(H / 900))
        wat = (lab == T.WATER_L)
        rows = np.nonzero(wat.mean(axis=1) > 0.5)[0]
        yw = rows.min() / H if len(rows) else 0.74
        s = style["ship"]
        for sx, sdy, sw in [(0.58, 0.022, 0.07), (0.86, 0.03, 0.055), (0.12, 0.016, 0.045)]:
            cx, yb, w = sx * W, (yw + sdy) * H, sw * W
            hh = w * 0.11
            dr.polygon([(cx - w / 2, yb - hh), (cx + w / 2, yb - hh), (cx + w * 0.44, yb), (cx - w * 0.46, yb)],
                       fill=s["hull"])
            dr.rectangle([cx + w * 0.22, yb - hh - w * 0.12, cx + w * 0.4, yb - hh], fill=s["deck"])
            for k in (-0.3, -0.12, 0.06):
                dr.line([(cx + k * w, yb - hh), (cx + k * w, yb - hh - w * 0.1)], fill=s["hull"], width=lw)
            if s["light"]:
                for k in np.linspace(-0.42, 0.38, 7):
                    r = max(1.0, H / 700)
                    dr.ellipse([cx + k * w - r, yb - hh - r, cx + k * w + r, yb - hh + r], fill=s["light"])
                dr.rectangle([cx + w * 0.25, yb - hh - w * 0.08, cx + w * 0.37, yb - hh - w * 0.05], fill=s["light"])
        for kx, ky, kw, col, rx, ry in style.get("kites", []):
            cx, cy, w = kx * W, ky * H, kw * W
            dr.arc([cx - w, cy - w * 0.35, cx + w, cy + w * 0.75], 195, 345, fill=col, width=max(2, int(0.011 * H)))
            px, py = rx * W, ry * H
            for sgn in (-1, 1):
                dr.line([(cx + sgn * w * 0.92, cy + w * 0.12), (px, py - 0.012 * H)], fill=s["hull"], width=lw)
            dr.rectangle([px - 0.0025 * H, py - 0.016 * H, px + 0.0025 * H, py], fill=s["hull"])
            dr.ellipse([px - 0.003 * H, py - 0.022 * H, px + 0.003 * H, py - 0.016 * H], fill=s["hull"])
        h = style["hut"]
        hx, hy, hw = 0.86 * W, 0.985 * H, 0.05 * H
        for sx in (-0.4, 0.4):
            dr.line([(hx + sx * hw, hy), (hx + sx * hw, hy - 0.9 * hw)], fill=h["post"], width=lw * 2)
        dr.rectangle([hx - hw * 0.55, hy - 1.6 * hw, hx + hw * 0.55, hy - 0.9 * hw], fill=h["wall"])
        dr.rectangle([hx - hw * 0.55, hy - 1.35 * hw, hx + hw * 0.55, hy - 1.15 * hw], fill=h["red"])
        dr.polygon([(hx - hw * 0.7, hy - 1.6 * hw), (hx, hy - 1.95 * hw), (hx + hw * 0.7, hy - 1.6 * hw)], fill=h["red"])
        return img
    return f


# ---- evening cycle 3 (c21): the night shows Cape Town's lights along the far shore but the noon showed only fynbos
# there. The noon now draws the city bowl where the night lights are (the same low ground: 12-24 km, under 90 m,
# gentle slopes): one calm band of flat block facades in few colours (white, cream, sandstone, pale grey) seated
# on the shore, the City Bowl towers as a taller group under the table, gaps of green between suburbs (the
# Victoria Peak / Diamond Head skyline standard).
DAY = dict(DAY, city=dict(cols=[(246, 244, 238), (236, 226, 206), (214, 198, 172), (200, 202, 204),
                                (226, 214, 196)],
                          shade=0.86, cbd=(0.33, 0.47), seed=21, xmax=0.71))
_eve2_beach = beach
# the dusk wallpaper gets the same city band in warm dusk inks (rose-lit facades, violet shade)
DUSK = dict(DUSK, city=dict(cols=[(244, 214, 200), (232, 196, 184), (214, 176, 170), (198, 176, 186),
                                  (226, 200, 190)],
                            shade=0.8, cbd=(0.33, 0.47), seed=21, xmax=0.71))


def city_bowl(img, sc, lab, ss, spec):
    W, H = img.size
    k = H / 820.0                                          # app px -> render px
    rng = np.random.default_rng(spec.get("seed", 21))
    sp = NIGHT["lights"]
    terr = (lab >= 1) & (lab < T.WATER_L)
    d = np.nan_to_num(sc.dist, nan=1e12)
    h = np.nan_to_num(sc.h, nan=1e9)
    ok = terr & (d > sp["dmin"]) & (d < sp["dmax"]) & (h < sp["hmax"]) & (np.nan_to_num(sc.slope, nan=90) < sp["slope_max"])
    wat = lab == T.WATER_L
    cols = np.nonzero(ok.any(axis=0))[0]
    if not len(cols):
        return img
    # shore row per column: first water row below the lowest city row
    shore = np.full(W, -1)
    for x in cols:
        yb = np.nonzero(ok[:, x])[0].max()
        wr = np.nonzero(wat[yb:, x])[0]
        if len(wr) and wr[0] < 12 * k:
            shore[x] = yb + wr[0]
    dr = ImageDraw.Draw(img)
    x1 = min(int(cols.max()), int(spec.get("xmax", 1.0) * W))
    c0, c1 = spec["cbd"][0] * W, spec["cbd"][1] * W
    pal = spec["cols"]
    land = np.asarray(img)[shore[cols[0]] - int(14 * k), cols[0]].astype(float)  # the slope's own ink (haze)
    for row in (1, 0):                                     # back row up the slope first, then the shore row
        x = int(cols.min())
        while x < x1:
            bw = int(rng.uniform(7, 15) * k)
            if shore[x] < 0 or shore[min(W - 1, x + bw)] < 0:
                x += max(1, int(2 * k))
                continue
            if rng.random() < (0.16 if row else 0.07):     # a green gap between suburbs
                x += int(rng.uniform(6, 18) * k)
                continue
            base = int(min(shore[x], shore[min(W - 1, x + bw)])) + 1
            incbd = c0 < x < c1
            if row:                                        # up the slope: taller from the shore, so never floating
                bh = rng.uniform(14, 21) * k
            else:
                # c22 (lead: the city read as a thin pale speckle line): taller blocks, CBD towers to ~40 px
                bh = (rng.uniform(20, 40) if incbd and rng.random() < 0.75 else rng.uniform(6, 11)) * k
            col = pal[int(rng.integers(len(pal)))]
            if row:                                        # farther up: a step into the slope's haze
                col = tuple(int(0.72 * c + 0.28 * g) for c, g in zip(col, land))
            dr.rectangle([x, base - bh, x + bw - 1, base], fill=col)
            # the shaded side (sun from the left at noon): one flat darker step, a third of the width
            sh = tuple(int(c * spec["shade"]) for c in col)
            dr.rectangle([x + int(bw * 0.68), base - bh, x + bw - 1, base], fill=sh)
            if bh > 8 * k:                                  # towers: two faint window bands
                wc = tuple(int(c * 0.9) for c in col)
                for f in (0.3, 0.6):
                    yy = base - bh * f
                    dr.rectangle([x + k, yy, x + bw * 0.62, yy + k], fill=wc)
            x += bw + int(rng.uniform(0, 1.5) * k)
    return img


def beach(style):
    base = _eve2_beach(style)
    if "city" not in style:
        return base

    def f(img, sc, lab, ss):
        img = city_bowl(img, sc, lab, ss, style["city"])
        return base(img, sc, lab, ss)
    return f


def main():
    t0 = time.time()
    T.PEAKS["table-mountain"]["water"]["probe"] = (-33.86, 18.45)     # open Table Bay
    # cycle 5 poster licence: zoomed in from Bloubergstrand (fov 32 -> 24, a longer lens) and relief 1.15 ->
    # 1.3, so the massif fills the width from Devil's Peak to Lion's Head instead of a thin band under the sky
    sc = T.Scene("table-mountain", fov=24.0, exag=1.3, summit_x=0.33, summit_y=0.44, dmax_km=30, d0=8.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/table-mountain-h12.00-app.png", beach(DAY))
        T.render(sc, NIGHT, LAND_NIGHT, (1280, 820), 2, f"{T.OUT}/table-mountain-h21.00-app.png", beach(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/table-mountain.png", beach(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
