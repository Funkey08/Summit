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
    'moon',                                                   # night only (moon + stars); day: = sky0
    'cl_lit', 'cl_body', 'cl_shade',                          # hard-edged clouds
    'sn_lit', 'sn_mid', 'sn_shade',                           # snow cap
    'sc', 'fo', 'fo_dark',                                    # scoria above treeline, forest skirt
    'hill_lit', 'hill', 'hill_dark',                          # wooded foothills (autumn, far)
    'wall', 'wall_sh', 'roof', 'win',                         # far-shore town (wall = path, hull)
    'wat_far', 'wat', 'wat_deep', 'refl',                     # lake
    'reed', 'plume',                                          # susuki on the bank
    'lav', 'lav_hi', 'lawn', 'lawn_dk', 'earth',              # Oishi Park beds, lawn, bank
    'ma_dark', 'ma', 'ma_hi',                                 # momiji maple
]
R1 = ['r1_%d' % i for i in range(4)]   # far ripples, 4 entries @ 2 steps/s
R2 = ['r2_%d' % i for i in range(4)]   # near ripples, 4 entries @ 3 steps/s
R3 = ['r3_%d' % i for i in range(3)]   # glitter path, 3 entries @ 3 steps/s
# cycle 2 palette merges (59 -> 48 indices): stars share the moon entry, the scoria shade side
# shares sc, lamp reflections and lamps share the window entry (amber at night), the moon ring
# shares sky4 (night values within 1 step), plume highlight = cloud lit, reed base = earth.
ALIAS = {'path': 'wall', 'boat': 'wall', 'bird': 'hill_dark', 'star': 'moon', 'sc_shade': 'sc',
         'lampref': 'win', 'lamp': 'win', 'moonring': 'sky4', 'plume_hi': 'cl_lit', 'reed_dark': 'earth'}
NAMES = STATIC + R1 + R2 + R3
IDX = {n: i for i, n in enumerate(NAMES)}
for _a, _b in ALIAS.items():
    IDX[_a] = IDX[_b]
CYCLES = [(R1, 2.0), (R2, 3.0), (R3, 3.0)]   # 8 s loop: 16/4, 24/4, 24/3 whole turns

DAY = {
    'sky0': '#2b56c4', 'sky1': '#3866d0', 'sky2': '#4878da', 'sky3': '#5d8de2',
    'sky4': '#7aa6e8', 'sky5': '#a3c3ec',
    'cl_lit': '#fbfcff', 'cl_body': '#dfe8f5', 'cl_shade': '#a9bddb',
    'sn_lit': '#f4f6fd', 'sn_mid': '#d3ddf2', 'sn_shade': '#a5b4dc',
    'sc': '#6e6ea6', 'sc_shade': '#5f5f98', 'fo': '#46548a', 'fo_dark': '#3c4879',
    'hill_lit': '#6f5c58', 'hill': '#38404f', 'hill_dark': '#2b3242',
    'wall': '#bdb9b0', 'wall_sh': '#8a8794', 'roof': '#7a5343', 'win': '#8f92a2',
    'wat_far': '#6493d2', 'wat': '#3a6cb4', 'wat_deep': '#2e5c9f', 'refl': '#2d4a7e',
    'reed': '#a17d4c', 'plume': '#d2b077',
    'lav': '#7d7688', 'lav_hi': '#a7a2b3', 'lawn': '#7c7a48', 'lawn_dk': '#5d5d3c', 'earth': '#45342c',
    'ma_dark': '#7c1f2b', 'ma': '#c2352b', 'ma_hi': '#ec7436',
}
DAY['moon'] = DAY['sky0']
# cycling sequences (what each entry shows at phase 0)
DAY_R1 = ['#3a6cb4', '#4c7ec2', '#78a0da', '#4c7ec2']
DAY_R2 = ['#2e5c9f', '#3e6cb0', '#8fb6e8', '#5a88c8']
DAY_R3 = ['#2e5c9f', '#3e6cb0', '#5a88c8']

