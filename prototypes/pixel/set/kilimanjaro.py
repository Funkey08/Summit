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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixlib  # noqa: E402  (the set's shared library: palette merging, sky bands, checks)

PEAK = 'kilimanjaro'
W, H, SCALE = 320, 205, 4
FPS, LOOP_S = 10, 8    # GIF delays are in 1/100 s: 10 fps = exactly 10 cs (12 fps would round to 8 cs = 12.5 fps)
NF = FPS * LOOP_S          # 80 frames

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
BY = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]

# ---------------------------------------------------------------- palettes (light -> dark ramps)
PAL = {
    'day': dict(
        sky=['#2f6fc4', '#3b80d0', '#4c91da', '#62a3e2', '#7cb5e8', '#9ac6ec'],
        cloud=['#ffffff', '#e4ebf3', '#c2cfde', '#9badc4'],
        rock=['#8a91b2', '#7a80a1', '#696e8f', '#5a5e7e'],   # cycle 5: hazier, bluer, a step lighter (ref-4/5)
        ice=['#f7f9fd', '#d9e2f0', '#aebbd6', '#8592b2'],
        forest=['#4d6b68', '#3c5a5c', '#2f4a4f', '#233a40'],
        haze=['#7d93b4', '#6a82a6'],
        canopy=['#6d8a48', '#52703a', '#3b5630', '#283e24'],
        roof=['#b25a3a', '#8a3f30'], roofg=['#b3b6b2', '#868b8c'], wall=['#eadfc6', '#c3b08c', '#8f7c5e'],
        grass=['#e3c584', '#cdaa66', '#ad8a4b', '#856639'],
        earth=['#c96d40', '#a75532', '#7e3f27'],
        thorn=['#8a9650', '#6c7a3e', '#4f5c2e', '#36401f'],
        trunk=['#5e4632', '#3a2b1f'],
        shirt='#d8483a', shirt2='#2f4a8a', skin='#4a2e22',
        win='#7d6a58', lamp='#9ba3a8', headlamp='#ffe9a0', star='#ffffff', moon='#fffbe6',
    ),
    'night': dict(
        sky=['#060914', '#0a0f20', '#0f162d', '#141e3b', '#1b2748', '#233155'],
        cloud=['#6d7ba2', '#58658e', '#454f78', '#333c5c'],
        rock=['#3a3f66', '#30355a', '#282c4d', '#1f2340'],
        ice=['#c3d0ec', '#9eaed4', '#7787b3', '#59658e'],
        forest=['#1a2433', '#161f2e', '#121927', '#0e1420'],
        haze=['#28365a', '#222e4e'],
        canopy=['#1b2620', '#16201b', '#111914', '#0c120e'],
        roof=['#3a2a2c', '#2a2024'], roofg=['#3c4048', '#2c3036'], wall=['#4a4650', '#383540', '#2a2830'],
        grass=['#46463a', '#3a3a31', '#2f2f28', '#25251f'],
        earth=['#4a3638', '#3b2b2e', '#2c2124'],
        thorn=['#1d2420', '#171d1a', '#121714', '#0d110e'],
        trunk=['#1a1518', '#110e10'],
        shirt='#3a2a30', shirt2='#1f2436', skin='#1a1518',
        win='#ffcf6e', lamp='#ffcf6e', headlamp='#fff2c0', star='#fff8e6', moon='#f3efd9',
    ),
}


def hexrgb(h):
    n = int(h[1:], 16)
    return (n >> 16 & 255, n >> 8 & 255, n & 255)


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


def vnoise2(seed, n=64):
    """2-D value noise (smoothstep bilinear on a random grid): patches, never plaid or stripes."""
    g = rng(seed).random((n, n))

    def f(x, y):
        xi, yi = int(math.floor(x)), int(math.floor(y))
        tx, ty = x - xi, y - yi
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a, b = g[yi % n, xi % n], g[yi % n, (xi + 1) % n]
        c, d = g[(yi + 1) % n, xi % n], g[(yi + 1) % n, (xi + 1) % n]
        return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty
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
    """The set's sky (pixlib): flat bands, no dither in the title area above row 70, 4-row seams below."""
    pixlib.paint_sky(P, img, HZ - 22, calm=110)   # hard band edges down to the belt: the one dithered seam
    # left of Kibo (app 0-410, 383-400) read as a smudge line (style review c2)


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
            # one broad lit/shade split (ref-1): the south-west face under the ice catches the light, the
            # long eastern shoulder turns away; the split runs down-right from the summit along spur crests
            # and zigzags (never a straight spotlight edge)
            base = 0
            zig = (n2(y / 4.5 + 900) - 0.5) * 8 + (n1(y / 9.0 + 40) - 0.5) * 14 + (n1(y / 16.0 + 77) - 0.5) * 16
            shade_edge = SX + 6 + d * 0.85 + zig
            if x > shade_edge and d > 1:
                base = 2
            elif x > shade_edge - 7 and d > 1 and n2(x / 3.0 + y / 5.0 + 1300) > 0.5:
                base = 1                         # spur crests half-turned: a mid step, no single hard edge
            if x < 146 - d * 0.6 + (n2(y / 4.0 + 700) - 0.5) * 8 and d > 1:   # the far Shira shoulder: hazier
                base = 0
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
    paint_ice(P, img, night)


