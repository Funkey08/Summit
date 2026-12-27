"""Taranaki Maunga from the Pouakai Tarns (pixel set, slot 5).

The near-perfect cone, centred and alone, its upper slopes warm grey-brown scoria scored by radial gullies with a
few late-summer snow streaks right of the summit (ref-1), olive subalpine scrub with dark-green gullies lower down,
a thin dark forest sliver at its foot behind the far tussock rim; the small tarn in the lower middle holds the whole
cone upside-down; golden-orange red tussock frames it on both sides, a timber boardwalk crosses the right bank.
Noon: sun behind the camera (looking south), so no glitter path; pale humid sky. Night: moon, stars, the cone
mirrored in blue, a few headlamps on the north ridge route.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/taranaki.py --out <dir>
     [--export assets/pixel/taranaki-set --check]
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, rng, vnoise, Palette, paint_sky, paint_orb, star_field, draw_stars,
                    cloud_sprite, blit, Mountain, headlamp, make_lut,
                    save_still, check_png, check_frame, mark, export_scene)
from pixlib.canvas import widen_hairlines, despeckle

PEAK = 'taranaki'
FRAME_MS, NF = 90, 72
YA, YH = 38, 108                    # summit row and the cone's foot row (behind the far rim)
AXIS2 = 231                         # mirror: reflected row = AXIS2 - y (axis at 115.5, just above the far rim)
WY = 116                            # first water row (far edge of the tarn)

PAL = {
    'noon': dict(
        sky=['#5d96d2', '#6aa2d9', '#7aaedf', '#8cbae4', '#a0c7e8', '#b6d4ec'],
        sun='#fffbea', cloud=['#ffffff', '#e6edf3', '#c6d3e0', '#a5b6ca'],
        snow=['#f5f7fa', '#cfd9e6'],
        rock=['#9c9080', '#81766a', '#685f55', '#514a43', '#3d3833'],     # pm10: grey-brown scoria, not mauve
        scrub=['#8f945f', '#747c4c', '#5c653e', '#475033', '#363e28'],
        forest=['#344530', '#263426'],
        tus=['#e4c27a', '#c99c50', '#a67a3a', '#7a572c', '#523a22'],
        moss=['#a8ad4c', '#7d8a38', '#58662a'],
        water=['#a4c8e4', '#86b2d8', '#6c9cc6', '#5888b2', '#46739c', '#93aab0'],
        wood=['#c4a87c', '#a08560', '#5e4b38'],
        hiker='#d9482e', headlamp='#d9482e', star='#ffffff', star2='#ffffff',
    ),
    'night': dict(
        sky=['#060a16', '#0a1224', '#101a32', '#162342', '#1d2d52', '#273a62'],
        sun='#f1edd8', cloud=['#7482a6', '#5a678e', '#434f76', '#313b5c'],
        snow=['#c8d3ee', '#97a5cf'],
        rock=['#59607e', '#4a506e', '#3c425e', '#30354e', '#252940'],
        scrub=['#3e4a5a', '#333e4e', '#293343', '#202938', '#18202d'],
        forest=['#151c26', '#0f151d'],
        tus=['#30323f', '#262834', '#1e202b', '#171822', '#101118'],
        moss=['#2e3634', '#242b2a', '#1a201f'],
        water=['#34477a', '#2a3b68', '#213058', '#1a274a', '#141f3e', '#2a3656'],
        wood=['#40424e', '#30323c', '#22242c'],
        hiker='#fff0be', headlamp='#fff4c8', star='#fff8e6', star2='#9aa6c8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def cone_line(M):
    """The hero skyline: summit centred (app data), sides near-straight as in ref-1 (the ridge data's flanks
    flatten too early and read as Fuji's dome), a narrow point, a slight shoulder low on the right."""
    sx = int(round(M.sx))
    top = np.zeros(W)
    for x in range(W):
        d = abs(x - sx) / 166.0
        # pm9 (lead pm8: 'shallower than the photo'): ref-1 is concave, ~37 deg near the summit flaring to ~10 deg
        # at the foot (half the drop within the inner quarter of the half-width)
        dd = min(1.0, d)
        # pm10 (lead pm9: 'ruler-straight triangle'): more concave (steep upper cone, flaring foot) and a broader
        # rounded summit dome (e: dome radius ~5 px)
        e, p = 2.2e-3, 0.52
        y = YA + (YH - YA) * (((dd * dd + e) ** (p / 2) - e ** (p / 2)) / ((1 + e) ** (p / 2) - e ** (p / 2)))
        if x > sx:
            y += 2.0 * math.sin(math.pi * min(1.0, max(0.0, (d - 0.55) / 0.45)))   # right shoulder (ref-1)
        top[x] = y
    return np.round(top).astype(int), sx, 1.0


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'scrub'}, {'tus', 'rock'}])
        self.M = M = Mountain(PEAK)
        top, sx, s = cone_line(M)
        self.top, self.sx = top, sx
        r = rng(5)
        # sky: humid pale blue, calm title area upper left
        self.sky = layer()
        paint_sky(P, self.sky, YH + 4, calm=70)
        self.skyset = set(P.ramp('sky'))
        self.moon = (252, 24, 4.2)
        if night:
            paint_orb(P, self.sky, *self.moon, crescent=True)
        # clouds: a small cumulus high right, a flat-based puff low on the right flank (cloud gathers on the
        # flanks by late morning, ref-4); never in the title corner
        self.clouds = [dict(x=232, y=36, spr=cloud_sprite(P, r, 36, 10)),
                       dict(x=258, y=86, spr=cloud_sprite(P, r, 30, 8))]
        self.stars = star_field(11, 130, 100)
        self.upper = self.paint_cone()
        self.fore = layer()
        self.water = np.zeros((H, W), bool)
        self.paint_tarn_and_banks()
        self.lut = make_lut(P, ['water', 'snow', 'rock', 'scrub', 'forest', 'tus', 'moss', 'sky', 'cloud'],
                            tint_step=3, mix=0.38, dark=0.90, flatten={'rock': 2, 'scrub': 2})
        tr = P.ramp('tus')                                   # the golden rim mirrors as darker gold, not as rock
        for k, i in enumerate(tr):
            self.lut[i] = tr[min(len(tr) - 1, k + 1)]
        for nm in ('rock', 'scrub', 'snow', 'forest'):       # the cone mirrors one step darker in its own ramp
            rp = P.ramp(nm)                                  # (a tinted nearest match turned the scrub mauve)
            for k, i in enumerate(rp):
                self.lut[i] = rp[min(len(rp) - 1, k + 1)]

    # ------------------------------------------------------------------ the cone
    def paint_cone(self):
        P, night, top, sx = self.P, self.night, self.top, self.sx
        img = layer()
        mask = np.zeros((H, W), bool)
        f_rib = vnoise(31)
        f_rib2 = vnoise(32)
        f_zone = vnoise(33)
        rock, scrub = P.ramp('rock'), P.ramp('scrub')

        def n2(u, v, seed=91):                               # 2-D value noise (grid + smoothstep bilinear)
            iu, iv = math.floor(u), math.floor(v)
            fu, fv = u - iu, v - iv
            fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)

            def hv(a, b):
                h = (a * 374761393 + b * 668265263 + seed * 2246822519) & 0xFFFFFFFF
                h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
                return (h & 0xFFFF) / 65535.0
            a0 = hv(iu, iv) + (hv(iu + 1, iv) - hv(iu, iv)) * fu
            a1 = hv(iu, iv + 1) + (hv(iu + 1, iv + 1) - hv(iu, iv + 1)) * fu
            return a0 + (a1 - a0) * fv
        for x in range(W):
            for y in range(top[x], YH + 2):
                mask[y, x] = True
                dy = y - YA
                dxx = x - sx
                th = math.atan2(dxx, dy + 4.0)                       # radial angle from the summit
                # pm9 (lead pm8: 'radial gullies read as combed stripes'): fewer, broader gullies. The flank is a
                # height field h(u) = -g over the radial angle; spurs between gullies are lit on their left (sun
                # from the left/north-west, ref-1) and shaded on their right; gully floors darkest
                u = th * 6.0 * (1 + 0.45 * abs(th)) + (f_rib2(dy * 0.05) - 0.5) * 1.3 + (f_zone(dy * 0.11 + 3) - 0.5) * 0.45
                g = f_rib(u + 40)
                slope = f_rib(u + 40 + 0.12) - f_rib(u + 40 - 0.12)     # > 0: ground falls to the right
                # pm10 (lead pm9: 'radial stripes converging like a sunburst'): each gully/spur starts at its own
                # depth below the summit, so only a few reach the top and the upper cone stays plain
                gn = int(math.floor(u + 40.5))
                start = 6 + 40 * (((gn * 2654435761) >> 7) % 1000) / 1000.0
                live = dy > start
                thr = 0.76 - 0.06 * min(1.0, dy / 50.0)
                gully = live and g > thr and dy > 8 and y > top[x] + 3
                sl_k = 0.07 + 0.05 * max(0.0, 1 - dy / 30.0)
                shade_wall = live and (not gully) and slope > sl_k and dy > 6
                lit_rib = live and (not gully) and slope < -sl_k and dy > 6
                t = dy / float(YH - YA)
                zj = (f_zone(x * 0.09) - 0.5) * 0.18
                veg = t > 0.60 + zj - (0.12 if gully else 0.0)      # scrub creeps up the gullies first
                # pm9: the light/shade split follows a radial spur line, not a vertical seam under the summit
                side = 1 if th > 0.02 + 0.22 * t + (f_zone(dy * 0.13 + 17) - 0.5) * 0.16 else 0   # right flank darker (ref-1); pm10: slanting spur
                if veg:
                    k = 1 + side
                    if t > 0.86 + zj * 0.6 + (f_rib2(x * 0.11 + 7) - 0.5) * 0.06:
                        k += 1
                    # pm10: broad hummocks and hollows on the scrub slopes (ref-1), elongated down the fall line,
                    # so the lower cone is not a fan of radial stripes
                    hm = n2(th * 7.0 + 30, dy * 0.075 + 5)
                    if hm > 0.66 and not gully:
                        k = max(0, k - 1)
                    elif hm < 0.30:
                        k = min(4, k + 1)
                    if gully:
                        k = min(4, k + 2)
                    elif shade_wall:
                        k = min(4, k + 1)
                    elif lit_rib:
                        k = max(0, k - 1)
                    img[y, x] = scrub[k]
                else:
                    k = side + (1 if t > 0.30 + zj * 1.8 + (f_rib2(x * 0.19 + 3) - 0.5) * 0.10 else 0)
                    if gully:
                        k = min(4, k + 2)
                    elif shade_wall:
                        k = min(4, k + 1)
                    elif lit_rib:
                        k = max(0, k - 1)
                    img[y, x] = rock[k]
        # late-summer snow: a few white streaks in the top gullies just right of the summit (ref-1)
        sn = P.ramp('snow')
        fs = vnoise(35)
        # pm9: the streaks read as scratched dashes: fewer breaks, each tapering (3 px wide high, 2 px low), of
        # varied length, plus a patchy snow rim round the summit crater (ref-1)
        for (a, l0, l1, w) in ((0.05, 1, 15, 3), (0.36, 4, 20, 2), (-0.20, 3, 9, 2),
                               (0.58, 13, 19, 2)):
            for dy in range(l0, l1):
                if fs(dy * 0.5 + a * 40) > 0.86 and l0 + 4 < dy < l1 - 4 and l1 - l0 > 12:
                    continue                                  # broken where a rib crosses
                xc = sx + int(round(math.tan(a) * (dy + 4) + (fs(dy * 0.3 + a * 17) - 0.5) * 1.4))
                ww = w if dy < (l0 + l1) // 2 else 2
                for k in range(ww):
                    x, y = xc + k, YA + dy
                    if mask[y, x] and y > top[x] + 1:
                        img[y, x] = sn[0 if k < ww - 1 else 1]
        # pm10 (lead pm9: 'more snow on the cap'): a small ragged cap over the summit dome, deeper on the shaded
        # right, its lower edge in cosine lobes that lead into the streaks
        for x in range(sx - 9, sx + 11):
            dxc = x - sx
            depth = 7.0 * math.cos(min(1.0, abs(dxc - 1) / 10.5) * math.pi / 2) + (fs(x * 0.45 + 3) - 0.5) * 3.0
            for y in range(top[x], top[x] + max(0, int(round(depth)))):
                if mask[y, x]:
                    img[y, x] = sn[0 if dxc <= 1 else 1]
        widen_hairlines(img, mask, min_len=4, side=1)
        widen_hairlines(img.T, mask.T, min_len=4, side=1)
        for _ in range(3):                                   # the fall line under the summit: no 1-px columns
            if widen_hairlines(img, mask, min_len=4, side=-1) == 0:
                break
        despeckle(img, mask, passes=2)
        # the forest sliver at the foot (Ahukawakawa basin edge): dark, low, scalloped, barely visible
        fr = P.ramp('forest')
        f = vnoise(41)
        for x in range(W):
            t0 = YH - 1 - int(round(f(x * 0.35) * 2.2))
            for y in range(t0, YH + 6):
                img[y, x] = fr[0 if y < t0 + 2 else 1]
        self.cone_mask = mask
        return img

    # ------------------------------------------------------------------ tarn, rim, banks, tussock
    def paint_tarn_and_banks(self):
        P, night = self.P, self.night
        fg = self.fore
        tus, moss = P.ramp('tus'), P.ramp('moss')
        r = rng(77)
        fa, fb, fc = vnoise(51), vnoise(52), vnoise(53)
        # far tussock rim: a golden band with a ragged top, from the forest sliver to the far water edge
        for x in range(W):
            t0 = 113 - int(round(fa(x * 0.025) * 6 + fb(x * 0.23 + 5) * 2))
            for y in range(t0, WY + 1):
                lt = fc(x * 0.07 + 11) > 0.45
                # pm9: the rim read as stacked stripes: lit tussock patches inside it, a dark foot of varied height
                pt = fa(x * 0.11 + y * 0.37 + 21) * fc(x * 0.05 + y * 0.2 + 4)
                foot = WY - 2 + int(round((fb(x * 0.06 + 2) - 0.5) * 5))     # pm10: long runs, not dashes
                fg[y, x] = (tus[1] if lt else tus[2]) if y < t0 + 2 else \
                    (tus[3] if y >= foot else (tus[1] if pt > 0.42 else tus[2]))
        # leatherwood / Hebe shrubs on the far rim: low ragged dark-olive bumps in clusters of varied size
        sc = P.ramp('scrub')
        x = 2
        while x < W:
            for b in range(1 + int(r.integers(0, 4))):
                w = 3 + int(r.integers(0, 6))
                base = 114 - int(round(fa(x * 0.025) * 6))
                hh = 1 + int(r.integers(0, 4)) + (3 + int(r.integers(0, 3)) if r.random() < 0.16 else 0)
                for dx in range(w):
                    hcol = int(round(hh * math.sin(math.pi * (dx + 0.5) / w) ** 0.6))
                    for k in range(max(1, hcol) + 1):
                        y = base - k
                        if 0 <= x + dx < W:
                            fg[y, x + dx] = sc[3] if dx < w / 2 else sc[4]
                x += w - 1
            x += 4 + int(r.integers(0, 22))
        # the tarn: far edge at WY, open to the left behind a tussock lobe, near shore wavy, right bank curving in
        def near_y(x):
            return 192 + int(round((fb(x * 0.06) - 0.5) * 8)) - (6 if x < 30 else 0)

        def right_x(y):
            return 300 - int(round((y - WY) * 0.86 + (fc(y * 0.1) - 0.5) * 6))

        def left_x(y):
            v = 58 - (y - WY) * 4.2 + (fc(y * 0.2 + 9) - 0.5) * 6
            return int(round(v))
        for y in range(WY, H):
            for x in range(W):
                if y <= near_y(x) and x <= right_x(y) and x >= left_x(y) and \
                        y >= WY + int(round(fb(x * 0.13 + 4) * 2.4)):
                    self.water[y, x] = True
        # no 1-row water slivers along the far edge (they read as a ruled line)
        thin = self.water[1:-1] & ~self.water[2:] & ~self.water[:-2]
        self.water[1:-1][thin] = False
        for _ in range(2):                                     # pm9: no lone water pixels in the bank
            wv = self.water.astype(int)
            nbw = np.zeros_like(wv)
            nbw[1:] += wv[:-1]
            nbw[:-1] += wv[1:]
            nbw[:, 1:] += wv[:, :-1]
            nbw[:, :-1] += wv[:, 1:]
            self.water &= nbw >= 2
        # banks: every non-water pixel below the far edge is tussock sward; a moss lip on the water's edge
        for y in range(WY, H):
            for x in range(W):
                if self.water[y, x]:
                    continue
                pa = fa(x * 0.045 + y * 0.11) * fc(y * 0.09 + x * 0.02)
                fg[y, x] = tus[3] if (pa > 0.50 or y < WY + 1 + int(fb(x * 0.31 + 8) * 3)) else (tus[1] if pa < 0.06 and y > 150 else tus[2])
        for y in range(WY, H):
            for x in range(W):
                if self.water[y, x]:
                    continue
                nb = any(0 <= x + dx < W and 0 <= y + dy < H and self.water[y + dy, x + dx]
                         for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 1, 2))
                if nb and y > WY + 1:
                    # pm10: the lip is broken by dark wet peat so it never reads as a ruled green line
                    fg[y, x] = (moss[1] if y < 150 else moss[0]) if fb(x * 0.21 - y * 0.19 + 31) > 0.40 else tus[3]
        # the near water edge: dark wet row under the moss lip (2 px, broken)
        # tussock clumps, back to front, bigger when nearer; none on the water
        clumps = []
        for k in range(122):
            y = int(r.integers(WY + 2, H + 6))
            x = float(r.integers(-6, W + 6)) if k < 100 else float(r.integers(224, W + 6))
            xi, yi = int(min(W - 1, max(0, x))), int(min(H - 1, y))
            if self.water[yi, xi]:
                continue
            skip = x > 236 and y > 130 and (k * 7919) % 10 < 6
            # pm10: thin the right bank's blade carpet (skipped clumps still draw their random numbers into a
            # scratch layer, so every other clump keeps its shape); big fountains added below with their own rng
            clumps.append((y, x, None, 'skip' if skip else 'r'))
        # pm10: a few large, distinct fountains on the right bank with calm sward between (ref-1 middle-right)
        clumps += [(150, 250.0, (14, 13), 'r2'), (172, 304.0, (17, 15), 'r2'), (186, 244.0, (16, 14), 'r2'),
                   (196, 318.0, (20, 16), 'r2'), (160, 286.0, (11, 10), 'r2')]
        # framing clumps in front of the water (ref-1: tall tussock at the left and middle-right near shore),
        # each its own size
        clumps += [(yy, xx, sz, 'r') for (yy, xx, sz) in
                   [(206, 14.0, (24, 20)), (203, 40.0, (13, 12)), (207, 196.0, (27, 18)), (204, 176.0, (12, 10)),
                    (210, 92.0, (10, 16)), (206, 232.0, (16, 14)), (208, 128.0, (7, 12)),
                    (209, 152.0, (11, 13)), (206, 118.0, (5, 9)), (210, 160.0, (6, 8)),
                    (203, 104.0, (10, 12)), (205, 127.0, (13, 15)), (202, 145.0, (8, 10))]]
        clumps.sort(key=lambda c: c[0])
        r2 = rng(78)
        scratch = layer()
        for (y, x, sz, kind) in clumps:
            depth = (y - WY) / float(H - WY)
            if sz is None:
                hh = 3 + depth * 15 + r.random() * (3 + depth * 8)
                ww = 5 + depth * 12 + r.random() * (3 + depth * 8)
            else:
                hh, ww = sz
            if kind == 'r2':
                self.tussock(fg, x, y, hh, ww, r2)
            else:
                self.tussock(scratch if kind == 'skip' else fg, x, y, hh, ww, r)
        # boardwalk across the right bank (1 m wide, on short posts), bending toward the far rim
        wd = P.ramp('wood')
        acc = 0.0
        for y in range(166, H):
            v = (y - 166) / float(H - 166)
            xc = 270 + v * 26 - 4 * math.sin(math.pi * v)
            half = 2.5 + v * 8
            acc += 1.0 / (2.0 + v * 2.2)                       # planks: 2 rows far .. 4 rows near
            pl = int(acc) % 2
            xa, xb = int(round(xc - half)), int(round(xc + half))
            for xx in range(xa, xb + 1):
                if 0 <= xx < W:
                    fg[y, xx] = wd[0] if (pl == 0 and xx < xb - 1) else wd[1]
            for xx in (xb + 1, xb + 2):                        # the timber's shaded side face
                if 0 <= xx < W:
                    fg[y, xx] = wd[2]
        # a few near clumps overlap the boardwalk edges so it lies in the sward
        for (y, x) in ((180, 262.0), (198, 268.0), (206, 316.0), (172, 286.0)):
            self.tussock(fg, x, y, 6 + r.random() * 5, 7 + r.random() * 4, r)
        widen_hairlines(fg, None, min_len=4, side=1)
        widen_hairlines(fg.T, None, min_len=4, side=1)
        despeckle(fg, passes=2)
        hole = (fg < 0) & ~self.water                          # pm9: no sky holes in the bank after despeckle
        hole[:YH + 6] = False                                  # (rows under the forest sliver too)
        fg[hole] = tus[3]
        rimcov = np.zeros((H, W), bool)                        # water hidden under the far rim is not water
        rimcov[:WY + 1] = fg[:WY + 1] >= 0
        self.water &= ~rimcov
        for _ in range(2):
            wv = (self.water & (fg < 0)).astype(int)            # visible water
            nbw = np.zeros_like(wv)
            nbw[1:] += wv[:-1]
            nbw[:-1] += wv[1:]
            nbw[:, 1:] += wv[:, :-1]
            nbw[:, :-1] += wv[:, 1:]
            lone = self.water & (fg < 0) & (nbw < 2)
            fg[lone & (fg < 0)] = tus[3]
            self.water &= ~lone

    def tussock(self, img, cx, by, hh, ww, r):
        """A red-tussock clump (ref-1, ref-3): a fountain of 2-px blades from one dark base, each arching
        outward and drooping at the tip; blades on the left lit gold, on the right copper; tips pale. Blade
        count, lengths and spread vary per clump so no two clumps match."""
        tus = self.P.ramp('tus')
        n = max(6, int(ww * 1.7) + int(r.integers(0, 5)))
        spread = 0.55 + r.random() * 0.5
        blades = []
        for i in range(n):
            a = (r.random() * 2 - 1) * spread                      # angle from vertical
            L = hh * (0.55 + r.random() * 0.45) * (1 - 0.35 * abs(a) / max(0.1, spread))
            blades.append((abs(a), a, L))
        blades.sort(reverse=True)                                  # outer blades first, upright ones in front
        for _, a, L in blades:
            rx = cx + (r.random() - 0.5) * ww * 0.45
            lit = a < 0.05
            steps = int(L * 1.4) + 1
            for s in range(steps):
                t = s / max(1, steps - 1)
                d = t * L
                x = rx + math.sin(a) * d * (1 + 0.8 * t) + (1 if a > 0 else -1) * 0.25 * L * t * t
                y = by - math.cos(a) * d + 0.30 * L * t * t * min(1.0, abs(a) * 2.5)   # tips droop
                xi, yi = int(round(x)), int(round(y))
                if t < 0.18:
                    col = tus[4] if t < 0.08 else tus[3]
                elif t > 0.78:
                    col = tus[0] if lit else tus[1]
                else:
                    col = tus[1] if lit else (tus[2] if a < 0.35 else tus[3])
                for q in range(2):
                    xx = xi + q
                    if 0 <= xx < W and 0 <= yi < H and not (self.water[yi, xx] and by < 200):
                        img[yi, xx] = col

    # ------------------------------------------------------------------ frame
    def frame(self, fi):
        P, night = self.P, self.night
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.minimum(self.top, H - 1).astype(int), sky=self.skyset)
        mark('stars', img)
        blit(img, self.clouds[0]['spr'], self.clouds[0]['x'], self.clouds[0]['y'])
        mark('clouds-back', img)
        m = self.upper >= 0
        img[m] = self.upper[m]
        blit(img, self.clouds[1]['spr'], self.clouds[1]['x'], self.clouds[1]['y'], mask=None)
        mark('hero', img)
        # pm10 (auditor c9): no headlamps; Taranaki is a day climb from the Pouakai side, and 1-px lamps read as specks
        mark('trail', img)
        # the far rim and banks over the cone foot, then the reflection in the tarn
        f = self.fore
        src = img.copy()
        fm = f >= 0
        src[fm] = f[fm]
        ys, xs = np.nonzero(self.water)
        sy = AXIS2 - ys
        ok = sy >= 0
        refl = np.where(ok, src[np.clip(sy, 0, H - 1), xs], P('water', 0))
        img = src                                                # pm9: the water filters see the banks, not the sky
        img[ys, xs] = self.lut[refl]
        widen_hairlines(img, self.water, min_len=4, side=1)      # the LUT can merge a 2-px gully's sides
        widen_hairlines(img.T, self.water.T, min_len=4, side=1)
        despeckle(img, self.water, passes=1)
        # shallow silt floor showing through near the near shore where the reflection is sky
        mark('water', img)
        img[fm] = f[fm]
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
