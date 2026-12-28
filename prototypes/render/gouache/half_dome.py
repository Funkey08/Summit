"""Gouache storybook Half Dome from Glacier Point (Yosemite, California, USA).
Usage: python half_dome.py <time: noon|night|dusk> <out.png> <width> <height>"""
import math
import sys
import time

from gouache import (Clip, R, blade, circle, curve, line, mix, oval, paint, path_of, poly, rect, rrect, save,
                     sky_bands, smooth_path, spoly, surface)

PAL = {
    'noon': dict(
        sky=['#2f72c8', '#3c80ce', '#4b8dd4', '#5e9bd9', '#77acde', '#93bde3'],
        sun='#fff6dc', moon=None, star=None, glow=None, litw=None,
        far='#b7c4dc', far2='#a1b0cc', far_snow='#eef2f8',
        gran='#d8d2c6', gran2='#b9b4ae', gran3='#9a98a0', gran4='#807f8c', streak='#a8a29c',
        wall_l='#c8c2b8', wall_l2='#a9a6a6', forest='#2f4a3a', forest2='#3a5a44', forest3='#243a2e',
        apron='#cdc7bb', apron2='#b8b2a6', apron3='#a39e94', gravel='#d6ccb6',
        stone='#a49a8a', stone2='#887f72', railing='#6a4a34', roof='#5a4a3e', roof2='#4a3c32', window='#3a3430', door='#5a3a2a',
        pine='#2e4a34', pine2='#3c5c40', pine3='#22382a', bark='#8a5a3a', bark2='#6a4430',
        manz='#4e6a3a', manz2='#6a8444', manz_bark='#8a3a2a',
        person=['#d23a2c', '#2d4a7a', '#e9b23f', '#3f8a5e', '#f2f2ee'], skin='#c9926c', skin2='#8a5a40',
        ranger='#3e5a36', hat='#6a5a3a', jay='#2f5aa8', jay2='#1e2a44', bear='#2a2220', cloud='#ffffff', cloud_sh='#d6e0ee',
        flag=dict(red='#b22234', white='#ffffff', blue='#3c3b6e'),
    ),
    'night': dict(
        sky=['#090f2a', '#0d1533', '#121c3e', '#182449', '#1f2d55', '#273761'],
        sun=None, moon='#fff1cf', star='#fff4d6', glow='#ffcf6e', litw='#ffcf6e',
        far='#26304f', far2='#212a48', far_snow='#5a6690',
        gran='#7480a8', gran2='#5c6690', gran3='#465076', gran4='#363e62', streak='#525c84',
        wall_l='#3a4266', wall_l2='#30385a', forest='#0f1626', forest2='#141c30', forest3='#0b101e',
        apron='#3e4462', apron2='#343a56', apron3='#2a3048', gravel='#444a68',
        stone='#3a3e58', stone2='#2e324a', railing='#1e1a24', roof='#1e1e2c', roof2='#181824', window='#ffcf6e', door='#2a2030',
        pine='#0e1420', pine2='#141c2a', pine3='#0a0e18', bark='#241c24', bark2='#1c1620',
        manz='#141c28', manz2='#1a2432', manz_bark='#2a1a24',
        person=['#4b2a3e', '#1d2a48', '#5a5560', '#24364a', '#6a6e88'], skin='#6a5a6a', skin2='#4a3a4a',
        ranger='#1a2630', hat='#2e2a2a', jay='#1a2a4a', jay2='#10141e', bear='#0e0c10', cloud='#33426e', cloud_sh='#2a3862',
        flag=dict(red='#4a2a3a', white='#7a80a0', blue='#1c2048'),
    ),
    'dusk': dict(
        sky=['#3a4890', '#5f5ca2', '#9068a6', '#c97c96', '#ec9a82', '#f6bb84'],
        sun=None, moon=None, star='#fff4d6', glow='#ffd27a', litw='#ffd27a',
        far='#9a86b0', far2='#86749e', far_snow='#f2cccc',
        gran='#f4b48a', gran2='#d8907a', gran3='#a87078', gran4='#80586c', streak='#c88878',
        wall_l='#c88a86', wall_l2='#a8707a', forest='#2e2a3a', forest2='#3a3446', forest3='#241f2e',
        apron='#d8a49a', apron2='#c08e8a', apron3='#a8787c', gravel='#e0b4a4',
        stone='#a87a7a', stone2='#8a6068', railing='#4a2a2a', roof='#4a3038', roof2='#3a262e', window='#ffd27a', door='#4a2a2a',
        pine='#2a2030', pine2='#3a2c3c', pine3='#1e1826', bark='#6a3a34', bark2='#52302c',
        manz='#3a4030', manz2='#52563a', manz_bark='#7a3030',
        person=['#c8382c', '#2d3a6a', '#d9a83f', '#3f7a5a', '#f2e2d8'], skin='#b07a62', skin2='#7a4a3a',
        ranger='#3a4a32', hat='#5a4a32', jay='#3a5aa0', jay2='#1e2240', bear='#2a1e22', cloud='#f7c6a2', cloud_sh='#d0909c',
        flag=dict(red='#b22234', white='#ffffff', blue='#3c3b6e'),
    ),
}

