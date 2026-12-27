"""Mount Rainier from Reflection Lakes, detailed pixel art (Track B set, board style).

Native canvas 320x205, every pixel an index into one fixed palette per time of day, x4 = 1280x820 app crop.
The view is the classic one (ref-1, ref-2: Reflection Lake on the Stevens Canyon Road, 1482 m, looking NNW):
the glaciated dome above a wall of subalpine fir and mountain hemlock spires with white snags, mirrored in
the lake, a sedge-and-heather bank with lupine and paintbrush in front (late July, the climbing season).

The mountain is traced from ref-1 (rainier/trace.json, made by rainier/trace_ref.py): the skyline per column,
the forest's top edge, and the photo's value per art pixel, so the Nisqually/Wilson glaciers, Gibraltar Rock,
the cleavers and Little Tahoma sit where they really are. Scale 0.32 art px per photo px (the photo framing).

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/rainier.py --out DIR [--loop]
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, put, rng, vnoise, Palette, paint_sky, star_field, draw_stars,  # noqa: E402
                    make_lut, paint_lake, waterline, despeckle, draw_birds, save_still, save_gif, check_png,
                    check_frame, mark, export_scene)

PEAK = 'rainier'
FRAME_MS = 90                      # GIF delays are whole centiseconds (90 ms = 11.1 fps)
NF = 72                            # 72 x 90 ms = 6.5 s loop
TR = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rainier', 'trace.json')))
SHORE = TR['SHORE']                # far shore row = the lake's waterline (eye level is 1.6 m above it)
SKY = np.array(TR['skyline'])
FOREST = np.array(TR['forest'])
LUM = np.array(TR['lum'])
WARM = np.array(TR['warm'])
CAMP_MUIR = (245, 47)              # 3100 m, bearing 358.6 deg, 12.3 deg up (computed from the viewpoint)
# Little Tahoma (3420 m, bearing 8.3 deg): the photo trace at 3 photo px per art pixel rounds its tip off; the
# notes and ref-1/ref-2 give a sharp dark pyramid, so its two faces are set explicitly; right of it the Cowlitz
# Cleaver drops behind the forest (ref-1: the trees stand against the sky there)
LT_X, LT_Y = 294, 40
for _x in range(280, 309):
    SKY[_x] = min(SKY[_x], int(round(LT_Y + abs(_x - LT_X) * (1.0 if _x < LT_X else 1.25))))
for _x in range(309, W):
    SKY[_x] = FOREST[_x] + 1

PAL = {
    'noon': dict(   # a clear late-July noon: sun high in the south behind the viewer, the south face lit
        sky=['#2a64bd', '#3573c8', '#4383d2', '#5694db', '#6da6e2', '#88b8e8'],
        cloud=['#f4f7fb', '#d2dcea'],
        snow=['#ffffff', '#e5ecf6', '#c3cfe3', '#9aaccb'],
        rock=['#c0a7a6', '#9c8590', '#776574', '#544658'],
        forest=['#56755a', '#3f5d49', '#2e4a3b', '#213a30', '#172a25'],
        snag=['#e2ddd0', '#aaa497'],
        meadow=['#b9c160', '#8f9a48'],
        water=['#a6c6e4', '#7ea6cf', '#5b86b2', '#456e96', '#35587a', '#2a4560', '#21364a'],
        bank=['#a0ab55', '#7d8a44', '#5d6c36', '#435029', '#2c361d'],
        lupine=['#9a8cf0', '#6a5cc8', '#4a3f98'],
        brush=['#f0506a', '#b92a4c'],
        lily='#f6f1dc',
        trunk=['#6b5040', '#40302a'],
        bird='#1c1e28', star='#ffffff', star2='#ffffff', win='#ffffff', lamp='#ffffff', glint='#ffffff',
    ),
    'night': dict(  # 21:00, starlit (no moon in the north-west at this latitude): snow keeps the brightest value,
        #             the last twilight low in the north, Camp Muir's lights on the snowfield
        sky=['#04070f', '#070d1c', '#0b142a', '#101c38', '#172645', '#213352'],
        cloud=['#3c4a6c', '#2e3a58'],
        snow=['#b9c6e4', '#93a2cc', '#7181b0', '#56638f'],
        rock=['#4a4a6a', '#3c3d5b', '#2f314b', '#24263c'],
        forest=['#18233a', '#141d31', '#101828', '#0c1220', '#080d18'],
        snag=['#5b6480', '#3c435c'],
        meadow=['#262f36', '#1e262c'],
        water=['#3a4c7a', '#2b3a63', '#212e52', '#1a2644', '#141e38', '#0f172d', '#0a1022'],
        bank=['#222a2a', '#1b2222', '#151b1b', '#101414', '#0a0e0e'],
        lupine=['#3e3c6a', '#2e2c54', '#22203f'],
        brush=['#4a2a3e', '#351e2e'],
        lily='#8a90a8',
        trunk=['#1a1820', '#100e14'],
        bird='#8a94b4', star='#fff8e6', star2='#9aa6c8', win='#ffd27a', lamp='#ffb057', glint='#e8ecff',
    ),
}
PROTECT = {'star', 'star2', 'win', 'lamp', 'glint', 'lupine', 'brush', 'lily', 'bird'}
HOURS = {'noon': '12.00', 'night': '21.00', 'dawn': '05.30'}
# 05:30, the summit push's last half hour (clock 23:47 -> 05:47): blue hour, alpenglow on the upper dome, the
# glow low in the north-east (right), a few stars left high up, headlamps below the crater rim, a calm mirror
PAL['dawn'] = dict(
    sky=['#1c2a58', '#2a3b72', '#45578c', '#6f76a2', '#a68ea6', '#dba79c'],
    cloud=['#ffc9b0', '#d79e9e'],
    snow=['#d3d9ee', '#b3bddc', '#939fc6', '#7581ab'],
    glow=['#ffe1cf', '#f7c0b0', '#d9a2aa', '#b08598'],
    rock=['#94798c', '#77627a', '#5b4c64', '#41384c'],
    forest=['#2f4246', '#25363b', '#1c2b31', '#152127', '#0f181c'],
    snag=['#a9a3ae', '#7e7888'],
    meadow=['#5d6848', '#4a543c'],
    water=['#c9a9b2', '#9d93ae', '#737a9c', '#5a6483', '#46506c', '#353e56', '#272e41'],
    bank=['#5a6440', '#475033', '#373f28', '#283020', '#1b2116'],
    lupine=['#7a6cc8', '#5548a0', '#3d3478'],
    brush=['#c84a64', '#8e2a44'],
    lily='#d8d4c8',
    trunk=['#3e3230', '#2a2224'],
    bird='#2a2c38', star='#fff8e6', star2='#c9cce0', win='#ffd27a', lamp='#fff1c2', glint='#ffffff',
)


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.dawn = tod == 'dawn'
        self.P = P = Palette(PAL[tod], protect=PROTECT, keep_apart=[{'rock', 'forest'}, {'snow', 'water'}])
        self.back = np.zeros((H, W), dtype=np.int16)
        paint_sky(P, self.back, SHORE, calm=70)
        self.skyset = set(P.ramp('sky'))
        self.paint_cirrus()
        self.paint_mountain()
        self.paint_forest()
        self.stars = (star_field(17, n=120, ymax=SHORE - 4) if night else
                      [s for s in star_field(17, n=120, ymax=40) if s[2] > 0.8] if self.dawn else None)
        cand = ['water', 'snow', 'rock', 'forest', 'sky', 'cloud'] + (['glow'] if self.dawn else [])
        self.lut = make_lut(P, cand, tint_step=5, mix=0.3, dark=0.94, flatten={'rock': 2})
        self.edge = waterline(P, night=night or self.dawn, seed=41)
        self.fg = np.full((H, W), -1, dtype=np.int16)
        self.paint_bank()
        # dawn: rope teams near the crater rim (clock: summit push 23:47 -> summit 05:47, so at 05:30 the
        # first teams are at progress ~0.96-0.98 on the app route, mapped into this frame in rainier/route.json)
        self.lamps = []
        if self.dawn:
            pts = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rainier', 'route.json')))['points']
            for p in (0.955, 0.961, 0.967, 0.976, 0.982):
                q = min(pts, key=lambda a: abs(a[4] - p))
                self.lamps.append((int(round(q[0])), int(round(q[1]))))

    # ---- high cirrus (ref-1 shows a thin streak; drawn right of the summit so the upper-left title area stays calm)
    def paint_cirrus(self):
        if self.night:
            return
        P, img = self.P, self.back
        cl = P.ramp('cloud')
        sk = P.ramp('sky')
        th_n = vnoise(5)
        for (x0, y0, ln, slope, seed) in ((214, 18, 70, 0.1, 0.0),):
            for i in range(ln):
                x = x0 + i
                y = int(round(y0 - i * slope - 2.5 * math.sin(i / ln * math.pi)))
                e = min(i, ln - 1 - i)
                if e < 3:
                    continue                                            # blunt ends: never a 1-row tail
                v = th_n(i * 0.09 + seed)
                th = 2 + (e > 9) + (v > 0.5 and e > 16)                 # a feather: 2-row ends, a 3-4 row belly
                for j in range(th):
                    if 0 <= x < W and 0 <= y + j < H:
                        img[y + j, x] = cl[1] if (0 < j < th - 1) else sk[4] if j == 0 else sk[3]

    @staticmethod
    def glow_line(x, gn):
        """Dawn: the alpenglow's lower edge (the upper dome, above ~3,700 m), slightly ragged."""
        return 37 + 3 * (gn(x * 0.07) - 0.5) + (x - 180) * 0.04

    # ---- the mountain from the photo trace: snow and firn by value, rock where the photo is warm and grey
    def paint_mountain(self):
        P, img, night = self.P, self.back, self.night
        sn, rk = P.ramp('snow'), P.ramp('rock')
        cls = np.full((H, W), -1, dtype=np.int16)
        for x in range(W):
            for y in range(SKY[x], min(FOREST[x] + 3, SHORE)):
                lum, warm = LUM[y][x], WARM[y][x]
                if lum < 0:
                    lum, warm = LUM[y - 1][x] if y > 0 else 200, WARM[y - 1][x] if y > 0 else 0
                if warm < -40 and y <= SKY[x] + 1:             # skyline pixels blended with sky: take the snow below
                    lum, warm = 240, -5
                lum += 7 - 0.35 * max(0, y - 30)                # late July: a little more snow high up than ref-1's
                if lum >= 234:                                  # September, the lower rock unchanged
                    k = 0
                elif lum >= 214:
                    k = 1 if warm < 2 else 4
                elif lum >= 196:
                    k = 2 if warm < -4 else 4
                elif lum >= 176:
                    k = 3 if warm < -12 else 5
                elif lum >= 146:
                    k = 6
                else:
                    k = 7
                cls[y, x] = k
        # simplify: majority filter (one calm shape per glacier / cleaver), then remove single pixels
        m = cls >= 0
        out = cls.copy()
        for y in range(1, SHORE - 1):
            for x in range(1, W - 1):
                if not m[y, x]:
                    continue
                win = cls[y - 1:y + 2, x - 1:x + 2].ravel()
                win = win[win >= 0]
                v, n = np.unique(win, return_counts=True)
                if n.max() >= 5:
                    out[y, x] = v[n.argmax()]
        cls = out
        despeckle(cls, mask=m, passes=2)
        # Little Tahoma: a lit east-south face (left) and a shaded face (right) of dark andesite, two snow gullies
        for x in range(280, 309):
            for y in range(SKY[x], min(SHORE, SKY[x] + 12)):
                if cls[y, x] < 0 and y < FOREST[x] + 3:
                    cls[y, x] = 5
                if y <= LT_Y + abs(x - LT_X) * 1.1 + 7 and cls[y, x] >= 0:
                    cls[y, x] = 5 if x < LT_X else 6 if x < LT_X + 6 else 7
        for (x0, y0, dx, ln) in ((292, 44, -0.6, 6), (297, 44, 0.45, 5), (287, 47, -0.4, 4)):
            for k in range(ln):
                xx, yy = int(round(x0 + dx * k)), y0 + k
                if cls[yy, xx] >= 0:
                    cls[yy, xx] = 1 if x0 < LT_X else 2
        m = cls >= 0
        lutk = [sn[0], sn[1], sn[2], sn[3], rk[0], rk[1], rk[2], rk[3]]
        gl = P.ramp('glow') if self.dawn else None
        gn = vnoise(77)
        for y in range(SHORE):
            for x in range(W):
                if cls[y, x] >= 0:
                    img[y, x] = lutk[cls[y, x]]
                    # dawn: alpenglow on the upper dome (above ~3,700 m), the lower mountain still in blue shade
                    if gl is not None and cls[y, x] < 4 and y < self.glow_line(x, gn):
                        img[y, x] = gl[cls[y, x]]
        # the skyline rim: lit snow on the dome, the rock's own light step on the dark summits (Little Tahoma)
        for x in range(W):
            y = SKY[x]
            if y < SHORE and cls[y, x] >= 0:
                k = cls[y, x]
                lit = gl[0] if (gl is not None and y < self.glow_line(x, gn)) else sn[0]
                img[y, x] = lit if k < 4 else rk[max(0, k - 4 - 1)]
        self.cls = cls
        self.mountain_mask = m

    # ---- the forest wall: subalpine fir and mountain hemlock spires climbing the ridge, white snags
    def paint_forest(self):
        P, img, night = self.P, self.back, self.night
        fr = P.ramp('forest')
        r = rng(7)
        ed = vnoise(8)
        # the canopy line: the photo's forest edge (x >= 50); left of the photo, the ridge carries on flat
        top = FOREST.astype(float).copy()
        for x in range(0, 52):
            top[x] = 70 + 2.0 * (ed(x * 0.12) - 0.5) + (52 - x) * 0.02
        # smooth the traced edge lightly (the spires are drawn, not traced)
        sm = top.copy()
        for x in range(2, W - 2):
            sm[x] = np.median(top[x - 2:x + 3])
        self.canopy = sm
        # body of the wall (dark: the gaps between crowns are shade)
        for x in range(W):
            for y in range(int(round(sm[x])) + 2, SHORE):
                d = (y - sm[x]) / max(1.0, SHORE - sm[x])
                img[y, x] = fr[3] if d < 0.75 else fr[4]
        # rows of spires, far (up the ridge, small, lighter) to near (the shore, ~23 px = 18 m at 300 m);
        # each row's tips stand above the row behind, so only the crowns' upper halves read
        rows = [(0.0, 6, fr[2], fr[0], fr[3]), (0.22, 8, fr[2], fr[0], fr[3]), (0.45, 11, fr[2], fr[1], fr[4]),
                (0.68, 15, fr[3], fr[1], fr[4]), (0.93, 21, fr[3], fr[1], fr[4])]
        snag_x = []   # c3: the white snags read as poles standing in the wall (lead review); removed
        gap = vnoise(10)
        for ri, (u, hgt, body, lit, shade) in enumerate(rows):
            x = -2 + r.random() * 3
            while x < W + 2:
                xi = int(x)
                h = hgt * (0.7 + 0.6 * r.random())
                if 0 <= xi < W and gap(x * 0.13 + ri * 17) > 0.15:
                    base = sm[xi] + 3 + u * (SHORE - 1 - sm[xi] - 3) + (r.random() - 0.5) * 2
                    sp = r.random()
                    species = 'hemlock' if sp < 0.28 else 'silver' if sp < 0.4 else 'fir'
                    self.spire(img, xi, int(round(base)), int(round(h)), species, lit, body, shade, r,
                               edge_frac=0.65)
                x += max(2.0, h * 0.42) * (0.7 + 0.8 * r.random())
            for sx, su in snag_x:   # white snags (dead trunks) among the rows, some topped by younger trees
                if not (u - 0.1 < su <= u + 0.1):
                    continue
                base = int(SHORE - 2 - (1 - su) * 30)
                hh = int(8 + su * 12 + r.random() * 5)
                lean = 1 if r.random() < 0.3 else 0
                for k in range(hh):   # a 2-px trunk: lit left, grey right; the broken top 1 px only for 2 rows
                    xx = sx + (lean if k > hh * 0.6 else 0)
                    img[base - k, xx] = P('snag', 0) if k > hh * 0.35 else P('snag', 1)
                    if k < hh - 2:
                        img[base - k, xx + 1] = P('snag', 1)
                img[base - int(hh * 0.7), sx - 1] = P('snag', 1)          # broken branch stubs
                if hh > 14:
                    img[base - int(hh * 0.45), sx + 2] = P('snag', 1)
        # the far shore: sedge meadow in patches of varied length and height (rounded ends) under the trees,
        # interrupted by tree feet reaching the water
        mn = vnoise(9)
        mn2 = vnoise(12)
        for xx in range(W):
            v = 2.4 * mn(xx * 0.11) + 1.1 * mn2(xx * 0.43) - 1.2
            hcol = int(max(0, min(3, v)))
            for j in range(hcol):
                img[SHORE - 1 - j, xx] = P('meadow', 0) if j == hcol - 1 and mn2(xx * 0.9 + 5) > 0.3 else P('meadow', 1)

    def spire(self, img, x, base, h, species, lit, body, shade, r, edge_frac=0.5):
        """A narrow conifer spire: subalpine fir (dense narrow cone) or mountain hemlock (nodding tip);
        lit left edge and shaded right edge on the upper part only (the lower trunk zone sits in the wall's
        own shade), tiers of branches stepping out every 2-3 rows."""
        if h < 3:
            return
        # each tree its own: width, tier rhythm, crown curve, a lean of the top, and the odd broken/double leader
        wf = 0.75 + 0.55 * r.random()
        phase = int(r.random() * 3)
        curve = 0.65 + 0.45 * r.random()
        kind = r.random()
        lean = (1 if r.random() < 0.5 else -1) if kind < 0.25 else 0
        wmax = max(1.0, h * (0.2 if species == 'silver' else 0.15) * wf)
        for k in range(h):
            y = base - k
            if y < 0 or (kind > 0.9 and h > 9 and k > h * 0.82):
                break
            f = 1 - k / h
            half = wmax * f ** curve
            if (k + phase) % 3 == 1 and k < h - 2 and h > 8:
                half += 0.6                                         # a branch tier
            hw = int(round(half))
            if k < h - 2:
                hw = max(hw, 1)                                     # a 1-px leader for 2 rows at most
            edges = k >= h * (1 - edge_frac) and hw >= 2            # narrow tiers stay one flat colour
            cx = x + (lean if k > h * 0.7 else 0)
            for dx in range(-hw, hw + 1):
                xx = cx + dx
                if 0 <= xx < W:
                    c = body
                    if edges and hw > 0 and dx <= -hw + 1:
                        c = lit                                      # a 2-px lit side (no 1-px combing)
                    elif edges and dx == hw and hw > 0 and (k + phase) % 3 != 2:
                        c = shade                                    # the shade edge broken at every tier
                    img[y, xx] = c
        tip = base - h
        x = x + lean
        if species == 'hemlock' and tip - 1 >= 0 and x + 1 < W:
            img[tip, x] = body
            img[tip, x + 1] = body                                   # the nodding leader
        elif 0.25 <= kind < 0.33 and h > 9 and tip + 1 >= 0 and x + 1 < W:
            img[tip + 1, x + 1] = body                               # a forked (double) leader
            img[tip, x - 1 if x > 0 else x] = body
        elif kind > 0.9 and h > 9:
            pass                                                     # a broken, flat top
        elif tip >= 0:
            img[tip, x] = body

    def near_fir(self, img, x, base, h, r):
        """A young subalpine fir on the near bank, drawn in drooping branch tiers: each tier widest at its
        foot, lit on the left (two steps), darkest on the right, the trunk showing at the base."""
        P = self.P
        fr, tk = P.ramp('forest'), P.ramp('trunk')
        for k in range(3):
            put(img, x, base - k, tk[1] if k else tk[0])
        tier = 5
        for k in range(3, h):
            y = base - k
            f = 1 - (k - 3) / (h - 3)
            pos = (k - 3) % tier                                     # 0 = the foot of a tier (widest)
            half = (h * 0.17) * f ** 0.85 * (1.0 - 0.12 * pos) + 0.4
            hw = int(round(half))
            for dx in range(-hw, hw + 1):
                if dx < -hw + 1 + (hw > 3):
                    c = fr[1]
                elif dx < 0:
                    c = fr[2]
                elif dx < hw - (hw > 2):
                    c = fr[3]
                else:
                    c = fr[4]
                if pos == 0 and abs(dx) == hw and hw > 1:
                    c = fr[3] if dx < 0 else fr[4]                   # the drooping branch tip
                put(img, x + dx, y, c)
        put(img, x, base - h, fr[2])

    # ---- the near bank: sedge and heather spit at the left with lupine and paintbrush, a young fir and
    #      huckleberry at the right; the middle stays open so the mountain's reflection shows (ref-1)
    def paint_bank(self):
        P, f, night = self.P, self.fg, self.night
        bk = P.ramp('bank')
        nz = vnoise(31)
        self.bank_top = {}
        for x in range(W):
            if x < 118:
                t = 176 + (x / 118) ** 1.8 * 30 + 2.2 * (nz(x * 0.08) - 0.5)
            elif x > 238:
                t = 206 - ((x - 238) / 82) ** 0.7 * 26 + 2.0 * (nz(x * 0.08 + 9) - 0.5)
            else:
                continue
            t = int(round(t))
            if t >= H:
                continue
            self.bank_top[x] = t
            for y in range(t, H):
                d = y - t
                f[y, x] = bk[0] if d == 0 else bk[1] if d < 3 else bk[2] if d < 7 else bk[3]
            if nz(x * 0.21 + 30) > 0.62 and t + 1 < H:
                f[t + 1, x] = bk[3]                                  # heather tufts darker in the sedge
        # the bank's wet foot: a dark row where it meets the water
        for x, t in self.bank_top.items():
            pass
        self.flowers = []
        r = rng(33)
        xs = sorted(self.bank_top)
        # sedge and heather: dark-footed blades in clumps of varied width and height, lit tips
        for i in range(45):
            x = xs[int(r.random() * len(xs))]
            t = self.bank_top[x]
            gy = min(H - 1, t + 2 + int(r.random() * max(1, H - t - 3)))
            hh = 2 + int(r.random() * (2 + (gy - 175) / 10))
            wd = 2 + int(r.random() * 4)
            for j in range(wd):
                xx = x + j
                hj = max(1, hh - int(r.random() * 3))
                if xx in self.bank_top and gy - hj > self.bank_top[xx]:
                    for k in range(hj):
                        f[gy - k, xx] = bk[0] if k == hj - 1 and (j + i) % 3 else bk[2] if k < hj - 1 else bk[1]
        # flowers in drifts (lupine in sweeps, paintbrush in small groups, lilies scattered), larger near
        drifts = [(18, 'lupine', 14, 9), (52, 'lupine', 12, 7), (88, 'brush', 9, 5), (34, 'brush', 6, 4),
                  (70, 'lily', 10, 4), (262, 'lupine', 8, 6), (281, 'brush', 5, 3), (314, 'lupine', 5, 4),
                  (6, 'lily', 6, 3), (100, 'lupine', 6, 4)]
        for cx, kind, spread, n in drifts:
            for i in range(n):
                x = int(round(cx + (r.random() - 0.5) * 2 * spread))
                if x not in self.bank_top:
                    continue
                t = self.bank_top[x]
                gy = min(H - 1, t + 2 + int(r.random() * max(1, min(14, H - t - 2))))
                scale = 0.7 + (gy - 172) / 33 * 1.1
                if kind == 'lupine':
                    h = max(5, int(round((7 + r.random() * 5) * scale)))
                elif kind == 'brush':
                    h = max(4, int(round((4 + r.random() * 3) * scale)))
                else:
                    h = max(3, int(round((3 + r.random() * 2) * scale)))
                self.flowers.append((kind, x, gy, h, r.random()))
        self.flowers.sort(key=lambda a: a[2])
        # a gravel spit with pale andesite stones at the water's edge (ref-1, lower left)
        sr = P.ramp('snag')
        for sx, w, h in ((9, 4, 2), (17, 3, 2), (27, 5, 3), (40, 3, 2), (49, 2, 1)):
            t = self.bank_top.get(sx)
            if t is None:
                continue
            for i in range(w):
                for j in range(h):
                    yy, xx = t + 1 + j - (1 if 0 < i < w - 1 and j == 0 else 0), sx + i
                    if yy < H:
                        f[yy, xx] = sr[0] if (j == 0 and i < w - 1) else sr[1]
                if t + 1 + h < H:
                    f[t + 1 + h, sx + i] = bk[3]                       # its shadow in the sedge
        # a young subalpine fir on the right bank (4 m at ~15 m: about 40 px), and huckleberry around it
        fr = P.ramp('forest')
        self.near_fir(f, 296, self.bank_top[296] + 3, 46, r)
        self.near_fir(f, 311, self.bank_top[311] + 3, 27, r)
        for hx in (252, 262, 276, 284, 318):
            if hx not in self.bank_top:
                continue
            ht = self.bank_top[hx]
            for dx in range(-3, 4):
                hh = 3 - abs(dx) + (1 if dx == 0 else 0)
                for k in range(hh):
                    yy = ht + 1 - k
                    if 0 <= hx + dx < W and yy < H:
                        f[yy, hx + dx] = bk[1] if k == hh - 1 else bk[2]

    def draw_flowers(self, img, fi):
        P = self.P
        ph = 2 * math.pi * fi / NF
        for kind, x, gy, h, sd in self.flowers:
            lean = int(round(0.9 * math.sin(ph * 2 + sd * 6.283)))     # a breeze: 1 px sway, two cycles per loop
            if kind == 'lupine':
                # stem and the flower spike: purple whorls on the upper half, pale bud tip
                for k in range(h):
                    xx = x + (lean if k > h // 2 else 0)
                    yy = gy - k
                    if not (0 <= xx < W and 0 <= yy < H):
                        continue
                    if k < h // 2:
                        img[yy, xx] = P('bank', 2)
                    else:
                        img[yy, xx] = P('lupine', 0) if (k % 2 == 0) else P('lupine', 1)
                        if k % 2 == 1 and k < h - 1 and xx + 1 < W:
                            img[yy, xx + 1] = P('lupine', 2)
                if 0 <= x - 1 < W and gy < H:
                    img[gy, x - 1] = P('bank', 1)                          # palmate leaves at the foot
                    if x + 1 < W:
                        img[gy, x + 1] = P('bank', 1)
            elif kind == 'brush':
                for k in range(h):
                    xx = x + (lean if k == h - 1 else 0)
                    yy = gy - k
                    if 0 <= xx < W and 0 <= yy < H:
                        img[yy, xx] = P('bank', 2) if k < h - 2 else P('brush', 0) if k == h - 1 else P('brush', 1)
                if 0 <= x + 1 < W and 0 <= gy - h + 1 < H:
                    img[gy - h + 1, x + 1] = P('brush', 1)
            else:   # avalanche lily / bistort: a pale nodding head on a short stem
                for k in range(h):
                    yy = gy - k
                    if 0 <= x < W and 0 <= yy < H:
                        img[yy, x] = P('bank', 2)
                if 0 <= gy - h < H and 0 <= x < W:
                    img[gy - h, x] = P('lily')
                    if x + 1 < W:
                        img[gy - h, x + 1] = P('lily')

    def ripples(self, img, fi):
        """A light breeze on the lower lake (the mirror stays calm near the far shore, ref-1): sparse sky-lit
        ripple dashes, a few per 80 px per row, drifting exactly one period per loop (seamless)."""
        wr = self.P.ramp('water')
        r = rng(23)
        per = 80
        for y in range(SHORE + 30, H):
            dy = y - SHORE - 30
            n = 1 if dy < 25 else 2
            for k in range(n):
                s, on = int(r.random() * per), r.random() < 0.35 + dy * 0.008
                ln = 2 + int(r.random() * (2 + dy / 14))
                if not on:
                    continue
                drift = (fi * per // NF) * (1 if (y // 2) % 2 else -1)
                c = wr[1] if not self.night else wr[2]
                for x0 in range(-per, W + per, per):
                    for j in range(ln):
                        xx = x0 + s + j + drift
                        if 0 <= xx < W:
                            img[y, xx] = c

    def frame(self, fi):
        # mark(name, img) closes a stage for the app exporter (no-op otherwise): same names, same order every frame
        P, night, dawn = self.P, self.night, self.dawn
        img = self.back.copy()
        mark('land', img)
        if dawn:
            draw_stars(P, img, self.stars, fi, NF, below=SKY, sky=self.skyset)
            cx, cy = CAMP_MUIR
            img[cy, cx] = P('win')                                # the hut; the teams have left
            for j, (x, y) in enumerate(self.lamps):               # headlamps of two rope teams below the rim
                if ((fi // 6) + j * 3) % 8 != 5:
                    img[y, x] = P('win')
        elif night:
            draw_stars(P, img, self.stars, fi, NF, below=SKY, sky=self.skyset)
            # Camp Muir (3100 m): the stone hut's window and the climbers' tents and headlamps around it; the
            # summit push starts near midnight (clock keyframe 23:47), so at 21:00 the camp is still lit
            cx, cy = CAMP_MUIR
            img[cy, cx] = P('win')
            img[cy, cx + 1] = P('lamp')
            for j, (dx, dy) in enumerate(((-3, 1), (3, 0), (5, 1))):
                if ((fi // 6) + j * 2) % 4 != 3:
                    img[cy + dy, cx + dx] = P('lamp') if j != 1 else P('win')
        else:
            # a Clark's nutcracker pair crossing low over the far shore, once per loop (off-screen at the seam),
            # grey birds against the dark forest wall below the title area
            draw_birds(img, P('snag', 1), fi, NF, 86, flock=((0, 0), (-8, 2)), x_from=-12, x_to=W + 30, ymax=SHORE - 3)
        mark('lights-birds', img)
        upper = img.copy()
        paint_lake(P, img, upper, SHORE, self.lut, fi, NF, edge=self.edge, night=night, calm=H,
                   ripple_seed=21, shimmer=0.3, shimmer_grow=0.03)                   # marks 'water'
        self.ripples(img, fi) if not dawn else None                # the mirror is calm at first light
        if night or dawn:   # Camp Muir's lights repeat as a broken streak in the calm water
            cx, cy = CAMP_MUIR
            ry = 2 * SHORE - cy - 1
            for k in range(-4, 5):
                if (k + fi // 4) % 3 != 0 and 0 <= ry + k < H:
                    img[ry + k, cx] = P('lamp') if abs(k) < 2 else P('water', 0)
        mark('water-detail', img)
        m = self.fg >= 0
        img[m] = self.fg[m]
        mark('foreground', img)
        self.draw_flowers(img, fi)
        mark('flowers', img)
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--loop', action='store_true')
    ap.add_argument('--export', default=None, help='write the app layer folder (summit-pixel-layers/1) here')
    ap.add_argument('--check', action='store_true', help='with --export: recompose every loop frame from the files')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.export:
        print('export', export_scene(lambda tod: Scene(tod), {'noon': 'noon', 'night': 'night', 'dawn': 'dawn'},
                                     a.export, NF, FRAME_MS, check=a.check))
    stats = {}
    for tod in ('noon', 'night', 'dawn'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = save_still(sc.P, f0, a.out, PEAK, HOURS[tod])
        stats[tod] = dict(palette_entries=len(sc.P.cols), colours_in_frame=int(len(np.unique(f0))),
                          check=check_png(app, sc.P))
        if a.loop and tod != 'dawn':
            raw = [sc.frame(fi) for fi in range(NF)]
            steps = [int((raw[(i + 1) % NF] != raw[i]).sum()) for i in range(NF)]
            stats[tod]['loop_seam_pixels'] = int((sc.frame(NF) != f0).sum())
            stats[tod]['seam_step_pixels'] = steps[-1]
            stats[tod]['step_pixels_median_max'] = [int(np.median(steps)), max(steps[:-1])]
            name = f'b-pixel-{PEAK}-loop.gif' if tod == 'noon' else f'b-pixel-{PEAK}-night-loop.gif'
            save_gif(sc.P, raw, os.path.join(a.out, name), frame_ms=FRAME_MS)
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
