"""Everest from Kala Patthar (5,602 m), detailed pixel art in the board style.

Native canvas 320x205, one indexed palette per time of day, scaled x4 nearest-neighbour to 1280x820.
The view (refs in overnight-runs/summit/references/everest): Changtse and the Lho La on the left, the
broad white West Shoulder in front, Everest's dark summit pyramid with the Yellow Band and a plume
streaming east, the fluted Nuptse wall on the right (nearer, so it stands taller), the Khumbu Icefall
tumbling out of the Western Cwm onto the rubble-grey Khumbu Glacier with base-camp tents, a flat sea of
cloud filling the valley below, and Kala Patthar's dark angular crest with the flag-wrapped summit cairn.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/everest.py --out <dir> [--loop]
"""
import json, math, os, sys
import numpy as np
from PIL import Image

W, H, SCALE = 320, 205, 4
FPS, LOOP_S = 12, 6
NF = FPS * LOOP_S
PEAK = 'everest'

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16

# ---------------------------------------------------------------- palettes (light -> dark ramps)
PAL = {
    'day': dict(
        sky=['#1c3794', '#2647a6', '#3157b5', '#3d68c2', '#4b7acb'],
        sun='#fffbea',
        cloud=['#ffffff', '#e3eaf4', '#c0cee2', '#9cafcb'],
        snow=['#f6f8fc', '#d7e1f0', '#aebedb', '#8899c0'],
        far=['#e4ebf6', '#b8c6df', '#8e9bbd'],
        pyr=['#6a5f6c', '#4d4453', '#372f3e', '#262030'],
        band=['#b5a07e', '#8e7c64'],
        grey=['#9a93a0', '#7a7483', '#5d5867', '#46424f'],
        rubble=['#8f8880', '#706a65', '#55504d'],
        fg=['#8a7d70', '#6a5f56', '#4f4741', '#38322f', '#24201f'],
        cairn=['#c9c4ba', '#a29d94', '#77726c'],
        flag=['#3567c4', '#e3eaf4', '#c9423a', '#3a9a58', '#e6c447'],
        string='#d8d0bc', pole=['#7a5638', '#4f4741'],
        tent=['#f0a430', '#c9423a'],
        jacket=['#c9423a', '#3567c4'], dark='#24201f',
        star='#ffffff', lamp='#ffffff', glow='#f0a430',
    ),
    'night': dict(
        sky=['#03051a', '#070b27', '#0b1234', '#101a41', '#17244f'],
        sun='#f3efd9',
        cloud=['#6e7ba3', '#57638b', '#434e75', '#323b5e'],
        snow=['#c2cdeb', '#98a6d3', '#7181b5', '#525f92'],
        far=['#8f9dc8', '#6f7eb0', '#525f94'],
        pyr=['#2f2c43', '#252338', '#1c1a2c', '#141322'],
        band=['#4f4b5e', '#3e3b4e'],
        grey=['#4a4f70', '#3c4062', '#303452', '#252843'],
        rubble=['#34385a', '#292d4a', '#20233c'],
        fg=['#2c2a3a', '#232130', '#1b1926', '#14121d', '#0c0b13'],
        cairn=['#4a4f70', '#3c4062', '#303452'],
        flag=['#283e72', '#57638b', '#5a2c3a', '#284a44', '#6b5d3c'],
        string='#5a5a6e', pole=['#2a2128', '#1b1926'],
        tent=['#ffb850', '#ff8a3c'],
        jacket=['#5a2c3a', '#283e72'], dark='#0c0b13',
        star='#fff8e6', lamp='#fff1a8', glow='#ffb850',
    ),
}
PROTECT = {'sun', 'lamp', 'glow', 'star', 'tent', 'flag', 'jacket'}


def hexrgb(h):
    n = int(h[1:], 16)
    return (n >> 16 & 255, n >> 8 & 255, n & 255)


