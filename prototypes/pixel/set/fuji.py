"""Mt. Fuji from Lake Kawaguchi (Oishi Park, north shore), the set's reference mountain, on pixlib.

November noon: snow cap to ~2,650 m with gully fingers, bare scoria, dark forest skirt; Kodachi/Funatsu on
the far shore grown in clusters; a scarlet Acer palmatum and silver grass (susuki) on the Oishi bank.
No evergreens around the lake. Night: crescent moon, stars, lit windows, street lamps and their streaks.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/fuji.py --out <dir> [--loop]
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, BAYER, BY, layer, put, stamp, rng, vnoise, Palette, blend_spec, paint_sky, paint_orb,
                    star_field, draw_stars, cloud_sprite, blit, Mountain, paint_hero, paint_band, make_lut,
                    paint_lake, waterline, Glitter, light_streaks, tree, house, draw_birds, save_still,
                    save_gif, seam_diff, seam_step, check_png, check_frame, mark, export_scene, widen_hairlines)
from pixlib.life import _crown

PEAK = 'fuji'
FRAME_MS, NF = 90, 72       # 6.5 s loop at 11.1 fps (GIF delays are whole centiseconds; 72 = 3 x 24-frame cycles)

PAL = {
    'noon': dict(
        sky=['#3a7fd0', '#4791dd', '#5da2e4', '#78b3ea', '#95c5ef', '#b3d6f2', '#cfe4f3'],
        sun='#fffbea',
        cloud=['#ffffff', '#e2ebf4', '#b9cadc', '#97adc8'],
        snow=['#f6f8fc', '#d5e0ef', '#aebfdb', '#8e9fc6'],
        rock=['#8389b2', '#6c739e', '#5b628c', '#4b5279'],
        forest=['#4d6680', '#3f566f', '#33485f', '#283a4f'],
        hill=['#5b6f6a', '#4c5d5a', '#3e4d4c', '#313e3f'],
        hillwarm=['#a0704f', '#8b6a58', '#6f7350'],
        roof=['#4a5772', '#2f3850'], wall=['#e4e0d4', '#bdbab3', '#8d8d93', '#5d6170'],
        win='#6c7a90', lamp='#6c7a90',
        water=['#a8c9e6', '#7fb0dc', '#5b95c9', '#4a83b9', '#3c70a6', '#305e91', '#264d7c'],
        glint='#ffffff',
        bank=['#7d7a4a', '#626238', '#4a4c2c', '#35381f', '#252817'],
        susuki=['#efe3c0', '#d6c597', '#ad9a6c'], reed=['#6e6a40', '#4d4b2c'],
        maple=['#f0874a', '#d9542e', '#b53a26', '#86281f', '#5a1d1b'], trunk=['#4a3428', '#2e211b'],
        bird='#2b3446', hiker='#ff6b3d', trail='#b8b6c8', star='#ffffff', star2='#ffffff',
    ),
    'night': dict(
        sky=['#04070f', '#070c1b', '#0b1328', '#101b37', '#162447', '#1e2f56', '#283c66'],
        sun='#f1edd8',
        cloud=['#6f7ea6', '#56648d', '#414e76', '#2f3a5c'],
        snow=['#c9d5f0', '#a1afd6', '#7987b5', '#5a6795'],
        rock=['#3f4670', '#353b62', '#2c3255', '#242947'],
        forest=['#222c44', '#1c253b', '#161e32', '#111829'],
        hill=['#1a2232', '#151c2a', '#111723', '#0d121c'],
        hillwarm=['#2a2230', '#241f2c', '#1c2226'],
        roof=['#1b2236', '#10141f'], wall=['#4a4f62', '#3a3f52', '#2d3244', '#23283a'],
        win='#ffcf6e', lamp='#ffaf52',
        water=['#3b4f80', '#2c3d6a', '#223259', '#1b2a4c', '#152241', '#101b36', '#0b142a'],
        glint='#f1edd8',
        bank=['#2a2d2a', '#202420', '#191c19', '#121512', '#0b0d0b'],
        susuki=['#8f90a0', '#6c6e80', '#4b4d5e'], reed=['#1d211c', '#141712'],
        maple=['#5a2a34', '#4a222d', '#3a1c27', '#2c1620', '#1f1018'], trunk=['#17121a', '#0f0c12'],
        bird='#9aa6c8', hiker='#fff0be', trail='#3d4566', star='#fff8e6', star2='#9aa6c8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00', 'dawn': '06.00'}

# Dawn keyframe: a calm November sunrise (the sun rises out of frame to the left, east); the snow cap
# catches pink-orange first light, the lake is near-mirror calm (the famous morning reflection).
PAL['dawn'] = blend_spec(PAL['noon'], PAL['night'], 0.45, tint='#ff9a78', tint_amt=0.12)
PAL['dawn'].update(
    sky=['#2b3a6e', '#3d4a80', '#5a5f93', '#7d72a0', '#a685a6', '#d19ba2', '#f0b99e'],
    sun='#ffe2b0', glint='#ffd9a8',
    snow=['#ffd6c4', '#e6b2b4', '#a08cad', '#7a6e98'],
    cloud=['#ffd2b4', '#e8a8a4', '#a885a0', '#7a6688'],
    win='#ffcf6e', lamp='#ffaf52', star='#fff8e6', star2='#c0b0c8', bird='#3a3048',
)


def crater_rim(ridge):
    """Fuji's top seen from Lake Kawaguchi is a short level crater rim (ref-1: the flat top is ~8 % of the
    cone's width at the forest line), not a rounded dome: level the app ridge over 21 columns at the summit row
    with one low 1-px rise toward the west end (Kengamine, right from the north shore), and steepen the shoulders
    into it (concave cone). Two equal bumps read as ears."""
    r = np.array(ridge, dtype=float)
    for x in range(145, 166):
        r[x] = 64.4
    for x in (160, 161, 162, 163):
        r[x] = 63.4
    for x, v in ((144, 65.0), (143, 65.9), (142, 66.8), (141, 67.6), (140, 68.5),
                 (166, 65.5), (167, 66.5), (168, 67.5), (169, 68.6), (170, 69.8), (171, 71.0)):
        r[x] = v
    return r


class Fuji:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.dawn = dawn = tod == 'dawn'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'forest'}])
        self.M = M = Mountain(PEAK)
        self.wy = wy = M.water_y                                    # 151: the far shore
        # sky: flat bands, title area (upper left) calm: no dither above row 70
        self.sky = layer()
        paint_sky(P, self.sky, wy, calm=70)
        self.orb = (262, 24, 4.6) if night else (276, 11, 5.5)
        if not dawn:                                                # at dawn the sun is out of frame (east)
            paint_orb(P, self.sky, *self.orb, crescent=night)
        self.skyset = set(P.ramp('sky'))
        # Fuji (fuji.json layer 2), November snow line 2,700 m, scoria to the treeline 2,300 m, forest skirt
        self.fuji = layer()
        self.fmask = np.zeros((H, W), dtype=np.uint8)
        paint_hero(P, self.fuji, self.fmask, M, wy,
                   zones=[('snow', 2700, 260), ('rock', 2300, 200), ('forest', -1e9, 0)],
                   light='left' if dawn else 'back', base_elev=830, fingers=700, ridge=crater_rim(M.hero))
        # the radial gullies converge to 1-px vertical lines under the summit (hairline measure): 2 px wide
        widen_hairlines(self.fuji, mask=self.fmask.astype(bool))
        # clouds: hard-edged irregular cumulus, all at their real height (below ~3,000 m over the
        # Kofu side, fair-weather cumulus high in the sky), the summit left clear (ref-2)
        r = rng(19)
        self.clouds = []
        for (x, y, w, h, band) in ((196, 24, 44, 16, 'back'), (268, 56, 26, 9, 'back'),
                                   (106, 106, 44, 14, 'flank'), (86, 114, 20, 8, 'flank')):
            self.clouds.append(dict(x=x, y=y, band=band, spr=cloud_sprite(P, r, w, h)))
        self.shore = layer()
        self.lights = []
        self.paint_far_shore()
        self.edge = waterline(P, night=night)
        self.edge_post = np.full(W, -1, dtype=np.int16)
        for dx0, dl in ((22, 5), (64, 4), (104, 6), (150, 3), (187, 4)):     # jetties of the town clusters
            for x in range(dx0, dx0 + dl):
                self.edge[x] = P('wall', 1) if not night else P('wall', 3)
            self.edge_post[dx0 + dl - 1] = P('roof', 1)
            self.edge_post[dx0] = P('roof', 1)
        self.make_foreground()
        self.lut = make_lut(P, ['water', 'snow', 'rock', 'forest', 'hill'])
        self.glitter = Glitter(P, self.orb[0], wy + 3, H - 16, n=34 if not night else 22, seed=1000)
        self.stars = star_field(5, 120, 125)

    # ------------------------------------------------------------ far shore
    def paint_far_shore(self):
        """Wooded knolls (layer 3) in muted autumn, Kodachi/Funatsu grown in clusters up the knolls."""
        P, night, img, wy = self.P, self.night, self.shore, self.wy
        hill, warm = P.ramp('hill'), P.ramp('hillwarm')
        trunk = P.ramp('trunk')
        r = rng(41)
        top = np.minimum(self.M.ridges[3], wy - 2)
        paint_band(P, img, top, wy, 'hill', seed=53)
        for x in range(0, W, 3):                                   # crowns along the canopy, autumn in clumps
            if r.random() < 0.5:
                continue
            cy = top[x] + 1 + r.random() * 3
            if cy > wy - 3:
                continue
            autumn = math.sin(x * 0.07) + r.random() * 0.8 > 1.0    # warm crowns gather in a few stands
            rmp = [warm[int(r.random() * 3)], hill[1], hill[2]] if autumn else [hill[0], hill[1], hill[2]]
            _crown(img, x + r.random() * 2, cy, (2.2 if autumn else 1.6) + r.random() * 1.6, 1.5 + r.random(), rmp, r)
        for _ in range(60):                                        # lakeside broadleaf trees, some overhanging
            tx = r.random() * W
            _crown(img, tx, wy - 1.5 - r.random() * 2, 1.8 + r.random() * 1.6, 1.5 + r.random(),
                   [warm[int(r.random() * 2)] if r.random() < 0.45 else hill[1], hill[2], hill[3]], r)
        base = wy - 2
        clusters = [(8, 30), (50, 24), (88, 34), (136, 18), (178, 12)]
        for cx0, size in clusters:
            tiers = 3 if size > 20 else 2
            for tier in range(tiers - 1, -1, -1):
                b = base - tier * 3
                inset = tier * 3
                if tier > 0:                                         # lane first, broken by trees
                    for xx in range(cx0 + inset - 1, cx0 + size - inset + 1):
                        if r.random() < 0.75:
                            put(img, xx, b + 1, P('wall', 1) if not night else P('wall', 3))
                for _ in range(max(1, size // 10)):                  # trees in the gaps, behind houses
                    tx = cx0 + inset + r.random() * (size - 2 * inset)
                    _crown(img, tx, b - 2.5, 1.3 + r.random(), 1.4 + r.random() * 0.6,
                           [warm[0] if r.random() < 0.3 else hill[1], hill[2], hill[3]], r)
                xx = cx0 + inset + int(r.random() * 2)
                while xx < cx0 + size - inset - 3:
                    w = 3 + int(r.random() * 3)
                    if r.random() < 0.85:
                        house(img, xx, b, w, 2, P, roof='hip' if r.random() < 0.7 else 'gable', night=night,
                              lights=self.lights, r=r)
                    xx += w + 1 + int(r.random() * 2)
            if cx0 < 130:                                            # one ryokan/hotel per east cluster
                hw = 6 + int(r.random() * 3)
                hx = cx0 + 2 + int(r.random() * max(1, size - hw - 4))
                house(img, hx, base, hw, 6 + int(r.random() * 3), P, roof='hip', walls=('wall', 1, 2),
                      night=night, lights=self.lights, r=r, storeys=True, win_p=0.7)
        # western hamlets: a pair or a lone farmhouse set back among the trees, never evenly spaced
        for sx, n, back in ((201, 2, 1), (236, 1, 0), (262, 2, 2), (301, 1, 1)):
            xx = sx
            for _ in range(n):
                w = 3 + int(r.random() * 2)
                house(img, xx, base - back, w, 2, P, roof='hip' if r.random() < 0.6 else 'gable', night=night,
                      lights=self.lights, r=r)
                xx += w + 2
        if night:
            for xx in range(6, 300, 7):
                if r.random() < 0.7 and (xx < 190 or r.random() < 0.3):
                    put(img, xx, base + 1, P('lamp'))
                    self.lights.append((xx, base + 1))
        for x0, w in ((34, 5), (75, 4), (124, 6), (162, 5), (214, 8), (240, 6), (268, 7), (296, 5)):
            for xx in range(x0, x0 + w):
                img[wy - 1, xx] = -2                                 # inlets: lake reaches into the shore

    # ------------------------------------------------------------ Oishi Park bank
    def make_foreground(self):
        P = self.P
        bank = P.ramp('bank')
        r = rng(71)
        nz = vnoise(83)
        fg = layer()
        bt = np.zeros(W, dtype=int)
        for x in range(W):
            t = 191 + int(round((nz(x * 0.05) - 0.5) * 5 + (nz(x * 0.23 + 40) - 0.5) * 2))
            if x < 70:
                t -= int((70 - x) * 0.06)
            bt[x] = t
            for y in range(t, H):
                d = y - t
                k = 0 if d == 0 else 1 if d < 3 else 2 if d < 7 else 3
                if 5 <= d <= 7 and BAYER[y & 3][x & 3] > 0.5:       # one dithered seam, not a textured bank
                    k = 3
                fg[y, x] = bank[k]
        # kochia (summer cypress) on the Oishi beds: rounded bushes in loose rows, faded rust-red in
        # November (notes.md), lit top-left, each standing on the bank
        maple_r = P.ramp('maple')
        x0 = 88
        while x0 < 236:
            cx = x0
            x0 += 7 + int(r.random() * 10)
            bw = 4 + int(r.random() * 4)
            bh = 2 + int(r.random() * 2)
            gy = bt[min(W - 1, cx + bw // 2)] + 3 + (1 if r.random() < 0.35 else 0)
            for dx in range(bw):
                u = (dx + 0.5) / bw
                hh = max(1, int(round(bh * math.sin(math.pi * u) ** 0.6)))
                for k in range(hh):
                    c = maple_r[2] if (k == hh - 1 and u < 0.5) else maple_r[3] if k > 0 else maple_r[4]
                    fg[gy - k, cx + dx] = c
        trunk = P.ramp('trunk')
        tx = 14
        for y in range(150, bt[tx] + 1):
            for dx in ((0, 1, 2) if y > 170 else (0, 1)):
                fg[y, tx + dx] = trunk[0] if dx == 0 else trunk[1]
        for (bx, by, ex, ey) in ((15, 170, 30, 151), (14, 163, 0, 150), (15, 158, 26, 140), (14, 150, 4, 139),
                                 (15, 146, 15, 130), (15, 168, 6, 159)):
            for s in range(24):
                f = s / 23
                fg[int(by + (ey - by) * f), int(bx + (ex - bx) * f)] = trunk[1]
        maple = P.ramp('maple')
        crown = layer()
        clumps = []
        for cx, cy, rx, ry in ((15, 129, 10, 3.6), (9, 138, 17, 3.8), (17, 139, 15, 3.6), (6, 148, 19, 3.8),
                               (26, 150, 13, 3.4), (12, 157, 12, 3)):
            for _ in range(int(rx * 1.4)):
                a = r.random() * 2 * math.pi
                d = math.sqrt(r.random())
                clumps.append((cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d * 0.8, 1.6 + r.random() * 1.6))
        clumps.sort(key=lambda c: c[1])
        for (lx, ly, lr) in clumps:
            for y in range(int(ly - lr) - 1, int(ly + lr) + 2):
                for x in range(int(lx - lr * 1.3) - 1, int(lx + lr * 1.3) + 2):
                    if not (0 <= x < W and 0 <= y < H):
                        continue
                    nx, ny = (x + 0.5 - lx) / (lr * 1.3), (y + 0.5 - ly) / lr
                    dd = nx * nx + ny * ny
                    if dd > 1:
                        continue
                    v = ny * 0.75 + nx * 0.35 + 0.15 * (ly - 128) / 26
                    k = 0 if v < -0.45 else 1 if v < 0.05 else 2 if v < 0.5 else 3
                    if dd > 0.55 and ny > 0.3:
                        k = 3
                    crown[y, x] = maple[min(4, k)]
        # airy crown: holes of 2x1 / 2x2 clusters (never single-pixel speckle)
        for _ in range(26):
            hx, hy = int(r.random() * 40), 128 + int(r.random() * 28)
            if crown[hy, hx] >= 0 and crown[hy, hx] != maple[0]:
                for ddx in (0, 1):
                    crown[hy, min(W - 1, hx + ddx)] = -1
        blades = []
        # susuki and reeds grow in clumps (taller at the frame edges, framing the view), never an even comb
        nclumps = 0
        while nclumps < 34:
            x0 = r.random() * W
            edge = x0 < 80 or x0 > 230
            if not edge and r.random() < 0.55:
                continue
            nclumps += 1
            ch = (8 + r.random() * 9) if edge else (4 + r.random() * 5)
            reedy = r.random() < 0.3
            for _ in range(4 + int(r.random() * 6)):
                x = int(round(x0 + (r.random() - 0.5) * 7))
                if not 0 <= x < W:
                    continue
                h = max(3, int(round(ch * (0.6 + r.random() * 0.5))))
                blades.append(dict(x=x, base=bt[x] + 1 + int(r.random() * 3), h=h,
                                   ph=x0 * 0.08 + r.random() * 0.6, plume=(not reedy) and r.random() < 0.6,
                                   reed=reedy))
        blades.sort(key=lambda b: b['base'])
        self.fg, self.crown, self.blades, self.bank_top = fg, crown, blades, bt

    # ------------------------------------------------------------ frame
    def frame(self, fi):
        P, night, wy, M = self.P, self.night, self.wy, self.M
        ph = 2 * math.pi * fi / NF
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.minimum(M.hero, wy).astype(int), sky=self.skyset)
        mark('stars', img)
        for c in self.clouds:            # stationary cumulus (orographic, ref-2): no sway, no drift
            if c['band'] == 'back':
                blit(img, c['spr'], c['x'], c['y'])
        mark('clouds-back', img)
        stamp(img, self.fuji)
        mark('hero', img)
        for c in self.clouds:
            if c['band'] == 'flank':
                blit(img, c['spr'], c['x'], c['y'])
        mark('cloud-flank', img)
        # trail dots and the climber (progress fixed in a still)
        for i, (x, y, vis, pp) in enumerate(M.trail):
            if i % 3 == 0 and vis and 0 <= int(x) < W and 0 <= int(y) < wy and self.fmask[int(round(y)), int(round(x))]:
                if int(img[int(round(y)), int(round(x))]) not in P.ramp('cloud'):
                    img[int(round(y)), int(round(x))] = P('trail')
        hx, hy = (int(round(v)) for v in M.trail_point(0.55))
        img[hy - 1, hx] = P('hiker')
        img[hy, hx] = P('hiker') if not night else P('trail')
        if night and (fi // 6) % 4 != 3:
            img[hy - 1, hx + 1] = P('hiker')
        mark('trail', img)
        stamp(img, self.shore)
        img[self.shore == -2] = P.ramp('water')[4]
        mark('far', img)
        draw_birds(img, P('bird'), fi, NF, 40, ymax=wy)
        mark('birds', img)
        upper = img.copy()
        upper[self.shore == -2] = P.ramp('water')[4]
        if self.dawn:                     # near-mirror calm morning lake, no sun glitter (sun out of frame)
            paint_lake(P, img, upper, wy, self.lut, fi, NF, edge=self.edge, night=False, calm=22, shimmer=0.2,
                       shimmer_grow=0.04)
        else:
            paint_lake(P, img, upper, wy, self.lut, fi, NF, edge=self.edge, night=night, calm=9, shimmer_grow=0.1)
        d = self.edge_post >= 0
        img[wy + 1, d] = self.edge_post[d]
        mark('water-detail', img)
        if not self.dawn:
            self.glitter.draw(img, fi)
        mark('glitter', img)
        if night:
            light_streaks(P, img, self.lights, wy, fi, NF)
        else:                             # a bass boat at anchor, bobbing 1 px (ref-2)
            bob = 1 if math.sin(ph * 2) > 0.3 else 0
            bx, by = 214, 167 + bob
            for x in range(bx, bx + 7):
                img[by, x] = P('wall', 0)
                img[by + 1, x] = P('roof', 1)
            img[by, bx + 6] = P('wall', 1)
            for x in range(bx + 1, bx + 6):
                img[by + 2, x] = P('water', 6)
            img[by - 1, bx + 2] = P('roof', 1)
            img[by - 1, bx + 3] = P('hiker')
            img[by - 2, bx + 3] = P('trunk', 0)
        mark('light-streaks' if night else 'boat', img)
        stamp(img, self.fg)
        mark('foreground', img)
        cs = int(round(0.6 * math.sin(ph * 2)))
        ys, xs = np.nonzero(self.crown >= 0)
        for y, x in zip(ys, xs):
            put(img, x + (cs if y < 140 else 0), y, self.crown[y, x])
        mark('maple-crown', img)
        sus, reed, bank = P.ramp('susuki'), P.ramp('reed'), P.ramp('bank')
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
        mark('grass', img)
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--loop', action='store_true')
    ap.add_argument('--gif', default=None, help='path for the day loop GIF (default <out>/b-pixel-fuji-loop.gif)')
    ap.add_argument('--export', default=None, help='also write the app layer folder (summit-pixel-layers/1) here')
    ap.add_argument('--check', action='store_true', help='with --export: recompose every loop frame from the files')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.export:
        res = export_scene(lambda tod: Fuji(tod), {'noon': 'noon', 'night': 'night', 'dawn': 'dawn'}, a.export,
                           NF, FRAME_MS, phases={'night': 'night', 'blue': 'night', 'dawn': 'dawn',
                                                 'goldenAM': 'dawn', 'day': 'noon', 'goldenPM': 'noon',
                                                 'dusk': 'noon'}, check=a.check)
        print('export', a.export, 'differing pixels per set (recomposed from the files):', res)
    stats = {}
    for tod in ('noon', 'night', 'dawn'):
        sc = Fuji(tod)
        f0 = sc.frame(0)
        app, nat = save_still(sc.P, f0, a.out, PEAK, HOURS[tod])
        stats[tod] = dict(check_frame(sc.P, f0), **check_png(app, sc.P), raw_entries=sc.P.raw_entries)
        if a.loop and tod != 'dawn':
            frames = [sc.frame(fi) for fi in range(NF)]
            seam = sc.frame(NF)
            stats[tod]['seam_pixels'] = seam_diff(frames, seam)
            stats[tod]['seam_step'] = seam_step(frames)
            stats[tod]['colours_in_loop'] = len(set(np.unique(np.array(frames)).tolist()))
            suffix = '' if tod == 'noon' else '-night'
            save_gif(sc.P, frames, a.gif if (a.gif and tod == 'noon') else os.path.join(a.out, f'b-pixel-fuji{suffix}-loop.gif'), frame_ms=FRAME_MS)
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
