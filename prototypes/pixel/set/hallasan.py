"""Hallasan (1947 m) from the rim of Sangumburi crater, eastern Jeju, 20 October (the app's climb date).

IN PROGRESS (Track B slot 6, cycle 5 start): built from pixlib/_template.py with the shield flattened (the data's
1.57x vertical stretch taken out to ~1.1x), autumn colours, no snow, olive Sasa dome with a grey trachyte crest,
a flank cloud belt at ~1400 m, two oreum domes and a cedar windbreak on the mid-slope plain, one ranch shed, and
silver grass plumes in the foreground (references/hallasan/notes.md, ref-1..ref-4).

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/hallasan.py --out <dir> [--loop]
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, Palette, paint_sky, paint_orb, star_field, draw_stars,
                    cloud_sprite, blit, Mountain, paint_hero, paint_band, tree, house, draw_birds,
                    save_still, save_gif, seam_diff, seam_step, check_png, check_frame, mark, export_scene)

PEAK = 'hallasan'
FRAME_MS, NF = 90, 72               # 6.5 s loop at 11.1 fps
SUMMIT_FRAC = 0.58                  # notes: the summit sits slightly right of centre
FLAT = 0.70                         # vertical squeeze about the horizon: 1.57x data stretch -> ~1.1x (notes)
LIGHT = 'left'                      # noon sun in the south: the left (south-facing) flank a little brighter
BASE_ELEV = 600                     # the shield's foot at the horizon row (the mid-slope plain)

PAL = {
    'noon': dict(
        sky=['#4f7fc0', '#5d8cc8', '#6e9bcf', '#82aad5', '#97b9da', '#aec8de'],     # hazy autumn blue
        sun='#fffbea', cloud=['#f6f7f4', '#dde3e6', '#bcc6cf', '#9aa8b6'],
        rock=['#a39d93', '#86817c', '#6b6a6b', '#55565c'],                           # trachyte crest
        sasa=['#a9a882', '#929271', '#7b7e62', '#666b55'],                           # olive/straw Sasa, in haze
        forest=['#6f7d68', '#5c6a5a', '#4b584d', '#3c4741'],                         # broadleaf/fir, blue in haze
        autumn=['#8a7a5c', '#6f604c'],                                               # turning broadleaf, hazed
        haze=['#9fb2c8', '#8ea2bc', '#7f94b0', '#7086a4'],
        hill=['#a09a62', '#878452', '#6d6c45', '#555739'],                           # pasture / straw plain
        oreum=['#8f9058', '#767949', '#5e623d', '#484d33'],
        cedar=['#3f4f3c', '#334234', '#28352b'],
        roof=['#4f7fa6', '#3b6488'], wall=['#d8d2c2', '#b8b1a2', '#8f8a86', '#5e5c62'],
        win='#5f6676', lamp='#5f6676', trunk=['#5a4434', '#3a2c24'],
        grass=['#e9e4d6', '#cfc6ae', '#a99d7c', '#837656'],                          # silver grass plumes/stalks
        rim=['#9c8f5e', '#7f7449', '#635a3a', '#4a4430'],                            # the crater rim turf
        bird='#2b3446', star='#ffffff', star2='#ffffff',
    ),
    'night': dict(
        sky=['#05080f', '#09101e', '#0e172d', '#14203c', '#1b294b', '#243459'],
        sun='#f1edd8', cloud=['#5d6a8c', '#4b5677', '#3b4563', '#2d354e'],
        rock=['#4a5070', '#3e4462', '#333852', '#282c42'],
        sasa=['#3d4560', '#343b53', '#2b3146', '#22273a'],
        forest=['#283044', '#222838', '#1b202e', '#151924'],
        autumn=['#2a2c3c', '#222432'],
        glow=['#5a4e5e'],                                    # Jeju City / Seogwipo light on the cloud belt's base
        haze=['#2f3d62', '#29365a', '#233052', '#1e2a4a'],
        hill=['#262c36', '#20252e', '#1a1e26', '#14181f'],
        oreum=['#2a303b', '#232832', '#1c2029', '#161920'],
        cedar=['#14181d', '#101317', '#0c0f12'],
        roof=['#1b2236', '#10141f'], wall=['#4a4f62', '#3a3f52', '#2d3244', '#23283a'],
        win='#ffcf6e', lamp='#ffaf52', trunk=['#17121a', '#0f0c12'],
        grass=['#8e93a8', '#6c7188', '#4e5266', '#383b4b'],
        rim=['#2d2f36', '#24262c', '#1c1e23', '#15161a'],
        bird='#9aa6c8', star='#fff8e6', star2='#9aa6c8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def flatten(M):
    """Take the data's vertical stretch out of every ridge, the summit and the trail (about the horizon); then give
    the summit its flat Baengnokdam crest (~550 m wide: ~18 art px at 17 km), level with small rugged steps."""
    hz = M.horizon_y
    M.ridges = [hz - (hz - r) * FLAT for r in M.ridges]
    M.sy = hz - (hz - M.sy) * FLAT
    M.trail = [(x, hz - (hz - y) * FLAT, v, p) for (x, y, v, p) in M.trail]
    hero = M.ridges[M.peak_layer]
    sx = int(M.sx)
    for x in range(max(0, sx - 13), min(W, sx + 13)):
        d = abs(x - sx)
        crest = M.sy + 0.5 + (0.6 if (x * 5) % 7 < 2 else 0.0) + (1.2 if x > sx + 6 else 0.0)   # the east cliff
        lip = M.sy + 0.5 + max(0, d - 9) * 0.9
        hero[x] = max(hero[x], min(crest, lip) if d > 9 else crest)


class Scene:
    def reshade_hero(self, mask):
        """Replace paint_hero's radial gully shading (it makes any mountain read as a cone) with the shield's
        broad shading (notes fault 2): a soft left-to-right falloff over the dome, low-frequency 2-D patches of
        forest stands, and each zone kept in its own ramp. 2-px quantized x so no 1-px streaks."""
        P, img, M = self.P, self.land, self.M
        zones = [P.ramp(z) for z in ('rock', 'sasa', 'forest')]
        g = rng(41).random((40, 40))

        def n2(x, y):
            xi, yi = int(x) % 39, int(y) % 39
            sx, sy = x - int(x), y - int(y)
            sx, sy = sx * sx * (3 - 2 * sx), sy * sy * (3 - 2 * sy)
            a = g[yi, xi] + (g[yi, xi + 1] - g[yi, xi]) * sx
            b = g[yi + 1, xi] + (g[yi + 1, xi + 1] - g[yi + 1, xi]) * sx
            return a + (b - a) * sy

        ys, xs = np.nonzero(mask)
        aut = P.ramp('autumn')
        for y, x in zip(ys, xs):
            c = img[y, x]
            for zi, ramp in enumerate(zones):
                if c in ramp:
                    xq = (x // 2) * 2
                    f = 0.40 + 0.0028 * (xq - M.sx) + 0.32 * (n2(xq / 9.0 + 3, y / 4.0) - 0.5)
                    if y - (M.hero[x] if 0 <= x < W else y) < 1.5 and xq < M.sx:
                        f -= 0.2                                 # the lit skyline lip on the sun side
                    k = 0 if f < 0.25 else 1 if f < 0.5 else 2 if f < 0.72 else 3
                    img[y, x] = ramp[k]
                    # 20 October: the broadleaf belt (600-1400 m) starts to turn: rust stands, hazed by distance
                    if zi == 2 and n2(xq / 6.0 + 17, y / 3.0 + 11) > 0.76:
                        img[y, x] = aut[0 if k < 2 else 1]
                    break
        # the summit crest: grey trachyte with a small sheer cliff at its east end (ref-1, ref-6)
        rk = P.ramp('rock')
        sx, sy = int(M.sx), int(round(M.sy))
        for x in range(sx - 9, sx + 13):
            if not (0 <= x < W):
                continue
            top = int(math.ceil(M.hero[x] - 0.5))
            depth = 2 if abs(x - sx) < 8 else 1
            if sx + 5 <= x <= sx + 9:
                depth = 4                                         # the east cliff
            for y in range(top, top + depth):
                img[y, x] = rk[0] if (x < sx and y == top) else rk[1] if y == top else rk[2]

    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'sasa', 'forest'}, {'hill', 'oreum'}, {'hill', 'autumn'}])
        self.M = M = Mountain(PEAK, summit_frac=SUMMIT_FRAC)
        flatten(M)
        self.bottom = bottom = H
        hz = int(min(H - 20, M.horizon_y))
        self.sky = layer()
        paint_sky(P, self.sky, hz, calm=70)
        self.orb = (282, 20, 4.6) if night else None
        if night:
            paint_orb(P, self.sky, *self.orb, crescent=True)
        self.skyset = set(P.ramp('sky'))
        self.land = layer()
        mask = np.zeros((H, W), dtype=np.uint8)
        for i in range(M.peak_layer):
            paint_band(P, self.land, M.ridges[i], bottom, 'haze', seed=60 + i, bump=0.4)
        paint_hero(P, self.land, mask, M, bottom,
                   zones=[('rock', 1880, 30), ('sasa', 1400, 110), ('forest', -1e9, 0)],
                   light=LIGHT, base_elev=BASE_ELEV, fingers=120, rough=0.6)
        self.hero_mask = mask.copy()
        self.reshade_hero(mask)
        tops = []
        for i in range(M.peak_layer + 1, len(M.ridges)):
            last = i == len(M.ridges) - 1
            tops.append(paint_band(P, self.land, np.maximum(M.ridges[i], 0), bottom, 'hill' if last else 'forest',
                                   seed=70 + i, bump=0.5))
        near_top = tops[-1] if tops else np.full(W, hz)
        self.near_top = near_top
        # pasture and fields on the plain: strips that widen toward the viewer, fields of uneven width in three
        # straw/green tones (ref-4), no walls drawn (at 1-3 km a 1.2 m basalt wall is under a pixel)
        hl = P.ramp('hill')
        fr = rng(23)
        y0 = int(near_top.max()) + 3
        # an irregular mosaic of fields (nearest-seed cells, squashed vertically by the low view: x weight 1,
        # y weight 3.5), each cell one of three straw/green tones
        seeds = []
        for k in range(84):
            sy_ = y0 + (186 - y0) * fr.random() ** 1.3
            seeds.append((fr.random() * (W + 40) - 20, sy_, (0, 1, 1, 2)[int(fr.random() * 4)]))
        sxs = np.array([s[0] for s in seeds])
        sys_ = np.array([s[1] for s in seeds])
        for yy in range(y0, 186):
            for xx in range(W):
                if yy < int(near_top[xx]) + 3 or self.land[yy, xx] not in hl:
                    continue
                # the cells widen toward the viewer: scale the y weight by the row's distance factor
                wy = 3.5 * (1.0 + (yy - y0) / 12.0)
                d = (sxs - xx) ** 2 + ((sys_ - yy) * wy) ** 2
                self.land[yy, xx] = hl[seeds[int(np.argmin(d))][2]]
        strips = []
        for si, (ya, yb) in enumerate(strips):
            x = -int(fr.random() * 20)
            while x < W:
                w = 14 + int(fr.random() * 30) + (yb - ya) * 2
                tone = (0, 1, 1, 2)[int(fr.random() * 4)]
                for xx in range(max(0, x), min(W, x + w)):
                    # wavy field edges (the plain rolls), never ruled stripes
                    wa = int(round(1.4 * math.sin(xx * 0.045 + si * 1.7) + 0.8 * math.sin(xx * 0.13 + si)))
                    wb = int(round(1.4 * math.sin(xx * 0.045 + si * 1.7 + 1.7) + 0.8 * math.sin(xx * 0.13 + si + 1)))
                    for yy in range(max(ya + wa, int(near_top[xx]) + 3), min(186, yb + wb)):
                        if self.land[yy, xx] in hl:
                            self.land[yy, xx] = hl[tone]
                x += w
        r = rng(19)
        # oreum: smooth grassy cinder domes rising from the plain (notes: 50-150 m, ref-3), lit left
        orr = P.ramp('oreum')
        for (cx, hw, ht) in ((62, 28, 12), (236, 36, 9)):
            base = int(near_top[cx]) + 2
            for x in range(cx - hw, cx + hw + 1):
                if not (0 <= x < W):
                    continue
                u = (x - cx) / hw
                top = base - ht * max(0.0, 1 - u * u) ** 1.1
                for y in range(int(math.ceil(top)), min(H, base + 1)):
                    d = y - top
                    # lit from the upper left: the light/shade divide runs diagonally down to the right
                    s = u + (y - (base - ht)) / (ht * 3.0) + 0.12 * math.sin(y * 1.3 + cx) * (1 - abs(u))
                    k = 0 if (d < 1.5 and u < 0.1) else 1 if s < 0.45 else 2
                    self.land[y, x] = orr[k]
        # a cedar windbreak: a dark, neatly edged block of narrow cones on the plain (ref-4)
        ced = P.ramp('cedar')
        for x in range(150, 186):
            base = int(near_top[x]) + 5
            hgt = 4 + (1 if (x * 7) % 5 < 2 else 0)
            for y in range(base - hgt, base + 1):
                self.land[y, x] = ced[0] if x % 3 == 0 and y < base - 1 else ced[1] if y < base else ced[2]
        # one low ranch shed with a blue tin roof (notes: no village on this line)
        self.lights = []
        sx = 112
        house(self.land, sx, int(near_top[sx]) + 7, 6, 2, P, roof='gable', night=night, lights=self.lights, r=r)
        if night:
            # the shed's window and two far ranch yard lights on the plain (notes: no village; a few ranch lights)
            self.land[int(near_top[sx]) + 6, sx + 2] = P('win')
            for (lx, dy) in ((202, 5), (268, 9)):
                self.land[int(near_top[lx]) + dy, lx] = P('lamp')
        # the flank cloud belt at ~1400 m: one long flat-based stratocumulus band, thicker on the left
        ycl = int(round(M.horizon_y - (M.horizon_y - M.sy) * 0.55))
        self.clouds = [dict(x=4, y=ycl - 3, band='flank', spr=cloud_sprite(P, r, 84, 12, flat=0.7)),
                       dict(x=206, y=ycl - 1, band='flank', spr=cloud_sprite(P, r, 52, 9, flat=0.75))]
        if night:
            # the towns' light from below on the belt's flat base (notes fault 8): the lowest 2 rows warm-dim
            for c in self.clouds:
                spr = c['spr']
                for x in range(spr.shape[1]):
                    col = np.nonzero(spr[:, x] >= 0)[0]
                    for y in col[-2:]:
                        spr[y, x] = P('glow')
        self.stars = star_field(5, 140, 110)
        # foreground: the crater rim turf and silver grass clumps with plumes (big, individual; ref-4)
        self.fg = layer()
        nz = vnoise(83)
        rim = P.ramp('rim')
        rt = np.zeros(W, dtype=int)
        for x in range(W):
            t = 186 + int(round((nz(x * 0.03) - 0.5) * 8 + 0.03 * (x - 160)))
            rt[x] = t
            for y in range(t, H):
                d = y - t
                self.fg[y, x] = rim[0 if d < 2 else 1 if d < 6 else 2 if d < 12 else 3]
        gr = P.ramp('grass')
        rg = rng(29)
        clumps = []
        for k in range(18):
            cx = int(rg.random() * (W + 10)) - 5
            base = min(H - 1, rt[min(W - 1, max(0, cx))] + 3 + int(rg.random() * 14))
            hgt = int((9 + rg.random() * 12) * (0.75 + (base - 186) / 12.0))    # nearer (lower) clumps taller
            clumps.append((base, cx, hgt, [rg.random() for _ in range(24)]))
        for base, cx, hgt, jit in sorted(clumps):                              # far first, near over them
            nb = 4 + int(jit[23] * 4)                                          # 4-7 culms per clump
            lean = (jit[22] - 0.5) * 0.5                                       # the wind leans some clumps
            for b in range(nb):
                c = b - (nb - 1) / 2.0
                ang = c * 0.2 + lean + (jit[b] - 0.5) * 0.18
                ln = int(hgt * (0.62 + 0.38 * jit[b + 8]) - abs(c) * 1.5)
                bend = (1 if c > 0 else -1) * (0.5 + jit[b + 16])            # plumes nod outward
                x0 = cx + int(round(c * 2))
                for s in range(max(3, ln)):
                    y = base - s
                    t = s / max(1.0, ln)
                    top_part = t > 0.6
                    x = int(round(x0 + ang * s * 0.6 + (bend * (t - 0.6) ** 2 * 6 if top_part else 0)))
                    for dx in (0, 1):
                        xx = x + dx
                        if 0 <= xx < W and 0 <= y < H:
                            if top_part:
                                self.fg[y, xx] = gr[0] if dx == 0 else gr[1]
                            else:
                                self.fg[y, xx] = gr[2] if dx == 0 else gr[3]

    def frame(self, fi):
        P, night, M = self.P, self.night, self.M
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.minimum(M.hero, H - 1).astype(int), sky=self.skyset)
        mark('stars', img)
        stamp(img, self.land)
        mark('hero', img)
        for c in self.clouds:
            blit(img, c['spr'], c['x'], c['y'])
        mark('cloud-flank', img)
        if not night:
            draw_birds(img, P('bird'), fi, NF, 60, ymax=120)
        mark('birds', img)
        stamp(img, self.fg)
        mark('foreground', img)
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--loop', action='store_true')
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
        if a.loop:
            frames = [sc.frame(fi) for fi in range(NF)]
            stats[tod]['seam_pixels'] = seam_diff(frames, sc.frame(NF))
            stats[tod]['seam_step'] = seam_step(frames)
            save_gif(sc.P, frames, os.path.join(a.out, f'b-pixel-{PEAK}{"" if tod == "noon" else "-night"}-loop.gif'),
                     frame_ms=FRAME_MS)
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
