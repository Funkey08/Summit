"""Jbel Toubkal from Imlil, High Atlas, Morocco (pixel set, slot 3, evening cycle 2).

The view (notes, ref-1/ref-2/ref-3): looking south up the Ait Mizane valley in spring. The Toubkal massif closes
the valley as a long, high wall of dark grey-brown rock with a broad calm snow mantle on its crest and snow lying
in its couloirs between dark ribs; in front, bare sunburnt ochre and rust slopes dotted with dark junipers; the
irrigated valley floor a green ribbon of terraces, walnut crowns and Lombardy poplars along the river; Aroumd's
flat-roofed earth houses stacked in tiers on its rocky spur; Imlil's terraced pink-ochre houses with a square
minaret grown into the near slope; a muleteer leading a loaded mule up the stony path. Night: crescent moon,
stars, the massif moonlit, a few warm windows and the minaret's lamp.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/toubkal.py --out <dir>
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, vnoise2, Palette, paint_sky, paint_orb, star_field,
                    draw_stars, save_still, check_png, check_frame, mark, export_scene)
from pixlib.canvas import despeckle

PEAK = 'toubkal'
FRAME_MS, NF = 90, 72

PAL = {                             # High Atlas spring: dark andesite wall, ochre slopes, oasis greens, pise villages
    'noon': dict(
        sky=['#3a74c2', '#4885cf', '#5c97d8', '#76a9df', '#93bce6', '#b1cfec'],
        sun='#fffbea', cloud=['#ffffff', '#e4e9f0', '#bfcad8'],
        snow=['#f6f8fb', '#d5deeb', '#aab7cc'],
        rock=['#9c8a7c', '#7f706a', '#655858', '#4c4044'],                  # dark grey-brown andesite
        ochre=['#dcae78', '#c3905e', '#a5734b', '#82593c'],                 # sunburnt slopes, rust
        haze=['#b9b2bf', '#a09cb0'],                                        # far side ridges
        green=['#a6c75c', '#80a947', '#5e8737', '#41642a'],                 # terraces, walnuts, poplars
        juniper=['#4a5a3a'],
        earth=['#e6b48a', '#cd9068', '#ad6e4c', '#80503a'],                 # pise and render, pink-ochre
        field=['#b98e62', '#94704e'],                                       # tilled soil, stubble
        trunk=['#4a3a30'], robe=['#efe6d4'], win='#3e2a24', lamp='#3e2a24', rug=['#b5362c', '#2f4c8c'],
        bird='#2b3446', star='#ffffff', star2='#ffffff',
    ),
    'night': dict(
        sky=['#04070f', '#080e1e', '#0d162e', '#132040', '#1a2a50', '#24365f'],
        sun='#f1edd8', cloud=['#6c7ba3', '#55638c', '#404d75'],
        snow=['#c3cfea', '#98a6cf', '#7181ad'],
        rock=['#3e4566', '#343a58', '#2a2f49', '#21253b'],
        ochre=['#4a4a62', '#3e3e55', '#333348', '#28283a'],
        haze=['#2c3860', '#253154'],
        green=['#2c3c40', '#243236', '#1c282c', '#152024'],
        juniper=['#24283a'],
        earth=['#5c5668', '#4a4558', '#3a3648', '#2b2838'],
        field=['#343244', '#2a2838'],
        trunk=['#141016'], robe=['#8a8ea6'], win='#ffcf6e', lamp='#ffaf52', rug=['#3c2a3a', '#222840'],
        bird='#9aa6c8', star='#fff8e6', star2='#9aa6c8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def interp(pts, x):
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / float(x1 - x0)
    return pts[-1][1]


def profile(pts, x0, x1, rough, seed, amp=1.6, sc=3.0):
    n = vnoise(seed)
    out = np.full(W, 999.0)
    for x in range(max(0, x0), min(W, x1)):
        out[x] = interp(pts, x) + (n(x / sc) - 0.5) * amp * rough
    return np.round(out)


def cloud(img, P, cx, cy, w, h, seed):
    """A small fair-weather cumulus: overlapping lobes, lit crown, shaded foot that is never ruled."""
    r = rng(seed)
    cl = P.ramp('cloud')
    lobes = []
    x = cx - w / 2.0
    while x < cx + w / 2.0:
        rw = 3 + r.random() * 3
        t = 1 - 0.6 * abs(x - cx) / (w / 2.0 + 1)
        lobes.append((x + rw * 0.5, cy - h * 0.5 * t + r.random() * 1.5, rw * 1.1, h * 0.6 * t + 1.5))
        x += rw * 0.9
    bn = vnoise(seed + 3)
    for (lx, ly, rw, rh) in lobes:
        for y in range(int(ly - rh) - 1, int(ly + rh) + 2):
            for xx in range(int(lx - rw) - 1, int(lx + rw) + 2):
                u, v = (xx + 0.5 - lx) / rw, (y + 0.5 - ly) / rh
                if u * u + v * v <= 1.0 and 0 <= xx < W and 0 <= y < H and y <= cy + 1 + bn(xx / 2.5) * 2:
                    img[y, xx] = cl[0] if v < -0.2 else cl[1] if v < 0.45 else cl[2]


def flat_house(img, P, x, yb, w, h, lit=True, wins=(), night=False, lights=()):
    """A flat-roofed Berber house of pise/render: lit front, shaded side, a 2-row roof terrace edge, small
    dark windows (lit warm at night)."""
    ea = P.ramp('earth')
    side = max(2, w // 4)
    for y in range(yb - h, yb):
        for xx in range(x, x + w):
            top = y < yb - h + 2
            sh = xx >= x + w - side
            c = (ea[0] if not sh else ea[1]) if top else (ea[1] if not sh else ea[2])
            if not lit:
                c = ea[1] if top else ea[2] if not sh else ea[3]
            put(img, xx, y, c)
    for i, (dx, dy) in enumerate(wins):
        on = night and i in lights
        for k in range(2):
            put(img, x + dx, yb - h + dy + k, P('win') if (on or not night) else ea[3])


def drop_small(img, mask, cols, minpx):
    """Recolour 4-connected same-colour components (colours in `cols`, inside mask) smaller than minpx to the
    most common colour around them."""
    seen = np.zeros(img.shape, dtype=bool)
    for y0 in range(H):
        for x0 in range(W):
            if seen[y0, x0] or not mask[y0, x0] or img[y0, x0] not in cols:
                continue
            c = img[y0, x0]
            comp, st = [], [(y0, x0)]
            seen[y0, x0] = True
            while st:
                y, x = st.pop()
                comp.append((y, x))
                for (yy, xx) in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= yy < H and 0 <= xx < W and not seen[yy, xx] and img[yy, xx] == c and mask[yy, xx]:
                        seen[yy, xx] = True
                        st.append((yy, xx))
            if len(comp) < minpx:
                nb = {}
                cs = set(comp)
                for (y, x) in comp:
                    for (yy, xx) in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= yy < H and 0 <= xx < W and (yy, xx) not in cs and img[yy, xx] in cols:
                            nb[img[yy, xx]] = nb.get(img[yy, xx], 0) + 1
                if nb:
                    to = max(nb, key=nb.get)
                    for (y, x) in comp:
                        img[y, x] = to


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'ochre', 'earth'}, {'ochre', 'field'}, {'rock', 'ochre'}])
        self.sky = layer()
        paint_sky(P, self.sky, 112, calm=70, clamp=True)
        self.orb = (259, 13, 4.6) if night else (286, 16, 5.0)
        paint_orb(P, self.sky, *self.orb, crescent=night)
        self.skyset = set(P.ramp('sky'))
        land = self.land = layer()
        sn, rk, oc, hz = P.ramp('snow'), P.ramp('rock'), P.ramp('ochre'), P.ramp('haze')
        gr, ea, fd = P.ramp('green'), P.ramp('earth'), P.ramp('field')
        jun = P('juniper')
        n2, n3 = vnoise2(31), vnoise2(37)

        # 1. far side ridges (haze), low at the left so the title corner stays open
        far = profile([(0, 84), (24, 79), (50, 81), (80, 75), (110, 72), (140, 74), (320, 72)], 0, W, 2.5, 11, sc=5.0)
        for x in range(W):
            for y in range(int(far[x]), H):
                land[y, x] = hz[0] if y - far[x] < 3 and n2(x / 5.0, 2.0) > 0.45 else hz[1]

        # 2. the Toubkal massif: a long high wall, the crest broken into broad blunt teeth (no spikes)
        crest = [(100, 80), (114, 70), (126, 62), (138, 56), (148, 52), (156, 54), (164, 48), (174, 46), (182, 47),
                 (190, 42), (198, 39), (205, 40), (212, 44), (220, 43), (228, 47), (238, 45), (248, 50),
                 (258, 56), (268, 62), (278, 60), (288, 56), (298, 53), (308, 56), (320, 60)]
        mt = profile(crest, 98, W, 1.0, 13, amp=1.2, sc=2.0)
        self.skyline = np.minimum(far, mt)
        # spurs fan down from the crest (xr bends fall lines outward with depth, never inward), uneven gaps
        gullies = [121, 146, 166, 209, 236, 291]                 # uneven gaps: buttresses of different widths
        SX, LF = 200.0, 70.0
        ridges_ = [150, 200, 247, 292]
        sv = vnoise(17)
        ledges = []                                            # stand-alone ledge lenses read as slashes
        for x in range(98, W):
            if mt[x] >= 999:
                continue
            for y in range(int(mt[x]), H):
                d = y - mt[x]
                xr = SX + (x - SX) / (1.0 + d / LF)
                g = min(gullies, key=lambda s: abs(s - xr))
                u = xr - g                                         # signed px from the nearest gully
                lit = u > 0 or abs(u) > 7 + sv(xr / 3.0 + 80) * 5     # broad buttress faces take the noon sun
                gw = 1.2 + d * 0.025                               # gully half-width grows down the face
                ing = abs(u) < gw
                # calm snow mantle: smooth lower edge, broad blunt couloir tongues (depth < half width)
                depth = 13 + (sv(x / 14.0) - 0.5) * 7 + max(0, 55 - mt[x]) * 0.3
                tongue = max(0.0, math.cos(min(1.0, abs(u) / (gw * 1.6)) * math.pi / 2)) ** 1.5 * 7
                for (bg_, bw_, bd_) in ((151, 12.0, 11.0), (197, 15.0, 17.0), (241, 13.0, 15.0)):   # broad snow bays
                    if abs(xr - bg_) < bw_:
                        tongue = max(tongue, math.cos(abs(xr - bg_) / bw_ * math.pi / 2) ** 1.3 * bd_)
                if d < depth + tongue:
                    rid = min(ridges_, key=lambda s: abs(s - xr))      # a few broad shaded snow planes
                    c = sn[1] if (rid - 11 - d * 0.15 < xr <= rid) else sn[0]
                else:
                    q = n2(x // 2 / 4.0 + 40, y / 5.0)
                    if ing:
                        c = rk[2] if q > 0.4 else rk[3]           # the gully floor in shade
                    elif lit:
                        c = rk[0] if q > 0.3 else rk[1]           # sunlit spur faces, warm grey-brown
                    else:
                        c = rk[1] if q > 0.62 else rk[2]
                    if d > depth + 40 + sv(xr / 4.0 + 50) * 26 and n3(x // 2 / 3.0 + 9, y / 7.0) < 0.5:
                        c = oc[2] if lit else oc[3]               # scree aprons warming toward the foot
                land[y, x] = c
        # snow lying on a few ledges below the mantle: sloping lenses, lit tops, never stand-alone slashes
        for (lx_, ly_, lw) in ledges:
            for x in range(lx_ - lw // 2, lx_ + lw // 2):
                t = abs(x - lx_) / (lw / 2.0)
                th_ = 3 if t < 0.5 else 2
                yy = int(ly_ + (x - lx_) * 0.25)
                for k in range(th_):
                    if 0 <= yy + k < H and land[yy + k, x] in rk:
                        land[yy + k, x] = sn[1] if k else sn[0]
        # 3. the bare ochre slopes in front of the wall: a big rounded mountain at the left (ref-1), the
        #    long spur running down to Aroumd at the right
        lm = profile([(0, 98), (30, 90), (60, 80), (84, 72), (100, 70), (116, 74), (140, 90), (166, 110),
                      (190, 126), (210, 140)], 0, 212, 1.6, 19, amp=1.4)
        rm = profile([(196, 132), (214, 120), (232, 108), (252, 98), (272, 92), (296, 88), (320, 86)],
                     194, W, 1.6, 23, amp=1.4)
        r = rng(5)
        for top, sd, lx in ((rm, 41, 250), (lm, 43, 96)):
            ns = vnoise2(sd)
            for x in range(W):
                if top[x] >= 999:
                    continue
                for y in range(int(top[x]), H):
                    d = y - top[x]
                    q = ns(x // 2 / 3.5, y / 4.5)
                    xr = lx + (x - lx) / (1.0 + d / 45.0)               # dry spurs fanning down the slope
                    sp = ns(xr / 9.0 + 7, 3.0) - 0.5 + (ns(x // 2 / 6.0, y / 14.0 + 20) - 0.5) * 0.6
                    lit = sp > -0.12
                    c = (oc[0] if q > 0.66 else oc[1]) if lit else (oc[2] if q > 0.3 else oc[3])
                    if d < 2:
                        c = oc[0] if x > lx else oc[1]
                    if d > 6 and ns(xr / 2.5 + 31, y / 16.0) < 0.14:
                        c = rk[0] if lit else rk[1]                     # rock outcrops drawn down the fall line
                    yt = y + math.sin(x / 17.0 + sd) * 2.5
                    if 116 < y < 150 and d > 8 and ns(x / 11.0 + 70, y / 9.0) > 0.58 and int(yt) % 6 in (0, 1):
                        c = oc[3] if int(yt) % 6 == 1 else oc[0]        # old terrace walls on the lower slopes
                    land[y, x] = c
            # junipers and holm oaks: grouped in stands strung down gullies and along old terrace edges, bare
            # ground between the stands (never an even sprinkle)
            stands = [(0.05, 0.3), (0.14, 0.55), (0.24, 0.2), (0.31, 0.7), (0.4, 0.35), (0.52, 0.6), (0.63, 0.25),
                      (0.72, 0.5), (0.83, 0.3), (0.93, 0.6)]
            for si, (fx, fy) in enumerate(stands):
                sx_ = int(fx * W + (r.random() - 0.5) * 16)
                if sx_ < 0 or sx_ >= W or top[sx_] >= 999:
                    continue
                sy_ = top[sx_] + 6 + fy * 34
                along_gully = si % 3 != 1
                vx, vy = ((0.35, 1.0) if along_gully else (1.0, 0.12))
                ln = 10 + r.random() * 12
                for k in range(9 + int(r.random() * 7)):
                    t_ = r.random()
                    j = (r.random() - 0.5) * (4.0 if along_gully else 2.5) * (1 - abs(t_ - 0.5))
                    x = int(sx_ + vx * t_ * ln + (-vy) * j)
                    y = int(sy_ + vy * t_ * ln + vx * j * 0.5)
                    if x < 0 or x >= W - 4 or y >= H - 1 or top[min(max(x, 0), W - 1)] >= 999:
                        continue
                    if y < top[x] + 3:
                        continue
                    sz = 2 + (1 if r.random() < 0.45 else 0)
                    for dx in range(sz):
                        for dy in range(sz - (1 if dx in (0, sz - 1) and sz == 3 else 0)):
                            put(land, x + dx, y - dy, jun)
                    put(land, x + sz, y, rk[3])
                    put(land, x + sz, y - 1, rk[3])
        self.skyline = np.minimum(self.skyline, np.minimum(lm, rm))
        # drop tiny shade islands on the slopes (2-8 px specks read as glyphs at app size)
        slope = np.zeros((H, W), dtype=bool)
        for x in range(W):
            t_ = min(lm[x], rm[x])
            if t_ < 999:
                slope[int(t_) + 2:, x] = True
        drop_small(land, slope, set(oc), 18)
        # a stony mule track zigzagging up the big left slope, and a herd of black Berber goats grazing on it
        for (xa, ya, xb, yb_) in ((150, 138, 112, 128), (112, 128, 136, 118), (136, 118, 98, 108),
                                  (98, 108, 118, 99)):
            n_ = max(abs(xb - xa), abs(yb_ - ya))
            for i in range(n_ + 1):
                xx = int(round(xa + (xb - xa) * i / float(n_)))
                yy = int(round(ya + (yb_ - ya) * i / float(n_)))
                if land[yy, xx] in oc:
                    put(land, xx, yy, oc[0])
                    put(land, xx, yy + 1, oc[2])
        for gi, (gx_, gy_) in enumerate(((62, 116), (67, 118), (71, 115), (76, 119), (80, 116), (70, 122),
                                         (85, 121))):
            if night or land[gy_, gx_] not in oc:                       # at night the herd is penned
                continue
            f_ = 1 if gi % 3 else -1
            for (dx, dy) in ((0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1), (3, 1)):
                put(land, gx_ + dx, gy_ + dy, P('trunk'))
            hx_ = gx_ + (4 if f_ > 0 else -1)
            put(land, hx_, gy_ + 1, P('trunk'))                       # head down to the scrub
            put(land, hx_, gy_ + 2, P('trunk'))
            put(land, gx_ + (0 if f_ > 0 else 3), gy_ - 1, P('trunk'))       # a short upturned tail

        # 4. the irrigated valley floor: a green ribbon of terraces, walnuts and poplars under the ochre slopes
        vf = profile([(20, 150), (60, 144), (110, 140), (150, 138), (190, 140), (230, 146), (270, 150),
                      (320, 152)], 0, W, 1.2, 47, amp=1.4)
        for x in range(W):
            for y in range(int(vf[x]), H):
                d = y - vf[x]
                plot = int((x - (y - 140) * 1.3) // 29)                    # irrigated plots, slanting lanes
                yc = y + math.sin(x / 15.0 + plot) * 2.5 + (plot * 7) % 4
                band = int(yc // 5)
                q = n3(plot * 2.9 + band * 0.7, band * 1.7)
                if (x - (y - 140) * 1.3) % 29 < 2 and d > 1:
                    c = oc[2]                                            # an irrigation lane between plots
                elif int(yc) % 5 >= 3:
                    c = oc[2] if int(yc) % 5 == 3 else oc[3]          # dry-stone risers, 2 rows
                else:
                    c = gr[0] if q > 0.62 else gr[1] if q > 0.34 else fd[0] if q > 0.18 else gr[2]
                land[y, x] = c

        # the Mizane's wide grey-pink boulder bed winding down from below Aroumd (ref-3), a thin water channel
        river = [(186, 139), (198, 145), (212, 149), (228, 154), (246, 159), (264, 162), (290, 166)]
        sky_c = P.ramp('sky')
        for i in range(len(river) - 1):
            (xa, ya), (xb, yb_) = river[i], river[i + 1]
            for x in range(xa, xb):
                t = (x - xa) / float(xb - xa)
                cy = ya + (yb_ - ya) * t
                hw = 1.5 + (cy - 139) / 7.0
                for y in range(int(cy - hw), int(cy + hw) + 1):
                    q = n2(x // 2 / 1.5 + 500, y / 1.5)
                    c = rk[0] if q > 0.55 else ea[1] if q > 0.3 else rk[1]
                    if abs(y - cy - math.sin(x / 6.0) * hw * 0.4) < 0.9:
                        c = sky_c[3] if not night else sky_c[4]        # the braided channel catching the sky
                    put(land, x, y, c)
        # the mule track continuing up the valley to Aroumd between the plots, two trekkers on it
        for (xa, ya, xb, yb_) in ((170, 170, 176, 160), (176, 160, 184, 150), (184, 150, 190, 142)):
            for y in range(yb_, ya + 1):
                t = (y - ya) / float(yb_ - ya)
                cx = xa + (xb - xa) * t
                for x in range(int(cx) - 1, int(cx) + 2):
                    put(land, x, y, oc[0] if x >= int(cx) else oc[2])     # pale dusty track, shaded verge
        if not night:
            rg = P.ramp('rug')
            for (hx_, hy_, jacket) in ((177, 158, rg[0]), (181, 153, rg[1])):
                for (dy, c) in ((-5, ea[2]), (-4, jacket), (-3, jacket), (-2, rk[3]), (-1, rk[3])):
                    put(land, hx_, hy_ + dy, c)
                    put(land, hx_ + 1, hy_ + dy, c if dy != -4 else rk[1])      # a grey rucksack
        # walnut groves: rounded dense crowns, lit on the sun side, in clumps with gaps
        def crown(img, cx, cb, rr, seed):
            bn = vnoise(seed)
            cy = cb - rr
            for y in range(int(cy - rr) - 2, int(cb) + 1):
                for x in range(int(cx - rr * 1.2) - 1, int(cx + rr * 1.2) + 2):
                    u, v = (x + 0.5 - cx) / (rr * 1.15), (y + 0.5 - cy) / rr
                    e = 1.0 + (bn(math.atan2(v, u) * 2.5 + 4) - 0.5) * 0.4
                    if u * u + v * v <= e:
                        q = n2(x // 2 / 2.0 + cx, y / 2.0)
                        s = -u * 0.7 + v * 0.8 + (n3(x / (1.0 + rr * 0.22) + cx, y / (1.0 + rr * 0.22)) - 0.5) * 1.1  # lit upper right, leaf clumps
                        put(img, x, y, gr[0] if s < -0.45 and q > 0.25 else gr[1] if s < 0.15 else gr[2] if s < 0.7 or q > 0.7 else gr[3])
            tw = 3 if rr >= 8 else 2
            for y in range(int(cb) - (2 if rr >= 8 else 0), int(cb) + (int(rr * 0.45) if rr >= 8 else 2)):
                for k in range(tw):
                    put(img, cx + k, y, P('trunk'))

        def poplar(img, x, yb, h):
            for y in range(yb - h, yb + 1):
                t = (y - (yb - h)) / float(h)
                hw = 1 if t < 0.15 else 2
                for xx in range(x - hw + 1, x + hw + 1):
                    put(img, xx, y, gr[1] if xx <= x else gr[2])
            put(img, x, yb + 1, P('trunk'))
            put(img, x + 1, yb + 1, P('trunk'))

        rw = rng(9)
        for (gx, n_, spread) in ((60, 6, 30), (128, 5, 26), (176, 4, 18), (262, 6, 30)):
            for i in range(n_):
                cx = gx + (rw.random() - 0.5) * spread * 2
                cb = vf[int(np.clip(cx, 0, W - 1))] + 4 + rw.random() * 7
                crown(land, cx, cb, 3.2 + rw.random() * 2.2, 100 + gx + i)
        for (px_, h_) in ((96, 16), (101, 13), (106, 17), (150, 14), (155, 16), (232, 15), (238, 12)):
            poplar(land, px_, int(vf[px_]) + 8, h_)                     # poplars along the river and ditches

        # the Kasbah du Toubkal on its rocky knoll above the trees (notes, ref-6): a crenellated earthen block
        # with a roof terrace and a taller corner tower, lit windows at night
        kx0, kb = 168, 134
        for x in range(kx0 - 10, kx0 + 26):                              # the knoll: ochre rock, lit left
            top = kb - 1 + int(((x - (kx0 + 8)) / 18.0) ** 2 * 9)
            for y in range(top, int(vf[x]) + 6):
                q = n2(x // 2 / 2.5 + 300, y / 3.0)
                put(land, x, y, (oc[1] if q > 0.5 else oc[2]) if x < kx0 + 10 else (oc[2] if q > 0.5 else oc[3]))
        for (bx, bw, bh, fc) in ((kx0, 14, 9, ea[0]), (kx0 + 12, 5, 13, ea[1])):   # main block, corner tower
            for y in range(kb - bh, kb + 1):
                for x in range(bx, bx + bw):
                    put(land, x, y, fc if x < bx + bw - 2 else ea[3])
            for x in range(bx, bx + bw):                                     # merlons (2 px, 1 px gaps)
                if (x - bx) % 3 != 2:
                    mc = ea[0] if bw == 5 else fc                                # the tower's merlons catch the light
                    put(land, x, kb - bh - 1, mc if x < bx + bw - 2 else ea[3])
                    put(land, x, kb - bh - 2, mc if x < bx + bw - 2 else ea[3])
            for x in range(bx, bx + bw - 2):                                 # the parapet's cast shadow, 2 rows
                put(land, x, kb - bh + 1, ea[2])
                put(land, x, kb - bh + 2, ea[2])
        for (wx, wy, on) in ((kx0 + 3, kb - 5, True), (kx0 + 7, kb - 5, False), (kx0 + 13, kb - 9, True),
                             (kx0 + 10, kb - 5, True)):
            for k in range(2):
                put(land, wx, wy + k, P('win') if (on or not night) else ea[3])
        # 5. Aroumd: flat-roofed earth houses stacked in tiers up its rocky spur (ref-3, ref-4)
        rh = rng(21)
        self.windows = []
        houses = []
        for tier in range(4):                                           # four tiers up the spur, rock between
            yb = 141 - tier * 6
            x0 = 198 + tier * 6 + int(rh.random() * 4)
            x1 = 262 - tier * 4
            x = x0
            while x < x1:
                w = 5 + int(rh.random() * 4)
                h = 5 + int(rh.random() * 2)
                if rh.random() < 0.72:
                    houses.append((x, yb + int(rh.random() * 2), w, h))
                x += w + (2 if rh.random() < 0.35 else 0)
        houses.sort(key=lambda t: t[1])
        for i, (x, yb, w, h) in enumerate(houses):
            wins = [(1, 2)] if w >= 5 else []
            flat_house(land, P, x, yb, w, h, lit=True, wins=wins, night=night, lights=(0,) if i % 5 == 2 else ())

        # 6. the near ground: Imlil's terraced fields and stone walls, its houses grown into the left slope,
        #    the stony mule path, a big walnut framing each side
        fg = self.fg = layer()
        ng = profile([(0, 158), (40, 162), (90, 168), (140, 172), (190, 170), (240, 166), (290, 160), (320, 156)],
                     0, W, 1.0, 61, amp=1.4)
        rng_plot = rng(62).random(16)
        for x in range(W):
            for y in range(int(ng[x]), H):
                d = y - ng[x]
                plot = int((x + (y - 160) * 0.9) // 37)                 # plots split by slanting lanes
                ph = int(rng_plot[plot % 16] * 6)
                pitch = 5 + plot % 3
                yc = y - ng[x] * 0.6 + math.sin(x / 19.0 + plot) * 1.5 + ph
                band = int(yc // pitch)
                q = n3(plot * 3.7 + band * 0.9, band * 1.3 + plot)
                yy = int(yc) % pitch
                yy = 4 if yy == pitch - 2 else 5 if yy == pitch - 1 else min(yy, 3)
                lane = (x + (y - 160) * 0.9) % 37 < 2
                if d < 2:
                    c = gr[1]
                elif yy >= 4:
                    c = oc[2] if yy == 4 else oc[3]                    # stone retaining walls, 2 rows
                else:
                    c = gr[1] if q > 0.55 else gr[2] if q > 0.3 else fd[0] if q > 0.15 else fd[1]
                if lane and d > 2:
                    c = fd[0] if (x + y) % 5 else fd[1]                 # a footpath lane between plots
                if y > H - 24 + (n2(x / 9.0 + 70, 3.0) - 0.5) * 8:      # the foot of the frame stays calm
                    c = gr[3] if (y - (H - 24)) + (n2(x / 12.0 + 90, y / 9.0) - 0.5) * 14 > 13 else gr[2]
                fg[y, x] = c
        # the stony path climbing from the frame foot up into the valley, a 3-4 px wide track
        path = [(150, H), (146, 196), (152, 186), (162, 178), (170, 172)]
        for i in range(len(path) - 1):
            (xa, ya), (xb, yb_) = path[i], path[i + 1]
            for y in range(yb_, ya + 1):
                t = (y - ya) / float(yb_ - ya)
                cx = xa + (xb - xa) * t
                hw = 1.5 + (y - 170) / 18.0
                for x in range(int(cx - hw), int(cx + hw) + 1):
                    put(fg, x, y, fd[0] if x < cx else fd[1])
        # Imlil: houses stacked into the left slope in two clusters, a square minaret with its lantern
        ih = rng(33)
        cl_ = []
        for (cx, cyb, nrow, half) in ((36, 170, 4, 26), (88, 173, 3, 18)):     # houses stacked up the slope
            for k in range(nrow):
                yb = cyb - k * 6
                x = cx - half + k * 4 + int(ih.random() * 4)
                while x < cx + half - k * 3:
                    w = 7 + int(ih.random() * 6)
                    h = 7 + int(ih.random() * 4)
                    if ih.random() < 0.85:
                        cl_.append((x, yb + int(ih.random() * 2), w, h, ih.random() < 0.3))
                    x += w - 1 + (3 if ih.random() < 0.25 else 0)
        cl_.sort(key=lambda t: t[1])
        for i, (x, yb, w, h, dark) in enumerate(cl_):
            wins = [(2, 3), (w - 4, 3)] if w >= 9 else [(2, 3)]
            flat_house(fg, P, x, yb, w, h, lit=not dark, wins=wins, night=night, lights=(0,) if i % 4 == 1 else ())
        # carpets hung out on the front walls of the lowest houses (Imlil's rug shops): striped red and indigo
        rug = P.ramp('rug')
        for (x, yb, w, h, dark) in sorted(cl_, key=lambda t: -t[1])[:6:2]:
            if w < 9:
                continue
            rx = x + w // 2 - 2
            for yy in range(yb - h + 2, yb - 1):                         # hung from the roof edge, 4 px wide
                for xx in range(rx, rx + 4):
                    k = yy - (yb - h + 2)
                    inner = 1 <= xx - rx <= 2 and 1 <= k <= h - 5
                    put(fg, xx, yy, rug[1] if inner else rug[0])
        # the minaret: a square tower ~4x the houses' storey, crenellated top, a small lantern
        mx, mb = 60, 160
        for y in range(mb - 28, mb):
            for x in range(mx, mx + 6):
                put(fg, x, y, ea[0] if x < mx + 4 else ea[2])
        for y in range(mb - 27, mb - 25):                                # the green-tiled band under the gallery
            for x in range(mx, mx + 6):
                put(fg, x, y, gr[2] if x < mx + 4 else gr[3])
        for x in range(mx - 1, mx + 7):                                  # the crenellated gallery
            put(fg, x, mb - 29, ea[1])
            put(fg, x, mb - 28, ea[1] if x < mx + 4 else ea[2])
        for x in (mx - 1, mx + 1, mx + 4, mx + 6):
            put(fg, x, mb - 30, ea[1])
        for y in range(mb - 35, mb - 29):                                # the lantern
            for x in range(mx + 1, mx + 5):
                put(fg, x, y, ea[0] if x < mx + 3 else ea[2])
        put(fg, mx + 2, mb - 36, ea[3])
        put(fg, mx + 3, mb - 36, ea[3])
        put(fg, mx + 2, mb - 37, ea[3])
        put(fg, mx + 3, mb - 37, ea[3])
        for y in range(mb - 20, mb - 17):                                # a window, the lamp at night
            put(fg, mx + 2, y, P('lamp') if night else P('win'))
            put(fg, mx + 3, y, P('lamp') if night else P('win'))
        # trees grown in the gaps of Imlil: a walnut between the clusters, a fig by the lower houses, poplars
        crown(fg, 66, 175, 5.0, 511)
        crown(fg, 112, 178, 4.0, 512)
        poplar(fg, 74, 164, 15)
        poplar(fg, 118, 168, 13)
        # big walnut trees framing the near corners, at near scale
        crown(fg, 10, 190, 13, 501)
        crown(fg, 300, 186, 15, 502)
        crown(fg, 274, 182, 8, 503)
        # a muleteer in a white djellaba leading a loaded mule up the path (noon); at night they are home
        if not night:
            mxs, my = 150, 186
            for dx in range(0, 10):                                     # the mule's body
                for dy in range(-6, -2):
                    if (dx, dy) in ((0, -6), (9, -6)):
                        continue
                    put(fg, mxs + dx, my + dy, rk[1] if dy == -6 else rk[2])
            for lx in (0, 1, 7, 8):                                     # legs, 2 px each
                for dy in (-2, -1, 0):
                    put(fg, mxs + lx, my + dy, rk[3])
            for (dx, dy) in ((9, -7), (10, -7), (10, -8), (11, -8), (11, -9), (12, -9), (12, -8), (13, -8),
                             (10, -6), (11, -7), (12, -7), (13, -7)):
                put(fg, mxs + dx, my + dy, rk[2])                         # neck and head, up the path
            put(fg, mxs + 11, my - 10, rk[3])
            put(fg, mxs + 12, my - 10, rk[3])                             # ears
            for dx in range(1, 8):                                      # the load: two sacks and a striped blanket
                for dy in (-9, -8, -7):
                    put(fg, mxs + dx, my + dy, P('robe') if dx < 4 else ea[1] if dy > -9 else ea[0])
            for dx in range(0, 9):
                put(fg, mxs + dx, my - 6, ea[2] if dx % 4 < 2 else ea[3])
            hx = mxs + 16                                               # the muleteer ahead, white djellaba
            for dy in range(-10, 0):
                put(fg, hx - 1, my + dy - 1, ea[1] if dy > -3 else P('robe'))
                put(fg, hx, my + dy - 1, P('robe'))
                put(fg, hx + 1, my + dy - 1, P('robe') if dy < -3 or dy > -2 else ea[1])
            for (dx, dy) in ((0, -12), (1, -12), (0, -13), (1, -13)):
                put(fg, hx + dx, my + dy, ea[2])                         # face under the hood
            put(fg, hx, my - 14, P('robe'))
            put(fg, hx + 1, my - 14, P('robe'))
            put(fg, hx - 1, my - 8, ea[3])                               # the lead rope hand
            for rx_ in range(mxs + 14, hx - 1):
                put(fg, rx_, my - 8, P('trunk'))                          # the lead rope to the mule's head
        despeckle(land, mask=land >= 0)
        self.cloud = layer()
        cloud(self.cloud, P, 278, 34, 22, 7, 71)
        cloud(self.cloud, P, 236, 24, 14, 5, 73)
        if not night:                                                    # red-billed choughs wheeling over the valley
            for (bx, by, up) in ((176, 30, 0), (186, 25, 1), (168, 35, 1)):
                for (dx, dy) in (((0, 0), (1, 1), (2, 1), (3, 0)) if up else ((0, 1), (1, 0), (2, 0), (3, 1))):
                    put(self.cloud, bx + dx, by + dy, P('bird'))
        self.stars = star_field(5, 120, 100)

    def frame(self, fi):
        P, night = self.P, self.night
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.minimum(self.skyline, H - 1).astype(int), sky=self.skyset)
        mark('stars', img)
        stamp(img, self.cloud)
        mark('clouds', img)
        stamp(img, self.land)
        mark('hero', img)
        stamp(img, self.fg)
        mark('foreground', img)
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
