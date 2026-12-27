"""Denali (6,190 m) from Reflection Pond by Wonder Lake (713 m), detailed pixel art, Track B set.

Late August (the scene note): the massif white above the brown-grey foothills, the braided McKinley River's gravel
bar, red and gold shrub tundra with thin black spruce, and the pond mirroring the whole massif (ref-1).
Noon and a designed moonlit night. Native 320x205, one indexed palette per time of day, shown x4.
Profile traced from ref-1 (the exact viewpoint), scaled 1.25x about the summit for the app's narrower view.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/denali.py --out <dir> [--loop]
"""
import json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixlib                    # noqa: E402
from pixlib import W, H, rng, vnoise, put, Palette, paint_sky, paint_orb, star_field, draw_stars, \
    cloud_sprite, blit, make_lut, paint_lake, waterline, draw_birds, tree   # noqa: E402

PEAK = 'denali'
FPS, LOOP_S = 10, 6
NF = FPS * LOOP_S
WY = 134                      # the pond's waterline row

PAL = {
    'day': dict(
        sky=['#2f6cc0', '#3c7bcb', '#4c8bd4', '#629bdc', '#7aaee3', '#98c2ea'],
        cloud=['#ffffff', '#e3eaf3', '#bccadb', '#98abc4'],
        snow=['#fbfcfe', '#e2eaf4', '#bccbe1', '#93a6c8'],         # sunlit snow -> blue-grey basins
        rock=['#6d6870', '#4f4b55', '#38353f'],                     # dark ribs on the steep faces
        hfar=['#a09aa8', '#857f90', '#6c6779'],                     # far foothills: grey-violet
        hill=['#9c7a5c', '#80624a', '#664e3d', '#4f3d32'],          # near foothills: brown/rust
        gravel=['#c9c3b6', '#a7a196'],                              # McKinley River bar
        flat=['#7d7a46', '#666539', '#4f512e'],                     # far taiga flats (green-brown)
        red=['#c4502e', '#9c3a24', '#6f2a1c'],                      # dwarf birch, bearberry
        gold=['#e0b43c', '#b88a2a'],                                # willow
        grass=['#b9c46a', '#8f9a4e'],                               # sedge at the shore
        spruce=['#3a4630', '#283224', '#1b2219'],
        water=['#b0cbe6', '#86aed8', '#6795c6', '#4f80b5', '#3e6ca0', '#305a8b', '#244874'],
        bird='#2a2a30', moon='#fffbea', star='#ffffff', star2='#ffffff', glint='#ffffff',
    ),
    'night': dict(
        sky=['#03060f', '#060c1c', '#0a132b', '#0f1b3a', '#152449', '#1d2f58'],
        cloud=['#6f7ca2', '#56628a', '#414c72', '#2f385a'],
        snow=['#d5def2', '#aab8db', '#7f8dbb', '#5d6a9a'],          # moonlit snow, cool
        rock=['#2c3150', '#23273f', '#1a1d30'],
        hfar=['#353a5c', '#2a2f4d', '#22263f'],
        hill=['#272a3e', '#1f2233', '#181a28', '#121420'],
        gravel=['#4a5170', '#3a405c'],
        flat=['#1b1f26', '#161a20', '#11141a'],
        red=['#2e1d24', '#24171d', '#1a1116'],
        gold=['#35302a', '#2a2620'],
        grass=['#2c3328', '#222820'],
        spruce=['#0f1310', '#0b0e0c', '#070908'],
        water=['#3d5384', '#2e4170', '#23345e', '#1b2a4e', '#152242', '#101b36', '#0b142a'],
        bird='#8d97b8', moon='#f6f1dc', star='#fff8e6', star2='#8f9cc4', glint='#f6f1dc',
    ),
}
HOURS = {'day': '12.00', 'night': '21.00'}

# ref-1 traced: photo (x, y) of the skyline, 960x740 frame; mapped to native by 1.25 x 1/3 about the summit
REF1 = [(-100, 345), (0, 330), (40, 318), (110, 300), (125, 300), (150, 312), (200, 322), (230, 300), (260, 292),
        (300, 305), (345, 312), (360, 295), (390, 280), (420, 265), (440, 262), (470, 255), (520, 240),
        (555, 232), (575, 236), (590, 240), (610, 239), (625, 242), (660, 262), (700, 285), (740, 305),
        (790, 330), (800, 338), (850, 345), (885, 336), (900, 334), (940, 332), (1060, 345)]
