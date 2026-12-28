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
    moon=(110.0, 11.6, 11.0), moon_xy=(0.86, 0.14), moon_col=(248, 242, 216), moon_halo=(60, 58, 112),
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


# ---- evening cycle 1: the colours of the place + motifs (user: "terrain posters in more colour ... tell at a
# glance what country it is"). Late-spring Kawaguchiko: red-brown volcanic scoria on the cone, fresh greens on
# the Aokigahara/Kawaguchi slopes, a jade lake, warm sky foot; a Chureito-style vermilion pagoda among cherry
# blossom on a headland, low tiled roofs on the shore (no evergreens on the lake shore).
import motifs as M  # noqa: E402

DAY = dict(DAY,
           sky=[(252, 236, 204), (240, 236, 214), (206, 226, 228), (160, 204, 230), (124, 180, 224),
                (98, 158, 214), (78, 138, 204), (62, 120, 194)],
           haze=(170, 196, 206), haze_amt=[0.0, 0.18, 0.36, 0.46],
           pal=dict(snow=[(176, 196, 232), (230, 238, 248), (254, 252, 244)],
                    rock=[(108, 60, 62), (156, 88, 70), (198, 128, 90)],
                    forest=[(30, 78, 56), (48, 108, 62), (86, 146, 72)],
                    grass=[(78, 128, 62), (118, 166, 74), (168, 196, 98)]),
           water=(48, 140, 158), water_mix=0.4, bank=(34, 66, 40), tuft=(70, 116, 52),
           cult=dict(knoll=(52, 96, 48), body=(214, 64, 42), roof=(52, 44, 52), trim=(150, 40, 34),
                     wall=(244, 236, 216), house_roof=(70, 72, 88), dark=(90, 60, 48),
                     trunk=(74, 48, 48), lit=(252, 204, 214), shade=(232, 150, 172)))
NIGHT = dict(NIGHT,
             pal=dict(NIGHT["pal"], rock=[(52, 30, 70), (78, 46, 96), (112, 70, 126)],
                      forest=[(12, 30, 44), (18, 42, 56), (26, 56, 66)],
                      grass=[(20, 40, 52), (28, 52, 64), (40, 66, 76)]),
             water=(26, 40, 92), bank=(10, 20, 30), tuft=(20, 36, 48),
             cult=dict(knoll=(14, 26, 38), body=(120, 44, 64), roof=(16, 14, 34), trim=(86, 30, 54),
                       wall=(255, 206, 132), house_roof=(22, 20, 44), dark=(40, 30, 50),
                       trunk=(26, 20, 40), lit=(178, 150, 204), shade=(118, 96, 160)))
DAWN = dict(DAWN,
            pal=dict(DAWN["pal"], rock=[(84, 50, 88), (138, 76, 96), (196, 112, 104)],
                     forest=[(36, 64, 60), (54, 88, 68), (92, 116, 80)],
                     grass=[(66, 94, 70), (100, 120, 80), (150, 142, 100)]),
            water=(74, 110, 160), bank=(32, 40, 46),
            cult=dict(knoll=(46, 66, 56), body=(206, 70, 60), roof=(48, 38, 60), trim=(150, 48, 52),
                      wall=(240, 214, 200), house_roof=(70, 60, 88), dark=(92, 62, 70),
                      trunk=(70, 46, 60), lit=(255, 214, 220), shade=(222, 150, 176)))

_base_extras = extras


