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
from pixlib import W, H, rng, vnoise, vnoise2, put, Palette, paint_sky, paint_orb, star_field, draw_stars, \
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
        mrock=['#b0acbd', '#9590a6'],                               # hazy rock on the massif's lower walls
        hfar=['#a09aa8', '#857f90', '#6c6779'],                     # far foothills: grey-violet
        hill=['#9c7a5c', '#80624a', '#664e3d', '#4f3d32'],          # near foothills: brown/rust
        gravel=['#aaa397', '#8c8679'],                              # McKinley River bar (not road-pale)
        tundra=['#a08a4c', '#7f6c3b', '#5f512e'],                   # the knoll's olive-brown ground
        flat=['#66704a', '#525d3e', '#414b33'],                     # far taiga flats (dark green, ref-1)
        red=['#c4502e', '#9c3a24', '#6f2a1c'],                      # dwarf birch, bearberry
        gold=['#e0b43c', '#b88a2a'],                                # willow
        grass=['#b9c46a', '#8f9a4e'],                               # sedge at the shore
        spruce=['#3a4630', '#283224', '#1b2219'],
        water=['#b0cbe6', '#86aed8', '#6795c6', '#4f80b5', '#3e6ca0', '#305a8b', '#244874'],
        bird='#2a2a30', moon='#fffbea', star='#ffffff', star2='#ffffff', glint='#ffffff',
    ),
    'night': dict(
        sky=['#03060f', '#060c1c', '#0a132b', '#0f1b3a', '#152449', '#1d2f58'],
        cloud=['#8a96bb', '#717ea4', '#5c688f', '#4b5680'],
        snow=['#c6d0ea', '#9aa8cf', '#7582b1', '#576394'],          # moonlit snow, cool
        rock=['#2c3150', '#23273f', '#1a1d30'],
        mrock=['#4a5478', '#3a4366'],
        hfar=['#353a5c', '#2a2f4d', '#22263f'],
        hill=['#272a3e', '#1f2233', '#181a28', '#121420'],
        gravel=['#3e4560', '#323850'],
        tundra=['#34332f', '#292a28', '#1f2020'],
        flat=['#232a2c', '#1c2225', '#151a1d'],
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
HFAR = [(-5, 102), (12, 95), (20, 99), (34, 91), (58, 104), (70, 100), (84, 106), (100, 98), (108, 101),
        (128, 91), (150, 104), (166, 108), (176, 103), (200, 95), (214, 100), (222, 98), (246, 107), (264, 92),
        (278, 97), (292, 95), (312, 104), (325, 100)]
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
        self.paint_buttresses()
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
                # the shade line wanders: no contour bands; cycle 5: faceted (straight runs between nodes every
                # 7 px) so basins read as angular ice basins, not round blobs
                x0n = math.floor(x / 7) * 7
                fn = (x - x0n) / 7
                b1 = 8 + 24 * (sl(x0n * 0.03 + 5) * (1 - fn) + sl((x0n + 7) * 0.03 + 5) * fn)
                b2 = 14 + 8 * (sl(x0n * 0.07 + 40) * (1 - fn) + sl((x0n + 7) * 0.07 + 40) * fn)
                if d > b1:
                    # lower walls: lit spur ridges running down the face with blue-grey basins between (ref-1),
                    # widths 6-14 px, edges drifting with depth so they are not ruled columns
                    rib = sl(x * 0.085 + y * 0.035 + 17)
                    k = 1 if rib > 0.5 else 2
                    if d > b1 + b2:
                        k += 1
                    k = min(3, k)
                    img[y, x] = snow[k]
                    continue
                if d > 10**9:
                    k += 1                              # the lower walls and basins sit in blue-grey shade
                if d > b1 + b2:
                    k = min(3, k + 1)
                img[y, x] = snow[min(3, k)]
        # shadowed couloirs and basins (ref-1): wedges that start narrow just under a ridge and widen down the
        # face into the shaded lower walls, edges ragged; the ridges between stay lit (no paper folds)
        cq = vnoise(11)
        # cycle 5: three couloirs of clearly different size (no four parallel stripes), dark edge on the largest only
        for ax, ln, wd, lean, off in ((178, 40, 8, -0.3, 2), (204, 26, 5, 0.25, 3), (236, 18, 4, 0.45, 4)):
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
                    img[y, x] = snow[3] if (u < -0.45 and t < 0.6 and wd >= 7) else snow[2]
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

    # ---------------------------------------------------------------- rock buttresses on the lower walls
    def paint_buttresses(self):
        """ref-1: dark rock ribs break the lower snow walls just above the outer range; single, offset, angular
        buttresses of different widths and heights (taller under the summit), never a row of teeth."""
        P, img, mask = self.P, self.base, self.mask
        rock, snow = P.ramp('mrock'), P.ramp('snow')
        far = ridge(HFAR, 1.2, 32, 0.35)
        jn = vnoise(61)
        for bx, w, h, lean in ((58, 44, 9, -0.3), (108, 50, 13, -0.2), (166, 56, 17, -0.15), (214, 44, 13, 0.2),
                               (252, 40, 10, 0.35), (296, 36, 7, 0.2)):
            base = far[int(bx)] + 4
            sn = vnoise(int(bx))
            for y in range(int(base - h), int(base) + 1):
                f = min(1.0, max(0.0, (base - y) / h))    # 0 at the foot .. 1 at the tip
                cx = bx + lean * (base - y)
                half = w / 2 * (1 - f) ** 0.55 * (0.85 + 0.3 * jn(y * 0.3 + bx))
                for x in range(int(cx - half), int(cx + half) + 1):
                    if 0 <= x < W and 0 <= y < H and mask[y, x] and y > self.top[x] + 3:
                        # snow streaks down the fall line (2-3 px wide, x quantized) split the rock into ribs
                        if sn(math.floor((x - lean * (base - y)) / 2) * 0.55) > 0.68 and f > 0.12:
                            img[y, x] = snow[2] if x + 0.5 < cx else snow[3]
                        else:
                            img[y, x] = rock[0] if x + 0.5 < cx - half * 0.2 else rock[1]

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
        # late-August snow left in the gullies under the two highest far tops only (cycle 5: one identical streak
        # under every top read as stamped ticks): each its own length, lean and width, tapering, on the shade side
        tops = sorted([p for p in pf if p[1] <= 98], key=lambda p: p[1])[:2]
        for (gx, gy), (ln, lean, w0) in zip(tops, ((7, 0.6, 3), (5, -0.35, 2))):
            for i in range(ln):
                w = max(2, w0 - i // 3) if i < ln - 1 else 1
                xx = int(round(gx + 1 + i * lean))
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

    # ---------------------------------------------------------------- lowland: taiga flats, braided river
    def paint_lowland(self):
        """Cycle 4: the flats are patchy tundra/taiga (2-D noise, no row bands); the McKinley River shows only as
        broken blue-grey channel slivers with darker gravel shoulders at a wandering depth (ref-1 barely shows it),
        never a pale continuous road."""
        P, img = self.P, self.base
        gr, fl, sp = P.ramp('gravel'), P.ramp('flat'), P.ramp('spruce')
        wt = P.ramp('water')
        n = vnoise(41)
        n2 = vnoise(42)
        pn = vnoise2(45)
        for x in range(W):
            for y in range(LB, WY):
                d = y - LB
                v = pn(x * 0.07, y * 0.3) + (0.18 if d < 4 else 0.0) - 0.012 * d
                img[y, x] = fl[0] if v > 0.58 else fl[1] if v > 0.22 else fl[2]
        # taiga stands at the foot of the foothills (ref-1: dark spruce woods in patches, tundra between)
        rs = rng(44)
        for sx, sw, sd in ((0, 34, 5), (58, 22, 4), (104, 40, 6), (176, 18, 3), (224, 46, 5), (290, 30, 4)):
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
        # the braided river: channel slivers (sky-blue water, 1-2 rows) with a darker gravel shoulder under them,
        # at a depth that wanders, broken by willow islands into pieces of different lengths
        # cycle 5: each channel piece is a lens (tapered ends, 1 -> 2-3 rows in the middle), the water mostly the
        # darker blue with the bright sky reflection only in the lens core, gravel shoulders above and below, so the
        # braids read as channels in a gravel bar and not as thin ruled strips
        runs, x = [], 0
        while x < W:
            if n(x * 0.06 + 3) >= 0.46:
                x2 = x
                while x2 < W and n(x2 * 0.06 + 3) >= 0.46:
                    x2 += 1
                runs.append((x, x2))
                x = x2
            else:
                x += 1
        for (a, b) in runs:
            L = b - a
            mth = 1 + (1 if L > 10 else 0) + (1 if L > 26 else 0)
            for x in range(a, b):
                tt = (x + 0.5 - a) / L
                th = max(1, int(round(mth * math.sin(math.pi * tt) + 0.2)))
                yc = LB + 4.0 + (x / W) * 4.0 + 2.6 * math.sin(x * 0.027 + 0.4) + 1.3 * math.sin(x * 0.083 + 2.0)
                y0 = int(round(yc - th / 2))
                img[y0 - 1, x] = gr[0]
                for j in range(th):
                    img[y0 + j, x] = wt[1] if (th >= 2 and j == 0 and 0.2 < tt < 0.8) else wt[2]
                img[y0 + th, x] = gr[1]
                if th >= 2:
                    img[y0 + th + 1, x] = gr[1]
        # spruce in groups on the flats, pointed, sized by depth, touching within a group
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
                    cols = (0,) if k >= h - 2 else (-1, 0, 1)
                    for dx in cols:
                        put(img, x + dx, y, sp[2])
                x += 2 + int(r.random() * 2)
        self.base = img

    # ---------------------------------------------------------------- the near tundra knoll at the pond
    def paint_shore(self):
        """Cycle 4 (ref-1): the pond's far side is a low tundra knoll rising to the left, olive-brown ground with
        red/gold shrub patches of varied size (2-D noise, larger in front), dark willow scrub masses with ragged tops
        along its crest, a bright sedge strip at the water only along the middle, black spruce in two groups."""
        P, img = self.P, self.base
        red, gold, gr, sp = P.ramp('red'), P.ramp('gold'), P.ramp('grass'), P.ramp('spruce')
        tu = P.ramp('tundra')
        n = vnoise(51)
        pa = vnoise2(52)
        pb = vnoise2(53)
        pc = vnoise2(54)

        def kn(x):
            return (17 * math.exp(-((x - 8) / 72) ** 2) + 6.5 * math.exp(-((x - 292) / 34) ** 2)
                    + 4.5 * math.exp(-((x - 196) / 20) ** 2) - 4.0 * math.exp(-((x - 243) / 7) ** 2)
                    + 6.5 + 2.4 * math.sin(x * 0.024 + 1.2) + 1.2 * n(x * 0.2))
        top = np.array([WY - 1 - kn(x + 0.5) for x in range(W)])
        self.bank_top = top
        land = np.zeros((H, W), bool)
        for x in range(W):
            t0 = int(math.ceil(top[x]))
            for y in range(t0, WY):
                land[y, x] = True
                d = y - t0
                qx, qy = math.floor(x / 2) * 2, math.floor(y / 2) * 2    # patches at least 2 px each way
                fy = (qy - 118) / (WY - 118)              # 0 far .. 1 at the water: patches grow toward us
                sc = 0.15 - 0.06 * fy                     # cycle 5: rounder, smaller patches (no long brick slabs)
                a = pa(qx * sc, qy * sc * 1.0)
                b = pb(qx * sc * 1.3 + 7, qy * sc * 1.1)
                c = tu[0] if (d < 2 and x < 170) else tu[1]
                if a > 0.6:
                    c = red[1] if a > 0.7 else red[2]       # dwarf birch, rust
                    if a > 0.82 and qy - t0 < 6:
                        c = red[0]
                elif b > 0.72:
                    c = gold[1] if b < 0.84 else gold[0]   # willow, gold
                elif a < 0.22:
                    c = tu[2]
                img[y, x] = c
        # dark willow / spruce scrub masses along the crest and on the knoll (ref-1), ragged tops above the ground
        for x in range(W):
            t0 = top[x]
            v = pc(x * 0.08, 3.0) + (0.12 if x < 150 else 0.0)
            if v < 0.4:
                continue
            up = 1 + (v - 0.4) * 7 * (0.5 + pc(x * 0.5, 9.0))
            dn = 2 + (v - 0.4) * 8
            for y in range(int(math.ceil(t0 - up)), int(t0 + dn)):
                if 0 <= y < WY - 2:
                    img[y, x] = sp[0] if (pc(math.floor(x / 2) * 0.8, math.floor(y / 2)) > 0.45 or y < t0) else tu[2]
                    land[y, x] = True
        # sedge at the water only along the middle reach (ref-1), 2-4 rows with a ragged top; dark bank elsewhere
        # Cycle 5: no ruled strip. The edge is a row of separate sedge tussocks (mounds 4-11 px wide, 2-5 px tall,
        # a few 2-px blade tips) in 2 values: olive body, a pale lit cap on the left (sun side) of each mound only;
        # dark mud shows between them, clumps sparser and lower toward the reach ends.
        for x in range(W):
            img[WY - 1, x] = tu[2]
        rs = np.random.default_rng(58)
        jit = np.random.default_rng(59).integers(-1, 2, size=W // 2 + 2)
        x = 44
        while x < 242:
            w = int(4 + rs.random() * 8)
            cx = x + w / 2
            inreach = (48 < cx < 116) or (128 < cx < 236)
            ends = min(abs(cx - 48), abs(cx - 116), abs(cx - 128), abs(cx - 236))
            hmax = 2 + rs.random() * 3.2
            hmax = min(hmax, 1.5 + ends / 5)
            if inreach and hmax >= 2 and rs.random() > 0.18:
                tip = int(x + 1 + rs.random() * max(1, w - 3))   # one taller 2-px blade tuft
                tiph = 1 + int(rs.random() * 2)
                for xx in range(x, x + w):
                    u = (xx + 0.5 - cx) / (w / 2)
                    h = int(round(hmax * math.sqrt(max(0.0, 1 - u * u)) + 0.4))
                    h += int(jit[xx // 2])                     # ragged blade top, 2-px steps
                    if tip <= xx < tip + 2:
                        h += tiph
                    h = max(1, h)
                    peak = tip <= xx < tip + 2
                    for k in range(h):
                        y = WY - 1 - k
                        lit = peak and k >= h - 2 and u < 0.3
                        img[y, xx] = gr[0] if lit else (tu[2] if (k == 0 and h >= 3) else gr[1])
                        land[y, xx] = True
            x += w + int(rs.random() * 4)                      # 0-3 px of mud between clumps
        # cycle 5: no 1-row strips on the bank (h_strict): a pixel between two equal neighbours above/below takes
        # their colour (sedge blades excluded)
        for y in range(int(top.min()), WY - 1):
            for x in range(W):
                a_, b_ = img[y - 1, x], img[y + 1, x]
                if land[y, x] and a_ == b_ and img[y, x] != a_ and img[y, x] not in (gr[0], gr[1]):
                    img[y, x] = a_
        # black spruce on the far bank, two groups: conical crowns 6 px at the base tapering to a 2 px tip,
        # one ragged branch tier notch, heights varied (no poles)
        for (x, b, h) in ((262, 139, 13), (268, 140, 9), (274, 138, 14), (281, 140, 8),
                          (22, 137, 11), (29, 138, 8)):
            for k in range(h):
                y = b - k
                f = k / h
                if f > 0.75:
                    cols = (-1, 0)
                elif f > 0.5:
                    cols = (-1, 0, 1) if k % 3 else (-2, -1, 0, 1)
                elif f > 0.25:
                    cols = (-2, -1, 0, 1)
                else:
                    cols = (-3, -2, -1, 0, 1, 2) if k % 3 else (-2, -1, 0, 1, 2)
                for dx in cols:
                    put(img, x + dx, y, sp[0] if dx < 0 else sp[2])
        pixlib.despeckle(img, land)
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
        edge_rows = 5

        def mrow(y):
            j = y - WY
            return WY - 1 - j if j < edge_rows else LB - 1 - (j - edge_rows)
        paint_lake(P, img, upper, WY, self.lut, fi, NF, edge=None, ripples=False, night=self.night, calm=48,
                   shimmer=0.2, shimmer_grow=0.012, mirror_rows=mrow)
        # the bank's shadowed underside mirrors as a dark olive edge (ref-1), its lower edge broken
        dk = P.ramp('tundra')[2]
        en = vnoise(57)
        for x in range(W):
            rows = 2 + (1 if en(x * 0.09) > 0.45 else 0) + (1 if en(x * 0.09) > 0.8 else 0)
            img[WY:WY + rows, x] = dk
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
