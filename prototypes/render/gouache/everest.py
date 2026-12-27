"""Gouache storybook Everest from Kala Patthar (Khumbu, Nepal).
Usage: python everest.py <time: noon|night|dusk> <out.png> <width> <height>"""
import math
import sys
import time

from gouache import (Clip, R, blade, circle, curve, line, load_peak, mix, oval, paint, path_of, poly, rect,
                     ridge_points, rrect, save, smooth_path, spoly, surface)

PAL = {
    'noon': dict(
        sky=['#2f6cc4', '#3b79cb', '#4b87d2', '#5f97d9', '#78a8de', '#93b9e2'],
        sun='#fff6dc', cloud='#ffffff', cloud_sh='#d3def0', cloud_sh2='#b2c4e0',
        far='#a9bde0', far_snow='#eef3fb', far_sh='#8ea6d2',
        rock='#4a4458', rock2='#3b3648', snow='#ffffff', snow_sh='#c6d3ee', snow_sh2='#a8b8e0',
        nup='#6f7aa8', nup2='#5c6797', nup_snow='#e8eef9', nup_snow_sh='#b9c7e8',
        glacier='#9a958e', glacier2='#857f78', serac='#f2f6fc', serac_sh='#c5d2ea',
        moraine='#8a7a68', moraine2='#76685a', moraine3='#625649', near='#5a4e44', near2='#4a4038', near3='#3a322c',
        foot='#2f2924', wall='#d8d0c0', wall_sh='#aca392', roof_blue='#3f78b8', roof_green='#3f8a5e', roof_red='#b8453a',
        window='#3e4660', litw=None, tent=['#f2c230', '#e8762c', '#d23a2c', '#3f78b8'],
        flags=['#2f6fc4', '#ffffff', '#d23a2c', '#2f9a5a', '#f2c230'], flag_a=1.0, string='#3a3430',
        yak='#2e2622', yak2='#4a3a30', yak_white='#efe8dc', load=['#c8483a', '#e9b23f', '#3f78b8'],
        person=['#d23a2c', '#2d4a7a', '#e9b23f', '#3f8a5e'], skin='#c9926c', stupa='#f2ede2', stupa_sh='#c9c1b2',
        gold='#e0b040', eye='#2a2a3a', star=None, moon=None, glow=None, grass='#8f8050', grass2='#a89660',
    ),
    'night': dict(
        sky=['#090f2a', '#0d1533', '#121c3e', '#182449', '#1f2d55', '#273761'],
        sun=None, cloud='#33426e', cloud_sh='#2a3862', cloud_sh2='#232f56',
        far='#273560', far_snow='#7d8cba', far_sh='#202c55',
        rock='#1a1c36', rock2='#14162e', snow='#dbe3f6', snow_sh='#8f9dcc', snow_sh2='#7584b8',
        nup='#242c52', nup2='#1e2548', nup_snow='#b6c3e6', nup_snow_sh='#7c8bbe',
        glacier='#2a3050', glacier2='#242a48', serac='#8a98c6', serac_sh='#5e6c9c',
        moraine='#22283f', moraine2='#1d2237', moraine3='#181c30', near='#171a2c', near2='#131626', near3='#0f1120',
        foot='#0b0d1a', wall='#454a6e', wall_sh='#363a5c', roof_blue='#1f3256', roof_green='#1f3a3e', roof_red='#3e2438',
        window='#ffcf6e', litw='#ffcf6e', tent=['#ffcf6e', '#f0a050', '#c87040', '#ffcf6e'],
        flags=['#2a3a6a', '#7c84a8', '#5a2a3e', '#24464a', '#6a6040'], flag_a=1.0, string='#0f0f1c',
        yak='#121220', yak2='#1c1a2c', yak_white='#6a6f8e', load=['#4a2a3e', '#5a5040', '#2a3a5a'],
        person=['#4b2a3e', '#1d2a48', '#5a5560', '#24364a'], skin='#6a5a6a', stupa='#8a90b0', stupa_sh='#5e6488',
        gold='#8a7a50', eye='#141420', star='#fff4d6', moon='#fff1cf', glow='#ffcf6e', grass='#22263a', grass2='#2a2e44',
    ),
    'dusk': dict(
        sky=['#3a4890', '#5f5ca2', '#9068a6', '#c97c96', '#ec9a82', '#f6bb84'],
        sun=None, cloud='#f7c6a2', cloud_sh='#d0909c', cloud_sh2='#a87a96',
        far='#9a86b0', far_snow='#f6d0cc', far_sh='#7c6ca0',
        rock='#5a3e58', rock2='#4a3250', snow='#ffd9c6', snow_sh='#c49ac0', snow_sh2='#a684b4',
        nup='#7a5e90', nup2='#664f82', nup_snow='#fbd0c4', nup_snow_sh='#b893b8',
        glacier='#8a7086', glacier2='#765f78', serac='#f4d4d0', serac_sh='#c0a0c0',
        moraine='#86636c', moraine2='#72545e', moraine3='#5e4652', near='#4e3a44', near2='#40303a', near3='#342630',
        foot='#271d26', wall='#e0c2b6', wall_sh='#ad94a2', roof_blue='#4a6aa8', roof_green='#4a7a68', roof_red='#b0443a',
        window='#ffd27a', litw='#ffd27a', tent=['#f2c230', '#e8762c', '#d23a2c', '#3f78b8'],
        flags=['#3a6ab8', '#f6e8e0', '#d23a2c', '#3a8a5a', '#f2c230'], flag_a=1.0, string='#2a2028',
        yak='#2a1e22', yak2='#40302e', yak_white='#e8d2c8', load=['#c8483a', '#e0a840', '#3f6aa8'],
        person=['#c8382c', '#2d3a6a', '#d9a83f', '#3f7a5a'], skin='#b07a62', stupa='#f2ddd2', stupa_sh='#c0a6aa',
        gold='#e0a840', eye='#2a2030', star='#fff4d6', moon=None, glow='#ffd27a', grass='#7a5a52', grass2='#8a6a5a',
    ),
}


