"""Matterhorn from the NE shore of the Riffelsee (2,758 m), looking west, in the board pixel style.

Native canvas 320x205; every pixel is an index into one named palette whose colours are
keyframed per time of day (noon = a clear August day, the climb's season; night = the
moonlit night of the climb, headlamps leaving the Hornli hut, the real start is 02:45).
Scaled x4 nearest-neighbour to the 1280x820 app crop.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/matterhorn.py --out <dir> [--no-loop]
"""
import argparse, math, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib.sky import paint_sky, cloud_sprite, blit          # noqa: E402  (shared set library)
from pixlib.water import waterline              # noqa: E402
from pixlib.canvas import despeckle             # noqa: E402
from pixlib.life import draw_birds, headlamp                            # noqa: E402
from pixlib.export import mark, export_scene                            # noqa: E402  (app export, cycle 5)

W, H, SCALE = 320, 205, 4
FPS, NF = 10, 60                       # 6 s loop at 10 fps
LIP = 128                              # far lake lip (the water starts below it)
NEAR = 166                             # mean top of the near shore

# ------------------------------------------------------------------ palette (48 names)
NAMES = ('sky0 sky1 sky2 sky3 sky4 cl0 cl1 cl2 cl3 far0 far1 far2 mr0 mr1 mr2 mr3 mrN0 mrN1 '
         'snL0 snL1 snN0 snN1 rh0 rh1 rh2 rh3 rh4 sc0 sc1 tf0 tf1 tf2 tf3 sl0 sl1 sl2 '
         'wa0 wa1 wa2 wa3 cg0 cg1 stem hut lamp star moon jacket rhW0 rhW1').split()
I = {n: i for i, n in enumerate(NAMES)}


class _PA:
    """Adapter so pixlib functions can draw into this scene's named-index palette."""
    RAMPS = {'sky': ['sky0', 'sky1', 'sky2', 'sky3', 'sky4'], 'cloud': ['cl0', 'cl1', 'cl2', 'cl3'], 'water': ['wa0', 'wa1', 'wa2', 'wa3']}

    def __call__(self, name, k=0):
        return I[self.RAMPS[name][k]] if name in self.RAMPS else I[name]

    def ramp(self, name):
        return [I[n] for n in self.RAMPS[name]]

    def has(self, name):
        return name in I or name in self.RAMPS


PA = _PA()
DAY = dict(
    sky0='#2a5fae', sky1='#3570bd', sky2='#4383cb', sky3='#5b98d6', sky4='#82b2de',
    cl0='#ffffff', cl1='#e4ecf5', cl2='#c0cee1', cl3='#9aaecb',
    far0='#e2e9f2', far1='#98a6c1', far2='#7887a6',
    mr0='#b9ab9c', mr1='#8c8079', mr2='#69605d', mr3='#4a4447',     # cycle 5: less warm (ref-2/ref-5 grey gneiss)
    mrN0='#6b7491', mrN1='#4d5571',
    snL0='#fbfaf5', snL1='#dce1ea', snN0='#c2d0e6', snN1='#9db0d1',
    rh0='#a39f90', rh1='#817d6f', rh2='#69665c', rh3='#53514b', rh4='#6f4b33',   # c6: lighter (Matterhorn leads)
    sc0='#9d9a8a', sc1='#706e61',
    tf0='#aaa65a', tf1='#808341', tf2='#5b6331', tf3='#3a4123',
    sl0='#bcc0b1', sl1='#8f9586', sl2='#5f675d',
    wa0='#6f9db1', wa1='#3e7186', wa2='#2a5466', wa3='#1b3a48',
    cg0='#fbfaf2', cg1='#cdcfc2', stem='#8a7b49',
    hut='#ebe6da', lamp='#ffd27a', star='#f4f0dc', moon='#f3eed2', jacket='#d8402c',
    rhW0='#4b524c', rhW1='#363e3b')       # c6: the crag in the water, dark green-grey (ref-4: left water dark)
NIGHT = dict(
    sky0='#050913', sky1='#0a1124', sky2='#0f1a34', sky3='#162545', sky4='#1f3156',
    cl0='#5d6b92', cl1='#48557c', cl2='#363f63', cl3='#272f4c',
    far0='#8693ba', far1='#3e496d', far2='#2e3757',
    mr0='#666e94', mr1='#4b5277', mr2='#393f60', mr3='#292d47',
    mrN0='#2d3351', mrN1='#21263f',
    snL0='#b9c4e6', snL1='#8e9ac4', snN0='#6f7ba8', snN1='#535e88',
    rh0='#4a536a', rh1='#363d4f', rh2='#282e3c', rh3='#1c202b', rh4='#2d2731',
    sc0='#4a4e60', sc1='#33374a',
    tf0='#3a4034', tf1='#2a3027', tf2='#1e231d', tf3='#131712',
    sl0='#525a6b', sl1='#434a59', sl2='#2e3440',
    wa0='#2f4066', wa1='#1d2a48', wa2='#141f38', wa3='#0c1428',
    cg0='#b9c0d6', cg1='#8890a8', stem='#2e3126',
    hut='#3a3f52', lamp='#ffd27a', star='#f4f0dc', moon='#f3eed2', jacket='#5a2a30',
    rhW0='#1e2433', rhW1='#161b27')

# reflection: each colour mirrors one step darker / bluer (no new colours)
REFL = dict(sky0='wa2', sky1='wa1', sky2='wa1', sky3='wa0', sky4='wa0',
            cl0='cl1', cl1='cl2', cl2='cl3', cl3='wa0', far0='far1', far1='far2', far2='wa1',
            mr0='mr1', mr1='far2', mr2='mrN0', mr3='mrN1', mrN0='mrN1', mrN1='rhW1',   # c6: (mrN1 -> rh3 mirrored the cool foot as brown streaks)
            snL0='snL1', snL1='snN0', snN0='snN1', snN1='far2',
            rh0='rh2', rh1='rhW0', rh2='rhW0', rh3='rhW1', rh4='rhW0', rhW0='rhW1', rhW1='rhW1', sc0='sc1', sc1='rh2',
            tf0='tf1', tf1='tf2', tf2='tf3', tf3='tf3', sl0='sl1', sl1='sl2', sl2='rh3',
            wa0='wa1', wa1='wa2', wa2='wa3', wa3='wa3', cg0='cg1', cg1='sl1', stem='tf2',
            hut='snL1', lamp='lamp', star='sl2', moon='moon', jacket='rh4')
NIGHT_REFL = dict(REFL, star='cg1', sky3='wa1', sky4='wa1')


def hexrgb(h):
    n = int(h[1:], 16)
    return (n >> 16 & 255, n >> 8 & 255, n & 255)


def lut(pal):
    return np.array([hexrgb(pal[n]) for n in NAMES], dtype=np.uint8)


