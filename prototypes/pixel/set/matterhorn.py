"""Matterhorn from the NE shore of the Riffelsee (2,758 m), looking west, in the board pixel style.

Native canvas 320x205; every pixel is an index into one named palette whose colours are
keyframed per time of day (noon = a clear August day, the climb's season; night = the
moonlit night of the climb, headlamps leaving the Hornli hut, the real start is 02:45).
Scaled x4 nearest-neighbour to the 1280x820 app crop.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/matterhorn.py --out <dir> [--no-loop]
"""
import argparse, math, os
import numpy as np
from PIL import Image

W, H, SCALE = 320, 205, 4
FPS, NF = 10, 60                       # 6 s loop at 10 fps
LIP = 128                              # far lake lip (the water starts below it)
NEAR = 166                             # mean top of the near shore

# ------------------------------------------------------------------ palette (48 names)
NAMES = ('sky0 sky1 sky2 sky3 sky4 cl0 cl1 cl2 cl3 far0 far1 far2 mr0 mr1 mr2 mr3 mrN0 mrN1 '
         'snL0 snL1 snN0 snN1 rh0 rh1 rh2 rh3 rh4 sc0 sc1 tf0 tf1 tf2 tf3 sl0 sl1 sl2 '
         'wa0 wa1 wa2 wa3 cg0 cg1 stem hut lamp star moon jacket').split()
I = {n: i for i, n in enumerate(NAMES)}
DAY = dict(
    sky0='#2a5fae', sky1='#3570bd', sky2='#4383cb', sky3='#5b98d6', sky4='#82b2de',
    cl0='#ffffff', cl1='#e4ecf5', cl2='#c0cee1', cl3='#9aaecb',
    far0='#e2e9f2', far1='#98a6c1', far2='#7887a6',
    mr0='#bba591', mr1='#8e7d72', mr2='#6a5e59', mr3='#4b4247',
    mrN0='#6b7491', mrN1='#4d5571',
    snL0='#fbfaf5', snL1='#dce1ea', snN0='#c2d0e6', snN1='#9db0d1',
    rh0='#7e836b', rh1='#4c4e43', rh2='#34372f', rh3='#222520', rh4='#6f4b33',
    sc0='#9d9a8a', sc1='#706e61',
    tf0='#aaa65a', tf1='#808341', tf2='#5b6331', tf3='#3a4123',
    sl0='#bcc0b1', sl1='#8f9586', sl2='#5f675d',
    wa0='#6f9db1', wa1='#3e7186', wa2='#2a5466', wa3='#1b3a48',
    cg0='#fbfaf2', cg1='#cdcfc2', stem='#8a7b49',
    hut='#ebe6da', lamp='#ffd27a', star='#f4f0dc', moon='#f3eed2', jacket='#d8402c')
NIGHT = dict(
    sky0='#050913', sky1='#0a1124', sky2='#0f1a34', sky3='#162545', sky4='#1f3156',
    cl0='#5d6b92', cl1='#48557c', cl2='#363f63', cl3='#272f4c',
    far0='#8693ba', far1='#3e496d', far2='#2e3757',
    mr0='#666e94', mr1='#4b5277', mr2='#393f60', mr3='#292d47',
    mrN0='#2d3351', mrN1='#21263f',
    snL0='#b9c4e6', snL1='#8e9ac4', snN0='#6f7ba8', snN1='#535e88',
    rh0='#3b4151', rh1='#272c37', rh2='#1b1f28', rh3='#12151c', rh4='#2d2731',
    sc0='#4a4e60', sc1='#33374a',
    tf0='#3a4034', tf1='#2a3027', tf2='#1e231d', tf3='#131712',
    sl0='#5d6474', sl1='#434a59', sl2='#2e3440',
    wa0='#2f4066', wa1='#1d2a48', wa2='#141f38', wa3='#0c1428',
    cg0='#b9c0d6', cg1='#8890a8', stem='#2e3126',
    hut='#3a3f52', lamp='#ffd27a', star='#f4f0dc', moon='#f3eed2', jacket='#5a2a30')