def paint_ice(P, img, night):
    """February ice (ref-1, ref-6): a few continuous icefields lying on the rim (the Southern Icefield the
    biggest, right of Uhuru) and the south-west glaciers as long diagonal tongues that leave the rim and run
    down-left along the gullies, tapering.  Shading comes from the ice body as one shape: the upper-left
    edge and the flat tops lit, the right and lower edges one step shaded, the icefields' lower ends a short
    shaded cliff face with its shadow on the rock (day)."""
    ice = P.ramp('ice')
    rk = P.ramp('rock')
    nz = vnoise(27)
    nw = vnoise(28)
    lab = np.zeros((H, W), dtype=np.int8)        # 0 none, 1 tongue, 2 rim field
    cross = np.zeros((H, W))                     # across-tongue position 0 (left, lit) .. 1 (right)

    def field(x0, x1, thick, seed):
        for x in range(x0, x1 + 1):
            u = (x - x0 + 0.5) / (x1 - x0 + 1)
            t = thick * math.sin(math.pi * u) ** 0.45 + (nz(x / 3.1 + seed) - 0.5) * 1.6
            t = max(1, int(round(t)))
            for j in range(t):
                lab[KIBO[x] + j, x] = 2

    def tongue(xs, dy0, length, w0, w1, slope, seed, brk=None):
        y0 = KIBO[xs] + dy0
        for i in range(length):
            if brk is not None and brk <= i < brk + 2:
                continue                         # the tongue breaks over a rock step (no fang)
            y = y0 + i
            f = i / max(1, length - 1)
            w = w0 + (w1 - w0) * f + (nw(i / 2.3 + seed) - 0.5) * 2.2
            if i >= length - 2:
                w = max(2.6, w - 1.5)            # a blunt, ragged snout, never a point
            w = max(2.6, w)
            cx = xs - i * slope + (nw(i / 4.0 + seed + 50) - 0.5) * 1.2
            for x in range(int(math.floor(cx - w / 2)), int(math.ceil(cx + w / 2))):
                if 0 <= x < W and y >= KIBO[x] and lab[y, x] == 0:
                    lab[y, x] = 1
                    cross[y, x] = (x + 0.5 - (cx - w / 2)) / w
        # join the tongue's head to the rim (no floating slab)
        for y in range(KIBO[xs], y0):
            for x in range(xs - 2, xs + 2):
                if y >= KIBO[x]:
                    lab[y, x] = max(lab[y, x], 1)

    # the south-west glaciers (Heim, Kersten, Decken, ref-1 / ref-6): long diagonal tongues, each its own
    # length and width, joined at their heads to the rim icefield
    tongue(197, 1, 17, 12.0, 5.0, 0.95, 10, brk=11)     # Kersten: the longest, broken above its snout
    tongue(178, 1, 10, 8.0, 4.5, 1.25, 40, brk=6)       # Heim: shorter, steeper, broken once
    tongue(219, 2, 7, 7.0, 4.5, 0.55, 70)                # Decken: a short broad lobe
    # rim icefields: the big Southern Icefield, the smaller fields west of Uhuru and the Rebmann remnant
    field(174, 201, 4.0, 300)
    field(205, 247, 5.6, 330)
    field(250, 257, 2.4, 360)
    mask = lab > 0
    for y in range(H):
        for x in range(W):
            if not mask[y, x]:
                continue
            below = y + 1 < H and mask[y + 1, x]
            right = x + 1 < W and mask[y, x + 1]
            above = mask[y - 1, x]
            if lab[y, x] == 1:
                c = ice[0] if cross[y, x] < 0.55 or not above else ice[1]
            else:
                c = ice[0] if (not above or below) else ice[1]
            if not below:
                c = ice[2]                         # the shaded lower edge / cliff face
                if lab[y, x] == 2 and x > 214 and not right:
                    c = ice[3]
            elif not right:
                c = ice[1] if lab[y, x] == 2 else ice[2]
            img[y, x] = c
    # the icefields' lower ends are short cliffs: their shadow on the rock right under them
    if not night:
        for y in range(H - 1):
            for x in range(W):
                if lab[y, x] == 2 and x > 205 and not mask[y + 1, x] and nz(x / 2.0 + 77) > 0.45:
                    img[y + 1, x] = rk[3]
    # a few snow patches lodged in gullies of the eastern face (ref-6 right half), each its own shape
    for pts in ():   # (cycle 3: the lone gully patches read as specks; removed)
        for x, y in pts:
            if y >= KIBO[x] and not mask[y, x]:
                img[y, x] = ice[0] if (x, y - 1) not in pts else ice[1]
    # a short broken line of snow along the western rim crest (ref-1)
    for x in range(158, 172):
        if x not in (164, 165) and not mask[KIBO[x], x]:
            img[KIBO[x], x] = ice[0]


