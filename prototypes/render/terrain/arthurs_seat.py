"""Arthur's Seat from Regent Road, Calton Hill (Edinburgh) as a terrain poster.

references/arthurs-seat/notes.md + _culture: the "sleeping lion": the dark rocky Lion's Head knob left of centre, the
long lower back to the right, the level columnar cliff of Salisbury Crags ending in a prow above Holyrood, Whinny
Hill a broad low hump on the left; grass with dark-green gorse (whin) patches, bronze bracken; below, the Old Town's
grey-gold sandstone tenements with slate roofs and chimney stacks, Holyrood Palace's corner towers, the Parliament's
angular roofs, Dynamic Earth's white tent roof; in front the Regent Road parapet, sycamores and the Burns Monument
rotunda; gulls and cumulus.

Layers (motion, for Track M's layered export): `still_land` (DEM + repaint + town), `motion_clouds` (cumulus
drift, period 90 s, left->right), `motion_gulls` (3 gulls gliding, path ellipse over the town, period 12 s),
`motion_windows` (night: window twinkle, 10% of lit windows toggle every ~4 s), `motion_flag` (Saltire on the
palace, flutter period 1.2 s).

Run: TERRAIN_OUT=<dir> nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \\
     --with pyproj python arthurs_seat.py [app] [wall] [probe]
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import kit  # noqa: E402
LAYERS = {}          # name -> kind/period/path note (motion layers are drawn by their own functions below)


def mark(name, **note):
    LAYERS[name] = note


LAND = dict(
    # a grassy volcanic hill in a city: no forest on the hill, dolerite cliffs (rock) where the slope is steep
    treeline=60, forest_slope=0, grass_slope=34, grass_below=400,
    snow=None,
    haze_km=[1.2, 3.0, 8.0], mode=9, min_area=2400,
    tone_smooth=dict(k=0.02, mats=[T.ROCK]),
    shade_clean=dict(area=0.006, elong=3.0, mats=[T.GRASS]),
)

DAY = dict(
    # late-summer afternoon: warm sun from the south-west rakes the crags (the view looks south-east)
    sun_az=235, sun_alt=34, tone_edges=[0.48, 0.8],
    sky_grad=[(238, 236, 224), (200, 216, 228), (132, 172, 214), (70, 118, 186)], sky_stops=[0, 0.12, 0.5, 1],
    sky=[(238, 236, 224), (214, 224, 228), (186, 208, 226), (156, 190, 222), (130, 172, 214),
         (106, 152, 204), (88, 136, 196), (72, 120, 186)],
    haze=(196, 204, 210), haze_amt=[0.0, 0.08, 0.2, 0.32], snow_haze=0.1,
    pal=dict(snow=[(196, 196, 206), (236, 236, 240), (252, 250, 244)],
             rock=[(70, 58, 56), (112, 90, 80), (156, 124, 102)],        # dark red-brown dolerite
             forest=[(40, 70, 44), (56, 92, 52), (78, 114, 60)],
             grass=[(98, 120, 62), (140, 152, 82), (186, 184, 114)]),    # late-summer khaki-green grass
    bank=(46, 60, 40), tuft=(84, 104, 60),
    cult=dict(
        gorse=(70, 94, 50), gorse_lit=(92, 114, 58), gorse_bloom=(226, 196, 60), bracken=(150, 112, 64),
        stone=[(118, 104, 90), (156, 138, 112), (196, 178, 144)], scree=(150, 136, 118),  # grey-gold sandstone
        stone_dark=(108, 96, 84), slate=[(70, 76, 88), (100, 108, 120)], chimney=(132, 112, 92),
        window=(60, 62, 70), lit_window=None, tent=(244, 244, 238), tent_shade=(200, 204, 206),
        parl=(200, 196, 184), parl_roof=(116, 120, 118), tree=[(46, 72, 44), (70, 98, 54), (104, 126, 66)],
        trunk=(70, 56, 46), wall=(176, 156, 124), wall_top=(204, 186, 154), road=(120, 118, 112),
        rail=(40, 44, 48), gull=(250, 250, 246), gull_shade=(170, 176, 184),
        cloud=[(255, 255, 252), (226, 232, 238), (196, 206, 220)],
        saltire=((0, 94, 184), (255, 255, 255)), smoke=None),
)

NIGHT = dict(
    sun_az=235, sun_alt=40, tone_edges=[0.48, 0.8], moon_light=False,
    stars=True, star=(250, 246, 226), n_stars=70,          # a city sky: few stars
    sky=DAY["sky"], haze=(56, 64, 110), haze_amt=[0.0, 0.12, 0.24, 0.34], snow_haze=0.2,
    pal=dict(snow=[(0, 0, 0)] * 3, rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    moon=(200.0, 30.0, 10.0), moon_xy=(0.64, 0.11),
    bank=(12, 14, 30), tuft=(22, 26, 50),
)
NIGHT = T.moonlit(NIGHT, tone_edges=[0.44, 0.76], moon_light=False, sun_az=235, sun_alt=40)
NIGHT = dict(NIGHT, pal=dict(NIGHT["pal"], grass=[(30, 36, 70), (44, 50, 92), (64, 70, 120)],
                             rock=[(22, 20, 50), (36, 34, 72), (58, 56, 104)]),
             cult=dict(
                 gorse=(34, 38, 76), gorse_lit=(42, 46, 88), gorse_bloom=(40, 44, 70), bracken=(44, 40, 76),
                 stone=[(40, 40, 78), (58, 58, 100), (76, 76, 124)], stone_dark=(28, 28, 60), scree=(60, 60, 100),
                 slate=[(22, 22, 52), (34, 34, 70)], chimney=(34, 34, 66),
                 window=(36, 36, 70), lit_window=(255, 206, 130), tent=(150, 150, 206), tent_shade=(104, 104, 164),
                 parl=(70, 70, 114), parl_roof=(36, 36, 72), tree=[(14, 16, 40), (20, 24, 52), (28, 32, 64)],
                 trunk=(16, 16, 36), wall=(46, 46, 86), wall_top=(66, 66, 110), road=(30, 30, 60),
                 rail=(12, 12, 30), gull=(150, 150, 200), gull_shade=(90, 90, 140),
                 cloud=[(120, 120, 180), (90, 90, 150), (66, 66, 124)],
                 saltire=((40, 50, 110), (150, 150, 200)), lamp=(255, 214, 140)))

DUSK = dict(
    sun_az=238, sun_alt=12, tone_edges=[0.24, 0.56],
    sky_grad=[(252, 208, 158), (232, 170, 160), (168, 146, 182), (88, 96, 158)], sky_stops=[0, 0.14, 0.45, 1],
    sky=[(252, 208, 158), (244, 188, 152), (226, 168, 160), (196, 152, 172), (160, 138, 178),
         (128, 122, 176), (100, 106, 166), (82, 90, 154)],
    haze=(190, 160, 174), haze_amt=[0.0, 0.12, 0.24, 0.34], snow_haze=0.25,
    pal=dict(snow=[(150, 132, 180), (244, 196, 184), (255, 230, 206)],
             rock=[(70, 50, 68), (130, 84, 84), (200, 128, 98)],
             forest=[(36, 44, 60), (46, 56, 66), (60, 68, 72)],
             grass=[(104, 92, 108), (156, 124, 100), (212, 160, 108)]),
    bank=(32, 30, 46), tuft=(70, 66, 70),
    cult=dict(
        gorse=(84, 76, 92), gorse_lit=(118, 98, 92), gorse_bloom=(220, 170, 80), bracken=(150, 92, 70),
        stone=[(110, 90, 110), (170, 130, 124), (214, 166, 136)], stone_dark=(80, 66, 86), scree=(176, 130, 120),
        slate=[(60, 56, 84), (90, 82, 106)], chimney=(110, 86, 96),
        window=(70, 60, 80), lit_window=(255, 200, 120), tent=(250, 222, 206), tent_shade=(190, 164, 180),
        parl=(190, 160, 156), parl_roof=(96, 84, 100), tree=[(54, 48, 68), (76, 64, 82), (106, 84, 94)],
        trunk=(40, 34, 46), wall=(150, 116, 112), wall_top=(196, 150, 128), road=(90, 80, 96),
        rail=(30, 28, 40), gull=(250, 226, 210), gull_shade=(170, 150, 170),
        cloud=[(255, 222, 196), (236, 180, 170), (190, 150, 176)],
        saltire=((40, 80, 160), (250, 236, 226)), lamp=(255, 214, 140)),
)


# ---------------------------------------------------------------------------------------------------- helpers
def _mix(a, b, t):
    return tuple(int(round(float(a[i]) * (1 - t) + float(b[i]) * t)) for i in range(3))


def _vnoise2(H, W, cell, seed):
    """Smooth 2-D value noise in [0, 1] (grid + smoothstep bilinear), cell in px."""
    rng = np.random.default_rng(seed)
    gh, gw = int(H / cell) + 3, int(W / cell) + 3
    g = rng.random((gh, gw))
    y = np.arange(H) / cell
    x = np.arange(W) / cell
    iy, ix = np.floor(y).astype(int), np.floor(x).astype(int)
    fy, fx = y - iy, x - ix
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[iy][:, ix]
    b = g[iy][:, ix + 1]
    c = g[iy + 1][:, ix]
    d = g[iy + 1][:, ix + 1]
    top = a * (1 - fx) + b * fx
    bot = c * (1 - fx) + d * fx
    return top * (1 - fy[:, None]) + bot * fy[:, None]


def repaint_hill(img, sc, lab, ss, style):
    """Holyrood Park: gorse (whin) stands and bronze bracken over the DEM grass, voted calm; the Lion's Head and the
    crag face stay the DEM's banded dolerite."""
    from scipy import ndimage as ndi
    W, H = img.size
    arr = np.asarray(img).copy()
    L = lab.astype(np.int32)
    terr = (L >= 1) & (L < T.WATER_L)
    li = L - 1
    mat = np.where(terr, li // (3 * T.NH), -1)
    tone = np.where(terr, (li // T.NH) % 3, 0)
    d = np.nan_to_num(sc.dist, nan=1e9)
    c = style["cult"]
    h = np.nan_to_num(sc.h, nan=0.0)
    hzi = np.clip(np.digitize(d, np.array(LAND["haze_km"]) * 1000.0), 0, T.NH - 1)
    ha = np.array(style["haze_amt"], np.float32)[hzi][..., None]
    hzc = np.array(hz := style["haze"], np.float32)

    def ink(name, tv):
        p = np.array(style["pal"][name], np.float32)[np.clip(tv, 0, 2)]
        return np.clip(p * (1 - ha) + hzc * ha, 0, 255).astype(np.uint8)

    # Salisbury Crags: the dolerite is a cliff BAND (~115-160 m) under the level crag top, with a pale scree
    # apron and the Radical Road under it, then grass down to Holyrood; the DEM's steep lower slopes and the
    # city's roofs were painted as one huge brown wall (probe), so repaint them by height
    rock = terr & (mat == T.ROCK)
    low = rock & (h < 100)
    scree = rock & (h >= 100) & (h < 100) & (d > 600) & (np.arange(W)[None, :] > (sc.summit_x + 0.08) * W)
    allg = ink("grass", tone)
    arr[low] = allg[low]
    tv = np.where(tone >= 2, 2, 1)
    sc_col = np.array(c["scree"], np.float32)
    scr = np.clip(sc_col[None, None] * np.where(tone >= 2, 1.0, 0.86)[..., None] * (1 - ha) + hzc * ha, 0, 255)
    arr[scree] = scr.astype(np.uint8)[scree]
    mat = np.where(low, T.GRASS, mat)
    del tv
    grass = terr & (mat == T.GRASS) & (d > 500)
    # gorse stands: low, wide patches across the slope (anisotropic noise, wider than tall: slopes seen end-on)
    yy = np.arange(H)[:, None] * 3.2
    n = _vnoise2(int(H * 3.2) + 2, W, 0.05 * W, 21)[np.clip(yy.astype(int), 0, int(H * 3.2)), np.arange(W)[None, :]]
    n = n * 0.75 + _vnoise2(H, W, 0.012 * W, 22) * 0.25
    gorse = grass & (n > 0.73) & (h > 70)
    gorse = ndi.binary_opening(gorse, iterations=max(1, int(2 * ss)))
    lb, nb = ndi.label(gorse)
    if nb:
        sz = ndi.sum(gorse, lb, range(1, nb + 1))
        gorse = np.isin(lb, 1 + np.nonzero(sz > 0.0012 * W * H)[0])   # c2: small stands were specks
    brack = grass & ~gorse & (n < 0.0)
    brack = ndi.binary_opening(brack, iterations=max(1, int(2 * ss)))
    lb, nb = ndi.label(brack)
    if nb:
        sz = ndi.sum(brack, lb, range(1, nb + 1))
        brack = np.isin(lb, 1 + np.nonzero(sz > 0.0015 * W * H)[0])
    # the crag face: columnar dolerite in vertical ribs (refs 3, 6), two inks, ribs of uneven width; its foot is
    # ragged (scree fans and grass tongues), never the level 100 m contour (c1 zoom: read as a ruler)
    qx = max(2, int(3 * ss))
    xs_ = (np.arange(W) // qx) * qx
    foot_h = 100 + 10 * (np.interp(xs_, np.arange(W), _vnoise2(1, W, 0.03 * W, 41)[0]) - 0.5) \
        + 0 * (np.interp(xs_, np.arange(W), _vnoise2(1, W, 0.008 * W, 42)[0]) - 0.5)
    rockish = terr & (mat == T.ROCK)
    xcol = np.arange(W)[None, :]
    yrow = np.arange(H)[:, None]
    xb = 0.80 * W + 1.6 * (yrow - 0.42 * H)            # the crag's north end tapers on a slant, never a square cut
    regrass = rockish & ((h < foot_h[None, :] + 4) | ((xcol > (sc.summit_x + 0.06) * W) & (xcol < xb) & (h < 170)))
    arr[regrass] = allg[regrass]
    mat = np.where(regrass, T.GRASS, mat)
    cliff = terr & (mat == T.ROCK) & (h >= 100) & (h < 170) & (d > 600)
    q = max(2, int(0.006 * W))
    xq = np.arange(W) // q
    rib = (((xq * 2654435761) % 1000) / 1000.0 < 0.42) | (((xq // 3) * 40503 % 7) == 0)
    rk = ink("rock", np.zeros_like(tone))
    sel = cliff & rib[None, :] & (tone >= 1) & (np.arange(W)[None, :] > (sc.summit_x + 0.05) * W)
    arr[sel] = rk[sel]
    # c2 (lead: crags need real structure): a lit top rim on the crag edge, and a pale scree apron fanning under
    # the cliff foot (ref-3), tapered at both ends, with the Radical Road along its foot
    crag = cliff & (np.arange(W)[None, :] > (sc.summit_x + 0.05) * W)
    cols = np.nonzero(crag.any(axis=0))[0]
    if len(cols) > 4:
        rows_ = np.arange(H)[:, None]
        bot = np.where(crag.any(axis=0), H - 1 - np.argmax(crag[::-1], axis=0), -1)
        topr = np.where(crag.any(axis=0), np.argmax(crag, axis=0), -1)
        c0, c1 = cols.min(), cols.max()
        u = np.clip((np.arange(W) - c0) / max(1, c1 - c0), 0, 1)
        ln = (0.03 * H * np.sin(np.pi * u) ** 0.6 * (0.8 + 0.2 * np.sin(np.arange(W) / (0.02 * W)))).astype(int)
        ap = (rows_ > bot[None, :]) & (rows_ <= (bot + ln)[None, :]) & (bot[None, :] > 0) & terr
        scol = np.array(c["scree"], np.float32)
        arr[ap & (tone >= 2)] = scol.astype(np.uint8)
        arr[ap & (tone < 2)] = (scol * 0.86).astype(np.uint8)
        rd = (rows_ > (bot + ln)[None, :]) & (rows_ <= (bot + ln + max(2, int(2 * ss)))[None, :]) & \
            (bot[None, :] > 0) & terr & (ln[None, :] > 3)
        arr[rd] = _mix(c["scree"], (255, 255, 255), 0.3)
        rim = (rows_ >= topr[None, :]) & (rows_ < (topr + max(2, int(2 * ss)))[None, :]) & (topr[None, :] >= 0) & crag
        arr[rim] = ink("rock", np.full_like(tone, 2))[rim]
    # the Radical Road: a pale path along the foot of the scree apron
    foot = scree & ~np.roll(scree, -max(1, int(ss)), axis=0)
    foot = ndi.binary_dilation(foot, structure=np.ones((max(1, int(ss)), 1), bool))
    arr[foot] = _mix(c["scree"], (255, 255, 255), 0.25)
    far = d > 1800
    for msk, lit, sh in ((gorse, c["gorse_lit"], c["gorse"]), (brack, c["bracken"], _mix(c["bracken"], (0, 0, 0), 0.25))):
        for f, t in ((~far, 0.0), (far, 0.18)):
            arr[msk & f & (tone >= 2)] = _mix(lit, hz, t)
            arr[msk & f & (tone < 2)] = _mix(sh, hz, t)
    out = Image.fromarray(arr, "RGB")
    # worn footpaths: up the Hunter's Bog side to the summit, and along the foot of the crags (Radical Road)
    dp = ImageDraw.Draw(out)
    pc = _mix(c["scree"], style["pal"]["grass"][2], 0.4)
    sx, sy = sc.summit_x * W, sc.summit_y * H
    for pts in ([(sx - 0.002 * W, sy + 0.01 * H), (sx - 0.03 * W, sy + 0.07 * H), (sx - 0.065 * W, sy + 0.12 * H),
                 (sx - 0.05 * W, sy + 0.16 * H), (sx - 0.1 * W, sy + 0.24 * H), (sx - 0.16 * W, sy + 0.33 * H),
                 (sx - 0.2 * W, sy + 0.42 * H)],):
        pass  # c1: a 1-px path read as a stray hairline; the app draws the route itself
    sc.paint_base = np.asarray(out).copy()       # trail exporter: the repaint is land, not a motif
    return out, gorse


def cumulus(dr, cx, cy, w, h, cols, seed):
    """Fair-weather cumulus: semicircle lobes of 3 size classes on a flat base, taper toward the ends, lit crescent
    on the sun side (upper right), dimmer lower lobes."""
    rng = np.random.default_rng(seed)
    lobes = []
    x = cx - w / 2
    while x < cx + w / 2:
        q = max(0.0, 1 - abs((x - cx) / (w / 2)))
        r = h * rng.choice([0.35, 0.55, 0.8], p=[0.35, 0.4, 0.25]) * (0.35 + 0.65 * q ** 0.35)
        lobes.append((x, cy - r * 0.55, r))
        x += r * rng.uniform(0.7, 1.0)
    # body (shade) then lit lobes shifted up-left
    base = cy + h * 0.12
    for x, y, r in lobes:
        dr.ellipse([x - r, y - r, x + r, min(base, y + r)], fill=cols[2])
    dr.rectangle([lobes[0][0], cy - h * 0.1, lobes[-1][0], base], fill=cols[2])
    for x, y, r in lobes:
        dr.ellipse([x - r * 0.92, y - r * 1.0, x + r * 0.86, min(base - h * 0.12, y + r * 0.7)], fill=cols[1])
    for x, y, r in lobes:
        if r > h * 0.3:
            dr.ellipse([x - r * 0.75, y - r * 1.0, x + r * 0.55, y + r * 0.2], fill=cols[0])


def draw_clouds(img, style, ss):
    mark("motion_clouds", kind="drift", period_s=90, path="left->right, wrap", note="two cumulus in the open sky")
    W, H = img.size
    dr = ImageDraw.Draw(img)
    cols = style["cult"]["cloud"]
    cumulus(dr, 0.83 * W, 0.17 * H, 0.17 * W, 0.075 * H, cols, 4)
    cumulus(dr, 0.30 * W, 0.30 * H, 0.10 * W, 0.04 * H, cols, 7)


def draw_gulls(img, style, ss):
    mark("motion_gulls", kind="glide", period_s=12, path="slow ellipse over the town, wing flap 0.8 s")
    W, H = img.size
    dr = ImageDraw.Draw(img)
    c = style["cult"]
    for x, y, s in ((0.70, 0.46, 1.0), (0.745, 0.43, 0.8), (0.40, 0.52, 0.7)):
        x, y, s = x * W, y * H, s * 0.011 * H
        lw = max(1, int(0.28 * s))
        dr.line([(x - 1.2 * s, y - 0.2 * s), (x - 0.5 * s, y - 0.55 * s), (x, y)], fill=c["gull"], width=lw)
        dr.line([(x, y), (x + 0.5 * s, y - 0.55 * s), (x + 1.2 * s, y - 0.2 * s)], fill=c["gull"], width=lw)


# ---------------------------------------------------------------------------------------------------- the town
HY = 0.68          # the scene's horizon row (fraction of H), set from the cast in extras


def bh(yb, H):
    """Tenement height (5 storeys) in px for a facade standing at row yb: px/m grows linearly below the horizon,
    so every building in one band shares one scale (no city smaller than the houses beside it)."""
    return H * 0.27 * (yb / H - HY + 0.04)


def kit_inks(c):
    """The scene's sandstone/slate as kit inks (wall/roof/wood ramps dark->lit, trim, opening, accent); the
    roof's lit plane reuses the slate mid (no new ink: check.py ink budget)."""
    st, sl = c["stone"], c["slate"]
    return dict(wall=list(st), roof=[sl[1], sl[1], sl[1]], wood=list(st),
                trim=c["chimney"], opening=c["window"], accent=c["chimney"],
                lit=c.get("lit_window") or c["window"])


# day: flat facades (taste.md: 'Victoria Peak and Diamond Head skylines were the ideal (flat facades, few colours)';
# check.py: every small day window ringed by AA slivers was a speck); night keeps the lit window rows
kit.CULTURES["british_day"] = dict(kit.CULTURES["british"], win="door", extras=())


def abbey(dr, x, yb, s, c):
    """Holyrood Abbey: the roofless nave's west gable with a tall pointed (lancet) window and two buttresses,
    a broken side wall running back."""
    st = c["stone"]
    w, h = 0.55 * s, 0.85 * s
    dr.polygon([(x + w, yb), (x + w, yb - h * 0.55), (x + w + 0.5 * s, yb - h * 0.45), (x + w + 0.5 * s, yb - h * 0.3),
                (x + w + 0.62 * s, yb - h * 0.32), (x + w + 0.62 * s, yb)], fill=st[0])           # broken side wall
    dr.polygon([(x, yb), (x, yb - h * 0.72), (x + w / 2, yb - h), (x + w, yb - h * 0.72), (x + w, yb)], fill=st[1])
    lw = w * 0.26
    dr.polygon([(x + w / 2 - lw / 2, yb - h * 0.12), (x + w / 2 - lw / 2, yb - h * 0.6), (x + w / 2, yb - h * 0.78),
                (x + w / 2 + lw / 2, yb - h * 0.6), (x + w / 2 + lw / 2, yb - h * 0.12)], fill=c["window"])
    for bx in (x - 0.05 * s, x + w - 0.02 * s):
        dr.polygon([(bx, yb), (bx, yb - h * 0.62), (bx + 0.07 * s, yb - h * 0.66), (bx + 0.07 * s, yb)], fill=st[2])


def tenement(dr, x0, yb, w, hgt, c, rng, night, lit_roof=True):
    """An Old Town tenement: ashlar facade (mid stone), a lit return wall on the sun side (right), a slate roof
    with a lit and a shaded plane, chimney stacks along the ridge, sash windows in storey rows."""
    st = c["stone"]
    sl = c["slate"]
    storeys = int(rng.integers(4, 7))
    hgt = hgt * storeys / 5
    ret = max(6.0, w * 0.12)          # c1 check.py: 1-2 px return walls on far blocks were specks
    face = [st[1], st[0], st[2], c["stone_dark"]][
        int(rng.choice(4, p=[0.5, 0.3, 0.2, 0.0]))]
    dr.rectangle([x0, yb - hgt, x0 + w, yb], fill=face)
    dr.polygon([(x0 + w, yb), (x0 + w, yb - hgt), (x0 + w + ret, yb - hgt - ret * 0.4), (x0 + w + ret, yb - ret * 0.2)],
               fill=st[2])
    rh = hgt * rng.uniform(0.18, 0.26)
    gable = rng.random() < 0.3
    top = yb - hgt
    if gable:            # crow-stepped gable end facing us (the Old Town's signature)
        steps = 3
        for i in range(steps):
            f0 = i / steps
            dr.rectangle([x0 + w * f0 / 2, top - rh * (i + 1) / steps, x0 + w - w * f0 / 2, top - rh * i / steps + 1],
                         fill=face)
        dr.polygon([(x0 + w, top), (x0 + w + ret, top - ret * 0.4), (x0 + w / 2 + ret, top - rh - ret * 0.4),
                    (x0 + w / 2, top - rh)], fill=sl[1] if lit_roof else sl[0])
    else:
        dr.polygon([(x0 - w * 0.02, top), (x0 + w + ret, top - ret * 0.4), (x0 + w + ret * 0.6, top - rh),
                    (x0 + w * 0.1, top - rh)], fill=sl[0])
        dr.polygon([(x0 + w * 0.55, top - rh), (x0 + w + ret * 0.6, top - rh), (x0 + w + ret, top - ret * 0.4),
                    (x0 + w * 0.7, top - ret * 0.2)], fill=sl[1])
        # chimney stacks on the ridge
        for fx in (0.18, 0.55, 0.85):
            if rng.random() < 0.75 and w >= 50:      # c1 check.py: chimneys on small blocks were specks
                cw, ch = max(6, w * 0.08), max(6, rh * 0.55)
                cx = x0 + w * fx
                dr.rectangle([cx, top - rh - ch, cx + cw, top - rh + 1], fill=c["chimney"])
    # windows: storey rows, skipped where a storey is under ~6 px (the grain rule: no 1-2 px specks)
    sh = hgt / storeys
    if sh >= (12 if night else 20):   # c1 check.py: small day windows counted as specks; lit ones carry the night
        ww, wh = max(2, sh * 0.32), sh * 0.5
        ncol = max(2, int(w / (ww * 2.6)))
        for r in range(storeys):
            wy = yb - hgt + r * sh + sh * 0.25
            for k in range(ncol):
                wx = x0 + (k + 0.5) * w / ncol - ww / 2
                col = c["window"]
                if night and c.get("lit_window") and rng.random() < 0.68:
                    col = c["lit_window"]
                dr.rectangle([wx, wy, wx + ww, wy + wh], fill=col)


def tree_clump(dr, x, yb, s, c, rng):
    """Sycamore/ash crowns: a few overlapping domes, shade under, lit cap on the sun side."""
    tr = c["tree"]
    crowns = []
    for i in range(int(rng.integers(2, 5))):
        cx = x + rng.uniform(-0.8, 0.8) * s
        r = s * rng.uniform(0.55, 0.9)
        cy = yb - r * rng.uniform(0.9, 1.4)
        crowns.append((cx, cy, r))
    # c1 check.py: per-crown 3-tone stacks left slivers between overlapping crowns (specks); draw the clump as
    # one shade silhouette, then one mid body per crown, lit caps only on big crowns
    for cx, cy, r in crowns:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r * 0.9], fill=tr[0])
    for cx, cy, r in crowns:
        if r > 0.025 * dr.im.size[1]:         # c2: small clumps stay one silhouette (body rims were specks)
            dr.ellipse([cx - r * 0.55, cy - r * 0.95, cx + r * 0.85, cy + r * 0.25], fill=tr[1])
    for cx, cy, r in crowns:
        if r > 0.05 * dr.im.size[1]:          # c2: caps only on the big framing crowns (cap rims were specks)
            dr.ellipse([cx - r * 0.1, cy - r * 0.9, cx + r * 0.7, cy - r * 0.2], fill=tr[2])


def palace(dr, x, yb, s, c, night, rng):
    """Holyroodhouse: a long 4-storey range with the twin round corner towers and conical caps of the north-west
    tower house, a Saltire on a pole."""
    mark("motion_flag", kind="flutter", period_s=1.2, path="Saltire on the palace's north-west tower")
    st, sl = c["stone"], c["slate"]
    w, h = 1.9 * s, 0.62 * s
    dr.rectangle([x, yb - h, x + w, yb], fill=st[1])
    dr.rectangle([x, yb - h - 0.05 * s, x + w, yb - h], fill=sl[0])
    for tx in (x - 0.06 * s, x + 0.22 * s):
        tw, th = 0.2 * s, 0.98 * s
        dr.rectangle([tx, yb - th, tx + tw, yb], fill=st[2] if tx > x else st[1])
        dr.polygon([(tx - 0.02 * s, yb - th), (tx + tw + 0.02 * s, yb - th), (tx + tw / 2, yb - th - 0.26 * s)],
                   fill=sl[0])
    # flag on the right tower
    fx, fy = x + 0.32 * s, yb - 0.98 * s - 0.26 * s
    dr.line([(fx, fy), (fx, fy - 0.3 * s)], fill=c["rail"], width=max(1, int(0.02 * s)))
    FLAG[:] = [fx, fy, s]                 # the cloth is drawn into its own motion layer (saltire_layer)
    # windows in rows (night only: lit rows; by day the long range reads as one flat facade)
    n = 14
    for r in range(3 if night else 0):
        for k in range(n):
            wx = x + 0.4 * s + k * (w - 0.45 * s) / n
            wy = yb - h + 0.1 * s + r * 0.17 * s
            col = c["lit_window"] if (night and c.get("lit_window") and rng.random() < 0.5) else c["window"]
            dr.rectangle([wx, wy, wx + 0.04 * s, wy + 0.08 * s], fill=col)


def dynamic_earth(dr, x, yb, s, c):
    """Our Dynamic Earth: the white tent roof of peaked spans held by a row of masts."""
    w, h = 2.0 * s, 0.32 * s
    n = 6
    dr.rectangle([x, yb - h * 0.45, x + w, yb], fill=c["tent_shade"])
    for i in range(n):
        a, b = x + i * w / n, x + (i + 1) * w / n
        pk = yb - h - (0.25 * s if 0 < i < n - 1 else 0.1 * s)
        dr.polygon([(a, yb - h * 0.45), ((a + b) / 2, pk), (b, yb - h * 0.45)], fill=c["tent"])
        dr.polygon([((a + b) / 2, pk), (b, yb - h * 0.45), ((a + b) / 2 + w / n * 0.15, yb - h * 0.45)],
                   fill=c["tent_shade"])
        dr.line([((a + b) / 2, pk - 0.12 * s), ((a + b) / 2, pk)], fill=c["rail"], width=max(1, int(0.025 * s)))


def parliament(dr, x, yb, s, c):
    """The Scottish Parliament: low pale ranges under upturned-boat leaf roofs."""
    for i, (dx, ww, hh) in enumerate(((0, 0.7, 0.3), (0.55, 0.6, 0.38), (1.05, 0.5, 0.26))):
        a = x + dx * s
        dr.rectangle([a, yb - hh * s, a + ww * s, yb], fill=c["parl"])
        dr.chord([a - 0.05 * s, yb - hh * s - 0.12 * s, a + ww * s + 0.05 * s, yb - hh * s + 0.1 * s], 180, 360,
                 fill=c["parl_roof"])


def spire(dr, x, yb, s, c):
    """A Gothic kirk spire on a square tower (the Old Town's skyline of steeples)."""
    st = c["stone"]
    tw, th = 0.18 * s, 0.9 * s
    dr.rectangle([x - tw / 2, yb - th, x + tw / 2, yb], fill=st[1])
    dr.rectangle([x, yb - th, x + tw / 2, yb], fill=st[2])
    dr.polygon([(x - tw / 2, yb - th), (x + tw / 2, yb - th), (x, yb - th - 0.85 * s)], fill=st[0])
    dr.polygon([(x, yb - th), (x + tw / 2, yb - th), (x, yb - th - 0.85 * s)], fill=st[1])


def burns_monument(dr, x, yb, s, c):
    """The Burns Monument on Regent Road: a round Greek temple (tholos) of columns on a plinth, a stepped cupola."""
    st = c["stone"]
    pw, ph = 1.0 * s, 0.5 * s
    dr.rectangle([x - pw / 2, yb - ph, x + pw / 2, yb], fill=st[0])
    dr.rectangle([x + pw * 0.1, yb - ph, x + pw / 2, yb], fill=st[1])
    dr.rectangle([x - pw / 2 - 0.04 * s, yb - ph - 0.05 * s, x + pw / 2 + 0.04 * s, yb - ph], fill=st[2])
    cw, chh = 0.8 * s, 0.5 * s
    yt = yb - ph - chh
    dr.rectangle([x - cw / 2, yt, x + cw / 2, yb - ph], fill=_mix(st[0], (0, 0, 0), 0.35))
    for k in range(6):
        cx = x - cw / 2 + (k + 0.5) * cw / 6
        cc = st[2] if k >= 3 else st[1]
        dr.rectangle([cx - 0.035 * s, yt, cx + 0.035 * s, yb - ph], fill=cc)
    dr.rectangle([x - cw / 2 - 0.05 * s, yt - 0.1 * s, x + cw / 2 + 0.05 * s, yt], fill=st[1])
    for i, f in enumerate((0.8, 0.6, 0.4)):
        dr.rectangle([x - cw / 2 * f, yt - 0.1 * s - (i + 1) * 0.09 * s, x + cw / 2 * f, yt - 0.1 * s - i * 0.09 * s],
                     fill=st[1 + (i % 2)])
    dr.polygon([(x - cw * 0.15, yt - 0.37 * s), (x + cw * 0.15, yt - 0.37 * s), (x, yt - 0.55 * s)], fill=st[2])


def draw_town(img, sc, ss, style, night):
    mark("still_town", kind="still", note="tenements, palace, Dynamic Earth, Parliament, spires, trees, parapet")
    W, H = img.size
    dr = ImageDraw.Draw(img)
    c = style["cult"]
    rng = np.random.default_rng(31)
    tiers = [0.725, 0.76, 0.80, 0.845, 0.895]
    # Holyrood lies lower and open (palace gardens, the Parliament's landscaped mounds): the nearer tiers leave
    # a gap of trees and lawns in front of the landmarks so the palace and the tent roof read
    gap = (0.33 * W, 0.70 * W)
    # the park's edge: lone trees and clumps along the hill foot behind the town (grown into the land)
    for x in np.sort(rng.uniform(0.0, 1.0, 12)):
        yb = (0.716 + rng.uniform(-0.01, 0.01)) * H
        tree_clump(dr, x * W, yb, bh(yb, H) * rng.uniform(0.18, 0.3), c, rng)
    for ti, ty in enumerate(tiers):
        yb0 = ty * H
        x = -rng.uniform(0, 0.03) * W
        lm_done = set()
        while x < W:
            yb = yb0 + rng.normal(0, 0.004 * H)
            hgt = bh(yb, H)
            # landmarks in the far tier, at the positions the refs give
            if ti == 2 and x > 0.36 * W and "p" not in lm_done:
                lm_done.add("p")
                # c2 (lead: palace too small): Holyroodhouse at the near tier's house scale x1.9 with the roofless
                # Holyrood Abbey nave gable beside it (the landmark pair), on an open lawn
                abbey(dr, x, yb, hgt * 1.7, c)
                palace(dr, x + hgt * 0.75, yb, hgt * 1.9, c, night, rng)
                x += hgt * 4.6
                continue
            if ti == 2 and x > 0.55 * W and "q" not in lm_done:
                lm_done.add("q")
                parliament(dr, x, yb, hgt * 1.5, c)
                x += hgt * 2.5
                continue
            if ti == 1 and x > 0.58 * W and "e" not in lm_done:
                lm_done.add("e")
                dynamic_earth(dr, x, yb, hgt * 1.3, c)
                x += hgt * 2.8
                continue
            if ti in (2, 3) and gap[0] + (ti - 1) * 0.03 * W < x < gap[1] - (ti - 1) * 0.04 * W:
                if rng.random() < 0.5:
                    tree_clump(dr, x + hgt * 0.4, yb + 0.006 * H, hgt * 0.32, c, rng)
                x += hgt * rng.uniform(0.5, 0.9)
                continue
            if rng.random() < 0.16:          # a gap with trees (gardens, kirkyards)
                tree_clump(dr, x + hgt * 0.5, yb + 0.004 * H, hgt * 0.45, c, rng)
                x += hgt * rng.uniform(0.6, 1.0)
                continue
            if ti == 0 and rng.random() < 0.5:   # c2: the far tier thins out into the park (fewer speck edges)
                x += hgt * rng.uniform(1.0, 2.0)
                continue
            w = hgt * (rng.uniform(1.5, 2.3) if ti <= 1 else rng.uniform(0.9, 1.5))   # far tiers: fewer, wider
            # c2 (lead: scene-local tenement rows): the kit's british house in the scene's sandstone/slate inks,
            # 3-5 storeys (Old Town tenements), gable ends alternating so rows are not repeats
            kit.house(img, x + w / 2, yb, w, "british" if night else "british_day", kit_inks(c), sun="right",
                      night=night, lit=0.68, rng=rng,
                      flip=bool(rng.random() < 0.5), storeys=int(rng.integers(3, 6)))
            dr = ImageDraw.Draw(img)
            x += w + hgt * 0.06 + (hgt * rng.uniform(0.0, 0.25) if rng.random() < 0.4 else 0)
        if ti == 2:
            spire(dr, 0.18 * W, tiers[2] * H + 0.002 * H, bh(tiers[2] * H, H) * 1.05, c)
        if ti == 1:
            spire(dr, 0.86 * W, tiers[1] * H, bh(tiers[1] * H, H) * 0.95, c)
    # the near wooded slope under Regent Road (sycamore, ash, beech)
    for x in np.linspace(-0.02, 1.02, 22):
        s = H * rng.uniform(0.04, 0.06)
        tree_clump(dr, x * W, 0.955 * H, s, c, rng)
    # Regent Road: the sandstone parapet with its coping, railings on top, lamp posts
    py = 0.94 * H
    dr.rectangle([0, py, W, H], fill=c["wall"])
    dr.rectangle([0, py - 0.012 * H, W, py], fill=c["wall_top"])
    for k in range(0):          # c2: the vertical joints crossing the coursing line made a row of specks
        bx = k * 0.04 * H
        dr.line([(bx, py + 0.004 * H), (bx, H)], fill=_mix(c["wall"], (0, 0, 0), 0.12), width=max(1, int(ss)))
    for k in range(int(W / (0.06 * H)) + 1):          # coursing lines
        pass
    dr.line([(0, py + 0.035 * H), (W, py + 0.035 * H)], fill=_mix(c["wall"], (0, 0, 0), 0.12), width=max(1, int(ss)))
    for x in np.arange(0, W, 0.03 * H):        # c2: sparser bars (bars over the tree crowns cut speck slivers)
        dr.line([(x, py - 0.012 * H), (x, py - 0.045 * H)], fill=c["rail"], width=max(1, int(0.9 * ss)))
    dr.line([(0, py - 0.045 * H), (W, py - 0.045 * H)], fill=c["rail"], width=max(1, int(1.2 * ss)))
    burns_monument(dr, 0.08 * W, py - 0.004 * H, 0.14 * H, c)
    # framing sycamore at the right edge (scene note)
    tree_clump(dr, 1.0 * W, py, 0.11 * H, c, np.random.default_rng(5))
    for lx in (0.33, 0.62, 0.9):
        x0 = lx * W
        x0i = float(int(x0 / 2) * 2)
        dr.rectangle([x0i - max(4, 2 * ss), py - 0.13 * H, x0i + max(4, 2 * ss) - 1, py - 0.012 * H], fill=c["rail"])
        dr.rectangle([x0 - 0.008 * H, py - 0.145 * H, x0 + 0.008 * H, py - 0.128 * H],
                     fill=c.get("lamp", c["rail"]) if night else c["rail"])
        if night:
            mark("motion_lamps", kind="glow", period_s=0, note="Regent Road lamps (static glow)")


FLAG = []


def saltire_layer(lay, c):
    """The Saltire on Holyroodhouse's tower (motion 'flutter'): a clean rectangle, white X on blue."""
    if not FLAG:
        return
    fx, fy, s = FLAG
    dr = ImageDraw.Draw(lay)
    blue, white = c["saltire"]
    fw, fh = 0.26 * s, 0.17 * s
    dr.rectangle([fx, fy - 0.3 * s, fx + fw, fy - 0.3 * s + fh], fill=blue)
    lw = max(1, int(fh * 0.16))
    dr.line([(fx, fy - 0.3 * s), (fx + fw, fy - 0.3 * s + fh)], fill=white, width=lw)
    dr.line([(fx, fy - 0.3 * s + fh), (fx + fw, fy - 0.3 * s)], fill=white, width=lw)


def lamp_glow_layer(lay, c):
    """Night: a soft two-ring glow round each Regent Road lamp head (motion 'twinkle', slow breathing)."""
    W, H = lay.size
    dr = ImageDraw.Draw(lay)
    py = 0.94 * H
    for lx in (0.33, 0.62, 0.9):
        x0, y0 = lx * W, py - 0.137 * H
        for r, a in ((0.034 * H, 22), (0.027 * H, 30), (0.02 * H, 44), (0.014 * H, 70)):
            dr.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=tuple(c["lamp"]) + (a,))
        dr.rectangle([x0 - 0.008 * H, y0 - 0.008 * H, x0 + 0.008 * H, y0 + 0.009 * H], fill=tuple(c["lamp"]) + (255,))


def extras(style, night=False, mo=None, hour="h12.00"):
    """Moving things go into their own RGBA layers registered with tlib.motion (STYLE.md sec. 10)."""
    from tlib import motion as _motion
    mo = mo if mo is not None else _motion.Motion("arthurs-seat", hour)

    def f(img, sc, lab, ss):
        global HY
        W, H = img.size
        HY = float(sc.hy) / H
        img, _ = repaint_hill(img, sc, lab, ss, style)
        mark("still_land", kind="still")
        lay = mo.layer(img)
        draw_clouds(lay, style, ss)
        img = mo.mark("cumulus", lay, img, dict(kind="drift", period_s=90, path=dict(dx=0.06)), depth="sky")
        draw_town(img, sc, ss, style, night)
        lay = mo.layer(img)
        saltire_layer(lay, style["cult"])
        img = mo.mark("saltire", lay, img, dict(kind="flutter", period_s=1.2), depth="town")
        if night and style["cult"].get("lamp"):
            lay = mo.layer(img)
            lamp_glow_layer(lay, style["cult"])
            img = mo.mark("lamp-glow", lay, img, dict(kind="twinkle", period_s=6, rate=0.1), depth="foreground")
        if not night:                                  # STYLE.md sec. 9: birds at night are left out
            lay = mo.layer(img)
            draw_gulls(lay, style, ss)
            img = mo.mark("gulls", lay, img, dict(kind="cross", period_s=12,
                                                  path=[[0.3, 0.5], [0.75, 0.42], [1.05, 0.38]]), depth="sky")
        return img
    f.mo = mo
    return f


FRAME = dict(fov=40.0, exag=1.35, summit_x=0.58, summit_y=0.30)


def scene():
    return T.Scene("arthurs-seat", fov=FRAME["fov"], exag=FRAME["exag"], summit_x=FRAME["summit_x"],
                   summit_y=FRAME["summit_y"], dmax_km=15, d0=120)


def _inks_of(d):
    out = []
    for v in d.values():
        if isinstance(v, (list, tuple)) and len(v) == 3 and all(isinstance(t, (int, np.integer)) for t in v):
            out.append(tuple(int(t) for t in v))
        elif isinstance(v, (list, tuple)):
            for t in v:
                if isinstance(t, (list, tuple)) and len(t) == 3:
                    out.append(tuple(int(q) for q in t))
    return out


def settle_aa(path, y0=0.69, share=0.0002, extra=()):
    """c2 (check.py specks 3000+ from AA slivers at every house/tree edge in the town band): every pixel of the
    band whose colour is not one of the band's drawn inks (share >= `share`, plus every scene ink in `extra`)
    takes the colour of a neighbouring ink pixel, so edges stay crisp between their two inks instead of leaving
    off-ink slivers."""
    im = np.asarray(Image.open(path).convert("RGB")).copy()
    H = im.shape[0]
    band = im[int(y0 * H):]
    key = (band[..., 0].astype(np.int64) << 16) | (band[..., 1].astype(np.int64) << 8) | band[..., 2]
    u, cnt = np.unique(key, return_counts=True)
    keep = u[cnt >= share * key.size]
    if extra:
        keep = np.union1d(keep, np.array([(a << 16) | (b << 8) | c for a, b, c in extra], np.int64))
    isk = np.isin(key, keep)
    for _ in range(4):
        if isk.all():
            break
        nk, nok = key.copy(), isk.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            sh = np.roll(np.roll(key, dy, 0), dx, 1)
            shk = np.roll(np.roll(isk, dy, 0), dx, 1)
            m = ~nok & shk
            nk[m] = sh[m]
            nok[m] = True
        key, isk = nk, nok
    band[..., 0], band[..., 1], band[..., 2] = (key >> 16) & 255, (key >> 8) & 255, key & 255
    Image.fromarray(im).save(path)


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    if "fast" in which:                              # quick look: noon + night at 1x into the scratch dir
        out = os.environ.get("PROBE_OUT", T.OUT)
        sc.cast(1280, 820)
        T.render(sc, DAY, LAND, (1280, 820), 1, f"{out}/arthurs-seat-fast-noon.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 1, f"{out}/arthurs-seat-fast-night.png", extras(NIGHT, True))
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st, nt in (("h12.00", DAY, False), ("h21.00", NIGHT, True), ("h18.00", DUSK, True)):
            ex = extras(st, nt, hour=hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/arthurs-seat-{hour}-app.png", ex)
            if hour != "h21.00":
                settle_aa(f"{T.OUT}/arthurs-seat-{hour}-app.png", share=0.0002 if hour == "h12.00" else 0.0015,
                          extra=_inks_of(st["cult"]))
            ex.mo.save(T.OUT, scale_to=(1280, 820))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/arthurs-seat.png", extras(DUSK, True, hour="wall"))
        settle_aa(f"{T.OUT}/wallpaper/arthurs-seat.png", share=0.0008, extra=_inks_of(DUSK["cult"]))
    print(f"total {time.time() - t0:.0f}s  layers: {sorted(LAYERS)}")


if __name__ == "__main__":
    main()
