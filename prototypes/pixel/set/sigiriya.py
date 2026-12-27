"""Sigiriya (Lion Rock, 349 m) from the western water gardens, Sri Lanka (pixel set, Track B slot 4).

The view (references/sigiriya, ref-1 the garden axis, ref-2/ref-4/ref-5 the rock): a single sheer block of
warm grey gneiss, broader than tall, with a flat treed top, a rounded overhanging prow at the north (left)
end and rounded shoulders stepping down at the south (right) end; black water streaks under the overhangs,
rust-orange flaked patches, and the orange-pink Mirror Wall gallery band low on the west face rising to the
right; a low skirt of dense rounded canopy (the boulder garden) under the cliff, flat forest on the horizon.
In front, at eye level: the red laterite path on the garden axis, mown lawns, sunken brick-lined pools with
low kerbs reflecting the sky, rain trees and mangoes of different size in loose groups, a coconut palm, one
visitor on the path. Noon (dry-season blue, a few cumulus) and night (moon, stars, the rock moonlit).

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/sigiriya.py --out <dir>
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, vnoise2, despeckle, Palette, paint_sky, paint_orb,
                    star_field, draw_stars, cloud_sprite, blit, save_still, check_png, check_frame, mark)

PEAK = 'sigiriya'
NF = 48
FRAME_MS = 100
HZ = 132                       # flat forest horizon (native row)

PAL = {
    'noon': dict(
        sky=['#3a7acc', '#4888d4', '#5a97dc', '#70a8e2', '#8cbbe8', '#acd0ee'],
        sun='#fffbea', cloud=['#ffffff', '#e4eaf2', '#c0cbda', '#9aa8bd'],
        # pm9: 1 km of humid air: the rock a step lighter and cooler than the near garden (far lighter than near)
        rock=['#d2c4b0', '#b7a998', '#9d9184', '#817872', '#66605e'],
        streak=['#4e4a4c', '#3c393c'],
        flake=['#d09868', '#b27c56'],
        mwall=['#e9a37c', '#c97f5e'],
        far=['#6f9478', '#5d8268'],
        canopy=['#7aa24e', '#5f8a40', '#4a7236', '#36592b'],
        mango=['#4f7a3a', '#3c6430', '#2b4c26'],
        rain=['#8db457', '#719a46', '#577e3a'],
        lawn=['#9cc157', '#86ad4a', '#70963f', '#5a7f36'],
        path=['#d08a5a', '#b8744a', '#9c603e'],
        brick=['#8a4a36', '#6c3a2c', '#4e2c24'],
        water=['#9fbcb4', '#80a29a', '#678882', '#516f6a'],   # pm10 (ref-1): green-grey tank water, not pale sky blue
        trunk=['#6e5a4a', '#4a3c34'],
        person=['#e8eef4', '#2c4f8c'], skin='#8a5a40',
        star='#ffffff', star2='#ffffff', glint='#ffffff',
    ),
    'night': dict(
        sky=['#05080f', '#09101f', '#0e182f', '#142241', '#1b2c51', '#253860'],
        sun='#f1edd8', cloud=['#66759d', '#505e87', '#3d4a71', '#2c3758'],
        rock=['#7c809c', '#656a88', '#525773', '#41455e', '#31344a'],
        streak=['#25283a', '#1c1e2c'],
        flake=['#77728a', '#625e76'],
        mwall=['#8a7e90', '#72687c'],
        far=['#28364e', '#222e44'],
        canopy=['#2c3c4a', '#243240', '#1c2834', '#151f29'],
        mango=['#1d2a33', '#17222a', '#111a20'],
        rain=['#30414c', '#283842', '#202e36'],
        lawn=['#2c3a40', '#253238', '#1f2a30', '#19232a'],
        path=['#4e4a58', '#423f4c', '#373440'],
        brick=['#2e2a36', '#25222c', '#1c1a22'],
        water=['#3a4c74', '#2e3e62', '#243252', '#1c2844'],
        trunk=['#1d1a22', '#141218'],
        person=['#6a7088', '#2a3450'], skin='#3a3440',
        star='#fff8e6', star2='#9aa6c8', glint='#f1edd8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}

XS = np.arange(W)
XX, YY = np.meshgrid(np.arange(W), np.arange(H))
XC, YC = XX + 0.5, YY + 0.5


def interp(pts, xs=None):
    a, b = zip(*pts)
    return np.interp((XS if xs is None else xs) + 0.5, a, b)


# the rock (ref-4, ref-5): flat top falling gently to the right, rounded prow at the left, shoulders at the
# right; summit centred near 64 % of the width; cliff about 2.3x wider than tall
TOP = interp([(118, 100), (120, 72), (122, 65), (126, 61), (132, 59), (150, 59), (175, 60), (200, 60), (222, 61),
              (232, 62), (240, 63), (248, 65), (255, 68), (261, 72), (266, 78), (270, 85), (274, 94), (277, 103),
              (279, 112)])   # pm10 (ref-5): the right shoulder convex, steepening to the foot (was a straight ramp)
TOP = TOP + (vnoise(11)(XS * 0.5) - 0.5) * 0.9
FOOT = 130                     # pm9: hidden under the canopy skirt (no sky holes at the cliff foot)


def rock_mask():
    y = YC
    # pm9 (ref-5): the left end is a near-vertical wall with a small rounded top corner and a slight
    # overhang in its upper half, tucking back toward the foot
    xl = 122 - 2.5 * np.sin(np.clip((y - 60) / 40, 0, 1) * math.pi) + np.where(y > 100, (y - 100) * 0.2, 0)
    xl = xl + np.where(y < 64, (64 - y) * 0.9, 0)
    xr = 280 - np.where(y < 100, 0, (y - 100) * 0.2)
    return (y >= TOP[XX]) & (XC >= xl) & (XC <= xr) & (y < FOOT)


def paint_rock(P, img, night):
    rk, st, fl, mw = P.ramp('rock'), P.ramp('streak'), P.ramp('flake'), P.ramp('mwall')
    m = rock_mask()
    n2 = vnoise2(21)
    d = YY - TOP[XX]
    # big rounded bulges: lit left/top faces, shaded undersides; banding in the lower half
    u = n2(XC * 0.06, YC * 0.09)
    c = np.where(u > 0.6, rk[1], np.where(u < 0.32, rk[3], rk[2]))
    c = np.where((d < 3) & (u > 0.35), rk[0], c)                       # the lit rim under the flat top
    # pm9 (ref-5): wavy horizontal strata across the whole face, 2-3 px, one step darker, broken
    strat = (np.abs(((YC + (vnoise(30)(XC * 0.05) - 0.5) * 5) % 9) - 4.5) < 1.0) & \
        (vnoise2(31)(XC * 0.08, YC * 0.2) > 0.4) & (d > 3)
    c = np.where(strat & (c == rk[1]), rk[2], np.where(strat & (c == rk[2]), rk[3], c))
    band = (YC > 92) & (vnoise(22)(YC * 0.45 + np.floor(XC / 24) * 0.7) > 0.7)
    c = np.where(band & (c == rk[2]), rk[3], c)
    # rust-orange flaked patches (ref-4): blobs of varied size, mostly in the middle of the face
    fp = n2(XC * 0.07 + 40, YC * 0.05 + 9) * 0.7 + n2(XC * 0.25, YC * 0.18 + 30) * 0.3   # pm9: irregular sheets
    c = np.where((fp > 0.71) & (d > 4), fl[0], c)
    c = np.where((fp > 0.71) & (d > 4) & (vnoise2(28)(XC * 0.12, YC * 0.1) > 0.62), fl[1], c)
    # black water streaks: 2 px wide, from the rim or from overhang lips, of varied length
    # pm10: broad, wavering dark stains (ref-5), 4 px wide tapering to 2 at the foot, not ruled sticks
    xw = XC + (vnoise(34)(YC * 0.13) - 0.5) * 3.0
    sx = np.floor(xw / 4)
    sv = vnoise(23)(sx * 0.9) + np.clip((XC - 175) / 40, 0, 1) * 0.2   # pm10: stains across the right half too
    sl = 8 + vnoise(24)(sx * 0.37) ** 1.5 * 34            # pm9: a few long streaks from the rim, most short
    s0 = np.where(vnoise(33)(sx * 0.8) > 0.5, 0, vnoise(25)(sx * 0.5) * 14)   # half start at the rim lip
    inner = ((np.floor(xw) % 4) == 1) | ((np.floor(xw) % 4) == 2)
    streak = (sv > 0.64) & (d > s0) & (d < s0 + sl) & (inner | (d < s0 + sl * 0.6))
    tone = vnoise(32)(sx * 2.1 + 5)
    c = np.where(streak, np.where((tone < 0.6) & ((XC < 190) | (c == rk[1]) | (c == rk[0])), rk[3], rk[4]), c)         # mostly soft, a few dark
    c = np.where(streak & (vnoise(26)(sx * 1.3) > 0.8) & (d < s0 + sl * 0.4) & inner, st[0], c)
    # prow shade: the overhanging left end in shadow below its bulge; right shoulders shaded
    c = np.where((XC < 134) & (YC > 84), np.where(c == rk[1], rk[3], np.where(c == rk[2], rk[3], c)), c)
    c = np.where((XC > 252) & (c == rk[1]), rk[2], c)
    # the Mirror Wall gallery: an orange-pink band low on the face, rising to the right (ref-2, ref-4)
    my = 113 - (XC - 150) * 0.05 + np.round((vnoise(29)(XC * 0.08) - 0.5) * 2)   # low, near the cliff foot (ref-5)
    mwm = (XC > 150) & (XC < 244) & (YC >= my) & (YC < my + 3 - (XC > 232))
    c = np.where(mwm, np.where(YC < my + 1.5, mw[0], mw[1]), c)
    img[m] = c[m]
    despeckle(img, mask=m & ~mwm, passes=1)
    # small trees and scrub on the flat top: dark lumps of 2-4 px, irregular gaps
    r = rng(27)
    x = 130
    cr = P.ramp('mango')
    while x < 250:
        w = 3 + int(r.random() * 4)
        if r.random() < 0.5:
            t = int(TOP[x])
            hmax = 2 + (w > 4)
            for k in range(w):                   # pm9: rounded crowns (ref-5), not spiky triangles
                t = int(max(TOP[x:x + w]))       # rooted on the lowest rock point under the crown
                hh = max(1, int(round(hmax * math.sin(math.pi * (k + 0.5) / w) ** 0.4)))
                for j in range(hh + max(0, int(TOP[x + k]) - t)):
                    put(img, x + k, t - 1 - j, cr[0] if j >= hh - 1 and k < (w + 1) // 2 else cr[1])
        x += w + 2 + int(r.random() * 8)
    return m


def blob_canopy(P, img, ramp, seed, x0, x1, ytop, ybot, size=(5, 11), density=1.0, mask=None):
    """Rounded tree crowns packed into a stand: each crown a dome lit upper-left, shade lower-right; crowns
    of varied size, the lower ones drawn last (in front)."""
    cr = P.ramp(ramp)
    r = rng(seed)
    crowns = []
    n = int((x1 - x0) * (ybot - ytop((x0 + x1) / 2)) / (size[0] * size[1]) * 1.6 * density)
    for _ in range(n):
        rw = size[0] + r.random() * (size[1] - size[0])
        cx = x0 + r.random() * (x1 - x0)
        cy = ytop(cx) + rw * 0.5 + r.random() * max(1, ybot - ytop(cx) - rw * 0.5)
        crowns.append((cy, cx, rw))
    for cy, cx, rw in sorted(crowns):
        rh = rw * 0.7
        for yy in range(int(cy - rh) - 1, int(cy + rh) + 2):
            for xx in range(int(cx - rw) - 1, int(cx + rw) + 2):
                if not (0 <= xx < W and 0 <= yy < H):
                    continue
                uu = (xx + 0.5 - cx) / rw
                vv = (yy + 0.5 - cy) / rh
                q = uu * uu + vv * vv
                if q <= 1.0 and (mask is None or mask[yy, xx]):
                    lit = uu + vv * 1.2
                    k = 0 if lit < -0.75 else 1 if lit < 0.1 else 2 if lit < 0.75 else min(3, len(cr) - 1)
                    img[yy, xx] = cr[min(k, len(cr) - 1)]
    return crowns


def tree_trunk(img, P, x, y0, y1, w=2):
    tr = P.ramp('trunk')
    for y in range(int(y0), int(y1) + 1):
        for k in range(w):
            put(img, x + k, y, tr[0] if k == 0 else tr[1])


def palm(img, P, x0, base, h, lean, seed):
    tr, cr = P.ramp('trunk'), P.ramp('rain')
    r = rng(seed)
    for k in range(h + 1):
        u = k / h
        x = x0 + lean * u ** 1.7
        put(img, int(round(x)), base - k, tr[0])
        put(img, int(round(x)) + 1, base - k, tr[1])
    cx, cy = int(round(x0 + lean)) + 1, base - h
    for i in range(10):                                         # pm10: a fuller star crown of drooping fronds
        th = math.pi * (0.85 + 1.3 * i / 9 + (r.random() - 0.5) * 0.08)
        ln = 9 + r.random() * 5
        dr = 0.7 + r.random() * 0.6
        for k in range(int(ln)):
            u = k / ln
            x = cx + math.cos(th) * k
            y = cy + math.sin(th) * k * 0.7 + u * u * ln * dr
            put(img, x, y, cr[0] if u < 0.5 else cr[1])
            put(img, x, y + 1, cr[2])
    for dx in (-1, 0, 1):                                       # the crown's dark heart over the trunk top
        put(img, cx + dx, cy, cr[2])
        put(img, cx + dx, cy + 1, tr[1])


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'path'}, {'brick', 'streak'}, {'lawn', 'rain'}])
        self.sky = layer()
        paint_sky(P, self.sky, HZ, calm=70, clamp=True)
        self.orb = (294, 26, 4.4) if night else (290, 18, 5.0)   # both out of the upper-left title area
        paint_orb(P, self.sky, *self.orb, crescent=False if night else False)
        self.skyset = set(P.ramp('sky'))
        r = rng(31)
        # dry-season cumulus low over the forest horizon, none in the title corner
        self.clouds = [(x, y, cloud_sprite(P, r, w, h)) for (x, y, w, h) in
                       ((20, 108, 40, 14), (276, 104, 38, 15), (210, 34, 30, 9))]
        land = layer()
        # far flat forest on the horizon: two hazy tones, a soft crown edge
        fr = P.ramp('far')
        n = vnoise(33)
        for x in range(W):
            t = HZ - 4 - int(round(n(x * 0.35) * 2.4 + n(x * 0.07 + 9) * 2))
            for y in range(t, 147):
                land[y, x] = fr[0] if y < t + 2 else fr[1]
        self.rock = paint_rock(P, land, night)
        # boulder-garden skirt: a low hump of dense canopy under the cliff, barely wider than the rock
        sk = lambda x: 112 + 0.0016 * (x - 200) ** 2 + (vnoise(35)(x * 0.3) - 0.5) * 3
        skm = np.zeros((H, W), bool)
        for x in range(W):
            skm[int(max(0, sk(x))):150, x] = True
        blob_canopy(P, land, 'canopy', 36, 90, 312, sk, 150, size=(3, 13), density=1.0, mask=skm)   # pm10: crowns of very different size
        # pm9: the skirt is mixed forest, not one carpet: darker mango/ironwood stands in the hollows and a few
        # lighter emergent crowns (ref-2, ref-5)
        blob_canopy(P, land, 'mango', 34, 100, 300, lambda x: sk(x) + 10, 150, size=(4, 7), density=0.35, mask=skm)
        blob_canopy(P, land, 'rain', 32, 110, 300, lambda x: sk(x) + 1, 140, size=(4, 6), density=0.12, mask=skm)
        # nearer garden trees: mango domes (dark) and rain trees (light umbrellas) in loose groups
        lawn_top = 146
        lw = P.ramp('lawn')
        # pm9: no stripe stack: one lawn tone with perspective mow patches (flatter toward the horizon), a lighter
        # sunlit patchwork in the distance, and an uneven far edge where the lawn meets the tree line
        ledge = np.round(lawn_top + (vnoise(38)(XS * 0.09) - 0.5) * 3).astype(int)
        mow = vnoise2(37)(XC * 0.03, (YC - lawn_top) * 0.11)
        lawn = YY >= ledge[XX]
        c = np.where(mow > 0.6, lw[2], lw[1])
        far_lit = (YC < lawn_top + 12) & (vnoise2(39)(XC * 0.06, YC * 0.3) > 0.5)
        c = np.where(far_lit, lw[0], c)
        # pm9: near lawn a step darker (value depth), the edge wandering, never a ruled line
        nearz = YC > 180 + (vnoise(40)(XC * 0.04) - 0.5) * 14
        c = np.where(nearz, np.where(mow > 0.6, lw[3], lw[2]), c)
        land[lawn] = c[lawn]
        self.land = land
        self.near = near = layer()
        # groups: left (big rain tree + mangoes), right (mango group + palm); a gap on the axis
        for (cx, cy, rw, kind) in ((14, 118, 22, 'rain'), (44, 132, 10, 'mango'), (60, 136, 8, 'mango'),
                                   (96, 140, 8, 'mango'), (262, 134, 9, 'mango'), (282, 128, 13, 'mango'),
                                   (306, 118, 18, 'rain'), (238, 140, 6, 'mango')):
            base = cy + rw * 0.6 + (10 if kind == 'rain' else 5)
            tree_trunk(near, P, int(cx), cy, base, 2 if rw < 12 else 3)
            if kind == 'rain':                                # rain tree: two thick forks rising into the umbrella
                y0 = cy + rw * 0.45 + 3
                for dx in (-rw * 0.4, rw * 0.35):
                    n_ = int(rw * 0.5)
                    for k in range(n_):
                        fx = int(cx + 1 + dx * k / n_)
                        fy = int(y0 - (y0 - cy) * k / n_)
                        put(near, fx, fy, P.ramp('trunk')[0])
                        put(near, fx + 1, fy, P.ramp('trunk')[1])
            blob_canopy(P, near, kind, int(cx * 7 + cy), cx - rw, cx + rw,
                        (lambda x, cy=cy, rw=rw: cy - rw * (0.55 if kind == 'rain' else 0.8)), cy + rw * 0.2,
                        size=(max(3, rw * 0.3), max(5, rw * 0.6)), density=1.4)
        palm(near, P, 252, 150, 44, 3, 41)
        palm(near, P, 74, 146, 36, -3, 42)
        # laterite path on the axis, sunken pools with low brick kerbs (ref-1, ref-3, ref-6)
        self.fg = fg = layer()
        pa, br, wa = P.ramp('path'), P.ramp('brick'), P.ramp('water')
        vx, vy = 198, lawn_top
        for y in range(vy + 1, H):
            t = (y - vy) / (H - vy)
            hw = 3.5 + t * 44
            cxp = vx - t * 18
            for x in range(int(cxp - hw), int(cxp + hw) + 1):
                if 0 <= x < W:
                    e = min(x - (cxp - hw), (cxp + hw) - x)
                    v = vnoise2(43)(x * 0.15, y * 0.4)
                    fg[y, x] = pa[2] if e < 1.2 else (pa[1] if v > 0.62 else pa[0])
        # pools: trapezoids in perspective; brick rim 1-2 px, water reflecting the sky
        for (xa, xb, ya, yb, skew) in ((4, 118, 156, 172, -0.35), (250, 318, 152, 160, 0.3), (226, 300, 166, 184, 0.45)):
            for y in range(ya, yb + 1):
                s = (y - ya) * skew
                l, rgt = int(xa + s), int(xb + s * 1.6)
                for x in range(max(0, l), min(W, rgt + 1)):
                    if y <= ya + 1 or y >= yb - 1 or x <= l + 1 or x >= rgt - 1:
                        fg[y, x] = br[0] if (y <= ya + 1 or y == yb - 1) else br[1]   # pm10: 2-row near kerb
                    elif y <= ya + 2:
                        fg[y, x] = br[2]                            # the shaded inner wall under the rim
                    elif yb - ya >= 14 and y <= ya + 4:             # pm9 (ref-6): one stepped ledge down
                        fg[y, x] = br[1] if y == ya + 3 else br[2]
                    else:
                        # pm9: calm water (no brick-dash): sky reflection paling toward the near rim, a
                        # few long soft ripple dashes on alternate rows only
                        k = 1 if (y - ya) < (yb - ya) * 0.5 else 0
                        fg[y, x] = wa[k]
                        if (y - ya) % 3 == 1 and vnoise(47)(x * 0.07 + y * 3.1) > 0.72 and \
                                vnoise(47)((x + 1) * 0.07 + y * 3.1) > 0.72 and vnoise(47)((x - 1) * 0.07 + y * 3.1) > 0.72:
                            fg[y, x] = wa[1 - k] if k == 0 else wa[0]
                        elif (y - ya) % 3 == 2 and vnoise(47)(x * 0.07 + (y - 1) * 3.1) > 0.72 and \
                                vnoise(47)((x - 1) * 0.07 + (y - 1) * 3.1) > 0.72:
                            fg[y, x] = wa[2]                         # the trough under each ripple crest
                        # the far bank's trees mirrored in the top rows of the water (dark, broken)
                        wtop = ya + (5 if yb - ya >= 14 else 3)
                        if y <= wtop + int(vnoise(48)(x * 0.13) * 2.5):
                            fg[y, x] = P.ramp('mango')[2] if not night else wa[3]
        # low brick edging along both sides of the path (pavilion-base kerbs); pm10: hugging the path edge,
        # continuous (each row joined to the last, no dashed scratches), 2-3 px wide growing toward us
        for side in (-1, 1):
            px_prev = None
            for y in range(vy + 3, H):
                t = (y - vy) / (H - vy)
                x = int(round(vx - t * 18 + side * (3.5 + t * 44 + 1)))
                wk = 2 + (t > 0.55)
                a0 = x if px_prev is None else (min(x, px_prev) if side > 0 else min(x, px_prev))
                a1 = x if px_prev is None else max(x, px_prev)
                for xx in range(a0, a1 + 1):
                    for k in range(wk):
                        put(fg, xx + side * k, y, br[0] if k == 0 else br[1])
                px_prev = x
        # one visitor on the path (ref-1), walking toward the rock (by day only: the site closes at dusk)
        px, py = 186, 168
        pc = P.ramp('person')
        for dy in range(4 if not night else 0):
            put(fg, px, py - dy, pc[1] if dy < 2 else pc[0])
            put(fg, px + 1, py - dy, pc[1] if dy < 2 else pc[0])
        if not night:
            put(fg, px, py - 4, P('skin'))
            put(fg, px + 1, py - 4, P('skin'))
        else:                                                    # the moon's glint in the far right pool
            for (gx, gy, gl) in ((288, 155, 4), (290, 157, 3), (287, 158, 2)):
                for k in range(gl):
                    put(fg, gx + k, gy, P('glint'))
        # near shrubs in front (ref-1 lawn edges): a few bush groups of very different size in the bottom
        # pm9: a lone mango on the lawn between the big pool and the path, with its noon shadow pooled under it
        lwr = P.ramp('lawn')
        for yy in range(176, 181):
            for xx in range(128, 156):
                if ((xx + 0.5 - 142) / 13) ** 2 + ((yy + 0.5 - 178.5) / 2.6) ** 2 <= 1:
                    put(fg, xx, yy, lwr[3])
        tree_trunk(fg, P, 141, 168, 178, 2)
        blob_canopy(P, fg, 'mango', 77, 131, 153, (lambda x: 156), 171, size=(4, 7), density=1.6)
        # corners, some overlapping the pool rims, so the garden has a foreground layer
        for (cx, cy, rw, kind, seed) in ((8, 196, 13, 'mango', 51), (30, 201, 8, 'rain', 52), (300, 192, 15, 'mango', 53),
                                         (278, 200, 9, 'rain', 54), (126, 186, 5, 'rain', 55)):
            blob_canopy(P, fg, kind, seed, cx - rw, cx + rw, (lambda x, cy=cy, rw=rw: cy - rw * 0.7), cy + rw * 0.3,
                        size=(max(3, rw * 0.35), max(4, rw * 0.6)), density=1.5)
        self.stars = star_field(7, 120, 100) if night else None

    def frame(self, fi=0):
        P = self.P
        img = self.sky.copy()
        mark('sky', img)
        if self.night:
            draw_stars(P, img, self.stars, fi, NF, below=np.full(W, HZ - 8), sky=self.skyset)
        mark('stars', img)
        for x, y, spr in self.clouds:
            blit(img, spr, x, y)
        mark('clouds', img)
        stamp(img, self.land)
        mark('land', img)
        stamp(img, self.near)
        mark('near', img)
        stamp(img, self.fg)
        mark('foreground', img)
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--export')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    stats = {}
    if a.export:                                        # the app's layer folder (summit-pixel-layers/1)
        from pixlib import export_scene
        stats['export'] = dict(dir=a.export, differing_px=export_scene(
            lambda tod: Scene(tod), {'noon': 'noon', 'night': 'night'}, a.export, NF, FRAME_MS, check=a.check))
    for tod in ('noon', 'night'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = save_still(sc.P, f0, a.out, PEAK, HOURS[tod])
        stats[tod] = dict(check_frame(sc.P, f0), **check_png(app, sc.P))
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