NIGHT = {
    'sky0': '#0b1130', 'sky1': '#10183a', 'sky2': '#152045', 'sky3': '#1b2851',
    'sky4': '#22315c', 'sky5': '#2c3c68',
    'moon': '#f3efd9',
    'cl_lit': '#56628f', 'cl_body': '#3a4573', 'cl_shade': '#2a345d',
    'sn_lit': '#c3cdec', 'sn_mid': '#9aa7d2', 'sn_shade': '#7482b4',
    'sc': '#2c3260', 'fo': '#1d2547', 'fo_dark': '#19203f',
    'hill_lit': '#1f2436', 'hill': '#161b2c', 'hill_dark': '#111526',
    'wall': '#2e3246', 'wall_sh': '#232638', 'roof': '#171b2b', 'win': '#ffc66a',
    'wat_far': '#1d2b52', 'wat': '#16234a', 'wat_deep': '#111c3e', 'refl': '#0f1834',
    'reed': '#2c2a3c', 'plume': '#4a4a64',
    'lav': '#22223a', 'lav_hi': '#2e2f4a', 'lawn': '#1e2030', 'lawn_dk': '#181a28', 'earth': '#141220',
    'ma_dark': '#1e1226', 'ma': '#2e1a30', 'ma_hi': '#3c2236',
}
NIGHT_R1 = ['#16234a', '#1f3060', '#2c4276', '#1f3060']
NIGHT_R2 = ['#111c3e', '#1a2a56', '#2f4a80', '#253a6c']
NIGHT_R3 = ['#5a6ea0', '#f2f0e0', '#8a9aca']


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
        self.moonx, self.moony = mx, my     # ring (shares sky4) is drawn at night only, in frame()
        self.paint_cone()
        self.paint_flank_cloud()
        self.paint_hills_town()
        self.paint_lake_static()
        self.paint_bank_static()

    # -- Fuji: real ridge, treeline, snow cap with ragged edge and three gully fingers
    def paint_cone(self):
        B = self.base
        sx, sy = self.sx, self.sy
        snow_base = 85                      # ~2,800 m: late-November cap, top third (ref-5)
        self.snow_base = snow_base
        # treeline (~2,500 m) as a contour, with forest tongues reaching up the gullies
        tongues = [sx - 46, sx - 31, sx - 12, sx + 9, sx + 27, sx + 44, sx + 63]
        for x in range(W):
            top = self.cone[x]
            tl = 101 + int(round(1.2 * math.sin(x * 0.31) + hsh(x // 4, 7) * 1.5))
            for tx in tongues:
                if abs(x - tx) <= 1:
                    tl -= 3 - abs(x - tx)
            for y in range(top, SHORE + 1):
                rel = (x - sx) - (y - sy) * 0.35
                if y < tl:
                    n = 'sc_shade' if rel > 0 else 'sc'
                else:
                    n = 'fo'
                self.put(B, x, y, n)
        # lower skirt: a darker stepped band (dense Aokigahara-type forest, ref-2), edge in clumps
        for x in range(W):
            edge = 117 + int(round(1.5 * math.sin(x * 0.13) + hsh(x // 5, 8) * 2))
            for y in range(max(edge, self.cone[x]), SHORE):
                self.put(B, x, y, 'fo_dark')
        # snow cap: flat cap, edge ragged in clumps, three gully fingers of different length
        # (ref-5: one long tongue down a main gully, one medium, one short; they wander, not icicles)
        fingers = [(sx - 25, 6), (sx - 8, 13), (sx + 17, 9)]
        teeth = [(sx - 30, 3), (sx + 8, 4), (sx + 30, 2)]
        self.snowline = {}
        for x in range(W):
            top = self.cone[x]
            if top >= snow_base + 3:
                continue
            edge = snow_base + int(round(1.0 * math.sin(x * 0.21) + 0.8 * math.sin(x * 0.57 + 1.0)
                                         + hsh(x // 5, 11) * 1.2))
            for (fx, ln), wide in [(f, 1.6) for f in fingers] + [(t, 0.9) for t in teeth]:
                for dy in range(ln):
                    yy = snow_base + 1 + dy
                    cx = fx + (fx - sx) * (yy - snow_base) / float(snow_base - sy)
                    cx += int(round((hsh(fx, dy // 3, 17) - 0.5) * 1.6))     # wander along the gully
                    width = wide * (1.0 - dy / float(ln)) ** 0.5 * (0.7 + 0.6 * hsh(fx, dy // 2, 18)) + 0.3
                    if abs(x - cx) <= width:
                        edge = max(edge, yy)
            self.snowline[x] = edge
            for y in range(top, edge + 1):
                rel = (x - sx) - (y - sy) * 0.30
                if rel < -1:
                    n = 'sn_lit'
                elif rel < 7:
                    n = 'sn_mid'
                else:
                    n = 'sn_shade' if y - top > 1 else 'sn_mid'
                self.put(B, x, y, n)
        # two short shade gullies inside the cap
        for gx, g0, ln, name in [(sx - 9, sy + 7, 12, 'sn_mid'), (sx + 11, sy + 5, 14, 'sn_shade')]:
            for dy in range(ln):
                y = g0 + dy
                x = int(round(gx + (gx - sx) * dy / 18.0))
                if self.cone[x] + 1 < y < self.snowline.get(x, -1):
                    self.put(B, x, y, name)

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
                if y == bottom:
                    if top_d < 2.0:
                        continue             # tuck the flat base in under the rounded sides
                    n2 = 'cl_shade'
                elif y == bottom - 1:
                    n2 = 'cl_shade' if top_d < 1.2 else 'cl_body'
                elif top_d < 1.6 and y < bottom - h * 0.4:
                    n2 = 'cl_lit'
                else:
                    n2 = 'cl_body'
                self.put(B, x, y, n2)

    def paint_flank_cloud(self):
        # ref-2: one detached cumulus on the left (east) flank at mid height, summit clear
        self.cumulus(self.base, 100, 95, 34, 11, 5)
        self.cumulus(self.base, 82, 98, 18, 7, 9)

    def paint_hills_town(self):
        B = self.base
        # back tier: wooded foothills (fuji.json layer 3), crown line in clumps
        for x in range(W):
            clump = x // 5
            bump = (1 if hsh(clump, 21) > 0.45 else 0) + (1 if hsh(clump, 22) > 0.8 else 0)
            top = self.hills[x] - bump
            k = 16 - abs(x - 214) * 0.6          # wooded knoll on the far shore (ref-1)
            if k > 0:
                top = min(top, int(SHORE - 8 - k * 0.5))
            for y in range(top, SHORE):
                n = 'hill'
                if y == top and hsh(x, 23) > 0.3:
                    n = 'hill_lit'
                self.put(B, x, y, n)
        # far-shore town: clusters following the shore, denser to the east (left)
        # cycle 2: ryokan/hotels (ref-2: low, dark-roofed, half hidden in trees) with a 1 px eave
        # overhang, a hipped or flat roof, a shaded west (right) end wall and window rows; houses
        # in small groups (2-4) with gable roofs and a shaded side, trees in the gaps.
        # (x, w, h, roof) roof: 'hip' = stepped hip, 'flat' = flat slab with parapet line
        hotels = [(11, 7, 6, 'hip'), (27, 9, 7, 'flat'), (52, 6, 9, 'flat'), (69, 10, 5, 'hip'),
                  (98, 6, 5, 'hip'), (140, 7, 4, 'hip'), (243, 8, 5, 'flat')]
        self.lamps = []
        for hx, w, h, kind in hotels:
            top = SHORE - h
            sh = max(1, w // 4)                       # shaded end wall
            for xx in range(hx, hx + w):
                for yy in range(top, SHORE):
                    n = 'wall_sh' if xx >= hx + w - sh else 'wall'
                    if (yy - top) % 2 == 1 and hx < xx < hx + w - 1 and yy < SHORE - 1:
                        n = 'win' if hsh(xx, yy, 37) > 0.3 else n
                    self.put(B, xx, yy, n)
            if kind == 'hip':                         # eave overhang + stepped hip
                for xx in range(hx - 1, hx + w + 1):
                    self.put(B, xx, top - 1, 'roof')
                for xx in range(hx + 1, hx + w - 1):
                    self.put(B, xx, top - 2, 'roof')
            else:                                     # flat roof slab, eave lip, a roof box
                for xx in range(hx - 1, hx + w + 1):
                    self.put(B, xx, top - 1, 'roof')
                bx = hx + 1 + int(hsh(hx, 38) * (w - 3))
                self.put(B, bx, top - 2, 'wall_sh')
                self.put(B, bx + 1, top - 2, 'wall_sh')
        groups = [(5, 3), (21, 2), (40, 3), (62, 2), (84, 3), (110, 2), (127, 2), (152, 2),
                  (176, 2), (233, 2), (257, 3), (284, 2)]
        for gx, cnt in groups:
            x = gx
            for k in range(cnt):
                w = 3 + int(hsh(x, 32) * 3)                 # 3-5 px wide, 3-4 px tall
                hw = 1 + (1 if hsh(x, 33) > 0.5 else 0)     # wall rows
                yb = SHORE - 1
                for xx in range(x, x + w):
                    for r in range(hw):
                        self.put(B, xx, yb - r, 'wall_sh' if xx == x + w - 1 else 'wall')
                for xx in range(x - 1, x + w):              # eave row (overhang on the lit side)
                    self.put(B, xx, yb - hw, 'roof')
                for xx in range(x + 1, x + w - 1):          # gable/ridge row
                    self.put(B, xx, yb - hw - 1, 'roof')
                if hsh(x, 34) > 0.4:
                    self.put(B, x + 1, yb, 'win')
                x += w + 2 + int(hsh(x, 35) * 3)
        for xx in range(4, 312, 7):
            lx = xx + int(hsh(xx, 36) * 4)
            if self.get(B, lx, SHORE - 1) in (IDX['hill'], IDX['hill_lit']):
                self.put(B, lx, SHORE - 1, 'hill_dark')   # lamp post; lit at night in frame()
                self.lamps.append(lx)
        # front tier: shore trees as rounded crowns 3-6 px, in groups, between and before houses
        bld = {IDX[n] for n in ('wall', 'wall_sh', 'roof', 'win')}
        x = 0
        while x < W:
            grp = hsh(x, 39)
            if grp > 0.35:
                w = 3 + int(hsh(x, 40) * 4)
                h = 2 + int(hsh(x, 41) * 3)
                for xx in range(w):
                    hh = int(round(h * math.sin(math.pi * (xx + 0.5) / w))) + 1
                    for yy in range(SHORE - hh, SHORE):
                        if yy < SHORE - 2 and self.get(B, x + xx, yy) in bld:
                            continue                 # trees hide only the feet of buildings
                        n = 'hill_dark'
                        if yy == SHORE - hh and xx < w // 2 + 1 and hsh(x, xx, 44) > 0.4:
                            n = 'hill_lit'
                        self.put(B, x + xx, yy, n)
                x += w - 1
            else:
                x += 3 + int(hsh(x, 42) * 6)
        # 1 px light line at the far shore (guide 5, water)
        for x in range(W):
            self.put(B, x, SHORE, 'wat_far')

    def lake_base_name(self, y, x=0):
        # far water is lighter (it mirrors the pale horizon sky); 1-row checker seam between bands
        if y < SHORE + 5 or (y == SHORE + 5 and (x + y) % 2 == 0):
            return 'wat_far'
        if y < SHORE + 15 or (y == SHORE + 15 and (x + y) % 2 == 0):
            return 'wat'
        return 'wat_deep'

    def paint_lake_static(self):
        B = self.base
        for y in range(SHORE + 1, BANK):
            for x in range(W):
                self.put(B, x, y, self.lake_base_name(y, x))

    def paint_bank_static(self):
        B = self.base
        for x in range(W):
            lip = BANK + (1 if hsh(x // 5, 41) > 0.5 else 0)
            self.put(B, x, lip, 'earth')
            self.put(B, x, lip + 1, 'earth' if hsh(x, 45) > 0.5 else 'lawn_dk')
            for y in range(lip + 2, H):
                self.put(B, x, y, 'lawn' if (hsh(x // 2, y, 46) > 0.12) else 'lawn_dk')
            py = 189 + int(round(2.0 * math.sin(x / 55.0 + 0.6)))
            self.put(B, x, py - 1, 'lawn_dk')
            for y in range(py, py + 3):
                self.put(B, x, y, 'path')
            for y in range(py + 3, H):
                self.put(B, x, y, 'lawn_dk')
        # lavender beds below the promenade (ref-1): rounded mounds in two staggered rows, silver-grey
        # in late autumn. Cycle 2: widths 5-26 px drawn from a skewed spread, gaps 0-3 px, and three
        # tones per mound (pale / mid / dark) so the row reads as planted beds, not a tiled kerb.
        for row, y0 in enumerate((199, 206)):
            x = -6 + row * 6
            while x < W:
                u = hsh(x, row, 42)
                w = 5 + int(u * u * 21 + hsh(x, row, 43) * 4)
                hmax = 2 + row + int(hsh(x, row, 47) * 5)
                yb = y0 + int(hsh(x, row, 49) * 4) - 1
                tone = hsh(x, row, 48)
                hi, body = ('lav_hi', 'lav') if tone < 0.6 else (('lav_hi', 'lav_hi') if tone < 0.8
                                                                  else ('lav', 'lav'))
                lit_f = 0.4 + hsh(x, row, 44) * 0.4
                for xx in range(x, x + w):
                    f = (xx - x + 0.5) / w
                    hgt = int(round(hmax * math.sin(math.pi * f) ** 0.6))
                    if hgt > 1 and hsh(xx // 2, row, 50) > 0.72:
                        hgt += 1                 # tufted, bushy top (lavender stems)
                    for yy in range(yb - hgt, min(H, yb + 2)):
                        dtop = yy - (yb - hgt)
                        if dtop == 0 and f < lit_f + 0.2:
                            n = hi
                        elif dtop == 1 and f < lit_f:
                            n = hi
                        elif f > 0.78 and dtop > 1:
                            n = 'lawn_dk' if f > 0.9 else 'lav'
                        elif tone >= 0.8 and dtop > 2 and hsh(xx, yy, 45) > 0.6:
                            n = 'lawn_dk'        # dark mound: stems show through
                        else:
                            n = body
                        self.put(B, xx, yy, n)
                x += w - 2 + int(hsh(x, row, 46) * 4)

    # -------------------------------------------------------------- per frame ----
    def frame(self, t, night=False):
        B = bytearray(self.base)
        if night:
            mx, my = self.moonx, self.moony
            for y in range(my - 6, my + 7):
                for x in range(mx - 6, mx + 7):
                    d = math.hypot(x - mx, y - my)
                    if 3.2 < d <= 5.6 and (x + y) % 2 == 0:
                        self.put(B, x, y, 'moonring')
            for lx in self.lamps:                 # lamps light up (share the amber window entry)
                self.put(B, lx, SHORE - 1, 'lamp')
        self.mackerel(B, t)
        self.streak(B, t)
        self.plume(B, t)
        self.reflection(B, t, night)
        self.ripples(B, t, night)
        self.boat(B, t)
        self.reeds(B, t)
        self.maple(B, t)
        if not night:
            self.birds(B, t)
        return B

    def mackerel(self, B, t):
        """Cirrocumulus patch (ref-2, top left), cycle 2: a fixed field of ~20 separate cells of
        uneven size (3-9 px wide, 2-3 rows tall) on a jittered grid, biggest at the patch centre,
        thinning to 1-row flecks at the rim. Cells do not drift (one-way drift cannot loop); each
        cell breathes 1 px at its trailing end on its own clock, so the patch is alive and seamless."""
        cells = getattr(self, '_cells', None)
        if cells is None:
            cells = []
            r = 0
            y = 7
            while y < 46:
                x = 2 + int(hsh(r, 54) * 9)
                while x < 124:
                    m1 = 1.0 - ((x - 34) / 40.0) ** 2 - ((y - 20) / 13.0) ** 2
                    m2 = 1.0 - ((x - 80) / 36.0) ** 2 - ((y - 32) / 10.0) ** 2
                    m = max(m1, m2 * 0.85)
                    step = 7 + int(hsh(x, r, 55) * 8)
                    if m > 0.12 and hsh(x, r, 56) > 0.15:
                        w = 2 + int(m * 6 + hsh(x, r, 57) * 3)
                        h = 1 if m < 0.3 else (2 if (m < 0.6 or hsh(x, r, 58) > 0.6) else 3)
                        yy = y + int(hsh(x, r, 59) * 3) - 1
                        cells.append((x, yy, w, h, int(hsh(x, r, 60) * 4)))
                    x += step
                y += 4 + int(hsh(r, 53) * 3)
                r += 1
            self._cells = cells
        for i, (x0, y0, w, h, ph) in enumerate(cells):
            per = (2.0, 4.0, 8.0)[i % 3]
            grow = 1 if int(math.floor(t / per * 2 + ph * 0.5)) % 2 else 0
            for j in range(h):
                # rounded cell: top and bottom rows inset, lit top, body below, pale rim
                inset = 1 if (h == 3 and j != 1) or (h == 2 and j == 0) else 0
                xa = x0 + inset + (1 if j == h - 1 and h == 3 else 0)
                xb = x0 + w - inset + (grow if j == min(1, h - 1) else 0)
                for x in range(xa, xb):
                    if h == 1:
                        n = 'sky5' if (x - xa) in (0, xb - xa - 1) or w < 4 else 'cl_body'
                    elif j == 0:
                        n = 'cl_lit'
                    elif j == h - 1:
                        n = 'cl_body' if xa < x < xb - 1 else 'sky5'
                    else:
                        n = 'cl_lit' if x < xa + (xb - xa) // 2 else 'cl_body'
                    if NAMES[self.get(B, x, y0 + j)].startswith('sky'):
                        self.put(B, x, y0 + j, n)

    def plume(self, B, t):
        """Summit snow plume (guide 8, skies): 1 px particles blown east (left) by the westerly,
        stepping snow -> cloud -> pale sky as they age (no alpha); emission repeats every 8 s."""
        sky = {IDX['sky%d' % i] for i in range(6)}
        n = 110
        for k in range(n):
            t0 = k * LOOP_S / n + hsh(k, 111) * 0.15
            age = (t - t0) % LOOP_S
            life = 2.6 + hsh(k, 112) * 1.4
            if age >= life:
                continue
            x = int(math.floor(self.sx + 3 - hsh(k, 113) * 5 - age * (4.0 + hsh(k, 114) * 1.5)))
            y = int(math.floor(self.sy - 1 - hsh(k, 115) * 1.8 - age * (0.25 + hsh(k, 116) * 0.5)))
            n2 = 'sn_lit' if age < life * 0.35 else ('cl_body' if age < life * 0.7 else 'sky5')
            for dx in ((0, 1) if age < life * 0.7 else (0,)):
                if 0 <= x + dx < W and 0 <= y < H and B[y * W + x + dx] in sky:
                    self.put(B, x + dx, y, n2)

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
        for y in range(SHORE + 1, SHORE + 8):
            src = SHORE - (y - SHORE)
            off = int(round(math.sin(2 * math.pi * (t / 4.0 + y * 0.37))))
            for x in range(W):
                s = self.base[src * W + min(W - 1, max(0, x + off))]
                n = NAMES[s]
                if n.startswith('hill') or n in ('roof', 'fo', 'fo_dark'):
                    if (y - SHORE) % 3 != 0 or hsh((x + off) // 6, y, 61) > 0.45:
                        self.put(B, x, y, 'refl')
                elif n in ('wall', 'wall_sh', 'win') and y < SHORE + 6:
                    self.put(B, x, y, 'wat_far')
        if not night:
            return
        # lamp reflections: vertical broken streaks (night overlay)
        for lx in self.lamps:
            if hsh(lx, 64) < 0.45:
                continue
            ln = 3 + int(hsh(lx, 65) * 6)
            for y in range(SHORE + 2, SHORE + 2 + ln):
                if hsh(lx, y, 63) > 0.5:
                    off = 1 if math.sin(2 * math.pi * (t / 4.0 + y * 0.37)) > 0.7 else 0
                    self.put(B, lx + off, y, 'lampref')

    def ripples(self, B, t, night):
        # horizontal dashes; spacing and length grow toward the viewer (perspective)
        for y in range(SHORE + 2, BANK):
            depth = (y - SHORE) / float(BANK - SHORE)
            rng = R1 if depth < 0.45 else R2
            gap = 20 + int(depth * 26)
            dash = 4 + int(depth * 9)
            x = int(hsh(y, 71) * gap)
            while x < W:
                ln = max(2, dash + int((hsh(x, y, 72) - 0.5) * 4))
                ph = int(hsh(x, y, 73) * len(rng))
                for i in range(ln):
                    xx = x + i
                    if 0 <= xx < W and NAMES[self.get(B, xx, y)].startswith(('wat', 'refl')):
                        self.put(B, xx, y, rng[(i + ph) % len(rng)])
                x += ln + gap + int(hsh(x, y, 74) * gap)
        if not night:
            return
        # glitter path under the moon (night overlay, R3)
        mx = self.moonx
        for y in range(SHORE + 2, BANK):
            half = 1 + (y - SHORE) // 5
            for x in range(mx - half, mx + half + 1):
                if hsh(x, y, 75) > 0.5 and (y + x // 3) % 2 == 0:
                    self.put(B, x, y, R3[(x + int(hsh(y, 76) * 4)) % len(R3)])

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
            if 294 <= x <= 304:          # gap where the maple's trunk stands on the lawn
                x += 4
                continue
            h = 5 + int(hsh(k, 81) * 9)
            if hsh(k, 86) < 0.22:            # open gaps between clumps (no fence of tufts)
                x += 4 + int(hsh(k, 87) * 8)
                k += 1
                continue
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
                lean = (b - blades // 2) * 0.45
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
        """Momiji (Acer palmatum) at the right edge, ref-3: a wide, airy dome of small leaf
        clusters (wider than tall), scarlet, backlit at noon; limbs show through the gaps.
        Cluster groups sway 1 px on three clocks; the trunk is fixed."""
        def line(a, b, n, w=1):
            (x0, y0), (x1, y1) = a, b
            steps = max(abs(x1 - x0), abs(y1 - y0), 1)
            for i in range(steps + 1):
                x = int(round(x0 + (x1 - x0) * i / steps))
                y = int(round(y0 + (y1 - y0) * i / steps))
                for k in range(w):
                    self.put(B, x + k, y, n)
        line((300, 188), (296, 160), 'earth', 3)
        line((297, 160), (292, 148), 'earth', 2)
        for a, b in [((297, 160), (272, 150)), ((298, 158), (318, 146)), ((293, 150), (282, 136)),
                     ((295, 150), (306, 134)), ((280, 152), (262, 150))]:
            line(a, b, 'earth')
        cx, cy, rx, ry = 291, 143, 34, 17
        clocks = [(2.0, 0.1), (4.0, 0.6), (8.0 / 3.0, 0.3)]
        for i in range(70):
            a = hsh(i, 101) * 2 * math.pi
            rr = math.sqrt(hsh(i, 102))
            bx = int(round(cx + math.cos(a) * rx * rr))
            by = int(round(cy + math.sin(a) * ry * rr * (0.7 if math.sin(a) > 0 else 1.0)))
            if by > 158:
                continue
            r = 2 + int(hsh(i, 103) * 3)
            per, ph = clocks[i % 3]
            pose = (0, 1, 0, 0)[int(math.floor((t / per + ph + hsh(i, 104) * 0.25) * 4)) % 4]
            for yy in range(-r, r + 1):
                for xx in range(-r - 1, r + 2):
                    e = (xx / (r + 1.0)) ** 2 + (yy / (r * 0.7 + 0.3)) ** 2
                    if e > 1.0 or (e > 0.6 and hsh(bx + xx, by + yy, 92) > 0.65):
                        continue
                    x, y = bx + xx + pose, by + yy
                    up = (by - cy) / float(ry) + yy / float(r + 1) * 0.6
                    if up < -0.55:
                        n = 'ma_hi' if hsh(x, y, 93) > 0.25 else 'ma'
                    elif up > 0.45:
                        n = 'ma_dark'
                    else:
                        n = 'ma' if hsh(x, y, 94) > 0.18 else 'ma_hi'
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
