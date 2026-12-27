"""Mount Batur (1,717 m) from Trunyan across Lake Batur, Bali (pixel set, Track B slot 4).

The view (references/mount-batur, ref-1 from the Trunyan cemetery shore, ref-2 the jetty panorama): a low,
broad young cone with a double summit (main crater rim, lower western top on the left) sitting inside the
huge Batur caldera, its long level dark-green wall behind on both sides, Abang's forested slope entering at
the right edge; the upper cone olive-brown/grey scoria with gullies, the lower two-thirds green casuarina and
scrub, old blackish lava fields at the left foot (ref-3); Toya Bungkah's band of red-tile and tin roofs and
trees along the far shore, fish-farm rafts (ref-4); green-turquoise wind-rippled lake (ref-1, ref-6); on the
near Trunyan shore a dark volcanic-stone temple wall with a split gate and a 7-tier meru thatched in black
ijuk, an orange-tiled jetty pavilion (ref-6), coconut palms, frangipani, bananas and a jukung canoe.
Noon, night (rim lights of Penelokan/Kintamani, warm shore lights) and the climbers' dawn (06:00: calm
mirror, headlamps at the crater rim, the cone lit by the sun rising behind the viewer).

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/mount-batur.py --out <dir>
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, vnoise2, despeckle, Palette, paint_sky, paint_orb,
                    star_field, draw_stars, cloud_sprite, blit, tree, make_lut, paint_lake, light_streaks, waterline,
                    Glitter, save_still, check_png, check_frame, mark)

PEAK = 'mount-batur'
NF = 48                        # pm9: 48 so glitter (period 16) and light streaks (period 3) loop exactly
FRAME_MS = 100
WY = 128                       # far shore / lake level row (native)
SX, SY = 210, 52               # main summit (66 % of the width); pm9: cone scaled 1.15x (was 62)

PAL = {
    'noon': dict(
        sky=['#3a7cce', '#4889d6', '#5a98de', '#72aae4', '#8ebeea', '#b0d2ef'],
        sun='#fffbea', cloud=['#ffffff', '#e3eaf2', '#bccbdc', '#96a8c0'],
        far=['#5f8571', '#4c7262', '#3f6356'],     # pm10: the caldera wall a step darker (dark ridge, ref-1)
        abang=['#4f7f48', '#3d6a3c', '#2e5532', '#213f28'],
        cone=['#86a05a', '#6f8a4b', '#5a733f', '#465c35'],
        scoria=['#a68f70', '#8d7a62', '#736556', '#5b5149'],
        lava=['#55523f', '#454335', '#37362c'],     # from Trunyan only darker patches at the foot (notes)
        roof=['#bf5a3a', '#8e402e'], tin=['#9aa6ab', '#76828a'], wall=['#e8dfcc', '#c2b6a2', '#8c8274'],
        trunk=['#80664f', '#544236'],
        water=['#a9dacf', '#80c6ba', '#5fafa6', '#4a9a94', '#3b8483', '#2f7072', '#255d62'], glint='#ffffff',
        sand=['#5e5c5a', '#494847', '#373636'], stone=['#8a8780', '#6c6a66', '#504f4d'],
        ijuk=['#3c3633', '#272320', '#1a1715'], pav=['#e48c3e', '#b4652c'], bloom='#fbf3df',
        win='#5c5a5c', lamp='#5c5a5c', bird='#2b3446', star='#ffffff', star2='#ffffff', headlamp='#fff4c8',
    ),
    'night': dict(
        sky=['#05080f', '#09101f', '#0e182f', '#142241', '#1b2c51', '#253860'],
        sun='#f1edd8', cloud=['#66759d', '#505e87', '#3d4a71', '#2c3758'],
        far=['#2a3956', '#24314c', '#1f2a43'],
        abang=['#24323f', '#1d2935', '#17212b', '#121a22'],   # pm8: a step lighter (night_values black share)
        cone=['#2f3c55', '#283449', '#222c3f', '#1c2435'],
        scoria=['#46506e', '#3b4561', '#323a54', '#2a3147'],
        lava=['#1c1e2a', '#171822', '#12131b'],
        roof=['#2a2836', '#1f1e2a'], tin=['#3a4256', '#2c3345'], wall=['#4a4f62', '#3a3f52', '#2d3244'],
        trunk=['#1d1a22', '#141218'],
        water=['#3a4e7e', '#2c3c68', '#223157', '#1b294a', '#15213f', '#101a34', '#0b1429'], glint='#f1edd8',
        sand=['#262a33', '#20232b', '#1a1c23'], stone=['#363a48', '#2c2f3b', '#22252f'],
        ijuk=['#14131a', '#0f0e14', '#0a090e'], pav=['#5a4a4a', '#433739'], bloom='#6c7290',
        win='#ffcf6e', lamp='#ffb04a', bird='#9aa6c8', star='#fff8e6', star2='#9aa6c8', headlamp='#fff4c8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00', 'dawn': '06.00'}
PAL['dawn'] = dict(
    sky=['#46578f', '#6a6fa3', '#9a86b0', '#c99bb0', '#e8b4a8', '#f3cdb0'],
    sun='#fff0dc', cloud=['#fbe2d0', '#e9bfb4', '#b994a6', '#8a7594'],
    far=['#7c6c84', '#6b5e76', '#5c5168'],
    abang=['#45574f', '#374841', '#2b3a35', '#202d29'],
    cone=['#a39a66', '#898357', '#6f6c4a', '#58573d'],
    scoria=['#dcaa8a', '#c19279', '#a27c69', '#84685b'],
    lava=['#5e4a46', '#4a3a38', '#382c2b'],
    roof=['#a8584a', '#7c4038'], tin=['#8e8f9e', '#6f7180'], wall=['#d8c4bb', '#b3a29d', '#857a7c'],
    trunk=['#5e4c46', '#3e3332'],
    water=['#f0c8b4', '#d6aeb0', '#b095a8', '#8c7f9c', '#6e6c8c', '#575a7a', '#44496a'], glint='#fff0dc',
    sand=['#4a4448', '#38343a', '#2a272d'], stone=['#b0988c', '#8a7670', '#665855'],
    ijuk=['#2c2729', '#1e1a1c', '#141113'], pav=['#d98450', '#a8603e'], bloom='#f8e6dc',
    win='#ffcf6e', lamp='#ffb04a', bird='#3a3048', star='#fff8e6', star2='#c9b8d0', headlamp='#fff4c8',
)
# the climbers' route on the visible face (from Toya Bungkah / Pura Pasar Agung side up the north-east
# shoulder to the crater rim): art-pixel waypoints, headlamps strung along it at dawn
ROUTE = [(262, 122), (255, 113), (247, 106), (243, 98), (236, 91), (232, 84), (229, 76), (225, 69), (221, 64)]
# pm9 (lead-review-pm8: the cone a little larger, it is the focus): the traced skyline is scaled about the
# summit's x and the lake line, 1.15x in height and width (ref-1 proportions kept: base ~3.2x height)
CK_H, CK_W = 1.15, 1.15
# pm10 (lead-review-pm9: a tall steep tower; ref-1 shows a LOW, BROAD cone ~1:3.5 inside the caldera):
# the 1.15x zoom undone in height and the base widened
CK_H, CK_W = 0.86, 1.08
SY = int(round(128 - (128 - 62) * CK_H))


def cone_xy(x, y):
    return 210 + (x - 210) * CK_W, 128 - (128 - y) * CK_H


ROUTE = [tuple(int(round(v)) for v in cone_xy(x, y)) for (x, y) in ROUTE]

XS = np.arange(W)
XX, YY = np.meshgrid(np.arange(W), np.arange(H))
XC, YC = XX + 0.5, YY + 0.5


def interp(pts):
    xs, ys = zip(*pts)
    return np.interp(XS + 0.5, xs, ys)


# the cone's skyline traced from ref-1 (cone base ~3.3x its height, long concave left flank with the lower
# western top, main crater rim a broad notched crest, the right flank shorter and steeper)
CONE = interp([cone_xy(x, y) for (x, y) in [(78, WY + 2), (100, 125), (120, 119), (138, 111), (152, 102), (163, 93), (171, 85), (177, 79),
               (182, 76), (188, 75), (193, 76), (197, 73), (201, 67), (204, 63), (208, 62), (213, 62),
               (216, 63), (219, 62), (224, 62), (228, 65), (233, 71), (241, 82), (250, 93), (259, 104), (269, 114),
               (280, 122), (292, WY + 2)]])
CONE = CONE + (vnoise(31)(XS * 0.35) - 0.5) * 1.2 * (CONE < WY - 3)
CONE = np.round(CONE).astype(int)


def wall_top():
    n = vnoise(41)
    # pm10: the long caldera wall ridge stands higher behind and beside the low cone (ref-1: its crest ~40 %
    # of the cone's height), with long gentle undulations, no bumps
    base = interp([(0, 103), (30, 104), (70, 106), (120, 108), (170, 107), (230, 106), (270, 105), (320, 104)])
    return np.round(base + (n(XS * 0.05) - 0.5) * 3.0 + (n(XS * 0.23 + 50) - 0.5) * 1.0).astype(int)


WALL = wall_top()
ABANG = np.round(interp([(276, 140), (288, 118), (298, 104), (308, 94), (320, 86)])
                 + (vnoise(43)(XS * 0.4) - 0.5) * 1.6).astype(int)
SHORE = np.round(interp([(0, 184), (60, 183), (120, 186), (170, 190), (220, 191), (270, 189), (320, 187)])
                 + (vnoise(47)(XS * 0.2) - 0.5) * 1.5).astype(int)


def paint_far(P, img):
    """The caldera wall: one level hazy band, a lit top row and broad shaded folds, no stripes."""
    fr = P.ramp('far')
    n2 = vnoise2(52)
    m = (YY >= WALL[XX]) & (YY < WY)
    v = n2(np.floor(XC / 2) * 0.16, YC * 0.09)                 # pm10: spurs down the wall, not level stripes
    c = np.where(v > 0.62, fr[2], np.where(v < 0.3, fr[0], fr[1]))
    lit = (c == fr[0]) & m                                      # pm10: no lone lit lens patches in the wall
    c = np.where(lit & ~_drop_small(lit, 14), fr[1], c)
    c = np.where(YY == WALL[XX], fr[0], c)
    img[m] = c[m]
    # the rim's forest edge: low rounded crown lumps along the skyline (varied widths, gaps), so the wall
    # reads as forested caldera rim, not a ruled haze band
    r = rng(53)
    x = 0
    while x < W:
        w = 3 + int(r.random() * 5)
        hh = 1 + (r.random() < 0.45)
        if r.random() < 0.7:
            for k in range(w):
                t = WALL[min(W - 1, x + k)]
                lift = hh if 0 < k < w - 1 else hh - 1
                for j in range(lift):
                    put(img, x + k, t - 1 - j, fr[0] if k < w - 1 else fr[1])
        x += w + int(r.random() * 3)


def paint_abang(P, img):
    ab = P.ramp('abang')
    n2 = vnoise2(57)
    m = (YY >= ABANG[XX]) & (YY < SHORE[XX])
    v = n2(XC * 0.22, YC * 0.22)
    d = YY - ABANG[XX]
    c = np.where(v > 0.6, ab[2], np.where(v < 0.32, ab[0], ab[1]))
    c = np.where((d > 6) & (v > 0.74), ab[3], c)
    img[m] = c[m]
    # canopy crowns on the skyline: small lumps (no comb)
    r = rng(58)
    x = 278
    while x < W:
        t = ABANG[min(W - 1, x)]
        w = 3 + int(r.random() * 3)
        for k in range(w):
            hh = int(round(1.6 * math.sin(math.pi * (k + 0.5) / w)))
            for j in range(hh):
                put(img, x + k, t - 1 - j, ab[0] if k < w // 2 else ab[1])
        x += w + int(r.random() * 2)


def _drop_small(mask, min_px):
    """Remove 4-connected components smaller than min_px (as half-dome.drop_small)."""
    lab = np.zeros(mask.shape, dtype=np.int32)
    out = mask.copy()
    hh, ww = mask.shape
    cur = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        cur += 1
        stack, comp = [(y0, x0)], []
        lab[y0, x0] = cur
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < hh and 0 <= xx < ww and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur
                    stack.append((yy, xx))
        if len(comp) < min_px:
            for y, x in comp:
                out[y, x] = False
    return out


def paint_cone(P, img, tod):
    """Upper cone olive-brown scoria with radial gullies, lower green casuarina/scrub in tongues up the
    gullies, old blackish lava at the left foot (ref-3)."""
    sc, co, lv = P.ramp('scoria'), P.ramp('cone'), P.ramp('lava')
    m = (YY >= CONE[XX]) & (YY < WY) & (XX >= 56) & (XX < 312)
    a = (WY - YC) / (WY - SY)                                   # 0 at the shore, 1 at the summit
    xq = np.floor(XC / 2) * 2 + 1
    phi = np.arctan2(xq - SX, np.maximum(YC - SY + 4, 1))       # fall-line angle from the summit
    g = vnoise(61)(phi * 34 + 40)                               # gullies: constant along the fall line
    g2 = vnoise(62)(phi * 13 + 10)
    n2 = vnoise2(63)
    rough = n2(XC * 0.18, YC * 0.3)
    # scoria / green boundary: higher on the gully floors (green tongues climb them), with 2-D wobble
    edge = 0.52 + (g2 - 0.5) * 0.22 + (rough - 0.5) * 0.12 - (g > 0.62) * 0.08
    upper = a > edge
    right = phi > 0.32 + (g2 - 0.5) * 0.3 + (rough - 0.5) * 0.1   # the shaded side: a ridge line from the rim
    if tod == 'night':                                          # pm10 (findings-c9): moonlit from the right
        right = ~right                                          # (moon upper right), not the noon split darkened
    # pm10 (lead-review-pm9: a checkerboard of brown squares): broad lava flows in 3 tones, each a wide
    # tongue along the fall line (low angular frequency, smooth in altitude), lit left, shaded right
    fl = vnoise(64)(phi * 4 + 5) + (n2(phi * 2 + 20, a * 1.2) - 0.5) * 0.3
    s_idx = np.where(right, np.where(fl > 0.58, 3, 2), np.where(fl < 0.42, 0, 1))
    c = np.array(sc)[s_idx]
    # green: crowns of casuarina/scrub as 2-D patches, darker in the gullies and on the right
    gv = n2(XC * 0.16 + 30, YC * 0.24)
    g_idx = np.clip(1 + right.astype(int) + (gv > 0.68) - (gv < 0.28), 0, 3)
    c = np.where(upper, c, np.array(co)[g_idx])
    # the lit scoria crest row under the summit skyline (no outline: one value step)
    c = np.where((YY == CONE[XX]) & (a > 0.6), sc[0] if tod != 'night' else sc[0], c)
    # old lava fields at the left foot: blocky black-brown tongues following the fall line, patched with grass
    lvn = n2(phi * 10 + 7, a * 3 + 3)                           # pm10: broader fields (narrow tongues read as logs)
    # extent tapers to the east as a soft envelope (no vertical edge): reach in altitude falls with x
    reach = 0.34 * np.clip(1 - np.abs(XC - 140) / 42, 0, 1) ** 0.7 + (g2 - 0.5) * 0.16 - (g > 0.6) * 0.05
    lava = (a < reach) & (lvn > 0.48) & (YY < WY - 1)
    lava = _drop_small(lava & m, 40)                            # pm10: no stray sticks/flecks of lava
    lv_idx = np.clip((n2(phi * 40, a * 12) > 0.6).astype(int) + (g > 0.62), 0, 2)
    c = np.where(lava, np.array(lv)[lv_idx], c)
    grass = lava & (n2(phi * 30 + 90, a * 9) > 0.68)
    c = np.where(grass, co[3], c)
    img[m] = c[m]
    despeckle(img, mask=m, passes=2)
    return m


def paint_village(P, img, night, lights, lit=None):
    """Toya Bungkah / Songan along the far shore: a continuous low band of red-tile and tin roofs, walls,
    trees and a few shrines, 2-3 px houses (6 m at 3.5 km)."""
    lit = night if lit is None else lit
    r = rng(71)
    ab = P.ramp('abang')
    if lit and not night:                                       # pm10: at dawn the shore trees take the slope's
        ab = P.ramp('cone')[1:] + P.ramp('cone')[-1:]           # olive (a dark green bar doubled by the mirror)
    for x in range(86, 300):
        h_ = 2 + int(vnoise(72)(x * 0.3) * 2.5)
        for j in range(h_):
            y = WY - 1 - j
            if y >= max(CONE[x], WALL[x]) - (1 if x > 270 else 0):
                put(img, x, y, ab[1] if j < h_ - 1 else ab[0])
    x = 92
    cn = vnoise(73)
    while x < 292:
        w = 2 + int(r.random() * 2)
        dense = cn(x * 0.07) > 0.42                             # houses in clusters, gardens/trees between
        if r.random() < (0.85 if dense else 0.15):
            y = WY - 1 - (r.random() < 0.4)
            roof = P('roof', 0 if r.random() < 0.6 else 1) if r.random() < 0.55 else P('tin', int(r.random() < 0.5))
            for k in range(w):
                put(img, x + k, y - 1, roof)
                put(img, x + k, y, P('wall', 1 if k < w - 1 else 2) if not night else P('wall', 2))
            if lit and r.random() < (0.55 if night else 0.3):
                put(img, x + w - 1, y, P('win'))
                lights.append((x + w - 1, y))
            if dense and r.random() < 0.5 and y == WY - 1:      # a second roof behind, stepping up the slope
                for k in range(-1, w - 1):
                    put(img, x + k, y - 2, P('tin', 0) if roof != P('tin', 0) else P('roof', 1))
            # pm10 (findings-c9: a row of specks of one kind): in the clusters, houses climb the lower slope in
            # 2-3 rows (Toya Bungkah), each 3-4 px with its own roof colour
            if dense:
                for lvl in (1, 2):
                    if r.random() < (0.55 if lvl == 1 else 0.3):
                        ox = x + int(r.random() * 3) - 1
                        ww = 3 + (r.random() < 0.4)
                        yy = y - 2 * lvl - 1
                        if yy - 1 < max(CONE[min(W - 1, ox)], WALL[min(W - 1, ox)]) + 1:
                            continue
                        rf = P('roof', int(r.random() < 0.5)) if r.random() < 0.6 else P('tin', int(r.random() < 0.5))
                        for k in range(ww):
                            put(img, ox + k, yy - 1, rf)
                            put(img, ox + k, yy, P('wall', 0 if k < ww - 1 else 2) if not night else P('wall', 2))
                        if lit and r.random() < 0.4:
                            put(img, ox + 1, yy, P('win'))
                            lights.append((ox + 1, yy))
        elif not dense:                                         # garden trees: a 3-row crown
            for k in range(w + 1):
                for j in range(2 + (0 < k < w)):
                    put(img, x + k, WY - 1 - j, ab[2] if j == 0 else ab[1])
        x += w + int(r.random() * 2)
    for sx in (148, 238):                                       # village temples: a small dark meru each
        for j, hw in enumerate((2, 2, 1, 1, 0)):
            for k in range(-hw, hw + 1):
                put(img, sx + k, WY - 2 - j, P('ijuk', 0 if k <= 0 else 1))
    # fish-farm rafts (karamba) offshore: short rows of small dark squares on the water, drawn later


def palm(img, P, x0, base, h, lean, seed, fronds=7, ramp='cone'):
    """A coconut palm: a curved 2-3 px trunk and a crown of drooping fronds (2 px thick, lit tops)."""
    ab, tr = P.ramp(ramp), P.ramp('trunk')                     # fronds yellow-green: they read on dark forest
    r = rng(seed)
    top = (x0 + lean, base - h)
    tw = 5 if h > 70 else 3
    for k in range(h + 1):
        u = k / h
        x = x0 + lean * u ** 1.8
        y = base - k
        w = tw if u < 0.8 else tw - 1                       # pm10: taper only near the crown (no mid-trunk notch)
        for dx in range(w):
            put(img, int(round(x)) + dx, y, tr[0] if dx < (w + 1) // 2 - 1 or dx == 0 else tr[1])
    cx, cy = int(round(top[0])) + 1, top[1]
    # pm9 (open fault: stringy, umbrella-arch crown): fronds radiate as a star, from hanging below the
    # horizontal on both sides to a short upright spear, each with its own length and droop
    angs = [i / (fronds - 1) + (r.random() - 0.5) * 0.08 for i in range(fronds)]
    for f in angs:
        th = math.pi * (0.88 + 1.24 * f)                        # 158 deg .. 381 deg: hanging left .. hanging right
        up = -math.sin(th)                                      # 1 = straight up
        ln = (22 + r.random() * 10) * h / 96 + 6
        ln *= 0.65 + 0.35 * (1 - max(0.0, up) ** 2) + r.random() * 0.15   # upright spears shorter
        droop = 0.45 + r.random() * 0.45
        dxv, dyv = math.cos(th), math.sin(th)
        for k in range(int(ln)):
            u = k / ln
            x = cx + dxv * k
            y = cy + dyv * k * 0.7 + (u ** 2) * ln * droop       # droop
            put(img, x, y, ab[0] if u < 0.55 else ab[1])
            put(img, x, y + 1, ab[1])
            if u < 0.8:
                put(img, x, y + 2, ab[2])
            if u > 0.15 and k % 2 == 0:                         # leaflets hanging from the rachis
                put(img, x, y + 3, ab[2] if u < 0.7 else ab[3])
                if u > 0.4 and k % 4 == 0:
                    put(img, x, y + 4, ab[3])
    for dx in (-1, 0, 1, 2, 3):                                 # the nut cluster
        put(img, cx + dx - 1, cy + 2, tr[1])
        put(img, cx + dx - 1, cy + 3, ab[3])


def meru(img, P, cx, base, tiers, w0, night, lights):
    """A Balinese meru: a stone base and `tiers` black ijuk roofs narrowing upward, dark wood between."""
    st, ij = P.ramp('stone'), P.ramp('ijuk')
    bw = w0 - 4
    for y in range(base - 5, base + 1):                         # stone base (bebaturan)
        for x in range(cx - bw // 2, cx + bw // 2 + 1):
            put(img, x, y, st[0] if y == base - 5 else (st[1] if x < cx + bw // 2 else st[2]))
    y = base - 6
    for t in range(tiers):
        w = max(5, int(round(w0 - t * (w0 - 5) / max(1, tiers - 1))))
        for x in range(cx - w // 2, cx + w // 2 + 1):           # eaves flare: 2 rows, lit top
            put(img, x, y, ij[0] if x <= cx else ij[1])
            put(img, x, y - 1, ij[1] if abs(x - cx) < w // 2 else ij[0])
        for x in range(cx - w // 2 + 1, cx + w // 2):
            put(img, x, y - 2, ij[1])
        y -= 3
        for x in range(cx - 1, cx + 2):                         # the dark wooden storey between roofs
            put(img, x, y + 0, ij[2])
        y -= 1
    for k in range(3):                                          # the finial
        put(img, cx, y - k, P('stone', 0) if k else ij[0])


def temple(img, P, night, lights):
    """Trunyan's temple on the near shore: a dark volcanic-stone wall with coping, a candi bentar split gate,
    a 7-tier meru and a small 3-tier one behind the wall, frangipani and bananas."""
    st = P.ramp('stone')
    x0, x1 = 6, 118
    meru(img, P, 34, SHORE[34] - 6, 7, 21, night, lights)
    meru(img, P, 96, SHORE[96] - 6, 3, 11, night, lights)
    # shrines' small pavilion (bale) with orange tiles between the meru
    pv = P.ramp('pav')
    for x in range(56, 70):
        put(img, x, SHORE[60] - 13, pv[0] if x < 63 else pv[1])
        put(img, x + (1 if x < 69 else 0), SHORE[60] - 12, pv[1])
    for y in range(SHORE[60] - 11, SHORE[60] - 5):
        put(img, 57, y, P('trunk', 1))
        put(img, 58, y, P('trunk', 1))
        put(img, 67, y, P('trunk', 1))
        put(img, 68, y, P('trunk', 1))
    # pm10 (findings-c9: a plain grey box wall): a coping cap with its shadow row, and recessed carved panels
    # of varied width along the wall (paduraksa-style), lit on their left jamb
    rp_ = rng(377)
    panels, px_ = [], x0 + 3
    while px_ < x1 - 6:
        pw = 3 + int(rp_.random() * 3)
        panels.append((px_, px_ + pw))
        px_ += pw + 4 + int(rp_.random() * 5)
    for x in range(x0, x1):
        top = SHORE[x] - 6
        inp = next(((a, b) for (a, b) in panels if a <= x < b), None)
        for y in range(top, SHORE[x] + 1):
            c = st[0] if y == top else (st[2] if y == top + 1 else (st[1] if y < SHORE[x] - 1 else st[2]))
            if inp and top + 3 <= y <= SHORE[x] - 2:
                c = st[0] if x == inp[0] else st[2]
            put(img, x, y, c)
    # candi bentar: a split gate, two solid stepped towers whose inner faces are cut sheer (ref-6 style
    # carved grey stone), outer sides stepping in toward the top
    gx = 76
    gb = SHORE[gx]
    for side in (-1, 1):
        inner = gx - 2 if side < 0 else gx + 2                  # the cut face column
        for k in range(17):
            y = gb - k
            wdt = 6 - (k > 9) - (k > 12) - (k > 14)
            for j in range(wdt):
                x = inner + side * j
                c = st[0] if (k in (9, 12) or j == 0) else (st[1] if j < wdt - 1 else st[2])
                put(img, x, y, c)
    if night:
        for lx in (gx - 1, gx + 1):
            put(img, lx, gb - 3, P('lamp'))
            lights.append((lx, gb - 3))


def frangipani(img, P, x, base, h, r):
    """Plumeria (pm9: was a flat mushroom pad): a short grey trunk forking into 2-3 thick limbs that rise in a
    candelabra, each limb ending in its own rounded leaf clump at a different height (clumps overlap, gaps of
    sky between them), white-cream flowers in small clusters on the clump tops."""
    ab, tr = P.ramp('abang'), P.ramp('trunk')
    fork = int(base - h * 0.35)
    for y in range(fork, base + 1):
        put(img, x, y, tr[0])
        put(img, x + 1, y, tr[1])
    n = 3 if h >= 10 else 2
    offs = [(-h * 0.55, h * 0.70), (h * 0.62, h * 0.62), (0.1 * h, h * 0.92)][:n]
    clumps = []
    for k, (dx, up) in enumerate(offs):
        dx += (r.random() - 0.5) * 2
        up += (r.random() - 0.5) * 1.5
        ex, ey = x + 0.5 + dx, base - up
        steps = int(max(abs(dx), fork - ey)) + 1
        for s in range(steps + 1):                                # a 2-px limb from the fork, curving up
            u = s / steps
            lx = x + 0.5 + dx * (u ** 0.7)
            ly = fork - (fork - ey) * u
            put(img, int(lx), int(ly), tr[0])
            put(img, int(lx) + 1, int(ly), tr[1])
        clumps.append((ex, ey, 2.6 + h * 0.2 + r.random() * 1.2))
    for (ex, ey, rw) in sorted(clumps, key=lambda c: c[1]):       # higher clumps first, lower ones in front
        rh = rw * 0.8                                              # pm10: rounder, lumpy clumps (no flat pads)
        for yy in range(int(ey - rh) - 2, int(ey + rh * 0.6) + 2):
            for xx in range(int(ex - rw) - 2, int(ex + rw) + 3):
                u = (xx + 0.5 - ex) / rw
                v = (ey - (yy + 0.5)) / rh
                lump = 1.0 + 0.22 * math.sin(math.atan2(v, u) * 5 + ex)
                if u * u + v * v <= lump and v > -0.7:
                    put(img, xx, yy, ab[0] if (v > 0.3 and u < 0.25) else ab[1] if v > -0.3 else ab[2])
        for _ in range(3):                                         # flower clusters (2x1 + 1) on the top
            fx = int(ex + (r.random() - 0.5) * rw)
            fy = int(ey - rh * 0.55)
            put(img, fx, fy, P('bloom'))
            put(img, fx + 1, fy, P('bloom'))
            if r.random() < 0.5:
                put(img, fx, fy - 1, P('bloom'))


def jetty(img, P, night, lights):
    """Stone jetty and an orange-tiled pavilion on posts over the water (ref-6), a canoe tied alongside."""
    st, pv, tr = P.ramp('stone'), P.ramp('pav'), P.ramp('trunk')
    # the jetty runs out from the shore toward the far side (up the image), narrowing with distance
    for y in range(166, H):
        yc = min(y, SHORE[236])
        u = (SHORE[236] - yc) / (SHORE[236] - 166)
        hw = int(round(9 - 4 * u)) + max(0, y - SHORE[236]) // 3
        cx = 236 - int(round(6 * u))
        for x in range(cx - hw, cx + hw + 1):
            put(img, x, y, st[0] if y < SHORE[236] - 1 and x < cx + hw else st[1])
        put(img, cx + hw + 1, y, st[2])
        put(img, cx + hw + 2, y, st[2])
        # pm10 (findings-c9: a flat slab on the water): its shadow on the water beside the side face, with
        # the piles standing in it every few rows (2 px, darkest tone)
        if y < SHORE[236] - 1:
            wr = P.ramp('water')
            for dx in (3,):                                     # pm10: a dark under-edge with the piles in it
                put(img, cx + hw + dx, y, P('ijuk', 1) if (y - 166) % 5 in (2, 3) and dx == 3 else (wr[-1] if dx == 4 else P('sand', 1)))
    # pavilion at the far end: posts + hip roof of orange tile
    px, py = 230, 166
    for y in range(py - 7, py + 1):
        for x in (px - 7, px - 6, px + 5, px + 6):
            put(img, x, y, tr[1])
    for k, (dx0, dx1) in enumerate(((-3, 3), (-6, 6), (-9, 9), (-10, 10))):
        y = py - 13 + k
        for x in range(px + dx0, px + dx1 + 1):
            put(img, x, y, pv[0] if x < px + 2 and k < 3 else pv[1])
    for x in range(px - 10, px + 11):
        put(img, x, py - 9, tr[1])
    if night:
        put(img, px - 1, py - 7, P('lamp'))
        put(img, px, py - 7, P('lamp'))
        lights.append((px, py - 7))


def canoe(img, P, x, y, ln):
    """A jukung: a long dark hull (2 rows) with an upturned prow, outrigger float alongside, a person."""
    tr, wl = P.ramp('trunk'), P.ramp('wall')
    for k in range(ln):
        put(img, x + k, y, wl[1] if k < ln - 2 else tr[0])
        put(img, x + k, y + 1, tr[1])
    put(img, x - 1, y - 1, wl[1])
    put(img, x + ln, y - 1, wl[1])
    for k in range(3, ln - 3):                                  # the outrigger float, nearer, 2 px wide band
        if k % 6 in (0, 1, 2, 3):
            put(img, x + k, y + 3, tr[1])
    for yy in range(y - 4, y):                                  # the paddler
        put(img, x + ln // 2, yy, P('ijuk', 0))
        put(img, x + ln // 2 + 1, yy, P('ijuk', 1))


class Scene:
    def __init__(self, tod):
        self.tod = tod
        self.night = night = tod == 'night'
        self.dawn = dawn = tod == 'dawn'
        self.P = P = Palette(PAL[tod], keep_apart=[{'cone', 'abang'}, {'scoria', 'sand'}, {'stone', 'scoria'},
                                                   {'stone', 'lava'}, {'sand', 'lava'}, {'stone', 'sand'}])
        self.sky = layer()
        paint_sky(P, self.sky, WY, calm=70, clamp=True)
        self.orb = (276, 22, 4.4) if night else (272, 16, 5.0)   # pm9: so the one glitter path lies in the open
        if not dawn:                                            # dawn: the sun rises behind the viewer
            paint_orb(P, self.sky, *self.orb, crescent=night)
        self.skyset = set(P.ramp('sky'))
        r = rng(19)
        # cumulus building on the caldera rim (ref-4, ref-1): bases hidden behind the wall, never in the
        # title corner; one higher cloud over the cone's right
        self.clouds = []
        for (x, y, w, h) in ((2, 87, 50, 22), (42, 93, 36, 16), (250, 90, 44, 20),
                             (150, 30, 34, 10)):          # pm10: rim heaps sized to the taller wall; lone puff gone
            self.clouds.append((x, y, cloud_sprite(P, r, w, h)))
        land = layer()
        paint_far(P, land)
        paint_abang(P, land)
        self.cone_mask = paint_cone(P, land, tod)
        self.lights = []
        paint_village(P, land, night, self.lights, lit=night or dawn)
        self.land = land
        self.stars = star_field(5, 140, 100) if night else None
        self.lut = make_lut(P, ['water', 'scoria', 'cone', 'far', 'abang', 'lava'],
                            mix=0.5 if dawn else 0.55, dark=0.86 if dawn else 0.92, flatten={'scoria': 2, 'cone': 2})
        if dawn:
            # pm9: make_lut's tinted nearest match flipped the green slopes to mauve/brown camo at dawn (skill
            # pitfall); in the mirror-calm dawn each land ramp reflects one step darker within itself
            self.lut = np.array(self.lut).copy()
            for rname in ('cone', 'scoria', 'abang', 'lava'):
                rp = P.ramp(rname)
                for i, ci in enumerate(rp):
                    self.lut[ci] = rp[min(i + 2, len(rp) - 1)]       # two steps darker: water, not land
        # dawn: the climbers' headlamps strung up the north-east shoulder, the crowd on the crater rim
        self.lamps = []
        if dawn:
            rl = rng(85)
            for (xa, ya), (xb, yb) in zip(ROUTE, ROUTE[1:]):
                n = max(1, int(math.hypot(xb - xa, yb - ya) / 3))
                for k in range(n):
                    if rl.random() < 0.55:
                        u = k / n
                        self.lamps.append((int(round(xa + (xb - xa) * u)), int(round(ya + (yb - ya) * u))))
            for x in range(204, 226, 3):
                if rl.random() < 0.7:
                    self.lamps.append((x, int(CONE[x]) + 1))
        self.glitter = Glitter(P, self.orb[0] - 2, WY + 4, 176, n=32, seed=1000, spread0=1.5, spread_k=0.1)   # pm10: one narrow path
        # pm9: a few ripple rows (wind lanes) of long thin dashes, grouped in 4 bands at uneven depths, each
        # dash bobbing 1-2 px periodically (seamless in NF); the rest of the lake stays calm
        rr = rng(1717)
        self.ripples = []
        for yb, nrow, dens in ((WY + 14, 2, 0.30), (WY + 24, 3, 0.40), (WY + 37, 2, 0.35), (WY + 47, 3, 0.45)):
            for k in range(nrow):
                y = yb + k * 2 + int(rr.random() * 2)
                x = int(rr.random() * 20)
                while x < W:
                    ln = 5 + int(rr.random() * (8 + (y - WY) * 0.2))
                    if rr.random() < dens:
                        self.ripples.append((x, y, ln, rr.random() * 2 * math.pi, rr.random() < 0.4))
                    x += ln + 6 + int(rr.random() * 22)
        self.edge = waterline(P, seed=97) if dawn else None     # calm dawn: a broken sky-lit shore line
        # rim lights at night: Penelokan/Kintamani along the caldera's left rim, strings with gaps
        self.rim = []
        if night:
            rr = rng(81)
            x = 2
            while x < 110:
                if vnoise(82)(x * 0.08) > 0.38:
                    self.rim.append((x, WALL[x] + 1 + int(rr.random() < 0.3)))
                x += 2 + int(rr.random() * 4)
        # near shore: dark volcanic sand + stone, temple, palms, jetty, canoe
        near = layer()
        sd = P.ramp('sand')
        n2 = vnoise2(90)
        for x in range(W):
            for y in range(SHORE[x], H):
                d = y - SHORE[x]
                v = n2((x + 0.5) * 0.2, (y + 0.5) * 0.3)
                near[y, x] = sd[0] if d == 0 else (sd[1] if v < 0.55 or d < 3 else sd[2])
        temple(near, P, night, self.lights)
        rf = rng(91)
        for (x, h) in ((14, 12), (112, 10), (130, 9)):
            frangipani(near, P, x, SHORE[x] - 1, h, rf)
        jetty(near, P, night, self.lights)
        # shore plants along the water's edge and foreground foliage in both bottom corners (ref-1's
        # leaves): lumpy mounds of 2-D texture, lit tops, darker toward the frame bottom
        ab = P.ramp('abang')
        nb = vnoise(93)
        nt = vnoise2(94)
        for x in range(W):
            corner = max(0.0, 1 - x / 70) ** 1.3 * 18 + max(0.0, (x - 262) / 58) ** 1.2 * 16
            hgt = int(round(corner + 1.5 + nb(x * 0.22) * 3.5))
            top = H - hgt if corner > 2 else SHORE[x] + 3 + int(nb(x * 0.13 + 9) * 3)
            if corner <= 2 and 205 <= x <= 248:
                continue                                        # the jetty's foot stays open
            for y in range(max(0, top), H):
                v = nt((x + 0.5) * 0.3, (y + 0.5) * 0.35)
                d = y - top
                near[y, x] = ab[0] if (d == 0 and v > 0.4) else ab[1] if (d < 3 or v > 0.62) else ab[2] if v > 0.3 else ab[3]
        self.near = near
        fg = layer()
        pr = 'abang' if night else 'cone'                       # night: near palms are dark silhouettes
        palm(fg, P, 302, H + 2, 98, -12, 7, fronds=9, ramp=pr)
        palm(fg, P, 128, SHORE[128] + 1, 50, 5, 9, fronds=7, ramp=pr)
        self.fg = fg

    def calm_ripples(self, img, fi):
        """pm9: the few wind-lane ripple rows; light dashes by day (one step lighter than the water under
        them), dark dashes at night; each dash bobs whole pixels on its own phase (periodic in NF)."""
        P = self.P
        wr = P.ramp('water')
        w5 = wr[min(5, len(wr) - 1)]
        ph = 2 * math.pi * fi / NF
        for (x, y, ln, p0, dark) in self.ripples:
            if y >= H:
                continue
            dx = int(round(math.sin(ph + p0) * 1.4))
            # a ripple = lit crest row over a darker trough row (never a lone 1-px streak on flat water)
            top = wr[2] if self.night else wr[1]
            for j in range(ln):
                xx = x + dx + j
                if 0 <= xx < W:
                    img[y, xx] = top
                    if j >= 1 and y + 1 < H and (j < ln - 1 or dark):
                        img[y + 1, xx] = w5

    def frame(self, fi=0):
        P, night = self.P, self.night
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.full(W, WY - 20), sky=self.skyset)
        mark('stars', img)
        for x, y, spr in self.clouds:
            blit(img, spr, x, y)
        mark('clouds', img)
        stamp(img, self.land)
        for (x, y) in self.rim:
            put(img, x, y, P('win'))
        for (x, y) in self.lamps:
            put(img, x, y, P('headlamp'))
        mark('land', img)
        upper = img.copy()
        # pm10: the sky's ordered-dither rows mirrored low in the water read as a ruled stipple line (night,
        # native row ~182): in the mirror source, each 1-px checker cell of the sky takes the row above
        y1_ = WY - 20
        for _ in range(3):                                      # dither bands are 2-3 rows deep
            sk = upper[1:y1_, 1:-1]
            lft, rgt, abv = upper[1:y1_, :-2], upper[1:y1_, 2:], upper[0:y1_ - 1, 1:-1]
            chk = (lft == rgt) & (sk != lft)
            sk[chk] = abv[chk]
        if self.dawn:                                           # mirror-calm at dawn (notes.md)
            paint_lake(P, img, upper, WY, self.lut, fi, NF, edge=None, night=False, calm=6, shimmer=0.45,
                       shimmer_grow=0.03, ripples=False)
        else:
            # pm9 (lead-review-pm8: the whole lake covered in glitter speckle): calm water, a clean mirror,
            # no per-row ripple dashes; a few ripple rows (calm_ripples) and ONE glitter path under the sun
            paint_lake(P, img, upper, WY, self.lut, fi, NF, edge=None, night=night, calm=10, shimmer=0.3,
                       shimmer_grow=0.025, ripples=False)
            self.calm_ripples(img, fi)
        mark('water-detail', img)
        # fish-farm rafts offshore of the far shore (ref-4)
        for (rx, ry, n) in ((54, 131, 5), (150, 130, 3), (262, 132, 4)):
            for k in range(n):
                for dx in range(3):
                    put(img, rx + k * 4 + dx, ry, P('trunk', 1) if not night else P('sand', 0))
                    put(img, rx + k * 4 + dx, ry + 1, P('trunk', 0) if not night else P('sand', 1))   # pm10: 2-row frames
                put(img, rx + k * 4 + 1, ry - 1, P('tin', 1))
            for dx in range(3):                                     # pm10: a keeper's hut on the first raft
                put(img, rx + dx, ry - 2, P('roof', 1) if not night else P('tin', 1))
                put(img, rx + dx, ry - 1, P('wall', 1) if not night else P('wall', 2))
        if night or self.dawn:
            light_streaks(P, img, [(x, y) for (x, y) in self.lights if WY - 4 <= y < WY], WY, fi, NF)
        if not self.dawn:
            self.glitter.draw(img, fi)                              # sun path by day, moon path at night
        mark('glitter', img)
        canoe(img, P, 160, 166, 18)
        stamp(img, self.near)
        stamp(img, self.fg)
        mark('near', img)
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--loop', action='store_true')
    ap.add_argument('--export')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    stats = {}
    for tod in ('noon', 'night', 'dawn'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = save_still(sc.P, f0, a.out, PEAK, HOURS[tod])
        stats[tod] = dict(check_frame(sc.P, f0), **check_png(app, sc.P), palette_raw=sc.P.raw_entries)
        if a.loop and tod != 'dawn':                    # pm9: seamless loop (glitter period 16, streaks 3)
            from pixlib import save_gif
            frames = [sc.frame(i) for i in range(NF)]
            fN = sc.frame(NF)
            stats[tod]['seam_diff_pixels'] = int((fN != frames[0]).sum())
            steps = [int((frames[i] != frames[(i + 1) % NF]).sum()) for i in range(NF)]
            stats[tod]['seam_step_changed_px'] = steps[-1]
            stats[tod]['max_ordinary_step_px'] = max(steps[:-1])
            name = f'b-pixel-{PEAK}-loop.gif' if tod == 'noon' else f'b-pixel-{PEAK}-night-loop.gif'
            save_gif(sc.P, frames, os.path.join(a.out, name), frame_ms=FRAME_MS)
    if a.export:                                        # the app's layer folder (summit-pixel-layers/1)
        from pixlib import export_scene
        res = export_scene(lambda tod: Scene(tod), {'noon': 'noon', 'night': 'night', 'dawn': 'dawn'}, a.export,
                           NF, FRAME_MS,
                           phases={'night': 'night', 'blue': 'night', 'dawn': 'dawn', 'goldenAM': 'dawn',
                                   'day': 'noon', 'goldenPM': 'noon', 'dusk': 'noon'},
                           check=a.check)
        stats['export'] = dict(dir=a.export, differing_px=res)
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
