"""Mt. Fuji from Oishi Park (Lake Kawaguchi), late November, as indexed pixel art.

Native canvas 320x205, x4 nearest = 1280x820. One index buffer, palettes per time of day
(noon / night are palette swaps over the same pixels, guide rule 4), colour-cycled water
(rule 8), sprites (clouds, birds, reeds, boat) stepped in whole art pixels (rule 9).

Run:  uv run --with pillow python fuji_pixel.py OUTDIR [--loop FRAMESDIR]
"""
import json
import math
import os
import sys

from PIL import Image

W, H = 320, 205
SCALE = 4
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FUJI_JSON = os.path.join(REPO, 'extension', 'data', 'mountains', 'fuji.json')

LOOP_S = 8.0
FPS = 12
SHORE = 151          # far-shore waterline (row of the light line), from horizonY 655 * 0.911 / 4
BANK = 180           # near bank top


def hsh(*a):
    """Deterministic integer hash -> [0, 1)."""
    h = 2166136261
    for v in a:
        h ^= (int(v) & 0xFFFFFFFF)
        h = (h * 16777619) & 0xFFFFFFFF
        h ^= h >> 13
    return (h % 10007) / 10007.0


# ---------------------------------------------------------------- palette ----
# Index layout by role. Each name is one palette entry. Cycling ranges are lists of names.
STATIC = [
    'sky0', 'sky1', 'sky2', 'sky3', 'sky4', 'sky5',          # sky bands, top to horizon
    'star', 'moon', 'moonring',                               # day: = sky0
    'cl_lit', 'cl_body', 'cl_shade',                          # hard-edged clouds
    'sn_lit', 'sn_mid', 'sn_shade',                           # snow cap
    'sc_lit', 'sc_shade', 'fo_lit', 'fo_shade',               # scoria above treeline, forest skirt
    'hill_lit', 'hill', 'hill_dark',                          # wooded foothills (autumn, far)
    'wall', 'roof', 'win', 'lamp',                            # far-shore town; win/lamp light at night
    'wat_far', 'wat', 'wat_deep', 'refl', 'lampref',          # lake
    'reed_dark', 'reed', 'plume', 'plume_hi',                 # susuki on the bank
    'lav', 'lav_hi', 'path', 'earth',                         # Oishi Park beds, promenade, bank
    'ma_dark', 'ma', 'ma_hi',                                 # momiji maple
    'boat', 'bird',
]
R1 = ['r1_%d' % i for i in range(6)]   # lake ripples, 6 entries @ 3 steps/s
R2 = ['r2_%d' % i for i in range(8)]   # near ripples, 8 entries @ 4 steps/s
R3 = ['r3_%d' % i for i in range(6)]   # glitter path, 6 entries @ 4.5 steps/s
NAMES = STATIC + R1 + R2 + R3
IDX = {n: i for i, n in enumerate(NAMES)}
CYCLES = [(R1, 3.0), (R2, 4.0), (R3, 4.5)]