def vnoise(n, step, seed, amp):
    """1-D value noise, whole pixels."""
    r = np.random.default_rng(seed)
    k = r.uniform(-1, 1, n // step + 3)
    xs = np.arange(n) / step
    i = xs.astype(int)
    t = xs - i
    t = t * t * (3 - 2 * t)
    return np.round((k[i] * (1 - t) + k[i + 1] * t) * amp).astype(int)


def vnoise2(w, h, sx, sy, seed):
    """2-D value noise in 0..1 (bilinear, smoothstep)."""
    r = np.random.default_rng(seed)
    g = r.uniform(0, 1, (h // sy + 3, w // sx + 3))
    ys, xs = np.arange(h) / sy, np.arange(w) / sx
    iy, ix = ys.astype(int), xs.astype(int)
    ty, tx = ys - iy, xs - ix
    ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
    a = g[iy][:, ix] * (1 - tx) + g[iy][:, ix + 1] * tx
    b = g[iy + 1][:, ix] * (1 - tx) + g[iy + 1][:, ix + 1] * tx
    return a * (1 - ty[:, None]) + b * ty[:, None]


BAY = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
XS = np.arange(W)

# ------------------------------------------------------------------ silhouettes
# Matterhorn skyline (summit block hooked: the top leans left, a small step on its right shoulder;
# Furggen ridge on the left, the long Hornli/north-face edge falling right) -- from ref-1, ref-2, ref-4.
M_PTS = [(118, 118), (130, 110), (142, 103), (152, 97), (161, 91), (168, 85), (174, 79), (179, 72),
         (183, 64), (187, 56), (189, 50), (191, 45), (192, 41), (193, 38), (195, 36), (197, 36),
         (199, 37), (200, 40), (200, 43), (202, 45), (204, 47), (206, 51), (209, 56), (212, 61), (217, 68), (223, 75),
         (230, 82), (238, 88), (247, 94), (257, 100), (269, 105), (284, 109), (300, 113), (320, 117)]
mx, my = zip(*M_PTS)
M_TOP = np.interp(XS, mx, my)
M_TOP = np.where(XS < 118, 999, M_TOP)
jit = vnoise(W, 3, 11, 1.2)
M_TOP = np.where((XS > 208) | (XS < 186), M_TOP + jit, M_TOP).round().astype(int)


def hornli_x(y):           # the Hornli ridge: the edge between the lit east face and the shaded north face
    return int(round(np.interp(y, [40, 55, 70, 85, 100, 118, 134], [198, 203, 209, 217, 227, 239, 253])))  # c5: no vertical foot


HUT = (226, 99)            # Hornli hut + Belvedere at the ridge foot (notes: x 875/1600, y 517/900)


def components(m):
    """4-connected components of a bool mask: list of (ys, xs) index arrays (small canvas, plain BFS)."""
    seen = np.zeros_like(m)
    out = []
    hh, ww = m.shape
    for y0, x0 in zip(*np.nonzero(m)):
        if seen[y0, x0]:
            continue
        st, ys, xs = [(y0, x0)], [], []
        seen[y0, x0] = True
        while st:
            y, x = st.pop()
            ys.append(y); xs.append(x)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < hh and 0 <= xx < ww and m[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    st.append((yy, xx))
        out.append((np.array(ys), np.array(xs)))
    return out


def east_snow(east):
    """East-face snow as a few big connected fields and three long ledge bands (no dash lattice)."""
    yy, xx = np.mgrid[0:H, 0:W]
    depth = np.clip((yy - 47) / 69.0, 0, 1)
    # coarse noise stretched along the face's gentle dip to the right: broad fields, not specks
    a = vnoise2(W, H + 40, 18, 7, 201)
    b = vnoise2(W, H + 40, 40, 14, 202)
    sk = np.clip(yy - (xx - 190) // 10 + 20, 0, H + 39)
    v = 0.55 * a[sk, xx] + 0.45 * b[sk, xx]
    snow = east & (yy >= 56) & (v > 0.73 - 0.16 * depth)
    # three long ledge bands crossing the face (ref-1: the snow ledges that cross the east face), 2-3 rows,
    # ragged ends, dipping right
    for (x0, x1, y0, th) in ((168, 200, 66, 2), (150, 214, 84, 2), (158, 206, 99, 2)):
        e0 = vnoise(W, 5, x0, 1.0)
        for x in range(x0, x1):
            yb = y0 + (x - x0) // 9 + e0[x]
            t = th + (1 if (x - x0) % 17 < 6 else 0)
            for k in range(t):
                if 0 <= yb + k < H:
                    snow[yb + k, x] |= east[yb + k, x]
    # snow couloirs from the Hornli ridge down-left across the face (fall line), joining the bands, so the
    # snow reads as one connected pattern rather than stacked stripes (ref-1, ref-2)
    for (ys, ln, wd) in ((72, 26, 4), (88, 18, 3)):
        for i in range(ln):
            y = ys + i
            xc = hornli_x(y) - 3 - int(i * 0.8)
            for k in range(wd + (1 if i % 7 < 3 else 0)):
                if 0 <= y < H and east[y, xc - k]:
                    snow[y, xc - k] = True
    # clean: no 1-row snow (every snow pixel has snow above or below), no small islands, no small holes
    for _ in range(2):
        up = np.zeros_like(snow); up[1:] = snow[:-1]
        dn = np.zeros_like(snow); dn[:-1] = snow[1:]
        snow &= (up | dn)
    for ys, xs in components(snow):
        if len(ys) < 30:
            snow[ys, xs] = False
    for ys, xs in components(east & ~snow):
        if len(ys) < 14:
            snow[ys, xs] = True
    return snow

def east_face(c, east):
    """Cycle 4 (lead/style review c3: the four horizontal snow bands read as zebra stripes). The east face
    is grey-brown rock in ribs that fan down from the summit, each rib lit on its sun (left) flank and
    shaded on its right; snow lies in the couloirs between the ribs (tapering up, broken by rock steps),
    pools into small fields where couloirs meet the foot, and a few short ledges tilt with the strata
    (ref-1, ref-2, ref-4: no level snow line, no full-width bands)."""
    q = np.random.default_rng(404)
    fn = vnoise2(W, H, 7, 5, 405)                            # rib-edge wobble
    gap = vnoise2(W, H, 6, 5, 406)                           # rock steps that break the couloirs
    # couloirs as fan positions u (0 = Furggen edge, 1 = Hornli edge) with their start row and width
    COUL = [(0.20, 76, 112, 2.0), (0.37, 60, 94, 2.5), (0.55, 55, 80, 2.0), (0.70, 68, 118, 3.0), (0.86, 84, 104, 2.0)]
    wob = [vnoise(H, 6 + 2 * i, 410 + i, 1.4) for i in range(len(COUL))]
    snow = np.zeros((H, W), bool)
    for y in range(44, LIP + 2):
        xs = np.nonzero(east[y])[0]
        if len(xs) < 4:
            continue
        x0, x1 = int(xs[0]), int(xs[-1])
        span = max(1.0, x1 - x0)
        depth = min(1.0, max(0.0, (y - 47) / 69.0))
        cx = [x0 + u * span + wob[i][y] for i, (u, _, _, _) in enumerate(COUL)]
        for x in range(x0, x1 + 1):
            # rib shading: which rib, where in it
            k = sum(1 for g in cx if x >= g)
            left = cx[k - 1] if k else x0 - 1.0
            right = cx[k] if k < len(cx) else x1 + 1.0
            wdt = right - left
            v = (x - left) / max(1.0, wdt) + (fn[y, x] - 0.5) * 0.3
            if wdt >= 7 and y >= 50:
                c[y, x] = I['mr0'] if v < 0.26 else (I['mr2'] if v > 0.74 else I['mr1'])
            else:
                c[y, x] = I['mr1']
            # couloir snow: widening with depth, broken where a rock step crosses it
            for i, (u, ys, ye, w) in enumerate(COUL):
                if y < ys or y > ye + wob[i][y] * 3:
                    continue
                ww = w + 1.4 * depth + (y - ys) * 0.01
                if abs(x - cx[i]) <= ww / 2 and gap[y, x] > 0.36 + 0.12 * (1 - depth):
                    snow[y, x] = True
    # snow pooling where the couloirs reach the foot: lobed fields with a ragged, rising top
    pool = vnoise2(W, H, 11, 4, 407)
    for y in range(100, LIP + 2):
        for x in range(W):
            if east[y, x] and pool[y, x] > 0.78 - 0.5 * (y - 100) / 18.0:
                snow[y, x] = True
    # scattered snow patches on the ledges (ref-1: a fine irregular sprinkle that grows denser low on the
    # face), coarse 2-D noise sheared along the dip, sparse
    yy, xx = np.mgrid[0:H, 0:W]
    a = vnoise2(W, H + 40, 9, 5, 201)
    b = vnoise2(W, H + 40, 20, 10, 202)
    sk = np.clip(yy - (xx - 190) // 8 + 20, 0, H + 39)
    pv = 0.6 * a[sk, xx] + 0.4 * b[sk, xx]
    dep = np.clip((yy - 47) / 69.0, 0, 1)
    snow |= east & (yy >= 54) & (pv > 0.80 - 0.14 * dep)
    # a few short ledges that tilt down to the right with the strata (8-16 px, 2 rows), each touching a couloir
    for (xa, ya, ln) in ((158, 84, 12), (176, 73, 9), (150, 98, 15), (192, 92, 10), (170, 106, 14)):
        for i in range(ln):
            x = xa + i
            y = ya + (i * 3) // 10
            th = 2 if 1 < i < ln - 2 else 1
            for k in range(th + (1 if 3 < i < ln - 4 and i % 5 < 2 else 0)):
                if east[y + k, x]:
                    snow[y + k, x] = True
    for _ in range(2):                                      # no 1-row snow, no tiny islands or holes
        up = np.zeros_like(snow); up[1:] = snow[:-1]
        dn = np.zeros_like(snow); dn[:-1] = snow[1:]
        snow &= (up | dn)
        lf = np.zeros_like(snow); lf[:, 1:] = snow[:, :-1]
        rt = np.zeros_like(snow); rt[:, :-1] = snow[:, 1:]
        snow &= (lf | rt)
    for ys, xs in components(snow):
        if len(ys) < 8:
            snow[ys, xs] = False
    for ys, xs in components(east & ~snow):
        if len(ys) < 6:
            snow[ys, xs] = True
    for y in range(44, LIP + 2):
        hx = hornli_x(y)
        for x in range(W):
            if snow[y, x]:
                rt = x + 1 < W and snow[y, x + 1]
                # snow in a couloir: lit on its left wall, shaded where it turns to the right wall
                c[y, x] = I['snL0'] if rt else I['snL1']
                if x > hx - 6:
                    c[y, x] = I['snL1'] if rt else I['snN0']
    return snow


FAR_R = [(226, 108), (236, 102), (246, 99), (255, 97), (262, 93), (268, 91), (274, 94), (281, 91),
         (288, 86), (294, 82), (299, 80), (304, 82), (310, 87), (316, 90), (320, 91)]  # Ober Gabelhorn / Dent Blanche
FAR_L = [(96, 114), (110, 110), (122, 108), (134, 110), (146, 107), (156, 104), (166, 106)]   # Theodul shoulders
RH_PTS = [(0, 27), (4, 25), (7, 24), (9, 20), (13, 19), (16, 18), (18, 14), (21, 13), (23, 15), (25, 15), (27, 10),
          (30, 8), (38, 7), (41, 8), (43, 6), (47, 6), (50, 7), (52, 11), (54, 16), (57, 17), (60, 18),
          (62, 23), (65, 25), (68, 26), (72, 32), (77, 39), (84, 49), (90, 57), (96, 62), (105, 72), (115, 82), (126, 92),
          (138, 101), (150, 109), (162, 116), (174, 122), (186, 126), (196, 128)]               # Riffelhorn
RH_DROP = 32                # c6: 32 (c5: 24): the crag's top stays below the Matterhorn's summit row (36)
RS_PTS = [(256, 128), (268, 126), (280, 122), (292, 118), (304, 115), (314, 112), (320, 111)]    # turf slope right


def top_of(pts, seed, amp, step=3):
    px, py = zip(*pts)
    t = np.interp(XS, px, py, left=999, right=999)
    t = np.where((XS < px[0]) | (XS > px[-1]), 999, t)
    return (t + vnoise(W, step, seed, amp)).round().astype(int)


# ------------------------------------------------------------------ static layers
def put(c, x, y, n):
    if 0 <= x < W and 0 <= y < H:
        c[y, x] = I[n]


def sky(c, night, f=0):
    # pixlib paint_sky: flat bands darkest at the top, hard edges in the title rows (calm=70), a 4-row
    # ordered-dither seam only below them
    paint_sky(PA, c, bottom=110, calm=70, ramp='sky')
    if night:
        r = np.random.default_rng(5)
        for k in range(150):
            x, y = int(r.integers(0, W)), int(r.integers(0, 100))
            if y < 60 or r.random() < 0.4:
                bright = r.random() < 0.35
                if k % 7 == 3 and (f // 6 + k) % 5 == 0:      # a few stars twinkle (10 steps per loop)
                    continue
                c[y, x] = I['star'] if bright else I['cl0']
        for (x, y) in [(150, 14), (231, 28), (112, 40), (300, 50)]:      # four bright stars, plus-shaped
            c[y, x] = I['star']
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c[y + d[1], x + d[0]] = I['cl0']
        # crescent moon, low over the Riffelhorn shoulder, out of the title corner
        mx0, my0, R = MOON[0], MOON[1], 5
        for y in range(my0 - R, my0 + R + 1):
            for x in range(mx0 - R, mx0 + R + 1):
                if (x - mx0) ** 2 + (y - my0) ** 2 <= R * R + 1:
                    lit = (x - mx0 - 3) ** 2 + (y - my0 + 1) ** 2 > (R - 1) ** 2 + 2
                    c[y, x] = I['moon'] if lit else I['sky1']


MOON = (128, 26)


def cloud_mask(w, h, seed):
    """Irregular cumulus cell: union of uneven puffs over a flat base, flat bottom."""
    r = np.random.default_rng(seed)
    m = np.zeros((h, w), bool)
    yy, xx = np.mgrid[0:h, 0:w]
    n = max(3, w // 7)
    for i in range(n):
        cx = (i + 0.5) / n * w + r.uniform(-2, 2)
        edge = min(cx, w - cx) / (w / 2)
        rad = h * 0.5 * (0.55 + 0.45 * edge) * r.uniform(0.7, 1.25)
        cy = h - 1 - rad * 0.5
        m |= ((xx - cx) / 1.3) ** 2 + (yy - cy) ** 2 <= rad * rad
    m[int(h * 0.62):, int(w * 0.12):int(w * 0.9)] = True           # flat base
    return m


def stamp_cloud(c, m, x0, y0, night, wrap=None):
    h, w = m.shape
    up2 = np.zeros_like(m); up2[2:] = m[:-2]
    up1 = np.zeros_like(m); up1[1:] = m[:-1]
    rt = np.zeros_like(m); rt[:, :-2] = m[:, 2:]
    sh = np.full(m.shape, I['cl1'])
    sh[~up2] = I['cl0']
    lower = np.arange(h)[:, None] >= h * 0.6
    sh[lower & ~rt] = I['cl2']
    sh[np.arange(h) >= h - 2] = I['cl2']
    sh[(np.arange(h)[:, None] == h - 1) & (np.arange(w)[None, :] > w * 0.55)] = I['cl3']
    xs = [x0] if wrap is None else [x0, x0 - wrap, x0 + wrap]
    for xo in xs:
        for yy in range(h):
            y = y0 + yy
            if not 0 <= y < H:
                continue
            for xx in range(w):
                x = xo + xx
                if 0 <= x < W and m[yy, xx]:
                    c[y, x] = sh[yy, xx]


BANK = [cloud_sprite(PA, np.random.default_rng(s), w, h) for (s, w, h) in ((21, 46, 18), (22, 32, 14), (23, 38, 15))]
DRIFT = [cloud_sprite(PA, np.random.default_rng(s), w, h) for (s, w, h) in ((31, 30, 12), (32, 22, 10), (33, 16, 6))]
STRIP = 420                                     # drift wrap length (art px); offset = STRIP*f/NF


def clouds_back(c, f, night):
    # pixlib cloud_sprite cells (irregular lumps, lit rim, flat base); orographic and fair-weather clouds
    # stand still in the loop (cycle-2 decision); the motion lives in the banner cloud, water and choughs
    if not night:
        # midday cumulus building over the Zmutt / Dent Blanche ridges (ref-4, ref-2): behind the far range
        blit(c, BANK[0], 252, 62)        # cycle 5: lifted clear of the far snow (auditor c4: merged with it)
        blit(c, BANK[1], 288, 70)
        # (cycle 5: the third bank at the hero's left foot merged with the foot snow; left off)
    for m, x, y in ((DRIFT[1], 122, 12),):  # cycle 5: DRIFT[0] would sit on the lowered Riffelhorn like a hat
        if night and m is not DRIFT[0]:
            continue
        blit(c, m, x, y)


def far_ranges(c, night):
    for pts, seed, sl in ((FAR_R, 41, 7), (FAR_L, 42, 4)):
        t = top_of(pts, seed, 1.0, 2)
        snowline = t + sl + vnoise(W, 2, seed + 5, 2.5)
        for x in range(W):
            for y in range(max(0, t[x]), LIP + 2):
                n = 'far0' if y < snowline[x] else 'far1'
                if n == 'far1' and y > snowline[x] + 6:
                    n = 'far2'
                # snow chutes on the rock below the snow line
                if n != 'far0' and (x * 7 + y * 3) % 23 == 0 and y < snowline[x] + 5:
                    n = 'far0'
                c[y, x] = I[n]


def north_face(c, north):
    """The shaded north face: mid blue-grey rock (mrN0) with darker ribs and buttresses (mrN1), snow on the
    ledges and in fields (snN1, brighter cores snN0). The ledges dip gently down-right across the face and
    the ribs run down the fall line, so the snow breaks into long slanted shelves, never level stripes.
    Small islands are merged away (no speckle), 1-row snow is thickened or dropped (no hairlines)."""
    yy, xx = np.mgrid[0:H, 0:W]
    depth = np.clip((yy - 40) / 80.0, 0, 1)
    # ledge-aligned noise: long along a down-right dip, short across it
    a = vnoise2(W + 80, H + 120, 16, 5, 301)
    b = vnoise2(W + 80, H + 120, 28, 7, 302)
    u = np.clip(yy - (xx - 200) * 3 // 10 + 60, 0, H + 119)
    blob = vnoise2(W, H, 11, 9, 304)                       # cycle 5: unsheared blobs break the parallel shelves
    v = 0.45 * a[u, xx] + 0.3 * b[u, xx] + 0.25 * blob
    # fall-line ribs: narrow, slanted down-right, break the shelves into pieces
    rb = vnoise2(W + 200, H, 4, 16, 303)
    rib = rb[yy, np.clip(xx - (yy * 6) // 10 + 120, 0, W + 199)]
    snow = north & (v > 0.56 - 0.10 * depth) & (rib < 0.62)
    core = snow & (v > 0.68 - 0.08 * depth)
    dark = north & ~snow & (rib > 0.58)
    # morphology on the masks: drop islands < 10 px, fill rock holes < 8 px inside snow
    for m, lim in ((snow, 10), (core, 6), (dark, 8)):
        for ys, xs in components(m):
            if len(ys) < lim:
                m[ys, xs] = False
    for ys, xs in components(north & ~snow):
        if len(ys) < 8:
            snow[ys, xs] = True
    base = np.where(dark, I['mrN1'], I['mrN0'])
    out = np.where(core, I['snN0'], np.where(snow, I['snN1'], base))
    # no 1-row snow: a snow row with rock above and below takes the rock
    for _ in range(2):
        s = np.isin(out, [I['snN0'], I['snN1']])
        thin = s.copy()
        thin[1:-1] &= ~s[:-2] & ~s[2:]
        thin[0] = thin[-1] = False
        out = np.where(thin & north, base, out)
    c[north] = out[north]


def foot_glaciers(c, M, east, north):
    """cycle 6 (lead review c5: the foot was one broad flat white band). Seen over the lip, the foot of the
    mountain is grey rock (the Hornli foot, the Furgg ridge) carrying separate glacier bodies (ref-1, ref-4):
    the broad Furgg glacier under the Furggen ridge with a rock island, a small field mid-face, the Hornli
    shoulder snow with a tongue, and the shaded Matterhorn glacier under the north face. Each body has its own
    ragged top, cosine lobes on its lower edge (depth <= half the lobe width: no drips) and dark rock between."""
    yy, xx = np.mgrid[0:H, 0:W]
    fl = 108 + vnoise(W, 11, 301, 2.0)
    zone = M & (yy >= fl[None, :]) & (yy <= LIP + 1)
    rn = vnoise2(W + 40, H, 6, 9, 302)
    sx_ = np.clip((xx + 0.55 * (yy - 108)).astype(int) + 10, 0, W + 39)
    rib = rn[yy, sx_]                                   # facets elongated along the fall line (down-left)
    ze, zn = zone & east, zone & north
    # the lit face's ribs reach down into the base for a few rows (no ruled horizontal cut between them)
    dy = yy - fl[None, :]
    ze &= ~((dy < 6) & (rib > 0.5 + 0.06 * dy))
    c[ze] = np.where(rib < 0.42, I['mrN1'], I['mrN0'])[ze]        # lower and in haze: cool blue-grey (ref-1 base)
    sxn = np.clip((xx - 0.55 * (yy - 108)).astype(int) + 10, 0, W + 39)
    ribn = rn[yy, sxn]                                  # the north side's facets fall down-right
    c[zn] = np.where(ribn < 0.25, I['mrN1'], I['mrN0'])[zn]
    # (x0, x1, top, depth at the middle, lobes [(x centre, half width, extra depth)], seed)
    bodies = [(126, 177, 110, 7, [(146, 8, 7), (166, 5, 2)], 311),
              (209, 236, 103, 6, [(226, 5, 3)], 313),
              (241, 266, 108, 8, [(252, 6, 2)], 314)]
    snow = np.zeros((H, W), bool)
    for (x0, x1, top, dep, lobes, sd) in bodies:
        tn = vnoise(W, 4, sd, 1.3)
        bn = vnoise(W, 6, sd + 50, 0.7)
        for x in range(x0, x1):
            u = (x - x0) / max(1, x1 - x0 - 1)
            d = dep * math.sin(math.pi * u) ** 0.6
            for (lx, hw, ex) in lobes:
                if abs(x - lx) < hw:
                    d += ex * 0.5 * (1 + math.cos(math.pi * (x - lx) / hw))
            yt = top + tn[x] - int(2 * (1 - math.sin(math.pi * u)))       # body tapers up at both ends
            yb = int(round(top + d + bn[x]))
            for y in range(max(yt, 0), min(yb, LIP + 1) + 1):
                if M[y, x]:
                    snow[y, x] = True
    # a rock island (nunatak) in the Furgg glacier, and rock ribs splitting the Hornli shoulder snow
    for (cx, cy, rx, ry) in ((153, 112, 5, 2), (216, 109, 3, 3)):
        snow &= ~(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0)
    for _ in range(2):                                           # no 1-row / 1-column snow
        up = np.zeros_like(snow); up[1:] = snow[:-1]
        dn = np.zeros_like(snow); dn[:-1] = snow[1:]
        lf = np.zeros_like(snow); lf[:, 1:] = snow[:, :-1]
        rt = np.zeros_like(snow); rt[:, :-1] = snow[:, 1:]
        snow &= (up | dn) & (lf | rt)
    below = np.zeros_like(snow); below[:-1] = snow[1:]
    below2 = np.zeros_like(snow); below2[:-2] = snow[2:]
    lowrow = snow & ~below                                       # the body's lower edge
    for y, x in zip(*np.nonzero(snow)):
        lit = east[y, x]
        # lower two rows of each body in the shade tone (the snout), the rest lit / shaded by face
        edge = not below[y, x] or not below2[y, x]
        if lit:
            c[y, x] = I['snL1'] if edge else I['snL0']
        else:
            c[y, x] = I['snN1'] if edge else I['snN0']
    # (the rock under each snout stays the foot's own rock: a dark 2-row rim read as an icing outline, c6)


def matterhorn(c, night):
    r = np.random.default_rng(7)
    M = np.zeros((H, W), bool)
    for x in range(W):
        if M_TOP[x] < LIP + 2:
            M[M_TOP[x]:LIP + 2, x] = True
    east = np.zeros_like(M)
    for y in range(H):
        hx = hornli_x(y)
        east[y, :hx] = M[y, :hx]
    north = M & ~east
    # base fills: lit east face warm rock, summit block darker; north face blue snow in shade
    for y in range(H):
        for x in range(W):
            if east[y, x]:
                c[y, x] = I['mr2'] if y < 52 - (x - 186) * 0.45 else I['mr1']
            elif north[y, x]:
                c[y, x] = I['snN0'] if y < 96 else I['snN1']
    # east face (ref-1, ref-2, ref-3): snow lies on ledges of very different length that dip gently right;
    # some ledges join into snowfields 2-4 rows deep (lower face), with large bare rock areas between
    # (the summit block is nearly bare). Ledges are laid out one by one at irregular spacing, never on a grid.
    blob2 = vnoise2(W, H, 9, 4, 102)                      # big darker rock facets, not specks
    bare = vnoise2(W, H, 16, 10, 106)                     # larger bare-rock areas
    field = vnoise2(W, H, 17, 4, 109)                     # snowfields where ledges have joined
    for y in range(40, LIP + 2):
        for x in range(W):
            if not east[y, x]:
                continue
            depth = (y - 47) / 69.0
            if y >= 52 - (x - 186) * 0.45 and blob2[y, x] < 0.12:
                c[y, x] = I['mr2']
            elif y < 52 - (x - 186) * 0.45 and blob2[y, x] > 0.75:
                c[y, x] = I['mr1']
            # joined snowfields: wedge-shaped patches, more of them low on the face, flat lower edge shaded
            if y >= 58 and field[y, x] > 0.80 - 0.22 * depth and bare[y, x] > 0.3:
                c[y, x] = I['snL0'] if field[y - 1, x] > 0.80 - 0.22 * depth else I['snL0']
                if field[y + 1, x] <= 0.80 - 0.22 * depth and east[y + 1, x]:
                    c[y + 1, x] = I['snL1']
    # cycle 3 (lead review): the ledge lattice read as brick dashes. Snow is now a few large connected
    # snowfields plus three long ledge bands, with big bare rock between (ref-1, ref-2: the lower east face
    # carries broad snow slopes, the upper face and summit block are mostly bare rock with a few bands).
    for y in range(40, LIP + 2):
        for x in range(W):
            if east[y, x] and c[y, x] in (I['snL0'], I['snL1']):
                c[y, x] = I['mr1']
    east_face(c, east)
    q = np.random.default_rng(108)
    y = 999.0                                                 # (old ledge lattice switched off)
    while y < 116:
        depth = (y - 47) / 69.0                             # 0 at the summit block, 1 at the foot
        x = 120 + q.random() * 8
        while x < 240:
            # gap, then a ledge; lengths from 2 to ~26 px, long ones commoner low on the face
            x += 3 + q.exponential(8 - 3 * depth)
            ln = int(2 + q.exponential(3 + 7 * depth))
            thick = 1
            if depth > 0.35 and q.random() < 0.15 + 0.25 * depth:
                thick = 2 + int(q.random() < 0.4 * depth)    # ledges joined into a snowfield band
            yy0 = y + q.integers(-1, 2)
            drop = q.random() < 0.4                          # some ledges step down mid-way
            for i in range(ln):
                xx = int(x + i)
                ty = int(round(yy0 + 0.1 * (xx - 190) + (1 if drop and i > ln // 2 else 0)))
                if not (0 <= xx < W) or ty >= LIP + 1:
                    break
                if bare[ty, xx] < 0.3 and depth < 0.8:
                    continue                               # a bare rock area breaks the ledge
                th = thick if 1 <= i < ln - 1 else 1
                for k in range(th):
                    if east[ty + k, xx]:
                        c[ty + k, xx] = I['snL0'] if k < th - 1 or th == 1 else I['snL1']
                if thick > 1 and east[ty + th, xx] and c[ty + th, xx] not in (I['snL0'], I['snL1']):
                    c[ty + th, xx] = I['mr3']              # shadow only under the thicker bands
            x += ln
        y += 3.0 + q.exponential(2.4 - 1.2 * depth)
    # snow couloirs falling from the Hornli ridge down-left across the face (diagonal, 1-2 px)
    for (yy, ln) in ():
        x, y = hornli_x(yy) - 2, yy
        for i in range(ln):
            if east[y, x]:
                c[y, x] = I['snL1']
            y += 1
            if i % 2 == 0:
                x -= 1
    # lit edge of the Furggen ridge (left skyline catches the noon sun from the south)
    for x in range(150, 196):
        y = M_TOP[x]
        if east[y, x]:
            c[y, x] = I['mr0']
    # Hornli ridge crest: a crisp lit edge, snow-covered along two longer stretches (no dotted knots)
    for y in range(40, LIP + 2):
        x = hornli_x(y)
        if M[y, x - 1]:
            c[y, x - 1] = I['snL0'] if (53 <= y <= 61 or 74 <= y <= 86 or 100 <= y <= 106) else c[y, x - 1]
            if (53 <= y <= 61 or 74 <= y <= 86 or 100 <= y <= 106) and M[y, x - 2]:
                c[y, x - 2] = I['snL0']                   # the crest snow is 2 px wide (no 1-px line)
    # summit block (ref-1, ref-2): the top ~10 rows are a darker, steeper block whose right (Hornli) side
    # drops near-vertically under the hooked tip; a thin snow crest along the summit ridge
    for y in range(36, 50):
        for x in range(185, 205):
            if east[y, x] and c[y, x] not in (I['snL0'], I['snL1']):
                c[y, x] = I['mr2'] if x > hornli_x(y) - 4 else c[y, x]
    for x in range(190, 201):
        y = M_TOP[x]
        if 0 <= y < H and M[y, x]:
            c[y, x] = I['snL0']
            if x <= 197 and M[y + 1, x]:
                c[y + 1, x] = I['snL0'] if east[y + 1, x] else I['snN0']
    # north face (cycle 5, lead review c4: one flat pale-blue plane): shaded rock with snow lying on ledges
    # and in broad fields, like ref-3/ref-4 (blue-grey rock in shade, white-blue snow on the ledges)
    north_face(c, north)
    for y in range(40, LIP + 2):          # the shaded strip just under the crest (2 px: no 1-px line)
        x = hornli_x(y)
        if north[y, x]:
            c[y, x] = I['mrN0']
            if x + 1 < W and north[y, x + 1]:
                c[y, x + 1] = I['mrN0']
    # glaciers at the foot (Furgg glacier, the Hornli shoulder snow) seen just above the lip
    foot_glaciers(c, M, east, north)
    # cycle 3: no 1-row streaks on the east face (a 1-row feature between two equal rows takes their colour)
    for y in range(41, LIP):
        row = c[y].copy()
        up, dn = c[y - 1], c[y + 1]
        fix = east[y] & (up == dn) & (row != up) & np.isin(row, [I['mr1'], I['mr2'], I['mr3']])
        c[y][fix] = up[fix]
    # Hornli hut + Hotel Belvedere (ref-2, ref-5: a white block with a dark roof on a rock shoulder at the
    # foot of the ridge. (cycle 5: at this scale it read as an odd dark rectangle (auditor c4); left off.)
    return M
    hx, hy = HUT
    for dx in range(-2, 8):
        for dy in (1,):
            if True:
                c[hy + dy, hx + dx] = I['mr3']
    for dx in range(-1, 6):
        c[hy - 3, hx + dx] = I['mr3'] if dx in (0, 4) else c[hy - 3, hx + dx]
        c[hy - 2, hx + dx] = I['mrN1']                                    # roof
        c[hy - 1, hx + dx] = I['hut']
        c[hy, hx + dx] = I['hut']
    c[hy - 3, hx + 1] = I['mrN1']; c[hy - 3, hx + 2] = I['mrN1']; c[hy - 3, hx + 3] = I['mrN1']
    c[hy - 1, hx + 1] = I['mr2']; c[hy - 1, hx + 3] = I['mr2']                # windows
    c[hy, hx + 5] = I['snN1']; c[hy - 1, hx + 5] = I['snN1']                  # shaded east wall
    return M


def riffelhorn(c, night):
    bg = c.copy()
    t = top_of(RH_PTS, 51, 0.7, 5)          # c6: gentle crest noise (amp 1.2 / step 2 made a comb of 1-px teeth)
    r = np.random.default_rng(9)
    mask = np.zeros((H, W), bool)
    for x in range(W):
        if t[x] < H:
            mask[t[x]:LIP + 3, x] = True
    # hand-shaped buttresses and gullies (ref-4, ref-6): five rock ribs drop from the crest, each lit on its
    # south (left) flank and shaded on its right; dark gullies between them run down and slightly right.
    # Gully = (x at the crest, x at the foot, width, top y where it starts); ribs differ in width and light.
    GULLIES = [(16, 8, 2, 30), (44, 58, 3, 12), (58, 72, 2, 48), (96, 110, 4, 56), (134, 148, 2, 92)]
    GULLY_END = [74, 200, 88, 200, 200]                    # c6: two gullies end mid-face (chimneys, not curtains)
    RIB_LIT = [0.42, 0.18, 0.62, 0.12, 0.35, 0.2]          # share of each rib's width in sun (left flank)
    RIB_DARK = [0.95, 0.84, 0.97, 0.8, 0.94, 0.9]          # c6: less deep shade (the crag yields to the peak)
    wobs = [vnoise(H, 13 + 3 * i, 56 + i, 1.1) for i in range(len(GULLIES))]
    # cycle 5 (open fault: ribs read as curtains): each gully jogs sideways at rock steps 8-14 rows apart, so
    # the ribs break into stacked blocks with ledges, as the Riffelhorn's serpentinite steps (ref-4, ref-6)
    jq = np.random.default_rng(59)
    jogs = []
    for i in range(len(GULLIES)):
        j = np.zeros(H + 20)
        y, off = 0, 0.0
        while y < H + 20:
            ln = int(jq.integers(8, 15))
            j[y:y + ln] = off
            off = float(np.clip(off + jq.choice([-3, -2, 2, 3]), -5, 5))
            y += ln
        jogs.append(j)
    def gully_x(i, y):
        x0, x1, w, ys = GULLIES[i]
        return x0 + (x1 - x0) * min(1.0, max(0.0, (y - 10) / 110.0)) + wobs[i][y] + jogs[i][y]
    fs = vnoise2(W, H, 9, 5, 54)
    # c6: each rib's light/shade split steps sideways at its own rock steps (blocky buttresses, not curtains)
    sq = np.random.default_rng(61)
    ssteps = []
    for i in range(len(GULLIES) + 1):
        s = np.zeros(H + 20)
        y = int(sq.integers(0, 8))
        while y < H + 20:
            ln = int(sq.integers(7, 13))
            s[y:y + ln] = sq.uniform(-0.14, 0.14)
            y += ln
        ssteps.append(s)
    for y in range(H):
        gx = [gully_x(i, y) for i in range(len(GULLIES))]
        for x in range(W):
            if not mask[y, x]:
                continue
            # which rib is this pixel on, and where in it (0 = left edge, 1 = right edge)
            k = sum(1 for i, g in enumerate(gx) if x >= g)
            left = gx[k - 1] if k else -20.0
            right = gx[k] if k < len(gx) else max(left + 30, 200.0)
            u = (x - left) / max(1.0, right - left) + (fs[y, x] - 0.5) * 0.25 + ssteps[k][y]
            n = 'rh1' if u < RIB_LIT[k] else ('rh2' if u < RIB_DARK[k] else 'rh3')
            if k and x - left < GULLIES[k - 1][2] and y >= GULLIES[k - 1][3] + (x - left) * 2 \
                    and y < GULLY_END[k - 1] + (x - left) * 2:
                n = 'rh3'                                            # the gully itself (starts below the crest)
            if y - t[x] < 2 and x < 60:
                n = 'rh1'
            c[y, x] = I[n]
    # cycle 4: grassy ledges break the ribs (ref-4, ref-6: the Riffelhorn's serpentinite steps carry turf):
    # 2-row turf ledges with a dark shadow row under them, dipping right, of different lengths, never aligned
    q = np.random.default_rng(57)
    for (x0, y0, ln) in ((4, 46, 24), (30, 60, 12), (52, 71, 30), (80, 88, 14), (14, 96, 18), (100, 98, 22),
                         (66, 40, 10), (40, 110, 12)):
        y = y0
        th = 2 if ln > 13 else 1
        turf0 = int(q.integers(3, max(4, ln - 6)))
        for i in range(ln):
            x = x0 + i
            if i and q.random() < 0.3:
                y += 1
            if not (mask[y - 1, x] and mask[y + 3, x]) or y - 1 <= t[x] + 1:
                continue
            ends = i < 2 or i >= ln - 2
            tt_ = 1 if ends else th
            # the step takes the rib's own light: one step lighter on the tread, one step darker under it
            lift = {I['rh1']: I['rh0'], I['rh2']: I['rh1'], I['rh3']: I['rh2']}
            drop = {I['rh0']: I['rh1'], I['rh1']: I['rh2'], I['rh2']: I['rh3'], I['rh3']: I['rh3']}
            for k in range(tt_):
                v0 = int(c[y - 1 + k, x])
                c[y - 1 + k, x] = lift.get(v0, v0)
            if turf0 <= i < turf0 + 5 and ln > 13 and c[y - 1, x] == I['rh0']:
                c[y - 1, x] = I['tf1']                         # a little turf on the widest steps
            for k in range(1 if ends else 2):
                v0 = int(c[y - 1 + tt_ + k, x])
                c[y - 1 + tt_ + k, x] = drop.get(v0, v0)
    # cycle 6: the broad right face was one plain plane with short eyebrow ledges; long bedding ledges dipping
    # right with the ridge (ref-4: slabby serpentinite steps on the crag's right half), ends tapered to 1 row
    lift = {I['rh1']: I['rh0'], I['rh2']: I['rh1'], I['rh3']: I['rh2']}
    drop = {I['rh0']: I['rh1'], I['rh1']: I['rh2'], I['rh2']: I['rh3'], I['rh3']: I['rh3']}
    for (x0, y0, ln, sl) in ((56, 40, 26, 0.5), (66, 60, 32, 0.6), (48, 74, 28, 0.45)):
        for i in range(ln):
            x = x0 + i
            y = int(round(y0 + sl * i))
            if not (0 <= x < W) or not (mask[y - 1, x] and mask[y + 3, x]) or y - 2 <= t[x] + 2:
                continue
            th = 1 if (i < 3 or i >= ln - 3) else 2
            for k in range(th):
                v0 = int(c[y - 1 + k, x])
                c[y - 1 + k, x] = lift.get(v0, v0)
            for k in range(th):
                v0 = int(c[y - 1 + th + k, x])
                c[y - 1 + th + k, x] = drop.get(v0, v0)
    # rust streaks and pale lichen patches (ref-1, ref-4)
    for k in range(0):          # (cycle 3: 1-px rust streaks read as speckle/hairlines; removed)
        x, y = int(r.integers(4, 140)), int(r.integers(20, 105))
        if mask[y, x]:
            for i in range(int(r.integers(3, 7))):
                if mask[y + i, x]:
                    c[y + i, x] = I['rh4']
    for k in range(0):          # (pale lichen dashes removed: they read as brick marks)
        x, y = int(r.integers(2, 150)), int(r.integers(14, 110))
        if mask[y, x]:
            for dx, dy in ((0, 0), (1, 0), (2, 0)):
                if mask[y + dy, x + dx]:
                    c[y + dy, x + dx] = I['rh0']
    # scree fans and turf at its foot (ref-4, ref-5): grey scree cones below the gullies, turf between
    # cycle 5 (auditor c4: the Riffelhorn rose above the Matterhorn's summit and took the focus): the drawn
    # rock drops RH_DROP rows as one piece (its foot goes under the lake lip); what it uncovers is the
    # background painted before it
    D = RH_DROP
    sh = bg.copy()
    m2 = np.zeros_like(mask)
    m2[D:] = mask[:-D]
    m2[LIP + 3:] = False
    sh[D:][mask[:-D]] = c[:-D][mask[:-D]]
    keep = ~m2
    sh[LIP + 3:] = c[LIP + 3:]
    c[:LIP + 3] = np.where(keep[:LIP + 3], bg[:LIP + 3], sh[:LIP + 3])
    mask = m2
    t = np.where(t < H, t + D, t)
    sk = 118 + vnoise(W, 9, 53, 3) + vnoise(W, 3, 58, 1)
    sn = vnoise2(W, H, 10, 3, 55)
    for x in range(0, 200):
        for y in range(max(t[x], sk[x] + (x - 100) // 12 if x > 100 else sk[x]), LIP + 3):
            if mask[y, x]:
                v = sn[y, x]
                c[y, x] = I['sc0'] if v > 0.66 else (I['sc1'] if v > 0.38 else I['tf2'])
    return mask


def right_slope(c):
    TURF = vnoise2(W, H, 12, 4, 62)          # darker turf hollows (was a diagonal stripe repeat)
    t = top_of(RS_PTS, 61, 1.0, 3)
    for x in range(W):
        for y in range(max(0, t[x]), LIP + 3):
            if y - t[x] == 0:
                c[y, x] = I['tf0']
            else:
                c[y, x] = I['tf1'] if TURF[y, x] > 0.3 else I['tf2']
    # a few grey boulders on the slope
    for (x, y) in ((276, 123), (296, 118), (308, 116)):
        for dx in range(3):
            c[y, x + dx] = I['sc0']
            c[y + 1, x + dx] = I['sc1']


def lake_lip(c, night, f):
    # the far shore: a low irregular lip of turf and grey-brown rock with boulders
    lt = LIP - 1 + vnoise(W, 9, 71, 1.6) + vnoise(W, 3, 72, 0.6)
    for x in range(1, W - 1):                     # no 1-column notches in the lip (they mirror as combs)
        if lt[x - 1] == lt[x + 1] != lt[x]:
            lt[x] = lt[x - 1]
    rockish = np.repeat(np.random.default_rng(73).random(W // 3 + 2) < 0.28, 3)[:W]
    cellc = np.repeat(np.random.default_rng(74).integers(0, 4, W // 4 + 2), 4)[:W]
    for x in range(W):
        for y in range(lt[x], LIP + 2):
            if c[y, x] in (I['far0'], I['far1'], I['far2'], I['snL0'], I['snL1'], I['snN0'], I['snN1'],
                           I['mr1'], I['mr2'], I['mr3'], I['mrN0'], I['mrN1'], I['mr0'], I['cl1'],
                           I['cl2'], I['cl0'], I['cl3']) or y == LIP + 1:
                c[y, x] = I['sc1'] if rockish[x] else I['tf1']
        # broken top row: lit turf, grey rock, dark turf, or nothing, in short runs (no ruled line)
        if x < 190:
            top = ('sc1', 'tf2', 'sc0', None)[cellc[x]]
        else:
            top = ('tf0', 'sc0', 'tf2', None)[cellc[x]]
        if top:
            c[lt[x], x] = I[top]
    for (x, w) in ((112, 3), (150, 4), (172, 3), (186, 2), (204, 5), (226, 2), (256, 4), (271, 3)):
        y = lt[x] - 1
        for dx in range(w):
            c[y, x + dx] = I['sc0']
            c[y + 1, x + dx] = I['sc1']
    if False:
        # (cycle 3: the two 1-px hikers read as specks at full size; removed)
        for (x, col) in ((241, 'jacket'), (246, 'sky1')):
            y = lt[x] - 1
            c[y - 4, x] = I['mr0']                       # head
            for k in (1, 2):
                c[y - 4 + k, x] = I[col]
            c[y - 1, x] = I['mr3']
            c[y, x] = I['mr3']
    return lt


def flatten_src(c, lt):
    """Mirror source with fine texture flattened (a calm mirror): a 1-row feature between two equal rows
    takes its neighbours' colour, so the snow-ledge lattice reflects as rock with only the broad bands."""
    s = c.copy()
    top = int(lt.max()) + 1
    # cycle 5 (lead review c4: blocky brown patches in the mirror): the hero reflects with its own structure
    # (snow ledges, ribs, the north face's shelves), only smoothed by two 3x3 majority passes so 1-px detail
    # drops out; no binarised snow/rock blocks
    R = np.isin(c, [I[n] for n in ('mr0', 'mr1', 'mr2', 'mr3', 'snL0', 'snL1', 'snN0', 'snN1', 'mrN0', 'mrN1')])
    R[top:] = False
    vals = [I[n] for n in ('mr1', 'mr2', 'mr3', 'snL0', 'snL1', 'snN0', 'snN1', 'mrN0', 'mrN1')]
    merge = {I['mr0']: I['mr1']}
    for _ in range(2):
        g = s.copy()
        for k, v in merge.items():
            g[g == k] = v
        cnts = []
        for v in vals:
            m = (g == v).astype(np.int16)
            p = np.pad(m, 1)
            cnts.append(sum(p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy in (-1, 0, 1) for dx in (-1, 0, 1)))
        best = np.array(vals)[np.argmax(np.stack(cnts), axis=0)]
        s = np.where(R & (np.max(np.stack(cnts), axis=0) >= 4), best, s)
    a, m, b = s[0:top - 2], s[1:top - 1], s[2:top]
    hit = (a == b) & (m != a)
    s[1:top - 1] = np.where(hit, a, m)
    # and 1-px horizontal specks (between two equal columns)
    a, m, b = s[:top, :-2], s[:top, 1:-1], s[:top, 2:]
    s[:top, 1:-1] = np.where((a == b) & (m != a), a, m)
    return s


def lake(c, lt, night, f):
    refl = NIGHT_REFL if night else REFL
    rmap = np.array([I[refl[n]] for n in NAMES])
    src = flatten_src(c, lt)
    ax = int(round(float(np.mean(lt))))           # one mirror axis for the whole lake (no per-column teeth)
    shore = NEAR + vnoise(W, 13, 81, 2.5) + vnoise(W, 4, 82, 1)
    for x in range(W):
        for y in range(lt[x] + 1, H):
            sy = 2 * ax - y + 1
            if sy >= lt[x]:
                c[y, x] = rmap[I['tf1']]
                continue
            if sy < 0:
                c[y, x] = I['wa2']
                continue
            # breeze ripples grow toward the viewer: whole-pixel horizontal wobble, periodic in the loop
            dep = y - LIP
            amp = 0 if dep < 22 else 1
            ph = math.sin(2 * math.pi * (y / 7.0 + f / NF * 2))
            sx = min(W - 1, max(0, x + (int(round(ph)) if amp else 0)))
            c[y, x] = rmap[src[sy, sx]]
    # pixlib waterline: short sky-lit calm runs at the shore edge, the shore's own reflection elsewhere
    wl = waterline(PA, night=night)
    for x in range(W):
        if wl[x] >= 0 and lt[x] + 1 < H:
            c[lt[x] + 1, x] = wl[x]
    # sparse ripple dashes (light on dark, dark on light), drifting and cycling with the loop
    r = np.random.default_rng(83)
    dashes = [(int(r.integers(0, W)), int(r.integers(LIP + 6, NEAR + 2)), int(r.integers(3, 9)))
              for _ in range(70)]
    for di, (x0, y, ln) in enumerate(dashes):
        dep = (y - LIP) / (NEAR - LIP)
        if r.random() > 0.25 + dep:
            continue
        st = (f // 5 + di) % 6                       # 12 steps per loop: each dash glides 3 px, then fades
        if st >= 4:
            continue
        shift = st if y % 2 else -st
        for i in range(ln - (1 if st == 3 else 0)):
            x = (x0 + shift + i) % W
            v = c[y, x]
            light = v in (I['wa0'], I['cl1'], I['cl2'], I['snL1'], I['snN0'], I['far1'], I['moon'])
            c[y, x] = I['wa1'] if light else I['wa0']
    if night:
        # moon path: broken bright dashes under the moon, widening toward the viewer, uneven
        q = np.random.default_rng(85)
        for y in range(148, NEAR + 3, 2):
            w = 1 + (y - 140) // 6 + int(q.integers(0, 3))
            if q.random() < 0.3:
                continue
            ph = (f // 5 + y) % 3 - 1
            x0 = MOON[0] - w // 2 + ph + int(q.integers(-2, 3))
            for i in range(w):
                c[y, x0 + i] = I['moon'] if i < w - 1 or w < 3 else I['cg1']
    return shore


def near_shore(c, shore, night):
    r = np.random.default_rng(91)
    for x in range(W):
        top = shore[x] + (max(0, 60 - x) // 6 * -1)
        for y in range(top, H):
            d = y - top
            n = 'tf1' if d < 10 else ('tf2' if d < 24 else 'tf3')
            if d == 0:
                n = 'tf0'
            c[y, x] = I[n]
        shore[x] = top
    # sedge tufts: short 2-px blades in small groups, darker, varied height (no 1-px specks)
    for k in range(40):
        x = int(r.integers(0, W - 1))
        y = int(shore[x] + r.integers(3, 36))
        if y >= H - 1:
            continue
        hgt = int(r.integers(2, 5))
        for i in range(hgt):
            for dx in (0, 1):
                if y - i > shore[x] and (dx == 0 or i < hgt - 1):
                    c[y - i, x + dx] = I['tf2']
        if x + 2 < W and y - 1 > shore[x + 2]:
            c[y - 1, x + 2] = I['tf2']
            c[y, x + 2] = I['tf2']
    # glacier-polished slab, bottom left (ref-3, ref-4): light top, cracked dark side, contact shadow
    def slab(pts, top_n, mid_n, side_n):
        px, py = zip(*pts)
        xs0, xs1 = min(px), max(px)
        tt = np.interp(np.arange(xs0, xs1 + 1), px, py).round().astype(int)
        for i, x in enumerate(range(xs0, xs1 + 1)):
            if not 0 <= x < W:
                continue
            for y in range(tt[i], H):
                d = y - tt[i]
                # cycle 4: three facets (lit top, a warm cracked middle plane, a shaded right side) so the
                # slab is not one flat grey shape; a dark crack separates the planes
                # cycle 5 (lead review c4: the slab filled the corner): a smaller slab, facets scaled to it
                kx = xs0 + int(0.5 * (xs1 - xs0)) + int(0.6 * (y - 181))
                if d < 2 + (x // 14) % 2:
                    n = top_n
                elif x < xs1 - 12 + (y - 186) // 3:
                    n = mid_n if x < kx else 'sc0'
                    if x == kx and d > 3:
                        n = side_n
                else:
                    n = side_n
                c[y, x] = I[n]
            if 0 < i < len(tt) - 1 and x in ():
                for y in range(tt[i] + 3, min(H, tt[i] + 9)):
                    c[y, x] = I[side_n]
    slab([(0, 186), (9, 182), (22, 180), (33, 183), (41, 190), (46, 198), (48, 205)], 'sl0', 'sl1', 'sl2')
    for x in range(0, 50, 2):                         # turf and sedge grow over the slab's foot (seated)
        hh = int(r.integers(0, 4))
        for y in range(H - hh, H):
            c[y, x] = c[y, x + 1] = I['tf2' if y > H - hh else 'tf1']
    # boulders on the near shore (0.5-2 m), each its own angular shape (cycle 3: no stamped dome), sitting in
    # the turf with a dark contact row; lit facet on the left, shaded facet on the right
    def boulder(x0, y0, w, h, seed=0):
        q = np.random.default_rng(300 + seed)
        peak = x0 + int(w * q.uniform(0.25, 0.65))          # the high point is off-centre
        flat = int(q.integers(0, max(1, w // 3)))            # a flat top of varied width
        ridge = peak + int(q.integers(-1, 3))                # the lit/shade split
        drop = q.uniform(0.55, 0.75)
        for x in range(x0, x0 + w):
            dl = max(0, (peak - flat // 2) - x) / max(1, peak - x0)
            dr = max(0, x - (peak + flat - flat // 2)) / max(1, x0 + w - peak)
            e = max(dl, dr)
            top = y0 + int(round(e ** 1.7 * h * drop))         # cycle 5: rounded shoulders, not prisms
            for y in range(top, y0 + h):
                lit = x < ridge
                n = 'sl0' if y - top < 2 and lit else ('sl1' if lit or y - top < 1 else 'sl2')
                c[y, x] = I[n]
            if y0 + h < H:
                c[y0 + h, x] = I['tf3']
    boulder(226, 164, 15, 8, 1)
    boulder(290, 177, 22, 13, 2)
    boulder(103, 190, 12, 7, 3)
    # cotton grass (Eriophorum scheuchzeri, ref-1, ref-2): white heads on stems rising out of a sedge mass.
    # cycle 5 (auditor c4: one stamp repeated, 1-px stems): each clump grows from its own sedge tussock (2-px
    # blades in two values, its own width and height) that hides the lower stems; heads differ in size
    # (2x2 buds to 4x3 open tufts), height and nod, and stems show only a few pixels above the tussock
    def clump(cx, base, n, hmin, hmax, seed, spread=10):
        q = np.random.default_rng(seed)
        heads = []
        for k in range(n):
            x = cx + int(q.integers(-spread, spread + 1))
            b = min(H - 1, base + int(q.integers(-3, 3)) + (abs(x - cx) * 3) // max(4, spread))
            hgt = int(q.integers(hmin, hmax))
            lean = int(q.choice([-1, 0, 0, 1]))
            for i in range(hgt):
                xx = x + (lean if i > hgt * 0.55 else 0)
                c[b - i, xx] = I['stem']
            heads.append((x + lean, b - hgt, int(q.integers(0, 4)), lean))
        # the tussock: a mound of upright 2-px blades over the stems' lower part
        tw = 2 * spread + 6
        th = max(3, int((hmin + hmax) * 0.28) + int(q.integers(-1, 2)))
        for j in range(0, tw, 2):
            x = cx - tw // 2 + j
            u = abs(j - tw / 2) / (tw / 2)
            bh = max(1, int(round(th * (1 - u ** 2))) + int(q.integers(-1, 2)))
            yb = min(H - 1, base + 1 + int(u * 3))
            for i in range(bh):
                for dx in (0, 1):
                    if 0 <= x + dx < W and 0 <= yb - i < H:
                        c[yb - i, x + dx] = I['tf1' if (i >= bh - 1 and j < tw * 0.6) else 'tf2']
        for (hx, hy, shape, lean) in heads:
            if shape == 0:                                          # a 2x2 bud
                cells = [(0, 0), (1, 0), (0, -1), (1, -1)]
                under = [(0, 1)]
            elif shape == 1:                                        # a round tuft
                cells = [(-1, 0), (0, 0), (1, 0), (-1, -1), (0, -1), (1, -1), (0, -2)]
                under = [(0, 1), (lean or 1, 1)]
            elif shape == 2:                                        # a wide open tuft, nodding
                cells = [(-1, 0), (0, 0), (1, 0), (2, 0), (-1, -1), (0, -1), (1, -1), (0, -2), (1, -2)]
                under = [(0, 1), (1, 1)]
            else:                                                   # a lopsided tuft
                cells = [(-2, -1), (-1, 0), (0, 0), (1, 0), (-1, -1), (0, -1), (0, -2)]
                under = [(-1, 1), (0, 1)]
            for (dx, dy) in cells:
                c[hy + dy, hx + dx] = I['cg0']
            for (dx, dy) in under:
                c[hy + dy, hx + dx] = I['cg1']                      # the shaded underside
    clump(124, 186, 12, 8, 12, 1, 15)
    clump(166, 180, 4, 5, 8, 2, 4)
    clump(196, 197, 17, 7, 15, 3, 20)
    clump(254, 190, 6, 6, 10, 4, 7)
    clump(146, 203, 3, 10, 13, 5, 3)
    clump(232, 184, 2, 5, 7, 6, 2)
    clump(94, 201, 5, 9, 14, 7, 6)
    clump(62, 196, 7, 8, 13, 8, 8)                 # cycle 5: cotton grass where the big slab used to be
    # a stone cairn on the shore path at the right: stacked flat stones
    y = 177
    for (w, sh) in ((9, 0), (7, 1), (8, 0), (6, -1), (5, 0), (4, 1), (3, 0)):
        x0 = 313 - w // 2 + sh
        for i in range(w):
            c[y, x0 + i] = I['sl0'] if i < w - 2 else I['sl2']
            c[y + 1, x0 + i] = I['sl1'] if i < w - 2 else I['sl2']
        y -= 2
    for i in range(11):
        c[179, 308 + i] = I['tf3']


def headlamps(c, f=0):
    """Rope teams leaving the Hornli hut, strung up the lower Hornli ridge (the climb starts 02:45).
    Lamps blink as climbers turn (pixlib headlamp, 30-frame period: seamless in the 60-frame loop)."""
    hx, hy = HUT
    c[hy, hx + 1] = I['lamp']                                     # lit hut windows (the hut itself is dark)
    c[hy, hx + 3] = I['lamp']
    # cycle 5 (auditor c4: an evenly spaced string of beads): two rope teams only, irregular, one blinking
    for k, y in enumerate((90, 81)):
        x = hornli_x(y) - 2 - k
        if k == 1:
            headlamp(c, PA, x, y, f + 12 * k, on_frames=(0, 1, 2, 3), period=5, colour='lamp')
        else:
            c[y, x] = I['lamp']


def frame(f, night):
    c = np.zeros((H, W), np.int16)
    sky(c, night, f)
    mark('sky', c)
    clouds_back(c, f, night)
    far_ranges(c, night)
    matterhorn(c, night)
    mark('hero', c)
    if not night:
        banner(c, f)
        mark('banner', c)
    riffelhorn(c, night)
    right_slope(c)
    # pixlib despeckle on the land above the lake (never on stars, clouds, the hut or lamps)
    keep = np.isin(c, [I[n] for n in ('sky0', 'sky1', 'sky2', 'sky3', 'sky4', 'cl0', 'cl1', 'cl2', 'cl3',
                                       'star', 'moon', 'hut', 'lamp')])
    land = ~keep
    land[LIP + 3:] = False
    hx, hy = HUT
    land[hy - 5:hy + 3, hx - 4:hx + 10] = False
    despeckle(c, mask=land)
    mark('crag', c)
    if night:
        headlamps(c, f)
        mark('lamps', c)
    lt = lake_lip(c, night, f)
    mark('lip', c)
    shore = lake(c, lt, night, f)
    mark('lake', c)
    near_shore(c, shore, night)
    mark('shore', c)
    if not night:
        choughs(c, f)
        mark('choughs', c)
    return c


class MatterhornScene:
    """export_scene adapter: .P.cols (the set's palette as RGB tuples) and .frame(fi)."""
    class _P:
        pass

    def __init__(self, tod):
        self.night = tod == 'night'
        self.P = self._P()
        self.P.cols = [hexrgb((NIGHT if self.night else DAY)[n]) for n in NAMES]

    def frame(self, fi):
        return frame(fi, self.night)


def choughs(c, f):
    """A small flock of alpine choughs crossing left to right (pixlib draw_birds: off-screen at the seam)."""
    draw_birds(c, I['rh3'], f, NF, 78, flock=((0, 0), (-9, 4), (-17, -2)), x_from=-30, x_to=W + 30)


def banner(c, f):
    """Banner cloud in the lee (right) of the summit (ref-2, ref-5). Cycle 5 (lead review c4: a flat strip):
    a ragged plume that leaves the summit block thick and lumpy, tapers downwind with a wavering top and an
    uneven, shaded underside, and tears into two lumps of decreasing size. It stands in place and puffs:
    a swell runs along it twice per loop, the torn lumps drift out over half a loop and re-form (periodic in NF)."""
    L = 40
    ph = (f * 2 % NF) / NF
    puff_at = ph * L
    topn = vnoise(L + 8, 3, 142, 1.6)
    botn = vnoise(L + 8, 5, 143, 1.2)
    for p in range(L):
        x = 200 + p
        s = p / L
        mid = 43 + (p * 5) // L                                # the plume sinks a little downwind
        th = 6.5 * (1 - s) ** 0.9 + topn[p] * (1 - s)          # tapering, ragged top
        if abs(p - puff_at) < 3:
            th += 1
        top = int(round(mid - th * 0.6))
        g = (p // 4) * 4
        thg = 6.5 * (1 - g / L) ** 0.9
        bot = int(round(43 + (g * 5) // L + thg * 0.4 + botn[g] * (1 - g / L)))   # underside in 4-px steps (no drips)
        bot = max(bot, int(round(mid)))
        if bot - top < 1:
            bot = top + 1                                       # never one row (no hairline)
        for y in range(top, bot + 1):
            d = y - top
            nm = 'cl0' if d <= 1 else ('cl1' if y < bot else 'cl2')
            if bot - top <= 2:
                nm = 'cl1' if y == bot else 'cl0'
            c[y, x] = I[nm]
    # torn lumps leaving the tail: each 2-3 rows, drifting out over half a loop, then re-forming
    for s_, (oy, w0, h0) in enumerate(((-1, 7, 3), (2, 5, 2))):
        pp = ((f * 2 + s_ * NF // 2) % (NF * 2)) / (NF * 2.0)
        x0 = 244 + s_ * 4 + int(pp * 12)
        w = max(3, w0 - int(pp * (w0 - 3)))
        y0 = 47 + oy + int(pp * 2)
        hh = h0 if pp < 0.6 else 2
        for i in range(w):
            e = min(i, w - 1 - i)
            t0 = y0 - (hh - 1) + (0 if e >= 1 else 1)
            for y in range(t0, y0 + 1):
                c[y, x0 + i] = I['cl1' if y == y0 and hh > 2 else 'cl0']


# ------------------------------------------------------------------ output + checks
def to_img(c, night, scale=SCALE):
    rgb = lut(NIGHT if night else DAY)[c]
    im = Image.fromarray(rgb, 'RGB')
    return im.resize((W * scale, H * scale), Image.NEAREST)


def measures(path_app, pal):
    a = np.asarray(Image.open(path_app).convert('RGB')).astype(int)
    cols = {tuple(v) for v in a.reshape(-1, 3)}
    blocks = a.reshape(H, 4, W, 4, 3)
    nonuni = int((blocks != blocks[:, :1, :, :1, :]).any(axis=(1, 3, 4)).sum())
    allowed = {hexrgb(v) for v in pal.values()}
    off = sum(1 for col in cols if col not in allowed)
    return len(cols), nonuni, off


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--no-loop', action='store_true')
    ap.add_argument('--export', default=None, help='also write the app layer folder (summit-pixel-layers/1) here')
    ap.add_argument('--check', action='store_true', help='with --export: recompose every loop frame from the files')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.export:
        res = export_scene(lambda tod: MatterhornScene(tod), {'noon': 'noon', 'night': 'night'}, a.export, NF,
                           1000 // FPS, check=a.check)
        print('export', a.export, 'differing pixels per set (recomposed from the files):', res)
    for hh, night in (('12.00', False), ('21.00', True)):
        c = frame(0, night)
        to_img(c, night, 1).save(os.path.join(a.out, 'matterhorn-h%s-native.png' % hh))
        p = os.path.join(a.out, 'matterhorn-h%s-app.png' % hh)
        to_img(c, night).save(p)
        print('h%s colours=%d nonuniform4x4=%d offpalette=%d' % ((hh,) + measures(p, NIGHT if night else DAY)))
    if a.no_loop:
        return
    for night, name in ((False, 'b-pixel-matterhorn-loop.gif'), (True, 'b-pixel-matterhorn-night-loop.gif')):
        frames = [frame(f, night) for f in range(NF + 1)]
        seam = int((frames[NF] != frames[0]).sum())
        steps = [int((frames[i + 1] != frames[i]).sum()) for i in range(NF)]
        print(name, 'seam pixels (frame N vs 0) =', seam, 'seam step (last->first) =', steps[-1], 'max step change =', max(steps))
        pal = lut(NIGHT if night else DAY)
        flat = pal.reshape(-1).tolist() + [0] * (768 - pal.size)
        ims = []
        for c in frames[:NF]:
            im = Image.fromarray(c.astype(np.uint8), 'P')
            im.putpalette(flat)
            ims.append(im.resize((W * SCALE, H * SCALE), Image.NEAREST))
        ims[0].save(os.path.join(a.out, name), save_all=True, append_images=ims[1:],
                    duration=100, loop=0, optimize=False, disposal=1)


if __name__ == '__main__':
    main()
