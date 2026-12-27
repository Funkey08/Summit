"""Ama Dablam (6,812 m) from the Tengboche meadow (3,855 m), detailed pixel art, Track B set.

Late-October clear day (gold birches, tawny meadow) and a moonlit night.
Native canvas 320x205, one indexed palette per time of day (<= 48 entries), shown x4 = 1280x820.
Style base: the board Fuji (night/2026-12-26/b-dir-board); Palette merge and sky seams copied from it.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/ama-dablam.py --out <dir> [--loop]
"""
import json, math, os, sys
import numpy as np
from PIL import Image

PEAK = 'ama-dablam'
W, H, SCALE = 320, 205, 4
FPS, LOOP_S = 10, 6
NF = FPS * LOOP_S

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
BY = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]

# ---------------------------------------------------------------- palette (day; night derived + overrides)
DAY = dict(
    sky=['#1f5fb8', '#2a6cc4', '#3679cd', '#4688d5', '#5a98dc', '#73a9e2'],
    cloud=['#ffffff', '#dfe8f2', '#b6c7da', '#93a8c2'],
    snow=['#f7f9fc', '#d9e4f1', '#adc0dc', '#8499c0'],          # spire ice: white -> blue gully shadow
    rock=['#a6a3a4', '#85817f', '#66625f', '#4b4846'],          # grey granite, slightly warm
    far=['#e4ecf6', '#bccbe2', '#8fa3c6', '#7a86a6'],           # Lhotse-Nuptse wall (cooler, lighter)
    spur=['#a08a5c', '#8a744a', '#6f5d3c', '#57482f'],          # brown-olive upper spurs
    spurfar=['#8e8a7a', '#77746a'],                             # far grey-brown spur faces
    forest=['#3e5238', '#2f4130', '#233226', '#18241b'],        # fir / rhododendron forest
    meadow=['#c9a66b', '#b48f57', '#9a7848', '#7c5f3a'],        # tawny short grass
    trail=['#d8c3a0', '#b9a283'],
    stone=['#9a948a', '#77716a', '#57524c'],
    white=['#efece4', '#cdc8bd'],                               # whitewash
    maroon=['#7a2a2a', '#521c20'],
    gold=['#f2c14a', '#c98f2a'],
    roofr=['#c4453a', '#8f2f2c'], roofg=['#3f8f6a', '#2c6a4e'], roofb=['#4f7fb0', '#36597f'],
    birch=['#f0c24a', '#d49a2c', '#a8701f'],
    trunk=['#efe8dc', '#4a3a2e', '#2c221c'],
    yak=['#3a2c26', '#1f1814'],
    flag=['#d8463a', '#f4d34a', '#3c9a5c', '#3d76c8', '#f4f2ea'],
    win='#3a2e2e', lamp='#3a2e2e', moon='#fffbea', star='#ffffff', star2='#ffffff',
)

NIGHT_OVR = dict(
    sky=['#03060e', '#050a18', '#081024', '#0c1631', '#111e3e', '#18284c'],
    cloud=['#7b88ad', '#5f6b92', '#475379', '#333d5e'],
    snow=['#d3ddf2', '#a7b5da', '#7b8bbb', '#56649a'],
    rock=['#5a5f80', '#474c6c', '#373b58', '#282c45'],
    far=['#b9c6e6', '#93a2cc', '#6c7aa8', '#545f88'],
    win='#ffcf6e', lamp='#ffa94f', moon='#f6f1dc', star='#fff8e6', star2='#8f9cc4',
)
PROTECT = {'moon', 'win', 'lamp', 'star', 'star2', 'flag'}
PAL_TARGET = 48


def hexrgb(h):
    n = int(h[1:], 16)
    return (n >> 16 & 255, n >> 8 & 255, n & 255)


def night_col(c, k):
    """Below the treeline everything sinks to blue-black (ref-3); hue kept faintly."""
    r, g, b = hexrgb(c)
    lum = 0.3 * r + 0.55 * g + 0.15 * b
    f = 0.16 if k in ('forest', 'yak', 'trunk') else 0.22
    if k in ('white', 'trail', 'stone'):
        f = 0.3
    nr, ng, nb = r * f * 0.7 + 6, g * f * 0.8 + 8, b * f * 0.9 + 16 + lum * 0.05
    return '#%02x%02x%02x' % tuple(int(max(0, min(255, v))) for v in (nr, ng, nb))


def make_spec(tod):
    if tod == 'day':
        return DAY
    spec = {}
    for k, v in DAY.items():
        if k in NIGHT_OVR:
            spec[k] = NIGHT_OVR[k]
        elif isinstance(v, list):
            spec[k] = [night_col(c, k) for c in v]
        else:
            spec[k] = night_col(v, k)
    spec['flag'] = [night_col(c, 'flag') for c in DAY['flag']]
    return spec


class Palette:
    """Copied from the board Fuji: merge near-duplicates of different ramps until <= target."""
    def __init__(self, spec, target=PAL_TARGET):
        self.cols, self.idx = [], {}
        keys = []
        for k, v in spec.items():
            for j, c in enumerate(v if isinstance(v, list) else [v]):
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


