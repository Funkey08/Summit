"""Cotopaxi (5897 m) from the north shore of Laguna de Limpiopungo (3855 m), looking SSE, dry season (August).

IN PROGRESS (Track B slot 6, pm cycle 8 start). Hand-traced from references/cotopaxi ref-1..ref-4 (the data ridge is
not used for the cone): a symmetric cone with concave flaring flanks and a short flat crater rim, a glacier on the
upper quarter with ragged tongues down the gullies, the red-maroon scoria band under the ice, grey ash slopes with
darker lahar gullies, a dark green shrub-paramo ridge hiding the volcano's foot, a steep scrub hill coming in on the
left, golden ichu paramo, the lagoon as a thin silver-blue strip with rushes, a small timber shelter on the far shore,
two wild horses by the water (ref-5), chuquiragua and lupines on the near bank. Night: moon, stars, the refuge's lit
window high on the north face, the moon's path on the lagoon.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/cotopaxi.py --out <dir> [--loop]
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, vnoise2, Palette, paint_sky, star_field, draw_stars,
                    cloud_sprite, blit, Mountain, draw_birds, despeckle, widen_hairlines,
                    save_still, save_gif, seam_diff, seam_step, check_png, check_frame, mark, export_scene)

PEAK = 'cotopaxi'
FRAME_MS, NF = 90, 72               # 6.5 s loop at 11.1 fps
SX, SY = 160, 44                    # summit (crater rim centre), native px (ref-1: centred)
HZ = 139                            # eye level = the lagoon (summit 13 deg above it: ~97 art px)
LAKE0, LAKE1 = 135, 149             # the lagoon (rows; lead pm9: deeper so the mirror reads)
TONGUES = [(126, 6, 5), (139, 5, 8), (151, 7, 4), (166, 6, 9), (180, 5, 5), (193, 7, 7)]   # (x, half-width, depth)

PAL = {
    'noon': dict(
        sky=['#2f63b8', '#3b71c2', '#4a80cb', '#5b8fd3', '#70a0da', '#8ab3e0'],     # deep high-altitude blue
        sun='#fffbea', cloud=['#ffffff', '#e4eaf1', '#c3cfdc', '#9fb0c4'],
        snow=['#f8f9fb', '#dde5ef', '#b9c7da', '#93a6c0'],
        scoria=['#a7737a', '#8c5c66', '#734b58', '#5b3d4b'],                         # red-maroon band (ref-1..4)
        ash=['#a49c9a', '#8d8689', '#787379', '#625f68'],                            # grey ash apron
        ridge=['#53664a', '#43573f', '#354834', '#28392a'],                          # dense shrub paramo ridge
        far=['#bfae72', '#a99a62'],                                                  # far golden paramo flat
        paramo=['#cbb26a', '#b09852', '#8f8044', '#6e6a3a', '#505532'],              # ichu, near bank
        water=['#c9dbec', '#a6c3df', '#7fa2c6', '#5f84aa', '#4b6a8a', '#3a5370'],
        wood=['#8a6a48', '#5a4532'], roof=['#6b4c36'],
        horse=['#8a5634', '#6a3f26', '#3a2418'],
        shrub=['#4e5a36', '#3a4529'], flower=['#e88a2a'], lupin=['#9285dc', '#6c5cba'],
        bird='#2b3446', star='#ffffff', star2='#ffffff', lamp='#5f6676', glint='#ffffff',
    ),
    'night': dict(
        sky=['#04070f', '#080e1e', '#0d162e', '#132040', '#1a2a50', '#24365f'],
        sun='#f1edd8', cloud=['#6c7ba3', '#55638c', '#404d75', '#2e395b'],
        snow=['#c9d5f0', '#a1afd6', '#7987b5', '#5a6795'],
        scoria=['#4a3d5c', '#3e3350', '#332a44', '#282138'],
        ash=['#3f4560', '#353b54', '#2c3147', '#23283b'],
        ridge=['#1c2430', '#171e28', '#121820', '#0d1218'],
        far=['#2f3440', '#282c37'],
        paramo=['#33333c', '#2a2b33', '#22232a', '#1b1c22', '#141519'],
        water=['#5d6c96', '#465580', '#36446a', '#2a3656', '#1f2944', '#161e33'],
        wood=['#2a2a30', '#1c1c22'], roof=['#24222a'],
        horse=['#2a2228', '#1e181d', '#120e12'],
        shrub=['#1d2220', '#151917'], flower=['#3a3030'], lupin=['#34324c', '#2c2a40'],
        bird='#9aa6c8', star='#fff8e6', star2='#9aa6c8', lamp='#ffcf6e', glint='#f1edd8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def cone_top():
    """The cone's skyline, traced from ref-1: a short, slightly ragged flat rim (+-5 px), then concave flanks that
    flare out to both frame edges (steep near the top, gentle at the foot), the east (right) flank a little longer."""
    top = np.zeros(W)
    nz = vnoise(7)
    for x in range(W):
        dx = x - SX
        d = max(0.0, abs(dx) - 5.0)
        L = 148.0 if dx < 0 else 170.0
        t = min(1.0, d / L)
        top[x] = SY + 80.0 * (1 - (1 - t) ** 1.55) + (nz(x * 0.15) - 0.5) * 1.2 * min(1.0, d / 20.0)
        if abs(dx) <= 5:
            top[x] = SY + (0.6 if dx in (-3, 2) else 0.0) + (1.0 if abs(dx) == 5 else 0.0)
    return top


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'snow', 'cloud'}, {'ash', 'scoria'}, {'ridge', 'shrub'}])
        self.M = M = Mountain(PEAK)
        top = cone_top()
        self.top = top
        M.ridges[M.peak_layer] = top                    # stars and the exporter read the hero skyline
        self.sky = layer()
        paint_sky(P, self.sky, HZ - 20, calm=150)
        self.orb = (44, 26, 5.2) if night else None
        if night:
            cx, cy, rr = self.orb
            for y in range(int(cy - rr) - 1, int(cy + rr) + 2):
                for x in range(int(cx - rr) - 1, int(cx + rr) + 2):
                    if math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= rr:
                        self.sky[y, x] = P('sun')
        self.skyset = set(P.ramp('sky'))
        # small fair-weather cumulus high in the sky (ref-1, ref-3), upper right kept calm for the title
        r = rng(19)
        for (cxx, cyy, cw, chh) in ((52, 46, 24, 8), (96, 30, 14, 6)):
            blit(self.sky, self.bellied(cloud_sprite(P, r, cw, chh), cxx), cxx, cyy)
        self.land = layer()
        self.paint_cone()
        self.paint_ground()
        self.clouds = []
        # the cumulus belt at the base of the ice on the east flank (ref-1..4), and a small steam puff at the rim
        for (cxx, cyy, cw, chh) in ((178, 60, 46, 14), (214, 70, 30, 9), (238, 74, 56, 13),
                                    (164, 36, 12, 6)):
            self.clouds.append((self.bellied(cloud_sprite(P, r, cw, chh), cxx), cxx, cyy))
        self.stars = [s for s in star_field(5897, 120, 110) if math.hypot(s[0] - 44, s[1] - 26) > 8]
        self.fg = layer()
        self.paint_bank()

    def bellied(self, spr, seed):
        """Lift the cloud's flat base into a bellied, shaded underside (no ruled base)."""
        cd = self.P.ramp('cloud')
        h_, w_ = spr.shape
        for x in range(w_):
            u = (x + 0.5) / w_ * 2 - 1
            lift = int(round(2.0 * abs(u) ** 2 + 0.7 * math.sin(x * 0.8 + seed)))
            col = np.nonzero(spr[:, x] >= 0)[0]
            if not len(col):
                continue
            bot = col[-1] - max(0, lift)
            spr[bot + 1:, x] = -1
            if bot >= col[0] + 2:
                spr[bot, x] = cd[2]
        return spr

    def paint_cone(self):
        P, img, top = self.P, self.land, self.top
        sn, sc, ash = P.ramp('snow'), P.ramp('scoria'), P.ramp('ash')
        n2 = vnoise2(31)
        n1 = vnoise(32)
        # gullies on the north face: fall lines fanning from the rim, x quantized to 2 px (no 1-px combing)
        # lead pm9: thin dark wandering gullies read as doodles -> a few BROAD ribs/channels on the fall line
        gul = [(-0.40, 1.0, 22, 0.10), (-0.10, 0.9, 14, 0.085),
               (0.20, 1.0, 26, 0.10), (0.47, 0.85, 16, 0.09)]   # none along the skyline
        for x in range(W):
            t0 = int(math.ceil(top[x]))
            for y in range(t0, 128):
                dy = y - SY
                xq = (x // 2) * 2
                ang = (xq - SX) / max(6.0, dy * 1.9)       # fan coordinate (constant along a fall line)
                g, glen, gside = 0.0, 0, 0.0
                for (a, s, ln, gw) in gul:
                    a2 = a + 0.008 * math.sin(dy * 0.07 + a * 9)          # straight fall lines, barely wandering
                    gv = s * max(0.0, 1 - abs(ang - a2) / gw)
                    if gv > g:
                        g, glen, gside = gv, ln, ang - a2
                # ice: the upper quarter, edge level-ish (an elevation contour on the face), tongues down gullies
                ice_edge = 66 + 3.0 * (n1(x * 0.09) - 0.5) + 5.0 * (n1(x * 0.035 + 50) - 0.5)
                ice0 = ice_edge
                for (tx, tw, td) in TONGUES:                       # broad ice tongues down the main gullies
                    u = (x - tx) / tw
                    if abs(u) < 1:
                        ice_edge += td * (0.5 + 0.5 * math.cos(math.pi * u))
                scor_edge = max(ice_edge + 6, ice0 + 15 + 0.35 * (ice_edge - ice0)) + 6.0 * (n2(xq / 9.0 + 5, 7.0) - 0.5) + 4.0 * g
                lit = x < SX + dy * 0.26 - 2 + 4.0 * (n2(xq / 5.0, y / 7.0) - 0.5)
                mth = (9.0 + 4.0 * (n2(xq / 6.0 + 40, 3.0) - 0.5)) * max(0.0, 1 - (SX - x) / 62.0) ** 0.8
                mantle = x < SX - 4 and mth >= 3.0 and y < top[x] + mth   # pm10: ref-1 snow down the west ridge (no 1-px tail)
                if y < ice_edge or mantle:
                    k = 0 if lit else 1
                    if not lit and n2(xq / 7.0 + 2, y / 4.0) > 0.6:
                        k = 2                                     # pale-blue crevasse/shade bands
                    img[y, x] = sn[k]
                elif y < scor_edge:
                    k = (0 if lit else 2) + (1 if g > 0.45 else 0)
                    img[y, x] = sc[k]
                else:
                    v = 0.5 + 0.5 * (n2(xq / 11.0 + 9, y / 12.0) - 0.5)   # pm10: patches along the fall line (no rungs)
                    k = (0 if v < 0.7 else 1) if lit else (2 if v < 0.72 else 3)   # lit west flank, shaded east flank (lead pm8)
                    if g > 0.35 and gside > 0:
                        k = min(3, k + 1)                         # broad channel: its shaded east half one step down
                    elif g > 0.35 and gside <= 0 and lit:
                        k = 0                                     # the rib's sunlit west side
                    img[y, x] = ash[k]
        despeckle(img, mask=img >= 0, passes=2)
        widen_hairlines(img, img >= 0)
        # no 1-row streaks on the ash apron (a pixel unlike both its upper and lower neighbour, those two equal)
        for y in range(1, 127):
            row, up, dn = img[y], img[y - 1], img[y + 1]
            hit = (row >= 0) & (up >= 0) & (up == dn) & (row != up)
            img[y, hit] = up[hit]
        # the dark crater rim at the apex (ref-1, ref-3): bare rock lips on the flat top, ice between them
        for x in range(SX - 6, SX + 7):
            t = int(math.ceil(top[x]))
            if abs(x - SX) >= 2 or x in (SX - 1,):
                img[t, x] = sc[3] if x > SX else sc[2]
            if abs(x - SX) >= 4:
                img[t + 1, x] = sc[3] if x > SX else sc[2]

    def paint_ground(self):
        P, img = self.P, self.land
        rd, far, pa = P.ramp('ridge'), P.ramp('far'), P.ramp('paramo')
        n2 = vnoise2(41)
        n1 = vnoise(42)
        # the dark shrub-paramo ridge across the foot (hides the volcano's base) and the steep scrub hill on the left
        rt = np.zeros(W, dtype=int)
        for x in range(W):
            ridge = 121 + 3.0 * (n1(x * 0.03) - 0.5) + 1.5 * math.sin(x * 0.045 + 1.0)
            if x > 180:                                       # ref-1: the shrub ridge swells into a long hill (east)
                u = (x - 180) / 140.0
                ridge -= 7.0 * math.sin(math.pi * min(1.0, u * 0.8)) ** 1.3
            if x < 70:
                u = x / 70.0
                ridge = min(ridge, 92 + 29 * u ** 1.6 + 2.0 * (n1(x * 0.2 + 30) - 0.5))
            rt[x] = int(round(ridge))
            for y in range(rt[x], LAKE0 + 2):
                xq = (x // 2) * 2
                v = n2(xq / 7.0, y / 3.0)
                d = y - rt[x]
                k = 0 if (d < 2 and x > 60) else (1 if v < 0.5 else 2) if d < 9 else 2 if v < 0.6 else 3
                if x < 70 and xq < 70 - (y - 92) * 0.6:
                    vv = v + 0.025 * (y - rt[x]) - 0.2                   # pm10: lit crest, darker toward its foot
                    k = 0 if vv < 0.3 else 1 if vv < 0.55 else 2 if vv < 0.8 else 3   # the scrub hill's shaggy face
                img[y, x] = rd[k]
        self.ridge_top = rt
        # far golden flat between the ridge and the water (lighter than the near bank: farther)
        for x in range(W):
            fy = 129 + int(round(1.5 * (n1(x * 0.05 + 70) - 0.5))) + (int((70 - x) * 0.05) if x < 70 else 0)
            fy += int(round(6 * max(0.0, n1(x * 0.04 + 90) - 0.55) / 0.45))   # pm10: shrub spurs reach the shore
            for y in range(fy, LAKE0 + 2):
                img[y, x] = far[0] if (n2(x / 9.0 + 3, (y // 2) * 0.8) > 0.55) else far[1]
        # a small open timber shelter with a pyramidal roof on the far shore (ref-2, ref-6): ~8 m wide at ~400 m
        wd, rf = P.ramp('wood'), P('roof')
        sx0, gy = 70, LAKE0 - 1
        for i, (x0, x1) in enumerate(((sx0 + 3, sx0 + 5), (sx0 + 1, sx0 + 7), (sx0 - 1, sx0 + 9))):
            for x in range(x0, x1 + 1):
                img[gy - 6 + i, x] = wd[0] if x <= (x0 + x1) // 2 else rf    # lit west slope, shaded east
        for x in (sx0, sx0 + 8):
            for y in (gy - 3, gy - 2, gy - 1, gy):
                img[y, x] = wd[1]

    def paint_bank(self):
        """Lagoon rows are left transparent here (painted per frame from the mirror); the near paramo bank."""
        P, fg = self.P, self.fg
        pa, sh, hr = P.ramp('paramo'), P.ramp('shrub'), P.ramp('horse')
        n2 = vnoise2(51)
        n1 = vnoise(52)
        # the lake's ragged near shore and ends: thin strip, grass on both sides, rush clumps in it
        self.lake = np.zeros((H, W), dtype=bool)
        for x in range(W):
            a = LAKE0 + (1 if n1(x * 0.11) > 0.6 else 0)
            b = LAKE1 + int(round(2 * (n1(x * 0.07 + 40) - 0.5)))
            if x < 18 + 3 * (n1(x * 0.5) > 0.5) or x > 296:
                continue
            tip = min(x - 18, 296 - x)                      # tapered, ragged ends (no vertical cut)
            if tip < 30:                                    # lens-shaped ends (a deep strip cut square reads as a box)
                sh_ = ((30 - tip) / 30.0) ** 1.6
                a = max(a, LAKE0 + int(round(sh_ * 3)))
                b = min(b, LAKE1 - int(round(sh_ * 12)))
            for y in range(a, b):
                self.lake[y, x] = True
        rr = rng(61)
        for (cx, w) in ((22, 11), (38, 4), (116, 7), (125, 3), (192, 13), (259, 5), (278, 10)):   # rush beds
            for x in range(cx, cx + w):
                h = 1 + int(round(2.4 * math.sin(math.pi * (x - cx + 0.5) / w) ** 0.7 * (0.7 + 0.5 * rr.random())))
                for y in range(LAKE1 - h - 1, LAKE1 + 1):
                    if 0 <= x < W:
                        self.lake[y, x] = False
                        fg[y, x] = pa[3] if ((x - cx) // 2) % 2 else pa[4]
        # the near paramo: golden ichu with olive wet patches (2-D noise, ref-4), values darkening toward us
        for x in range(W):
            xq = (x // 2) * 2
            for y in range(LAKE0, H):
                if self.lake[y, x] or fg[y, x] >= 0:
                    continue
                if y < LAKE1 + 2 and not any(self.lake[yy, x] for yy in range(LAKE0, y)):
                    pass
                d = (y - LAKE1) / 64.0
                big = n2(xq / 52.0 + 3.0, y / 13.0)                       # lead pm9: a few broad tone areas
                small = n2(xq / 15.0 + 0.04 * y, (y // 2) * 2 / 4.6)        # tussock drifts at their edges
                v = 0.8 * big + 0.2 * small + 0.1 + 0.85 * d - 0.15
                k = 0 if v < 0.45 else 1 if v < 0.78 else 2 if v < 1.05 else 3
                fg[y, x] = pa[min(4, k)]
        # a meandering stream across the wet paramo toward the lagoon (ref-4), 2-3 px wide, widening near us
        self.stream = []
        for y in range(LAKE1 + 2, H):
            t = (y - LAKE1) / float(H - LAKE1)
            xc = 96 - 50 * t + 9 * math.sin(t * 7.0)
            w = 2 if t < 0.3 else 3 if t < 0.7 else 4
            for dx in range(w):
                self.stream.append((y, int(round(xc)) + dx))
        # wild horses grazing at ~30 m (notes: ~11 art px tall, ~17 long), one head down, one looking up (ref-5)
        self.horse(fg, 206, 161, 1, grazing=True)
        self.horse(fg, 232, 159, -1, grazing=False)
        # chuquiragua and lupines in drifts (lead pm8: no even stamp scatter): a shrub group on the near right, a pair
        # far left, a small pair mid-bank; lupine drifts in front of the horses and along the stream's east bank
        for (cx, base, ht) in ((22, 171, 7), (33, 174, 5), (130, 163, 5), (139, 165, 4),
                               (262, 177, 7), (274, 182, 9), (287, 179, 6)):
            self.chuqui(fg, cx, base, ht, rr)
        lur, sh0 = P.ramp('lupin'), sh[1]
        for (cx, base) in ((186, 172), (194, 175), (202, 173), (210, 177), (198, 180), (219, 175),
                           (64, 186), (72, 190), (80, 188), (70, 196), (88, 193)):
            near = (base - 160) / 40.0
            n_ = 2 + int(rr.random() * 3)
            for j in range(n_):                                 # tapering racemes (not sticks): 3 px low, 2 up
                x = cx + j * 4 + int(rr.random() * 2) * 2
                b = base + int(rr.random() * 3) - 1
                hgt = int(4 + 4 * near + rr.random() * 3)
                for (dx, dy, c) in ((-1, 0, sh0), (0, 0, sh0), (1, 0, sh0), (2, 0, sh0), (3, 0, sh0),
                                    (-1, -1, sh[0]), (0, -1, sh[0]), (2, -1, sh0), (3, -1, sh0)):
                    if 0 <= x + dx < W and b + dy < H:          # a small palmate leaf tuft at the foot
                        fg[b + dy, x + dx] = c
                for y in range(b - hgt, b - 1):
                    t = (b - 1 - y) / float(hgt)
                    wd = 3 if t < 0.55 else 2
                    for dx in range(wd):
                        if 0 <= x + dx < W and y < H:
                            fg[y, x + dx] = lur[0] if dx == 0 else lur[1]
        # near ichu tussocks at the frame foot: a dark mound with fans of 2-px blades (varied sizes)
        for (cx, base, ht) in ((122, 189, 8), (133, 191, 10), (8, 205, 24), (90, 206, 14), (156, 207, 11), (236, 205, 17),
                               (312, 204, 26)):
            hw, hh = int(ht * 0.55), int(ht * 0.35)
            for x in range(cx - hw, cx + hw + 1):
                u = (x - cx) / float(hw)
                h = int(round(hh * max(0.0, 1 - u * u) ** 0.5))
                for y in range(base - h, min(H, base + 1)):
                    if 0 <= x < W:
                        fg[y, x] = pa[3] if y < base - h + 2 else pa[4]
            self.tussock(fg, cx, base - hh + 1, ht, rr)

    HORSE_UP = ["..........DB....",
                "..........DBB...",
                ".........DBBBBB.",
                "........DBB..BB.",
                ".......DBB......",
                ".LLLLLLLBB......",
                "DBBBBBBBBBB.....",
                "DBBBBBBBBBB.....",
                "D.BBBBBBBB......",
                "D.BB.....BB.....",
                "..BB.....BB.....",
                "..DD.....DD....."]
    HORSE_GRAZE = [".LLLLLLLLL......",
                   "DBBBBBBBBBBL....",
                   "DBBBBBBBBBBBB...",
                   "DBBBBBBBBB.DBB..",
                   "D.BB.....BB.DBB.",
                   "..BB.....BB..BBB",
                   "..DD.....DD....."]

    def horse(self, img, x0, base, face, grazing):
        """A feral criollo horse from a hand-drawn sprite (ref-5: bay brown, dark mane, tail and hooves):
        ~11 art px tall at ~30 m (notes), legs in 2-px pairs (no 1-px sticks)."""
        hr = self.P.ramp('horse')
        rows = self.HORSE_GRAZE if grazing else self.HORSE_UP
        cmap = {'L': hr[0], 'B': hr[1], 'D': hr[2]}
        h_, w_ = len(rows), len(rows[0])
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == '.':
                    continue
                x = x0 - w_ // 2 + (i if face > 0 else w_ - 1 - i)
                y = base - h_ + 1 + j
                if 0 <= x < W and 0 <= y < H:
                    img[y, x] = cmap[ch]

    def chuqui(self, img, cx, base, ht, r):
        sh, fl = self.P.ramp('shrub'), self.P('flower')
        hw = max(3, int(ht * 0.7))
        for x in range(cx - hw, cx + hw + 1):
            u = (x - cx) / float(hw)
            h = int(round(ht * (1 - u * u) ** 0.6 * (0.85 + 0.3 * r.random())))
            for y in range(base - h, base + 1):
                if 0 <= x < W and 0 <= y < H:
                    img[y, x] = sh[0] if (u < 0 and y < base - h + 3) else sh[1]
        for k in range(max(2, ht // 3)):                     # orange flower heads at the branch tips, 2x2
            fx = cx - hw + 1 + int(r.random() * (2 * hw - 2))
            u = (fx - cx) / float(hw)
            fy = base - int(round(ht * (1 - u * u) ** 0.6 * 0.8)) - 1
            for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1)):
                if 0 <= fx + dx < W and 0 <= fy + dy < H:
                    img[fy + dy, fx + dx] = fl

    def tussock(self, img, cx, base, ht, r):
        pa = self.P.ramp('paramo')
        nb = 9 + ht // 2                                   # a dense fountain of blades (ichu bunchgrass)
        for b in range(nb):
            c = b - (nb - 1) / 2.0
            ln = int(ht * (0.7 + 0.3 * r.random()) - abs(c) * 0.5)
            tilt = c * 0.2 + 0.12 + (r.random() - 0.5) * 0.15
            back = b % 2 == 0                               # back blades a tone darker, front blades lighter
            px = None
            for s in range(ln):
                t = s / float(max(1, ln))
                y = base - s
                x = int(round(cx + c * 0.9 + tilt * s * (0.5 + t)))
                if back:
                    col = pa[1] if t > 0.6 else pa[2] if t > 0.3 else pa[4]
                else:
                    col = pa[0] if t > 0.55 else pa[1] if t > 0.3 else pa[3]
                x0_, x1_ = (x, x) if px is None else (min(px, x), max(px, x))   # a continuous blade, no dashes
                px = x
                for xx in range(x0_, x1_ + 2):
                    if 0 <= xx < W and 0 <= y < H:
                        img[y, xx] = col

    def water(self, img, fi):
        """The lagoon: whole-pixel mirror of the far shore/ridge squeezed 3x about the far shore line, each source
        colour mapped to a water tone by value (one palette, no alpha); a few drifting bright ripples."""
        P = self.P
        wa = P.ramp('water')
        cols = P.cols
        lum = [0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2] for c in cols]
        wl = [lum[i] for i in wa]
        lsky = lum[P.ramp('sky')[4]]
        ys, xs = np.nonzero(self.lake)
        src = img.copy()
        # the cone's mirror (calm morning air, ref-1/ref-3): the strip is seen at a grazing angle, so each water row
        # averages a 13-row band of the scene above the far shore: ridge at the far edge, the dark ash, then the ice
        # cap as a pale wedge near our shore, centred under the summit (lead pm8: the lagoon showed no cone)
        lsrc = np.array(lum)[src]
        if not hasattr(self, 'mirror_map'):
            self.mirror_map = {}
            for nm in ('snow', 'scoria', 'ash', 'ridge', 'far'):
                rp = P.ramp(nm)
                for i, c in enumerate(rp):
                    self.mirror_map[int(c)] = int(rp[min(len(rp) - 1, i + 1)])
        S = 6
        for y, x in zip(ys, xs):
            d = y - LAKE0
            s1 = LAKE0 - 1 - (d // 2) * 2 * S               # 2-row bands (no 1-px hairline rows)
            s0 = max(0, s1 - 2 * S + 1)
            mix = 0.12 + 0.05 * (d // 2)                    # a little sky sheen, more toward us
            v = (1 - mix) * float(lsrc[s0:s1 + 1, x].mean()) + mix * lsky
            band = src[s0:s1 + 1, max(0, x - 4):x + 5].ravel()   # pm10: a 9-px window (no dash flicker)
            vals, cnt = np.unique(band, return_counts=True)
            if d < 2:                                        # the far shore's mirror: one steady dark ridge line
                rset = set(int(c) for c in self.P.ramp('ridge'))
                cnt = np.array([c * 3 if int(v_) in rset else c for v_, c in zip(vals, cnt)])
            mc = int(vals[np.argmax(cnt)])
            if mc in self.mirror_map:                        # land/ice: its own colour a shade deeper (a mirror)
                img[y, x] = self.mirror_map[mc]
                continue
            k = int(np.argmin([abs(v - w) for w in wl]))
            img[y, x] = wa[min(len(wa) - 1, max(0, k))]
        # ripples: short light dashes drifting one whole pixel per 6 frames, periodic in the loop (72 / 6 = 12 px)
        rr = rng(77)
        for k in range(14):
            x0 = int(rr.random() * W)
            y0 = LAKE0 + 1 + int(rr.random() * (LAKE1 - LAKE0 - 1))
            ln = 3 + int(rr.random() * 3)
            x0 = x0 + ((fi // 18 + k) % 2)                  # ripples shimmer in place: period 36 frames (72 = 2x)
            if (fi // 12 + k) % 3 == 0:                      # each ripple dark for a third of its cycle (72 = 6x12)
                continue
            for dx in range(ln):
                xx = (x0 + dx) % W
                if self.lake[y0, xx]:
                    img[y0, xx] = wa[0] if not self.night else wa[1]
        if False:                          # moon path: dropped (a 6-row strip turns it into a white blob)
            mx = int(self.orb[0])
            for y in range(LAKE0, LAKE1 + 2):
                hw = 1 + (y - LAKE0) // 3
                for x in range(mx - hw, mx + hw + 1):
                    if 0 <= x < W and self.lake[y, x]:
                        img[y, x] = wa[0] if abs(x - mx) < hw or (x + y + fi // 12) % 3 else wa[1]

    def frame(self, fi):
        P, night = self.P, self.night
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.minimum(self.top, H - 1).astype(int), sky=self.skyset)
        mark('stars', img)
        stamp(img, self.land)
        mark('hero', img)
        for (spr, x, y) in self.clouds:
            blit(img, spr, x, y)
        mark('cloud-flank', img)
        if night:                                     # Refugio Jose Rivas (4864 m) on the north face: a lit window
            for (x, y) in ((161, 92), (162, 92)):
                img[y, x] = P('lamp')
        mark('refuge', img)
        if not night:
            draw_birds(img, P('bird'), fi, NF, 58, ymax=110)
        mark('birds', img)
        self.water(img, fi)
        mark('water', img)
        stamp(img, self.fg)
        wa = P.ramp('water')
        for (y, x) in self.stream:
            if 0 <= x < W:
                img[y, x] = wa[2]
        mark('foreground', img)
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--loop', action='store_true')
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
        if a.loop:
            frames = [sc.frame(fi) for fi in range(NF)]
            stats[tod]['seam_pixels'] = seam_diff(frames, sc.frame(NF))
            stats[tod]['seam_step'] = seam_step(frames)
            save_gif(sc.P, frames, os.path.join(a.out, f'b-pixel-{PEAK}{"" if tod == "noon" else "-night"}-loop.gif'),
                     frame_ms=FRAME_MS)
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
