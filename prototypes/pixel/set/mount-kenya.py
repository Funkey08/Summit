"""Mount Kenya from the upper Mackinder Valley (4006 m), in the set's detailed-pixel style.

Native canvas 320x205, one indexed palette per time of day, x4 to the 1280x820 app crop.  February: the
north faces of the central peaks face the camera and stay in shade at noon (back-lit rims, ice in the
couloirs, snow on ledges; no snow cap).  Point Lenana is the smaller rock pyramid on the left of the
skyline, Batian and Nelion the twin towers right of it and higher, Point John / Peter / Dutton smaller
spikes; scree fans below (ref-1, ref-2, ref-3).  The U-shaped valley: steep olive moorland walls with crag
bands and a pin-cushion of giant groundsels (ref-2, ref-4), a flat floor with a stream, tussock and silver
Helichrysum, Shipton's Camp at the valley head (green roof, tents, ref-6), framing groundsels and a
Lobelia telekii in front (ref-5).  Torn mist on the walls (ref-5).  Night: moon, stars, camp lights.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/mount-kenya.py --out <dir>
"""
import json, math, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixlib  # noqa: E402

PEAK = 'mount-kenya'
W, H, SCALE = 320, 205, 4

PAL = {
    'day': dict(
        sky=['#2d66bd', '#3a78c9', '#4a89d3', '#5e9bdc', '#78aee3', '#97c1e8'],
        cloud=['#f2f4f6', '#d6dde5', '#b4bfcc', '#919dad'],
        rock=['#c9a27a', '#9c8070', '#7a6c6c', '#5a5059', '#423a44'],
        ice=['#f4f7fb', '#c4d1e2', '#93a4bf'],
        scree=['#bfb3a0', '#a19582', '#83786a'],
        moor=['#9a9459', '#7b7845', '#5e5d36', '#434328'],
        crag=['#6a6152', '#4b453c'],
        gs=['#8dab4c', '#5f8235', '#405c27'],                 # groundsel rosettes
        skirt=['#8a7258', '#64513f', '#45382c'],              # dead-leaf skirts, trunks
        silver=['#bcc8a2', '#93a27e', '#6c7b5a'],
        lob=['#9aa88a', '#74826a', '#56624f'],
        water=['#a6c8de', '#7aa0bb'],
        roof=['#4f8456', '#365e3d'], wall=['#c2b8a6', '#938a7c', '#6d665c'],
        tent=['#e2b12a', '#d2622c'],
        star='#ffffff', moon='#fffbe6', win='#ffd27a', lamp='#ffd27a', headlamp='#fff2c0',
    ),
    'night': dict(
        sky=['#05080f', '#090e1d', '#0d1429', '#121b36', '#182443', '#1f2d50'],
        cloud=['#5c6688', '#4a5476', '#3b4463', '#2d344e'],
        rock=['#575c80', '#464a6a', '#363954', '#2a2d45', '#1f2236'],   # c7: moonlit towers a value band above the land
        ice=['#b9c6e4', '#8c9cc4', '#66759f'],
        scree=['#3e4258', '#32364b', '#282b3d'],
        moor=['#3b4341', '#2b3231', '#202626', '#171b1b'],   # cycle 7: wider night steps (floor vs walls)
        crag=['#22262b', '#191c20'],
        gs=['#26332a', '#1d2821', '#151d18'],
        skirt=['#2a2826', '#211f1e', '#181716'],
        silver=['#4a5254', '#3a4243', '#2d3434'],
        lob=['#343c3a', '#2a302f', '#212625'],
        water=['#3e4a6a', '#2e3854'],
        roof=['#26302c', '#1c2421'], wall=['#3c3b42', '#2e2d34', '#222128'],
        tent=['#a0742a', '#8a4a2a'],
        star='#fff8e6', moon='#f3efd9', win='#ffcf6e', lamp='#ffcf6e', headlamp='#fff2c0',
    ),
}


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


