"""Volcan Villarrica from the Muelle La Poza, Pucon (pixel set, slot 5, stretch; in progress).

The lone stratovolcano slightly right of centre, its top half under summer snow broken into radiating streaks by
dark lava ribs (ref-1, ref-4), a gas plume drifting east (left) from the crater; dark forested ridges flank it;
across the small bay (300-800 m) the wooded Peninsula de Pucon with coigues, Lombardy poplars and timber chalets;
moored motorboats and two yachts on the calm bay, a floating dock from the left; the near shore of dark volcanic
sand and grass with reeds. Sun behind the camera (looking SSE in January): no glitter path.
Night: stars, moon, the crater and plume underside glowing red-orange from the lava lake, lit chalets and boats.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/villarrica.py --out <dir>
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, rng, vnoise, Palette, paint_sky, paint_orb, star_field, draw_stars,
                    cloud_sprite, blit, Mountain, tree, house, save_still, check_png, check_frame, mark,
                    export_scene)
from pixlib.canvas import widen_hairlines, despeckle, vnoise2

PEAK = 'villarrica'
NF = 72
K = 1.32                            # eve-c1 (lead: 'the volcano is small and far'): cone scaled about its summit
YA = 37                             # summit row (raised so the scaled cone keeps its foot behind the foothills)
YH = YA + int(round(54 * K))        # the cone's (hidden) foot row
SXO = 8                             # summit nudged right: the upper-left title sky stays clear of the plume
SH = 129                            # far shore / water line of La Poza (mirror axis just above)
AX2 = 2 * SH - 1                    # reflected row = AX2 - y
NEAR = 188                          # near shore top (mean)

PAL = {
    'noon': dict(
        sky=['#3f7fcc', '#4f8fd6', '#63a0de', '#7cb2e6', '#98c4ec', '#b4d5f0'],
        sun='#fffbea', cloud=['#ffffff', '#e4ebf3', '#c3d0de', '#9fb0c6'],
        snow=['#f7f9fc', '#d9e2ee', '#b3c1d6'],
        rock=['#6e6a70', '#57545c', '#433f48', '#312e36'],
        ridge=['#4f6a5a', '#41594d', '#344a41', '#283a34'],
        forest=['#4d6b3c', '#3c5731', '#2d4427', '#20321e'],
        poplar=['#6c8a3a', '#56722e', '#3f5524'],
        roof=['#5a3a30', '#3a2622'], wall=['#8a6a4c', '#6a5038', '#4a3828'], block=['#e8e4da', '#bdb6aa'],
        win='#3a3a44', trunk=['#5a4434', '#3a2c24'],
        water=['#5f8fb8', '#4f7fa8', '#41709a', '#355f86', '#2b4f72'],
        hull=['#f2f2f0', '#c8ccd2', '#8c96a4'], accent='#c8503a',
        sand=['#5a5450', '#45403e', '#332f2e'], grass=['#8aa04a', '#6c8438', '#50662a', '#3a4c20'],
        glow=['#ffb24a', '#e8642c', '#a83a26'], star='#ffffff', star2='#ffffff', lamp='#3a3a44',
        flagb='#2a4ca0', flagr='#d0342a',
    ),
    'night': dict(
        sky=['#050914', '#0a1124', '#0f1932', '#152242', '#1c2c52', '#253862'],
        sun='#f1edd8', cloud=['#7a86a8', '#5e6a8e', '#465174', '#323b5a'],
        snow=['#bcc8e6', '#94a2c8', '#6e7ca6'],
        rock=['#2c3046', '#23273a', '#1b1e2e', '#141623'],
        ridge=['#222c40', '#1c2537', '#171f2e', '#121926'],
        forest=['#1e2a2e', '#192328', '#141d21', '#10171b'],
        poplar=['#26302e', '#1f2826', '#19211f'],
        roof=['#1a1d28', '#10121a'], wall=['#3a3a48', '#2c2c38', '#20202a'], block=['#4a4c5c', '#3a3c4a'],
        win='#ffcf6e', trunk=['#14110f', '#0c0a09'],
        water=['#1f2c4e', '#1a2644', '#15203a', '#111a30', '#0c1426'],
        hull=['#6a7088', '#4c5268', '#363b4e'], accent='#ffcf6e',
        sand=['#2c2c36', '#24242d', '#1c1c24'], grass=['#2c3830', '#242f28', '#1d2621', '#171e1a'],
        glow=['#ffb24a', '#e8642c', '#a83a26'], star='#fff8e6', star2='#9aa6c8', lamp='#ffaf52',
        flagb='#1c2a5a', flagr='#5a2230',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def cone_line(sx):
    """Straight 30-35 deg flanks, a small flat crater top, the west (right) skirt longer than the east."""
    top = np.zeros(W, int)
    for x in range(W):
        dx = x - sx
        hw = (118.0 if dx < 0 else 150.0) * K
        d = max(0.0, abs(dx) - 3 * K) / hw
        top[x] = int(round(YA + (YH - YA) * min(1.0, d) ** 0.72))   # pm10: flanks flare at the foot (ref-4)
    return top


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'ridge'}, {'forest', 'ridge'}])
        self.M = M = Mountain(PEAK)
        self.sx = sx = int(round(M.sx)) + SXO
        self.top = cone_line(sx)
        r = rng(9)
        self.sky = layer()
        paint_sky(P, self.sky, YH, calm=70)
        self.skyset = set(P.ramp('sky'))
        if night:
            paint_orb(P, self.sky, 236, 20, 4.0, crescent=True)   # upper right: the title corner stays calm
        self.stars = star_field(13, 120, 100)
        # the plume: low lumpy cells trailing east (left) from the crater, thinning; a fair cumulus far right
        # the plume: one connected lumpy streak drifting east (left) from the crater, rising and thinning,
        # breaking into a last lump or two; lit top, shaded underside (no separate puffs)
        self.plume_img = pl = layer()
        cl = P.ramp('cloud')
        fp = vnoise(65)
        # pm10 (a tube read as a ribbon): the plume is a chain of overlapping round puffs along the drift path,
        # growing downwind, unioned into one mass; each column is lit on its top 2 rows, shaded on its lower third
        # eve-c1 (lead: 'a thin hose-like tube bent sideways'): a broad billowing column rooted in the whole
        # crater, rising first, then leaning and drifting east (left) as a chain of swelling round lobes; each lobe
        # lit on its upper right (sun high behind the camera), shaded on its underside; later lobes overlap earlier
        pm = np.zeros((H, W), bool)
        lobes = []
        d = 0.0
        while d < 34:
            rise = min(d, 9.0) * 1.1 + max(0.0, d - 9.0) * 0.30
            cx = sx + 1 - max(0.0, d - 4.0) * 1.05 + (fp(d * 0.4 + 3) - 0.5) * 2.0
            cy = YA - 3 - rise + (fp(d * 0.3 + 11) - 0.5) * 2.0
            rad = (4.2 + d * 0.17) * (0.72 + 0.56 * fp(d * 0.9 + 7))
            lobes.append((cx, cy, rad))
            if d > 6:                                              # billows: a smaller lobe on top, one under
                lobes.append((cx + rad * 0.35, cy - rad * (0.60 + 0.3 * fp(d + 41)), rad * (0.55 + 0.30 * fp(d + 5))))
                if fp(d * 1.7 + 9) > 0.45:
                    lobes.append((cx - rad * 0.5, cy + rad * 0.45, rad * 0.55))
            d += max(2.5, rad * 1.0)
        shade = np.zeros((H, W), np.int8)
        for (cx, cy, rad) in reversed(lobes):                      # downwind lobes first, the column on top
            for yy in range(int(cy - rad) - 1, int(cy + rad) + 2):
                for xx in range(int(cx - rad * 1.2) - 1, int(cx + rad * 1.2) + 2):
                    e = ((xx - cx) / 1.2) ** 2 + (yy - cy) ** 2
                    if e <= rad * rad and 0 <= yy < YA and 0 <= xx < W:
                        pm[yy, xx] = True
                        v = (yy - cy) / rad - 0.25 * (xx - cx) / rad
                        shade[yy, xx] = 0 if v < -0.35 else (2 if v > 0.40 else 1)
        for x in range(sx - 4, sx + 5):                            # rooted across the crater
            for y in range(YA - 4, YA):
                if not pm[y, x]:
                    pm[y, x] = True
                    shade[y, x] = 2
        for y, x in zip(*np.nonzero(pm)):
            pl[y, x] = cl[1 + int(shade[y, x])]                     # volcanic gas: pale grey, never paper white
        despeckle(pl, pl >= 0, passes=2)
        self.plume = []
        self.cloud = (256, 26, cloud_sprite(P, r, 40, 13, cells=11, flat=0.45))
        self.cone = self.paint_cone()
        self.mid = self.paint_ridges_and_shore()
        self.clean_flecks()
        self.water = np.zeros((H, W), bool)
        self.near = self.paint_near()

    # ------------------------------------------------------------------ the cone
    def paint_cone(self):
        P, sx, top = self.P, self.sx, self.top
        img = layer()
        mask = np.zeros((H, W), bool)
        f1, f2, f3 = vnoise(61), vnoise(62), vnoise(63)
        fb_c = vnoise(64)
        n2 = vnoise2(66)
        snow, rock = P.ramp('snow'), P.ramp('rock')
        for x in range(W):
            for y in range(top[x], YH + 2):
                mask[y, x] = True
                dy = (y - YA) / K                                  # slope coordinates of the unscaled cone
                dxx = (x - sx) / K
                th = math.atan2(dxx, dy + 5.0)
                u = th * 14.0 * (1 + 0.4 * abs(th)) + (f2(dy * 0.05) - 0.5) * 0.8
                g = f1(u + 20)
                sl = f1(u + 20.12) - f1(u + 19.88)
                t = (y - YA) / float(YH - YA)
                # pm10 (lead pm9: 'radial black stripes combed on the cone read as a striped tent'): ref-4 is a
                # whole white upper cone; below ~half height the snow breaks into irregular patches over dark
                # rock, patches elongated down the fall line (2-D noise in slope coordinates), bare near the foot
                line = 0.40 + (f3((sx + dxx) * 0.06) - 0.5) * 0.12
                nv = n2(th * 13.0 + 7, dy * 0.06 + 3) * 0.7 + n2(th * 30.0 + 40, dy * 0.20 + 9) * 0.3
                bare = (t - line) * 1.25 + 0.08 - 0.10 * min(1.0, max(0.0, (dxx - 25) / 30.0))   # long west skirt keeps snow streaks (ref-4)
                rib = t > line and nv < bare
                side = 1 if th > 0.02 + 0.30 * t + (f3(dy * 0.07 + 17) - 0.5) * 0.22 else 0       # shaded west flank, split along a spur
                if not rib:
                    # broad shade facets only (no radial shade lines): a low-frequency patch in slope coordinates
                    k = side
                    img[y, x] = snow[min(2, k)]
                else:
                    k = 1 + side
                    if t > 0.80 and fb_c((sx + dxx) * 0.07 + (YA + dy) * 0.3) > 0.5:
                        k = min(3, k + 1)                          # tephra-dusted lower cone, patchy
                    img[y, x] = rock[k]
        widen_hairlines(img, mask, min_len=4, side=1)
        widen_hairlines(img.T, mask.T, min_len=4, side=1)
        despeckle(img, mask, passes=2)
        for x in range(sx - 5, sx + 5):                           # crater: a 2-row dark rim across the flat top
            img[top[x], x] = rock[2] if x > sx else rock[1]
            img[top[x] + 1, x] = rock[2] if abs(x - sx) < 4 else img[top[x] + 1, x]
        self.cone_mask = mask
        return img

    def clean_flecks(self):
        """pm10: snow islands under ~8 visible px in the bare rock (counting only cone pixels the ridges leave
        visible) read as stray flecks: return them to rock."""
        img, sx = self.cone, self.sx
        snow, rock = self.P.ramp('snow'), self.P.ramp('rock')
        vis = (img >= 0) & (self.mid < 0)
        snowset = set(int(v) for v in snow)
        seen = np.zeros((H, W), bool)
        for y0 in range(H):
            for x0 in range(W):
                if seen[y0, x0] or not vis[y0, x0] or int(img[y0, x0]) not in snowset:
                    continue
                comp, stack = [], [(y0, x0)]
                seen[y0, x0] = True
                while stack:
                    cy, cx = stack.pop()
                    comp.append((cy, cx))
                    for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= ny < H and 0 <= nx < W and not seen[ny, nx] and vis[ny, nx] \
                                and int(img[ny, nx]) in snowset:
                            seen[ny, nx] = True
                            stack.append((ny, nx))
                if len(comp) < 8:
                    for (cy, cx) in comp:
                        img[cy, cx] = rock[2 if cx > sx else 1]

    # ------------------------------------------------------------------ ridges, foothills, far shore
    def paint_ridges_and_shore(self):
        P, night = self.P, self.night
        img = layer()
        rd, fo = P.ramp('ridge'), P.ramp('forest')
        fa, fb = vnoise(71), vnoise(72)
        gr2 = vnoise2(75)
        r = rng(73)
        # dark forested ridges flanking the cone: high on the left, low on the right (ref-1, ref-3)
        for x in range(W):
            if x < 150:
                ty = 78 + int(round(x * 0.16 + (fa(x * 0.06) - 0.5) * 8))
            else:
                ty = 101 + int(round((fa(x * 0.05 + 9) - 0.5) * 5))
            for y in range(ty, SH):
                k = 0 if y < ty + 2 else (1 if y < ty + 10 else 2)   # eve-c1: no darker blob stands (one tone fewer)
                img[y, x] = rd[k]
        # nearer foothill forest band with a crown line (overlaps the cone's foot: no ruled base)
        for x in range(W):
            ty = 101 + int(round((fa(x * 0.04 + 30) - 0.5) * 6 + 3 * math.sin(x * 0.021 + 1)))
            for y in range(ty, SH):
                img[y, x] = rd[1] if y < ty + 2 else (rd[2] if y < ty + 9 else fo[3])   # farther: bluer, lighter
        x = 0
        while x < W:                                               # crowns on the band's top edge (lumpy)
            ty = 101 + int(round((fa(x * 0.04 + 30) - 0.5) * 6 + 3 * math.sin(x * 0.021 + 1)))
            w = 4 + int(r.integers(0, 5))
            h = 2 + int(r.integers(0, 3))
            for dx in range(w):
                hc = int(round(h * math.sin(math.pi * (dx + 0.5) / w) ** 0.7))
                for k in range(hc):
                    put(img, x + dx, ty - k, rd[0] if dx < w // 2 else rd[1])
            x += w - 1
        # the peninsula: coigue crowns, poplar columns, chalets among them (600 m: chalet ~6 px, poplar ~20)
        lights = []
        items = []
        xs = 0
        grove = vnoise(74)
        # eve-c1 (lead: 'a dark busy shore band'): fewer, larger coigue masses, and a wooded rise climbing on the
        # right (the peninsula's hill, ref-1), so the band has one high side and one low side
        while xs < W + 4:
            gv = grove(xs * 0.05)                                  # groves: tall stands and low gaps
            rise = max(0.0, (xs - 200) / 120.0)
            if gv > 0.30 or rise > 0.2:
                items.append(('coigue', xs + int(r.integers(0, 4)),
                              int(10 + gv * 12 + rise * 14 + r.integers(0, 3)), int(rise * 10)))
            xs += 11 + int(r.integers(0, 6)) + (8 if gv < 0.35 and rise < 0.2 else 0)
        hill = np.zeros(W, int)                                    # the rise behind the crowns: one calm mass
        for x in range(W):
            hill[x] = int(round(SH - 4 - max(0.0, (x - 190) / 130.0) ** 0.8 * 22 - (fa(x * 0.08 + 70) - 0.5) * 3))
            for y in range(hill[x], SH):
                img[y, x] = fo[2] if y < hill[x] + 2 else fo[3]
        for (px, ph, pb) in ((26, 21, 2), (30, 18, 2), (34, 22, 1), (39, 16, 2), (122, 19, 0)):
            items.append(('poplar', px, ph, pb))
        houses = [(44, 12, 5), (57, 9, 4), (68, 11, 5), (150, 10, 4), (184, 14, 5), (198, 13, 6), (214, 8, 4),
                  (292, 12, 5), (306, 9, 4)]
        upslope = {1: 7, 2: 3, 8: 5}                              # chalets up the slope, behind front trees
        blocks = (4, 7)                                            # two 3-storey apartment blocks by the water

        def draw_house(j):
            hx, hw, hh = houses[j]
            before = img.copy()
            base = SH - 3 - upslope.get(j, 0)
            if j in blocks:
                house(img, hx, base, hw, 8, P, roof="flat", walls=('block', 0, 1), roof_ramp='roof',
                      night=night, lights=lights, r=r, win_p=0.8, storeys=3)
            else:
                house(img, hx, base, hw, hh, P, roof="gable", walls=('wall', 0, 1), roof_ramp='roof',
                      night=night, lights=lights, r=r, win_p=0.7)
            hmask[img != before] = True
        hmask = np.zeros((H, W), bool)
        items.sort(key=lambda it: -it[3])                          # back rows first
        drawn_up = False
        for (kind, x0, h, back) in items:
            if back == 0 and not drawn_up:                         # up-slope chalets between back and front trees
                for j in upslope:
                    draw_house(j)
                drawn_up = True
            base = SH - 1 - back
            if kind == 'coigue':
                tree(img, x0, base, h, 'broadleaf', fo[0:3], P.ramp('trunk'), r)
            else:
                pp = P.ramp('poplar')
                for k in range(h):
                    # pm10: a spindle (widest a third up, tapering to a 3-px tip), not a straight green bar
                    hw = 2 if (2 <= k <= int(h * 0.62)) else 1
                    for dx in range(-hw, hw + 1):
                        put(img, x0 + dx, base - k, pp[0] if dx < 0 else (pp[1] if dx == 0 else pp[2]))
        # pm10 (lead pm9: 'barcode reflections'): the coigue trunks stood in a row of dark bars along the shore and
        # doubled in the mirror; hide them in a dark understory (shrubs, ferns) as in ref-4
        trset = set(int(v) for v in P.ramp('trunk'))
        und = vnoise2(77)
        for y in range(SH - 28, SH):                               # eve-c1: also under the wooded rise
            for x in range(W):
                if int(img[y, x]) in trset and not hmask[y, x]:     # (house roofs may share the trunk browns)
                    img[y, x] = fo[3]
        # pm10: low shrubs along the shore under the crowns (the understory read as one ruled dark stripe)
        shb = vnoise(79)
        for x in range(W):
            sh = int(round(shb(x * 0.16) * 6 - 1))
            for k in range(max(0, sh)):
                y = SH - 2 - k
                if img[y, x] == fo[3]:
                    img[y, x] = fo[1] if k == sh - 1 else fo[2]
        for j in range(len(houses)):
            if j not in upslope:
                draw_house(j)
        despeckle(img, (img >= 0) & ~hmask, passes=2)          # crown-edge flecks (windows kept)
        for (lx, ly) in lights:                                    # lit windows survive the despeckle
            if img[ly, lx] >= 0:
                img[ly, lx] = P('win')
        sd = P.ramp('sand')                                        # the peninsula's shore: a dark stony lip
        for x in range(W):                                         # pm10: one dark stony lip, rarely broken
            if fa(x * 0.07 + 50) < 0.38:
                continue                                           # the lip is broken (no ruled waterline)
            for y in range(SH - 1 - (1 if fa(x * 0.2 + 50) > 0.6 else 0), SH):
                img[y, x] = sd[2]
        widen_hairlines(img, None, min_len=4, side=1)          # 1-px trunks and wall ends at the shore
        widen_hairlines(img.T, None, min_len=4, side=1)
        self.lights = lights
        return img

    # ------------------------------------------------------------------ the bay, boats, near shore
    def paint_near(self):
        P, night = self.P, self.night
        img = layer()
        fa, fb = vnoise(81), vnoise(82)
        g2 = vnoise2(84)
        r = rng(83)
        sand, grass = P.ramp('sand'), P.ramp('grass')
        self.near_top = np.zeros(W, int)
        for x in range(W):
            ny = NEAR + int(round((fa(x * 0.03) - 0.5) * 10 - x * 0.03))
            self.near_top[x] = ny
            for y in range(SH, H):
                if y < ny:
                    self.water[y, x] = True
                    continue
                d = y - ny
                beach = 3 + int(fa(x * 0.07 + 5) * 5)                  # dark volcanic sand beach, varied width
                if d < beach:
                    img[y, x] = sand[1] if d == 0 else (sand[0] if g2(x * 0.12, y * 0.3 + 3) > 0.35 else sand[2])
                elif d >= 6 or g2(x * 0.06, y * 0.16) > 0.50:
                    # pm10 (camouflage blotches): a calm lawn (ref-1) in two broad tones, wide flat patches in
                    # perspective, a few darker tussock drifts
                    v = g2(x * 0.022 + 40, y * 0.09 + 11) * 0.75 + g2(x * 0.09 + 3, y * 0.3 + 2) * 0.25
                    img[y, x] = grass[2] if v > 0.60 else (grass[3] if v < 0.16 else grass[1])
                else:
                    img[y, x] = sand[1]
        # reed clumps along the shore, of varied size
        for cx in (12, 44, 51, 140, 228, 233, 300):
            hh = 7 + int(r.integers(0, 8))
            for b in range(-3, 4, 2):
                for k in range(hh - abs(b)):
                    put(img, cx + b + (k * b) // 8, self.near_top[min(W - 1, cx)] + 1 - k, grass[0] if b < 0 else grass[2])
                    put(img, cx + b + 1 + (k * b) // 8, self.near_top[min(W - 1, cx)] + 1 - k, grass[1])
        # pm10 (stacked full-width bands): a near coigue on the left lawn, its flat foliage tiers in front of the
        # peninsula and the bay, so the scene has a foreground in front of the far bands (ref-1's shore trees)
        # eve-c1 (lead: culture at a glance): the left framing tree is a planted araucaria (monkey-puzzle), the
        # icon of the Araucania: a tall bare straight trunk and, only in its top third, an umbrella of near-level
        # branch ropes whose tips turn up in tufts (notes: 'bare straight trunk and an umbrella of upturned branches')
        fo = P.ramp('forest')
        tr = P.ramp('trunk')
        tx0 = 14
        CT = 54                                                    # crown top: below the title sky
        for y in range(CT + 6, H):
            hw = 1 if y < 120 else 2
            for x in range(tx0 - hw, tx0 + hw + 1):
                put(img, x, y, tr[0] if x < tx0 else tr[1])
        # branch whorls, longest at the bottom of the umbrella: (row, reach left, reach right)
        whorls = ((CT + 2, 8, 9), (CT + 6, 14, 15), (CT + 10, 19, 21), (CT + 14, 23, 26), (CT + 18, 26, 30),
                  (CT + 23, 21, 25))
        for (wy, rl, rr_) in whorls:
            for sgn, reach in ((-1, rl), (1, rr_)):
                for j in range(0, reach + 1):
                    x = tx0 + sgn * j
                    sag = int(round(1.6 * math.sin(math.pi * j / max(1, reach))))   # ropes droop a little mid-way
                    for q, yy in enumerate(range(wy + sag, wy + sag + 4)):
                        put(img, x, yy, fo[1] if q == 0 else (fo[2] if q < 3 else fo[3]))
                xt = tx0 + sgn * reach                             # the upturned tuft at the tip
                for k in range(0, 7):
                    for dx in (-2, -1, 0, 1):
                        put(img, xt + dx * sgn + sgn * (1 if k > 4 else 0), wy - k + 2,
                            fo[1] if dx < 0 else fo[2])
        for y in range(CT - 2, CT + 3):                            # the crown's top tuft over the trunk
            for x in range(tx0 - 2, tx0 + 3):
                put(img, x, y, fo[1] if x <= tx0 else fo[2])
        widen_hairlines(img, None, min_len=4, side=1)
        widen_hairlines(img.T, None, min_len=4, side=1)
        despeckle(img, img >= 0, passes=2)
        return img

    def boats(self, img):
        P, night = self.P, self.night
        hull = P.ramp('hull')
        dock = P.ramp('sand')
        wt = P.ramp('water')
        # floating dock from the left shore, a little proud of the water, with finger piers between the boats
        for x in range(0, 78):
            img[150, x] = dock[0]
            img[151, x] = dock[2]
        for fx in (18, 44, 62):
            for y in range(151, 158):
                img[y, fx] = dock[0]
                img[y, fx + 1] = dock[1]
        # moored motorboats, nosed in along the dock and in loose rows beyond (varied length and spacing)
        # eve-c1 (lead: 'white boats scattered specks'): the boats crowd the floating dock in one group, as at the
        # Muelle La Poza (ref-1, ref-3); motorboats 6-8 px long against 9-12 px chalets across the bay
        moored = [(4, 147, 8), (21, 148, 7), (31, 147, 8), (48, 148, 7), (65, 147, 8), (6, 155, 8),
                  (24, 156, 7), (47, 155, 8), (66, 156, 7), (84, 152, 6)]
        for (bx, by, bl) in moored:
            for x in range(bx, bx + bl):
                img[by, x] = hull[0] if x < bx + bl - 2 else hull[1]
                if x > bx:                                         # pm10: raked bow (keel row one shorter)
                    img[by + 1, x] = hull[2]
                if by + 2 < H:
                    img[by + 2, x] = wt[3]                         # the hull's dark reflection
            cab = max(3, bl // 2)
            for x in range(bx + 2, bx + 2 + cab):
                img[by - 1, x] = hull[1]
            if night and (bx // 7) % 2 == 0:
                img[by - 1, bx + 2] = P('accent')
        for (mx, my, ml) in ((98, 146, 12), (114, 149, 10)):        # two yachts moored off the dock end
            for x in range(mx - 5, mx + 6):
                img[my, x] = hull[0] if x < mx + 4 else hull[1]
                img[my + 1, x] = hull[2]
                img[my + 2, x] = wt[3]
            for x in range(mx - 2, mx + 2):
                img[my - 1, x] = hull[1]
            for k in range(2, ml):
                img[my - k, mx] = hull[1]
                img[my - k, mx + 1] = hull[2]
            for k in range(3, ml - 1):                             # furled mainsail along the boom side
                if k > ml // 2:
                    img[my - k, mx - 1] = hull[1]
        # a Chilean flag on the dock head: 2-px pole; blue canton with a white star, white over red
        fx, fy = 74, 149
        for k in range(1, 14):
            img[fy - k, fx] = dock[0]
            img[fy - k, fx + 1] = dock[1]
        top = fy - 13
        for dy in range(4):
            for dx in range(2, 10):
                if dy < 2:
                    c = P('flagb') if dx < 5 else hull[0]
                else:
                    c = P('flagr')
                img[top + dy, fx + dx] = c
        img[top, fx + 3] = hull[0] if not night else P('flagb')

    # ------------------------------------------------------------------ frame
    def frame(self, fi):
        P, night = self.P, self.night
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.minimum(self.top, H - 1).astype(int), sky=self.skyset)
        blit(img, *self.cloud[2:], ) if False else blit(img, self.cloud[2], self.cloud[0], self.cloud[1])
        mark('clouds-back', img)
        m = self.cone >= 0
        img[m] = self.cone[m]
        pm = self.plume_img >= 0
        img[pm] = self.plume_img[pm]
        if night:                                                  # the lava lake lights the crater and plume
            gl = P.ramp('glow')
            for x in range(self.sx - 3, self.sx + 4):
                img[self.top[x], x] = gl[0] if abs(x - self.sx) < 2 else gl[1]
                img[self.top[x] - 1, x] = gl[1] if abs(x - self.sx) < 3 else img[self.top[x] - 1, x]
            for x in range(self.sx - 6, self.sx + 3):              # plume underside lit just above the crater
                col = np.nonzero(pm[:, x])[0]
                if len(col):
                    yb = col.max()
                    img[yb, x] = gl[2]                             # pm10: one dim row (two read as stripes)
        mark('hero', img)
        mm = self.mid >= 0
        img[mm] = self.mid[mm]
        mark('mid', img)
        # the bay: mirror of everything above the shore, one step darker, calm ripple rows
        src = img.copy()
        ys, xs = np.nonzero(self.water)
        sy = AX2 - ys
        ok = sy >= 0
        refl = np.where(ok, src[np.clip(sy, 0, H - 1), xs], P('water', 0))
        lut = np.arange(256, dtype=np.int16)
        for nm in ('sky', 'cloud', 'snow', 'rock', 'ridge', 'forest', 'poplar', 'roof', 'wall', 'block', 'trunk', 'glow'):
            rp = P.ramp(nm)
            for k, i in enumerate(rp):
                # pm10: the wooded shore mirrors two steps darker (a calm dark mass, not a second busy band)
                lut[i] = rp[min(len(rp) - 1, k + (2 if nm in ('forest', 'poplar', 'ridge') else 1))]
            if nm == 'ridge':                                     # crown bumps (lit 0 / mid 1) merge: no comb teeth
                lut[rp[0]] = rp[2]
                lut[rp[1]] = rp[2]
        wt = P.ramp('water')
        for i in P.ramp('sky'):
            lut[i] = wt[min(4, (P.ramp('sky').index(i) + 1) // 2 + 1)] if not night else wt[1]   # pm10: the horizon dither pair (3, 4) mirrors as one tone
        img[ys, xs] = lut[refl]
        rip = vnoise(91)
        wset = set(int(i) for i in wt[:2])                        # ripples only on open (sky-lit) water
        for y in range(SH + 4, H, 7):                              # a few ripple rows breaking the mirror
            for x in range(W):
                if self.water[y, x] and rip(x * 0.07 + y * 1.7) > 0.80 and img[y, x] in wset:
                    for yy in (y, y + 1):                          # 2 rows: no 1-px hairline ripples
                        if yy < H and self.water[yy, x]:
                            img[yy, x] = wt[2]
                            if x + 1 < W and self.water[yy, x + 1]:
                                img[yy, x + 1] = wt[2]
        widen_hairlines(img, self.water, min_len=4, side=1)
        despeckle(img, self.water, passes=1)
        if not night:                                              # pm10: block windows mirror too (no blank slabs)
            wn = (refl == P.ramp('block')[1])
            img[ys[wn], xs[wn]] = P.ramp('rock')[0]
        if night:                                                  # lit windows mirror in the calm bay
            for (lx, ly) in self.lights:
                ry = AX2 - ly
                if 0 <= ry < H and self.water[ry, lx]:
                    img[ry, lx] = P('win')
        mark('water', img)
        self.boats(img)
        nm_ = self.near >= 0
        img[nm_] = self.near[nm_]
        widen_hairlines(img, None, min_len=4, side=1)              # seams where layers meet (shore, hulls)
        widen_hairlines(img.T, None, min_len=4, side=1)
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
                                     90, check=a.check))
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