def noise2(seed, sx, sy):
    """Smooth 2-D value noise on the canvas grid (sum of two octaves), 0..1."""
    r = rng(seed)
    out = np.zeros((H, W))
    for amp, cs in ((0.65, 1.0), (0.35, 2.3)):
        gh, gw = int(H / sy * cs) + 3, int(W / sx * cs) + 3
        g = r.random((gh, gw))
        ys = np.arange(H) / sy * cs
        xs = np.arange(W) / sx * cs
        y0, x0 = np.floor(ys).astype(int), np.floor(xs).astype(int)
        ty, tx = ys - y0, xs - x0
        ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
        a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
        top = a + (b - a) * tx[None, :]
        bot = c + (d - c) * tx[None, :]
        out += amp * (top + (bot - top) * ty[:, None])
    return out


def vnoise2(seed, n=256):
    """Smooth 2-D value noise f(u, v) on arbitrary coordinates, 0..1."""
    g = rng(seed).random((n, n))

    def f(u, v):
        i, j = int(math.floor(u)), int(math.floor(v))
        tu, tv = u - i, v - j
        tu, tv = tu * tu * (3 - 2 * tu), tv * tv * (3 - 2 * tv)
        a, b = g[j % n, i % n], g[j % n, (i + 1) % n]
        c, d = g[(j + 1) % n, i % n], g[(j + 1) % n, (i + 1) % n]
        return (a + (b - a) * tu) * (1 - tv) + (c + (d - c) * tu) * tv
    return f


def poly_ridge(pts, jitter=0.0, seed=1, freq=0.35):
    """Piecewise-linear ridge through (x, y) points, plus a little crisp roughness."""
    xs = np.arange(W) + 0.5
    px, py = zip(*pts)
    y = np.interp(xs, px, py)
    if jitter:
        n = vnoise(seed)
        y = y + (n(xs * freq) - 0.5) * jitter
    return y


def despeckle(img, region, keep=()):
    """Remove lone pixels (differing from all 4 neighbours) inside a region: no speckle."""
    out = img.copy()
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if not region[y, x] or img[y, x] in keep:
                continue
            v = img[y, x]
            nb = [img[y - 1, x], img[y + 1, x], img[y, x - 1], img[y, x + 1]]
            if all(n != v for n in nb):
                vals, cnt = np.unique(nb, return_counts=True)
                out[y, x] = vals[np.argmax(cnt)]
    return out


# ---------------------------------------------------------------- geometry (native px)
# Summit at ~66 % of the width as in the app's view (azimuth 74.5, FOV 58); profile from ref-1 (Tengboche,
# Oct 2022): one hooked tooth, steep straight right ridge, long stepped left arm with rock towers to a
# lower snowy shoulder.  ref-1 measured: summit (0.66,0.16), notch (0.45,0.41), left shoulder peak
# (0.30,0.35), right ridge (0.73,0.30)->(0.84,0.50); scaled 0.159 native px per ref-1 px.
SX, SY = 208, 30
AD_PTS = [(80, 112), (96, 98), (108, 88), (118, 79), (126, 70), (134, 62), (140, 57), (146, 53),
          (151, 52), (155, 54), (158, 53), (162, 57), (166, 56), (170, 60), (174, 62), (177, 59),
          (181, 55), (186, 50), (191, 44), (196, 38), (201, 33), (205, 30), (208, 29), (211, 30),
          (213, 33), (217, 42), (221, 51), (225, 58), (229, 64), (234, 70), (240, 77), (246, 83),
          (252, 88), (262, 94), (275, 100), (290, 105)]
# Lhotse (az ~50 -> x ~27) and its wall to the left edge, Lhotse Shar to its right (ref-3, ref-2, ref-6).
LH_PTS = [(0, 63), (8, 60), (16, 56), (22, 52), (27, 49), (31, 51), (35, 55), (40, 56), (45, 54),
          (50, 58), (58, 64), (66, 70), (76, 78), (88, 86), (100, 94), (115, 102)]
# Near spurs across the Imja gorge (dark lower forest, brown-olive grass above): the right one hides the
# foot of the right ridge (ref-1); the left one rises to the left edge (ref-3).
SPUR_R = [(150, 135), (170, 128), (190, 121), (210, 114), (232, 106), (255, 98), (280, 90), (300, 84),
          (320, 79)]
SPUR_L = [(0, 104), (20, 108), (45, 115), (70, 122), (95, 129), (120, 135), (145, 140), (165, 146)]
SPUR_MID = [(40, 116), (70, 113), (100, 109), (125, 105), (145, 103), (165, 106), (190, 111),
            (215, 117)]                                                            # far spur in the gap
RIM = [(0, 170), (60, 168), (120, 167), (180, 167), (240, 168), (320, 166)]       # meadow edge