class Palette:
    def __init__(self, spec):
        self.cols, self.idx = [], {}
        for k, v in spec.items():
            for j, c in enumerate(v if isinstance(v, list) else [v]):
                rgb = hexrgb(c)
                if rgb not in self.cols:
                    self.cols.append(rgb)
                self.idx[(k, j)] = self.cols.index(rgb)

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


def vnoise2(seed, n=256):
    """2-D value noise on an integer lattice (smoothstep), for patches that are not parallel stripes."""
    p = rng(seed).random((n, n))

    def f(x, y):
        xi, yi = int(math.floor(x)), int(math.floor(y))
        tx, ty = x - xi, y - yi
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a, b = p[yi % n, xi % n], p[yi % n, (xi + 1) % n]
        c, d = p[(yi + 1) % n, xi % n], p[(yi + 1) % n, (xi + 1) % n]
        return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty
    return f


def prof(pts, jag_seed=None, jag=0.0, step=3.0):
    """Piecewise-linear ridge through hand-placed points (traced from ref-1/ref-2), with angular jags."""
    xs = np.arange(W) + 0.5
    px, py = zip(*pts)
    y = np.interp(xs, px, py)
    if jag_seed is not None:
        r = rng(jag_seed)
        knots = np.arange(-step, W + 2 * step, step)
        knots = knots + r.random(len(knots)) * step * 0.6
        knots.sort()
        off = (r.random(len(knots)) - 0.5) * 2 * jag
        y = y + np.interp(xs, knots, off)
    return y


# ---------------------------------------------------------------- geometry (native pixels)
SX, SY = 206, 35                       # Everest summit: 64 % of the width
FAR = prof([(0, 104), (20, 91), (40, 78), (51, 70), (56, 68), (61, 71), (66, 75), (80, 88), (91, 96),
            (100, 89), (106, 86), (113, 92), (126, 101), (150, 104), (180, 104)], 11, 0.8, 4)
EVE = prof([(160, 96), (178, 70), (188, 56), (197, 44), (203, 37), (SX, SY), (210, 36), (216, 41),
            (221, 44), (226, 45), (232, 50), (242, 57), (252, 63), (270, 72)], 12, 0.6, 3)
WSH = prof([(96, 130), (110, 108), (124, 92), (138, 78), (150, 66), (158, 58), (162, 55), (166, 57),
            (176, 64), (190, 74), (202, 83), (212, 92), (218, 104), (224, 130)], 13, 0.7, 3)
NUP = prof([(196, 140), (208, 110), (218, 92), (228, 74), (237, 64), (247, 60), (258, 56), (270, 49),
            (281, 41), (290, 33), (296, 29), (300, 28), (305, 31), (311, 35), (320, 38)], 14, 0.8, 3)
FG = prof([(0, 166), (18, 160), (36, 155), (52, 151), (62, 149), (76, 149), (90, 152), (110, 159),
           (135, 165), (165, 169), (200, 170), (235, 167), (262, 164), (290, 162), (320, 164)], 15, 1.3, 5)
GLAC_TOP = 136                         # valley floor (glacier, moraines) starts here
CAIRN = (69, 148)                      # base centre of the summit cairn


# ---------------------------------------------------------------- painters
def paint_sky(P, img):
    ramp = P.ramp('sky')
    n = len(ramp) - 1
    xs = np.arange(W) + 0.5
    bounds = [14 + k * 22 + 1.6 * np.sin(xs * 0.029 + k * 1.7) for k in range(n)]
    for y in range(H):
        row = np.zeros(W, dtype=int)
        for k, b in enumerate(bounds):
            row += (y + 0.5 >= b)
        out = np.array(ramp)[np.minimum(n, row)]
        for k, b in enumerate(bounds):            # 3-row ordered seam between flat bands only
            seam = np.abs(y + 0.5 - b) < 1.5
            f = (y + 0.5 - (b - 1.5)) / 3
            out = np.where(seam, np.where(f > BAYER[y & 3][np.arange(W) & 3], ramp[k + 1], ramp[k]), out)
        img[y] = out