def paint_ice_slabs(P, img, night):
    """Cycle-2 version (unused): February ice (ref-6, ref-1): Kibo's glaciers are ice CLIFFS, not streaks.  Flat summit icefields lie on
    the rim as slabs (lit flat top, shaded vertical face, the face's shadow on the rock under it); the
    south-face glaciers come down in terraces: each step a lit flat top and a shaded cliff face, the next step
    lower and offset down-slope.  Small snow patches sit in the gullies of the eastern face."""
    ice = P.ramp('ice')
    rk = P.ramp('rock')
    nz = vnoise(27)

    def put_ice(x, y, c):
        if 0 <= x < W and 0 <= y < H and y >= KIBO[x]:
            img[y, x] = c

    def slab(x0, x1, top_rows, face, seed, on_rim=False, y0=None):
        """One ice body: flat lit top (top_rows), a face (face rows +-1, varied smoothly), shadow below."""
        for x in range(x0, x1 + 1):
            e = min(x - x0, x1 - x)                         # distance to the ends: ends thin out
            yt = KIBO[x] if on_rim else y0
            tr = top_rows if e >= 2 else max(1, top_rows - 1)
            fr = face + int(round((nz(x / 2.7 + seed) - 0.5) * 2.0))
            fr = max(1, fr if e >= 1 else fr - 1)
            for j in range(tr):
                put_ice(x, yt + j, ice[0] if j < tr - 1 or tr == 1 else (ice[1] if e < 1 else ice[0]))
            for j in range(fr):
                put_ice(x, yt + tr + j, ice[3] if j > 0 or fr == 1 else ice[2])
            if not night:
                put_ice(x, yt + tr + fr, rk[3])           # the cliff's own shadow on the scree below
        # the lit end wall facing the sun (west end)
        for j in range(top_rows + face):
            yt = (KIBO[x0] if on_rim else y0)
            put_ice(x0, yt + j, ice[0] if j < top_rows else ice[1])

    # flat summit icefields on the rim: the Southern Icefield right of Uhuru (the big slab of ref-6), a
    # smaller field left of it, and the Rebmann remnant toward the east
    slab(196, 242, 3, 3, 10, on_rim=True)
    slab(175, 187, 2, 2, 30, on_rim=True)
    slab(245, 252, 1, 2, 50, on_rim=True)
    # the south-face glaciers (Heim, Kersten, Decken in ref-1/ref-6): a few broad ice terraces stepping
    # down-left below the rim, each with its own length and thickness so no two read alike
    for steps in (
            [(184, 196, 3, 3), (178, 190, 8, 2), (174, 182, 13, 2)],     # Kersten
            [(163, 173, 4, 2), (160, 167, 9, 1)],                         # Heim
            [(206, 218, 6, 2), (203, 210, 10, 1)],                        # Decken
    ):
        base = KIBO[steps[0][0]] + 1
        for i, (x0, x1, dy, tr) in enumerate(steps):
            slab(x0, x1, tr, 2, 70 + x0, y0=base + dy)
    # snow lodged in a few gullies of the eastern face (ref-6 right half): irregular, each its own shape
    for pts in (((229, 72), (230, 72), (231, 72), (230, 73), (231, 73), (232, 73), (232, 74)),
                ((245, 70), (246, 70), (247, 70), (248, 70), (246, 71), (247, 71), (248, 71), (249, 71)),
                ((255, 79), (256, 79), (256, 80), (257, 80), (257, 81))):
        for k, (x, y) in enumerate(pts):
            put_ice(x, y, ice[0] if (x, y - 1) not in pts else ice[2])
    # a thin broken line of snow along the rest of the rim crest (ref-1)
    for x in range(158, 196):
        if 186 <= x <= 189 or x in (164, 165) or img[KIBO[x], x] in tuple(ice):
            continue
        if x <= 170:
            img[KIBO[x], x] = ice[0]


def headlamp_path():
    """The Barafu route's summit push: zigzags up the east scree from Barafu (4670 m) to Stella Point on the rim."""
    pts = []
    y0, y1 = elev_y(4650), KIBO[226] + 1
    x, y = 238.0, float(y0)
    dirn = -1
    while y > y1:
        for _ in range(7):                    # one switchback leg: 7 px across, climbing 3 rows
            pts.append((x, y))
            x += dirn
            y -= 3 / 7
            if y <= y1:
                break
        dirn = -dirn
    out = []
    for x, y in pts:
        p = (int(x), int(round(y)))
        if not out or out[-1] != p:
            out.append(p)
    return out


