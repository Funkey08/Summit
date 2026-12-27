"""Mont Blanc from the Refuge du Lac Blanc (2,352 m, Aiguilles Rouges), looking south across the Chamonix valley,
pixel set. FIRST PASS (cycle 3, in progress).

Native canvas 320x205, every pixel an index into one named palette keyframed per time of day (noon = a clear July
day; night = moon, stars, the lit refuge and headlamps on the Gouter ridge: the normal route leaves the Gouter hut
around 01:00-02:00). Scaled x4 to the 1280x820 app crop.
Composition from notes.md (positions from the view data) and ref-1/ref-2: dark granite Aiguilles de Chamonix on the
left, the broad white dome of Mont Blanc at 50 % width, the Dome du Gouter and the Bionnassay/Gouter ridge falling
right, glacier tongues (Bossons, Taconnaz) reaching toward the valley, the forested valley side in haze with a
morning mist band, the gneiss slope of the Aiguilles Rouges rising into the right, a near terrace of polished gneiss
slabs, grass and July snow patches, the refuge's two dark chalets on the right shoulder.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/mont-blanc.py --out <dir>
"""
import argparse, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib.sky import paint_sky, cloud_sprite, blit          # noqa: E402  (shared set library)
from pixlib.canvas import despeckle                           # noqa: E402
from pixlib.export import mark, export_scene                  # noqa: E402  (app export, cycle 6)

W, H, SCALE = 320, 205, 4
NAMES = ('sky0 sky1 sky2 sky3 sky4 cl0 cl1 cl2 cl3 sn0 sn1 sn2 sn3 gr0 gr1 gr2 gr3 hz0 hz1 hz2 '
         'fv0 fv1 fv2 fv3 gn0 gn1 gn2 gn3 gs0 gs1 gs2 wood roof lamp star moon rf0 rf1 st0 ar0 lx0 lx1 mo0').split()
I = {n: i for i, n in enumerate(NAMES)}
DAY = dict(
    sky0='#2c5fab', sky1='#386fbb', sky2='#4683c9', sky3='#5e9bd6', sky4='#86b6e2',
    cl0='#ffffff', cl1='#e6edf6', cl2='#c6d3e5', cl3='#a2b4cf',
    sn0='#fbfcfe', sn1='#dfe7f3', sn2='#bccbe2', sn3='#93a6c8',            # snow: lit, light shade, shade, deep
    gr0='#8a8a98', gr1='#5f6274', gr2='#45485a', gr3='#30323f',            # Chamonix granite, cool
    hz0='#9fb1c9', hz1='#7f95b2', hz2='#677f9e',                           # valley haze / far slopes
    fv0='#5d7d6a', fv1='#466752', fv2='#355341', fv3='#253d30',            # spruce/larch valley side in haze
    gn0='#b3b7a6', gn1='#8f9585', gn2='#6c7265', gn3='#4b5148',            # Aiguilles Rouges gneiss
    gs0='#9aa457', gs1='#76823f', gs2='#55602e',                           # alpine grass
    wood='#5a3e2c', roof='#3b3534', lamp='#ffd27a', star='#f4f0dc', moon='#f3eed2',
    rf0='#a3a8b9', rf1='#878da3', st0='#77746c', ar0='#b4505e',           # far rock band; stone footings
    lx0='#86a065', lx1='#66814f', mo0='#8e8a82')                          # larch (fresh July green); snout moraine
NIGHT = dict(
    sky0='#04070f', sky1='#080e1f', sky2='#0d1630', sky3='#132042', sky4='#1a2a52',
    cl0='#6a789f', cl1='#535f88', cl2='#3e4a72', cl3='#2d3758',
    sn0='#aab6df', sn1='#8794c4', sn2='#6876a8', sn3='#4e5a8a',            # cycle 7: one value step down
                                                                           # (auditor c6: day-for-night snow)
    gr0='#3d4262', gr1='#2e3350', gr2='#232741', gr3='#181b2f',
    hz0='#2b3961', hz1='#233056', hz2='#1d284b',
    fv0='#27353f', fv1='#202c35', fv2='#1a242d', fv3='#151d25',            # cycle 5: forest above the near
    gn0='#2b303e', gn1='#21252f', gn2='#191c25', gn3='#12141b',            # slope in value (far lighter)
    gs0='#222a24', gs1='#1b211c', gs2='#141915',
    wood='#2a1f1c', roof='#16151a', lamp='#ffd27a', star='#f4f0dc', moon='#f3eed2',
    rf0='#454b6b', rf1='#373c59', st0='#2a2a30', ar0='#2c2027',
    lx0='#2c3a3c', lx1='#243034', mo0='#3a3d4c')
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


def _cellhash(a, b):
    h = (a * 374761393 + b * 668265263) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return h ^ (h >> 16)


def line_of(pts, seed=0, amp=0.0, step=3):
    px, py = zip(*pts)
    t = np.interp(XS, px, py)
    if amp:
        t = t + vnoise(W, step, seed, amp)
    return np.round(t).astype(int)


# ------------------------------------------------------------------ silhouettes (notes.md table, ref-1)
# Aiguilles de Chamonix (needles, left), Plan, Midi, Tacul, the Mont Blanc dome, Dome du Gouter, Bionnassay.
MASSIF = [(0, 97), (14, 93), (30, 91), (46, 90), (60, 89), (70, 86), (79, 81), (88, 82), (100, 80), (110, 78),
          (118, 74), (124, 75), (132, 73), (140, 70.5), (146, 69), (152, 67.6), (158, 66.6), (163, 66.2), (168, 66.5),
          (174, 67.4), (182, 69.2), (190, 72.5), (202, 77), (211, 80), (222, 84), (232, 88), (240, 93), (247, 94), (254, 97), (262, 98),
          (276, 103), (292, 108), (320, 113)]
# granite needles standing above the base line: (x, height, half-width at base)
NEEDLES = [(4, 5, 3), (13, 10, 2), (17, 6, 2), (31, 8, 5), (44, 6, 2), (49, 13, 3), (53, 8, 2), (67, 5, 5),
           (80, 7, 3), (84, 4, 2), (95, 3, 4), (122, 4, 2)]   # clustered groups (Charmoz/Grepon, Blaitiere, Plan),
                                                             # last: the Aiguille du Midi on the Tacul shoulder
PEAKS = [(163, 66), (79, 77), (121, 71), (211, 80), (248, 90)]


def _tele(pts, base=124, k=1.16, k_dome=1.38):   # pm9: needles 1.28 (auditor c8: Aiguilles as tall as the dome)
    """Photo (telephoto) framing: the massif's rise above the valley line drawn 1.45x (ref-1 framing); cycle 5: the
    dome side (x >= 120) only 1.3x so the dome sits lower against the needles (auditor c4, ref-2)."""
    return [(x, int(round(base - (base - y) * (k if x < 104 else (k_dome if x >= 120 else
                                                                   k + (k_dome - k) * (x - 104) / 16))))) for x, y in pts]


MASSIF, PEAKS = _tele(MASSIF), _tele(PEAKS)
NEEDLES = [(x, int(round(h * 0.85)), w) for x, h, w in NEEDLES]   # cycle 5: spires below the dome's top (notes:
                                                                   # Mont Blanc 8.3 deg up, the Plan 7.0)
VALLEY = [(0, 128), (40, 124), (80, 121), (120, 120), (160, 121), (200, 123), (240, 126), (280, 128), (320, 130)]
NEAR = [(0, 170), (30, 166), (70, 163), (110, 160), (150, 155), (190, 146), (224, 134), (252, 122), (276, 113),
        (298, 106), (320, 101)]
REFUGE = (280, 124)            # cycle 7: on a shelf below the crest (was (276, 112), on the skyline edge)
HAZE_DOME = True
MOON = (268, 24, 5)            # upper right (the upper-left sky stays calm for a title); waxing, not the set sprite


