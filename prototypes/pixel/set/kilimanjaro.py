"""Kilimanjaro (Kibo) from the edge of Moshi, in the set's detailed-pixel style (board direction).

Native canvas 320x205, every pixel an index into one fixed palette per time of day, scaled x4
nearest-neighbour to the 1280x820 app crop.  February, dry season: Kibo is a broad flat-topped dome of
dark lava with separate diagonal glacier tongues and a broken white rim line (ref-1, ref-6), standing
above the continuous stratocumulus belt that lies on the forest zone at 2500-3000 m (ref-1, ref-3); in
front, the dark forest ramp, Moshi's tree canopy with iron roofs, and the town-edge savanna with a red
laterite track, dry grass and umbrella thorns (ref-4).  Night (21:00): moon and stars, lit windows in
Moshi, the camp lights at Barafu and the midnight summit push as a zigzag of headlamps on the scree.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/kilimanjaro.py --out <dir> [--no-loop]
"""
import json, math, os, sys
import numpy as np
from PIL import Image

PEAK = 'kilimanjaro'
W, H, SCALE = 320, 205, 4
FPS, LOOP_S = 12, 8
NF = FPS * LOOP_S          # 96 frames

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
BY = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]

# ---------------------------------------------------------------- palettes (light -> dark ramps)
PAL = {
    'day': dict(
        sky=['#2f6fc4', '#3b80d0', '#4c91da', '#62a3e2', '#7cb5e8', '#9ac6ec'],
        cloud=['#ffffff', '#e4ebf3', '#c2cfde', '#9badc4'],
        rock=['#7a7898', '#666582', '#55536f', '#45435c'],
        ice=['#f7f9fd', '#d9e2f0', '#b7c4dc'],
        forest=['#3f5b63', '#324b54', '#283d47'],
        haze=['#7d93b4', '#6a82a6'],
        canopy=['#6d8a48', '#52703a', '#3b5630', '#283e24'],
        roof=['#b25a3a', '#8a3f30', '#a3a7a8'], wall=['#eadfc6', '#c3b08c'],
        grass=['#e3c584', '#cdaa66', '#ad8a4b', '#856639'],
        earth=['#c96d40', '#a75532', '#7e3f27'],
        thorn=['#8a9650', '#6c7a3e', '#4f5c2e', '#36401f'],
        trunk=['#5e4632', '#3a2b1f'],
        shirt='#d8483a', shirt2='#2f4a8a', skin='#4a2e22',
        win='#7d6a58', lamp='#9ba3a8', head='#ffe9a0', star='#ffffff', moon='#fffbe6',
    ),
    'night': dict(
        sky=['#060914', '#0a0f20', '#0f162d', '#141e3b', '#1b2748', '#233155'],
        cloud=['#7f8db0', '#64729a', '#4b587e', '#353f60'],
        rock=['#3a3f66', '#30355a', '#282c4d', '#1f2340'],
        ice=['#c3d0ec', '#9eaed4', '#7787b3'],
        forest=['#161f2e', '#121927', '#0e1420'],
        haze=['#28365a', '#222e4e'],
        canopy=['#1b2620', '#16201b', '#111914', '#0c120e'],
        roof=['#3a2a2c', '#2a2024', '#3c4048'], wall=['#4a4650', '#383540'],
        grass=['#46463a', '#3a3a31', '#2f2f28', '#25251f'],
        earth=['#4a3638', '#3b2b2e', '#2c2124'],
        thorn=['#1d2420', '#171d1a', '#121714', '#0d110e'],
        trunk=['#1a1518', '#110e10'],
        shirt='#3a2a30', shirt2='#1f2436', skin='#1a1518',
        win='#ffcf6e', lamp='#ffcf6e', head='#fff2c0', star='#fff8e6', moon='#f3efd9',
    ),
}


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


# ---------------------------------------------------------------- geometry
# Moshi (873 m) looks 355 deg at Kibo 28.8 km away.  Horizon at native y 150 (app ridge data, horizonY 660);
# Uhuru (5895 m) on the crest at y 56 -> about 53 m per native row on the dome's face.
HZ = 150
SUMMIT_Y = 58


