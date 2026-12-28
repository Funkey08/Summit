"""Gouache storybook Everest from Kala Patthar (Khumbu, Nepal).
Usage: python everest.py <time: noon|night|dusk> <out.png> <width> <height>"""
import math
import sys
import time

from gouache import (Clip, R, blade, circle, curve, line, load_peak, mix, oval, paint, path_of, poly, rect,
                     ridge_points, rrect, save, sky_bands, smooth_path, spoly, surface)

PAL = {
    'noon': dict(
        sky=['#2f6cc4', '#3b79cb', '#4b87d2', '#5f97d9', '#78a8de', '#93b9e2'],
        sun='#fff6dc', cloud='#ffffff', cloud_sh='#d3def0', cloud_sh2='#b2c4e0',
        far='#a9bde0', far_snow='#eef3fb', far_sh='#8ea6d2',
        rock='#4a4458', rock2='#3b3648', snow='#ffffff', snow_sh='#c6d3ee', snow_sh2='#a8b8e0',
        nup='#6f7aa8', nup2='#5c6797', nup_snow='#e8eef9', nup_snow_sh='#b9c7e8',
        glacier='#b8bcc4', glacier2='#776d62', serac='#f2f6fc', serac_sh='#c5d2ea',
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
        glacier='#343c60', glacier2='#1e2238', serac='#8a98c6', serac_sh='#5e6c9c',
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
        glacier='#a690a6', glacier2='#664e62', serac='#f4d4d0', serac_sh='#c0a0c0',
        moraine='#86636c', moraine2='#72545e', moraine3='#5e4652', near='#4e3a44', near2='#40303a', near3='#342630',
        foot='#271d26', wall='#e0c2b6', wall_sh='#ad94a2', roof_blue='#4a6aa8', roof_green='#4a7a68', roof_red='#b0443a',
        window='#ffd27a', litw='#ffd27a', tent=['#f2c230', '#e8762c', '#d23a2c', '#3f78b8'],
        flags=['#3a6ab8', '#f6e8e0', '#d23a2c', '#3a8a5a', '#f2c230'], flag_a=1.0, string='#2a2028',
        yak='#2a1e22', yak2='#40302e', yak_white='#e8d2c8', load=['#c8483a', '#e0a840', '#3f6aa8'],
        person=['#c8382c', '#2d3a6a', '#d9a83f', '#3f7a5a'], skin='#b07a62', stupa='#f2ddd2', stupa_sh='#c0a6aa',
        gold='#e0a840', eye='#2a2030', star='#fff4d6', moon=None, glow='#ffd27a', grass='#7a5a52', grass2='#8a6a5a',
    ),
}



# Hand-traced skyline from references/everest/ref-1.jpg (Kala Patthar), in a 1280x820 frame, with poster
# licence: Everest + Nuptse enlarged about the summit so the dark pyramid is the focal point.
FAR = [(-20, 452), (60, 418), (150, 372), (225, 334), (300, 300), (345, 318), (395, 352), (448, 376), (492, 348),
       (526, 334), (566, 360), (610, 392)]
EVEREST = [(560, 330), (612, 258), (652, 222), (690, 190), (722, 166), (746, 148), (772, 168), (806, 196),
           (842, 230), (880, 266), (900, 300)]
SHOULDER = [(360, 540), (440, 474), (500, 420), (548, 360), (590, 300), (622, 268), (648, 262), (676, 280), (712, 306),
            (748, 330), (782, 360), (800, 392)]
NUPTSE = [(760, 486), (784, 420), (816, 366), (862, 330), (918, 306), (972, 290), (1022, 262), (1066, 228),
          (1104, 204), (1136, 194), (1166, 206), (1196, 222), (1232, 214), (1268, 230), (1310, 252)]


