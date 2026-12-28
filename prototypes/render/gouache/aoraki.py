"""Gouache storybook Aoraki / Mount Cook and Mount Tasman from Lake Matheson (West Coast, New Zealand).
Usage: python aoraki.py <time: noon|night|dusk> <out.png> <width> <height>   (dusk = the classic pink dawn)"""
import math
import sys
import time

from gouache import (Clip, R, blade, circle, curve, line, mix, oval, paint, path_of, poly, rect, rrect, save,
                     sky_bands, smooth_path, spoly, surface)

PAL = {
    'noon': dict(
        sky=['#2c6cc4', '#3a7ccc', '#4a8bd2', '#5c9ad8', '#78acdf', '#97c0e6'],
        sun='#fff6dc', moon=None, star=None, glow=None,
        snow='#ffffff', snow_sh='#c6d4ee', snow_sh2='#a7b8dc', rock='#5f6f8c', rock2='#4c5b78',
        hill='#3f6272', hill2='#33525e', hill3='#4b7080', bush='#24432f', bush2='#2f5639', bush3='#1a3324',
        spire='#16301f', water='#1d2a2c', water_t='#2a1e12', rip='#8fa6b8', mist='#e8eef4',
        flax='#55693a', flax2='#3e5230', flax3='#6e8248', stalk='#3a2a22', fern='#4f7a3c', fern2='#3a6030', fern_u='#c8d4c0',
        trunk='#5a4434', trunk2='#46362a', wood='#a69c8c', wood2='#837a6c', wood3='#6a6258',
        person=['#d23a2c', '#2d4a7a', '#e9b23f', '#3f8a5e'], skin='#c9926c',
        kea='#6f7d3a', kea2='#4c5a28', kea_u='#e0602a', duck='#3c3c40', duck2='#b0663a', duck_h='#f2f0ea',
        flag=dict(blue='#1f2f6e', red='#c8202e', white='#ffffff'), lamp=None,
    ),
    'night': dict(
        sky=['#080e28', '#0c1431', '#111b3c', '#172347', '#1e2c53', '#26365f'],
        sun=None, moon='#fff1cf', star='#fff4d6', glow='#ffcf6e',
        snow='#d0dbf2', snow_sh='#8694c4', snow_sh2='#6c7aae', rock='#2c3456', rock2='#242b4a',
        hill='#161e36', hill2='#121a30', hill3='#1a2440', bush='#0b111c', bush2='#0f1622', bush3='#080c16',
        spire='#060a12', water='#070b18', water_t='#05060c', rip='#3e4c78', mist='#3a4670',
        flax='#141c22', flax2='#10161c', flax3='#1a242a', stalk='#0e0e12', fern='#141e22', fern2='#10181c', fern_u='#28343a',
        trunk='#1c1a20', trunk2='#141218', wood='#3a3c4c', wood2='#2e3040', wood3='#242634',
        person=['#4b2a3e', '#1d2a48', '#5a5560', '#24364a'], skin='#6a5a6a',
        kea='#1e2420', kea2='#161a18', kea_u='#3a2a26', duck='#14161c', duck2='#2a2026', duck_h='#5a5e70',
        flag=dict(blue='#141c40', red='#4a2030', white='#6a7090'), lamp='#ffcf6e',
    ),
    'dusk': dict(
        sky=['#4a5aa0', '#6e6aac', '#9c74ac', '#d08898', '#f0a68a', '#f8c690'],
        sun=None, moon=None, star='#fff4d6', glow='#ffd27a',
        snow='#ffd8c8', snow_sh='#c49ac4', snow_sh2='#a284b8', rock='#6a5a86', rock2='#584a74',
        hill='#3e4a6e', hill2='#323e60', hill3='#4a5678', bush='#1e2430', bush2='#262c3a', bush3='#161a26',
        spire='#12161e', water='#2a2440', water_t='#1a1420', rip='#e8b8c0', mist='#f0d0d4',
        flax='#3e4430', flax2='#2e3426', flax3='#525a3a', stalk='#2a1e20', fern='#3a4a32', fern2='#2c3a28', fern_u='#a8a4a8',
        trunk='#4a3634', trunk2='#3a2a2a', wood='#9a8a8e', wood2='#7a6c74', wood3='#62565e',
        person=['#c8382c', '#2d3a6a', '#d9a83f', '#3f7a5a'], skin='#b07a62',
        kea='#5a6234', kea2='#3e4426', kea_u='#e0602a', duck='#3a3036', duck2='#a05a3e', duck_h='#f2dcd4',
        flag=dict(blue='#1f2f6e', red='#c8202e', white='#f6e6e0'), lamp='#ffd27a',
    ),
}

