"""Mount Stanley (Rwenzori) from John Matte Hut (3416 m), in the set's detailed-pixel style.  IN PROGRESS.

Native canvas 320x205, one indexed palette per time of day, x4 to the 1280x820 app crop.  January: a soft
grey-white sky; the Stanley massif at the valley head as a crown of black rock summits carrying the tilted white
Stanley Plateau ice with ice cliffs at its lower edge (ref-1, ref-3); Mount Baker (left) and Mount Speke (right)
as dark moss-and-heather walls with black rock and snow-dusted crests above, cut by torn mist (ref-1, ref-4);
a belt of rounded giant-heather crowns at the back of the floor; Lower Bigo Bog in front: mop-head Carex
tussocks in straw and green, silver everlasting, giant lobelia columns, the tea-dark Bujuku in tight bends
(ref-2, ref-4, ref-5).  Night: moon in a break of the mist, the hut's lights.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/mount-stanley.py --out <dir>
"""
import json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixlib  # noqa: E402

PEAK = 'mount-stanley'
W, H = 320, 205

PAL = {
    'day': dict(
        sky=['#8e9aa6', '#9ca7b2', '#aab4bd', '#b8c0c7', '#c6ccd1', '#d3d7da'],
        cloud=['#eef0f1', '#d9dde0', '#bcc3c9', '#9aa3ab'],
        rock=['#8c9098', '#787c85', '#666a73', '#555962'],   # cycle 7 (lead c6: near-black summit): hazy far grey, lighter than the forest (ref-2/ref-3)
        ice=['#f6f8fa', '#d8dfe7', '#aeb9c6'],
        wall=['#4f5c3e', '#3c4a31', '#2c3826', '#1f291c'],
        heath=['#6c7a42', '#52602f', '#3b4724', '#283119'],
        bog=['#c9b46a', '#a99a55', '#837a44', '#5f5a33'],
        tus=['#d8c477', '#9aa04e', '#6b7438', '#454b26'],
        lob=['#a9ba74', '#7f9651', '#566b3b'],               # cycle 7: green furry spikes (ref-2), not grey posts
        silver=['#c6ccb8', '#9ba38f', '#707863'],
        water=['#aab3b9', '#7e8890'],
        star='#ffffff', moon='#fffbe6', lamp='#ffd27a',
        straw='#e9d98f',                                     # c7: sunlit blade tips on the big near mops
    ),
    'night': dict(
        sky=['#0a0e18', '#0e1322', '#131a2c', '#192236', '#1f2a40', '#26324a'],
        cloud=['#6a7590', '#58627a', '#485168', '#3a4257'],   # c7: moonlit mist a step lighter than the rock
        rock=['#30354a', '#282c3e', '#202434', '#191c29'],   # cycle 7: a value step above the night forest
        ice=['#a9b6d0', '#8592b2', '#636f90'],
        wall=['#1a2122', '#151b1c', '#101516', '#0c1011'],
        heath=['#222a24', '#1b221d', '#151a17', '#0f1311'],
        bog=['#3a3a30', '#302f28', '#262621', '#1d1d19'],
        tus=['#45443a', '#33372d', '#272b23', '#1c1f19'],
        lob=['#2c3430', '#232a27', '#1b201e'],
        silver=['#40464a', '#33393c', '#272c2e'],
        water=['#39414d', '#2a303a'],
        star='#fff8e6', moon='#f3efd9', lamp='#ffcf6e',
        straw='#4b4a3f',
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


def vnoise2(seed, n=64):
    g = rng(seed).random((n, n))

    def f(x, y):
        xi, yi = int(math.floor(x)), int(math.floor(y))
        tx, ty = x - xi, y - yi
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a, b = g[yi % n, xi % n], g[yi % n, (xi + 1) % n]
        c, d = g[(yi + 1) % n, xi % n], g[(yi + 1) % n, (xi + 1) % n]
        return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty
    return f


def put(img, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        img[int(y), int(x)] = c


def paint_overcast(P, img, bottom=120, night=False):
    """cycle 9 (lead pm8: 'sky in flat grey bands'): a Rwenzori overcast (ref-1/ref-3): long soft cloud
    decks of different length and thickness, darker heavy masses aloft, paler toward the valley head; the
    title quarter (rows 0-70, left 120 columns) stays one calm tone. Flat tones, hard edges, no dither."""
    sk = P.ramp('sky')
    n = len(sk) - 1
    a = vnoise2(311)
    b = vnoise2(312)
    for y in range(H):
        for x in range(W):
            yb = y + 0.5 + 2.2 * math.sin(x * 0.031 + 1.3) + 0.9 * math.sin(x * 0.087 + 0.4)   # gentle undulation
            base = min(1.0, max(0.0, yb / bottom)) ** 0.9
            # calm title quarter: no deck variation there, ramping in over ~40 columns / 30 rows
            amp = min(1.0, max(0.0, (x - 110) / 50.0) + max(0.0, (y - 66) / 30.0))
            if night:
                amp *= min(1.0, math.hypot(x - 268, (y - 22) * 1.8) / 70.0)   # the cloud break round the moon
            # decks: long, low, sheared slightly (the wind), two octaves so lengths vary
            v = (a((x + y * 1.6) / 46.0, y / 8.0) - 0.5) * 0.55 + (b((x - y * 0.8) / 17.0, y / 4.5) - 0.5) * 0.22
            f = base + amp * v
            k = int(min(n, max(0, math.floor(f * n + 0.5))))
            img[y, x] = sk[k]
    pixlib.despeckle(img, mask=np.ones_like(img, dtype=bool))
    pixlib.despeckle(img, mask=np.ones_like(img, dtype=bool))


def profile(pts, seed=0, rough=0.0):
    xs = np.arange(W) + 0.5
    px, py = zip(*pts)
    p = np.interp(xs, px, py)
    if rough:
        n = vnoise(seed)
        p = p + (n(xs / 2.3) - 0.5) * rough
    return np.round(p).astype(int)


FLOOR_Y = 134
# the massif (ref-1): Alexandra/Margherita block left, the higher dark summit group right, ridges falling away
MASSIF = profile([(40, 104), (70, 90), (96, 74), (118, 62), (130, 55), (136, 50), (142, 53), (150, 51),
                  # cycle 9 (lead pm8: a clean pyramid): ref-3's ragged crown of uneven towers with deep notches:
                  # Alexandra (double tip), Margherita (highest), Albert, a lower fourth tower, then the long ridge
                  (158, 58), (163, 60), (167, 54), (170, 49), (172, 52), (175, 47), (177, 50), (180, 57),
                  (183, 53), (186, 46), (189, 41), (191, 40), (193, 44), (195, 43), (197, 41), (199, 45),
                  (202, 53), (205, 55), (208, 49), (210, 48), (213, 54), (217, 57), (222, 56), (228, 62),
                  (236, 66), (250, 64), (262, 72), (290, 86)], 3, 0.9)
# set the massif further back: ~15 deg above the hut's horizon (notes), Speke nearer and as high in frame
MASSIF = np.round(104 - (104 - MASSIF) * 0.9).astype(int)
# the Stanley Plateau's lower edge: a tilted sheet down-left under the left block (ref-1)
ICE_LO = profile([(60, 104), (90, 98), (120, 88), (150, 78), (166, 74), (172, 70)], 4, 1.0)
ICE_LO = np.round(104 - (104 - ICE_LO) * 0.9).astype(int)
BAKER = profile([(-5, 70), (30, 76), (60, 88), (90, 104), (120, 120), (150, 134), (170, 140)], 5, 1.6)
SPEKE = profile([(150, 140), (180, 128), (205, 116), (230, 96), (255, 80), (280, 66), (305, 58), (330, 54)], 6, 1.6)


def scale_at(y):
    t = max(0.0, (y - FLOOR_Y) / (H - FLOOR_Y))
    return 0.7 + 9.0 * t ** 2.2


def paint_massif(P, img, night=False):
    rk, ice = P.ramp('rock'), P.ramp('ice')
    nz = vnoise(21)
    n2r = vnoise2(23)
    # cycle 9: the summit towers (local tops of the crest) and the notches between them (ref-3)
    tips = [x for x in range(162, 226) if MASSIF[x] <= MASSIF[x - 2:x + 3].min() and MASSIF[x] < MASSIF[x - 3] + 0
            and MASSIF[x] < 60]
    notches = [x for x in range(162, 226) if MASSIF[x] >= MASSIF[x - 2:x + 3].max() and MASSIF[x] > MASSIF[x - 3]]
    for x in range(W):
        top = MASSIF[x]
        if top >= FLOOR_Y:
            continue
        for y in range(top, FLOOR_Y):
            d = y - top
            k = 1 if x < 160 else 2                         # the right summit group darker (ref-1)
            if 160 <= x < 228 and tips:
                t = min(tips, key=lambda tx: abs(tx - x))
                dd = y - MASSIF[t]
                # cycle 9: each tower lit on its left (sun) flank, shaded on its right, down to its own foot
                if x <= t and dd < 34 and (t - x) < 2 + dd * 0.55:
                    k = 2 if night else 1
                elif x > t and dd < 34 and (x - t) < 2 + dd * 0.5:
                    k = 0 if night else 2                   # night: the moon (upper right) lights the right flanks
                    if night and d < 2:
                        k = -1                              # a 2-px moonlit rim on each tower's right flank
                if notches:
                    nx = min(notches, key=lambda q: abs(q - x))
                    if abs(x - nx) <= 1 + d // 10 and 1 < d < 26 and abs(x - nx) < 3:
                        k = 2 if night else 3               # dark couloir down from each notch
            qx = x // 2 * 2                                 # cycle 6: 2-px columns (no 1-px vertical hairlines)
            # cycle 7: gullies and ribs radiate down from the summits (slanted fall lines, not barcode columns)
            qx = int(qx - d * 0.45 * (1 if x > 188 else -1) * (0 if x < 160 else 1)) // 2 * 2
            if n2r(qx / 2.5, y / 20.0) > 0.68 and d > 2:
                k = min(2 if night else 3, k + 1)           # shaded gullies (c7: no near-black gully posts by moonlight)
            elif x >= 160 and n2r(qx / 2.5 + 40, y / 20.0) > 0.74 and d > 3:
                k = 1                                       # a few lit rib crests on the dark summit group
            if night and 160 <= x < 228 and k > 0 and d < 30:
                k -= 1                                      # c9: moonlit summit towers a step above the night sky
            img[y, x] = rk[k] if k >= 0 else P('cloud', 2)   # k -1: moonlit rim (night only)
            if d < 2 and nz(x / 9.0 + 50) > 0.45 and x < 214:   # long rime runs, never dashes; cycle 7: none on the
                img[y, x] = ice[1] if d == 0 else ice[2]          # long right ridge (read as a hairline outline)
    # the plateau ice (cycle 5, ref-1/ref-3): a broad sheet from the left block's ridge down to a ragged
    # ice-cliff edge; shaded hollows in 2-D patches, a few dark rock outcrops (nunataks) poking through,
    # the cliff 1-2 rows of shaded ice with seracs, never a ruled diagonal
    for x in range(56, 176):
        # cycle 6: the ice reaches the crest in long runs and leaves rock bands in others (no dark outline)
        y0 = MASSIF[x] + (1 if (night or nz(x / 7.0 + 90) > 0.42) else 4)   # night: one clean moonlit crest
        y1 = ICE_LO[x] + int(round((nz((x // 2 * 2) / 6.0 + 200) - 0.5) * 4))   # cycle 6: smoother lip (no dark notches)
        if x > 162:
            y1 = min(y1, y0 + int((176 - x) * 0.9) + 1)    # the sheet thins out against the dark summits
        cliff = 1 + (1 if nz(x / 2.5 + 260) > 0.55 else 0)
        for y in range(y0, y1 + 1):
            if y <= MASSIF[x]:
                continue
            # hollows: broad patches drawn along the sheet's down-left slope (no horizontal streaks)
            c = ice[0] if n2r((x + y * 0.8) / 7.0 + 30, (y - x * 0.35) / 4.5 + 30) < 0.74 else ice[1]   # c7: fewer hollows (they matched the mist's tone)
            if night and c == ice[1] and n2r((x + y * 0.8) / 7.0 + 30, (y - x * 0.35) / 4.5 + 30) < 0.74:
                c = ice[0]                                  # by moonlight only the deepest hollows show
            if y > y1 - cliff:
                c = ice[2]                                  # the ice cliff at the lower edge
            elif y > y1 - cliff - 2 and c == ice[0]:
                c = ice[1]
            if False and y0 + 2 < y < y1 - 3 and n2r(x / 9.0 + 80, y / 4.0 + 10) > 0.84:
                # (cycle 6, lead c5: the nunataks read as black holes in the snow; removed)
                c = rk[2] if n2r(x / 9.0 + 80, (y - 1) / 4.0 + 10) > 0.84 else rk[1]   # nunatak, lit top
            img[y, x] = c
        for j in range(1, 3 if nz(x / 3.0 + 300) > 0.5 else 2):
            if y1 + j < H:
                img[y1 + j, x] = rk[3]                      # the cliff's dark foot
    # cycle 9 (lead pm8, ref-3): patchy ice on the towers' ledges instead of two long tongues: tilted lenses
    # of different length, a lit top row, a snowfield in the Margherita-Albert saddle
    for x in range(160, 232):
        for y in range(MASSIF[x] + 2, min(FLOOR_Y, MASSIF[x] + 26)):
            qx = x // 2 * 2
            v = n2r((qx + y * 0.9) / 6.0 + 140, (y - qx * 0.3) / 2.4 + 60)
            if v > 0.78 and (y - MASSIF[x]) < 20:
                img[y, x] = ice[1] if (night or x > 200) else ice[0]
                if img[y - 1, x] not in (ice[0], ice[1]) and y - 1 > MASSIF[x]:
                    img[y - 1, x] = ice[0] if not night else ice[0]
    # drop lone ice tiles (< 8 px): small rectangles read as pasted white chips, not ledge ice
    icem = np.isin(img, [ice[0], ice[1]])
    icem[:, :160] = False
    icem[:, 232:] = False
    seen = np.zeros_like(icem)
    for y0 in range(H):
        for x0 in range(160, 232):
            if icem[y0, x0] and not seen[y0, x0]:
                comp, st = [], [(y0, x0)]
                seen[y0, x0] = True
                while st:
                    cy, cx = st.pop()
                    comp.append((cy, cx))
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < H and 0 <= nx < W and icem[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            st.append((ny, nx))
                if len(comp) < 8:
                    for (cy, cx) in comp:
                        img[cy, cx] = rk[2 if cx > 188 else 1]
    sx = 194
    for i in range(7):
        for j in range(-4 + i // 2, 4 - i // 3):
            x = sx + j + i // 2
            y = MASSIF[sx] + 2 + i
            if MASSIF[x] < y - 1:
                img[y, x] = ice[0] if i < 4 else ice[1]


def paint_wall(P, img, top, side, seed):
    """Baker / Speke: black rock with snow dust high up, dark moss-and-heather below (lower two thirds) with
    crowned edges; the wall's lower part in broad value zones."""
    wl, rk, ice = P.ramp('wall'), P.ramp('rock'), P.ramp('ice')
    n1 = vnoise(seed)
    nwall = vnoise2(seed + 7)
    rb = rng(seed + 3)
    for x in range(W):
        t = top[x]
        if t >= H:
            continue
        rock_to = t + (8 + n1(x / 6.0) * 10) * min(1.0, max(0.0, (104 - t) / 30.0))   # bare rock only up high
        for y in range(max(0, t), FLOOR_Y + 2):
            d = y - t
            if y < rock_to:
                k = 2 if side == 'left' else 1
                if d > 2 and nwall(x // 2 * 2 / 7.0 + 60, y / 5.0 + 60) > 0.64:
                    k = min(3, k + 1)                       # cycle 6: shaded rock planes/gullies (ref-3), not one flat tone
                img[y, x] = rk[k]
                if d <= 1 and y < 72 and n1(x / 9.0 + 30) > 0.6:   # snow dust in long runs (no dashes)
                    img[y, x] = ice[2]                      # snow dusting on the high crest only
            else:
                k = (1 if side == 'right' else 2) if d < 40 + n1(x / 9 + 9) * 10 else 3
                if k < 3 and nwall(x / 5.0, y / 3.5) > 0.66:
                    k += 1                                  # moss/heather hollows: 2-D patches, one step darker
                elif k > 0 and nwall(x / 5.0 + 30, y / 3.5) > 0.72:
                    k -= 1                                  # lit heather knolls
                img[y, x] = wl[k]
    # heather crowns along the upper edge of the forest and in a lower belt (rounded clumps, lit tops)
    for off in (0, 22, 40, 58):
        x = -2.0
        while x < W + 2:
            xi = int(min(W - 1, max(0, x)))
            t = top[xi]
            ry = 1.4 + rb.random() * 1.2 + off / 40.0
            cy = t + 8 + n1(xi / 6.0) * 10 + off + ry * 0.2 + (n1(xi / 13.0 + off) - 0.5) * 8
            rx = ry * 1.2
            for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
                for xx in range(int(x - rx) - 1, int(x + rx) + 2):
                    if not (0 <= xx < W and top[xx] < yy < FLOOR_Y + 2):
                        continue
                    nx, ny = (xx + 0.5 - x) / rx, (yy + 0.5 - cy) / ry
                    if nx * nx + ny * ny <= 1:
                        img[yy, xx] = wl[0] if (ny * 0.85 + nx * 0.5) < -0.45 else wl[1]
            x += rx * (1.5 + rb.random() * 0.8)


def paint_mist(P, img, seed, y0, y1, x0, x1, cy, ry, deep=False, tone=0):
    cl = P.ramp('cloud')
    mm = np.zeros((H, W), bool)
    # cycle 5 (ref-1): a bank built column by column (2-px columns): a lumpy, rising top, a ragged, thinner
    # underside, a slight tilt, torn through in places and thinning at its ends; never a ruled bar
    na, nb_, nt = vnoise(seed * 3 + 1), vnoise(seed * 3 + 2), vnoise(seed * 3 + 3)
    nsh = vnoise2(seed * 3 + 4)
    for x in range(max(0, x0), min(W, x1)):
        q = x // 2 * 2
        u = (q - x0) / float(max(1, x1 - x0))
        tear = nt(q / 9.0) if not deep else 1.0           # a deep bank never tears into dark posts
        if tear < 0.17:
            continue
        tap = math.sin(math.pi * min(1.0, max(0.0, u))) ** 0.8 * min(1.0, 0.45 + (tear - 0.17) * 3)
        if tap < 0.25:
            continue
        up = ry * 0.9 * tap * (0.35 + 0.8 * na(q / (11.0 if deep else 4.0)))
        if deep:
            # cycle 7 (lead c6: 'ruled level top'): the bank heaps up against the ice on the left and sinks
            # toward Speke; big swells of different height, one high plume climbing the plateau's foot
            up = ry * tap * (0.25 + 1.15 * na(q / 7.0) ** 1.4) + 3 * math.exp(-((q - 104) / 12.0) ** 2) \
                + 5 * math.exp(-((q - 206) / 9.0) ** 2) + 4 * math.exp(-((q - 134) / 6.0) ** 2)
        dn = ry * 0.4 * tap * (0.3 + 0.9 * nb_(q / 5.0))
        if deep:
            dn = y1                                         # hangs down behind what is drawn next
        c = cy + (u - 0.5) * (12 if deep else 3)
        for y in range(max(y0, int(round(c - up))), min(y1, int(round(c + dn)) + 1)):
            mm[y, x] = True
    for _ in range(2):
        mm &= (np.roll(mm, 1, 0) | np.roll(mm, -1, 0))
        run = mm & np.roll(mm, 1, 1) & np.roll(mm, -1, 1)
        mm &= (run | np.roll(run, 1, 1) | np.roll(run, -1, 1))
    for y in range(y0, y1):
        for x in range(x0, x1):
            if mm[y, x]:
                # soft grey-white (overcast): the lit top one step below pure white, no hard white blocks
                img[y, x] = cl[1] if not mm[y - 1, x] else (cl[3] if (not mm[y + 1, x] and mm[y - 3, x]) else cl[2])
                if deep and not mm[y - 1, x] and nsh(x / 6.0 + 50, 3.0) < 0.45:
                    img[y, x] = cl[2]                       # the lit rim breaks: lit only on the swelling lobes
                if tone:
                    img[y, x] = cl[2] if not mm[y - 1, x] else cl[3]   # a nearer, greyer bank in the valley
                elif deep and mm[y - 4, x] and nsh(x / 9.0, y / 3.5) > 0.6 - (y - y0) * 0.006:
                    img[y, x] = cl[3]                       # the bank's shaded lower lobes (ref-1: greyer low)


def heather_belt(P, img, night=False):
    """Giant heather at the back of the floor (ref-4): a belt of rounded dark crowns with lit caps, two rows."""
    hb = P.ramp('heath')
    r = rng(41)
    n = vnoise(42)
    nl = vnoise2(43)
    base = np.array([FLOOR_Y + 2 + (n(x / 8.0) - 0.5) * 4 + (n(x / 23.0 + 70) - 0.5) * 9 for x in range(W)])
    for x in range(W):
        img[int(base[x]) + 2:FLOOR_Y + 8, x] = hb[3]
    # cycle 5: emergent tall heather crowns (Erica, ref-4/ref-6) break the belt's top line in a few places
    for ex, eh, er in ((22, 9, 3.6), (58, 7, 3.0), (101, 11, 4.0), (176, 8, 3.2), (229, 10, 3.8), (287, 8, 3.4)):
        by = int(base[ex]) + 3
        for yy in range(by - eh, by + 1):
            put(img, ex, yy, hb[3])
            put(img, ex + 1, yy, hb[3])
        for (ox, oy, rr) in ((0, -eh, er), (-er * 0.8, -eh + er * 0.9, er * 0.75), (er * 0.9, -eh + er * 1.1, er * 0.7)):
            cx, cy = ex + 1 + ox, by + oy
            for yy in range(int(cy - rr) - 1, int(cy + rr) + 2):
                for xx in range(int(cx - rr * 1.2) - 1, int(cx + rr * 1.2) + 2):
                    nx, ny = (xx + 0.5 - cx) / (rr * 1.2), (yy + 0.5 - cy) / rr
                    if nx * nx + ny * ny <= 1:
                        put(img, xx, yy, hb[0] if (ny * 0.85 + nx * 0.5) < -0.45 else (hb[1] if ny < 0.35 else hb[2]))
    for row in range(2):
        x = -3.0
        while x < W + 3:
            g = n(x / 15.0 + row * 40)                     # cycle 6: clumps and low stretches, not an even row
            rad = (1.2 + r.random() ** 1.5 * 3.0 + row * 0.6) * (0.6 + 0.8 * g)
            if row == 1 and n(x / 11.0 + 90) < 0.38:
                x += rad * 1.6
                continue                                    # gaps in the front row: the back row shows
            cy = base[int(min(W - 1, max(0, x)))] + row * 3.2 + (r.random() - 0.5) * 1.5 - (g - 0.5) * 3
            rx, ry = rad * 1.15, rad * 0.95
            for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
                for xx in range(int(x - rx) - 1, int(x + rx) + 2):
                    if not (0 <= xx < W and 0 <= yy < H):
                        continue
                    nx, ny = (xx + 0.5 - x) / rx, (yy + 0.5 - cy) / ry
                    if nx * nx + ny * ny <= 1:
                        img[yy, xx] = hb[0] if (ny * 0.85 + nx * 0.5) < -0.5 else (hb[1] if ny < 0.4 else hb[2])
                        if ny < 0.0 and nl(xx / 4.0, yy / 2.5) > 0.76:
                            img[yy, xx] = P('silver', 2)   # cycle 6 (ref-4): grey-green beard lichen; c7: fewer, darker (read as grey dashes)
            x += rad * (1.5 + r.random() * 0.7)


def river_x(y):
    t = (y - FLOOR_Y - 8) / (H - FLOOR_Y - 8)
    return 150 + 26 * math.sin(t * 9.0) * (0.4 + t) + 40 * t


def paint_bog(P, img, night, lights):
    bg, tu, wa = P.ramp('bog'), P.ramp('tus'), P.ramp('water')
    n2 = vnoise2(51)
    y_top = FLOOR_Y + 8
    ne = vnoise(53)
    edge = [int(ne(x // 2 * 2 / 5.0) * 3.4 + max(0.0, ne(x // 2 * 2 / 31.0 + 50) - 0.42) * 16)
            for x in range(W)]   # cycle 6: ragged; c7 (auditor: dead-straight edge): heather spurs reach onto the bog
    for y in range(y_top, H):
        for x in range(W):
            if y < y_top + edge[x]:
                img[y, x] = P('heath', 3)
                if y >= y_top + 3:
                    # c7: the spur is low heather/scrub in lumps (not a flat dark wedge)
                    lv = n2((x // 2 * 2) / 3.5 + 500, y / 2.5 + 500)
                    img[y, x] = P('heath', 1) if lv > 0.72 else (P('heath', 2) if lv > 0.5 else P('heath', 3))
                continue
            d = (y - y_top) / (H - y_top)
            # cycle 6 (lead c5: 'far bog rows'): rounder 2-D patches (foreshortened only ~2:1), no streaks
            v = n2(x / 6.0, (y // 2 * 2) / (3.0 + d * 5)) + d * 0.5   # 2-row steps: no 1-row stripes
            # c8 (lead c7: 'dense even carpet'): open pale sedge flats between the tussock clumps
            img[y, x] = bg[0] if v < 0.42 else bg[1] if v < 0.92 else bg[2] if v < 1.3 else bg[3]
            if False and d < 0.3 and n2(x / 6.0 + 40, y / 3.5 + 40) > 0.66:
                img[y, x] = bg[0] if v < 0.8 else bg[1]     # far tussock tops as a broken straw texture
    # the Bujuku: narrow tea-dark water in tight bends (ref-5)
    # c7: low heather crowns along the spurs' foot so their edge is a row of bushes, not a smooth arc
    rc_ = rng(58)
    x = 0.0
    while x < W:
        xi = int(x)
        if edge[xi] >= 5:
            rad = 1.4 + rc_.random() * 1.6
            cy = y_top + edge[xi] - 1 + rc_.random() * 2
            for yy in range(int(cy - rad) - 1, int(cy + rad) + 2):
                for xx in range(int(x - rad * 1.2) - 1, int(x + rad * 1.2) + 2):
                    nx, ny = (xx + 0.5 - x) / (rad * 1.2), (yy + 0.5 - cy) / rad
                    if nx * nx + ny * ny <= 1 and 0 <= xx < W and yy < H:
                        img[yy, xx] = P('heath', 1) if (ny * 0.85 + nx * 0.5) < -0.4 else P('heath', 2)
            x += rad * (1.6 + rc_.random() * 1.6)
        else:
            x += 2
    for y in range(y_top + 1, H):
        cx = river_x(y)
        w = 1.4 + ((y - y_top) / (H - y_top)) ** 1.3 * 9    # c7: stronger perspective widening
        for x in range(int(cx - w / 2), int(cx + w / 2) + 1):
            put(img, x, y, wa[0] if x < cx else wa[1])
        if w > 3.5:
            put(img, int(cx + w / 2) + 1, y, P('bog', 3))   # c7: a dark peat bank on the shaded side
    # cycle 6: a few dark bog pools in the open sedge flats (Bigo bog), foreshortened, the far rim catching
    # the grey sky; drawn before the mops so nearer tussocks overlap them
    for px_, py_, pw_ in ():                               # (cycle 6 tried bog pools: read as grey stones)
        ph_ = max(1.0, pw_ * 0.16 + scale_at(py_) * 0.2)
        for yy in range(int(py_ - ph_), int(py_ + ph_) + 1):
            for xx in range(int(px_ - pw_ / 2) - 1, int(px_ + pw_ / 2) + 2):
                nx_, ny_ = (xx + 0.5 - px_) / (pw_ / 2.0), (yy + 0.5 - py_) / (ph_ + 0.5)
                if nx_ * nx_ + ny_ * ny_ <= 1 and abs(xx - river_x(yy)) > 4:
                    put(img, xx, yy, wa[0] if ny_ < -0.35 else wa[1])
    # mop-head tussocks (ref-4, ref-5): the main texture, many sizes by depth, each its own shape
    r = rng(52)
    pts = []
    tries = 0
    while len(pts) < 95 and tries < 12000:              # c8 (lead c7): thinned to about a third (was 280)
        tries += 1
        y = int(y_top + 2 + r.random() ** 0.75 * (H - y_top - 1))
        x = int(r.random() * W)
        s = scale_at(y)
        # cycle 7 (lead c6: 'identical rounded lumps'): sizes spread wide (young tufts to old mops)
        wpx = max(2.0, (0.3 + r.random() ** 1.6 * 1.05) * s * 1.7)
        if wpx < 2.6 and r.random() < 0.7:
            continue                                        # farthest bog: small 2-px mop tops, sparser
        if abs(x - river_x(y)) < wpx / 2 + 2:
            continue
        # cycle 6: mops grow in clumps with open sedge flats between (Bigo bog), not an even carpet
        # cycle 7: bigger, more open sedge flats
        dd = (y - y_top) / float(H - y_top)
        if n2(x / (16.0 + dd * 34) + 200, y / (3.4 + dd * 9) + 200) < 0.56 and r.random() < 0.97:
            continue
        if any(abs(x - px) < (wpx + pw) * 0.3 and abs(y - py) < max(2, wpx * 0.25) for px, py, pw in pts):
            continue
        pts.append((x, y, wpx))
    # cycle 7: a few big old mops right in front (ref-4/ref-5), off the river
    # c8: varied sizes (one huge, one middling, one small-near, one far-right medium)
    for bx, by, bm in ((22, 204, 1.75), (100, 206, 0.95), (236, 204, 1.35), (306, 199, 0.75), (60, 190, 0.85)):
        pts.append((bx, by, bm * scale_at(by) * 1.7))
    pts.sort(key=lambda p: p[1])
    for x, y, wpx in pts:
        # cycle 5 (ref-5): Carex mops are FOUNTAINS: a narrow dark foot, blades arching out to the widest
        # point high up, a rounded, ragged lit crown (each 2-px column its own height); no stripes
        hp = max(2.0, wpx * (0.4 + r.random() * 0.45))      # cycle 6: squat and tall mops mixed
        if wpx < 8:
            hp = max(hp, wpx * 0.7, 3.0)                     # c7: mid-bog mops stand up as tufts, not flat lumps
        lean = (r.random() - 0.5) * 0.6
        straw = r.random() < 0.2 + 0.75 * n2(x / 22.0 + 300, y / 7.0 + 300)   # cycle 6: straw/green by clump (ref-4)
        nb = vnoise(int(r.random() * 9999))
        shag = 0.3 + r.random() * 0.55                      # cycle 7: smooth domes to spiky shaggy heads
        wi = int(round(wpx))
        hh = max(2, int(round(hp)))
        x0 = x - wi // 2
        tops = []
        for i in range(wi):
            u = (i + 0.5) / wi
            tops.append(hh * (0.55 + 0.45 * math.sin(math.pi * u) ** 0.5) * (1.0 - shag / 2 + shag * nb(i // 2 * 1.7)))
        for j in range(hh + 1):
            f = j / max(1, hh)                                 # 0 at the foot, 1 at the crown
            half = wi / 2.0 * (0.45 + 0.55 * min(1.0, math.sin(math.pi * min(1.0, f * 0.75 + 0.2))))
            for i in range(wi):
                dx = i + 0.5 - wi / 2.0
                if abs(dx) > half or j >= tops[i]:
                    continue
                u = (i + 0.5) / wi
                lit = u + lean < 0.5
                crown = j >= tops[i] - max(1.0, hh * 0.35)
                if crown:
                    c = (tu[0] if lit else tu[1]) if straw else (tu[1] if lit else tu[2])
                    if straw and lit and wi >= 12 and j >= tops[i] - 2 and (i // 2) % 2 == 0:
                        c = P('straw')                       # c7: sunlit blade tips on the big near mops
                elif j <= 1:
                    c = tu[3]
                else:
                    c = tu[1] if (straw and lit and f > 0.5) else tu[2]
                put(img, x0 + i, y - j, c)
    # giant groundsel groves (Dendrosenecio adnivalis, 3-6 m): a shaggy dark skirt on a tall trunk, branched
    # high into 2-4 short arms, each ending in a tight dark-green rosette; groves near the heather edge
    hb, sk = P.ramp('heath'), P.ramp('wall')
    rg = rng(57)
    plants = []
    for gx, gy, rx, n in ((34, 152, 22, 7), (250, 150, 26, 8), (300, 172, 14, 3)):
        k = 0
        tries = 0
        while k < n and tries < 200:
            tries += 1
            x = int(gx + (rg.random() - 0.5) * 2 * rx)
            y = int(gy + (rg.random() - 0.5) * 10)
            if abs(x - river_x(y)) < 6 or any(abs(x - px) < 4 and abs(y - py) < 3 for px, py, _ in plants):
                continue
            plants.append((x, y, 3.5 + rg.random() * 2.5))
            k += 1
    plants.sort(key=lambda p: p[1])
    for x, y, m in plants:
        # cycle 7 (same fault as Kenya's: 'acacia/stick trees'): Dendrosenecio adnivalis as a fat shaggy
        # brown column branching high into 1-3 UPRIGHT stems, each with a tall domed cabbage rosette
        hp = max(6, int(round(m * scale_at(y))))
        sk3 = [P('bog', 2), P('bog', 3), P('heath', 3)]     # dark shaggy skirts (stand out of the straw)
        cw = max(3, int(round(hp * 0.25)))
        narm = 1 if hp < 12 else 2 + int(rg.random() * 2)
        bw = cw if narm == 1 else max(3, cw - 1)
        rw = max(3, int(round(bw * 2.2 + 1)))
        rw += 1 - rw % 2
        rh = max(3, int(round(rw * 0.8)))
        fork = y - int(hp * 0.22) if narm > 1 else y - hp + rh

        def col(cx, y0, y1, w):
            for yy in range(int(y0), int(y1) + 1):
                x0 = int(round(cx - w / 2.0))
                for i in range(w):
                    u = i / max(1, w - 1)
                    put(img, x0 + i, yy, sk3[0] if (u < 0.34 and w > 2) else (sk3[2] if u > 0.66 else sk3[1]))
        col(x, fork, y, cw)
        tips = []
        if narm == 1:
            tips.append((x, y - hp + rh))
        else:
            gap = rw * 0.95
            offs = [-gap / 2, gap / 2] if narm == 2 else [-gap, 0.0, gap]
            for o in offs:
                ty = y - hp + rh + int(rg.random() * hp * 0.15)
                bend = fork - max(1, int(min(abs(o), (fork - ty) * 0.5)))
                for i in range(int(fork - bend) + 1):
                    col(x + o * i / max(1, fork - bend), fork - i, fork - i, bw)
                col(x + o, ty, bend, bw)
                tips.append((x + o, ty))
        for tx, ty in tips:
            cx = int(round(tx))
            half = rw // 2
            for row in range(rh):
                yy = int(ty) - row
                v = row / max(1, rh - 1)
                hwid = (bw / 2.0 + 0.5) + (half - bw / 2.0 - 0.5) * min(1.0, v / 0.7) ** 0.8
                for xx in range(cx - half, cx + half + 1):
                    d = xx - cx
                    lim = rh - 1 - round(1.8 * (abs(d) / max(1.0, half)) ** 2)
                    if abs(d) > hwid or row > lim:
                        continue
                    if row == lim and rw >= 7 and ((xx - cx + half) // 2) % 2 == 1:
                        continue                            # spiky rim
                    u = (d + half) / (2.0 * half)
                    k = 0 if (u < 0.5 and row >= rh * 0.3) else (2 if (u > 0.75 and row < rh * 0.5) else 1)
                    put(img, xx, yy, hb[k])
    # giant lobelia columns standing out of the bog (ref-2): 2-5 m, sized by depth, a few near ones tall
    lb = P.ramp('lob')
    for x, y, m in ((40, 168, 3.5), (96, 152, 3.0), (212, 158, 4.0), (262, 176, 4.5), (300, 200, 4.2),
                    (128, 190, 3.8), (24, 147, 2.6), (236, 146, 3.0), (182, 172, 3.2)):
        s = scale_at(y)
        hp = max(5, int(round(m * s)))
        wmax = max(3.0, hp * 0.27)
        for j in range(hp):
            u = j / hp
            # cycle 6 (tombstone read): a candle-shaped spike, slimmer at its foot, fullest at ~40 %, tapering
            # over its top quarter to a rounded tip; the bract edge ragged in staggered 2-row notches
            # cycle 7 (lead c6: 'grey posts'): a long taper over the top 45 % to a rounded point (ref-2)
            w = wmax * (0.8 + 0.2 * math.sin(math.pi * min(1.0, u * 1.25)))
            if u > 0.55:
                w *= max(0.22, 1 - ((u - 0.55) / 0.45) ** 1.5 * 0.85)
            w = max(3 if u < 0.7 else (2 if u < 0.93 else 1), int(round(w)))
            lo, hi = 0, w
            if w > 3 and u < 0.9:
                ph = (j + x) // 2 % 3
                if ph == 0:
                    lo = 1                                  # a bract notch on the lit side
                elif ph == 2:
                    hi = w - 1                              # one on the shaded side, staggered
            lw = 2 if w >= 5 else 1
            tip = u > 0.6                                   # cycle 7: the lighter, paler upper spike (ref-2)
            for i in range(lo, hi):
                c = lb[0] if i < lw else (lb[2] if i >= w - max(1, w // 3) and w > 3 else lb[1])
                if tip:
                    c = lb[0] if i < w - max(1, w // 3) else lb[1]
                elif w > 4 and lw <= i < w - 2 and (j // 2 + i // 2 + x) % 3 == 0:
                    c = lb[2]                                # bract scales: staggered dark diamonds
                put(img, x - w // 2 + i, y - j, c)
        # the leaf rosette at its foot: a low, wider skirt of dark strap leaves, ragged top
        if s < 2.2:
            continue                                        # far: no foot rosette (a 1-row slab read as a plinth)
        rw = int(round(wmax * 2.2))
        for i in range(rw):
            u = (i + 0.5) / rw
            hh = max(1, int(round((1.0 + 2.0 * math.sin(math.pi * u)) * (1 if (i // 2) % 2 else 0.6) * s / 4)))
            for j in range(hh):
                put(img, x - rw // 2 + i, y - j, lb[2] if (j < hh - 1 or u > 0.5) else lb[1])
    # John Matte Hut: two small cabins (green iron roofs, wooden walls) at the forest edge, left of the river
    for hx, hw in ((56, 6), (64, 5)):
        yb = FLOOR_Y + 11                                  # cycle 6: on the straw in front of the heather foot (was lost in it)
        for i in range(hw):
            put(img, hx + i, yb - 2, P('lob', 1) if not night else P('rock', 0))   # roof (green iron)
            put(img, hx + i, yb - 1, P('bog', 3) if i not in (1, hw - 2) else
                (P('lamp') if night else P('bog', 2)))           # wooden wall, a window
            put(img, hx + i, yb, P('bog', 3))
        for i in range(1, hw - 1):
            put(img, hx + i, yb - 3, P('lob', 0) if not night else P('ice', 2))   # cycle 7: moonlit iron roof at night
                                                                                 # (lights no longer float, auditor c6)


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = pixlib.Palette(PAL[tod], keep_apart=[{'rock', 'wall'}, {'ice', 'cloud'}])
        img = np.zeros((H, W), dtype=np.int16)
        paint_overcast(P, img, 120, night)
        if night:
            r = rng(5)
            for _ in range(60):
                x, y = int(r.random() * W), int(r.random() ** 1.3 * 80)
                if math.hypot(x - 268, (y - 22) * 1.8) > 60:
                    continue                                # stars only in the cloud break around the moon
                if y < MASSIF[x] - 3 and y < BAKER[x] - 3 and y < SPEKE[x] - 3:
                    img[y, x] = P('star') if r.random() < 0.3 else P('sky', 5)
            cx, cy, rad = 268, 22, 5.6                     # moon in a break of the cloud, right of the title room
            for y in range(int(cy - rad) - 1, int(cy + rad) + 2):
                for x in range(int(cx - rad) - 1, int(cx + rad) + 2):
                    # cycle 7 (auditor c6: the same crescent everywhere): a thin waning crescent lit on its right
                    dx_, dy_ = x + .5 - cx, y + .5 - cy
                    if math.hypot(dx_, dy_) <= rad and dx_ >= 0.45 * math.sqrt(max(0.0, rad * rad - dy_ * dy_)) - 0.6:
                        img[y, x] = P('moon')
        paint_massif(P, img, night)
        yy0 = np.arange(H)[:, None]
        pixlib.despeckle(img, mask=(yy0 >= MASSIF[None, :] + 1) & (yy0 < FLOOR_Y))   # lone specks on rock/ice
        # the upper valley head (Upper Bigo, Lake Bujuku moraines): a hazier dark ridge that hides the
        # massif's foot, so the massif sits far back at the valley head (ref-1)
        # cycle 6 (lead c5: 'mist as flat grey bars'): ref-1's mist fills the valley between the massif and
        # the head ridge: one bank drawn BEFORE the ridge so its underside is hidden behind the heather (no
        # flat base), and one rising from behind Speke's crest (drawn before the wall); no floating bars
        paint_mist(P, img, 61, 70, 122, 20, 300, 106, 16, deep=True)
        head = profile([(60, 118), (100, 112), (140, 106), (170, 103), (200, 107), (240, 112), (280, 118)], 7, 1.2)
        hz = P.ramp('wall')
        for x in range(W):
            for y in range(head[x], FLOOR_Y + 9):              # down under the heather belt (no sky gaps)
                img[y, x] = hz[1] if y - head[x] < 6 else hz[2]
        # heather crowns on the head ridge, small with distance, lit caps (no flat slab)
        rh = rng(73)
        x = -2.0
        while x < W + 2:
            xi = int(min(W - 1, max(0, x)))
            for row in range(3):
                rad = 1.2 + rh.random() * 1.0
                cy = head[xi] + 1 + row * 5 + rh.random() * 2
                rx, ry = rad * 1.2, rad * 0.9
                for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
                    for xx in range(int(x - rx) - 1, int(x + rx) + 2):
                        if 0 <= xx < W and head[xx] <= yy < FLOOR_Y + 2:
                            nx, ny = (xx + 0.5 - x) / rx, (yy + 0.5 - cy) / ry
                            if nx * nx + ny * ny <= 1:
                                img[yy, xx] = hz[0] if (ny * 0.85 + nx * 0.5) < -0.4 else hz[1]
            x += 2.6 + rh.random() * 2.0
        yy = np.arange(H)[:, None]
        paint_wall(P, img, SPEKE, 'right', 71)
        paint_wall(P, img, BAKER, 'left', 81)
        heather_belt(P, img, night)
        self.lights = []
        paint_bog(P, img, night, self.lights)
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
