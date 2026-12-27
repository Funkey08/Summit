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
from pixlib.canvas import widen_hairlines

PEAK = 'taranaki'
FRAME_MS, NF = 90, 72
YA, YH = 42, 108                    # summit row and the cone's foot row (behind the far rim)
AXIS2 = 231                         # mirror: reflected row = AXIS2 - y (axis at 115.5, just above the far rim)
WY = 116                            # first water row (far edge of the tarn)

PAL = {
    'noon': dict(
        sky=['#5d96d2', '#6aa2d9', '#7aaedf', '#8cbae4', '#a0c7e8', '#b6d4ec'],
        sun='#fffbea', cloud=['#ffffff', '#e6edf3', '#c6d3e0', '#a5b6ca'],
        snow=['#f5f7fa', '#cfd9e6'],
        rock=['#b39383', '#97796a', '#7b6157', '#614c47', '#473a3a'],
        scrub=['#959a5c', '#78814b', '#5c683f', '#455236', '#33402d'],
        forest=['#344530', '#263426'],
        tus=['#f0d084', '#dbae5a', '#bb8a42', '#8c6532', '#5e4426'],
        moss=['#a8ad4c', '#7d8a38', '#58662a'],
        water=['#a4c8e4', '#86b2d8', '#6c9cc6', '#5888b2', '#46739c', '#93aab0'],
        wood=['#9c8a72', '#6e5e4c', '#4a3e34'],
        hiker='#d9482e', headlamp='#d9482e', star='#ffffff', star2='#ffffff',
    ),
    'night': dict(
        sky=['#060a16', '#0a1224', '#101a32', '#162342', '#1d2d52', '#273a62'],
        sun='#f1edd8', cloud=['#7482a6', '#5a678e', '#434f76', '#313b5c'],
        snow=['#c8d3ee', '#97a5cf'],
        rock=['#59607e', '#4a506e', '#3c425e', '#30354e', '#252940'],
        scrub=['#3e4a5a', '#333e4e', '#293343', '#202938', '#18202d'],
        forest=['#151c26', '#0f151d'],
        tus=['#6e6a66', '#5a5654', '#474444', '#363436', '#262428'],
        moss=['#3a4440', '#2c3532', '#202725'],
        water=['#34477a', '#2a3b68', '#213058', '#1a274a', '#141f3e', '#2a3656'],
        wood=['#4a4c5c', '#363846', '#262834'],
        hiker='#fff0be', headlamp='#fff4c8', star='#fff8e6', star2='#9aa6c8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def cone_line(M):
    """The hero skyline from the app's ridge data (summit centred), scaled so the cone stands YA..YH."""
    r = M.hero
    s = (YH - YA) / (r[0] - M.sy)
    top = YA + (r - M.sy) * s
    # light correction against ref-1: a slightly sharper point (the top 10 px of each flank a bit steeper)
    sx = int(round(M.sx))
    for x in range(W):
        d = abs(x - sx)
        if d < 10:
            top[x] = min(top[x], YA + d * 1.05)
    return np.round(top).astype(int), sx, s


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
                            tint_step=2, mix=0.30, dark=0.95, flatten={'rock': 2, 'scrub': 2})

    # ------------------------------------------------------------------ the cone
    def paint_cone(self):
        P, night, top, sx = self.P, self.night, self.top, self.sx
        img = layer()
        mask = np.zeros((H, W), bool)
        f_rib = vnoise(31)
        f_rib2 = vnoise(32)
        f_zone = vnoise(33)
        rock, scrub = P.ramp('rock'), P.ramp('scrub')
        for x in range(W):
            for y in range(top[x], YH + 2):
                mask[y, x] = True
                dy = y - YA
                dxx = x - sx
                th = math.atan2(dxx, dy + 4.0)                       # radial angle from the summit
                # radial gullies: a 1-D noise over the angle, gently warped with depth; more open lower down
                u = th * 11.0 + (f_rib2(dy * 0.08) - 0.5) * 0.7
                g = f_rib(u * 1.0 + 40)
                thr = 0.60 - 0.12 * min(1.0, dy / 60.0)
                gully = g > thr and dy > 5
                lit_rib = (not gully) and f_rib((th + 0.022) * 11.0 + (f_rib2(dy * 0.08) - 0.5) * 0.7 + 40) > thr \
                    and dy > 8
                t = dy / float(YH - YA)
                zj = (f_zone(x * 0.09) - 0.5) * 0.16
                veg = t > 0.50 + zj - (0.10 if gully else 0.0)      # scrub creeps up the gullies first
                side = 1 if dxx > 0 else 0                           # right flank one step darker (ref-1)
                if veg:
                    k = 1 + side
                    if t > 0.80 + zj:
                        k += 1
                    if gully:
                        k = min(4, k + 2)
                    elif lit_rib:
                        k = max(0, k - 1)
                    img[y, x] = scrub[k]
                else:
                    k = side + (1 if t > 0.28 else 0)
                    if gully:
                        k = min(4, k + 2)
                    elif lit_rib:
                        k = max(0, k - 1)
                    img[y, x] = rock[k]
        # late-summer snow: a few white streaks in the top gullies just right of the summit (ref-1)
        sn = P.ramp('snow')
        for (a, l0, l1, w) in ((0.10, 3, 15, 2), (0.24, 5, 20, 2), (0.40, 6, 13, 2), (-0.12, 4, 9, 2)):
            for dy in range(l0, l1):
                xc = sx + int(round(math.tan(a) * (dy + 4)))
                ww = w + (1 if l0 + 2 < dy < l1 - 3 else 0)
                for k in range(ww):
                    x, y = xc + k, YA + dy
                    if mask[y, x] and y > top[x] + 1:
                        img[y, x] = sn[0 if k < ww - 1 else 1]
        widen_hairlines(img, mask, min_len=4, side=1)
        widen_hairlines(img.T, mask.T, min_len=4, side=1)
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
            t0 = 109 - int(round(fa(x * 0.12) * 3))
            for y in range(t0, WY + 1):
                fg[y, x] = tus[1] if y < t0 + 2 else tus[2] if y < WY - 1 else tus[3]
        # leatherwood / Hebe shrubs on the far rim: low ragged dark-olive bumps of varied width
        sc = P.ramp('scrub')
        x = 4
        while x < W:
            w = 3 + int(r.integers(0, 6))
            if r.random() < 0.55:
                base = 111 - int(round(fa(x * 0.12) * 2))
                hh = 2 + int(r.integers(0, 3))
                for dx in range(w):
                    hcol = int(round(hh * math.sin(math.pi * (dx + 0.5) / w) ** 0.6))
                    for k in range(max(1, hcol) + 1):
                        y = base - k
                        if 0 <= x + dx < W:
                            fg[y, x + dx] = sc[3] if dx < w / 2 else sc[4]
            x += w + 3 + int(r.integers(0, 12))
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
                if y <= near_y(x) and x <= right_x(y) and x >= left_x(y):
                    self.water[y, x] = True
        # banks: every non-water pixel below the far edge is tussock sward; a moss lip on the water's edge
        for y in range(WY, H):
            for x in range(W):
                if self.water[y, x]:
                    continue
                fg[y, x] = tus[2] if (x + y // 3) % 7 else tus[2]
        for y in range(WY, H):
            for x in range(W):
                if self.water[y, x]:
                    continue
                nb = any(0 <= x + dx < W and 0 <= y + dy < H and self.water[y + dy, x + dx]
                         for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 1, 2))
                if nb and y > WY + 1:
                    fg[y, x] = moss[1] if y < 150 else moss[0]
        # the near water edge: dark wet row under the moss lip (2 px, broken)
        # tussock clumps, back to front, bigger when nearer; none on the water
        clumps = []
        for k in range(260):
            y = int(r.integers(WY + 2, H + 6))
            x = float(r.integers(-6, W + 6))
            xi, yi = int(min(W - 1, max(0, x))), int(min(H - 1, y))
            if self.water[yi, xi]:
                continue
            clumps.append((y, x))
        # framing clumps in front of the water (ref-1: tall tussock at the left and middle-right near shore)
        clumps += [(204, 12.0), (206, 30.0), (203, 196.0), (207, 210.0), (205, 182.0), (209, 60.0)]
        clumps.sort()
        for (y, x) in clumps:
            depth = (y - WY) / float(H - WY)
            hh = 3 + depth * 13 + r.random() * 4
            ww = 4 + depth * 10 + r.random() * 4
            self.tussock(fg, x, y, hh, ww, r)
        # boardwalk across the right bank (1 m wide, on short posts), receding toward the far rim
        wd = P.ramp('wood')
        for y in range(150, H):
            v = (y - 150) / float(H - 150)
            xc = 262 + v * 34
            half = 2 + v * 6
            for xx in range(int(xc - half), int(xc + half) + 1):
                if 0 <= xx < W:
                    plank = (y % 3 == 0) and v > 0.3
                    fg[y, xx] = wd[1] if plank else (wd[0] if xx < xc + half - 2 else wd[1])
            if y % 2 == 0:
                for xx in (int(xc - half) - 1, int(xc + half) + 1):
                    if 0 <= xx < W:
                        fg[y, xx] = wd[2]
        # a few near clumps overlap the boardwalk edges so it lies in the sward
        for (y, x) in ((176, 248.0), (196, 251.0), (204, 312.0), (168, 284.0)):
            self.tussock(fg, x, y, 8 + r.random() * 4, 8 + r.random() * 3, r)
        widen_hairlines(fg, None, min_len=4, side=1)

    def tussock(self, img, cx, by, hh, ww, r):
        """A red-tussock clump: a fountain of blades in 2-px columns, lit gold on the left, copper on the
        right, a dark base; the top edge spiky (column heights vary), blades leaning outward."""
        tus = self.P.ramp('tus')
        half = ww / 2.0
        cols = int(ww // 2) + 1
        for c in range(cols):
            dx0 = -half + c * 2
            u = (dx0 + 1) / half                                   # -1 .. 1
            hcol = hh * max(0.0, 1 - abs(u) ** 1.7) * (0.65 + r.random() * 0.45)
            lean = u * 1.6
            hcol = int(round(hcol))
            for k in range(hcol):
                y = by - k
                fx = cx + dx0 + lean * (k / max(1.0, hh))
                for q in range(2):
                    x = int(round(fx)) + q
                    if not (0 <= x < W and 0 <= y < H):
                        continue
                    if self.water[y, x] and by < 200:
                        continue
                    if k < 2:
                        col = tus[4] if k == 0 else tus[3]
                    elif k > hcol - 3:
                        col = tus[0] if u < 0.1 else tus[1]
                    else:
                        col = tus[1] if u < -0.2 else (tus[2] if u < 0.5 else tus[3])
                    img[y, x] = col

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
        if night:                                          # headlamps on the north ridge route, high on the cone
            for j, (dx, dy) in enumerate(((-3, 22), (-5, 28), (-8, 35))):
                headlamp(img, P, self.sx + dx, YA + dy, fi + j * 7)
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
        img[ys, xs] = self.lut[refl]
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