def elev_y(m):
    return HZ - (m - 873) / (5895 - 873) * (HZ - SUMMIT_Y)


# Kibo's profile, rebuilt from ref-1 / ref-3 instead of the app ridge (which peaks in a point): a long,
# almost level crater rim with rounded shoulders, the long low Shira shoulder to the west (left), the
# slightly steeper fall to the Saddle on the east (right).  Uhuru is a barely raised spot on the south rim.
_PTS = [(-8, 124), (30, 119), (70, 111), (100, 101), (122, 90), (138, 79), (148, 71), (156, 65.5), (166, 62),
        (180, 60.2), (196, 59.2), (208, 58.4), (220, 58.8), (234, 59.8), (246, 62), (256, 66.5), (266, 73),
        (280, 81), (300, 90), (318, 97), (334, 102)]


def kibo_profile():
    xs = np.arange(W) + 0.5
    px, py = zip(*_PTS)
    p = np.interp(xs, px, py)
    k = np.exp(-0.5 * (np.arange(-6, 7) / 2.6) ** 2)
    k /= k.sum()
    p = np.convolve(np.pad(p, 6, mode='edge'), k, mode='valid')
    # rocky irregularity of the rim and the shoulders: 1-px steps, broader where the slope is steeper
    n = vnoise(11)
    p = p + (n(xs / 5.0) - 0.5) * 1.6 + (n(xs / 1.7 + 300) - 0.5) * 0.7
    return np.round(p).astype(int)


KIBO = kibo_profile()
SX = int(np.argmin(KIBO[180:230])) + 180
SY = int(KIBO[SX])
FOREST_TOP = elev_y(2700)          # the forest ramp's skyline under the belt


# ---------------------------------------------------------------- sky
SEAM = 4


def paint_sky(P, img):
    ramp = np.array(P.ramp('sky'))
    n = len(ramp) - 1
    bounds = [(k / n) ** 0.85 * (HZ - 30) + 4 for k in range(1, n + 1)]
    xs = np.arange(W) + 0.5
    bx = [b + 2.0 * np.sin(xs * 0.029 + bi * 1.9) + 0.8 * np.sin(xs * 0.083 + bi * 0.7) for bi, b in enumerate(bounds)]
    for y in range(H):
        k = sum((y + 0.5 >= b).astype(int) for b in bx)
        row = ramp[np.minimum(n, k)]
        for bi, b in enumerate(bx):
            f = (y + 0.5 - (b - SEAM / 2)) / SEAM
            inseam = np.abs(y + 0.5 - b) < SEAM / 2
            row = np.where(inseam, np.where(f > BY[y], ramp[bi + 1], ramp[bi]), row)
        img[y] = row


def paint_stars(P, img):
    r = rng(5)
    for _ in range(95):
        x, y = int(r.random() * W), int(r.random() ** 1.4 * 100)
        if y >= KIBO[x] - 3:
            continue
        img[y, x] = P('star') if r.random() < 0.35 else P('sky', 5)
    # a few brighter stars as small crosses
    for x, y in ((46, 18), (120, 9), (172, 34), (238, 14)):
        img[y, x] = P('star')
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            img[y + dy, x + dx] = P('sky', 5)


def paint_moon(P, img):
    cx, cy, r = 284, 24, 5.2
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= r and \
                    math.hypot(x + 0.5 - cx + r * 0.55, y + 0.5 - cy + r * 0.2) >= r * 0.85:
                img[y, x] = P('moon')


# ---------------------------------------------------------------- Kibo
def kibo_mask():
    yy = np.arange(H)[:, None]
    return yy >= KIBO[None, :]


