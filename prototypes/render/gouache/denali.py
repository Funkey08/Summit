"""Gouache storybook Denali from Reflection Pond near Wonder Lake (Alaska, USA).
Usage: python denali.py <time: noon|night|dusk> <out.png> <width> <height>"""
import math
import sys
import time

import skia

from gouache import (Clip, R, blade, circle, curve, line, mix, oval, paint, path_of, poly, rect, rrect, save,
                     sky_bands, smooth_path, spoly, surface)

PAL = {
    'noon': dict(
        sky=['#2f72c8', '#3c80ce', '#4b8dd4', '#5e9bd9', '#77acde', '#93bde3'],
        sun='#fff6dc', moon=None, star=None, glow=None, litw=None,
        snow='#ffffff', snow_sh='#cad7ee', snow_sh2='#a9badd', rock='#7a6e86', rock2='#665a74',
        hill='#8a6e7a', hill2='#745a6a', hill3='#5e4a5a', river='#c8c4bc', taiga='#5e6a3a', taiga2='#7a7a40',
        spruce='#24382a', spruce2='#2e4632', tundra='#a8763a', tundra2='#c0903e', tundra3='#8a5430', birch='#c8462c', birch2='#e08a2a',
        water='#3c6aa8', water2='#4a7ab4', water_t='#2c4c84', rip='#a8c4e6', fire='#d8389a',
        cloud='#ffffff', cloud_sh='#d6e0ee', moose='#3a2a22', moose2='#5a4232', antler='#c8b48a',
        log='#8a5a34', log2='#6a4428', sod='#6a7a3a', window='#2a2a30', bus='#3f6a3a', bus2='#f2f0e8', road='#c8b89a',
        ak_blue='#0f204b', ak_gold='#ffb612', person=['#d23a2c', '#2d4a7a', '#e9b23f', '#3f8a5e'], skin='#c9926c',
    ),
    'night': dict(
        sky=['#090f2a', '#0d1533', '#121c3e', '#182449', '#1f2d55', '#273761'],
        sun=None, moon='#fff1cf', star='#fff4d6', glow='#ffcf6e', litw='#ffcf6e',
        snow='#d6e0f4', snow_sh='#8a98c8', snow_sh2='#6e7cb0', rock='#30345a', rock2='#262a4c',
        hill='#22263e', hill2='#1c2036', hill3='#171a2e', river='#3a4060', taiga='#161c28', taiga2='#1a2030',
        spruce='#0b0f18', spruce2='#10141e', tundra='#2a2234', tundra2='#32283c', tundra3='#221c2c', birch='#3a2232', birch2='#4a3038',
        water='#121a38', water2='#172040', water_t='#0c1230', rip='#4a5a8a', fire='#4a2a4a',
        cloud='#33426e', cloud_sh='#2a3862', moose='#0c0a10', moose2='#16121a', antler='#4a4658',
        log='#2a2230', log2='#201a26', sod='#1a2228', window='#ffcf6e', bus='#14201c', bus2='#4a5070', road='#2e3048',
        ak_blue='#0a1230', ak_gold='#7a6a3a', person=['#4b2a3e', '#1d2a48', '#5a5560', '#24364a'], skin='#6a5a6a',
    ),
    'dusk': dict(
        sky=['#3a4890', '#5f5ca2', '#9068a6', '#c97c96', '#ec9a82', '#f6bb84'],
        sun=None, moon=None, star='#fff4d6', glow='#ffd27a', litw='#ffd27a',
        snow='#ffd6c2', snow_sh='#c89ac0', snow_sh2='#a684b4', rock='#7a5a7a', rock2='#664a6a',
        hill='#6a4a64', hill2='#5a3e58', hill3='#4a3450', river='#c8a0a4', taiga='#4a4044', taiga2='#5a4a44',
        spruce='#221a26', spruce2='#2e2430', tundra='#9a5a3a', tundra2='#b0703e', tundra3='#7a4030', birch='#c0402c', birch2='#d8802a',
        water='#6a5a96', water2='#7a64a0', water_t='#4a4280', rip='#e8b8c0', fire='#d8389a',
        cloud='#f7c6a2', cloud_sh='#d0909c', moose='#2a1e22', moose2='#40302e', antler='#c8a080',
        log='#7a4a34', log2='#5a3428', sod='#5a5a3a', window='#ffd27a', bus='#3a5a3a', bus2='#f0dcd0', road='#b08a80',
        ak_blue='#0f204b', ak_gold='#ffb612', person=['#c8382c', '#2d3a6a', '#d9a83f', '#3f7a5a'], skin='#b07a62',
    ),
}