DAY = {
    'sky0': '#2b56c4', 'sky1': '#3866d0', 'sky2': '#4878da', 'sky3': '#5d8de2',
    'sky4': '#7aa6e8', 'sky5': '#a3c3ec',
    'cl_lit': '#fbfcff', 'cl_body': '#dfe8f5', 'cl_shade': '#a9bddb',
    'sn_lit': '#f4f6fd', 'sn_mid': '#d3ddf2', 'sn_shade': '#a5b4dc',
    'sc_lit': '#6d6fa8', 'sc_shade': '#5d5e98', 'fo_lit': '#465685', 'fo_shade': '#3b4775',
    'hill_lit': '#7d6a5e', 'hill': '#4c4c5e', 'hill_dark': '#363a4c',
    'wall': '#c9c6bd', 'roof': '#4a5068', 'win': '#9c9eab', 'lamp': '#363a4c',
    'wat_far': '#5f8fd0', 'wat': '#3a6cb4', 'wat_deep': '#2b569a', 'refl': '#2e4b80',
    'lampref': '#3a6cb4',
    'reed_dark': '#6b5236', 'reed': '#a17d4c', 'plume': '#d2b077', 'plume_hi': '#eedcab',
    'lav': '#80798a', 'lav_hi': '#aaa5b5', 'path': '#c6b89c', 'earth': '#45342c',
    'ma_dark': '#7c1f2b', 'ma': '#c2352b', 'ma_hi': '#ec7436',
    'boat': '#e8e4da', 'bird': '#2a2436',
}
DAY['star'] = DAY['moon'] = DAY['moonring'] = DAY['sky0']
# cycling sequences (what each entry shows at phase 0)
DAY_R1 = ['#3a6cb4', '#3a6cb4', '#4f80c4', '#7aa2dc', '#4f80c4', '#3a6cb4']
DAY_R2 = ['#2b569a', '#2b569a', '#3c68ae', '#5a88c8', '#9cc0ec', '#5a88c8', '#3c68ae', '#2b569a']
DAY_R3 = DAY_R1[:]

NIGHT = {
    'sky0': '#0b1130', 'sky1': '#10183a', 'sky2': '#152045', 'sky3': '#1b2851',
    'sky4': '#22315c', 'sky5': '#2c3c68',
    'star': '#e8ecff', 'moon': '#f3efd9', 'moonring': '#22305e',
    'cl_lit': '#56628f', 'cl_body': '#3a4573', 'cl_shade': '#2a345d',
    'sn_lit': '#c3cdec', 'sn_mid': '#9aa7d2', 'sn_shade': '#7482b4',
    'sc_lit': '#2c3260', 'sc_shade': '#262b55', 'fo_lit': '#1d2547', 'fo_shade': '#19203f',
    'hill_lit': '#1f2436', 'hill': '#161b2c', 'hill_dark': '#111526',
    'wall': '#262a3c', 'roof': '#171b2b', 'win': '#ffc66a', 'lamp': '#ffe3a4',
    'wat_far': '#1d2b52', 'wat': '#16234a', 'wat_deep': '#111c3e', 'refl': '#0f1834',
    'lampref': '#d69a52',
    'reed_dark': '#1c1a28', 'reed': '#2c2a3c', 'plume': '#4a4a64', 'plume_hi': '#5e6080',
    'lav': '#22223a', 'lav_hi': '#2e2f4a', 'path': '#3a3b52', 'earth': '#141220',
    'ma_dark': '#1e1226', 'ma': '#2e1a30', 'ma_hi': '#3c2236',
    'boat': '#5a5e78', 'bird': '#0b1130',
}
NIGHT_R1 = ['#16234a', '#16234a', '#1f3060', '#2c4276', '#1f3060', '#16234a']
NIGHT_R2 = ['#111c3e', '#111c3e', '#1a2a56', '#253a6c', '#2f4a80', '#253a6c', '#1a2a56', '#111c3e']
NIGHT_R3 = ['#2c4276', '#5a6ea0', '#c8d2ee', '#f2f0e0', '#8a9aca', '#2c4276']


def rgb(h):
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def build_palette(base, r1, r2, r3, t):
    pal = [rgb(base[n]) for n in STATIC]
    for (rng, rate), seq in zip(CYCLES, (r1, r2, r3)):
        step = int(math.floor(t * rate + 1e-9))
        n = len(rng)
        for k in range(n):
            pal.append(rgb(seq[(k + step) % n]))
    return pal


# ------------------------------------------------------------------ terrain ----
def load_ridges():
    d = json.load(open(FUJI_JSON))
    out = []
    for L in d['layers']:
        r = L['ridge']
        col = []
        for nx in range(W):
            fx = ((nx * 4 + 2) + 88.6) / 0.911       # app crop x -> 1600-frame x
            j = fx / 4.0
            j0 = max(0, min(399, int(j)))
            f = j - j0
            y = (r[j0] * (1 - f) + r[j0 + 1] * f) * 0.911 / 4.0
            col.append(y)
        out.append(col)
    return out, d['peakLayer']