# reflection: each colour mirrors one step darker / bluer (no new colours)
REFL = dict(sky0='wa2', sky1='wa1', sky2='wa1', sky3='wa0', sky4='wa0',
            cl0='cl1', cl1='cl2', cl2='cl3', cl3='wa0', far0='far1', far1='far2', far2='wa1',
            mr0='mr1', mr1='mr2', mr2='mr2', mr3='mr2', mrN0='mrN1', mrN1='rh3',
            snL0='snL1', snL1='snN0', snN0='snN1', snN1='far2',
            rh0='rh1', rh1='rh2', rh2='rh3', rh3='rh3', rh4='rh1', sc0='sc1', sc1='rh2',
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
         (183, 64), (187, 56), (190, 49), (192, 44), (193, 41), (194, 39), (196, 38), (198, 39),
         (199, 41), (201, 42), (203, 45), (205, 50), (208, 55), (212, 61), (217, 68), (223, 75),
         (230, 82), (238, 88), (247, 94), (257, 100), (269, 105), (284, 109), (300, 113), (320, 117)]
mx, my = zip(*M_PTS)
M_TOP = np.interp(XS, mx, my)
M_TOP = np.where(XS < 118, 999, M_TOP)
jit = vnoise(W, 3, 11, 1.2)
M_TOP = np.where((XS > 208) | (XS < 186), M_TOP + jit, M_TOP).round().astype(int)


def hornli_x(y):           # the Hornli ridge: the edge between the lit east face and the shaded north face
    return int(round(np.interp(y, [40, 55, 70, 85, 100, 118], [198, 203, 209, 217, 227, 239])))


HUT = (226, 99)            # Hornli hut + Belvedere at the ridge foot (notes: x 875/1600, y 517/900)

FAR_R = [(226, 108), (236, 102), (246, 99), (255, 97), (262, 93), (268, 91), (274, 94), (281, 91),
         (288, 86), (294, 82), (299, 80), (304, 82), (310, 87), (316, 90), (320, 91)]  # Ober Gabelhorn / Dent Blanche
FAR_L = [(96, 114), (110, 110), (122, 108), (134, 110), (146, 107), (156, 104), (166, 106)]   # Theodul shoulders
RH_PTS = [(0, 26), (5, 22), (10, 21), (15, 16), (22, 14), (27, 10), (36, 9), (44, 8), (49, 9), (53, 12), (58, 13),
          (62, 18), (65, 24), (68, 25), (72, 32), (77, 39), (84, 49), (90, 57), (96, 62), (105, 72), (115, 82), (126, 92),
          (138, 101), (150, 109), (162, 116), (174, 122), (186, 126), (196, 128)]               # Riffelhorn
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
    # flat bands darkest at the top; band edges undulate; dither only in a 4-row seam below row 70
    stops = [0, 24, 50, 80, 104]          # band tops for sky0..sky4
    und = [vnoise(W, 23, 200 + k, 1.4) for k in range(5)]
    for x in range(W):
        tops = [s + (und[k][x] if k else 0) for k, s in enumerate(stops)]
        for y in range(H):
            b = sum(1 for tp in tops if y >= tp) - 1
            n = b
            if b + 1 <= 4 and stops[b + 1] >= 74 and y >= tops[b + 1] - 4:
                t = (y - (tops[b + 1] - 4) + 0.5) / 4
                if BAY[y % 4][x % 4] < t * 0.9:
                    n = b + 1
            c[y, x] = I['sky%d' % n]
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


BANK = [cloud_mask(46, 18, 21), cloud_mask(32, 14, 22), cloud_mask(38, 15, 23)]
DRIFT = [cloud_mask(30, 12, 31), cloud_mask(22, 10, 32), cloud_mask(16, 6, 33)]
STRIP = 420                                     # drift wrap length (art px); offset = STRIP*f/NF