def sky(c, night):
    paint_sky(PA, c, bottom=110, calm=70, ramp='sky')
    if night:
        r = np.random.default_rng(5)
        for k in range(150):
            x, y = int(r.integers(0, W)), int(r.integers(0, 96))
            if y < 60 or r.random() < 0.4:
                c[y, x] = I['star'] if r.random() < 0.35 else I['cl0']
        mx, my, R = MOON
        for y in range(my - R, my + R + 1):
            for x in range(mx - R, mx + R + 1):
                if (x - mx) ** 2 + (y - my) ** 2 <= R * R + 1:
                    lit = (x - mx + 3) ** 2 + (y - my) ** 2 > (R - 1) ** 2 + 2
                    c[y, x] = I['moon'] if lit or x > mx else I['sky1']


CLOUDS = [cloud_sprite(PA, np.random.default_rng(s), w, h) for (s, w, h) in ((51, 40, 13), (52, 26, 9))]


def _rag_base(s, seed):
    """Cycle 7 (auditor c6: loaf clouds with a dead-flat dashed shadow row): the dashed bottom row becomes a few
    hanging lobes 3-6 px wide of the shade tone (cl2/cl3 two rows), with gaps of 2-4 px, so the base is uneven."""
    s = s.copy()
    r = np.random.default_rng(seed)
    hh, ww = s.shape
    last = hh - 1
    s[last][s[last] >= 0] = -1                           # drop the dashed row
    L = last - 1
    cols = np.where(s[L] >= 0)[0]
    if len(cols) == 0:
        return s
    # the base profile steps by a row in runs of 3-6 px: some runs tuck up, some hang a lobe one row lower
    x = int(cols.min())
    mode = int(r.integers(0, 3))
    while x <= cols.max():
        lw = int(r.integers(3, 7))
        for xx in range(x, min(x + lw, int(cols.max()) + 1)):
            if s[L, xx] < 0:
                continue
            if mode == 0 and s[L - 1, xx] >= 0 and xx not in (cols.min(), cols.max()):
                s[L, xx] = -1                            # tucked up
            elif mode == 2 and cols.min() + 2 < xx < cols.max() - 2:
                s[L + 1, xx] = s[L, xx]                  # a lobe hangs one row lower
        mode = (mode + 1 + int(r.integers(0, 2))) % 3
        x += lw
    for yy in (L, L + 1):                                # no 1-px stubs left on the base
        for xx in range(ww):
            if s[yy, xx] >= 0 and (xx == 0 or s[yy, xx - 1] < 0) and (xx == ww - 1 or s[yy, xx + 1] < 0):
                s[yy, xx] = -1
    return s


CLOUDS = [_rag_base(s, 300 + k) for k, s in enumerate(CLOUDS)]