# skyline traced from references/half-dome/ref-1.jpg (Glacier Point): ref px -> frame by the summit and one scale
REF_HD = [(300, 400), (400, 250), (440, 232), (515, 195), (520, 170), (560, 100), (578, 82), (600, 76), (625, 74), (650, 77),
          (672, 88), (692, 106), (708, 130), (720, 160), (728, 195), (735, 230), (800, 265), (880, 300), (960, 330), (1000, 350), (1100, 380)]


def F(p):
    return (794 + (p[0] - 625) * 1.25, 95 + (p[1] - 78) * 1.25)


HD = [F(p) for p in REF_HD]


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

    sky_bands(cv, W, H, P['sky'], 330, seed=13)
    if P['star']:
        sr = R(17)
        for _ in range(200 if night else 24):
            x, y = sr.uniform(0, W), sr.uniform(-10, 280 if night else 120)
            if x < W * 0.45 and y < H * 0.30 and sr.random() < 0.7:
                continue
            circle(cv, x, y, sr.choice([0.6, 0.8, 1.0, 1.3]) if night else 0.6, P['star'], 0.95 if night else 0.6)
    if P['moon']:
        mx, my = 1150, 90
        circle(cv, mx, my, 46, P['moon'], 0.06)
        circle(cv, mx, my, 34, P['moon'], 0.09)
        circle(cv, mx, my, 22, P['moon'])
        circle(cv, mx + 9, my - 6, 19, mix(P['sky'][0], P['moon'], 0.13))
    if P['sun']:
        circle(cv, 1160, 80, 30, P['sun'], 0.18)
        circle(cv, 1160, 80, 20, P['sun'])
    # summer cumulus (two, right of the dome)
    def cumulus(x, y, sc, seed):
        cr = R(seed)
        lobes = [(-40, 0, 20), (-16, -12, 24), (12, -16, 22), (36, -4, 18)]
        for dx, dy, r in lobes:
            circle(cv, x + dx * sc, y + dy * sc + 3 * sc, r * sc, P['cloud_sh'])
        for dx, dy, r in lobes:
            circle(cv, x + dx * sc - 3 * sc, y + dy * sc, r * sc * 0.85, P['cloud'])
        rect(cv, x - 56 * sc, y + 4 * sc, 108 * sc, 8 * sc, P['cloud_sh'])
        del cr
    if not night:
        cumulus(1060, 150, 0.9, 1)

    # ------------------------------------------------------------- far High Sierra and Clouds Rest
    far = [(-20, 300), (90, 270), (200, 250), (300, 238), (420, 236), (520, 214), (600, 196), (680, 210), (760, 240),
           (900, 236), (1000, 220), (1100, 228), (1200, 214), (1300, 226)]
    fp = path_of([(-20, 520)] + far + [(1300, 520)])
    cv.drawPath(fp, paint(P['far']))
    with Clip(cv, fp):
        poly(cv, [(600, 196), (680, 210), (760, 240), (760, 400), (640, 400)], P['far2'])

    # ------------------------------------------------------------- left valley walls (North Dome / Royal Arches)
    lw = [(-20, 330), (60, 316), (150, 300), (220, 312), (290, 352), (350, 420), (400, 520), (420, 640), (-20, 640)]
    spoly(cv, lw, P['wall_l'])
    with Clip(cv, smooth_path(lw)):
        # a few tapering, slightly slanted varnish streaks of different lengths (not an even curtain)
        for k, (x0, w, y0, y1, dx) in enumerate([(60, 14, 318, 560, 10), (150, 9, 306, 470, 6), (236, 18, 318, 600, 16)]):
            poly(cv, [(x0, y0), (x0 + w, y0), (x0 + w * 0.6 + dx, y1), (x0 + w * 0.3 + dx, y1)], P['wall_l2'], 0.7)
        # the Royal Arches: two nested arch shadows, thickest at the crown and tapering into the forest (ends hidden)
        for (cx, cy, rx, ry, t) in [(124, 486, 122, 120, 9), (130, 490, 88, 84, 7)]:
            outer = [(cx - rx * math.cos(a), cy - ry * math.sin(a)) for a in [math.pi * k / 24 for k in range(25)]]
            inner = [(cx - rx * math.cos(a), cy - ry * math.sin(a) + t * math.sin(a) ** 1.5) for a in [math.pi * k / 24 for k in range(25)]][::-1]
            spoly(cv, outer + inner, P['wall_l2'], 0.5)
        tips = [(x, 470 + 40 * math.sin(x / 160) - R(int(x)).uniform(0, 14)) for x in range(-20, 440, 10)]
        poly(cv, [(-20, 660)] + tips + [(440, 660)], P['forest2'])

    # ------------------------------------------------------------- Half Dome
    hp = smooth_path(HD + [(1400, 700), (380, 700)])
    cv.drawPath(hp, paint(P['gran']))
    with Clip(cv, hp):
        # sheer north-west face: in shade, with long vertical streaks (desert varnish)
        face = [HD[3], HD[4], HD[5], HD[6], (765, 120), (745, 300), (700, 460), (600, 520), (520, 420)]
        poly(cv, face, P['gran3'])
        for (x0, w, y0, y1) in [(690, 4, 150, 330), (712, 6, 120, 300), (734, 3, 110, 260), (676, 8, 220, 420), (660, 5, 260, 440)]:
            poly(cv, [(x0 - w * 0.3, y0), (x0 + w * 0.3, y0), (x0 + w, y1), (x0 - w, y1)], P['gran4'])
        # the dome's rounded lit back with two shading steps along exfoliation sheets
        for k, d in enumerate([26, 58]):
            arc = [(x, y + d) for x, y in HD[6:16]]
            poly(cv, arc + [(1400, 700), (760, 700), (760, 140)], [P['gran2'], P['gran3']][k] if k == 0 else P['gran3'], 0.55 if k == 0 else 0.0)
        for k in range(3):
            curve(cv, [(800, 128 + k * 30), (860, 136 + k * 34), (910, 190 + k * 30), (940, 280 + k * 20)], P['gran2'], 3)
        # Diving Board shoulder and the forested slopes below the dome
        sh = [(x, y + 34 + 10 * math.sin(x / 40)) for x, y in HD[15:]]
        poly(cv, HD[15:] + sh[::-1], P['gran2'])
        # bare granite slabs breaking through the forest (broad, blunt)
        for (x0, y0, w, h) in []:
            spoly(cv, [(x0 - w / 2, y0 + h), (x0 - w * 0.3, y0 + h * 0.2), (x0, y0), (x0 + w * 0.35, y0 + h * 0.3), (x0 + w / 2, y0 + h)], P['gran2'])
    # forest below the dome, unclipped: its jagged tree top is the seam with the left valley forest
    tips = [(x, 486 - (x - 560) * 0.05 + 24 * math.sin(x / 130) - R(int(x) + 3).uniform(0, 14)) for x in range(250, 1410, 10)]
    poly(cv, [(240, 720)] + tips + [(1410, 720)], P["forest2"])
    poly(cv, [(240, 720)] + [(x, y + 40 + 10 * math.sin(x / 47) + max(0, 380 - x) ** 1.3 * 0.9) for x, y in tips] + [(1410, 720)], P['forest'])
    # conifer spires along the forest edge (uneven heights, grouped)
    spr = R(77)
    for x, y in tips[::2]:
        if spr.random() < 0.55:
            h = spr.uniform(10, 26)
            poly(cv, [(x - h * 0.28, y + 6), (x, y - h), (x + h * 0.28, y + 6)], P['forest2'])
            poly(cv, [(x, y - h), (x + h * 0.28, y + 6), (x + 1, y + 6)], P['forest'])
    # lighter stands of fir inside the dark band, grouped, so the forest is not one flat mass
    for (gx, n, gy) in [(520, 6, 560), (760, 8, 548), (1010, 5, 540), (1180, 7, 532)]:
        for k in range(n):
            x = gx + k * 9 + spr.uniform(-3, 3)
            y = gy + spr.uniform(-6, 6)
            h = spr.uniform(14, 26)
            poly(cv, [(x - h * 0.26, y), (x, y - h), (x + h * 0.26, y)], P['forest2'])

    # Tenaya Canyon: deep dark forest in the V between the walls

    # ------------------------------------------------------------- Glacier Point overlook (near)
    ap = [(-20, H + 10), (-20, 640), (160, 626), (360, 640), (560, 660), (800, 664), (1000, 654), (1300, 640), (1300, H + 10)]
    spoly(cv, ap, P['apron'])
    with Clip(cv, smooth_path(ap)):
        for (y0, c) in [(690, P['apron2']), (748, P['apron3'])]:
            spoly(cv, [(-20, y0)] + [(x, y0 + 8 * math.sin(x / 110 + y0)) for x in range(0, 1321, 40)] + [(1320, H + 20), (-20, H + 20)], c)
        # exfoliation slab edges (long curved lighter lips)
        for (x0, x1, y) in [(80, 420, 700), (520, 900, 712), (980, 1260, 696)]:
            curve(cv, [(x0, y + 6), ((x0 + x1) / 2, y - 6), (x1, y + 4)], P['apron'], 4)
    # stone wall with the brown steel railing along the edge
    for k in range(40):
        x = 300 + k * 18
        rrect(cv, x, 652 + 0.012 * (x - 300) ** 1.0 * 0.3, 17, 12, 2.5, P['stone'] if k % 2 else P['stone2'])
    line(cv, [(300, 634), (1020, 644)], P['railing'], 3)
    line(cv, [(300, 644), (1020, 652)], P['railing'], 2)
    for k in range(13):
        x = 304 + k * 60
        line(cv, [(x, 632 + k * 0.8), (x, 656 + k * 0.8)], P['railing'], 2.4)

    # the stone Geology Hut at the left, with a US flag on a pole
    gx, gy = 120, 650
    rect(cv, gx - 70, gy - 52, 140, 52, P['stone'])
    sr3 = R(4)
    for row in range(5):
        for k in range(8):
            rrect(cv, gx - 68 + k * 18 + (row % 2) * 8, gy - 50 + row * 10, 15, 8, 2, P['stone2'] if sr3.random() < 0.5 else P['stone'])
    poly(cv, [(gx - 82, gy - 52), (gx - 50, gy - 82), (gx + 50, gy - 82), (gx + 82, gy - 52)], P['roof'])
    poly(cv, [(gx + 20, gy - 82), (gx + 50, gy - 82), (gx + 82, gy - 52), (gx + 30, gy - 52)], P['roof2'])
    for wx in (gx - 50, gx + 24):
        rect(cv, wx, gy - 40, 24, 18, litw or P['window'])
    rect(cv, gx - 10, gy - 34, 20, 34, P['door'])
    fx0, fy0, fw, fh = 222, 520, 52, 28
    line(cv, [(fx0 - 2, fy0 - 2), (fx0 - 2, gy)], P['railing'], 2.4)
    Fg = P['flag']
    for k in range(7):
        rect(cv, fx0, fy0 + k * fh / 7, fw, fh / 7, Fg['red'] if k % 2 == 0 else Fg['white'])
    rect(cv, fx0, fy0, fw * 0.42, fh * 4 / 7, Fg['blue'])
    for k in range(3):
        for j in range(2):
            circle(cv, fx0 + 4 + k * 7, fy0 + 4 + j * 7, 1.2, Fg['white'])

    # Jeffrey pine framing the right edge and a red fir; manzanita; boulders
    def pine(x, yb, h, w, seed):
        pr = R(seed)
        poly(cv, [(x - 6, yb), (x - 3, yb - h), (x + 3, yb - h), (x + 7, yb)], P['bark'])
        poly(cv, [(x + 1, yb), (x + 1, yb - h), (x + 3, yb - h), (x + 7, yb)], P['bark2'])
        for k in range(6):
            cy = yb - h * (0.35 + 0.11 * k)
            side = 1 if k % 2 else -1
            ww = w * (1 - k * 0.1) * pr.uniform(0.8, 1.1)
            line(cv, [(x, cy + 8), (x + side * ww * 0.6, cy)], P['bark2'], 3)
            spoly(cv, [(x + side * ww * 0.1, cy + 4), (x + side * ww * 0.3, cy - 14), (x + side * ww, cy - 10), (x + side * ww * 1.05, cy + 6), (x + side * ww * 0.5, cy + 10)], P['pine'])
            spoly(cv, [(x + side * ww * 0.3, cy - 12), (x + side * ww * 0.8, cy - 12), (x + side * ww * 0.7, cy - 2), (x + side * ww * 0.35, cy - 2)], P['pine2'])
        spoly(cv, [(x - w * 0.3, yb - h * 0.95), (x, yb - h * 1.08), (x + w * 0.3, yb - h * 0.95), (x, yb - h * 0.82)], P['pine'])
    pine(1210, 760, 400, 90, 1)
    pine(1090, 700, 200, 50, 2)

    def fir(x, yb, h, w):
        for k in range(7):
            f = k / 7
            ty = yb - h * (0.12 + 0.85 * f)
            ww = w * (1 - f) + 4
            poly(cv, [(x - ww, ty + h * 0.14), (x, ty - h * 0.05), (x + ww, ty + h * 0.14)], P['pine3'] if k % 2 else P['pine'])
        poly(cv, [(x - 3, yb - h + 2), (x, yb - h - 8), (x + 3, yb - h + 2)], P['pine3'])
    fir(30, 660, 220, 36)

    def manz(x, yb, w, seed):
        mr = R(seed)
        for k in range(4):
            line(cv, [(x + mr.uniform(-w * 0.3, w * 0.3), yb), (x + mr.uniform(-w * 0.6, w * 0.6), yb - w * 0.5)], P['manz_bark'], 2.4)
        spoly(cv, [(x - w, yb - 4), (x - w * 0.7, yb - w * 0.6), (x, yb - w * 0.75), (x + w * 0.7, yb - w * 0.55), (x + w, yb - 4)], P['manz'])
        spoly(cv, [(x - w * 0.6, yb - w * 0.5), (x, yb - w * 0.7), (x + w * 0.4, yb - w * 0.5), (x, yb - w * 0.35)], P['manz2'])
    for (x, yb, w, sd) in [(260, 720, 40, 1), (980, 712, 34, 2), (60, 760, 46, 3)]:
        manz(x, yb, w, sd)
    # (cycle 5) grass tufts and a few wildflowers in the slab cracks so the overlook is not a blank apron
    # (kept above the bottom ~90 px)
    tr5 = R(55)
    for (x0, x1, y) in [(80, 420, 700), (520, 900, 712), (980, 1260, 696), (140, 640, 722)]:
        for _ in range(7):
            x = tr5.uniform(x0, x1)
            yy = y + 4 + tr5.uniform(-3, 3)
            for j in range(4):
                blade(cv, x + j * 2.2, yy, tr5.uniform(6, 12), tr5.uniform(-3, 3), 1.6,
                      mix(P['manz'], P['apron3'], 0.3) if j % 2 else mix(P['manz2'], P['apron3'], 0.3))
            if tr5.random() < 0.45 and not night:
                circle(cv, x + 3, yy - 9, 1.8, tr5.choice(['#e9c64f', '#d8544a', '#f2efe6']))
    for (x, y, w) in [(420, 730, 46), (700, 744, 30), (1130, 740, 40)]:
        spoly(cv, [(x - w, y), (x - w * 0.7, y - w * 0.5), (x, y - w * 0.7), (x + w * 0.7, y - w * 0.45), (x + w, y)], P['apron3'])
        spoly(cv, [(x - w * 0.6, y - w * 0.45), (x, y - w * 0.66), (x + w * 0.4, y - w * 0.5), (x - w * 0.1, y - w * 0.35)], P['apron'])

    # people at the railing (a ranger in the flat hat pointing at the dome), a Steller's jay on the wall
    def person(x, yb, sc, body, legs, skin, hat=None):
        rect(cv, x - 2 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, legs)
        rect(cv, x + 0.4 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, legs)
        poly(cv, [(x - 3.4 * sc, yb - 8 * sc), (x - 2.8 * sc, yb - 18 * sc), (x + 2.8 * sc, yb - 18 * sc), (x + 3.4 * sc, yb - 8 * sc)], body)
        circle(cv, x, yb - 20.5 * sc, 2.5 * sc, skin)
        if hat:
            oval(cv, x, yb - 22.4 * sc, 4.6 * sc, 1.1 * sc, hat)
            rect(cv, x - 2.2 * sc, yb - 25 * sc, 4.4 * sc, 2.6 * sc, hat)
    person(520, 700, 2.6, P['ranger'], P['ranger'], P['skin2'], hat=P['hat'])
    line(cv, [(526, 652), (556, 636)], P['skin2'], 3)
    person(600, 702, 2.4, P['person'][0], P['person'][1], P['skin'])
    person(630, 704, 2.2, P['person'][2], P['person'][1], P['skin2'])
    person(616, 704, 1.5, P['person'][3], P['person'][1], P['skin'])
    person(820, 700, 2.4, P['person'][4], P['person'][1], P['skin'])
    rect(cv, 828, 650, 8, 6, P['window'] if not night else P['person'][1])
    jx, jy = 900, 652
    # a mule deer doe and fawn crossing the granite apron (big ears, black-tipped tail)
    def deer(x, yb, sc, c, c2):
        for lx in (-7, -4, 5, 8):
            line(cv, [(x + lx * sc, yb - 12 * sc), (x + lx * sc, yb)], c2, 1.6 * sc)
        spoly(cv, [(x - 10 * sc, yb - 12 * sc), (x - 9 * sc, yb - 19 * sc), (x + 6 * sc, yb - 20 * sc), (x + 10 * sc, yb - 13 * sc), (x, yb - 10 * sc)], c)
        poly(cv, [(x + 6 * sc, yb - 19 * sc), (x + 10 * sc, yb - 29 * sc), (x + 13 * sc, yb - 28 * sc), (x + 10 * sc, yb - 17 * sc)], c)
        spoly(cv, [(x + 10 * sc, yb - 30 * sc), (x + 17 * sc, yb - 27 * sc), (x + 16 * sc, yb - 25 * sc), (x + 10 * sc, yb - 26 * sc)], c)
        for side in (-1, 1):
            spoly(cv, [(x + 11 * sc, yb - 30 * sc), (x + (11 + side * 3) * sc, yb - 35 * sc), (x + (12 + side * 4) * sc, yb - 31 * sc)], c)
        oval(cv, x - 10 * sc, yb - 16 * sc, 1.6 * sc, 2.6 * sc, P['bear'])
        oval(cv, x - 8 * sc, yb - 15 * sc, 2.4 * sc, 2.6 * sc, P['apron'])
    deer(360, 726, 2.0, mix(P['bark'], P['apron3'], 0.35), P['bark2'])
    deer(410, 724, 1.4, mix(P['bark'], P['apron3'], 0.35), P['bark2'])
    # (cycle 5) a couple of day hikers with packs walking toward the hut
    for (hx, hb, sc, k) in [(290, 704, 2.3, 1), (316, 706, 2.1, 3)]:
        person(hx, hb, sc, P['person'][k], P['person'][1], P['skin'])
        rrect(cv, hx - 6.5 * sc, hb - 19 * sc, 4.2 * sc, 9 * sc, 1.2 * sc, P['person'][2 if k == 1 else 0])
    oval(cv, jx, jy, 8, 5, P['jay'])
    poly(cv, [(jx + 4, jy - 4), (jx + 8, jy - 14), (jx + 10, jy - 4)], P['jay2'])
    circle(cv, jx + 8, jy - 5, 3.4, P['jay2'])
    poly(cv, [(jx - 8, jy), (jx - 18, jy + 2), (jx - 8, jy + 3)], P['jay'])
    if night:
        for (x, y) in [(526, 646), (602, 650), (822, 648)]:
            circle(cv, x, y, 5, P['glow'], 0.2)
            circle(cv, x, y, 1.4, P['glow'])
    else:
        for (x, y) in [(470, 220), (500, 236)]:
            curve(cv, [(x - 9, y), (x - 3, y - 4), (x, y), (x + 3, y - 4), (x + 9, y)], P['jay2'], 1.8)

    save(surf, out)
    return time.time() - t0


if __name__ == '__main__':
    mode, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(f'{mode} {out} {render(mode, out, w, h):.2f}s')
