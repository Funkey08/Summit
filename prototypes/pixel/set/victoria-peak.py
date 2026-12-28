"""Victoria Peak (552 m), Hong Kong, from the Avenue of Stars, Tsim Sha Tsui (references/victoria-peak, refs 1-6).

The Peak's multi-humped forested ridge (masts on the summit hump, the anvil Peak Tower on Victoria Gap) over the
Mid-Levels' white residential towers and the Central/Admiralty skyline (Bank of China, Two IFC, the Observation
Wheel, The Center), Victoria Harbour with a Star Ferry, a red-sailed junk and a sampan, the TST promenade railing,
lamp posts and a banyan in front. Noon and 21:00.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/victoria-peak.py --out <dir>
     [--export assets/pixel/victoria-peak-set --check]
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, rng, vnoise, Palette, paint_sky, paint_orb, star_field, draw_stars,
                    cloud_sprite, blit, save_still, check_png, check_frame, mark, export_scene)

PEAK = 'victoria-peak'
FRAME_MS, NF = 90, 24
WL = 150          # far waterline (harbourfront wall foot)
RAIL = 178        # promenade railing top
HOURS = {'noon': '12.00', 'night': '21.00'}

PAL = {
    'noon': dict(
        sky=['#4f86c6', '#5e95cf', '#72a5d6', '#8ab5dc', '#a3c4df', '#bccfdd'],
        sun='#fffbea', cloud=['#ffffff', '#e4ebf1', '#c3d0de', '#a2b3c8'],
        forest=['#6c9084', '#53786e', '#3f635c', '#2e4d4a'],
        slab=['#f2eee4', '#d9d4c8', '#b7b4ae', '#9a9ca0'],
        glass=['#a9bfd0', '#8aa4bb', '#6e88a2', '#55708c', '#3f5874'],
        steel=['#8c8f96', '#6c707a', '#53586a'],
        ifc=['#d8e3ea', '#b5c6d3', '#93a8ba'],
        warm=['#d8b88a', '#b8956a'], red='#b8423a', green='#5f8f5a',
        win='#6a7890', lit='#6a7890', litw='#9fb1c6', redlit='#b8423a', refl='#8fb3ad', ledm='#6a7890', ledc='#6a7890', ledg='#6a7890',
        water=['#8ab2aa', '#71a099', '#5a8d88', '#467a77', '#366765'], crest='#c4dad3',
        ferry=['#f4f2ea', '#2f7a4c', '#1f5236'], sail=['#b8402c', '#7e2820'], hull=['#5a3a2a', '#3a261e'],
        deck=['#9e9588', '#9e9588', '#7c756b'], rail=['#7f8790', '#4f5660'],
        banyan=['#5f8a4a', '#486f3c', '#34552f', '#243e24'], trunk=['#7a6a58', '#5e5246', '#463c34'],
        people=['#3a3a48', '#c75a3a', '#3f6fa8', '#e8d8b0'], kite='#2e2a2a', kite2='#3e3a36', bloom='#d0709e', lamp='#4a5058', lampg='#e9e4d2',
        star='#ffffff', star2='#ffffff',
    ),
    'night': dict(
        sky=['#060a1a', '#0c1428', '#1a2242', '#2a3056', '#3a3a62', '#514a70'],
        sun='#f3efd8', cloud=['#4c5270', '#3e4462', '#323853', '#272c44'],
        forest=['#1c2a30', '#16232a', '#111c22', '#0c151a'],
        slab=['#3c4458', '#323a4c', '#2a3142', '#222838'],
        glass=['#34405a', '#2c374e', '#253044', '#1e283a', '#182030'],
        steel=['#2c3140', '#242836', '#1c202c'],
        ifc=['#e8eef4', '#b9c8d8', '#7f93ad'],
        warm=['#3e3a40', '#2e2b32'], red='#e0443a', green='#1d2a22',
        win='#ffd27a', lit='#ffe9b0', litw='#f4f6ff', redlit='#ff5a48', refl='#b08a52', ledm='#d454c8', ledc='#58c8e8', ledg='#62d88a',
        water=['#24304a', '#1c2740', '#162036', '#111a2e', '#0c1424'], crest='#3a4868',
        ferry=['#d8dccc', '#1f4a30', '#14301f'], sail=['#d8503a', '#8a2a22'], hull=['#24181a', '#170f12'],
        deck=['#3c3c48', '#3c3c48', '#2a2a34'], rail=['#5a6070', '#262a34'],
        banyan=['#2a3a2a', '#1f2c22', '#16201a', '#0e1612'], trunk=['#2a2420', '#1f1a18', '#151210'],
        people=['#141418', '#5a2a20', '#1f3050', '#6a6050'], kite='#141418', kite2='#141418', bloom='#5a2a48', lamp='#20242c', lampg='#ffe6a0',
        star='#fff8e6', star2='#9aa6c8',
    ),
}


def smooth_pts(pts):
    xs = np.arange(W)
    px, py = zip(*pts)
    y = np.interp(xs, px, py)
    # cosine-smooth between knots
    out = np.zeros(W)
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        for x in range(int(x0), min(W, int(x1) + 1)):
            t = (x - x0) / max(1, x1 - x0)
            out[x] = y0 + (y1 - y0) * (1 - math.cos(math.pi * t)) / 2
    return out


def rect(img, x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    y0, y1 = max(0, int(y0)), min(H, int(y1))
    if x1 > x0 and y1 > y0:
        img[y0:y1, x0:x1] = c


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'forest', 'glass'}])
        self.sky = layer()
        paint_sky(P, self.sky, WL, calm=70)
        self.orb = (258, 24, 4.6) if night else (256, 20, 5.5)
        paint_orb(P, self.sky, *self.orb, crescent=night)
        self.skyset = set(P.ramp('sky'))
        r = rng(23)
        self.clouds = [] if night else [
            dict(x=x, y=y, spr=cloud_sprite(P, r, w, h, flat=0.3)) for (x, y, w, h) in ((168, 8, 46, 14), (284, 34, 30, 10))]
        if night:
            self.clouds = [dict(x=170, y=10, spr=cloud_sprite(P, r, 40, 11, flat=0.3))]
        self.stars = [s for s in star_field(5, 46, 60) if not (s[0] < 142 and s[1] < 52)]   # title corner stays calm
        self.ridge = smooth_pts([(0, 100), (22, 92), (50, 82), (72, 86), (98, 78), (122, 83), (140, 80),
                                 (162, 70), (186, 56), (204, 59), (222, 68), (241, 63), (262, 75), (290, 92),
                                 (320, 106)])
        nz = vnoise(31)
        for x in range(W):           # tree-crown bumps on the skyline, 2-px quantised
            self.ridge[x] += round((nz((x // 2) * 0.55) - 0.5) * 2.2)
        # hero rule: lift the Peak so more forest shows over the towers (less at the frame edges)
        for x in range(W):
            self.ridge[x] -= round(6 * min(1.0, x / 40, (W - 1 - x) / 30))
        # Victoria Gap: the ground rises to the Peak Tower's base block (no sky under the wok)
        gx = 140
        self.gap_y = int(round(self.ridge[gx])) + 5
        for x in range(gx - 18, gx + 19):
            tgt = self.gap_y - 7 + max(0, abs(x - gx) - 6) * 0.8
            self.ridge[x] = min(self.ridge[x], tgt)
        self.land = layer()
        self.lights = layer()
        self._hill(r)
        self._midlevels(r)
        self._skyline(r)
        self.fg = layer()
        self._promenade(r)

    # ---- the Peak -------------------------------------------------------------------------------------
    def _hill(self, r):
        P, img, night = self.P, self.land, self.night
        F = P.ramp('forest')
        n2 = vnoise(77)
        n3 = vnoise(78)
        saddles = [72, 122, 140, 222, 262]
        for x in range(W):
            top = int(round(self.ridge[x]))
            slope = self.ridge[min(W - 1, x + 3)] - self.ridge[max(0, x - 3)]
            for y in range(top, WL):
                d = y - top
                v = 1
                # lit (left-facing, sun to the south-east/high) vs shade slopes
                if slope < -1.2:
                    v = 0 if d < 26 else 1
                elif slope > 1.6:
                    v = 2
                # (canopy texture: crown domes scattered below)
                # gullies falling from the saddles
                for s in saddles:
                    gx = s + (y - self.ridge[s]) * 0.18 + (n3(y * 0.08 + s) - 0.5) * 4
                    if abs(x - gx) < 1.6 and y > self.ridge[s] + 2:
                        v = 3
                img[y, x] = F[v]
            img[top, x] = F[1 if slope < -1.2 else 2]
        # canopy: rounded tree-crown domes (lit cap, base, shaded foot) scattered over the slopes
        base_img = img.copy()
        cr = rng(83)
        domes = []
        for k in range(460):
            x = int(cr.random() * W)
            y = int(self.ridge[x] + 3 + cr.random() * (WL - self.ridge[x] - 5))
            domes.append((y, x))
        domes.sort()
        inv = {c: i for i, c in enumerate(F)}
        for (y, x) in domes:
            v = inv.get(int(base_img[y, x]), None)
            if v is None:
                continue
            w = 7 if cr.random() < 0.6 else 9
            lit, mid, sh = max(0, v - 1), v, min(3, v + 1)
            shape = ((3, w - 3, lit), (1, w - 1, lit), (0, w, mid), (0, w, mid), (1, w - 1, sh)) if w == 9 else \
                    ((2, w - 2, lit), (1, w - 1, mid), (0, w, mid), (1, w - 1, sh))
            for j, (a, b, vv) in enumerate(shape):
                yy = y + j - 1
                for xx in range(x + a - w // 2, x + b - w // 2):
                    if 0 <= xx < W and self.ridge[xx] + 1 < yy < WL and base_img[yy, xx] in inv:
                        img[yy, xx] = F[vv]
        # roads lined with white buildings (Peak Road, Conduit/Barker Road, Old Peak Road)
        S = P.ramp('slab')
        roads = [[(8, 108), (40, 101), (70, 98), (100, 96), (130, 94), (140, 85)],
                 [(150, 100), (175, 92), (205, 90), (236, 86), (262, 92), (292, 104)],
                 [(140, 85), (160, 80), (176, 74)],
                 [(206, 72), (226, 76), (242, 72)]]
        rr = rng(41)
        for road in roads:
            for (x0, y0), (x1, y1) in zip(road, road[1:]):
                n = int(abs(x1 - x0))
                for i in range(0, n, 1):
                    x = int(x0 + (x1 - x0) * i / max(1, n))
                    y = int(round(y0 + (y1 - y0) * i / max(1, n)))
                    if rr.random() < 0.17 and y > self.ridge[x] + 2:   # fewer road houses: no white speckle
                        w = 2 + int(rr.random() * 2)
                        h = 2 + int(rr.random() * 2)
                        rect(img, x, y - h, x + w, y, S[1] if not self.night else S[2])
                        img[y - h:y, x] = S[0] if not self.night else S[1]
                        roll = rr.random()
                        if self.night and roll < 0.55:
                            put(self.lights, x + (1 if w > 2 else 0), y - h + 1, P('win'))
        # building clusters on the high ground: Peak houses around Victoria Gap, Mount Kellett, Pok Fu Lam side
        for (ccx, n, spread) in ((126, 6, 10), (156, 5, 8), (232, 3, 6), (276, 3, 8)):   # few, clustered
            for _ in range(n):
                x = int(ccx + (rr.random() * 2 - 1) * spread)
                y = int(self.ridge[x] + 4 + rr.random() * 9)
                w = 2 + int(rr.random() * 3)
                h = 2 + int(rr.random() * 2)
                rect(img, x, y - h, x + w, y, S[1] if not self.night else S[2])
                rect(img, x, y - h, x + 1, y, S[0] if not self.night else S[1])
                roll = rr.random()
                if self.night and roll < 0.6:
                    put(self.lights, x + 1, y - h + 1, P('win'))
        # radio masts on the summit hump
        sx = 186
        st = int(self.ridge[sx])
        for mx, mh in ((181, 7), (188, 9), (194, 5)):
            base = int(self.ridge[mx]) + 1
            img[base - mh:base, mx] = P('slab', 1) if not self.night else P('steel', 1)
            img[base - 3:base, mx - 1:mx + 2] = P('slab', 2) if not self.night else P('steel', 2)   # mast hut
            if self.night:
                put(self.lights, mx, base - mh, P('redlit'))
        # Peak Tower: the wok/anvil on Victoria Gap, Peak Galleria below
        gx = 140
        gy = self.gap_y
        rect(img, gx - 7, gy - 3, gx + 6, gy + 1, P('slab', 2))           # Peak Galleria, sunk in the gap
        rect(img, gx - 7, gy - 3, gx + 6, gy - 2, P('slab', 1))
        rect(img, gx - 4, gy - 8, gx + 4, gy - 3, P('slab', 2))           # solid base block, standing on the ground
        rect(img, gx + 2, gy - 8, gx + 4, gy - 3, P('slab', 3))
        rect(img, gx - 4, gy - 9, gx + 4, gy - 8, P('slab', 1))           # the wok: curved underside
        rect(img, gx - 6, gy - 10, gx + 6, gy - 9, P('slab', 1))
        rect(img, gx - 7, gy - 12, gx + 7, gy - 10, P('slab', 0))         # wide flat rim
        rect(img, gx + 3, gy - 10, gx + 6, gy - 9, P('slab', 2))
        gy -= 2                                                            # night lights follow the raised wok
        if self.night:
            rect(self.lights, gx - 7, gy - 10, gx + 7, gy - 9, P('litw'))
            rect(self.lights, gx - 5, gy - 8, gx + 5, gy - 7, P('lit'))
            for k in range(gx - 6, gx + 6, 3):
                put(self.lights, k, gy - 1, P('win'))

    # ---- Mid-Levels residential towers ---------------------------------------------------------------
    def _midlevels(self, r):
        P, img, night = self.P, self.land, self.night
        S = P.ramp('slab')
        rr = rng(57)
        nz = vnoise(58)
        towers = []
        for k in range(230):
            x = int(rr.random() * 312)
            # carpet top: highest behind Central/Mid-Levels, lower to the far left and right
            lim = 102 + 10 * (nz(x * 0.03)) + (14 if x > 270 else 0) + (6 if x < 30 else 0)   # back row thinned (hero rule)
            y = int(lim + rr.random() * (WL - 6 - lim))
            w = 3 + int(rr.random() * 3)
            h = 7 + int(rr.random() * 12)
            towers.append((y, x, w, h))
        lr = rng(59)                                         # the left hump: Mid-Levels climbing under Mount Cameron
        for k in range(26):
            x = int(lr.random() * 70)
            y = int(102 + lr.random() * 22)
            h = 7 + int(lr.random() * 9)
            w = 3 + int(lr.random() * 3)
            h = min(h, int(y - max(self.ridge[x:x + w + 1]) - 4))   # stay below the ridge
            if h >= 4:
                towers.append((y, x, w, h))
        towers.sort()
        for (y, x, w, h) in towers:
            far = y < 118
            lit_c, sh_c = (S[1], S[2]) if far else (S[0], S[1])
            if rr.random() < 0.3:
                lit_c, sh_c = P('warm', 0) if not night else S[1], P('warm', 1) if not night else S[2]
            if night:
                lit_c, sh_c = (S[1], S[2]) if far else (S[0], S[1])
            rect(img, x, y - h, x + w, y, lit_c)
            rect(img, x + w - 1, y - h, x + w, y, sh_c)
            if not night and rr.random() < 0.4:            # a few window rows, broken
                for wy in range(y - h + 2, y - 1, 3):
                    rect(img, x, wy, x + w - 1, wy + 1, S[2] if not far else S[3])
            if night:
                for wy in range(y - h + 1, y - 1, 2):
                    for wx in range(x, x + w - 1):
                        if rr.random() < 0.2:
                            put(self.lights, wx, wy, P('win'))

    # ---- Central / Admiralty skyline ----------------------------------------------------------------
    def _tower(self, x0, x1, top, ramp, rr, lit_k=0, sh_k=1, density=0.17, bands=False, cols=False):
        P, img, night = self.P, self.land, self.night
        R = P.ramp(ramp)
        rect(img, x0, top, x1, WL - 1, R[lit_k])
        rect(img, x1 - max(1, (x1 - x0) // 3), top, x1, WL - 1, R[sh_k])
        hsh = (x0 * 2654435761 + top * 40503) % 997
        if not bands and not cols and not night:            # floor bands: low-contrast 2-row spandrels
            step = 5 + hsh % 3
            for y in range(top + 3, WL - 3, step):
                rect(img, x0, y, x1 - max(1, (x1 - x0) // 3), y + 2, R[sh_k])
        kind = hsh % 4                                       # roof: crown block, antenna, chamfer, flat
        wsh = P('slab', 2) if not night else P('steel', 2)
        if kind == 0 and x1 - x0 >= 6:
            rect(img, x0 + 1, top - 3, x1 - 1, top, R[lit_k])
            rect(img, x1 - 2, top - 3, x1 - 1, top, R[sh_k])
        elif kind == 1:
            rect(img, x0 + (x1 - x0) // 2, top - 5, x0 + (x1 - x0) // 2 + 1, top, wsh)
        elif kind == 2:
            rect(img, x0 + 1, top - 2, x1 - 1, top, R[lit_k])
        if bands and not night:
            for y in range(top + 2, WL - 3, 5):
                rect(img, x0, y, x1, y + 2, R[min(len(R) - 1, sh_k + 1)])
        if cols and not night:
            for x in range(x0 + 1, x1 - 2, 4):
                rect(img, x, top + 1, x + 2, WL - 2, R[min(len(R) - 1, sh_k)])
        if night:
            for y in range(top + 1, WL - 2, 2):
                for x in range(x0, x1 - 1):
                    if rr.random() < density:
                        put(self.lights, x, y, P('win'))

    def _skyline(self, r):
        P, img, night = self.P, self.land, self.night
        rr = rng(71)
        # far-right Western: lower towers
        for (x0, w, top, ramp) in ((262, 7, 112, 'slab'), (270, 6, 118, 'glass'), (277, 8, 110, 'steel'),
                                   (286, 6, 120, 'slab'), (293, 7, 116, 'glass'), (301, 6, 124, 'slab'),
                                   (308, 8, 120, 'steel'), (315, 5, 127, 'slab')):
            self._tower(x0, x0 + w, top, ramp, rr, density=0.2)
        # Sheung Wan / Central mid towers
        for (x0, w, top, ramp, kw) in ((210, 9, 104, 'glass', {}), (220, 7, 91, 'slab', {}),
                                       (228, 8, 108, 'steel', {'bands': True}), (250, 9, 100, 'glass', {}),
                                       (256, 6, 112, 'slab', {}), (175, 8, 112, 'glass', {}), (183, 6, 106, 'slab', {}),
                                       (166, 7, 104, 'steel', {'cols': True}), (156, 8, 116, 'slab', {}),
                                       (118, 8, 96, 'steel', {'bands': True}), (128, 9, 106, 'glass', {}),
                                       (138, 7, 121, 'slab', {}), (146, 8, 100, 'glass', {'cols': True}),
                                       (98, 9, 102, 'glass', {}), (108, 7, 110, 'slab', {}),
                                       (0, 8, 106, 'glass', {}), (8, 7, 116, 'slab', {}), (15, 9, 94, 'steel', {}),
                                       (24, 8, 110, 'glass', {}), (54, 9, 88, 'steel', {'cols': True}),
                                       (62, 7, 114, 'slab', {}), (88, 8, 108, 'steel', {})):
            self._tower(x0, x0 + w, top, ramp, rr, **kw)
        # LED facades at night (ref-6: magenta, cyan and green light walls among the warm windows)
        if night:
            L = self.lights
            # lit facade bands: 2 lit floors, 2 dark floors, filling the whole face (no outline frames)
            for y in range(106, WL - 4, 4):
                rect(L, 128, y, 137, y + 2, P('ledm'))
            for y in range(102, 132, 5):
                rect(L, 146, y, 154, y + 2, P('ledc'))
            for y in range(100, WL - 4, 4):
                rect(L, 250, y, 259, y + 2, P('ledg'))
            for y in (102, 105, 108):
                rect(L, 98, y, 105, y + 2, P('ledm'))
        # The Center (Sheung Wan): dark steel, stepped diamond crown, red at night
        cx0, cx1, ct = 238, 247, 78
        self._tower(cx0, cx1, ct, 'steel', rr, lit_k=1, sh_k=2, bands=True, density=0.1)
        for k, (a, b) in enumerate(((240, 245), (241, 244), (242, 243))):
            rect(img, a, ct - 2 - 2 * k, b + (1 if k == 2 else 0), ct - 2 * k, P('steel', 1))
        rect(img, 242, ct - 11, 244, ct - 6, P('steel', 2))
        if night:
            for y in range(ct, WL - 2, 5):
                rect(self.lights, cx0, y, cx1, y + 2, P("redlit"))
            for k, (a, b) in enumerate(((240, 245), (241, 244))):
                rect(self.lights, a, ct - 2 - 2 * k, b, ct - 1 - 2 * k, P('redlit'))
        # Two IFC: the tallest, tapering in setbacks, crowned with fins
        self._tower(205, 211, 120, 'glass', rr)             # One IFC (lower)
        x0, x1 = 189, 201
        for (a, b, top) in ((x0, x1, 92), (x0 + 1, x1 - 1, 66), (x0 + 2, x1 - 2, 48), (x0 + 3, x1 - 3, 38)):
            rect(img, a, top, b, WL - 1, P('ifc', 1))
            rect(img, a, top, a + 3, WL - 1, P('ifc', 0))
            rect(img, b - 3, top, b, WL - 1, P('ifc', 2))
        for xx in range(x0 + 4, x1 - 4, 2):                 # mullion pinstripes, broken by floors
            for y in range(40, WL - 3, 5):
                rect(img, xx, y, xx + 1, y + 3, P('ifc', 2))
        # crown: an open claw of fins, the middle ones tallest, lit on the left
        for k, (xx, hgt) in enumerate(((x0 + 3, 4), (x0 + 5, 6), (x0 + 7, 7), (x1 - 5, 6), (x1 - 3, 4))):
            rect(img, xx, 38 - hgt, xx + 1, 38, P('ifc', 0 if k < 3 else 2))
        rect(img, x0 + 3, 36, x1 - 2, 38, P('ifc', 1))
        rect(img, x0 + 2, 38, x0 + 3, 40, P('ifc', 0))                  # rounded shoulders
        rect(img, x1 - 3, 38, x1 - 2, 40, P('ifc', 2))
        if night:
            rect(self.lights, x0 + 1, 66, x0 + 4, WL - 2, P('litw'))
            for (xx, hgt) in ((x0 + 3, 4), (x0 + 5, 6), (x0 + 7, 7), (x1 - 5, 6), (x1 - 3, 4)):
                rect(self.lights, xx, 38 - hgt, xx + 1, 38, P('litw'))
            rect(self.lights, x0 + 3, 36, x1 - 2, 38, P('litw'))
            for y in range(40, WL - 3, 3):
                for xx in range(x0 + 4, x1 - 2):
                    if rr.random() < 0.25:
                        put(self.lights, xx, y, P('lit'))
        # Jardine House / low harbourfront blocks with round windows, IFC mall, piers
        rect(img, 176, 128, 186, WL - 1, P('slab', 0))
        for y in range(130, WL - 2, 3):
            for xx in range(177, 185, 2):
                put(img, xx, y, P('glass', 3) if not night else P('win'))
        rect(img, 200, 138, 224, WL - 1, P('slab', 1))       # IFC mall podium
        rect(img, 200, 138, 224, 139, P('slab', 0))
        # Tamar: government HQ gateway and the lawn to the water
        rect(img, 66, 120, 74, WL - 1, P('glass', 1))
        rect(img, 80, 120, 88, WL - 1, P('glass', 1))
        rect(img, 66, 120, 88, 124, P('glass', 0))
        rect(img, 72, 120, 74, WL - 1, P('glass', 2))
        rect(img, 86, 120, 88, WL - 1, P('glass', 2))
        rect(img, 74, 140, 80, WL - 1, P('green'))
        rect(img, 88, 142, 100, WL - 1, P('green'))
        if night:
            for y in range(125, WL - 2, 2):
                for xx in list(range(66, 72)) + list(range(80, 86)):
                    if rr.random() < 0.35:
                        put(self.lights, xx, y, P('win'))
        # Bank of China Tower: stacked triangular prisms, white X bracing, two masts
        bx0, bx1 = 34, 48
        secs = ((bx0, bx1, 112), (bx0, bx1 - 3, 96), (bx0 + 3, bx1 - 3, 86), (bx0 + 5, bx1 - 5, 76))
        for (a, b, top) in secs:
            rect(img, a, top, b, WL - 1, P('glass', 3))
            mid = (a + b) // 2
            rect(img, a, top, mid, WL - 1, P('glass', 2))
        # sloping prism tops
        for (a, b, top) in secs[1:]:
            for k in range(0, b - a):
                y = top - (k * 4) // max(1, b - a)
                img[y:top, a + k] = P('glass', 2 if a + k < (a + b) // 2 else 3)
        white = P('slab', 0) if not night else P('litw')
        tgt = self.lights if night else img
        for (a, b, top), bot in zip(secs, (WL - 1, 112, 96, 86)):
            hgt = bot - top
            for y in range(top, bot):
                t = (y - top) / max(1, hgt)
                xa = int(round(a + (b - a - 1) * t))
                xb = int(round(b - 1 - (b - a - 1) * t))
                put(tgt, xa, y, white)
                put(tgt, xb, y, white)
            rect(tgt, a, bot - 1, b, bot, white) if bot != WL - 1 else None
            rect(tgt, a, top, a + 1, bot, white)
            rect(tgt, b - 1, top, b, bot, white)
        for mx in (bx0 + 6, bx0 + 8):
            rect(img, mx, 64, mx + 1, 74, P('slab', 0) if not night else P('litw'))
        # Hong Kong Observation Wheel on the Central harbourfront
        wx, wy, wr = 160, 138, 9
        ring = P('steel', 2) if not night else P('litw')
        for a in range(0, 360, 30):                           # spokes
            for rr_ in range(2, wr):
                xx = int(round(wx + rr_ * math.cos(math.radians(a + 15))))
                yy = int(round(wy + rr_ * math.sin(math.radians(a + 15))))
                put(img, xx, yy, P('steel', 1) if not night else P('steel', 0))
        for a in range(0, 360, 4):
            xx = wx + wr * math.cos(math.radians(a))
            yy = wy + wr * math.sin(math.radians(a))
            put(tgt if night else img, int(round(xx)), int(round(yy)), ring)
        for a in range(0, 360, 30):
            xx = int(round(wx + (wr + 1) * math.cos(math.radians(a))))
            yy = int(round(wy + (wr + 1) * math.sin(math.radians(a))))
            rect(img, xx, yy, xx + 2, yy + 2, P('slab', 0) if not night else P('lit'))
        for (dx0, dx1) in ((-7, -1), (1, 7)):
            for y in range(wy, WL - 1):
                t = (y - wy) / (WL - 1 - wy)
                put(img, int(round(wx + dx0 * t * 0.8)), y, P('steel', 2))
                put(img, int(round(wx + dx1 * t * 0.8)), y, P('steel', 2))
        rect(img, wx - 1, wy - 1, wx + 2, wy + 2, P('steel', 0))
        # harbourfront wall
        rect(img, 0, WL - 3, W, WL, P('steel', 1) if not night else P('steel', 2))
        wn = vnoise(171)
        for x in range(W):                                   # the quay's lit edge comes and goes (no ruled line)
            if wn(x * 0.09) > 0.42:
                put(img, x, WL - 3, P('slab', 2) if not night else P('slab', 1))
        rect(img, 74, WL - 3, 100, WL - 1, P('green'))       # Tamar lawn down to the water
        for fx_ in (88, 93):                                 # flagpoles at the Tamar waterfront (HK and PRC flags)
            rect(img, fx_, WL - 14, fx_ + 1, WL - 3, P('steel', 0) if not night else P('steel', 1))
            rect(img, fx_ + 1, WL - 14, fx_ + 5, WL - 11, P('red') if not night else P('sail', 1))
            put(img, fx_ + 2, WL - 13, P('slab', 0) if fx_ == 88 else P('warm', 0))
        # Central Ferry Piers: long low pier halls with pale roofs and dark arched openings
        for (a, b) in ((166, 182), (196, 210)):
            rect(img, a, WL - 7, b, WL, P('slab', 1) if not night else P('slab', 2))
            rect(img, a - 1, WL - 8, b + 1, WL - 6, P('ferry', 1) if not night else P('ferry', 2))
            for x in range(a + 1, b - 1, 3):
                rect(img, x, WL - 4, x + 2, WL, P('steel', 2) if not night else P('lit'))
        if night:                                            # promenade lamps along the Central waterfront
            for x in range(3, W, 7):
                put(self.lights, x, WL - 3, P('lit'))

    # ---- promenade --------------------------------------------------------------------------------
    def _promenade(self, r):
        P, fg, night = self.P, self.fg, self.night
        D = P.ramp('deck')
        rect(fg, 0, RAIL + 7, W, H, D[0])
        nz = vnoise(91)
        for y in range(RAIL + 7, H):
            for x in range(W):
                if ((x + (y // 8 % 2) * 24) // 48) % 3 == 0 and y > RAIL + 9:
                    fg[y, x] = D[1]
        rect(fg, 0, RAIL + 7, W, RAIL + 9, D[2])
        # railing: 2-row top rail, a mid rail, posts
        R = P.ramp('rail')
        rect(fg, 0, RAIL, W, RAIL + 1, R[0])
        rect(fg, 0, RAIL + 1, W, RAIL + 2, R[1])
        pass
        for x in range(2, W, 10):
            rect(fg, x, RAIL, x + 2, RAIL + 7, R[1])
            put(fg, x, RAIL + 2, R[0])
            put(fg, x, RAIL + 3, R[0])
        # lamp posts (at night a warm pool of light on the deck)
        for lx in (26, 132):
            if night:
                cy, ry = RAIL + 12, 4.0
                for y in range(RAIL + 9, RAIL + 17):
                    t = (y - cy) / ry
                    if abs(t) < 1:
                        hw = int(round(16 * math.sqrt(1 - t * t)))
                        rect(fg, lx + 1 - hw, y, lx + 1 + hw, y + 1, P('people', 3))
            top = 146
            rect(fg, lx, top + 6, lx + 2, RAIL + 9, P('lamp'))
            rect(fg, lx, top + 6, lx + 1, RAIL + 9, P('rail', 0))            # lit side of the pole
            rect(fg, lx - 1, RAIL + 2, lx + 3, RAIL + 9, P('lamp'))          # base collar
            rect(fg, lx - 2, RAIL + 8, lx + 4, RAIL + 10, P('lamp'))
            rect(fg, lx - 2, top + 1, lx + 4, top + 6, P('lamp'))             # lantern: cap, glass, sill
            rect(fg, lx - 1, top + 2, lx + 3, top + 5, P('lampg'))
            rect(fg, lx - 3, top, lx + 5, top + 1, P('lamp'))
            rect(fg, lx, top - 1, lx + 2, top, P('lamp'))
        # planter trees (orchid trees in round planters)
        B = P.ramp('banyan')
        rr = rng(93)
        for tx in (82, 188):
            rect(fg, tx - 5, RAIL + 2, tx + 6, RAIL + 9, P('rail', 1))
            rect(fg, tx - 5, RAIL + 2, tx + 6, RAIL + 3, P('rail', 0))
            rect(fg, tx, RAIL - 8, tx + 2, RAIL + 2, P('trunk', 0))
            self._crown(fg, tx + 1, RAIL - 13, 9, 6, B, rr)
            br = rng(tx * 3 + 1)                             # Hong Kong orchid tree (Bauhinia) blossom clusters
            for _ in range(9):
                bx_ = int(tx + 1 + (br.random() * 2 - 1) * 7)
                by_ = int(RAIL - 13 + (br.random() * 2 - 1) * 4)
                if fg[by_, bx_] in B and fg[by_, bx_ + 1] in B:
                    rect(fg, bx_, by_, bx_ + 2, by_ + 1, P('bloom'))
                    if br.random() < 0.5 and fg[by_ + 1, bx_] in B:
                        put(fg, bx_, by_ + 1, P('bloom'))
        # visitors at the railing (seen from behind): couples, a child, a photographer, a leaner
        PP = P.ramp('people')
        SPR = {
            'man':   ('.hh.', 'hhhh', '.ss.', 'bbbb', 'bbbb', 'bbbb', 'bbbb', 'pppp', 'pp.p', 'pp.p', 'p..p'),
            'woman': ('.hh.', 'hhhh', 'hhhh', 'bbbb', 'bbb.', 'bbbb', '.bb.', 'bbbb', '.pp.', '.p.p', '.p.p'),
            'photo': ('.hh.', 'hhhh', 'bsss', 'bbb.', 'bbbb', 'bbbb', 'bbbb', 'pppp', 'pp.p', 'pp.p', 'p..p'),
            'child': ('.hh.', 'hhhh', 'bbbb', 'bbbb', 'bbbb', 'pppp', 'p..p'),
            'lean':  ('....', '.hh.', 'hhhh', 'bbbb', 'bbbbb', 'bbbb', 'bbbb', 'pppp', 'pp.p', 'pp.p', 'p..p'),
        }
        for (px, kind, c1) in ((42, 'man', 2), (47, 'woman', 1), (52, 'child', 0), (104, 'photo', 0),
                               (148, 'lean', 2), (153, 'woman', 1), (212, 'man', 0), (234, 'woman', 2),
                               (239, 'man', 1), (174, 'photo', 2), (179, 'child', 1), (120, 'woman', 0),
                               (262, 'lean', 1)):
            rows = SPR[kind]
            base = RAIL + 9
            for j, row in enumerate(rows):
                y = base - len(rows) + j
                for i, ch in enumerate(row):
                    if ch == '.':
                        continue
                    c = {'h': P('trunk', 2) if not night else PP[0], 's': PP[3], 'b': PP[c1],
                         'p': PP[0]}[ch]
                    put(fg, px + i, y, c)
        # the banyan framing the right edge: wide crown, aerial roots, thick trunk
        bx = 298
        T0, T1, T2 = P('trunk', 0), P('trunk', 1), P('trunk', 2)
        tn = vnoise(131)
        base = RAIL + 9
        for y in range(124, base):                       # fluted trunk of fused stems, flaring at the foot
            flare = max(0, y - (base - 8)) * 1.2
            hw = 6 + flare
            for x in range(int(bx - hw), int(bx + hw) + 1):
                strand = ((x - bx + 20) // 2 + int(tn(y * 0.06 + (x // 2) * 0.9) * 2)) % 3
                c = (T0, T1, T0)[strand]
                if x > bx + hw - 3:
                    c = T2 if strand else T1
                put(fg, x, y, c)
        for (a, b, up) in ((bx - 20, bx - 3, True), (bx + 3, bx + 20, False)):      # limbs into the crown
            for i in range(b - a):
                t = i / (b - a)
                y = int(round(124 - (1 - t if up else t) * 12))
                rect(fg, a + i, y, a + i + 1, y + 4, T0 if up else T1)
        rr2 = rng(137)
        for rx in (bx - 26, bx - 22, bx - 17, bx - 12, bx + 9, bx + 13, bx + 18):    # aerial roots in bundles
            top = 116 + int(rr2.random() * 6)
            bot = base - 1 if rr2.random() < 0.5 else top + 18 + int(rr2.random() * 22)
            kink = top + 6 + int(rr2.random() * 10)
            dxk = -1 if rr2.random() < 0.5 else 1
            rect(fg, rx, top, rx + 2, min(kink, bot), T1)
            if bot > kink:
                rect(fg, rx + dxk, kink, rx + dxk + 2, bot if bot == base - 1 else bot - 3, T1)
                if bot != base - 1:
                    rect(fg, rx + dxk, bot - 3, rx + dxk + 1, bot, T1)      # tapering tip
            put(fg, rx, top + 3 + int(rr2.random() * 4), T0)
            if bot == base - 1:
                rect(fg, rx - 1, base - 2, rx + 3, base, T1)
        for (cx, cy, rx_, ry) in ((302, 92, 24, 14), (276, 104, 16, 10), (316, 112, 14, 14), (292, 116, 22, 8),
                                  (262, 114, 10, 6), (310, 80, 14, 8), (284, 90, 12, 8)):
            self._crown(fg, cx, cy, rx_, ry, B, rr)

    def _crown(self, img, cx, cy, rx, ry, B, rr):
        n = vnoise(int(cx * 7 + cy))
        for y in range(int(cy - ry - 2), int(cy + ry + 2)):
            for x in range(int(cx - rx - 2), int(cx + rx + 2)):
                if not (0 <= x < W and 0 <= y < H):
                    continue
                dx, dy = (x - cx) / rx, (y - cy) / ry
                ang = math.atan2(dy, dx)
                rad = 1 + 0.16 * math.sin(ang * 5 + cx) + (n(((x // 2) + (y // 2) * 5) * 0.3) - 0.5) * 0.3
                d = math.hypot(dx, dy)
                if d < rad:
                    lv = (dx * 0.6 + dy * 0.8)
                    q = n(((x // 3) * 3 + (y // 2) * 11) * 0.37)
                    k = 0 if lv < -0.35 else 1 if lv < 0.15 else 2 if lv < 0.55 else 3
                    img[y, x] = B[k]
        # leaf clumps: small domes with a lit cap and a shaded foot, inside the crown only
        inv = {c: i for i, c in enumerate(B)}
        dr = rng(int(cx * 13 + cy * 7))
        for _ in range(int(rx * ry / 5)):
            x = int(cx + (dr.random() * 2 - 1) * rx * 0.95)
            y = int(cy + (dr.random() * 2 - 1) * ry * 0.95)
            if not (0 <= x < W and 0 <= y < H) or img[y, x] not in inv:
                continue
            k = inv[int(img[y, x])]
            for j, (a, b, kk) in enumerate(((1, 4, max(0, k - 1)), (0, 5, k), (1, 4, min(3, k + 1)))):
                yy = y + j - 1
                for xx in range(x + a - 2, x + b - 2):
                    if 0 <= xx < W and 0 <= yy < H and img[yy, xx] in inv:
                        img[yy, xx] = B[kk]

    # ---- harbour ------------------------------------------------------------------------------------
    def _water(self, img, fi):
        P, night = self.P, self.night
        Wr = P.ramp('water')
        rows = RAIL + 2 - WL
        for y in range(WL, RAIL + 9):
            t = (y - WL) / rows
            img[y, :] = Wr[0 if t < 0.12 else 1 if t < 0.35 else 2 if t < 0.65 else 3]
        # partial skyline reflection: broken vertical streaks for ~16 rows
        lum = np.array([sum(c) for c in P.cols])
        src_rows = 18
        jit = vnoise(5)
        for k in range(src_rows):
            y = WL + k
            sy = WL - 2 - k * 2
            sh = int(round((jit(k * 0.9 + fi * 0.0) - 0.5) * 2))
            for x in range(W):
                sx = min(W - 1, max(0, (x // 2) * 2 + sh))      # 2-px columns: no 1-px spoke/mast lines
                c = img[sy, sx]
                if k > 3 and jit(x // 2 * 0.7 + k * 0.05) < 0.25 + k * 0.03:
                    continue
                if night:
                    continue
                l = lum[c]
                if l > 560 and k < 14:
                    img[y, x] = Wr[0]
                elif l < 330 and 3 < k < 10:                    # quay-edge rows: no mirrored pier window boxes
                    img[y, x] = Wr[min(4, 2 + (k > 5))]
        if night:     # broken vertical colour streaks under the lit skyline, 2-px wide
            cnt = {}
            sr = rng(611)
            for x2 in range(0, W, 2):
                col = img[WL - 40:WL - 2, x2:x2 + 2].ravel()
                lit = [c for c in col if c in self.litset]
                if len(lit) >= 10:
                    best = max(set(lit), key=lit.count)
                    if best in self.strongset or sr.random() < 0.62:
                        cnt[x2] = best
            for x2, c in cnt.items():
                if x2 % 4:                                  # quiet water between streaks (no square blocks)
                    continue
                ref = P('refl') if c in (P('win'), P('lit')) else c
                strong = c in self.strongset
                y = WL + int(sr.random() * 3)
                ymax = WL + (14 if strong else 7) + int(sr.random() * (14 if strong else 10))
                while y < ymax:
                    seg = 3 + int(sr.random() * 4)                 # streak taller than wide, varying length
                    rect(img, x2, y, x2 + 2, min(ymax, y + seg), ref if (y - WL) < 10 else P('crest'))
                    y += seg + 2 + int(sr.random() * 3)
        # wind lanes of lit crests over a darker trough row (2-row crests, never lone 1-row dashes)
        rr = rng(300)
        lane = vnoise(301)
        for k in range(380):
            f = rr.random() ** 0.7                      # more crests toward the viewer
            y = int(WL + 6 + f * (RAIL - WL - 8))
            x = int(rr.random() * W)
            if lane((x + 2.2 * y) * 0.02) < (0.45 if night else 0.66):   # noon: fewer lanes, larger quiet water
                continue
            if not night and rr.random() < 0.35:
                continue
            ln = 3 + int(rr.random() * 3) + (y - WL) // 8
            if any(self._busy(x + i, y) for i in range(ln)):
                continue
            near = y > WL + 18
            rect(img, x, y, x + ln, y + 1, P('crest') if not near or k % 3 else Wr[1])
            rect(img, x + 1, y + 1, x + ln - 1, y + 2 + (1 if near else 0), Wr[4])
        # one glitter path under the sun / moon
        ox = self.orb[0]
        gr = rng(400 + fi)
        for k in range(26):
            y = int(WL + 3 + (k / 26) * (RAIL - WL - 6))
            sp = 2 + (y - WL) // 6
            x = int(ox + (rr.random() - 0.5) * 2 * sp)
            ln = 2 + int(rr.random() * 3)
            rect(img, x, y, x + ln, y + 2 if k % 3 == 0 else y + 1, P('sun') if not night else P('ifc', 1))

    def _busy(self, x, y):
        return False

    # ---- boats ------------------------------------------------------------------------------------
    def _boats(self, img):
        P, night = self.P, self.night
        F = P.ramp('ferry')
        # Star Ferry (double-ended, green hull, white upper works)
        fx, fy = 40, 166
        rect(img, fx, fy, fx + 32, fy + 3, F[1])                   # double-ended hull, tapering below
        rect(img, fx + 2, fy + 3, fx + 30, fy + 4, F[2])
        rect(img, fx + 3, fy - 4, fx + 29, fy, F[0])
        rect(img, fx + 5, fy - 7, fx + 27, fy - 4, F[1])
        rect(img, fx + 4, fy - 8, fx + 28, fy - 7, F[2])
        for wx in range(fx + 5, fx + 27, 3):
            rect(img, wx, fy - 3, wx + 2, fy - 1, F[2] if not night else P('win'))
            rect(img, wx, fy - 6, wx + 2, fy - 5, F[0] if not night else P('win'))
        rect(img, fx + 14, fy - 11, fx + 18, fy - 8, F[0])        # wheelhouse
        rect(img, fx - 6, fy + 3, fx, fy + 4, P('crest'))         # wake
        rect(img, fx + 32, fy + 3, fx + 40, fy + 4, P('crest'))
        rect(img, fx - 12, fy + 4, fx - 4, fy + 5, P('crest'))
        # a second Star Ferry farther out (smaller), crossing to Central
        dx, dy = 92, 156
        rect(img, dx, dy, dx + 18, dy + 1, F[1])
        rect(img, dx + 1, dy + 1, dx + 17, dy + 2, F[2])
        rect(img, dx + 2, dy - 2, dx + 16, dy, F[0])
        rect(img, dx + 3, dy - 4, dx + 15, dy - 2, F[1])
        for wx in range(dx + 3, dx + 15, 3):
            put(img, wx, dy - 1, F[2] if not night else P('win'))
        rect(img, dx + 18, dy + 1, dx + 24, dy + 2, P('crest'))
        # a container barge entering at the left edge (lighter-type, with its derrick)
        bx0, by = -6, 171
        rect(img, bx0, by, bx0 + 34, by + 3, P('steel', 2))
        rect(img, bx0, by + 2, bx0 + 34, by + 3, P('hull', 1))
        rc = P('red') if not night else P('sail', 1)
        for k, c in enumerate((rc, P('glass', 3), rc, P('green'), P('glass', 2))):
            rect(img, bx0 + 2 + k * 5, by - 3, bx0 + 6 + k * 5, by, c)
        rect(img, bx0 + 27, by - 9, bx0 + 29, by, P('warm', 1) if not night else P('steel', 1))   # derrick
        for i in range(8):
            put(img, bx0 + 28 - i, by - 9 + i // 2, P('warm', 1) if not night else P('steel', 1))
        rect(img, bx0 + 34, by + 2, bx0 + 40, by + 3, P('crest'))
        if night:                                            # masthead and cabin lights
            put(img, bx0 + 27, by - 10, P('litw'))
            rect(img, bx0 + 29, by - 2, bx0 + 31, by - 1, P('win'))
        # a sampan: low wooden hull rising to the stern, arched woven canopy, a standing sculler
        sx, sy = 150, 159
        rect(img, sx, sy, sx + 13, sy + 2, P('hull', 0))
        rect(img, sx, sy - 1, sx + 2, sy, P('hull', 0))                   # raised stern
        rect(img, sx + 1, sy + 1, sx + 13, sy + 2, P('hull', 1))
        rect(img, sx + 4, sy - 3, sx + 10, sy, P('warm', 1) if not night else P('hull', 1))   # canopy
        rect(img, sx + 5, sy - 4, sx + 9, sy - 3, P('warm', 1) if not night else P('hull', 1))
        rect(img, sx + 5, sy - 2, sx + 9, sy, P('hull', 1) if not night else P('win'))        # dark mouth / lamp
        rect(img, sx + 1, sy - 5, sx + 3, sy - 1, P('people', 0))                             # sculler
        rect(img, sx + 13, sy + 1, sx + 19, sy + 2, P('crest'))
        # the red-sailed junk (Aqua Luna / Dukling): high stern, three battened fan sails
        jx, jy = 214, 168
        H0, H1 = P('hull', 0), P('hull', 1)
        for i in range(44):
            sheer = 3 if i < 6 else 2 if i < 12 else 1 if i < 30 else 2 if i < 38 else 4
            rect(img, jx + i, jy - sheer, jx + i + 1, jy + 3, H0)
        rect(img, jx + 2, jy + 1, jx + 42, jy + 3, H1)
        rect(img, jx + 4, jy - 2, jx + 40, jy - 1, P('warm', 0) if not night else P('lit'))
        S0, S1 = P('sail', 0), P('sail', 1)
        for (mx, top, wt, wb) in ((jx + 13, jy - 26, 14, 9), (jx + 27, jy - 33, 17, 11), (jx + 40, jy - 23, 12, 8)):
            # ref-3: the battened fan is widest near the top; the yard rises toward the leech; the foot is narrow
            bot = jy - 3
            hgt = bot - top
            def width(y):
                t = max(0.0, (y - top) / hgt)
                return int(round(wt - (wt - wb) * t ** 1.4))
            for d in range(0, wt + 1):
                ytop = int(round(top - d * 0.3))
                for y in range(ytop, bot):
                    if d < width(y):
                        put(img, mx - d, y, S0)
            for y in range(int(top - wt * 0.3), bot):                # leech edge
                w = width(y)
                if y >= int(round(top - (w - 1) * 0.3)):
                    put(img, mx - w + 1, y, S1)
            for d in range(0, wt):                                   # yard
                put(img, mx - d, int(round(top - d * 0.3)), S1)
            for k, yb in enumerate(range(top + 4, bot - 1, 4)):      # battens, rising toward the leech
                w = width(yb)
                for d in range(0, w):
                    put(img, mx - d, int(round(yb - d * 0.3 * (1 - (yb - top) / hgt))), S1)
            rect(img, mx, top - 4, mx + 1, jy - 2, H1)               # mast
            rect(img, mx + 1, top - 4, mx + 4, top - 2, P('warm', 0) if mx == jx + 27 else S1)   # pennants
        # its reflection: a broken red streak
        rect(img, jx + 1, jy + 3, jx + 43, jy + 5, P('water', 4))       # hull shadow on the water
        for (a, b) in ((jx + 6, jx + 12), (jx + 17, jx + 25), (jx + 31, jx + 36)):
            rect(img, a, jy + 5, b, jy + 7, S1)                          # broken sail reflections
        if night:
            for x in range(jx + 4, jx + 40, 4):
                put(img, x, jy, P('win'))

    def _kites(self, img):
        P = self.P
        KITE = ('##.......##',
                '.###...###.',
                '..#######..',
                '....###....',
                '.....#.....',
                '....#.#....')
        KITE2 = ('...........',
                 '###.....###',
                 '.#########.',
                 '....###....',
                 '.....#.....',
                 '....#.#....')
        for (x, y, s) in ((236, 58, 1), (214, 40, 0), (152, 50, 0), (292, 56, 1), (118, 68, 1)):
            if self.night:
                continue
            c = P('kite2') if y > 70 else P('kite')
            for j, row in enumerate(KITE2 if s else KITE):
                for i, ch in enumerate(row):
                    if ch == '#':
                        put(img, x - 5 + i, y - 2 + j, c)
        # one kite gliding nearer the viewer, drawn larger (wings with fingered tips, forked tail)
        BIG = ('#................#',
               '##..............##',
               '.###..........###.',
               '..#####....#####..',
               '....###########...',
               '.......####.......',
               '........##........',
               '.......#..#.......')
        if not self.night:
            for j, row in enumerate(BIG):
                for i, ch in enumerate(row):
                    if ch == '#':
                        put(img, 70 + i, 58 + j, P('kite'))

    def frame(self, fi):
        P, night = self.P, self.night
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.minimum(self.ridge, H - 1).astype(int), sky=self.skyset)
        mark('stars', img)
        for c in self.clouds:
            blit(img, c['spr'], c['x'], c['y'])
        mark('clouds-back', img)
        m = self.land >= 0
        img[m] = self.land[m]
        if night:
            m = self.lights >= 0
            img[m] = self.lights[m]
        mark('hero', img)
        self.strongset = {P('litw'), P('redlit'), P('ledm'), P('ledc'), P('ledg')}
        self.litset = {P('win'), P('lit')} | self.strongset
        self._water(img, 0)
        mark('water', img)
        self._boats(img)
        mark('boats', img)
        self._kites(img)
        mark('birds', img)
        m = self.fg >= 0
        img[m] = self.fg[m]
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
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