# ---------------------------------------------------------------- forest ramp and far plains
def spur_line(seed, base, spurs, noise=0.8):
    """A skyline of receding forested spurs: each spur rises gently from its uphill side (the mountain is to
    the upper right) and falls more steeply on the downhill side; the skyline is the highest spur."""
    xs = np.arange(W) + 0.5
    y = np.full(W, float(base))
    for c, h, l1, l2 in spurs:
        d = xs - c
        hump = np.where(d < 0, np.exp(-(d / l1) ** 2), np.exp(-(d / l2) ** 2))
        y = np.minimum(y, base - h * hump)
    n = vnoise(seed)
    return y + (n(xs / 6.0) - 0.5) * noise


def crown_band(img, contour, y_end, lit, body, fill, rmin, rmax, seed, rows=1, row_dy=3.0):
    """Montane forest seen from afar: a band whose top edge is a row of tree crowns (lit cap upper left,
    body), with `rows` rows of crowns staggered inside it so it reads as canopy, not a slab.  Crowns are
    drawn back (upper) to front (lower); the fill shows between them as the shadow under the canopy."""
    r = rng(seed)
    for x in range(W):
        y0 = int(round(contour[x] + rmax * 0.7))
        img[max(0, y0):y_end, x] = fill
    for j in range(rows):
        x = -2 - r.random() * 3
        while x < W + 3:
            rad = rmin + r.random() * (rmax - rmin)
            if r.random() < 0.12:
                rad *= 1.35                                # an emergent crown (camphor, podocarpus)
            cx = x
            ci = int(min(W - 1, max(0, cx)))
            cy = contour[ci] + rad * 0.85 + j * row_dy + (r.random() - 0.5) * 1.3
            rx, ry = rad * 1.2, rad * 0.95
            for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
                if not 0 <= yy < y_end:
                    continue
                for xx in range(int(cx - rx) - 1, int(cx + rx) + 2):
                    if not 0 <= xx < W:
                        continue
                    nx, ny = (xx + 0.5 - cx) / rx, (yy + 0.5 - cy) / ry
                    if nx * nx + ny * ny > 1:
                        continue
                    if j < rows - 1 and ny > 0.5:
                        continue                           # the crown's foot is hidden in the shadow below it
                    img[yy, xx] = lit if (ny * 0.85 + nx * 0.5) < -0.5 and rad >= 1.6 else body
            x += rad * (1.5 + r.random() * 0.9)


def paint_far_forest(P, img):
    """The forest ramp just under the belt (seen in the belt's gaps): farthest, haziest band."""
    fr = P.ramp('forest')
    top = spur_line(31, FOREST_TOP + 2, [(60, 3, 50, 18), (150, 2, 60, 20), (240, 3, 45, 16), (300, 2, 40, 14)])
    crown_band(img, top, HZ + 2, fr[0], fr[0], fr[1], 0.9, 1.4, 301)
    return np.round(top).astype(int)


def paint_mid_forest(P, img):
    """Two nearer bands of receding spurs in front of the belt's foot (ref-1, ref-3): the middle band one
    value darker than the far one, the near farm/forest belt darker still; crowns along every edge."""
    fr = P.ramp('forest')
    mid = spur_line(32, 133, [(20, 7, 40, 12), (98, 9, 55, 14), (176, 6, 45, 12), (232, 8, 50, 15),
                              (300, 7, 40, 12)], noise=1.0)
    crown_band(img, mid, HZ + 2, fr[0], fr[1], fr[2], 1.2, 2.0, 302, rows=2, row_dy=3.2)
    near = spur_line(33, 145, [(50, 5, 45, 13), (136, 6, 50, 12), (205, 4, 35, 12), (278, 6, 55, 14)],
                     noise=1.0)
    crown_band(img, near, HZ + 2, fr[1], fr[2], fr[3], 1.6, 2.6, 303, rows=2, row_dy=3.6)


# ---------------------------------------------------------------- the cloud belt (animated)
# The belt (ref-1, ref-3) is many overlapping cumulus masses of very different size sitting on the forest at
# 2500-3000 m, with two breaks where the dark forest shows.  Each mass is a cell sprite; in the loop each
# mass rises and settles by one whole pixel on its own phase (an orographic belt puffs in place: it never
# drifts or sways, so the loop is seamless by construction and there is no boil inside the masses).
BELT_TOP = elev_y(3150)
BELT_BOT = elev_y(2450)


