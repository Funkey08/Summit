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
        rock=['#c09a74', '#8c7466', '#665a5c', '#4a4249', '#332d35'],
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
        rock=['#4a4e6e', '#3a3d5a', '#2d3049', '#22253a', '#181a2a'],
        ice=['#b9c6e4', '#8c9cc4', '#66759f'],
        scree=['#3e4258', '#32364b', '#282b3d'],
        moor=['#2e3433', '#262b2b', '#1e2323', '#171b1b'],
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
PEAKS = [(60, 104), (84, 92), (100, 80), (110, 68), (116, 61), (119, 60), (123, 63), (130, 72),   # Lenana
         (138, 82), (144, 80), (149, 71), (152, 65), (155, 69), (158, 73),                       # saddle, Point John
         (161, 60), (164, 48), (167, 40), (171, 36), (174, 35), (176, 38), (178, 43),            # Nelion
         (180, 45), (182, 40), (184, 34), (187, 31), (190, 33), (193, 37),                       # Gate of Mists, Batian
         (196, 44), (199, 50), (202, 54), (206, 52), (209, 57), (214, 66), (220, 72), (225, 68),
         (228, 66), (232, 72), (240, 82), (252, 92), (270, 104), (330, 112)]                     # Point Dutton
SKY_P = profile(PEAKS, 3, 1.2)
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
    # columns: the north walls are organ pipes of rock, 3-6 px wide, each its own value and its own top
    r = rng(23)
    cols = []
    x = 56
    while x < W:
        w = 3 + int(r.random() * 4)
        cols.append((x, x + w, r.random(), int(r.random() * 12)))
        x += w
    for x0, x1, v, cut in cols:
        for x in range(x0, min(W, x1)):
            top = SKY_P[x]
            for y in range(top, base_y + 4):
                d = y - top
                k = 2 if v < 0.55 else 3                     # the shaded north faces (February)
                if x == x1 - 1 and 2 < d < 6 + cut % 5 and x1 - x0 >= 5:
                    k = min(4, k + 1)                        # a short crease under the pillar's top only
                if d > 26 + cut:
                    k = 2                                    # lower slabs, less steep, a little lighter
                # each tower's west flank catches the sky light (ref-2: warm lit cliffs, grey shade): a
                # lit plane from the summit down-left, its edge stepped like the cliffs, never a ruled line
                for sx, sy, reach in FACETS:
                    if y < sy or not (sx - reach - (y - sy) * 0.55 <= x):
                        continue
                    edge = sx - (y - sy) * 0.22 + (nz(math.floor(y / 3.0) * 0.9 + sx) - 0.5) * 4
                    if x <= edge and x >= sx - reach - (y - sy) * 0.55:
                        k = 1 if v < 0.7 else 2
                        break
                img[y, x] = rk[k]
    # back-lit rims: the sun is south of the peaks (behind them), so their skyline catches a lit edge
    # 1-2 px deep where the ridge faces left/up
    for x in range(57, W):
        t = SKY_P[x]
        if t >= base_y:
            continue
        up_left = SKY_P[x - 1] >= t
        img[t, x] = rk[1]
        if up_left and SKY_P[x - 1] > t + 1:
            for y in range(t + 1, min(SKY_P[x - 1], t + 5)):
                img[y, x] = rk[1]                           # the lit flank of a spire
    # ice: couloirs (the Diamond Couloir under the Gate of Mists, gullies on Nelion and Batian): each one
    # continuous gully of ice that tapers downward, lit on its left edge, broken at most once over a step
    for cx, y0, y1, w, lean, brk in ((181, 40, 68, 3, 0.06, 55), (170, 46, 62, 2.4, -0.12, None),
                                     (195, 46, 72, 3, 0.16, 60), (116, 64, 74, 2.4, 0.12, None)):
        for y in range(y0, y1):
            if brk is not None and brk <= y < brk + 2:
                continue                                   # the ice breaks once over a rock step
            xc = cx + (y - y0) * lean
            u = (y - y0) / (y1 - y0)
            ww = max(2, int(round(w * (1.0 - 0.45 * u))))
            for j in range(ww):
                xx = int(round(xc)) + j
                if 0 <= xx < W and y > SKY_P[xx] + 1:
                    # north faces in shade (February): the couloir ice is mostly the shaded ice tone
                    img[y, xx] = ice[0] if j == 0 else (ice[2] if j == ww - 1 and ww > 3 else ice[1])
    for x0, y, w in ():                                    # (cycle 3: lone ledge ticks read as dashes; removed)
        for i in range(w):
            if y > SKY_P[x0 + i]:
                img[y, x0 + i] = ice[0]
                if i < w - 1:
                    img[y + 1, x0 + i] = ice[2]
    # scree fans and moraine below the walls (pale, smooth, a few streaks)
    fan = profile([(60, 120), (84, 112), (100, 104), (116, 108), (130, 100), (146, 106), (160, 97), (176, 101),
                   (190, 93), (206, 99), (222, 96), (240, 104), (270, 112), (330, 118)], 9, 1.6)
    for x in range(56, W):
        for y in range(fan[x], FLOOR_Y + 8):
            if y < SKY_P[x]:
                continue
            d = y - fan[x]
            k = 0 if d < 1 else 1
            if nz(x / 5.0 + y / 14.0) > 0.8 and d > 3:
                k = 2                                    # a few streaks down the fan
            if y > FLOOR_Y - 6 and nc(x / 4.0) > 0.5:
                k = 2                                    # moraine rubble at the foot, darker
            img[y, x] = sc[k]
    # two lateral moraine crests curving down from the towers (ref-2): a lit crest row, a shaded row under it
    for x0, x1, yc, sag in ((96, 168, 112, 5.0), (186, 262, 108, 6.0)):
        for x in range(x0, x1):
            u = (x - x0) / (x1 - x0)
            y = int(round(yc + sag * (2 * u - 1) ** 2 - sag + (u if x0 > 150 else 1 - u) * 6))
            if y > SKY_P[x] + 2 and y >= fan[x] + 2 and y < FLOOR_Y + 4:
                img[y, x] = sc[0]
                img[y + 1, x] = sc[2]
                if (x - x0) % 9 < 6:
                    img[y + 2, x] = sc[2]


