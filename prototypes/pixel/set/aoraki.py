"""Aoraki / Mount Cook and Mount Tasman from Lake Matheson (West Coast, NZ), looking south-east, pixel set.

Native canvas 320x205, every pixel an index into one named palette keyframed per time of day (noon = a calm
late-spring day; night = moon and stars over the mirror lake). Scaled x4 to the 1280x820 app crop.
Composition from ref-1/ref-2: the white Main Divide (Tasman a sharp pyramid on the left, Aoraki's long tilted
summit ridge with its high point at the right end) inside a V of dark bush-clad foothills, a dark podocarp
forest wall with kahikatea spires on the far shore, the tannin-black lake as a mirror, harakeke on the near bank.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/aoraki.py --out <dir>
STATUS: in progress (stills only, no loop yet).
"""
import argparse, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib.sky import paint_sky, cloud_sprite, blit          # noqa: E402  (shared set library)
from pixlib.canvas import despeckle                           # noqa: E402
from pixlib.export import mark, export_scene                  # noqa: E402  (app layer export, cycle 5)

W, H, SCALE = 320, 205, 4
WY = 92                                 # the far shoreline (mirror axis), 45 % down the frame as in ref-1
NAMES = ('sky0 sky1 sky2 sky3 sky4 cl0 cl1 cl2 cl3 sn0 sn1 sn2 gr0 gr1 gr2 hz0 hz1 hz2 '
         'fh0 fh1 fh2 fh3 fo0 fo1 fo2 fo3 kh0 kh1 wa0 wa1 wa2 wa3 fx0 fx1 fx2 fx3 stalk bank0 bank1 bank2 '
         'star moon').split()
I = {n: i for i, n in enumerate(NAMES)}
DAY = dict(
    sky0='#2f62ae', sky1='#3b74bf', sky2='#4b88cd', sky3='#62a0da', sky4='#86b9e4',
    cl0='#ffffff', cl1='#e3ebf4', cl2='#c3d0e2', cl3='#9eb0cb',
    sn0='#fbfcfe', sn1='#dfe7f2', sn2='#b5c4dc',
    gr0='#8d97ae', gr1='#6c7892', gr2='#535d78',               # greywacke rock, blue-grey
    hz0='#7d93ad', hz1='#667f9b', hz2='#55708c',               # far foothills in haze
    fh0='#4d6b6a', fh1='#3c5a57', fh2='#2e4847', fh3='#223837',   # bush-clad foothills, blue-green
    fo0='#56703c', fo1='#3f5a30', fo2='#2c4426', fo3='#1c2f1c',   # podocarp forest wall
    kh0='#34492b', kh1='#22331f',                              # kahikatea crowns
    wa0='#5f8fc4', wa1='#3e6797', wa2='#26405f', wa3='#151f2a',   # tannin-dark water
    fx0='#8aa04a', fx1='#677c35', fx2='#4a5c28', fx3='#33411d',   # harakeke (flax)
    stalk='#4a2f24', bank0='#5e6a33', bank1='#3f4826', bank2='#272d19',
    star='#fff8e6', moon='#f3eed2')
NIGHT = dict(
    sky0='#04070f', sky1='#080e1e', sky2='#0d162e', sky3='#132040', sky4='#1a2a50',
    cl0='#6c7ba3', cl1='#55638c', cl2='#404d75', cl3='#2e395b',
    sn0='#aebbe0', sn1='#8592c0', sn2='#66729f',
    gr0='#3c4268', gr1='#30365a', gr2='#262b4a',
    hz0='#2a3862', hz1='#243158', hz2='#1e2a4e',
    fh0='#26344a', fh1='#1e2b3f', fh2='#172234', fh3='#111a29',
    fo0='#2b3b35', fo1='#202d29', fo2='#17211e', fo3='#0f1613',
    kh0='#1b2521', kh1='#121a16',
    wa0='#3b4f80', wa1='#223259', wa2='#131d36', wa3='#090e1a',
    fx0='#3d4d33', fx1='#2f3c28', fx2='#232d1e', fx3='#171e14',
    stalk='#2a1c1e', bank0='#2b3425', bank1='#20281c', bank2='#151b13',
    star='#fff8e6', moon='#f3eed2')
# the mirror: each colour one step darker and browner (tannin water), no new colours
REFL = dict(sky0='wa2', sky1='wa2', sky2='wa2', sky3='wa1', sky4='wa1', cl0='cl2', cl1='cl2', cl2='cl3', cl3='wa0',
            sn0='sn1', sn1='sn2', sn2='gr0', gr0='gr1', gr1='gr2', gr2='hz2', hz0='hz1', hz1='hz2', hz2='fh1',
            fh0='fh1', fh1='fh2', fh2='fh3', fh3='fh3', fo0='fo1', fo1='fo2', fo2='fo3', fo3='fo3', kh0='fo3',
            kh1='fo3', wa0='wa1', wa1='wa2', wa2='wa3', wa3='wa3', fx0='fx1', fx1='fx2', fx2='fx3', fx3='fx3',
            stalk='fo3', bank0='bank1', bank1='bank2', bank2='bank2', star='cl3', moon='moon')