def belt_masses(P):
    r = rng(611)
    out = []
    gaps = [(54, 74), (252, 266)]                       # the two breaks (forest shows through)
    x = -14
    while x < W + 4:
        if any(g0 - 6 <= x < g1 for g0, g1 in gaps):
            x = next(g1 for g0, g1 in gaps if g0 - 6 <= x < g1) + int(r.random() * 3)
            continue
        big = r.random() ** 1.3
        w = int(14 + big * 38)
        h = int(5 + big * 12 + r.random() * 3)
        for g0, g1 in gaps:                              # never run a mass into a gap
            if x < g0 < x + w:
                w = max(10, g0 - x + 2)
        yb = int(round(BELT_BOT + 1 + (r.random() - 0.6) * 4))
        spr = pixlib.cloud_sprite(P, r, w, h)
        out.append(dict(spr=spr, x=x, y=yb - h + 1, ph=r.random(), depth=r.random()))
        x += int(w * (0.42 + r.random() * 0.3))
    # a second, lower row of smaller masses in front (they overlap the first row's feet)
    for x, w, h in ((8, 22, 7), (96, 30, 8), (150, 18, 6), (205, 34, 8), (284, 26, 7)):
        spr = pixlib.cloud_sprite(P, r, w, h)
        out.append(dict(spr=spr, x=x, y=int(BELT_BOT + 3 - h), ph=r.random(), depth=1.0 + r.random()))
    # loose scraps lower down in front of the middle forest band (ref-1, lower left)
    for x, y, w, h in ():      # (cycle 3: the two lone scraps read as stray puffs; removed)
        spr = pixlib.cloud_sprite(P, r, w, h)
        out.append(dict(spr=spr, x=x, y=y, ph=r.random(), depth=3.0, scrap=True))
    out.sort(key=lambda m: m['depth'])
    return out


def belt_dy(m, t):
    # -1, 0 or +1 rows; each mass on its own phase, period = the loop
    return int(round(0.75 * math.sin(2 * math.pi * (t + m['ph']))))


def paint_belt(img, masses, t, scraps=False):
    for m in masses:
        if bool(m.get('scrap')) != scraps:
            continue
        pixlib.blit(img, m['spr'], m['x'], m['y'] + belt_dy(m, t))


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
        pixlib.put(img, xb, y, tr[0])
        pixlib.put(img, xb + 1, y, tr[1])
    for side in (-1, 1):
        for i in range(int(hp * 0.25)):
            pixlib.put(img, int(xb + (side > 0) + side * i), int(yb - hp * 0.5 - i), tr[0])
    crown(img, xb + 0.5, yb - hp * 0.74, hp * 0.6, hp * 0.2, P.ramp('canopy'), r, flat=True)


def mango(img, P, xb, yb, h_m, r):
    s = scale_at(yb)
    hp = h_m * s
    tr = P.ramp('trunk')
    for y in range(int(yb - hp * 0.35), yb + 1):
        pixlib.put(img, xb, y, tr[1])
        if hp > 16:
            pixlib.put(img, xb + 1, y, tr[1])
    crown(img, xb + 0.5, yb - hp * 0.62, hp * 0.42, hp * 0.36, P.ramp('canopy'), r)