class Scene:
    def __init__(self, tod):
        self.tod = tod
        self.night = tod == 'night'
        self.P = Pal = Palette(make_spec(tod))
        self.base = np.zeros((H, W), dtype=np.int16)
        self.paint_sky()
        self.stars = self.make_stars() if self.night else []
        self.paint_lhotse()
        self.paint_ama_dablam()
        self.cloud_mask_back = None
        self.clouds = self.make_clouds()
        self.front = np.full((H, W), -1, dtype=np.int16)    # layers in front of the clouds
        self.paint_spurs()
        self.paint_meadow()
        self.paint_buildings()
        self.paint_trees()
        self.paint_yaks()
        self.flag_strings = self.make_flags()

    # ------------------------------------------------ sky
    def paint_sky(self):
        P, img = self.P, self.base
        ramp = np.array(P.ramp('sky'))
        n = len(ramp) - 1
        xs = np.arange(W) + 0.5
        bounds = [8 + k * 22 for k in range(n)]
        bx = [b + 2.0 * np.sin(xs * 0.029 + i * 1.7) + 0.8 * np.sin(xs * 0.083 + i * 0.6)
              for i, b in enumerate(bounds)]
        SEAM = 4
        for y in range(H):
            k = sum((y + 0.5 >= b).astype(int) for b in bx)
            row = ramp[np.minimum(n, k)]
            for bi, b in enumerate(bx):
                f = (y + 0.5 - (b - SEAM / 2)) / SEAM
                inseam = np.abs(y + 0.5 - b) < SEAM / 2
                row = np.where(inseam, np.where(f > BY[y], ramp[bi + 1], ramp[bi]), row)
            img[y] = row
        if self.night:   # moon: a crisp crescent, upper right, no halo
            cx, cy, r = 284, 20, 4.6
            for y in range(10, 30):
                for x in range(274, 295):
                    if math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= r and \
                            math.hypot(x + 0.5 - cx + r * 0.55, y + 0.5 - cy + r * 0.2) >= r * 0.85:
                        img[y, x] = P('moon')

    def make_stars(self):
        r = rng(55)
        st = []
        while len(st) < 70:
            x, y = int(r.random() * W), int(r.random() * 100)
            if r.random() > (1 - y / 110):         # fewer stars low in the sky
                continue
            if abs(x - 284) < 12 and abs(y - 20) < 12:
                continue
            st.append((x, y, r.random() < 0.18, int(r.random() * NF)))
        return st

    # ------------------------------------------------ Lhotse-Nuptse wall (far, white, fluted)
    def paint_lhotse(self):
        P, img = self.P, self.base
        top = poly_ridge(LH_PTS, 1.6, 21, 0.5)
        far = P.ramp('far')
        fl = vnoise2(23)
        rk = noise2(24, 7, 9)           # buttresses run down the wall
        self.lh_top = top
        for x in range(0, 125):
            t = int(math.ceil(top[x]))
            for y in range(t, 112):
                d = y - t
                # flutes: down-slope streaks of irregular length and spacing, slanting with the face
                u = (x - 0.22 * d) * 0.6
                s = fl(u, d * 0.1)
                k = 0 if s < 0.52 else 1
                if d > 22:
                    k = 1 if s < 0.6 else 2
                if rk[y, x] > 0.8 and d > 12:         # a few rock buttresses low on the wall
                    k = 2
                if 26 <= x <= 34 and d < 6 and x > 27 + d * 0.0:
                    k = max(k, 2 if x > 29 else k)    # Lhotse's summit rock on the shaded side
                img[y, x] = far[k]
        # value: the lower wall sinks into a pale haze band (valley air)
        self.base = despeckle(img, np.ones((H, W), bool), keep=())

    # ------------------------------------------------ Ama Dablam
    def paint_ama_dablam(self):
        P, img = self.P, self.base
        top = poly_ridge(AD_PTS, 1.4, 31, 0.6)
        top[205:212] = np.minimum(top[205:212], [30, 29.4, 29, 29, 29.4, 30, 31])
        self.ad_top = top
        snow, rock = P.ramp('snow'), P.ramp('rock')
        rk2 = vnoise2(33)
        fl = vnoise(34)
        mask = np.zeros((H, W), bool)
        for x in range(75, W):
            t = int(math.ceil(top[x]))
            for y in range(max(0, t), 140):
                mask[y, x] = True
                d = y - t
                # lighting: faces left of the fall lines from the summit are in light, the right
                # flank (right of x 214) and the steep right ridge face are shaded
                dx = x - SX
                shade = 0
                if x > 213 + (y - SY) * 0.55:
                    shade = 2
                # flutes follow the fall line fanning from the summit
                ang = math.atan2(dx, max(1.0, y - SY + 6))
                s = math.sin(ang * 26 + fl(y * 0.12) * 2.5)
                k = (0 if s > -0.25 else 1) + shade
                # rock: ribs along the fall lines (noise stretched down-slope), more on the left arm and
                # low on the massif, the face under the summit mostly ice (ref-1)
                rr = 0.7 * rk2(ang * 16, y * 0.07) + 0.3 * rk2(ang * 40 + 50, y * 0.2)
                rock_thr = 0.63
                if x < 182:
                    rock_thr -= 0.08                    # the left arm is rockier
                if 188 < x < 222 and y < 80:
                    rock_thr += 0.08
                rock_thr -= max(0, (y - 82)) * 0.005
                if d < 2:
                    rock_thr += 0.25                    # ridge crest stays snowy (corniced)
                if abs(dx) < 4 and y < 44:
                    rock_thr += 0.3                     # the summit cap is ice
                if rr > rock_thr:
                    # granite ribs: lit crest / mid / shaded gully by a finer down-slope noise
                    q = rk2(ang * 46 + 90, y * 0.12)
                    kk = 0 if q > 0.64 else 1 if q > 0.38 else 2
                    if shade:
                        kk += 1
                    if s > 0.82 and q < 0.5 and y > 70:
                        img[y, x] = snow[1 + min(1, shade)]      # snow streaks down the gullies
                    else:
                        img[y, x] = rock[min(3, kk)]
                else:
                    img[y, x] = snow[min(3, k)]
        # the Dablam: a bulging hanging glacier left-under the summit (ref-1): pale lumpy apron on top,
        # a two-row blue serac cliff along its lower lip
        gx, gy, grx, gry = 198, 47, 15, 5.0
        lip = vnoise(36)
        for x in range(gx - grx - 1, gx + grx + 2):
            nx = (x + 0.5 - gx) / grx
            if abs(nx) > 1:
                continue
            yb = gy + gry * math.sqrt(1 - nx * nx) * (0.8 + 0.4 * lip(x * 0.5))   # lower lip
            yt = gy - gry * 0.9 * math.sqrt(1 - nx * nx)
            for y in range(int(yt), int(yb) + 1):
                if y >= top[x] + 2:
                    img[y, x] = snow[0]
            ybi = int(yb)
            for dy, c in ((1, snow[2]), (2, snow[3])):
                if abs(nx) < 0.92 and ybi + dy >= top[x] + 2:
                    img[ybi + dy, x] = c
            # the rock step the glacier hangs over: grey granite under the ice cliff (ref-1)
            dep = int(2 + 3 * (1 - nx * nx) * (0.6 + 0.8 * lip(x * 0.9 + 7)))
            for dy in range(3, 3 + dep):
                if abs(nx) < 0.85:
                    img[ybi + dy, x] = rock[1] if lip(x * 0.7 + dy * 5.3 + 40) > 0.42 else rock[2]
        # snowy dark rock ribs down the right flank (the mother's right arm) & left arm towers
        for (x0, y0, ln, sl) in ((224, 60, 22, 0.35), (233, 70, 16, 0.5), (170, 64, 20, -0.15),
                                 (157, 58, 18, -0.25), (143, 60, 22, -0.4)):
            for i in range(ln):
                yy = y0 + i
                xx = int(round(x0 + i * sl))
                for w in (0, 1):
                    if 0 <= xx + w < W and mask[yy, xx + w]:
                        img[yy, xx + w] = rock[2] if w == 0 else rock[1]
        self.base = despeckle(img, mask)
        self.ad_mask = mask

    # ------------------------------------------------ clouds (in the gorge, at 4,500-5,500 m)
    def make_clouds(self):
        r = rng(77)
        out = []
        specs = [(40, 9, 70, 104), (30, 7, 132, 108), (22, 6, 250, 92), (46, 10, 300, 112)]
        for w, h, x, y in specs:
            out.append((self.cloud_sprite(r, w, h), x, y))
        return out

    def cloud_sprite(self, r, w, h):
        spr = np.full((h, w), -1, dtype=np.int16)
        ramp = self.P.ramp('cloud')
        n = 6 + int(r.random() * 4)
        circles = []
        for i in range(n):
            u = (i + 0.5 + (r.random() - 0.5) * 0.7) / n
            cr = h * (0.25 + 0.45 * math.sin(math.pi * u)) * (0.8 + r.random() * 0.4)
            cr = min(h / 1.6, cr, w / 2.2)
            circles.append((cr + u * (w - 2 * cr), h - cr * (0.55 + r.random() * 0.2), cr))
        for y in range(h):
            for x in range(w):
                v = 9
                for cx, cy, cr in circles:
                    nx, ny = (x + 0.5 - cx) / cr, (y + 0.5 - cy) / cr
                    if nx * nx + ny * ny <= 1:
                        v = min(v, ny * 0.85 + nx * 0.3)
                if v == 9:
                    continue
                th = (BAYER[y & 3][x & 3] - 0.5) * 0.2
                k = 0 if v + th < -0.35 else 1 if v + th < 0.2 else 2 if v + th < 0.55 else 3
                if y >= h - 2:
                    k = max(k, 2)
                spr[y, x] = ramp[k]
        return spr

    # ------------------------------------------------ near spurs across the gorge
    def paint_spurs(self):
        P, f = self.P, self.front
        spur, forest, sfar = P.ramp('spur'), P.ramp('forest'), P.ramp('spurfar')
        pat = noise2(41, 6, 4)
        fl = vnoise(42)
        # far spur in the gap: a darker forested ridge, grass on top (not a grey slab)
        tm = poly_ridge(SPUR_MID, 1.5, 43, 0.4)
        spr2 = vnoise(47)
        for x in range(40, 215):
            t0 = int(math.ceil(tm[x]))
            fyy = t0 + 3 + spr2(x * 0.3) * 4
            for y in range(t0, H):
                if y >= fyy:
                    f[y, x] = forest[2] if pat[y, x] > 0.5 else forest[3]
                else:
                    f[y, x] = sfar[0] if (y - t0 < 1 or pat[y, x] > 0.62) else sfar[1]
        for pts, seed, lit in ((SPUR_L, 44, 1), (SPUR_R, 45, 0)):
            t = poly_ridge(pts, 2.2, seed, 0.3)
            x0, x1 = int(pts[0][0]), int(pts[-1][0])
            for x in range(max(0, x0), min(W, x1)):
                tt = int(math.ceil(t[x]))
                # forest line: about 18 px below the crest, ragged with fir spires
                fy = tt + 26 + fl(x * 0.25 + seed) * 10
                if (x * 7 + seed) % 5 == 0:
                    fy -= 2 + (x % 3)
                for y in range(tt, H):
                    p = pat[y, x]
                    if y >= fy:
                        k = 1 if p > 0.6 else 2
                        if y > fy + 12:
                            k = 2 if p > 0.55 else 3
                        f[y, x] = forest[k]
                    else:
                        # grass and juniper patches, light on the sun side and on the crest
                        k = 1 if p > 0.5 else 2
                        if p < 0.26:
                            k = 3                     # juniper scrub patches
                        if lit and p > 0.7:
                            k = 0
                        if y - tt < 1:
                            k = 0 if lit else 1
                        f[y, x] = spur[k]
        # fir spires breaking the forest line (narrow tiers, ref-4 / notes: Abies spectabilis)
        r = rng(46)
        for _ in range(40):
            x = int(r.random() * W)
            col = f[:, x]
            ys = np.where(col == forest[1])[0]
            if len(ys) == 0:
                continue
            y = ys[0]
            hgt = 3 + int(r.random() * 3)
            for i in range(hgt):
                for dx in range(-(i // 2), i // 2 + 1):
                    if 0 <= x + dx < W and f[y - hgt + i, x + dx] != -1:
                        f[y - hgt + i, x + dx] = forest[1] if dx <= 0 else forest[2]
        self.front = despeckle(f, f >= 0, keep=(-1,))

    # ------------------------------------------------ meadow
    def paint_meadow(self):
        P, f = self.P, self.front
        md, tr = P.ramp('meadow'), P.ramp('trail')
        rim = poly_ridge(RIM, 1.2, 51, 0.5)
        pat = noise2(52, 14, 5)
        self.rim = rim
        for x in range(W):
            for y in range(int(math.ceil(rim[x])), H):
                d = y - rim[x]
                p = pat[y, x]
                k = 0 if p > 0.62 else 1 if p > 0.4 else 2
                if d > 26:
                    k = min(3, k + 1)               # the near grass darker (value: near dark)
                if d < 1.5:
                    k = 2
                f[y, x] = md[k]
        # the worn trail: from the bottom left up to the gate, a curving dirt band (ref-5)
        for y in range(186, H):
            u = (y - 186) / (H - 186)
            cx = 222 - 150 * u ** 1.4 + 10 * math.sin(u * 4)
            wdt = 1.5 + 5 * u
            for x in range(int(cx - wdt), int(cx + wdt) + 1):
                if 0 <= x < W:
                    f[y, x] = tr[0] if x < cx + wdt * 0.4 else tr[1]
        self.front = despeckle(f, np.ones((H, W), bool))

    # ------------------------------------------------ buildings (one scale: ~1.4 px per metre)
    def rect(self, x0, y0, x1, y1, c):
        self.front[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] = c

    def lodge(self, x, base, w, roof, storeys=2, lit=(), stone_base=False, annex=0):
        P = self.P
        wall = P.ramp('white') if roof != 'roofg' else P.ramp('stone')
        st = P.ramp('stone')
        h = 4 * storeys + 1
        if annex:   # a lower one-storey kitchen/annex against the gable, stone, own roof
            ax = x + w if annex > 0 else x - 7
            self.rect(ax, base - 4, ax + 7, base, st[1])
            self.rect(ax, base - 5, ax + 7, base - 4, P.ramp(roof)[1])
        self.rect(x, base - h, x + w, base, wall[0])
        self.rect(x + w - 2, base - h, x + w, base, wall[1])                 # shaded gable end
        if stone_base:
            self.rect(x, base - 4, x + w, base, st[1])
            self.rect(x + w - 2, base - 4, x + w, base, st[2])
        # tin roof: low pitch, overhanging eaves
        rp = P.ramp(roof)
        self.rect(x - 1, base - h - 1, x + w + 1, base - h, rp[1])
        self.rect(x, base - h - 3, x + w, base - h - 1, rp[0])
        self.rect(x + 2, base - h - 4, x + w - 2, base - h - 3, rp[0])
        # windows: dark frames by day, a few lit at night (people live here)
        n = 0
        for s in range(storeys):
            wy = base - 3 - 4 * s
            for wx in range(x + 2, x + w - 3, 4):
                c = P('win')
                if self.night and (n in lit):
                    c = P('lamp') if n % 2 else P('win')
                elif self.night:
                    c = wall[1]
                self.rect(wx, wy - 1, wx + 2, wy + 1, c)
                n += 1
        self.rect(x + w // 2 - 1, base - 3, x + w // 2 + 1, base, P('maroon', 1))   # door

    def paint_buildings(self):
        P = self.P
        # lodges on the meadow's south-west side (ref-3, ref-5): two-storey, coloured tin roofs
        self.lodge(14, 183, 22, 'roofg', lit=(1, 4), annex=1)
        self.lodge(46, 180, 18, 'roofr', lit=(0,), stone_base=True)
        self.lodge(73, 182, 22, 'roofb', lit=(2, 3), annex=-1)
        self.lodge(99, 178, 13, 'roofr', storeys=1, lit=(1,), stone_base=True)
        # stone wall along the meadow from the lodges to the gompa (low, 1-2 courses)
        st = P.ramp('stone')
        r = rng(71)
        x = 170
        while x < 236:                                                       # dry-stone courses, uneven blocks
            for row, (y0, y1) in enumerate(((184, 185), (185, 186))):
                xx = x + (row * 2)
                w = 2 + int(r.random() * 3)
                self.rect(xx, y0, min(236, xx + w), y1, st[0] if r.random() < 0.55 else st[1])
            x += 2 + int(r.random() * 3)
        self.rect(170, 186, 236, 187, st[2])
        # the gompa (ref-4, ref-6): 3 storeys whitewashed, maroon window frames, dark frieze,
        # stacked roofs with a gilded finial; ~25 m wide -> 34 px, ~14 m -> 20 px
        gx0, gx1, gb = 240, 274, 184
        wh, mr, gd = P.ramp('white'), P.ramp('maroon'), P.ramp('gold')
        self.rect(gx0, gb - 16, gx1, gb, wh[0])
        self.rect(gx1 - 4, gb - 16, gx1, gb, wh[1])
        self.rect(gx0, gb - 2, gx1, gb, st[1])                                 # stone plinth
        lit = {(0, 2), (1, 4), (2, 1)}
        for s in range(3):
            wy = gb - 5 - s * 4
            for i, wx in enumerate(range(gx0 + 2, gx1 - 3, 5)):
                c = mr[0]
                if self.night:
                    c = P('lamp') if (s, i) in lit else mr[1]
                self.rect(wx, wy, wx + 3, wy + 2, c)
                if not self.night:
                    self.rect(wx + 1, wy, wx + 2, wy + 2, mr[1])
        self.rect(gx0, gb - 18, gx1, gb - 16, mr[1])                            # maroon frieze
        self.rect(gx0 - 2, gb - 19, gx1 + 2, gb - 18, st[2])                     # main roof eaves
        self.rect(gx0 + 6, gb - 22, gx1 - 6, gb - 19, wh[0])                     # upper hall
        self.rect(gx0 + 6, gb - 22, gx0 + 22, gb - 21, mr[1])
        self.rect(gx0 + 4, gb - 23, gx1 - 4, gb - 22, st[2])
        self.rect(gx0 + 12, gb - 25, gx1 - 12, gb - 23, mr[1])                   # top pavilion
        self.rect(gx0 + 11, gb - 26, gx1 - 11, gb - 25, gd[1])
        cx = (gx0 + gx1) // 2
        self.rect(cx - 1, gb - 28, cx + 1, gb - 26, gd[0])                       # gilded finial
        self.rect(cx, gb - 29, cx + 1, gb - 28, gd[0])
        # the painted gate (kani) in front: maroon posts, golden roof (ref-4)
        kx, kb = 222, 189
        self.rect(kx, kb - 7, kx + 2, kb, mr[0])
        self.rect(kx + 8, kb - 7, kx + 10, kb, mr[0])
        self.rect(kx + 2, kb - 7, kx + 8, kb - 6, mr[1])
        self.rect(kx - 1, kb - 9, kx + 11, kb - 7, gd[0])
        self.rect(kx, kb - 10, kx + 10, kb - 9, gd[1])
        # the whitewashed chorten on its plinth beside the wall (ref-2), golden 13-ring spire
        cx, cb = 205, 186
        self.rect(cx - 5, cb - 2, cx + 6, cb, st[1])
        self.rect(cx - 4, cb - 4, cx + 5, cb - 2, wh[0])
        self.rect(cx - 3, cb - 7, cx + 4, cb - 4, wh[0])
        self.rect(cx + 2, cb - 7, cx + 4, cb - 2, wh[1])
        self.rect(cx - 1, cb - 8, cx + 2, cb - 7, gd[1])
        self.rect(cx, cb - 12, cx + 1, cb - 8, gd[0])
        self.rect(cx - 1, cb - 10, cx + 2, cb - 9, gd[0])
        # a second, smaller lodge row behind the gompa's right side
        self.lodge(278, 178, 16, 'roofb', storeys=1, lit=(0,))

    # ------------------------------------------------ trees and shrubs at the meadow edges
    def fir(self, x, base, h):
        """Himalayan fir: narrow dark spire with horizontal tiers (ref-4: tall, bare lower trunk)."""
        fr, tk = self.P.ramp('forest'), self.P.ramp('trunk')
        bare = h // 4
        self.rect(x, base - bare, x + 1, base, tk[2])
        for i in range(h - bare):
            y = base - bare - i
            tier = (i % 4)
            half = max(0, int((h - bare - i) * 0.26) - (1 if tier == 3 else 0))
            for dx in range(-half, half + 1):
                if 0 <= x + dx < W and 0 <= y < H:
                    self.front[y, x + dx] = (fr[0] if (dx <= -half + 1 and dx < 0 and tier < 3) else
                                             fr[1] if dx < 0 else fr[2] if dx == 0 else fr[3])
        self.front[base - h, x] = fr[2]

    def birch(self, x, base, h, r):
        """Himalayan birch: white papery trunk, gold October crown (night: dark)."""
        tk, bc = self.P.ramp('trunk'), self.P.ramp('birch')
        # crown: several small loose clumps up a leaning stem (Betula utilis is twisted, open-crowned)
        lean = 1 if r.random() < 0.5 else -1
        lumps = []
        for i in range(6):
            u = 0.35 + 0.65 * i / 5
            lumps.append((x + lean * u * 2 + (r.random() - 0.5) * h * 0.45, base - h * u,
                          1.6 + r.random() * h * 0.12, 1.3 + r.random() * h * 0.08))
        for i in range(h * 2 // 3):                                             # white papery stem
            xx = x + int(round(lean * i / max(1, h) * 2))
            self.front[base - 1 - i, xx] = tk[0] if i % 5 else tk[1]
        for y in range(base - h - 3, base - h // 4):
            for xx in range(x - 8, x + 9):
                best = 9
                for lx, ly, rx, ry in lumps:
                    nx, ny = (xx + 0.5 - lx) / rx, (y + 0.5 - ly) / ry
                    if nx * nx + ny * ny <= 1:
                        best = min(best, ny * 0.8 + nx * 0.4)
                if best == 9 or not (0 <= xx < W):
                    continue
                k = 0 if best < -0.3 else 1 if best < 0.35 else 2
                self.front[y, xx] = bc[k]

    def shrub(self, x, base, w, h):
        """Rhododendron / juniper thicket: low dark-green mound, lit top-left."""
        fr = self.P.ramp('forest')
        for y in range(base - h, base):
            for xx in range(x - w, x + w + 1):
                nx, ny = (xx - x) / w, (y - base + 0.5) / h
                if nx * nx + ny * ny <= 1 and 0 <= xx < W:
                    self.front[y, xx] = fr[0] if (ny < -0.6 and nx < 0.2) else fr[1] if nx < 0.3 else fr[2]

    def paint_trees(self):
        r = rng(61)
        # at the gorge rim behind the meadow: firs and birches (never on the open grass)
        for x, h in ((148, 22), (153, 18), (184, 16)):
            self.fir(x, 169, h)
        self.birch(160, 170, 14, r)
        self.birch(124, 169, 12, r)
        # firs and birches standing on the meadow edge left and right of the lodges / gompa
        for x, b, h in ((290, 182, 30), (300, 184, 36), (8, 184, 30)):
            self.fir(x, b, h)
        self.birch(282, 184, 18, r)
        self.birch(116, 186, 16, r)
        for x, b, w, h in ((134, 172, 5, 3), (176, 171, 4, 3), (196, 171, 5, 3), (230, 174, 6, 3),
                           (110, 186, 5, 3), (24, 190, 4, 2), (286, 190, 6, 3), (316, 204, 10, 8),
                           (304, 205, 7, 5)):
            self.shrub(x, b, w, h)
        # mani stones and a boulder lower left (foreground, grounded)
        self.shrub(40, 205, 11, 6)
        self.shrub(56, 205, 6, 4)
        # two trekkers on the trail (1.7 m -> 3-4 px this near), red and blue jackets, dark legs
        tk = self.P.ramp('trunk')
        for (px, py, jacket) in (((150, 199, ('roofr', 0)), (158, 197, ('roofb', 0))) if not self.night else ()):
            self.rect(px, py - 4, px + 1, py - 3, tk[1])                         # head / hat
            self.rect(px, py - 3, px + 2, py - 1, self.P(*jacket))               # jacket + pack
            self.rect(px, py - 1, px + 1, py, tk[2])                             # legs
        st = self.P.ramp('stone')
        for x0, y0, w, h in ((4, 198, 12, 4), (16, 200, 7, 3), (0, 194, 5, 6)):
            self.rect(x0, y0, x0 + w, y0 + h, st[1])
            self.rect(x0, y0, x0 + w - 2, y0 + 1, st[0])
            self.rect(x0 + w - 2, y0 + 1, x0 + w, y0 + h, st[2])

    def paint_yaks(self):
        yk = self.P.ramp('yak')
        wh = self.P.ramp('white')
        for x, y, face in ((132, 194, 1), (141, 196, -1), (170, 191, 1)):
            # yak: ~2.5 m long -> 4 px, 1.6 m -> 2-3 px; humped back, short legs, white patch
            self.rect(x, y - 2, x + 4, y, yk[0])
            self.rect(x + (1 if face > 0 else 0), y - 3, x + (3 if face > 0 else 2), y - 2, yk[0])
            hx = x + 4 if face > 0 else x - 1
            self.rect(hx, y - 2, hx + 1, y - 1, yk[1])
            self.rect(x, y, x + 1, y + 1, yk[1])
            self.rect(x + 3, y, x + 4, y + 1, yk[1])
            if x == 141 and not self.night:
                self.rect(x + 1, y - 2, x + 2, y - 1, wh[1])

    # ------------------------------------------------ prayer flags (each string tied to a pole or roof)
    def make_flags(self):
        P = self.P
        # (x0, y0, x1, y1, sag); poles drawn into the front layer
        tk = P.ramp('trunk')
        poles = [(232, 186, 16), (150, 190, 11)]
        for px, pb, ph in poles:
            self.rect(px, pb - ph, px + 1, pb, tk[1])
        strings = [(232, 170, 257, 157, 3.0),      # pole -> gompa top pavilion corner
                   (232, 171, 210, 174, 2.0),      # pole -> chorten spire
                   (150, 179, 107, 171, 3.5),      # pole -> lodge roof corner
                   (150, 180, 186, 180, 2.5)]      # pole -> rim fir
        return strings

    def draw_flags(self, img, fi):
        fc = self.P.ramp('flag')
        for si, (x0, y0, x1, y1, sag) in enumerate(self.flag_strings):
            n = int(abs(x1 - x0))
            for i in range(1, n, 2):
                u = i / n
                x = int(round(x0 + (x1 - x0) * u))
                y = int(round(y0 + (y1 - y0) * u + sag * 4 * u * (1 - u)))
                c = fc[(i // 2 + si) % 5]
                # flutter: each flag lifts one pixel on its own phase (period divides the loop)
                ph = (fi // 5 + i + si) % 4
                dy = 1 if ph == 0 else 0
                img[y + 1 - dy, x] = c
                if dy == 0:
                    img[y + 2, x] = c

    # ------------------------------------------------ frame
    def frame(self, fi):
        img = self.base.copy()
        P = self.P
        if self.night:
            for x, y, big, ph in self.stars:
                if img[y, x] not in P.ramp('sky'):
                    continue
                tw = ((fi + ph) % 30) < 2           # period 30 divides NF = 60: seamless
                img[y, x] = P('star2') if tw else P('star')
        # valley clouds sit still in the gorge (a slow drift cannot wrap seamlessly in a 6 s loop, and an
        # out-and-back drift would sway); they hide behind the spire, in front of the far wall
        for ci, (spr, x, y) in enumerate(self.clouds):
            h, w = spr.shape
            for yy in range(h):
                for xc in range(w):
                    X = x - 30 + xc
                    if 0 <= X < W and spr[yy, xc] >= 0 and not self.ad_mask[y + yy, X]:
                        img[y + yy, X] = spr[yy, xc]
        # a lammergeier circling over the Imja gorge (day): one lap per loop, whole pixels
        if not self.night:
            a = 2 * math.pi * fi / NF
            bx = int(round(150 + 26 * math.cos(a)))
            by = int(round(128 + 6 * math.sin(a)))
            up = (fi // 4) % 3 == 0                  # slow wing beats; mostly gliding
            pts = [(-2, 0), (-1, 0 if up else 1), (0, 1), (1, 0 if up else 1), (2, 0)] if up else \
                  [(-2, 1), (-1, 0), (0, 1), (1, 0), (2, 1)]
            for dx, dy in pts:
                img[by + dy, bx + dx] = P('yak', 1)
        fm = self.front >= 0
        img[fm] = self.front[fm]
        self.draw_flags(img, fi)
        return img


def to_pimage(P, img):
    im = Image.fromarray(img.astype(np.uint8), 'P')
    flat = []
    for c in P.cols:
        flat += list(c)
    im.putpalette(flat + [0] * (768 - len(flat)))
    return im


def check(P, im_app):
    a = np.asarray(im_app.convert('RGB')).astype(int)
    blocks = a.reshape(H, SCALE, W, SCALE, 3)
    nonuni = int((blocks != blocks[:, :1, :, :1, :]).any(axis=(1, 3, 4)).sum())
    pal = set(map(tuple, P.cols))
    cols = set(map(tuple, a.reshape(-1, 3).tolist()))
    return dict(colours=len(cols), off_palette=len(cols - pal), nonuniform_blocks=nonuni,
                palette_entries=len(P.cols), before_merge=P.raw_entries)


def main():
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'out'
    os.makedirs(out, exist_ok=True)
    stats = {}
    for tod, hour in (('day', '12.00'), ('night', '21.00')):
        sc = Scene(tod)
        f0 = sc.frame(0)
        assert f0.min() >= 0
        nat = to_pimage(sc.P, f0)
        nat.convert('RGB').save(os.path.join(out, f'{PEAK}-h{hour}-native.png'))
        app = nat.resize((W * SCALE, H * SCALE), Image.NEAREST).convert('RGB')
        app.save(os.path.join(out, f'{PEAK}-h{hour}-app.png'))
        stats[tod] = check(sc.P, app)
        if '--loop' in sys.argv:
            frames = [to_pimage(sc.P, sc.frame(fi)).resize((W * SCALE, H * SCALE), Image.NEAREST)
                      for fi in range(NF)]
            stats[tod]['loop_seam_pixels'] = int((sc.frame(NF) != f0).sum())
            stats[tod]['loop_frames'] = NF
            name = f'b-pixel-{PEAK}-loop.gif' if tod == 'day' else f'b-pixel-{PEAK}-night-loop.gif'
            frames[0].save(os.path.join(out, name), save_all=True, append_images=frames[1:],
                           duration=int(1000 / FPS), loop=0, optimize=False)
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
