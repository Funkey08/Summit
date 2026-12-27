"""Ama Dablam (6,812 m) from the Tengboche meadow (3,855 m), detailed pixel art, Track B set.

Late-October clear day (gold birches, tawny meadow) and a moonlit night.
Native canvas 320x205, one indexed palette per time of day (<= 48 entries), shown x4 = 1280x820.
Style base: the board Fuji (night/2026-12-26/b-dir-board); Palette merge and sky seams copied from it.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/ama-dablam.py --out <dir> [--loop]
"""
import json, math, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixlib                    # noqa: E402  (shared set library: palette, sky, stars, loop, checks)
import pixlib.palette            # noqa: E402

PEAK = 'ama-dablam'
W, H, SCALE = 320, 205, 4
FRAME_MS, NF = 90, 72            # 90 ms frames (11.1 fps), 72 frames = 6.48 s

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


def make_palette(tod):
    """pixlib Palette: merges near-duplicates of different ramps to <= 48 entries; accents protected."""
    return pixlib.Palette(make_spec(tod), protect=PROTECT | pixlib.palette.PROTECT,
                          keep_apart=[{'rock', 'forest'}, {'snow', 'far'}, {'spur', 'rock'}, {'spur', 'stone'},
                                      {'spur', 'spurfar'}, {'spur', 'yak'}])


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
# cycle 3: re-traced point by point from ref-1 (x = 208 + (px - 650) * 0.159): the summit is a short
# tilted top (201-211), the right ridge drops at ~2.2:1 to a shoulder (236, 67) and then runs gently behind
# the right spur; the left arm steps down summit block -> step (177-180, 51) -> col with two rock towers
# (163-172) -> the left shoulder peak (147-153, 50) -> the long arm to the left.
AD_PTS = [(80, 108), (95, 95), (105, 87), (115, 81), (124, 74), (132, 65), (138, 59), (142, 54),
          (145, 51.5), (148, 50), (152, 49.5), (155, 51), (158, 53), (160, 55), (162, 51), (163.5, 50.5),
          (165, 54), (168, 58.5), (170, 54), (171.5, 53), (173, 57), (175, 56),
          (177, 51.5), (180, 51), (182, 49.5), (185, 46.5), (188, 43), (191, 39.5), (195, 35),
          (198, 32), (201, 30), (205, 29.5), (209, 28.5), (211, 29), (213, 33), (215, 38),
          (217, 44), (219, 50), (222, 56), (226, 61), (230, 64), (236, 67), (246, 71), (260, 77),
          (275, 84), (290, 90)]
# Lhotse (az ~50 -> x ~27) and its wall to the left edge, Lhotse Shar to its right (ref-3, ref-2, ref-6).
LH_PTS = [(0, 63), (8, 60), (16, 56), (22, 52), (27, 49), (31, 51), (35, 55), (40, 56), (45, 54),
          (50, 58), (58, 64), (66, 70), (76, 78), (88, 86), (100, 94), (115, 102)]
# Near spurs across the Imja gorge (dark lower forest, brown-olive grass above): the right one hides the
# foot of the right ridge (ref-1); the left one rises to the left edge (ref-3).
SPUR_R = [(150, 135), (172, 126), (195, 115), (215, 104), (235, 93), (252, 82), (270, 76), (292, 72),
          (320, 68)]
SPUR_L = [(0, 104), (20, 108), (45, 115), (70, 122), (95, 129), (120, 135), (145, 140), (165, 146)]
SPUR_MID = [(40, 116), (70, 113), (100, 109), (125, 105), (145, 103), (165, 106), (190, 111),
            (215, 117)]                                                            # far spur in the gap
RIM = [(0, 170), (60, 168), (120, 167), (180, 167), (240, 168), (320, 166)]       # meadow edge