def ground_shadow(img, P, xb, yb, w, base):
    """A flat noon shadow under a crown: two rows (the lower one shorter), never a 1-row ruled line."""
    sh = P('grass', 3)
    for dy, f in ((0, 1.0), (1, 0.55)):
        hw = w / 2 * f
        for x in range(int(round(xb - hw)), int(round(xb + hw)) + 1):
            y = yb + dy
            if 0 <= x < W and 0 <= y < H and img[y, x] in base:
                img[y, x] = sh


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
    # wheel ruts: two darker lines in the near track that waver and break where the ground is hard
    nr = vnoise(44)
    for y in range(176, H):
        cx, w = track_x(y), track_w(y)
        for k, off in enumerate((-0.22, 0.2)):
            if nr(y / 5.0 + k * 50) < 0.3:
                continue
            x = int(round(cx + off * w + (nr(y / 9.0 + k * 90) - 0.5) * 2))
            img[y, x] = e[1]
            if w > 16:
                img[y, x + 1] = e[1]
    r = rng(43)
    # bare laterite patches in the grass (ref-4): flat, of varied size, bigger toward the viewer
    # (no loose laterite patches in the grass: flat red ellipses read as floating stripes; the red earth
    # shows on the track, the lanes and the yards)
    for _ in range(0):
        y = int(160 + r.random() ** 0.8 * 42)
        x = int(r.random() * W)
        s = scale_at(y)
        pw, ph = (2 + r.random() * 4) * s, max(1.0, (0.5 + r.random() * 0.5) * s)
        for yy in range(int(y - ph), int(y + ph) + 1):
            for xx in range(int(x - pw), int(x + pw) + 1):
                if 0 <= xx < W and 0 <= yy < H and ((xx + 0.5 - x) / pw) ** 2 + ((yy + 0.5 - y) / ph) ** 2 <= 1:
                    img[yy, xx] = e[1] if yy > y else e[0]
    # dry grass tussocks: every one its own width, height and ragged top, grounded on a dark base row;
    # sizes by distance; spaced by a minimum gap so they never fall into rows
    placed = []
    tries = 0
    while len(placed) < 20 and tries < 600:
        tries += 1
        y = int(162 + r.random() ** 0.55 * 42)
        x = int(r.random() * W)
        s = scale_at(y)
        if abs(x - track_x(y)) < track_w(y) / 2 + 2:
            continue
        if any(abs(x - px) < 10 * s and abs(y - py) < 3 for px, py in placed):
            continue
        placed.append((x, y))
        cw = max(3, int(round((0.9 + r.random() * 1.6) * s * 1.6)))
        ch = max(2, int(round((0.35 + r.random() * 0.5) * s * 1.6)))
        nt = vnoise(int(r.random() * 9999))
        lean = (r.random() - 0.5) * 0.6
        for i in range(cw):
            xx = x + i
            if not 0 <= xx < W:
                continue
            u = (i + 0.5) / cw
            hh = ch * math.sin(math.pi * u) ** 0.6 * (0.55 + 0.6 * nt(i / 1.7))
            hh = max(1, int(round(hh)))
            for j in range(hh):
                yy = y - j
                c = g[3] if j == 0 else (g[0] if j == hh - 1 and u + lean < 0.55 and hh > 2 else
                                         g[1] if j == hh - 1 else g[2])
                img[yy, xx] = c
        # (no seed stalks: at this size they read as hatch marks)
    # tall dry grass banks in the near foreground on both sides of the track (ref-4): one mass per side with
    # a ragged top of clumps and seed heads of varied width (never a row of one round lump); lit where the
    # top faces up-left, shade patches inside from a 2-D noise, darker toward the frame's foot
    bank = np.full((H, W), -1, dtype=np.int16)
    top = spur_line(45, 211, [(10, 21, 30, 40), (66, 15, 25, 22), (214, 15, 20, 40), (290, 23, 40, 30)],
                    noise=1.5)
    nb, nc, nd = vnoise(461), vnoise(462), vnoise2(463)
    rj = rng(465)
    jit = rj.random(W // 2 + 2) ** 1.6 * 3.4                  # blade-tuft heights per 2-px column
    tops = np.zeros(W, dtype=int)
    for x in range(W):
        xq = x // 2                                         # 2-px blades at least: no 1-px sticks
        clump = 3.2 * max(0.0, nb(x / 4.3) - 0.3) + 1.6 * max(0.0, nb(x / 1.9 + 70) - 0.55)
        head = 2 if nc(xq / 1.3 + 9) > 0.84 else 0          # a few seed-head plumes above the mass
        tops[x] = int(round(top[x] - clump - head - jit[xq]))
    for x in range(W):
        xq = x // 2
        for y in range(max(0, tops[x]), H):
            d = y - tops[x]
            s2 = nd(x / 6.0, y / 3.5)
            if d < 1 + (jit[xq] > 1.4):
                k = 0                                       # sunlit straw tips
            elif d < 4:
                k = 1
            else:
                k = 1 if s2 > 0.55 else 2
                if y > 196 + s2 * 8:
                    k = 3 if s2 < 0.45 else 2
            bank[y, x] = g[k]
    for y in range(H):
        cx, w = track_x(y), track_w(y)
        for x in range(W):
            if bank[y, x] >= 0 and abs(x + 0.5 - cx) > w / 2 + 1:
                img[y, x] = bank[y, x]
    # a few dry thorn bushes (ref-4 right): low rounded, olive-brown, darker than the grass
    sh_ramp = [P('thorn', 2), P('thorn', 3), P('trunk', 0)]
    for x, y, wm in ((214, 186, 1.6), (300, 176, 1.3), (12, 181, 1.1), (178, 197, 1.8), (64, 168, 1.0)):
        s = scale_at(y)
        crown(img, x + 0.5, y - wm * s * 0.45, wm * s * 0.9, wm * s * 0.5, sh_ramp, rng(x + y))


def banana(img, P, x, yb):
    """A banana clump (3-5 m) beside a house: low rounded clump of broad leaves on the ground."""
    cp = P.ramp('canopy')
    s = scale_at(yb)
    h = max(2, int(round(4.5 * s)))
    crown(img, x + 0.5, yb - h * 0.45, max(1.6, h * 0.6), max(1.2, h * 0.45), cp[:3], rng(x * 7 + yb), flat=True)


def moshi_house(img, P, x, yb, r, night, lights, block=False):
    """Single-storey block house (8-13 m x 3 m to the eaves) with an iron roof (red-painted or galvanised,
    hip or gable) and 1 px eaves (pixlib.house); `block` = a two-storey town block with a flat roof."""
    s = scale_at(yb)
    if block:
        w, h = max(6, int(round(15 * s))), max(4, int(round(6.5 * s)))
        pixlib.house(img, x, yb, w, h, P, roof='flat', roof_ramp='roofg', night=night, lights=lights, r=r,
                     storeys=True)
        return w
    w = max(4, int(round((8 + r.random() * 5) * s)))
    h = max(2, int(round(3.0 * s)))
    pixlib.house(img, x, yb, w, h, P, roof='hip',
                 roof_ramp='roof' if r.random() < 0.6 else 'roofg', night=night, lights=lights, r=r, win_p=0.7)
    return w


# clusters of Moshi's southern edge: (x0, x1, front row, tiers, has a town block); the track runs between
TOWN = [(-6, 74, 164, 3, False), (128, 170, 157, 2, False), (192, 262, 161, 3, True), (274, 326, 166, 2, False)]


def paint_town(P, img, night, r):
    """Moshi grown into the land (ref-2, ref-3): the far town is a canopy of mango / rain-tree crowns with a
    few roofs showing; the near edge has clusters on 2-3 stepped tiers, each tier on its own red lane,
    shade trees behind and in the gaps, banana clumps beside the houses."""
    cp = P.ramp('canopy')
    e = P.ramp('earth')
    lights = []
    # far town canopy: crowns of varied size in two rows, emergent eucalyptus / grevillea
    top = spur_line(51, 148, [(40, 2, 30, 20), (120, 1.5, 25, 25), (200, 2.5, 40, 18), (290, 2, 30, 20)],
                    noise=1.6)
    crown_band(img, top, HZ + 3, cp[1], cp[2], cp[3], 1.3, 2.4, 501, rows=2, row_dy=2.6)
    for x, hp in ((58, 9), (154, 11), (160, 8), (247, 10), (309, 7)):       # tall narrow emergents
        crown(img, x + 0.5, top[x] - hp * 0.35, 1.6, hp * 0.45, cp[1:], rng(x))
    # roofs showing through the far canopy (small, at the canopy's distance)
    for x, w in ((22, 4), (47, 3), (96, 5), (139, 3), (182, 4), (226, 5), (268, 3), (296, 4)):
        y = int(round(top[x] + 3))
        rc = P('roof', 0) if x % 3 else P('roofg', 0)
        for xx in range(x, x + w):
            img[y, xx] = rc
            img[y + 1, xx] = P('wall', 0) if xx < x + w - 1 else P('wall', 1)
    # near clusters
    for x0, x1, base, tiers, has_block in TOWN:
        for tier in range(tiers - 1, -1, -1):
            b = base - tier * 4
            inset = tier * 5 + int(r.random() * 3)
            a0, a1 = x0 + inset, x1 - inset
            # plan the tier: houses with gaps of varied width
            slots = []
            xx = a0 + int(r.random() * 3)
            while xx < a1 - 3:
                blk = has_block and tier == 0 and not any(s[0] == 'block' for s in slots) and xx > a0 + 12
                ww = int(round((15 if blk else 10.5) * scale_at(b)))
                if abs(xx + ww / 2 - track_x(b)) > track_w(b) / 2 + ww / 2 + 2:
                    slots.append(('block' if blk else 'house', xx, ww))
                xx += ww + 2 + int(r.random() * 6 * scale_at(b))
            # the lane in front of the tier: red laterite yards and a path, broken between the houses
            for kind, hx, ww in slots:
                if r.random() < 0.35:
                    continue                               # this yard is grass, no lane in front
                ly = b + 1 + (1 if r.random() < 0.4 else 0)
                for xx in range(hx - int(r.random() * 2), hx + ww - int(r.random() * 3)):
                    if 0 <= xx < W:
                        img[ly, xx] = e[0]
                        if ly + 1 < H and xx > hx:
                            img[ly + 1, xx] = e[1]        # a 2-row yard, never a 1-px ruled lane
            # shade trees behind the tier (mango, rain tree): each at its own depth, sized by that depth
            for _ in range(max(1, (a1 - a0) // 22)):
                tx = int(a0 + r.random() * max(1, a1 - a0))
                tb = b - 1 - int(r.random() * 4)
                if r.random() < 0.5:
                    mango(img, P, tx, tb, 10 + r.random() * 9, r)
                else:
                    fever_tree(img, P, tx, tb, 13 + r.random() * 9, r)
            for kind, hx, ww in slots:
                if r.random() < 0.45:
                    banana(img, P, hx - 1, b)
            for kind, hx, ww in slots:
                moshi_house(img, P, hx, b, r, night, lights, block=(kind == 'block'))
            # a tree standing in a yard between houses (trees in the gaps)
            for kind, hx, ww in slots:
                if r.random() < 0.3:
                    mango(img, P, hx + ww + 1, b + 1, 7 + r.random() * 5, r)
    return lights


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
    lights = paint_town(P, img, night, r)
    grass = set(P.ramp('grass'))
    # the savanna at the town edge, scattered in depth with sizes by distance (scale_at): umbrella thorns of
    # varied age and lean, rain trees and mangoes; far -> near
    trees = [
        ('thorn', 112, 158, 6, 0.1), ('thorn', 182, 160, 4, -0.1), ('mango', 268, 162, 12, 0),
        ('fever', 104, 166, 17, 0), ('thorn', 176, 168, 7, 0.05), ('thorn', 262, 171, 5, -0.1),
        ('thorn', 146, 173, 4, 0.15), ('mango', 40, 175, 10, 0), ('thorn', 86, 182, 7, 0.08),
        ('thorn', 228, 186, 6, -0.12), ('thorn', 30, 201, 8, 0.1), ('thorn', 282, 204, 12, -0.08),
    ]
    rt = rng(88)
    spots = [(x, y) for _, x, y, _, _ in trees]
    while len(trees) < 24:
        y = int(153 + rt.random() ** 1.6 * 34)
        x = int(rt.random() * W)
        if abs(x - track_x(y)) < track_w(y) / 2 + 6:
            continue
        if any(abs(x - sx) < 14 and abs(y - sy) < 6 for sx, sy in spots):
            continue
        spots.append((x, y))
        k = rt.random()
        if k < 0.45:
            trees.append(('thorn', x, y, 5 + rt.random() * 4, (rt.random() - 0.5) * 0.3))
        elif k < 0.8:
            trees.append(('mango', x, y, 8 + rt.random() * 8, 0))
        else:
            trees.append(('fever', x, y, 12 + rt.random() * 8, 0))
    trees.sort(key=lambda t: t[2])
    for kind, x, y, h, lean in trees:
        s = scale_at(y)
        if kind == 'thorn':
            ground_shadow(img, P, x + 1, y, h * s * 1.3, grass)
            umbrella_thorn(img, P, x, y, h, r, lean)
        elif kind == 'mango':
            ground_shadow(img, P, x, y, h * s * 0.8, grass)
            mango(img, P, x, y, h, r)
        else:
            ground_shadow(img, P, x, y, h * s * 0.9, grass)
            fever_tree(img, P, x, y, h, r)
    # two people walking up the track toward town (ref-4)
    for (yb, dx, sh) in ((179, -2, 'shirt'), (180, 2, 'shirt2')):
        person(img, P, int(round(track_x(yb) + dx)), yb, sh)
    return lights


# ---------------------------------------------------------------- scene
class Scene:
    def __init__(self, tod):
        self.tod = tod
        self.night = tod == 'night'
        self.P = P = pixlib.Palette(PAL[tod], keep_apart=[{'rock', 'forest'}, {'ice', 'cloud'}])
        base = np.zeros((H, W), dtype=np.int16)
        paint_sky(P, base)
        if self.night:
            paint_stars(P, base)
            paint_moon(P, base)
        paint_kibo(P, base, self.night)
        kib = kibo_mask() & (np.arange(H)[:, None] < HZ)
        pixlib.despeckle(base, mask=kib)                  # single-pixel noise in the gullies and ice edges
        paint_far_forest(P, base)
        self.base = base
        # layers drawn on transparent canvases: the middle forest band (in front of the belt's feet), then
        # the near band + town + savanna (in front of the low cloud scraps)
        self.mid = np.full((H, W), -1, dtype=np.int16)
        fr = P.ramp('forest')
        mid = spur_line(32, 136, [(20, 9, 40, 12), (98, 12, 55, 14), (176, 8, 45, 12), (232, 11, 50, 15),
                                  (300, 9, 40, 12)], noise=1.0)
        crown_band(self.mid, mid, HZ + 2, fr[0], fr[1], fr[2], 1.2, 2.0, 302, rows=2, row_dy=3.2)
        self.near = np.full((H, W), -1, dtype=np.int16)
        near = spur_line(33, 145, [(50, 5, 45, 13), (136, 6, 50, 12), (205, 4, 35, 12), (278, 6, 55, 14)],
                         noise=1.0)
        cp = P.ramp('canopy')
        crown_band(self.near, near, HZ + 2, cp[2], cp[3], fr[3], 1.6, 2.6, 303, rows=2, row_dy=3.6)
        self.lights = paint_foreground(P, self.near, self.night)
        for lay in (self.mid, self.near):
            pixlib.despeckle(lay, mask=(lay >= 0) & (np.arange(H)[:, None] < 150))
        self.masses = belt_masses(P)
        self.path = headlamp_path()

    def frame(self, fi):
        t = fi / NF
        P = self.P
        img = self.base.copy()
        if self.night:
            # Barafu camp lights and the summit push: headlamps spaced along the zigzag, climbing one step per frame cycle
            for x, y in ((239, int(elev_y(4650)) + 1), (241, int(elev_y(4650)) + 1), (237, int(elev_y(4650)) + 2)):
                img[y, x] = P('lamp')
            L = len(self.path)
            nl = 7
            for i in range(nl):
                p = ((i + t) / nl) % 1.0        # each lamp walks to the next one's place per loop: slow, seamless
                j = int(p * (L - 1))
                x, y = self.path[j]
                img[y, x] = P('headlamp')
        paint_belt(img, self.masses, t)
        pixlib.stamp(img, self.mid)
        paint_belt(img, self.masses, t, scraps=True)
        pixlib.stamp(img, self.near)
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
            stats[tod]['seam_step'] = pixlib.seam_step(frames[:NF])
            ims = [to_pimage(sc.P, f).resize((W * SCALE, H * SCALE), Image.NEAREST) for f in frames[:NF]]
            name = f'b-pixel-{PEAK}-loop.gif' if tod == 'day' else f'b-pixel-{PEAK}-night-loop.gif'
            ims[0].save(os.path.join(out, name), save_all=True, append_images=ims[1:], duration=1000 // FPS,
                        loop=0, optimize=False, disposal=1)
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(stats)


if __name__ == '__main__':
    main()
