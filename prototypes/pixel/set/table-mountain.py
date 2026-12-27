"""Table Mountain from Bloubergstrand, detailed pixel art (Track B set, board style).

Native canvas 320x205, every pixel an index into one fixed palette per time of day, scaled x4
nearest-neighbour to the 1280x820 app crop.  The silhouette is traced from ref-2/ref-1 (Blouberg,
<1 km from the viewpoint) with a mild 1.2x vertical lift instead of the app ridge data's 1.83x
exaggeration (notes.md fault 1: flatness is the whole point of this mountain).

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/table-mountain.py --out DIR [--loop]
"""
import json, math, os, sys
import numpy as np
from PIL import Image

PEAK = 'table-mountain'
W, H, SCALE = 320, 205, 4
FPS, LOOP_S = 12, 8
NF = FPS * LOOP_S
HZ = 132                     # first sea row (horizon)

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
BY = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]

# ---------------------------------------------------------------- palettes (light -> dark)
PAL = {
    'day': dict(   # a clear January (summer) noon with the south-easter: tablecloth on, whitecaps on the bay
        sky=['#3c82d2', '#4a90da', '#5c9fe0', '#73aee5', '#8cbde9', '#a6cbec'],
        cloud=['#ffffff', '#e3eaf2', '#c2cedc', '#a2b1c4'],
        cliff=['#aeb5c2', '#959eae', '#7d8799', '#677286'],
        back=['#a3adbb', '#8e99a9'],
        slope=['#78827f', '#66716f', '#556161', '#465256'],
        pine=['#38474b'],
        city=['#efebdf', '#cfccc3', '#acaeb0', '#8b9098'],
        roof=['#b6806d'],
        win=['#8b9098'], lamp=['#cfccc3'], moon=['#fffbea'], star=['#ffffff'],
        sea=['#1c4c76', '#235a84', '#2a6a92', '#327b9e', '#3b8eaa', '#4ba2b3', '#66b8bb'],
        foam=['#ffffff', '#dcebee', '#b1d4d9'],
        sand=['#f4ecdb', '#e6d9c0', '#d0c0a1', '#b5a585'],
        wet=['#aba491', '#8d8a7d'],
        rock=['#514a46', '#3b3634', '#282526'],
        restio=['#a89e60', '#857d47', '#615d37', '#434529'],
        scrub=['#8f9e8a', '#6e7f6f', '#536451'],
        fig=['#82944a', '#b35b40'],
        hull=['#a8352f', '#2e3542'],
        person=['#c98e6e', '#2f72a6', '#3a3433'],
        gull=['#ffffff', '#7a7f88'],
    ),
    'night': dict(  # moonlit summer night: city band lit, floodlit front face, cableway lights
        sky=['#050912', '#08101f', '#0d1630', '#121d3c', '#18264a', '#203156'],
        cloud=['#7f8db0', '#65739a', '#4e5b82', '#3a4668'],
        cliff=['#8a8794', '#74717f', '#5f5d6c', '#4b4a5a'],
        back=['#2a3352', '#232b47'],
        slope=['#1f2840', '#1a2238', '#151c30', '#111728'],
        pine=['#0d1322'],
        city=['#3c4256', '#30364a', '#272c3e', '#1f2434'],
        roof=['#2a2532'],
        win=['#ffd27a'], lamp=['#ff9f4a'], moon=['#f3efda'], star=['#fff8e6'],
        sea=['#0a1328', '#0d1830', '#111e39', '#152443', '#1a2b4d', '#1f3357', '#253b60'],
        foam=['#aab7d4', '#8391b5', '#5e6c93'],
        sand=['#5e6176', '#4f5268', '#42455b', '#363a4f'],
        wet=['#2f3549', '#262c3f'],
        rock=['#22242f', '#191b24', '#111219'],
        restio=['#4a4a4e', '#3a3b40', '#2b2d33', '#1e2026'],
        scrub=['#3a4250', '#2d3441', '#222833'],
        fig=['#2c3530', '#3b2a33'],
        hull=['#3a2229', '#151821'],
        person=['#4a3e44', '#1f2a40', '#15161c'],
        gull=['#9aa3bc', '#4a5068'],
    ),
}
PROTECT = {'moon', 'star', 'win', 'lamp', 'roof', 'hull', 'fig', 'person'}
PAL_TARGET = 48


def hexrgb(h):
    n = int(h[1:], 16)
    return (n >> 16 & 255, n >> 8 & 255, n & 255)