# skyline traced from references/denali/ref-1.jpg (Reflection Pond) by the summit point and one scale (1.6)
MASSIF = [(-104, 315), (-8, 288), (88, 259), (184, 299), (312, 246), (424, 267), (472, 256), (584, 198), (664, 187),
          (720, 166), (768, 150), (800, 158), (824, 163), (888, 163), (920, 178), (952, 198), (1016, 235), (1112, 283),
          (1176, 315), (1240, 331), (1352, 307), (1400, 320)]
SNOW_FOOT = 372
HZ = 452.0   # far edge of the tundra lowland
WL = 560.0   # pond waterline


def render(mode, out, OW, OH):
    t0 = time.time()
    P = PAL[mode]
    W = 1280.0
    Hs = OH * W / OW
    s = OW / W
    surf = surface(OW, OH)
    cv = surf.getCanvas()
    cv.scale(s, s)
    cv.translate(0, (Hs - 820) / 2)
    H = 820.0
    night = mode == 'night'
    litw = P['litw']

    def sky(mirror=False):
        sky_bands(cv, W, H, P['sky'], 380, seed=21)
        if P['star']:
            sr = R(18)
            for _ in range(200 if night else 24):
                x, y = sr.uniform(0, W), sr.uniform(-10, 300 if night else 120)
                if x < W * 0.45 and y < H * 0.30 and sr.random() < 0.7:
                    continue
                circle(cv, x, y, sr.choice([0.6, 0.8, 1.0, 1.3]) if night else 0.6, P['star'], 0.95 if night else 0.6)
        if night and not mirror:  # aurora: two calm stepped green ribbons, no blur, tapering at both ends
            for k, (y0, a) in enumerate([(70, 0.22), (96, 0.14)]):
                band = [(x, y0 + 26 * math.sin(x / 210 + k) + 10 * math.sin(x / 67)) for x in range(560, 1301, 20)]
                th = [(30 - 8 * k) * math.sin(min(1.0, max(0.0, (x - 560) / 740)) * math.pi) ** 0.7 for x, _ in band]
                poly(cv, band + [(x, y + w) for (x, y), w in zip(band[::-1], th[::-1])], '#5ad8a0', a)
        if P['moon'] and not mirror:
            mx, my = 1140, 100
            circle(cv, mx, my, 46, P['moon'], 0.06)
            circle(cv, mx, my, 34, P['moon'], 0.09)
            circle(cv, mx, my, 22, P['moon'])
            circle(cv, mx + 9, my - 6, 19, mix(P['sky'][0], P['moon'], 0.13))
        if P['sun'] and not mirror:
            circle(cv, 1150, 84, 30, P['sun'], 0.18)
            circle(cv, 1150, 84, 20, P['sun'])

    def massif():
        mp = path_of(MASSIF + [(1400, HZ), (-104, HZ)])
        cv.drawPath(mp, paint(P['snow']))
        with Clip(cv, mp):
            # shade on the right-hand (east) faces as soft stepped planes: each plane hangs from the skyline and its
            # terminator wanders down along a spur (smooth, no straight wedge edges)
            sky_pts = [p for p in MASSIF if p[0] >= 768]
            term1 = [(1400, 400), (900, 400), (872, 352), (846, 318), (838, 280), (816, 238), (800, 200), (782, 168)]
            cv.drawPath(smooth_path(sky_pts + term1), paint(P['snow_sh']))
            sky_pts2 = [p for p in MASSIF if p[0] >= 952]
            term2 = [(1400, 400), (1022, 400), (1008, 352), (994, 300), (984, 262), (968, 226)]
            cv.drawPath(smooth_path(sky_pts2 + term2), paint(P['snow_sh2'], 0.8))
            # the lesser summits west of the peak: a soft shade plane on each east slope, run down behind the foothills
            # (planes that end mid-face read as drips)
            for top, right, lobe in [((88, 259), (184, 299), [(184, 330), (176, 400), (124, 400), (114, 330), (98, 284)]),
                                     ((312, 246), (424, 267), [(430, 320), (436, 400), (366, 400), (346, 330), (324, 276)])]:
                cv.drawPath(smooth_path([top, right] + lobe), paint(P['snow_sh'], 0.85))
            # Wickersham-style ribs: a few long, blunt, low-contrast flutes down the north face
            for (x0, y0, x1, y1, w) in [(640, 220, 610, 360, 9), (560, 236, 530, 360, 8), (470, 270, 450, 360, 8)]:
                spoly(cv, [(x0 - w * 0.5, y0), (x0 + w * 0.5, y0 - 2), (x1 + w, y1), (x1 - w, y1)], P['snow_sh'], 0.6)
            # lower edge of the snow: blunt tongues into the dark foothills
            edge = [(x, SNOW_FOOT - 18 * (0.5 + 0.5 * math.cos(x / 53)) - 12 * max(0, math.sin(x / 131))) for x in range(-110, 1410, 10)]
            poly(cv, edge + [(1410, HZ + 10), (-110, HZ + 10)], P['rock'])
        # outer foothills of the Alaska Range: two ridges in front, dark violet-brown
        f1 = [(x, 360 + 22 * math.sin(x / 97 + 1) + 14 * math.sin(x / 41) - 10 * max(0, math.sin(x / 230))) for x in range(-20, 1321, 20)]
        poly(cv, f1 + [(1320, HZ + 10), (-20, HZ + 10)], P['hill'])
        f2 = [(x, 392 + 16 * math.sin(x / 120 + 3) + 10 * math.sin(x / 33)) for x in range(-20, 1321, 20)]
        poly(cv, f2 + [(1320, HZ + 10), (-20, HZ + 10)], P['hill2'])
        # gullies on the foothills, catching light
        for (x0, w, L) in []:  # (gully mounds read as pyramids; left out)
            spoly(cv, [(x0 - w, 452), (x0 - w * 0.4, 452 - L * 0.7), (x0, 452 - L), (x0 + w * 0.5, 452 - L * 0.6), (x0 + w, 452)], P['hill3'])
        # cloud belt low on the massif's shoulder (summit clear), day and dusk
        if False:  # (cycle 5: the small puffs at the snow's foot read as stickers; the summit and shoulders stay clear)
                for dx, dy, r in [(-30, 0, 16), (-8, -8, 20), (16, -6, 18), (36, 0, 14)]:
                    circle(cv, x + dx * sc, y + dy * sc + 3, r * sc, P['cloud_sh'])
                    circle(cv, x + dx * sc - 2, y + dy * sc, r * sc * 0.85, P['cloud'])
                rect(cv, x - 46 * sc, y + 2, 92 * sc, 10 * sc, P['cloud_sh'])

    sky()
    massif()

    # ------------------------------------------------------------- the McKinley River bar and the taiga lowland
    # braided river: runs of different widths with gaps (a full-width level band read as a ruled stripe)
    run = []
    for x in range(-20, 1341, 10):
        th = 5 + 6 * math.sin(x / 131 + 0.7) + 4 * math.sin(x / 47 + 2)
        y = HZ - 9 + 3 * math.sin(x / 90) + 2 * math.sin(x / 31)
        if th > 2.5:
            run.append((x, y, th))
        if (th <= 2.5 or x >= 1340) and len(run) > 2:
            top = [(px, py + 1.5) for px, py, _ in run]
            bot = [(px, py + 1.5 + t) for px, py, t in run[::-1]]
            spoly(cv, top + bot, mix(P['river'], P['hill2'], 0.3))
            run = []
        elif th <= 2.5:
            run = []
    poly(cv, [(-20, HZ + 2)] + [(x, HZ + 2 + 3 * math.sin(x / 80)) for x in range(0, 1321, 40)] + [(1320, WL + 20), (-20, WL + 20)], P['taiga'])
    tr = R(31)
    for k in range(60):  # tundra patches turning gold (every other one drawn, longer and flatter; rng draws kept)
        x = tr.uniform(0, W)
        y = tr.uniform(HZ + 12, WL - 30)
        rx, ry = tr.uniform(20, 60), tr.uniform(3, 6)
        c = P['taiga2'] if tr.random() < 0.6 else P['tundra']
        if k % 2 == 0:
            oval(cv, x, y, rx * 1.4, ry * 0.7, c)

    def spruce(x, yb, h, c=None):
        c = c or P['spruce']
        n = 5
        for k in range(n):
            f = k / n
            ty = yb - h * (0.1 + 0.85 * f)
            ww = h * 0.16 * (1 - f) + 1.2
            poly(cv, [(x - ww, ty + h * 0.12), (x, ty - h * 0.06), (x + ww, ty + h * 0.12)], c)
        line(cv, [(x, yb), (x, yb - h)], c, 1.2)
    # thin black spruce, singly and in loose groups (very narrow, as the notes say)
    for gx, n in [(80, 6), (300, 4), (520, 7), (760, 3), (960, 6), (1180, 5)]:
        for k in range(n):
            x = gx + tr.uniform(-40, 40)
            yb = tr.uniform(HZ + 20, WL - 30)
            spruce(x, yb, 10 + (yb - HZ) * 0.35, P['spruce'] if tr.random() < 0.6 else P['spruce2'])
    # the park road and a green shuttle bus
    curve(cv, [(-20, 520), (200, 506), (420, 500), (640, 504)], P['road'], 4)
    bx, by = 330, 503
    rrect(cv, bx - 24, by - 13, 48, 12, 2, P['bus'])
    rect(cv, bx - 24, by - 15, 48, 3, P['bus2'])
    for k in range(5):
        rect(cv, bx - 20 + k * 9, by - 11, 6, 4, litw or P['bus2'])
    for wx in (-14, 14):
        circle(cv, bx + wx, by, 3, P['moose'])

    # ------------------------------------------------------------- Reflection Pond with the mirrored massif
    pond = path_of([(-20, WL), (1320, WL), (1320, H + 10), (-20, H + 10)])
    cv.drawPath(pond, paint(P['water']))
    with Clip(cv, pond):
        K = 0.62
        cv.save()
        cv.translate(0, WL * (1 + K))
        cv.scale(1, -K)
        cv.translate(0, (HZ - WL) * 0)  # mirror about the waterline; the tundra between is omitted (partial mirror)
        cv.translate(0, WL - HZ)
        sky(mirror=True)
        massif()
        cv.restore()
        rect(cv, -20, WL, W + 40, H, P['water_t'], 0.35)
        rr = R(5)
        for _ in range(70):  # calm breaks across the mirror
            y = rr.uniform(WL + 6, H - 96)
            rrect(cv, rr.uniform(0, W), y, rr.uniform(20, 90), 1.6, 1, P['rip'], 0.5)
        rect(cv, -20, H - 92, W + 40, 100, P['water_t'], 0.25)

    # near bank: tundra turning red and gold, dwarf birch, fireweed (low, behind the waterline)
    bank = [(-20, WL + 4)] + [(x, WL - 22 - 10 * math.sin(x / 140) - 6 * math.sin(x / 37)) for x in range(0, 1321, 20)] + [(1320, WL + 4)]
    spoly(cv, bank, P['tundra'])
    br = R(9)
    for _ in range(110):
        x = br.uniform(0, W)
        y = WL - br.uniform(0, 22)
        c = br.choice([P['birch'], P['birch2'], P['tundra2'], P['tundra3']])
        oval(cv, x, y, br.uniform(5, 12), br.uniform(3, 5), c)
    for _ in range(26):
        x = br.uniform(0, W)
        for j in range(3):
            blade(cv, x + j * 3, WL + 2, br.uniform(14, 24), br.uniform(-2, 2), 2.4, P['fire'] if j != 1 else P['tundra3'])
    rect(cv, -20, WL + 2, W + 40, 3, P['tundra3'])

    # log cabin with a sod roof and an Alaska flag on the left bank
    cx, cy = 150, WL - 14
    for k in range(6):
        rrect(cv, cx - 50, cy - 6 - k * 7, 100, 7, 3, P['log'] if k % 2 else P['log2'])
    spoly(cv, [(cx - 62, cy - 44), (cx - 20, cy - 74), (cx + 20, cy - 74), (cx + 62, cy - 44)], P['sod'])
    rect(cv, cx - 16, cy - 30, 16, 14, litw or P['window'])
    rect(cv, cx + 18, cy - 34, 14, 28, P['log2'])
    line(cv, [(cx + 74, cy), (cx + 74, cy - 120)], P['log2'], 2.4)
    fx0, fy0, fw, fh = cx + 76, cy - 118, 50, 32
    rect(cv, fx0, fy0, fw, fh, P['ak_blue'])
    for (dx, dy) in [(8, 8), (14, 12), (20, 13), (25, 17), (25, 24), (32, 24), (32, 17)]:
        circle(cv, fx0 + dx, fy0 + dy, 1.5, P['ak_gold'])
    circle(cv, fx0 + 42, fy0 + 6, 2.4, P['ak_gold'])
    if night:
        rect(cv, cx - 24, cy - 2, 40, 3, P['glow'], 0.25)

    # a bull moose wading in the pond (big enough to read), with its broken reflection
    def moose(x, yb, sc, refl=False):
        c, c2 = P['moose'], P['moose2']
        for lx in (-10, -6, 8, 12):
            line(cv, [(x + lx * sc, yb - 14 * sc), (x + lx * sc, yb)], c2 if refl else c, 2.4 * sc)
        spoly(cv, [(x - 15 * sc, yb - 14 * sc), (x - 14 * sc, yb - 26 * sc), (x - 2 * sc, yb - 31 * sc), (x + 10 * sc, yb - 30 * sc), (x + 15 * sc, yb - 22 * sc), (x + 14 * sc, yb - 13 * sc)], c)
        # neck, long head with a drooping muzzle, and the dewlap (bell)
        poly(cv, [(x + 10 * sc, yb - 30 * sc), (x + 17 * sc, yb - 31 * sc), (x + 19 * sc, yb - 24 * sc), (x + 13 * sc, yb - 20 * sc)], c)
        spoly(cv, [(x + 15 * sc, yb - 32 * sc), (x + 21 * sc, yb - 33 * sc), (x + 30 * sc, yb - 24 * sc), (x + 31 * sc, yb - 19 * sc),
                   (x + 27 * sc, yb - 18 * sc), (x + 19 * sc, yb - 24 * sc)], c)
        poly(cv, [(x + 18 * sc, yb - 24 * sc), (x + 20 * sc, yb - 15 * sc), (x + 22 * sc, yb - 23 * sc)], c)
        ant = mix(P['antler'], P['moose2'], 0.15)
        for side in (-1, 1):  # broad palmate antlers with a few tines (they read too small to be a moose)
            ax, ay = x + 19 * sc, yb - 33 * sc
            palm = [(ax, ay), (ax + side * 4 * sc, ay - 3 * sc), (ax + side * 9 * sc, ay - 4 * sc), (ax + side * 12 * sc, ay - 9 * sc),
                    (ax + side * 13 * sc, ay - 6 * sc), (ax + side * 15 * sc, ay - 8 * sc), (ax + side * 15 * sc, ay - 4 * sc),
                    (ax + side * 17 * sc, ay - 4 * sc), (ax + side * 14 * sc, ay - 1 * sc), (ax + side * 7 * sc, ay + 0.5 * sc)]
            poly(cv, palm, ant)
    mx0, my0 = 980, WL + 66
    moose(mx0, my0, 2.0)
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(0, my0, W, H))
    cv.translate(0, my0 * 2)
    cv.scale(1, -1)
    with Clip(cv, path_of([(0, 0), (W, 0), (W, H * 2), (0, H * 2)])):
        moose(mx0, my0, 2.0, refl=True)
    cv.restore()
    rect(cv, mx0 - 40, my0 - 2, 100, 4, P['rip'], 0.8)
    for k in range(4):
        rrect(cv, mx0 - 60 + k * 30, my0 + 8 + k * 12, 50, 2, 1, P['water'], 0.9)
    # two visitors with a camera on the near shore are behind the viewer; ravens over the tundra by day
    if not night:
        for (x, y) in [(560, 260), (590, 272)]:
            curve(cv, [(x - 9, y), (x - 3, y - 4), (x, y), (x + 3, y - 4), (x + 9, y)], P['moose'], 1.8)

    save(surf, out)
    return time.time() - t0


if __name__ == '__main__':
    mode, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(f'{mode} {out} {render(mode, out, w, h):.2f}s')