def paint_kibo(P, img, night):
    rock = P.ramp('rock')
    ice = P.ramp('ice')
    n1, n2 = vnoise(21), vnoise(22)
    for x in range(W):
        top = KIBO[x]
        for y in range(max(0, top), int(FOREST_TOP) + 6):
            d = y - top
            # radial gullies: streaks that follow the fall line (slant outward from the crest)
            slant = (x - SX) / 70.0
            u = x - d * slant * 0.9
            g = n1(u / 2.6) * 0.7 + n2(u / 7.0 + y / 40.0) * 0.3
            g = g * (0.55 + 0.6 * n2(u / 3.0 + y / 6.5 + 500))      # gullies start and end: no ruled lines
            base = 1
            shade_edge = SX + 14 + d * 0.8 + (n2(y / 3.0 + 900) - 0.5) * 6
            if x > shade_edge and d > 2:        # east face turns a little from the high noon light
                base = 2
            if x < 146 - d * 0.6 + (n2(y / 4.0 + 700) - 0.5) * 8 and d > 1:   # the far Shira shoulder: hazier
                base = 0 if not night else 1
            k = base
            # the lower dome (heath and moorland, 2800-4000 m, ref-1): one step darker, a ragged contour line
            if y > elev_y(4050) + (n1(x / 6.0 + 300) - 0.5) * 7 and d > 2:
                k = min(3, base + 1)
            if g > 0.72 and d > 2:
                k = min(3, base + 1)
            if g < 0.18 and d > 3 and y < elev_y(4300):
                k = max(0, base - 1)
            if d == 0 and 160 < x < 250:
                k = 0                            # the rim catches the light
            img[y, x] = rock[k]
    # --- remnant ice (February): separate diagonal tongues on the south face + a broken rim line
    def tongue(x0, y0, length, width, dx_per_row, taper=0.5):
        for i in range(length):
            y = y0 + i
            w = max(1, int(round(width * (1 - taper * i / length))))
            xc = x0 + dx_per_row * i
            for j in range(w):
                x = int(round(xc)) + j
                if y >= KIBO[x]:
                    img[y, x] = ice[0] if j < w - 1 or w == 1 else ice[1]
                    if j == w - 1 and w > 2 and not night:
                        img[y, x] = ice[2]
    # the two long tongues of ref-1 (Heim / Kersten side), running down-left from the rim
    tongue(174, KIBO[174], 14, 8, -0.75, taper=0.55)
    tongue(190, KIBO[190], 16, 8, -0.7, taper=0.6)
    # the western breach patch
    tongue(158, KIBO[158] + 3, 4, 5, -0.5, taper=0.3)
    # the broad Decken / Rebmann icefield right of Uhuru (ref-6), then small separate patches toward the east
    for x in range(205, 233):
        depth = 2 + int(round(2.6 * math.sin(math.pi * (x - 205) / 28))) + (1 if x % 9 == 4 else 0)
        for y in range(KIBO[x], KIBO[x] + depth):
            img[y, x] = ice[0] if y < KIBO[x] + depth - 1 else ice[1]
    tongue(211, KIBO[211] + 3, 8, 7, -0.55, taper=0.6)
    tongue(236, KIBO[236] + 3, 4, 5, -0.4, taper=0.3)
    tongue(247, KIBO[247] + 3, 3, 3, -0.3, taper=0.2)
    # the thin rim line along the crest, broken where bare rock shows (ref-1)
    for x in range(162, 246):
        if 186 <= x <= 189 or 199 <= x <= 202 or 234 <= x <= 237:
            continue
        img[KIBO[x], x] = ice[0]


def headlamp_path():
    """The Barafu route's summit push: zigzags up the east scree from Barafu (4670 m) to Stella Point on the rim."""
    pts = []
    y0, y1 = elev_y(4650), KIBO[226] + 1
    x = 238
    rows = int(y0 - y1)
    turn = 5
    dirn = -1
    for i in range(rows + 1):
        y = y0 - i
        pts.append((x, y))
        if i % 1 == 0:
            x += dirn
        if (i + 1) % turn == 0:
            dirn = -dirn
    out = []
    for x, y in pts:
        out.append((int(x), int(round(y))))
    return out