def clouds_back(c, f, night):
    if not night:
        # midday cumulus building over the Zmutt / Dent Blanche ridges (ref-4, ref-2): behind the far range
        stamp_cloud(c, BANK[0], 252, 72, night)
        stamp_cloud(c, BANK[1], 286, 78, night)
        stamp_cloud(c, BANK[2], 128, 92, night)
    # fair-weather clouds at altitude: still in the loop (a 6 s loop cannot carry a believable drift);
    # the motion lives in the banner cloud, the water and the choughs
    off = 0
    for m, x, y in ((DRIFT[0], 90, 30), (DRIFT[1], 172, 12)):
        if night and m is not DRIFT[0]:
            continue
        xx = (x + off) % STRIP - 50
        stamp_cloud(c, m, xx, y, night, wrap=STRIP)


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
                c[y, x] = I['mr2'] if y < 50 else I['mr1']
            elif north[y, x]:
                c[y, x] = I['snN0'] if y < 96 else I['snN1']
    # east face: rock with a broken lattice of snow on near-horizontal beds (ref-1, ref-3),
    # summit block darker, more snow on the lower face; beds dip gently right.
    blob = vnoise2(W, H, 6, 3, 101)
    blob2 = vnoise2(W, H, 3, 2, 102)
    bare = vnoise2(W, H, 14, 9, 106)                      # larger bare-rock areas
    per = vnoise2(W, H, 20, 12, 107)                      # bed spacing varies across the face
    for y in range(40, LIP + 2):
        for x in range(W):
            if not east[y, x]:
                continue
            ph = y - 0.2 * (x - 190) + 3.5 * blob2[y, x] + 6 * per[y, x]
            bed = ph % 4.8
            thr = 0.62 - 0.25 * min(1.0, max(0.0, (y - 70) / 35.0))
            if y < 50:
                thr = 0.72
            if bare[y, x] < 0.32:
                thr += 0.25
            if bed < 1.05 and blob[y, x] > thr:
                c[y, x] = I['snL0'] if blob[y, x] > thr + 0.08 or y > 90 else I['snL1']
            elif bed < 2.05 and blob[y, x] > thr + 0.05 and c[y - 1, x] == I['snL0']:
                c[y, x] = I['mr3']                                    # shadow under the ledge
            elif y >= 50 and blob2[y, x] < 0.2:
                c[y, x] = I['mr2']                                    # darker rock patches
            elif y < 50 and blob2[y, x] > 0.78:
                c[y, x] = I['mr1']                                    # warm facets on the summit block
    # snow couloirs falling from the Hornli ridge down-left across the face (diagonal, 1-2 px)
    for (yy, ln) in ((56, 10), (66, 15), (78, 17), (90, 12)):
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
            if x < 186 and x % 3 == 0 and east[y + 1, x]:
                c[y + 1, x] = I['snL0']
    # Hornli ridge crest: a crisp lit edge with snow knots
    for y in range(40, LIP + 2):
        x = hornli_x(y)
        if M[y, x - 1]:
            c[y, x - 1] = I['snL0'] if y % 7 in (0, 1) else I['mr0']
    # north face: snow in shade broken by irregular rock outcrops (islands, not streaks)
    nb = vnoise2(W, H, 4, 3, 103)
    nb2 = vnoise2(W, H, 2, 2, 105)
    for y in range(44, LIP + 2):
        hx = hornli_x(y)
        for x in range(hx, W):
            if not north[y, x]:
                continue
            v = 0.75 * nb[y, x] + 0.25 * nb2[y, x]
            if v > 0.74:
                c[y, x] = I['mrN1']
            elif v > 0.64:
                c[y, x] = I['mrN0']
    for y in range(40, LIP + 2):          # the shaded strip just under the crest
        x = hornli_x(y)
        if north[y, x]:
            c[y, x] = I['mrN0']
    # glaciers at the foot (Furgg glacier, the Hornli shoulder snow) seen just above the lip
    gl = 115 + vnoise(W, 9, 77, 3) + vnoise(W, 3, 78, 0.8)
    gn = vnoise2(W, H, 7, 3, 104)
    for x in range(140, 236):
        for y in range(gl[x], LIP + 2):
            if east[y, x] or (north[y, x] and y > 112):
                c[y, x] = I['snL0'] if y - gl[x] < 3 else I['snL1']
                if y - gl[x] >= 3 and gn[y, x] < 0.4:
                    c[y, x] = I['mr2']                      # moraine rock showing through
    # Hornli hut + Hotel Belvedere: a pale block with a dark roof and dark windows, on rock
    hx, hy = HUT
    for dx in range(-1, 5):
        c[hy + 1, hx + dx] = I['mr3']
    for dx in range(4):
        c[hy, hx + dx] = I['hut']
        c[hy - 1, hx + dx] = I['hut'] if dx < 3 else I['mr3']
        c[hy - 2, hx + dx] = I['mr3'] if dx < 3 else c[hy - 2, hx + dx]
    c[hy, hx + 1] = I['mr2']
    return M


