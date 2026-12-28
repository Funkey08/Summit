"""Gouache storybook Table Mountain from Bloubergstrand (Cape Town, South Africa).
Usage: python table_mountain.py <time: noon|night|dusk> <out.png> <width> <height>"""
import math
import sys
import time

from gouache import (Clip, R, blade, circle, curve, line, mix, oval, paint, path_of, poly, rect, rrect, save,
                     sky_bands, smooth_path, spoly, surface)

PAL = {
    'noon': dict(
        sky=['#3a7ccc', '#4686d2', '#5592d8', '#68a0dc', '#7fb0e0', '#9cc2e6'],
        sun='#fff6dc', moon=None, star=None, glow=None, litw=None,
        cloth='#ffffff', cloth_sh='#dde6f4', cloth_sh2='#c2d0ea',
        cliff='#9aa2b8', cliff2='#838ca6', cliff3='#6f7894', bed='#aab1c4', slope='#5b6a7c', slope2='#4e5c70',
        city='#e8e4da', city2='#c9c6c0', city3='#a8a8b0', tower='#d8dce4', tower2='#aab4c4', crane='#c8483a', crane2='#3f78b8',
        stadium='#f4f4f0', stadium_sh='#c8ccd4', win=None,
        sea=['#2f62a8', '#2f72b0', '#2f86b4', '#36a0b4', '#48b4b0'], cap='#e8f4f6', foam='#ffffff', foam2='#d8ecf0',
        ship='#3a3a48', ship_red='#b8453a', ship_w='#e8e8e8',
        wet='#b8a88a', sand='#efe2c4', sand2='#e2d2b0', sand3='#d2c09c', shale='#2e2c30', shale2='#45424a',
        dune='#a9a77a', restio='#6a7a3e', restio2='#8a8a4a', fig='#4f7a3a', fig_fl='#d8389a',
        wall='#f6f2ea', wall_sh='#d6d0c4', thatch='#b08a4a', thatch2='#8e6c38', door='#3f6a8a', window='#3a4a5a',
        kite=['#e8462c', '#f2c230', '#2f9ad0', '#2a2a3a'], person=['#d23a2c', '#2d4a7a', '#e9b23f', '#3f8a5e', '#f2f2ee'],
        skin='#9a6a4c', skin2='#e0b090', dog='#c08040', gull='#f4f4f4', gull_sh='#8a8a94',
        za=dict(red='#e03c31', blue='#001489', green='#007749', white='#ffffff', black='#000000', gold='#ffb81c'),
    ),
    'night': dict(
        sky=['#090f2a', '#0d1533', '#121c3e', '#182449', '#1f2d55', '#273761'],
        sun=None, moon='#fff1cf', star='#fff4d6', glow='#ffcf6e', litw='#ffcf6e',
        cloth='#4a5680', cloth_sh='#3a4670', cloth_sh2='#2e3a62',
        cliff='#3a4268', cliff2='#30385c', cliff3='#283050', bed='#444c74', slope='#1c2440', slope2='#182038',
        city='#2c3250', city2='#262c48', city3='#20263e', tower='#323a5c', tower2='#2a3152', crane='#5a3048', crane2='#2a3a5a',
        stadium='#6a72a0', stadium_sh='#4a5280', win='#ffcf6e',
        sea=['#0e1636', '#111a3c', '#141f44', '#18264c', '#1c2c54'], cap='#4a5a8a', foam='#8a98c6', foam2='#5e6c9c',
        ship='#14182a', ship_red='#3a2032', ship_w='#4a5070',
        wet='#2a2c40', sand='#5a5a78', sand2='#4c4c6a', sand3='#40405c', shale='#0e0f1a', shale2='#181a28',
        dune='#2a2e40', restio='#1c2230', restio2='#242a38', fig='#1a2430', fig_fl='#4a2a4a',
        wall='#5a6086', wall_sh='#454a6e', thatch='#3a3446', thatch2='#2e2a3a', door='#1e2a44', window='#ffcf6e',
        kite=['#5a2a3e', '#6a6040', '#2a4a6a', '#14141e'], person=['#4b2a3e', '#1d2a48', '#5a5560', '#24364a', '#6a6e88'],
        skin='#4a3a4a', skin2='#6a5a6a', dog='#3a3040', gull='#8a90b0', gull_sh='#4a5070',
        za=dict(red='#5a2a3a', blue='#141c50', green='#1a3a3a', white='#7a80a0', black='#0a0a12', gold='#6a5a3a'),
    ),
    'dusk': dict(
        sky=['#3a4890', '#5f5ca2', '#9068a6', '#c97c96', '#ec9a82', '#f6bb84'],
        sun=None, moon=None, star='#fff4d6', glow='#ffd27a', litw='#ffd27a',
        cloth='#ffd8c8', cloth_sh='#e8b4b4', cloth_sh2='#c89aaa',
        cliff='#d89a8a', cliff2='#b88080', cliff3='#986a76', bed='#e6aa96', slope='#6a4a64', slope2='#5a3e58',
        city='#f0c8b4', city2='#d4a8a0', city3='#b08890', tower='#f0d0c0', tower2='#c8a0a0', crane='#b0443a', crane2='#4a6aa8',
        stadium='#fae0d4', stadium_sh='#d0a8b0', win='#ffd27a',
        sea=['#4a4a8a', '#524e90', '#5c5494', '#665a98', '#72609c'], cap='#f6d0c8', foam='#fff0e8', foam2='#f0d0d0',
        ship='#2a2030', ship_red='#7a2a30', ship_w='#e8d0c8',
        wet='#a07a78', sand='#f0cdb4', sand2='#e2b8a2', sand3='#cca290', shale='#2a1e26', shale2='#3e2e38',
        dune='#9a7a70', restio='#5a5040', restio2='#7a6a50', fig='#4a5a3a', fig_fl='#d8389a',
        wall='#f4dcd0', wall_sh='#c8a8a8', thatch='#a87a4a', thatch2='#86603a', door='#3f5a8a', window='#ffd27a',
        kite=['#e8462c', '#f2c230', '#2f9ad0', '#2a2a3a'], person=['#c8382c', '#2d3a6a', '#d9a83f', '#3f7a5a', '#f2e2d8'],
        skin='#8a5a4a', skin2='#d0a088', dog='#a86a40', gull='#fff0e8', gull_sh='#a08890',
        za=dict(red='#e03c31', blue='#001489', green='#007749', white='#ffffff', black='#000000', gold='#ffb81c'),
    ),
}