# ---------------------------------------------------------------- walls
def rosette_plant(img, P, x, yb, hp, r):
    """A giant groundsel seen from afar (ref-4): the crown of rosettes reads as a green blob on a short dark
    trunk/skirt.  Crown width, height, lean and branching vary per plant; trunks stay short (no sticks)."""
    gs, sk = P.ramp('gs'), P.ramp('skirt')
    hp = max(3, int(round(hp)))
    cw = max(2, int(round(hp * (0.42 + r.random() * 0.3))))
    ch = max(1, min(3, int(round(cw * (0.4 + r.random() * 0.3)))))
    trunk = max(1, min(hp - ch, int(round(hp * (0.3 + r.random() * 0.25)))))
    tw = 1 if hp < 6 else 2
    for j in range(trunk):
        for i in range(tw):
            put(img, x + i, yb - j, sk[2] if (i == tw - 1 and tw > 1) else sk[1])
    sh = int(round((r.random() - 0.5) * (cw - tw)))
    x0 = x - (cw - tw) // 2 + sh // 2
    crowns = [(x0, yb - trunk, cw, ch)]
    nb = 0 if hp < 5 else (1 if r.random() < 0.45 else 0) + (1 if hp >= 8 and r.random() < 0.3 else 0)
    sides = [1, -1] if r.random() < 0.5 else [-1, 1]
    for b in range(nb):                               # candelabra: arms with their own, smaller crowns
        side = sides[b]
        cw2 = max(2, cw - 1 - int(r.random() * 2))
        drop = min(1 + int(r.random() * 3), trunk - 2)
        if drop < 0:
            break
        bx = x0 + (cw + 1 if side > 0 else -cw2 - 1)
        crowns.append((bx, yb - trunk + drop, cw2, max(1, ch - 1)))
        ax = (x + tw) if side > 0 else (x - 1)
        while (side > 0 and ax < bx + cw2 // 2) or (side < 0 and ax > bx + cw2 // 2):
            put(img, ax, yb - trunk + drop + 1, sk[1])
            ax += side
        put(img, bx + cw2 // 2, yb - trunk + drop + 1, sk[1])
    for cx0, ybase, w, hh in crowns:
        for j in range(hh):
            y = ybase - j
            # an upright cup of rosettes: narrow at its foot, widest at the top, notched rim
            inset = 1 if (j == 0 and hh > 1 and w > 2) else 0
            for i in range(inset, w - inset):
                if hh == 1:
                    c = gs[0] if i < (w + 1) // 2 else gs[1]
                elif j == hh - 1:
                    c = gs[0] if i < w - 1 else gs[1]
                    if w > 4 and 0 < i < w - 1 and (i + x) % 3 == 0:
                        c = gs[1]                       # leaf tips: a notched, uneven rim
                elif j == 0:
                    c = gs[2]
                else:
                    c = gs[0] if i < w // 2 else gs[1]
                put(img, cx0 + i, y, c)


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
            if not 0 <= x < W - 1 or y < top[x] + 4 or y >= H:
                continue
            if side is not None and y > wall_foot(x, side) - 1:
                continue
            hp = height_fn(y)
            if any(abs(x - px) < max(2, hp * 0.45) and abs(y - py) < 2 for px, py, _ in pts):
                continue
            pts.append((x, y, hp * (0.7 + r.random() * 0.55)))
            k += 1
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
        th = 1 + int(r.random() * 3)
        slope = (top[min(W - 1, x0 + 10)] - top[x0]) / 10.0
        for i in range(ln):
            xx = x0 + i
            if not 0 <= xx < W:
                continue
            yy = int(round(y0 + i * slope * 0.6 + math.sin(i * 0.7) * 0.6))
            tt = max(1, th - (1 if i in (0, ln - 1) else 0))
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
            v = n2(x / 16.0, y / (4.5 + d * 8)) + d * 0.35
            k = 0 if v < 0.28 else 1 if v < 1.08 else 2
            fl[y, x] = mo[k]
    # gravel outwash beside the stream (ref-4): patches, not stripes
    for y in range(FLOOR_Y, H):
        cx = stream_x(y)
        d = (y - FLOOR_Y) / (H - FLOOR_Y)
        w = 3 + (y - FLOOR_Y) * 0.25
        for x in range(int(cx - w * 2.2), int(cx + w * 2.2) + 1):
            if 0 <= x < W and n2(x / 5.0 + 20, y / (1.5 + d * 5) + 20) > 0.72:
                fl[y, x] = sc[0] if n2(x / 3.0 + 40, y / 2.0) > 0.5 else sc[1]
    # the stream: 1 px far, widening toward the viewer, a lit edge on the far bank
    for y in range(FLOOR_Y + 2, H):
        cx = stream_x(y)
        w = 1 + (y - FLOOR_Y) / (H - FLOOR_Y) * 5
        for x in range(int(cx - w / 2), int(cx + w / 2) + 1):
            if 0 <= x < W:
                fl[y, x] = wa[0] if x < cx else wa[1]
    return fl


def big_groundsel(img, P, x, yb, h_m, r):
    """Dendrosenecio keniodendron (ref-5): thick trunk in a shaggy dead-leaf skirt, a few stout arms, big
    cabbage rosettes (lit upper leaves, darker centre) that are large relative to the trunk."""
    s = scale_at(yb)
    hp = max(5.0, h_m * s)
    gs, sk = P.ramp('gs'), P.ramp('skirt')
    tw = max(2, int(round(hp * 0.2)))
    arms = 1 if hp < 14 else (2 if r.random() < 0.6 else 1)
    nsec = 3 + int(r.random() * 2)                         # few broad leaves (cabbage, ref-5), not a fan
    fork = yb - hp * (0.55 + r.random() * 0.1)
    # skirt + trunk: the dead-leaf skirt hangs widest right under the rosette and narrows to the foot
    for y in range(int(fork), yb + 1):
        f = (y - fork) / max(1, yb - fork)
        w = tw + int(round((1 - f) * hp * 0.12))
        for j in range(w):
            xx = x - w // 2 + j
            c = sk[0] if j == 0 else (sk[2] if j == w - 1 else sk[1])
            if 0 < j < w - 1 and ((xx * 5 + int(y / 3)) % 4 == 0):
                c = sk[2]                                    # hanging dead leaves: vertical dark streaks
            put(img, xx, y, c)
    tips = []
    if arms == 1:
        tips.append((x, fork))
    else:
        for a in range(arms):
            ang = (a - (arms - 1) / 2) * 0.9 + (r.random() - 0.5) * 0.3
            ln = hp * (0.25 + r.random() * 0.12)
            tx, ty = x + math.sin(ang) * ln, fork - math.cos(ang) * ln * 0.8
            steps = int(ln) + 1
            for i in range(steps):
                u = i / steps
                put(img, int(round(x + (tx - x) * u)), int(round(fork + (ty - fork) * u)), sk[1])
                put(img, int(round(x + (tx - x) * u)) + 1, int(round(fork + (ty - fork) * u)), sk[2])
            tips.append((tx, ty))
    for tx, ty in tips:
        rr = max(2.5, hp * (0.28 if arms > 1 else 0.4))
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
    s = scale_at(yb)
    hp = max(4, int(round(h_m * s)))
    lb = P.ramp('lob')
    wmax = max(3.0, hp * 0.3)
    for j in range(hp):
        u = j / hp
        w = wmax * (0.6 + 0.4 * math.sin(math.pi * min(1.0, u * 1.1)))
        if u > 0.85:
            w *= (1 - u) / 0.15 * 0.8 + 0.2
        w = max(1, int(round(w)))
        for i in range(w):
            xx = x - w // 2 + i
            c = lb[0] if i == 0 else (lb[2] if i == w - 1 and w > 2 else lb[1])
            put(img, xx, yb - j, c)


def silver_bush(img, P, x, yb, w_m):
    """Helichrysum (silver everlasting, ref-1): a low, twiggy, silvery-GREEN shrub with a ragged top of
    upright shoots (2-px tufts, each its own height), darker green-grey inside and at the foot; wider than
    tall.  Never a smooth pale dome (that reads as a stone)."""
    s = scale_at(yb)
    sv = P.ramp('silver')
    rr = rng(int(x * 31 + yb))
    wp = max(5, int(round(w_m * s * 2.2)))
    hp = max(2.0, wp * (0.28 + rr.random() * 0.1))
    nb = vnoise(int(rr.random() * 9999))
    x0 = x - wp // 2
    for i in range(wp):
        q = i // 2 if wp > 5 else i
        u = (i + 0.5) / wp
        h = hp * min(1.0, math.sin(math.pi * u) * 1.9) * (0.6 + 0.6 * nb(q * 0.9 + 3))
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


def boulder(img, P, x, yb, w_m):
    s = scale_at(yb)
    rx = w_m * s * 0.5
    ry = rx * 0.8
    rk = P.ramp('rock')
    cr = P.ramp('crag')
    for y in range(int(yb - ry * 1.8), yb + 1):
        for xx in range(int(x - rx) - 1, int(x + rx) + 2):
            nx, ny = (xx + 0.5 - x) / rx, (y + 0.5 - (yb - ry * 0.85)) / ry
            if nx * nx + ny * ny <= 1:
                k = 1 if (nx * 0.6 + ny * 0.8) < -0.35 else 2 if (nx * 0.6 + ny * 0.8) < 0.35 else 3
                put(img, xx, y, rk[k])
                if k == 2 and (xx * 7 + y * 3) % 11 == 0 and rx > 6:
                    put(img, xx, y, cr[0])               # lichen-dark spots (sparse, only on big stones)


def shiptons_camp(img, P, night, lights):
    """Shipton's Camp at the valley head: one-storey bunkhouse (~22 m long, 4.5 m to the ridge) with a green
    iron roof, two outbuildings, dome tents around it (ref-6); sizes at the valley head's scale."""
    yb = FLOOR_Y + 1
    s = scale_at(yb)
    w, h = int(round(22 * s)), 2
    x0 = 150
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
        pixlib.paint_sky(P, img, 110, calm=80)
        if night:
            r = rng(5)
            for _ in range(110):
                x, y = int(r.random() * W), int(r.random() ** 1.3 * 110)
                if y < SKY_P[x] - 2 and y < LEFT[x] - 2 and y < RIGHT[x] - 2:
                    img[y, x] = P('star') if r.random() < 0.35 else P('sky', 5)
            cx, cy, rad = 270, 16, 5.2                      # moon over the right wall, clear of the title corner
            for y in range(int(cy - rad) - 1, int(cy + rad) + 2):
                for x in range(int(cx - rad) - 1, int(cx + rad) + 2):
                    if math.hypot(x + .5 - cx, y + .5 - cy) <= rad and \
                            math.hypot(x + .5 - cx - rad * 0.55, y + .5 - cy + rad * 0.2) >= rad * 0.85:
                        img[y, x] = P('moon')
        paint_peaks(P, img, night)
        yy = np.arange(H)[:, None]
        pixlib.despeckle(img, mask=(yy >= SKY_P[None, :]) & (yy < 118))   # lone pixels on the rock walls
        # torn mist drifting across the foot of the towers (ref-5): a ragged flat-shaded band, hard edges
        mist = vnoise2(91)
        cl = P.ramp('cloud')
        mm = np.zeros((H, W), bool)
        for y in range(70, 100):
            for x in range(110, 250):
                e = 1 - ((x - 182) / 70.0) ** 2 - ((y - 86) / 9.0) ** 2
                if mist(x / 8.0, y / 3.0) * 1.0 + e * 0.7 > 1.08:
                    mm[y, x] = True
        # no 1-row slivers or lone stubs: keep only mist at least 2 rows tall and 4 px long
        for _ in range(2):
            thin = mm & ~(np.roll(mm, 1, 0) | np.roll(mm, -1, 0))
            mm &= ~thin
            run = mm & np.roll(mm, 1, 1) & np.roll(mm, -1, 1)
            mm &= (run | np.roll(run, 1, 1) | np.roll(run, -1, 1))
        for y in range(70, 100):
            for x in range(110, 250):
                if mm[y, x]:
                    img[y, x] = cl[1] if not mm[y - 1, x] else (
                        cl[3] if (not mm[y + 1, x] and mm[y - 3, x]) else cl[2])   # shade row only under thick mist
        pixlib.despeckle(img, mask=mm)
        fl = paint_floor(P, img)
        pixlib.stamp(img, fl)
        self.lights = []
        shiptons_camp(img, P, night, self.lights)
        # far floor groundsel stands at the valley head and in the middle distance (sized by scale_at)
        self.n_plants = groves(P, img, [(124, 141, 20, 5, 14), (206, 136, 15, 4, 9), (252, 152, 18, 5, 10)],
                               np.full(W, FLOOR_Y - 4), None, lambda y: 5.0 * scale_at(y) + 1, 61)
        # the walls (in front of the floor at their feet): a dense stand along each wall's foot, a smaller
        # grove higher up, a few loose plants between (ref-4)
        paint_wall(P, img, RIGHT, 'right', 71, night)
        self.n_plants += groves(P, img, [(284, 150, 26, 7, 18), (238, 134, 16, 5, 9), (300, 104, 12, 9, 6),
                                         (262, 110, 30, 20, 5)],
                                RIGHT, 'right', lambda y: 2.5 + (y - 60) / 100.0 * 6, 72)
        paint_wall(P, img, LEFT, 'left', 81, night)
        self.n_plants += groves(P, img, [(28, 163, 26, 7, 18), (80, 136, 16, 5, 9), (36, 100, 14, 9, 6),
                                         (60, 120, 34, 20, 5)],
                                LEFT, 'left', lambda y: 2.5 + (y - 60) / 100.0 * 6, 82)
        # near floor: boulders, silver bushes, lobelias, groundsels by depth
        r = rng(77)
        items = [('boulder', 96, 168, 4.5), ('silver', 120, 176, 1.0), ('silver', 60, 186, 0.9),
                 ('silver', 230, 172, 0.8), ('lob', 214, 166, 2.2), ('lob', 140, 160, 1.6),
                 ('gs', 262, 160, 4.5), ('gs', 286, 170, 3.5), ('gs', 196, 150, 4.0), ('gs', 132, 146, 3.2),
                 ('gs', 230, 140, 4.5), ('gs', 30, 196, 4.0), ('lob', 300, 202, 2.4), ('gs', 316, 204, 5.0),
                 ('silver', 176, 196, 1.0), ('boulder', 252, 186, 2.0), ('gs', 70, 152, 3.0)]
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
            items.append(('silver', x, y, 0.6 + rs.random() * 0.6) if k < 0.55 else
                         ('lob', x, y, 1.2 + rs.random() * 1.3) if k < 0.75 else
                         ('gs', x, y, 2.0 + rs.random() * 2.5))
        items.sort(key=lambda it: it[2])
        for kind, x, y, m in items:
            if kind == 'gs':
                big_groundsel(img, P, x, y, m, r)
            elif kind == 'lob':
                lobelia(img, P, x, y, m)
            elif kind == 'silver':
                silver_bush(img, P, x, y, m)
            else:
                boulder(img, P, x, y, m)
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


if __name__ == '__main__':
    main()