def riffelhorn(c, night):
    t = top_of(RH_PTS, 51, 1.2, 2)
    r = np.random.default_rng(9)
    mask = np.zeros((H, W), bool)
    for x in range(W):
        if t[x] < H:
            mask[t[x]:LIP + 3, x] = True
    # facets: vertical buttresses and gullies; lit from the south (left), shaded right faces
    fb = vnoise2(W, H, 5, 20, 52)
    fs = vnoise2(W, H, 2, 6, 54)
    for y in range(H):
        for x in range(W):
            if not mask[y, x]:
                continue
            d = y - t[x]
            v = fb[y, x] * 0.8 + fs[y, x] * 0.2
            n = 'rh1' if v > 0.64 else ('rh3' if v < 0.24 else 'rh2')
            if d < 2 and x < 60:
                n = 'rh1'
            c[y, x] = I[n]
    # strata ledges dipping to the right, with lit tops (serpentinite beds)
    for k in range(32):
        y0 = int(r.integers(14, 116))
        xs = np.where(mask[y0])[0]
        if xs.size < 6:
            continue
        x0 = int(r.integers(xs[0], xs[-1]))
        ln = int(r.integers(3, 15))
        slope = int(r.integers(2, 6))
        for i in range(ln):
            x, y = x0 + i, y0 + i // slope
            if not (x < W and mask[y + 1, x]):
                break
            c[y, x] = I['rh3']
            if mask[y - 1, x] and i % 4:
                c[y - 1, x] = I['rh1']
    # rust streaks and pale lichen patches (ref-1, ref-4)
    for k in range(12):
        x, y = int(r.integers(4, 140)), int(r.integers(20, 105))
        if mask[y, x]:
            for i in range(int(r.integers(3, 7))):
                if mask[y + i, x]:
                    c[y + i, x] = I['rh4']
    for k in range(10):
        x, y = int(r.integers(2, 150)), int(r.integers(14, 110))
        if mask[y, x]:
            for dx, dy in ((0, 0), (1, 0), (2, 0)):
                if mask[y + dy, x + dx]:
                    c[y + dy, x + dx] = I['rh0']
    # scree and turf at its foot (ref-4, ref-5)
    sk = 121 + vnoise(W, 5, 53, 2)
    sn = vnoise2(W, H, 6, 2, 55)
    for x in range(0, 200):
        for y in range(max(t[x], sk[x] + (x - 100) // 12 if x > 100 else sk[x]), LIP + 3):
            if mask[y, x]:
                v = sn[y, x]
                c[y, x] = I['sc0'] if v > 0.7 else (I['sc1'] if v > 0.5 else I['tf1'])
    return mask


def right_slope(c):
    t = top_of(RS_PTS, 61, 1.0, 3)
    for x in range(W):
        for y in range(max(0, t[x]), LIP + 3):
            if y - t[x] == 0:
                c[y, x] = I['tf0']
            else:
                c[y, x] = I['tf1'] if (x // 5 + y // 2) % 6 else I['tf2']
    # a few grey boulders on the slope
    for (x, y) in ((276, 123), (296, 118), (308, 116)):
        for dx in range(3):
            c[y, x + dx] = I['sc0']
            c[y + 1, x + dx] = I['sc1']


def lake_lip(c, night, f):
    # the far shore: a low irregular lip of turf and grey-brown rock with boulders
    lt = LIP - 1 + vnoise(W, 9, 71, 1.6) + vnoise(W, 3, 72, 0.6)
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
    if not night:
        # two hikers on the far shore path (1.75 m at ~150 m = 5 art px)
        for (x, col) in ((241, 'jacket'), (246, 'sky1')):
            y = lt[x] - 1
            c[y - 4, x] = I['mr0']                       # head
            for k in (1, 2):
                c[y - 4 + k, x] = I[col]
            c[y - 1, x] = I['mr3']
            c[y, x] = I['mr3']
    return lt


def lake(c, lt, night, f):
    refl = NIGHT_REFL if night else REFL
    rmap = np.array([I[refl[n]] for n in NAMES])
    shore = NEAR + vnoise(W, 13, 81, 2.5) + vnoise(W, 4, 82, 1)
    for x in range(W):
        for y in range(lt[x] + 1, H):
            sy = 2 * lt[x] - y + 1
            if sy < 0:
                c[y, x] = I['wa2']
                continue
            # breeze ripples grow toward the viewer: whole-pixel horizontal wobble, periodic in the loop
            dep = y - LIP
            amp = 0 if dep < 22 else 1
            ph = math.sin(2 * math.pi * (y / 7.0 + f / NF * 2))
            sx = min(W - 1, max(0, x + (int(round(ph)) if amp else 0)))
            c[y, x] = rmap[c[sy, sx]]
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
    # sedge tufts: short vertical strokes, darker, grouped (no speckle)
    for k in range(90):
        x = int(r.integers(0, W))
        y = int(shore[x] + r.integers(3, 36))
        if y >= H - 1:
            continue
        hgt = int(r.integers(2, 5))
        for i in range(hgt):
            if y - i > shore[x]:
                c[y - i, x] = I['tf0'] if i == hgt - 1 else I['tf2']
        if x + 1 < W and y - 1 > shore[x + 1]:
            c[y - 1, x + 1] = I['tf2']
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
                c[y, x] = I[top_n] if d < 2 else (I[mid_n] if x < 58 else I[side_n])
            if 0 < i < len(tt) - 1 and x in (21, 44):
                for y in range(tt[i] + 3, min(H, tt[i] + 9)):
                    c[y, x] = I[side_n]
    slab([(0, 172), (18, 168), (40, 167), (58, 172), (70, 180), (76, 190), (80, 205)], 'sl0', 'sl1', 'sl2')
    # boulders on the near shore (0.5-2 m), each sitting in the turf with a dark contact row
    def boulder(x0, y0, w, h):
        for x in range(x0, x0 + w):
            e = abs((x - x0) - w / 2) / (w / 2)
            top = y0 + int(round(e * e * h * 0.6))
            for y in range(top, y0 + h):
                lit = (x - x0) < w * 0.45
                n = 'sl0' if y - top < 2 and lit else ('sl1' if lit or y - top < 2 else 'sl2')
                c[y, x] = I[n]
            if y0 + h < H:
                c[y0 + h, x] = I['tf3']
    boulder(226, 164, 15, 8)
    boulder(290, 177, 22, 13)
    boulder(103, 190, 12, 7)
    # cotton grass (Eriophorum scheuchzeri, ref-1, ref-2): thin stems, drooping white tufts, in clumps
    def clump(cx, base, n, hmin, hmax, seed):
        q = np.random.default_rng(seed)
        for k in range(n):
            x = cx + int(q.integers(-10, 11))
            b = min(H - 1, base + int(q.integers(-3, 3)))
            hgt = int(q.integers(hmin, hmax))
            lean = int(q.choice([-1, 0, 0, 1]))
            for i in range(hgt):
                xx = x + (lean if i > hgt * 0.55 else 0)
                c[b - i, xx] = I['stem']
            hx, hy = x + lean, b - hgt
            shape = int(q.integers(0, 3))
            # a fluffy tuft, 3 px wide, hanging a little to the lean side
            cells = [(-1, 0), (0, 0), (1, 0), (-1, -1), (0, -1), (1, -1), (0, -2)]
            if shape == 1:
                cells += [(-1, -2), (2, 0)]
            elif shape == 2:
                cells += [(1, -2), (-2, -1)]
            for (dx, dy) in cells:
                c[hy + dy, hx + dx] = I['cg0']
            c[hy + 1, hx] = I['cg1']                                    # the drooping, shaded underside
            c[hy + 1, hx + (1 if lean >= 0 else -1)] = I['cg1']
            # sedge blades at the foot
            for (dx, dh) in ((-1, 3), (1, 4), (-2, 2), (2, 2)):
                for j in range(dh):
                    c[b - j, x + dx] = I['tf2'] if j < dh - 1 else I['tf1']
    clump(124, 186, 12, 9, 16, 1)
    clump(166, 180, 8, 7, 13, 2)
    clump(194, 197, 14, 10, 18, 3)
    clump(254, 190, 8, 8, 14, 4)
    clump(146, 203, 8, 11, 17, 5)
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


def headlamps(c):
    """Rope teams leaving the Hornli hut, strung up the lower Hornli ridge (the climb starts 02:45)."""
    hx, hy = HUT
    c[hy, hx] = I['lamp']                                         # lit hut windows
    c[hy, hx + 2] = I['lamp']
    for y in (95, 92, 91, 87, 83, 82, 78):
        x = hornli_x(y) - 2
        c[y, x] = I['lamp']


def frame(f, night):
    c = np.zeros((H, W), np.int16)
    sky(c, night, f)
    clouds_back(c, f, night)
    far_ranges(c, night)
    matterhorn(c, night)
    if not night:
        banner(c, f)
    if night:
        headlamps(c)
    riffelhorn(c, night)
    right_slope(c)
    lt = lake_lip(c, night, f)
    shore = lake(c, lt, night, f)
    near_shore(c, shore, night)
    if not night:
        choughs(c, f)
    return c


def choughs(c, f):
    """A small flock of alpine choughs crossing left to right, off-screen at the loop seam."""
    span = W + 60
    for k, (dx, dy) in enumerate(((0, 0), (-9, 4), (-17, -2))):
        x = -30 + (f * span) // NF + dx
        y = 78 + dy + (1 if ((f + k * 3) // 4) % 2 else 0)
        up = ((f + k * 2) // 2) % 2 == 0
        pts = [(0, 0), (1, 0), (-1, -1 if up else 1), (2, -1 if up else 1)]
        for (px, py) in pts:
            if 0 <= x + px < W:
                c[y + py, x + px] = I['rh3']


def banner(c, f):
    """Banner cloud streaming from the lee (right) of the summit: puffs drift out and re-form (periodic)."""
    L, n = 28, 6
    for i in range(n):
        p = (f * L // NF + i * L // n) % L               # 0..L-1 along the plume
        x = 201 + p
        y = 43 + p // 6
        rad = 4 - p // 8
        if rad < 1:
            continue
        for dy in range(-rad, 1):
            for dx in range(-rad - 1, rad + 2):
                if dx * dx / ((rad + 1.2) ** 2) + dy * dy / (rad ** 2) <= 1.0:
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < W:
                        nm = 'cl2' if dy == 0 and rad > 1 else ('cl1' if dx > rad // 2 and dy > -rad // 2 else 'cl0')
                        c[yy, xx] = I[nm]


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
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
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
        print(name, 'seam pixels (frame N vs 0) =', seam, 'max step change =', max(steps))
        pal = lut(NIGHT if night else DAY)
        flat = pal.reshape(-1).tolist() + [0] * (768 - pal.size)
        ims = []
        for c in frames[:NF]:
            im = Image.fromarray(c.astype(np.uint8), 'P')
            im.putpalette(flat)
            ims.append(im.resize((W * SCALE, H * SCALE), Image.NEAREST))
        ims[0].save(os.path.join(a.out, name), save_all=True, append_images=ims[1:],
                    duration=1000 // FPS, loop=0, optimize=False, disposal=1)


if __name__ == '__main__':
    main()