def disc(img, P, cx, cy, r, key, crescent=False):
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if 0 <= x < W and 0 <= y < H and math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= r:
                if crescent and math.hypot(x + 0.5 - cx + r * 0.45, y + 0.5 - cy + r * 0.3) < r * 0.85:
                    continue
                img[y, x] = P(key)


def fill_massif(img, z, zval, ridge, shade_fn):
    for x in range(W):
        top = int(math.ceil(ridge[x] - 0.5))
        for y in range(max(0, top), GLAC_TOP + 14):
            c = shade_fn(x, y, y - ridge[x])
            if c is not None:
                img[y, x] = c
                z[y, x] = zval


def make_static(P, night):
    img = np.zeros((H, W), dtype=np.int16)
    z = np.zeros((H, W), dtype=np.int16)
    paint_sky(P, img)
    if night:
        r = rng(3)
        for _ in range(150):
            x, y = int(r.random() * W), int(r.random() * 100)
            if y < min(FAR[x], NUP[x], EVE[x], WSH[x]) - 3:
                img[y, x] = P('star') if r.random() < 0.35 else P('sky', 4)
        disc(img, P, 132, 22, 5.0, 'sun', crescent=True)
    else:
        disc(img, P, 258, 13, 5.5, 'sun')

    snow, far, pyr, band, grey = P.ramp('snow'), P.ramp('far'), P.ramp('pyr'), P.ramp('band'), P.ramp('grey')
    n1, n2, n3, n4 = vnoise(21), vnoise(22), vnoise(23), vnoise(24)
    q1, q2, q3, q4 = vnoise2(121), vnoise2(122), vnoise2(123), vnoise2(124)

    def fall(x, y, lean):
        """Across-slope coordinate: features stretch down the fall line of a face (lean = slant)."""
        return x + y * lean

    # Changtse and the Lho La: far, light, white with dark rock streaks down the fall line (ref-1, ref-2)
    def far_sh(x, y, d):
        if y > 124:
            return None
        apex = 56 if x < 84 else 106
        lit = x + 0.5 < apex
        u = fall(x, y, 0.8 if lit else -0.8)
        rock = q1(u * 0.32, y * 0.09) * 0.75 + q2(x * 0.5, y * 0.5) * 0.25
        if d < 1:
            return far[0]
        if rock > 0.64 and d > 3:
            return far[2]
        if not lit and rock > 0.52:
            return far[2]
        return far[0] if lit else far[1]
    fill_massif(img, z, 1, FAR, far_sh)

    # the left valley wall (Changri ridge): darker mid-distance rock with icy glacier tongues (ref-1 left)
    MID = prof([(0, 104), (14, 99), (26, 101), (40, 97), (55, 104), (70, 106), (88, 112), (112, 121),
                (140, 131), (170, 140)], 16, 1.0, 4)

    def mid_sh(x, y, d):
        u = fall(x, y, -0.9)
        ice = q3(u * 0.06, y * 0.045)
        if d < 1:
            return grey[1]
        if ice > 0.62 and y < 132 and d > 2:
            return snow[1] if ice > 0.7 else snow[2]
        s = q1(u * 0.2 + 40, y * 0.1)
        return grey[2] if s > 0.5 else grey[3]
    fill_massif(img, z, 1, MID, mid_sh)

    # Everest's summit pyramid: dark rock, snow only on ledges, the Yellow Band below the summit (ref-3)
    def eve_sh(x, y, d):
        if x < 160 or x > 270:
            return None
        lit = x + 0.5 < SX + (y - SY) * -0.35            # SW face (left) catches the noon sun
        by = SY + 13 + (x - SX) * 0.22                   # Yellow Band slants down to the right
        if abs(y + 0.5 - by) < 1.4 and d > 1.5:
            return band[0] if lit else band[1]
        u = fall(x, y, 0.9 if lit else -0.9)
        strata = y - (x - SX) * (0.28 if lit else -0.12)      # snow lies on the down-sloping strata ledges
        ledge = q3(x * 0.16 + 7, strata * 0.85) > 0.73
        if ledge and d > 2:
            return snow[1] if lit else snow[2]
        if d < 1 and lit:
            return pyr[0]
        g = q2(u * 0.3 + 20, y * 0.15)
        if lit:
            return pyr[1] if g > 0.45 else pyr[0]
        return pyr[2] if g > 0.4 else pyr[3]
    fill_massif(img, z, 2, EVE, eve_sh)

    # West Shoulder: broad white pyramid, grey-brown rock ribs between ice flutes (ref-2)
    def ws_sh(x, y, d):
        lit = x + 0.5 < 162 + (y - 55) * 0.25
        u = fall(x, y, 0.75 if lit else -0.75)
        flute = q1(u * 0.55 + 70, y * 0.1)
        rib = q4(u * 0.22 + 10, y * 0.09)
        if rib > 0.66 and d > 4:
            return grey[1] if lit else grey[2]
        if y > 116 + n4(x * 0.09) * 8:
            return grey[2] if q2(u * 0.3, y * 0.2) > 0.45 else grey[3]
        if d < 1:
            return snow[0]
        if lit:
            return snow[0] if flute > 0.32 else snow[1]
        return snow[1] if flute > 0.45 else snow[2]
    fill_massif(img, z, 3, WSH, ws_sh)

    # Khumbu Icefall tumbling out of the Western Cwm between the West Shoulder and Nuptse (ref-1, ref-3):
    # irregular serac blocks, lit tops and shaded undersides
    r_if = rng(33)
    seeds = np.array([(170 + r_if.random() * 56, 88 + r_if.random() * 56) for _ in range(150)])
    tones = r_if.random(len(seeds))
    for y in range(90, GLAC_TOP + 6):
        t = (y - 90) / (GLAC_TOP + 6 - 90)
        x0, x1 = 212 - t * 34 + n1(y * 0.3) * 3, 222 - t * 4 - n2(y * 0.3) * 2
        for x in range(int(x0), int(x1) + 1):
            if not (0 <= x < W):
                continue
            dx, dy = x + 0.5 - seeds[:, 0], y + 0.5 - seeds[:, 1]
            d = dx * dx * 0.35 + dy * dy * 1.4                 # seracs: blocks wider than tall
            i, j = np.argsort(d)[:2]
            v = tones[i]
            c = snow[0] if v > 0.55 else snow[1] if v > 0.2 else snow[2]
            if d[j] - d[i] < 1.2:
                c = snow[3] if dy[i] > 0 else snow[2]          # crevasse / shaded underside of a serac
            elif dy[i] < -1.2:
                c = snow[0]                                     # lit top of the block
            img[y, x] = c
            z[y, x] = 3

    # Nuptse: the fluted white wall on the right, banded with grey rock (ref-1, ref-4)
    def nup_sh(x, y, d):
        u = fall(x, y, 0.15)
        flute = q2(u * 0.6 + 300, y * 0.08)
        bandv = q3(x * 0.07 + 50, y * 0.16 - x * 0.03)
        if d < 1:
            return snow[0]
        if bandv > 0.64 and d > 3:
            return grey[0] if flute > 0.55 else grey[1]
        if y > 108 + n3(x * 0.1 + 7) * 12:
            if q1((x - y * 0.6) * 0.45 + 77, y * 0.09) > 0.76:
                return snow[2]                              # snow in the gullies of the lower buttresses
            return grey[2] if q4(u * 0.3 + 9, y * 0.2) > 0.45 else grey[3]
        if x < 228 + (y - 74) * -0.4:                      # the shaded west flank above the icefall
            return snow[2] if flute < 0.45 else snow[1]
        return snow[0] if flute > 0.38 else snow[1] if flute > 0.2 else snow[2]
    fill_massif(img, z, 4, NUP, nup_sh)


    # Khumbu Glacier: grey rubble trough with a line of white ice pinnacles; moraine walls
    rub = P.ramp('rubble')
    gn, gn2 = vnoise(41), vnoise(43)
    pin = vnoise(42)
    gtop = vnoise(44)
    for x in range(W):
        top = int(GLAC_TOP - 2 + gtop(x * 0.035) * 6)
        for y in range(top, H):
            if z[y, x] == 3 and y < GLAC_TOP + 6 and 176 < x < 226:
                continue                                    # the icefall foot spills onto the glacier
            g = gn(x * 0.09 + y * 0.31) * 0.6 + gn2(x * 0.23 - y * 0.7) * 0.4
            c = rub[0] if g > 0.62 else rub[1] if g > 0.36 else rub[2]
            if y == top:
                c = rub[0]                                  # the lit crest of the lateral moraine
            elif y <= top + 2 + int(gtop(x * 0.2) * 2):
                c = rub[2]                                  # its shaded inner wall
            # the pinnacle line: from the icefall foot (196,140) curving down-left out of frame
            cy = 141 + (196 - x) * 0.09
            dyp = y + 0.5 - cy
            hgt = pin(x * 0.31) * 2.6 + pin(x * 1.13 + 40) * 1.2
            if x < 212 and -hgt < dyp < 0.8 and pin(x * 0.31) > 0.34:
                c = snow[0] if dyp < -hgt + 1 and x % 3 else snow[1] if (x * 7 + y) % 5 else snow[2]
            img[y, x] = c
            z[y, x] = 5
    # moraine ridges: lit crests with a shaded lee, running down-valley (ref-1, ref-3)
    for k, (x0, y0, x1, y1) in enumerate(((228, 140, 320, 147), (214, 146, 320, 156), (150, 143, 60, 148))):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            t = (x - x0) / (x1 - x0)
            y = int(round(y0 + (y1 - y0) * t + (gtop(x * 0.2 + k * 30) - 0.5) * 2))
            if 0 <= y < H - 1 and 0 <= x < W and z[y, x] == 5:
                img[y, x] = rub[0]
                img[y + 1, x] = rub[2]
    # medial moraines: dark rubble stripes carried down from the icefall foot (ref-3 bottom)
    for k, (off, slope) in enumerate(((5, 0.05), (9, 0.03), (-2, 0.11))):
        for x in range(60, 236):
            y = int(round(141 + off + (200 - x) * slope + (gtop(x * 0.15 + k * 50) - 0.5) * 2))
            if 0 <= y < H and z[y, x] == 5 and gtop(x * 0.4 + k * 9) > 0.3 and img[y, x] not in snow:
                img[y, x] = rub[2]
    # the frozen pond of Gorak Shep below the hill on the right (milky ice, ref-1)
    for y in range(149, 160):
        for x in range(240, 320):
            e = ((x - 290) / 32) ** 2 + ((y - 154.5) / 4.6) ** 2 + (gtop(x * 0.3) - 0.5) * 0.25
            if e < 1:
                img[y, x] = snow[1] if y > 151 + (x - 250) * 0.02 else snow[2]
                if e > 0.82 or y == 150:
                    img[y, x] = snow[2]
    # base camp: clustered tents at the foot of the icefall (spring season)
    r = rng(51)
    for i in range(16):
        x = int(186 + r.random() * 24)
        y = int(GLAC_TOP + 3 + r.random() * 4)
        img[y, x] = P('tent', int(r.random() * 2)) if not night else P('glow') if r.random() < 0.6 else P('tent', 1)
    return img, z