def massif(c):
    top = line_of(MASSIF, 3, 0.8, 2)
    for (nx, nh, hw) in NEEDLES:                         # needles: sharp spires, each its own lean and width
        lean = 1 if (nx * 7) % 3 == 0 else (-1 if (nx * 7) % 3 == 1 else 0)
        for dx in range(-hw - 2, hw + 3):
            x = nx + dx
            if not 0 <= x < W:
                continue
            side = hw + 1.5 + (lean if dx > 0 else -lean) * 1.5
            ty = top[nx] - nh + int(round(max(0, abs(dx) - 0.5) * nh / max(1.0, side)))
            top[x] = min(top[x], ty)
    m = np.zeros((H, W), bool)
    for x in range(W):
        m[top[x]:VALLEY_T[x] + 1, x] = True
    swob = vnoise(H, 3, 35, 1.6) + vnoise(H, 9, 36, 2.5)
    # snow: the dome and the Gouter side are white down to ~y 100; the needles are rock with snow below them
    sl = np.where(XS < 100, 90, np.where(XS < 250, 104, 96)) + vnoise(W, 9, 37, 6) + vnoise(W, 4, 38, 2)
    sl = np.minimum(sl, VALLEY_T - 8)
    big = vnoise2(W, H, 14, 6, 39)
    rocks = vnoise2(W, H, 7, 4, 40)
    benchn = vnoise2(W, 4, 9, 2, 41)[1]
    benchy = vnoise(W, 13, 42, 5) + vnoise(W, 5, 43, 1)
    bench2 = vnoise2(W, H, 10, 4, 44)                  # cycle 5: coarser, so the ledge snow breaks into patches
    # the lit/shade split follows the skyline: a face is in shade where the ridge above it falls to the right;
    # sampled further left lower down, so shade planes run down-right from each summit (no vertical seams)
    falls = np.zeros(W, bool)
    falls[3:-3] = top[6:] - top[:-6] > 1
    # cycle 5: a lit run narrower than 6 columns between shade planes drew a thin diagonal white/grey streak
    # down the Gouter side (read as a drip / light beam): such short lit runs take the shade
    x = 0
    while x < W:
        if not falls[x]:
            x2 = x
            while x2 < W and not falls[x2]:
                x2 += 1
            if x2 - x < 6 and x > 0 and x2 < W:
                falls[x:x2] = True
            x = x2
        else:
            x += 1
    # cycle 6: the needles/dome boundary was the column x = 100 (a ruled vertical rock/snow edge 190 app px tall);
    # it now leans (rock buttress widening toward its foot) and wanders a pixel or two
    xbn = vnoise(H, 5, 86, 1.5)
    XB = [100 + int(round((y - 80) * 0.4)) + int(xbn[y]) for y in range(H)]
    for x in range(W):
        for y in range(top[x], VALLEY_T[x] + 1):
            xs_ = int(np.clip(x - (y - top[x]) * 0.6 + swob[y], 0, W - 1))
            shade = bool(falls[xs_])
            left = x < XB[y]
            needle_zone = left and y < top[x] + 12
            snowy = (y < sl[x] and not needle_zone) or (needle_zone and big[y, x] > 0.84 and y > top[x] + 3)
            if left:
                # the needles (ref-1, ref-2): bare granite, snow only on ledges of the glacier bench below them
                # (patchy, at varying heights and thickness, never one belt) and in a few couloirs (drawn below)
                bt = 3 + int(benchn[x] * 5)
                snowy = sl[x] - 4 - benchy[x] <= y < sl[x] - 4 - benchy[x] + bt and bench2[y, x] > 0.5
            if abs(x - 122) <= 3 and y < top[x] + 8:
                snowy = False                             # the Midi's granite spire stands out of the snow
            if False:
                snowy = False                             # bare granite faces among the needles
            if snowy:
                n = 'sn1' if shade else 'sn0'
                if shade and big[y, x] > 0.78:
                    n = 'sn2'
                if False and x > 110 and y > top[x] + 8 and rocks[y, x] > 0.86:   # (read as holes; off)
                    n = 'gr2' if shade else 'gr1'           # rock outcrops in the snow (Rochers Rouges, ribs)
            else:
                n = 'gr2' if shade else 'gr1'
                if not shade and y - top[x] < 2 and left:
                    n = 'gr0'
                if y >= sl[x] + (0 if not left else -4 - benchy[x]):
                    n = 'rf1' if shade else 'rf0'          # the lower rock band is far: lighter, toward the haze
                    if not left and shade and HAZE_DOME:
                        n = 'hz1'                          # cycle 7: the dome's foot sits behind the needles (ref-1:
                                                           # bluer, hazier than the needles' own rock)
                    if left:
                        n = 'gr1' if shade else 'rf1'      # under the needles one step darker (no pale wall)
            c[y, x] = I[n]
    # cycle 6: where the leaning needles/dome edge meets the rock band, a shade-snow column 1 px wide was left
    # between rock and lit snow (a hairline): it takes the lit snow
    for y in range(H):
        for x in range(88, 118):
            if c[y, x] == I['sn1'] and c[y, x + 1] == I['sn0'] and c[y, x - 1] not in (I['sn0'], I['sn1'], I['sn2']):
                c[y, x] = I['sn0']
    # couloirs between the needles: from each notch down to the glacier bench, 2-3 px, drifting a little
    nx_ = [n[0] for n in NEEDLES if n[0] < 100]
    for gi, (a_, b_) in enumerate(zip(nx_[:-1], nx_[1:])):
        if b_ - a_ < 8 or gi % 3 == 1:
            continue                                      # only a few, wider gaps hold a couloir
        xn = (a_ + b_) // 2
        y = top[xn] + 2 + (gi * 5) % 7                    # each starts at its own height
        k = 0
        while y < sl[xn] - 4 - benchy[xn] and k < 60:
            xx = xn + (k // 5) * (1 if xn % 2 else -1) // 2
            for dx in range(2 + min(3, k // 4)):            # cycle 5: a wedge widening down-slope, not a streak
                                                          # (cycle 7: widens faster; c6 auditor saw hairlines)
                if 0 <= xx + dx < W and m[y, xx + dx]:
                    c[y, xx + dx] = I['sn1']
            y += 1
            k += 1
    # serac steps across the dome (ref-1): a few long broken bands of light shade, dipping gently right
    for (x0, x1, y0) in ():      # (serac steps read as dash lines at this size; left off)
        ev = vnoise(W, 6, x0 + 7, 1.0)
        for x in range(x0, x1):
            if (x - x0) % 23 > 19:
                continue                                  # broken, not a ruled line
            yb = y0 + (x - x0) // 14 + ev[x]
            for k in range(2):
                if c[yb + k, x] == I['sn0']:
                    c[yb + k, x] = I['sn1']
                elif c[yb + k, x] == I['sn1']:
                    c[yb + k, x] = I['sn2']
    # rock ribs in the glaciers (ref-1: the Grands Mulets rib in the Bossons, the Rochers Rouges under the summit):
    # a few connected 3-4 px bands falling down-right, lit on the left, shaded on the right (no dots)
    for (x0, y0, ln, slope) in ():      # (read as dark slashes on the dome; left off)
        for i in range(ln):
            y = y0 + i
            xc = x0 + int(round(i * slope))
            w = 3 + (1 if 3 < i < ln - 3 else 0)
            for dx in range(w):
                x = xc + dx
                if 0 <= x < W and m[y, x] and y > top[x] + 2:
                    c[y, x] = I['gr1' if dx == 0 else ('gr2' if dx < w - 1 else 'gr3')]
    # glacier tongues: drawn in bossons() after the forest (broad Bossons + short Taconnaz), not here
    global SL
    SL = sl.copy()
    # no 1-px lines on the massif: a 1-px feature between two equal neighbours takes their colour
    for _ in range(2):
        a, mm, b = c[:, :-2], c[:, 1:-1], c[:, 2:]
        fix = (a == b) & (mm != a) & m[:, 1:-1]
        c[:, 1:-1][fix] = a[fix]
        a, mm, b = c[:-2], c[1:-1], c[2:]
        fix = (a == b) & (mm != a) & m[1:-1]
        c[1:-1][fix] = a[fix]
    # cycle 5: the Rochers Rouges (ref-1): ONE wide band of rock just under the summit on the north face, drawn after
    # the 1-px cleanup so it keeps its shape: ragged in 2-px steps, thick in the middle, lit left / shaded right,
    # a snow lip lying on its top edge
    rr = vnoise(W, 2, 61, 1)
    # cycle 7: the single band read as a grey smear (flat lit half / shaded half split down the middle); now two
    # outcrops of unequal length with a snow gap, each a lit top face (2 rows) over a darker shaded wall
    # pm8 (lead c7: the band floated in the snow like a grey cigar, no rib reaching it): removed; the summit snow
    # stays clean (ref-1 from Chamonix shows the Rochers Rouges only as a faint grey line at this distance)
    for (xa, xb_, dy) in ():                         # (a second, shorter outcrop left of it read as a bird; off)
        for x in range(xa, xb_):
            u = (x - xa) / max(1, xb_ - xa - 1)
            th = int(round(2 + 2.5 * np.sin(np.pi * u) ** 0.7)) + rr[(x // 2) * 2]
            y0 = top[x] + 11 + dy + rr[(x // 2) * 2 + 1]
            for k in range(max(2, th)):
                if m[y0 + k, x]:
                    c[y0 + k, x] = I['rf0' if k < 2 and u < 0.7 else 'rf1']   # far rock: light (aerial depth;
                                                                               # gr1/gr2 read as a dark slash)
            if m[y0 - 1, x]:
                c[y0 - 1, x] = I['sn0']
    for _ in range(2):                                   # clean the band's own 1-px notches (title-row speckle)
        a, mm, b = c[:, :-2], c[:, 1:-1], c[:, 2:]
        fix = (a == b) & (mm != a) & m[:, 1:-1]
        fix[:, :150] = False
        fix[:, 200:] = False
        c[:, 1:-1][fix] = a[fix]
    dome_structure(c, top, m, sl)
    return top


def dome_structure(c, top, m, sl):
    """Cycle 7 (lead c6: the dome read as one smooth white wedge). ref-1: the dome is ribbed by spurs falling from
    the Bosses ridge and the Dome du Gouter, each with a shaded flank on its right; ice cliffs (seracs) break the
    glacier where it steepens; dark rock buttresses (Grands Mulets, the Gouter rib) rise from the rock band into
    the snow. Everything is broad (>= 3 px), ragged in 2-px steps, drawn after the 1-px cleanup."""
    snow = (I['sn0'], I['sn1'], I['sn2'])
    # 1) spur shade planes: from a skyline point a spur runs down-left; the flank right of it is in shade, widening
    #    downhill with a ragged (2-px stepped) right edge; the band next to the spur crest is one step deeper
    # (first try: shade bands right of down-left spurs crossed the down-right shade planes in X-shaped scratches;
    #  second: lit spur flanks over the whole right half washed it white again. Now: the Dome du Gouter / Bosses
    #  face right of a facet edge falling from the Bosses is one shaded plane, and narrow lit spur ribs (wedges
    #  widening downhill) run down-right through it, each with a deeper 2-px hollow on its east side)
    e0 = int(top[186])
    deeper = {I['sn0']: I['sn1'], I['sn1']: I['sn2']}
    for y in range(e0, H):
        xb = 186 - int(round((y - e0) * 0.25))
        for x in range(max(104, xb), W):
            if m[y, x] and y > top[x] + 1 and c[y, x] in deeper:
                c[y, x] = deeper[c[y, x]]
    for (sx, slope, w0, k, seed) in ((198, 0.55, 2, 0.30, 71), (220, 0.6, 2, 0.32, 72), (242, 0.5, 2, 0.28, 73)):
        en = vnoise(H, 4, seed, 2.0)
        y0 = int(top[sx]) + 2
        for y in range(y0, H):
            xc = sx + int(round((y - y0) * slope))
            if xc >= W or y >= sl[min(W - 1, xc)] - 1:
                break
            wd = max(3, w0 + int((y - y0) * k) + int(en[(y // 2) * 2]))
            for dx in range(0, wd):
                x = xc - dx
                if x < 104 or not m[y, x] or y <= top[x] + 1:
                    continue
                if c[y, x] in (I['sn1'], I['sn2']):
                    c[y, x] = I['sn0'] if (dx < wd - 2 or wd < 5) else I['sn1']   # soft west shoulder
            for dx in range(1, 3):                        # the spur's shaded east side: one deeper step, 2 px
                x = xc + dx
                if False and x < W and m[y, x] and y - y0 > 3 and c[y, x] == I['sn1']:
                    c[y, x] = I['sn2']
    # 2) seracs: short ice cliffs across the glacier (lit lip, blue face 2-3 px, ragged foot), thickness easing
    #    in and out so no band reads as a ruled dash line
    # (third band at x 122-140 read as a cloud wisp; off. Faces now sn2 over sn3 so they read as ice cliffs)
    for (x0, x1, y0, dip, seed) in ((166, 190, 97, 0.10, 81), (212, 236, 96, 0.18, 82)):
        rr = vnoise(W, 2, seed, 1.0)
        for x in range(x0, x1):
            u = (x - x0) / max(1, x1 - x0 - 1)
            th = int(round(1.5 + 2.5 * np.sin(np.pi * u) ** 0.6))
            yb = y0 + int(round((x - x0) * dip)) + int(rr[(x // 2) * 2])
            if not m[yb, x] or c[yb, x] not in snow or yb >= sl[x] - 2:
                continue
            if c[yb - 1, x] in snow:
                c[yb - 1, x] = I['sn0']
            for kk in range(th):
                if c[yb + kk, x] in snow:
                    c[yb + kk, x] = I['sn2' if kk == 0 else 'sn3']
    # 3) rock buttresses: rising from the rock band into the snow, broad foot, rounded asymmetric top,
    #    lit left / shaded right (ref-1: the Grands Mulets rib in the Bossons basin, the rib under the Gouter)
    # (first try in gr1/gr2 with pointed tops read as dark fins; now far rock tones and rounded shoulders)
    for (bx, hw, ht, seed) in ((150, 8, 7, 91), (233, 7, 7, 92), (198, 6, 5, 93)):
        rr = vnoise(W, 2, seed, 1.0)
        for dx in range(-hw, hw + 1):
            x = bx + dx
            u = (dx + hw) / (2 * hw)
            peak = (np.sin(np.pi * min(1.0, u / 0.8)) if u < 0.4 else np.cos(np.pi / 2 * (u - 0.4) / 0.6)) ** 0.9
            h = int(round(ht * peak)) + int(rr[(x // 2) * 2])
            foot = int(sl[x])
            for y in range(foot - h, foot + 1):
                if 0 <= y < H and m[y, x] and y > top[x] + 2 and c[y, x] in snow:
                    c[y, x] = I['rf0' if u < 0.4 else 'hz1']    # same rock as the band it rises from
            if 0 <= foot - h - 1 < H and m[foot - h - 1, x] and c[foot - h - 1, x] in snow and h > 2:
                c[foot - h - 1, x] = I['sn0']                    # a snow lip on its crest
    # 4) the Grand Plateau (ref-1): a broad shallow basin under the summit, above the Bossons head, one value step
    #    into shade, its upper rim lit; a lens with cosine ends and a 2-px-stepped wandering edge
    gp = vnoise(W, 2, 97, 1.0)
    for x in range(146, 186):
        u = (x - 146) / 39
        th = int(round(5 * np.sin(np.pi * u) ** 0.8)) + int(gp[(x // 2) * 2])
        yc = 84 + int(round((x - 146) * 0.12))
        for y in range(yc, yc + max(0, th)):
            if m[y, x] and c[y, x] == I['sn0']:
                c[y, x] = I['sn1']
    # no 1-px features introduced by the passes above
    for _ in range(2):
        a, mm, b = c[:, :-2], c[:, 1:-1], c[:, 2:]
        fix = (a == b) & (mm != a) & m[:, 1:-1]
        fix[:, :104] = False
        c[:, 1:-1][fix] = a[fix]
        a, mm, b = c[:-2], c[1:-1], c[2:]
        fix = (a == b) & (mm != a) & m[1:-1]
        fix[:, :104] = False
        c[1:-1][fix] = a[fix]


VALLEY_T = None
SL = None


def valley_side(c):
    """The forested foot of the massif across the Chamonix valley, in haze; a mist band lies in the valley."""
    t = VALLEY_T
    # cycle 5 (auditor c4: 'flat horizontal green stripes'): the forested valley side as conifer masses on a few
    # spurs falling down-left from the massif foot (ref-1), each spur lit on its left flank and shaded on its
    # right, value darkening with depth along ragged (not ruled) boundaries; a crown line of spire tips on top
    topn = vnoise(W, 11, 45, 2)
    warp = vnoise(H, 9, 46, 3)
    depthn = vnoise2(W, H, 12, 5, 47)
    q = np.random.default_rng(48)
    cents = []
    g = -60.0
    while g < W + 120:
        g += 32 + q.random() * 26
        cents.append(g)
    cents = np.array(cents)
    warp2 = vnoise2(W, H, 10, 7, 49)
    stands = 0.6 * vnoise2(W, H, 30, 11, 143) + 0.4 * vnoise2(W, H, 13, 6, 144)
    stands = (stands - stands.min()) / max(1e-6, stands.max() - stands.min())
    tier = np.full((H, W), -1, int)                      # 0 lightest .. 3 darkest under the crowns
    gully = np.zeros((H, W), bool)
    ytop = np.zeros(W, int)
    FV = ['fv0', 'fv1', 'fv2', 'fv3']
    for x in range(W):
        y_top = t[x] - 6 + topn[x]
        ytop[x] = y_top
        for y in range(y_top, H):
            d = y - (t[x] - 6)
            if d < 0:
                continue
            gg = x + 0.9 * d + warp[y] + (warp2[y, x] - 0.5) * 8
            # pm8 (lead c7: long parallel diagonal dark stripes from the spur shading): light and shade now come
            # from stands of varied size (two noise scales), not from spur bands; no gullies
            sv = stands[y, x]
            lit = sv > 0.50
            dd = d + (depthn[y, x] - 0.5) * 14
            tr = (0 if lit else 1) if dd < 18 else ((1 if lit else 2) if dd < 36 else (2 if lit else 3))
            if sv < 0.24 and d > 8:
                tr = min(3, tr + 1)                         # a few dark hollows between stands
            tier[y, x] = tr
            c[y, x] = I[FV[tr]]
    # cycle 6 (lead c5: 'one flat green slab with faint stripes'): the canopy as overlapping conifer crowns in
    # stands: each crown a narrow spire (5 px base, 4-7 tall), its left 2 columns one step lighter (sun from the
    # left), the rest the stand's tone; crowns in rows 3 px apart, every row offset, so the slope reads as
    # spruce forest; stands of larch (yellow-green, rounder crowns) in lighter patches higher up; the gullies
    # stay crownless and dark; spire tips poke above the forest's top edge (ragged crown line)
    # pm9 (lead pm8: 'the forest reads as fine speckle'): calm stand interiors. First a majority filter on the tiers
    # (removes fragments under ~8 px), then crowns only along stand edges and the forest's top edge
    tv = tier.copy()
    for _ in range(4):
        acc = np.zeros((4, H, W), int)
        for dy in range(-2, 3):
            for dx in range(-3, 4):
                sh = np.roll(np.roll(tv, dy, 0), dx, 1)
                for k in range(4):
                    acc[k] += (sh == k)
        best = acc.argmax(0)
        tv = np.where(tier >= 0, best, -1)
    tier = tv
    for x in range(W):
        for y in range(int(ytop[x]), H):
            if tier[y, x] >= 0:
                c[y, x] = I[FV[tier[y, x]]]
    edge = np.zeros((H, W), bool)
    for dy in range(-1, 2):
        for dx in range(-2, 3):
            sh = np.roll(np.roll(tier, dy, 0), dx, 1)
            edge |= (sh != tier) & (sh >= 0)
    yy_, xx_ = np.mgrid[0:H, 0:W]
    edge |= (yy_ - ytop[None, :] < 6)
    larch = vnoise2(W, H, 16, 7, 141)
    gap = vnoise2(W, H, 9, 5, 142)
    r = np.random.default_rng(140)
    y = int(ytop.min()) + 1
    row = 0
    while y < H + 6:
        x = -2 + (row % 2) * 2 + int(r.integers(0, 2))
        while x < W + 2:
            xa = min(W - 1, max(0, x))
            ya = min(H - 1, y)
            ok = ya >= ytop[xa] + 1 and tier[ya, xa] >= 0 and not gully[ya, xa] and gap[ya, xa] < 0.88 \
                and edge[ya, xa]
            if ok:
                hgt = int(r.integers(4, 8))
                lx = larch[ya, xa] > 0.70 and ya - ytop[xa] < 40
                tr = tier[ya, xa]
                for kk in range(hgt):
                    yy = y - hgt + 1 + kk
                    if not 0 <= yy < H:
                        continue
                    hw = 0 if kk < (1 if lx else 2) else (1 if kk < hgt * (0.45 if lx else 0.6) else 2)
                    for dx in range(-hw, hw + 1):
                        xx = x + dx
                        if not 0 <= xx < W:
                            continue
                        if lx:
                            nm = 'lx0' if dx < 0 or (dx == 0 and hw == 0) else 'lx1'
                        else:
                            nm = FV[max(0, tr - 1)] if dx < 0 or (dx == 0 and hw == 0) else FV[max(1, tr)]
                        c[yy, xx] = I[nm]
            x += 4 + int(r.integers(0, 3))
        y += 3
        row += 1


def bossons(c):
    """Cycle 5 (ref-1, auditor sev-1 'vertical white drips'): the Glacier des Bossons as ONE broad glacier: a wide
    basin under the dome narrowing down-right through the rock band (an icefall of serac blocks where it steepens)
    and into the forest, its body crossed by bowed crevasse bands, lit on the left, shaded on the right with a grey
    lateral moraine, ending in a ragged blue-grey serac front above the forest floor. The Taconnaz to its right is
    a short tapered tongue that stays on the mountain (ends at the rock band)."""
    t = VALLEY_T
    q = np.random.default_rng(93)
    e = vnoise(120, 4, 94, 1.0)
    def body(y0, y1, x_top, x_bot, w_top, w_bot, front_rows, crev, seracs, seed):
        jl = vnoise(120, 5, seed, 1.2)
        jr = vnoise(120, 4, seed + 1, 1.3)
        spans = []
        fx = [0.0, 0.28, 0.45, 0.72, 1.0]
        fw = [w_top, w_top * 0.62, w_top * 0.5, w_top * 0.6, w_bot]
        for i, y in enumerate(range(y0, y1)):
            f = i / max(1, y1 - y0 - 1)
            # cycle 6 (lead c5: 'one straight white slab, a ski run'): the tongue bends (concave, steep at first,
            # then swinging right as it leaves the basin) and its width breathes: wide basin -> neck at the
            # icefall -> a fuller tongue -> a narrower snout
            xc = x_top + (x_bot - x_top) * f ** 1.6 - 3.0 * np.sin(np.pi * f)
            w = float(np.interp(f, fx, fw))
            xl = int(round(xc - w / 2)) + jl[i]
            xr = int(round(xc + w / 2)) + jr[i]
            spans.append((y, xl, xr))
        sv = vnoise(120, 6, seed + 2, 2.0)
        for i, (y, xl, xr) in enumerate(spans):
            n = y1 - 1 - y                                   # rows above the snout
            for x in range(max(0, xl), min(W, xr)):
                u = (x - xl) / max(1, xr - xl)               # 0 left (lit) .. 1 right (shade)
                u = u + sv[i] * 0.04
                nm = 'sn0' if u < 0.42 else ('sn1' if u < 0.8 else 'sn2')
                # cycle 6: the snout ends ragged (lobes 2-4 px wide reach different depths), never a ruled bar
                cut = (_cellhash(x // 3, 7) % 4) if u > 0.1 else 3
                if n < cut:
                    continue
                if n < front_rows:                           # serac front: blue-grey ice face, dirty foot
                    nm = 'sn1' if n == front_rows - 1 and u < 0.6 else 'sn3'
                    if n <= cut and _cellhash(x // 2, 11) % 3 == 0:
                        nm = 'mo0'                           # grey debris on the snout's foot, in patches
                c[y, x] = I[nm]
            # lateral moraine on the shaded right edge where the tongue is in the forest (2 px, grey)
            if y >= t[min(W - 1, xr)] - 6 and n >= front_rows:
                for x in (xr, xr + 1):
                    if 0 <= x < W:
                        c[y, x] = I['gr1']
        # crevasse bands: bowed arcs across the body (ends curve up-glacier), each broken in 1-2 places,
        # 2 rows (dark crack + its shaded lip), spaced irregularly
        y = y0 + 8
        while y < y1 - front_rows - 2:
            i = y - y0
            _, xl, xr = spans[i]
            wd = xr - xl
            for x in range(xl + 1, xr - 1):
                u = (x - xl) / max(1, wd) * 2 - 1
                yy = y - int(round(3.2 * u * u))
                if y0 <= yy < y1 - 1:
                    c[yy, x] = I['sn2' if u < 0.3 else 'sn3']
                    if abs(u) < 0.75:
                        c[yy + 1, x] = I['sn2' if u < 0.3 else 'sn3']
            y += int(q.integers(4, 7))                       # cycle 6: denser (two arcs read as calm)
        # icefall (cycle 6): where the glacier steepens, ONE serac step across the whole width: a continuous
        # blue-shaded ice face 2 rows tall under the lit lip, its lower edge ragged in 2-4 px blocks (0-1 extra row),
        # so it reads as a step in the ice, not as a row of bricks
        for (ys, k) in seracs:
            _, xl, xr = spans[ys - y0]
            x = xl + 1
            while x < xr - 1:
                bw = int(q.integers(2, 5))
                extra = int(q.integers(0, 2))
                for xx in range(x, min(x + bw, xr - 1)):
                    u = (xx - xl) / max(1, xr - xl)
                    for r_ in range(2 + extra):
                        c[ys + r_, xx] = I['sn2' if u < 0.55 else 'sn3']
                x += bw
    # Bossons: from the dome's snow (y ~ SL) to its snout in the forest; the near slope hides its foot
    y0 = int(SL[205]) - 4
    # cycle 7 (auditor c6 sev 1: the tongue ran down to the near slope, so far glacier and near slope read as one
    # plane): the snout now ends inside the forest band, ~6 px above the near crest, and spruce spires stand in
    # front of its foot
    y1 = t[222] + 1
    body(y0, y1, 203, 223, 30, 12, 4, True, ((y0 + 12, 0), (y0 + 19, 0)), 95)   # c6: two serac steps
    xs_ = [x for x in range(190, 245) if c[y1 - 1, x] in (I['sn0'], I['sn1'], I['sn2'], I['sn3'], I['mo0'])]
    if xs_:
        x = min(xs_) - 2
        k = 0
        while x <= max(xs_) + 2:
            hgt = 4 + (_cellhash(x, 17) % 3)
            for kk in range(hgt):
                yy = y1 + 1 - hgt + kk
                hw = 0 if kk < 2 else (1 if kk < hgt - 1 else 2)
                for dx in range(-hw, hw + 1):
                    if 0 <= x + dx < W:
                        c[yy, x + dx] = I['fv1' if dx < 0 or (dx == 0 and hw == 0) else 'fv2']
            x += 3 + (_cellhash(x, 19) % 2)
            k += 1
    # (the Taconnaz tongue read as a second thin drip beside the rock; one broad glacier only)


def mist(c):
    # the valley mist (notes: morning mist in the valley): one long low bank lying on the valley floor, its base
    # hidden behind the near slope, so it reads as fog in the valley and not as puffs on the forest
    # flat-topped bank (fog is level, not lumpy cumulus): a gently undulating lit top row, a body, a shaded base,
    # thinning and breaking at its ends
    tl = line_of(NEAR, 71, 1.2, 4)
    for (x0, x1, yb, th, s) in ((0, 170, 0, 9, 61),):
        tn = vnoise(W, 7, s, 2.5) + vnoise(W, 19, s + 1, 2.0)
        for x in range(max(0, x0), min(W, x1)):
            e = min(x - x0, x1 - 1 - x)
            t_ = th + tn[x] - (3 if e < 10 else (1 if e < 24 else 0))
            for k in range(max(0, t_)):
                y = tl[x] + 1 - k                         # its base lies behind the near slope's edge
                c[y, x] = I['cl0' if k == t_ - 1 else 'cl1']
    return
    for (x0, y0, w, h, s) in ((-8, 150, 120, 10, 61), (96, 147, 80, 8, 63)):
        spr = cloud_sprite(PA, np.random.default_rng(s), w, h)
        blit(c, spr, x0, y0)


def near(c, night):
    t = line_of(NEAR, 71, 1.2, 4)
    # polished gneiss slabs as angular facets (a few seed points, each cell one tone): planes, not blotches
    q0 = np.random.default_rng(72)
    seeds = np.stack([q0.uniform(0, W, 16), q0.uniform(100, H + 10, 16)], 1)
    tones = q0.choice(['gn0', 'gn1', 'gn1', 'gn1'], 16)
    yy, xx = np.mgrid[0:H, 0:W]
    # cycle 6: warp the slab cells so their edges wander (straight Voronoi edges read as cut polygons)
    wx_ = (vnoise2(W, H, 9, 6, 84) - 0.5) * 9
    wy_ = (vnoise2(W, H, 9, 6, 85) - 0.5) * 5
    xx, yy = xx + wx_, yy + wy_
    dist = (xx[None] - seeds[:, 0, None, None]) ** 2 + ((yy[None] - seeds[:, 1, None, None]) * 1.8) ** 2
    cell = dist.argmin(0)
    gb = 7 + vnoise(W, 13, 73, 3) + vnoise(W, 5, 75, 1)  # grass band along the slope's top edge
    # cycle 6: the band ran unbroken across 1000 app px (a ruled ribbon): in a few stretches gneiss breaks through
    # the crest and only a thin turf lip stays
    brk = vnoise(W, 23, 82, 10) + vnoise(W, 7, 83, 3)
    gb = np.where(brk > 4, 4, gb)
    for x in range(W):
        for y in range(t[x], H):
            d = y - t[x]
            nm = str(tones[cell[y, x]])
            if 1 <= d < gb[x]:
                nm = 'gs1' if d > 2 else 'gs0'
                if d >= gb[x] - 2 and d > 3:
                    nm = 'gs2'                              # the grass band's lower, shaded edge (2 rows)
            if d == 0:
                nm = 'gs0'
            c[y, x] = I[nm]
    # July snow patches lying in hollows (ref-1): each its own shape (lopsided, tilted with the slope, one with a
    # notch), a shaded lower edge
    # (cycle 7: flatter and longer along the slope; thick ones read as small clouds lying on the grass)
    for (x0, y0, w, h, skew, tilt) in ((20, 182, 38, 6, 0.35, -3), (231, 149, 20, 6, 0.6, 4), (264, 175, 45, 8, 0.55, 8),
                                       (127, 171, 13, 5, 0.45, 1)):   # cycle 5: small patches thicker (no slivers)
        e = vnoise(80, 5, x0 + y0, 1.2)
        et = vnoise(80, 7, x0 + y0 + 1, 0.8)          # cycle 7: the top edge wanders too (auditor c6: ruled tops;
                                                      # a 4-px 1.2 wander made puffy cloud-like tops)
        # cycle 7 (auditor c6): near snow at night was as bright as the summit snow; one value step down at night
        sh = {'sn0': 'sn1', 'sn1': 'sn2', 'sn2': 'sn3'} if night else {}
        pk = max(1, int(w * skew))
        for i in range(w):
            s_ = (i + 0.5) / pk if i < pk else (w - i - 0.5) / max(1, w - pk)
            hh = int(round(h * min(1.0, s_) ** 0.7)) + e[i]
            if w > 30 and abs(i - int(w * 0.7)) < 2:
                hh -= 2                                     # a rock notch splits the big patch
            # lens-shaped: the top edge also curves down toward the ends, plus its own 2-px-stepped wander
            to = int(round((h - h * min(1.0, s_) ** 0.7) * 0.45)) + int(et[(i // 2) * 2])
            hh -= max(0, to)
            for k in range(max(0, hh)):
                y = y0 + to + k - (i * tilt) // w
                if 0 <= y < H and y > t[x0 + i]:
                    # seated in a hollow: the upper lip in shade, lit body, shaded lower rim, wet dark rock under it
                    # (cycle 7: no blue lower rim: lit-top/shaded-base is the cloud construction, so the patches
                    #  read as clouds lying on the grass; the wet dark rock row under it is the only base)
                    nm = 'sn1' if (k == 0 and hh > 2) else 'sn0'
                    c[y, x0 + i] = I[sh.get(nm, nm)]
            yb = y0 + to + max(0, hh) - (i * tilt) // w
            if hh > 0 and 0 <= yb < H and yb > t[x0 + i]:
                c[yb, x0 + i] = I['gn2']
    # cycle 5 (auditor c4: one prism stamped five times): each boulder its own outline from 3-5 random top knots
    # (blocky, slabby, leaning), a lit left facet split from the shaded right one by a slanted edge, a 2-row
    # contact shadow; plus clustered scree and grass tufts so the nearest plane carries the most detail
    q = np.random.default_rng(74)
    gt = vnoise2(W, H + 64, 26, 11, 76)                 # cycle 6: taller, so the sheared lookup never clamps
    gt2 = vnoise2(W, H, 8, 4, 78)
    sc = vnoise2(W, H, 24, 10, 77)
    # coarse zones (ref-1): a few grass swaths between the slabs (smooth edges, a lit upper rim), and a couple of
    # scree fields of loose stones of varied size; the rest stays polished slab
    gt3 = vnoise2(W, H + 64, 12, 5, 80)                 # cycle 6: meadow value structure (hummocks / hollows)
    for y in range(110, H):
        for x in range(W):
            if y < t[x] + 7 or c[y, x] in (I['sn0'], I['sn1'], I['sn2'], I['gn2']):
                continue
            # swaths follow the slope's contour (rise right); cycle 6: the old clamp at H - 3 made the lower right
            # sample one row, so its swaths ended in vertical straight edges
            ys = min(H + 60, max(0, y + int(0.24 * (x - 160))))
            g = gt[ys, x] + (gt2[y, x] - 0.5) * 0.22
            # cycle 6 (lead c5: 'flat grey-green with scattered stamps'): the slope is mostly alpine meadow with
            # gneiss slabs breaking through, the meadow itself in 3 values (lit hummocks, body, damp hollows)
            if g > 0.47:
                h3 = gt3[ys, x]
                c[y, x] = I['gs0' if h3 > 0.64 else ('gs2' if h3 < 0.28 else 'gs1')]
                if y > 0 and c[y - 1, x] not in (I['gs1'], I['gs2'], I['gs0'], I['ar0']):
                    c[y, x] = I['gs0']                      # lit upper rim
                elif gt[min(H + 62, ys + 2), x] + (gt2[min(H - 1, y + 2), x] - 0.5) * 0.22 <= 0.47:
                    c[y, x] = I['gs2']                      # shaded lower edge, 2 rows (no dark 'eye' centres)
            elif sc[y, x] > 0.66:
                c[y, x] = I['gn1']                          # (cycle 6: no dark gn2 core: it read as a hole)
    # alpenrose in bloom (notes: pink-red in July): small 2x2 / 3x2 clumps, only where a whole clump sits inside a
    # grass swath, more of them where the swath is thick.
    # cycle 7 (auditor c6: identical 2x2 pink squares in every swath, a stamp): fewer clumps, each a low dark shrub
    # (2 rows) with its blooms in 2-px pairs at different places on its top row, larger nearer the viewer
    tops = {3: (('ar0', 'ar0', 'gs2'), ('gs2', 'ar0', 'ar0')),
            4: (('ar0', 'ar0', 'gs2', 'gs2'), ('gs2', 'ar0', 'ar0', 'gs2'), ('gs2', 'gs2', 'ar0', 'ar0')),
            5: (('ar0', 'ar0', 'ar0', 'gs2', 'gs2'), ('gs2', 'ar0', 'ar0', 'ar0', 'gs2'))}   # (two pairs read as eyes)
    for cy in range(56, H // 2 - 1):
        for cx in range(0, W // 2 - 3):
            y, x = cy * 2, cx * 2
            if gt2[y, x] <= 0.6 or _cellhash(cx, cy) % 7:
                continue
            w = (3 if y < 165 else 4) + (_cellhash(cy, cx) % 2)
            if np.all(c[y:y + 2, x:x + w] == I['gs1']):
                pat = tops[w][_cellhash(cx + 7, cy) % len(tops[w])]
                for i, nm in enumerate(pat):
                    c[y, x + i] = I[nm]
                c[y + 1, x:x + w] = I['gs2']
    rs = np.random.default_rng(79)
    # cycle 6 (lead c5: rocks scattered): loose stones only in talus groups below the boulders and in two scree
    # fans, bigger near each group's head, thinning outward (gaussian spread, wider across than down the slope)
    groups = [(69, 187, 7, 3, 8), (185, 167, 5, 2, 4), (303, 155, 6, 3, 5), (107, 175, 6, 3, 6),
              (214, 184, 6, 3, 5), (262, 172, 6, 3, 5), (40, 196, 8, 3, 5)]
    stones = []
    for (gx, gy, sx_, sy_, n_) in groups:
        for _ in range(n_):
            stones.append((int(round(gx + rs.normal(0, sx_))), int(round(gy + abs(rs.normal(0, sy_)))),
                           abs(rs.normal(0, 1))))
    for (x, y, dist_) in stones:
        if not (0 <= x < W - 5 and 112 <= y < H - 8) or y < t[x] + 8:
            continue
        w = 3 + int(dist_ < 0.8) + int((y - 120) / 60)    # fewer, bigger stones (no gravel dots)
        tall = rs.random() < 0.45                         # some stones stand taller than wide
        if c[y, x] in (I['sn0'], I['sn1'], I['sn2']):
            continue
        # one loose stone: a narrower lit top, a body whose right end is in shade, a shadow offset down-right
        c[y, x + 1:x + w] = I['gn0']
        c[y + 1, x:x + w] = I['gn1']
        c[y + 1, x + w - 1] = I['gn2']
        if tall:
            c[y + 2, x:x + w] = I['gn2']
            y += 1
        if y + 2 < H:
            c[y + 2, x + 1:x + w + 1] = I['gn3']
    for (bx, by, w, h) in ((60, 176, 18, 9), (176, 160, 9, 5), (296, 146, 14, 7), (92, 192, 30, 14),
                           (206, 174, 15, 8), (250, 190, 24, 12), (140, 182, 7, 4), (228, 156, 6, 3)):
        nk = int(q.integers(3, 6))
        kx = np.linspace(0, w - 1, nk)
        ky = np.concatenate([[q.uniform(0.35, 0.8)], q.uniform(0.0, 0.45, nk - 2), [q.uniform(0.3, 0.9)]]) * h
        topy = np.interp(np.arange(w), kx, ky)
        hi = int(np.argmin(topy))
        lean = q.uniform(-0.5, 0.5)
        for i in range(w):
            x = bx + i
            if x >= W:
                break
            top = by + int(round(topy[i]))
            for y in range(top, min(H, by + h)):
                edge = hi + (y - top) * lean
                lit = i < edge
                nm = 'gn0' if (lit and y - top < 2) else ('gn1' if lit else ('gn2' if y - top < h // 2 + 1 else 'gn3'))
                c[y, x] = I[nm]
            for k in (0, 1):
                if by + h + k < H and (k == 0 or 2 < i < w - 3):
                    c[by + h + k, x] = I['gn3']
    # the refuge (ref-4): two dark wooden chalets with pitched dark roofs (eaves overhanging) on stone footings
    # that step down into the slope (cycle 5: no plain boxes). Cycle 7 (lead c6: tiny boxes on the crest edge):
    # moved down off the skyline onto a levelled shelf (a dry-stone terrace wall in front, turf on top) and drawn
    # at the slope's scale (a ~12 m chalet = the big boulders' width class), the annex lower and stepped back
    rx, ry = REFUGE
    # the shelf (cycle 7): levelled turf behind, a dry-stone terrace wall in front; the wall is tallest under the
    # chalets and its ends sink into the slope in 2-px steps (no ruled bar), joints in a few darker 2x1 stones
    for x in range(rx - 3, min(W, rx + 30)):
        d = min(x - (rx - 3), rx + 29 - x)
        hwall = 3 if d >= 6 else (2 if d >= 2 else 1)
        c[ry - 1, x] = I['gs1']
        for y in range(ry, ry + hwall):
            c[y, x] = I['st0']
        if hwall == 3 and (x * 5 + ry) % 7 < 2:
            c[ry + 1, x] = I['gn2']
        c[ry + hwall, x] = I['gn3'] if hwall > 1 else c[ry + hwall, x]
    for (ox, oy, w, hgt) in ((0, 0, 14, 5), (17, -1, 10, 4)):
        base = ry + oy
        for dx in range(w):
            x = rx + ox + dx
            c[base - 1, x] = I['st0']                     # stone footing course
            c[ry - 1, x] = I['st0']                       # (down to the shelf: no 1-row turf line under the annex)
            for k in range(hgt):
                c[base - 2 - k, x] = I['wood']
        top_w = base - 2 - hgt                            # roof: eaves overhang 1 px, pitched in 2-px steps
        nr = (w + 2) // 4 + 1
        for r in range(nr):
            a, b = -1 + 2 * r, w + 1 - 2 * r
            if b - a < 2:
                break
            for dx in range(a, b):
                # the sunlit left roof plane in a lighter slate above the dark eave row
                lit = r >= 1 and dx < (a + b) // 2
                c[top_w - r, rx + ox + dx] = I['gr1' if lit and not night else 'roof']
        for wx in range(2, w - 2, 4):                     # 2-px windows, lit at night
            for dx in (0, 1):
                c[base - 4, rx + ox + wx + dx] = I['lamp' if night else 'roof']
                c[base - 3, rx + ox + wx + dx] = I['lamp' if night else 'roof']
    return t


def frame(night):
    global VALLEY_T
    VALLEY_T = line_of(VALLEY, 41, 1.5, 5)
    c = np.zeros((H, W), np.int16)
    sky(c, night)
    if not night:
        blit(c, CLOUDS[0], 222, 50)          # afternoon cumulus beside the dome (notes), right of the summit
        blit(c, CLOUDS[1], 252, 20)
    mark('sky', c)
    massif(c)
    mark('hero', c)
    valley_side(c)
    bossons(c)
    mark('mid', c)
    # (cycle 5: the valley mist strip read as a pasted snow band (auditor c4) and ref-1 has none at noon; off)
    land = np.zeros((H, W), bool)
    land[60:] = True
    land &= ~np.isin(c, [I['star'], I['cl0'], I['moon'], I['lamp']])
    near(c, night)
    despeckle(c, mask=land & ~np.isin(c, [I['wood'], I['roof'], I['lamp'], I['st0']]))
    if not night:
        # cycle 7 (auditor c6: a lit cabin appeared only at night): the Gouter hut stands on the Aiguille du
        # Gouter's crest by day too, a small dark block on a stone base, window unlit
        top = line_of(MASSIF, 3, 0.8, 2)
        hx = 262
        hy = int(top[hx]) + 2
        # the Refuge du Gouter is a rounded steel-clad pod (2013): a 3-px top over a 5-px body, pale metal lit
        # left / grey right, on the ridge's rock (no brown box on the skyline)
        for dx in range(-1, 2):
            c[hy - 1, hx + dx] = I['rf0' if dx < 1 else 'rf1']
        for dx in range(-2, 3):
            c[hy, hx + dx] = I['rf0' if dx < 0 else 'rf1']
            c[hy + 1, hx + dx] = I['gr1']
    mark('near', c)
    if night:
        # cycle 5: the lights belong to things: the Gouter hut (a small dark block with a lit window on the
        # Aiguille du Gouter's crest) and three rope teams' headlamps above it ON the ridge crest toward the Dome
        top = line_of(MASSIF, 3, 0.8, 2)
        hx = 262
        hy = int(top[hx]) + 2
        for dx in range(-1, 2):                           # cycle 7: the same rounded pod as by day
            c[hy - 1, hx + dx] = I['roof']
        for dx in range(-2, 3):
            c[hy, hx + dx] = I['wood']
            c[hy + 1, hx + dx] = I['st0']
        c[hy, hx] = I['lamp']
        if HEADLAMPS:
            for x in (256, 251, 246):
                c[int(top[x]) + 1, x] = I['lamp']
        mark('hut', c)
    return c


HEADLAMPS = True                 # off only while save_loop renders the night loop's base
NF, FRAME_MS = 72, 90


def _lamp_cells():
    """The headlamp pixels (row-major, as the night loop numbers them)."""
    global HEADLAMPS
    on = frame(True)
    HEADLAMPS = False
    off = frame(True)
    HEADLAMPS = True
    return [tuple(p) for p in np.argwhere(on != off)]


class MontBlancScene:
    """export_scene adapter (cycle 6): .P.cols and .frame(fi) = the loop frame fi (day: choughs crossing; night:
    the rope teams' headlamps blinking), the same pixels as save_loop's GIF frames."""
    class _P:
        pass

    def __init__(self, tod):
        self.night = tod == 'night'
        self.P = self._P()
        self.P.cols = [hexrgb((NIGHT if self.night else DAY)[n]) for n in NAMES]
        self.lamps = _lamp_cells() if self.night else []

    def frame(self, fi):
        global HEADLAMPS
        if not self.night:
            from pixlib.life import draw_birds
            c = frame(False)
            draw_birds(c, I['gr3'], fi % NF, NF, 34, x_from=-30, x_to=W + 40)
            mark('choughs', c)
            return c
        HEADLAMPS = False
        c = frame(True)
        HEADLAMPS = True
        for i, (y, x) in enumerate(self.lamps):
            if ((fi // 6) + i * 2) % 4 != 3:
                c[y, x] = I['lamp']
        mark('lamps', c)
        return c


def to_img(c, night, scale=SCALE):
    pal = np.array([hexrgb((NIGHT if night else DAY)[n]) for n in NAMES], dtype=np.uint8)
    return Image.fromarray(pal[c], 'RGB').resize((W * scale, H * scale), Image.NEAREST)


def save_loop(out, nf=72, ms=90):
    """Day loop (cycle 5): a small flock of alpine choughs crossing the sky once per loop, off-screen at the seam
    (pixlib draw_birds); everything else still (free cumulus stays put: set rule). Indexed GIF, 90 ms frames."""
    from pixlib.life import draw_birds
    base = frame(False)
    pal = []
    for n in NAMES:
        pal.extend(hexrgb(DAY[n]))
    pal.extend([0] * (768 - len(pal)))
    frames = []
    for fi in range(nf + 1):
        c = base.copy()
        draw_birds(c, I['gr3'], fi % nf if fi < nf else nf, nf, 34, x_from=-30, x_to=W + 40)
        frames.append(c)
    seam = int((frames[nf] != frames[0]).sum())
    steps = [int((frames[i + 1] != frames[i]).sum()) for i in range(nf - 1)]
    imgs = []
    for c in frames[:nf]:
        im = Image.fromarray(c.astype(np.uint8), 'P')
        im.putpalette(pal)
        imgs.append(im.resize((W * SCALE, H * SCALE), Image.NEAREST))
    p = os.path.join(out, 'b-pixel-mont-blanc-loop.gif')
    imgs[0].save(p, save_all=True, append_images=imgs[1:], duration=ms, loop=0, optimize=False)
    print('loop', p, 'frames', nf, 'seam(frame N vs 0)', seam, 'last->first step',
          int((frames[nf - 1] != frames[0]).sum()), 'max step', max(steps), 'median', sorted(steps)[len(steps) // 2])
    # night loop: the rope teams' headlamps on the Gouter ridge blink on a loop harmonic (24-frame period, each its
    # own phase); the refuge and the Gouter hut windows stay lit
    global HEADLAMPS
    on = frame(True)
    HEADLAMPS = False
    off = frame(True)
    HEADLAMPS = True
    lamps = [tuple(p) for p in np.argwhere((on != off))]
    npal = []
    for n in NAMES:
        npal.extend(hexrgb(NIGHT[n]))
    npal.extend([0] * (768 - len(npal)))
    nfr = []
    for fi in range(nf + 1):
        c = off.copy()
        for i, (y, x) in enumerate(lamps):
            if ((fi // 6) + i * 2) % 4 != 3:
                c[y, x] = I['lamp']
        nfr.append(c)
    nseam = int((nfr[nf] != nfr[0]).sum())
    nsteps = [int((nfr[i + 1] != nfr[i]).sum()) for i in range(nf - 1)]
    imgs = []
    for c in nfr[:nf]:
        im = Image.fromarray(c.astype(np.uint8), 'P')
        im.putpalette(npal)
        imgs.append(im.resize((W * SCALE, H * SCALE), Image.NEAREST))
    p = os.path.join(out, 'b-pixel-mont-blanc-night-loop.gif')
    imgs[0].save(p, save_all=True, append_images=imgs[1:], duration=ms, loop=0, optimize=False)
    print('night loop', p, 'lamps', len(lamps), 'seam', nseam, 'last->first step',
          int((nfr[nf - 1] != nfr[0]).sum()), 'max step', max(nsteps))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--loop', action='store_true')
    ap.add_argument('--export', default=None, help='also write the app layer folder (summit-pixel-layers/1) here')
    ap.add_argument('--check', action='store_true', help='with --export: recompose every loop frame from the files')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.export:
        res = export_scene(lambda tod: MontBlancScene(tod), {'noon': 'noon', 'night': 'night'}, a.export, NF,
                           FRAME_MS, check=a.check)
        print('export', a.export, 'differing pixels per set (recomposed from the files):', res)
    if a.loop:
        save_loop(a.out)
    for hh, night in (('12.00', False), ('21.00', True)):
        c = frame(night)
        to_img(c, night, 1).save(os.path.join(a.out, 'mont-blanc-h%s-native.png' % hh))
        p = os.path.join(a.out, 'mont-blanc-h%s-app.png' % hh)
        to_img(c, night).save(p)
        arr = np.asarray(Image.open(p).convert('RGB')).astype(int)
        blocks = arr.reshape(H, 4, W, 4, 3)
        nonuni = int((blocks != blocks[:, :1, :, :1, :]).any(axis=(1, 3, 4)).sum())
        cols = {tuple(v) for v in arr.reshape(-1, 3)}
        allowed = {hexrgb(v) for v in (NIGHT if night else DAY).values()}
        print('h%s colours=%d nonuniform4x4=%d offpalette=%d' % (hh, len(cols), nonuni,
                                                               sum(1 for k in cols if k not in allowed)))


if __name__ == '__main__':
    main()
