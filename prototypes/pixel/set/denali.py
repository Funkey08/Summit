"""Denali (6,190 m) from Reflection Pond by Wonder Lake (713 m), detailed pixel art, Track B set.

Late August (the scene note): the massif white above the brown-grey foothills, the braided McKinley River's gravel
bar, red and gold shrub tundra with thin black spruce, and the pond mirroring the whole massif (ref-1).
Noon and a designed moonlit night. Native 320x205, one indexed palette per time of day, shown x4.
Profile traced from ref-1 (the exact viewpoint), scaled 1.25x about the summit for the app's narrower view.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/denali.py --out <dir> [--loop]
"""
import json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixlib                    # noqa: E402
from pixlib import W, H, rng, vnoise, put, Palette, paint_sky, paint_orb, star_field, draw_stars, \
    cloud_sprite, blit, make_lut, paint_lake, waterline, draw_birds, tree   # noqa: E402

PEAK = 'denali'
FRAME_MS, NF = 90, 72            # 90 ms frames (11.1 fps), 72 frames = 6.48 s
WY = 142                      # the pond's waterline row
LB = 120                      # bottom of the massif / foothills band (the gravel bar starts here)

PAL = {
    'day': dict(
        sky=['#2f6cc0', '#3c7bcb', '#4c8bd4', '#629bdc', '#7aaee3', '#98c2ea'],
        cloud=['#ffffff', '#e3eaf3', '#bccadb', '#98abc4'],
        snow=['#fbfcfe', '#e2eaf4', '#bccbe1', '#93a6c8'],         # sunlit snow -> blue-grey basins
        rock=['#6d6870', '#4f4b55', '#38353f'],                     # dark ribs on the steep faces
        hfar=['#a09aa8', '#857f90', '#6c6779'],                     # far foothills: grey-violet
        hill=['#9c7a5c', '#80624a', '#664e3d', '#4f3d32'],          # near foothills: brown/rust
        gravel=['#c9c3b6', '#a7a196'],                              # McKinley River bar
        flat=['#7d7a46', '#666539', '#4f512e'],                     # far taiga flats (green-brown)
        red=['#c4502e', '#9c3a24', '#6f2a1c'],                      # dwarf birch, bearberry
        gold=['#e0b43c', '#b88a2a'],                                # willow
        grass=['#b9c46a', '#8f9a4e'],                               # sedge at the shore
        spruce=['#3a4630', '#283224', '#1b2219'],
        water=['#b0cbe6', '#86aed8', '#6795c6', '#4f80b5', '#3e6ca0', '#305a8b', '#244874'],
        bird='#2a2a30', moon='#fffbea', star='#ffffff', star2='#ffffff', glint='#ffffff',
    ),
    'night': dict(
        sky=['#03060f', '#060c1c', '#0a132b', '#0f1b3a', '#152449', '#1d2f58'],
        cloud=['#6f7ca2', '#56628a', '#414c72', '#2f385a'],
        snow=['#d5def2', '#aab8db', '#7f8dbb', '#5d6a9a'],          # moonlit snow, cool
        rock=['#2c3150', '#23273f', '#1a1d30'],
        hfar=['#353a5c', '#2a2f4d', '#22263f'],
        hill=['#272a3e', '#1f2233', '#181a28', '#121420'],
        gravel=['#4a5170', '#3a405c'],
        flat=['#1b1f26', '#161a20', '#11141a'],
        red=['#2e1d24', '#24171d', '#1a1116'],
        gold=['#35302a', '#2a2620'],
        grass=['#2c3328', '#222820'],
        spruce=['#0f1310', '#0b0e0c', '#070908'],
        water=['#3d5384', '#2e4170', '#23345e', '#1b2a4e', '#152242', '#101b36', '#0b142a'],
        bird='#8d97b8', moon='#f6f1dc', star='#fff8e6', star2='#8f9cc4', glint='#f6f1dc',
    ),
}
HOURS = {'day': '12.00', 'night': '21.00'}