def extras(style):
    base = _base_extras(style)

    def f(img, sc, lab, ss):
        img = base(img, sc, lab, ss)
        c = style["cult"]
        W, H = img.size
        r = H / W / (820 / 1280)            # wallpaper (16:10) vs app crop: keep motifs the same share of H
        top = M.knoll(img, -0.04, 0.36, 0.885, 0.975, c["knoll"], seed=2)
        for i, (x, h) in enumerate([(0.02, 0.10), (0.21, 0.085), (0.27, 0.06), (0.10, 0.075)]):
            if i == 3:
                continue
            M.blossom_tree(img, x, top(x) + 0.01, h, c["trunk"], c["lit"], c["shade"], seed=10 + i)
        M.pagoda(img, 0.12, top(0.12) + 0.004, 0.19, c["body"], c["roof"], c["trim"])
        M.blossom_tree(img, 0.165, top(0.165) + 0.012, 0.07, c["trunk"], c["lit"], c["shade"], seed=21)
        M.blossom_tree(img, 0.065, top(0.065) + 0.012, 0.065, c["trunk"], c["lit"], c["shade"], seed=22)
        # low tiled roofs along the right shore, among blossom, on the bank
        for x, w in [(0.80, 0.07), (0.865, 0.055), (0.925, 0.075)]:
            M.jp_house(img, x, 0.972, w, c["wall"], c["house_roof"], c["dark"])
        for x, h, s in [(0.775, 0.06, 31), (0.88, 0.05, 32), (0.95, 0.07, 33)]:
            M.blossom_tree(img, x, 0.978, h, c["trunk"], c["lit"], c["shade"], seed=s)
        img = T.shore_bank(img, style["bank"], 0.985, seed=7, tufts=False)
        return img
    return f


# ---- evening cycle 2 (lead fault: "the lowlands are a flat green haze band"): the far shore between the lake and
# the forest skirt becomes Fujiyoshida/Kawaguchi country: a patchwork of rice and tea fields, wooded knolls in a
# darker value step, and clusters of low houses with grey-blue tiled roofs grown among them (no rows). Drawn only
# on the shore band's own forest/grass pixels, before the motifs, so the knoll, pagoda and bank stay in front.
LOW = dict(
    DAY=dict(fields=[(122, 164, 86), (106, 152, 80), (140, 174, 94), (94, 140, 76)], wood=(44, 98, 60),
             wall=(236, 230, 212), roof=(84, 92, 112), roof2=(150, 86, 64), window=None),
    NIGHT=dict(fields=[(26, 50, 62), (32, 58, 70), (22, 44, 56), (36, 62, 74)], wood=(10, 26, 38),
               wall=(44, 52, 76), roof=(16, 18, 38), roof2=(30, 24, 44), window=(255, 206, 132)),
    DAWN=dict(fields=[(110, 118, 84), (92, 108, 78), (138, 128, 96), (78, 96, 72)], wood=(40, 60, 58),
              wall=(232, 206, 196), roof=(72, 64, 92), roof2=(150, 84, 82), window=None),
)
_eve1_extras = extras
# evening cycle 3 (c21): the night's automatic window specks (drawn before the fields) were half covered by the new
# far-shore patchwork, so they read as stray dots in the fields; now only the new house clusters are lit (most
# houses one warm window with a small warm step on the wall), and the automatic specks are off.
LOW["NIGHT"] = dict(LOW["NIGHT"], win_p=0.85, glow=(122, 96, 92))
NIGHT = dict(NIGHT, lights=None)


