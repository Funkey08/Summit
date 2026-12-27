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
SUMMIT_FRAC = 0.6                   # eve c1 (lead: the title corner was busy): Whitney's block centre-right
SNOW_M, ROCK_M = 4300, 1800         # late spring: snow in the high couloirs only; no forest belt (bare escarpment)
LIGHT = 'left'                      # morning-to-noon sun from the south-east lights the east face's left planes
BASE_ELEV = 1500                    # the Alabama Hills / Owens Valley floor
LPP = True
FAR_RANGE = True
BLOCK_ARETES = True
DROP_RIGHT = True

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
        # pm10: no water in this view: its 7 slots go to the scene's own ramps (Palette caps at 48)
        road=['#f1e6cc', '#dccaa6'], cotton=['#7f9a4a', '#5f7a3a', '#455c2e'],
        talus=['#a39385', '#8a7e76', '#706864'],                     # pm10: darker lower slopes (ref-2)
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
        bank=['#4c4a58', '#363440', '#27252d', '#1e1c23', '#151419'],
        bird='#9aa6c8', hiker='#fff0be', headlamp='#fff4c8', trail='#3d4566', star='#fff8e6', star2='#9aa6c8',
        road=['#4a4852', '#3c3a44'], cotton=['#1f2a22', '#18211b', '#121914'],
        talus=['#3a3f5c', '#30344d', '#272a3f'],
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
        x = sxi - 34                             # pm10: needles only beside the summit (lead pm9)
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
            hr[x] = min(hr[x], h0[x] - 3 * (1 - x / 56.0) ** 1.4)
        if LPP:                                                       # pm10: Lone Pine Peak as a pyramid (ref-2/ref-3)
            for x in range(0, 60):                                    # eve c1: lowered, the title corner stays calm
                pk = 1 - (16 - x) / 30.0 if x < 16 else 1 - (x - 16) / 44.0
                hr[x] = min(hr[x], h0[x] - 5 * max(0.0, pk) ** 1.15)
        for x in range(sxi - 5, sxi + 6):
            hr[x] = min(hr[x], sy0)
        if DROP_RIGHT:
            # pm10: the ridge between Lone Pine Peak and the needles sags into a lower saddle (ref-3), so the two
            # highs (Lone Pine Peak, Whitney) frame the crest instead of one level wall
            bl = vnoise(179)
            x0s, x1s = 62, sxi - 36
            for x in range(x0s, x1s):
                q = math.sin(math.pi * (x - x0s) / float(x1s - x0s))
                hr[x] = hr[x] + 6 * q - 3 * max(0.0, bl(x / 6.0) - 0.5) * q
            # pm10 (lead pm9: no focal summit): the crest south of Whitney (Keeler/Day needles, then Mount Muir's
            # lower ridges) falls away so the summit block leads; a few uneven peaks on the way down
            bp = vnoise(177)
            for x in range(sxi + 12, W):
                q = min(1.0, (x - sxi - 12) / 46.0)
                hr[x] = hr[x] + 9 * q * q * (3 - 2 * q) - 4 * max(0.0, bp(x / 9.0) - 0.45) * q
        # pm10 (lead pm9: no focal summit): Whitney's sheer, flat-topped block stands clear above the crest
        for x in range(sxi - 11, sxi + 11):
            dx = x - sxi
            pr = 1.0 if -7 <= dx <= 6 else max(0.0, 1 - (abs(dx) - (7 if dx < 0 else 6)) / 4.0)
            hr[x] = min(hr[x], sy0 - 7 * pr + (0.6 if dx > 3 else 0.0))
            nside[x] = dx > 1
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
        # pm10 (lead pm9: an even curtain of vertical stripes, no focal summit): the wall as BUTTRESSES -- each a
        # spur crest dropping from a crest high point, faces falling away to both sides (max of tent ridges:
        # f = prominence - |x - spur(y)| * slope), lit left face, shaded right face, a dark gully where two spurs
        # meet; spurs of different widths and leans; Whitney's own spur broad and prominent (the focus)
        rb_ = rng(181)
        spurs = []
        x = -6.0
        while x < W + 6:
            w = 16 + rb_.random() * 30
            xi = int(min(W - 1, max(0, x)))
            spurs.append((x, float(hr[xi]) + 2, rb_.random() * 4.0, 0.55 + rb_.random() * 0.9,
                          (rb_.random() - 0.5) * 0.9, rb_.random() * 0.4))
            x += w
        spurs = [sp for sp in spurs if abs(sp[0] - M.sx) > 18]
        # eve c1 (lead: the wall a heavy band of vertical stripes): fewer, broader buttresses south of Whitney
        spurs = [sp for i, sp in enumerate(spurs) if not (sp[0] > M.sx + 44 and i % 2)]
        spurs.append((M.sx + 1, float(hr[sxi]) + 1, 7.0, 0.5, -0.1, 0.45))     # Whitney's summit buttress
        spurs.append((M.sx - 22, float(hr[sxi - 22]) + 2, 3.0, 1.1, 0.3, 0.1))  # the needles' spur
        spurs.append((M.sx + 30, float(hr[sxi + 30]) + 3, 2.0, 0.9, -0.35, 0.2))
        lx = np.array([sp[0] for sp in spurs]); ly = np.array([sp[1] for sp in spurs])
        lc = np.array([sp[2] for sp in spurs]); ls = np.array([sp[3] for sp in spurs])
        tl = P.ramp('talus')
        sfing = {P.ramp('snow')[2], P.ramp('snow')[3]}       # pm10: shaded snow fingers read as scratches
        lq = np.sin(np.array([sp[0] for sp in spurs]) * 12.9898) * 0.3
        ll = np.array([sp[4] for sp in spurs]); lg = np.array([sp[5] for sp in spurs])
        for y in range(H):
            for x in range(W):
                if not mask[y, x] or (int(self.land[y, x]) not in rset and abs(x - M.sx) > 13
                                      and not (int(self.land[y, x]) in sfing and y > hr[x] + 3)):   # pm10: block bare
                    continue
                qx = x + (n2(x / 7.0, y / 5.0) - 0.5) * 3.0
                dy = y - ly
                dpos = np.maximum(dy, 0)
                cx = lx + ll * dpos + lq * dpos * dpos / 70.0     # pm10: spurs curve as they fan out (no ruled lines)
                f = lc - np.abs(qx - cx) * ls - np.where(dy < -1, 1e6, 0.0) + lg * np.maximum(dy, 0)
                o = np.argsort(f)
                i1, i2 = o[-1], o[-2]
                lit = qx < cx[i1]
                gully = f[i1] - f[i2] < 1.1 + 0.9 * min(1.0, max(0.0, (y - 70) / 50.0))   # pm10: gullies widen downward
                dust = max(0.0, y - 110 + (n2(x / 9.0 + 40, 3.0) - 0.5) * 10) / 22.0   # foot fades into dust haze
                tex = n3(x // 2 / 5.0, y / 9.0)
                if gully:
                    k = 3 if dust < 0.5 else 2
                elif lit:
                    k = 0 if (y - ly[i1] < 26 + tex * 16 or dust > 0.6) else 1   # lit face, darker low down
                else:
                    k = 2 if dust < 0.6 else 1
                if abs(x - M.sx) < 14 and y < 96 and lit and not gully:   # pm10: only the upper buttress
                    k = 0                                                   # Whitney's lit east buttress
                low = y - 104 + (n3(x / 11.0 + 20, 7.0) - 0.5) * 14 + (n2(x / 3.0, y / 4.0) - 0.5) * 3
                if low > 0:
                    # pm10 (ref-2: the escarpment's lower slopes are darker talus and pinyon, not pale dust):
                    # a darker foot zone with a ragged top so the pale granite wall stands on it
                    self.land[y, x] = tl[0 if (lit and not gully) else 1 if not gully else 2]
                    continue
                self.land[y, x] = rk[k]
        if LPP:
            # pm10: Lone Pine Peak's snowy pyramid (ref-2): lit south-east face left of the summit ridge, shaded
            # face right of it, dark rock ribs down the fall line, a ragged snow foot tonguing into the wall
            snr = P.ramp('snow')
            pky = float(hr[16])
            rib = vnoise2(191)
            for x in range(0, 62):
                foot = h0[x] + 5 + (n3(x / 4.0 + 7, 2.0) - 0.5) * 8 + 4 * math.sin(x / 5.0)
                for y in range(int(hr[x]), int(min(H - 1, foot)) + 1):
                    if not mask[y, x]:
                        continue
                    xr = 16 + (y - pky) * 0.5
                    lit = x < xr
                    rv = rib((x - 16) / 3.5 / max(0.3, (y - pky) / 20.0 + 0.3) + 50, y / 16.0)   # radial ribs
                    deep = (y - pky) / 30.0
                    if rv > (0.68 if lit else 0.76) - deep * 0.1:
                        c = rk[1] if lit else rk[2]
                    else:
                        c = snr[0] if lit else snr[1] if (y - pky) - (x - 16) * 0.6 < 4 else snr[2]
                    self.land[y, x] = c
        if BLOCK_ARETES:
            # pm10 (ref-3/ref-5: Whitney's east face is ribbed by vertical aretes): two shaded clefts of different
            # length down the lit summit block, 2 px wide, leaning slightly, so the block reads as carved granite
            for (ox, y0o, ln, lean) in ((-5, 4, 22, -0.08), (-1, 9, 13, 0.05)):
                for dy in range(ln):
                    y = int(hr[sxi + ox]) + y0o + dy
                    xa = int(round(sxi + ox + lean * dy))
                    for x in (xa, xa + 1):
                        if mask[y, x] and int(self.land[y, x]) == rk[0]:
                            self.land[y, x] = rk[1]
        if FAR_RANGE:
            # pm10: where the crest falls away south of Whitney, the farther Sierra peaks (Langley's group) show
            # behind it in haze: a pale ridge of uneven peaks, lit snow on their tops, standing on the near crest
            hz_ = P.ramp('haze')
            fr = vnoise(201)
            for x in range(sxi + 16, W):
                q = min(1.0, (x - sxi - 16) / 40.0)
                ft = int(round(h0[x] + 1 - 3 * q + (fr(x / 7.0) - 0.5) * 6 * q + (fr(x / 2.5 + 30) - 0.5) * 2))
                for y in range(max(0, ft), int(hr[x])):
                    if not mask[y, x]:
                        self.land[y, x] = hz_[0] if y - ft < 2 and fr(x / 4.0 + 60) > 0.45 else hz_[1]
        # the raised needles / shoulder are bare granite (lit left, shaded right), a 1-row snow fleck on some tips
        sk_ = P.ramp('snow')
        for x in range(56, W):                                       # (the shoulder x < 56 keeps paint_hero's snow)
            for y in range(int(hr[x]), int(h0[x]) + 1):
                if 0 <= y < H and mask[y, x]:
                    lit = x > 0 and hr[x - 1] > hr[x] - 0.5 and (x + 1 >= W or hr[x + 1] >= hr[x])
                    self.land[y, x] = rk[2] if nside[x] else rk[1]
                    if abs(x - sxi) <= 11:                     # pm10: Whitney's block lit like the buttress below it
                        self.land[y, x] = (rk[3] if x - sxi >= 9 else rk[2]) if nside[x] else rk[0]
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
                v = fa((x + y * 0.6) / 24.0, y / 5.0) * 0.55 + d * 0.7   # pm10: broader, calmer tone areas
                c = hl[0] if v < 0.42 else hl[1] if v < 0.62 else hl[2] if v < 0.8 else hl[3]
                if fb(x / 9.0, (y // 2 * 2) / 3.5) > 0.78 - d * 0.1:                 # pm10: sage in a few long drifts
                    c = sg[1] if v < 0.6 else sg[2]
                self.land[y, x] = c
        an = vnoise(151)
        # eve c1 (lead: culture): the Whitney Portal road climbing the fan toward the canyon below the summit, a
        # pale dirt line (2 px) with two switchbacks near the top, foreshortened
        rdc = P.ramp('road')
        pts_ = [(150, 178), (176, 160), (196, 148), (184, 143), (200, 138)]
        for (xa_, ya_), (xb_, yb_) in zip(pts_, pts_[1:]):
            n_ = max(abs(xb_ - xa_), abs(yb_ - ya_)) * 2
            for k in range(n_ + 1):
                xx = int(round(xa_ + (xb_ - xa_) * k / float(n_)))
                yy = int(round(ya_ + (yb_ - ya_) * k / float(n_)))
                if yy > ftop[xx] + 2:
                    self.land[yy, xx] = rdc[1]
                    self.land[yy, xx + 1] = rdc[1]
        # eve c1 (lead: the wall was one band ending on a ruled line): nearer, darker brown foothills (ref-3) across
        # part of the wall's foot, ragged crests, lit on their sun side, so the wall's base is broken and varied
        fh = vnoise(161)
        ftn = _vn2(163)
        for (fx0, fx1, fpk, fhh) in ((-10, 150, 52, 15), (138, 236, 196, 6), (226, 336, 296, 17)):
            for x in range(max(0, fx0), min(W, fx1)):
                u = (x - fpk) / float((fpk - fx0) if x < fpk else (fx1 - fpk))
                prof = max(0.0, 1 - abs(u) ** 1.6)
                if prof <= 0:
                    continue
                t = int(round(ftop[x] + 3 - fhh * prof - (fh(x / 5.0) - 0.5) * 5 * prof - (fh(x / 1.7 + 9) - 0.5) * 2))
                for y in range(max(0, t), ftop[x] + 6):
                    dd = y - t
                    lit = u < 0 and ftn(x / 5.0, y / 3.0) > 0.35 or ftn(x / 4.0 + 20, y / 2.0) > 0.72
                    self.land[y, x] = bk[2] if (lit and dd < 9) else bk[3]
        # c9: the Alabama Hills as rounded weathered domes of different size (ref-2, ref-6); eve c1 (lead: one
        # continuous brown row): a few distinct boulder piles of different sizes with the sandy fan between them
        rd = rng(157)
        tt = np.full(W, 999.0)
        capx = np.zeros(W)
        for (c0, c1, hmax) in ((-8, 58, 10), (112, 160, 7), (196, 276, 12), (298, 330, 6)):
            xx0 = float(c0)
            while xx0 < c1:
                hw = 5 + rd.random() * 9
                hh = (0.5 + rd.random() * 0.5) * hmax
                cx = xx0 + hw
                for x in range(max(0, int(cx - hw)), min(W, int(cx + hw) + 1)):
                    u = (x + 0.5 - cx) / hw
                    if abs(u) < 1:
                        v = 177 - hh * (1 - u * u) ** 0.6
                        if v < tt[x]:
                            tt[x], capx[x] = v, u
                xx0 += hw * (1.0 + rd.random() * 0.6)
        # pm10 (the hills read as one flat brown stripe): each dome lit on its sun side and shaded on the other,
        # weathered outcrop patches (2-D noise, x quantized to 2 px) a step lighter, darker toward its foot
        from pixlib import vnoise2 as _vn2b
        on = _vn2b(159)
        for x in range(W):
            t = int(round(tt[x]))
            for y in range(t, bottom):
                dd = y - t
                lit = capx[x] < 0.15
                ov = on(x / 6.0, y / 3.0)
                c = bk[3]
                if lit and dd < 3 + int(ov * 4):
                    c = bk[2]                                   # the dome's sun-side cap, ragged depth
                elif ov > 0.7 and dd > 3:
                    c = bk[4]                                   # shaded clefts between the rock piles
                self.land[y, x] = c
        # clouds at real altitude (TODO from photos); never in the title corner (x < 120, y < 70)
        r = rng(19)
        self.clouds = [dict(x=x, y=y, band=b, spr=cloud_sprite(P, r, w, h)) for (x, y, w, h, b) in
                       ()]   # pm10: clear desert sky as in ref-2/ref-3 (the sprite's ruled base read as a strip)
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
            n = 1 + int(r.random() * 5)                       # pm10: groves of 1-5 trees, uneven spacing and size
            xs_ = x
            for k in range(n):
                big = r.random() < 0.25
                tree(self.near, xs_, ty + (k % 2), 3 + int((1 - tq) * 3 + r.random() * 2) + (2 if big else 0),
                     'broadleaf', cot, P.ramp('trunk'), r)
                xs_ += 1.6 + r.random() * 1.8
            tq += (xs_ - x + 3 + r.random() * 8) / 95.0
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
        from pixlib import vnoise2 as _vn2c
        gz = _vn2c(197)
        for x in range(W):
            t = 184 + int(round((nz(x * 0.05) - 0.5) * 5))
            for y in range(t, H):
                d = y - t
                # pm10 (stacked full-width bands): sandy ground in sheared 2-D tone patches, lit lip only on top
                v = gz((x // 2 * 2 + y * 1.2) / 16.0, (y // 2 * 2) / 3.5) * 0.7 + min(d, 12) / 24.0
                self.fg[y, x] = bank[0] if d < 2 else bank[0] if v < 0.42 else bank[1] if v < 0.8 else bank[2]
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
        # eve c1 (lead: culture at a glance): a pickup on Movie Road kicking up a little dust, and a few range
        # cattle grazing the sage fan between the boulder piles (Lone Pine ranch land)
        tk = P.ramp('trunk')
        bx0, by0 = 171, 191
        for (dx, dy, c) in ([(i, 0, P('hiker')) for i in range(2, 6)] + [(i, 1, P('hiker')) for i in range(0, 9)]
                            + [(i, 2, P('hiker')) for i in range(0, 9)] + [(3, 0, P('win')), (4, 0, P('win'))]
                            + [(1, 3, tk[1]), (2, 3, tk[1]), (6, 3, tk[1]), (7, 3, tk[1])]
                            + [(i, 1, road[1]) for i in (10, 11)] + [(i, 2, road[0]) for i in (9, 10, 11, 12)]):
            put(self.fg, bx0 + dx, by0 + dy, c)
        cow = P.ramp('roof')[1]
        for (cx_, cy_, fl) in ((168, 171, 1), (175, 173, -1), (181, 170, 1), (188, 172, 1)):
            for i in range(4):
                put(self.land, cx_ + i * fl, cy_, cow)
                put(self.land, cx_ + i * fl, cy_ + 1, cow if 0 < i < 3 or i == 0 else tk[1])
            put(self.land, cx_ + 4 * fl, cy_, cow)
            put(self.land, cx_ + 4 * fl, cy_ - 1, cow)
        # tor piles: clusters of rounded blocks, bigger nearer; eve c1: one big rounded formation in front
        rt = rng(97)
        for (px, py, s) in ((18, 190, 1.4), (62, 186, 0.8), (262, 196, 2.3), (110, 186, 0.6)):
            blocks = []
            # pm10 (lead pm9: boulders plain discs): weathered granite blocks (ref-2, ref-6) -- squarish rounded
            # blocks wider than tall, a few upright fins in the bigger piles, lit top and left, shaded lower
            # right, a dark crevice rim along each block's foot so the nearer block cuts the one behind
            for k in range(int(5 + s * 4)):
                bx = px + (rt.random() - 0.5) * 26 * s
                by = py - rt.random() * 14 * s * (1 - abs(bx - px) / (16 * s))
                rx = (3 + rt.random() * 4) * s
                fin = s >= 1.0 and rt.random() < 0.25
                ry = rx * (1.25 + rt.random() * 0.3) if fin else rx * (0.55 + rt.random() * 0.3)
                pe = 2.4 + rt.random() * 1.4
                blocks.append((by + ry * 0.3, bx, rx, ry, pe))
            for (by, bx, rx, ry, pe) in sorted(blocks):
                by -= ry * 0.3
                for yy in range(int(by - ry) - 1, int(by + ry) + 2):
                    for xx in range(int(bx - rx) - 1, int(bx + rx) + 2):
                        u, v = (xx + 0.5 - bx) / rx, (yy + 0.5 - by) / ry
                        e = abs(u) ** pe + abs(v) ** pe
                        if e <= 1.0 and yy < H:
                            val = u * 0.45 + v * 0.9
                            c = bank[1] if val < 0.05 else bank[2]      # eve c1: a clear shaded side
                            if (u + 0.3) ** 2 + (v + 0.45) ** 2 < 0.42:
                                c = bank[0]                    # pm10: a rounded sunlit crown, not stripe bands
                            if e > 0.55 and v > 0.15 or (val > 0.75 and e > 0.3):
                                c = bank[3]
                            if v > 0.55 and e > 0.8 or (u > 0.7 and e > 0.85 and v > -0.2):
                                c = bank[4]                    # crevice under / right of the block
                            put(self.fg, xx, yy, c)
        for x in range(W):                                    # tors stand on the ground: fill below each pile
            pass
        # eve c1: a small Mobius Arch-like formation (ref: the Alabama Hills' famous arches): a rounded granite
        # block with an opening through which the fan behind shows
        ax, ay, arx, ary = 84, 182, 11.0, 7.0
        hole = P.ramp('hill')[3]
        for yy in range(int(ay - ary) - 1, int(ay + ary) + 2):
            for xx in range(int(ax - arx) - 1, int(ax + arx) + 2):
                u, v = (xx + 0.5 - ax) / arx, (yy + 0.5 - ay) / ary
                e = abs(u) ** 2.6 + abs(v) ** 2.6
                if e > 1.0:
                    continue
                hu_, hv_ = (xx + 0.5 - (ax + 1)) / 4.6, (yy + 0.5 - (ay + 4.0)) / 4.2
                if hu_ * hu_ + hv_ * hv_ <= 1.0:
                    put(self.fg, xx, yy, bank[4] if hv_ < -0.6 else hole)   # the opening: the far fan behind
                    continue
                val = u * 0.45 + v * 0.9
                c = bank[1] if val < 0.05 else bank[2]
                if (u + 0.3) ** 2 + (v + 0.45) ** 2 < 0.4:
                    c = bank[0]
                if e > 0.6 and v > 0.2:
                    c = bank[3]
                put(self.fg, xx, yy, c)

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