class Palette:
    """Named ramps -> one indexed palette; near-duplicates of different ramps merge down to the target."""
    def __init__(self, spec, target=PAL_TARGET):
        self.cols, self.idx, keys = [], {}, []
        for k, v in spec.items():
            for j, c in enumerate(v):
                rgb = hexrgb(c)
                if rgb not in self.cols:
                    self.cols.append(rgb)
                    keys.append(set())
                i = self.cols.index(rgb)
                keys[i].add(k)
                self.idx[(k, j)] = i
        self.raw_entries = len(self.cols)
        alive = list(range(len(self.cols)))
        remap = {i: i for i in alive}
        self.merged = []
        while len(alive) > target:
            best = None
            for a in range(len(alive)):
                i = alive[a]
                if keys[i] & PROTECT:
                    continue
                for b in range(a + 1, len(alive)):
                    j = alive[b]
                    if keys[j] & PROTECT or keys[i] & keys[j]:
                        continue
                    ci, cj = self.cols[i], self.cols[j]
                    d = 2 * (ci[0] - cj[0]) ** 2 + 4 * (ci[1] - cj[1]) ** 2 + 3 * (ci[2] - cj[2]) ** 2
                    if best is None or d < best[0]:
                        best = (d, i, j)
            if best is None:
                break
            d, i, j = best
            self.merged.append(('/'.join(sorted(keys[j])), '/'.join(sorted(keys[i]))))
            keys[i] |= keys[j]
            alive.remove(j)
            for k2, v2 in remap.items():
                if v2 == j:
                    remap[k2] = i
        order = {old: new for new, old in enumerate(alive)}
        self.cols = [self.cols[i] for i in alive]
        self.idx = {k: order[remap[v]] for k, v in self.idx.items()}

    def __call__(self, k, j=0):
        return self.idx[(k, j)]

    def ramp(self, k):
        n = 0
        while (k, n) in self.idx:
            n += 1
        return [self.idx[(k, j)] for j in range(n)]


def rng(seed):
    return np.random.default_rng(seed)


def vnoise(seed, n=1024):
    p = rng(seed).random(n)

    def f(x):
        x = np.asarray(x, dtype=float)
        i = np.floor(x).astype(int)
        t = x - i
        u = t * t * (3 - 2 * t)
        return p[i % n] + (p[(i + 1) % n] - p[i % n]) * u
    return f


# ---------------------------------------------------------------- geometry (traced from ref-2, checked on ref-1/ref-3)
# photo (fx, fy) -> native: x = 4 + (fx - 0.08) * 390 ; y = HZ - (0.655 - fy) * 249  (1.2x vertical lift)
PROFILE_PHOTO = [
    (0.035, 0.652), (0.07, 0.640), (0.10, 0.625), (0.14, 0.604), (0.18, 0.575), (0.21, 0.548), (0.235, 0.522),
    (0.250, 0.497), (0.258, 0.486), (0.263, 0.482), (0.270, 0.484), (0.282, 0.491), (0.300, 0.500),
    (0.318, 0.503), (0.330, 0.498), (0.336, 0.484), (0.342, 0.477), (0.360, 0.476), (0.420, 0.477),
    (0.480, 0.477), (0.540, 0.478), (0.566, 0.480), (0.575, 0.487), (0.586, 0.498), (0.596, 0.506),
    (0.608, 0.512), (0.618, 0.530), (0.628, 0.548), (0.645, 0.552), (0.662, 0.558), (0.684, 0.566),
    (0.702, 0.570), (0.716, 0.566), (0.730, 0.556), (0.744, 0.545), (0.756, 0.536), (0.764, 0.531),
    (0.772, 0.536), (0.784, 0.552), (0.798, 0.574), (0.812, 0.592), (0.830, 0.603), (0.852, 0.611),
    (0.872, 0.624), (0.895, 0.640), (0.92, 0.650), (0.95, 0.655)]


def px(fx):
    return 4 + (fx - 0.08) * 390


def py(fy):
    return HZ - (0.655 - fy) * 249


PX = np.array([px(a) for a, b in PROFILE_PHOTO])
PY = np.array([py(b) for a, b in PROFILE_PHOTO])
XS = np.arange(W) + 0.5
SKY_LINE = np.interp(XS, PX, PY, left=HZ, right=HZ)
_rough = vnoise(3)
PL0, PL1 = int(px(0.342)), int(px(0.566))          # the flat front table (Maclear's Beacon at the left end)
for x in range(W):
    if not (PL0 <= x <= PL1):
        SKY_LINE[x] += (_rough(x * 0.45) - 0.5) * 1.3      # slopes are broken, the table is dead flat
S = np.clip(np.round(SKY_LINE).astype(int), 0, HZ)
S[PL0:PL1 + 1] = int(round(py(0.477)))
S[PL0 + 3:PL0 + 6] -= 1                              # Maclear's Beacon: the plateau's one small high point
DEV_X = int(px(0.263))                               # Devil's Peak tip
LH_X, LH_Y = int(px(0.764)), int(round(py(0.531)))    # Lion's Head tip


def lh_flank(x):  # Lion's Head's left flank continues below the Kloof Nek saddle line
    return LH_Y + (LH_X - x) * 0.58