class Scene:
    def __init__(self, tod):
        self.tod = tod
        self.night = tod == 'night'
        self.P = make_palette(tod)
        self.base = np.zeros((H, W), dtype=np.int16)
        self.paint_sky()
        self.stars = pixlib.star_field(55, n=90, ymax=110) if self.night else []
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
        """pixlib sky: flat bands, no dither in the title rows (0-70), 4-row seams below; crisp moon."""
        P, img = self.P, self.base
        pixlib.paint_sky(P, img, 118, calm=70)
        if self.night:   # moon: a crisp crescent, upper right beside the spire, no halo
            pixlib.paint_orb(P, img, 284, 20, 4.6, crescent=True, colour='moon')

    # ------------------------------------------------ Lhotse-Nuptse wall (far, white, fluted)
    def paint_lhotse(self):
        P, img = self.P, self.base
        top = poly_ridge(LH_PTS, 1.6, 21, 0.5)
        far = P.ramp('far')
        fl = vnoise2(23)
        rk = noise2(24, 7, 9)           # buttresses run down the wall
        self.lh_top = top
        # broad facets: spur ridges fan down from the two tops (Lhotse 27,49 and Lhotse Shar 45,54); the
        # face left of each spur takes the light, the face right of it is in shade (sun from the south-east
        # in the photos lights the left-facing facets); a few fluted gullies run down the shaded facets
        jit = vnoise(25)
        # (top x, top y, spur angles in degrees from vertical, + = to the right)
        tops = ((27, 49, (-62, -34, -8, 14, 38)), (45, 54, (-6, 20, 44)))
        gullies = ((27, 49, -20), (27, 49, 3), (45, 54, 8), (45, 54, 31), (27, 49, -48))
        for x in range(0, 125):
            t = int(math.ceil(top[x]))
            for y in range(t, 112):
                d = y - t
                tx, ty, spurs = tops[0] if x < 37 + (y - 49) * 0.3 else tops[1]
                ang = math.degrees(math.atan2(x + 0.5 - tx, max(0.5, y + 0.5 - ty)))
                ang += (jit(y * 0.35 + x * 0.05) - 0.5) * 6      # ragged spur crests
                i = sum(1 for a in spurs if ang > a)
                k = 0 if i % 2 == 0 else 1
                if d > 26:
                    k += 1                                     # the lower wall one step darker
                for gx, gy, ga in gullies:                     # fluted gullies, 2 px wide
                    if (gx, gy) != (tx, ty) or y - gy < 6:
                        continue
                    gxx = gx + math.tan(math.radians(ga)) * (y - gy) + (jit(y * 0.2 + ga) - 0.5) * 3
                    if 0 <= x - gxx < 2 and y - gy < 44:
                        k = min(3, k + 1)
                if rk[y, x] > 0.82 and d > 14:                 # a few rock buttresses low on the wall
                    k = 2
                img[y, x] = far[min(3, k)]
        # value: the lower wall sinks into a pale haze band (valley air)
        self.base = despeckle(img, np.ones((H, W), bool), keep=())

    # ------------------------------------------------ Ama Dablam
    def paint_ama_dablam(self):
        P, img = self.P, self.base
        top = poly_ridge(AD_PTS, 0.8, 31, 0.6)
        top[201:212] = np.minimum(top[201:212], [30.2, 30, 29.8, 29.6, 29.5, 29.4, 29.2, 29, 28.6, 28.6, 29.2])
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
                if y < SY + 6:
                    k = shade                           # the flutes converge into 1-px lines at the top: plain cap
                # rock: ribs along the fall lines (noise stretched down-slope), more on the left arm and
                # low on the massif, the face under the summit mostly ice (ref-1)
                rr = 0.7 * rk2(ang * 16, y * 0.07) + 0.3 * rk2(ang * 40 + 50, y * 0.2)
                rock_thr = 0.58
                if x < 182:
                    rock_thr -= 0.08                    # the left arm is rockier
                if x > 221 and y > 52:
                    rock_thr -= 0.12                    # the lower right face is grey rock (ref-1)
                if 190 < x < 216 and y < 80:
                    rock_thr += 0.12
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
        # the Dablam (ref-1 zoom, cycle 4): a SMALL serac block about 12 px under the summit, a little left of
        # its fall line, about 6 px wide: lit lumpy top, a 2-row blue ice cliff with a ragged lower edge, a grey
        # rock step under its middle; a second, smaller block lower on the face (ref-1). No side ribs: the
        # cycle-3 18-px-wide block with a rib on each side read as a ring round the spire.
        lip = vnoise(36)
        for gx, gy, grx, gry in ((203, 42, 4.4, 1.6), (199, 53, 3.0, 1.0)):
            for x in range(gx - int(grx) - 1, gx + int(grx) + 2):
                nx = (x + 0.5 - gx) / grx
                if abs(nx) > 1:
                    continue
                yb = gy + 0.8 * (1 - nx * nx) ** 0.8 + (lip(x * 0.9) - 0.5) * 0.8 + 0.25 * (x - gx)
                yt = gy - gry * (1 - nx * nx) ** 0.5
                for y in range(int(yt), int(yb) + 1):
                    if y >= top[x] + 2:
                        img[y, x] = snow[0]
                ybi = int(yb)
                depth = (3 + int(lip(x * 1.7 + 3) * 1.99)) if abs(nx) < 0.75 else 2
                for dy in range(1, depth + 1):
                    c = snow[2] if dy == 1 else snow[3]
                    if ybi + dy >= top[x] + 2:
                        img[ybi + dy, x] = c
                if abs(nx) < 0.5 and grx > 3:
                    img[ybi + depth + 1, x] = rock[1]
        # snowy dark rock ribs down the right flank (the mother's right arm) & left arm towers
        for (x0, y0, ln, sl) in ((224, 60, 22, 0.35), (233, 70, 16, 0.5), (170, 64, 20, -0.15),
                                 (157, 58, 18, -0.25), (143, 60, 22, -0.4)):
            for i in range(ln):
                yy = y0 + i
                xx = int(round(x0 + i * sl))
                for w in (0, 1):
                    if 0 <= xx + w < W and mask[yy, xx + w]:
                        img[yy, xx + w] = rock[2]
        self.base = despeckle(despeckle(img, mask), mask)
        self.ad_mask = mask

    # ------------------------------------------------ clouds (in the gorge, at 4,500-5,500 m)
    def make_clouds(self):
        r = rng(77)
        out = []
        specs = [(40, 9, 70, 104), (30, 7, 132, 108), (22, 6, 236, 84), (46, 10, 300, 112)]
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
    def crowns(self, x, seed, hgt):
        """Height of a row of rounded crowns (widths 4-7 px, set by seed) at column x: a scalloped edge."""
        if not hasattr(self, '_crowns'):
            self._crowns = {}
        if seed not in self._crowns:
            r = rng(900 + seed)
            edges, p = [], -int(r.random() * 6)
            while p < W + 8:
                w = 4 + int(r.random() * 4)
                edges.append((p, w, 0.6 + 0.4 * r.random()))
                p += w
            self._crowns[seed] = edges
        for p, w, a in self._crowns[seed]:
            if p <= x < p + w:
                u = (x + 0.5 - p) / w * 2 - 1
                return hgt * a * math.sqrt(max(0.0, 1 - u * u))
        return 0.0

    def spires(self, x, seed, hgt):
        """Forest edge as grouped fir spires (cycle 4): groups of 2-6 trees spaced 3-5 px with their own heights,
        gaps of 6-18 px with only low ragged canopy between, so the edge is not a regular zigzag."""
        if not hasattr(self, '_spires'):
            self._spires = {}
        if seed not in self._spires:
            r = rng(700 + seed)
            sp, p = [], -int(r.random() * 10)
            while p < W + 8:
                for _ in range(2 + int(r.random() * 5)):
                    sp.append((p, 1.6 + r.random() * 1.2, 0.35 + 0.65 * r.random()))
                    p += 3 + int(r.random() * 3)
                p += 6 + int(r.random() * 13)
            self._spires[seed] = sp
        best = 0.0
        for c, hw, a in self._spires[seed]:
            if abs(x + 0.5 - c) < hw + 0.5:
                best = max(best, hgt * a * (1 - abs(x + 0.5 - c) / (hw + 0.5)))
        return best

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
                    f[y, x] = forest[1] if y < fyy + 4 + spr2(x * 0.5 + 9) * 3 else forest[2]   # far: lighter than near
                else:
                    f[y, x] = sfar[0] if y - t0 < 2 else sfar[1]
        for pts, seed, lit in ((SPUR_L, 44, 1), (SPUR_R, 45, 0)):
            t = poly_ridge(pts, 2.2, seed, 0.3)
            x0, x1 = int(pts[0][0]), int(pts[-1][0])
            for x in range(max(0, x0), min(W, x1)):
                tt = int(math.ceil(t[x]))
                # forest line: about 18 px below the crest, ragged with fir spires
                fy = tt + 26 + fl(x * 0.25 + seed) * 10 - self.spires(x, seed + 9, 6.0)
                # value bands, not mottle: a lit crest band, the grass slope, and a juniper-scrub band
                # above the forest whose top edge is a row of rounded crowns (2-3 px bumps)
                crest_b = tt + 3 + fl(x * 0.15 + 3) * 3
                bump = self.crowns(x, seed, 2.5)
                scrub_b = fy + self.spires(x, seed + 9, 6.0) * 0.7 - 7 - fl(x * 0.08 + 21) * 5 - bump
                for y in range(tt, H):
                    if y >= fy:
                        cb = fy + 9 + fl(x * 0.2 + 31) * 4 - self.crowns(x, seed + 5, 2.0)
                        k = 1 if y < cb else 2
                        if y > fy + 20 + fl(x * 0.1 + 41) * 6:
                            k = 3
                        f[y, x] = forest[k]
                    else:
                        k = (0 if lit else 1) if y < crest_b else (1 if lit else 2)
                        if y >= scrub_b:
                            k = 3                     # juniper / rhododendron scrub band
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
        b1 = vnoise(53)
        for x in range(W):
            # two calm bands of grass (sunlit far meadow, darker near grass) with a wavy boundary
            nb = 16 + b1(x * 0.06) * 8
            for y in range(int(math.ceil(rim[x])), H):
                d = y - rim[x]
                k = 1 if d < nb else 2
                if d > 30 + b1(x * 0.05 + 70) * 4:
                    k = 3                           # the near grass darker (value: near dark)
                if d < 1.5:
                    k = 2
                f[y, x] = md[k]
        # the worn trail: from the bottom left up to the gate, a curving dirt band (ref-5), at least 2 px
        # tall everywhere (no hairline), the lower edge a darker rut
        band, rut = set(), set()
        for i in range(1200):
            u = i / 1199
            y = 186 + (H - 186) * u
            cx = 222 - 150 * u ** 1.4 + 10 * math.sin(u * 4)
            th = 2 + int(2 * u)
            hw = 0.8 + 2.5 * u
            for x in range(int(round(cx - hw)), int(round(cx + hw)) + 1):
                for dy in range(th + 1):
                    yy = int(y) + dy
                    if 0 <= x < W and yy < H:
                        (band if dy < th else rut).add((yy, x))
        for (yy, x) in rut - band:
            f[yy, x] = tr[1]
        for (yy, x) in band:
            f[yy, x] = tr[0]
        self.front = despeckle(f, np.ones((H, W), bool))

    # ------------------------------------------------ buildings (one scale: ~1.4 px per metre)
    def rect(self, x0, y0, x1, y1, c):
        self.front[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] = c

    def lodge(self, x, base, w, roof, storeys=2, lit=(), stone_base=False, annex=0, style='low', sunroom=False):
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
        rp = P.ramp(roof)
        if style == 'tall':
            # steeper tin roof seen from the long side: eave, two lit courses stepping in, a dark ridge cap
            self.rect(x - 1, base - h - 1, x + w + 1, base - h, rp[1])
            self.rect(x, base - h - 3, x + w, base - h - 1, rp[0])
            self.rect(x + 2, base - h - 5, x + w - 2, base - h - 3, rp[0])
            self.rect(x + w - 4, base - h - 5, x + w - 2, base - h - 1, rp[1])
            self.rect(x + 4, base - h - 6, x + w - 4, base - h - 5, rp[1])
        elif style == 'hip':
            # hipped roof: the slope steps in at both ends, shaded right hip
            self.rect(x - 1, base - h - 1, x + w + 1, base - h, rp[1])
            self.rect(x + 1, base - h - 3, x + w - 1, base - h - 1, rp[0])
            self.rect(x + w - 4, base - h - 3, x + w - 1, base - h - 1, rp[1])
            self.rect(x + 4, base - h - 4, x + w - 4, base - h - 3, rp[0])
        else:
            # tin roof: low pitch, overhanging eaves
            self.rect(x - 1, base - h - 1, x + w + 1, base - h, rp[1])
            self.rect(x, base - h - 3, x + w, base - h - 1, rp[0])
            self.rect(x + 2, base - h - 4, x + w - 2, base - h - 3, rp[0])
        # windows: dark frames by day, a few lit at night (people live here)
        n = 0
        for s in range(storeys):
            wy = base - 3 - 4 * s
            for wx in range(x + 2, x + w - 3, 4):
                c = P('win')
                if self.night and (n in lit or (x * 7 + n * 13) % 10 < 6):   # ~65 % lit (STYLE 10)
                    c = P('lamp') if n % 2 else P('win')
                elif self.night:
                    c = wall[1]
                self.rect(wx, wy - 1, wx + 2, wy + 1, c)
                n += 1
        self.rect(x + w // 2 - 1, base - 3, x + w // 2 + 1, base, P('maroon', 1))   # door

    def paint_buildings(self):
        P = self.P
        st = P.ramp('stone')
        r0 = rng(62)
        # lodges grown into the slope in three tiers (ref-3, ref-5): each stands on its own dry-stone terrace,
        # back tiers higher up the meadow, firs, birches and scrub in the gaps; drawn back to front
        # cycle 3: lanes and fields first (ref-4, ref-5): a stony lane climbs from the trail between the
        # tiers, small walled potato fields sit beside it; lodges stand in clusters of two or three on their
        # own terraces at different depths, roofs vary (low tin, tall tin, hipped), firs/birches in the gaps
        tr = P.ramp('trail')
        for i in range(400):
            u = i / 399
            lx = 150 - 140 * u
            ly = 196 - 18 * u + 3 * math.sin(u * 7.0)
            hw = 1.5 - 0.6 * u
            for xx in range(int(round(lx - hw)), int(round(lx + hw)) + 1):
                if 0 <= xx < W:
                    self.rect(xx, int(ly), xx + 1, int(ly) + 2, tr[0])
                    self.rect(xx, int(ly) + 2, xx + 1, int(ly) + 3, tr[1])
        md = P.ramp('meadow')
        for fx0, fy0, fx1, fy1 in ((104, 183, 126, 188), (0, 195, 20, 200)):
            self.rect(fx0, fy0, fx1, fy1, tr[1])                             # turned soil, flat
            self.rect(fx0, fy0, fx1, fy0 + 1, md[3])                         # grass lip at the top
            self.rect(fx0, fy1, fx1, fy1 + 1, st[1])                         # low dry-stone wall
            self.rect(fx0, fy1 + 1, fx1, fy1 + 2, st[2])
        items = [
            (173, 'lodge', (24, 173, 16, 'roofb'), dict(storeys=1, lit=(0,), style='hip')),
            (174, 'lodge', (66, 174, 18, 'roofr'), dict(lit=(1, 3), stone_base=True, style='tall')),
            (175, 'fir', (46, 177, 22)),
            (176, 'birch', (88, 177, 12)),
            (179, 'lodge', (95, 179, 15, 'roofb'), dict(storeys=1, lit=(1,))),
            (181, 'lodge', (44, 183, 16, 'roofr'), dict(lit=(0,), stone_base=True)),
            (181.5, 'lodge', (4, 182, 20, 'roofg'), dict(lit=(1, 4), annex=1, style='hip')),
            (182, 'shrub', (66, 184, 5, 3)),
            (183, 'shrub', (90, 186, 4, 3)),
            (184, 'fir', (72, 188, 18)),
            (189, 'lodge', (26, 191, 18, 'roofr'), dict(lit=(2,), annex=-1, style='tall')),
            (190, 'birch', (52, 193, 12)),
            (191, 'fir', (2, 194, 26)),
        ]
        items.sort(key=lambda it: it[0])
        for it in items:
            kind, args = it[1], it[2]
            if kind == 'lodge':
                x, base, w = args[0], args[1], args[2]
                kw = it[3]
                ax0 = x - 9 if kw.get('annex', 0) < 0 else x - 2
                ax1 = x + w + 9 if kw.get('annex', 0) > 0 else x + w + 2
                self.rect(ax0, base, ax1, base + 2, st[1])                  # terrace wall
                self.rect(ax0, base + 1, ax1, base + 2, st[2])
                self.lodge(*args, **kw)
            elif kind == 'fir':
                self.fir(*args)
            elif kind == 'birch':
                self.birch(*args, r0)
            else:
                self.shrub(*args)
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
        # Tengboche gompa as in ref-4: on a dry-stone terrace with central steps, a wide whitewashed
        # three-storey hall with rows of maroon windows, a central porch, a maroon frieze and a wide dark
        # flat-hipped roof with upturned corners; above it a smaller white second hall with a golden frieze and
        # its own dark roof; on top a small maroon lantern with a golden roof and the gilded gyaltsen finial;
        # a lower whitewashed wing on the right.  ~25 m wide -> 34 px
        gx0, gx1, gb = 240, 274, 184
        wh, mr, gd = P.ramp('white'), P.ramp('maroon'), P.ramp('gold')
        cx = (gx0 + gx1) // 2
        lit = {(0, 0), (0, 4), (1, 1), (1, 3), (2, 0), (2, 2), (2, 4)}           # monks' rooms, ~half
        # right wing (behind the terrace line, lower)
        self.rect(gx1, gb - 12, gx1 + 9, gb - 3, wh[0])
        self.rect(gx1 + 7, gb - 12, gx1 + 9, gb - 3, wh[1])
        self.rect(gx1, gb - 13, gx1 + 10, gb - 12, st[2])
        for i, wx in enumerate((gx1 + 2, gx1 + 5)):
            for wy in (gb - 10, gb - 6):
                c = mr[0] if not self.night else (P('lamp') if (i + wy) % 2 else mr[1])
                self.rect(wx, wy, wx + 2, wy + 2, c)
        # main hall
        self.rect(gx0, gb - 17, gx1, gb - 3, wh[0])
        self.rect(gx1 - 3, gb - 17, gx1, gb - 3, wh[1])                          # shaded east end
        for s, wy in enumerate((gb - 7, gb - 11, gb - 15)):
            for i, wx in enumerate(range(gx0 + 2, gx1 - 3, 6)):
                if s == 0 and i == 2:
                    continue                                                    # porch below
                if self.night:
                    self.rect(wx, wy, wx + 3, wy + 2, P('lamp') if (s, i) in lit else mr[1])
                else:
                    self.rect(wx, wy, wx + 3, wy + 2, mr[1])
                    self.rect(wx + 1, wy + 1, wx + 2, wy + 2, mr[0])
        self.rect(cx - 3, gb - 8, cx + 4, gb - 7, gd[1])                         # porch lintel
        self.rect(cx - 3, gb - 7, cx + 4, gb - 3, mr[1])                         # porch / doorway
        self.rect(cx - 1, gb - 6, cx + 2, gb - 3, P('lamp') if self.night else mr[0])
        self.rect(gx0, gb - 19, gx1, gb - 17, mr[1])                             # maroon frieze
        self.rect(gx0 - 3, gb - 20, gx1 + 3, gb - 19, st[2])                     # wide dark eaves
        self.rect(gx0 - 3, gb - 21, gx0 - 2, gb - 20, st[2])                     # upturned corners
        self.rect(gx1 + 2, gb - 21, gx1 + 3, gb - 20, st[2])
        self.rect(gx0 - 1, gb - 21, gx1 + 1, gb - 20, st[1])                     # roof slope
        # second hall
        hx0, hx1 = gx0 + 7, gx1 - 7
        self.rect(hx0, gb - 26, hx1, gb - 21, wh[0])
        self.rect(hx1 - 2, gb - 26, hx1, gb - 21, wh[1])
        for wx in range(hx0 + 2, hx1 - 2, 4):
            self.rect(wx, gb - 24, wx + 2, gb - 22, P('lamp') if self.night and wx % 8 < 4 else mr[1])
        self.rect(hx0, gb - 27, hx1, gb - 26, gd[1])                             # golden frieze
        self.rect(hx0 - 2, gb - 28, hx1 + 2, gb - 27, st[2])                     # its dark roof
        self.rect(hx0 - 2, gb - 29, hx0 - 1, gb - 28, st[2])
        self.rect(hx1 + 1, gb - 29, hx1 + 2, gb - 28, st[2])
        self.rect(hx0, gb - 29, hx1, gb - 28, st[1])
        # lantern with a golden roof and the gyaltsen finial
        self.rect(cx - 3, gb - 32, cx + 4, gb - 29, mr[1])
        self.rect(cx - 1, gb - 31, cx + 2, gb - 30, gd[1])
        self.rect(cx - 4, gb - 33, cx + 5, gb - 32, gd[1])
        self.rect(cx - 2, gb - 34, cx + 3, gb - 33, gd[0])
        self.rect(cx - 1, gb - 36, cx + 2, gb - 34, gd[0])                       # gyaltsen bulb
        self.rect(cx, gb - 38, cx + 1, gb - 36, gd[1])
        self.gompa_eave = (hx0 - 2, gb - 29)                                     # a flag string's tie
        # dry-stone terrace with central steps
        self.rect(gx0 - 3, gb - 3, gx1 + 10, gb, st[1])
        self.rect(gx0 - 3, gb - 3, gx1 + 10, gb - 2, st[0])
        self.rect(gx1 + 6, gb - 2, gx1 + 10, gb, st[2])
        for yy in range(gb - 3, gb):
            self.rect(cx - 2, yy, cx + 3, yy + 1, st[0] if (yy - gb) % 2 else st[2])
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
        self.lodge(287, 177, 14, 'roofb', storeys=1, lit=(0,))

    # ------------------------------------------------ trees and shrubs at the meadow edges
    def fir(self, x, base, h):
        """Himalayan fir: narrow dark spire with horizontal tiers (ref-4: tall, bare lower trunk)."""
        fr, tk = self.P.ramp('forest'), self.P.ramp('trunk')
        bare = h // 4
        self.rect(x, base - bare, x + 2, base, tk[2])
        for i in range(h - bare):
            y = base - bare - i
            tier = (i % 4)
            half = max(0, int((h - bare - i) * 0.26) - (1 if tier == 3 else 0))
            for dx in range(-half, half + 1):
                if 0 <= x + dx < W and 0 <= y < H:
                    self.front[y, x + dx] = (fr[0] if (half >= 2 and dx <= -half + 1 and tier < 3) else
                                             fr[1] if dx <= 0 else fr[3])
        self.front[base - h, x] = fr[2]

    def birch(self, x, base, h, r):
        """Himalayan birch: a rounded gold October crown (pixlib broadleaf) on a white papery stem."""
        tk, bc = self.P.ramp('trunk'), self.P.ramp('birch')
        pixlib.tree(self.front, x, base, h, 'broadleaf', bc, [tk[0], tk[0]], r)
        for i in range(max(2, h // 3)):                                        # white stem, dark bark marks
            self.front[base - 1 - i, x] = tk[0] if i % 4 != 2 else tk[1]

    def _old_birch(self, x, base, h, r):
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
        for x, b, h in ((290, 182, 30), (300, 184, 36)):
            self.fir(x, b, h)
        self.birch(282, 184, 18, r)
        self.birch(116, 186, 16, r)
        for x, b, w, h in ((134, 172, 5, 3), (176, 171, 4, 3), (196, 171, 5, 3), (230, 174, 6, 3),
                           (110, 186, 5, 3), (24, 190, 4, 2), (286, 190, 6, 3), (316, 204, 10, 8),
                           (304, 205, 7, 5)):
            self.shrub(x, b, w, h)
        # a mani wall beside the trail lower left (carved stones on a low dry-stone wall, ~1 m high) with
        # a small whitewashed chorten at its end: fills the lower-left third with real Khumbu detail
        r2 = rng(83)
        st = self.P.ramp('stone')
        wh, gd = self.P.ramp('white'), self.P.ramp('gold')
        x = 58
        while x < 92:
            w = 2 + int(r2.random() * 3)
            self.rect(x, 191, min(92, x + w), 193, st[0] if r2.random() < 0.5 else st[1])
            if r2.random() < 0.35:
                self.rect(x, 190, x + 2, 191, st[0])                   # an upright carved slab
            x += w
        self.rect(58, 193, 92, 194, st[2])
        self.rect(92, 189, 97, 194, wh[0])                             # small chorten
        self.rect(95, 189, 97, 194, wh[1])
        self.rect(93, 187, 96, 189, wh[0])
        self.rect(94, 184, 95, 187, gd[1])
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
        ge = self.gompa_eave
        strings = [(232, 170, ge[0], ge[1], 4.0),  # pole top -> the gompa's upper-roof corner
                   (232, 171, 205, 175, 3.0),      # pole -> chorten spire
                   (150, 179, 110, 173, 4.0),      # pole top -> the tier-2 lodge's roof eave corner
                   (150, 180, 184, 166, 3.0)]      # pole -> the rim fir's bare trunk
        return strings

    def draw_flags(self, img, fi):
        fc = self.P.ramp('flag')
        cord = self.P('trunk', 1)
        for si, (x0, y0, x1, y1, sag) in enumerate(self.flag_strings):
            n = int(abs(x1 - x0))
            # the cord itself, end to end, so both ties show
            for i in range(n + 1):
                u = i / n
                x = int(round(x0 + (x1 - x0) * u))
                y = int(round(y0 + (y1 - y0) * u + sag * 4 * u * (1 - u)))
                img[y, x] = cord
            for i in range(2, n - 1, 2):
                u = i / n
                x = int(round(x0 + (x1 - x0) * u))
                y = int(round(y0 + (y1 - y0) * u + sag * 4 * u * (1 - u)))
                c = fc[(i // 2 + si) % 5]
                # flutter: each flag lifts one pixel on its own phase (period divides the loop)
                ph = (fi // 6 + i + si) % 4                     # 24-frame period divides NF = 72
                dy = 1 if ph == 0 else 0
                img[y + 1 - dy, x] = c
                if dy == 0:
                    img[y + 2, x] = c

    # ------------------------------------------------ frame
    def frame(self, fi):
        img = self.base.copy()
        P = self.P
        if self.night:
            # pixlib twinkle on whole-loop harmonics; only over sky, never in the moon's disc
            moon = P('moon')
            pixlib.draw_stars(P, img, [s for s in self.stars if not (abs(s[0] - 284) < 8 and abs(s[1] - 20) < 8)],
                              fi, NF, sky=set(P.ramp('sky')) - {moon})
        # valley clouds sit still in the gorge (a slow drift cannot wrap seamlessly in a 6 s loop, and an
        # out-and-back drift would sway); they hide behind the spire, in front of the far wall
        for ci, (spr, x, y) in enumerate(self.clouds):
            h, w = spr.shape
            for yy in range(h):
                for xc in range(w):
                    X = x - 30 + xc
                    if 0 <= X < W and spr[yy, xc] >= 0 and not self.ad_mask[y + yy, X]:
                        img[y + yy, X] = spr[yy, xc]
        fm = self.front >= 0
        img[fm] = self.front[fm]
        # a lammergeier circling over the Imja gorge (day), seen against the far slopes: one lap per
        # loop, whole pixels, wing beats on a 12-frame cycle (divides NF)
        if not self.night:
            a = 2 * math.pi * fi / NF
            bx = int(round(162 + 22 * math.cos(a)))
            by = int(round(136 + 5 * math.sin(a)))
            up = (fi // 4) % 3 == 0                  # slow wing beats; mostly gliding
            pts = [(-2, -1), (-1, 0), (0, 0), (1, 0), (2, -1)] if up else \
                  [(-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (0, 1)]
            for dx, dy in pts:
                img[by + dy, bx + dx] = P('yak', 1)
        self.draw_flags(img, fi)
        return img


def main():
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'out'
    os.makedirs(out, exist_ok=True)
    stats = {}
    for tod, hour in (('day', '12.00'), ('night', '21.00')):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = pixlib.save_still(sc.P, f0, out, PEAK, hour)
        stats[tod] = pixlib.check_png(app, sc.P)
        stats[tod].update(palette_entries=len(sc.P.cols), before_merge=sc.P.raw_entries)
        if '--loop' in sys.argv:
            frames, seam = pixlib.render_loop(sc.frame, NF)
            stats[tod]['loop_seam_pixels'] = pixlib.seam_diff(frames, seam)
            stats[tod]['seam_step'] = pixlib.seam_step(frames)
            stats[tod]['loop_frames'] = NF
            name = f'b-pixel-{PEAK}-loop.gif' if tod == 'day' else f'b-pixel-{PEAK}-night-loop.gif'
            pixlib.save_gif(sc.P, frames, os.path.join(out, name), frame_ms=FRAME_MS)
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
