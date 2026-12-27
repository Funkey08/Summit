"""Mount Ararat from Khor Virap (pixel set, slot 5, eve-c1).

The famous Armenian view, looking south across the Ararat plain: Greater Ararat (5,137 m) fills the right two
thirds, a broad rounded ice dome on long concave flanks, its summer cap fraying into gully fingers over warm
brown-violet lava, the dark cleft of the Ahora gorge under the summit; Little Ararat's clean, snow-free cone on
the left beyond the saddle; both rising from a pale hazy foot. In front, the flat green plain with poplar rows,
orchards and flat-roofed villages; on its low rock hill the Khor Virap monastery (tan tuff walls with round
towers, the church of St Astvatsatsin with its drum and conical dome); vineyard rows in the near ground.
Night: crescent moon and stars, moonlit snow, lit village windows, the monastery floodlit warm.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/ararat.py --out <dir>
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, vnoise2, Palette, paint_sky, paint_orb, star_field,
                    draw_stars, cloud_sprite, blit, tree, house, save_still, check_png, check_frame, mark,
                    export_scene, despeckle, widen_hairlines, draw_birds)

PEAK = 'ararat'
FRAME_MS, NF = 90, 72
GX, GY = 206, 24                    # Greater Ararat's summit (native px): ~64 % of the width
LX, LY = 66, 52                     # Little Ararat's summit (photo: ~25 % lower than Greater, above the saddle)
HZ = 121                            # the hazy foot / far edge of the plain

PAL = {
    'noon': dict(
        sky=['#3d7bc6', '#4b8ad2', '#5e9bdb', '#78ade3', '#94bfe8', '#b2d1ec'],
        cloud=['#ffffff', '#e3eaf2', '#c2cfdd', '#9eaec4'],
        snow=['#fbfcfd', '#dfe6f0', '#bccadf', '#97a8c6'],
        rock=['#a88a86', '#8b737c', '#6f5e6e', '#56495c'],
        far=['#aeaab8', '#9b97aa', '#878499'],
        haze=['#9aa3c0', '#a8b8d2', '#94a6c4'],
        plain=['#b4bf84', '#9cad6c', '#839758', '#6a7e48'],
        straw=['#cdbf86', '#b3a46c'],
        poplar=['#7d9a4a', '#5f7a3a', '#465c2e'],
        tuff=['#d9bc90', '#bd9e76', '#987b5d', '#705a47'],
        hill=['#b29a78', '#97806a', '#7a6758', '#5e5048'],
        roof=['#a0583e', '#7a4232'], wall=['#e2d8c4', '#bfb3a0', '#8f8476'],
        vine=['#6f9a3c', '#557c30', '#3e5e26'], soil=['#b59870', '#987c5a'],
        win='#6a6070', sun='#fffbea', star='#ffffff', star2='#ffffff', lamp='#6a6070', dove='#fbfaf4',
    ),
    'night': dict(
        sky=['#04070f', '#080e1e', '#0d162e', '#132040', '#1a2a50', '#24365f'],
        cloud=['#6c7ba3', '#55638c', '#404d75', '#2e395b'],
        snow=['#c9d5f0', '#a5b2d8', '#808eba', '#5f6c98'],
        rock=['#3e4166', '#34375a', '#2b2e4d', '#232640'],
        far=['#3a3f64', '#33385a', '#2c3150'],
        haze=['#2c3a62', '#283559', '#232f50'],
        plain=['#253046', '#202a3e', '#1b2436', '#161e2e'],
        straw=['#2c3044', '#262a3c'],
        poplar=['#1e2a32', '#18222a', '#131b22'],
        tuff=['#e8b070', '#c08654', '#8e603e', '#5e4030'],
        hill=['#3a3646', '#302d3c', '#272532', '#1f1d28'],
        roof=['#22263a', '#181b2a'], wall=['#3c4058', '#30344a', '#25283a'],
        vine=['#1c2a2a', '#172222', '#121b1b'], soil=['#2a2a36', '#22222e'],
        win='#ffcf6e', sun='#f1edd8', star='#fff8e6', star2='#9aa6c8', lamp='#ffaf52', dove='#9aa6c8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def greater_top():
    """Rounded ice dome, a long concave east flank to the saddle, a longer gentler west shoulder (ref-3 profile,
    seen from the north so Little Ararat stands on the left)."""
    fz = vnoise(301)
    top = np.full(W, 999.0)
    for x in range(W):
        dx = x - GX
        if abs(dx) <= 26:
            y = GY + (dx / 26.0) ** 2 * 6.0 + (0.8 if -22 < dx < -8 else 0.0)   # broad ice dome, a flatter east cap
        elif dx < 0:
            s = min(1.0, (-dx - 26) / 104.0)
            y = GY + 6 + 58 * (1 - (1 - s) ** 1.35) + max(0, 108 - x) * 0.55   # dips under Little Ararat past the saddle
        else:
            # Khor Virap photo (Commons DJI_0016-3): west of the summit a long high snowy shoulder descends slowly,
            # then drops more steeply to the west foot (off frame)
            s = (dx - 26) / 1.0
            y = GY + 6 + s * 0.20 + max(0.0, s - 70) * 0.35
        if abs(dx) > 30:
            y += (fz(x * 0.09) - 0.5) * 2.2                          # rough lava skyline, never ruled
        top[x] = y
    return np.round(top).astype(int)


def little_top():
    top = np.full(W, 999.0)
    for x in range(W):
        dx = abs(x - LX)
        y = LY + 1.0 + max(0.0, dx - 2) * 0.66 - max(0.0, dx - 30) * 0.12   # clean cone, flaring at the foot
        top[x] = y if dx > 2 else LY
    return np.round(top).astype(int)


def poplar(img, x, base, h, ramp):
    """A Lombardy poplar: a narrow spindle 2-3 px wide (never a 1-px stick), lit left, dark right."""
    for k in range(h):
        hw = 1 if (1 <= k <= int(h * 0.7)) else 0
        xs = range(x - hw, x + hw + 1) if hw else (x, x + 1)
        for xx in xs:
            put(img, xx, base - k, ramp[0] if xx < x else (ramp[1] if xx == x else ramp[2]))


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'far'}, {'tuff', 'hill'}, {'plain', 'vine'}])
        self.sky = layer()
        paint_sky(P, self.sky, HZ - 4, calm=70, clamp=True)
        self.skyset = set(P.ramp('sky'))
        if night:
            paint_orb(P, self.sky, 292, 18, 4.0, crescent=True)
        self.stars = star_field(23, 120, 95)
        r = rng(29)
        self.cloud = (260, 76, cloud_sprite(P, r, 34, 14, cells=8, flat=0.35))   # midday cumulus on the west flank
        self.gt = greater_top()
        self.lt = little_top()
        self.lights = []
        self.mtn = self.paint_mountains()
        self.plain = self.paint_plain()
        self.near = self.paint_near()

    # ------------------------------------------------------------------ the two volcanoes
    def paint_mountains(self):
        P, night = self.P, self.night
        img = layer()
        snow, rock, far, hz = P.ramp('snow'), P.ramp('rock'), P.ramp('far'), P.ramp('haze')
        n2 = vnoise2(311)
        f1 = vnoise(312)
        fw = vnoise(313)
        # Little Ararat (32 km, bluer and lighter): bare in summer, lit east (left) face, a few dark ribs
        for x in range(W):
            for y in range(self.lt[x], HZ + 1):
                dx = x - LX
                th = math.atan2(dx, y - LY + 4)
                rib = n2(th * 10 + 3, (y - LY) * 0.08) > 0.62 and y > LY + 6
                k = 1 if dx > 1 else 0
                if rib:
                    k = min(2, k + 1)
                img[y, x] = far[k]
        # Greater Ararat
        fw2 = vnoise2(314)
        for x in range(W):
            for y in range(self.gt[x], HZ + 1):
                dx = x - GX
                dy = y - GY
                t = dy / float(HZ - GY)
                th = math.atan2(dx, dy + 14.0)
                side = 1 if th > 0.10 + (f1(dy * 0.08 + 5) - 0.5) * 0.25 else 0   # shaded west face, split on a spur
                line = 0.29 + (f1(x * 0.035 + 40) - 0.5) * 0.16 + max(0, abs(dx) - 50) * 0.0012
                nv = n2(th * 15.0 + 11, dy * 0.05 + 2) * 0.7 + n2(th * 34.0 + 3, dy * 0.16 + 7) * 0.3
                bare = (t - line) * 1.7 + 0.12
                if t < line or nv > bare + 0.17:                     # the cap, fraying into gully fingers (ref-4)
                    img[y, x] = snow[side + (1 if t > line + 0.05 else 0)]
                else:
                    k = 1 + side
                    if nv < 0.30 and t < 0.80:
                        k = side                                     # lit lava ribs between the gullies
                    gv = n2(th * 22.0 + 60, dy * 0.06 + 1)
                    if gv > 0.74 and 0.38 < t < 0.88:
                        k = min(3, k + 1)                            # dark gullies along the fall line, broken
                    img[y, x] = rock[k]
        # the Ahora gorge: the great dark cirque of the north face below the summit, east of it: a wide head
        # under the ice, narrowing down into its canyon; snow streaks on its walls
        for y in range(GY + 19, GY + 52):
            q = y - GY - 19
            c = GX - 16 - q * 0.10
            hw0 = 1.2 + 6.5 * (1 - q / 36.0) ** 1.3 if q < 36 else 1.2
            if q < 3:
                hw0 *= (0.55 + 0.15 * q)                             # the cirque's rounded head
            hl_ = hw0 + (fw(y * 0.35) - 0.5) * 1.6
            hr_ = hw0 * 0.8 + (fw(y * 0.35 + 50) - 0.5) * 1.4
            for x in range(int(round(c - hl_)), int(round(c + hr_)) + 1):
                if img[y, x] >= 0 and y >= self.gt[x] + 3:
                    if n2(x * 0.5 + 9, y * 0.12) > 0.70 and q < 22:
                        img[y, x] = snow[2]                          # snow streaks on the cirque walls
                    else:
                        img[y, x] = rock[3] if x > c - hl_ * 0.2 else rock[2]
        # the hazy foot: the flanks fade into the plain's heat haze in one soft, wavy step (no ruled band)
        for x in range(W):
            w1 = HZ - 6 + int(round((fw(x * 0.045 + 70) - 0.5) * 10))
            for y in range(max(w1, 0), HZ + 2):
                img[y, x] = hz[0] if not night else hz[1]
        widen_hairlines(img, img >= 0, min_len=4, side=1)
        widen_hairlines(img.T, (img >= 0).T, min_len=4, side=1)
        despeckle(img, img >= 0, passes=2)
        self.clean_flecks(img, set(int(v) for v in snow), 7, rock[1])
        self.clean_flecks(img, set(int(v) for v in rock), 7, snow[1])
        return img

    @staticmethod
    def clean_flecks(img, cols, min_px, repl):
        """Islands of `cols` smaller than min_px inside the land read as stray flecks: give them `repl`
        (or their surrounding colour)."""
        seen = np.zeros(img.shape, bool)
        for y0 in range(H):
            for x0 in range(W):
                if seen[y0, x0] or int(img[y0, x0]) not in cols:
                    continue
                comp, stack, border = [], [(y0, x0)], {}
                seen[y0, x0] = True
                while stack:
                    cy, cx = stack.pop()
                    comp.append((cy, cx))
                    for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= ny < H and 0 <= nx < W:
                            v = int(img[ny, nx])
                            if v in cols:
                                if not seen[ny, nx]:
                                    seen[ny, nx] = True
                                    stack.append((ny, nx))
                            else:
                                border[v] = border.get(v, 0) + 1
                if len(comp) < min_px and -1 not in border and border:
                    c = max(border, key=border.get)
                    for (cy, cx) in comp:
                        img[cy, cx] = c

    # ------------------------------------------------------------------ the Ararat plain
    def paint_plain(self):
        P, night = self.P, self.night
        img = layer()
        pl, st = P.ramp('plain'), P.ramp('straw')
        g2 = vnoise2(321)
        r = rng(322)
        for y in range(HZ - 2, H):
            d = (y - HZ) / float(H - HZ)
            for x in range(W):
                # fields as broad patches, longer and thinner toward the horizon (perspective)
                v = g2(x * (0.05 - d * 0.03) + 9, y * (0.30 - d * 0.18) + 3)
                if y < HZ + 3:
                    k = 0
                elif v > 0.66:
                    img[y, x] = st[0] if d < 0.35 else st[1]         # a few stubble/straw fields
                    continue
                else:
                    k = 0 if v < 0.30 else (1 if v < 0.52 else 2)
                    if d > 0.25:
                        k = min(3, k + 1)
                img[y, x] = pl[k]
        despeckle(img, img >= 0, passes=2)
        # villages with orchards and poplar rows (far: small; nearer: bigger), lanes first
        po = P.ramp('poplar')
        for (x0, x1, base, hw, hh, ph) in ((150, 196, HZ + 5, (3, 4), 2, 5), (232, 300, HZ + 7, (3, 5), 2, 6),
                                           (176, 236, HZ + 16, (4, 6), 3, 9), (262, 318, HZ + 22, (5, 6), 3, 11)):
            # orchard blobs behind the houses
            xx = x0
            while xx < x1:
                tree(img, xx + r.random() * 3, base - 1, 3 + int(hh * 0.8), 'broadleaf', po, P.ramp('roof'), r)
                xx += 5 + int(r.random() * 4)
            xx = x0 + 2
            while xx < x1 - hw[0]:
                w = hw[0] + int(r.random() * (hw[1] - hw[0] + 1))
                if r.random() < 0.8:
                    house(img, xx, base + int(r.random() * 2), w, hh, P, roof='flat' if r.random() < 0.6 else 'hip',
                          walls=('wall', 0, 1), roof_ramp='roof', night=night, lights=self.lights, r=r, win_p=0.75)
                xx += w + 2 + int(r.random() * 3)
            if night:                                                # street lamps along the village lane
                xx = x0 + 3
                while xx < x1:
                    put(img, xx, base + 2, P('lamp'))
                    xx += 6 + int(r.random() * 6)
            # poplar windbreaks along the lanes: short stands of uneven heights with gaps (not a barcode)
            xx = x0 - 6 + int(r.random() * 6)
            while xx < x1 + 6:
                n = 2 + int(r.random() * 4)
                for j in range(n):
                    poplar(img, xx, base + 2, ph + int(r.random() * 5) - 2, po)
                    xx += 3 + int(r.random() * 2)
                xx += 6 + int(r.random() * 10)
        # far poplar stands across the plain toward the left (the plain is lined with them)
        xx = 6
        while xx < 140:
            n = 2 + int(r.random() * 4)
            for j in range(n):
                poplar(img, xx, HZ + 9 + (j % 2), 4 + int(r.random() * 4), po)
                xx += 3 + int(r.random() * 2)
            xx += 9 + int(r.random() * 14)
        widen_hairlines(img, None, min_len=4, side=1)
        widen_hairlines(img.T, None, min_len=4, side=1)
        return img

    # ------------------------------------------------------------------ Khor Virap on its hill, vineyards
    def paint_near(self):
        P, night = self.P, self.night
        img = layer()
        hl, tf = P.ramp('hill'), P.ramp('tuff')
        vn, so, pl = P.ramp('vine'), P.ramp('soil'), P.ramp('plain')
        fz = vnoise(331)
        g2 = vnoise2(332)
        # the hill: a low rocky outcrop, flat-topped under the walls, a steeper left end, shaded right end
        self.hill_top = ht = np.full(W, 999)
        self.hill_foot = hf = np.zeros(W, int)
        for x in range(W):
            hf[x] = 167 + int(round((fz(x * 0.06 + 20) - 0.5) * 5))
            if 18 <= x <= 168:
                u = (x - 94) / 74.0
                bump = max(0.0, 1 - abs(u) ** 2.6)
                y = hf[x] - 24 * bump ** 0.55 + (fz(x * 0.15) - 0.5) * 2
                ht[x] = int(round(y))
                for yy in range(ht[x], hf[x] + 1):
                    d = yy - ht[x]
                    lit = x < 70 - d * 0.8                             # the east (left) face in the sun
                    k = 0 if (d < 2 or lit) else 1
                    if g2(x * 0.05 + 2, yy * 0.10) > 0.74 and d > 3:
                        k = 2                                          # a few rock outcrops
                    elif g2(x * 0.07 + 30, yy * 0.16 + 5) > 0.62 and d > 2 and x < 138:
                        img[yy, x] = P('straw', 1)                    # dry grass on the slopes
                        continue
                    if x > 138 - d * 0.6 and d > 2:
                        k = min(3, k + 2 if x > 150 else k + 1)        # the shaded west end
                    img[yy, x] = hl[k]
        # the monastery: walls with round towers around the church, on the hilltop (ref photos of Khor Virap)
        wb = 147                                                     # wall foot row
        wl, wr = 52, 140
        for x in range(wl, wr + 1):
            for y in range(wb - 7, min(wb + 2, ht[x] + 3)):
                img[y, x] = tf[1] if y > wb - 7 else tf[0]
            if (x - wl) % 5 in (1, 2):
                img[wb - 8, x] = tf[0]                               # merlons along the wall top
        # the small chapel of St Gevorg (over Gregory's pit) inside the east wall: gabled, a small drum + cone
        gx = 128
        for y in range(wb - 14, wb - 6):
            for x in range(gx - 5, gx + 6):
                img[y, x] = tf[0] if x < gx + 2 else tf[2]
        for k in range(1, 4):
            for x in range(gx - 5 + k, gx + 6 - k):
                img[wb - 14 - k, x] = tf[1] if x <= gx else tf[3]
        for y in range(wb - 21, wb - 17):
            for x in range(gx - 2, gx + 3):
                img[y, x] = tf[0] if x <= gx else tf[2]
        for k in range(0, 4):
            hw = max(0, 2 - k // 2 - (1 if k == 3 else 0))
            for x in range(gx - hw - 1, gx + hw + 1):
                img[wb - 22 - k, x] = tf[1] if x < gx else tf[3]
        for tx in (wl, 92, wr - 3):                                   # round towers: 5 px wide, lit left
            for y in range(wb - 12, wb + 2):
                for x in range(tx - 1, tx + 4):
                    img[y, x] = tf[0] if x < tx + 1 else (tf[1] if x < tx + 3 else tf[2])
            for x in range(tx - 1, tx + 4):
                img[wb - 13, x] = tf[2]
        # the church of St Astvatsatsin: gabled cross-plan body, a tall drum, a conical dome
        cx = 110
        for y in range(wb - 22, wb - 6):
            for x in range(cx - 14, cx + 15):
                img[y, x] = tf[0] if x < cx + 6 else tf[2]
        for k in range(1, 6):                                        # transept gables, end on
            for x in range(cx - 14 + k, cx - 4 - k + 1):
                img[wb - 22 - k, x] = tf[1]
            for x in range(cx + 4 + k, cx + 15 - k):
                img[wb - 22 - k, x] = tf[3]
        for y in range(wb - 34, wb - 22):                             # the drum
            for x in range(cx - 6, cx + 7):
                img[y, x] = tf[0] if x < cx + 2 else tf[2]
        for y in range(wb - 31, wb - 26):                             # narrow window slits in the drum
            for x in (cx - 3, cx + 4):
                img[y, x] = tf[3]
                img[y, x + 1] = tf[3]
        for k in range(0, 11):                                       # the conical dome, tip 2 px wide
            hw = max(0, int(round(6.8 - k * 0.66)))
            for x in range(cx - hw, cx + hw + 2):
                img[wb - 35 - k, x] = tf[1] if x <= cx else tf[3]
        for y in range(wb - 50, wb - 45):                            # the cross on the cone (photo), 2 px stem
            img[y, cx] = tf[3]
            img[y, cx + 1] = tf[3]
        for y in (wb - 49, wb - 48):
            for x in (cx - 1, cx + 2):
                img[y, x] = tf[3]
        for y in range(wb - 17, wb - 10):                             # the west door arch
            for x in (cx - 10, cx - 9):
                img[y, x] = tf[3]
        # bell tower over the west gate
        bx = 66
        for y in range(wb - 18, wb - 6):
            for x in range(bx, bx + 8):
                img[y, x] = tf[0] if x < bx + 5 else tf[2]
        for k in range(1, 5):
            for x in range(bx - 1 + k, bx + 9 - k):
                img[wb - 18 - k, x] = tf[1] if x < bx + 4 else tf[3]
        for y in (wb - 15, wb - 14, wb - 13):
            img[y, bx + 3] = tf[3]
            img[y, bx + 4] = tf[3]
        if night:                                                    # floodlit: a few warm lit openings
            for (x, y) in ((cx - 3, wb - 29), (cx - 2, wb - 29), (bx + 3, wb - 14), (bx + 4, wb - 14)):
                img[y, x] = P('win')
                self.lights.append((x, y))
        # the vineyards in front: rows converging toward the plain, soil between; the foot of the frame calm
        vx, vy = 214, 118
        for y in range(150, H):
            for x in range(W):
                if img[y, x] >= 0 and y <= hf[x]:
                    continue
                if y < hf[x] - 2 and not (18 <= x <= 168):
                    if y < 164:
                        continue
                calm = y >= H - 22 + int(round((fz(x * 0.04 + 9) - 0.5) * 3))
                if calm:
                    img[y, x] = pl[2] if g2(x * 0.03 + 5, y * 0.1) > 0.4 else pl[3]
                    continue
                if y < 164:
                    continue
                u = (x - vx) / float(y - vy)
                f = (u * 6.0) % 1.0
                img[y, x] = vn[1] if f < 0.42 else (vn[0] if f < 0.52 else so[0] if y < 172 else so[1])
        # near poplars at the hill's foot (bigger: nearer), a framing pair on the right
        po = P.ramp('poplar')
        r = rng(339)
        for (x, h) in ((22, 9), (31, 11), (40, 8), (150, 10), (159, 12), (167, 9), (196, 10), (205, 8)):
            tree(img, x, hf[min(W - 1, x)] + 1, h, 'broadleaf', po, P.ramp('soil'), r)   # apricot orchard at the foot
        for (x, base, h) in ((176, 166, 26), (181, 167, 22), (300, 170, 34), (306, 171, 30), (312, 172, 33)):
            for k in range(h):
                hw = 2 if (3 <= k <= int(h * 0.65)) else 1
                for xx in range(x - hw, x + hw + 1):
                    put(img, xx, base - k, po[0] if xx < x else (po[1] if xx <= x + 1 else po[2]))
        widen_hairlines(img, None, min_len=4, side=1)
        widen_hairlines(img.T, None, min_len=4, side=1)
        return img

    # ------------------------------------------------------------------ frame
    def frame(self, fi):
        P, night = self.P, self.night
        img = self.sky.copy()
        mark('sky', img)
        if night:
            below = np.minimum(np.minimum(self.gt, self.lt), H - 1).astype(int)
            draw_stars(P, img, self.stars, fi, NF, below=below, sky=self.skyset)
        mark('stars', img)
        mark('clouds-back', img)
        stamp(img, self.mtn)
        mark('hero', img)
        blit(img, self.cloud[2], self.cloud[0], self.cloud[1])     # in front of the flank (notes: midday cumulus)
        mark('cloud-flank', img)
        stamp(img, self.plain)
        mark('plain', img)
        stamp(img, self.near)
        mark('near', img)
        if not night:                                              # Khor Virap's white doves, released by visitors
            draw_birds(img, P('dove'), (fi + NF * 2 // 5) % NF, NF, 92,
                       flock=((0, 0), (-6, 4), (-11, -2), (-15, 6), (-20, 2), (-25, 5)), ymax=HZ)
        mark('birds', img)
        widen_hairlines(img, None, min_len=4, side=1)              # seams where layers meet (poplar stands)
        widen_hairlines(img.T, None, min_len=4, side=1)
        if night:
            for (x, y) in self.lights:
                if 0 <= x < W and 0 <= y < H:
                    img[y, x] = P('win')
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