def put(img, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        img[int(y), int(x)] = c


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


def profile(pts, seed=0, rough=0.0):
    xs = np.arange(W) + 0.5
    px, py = zip(*pts)
    p = np.interp(xs, px, py)
    if rough:
        n = vnoise(seed)
        p = p + (n(xs / 2.3) - 0.5) * rough
    return np.round(p).astype(int)


# ---------------------------------------------------------------- geometry (native px)
# Valley head floor ~ row 124; Batian (5199 m, 4.3 km, ~15.6 deg up) at row 33, Lenana (4985 m, 5.3 km,
# ~10.5 deg up) at row 60, from the projection (5.5 px per degree) with the set's mild vertical stretch.
FLOOR_Y = 124
# The central peaks, hand-built from ref-1 (same valley, same direction) and ref-2/ref-3 (shape of the towers)
# cycle 4: Batian + Nelion are ONE massive blocky tower (ref-3, ref-2): a sheer left face, a broad crenellated
# top with the Gate of the Mists as a shallow notch, a stepped right shoulder down to Point Dutton; Point John a
# square buttress in front-left of the block (ref-2's warm lit wall)
PEAKS = [(60, 104), (84, 92), (100, 80), (110, 68), (116, 61), (119, 60), (123, 63), (130, 72),   # Lenana
         (136, 80), (140, 76), (142, 66), (145, 63), (150, 62), (153, 64), (155, 61),             # Point John block
         (157, 50), (158, 40), (160, 34), (163, 32), (166, 33), (168, 31), (171, 30), (174, 32),  # Nelion top
         (177, 33), (179, 36), (181, 37), (183, 34), (185, 31), (188, 29), (191, 28), (194, 30),  # Gate, Batian
         (197, 29), (200, 31), (203, 34), (205, 33), (207, 38), (209, 41), (213, 42), (215, 47),  # shoulder
         (219, 52), (223, 51), (226, 56), (231, 64), (236, 70), (240, 69), (245, 76), (254, 88),
         (270, 102), (330, 112)]                                                                  # Point Dutton
SKY_P = profile(PEAKS, 3, 0.7)
# lit west flanks: (summit x, summit y, how far left the plane reaches at the top) for Lenana, Point John,
# Nelion, Batian and Point Dutton
FACETS = [(187, 31, 3), (174, 35, 6), (152, 65, 4), (119, 60, 8), (206, 52, 3)]
# valley walls: left steep moorland wall (ref-1 left), right wall rising to the top-right corner
LEFT = profile([(-5, 46), (20, 47), (40, 53), (58, 63), (74, 76), (90, 94), (104, 110), (118, 122),
                (128, 128), (140, 140)], 5, 1.4)
RIGHT = profile([(150, 140), (172, 128), (190, 121), (210, 112), (232, 98), (252, 84), (272, 66),
                 (292, 50), (310, 40), (330, 34)], 6, 1.4)


def scale_at(y):
    """px per metre for something standing on floor row y (0.7 at the valley head, ~9 at the bottom)."""
    t = max(0.0, (y - FLOOR_Y) / (H - FLOOR_Y))
    return 0.7 + 8.5 * t ** 2.2


# ---------------------------------------------------------------- peaks
def paint_peaks(P, img, night):
    rk = P.ramp('rock')
    ice = P.ramp('ice')
    sc = P.ramp('scree')
    nz, nc = vnoise(21), vnoise(22)
    base_y = 112
    # cycle 4 (ref-3, ref-2): broad rock FACES, not organ pipes.  Each tower is a few big planes: the sheer
    # west faces catch the light (warm tan), the broad north faces are in shade (February), split by a handful
    # of wandering 2-px fissures of varied length; a lit lower buttress under the Gate (ref-3's orange wall)
    nf = vnoise(24)
    nq = vnoise2(25)

    def wob(y, s, a=2.0):
        return (nf(math.floor(y / 3.0) * 0.8 + s) - 0.5) * a

    for x in range(56, W):
        top = SKY_P[x]
        for y in range(top, base_y + 4):
            d = y - top
            k = 2
            if x < 136:                                     # Lenana: lit west flank, shaded east side
                if x < 119 - (y - 60) * 0.18 + wob(y, 3):
                    k = 1
            elif x < 157:                                   # Point John's block: a lit square buttress
                k = 1 if x < 153 + wob(y, 9, 1.5) else 3
                if x < 140 + (y - 62) * 0.1 + wob(y, 11):
                    k = 2                                   # its shaded left side
            elif x < 216:                                   # Batian / Nelion
                if x < 163 + (y - 32) * 0.12 + wob(y, 13):
                    k = 1                                   # the sheer lit west face of Nelion
                elif 183 + wob(y, 17, 2) < x < 205 + wob(y, 19, 2) and y > 68 - (x - 183) * 0.15 + wob(x / 2.0, 21, 4):
                    k = 1                                   # the lit lower buttress under the Gate (ref-3)
                elif x > 205 + (y - 38) * 0.35 + wob(y, 27):
                    k = 3 if y < 60 else 2                  # the right shoulder turns further from the light
            else:                                           # Point Dutton and the east ridge
                k = 2
            if d < 2 and k >= 2 and SKY_P[x - 1] > top:
                k = k - 1                                   # a lit rim where the skyline faces up-left
            if y > 96 + wob(x / 3.0, 31, 5) and k >= 2:
                k = 2                                       # lower slabs: one calm shade value
            img[y, x] = rk[k]
    # fissures: few, wandering, each its own length and width; two open into shadowed chimneys that widen
    # downward (ref-3's dark clefts between buttresses), the rest stay 2 px
    for fx, y0, y1, drift, seed, grow in ((170, 36, 64, 0.10, 41, 0.0), (180, 40, 92, 0.03, 43, 0.09),
                                          (197, 34, 58, -0.08, 47, 0.0), (209, 44, 92, 0.18, 49, 0.07),
                                          (146, 68, 94, 0.05, 51, 0.0), (99, 68, 96, 0.14, 53, 0.05),
                                          (126, 72, 102, -0.06, 55, 0.0)):
        for y in range(y0, y1):
            xc = int(round(fx + (y - y0) * drift + wob(y, seed, 2.4)))
            ww = 2 + int((y - y0) * grow)
            for j in range(ww):
                xx = xc + j
                if 0 <= xx < W and y > SKY_P[xx] + 2:
                    img[y, xx] = rk[3] if j < ww - 1 or ww == 2 else rk[4]
    # ice (February, north side): the Diamond Couloir under the Gate as one uneven 3-4 px gully broken once,
    # the snow cone at its foot (ref-3), and ledge patches 2 rows deep on the shoulders (ref-3 right side)
    for y in range(46, 70):
        if 57 <= y < 60:
            continue                                        # broken once over a rock step
        u = (y - 46) / 24.0
        xc = 182.5 + (y - 46) * 0.05 + wob(y, 61, 1.6)
        ww = 3 + (1 if u > 0.35 else 0) + (1 if nf(y * 0.35 + 70) > 0.6 else 0)
        for j in range(ww):
            xx = int(round(xc - ww / 2.0)) + j
            if y > SKY_P[xx] + 1:
                # in shade (north face, February): shaded ice, a lighter left rim only where it widens
                img[y, xx] = ice[1] if (j == 0 and ww > 3) else ice[2]
    for y in range(0):                                      # (cycle 5: the gully-foot snow cone read as a blob)
        hw = (y - 94) * 0.4 + 1
        for xx in range(int(181 - hw), int(183 + hw * 0.8)):
            img[y, xx] = ice[1] if xx < 181 else ice[2]
    # Lenana and Point John (ref-2, ref-3): snow lodged on a few ledges and in one gully, never a cap
    for px, py, pw, sd, sl in ((101, 86, 9, 93, -0.45), (139, 79, 7, 97, -0.3)):
        for j in range(pw):
            xx = px + j
            # cycle 6: the ledge climbs with the face's strata (no level white brick)
            t0 = max(int(round(py + j * sl)), SKY_P[xx] + 2) + (1 if nf(xx * 0.9 + sd) > 0.7 else 0)
            for q in range(2 if 0 < j < pw - 1 else 1):
                img[t0 + q, xx] = ice[0] if q == 0 and xx < 136 else (ice[1] if j < pw - 2 else ice[2])
    for y in range(70, 92):                                 # Lenana's north gully, a dark cleft with ice in it
        xc = int(round(110 + (y - 70) * 0.25 + wob(y, 99, 1.6)))
        img[y, xc] = rk[3]
        img[y, xc + 1] = ice[2] if 74 < y < 86 else rk[3]
        img[y, xc + 2] = rk[3] if y > 76 else img[y, xc + 2]
    for px, py, pw, sd in ((198, 33, 7, 73), (211, 45, 7, 75), (223, 54, 6, 77), (240, 71, 7, 85)):
        # (cycle 6: the Lenana-top patch (112, 66) read as a level white brick; dropped)
        for j in range(pw):
            xx = px + j
            if not 0 <= xx < W:
                continue
            t0 = max(py, SKY_P[xx] + 2) + (1 if nf(xx * 0.9 + sd) > 0.6 else 0)
            dep = 2 + (1 if 1 < j < pw - 2 else 0)
            for q in range(dep):
                img[t0 + q, xx] = ice[0] if q == 0 else (ice[1] if j < pw - 2 else ice[2])
    # scree fans and moraine below the walls (pale, smooth, a few streaks)
    fan = profile([(60, 120), (84, 112), (100, 104), (116, 108), (130, 100), (146, 106), (160, 97), (176, 101),
                   (190, 93), (206, 99), (222, 96), (240, 104), (270, 112), (330, 118)], 9, 1.6)
    # cycle 5 (ref-2, ref-3): separate pale scree CONES spreading from each gully foot, lit on their west
    # half, with dark moraine/rock between them; streaks run radially down each cone (no level band)
    # cycle 6 (lead c5: 'pale bubbles in a row'): the rock foot is one ragged line low on the massif; each
    # apron starts INSIDE the rock as a narrow chute at the foot of its chimney/gully and is already wide
    # where it leaves the rock; dark rock buttresses run down between the aprons; aprons of different
    # widths and lengths merge into moraine at the floor (no domes: the pale tops are the chutes)
    foot = profile([(56, 112), (90, 108), (120, 110), (150, 107), (175, 109), (200, 106), (230, 110),
                    (260, 108), (330, 114)], 31, 2.2)
    # (chute x at its top, chute top y, spread, seed): the chimneys of the fissure list + Lenana's gully
    cones = ((103, 99, 0.42, 3), (147, 89, 0.62, 7), (182, 99, 0.70, 11), (218, 86, 0.50, 13),
             (243, 102, 0.36, 17))   # cycle 7: chute tops at very different heights (no row of equal cones)
    nm = vnoise2(29)
    nb = vnoise(33)
    for x in range(56, W):
        for y in range(min(fan[x], 90), FLOOR_Y + 8):
            if y < SKY_P[x] + 3:
                continue
            d = y - foot[x]
            k = -1                                         # keep the rock above the foot
            if d >= 0:
                k = 2 if nm(x / 4.0, y / 3.0) > 0.42 else 1      # moraine low between the aprons
                if d < 2 + nb(x / 15.0) * 4:
                    k = 5                                  # ragged buttress feet between the gully tongues
                else:
                    k = 0 if nm(x / 5.0 + 7, y / 4.0) < 0.68 else 1   # one continuous scree slope below
            for ax, ay, spread, sd in cones:
                dy = y - ay
                if dy < 0 or k in (0, 1) and d >= 0:
                    continue
                hw = 1.5 + spread * 1.4 * dy ** 0.85 + (nz(dy / 5.0 + sd * 10) - 0.5) * 0.8
                if d < 0:
                    hw = min(hw, 1.8 + dy * 0.3)           # a tongue reaching up its gully
                dx = x - (ax + (dy * 0.04 if ax > 160 else -dy * 0.04))
                if abs(dx) < hw:
                    # one apron, no lit/shade split (that read as little pyramids): pale with soft patches
                    k = 1 if nm(x / 3.0 + sd * 5, y / 4.5) > 0.62 else 0
                    ang = math.atan2(dx, dy + 3)
                    if nz(ang * 9.0 + sd * 7) > 0.8 and dy > 6:
                        k = 1                                  # radial streaks down the cone
                    if abs(dx) > hw - 1.5 and dy > 3:
                        k = 1                                  # a slightly darker rim against the moraine
                    break
            if k < 0:
                continue
            if d < 0 and k != 5:
                k = 1 if (k == 0 and y < foot[x] - 3) else k      # chutes slightly darker high up
            if y > FLOOR_Y - 5 and nc(x / 4.0) > 0.55:
                k = 2                                    # moraine rubble at the foot, darker
            img[y, x] = rk[2] if k == 5 else sc[min(2, k)]
    # two lateral moraine crests curving down from the towers (ref-2): a lit crest row, a shaded row under it
    for x0, x1, yc, sag in ():                              # (cycle 4: ruled crest lines removed)
        for x in range(x0, x1):
            u = (x - x0) / (x1 - x0)
            y = int(round(yc + sag * (2 * u - 1) ** 2 - sag + (u if x0 > 150 else 1 - u) * 6))
            if y > SKY_P[x] + 2 and y >= fan[x] + 2 and y < FLOOR_Y + 4:
                img[y, x] = sc[0]
                img[y + 1, x] = sc[2]
                if (x - x0) % 9 < 6:
                    img[y + 2, x] = sc[2]


# ---------------------------------------------------------------- walls
def rosette_plant(img, P, x, yb, hp, r, hidden_trunk=False):
    """A giant groundsel seen from afar (ref-2, ref-4), cycle 4: never one T stamp.  Five growth forms picked
    per plant (single head, leaning single, Y fork, three-head candelabra, young stemless rosette); forks rise
    diagonally (one px per row, never a horizontal bar); heads 1-4 px wide with ragged lit tops; trunks are the
    dark dead-leaf skirt, 1 px far / 2 px near."""
    gs, sk = P.ramp('gs'), P.ramp('skirt')
    hp = max(3, int(round(hp)))
    tw = 1 if hp < 7 else 2
    form = r.random()
    if hp < 4 or form < 0.12:
        form = 'young'
    elif form < 0.45:
        form = 'single'
    elif form < 0.62:
        form = 'lean'
    elif form < 0.86:
        form = 'fork'
    else:
        form = 'three'

    def head(cx, cy, w, hh):
        # a cabbage crown: lower row narrower and darker, top row ragged and lit on the left
        for j in range(hh):
            y = cy - j
            ww = w if j == hh - 1 or hh == 1 else max(1, w - 1)
            x0 = cx - ww // 2
            for i in range(ww):
                if j == hh - 1 and hh > 1 and w > 2 and (i == 0 or i == ww - 1) and r.random() < 0.45:
                    continue                                    # ragged leaf tips at the rim corners
                if j == hh - 1:
                    c = gs[0] if (i < ww // 2 and ww >= 3 and not hidden_trunk) else gs[1]   # lit tips: rim plants only
                else:
                    c = gs[1] if (i < ww // 2 and ww >= 3) else gs[2]
                put(img, x0 + i, y, c)

    if form == 'young':                                         # a stemless rosette on the ground
        w = 2 + int(r.random() * 2)
        head(x, yb, w, 1 if hp < 5 else 2)
        return
    hw = 2 + int(r.random() * 2) + (1 if hp >= 9 else 0)
    hh = 1 if hp < 3.5 else (2 if hp < 9 else 3)            # cycle 7: upright cups, not flat crowns
    trunk = max(2, int(round(hp * 0.55)) - hh + 1)        # cycle 6: shorter skirt, so far plants are not sticks
    tw = 1 if hp < 4 else 2
    hw = max(hw, tw + 1)
    if form in ('fork', 'three') and hp < 12:
        form = 'single'
    lean = 0
    if form == 'lean':
        lean = 1 if r.random() < 0.5 else -1
    # trunk (skirt): dark, a lit left column on 2-px trunks; a leaning trunk steps once
    step_at = trunk // 2
    for j in range(trunk):
        dx = lean if j >= step_at else 0
        for i in range(tw):
            if hidden_trunk:                                # inside a stand: the skirt sinks into its shade
                put(img, x + dx + i, yb - j, gs[2] if j < trunk - 1 else sk[1])
                continue
            put(img, x + dx + i, yb - j, sk[1] if ((i == 0 and tw > 1) or tw == 1) else sk[2])   # far 1-px skirts mid-tone
    tx = x + lean + (tw - 1) / 2.0
    ty = yb - trunk
    if form in ('single', 'lean'):
        head(int(round(tx)), ty, hw, hh)
        return
    # forks: diagonal arms from the trunk top, one px out per row
    arms = [-1, 1] if form == 'fork' else [-1, 0, 1]
    for a in arms:
        ln = 0 if a == 0 else 1 + int(r.random() * 2) + (1 if hp >= 9 else 0)
        ax, ay = int(round(tx)), ty
        for s in range(ln):
            if s < 1 or s % 2 == 0:
                ax += a                                     # out one px, then mostly straight up (candelabra)
            ay -= 1
            put(img, ax, ay + 1, sk[2])
        head(ax, ay, max(2, hw - 1), hh)

def dense_groves(P, img, top, side, height_fn, seed, thresh=0.5, y_max=None):
    """cycle 4 (ref-2, ref-3): groundsels as a pin-cushion over whole stretches of the wall: a jittered grid
    (spacing grows with plant size) kept where a 2-D noise says 'grove', thinning out at the grove edges."""
    r = rng(seed)
    nd = vnoise2(seed + 1)
    ng = vnoise(seed + 11)

    def gap(xi, yi):
        # bare tussock gullies running down the wall's fall line break long stands into a few
        return 2.2 * max(0.0, 0.42 - ng((xi + yi * (0.9 if side == 'right' else -0.9)) / 10.0)) / 0.42

    pts = []
    for y in range(0, H, 2):
        hp = height_fn(y)
        sp = max(3.0, hp * 0.75)                            # cycle 7: looser, calmer stands
        x = -r.random() * sp
        while x < W:
            x += sp * (0.7 + r.random() * 0.6)
            xi, yi = int(x), int(y + r.random() * 2)
            if not 0 <= xi < W - 1 or yi >= H or yi < top[xi] + 4 or (y_max and yi > y_max):
                continue
            if side is not None and yi > wall_foot(xi, side) - 1:
                continue
            # cycle 6 (lead c5: 'even stick/dot texture'): a few big stands (low-frequency noise) packed at
            # their core and thinning to single plants at the rim, bare tussock between the stands
            dn = nd(xi / 34.0 + seed * 0.37, yi / 15.0)
            core = (dn - thresh) / 0.12 - gap(xi, yi)
            if core < 0 or r.random() > min(1.0, 0.05 + core * core):
                continue
            pts.append((xi, yi, hp * (0.6 + r.random() * 0.5 + 0.25 * min(1.0, core)), core))
    pts.sort(key=lambda p: p[1])
    # cycle 6: the stand's shaded interior (dead-leaf skirts and shade between packed crowns) under the core,
    # so a stand reads as one mass with plants on its rim, not rows of sticks; its edge follows the noise
    gs = P.ramp('gs')
    sk = P.ramp('skirt')
    nh = vnoise2(seed + 7)
    for yi in range(H):
        for xi in range(W):
            if yi < top[xi] + 7 or (side is not None and yi > wall_foot(xi, side) - 2):
                continue
            dn = nd(xi / 34.0 + seed * 0.37, yi / 15.0)
            c = (dn - thresh) / 0.12 - gap(xi, yi) + (nh(xi / 3.0, yi / 2.0) - 0.5) * 0.5
            if c > 0.3:
                # cycle 7 (lead c6: 'even stick/dot texture'): one calm dark mass, the skirts showing only
                # as broad low-frequency patches (no checker of green/brown single pixels)
                img[yi, xi] = gs[2] if nh((xi // 2) / 4.0 + 9, yi / 5.0) > 0.38 else sk[2]
    for x, y, hp, core in pts:
        if core > 0.7:
            # cycle 7: inside a stand only a sparse scatter of rosette tops shows on the dark mass (no rows
            # of trunks: those made a brick weave); full plants stand only on the stand's rim
            if r.random() < 0.45:
                w = 2 + (1 if hp > 5 and r.random() < 0.5 else 0)
                for i in range(w):
                    put(img, x + i, y - int(hp * 0.5), gs[1])
            continue
        rosette_plant(img, P, x, y, hp, r, hidden_trunk=core > 0.7)
    return len(pts)


def groves(P, img, spec, top, side, height_fn, seed):
    """Groundsel stands (ref-4): a few groves, each many plants packed into an ellipse so the crowns
    overlap into a stand; sizes by depth (height_fn(y) px), drawn back to front."""
    r = rng(seed)
    pts = []
    for gx, gy, rx, ry, n in spec:
        tries = 0
        k = 0
        while k < n and tries < n * 30:
            tries += 1
            a, d = r.random() * 2 * math.pi, r.random() ** 0.7
            x, y = int(round(gx + math.cos(a) * d * rx)), int(round(gy + math.sin(a) * d * ry))
            if not 0 <= x < W - 1 or y < top[x] + 4 or y >= H or abs(x - stream_x(y)) < 3:
                continue
            if side is not None and y > wall_foot(x, side) - 1:
                continue
            hp = height_fn(y)
            if any(abs(x - px) < max(2, hp * 0.4) and abs(y - py) < max(2, hp * 0.5) for px, py, _ in pts):
                continue
            pts.append((x, y, hp * (0.55 + r.random() * 0.8)))
            k += 1
    # (cycle 4 tried a dark ground patch under each grove: read as flat discs; removed)
    pts.sort(key=lambda p: p[1])
    for x, y, hp in pts:
        rosette_plant(img, P, x, y, hp, r)
    return len(pts)


def groundsel_dot(img, P, x, y, h, r=None):
    """A distant giant groundsel: dark skirt/trunk with a green rosette on top, never a single pixel;
    rosette width and side vary per plant, some branched (two rosettes)."""
    gs, sk = P.ramp('gs'), P.ramp('skirt')
    h = max(2, h)
    v = r.random() if r is not None else 0.5
    for j in range(h - 1):
        put(img, x, y - j, sk[2] if j or v < 0.5 else sk[1])
    put(img, x, y - h + 1, gs[1])
    put(img, x - 1 if v < 0.6 else x + 1, y - h + 1, gs[0])
    if h >= 4 and v > 0.35:
        put(img, x + (1 if v < 0.6 else -1), y - h + 1, gs[1])
    if h >= 5 and v > 0.75:                            # a branched one: a second, lower rosette
        put(img, x + 2, y - h + 3, gs[0])
        put(img, x + 1, y - h + 3, sk[2])
        put(img, x + 3, y - h + 3, gs[1])


def paint_wall(P, img, top, side, seed, night):
    """A steep moorland wall: olive tussock in 2-3 value bands down the slope, crag bands, groundsel groves.
    The wall stops at its foot, where the flat valley floor begins (left wall: left of the foot line)."""
    mo = P.ramp('moor')
    cr = P.ramp('crag')
    n1, n2 = vnoise(seed), vnoise2(seed + 1)
    for x in range(W):
        t = top[x]
        if t >= H:
            continue
        for y in range(max(0, t), H):
            if y > wall_foot(x, side):
                break
            d = y - t
            # the right wall faces the noon sun (lit), the left wall is turned away (shade); each wall in
            # three broad value zones down the slope (lit upper tussock, mid, the darker foot), ragged edges
            k = 1 if side == 'right' else 2
            z = n1(x / 7.0 + 200)
            if d < (14 if side == 'right' else 8) + z * 10:
                k -= 1
            elif d > 52 + z * 14:
                k += 1
            if d < 2:
                k = max(0, k - 1)
            k = max(0, min(3, k))
            img[y, x] = mo[k]
    # moorland bands down the wall (ref-1, ref-4): heath/scrub belts whose top edge is a row of crowns
    # (lit caps up-left), broken along the slope so they never run as full stripes; nearer = bigger crowns
    kb = 1 if side == 'right' else 2
    body, lit = mo[min(3, kb + 1)], mo[max(0, kb - 1)]
    rb = rng(seed + 3)
    nb = vnoise(seed + 5)
    for bi, off in enumerate((10, 27, 46, 70)):
        edge = np.array([top[x] + off + (nb(x / 11.0 + bi * 40) - 0.5) * 12 for x in range(W)])
        thick = np.array([3 + 9 * nb(x / 6.0 + 300 + bi * 40) ** 1.5 for x in range(W)])
        on = np.array([nb(x / 13.0 + 600 + bi * 70) > 0.42 for x in range(W)])

        def ok(xx, yy):
            return 0 <= xx < W and top[xx] + 2 < yy < H and yy < wall_foot(xx, side) - 1 and on[xx]
        for x in range(W):
            for y in range(int(edge[x] + 1), int(edge[x] + thick[x])):
                if ok(x, y):
                    img[y, x] = body
        x = -2.0
        while x < W + 2:
            xi = int(min(W - 1, max(0, x)))
            rad = 1.1 + max(0.0, edge[xi] - 40) / 130.0 * 2.2 + rb.random() * 0.6
            cy = edge[xi] + rad * 0.5
            rx, ry = rad * 1.15, rad * 0.85
            for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
                for xx in range(int(x - rx) - 1, int(x + rx) + 2):
                    if not ok(xx, yy):
                        continue
                    nx, ny = (xx + 0.5 - x) / rx, (yy + 0.5 - cy) / ry
                    if nx * nx + ny * ny <= 1:
                        img[yy, xx] = lit if (ny * 0.85 + nx * 0.5) < -0.45 and rad > 1.5 else body
            x += rad * (1.6 + rb.random() * 0.9)
    # crag bands: dark rock outcrops of varied length following the slope (ref-1 left wall)
    r = rng(seed + 7)
    for _ in range(16):
        x0 = int(r.random() * W)
        if top[x0] >= H - 20:
            continue
        y0 = top[x0] + 3 + int(r.random() * 40)
        ln = 5 + int(r.random() * 18)
        th = 2 + int(r.random() * 2)                       # cycle 5: never a 1-px ruled line
        slope = (top[min(W - 1, x0 + 10)] - top[x0]) / 10.0
        # cycle 7 (read as sticks/logs lying on the slope): shorter, thicker outcrops, a blocky lens that
        # is fullest in its middle, lit top row, a darker underside
        ln = max(4, int(ln * 0.6))
        th += 1
        for i in range(ln):
            xx = x0 + i
            if not 0 <= xx < W:
                continue
            yy = int(round(y0 + i * slope * 0.6))
            tt = max(2, int(round(th * math.sin(math.pi * (i // 2 * 2 + 1) / (ln + 1)) ** 0.5)))
            for j in range(tt):
                if yy + j > top[xx] + 1 and yy + j < H and yy + j < wall_foot(xx, side) - 2:
                    img[yy + j, xx] = cr[0] if j == 0 else cr[1]
    return n2


def wall_foot(x, side):
    """Where a wall meets the flat floor: the left wall's foot runs from the valley head down to the left
    frame edge, the right wall's down to the right edge."""
    if side == 'left':
        return FLOOR_Y + max(0, 112 - x) * 0.55
    return FLOOR_Y + max(0, x - 196) * 0.42


def wall_groundsels(P, img, top, seed, y_lo, y_hi, density, scale_fn, side=None):
    """Groundsel groves: dozens of plants clustered around grove centres (ref-2, ref-4), sizes by depth;
    open tussock between the groves."""
    r = rng(seed)
    pts = []
    groves = [(int(r.random() * W), y_lo + r.random() * (y_hi - y_lo), 8 + r.random() * 26)
              for _ in range(max(3, int(density) // 14))]
    for _ in range(int(density) * 3):
        if len(pts) >= density:
            break
        gx, gy, gr = groves[int(r.random() * len(groves))]
        x = int(gx + (r.random() - 0.5) * 2 * gr * 1.6)
        y = int(gy + (r.random() - 0.5) * 2 * gr * 0.6)
        if not 0 <= x < W or y < top[x] + 3 or y >= y_hi or y >= H:
            continue
        if side is not None and y > wall_foot(x, side) - 1:
            continue
        if any(abs(x - px) < 3 and abs(y - py) < 3 for px, py in pts):
            continue
        pts.append((x, y))
    pts.sort(key=lambda p: p[1])
    for x, y in pts:
        groundsel_dot(img, P, x, y, int(round(scale_fn(y) * (0.7 + r.random() * 0.6))), r)


# ---------------------------------------------------------------- floor
def stream_x(y):
    t = (y - FLOOR_Y) / (H - FLOOR_Y)
    return 168 + 40 * t + 14 * math.sin(t * 7.0) + 30 * t * t


def paint_floor(P, img):
    mo = P.ramp('moor')
    sc = P.ramp('scree')
    wa = P.ramp('water')
    n = vnoise(41)
    n2 = vnoise2(42)
    fl = np.full((H, W), -1, dtype=np.int16)
    for y in range(FLOOR_Y - 4, H):
        for x in range(W):
            d = (y - FLOOR_Y) / (H - FLOOR_Y)
            # tussock and bog patches (2-D noise, stretched flat by perspective), darker toward the viewer
            yq = y // 2 * 2 if d < 0.35 else y              # cycle 6: far rows in 2-row steps (no 1-row stripes)
            v = n2(x / 9.0, yq / (3.0 + d * 5)) * 0.7 + n2(x / 22.0 + 50, yq / (5.0 + d * 9)) * 0.5 + d * 0.3 - 0.1
            k = 0 if v < 0.3 else 1 if v < 0.8 else 2
            fl[y, x] = mo[k]
    # gravel bars along the stream banks (ref-4): elongated with the channel, never round blobs
    for y in range(FLOOR_Y, H):
        cx = stream_x(y)
        d = (y - FLOOR_Y) / (H - FLOOR_Y)
        w = 3 + (y - FLOOR_Y) * 0.2
        for x in range(int(cx - w * 1.6), int(cx + w * 1.6) + 1):
            side = 1 if x > cx else -1
            if 0 <= x < W and n(y / (3.0 + d * 6) + (40 if side > 0 else 0)) > 0.64 and \
                    abs(x - cx) < w * (0.5 + n(y / 4.0 + 90) * 0.7):
                fl[y, x] = sc[0] if abs(x - cx) < w * 0.7 else sc[1]
    # tussock texture (Festuca / Carex, ref-2 floor): mounds sized by depth, lit tops up-left, a dark
    # shadow foot; denser and bigger toward the viewer, in patches (2-D noise), each tuft its own width
    rt = rng(44)
    nt = vnoise2(45)
    tufts = []
    for y in range(FLOOR_Y + 10, H + 2, 3):
        s = scale_at(y)
        tw = 0.5 * s
        if tw < 2.5:
            continue
        x = rt.random() * tw * 3
        while x < W:
            x += tw * (1.7 + rt.random() * 2.2)
            xi = int(x)
            if 0 <= xi < W and nt(xi / 10.0, y / 4.0) > 0.34 and abs(xi - stream_x(y)) > tw + 3:
                tufts.append((xi, y + int(rt.random() * 3), tw * (0.7 + rt.random() * 0.7)))
    for xi, y, tw in tufts:
        # a grass tuft: a low mound with an uneven spiky top (each 2-px column its own height), lit left half
        w = max(3, int(round(tw)))
        h = max(2, int(round(tw * 0.7)))
        nq = rng(xi * 131 + y)
        for i in range(w):
            u = (i + 0.5) / w
            q = nq.random() if i % 2 == 0 else q
            hh = max(1, int(round(h * (0.35 + 0.65 * math.sin(math.pi * u)) * (0.7 + 0.5 * q))))
            for j in range(hh):
                yy = y - j
                if 0 <= xi + i < W and 0 <= yy < H:
                    c = mo[0] if (j >= hh - 2 and u < 0.5) else (mo[3] if (j == 0 and u > 0.5) else mo[2])
                    fl[yy, xi + i] = c
    # the stream: 1 px far, widening toward the viewer, a lit edge on the far bank
    for y in range(FLOOR_Y + 2, H):
        cx = stream_x(y)
        w = 1 + (y - FLOOR_Y) / (H - FLOOR_Y) * 5
        for x in range(int(cx - w / 2), int(cx + w / 2) + 1):
            if 0 <= x < W:
                fl[y, x] = wa[0] if x < cx else wa[1]
        # cycle 7 (auditor c6): a few riffle stones breaking the near channel
        if y in (172, 173, 186, 187, 198, 199):
            sx = int(cx + (1 if y < 180 else -2))
            for x in (sx, sx + 1):
                if 0 <= x < W:
                    fl[y, x] = sc[1] if y % 2 == 0 else sc[2]
    return fl


def big_groundsel(img, P, x, yb, h_m, r):
    """Dendrosenecio keniodendron (ref-5), cycle 7 (lead c6: 'flat-topped acacias'): a fat column wrapped in
    a shaggy brown dead-leaf skirt, unbranched or a candelabra of 2-3 UPRIGHT parallel stems from a low fork,
    each stem ending in a tall upright cabbage rosette (a cup of spiky leaves, wider than its stem, lit on
    the left, dark heart, a pale dead-leaf collar under it).  No arms spread sideways, no flat canopy."""
    s = scale_at(yb)
    hp = max(6.0, h_m * s)
    gs, sk = P.ramp('gs'), P.ramp('skirt')
    nsk = vnoise2(int(x * 7 + yb) % 997 + 3)
    nst = 1 if (hp < 22 or r.random() < 0.4) else (2 if r.random() < 0.6 else 3)
    cw = max(3, int(round(hp * (0.24 if nst == 1 else 0.2))))          # main column width
    bw = max(3, int(round(cw * 0.85))) if nst > 1 else cw                # stem width: skirted, never twigs
    rw = max(5, int(round(bw * 2.3 + 1)))                                # rosette width (top), ref-5: big
    if rw % 2 == 0:
        rw += 1
    rh = max(3, int(round(rw * 0.78)))                                   # rosette height
    top_y = yb - hp + rh                                                 # where rosettes sit
    fork = int(round(yb - (hp - rh) * (0.25 + r.random() * 0.12))) if nst > 1 else int(top_y)
    lean = (r.random() - 0.5) * 0.12

    def skirt_px(xx, y, j, w, dark=False):
        # shaggy skirt: lit left third, shade right third, hanging dead leaves as 2-px-wide dark streaks
        u = j / max(1, w - 1)
        c = sk[0] if u < 0.3 else (sk[2] if u > 0.72 else sk[1])
        if 0.15 < u < 0.85 and nsk((xx // 2) * 0.9 + 40, y / 3.0) > 0.66:
            c = sk[2] if c != sk[2] else sk[1]
        if dark and c == sk[0]:
            c = sk[1]
        put(img, xx, y, c)

    def column(cx, y0, y1, w, ragged=True):
        for y in range(int(y0), int(y1) + 1):
            dx = int(round((yb - y) * lean))
            rag = 1 if (ragged and w >= 3 and nsk(cx * 0.3 + 7, y / 2.0) > 0.7) else 0   # loose leaf ends
            x0 = int(round(cx - w / 2.0)) + dx - rag
            for j in range(w + rag):
                skirt_px(x0 + j, y, j, w + rag)

    # main column from the foot to the fork; a slight widening at the foot
    column(x, fork, yb, cw)
    for j in range(-1, cw + 1):
        put(img, int(round(x - cw / 2.0)) + j, yb, sk[2])
    tips = []
    if nst == 1:
        tips.append((x + (yb - top_y) * lean, top_y))
    else:
        gap = rw * 1.0
        offs = [-gap / 2, gap / 2] if nst == 2 else [-gap, 0.0, gap]
        for k, o in enumerate(offs):
            ty = top_y + (r.random() * 0.12 * hp if o != 0 else -1)          # stems end at different heights
            sx = x + o
            # stem leaves the fork steeply, then rises straight (candelabra, ref-5)
            bend = max(fork - max(2, abs(o) * 2.0), ty + 2)   # never climb past the stem's own rosette
            steps = int(fork - bend) + 1
            for i in range(steps):
                u = i / max(1, steps - 1)
                cx = x + o * u
                column(cx, fork - i - 1, fork - i + 1, bw, ragged=False)   # c7: thick arm, no twig
            column(sx, ty, bend, bw)
            tips.append((sx + (yb - ty) * lean, ty))
    for tx, ty in sorted(tips, key=lambda t: t[1]):
        cx = int(round(tx))
        half = rw // 2
        # a pale dead-leaf collar right under the rosette (only a little wider than the stem)
        for j in range(-(bw // 2 + 1), bw - bw // 2 + 1):
            put(img, cx + j, int(ty) + 1, sk[0] if j < 0 else sk[1])
        # rosette: an upright cup, narrow at its base and widest near the top, the crown domed (middle
        # leaves stand tallest), spiky 2-px leaf tips
        for row in range(rh):
            y = int(ty) - row
            v = row / max(1, rh - 1)                                   # 0 bottom .. 1 top
            hw = (bw / 2.0 + 0.5) + (half - bw / 2.0 - 0.5) * min(1.0, v / 0.7) ** 0.8
            for xx in range(cx - half, cx + half + 1):
                d = xx - cx
                if abs(d) > hw:
                    continue
                if row > rh - 1 - round(2.2 * (abs(d) / max(1.0, half)) ** 2) and rw >= 7:
                    continue                                        # domed crown: outer leaves lower
                leaf = ((xx - cx + half) // 2) % 2                  # 2-px leaves standing side by side
                lim = rh - 1 - round(2.2 * (abs(d) / max(1.0, half)) ** 2)
                if row >= lim - 1 and rw >= 7:
                    if (row == lim and leaf == 1) or (row == lim - 1 and leaf == 1 and abs(d) >= half - 1):
                        continue                                    # spiky rim: alternate leaf tips
                u = (d + half) / (2.0 * half)
                if rw >= 13 and nsk((xx // 2) * 1.7 + 90, row / 2.5) < 0.3:
                    leaf = 1 - leaf                                   # big rosettes: leaves overlap unevenly
                if abs(d) <= max(0, bw // 2 - 1) and row < rh * 0.4:
                    k = 2                                             # the dark heart of the cup
                elif u < 0.42:
                    k = 0 if (leaf == 0 or row >= rh * 0.55) else 1   # lit leaves, mid-tone midribs between
                elif u < 0.75:
                    k = 1 if (leaf == 1 or row < rh * 0.5) else 0
                else:
                    k = 2 if (row < rh * 0.55 or leaf == 1) else 1
                put(img, xx, y, gs[k])
    return


def big_groundsel_c6(img, P, x, yb, h_m, r):
    """cycle 6 version (read as flat-topped acacias; kept for history, unused)."""
    s = scale_at(yb)
    hp = max(5.0, h_m * s)
    gs, sk = P.ramp('gs'), P.ramp('skirt')
    tw = max(2, int(round(hp * 0.2)))
    nsk = vnoise2(int(x * 7 + yb))
    arms = 1 if hp < 10 else (3 if r.random() < 0.45 else 2)          # candelabra (ref-5)
    nsec = 3 + int(r.random() * 2)                         # few broad leaves (cabbage, ref-5), not a fan
    fork = yb - hp * (0.55 + r.random() * 0.1)
    # skirt + trunk: the dead-leaf skirt hangs widest right under the rosette and narrows to the foot
    for y in range(int(fork), yb + 1):
        f = (y - fork) / max(1, yb - fork)
        w = tw + int(round((1 - f) * hp * 0.12))
        for j in range(w):
            xx = x - w // 2 + j
            c = sk[0] if j == 0 else (sk[2] if j == w - 1 else sk[1])
            if 0 < j < w - 1 and nsk(xx / 1.5 + 40, y / 4.0) > 0.6:
                c = sk[2]                                    # hanging dead leaves: ragged dark streaks
            put(img, xx, y, c)
    tips = []
    if arms == 1:
        tips.append((x, fork))
    else:
        for a in range(arms):
            ang = (a - (arms - 1) / 2) * 1.05 + (r.random() - 0.5) * 0.35
            ln = hp * (0.34 + r.random() * 0.16) * (0.8 if a == (arms - 1) / 2 else 1.0)
            tx, ty = x + math.sin(ang) * ln, fork - math.cos(ang) * ln * 0.75 - ln * 0.25
            steps = int(ln) + 1
            for i in range(steps):
                u = i / steps
                # arms curve upward (candelabra): out first, then up
                ax_ = x + (tx - x) * min(1.0, u * 1.6)
                ay_ = fork + (ty - fork) * u
                put(img, int(round(ax_)), int(round(ay_)), sk[1])
                put(img, int(round(ax_)) + 1, int(round(ay_)), sk[2])
                if u > 0.5:                                  # a short dead-leaf collar under each rosette
                    put(img, int(round(ax_)) - 1, int(round(ay_)), sk[0])
            tips.append((tx, ty))
    for tx, ty in tips:
        rr = max(2.5, hp * (0.15 if arms > 2 else 0.18 if arms > 1 else 0.3))
        # rosette: an upright cabbage of leaves (ref-5), a tall dome with leaf notches on the rim
        for y in range(int(ty - rr * 1.15), int(ty + rr * 0.35) + 1):
            for xx in range(int(tx - rr) - 1, int(tx + rr) + 2):
                nx, ny = (xx + 0.5 - tx) / rr, (y + 0.5 - ty) / (rr * 1.15)
                if nx * nx + ny * ny > 1 or ny > 0.3:
                    continue
                ang = math.atan2(ny, nx)
                if nx * nx + ny * ny > 0.82 and (int((ang + 4) * 5) % 2 == 0) and rr > 3:
                    continue                                  # leaf tips: a toothed rim, not a ball
                # radiating leaves: alternate lit / mid by angle sector, the upper half brighter
                sector = int((ang + math.pi) / (math.pi / nsec))
                k = (0 if sector % 2 == 0 else 1) if ny < 0 else 1
                if rr <= 3:
                    k = 0 if ny < -0.2 else 1
                if abs(nx) < 0.22 and ny > -0.25:
                    k = 2                                     # the dark heart of the rosette
                put(img, xx, y, gs[k])


def lobelia(img, P, x, yb, h_m):
    """Lobelia telekii: a blunt furry grey-green column, widest in its middle, round top."""
    # c8 (lead c7: 'grey-green posts'): a TAPERING furry spike, fullest in its lower third and narrowing to a
    # blunt pale tip; two tones (lit left / shaded right, the upper third paler and hairy), a ragged bract
    # outline (each 2-row band juts 1 px on alternate sides), never under 3 px wide except the 2-px tip,
    # standing in a low spiky leaf rosette.
    s = scale_at(yb)
    hp = max(6, int(round(h_m * s)))
    lb, sv = P.ramp('lob'), P.ramp('silver')
    wmax = max(4.0, hp * 0.3)
    rr = rng(int(x * 17 + yb * 5))
    flip = rr.random() < 0.5
    for j in range(hp):
        u = j / hp
        if u < 0.3:
            w = wmax * (0.82 + 0.18 * u / 0.3)
        else:
            w = wmax * (1.0 - 0.62 * ((u - 0.3) / 0.7) ** 1.3)
        w = max(3, int(round(w)))
        if j >= hp - 2:
            w = 2                                           # the blunt tip
        elif j >= hp - 4 and w > 3:
            w = 3                                           # c8: narrow smoothly into the tip (no 'head' neck)
        band = (j // 2 + (1 if flip else 0)) % 2
        furry = hp >= 10
        jut_l = 1 if (furry and band == 0 and 0.1 < u < 0.8 and w >= 3) else 0
        jut_r = 1 if (furry and band == 1 and 0.1 < u < 0.8 and w >= 4) else 0
        x0 = x - w // 2 - jut_l
        ww = w + jut_l + jut_r
        upper = u > 0.62
        for i in range(ww):
            lit = (i + 0.5) < ww * 0.5
            if j == hp - 1:
                c = sv[0] if lit else lb[0]                 # lighter tip
            elif j == hp - 2 or upper:
                c = lb[0] if lit else lb[1]                 # pale hairy upper spike
            else:
                c = lb[1] if lit else lb[2]
            put(img, x0 + i, yb - j, c)
    # the low leaf rosette at the foot: a spiky dark collar a little wider than the spike
    rw = int(wmax) + 4
    for i in range(rw):
        xx = x - rw // 2 + i
        put(img, xx, yb, lb[2])
        if i % 2 == 0 and 0 < i < rw - 1 and hp >= 10:
            put(img, xx, yb - 1, lb[2] if i > rw // 2 else lb[1])


def silver_bush(img, P, x, yb, w_m):
    """Helichrysum (silver everlasting, ref-1): a low, twiggy, silvery-GREEN shrub with a ragged top of
    upright shoots (2-px tufts, each its own height), darker green-grey inside and at the foot; wider than
    tall.  Never a smooth pale dome (that reads as a stone)."""
    s = scale_at(yb)
    sv = P.ramp('silver')
    rr = rng(int(x * 31 + yb))
    wp = max(5, int(round(w_m * s * 2.2)))
    hp = max(2.5, wp * (0.34 + rr.random() * 0.1))       # cycle 5: rounder bushes, not flat pale stones
    if wp < 14:
        hp = max(2.6, wp * 0.48)                           # c7: small far bushes are round tufts, never flat dashes
        wp = min(wp, 8)
    nb = vnoise(int(rr.random() * 9999))
    x0 = x - wp // 2
    for i in range(wp):
        u = (i + 0.5) / wp
        # cycle 6 (lead: 'pale stepped blocks'): a rounded twiggy dome, each column its own height from a
        # smooth noise (no 2-px steps), lit upper-left, shaded right third and foot, dark twig gaps inside
        h = hp * math.sin(math.pi * u) ** (0.3 if wp < 12 else 0.6) * (0.72 + 0.45 * nb(i * 0.8 + 3))
        h = max(1, int(round(h)))
        for j in range(h):
            if j == h - 1:
                c = sv[0] if (u < 0.6 and wp >= 9) else sv[1]   # sunlit tips (c7: small far tufts stay mid-tone)
            elif j == 0 or u > 0.7:
                c = sv[2]                                  # shade at the foot and on the right
            else:
                c = sv[1] if (nb(i * 1.3 + j * 0.9 + 50) > 0.34) else sv[2]
            put(img, x0 + i, yb - j, c)
    return
    for i in range(wp):
        q = i // 2 if wp > 5 else i
        u = (i + 0.5) / wp
        h = hp * math.sin(math.pi * u) ** 0.3 * (0.5 + 0.9 * nb(q * 1.4 + 3))
        h = max(1, int(round(h)))
        for j in range(h):
            if j == h - 1:
                c = sv[0]                                  # sunlit shoot tips
            elif j == 0:
                c = sv[2]                                  # shade at the foot
            else:
                c = sv[1] if (nb(q * 1.7 + j * 0.6 + 50) > 0.38) else sv[2]
            put(img, x0 + i, yb - j, c)


def silver_bush_old(img, P, x, yb, w_m):
    """Helichrysum (silver everlasting, ref-1): a low mound of 2-3 silvery lumps, lit on top."""
    s = scale_at(yb)
    sv = P.ramp('silver')
    rr = rng(int(x * 31 + yb))
    base = max(1.5, w_m * s * 0.7)
    for i in range(2 + (1 if base > 3 else 0)):
        cx = x + (i - 1) * base * 0.8 + (rr.random() - 0.5) * base * 0.4
        rx = base * (0.6 + rr.random() * 0.4)
        ry = max(1.5, rx * 0.95)
        cy = yb - ry * 0.75
        for y in range(int(cy - ry) - 1, yb + 1):
            for xx in range(int(cx - rx) - 1, int(cx + rx) + 2):
                nx, ny = (xx + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if nx * nx + ny * ny <= 1:
                    if ny < -0.6 and abs(nx) > 0.25 and rx > 2:
                        continue                          # a rounded, slightly lumpy top
                    c = sv[0] if ny < -0.15 else sv[1]
                    if ny > 0.4:
                        c = P('lob', 2)                   # grey-green shade under the mound
                    put(img, xx, y, c)


def boulder(img, P, x, yb, w_m, kind='tall', seed=1):
    """cycle 4 (ref-1): moraine boulders, each its own lumpy outline (noise radius), half sunk with a flat
    foot and a 2-row contact shadow wider than the stone; 'tall' = the big lichen-blotched block of ref-1,
    'slab' = a low angular slab.  Lit up-left, shade lower right, lichen in 2-D noise patches."""
    s = scale_at(yb)
    rk = P.ramp('rock')
    cr = P.ramp('crag')
    mo = P.ramp('moor')
    nr = vnoise(seed * 7 + 3)
    nl = vnoise2(seed * 7 + 5)
    rx = max(2.5, w_m * s * 0.5)
    ry = rx * (0.95 if kind == 'tall' else 0.5)
    cy = yb - ry * 0.75
    # contact shadow first: 2 rows tucked under the stone's lower-right (the sun is up-left), so only a
    # sliver shows beside the foot, never a ruled bar
    for j in range(2):
        for xx in range(int(x - rx * 0.2), int(x + rx * 1.15) - j + 1):
            put(img, xx, yb - j, mo[3])
    for y in range(int(cy - ry) - 2, yb + 1):
        for xx in range(int(x - rx) - 2, int(x + rx) + 3):
            dx, dy = xx + 0.5 - x, y + 0.5 - cy
            a = math.atan2(dy, dx)
            rad = 1.0 + (nr(a * 1.6 + 10) - 0.5) * 0.35                # lumpy outline
            if kind == 'slab':
                rad *= 1.0 + 0.25 * max(0.0, -math.sin(a)) * (1 if dx < 0 else 0.4)   # a tilted top
            nx, ny = dx / (rx * rad), dy / (ry * rad)
            if nx * nx + ny * ny > 1:
                continue
            lv = nx * 0.55 + ny * 0.85
            k = 1 if lv < -0.3 else 2 if lv < 0.4 else 3
            if k <= 2 and rx > 4 and nl(xx / 3.0, y / 3.0) > 0.68:
                k = 0 if k == 1 else 1                              # pale/orange lichen blotches (ref-1)
            if k == 3 and rx > 4 and nl(xx / 2.5 + 30, y / 2.5) > 0.72:
                put(img, xx, y, cr[1])
                continue
            put(img, xx, y, rk[k])


def shiptons_camp(img, P, night, lights):
    """Shipton's Camp at the valley head: one-storey bunkhouse (~22 m long, 4.5 m to the ridge) with a green
    iron roof, two outbuildings, dome tents around it (ref-6); sizes at the valley head's scale."""
    yb = FLOOR_Y + 1
    s = scale_at(yb)
    w, h = int(round(22 * s)), 2
    x0 = 136                                               # cycle 7: left of the stream (it no longer starts at a door)
    pixlib.house(img, x0, yb, w, h, P, roof='hip', roof_ramp='roof', night=night, lights=lights,
                 r=rng(5), win_p=0.9)
    pixlib.house(img, x0 + w + 3, yb + 1, 4, 2, P, roof='hip', roof_ramp='roof',
                 night=night, lights=lights, r=rng(6), win_p=0.5)
    for tx, c in ((x0 - 6, 0), (x0 - 3, 1), (x0 + w + 10, 0)):
        put(img, tx, yb + 1, P('tent', c))
        put(img, tx + 1, yb + 1, P('tent', c))
        put(img, tx, yb, P('tent', c))
        if night:
            put(img, tx + 1, yb + 1, P('lamp'))


# ---------------------------------------------------------------- scene
class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = pixlib.Palette(PAL[tod], keep_apart=[{'rock', 'moor'}, {'ice', 'cloud'}])
        img = np.zeros((H, W), dtype=np.int16)
        pixlib.paint_sky(P, img, 110, calm=110)   # cycle 5: hard bands all the way down (no dither patch)
        if night:
            r = rng(5)
            for _ in range(110):
                x, y = int(r.random() * W), int(r.random() ** 1.3 * 110)
                if y < SKY_P[x] - 2 and y < LEFT[x] - 2 and y < RIGHT[x] - 2:
                    img[y, x] = P('star') if r.random() < 0.35 else P('sky', 5)
            cx, cy, rad = 270.5, 16.5, 4.8                  # moon over the right wall, clear of the title corner
            mm_ = set()
            for y in range(int(cy - rad) - 1, int(cy + rad) + 2):
                for x in range(int(cx - rad) - 1, int(cx + rad) + 2):
                    # cycle 7 (auditor c6: the same crescent in every scene): a waxing gibbous moon here
                    dx_, dy_ = x + .5 - cx, y + .5 - cy
                    if math.hypot(dx_, dy_) <= rad and dx_ >= -0.5 * math.sqrt(max(0.0, rad * rad - dy_ * dy_)):
                        mm_.add((x, y))
            for x, y in mm_:
                if sum((x + a, y + b) in mm_ for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 2:
                    img[y, x] = P('moon')                   # no 1-px nubs on the rim
        paint_peaks(P, img, night)
        yy = np.arange(H)[:, None]
        pixlib.despeckle(img, mask=(yy >= SKY_P[None, :]) & (yy < 118))   # lone pixels on the rock walls
        # torn mist drifting across the foot of the towers (ref-5): a ragged flat-shaded band, hard edges
        # cycle 4: the set's cell cumulus (cloud_sprite) instead of an outlined pill: a mass hanging in the
        # Point John gap and a smaller one on Point Dutton's flank, partly hiding the rock (ref-4, ref-5)
        # cycle 5 (ref-5): torn grey mist drifting across the towers' foot and through the Point John gap:
        # long, thin, flat-based wisps that taper and tear (no round puffs, no cell cumulus)
        cl = P.ramp('cloud')
        # cycle 6 (lead c5: 'level bars'): each wisp lies along a tilted axis (clinging to the slope it
        # drifts over), its top a few rounded lobes of different size, its underside ragged 1-3 rows, and it
        # thins into a 2-row tail at each end; three wisps at three heights
        for x0, x1, yc, th, slope, sd in ():     # cycle 7: wisps replaced by rising mist masses (below)
            rl = rng(400 + sd)
            lobes = []
            lx = x0 + 5 + rl.random() * 3
            while lx < x1 - 5:
                lobes.append((lx, 5 + rl.random() * 5, 0.35 + rl.random() * 0.65))
                lx += 5 + rl.random() * 6
            nb_ = vnoise(310 + sd)
            for x in range(x0, x1):
                q = x // 2 * 2
                u = (q - x0) / float(x1 - x0)
                # one spindle per wisp, fullest a third of the way along, tapering into tails; a few
                # broad lobes ride on its top
                body = (u / 0.28) ** 0.7 if u < 0.28 else ((1 - u) / 0.72) ** 1.2   # blunt head, long trailing tail
                body = max(0.0, min(1.0, body))
                if u > 0.55 and vnoise(330 + sd)(q / 5.0) < 0.25:
                    continue                                # the tail tears
                env = 0.0
                for lc, lw, lh in lobes:
                    t = (q - lc) / lw
                    if abs(t) < 1:
                        env = max(env, lh * math.cos(t * math.pi / 2) ** 2)
                env = body * (0.3 + 0.7 * env)
                if env < 0.12:
                    continue
                axis = yc + slope * (q - x0)
                top = int(round(axis - th * env))
                bot = int(round(axis + 0.5 + env * (0.5 + 3.0 * nb_(q / 2.5))))
                if bot - top < 1:
                    bot = top + 1
                for y in range(top, bot + 1):
                    if y < SKY_P[x] + 1:
                        continue
                    k = 1 if (y <= top and env > 0.5) else 2       # grey, lit only along the lobe crowns
                    if bot - top >= 3 and y >= bot - (1 if env < 0.6 else 2):
                        k = 3                               # a shaded underside gives the wisp volume
                    img[y, x] = cl[min(len(cl) - 1, k + (1 if night else 0))]
        # cycle 7 (lead c6: 'mist bars on the face still flat'): mist rising out of the valley head and
        # wrapping the towers' foot (ref-5): separate heaped masses of different heights whose feet sink
        # behind the floor and the walls (no underside ever shows), gaps where the scree and the Point John
        # couloir show through
        from pixlib.features import cloud_masses, paint_masses
        cl_ = [P('cloud', i) for i in range(4)]
        nt, nv = vnoise(733), vnoise2(737)
        rl = rng(739)
        lobes = []
        lx = 80.0
        while lx < 270:                                     # a heaped bank of merged rounded lobes
            lw = 7 + rl.random() * 9
            lobes.append((lx, lw, 7 + rl.random() * 10))
            lx += lw * (0.9 + rl.random() * 0.6)
        lobes += [(181, 6, 22), (243, 7, 19), (141, 6, 17)]  # mist climbing the gullies higher (ref-5)
        # cycle 7 decision: every mist on the face tried (wisps, cumulus masses, a low bank, a lobed bank) read
        # as bars, puffs or a jagged ice bank at this size; ref-2/ref-3 (Shipton's Camp, the scene's own
        # view) show the towers clear, so the face is left clear (a clean wallpaper)
        for x in ():
            q = x // 2 * 2
            h = 0.0
            for gx, gw, gh in lobes:
                t = (q + 1 - gx) / float(gw)
                if abs(t) < 1:
                    h = max(h, gh * math.cos(t * math.pi / 2) ** 0.8)
            top = int(round(FLOOR_Y - 1 - h))
            for y in range(top, FLOOR_Y + 3):
                if y < SKY_P[x] + 1:
                    continue
                d = y - top
                if d < 2:
                    c = 1                                   # lit crown along each lobe
                elif nv(q / 6.0, y / 3.0) < 0.32 and d > 3:
                    c = 3                                   # shaded folds between the lobes
                else:
                    c = 2
                img[y, x] = cl_[min(3, c + (1 if night else 0))]
        fl = paint_floor(P, img)
        if night:
            # cycle 7 (auditor c6: walls and floor one value at night): the open floor catches the moonlight,
            # one ramp step lighter than the walls' tussock
            mo_ = [P('moor', i) for i in range(4)]
            for i in (1, 2, 3):
                fl[fl == mo_[i]] = mo_[i - 1]
        pixlib.stamp(img, fl)
        self.lights = []
        shiptons_camp(img, P, night, self.lights)
        # far floor groundsel stands at the valley head and in the middle distance (sized by scale_at)
        self.n_plants = groves(P, img, [(124, 141, 20, 5, 9), (206, 136, 15, 4, 6), (252, 152, 18, 5, 7)],
                               np.full(W, FLOOR_Y - 4), None, lambda y: 5.0 * scale_at(y) + 1, 61)
        # the walls (in front of the floor at their feet): a dense stand along each wall's foot, a smaller
        # grove higher up, a few loose plants between (ref-4)
        paint_wall(P, img, RIGHT, 'right', 71, night)
        self.n_plants += dense_groves(P, img, RIGHT, 'right', lambda y: 2.6 + max(0, y - 60) / 100.0 * 4.6, 72,
                                      thresh=0.63)
        paint_wall(P, img, LEFT, 'left', 81, night)
        self.n_plants += dense_groves(P, img, LEFT, 'left', lambda y: 2.6 + max(0, y - 60) / 100.0 * 4.6, 82,
                                      thresh=0.61)
        # near floor: boulders, silver bushes, lobelias, groundsels by depth
        r = rng(77)
        items = [('boulder', 96, 168, 4.5), ('silver', 120, 176, 1.5), ('silver', 60, 186, 0.5),
                 ('silver', 230, 172, 1.1), ('lob', 214, 166, 2.2), ('lob', 140, 160, 1.6),
                 ('gs', 262, 160, 4.5), ('gs', 286, 170, 3.5), ('gs', 210, 151, 4.0), ('gs', 132, 146, 3.2),
                 ('gs', 230, 140, 4.5), ('gs', 30, 196, 4.0), ('lob', 300, 202, 2.4), ('gs', 316, 204, 5.0),
                 ('silver', 176, 196, 0.6), ('boulder', 258, 199, 2.6), ('gs', 70, 152, 3.0)]
        rs = rng(78)
        spots = [(x, y) for _, x, y, _ in items]
        while len(items) < 30:
            y = int(146 + rs.random() ** 0.8 * 56)
            x = int(rs.random() * W)
            if abs(x - stream_x(y)) < 4 + (y - FLOOR_Y) * 0.1:
                continue
            if any(abs(x - sx) < 4 + scale_at(y) * 1.5 and abs(y - sy) < 4 for sx, sy in spots):
                continue
            if y < wall_foot(x, 'left') - 2 or y < wall_foot(x, 'right') - 2:
                continue                                   # on a wall's foot, not the floor
            spots.append((x, y))
            k = rs.random()
            items.append(('silver', x, y, 0.35 + rs.random() ** 2 * 1.3) if k < 0.45 else
                         ('lob', x, y, 1.2 + rs.random() * 1.3) if k < 0.7 else
                         ('gs', x, y, 2.0 + rs.random() * 2.5))
        items.sort(key=lambda it: it[2])
        for kind, x, y, m in items:
            if kind == 'gs':
                big_groundsel(img, P, x, y, m, r)
            elif kind == 'lob':
                lobelia(img, P, x, y, m)
            elif kind == 'silver':
                # cycle 7 (lead c6: 'pale mounds in a row'): each Helichrysum is a loose clump of 1-3 bushes
                # of different size, some sunk behind the tussock, so the bushes never repeat one mound
                rc = rng(int(x * 13 + y * 7))
                nb = 1 + int(rc.random() * 2.6)
                parts = [(x, y, m)]
                for _ in range(nb - 1):
                    dx = (rc.random() - 0.5) * 2.0 * max(3, m * scale_at(y) * 1.6)
                    parts.append((int(x + dx), y - 1 - int(rc.random() * 2), m * (0.35 + rc.random() * 0.4)))
                for px_, py_, pm in sorted(parts, key=lambda p: p[1]):
                    silver_bush(img, P, px_, py_, pm)
            else:
                boulder(img, P, x, y, m, 'tall' if m > 3 else 'slab', seed=x)
        self.img = img

    def frame(self, fi=0):
        return self.img


def main():
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else '.'
    os.makedirs(out, exist_ok=True)
    stats = {}
    for tod, hour in (('day', '12.00'), ('night', '21.00')):
        sc = Scene(tod)
        f0 = sc.frame(0)
        pixlib.save_still(sc.P, f0, out, PEAK, hour)
        stats[tod] = dict(palette_entries=len(sc.P.cols), colours_in_frame=int(len(np.unique(f0))))
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(stats)
    if '--export' in sys.argv:
        # app layer folder (summit-pixel-layers/1): a still scene, one frame per set, recomposed and checked
        from pixlib.export import export_scene
        exp = sys.argv[sys.argv.index('--export') + 1]
        res = export_scene(lambda tod: Scene(tod), {'noon': 'day', 'night': 'night'}, exp, 1)
        print('export differing pixels', res)


if __name__ == '__main__':
    main()