# ref-1 traced: photo (x, y) of the skyline, 960x740 frame; mapped to native by 1.25 x 1/3 about the summit
REF1 = [(-100, 345), (0, 330), (40, 318), (110, 300), (125, 300), (150, 312), (200, 322), (230, 300), (260, 292),
        (300, 305), (345, 312), (360, 295), (390, 280), (420, 265), (440, 262), (470, 255), (520, 240),
        (555, 232), (575, 236), (590, 240), (610, 239), (625, 242), (660, 262), (700, 285), (740, 305),
        (790, 330), (800, 338), (850, 345), (885, 336), (900, 334), (940, 332), (1060, 345)]
S = 0.48
SUMX, SUMY = 186, 40


def to_native(px, py):
    return SUMX + (px - 555) * S, SUMY + (py - 232) * S


MASSIF = [to_native(*p) for p in REF1]
# local tops the spurs fan from (native): left peaks, the North-west buttress, South Peak, North Peak, right
TOPS = [to_native(*p) for p in ((118, 300), (260, 292), (360, 295), (440, 262), (555, 232), (610, 239),
                               (900, 334))]
# foothills (ref-1: grey-violet far ridges, rust-brown near ridges with snow streaks in gullies)
HFAR = [(-5, 100), (10, 94), (22, 99), (30, 97), (46, 106), (66, 93), (78, 98), (90, 96), (104, 107),
        (116, 103), (134, 99), (146, 104), (160, 108), (182, 96), (196, 101), (204, 99), (222, 108), (236, 104),
        (256, 94), (270, 100), (284, 98), (300, 106), (316, 97), (325, 99)]
HNEAR = [(-5, 110), (14, 105), (36, 113), (52, 122), (70, 122), (92, 109), (110, 114), (126, 112), (146, 122),
         (166, 122), (184, 111), (204, 107), (228, 116), (244, 122), (262, 122), (280, 112), (300, 106),
         (325, 113)]


def peaks_of(pts):
    """Local tops of a ridge polyline: the points its spurs fall from."""
    return [p for i, p in enumerate(pts) if 0 < i < len(pts) - 1 and p[1] < pts[i - 1][1] and p[1] < pts[i + 1][1]]