def make_foreground(P, night):
    """Kala Patthar's crest: angular dark gneiss blocks (cells), cairn, poles; -1 = transparent."""
    spr = np.full((H, W), -1, dtype=np.int16)
    fg, cairn = P.ramp('fg'), P.ramp('cairn')
    r = rng(61)
    seeds = []
    y = 145.0
    while y < H + 6:
        size = 4 + (y - 145) * 0.22
        x = -6 + r.random() * size
        while x < W + 6:
            seeds.append((x, y + (r.random() - 0.5) * size * 0.6, size, r.random(), r.random() * 0.8 - 0.4))
            x += size * (1.2 + r.random() * 1.1)
        y += size * 0.55
    S = np.array([(s[0], s[1]) for s in seeds])
    for yy in range(140, H):
        for xx in range(W):
            if yy + 0.5 < FG[xx]:
                continue
            dx = (xx + 0.5) - S[:, 0]
            dy = (yy + 0.5) - S[:, 1]
            sk = np.array([s[4] for s in seeds])
            d = (dx + sk * dy) ** 2 * 0.45 + dy ** 2 * 1.6       # flat, slanted slabs
            order = np.argsort(d)[:2]
            i, j = order
            s = seeds[i]
            tone = 1 + int(s[3] * 2.2)                        # each block its own face value
            lim = d[j] - d[i]
            if lim < 1.6 * (s[2] * 0.12 + 0.6):
                c = fg[4] if dy[i] < 0 or lim < 0.8 else fg[3]  # cracks between blocks
            elif dy[i] < -s[2] * 0.25:
                c = fg[max(0, tone - 1)]                     # the lit, flat top face of each block
            elif dx[i] > s[2] * 0.35:
                c = fg[min(4, tone + 1)]                     # its shaded right face
            else:
                c = fg[tone]
            if yy + 0.5 - FG[xx] < 1.0:
                c = fg[0] if not night else fg[1]
            spr[yy, xx] = c
    # the summit cairn: paler stacked stones (ref-6), on the high point
    cx, cb = CAIRN
    rows = [(12, 0), (11, 1), (11, 2), (10, 3), (9, 4), (8, 5), (6, 6), (4, 7)]
    for w, h in rows:
        y = cb - h
        for x in range(cx - w // 2, cx - w // 2 + w):
            k = 0 if (x + h * 2) % 4 else 1
            if x >= cx + w // 2 - 1:
                k = 2
            if (x - cx + h) % 3 == 0 and h % 2:
                k = 2                                         # joints between stones, staggered per course
            spr[y, x] = cairn[k]
    for x in range(cx - 7, cx + 8):                          # ground it: the cairn sits into the crest
        if spr[cb + 1, x] >= 0:
            spr[cb + 1, x] = fg[3]
    return spr


# strings: (start, end, sag) -- every string ends on the cairn, a short pole or a small rock cairn
POLES = [(14, 7), (124, 7), (262, 8)]          # (x, height)


def pole_top(x, h):
    return (x, int(round(FG[x])) - h + 1)


def strings():
    cx, cb = CAIRN
    ct = (cx, cb - 7)
    p0, p1, p2 = [pole_top(x, h) for x, h in POLES]
    rock = (186, int(round(FG[186])) - 3)
    return [(ct, p0, 4.0), (ct, p1, 5.0), ((cx + 2, cb - 4), rock, 8.0), (p1, p2, 9.0)], rock


def draw_overlay(P, img, fi, night):
    """Poles, cairns at string ends, strings and flags (flags flutter: whole-pixel poses)."""
    fg, cairn, pole = P.ramp('fg'), P.ramp('cairn'), P.ramp('pole')
    for x, h in POLES:
        base = int(round(FG[x])) + 1
        for y in range(base - h, base + 1):
            img[y, x] = pole[0] if y < base - 2 else pole[1]
        img[base, x - 1] = cairn[1]; img[base, x + 1] = cairn[2]   # stones packed round the foot
        img[base - 1, x + 1] = cairn[1]
    strs, rock = strings()
    rx, ry = rock
    for dy, w in ((0, 3), (1, 5), (2, 5), (3, 7)):
        for x in range(rx - w // 2, rx - w // 2 + w):
            img[ry + dy, x] = cairn[0] if dy == 0 else cairn[1] if x < rx + w // 2 - 1 else cairn[2]
    flags = P.ramp('flag')
    k = 0
    for si, ((x0, y0), (x1, y1), sag) in enumerate(strs):
        n = max(abs(x1 - x0), 1)
        pts = []
        for i in range(n + 1):
            t = i / n
            x = round(x0 + (x1 - x0) * t)
            y = round(y0 + (y1 - y0) * t + sag * 4 * t * (1 - t))
            pts.append((x, y))
            img[y, x] = P('string')
        for i in range(3, n - 2, 3):
            x, y = pts[i]
            col = flags[k % 5]
            k += 1
            ph = (fi / NF * 6 + i * 0.137 + si * 0.31) % 1        # 6 gusts per loop -> periodic
            pose = 0 if ph < 0.45 else 1 if ph < 0.8 else 2
            if night is None:
                pose = 0
            if pose == 0:
                cells = [(0, 1), (1, 1), (0, 2), (1, 2)]           # hanging
            elif pose == 1:
                cells = [(0, 1), (1, 1), (2, 1), (1, 2)]           # lifted by the gust, trailing east
            else:
                cells = [(0, 1), (1, 1), (1, 2), (2, 2)]           # twisting
            for dx, dy in cells:
                if 0 <= x + dx < W and 0 <= y + dy < H:
                    img[y + dy, x + dx] = col
    # flags wrapped around the cairn top (ref-6)
    cx, cb = CAIRN
    for dx, dy, c in ((-3, -5, 0), (-2, -5, 4), (-1, -6, 1), (0, -6, 2), (1, -6, 3), (2, -5, 0), (3, -4, 4), (-4, -3, 2), (4, -3, 1), (-1, -7, 2), (0, -7, 4)):
        img[cb + dy, cx + dx] = flags[c]


def draw_people(P, img, night):
    """Two trekkers by the cairn (1.7 m: 10 px, cairn 1.3 m: 8 px) set the scale."""
    if night:
        return
    for x, jk in ((84, 0), (90, 1)):
        base = int(round(FG[x]))
        col = P('jacket', jk)
        for dy in range(0, 3):
            img[base - dy, x] = P('dark'); img[base - dy, x + 1] = P('dark')
        for dy in range(3, 8):
            img[base - dy, x] = col; img[base - dy, x + 1] = col
        img[base - 6, x - 1] = col if jk == 0 else P('dark')      # an arm raised to the view / a backpack
        img[base - 7, x - 1] = col if jk == 0 else P('dark')
        img[base - 8, x] = P('dark'); img[base - 8, x + 1] = P('dark')
        img[base - 9, x] = P('dark'); img[base - 9, x + 1] = P('dark')


def draw_plume(P, img, z, fi):
    """The summit plume: puffs born at the summit drift east and thin out; periodic in fi."""
    cl = P.ramp('cloud')
    n = 10
    pn = vnoise(77)
    cells = {}
    for i in range(n):
        p = (fi / NF * 2 + i / n) % 1.0                       # each puff crosses twice per loop
        cx = SX + 5 + p * 58
        cy = SY + 2.0 + p * 1.5 + math.sin(p * 6.28 + i) * 0.8 + ((i * 3) % 4 - 1.5) * 0.6 * p
        rad = (1.3 + p * 3.0 if p < 0.8 else (1.3 + 0.8 * 3.0) * (1 - (p - 0.8) / 0.2 * 0.75)) * (0.75 + 0.12 * ((i * 7) % 5))
        tone = 0 if p < 0.35 else 1 if p < 0.7 else 2
        for y in range(int(cy - rad) - 1, int(cy + rad) + 2):
            for x in range(int(cx - rad * 1.8) - 1, int(cx + rad * 1.8) + 2):
                if math.hypot((x + 0.5 - cx) / 1.8, y + 0.5 - cy) <= rad:
                    k = (y, x)
                    t = tone + (1 if y + 0.5 > cy + rad * 0.35 else 0)
                    cells[k] = min(cells.get(k, 9), t)
    # a fixed streamer torn off the summit itself so the plume is always fed
    for x in range(SX + 2, SX + 11):
        for y in range(SY + 1 + (x - SX - 2) // 7, SY + 2 + (x - SX) // 4):
            cells[(y, x)] = min(cells.get((y, x), 9), 0 if y <= SY + 2 else 1)
    for (y, x), t in cells.items():
        if SX + 1 < x < W and 0 <= y < H and z[y, x] <= 2:
            img[y, x] = cl[min(3, t)]


def draw_cloud_sea(P, img, z, fi):
    """The flat sea of cloud filling the valley below (ref-4); its top rolls east as a travelling wave."""
    cl = P.ramp('cloud')
    ph = fi / NF
    edge = vnoise(81)
    for x in range(W):
        base = 149 + max(0.0, x - 140) ** 1.5 * 0.055        # fills the valley on the left, ends at the icefall
        heap = 2.6 * max(0.0, math.sin(2 * math.pi * (x / 29 - ph))) ** 0.7 \
            + 1.8 * max(0.0, math.sin(2 * math.pi * (x / 17 - 2 * ph) + 1.3)) ** 0.7
        top = base - heap + (edge(x * 0.12) - 0.5) * 3
        t = int(math.floor(top))
        for y in range(max(0, t), H):
            if z[y, x] < 5 and not (z[y, x] >= 1 and y < GLAC_TOP):
                continue
            dd = y - t
            img[y, x] = cl[0] if dd < 2 else cl[1] if dd < 6 + heap else cl[2] if dd < 13 else cl[3]


def draw_headlamps(P, img):
    """21:00 on a summit night: climbers leaving the South Col, lamps on the upper route and the icefall."""
    for x, y in ((233, 53), (236, 55), (240, 57), (244, 60), (226, 49)):
        img[y + 1, x] = P('lamp')
    for x, y in ((206, 112), (203, 118), (199, 125), (196, 131)):
        img[y, x] = P('lamp')


class Scene:
    def __init__(self, tod):
        self.night = tod == 'night'
        self.P = Palette(PAL[tod])
        self.bg, self.z = make_static(self.P, self.night)
        self.fg = make_foreground(self.P, self.night)

    def frame(self, fi):
        img = self.bg.copy()
        draw_plume(self.P, img, self.z, fi)
        draw_cloud_sea(self.P, img, self.z, fi)
        m = self.fg >= 0
        img[m] = self.fg[m]
        if self.night:
            draw_headlamps(self.P, img)
        draw_overlay(self.P, img, fi, self.night)
        draw_people(self.P, img, self.night)
        return img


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
        to_pimage(sc.P, f0).convert('RGB').save(os.path.join(out, f'{PEAK}-h{hour}-app.png'))
        to_pimage(sc.P, f0, 1).convert('RGB').save(os.path.join(out, f'{PEAK}-h{hour}-native.png'))
        stats[tod] = dict(palette_entries=len(sc.P.cols), colours_in_frame=int(len(np.unique(f0))))
        try:                                                   # the set's shared checker (pixlib, slot 1)
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            from pixlib.check import check_png
            stats[tod]['check'] = check_png(os.path.join(out, f'{PEAK}-h{hour}-app.png'), sc.P)
        except ImportError:
            pass
        if '--loop' in sys.argv and (tod == 'day' or '--night-loop' in sys.argv):
            frames = [sc.frame(i) for i in range(NF + 1)]
            stats[tod]['seam_diff_pixels'] = int((frames[NF] != frames[0]).sum())
            ims = [to_pimage(sc.P, f) for f in frames[:NF]]
            name = f'b-pixel-{PEAK}-loop.gif' if tod == 'day' else f'b-pixel-{PEAK}-night-loop.gif'
            ims[0].save(os.path.join(out, name), save_all=True, append_images=ims[1:],
                        duration=int(1000 / FPS), loop=0, optimize=False, disposal=1)
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(stats)


if __name__ == '__main__':
    main()