# ---------------------------------------------------------------- forest ramp and far plains
def paint_forest(P, img):
    fr = P.ramp('forest')
    hz = P.ramp('haze')
    n = vnoise(31)
    xs = np.arange(W)
    top = FOREST_TOP + (n(xs / 9.0) - 0.5) * 2.2 + np.where(xs > 260, (xs - 260) * -0.02, 0)
    top = np.round(top).astype(int)
    for x in range(W):
        for y in range(top[x], HZ + 2):
            d = y - top[x]
            k = 0 if d < 1 else 1
            img[y, x] = fr[k]
    # lower spurs of the farm belt (nearer, darker): a second soft contour with a 1-row lit edge
    spur = 135 + (n(xs / 17.0 + 40) - 0.5) * 6 + (n(xs / 5.0 + 80) - 0.5) * 1.5
    spur = np.round(spur).astype(int)
    for x in range(W):
        for y in range(spur[x], HZ + 2):
            img[y, x] = fr[0] if y == spur[x] and n(x / 9.0 + 200) > 0.45 else fr[2]
    return top


# ---------------------------------------------------------------- the cloud belt (animated)
# Its lumpy top is a sum of waves; each wave moves exactly one wavelength per loop, so frame NF == frame 0.
BELT_WAVES = [(48, 1.5, 0.0), (40, 1.2, 1.3), (32, 1.0, 2.1), (24, 0.8, 0.4), (20, 0.6, 3.0), (16, 0.4, 1.7)]
BELT_TOP = elev_y(3150)
BELT_BOT = elev_y(2450)
_BN = vnoise(61)
_XS = np.arange(W) + 0.5
BELT_ENV = 0.55 + 0.9 * _BN(_XS / 37.0)                            # static: some stretches tower, some lie flat
BELT_LIFT = (_BN(_XS / 61.0 + 30) - 0.5) * 5 - np.clip((_XS - 250) / 30, 0, 1) * 1.5
BELT_FOOT = (_BN(_XS / 23.0 + 70) - 0.5) * 3.5


def belt_top(t):
    xs = _XS
    s = np.zeros(W)
    for lam, a, ph in BELT_WAVES:
        s += a * np.sin(2 * math.pi * (xs / lam - t) + ph)
    lump = -np.abs(s) * 0.95 * BELT_ENV        # cusped lumps: rounded tops, pinched joins
    return BELT_TOP + 2 + lump + BELT_LIFT


def paint_belt(P, img, t):
    c = P.ramp('cloud')
    top = belt_top(t)
    xs = np.arange(W) + 0.5
    bot = BELT_BOT + BELT_FOOT + 0.8 * np.sin(2 * math.pi * (xs / 40 - t))
    tops = np.round(top).astype(int)
    bots = np.round(bot).astype(int)
    slope = np.gradient(top)
    for x in range(W):
        y0, y1 = tops[x], bots[x]
        for y in range(y0, y1 + 1):
            d = y - y0
            if d <= 1:
                k = 0 if slope[x] <= 0.35 else 1         # lit cap; the down-sun side of each lump one step darker
            elif d <= 4:
                k = 1 if (d < 4 or BY[y, x] > 0.5) else 2
            else:
                k = 2 if y < y1 - 1 else 3
                if y == y1 - 1 and BY[y, x] > 0.5:
                    k = 3
            img[y, x] = c[k]


# ---------------------------------------------------------------- foreground
def scale_at(yb):
    """px per metre for an object standing at native row yb (0.5 at the town line, 3.3 at the bottom edge)."""
    return 0.5 + max(0.0, yb - 151) / 54.0 * 2.8


def crown(img, cx, cy, rx, ry, ramp, r, flat=False):
    n = len(ramp)
    lumps = [(cx + (r.random() - 0.5) * rx * 1.3, cy + (r.random() - 0.5) * ry * (0.4 if flat else 0.8),
              rx * (0.4 + r.random() * 0.35), ry * (0.5 + r.random() * 0.35)) for _ in range(6)]
    lumps.append((cx, cy, rx, ry))
    for y in range(int(cy - ry * 1.6) - 1, int(cy + ry * 1.6) + 2):
        for x in range(int(cx - rx * 1.7) - 1, int(cx + rx * 1.7) + 2):
            if not (0 <= x < W and 0 <= y < H):
                continue
            best = 9
            for lx, ly, lrx, lry in lumps:
                nx, ny = (x + 0.5 - lx) / lrx, (y + 0.5 - ly) / lry
                if nx * nx + ny * ny <= 1:
                    best = min(best, ny * 0.8 + nx * 0.4)
            if best == 9:
                continue
            v = (best + 1) / 2 * (n - 1)
            if rx > 4:
                v += (BAYER[y & 3][x & 3] - 0.5) * 0.6
            img[y, x] = ramp[max(0, min(n - 1, int(round(v))))]


