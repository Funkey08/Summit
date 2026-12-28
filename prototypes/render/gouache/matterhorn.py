"""Gouache storybook Matterhorn from the Riffelsee (Zermatt, Switzerland).
Usage: python matterhorn.py <time: noon|night|dusk> <out.png> <width> <height>"""
import math
import sys
import time

import skia
from gouache import sky_bands
from gouache import (Clip, R, blade, circle, curve, line, load_peak, mix, oval, paint, path_of, poly, rect,
                     ridge_points, rrect, save, smooth_path, spoly, surface)

PAL = {
    'noon': dict(
        sky=['#3d7fd0', '#4c8bd6', '#5d99dc', '#71a8e1', '#88b7e6', '#a2c8ec'],
        sun='#fff6dc', cloud='#ffffff', cloud_sh='#cddcf0', cloud_sh2='#aec5e3',
        far='#b3c7e3', far_sh='#93aad0', far_snow='#f2f6fc',
        lit='#a8836a', lit2='#94725e', shade='#5d6688', shade2='#4e5779', top='#6f5850',
        snow='#ffffff', snow_sh='#c9d5ee', glacier='#eef3fb', glacier_sh='#bfcde8',
        lip='#7d7a5e', lip2='#6a6750', rifel='#3e4a45', rifel2='#2f3a37', rifel_lit='#56625a',
        slope='#8f8a4e', slope2='#7a7743', slope3='#6a6a3c',
        water=['#6f9bd0', '#628fc4', '#5582b6', '#4a76a8'], reflect_rock='#7a6f7a', reflect_snow='#cfdcf0',
        ripple='#a6c4e8', turf='#6f7a3a', turf2='#5e6a32', turf3='#4b5728', foot='#3e4a24',
        boulder='#9aa29a', boulder2='#7d867f', boulder3='#646d68', cotton='#ffffff', cotton_sh='#d9dccb',
        wall='#efe7d6', wall_sh='#c8bfae', timber='#5a3826', timber2='#432818', slate='#6b6f78', slate2='#565a63',
        window='#3e4660', litw=None, train='#c8352c', train2='#992620', rail='#4a4338',
        flag='#d52b1e', person=['#c8483a', '#2d4a7a', '#e9b23f', '#3f6f5a'], skin='#e9b98f',
        wool='#f4efe2', wool_sh='#d3cbb8', black='#25211f', star=None, moon=None, glow=None,
        sign='#f2c230', flower='#f2c230',
    ),
    'night': dict(
        sky=['#0b1130', '#0f1738', '#141f43', '#1a284f', '#21315b', '#283b67'],
        sun=None, cloud='#34446f', cloud_sh='#2b3963', cloud_sh2='#243158',
        far='#2b3a63', far_sh='#24325a', far_snow='#7b8ab8',
        lit='#4f5689', lit2='#474d7f', shade='#262c52', shade2='#212749', top='#3d4173',
        snow='#d9e2f6', snow_sh='#8e9dcc', glacier='#b9c6e8', glacier_sh='#7c8bbd',
        lip='#1f2640', lip2='#1a2038', rifel='#121a2c', rifel2='#0d1422', rifel_lit='#182238',
        slope='#1d2540', slope2='#192038', slope3='#151b31',
        water=['#1e2b55', '#19264d', '#152145', '#121c3d'], reflect_rock='#232b52', reflect_snow='#56669a',
        ripple='#34457a', turf='#18213a', turf2='#141c33', turf3='#11182c', foot='#0c1324',
        boulder='#3c4566', boulder2='#30385a', boulder3='#262d4c', cotton='#b9c2e0', cotton_sh='#8790b4',
        wall='#4b5076', wall_sh='#3a3f63', timber='#211c30', timber2='#191526', slate='#2a3050', slate2='#222842',
        window='#ffcf6e', litw='#ffcf6e', train='#4a2a40', train2='#3a2034', rail='#1c1a2a',
        flag='#6e2a3a', person=['#4b2a3e', '#1d2a48', '#5a5560', '#24364a'], skin='#8f7a8a',
        wool='#8e93b2', wool_sh='#6f7496', black='#0e0d16', star='#fff4d6', moon='#fff1cf', glow='#ffcf6e',
        sign='#6a6040', flower='#4a4a50',
    ),
    'dusk': dict(
        sky=['#3f4f92', '#5f60a3', '#8a6ea8', '#bd84a2', '#e59f92', '#f3bd8c'],
        sun=None, cloud='#f7c6a2', cloud_sh='#cf8f9f', cloud_sh2='#ac7b98',
        far='#9a86ad', far_sh='#7d6fa0', far_snow='#f6d2cf',
        lit='#d9876a', lit2='#c27460', shade='#6a5d90', shade2='#5b5084', top='#a6625e',
        snow='#ffe2d2', snow_sh='#c7a8c9', glacier='#f5d6d2', glacier_sh='#b9a0c4',
        lip='#5d5068', lip2='#4d4460', rifel='#3a334e', rifel2='#2e2942', rifel_lit='#4d4360',
        slope='#7a6066', slope2='#685360', slope3='#584858',
        water=['#cf9fac', '#b08ea9', '#927ea4', '#776d98'], reflect_rock='#8a6a86', reflect_snow='#e9c3c9',
        ripple='#f4c9b5', turf='#5a5560', turf2='#4c4855', turf3='#3f3c4a', foot='#2c2a38',
        boulder='#9e8f9e', boulder2='#827889', boulder3='#6a6276', cotton='#fff0e6', cotton_sh='#d8bcc0',
        wall='#e8cdbf', wall_sh='#b39cab', timber='#4a3036', timber2='#38242b', slate='#5a5470', slate2='#4a4560',
        window='#ffd27a', litw='#ffd27a', train='#c0392f', train2='#8e2a26', rail='#3a3040',
        flag='#d0352a', person=['#b8423a', '#2d3a6a', '#d9b24f', '#3f5a5a'], skin='#e2ad90',
        wool='#f3dcd0', wool_sh='#c9aab0', black='#2a2228', star='#fff4d6', moon=None, glow='#ffd27a',
        sign='#e8b84a', flower='#e8b84a',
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

    lip_y = H * 0.605      # far lake lip / where the ground drops away
    near_y = H * 0.80      # near shore
    # ------------------------------------------------------------- sky
    sky_bands(cv, W, H, P['sky'], lip_y - 120, seed=4)
    if P['star']:
        sr = R(12)
        for _ in range(170 if night else 30):
            x, y = sr.uniform(0, W), sr.uniform(0, H * (0.5 if night else 0.25))
            if x < W * 0.45 and y < H * 0.30 and sr.random() < 0.7:
                continue
            circle(cv, x, y, sr.choice([0.6, 0.8, 1.0, 1.3]) if night else 0.6, P['star'], 0.95 if night else 0.6)
    if P['moon']:
        mx, my = 1110, 90
        circle(cv, mx, my, 46, P['moon'], 0.06)
        circle(cv, mx, my, 34, P['moon'], 0.09)
        circle(cv, mx, my, 22, P['moon'])
        circle(cv, mx + 9, my - 6, 19, mix(P['sky'][0], P['moon'], 0.13))
    if P['sun']:
        circle(cv, 1120, 70, 30, P['sun'], 0.18)
        circle(cv, 1120, 70, 20, P['sun'])

    def cloud(x, y, sc):
        t = [P['cloud'], P['cloud_sh'], P['cloud_sh2']]
        lobes = [(-40, 0, 16), (-20, -10, 20), (4, -16, 24), (28, -8, 19), (46, 0, 14)]
        cv.drawPath(smooth_path([(x - 58 * sc, y + 6 * sc), (x - 50 * sc, y - 4 * sc), (x + 50 * sc, y - 4 * sc),
                                 (x + 62 * sc, y + 6 * sc), (x, y + 9 * sc)]), paint(t[2]))
        for dx, dy, r in lobes:
            circle(cv, x + dx * sc, y + dy * sc + 2 * sc, r * sc, t[1])
        for dx, dy, r in lobes:
            circle(cv, x + dx * sc - 3 * sc, y + dy * sc - 2 * sc, r * sc * 0.82, t[0])
        rect(cv, x - 58 * sc, y + 4 * sc, 120 * sc, 6 * sc, t[2])
    cloud(1000, 190, 0.8)
    cloud(330, 330, 0.5)

    # ------------------------------------------------------------- far range (Ober Gabelhorn, Dent Blanche ridge)
    far = [(560, lip_y), (700, lip_y - 70), (760, lip_y - 92), (800, lip_y - 80), (860, lip_y - 118), (905, lip_y - 150),
           (950, lip_y - 120), (1010, lip_y - 104), (1070, lip_y - 132), (1110, lip_y - 120), (1180, lip_y - 96),
           (1300, lip_y - 84), (1300, lip_y)]
    poly(cv, far, P['far'])
    with Clip(cv, path_of(far)):
        poly(cv, [(905, lip_y - 152), (960, lip_y - 60), (1300, lip_y - 60), (1300, lip_y - 200)], P['far_sh'])
        top_pts = far[1:-2]
        poly(cv, top_pts + [(x, y + 26 + 6 * math.sin(x / 17)) for x, y in top_pts[::-1]], P['far_snow'])
        poly(cv, [(905, lip_y - 152), (940, lip_y - 100), (1300, lip_y - 100), (1300, lip_y - 200)], P['glacier_sh'])

    # ------------------------------------------------------------- the Matterhorn (ridge traced from data)
    d = load_peak('matterhorn')
    rp = ridge_points(d, W, H, 0.56, 0.12, lip_y + 10)
    pts = [(x, min(y, lip_y + 20)) for x, y in rp if -40 < x < W + 40]
    pts = [(-60, pts[0][1])] + pts + [(W + 60, pts[-1][1])]
    mpath = path_of([(pts[0][0], lip_y + 30)] + pts + [(pts[-1][0], lip_y + 30)])
    top = min(pts, key=lambda p: p[1])
    sx, sy = top
    cv.drawPath(mpath, paint(P['lit']))
    with Clip(cv, mpath):
        # stepped strata on the lit east face
        for k, yy in enumerate(range(int(sy + 40), int(lip_y + 30), 26)):
            if k % 2:
                bp = [(x, yy + 5 * math.sin(x / 40 + k) + (x - sx) * 0.12) for x in range(-20, 1340, 12)]
                poly(cv, [(-20, yy + 60)] + bp + [(1340, yy + 200)], P['lit2'], 0.55)
        # darker summit block
        poly(cv, [(sx - 60, sy + 70), (sx - 10, sy - 10), (sx + 70, sy + 60), (sx + 20, sy + 85)], P['top'], 0.6)
        # north face in shade, right of the Hornli ridge (edge from the summit down to the right)
        hr = [(sx + 2, sy - 4), (sx + 12, sy + 60), (sx + 26, sy + 130), (sx + 44, sy + 200), (sx + 72, sy + 270),
              (sx + 110, lip_y + 30)]
        shade_path = path_of(hr + [(1340, lip_y + 30), (1340, sy - 4)])
        cv.drawPath(shade_path, paint(P['shade']))
        with Clip(cv, shade_path):
            for k, yy in enumerate(range(int(sy + 30), int(lip_y + 30), 22)):
                if k % 2:
                    bp = [(x, yy + 4 * math.sin(x / 30 + k) + (x - sx) * 0.18) for x in range(int(sx), 1340, 12)]
                    poly(cv, [(sx, yy + 300)] + bp + [(1340, yy + 400)], P['shade2'], 0.5)
        # left shoulders (Furgg ridge / Theodul): set back with a cooler, lighter stepped tone
        poly(cv, [(-60, sy + 120), (sx - 170, sy + 150), (sx - 150, sy + 200), (sx - 160, sy + 280), (sx - 200, lip_y + 30), (-60, lip_y + 30)], P['far_sh'], 0.55)
        # snow ledges (cycle 5): a few long, thin streaks lying along the strata, 1-2 per band, fewer lower down
        # (80 short dashes read as confetti); plus a calm snow rim along the Hornli ridge on the shaded north face
        lr = R(17)
        for band in range(12):
            y0 = sy + 22 + band * 24
            frac = (y0 - sy) / (lip_y - sy)
            nseg = 2 if frac < 0.35 else 1
            if frac > 0.55 and band % 2:
                continue
            for j in range(nseg):
                spread = (y0 - sy) * 0.95 + 8
                u = lr.uniform(-0.85, 0.75) if nseg == 1 else (lr.uniform(-0.9, -0.25) if j == 0 else lr.uniform(0.0, 0.7))
                x0 = sx + u * spread
                y = y0 + lr.uniform(-3, 3)
                right = x0 > sx + (y - sy) * 0.3
                Lw = lr.uniform(40, 90) * (1 - frac * 0.45)
                th = lr.uniform(2.2, 3.4) * (1 - frac * 0.3)
                ang = 0.12 if not right else 0.18
                top_e = [(x0 + Lw * t, y + Lw * t * ang) for t in [k / 8 for k in range(9)]]
                bot_e = [(x, yy + th * math.sin(math.pi * (k / 8)) ** 0.3) for k, (x, yy) in enumerate(top_e)][::-1]
                c = mix(P['snow_sh'], P['shade'], 0.15) if right else mix(P['snow'], P['shade'], 0.08)
                spoly(cv, top_e + bot_e, c)
        rim = [(sx + 2, sy - 2), (sx + 12, sy + 60), (sx + 26, sy + 130), (sx + 44, sy + 200)]
        rim_in = [(x + 15 * (1 - k / 3) + 4, y + 8) for k, (x, y) in enumerate(rim)]
        cv.drawPath(smooth_path(rim + rim_in[::-1]), paint(mix(P['snow_sh'], P['shade'], 0.3)))
        # summit snow crest
        spoly(cv, [(sx - 14, sy + 12), (sx, sy - 2), (sx + 16, sy + 10), (sx + 30, sy + 34), (sx + 6, sy + 20)], P['snow'])
        # night: Hornli hut light and a headlamp line up the ridge
        if night:
            for k in range(9):
                f = k / 9
                circle(cv, sx + 170 - 140 * f, lip_y - 20 - (lip_y - sy - 140) * f, 0.9, P['glow'])
    # glaciers at the foot (Furgg / Theodul shoulders, left)
    gl = [(sx - 420, lip_y + 4), (sx - 390, lip_y - 20), (sx - 330, lip_y - 30), (sx - 280, lip_y - 24), (sx - 240, lip_y - 34),
          (sx - 180, lip_y - 26), (sx - 120, lip_y - 16), (sx - 70, lip_y + 4)]
    spoly(cv, gl, P['glacier'])
    with Clip(cv, smooth_path(gl)):
        for k in range(2):  # (cycle 5: two faint crevasse arcs only; the dark stone dashes read as pebbles)
            y = lip_y - 20 + k * 9
            curve(cv, [(sx - 400, y), (sx - 260, y - 4), (sx - 90, y + 2)], P['glacier_sh'], 1.2, 0.6)
    gr2 = [(sx + 150, lip_y + 4), (sx + 210, lip_y - 26), (sx + 300, lip_y - 30), (sx + 380, lip_y - 12), (sx + 420, lip_y + 4)]
    spoly(cv, gr2, P['glacier_sh'])
    # Hornli hut / Belvedere speck
    rect(cv, sx + 168, lip_y - 22, 6, 4, P['wall'])
    rect(cv, sx + 167, lip_y - 24, 8, 2, P['slate2'])
    if litw:
        circle(cv, sx + 171, lip_y - 20, 4, P['glow'], 0.25)

    # far lip of the lake
    lp = [(-10, lip_y + 40), (-10, lip_y + 2)] + [(x, lip_y + 2 + 4 * math.sin(x / 70)) for x in range(0, 1300, 30)] + [(1300, lip_y + 2), (1300, lip_y + 40)]
    spoly(cv, lp, P['lip'])
    rect(cv, -10, lip_y + 12, W + 20, 40, P['lip2'])

    # ------------------------------------------------------------- right slope: Gornergrat side with the rack railway
    slope = [(560, lip_y + 30), (700, lip_y + 10), (840, lip_y - 10), (980, lip_y - 40), (1100, lip_y - 80), (1200, lip_y - 112),
             (1300, lip_y - 135), (1300, lip_y + 60)]
    spoly(cv, slope, P['slope'])
    with Clip(cv, smooth_path(slope)):
        for k in range(4):
            off = 18 + k * 18
            poly(cv, [(560, lip_y + 30 + off), (1300, lip_y - 135 + off), (1300, lip_y + 100), (560, lip_y + 100)], [P['slope2'], P['slope3']][k % 2], 0.6)
        # rock outcrops
        orr = R(23)
        for _ in range(14):
            x = orr.uniform(720, 1280)
            y = lip_y - (x - 600) * 0.2 + orr.uniform(5, 40)
            poly(cv, [(x - 6, y + 3), (x - 2, y - 4), (x + 5, y - 3), (x + 8, y + 3)], P['boulder2'])
    # rail line and train
    def rail_y(x):  # laid on the slope, a little below its crest (it floated above the crest on the left)
        return lip_y + 20 - (x - 760) * 0.25
    line(cv, [(760, rail_y(760)), (1300, rail_y(1300))], P['rail'], 2.2)
    for x in range(770, 1300, 9):
        line(cv, [(x, rail_y(x) + 1), (x + 2, rail_y(x) - 2)], P['rail'], 0.8)
    for car in range(2):
        cx = 930 + car * 34
        cy = rail_y(cx)
        ang = math.atan(-0.25)
        cv.save()
        cv.translate(cx, cy)
        cv.rotate(math.degrees(ang))
        rrect(cv, 0, -14, 32, 12, 2, P['train'])
        rect(cv, 0, -6, 32, 3, P['train2'])
        for w in range(4):
            rect(cv, 3 + w * 7, -12, 5, 4, litw or P['wall'])
        rect(cv, 2, -16, 28, 2, P['slate'])
        cv.restore()
    line(cv, [(945, rail_y(945) - 16), (955, rail_y(955) - 22)], P['rail'], 0.8)  # pantograph
    if night:
        circle(cv, 928, rail_y(928) - 6, 7, P['glow'], 0.25)

    # Valais stone-plinth stadel (granary on stone mushrooms) and a chapel on the slope
    def stadel(x, yb, sc):
        for k in (-7, 0, 7):
            rect(cv, x + k * sc - 1.2 * sc, yb - 6 * sc, 2.4 * sc, 6 * sc, P['boulder2'])
            oval(cv, x + k * sc, yb - 6.5 * sc, 3 * sc, 1.2 * sc, P['boulder'])
        rect(cv, x - 10 * sc, yb - 20 * sc, 20 * sc, 13 * sc, P['timber'])
        rect(cv, x + 3 * sc, yb - 20 * sc, 7 * sc, 13 * sc, P['timber2'])
        for k in range(4):
            rect(cv, x - 10 * sc, yb - 18 * sc + k * 3 * sc, 20 * sc, 0.6 * sc, P['timber2'])
        poly(cv, [(x - 13 * sc, yb - 19 * sc), (x, yb - 29 * sc), (x + 13 * sc, yb - 19 * sc)], P['slate'])
        poly(cv, [(x, yb - 29 * sc), (x + 13 * sc, yb - 19 * sc), (x, yb - 19 * sc)], P['slate2'])
        if litw:
            rect(cv, x - 5 * sc, yb - 15 * sc, 2.5 * sc, 3 * sc, litw)

    def chapel(x, yb, sc):
        rect(cv, x - 8 * sc, yb - 14 * sc, 16 * sc, 14 * sc, P['wall'])
        rect(cv, x + 3 * sc, yb - 14 * sc, 5 * sc, 14 * sc, P['wall_sh'])
        poly(cv, [(x - 10 * sc, yb - 13 * sc), (x, yb - 22 * sc), (x + 10 * sc, yb - 13 * sc)], P['slate'])
        rect(cv, x - 3 * sc, yb - 30 * sc, 6 * sc, 12 * sc, P['wall'])
        poly(cv, [(x - 4 * sc, yb - 30 * sc), (x, yb - 38 * sc), (x + 4 * sc, yb - 30 * sc)], P['slate2'])
        line(cv, [(x, yb - 38 * sc), (x, yb - 42 * sc)], P['black'], 0.7 * sc)
        rrect(cv, x - 1.5 * sc, yb - 8 * sc, 3 * sc, 8 * sc, 1.4 * sc, P['timber'])
        if litw:
            rect(cv, x - 6 * sc, yb - 10 * sc, 2 * sc, 3 * sc, litw)

    stadel(1180, rail_y(1180) + 26, 1.2)
    stadel(1080, rail_y(1080) + 34, 1.0)
    chapel(1250, rail_y(1250) - 6, 1.1)
    # Riffelberg hotel on the far lip
    hx, hy = 720, lip_y + 6
    rect(cv, hx, hy - 20, 44, 20, P['wall'])
    rect(cv, hx + 32, hy - 20, 12, 20, P['wall_sh'])
    poly(cv, [(hx - 3, hy - 20), (hx + 6, hy - 28), (hx + 38, hy - 28), (hx + 47, hy - 20)], P['slate'])
    for r_ in range(2):
        for c_ in range(6):
            rect(cv, hx + 3 + c_ * 7, hy - 17 + r_ * 8, 3, 4, litw or P['window'])
    line(cv, [(hx + 20, hy - 28), (hx + 20, hy - 42)], P['black'], 0.8)
    rect(cv, hx + 20.4, hy - 42, 8, 6, P['flag'])
    rect(cv, hx + 23.6, hy - 40.8, 1.6, 3.6, '#ffffff' if not night else P['wool'])
    rect(cv, hx + 22.6, hy - 39.8, 3.6, 1.6, '#ffffff' if not night else P['wool'])

    # ------------------------------------------------------------- Riffelhorn crag (left frame edge)
    rf = [(-10, near_y + 10), (-10, H * 0.34), (40, H * 0.31), (90, H * 0.34), (130, H * 0.40), (170, H * 0.48),
          (215, lip_y - 10), (260, lip_y + 8), (330, lip_y + 20), (380, near_y)]
    poly(cv, rf, P['rifel'])
    with Clip(cv, path_of(rf)):
        rr = R(29)
        for k in range(30):  # (cycle 5: half as many facets, larger, so the crag is not peppered with chips)
            x = rr.uniform(-10, 300)
            y = rr.uniform(H * 0.28, near_y)
            w = rr.uniform(10, 40)
            c = rr.choice([P['rifel_lit'], P['rifel2']])
            if k % 2 == 0:
                w *= 1.6
                poly(cv, [(x, y), (x + w, y + w * 0.4), (x + w * 0.6, y + w * 0.5)], c)
        for _ in range(0):  # (cycle 5: the small snow specks on the crag read as confetti)
            y = rr.uniform(H * 0.3, lip_y)
            spoly(cv, [(x, y), (x + 8, y + 2), (x + 6, y + 4), (x - 1, y + 2)], P['snow_sh'] if not night else P['snow_sh'])

    # ------------------------------------------------------------- the lake (mirror)
    lake_top = lip_y + 24
    for i, c in enumerate(P['water']):
        rect(cv, 0, lake_top + i * (near_y - lake_top) / 4, W, near_y - lake_top + 20, c)
    lake_clip = path_of([(0, lake_top), (W, lake_top), (W, near_y + 6), (0, near_y + 6)])
    with Clip(cv, lake_clip):
        k = 0.36
        refl = [(x, lake_top + (lip_y + 10 - y) * k) for x, y in pts]
        rpath = path_of([(refl[0][0], lake_top - 2)] + refl + [(refl[-1][0], lake_top - 2)])
        cv.drawPath(rpath, paint(P['reflect_rock'], 0.8))
        with Clip(cv, rpath):
            rh = [(x, lake_top + (lip_y + 10 - y) * k) for x, y in hr]
            poly(cv, rh + [(1340, lake_top - 8), (1340, lake_top + (lip_y + 10 - sy) * k + 4)], P['shade2'], 0.6)
            lr = R(17)
            for band in range(12):  # (cycle 5) the same long strata ledges as the face, mirrored and squeezed
                y0 = sy + 22 + band * 24
                frac = (y0 - sy) / (lip_y - sy)
                nseg = 2 if frac < 0.35 else 1
                if frac > 0.55 and band % 2:
                    continue
                for j in range(nseg):
                    spread = (y0 - sy) * 0.95 + 8
                    u = lr.uniform(-0.85, 0.75) if nseg == 1 else (lr.uniform(-0.9, -0.25) if j == 0 else lr.uniform(0.0, 0.7))
                    x0 = sx + u * spread
                    y = y0 + lr.uniform(-3, 3)
                    right = x0 > sx + (y - sy) * 0.3
                    Lw = lr.uniform(40, 90) * (1 - frac * 0.45)
                    th = max(1.2, lr.uniform(2.2, 3.4) * (1 - frac * 0.3) * k)
                    ang = (0.12 if not right else 0.18) * k
                    ry = lake_top + (lip_y + 10 - y) * k
                    spoly(cv, [(x0, ry), (x0 + Lw, ry - Lw * ang), (x0 + Lw, ry - Lw * ang - th), (x0, ry - th)], P['reflect_snow'], 0.85)
            # reflected summit crest
            spoly(cv, [(sx - 14, lake_top + (lip_y + 10 - sy - 12) * k), (sx, lake_top + (lip_y + 10 - sy + 2) * k),
                       (sx + 16, lake_top + (lip_y + 10 - sy - 10) * k), (sx + 30, lake_top + (lip_y + 10 - sy - 34) * k),
                       (sx + 6, lake_top + (lip_y + 10 - sy - 20) * k)], P['reflect_snow'], 0.85)
        # reflected far lip, Riffelhorn and slope (dark masses)
        rect(cv, 0, lake_top, W, 6, P['lip2'], 0.8)
        rfl = [(x, lake_top + (lip_y + 24 - y) * k) for x, y in rf if y < lip_y + 24]
        poly(cv, [(-10, lake_top)] + rfl + [(330, lake_top)], P['rifel2'], 0.85)
        sl = [(x, lake_top + (lip_y + 24 - y) * k) for x, y in slope if y < lip_y + 24]
        poly(cv, [(560, lake_top)] + sl + [(1300, lake_top)], P['slope3'], 0.6)
        # water breaks
        wr = R(5)
        for i in range(48):
            y = lake_top + 4 + i * (near_y - lake_top) / 48
            for _ in range(3):
                x = wr.uniform(-40, W)
                bi = min(3, int((y - lake_top) / ((near_y - lake_top) / 4)))
                rrect(cv, x, y, wr.uniform(30, 160), 1.4, 0.7, P['water'][bi], 0.85)
        for _ in range(90):
            y = wr.uniform(lake_top + 8, near_y)
            t = (y - lake_top) / (near_y - lake_top)
            rrect(cv, wr.uniform(0, W), y, 4 + 14 * t, 1 + t, 0.8, P['ripple'], 0.8)
        # reflected hotel lights at night
        if litw:
            for c_ in range(6):
                rect(cv, hx + 3 + c_ * 7, lake_top + 2, 1.6, 10, litw, 0.6)

    # ------------------------------------------------------------- near shore
    nr = R(61)
    bank = [(-10, H + 10), (-10, near_y + 2)] + [(x, near_y + 2 + 4 * math.sin(x / 90) + nr.uniform(-1, 1)) for x in range(0, 1300, 40)] + [(1300, near_y), (1300, H + 10)]
    spoly(cv, bank, P['turf'])
    rect(cv, -10, near_y + 22, W + 20, H, P['turf2'])
    spoly(cv, [(-10, H + 10), (-10, H - 70)] + [(x, H - 70 + 4 * math.sin(x / 160)) for x in range(0, 1300, 50)] + [(1300, H - 70), (1300, H + 10)], P['turf3'])
    rect(cv, -10, H - 50, W + 20, 60, P['foot'])

    def boulder(x, yb, w, h, seed):
        br = R(seed)
        pts2 = [(x - w / 2, yb), (x - w * 0.48, yb - h * 0.5), (x - w * 0.25, yb - h), (x + w * 0.2, yb - h * 0.95),
                (x + w * 0.5, yb - h * 0.45), (x + w * 0.5, yb)]
        spoly(cv, pts2, P['boulder2'])
        spoly(cv, [(x - w * 0.45, yb - h * 0.4), (x - w * 0.25, yb - h * 0.92), (x + w * 0.15, yb - h * 0.88), (x + w * 0.05, yb - h * 0.45)], P['boulder'])
        poly(cv, [(x + w * 0.2, yb - h * 0.9), (x + w * 0.48, yb - h * 0.42), (x + w * 0.48, yb), (x + w * 0.1, yb)], P['boulder3'], 0.8)
        rect(cv, x - w / 2 - 2, yb - 2, w + 4, 3, P['turf3'])
        del br

    boulder(470, near_y + 14, 70, 34, 1)
    boulder(530, near_y + 18, 34, 18, 2)
    boulder(1030, near_y + 16, 56, 26, 3)
    # cairn with a Swiss flag
    cx0, cy0 = 640, near_y + 16
    for k, (w, h) in enumerate([(22, 7), (18, 6), (14, 6), (10, 5), (7, 4)]):
        y = cy0 - sum(hh for _, hh in [(22, 7), (18, 6), (14, 6), (10, 5), (7, 4)][:k + 1])
        rrect(cv, cx0 - w / 2 + (k % 2) * 1.5, y, w, h, h / 2, P['boulder'] if k % 2 else P['boulder2'])
    line(cv, [(cx0 + 2, cy0 - 28), (cx0 + 2, cy0 - 70)], P['black'], 1.2)
    rect(cv, cx0 + 2.6, cy0 - 70, 20, 14, P['flag'])
    rect(cv, cx0 + 10.6, cy0 - 67, 4, 8, '#ffffff' if not night else P['wool'])
    rect(cv, cx0 + 8.6, cy0 - 65, 8, 4, '#ffffff' if not night else P['wool'])
    # yellow Swiss hiking signpost
    px0 = 760
    rect(cv, px0 - 1.2, near_y - 30, 2.4, 44, P['boulder3'])
    for k, dirn in enumerate([1, -1, 1]):
        yk = near_y - 30 + k * 7
        if dirn > 0:
            poly(cv, [(px0, yk), (px0 + 22, yk), (px0 + 26, yk + 2.8), (px0 + 22, yk + 5.6), (px0, yk + 5.6)], P['sign'])
        else:
            poly(cv, [(px0, yk), (px0 - 22, yk), (px0 - 26, yk + 2.8), (px0 - 22, yk + 5.6), (px0, yk + 5.6)], P['sign'])
        rect(cv, px0 + 3 * dirn - (0 if dirn > 0 else 14), yk + 2.3, 14, 1, P['black'], 0.6)

    def hiker(x, yb, sc, body, pack):
        rect(cv, x - 2 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, P['person'][1])
        rect(cv, x + 0.4 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, P['person'][1])
        poly(cv, [(x - 3.4 * sc, yb - 8 * sc), (x - 2.8 * sc, yb - 18 * sc), (x + 2.8 * sc, yb - 18 * sc), (x + 3.4 * sc, yb - 8 * sc)], body)
        rrect(cv, x - 6 * sc, yb - 18 * sc, 4 * sc, 9 * sc, 1.2 * sc, pack)
        circle(cv, x, yb - 20.5 * sc, 2.5 * sc, P['skin'])
        oval(cv, x, yb - 22.4 * sc, 3.2 * sc, 1.4 * sc, P['person'][1])
        line(cv, [(x + 3 * sc, yb - 12 * sc), (x + 6 * sc, yb)], P['black'], 0.7 * sc)
        if night:
            circle(cv, x + 2 * sc, yb - 21 * sc, 5 * sc, P['glow'], 0.25)
            circle(cv, x + 2 * sc, yb - 21 * sc, 1.2 * sc, P['glow'])
    hiker(822, near_y + 22, 2.6, P['person'][0], P['person'][2])
    hiker(872, near_y + 24, 2.5, P['person'][3], P['person'][0])
    hiker(560, near_y + 22, 2.4, P['person'][2], P['person'][1])

    # Valais Blacknose sheep
    def sheep(x, yb, sc, flip=1):
        for lx in (-5, -2, 3, 6):
            rect(cv, x + lx * sc * flip, yb - 5 * sc, 1.6 * sc, 5 * sc, P['black'])
        spoly(cv, [(x - 8 * sc, yb - 6 * sc), (x - 8 * sc, yb - 12 * sc), (x - 2 * sc, yb - 15 * sc), (x + 6 * sc, yb - 14 * sc),
                   (x + 9 * sc, yb - 9 * sc), (x + 6 * sc, yb - 5 * sc), (x - 4 * sc, yb - 4.5 * sc)], P['wool'])
        spoly(cv, [(x - 7 * sc, yb - 6 * sc), (x - 2 * sc, yb - 9 * sc), (x + 6 * sc, yb - 8 * sc), (x + 6 * sc, yb - 5 * sc), (x - 4 * sc, yb - 4.5 * sc)], P['wool_sh'])
        hx2 = x + 9 * sc * flip
        oval(cv, hx2, yb - 12 * sc, 2.6 * sc, 3.2 * sc, P['black'])
        oval(cv, hx2 - 2.6 * sc * flip, yb - 14 * sc, 2 * sc, 1 * sc, P['black'])
        curve(cv, [(hx2 - 1 * sc, yb - 15 * sc), (hx2 + 1.5 * sc * flip, yb - 17 * sc), (hx2 + 2.5 * sc * flip, yb - 15 * sc)], P['wool_sh'], 1.0 * sc)
    sheep(930, near_y + 30, 2.7)
    sheep(1000, near_y + 38, 2.5, -1)
    sheep(1120, near_y + 32, 2.4)
    sheep(385, near_y + 32, 2.5, -1)
    # marmot on the boulder
    mx0, my0 = 470, near_y + 14 - 33
    oval(cv, mx0, my0 - 6, 4, 6, '#9a7350' if not night else P['boulder3'])
    circle(cv, mx0, my0 - 13, 3, '#9a7350' if not night else P['boulder3'])
    circle(cv, mx0 + 1.2, my0 - 13.5, 0.6, P['black'])

    # cotton grass and alpine flowers
    gr = R(71)
    def cotton(x, yb, sc):
        for k in range(10):
            blade(cv, x + gr.uniform(-6, 6) * sc, yb, gr.uniform(10, 22) * sc, gr.uniform(-6, 6) * sc, 1.5 * sc,
                  gr.choice([P['turf'], P['turf3'], P['slope']]))
        for k in range(gr.randint(3, 6)):
            bx = x + gr.uniform(-7, 7) * sc
            h = gr.uniform(18, 30) * sc
            lean = gr.uniform(-4, 4) * sc
            curve(cv, [(bx, yb), (bx + lean * 0.4, yb - h * 0.6), (bx + lean, yb - h)], P['turf3'], 0.7 * sc)
            circle(cv, bx + lean, yb - h - 2.2 * sc, 3.0 * sc, P['cotton_sh'])
            circle(cv, bx + lean - 0.8 * sc, yb - h - 3.0 * sc, 2.3 * sc, P['cotton'])
    for x in list(range(20, 420, 36)) + list(range(560, 640, 40)) + list(range(1060, 1280, 34)):
        cotton(x + gr.uniform(-8, 8), near_y + 20 + gr.uniform(0, 14), gr.uniform(1.0, 1.4))
    for _ in range(80):
        x = gr.uniform(0, W)
        y = gr.uniform(near_y + 14, H - 74)
        circle(cv, x, y, gr.uniform(1.0, 1.8), P['flower'] if gr.random() < 0.7 else P['cotton'])
    # edelweiss stars and blue gentian bells scattered in the near turf
    for _ in range(14):
        x = gr.uniform(20, W - 20)
        y = gr.uniform(near_y + 34, H - 78)
        for j in range(7):
            a = j / 7 * math.tau
            spoly(cv, [(x, y), (x + math.cos(a - 0.25) * 2.4, y + math.sin(a - 0.25) * 2.4), (x + math.cos(a) * 4.4, y + math.sin(a) * 4.4),
                       (x + math.cos(a + 0.25) * 2.4, y + math.sin(a + 0.25) * 2.4)], P['cotton_sh'] if night else '#f1efe6')
        circle(cv, x, y, 1.3, P['flower'])
    for _ in range(16):
        x = gr.uniform(20, W - 20)
        y = gr.uniform(near_y + 34, H - 78)
        line(cv, [(x, y + 5), (x, y)], P['turf3'], 0.8)
        spoly(cv, [(x - 2.4, y + 1), (x - 2, y - 4), (x, y - 5), (x + 2, y - 4), (x + 2.4, y + 1)], '#2f5fb8' if not night else '#2a3768')

    # Arolla pine at the right edge (the last trees below the lake), crown in stepped tiers
    tx, ty = 1235, near_y + 24
    rect(cv, tx - 3, ty - 120, 6, 120, P['timber'])
    tiers = [(ty - 30, 46), (ty - 58, 42), (ty - 84, 36), (ty - 108, 30), (ty - 130, 22), (ty - 148, 14)]
    for y, w in tiers:
        spoly(cv, [(tx - w, y), (tx - w * 0.6, y - 16), (tx, y - 22), (tx + w * 0.6, y - 16), (tx + w, y), (tx, y + 4)], P['turf3'] if not night else P['rifel2'])
        spoly(cv, [(tx - w * 0.9, y - 4), (tx - w * 0.5, y - 17), (tx, y - 21), (tx - w * 0.1, y - 8)], P['turf2'] if not night else P['rifel'])

    save(surf, out)
    return time.time() - t0


if __name__ == '__main__':
    mode, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(f'{mode} {out} {render(mode, out, w, h):.2f}s')
