"""Diamond Head (Le'ahi, 232 m) from Waikiki Beach, pixel art (Track B set). IN PROGRESS (pm9 first pair).

Native 320x205, one palette per time of day, x4 to the 1280x820 app crop. Hand-traced from ref-2 (telephoto from the
viewpoint) and ref-1/ref-3 (framing): a near-level rim with a steep cliff at the left end and the summit at the right
(seaward) end, a long smooth shoulder into the sea; a band of rust tuff cliffs under the rim, parallel gullies and
ribs on the green (December, wet season) flanks; a thin line of park trees and palms at the foot; the Kuhio Beach
towers on the left in front of the cone, the Gold Coast condos under the shoulder; turquoise reef water with surf
lines, the sand curving away on the left, leaning coconut palms. Night: moon, stars, lit towers and condos.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/diamond-head.py --out DIR [--loop]
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, stamp, rng, vnoise, vnoise2, Palette, paint_sky, paint_orb, star_field, draw_stars,  # noqa
                    cloud_sprite, blit, draw_birds, despeckle, save_still, save_gif, seam_diff, seam_step,
                    check_png, check_frame, mark, export_scene)

PEAK = 'diamond-head'
FRAME_MS, NF = 90, 72
HZ = 141                      # the far shore / sea line under the cone
SUMMIT = (214, 70)            # Le'ahi, right of centre (notes: summit ~5 deg up, right of centre)
GULLIES_DH = [-200, 34, 70, 94, 126, 146, 172, 204, 224, 256, 300, 700]   # gully lines at the rim (uneven spurs)

PAL = {
    'noon': dict(
        sky=['#3f7cc4', '#4d8bcf', '#609bd7', '#78acdf', '#93bee6', '#b0d0ec'],
        sun='#fffbea', cloud=['#ffffff', '#e3ebf2', '#bfcddc', '#9aafc6'],
        tuff=['#b9795a', '#9a5f48', '#7b4a3d', '#5e3a33'],                      # rust rim cliffs (ref-2)
        cone=['#8fae5e', '#6f9450', '#557a45', '#3f5f3a'],                      # December green flanks
        park=['#6a9a4c', '#2f5531', '#1f3b24'],
        tower=['#efe6d2', '#d3c7b0', '#aa9f8e', '#857c70'],
        peach=['#f0d3b8', '#dcb699', '#b8927a', '#8f7262'],                     # warm-tan towers (ref-2)
        glass=['#8d98a6'],
        water=['#7fd3cf', '#4fb9c0', '#2f97b0', '#23799d', '#1d6189'], foam=['#f4fbfa', '#c9ecea'],
        sand=['#e2cf9e', '#cdb582', '#b49a6a', '#937b55'],
        palm=['#5f8a3c', '#456c30', '#304f26'], trunk=['#9a8466', '#6e5c47'],
        bird='#2b3446', star='#ffffff', star2='#ffffff', lamp='#8d98a6',
    ),
    'night': dict(
        sky=['#04070f', '#080e1e', '#0d162e', '#132040', '#1a2a50', '#24365f'],
        sun='#f1edd8', cloud=['#5f6d93', '#4b587d', '#3b4566', '#2d3550'],
        tuff=['#3e3650', '#342d45', '#2a253a', '#211d2f'],
        cone=['#2c3a4c', '#243142', '#1d2838', '#16202e'],
        park=['#141c24', '#10161d', '#0b1016'],
        tower=['#47506a', '#3a4259', '#2e3549', '#23293a'],
        peach=['#4f4a66', '#423e58', '#35324a', '#29273b'],
        glass=['#ffcf6e'],
        water=['#2a4068', '#22365b', '#1b2c4e', '#152441', '#101c35'], foam=['#8f9cc0', '#5f6d93'],
        sand=['#2e3346', '#262a3b', '#1f2231', '#181a26'],
        palm=['#141a20', '#10151a', '#0b0f13'], trunk=['#1c1c24', '#15151b'],
        bird='#9aa6c8', star='#fff8e6', star2='#9aa6c8', lamp='#ffaf52',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def profile():
    """Skyline row per column (inf = no cone): steep cliff at the left end, near-level rim, raised summit at the
    seaward right end, then a long smooth shoulder down to the sea (ref-2)."""
    nz = vnoise(7)
    top = np.full(W, np.inf)
    sx, sy = SUMMIT
    for x in range(W):
        if x < 58:
            continue
        if x < 84:                                         # the steep west cliff of the rim (left end)
            t = (x - 58) / 26.0
            y = HZ - 8 - (HZ - 8 - 84) * (1 - (1 - t) ** 2.2)
        elif x < sx - 22:                                  # the long near-level rim, a slight rise to the right
            y = 84 - 4.0 * (x - 84) / (sx - 22 - 84) + 1.2 * (nz(x * 0.2) - 0.5)
        elif x <= sx:                                      # the summit knob
            t = (x - (sx - 22)) / 22.0
            y = 80 - (80 - sy) * (0.5 - 0.5 * math.cos(math.pi * t)) ** 0.8
        else:                                              # the seaward shoulder: steep then long and smooth
            t = (x - sx) / float(W - sx)
            y = sy + (HZ - 6 - sy) * (1 - (1 - t) ** 1.7) + 0.8 * (nz(x * 0.3 + 9) - 0.5)
        top[x] = y
    return top


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'cone', 'park'}, {'tower', 'sand'}, {'tuff', 'trunk'}, {'peach', 'sand'}, {'peach', 'tuff'}])
        self.sky = layer()
        paint_sky(P, self.sky, HZ, calm=70)
        self.orb = (276, 24, 4.6) if night else (282, 18, 5.5)       # upper left kept calm for the title
        paint_orb(P, self.sky, *self.orb, crescent=night)
        self.skyset = set(P.ramp('sky'))
        r = rng(23)
        self.clouds = []
        for (x, y, w, h) in ((132, 52, 34, 9), (236, 46, 26, 7), (176, 34, 18, 6), (98, 70, 46, 15),
                             (150, 72, 30, 10)):   # trade cumulus, two banked up behind the rim
            self.clouds.append((cloud_sprite(P, r, w, h), x, y))
        self.top = top = profile()
        self.land = layer()
        self.paint_cone()
        self.paint_shore()
        self.stars = star_field(808, 120, 110)
        self.fg = layer()
        self.paint_beach()

    def paint_cone(self):
        P, img, top = self.P, self.land, self.top
        tu, co = P.ramp('tuff'), P.ramp('cone')
        n2 = vnoise(31)
        sx, sy = SUMMIT
        for x in range(W):
            if not np.isfinite(top[x]):
                continue
            t0 = int(math.ceil(top[x]))
            band = 7 + int(round(4 * n2(x * 0.17))) if x < sx + 30 else max(2, 7 - (x - sx - 30) // 6)
            xq = (x // 2) * 2
            for y in range(t0, HZ):
                d = y - t0
                if d < band and x > 62:                      # the rust tuff cliff band under the rim
                    k = 0 if n2(xq * 0.21 + d * 0.3) > 0.55 else 1 if d < band - 2 else 2
                    img[y, x] = tu[k]
                    continue
                # a few broad spurs of different widths divided by shaded gullies (ref-2), not a periodic curtain:
                # each spur lit on its west side, slope tone east, a narrow dark gully core at its east edge
                xr = sx + (xq - sx) / (1.0 + (y - t0) / 200.0) + 2.0 * math.sin(y * 0.07 + xq * 0.02)   # pm10: ribs fan OUT downslope
                xr = (int(xr) // 2) * 2
                gl_ = GULLIES_DH
                j = 0
                while j < len(gl_) - 2 and xr >= gl_[j + 1]:
                    j += 1
                a_, b_ = gl_[j], gl_[j + 1]
                u = (xr - a_) / float(b_ - a_)
                lf = (0.55 if xq < sx + 6 else 0.75) + 0.1 * (n2(j * 3.7 + y * 0.05) - 0.5)
                cw = 3.0 / (b_ - a_)                          # the gully core ~3 px wide whatever the spur width
                k = 0 if u < lf else 1 if u < 1 - 2.2 * cw else 2 if u < 1 - cw else 3
                if xq >= sx + 6 and k == 3:
                    k = 2                                    # the seaward shoulder: softer gullies
                if y > HZ - 14 - int(5 * n2(x * 0.06 + 70)) + ((x // 2) % 3 == 0) * 2:
                    k = min(3, k + 1)                        # the lower flank in shade/haze toward the park
                img[y, x] = co[k]
            if t0 < HZ and x > 62:
                img[t0, x] = tu[0]                           # a lit rim lip
        despeckle(img, mask=img >= 0, passes=1)

    def paint_shore(self):
        """A thin line of Kapiolani Park trees and palms at the foot (~25 m: ~8 px), the Gold Coast condos under
        the shoulder, the Kuhio Beach towers on the left in front of the cone (taller than it, ref-1/ref-3)."""
        P, img = self.P, self.land
        pk, tw, gl = P.ramp('park'), P.ramp('tower'), P('glass')
        r = rng(41)
        nz = vnoise(42)
        for x in range(W):                                   # the park's low base under the crowns
            for y in range(HZ - 3, HZ):
                img[y, x] = pk[1] if y < HZ - 1 else pk[2]
        x = 0                                                # monkeypod/banyan domes of varied width, lit upper left
        while x < W:
            rad = 3.5 + 3.5 * r.random()
            cx, base = x + rad, HZ - 2
            hgt = rad * (0.6 + 0.3 * r.random()) + 2.5
            lw, lu = 1 + int(r.random() * 3), -0.5 + 0.9 * r.random()        # each crown its own lit cap
            for xx in range(int(cx - rad), int(cx + rad) + 1):
                if not (0 <= xx < W):
                    continue
                u = (xx + 0.5 - cx) / rad
                if abs(u) > 1:
                    continue
                tt = int(round(base - hgt * math.sqrt(1 - u * u)))
                for y in range(tt, base + 1):
                    lit = u < lu and y < tt + lw + (u < lu - 0.6)
                    img[y, xx] = pk[0] if lit else pk[1] if y < base - 1 else pk[2]
            x += int(rad * 1.4) + int(r.random() * 3)
        pr = rng(43)                                         # far-shore coconut palms (~25 m at ~2.5 km: ~9 px),
        for (px, ph) in ((98, 9), (103, 11), (144, 8), (149, 11), (155, 9), (170, 10), (175, 8),   # in groups of
                         (190, 11), (230, 9), (235, 11), (241, 8)):                             # varied height
            lean = int(pr.random() * 3) - 1
            for y in range(HZ - ph, HZ - 3):
                xo = px + (lean if y < HZ - ph + 3 else 0)
                img[y, xo] = pk[2]
                img[y, xo + 1] = pk[2]
            cx_ = px + lean
            sp = 3 + int(pr.random() * 2)
            for dx in range(-sp, sp + 2):                    # drooping fronds: arms arch down from a raised heart
                a_ = max(0.0, abs(dx - 0.5) - 0.5)
                yy = HZ - ph - 2 + int(round(a_ * a_ / sp * 0.9)) + (a_ >= sp - 0.5 and pr.random() < 0.5)
                img[yy, cx_ + dx] = pk[1]
                img[yy + 1, cx_ + dx] = pk[2]
            img[HZ - ph - 3, cx_] = pk[1]
            img[HZ - ph - 3, cx_ + 1] = pk[1]
        self.lights = []
        # Gold Coast condos (8-15 storeys at ~2.8 km: 5-9 px) under the seaward shoulder
        for (x0, w, h) in ((246, 9, 7), (257, 7, 9), (266, 11, 6), (280, 8, 8)):
            for x in range(x0, x0 + w):
                for y in range(HZ - 3 - h, HZ - 1):
                    img[y, x] = (tw[2] if y < HZ - 2 - h else tw[1]) if x < x0 + w - 2 else tw[2]   # pm10: hazed, with a parapet
            for y in range(HZ - 2 - h, HZ - 2, 2):
                for x in range(x0 + 1, x0 + w - 2, 2):
                    if r.random() < 0.45:
                        self.lights.append((x, y))
        # the Kuhio Beach towers (15-30+ storeys at 0.75-1.1 km). Lead pm9: they were bare slabs far taller than
        # the crater; ref-2 shows the nearest tower topping out about at the rim's height, so tops sit near the rim
        # line (~y 84-90 here) and step down toward the cone. Flat facades like the town blocks (no stripe stacks):
        # each tower one tone (cream or warm peach), a shaded east side, a darker parapet, a pale balcony stack.
        towers = ((0, 14, 98, 'tower', 0), (14, 20, 86, 'peach', 0), (36, 15, 104, 'tower', 1),
                  (53, 21, 92, 'peach', 1), (76, 12, 112, 'tower', 0), (90, 15, 118, 'peach', 0))
        for ti, (x0, w, tp, rn, tone) in enumerate(towers):
            rp = P.ramp(rn)
            sb = 3 if w >= 18 else 0                         # wide slabs step back near the top
            for x in range(x0, min(W, x0 + w)):
                side = x >= x0 + w - 4                       # the shaded east face
                col = ti % 2 == 0 and (x - x0) in (3, 4)     # a pale balcony stack on every other tower
                for y in range(tp, HZ):
                    if sb and y < tp + 5 and (x < x0 + sb or x >= x0 + w - sb):
                        continue                             # the set-back crown
                    yt = tp + (5 if sb and (x < x0 + sb or x >= x0 + w - sb) else 0)
                    if y < yt + 2:
                        img[y, x] = rp[2] if not side else rp[3]          # roof parapet
                        continue
                    k = (3 if tone else 2) if side else (0 if col and tone else tone)
                    if not side and w >= 15 and (x - x0) in (w // 2 - 1, w // 2):
                        k = min(3, tone + 1)                     # a recessed lanai column splits a wide face
                    elif False:                                  # pm10: no slab grid (flat facades, no windows by day)
                        k = 1                                    # faint balcony slabs every few floors
                    if False:
                        k = 0 if (y - tp) % 6 < 3 else 1                 # the balcony stack's floor slabs
                    img[y, x] = rp[k]
            for y in range(tp + 3, HZ - 4, 3):
                for x in range(x0 + 2, x0 + w - 5, 3):
                    if r.random() < 0.4 and not (sb and y < tp + 7 and (x < x0 + sb or x + 1 >= x0 + w - sb)):
                        self.lights.append((x, y))
        if self.night:
            for (x, y) in self.lights:
                img[y, x] = gl
                if x + 1 < W:
                    img[y, x + 1] = gl
        # pm10: Kuhio Beach park trees and palms in front of the towers' feet (ref-2: the towers rise from a palm
        # line, not straight out of the water)
        r2 = rng(44)
        x = 0
        while x < 112:
            rad = 2.5 + 2.5 * r2.random()
            cx, base = x + rad, HZ - 1
            hgt = rad * (0.7 + 0.3 * r2.random()) + 1.5
            for xx in range(int(cx - rad), int(cx + rad) + 1):
                if not (0 <= xx < W):
                    continue
                u = (xx + 0.5 - cx) / rad
                if abs(u) > 1:
                    continue
                tt = int(round(base - hgt * math.sqrt(1 - u * u)))
                for y in range(tt, base + 1):
                    img[y, xx] = pk[0] if (u < -0.1 and y < tt + 2) else pk[1] if y < base - 1 else pk[2]
            x += int(rad * 1.5) + int(r2.random() * 4)
        for (px, ph) in ((12, 12), (17, 14), (47, 11), (70, 13), (75, 10), (104, 12)):
            for y in range(HZ - ph, HZ - 2):
                img[y, px] = pk[2]
                img[y, px + 1] = pk[2]
            sp = 3 + (px % 2)
            for dx in range(-sp, sp + 2):
                a_ = max(0.0, abs(dx - 0.5) - 0.5)
                yy = HZ - ph - 2 + int(round(a_ * a_ / sp * 0.9))
                img[yy, px + dx] = pk[1]
                img[yy + 1, px + dx] = pk[2]
            img[HZ - ph - 3, px] = pk[1]
            img[HZ - ph - 3, px + 1] = pk[1]

    def paint_beach(self):
        """Reef water (turquoise near, blue-green over reef, a deeper band at the horizon), broken surf lines on the
        outer reefs, and the sand curving away on the left; two leaning coconut palms on the right."""
        P, fg = self.P, self.fg
        wa, fo, sa = P.ramp('water'), P.ramp('foam'), P.ramp('sand')
        nz = vnoise(52)
        n2 = vnoise(53)
        R2 = vnoise2(54)
        self.water_px = []
        for x in range(W):
            shore = 160 + 46 * (min(x, 220) / 262.0) ** 1.5 - max(0, x - 220) * 0.24   # sand curves away; the palm bank right
            shore += 2.0 * (nz(x * 0.1) - 0.5)
            for y in range(HZ, H):
                if y >= shore:
                    d = y - shore
                    xq = (x // 2) * 2
                    v = R2(xq / 30.0 + 11.0, (y // 2) * 2 / 7.0) + 0.6 * (y - 170) / 35.0 - 0.1   # pm10: 2-D trodden patches
                    fg[y, x] = sa[0] if d < 2 else sa[1] if d < 5 + 4 * n2(x * 0.05) else sa[1] if v < 0.4 else sa[2] if v < 0.85 else sa[3]
                    continue
                dd = (y - HZ) / float(H - HZ)
                reef = 0.14 < ((y // 2) * 2 - HZ) / float(H - HZ) < 0.52 and R2((x // 2) * 2 / 34.0 + 4.0, (y // 2) * 2 / 5.0) > 0.6   # lead pm10: 2-D reef patches (no box edges)
                k = 4 if y < HZ + 2 else 3 if dd < 0.1 + 0.04 * nz(x * 0.05) else 2 if reef else 1 if dd < 0.5 + 0.1 * n2(x * 0.03) else 0
                fg[y, x] = wa[k]
                if 0 < shore - y < (3 if nz(x * 0.06 + 33) > 0.45 else 2):   # pm10: the wash 2 rows where it runs flat
                    fg[y, x] = fo[0]                                     # the shore wash
                self.water_px.append((y, x))
        # surf lines on the outer reefs (Queens, Canoes): broken white crests, 2 rows, foam behind
        sr = rng(91)
        for (x0, x1, y0) in ((120, 176, 148), (190, 236, 146), (250, 300, 150), (60, 104, 156)):
            ph = sr.random() * 6
            for x in range(x0, x1):
                u = (x - x0) / float(x1 - x0)
                if nz(x * 0.08 + y0) < 0.2 or u < 0.04 or u > 0.96:
                    continue                                  # broken crests, gaps of varied length
                yc = y0 + int(round(1.2 * math.sin(x * 0.09 + ph)))   # the swell line bends
                th = 2 if 0.2 < u < 0.8 else 1
                for j in range(th + (3 if 0.15 < u < 0.85 else 1)):   # crest, foam, then a pale wash behind
                    yy = yc + j
                    if 0 <= yy < H and fg[yy, x] in wa:
                        fg[yy, x] = fo[0] if j < th else fo[1] if j == th else wa[0]
        # a naupaka hedge at the bottom-left corner (notes: beach shrubs, not savanna trees): a low leafy mound of
        # rounded clumps, lit on top, framing the sand
        pa0 = P.ramp('palm')
        hr = rng(77)
        for (cx, rad, ht) in ((-4, 16, 15), (14, 11, 10), (30, 8, 6)):
            for x in range(max(0, cx - rad), min(W, cx + rad + 1)):
                u = (x - cx) / float(rad)
                top = int(round(H - 1 - ht * math.sqrt(max(0.0, 1 - u * u)) - 1.5 * math.sin(x * 0.7)))
                for y in range(max(0, top), H):
                    d = y - top
                    clump = ((x // 3) + (y // 3)) % 3 == 0 and d > 2
                    fg[y, x] = pa0[0] if (d < 2 and u < 0.4) else pa0[1] if (d < 5 or clump) else pa0[2]
        # a few people at the waterline along the curving beach (~120-180 m: 1.7 m ~ 8-9 art px), day only
        if not self.night:
            tu, tw2, tr2, wa2 = P.ramp('tuff'), P.ramp('tower'), P.ramp('trunk'), P.ramp('water')
            for (px, py, shirt, ht) in ((26, 166, wa2[4], 9), (31, 167, tu[2], 8), (58, 171, tw2[0], 8),
                                        (92, 177, tu[0], 9)):
                for j in range(ht):
                    y = py - ht + 1 + j
                    if j < 2:
                        col = tu[1]                                  # head
                    elif j < ht - 4:
                        col = shirt
                    else:
                        col = tr2[0] if j < ht - 1 else tr2[1]        # legs
                    w_ = 3 if 2 <= j < ht - 4 else 2                 # pm10: shoulders + a hanging arm (no posts)
                    for dx in range(w_):
                        if 0 <= px + dx < W and 0 <= y < H:
                            fg[y, px + dx] = col if dx < 2 or j == 2 else tu[1]
        # an outrigger canoe (OC6, ~13 m) about 1 km out, just under the far shore (notes: ~10 art px), and a few
        # swimmers' heads in the shallows; day only
        if self.night:                                   # the towers' lights streak down the calm inner water
            gl = P('glass')
            rr = rng(97)
            for xs in range(2, 106, 5):
                if rr.random() < 0.35:
                    continue
                ln = 6 + int(rr.random() * 10)
                for y in range(HZ + 2, HZ + 2 + ln, 2):
                    if rr.random() < 0.75:
                        for dx in (0, 1):
                            if fg[y, xs + dx] in wa:
                                fg[y, xs + dx] = gl if y < HZ + 2 + ln // 2 else fo[1]
        if not self.night:
            # a striped-sail beach catamaran about 1.5 km out (notes: 12-15 m, mast 15-18 m: ~8 art px), in front
            # of the park line (ref-3 shows one with a blue-and-white sail)
            bx0, hy = 222, HZ + 3
            wh, bl = P.ramp('tower')[0], P.ramp('tuff')[0]     # pm10: red-and-white stripes (the dark blue merged into the sea)
            for j in range(8):                                   # the sail, wider toward the boom
                wdt = 1 + j // 2
                for dx in range(wdt):
                    fg[hy - 9 + j, bx0 + dx] = bl if (j // 2) % 2 else wh
            for x in range(bx0 - 2, bx0 + 6):
                fg[hy - 1, x] = P.ramp('trunk')[1]
                if x in (bx0 - 2, bx0 - 1, bx0 + 4, bx0 + 5):
                    fg[hy, x] = P.ramp('trunk')[1]
            hull, ama = P.ramp('trunk')[1], P.ramp('sand')[3]
            for x in range(160, 171):
                fg[143, x] = hull if 161 <= x <= 169 else fg[143, x]
            for x in (162, 165, 168):
                fg[142, x] = P.ramp("tower")[3]                 # paddlers
            for x in range(161, 169):
                fg[145, x] = ama if x in (161, 162, 167, 168) else fg[145, x]   # the ama on its booms
            for (hx, hy) in ((118, 166), (126, 168), (178, 163)):
                for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1)):
                    fg[hy + dy, hx + dx] = P.ramp('trunk')[1] if dy == 0 else P.ramp('water')[2]
        # two leaning coconut palms on the right. Lead pm9: long thin trunks read as strokes -> shorter, stouter
        # trunks (4 px tapering to 3, lit west side) with fuller crowns, leaning only a little into the frame
        pa, tr = P.ramp('palm'), P.ramp('trunk')
        for (bx, by, ht, lean) in ((298, 205, 84, -0.24), (272, 205, 64, -0.12)):
            pts = []
            for s in range(ht):
                t = s / float(ht)
                x = bx + lean * s * (0.6 + 0.6 * t)
                y = by - s
                pts.append((x, y))
                tw_ = 5 if t < 0.25 else 4 if t < 0.6 else 3
                for dx in range(tw_):
                    xx = int(round(x)) + dx
                    if 0 <= xx < W and 0 <= y < H:
                        fg[y, xx] = tr[0] if dx < tw_ - 1 else tr[1]
            cx, cy = pts[-1]
            for ang in (-3.1, -2.85, -2.6, -2.35, -2.05, -1.8, -1.57, -1.3, -1.05, -0.8, -0.5, -0.2, 0.1, 0.35, 2.85):
                ln = 18 + 6 * math.cos(ang * 1.7)
                for s in range(int(ln)):
                    t = s / ln
                    x = cx + math.cos(ang) * s
                    y = cy + math.sin(ang) * s * 0.85 + 14 * t * t
                    xx0, yy0 = int(round(x)), int(round(y))
                    for dy in (0, 1):
                        xx, yy = xx0, yy0 + dy
                        if 0 <= xx < W and 0 <= yy < H:
                            fg[yy, xx] = pa[0] if dy == 0 and t < 0.6 else pa[1] if t < 0.8 else pa[2]
                    # leaflets hanging from the rachis: a feathered frond, longer mid-frond, 2 px apart
                    if s % 2 == 0 and 0.12 < t < 0.95:
                        lf = int(round(5 * math.sin(math.pi * t)))
                        for j in range(2, 2 + lf):
                            for dx in (0, 1):
                                xx, yy = xx0 + dx + (j // 3) * (1 if math.cos(ang) > 0 else -1), yy0 + j
                                if 0 <= xx < W and 0 <= yy < H and fg[yy, xx] not in pa:
                                    fg[yy, xx] = pa[1] if j < 2 + lf - 1 else pa[2]
            for (dx, dy) in ((-1, 1), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2)):          # the coconut cluster
                xx, yy = int(round(cx)) + dx, int(round(cy)) + dy
                if 0 <= xx < W and 0 <= yy < H:
                    fg[yy, xx] = tr[1]

    def frame(self, fi):
        P, night = self.P, self.night
        img = self.sky.copy()
        mark('sky', img)
        if night:
            below = np.where(np.isfinite(self.top), np.minimum(self.top, H - 1), HZ).astype(int)
            draw_stars(P, img, self.stars, fi, NF, below=below, sky=self.skyset)
        mark('stars', img)
        for (spr, x, y) in self.clouds:
            blit(img, spr, x, y)
        mark('clouds-back', img)
        stamp(img, self.land)
        mark('hero', img)
        if not night:
            draw_birds(img, P('bird'), fi, NF, 60, ymax=110)
        mark('birds', img)
        stamp(img, self.fg)
        # the sun's (moon's) glitter path: one column of short bright dashes under the orb, shimmering in place
        wa, fo = P.ramp('water'), P.ramp('foam')
        ox = int(self.orb[0])
        for y in range(HZ + 2, H, 2):
            hw = 1 + (y - HZ) // 14
            for x in range(ox - hw, ox + hw + 1):
                if 0 <= x < W and img[y, x] in wa and (x * 3 + y + fi // 18) % 4 == 0:
                    img[y, x] = fo[0]
                    if x + 1 < W and img[y, x + 1] in wa:
                        img[y, x + 1] = fo[0]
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
            save_gif(sc.P, frames, os.path.join(a.out, f'b-pixel-{PEAK}{"" if tod == "noon" else "-night"}-loop.gif'),
                     frame_ms=FRAME_MS)
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