def umbrella_thorn(img, P, xb, yb, h_m, r, lean=0.0):
    """Vachellia tortilis: a thin forked trunk and a flat, layered crown 1.6-2x as wide as the tree is tall."""
    s = scale_at(yb)
    hp = max(4, h_m * s)
    wp = hp * (1.6 + r.random() * 0.4)
    th = P.ramp('thorn')
    tr = P.ramp('trunk')
    crown_y = yb - hp
    tw = 1 if hp < 14 else 2
    # trunk with a fork
    fork = yb - hp * 0.45
    for y in range(int(round(fork)), yb + 1):
        x = int(round(xb + lean * (yb - y)))
        for j in range(tw):
            img[y, x + j] = tr[j % 2] if tw > 1 else tr[0]
    if hp >= 8:
        for side in (-1, 1):
            for i in range(int(hp * 0.45)):
                y = int(round(fork - i))
                x = int(round(xb + lean * (yb - fork) + side * i * (wp / hp) * 0.55))
                if y > crown_y + 1:
                    img[y, x] = tr[0]
    # flat crown: two or three overlapping slabs, light top, dark underside
    tiers = 1 if hp < 9 else 2 if hp < 20 else 3
    for t in range(tiers):
        cw = wp * (1 - 0.25 * t) * (0.9 + r.random() * 0.2)
        cx = xb + lean * hp + (r.random() - 0.5) * wp * 0.25 + (t - (tiers - 1) / 2) * wp * 0.12
        cy = crown_y + t * max(2, hp * 0.13)
        thick = max(2, int(round(hp * (0.16 if tiers > 1 else 0.28))))
        nb = vnoise(int(r.random() * 1000))
        for x in range(int(cx - cw / 2), int(cx + cw / 2) + 1):
            if not 0 <= x < W:
                continue
            e = abs(x + 0.5 - cx) / (cw / 2)
            if e > 1:
                continue
            up = int(round((nb(x / 2.3) - 0.3) * 2.0 * (1 - e * e) + (1 - e) * 0.8))
            yt = int(round(cy)) - up
            yb2 = int(round(cy + thick * (1 - e ** 3 * 0.7)))
            for y in range(yt, yb2 + 1):
                if not 0 <= y < H:
                    continue
                d = (y - yt) / max(1, yb2 - yt)
                k = 0 if d < 0.25 and e < 0.85 else 1 if d < 0.6 else 2 if y < yb2 else 3
                if tiers > 1 and t < tiers - 1 and y >= yb2 - 1:
                    k = 3
                img[y, x] = th[k]


def fever_tree(img, P, xb, yb, h_m, r):
    """A rain tree (Samanea saman) at the town edge: short forked trunk, very wide dark umbrella crown."""
    s = scale_at(yb)
    hp = h_m * s
    tr = P.ramp('trunk')
    for y in range(int(yb - hp * 0.5), yb + 1):
        img[y, xb] = tr[0]
        img[y, xb + 1] = tr[1]
    for side in (-1, 1):
        for i in range(int(hp * 0.25)):
            img[int(yb - hp * 0.5 - i), int(xb + (side > 0) + side * i)] = tr[0]
    crown(img, xb + 0.5, yb - hp * 0.74, hp * 0.6, hp * 0.2, P.ramp('canopy'), r, flat=True)


def _unused_fever(img, P, xb, yb, h_m, r):
    s = scale_at(yb)
    hp = h_m * s
    th = P.ramp('thorn')
    for y in range(int(yb - hp * 0.75), yb + 1):
        img[y, xb] = P('grass', 2)
    for (dx, dy, rx, ry) in ((-0.2, 0.92, 0.3, 0.11), (0.22, 0.84, 0.28, 0.1), (0.0, 0.72, 0.36, 0.1)):
        crown(img, xb + dx * hp, yb - dy * hp, rx * hp, max(1.5, ry * hp), th[:3], r, flat=True)
    for side in (-1, 1):
        for i in range(int(hp * 0.2)):
            img[int(yb - hp * 0.65 - i), int(xb + side * i * 0.8)] = P('grass', 2)


