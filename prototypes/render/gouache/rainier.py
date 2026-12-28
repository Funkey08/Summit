"""Gouache storybook Mount Rainier from Reflection Lakes (Washington, USA).
Usage: python rainier.py <time: noon|night|dusk> <out.png> <width> <height>"""
import math
import sys
import time

from gouache import (Clip, R, blade, circle, curve, line, mix, oval, paint, path_of, poly, rect, rrect, save,
                     sky_bands, smooth_path, spoly, surface)

PAL = {
    'noon': dict(
        sky=['#2f72c8', '#3c80ce', '#4b8dd4', '#5e9bd9', '#77acde', '#93bde3'],
        sun='#fff6dc', moon=None, star=None, glow=None, litw=None,
        snow='#ffffff', snow_sh='#cad7ee', snow_sh2='#a9badd', rock='#9a8a96', rock2='#7e6e80', rock3='#685a6e',
        fir='#1f3a2c', fir2='#2c4c36', fir3='#173024', meadow='#6a8a3a', meadow2='#82a044', meadow3='#55702e',
        water='#3c6aa8', water_t='#24406e', rip='#a8c4e6', lupine='#7a5ad0', lupine2='#a08ae8', brush='#e0365a', lily='#f6f2e4',
        cloud='#ffffff', cloud_sh='#d6e0ee', marmot='#a89070', marmot2='#6a5a48', rockn='#8a8682', rockn2='#6e6a68',
        person=['#d23a2c', '#2d4a7a', '#e9b23f', '#3f8a5e'], skin='#c9926c', nut='#9aa0a4', nut2='#2a2a30',
        fir4='#27482f', fir5='#30573a', cedar='#8a4e2e', cedar2='#6a3a24', roofg='#3f6e4a', roofg2='#2e5638', stone='#9a948c', win='#3a3a44', ranger='#8a8a5e', ranger2='#3e4a30', hat='#a08454', flag=dict(red='#b22234', white='#ffffff', blue='#3c3b6e'),
    ),
    'night': dict(
        sky=['#090f2a', '#0d1533', '#121c3e', '#182449', '#1f2d55', '#273761'],
        sun=None, moon='#fff1cf', star='#fff4d6', glow='#ffcf6e', litw='#ffcf6e',
        snow='#d6e0f4', snow_sh='#8a98c8', snow_sh2='#6e7cb0', rock='#3a3e62', rock2='#2e3256', rock3='#262a4a',
        fir='#0a0f18', fir2='#0f1520', fir3='#080c14', meadow='#161e2a', meadow2='#1a2432', meadow3='#121822',
        water='#121a38', water_t='#0a1028', rip='#4a5a8a', lupine='#2e2a50', lupine2='#3a3460', brush='#3e2238', lily='#5a6080',
        cloud='#33426e', cloud_sh='#2a3862', marmot='#2a2630', marmot2='#1c1a22', rockn='#2a2e44', rockn2='#20243a',
        person=['#4b2a3e', '#1d2a48', '#5a5560', '#24364a'], skin='#6a5a6a', nut='#3a3e50', nut2='#14141c',
        fir4='#0e1520', fir5='#121a28', cedar='#2a1e24', cedar2='#1e161c', roofg='#18222c', roofg2='#121a22', stone='#2e3040', win='#ffcf6e', ranger='#2e2e30', ranger2='#1a1e20', hat='#3a3228', flag=dict(red='#4a2a3a', white='#7a80a0', blue='#1c2048'),
    ),
    'dusk': dict(
        sky=['#3a4890', '#5f5ca2', '#9068a6', '#c97c96', '#ec9a82', '#f6bb84'],
        sun=None, moon=None, star='#fff4d6', glow='#ffd27a', litw='#ffd27a',
        snow='#ffd6c2', snow_sh='#c89ac0', snow_sh2='#a684b4', rock='#b07a86', rock2='#8e6278', rock3='#724e68',
        fir='#221a28', fir2='#2e2434', fir3='#1a1420', meadow='#5a5a3a', meadow2='#6e6a40', meadow3='#4a4a32',
        water='#6a5a96', water_t='#4a4280', rip='#e8b8c0', lupine='#7a5ac0', lupine2='#a08ad8', brush='#e0365a', lily='#f6e2d8',
        cloud='#f7c6a2', cloud_sh='#d0909c', marmot='#a07a68', marmot2='#6a4a44', rockn='#8a6e70', rockn2='#6e5660',
        person=['#c8382c', '#2d3a6a', '#d9a83f', '#3f7a5a'], skin='#b07a62', nut='#a08890', nut2='#2a2030',
        fir4='#2e2632', fir5='#3a3040', cedar='#7a4436', cedar2='#5a3028', roofg='#3a5040', roofg2='#2c3e34', stone='#8a7478', win='#ffd27a', ranger='#7a7058', ranger2='#3a3a2c', hat='#987456', flag=dict(red='#b22234', white='#f6e6e0', blue='#3c3b6e'),
    ),
}