def lowlands(img, lab, pal, seed=5):
    import numpy as np
    from PIL import ImageDraw
    W, H = img.size
    lab = lab.astype(np.int32)
    wat = lab == T.WATER_L
    rows = np.nonzero(wat.mean(axis=1) > 0.5)[0]
    if not len(rows):
        return img
    yw = int(rows.min())
    mat = np.where((lab >= 1) & (lab < T.SKY0) & ~wat, (lab - 1) // (3 * T.NH), -1)
    land = (mat == T.FOREST) | (mat == T.GRASS)
    y0, y1 = int(yw - 0.085 * H), int(yw - 0.006 * H)
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)

    def ok(xa, ya, xb, yb):
        xa, xb = max(0, int(xa)), min(W - 1, int(xb))
        ya, yb = max(0, int(ya)), min(H - 1, int(yb))
        return xb > xa and yb >= ya and land[ya:yb + 1, xa:xb + 1].all()
    # field patchwork: wide, short parcels in loose rows (perspective), colours one small step off the band's green
    fh = H * 0.006
    y = y0 + 0.45 * (y1 - y0)
    while y < y1 - fh:
        x = rng.uniform(0, W * 0.03)
        hrow = fh * (0.8 + 0.6 * (y - y0) / max(1, y1 - y0))
        while x < W:
            w = W * rng.uniform(0.025, 0.06)
            if rng.random() < 0.4 and ok(x, y, x + w, y + hrow):
                dr.rectangle([x, y, x + w - max(1, W * 0.0015), y + hrow - max(1, H * 0.0009)],
                             fill=pal["fields"][int(rng.integers(len(pal["fields"])))])
            x += w
        y += hrow
    # wooded knolls: domes in a darker value step rising out of the band (base on the band, so grounded)
    knolls = []
    for _ in range(14):
        cx, w = rng.uniform(0, W), W * rng.uniform(0.06, 0.13)
        yb = rng.uniform(y0 + 0.55 * (y1 - y0), y1)
        hh = H * rng.uniform(0.018, 0.032)
        if ok(cx - w / 2, yb - 2, cx + w / 2, yb):
            xs = np.linspace(cx - w / 2, cx + w / 2, 32)
            top = yb - hh * np.sin(np.linspace(0, np.pi, 32)) ** 0.6
            dr.polygon(list(zip(xs, top)) + [(cx + w / 2, yb), (cx - w / 2, yb)], fill=pal["wood"])
            knolls.append((cx, yb, w))
            if len(knolls) >= 5:
                break
    land = land.copy()
    # house clusters grown at the knolls' feet and among the fields (tight groups, varied widths, tiled roofs);
    # drawn nearest-last so lower (nearer) houses overlap the ones behind
    centres = [(cx + rng.choice([-0.4, 0.4]) * w, yb) for cx, yb, w in knolls]
    centres += [(rng.uniform(0.35, 0.95) * W, rng.uniform(y0 + 0.6 * (y1 - y0), y1 - 0.008 * H)) for _ in range(2)]
    houses = []
    for cx, cy in centres:
        for _ in range(int(rng.integers(4, 9))):
            hw = W * rng.uniform(0.007, 0.012)
            houses.append((cy + rng.normal(0, H * 0.004), cx + rng.normal(0, W * 0.012), hw))
    for yb, x, hw in sorted(houses):
        if True:
            yb = min(yb, y1)
            wh, rh = hw * 0.5, hw * 0.42
            if not ok(x - hw / 2, yb - 1, x + hw / 2, yb):
                continue
            dr.rectangle([x - hw / 2, yb - wh, x + hw / 2, yb], fill=pal["wall"])
            roof = pal["roof2"] if rng.random() < 0.15 else pal["roof"]
            dr.polygon([(x - hw * 0.62, yb - wh), (x + hw * 0.62, yb - wh), (x + hw * 0.4, yb - wh - rh),
                        (x - hw * 0.4, yb - wh - rh)], fill=roof)
            if pal["window"] and rng.random() < pal.get("win_p", 0.6):
                s = max(1.0, hw * 0.14)
                if pal.get("glow"):                        # a soft step of warm light on the wall around it
                    g = s * 2.2
                    dr.rectangle([x - g, yb - wh * 0.7 - s * 0.6, x + g, yb - wh * 0.7 + s * 2.0], fill=pal["glow"])
                dr.rectangle([x - s, yb - wh * 0.7, x + s, yb - wh * 0.7 + s * 1.4], fill=pal["window"])
    return img


def extras(style):
    base = _eve1_extras(style)
    key = "NIGHT" if style.get("stars") else ("DAWN" if style.get("sun_alt", 40) < 15 else "DAY")

    def f(img, sc, lab, ss):
        return base(lowlands(img, lab, LOW[key]), sc, lab, ss)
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