def render(mode, out, OW, OH):
    t0 = time.time()
    P = PAL[mode]
    W = 1280.0
    H = OH * W / OW
    s = OW / W
    surf = surface(OW, OH)
    cv = surf.getCanvas()
    cv.scale(s, s)
    night = mode == 'night'
    litw = P['litw']
    base = H * 0.60

    # ------------------------------------------------------------- sky
    edges = [0, 0.11, 0.21, 0.30, 0.39, 0.48]
    for i, c in enumerate(P['sky']):
        rect(cv, 0, edges[i] * H, W, H, c)
    for i in range(1, len(P['sky'])):
        y = edges[i] * H
        spoly(cv, [(x, y + 3 * math.sin(x / 90 + i)) for x in range(0, 1300, 20)] + [(1300, y - 12), (0, y - 12)], P['sky'][i - 1])
    if P['star']:
        sr = R(14)
        for _ in range(200 if night else 30):
            x, y = sr.uniform(0, W), sr.uniform(0, H * (0.5 if night else 0.2))
            if x < W * 0.45 and y < H * 0.30 and sr.random() < 0.7:
                continue
            circle(cv, x, y, sr.choice([0.6, 0.8, 1.0, 1.3]) if night else 0.6, P['star'], 0.95 if night else 0.6)
        if night:  # milky way as a stepped pale band of dots
            for k in range(220):
                t = sr.random()
                x = 700 + t * 600
                y = 20 + t * 200 + sr.gauss(0, 14)
                circle(cv, x, y, sr.choice([0.5, 0.6, 0.8]), P['star'], 0.6)
    if P['moon']:
        mx, my = 1130, 80
        circle(cv, mx, my, 46, P['moon'], 0.06)
        circle(cv, mx, my, 34, P['moon'], 0.09)
        circle(cv, mx, my, 22, P['moon'])
        circle(cv, mx + 9, my - 6, 19, mix(P['sky'][0], P['moon'], 0.13))
    if P['sun']:
        circle(cv, 1140, 64, 30, P['sun'], 0.18)
        circle(cv, 1140, 64, 20, P['sun'])

    d = load_peak('everest')
    # far layer (Changtse, Tibet) and the hero layer (West Shoulder, Everest, Nuptse)
    sxf, syf = 0.56, 0.17
    rp_far = ridge_points(d, W, H, sxf, syf, base, layer=1)
    rp = ridge_points(d, W, H, sxf, syf, base, layer=2)
    far = [(x, min(y, base)) for x, y in rp_far if -60 < x < W + 60]
    far = [(-80, far[0][1])] + far + [(W + 80, far[-1][1])]
    fpath = path_of([(far[0][0], base + 10)] + far + [(far[-1][0], base + 10)])
    cv.save()
    cv.clipRect(__import__('skia').Rect.MakeLTRB(220, -10, W + 10, H + 10))
    cv.drawPath(fpath, paint(P['far']))
    with Clip(cv, fpath):
        fsn = [(x, y + 14 + 5 * math.sin(x / 11)) for x, y in far]
        poly(cv, far + fsn[::-1], P['far_snow'])
    cv.restore()
    pts = [(x, min(y, base)) for x, y in rp if -60 < x < W + 60]
    pts = [(-80, pts[0][1])] + pts + [(W + 80, pts[-1][1])]
    sx, sy = sxf * W, syf * H
    mpath = path_of([(pts[0][0], base + 10)] + pts + [(pts[-1][0], base + 10)])
    cv.drawPath(mpath, paint(P['nup']))
    with Clip(cv, mpath):
        # snow on the whole massif in stepped flutes, rock bands showing
        sn = [(x, y + 34 + 16 * abs(math.sin(x / 23)) + 14 * max(0, math.sin(x / 47)) ** 2) for x, y in pts]
        snow_path = path_of(pts + sn[::-1])
        cv.drawPath(snow_path, paint(P['nup_snow']))
        # fluted faces: stepped light/shade flutes kept inside the snow band (no hanging icicles)
        with Clip(cv, snow_path):
            fr = R(3)
            for k in range(70):
                x = sx + 40 + k * 9 + fr.uniform(-2, 2)
                ytop = min((y for xx, y in pts if abs(xx - x) < 6), default=base)
                L = fr.uniform(22, 70)
                w = fr.uniform(1.6, 3.4)
                if fr.random() < 0.55:
                    spoly(cv, [(x - w, ytop - 4), (x + w, ytop - 4), (x + w * 1.1, ytop + L), (x, ytop + L + 4), (x - w * 1.1, ytop + L)], P['nup_snow_sh'])
            for k in range(40):
                x = sx - 520 + k * 12 + fr.uniform(-2, 2)
                ytop = min((y for xx, y in pts if abs(xx - x) < 6), default=base)
                L = fr.uniform(18, 56)
                if fr.random() < 0.45:
                    spoly(cv, [(x - 2, ytop - 4), (x + 2, ytop - 4), (x + 2.2, ytop + L), (x, ytop + L + 3), (x - 2.2, ytop + L)], P['nup_snow_sh'])
        # Everest's dark summit pyramid: rock zone bounded by the real ridge (clip) and a ragged snow line
        ev = [(sx - 145, sy - 60), (sx + 140, sy - 60), (sx + 132, sy + 114)]
        for k in range(12):
            t = k / 11
            ev.append((sx + 115 - 250 * t, sy + 112 - 28 * t - 14 * math.sin(t * math.pi) + 6 * math.sin(k * 2.3)))
        ev.append((sx - 148, sy + 78))
        evp = path_of(ev)
        cv.drawPath(evp, paint(P['rock']))
        with Clip(cv, evp):
            poly(cv, [(sx + 2, sy - 10), (sx + 60, sy + 140), (sx + 200, sy + 140), (sx + 200, sy - 10)], P['rock2'])
            # snow on the ledges of the south-west face, slanting with the strata
            er = R(8)
            for k in range(22):
                y0 = sy + 14 + er.uniform(0, 90)
                x0 = sx + er.uniform(-80, 70)
                L = er.uniform(10, 26)
                c = P['snow'] if x0 < sx else P['snow_sh']
                spoly(cv, [(x0, y0), (x0 + L, y0 + L * 0.35), (x0 + L - 2, y0 + L * 0.35 + 2.6), (x0 - 1, y0 + 2.4)], c)
        # stepped rock bands lower on the massif
        for k, (yy, c) in enumerate([(sy + 215, P['nup2']), (sy + 275, mix(P['nup2'], P['glacier2'], 0.4))]):
            bp = []
            for x in range(-80, 1360, 6):
                y = yy + 8 * math.sin(x / 60 + k) + 16 * max(0, math.sin(x / 37 + k * 2)) ** 3
                bp.append((x, y))
            poly(cv, [(-80, H)] + bp + [(1360, H)], c)
        # cool shade on the right-hand faces of the massif
        poly(cv, [(sx + 40, sy - 100), (sx + 140, sy + 120), (sx + 260, base + 10), (W + 80, base + 10), (W + 80, sy - 100)], P['nup2'], 0.3)
    # summit wind plume (flat stepped banner of cloud blowing east)
    plume = [(sx + 2, sy - 1), (sx + 50, sy - 5), (sx + 120, sy - 3), (sx + 190, sy + 6), (sx + 120, sy + 5), (sx + 50, sy + 5), (sx + 8, sy + 6)]
    spoly(cv, plume, P['cloud'], 0.8 if not night else 0.45)
    spoly(cv, [(sx + 40, sy + 2), (sx + 110, sy + 1), (sx + 170, sy + 5), (sx + 100, sy + 5)], P['cloud_sh'], 0.8 if not night else 0.45)

    # ------------------------------------------------------------- Khumbu glacier, icefall, Base Camp
    gy = base - 6
    floor = [(-20, base - 4), (200, gy + 14), (420, gy - 2), (600, gy - 12), (760, gy - 22), (900, gy - 18), (1100, gy - 4), (1300, gy + 10), (1300, gy + 120), (-20, gy + 140)]
    spoly(cv, floor, P['glacier2'])
    gl = [(-20, gy + 50), (200, gy + 26), (420, gy + 8), (600, gy - 4), (760, gy - 16), (900, gy - 10), (1100, gy + 6), (1300, gy + 22), (1300, gy + 120), (-20, gy + 140)]
    spoly(cv, gl, P['glacier'])
    with Clip(cv, smooth_path(gl)):
        for k in range(5):
            yy = gy + 6 + k * 18
            curve(cv, [(-20, yy + 40), (400, yy + 4), (800, yy - 6), (1300, yy + 20)], P['glacier2'], 3)
        # icefall tumbling out of the Western Cwm
        ir = R(19)
        for _ in range(60):
            x = ir.uniform(sx + 40, sx + 160)
            y = ir.uniform(gy - 30, gy + 20)
            spoly(cv, [(x - 5, y + 4), (x - 1, y - 6), (x + 4, y - 3), (x + 6, y + 4)], P['serac'] if ir.random() < 0.6 else P['serac_sh'])
        # ice ridges (seracs) down the glacier centre: rounded humps in two tones, grouped along the medial line
        for k in range(90):
            x = 120 + k * 12 + ir.uniform(-5, 5)
            y = gy + 22 + (1 - x / 1300) * 20 + 3 * math.sin(x / 50) + ir.uniform(-2, 2)
            w = ir.uniform(5, 11)
            h = ir.uniform(2.5, 5)
            spoly(cv, [(x - w / 2, y), (x - w * 0.3, y - h), (x + w * 0.2, y - h * 1.1), (x + w / 2, y)], P['serac'])
            spoly(cv, [(x + w * 0.05, y - h * 0.9), (x + w * 0.2, y - h * 1.1), (x + w / 2, y), (x + w * 0.1, y)], P['serac_sh'])
        # Base Camp tents at the foot of the icefall
        for k in range(50):
            x = sx + 10 + ir.uniform(0, 180)
            y = gy + 22 + ir.uniform(0, 16)
            c = ir.choice(P['tent'])
            poly(cv, [(x - 3, y), (x, y - 3.4), (x + 3, y)], c)
            if night and ir.random() < 0.5:
                circle(cv, x, y - 1.5, 3, P['glow'], 0.25)

    # ------------------------------------------------------------- moraine slope and Gorak Shep lodges
    mr = [(-20, H), (-20, gy + 90), (200, gy + 76), (500, gy + 84), (800, gy + 70), (1100, gy + 80), (1300, gy + 70), (1300, H)]
    spoly(cv, mr, P['moraine'])
    rect(cv, -20, gy + 120, W + 40, H, P['moraine2'])
    rr = R(31)
    for _ in range(50):
        x = rr.uniform(0, W)
        y = rr.uniform(gy + 80, gy + 150)
        spoly(cv, [(x - 6, y + 2), (x - 2, y - 3), (x + 5, y - 2), (x + 7, y + 2)], rr.choice([P['moraine2'], P['moraine3']]))

    def lodge(x, yb, w, h, roof, floors=1):
        rect(cv, x, yb - h, w, h, P['wall'])
        rect(cv, x + w * 0.7, yb - h, w * 0.3, h, P['wall_sh'])
        for f in range(floors):
            for i in range(max(2, int(w / 9))):
                wx = x + 3 + i * 9
                if wx + 4 > x + w:
                    break
                rect(cv, wx, yb - h + 3 + f * (h / floors), 4, 3.6, litw or P['window'])
        poly(cv, [(x - 3, yb - h), (x + 4, yb - h - 7), (x + w - 4, yb - h - 7), (x + w + 3, yb - h)], roof)
        rect(cv, x - 3, yb - h - 1, w + 6, 1.2, mix(roof, '#000000', 0.3))
    lx = 140
    for k, (w, h, roof, fl) in enumerate([(46, 20, P['roof_blue'], 2), (34, 14, P['roof_green'], 1), (52, 22, P['roof_blue'], 2), (30, 13, P['roof_red'], 1), (40, 16, P['roof_green'], 1)]):
        lodge(lx, gy + 112 + (k % 2) * 4, w, h, roof, fl)
        lx += w + 12
    # Gorak Shep's frozen sandy flat
    spoly(cv, [(470, gy + 124), (600, gy + 114), (760, gy + 118), (720, gy + 132), (520, gy + 134)], P['serac_sh'])
    # yak caravan on the trail
    trail = [(-20, gy + 150), (300, gy + 136), (700, gy + 140), (1000, gy + 128), (1300, gy + 132)]
    curve(cv, trail, P['moraine3'], 5)

    def yak(x, yb, sc, flip=1, white=False):
        c = P['yak_white'] if white else P['yak']
        f = flip
        for lx2 in (-6, -3, 4, 7):
            line(cv, [(x + lx2 * sc * f, yb - 6 * sc), (x + lx2 * sc * f, yb)], c, 1.8 * sc)
        spoly(cv, [(x - 10 * sc * f, yb - 5 * sc), (x - 10 * sc * f, yb - 12 * sc), (x - 2 * sc * f, yb - 15 * sc), (x + 8 * sc * f, yb - 14 * sc),
                   (x + 10 * sc * f, yb - 6 * sc), (x, yb - 3 * sc)], c)
        # shaggy skirt
        for k in range(7):
            xx = x + (-9 + k * 3) * sc
            poly(cv, [(xx - 1.5 * sc, yb - 6 * sc), (xx + 1.5 * sc, yb - 6 * sc), (xx, yb - 2 * sc)], c)
        oval(cv, x + 12 * sc * f, yb - 10 * sc, 3.6 * sc, 3 * sc, c)
        curve(cv, [(x + 11 * sc * f, yb - 12 * sc), (x + 9 * sc * f, yb - 16 * sc), (x + 12 * sc * f, yb - 17 * sc)], P['yak_white'] if not white else P['yak2'], 1.0 * sc)
        # load with coloured blanket
        rrect(cv, x - 6 * sc, yb - 19 * sc, 12 * sc, 6 * sc, 1.5 * sc, P['load'][int(x) % 3])
        rect(cv, x - 6 * sc, yb - 15 * sc, 12 * sc, 1.4 * sc, P['load'][(int(x) + 1) % 3])
    for k, x in enumerate([780, 812, 846, 880]):
        yak(x, gy + 140 - k * 1.5, 1.05, white=(k == 2))
    # porter + trekkers
    def person(x, yb, sc, body, pack=None, lamp=False):
        rect(cv, x - 2 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, P['person'][1])
        rect(cv, x + 0.4 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, P['person'][1])
        poly(cv, [(x - 3.4 * sc, yb - 8 * sc), (x - 2.8 * sc, yb - 18 * sc), (x + 2.8 * sc, yb - 18 * sc), (x + 3.4 * sc, yb - 8 * sc)], body)
        if pack:
            rrect(cv, x - 6.5 * sc, yb - 19 * sc, 4.5 * sc, 10 * sc, 1.2 * sc, pack)
        circle(cv, x, yb - 20.5 * sc, 2.5 * sc, P['skin'])
        oval(cv, x, yb - 22.6 * sc, 3 * sc, 1.6 * sc, body)
        if lamp:
            circle(cv, x + 1.5 * sc, yb - 21.5 * sc, 6 * sc, P['glow'], 0.22)
            circle(cv, x + 1.5 * sc, yb - 21.5 * sc, 1.2 * sc, P['glow'])
    person(740, gy + 142, 0.9, P['person'][0], P['load'][1])

    # ------------------------------------------------------------- Kala Patthar summit: blocks, cairn, chorten, prayer flags
    nr = R(41)
    crest = [(-20, H + 10), (-20, H - 210), (90, H - 225), (200, H - 214), (330, H - 196), (480, H - 170), (650, H - 150),
             (820, H - 140), (1000, H - 148), (1150, H - 166), (1300, H - 182), (1300, H + 10)]
    spoly(cv, crest, P['near'])
    with Clip(cv, smooth_path(crest)):
        for _ in range(70):
            x = nr.uniform(-20, W)
            y = nr.uniform(H - 225, H - 90)
            w = nr.uniform(16, 46)
            h = w * nr.uniform(0.35, 0.6)
            poly(cv, [(x, y + h), (x + w * 0.1, y + h * 0.2), (x + w * 0.55, y), (x + w, y + h * 0.4), (x + w * 0.9, y + h)], P['near2'])
            poly(cv, [(x + w * 0.1, y + h * 0.2), (x + w * 0.55, y), (x + w * 0.6, y + h * 0.5), (x + w * 0.2, y + h * 0.6)], mix(P['near'], P['moraine'], 0.5))
        rect(cv, -20, H - 90, W + 40, 100, P['near3'])
        for _ in range(26):
            x = nr.uniform(0, W)
            y = nr.uniform(H - 150, H - 96)
            for j in range(4):
                blade(cv, x + j * 2.4 - 4, y, nr.uniform(4, 9), nr.uniform(-3, 3), 1.5, P['grass'] if j % 2 else P['grass2'])
    rect(cv, -20, H - 50, W + 40, 60, P['foot'])

    # cairn on the high point (left), wrapped in prayer flags
    cx0, cy0 = 150, H - 214
    for k, (w, h) in enumerate([(70, 18), (56, 16), (44, 14), (32, 12), (20, 10)]):
        y = cy0 - sum(hh for _, hh in [(70, 18), (56, 16), (44, 14), (32, 12), (20, 10)][:k + 1]) + 4
        rrect(cv, cx0 - w / 2 + (k % 2) * 3, y, w, h, 4, P['near2'] if k % 2 else mix(P['near'], P['moraine'], 0.5))
    pole_top = (cx0 + 2, cy0 - 130)
    line(cv, [(cx0 + 2, cy0 - 60), pole_top], P['string'], 2)

    def flag_string(p0, p1, sag, n, sc=1.0):
        pts2 = []
        for i in range(n + 1):
            t = i / n
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + (p1[1] - p0[1]) * t + sag * 4 * t * (1 - t)
            pts2.append((x, y))
        curve(cv, pts2, P['string'], 0.8)
        for i in range(1, n):
            x, y = pts2[i]
            c = P['flags'][i % 5]
            w = 9 * sc
            h = 11 * sc
            poly(cv, [(x - w / 2, y), (x + w / 2, y + 0.5), (x + w / 2 + 1, y + h), (x - w / 2 + 1, y + h - 0.5)], c, P['flag_a'])
    flag_string(pole_top, (520, H - 172), 46, 22)
    flag_string(pole_top, (-20, H - 160), 34, 9)
    flag_string((cx0 + 2, cy0 - 90), (360, H - 196), 24, 12)
    flag_string((560, H - 168), (980, H - 150), 30, 22, 0.9)
    for (x, y) in [(560, H - 168), (980, H - 150), (520, H - 172)]:
        line(cv, [(x, y + 30), (x, y - 4)], P['string'], 1.6)

    # chorten (small stupa) with painted eyes
    def chorten(x, yb, sc):
        rect(cv, x - 18 * sc, yb - 8 * sc, 36 * sc, 8 * sc, P['stupa_sh'])
        rect(cv, x - 14 * sc, yb - 14 * sc, 28 * sc, 6 * sc, P['stupa'])
        spoly(cv, [(x - 13 * sc, yb - 14 * sc), (x - 11 * sc, yb - 24 * sc), (x, yb - 28 * sc), (x + 11 * sc, yb - 24 * sc), (x + 13 * sc, yb - 14 * sc)], P['stupa'])
        poly(cv, [(x + 4 * sc, yb - 27 * sc), (x + 11 * sc, yb - 24 * sc), (x + 13 * sc, yb - 14 * sc), (x + 6 * sc, yb - 14 * sc)], P['stupa_sh'])
        rect(cv, x - 6 * sc, yb - 36 * sc, 12 * sc, 8 * sc, P['stupa'])
        for side in (-1, 1):
            spoly(cv, [(x + side * 4.5 * sc - 2.4 * sc, yb - 32 * sc), (x + side * 4.5 * sc, yb - 33.6 * sc), (x + side * 4.5 * sc + 2.4 * sc, yb - 32 * sc), (x + side * 4.5 * sc, yb - 31 * sc)], P['eye'])
        curve(cv, [(x - 1 * sc, yb - 31 * sc), (x, yb - 29.5 * sc), (x + 1 * sc, yb - 30.5 * sc)], P['eye'], 0.8 * sc)
        for k in range(5):
            w = (8 - k * 1.3) * sc
            rect(cv, x - w / 2, yb - (38 + k * 3.2) * sc, w, 2.4 * sc, P['gold'])
        poly(cv, [(x - 4 * sc, yb - 54 * sc), (x, yb - 60 * sc), (x + 4 * sc, yb - 54 * sc)], P['gold'])
    chorten(1080, H - 150, 1.5)
    flag_string((1080, H - 240), (1300, H - 200), 24, 9, 0.9)
    flag_string((1080, H - 240), (900, H - 150), 20, 8, 0.9)
    # mani stones
    for k in range(6):
        x = 900 + k * 16
        rrect(cv, x, H - 152 + (k % 2), 13, 8, 3, P['stupa_sh'] if k % 2 else P['near2'])
    # trekkers on the summit crest
    person(330, H - 192, 1.5, P['person'][0], P['person'][2], lamp=night)
    person(370, H - 186, 1.45, P['person'][3], P['person'][1], lamp=night)
    person(700, H - 150, 1.5, P['person'][2], P['person'][0], lamp=night)
    # a raven
    if not night:
        for (x, y) in [(470, 260)]:
            curve(cv, [(x - 8, y), (x - 3, y - 3), (x, y), (x + 3, y - 3), (x + 8, y)], P['near3'], 1.6)

    save(surf, out)
    return time.time() - t0


if __name__ == '__main__':
    mode, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(f'{mode} {out} {render(mode, out, w, h):.2f}s')
