"""Mt. Fuji from Lake Kawaguchi in the 'Pixel - Lakeside' style of the concept board.

Native canvas 320x205, every pixel an index into one fixed palette per time of day,
scaled x4 nearest-neighbour to the 1280x820 app crop.

Run:  uv run --with pillow --with numpy python fuji_lakeside.py <out_dir> [--loop]
"""
import json, math, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
W, H, SCALE = 320, 205, 4
FPS, LOOP_S = 12, 8
NF = FPS * LOOP_S

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
BY = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]

# ---------------------------------------------------------------- palettes
# Each entry is a named colour; ramps are listed light -> dark.  Day = a clear
# November noon (ref-3 maples, ref-5 winter-blue sky and snow cap); night = moonlit.
PAL = {
    'day': dict(
        sky=['#3a7fd0', '#4791dd', '#5da2e4', '#78b3ea', '#95c5ef', '#b3d6f2', '#cfe4f3'],
        sun='#fffbea', halo='#e6f2f7',
        cloud=['#ffffff', '#e2ebf4', '#b9cadc', '#97adc8'],
        snow=['#f6f8fc', '#d5e0ef', '#aebfdb', '#8e9fc6'],
        rock=['#8389b2', '#6c739e', '#5b628c', '#4b5279'],
        forest=['#4d6680', '#3f566f', '#33485f', '#283a4f'],
        haze=['#9fb4d2', '#8aa1c4'],
        hill=['#5b6f6a', '#4c5d5a', '#3e4d4c', '#313e3f'],
        hillwarm=['#8b6a58', '#7a5a50', '#6f7350'],
        roof=['#4a5772', '#38435c'], wall=['#d9d6cc', '#b9b7b2', '#8d8d93'], win='#6c7a90', lamp='#6c7a90',
        water=['#a8c9e6', '#7fb0dc', '#5b95c9', '#4a83b9', '#3c70a6', '#305e91', '#264d7c'],
        glint='#ffffff',
        bank=['#7d7a4a', '#626238', '#4a4c2c', '#35381f', '#252817'],
        susuki=['#efe3c0', '#d6c597', '#ad9a6c'], reed=['#6e6a40', '#4d4b2c'],
        maple=['#f0874a', '#d9542e', '#b53a26', '#86281f', '#5a1d1b'], trunk=['#4a3428', '#2e211b'],
        bird='#2b3446', hiker='#ff6b3d', trail='#b8b6c8', star='#ffffff', star2='#ffffff',
    ),
    'night': dict(
        sky=['#04070f', '#070c1b', '#0b1328', '#101b37', '#162447', '#1e2f56', '#283c66'],
        sun='#f1edd8', halo='#3a4c7a',
        cloud=['#6f7ea6', '#56648d', '#414e76', '#2f3a5c'],
        snow=['#c9d5f0', '#a1afd6', '#7987b5', '#5a6795'],
        rock=['#3f4670', '#353b62', '#2c3255', '#242947'],
        forest=['#222c44', '#1c253b', '#161e32', '#111829'],
        haze=['#2c3a62', '#263356'],
        hill=['#1a2232', '#151c2a', '#111723', '#0d121c'],
        hillwarm=['#241f2c', '#1f1a26', '#1c2226'],
        roof=['#1b2236', '#141a2a'], wall=['#3a3f52', '#2d3244', '#23283a'], win='#ffcf6e', lamp='#ffaf52',
        water=['#3b4f80', '#2c3d6a', '#223259', '#1b2a4c', '#152241', '#101b36', '#0b142a'],
        glint='#f1edd8',
        bank=['#2a2d2a', '#202420', '#191c19', '#121512', '#0b0d0b'],
        susuki=['#8f90a0', '#6c6e80', '#4b4d5e'], reed=['#1d211c', '#141712'],
        maple=['#5a2a34', '#4a222d', '#3a1c27', '#2c1620', '#1f1018'], trunk=['#17121a', '#0f0c12'],
        bird='#0b1024', hiker='#fff0be', trail='#3d4566', star='#fff8e6', star2='#9aa6c8',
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


# ---------------------------------------------------------------- geometry
D = json.load(open(os.path.join(REPO, 'extension/data/mountains/fuji.json')))
K = 820 / 900                    # frame (1600x900) -> app crop scale
OX = (1600 * K - 1280) / 2      # centred horizontal crop


def to_native(X, Y):
    return (X * K - OX) / SCALE, Y * K / SCALE


def ridge_native(r):
    out = np.zeros(W)
    for x in range(W):
        X = ((x + 0.5) * SCALE + OX) / K
        f = min(399.999, max(0, X / 4))
        i = int(f)
        Y = r[i] + (r[i + 1] - r[i]) * (f - i)
        out[x] = Y * K / SCALE
    return out


FUJI = ridge_native(D['layers'][2]['ridge'])
SHORE_HILLS = ridge_native(D['layers'][3]['ridge'])
SX, SY = to_native(D['summit']['x'], D['summit']['y'])
WATER_Y = int(round(D['water']['y'] * K / SCALE))          # 151: far shore / horizon
HZ = D['projection']['horizonY'] * K / SCALE


def rng(seed):
    return np.random.default_rng(seed)


def vnoise(seed, n=512):
    p = rng(seed).random(n)

    def f(x):
        x = np.asarray(x, dtype=float)
        i = np.floor(x).astype(int)
        t = x - i
        u = t * t * (3 - 2 * t)
        return p[i % n] + (p[(i + 1) % n] - p[i % n]) * u
    return f


def elev_at_y(y):  # native y -> approx. elevation on the cone (m), for zoning
    return 830 + (HZ - y) / (HZ - SY) * (3776 - 830)


# ---------------------------------------------------------------- static layers
def paint_sky(P, img):
    ramp = P.ramp('sky')
    n = len(ramp) - 1
    for y in range(H):
        v = min(1.0, y / (WATER_Y - 2)) ** 0.9 * n
        k = int(v)
        fr = v - k
        row = np.where(fr > BY[y], min(n, k + 1), k)
        img[y] = np.array(ramp)[row]


def paint_orb(P, img, night):
    cx, cy, r = (262, 24, 4.6) if night else (276, 9, 6.0)
    for y in range(max(0, int(cy - r * 3)), int(cy + r * 3) + 1):
        for x in range(int(cx - r * 3), int(cx + r * 3) + 1):
            if not (0 <= x < W and 0 <= y < H):
                continue
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d <= r:
                if night and math.hypot(x + 0.5 - cx - r * 0.5, y + 0.5 - cy + r * 0.25) < r * 0.82:
                    continue
                img[y, x] = P('sun')
            elif d <= r * 1.6 and BAYER[y & 3][x & 3] < 0.5:
                img[y, x] = P('halo')
            elif d <= r * 2.4 and BAYER[y & 3][x & 3] < 0.19:
                img[y, x] = P('halo')
    return cx


def paint_fuji(P, img, mask):
    """The cone: snow cap with radial gully fingers, scoria, forest skirt, haze at the foot."""
    gul = vnoise(7)
    gul2 = vnoise(13)
    edge = vnoise(29)
    snow, rock, forest, haze = P.ramp('snow'), P.ramp('rock'), P.ramp('forest'), P.ramp('haze')
    for x in range(W):
        top = int(math.ceil(FUJI[x] - 0.5))
        for y in range(max(0, top), WATER_Y):
            mask[y, x] = 1
            # radial angle from a point above the summit -> gullies fan out like on the real cone
            th = math.atan2(x + 0.5 - SX, y + 0.5 - (SY - 18))
            g = gul(th * 40 + 3) * 0.65 + gul2(th * 95) * 0.35          # 0..1, high = ridge, low = gully
            # gullies are broken along their length (lava ribs, snow bridges), not ruled lines
            rad = math.hypot(x + 0.5 - SX, y + 0.5 - SY)
            g = g + (edge(rad * 0.35 + th * 30) - 0.5) * 0.28
            e = elev_at_y(y + 0.5)
            # snow line ~2,650 m, fingers down the gullies to ~2,150 m (ref-2, ref-5, notes)
            line = 2700 + (edge(x * 0.21) - 0.5) * 260
            finger = max(0.0, (0.46 - g)) / 0.46
            snowline = max(2380.0, line - finger ** 1.3 * 700)   # fingers end on the scoria, never in the forest
            # backlit noon: no hard lit/shade split down the cone; ribs catch light, gullies hold shade,
            # the west (right) face a touch brighter (ref-2)
            lit_side = (g + (0.07 if x + 0.5 >= SX else 0.0)) > 0.47
            dist_ridge = y - FUJI[x]
            if e > snowline:
                if e > 3550 and g < 0.4:
                    g = 0.4                                         # the summit dome is one smooth white
                if g < 0.30 and e < 3500:
                    c = snow[2] if lit_side else snow[3]          # snow in a shaded gully
                elif g < 0.40:
                    c = snow[1] if lit_side else snow[2]
                else:
                    c = snow[0] if lit_side else snow[1]
                if dist_ridge < 1.0:
                    c = snow[0]
                if e - snowline < 40 and g < 0.5 and BAYER[y & 3][x & 3] > 0.75:
                    c = rock[0] if lit_side else rock[1]
                img[y, x] = c
                continue
            if e > 2300 + (edge(x * 0.3 + 50) - 0.5) * 200:         # bare scoria above the treeline
                k = 0 if lit_side else 1
                if g < 0.33:
                    k += 1
                if e < 2500 and BAYER[y & 3][x & 3] > 0.55:
                    k += 1
                c = rock[min(3, k)]
                if dist_ridge < 1.0:
                    c = rock[0]
            else:                                                   # forest skirt, darker and greener
                k = 0 if lit_side else 1
                if g < 0.3:
                    k += 1
                if e < 1900 and BAYER[y & 3][x & 3] > 0.5:
                    k += 1                                          # Aokigahara skirt: darkest low down
                c = forest[min(3, k)]
                if dist_ridge < 1.0:
                    c = forest[0]
            img[y, x] = c


def crown(img, mask, cx, cy, rx, ry, ramp, r, lit_dx=-1, ditherlow=True, jag=0.25):
    """A hard-edged broadleaf crown: lumpy ellipse, lit top-left, shade low-right."""
    n = len(ramp)
    lumps = [(cx + (r.random() - 0.5) * rx * 1.2, cy + (r.random() - 0.5) * ry * 0.8,
              rx * (0.45 + r.random() * 0.35), ry * (0.45 + r.random() * 0.35)) for _ in range(5)]
    lumps.append((cx, cy, rx, ry))
    for y in range(int(cy - ry * 1.5) - 1, int(cy + ry * 1.5) + 2):
        for x in range(int(cx - rx * 1.6) - 1, int(cx + rx * 1.6) + 2):
            if not (0 <= x < W and 0 <= y < H):
                continue
            best = 9
            for lx, ly, lrx, lry in lumps:
                nx, ny = (x + 0.5 - lx) / lrx, (y + 0.5 - ly) / lry
                dd = nx * nx + ny * ny
                if dd <= 1:
                    best = min(best, ny * 0.8 + nx * 0.45 * (-lit_dx) * -1)
            if best == 9:
                continue
            v = (best + 1) / 2 * (n - 1) + (BAYER[y & 3][x & 3] - 0.5) * 0.7
            img[y, x] = ramp[max(0, min(n - 1, int(round(v))))]
            if mask is not None:
                mask[y, x] = 1


def paint_far_shore(P, img, night):
    """Low wooded knolls of the far shore (layer 3 ridge) and Kodachi/Funatsu town at the waterline."""
    hill = P.ramp('hill')
    warm = P.ramp('hillwarm')
    r = rng(41)
    nz = vnoise(53)
    top = np.minimum(SHORE_HILLS, WATER_Y - 2)
    # canopy band: ridge from the data, roughened by crown bumps
    for x in range(W):
        bump = 1.2 * math.sin(x * 0.9 + nz(x * 0.3) * 4) + (nz(x * 0.5 + 9) - 0.5) * 2
        t = int(round(top[x] + bump))
        for y in range(max(0, t), WATER_Y):
            depth = y - t
            k = 0 if depth < 1 else 1 if depth < 3 else 2 if depth < 6 else 3
            if k < 3 and BAYER[y & 3][x & 3] > 0.75:
                k += 1
            img[y, x] = hill[k]
    # individual crowns (autumn mix, muted by 1.5 km of air) along the canopy
    for x in range(0, W, 3):
        if r.random() < 0.55:
            continue
        cy = top[x] + 1 + r.random() * 3
        if cy > WATER_Y - 3:
            continue
        rx, ry = 1.6 + r.random() * 1.6, 1.3 + r.random()
        rmp = [warm[int(r.random() * 3)], hill[1], hill[2]] if r.random() < 0.35 else [hill[0], hill[1], hill[2]]
        crown(img, None, x + r.random() * 2, cy, rx, ry, rmp, r)
    # town: Kodachi/Funatsu grown into the shore. Clusters of houses in two rows with trees in the
    # gaps, a few 4-8 storey hotels in the east (left), thinning to hamlets in the west (right).
    roof, wall = P.ramp('roof'), P.ramp('wall')
    lights = []
    base = WATER_Y - 1

    def building(x, b, w, h, hotel):
        lit_wall = wall[0] if not night else wall[1]
        for yy in range(b - h + 1, b + 1):
            for xx in range(x, x + w):
                if 0 <= xx < W:
                    img[yy, xx] = lit_wall if xx == x + w - 1 else wall[1] if not night else wall[2]
        if hotel:
            for xx in range(x, x + w):
                if 0 <= xx < W:
                    img[b - h, xx] = roof[1]
            for yy in range(b - h + 2, b, 2):
                for xx in range(x + 1, x + w - 1, 2):
                    if 0 <= xx < W and r.random() < (0.7 if night else 1):
                        img[yy, xx] = P('win') if night else wall[2]
                        if night:
                            lights.append((xx, yy))
        else:   # hipped tiled roof: one row overhanging, one row inset
            for xx in range(x - 1, x + w + 1):
                if 0 <= xx < W:
                    img[b - h, xx] = roof[0] if xx < x + w // 2 else roof[1]
            for xx in range(x, x + w):
                if 0 <= xx < W:
                    img[b - h - 1, xx] = roof[0]
            pick, pos = r.random(), r.random()     # drawn in both day and night so the layout matches
            if night and pick < 0.8:
                xx = x + int(pos * w)
                if 0 <= xx < W:
                    img[b, xx] = P('win')
                    lights.append((xx, b))

    clusters = []
    x = 3
    while x < W - 8:
        dens = 0.95 if x < 140 else 0.6 if x < 210 else 0.35
        size = int(8 + r.random() * 18) if x < 150 else int(5 + r.random() * 10)
        if r.random() < dens:
            clusters.append((x, size))
        x += size + 3 + int(r.random() * (6 if x < 150 else 14))
    # lakeside trees between the clusters (bare-ish autumn crowns, muted by distance)
    for _ in range(26):
        tx = r.random() * W
        crown(img, None, tx, base - 1.5, 1.6 + r.random() * 1.5, 1.6 + r.random(), [warm[int(r.random() * 3)], hill[2], hill[3]], r)
    for cx0, size in clusters:
        # back row, set 2 px up the slope, partly hidden by the front row
        xx = cx0 + 1
        while xx < cx0 + size - 3:
            w = 3 + int(r.random() * 2)
            if r.random() < 0.7:
                building(xx, base - 2, w, 2, False)
            xx += w + 1 + int(r.random() * 2)
        # trees between the houses
        for _ in range(max(1, size // 6)):
            tx = cx0 + r.random() * size
            crown(img, None, tx, base - 2.5, 1.5 + r.random() * 1.2, 1.7 + r.random(), [hill[1], hill[2], hill[3]], r)
        # hotels (east only; 4-8 storeys = 5-9 px at 1.5 km, notes.md)
        if cx0 < 150 and size > 10 and r.random() < 0.8:
            hw = 5 + int(r.random() * 4)
            hx = cx0 + int(r.random() * max(1, size - hw))
            building(hx, base, hw, 6 + int(r.random() * 4), True)
        # front row on the waterline
        xx = cx0
        while xx < cx0 + size - 2:
            w = 3 + int(r.random() * 3)
            if r.random() < 0.65:
                building(xx, base, w, 2, False)
            xx += w + 1 + int(r.random() * 3)
    if night:   # street lamps along the lakeside road
        for xx in range(6, 300, 7):
            if r.random() < 0.7 and (xx < 210 or r.random() < 0.4):
                img[base, xx] = P('lamp')
                lights.append((xx, base))
    for x in range(W):   # the shore line
        img[WATER_Y - 1, x] = img[WATER_Y - 1, x] if night else img[WATER_Y - 1, x]
    return lights


def cloud_sprite(P, r, w, h, flat=False):
    """Hard-edged cumulus: union of circles, 3 tones banded by height and side, Bayer seams."""
    spr = np.full((h, w), -1, dtype=np.int16)
    ramp = P.ramp('cloud')
    n = 7 + int(r.random() * 4)
    circles = []
    for i in range(n):
        u = (i + 0.5 + (r.random() - 0.5) * 0.6) / n
        cr = h * (0.22 + 0.42 * math.sin(math.pi * u)) * (0.85 + r.random() * 0.3)
        cr = min(h / 1.75, cr, w / 2.2)
        circles.append((cr + u * (w - 2 * cr), h - cr * (0.55 if flat else 0.7), cr))   # inside the sprite: no cut sides
    for y in range(h):
        for x in range(w):
            v = 9
            for cx, cy, cr in circles:
                nx, ny = (x + 0.5 - cx) / cr, (y + 0.5 - cy) / cr
                if nx * nx + ny * ny <= 1:
                    v = min(v, ny * 0.85 + nx * 0.3)
            if v == 9:
                continue
            th = (BAYER[y & 3][x & 3] - 0.5) * 0.22
            k = 0 if v + th < -0.35 else 1 if v + th < 0.2 else 2 if v + th < 0.55 else 3
            if y >= h - 2:
                k = max(k, 2)
            spr[y, x] = ramp[k]
    return spr


def blit(img, spr, x0, y0, mask=None):
    h, w = spr.shape
    for y in range(h):
        yy = y0 + y
        if not (0 <= yy < H):
            continue
        for x in range(w):
            xx = x0 + x
            if 0 <= xx < W and spr[y, x] >= 0 and (mask is None or not mask[yy, xx]):
                img[yy, xx] = spr[y, x]


# ---------------------------------------------------------------- foreground
def make_foreground(P, night):
    """Oishi Park bank: grass bank, silver-grass clumps and reeds, a scarlet maple framing the left."""
    bank = P.ramp('bank')
    r = rng(71)
    nz = vnoise(83)
    fg = np.full((H, W), -1, dtype=np.int16)
    bank_top = np.zeros(W, dtype=int)
    for x in range(W):
        t = 191 + int(round((nz(x * 0.05) - 0.5) * 5 + (nz(x * 0.23 + 40) - 0.5) * 2))
        if x < 70:
            t -= int((70 - x) * 0.06)
        bank_top[x] = t
        for y in range(t, H):
            d = y - t
            k = 0 if d == 0 else 1 if d < 3 else 2 if d < 7 else 3
            if d > 0 and k < 3 and BAYER[y & 3][x & 3] > 0.7:
                k += 1
            fg[y, x] = bank[k]
    # lavender / kochia beds: low rounded rows on the bank (grey-green in November)
    for x0 in range(96, 240, 12):
        for x in range(x0, x0 + 9):
            ty = bank_top[x] + 3
            if 0 <= ty < H:
                fg[ty, x] = bank[0]
                if ty + 1 < H:
                    fg[ty + 1, x] = bank[1]
    # maple trunk + crown (static part; leaves shimmer in the animation)
    trunk = P.ramp('trunk')
    tx = 14
    for y in range(150, bank_top[tx] + 1):
        for dx in (0, 1, 2) if y > 170 else (0, 1):
            fg[y, tx + dx] = trunk[0] if dx == 0 else trunk[1]
    for (bx, by, ex, ey) in ((15, 170, 30, 151), (14, 163, 0, 150), (15, 158, 26, 140), (14, 150, 4, 139),
                             (15, 146, 15, 130), (15, 168, 6, 159)):
        for s in range(24):
            f = s / 23
            fg[int(by + (ey - by) * f), int(bx + (ex - bx) * f)] = trunk[1]
    maple = P.ramp('maple')
    crowns = []
    for cx, cy, rx, ry in ((15, 129, 10, 3.6), (9, 138, 17, 3.8), (17, 139, 15, 3.6), (6, 148, 19, 3.8),
                           (26, 150, 13, 3.4), (12, 157, 12, 3)):
        crowns.append((cx, cy, rx, ry))
    crown_img = np.full((H, W), -1, dtype=np.int16)
    # Acer palmatum: a wide, layered, airy umbrella built of many small leaf clumps (each lit
    # top-left), placed inside the tiers above, so the crown reads as one tree, not stacked discs.
    clumps = []
    for cx, cy, rx, ry in crowns:
        for _ in range(int(rx * 1.4)):
            a = r.random() * 2 * math.pi
            d = math.sqrt(r.random())
            clumps.append((cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d * 0.8,
                           1.6 + r.random() * 1.6))
    clumps.sort(key=lambda c: c[1])
    n = len(maple)
    for (lx, ly, lr) in clumps:
        for y in range(int(ly - lr) - 1, int(ly + lr) + 2):
            for x in range(int(lx - lr * 1.3) - 1, int(lx + lr * 1.3) + 2):
                if not (0 <= x < W and 0 <= y < H):
                    continue
                nx, ny = (x + 0.5 - lx) / (lr * 1.3), (y + 0.5 - ly) / lr
                dd = nx * nx + ny * ny
                if dd > 1 or (dd > 0.7 and BY[y, x] > 0.8):
                    continue
                v = ny * 0.75 + nx * 0.35 + 0.15 * (ly - 128) / 26
                k = 0 if v < -0.45 else 1 if v < 0.05 else 2 if v < 0.5 else 3
                if dd > 0.55 and ny > 0.3:
                    k = 3
                crown_img[y, x] = maple[min(n - 1, k)]
    # airy: punch small holes so sky/lake shows through the layered crown
    holes = r.random((H, W)) < 0.06
    crown_img[holes & (crown_img >= 0) & (BY > 0.5)] = -1
    # silver grass (susuki) and reeds along the bank
    blades = []
    for i in range(190):
        x = int(r.random() * W)
        edge = x < 80 or x > 230
        if not edge and r.random() < 0.45:
            continue
        h = 6 + int(r.random() * 11) if edge else 3 + int(r.random() * 6)
        blades.append(dict(x=x, base=bank_top[x] + 1 + int(r.random() * 3), h=h, ph=x * 0.08 + r.random() * 1.2,
                           plume=r.random() < 0.5, reed=r.random() < 0.25))
    blades.sort(key=lambda b: b['base'])
    return fg, crown_img, blades, bank_top


# ---------------------------------------------------------------- scene
class Scene:
    def __init__(self, tod):
        self.night = tod == 'night'
        self.P = P = Palette(PAL[tod])
        sky = np.zeros((H, W), dtype=np.int16)
        paint_sky(P, sky)
        self.orb_x = paint_orb(P, sky, self.night)
        self.sky = sky
        self.fuji = np.full((H, W), -1, dtype=np.int16)
        self.fmask = np.zeros((H, W), dtype=np.uint8)
        paint_fuji(P, self.fuji, self.fmask)
        self.shore = np.full((H, W), -1, dtype=np.int16)
        self.lights = paint_far_shore(P, self.shore, self.night)
        r = rng(19)
        # back clouds (behind the cone) and one flank puff in front of the left flank (ref-2)
        self.clouds = []
        for (x, y, w, h, band) in ((14, 18, 46, 13, 'back'), (92, 34, 30, 9, 'back'), (206, 22, 38, 11, 'back'),
                                   (290, 46, 30, 8, 'back'), (96, 99, 44, 12, 'flank')):
            self.clouds.append(dict(x=x, y=y, band=band, spr=cloud_sprite(P, r, w, h, flat=False),
                                    ph=r.random() * 6.283))
        self.fg, self.crown, self.blades, self.bank_top = make_foreground(P, self.night)
        # water lookup: each palette colour -> its tinted reflection, chosen from the water ramp + a few colours
        self.lut = self.make_lut()
        rs = rng(5)
        self.stars = [(int(rs.random() * W), int(rs.random() * 120), rs.random(), rs.random() * 6.283) for _ in range(110)]
        trail = D['trail']['points']
        self.trail = [(to_native(p[0], p[1]), p[3], p[4]) for p in trail]

    def make_lut(self):
        P = self.P
        cols = np.array(P.cols, dtype=float)
        water = np.array([P.cols[i] for i in P.ramp('water')], dtype=float)
        cand = P.ramp('water') + P.ramp('snow')[1:] + P.ramp('rock')[1:] + P.ramp('forest') + P.ramp('hill')
        cand = sorted(set(cand))
        cc = np.array([P.cols[i] for i in cand], dtype=float)
        tint = water[4]
        lut = np.zeros(len(cols), dtype=np.int16)
        for i, c in enumerate(cols):
            t = c * 0.58 + tint * 0.42
            t = t * (0.92 if not self.night else 0.95)
            d = ((cc - t) ** 2).sum(1)
            lut[i] = cand[int(d.argmin())]
        return lut

    def trail_point(self, p):
        tr = self.trail
        for i in range(1, len(tr)):
            if tr[i][2] >= p:
                (ax, ay), _, ap = tr[i - 1]
                (bx, by), _, bp = tr[i]
                f = (p - ap) / max(1e-6, bp - ap)
                return ax + (bx - ax) * f, ay + (by - ay) * f, i
        return tr[-1][0][0], tr[-1][0][1], len(tr) - 1

    def frame(self, fi):
        P, night = self.P, self.night
        t = fi / FPS
        ph = 2 * math.pi * fi / NF             # one loop = 2 pi
        img = self.sky.copy()
        if night:
            for (x, y, b, sp) in self.stars:
                if y >= FUJI[min(W - 1, x)] - 1 or img[y, x] == P('sun') or img[y, x] == P('halo'):
                    continue
                tw = math.sin(ph * (1 + int(b * 3)) + sp) > 0.3
                if b > 0.55 or tw:
                    img[y, x] = P('star') if (b > 0.8 and tw) else P('star2')
            # one shooting star early in the loop
            if 10 <= fi < 16:
                k = fi - 10
                for j in range(4):
                    xx, yy = 60 + k * 6 - j, 20 + k * 2 - j // 2
                    if j < 3 and 0 <= xx < W:
                        img[yy, xx] = P('star') if j == 0 else P('star2')
        # clouds drift: each puff eases 2 px along its path over the loop and back, at its own phase
        for c in self.clouds:
            dx = int(round(1.5 * math.sin(ph + c['ph']) + (0.5 if c['band'] == 'back' else 0)))
            if c['band'] == 'back':
                blit(img, c['spr'], c['x'] + dx, c['y'])
        m = self.fuji >= 0
        img[m] = self.fuji[m]
        for c in self.clouds:
            if c['band'] == 'flank':
                dx = int(round(1.5 * math.sin(ph + c['ph'])))
                blit(img, c['spr'], c['x'] + dx, c['y'])
        # trail and hiker (the session's climb; progress fixed in a still)
        p = 0.55
        hx, hy, hi = self.trail_point(p)
        for i, ((x, y), vis, pp) in enumerate(self.trail):
            if i % 3 == 0 and vis and 0 <= int(x) < W and img[int(y), int(x)] != P('cloud', 0):
                img[int(round(y)), int(round(x))] = P('trail')
        hx, hy = int(round(hx)), int(round(hy))
        img[hy - 1, hx] = P('hiker')
        img[hy, hx] = P('hiker') if not night else P('trail')
        if night and (fi // 6) % 4 != 3:
            img[hy - 1, hx + 1] = P('hiker')
        m = self.shore >= 0
        img[m] = self.shore[m]
        # birds: a flock of five crosses the sky once per loop (off screen at the seam)
        u = fi / NF
        bx0 = -20 + u * (W + 60)
        flock = ((0, 0), (-7, 3), (-12, -2), (-17, 5), (-21, 1))
        frames = [[(-2, -1), (2, -1), (-1, 0), (1, 0), (0, 0)], [(-2, 0), (-1, 0), (1, 0), (2, 0), (0, 0)],
                  [(-1, 0), (1, 0), (0, 0), (-2, 1), (2, 1)], [(-2, 0), (-1, 0), (1, 0), (2, 0), (0, 0)]]
        for i, (dx, dy) in enumerate(flock):
            x = int(round(bx0 + dx))
            y = int(round(40 + dy + 1.2 * math.sin(ph * 4 + i)))
            f = (fi // 2 + i) % 4
            for ex, ey in frames[f]:
                if 0 <= x + ex < W and 0 <= y + ey < WATER_Y:
                    img[y + ey, x + ex] = P('bird')
        upper = img.copy()
        # ---------------- water: mirror at full height, row-wise ripple, LUT tint, glitter path
        water = P.ramp('water')
        for y in range(WATER_Y, H):
            src = 2 * WATER_Y - y - 1
            dy = y - WATER_Y
            amp = math.sin(y * 1.3 + ph * 4) * (0.35 + dy * 0.06)
            sh = int(round(amp))
            if src < 0:
                row = np.full(W, water[5], dtype=np.int16)
            else:
                row = np.roll(upper[src], sh)
                row = self.lut[row]
            # wind ripples: short horizontal dashes, a light top edge and a dark trough, drifting each loop
            drift = (fi * 2 // 3) if y % 2 else -(fi * 2 // 3)       # 64 px per loop; period 64 -> seamless
            for x in range(W):
                n = (x + drift + (y * 37) % 64) % 64
                if dy > 7 and n < 1 + dy // 10:
                    row[x] = water[1] if not night else water[2]
                elif dy > 10 and 30 <= n < 31 + dy // 10 and y % 3 == 0:
                    row[x] = water[5]
            img[y] = row
            if dy == 0:
                img[y] = water[0]
        # glitter path under the sun (moon at night)
        gr = rng(1000 + (fi // 2) % (NF // 2))
        for k in range(26 if not night else 18):
            yy = WATER_Y + 2 + int(gr.random() ** 1.4 * (H - WATER_Y - 4))
            spread = 6 + (yy - WATER_Y) * 0.9
            xx = int(round(self.orb_x + (gr.random() - 0.5) * 2 * spread))
            ln = 1 + int(gr.random() * 4)
            for j in range(ln):
                if 0 <= xx + j < W:
                    img[yy, xx + j] = P('glint') if j < ln - 1 or ln == 1 else water[0]
        # town light streaks at night: broken vertical columns under each light
        if night:
            lr = rng(3000 + (fi // 3) % (NF // 3))
            for (lx, ly) in self.lights:
                ln = 6 + 2 * (WATER_Y - ly) + int(lr.random() * 7)
                for yy in range(WATER_Y + 1, min(H, WATER_Y + 1 + ln)):
                    if lr.random() < 0.85 - 0.6 * (yy - WATER_Y) / ln:
                        xx = lx + int(round(math.sin(yy * 1.3 + ph * 4) * 0.6))
                        if 0 <= xx < W:
                            img[yy, xx] = P('lamp') if (yy - WATER_Y) < 4 else P('win') if lr.random() < 0.5 else water[0]
        # a small bass boat at anchor (ref-2), bobbing one pixel; its hull darkens the water under it
        if not night:
            bob = 1 if math.sin(ph * 2) > 0.3 else 0
            bx, by = 214, 167 + bob
            hull = P('wall', 0)
            for x in range(bx, bx + 7):
                img[by, x] = hull
            img[by, bx + 6] = P('wall', 1)
            for x in range(bx, bx + 7):
                img[by + 1, x] = P('roof', 1)              # the dark hull side at the waterline
            for x in range(bx + 1, bx + 6):
                img[by + 2, x] = water[6]                 # its shadow / reflection
            img[by - 1, bx + 2] = P('roof', 1)
            img[by - 1, bx + 3] = P('hiker')              # an angler's orange jacket
            img[by - 2, bx + 3] = P('trunk', 0)
        # ---------------- foreground bank, maple, grass
        m = self.fg >= 0
        img[m] = self.fg[m]
        # maple crown sways 0/1 px at the top in a slow breeze
        cs = int(round(0.6 * math.sin(ph * 2)))
        cm = self.crown >= 0
        ys, xs = np.nonzero(cm)
        for y, x in zip(ys, xs):
            xx = x + (cs if y < 140 else 0)
            if 0 <= xx < W:
                img[y, xx] = self.crown[y, x]
        sus, reed = P.ramp('susuki'), P.ramp('reed')
        bank = P.ramp('bank')
        for b in self.blades:
            for k in range(b['h']):
                sway = int(round(math.sin(ph * 3 + b['ph']) * (k / b['h']) ** 1.5 * 2.2))
                x, y = b['x'] + sway, b['base'] - k
                if not (0 <= x < W and 0 <= y < H):
                    continue
                if b['reed']:
                    c = reed[0] if k % 3 else reed[1]
                elif b['plume'] and k >= b['h'] - 3:
                    c = sus[0] if k == b['h'] - 1 else sus[1] if k == b['h'] - 2 else sus[2]
                    if x + 1 < W and k == b['h'] - 2:
                        img[y, x + 1] = sus[2]
                else:
                    c = bank[0] if k > b['h'] // 2 else bank[1]
                img[y, x] = c
        return img


def to_rgb(P, img):
    pal = np.array(P.cols, dtype=np.uint8)
    rgb = pal[img]
    return np.repeat(np.repeat(rgb, SCALE, 0), SCALE, 1)


def to_pimage(P, img):
    im = Image.fromarray(img.astype(np.uint8), 'P')
    flat = []
    for c in P.cols:
        flat += list(c)
    im.putpalette(flat + [0] * (768 - len(flat)))
    return im.resize((W * SCALE, H * SCALE), Image.NEAREST)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    stats = {}
    for tod, hour in (('day', '12.00'), ('night', '21.00')):
        sc = Scene(tod)
        f0 = sc.frame(0)
        assert f0.min() >= 0
        im = to_pimage(sc.P, f0).convert('RGB')
        im.save(os.path.join(out, f'fuji-h{hour}-app.png'))
        stats[tod] = dict(palette_entries=len(sc.P.cols), colours_in_frame=int(len(np.unique(f0))))
        if '--loop' in sys.argv:
            fd = os.path.join(out, f'frames-{tod}')
            os.makedirs(fd, exist_ok=True)
            used = set()
            for fi in range(NF):
                fr = sc.frame(fi)
                used |= set(np.unique(fr).tolist())
                to_pimage(sc.P, fr).save(os.path.join(fd, f'{fi:04d}.png'))
            stats[tod]['colours_in_loop'] = len(used)
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(stats)


if __name__ == '__main__':
    main()