S = 0.4167
SUMX, SUMY = 188, 46


def to_native(px, py):
    return SUMX + (px - 555) * S, SUMY + (py - 232) * S


MASSIF = [to_native(*p) for p in REF1]
# local tops the spurs fan from (native): left peaks, the North-west buttress, South Peak, North Peak, right
TOPS = [to_native(*p) for p in ((118, 300), (260, 292), (360, 295), (440, 262), (555, 232), (610, 239),
                               (900, 334))]
# foothills (ref-1: grey-violet far ridges, rust-brown near ridges with snow streaks in gullies)
HFAR = [(-5, 104), (20, 100), (45, 97), (70, 101), (95, 98), (118, 103), (150, 100), (175, 104), (205, 101),
        (235, 99), (260, 102), (290, 97), (325, 100)]
HNEAR = [(-5, 108), (25, 104), (55, 108), (80, 105), (105, 110), (130, 107), (160, 111), (200, 109),
         (240, 111), (270, 106), (300, 109), (325, 107)]


def ridge(pts, jitter, seed, freq):
    xs = np.arange(W) + 0.5
    px, py = zip(*pts)
    y = np.interp(xs, px, py)
    n = vnoise(seed)
    return y + (n(xs * freq) - 0.5) * jitter


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'spruce'}, {'snow', 'cloud'}, {'hill', 'red'},
                                                    {'flat', 'spruce'}])
        img = np.zeros((H, W), dtype=np.int16)
        paint_sky(P, img, 100, calm=70)
        self.skyset = set(P.ramp('sky'))
        if night:     # a waxing moon high over Foraker's side, outside the title corner
            paint_orb(P, img, 286, 22, 4.6, crescent=True, colour='moon')
        r = rng(19)
        # fair-weather cumulus high on the right (none in the title corner), and the cloud belt low on the
        # massif's flanks with the summit clear (notes): standing still, they are orographic
        self.clouds_back = [(cloud_sprite(P, r, 46, 11), 232, 14), (cloud_sprite(P, r, 28, 8), 292, 34)]
        self.clouds_belt = [(cloud_sprite(P, r, 38, 8), 8, 82), (cloud_sprite(P, r, 30, 7), 252, 86),
                            (cloud_sprite(P, r, 22, 6), 92, 86)]
        for spr, x, y in self.clouds_back:
            blit(img, spr, x, y)
        self.base = img
        self.paint_massif()
        for spr, x, y in self.clouds_belt:
            blit(self.base, spr, x, y)
        self.paint_foothills()
        self.paint_lowland()
        self.paint_shore()
        self.stars = star_field(71, n=110, ymax=96) if night else []
        self.lut = make_lut(P, ['water', 'snow', 'rock', 'hfar', 'hill', 'spruce', 'sky', 'cloud', 'red'],
                            tint_step=4, mix=0.35, dark=0.9)
        self.edge = waterline(P, night=night)

    # ---------------------------------------------------------------- the massif
    def paint_massif(self):
        P, img = self.P, self.base
        snow, rock = P.ramp('snow'), P.ramp('rock')
        top = ridge(MASSIF, 1.0, 5, 0.7)
        self.top = top
        jit = vnoise(6)
        sl = vnoise(7)
        mask = np.zeros((H, W), bool)
        for x in range(W):
            t = int(math.ceil(top[x]))
            # the nearest top (by x) owns the column's spurs
            tx, ty = min(TOPS, key=lambda p: abs(p[0] - x) + 0.6 * p[1])
            for y in range(max(0, t), 112):
                mask[y, x] = True
                d = y - t
                ang = math.degrees(math.atan2(x + 0.5 - tx, max(1.0, y + 0.5 - ty + 3)))
                ang += (jit(y * 0.3 + x * 0.04) - 0.5) * 9
                # broad facets: 22-degree sectors, lit (left-facing, east light in ref-1) / shade alternate
                sec = int(math.floor((ang + 200) / 22))
                k = 0 if sec % 2 == 0 else 1
                if d > 18:
                    k += 1                              # the lower walls and basins sit in blue-grey shade
                if d > 34:
                    k = min(3, k + 1)
                img[y, x] = snow[min(3, k)]
        # rock: short dark ribs on the steepest faces (Wickersham Wall, the Peters / Muldrow headwalls) and
        # broken rock low on the massif where the snow thins above the foothills
        ribs = [(150, 66, 12, -0.25), (160, 60, 16, -0.15), (171, 56, 14, 0.05), (206, 58, 14, 0.2),
                (214, 62, 18, 0.3), (228, 70, 12, 0.45), (120, 74, 10, -0.35), (60, 78, 10, -0.2),
                (78, 80, 9, 0.2), (250, 80, 10, 0.4), (182, 70, 10, 0.0), (196, 66, 12, 0.1)]
        for (x0, y0, ln, s) in ribs:
            for i in range(ln):
                yy = y0 + i
                xx = int(round(x0 + i * s + (sl(i * 0.4 + x0) - 0.5) * 1.5))
                w = 2 if i < ln - 2 else 1
                for dx in range(w + (1 if i > ln // 3 else 0)):
                    if 0 <= xx + dx < W and mask[yy, xx + dx]:
                        img[yy, xx + dx] = rock[0] if dx == 0 else rock[1]
        bot = vnoise(8)
        for x in range(W):
            sy = 96 + bot(x * 0.12) * 6
            for y in range(int(sy), 112):
                if mask[y, x] and bot(x * 0.5 + y * 0.9) > 0.45:
                    img[y, x] = rock[1] if bot(x * 0.3 + 20) > 0.5 else rock[2]
        self.mask = mask
        pixlib.despeckle(img, mask)

    # ---------------------------------------------------------------- foothills and glaciers
    def paint_foothills(self):
        P, img = self.P, self.base
        hf, hn, snow = P.ramp('hfar'), P.ramp('hill'), P.ramp('snow')
        jit = vnoise(31)
        far = ridge(HFAR, 2.0, 32, 0.35)
        near = ridge(HNEAR, 2.0, 33, 0.3)
        # the Muldrow / Peters glacier tongues: white rivers out between the foothills (drawn under them)
        for gx, gw in ((128, 9), (232, 7)):
            for y in range(92, 112):
                half = gw * (1 - (y - 92) / 26)
                for x in range(int(gx - half), int(gx + half) + 1):
                    if 0 <= x < W and y > self.top[x]:
                        img[y, x] = snow[1] if x < gx else snow[2]
        hpk = [p for p in HFAR] + [p for p in HNEAR]
        for x in range(W):
            # far grey-violet foothills: lit / shade facets by their own spurs, snow streaks in the gullies
            t = int(math.ceil(far[x]))
            px, py = min(HFAR, key=lambda p: abs(p[0] - x))
            for y in range(t, 113):
                d = y - t
                lit = (x < px) == (jit(y * 0.2 + x * 0.1) < 0.75)
                k = 0 if (lit and d < 6) else 1
                if d > 7:
                    k = 2 if not lit else 1
                img[y, x] = hf[k]
            # snow in the gullies: 2 px wide streaks from near the crest down (late-August remnants)
            if (x * 37 + 11) % 23 < 2 and t < 103:
                ln = 3 + (x * 13) % 4
                for y in range(t + 2, t + 2 + ln):
                    img[y, x] = snow[2]
            # near rust-brown foothills
            t2 = int(math.ceil(near[x]))
            qx, qy = min(HNEAR, key=lambda p: abs(p[0] - x))
            for y in range(t2, 115):
                d = y - t2
                lit = x < qx
                k = (0 if lit else 1) if d < 3 else (1 if lit else 2)
                if d > 6:
                    k = 3 if not lit else 2
                img[y, x] = hn[k]
        pixlib.despeckle(img, np.ones((H, W), bool))

    # ---------------------------------------------------------------- lowland: gravel bar, taiga flats
    def paint_lowland(self):
        P, img = self.P, self.base
        gr, fl, sp = P.ramp('gravel'), P.ramp('flat'), P.ramp('spruce')
        wt = P.ramp('water')
        n = vnoise(41)
        for x in range(W):
            # the braided McKinley River: a pale bar 2-3 px tall with silty channels
            for y in range(112, 115):
                v = n(x * 0.09)
                if v < 0.18:
                    img[y, x] = fl[1]                   # a vegetated island breaks the bar
                elif y == 113 and n(x * 0.3 + 50) > 0.62:
                    img[y, x] = wt[2]                   # a channel
                else:
                    img[y, x] = gr[0] if y < 114 else gr[1]
            for y in range(115, 125):
                d = y - 115
                k = 0 if d < 3 + n(x * 0.07 + 9) * 3 else 1
                img[y, x] = fl[k]
        # thin black / white spruce in loose groups on the flats (ref-2): narrow spires 3-5 px
        r = rng(43)
        groups = [(20, 6), (48, 4), (96, 7), (150, 5), (176, 3), (214, 6), (262, 5), (300, 4)]
        for gx, cnt in groups:
            for i in range(cnt):
                x = int(gx + (r.random() - 0.5) * 16)
                b = 118 + int(r.random() * 5)
                h = 3 + int(r.random() * 3)
                for k in range(h):
                    put(img, x, b - k, sp[1] if k < h - 1 else sp[0])
                if h > 4:
                    put(img, x + 1, b - 1, sp[2])
        self.base = img

    # ---------------------------------------------------------------- the far shore of the pond
    def paint_shore(self):
        P, img = self.P, self.base
        red, gold, gr, sp, fl = P.ramp('red'), P.ramp('gold'), P.ramp('grass'), P.ramp('spruce'), P.ramp('flat')
        n = vnoise(51)
        # shrub tundra bank: rounded dwarf-birch (red) and willow (gold) crowns in bands, sedge strip at the edge
        r = rng(52)
        x = -4
        bushes = []
        while x < W + 4:
            w = 5 + int(r.random() * 9)
            kind = 'gold' if r.random() < 0.3 else 'red'
            hgt = 3 + r.random() * 3
            bushes.append((x, w, kind, hgt))
            x += int(w * (0.6 + r.random() * 0.3))
        for y in range(122, WY):
            for xx in range(W):
                img[y, xx] = red[2] if y > 128 else fl[2]
        for (x0, w, kind, hgt) in bushes:
            ramp = red if kind == 'red' else gold
            base = 129
            for xx in range(x0, x0 + w):
                u = (xx + 0.5 - x0) / w * 2 - 1
                top = base - hgt * math.sqrt(max(0.0, 1 - u * u))
                for y in range(int(math.ceil(top)), base + 1):
                    if 0 <= xx < W:
                        c = ramp[0] if (u < 0 and y < top + 2) else ramp[1]
                        img[y, xx] = c
        # sedge strip at the water (ref-1's bright green edge), broken
        for xx in range(W):
            v = n(xx * 0.08)
            for y in range(130, WY):
                img[y, xx] = gr[0] if (y < 132 and v > 0.3) else gr[1] if v > 0.3 else red[2]
        # black spruce on the far bank right of centre (5-10 m at ~400 m: 8-14 px), club-topped, spindly
        for (x, b, h) in ((268, 130, 13), (274, 131, 10), (279, 129, 15), (286, 131, 9), (24, 130, 11),
                          (31, 131, 8)):
            for k in range(h):
                y = b - k
                half = 0 if (k < 2 or k % 3 == 0) else 1
                if k > h - 4:
                    half = 1 if k < h - 1 else 0          # the dense club at the top
                for dx in range(-half, half + 1):
                    put(img, x + dx, y, sp[0] if dx < 0 else sp[1] if dx == 0 else sp[2])
        self.base = img

    # ---------------------------------------------------------------- frame
    def frame(self, fi):
        P = self.P
        img = self.base.copy()
        if self.night:
            draw_stars(P, img, self.stars, fi, NF, sky=self.skyset - {P('moon')})
        else:   # a skein of sandhill cranes flying south across the foothills, once per loop
            draw_birds(img, P('bird'), fi, NF, 60, flock=((0, 0), (-6, 2), (-12, 4), (-18, 6), (-6, -3),
                                                        (-12, -5)), x_from=W + 30, x_to=-40)
        upper = img.copy()
        paint_lake(P, img, upper, WY, self.lut, fi, NF, edge=self.edge, night=self.night, calm=16,
                   shimmer=0.2, shimmer_grow=0.03)
        return img


def main():
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'out'
    os.makedirs(out, exist_ok=True)
    stats = {}
    for tod in ('day', 'night'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = pixlib.save_still(sc.P, f0, out, PEAK, HOURS[tod])
        stats[tod] = pixlib.check_png(app, sc.P)
        stats[tod].update(palette_entries=len(sc.P.cols))
        if '--loop' in sys.argv:
            frames, seam = pixlib.render_loop(sc.frame, NF)
            stats[tod]['loop_seam_pixels'] = pixlib.seam_diff(frames, seam)
            name = f'b-pixel-{PEAK}-loop.gif' if tod == 'day' else f'b-pixel-{PEAK}-night-loop.gif'
            pixlib.save_gif(sc.P, frames, os.path.join(out, name), fps=FPS)
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
