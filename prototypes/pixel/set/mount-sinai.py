"""Mount Sinai / Jebel Musa above St Catherine's Monastery (pixel set, slot 5, eve-c2).

Built from the reference library (references/mount-sinai: ref-1..6 + notes.md). The red-granite massif is the
hero: a cluster of cracked domes and towers with a knobbly skyline, the summit knob (with the little Chapel of
the Holy Trinity) only a little higher than its neighbours; salmon-pink to orange in the sun, purple-brown in
shade, straight black dykes, long vertical fractures, pale sand gullies and a talus apron at the foot. The Camel
Path zigzags up the left (east) flank past a stone tea hut; the Steps of Repentance are hinted up the gully from
the monastery. In the wadi below: St Catherine's fortress walls of pale granite with square towers, the
basilica's grey lead roof, the white bell tower, the mosque's minaret, the orange-tiled north wing, dark pencil
cypresses and the green garden. Near: pink granite boulders and grit, a Bedouin leading two camels with red
saddle rugs along the path, an umbrella acacia and grey-green broom/shrubs. Violet ranges of the high Sinai
behind. Night: crescent moon over a deep starry sky, moonlit granite in three values, the pilgrims' torches in
a broken string up the Camel Path (gathering at the tea hut and the summit), a few warm lights in the monastery.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/mount-sinai.py --out <dir>
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, vnoise2, Palette, paint_sky, paint_orb, star_field,
                    draw_stars, tree, save_still, check_png, check_frame, mark, export_scene, despeckle,
                    widen_hairlines, draw_birds, headlamp)

PEAK = 'mount-sinai'
FRAME_MS, NF = 90, 72
SX, SY = 190, 32                    # the summit knob (native px)
FOOT = 140                          # the massif's foot / the wadi's far edge

PAL = {
    'noon': dict(
        sky=['#2f6fc4', '#3b7ccd', '#4c8bd5', '#619bdc', '#7cade2', '#9cc0e6'],
        far=['#c9aebb', '#b499ab', '#9e869c'],
        rock=['#ecae8a', '#d38e70', '#b06a5c', '#844c52'],
        dyke=['#6a3e48'],
        sand=['#f0d6ae', '#dcb98e', '#c49c76'],
        boulder=['#e09a74', '#bf7458', '#904e4a', '#62363e'],
        grit=['#e4b892', '#d4a37e'],
        wall=['#d6a878', '#bb8a60', '#946a4a'], white=['#f6f2e8', '#d8d2c6'],
        lead=['#9298a2', '#6c7280'], tile=['#c0663c', '#8e4630'],
        cypress=['#34482e', '#22321f'], garden=['#7a9450', '#5a7440', '#3f5630'],
        scrub=['#a3ab86', '#7f8a6a', '#5f6a52'], trunk=['#6e4e3a', '#4a3428'],
        camel=['#c8925a', '#9c6c40', '#74502e'], robe=['#f4f0e4', '#c8c2b4'], cloth=['#2a2428'],
        skin='#9a6648', win='#5a4a48', torch='#5a4a48', sun='#fffbea', star='#ffffff', star2='#ffffff',
        bird='#4a3a40',
    ),
    'night': dict(
        sky=['#03060e', '#070d1c', '#0c152c', '#121e3c', '#19284c', '#22335a'],
        far=['#2e3558', '#282e4e', '#222844'],
        rock=['#6a6488', '#524e74', '#3e3c5e', '#2e2d4a'],
        dyke=['#34314e'],
        sand=['#56506e', '#4a4562', '#3e3a56'],
        boulder=['#4c4668', '#3a3656', '#2c2944', '#201e34'],
        grit=['#2e2a44', '#28253c'],
        wall=['#6a6688', '#54516f', '#3e3c58'], white=['#8a88a8', '#6a6888'],
        lead=['#3a3c56', '#2c2e46'], tile=['#3e3448', '#30293a'],
        cypress=['#141a22', '#0e1218'], garden=['#1e2830', '#182028', '#121820'],
        scrub=['#3a3a52', '#2e2e44', '#242438'], trunk=['#1c1824', '#141018'],
        camel=['#4a4660', '#3a3650', '#2a283e'], robe=['#6e6c8a', '#545270'], cloth=['#141218'],
        skin='#3a3044', win='#ffcf6e', torch='#ffb44c', sun='#f1edd8', star='#fff8e6', star2='#9aa6c8',
        bird='#9aa6c8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}

# domes of the massif, back (high) to front (low): (centre x, top y, half-width, drop over half-width)
DOMES = [(SX, SY, 22, 18), (152, 44, 20, 20), (224, 42, 18, 22), (116, 58, 22, 20), (256, 56, 20, 26),
         (205, 54, 14, 14), (168, 62, 16, 14), (78, 72, 28, 22), (292, 74, 26, 30), (34, 88, 36, 20),
         (136, 84, 20, 16), (238, 82, 22, 16)]
# the Camel Path (east flank switchbacks) from the wadi to the summit
CAMEL = [(176, 150), (160, 142), (146, 133), (124, 124), (137, 117), (121, 108), (131, 101), (119, 92),
         (128, 85), (139, 74), (147, 69), (158, 58), (170, 50), (176, 42), (SX - 2, SY + 3)]
TORCH_CLUSTERS = [(124, 124, 6), (SX - 2, SY + 3, 7)]          # crowds at the tea hut and the summit


def dome_y(d, x):
    cx, ty, hw, drop = d
    u = (x - cx) / float(hw)
    return ty + drop * (u * u if abs(u) <= 1 else 1 + (abs(u) - 1) * 2.2)


def line(img, pts, c, mask=None, w=2):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            x = int(round(x0 + (x1 - x0) * i / n))
            y = int(round(y0 + (y1 - y0) * i / n))
            for dx in range(w):
                if mask is None or (0 <= y < H and 0 <= x + dx < W and mask[y, x + dx]):
                    put(img, x + dx, y, c)


def path_points(pts, step=1.0):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(0, n, max(1, int(step))):
            out.append((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n))
    return out


CAMEL_SPRITE = [   # a dromedary facing left; h head/neck, b body, r saddle rug, t tail, L near legs, l far legs
    '.hhh....................',
    'hhhh....................',
    '..hh..........bbb.......',
    '..hhh.......bbbbbbb.....',
    '...hhh.....bbbbbbbbb....',
    '....hhh...bbbbbbbbbbb...',
    '.....hhhbbrrrrrrrrbbbb..',
    '......hhbbrrrrrrrrbbbbbt',
    '.......bbbrrrrrrrrbbbbbt',
    '.......bbbbbbbbbbbbbbb.t',
    '........bbbbbbbbbbbbb...',
    '........LLll......LLll..',
    '........LLll......LLll..',
    '........LLll......LLll..',
    '........LLll......LLll..',
    '........LLll......LLll..',
    '........LLll......LLll..',
    '........LLll......LLll..',
    '........LLll......LLll..',
    '.......LL..ll....LL..ll.',
]


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'boulder'}, {'sand', 'wall'}, {'far', 'rock'},
                                                   {'camel', 'sand'}, {'grit', 'rock'}])
        self.sky = layer()
        paint_sky(P, self.sky, FOOT - 30, calm=70, clamp=True)
        self.skyset = set(P.ramp('sky'))
        if night:
            paint_orb(P, self.sky, 278, 22, 4.0, crescent=True)
        self.stars = star_field(41, 140, 100)
        self.lights = []
        self.torches = []
        self.far = self.paint_far()
        self.mtn = self.paint_massif()
        self.valley = self.paint_valley()
        self.near = self.paint_near()

    # ------------------------------------------------------------------ the high Sinai ranges behind
    def paint_far(self):
        P = self.P
        img = layer()
        fr = P.ramp('far')
        fz = vnoise(401)
        self.far_top = np.zeros(W, int)
        for x in range(W):
            # serrated violet ridges, higher toward the right (the Katherina group), lower on the left
            y = 92 - max(0, x - 200) * 0.18 + (fz(x * 0.12) - 0.5) * 10 + abs(((x * 0.09) % 2) - 1) * 5
            if x < 60:
                y += (60 - x) * 0.1
            self.far_top[x] = int(round(y))
            for yy in range(int(round(y)), FOOT + 2):
                img[yy, x] = fr[0] if yy < y + 3 + (fz(x * 0.3 + 9) - 0.5) * 4 else fr[1 if (x // 23) % 2 else 2]
        despeckle(img, img >= 0, passes=1)
        return img

    # ------------------------------------------------------------------ the granite massif
    def paint_massif(self):
        P, night = self.P, self.night
        img = layer()
        rk, sd, dk = P.ramp('rock'), P.ramp('sand'), P('dyke')
        fz = vnoise(411)
        n2 = vnoise2(412)
        top = np.full(W, 999)
        owner = np.full((H, W), -1, int)
        # domes from the back: each one fills down to the foot; lower (nearer) domes overlap higher ones
        order = sorted(range(len(DOMES)), key=lambda i: DOMES[i][1])
        for i in order:
            d = DOMES[i]
            cx, ty, hw, drop = d
            for x in range(max(0, cx - hw * 3), min(W, cx + hw * 3)):
                y0 = dome_y(d, x) + (fz(x * 0.35 + i * 7) - 0.5) * 2.5 + (1.5 if (x // 3 + i) % 4 == 0 else 0)
                # crags: blocky granite towers on 3-px columns, uneven heights (never an even comb)
                if abs(x - cx) < hw * 1.1:
                    cv = fz((x // 3) * 0.83 + i * 11)
                    if cv > 0.58:
                        y0 -= (2 + (cv - 0.58) * 10 * (1 - abs(x - cx) / (hw * 1.2))) * (0 if abs(x - SX) < 7 else 1)
                    elif cv < 0.2:
                        y0 += 2                                       # notches between the towers
                y0 = int(round(y0))
                if y0 >= FOOT:
                    continue
                top[x] = min(top[x], y0)
                for y in range(max(0, y0), FOOT + 2):
                    owner[y, x] = i
        self.top = top
        for y in range(H):
            for x in range(W):
                i = owner[y, x]
                if i < 0:
                    continue
                cx, ty, hw, drop = DOMES[i]
                dy = y - ty
                # lit east (left) faces, shaded west faces; the split leans with depth like a rounded dome
                split = cx + 2 - dy * 0.22 + (fz(y * 0.15 + i * 13) - 0.5) * 5
                k = 0 if x < split else 2
                if k == 0 and x > split - 5:
                    k = 1
                v = n2(x * 0.14 + i, y * 0.03)
                if k == 0 and v > 0.66:
                    k = 1                                             # exfoliation slabs, a step darker
                if k == 2 and v < 0.3:
                    k = 3
                # vertical fractures: long cracks on 2-px columns (never 1-px combing)
                q = x // 2
                if n2(q * 0.9 + 3, y * 0.025 + i * 3) > 0.75 and dy > 4:
                    k = min(3, k + 1 if k else 2)
                if ty >= 72 and k == 0 and v < 0.55:
                    k = 1                                             # nearer, lower domes a value heavier
                img[y, x] = rk[k]
        # dome rims: where a nearer dome overlaps a farther one, the farther one's foot is in its shadow
        for y in range(1, H):
            for x in range(W):
                if owner[y, x] >= 0 and owner[y - 1, x] >= 0 and owner[y, x] != owner[y - 1, x]:
                    for yy in range(max(0, y - 2), y):
                        if img[yy, x] in (rk[0], rk[1]):
                            img[yy, x] = rk[2]
        # sand gullies between domes: pale fans widening downward to the talus apron
        for gx, gy in ():
            for y in range(gy, FOOT + 2):
                hw = 1.3 + (y - gy) ** 0.7 * 0.45
                c = gx + (fz(y * 0.12 + gx) - 0.5) * 3
                for x in range(int(round(c - hw)), int(round(c + hw)) + 1):
                    if 0 <= x < W and img[y, x] >= 0 and y > top[x] + 3:
                        img[y, x] = sd[2] if x < c else rk[2]
        # straight black dykes cutting the granite (two bands, 2 px)
        for (x0, y0, x1, y1) in ((152, 60, 172, 92), (222, 64, 240, 86), (74, 92, 88, 112)):
            n = max(abs(x1 - x0), abs(y1 - y0))
            for t in range(n + 1):
                x = int(round(x0 + (x1 - x0) * t / n))
                y = int(round(y0 + (y1 - y0) * t / n))
                for dx in (0, 1, 2):
                    if 0 <= x + dx < W and img[y, x + dx] >= 0 and y > top[x + dx] + 2:
                        img[y, x + dx] = dk
        # talus apron at the foot: pale grit and boulders, a wavy top
        for x in range(W):
            tongue = 0.0
            for (gx, hgt, hw) in ((134, 12, 7), (210, 10, 6), (98, 8, 6), (276, 9, 7)):   # scree tongues up gullies
                if abs(x - gx) < hw:
                    tongue = max(tongue, hgt * (0.5 + 0.5 * math.cos(math.pi * (x - gx) / hw)))
            t0 = FOOT - 12 - int(round(tongue)) + int(round((fz(x * 0.05 + 30) - 0.5) * 8))
            for y in range(t0, FOOT + 2):
                if img[y, x] >= 0:
                    v = n2(x * 0.2 + 50, y * 0.3)
                    img[y, x] = sd[1] if v < 0.55 else (rk[1] if v < 0.8 else rk[2])
        widen_hairlines(img, img >= 0, min_len=4, side=1)
        widen_hairlines(img.T, (img >= 0).T, min_len=4, side=1)
        despeckle(img, img >= 0, passes=2)
        onrock = img >= 0
        # the Camel Path (pale, zigzag on the east flank) and the Steps of Repentance up the gully
        line(img, CAMEL, sd[2], mask=onrock)
        for y in range(52, 136):                                      # the steps: a faint broken line up the gully
            if (y // 4) % 3 == 2:
                continue
            x = int(round(178 + (y - 46) * 0.06 + (fz(y * 0.09 + 70) - 0.5) * 6))
            for dx in (0, 1):
                if onrock[y, x + dx]:
                    img[y, x + dx] = sd[2]
        # a stone tea hut on the path
        hx, hy = 124, 124
        for y in range(hy - 4, hy + 1):
            for x in range(hx - 4, hx + 3):
                img[y, x] = P('wall', 1) if x < hx + 1 else P('wall', 2)
        for x in range(hx - 5, hx + 4):
            img[hy - 5, x] = P('trunk', 1)
        # the summit chapel (granite, gabled) and the small mosque beside it
        for y in range(SY - 3, SY + 2):
            for x in range(SX - 5, SX + 2):
                img[y, x] = P('wall', 0) if x < SX - 1 else P('wall', 2)
        for k in range(1, 3):
            for x in range(SX - 5 + k, SX + 2 - k):
                img[SY - 3 - k, x] = P('wall', 1)
        for y in range(SY - 1, SY + 2):
            for x in range(SX + 3, SX + 7):
                img[y, x] = P('wall', 1) if x < SX + 5 else P('wall', 2)
        if not night:   # a few climbers on the Camel Path by day (bright jackets, 2x3 px at this distance)
            r = rng(418)
            pts = path_points(CAMEL, 1)
            for j in (40, 75, 78, 120, 160, 190):
                if j < len(pts):
                    x, y = int(pts[j][0]), int(pts[j][1])
                    c = P('tile', 0) if r.random() < 0.5 else P('robe', 0)
                    for (dx, dy) in ((0, -1), (1, -1), (0, -2), (1, -2), (0, -3), (1, -3)):
                        put(img, x + dx, y + dy, c if dy > -3 else P('cloth'))
        if night:
            self.lights += [(SX - 3, SY - 1), (hx - 2, hy - 2)]
            r = rng(419)
            for y in range(56, 132, 7):                               # a few torches on the steps as well
                if r.random() < 0.5:
                    x = int(round(178 + (y - 46) * 0.06 + (fz(y * 0.09 + 70) - 0.5) * 6))
                    self.torches.append((x, y, r.random()))
            pts = path_points(CAMEL, 1)
            for j, (x, y) in enumerate(pts):
                if r.random() < 0.34 and int(y) > self.top[min(W - 1, int(x))]:
                    self.torches.append((int(x), int(y) - 1, r.random()))
            for (cx, cy, n) in TORCH_CLUSTERS:
                for _ in range(n):
                    self.torches.append((cx + int(r.random() * 7) - 3, cy + int(r.random() * 4) - 2, r.random()))
        return img

    # ------------------------------------------------------------------ the wadi with St Catherine's
    def paint_valley(self):
        P, night = self.P, self.night
        img = layer()
        sd, gt = P.ramp('sand'), P.ramp('grit')
        fz = vnoise(421)
        n2 = vnoise2(422)
        self.vtop = np.zeros(W, int)
        for x in range(W):
            t0 = FOOT - 1 + int(round((fz(x * 0.06) - 0.5) * 3))
            self.vtop[x] = t0
            for y in range(t0, H):
                v = n2(x * 0.06 + 3, y * 0.2)
                img[y, x] = sd[0] if v < 0.45 else (sd[1] if v < 0.8 else gt[0])
        despeckle(img, img >= 0, passes=2)
        wl, wh, ws = P.ramp('wall')
        # the monastery garden (left of the walls): olive and fruit trees, cypresses
        gr, cy_ = P.ramp('garden'), P.ramp('cypress')
        r = rng(423)
        # terraced garden below the walls: a ragged green mass (olives, apricots, almonds) on a low stone wall
        for x in range(156, 191):
            gtop = 149 + int(round((fz(x * 0.3 + 60) - 0.5) * 4)) + (2 if x < 162 else 0)
            for y in range(gtop, 156):
                img[y, x] = gr[1] if n2(x * 0.5 + 4, y * 0.5) > 0.45 else gr[2]
            for y in (156, 157):
                img[y, x] = wh if (x // 4 + y) % 3 else ws
        for (x, b, h) in ((159, 154, 6), (165, 153, 9), (171, 155, 7), (177, 152, 8), (183, 154, 10), (188, 153, 6)):
            tree(img, x, b, h, 'broadleaf', gr, P.ramp('trunk'), r)
        # a Bedouin tent of black goat hair in the wadi (low, long, open front), tamarisks by the dry bed
        tx0, tb = 50, 151
        for y in range(tb - 6, tb + 1):
            for x in range(tx0, tx0 + 24):
                pole = min(abs(x - tx0 - 5), abs(x - tx0 - 12), abs(x - tx0 - 19))
                ytop = tb - 4 - (2 if pole < 2 else (1 if pole < 4 else 0)) + (1 if x in (tx0, tx0 + 23) else 0)
                if y < ytop:
                    continue
                k = 0 if y < tb - 2 else 1
                img[y, x] = P('cloth') if (k == 0 or x < tx0 + 6 or x > tx0 + 17) else P('tile', 1)
        for (x, b, h) in ((36, 150, 7), (100, 149, 6), (108, 151, 8), (280, 149, 7)):
            tree(img, x, b, h, 'broadleaf', P.ramp('scrub'), P.ramp('trunk'), r)
        if night:
            self.lights += [(tx0 + 10, tb - 1), (tx0 + 11, tb - 1)]
        # a camel resting folded beside the tent (about 1.2 m high)
        cm = P.ramp('camel')
        for j, row in enumerate(('hhh...........', 'hhhh..........', '.hh....bbb....', '.hh..bbbbbbb..',
                                 '..hhbbbbbbbbb.', '...bbbbbbbbbbt', '..LLbbbbbbbbbb', '..LLLLLLLLLLLL')):
            for i, ch in enumerate(row):
                if ch != '.':
                    put(img, tx0 + 27 + i, tb - 7 + j,
                        cm[0] if (ch == 'b' and j < 4) or (ch == 'h' and j < 2) else (cm[2] if ch in 'Lt' else cm[1]))
        # fortress walls: front face, square towers, the parapet; inner roofs seen from above
        X0, X1, WT, WB = 190, 250, 140, 158
        for y in range(WT - 6, WT + 1):                              # the far (south) wall, seen over the court
            for x in range(X0 + 2, X1 - 2):
                img[y, x] = wh
        # the long arcaded guest wing along the back wall (cream, a row of dark arches)
        for y in range(WT - 11, WT - 5):
            for x in range(X0 + 3, X0 + 30):
                img[y, x] = P('white', 0) if x < X0 + 26 else P('white', 1)
        for x in range(X0 + 5, X0 + 26, 3):
            for y in (WT - 9, WT - 8):
                img[y, x] = P('lead', 1)
        # courtyard buildings: a dense cluster of cream and white blocks of different heights, small windows
        rb = rng(424)
        x = X0 + 3
        while x < X1 - 4:
            w = 4 + int(rb.random() * 5)
            hgt = 4 + int(rb.random() * 5)
            for y in range(WT - hgt, WT + 1):
                for xx in range(x, min(X1 - 3, x + w)):
                    if img[y, xx] < 0 or y >= WT - 5 or img[y, xx] == wh:
                        img[y, xx] = (P('white', 0) if xx < x + w - 1 else P('white', 1)) if rb.random() < 2 else wl
            if hgt > 5:
                img[WT - hgt + 2, x + 1] = P('lead', 1)
                img[WT - hgt + 3, x + 1] = P('lead', 1)
            x += w + (1 if rb.random() < 0.5 else 0)
        for (x0, x1, y0, ramp) in ((194, 206, WT - 4, 'tile'), (208, 232, WT - 7, 'lead'), (236, 246, WT - 3, 'tile')):
            for y in range(y0, WT + 1):
                for x in range(x0 + (WT - y) // 2, x1 - (WT - y) // 2):
                    img[y, x] = P(ramp, 0) if y < y0 + (WT - y0) // 2 + 1 else P(ramp, 1)
        # the basilica's lead roof ridge (long gable), the bell tower (white, pyramid cap)
        bx = 226
        for y in range(WT - 18, WT - 2):
            for x in range(bx, bx + 5):
                img[y, x] = P('white', 0) if x < bx + 3 else P('white', 1)
        for (y, a, b) in ((WT - 19, bx, bx + 5), (WT - 20, bx + 1, bx + 4), (WT - 21, bx + 2, bx + 3)):
            for x in range(a, b):
                img[y, x] = P('lead', 1)
        for y in range(WT - 15, WT - 12):
            img[y, bx + 2] = P('lead', 1)
        # the mosque's minaret: slim white shaft (2 px), a balcony, a pointed cap
        mx = 240
        for y in range(WT - 16, WT - 3):
            img[y, mx] = P('white', 0)
            img[y, mx + 1] = P('white', 1)
        for x in range(mx - 1, mx + 3):
            img[WT - 12, x] = P('white', 1)
        img[WT - 17, mx] = P('white', 0)
        img[WT - 17, mx + 1] = P('white', 1)
        img[WT - 18, mx] = P('white', 1)
        img[WT - 18, mx + 1] = P('white', 1)
        # front (north) wall, lit, with square towers
        for y in range(WT, WB + 1):
            for x in range(X0, X1 + 1):
                img[y, x] = wl if y > WT else wh
                if WT + 1 < y < WB - 1 and n2(x * 0.25 + 40, y * 0.5 + 3) > 0.68:
                    img[y, x] = wh                                    # patched granite masonry, lighter blocks
                elif y >= WB - 1:
                    img[y, x] = ws                                    # the plinth in shadow
        for x in range(X1 + 1, X1 + 5):                               # the east end, receding into shade
            for y in range(WT + (x - X1) // 2, WB + 1):
                img[y, x] = ws
        for tx in (X0, 212, 232, X1 - 3):
            for y in range(WT - 2, WB + 1):
                for x in range(tx, tx + 4):
                    img[y, x] = (P("white", 1) if y < WT else wl) if x < tx + 2 else wh
        for y in range(WB - 5, WB):                                   # the old gate (walled up) and a postern
            for x in (203, 204):
                img[y, x] = ws
        # cypresses: dark pencil spires inside the walls and in the garden
        for (x, b, h) in ((186, 155, 16), (178, 155, 13), (244, 138, 20), (248, 139, 23), (253, 138, 19),
                          (257, 140, 21), (262, 142, 16)):
            for k in range(h):
                hw = 1 if 2 <= k <= h - 3 else 0
                for xx in range(x - hw, x + hw + 1 + (1 if hw == 0 else 0)):
                    put(img, xx, b - k, cy_[0] if xx < x + (1 if hw == 0 else 0) else cy_[1])
        if night:
            for (x, y) in ((198, WT - 2), (199, WT - 2), (222, WT - 3), (215, WB - 4), (216, WB - 4),
                           (mx, WT - 14), (238, WB - 6), (239, WB - 6)):
                self.lights.append((x, y))
        widen_hairlines(img, None, min_len=4, side=1)
        widen_hairlines(img.T, None, min_len=4, side=1)
        return img

    # ------------------------------------------------------------------ near granite, the Bedouin and camels
    def paint_near(self):
        P, night = self.P, self.night
        img = layer()
        bd, gt, sd = P.ramp('boulder'), P.ramp('grit'), P.ramp('sand')
        fz = vnoise(431)
        n2 = vnoise2(432)
        # the near ground: a granite slope rising to both sides, grit in the middle (calm foot of the frame)
        ntop = np.zeros(W, int)
        for x in range(W):
            side = max(0.0, (70 - x) / 70.0) ** 1.4 * 34 + max(0.0, (x - 262) / 58.0) ** 1.3 * 26
            ntop[x] = int(round(170 - side + (fz(x * 0.07) - 0.5) * 4))
        self.ntop = ntop
        for x in range(W):
            for y in range(ntop[x], H):
                v = n2(x * 0.05 + 7, y * 0.12)
                img[y, x] = gt[0] if v < 0.5 else gt[1]
        # boulders: rounded granite blocks with lit tops/left, shade right and below
        r = rng(433)
        bl = [(92, 158, 7, 5), (176, 166, 6, 4), (204, 170, 8, 5), (232, 162, 5, 3), (14, 150, 16, 10), (40, 158, 12, 8), (4, 176, 14, 12), (60, 166, 9, 6), (284, 156, 14, 10),
              (308, 150, 16, 12), (270, 168, 10, 7), (300, 174, 18, 12), (110, 174, 6, 4), (236, 176, 7, 4)]
        for bi, (cx, cy, rx, ry) in enumerate(bl):
            pe = (2.0, 3.6, 2.6, 4.5)[bi % 4]                         # rounded domes, blocky slabs, split blocks
            tilt = ((bi * 37) % 9 - 4) * 0.06
            for y in range(cy - ry - 2, cy + ry + 2):
                for x in range(cx - rx - 2, cx + rx + 2):
                    if not (0 <= x < W and 0 <= y < H):
                        continue
                    u, v = (x - cx) / float(rx), (y - cy) / float(ry) + tilt * (x - cx) / float(rx)
                    e = abs(u) ** pe + abs(v) ** pe + (n2(x * 0.3 + cx, y * 0.3) - 0.5) * 0.35
                    if v > 0.3:
                        e = abs(u) ** pe + 0.3 * abs(v) ** pe                # flat-bottomed, seated on the ground
                    if e < 1.0:
                        s = u * 0.7 + v * 0.9 + (n2(x * 0.2 + 90, y * 0.2 + cx) - 0.5) * 0.5
                        k = 0 if s < -0.35 else (1 if s < 0.25 else (2 if s < 0.75 else 3))
                        img[y, x] = bd[k]
        # rubble: small stones scattered on the grit (none in the calm bottom middle)
        rr = rng(437)
        for _ in range(34):
            x, y = int(rr.random() * W), 150 + int(rr.random() * 50)
            w, h = 2 + int(rr.random() * 3), 2
            if (y > 184 and 80 < x < 240) or not (0 <= x < W - 5 and y < H - 2):
                continue
            if img[y + 1, x] < 0 or img[y + 1, x] in (bd[0], bd[1], bd[2], bd[3]):
                continue
            for yy in range(y, y + h):
                for xx in range(x, x + w):
                    img[yy, xx] = bd[1] if yy == y and xx < x + w - 1 else bd[2]
        # cracks across the biggest blocks (2 px)
        for (x0, y0, x1, y1) in ((10, 144, 16, 158), (304, 142, 300, 158)):
            line(img, [(x0, y0), (x1, y1)], bd[3], mask=img >= 0)
        # the trail across the foreground to the wadi (pale, calm)
        for y in range(168, 192):
            c = 120 + (y - 168) * 1.6 + (fz(y * 0.1 + 40) - 0.5) * 4
            hw = 3 + (y - 168) * 0.25
            for x in range(int(c - hw), int(c + hw) + 1):
                if 0 <= x < W and img[y, x] in (gt[0], gt[1]):
                    img[y, x] = sd[0]
        # an umbrella acacia (right), grey-green broom and low shrubs
        # an umbrella acacia (right): a forked trunk from the ground, a flat, ragged, layered crown
        sc, tk = P.ramp('scrub'), P.ramp('trunk')
        ax, ab = 272, 196
        for y in range(ab - 22, ab + 1):
            for x in (ax, ax + 1):
                img[y, x] = tk[0] if x == ax else tk[1]
        for k in range(10):                                           # the fork: two leaning limbs
            for (bx0, sg) in ((ax, -1), (ax + 1, 1)):
                x = bx0 + sg * (k * 1.3)
                put(img, x, ab - 22 - k, tk[1])
                put(img, x + sg, ab - 22 - k, tk[0] if sg < 0 else tk[1])
        for y in range(ab - 40, ab - 28):
            for x in range(ax - 22, ax + 25):
                u = (x - ax - 1) / 23.0
                yt = ab - 38 + abs(u) ** 2 * 4 + (fz(x * 0.4 + 3) - 0.5) * 2.5
                yb = ab - 30 - abs(u) * 2.0 + (fz(x * 0.5 + 9) - 0.5) * 2.5
                if yt <= y <= yb and abs(u) <= 1:
                    img[y, x] = sc[0] if y < yt + 2 else (sc[1] if y < yb - 1 else sc[2])
        for (x, b, h) in ((70, 172, 6), (92, 176, 5), (226, 178, 6), (244, 172, 5), (32, 186, 7), (290, 190, 6),
                          (150, 168, 4)):
            tree(img, x, b, h, 'broadleaf', P.ramp('scrub'), P.ramp('trunk'), r)
        despeckle(img, img >= 0, passes=1)
        # a few pilgrims walking up the trail toward the monastery (bright jackets, near scale)
        for (qx, qb, jc) in ((178, 167, P('tile', 0)), (186, 165, P('robe', 0)), (192, 166, P('lead', 0)),
                             (214, 160, P('tile', 1))):
            for y in range(qb - 9, qb + 1):                          # walker: head, jacket + backpack, legs
                for x in range(qx - 1, qx + 3):
                    if y <= qb - 8:
                        if qx <= x <= qx + 1:
                            put(img, x, y, P('skin') if y == qb - 8 else P('cloth'))
                    elif y <= qb - 3:
                        if x <= qx + 1 or y < qb - 5:
                            put(img, x, y, jc if x >= qx else P('trunk', 0))
                    elif x in (qx - 1, qx) or x in (qx + 1, qx + 2) and y >= qb - 1:
                        put(img, x, y, P('cloth'))
        for (x, b, h) in ((104, 168, 5), (196, 176, 4), (250, 170, 6), (168, 180, 5)):
            tree(img, x, b, h, 'broadleaf', P.ramp('scrub'), P.ramp('trunk'), r)
        # a Bedouin (white robe, dark headcloth) leading two camels with red saddle rugs along the path
        cm, rb = P.ramp('camel'), P.ramp('robe')
        tile = P.ramp('tile')
        for (ox, oy) in ((126, 152), (153, 155)):
            for j, row in enumerate(CAMEL_SPRITE):
                for i, ch in enumerate(row):
                    x, y = ox + i, oy + j
                    if ch == 'h' or ch == 'b':
                        c = cm[0] if (j < 6 and ch == 'b') or (ch == 'h' and j < 3) else cm[1]
                        if ch == 'b' and j >= 10:
                            c = cm[2]
                        put(img, x, y, c)
                    elif ch == 'r':
                        put(img, x, y, tile[0] if j < 8 else tile[1])
                    elif ch == 't':
                        put(img, x, y, cm[2])
                    elif ch == 'L':
                        put(img, x, y, cm[1])
                    elif ch == 'l':
                        put(img, x, y, cm[2])
        # the lead rope's man, in front of the first camel
        px, pb = 120, 176
        for y in range(pb - 9, pb + 1):
            for x in range(px, px + 3):
                put(img, x, y, rb[0] if x < px + 2 else rb[1])
        for y in range(pb - 12, pb - 9):
            for x in range(px, px + 3):
                put(img, x, y, P('cloth') if y == pb - 12 or x == px + 2 else P('skin'))
        for x in range(px + 3, px + 8):                                 # rope to the camel's head
            put(img, x, pb - 7 + (x - px - 3) // 2, P('trunk', 1))
        widen_hairlines(img, None, min_len=4, side=1)
        widen_hairlines(img.T, None, min_len=4, side=1)
        return img

    # ------------------------------------------------------------------ frame
    def frame(self, fi):
        P, night = self.P, self.night
        img = self.sky.copy()
        mark('sky', img)
        if night:
            below = np.minimum(np.minimum(self.top, self.far_top), H - 1).astype(int)
            draw_stars(P, img, self.stars, fi, NF, below=below, sky=self.skyset)
        mark('stars', img)
        stamp(img, self.far)
        stamp(img, self.mtn)
        mark('hero', img)
        stamp(img, self.valley)
        mark('valley', img)
        stamp(img, self.near)
        mark('near', img)
        if not night:                                                # a pair of ravens over the wadi
            draw_birds(img, P('bird'), (fi + NF // 3) % NF, NF, 50, flock=((0, 0), (-7, 3)), ymax=70)
        mark('birds', img)
        if night:
            for (x, y) in self.lights:
                put(img, x, y, P('win'))
            for k, (x, y, ph) in enumerate(self.torches):
                if ph < 0.6:
                    put(img, x, y, P('torch'))
                else:
                    headlamp(img, P, x, y, fi + int(ph * 24), on_frames=(0, 1, 2), period=4, colour='torch')
        mark('lights', img)
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--export', default=None)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.export:
        print('export', export_scene(lambda tod: Scene(tod), {'noon': 'noon', 'night': 'night'}, a.export, NF,
                                     FRAME_MS, check=a.check))
    stats = {}
    for tod in ('noon', 'night'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = save_still(sc.P, f0, a.out, PEAK, HOURS[tod])
        stats[tod] = dict(check_frame(sc.P, f0), **check_png(app, sc.P))
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
