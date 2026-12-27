"""Hallasan (1947 m) from the rim of Sangumburi crater, eastern Jeju, 20 October (the app's climb date).

IN PROGRESS (Track B slot 6, cycle 5 start): built from pixlib/_template.py with the shield flattened (the data's
1.57x vertical stretch taken out to ~1.1x), autumn colours, no snow, olive Sasa dome with a grey trachyte crest,
a flank cloud belt at ~1400 m, two oreum domes and a cedar windbreak on the mid-slope plain, one ranch shed, and
silver grass plumes in the foreground (references/hallasan/notes.md, ref-1..ref-4).

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/hallasan.py --out <dir> [--loop]
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, Palette, paint_sky, paint_orb, star_field, draw_stars,
                    cloud_sprite, blit, Mountain, paint_hero, paint_band, tree, house, draw_birds,
                    save_still, save_gif, seam_diff, seam_step, check_png, check_frame, mark, export_scene, vnoise2,
                    widen_hairlines, despeckle)
from pixlib.features import cloud_masses, paint_masses  # noqa: E402

PEAK = 'hallasan'
FRAME_MS, NF = 90, 72               # 6.5 s loop at 11.1 fps
SUMMIT_FRAC = 0.58                  # notes: the summit sits slightly right of centre
FLAT = 0.78                         # vertical squeeze about the horizon: 1.57x data stretch -> ~1.1x (notes)
ZOOM = 1.40                         # poster enlargement of the shield about its foot (one factor in x and y)
LIGHT = 'left'                      # noon sun in the south: the left (south-facing) flank a little brighter
BASE_ELEV = 600                     # the shield's foot at the horizon row (the mid-slope plain)
GULLIES = [(-1.05, 0.06), (-0.72, 0.05), (-0.45, 0.07), (-0.18, 0.045), (0.12, 0.06), (0.4, 0.05),
           (0.7, 0.07), (1.0, 0.05)]                  # broad forested gullies down the shield (fan coordinate)

PAL = {
    'noon': dict(
        sky=['#4f7fc0', '#5d8cc8', '#6e9bcf', '#82aad5', '#97b9da', '#aec8de'],     # hazy autumn blue
        sun='#fffbea', cloud=['#f6f7f4', '#dde3e6', '#bcc6cf', '#9aa8b6'],
        rock=['#a9acb4', '#959aa5', '#838a98', '#737b8c'],                           # trachyte crest, 17 km haze
        sasa=['#bbb69a', '#a8a68b', '#959680', '#848875'],                           # grey-olive Sasa in haze
        forest=['#6f7d68', '#5c6a5a', '#4b584d', '#3c4741'],                         # nearer gotjawal / woods
        haze=['#9aa596', '#829385', '#6c8176', '#5c7067'],                           # the shield's forest, green-grey
        hill=['#a09a62', '#878452', '#6d6c45', '#555739'],                           # pasture / straw plain
        oreum=['#8f9058', '#767949', '#5e623d', '#484d33'],
        cedar=['#3f4f3c', '#334234', '#28352b'],
        roof=['#4f7fa6', '#3b6488'], wall=['#d8d2c2', '#8f8a86'], basalt=['#34363a'],
        win='#5f6676', lamp='#5f6676',
        grass=['#ece8dc', '#d2cab4', '#a99d7c', '#7d6f52'],                          # silver grass plumes/stalks
        rim=['#9c8f5e', '#857a4c', '#6b613f', '#524a33'],                            # the crater rim turf
        bird='#2b3446', star='#ffffff', star2='#ffffff',
    ),
    'night': dict(
        sky=['#05080f', '#09101e', '#0e172d', '#14203c', '#1b294b', '#243459'],
        sun='#f1edd8', cloud=['#5d6a8c', '#4b5677', '#3b4563', '#2d354e'],
        rock=['#4a5070', '#3e4462', '#333852', '#282c42'],
        sasa=['#3d4560', '#343b53', '#2b3146', '#22273a'],
        forest=['#1f2532', '#1a1f2a', '#151922', '#10131a'],
        glow=['#5a4e5e'],                                    # Jeju City / Seogwipo light on the cloud belt's base
        haze=['#2f3d62', '#283558', '#202c4c', '#1a2542'],
        hill=['#262c36', '#20252e', '#1a1e26', '#14181f'],
        oreum=['#2a303b', '#232832', '#1c2029', '#161920'],
        cedar=['#14181d', '#101317', '#0c0f12'],
        roof=['#1b2236', '#10141f'], wall=['#3a3f52', '#23283a'], basalt=['#0f1116'],
        win='#ffcf6e', lamp='#ffaf52',
        grass=['#3c4155', '#323648', '#2a2e3d', '#202330'],                          # darker than the mountain
        rim=['#2d2f36', '#24262c', '#1c1e23', '#15161a'],
        bird='#9aa6c8', star='#fff8e6', star2='#9aa6c8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def flatten(M):
    """Take the data's vertical stretch out of every ridge, the summit and the trail (about the horizon); then give
    the summit its flat Baengnokdam crest (~550 m wide: ~18 art px at 17 km), level with small rugged steps."""
    hz = M.horizon_y
    M.ridges = [hz - (hz - r) * FLAT for r in M.ridges]
    M.sy = hz - (hz - M.sy) * FLAT
    M.trail = [(x, hz - (hz - y) * FLAT, v, p) for (x, y, v, p) in M.trail]
    hero = M.ridges[M.peak_layer]
    sx = int(M.sx)
    # poster scale (the mountain is the focus): enlarge the shield by one factor in x and y about the point on
    # the horizon under the summit, which keeps its true low-angle shape (only the hero and the layers behind it)
    xs = np.arange(W, dtype=float)
    for i in range(M.peak_layer + 1):
        r_ = np.asarray(M.ridges[i], dtype=float)
        src = np.interp(M.sx + (xs - M.sx) / ZOOM, xs, r_)
        M.ridges[i] = hz - (hz - src) * ZOOM
    M.sy = hz - (hz - M.sy) * ZOOM
    hero = M.ridges[M.peak_layer]
    # the summit dome: the last ~300 m steepen out of the long shoulders (ref-2: a flat-topped knob on the whale
    # back); a cosine lift over +-34 px, more on the east (right) side where the knob ends in a steeper drop
    for x in range(max(0, sx - 46), min(W, sx + 40)):
        u = (x - sx) / (46.0 if x < sx else 40.0)
        hero[x] -= 3.2 * (0.5 + 0.5 * math.cos(math.pi * min(1.0, abs(u)))) ** 1.4
    # the rock crown: a level, rugged crest ~22 px wide with a stepped west wall and a small east cliff
    prof = {-12: 3.2, -11: 2.4, -10: 1.6, -9: 1.5, -8: 0.6, -3: 0.0, 2: -0.3, 6: 0.4, 8: 0.6, 9: 1.8, 10: 2.9}
    keys = sorted(prof)
    for x in range(max(0, sx - 16), min(W, sx + 15)):
        d = x - sx
        if d < keys[0] or d > keys[-1]:
            continue
        k1 = max(k for k in keys if k <= d)
        k2 = min(k for k in keys if k >= d)
        v = prof[k1] if k1 == k2 else prof[k1] + (prof[k2] - prof[k1]) * (d - k1) / (k2 - k1)
        crest = M.sy - 4.2 + v + (0.6 if d in (-5, 3) else 0.0)
        hero[x] = min(hero[x], crest)
    M.sy = float(hero[max(0, sx - 6):sx + 6].min())


class Scene:
    def reshade_hero(self, mask):
        """Replace paint_hero's radial gully shading (it makes any mountain read as a cone) with the shield's
        broad shading (notes fault 2): a soft left-to-right falloff over the dome, low-frequency 2-D patches of
        forest stands, and each zone kept in its own ramp. 2-px quantized x so no 1-px streaks."""
        P, img, M = self.P, self.land, self.M
        zones = [P.ramp(z) for z in ('rock', 'sasa', 'haze')]
        g = rng(41).random((40, 40))

        def n2(x, y):
            xi, yi = int(x) % 39, int(y) % 39
            sx, sy = x - int(x), y - int(y)
            sx, sy = sx * sx * (3 - 2 * sx), sy * sy * (3 - 2 * sy)
            a = g[yi, xi] + (g[yi, xi + 1] - g[yi, xi]) * sx
            b = g[yi + 1, xi] + (g[yi + 1, xi + 1] - g[yi + 1, xi]) * sx
            return a + (b - a) * sy

        ys, xs = np.nonzero(mask)
        for y, x in zip(ys, xs):
            # zone by elevation (not by the colour paint_hero left: after the palette merge some colours belong
            # to no ramp and kept their radial streaks), the Sasa line ragged by +-80 m
            e = M.elev_at_y(y + 0.5, BASE_ELEV) + 160 * (n2(x / 5.0 + 29, y / 2.0 + 7) - 0.5)
            zi = 1 if e >= 1400 else 2                      # rock only on the drawn crown (no stray flecks)
            ramp = zones[zi]
            xq = (x // 2) * 2
            if zi == 1:                                       # pm10: broader, smoother Sasa patches (no small lenses)
                f = (0.40 + 0.0024 * (xq - M.sx) + 0.17 * (n2(xq / 40.0 + 3, y / 7.5) - 0.5)
                     + 0.05 * (n2(xq / 20.0 + 21, y / 5.0 + 13) - 0.5))
            else:
                f = (0.40 + 0.0024 * (xq - M.sx) + 0.17 * (n2(xq / 22.0 + 3, y / 5.5) - 0.5)
                     + 0.09 * (n2(xq / 12.0 + 21, y / 4.0 + 13) - 0.5))      # 2nd octave: no vertical contours
            if y - (M.hero[x] if 0 <= x < W else y) < 1.5 and xq < M.sx:
                f -= 0.2                                         # the lit skyline lip on the sun side
            if zi == 2:
                f += 0.30 * min(1.0, max(0.0, (1400 - e) / 800.0))    # the forest darkens toward its foot (nearer)
                # pm9 (lead pm8: mottled flat haze): structure. Above ~1150 m a lighter grass/shrub zone below the
                # Sasa; under it darker forest stands that follow broad gullies falling from the dome
                if e > 1150:
                    f -= 0.36 * min(1.0, (e - 1150) / 120.0)
                else:
                    ang = (xq - M.sx) / max(12.0, (y - M.sy) * 2.4)
                    for (ga, gw) in GULLIES:
                        a2 = ga + 0.012 * math.sin(y * 0.3 + ga * 11)   # pm10: straighter (no curls)
                        gv = 1 - abs(ang - a2) / (gw * 1.3)
                        if gv > 0:
                            f += 0.38 * min(1.0, gv * 2.2) * min(1.0, (1150 - e) / 120.0)
                            break
            k = 0 if f < 0.25 else 1 if f < 0.5 else 2 if f < 0.72 else 3
            img[y, x] = ramp[k]
            # 20 October: the broadleaf belt only starts to turn; at 12-17 km the haze swallows it (no rust stands)
        despeckle(img, mask=mask.astype(bool), passes=2)       # no single-pixel flecks in the haze
        # the summit crest: grey trachyte with a small sheer cliff at its east end (ref-1, ref-6)
        rk = P.ramp('rock')
        sx, sy = int(M.sx), int(round(M.sy))
        for x in range(sx - 13, sx + 12):
            if not (0 <= x < W):
                continue
            top = int(np.argmax(img[:, x] >= 0))             # the painted skyline (paint_hero roughens it)
            d = x - sx
            depth = 3 if -9 <= d <= 8 else 2
            if d <= -9 or 7 <= d <= 10:
                depth = 5                                         # the stepped west wall and the east cliff
            for y in range(top, top + depth):
                lit = d < 0 and (y == top or d <= -9)
                img[y, x] = rk[0] if (lit and y == top) else rk[1] if (lit or y == top) else rk[2] if y < top + 3 else rk[3]

    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'sasa', 'haze'}, {'haze', 'forest'}, {'hill', 'oreum'},
                                                       {'rock', 'haze'}])
        self.M = M = Mountain(PEAK, summit_frac=SUMMIT_FRAC)
        flatten(M)
        self.bottom = bottom = H
        hz = int(min(H - 20, M.horizon_y))
        self.sky = layer()
        paint_sky(P, self.sky, hz, calm=150)          # hard bands all the way down (no dither rows)
        # a nearly full waxing moon in the south-west sky at 21:00, its left limb just thinned (terminator ellipse),
        # in the upper left so the right corner stays calm for the title (set: no shared crescent)
        self.orb = (58, 28, 5.6) if night else None
        if night:
            cx, cy, rr = self.orb
            for y in range(int(cy - rr) - 1, int(cy + rr) + 2):
                for x in range(int(cx - rr) - 1, int(cx + rr) + 2):
                    if math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= rr and \
                            x + 0.5 >= cx - 0.9 * math.sqrt(max(0.0, rr * rr - (y + 0.5 - cy) ** 2)):
                        self.sky[y, x] = P('sun')
        self.skyset = set(P.ramp('sky'))
        # c8: a few small high cumulus in the open sky (fair-weather October), left of and above the summit,
        # the upper-right corner kept calm for the title; bellied undersides like the flank belt (no ruled base)
        cr2 = rng(611)
        cd2 = P.ramp('cloud')
        for (cxx, cyy, cw, chh) in ((84, 33, 40, 11), (126, 20, 20, 7), (218, 27, 26, 8)):
            spr = cloud_sprite(P, cr2, cw, chh)
            for x in range(cw):
                u = (x + 0.5) / cw * 2 - 1
                lift = int(round(1.8 * abs(u) ** 2 + 0.7 * math.sin(x * 0.8 + cxx)))
                col = np.nonzero(spr[:, x] >= 0)[0]
                if not len(col):
                    continue
                bot = col[-1] - max(0, lift)
                spr[bot + 1:, x] = -1
                if bot >= col[0] + 2:
                    spr[bot, x] = cd2[2]
            blit(self.sky, spr, cxx, cyy)
        self.land = layer()
        mask = np.zeros((H, W), dtype=np.uint8)
        for i in range(M.peak_layer):
            paint_band(P, self.land, M.ridges[i], bottom, 'haze', seed=60 + i, bump=0.4)
        hzr = P.ramp('haze')                         # the far flank behind the shield: lighter (farther)
        self.land[np.isin(self.land, hzr[1:])] = hzr[0]
        paint_hero(P, self.land, mask, M, bottom,
                   zones=[('rock', 1880, 30), ('sasa', 1400, 110), ('haze', -1e9, 0)],
                   light=LIGHT, base_elev=BASE_ELEV, fingers=120, rough=0.6)
        self.hero_mask = mask.copy()
        self.reshade_hero(mask)
        tops = []
        for i in range(M.peak_layer + 1, len(M.ridges)):
            last = i == len(M.ridges) - 1
            tops.append(paint_band(P, self.land, np.maximum(M.ridges[i], 0), bottom, 'hill' if last else 'forest',
                                   seed=70 + i, bump=0.5, dither_rows=0))
        near_top = tops[-1] if tops else np.full(W, hz)
        self.near_top = near_top
        # pasture and fields on the plain: strips that widen toward the viewer, fields of uneven width in three
        # straw/green tones (ref-4), no walls drawn (at 1-3 km a 1.2 m basalt wall is under a pixel)
        hl = P.ramp('hill')
        fr = rng(23)
        y0 = int(near_top.min()) + 2                  # fields run up to the plain's far edge (no dark strip)
        # an irregular mosaic of fields (nearest-seed cells, squashed vertically by the low view: x weight 1,
        # y weight 3.5), each cell one of three straw/green tones
        seeds = []
        for k in range(84):
            sy_ = y0 + (186 - y0) * fr.random() ** 1.3
            seeds.append((fr.random() * (W + 40) - 20, sy_, (0, 1, 1, 2)[int(fr.random() * 4)]))
        sxs = np.array([s[0] for s in seeds])
        sys_ = np.array([s[1] for s in seeds])
        cid = np.full((H, W), -1, dtype=int)
        for yy in range(y0, 186):
            for xx in range(W):
                if yy < int(near_top[xx]) + 2 or self.land[yy, xx] not in hl:
                    continue
                # the cells widen toward the viewer: scale the y weight by the row's distance factor
                wy = 3.5 * (1.0 + (yy - y0) / 12.0)
                d = (sxs - xx) ** 2 + ((sys_ - yy) * wy) ** 2
                ci = int(np.argmin(d))
                cid[yy, xx] = ci
                self.land[yy, xx] = hl[seeds[ci][2]]
        # pm9 (lead pm8): Jeju's black basalt field walls (batdam) on most field edges between fields of different
        # tone (a wall between two tones never makes a 1-px strict line), 2 px thick in the nearer rows; and a few
        # cedar windbreak rows along the upper edge of some fields, taller toward us (ref-4)
        bas = P('basalt')
        wallc = cid.copy()
        for yy in range(y0 + 1, 186):
            for xx in range(1, W):
                a = wallc[yy, xx]
                if a < 0:
                    continue
                for (b, ny, nx) in ((wallc[yy - 1, xx], yy - 1, xx), (wallc[yy, xx - 1], yy, xx - 1)):
                    if b < 0 or b == a or seeds[a][2] == seeds[b][2] or (a * 7 + b * 13) % 5 < 2:
                        continue
                    self.land[yy, xx] = bas
                    if yy > 166 and ny == yy - 1 and yy + 1 < 186 and wallc[yy + 1, xx] == a:
                        self.land[yy + 1, xx] = bas          # nearer: the wall is 2 rows thick
        # pm10: drop lone wall pixels (no wall neighbour in 3x3): they read as specks, not walls
        for yy in range(y0 + 1, 186):
            for xx in range(1, W - 1):
                if self.land[yy, xx] == bas and cid[yy, xx] >= 0:
                    nb = self.land[yy - 1:yy + 2, xx - 1:xx + 2]
                    if int((nb == bas).sum()) <= 1:
                        self.land[yy, xx] = hl[seeds[cid[yy, xx]][2]]
        ced0 = P.ramp('cedar')
        wbr = rng(71)
        for ci in sorted(range(len(seeds)), key=lambda i: seeds[i][1])[8::9]:
            cols = np.nonzero((cid == ci).any(axis=0))[0]
            if len(cols) < 8:
                continue
            x0 = int(cols[0])
            while x0 <= int(cols[-1]):
                tw = 3 + int(wbr.random() * 2)                    # tree by tree, 3-4 px crowns, rounded tops
                th = 2 + int(wbr.random() * 2)
                tone = ced0[0] if wbr.random() < 0.35 else ced0[1]
                for dx in range(tw):
                    xx = x0 + dx
                    if xx >= W:
                        break
                    rows = np.nonzero(cid[:, xx] == ci)[0]
                    if not len(rows):
                        continue
                    ytop = int(rows[0])
                    hgt = th + int((ytop - y0) / 14.0) - (1 if dx in (0, tw - 1) else 0)
                    for y in range(ytop - hgt + 1, ytop + 1):
                        if self.land[y, xx] in hl or self.land[y, xx] == bas or self.land[y, xx] in ced0:
                            self.land[y, xx] = ced0[1] if dx == tw - 1 else tone
                    self.land[ytop, xx] = ced0[2]
                x0 += tw
        r = rng(19)
        # gotjawal (evergreen lava forest) and woodlots on the plain (notes, ref-4): a few stands of very
        # different size, each a flat-based mass with a ragged crown top, lit on the left; scaled by distance
        fo = P.ramp('forest')
        wr = rng(57)

        def stand(cx, base, w, hmax):
            """A woodlot: overlapping round crowns of varied height on one flat base, lit upper left."""
            crowns = []
            x = cx - w // 2
            while x < cx + w // 2:
                rad = 2 + wr.random() * 1.6
                u = (x - cx) / (w / 2.0)
                ht = hmax * (0.55 + 0.45 * (1 - u * u)) * (0.75 + 0.25 * wr.random())
                crowns.append((x, base - ht + rad, rad))
                x += 2 + int(wr.random() * 3)
            for (ccx, ccy, rad) in crowns:
                for y in range(int(ccy - rad), base + 1):
                    for xx in range(int(ccx - rad), int(ccx + rad) + 1):
                        if not (0 <= xx < W and 0 <= y < H) or self.land[y, xx] not in list(hl) + list(fo) + [bas]:
                            continue
                        nx, ny = (xx + 0.5 - ccx) / rad, (y + 0.5 - ccy) / rad
                        if y < ccy and nx * nx + ny * ny > 1:
                            continue
                        if y >= ccy and abs(nx) > 1:
                            continue
                        k = 3 if y == base else 1 if (nx + ny < -0.5 and y < ccy) else 2
                        cur = self.land[y, xx]
                        if cur in fo and fo.index(cur) == 1 and k == 2 and y >= ccy:
                            continue
                        self.land[y, xx] = fo[k]
        hl = list(hl)
        # a farm track: from below the rim (in front) up across the fields to the ranch, narrowing with distance
        # (lanes and fields first); 2 px wide down to the far third so no 1-px line
        lane = P.ramp('wall')[1]
        ty0, tx0 = 186, 176.0
        ty1 = int(near_top[133]) + 8
        for y in range(ty1, ty0):
            t = (y - ty1) / float(ty0 - ty1)                     # 0 at the ranch, 1 at the rim
            xc = 133 + (tx0 - 133) * t ** 1.6 - 12 * math.sin(t * math.pi) * (1 - 0.5 * t)    # bends with the ground
            wd = 2 if t < 0.45 else 3 if t < 0.8 else 4
            for dx in range(wd):
                xx = int(round(xc)) + dx
                if 0 <= xx < W and self.land[y, xx] in hl:
                    self.land[y, xx] = lane
        for (cx, base, w, hmax) in ((44, 160, 26, 7), (212, 158, 9, 5), (278, 168, 34, 10), (110, 172, 13, 8)):
            stand(cx, base, w, hmax)
        # oreum: grassy cinder cones rising from the plain (notes: 50-150 m, ref-3, ref-5), each its own profile:
        # (cx, west half-width, east half-width, height, crater notch depth, second hump (dx, h, hw))
        orr = P.ramp('oreum')
        for (cx, hwl, hwr, ht, notch, hump) in ((60, 34, 22, 13, 1.6, None), (236, 28, 40, 11, 0.0, (26, 7, 15))):
            base0 = int(near_top[cx]) + 2
            span = [int(near_top[x]) + 2 for x in range(max(0, cx - hwl), min(W, cx + hwr + 1))]
            base = max(span)                                   # the lowest ground under it: both feet reach it
            ht = ht + (base - base0)                           # summit stays where it was
            for x in range(cx - hwl, cx + hwr + 1):
                if not (0 <= x < W):
                    continue
                u = (x - cx) / (hwl if x < cx else hwr)
                prof = ht * max(0.0, 1 - u * u) ** (0.9 if x < cx else 1.3)
                if notch and abs(x - cx - 2) < 5:
                    prof -= notch * (1 - abs(x - cx - 2) / 5.0)          # a shallow summit crater
                if hump:
                    hu = (x - cx - hump[0]) / hump[2]
                    prof = max(prof, hump[1] * max(0.0, 1 - hu * hu))
                top = base - prof
                if prof <= 0.4:
                    continue
                for y in range(int(math.ceil(top)), min(H, max(base, int(near_top[x]) + 2) + 1)):   # seated
                    d = y - top
                    # lit from the upper left: the light/shade divide runs diagonally down to the right
                    s = u + (y - (base - ht)) / (ht * 3.0) + 0.12 * math.sin(y * 1.3 + cx) * (1 - abs(u))
                    k = 0 if (d < 1.5 and u < 0.1) else 1 if s < 0.45 else 2
                    self.land[y, x] = orr[k]
        # a cedar windbreak (ref-4): a dark plantation block whose top is a row of narrow crowns of varied
        # height, with a gap where a track crosses
        ced = P.ramp('cedar')
        cr_ = rng(31)
        x = 148
        while x < 190:
            if 165 <= x < 168:
                x += 1
                continue
            base = int(near_top[x]) + 5
            hgt = 8 + int(cr_.random() * 4)              # 20-30 m cedars at ~2 km (notes: ~12 art px)
            wd = 3 + int(cr_.random() * 2)
            for dx in range(wd):
                xx = x + dx
                th = hgt - (2 + int(cr_.random() * 2) if dx in (0, wd - 1) and wd > 2 else 0)
                for y in range(base - th, base + 1):
                    self.land[y, xx] = ced[2] if y == base else ced[(x // 3) % 2]       # tree by tree, no 1-px stripes
            x += wd
        # a ranch (notes: no village on this line): a long low shed with a blue tin roof and a small store
        # beside it, on a worn yard, next to the windbreak
        self.lights = []
        rf, wl = P.ramp('roof'), P.ramp('wall')
        for (hx, hw_, wins) in ((128, 9, (130, 134)), (139, 4, (140,))):
            gy = int(near_top[hx]) + 6
            for x in range(hx - 1, hx + hw_ + 1):
                self.land[gy + 1, x] = P.ramp('hill')[3]                # the yard under it
            for x in range(hx, hx + hw_):
                self.land[gy - 2, x] = rf[0] if x < hx + hw_ - 2 else rf[1]
                self.land[gy - 1, x] = wl[0] if x < hx + hw_ - 1 else wl[1]
                self.land[gy, x] = wl[0] if x < hx + hw_ - 1 else wl[1]
            if night:
                for wx in wins:
                    self.land[gy - 1, wx] = P('win')
        # the flank cloud belt at ~1400 m (notes, ref-5): separate stratocumulus masses of different size, thicker
        # on the windward left, open over the summit dome; each underside bellied (no ruled base)
        ycl = int(round(M.horizon_y - (M.horizon_y - M.sy) * 0.42))
        self.clouds = cloud_masses(P, 523, -10, W + 6, ycl, gaps=[(84, 222)], size=(16, 36),
                                   height=(5, 9), step=(0.5, 0.3), front=[(24, 26, 6), (262, 20, 5)], jitter=8)
        cdark = P.ramp('cloud')[3]
        for c in self.clouds:
            spr = c['spr']
            h_, w_ = spr.shape
            for x in range(w_):
                u = (x + 0.5) / w_ * 2 - 1
                lift = int(round(2.2 * abs(u) ** 2 + 0.8 * math.sin(x * 0.9 + c['x'])))
                col = np.nonzero(spr[:, x] >= 0)[0]
                if not len(col):
                    continue
                bot = col[-1] - max(0, lift)
                spr[bot + 1:, x] = -1
                if bot >= col[0] + 1:
                    spr[bot, x] = P('glow') if night else cdark
        self.stars = [s for s in star_field(1947, 130, 110) if math.hypot(s[0] - 58, s[1] - 28) > 8]   # own sky
        # foreground: the crater rim turf (rolling, patchy, no ruled bands) and silver grass in DRIFTS of very
        # different size, plumes arching downwind to the right (ref-4: the whole stand bends one way)
        self.fg = layer()
        nz = vnoise(83)
        n2 = vnoise2(84)
        rim = P.ramp('rim')
        rt = np.zeros(W, dtype=int)
        for x in range(W):
            t = 186 + int(round((nz(x * 0.022) - 0.5) * 12 + 3.0 * math.sin(x * 0.012 + 0.6) + 0.02 * (x - 160)))
            rt[x] = t
            xq = (x // 2) * 2
            for y in range(t, H):
                d = y - t
                v = d / 13.0 + 0.9 * (n2(xq / 11.0, y / 4.0) - 0.5)
                self.fg[y, x] = rim[0 if d < 2 else 1 if v < 0.55 else 2 if v < 1.15 else 3]
        gr = P.ramp('grass')
        rg = rng(29)
        clumps = []
        # each stand its own size, shape, lean and tone (lead c7: the three stands looked alike):
        # group style = (wind base, wind spread, plume tones (lit, shade), culm spacing x, height x)
        styles = {0: (0.30, 0.10, (1, 2), 1.0, 0.8),           # left far: low buff tufts, leaning hard
                  1: (0.07, 0.08, (1, 2), 1.3, 1.0),           # centre: a loose, low, near-upright straw drift
                  2: (0.14, 0.12, (0, 1), 1.0, 1.0),           # right far
                  3: (0.16, 0.14, (0, 1), 1.0, 1.0),           # right near: the big silver stand
                  4: (0.38, 0.08, (0, 1), 0.7, 1.0)}           # left near: two smaller silver clumps, wind-bent
        # drifts: (centre x, half-width, clumps, depth range below the rim top)
        drifts = ((14, 20, 4, (2, 9)), (154, 40, 10, (3, 14)), (264, 22, 7, (2, 10)))
        for g, (dc, dw, n, (d0, d1)) in enumerate(drifts):
            for k in range(n):
                cx = int(dc + (rg.random() + rg.random() - 1) * dw)     # dense middle, thinning edges
                base = min(H - 1, rt[min(W - 1, max(0, cx))] + d0 + int(rg.random() * (d1 - d0)))
                near = (base - 184) / 14.0
                hgt = int((7 + rg.random() * 8) * (0.7 + near) * styles[g][4])      # nearer (lower) clumps taller
                clumps.append((base, cx, hgt, [rg.random() for _ in range(40)], g))
        # the nearest stand, a few metres away (notes: 1.5 m clumps ~200-300 app px): big plumes rising out of
        # the bottom corners, the right stand larger, the centre left low so the mountain leads
        for (cx, hgt, g) in ((300, 56, 3), (318, 46, 3), (284, 40, 3), (270, 30, 3), (310, 34, 3),
                             (6, 26, 4), (-6, 19, 4)):
            clumps.append((H + 2 + int(rg.random() * 3), cx, hgt, [rg.random() for _ in range(40)], g))
        for base, cx, hgt, jit, g in sorted(clumps):                           # far first, near over them
            wb, wr_, tone, spread, _ = styles[g]
            nb = (3 + int(jit[39] * 6)) if hgt >= 24 else (2 + int(jit[39] * 3))   # small far clumps: 2-4 culms
            wind = wb + jit[38] * wr_                                          # all lean downwind (right)
            # the leafy base: a low dark tuft, wider than tall, ragged top
            tw = max(3, int(hgt * 0.3))
            th = max(1, int(hgt * 0.12))
            for x in range(cx - tw, cx + tw + 1):
                u = (x - cx) / max(1, tw)
                hh = int(round(th * max(0.0, 1 - u * u) + (1 if (x * 3 + cx) % 5 == 0 else 0)))
                for y in range(base - hh, base + 1):
                    if 0 <= x < W and 0 <= y < H:
                        self.fg[y, x] = rim[3]
            big = hgt >= 24
            for b in range(nb):
                c = b - (nb - 1) / 2.0
                ln = int(hgt * (0.6 + 0.4 * jit[b + 10]) - abs(c) * 1.2)
                if ln < 5:
                    continue
                x0 = cx + int(round(c * (4.0 if big else 1.6) * spread))
                tilt = c * 0.08 + wind + (jit[b] - 0.5) * 0.12
                droop = 0.15 + jit[b + 20] * 0.2 + (0.15 if wb > 0.25 else 0.0)   # the plume tip arches over
                pw = 3 if big else 2
                for s in range(ln):
                    t = s / float(ln)
                    y = base - th - (s if t < 0.8 else int(0.8 * ln + (s - 0.8 * ln) * 0.5))
                    x = int(round(x0 + tilt * s + droop * ln * 4 * max(0.0, t - 0.5) ** 2))
                    plume = t > 0.5
                    wide = plume and 0.58 < t < 0.92 and ln >= 14
                    for dx in (tuple(range(pw + (1 if big else 0))) if wide else (0, 1)):
                        xx = x + dx
                        if 0 <= xx < W and 0 <= y < H:
                            if plume:
                                self.fg[y, xx] = gr[tone[0]] if dx < pw - 1 or not wide else gr[tone[1]]
                            else:
                                self.fg[y, xx] = (gr[3] if b % 3 == 1 else rim[3]) if big else rim[2 + (b % 2)]
        # no 1-px slivers (set rule): widen strict 1-px runs (gaps between stalks, mosaic/shading slivers)
        for lay in (self.fg, self.land):
            widen_hairlines(lay, lay >= 0)
            widen_hairlines(lay.T, (lay >= 0).T)
        box = np.zeros((H, W), dtype=bool)
        box[120:165, 140:200] = True                    # the windbreak's tips: no detached single pixels
        despeckle(self.land, mask=box)

    def frame(self, fi):
        P, night, M = self.P, self.night, self.M
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.minimum(M.hero, H - 1).astype(int), sky=self.skyset)
        mark('stars', img)
        stamp(img, self.land)
        mark('hero', img)
        paint_masses(img, self.clouds, fi / NF)             # sin-periodic puffs in place, no drift
        mark('cloud-flank', img)
        if not night:
            draw_birds(img, P('bird'), fi, NF, 60, ymax=120)
        mark('birds', img)
        stamp(img, self.fg)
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