# ---------------------------------------------------------------- scene
class Scene:
    def __init__(self, tod):
        self.tod, self.night = tod, tod == 'night'
        self.P = Palette(PAL[tod])
        self.back = np.zeros((H, W), dtype=np.int16)
        self.paint_sky()
        self.paint_massif()
        self.paint_city()
        self.front = np.full((H, W), -1, dtype=np.int16)
        self.paint_front()

    # ---- sky: flat bands, Bayer only in 3-row seams (rule 6)
    def paint_sky(self):
        P, img = self.P, self.back
        ramp = np.array(P.ramp('sky'))
        n = len(ramp) - 1
        bounds = [(k / n) ** 0.85 * (HZ - 4) for k in range(1, n + 1)]
        bx = [b + 1.8 * np.sin(XS * 0.029 + bi * 1.7) + 0.8 * np.sin(XS * 0.083 + bi * 0.6)
              for bi, b in enumerate(bounds)]
        seam = 3
        for y in range(HZ):
            k = sum((y + 0.5 >= b).astype(int) for b in bx)
            row = ramp[np.minimum(n, k)]
            for bi, b in enumerate(bx):
                f = (y + 0.5 - (b - seam / 2)) / seam
                inseam = np.abs(y + 0.5 - b) < seam / 2
                row = np.where(inseam, np.where(f > BY[y], ramp[bi + 1], ramp[bi]), row)
            img[y] = row
        if self.night:
            r = rng(41)
            for _ in range(70):
                x, y = int(r.random() * W), int(r.random() * 96)
                big = r.random() < 0.18
                if math.hypot(x - 282, y - 26) < 12:
                    continue
                img[y, x] = P('star') if big or r.random() < 0.5 else P('sky', 5)
            cx, cy, rad = 282, 26, 5.2          # crescent moon, crisp, no halo
            for y in range(cy - 7, cy + 8):
                for x in range(cx - 7, cx + 8):
                    if math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= rad and \
                            math.hypot(x + 0.5 - cx + rad * 0.55, y + 0.5 - cy + rad * 0.3) > rad * 0.85:
                        img[y, x] = P('moon')

    # ---- the massif
    def paint_massif(self):
        P, img = self.P, self.back
        cl, sl, bk = P.ramp('cliff'), P.ramp('slope'), P.ramp('back')
        gul = vnoise(11)
        but = vnoise(12)
        r = rng(13)
        cliff_bot = np.zeros(W, dtype=int)
        for x in range(W):
            top = S[x]
            # cliff band depth: deep on the front table, tapering down the shoulders, a cap on Devil's Peak
            if PL0 - 7 <= x <= PL1 + 14:
                d = 13 + 3 * (but(x * 0.31) - 0.5) + (2 if (x * 7) % 11 < 3 else 0)
                if x > PL1:
                    d *= max(0.25, 1 - (x - PL1) / 16)
                if x < PL0:
                    d *= 0.35 + 0.1 * (x - PL0 + 7)
            elif abs(x - DEV_X) < 14:
                d = 6 * (1 - abs(x - DEV_X) / 16) + 2 * (but(x * 0.4 + 9) - 0.5)
            elif PL1 + 14 < x < LH_X - 9:
                d = 3 + 2 * but(x * 0.5 + 3)                      # Twelve Apostles' rock crest
            elif abs(x - LH_X) <= 9:
                d = 7 * (1 - abs(x - LH_X) / 11) + 1               # Lion's Head summit cliff ring
            else:
                d = 0
            cliff_bot[x] = top + int(round(d))
        self.cliff_bot = cliff_bot
        for x in range(W):
            for y in range(S[x], HZ):
                in_lh = x >= LH_X - 32 and y >= lh_flank(x) and x <= W
                in_back = (PL1 + 6 < x < LH_X) and not in_lh and y < S[x] + 5 + 3 * gul(x * 0.2)
                lit_side = True
                wob = 6 * (gul(y * 0.11 + x * 0.05 + 70) - 0.5)
                if x < DEV_X + 2 and y > S[x] and (DEV_X - x) + wob > (y - S[DEV_X]) * 0.62:
                    lit_side = False                                   # Devil's Peak's east flank in shade
                if in_lh and x < LH_X and (LH_X - x) + wob > (y - LH_Y) * 0.42:
                    lit_side = False                                   # Lion's Head's east flank in shade
                if y < cliff_bot[x]:
                    # grey sandstone: buttresses lit, gullies one step down, bedding faint on the lit faces
                    b = but(x * 0.55 + 40)
                    k = 0 if b > 0.55 else 1
                    if b < 0.2:
                        k = 2
                    if x in (int(px(0.488)), int(px(0.488)) + 1) and y > S[x] + 1:
                        k = 3                                          # Platteklip Gorge
                    if k == 0 and (y - S[x]) % 5 == 3 and gul(x * 0.9 + y) > 0.45:
                        k = 1
                    if y == S[x] and k > 0:
                        k -= 1                                         # the lit lip of the table
                    if not lit_side:
                        k = min(3, k + 2)
                    img[y, x] = cl[k]
                elif in_back:
                    img[y, x] = bk[0] if (y - S[x]) < 5 else bk[1]
                else:
                    depth = (y - cliff_bot[x]) / max(1.0, HZ - cliff_bot[x])
                    k = 0 if depth < 0.25 else 1 if depth < 0.65 else 2
                    if in_lh and k == 0:
                        k = 1
                    if not lit_side:
                        k = min(3, k + 2)
                    img[y, x] = sl[k]
        # talus gullies under the cliffs: short dark runs, irregular
        for i in range(14):
            x = int(px(0.20) + r.random() * (px(0.84) - px(0.20)))
            y0 = cliff_bot[x] + int(r.random() * 3)
            ln = 3 + int(r.random() * 7)
            xx = x
            for y in range(y0, min(HZ - 6, y0 + ln)):
                if img[y, xx] in (sl[0], sl[1]):
                    img[y, xx] = sl[2] if img[y, xx] == sl[1] else sl[1]
                if r.random() < 0.3:
                    xx += 1 if r.random() < 0.5 else -1
        # Lion's Head outline against the farther Apostles/Kloof Nek (value step, one ink row)
        for x in range(LH_X - 32, LH_X):
            y = int(math.ceil(lh_flank(x)))
            if S[x] < y < HZ:
                img[y, x] = sl[3] if self.night else sl[2]
        # stone pine and cluster pine stands above the City Bowl, in clumps with gaps
        pr = rng(17)
        for c in range(17):
            cx = int(px(0.33) + pr.random() * (px(0.66) - px(0.33)))
            cy = 117 + int(pr.random() * 7)
            for k in range(3 + int(pr.random() * 4)):
                x = cx + int(pr.random() * 7) - 3
                y = cy + int(pr.random() * 3) - 1
                w = 2 + int(pr.random() * 2)
                for dx in range(w):
                    if 0 <= x + dx < W and S[x + dx] < y < HZ - 4:
                        img[y, x + dx] = P('pine')
                        if dx and dx < w - 1 and y - 1 > S[x + dx]:
                            img[y - 1, x + dx] = P('pine')

    # ---- Cape Town: shore ribbon, City Bowl climbing the slope, CBD towers, harbour cranes, stadium
    def paint_city(self):
        P, img, night = self.P, self.back, self.night
        c = P.ramp('city')
        win, lamp = P('win'), P('lamp')
        r = rng(23)
        nz = vnoise(29)
        # the bowl: one continuous urban mass (hazy grey at 13 km) climbing the slope with a ragged top, suburbs
        # reaching up the spurs; inside it houses and terraces, lanes and gardens, pines left standing
        x0, x1 = int(px(0.27)), int(px(0.80))
        cellv = rng(24).random((H, W))
        uh = vnoise(25)
        for x in range(x0, x1):
            core = px(0.36) < x < px(0.70)
            hgt = (5 + 7 * uh(x * 0.09)) if core else (2 + 4 * uh(x * 0.13))
            if (x * 5) % 17 < 2 and core:
                hgt += 2                                          # a street climbing the spur
            top = int(round(HZ - 2 - hgt))
            for y in range(top, HZ - 1):
                if y <= S[x] + 3 or img[y, x] == P('pine'):
                    continue
                v = cellv[y, (x + y % 3) // 3]                     # 3-px cells: a house or a short terrace
                if night:
                    img[y, x] = (lamp if v < 0.17 else win if v < 0.3 else c[3])
                else:
                    img[y, x] = c[2] if v < 0.5 or (y < 121 and v < 0.7) else c[1] if v < 0.92 else c[0]
                    if v > 0.985:
                        img[y, x] = P('roof')
        if not night:   # merge single-pixel specks into two-pixel houses (flat facades, calm band)
            for y in range(110, HZ - 1):
                for x in range(x0 + 1, x1 - 1):
                    if img[y, x] == c[0] and img[y, x - 1] != c[0] and img[y, x + 1] != c[0]:
                        img[y, x + 1] = c[0]
        # the shore ribbon (harbour to Sea Point), continuous, 2-4 px of blocks
        base = HZ - 1
        x = int(px(0.03))
        while x < W:
            w = 2 + int(r.random() * 4)
            hgt = 2 + int(r.random() * 2) + (1 if nz(x * 0.07) > 0.6 else 0)
            if px(0.93) < x:
                hgt = max(1, hgt - 2)
            for dx in range(w):
                xx = x + dx
                if xx >= W:
                    break
                for yy in range(base - hgt + 1, base + 1):
                    if night:
                        img[yy, xx] = c[2] if (yy + xx) % 3 else c[3]
                    else:
                        img[yy, xx] = c[0] if dx < w - 1 else c[1]
                        if yy == base:
                            img[yy, xx] = c[2]
            x += w + (1 if r.random() < 0.25 else 0)
        if night:   # the continuous orange-and-white band along the shore
            for xx in range(int(px(0.04)), W):
                for yy in (base - 1, base):
                    if r.random() < 0.62:
                        img[yy, xx] = lamp if r.random() < 0.6 else win
        # CBD towers (60-139 m at ~13 km: 3-8 px), lit on the right, below the left-centre of the table
        towers = [(0.395, 5, 2), (0.405, 7, 2), (0.414, 4, 3), (0.425, 8, 2), (0.433, 6, 2), (0.442, 5, 3),
                  (0.452, 4, 2), (0.462, 6, 2), (0.474, 3, 3), (0.488, 4, 2)]
        for fx, h, w in towers:
            tx = int(px(fx))
            for dx in range(w):
                for yy in range(base - 2 - h, base - 1):
                    if night:
                        img[yy, tx + dx] = win if ((yy + dx * 2 + tx) % 3 == 0) else c[3]
                    else:
                        img[yy, tx + dx] = c[0] if dx == w - 1 else c[3]
                        if yy == base - 2 - h:
                            img[yy, tx + dx] = c[1] if dx == w - 1 else c[3]
        # Ben Schoeman Dock gantry cranes (70-90 m: ~5 px), booms up
        for fx in (0.320, 0.334, 0.350):
            cx = int(px(fx))
            col = P('win') if night else c[3]
            for yy in range(base - 5, base - 1):
                img[yy, cx] = col
                img[yy, cx + 3] = col
            for dx in range(-1, 5):
                img[base - 5, cx + dx] = col
            for k in range(4):                                  # boom raised to the sea side
                img[base - 6 - k, cx + 1 - k // 2] = col
        # Cape Town Stadium, Green Point: a white drum ~4 px high, ~13 px wide
        sx = int(px(0.835))
        for yy in range(base - 4, base):
            inset = 1 if yy == base - 4 else 0
            for xx in range(sx + inset, sx + 13 - inset):
                if night:
                    img[yy, xx] = win if yy in (base - 4, base - 3) else c[2]
                else:
                    img[yy, xx] = c[0] if yy != base - 2 else c[1]
        # cableway: lower station on Tafelberg Road, upper station on the plateau's western end
        ux, uy = int(px(0.556)), S[int(px(0.556))]
        lx, ly = int(px(0.566)), 113
        if night:
            img[uy - 1, ux] = win
            img[uy - 1, ux + 1] = win
            img[ly, lx] = lamp
            img[ly, lx + 1] = lamp
            img[(uy + ly) // 2 + 2, ux + 1] = win          # a cable car on its way down
        else:
            img[uy - 1, ux] = c[1]
            img[uy - 1, ux + 1] = c[0]
            img[ly, lx] = c[0]
            img[ly, lx + 1] = c[1]

    # ---- foreground sprites: ships, rocks, beach, dune fynbos, walkers, gulls
    def paint_front(self):
        P, f, night = self.P, self.front, self.night
        r = rng(31)
        hull, ship = P.ramp('hull'), P('cloud', 0) if not night else P('cloud', 2)
        # ships at anchor (200-300 m at 8-12 km: 14-18 px long, 2-3 px high), red bottoms, white bridge aft
        for sx, sy, ln, kind in ((26, 134, 16, 'tanker'), (226, 135, 18, 'bulk'), (300, 133, 11, 'tanker')):
            for dx in range(ln):
                taper = 1 if dx == ln - 1 else 0
                f[sy - 1, sx + dx] = hull[1]
                if not taper:
                    f[sy, sx + dx] = hull[0]
            for dx in range(2, 5):
                f[sy - 2, sx + dx] = ship
                f[sy - 3, sx + dx] = ship
            f[sy - 4, sx + 3] = hull[1]
            if kind == 'bulk':
                for dx in (8, 12, 15):
                    f[sy - 2, sx + dx] = hull[1]
            if night:
                f[sy - 3, sx + 3] = P('win')
                f[sy - 2, sx + ln - 2] = P('win')
                f[sy - 4, sx + 3] = P('win')
        # a yacht (10 m mast at ~3 km: ~3 px)
        yx, yy = 170, 147
        for k, (a, b) in enumerate(((1, 1), (1, 2), (0, 2), (0, 3))):
            for xx in range(yx + a, yx + b + 1):
                f[yy - 4 + k, xx] = P('cloud', 1) if not night else P('cloud', 2)
        for xx in range(yx - 1, yx + 4):
            f[yy, xx] = hull[1]

    def shore(self, x, t=0.0):
        return 168 + 0.03 * x + 1.2 * math.sin(x * 0.045 + 1.3) + 0.9 * math.sin(2 * math.pi * t + x * 0.07)

    # ---- animated layers: sea (whitecaps, breakers, wash), tablecloth
    def paint_sea(self, img, t):
        P, night = self.P, self.night
        sea, foam = P.ramp('sea'), P.ramp('foam')
        sw = vnoise(51)
        r = rng(53)
        shore0 = np.array([168 + 0.03 * x + 1.2 * math.sin(x * 0.045 + 1.3) for x in range(W)])
        for x in range(W):
            sh = self.shore(x, t)
            for y in range(HZ, min(H, int(math.ceil(sh)) + 1)):
                d = (y - HZ) / max(1.0, shore0[x] - HZ)
                v = d * 6.6 + (sw(x * 0.07 + y * 1.3) - 0.5) * 1.1
                img[y, x] = sea[int(min(6, max(0, v)))]
        # streaks: one-row light runs on the swell, random lengths, blinking with seeded phases (periodic)
        for i in range(150):
            x, y = int(r.random() * W), HZ + 1 + int((r.random() ** 1.4) * 26)
            ln = 2 + int(r.random() * (2 + (y - HZ) * 0.18))
            ph = r.random()
            on = ((t + ph) % 1.0) < 0.6
            whitecap = r.random() < (0.04 + (y - HZ) * 0.006) and not night
            if whitecap:
                ln = 1 + int(r.random() * 2)
            if not on:
                continue
            for xx in range(x, min(W, x + ln)):
                if y < shore0[xx] - 22:
                    cur = img[y, xx]
                    if whitecap:
                        img[y, xx] = foam[0] if xx < x + ln - 1 else foam[1]
                    elif cur in sea[:-1]:
                        img[y, xx] = sea[sea.index(cur) + 1]
        if night:   # city light and moon glitter, broken vertical runs, colour-cycled by frame
            lights = [x for x in range(W) if self.back[HZ - 1, x] in (P('lamp'), P('win'))]
            for x in lights[::3]:
                if (x * 37) % 11 < 4:
                    continue
                ln = 2 + (x * 7) % 7
                for y in range(HZ, HZ + ln):
                    if ((y * 7 + x * 3 + int(t * 24)) % 6) < 2:
                        img[y, x] = self.back[HZ - 1, x]
            for y in range(HZ + 1, 160):
                w = 1 + (y - HZ) // 9
                for k in range(-w, w + 1):
                    x = 282 + k + int(2 * math.sin(y * 0.9))
                    if ((x * 5 + y * 3 + int(t * 24)) % 7) < 2 and 0 <= x < W:
                        img[y, x] = P('moon')
        # breakers: three rolling lines, spacing 6 px, each moves one spacing per loop (seamless)
        bn = vnoise(57)
        for k in range(4):
            off = 24 - 6 * (k + t)                      # rows above the shore
            if off < 1.5:
                continue
            # a line builds out of the swell far out and dies into the wash: no pop at the loop seam
            thr = 0.36 + max(0.0, off - 15) * 0.075 + max(0.0, 5 - off) * 0.18
            for x in range(W):
                sh = shore0[x]
                yb = int(round(sh - off + 0.9 * math.sin(x * 0.05 + off * 0.7)))
                seg = bn(x * 0.022 + off * 0.53)
                if seg < thr or yb <= HZ:
                    continue
                th = 1 if (off > 12 or seg < 0.45) else 2
                if off < 13:
                    img[yb - 1, x] = sea[2]
                for j in range(th):
                    img[yb + j, x] = foam[0]
                img[yb + th, x] = foam[1]
        # wash zone: lace of foam over pale water, edge breathing with the loop
        ln = vnoise(59)
        for x in range(W):
            sh = self.shore(x, t)
            for y in range(int(sh) - 3, int(math.ceil(sh)) + 1):
                if y >= H:
                    continue
                v = ln(x * 0.15 + y * 0.9 + 3 * math.sin(2 * math.pi * t))
                img[y, x] = foam[0] if v > 0.66 else foam[1] if v > 0.4 else foam[2] if y > sh - 2 else sea[6]

    def paint_beach(self, img, t):
        P = self.P
        sand, wet = P.ramp('sand'), P.ramp('wet')
        dn = vnoise(61)
        for x in range(W):
            sh = self.shore(x, t)
            top = int(math.ceil(sh)) + 1
            s0 = int(math.ceil(168 + 0.03 * x + 1.2 * math.sin(x * 0.045 + 1.3) + 0.9)) + 1
            for y in range(top, H):
                if y < s0 + 2:
                    img[y, x] = wet[1] if y < s0 + 1 else wet[0]
                elif y < s0 + 4:
                    img[y, x] = sand[2]
                else:
                    v = dn(x * 0.04 + y * 0.31)
                    img[y, x] = sand[0] if y > s0 + 10 + 6 * v else sand[1]

    def paint_tablecloth(self, img, t):
        P = self.P
        cl = P.ramp('cloud')
        n1, n2 = vnoise(71), vnoise(72)
        x0, x1 = PL0 - 1, int(px(0.598))
        ty = S[PL0]
        for x in range(x0, x1 + 1):
            # the cloud sits on the table (flat-topped, 2-4 px of puffs) and pours down the front face
            a = n1(x * 0.21)
            top = ty - 2 - int(round(2.2 * a))
            e = min(x - x0, x1 - x)
            if e < 7:
                top += int(round((7 - e) ** 2 / 12))          # rounded ends, not a cut slab
            fall = 2.5 + 6 * n2(x * 0.075) + 1.6 * math.sin(2 * math.pi * (t + x * 0.031))
            if x > PL1:
                fall *= 0.6
            bot = S[x] + int(round(fall))
            for y in range(top, bot + 1):
                if y < S[x]:
                    k = 0 if y < top + 1 or a > 0.6 else 1
                else:
                    depth = (y - S[x]) / max(1.0, fall)
                    k = 1 if depth < 0.55 else 2
                img[y, x] = cl[k]

    def frame(self, fi):
        t = (fi % NF) / NF
        img = self.back.copy()
        self.paint_tablecloth(img, t)
        self.paint_sea(img, t)
        self.paint_beach(img, t)
        m = self.front >= 0
        img[m] = self.front[m]
        self.paint_near(img, t)
        return img

    # ---- near foreground (drawn every frame, static): rocks in the wash, kelp, walkers, gulls, dune fynbos
    def paint_near(self, img, t):
        P, night = self.P, self.night
        rk, foam = P.ramp('rock'), P.ramp('foam')
        r = rng(81)
        # Malmesbury shale outcrops awash at the left (ref-2): flat-topped, dark, foam at the base
        for cx, cy, w, h in ((8, 172, 22, 6), (34, 171, 11, 4), (56, 168, 7, 3), (118, 156, 5, 2)):
            top = [cy - h + int(round(1.5 * math.sin(i * 0.7 + cx) + (i * 3 % 5) * 0.3)) for i in range(w)]
            for i in range(w):
                e = min(i, w - 1 - i)
                tt = top[i] + (2 - e if e < 2 else 0)
                for y in range(tt, cy + 1):
                    k = 0 if y == tt else 1 if y < cy - 1 else 2
                    if i > w * 0.6 and k == 1:
                        k = 2
                    img[y, cx + i] = rk[k]
            for i in range(-2, w + 2):
                if 0 <= cx + i < W and ((i * 5 + int(t * 6 * 3)) % 4) != 0:
                    img[cy + 1, cx + i] = foam[0] if (i % 3) else foam[1]
        # kelp wrack and shells along the high-water line (left half, balances the dune at the right)
        for i in range(9):
            x = 8 + int(r.random() * 190)
            y = int(178 + 0.03 * x + r.random() * 4)
            ln = 2 + int(r.random() * 3)
            for k in range(ln):                                # a twisted kelp frond: steps up or down by one
                yy = y - (1 if (k == 1 and i % 2) or (k == 2 and i % 3 == 0) else 0)
                img[yy, x + k] = P('restio', 3) if (k + i) % 3 else rk[1]
            if i % 4 == 1:
                img[y + 1, x + ln] = P('sand', 3)
        # two walkers at the waterline (1.75 m at ~150 m: 7-8 px) and their wet-sand shadows
        for wx, wy, shirt in ((140, 186, P('person', 1)), (144, 186, P('person', 2))):
            img[wy - 7, wx] = P('person', 0)
            img[wy - 7, wx + 1] = P('person', 0)
            for y in range(wy - 6, wy - 3):
                img[y, wx] = shirt
                img[y, wx + 1] = shirt
            img[wy - 3, wx] = P('person', 2)
            img[wy - 2, wx] = P('person', 2)
            img[wy - 1, wx] = P('person', 2)
            img[wy - 2, wx + 1] = P('person', 2)
            img[wy - 1, wx + 1] = P('person', 2)
            img[wy, wx + 1] = P('wet', 1) if not night else P('sand', 3)
            img[wy, wx + 2] = P('wet', 1) if not night else P('sand', 3)
        # kelp gulls standing on the sand
        for gx, gy in ((92, 190), (99, 192), (210, 186)):
            img[gy - 2, gx + 1] = P('gull', 0)
            img[gy - 1, gx] = P('gull', 1)
            img[gy - 1, gx + 1] = P('gull', 1)
            img[gy - 1, gx + 2] = P('gull', 0)
            img[gy, gx + 1] = P('rock', 1)
        # dune at the right (ref-4, ref-5): sand ridge carrying restios, grey dune scrub and sour fig mats
        sand = P.ramp('sand')
        dn = vnoise(91)
        dune = {}
        for x in range(206, W):
            u = (x - 206) / (W - 206)
            dune[x] = int(round(199 - 26 * math.sin(min(1.0, u * 1.25) * math.pi / 2) + 2.5 * (dn(x * 0.11) - 0.5)))
            for y in range(dune[x], H):
                img[y, x] = sand[1] if y < dune[x] + 2 else sand[2]
        # left dune lip, low, with sour fig
        for x in range(0, 30):
            dune[x] = int(round(198 + (x / 30) ** 1.5 * 8 + (dn(x * 0.2 + 50) - 0.5) * 2))
            for y in range(dune[x], H):
                img[y, x] = sand[1] if y < dune[x] + 1 else sand[2]
        rs, sc, fg = P.ramp('restio'), P.ramp('scrub'), P.ramp('fig')
        pr = rng(93)
        plants = []
        for i in range(70):
            x = 208 + int(pr.random() ** 0.7 * (W - 210))
            kind = pr.random()
            plants.append((x, kind, pr.random(), pr.random()))
        for i in range(12):
            plants.append((int(pr.random() * 28), 0.95 * pr.random() + 0.04 if i % 3 else 0.99, pr.random(), pr.random()))
        plants.sort(key=lambda p: dune.get(p[0], H))
        for x, kind, a, b in plants:
            if x not in dune:
                continue
            gy = min(H - 1, dune[x] + 1 + int(a * 4))
            if kind < 0.45:            # restio clump: vertical culms, seed heads lit
                n = 3 + int(b * 4)
                for j in range(n):
                    cx = x + j - n // 2 + (1 if j % 2 and a > 0.5 else 0)
                    if not (0 <= cx < W):
                        continue
                    hgt = 4 + int(((j * 37 + x * 13) % 7) * (0.6 + b))
                    lean = (j - n / 2) * 0.12
                    for k in range(hgt):
                        yy = gy - k
                        xx = int(round(cx + lean * k))
                        if 0 <= xx < W and 0 <= yy < H:
                            img[yy, xx] = rs[3] if k < 2 else rs[2] if k < hgt - 2 else rs[1]
                    xx = int(round(cx + lean * hgt))
                    if 0 <= xx < W and gy - hgt >= 0:
                        img[gy - hgt, xx] = rs[0]
            elif kind < 0.8:           # grey-green dune scrub mound
                w = 4 + int(b * 5)
                hh = 2 + int(a * 3)
                for i in range(w):
                    e = 1 - abs((i + 0.5) / w * 2 - 1)
                    top = gy - int(round(hh * math.sqrt(max(0, e))))
                    for yy in range(top, gy + 1):
                        xx = x + i - w // 2
                        if 0 <= xx < W and yy < H:
                            img[yy, xx] = sc[0] if yy == top and i > w // 3 else sc[1] if yy < gy - 1 else sc[2]
            else:                      # sour fig mat: low, green with red-tipped leaves
                w = 5 + int(b * 6)
                for i in range(w):
                    xx = x + i - w // 2
                    if not (0 <= xx < W):
                        continue
                    for yy in (gy - 1, gy):
                        if yy < H:
                            img[yy, xx] = fg[0]
                    if (i * 3 + x) % 4 == 1 and gy - 2 >= 0:
                        img[gy - 2, xx] = fg[1] if not night else fg[0]


def to_pimage(P, img, scale=SCALE):
    im = Image.fromarray(img.astype(np.uint8), 'P')
    flat = []
    for c in P.cols:
        flat += list(c)
    im.putpalette(flat + [0] * (768 - len(flat)))
    return im.resize((W * scale, H * scale), Image.NEAREST) if scale != 1 else im


def main():
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else sys.argv[1]
    os.makedirs(out, exist_ok=True)
    stats = {}
    for tod, hour in (('day', '12.00'), ('night', '21.00')):
        sc = Scene(tod)
        f0 = sc.frame(0)
        assert f0.min() >= 0
        to_pimage(sc.P, f0).convert('RGB').save(os.path.join(out, f'{PEAK}-h{hour}-app.png'))
        to_pimage(sc.P, f0, 1).convert('RGB').save(os.path.join(out, f'{PEAK}-h{hour}-native.png'))
        stats[tod] = dict(palette_entries=len(sc.P.cols), palette_before_merge=sc.P.raw_entries,
                          merged=sc.P.merged, colours_in_frame=int(len(np.unique(f0))))
        if '--loop' in sys.argv:
            raw = [sc.frame(fi) for fi in range(NF)]
            frames = [to_pimage(sc.P, fr) for fr in raw]
            steps = [int((raw[(i + 1) % NF] != raw[i]).sum()) for i in range(NF)]
            # frame(NF) == frame(0) by construction (all motion is a function of fi mod NF); the real seam test
            # is that the last->first step is no bigger than an ordinary step
            stats[tod]['loop_seam_pixels'] = int((sc.frame(NF) != f0).sum())
            stats[tod]['seam_step_pixels'] = steps[-1]
            stats[tod]['step_pixels_median_max'] = [int(np.median(steps)), max(steps)]
            name = f'b-pixel-{PEAK}-loop.gif' if tod == 'day' else f'b-pixel-{PEAK}-night-loop.gif'
            frames[0].save(os.path.join(out, name), save_all=True, append_images=frames[1:],
                           duration=int(1000 / FPS), loop=0, optimize=False, disposal=1)
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'merged'} for k, v in stats.items()}))


if __name__ == '__main__':
    main()
