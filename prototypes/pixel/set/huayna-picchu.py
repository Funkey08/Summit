"""Huayna Picchu over the Machu Picchu citadel, from the Guardhouse terraces (pixel set, slot 3, evening cycle 1).

The postcard view (notes, ref-1/ref-2/ref-4): the steep green sugarloaf horn of Huayna Picchu a little right of
centre with its sheer grey granite east face and a few Inca terraces under the summit; the small dark cone of
Huchuy Picchu front-left at its foot; the grey granite maze of the citadel on the saddle below with the bright
green Main Plaza and a few re-thatched houses; green agricultural terraces stepping down the left; the Urubamba
gorge falling away on both sides with cloud wisps lying in it; hazy forested Vilcabamba ridges behind (a few far
snowy tips); in front the grassy terraces with their dry-stone walls, the thatched Guardhouse on the right and
two llamas grazing. Night: crescent moon and stars, the ruins moonlit, no lights (the site is closed at night).

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/huayna-picchu.py --out <dir>
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, vnoise2, Palette, paint_sky, paint_orb, star_field,
                    draw_stars, save_still, check_png, check_frame, mark, export_scene)
from pixlib.canvas import widen_hairlines

PEAK = 'huayna-picchu'
FRAME_MS, NF = 90, 72

PAL = {                             # cloud forest greens, Machu Picchu granite, kikuyu terraces, ichu thatch
    'noon': dict(
        sky=['#3f7cc6', '#4d8bd2', '#619bda', '#7aade2', '#97c0ea', '#b5d4ef'],
        sun='#fffbea', cloud=['#ffffff', '#e8edf3', '#c6d1de', '#a3b2c6'],
        snow=['#eef2f7', '#c3cede'],
        haze=['#a9bccf', '#93a9c0', '#7f97b1', '#6b84a0'],                  # far Vilcabamba ridges
        hill=['#5f8a77', '#4b7565', '#3b6155', '#2d4d46'],                  # nearer gorge walls, blue-green
        forest=['#5e8a3e', '#46722f', '#335a27', '#24431f'],                # Huayna Picchu's cloud forest canopy
        rock=['#c3c2b8', '#9d9c96', '#7a7b7c', '#585b62'],                  # pale grey granite, dark streaks
        grass=['#b4d04e', '#8fb83c', '#6c9a32', '#4f7a2a'],                 # mown terraces and the plaza
        wall=['#d8d3c6', '#b3ad9f', '#8d897f', '#66645f'],                  # citadel stone
        thatch=['#c9a35e', '#a07c43', '#755830'],                           # ichu grass roofs
        llama=['#f4eee2', '#cfc2ad', '#8a6a4c'],
        trunk=['#3a2c24'], bird='#2b3446', star='#ffffff', star2='#ffffff', win='#3a3634', hiker='#e0442e',
    ),
    'night': dict(
        sky=['#04070f', '#080e1e', '#0d162e', '#132040', '#1a2a50', '#24365f'],
        sun='#f1edd8', cloud=['#8b97b8', '#6c7ba3', '#525f88', '#3e4a70'],
        snow=['#9fadd0', '#7987b5'],
        haze=['#2c3a62', '#263359', '#202c4f', '#1b2646'],
        hill=['#1d2a3a', '#182333', '#131d2b', '#0f1723'],
        forest=['#243a34', '#1c302c', '#152523', '#0f1b1b'],
        rock=['#7e88a6', '#626c8c', '#4b5372', '#383f5a'],                  # moonlit granite face
        grass=['#3d5a4a', '#31493f', '#263b34', '#1c2c28'],
        wall=['#8a93ae', '#6c7592', '#525a76', '#3c425a'],                  # the ruins moonlit
        thatch=['#5a5466', '#46404f', '#33303b'],
        llama=['#b8bdd2', '#8a8fa6', '#3e3a48'],
        trunk=['#0f0c12'], bird='#9aa6c8', star='#fff8e6', star2='#9aa6c8', win='#0c0e16', hiker='#3e3a48',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def interp(pts, x):
    """Piecewise-linear y at x from [(x, y), ...] sorted by x."""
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


def fill_under(img, top, bottom, fn):
    for x in range(W):
        if top[x] >= 999:
            continue
        for y in range(max(0, int(top[x])), min(H, int(bottom[x]) if hasattr(bottom, '__len__') else bottom)):
            c = fn(x, y, y - int(top[x]))
            if c is not None:
                img[y, x] = c


def cloud_wisp(img, P, cx, cy, w, h, seed, mask=None):
    """A flat-ish valley cloud of irregular lobes: lit tops, shaded undersides, ragged base (no ruled line)."""
    r = rng(seed)
    cl = P.ramp('cloud')
    lobes = []
    x = cx - w / 2.0
    while x < cx + w / 2.0:
        rw = 3 + r.random() * (3 + h * 0.3)
        taper = 1 - 0.55 * abs(x - cx) / (w / 2.0 + 1)
        rh = min(h * 0.6, rw * (0.6 + r.random() * 0.35)) * taper
        lobes.append((x + rw * 0.5, cy - rh * 0.5 + (r.random() - 0.3) * (2.0 + h * 0.2), rw, max(1.8, rh)))
        x += rw * (0.8 + r.random() * 0.5)
    # a lower row of smaller lobes on some of them, so the underside is ragged, never one ruled base
    lobes += [(lx + rw * (r.random() - 0.5), ly + rh * (0.7 + r.random() * 0.4), rw * 0.55, rh * 0.5)
              for (lx, ly, rw, rh) in lobes if r.random() < 0.55]
    bn = vnoise(seed + 7)
    for (lx, ly, rw, rh) in lobes:
        for y in range(int(ly - rh) - 1, int(ly + rh) + 2):
            for xx in range(int(lx - rw) - 1, int(lx + rw) + 2):
                u, v = (xx + 0.5 - lx) / rw, (y + 0.5 - ly) / rh
                if u * u + v * v <= 1.0 and 0 <= xx < W and 0 <= y < H:
                    if mask is not None and not mask(xx, y):
                        continue
                    if y > cy + 1 + bn(xx / 3.0) * 6:
                        continue
                    c = cl[0] if v < -0.35 and u < 0.5 else cl[1] if v < 0.3 else cl[2] if v < 0.7 else cl[3]
                    img[y, xx] = c


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'wall'}, {'forest', 'grass'}])
        self.sky = layer()
        paint_sky(P, self.sky, 118, calm=70, clamp=True)
        self.orb = (284, 22, 4.6) if night else (290, 18, 5.0)
        paint_orb(P, self.sky, *self.orb, crescent=night)
        self.skyset = set(P.ramp('sky'))
        land = self.land = layer()
        hz, hl, fo, rk = P.ramp('haze'), P.ramp('hill'), P.ramp('forest'), P.ramp('rock')
        gr, wl, th, sn = P.ramp('grass'), P.ramp('wall'), P.ramp('thatch'), P.ramp('snow')
        n2 = vnoise2(11)
        n3 = vnoise2(13)
        # 1. far Vilcabamba ridges (haze): two layers, a few far snowy tips centre-right (ref-2), low on the left
        #    so the title corner stays open sky
        far1 = profile([(0, 92), (40, 86), (80, 80), (120, 74), (150, 66), (175, 72), (240, 60), (262, 64),
                        (290, 56), (320, 62)], 0, W, 3.0, 21, sc=4.0)
        far2 = profile([(0, 104), (50, 98), (95, 92), (130, 88), (170, 86), (230, 80), (280, 74), (320, 70)],
                       0, W, 2.5, 23, sc=5.0)
        self.skyline = np.minimum(far1, far2).copy()
        fill_under(land, far1, H, lambda x, y, d: (sn[0] if (d < 2 and x > 280 and far1[x] < 58) else
                                                   sn[1] if (d < 4 and x > 280 and far1[x] < 58) else
                                                   hz[0] if d < 2 and n2(x / 6.0, 1.0) > 0.5 else hz[1]))
        fill_under(land, far2, H, lambda x, y, d: hz[2] if d < 2 and n2(x / 5.0, 7.0) > 0.45 else hz[3])
        # 2. nearer gorge walls (blue-green): the left wall dropping into the Urubamba gorge; on the right the
        #    long ridge running away behind Huayna Picchu, and Putucusi's rounded dome at the right edge
        midl = profile([(0, 108), (30, 112), (60, 120), (90, 128), (120, 132)], 0, 125, 2.0, 25)
        midr = profile([(150, 96), (190, 88), (230, 84), (270, 92), (300, 100), (320, 104)], 150, W, 2.0, 27)
        put_ = profile([(250, 132), (262, 116), (278, 106), (296, 102), (312, 106), (320, 110)], 248, W, 1.4, 29)
        for top, sd in ((midl, 31), (midr, 33), (put_, 35)):
            nn = vnoise2(sd)
            fill_under(land, top, H, lambda x, y, d, nn=nn: (hl[0] if d < 2 and nn(x / 4.0, 0.5) > 0.5 else
                                                              hl[1] if nn(x / 7.0, y / 6.0) > 0.62 else
                                                              hl[2] if d < 26 else hl[3]))
        # 3. Huayna Picchu: the steep hooked sugarloaf (ref-1/ref-2): steep forested west ridge broken by small
        #    cliffs, a pointed slightly hooked summit, a near-vertical grey granite east face, then the long
        #    shoulder running right behind the saddle
        hp = profile([(132, 150), (146, 134), (158, 121), (167, 107), (174, 92), (180, 77), (185, 63), (189, 53),
                      (193, 46), (196, 42), (198, 39), (200, 37), (202, 36), (203, 37), (205, 41), (207, 45), (210, 54), (213, 66),
                      (216, 80), (219, 92), (223, 100), (230, 105), (246, 109), (268, 116), (290, 124), (320, 130)],
                     128, W, 1.0, 41, amp=1.4, sc=2.5)
        self.hp = hp
        redge = {}
        for y in range(H):
            xs_ = [x for x in range(200, 240) if hp[x] <= y]
            redge[y] = max(xs_) if xs_ else 0
        sx = 200
        for x in range(W):
            if hp[x] >= 999:
                continue
            for y in range(int(hp[x]), H):
                d = y - hp[x]
                q = n2(x // 2 / 2.4, y / 3.2)          # lumpy canopy: round blobs, x paired so no 1-px sticks
                q2 = n3(x / 9.0, y / 11.0)
                lit = (x < sx - 2 + (y - 43) * 0.15)   # the west face takes the noon light
                face = x > redge[y] - 7 - (y - 45) * 0.3 and x <= redge[y] and 48 < y < 146   # the sheer east face
                if face:
                    st = n3(x // 2 / 2.0, y / 14.0)
                    if q2 > 0.38 or y > 118:
                        # the east face is in shade at noon: grey granite slabs with dark water streaks,
                        # forest holding on every ledge (ref-1: the face reads green-grey, not a bare pillar)
                        c = rk[2] if st < 0.35 else rk[3] if st < 0.55 else fo[3]
                        if x < redge[y] - 2 - (y - 45) * 0.2 and st < 0.22:
                            c = rk[1]
                        if q > 0.7 and y > 66:
                            c = fo[2]                                           # forest clinging in ledges
                    else:
                        c = fo[3] if q < 0.5 else fo[2]
                elif x > 236 or y > 112 and x > 226:
                    c = fo[3] if q < 0.45 else fo[2]                            # the shoulder in shade
                else:
                    if lit:
                        c = fo[0] if q > 0.74 else fo[1] if q > 0.34 else fo[2]
                    else:
                        c = fo[2] if q > 0.4 else fo[3]
                    if q2 > 0.78 and 70 < y < 125 and x < sx:                   # small grey cliff bands on the ridge
                        c = rk[0] if lit and n2(x / 3.0, y / 2.0) > 0.4 else rk[1]
                land[y, x] = c
        # the summit terraces: three short stone-walled steps just under the top (2 rows each)
        for (ty, tx0, tx1) in ((47, 193, 203), (51, 190, 205), (55, 189, 206)):
            for x in range(tx0, tx1):
                if hp[x] < ty:
                    land[ty, x] = gr[2]
                    land[ty + 1, x] = rk[1] if x < 200 else rk[2]
        # 4. Huchuy Picchu: the small dark rounded cone front-left at the foot (ref-1, ref-2)
        hu = profile([(98, 160), (108, 136), (114, 122), (119, 112), (123, 107), (127, 104), (131, 103),
                      (135, 104), (139, 108), (144, 116), (150, 128), (157, 142), (166, 160)], 96, 168, 1.0, 43, amp=1.2)
        for x in range(W):
            if hu[x] >= 999:
                continue
            for y in range(int(hu[x]), H):
                q = n3(x // 2 / 2.5 + 30, y / 3.0)
                lit = x < 129 + (y - 102) * 0.2
                land[y, x] = (fo[1] if q > 0.6 else fo[2]) if lit else (fo[2] if q > 0.65 else fo[3])
                if lit and q > 0.9 and y > 118:
                    land[y, x] = rk[1]
        self.skyline = np.minimum(self.skyline, np.minimum(hp, hu))
        # 5. the gorge on the left: steep forest falling to the Urubamba, the river a short brown-grey glint
        gl = profile([(0, 150), (40, 152), (80, 150), (100, 146)], 0, 100, 2.0, 45)
        for x in range(0, 100):
            for y in range(int(gl[x]), H):
                q = n2(x // 2 / 3.0 + 50, y / 3.0)
                land[y, x] = fo[2] if q > 0.6 else fo[3]
        # 6. the saddle and the citadel: a dense irregular maze of roofless granite houses, the bright green
        #    Main Plaza in the middle, a few re-thatched houses, terraces dropping away on both sides
        sad_top = profile([(84, 160), (100, 150), (120, 144), (150, 140), (190, 138), (230, 140), (262, 148),
                           (280, 158)], 84, 282, 1.0, 47, amp=1.2)
        sad_bot = lambda x: 182 - (x - 84) * 0.05 if x < 200 else 176 + (x - 200) * 0.1
        for x in range(84, 282):
            for y in range(int(sad_top[x]), H):
                land[y, x] = gr[2] if n3(x / 6.0 + 70, y / 4.0) > 0.55 else gr[1]
        rc = rng(301)
        # the plaza: an irregular bright lawn, two levels
        plaza = [(150, 148, 30, 6), (156, 154, 22, 5)]
        occ = np.zeros((H, W), dtype=bool)
        for (px, py, pw, ph) in plaza:
            for y in range(py, py + ph):
                for x in range(px + (y - py) // 2, px + pw - (y - py) // 3):
                    land[y, x] = gr[0] if (y - py) > 0 or x % 7 else gr[1]
                    occ[y, x] = True
        # houses: rows following the contours (two sectors, left urban and right), each a lit wall top, a
        # darker inner floor and a shaded south face; gables on some; ichu thatch on a few
        houses = []
        for (x0, x1, y0, y1, dens) in ((100, 150, 145, 178, 1.0), (182, 264, 142, 174, 1.0),
                                       (146, 186, 160, 178, 0.9), (126, 150, 143, 160, 0.8)):
            y = y0
            while y < y1:
                x = x0 + rc.random() * 3
                while x < x1:
                    w = 5 + int(rc.random() * 6)
                    hh = 4 + int(rc.random() * 2)
                    if rc.random() < dens * 0.92:
                        houses.append((int(x), int(y + rc.random() * 1.5), w, hh))
                    x += w - 1 + (2 if rc.random() < 0.18 else 0)     # shared walls; a lane now and then
                y += 5 + int(rc.random() * 2)
        thatched = set(rc.choice(len(houses), 9, replace=False).tolist()) if len(houses) > 12 else set()
        roofs = []
        for i, (hx, hy, w, hh) in enumerate(houses):
            if hy < sad_top[min(W - 1, hx)] + 1 or occ[hy + 1:hy + hh, hx + 1:hx + w - 1].any():
                continue
            occ[hy:hy + hh, hx:hx + w] = True
            tone = rc.random()
            for y in range(hy, hy + hh + 1):
                for x in range(hx, hx + w):
                    if y == hy + hh:
                        land[y, x] = wl[3]                                      # shadow on the ground
                    elif y == hy or x == hx:
                        land[y, x] = wl[0] if tone < 0.35 else wl[1]            # wall tops, some catching light
                    elif x == hx + w - 1 or y == hy + hh - 1:
                        land[y, x] = wl[2]
                    else:
                        land[y, x] = wl[2] if tone < 0.6 else wl[3] if tone < 0.85 else gr[3]   # roofless floors
            if i in thatched and w >= 5:
                roofs.append((hx, hy, w))
            elif rc.random() < 0.3 and w >= 5:
                gx = hx + w // 2                                                # a stone gable
                for k in range(3):
                    for x in range(gx - 2 + k, gx + 2 - k + 1):
                        land[hy - k, x] = wl[0] if x <= gx else wl[1]
        for (hx, hy, w) in roofs:
            # a re-thatched house: steep hipped ichu roof above the walls, shaggy eave
            for k in range(4):
                for x in range(hx - 1 + k, hx + w + 1 - k):
                    land[hy - k + 1, x] = th[0] if x < hx + w // 2 else th[1]
            for x in range(hx - 1, hx + w + 1):
                land[hy + 2, x] = th[2] if x % 2 else th[1]
        # agricultural terraces stepping down the left (ref-1): curved green steps with grey retaining walls,
        # each step 4-5 rows: 2-3 rows of grass then a 2-row stone wall face
        tn = vnoise(77)
        for k in range(8):
            cy = 146 + k * 5
            xa = 50 + k * 5 + int(tn(k * 3.1) * 8)                 # ragged ends: the forest takes each step
            for x in range(xa, 116 - k):
                yy = int(cy + (116 - x) * 0.2 + ((x - 84) / 40.0) ** 2 * 3)   # steps follow the falling slope
                if yy + 4 >= H:
                    continue
                for j in range(3):
                    land[yy + j, x] = gr[1] if j < 2 else gr[2]
                land[yy + 3, x] = wl[1] if n2(x / 3.0 + 120, k * 1.7) < 0.7 else wl[2]
                land[yy + 4, x] = wl[2]
        # terraces dropping away below the citadel (ref-1): curved green steps with stone faces
        for k in range(4):
            cy = 177 + k * 5
            for x in range(118 + k * 7, 236 - k * 5):
                yy = int(cy + ((x - 176) / 60.0) ** 2 * 5)
                if yy + 4 < 199 and not occ[yy, x]:
                    land[yy, x] = gr[1]
                    land[yy + 1, x] = gr[1]
                    land[yy + 2, x] = gr[2]
                    land[yy + 3, x] = wl[1] if (x // 4 + k) % 5 else wl[2]
                    land[yy + 4, x] = wl[2]
        # terraces dropping away on the citadel's right side
        for k in range(4):
            cy = 166 + k * 5
            for x in range(236 + k * 2, 284):
                yy = cy + int((x - 236) * 0.18)
                if yy + 3 < H:
                    land[yy, x] = gr[1]
                    land[yy + 1, x] = gr[1]
                    land[yy + 2, x] = wl[1]
                    land[yy + 3, x] = wl[2]
        # a few trees in the citadel's gaps (ref-1: a lone tree by the plaza, a few at the terrace edges)
        for (tx, tb, tr_) in ((186, 158, 3.2), (147, 147, 2.6), (232, 151, 2.8)):
            for yy in range(int(tb - tr_ * 2.2), tb + 1):
                for xx in range(int(tx - tr_) - 1, int(tx + tr_) + 2):
                    u, v = (xx + 0.5 - tx) / tr_, (yy + 0.5 - (tb - tr_ * 1.2 - 1)) / (tr_ * 0.95)
                    if u * u + v * v <= 1.0:
                        land[yy, xx] = fo[0] if (u + 0.3) ** 2 + (v + 0.4) ** 2 < 0.3 else fo[1] if u + v < 0.4 else fo[2]
            for yy in range(int(tb - 1), tb + 1):
                land[yy, int(tx)] = P('trunk')
                land[yy, int(tx) + 1] = P('trunk')
        # 7. cloud wisps lying in the Urubamba gorge (ref-6, scene note), behind the near slopes
        cm = np.zeros((H, W), dtype=bool)
        cm[138:200, 90:290] = True
        widen_hairlines(land.T, cm.T, min_len=6, side=1)     # shared 1-row walls in the maze -> 2 rows
        self.cloud = layer()
        cloud_wisp(self.cloud, P, 42, 124, 64, 22, 51)                     # mist rising out of the gorge
        cloud_wisp(self.cloud, P, 86, 141, 34, 12, 57, mask=lambda x, y: land[y, x] not in (gr[0], gr[1], gr[2], wl[1], wl[2]))
        cloud_wisp(self.cloud, P, 272, 122, 40, 16, 53, mask=lambda x, y: y > put_[x] - 3 or put_[x] >= 999)
        cloud_wisp(self.cloud, P, 226, 95, 12, 9, 55)                         # a scrap clinging to the east face
        # 8. foreground: the Guardhouse terraces: grassy steps with dry-stone walls curving up to the right,
        #    the thatched Guardhouse on its terrace, llamas grazing
        fg = self.fg = layer()
        ft = profile([(150, 205), (180, 190), (210, 178), (240, 170), (270, 164), (300, 160), (320, 158)],
                     150, W, 0.8, 61, amp=1.0)
        lg = profile([(0, 186), (40, 190), (80, 196), (110, 205)], 0, 112, 1.6, 63)    # dark forest lip bottom-left
        for x in range(W):
            if lg[x] < 999:
                for y in range(int(lg[x]), H):
                    q = n2(x // 2 / 3.0 + 90, y / 3.0)
                    fg[y, x] = fo[2] if q > 0.55 and y - lg[x] < 4 else fo[3]
            if ft[x] < 999:
                for y in range(int(ft[x]), H):
                    v = n3((x // 2 * 2 + y * 0.8) / 18.0 + 40, y / 5.0) + (y - ft[x]) / 70.0   # nearer = darker
                    fg[y, x] = gr[0] if y - ft[x] < 2 else (gr[1] if v < 0.62 else gr[2] if v < 1.0 else gr[3])
        # two stone terrace walls across the slope (2-3 rows tall, the near one taller)
        for (off, hgt, xs) in ((9, 2, 196), (20, 3, 176)):
            for x in range(xs, W):
                if ft[x] >= 999:
                    continue
                yy = int(ft[x] + off + (x - xs) * 0.02)
                for j in range(hgt):
                    if yy + j < H - 20:
                        fg[yy + j, x] = wl[1] if (x // 3 + j) % 4 else wl[2]
                if yy - 1 < H - 20:
                    fg[yy - 1, x] = gr[0]
        # the Guardhouse (ref-5): stone walls ~2.5 m, steep hipped ichu roof deeper than the walls are tall,
        # shaggy eave, a trapezoidal door; 1 m ~ 3.5 px here
        gx0, gw, gb = 270, 32, int(ft[286]) + 2
        wall_h, roof_h = 9, 14
        for y in range(gb - wall_h, gb):
            for x in range(gx0, gx0 + gw):
                fg[y, x] = wl[1] if x < gx0 + 24 else wl[2]                    # lit front, shaded end wall
                if (y - gb) % 3 == 0 and (x // 4 + y) % 2 and x < gx0 + 24:
                    fg[y, x] = wl[0]
        for y in range(gb - 7, gb):                                            # trapezoidal door
            dw = 2 if y < gb - 5 else 3
            for x in range(gx0 + 15 - dw // 2, gx0 + 15 - dw // 2 + dw + 1):
                fg[y, x] = P('win')
        ry0 = gb - wall_h - roof_h
        for k in range(roof_h + 2):
            y = ry0 + k
            inset = max(0, int((roof_h - k) * 0.55))
            for x in range(gx0 - 2 + inset, gx0 + gw + 2 - inset):
                end = x > gx0 + gw - 6 - max(0, inset - 6)
                tq = n3(x / 1.5 + 200, k / 2.5)
                c = (th[0] if (k < 2 or tq > 0.42) else th[1]) if not end else (th[1] if tq > 0.7 else th[2])
                if k >= roof_h:                                               # shaggy eave
                    c = th[2] if (x * 7 + k) % 3 else th[1]
                    if k == roof_h + 1 and x % 3 == 0:
                        continue
                fg[y, x] = c
        # llamas: ~1.8 m to the head = ~6-7 px; white and a brown-cream one, grazing / heads up
        ll = P.ramp('llama')
        for (lx, lof, flip, col) in ((214, 7, 1, 0), (262, 17, -1, 1)):
            ly = int(ft[lx] + lof)
            body, shade = ll[col], ll[1] if col == 0 else ll[2]
            for x in range(8):                                                 # body (bigger than true: legible)
                for y in range(4):
                    if (x, y) in ((0, 0), (7, 3)):
                        continue
                    put(fg, lx + x * flip, ly - 5 + y, body if y < 3 else shade)
            for (dx, dy) in ((0, 0), (1, 0), (0, -1), (1, -1), (5, 0), (6, 0), (5, -1), (6, -1)):   # legs
                put(fg, lx + dx * flip, ly + dy, shade)
            for y in range(6):                                                 # long neck up, head
                put(fg, lx + 6 * flip, ly - 6 - y, body)
                put(fg, lx + 7 * flip, ly - 6 - y, body if y < 5 else shade)
            put(fg, lx + 8 * flip, ly - 10, body)
            put(fg, lx + 8 * flip, ly - 11, body)
            put(fg, lx + 9 * flip, ly - 10, shade)
            put(fg, lx + 6 * flip, ly - 12, shade)                             # ears
            put(fg, lx + 7 * flip, ly - 12, shade)
            put(fg, lx + 6 * flip, ly - 13, shade)
        self.stars = star_field(5, 120, 100)
        # visitors (noon only; the site is closed at night): a few people on the terrace by the Guardhouse,
        # ~1.7 m = 6 px, a red jacket, a straw-coloured one, a grey one
        if not night:
            for (px_, pc) in ((248, P('hiker')), (251, th[0]), (300, wl[2])):
                py_ = int(ft[px_]) + 4 if px_ < 290 else gb + 3
                for (dy, c) in ((-6, P('trunk')), (-5, ll[1]), (-4, pc), (-3, pc), (-2, P('trunk')), (-1, P('trunk'))):
                    put(fg, px_, py_ + dy, c)
                    put(fg, px_ + 1, py_ + dy, c)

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