# Main Divide skyline traced from references/aoraki/ref-1.jpg (960x640): X = (x - 380) * 1.6 + 770,
# Y = (y - 75) * 1.6 + 170 (poster licence: enlarged about the pair). Tasman = the left pyramid, Aoraki = the right
# summit ridge with its high point at the right end.
MT = [(-20, 430), (120, 360), (250, 300), (330, 262), (400, 250), (450, 236), (500, 214), (540, 190), (572, 166),
      (594, 146), (614, 166), (642, 198), (680, 216), (720, 212), (760, 224), (800, 212), (850, 194), (890, 176),
      (920, 166), (946, 150), (968, 168), (1006, 198), (1050, 212), (1080, 204), (1110, 214), (1160, 222),
      (1200, 216), (1240, 226), (1300, 240)]
# poster licence: the pair stands taller (the mountain is the hero); y scaled 1.2 about the foothill line
MT = [(x, 420 - (420 - y) * 1.2) for x, y in MT]
WL = 532.0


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
    dawn = mode == 'dusk'

    def sky_y(x):
        for (x0, y0), (x1, y1) in zip(MT, MT[1:]):
            if x0 <= x <= x1:
                return y0 + (y1 - y0) * (x - x0) / max(1e-6, x1 - x0)
        return MT[0][1] if x < MT[0][0] else MT[-1][1]

    def sky(mirror=False):
        sky_bands(cv, W, H, P['sky'], 420, seed=31)
        if P['star']:
            sr = R(13)
            for _ in range(200 if night else 30):
                x, y = sr.uniform(0, W), sr.uniform(-10, 330 if night else 110)
                if x < W * 0.45 and y < H * 0.30 and sr.random() < 0.7:
                    continue
                circle(cv, x, y, sr.choice([0.6, 0.8, 1.0, 1.3]) if night else 0.6, P['star'], 0.95 if night else 0.5)
        if P['moon']:
            mx, my = 1060, 96
            circle(cv, mx, my, 44, P['moon'], 0.06)
            circle(cv, mx, my, 32, P['moon'], 0.09)
            circle(cv, mx, my, 21, P['moon'])
        if P['sun'] and not mirror:
            circle(cv, 1170, 70, 30, P['sun'], 0.18)
            circle(cv, 1170, 70, 20, P['sun'])

    def divide():
        mp = path_of(MT + [(MT[-1][0], 560), (MT[0][0], 560)])
        cv.drawPath(mp, paint(P['rock']))
        with Clip(cv, mp):
            # blue-grey greywacke with a few shade faces, then the snow band over the top third
            # shade on the east faces below each summit (soft planes), then scrub and bush on the lower slopes
            for pts in [[(598, 200), (640, 214), (684, 236), (694, 400), (640, 400), (618, 300)],
                        [(950, 204), (1006, 214), (1054, 234), (1064, 400), (1000, 400), (978, 300)]]:
                cv.drawPath(smooth_path(pts), paint(P['rock2']))
            low = [(x, 0.25 * sky_y(x) + 0.75 * 336 + 9 * math.sin(x / 97) + 4 * math.sin(x / 37 + 1)) for x in range(-20, 1321, 12)]
            cv.drawPath(smooth_path(low + [(1320, 560), (-20, 560)]), paint(mix(P['rock2'], P['hill2'], 0.6)))
            # snow: parallel to the skyline, deepest under the two summits, broad blunt tongues
            def depth(x):
                d = 40
                for cx, amp, wd in [(594, 48, 90), (946, 46, 110), (780, 16, 80), (1150, 14, 120), (420, 10, 100)]:
                    d += amp * math.exp(-((x - cx) / wd) ** 2)
                d += 5 * math.sin(x / 61 + 1) + 3 * math.sin(x / 23 + 2)
                # a few broad tongues of different widths and depths (not an even lacy wave)
                for cx, amp, wd in [(470, 14, 46), (650, 30, 96), (800, 12, 38), (880, 22, 64), (1040, 34, 120), (1190, 16, 52)]:
                    u = (x - cx) / wd
                    if abs(u) < 1:
                        d += amp * (0.5 + 0.5 * math.cos(math.pi * u))
                return d
            snow = [(x, sky_y(x) - 4) for x in range(int(MT[0][0]), int(MT[-1][0]) + 1, 6)]
            # the edge follows a smoothed skyline (else every summit point repeats as a rock spike under it)
            def sky_s(x):
                return sum(sky_y(x + d) for d in range(-80, 81, 10)) / 17
            edge = [(x, sky_s(x) + depth(x) + 6) for x in range(int(MT[-1][0]), int(MT[0][0]) - 1, -6)]
            snp = smooth_path(snow + edge)
            cv.drawPath(snp, paint(P['snow']))
            with Clip(cv, snp):
                # shade on the east (right) faces of both summits: soft planes hung from the skyline, clipped to the snow
                for (top_i, run, term) in [(9, 3, [(690, 360), (640, 300), (618, 240), (602, 196)]),
                                           (19, 3, [(1060, 360), (1000, 300), (978, 240), (958, 196)])]:
                    pts = MT[top_i:top_i + run + 1]
                    cv.drawPath(smooth_path(pts + term), paint(P['snow_sh'], 0.85))
                right = [p for p in MT if p[0] >= 1060]
                cv.drawPath(smooth_path(right + [(MT[-1][0], 380), (1110, 380), (1090, 300)]), paint(P['snow_sh2'], 0.7))

    def foothills():
        # bush-clad foothill ranges between the Divide and the lake, blue-green, receding in two values
        f1 = [(x, 386 + 26 * math.sin(x / 150 + 1) + 10 * math.sin(x / 47)) for x in range(-20, 1321, 20)]
        spoly(cv, [(-20, 560)] + f1 + [(1320, 560)], P['hill3'])
        # form on the far foothills: a few broad shade faces on the east side of each rise (soft, one tone)
        for (x0, x1) in [(300, 470), (700, 860), (1010, 1180)]:
            top = [(x, 386 + 26 * math.sin(x / 150 + 1) + 10 * math.sin(x / 47) + 1) for x in range(x0, x1 + 1, 10)]
            poly(cv, top + [(x1 + 30, 470), (x0 + 60, 470), (x0 + 24, top[0][1] + 34), (x0 + 6, top[0][1] + 10)], mix(P['hill3'], P['hill2'], 0.45))
        f2 = [(x, 420 + 18 * math.sin(x / 120 + 3) + 8 * math.sin(x / 37)) for x in range(-20, 1321, 20)]
        spoly(cv, [(-20, 560)] + f2 + [(1320, 560)], P['hill'])
        # a thin wisp of valley cloud lying in the foothills, below the snow
        if False:
            wisp = [(x, 432 + 6 * math.sin(x / 60)) for x in range(520, 1060, 20)]
            th = [8 * math.sin((x - 520) / 540 * math.pi) ** 0.8 for x, _ in wisp]
            poly(cv, wisp + [(x, y + t) for (x, y), t in zip(wisp[::-1], th[::-1])], P['mist'], 0.75)
        # the dark V: a big bush-clad foothill on the left and the forest wall rising on the right
        left = [(-20, 300), (60, 288), (140, 292), (240, 318), (360, 362), (470, 410), (560, 452), (640, 486), (700, 510), (720, 560), (-20, 560)]
        cv.drawPath(smooth_path(left), paint(P['hill2']))
        cv.drawPath(smooth_path([(-20, 360), (80, 350), (200, 380), (330, 420), (460, 470), (560, 520), (560, 560), (-20, 560)]), paint(P['bush3']))
        right = [(760, 560), (790, 470), (880, 440), (1000, 410), (1110, 370), (1200, 330), (1320, 300), (1320, 560)]
        cv.drawPath(smooth_path(right), paint(P['bush']))
        # rimu / rata crowns as rounded bumps along both slopes (lit tops), in two tones
        cr = R(5)
        for (xa, ya, xb, yb, n) in [(-10, 352, 540, 512, 30), (800, 466, 1300, 312, 34)]:
            for k in range(n):
                f = k / (n - 1)
                x = xa + (xb - xa) * f + cr.uniform(-6, 6)
                y = ya + (yb - ya) * f + cr.uniform(2, 14)
                r = cr.uniform(9, 16)
                circle(cv, x, y, r, P['bush2'] if k % 3 else P['bush'])
                circle(cv, x - r * 0.25, y - r * 0.3, r * 0.55, mix(P['bush2'], P['fern'], 0.35))

    def kahikatea(x, yb, h, c, c2):
        # a tall straight trunk with a narrow, dark crown in bunched tiers
        kr = R(int(x * 7 + h))
        line(cv, [(x, yb), (x, yb - h * 0.5)], P['trunk2'], max(1.4, h * 0.02))
        n = 6
        rs, ls = [], []
        for k in range(n + 1):  # one narrow crown with a lumpy, uneven outline (bunched foliage), not stacked balls
            f = k / n
            y = yb - h * (0.16 + 0.8 * f)
            w = h * 0.12 * (1 - 0.45 * f) * (1 - 0.6 * max(0, f - 0.8)) + 1.5
            rs.append((x + w * kr.uniform(0.55, 1.2), y))
            ls.append((x - w * kr.uniform(0.55, 1.2), y - h * 0.04))
        cv.drawPath(smooth_path(rs + [(x + 0.5, yb - h)] + ls[::-1]), paint(c))
        cv.drawPath(smooth_path([(x + 1, yb - h * 0.25)] + [(px * 0.7 + x * 0.3 + 1, py) for px, py in rs[1:-1]] + [(x + 1, yb - h * 0.85)]), paint(c2))

    def shore():
        # continuous podocarp swamp forest along the far shore, kahikatea spires breaking its top edge
        edge = [(x, WL - 22 - 8 * math.sin(x / 90 + 1) - 4 * math.sin(x / 31)) for x in range(-20, 1321, 16)]
        spoly(cv, [(-20, WL + 2)] + edge + [(1320, WL + 2)], P['bush3'])
        cr2 = R(21)
        for k in range(70):  # rimu / kamahi canopy bumps along the shore forest top
            x = k * 19 + cr2.uniform(-6, 6)
            y = WL - 22 - 8 * math.sin(x / 90 + 1) - 4 * math.sin(x / 31) + cr2.uniform(0, 6)
            r = cr2.uniform(7, 13)
            circle(cv, x, y, r, P['bush3'])
            circle(cv, x - r * 0.3, y - r * 0.35, r * 0.45, mix(P['bush3'], P['bush2'], 0.6))
        sr = R(9)
        x = -10
        while x < 1300:
            h = sr.uniform(60, 120) * (1.25 if x > 900 else 1.0)
            kahikatea(x, WL - 10, h, P['spire'], mix(P['spire'], P['bush2'], 0.6))
            x += sr.choice([16, 22, 30, 60, 90, 120])
        spoly(cv, [(-20, WL + 3)] + [(x, WL - 4 - 2 * math.sin(x / 37) - 2 * math.sin(x / 11)) for x in range(-20, 1341, 20)] + [(1320, WL + 3)], P['flax2'])
        rr2 = R(12)
        for _ in range(40):  # reed and sedge clumps at the waterline
            x = rr2.uniform(0, W)
            for j in range(4):
                blade(cv, x + j * 2, WL + 2, rr2.uniform(5, 11), rr2.uniform(-2, 2), 1.4, P['flax'] if j % 2 else P['flax3'])

    sky()
    divide()
    foothills()
    shore()

    # ------------------------------------------------------------- Lake Matheson: tannin-dark mirror
    lake = path_of([(-20, WL), (1320, WL), (1320, H + 10), (-20, H + 10)])
    cv.drawPath(lake, paint(P['water']))
    with Clip(cv, lake):
        K = 0.8
        cv.save()
        cv.translate(0, WL * (1 + K))
        cv.scale(1, -K)
        sky(mirror=True)
        divide()
        foothills()
        shore()
        cv.restore()
        rect(cv, -20, WL, W + 40, H, P['water_t'], 0.42)
        rr = R(5)
        for _ in range(26):  # a few horizontal breaks only (calm morning)
            y = rr.uniform(WL + 10, H - 110)
            rrect(cv, rr.uniform(0, W), y, rr.uniform(30, 120), 1.4, 0.7, P['rip'], 0.35)
        if night:
            mx, my = 1060, WL + (WL - 96) * K
            circle(cv, mx, my, 16, P['moon'], 0.12)
    # paradise shelducks on the water (male dark grey, female chestnut with a white head), with their wakes
    for (dx, dy, c, hc) in [(470, 620, P['duck'], P['duck']), (500, 626, P['duck2'], P['duck_h'])]:
        cv.save()
        cv.translate(dx, dy)
        cv.scale(1.6, 1.6)
        cv.translate(-dx, -dy)
        line(cv, [(dx - 34, dy + 4), (dx - 10, dy + 3)], P['rip'], 1.2, 0.5)
        oval(cv, dx, dy, 11, 4.6, c)
        poly(cv, [(dx - 10, dy - 1), (dx - 17, dy - 4), (dx - 9, dy - 4)], c)
        line(cv, [(dx + 7, dy - 2), (dx + 9, dy - 10)], hc, 3.2)
        circle(cv, dx + 10, dy - 11, 3.2, hc)
        poly(cv, [(dx + 12, dy - 12), (dx + 17, dy - 10.5), (dx + 12, dy - 9.5)], '#2a2a2a')
        cv.restore()

    # ------------------------------------------------------------- near shore: harakeke, sedges, tree ferns, jetty
    def flax(x, yb, h, seed):
        fr = R(seed)
        for k in range(11):
            a = -1.15 + 2.3 * k / 10 + fr.uniform(-0.08, 0.08)
            hh = h * (1 - 0.35 * abs(a)) * fr.uniform(0.85, 1.05)
            tx, ty = x + math.sin(a) * hh * 0.7, yb - math.cos(a) * hh
            c = [P['flax'], P['flax2'], P['flax3']][k % 3]
            poly(cv, [(x - 3, yb), (x + (tx - x) * 0.5 - 3, yb + (ty - yb) * 0.5), (tx, ty), (x + (tx - x) * 0.5 + 3, yb + (ty - yb) * 0.5), (x + 3, yb)], c)
        for k in range(0):  # (flower stalks read as poles at app size)
            sx = x + fr.uniform(-12, 12)
            line(cv, [(sx, yb - 10), (sx + fr.uniform(-6, 6), yb - h * 1.2)], P['stalk'], 2.2)
            for j in range(4):
                circle(cv, sx + (j % 2) * 3 - 1, yb - h * (0.92 + 0.07 * j), 2.2, P['stalk'])

    def tree_fern(x, yb, h, seed):
        fr = R(seed)
        poly(cv, [(x - 8, yb), (x - 6, yb - h), (x + 6, yb - h), (x + 8, yb)], P['trunk'])
        for k in range(6):  # shaggy old frond bases on the trunk
            y = yb - h * (0.55 + 0.07 * k)
            poly(cv, [(x - 6, y), (x, y - 8), (x + 6, y)], P['trunk2'])
        cx, cy = x, yb - h
        for k in range(14):  # a domed rosette of arching fronds (not palm droops)
            a = -1.5 + 3.0 * k / 13
            L = h * fr.uniform(0.42, 0.5)
            ex, ey = cx + math.sin(a) * L, cy - math.cos(a) * L * 0.5 + abs(math.sin(a)) ** 2 * L * 0.12
            mid = (cx + math.sin(a) * L * 0.5, cy - math.cos(a) * L * 0.42 - 5)
            col = P['fern'] if k % 2 else P['fern2']
            p = [(cx, cy), mid, (ex, ey)]
            cv.drawPath(smooth_path([(cx - 3, cy + 2), (mid[0], mid[1] - 5), (ex, ey), (mid[0], mid[1] + 5), (cx + 3, cy + 2)]), paint(col))
            for j in range(1, 7):  # lacy pinnae along the frond
                t = j / 7
                px, py = cx + (ex - cx) * t, cy + (ey - cy) * t - 4 * math.sin(t * math.pi)
                nx, ny = -(ey - cy), (ex - cx)
                nl = math.hypot(nx, ny) or 1
                ln = 7 * (1 - t) + 2
                line(cv, [(px - nx / nl * ln, py - ny / nl * ln + 2), (px + nx / nl * ln, py + ny / nl * ln + 2)], col, 1.6)
            if k % 3 == 0 and not night:  # a silver underside (ponga) on a few fronds
                curve(cv, p, P['fern_u'], 1.4, 0.8)

    # left bank: sedges, raupo and big flax fans in the corner
    spoly(cv, [(-20, 820), (-20, 660), (90, 670), (190, 700), (260, 740), (300, 820)], P['flax2'])
    br = R(3)
    for _ in range(70):
        x = br.uniform(-10, 270)
        y = br.uniform(690, 815)
        if y < 660 + x * 0.35:
            continue
        blade(cv, x, y, br.uniform(10, 24), br.uniform(-4, 4), 2, P['flax3'] if br.random() < 0.5 else P['flax'])
    flax(60, 760, 120, 1)
    flax(170, 790, 90, 2)
    tree_fern(78, 700, 150, 3)
    # a photographer with a tripod on the left bank (the 'View of Views')
    px, py = 132, 714
    for dx in (-9, 0, 9):
        line(cv, [(px + 30, py - 34), (px + 30 + dx, py)], P['wood3'], 1.6)
    rrect(cv, px + 24, py - 42, 14, 9, 2, '#2a2a30')
    circle(cv, px + 39, py - 38, 3, '#55606a')
    rect(cv, px - 5, py - 23, 4.6, 23, P['person'][1])
    rect(cv, px + 1, py - 23, 4.6, 23, P['person'][1])
    poly(cv, [(px - 8, py - 21), (px - 6, py - 46), (px + 8, py - 46), (px + 10, py - 21)], P['person'][3])
    line(cv, [(px + 7, py - 42), (px + 24, py - 38)], P['person'][3], 4.2)
    circle(cv, px + 1, py - 51, 6, P['skin'])
    oval(cv, px + 1, py - 56, 7.5, 2.6, P['person'][2])

    # the Reflection Island jetty: a timber pier running out from the right bank on piles, seen from the side,
    # kept above the bottom 90 px (the plan-line strip stays calm water)
    jx0, jy = 860, 690
    spoly(cv, [(1130, 716), (1190, 694), (1300, 672), (1320, 820), (1250, 820), (1180, 760)], P['flax2'])
    for k in range(10):  # piles with short broken reflections
        x = jx0 + 8 + k * 46
        yy = jy - 8 * (x - jx0) / 420
        rect(cv, x - 3, yy + 14, 6, 26, P['wood3'])
        rrect(cv, x - 2.5, yy + 44, 5, 8, 1, P['wood3'], 0.45)
        rrect(cv, x - 2, yy + 56, 4, 5, 1, P['wood3'], 0.25)
    poly(cv, [(jx0, jy), (1300, jy - 8), (1300, jy + 6), (jx0, jy + 14)], P['wood'])
    poly(cv, [(jx0, jy + 14), (1300, jy + 6), (1300, jy + 16), (jx0, jy + 24)], P['wood2'])
    for k in range(9):
        x = jx0 + 6 + k * 52
        yy = jy - 8 * (x - jx0) / 420
        rect(cv, x - 3, yy - 46, 6, 50, P['wood3'])
        if k < 8:
            nx, ny = x + 52, jy - 8 * (x + 52 - jx0) / 420
            line(cv, [(x, yy - 44), (nx, ny - 44)], P['wood'], 4)
            line(cv, [(x, yy - 22), (nx, ny - 22)], P['wood'], 3)
            line(cv, [(x + 2, yy - 4), (nx - 2, ny - 42)], P['wood2'], 2.4)
    for k in range(24):  # plank ends on the fascia
        x = jx0 + 10 + k * 18
        yy = jy + 14 - 8 * (x - jx0) / 420
        line(cv, [(x, yy + 1), (x, yy + 9)], P['wood3'], 1.0, 0.6)
    # NZ flag on the jetty's corner post
    fx, fy = 900, jy - 150
    line(cv, [(fx - 2, fy - 2), (fx - 2, jy - 6)], P['wood3'], 2.6)
    F = P['flag']
    fw, fh = 54, 28
    rect(cv, fx, fy, fw, fh, F['blue'])
    with Clip(cv, path_of([(fx, fy), (fx + fw / 2, fy), (fx + fw / 2, fy + fh / 2), (fx, fy + fh / 2)])):
        line(cv, [(fx, fy), (fx + fw / 2, fy + fh / 2)], F['white'], 3.4)
        line(cv, [(fx + fw / 2, fy), (fx, fy + fh / 2)], F['white'], 3.4)
        line(cv, [(fx, fy), (fx + fw / 2, fy + fh / 2)], F['red'], 1.2)
        line(cv, [(fx + fw / 2, fy), (fx, fy + fh / 2)], F['red'], 1.2)
        rect(cv, fx + fw / 4 - 2.6, fy, 5.2, fh / 2, F['white'])
        rect(cv, fx, fy + fh / 4 - 2.6, fw / 2, 5.2, F['white'])
        rect(cv, fx + fw / 4 - 1.4, fy, 2.8, fh / 2, F['red'])
        rect(cv, fx, fy + fh / 4 - 1.4, fw / 2, 2.8, F['red'])
    for (sx, sy, r) in [(fx + 40, fy + 7, 2.2), (fx + 46, fy + 13, 2.0), (fx + 34, fy + 14, 2.0), (fx + 40, fy + 22, 2.4)]:
        circle(cv, sx, sy, r + 0.8, F['white'])
        circle(cv, sx, sy, r, F['red'])

    def person(x, yb, sc, body, pack, lamp=False):
        rect(cv, x - 2 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, P['person'][1])
        rect(cv, x + 0.4 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, P['person'][1])
        poly(cv, [(x - 3.4 * sc, yb - 8 * sc), (x - 2.8 * sc, yb - 18 * sc), (x + 2.8 * sc, yb - 18 * sc), (x + 3.4 * sc, yb - 8 * sc)], body)
        rrect(cv, x - 6.5 * sc, yb - 19 * sc, 4.5 * sc, 10 * sc, 1.2 * sc, pack)
        circle(cv, x, yb - 20.5 * sc, 2.5 * sc, P['skin'])
        if lamp and P['lamp']:
            circle(cv, x + 1.5 * sc, yb - 21.5 * sc, 3.2 * sc, P['lamp'], 0.2)
            circle(cv, x + 1.5 * sc, yb - 21.5 * sc, 1.2 * sc, P['lamp'])
    person(960, jy + 10, 2.6, P['person'][0], P['person'][2], lamp=True)
    person(1010, jy + 9, 2.4, P['person'][3], P['person'][1], lamp=True)
    person(1034, jy + 9, 1.7, P['person'][2], P['person'][0])
    # kea on the rail: olive parrot with a hooked beak and an orange underwing
    kx, ky = 1140, jy - 52
    cv.save()
    cv.translate(kx, ky)
    cv.scale(1.8, 1.8)
    cv.translate(-kx, -ky)
    oval(cv, kx, ky - 7, 8, 6, P['kea'])
    poly(cv, [(kx - 6, ky - 5), (kx - 16, ky + 2), (kx - 4, ky - 1)], P['kea2'])
    circle(cv, kx + 7, ky - 13, 4.4, P['kea'])
    curve(cv, [(kx + 10, ky - 14), (kx + 14, ky - 12), (kx + 12, ky - 8)], P['kea2'], 2.0)
    poly(cv, [(kx - 2, ky - 6), (kx - 8, ky - 2), (kx + 2, ky - 2)], P['kea_u'])
    cv.restore()
    # tree ferns and flax on the right bank behind the jetty
    tree_fern(1250, 690, 165, 4)
    flax(1196, 704, 70, 5)
    tx, ty = 1222, 526
    oval(cv, tx, ty, 7, 5, P['duck'] if not night else P['kea2'])
    circle(cv, tx + 6, ty - 5, 3.6, P['duck'] if not night else P['kea2'])
    circle(cv, tx + 6, ty, 1.6, P['duck_h'])
    poly(cv, [(tx - 6, ty + 1), (tx - 14, ty + 6), (tx - 5, ty + 4)], P['duck'] if not night else P['kea2'])
    line(cv, [(tx + 9, ty - 5), (tx + 13, ty - 4)], '#2a2a2a', 1.2)
    # a kahu (swamp harrier) gliding with wings in a shallow V, out of the title corner
    if not night:
        hx, hy = 760, 262
        poly(cv, [(hx - 26, hy - 6), (hx, hy), (hx + 26, hy - 6), (hx + 24, hy - 3), (hx, hy + 3), (hx - 24, hy - 3)], P['trunk2'])
    # glowworms (titiwai) on the left bank at night
    if night:
        gw = R(44)
        for _ in range(60):
            x, y = gw.uniform(0, 240), gw.uniform(680, 800)
            if y < 660 + x * 0.35:
                continue
            circle(cv, x, y, 1.0, '#7af0d8', 0.9)
            circle(cv, x, y, 3.0, '#7af0d8', 0.12)

    save(surf, out)
    return time.time() - t0


if __name__ == '__main__':
    mode, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(f'{mode} {out} {render(mode, out, w, h):.2f}s')