# skyline traced from references/rainier/ref-1.jpg (Reflection Lakes) by the summit point and one scale (2.0)
MT = [(-40, 410), (68, 376), (268, 300), (468, 220), (588, 140), (668, 112), (720, 106), (768, 104), (820, 106),
      (868, 112), (928, 164), (968, 164), (1028, 200), (1108, 224), (1268, 276), (1340, 300)]
WL = 540.0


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

    def sky(mirror=False):
        sky_bands(cv, W, H, P['sky'], 400, seed=23)
        if P['star']:
            sr = R(19)
            for _ in range(200 if night else 24):
                x, y = sr.uniform(0, W), sr.uniform(-10, 300 if night else 100)
                if x < W * 0.45 and y < H * 0.30 and sr.random() < 0.7:
                    continue
                circle(cv, x, y, sr.choice([0.6, 0.8, 1.0, 1.3]) if night else 0.6, P['star'], 0.95 if night else 0.6)
        if P['moon'] and not mirror:
            mx, my = 1150, 90
            circle(cv, mx, my, 46, P['moon'], 0.06)
            circle(cv, mx, my, 34, P['moon'], 0.09)
            circle(cv, mx, my, 22, P['moon'])
            circle(cv, mx + 9, my - 6, 19, mix(P['sky'][0], P['moon'], 0.13))
        if P['sun'] and not mirror:
            circle(cv, 1160, 70, 30, P['sun'], 0.18)
            circle(cv, 1160, 70, 20, P['sun'])

    def mountain():
        mp = path_of(MT + [(1340, 520), (-40, 520)])
        cv.drawPath(mp, paint(P['snow']))
        with Clip(cv, mp):
            # rock below a snow line that runs parallel to the skyline, with radial glacier tongues reaching down
            def sky_y(x):
                for (x0, y0), (x1, y1) in zip(MT, MT[1:]):
                    if x0 <= x <= x1:
                        return y0 + (y1 - y0) * (x - x0) / max(1e-6, x1 - x0)
                return MT[-1][1]
            # the snow edge: parallel to the skyline, low over the forest, with many broad uneven tongues so the
            # rock reads as a ragged band of cleavers (not one hill)
            tongues = [(300, 70, 18), (410, 90, 26), (520, 60, 16), (610, 110, 30), (735, 70, 20), (830, 120, 30),
                       (960, 80, 20), (1080, 100, 24), (1200, 80, 16)]
            def snow_y(x):
                y = sky_y(x) + 236 + 5 * math.sin(x / 37) + 3 * math.sin(x / 13 + 1)
                for tc, tw, td in tongues:
                    u = (x - tc) / (tw / 2)
                    if abs(u) < 1:
                        y += td * (0.5 + 0.5 * math.cos(math.pi * u))
                return y
            sl = [(x, snow_y(x)) for x in range(-40, 1341, 4)]
            rk = mix(P['rock'], P['snow_sh'], 0.25)
            poly(cv, sl + [(1340, 560), (-40, 560)], rk)
            # (cleaver spires read as fangs: the ragged snow edge alone carries the rock band)
            # shade on the right-hand (east) faces: a terminator that follows spurs, not a ruled line
            poly(cv, [(868, 112), (928, 164), (968, 164), (1028, 200), (1108, 224), (1268, 276), (1340, 300), (1340, 520), (1010, 520),
                      (960, 420), (975, 360), (930, 300), (940, 240), (895, 190), (885, 140)], P['snow_sh'], 0.85)
            # Gibraltar Rock: a thin sloping rock step running down the right shoulder from the skyline (cycle 5: the
            # compact blob read as a floating pebble)
            gx = list(range(922, 1047, 6))
            gtop = [(x, sky_y(x) - 2) for x in gx]
            gbot = [(x, sky_y(x) + 7 + 5 * math.sin(math.pi * (x - 922) / 124)) for x in gx][::-1]
            spoly(cv, gtop + gbot, mix(P['rock'], P['snow_sh'], 0.35))
            spoly(cv, [(x, y + 4) for x, y in gtop[8:]] + [(x, y) for x, y in gbot[:len(gtop) - 8]], mix(P['rock2'], P['snow_sh'], 0.3))
            # ice flutes and crevasse shadows: long, narrow, low-contrast strips falling from the crater rim
            for (x0, y0, x1, y1, w) in [(640, 150, 560, 330, 6), (700, 130, 660, 320, 5), (760, 120, 750, 300, 7),
                                        (820, 126, 850, 300, 5), (560, 190, 470, 340, 6), (480, 230, 380, 360, 5)]:
                spoly(cv, [(x0 - 1, y0), (x0 + 1, y0), ((x0 + x1) / 2 + w, (y0 + y1) / 2), (x1 + w * 0.7, y1), (x1 - w * 0.7, y1),
                           ((x0 + x1) / 2 - w, (y0 + y1) / 2)], P['snow_sh'], 0.55 if night else 0.8)
            # lower rock skirt above the forest
        # summer cloud on the flank at its real altitude
        if not night:
            for (x, y, sc) in [(1150, 250, 1.0), (1240, 262, 0.8)]:
                for dx, dy, r in [(-30, 0, 16), (-8, -8, 20), (16, -6, 18), (36, 0, 14)]:
                    circle(cv, x + dx * sc, y + dy * sc + 3, r * sc, P['cloud_sh'])
                    circle(cv, x + dx * sc - 2, y + dy * sc, r * sc * 0.85, P['cloud'])
                rect(cv, x - 46 * sc, y + 2, 92 * sc, 10 * sc, P['cloud_sh'])

    def forest():
        # the forested ridge across the lake: one mass with subalpine fir and hemlock spires on its edge
        fr = R(7)
        tips = []
        x = -20
        while x < 1320:
            base = 432 + 30 * math.sin(x / 260 + 1) - 20 * max(0, math.sin(x / 180)) + 5 * math.sin(x / 23)
            # (cycle 5: heights grouped into stands and spires overlapping, so the edge is not an even sawtooth)
            h = fr.uniform(26, 60) * (0.7 + 0.55 * (0.5 + 0.5 * math.sin(x / 57 + 1.3)))
            w = h * fr.uniform(0.16, 0.22)
            tips += [(x - w, base), (x, base - h), (x + w, base)]
            x += w * 1.55 + fr.uniform(-3, 2)
        poly(cv, [(-20, WL + 4)] + tips + [(1320, WL + 4)], P['fir'])
        for k in range(0, len(tips) - 2, 6):  # lit right sides on some spires
            (xa, ya), (xb, yb), (xc, yc) = tips[k:k + 3]
            poly(cv, [(xb, yb), (xc, yc), (xb + 1, yc)], P['fir2'])
        # a nearer row of lighter fir/hemlock spires along the shore, so the forest has two depths, not one band
        fr2 = R(17)
        x = -20
        row = []
        while x < 1320:
            base = WL - 12
            h = fr2.uniform(40, 96) * (0.75 + 0.35 * (0.5 + 0.5 * math.sin(x / 140 + 2)))
            w = h * fr2.uniform(0.14, 0.19)
            row.append((x, base, h, w))
            x += w * 2.2 + fr2.uniform(0, 14)
        for (x, base, h, w) in row:
            poly(cv, [(x - w, base), (x, base - h), (x + w, base)], P['fir4'])
            poly(cv, [(x, base - h), (x + w, base), (x + w * 0.15, base)], P['fir5'])
        # (silver snags read as poles at app size; left out)
        poly(cv, [(-20, WL + 4)] + [(x, WL - 22 + 5 * math.sin(x / 70)) for x in range(-20, 1321, 20)] + [(1320, WL + 4)], P['fir3'])
        # far-shore meadow strip with tree islands of younger firs (lighter), lupine dots
        poly(cv, [(-20, WL + 4)] + [(x, WL - 14 + 4 * math.sin(x / 53)) for x in range(-20, 1321, 20)] + [(1320, WL + 4)], P['meadow3'])
        ir = R(29)
        for _ in range(70):
            circle(cv, ir.uniform(0, W), WL - ir.uniform(2, 10), 1.6, P['lupine2'])
        # Paradise Inn (1916 cedar lodge, steep green-shingled roof, dormers, stone chimney) on a meadow rise,
        # with a US flag on its pole: the national-park cue
        ix, iy = 300, WL - 8
        spoly(cv, [(ix - 110, iy + 4), (ix - 60, iy - 6), (ix + 70, iy - 7), (ix + 130, iy + 4)], P['meadow3'])
        rect(cv, ix - 66, iy - 18, 132, 18, P['cedar'])
        rect(cv, ix + 30, iy - 18, 36, 18, P['cedar2'])
        for k in range(10):
            rect(cv, ix - 60 + k * 12.4, iy - 13, 5, 7, P['win'])
        poly(cv, [(ix - 72, iy - 17), (ix - 44, iy - 52), (ix + 44, iy - 52), (ix + 72, iy - 17)], P['roofg'])
        poly(cv, [(ix + 20, iy - 52), (ix + 44, iy - 52), (ix + 72, iy - 17), (ix + 40, iy - 17)], P['roofg2'])
        for k in range(3):  # dormers
            dx = ix - 34 + k * 28
            rect(cv, dx - 6, iy - 38, 12, 10, P['cedar'])
            rect(cv, dx - 3, iy - 35, 6, 6, P['win'])
            poly(cv, [(dx - 9, iy - 37), (dx, iy - 47), (dx + 9, iy - 37)], P['roofg2'])
        rect(cv, ix + 50, iy - 62, 8, 26, P['stone'])
        rect(cv, ix + 49, iy - 64, 10, 3, P['cedar2'])
        fx0, fy0, fw, fh = ix + 96, iy - 66, 26, 14
        line(cv, [(fx0 - 1.5, fy0 - 2), (fx0 - 1.5, iy)], P['stone'], 1.6)
        Fg = P['flag']
        for k in range(7):
            rect(cv, fx0, fy0 + k * fh / 7, fw, fh / 7 + 0.2, Fg['red'] if k % 2 == 0 else Fg['white'])
        rect(cv, fx0, fy0, fw * 0.42, fh * 4 / 7, Fg['blue'])
        for (cx, n) in [(150, 4), (610, 4), (900, 6)]:
            for k in range(n):
                x = cx + k * 11 + ir.uniform(-3, 3)
                h = ir.uniform(26, 46)
                for j in range(5):
                    f = j / 5
                    ty = WL - 6 - h * (0.1 + 0.85 * f)
                    ww = h * 0.18 * (1 - f) + 1.5
                    poly(cv, [(x - ww, ty + h * 0.12), (x, ty - h * 0.06), (x + ww, ty + h * 0.12)], P['fir2'])
        rect(cv, -20, WL - 6, W + 40, 8, P['meadow3'])

    sky()
    mountain()
    forest()

    # ------------------------------------------------------------- Reflection Lake with a partial mirror
    lake = path_of([(-20, WL), (1320, WL), (1320, H + 10), (-20, H + 10)])
    cv.drawPath(lake, paint(P['water']))
    with Clip(cv, lake):
        K = 0.7
        cv.save()
        cv.translate(0, WL * (1 + K))
        cv.scale(1, -K)
        sky(mirror=True)
        mountain()
        forest()
        cv.restore()
        rect(cv, -20, WL, W + 40, H, P['water_t'], 0.35)
        rr = R(5)
        for _ in range(60):
            y = rr.uniform(WL + 6, H - 100)
            rrect(cv, rr.uniform(0, W), y, rr.uniform(20, 90), 1.6, 1, P['rip'], 0.5)

    # ------------------------------------------------------------- near meadow bank (left and right corners)
    def bank(pts, seed):
        spoly(cv, pts, P['meadow'])
        br = R(seed)
        xs = [p[0] for p in pts]
        x0, x1 = min(xs), max(xs)
        for _ in range(int((x1 - x0) / 4)):
            x = br.uniform(x0 + 10, x1 - 10)
            top = min(p[1] for p in pts if abs(p[0] - x) < 80) if any(abs(p[0] - x) < 80 for p in pts) else 700
            y = br.uniform(top + 12, 812)
            k = br.random()
            if k < 0.45:  # lupine spike
                for j in range(5):
                    circle(cv, x, y - 4 - j * 4, 3.2 - j * 0.35, P['lupine'] if j % 2 else P['lupine2'])
                line(cv, [(x, y), (x, y - 6)], P['meadow3'], 1.4)
            elif k < 0.7:  # paintbrush
                spoly(cv, [(x - 3, y), (x - 3, y - 10), (x, y - 15), (x + 3, y - 10), (x + 3, y)], P['brush'])
            elif k < 0.8:
                circle(cv, x, y - 6, 3, P['lily'])
            else:
                for j in range(4):
                    blade(cv, x + j * 2.4 - 4, y, br.uniform(8, 16), br.uniform(-3, 3), 1.6, P['meadow2'] if j % 2 else P['meadow3'])
    bank([(-20, 820), (-20, 640), (120, 650), (260, 690), (380, 740), (460, 820)], 3)
    bank([(860, 820), (940, 742), (1060, 700), (1180, 672), (1300, 664), (1300, 820)], 4)

    # small subalpine firs on the right bank, a boulder with a hoary marmot, two hikers on the left bank
    def fir(x, yb, h):
        for k in range(7):
            f = k / 7
            ty = yb - h * (0.1 + 0.88 * f)
            ww = h * 0.2 * (1 - f) + 2
            poly(cv, [(x - ww, ty + h * 0.12), (x, ty - h * 0.06), (x + ww, ty + h * 0.12)], P['fir'] if k % 2 else P['fir2'])
    fir(1210, 700, 170)
    fir(1150, 690, 110)
    fir(1260, 676, 120)
    spoly(cv, [(980, 742), (990, 712), (1030, 700), (1060, 716), (1066, 742)], P['rockn'])
    spoly(cv, [(1030, 700), (1060, 716), (1066, 742), (1036, 742)], P['rockn2'])
    mx, my = 1016, 704
    # hoary marmot sunning on the boulder: long low body, round head, dark face mask, bushy tail
    oval(cv, mx, my - 6, 18, 7, P['marmot'])
    oval(cv, mx - 4, my - 9, 12, 4, mix(P['marmot'], '#ffffff', 0.25))
    circle(cv, mx + 18, my - 9, 6, P['marmot'])
    oval(cv, mx + 21, my - 8, 3.4, 2.6, P['marmot2'])
    circle(cv, mx + 15, my - 15, 1.8, P['marmot2'])
    spoly(cv, [(mx - 16, my - 6), (mx - 28, my - 4), (mx - 32, my + 1), (mx - 18, my)], P['marmot2'])

    def person(x, yb, sc, body, pack):
        rect(cv, x - 2 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, P['person'][1])
        rect(cv, x + 0.4 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, P['person'][1])
        poly(cv, [(x - 3.4 * sc, yb - 8 * sc), (x - 2.8 * sc, yb - 18 * sc), (x + 2.8 * sc, yb - 18 * sc), (x + 3.4 * sc, yb - 8 * sc)], body)
        rrect(cv, x - 6.5 * sc, yb - 19 * sc, 4.5 * sc, 10 * sc, 1.2 * sc, pack)
        circle(cv, x, yb - 20.5 * sc, 2.5 * sc, P['skin'])
        if night:
            circle(cv, x + 1.5 * sc, yb - 21.5 * sc, 3.2 * sc, P['glow'], 0.2)
            circle(cv, x + 1.5 * sc, yb - 21.5 * sc, 1.2 * sc, P['glow'])
    person(150, 700, 2.5, P['person'][0], P['person'][2])
    person(196, 706, 2.4, P['person'][3], P['person'][1])
    # an NPS ranger in the flat campaign hat, pointing at the mountain
    rx, ry, sc = 262, 724, 2.6
    rect(cv, rx - 2 * sc, ry - 9 * sc, 1.8 * sc, 9 * sc, P['ranger2'])
    rect(cv, rx + 0.4 * sc, ry - 9 * sc, 1.8 * sc, 9 * sc, P['ranger2'])
    poly(cv, [(rx - 3.4 * sc, ry - 8 * sc), (rx - 2.8 * sc, ry - 18 * sc), (rx + 2.8 * sc, ry - 18 * sc), (rx + 3.4 * sc, ry - 8 * sc)], P['ranger'])
    line(cv, [(rx + 2.4 * sc, ry - 16.5 * sc), (rx + 8 * sc, ry - 21 * sc)], P['ranger'], 1.6 * sc)
    circle(cv, rx, ry - 20.5 * sc, 2.5 * sc, P['skin'])
    oval(cv, rx, ry - 22.6 * sc, 5.2 * sc, 1.1 * sc, P['hat'])
    poly(cv, [(rx - 2.4 * sc, ry - 23 * sc), (rx - 1.6 * sc, ry - 26 * sc), (rx, ry - 25 * sc), (rx + 1.6 * sc, ry - 26 * sc),
              (rx + 2.4 * sc, ry - 23 * sc)], P['hat'])
    # mid-ground: black-tailed deer grazing on the far-shore meadow, and a few hikers on the lakeside trail
    for (dx, dsc) in [(420, 1.0), (446, 0.8)]:
        dy = WL - 8
        for lx in (-6, -3, 4, 7):
            line(cv, [(dx + lx * dsc, dy - 10 * dsc), (dx + lx * dsc, dy)], P['marmot2'], 1.4 * dsc)
        spoly(cv, [(dx - 9 * dsc, dy - 10 * dsc), (dx - 8 * dsc, dy - 16 * dsc), (dx + 6 * dsc, dy - 17 * dsc), (dx + 9 * dsc, dy - 11 * dsc)], P['marmot'])
        poly(cv, [(dx + 6 * dsc, dy - 16 * dsc), (dx + 11 * dsc, dy - 9 * dsc), (dx + 13 * dsc, dy - 10 * dsc), (dx + 9 * dsc, dy - 17 * dsc)], P['marmot'])
    for (hx, c) in [(720, P['person'][0]), (734, P['person'][2]), (1040, P['person'][3])]:
        hy = WL - 8
        rect(cv, hx - 1.6, hy - 8, 3.2, 8, P['person'][1])
        rect(cv, hx - 2.4, hy - 15, 4.8, 8, c)
        circle(cv, hx, hy - 17, 2, P['skin'])
    # Clark's nutcracker on a snag by the lake
    line(cv, [(330, 742), (336, 660)], P['marmot2'], 4)
    line(cv, [(334, 690), (352, 676)], P['marmot2'], 2.4)
    oval(cv, 336, 654, 7, 5, P['nut'])
    circle(cv, 342, 649, 3.6, P['nut'])
    poly(cv, [(344, 649), (352, 650), (344, 651)], P['nut2'])
    poly(cv, [(329, 652), (322, 660), (332, 658)], P['nut2'])
    if not night:
        for (x, y) in [(500, 230), (530, 246)]:
            curve(cv, [(x - 9, y), (x - 3, y - 4), (x, y), (x + 3, y - 4), (x + 9, y)], P['fir'], 1.8)

    save(surf, out)
    return time.time() - t0


if __name__ == '__main__':
    mode, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(f'{mode} {out} {render(mode, out, w, h):.2f}s')
