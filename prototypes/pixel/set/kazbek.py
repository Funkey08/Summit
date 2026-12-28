"""Mount Kazbek from above Stepantsminda, Greater Caucasus, Georgia (pixel set, slot 3, evening cycle 3).

The view (notes, ref-1/ref-3/ref-5): looking WNW across the Terek in July. The broad red-brown volcano with long
white snow ribs and the Gergeti glacier tongue rises to the upper right, the lower snowy peaks of the massif to the
left; in front, green ridges fade into blue haze; the Gergeti Trinity Church (cross-dome church with tall drum and
cone + separate bell tower) stands alone on the crest of its grassy ridge above a dark pine plantation; Gergeti's
tin roofs (red, green, blue, silver) grow into the slope above the grey braided Terek; a flowering hay meadow with
haystacks, cattle and a horse in front, a crooked Caucasian birch framing the right edge, a griffon vulture
soaring. Night: crescent moon, stars, warm windows, the church floodlit.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/kazbek.py --out <dir>
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, vnoise2, Palette, paint_sky, paint_orb, star_field,
                    draw_stars, save_still, check_png, check_frame, mark, export_scene)
from pixlib.canvas import despeckle

PEAK = 'kazbek'
FRAME_MS, NF = 90, 72

PAL = {                     # Kazbegi in July: red-brown andesite, white ribs, green ridges, tin roofs, hay meadow
    'noon': dict(
        sky=['#3c78c4', '#4a88d0', '#5e99d8', '#78aade', '#94bce4', '#b0cde9'],
        sun='#fffbea', cloud=['#ffffff', '#e2e8f0', '#bcc8d8'],
        snow=['#f6f8fb', '#d3dcea', '#a9b6cc'],
        rock=['#b07a62', '#8f5c4a', '#6e4439', '#50302c'],                  # red-brown andesite
        haze=['#a9bccc', '#8ea5bc', '#7690a8'],                             # far ridges in blue haze
        mid=['#86a48a', '#6b8a72'],                                         # middle ridges, green-grey
        green=['#b0cc66', '#8bad4c', '#65893b', '#45652d'],                 # meadows, near ridge
        pine=['#30493a', '#22362b'],                                        # pine plantation
        church=['#6e5e54', '#352b2a'],                                      # the church's stone in silhouette
        roof=['#bf4a3a', '#4c8f5c', '#4f76ac', '#c8d0d8'],                  # tin roofs: red, green, blue, silver
        roofd=['#8e3a30', '#3a6e48', '#3b5a88', '#a9b6cc'],                 # their shaded slopes
        wall=['#dcd5c6', '#aaa294'],
        bark=['#f2eee2', '#2e2a26'],
        flower=['#ecd44c', '#9a7cd2'],                                      # Inula yellow, scabious violet
        hay=['#dcbc6c', '#b4924c', '#86683a'],
        win='#3a3034', bird='#3a2e2a', star='#ffffff', star2='#ffffff',
    ),
    'night': dict(
        sky=['#04070f', '#080e1e', '#0d162e', '#132040', '#1a2a50', '#24365f'],
        sun='#f1edd8', cloud=['#6c7ba3', '#55638c', '#404d75'],
        snow=['#c3cfea', '#98a6cf', '#7181ad'],
        rock=['#4a4462', '#3c3854', '#302d46', '#242238'],
        haze=['#33406a', '#2c3860', '#253154'],
        mid=['#263450', '#212d46'],
        green=['#2a3a44', '#22313a', '#1b2830', '#141f26'],
        pine=['#121a20', '#0d1418'],
        church=['#f0d49a', '#c09a62'],                                      # floodlit stone
        roof=['#4a3446', '#2c3a44', '#2c3654', '#56607a'],
        roofd=['#302d46', '#1b2830', '#242238', '#4a4462'],                 # existing night hexes (no new colours)
        wall=['#4c4a5c', '#3a384a'],
        bark=['#8a90a8', '#101418'],
        flower=['#3a4250', '#30344a'],
        hay=['#4a4a5a', '#3a3a4a', '#2c2c3a'],
        win='#ffcf6e', bird='#9aa6c8', star='#fff8e6', star2='#9aa6c8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def interp(pts, x):
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / float(x1 - x0)
    return pts[-1][1]


def profile(pts, x0, x1, rough, seed, amp=1.6, sc=3.0):
    n = vnoise(seed)
    out = np.full(W, 999.0)
    for x in range(max(0, x0), min(W, x1)):
        out[x] = interp(pts, x) + (n(x / sc) - 0.5) * amp * rough
    return np.round(out)


def cloud(img, P, cx, cy, w, h, seed):
    """A fair-weather cumulus: overlapping lobes, lit crown, shaded foot that is never ruled."""
    r = rng(seed)
    cl = P.ramp('cloud')
    lobes = []
    x = cx - w / 2.0
    while x < cx + w / 2.0:
        rw = 3 + r.random() * 3
        t = 1 - 0.6 * abs(x - cx) / (w / 2.0 + 1)
        lobes.append((x + rw * 0.5, cy - h * 0.5 * t + r.random() * 3.0 - 1.0, rw * 1.1, h * 0.6 * t + 1.5 + r.random() * 1.5))
        x += rw * 0.9
    bn = vnoise(seed + 3)
    for (lx, ly, rw, rh) in lobes:
        for y in range(int(ly - rh) - 1, int(ly + rh) + 2):
            for xx in range(int(lx - rw) - 1, int(lx + rw) + 2):
                u, v = (xx + 0.5 - lx) / rw, (y + 0.5 - ly) / rh
                if u * u + v * v <= 1.0 and 0 <= xx < W and 0 <= y < H and y <= cy - 1 + bn(xx / 4.0) * 5:
                    img[y, xx] = cl[0] if v < -0.2 else cl[1] if v < 0.45 else cl[2]


def tin_house(img, P, x, yb, w, h, roofc, night=False, lit_win=False):
    """A plain Kazbegi house: rendered wall (lit front, shaded right end), a low-pitched tin roof in one colour
    with a darker lower row, one or two small windows (warm at night)."""
    wa, rf = P.ramp('wall'), P.ramp('roof')
    rc = rf[roofc]
    for y in range(yb - h, yb):
        for xx in range(x, x + w):
            put(img, xx, y, wa[0] if xx < x + w - 2 else wa[1])
    for k in range(3):                                   # roof: 3 rows, eaves 1 px over each end, low pitch
        y = yb - h - 3 + k
        for xx in range(x - 1 + (1 - k if k < 1 else 0), x + w + 1):
            put(img, xx, y, rc)
    for xx in range(x, x + w):
        put(img, xx, yb - h - 3, rc)
    for xx in range(x - 1, x + w + 1):                   # the roof's lower (shaded) row
        put(img, xx, yb - h - 1, rf[3] if roofc == 3 else rc)
    for wx in ([x + 1] if w < 8 else [x + 1, x + w - 4]):
        for k in range(2):
            put(img, wx, yb - h + 2 + k, P('win') if (lit_win or not night) else wa[1])
            put(img, wx + 1, yb - h + 2 + k, P('win') if (lit_win or not night) else wa[1])


def tin_house2(img, P, x, yb, w, h, ci, kind, night=False, lit_win=False):
    """A Gergeti house with a pitched tin roof. kind 'side': long wall facing us, the shaded gable end at the
    left with its triangle, the lit front slope as a parallelogram, a darker eave row; kind 'gable': the
    gable end facing us, roof triangle with a shade (left) and a lit (right) slope."""
    wa, rf, rd = P.ramp('wall'), P.ramp('roof'), P.ramp('roofd')
    lit, sh = rf[ci], rd[ci]
    if kind == 'gable':
        for y in range(yb - h, yb):
            for xx in range(x, x + w):
                put(img, xx, y, wa[0] if xx < x + w - 1 else wa[1])
        cx = x + (w - 1) / 2.0
        rh = (w + 3) // 3 + 1
        for k in range(rh):                                     # k = 0 at the eaves
            y = yb - h - 1 - k
            hw = (w / 2.0 + 1) * (1 - k / float(rh)) + 0.3
            for xx in range(int(math.floor(cx - hw + 0.5)), int(math.ceil(cx + hw - 0.5)) + 1):
                put(img, xx, y, lit if xx + 0.5 > cx + 0.5 else sh)
        for k in range(2):
            put(img, x + w // 2 - 1 + k, yb - 3, P('win') if (lit_win or not night) else wa[1])
            put(img, x + w // 2 - 1 + k, yb - 2, P('win') if (lit_win or not night) else wa[1])
        return
    g = 5                                                       # the gable end at the left, in shade
    rh = 3
    for y in range(yb - h, yb):
        for xx in range(x - g, x):
            put(img, xx, y, wa[1])
        for xx in range(x, x + w):
            put(img, xx, y, wa[0])
    xc = x - g / 2.0
    for k in range(rh):                                         # gable triangle (k = 0 under the ridge)
        y = yb - h - rh + k
        hw = (k + 1) * (g / 2.0) / rh
        for xx in range(int(round(xc - hw)), int(round(xc + hw))):
            put(img, xx, y, wa[1])
        put(img, int(round(xc - hw)) - 1, y, sh)                # the barge board on the gable's far rake
    for k in range(rh + 1):                                     # roof slope, ridge (k = 0) to eave
        y = yb - h - rh - 1 + k
        xl = int(round(xc + k * (x - xc) / float(rh + 1)))
        for xx in range(xl, x + w + 1):
            put(img, xx, y, sh if k == rh else lit)
        put(img, xl - 1, y, sh)                                 # the rake over the gable, in shade
    wx = x + 1 if w < 7 else x + 2
    for k in range(2):
        for wxx in ([wx] if w < 7 else [wx, x + w - 3]):
            put(img, wxx + k, yb - 3, P('win') if (lit_win or not night) else wa[1])
            put(img, wxx + k, yb - 2, P('win') if (lit_win or not night) else wa[1])


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'church'}, {'mid', 'haze'}, {'green', 'mid'}])
        self.sky = layer()
        paint_sky(P, self.sky, 112, calm=70, clamp=True)
        self.orb = (292, 18, 4.6) if night else (292, 17, 5.0)
        paint_orb(P, self.sky, *self.orb, crescent=night)
        self.skyset = set(P.ramp('sky'))
        land = self.land = layer()
        sn, rk, hz, md = P.ramp('snow'), P.ramp('rock'), P.ramp('haze'), P.ramp('mid')
        gr, pn, ch = P.ramp('green'), P.ramp('pine'), P.ramp('church')
        n2, n3 = vnoise2(31), vnoise2(37)

        # 1. the lower snowy peaks of the massif at the left (Ortsveri, Sabertse): hazier, dimmer than Kazbek
        lp = profile([(0, 92), (20, 86), (40, 80), (56, 74), (66, 71), (76, 74), (90, 72), (104, 66), (114, 64),
                      (124, 68), (140, 76), (160, 84)], 0, 162, 1.2, 11, amp=1.4, sc=2.5)
        lv = vnoise(12)
        for x in range(W):
            if lp[x] >= 999:
                continue
            for y in range(int(lp[x]), H):
                d = y - lp[x]
                rib = lv(x / 7.5 + y * 0.09)                     # a few broad ribs slanting down the faces
                xs = int(min(max(x - d * 0.5, 2), 159))
                face_r = lp[min(xs + 3, 161)] >= lp[max(xs - 3, 0)]   # faces turned right catch the sun
                if d < 11 + lv(x / 9.0 + 30) * 7 and (rib > 0.25 or d < 4):
                    c = sn[1] if face_r else sn[2]
                    if d < 2 and face_r:
                        c = sn[0] if x > 60 else sn[1]           # a crisp lit crest on the higher tops
                else:
                    c = hz[1] if (rib > 0.5 and face_r) else hz[2]
                land[y, x] = c

        # 2. Kazbek: a broad asymmetric volcanic cone, rounded summit block, the right flank falling in long
        #    icy ridges toward a lower subsidiary top
        crest = [(118, 98), (134, 90), (150, 80), (164, 70), (178, 59), (190, 49), (198, 42), (205, 37),
                 (211, 34), (217, 33), (223, 33), (229, 36), (236, 41), (248, 51), (258, 55), (266, 55),
                 (274, 52), (280, 53), (290, 58), (302, 62), (320, 66)]
        mt = profile(crest, 116, W, 0.8, 13, amp=1.0, sc=2.0)
        SX, LF = 215.0, 55.0
        sv = vnoise(17)
        for x in range(116, W):
            if mt[x] >= 999:
                continue
            for y in range(int(mt[x]), H):
                d = y - mt[x]
                xr = SX + (x - SX) / (1.0 + d / LF)              # fall lines fanning from the summit
                xw = xr + (sv(y / 9.0 + 300) - 0.5) * 3.0       # ribs wander a little, never ruled
                rv = sv(xw / 5.5) * 0.75 + sv(xw / 2.3 + 77) * 0.25   # broad ribs (high), gullies (low)
                lit = sv(xw / 5.5 + 0.35) < sv(xw / 5.5)          # rib faces turned to the sun
                sline = 61 + (sv(xr / 9.0 + 40) - 0.5) * 14      # July snowline ~3,900 m
                gully_tongue = (0.38 - rv) * 80 if rv < 0.38 else 0
                rib_rock = rv > 0.6 and y > 40 + (0.8 - rv) * 30 # rock ribs through the upper snow
                named = False
                for (rx_, rw_, ry_) in ((204.0, 1.3, 43), (227.0, 1.6, 41), (238.0, 1.2, 47)):
                    if y > ry_ + sv(y / 3.0 + rx_) * 2 and abs(xr - rx_) < rw_ * (1 + (y - ry_) / 20.0):
                        named = True                             # named rock ribs reaching up toward the top
                if ((y < sline and not rib_rock) or (y < sline + gully_tongue)) and not named:
                    c = sn[0] if (x > SX - (y - 34) * 0.2 and (lit or rv < 0.5)) else sn[1]
                    if y > sline + gully_tongue - 2 and y > sline:
                        c = sn[1]
                else:
                    flank_lit = x > SX - 6 + (y - 34) * 0.35 + (sv(y / 6.0 + 500) - 0.5) * 6
                    c = rk[1] if flank_lit else rk[2]            # broad planes: right flank in sun
                    if rv > 0.62:
                        c = rk[0] if lit else (rk[1] if flank_lit else rk[2])   # a few strong ribs
                    if rv < 0.28 and not lit:
                        c = rk[3] if not flank_lit else rk[2]   # gully floors
                    band = (y + (sv(xr / 3.0 + 600) - 0.5) * 9) % 13
                    if rv > 0.45 and band < 1.6 and y > sline + 2:
                        c = rk[3] if not flank_lit else rk[2]   # cliff bands of the lava flows
                    if y > 84 + sv(xr / 4.0 + 19) * 10:          # the lower flanks in cloud shadow
                        c = rk[1] if (flank_lit and lit) else rk[2]
                land[y, x] = c
        # clean the cone: drop rock crumbs in the snow and snow crumbs on the rock, and 1-px lit snow slivers
        from pixlib.forest import drop_small as _drop
        cone = np.zeros((H, W), dtype=bool)
        cone[:, 116:] = True
        rockm = np.isin(land, rk) & cone
        snowm = np.isin(land, sn) & cone
        land[rockm & ~_drop(rockm, 10)] = sn[1]
        land[snowm & ~_drop(snowm, 10)] = rk[1]
        for _ in range(2):
            for y in range(H):
                for x in range(117, W - 1):
                    if land[y, x] == sn[0] and land[y, x - 1] == sn[1] and land[y, x + 1] == sn[1]:
                        land[y, x] = sn[1]
        # the Gergeti glacier tongue spilling from the left flank, grey-white, a calm tapered tongue
        for y in range(54, 88):
            t = (y - 54) / 34.0
            cx = 199 - t * 16 - math.sin(t * 3.4) * 5
            hw = 6.0 - t * 3.2 + math.sin(t * 8.0) * 0.9
            for x in range(int(cx - hw), int(cx + hw) + 1):
                if land[y, x] >= 0 and y >= mt[x] + 2:
                    land[y, x] = sn[1] if x < cx + hw * 0.45 else sn[0]
                    if (y > 80 and x > cx - 1) or x < cx - hw + 1:
                        land[y, x] = sn[2]
        self.skyline = np.minimum(lp, mt)

        # 3. green ridges fading into blue haze: far haze, green-grey, green; the Terek gorge opening right
        def ridge(pts, x0, x1, seed, cols, lx, sc=4.0, rough=1.5):
            top = profile(pts, x0, x1, rough, seed, amp=1.5, sc=sc)
            ns = vnoise2(seed + 1)
            for x in range(W):
                if top[x] >= 999:
                    continue
                for y in range(int(top[x]), H):
                    d = y - top[x]
                    sp = ns((x + d * 0.9) / 9.0 + 3, d / 13.0) + (ns(x // 2 / 6.0, y / 12.0 + 20) - 0.5) * 0.3
                    land[y, x] = cols[0] if sp > 0.46 or d < 1 else cols[1]
            return top

        r1 = ridge([(0, 96), (30, 92), (60, 96), (96, 90), (124, 95), (142, 87), (160, 92), (180, 85), (198, 91),
                    (218, 83), (236, 89), (256, 81), (274, 87), (294, 80), (320, 85)], 0, W, 41, (hz[1], hz[2]), 170)
        r2 = ridge([(0, 104), (24, 100), (54, 106), (84, 102), (120, 110), (160, 112), (196, 108),
                    (226, 112), (256, 116), (290, 104), (320, 98)], 0, W, 43, (md[0], md[1]), 120)
        r2b = ridge([(150, 124), (176, 116), (196, 119), (224, 113), (248, 120), (276, 116), (300, 111),
                     (320, 113)], 146, W, 44, (md[1], gr[2]), 230)
        r3 = ridge([(0, 116), (20, 112), (44, 118), (70, 124), (100, 128), (140, 126), (170, 122),
                    (196, 126), (220, 132), (250, 140)], 0, 252, 45, (gr[2], gr[3]), 60)
        r3b = ridge([(268, 132), (290, 118), (306, 112), (320, 110)], 262, W, 47, (gr[2], gr[3]), 300)
        self.skyline = np.minimum(self.skyline, np.minimum(r1, r2))
        # a few domed fir stands on the left ridge's folds, so it is not a bare slab
        rpc = rng(77)
        for (gx0, gy0, nsp) in ((6, 127, 3), (27, 121, 3), (44, 128, 4), (70, 131, 2)):
            for j in range(nsp):
                cx_ = gx0 + j * 6
                by_ = gy0 + int(rpc.random() * 3) + (j % 2)
                cen = 1.0 - abs(j - (nsp - 1) / 2.0) / max(1.0, nsp / 2.0)   # domed: the middle trees tallest
                h_ = 4 + int(cen * 4 + rpc.random() * 2)
                for i in range(h_ + 1):
                    hw_ = 0 if i < 2 else 1 if i < 4 else 2
                    xs_ = range(cx_ - hw_, cx_ + 2 + hw_)
                    for xx in xs_:
                        put(land, xx, by_ - h_ + i, pn[0] if xx <= cx_ else pn[1])

        # 4. the church ridge: a grassy pyramid, the church alone on its crest, pine plantation below
        cr = profile([(0, 146), (30, 140), (60, 132), (84, 124), (98, 119), (106, 117), (116, 117), (126, 120),
                      (146, 128), (170, 136), (196, 144), (220, 152)], 0, 222, 0.8, 49, amp=1.2, sc=3.0)
        ns = vnoise2(50)
        for x in range(W):
            if cr[x] >= 999:
                continue
            for y in range(int(cr[x]), H):
                d = y - cr[x]
                xd = 111 - (y - 117) * 1.0 + (ns(y / 6.0, 40.0) - 0.5) * 8       # the ridge's spine
                fold = ns((x - d * 0.7) / 8.0 + 60, d / 12.0)
                lit = (x > xd and fold > 0.3) or (x <= xd and fold > 0.72)
                c = gr[1] if lit else gr[2]
                if d < 2:
                    c = gr[0] if lit else gr[1]
                # mown hay plots on the lower left face: pale slanted parcels with a darker uncut edge
                u, v = x + (y - 140) * 1.4, y - 0.35 * x
                if (d > 10 or (x < 36 and d > 6)) and x < 92 + (150 - y) * 0.9 and int(u // 22) % 3 != 1:
                    c = P.ramp('hay')[0] if (u % 22) > 2 else gr[2]       # mown, sun-dried hay plots
                land[y, x] = c
        rs = rng(55)                                            # hay stooks on the mown plots, ~3-4 m tall
        for _ in range(60):
            x = int(4 + rs.random() * 92)
            y = int(cr[x] + 8 + rs.random() * 30)
            hp = P.ramp('hay')[0]
            if 0 <= y < H and land[y, x] == hp and land[y - 3, x] == hp and land[y, x + 2] == hp:
                for (dx, dy, cc) in ((0, -3, 2), (1, -3, 2), (-1, -2, 1), (0, -2, 1), (1, -2, 2), (2, -2, 2),
                                     (-1, -1, 1), (0, -1, 1), (1, -1, 2), (2, -1, 2)):
                    put(land, x + dx, y + dy, P.ramp('hay')[cc])
        # the pine plantation: a dark band a few px below the crest, its top edge a row of crowns
        rp = rng(51)
        for x in range(36, 196):
            band_top = cr[x] + 5 + (2 if abs(x - 111) < 18 else 0) + int(sv(x / 5.0 + 70) * 3)
            band_bot = cr[x] + 15 + int(sv(x / 7.0 + 90) * 6)
            taper = min(1.0, (x - 36) / 16.0, (196 - x) / 16.0)          # the plantation thins out at its ends
            band_bot = band_top + max(0, int((band_bot - band_top) * taper + sv(x / 3.0 + 40) * 3 - 1))
            for y in range(int(band_top), int(band_bot)):
                if 0 <= y < H:
                    land[y, x] = pn[0] if (x > 111 and n2(x / 3.0, y / 4.0) > 0.45) else pn[1]
        x = 38
        while x < 194:                                         # pointed crowns on the top edge, varied heights
            h = 2 + int(rp.random() * 3)
            bt = int(cr[x] + 5 + (2 if abs(x - 111) < 18 else 0) + int(sv(x / 5.0 + 70) * 3))
            for k in range(h):
                for xx in range(x - (1 if k < h - 1 else 0), x + 2 - (0 if k < h - 1 else 1)):
                    put(land, xx, bt - 1 - k, pn[1])
            x += 3 + int(rp.random() * 3)
        # birches along the plantation's lower edge (pale-green crowns)
        for bx in (48, 74, 150, 168, 182):
            by = int(cr[bx] + 15 + sv(bx / 7.0 + 90) * 6)
            for (dx, dy) in ((0, 0), (1, 0), (2, 0), (0, -1), (1, -1), (2, -1), (1, -2), (0, -2)):
                put(land, bx + dx, by + dy, gr[1])
        # the jeep road zigzagging up the ridge's lit face
        for (xa, ya, xb, yb) in ((200, 150, 150, 138), (150, 138, 176, 133), (176, 133, 132, 126),
                                 (132, 126, 118, 120)):
            n = max(abs(xb - xa), abs(yb - ya))
            for i in range(n + 1):
                xx = int(round(xa + (xb - xa) * i / float(n)))
                yy = int(round(ya + (yb - ya) * i / float(n)))
                put(land, xx, yy, P.ramp('hay')[1] if not night else gr[1])
                put(land, xx, yy + 1, P.ramp('hay')[2] if not night else gr[2])

        # the church ridge's lower face: hay parcels in different greens in perspective lane space, hedgerow
        # and stone-wall lines at their bounds, a path, birch groves, sheep and a horse grazing
        hyr, war = P.ramp('hay'), P.ramp('wall')
        ub = [-2.6, -1.35, -0.7, -0.1, 0.45, 1.05, 1.8, 3.0]            # irregular parcel bounds
        kinds = [1, 0, 2, 1, 3, 0, 2, 1]
        mfn = vnoise2(57)
        import bisect
        UB, s_ = [], 300.0
        for wdt in [13, 19, 11, 23, 15, 18, 12, 21, 14, 25, 16, 11, 20, 17, 13, 22, 15, 19, 12, 24] * 3:
            UB.append(s_)
            s_ += wdt
        VB, s_ = [], 0.0
        for hgt in [7, 11, 8, 13, 6, 10, 9, 12, 7, 14, 8, 11] * 4:
            VB.append(s_)
            s_ += hgt
        for x in range(74, 152):
            for y in range(int(cr[x]) + 14, 178):
                c0 = land[y, x]
                if c0 not in (gr[0], gr[1], gr[2]):
                    continue
                if y < cr[x] + 17 + sv(x / 6.0 + 33) * 5:
                    continue
                # a patchwork: diagonal parcel bounds down the slope, contour-wise splits across it, both at
                # irregular spacing so the hedges never form a lattice
                wv = (mfn(x / 9.0, y / 9.0) - 0.5) * 3.0
                a = x + (y - 140) * 1.1 + wv + 400
                cu = bisect.bisect(UB, a)
                da = a - UB[cu - 1]
                b = y - 0.42 * (x - 74) + wv * 0.6 + (cu % 3) * 2.5 + 100
                cv = bisect.bisect(VB, b)
                db = b - VB[cv - 1]
                k = (cu * 5 + cv * 3 + (cu * cv) % 4) % 5
                lit = c0 in (gr[0], gr[1])
                if k == 0:
                    c = gr[0] if lit else gr[1]
                elif k in (1, 4):
                    c = gr[1] if lit else gr[2]
                elif k == 2:
                    c = hyr[0] if lit else hyr[1]
                else:
                    c = gr[2] if lit else gr[3]
                if da < 2 and cu % 2 == 0:
                    c = gr[3]                                            # hedgerows down the slope
                elif db < 1.6 and cv % 2 == 1 and k != 2:
                    c = gr[3] if lit else gr[2]                          # field edges along the contour
                land[y, x] = c
        for k in range(40):                                             # a path climbing to the jeep road
            t = k / 39.0
            px = int(round(102 + t * 24 + math.sin(t * 5.0) * 4))
            py = int(round(172 - t * 30))
            if land[py, px] >= 0:
                put(land, px, py, hyr[1] if not night else gr[1])
                put(land, px + 1, py, hyr[2] if not night else gr[2])
        self.hill_groves = [(82, 161, 3.0), (87, 158, 3.4), (93, 160, 2.8), (131, 151, 3.2), (136, 149, 3.6),
                            (141, 153, 2.8), (121, 168, 3.0)]
        self.hill_sheep = [(106, 158), (111, 160), (114, 156), (118, 161), (128, 165)]
        # the Gergeti Trinity Church: slim cross-dome church (long nave, sharp transept gable, slender tall drum,
        # pointed conical roof) and the separate bell tower to its left, a small sharp silhouette on the crest
        c0, c1 = ch
        cb = 118
        for y in range(cb - 3, cb):                           # the nave, lit west end, shaded east end
            for x in range(105, 119):
                put(land, x, y, c0 if x < 115 else c1)
        for (y, xa, xb) in ((cb - 4, 105, 120), (cb - 5, 106, 119)):   # the nave roof, gabled ends
            for x in range(xa, xb):
                put(land, x, y, c1)
        for (y, xa, xb) in ((cb - 6, 108, 116), (cb - 7, 109, 115), (cb - 8, 110, 114)):   # sharp transept gable
            for x in range(xa, xb):
                put(land, x, y, c0 if x < xb - 2 else c1)
        for y in range(cb - 12, cb - 8):                      # the slender drum
            for x in range(110, 114):
                put(land, x, y, c0 if x < 112 else c1)
        for (y, xa, xb) in ((cb - 13, 109, 115), (cb - 14, 110, 114), (cb - 15, 110, 114), (cb - 16, 111, 113),
                            (cb - 17, 111, 113)):
            for x in range(xa, xb):                           # the pointed conical roof
                put(land, x, y, c1)
        for y in range(cb - 7, cb):                           # the bell tower, separate, to the left
            for x in range(97, 101):
                put(land, x, y, c0 if x < 99 else c1)
        for (y, xa, xb) in ((cb - 8, 96, 102), (cb - 9, 97, 101), (cb - 10, 98, 100)):
            for x in range(xa, xb):
                put(land, x, y, c1)
        for (x, y) in ((98, cb - 6), (98, cb - 5), (99, cb - 6), (99, cb - 5)):   # the belfry opening
            put(land, x, y, c1 if not night else P('win'))
        # floodlight pool on the crest at night
        if night:
            for x in range(98, 120):                          # floodlight spilling on the crest grass
                for y in range(cb, cb + 2):
                    if land[y, x] in (gr[0], gr[1], gr[2]) and (y == cb or 101 <= x <= 117):
                        put(land, x, y, c1)

        # 5. the valley floor and Gergeti: hay plots in irregular slope-following shapes, tin-roofed houses in
        #    clusters with trees in the gaps, the grey braided Terek at the right
        vf = profile([(150, 146), (180, 140), (210, 138), (240, 140), (270, 142), (300, 146), (320, 148)],
                     140, W, 1.0, 61, amp=1.2)
        for x in range(W):
            if vf[x] >= 999:
                continue
            for y in range(int(vf[x]), H):
                plot = int((x - (y - 140) * 1.6) // 23)
                yc = y + math.sin(x / 13.0 + plot) * 2.0
                band = int(yc // 6)
                q = n3(plot * 2.9 + band * 0.7, band * 1.7)
                c = gr[0] if q > 0.6 else gr[1] if q > 0.32 else P.ramp('hay')[0] if q > 0.2 else gr[1]
                if (x - (y - 140) * 1.6) % 23 < 1.2 and y > vf[x] + 1:
                    c = gr[2]                                  # hedgerow / stone wall between plots
                land[y, x] = c
        # the Terek: a grey braided bed with two channels catching the sky
        hy = P.ramp('hay')
        for x in range(232, W):
            cy = 150 + (x - 232) * 0.34 + math.sin(x / 11.0) * 2
            hw = 2.5 + (x - 232) / 25.0
            for y in range(int(cy - hw), int(cy + hw) + 1):
                q = n2(x // 2 / 1.5 + 500, y / 1.5)
                c = P.ramp('wall')[1] if q > 0.45 else P.ramp('wall')[0]
                if abs(y - cy - math.sin(x / 5.0) * hw * 0.5) < 0.8 or abs(y - cy + math.sin(x / 7.0 + 1) * hw * 0.6) < 0.6:
                    c = hz[0] if not night else P.ramp('sky')[4]
                put(land, x, y, c)
        # Gergeti grown along curving lanes: lanes first, then clusters of 2-4 houses of varied size and
        # orientation, gardens, hay ricks and fruit trees in the gaps between clusters
        rh = rng(21)
        lanes = [(162, 238, lambda x: 151.0 - 3.0 * math.sin((x - 162) / 76.0 * math.pi)),
                 (188, 266, lambda x: 143.5 + 1.8 * math.sin((x - 188) / 13.0)),
                 (170, 230, lambda x: 163.0 - (x - 170) * 0.07 + math.sin(x / 8.0)),
                 (214, 262, lambda x: 137.5 + (x - 214) * 0.06 + 1.2 * math.sin((x - 214) / 9.0)),
                 (236, 280, lambda x: 155.0 - (x - 236) * 0.12)]
        trim = [(4, 4), (0, 0), (4, 12), (0, 0), (0, 0)]
        for (xa, xb, f), (ta, tb) in zip(lanes, trim):                # 2-row dirt lanes, ends fading out
            xa, xb = xa + ta, xb - tb
            for x in range(xa, xb):
                yy = int(round(f(x) + math.sin(x / 5.0 + xa) * 0.6))
                if (x - xa < 4 or xb - x < 4) and (x % 2):
                    continue
                put(land, x, yy, hy[1] if not night else gr[2])
                put(land, x, yy + 1, gr[2] if not night else gr[3])
        for k in range(12):                                           # a lane dropping between the two
            x, y = 206 - k * 0.9, 150 + k
            put(land, int(x), int(y), hy[1] if not night else gr[2])
            put(land, int(x) + 1, int(y), hy[2] if not night else gr[3])
        self.houses = houses = []
        trees, ricks, gardens, boxes = [], [], [], []
        for li, (xa, xb, f) in enumerate(lanes):
            x = xa + 3 + int(rh.random() * 4)
            while x < xb - 6:
                n = 2 + int(rh.random() * 3)                          # one cluster
                for _ in range(n):
                    kind = 'gable' if rh.random() < 0.4 else 'side'
                    w = (5 + int(rh.random() * 3)) if kind == 'gable' else (5 + int(rh.random() * 5))
                    h = 4 + int(rh.random() * 2)
                    above = rh.random() < 0.6                         # house above or below the lane
                    yb = int(round(f(x))) - (0 if above else -h - 5) - int(rh.random() * 2)
                    ci = (0, 3, 0, 3, 1, 0, 3, 2, 3, 0)[int(rh.random() * 10)]
                    x0 = x + (4 if kind == 'side' else 0)
                    if x0 + w < xb + 4:
                        houses.append((x0, yb, w, h, ci, kind))
                    x = x0 + w + 2 + int(rh.random() * 2)
                gap = 7 + int(rh.random() * 7)                        # gardens, ricks, fruit trees in the gap
                gx = x
                gy = int(round(f(gx + gap / 2.0)))
                r = rh.random()
                if r < 0.45:
                    gardens.append((gx, gy - 6, gap - 2, 4))
                    trees.append((gx + gap - 2, gy - 1))
                elif r < 0.75:
                    ricks.append((gx + 2, gy - 1))
                    trees.append((gx + gap // 2 + 2, gy + 6))
                else:
                    trees.append((gx + 2, gy - 1))
                    trees.append((gx + gap - 2, gy + 5))
                x += gap
        rh2 = rng(23)                                                 # a back row behind each lane (ref-5 density)
        for (xa, xb, f) in lanes[:4]:
            x = xa + 2 + int(rh2.random() * 5)
            while x < xb - 8:
                kind = 'gable' if rh2.random() < 0.45 else 'side'
                w = 5 + int(rh2.random() * 3)
                h = 4
                x0 = x + (5 if kind == 'side' else 0)
                yb = int(round(f(x0))) - 9 - int(rh2.random() * 2)
                ci = (0, 3, 0, 3, 0, 1, 3, 2)[int(rh2.random() * 8)]
                if rh2.random() < 0.75:
                    houses.append((x0, yb, w, h, ci, kind))
                x = x0 + w + 2 + int(rh2.random() * 4)
        for (gx, gy, gw, gh) in gardens:                              # vegetable rows, 2-px beds
            for y in range(gy, gy + gh):
                for x in range(gx, gx + gw):
                    put(land, x, y, gr[0] if (y - gy) // 2 % 2 == 0 else gr[2])
        houses.sort(key=lambda t: t[1])
        for i, (x, yb, w, h, ci, kind) in enumerate(houses):
            tin_house2(land, P, x, yb, w, h, ci, kind, night=night, lit_win=(i % 3 != 1))
        for (rx, ry) in ricks:                                        # hay ricks: domed stacks, lit right
            for (dy, xa_, xb_) in ((0, -2, 3), (-1, -2, 3), (-2, -2, 3), (-3, -1, 2), (-4, 0, 1)):
                for x in range(rx + xa_, rx + xb_ + 1):
                    put(land, x, ry + dy, hy[0] if x > rx else hy[1])

        def crown(img, cx, cb, rr, seed, ramp=None, pale=False, stub=True):
            g = ramp or gr
            bn = vnoise(seed)
            cy = cb - rr
            for y in range(int(cy - rr) - 2, int(cb) + 1):
                for x in range(int(cx - rr * 1.2) - 1, int(cx + rr * 1.2) + 2):
                    u, v = (x + 0.5 - cx) / (rr * 1.15), (y + 0.5 - cy) / rr
                    e = 1.0 + (bn(math.atan2(v, u) * 2.5 + 4) - 0.5) * 0.45
                    if u * u + v * v <= e:
                        s = -u * 0.7 + v * 0.8 + (n3(x / (1.0 + rr * 0.22) + cx, y / (1.0 + rr * 0.22)) - 0.5) * 1.1
                        put(img, x, y, g[0] if s < -0.35 else g[1] if s < 0.25 else g[2] if s < 0.75 else g[3])
            tw = 2
            for y in range(int(cb) - 1, int(cb) + 2 if stub else int(cb) - 1):
                for k in range(tw):
                    put(img, cx + k, y, rk[3] if k == 0 else P('bark', 1))

        rw = rng(9)
        for (gx, gy) in ([(t[0], t[1]) for t in trees] + [(282, 150), (158, 165), (270, 146)]):
            crown(land, gx + int(rw.random() * 2), gy, 2.2 + rw.random() * 1.2, 300 + gx)
        despeckle(land, mask=land >= 0)
        for (bx, by, rr) in self.hill_groves:                           # birch groves on the hill's face
            for yy in range(int(by - 2 * rr - 2), by + 2):              # the grove's shadow on the grass
                for xx in range(int(bx - rr - 1), int(bx + rr + 3)):
                    uu, vv = (xx - bx - 1.0) / (rr + 1.2), (yy - (by - rr)) / (rr + 1.0)
                    if uu * uu + vv * vv <= 1.0 and land[yy, xx] in (gr[0], gr[1], gr[2], P.ramp('hay')[0],
                                                                      P.ramp('hay')[1]):
                        land[yy, xx] = gr[3]
            for dy in range(3):
                put(land, bx, by - dy, P('bark', 0))
                put(land, bx + 1, by - dy, P.ramp('wall')[1])
            crown(land, bx, by - 2, rr, 900 + bx, ramp=[gr[0], gr[0], gr[1], gr[2]], stub=False)
        gm = np.zeros((H, W), dtype=bool)                               # clean the groves' crown noise
        for (bx, by, rr) in self.hill_groves:
            gm[int(by - 2 * rr - 4):by - 2, int(bx - rr * 1.3 - 2):int(bx + rr * 1.3 + 3)] = True
        despeckle(land, mask=gm & (land >= 0))
        # a Delica van climbing the jeep road to the church
        wa_ = P.ramp('wall')
        for r, row in enumerate([".WWWWW.", "WWGGGGW", "WWGGGGW", "WWWWWWL", "SDDSDDS"]):
            for c, ch_ in enumerate(row):
                col = dict(W=wa_[0], G=P('bark', 1), L=hy[0] if not night else P('win'),
                           D=P('bark', 1), S=wa_[1]).get(ch_)
                if col is not None:
                    put(land, 151 + c, 132 + r, col)
        # a few poplars along the Terek's bank below the village (notes.md), 4-px spindles in two tones
        for (px_, ph_) in ((273, 9), (278, 11), (283, 9)):
            pb_ = int(150 + (px_ - 232) * 0.34 + math.sin(px_ / 11.0) * 2 - (2.5 + (px_ - 232) / 25.0)) - 1
            for i in range(ph_):
                wide = 1 < i < ph_ - 1
                for xx in (range(px_ - 1, px_ + 3) if wide else range(px_, px_ + 2)):
                    put(land, xx, pb_ - ph_ + 1 + i, gr[2] if xx <= px_ else gr[3])
        for i, (sx, sy) in enumerate(self.hill_sheep):                  # a grazing flock, 4x2 fleeces
            f = -1 if i % 3 == 0 else 1
            for (dx, dy, cc) in ((0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0), (0, 1, 1), (1, 1, 0), (2, 1, 0),
                                 (3, 1, 1)):
                put(land, sx + dx, sy + dy, P.ramp('wall')[cc])
            hx_ = sx + (4 if f > 0 else -1)
            put(land, hx_, sy + 1, P('bark', 1))                         # dark head down in the grass
            put(land, hx_, sy + 2, P('bark', 1))
            for dx in range(4):
                put(land, sx + dx, sy + 2, gr[3])                        # a shadow under the fleece

        # 6. the near hay meadow: flowers in drifts, haystacks, cattle and a horse grazing, a crooked birch
        fg = self.fg = layer()
        fl = P.ramp('flower')
        ng = profile([(0, 158), (40, 162), (90, 168), (140, 174), (190, 178), (240, 180), (290, 178),
                      (320, 176)], 0, W, 1.0, 71, amp=1.4)
        for x in range(W):
            for y in range(int(ng[x]), H):
                d = y - ng[x]
                q = n2(x / 9.0 + 200, y / 6.0)
                c = gr[0] if q > 0.55 else gr[1]
                if d < 2:
                    c = gr[0]
                if y > H - 24 + (n2(x / 9.0 + 70, 3.0) - 0.5) * 8:     # the foot of the frame stays calm
                    c = gr[3] if (y - (H - 24)) + (n2(x / 12.0 + 90, y / 9.0) - 0.5) * 14 > 13 else gr[2]
                fg[y, x] = c
        # flower drifts: 2x2 heads clustered in a few broad patches, density fading at patch edges
        rf = rng(73)
        for (px, py, rx_, ry_, col, n) in ((30, 177, 18, 4, 0, 80), (176, 177, 9, 2, 1, 50),
                                           (214, 181, 18, 3, 0, 70), (82, 174, 10, 3, 1, 34)):
            for _ in range(n):
                a, b = rf.random() * 2 - 1, rf.random() * 2 - 1
                if a * a + b * b > 1:
                    continue
                x, y = int(px + a * rx_), int(py + b * ry_)
                if fg[y, x] in (gr[0], gr[1]) and y < H - 26:
                    for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1)):
                        if fg[y + dy, x + dx] in (gr[0], gr[1]):
                            fg[y + dy, x + dx] = fl[col]
        # conical haystacks around a pole, lit on the right
        for (sx, sb, sh, sw) in ((24, 176, 22, 9), (40, 172, 14, 6), (236, 181, 16, 7)):
            for y in range(sb - sh, sb):
                t = (y - (sb - sh)) / float(sh)
                hw = max(1.0, sw * (t ** 0.75))
                for x in range(int(sx - hw), int(sx + hw) + 1):
                    c = hy[0] if x > sx - hw * 0.1 else hy[1]
                    if y > sb - 3:
                        c = hy[2] if x < sx + hw * 0.4 else hy[1]
                    put(fg, x, y, c)
            for y in range(sb - sh - 3, sb - sh):
                put(fg, sx, y, P('bark', 1))
                put(fg, sx + 1, y, P('bark', 1))
            for x in range(int(sx - sw - 1), int(sx + sw + 3)):    # shadow on the grass
                put(fg, x, sb, gr[2])
                put(fg, x + 1, sb + 1, gr[2])

        # a rustic wooden hay-meadow fence slanting across the middle of the meadow, behind the cattle
        wd = P.ramp('hay')
        fx0, fx1 = 128, 232
        for x in range(fx0, fx1):
            yb = int(ng[x] + 2 + (x - fx0) * 0.03)
            k = x - fx0
            if k % 9 in (0, 1):                                   # posts, 2 px wide, 7 tall
                for dy in range(7):
                    put(fg, x, yb - dy, wd[2] if k % 9 == 1 else wd[1])
            for dy in (4, 5):                                     # one rail, 2 rows, sagging slightly
                sag = 1 if 3 <= k % 9 <= 6 else 0
                put(fg, x, yb - dy + sag, wd[1] if dy == 5 else wd[2])

        def beast(img, x, yb, L, bh, lh, body, patch=None, right=True, head_down=False, horse=False):
            """A grazing cow or horse at near-meadow scale: rounded body, 4 legs 2 px wide, neck and head,
            tail; a lighter back row catching the sun."""
            s = 1 if right else -1
            top = yb - lh - bh
            for dx in range(L):
                for dy in range(bh):
                    if (dx in (0, L - 1)) and dy in (0, bh - 1):
                        continue                              # rounded corners
                    c = body
                    if patch is not None and L // 4 <= dx <= L // 2 + 1 and 1 <= dy <= bh - 2:
                        c = patch
                    if dy == bh - 1:
                        c = rk[3]                             # belly shade
                    put(img, x + dx * s, top + dy, c)
            for lx in (1, 2, L - 4, L - 3):
                for dy in range(lh):
                    put(img, x + lx * s, yb - lh + dy, rk[3] if lx in (2, L - 3) else body)
            if horse and not head_down:
                nk = [(L, -2), (L, -3), (L + 1, -3), (L + 1, -4), (L + 2, -4), (L + 2, -5)]
            elif horse:
                nk = [(L, -2), (L, -1), (L + 1, 0), (L + 1, 1), (L + 2, 2)]
            else:
                nk = [(L, 0), (L, 1)]
            hx0, hy0 = (L + 1, 3) if head_down else ((L + 2, -6) if horse else (L, -1))
            if horse and head_down:
                hx0, hy0 = L + 2, 4
            for (dx, dy) in nk:
                for k in range(2):
                    put(img, x + dx * s, top + dy + k + (2 if (head_down and not horse) else 0), body)
            hw, hh = (4, 3) if horse else (4, 4)
            for dx in range(hw):
                for dy in range(hh):
                    put(img, x + (hx0 + dx) * s, top + hy0 + dy, body if dx < hw - 1 or dy < hh - 1 else rk[3])
            if not horse:                                     # pale horns
                put(img, x + hx0 * s, top + hy0 - 1, P('bark', 0))
                put(img, x + (hx0 + 3) * s, top + hy0 - 1, P('bark', 0))
            else:                                             # dark mane
                for (dx, dy) in nk[1::2]:
                    put(img, x + dx * s, top + dy - 1, rk[3])
            for dy in range(1, bh + (3 if horse else 1)):     # tail
                put(img, x - s, top + dy, rk[3])

        # Caucasian cattle and a horse from pixel templates: deep barrel body with a sagging belly, short 2-px
        # legs, head low and forward with pale horns, a tail; B body, L lit back, P patch, S belly shade,
        # D far legs, K hooves, H head, N neck, M muzzle, h horns, T tail
        COW_STAND = ["..................h..h",
                     ".LLLLLLLLLLLL.....HHHH",
                     "TBBBBBPPPPBBBBNNNNHHHH",
                     "TBBBBPPPPPPBBBBBNNHHHH",
                     "TBBBBPPPPPBBBBBBN.HHHH",
                     "TBBBBBPPPBBBBBBB...MMM",
                     "T.BBBBBBBBBBBBBB......",
                     "K.SSSSSSSSSSSSS.......",
                     "..BB.DDSSSS.DDBB......",
                     "..BB.DD.....DDBB......",
                     "..KK.KK.....KKKK......"]
        COW_GRAZE = ["......................",
                     ".LLLLLLLLLLLLL........",
                     "TBBBBBPPPPBBBBB.......",
                     "TBBBBPPPPPPBBBBB......",
                     "TBBBBPPPPPBBBBBNN.....",
                     "TBBBBBPPPBBBBBBNNh....",
                     "T.BBBBBBBBBBBBBNNHHh..",
                     "K.SSSSSSSSSSSSS.HHHH..",
                     "..BB.DDSSSS.DDBBHHHH..",
                     "..BB.DD.....DDBB.HHM..",
                     "..KK.KK.....KKKK..MM.."]
        HORSE_GRAZE = ["..LLLL....LLL.........",
                       ".LBBBBLLLLBBBM........",
                       "TBBBBBBBBBBBBBM.......",
                       "TBBBBBBBBBBBBBNM......",
                       "TBBBBBBBBBBBBBNNM.....",
                       "TBBBBBBBBBBBBB.NNM....",
                       "T.SSSSSSSSSSS...NNM...",
                       "T.BB.DD...DD.BB..NHH..",
                       "..BB.DD...DD.BB..HHH..",
                       "..BB.DD...DD.BB...HHH.",
                       "..KK.KK...KK.KK...HHM."]

        def sprite(img, rows, x0, yb, cm, flip=False):
            n = len(rows[0])
            for r, row in enumerate(rows):
                for c, ch_ in enumerate(row):
                    col = cm.get(ch_)
                    if col is not None:
                        put(img, x0 + ((n - 1 - c) if flip else c), yb - len(rows) + r, col)

        def cmap(body, lit, belly, patch=None, head=None, muzzle=None, dark=None):
            dk = rk[3] if dark is None else dark
            return dict(B=body, L=lit, P=patch if patch is not None else body, S=belly, D=dk, K=dk,
                        H=head if head is not None else body, N=body, M=muzzle if muzzle is not None else dk,
                        h=P('bark', 0), T=dk)
        wh = P('bark', 0)
        sprite(fg, COW_GRAZE, 90, 181, cmap(rk[1], rk[0], rk[2], patch=wh, muzzle=P.ramp('wall')[0]))
        sprite(fg, COW_STAND, 150, 182, cmap(wh, wh, P.ramp('wall')[1], patch=rk[1], head=rk[1]), flip=True)
        sprite(fg, COW_GRAZE, 192, 182, cmap(rk[2], rk[1], rk[3], muzzle=P.ramp('wall')[1]))
        CALF = [".LLLLLLL......",
                "TBBBBBBBB.....",
                "TBBPPBBBBNN...",
                "TBPPPBBBBNNHH.",
                ".BBBBBBBB.HHHH",
                "..SSSSSS...HHM",
                "..BB.DD.DDBB..",
                "..KK.KK.KKKK.."]
        sprite(fg, CALF, 129, 183, cmap(rk[0], P('bark', 0), rk[1], patch=wh, muzzle=P.ramp('wall')[0]))
        hm = cmap(rk[1], rk[0], rk[2], dark=rk[3], muzzle=rk[3])
        hm['K'] = P('bark', 1)
        hm['M'] = P('bark', 1)                                     # dark mane along the neck
        hm['T'] = P('bark', 1)
        sprite(fg, HORSE_GRAZE, 42, 178, hm, flip=True)
        SMALL_COW = ["TBBBBBB...",
                     "TBPPBBBNHH",
                     ".SSSSSS.HM",
                     ".B.D..DB.."]
        sprite(fg, SMALL_COW, 248, 172, cmap(rk[1], rk[0], rk[2], patch=wh))   # cattle on the Terek meadow
        sprite(fg, SMALL_COW, 262, 175, cmap(wh, wh, P.ramp('wall')[1], patch=rk[1], head=rk[1]), flip=True)
        # the crooked Caucasian birch framing the right edge: white bark with dark marks, a leaning trunk
        tb = P.ramp('bark')
        for y in range(86, H):                                  # the trunk top hides inside the crown
            t = (H - y) / float(H - 70)
            cx = 306 - math.sin(t * 3.6) * 9 - t * 4
            hw = 3.2 - t * 1.6
            for x in range(int(cx - hw), int(cx + hw) + 1):
                c = tb[0] if x < cx + hw * 0.3 else P.ramp('wall')[1]
                if n2(y / 1.6 + 900, 3.0) > 0.72 and x < cx + hw * 0.2 and x > cx - hw + (y % 3):
                    c = tb[1]                                  # bark marks
                put(fg, x, y, c)
        for (ya, xb, yb_) in ((132, 282, 112), (110, 316, 92), (150, 288, 140)):
            n = 24
            tt = (H - ya) / float(H - 70)
            ax = int(306 - math.sin(tt * 3.6) * 9 - tt * 4)
            for i in range(n + 1):
                xx = int(round(ax + (xb - ax) * i / float(n)))
                yy = int(round(ya + (yb_ - ya) * i / float(n)))
                put(fg, xx, yy, tb[0])
                put(fg, xx, yy + 1, tb[0])
                put(fg, xx, yy + 2, P.ramp('wall')[1])
        birch_g = [gr[0], gr[1], gr[1], gr[2]]
        for (cx, cb, rr, sd) in ((304, 96, 9, 805), (288, 118, 11, 801), (314, 106, 11, 802),
                                 (318, 132, 9, 803), (282, 146, 7, 804), (302, 122, 8, 806)):
            crown(fg, cx, cb, rr, sd, ramp=birch_g, stub=False)
        despeckle(fg, mask=fg >= 0)

        self.cloud = layer()
        cloud(self.cloud, P, 152, 84, 34, 11, 71)                # the midday cloud belt on the lower flanks
        cloud(self.cloud, P, 268, 72, 24, 9, 73)
        cloud(self.cloud, P, 240, 22, 14, 5, 75)
        self.bird = layer()
        if not night:                                             # a griffon vulture soaring over the ridges
            bx, by = 166, 54
            col = P('bird')
            cov = rk[2]                                          # warm brown wing coverts
            for s in (-1, 1):                                    # broad wings, slight dihedral, fingered tips
                for k in range(1, 12):
                    lift = 1 if k >= 7 else 0
                    rows = (-1, 0, 1) if k <= 8 else (-1, 0)
                    for dy in rows:
                        c = cov if (dy == -1 and 2 <= k <= 7) else col
                        put(self.bird, bx + s * k + (1 if s > 0 else 0), by + dy - lift, c)
                for (k, dy) in ((12, 0), (12, -1), (13, -1), (13, -2)):   # splayed primaries at the tip
                    put(self.bird, bx + s * k + (1 if s > 0 else 0), by + dy - 1, col)
            for dy in (-1, 0, 1, 2):                             # body and short tail
                put(self.bird, bx, by + dy, col)
                put(self.bird, bx + 1, by + dy, col)
            put(self.bird, bx, by - 2, P.ramp('hay')[0])         # the pale head and ruff
            put(self.bird, bx + 1, by - 2, P.ramp('hay')[0])
            put(self.bird, bx, by - 1, col)
            put(self.bird, bx + 1, by - 1, col)
            for (sx, sy, up) in ((124, 57, 0), (134, 52, 1), (146, 59, 0)):   # alpine swifts over the valley
                for (dx, dy) in (((0, 0), (1, 1), (2, 1), (3, 0)) if up else ((0, 1), (1, 0), (2, 0), (3, 1))):
                    put(self.bird, sx + dx, sy + dy, col)
        self.stars = star_field(5, 120, 100)

    def frame(self, fi):
        P, night = self.P, self.night
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.minimum(self.skyline, H - 1).astype(int), sky=self.skyset)
        mark('stars', img)
        stamp(img, self.land)
        mark('hero', img)
        stamp(img, self.cloud)
        mark('clouds', img)
        stamp(img, self.bird)
        stamp(img, self.fg)
        mark('foreground', img)
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--export', default=None)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.export:
        print('export', export_scene(lambda tod: Scene(tod), {'noon': 'noon', 'night': 'night'}, a.export, NF,
                                     FRAME_MS, check=a.check))
    stats = {}
    for tod in ('noon', 'night'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = save_still(sc.P, f0, a.out, PEAK, HOURS[tod])
        stats[tod] = dict(check_frame(sc.P, f0), **check_png(app, sc.P))
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