def ridge(pts, jitter, seed, freq):
    xs = np.arange(W) + 0.5
    px, py = zip(*pts)
    y = np.interp(xs, px, py)
    n = vnoise(seed)
    return y + (n(xs * freq) - 0.5) * jitter


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'spruce'}, {'snow', 'cloud'}, {'hill', 'red'},
                                                    {'flat', 'spruce'}])
        img = np.zeros((H, W), dtype=np.int16)
        paint_sky(P, img, 100, calm=70)
        self.skyset = set(P.ramp('sky'))
        if night:     # a waxing moon high over Foraker's side, outside the title corner
            paint_orb(P, img, 286, 22, 4.6, crescent=True, colour='moon')
        r = rng(19)
        # fair-weather cumulus high on the right (none in the title corner), and the cloud belt low on the
        # massif's flanks with the summit clear (notes): standing still, they are orographic
        self.clouds_back = [(cloud_sprite(P, r, 46, 11), 232, 14), (cloud_sprite(P, r, 28, 8), 292, 34)]
        self.clouds_belt = [(cloud_sprite(P, r, 44, 12), -10, 80), (cloud_sprite(P, r, 36, 10), 262, 84)]
        for spr, x, y in self.clouds_back:
            blit(img, spr, x, y)
        self.base = img
        self.paint_massif()
        for spr, x, y in self.clouds_belt:
            blit(self.base, spr, x, y)
        self.paint_foothills()
        self.paint_lowland()
        self.paint_shore()
        self.stars = star_field(71, n=110, ymax=96) if night else []
        self.lut = make_lut(P, ['water', 'snow', 'rock', 'hfar', 'hill', 'spruce', 'sky', 'cloud', 'red'],
                            tint_step=4, mix=0.22, dark=0.95)
        self.edge = waterline(P, night=night)

    # ---------------------------------------------------------------- the massif
    def paint_massif(self):
        P, img = self.P, self.base
        snow, rock = P.ramp('snow'), P.ramp('rock')
        top = ridge(MASSIF, 1.0, 5, 0.7)
        self.top = top
        jit = vnoise(6)
        sl = vnoise(7)
        mask = np.zeros((H, W), bool)
        for x in range(W):
            t = int(math.ceil(top[x]))
            # the nearest top (by x) owns the column's spurs
            tx, ty = min(TOPS, key=lambda p: abs(p[0] - x) + 0.6 * p[1])
            for y in range(max(0, t), LB):
                mask[y, x] = True
                d = y - t
                ang = math.degrees(math.atan2(x + 0.5 - tx, max(1.0, y + 0.5 - ty + 3)))
                ang += (jit(y * 0.3 + x * 0.04) - 0.5) * 24
                # broad faces: wide sectors (no paper folds), lit (left-facing, east light in ref-1) / shade
                sec = int(math.floor((ang + 200) / 46))
                k = 0 if sec % 2 == 0 else 1
                b1 = 8 + 24 * sl(x * 0.03 + 5)              # the shade line wanders: no contour bands
                if d > b1:
                    # lower walls: lit spur ridges running down the face with blue-grey basins between (ref-1),
                    # widths 6-14 px, edges drifting with depth so they are not ruled columns
                    rib = sl(x * 0.085 + y * 0.035 + 17)
                    k = 1 if rib > 0.5 else 2
                    if d > b1 + 14 + 8 * sl(x * 0.07 + 40):
                        k += 1
                    k = min(3, k)
                    img[y, x] = snow[k]
                    continue
                if d > 10**9:
                    k += 1                              # the lower walls and basins sit in blue-grey shade
                if d > b1 + 14 + 8 * sl(x * 0.07 + 40):
                    k = min(3, k + 1)
                img[y, x] = snow[min(3, k)]
        # shadowed couloirs and basins (ref-1): wedges that start narrow just under a ridge and widen down the
        # face into the shaded lower walls, edges ragged; the ridges between stay lit (no paper folds)
        cq = vnoise(11)
        for ax, ln, wd, lean, off in ((178, 40, 6, -0.3, 2), (204, 34, 5, 0.2, 2), (150, 30, 5, -0.35, 2),
                                      (236, 26, 4, 0.4, 2)):
            ay = int(math.ceil(top[ax])) + off
            for i in range(ln):
                y = ay + i
                t = i / ln
                hw = wd * (0.35 + 0.65 * t ** 0.8) * (0.75 + 0.5 * cq(y * 0.25 + ax))
                cx = ax + lean * i + (cq(y * 0.15 + ax * 3) - 0.5) * 3
                for x in range(int(cx - hw), int(cx + hw) + 1):
                    if not (0 <= x < W and 0 <= y < H) or not mask[y, x] or y < top[x] + 3:
                        continue
                    u = (x + 0.5 - cx) / max(1.0, hw)
                    img[y, x] = snow[3] if (u < -0.4 and t < 0.6) else snow[2]
        self.mask = mask
        pixlib.despeckle(img, mask)
        return
        for cx, cy, rx, ry in ((166, 60, 11, 7), (204, 58, 9, 6), (236, 70, 9, 5), (128, 70, 9, 5),
                               (98, 76, 7, 4)):
            for y in range(int(cy - ry), int(cy + ry) + 1):
                for x in range(int(cx - rx) - 2, int(cx + rx) + 3):
                    if not (0 <= x < W and 0 <= y < H) or not mask[y, x] or y < top[x] + 3:
                        continue
                    nx = (x + 0.5 - cx) / (rx * (0.85 + 0.3 * cq(y * 0.4 + cx)))
                    ny = (y + 0.5 - cy) / ry
                    if ny < 0:
                        ny *= 1.3                           # a steeper headwall above
                    rr = nx * nx + ny * ny
                    if rr > 1:
                        continue
                    img[y, x] = snow[3] if (ny < -0.25 and nx > -0.5) else snow[2] if ny < 0.35 else snow[1]
        # the snow thins above the foothills: broken rock behind their crests (no castellated teeth)
        bot = vnoise(8)
        hf_top = ridge(HFAR, 2.0, 32, 0.35)
        for x in range(W):
            base = hf_top[x] - 3 - bot(x * 0.05) * 6
            for y in range(int(math.ceil(base)), LB):
                if mask[y, x] and y > top[x] + 3:
                    img[y, x] = rock[0] if y < base + 2 else rock[1]
        self.mask = mask
        pixlib.despeckle(img, mask)
        return
        # (cycle 2 flutes, removed in cycle 3: they read as 1-px white scratches)
        from pixlib.features import hero_flutes
        for (sx, sy), n, seed in (((SUMX, SUMY), 8, 5), (TOPS[5], 5, 6)):
            hero_flutes(img, mask, (sx, sy), snow[0], snow[2], n=n, spread=1.1, seed=seed, start=3,
                        length=(0.35, 0.8), reach=50, light='left', only=set(snow))
        bot = vnoise(8)
        band = np.zeros(W)
        hf_top = ridge(HFAR, 2.0, 32, 0.35)
        hfc = P.ramp('hfar')
        r = rng(9)
        teeth = []                                     # rock spurs pointing up into the snow: (x0, w, h, lean)
        x = -4
        while x < W + 4:
            w = 6 + int(r.random() * 9)
            tall = 150 < x < 245 and r.random() < 0.45  # the steep headwalls under the summit: higher spurs
            h = (4 + r.random() * 4) if tall else (1 + r.random() * 3)
            teeth.append((x, w, h, (r.random() - 0.5) * 1.6))
            x += int(w * 0.8)
        for x in range(W):
            # the snow thins above the foothills: a thin rock band behind their crest, with pointed spurs
            base = hf_top[x] - 2 - bot(x * 0.08) * 3
            for (x0, w, h, lean) in teeth:
                for y in range(int(base - h) - 1, int(base) + 1):
                    if y < 0:
                        continue
                    # a triangle leaning with the slope: half width shrinks toward its tip
                    f = (base - y) / max(1.0, h)
                    cx = x0 + w / 2 + lean * (base - y)
                    half = (w / 2) * (1 - f)
                    if abs(x + 0.5 - cx) <= half and mask[y, x] and y > top[x] + 3:
                        img[y, x] = hfc[1] if x + 0.5 < cx else rock[0]
            for y in range(int(math.ceil(base)), LB):
                if mask[y, x]:
                    img[y, x] = rock[0] if y < base + 2 else rock[1]
        self.mask = mask
        pixlib.despeckle(img, mask)

    # ---------------------------------------------------------------- foothills and glaciers
    def paint_foothills(self):
        P, img = self.P, self.base
        hf, hn, snow = P.ramp('hfar'), P.ramp('hill'), P.ramp('snow')
        jit = vnoise(31)
        far = ridge(HFAR, 1.2, 32, 0.35)
        near = ridge(HNEAR, 1.2, 33, 0.3)
        pf, pn = peaks_of(HFAR), peaks_of(HNEAR)

        def lit_at(x, y, pk, lean):
            # the spur from the nearest top runs down and slightly right; the face left of it takes the light
            best = min(pk, key=lambda p: abs(x + 0.5 - (p[0] + lean * (y - p[1]))))
            return x + 0.5 < best[0] + lean * (y - best[1]) + (jit(y * 0.3 + best[0]) - 0.5) * 2
        for x in range(W):
            # far grey-violet foothills: lit / shade faces split along each top's spur
            t = int(math.ceil(far[x]))
            for y in range(t, LB):
                d = y - t
                lit = lit_at(x, y, pf, 0.35)
                k = (0 if d < 5 else 1) if lit else (1 if d < 3 else 2)
                img[y, x] = hf[k]
        # late-August snow left in the gullies under the higher tops: tapering streaks on the shade side
        for gx, gy in pf:
            if gy > 98:
                continue
            for i in range(6):
                w = 2 if i < 4 else 1
                xx = int(gx + 1 + i * 0.5)
                for dx in range(w):
                    put(img, xx + dx, int(gy) + 2 + i, snow[2])
        for x in range(W):
            # near brown-violet foothills overlapping the far ones, valleys between them
            t2 = int(math.ceil(near[x]))
            for y in range(t2, LB):
                d = y - t2
                lit = lit_at(x, y, pn, 0.5)
                k = (0 if d < 3 else 1) if lit else (1 if d < 2 else 2)
                if d > 7:
                    k = min(3, k + 1)
                img[y, x] = hn[k]
        pixlib.despeckle(img, np.ones((H, W), bool))
        return
        for x in range(W):
            # far grey-violet foothills: lit / shade facets by their own spurs
            t = int(math.ceil(far[x]))
            px, py = min(HFAR, key=lambda p: abs(p[0] - x))
            for y in range(t, LB):
                d = y - t
                lit = (x < px) == (jit(y * 0.2 + x * 0.1) < 0.75)
                k = 0 if (lit and d < 6) else 1
                if d > 7:
                    k = 2 if not lit else 1
                img[y, x] = hf[k]
        # late-August snow left in a few gullies: tapering streaks slanting down from just under the crest
        for gx, ln, s in ((52, 6, 1), (150, 5, -1), (262, 6, 1)):
            t = int(math.ceil(far[gx]))
            for i in range(ln):
                w = 3 if i < 2 else 2 if i < ln - 1 else 1
                xx = gx + s * (i // 2)
                for dx in range(w):
                    img[t + 2 + i, xx + dx] = snow[2] if dx == 0 else snow[3]
        for x in range(W):
            # near rust-brown foothills
            t2 = int(math.ceil(near[x]))
            qx, qy = min(HNEAR, key=lambda p: abs(p[0] - x))
            for y in range(t2, LB):
                d = y - t2
                lit = x < qx
                k = (0 if lit else 1) if d < 3 else (1 if lit else 2)
                if d > 6:
                    k = 3 if not lit else 2
                img[y, x] = hn[k]
        pixlib.despeckle(img, np.ones((H, W), bool))

    # ---------------------------------------------------------------- lowland: gravel bar, taiga flats
    def paint_lowland(self):
        P, img = self.P, self.base
        gr, fl, sp = P.ramp('gravel'), P.ramp('flat'), P.ramp('spruce')
        wt = P.ramp('water')
        n = vnoise(41)
        n2 = vnoise(42)
        for x in range(W):
            for y in range(LB, 134):
                d = y - LB
                # taiga flats: two calm bands, the far one greener, the near one browner with autumn tint
                k = 0 if d < 6 + n(x * 0.05 + 9) * 3 else 1
                img[y, x] = fl[k]
        # taiga stands at the foot of the foothills (ref-1: dark spruce woods in patches, tundra between):
        # irregular dark masses with a scalloped crown edge, so the flats are not one green stripe
        rs = rng(44)
        for sx, sw, sd in ((0, 34, 5), (58, 22, 4), (104, 40, 6), (176, 18, 3), (224, 46, 5), (290, 30, 4)):
            # crown tops: one spire per 3-px slot, heights drawn per slot (no repeat), lower toward the ends
            slots = [1 + int(rs.random() * 3) for _ in range(sw // 3 + 2)]
            for x in range(max(0, sx), min(W, sx + sw)):
                u = (x + 0.5 - sx) / sw * 2 - 1
                env = math.sqrt(max(0.0, 1 - u * u))
                depth = sd * env + n2(x * 0.5 + sx) * 1.5
                j = (x - sx) // 3
                mid = (x - sx) % 3 == 1
                crest = (slots[j] if mid else slots[j] - 1) * (0.5 + 0.5 * env) + 0.5
                for y in range(int(LB - crest), int(LB + depth)):
                    if y < H:
                        img[y, x] = sp[1] if u < -0.35 else sp[2]
        # the braided McKinley River (ref-1, notes): it enters far left and bends forward across the flats,
        # the braids growing wider with nearness; vegetated islands break it, never one ruled line
        for x in range(W):
            v = n(x * 0.045)
            if v < 0.3:
                continue                                         # an island of willow scrub
            yc = LB + 1.0 + (x / W) ** 1.3 * 7.5 + 3.2 * math.sin(x * 0.019 + 0.9)
            th = 2 + int((v - 0.3) * 3.0 + (yc - LB) / 5.0)             # >= 2 rows: no ruled 1-px line
            for j in range(th):
                img[int(yc) + j, x] = gr[0] if j < th - 2 or th <= 3 else gr[1]
            if th >= 3 and n2(x * 0.2 + 30) > 0.5:
                img[int(yc) + 1, x] = wt[3]                       # a channel through the bar
        # black / white spruce in groups on the flats (ref-2), crowns 3 px wide with a pointed top, sized by
        # depth (3-4 px far, 6-8 px by the bank), the trees of a group touching
        r = rng(43)
        groups = [(10, 6, 129), (40, 4, 124), (86, 7, 131), (118, 3, 125), (150, 5, 128), (196, 4, 123),
                  (214, 7, 130), (252, 5, 126), (296, 6, 131)]
        for gx, cnt, gb in groups:
            x = gx
            for i in range(cnt):
                b = gb + int(r.random() * 2)
                h = int(2 + (b - LB) * 0.45 + r.random() * 3.5)
                for k in range(h):
                    y = b - k
                    cols = (0,) if k >= h - 2 else (-1, 0, 1)            # pointed spire tops
                    for dx in cols:
                        put(img, x + dx, y, sp[2])
                x += 2 + int(r.random() * 2)
        self.base = img
        return
        r = rng(43)
        groups = [(14, 7), (44, 4), (88, 8), (140, 5), (170, 3), (208, 7), (248, 5), (300, 6)]
        for gx, cnt in groups:
            for i in range(cnt):
                x = int(gx + (r.random() - 0.5) * 18)
                b = 127 + int(r.random() * 5)
                h = 3 + int(r.random() * 4)
                for k in range(h):
                    put(img, x, b - k, sp[1])
        self.base = img

    # ---------------------------------------------------------------- the far shore of the pond
    def paint_shore(self):
        P, img = self.P, self.base
        red, gold, gr, sp, fl = P.ramp('red'), P.ramp('gold'), P.ramp('grass'), P.ramp('spruce'), P.ramp('flat')
        n = vnoise(51)
        # shrub tundra bank in two depths: smaller crowns behind, larger in front (dwarf birch red, willow
        # gold, a few pale tussock patches), on a russet ground; varied widths and heights
        def kn(x):   # a low knoll rising on the left (ref-1) and a smaller one on the right; the bank thins to the right
            return (13 * math.exp(-((x - 6) / 58) ** 2) + 5 * math.exp(-((x - 268) / 30) ** 2)
                    + 4.0 * (1 - x / W) - 1.5)
        openings = ((112, 138), (186, 208))          # sedge meadow openings in the back shrub row
        for xx in range(W):
            t0 = int(133 - kn(xx))
            for y in range(t0, WY):
                img[y, xx] = red[2]
            if any(a <= xx < b for a, b in openings):
                u = min(xx - a for a, b in openings if a <= xx < b), min(b - xx for a, b in openings if a <= xx < b)
                for y in range(t0, t0 + 2 + min(3, min(u) // 3)):
                    img[y, xx] = gr[1]
        for row, (base, wmin, wvar, hmin, hvar, seed) in enumerate(((135, 4, 7, 2, 2.5, 52),
                                                                     (139, 6, 12, 3, 3.5, 53))):
            r = rng(seed)
            x = -6 + row * 3
            while x < W + 6:
                w = wmin + int(r.random() * wvar)
                kind = r.random()
                ramp = gold if kind < 0.28 else red
                hgt = hmin + r.random() * hvar
                bb = base + int(r.random() * 2) - int(kn(x + w / 2) * (1.0 if row == 0 else 0.45))
                if row == 0 and any(a - 2 <= x + w / 2 < b + 2 for a, b in openings):
                    x += w
                    continue
                for xx in range(x, x + w):
                    u = (xx + 0.5 - x) / w * 2 - 1
                    top = bb - hgt * math.sqrt(max(0.0, 1 - u * u))
                    for y in range(int(math.ceil(top)), bb + 1):
                        if 0 <= xx < W:
                            img[y, xx] = ramp[0] if (u < 0.1 and y < top + 2) else ramp[1]
                x += int(w * (0.55 + r.random() * 0.5)) + (int(r.random() * 4) if r.random() < 0.3 else 0)
        # sedge at the water (ref-1's bright green edge): broken runs 2 px tall, the bank shows between
        for xx in range(W):
            v = n(xx * 0.06)
            if v > 0.35:
                img[WY - 2, xx] = gr[0]
                img[WY - 1, xx] = gr[1]
                if v > 0.62:
                    img[WY - 3, xx] = gr[0]                  # taller sedge tussocks: the edge is not ruled
        # black spruce on the far bank (5-10 m at ~300 m: 10-17 px), club-topped, spindly, in two groups
        for (x, b, h) in ((262, 139, 15), (268, 140, 11), (273, 138, 17), (280, 140, 10), (285, 139, 13),
                          (20, 139, 13), (27, 140, 9), (33, 139, 11)):
            for k in range(h):
                y = b - k
                if k == 0 or k > h * 0.72:
                    cols = (-1, 0)                                            # 2 px spire tip
                elif k > h * 0.4:
                    cols = (-1, 0, 1)
                else:
                    cols = (-2, -1, 0, 1)                                     # 4 px lower crown
                for dx in cols:
                    put(img, x + dx, y, sp[0] if dx < 0 else sp[2])
        self.base = img

    # ---------------------------------------------------------------- frame
    def frame(self, fi):
        P = self.P
        img = self.base.copy()
        if self.night:
            draw_stars(P, img, self.stars, fi, NF, sky=self.skyset - {P('moon')})
        else:   # a skein of sandhill cranes flying south across the foothills, once per loop
            draw_birds(img, P('bird'), fi, NF, 76, flock=((0, 0), (-6, 2), (-12, 4), (-18, 6), (-6, -3),
                                                        (-12, -5)), x_from=W + 30, x_to=-40)
        upper = img.copy()
        # Reflection Pond mirrors the massif (ref-1): the low bank is close and only a few decimetres high, so
        # in the mirror it shows as a thin dark edge and the foothills and snow follow right under it (the
        # flats and bank, seen nearly edge-on from the water, drop out of the reflection): pixlib mirror_rows
        edge_rows = 3

        def mrow(y):
            j = y - WY
            return WY - 1 - j if j < edge_rows else LB - 1 - (j - edge_rows)
        paint_lake(P, img, upper, WY, self.lut, fi, NF, edge=self.edge, night=self.night, calm=48,
                   shimmer=0.2, shimmer_grow=0.012, mirror_rows=mrow)
        return img


def main():
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'out'
    os.makedirs(out, exist_ok=True)
    stats = {}
    for tod in ('day', 'night'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = pixlib.save_still(sc.P, f0, out, PEAK, HOURS[tod])
        stats[tod] = pixlib.check_png(app, sc.P)
        stats[tod].update(palette_entries=len(sc.P.cols))
        if '--loop' in sys.argv:
            frames, seam = pixlib.render_loop(sc.frame, NF)
            stats[tod]['loop_seam_pixels'] = pixlib.seam_diff(frames, seam)
            stats[tod]['seam_step'] = pixlib.seam_step(frames)
            name = f'b-pixel-{PEAK}-loop.gif' if tod == 'day' else f'b-pixel-{PEAK}-night-loop.gif'
            pixlib.save_gif(sc.P, frames, os.path.join(out, name), frame_ms=FRAME_MS)
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
