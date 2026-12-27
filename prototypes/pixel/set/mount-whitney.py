"""Mount Whitney from Movie Road in the Alabama Hills (pixel set, slot 3, afternoon cycle 9: FIRST PASS / draft).

The Sierra Nevada's eastern escarpment rising in one wall out of the Owens Valley sagebrush fan: Lone Pine Peak's
shoulder on the left, the serrated row of granite needles, Whitney's flat-topped block near the centre and Mount
Russell right, snow in the couloirs (notes, ref-2/ref-3/ref-5); cottonwoods along Lone Pine Creek on the fan;
the rounded tan granite tors of the Alabama Hills and the pale dirt road in front (ref-1, ref-2, ref-4, ref-6).
Night: stars, moonlit granite, headlamps on the pre-dawn Whitney trail.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/mount-whitney.py --out <dir>
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, Palette, paint_sky, paint_orb, star_field, draw_stars,
                    cloud_sprite, blit, Mountain, paint_hero, paint_band, tree, house, draw_birds, headlamp,
                    make_lut, paint_lake, waterline, Glitter,
                    save_still, save_gif, seam_diff, seam_step, check_png, check_frame, mark, export_scene)

PEAK = 'mount-whitney'
FRAME_MS, NF = 90, 72               # 6.5 s loop at 11.1 fps (GIF delays are whole centiseconds)
SUMMIT_FRAC = None                  # centred: Whitney near the middle of the crest (notes: frame x 750 of 1600)
SNOW_M, ROCK_M = 4300, 1800         # late spring: snow in the high couloirs only; no forest belt (bare escarpment)
LIGHT = 'left'                      # morning-to-noon sun from the south-east lights the east face's left planes
BASE_ELEV = 1500                    # the Alabama Hills / Owens Valley floor

PAL = {                             # granite pale buff-grey, desert tans, sage greens (ref-1..ref-6)
    'noon': dict(
        sky=['#3d74c4', '#4b84d0', '#5e96da', '#78aae2', '#96bfe8', '#b6d3ee'],
        sun='#fffbea', cloud=['#ffffff', '#e6ebf2', '#c3cedc', '#9fb0c6'],
        snow=['#f8f9fb', '#dfe5ee', '#bfc9d8', '#9aa7bd'],
        rock=['#d2c6ba', '#b0a499', '#8c837f', '#6a6568'],
        forest=['#8f9a74', '#76825f', '#5e6a4c', '#47523b'],
        haze=['#b3bfd2', '#9fadc5', '#8c9bb8', '#7a89a8'],
        hill=['#cdb48c', '#bba27c', '#a8916e', '#958062'],      # the sagebrush fan: pale tan-grey, lighter than the tors
        roof=['#6a4a3c', '#4a342c'], wall=['#e6dfcf', '#c4bcae', '#8f8a86', '#5e5c62'],
        win='#5f6676', lamp='#5f6676', trunk=['#6a5844', '#4a3c30'],
        bank=['#e2c294', '#c9a274', '#a47f58', '#7c5e42', '#56402e'],
        bird='#2b3446', hiker='#ff6b3d', headlamp='#ff6b3d', trail='#c8c0b4', star='#ffffff', star2='#ffffff',
        water=['#a8c9e6', '#7fb0dc', '#5b95c9', '#4a83b9', '#3c70a6', '#305e91', '#264d7c'], glint='#ffffff',
        road=['#e8d6b4', '#d3bd96'], cotton=['#7f9a4a', '#5f7a3a', '#455c2e'],
    ),
    'night': dict(
        sky=['#04070f', '#080e1e', '#0d162e', '#132040', '#1a2a50', '#24365f'],
        sun='#f1edd8', cloud=['#6c7ba3', '#55638c', '#404d75', '#2e395b'],
        snow=['#c9d5f0', '#a1afd6', '#7987b5', '#5a6795'],
        rock=['#555c7e', '#464c6c', '#383d59', '#2c3048'],
        forest=['#283040', '#212836', '#1a202c', '#141922'],
        haze=['#2a3862', '#243158', '#1e2a4e', '#192444'],
        hill=['#2e2c38', '#26242f', '#1e1d26', '#17161e'],
        roof=['#1b2236', '#10141f'], wall=['#4a4f62', '#3a3f52', '#2d3244', '#23283a'],
        win='#ffcf6e', lamp='#ffaf52', trunk=['#17121a', '#0f0c12'],
        bank=['#3c3a44', '#312f38', '#27252d', '#1e1c23', '#151419'],
        bird='#9aa6c8', hiker='#fff0be', headlamp='#fff4c8', trail='#3d4566', star='#fff8e6', star2='#9aa6c8',
        water=['#3b4f80', '#2c3d6a', '#223259', '#1b2a4c', '#152241', '#101b36', '#0b142a'], glint='#f1edd8',
        road=['#4a4852', '#3c3a44'], cotton=['#1f2a22', '#18211b', '#121914'],
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'forest'}])
        self.M = M = Mountain(PEAK, summit_frac=SUMMIT_FRAC)
        self.bottom = bottom = H if M.water_y is None else M.water_y
        hz = int(min(H - 20, M.horizon_y))
        self.sky = layer()
        paint_sky(P, self.sky, hz, calm=70)
        self.orb = (262, 26, 4.6) if night else (268, 14, 5.5)      # TODO: keep it out of the title corner
        paint_orb(P, self.sky, *self.orb, crescent=night)
        self.skyset = set(P.ramp('sky'))
        # far bands: every ridge layer before the hero, far = light haze steps
        self.land = layer()
        mask = np.zeros((H, W), dtype=np.uint8)
        for i in range(M.peak_layer):
            paint_band(P, self.land, M.ridges[i], bottom, 'haze', seed=60 + i, bump=0.6)
        # c9 (notes, ref-3/ref-5): correct the data crest: Lone Pine Peak's shoulder rising at the left edge
        # (nearer, it stands higher in frame), a row of uneven granite needles left of Whitney (bare rock, only a
        # fleck of snow on some tips), Whitney a broad flat-topped block
        h0 = M.hero.astype(float).copy()
        hr = h0.copy()
        sxi = int(M.sx)
        sy0 = float(h0[sxi - 3:sxi + 4].min())
        rn = rng(171)
        needles = []
        nside = np.zeros(W, dtype=bool)          # True = the needle's shaded right half
        x = sxi - 62
        while x < sxi - 10:
            w = 3 + int(rn.random() * 4)
            hgt = 2.5 + rn.random() * 4.5
            needles.append((x, w, hgt))
            x += w + 1 + int(rn.random() * 4)
        for (nx, w, hgt) in needles:
            for i in range(w + 2):
                u = (i - (w + 1) / 2.0) / ((w + 1) / 2.0)
                xx = nx + i
                if 0 <= xx < W:
                    hr[xx] = min(hr[xx], h0[xx] - hgt * max(0.0, 1 - abs(u) ** 1.5))
                    nside[xx] = u > 0
        for x in range(0, 56):                                        # Lone Pine Peak's snowy shoulder at the left edge
            hr[x] = min(hr[x], h0[x] - 9 * (1 - x / 56.0) ** 1.4)
        for x in range(sxi - 5, sxi + 6):
            hr[x] = min(hr[x], sy0)
        hr = np.round(hr)
        self.hero = hr
        paint_hero(P, self.land, mask, M, bottom,
                   zones=[('snow', SNOW_M, 220), ('rock', ROCK_M, 150), ('forest', -1e9, 0)],
                   light=LIGHT, base_elev=BASE_ELEV, fingers=500, ridge=hr)
        self.hero_mask = mask.copy()
        # c9: the escarpment is a wall carved into steep ribs and buttresses (ref-3/ref-5), not a cone of
        # radial flutes: repaint the hero's rock with fall-line 2-D noise (x quantized to 2 px), lit rib faces,
        # body, shaded gullies; snow kept where paint_hero put it
        rk = P.ramp('rock')
        rset = set(rk)
        from pixlib import vnoise2
        n2 = vnoise2(131)
        n3 = vnoise2(137)
        for y in range(H):
            for x in range(W):
                if not mask[y, x] or int(self.land[y, x]) not in rset:
                    continue
                qx = x // 2 * 2
                g = n2(qx / 4.5 + y * 0.02, y / 22.0) * 0.55 + n3(qx / 16.0, y / 40.0) * 0.45
                g += max(0.0, y - 108) / 26.0 * 0.3                       # c9: the wall's foot fades into dust haze
                g += 0.28 * math.exp(-((x - M.sx) / 9.0) ** 2) * (1.0 if y < 112 else 0.0)   # c9: Whitney's lit east buttress (focus)
                k = 0 if g > 0.62 else 1 if g > 0.42 else 2 if g > 0.28 else 3
                self.land[y, x] = rk[k]
        # the raised needles / shoulder are bare granite (lit left, shaded right), a 1-row snow fleck on some tips
        sk_ = P.ramp('snow')
        for x in range(56, W):                                       # (the shoulder x < 56 keeps paint_hero's snow)
            for y in range(int(hr[x]), int(h0[x]) + 1):
                if 0 <= y < H and mask[y, x]:
                    lit = x > 0 and hr[x - 1] > hr[x] - 0.5 and (x + 1 >= W or hr[x + 1] >= hr[x])
                    self.land[y, x] = rk[2] if nside[x] else rk[1]
                    if False:                                  # (1-px snow flecks on tips read as speckle: off)
                        self.land[y, x] = sk_[1]
        for i in range(M.peak_layer + 1, len(M.ridges)):
            paint_band(P, self.land, np.maximum(M.ridges[i], 0), bottom, 'hill' if i == len(M.ridges) - 1 else 'forest',
                       seed=70 + i)
        # c9: the bajada (notes): the sagebrush fan rising gently to the wall's foot in soft 2-D patches of
        # tan and sage (no stacked rows), then the darker, rougher ridges of the Alabama Hills in front of it
        from pixlib import vnoise2 as _vn2
        fa, fb = _vn2(141), _vn2(143)
        hl, sg, bk = P.ramp('hill'), P.ramp('forest'), P.ramp('bank')
        ftop = np.maximum(M.ridges[-1], 0).astype(int)
        for x in range(W):
            for y in range(ftop[x] + 2, bottom):
                d = (y - ftop[x]) / max(1.0, float(bottom - ftop[x]))
                v = fa((x + y * 0.6) / 13.0, y / 4.0) * 0.55 + d * 0.7
                c = hl[0] if v < 0.42 else hl[1] if v < 0.62 else hl[2] if v < 0.8 else hl[3]
                if fb(x / 9.0, y / 3.0) > 0.72:
                    c = sg[1] if v < 0.6 else sg[2]
                self.land[y, x] = c
        an = vnoise(151)
        # c9: the Alabama Hills ridge as rounded weathered domes of different size (ref-2, ref-6), lit cap
        # on each dome's sun side, not a spiky saw band
        rd = rng(157)
        tt = np.full(W, 178.0)
        capx = np.zeros(W)
        xx0 = -8.0
        while xx0 < W + 8:
            hw = 6 + rd.random() * 13
            hh = 4 + rd.random() * 8
            cx = xx0 + hw
            for x in range(max(0, int(cx - hw)), min(W, int(cx + hw) + 1)):
                u = (x + 0.5 - cx) / hw
                if abs(u) < 1:
                    v = 175 - hh * (1 - u * u) ** 0.6
                    if v < tt[x]:
                        tt[x], capx[x] = v, u
            xx0 += hw * (1.0 + rd.random() * 0.7)
        for x in range(W):
            t = int(round(tt[x]))
            for y in range(t, bottom):
                dd = y - t
                self.land[y, x] = bk[2] if (dd < 2 and capx[x] < 0.2) else bk[3]
        # clouds at real altitude (TODO from photos); never in the title corner (x < 120, y < 70)
        r = rng(19)
        self.clouds = [dict(x=x, y=y, band=b, spr=cloud_sprite(P, r, w, h)) for (x, y, w, h, b) in
                       ((190, 40, 40, 10, 'back'),)]   # c9: no flank cloud (it read as pasted on the face)
        # the fan: no town; cottonwoods along Lone Pine Creek as a thin dark-green ribbon of round crowns
        # running up the bajada toward the Portal canyon (notes), crowns grouped, a few px at ~8 km
        self.near = layer()
        self.lights = []
        top = M.ridges[-1]
        cot = P.ramp('cotton')
        # c9: the creek's cottonwoods as a ribbon climbing the fan diagonally toward the Portal canyon
        # (near = lower left, larger; far = at the wall's foot, smaller), groves with gaps, not a level row
        tq = 0.0
        while tq < 1.0:
            x = 30 + 95 * tq
            ty = int(min(bottom - 1, top[int(x)] + 3 + (1 - tq) * 22))
            n = 2 + int(r.random() * 3)
            for k in range(n):
                tree(self.near, x + k * 2.2, ty + (k % 2), 3 + int((1 - tq) * 3 + r.random() * 2), 'broadleaf', cot,
                     P.ramp('trunk'), r)
            tq += (n * 2.2 + 3 + r.random() * 6) / 95.0
        self.stars = star_field(5, 120, 110)
        # water (none in this view)
        if M.water_y is not None:
            self.lut = make_lut(P, ['water', 'snow', 'rock', 'forest', 'hill'])
            self.edge = waterline(P, night=night)
            self.glitter = Glitter(P, self.orb[0], bottom + 3, H - 14, n=24, seed=1000)
        # foreground: the Alabama Hills -- a tan sandy bank with sage mounds, piles of rounded granite tors of
        # different size (lit upper-left, shaded lower-right, dark cracks between blocks) and Movie Road winding
        # in from the bottom (ref-1, ref-2, ref-6)
        self.fg = layer()
        nz = vnoise(83)
        bank = P.ramp('bank')
        sage = P.ramp('forest')
        road = P.ramp('road')
        for x in range(W):
            t = 184 + int(round((nz(x * 0.05) - 0.5) * 5))
            for y in range(t, H):
                d = y - t
                self.fg[y, x] = bank[0 if d < 2 else 1 if d < 6 else 2 if d < 13 else 1]
        rs = rng(91)
        for _ in range(60):                                   # sage mounds in drifts (not stamps)
            cx = int(rs.random() * W)
            cy = 188 + int(rs.random() ** 0.7 * 16)
            w = 2 + int((cy - 184) * 0.25 + rs.random() * 3)
            for i in range(-w, w + 1):
                hh = max(1, int(round((1 - (i / (w + 0.5)) ** 2) * (1 + w * 0.4))))
                for j in range(hh + 1):
                    c = sage[1] if (i < 0 and j >= hh - 1) else sage[2]
                    put(self.fg, cx + i, cy - j, c)
        for x in range(W):                                    # Movie Road: pale, widening toward the viewer
            pass
        for y in range(186, H):
            u = (y - 186) / float(H - 186)
            cx = 150 + 30 * math.sin(u * 2.4) + 60 * u * u
            w = 4 + 30 * u ** 1.6
            for x in range(int(cx - w / 2), int(cx + w / 2) + 1):
                put(self.fg, x, y, road[0] if x < cx + w * 0.2 else road[1])
        # tor piles: clusters of rounded blocks, bigger nearer
        rt = rng(97)
        for (px, py, s) in ((18, 190, 1.4), (62, 186, 0.8), (238, 188, 1.0), (292, 194, 1.7), (110, 186, 0.6)):
            blocks = []
            for k in range(int(5 + s * 4)):
                bx = px + (rt.random() - 0.5) * 26 * s
                by = py - rt.random() * 14 * s * (1 - abs(bx - px) / (16 * s))
                rx = (3 + rt.random() * 4) * s
                ry = rx * (0.7 + rt.random() * 0.3)
                blocks.append((by, bx, rx, ry))
            # c9: a 2-row contact shadow under the pile (grounded), then blocks back to front so the lower,
            # nearer blocks overlap the upper ones (a pile, not scattered discs)
            x0p, x1p = int(px - 15 * s), int(px + 15 * s)
            for x in range(x0p, x1p + 1):
                for y in ():                          # (a flat contact bar read as a ruled shadow: off)
                    if 0 <= x < W and y < H:
                        put(self.fg, x, y, bank[3])
            for (by, bx, rx, ry) in sorted(blocks):
                for yy in range(int(by - ry) - 1, int(by + ry) + 2):
                    for xx in range(int(bx - rx) - 1, int(bx + rx) + 2):
                        u, v = (xx + 0.5 - bx) / rx, (yy + 0.5 - by) / ry
                        if u * u + v * v <= 1.0 and yy < H:
                            c = bank[0] if (u + v) < -0.5 else bank[1] if (u + v) < 0.4 else bank[2]
                            if u * u + v * v > 0.8 and v > 0.2:
                                c = bank[3]
                            put(self.fg, xx, yy, c)
        for x in range(W):                                    # tors stand on the ground: fill below each pile
            pass

    def frame(self, fi):
        # mark(name, img) closes a stage for the app exporter (no-op otherwise): same names, same order every frame
        P, night, M = self.P, self.night, self.M
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.minimum(self.hero, H - 1).astype(int), sky=self.skyset)
        mark('stars', img)
        for c in self.clouds:
            if c['band'] == 'back':
                blit(img, c['spr'], c['x'], c['y'])
        mark('clouds-back', img)
        stamp(img, self.land)
        mark('hero', img)
        for c in self.clouds:
            if c['band'] == 'flank':
                blit(img, c['spr'], c['x'], c['y'])
        mark('cloud-flank', img)
        # trail + climbers: by day one hiker; at night a string of headlamps if the real climb is at night
        for i, (x, y, vis, p) in enumerate(M.trail):
            if False and i % 3 == 0 and vis and 0 <= x < W and 0 <= y < H and self.hero_mask[int(y), int(x)]:
                img[int(y), int(x)] = P('trail')
        for j, p in enumerate((0.55,) if not night else (0.35, 0.5, 0.62)):
            hx, hy = (int(round(v)) for v in M.trail_point(p))
            if night:
                headlamp(img, P, hx, hy - 1, fi + j * 7)
            else:
                put(img, hx, hy - 1, P('hiker'))
                put(img, hx, hy, P('hiker'))
        mark('trail', img)
        stamp(img, self.near)
        mark('near', img)
        draw_birds(img, P('bird'), fi, NF, 60, ymax=self.bottom)
        mark('birds', img)
        if self.M.water_y is not None:      # a lake: whole-pixel mirror, broken waterline, glitter
            upper = img.copy()
            paint_lake(P, img, upper, self.bottom, self.lut, fi, NF, edge=self.edge, night=night)   # marks 'water'
            mark('water-detail', img)
            self.glitter.draw(img, fi)
            mark('glitter', img)
        stamp(img, self.fg)
        mark('foreground', img)
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--loop', action='store_true')
    ap.add_argument('--export', default=None, help='write the app layer folder (summit-pixel-layers/1) here')
    ap.add_argument('--check', action='store_true', help='with --export: recompose every loop frame from the files')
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
            stats[tod]['seam_step'] = seam_step(frames)          # last->first step must be <= the max step
            save_gif(sc.P, frames, os.path.join(a.out, f'b-pixel-{PEAK}{"" if tod == "noon" else "-night"}-loop.gif'),
                     frame_ms=FRAME_MS)
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