def mango(img, P, xb, yb, h_m, r):
    s = scale_at(yb)
    hp = h_m * s
    tr = P.ramp('trunk')
    for y in range(int(yb - hp * 0.35), yb + 1):
        img[y, xb] = tr[1]
        if hp > 16:
            img[y, xb + 1] = tr[1]
    crown(img, xb + 0.5, yb - hp * 0.62, hp * 0.42, hp * 0.36, P.ramp('canopy'), r)


def ground_shadow(img, P, xb, yb, w, base):
    sh = P('grass', 3)
    for x in range(int(xb - w / 2), int(xb + w / 2) + 1):
        if 0 <= x < W and 0 <= yb < H and img[yb, x] in base:
            img[yb, x] = sh


def track_x(y):
    """The red laterite track (ref-4): from the bottom left-centre, curving into the town line."""
    t = (y - 152) / (H - 152)
    return 120 + 40 * t * t - 18 * math.sin(t * 3.0) + 10 * t


def track_w(y):
    t = max(0.0, (y - 152) / (H - 152))
    return 1.2 + 26 * t ** 1.6


def paint_ground(P, img, night):
    g = P.ramp('grass')
    e = P.ramp('earth')
    n = vnoise(41)
    for y in range(HZ - 1, H):
        for x in range(W):
            d = (y - HZ) / (H - HZ)
            # broad flat bands of dry grass, darker toward the viewer; no per-pixel noise
            v = n(x / 22.0 + y * 0.35) * 0.8 + d * 2.2
            k = 0 if v < 0.75 else 1 if v < 1.6 else 2
            if d > 0.85:
                k = max(k, 2)
            img[y, x] = g[k]
    # the track
    for y in range(156, H):
        cx, w = track_x(y), track_w(y)
        for x in range(int(cx - w / 2), int(cx + w / 2) + 1):
            if 0 <= x < W:
                f = (x + 0.5 - (cx - w / 2)) / max(1, w)
                k = 0 if 0.2 < f < 0.7 else 1
                if (f < 0.08 or f > 0.92) and w > 6:
                    k = 2
                img[y, x] = e[k]
    # wheel ruts: two darker dashes in the near track
    for y in range(182, H):
        cx, w = track_x(y), track_w(y)
        for off in (-0.22, 0.2):
            x = int(round(cx + off * w))
            if (y // 3) % 4 != 0:
                img[y, x] = e[1]
    # dry grass clumps on the near bank: grounded, 3-6 px wide, darker base, lit top; scattered, never in rows
    r = rng(43)
    for _ in range(22):
        y = int(184 + r.random() ** 0.6 * 20)
        x = int(r.random() * W)
        cx, w = track_x(y), track_w(y)
        if abs(x - cx) < w / 2 + 4:
            continue
        cw = 3 + int(r.random() * 3 + scale_at(y) * 0.6)
        ch = 1 + int(scale_at(y) * 0.5 + r.random())
        for i in range(cw):
            xx = x + i
            if not 0 <= xx < W:
                continue
            hh = max(1, int(round(ch * math.sin(math.pi * (i + 0.5) / cw))))
            for j in range(hh):
                img[y - j, xx] = g[3] if j == 0 else (g[1] if j == hh - 1 else g[2])


def house(img, P, x, yb, w_m, r, wins):
    """A single-storey Moshi house: block walls (cream / ochre), corrugated iron roof with eaves."""
    s = scale_at(yb)
    w = max(3, int(round(w_m * s)))
    wh = max(1, int(round(3.0 * s)))
    rh = max(1, int(round(1.6 * s)))
    roof = P.ramp('roof')
    wall = P.ramp('wall')
    rc = roof[int(r.random() * 3)]
    for yy in range(yb - wh + 1, yb + 1):
        for xx in range(x, x + w):
            if 0 <= xx < W:
                img[yy, xx] = wall[0] if xx < x + w - 1 else wall[1]
    for j in range(rh):
        yy = yb - wh - j
        for xx in range(x - 1 + j, x + w + 1 - j):
            if 0 <= xx < W:
                img[yy, xx] = rc
    if w >= 4:
        wx = x + 1 + int(r.random() * (w - 3))
        img[yb - max(0, wh - 2), wx] = P('win')
        wins.append((wx, yb - max(0, wh - 2) + 1))


def banana(img, P, x, yb):
    """A small banana clump (3-5 m) beside a house: a fan of leaves, no trunk visible at this distance."""
    cp = P.ramp('canopy')
    s = scale_at(yb)
    h = max(2, int(round(4.5 * s)))
    for j in range(h):
        y = yb - j
        half = 0 if j == 0 else min(2, j)
        for xx in range(x - half, x + half + 1):
            if 0 <= xx < W:
                img[y, xx] = cp[0] if (j == h - 1 or xx < x) else cp[1]


def paint_town(P, img, night, r):
    """Moshi's southern edge: a dark canopy line, then houses in clusters grown into lanes and shade trees."""
    cp = P.ramp('canopy')
    n = vnoise(51)
    # back canopy band (mango, rain tree, eucalyptus over the town): a continuous row of crowns
    for x in range(W):
        hgt = 2 + int(round(n(x / 3.1) * 3 + n(x / 11.0 + 7) * 2))
        if 150 < x < 162:
            hgt += 3                 # a eucalyptus pair
        for y in range(HZ - hgt, HZ + 4):
            d = y - (HZ - hgt)
            k = 1 if d == 0 else 2 if d < 3 else 3
            if d == 0 and n(x / 1.3 + 90) > 0.55:
                k = 0 if not night else 1
            img[y, x] = cp[k]
    wins = []
    # clusters: (centre x, front row y, number of houses); the track enters town between the left groups
    items = []
    for cx, cy, nh in ((20, 158, 5), (78, 157, 4), (150, 156, 3), (222, 158, 5), (298, 157, 4)):
        for i in range(nh):
            items.append(('house', int(cx + (i - nh / 2) * 9 + (r.random() - 0.5) * 6), cy + int(r.random() * 6) - 2,
                          6 + r.random() * 4))
        for j in range(nh):
            items.append(('tree', int(cx + (r.random() - 0.5) * nh * 10), cy - 1 + int(r.random() * 7),
                          9 + r.random() * 9))
        for j in range(2):
            items.append(('banana', int(cx + (r.random() - 0.5) * nh * 9), cy + 2 + int(r.random() * 4), 0))
    items.sort(key=lambda it: it[2])
    for kind, x, yb, size in items:
        if abs(x - track_x(yb)) < track_w(yb) / 2 + 3:
            continue
        if kind == 'house':
            house(img, P, x, yb, size, r, wins)
        elif kind == 'tree':
            mango(img, P, x, yb, size, r)
        else:
            banana(img, P, x, yb)
    return wins


def person(img, P, x, yb, shirt):
    # 1.7 m at the track's distance -> about 4-5 px
    img[yb - 4, x] = P('skin')
    img[yb - 3, x] = P(shirt)
    img[yb - 2, x] = P(shirt)
    img[yb - 1, x] = P('shirt2') if shirt == 'shirt' else P('trunk', 1)
    img[yb, x] = P('trunk', 1)


def paint_foreground(P, img, night):
    r = rng(77)
    paint_ground(P, img, night)
    wins = paint_town(P, img, night, r)
    grass = set(P.ramp('grass'))
    # the savanna at the town edge: thorns at varied sizes and ages, a fever tree, a mango; far -> near
    trees = [
        ('thorn', 112, 163, 6, 0.1), ('thorn', 262, 164, 5, -0.1), ('fever', 186, 167, 16, 0),
        ('thorn', 38, 168, 8, -0.05), ('mango', 236, 170, 13, 0), ('thorn', 146, 171, 4, 0.15),
        ('thorn', 92, 178, 7, 0.08), ('thorn', 210, 181, 5, -0.12),
        ('thorn', 30, 200, 7, 0.1), ('thorn', 282, 204, 12, -0.08),
    ]
    for kind, x, y, h, lean in trees:
        s = scale_at(y)
        if kind == 'thorn':
            ground_shadow(img, P, x + 1, y, h * s * 1.3, grass)
            umbrella_thorn(img, P, x, y, h, r, lean)
        elif kind == 'mango':
            ground_shadow(img, P, x, y, h * s * 0.8, grass)
            mango(img, P, x, y, h, r)
        else:
            fever_tree(img, P, x, y, h, r)
    # two people walking up the track toward town (ref-4)
    for (yb, dx, sh) in ((179, -2, 'shirt'), (180, 2, 'shirt2')):
        person(img, P, int(round(track_x(yb) + dx)), yb, sh)
    return wins


# ---------------------------------------------------------------- scene
class Scene:
    def __init__(self, tod):
        self.tod = tod
        self.night = tod == 'night'
        self.P = P = Palette(PAL[tod])
        base = np.zeros((H, W), dtype=np.int16)
        paint_sky(P, base)
        if self.night:
            paint_stars(P, base)
            paint_moon(P, base)
        paint_kibo(P, base, self.night)
        self.forest_top = paint_forest(P, base)
        self.base = base
        fg = np.full((H, W), -1, dtype=np.int16)
        tmp = base.copy()
        self.wins = paint_foreground(P, tmp, self.night)
        # everything below the town line is static foreground; keep it as an overlay
        mask = np.zeros((H, W), bool)
        mask[HZ - 8:, :] = True
        diff = (tmp != base) | mask
        fg[diff] = tmp[diff]
        self.fg = fg
        self.path = headlamp_path()

    def frame(self, fi):
        t = fi / NF
        P = self.P
        img = self.base.copy()
        paint_belt(P, img, t)
        if self.night:
            # Barafu camp lights and the summit push: headlamps spaced along the zigzag, climbing one step per frame cycle
            for x, y in ((239, int(elev_y(4650)) + 1), (241, int(elev_y(4650)) + 1), (237, int(elev_y(4650)) + 2)):
                img[y, x] = P('lamp')
            L = len(self.path)
            nl = 7
            for i in range(nl):
                p = (i / nl + t) % 1.0
                j = int(p * (L - 1))
                x, y = self.path[j]
                img[y, x] = P('head')
        m = self.fg >= 0
        img[m] = self.fg[m]
        if self.night:
            walls = set(P.ramp('wall'))
            for (x, y) in self.wins:
                if 0 <= x < W and int(self.fg[y - 1, x]) in walls | {P('win')}:
                    img[y - 1, x] = P('win')
        return img


def to_pimage(P, img):
    im = Image.fromarray(img.astype(np.uint8), 'P')
    flat = []
    for c in P.cols:
        flat += list(c)
    im.putpalette(flat + [0] * (768 - len(flat)))
    return im


def main():
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else '.'
    os.makedirs(out, exist_ok=True)
    stats = {}
    for tod, hour in (('day', '12.00'), ('night', '21.00')):
        sc = Scene(tod)
        f0 = sc.frame(0)
        nat = to_pimage(sc.P, f0)
        nat.convert('RGB').save(os.path.join(out, f'{PEAK}-h{hour}-native.png'))
        nat.resize((W * SCALE, H * SCALE), Image.NEAREST).convert('RGB').save(os.path.join(out, f'{PEAK}-h{hour}-app.png'))
        stats[tod] = dict(palette_entries=len(sc.P.cols), colours_in_frame=int(len(np.unique(f0))))
        if '--no-loop' not in sys.argv:
            frames = [sc.frame(fi) for fi in range(NF + 1)]
            stats[tod]['loop_seam_pixels'] = int((frames[NF] != frames[0]).sum())
            ims = [to_pimage(sc.P, f).resize((W * SCALE, H * SCALE), Image.NEAREST) for f in frames[:NF]]
            name = f'b-pixel-{PEAK}-loop.gif' if tod == 'day' else f'b-pixel-{PEAK}-night-loop.gif'
            ims[0].save(os.path.join(out, name), save_all=True, append_images=ims[1:], duration=1000 // FPS,
                        loop=0, optimize=False, disposal=1)
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(stats)


if __name__ == '__main__':
    main()