class Scene:
    def __init__(self):
        ridges, pk = load_ridges()
        self.cone = [int(round(v)) for v in ridges[pk]]
        self.hills = [int(round(v)) for v in ridges[3]]
        self.sx = min(range(W), key=lambda x: (self.cone[x], abs(x - 158)))
        self.sy = self.cone[self.sx]
        self.base = bytearray(W * H)
        self.paint_static()

    def put(self, buf, x, y, name):
        if 0 <= x < W and 0 <= y < H:
            buf[y * W + x] = IDX[name]

    def get(self, buf, x, y):
        return buf[y * W + x]

    # -- sky: flat bands, ordered dither only across band seams (rule 6)
    def sky_name(self, x, y):
        seams = [20, 42, 66, 92, 120]
        b = sum(1 for s in seams if y >= s)
        if b < 5:
            s = seams[b]
            d = s - y          # rows above the next seam
            if d == 1 and (x + y) % 2 == 0:
                b += 1
            elif d == 2 and (x % 4 == 0 and y % 2 == 0 or x % 4 == 2 and y % 2 == 1):
                b += 1
        return 'sky%d' % b

    def paint_static(self):
        B = self.base
        for y in range(H):
            for x in range(W):
                self.put(B, x, y, self.sky_name(x, y))
        # stars (only in plain band rows; day palette maps them to sky0/sky1 -> invisible)
        for i in range(70):
            x = int(hsh(i, 1) * W)
            y = int(hsh(i, 2) * 17)
            if self.get(B, x, y) == IDX['sky0']:
                self.put(B, x, y, 'star')
        # moon (day: sky0) upper right, ringed disc as Cast n Chill draws it (guide 7)
        mx, my = 252, 10
        for y in range(my - 6, my + 7):
            for x in range(mx - 6, mx + 7):
                d = math.hypot(x - mx, y - my)
                if d <= 3.2:
                    self.put(B, x, y, 'moon')
                elif d <= 5.6 and (x + y) % 2 == 0:
                    self.put(B, x, y, 'moonring')
        self.moonx = mx
        self.paint_cone()
        self.paint_flank_cloud()
        self.paint_hills_town()
        self.paint_lake_static()
        self.paint_bank_static()

    # -- Fuji: real ridge, treeline, snow cap with ragged edge and three gully fingers
    def paint_cone(self):
        B = self.base
        sx, sy = self.sx, self.sy
        treeline = 103
        for x in range(W):
            top = self.cone[x]
            for y in range(top, SHORE + 1):
                left = x < sx + (y - sy) * 0.15
                tl = treeline + int(hsh(x // 3, 7) * 3) - 1
                if y < tl:
                    n = 'sc_lit' if left else 'sc_shade'
                else:
                    n = 'fo_lit' if left else 'fo_shade'
                self.put(B, x, y, n)
            # 1 px rim on the sunlit (east, left) crest of the backlit cone? no: noon is backlit,
            # keep the crest plain (notes: "flat and slightly hazy rather than strongly modelled")
        # snow line: about 2,600-2,700 m in late November (ref-5 top third), ragged
        snow_base = 94
        fingers = [(sx - 22, 12), (sx - 6, 16), (sx + 15, 13)]
        self.snowline = {}
        for x in range(W):
            top = self.cone[x]
            if top >= snow_base + 4:
                continue
            ragged = int(hsh(x, 11) * 3) + (1 if hsh(x // 2, 12) > 0.6 else 0)
            # cap lower edge slopes down with the cone a little toward the flanks
            edge = snow_base + ragged + int(abs(x - sx) * 0.06)
            # radial fingers (thin, taper with depth)
            for fx, ln in fingers:
                # radial direction from the summit
                for dy in range(ln):
                    yy = edge + dy
                    cx = fx + (fx - sx) * (yy - snow_base) / max(1.0, (snow_base - sy))
                    width = 1.6 - dy / ln
                    if abs(x - cx) <= width:
                        edge = max(edge, yy)
            self.snowline[x] = edge
            for y in range(top, edge + 1):
                if y < top:
                    continue
                # light from the left (sun slightly east of south at noon); gullies in shade
                rel = (x - sx) - (y - sy) * 0.05
                if rel < -2:
                    n = 'sn_lit'
                elif rel < 6:
                    n = 'sn_mid' if (y - top) > 1 or rel > 0 else 'sn_lit'
                else:
                    n = 'sn_mid' if rel < 18 and (y - top) < 3 else 'sn_shade'
                self.put(B, x, y, n)
        # two radial shade gullies inside the cap (short, 1 px)
        for gx, g0, g1 in [(sx - 12, sy + 6, sy + 22), (sx + 7, sy + 5, sy + 20), (sx + 26, sy + 14, sy + 26)]:
            for y in range(g0, g1):
                x = int(round(gx + (gx - sx) * (y - sy) / 40.0))
                if self.cone[x] < y <= self.snowline.get(x, -1) - 1:
                    self.put(B, x, y, 'sn_shade' if gx > sx else 'sn_mid')
        # bare-rock ridges poking through the edge (short dark ribs below the cap)
        for rx in (sx - 30, sx + 4, sx + 28):
            for y in range(snow_base - 4, snow_base + 2):
                x = int(round(rx + (rx - sx) * (y - snow_base) / 30.0))
                if self.cone[x] < y and y <= self.snowline.get(x, -1):
                    self.put(B, x, y, 'sc_lit' if x < sx else 'sc_shade')

    def cumulus(self, B, cx, cy, w, h, seed):
        """Flat-bottomed cumulus, three tones, hard edges."""
        bumps = []
        n = max(3, w // 7)
        for i in range(n):
            bx = cx - w / 2 + (i + 0.5) * w / n + (hsh(seed, i) - 0.5) * 4
            br = h * (0.55 + 0.45 * math.sin(math.pi * (i + 0.5) / n)) * (0.8 + 0.3 * hsh(seed, i, 3))
            bumps.append((bx, br))
        bottom = cy + h // 2
        for y in range(cy - h, bottom + 1):
            for x in range(int(cx - w / 2 - 4), int(cx + w / 2 + 5)):
                inside = False
                top_d = 99
                for bx, br in bumps:
                    d = math.hypot((x - bx) * 0.8, y - (bottom - br * 0.35))
                    if d <= br * 0.85:
                        inside = True
                        top_d = min(top_d, br * 0.85 - d)
                if not inside:
                    continue
                if y >= bottom - 1:
                    n2 = 'cl_shade'
                elif top_d < 1.6 and y < bottom - h * 0.4:
                    n2 = 'cl_lit'
                elif y > bottom - 3:
                    n2 = 'cl_shade' if (x + y) % 2 == 0 and y == bottom - 2 else 'cl_body'
                else:
                    n2 = 'cl_body'
                self.put(B, x, y, n2)

    def paint_flank_cloud(self):
        # ref-2: one detached cumulus on the left (east) flank at mid height, summit clear
        self.cumulus(self.base, 96, 98, 34, 8, 5)
        self.cumulus(self.base, 70, 102, 16, 5, 9)

    # -- wooded foothills (layer 3 of fuji.json), autumn-muted far forest; far-shore town
    def paint_hills_town(self):
        B = self.base
        for x in range(W):
            # crown line: 1 px bumps in clumps of 3-5 (composed masses, not speckle)
            clump = x // 4
            bump = 1 if hsh(clump, 21) > 0.45 else 0
            if hsh(clump, 22) > 0.85:
                bump += 1
            top = self.hills[x] - bump
            # knoll from ref-1 (wooded hump on the far shore right of centre)
            k = 18 - abs(x - 214) * 0.55
            if k > 0:
                top = min(top, int(SHORE - 6 - k * 0.55))
            for y in range(top, SHORE):
                if y == top:
                    n = 'hill_lit' if hsh(x, 23) > 0.25 else 'hill'
                elif y == top + 1 and hsh(x, 24) > 0.6:
                    n = 'hill_lit'
                elif y > SHORE - 4:
                    n = 'hill_dark'
                else:
                    n = 'hill' if (x // 6 + y // 3) % 5 else 'hill_dark'
                self.put(B, x, y, n)
        # far-shore town: clusters following the shore, denser to the east (left), hotels among houses
        clusters = [(8, 40, 1.0), (46, 112, 0.9), (126, 160, 0.45), (176, 196, 0.3), (232, 262, 0.35), (284, 304, 0.25)]
        hotels = [(30, 7, 8), (58, 5, 10), (77, 9, 7), (98, 4, 6), (140, 6, 6), (246, 7, 5)]
        self.lamps = []
        for x0, x1, dens in clusters:
            x = x0
            while x < x1:
                if hsh(x, 31) < dens:
                    w = 2 + int(hsh(x, 32) * 2)
                    h = 2
                    yb = SHORE - 1 - (1 if hsh(x, 33) > 0.7 else 0)
                    for xx in range(x, min(x + w, x1)):
                        self.put(B, xx, yb - h, 'roof')
                        for yy in range(yb - h + 1, yb + 1):
                            self.put(B, xx, yy, 'wall')
                    if hsh(x, 34) > 0.5:
                        self.put(B, x + w - 1, yb, 'win')
                    x += w + 1 + int(hsh(x, 35) * 3)
                else:
                    x += 2
            for xx in range(x0, x1, 5):
                self.put(B, xx + int(hsh(xx, 36) * 3), SHORE - 1, 'lamp')
                self.lamps.append(xx)
        for hx, w, h in hotels:
            for xx in range(hx, hx + w):
                self.put(B, xx, SHORE - 1 - h, 'roof')
                for yy in range(SHORE - h, SHORE):
                    n = 'wall'
                    if (yy - (SHORE - h)) % 2 == 1 and 0 < xx - hx < w - 1 and yy < SHORE - 1:
                        n = 'win' if hsh(xx, yy, 37) > 0.35 else 'roof'
                    self.put(B, xx, yy, n)
            # dark trees between buildings
            for xx in (hx - 2, hx + w + 1):
                for yy in range(SHORE - 3, SHORE):
                    if hsh(xx, yy, 38) > 0.2:
                        self.put(B, xx, yy, 'hill_dark')
        # 1 px light line at the far shore (guide 5, water)
        for x in range(W):
            self.put(B, x, SHORE, 'wat_far')

    # -- lake: bands far->near, reflection near the far shore, ripples as cycling dashes
    def lake_base_name(self, y):
        if y < SHORE + 5:
            return 'wat_far'
        if y < SHORE + 15:
            return 'wat'
        return 'wat_deep'

    def paint_lake_static(self):
        B = self.base
        for y in range(SHORE + 1, BANK):
            for x in range(W):
                self.put(B, x, y, self.lake_base_name(y))

    def paint_bank_static(self):
        B = self.base
        # earth lip of the bank, the promenade, lavender beds (ref-1)
        for x in range(W):
            lip = BANK + (1 if hsh(x // 5, 41) > 0.5 else 0)
            for y in range(lip, H):
                self.put(B, x, y, 'earth')
            py = 191 + int(2.5 * math.sin(x / 55.0))
            for y in range(py, py + 3):
                self.put(B, x, y, 'path')
            self.put(B, x, py - 1, 'lav')
        # lavender mounds: rows of rounded bushes, silver in late autumn, lit tops
        for row, y0 in enumerate((198, 203)):
            x = -3 + row * 4
            while x < W:
                w = 6 + int(hsh(x, row, 42) * 3)
                for xx in range(x, x + w):
                    hgt = int(3 * math.sin(math.pi * (xx - x + 0.5) / w)) + 1
                    for yy in range(y0 - hgt, min(H, y0 + 3)):
                        top = yy == y0 - hgt
                        self.put(B, xx, yy, 'lav_hi' if top and hsh(xx, yy, 43) > 0.3 else 'lav')
                x += w + 1

    # -------------------------------------------------------------- per frame ----
    def frame(self, t, night=False):
        B = bytearray(self.base)
        self.mackerel(B, t)
        self.streak(B, t)
        self.reflection(B, t, night)
        self.ripples(B, t, night)
        self.boat(B, t)
        self.reeds(B, t)
        self.maple(B, t)
        if not night:
            self.birds(B, t)
        return B

    def mackerel(self, B, t):
        """Altocumulus patch (ref-2, top left): cells drift through a fixed field, period 8 px."""
        d = int(math.floor(t * 1.0)) % 8          # 1 px/s, 8 px period -> seamless in 8 s
        for r in range(12):
            y = 6 + r * 3 + (1 if r % 3 == 2 else 0)
            rowphase = int(hsh(r, 51) * 8)
            for x in range(0, 110):
                # field mask: tilted blob, thinning to the edges
                u = (x - 42) / 62.0
                v = (y - 24 - (x - 42) * 0.18) / 17.0
                m = 1.0 - (u * u + v * v)
                if m <= 0:
                    continue
                p = (x + d + rowphase) % 8
                ln = 1 + int(m * 5.5)
                if p < ln:
                    n = 'cl_lit' if p == 0 or m > 0.55 and p == 1 else 'cl_body'
                    self.put(B, x, y, n)
                    if m > 0.35 and p < ln - 1:
                        self.put(B, x, y + 1, 'cl_shade' if m < 0.6 else 'cl_body')

    def streak(self, B, t):
        """Thin stratus streak low on the right (ref-2), dashed with a 16 px period, 2 px/s."""
        d = int(math.floor(t * 2.0)) % 16
        for (y, x0, x1, ph) in ((84, 214, 318, 0), (86, 236, 300, 7), (79, 268, 312, 3)):
            for x in range(x0, x1):
                if self.get(B, x, y) not in (IDX['sky3'], IDX['sky4'], IDX['sky2']):
                    continue
                p = (x - d + ph) % 16
                edge = min(x - x0, x1 - x)
                if p < min(12, 3 + edge // 3):
                    self.put(B, x, y, 'cl_body' if p > 1 else 'cl_lit')

    def reflection(self, B, t, night):
        """Mirror of the far shore, roughened by a midday breeze: only the first rows, broken."""
        for y in range(SHORE + 1, SHORE + 9):
            src = SHORE - (y - SHORE)
            off = int(round(math.sin(2 * math.pi * (t / 4.0 + y * 0.37))))
            for x in range(W):
                s = self.base[src * W + min(W - 1, max(0, x + off))]
                n = NAMES[s]
                if n.startswith('hill') or n in ('roof', 'fo_lit', 'fo_shade'):
                    if (y - SHORE) % 3 != 0 or hsh(x // 3, y, 61) > 0.5:
                        self.put(B, x, y, 'refl')
                elif n in ('wall', 'win') and y < SHORE + 5:
                    self.put(B, x, y, 'wat_far' if hsh(x, y, 62) > 0.3 else 'refl')
        # lamp reflections: vertical broken streaks (night only shows them)
        for lx in self.lamps:
            for y in range(SHORE + 2, SHORE + 20):
                if hsh(lx, y, 63) > 0.35:
                    off = int(round(math.sin(2 * math.pi * (t / 4.0 + y * 0.37))))
                    self.put(B, lx + 1 + off, y, 'lampref')

    def ripples(self, B, t, night):
        # horizontal dashes; spacing and length grow toward the viewer (perspective)
        for y in range(SHORE + 2, BANK):
            depth = (y - SHORE) / float(BANK - SHORE)
            rng = R1 if depth < 0.45 else R2
            gap = 9 + int(depth * 14)
            dash = 2 + int(depth * 6)
            x = int(hsh(y, 71) * gap)
            while x < W:
                ln = max(2, dash + int((hsh(x, y, 72) - 0.5) * 3))
                ph = int(hsh(x, y, 73) * len(rng))
                for i in range(ln):
                    xx = x + i
                    if 0 <= xx < W and NAMES[self.get(B, xx, y)].startswith(('wat', 'refl')):
                        self.put(B, xx, y, rng[(i + ph) % len(rng)])
                x += ln + gap + int(hsh(x, y, 74) * gap)
        # glitter path under the moon (R3; in the day palette it is plain ripple)
        mx = self.moonx
        for y in range(SHORE + 3, BANK):
            half = 2 + (y - SHORE) // 6
            for x in range(mx - half, mx + half + 1):
                if hsh(x, y, 75) > 0.55 and (y + x // 3) % 2 == 0:
                    self.put(B, x, y, R3[(x + int(hsh(y, 76) * 6)) % 6])

    def boat(self, B, t):
        """Small rowing boat (ref-2 has boats on the lake), bobbing 1 px on a 4 s period."""
        bob = 1 if (t % 4.0) >= 2.0 else 0
        x0, y0 = 118, 166 + bob
        hull = [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (1, 1), (2, 1), (3, 1), (4, 1)]
        for dx, dy in hull:
            self.put(B, x0 + dx, y0 + dy, 'boat' if dy == 0 else 'roof')
        self.put(B, x0 + 2, y0 - 1, 'bird')
        self.put(B, x0 + 2, y0 - 2, 'reed_dark')
        for dx in range(0, 6):
            if dx % 2 == bob:
                self.put(B, x0 + dx, y0 + 2, 'refl')

    def reeds(self, B, t):
        """Susuki silver grass along the bank: tufts with fixed bases, tips sway 1-2 px in 4 poses."""
        x = 0
        k = 0
        while x < W:
            if 248 <= x <= 300:          # gap where the maple's trunk stands on the lawn
                x += 4
                continue
            h = 5 + int(hsh(k, 81) * 9)
            if 120 < x < 200:
                h = max(4, h - 4)        # keep Fuji's reflection side open (ref-1: open park)
            base = BANK + 1
            period = (2.0, 4.0, 8.0 / 3.0)[k % 3]
            phase = hsh(k, 82) + x / 90.0
            pose = (0, 1, 0, -1)[int(math.floor((t / period + phase) * 4)) % 4]
            blades = 3 + int(hsh(k, 83) * 3)
            for b in range(blades):
                bx = x + b - blades // 2
                bh = h - int(hsh(k, b, 84) * 3)
                lean = (b - blades // 2) * 0.25
                for i in range(bh):
                    yy = base - i
                    frac = i / float(bh)
                    off = int(round(lean * frac * 3))
                    if frac > 0.66:
                        off += pose
                    elif frac > 0.4 and h > 10:
                        off += pose // 1 if pose > 0 and i % 2 else 0
                    n = 'reed_dark' if i < 2 else ('reed' if frac < 0.7 else 'plume')
                    self.put(B, bx + off, yy, n)
                # plume at the tallest blades
                if bh > 7 and b % 2 == 0:
                    tx = bx + int(round(lean * 3)) + pose
                    self.put(B, tx, base - bh, 'plume_hi')
                    self.put(B, tx + pose, base - bh - 1, 'plume_hi' if pose == 0 else 'plume')
            x += blades + 1 + int(hsh(k, 85) * 3)
            k += 1

    def maple(self, B, t):
        """Momiji (Acer palmatum) on the right, ref-3: wide, layered, airy umbrella, scarlet.
        Crown clusters sway 1 px on their own clocks; trunk fixed."""
        tx, ty = 290, BANK + 9
        # trunk and two limbs
        for y in range(ty - 26, ty):
            self.put(B, tx, y, 'earth')
            if y > ty - 12:
                self.put(B, tx + 1, y, 'earth')
        for i in range(14):
            self.put(B, tx - i, ty - 20 - i // 2, 'earth')
            self.put(B, tx + i, ty - 24 - i // 3, 'earth')
        # layered tiers of leaf clusters (airy: gaps between tiers)
        tiers = [(-14, -36, 9), (12, -40, 10), (-2, -46, 11), (-24, -30, 7), (24, -32, 8), (6, -30, 7), (30, -44, 7)]
        for ci, (cx, cy, r) in enumerate(tiers):
            per = (2.0, 4.0, 8.0 / 3.0)[ci % 3]
            pose = (0, 1, 0, 0)[int(math.floor((t / per + hsh(ci, 91)) * 4)) % 4]
            for yy in range(-r // 2 - 1, r // 2 + 2):
                for xx in range(-r - 2, r + 3):
                    # flat-bottomed lens: maples layer horizontally
                    e = (xx / (r + 1.5)) ** 2 + (yy / (r * 0.45 + 1)) ** 2
                    if e > 1.0:
                        continue
                    if hsh(cx + xx, cy + yy, 92) > 0.82 and e > 0.5:
                        continue             # airy holes at the edge
                    x = tx + cx + xx + pose
                    y = ty + cy + yy
                    if yy <= -r * 0.25 or (xx < -r * 0.4 and yy < 1):
                        n = 'ma_hi' if hsh(x, y, 93) > 0.35 else 'ma'
                    elif yy >= r * 0.3:
                        n = 'ma_dark'
                    else:
                        n = 'ma' if hsh(x, y, 94) > 0.2 else 'ma_dark'
                    self.put(B, x, y, n)

    def birds(self, B, t):
        """Two black kites (tobi, common over Kawaguchiko) soaring on 8 s circles; flap 3 frames."""
        for (cx, cy, rx, ry, ph, flap0) in ((206, 44, 16, 5, 0.0, 1.0), (236, 60, 11, 4, 0.45, 5.0)):
            a = 2 * math.pi * (t / LOOP_S + ph)
            x = int(math.floor(cx + rx * math.cos(a)))
            y = int(math.floor(cy + ry * math.sin(a)))
            ft = (t - flap0) % LOOP_S
            if 0 <= ft < 1.5:
                f = int(ft * 8) % 4
                frame = ('up', 'level', 'down', 'level')[f]
            else:
                frame = 'glide'
            shapes = {
                'glide': [(-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (0, 1)],
                'level': [(-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0)],
                'up': [(-2, -1), (-1, -1), (0, 0), (1, -1), (2, -1)],
                'down': [(-2, 1), (-1, 0), (0, 0), (1, 0), (2, 1)],
            }
            for dx, dy in shapes[frame]:
                self.put(B, x + dx, y + dy, 'bird')


def to_image(buf, pal):
    im = Image.frombytes('P', (W, H), bytes(buf))
    flat = []
    for c in pal:
        flat.extend(c)
    im.putpalette(flat)
    return im


def render(scene, t, night):
    buf = scene.frame(t, night)
    if night:
        pal = build_palette(NIGHT, NIGHT_R1, NIGHT_R2, NIGHT_R3, t)
    else:
        pal = build_palette(DAY, DAY_R1, DAY_R2, DAY_R3, t)
    return to_image(buf, pal)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    sc = Scene()
    print('summit native', sc.sx, sc.sy, 'palette entries', len(NAMES))
    for name, night in (('fuji-h12.00', False), ('fuji-h21.00', True)):
        im = render(sc, 0.0, night)
        im.save(os.path.join(out, name + '-native.png'))
        im.resize((W * SCALE, H * SCALE), Image.NEAREST).save(os.path.join(out, name + '-app.png'))
    if '--loop' in sys.argv:
        fdir = sys.argv[sys.argv.index('--loop') + 1]
        night = '--night' in sys.argv
        os.makedirs(fdir, exist_ok=True)
        n = int(LOOP_S * FPS)
        for i in range(n):
            im = render(sc, i / float(FPS), night)
            im.resize((W * SCALE, H * SCALE), Image.NEAREST).save(os.path.join(fdir, '%04d.png' % i))
        print('frames', n)


if __name__ == '__main__':
    main()