def ridge_y(ridge, x):
    for (x0, y0), (x1, y1) in zip(ridge, ridge[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / max(1e-6, x1 - x0)
    return None


def render(mode, out, OW, OH):
    t0 = time.time()
    P = PAL[mode]
    W = 1280.0
    Hs = OH * W / OW
    s = OW / W
    surf = surface(OW, OH)
    cv = surf.getCanvas()
    cv.scale(s, s)
    cv.translate(0, (Hs - 820) / 2)  # draw in a 1280x820 frame; the 16:10 wallpaper is a centred crop
    H = 820.0
    night = mode == 'night'
    litw = P['litw']
    base = 500

    # ------------------------------------------------------------- sky
    sky_bands(cv, W, H, P['sky'], 430, seed=5)
    if P['star']:
        sr = R(14)
        for _ in range(200 if night else 30):
            x, y = sr.uniform(0, W), sr.uniform(-10, 330 if night else 150)
            if x < W * 0.45 and y < H * 0.30 and sr.random() < 0.7:
                continue
            circle(cv, x, y, sr.choice([0.6, 0.8, 1.0, 1.3]) if night else 0.6, P['star'], 0.95 if night else 0.6)
    if P['moon']:
        mx, my = 1150, 92
        circle(cv, mx, my, 46, P['moon'], 0.06)
        circle(cv, mx, my, 34, P['moon'], 0.09)
        circle(cv, mx, my, 22, P['moon'])
        circle(cv, mx + 9, my - 6, 19, mix(P['sky'][0], P['moon'], 0.13))
    if P['sun']:
        circle(cv, 1150, 84, 30, P['sun'], 0.18)
        circle(cv, 1150, 84, 20, P['sun'])

    def closed(r, yb=base + 20):
        return path_of([(r[0][0], yb)] + r + [(r[-1][0], yb)])

    def spur(x0, yb, w, L, lit, shade):
        # one rock buttress: wide foot on the base band, tapering up to a blunt rounded top
        pts = [(x0 - w * 1.3, yb + 20), (x0 - w * 0.9, yb - L * 0.35), (x0 - w * 0.4, yb - L * 0.85), (x0 + w * 0.05, yb - L),
               (x0 + w * 0.5, yb - L * 0.8), (x0 + w * 0.95, yb - L * 0.3), (x0 + w * 1.4, yb + 20)]
        spoly(cv, pts, lit)
        spoly(cv, [(x0 + w * 0.05, yb - L), (x0 + w * 0.5, yb - L * 0.8), (x0 + w * 0.95, yb - L * 0.3), (x0 + w * 1.4, yb + 20),
                   (x0 + w * 0.2, yb + 20), (x0 + w * 0.12, yb - L * 0.5)], shade)

    # ------------------------------------------------------------- far: Changtse (Tibet), Lho La, Khumbutse
    fp = closed(FAR)
    cv.drawPath(fp, paint(P['far']))
    with Clip(cv, fp):
        fsn = [(x, y + 26 + 8 * math.sin(x / 31)) for x, y in FAR]
        poly(cv, FAR + fsn[::-1], P['far_snow'])
        # shade face right of Changtse's summit
        poly(cv, [(300, 300), (345, 318), (395, 352), (448, 376), (470, 520), (330, 520)], P['far_sh'], 0.55)

    # ------------------------------------------------------------- Everest's black pyramid (behind)
    ep = closed(EVEREST)
    cv.drawPath(ep, paint(P['rock']))
    with Clip(cv, ep):
        # shaded south-east face right of the summit fall line
        poly(cv, [(746, 148), (900, 300), (900, 520), (792, 520), (770, 300)], P['rock2'])
        # the Yellow Band: a pale marble stripe slanting across below the summit
        band = mix(P['rock'], '#c9a46a', 0.42 if not night else 0.2)
        band2 = mix(P['rock2'], '#c9a46a', 0.3 if not night else 0.14)
        yb = [(600, 262), (660, 238), (720, 222), (770, 226), (830, 244), (900, 262)]
        poly(cv, yb + [(x, y + 15 + 3 * math.sin(x / 17)) for x, y in yb[::-1]], band)
        with Clip(cv, path_of([(746, 148), (900, 300), (900, 520), (792, 520), (770, 300)])):
            poly(cv, yb + [(x, y + 15 + 3 * math.sin(x / 17)) for x, y in yb[::-1]], band2)
        # snow on ledges (cycle 5): ~9 long thin ledges in loose rows along the strata, low contrast
        # (30 short dashes read as confetti); the old rng draws are kept so later draws stay put
        er = R(8)
        for k in range(30):
            er.uniform(176, 320), er.uniform(640, 860), er.uniform(10, 26)
        lr8 = R(81)
        for row, y0 in enumerate([184, 206, 232, 258, 286, 312]):
            for j in range(2 if row < 4 else 1):
                half = (y0 - 148) * 0.95
                x0 = 746 + lr8.uniform(-half, half * 0.6) if j == 0 else 746 + lr8.uniform(-half * 0.2, half * 0.7)
                L = lr8.uniform(34, 62)
                yy = y0 + lr8.uniform(-4, 4)
                c = mix(P['snow'], P['rock'], 0.22) if x0 + L * 0.5 < 752 + (yy - 148) * 0.35 else mix(P['snow_sh'], P['rock2'], 0.25)
                top_e = [(x0 + L * t, yy + L * t * 0.3) for t in [i / 6 for i in range(7)]]
                bot_e = [(x, y + 2.6 * math.sin(math.pi * i / 6) ** 0.3) for i, (x, y) in enumerate(top_e)][::-1]
                spoly(cv, top_e + bot_e, c)
        # thin snow lip along the south-east ridge
        poly(cv, [(746, 148), (772, 168), (806, 196), (842, 230), (880, 266), (874, 268), (838, 236), (802, 202), (770, 174)], P['snow_sh'])
    # summit plume: a flat stepped banner blowing right (east)
    sx, sy = 746, 148
    pa = 0.85 if not night else 0.5
    spoly(cv, [(sx + 4, sy - 2), (sx + 60, sy - 8), (sx + 140, sy - 7), (sx + 230, sy + 2), (sx + 150, sy + 6), (sx + 70, sy + 8), (sx + 10, sy + 8)], P['cloud'], pa)
    spoly(cv, [(sx + 50, sy + 2), (sx + 130, sy), (sx + 200, sy + 4), (sx + 120, sy + 6)], P['cloud_sh'], pa)

    # ------------------------------------------------------------- West Shoulder (snowy, in front, left)
    wp = closed(SHOULDER)
    cv.drawPath(wp, paint(P['nup_snow']))
    with Clip(cv, wp):
        # shade face right of the shoulder top, stepped in two tones
        poly(cv, [(648, 262), (676, 280), (712, 306), (748, 330), (782, 360), (800, 392), (800, 520), (690, 520), (660, 340)], P['nup_snow_sh'])
        poly(cv, [(712, 306), (748, 330), (782, 360), (800, 392), (800, 520), (744, 520), (730, 380)], P['snow_sh2'])
        # rock spurs rising from the base (broad feet, blunt tops; never hanging drips)
        for x0, w, L in [(476, 40, 44), (600, 52, 64), (720, 38, 40)]:
            spur(x0, 456, w * 1.2, L * 0.55, mix(P['nup'], P['nup_snow_sh'], 0.35), mix(P['nup2'], P['nup_snow_sh'], 0.2))
        # lower rock skirt
        poly(cv, [(420, 452)] + [(x, 446 + 10 * math.sin(x / 29) + 8 * abs(math.sin(x / 13))) for x in range(430, 810, 10)] + [(810, 520), (420, 520)], P['nup'])

    # ------------------------------------------------------------- Khumbu Icefall out of the Western Cwm
    ice = [(768, 352), (800, 380), (836, 420), (880, 470), (900, 510), (700, 510), (724, 470), (752, 410)]
    spoly(cv, ice, P['serac_sh'])
    with Clip(cv, smooth_path(ice)):
        ir = R(19)
        for _ in range(130):
            x = ir.uniform(700, 900)
            y = ir.uniform(360, 510)
            w = 4 + (y - 360) / 150 * 8
            spoly(cv, [(x - w, y + w * 0.6), (x - w * 0.3, y - w * 0.6), (x + w * 0.5, y - w * 0.4), (x + w, y + w * 0.6)],
                  P['serac'] if ir.random() < 0.6 else P['serac_sh'])

    # ------------------------------------------------------------- Nuptse wall (nearest, right)
    npth = closed(NUPTSE, 540)
    cv.drawPath(npth, paint(P['nup_snow']))
    with Clip(cv, npth):
        # big shade face (west face, turned away from the light) stepped in two tones
        poly(cv, [(1136, 194), (1166, 206), (1196, 222), (1232, 214), (1268, 230), (1310, 252), (1310, 560), (1000, 560), (1060, 380)], P['nup_snow_sh'])
        poly(cv, [(1232, 214), (1268, 230), (1310, 252), (1310, 560), (1150, 560), (1190, 360)], P['snow_sh2'])
        # long, low-contrast ice flutes falling from the crest give the wall its structure (gouache pitfall: separate
        # buttress mounds read as haystacks), and the rock at the foot is a low ragged band with short broad spurs
        fl = R(61)
        for (xt, yt, xb, w) in [(890, 232, 846, 6), (1000, 208, 952, 8), (1090, 200, 1060, 7), (1200, 216, 1196, 6)]:
            yb = 452 - (xb - 760) * 0.06
            c = P['nup_snow_sh'] if xt < 1100 else P['snow_sh2']
            spoly(cv, [(xt - 1, yt), (xt + 1, yt), ((xt + xb) / 2 + w, (yt + yb) / 2), (xb + w * 1.4, yb), (xb - w * 1.4, yb),
                       ((xt + xb) / 2 - w, (yt + yb) / 2)], mix(c, P['nup2'], 0.25), 0.8)
        for x0, w, L in [(830, 34, 46), (930, 58, 82), (1040, 40, 56), (1150, 66, 96), (1262, 44, 64)]:
            spur(x0, 452 - (x0 - 760) * 0.06, w * 1.2, L * 0.36, mix(P['nup'], P['nup_snow_sh'], 0.3) if x0 < 1110 else mix(P['nup2'], P['snow_sh2'], 0.3),
                 P['nup2'] if x0 < 1110 else mix(P['nup2'], P['rock2'], 0.3))
        # rock base band with snow gullies
        nb = [(760, 470)] + [(x, 452 - (x - 760) * 0.06 + 10 * math.sin(x / 41) + 12 * abs(math.sin(x / 23))) for x in range(770, 1320, 10)]
        poly(cv, nb + [(1320, 560), (760, 560)], P['nup2'])

    # ------------------------------------------------------------- Khumbu Glacier trough
    gl = [(-20, 560), (200, 528), (420, 506), (640, 498), (900, 504), (1100, 520), (1300, 530), (1300, 600), (-20, 640)]
    spoly(cv, gl, P['glacier2'])
    gl2 = [(-20, 572), (240, 540), (480, 518), (700, 508), (900, 512), (1300, 540), (1300, 600), (-20, 640)]
    spoly(cv, gl2, P['glacier'])
    with Clip(cv, smooth_path(gl2)):
        ir = R(23)
        # medial moraines: two tapering rubble stripes curving down-glacier from the icefall foot
        for k, (y0, w0) in enumerate([(516, 11), (534, 9)]):
            top = [(x, y0 + (700 - x) * (0.07 + 0.02 * k) + 3 * math.sin(x / 61 + k)) for x in range(-20, 760, 20)]
            wid = [w0 * (0.4 + 0.6 * (760 - x) / 780) for x, _ in top]
            # a ragged rubble stripe (chain of flattened stones of two tones), not a ruled line
            mr = R(70 + k)
            for (x, y), w in zip(top, wid):
                for j in range(2):
                    xx = x + mr.uniform(-6, 10)
                    oval(cv, xx, y + w * 0.5 + mr.uniform(-1.5, 1.5), w * mr.uniform(0.9, 1.6), w * mr.uniform(0.35, 0.6),
                         P['moraine3'] if mr.random() < 0.6 else P['moraine2'])
        # lateral moraine crest along the near edge, lit top
        rb = R(57)
        for _ in range(60):  # rubble on the ice (cycle 5: only the paler stones; the dark ones read as spots)
            x = rb.uniform(0, 1280)
            y = rb.uniform(512, 585) - x * 0.03
            rx, ry = rb.uniform(2.5, 6), rb.uniform(1.2, 2.4)
            if rb.random() < 0.6:
                oval(cv, x, y, rx, ry, P['glacier2'])
        for (x, y, w) in [(140, 562, 22), (420, 540, 16), (980, 536, 20)]:  # meltwater pools
            oval(cv, x, y, w, 3.6, P['serac_sh'])
            oval(cv, x - 3, y - 1, w * 0.6, 1.6, P['serac'])
        lat = [(x, 590 - x * 0.04 + 4 * math.sin(x / 47)) for x in range(-20, 1320, 20)]
        poly(cv, lat + [(1320, 660), (-20, 660)], P['moraine2'])
        poly(cv, lat + [(x, y + 5) for x, y in lat[::-1]], P['moraine'])
        # penitente ridges down the glacier centre, grouped in clusters (not one even row)
        for cxg, n in [(200, 9), (330, 12), (470, 8), (600, 14), (760, 10)]:
            for k in range(n):
                x = cxg + ir.uniform(-46, 46)
                y = 548 - (x - 200) * 0.05 + ir.uniform(-6, 6)
                w = ir.uniform(7, 15)
                h = ir.uniform(4, 9)
                spoly(cv, [(x - w / 2, y), (x - w * 0.3, y - h), (x + w * 0.2, y - h * 1.1), (x + w / 2, y)], P['serac'])
                spoly(cv, [(x + w * 0.05, y - h * 0.9), (x + w * 0.2, y - h * 1.1), (x + w / 2, y), (x + w * 0.1, y)], P['serac_sh'])
        # Base Camp: a cluster of coloured tents at the icefall foot
        for k in range(34):
            x = 690 + ir.uniform(0, 140)
            y = 520 + ir.uniform(0, 16)
            c = ir.choice(P['tent'])
            poly(cv, [(x - 4, y), (x, y - 4.5), (x + 4, y)], c)
            if night and ir.random() < 0.5:
                circle(cv, x, y - 2, 4, P['glow'], 0.25)

    # ------------------------------------------------------------- Gorak Shep: sandy flat, frozen pond, lodges
    flat = [(-20, 640), (300, 600), (620, 588), (900, 592), (1300, 604), (1300, 700), (-20, 700)]
    spoly(cv, flat, P['moraine'])
    spoly(cv, [(560, 618), (700, 606), (860, 610), (900, 622), (760, 632), (600, 632)], P['serac_sh'])
    spoly(cv, [(600, 620), (700, 612), (820, 614), (760, 626), (640, 627)], P['serac'], 0.7)
    rr = R(31)
    for _ in range(36):
        x = rr.uniform(0, W)
        y = rr.uniform(600, 660)
        spoly(cv, [(x - 7, y + 2), (x - 2, y - 4), (x + 6, y - 3), (x + 8, y + 2)], rr.choice([P['moraine2'], P['moraine3']]))

    def lodge(x, yb, w, h, roof, floors=1):
        # stone lodge: pale rendered wall, shade side, window rows, low-pitched tin roof
        rect(cv, x, yb - h, w, h, P['wall'])
        rect(cv, x + w * 0.72, yb - h, w * 0.28, h, P['wall_sh'])
        for f in range(floors):
            n = max(2, int(w / 13))
            for i in range(n):
                wx = x + 5 + i * (w * 0.72 - 6) / n
                rect(cv, wx, yb - h + 5 + f * (h / floors), 5.5, 5, litw or P['window'])
        rect(cv, x + w * 0.35, yb - 11, 6, 11, P['eye'])
        poly(cv, [(x - 4, yb - h), (x + 6, yb - h - 11), (x + w - 6, yb - h - 11), (x + w + 4, yb - h)], roof)
        rect(cv, x - 4, yb - h - 1.5, w + 8, 2, mix(roof, '#000000', 0.3))
        if night:
            rect(cv, x - 6, yb - 1, w + 12, 3, P['glow'], 0.18)

    # lodge cluster on the flat (blue/green tin roofs), consistent scale
    for (x, yb, w, h, roof, fl) in [(900, 626, 74, 34, P['roof_blue'], 2), (984, 622, 52, 24, P['roof_green'], 1),
                                    (1046, 628, 86, 36, P['roof_blue'], 2), (1142, 622, 48, 22, P['roof_red'], 1),
                                    (1196, 630, 70, 30, P['roof_green'], 2)]:
        lodge(x, yb, w, h, roof, fl)
    # stone walls of the yak pens beside the lodges
    for k in range(9):
        rrect(cv, 870 - k * 14, 630 + k * 0.6, 12, 6, 2, P['moraine3'] if k % 2 else P['moraine2'])

    # ------------------------------------------------------------- Kala Patthar crest (raised, dark, near)
    nr = R(41)
    crest = [(-20, H + 10), (-20, 600), (80, 584), (190, 592), (300, 616), (420, 650), (560, 672), (720, 680),
             (880, 676), (1010, 662), (1130, 648), (1220, 640), (1300, 636), (1300, H + 10)]
    spoly(cv, crest, P['near'])
    with Clip(cv, smooth_path(crest)):
        for _ in range(60):  # angular gneiss blocks, two tones (lit top, shade body)
            x = nr.uniform(-20, W)
            y = nr.uniform(590, 720)
            w = nr.uniform(20, 56)
            h = w * nr.uniform(0.35, 0.6)
            poly(cv, [(x, y + h), (x + w * 0.1, y + h * 0.2), (x + w * 0.55, y), (x + w, y + h * 0.4), (x + w * 0.9, y + h)], P['near2'])
            poly(cv, [(x + w * 0.1, y + h * 0.2), (x + w * 0.55, y), (x + w * 0.6, y + h * 0.5), (x + w * 0.2, y + h * 0.6)], mix(P['near'], P['moraine'], 0.5))
        for _ in range(18):
            x = nr.uniform(0, W)
            y = nr.uniform(690, 725)
            for j in range(4):
                blade(cv, x + j * 2.6 - 4, y, nr.uniform(5, 10), nr.uniform(-3, 3), 1.6, P['grass'] if j % 2 else P['grass2'])
        # calm foot: one soft-edged darker step (no ruled stripe)
        spoly(cv, [(-20, 748), (300, 740), (700, 746), (1000, 738), (1300, 744), (1300, H + 20), (-20, H + 20)], P['near3'])

    # trail across the crest

    def yak(x, yb, sc, flip=1, white=False):
        c = P['yak_white'] if white else P['yak']
        f = flip
        for lx2 in (-6, -3, 4, 7):
            line(cv, [(x + lx2 * sc * f, yb - 6 * sc), (x + lx2 * sc * f, yb)], c, 1.8 * sc)
        spoly(cv, [(x - 10 * sc * f, yb - 5 * sc), (x - 10 * sc * f, yb - 12 * sc), (x - 2 * sc * f, yb - 15 * sc), (x + 8 * sc * f, yb - 14 * sc),
                   (x + 10 * sc * f, yb - 6 * sc), (x, yb - 3 * sc)], c)
        for k in range(7):
            xx = x + (-9 + k * 3) * sc
            poly(cv, [(xx - 1.5 * sc, yb - 6 * sc), (xx + 1.5 * sc, yb - 6 * sc), (xx, yb - 2 * sc)], c)
        oval(cv, x + 12 * sc * f, yb - 10 * sc, 3.6 * sc, 3 * sc, c)
        curve(cv, [(x + 11 * sc * f, yb - 12 * sc), (x + 9 * sc * f, yb - 16 * sc), (x + 12 * sc * f, yb - 17 * sc)], P['yak_white'] if not white else P['yak2'], 1.0 * sc)
        rrect(cv, x - 6 * sc, yb - 19 * sc, 12 * sc, 6 * sc, 1.5 * sc, P['load'][int(x) % 3])
        rect(cv, x - 6 * sc, yb - 15 * sc, 12 * sc, 1.4 * sc, P['load'][(int(x) + 1) % 3])

    def person(x, yb, sc, body, pack=None, lamp=False):
        rect(cv, x - 2 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, P['person'][1])
        rect(cv, x + 0.4 * sc, yb - 9 * sc, 1.8 * sc, 9 * sc, P['person'][1])
        poly(cv, [(x - 3.4 * sc, yb - 8 * sc), (x - 2.8 * sc, yb - 18 * sc), (x + 2.8 * sc, yb - 18 * sc), (x + 3.4 * sc, yb - 8 * sc)], body)
        if pack:
            rrect(cv, x - 6.5 * sc, yb - 19 * sc, 4.5 * sc, 10 * sc, 1.2 * sc, pack)
        circle(cv, x, yb - 20.5 * sc, 2.5 * sc, P['skin'])
        oval(cv, x, yb - 22.6 * sc, 3 * sc, 1.6 * sc, body)
        if lamp:
            circle(cv, x + 1.5 * sc, yb - 21.5 * sc, 3.2 * sc, P['glow'], 0.2)
            circle(cv, x + 1.5 * sc, yb - 21.5 * sc, 1.2 * sc, P['glow'])

    def flag_string(p0, p1, sag, n, sc=1.0):
        pts2 = []
        for i in range(n + 1):
            t = i / n
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + (p1[1] - p0[1]) * t + sag * 4 * t * (1 - t)
            pts2.append((x, y))
        curve(cv, pts2, P['string'], 1.1)
        for i in range(1, n):
            x, y = pts2[i]
            c = P['flags'][i % 5]
            w = 13 * sc
            h = 15 * sc
            poly(cv, [(x - w / 2, y), (x + w / 2, y + 0.5), (x + w / 2 + 1, y + h), (x - w / 2 + 1, y + h - 0.5)], c, P['flag_a'])

    # cairn on the high point (left), wrapped in prayer flags
    cx0, cy0 = 120, 596
    blocks = [(96, 22), (78, 20), (60, 18), (44, 16), (28, 13)]
    yy = cy0 + 6
    for k, (w, h) in enumerate(blocks):
        yy -= h
        rrect(cv, cx0 - w / 2 + (k % 2) * 4, yy, w, h, 5, P['near2'] if k % 2 else mix(P['near'], P['moraine'], 0.5))
    pole_top = (cx0 + 3, cy0 - 170)
    line(cv, [(cx0 + 3, yy + 4), pole_top], P['string'], 2.6)
    flag_string(pole_top, (560, 668), 60, 18)
    flag_string(pole_top, (-20, 560), 30, 7)
    flag_string((cx0 + 3, cy0 - 120), (380, 640), 30, 10)
    # chorten with painted eyes on the right shoulder of the crest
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
    chorten(1160, 652, 2.0)
    flag_string((1160, 532), (1300, 600), 22, 7)
    flag_string((1160, 532), (900, 690), 26, 10)
    for k in range(6):  # mani stones
        x = 1040 + k * 20
        rrect(cv, x, 662 + (k % 2), 17, 10, 3, P['stupa_sh'] if k % 2 else P['near2'])
    # near life: a yak train with its herder and trekkers on the crest trail (big enough to read)
    for k, x in enumerate([560, 628, 696]):
        yak(x, 716 - k, 2.6, white=(k == 1))
    person(752, 716, 2.3, P['person'][0], P['load'][1], lamp=night)
    person(330, 706, 2.5, P['person'][3], P['person'][2], lamp=night)
    person(372, 708, 2.4, P['person'][2], P['person'][0], lamp=night)
    if not night:
        for (x, y) in [(470, 250), (505, 268)]:
            curve(cv, [(x - 9, y), (x - 3, y - 4), (x, y), (x + 3, y - 4), (x + 9, y)], P['near3'], 1.8)

    save(surf, out)
    return time.time() - t0


if __name__ == '__main__':
    mode, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(f'{mode} {out} {render(mode, out, w, h):.2f}s')
