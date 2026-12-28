"""Gouache storybook Fuji from Lake Kawaguchi (north shore view).
Usage: python fuji.py <time: noon|night|dusk> <out.png> <width> <height>"""
import math
import sys
import time

from gouache import sky_bands
from gouache import (Clip, R, blade, circle, curve, line, load_peak, mix, oval, path_of, poly, rect,
                     ridge_points, rrect, save, smooth_path, spoly, surface)

PAL = {
    'noon': dict(
        sky=['#3f7fcf', '#4f8ed6', '#619cdc', '#76abe1', '#8dbbe6', '#a5cbea'],
        sun='#fff6dc', cloud='#ffffff', cloud_sh='#c9dbef', cloud_sh2='#aac3e2',
        far='#93b1d6', far_sh='#83a1c9',
        m_hi='#8c8fbf', m_mid='#6f7fae', m_lo='#56688f', m_forest='#3f5a63', m_forest2='#4b6a68',
        m_shade='#1e2650', m_shade_a=0.22,
        snow='#ffffff', snow_sh='#d3dcf0', snow_sh2='#b6c3e4', rib='#c3cde9',
        shore_tree=['#3e6a4c', '#4f7d55', '#5e8f5e', '#2f5845'], autumn=['#d9692e', '#e8a33a', '#c0452c'],
        wall='#f2ecdf', wall_sh='#c9c3c0', roof_red='#b8453a', roof_red2='#8f3431', roof_gray='#5d6b86',
        roof_gray2='#46526d', roof_teal='#4f8a87', window='#5b6884', lit=None,
        water=['#7fa9d6', '#6f99c9', '#5f8aba', '#527cab', '#47709e'], reflect='#6d7fae', reflect_snow='#b9cbe8',
        ripple='#a9c6e8', ripple2='#3f6592',
        bank='#5d7a3c', bank2='#4c6a33', bank3='#3c5629', foot='#33492a',
        pampas='#efe2c0', pampas_sh='#cdbb92', grass='#7f9a4a', grass2='#94ac58',
        lily='#d8322b', lily2='#a8201f', maple=['#e8622c', '#f08a3a', '#c4432a', '#9e3324'],
        trunk='#4a3326', skin='#e9b98f', person=['#2d4a7a', '#c8483a', '#e9c64f', '#3f6f5a', '#f4f0e6'],
        boat='#8a5a3a', boat2='#6b432b', stone='#a6a397', stone_sh='#7f7d73', torii='#d4472f', torii_sh='#9b2f22',
        wood='#7b5b43', star=None, moon=None, glow=None,
    ),
    'night': dict(
        sky=['#0c1230', '#101838', '#152043', '#1b294f', '#22325b', '#2a3d67'],
        sun=None, cloud='#3a4a78', cloud_sh='#2e3c66', cloud_sh2='#26335a',
        far='#2a3a64', far_sh='#24335a',
        m_hi='#3d4776', m_mid='#323d68', m_lo='#2a345c', m_forest='#1b2645', m_forest2='#1f2b4c',
        m_shade='#05081c', m_shade_a=0.18,
        snow='#dfe6f7', snow_sh='#a9b6dc', snow_sh2='#8c9bcb', rib='#9fadd6',
        shore_tree=['#15203b', '#1a2643', '#1e2b4a', '#111a33'], autumn=['#3a2a3e', '#3b2f45', '#33243a'],
        wall='#4d5278', wall_sh='#3a3f63', roof_red='#4c2e44', roof_red2='#3b2436', roof_gray='#262e52',
        roof_gray2='#1e2546', roof_teal='#25395a', window='#ffcf6e', lit='#ffcf6e',
        water=['#22305a', '#1c2950', '#172347', '#131e3f', '#0f1937'], reflect='#2b3766', reflect_snow='#5e6c9e',
        ripple='#3a4b80', ripple2='#0d1531',
        bank='#17243a', bank2='#132033', bank3='#0f1a2b', foot='#0c1524',
        pampas='#8e94b5', pampas_sh='#6b7196', grass='#22304a', grass2='#2b3a56',
        lily='#7a2a45', lily2='#5a1f38', maple=['#5c2a3c', '#6e3444', '#4a2233', '#3a1b2b'],
        trunk='#1a1526', skin='#8f7a8a', person=['#1d2a48', '#4b2a3e', '#5a5560', '#24364a', '#6a6f8a'],
        boat='#3a2e3e', boat2='#2a2233', stone='#4a5070', stone_sh='#363b58', torii='#6b2d3e', torii_sh='#4a2030',
        wood='#2e2a3e', star='#fff4d6', moon='#fff1cf', glow='#ffcf6e',
    ),
    'dusk': dict(
        sky=['#4a5a9a', '#6d68a6', '#9a74a8', '#c98a9e', '#e8a48f', '#f4c08a'],
        sun=None, cloud='#f6c3a0', cloud_sh='#c98b9c', cloud_sh2='#a97796',
        far='#8a7fa8', far_sh='#7a6f9c',
        m_hi='#8f6f9e', m_mid='#6f5e93', m_lo='#56507f', m_forest='#3c3e62', m_forest2='#44466a',
        m_shade='#1d1640', m_shade_a=0.25,
        snow='#ffe4d6', snow_sh='#d9b1c6', snow_sh2='#b996b8', rib='#e9c3cb',
        shore_tree=['#3b3f5e', '#454866', '#504f6c', '#30344f'], autumn=['#a8493e', '#b8663f', '#8e3a3a'],
        wall='#e7cbbd', wall_sh='#b49aa6', roof_red='#8e3b42', roof_red2='#6d2c38', roof_gray='#4d4a72',
        roof_gray2='#3c3a60', roof_teal='#4b5a7a', window='#ffd27a', lit='#ffd27a',
        water=['#d7a0a3', '#b88ea6', '#987ea4', '#7c6c98', '#655d8a'], reflect='#8a6f9a', reflect_snow='#e2bdc8',
        ripple='#f2c6b0', ripple2='#5a5080',
        bank='#4a4a52', bank2='#3d3d48', bank3='#30323e', foot='#272a36',
        pampas='#f6d3b0', pampas_sh='#c9a094', grass='#5c5a5a', grass2='#6e6a62',
        lily='#d0392f', lily2='#9c2727', maple=['#d9562f', '#e9803a', '#b53f2c', '#8a2f27'],
        trunk='#3a2a2e', skin='#e2ad90', person=['#2d3a6a', '#b8423a', '#d9b24f', '#3f5a5a', '#efe2d6'],
        boat='#7a4f3e', boat2='#5d3a30', stone='#9a8c95', stone_sh='#73687a', torii='#d0402f', torii_sh='#922c25',
        wood='#5e4541', star='#fff4d6', moon=None, glow='#ffd27a',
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
    lit = P['lit']
    rng = R(7)

    lake_y = H * 0.665
    near_y = H * 0.872   # near bank top
    # ------------------------------------------------------------------ sky (stepped bands)
    sky_bands(cv, W, H, P['sky'], lake_y - 60, seed=2)
    if mode == 'dusk':
        circle(cv, 1135, lake_y - 40, 0, P['sky'][-1])
    # stars + moon
    if P['star']:
        sr = R(11)
        nst = 170 if night else 40
        for _ in range(nst):
            x, y = sr.uniform(0, W), sr.uniform(0, H * (0.55 if night else 0.3))
            if x < W * 0.45 and y < H * 0.30 and sr.random() < 0.7:
                continue
            r = sr.choice([0.6, 0.7, 0.8, 1.0, 1.3]) if night else sr.choice([0.5, 0.7])
            circle(cv, x, y, r, P['star'], 0.95 if night else 0.6)
        if night:
            for (x, y) in [(1010, 70), (560, 150), (1180, 210), (880, 40)]:
                for k in range(2):
                    line(cv, [(x - 4, y), (x + 4, y)] if k == 0 else [(x, y - 4), (x, y + 4)], P['star'], 0.8)
    if P['moon']:
        mx, my = 1085, 95
        circle(cv, mx, my, 46, P['moon'], 0.06)
        circle(cv, mx, my, 34, P['moon'], 0.09)
        circle(cv, mx, my, 22, P['moon'])
        circle(cv, mx + 9, my - 6, 19, mix(P['sky'][0], P['moon'], 0.13))
    if P['sun']:
        circle(cv, 1100, 72, 30, P['sun'], 0.18)
        circle(cv, 1100, 72, 20, P['sun'])

    def cloud(x, y, sc, tones):
        lobes = [(-40, 0, 16), (-20, -10, 20), (4, -16, 24), (28, -8, 19), (46, 0, 14)]
        base = [(x - 56 * sc, y + 8 * sc), (x + 60 * sc, y + 8 * sc)]
        p = smooth_path([(x - 58 * sc, y + 6 * sc), (x - 50 * sc, y - 4 * sc), (x + 50 * sc, y - 4 * sc),
                         (x + 62 * sc, y + 6 * sc), (x, y + 9 * sc)])
        cv.drawPath(p, __import__('gouache').paint(tones[2]))
        for dx, dy, r in lobes:
            circle(cv, x + dx * sc, y + dy * sc + 2 * sc, r * sc, tones[1])
        for dx, dy, r in lobes:
            circle(cv, x + dx * sc - 3 * sc, y + dy * sc - 2 * sc, r * sc * 0.82, tones[0])
        rect(cv, x - 58 * sc, y + 4 * sc, 120 * sc, 6 * sc, tones[2])
        del base

    ct = [P['cloud'], P['cloud_sh'], P['cloud_sh2']]
    cloud(930, 120, 1.15, ct)
    cloud(1175, 235, 0.7, ct)
    cloud(260, 300, 0.55, ct)

    # ------------------------------------------------------------------ far hills (Misaka range, Tenjo-yama)
    d = load_peak('fuji')
    rp = ridge_points(d, W, H, 0.585, 0.255, lake_y, kx=0.92)
    left_hill = [(-10, lake_y), (-10, lake_y - 92), (60, lake_y - 104), (140, lake_y - 98), (215, lake_y - 78),
                 (300, lake_y - 58), (360, lake_y - 40), (420, lake_y)]
    spoly(cv, left_hill, P['far'])
    right_hill = [(820, lake_y), (980, lake_y - 40), (1080, lake_y - 62), (1170, lake_y - 74), (1240, lake_y - 70),
                  (1300, lake_y - 82), (1300, lake_y)]
    spoly(cv, right_hill, P['far_sh'])

    # ------------------------------------------------------------------ Fuji
    pts = [(x, min(y, lake_y)) for x, y in rp if -40 < x < W + 40]
    pts = [(-60, pts[0][1])] + pts + [(W + 60, pts[-1][1])]
    mpath = path_of([(pts[0][0], lake_y + 5)] + pts + [(pts[-1][0], lake_y + 5)])
    sx, sy = 0.585 * W, min(p[1] for p in pts)
    cv.drawPath(mpath, __import__('gouache').paint(P['m_lo']))
    with Clip(cv, mpath):
        # altitude bands, gently curved (stepped tones)
        def band(y0, c, amp=6, ph=0.0):
            bp = [(x, y0 + amp * math.sin(x / 70 + ph) + 0.00009 * (x - sx) ** 2 * 1.0) for x in range(-20, 1320, 20)]
            spoly(cv, [(-20, -10), (1320, -10)] + bp[::-1][::-1][::1][::-1][::-1] + [(1320, -10)], c)
        def terminator(a, b, c, y_end, side):
            out = []
            y = sy - 6
            while y <= y_end:
                dd = max(0.0, y - sy)
                # the terminator follows spurs: a gentle wave that grows away from the summit (not a ruled diagonal)
                out.append((sx + side * (a + b * dd + c * dd * dd + min(9.0, dd * 0.07) * math.sin(dd / 19)), y))
                y += 4
            return out

        # simpler explicit bands, with rounded stepped tongues (gouache value steps)
        # (cycle 5: the separate upper lavender band peeked under the cap as a thin stripe; the cap now sits
        # straight on the upper flank tone, one broad value step above the lower slopes)
        for y0, c, amp, ph, tg in [(sy + 175, P['m_mid'], 5, 0.4, [(-260, 16, 20), (-170, 22, 14), (-60, 18, 16), (70, 24, 14), (190, 18, 18), (300, 14, 22)])]:
            bp = []
            for x in range(-20, 1340, 6):
                y = y0 + amp * math.sin(x / 55 + ph) + 0.00012 * (x - sx) ** 2
                for tx, dep, wd in tg:
                    y += dep * 0.85 * math.exp(-((x - sx - tx) / (wd * 1.35)) ** 2)
                bp.append((x, y))
            cv.drawPath(path_of([(-20, -20)] + bp + [(1340, -20)]), __import__('gouache').paint(c))
        # snow cap with rounded tongues (no spikes)
        sl = sy + 112
        tongues = [(-200, 14, 26), (-150, 24, 16), (-104, 16, 14), (-66, 30, 13), (-20, 20, 16), (14, 36, 12),
                   (52, 22, 15), (92, 32, 13), (138, 18, 18), (190, 14, 24)]
        se = []
        for x in range(-40, 1330, 6):
            dx = x - sx
            y = sl + 0.00016 * dx * dx
            for tx, dep, wd in tongues:
                y += dep * 0.85 * math.exp(-((dx - tx) / (wd * 1.35)) ** 2)  # broad, shallow tongues (narrow ones read as drips)
            se.append((x, y))
        snow_path = smooth_path([(-40, -20)] + se + [(1330, -20)])
        cv.drawPath(snow_path, __import__('gouache').paint(P['snow']))
        with Clip(cv, snow_path):
            # ribs: long tapered gullies from the crater rim
            ribs = [(-140, 0.8, 50), (-84, 1.0, 34), (-40, 0.7, 60), (30, 0.8, 44), (74, 1.0, 30), (120, 0.8, 52)]
            for tx, wf, st in ribs:
                x0 = sx + tx * 0.25
                x1 = sx + tx * 1.0
                y0 = sy + st
                y1 = sl + 70
                spoly(cv, [(x0, y0), (x1 + 3 * wf, y1), (x1 - 3 * wf, y1)], P['rib'])
            # shade side (light from the left at noon/dusk; moon from the right at night)
            if night:
                poly(cv, terminator(2, 0.2, 0.0005, sl + 140, -1) + [(-30, sl + 140), (-30, sy - 6)], P['snow_sh'])
                poly(cv, terminator(70, 0.25, 0.0005, sl + 140, -1) + [(-30, sl + 140), (-30, sy - 6)], P['snow_sh2'])
            else:
                poly(cv, terminator(4, 0.2, 0.0005, sl + 140, 1) + [(1330, sl + 140), (1330, sy - 6)], P['snow_sh'])
                # (cycle 5: the second shade step starts at the skyline, not mid-cap, so it meets the rim without a notch)
                poly(cv, terminator(70, 0.25, 0.0005, sl + 140, 1) + [(1330, sl + 140), (1330, sy - 6)], P['snow_sh2'])
            # crater rim notch highlight
            rect(cv, sx - 60, sy - 6, 120, 5, P['snow'])
        # lava-ridge streaks on the lower slopes (stepped light/dark wedges radiating from the summit)
        lr = R(9)
        cv.save()
        cv.clipPath(snow_path, __import__('skia').ClipOp.kDifference, True)
        for k in range(0):
            ang = lr.uniform(-1.2, 1.2)
            r0 = lr.uniform(130, 190)
            r1 = r0 + lr.uniform(25, 70)
            x0, y0 = sx + math.sin(ang) * r0 * 1.9, sy + math.cos(ang) * r0 * 0.9
            x1, y1 = sx + math.sin(ang) * r1 * 1.9, sy + math.cos(ang) * r1 * 0.9
            w = lr.uniform(1.5, 3.5)
            c = P['m_hi'] if lr.random() < 0.5 else P['m_lo']
            spoly(cv, [(x0, y0), (x1 - w, y1), (x1 + w * 0.6, y1 + 2), (x1 + w, y1)], c, 0.4)
        cv.restore()
        # whole-body shade (curved terminator following the far shoulder)
        if night:
            poly(cv, terminator(2, 0.25, 0.0022, lake_y + 10, -1) + [(-60, lake_y + 10), (-60, sy - 6)], P['m_shade'], P['m_shade_a'])
        else:
            poly(cv, terminator(4, 0.25, 0.0022, lake_y + 10, 1) + [(1340, lake_y + 10), (1340, sy - 6)], P['m_shade'], P['m_shade_a'])
        # forest skirt (Aokigahara / Fuji-yoshida forest), rounded crowns on its top edge
        fr = R(3)
        fy = lake_y - 52
        crowns = []
        x = -20
        while x < 1320:
            yy = fy + 10 * math.sin(x / 140) + 0.00004 * (x - sx) ** 2 * -1
            crowns.append((x, yy - fr.uniform(2, 9)))
            x += fr.uniform(7, 13)
        spoly(cv, [(-20, lake_y + 10)] + crowns + [(1320, lake_y + 10)], P['m_forest2'])
        crowns2 = [(x, y + 16 + 4 * math.sin(x / 30)) for x, y in crowns]
        spoly(cv, [(-20, lake_y + 10)] + crowns2 + [(1320, lake_y + 10)], P['m_forest'])
        # Yoshida trail huts: tiny lit dots at night
        if night:
            for (fx, fy2) in [(-38, 150), (-30, 168), (-22, 186), (-12, 205)]:
                circle(cv, sx + fx, sy + fy2, 1.0, P['glow'])

    # ------------------------------------------------------------------ lake (stepped bands)
    wb = [lake_y, lake_y + 0.045 * H, lake_y + 0.09 * H, lake_y + 0.14 * H, lake_y + 0.18 * H]
    for i, c in enumerate(P['water']):
        rect(cv, 0, wb[i], W, H - wb[i], c)
    water_clip = path_of([(0, lake_y), (W, lake_y), (W, near_y + 20), (0, near_y + 20)])
    # partial reflection of Fuji
    with Clip(cv, water_clip):
        refl = [(x, lake_y + (lake_y - y) * 0.62) for x, y in pts]
        rpath = path_of([(refl[0][0], lake_y - 2)] + refl + [(refl[-1][0], lake_y - 2)])
        cv.save()
        cv.clipPath(path_of([(0, lake_y), (W, lake_y), (W, near_y), (0, near_y)]),
                    __import__('skia').ClipOp.kIntersect, True)
        cv.drawPath(rpath, __import__('gouache').paint(P['reflect'], 0.75))
        with Clip(cv, rpath):
            rsn = [(x, lake_y + (lake_y - y) * 0.62) for x, y in se]
            cv.drawPath(smooth_path([(-40, H + 40)] + rsn + [(1330, H + 40)]), __import__('gouache').paint(P['reflect_snow'], 0.7))
        cv.restore()
        # horizontal water breaks over the reflection (stepped, crisp)
        wr = R(5)
        for k in range(52):
            y = lake_y + 6 + k * 3.4 + wr.uniform(-1, 1)
            for _ in range(3):
                x = wr.uniform(sx - 330, sx + 330)
                L = wr.uniform(30, 140)
                band_i = 0 if y < wb[1] else 1 if y < wb[2] else 2 if y < wb[3] else 3
                rrect(cv, x, y, L, 1.6, 1, P['water'][band_i], 0.9)
    # shoreline: forested strip, town, pagoda hill
    sr = R(21)
    shore = [(-10, lake_y + 2)]
    x = -10
    tops = []
    while x < W + 20:
        h = 8 + 5 * math.sin(x / 130) + sr.uniform(0, 4)
        tops.append((x, lake_y - h))
        x += sr.uniform(6, 11)
    spoly(cv, [(-10, lake_y + 3)] + tops + [(W + 20, lake_y + 3)], P['shore_tree'][3])
    for (x, y) in tops[::2]:
        c = sr.choice(P['shore_tree'][:3]) if sr.random() > 0.22 else sr.choice(P['autumn'])
        r = sr.uniform(4, 7)
        circle(cv, x, y + r * 0.6, r, c)
        circle(cv, x - r * 0.3, y + r * 0.35, r * 0.55, mix(c, '#ffffff', 0.12) if not night else c)
    # embankment line
    rect(cv, 0, lake_y + 1, W, 2.2, P['stone'] if not night else P['wall_sh'])

    def house(x, yb, w, h, roof, wall=None, windows=2, floors=1):
        wall = wall or P['wall']
        rc, rc2 = {'red': (P['roof_red'], P['roof_red2']), 'gray': (P['roof_gray'], P['roof_gray2']),
                   'teal': (P['roof_teal'], P['roof_gray2'])}[roof[1]]
        rect(cv, x, yb - h, w, h, wall)
        rect(cv, x + w * 0.72, yb - h, w * 0.28, h, P['wall_sh'])
        # windows
        for f in range(floors):
            wy = yb - h + 2 + f * (h - 2) / floors
            for i in range(windows):
                wx = x + (i + 0.6) * w / (windows + 0.4)
                c = lit if (lit and sr.random() < 0.75) else P['window']
                rect(cv, wx - 0.9, wy + 1, 1.8, max(1.4, (h - 2) / floors * 0.45), c)
        ov = max(1.2, w * 0.12)
        rh = h * 0.6 if roof[0] != 'flat' else 2
        if roof[0] == 'gable':
            poly(cv, [(x - ov, yb - h), (x + w / 2, yb - h - rh), (x + w + ov, yb - h)], rc)
            poly(cv, [(x + w / 2, yb - h - rh), (x + w + ov, yb - h), (x + w / 2, yb - h)], rc2)
        elif roof[0] == 'hip':
            poly(cv, [(x - ov, yb - h), (x + w * 0.3, yb - h - rh), (x + w * 0.7, yb - h - rh), (x + w + ov, yb - h)], rc)
            poly(cv, [(x + w * 0.7, yb - h - rh), (x + w + ov, yb - h), (x + w * 0.7, yb - h)], rc2)
        elif roof[0] == 'irimoya':  # hip-and-gable, curved eaves
            poly(cv, [(x - ov * 1.4, yb - h + 0.6), (x + w * 0.18, yb - h - rh * 0.55), (x + w * 0.26, yb - h - rh),
                      (x + w * 0.74, yb - h - rh), (x + w * 0.82, yb - h - rh * 0.55), (x + w + ov * 1.4, yb - h + 0.6)], rc)
            rect(cv, x + w * 0.22, yb - h - rh - 0.8, w * 0.56, 1.2, rc2)
        else:
            rect(cv, x - 0.6, yb - h - 1.6, w + 1.2, 1.8, rc2)
        return x, yb - h

    def pagoda(x, yb, sc):
        rect(cv, x - 5 * sc, yb - 4 * sc, 10 * sc, 4 * sc, P['stone'])
        y = yb - 4 * sc
        for i in range(5):
            ww = (12 - i * 1.5) * sc
            hh = 4.2 * sc
            rect(cv, x - ww * 0.32, y - hh, ww * 0.64, hh, P['torii_sh'] if i % 2 else P['torii'])
            poly(cv, [(x - ww * 0.75, y - hh + 0.6 * sc), (x - ww * 0.5, y - hh - 1.4 * sc), (x + ww * 0.5, y - hh - 1.4 * sc),
                      (x + ww * 0.75, y - hh + 0.6 * sc)], P['roof_gray2'])
            y -= hh + 1.4 * sc
        line(cv, [(x, y), (x, y - 8 * sc)], P['roof_gray2'], 0.9 * sc)
        for k in range(4):
            circle(cv, x, y - 1.5 * sc - k * 1.6 * sc, 0.8 * sc, P['roof_gray2'])

    # pagoda on the left wooded hill (Chureito-style), with its hillside of maples
    hill = [(190, lake_y + 2), (220, lake_y - 30), (270, lake_y - 44), (320, lake_y - 38), (365, lake_y - 14), (390, lake_y + 2)]
    spoly(cv, hill, P['shore_tree'][0])
    hr = R(31)
    for _ in range(26):
        x = hr.uniform(215, 370)
        top = lake_y - 40 + abs(x - 280) * 0.35
        y = hr.uniform(top, lake_y - 4)
        c = hr.choice(P['autumn'] + P['shore_tree'][:2])
        circle(cv, x, y, hr.uniform(3.5, 6), c)
    pagoda(278, lake_y - 36, 1.15)

    # town clusters along the far shore (Kawaguchiko onsen town)
    tr = R(41)
    # clusters at several depths: each sits on a low wooded rise behind the shore, two staggered rows of
    # houses with trees between them and a pale lane winding down to the water (not one even row)
    clusters = [(400, 7, 14), (560, 5, 0), (700, 9, 20), (845, 6, 4), (990, 8, 16), (1120, 5, 0), (1200, 4, 9)]
    reflections = []
    for cx, n, depth in sorted(clusters, key=lambda c: -c[2]):
        yb0 = lake_y + 0.5 - depth
        span = n * 12
        rise = [(cx - 26, lake_y + 1), (cx - 14, yb0 - 6), (cx + span * 0.3, yb0 - 13 - tr.uniform(0, 5)),
                (cx + span * 0.75, yb0 - 10), (cx + span + 18, yb0 - 3), (cx + span + 34, lake_y + 1)]
        if depth:
            spoly(cv, rise, P['shore_tree'][1])
            for _ in range(int(span / 7)):
                xx = tr.uniform(cx - 16, cx + span + 24)
                circle(cv, xx, tr.uniform(yb0 - 10, yb0 + 2), tr.uniform(3.5, 5.5),
                       tr.choice(P['shore_tree'][:3] + P['autumn'][:1]))
            curve(cv, [(cx + span * 0.5, yb0 + 1), (cx + span * 0.62, yb0 + depth * 0.5), (cx + span * 0.45, lake_y)],
                  P['stone'] if not night else P['wall_sh'], 1.4)
        x = cx
        for i in range(n):
            back = (i % 3 == 1)
            kind = tr.random()
            if kind < 0.12 and not back:
                w, h, roof, fl = 24, 16, ('flat', 'gray'), 3   # ryokan / hotel block
            elif kind < 0.5:
                w, h, roof, fl = tr.uniform(9, 13), tr.uniform(6, 8), ('gable', tr.choice(['red', 'gray', 'teal'])), 1
            elif kind < 0.8:
                w, h, roof, fl = tr.uniform(11, 15), tr.uniform(6, 8), ('irimoya', tr.choice(['gray', 'red'])), 1
            else:
                w, h, roof, fl = tr.uniform(10, 13), tr.uniform(9, 11), ('hip', tr.choice(['red', 'teal', 'gray'])), 2
            if back:
                w, h = w * 0.85, h * 0.85
            yb = yb0 - (6 if back else 0)
            house(x, yb, w, h, roof, windows=max(2, int(w / 5)), floors=fl)
            if depth == 0 and not back:
                reflections.append((x, w, h))
            x += (w * 0.55 if back else w) + tr.uniform(1.5, 6)
            if tr.random() < 0.35:
                circle(cv, x + 3, yb - 5, 4.5, tr.choice(P['shore_tree'][:3] + P['autumn'][:1]))
                x += 6
        # a tree at the end of the cluster
        circle(cv, x + 4, yb0 - 6, 5.5, tr.choice(P['shore_tree'][:3] + P['autumn'][:1]))
        rect(cv, x + 3.4, yb0 - 3, 1.2, 3.5, P['trunk'])
    # the shore strip runs in front of the deeper clusters
    for k in range(0, int(W) + 20, 9):
        if any(d == 0 and c - 8 < k < c + nn * 15 for c, nn, d in clusters):
            continue
        if R(k).random() < 0.5:
            circle(cv, k, lake_y - 2, R(k + 1).uniform(2.5, 4), P['shore_tree'][R(k + 2).randint(0, 2)])
    rect(cv, 0, lake_y + 1, W, 2.2, P['stone'] if not night else P['wall_sh'])
    # house reflections (dim, broken)
    for x, w, h in reflections:
        rect(cv, x, lake_y + 3.5, w, h * 0.55, P['reflect'], 0.5)
        if lit:
            for k in range(2):
                if sr.random() < 0.6:
                    rect(cv, x + w * (0.3 + 0.35 * k), lake_y + 4 + sr.uniform(0, 5), 1.6, sr.uniform(4, 12), lit, 0.75)

    # torii gate standing in the shallows
    def torii(x, yb, sc):
        c1, c2 = P['torii'], P['torii_sh']
        rect(cv, x - 9 * sc, yb - 22 * sc, 2.2 * sc, 22 * sc, c1)
        rect(cv, x + 6.8 * sc, yb - 22 * sc, 2.2 * sc, 22 * sc, c1)
        rect(cv, x + 8 * sc, yb - 22 * sc, 1.0 * sc, 22 * sc, c2)
        rect(cv, x - 11 * sc, yb - 18 * sc, 22 * sc, 1.8 * sc, c1)
        p = smooth_path([(x - 14 * sc, yb - 24.5 * sc), (x, yb - 23.2 * sc), (x + 14 * sc, yb - 24.5 * sc),
                         (x + 14 * sc, yb - 22.6 * sc), (x, yb - 21.6 * sc), (x - 14 * sc, yb - 22.6 * sc)])
        cv.drawPath(p, __import__('gouache').paint(c1))
        rect(cv, x - 13 * sc, yb - 25.6 * sc, 26 * sc, 1.1 * sc, P['roof_gray2'])
        rect(cv, x - 0.8 * sc, yb - 21 * sc, 1.6 * sc, 3 * sc, c1)
        # reflection
        rect(cv, x - 9 * sc, yb, 2.2 * sc, 12 * sc, c1, 0.45)
        rect(cv, x + 6.8 * sc, yb, 2.2 * sc, 12 * sc, c1, 0.45)
        rect(cv, x - 11 * sc, yb + 16 * sc, 22 * sc, 1.6 * sc, c1, 0.35)
    torii(470, lake_y + 22, 1.0)

    # ------------------------------------------------------------------ boats and life on the water
    def ripples(seed, y0, y1, n, c, a=0.9):
        rr = R(seed)
        for _ in range(n):
            y = rr.uniform(y0, y1)
            tdepth = (y - lake_y) / (near_y - lake_y)
            x = rr.uniform(0, W)
            if abs(x - sx) < 280 and y < lake_y + 0.16 * H and rr.random() < 0.7:
                continue
            L = 4 + 18 * tdepth * rr.uniform(0.5, 1.2)
            rrect(cv, x, y, L, 1.0 + 1.2 * tdepth, 1, c, a)
    ripples(51, lake_y + 6, near_y + 4, 260, P['ripple'], 0.8)
    ripples(52, lake_y + 40, near_y + 4, 120, P['ripple2'], 0.6)

    def rowboat(x, y, sc, flip=1, lantern=False):
        hull = [(x - 16 * sc, y - 3 * sc), (x + 16 * sc, y - 4 * sc), (x + 12 * sc, y + 2 * sc), (x - 12 * sc, y + 2.5 * sc)]
        poly(cv, hull, P['boat'])
        poly(cv, [(x - 14 * sc, y), (x + 13.5 * sc, y - 0.6 * sc), (x + 12 * sc, y + 2 * sc), (x - 12 * sc, y + 2.5 * sc)], P['boat2'])
        rect(cv, x - 15 * sc, y - 4.2 * sc, 30 * sc, 1.1 * sc, P['wood'])
        # rower
        px = x - 2 * sc * flip
        poly(cv, [(px - 3 * sc, y - 4 * sc), (px - 2.4 * sc, y - 12 * sc), (px + 2.4 * sc, y - 12 * sc), (px + 3 * sc, y - 4 * sc)], P['person'][1])
        circle(cv, px, y - 14.5 * sc, 2.4 * sc, P['skin'])
        poly(cv, [(px - 4.5 * sc, y - 15.5 * sc), (px, y - 19.5 * sc), (px + 4.5 * sc, y - 15.5 * sc)], P['pampas_sh'])  # sedge hat
        line(cv, [(px - 10 * sc, y + 4 * sc), (px + 2 * sc, y - 9 * sc), (px + 12 * sc, y + 4 * sc)], P['wood'], 1.1 * sc)
        # wake
        for k in range(3):
            rrect(cv, x - (24 + k * 10) * sc * flip - 6 * sc, y + (3 + k * 1.5) * sc, (10 - k * 2) * sc, 1.0 * sc, 1, P['ripple'], 0.9)
        # reflection
        rect(cv, x - 12 * sc, y + 3 * sc, 24 * sc, 3 * sc, P['boat2'], 0.35)
        if lantern:
            circle(cv, x + 13 * sc, y - 9 * sc, 6 * sc, P['glow'], 0.18)
            circle(cv, x + 13 * sc, y - 9 * sc, 1.8 * sc, P['glow'])
            line(cv, [(x + 13 * sc, y - 4 * sc), (x + 13 * sc, y - 8 * sc)], P['wood'], 0.8 * sc)
            rect(cv, x + 12 * sc, y + 4 * sc, 2 * sc, 14 * sc, P['glow'], 0.5)

    def swanboat(x, y, sc):
        white = P['wall'] if not night else P['wall_sh']
        spoly(cv, [(x - 12 * sc, y), (x - 13 * sc, y - 7 * sc), (x - 6 * sc, y - 9 * sc), (x + 8 * sc, y - 8 * sc),
                   (x + 12 * sc, y - 3 * sc), (x + 10 * sc, y + 1.5 * sc), (x - 8 * sc, y + 1.5 * sc)], white)
        poly(cv, [(x - 6 * sc, y - 8.5 * sc), (x - 3 * sc, y - 13 * sc), (x + 4 * sc, y - 13 * sc), (x + 6 * sc, y - 8.2 * sc)], P['roof_teal'])
        curve(cv, [(x + 9 * sc, y - 6 * sc), (x + 12 * sc, y - 13 * sc), (x + 10 * sc, y - 19 * sc), (x + 13 * sc, y - 21 * sc)], white, 2.6 * sc)
        poly(cv, [(x + 14 * sc, y - 21.5 * sc), (x + 17.5 * sc, y - 20.5 * sc), (x + 14 * sc, y - 19.6 * sc)], P['person'][2] if not night else P['torii_sh'])
        rect(cv, x - 10 * sc, y + 2 * sc, 20 * sc, 3 * sc, white, 0.3)

    def ferry(x, y, sc):
        hull = [(x - 30 * sc, y - 5 * sc), (x + 34 * sc, y - 5 * sc), (x + 28 * sc, y + 2 * sc), (x - 27 * sc, y + 2 * sc)]
        poly(cv, hull, P['wall'] if not night else P['wall_sh'])
        rect(cv, x - 28 * sc, y - 2 * sc, 58 * sc, 1.6 * sc, P['roof_gray'])
        rrect(cv, x - 18 * sc, y - 13 * sc, 34 * sc, 8 * sc, 2 * sc, P['wall'] if not night else P['wall_sh'])
        for k in range(6):
            rect(cv, x - 15 * sc + k * 5 * sc, y - 11 * sc, 3 * sc, 3 * sc, lit or P['window'])
        rect(cv, x - 20 * sc, y - 14.6 * sc, 38 * sc, 1.8 * sc, P['roof_red'])
        line(cv, [(x + 10 * sc, y - 14 * sc), (x + 10 * sc, y - 24 * sc)], P['wood'], 0.9 * sc)
        rect(cv, x + 10.4 * sc, y - 24 * sc, 6 * sc, 4 * sc, '#ffffff' if not night else P['wall'])
        circle(cv, x + 13.4 * sc, y - 22 * sc, 1.2 * sc, '#d4262c' if not night else P['torii'])
        for k in range(4):
            rrect(cv, x - (40 + k * 14) * sc, y + (1 + k * 1.2) * sc, (14 - 2 * k) * sc, 1.1 * sc, 1, P['ripple'], 0.9)
        rect(cv, x - 26 * sc, y + 2.5 * sc, 52 * sc, 4 * sc, P['reflect'], 0.4)
        if lit:
            for k in range(6):
                rect(cv, x - 15 * sc + k * 5 * sc + 1, y + 4 * sc, 1.2 * sc, 6 * sc, lit, 0.55)

    ferry(1010, lake_y + 38, 0.8)
    swanboat(560, lake_y + 52, 0.75)
    swanboat(600, lake_y + 60, 0.75)
    rowboat(905, lake_y + 112, 1.0, lantern=night)
    # wooden jetty from the near bank with moored boats
    jx = 1120
    for k in range(5):
        yk = near_y - 30 + k * 8
        wk = 4 + k * 3
        rect(cv, jx + 8 - wk / 2 - 1, yk, 1.6, 6 + k, P['trunk'])
        rect(cv, jx + 8 + wk / 2 - 0.6, yk, 1.6, 6 + k, P['trunk'])
    poly(cv, [(jx + 4, near_y - 32), (jx + 12, near_y - 32), (jx + 19, near_y + 6), (jx - 3, near_y + 6)], P['wood'])
    for k in range(1, 4):
        yk = near_y - 32 + k * 9.5
        f = k / 4
        line(cv, [(jx + 4 - 7 * f, yk), (jx + 12 + 7 * f, yk)], mix(P['wood'], '#000000', 0.2), 0.6)
    rowboat(jx - 24, near_y - 22, 0.8, flip=-1)
    rowboat(jx + 52, near_y - 14, 0.85)
    # ducks
    for (dx, dy) in [(420, 0.78), (436, 0.785), (447, 0.79)]:
        y = H * dy
        oval(cv, dx, y, 4, 2, P['boat2'] if not night else P['wall_sh'])
        circle(cv, dx + 3.5, y - 2.5, 1.6, '#3f6b4c' if not night else P['wall_sh'])
        rrect(cv, dx - 6, y + 2, 10, 0.9, 0.5, P['ripple'], 0.9)

    # ------------------------------------------------------------------ near bank (promenade) and foreground
    nr = R(61)
    bank_pts = [(-10, H + 10), (-10, near_y + 4)]
    for x in range(0, 1300, 40):
        bank_pts.append((x, near_y + 3 * math.sin(x / 120) + nr.uniform(-1, 1)))
    bank_pts += [(1300, near_y), (1300, H + 10)]
    spoly(cv, bank_pts, P['bank'])
    rect(cv, -10, near_y + 16, W + 20, H, P['bank2'])
    spoly(cv, [(-10, H + 10), (-10, H - 70)] + [(x, H - 70 + 4 * math.sin(x / 160)) for x in range(0, 1300, 50)] + [(1300, H - 70), (1300, H + 10)], P['bank3'])
    rect(cv, -10, H - 50, W + 20, 60, P['foot'])
    # low grass tufts on the lower bank (stepped tones, kept sparse so the foot stays calm)
    tr2 = R(63)
    for k in range(34):
        x = tr2.uniform(0, W)
        y = H - 70 + tr2.uniform(-2, 14)
        for j in range(5):
            blade(cv, x + j * 2.2 - 4, y, tr2.uniform(5, 11), tr2.uniform(-4, 4), 1.5, P['grass'] if j % 2 else P['bank'])
    # stone lantern (toro) by the shore
    def toro(x, yb, sc):
        rect(cv, x - 5 * sc, yb - 3 * sc, 10 * sc, 3 * sc, P['stone_sh'])
        rect(cv, x - 1.8 * sc, yb - 15 * sc, 3.6 * sc, 12 * sc, P['stone'])
        rect(cv, x - 4.5 * sc, yb - 17 * sc, 9 * sc, 2.4 * sc, P['stone_sh'])
        rect(cv, x - 3.4 * sc, yb - 23 * sc, 6.8 * sc, 6 * sc, P['stone'])
        rect(cv, x - 1.6 * sc, yb - 21.5 * sc, 3.2 * sc, 3 * sc, P['glow'] if night else P['stone_sh'])
        poly(cv, [(x - 7.5 * sc, yb - 22.6 * sc), (x, yb - 28 * sc), (x + 7.5 * sc, yb - 22.6 * sc)], P['stone_sh'])
        circle(cv, x, yb - 28.6 * sc, 1.4 * sc, P['stone'])
        if night:
            circle(cv, x, yb - 20 * sc, 14 * sc, P['glow'], 0.10)
            circle(cv, x, yb - 20 * sc, 8 * sc, P['glow'], 0.14)
    toro(1015, near_y + 18, 1.3)

    def person(x, yb, sc, body, pose='stand', hat=None):
        if pose == 'sit':
            poly(cv, [(x - 3 * sc, yb - 6 * sc), (x - 2.6 * sc, yb - 14 * sc), (x + 2.6 * sc, yb - 14 * sc), (x + 3 * sc, yb - 6 * sc)], body)
            rect(cv, x - 3 * sc, yb - 6 * sc, 8 * sc, 2.4 * sc, P['person'][0])
            rect(cv, x + 3.6 * sc, yb - 6 * sc, 1.6 * sc, 6 * sc, P['person'][0])
            circle(cv, x, yb - 16.5 * sc, 2.3 * sc, P['skin'])
        else:
            rect(cv, x - 2 * sc, yb - 8 * sc, 1.7 * sc, 8 * sc, P['person'][0])
            rect(cv, x + 0.4 * sc, yb - 8 * sc, 1.7 * sc, 8 * sc, P['person'][0])
            poly(cv, [(x - 3.2 * sc, yb - 7 * sc), (x - 2.6 * sc, yb - 16 * sc), (x + 2.6 * sc, yb - 16 * sc), (x + 3.2 * sc, yb - 7 * sc)], body)
            circle(cv, x, yb - 18.5 * sc, 2.4 * sc, P['skin'])
        if hat:
            oval(cv, x, yb - (20.3 if pose != 'sit' else 18.3) * sc, 3.6 * sc, 1.3 * sc, hat)

    # bench with a couple, photographer with tripod, a child and a shiba (drawn 2x so they read)
    cv.save()
    cv.translate(700, near_y + 14)
    cv.scale(2.0, 2.0)
    cv.translate(-760, -(near_y + 14))
    bx = 760
    rect(cv, bx - 18, near_y + 4, 36, 2.5, P['wood'])
    rect(cv, bx - 18, near_y - 6, 36, 2.2, P['wood'])
    for k in (-15, 13):
        rect(cv, bx + k, near_y + 4, 2, 8, P['trunk'])
    person(bx - 9, near_y + 6, 1.35, P['person'][1], 'sit')
    person(bx + 8, near_y + 6, 1.35, P['person'][3], 'sit', hat=P['pampas_sh'])
    px = 880
    person(px, near_y + 14, 1.35, P['person'][2])
    line(cv, [(px + 4, near_y + 14), (px + 9, near_y), (px + 14, near_y + 14)], P['trunk'], 1.0)
    line(cv, [(px + 9, near_y), (px + 9, near_y + 14)], P['trunk'], 1.0)
    rrect(cv, px + 5.5, near_y - 4.5, 7, 4.5, 1, P['person'][0])
    circle(cv, px + 13, near_y - 2.2, 1.4, P['stone'])
    if night:
        circle(cv, px + 1, near_y - 4, 5, P['glow'], 0.14)
    person(820, near_y + 14, 1.0, P['person'][4], hat=P['lily'])
    # shiba inu
    dgx, dgy = 840, near_y + 12
    oval(cv, dgx, dgy - 4, 5, 2.6, '#d08a45' if not night else P['stone_sh'])
    circle(cv, dgx + 5, dgy - 6.5, 2.4, '#d08a45' if not night else P['stone_sh'])
    poly(cv, [(dgx + 4, dgy - 8.5), (dgx + 5, dgy - 10.5), (dgx + 6, dgy - 8.5)], '#d08a45' if not night else P['stone_sh'])
    for lx in (-3.5, -1.5, 2, 3.8):
        rect(cv, dgx + lx, dgy - 2.5, 1.1, 2.5, '#d08a45' if not night else P['stone_sh'])
    curve(cv, [(dgx - 5, dgy - 5), (dgx - 7, dgy - 8), (dgx - 5, dgy - 9)], '#f2e6d0' if not night else P['stone'], 1.4)
    # cyclist on the promenade
    cx0 = 640
    for wx in (cx0 - 7, cx0 + 7):
        cv.drawCircle(wx, near_y + 9, 4.2, __import__('gouache').paint(P['trunk'], stroke=1.1))
    line(cv, [(cx0 - 7, near_y + 9), (cx0 - 1, near_y + 1), (cx0 + 5, near_y + 1), (cx0 + 7, near_y + 9)], P['roof_red'], 1.2)
    person(cx0 - 1, near_y + 2, 0.75, P['person'][0], hat=P['person'][4])
    cv.restore()

    # pampas grass clumps (susuki) and red spider lilies (higanbana)
    gr = R(71)
    def susuki(x, yb, sc):
        for k in range(14):
            blade(cv, x + gr.uniform(-6, 6) * sc, yb, gr.uniform(16, 34) * sc, gr.uniform(-14, 14) * sc, 1.8 * sc,
                  gr.choice([P['grass'], P['grass2'], P['bank3']]))
        for k in range(gr.randint(3, 6)):
            bx2 = x + gr.uniform(-8, 8) * sc
            top = yb - gr.uniform(32, 52) * sc
            lean = gr.uniform(4, 13) * sc
            curve(cv, [(bx2, yb), (bx2 + lean * 0.3, top + 14 * sc), (bx2 + lean, top)], P['pampas_sh'], 0.9 * sc)
            for j in range(6):
                t = j / 6
                px2 = bx2 + lean * (0.75 + 0.25 * t)
                py2 = top + 12 * sc * (1 - t) - 1 * sc
                blade(cv, px2, py2 + 4 * sc, 8 * sc, lean * 0.5 + (j - 3) * 1.2 * sc, 2.0 * sc, P['pampas'] if j % 2 else P['pampas_sh'])

    def lily(x, yb, sc):
        line(cv, [(x, yb), (x + 0.5 * sc, yb - 10 * sc)], P['grass'], 0.9 * sc)
        cx1, cy1 = x + 0.5 * sc, yb - 11 * sc
        for k in range(7):
            a = -math.pi / 2 + (k - 3) * 0.48
            ex, ey = cx1 + math.cos(a) * 6 * sc, cy1 + math.sin(a) * 4.5 * sc
            curve(cv, [(cx1, cy1), ((cx1 + ex) / 2, (cy1 + ey) / 2 - 1.2 * sc), (ex, ey + 1.2 * sc)], P['lily'] if k % 2 else P['lily2'], 1.1 * sc)
        for k in range(5):
            a = -math.pi / 2 + (k - 2) * 0.5
            line(cv, [(cx1, cy1), (cx1 + math.cos(a) * 8 * sc, cy1 + math.sin(a) * 7 * sc)], P['lily'], 0.45 * sc)

    for x in [300, 380, 470, 540, 1210, 1260]:
        susuki(x, near_y + 16 + gr.uniform(0, 8), gr.uniform(1.0, 1.35))
    for x in range(250, 1240, 22):
        if 720 < x < 900 and gr.random() < 0.7:
            continue
        lily(x + gr.uniform(-8, 8), near_y + 20 + gr.uniform(0, 10), gr.uniform(0.8, 1.1))

    # maple at the left edge (momiji), crown built from stepped blobs
    mr = R(81)
    tx, ty = 95, near_y + 22
    poly(cv, [(tx - 7, ty), (tx - 3, ty - 120), (tx + 3, ty - 120), (tx + 8, ty)], P['trunk'])
    for (bx3, by3, ex, ey, w) in [(tx, ty - 80, tx + 70, ty - 150, 3.2), (tx, ty - 95, tx - 60, ty - 170, 3.0), (tx, ty - 115, tx + 20, ty - 200, 2.6), (tx, ty - 60, tx - 80, ty - 110, 2.6)]:
        line(cv, [(bx3, by3), ((bx3 + ex) / 2, (by3 + ey) / 2 + 6), (ex, ey)], P['trunk'], w)
    def scallop(cx, cy, rx, ry, n, depth, seed):
        sr2 = R(seed)
        ph = sr2.uniform(0, 6.28)
        pts2 = []
        for i in range(n * 6):
            a = i / (n * 6) * math.tau
            bump = 1 - depth * (abs(math.sin(a * n / 2 + ph))) ** 0.5
            pts2.append((cx + math.cos(a) * rx * bump, cy + math.sin(a) * ry * bump))
        return pts2

    clumps = [(tx - 66, ty - 150, 60, 38), (tx + 10, ty - 192, 68, 44), (tx + 80, ty - 150, 58, 38),
              (tx - 8, ty - 140, 66, 40), (tx + 44, ty - 112, 48, 28), (tx - 58, ty - 108, 46, 26),
              (tx - 40, ty - 182, 46, 30), (tx + 58, ty - 186, 44, 28), (tx + 20, ty - 160, 50, 30)]
    for i, (x, y, rx, ry) in enumerate(clumps):
        poly(cv, scallop(x + 3, y + 5, rx, ry, 9, 0.14, 100 + i), P['maple'][3])
    for i, (x, y, rx, ry) in enumerate(clumps):
        poly(cv, scallop(x - 3, y - 3, rx * 0.86, ry * 0.8, 8, 0.16, 200 + i), P['maple'][2])
    for i, (x, y, rx, ry) in enumerate(clumps):
        poly(cv, scallop(x - 8, y - 8, rx * 0.6, ry * 0.52, 7, 0.18, 300 + i), P['maple'][0])
    for i, (x, y, rx, ry) in enumerate(clumps):
        poly(cv, scallop(x - 14, y - 12, rx * 0.28, ry * 0.25, 5, 0.2, 400 + i), P['maple'][1])
    # branch glimpses through the crown
    for (x0, y0, x1, y1) in []:
        line(cv, [(x0, y0), (x1, y1)], P['trunk'], 2.2)
    blobs = []
    for _ in range(0):
        a = mr.uniform(0, math.pi * 2)
        rr = mr.uniform(0, 1) ** 0.6
        blobs.append((tx + 5 + math.cos(a) * 110 * rr, ty - 165 + math.sin(a) * 55 * rr, mr.uniform(14, 24)))
    for x, y, r in blobs:
        circle(cv, x + 4, y + 6, r, P['maple'][3])
    for x, y, r in blobs:
        circle(cv, x, y + 2, r * 0.9, P['maple'][2])
    for x, y, r in blobs:
        circle(cv, x - 4, y - 3, r * 0.62, P['maple'][0])
    for x, y, r in blobs[::3]:
        circle(cv, x - 7, y - 7, r * 0.32, P['maple'][1])
    # falling leaves
    for _ in range(9):
        x, y = mr.uniform(40, 260), mr.uniform(ty - 90, ty + 10)
        oval(cv, x, y, 2.2, 1.3, P['maple'][mr.randint(0, 2)])
    # fallen leaves under it
    for _ in range(26):
        oval(cv, mr.uniform(20, 230), mr.uniform(near_y + 14, near_y + 30), 2, 1, P['maple'][mr.randint(0, 3)])
    susuki(190, near_y + 22, 1.4)
    for x in (150, 220, 245):
        lily(x, near_y + 28, 1.15)

    save(surf, out)
    return time.time() - t0


if __name__ == '__main__':
    mode, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(f'{mode} {out} {render(mode, out, w, h):.2f}s')