# skyline traced from references/table-mountain/ref-2.jpg (Bloubergstrand): ref px -> frame by one x scale about
# the plateau and a 2.4x vertical poster licence about the sea horizon (keeps the table dead flat, Lion's Head a cone)
HZ = 520.0
REF = [(40, 330), (90, 318), (150, 296), (200, 272), (240, 252), (260, 243), (282, 250), (305, 258), (322, 252),
       (330, 245), (400, 244), (470, 245), (550, 246), (565, 252), (582, 262), (600, 278), (640, 282), (668, 292),
       (690, 292), (705, 296), (718, 288), (735, 275), (748, 284), (770, 300), (800, 312), (830, 322), (880, 330)]


def fx(x):
    # cycle 5: one larger scale about the plateau (the mountain is the hero; it read small over the wide bay)
    return 668 + (x - 440) * 1.8


def fy(y):
    return HZ - (330 - y) * 3.15


SKY = [(fx(x), fy(y)) for x, y in REF]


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
    win = P['win']

    sky_bands(cv, W, H, P['sky'], HZ, seed=11)
    if P['star']:
        sr = R(16)
        for _ in range(200 if night else 24):
            x, y = sr.uniform(0, W), sr.uniform(-10, 300 if night else 120)
            if x < W * 0.45 and y < H * 0.30 and sr.random() < 0.7:
                continue
            circle(cv, x, y, sr.choice([0.6, 0.8, 1.0, 1.3]) if night else 0.6, P['star'], 0.95 if night else 0.6)
    if P['moon']:
        mx, my = 1120, 110
        circle(cv, mx, my, 46, P['moon'], 0.06)
        circle(cv, mx, my, 34, P['moon'], 0.09)
        circle(cv, mx, my, 22, P['moon'])
        circle(cv, mx + 9, my - 6, 19, mix(P['sky'][0], P['moon'], 0.13))
    if P['sun']:
        circle(cv, 1150, 96, 30, P['sun'], 0.18)
        circle(cv, 1150, 96, 20, P['sun'])

    # ------------------------------------------------------------- the massif
    mpath = path_of([(-20, HZ + 4)] + SKY + [(1300, HZ + 4)])
    cv.drawPath(mpath, paint(P['slope']))
    with Clip(cv, mpath):
        # sandstone cliffs: a deep wall under the flat table, a thinner band on Devil's Peak and Lion's Head
        def depth(x):
            u0, u1 = fx(320), fx(560)
            if u0 < x < u1:
                q = min(1.0, (x - u0) / 40, (u1 - x) / 40)
                return 46 + 84 * q
            return 46
        cl = [(x, y + depth(x) + 6 * math.sin(x / 29) + 5 * abs(math.sin(x / 11))) for x, y in SKY]
        cl = []
        for (x0, y0), (x1, y1) in zip(SKY, SKY[1:]):
            for k in range(6):
                u = k / 6
                x = x0 + (x1 - x0) * u
                y = y0 + (y1 - y0) * u
                cl.append((x, y + depth(x) + 6 * math.sin(x / 29) + 5 * abs(math.sin(x / 11))))
        cl.append((SKY[-1][0], SKY[-1][1] + 46))
        poly(cv, SKY + cl[::-1], P['cliff'])
        # gullies and buttress shadows inside the front wall (uneven widths; Platteklip Gorge the deepest)
        with Clip(cv, path_of(SKY + cl[::-1])):
            for (xr, w) in [(352, 5), (384, 9), (430, 6), (470, 14), (505, 5), (530, 8), (548, 12)]:
                x0 = fx(xr)
                poly(cv, [(x0 - w * 0.5, fy(246)), (x0 + w * 0.5, fy(246)), (x0 + w, fy(246) + 160), (x0 - w, fy(246) + 160)], P['cliff2'])
            # sun-side (left) faces of Devil's Peak and Lion's Head a step lighter
            poly(cv, [(fx(200), fy(272)), (fx(260), fy(243)), (fx(262), fy(330)), (fx(180), fy(330))], P['bed'])
            poly(cv, [(fx(705), fy(296)), (fx(735), fy(275)), (fx(737), fy(330)), (fx(700), fy(330))], P['bed'])
        # lower slopes: fynbos and pine stands in a darker band
        lb = [(x, HZ - 40 - 10 * math.sin(x / 90) - 18 * max(0, math.sin(x / 140))) for x in range(-20, 1320, 20)]
        poly(cv, lb + [(1320, HZ + 4), (-20, HZ + 4)], P['slope2'])
        pr = R(5)
        for _ in range(16):  # (cycle 5: soft lighter fynbos patches; the darker ovals read as dark blotches)
            x = pr.uniform(200, 1240)
            y = pr.uniform(HZ - 54, HZ - 14)
            oval(cv, x, y, pr.uniform(12, 22), pr.uniform(2.5, 3.5), mix(P['slope2'], P['slope'], 0.35))

    # the tablecloth: a flat white cloud lying on the plateau and spilling down the front face (day and dusk)
    if not night or True:
        x0, x1 = fx(330), fx(552)
        ytop = fy(245)
        cr = R(3)
        top = [(x0 - 12, ytop + 4), (x0 - 6, ytop - 4)]
        x = x0
        while x < x1:
            top.append((x, ytop - 8 - cr.uniform(0, 12)))
            x += cr.uniform(30, 52)
        top += [(x1 + 10, ytop - 2), (x1 + 14, ytop + 6), (x1 + 6, ytop + 13)]  # rounded ends (no Catmull-Rom whiskers)
        spill = []
        for k in range(14):
            u = k / 13
            xx = (x1 - 6) - u * (x1 - x0 - 4)
            spill.append((xx, ytop + 14 + 10 * abs(math.sin(u * 7.3)) + 6 * math.sin(u * 3.1)))
        cpath = smooth_path(top + spill)
        cv.drawPath(cpath, paint(P['cloth'], 0.96 if not night else 0.7))
        with Clip(cv, cpath):
            poly(cv, [(x0 - 20, ytop + 8), (x1 + 20, ytop + 8), (x1 + 20, ytop + 60), (x0 - 20, ytop + 60)], P['cloth_sh'])
        # the cloth pours over the front edge as one thin veil with a broad, softly lobed foot (separate tongues
        # read as icicles); two flat tones, no blur
        yt = ytop + 8
        foot = []
        for k in range(41):
            xx = x0 + (x1 - x0) * k / 40
            u = (xx - x0) / (x1 - x0)
            dep = 26 + 12 * (0.5 + 0.5 * math.cos(2 * math.pi * (u * 2.6 + 0.2))) + 8 * (0.5 + 0.5 * math.cos(2 * math.pi * u * 1.3))
            dep *= min(1.0, u / 0.08, (1 - u) / 0.08)
            foot.append((xx, yt + dep))
        cv.drawPath(smooth_path(foot, close=False), paint(P['cloth_sh'], 0.5 if not night else 0.35))
        cv.drawPath(smooth_path([(xx, yt + (yy - yt) * 0.45) for xx, yy in foot], close=False),
                    paint(P['cloth'], 0.85 if not night else 0.55))

    # ------------------------------------------------------------- the city ribbon at the waterline
    cr = R(12)
    rect(cv, -20, HZ - 6, W + 40, 8, P['city3'])
    x = 120
    while x < 1250:
        w = cr.uniform(5, 12)
        h = cr.uniform(4, 10) + (16 if 560 < x < 700 and cr.random() < 0.3 else 0)
        rect(cv, x, HZ - h, w, h + 2, cr.choice([P['city'], P['city2']]))
        if win and cr.random() < 0.8:
            for j in range(int(h / 4)):
                rect(cv, x + 1.5, HZ - h + 1.5 + j * 4, w - 3, 1.2, win, 0.85)
        x += w + cr.uniform(0, 3)
    # CBD towers (60-139 m), clustered below the left-centre of the table
    for (xx, w, h) in [(600, 14, 40), (618, 12, 56), (634, 16, 48), (654, 12, 66), (670, 14, 44), (688, 11, 36), (704, 13, 50)]:
        rect(cv, xx, HZ - h, w, h, P['tower'])
        rect(cv, xx + w * 0.62, HZ - h, w * 0.38, h, P['tower2'])
        for j in range(int(h / 5)):
            rect(cv, xx + 2, HZ - h + 3 + j * 5, w * 0.55, 1.4, win if win else P['tower2'], 0.9 if win else 0.6)
    # harbour gantry cranes (booms up)
    for k, xx in enumerate([470, 500, 528]):
        c = P['crane'] if k % 2 == 0 else P['crane2']
        line(cv, [(xx, HZ), (xx, HZ - 34)], c, 2.2)
        line(cv, [(xx + 12, HZ), (xx + 12, HZ - 34)], c, 2.2)
        line(cv, [(xx - 4, HZ - 34), (xx + 18, HZ - 34)], c, 2.4)
        line(cv, [(xx + 6, HZ - 34), (xx + 2, HZ - 60)], c, 1.8)
    # Cape Town Stadium: white lantern bowl at Green Point
    sx0 = 1060
    spoly(cv, [(sx0 - 34, HZ), (sx0 - 30, HZ - 16), (sx0, HZ - 21), (sx0 + 30, HZ - 16), (sx0 + 34, HZ)], P['stadium'])
    spoly(cv, [(sx0 + 4, HZ - 20), (sx0 + 30, HZ - 16), (sx0 + 34, HZ), (sx0 + 8, HZ)], P['stadium_sh'])
    if night:
        oval(cv, sx0, HZ - 10, 30, 8, P['glow'], 0.25)

    # ------------------------------------------------------------- Table Bay
    bands = [HZ, HZ + 30, HZ + 66, HZ + 108, HZ + 150]
    for i, c in enumerate(P['sea']):
        poly(cv, [(-20, bands[i])] + [(x, bands[i] + 3 * math.sin(x / 120 + i)) for x in range(0, 1321, 40)] + [(1320, H + 10), (-20, H + 10)], c)
    if night:  # city lights reflected as broken gold dashes
        gr = R(44)
        for _ in range(120):
            x = gr.uniform(120, 1250)
            y = gr.uniform(HZ + 3, HZ + 60)
            rrect(cv, x, y, gr.uniform(3, 9), 1.3, 0.6, P['glow'], 0.6)
    wr = R(8)
    for _ in range(90):  # whitecaps, longer toward the viewer
        y = wr.uniform(HZ + 8, HZ + 170)
        t = (y - HZ) / 170
        x = wr.uniform(0, W)
        rrect(cv, x, y, 3 + 14 * t * wr.uniform(0.6, 1.2), 1 + 1.4 * t, 1, P['cap'], 0.9)
    # ships at anchor on the horizon (dark hulls, red bottoms)
    for (x, w) in [(260, 46), (880, 58), (1190, 40)]:
        rect(cv, x, HZ - 5, w, 4, P['ship'])
        rect(cv, x, HZ - 1, w, 2, P['ship_red'])
        rect(cv, x + w * 0.7, HZ - 11, w * 0.18, 6, P['ship_w'])
        if night:
            circle(cv, x + w * 0.78, HZ - 12, 1.4, P['glow'])

    # ------------------------------------------------------------- surf lines and the beach
    for k, (yb, amp) in enumerate([(HZ + 168, 4), (HZ + 196, 5)]):
        fo = [(x, yb + amp * math.sin(x / 70 + k * 2) + 3 * math.sin(x / 23)) for x in range(-20, 1321, 16)]
        poly(cv, fo + [(x, y + 7 + 3 * math.sin(x / 31)) for x, y in fo[::-1]], P['foam'])
        poly(cv, [(x, y + 7 + 3 * math.sin(x / 31)) for x, y in fo] + [(x, y + 11) for x, y in fo[::-1]], P['foam2'])
    wet = [(-20, HZ + 222)] + [(x, HZ + 218 + 6 * math.sin(x / 150)) for x in range(0, 1321, 40)] + [(1320, H + 10), (-20, H + 10)]
    spoly(cv, wet, P['wet'])
    beach = [(-20, HZ + 238)] + [(x, HZ + 236 + 8 * math.sin(x / 170 + 1)) for x in range(0, 1321, 40)] + [(1320, H + 10), (-20, H + 10)]
    spoly(cv, beach, P['sand'])
    spoly(cv, [(-20, 780), (400, 772), (900, 778), (1300, 770), (1300, H + 10), (-20, H + 10)], P['sand2'])
    # foam lace at the wet edge
    curve(cv, [(-20, HZ + 222), (300, HZ + 216), (700, HZ + 224), (1000, HZ + 214), (1300, HZ + 220)], P['foam'], 2.5)

    # black shale outcrops awash in foam (left and right)
    def rock(x, yb, w, h, seed):
        rr = R(seed)
        pts = [(x - w / 2, yb)]
        for k in range(1, 6):
            u = k / 6
            pts.append((x - w / 2 + w * u, yb - h * (0.6 + 0.4 * math.sin(u * math.pi)) - rr.uniform(0, h * 0.2)))
        pts.append((x + w / 2, yb))
        spoly(cv, pts, P['shale'])
        spoly(cv, [(x - w / 2 + 4, yb - 2)] + [(px, py + h * 0.25) for px, py in pts[1:4]] + [(x, yb - 2)], P['shale2'])
        curve(cv, [(x - w / 2 - 14, yb + 1), (x, yb + 4), (x + w / 2 + 14, yb + 1)], P['foam'], 3)
    rock(150, HZ + 200, 120, 26, 1)
    rock(260, HZ + 206, 60, 16, 2)
    rock(1160, HZ + 206, 70, 16, 3)

    # kitesurfers: big arc kites on lines over the bay, riders on boards in the surf
    def kite(kx, ky, rx, ry, rider, seed):
        kr = R(seed)
        c1, c2 = P['kite'][seed % 3], P['kite'][(seed + 1) % 3]
        p = [(kx - rx, ky + ry * 0.5), (kx - rx * 0.7, ky - ry * 0.4), (kx, ky - ry), (kx + rx * 0.7, ky - ry * 0.4), (kx + rx, ky + ry * 0.5),
             (kx + rx * 0.8, ky + ry * 0.6), (kx + rx * 0.5, ky - ry * 0.1), (kx, ky - ry * 0.55), (kx - rx * 0.5, ky - ry * 0.1), (kx - rx * 0.8, ky + ry * 0.6)]
        spoly(cv, p, c1)
        with Clip(cv, smooth_path(p)):
            for k in range(-2, 3, 2):
                rect(cv, kx + k * rx * 0.2 - rx * 0.06, ky - ry * 1.2, rx * 0.12, ry * 2, c2)
        rx0, ry0 = rider
        line(cv, [(kx - rx * 0.85, ky + ry * 0.5), (rx0, ry0 - 16)], P['ship'], 0.7)
        line(cv, [(kx + rx * 0.85, ky + ry * 0.5), (rx0, ry0 - 16)], P['ship'], 0.7)
        rrect(cv, rx0 - 12, ry0 - 2, 24, 4, 2, P['kite'][1])
        line(cv, [(rx0 - 3, ry0 - 2), (rx0 - 1, ry0 - 12)], P['person'][1], 3)
        line(cv, [(rx0 + 3, ry0 - 2), (rx0 + 1, ry0 - 12)], P['person'][1], 3)
        poly(cv, [(rx0 - 4, ry0 - 11), (rx0 - 3, ry0 - 22), (rx0 + 4, ry0 - 22), (rx0 + 4, ry0 - 11)], P['ship'])
        circle(cv, rx0 + 1, ry0 - 25, 3, P['skin'])
        curve(cv, [(rx0 - 16, ry0 + 2), (rx0 - 30, ry0 + 4), (rx0 - 44, ry0 + 3)], P['foam'], 2)
    if not night:  # kitesurfers ride by day only
        kite(360, 420, 40, 16, (420, HZ + 150), 0)
        kite(900, 448, 30, 12, (860, HZ + 128), 1)

    # Bloubergstrand: whitewashed thatched fisherman's cottage (Ons Huisie) and a beach house on the dune, left
    spoly(cv, [(-20, 700), (40, 680), (140, 676), (230, 690), (300, 712), (300, 760), (-20, 760)], P['dune'])
    def cottage(x, yb, w, h):
        rect(cv, x, yb - h, w, h, P['wall'])
        rect(cv, x + w * 0.7, yb - h, w * 0.3, h, P['wall_sh'])
        spoly(cv, [(x - 6, yb - h + 2), (x + 8, yb - h - h * 0.75), (x + w - 8, yb - h - h * 0.75), (x + w + 6, yb - h + 2)], P['thatch'])
        poly(cv, [(x + w * 0.55, yb - h - h * 0.75), (x + w - 8, yb - h - h * 0.75), (x + w + 6, yb - h + 2), (x + w * 0.62, yb - h + 2)], P['thatch2'])
        rect(cv, x + w * 0.3, yb - h * 0.62, w * 0.14, h * 0.62, P['door'])
        for wx in (0.1, 0.52):
            rect(cv, x + w * wx, yb - h * 0.7, w * 0.12, h * 0.26, P['window'])
        rect(cv, x + w * 0.12, yb - h - h * 0.95, 6, 14, P['wall'])
    cottage(40, 694, 96, 40)
    # beach house with a flat roof
    rect(cv, 160, 692 - 34, 70, 34, P['wall'])
    rect(cv, 160 + 48, 692 - 34, 22, 34, P['wall_sh'])
    rect(cv, 156, 692 - 38, 78, 5, P['wall_sh'])
    for i in range(3):
        rect(cv, 168 + i * 16, 692 - 26, 9, 10, P['window'])
    # South African flag on a pole by the cottage (clean flat shapes)
    fx0, fy0, fw, fh = 248, 600, 54, 36
    line(cv, [(fx0 - 2, fy0 - 2), (fx0 - 2, 700)], P['shale2'], 2.4)
    Z = P['za']
    rect(cv, fx0, fy0, fw, fh / 2, Z['red'])
    rect(cv, fx0, fy0 + fh / 2, fw, fh / 2, Z['blue'])
    poly(cv, [(fx0, fy0), (fx0 + fw * 0.33, fy0 + fh * 0.4), (fw + fx0, fy0 + fh * 0.4), (fx0 + fw, fy0 + fh * 0.6), (fx0 + fw * 0.33, fy0 + fh * 0.6), (fx0, fy0 + fh)], Z['white'])
    poly(cv, [(fx0, fy0 + fh * 0.07), (fx0 + fw * 0.3, fy0 + fh * 0.44), (fx0 + fw, fy0 + fh * 0.44), (fx0 + fw, fy0 + fh * 0.56), (fx0 + fw * 0.3, fy0 + fh * 0.56), (fx0, fy0 + fh * 0.93)], Z['green'])
    poly(cv, [(fx0, fy0 + fh * 0.2), (fx0 + fw * 0.25, fy0 + fh * 0.5), (fx0, fy0 + fh * 0.8)], Z['gold'])
    poly(cv, [(fx0, fy0 + fh * 0.27), (fx0 + fw * 0.2, fy0 + fh * 0.5), (fx0, fy0 + fh * 0.73)], Z['black'])

    # dune plants in the near corners: restios and sour figs with magenta flowers
    gr = R(21)
    for (x0, x1, yb) in [(-10, 300, 760), (1020, 1290, 744)]:
        for _ in range(16):
            x = gr.uniform(x0, x1)
            for j in range(6):
                blade(cv, x + j * 2.4 - 6, yb + gr.uniform(-6, 6), gr.uniform(14, 30), gr.uniform(-6, 6), 1.8, P['restio'] if j % 2 else P['restio2'])
        for _ in range(8):
            x = gr.uniform(x0, x1)
            y = yb + gr.uniform(-2, 10)
            oval(cv, x, y, 16, 6, P['fig'])
            for _k in range(3):
                circle(cv, x + gr.uniform(-12, 12), y - gr.uniform(1, 5), 2.6, P['fig_fl'])
    if mode != 'noon' and False:
        pass
    spoly(cv, [(1000, 744), (1100, 724), (1220, 716), (1300, 712), (1300, 770), (1000, 770)], P['dune'])
    for _ in range(14):
        x = gr.uniform(1020, 1290)
        for j in range(6):
            blade(cv, x + j * 2.4 - 6, 744 + gr.uniform(-10, 4), gr.uniform(14, 30), gr.uniform(-6, 6), 1.8, P['restio'] if j % 2 else P['restio2'])

    # people on the beach: a family walking with a dog, a fisherman with a rod, a couple at the water
    def person(x, yb, sc, body, legs, skin):
        rect(cv, x - 2 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, legs)
        rect(cv, x + 0.4 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, legs)
        poly(cv, [(x - 3.4 * sc, yb - 8 * sc), (x - 2.8 * sc, yb - 18 * sc), (x + 2.8 * sc, yb - 18 * sc), (x + 3.4 * sc, yb - 8 * sc)], body)
        circle(cv, x, yb - 20.5 * sc, 2.5 * sc, skin)
    person(560, 772, 2.6, P['person'][0], P['person'][1], P['skin'])
    person(600, 774, 2.4, P['person'][4], P['person'][1], P['skin2'])
    person(586, 774, 1.6, P['person'][2], P['person'][3], P['skin'])
    oval(cv, 640, 768, 10, 5, P['dog'])
    circle(cv, 652, 762, 4.5, P['dog'])
    for lx in (-6, -2, 4, 8):
        rect(cv, 640 + lx, 770, 2, 6, P['dog'])
    person(820, 752, 2.4, P['person'][3], P['person'][1], P['skin'])
    line(cv, [(826, 712), (904, 636)], P['shale2'], 1.8)
    curve(cv, [(904, 636), (950, 660), (992, 694)], P['shale2'], 0.7)
    circle(cv, 992, 695, 2.2, P['kite'][0])
    person(740, 750, 2.2, P['person'][2], P['person'][1], P['skin2'])
    person(756, 752, 2.3, P['person'][0], P['person'][1], P['skin'])
    # kelp gulls
    if not night:
        for (x, y) in [(500, 240), (532, 256), (980, 300)]:
            curve(cv, [(x - 10, y), (x - 4, y - 5), (x, y), (x + 4, y - 5), (x + 10, y)], P['gull_sh'], 2)
    # life on the near sand: kelp washed up at the wet line, footprints to the water, a kelp gull standing, shells
    for (kx, ky, n) in [(360, 744, 5), (470, 748, 4), (900, 742, 5)]:
        kr = R(kx)
        for j in range(n):
            x0 = kx + kr.uniform(-20, 20)
            curve(cv, [(x0, ky + kr.uniform(-2, 2)), (x0 + 10, ky - 3), (x0 + 22, ky + 1), (x0 + 30, ky - 2)], P['shale2'], 2.0)
        circle(cv, kx + 26, ky - 1, 3.2, P['shale2'])
    fr = R(8)
    for k in range(9):  # footprints from the family toward the water, small, low contrast
        x = 570 + k * 7 + (k % 2) * 3
        y = 790 - k * 6
        oval(cv, x, y, 2.6, 1.4, P['sand3'])
    gx, gy = 680, 772
    line(cv, [(gx - 2, gy), (gx - 2, gy - 7)], '#e0a040', 1.2)
    line(cv, [(gx + 2, gy), (gx + 2, gy - 7)], '#e0a040', 1.2)
    oval(cv, gx, gy - 12, 10, 5.5, P['gull'])
    poly(cv, [(gx - 9, gy - 14), (gx + 6, gy - 16), (gx + 2, gy - 10), (gx - 13, gy - 9)], '#2e2e36' if not night else P['gull_sh'])
    circle(cv, gx + 9, gy - 18, 4, P['gull'])
    poly(cv, [(gx + 12, gy - 19), (gx + 18, gy - 17.5), (gx + 12, gy - 16.5)], '#f2c230' if not night else P['gull_sh'])
    for (sx, sy) in [(240, 784), (820, 792), (1060, 786)]:
        oval(cv, sx, sy, 3, 2, P['wall_sh'])

    save(surf, out)
    return time.time() - t0


if __name__ == '__main__':
    mode, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(f'{mode} {out} {render(mode, out, w, h):.2f}s')