XS = np.arange(W)


class _PA:
    RAMPS = {'sky': ['sky0', 'sky1', 'sky2', 'sky3', 'sky4'], 'cloud': ['cl0', 'cl1', 'cl2', 'cl3']}

    def __call__(self, name, k=0):
        return I[self.RAMPS[name][k]] if name in self.RAMPS else I[name]

    def ramp(self, name):
        return [I[n] for n in self.RAMPS[name]]

    def has(self, name):
        return name in I


PA = _PA()


def hexrgb(h):
    n = int(h[1:], 16)
    return (n >> 16 & 255, n >> 8 & 255, n & 255)


def vnoise(n, step, seed, amp):
    r = np.random.default_rng(seed)
    k = r.uniform(-1, 1, n // step + 3)
    xs = np.arange(n) / step
    i = xs.astype(int)
    t = xs - i
    t = t * t * (3 - 2 * t)
    return np.round((k[i] * (1 - t) + k[i + 1] * t) * amp).astype(int)


def vnoise2(w, h, sx, sy, seed):
    r = np.random.default_rng(seed)
    g = r.uniform(0, 1, (h // sy + 3, w // sx + 3))
    ys, xs = np.arange(h) / sy, np.arange(w) / sx
    iy, ix = ys.astype(int), xs.astype(int)
    ty, tx = ys - iy, xs - ix
    ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
    a = g[iy][:, ix] * (1 - tx) + g[iy][:, ix + 1] * tx
    b = g[iy + 1][:, ix] * (1 - tx) + g[iy + 1][:, ix + 1] * tx
    return a * (1 - ty[:, None]) + b * ty[:, None]


def line_of(pts, seed=0, amp=0.0, step=3):
    px, py = zip(*pts)
    t = np.interp(XS, px, py)
    if amp:
        t = t + vnoise(W, step, seed, amp)
    return np.round(t).astype(int)


# ------------------------------------------------------------------ silhouettes (ref-1, ref-2)
# Main Divide: lesser peaks, Tasman (sharp pyramid), the saddle, Aoraki's long summit ridge rising to the right,
# then the drop to Dampier / Hicks and La Perouse.
DIVIDE = [(40, 84), (62, 74), (78, 70), (92, 66), (104, 62), (114, 64), (122, 62), (129, 54), (134, 47), (137, 42), (140, 46), (144, 52),
          (148, 55), (156, 60), (166, 57), (176, 52), (188, 47), (198, 44), (206, 41), (210, 40), (214, 43),
          (220, 50), (228, 55), (236, 54), (246, 58), (258, 62), (270, 66), (284, 72), (300, 78), (320, 82)]
PEAKS = [(137, 42), (210, 40)]
LEFT_FH = [(0, 46), (16, 40), (30, 42), (46, 50), (62, 60), (80, 72), (98, 84), (114, 94), (128, 102), (142, 108)]
RIGHT_FH = [(142, 108), (156, 102), (170, 96), (186, 92), (204, 90), (222, 86), (240, 82), (256, 79), (272, 76),
            (290, 76), (306, 72), (320, 70)]
HAZE = [(60, 92), (80, 85), (96, 97), (112, 89), (126, 95), (144, 99), (160, 87), (180, 81), (198, 95), (214, 85), (234, 77), (256, 91), (276, 81), (298, 87), (320, 82)]


def sq(pts):
    """Photo framing: the land drawn from the 122-row sketch, compressed to 0.72 above a shoreline at WY."""
    return [(x, int(round(WY - (122 - y) * 0.72))) for x, y in pts]


DIVIDE, PEAKS, LEFT_FH, RIGHT_FH, HAZE = sq(DIVIDE), sq(PEAKS), sq(LEFT_FH), sq(RIGHT_FH), sq(HAZE)


def sky(c, night):
    paint_sky(PA, c, bottom=112, calm=70, ramp='sky')
    if night:
        r = np.random.default_rng(5)
        for k in range(150):
            x, y = int(r.integers(0, W)), int(r.integers(0, 95))
            if y < 60 or r.random() < 0.4:
                c[y, x] = I['star'] if r.random() < 0.35 else I['cl0']
        mx, my, R = MOON
        for y in range(my - R, my + R + 1):
            for x in range(mx - R, mx + R + 1):
                if (x - mx) ** 2 + (y - my) ** 2 <= R * R + 1:
                    c[y, x] = I['moon']


MOON = (262, 24, 4)
CLOUDS = [cloud_sprite(PA, np.random.default_rng(s), w, h) for (s, w, h) in ((41, 44, 13), (42, 28, 9))]


def divide(c):
    top = line_of(DIVIDE, 3, 0.8, 2)
    snowline = np.full(W, 999)
    # snow covers the top quarter to third of the visible Divide (ref-1), lower on the faces under the peaks
    for x in range(W):
        near = min(abs(x - p[0]) for p in PEAKS)
        snowline[x] = top[x] + 10 + max(0, 9 - near // 3)
    snowline = snowline + vnoise(W, 6, 31, 1.0) + vnoise(W, 9, 32, 4.5)
    sh = vnoise2(W, H, 3, 5, 33)
    swob = vnoise(H, 3, 35, 1.6) + vnoise(H, 9, 36, 2.5)     # the lit/shade split wanders (no ruled seam)
    rk = vnoise2(W, H, 4, 9, 38)
    for x in range(40, W):
        # the light comes from the north (left/front): faces right of each summit's fall line are in shade;
        # the split runs down-right from each summit so the shaded faces read as broad planes (ref-1, ref-2)
        for y in range(top[x], WY + 1):
            if y < snowline[x]:
                pk = min(PEAKS, key=lambda p: abs(x - p[0]))
                shade = x > pk[0] + (y - pk[1]) * 0.7 + swob[y] and y - top[x] > 1
                n = 'sn1' if shade else 'sn0'
                if shade and sh[y, x] > 0.72:
                    n = 'sn2'
                if not shade and sh[y, x] < 0.06 and y - top[x] > 3:
                    n = 'gr0'                                   # rock ribs through the snow
            else:
                # bare greywacke below the snow: the same lit/shade split as the snow above, so the faces read
                # as planes running down from each summit rather than horizontal stripes
                pk = min(PEAKS, key=lambda p: abs(x - p[0]))
                shade = x > pk[0] + (y - pk[1]) * 0.7 + swob[y]
                n = 'gr2' if shade else 'gr1'
                # cycle 4 (lead review c3: one grey band with a level foot): snow reaches down the rock in
                # fingers and pockets that thin out with depth below the snowline (ref-1, ref-2)
                if rk[y, x] > 0.58 + 0.028 * (y - snowline[x]):
                    n = 'sn1' if shade else 'sn0'
            c[y, x] = I[n]
    # snow-filled gullies (ref-1): tongues that leave the snowfield and run down the fall line, 2 px then 1 px,
    # some forking; between them bare greywacke ribs. Lengths and spacing vary.
    q = np.random.default_rng(34)
    x = 44
    while x < W - 2:
        x += 6 + int(q.integers(0, 10))
        if x >= W:
            break
        pk = min(PEAKS, key=lambda p: abs(x - p[0]))
        drift = -0.25 if x < pk[0] else 0.25            # gullies fan away from the summit
        ln = 4 + int(q.exponential(8))
        fork = ln > 7 and q.random() < 0.4
        gx, gy = float(x), int(snowline[x]) - 1
        for i in range(ln):
            xi = int(round(gx))
            if not (40 <= xi < W - 1) or gy + i > WY - 6:
                break
            w = 2 if i < ln * 0.75 else 1
            for dx in range(w):
                c[gy + i, xi + dx] = I['sn2' if i > 1 else 'sn1']
            if fork and i == ln // 2:
                for j in range(1, ln // 2):
                    xf = xi - int(round(j * drift * 3)) - (1 if drift > 0 else -1)
                    if 40 <= xf < W and gy + i + j <= WY - 6:
                        c[gy + i + j, xf] = I['sn2']
            gx += drift
    return top


def haze_ridge(c):
    """The far bush ranges in the V, in haze: rounded summits with lit north spurs and shaded gullies."""
    t = line_of(HAZE, 5, 2.2, 6)
    sp = vnoise2(W, H, 6, 14, 37)
    for x in range(W):
        for y in range(t[x], WY + 1):
            d = y - t[x]
            nm = 'hz0' if d < 2 else ('hz1' if sp[y, x] > 0.45 else 'hz2')
            if d >= 2 and d < 4 and sp[y, x] > 0.6:
                nm = 'hz0'
            c[y, x] = I[nm]


def left_planes(c, m, t):
    """The left foothill (ref-1): a hazy blue-green bush range seen across the lake, drawn as a few big value
    planes. Spurs fall from its crest down to the right; each spur's sunlit north (left) flank is one lighter
    plane, its shaded flank one darker plane, the rest one mid tone (no blotches)."""
    SPURS = [(22, 1.15, 24, 4), (66, 1.7, 15, 5)]   # crest x, slope dy/dx, lit w, shade w
    wob = [vnoise(H, 5, 140 + i, 1.0) for i in range(len(SPURS))]
    for y in range(H):
        for x in range(W):
            if not m[y, x]:
                continue
            nm = 'fh2'
            for i, (sx, k, lw, sw) in enumerate(SPURS):
                y0 = t[min(W - 1, sx)]
                if y < y0:
                    continue
                xs = sx + (y - y0) / k + wob[i][y]            # the spur crest line at this row
                d = x - xs
                fade = min(1.0, (y - y0) / 30.0)
                if -lw * (0.4 + 0.6 * fade) <= d < 0:
                    nm = 'fh1'
                elif 0 <= d < sw:
                    nm = 'fh3'
            if y - t[x] < 2:
                nm = 'fh1'
            c[y, x] = I[nm]


def foothills(c):
    spur = vnoise2(W, H, 7, 16, 54)                  # spurs and gullies running down the bush slopes
    r = np.random.default_rng(55)
    for pts, seed, lit in ((LEFT_FH, 52, 'fh1'), (RIGHT_FH, 53, 'fh0')):
        t = line_of(pts, seed, 1.4, 3)
        px = [p[0] for p in pts]
        x0, x1 = min(px), min(W, max(px) + 1)
        m = np.zeros((H, W), bool)
        for x in range(x0, x1):
            for y in range(max(0, t[x]), WY + 1):
                m[y, x] = True
                v = spur[y, x]
                # base: spurs in light, gullies in shade, the far upper slopes a step lighter (aerial depth)
                nm = 'fh2' if v > 0.42 else 'fh3'
                if y - t[x] < 2:
                    nm = lit
                c[y, x] = I[nm]
        # bush canopy as crown lumps (3-5 px), lit on top, thicker on the spurs, sparse in the gullies
        if pts is LEFT_FH:
            left_planes(c, m, t)
            continue
        for k in range(int((x1 - x0) * 3.2)):
            cx, cy = int(r.integers(x0, x1)), int(r.integers(0, WY))
            if not m[cy, cx] or spur[cy, cx] < 0.3 + r.random() * 0.3:
                continue
            w = 3 + int(r.random() < 0.5)
            for dx in range(w):
                for dy, tone in ((0, lit), (1, 'fh2' if lit == 'fh0' else 'fh2')):
                    xx, yy = cx + dx, cy + dy + (1 if dx in (0, w - 1) and dy == 0 else 0)
                    if 0 <= xx < W and m[yy, xx]:
                        c[yy, xx] = I[tone]


def forest_wall(c):
    """Podocarp swamp forest on the far shore: low and level on the left, rising high on the right (ref-1),
    broken by narrow kahikatea spires (ref-6) standing above the canopy."""
    top = line_of(sq([(0, 108), (60, 110), (120, 111), (160, 110), (190, 106), (220, 98), (250, 88), (280, 76),
                   (300, 66), (320, 58)]), 61, 1.6, 2)
    lump = vnoise2(W, H, 6, 10, 62)
    for x in range(W):
        for y in range(top[x], WY + 1):
            d = y - top[x]
            v = lump[y, x]
            nm = 'fo1' if d < 2 else ('fo2' if v > 0.4 else 'fo3')
            if False:
                nm = 'fo3'                                  # the dark foot of the forest, broken (no ruled line)
            c[y, x] = I[nm]
    # canopy crowns (rimu, kamahi, rata): rounded lumps 3-5 px with a lit top, denser where the slope faces us
    q = np.random.default_rng(64)
    for k in range(900):
        cx, cy = int(q.integers(0, W)), int(q.integers(top.min(), WY + 1))
        if cy < top[cx] + 1 or lump[cy, cx] < 0.25 + q.random() * 0.35:
            continue
        w = 3 + int(q.random() < 0.6) + int(q.random() < 0.2)
        for dx in range(w):
            edge = dx in (0, w - 1)
            for dy, tone in ((0, 'fo0' if not edge else 'fo1'), (1, 'fo1'), (2, 'fo2')):
                xx, yy = cx + dx, cy + dy + (1 if edge else 0)
                if 0 <= xx < W and top[xx] <= yy <= WY:
                    c[yy, xx] = I[tone]
    r = np.random.default_rng(63)
    spires = sorted(set(int(v) for v in r.integers(0, W, 22)))
    for x in spires:
        # kahikatea (ref-1, ref-6): tall narrow columnar crowns of bunched clumps standing above the canopy;
        # each tree its own height, width and lumps (no stamped stick, no bare 1-px trunk)
        h = int(8 + r.integers(0, 12) + (top[x] < 70) * 5)
        wmax = 2 + int(r.integers(0, 3))                   # 2-4 px at the widest
        base = top[x] + 3
        lumps = r.integers(-1, 2, h + 2)
        lean = int(r.integers(-1, 2))
        for k in range(h):
            y = base - k
            s = k / max(1, h - 1)                          # 0 at the base, 1 at the tip
            w = wmax if s < 0.55 else (wmax - 1 if s < 0.85 else 1)
            w = max(1 if k >= h - 2 else 2, w + (lumps[k // 2] if 0.15 < s < 0.8 else 0))
            x0 = x - w // 2 + (lean if s > 0.6 else 0)
            for dx in range(w):
                if 0 <= x0 + dx < W and 0 <= y < H:
                    c[y, x0 + dx] = I['kh0' if dx < 2 and w >= 4 else 'kh1']
    return top


def mirror(c, night=False):
    """The whole-pixel mirror through the in-palette reflection table (static: the lake is calm). Clouds high
    in the sky would mirror at the near bank, where the water shows the bank's own dark reflection instead
    (lead review c2): the mirror source carries the cloudless sky, and the last rows before the near bank
    take the bank's reflection."""
    rmap = np.array([I[REFL[n]] for n in NAMES])
    src = c.copy()
    clear = np.zeros_like(c)
    sky(clear, night)
    cloud = np.isin(src, [I['cl0'], I['cl1'], I['cl2'], I['cl3']])
    src[cloud] = clear[cloud]
    for y in range(WY + 1, 182):
        sy = 2 * WY - y + 1
        if sy < 0:
            c[y] = I['wa3']
            continue
        c[y] = rmap[src[sy]]
    bt = 180 + vnoise(W, 11, 81, 2) + vnoise(W, 3, 82, 1)       # the near bank's top (as near_bank draws it)
    # cycle 4 (lead review c3: a plain dark strip along the near bank): no flat band; the sedge and flax
    # at the bank's edge reflect as ragged dark blade tips hanging into the water, in clumps of 2-px blades
    q = np.random.default_rng(93)
    hb = np.zeros(W, int)
    x = 0
    while x < W:
        ln = int(q.integers(3, 14))
        base = int(q.integers(1, 4))
        for xx in range(x, min(W, x + ln)):
            e = min(xx - x, x + ln - 1 - xx)
            hb[xx] = base + min(e, 3) + (2 if (xx // 2) % 3 == 0 and e > 0 else 0)
        x += ln + int(q.integers(0, 6))
    hb = (hb // 1)
    hb[1::2] = hb[0::2][:len(hb[1::2])]                      # 2-px blades (no 1-px sticks)
    for x in range(W):
        for y in range(max(WY + 1, bt[x] - hb[x]), min(H, bt[x] + 1)):
            c[y, x] = I['fx3'] if bt[x] - y > 0 else I['bank2']
    # cycle 5 (lead review c4: the waterline was one straight full-width line): near the axis the reflection
    # is the forest foot's shadow (no lit crowns mirrored into symmetric rings), with a wandering lower edge
    soft = {I['fo0']: I['fo2'], I['fo1']: I['fo2'], I['kh0']: I['fo3']}
    rdep = 4 + vnoise(W, 9, 95, 3.0)
    for x in range(W):
        for y in range(WY + 1, WY + 1 + int(rdep[x])):
            v = int(c[y, x])
            c[y, x] = soft.get(v, v)
    # the shore itself: headlands and bays of the swamp forest's foot, each run its own length; 1-px steps
    # between runs only where neighbours differ by 1, so no comb of notches
    q = np.random.default_rng(96)
    lip = np.zeros(W, int)
    x, d = 0, 0
    while x < W:
        ln = int(q.integers(8, 40))
        nd = int(q.choice([0, 0, 1, 2, 3, 2, 1]))
        for xx in range(x, min(W, x + ln)):
            e = xx - x
            lip[xx] = d + int(np.sign(nd - d)) * min(abs(nd - d), e // 2)   # ramp 1 px per 2 columns
        d = nd
        x += ln
    for x in range(W):
        for k in range(lip[x]):
            y = WY + 1 + k
            # the forest foot over the water: dark, the lowest row a shade of the bank's edge
            c[y, x] = I['fo3']
    # low shore scrub (manuka, flax) on the headlands, standing in front of the forest wall: rounded crowns
    # of different widths, lit on top-left, so the shore has relief instead of one ruled edge (ref-1)
    q = np.random.default_rng(99)
    x = 0
    while x < W:
        w = int(q.integers(4, 11))
        if lip[min(W - 1, x + w // 2)] >= 1 and q.random() < 0.8:
            base = WY + lip[min(W - 1, x + w // 2)]
            h = int(q.integers(2, 5)) + (w > 7)
            pk = x + int(w * q.uniform(0.3, 0.6))
            for xx in range(x, min(W, x + w)):
                e = (pk - xx) / max(1, pk - x) if xx < pk else (xx - pk) / max(1, x + w - 1 - pk)
                top = base - int(round(h * (1 - e ** 2)))
                for y in range(top, base + 1):
                    if y == top and xx <= pk:
                        n = 'fo0'
                    elif y == top or (xx > pk + 1 and y < base):
                        n = 'fo1' if xx <= pk + 1 else 'fo2'
                    else:
                        n = 'fo2' if y < base else 'fo3'
                    c[y, xx] = I[n]
            x += w - int(q.integers(0, 3))
        else:
            x += w + int(q.integers(2, 10))
    # the broken waterline at the far shore (pixlib rule: never one ruled line): short sky-lit calm runs
    q = np.random.default_rng(94)
    x = int(q.integers(0, 10))
    while x < W:
        ln = int(q.integers(4, 16))
        if q.random() < 0.0:   # (dashes at even spacing read as a dotted rule; left off)
            for xx in range(x, min(W, x + ln)):
                c[WY + 1, xx] = I['wa1'] if not night else I['wa2']
        x += ln + int(q.integers(6, 24))


def lake(c, night, f=0):
    # a few horizontal breaks only (calm morning): long thin streaks in the sky reflection, none near the shore
    r = np.random.default_rng(71)
    for k in range(14):
        y = int(r.integers(WY + 10, 178))
        y = WY + 10 + (y - WY - 10) * 2 // 3           # cycle 5: keep the breaks off the near bank's water
        x0, ln = int(r.integers(0, W - 20)), int(r.integers(8, 30))
        # each break glides 3 px and fades, then re-forms: 12 steps of 6 frames = one loop of NF = 72
        st = (f // 6 + k * 5) % 12
        if st >= 9:
            continue
        x0 += (st // 3) * (1 if k % 2 else -1)
        ln -= (ln // 3) * (st // 7)
        for x in range(max(0, x0), min(W, x0 + ln)):
            if c[y, x] in (I['wa0'], I['wa1'], I['wa2']):
                c[y, x] = I['wa1'] if c[y, x] != I['wa1'] else I['wa0']


def near_bank(c):
    t = 180 + vnoise(W, 11, 81, 2) + vnoise(W, 3, 82, 1)
    bk = vnoise(W, 13, 83, 4)
    tn = vnoise2(W, H, 10, 4, 84)                    # tussock patches (2-D noise: no plaid, no streaks)
    for x in range(W):
        for y in range(t[x], H):
            d = y - t[x]
            n = 'bank0' if d == 0 else ('bank1' if d < 9 + bk[x] else 'bank2')
            if False:   # (cycle 3: tussock patches read as camouflage; the bank stays one calm band)
                n = 'bank0' if d < 12 + bk[x] else 'bank1'
            elif False:
                n = 'bank2'                                       # wet hollows
            c[y, x] = I[n]
    # cycle 4 (lead review c3: the bank was two plain bands): tussock and sedge mounds of different widths and
    # heights, drawn far to near, smaller toward the water, each lit on top-left and shaded on its right flank
    q = np.random.default_rng(87)
    mounds = []
    for k in range(24):
        x0 = int(q.integers(-6, W))
        dep = q.random() ** 0.8
        y0 = int(t[min(W - 1, max(0, x0))] + 3 + dep * (H - t.min() - 2))
        w = int(8 + dep * 18 + q.integers(0, 8))
        h = int(2 + dep * 2 + q.integers(0, 2))
        mounds.append((y0, x0, w, h, q.random()))
    for (y0, x0, w, h, sk) in sorted(mounds):
        pk = x0 + int(w * (0.3 + 0.4 * sk))
        qb = np.random.default_rng(int(sk * 1e6))
        blades = qb.integers(0, 4, w // 2 + 2)              # cycle 5: tussock blade tips on the crown, 2 px wide
        for x in range(x0, x0 + w):
            if not 0 <= x < W:
                continue
            e = (pk - x) / max(1, pk - x0) if x < pk else (x - pk) / max(1, x0 + w - pk)
            top = y0 - int(round(h * (1 - e ** 1.6)))
            bl = int(blades[(x - x0) // 2]) if e < 0.9 else 0
            for y in range(max(t[x] + 1, top - bl), min(H, y0 + 1)):
                d = y - top
                if d < 0:
                    n = 'fx0' if x <= pk else 'fx1'           # blade tips: straw-lit on the sun side
                elif d == 0 and x < pk + 1:
                    n = 'fx1'
                elif x > pk + (w // 5):
                    n = 'bank1' if d < 3 else 'bank2'
                else:
                    n = 'bank0' if d < 3 else 'bank1'
                c[y, x] = I[n]
    # a few schist stones bedded in the bank (ref-3), each its own size and tilt, lit top-left, shaded right
    q = np.random.default_rng(91)
    for (sx, w, h) in ((108, 17, 6), (232, 13, 5)):
        sy = int(t[sx] + 10 + q.integers(4, 14))
        tl = q.uniform(-0.3, 0.3)
        for x in range(sx, min(W, sx + w)):
            u = (x - sx) / max(1, w - 1)
            top = sy - int(round(h * (1 - abs(2 * u - 1) ** 2.5) + tl * (u - 0.5) * h))
            for y in range(top, min(H, sy + 1)):
                n = 'gr0' if (y == top and u < 0.6) else ('gr2' if u > 0.65 or y >= sy - 1 else 'gr1')
                c[y, x] = I[n]
        for x in range(sx - 1, min(W, sx + w + 1), 2):     # tussock blades in front of the stone's foot
            if 0 <= x < W - 1 and q.random() < 0.6:
                for y in range(sy - int(q.integers(1, 3)), min(H, sy + 2)):
                    c[y, x] = c[y, x + 1] = I['fx1']
    # harakeke fans: stiff sword leaves from one base, arching out, with dark flower stalks (ref-3, ref-5)
    def flax(bx, by, h, n, seed, stalks=1, tilt=0.0, spread=1.0):
        q = np.random.default_rng(seed)
        angs = [tilt + spread * (-1.0 + 2.0 * k / max(1, n - 1)) + q.uniform(-0.12, 0.12) for k in range(n)]
        lens = [h * (0.6 + 0.4 * (1 - abs(a))) * q.uniform(0.85, 1.1) for a in angs]
        for s_ in range(stalks):                            # 0-3 dark flower stalks, each its own height and lean
            sx = bx + int(q.integers(-3, 4)) + s_ * 3
            sh_ = int(h * q.uniform(0.8, 1.3))
            sl = int(q.choice([-14, 12, 20, 0]))
            for i in range(sh_):
                y = by - i
                x = sx + (i // sl if sl else 0)
                if 0 <= x < W and 0 <= y < H:
                    c[y, x] = I['stalk']
                    if (i < sh_ * 0.75 or i % 3 == 0) and x + 1 < W:   # a stout stalk (2 px), pods at the tip
                        c[y, x + 1] = I['stalk']
        order = sorted(range(n), key=lambda k: -abs(angs[k]))  # outer leaves first, the upright centre on top
        for k in order:
            ang, ln = angs[k], lens[k]
            lit = ang < 0.05
            for i in range(int(ln)):
                s = i / ln
                x = int(round(bx + np.sin(ang) * i * 0.6 + np.sign(ang) * (s ** 2.2) * h * 0.3))
                y = int(round(by - i * np.cos(ang * 0.75)))
                col = ('fx0' if s > 0.35 else 'fx1') if lit else ('fx2' if s > 0.35 else 'fx3')
                if 0 <= x < W and 0 <= y < H:
                    c[y, x] = I[col]
                    if s < 0.8 and 0 <= x + 1 < W:
                        c[y, x + 1] = I['fx1' if lit else 'fx3']
    flax(16, H - 1, 36, 17, 1, stalks=2, tilt=0.15, spread=1.1)
    flax(52, H + 1, 22, 10, 2, stalks=0, tilt=-0.25, spread=0.7)
    flax(296, H - 1, 42, 19, 3, stalks=3, tilt=-0.1, spread=1.0)
    flax(258, H + 2, 20, 9, 4, stalks=0, tilt=0.3, spread=0.8)
    flax(158, H + 3, 14, 8, 5, stalks=1, tilt=-0.2, spread=0.6)
    flax(222, H + 4, 11, 6, 6, stalks=0, tilt=0.1, spread=1.2)
    flax(100, H + 5, 9, 6, 7, stalks=0, tilt=0.35, spread=0.5)
    # (cycle 3: five more small fans along the bottom edge read as a stamped row; groups now uneven)
    # sedges and raupo along the water's edge: short upright blades in clumps of varied height
    q = np.random.default_rng(88)
    for k in range(46):
        x = int(q.integers(0, W))
        hgt = int(q.integers(2, 7))
        for j in range(int(q.integers(2, 5))):
            xx = x + j * 2 - 2
            if not 0 <= xx < W:
                continue
            for i in range(hgt - (j % 2)):
                y = t[xx] + 1 - i
                if 0 <= y < H:
                    c[y, xx] = I['fx2' if i < hgt - 2 else 'fx1']


NF, FRAME_MS = 72, 90                   # 6.5 s loop at 11.1 fps
_CACHE = {}


def kahu(c, f):
    """A kahu (swamp harrier, 1.2 m span) gliding right to left once per loop, wings in a shallow V;
    off-screen at the seam."""
    x = int(W + 12 - f * (W + 24) / NF)
    y = 58 + int(round(2 * np.sin(2 * np.pi * f / NF)))
    shape = [(-3, -1), (-2, -1), (-1, 0), (0, 0), (1, 0), (2, -1), (3, -1)]
    if (f // 9) % 4 == 3:
        shape = [(-3, 0), (-2, -1), (-1, 0), (0, 0), (1, 0), (2, -1), (3, 0)]        # a slow wing beat
    for dx, dy in shape:
        if 0 <= x + dx < W:
            c[y + dy, x + dx] = I['fo3']


def frame(night, f=0):
    if night not in _CACHE:
        _CACHE[night] = static(night)
    pre, post = _CACHE[night]
    c = pre.copy()
    mark('land', c)
    lake(c, night, f)
    mark('lake-breaks', c)
    c = np.where(post >= 0, post, c)
    mark('bank', c)
    if not night:
        kahu(c, f)
        mark('kahu', c)
    return c


class AorakiScene:
    """export_scene adapter: .P.cols (the set's palette as RGB tuples) and .frame(fi)."""
    class _P:
        pass

    def __init__(self, tod):
        self.night = tod == 'night'
        self.P = self._P()
        self.P.cols = [hexrgb((NIGHT if self.night else DAY)[n]) for n in NAMES]

    def frame(self, fi):
        return frame(self.night, fi)


def static(night):
    """Everything that does not move: the land (pre) and the near bank overlay (post, -1 = see-through)."""
    c = np.zeros((H, W), np.int16)
    sky(c, night)
    if not night:
        blit(c, CLOUDS[0], 236, 14)       # fair-weather cumulus high on the right, out of the title corner
        blit(c, CLOUDS[1], 60, 50)        # behind the left foothill
    divide(c)
    haze_ridge(c)
    foothills(c)
    forest_wall(c)
    # the reed and flax margin of the far shore (ref-1, ref-2: a yellow-green strip at the foot of the low
    # forest on the left, fading out where the forest rises): broken runs, 1-2 rows, no ruled line
    q = np.random.default_rng(97)
    hn = vnoise(W, 4, 98, 1.6)
    x = 0
    while x < 0:      # (tried in cycle 3: at this scale the margin read as flat dashes; left off)
        if q.random() < 0.8 - x / 250:
            for xx in range(x, min(W, x + ln)):
                e = min(xx - x, x + ln - 1 - xx)               # runs taper at both ends
                th = max(1, min(3, 1 + hn[xx] + (1 if e > 2 else 0) + (1 if (xx * 5 + x) % 7 == 0 else 0)))
                for k in range(th):
                    c[WY - k, xx] = I['fx0' if k == th - 1 and th > 1 else 'fx1']
        x += ln + int(q.integers(3, 12))
    land = np.zeros((H, W), bool)
    land[20:WY + 1] = True
    land &= ~np.isin(c, [I['star'], I['cl0'], I['moon']])
    despeckle(c, mask=land)
    mirror(c, night)
    water = np.zeros((H, W), bool)
    water[WY + 1:] = True
    water &= c != I['moon']
    despeckle(c, mask=water)
    pre = c.copy()
    post = np.full((H, W), -1, np.int16)
    near_bank(post)
    comp = np.where(post >= 0, post, pre)
    despeckle(comp, mask=(post >= 0) & (post != I['stalk']))
    post = np.where(post >= 0, comp, -1).astype(np.int16)
    return pre, post


def to_img(c, night, scale=SCALE):
    pal = np.array([hexrgb((NIGHT if night else DAY)[n]) for n in NAMES], dtype=np.uint8)
    return Image.fromarray(pal[c], 'RGB').resize((W * scale, H * scale), Image.NEAREST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--no-loop', action='store_true')
    ap.add_argument('--export', default=None, help='also write the app layer folder (summit-pixel-layers/1) here')
    ap.add_argument('--check', action='store_true', help='with --export: recompose every loop frame from the files')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.export:
        res = export_scene(lambda tod: AorakiScene(tod), {'noon': 'noon', 'night': 'night'}, a.export, NF,
                           FRAME_MS, check=a.check)
        print('export', a.export, 'differing pixels per set (recomposed from the files):', res)
    for hh, night in (('12.00', False), ('21.00', True)):
        c = frame(night)
        to_img(c, night, 1).save(os.path.join(a.out, 'aoraki-h%s-native.png' % hh))
        p = os.path.join(a.out, 'aoraki-h%s-app.png' % hh)
        to_img(c, night).save(p)
        arr = np.asarray(Image.open(p).convert('RGB')).astype(int)
        blocks = arr.reshape(H, 4, W, 4, 3)
        nonuni = int((blocks != blocks[:, :1, :, :1, :]).any(axis=(1, 3, 4)).sum())
        cols = {tuple(v) for v in arr.reshape(-1, 3)}
        allowed = {hexrgb(v) for v in (NIGHT if night else DAY).values()}
        print('h%s colours=%d nonuniform4x4=%d offpalette=%d' % (hh, len(cols), nonuni,
                                                               sum(1 for k in cols if k not in allowed)))
    if a.no_loop:
        return
    for night, name in ((False, 'b-pixel-aoraki-loop.gif'),):
        frames = [frame(night, f) for f in range(NF + 1)]           # frame NF computed, not wrapped
        seam = int((frames[NF] != frames[0]).sum())
        steps = [int((frames[i + 1] != frames[i]).sum()) for i in range(NF)]
        print(name, 'seam pixels (frame N vs 0) =', seam, 'seam step (last->first) =', steps[-1],
              'max step =', max(steps[:-1]))
        pal = np.array([hexrgb((NIGHT if night else DAY)[n]) for n in NAMES], dtype=np.uint8)
        flat = pal.reshape(-1).tolist() + [0] * (768 - pal.size)
        ims = []
        for c in frames[:NF]:
            im = Image.fromarray(c.astype(np.uint8), 'P')
            im.putpalette(flat)
            ims.append(im.resize((W * SCALE, H * SCALE), Image.NEAREST))
        ims[0].save(os.path.join(a.out, name), save_all=True, append_images=ims[1:], duration=FRAME_MS,
                    loop=0, optimize=False, disposal=1)


if __name__ == '__main__':
    main()
