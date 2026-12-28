"""Gouache storybook Kilimanjaro from the Amboseli plain (Kenya side, looking south).
Kibo's flat-topped dome is traced from the Moshi ridge data, mirrored because Amboseli looks from the
opposite side (the long Shira shoulder falls to the right, Mawenzi stands to the left).
Usage: python kilimanjaro.py <time: noon|night|dusk> <out.png> <width> <height>"""
import math
import sys
import time

from gouache import (Clip, R, blade, circle, curve, line, load_peak, mix, oval, paint, path_of, poly, rect,
                     ridge_points, rrect, save, sky_bands, smooth_path, spoly, surface)

PAL = {
    'noon': dict(
        sky=['#4a86cf', '#5b94d5', '#6ea2da', '#84b1de', '#9cc0e2', '#b6cfe4'],
        sun='#fff6dc', cloud='#ffffff', cloud_sh='#d6e0ee', cloud_sh2='#b7c6df',
        kibo='#7f8fbf', kibo2='#6e7eb0', kibo_sh='#5f6ea0', ice='#ffffff', ice_sh='#d0dbef', maw='#5d6a98', maw2='#4d5986',
        far='#a9b9cf', plain=['#d9c48e', '#cdb47c', '#c0a56c', '#b2955e'], dust='#e6d6a8',
        swamp='#7da0c8', swamp2='#6a8fba', reed='#7f9b4a', reed2='#94ae58',
        acacia='#4f6b3a', acacia2='#3e5830', acacia3='#64804a', trunk='#5a4030', trunk2='#46301f',
        ele='#7d7577', ele2='#666062', ele3='#57514f', tusk='#f4ecd8', gir='#d8a24f', gir_sp='#8a5a2c',
        zebra='#f6f1e6', zstripe='#28232a', shuka='#c8322c', shuka2='#e04a3a', skin='#5a3a2c', bead='#f2c230',
        hut='#b58a5c', hut2='#9a7048', thatch='#c9a76a', boma='#8a6a48', car='#8f8f5e', car2='#6f6f48', tent='#efe6d2',
        foot='#8f7848', grass='#c9b070', grass2='#a8904f', bird='#ffffff', star=None, moon=None, glow=None, window=None,
    ),
    'night': dict(
        sky=['#0c1230', '#111a3a', '#172245', '#1d2a50', '#24335b', '#2c3d66'],
        sun=None, cloud='#6b79aa', cloud_sh='#4b588a', cloud_sh2='#37436f',
        kibo='#4a5590', kibo2='#424c86', kibo_sh='#38417a', ice='#e2e9f8', ice_sh='#a8b5dc', maw='#3a4478', maw2='#2e376a',
        far='#263258', plain=['#2a3050', '#252b49', '#212642', '#1c213b'], dust='#323a5c',
        swamp='#34477a', swamp2='#2b3d6e', reed='#1c2640', reed2='#222d4a',
        acacia='#121a2e', acacia2='#0e1526', acacia3='#172038', trunk='#141024', trunk2='#100c1c',
        ele='#161a2e', ele2='#121528', ele3='#0e1122', tusk='#9aa2c2', gir='#3a3550', gir_sp='#2a2640',
        zebra='#8e95b5', zstripe='#1a1a2c', shuka='#5a2a3e', shuka2='#6e3044', skin='#2a2030', bead='#6a6040',
        hut='#33304a', hut2='#2a2740', thatch='#3e3a55', boma='#262238', car='#2e3346', car2='#252a3c', tent='#6a6f8e',
        foot='#151a30', grass='#2e3452', grass2='#262c48', bird='#9aa2c2', star='#fff4d6', moon='#fff1cf', glow='#ffc163', window='#ffcf6e',
    ),
    'dusk': dict(
        sky=['#3e4a8e', '#6a5fa0', '#a26c9a', '#d9848a', '#f0a37c', '#f7c486'],
        sun='#ffe1a8', cloud='#f9c7a0', cloud_sh='#d99596', cloud_sh2='#b07c92',
        kibo='#9a7aa6', kibo2='#866c9c', kibo_sh='#6f5d8e', ice='#ffe0d2', ice_sh='#d6b0c4', maw='#6a5486', maw2='#5a4878',
        far='#b08aa4', plain=['#d49a6e', '#c08460', '#a87056', '#8e5c4c'], dust='#e8b088',
        swamp='#e3a08e', swamp2='#c68a8c', reed='#6a5a4a', reed2='#7a6a52',
        acacia='#3a2c3e', acacia2='#2e2234', acacia3='#4a3848', trunk='#2e2028', trunk2='#241820',
        ele='#5a4652', ele2='#4c3a48', ele3='#40303e', tusk='#f2dccb', gir='#b8744a', gir_sp='#6a3a2c',
        zebra='#f2dcd0', zstripe='#2a2028', shuka='#c8322c', shuka2='#e04a3a', skin='#4a2e2a', bead='#f2c230',
        hut='#9a6a54', hut2='#7a5244', thatch='#b8865e', boma='#6a4a3e', car='#7a6a58', car2='#5e5046', tent='#f2d8c4',
        foot='#5a3e38', grass='#b07a58', grass2='#90604a', bird='#fff0e0', star='#fff4d6', moon=None, glow='#ffc163', window='#ffd27a',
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
    hz = H * 0.60   # plain horizon

    # ------------------------------------------------------------- sky
    sky_bands(cv, W, H, P['sky'], hz - 40, seed=3)
    if P['star']:
        sr = R(13)
        for _ in range(180 if night else 30):
            x, y = sr.uniform(0, W), sr.uniform(0, H * (0.5 if night else 0.22))
            if x < W * 0.45 and y < H * 0.30 and sr.random() < 0.7:
                continue
            circle(cv, x, y, sr.choice([0.6, 0.8, 1.0, 1.3]) if night else 0.6, P['star'], 0.95 if night else 0.6)
    if P['moon']:
        mx, my = 1120, 95
        circle(cv, mx, my, 46, P['moon'], 0.06)
        circle(cv, mx, my, 34, P['moon'], 0.09)
        circle(cv, mx, my, 22, P['moon'])
        circle(cv, mx + 9, my - 6, 19, mix(P['sky'][0], P['moon'], 0.13))
    if P['sun']:
        sy0 = 70 if mode == 'noon' else hz - 150
        sx0 = 1120 if mode == 'noon' else 1180
        circle(cv, sx0, sy0, 32, P['sun'], 0.18)
        circle(cv, sx0, sy0, 21, P['sun'])

    # ------------------------------------------------------------- Kibo (mirrored Moshi ridge) and Mawenzi
    d = load_peak('kilimanjaro')
    rp = ridge_points(d, W, H, 0.5, 0.10, hz + 10, kx=0.74)
    kx_center = 0.5 * W
    rp = [(2 * kx_center - x, y) for x, y in rp][::-1]
    # shift so the summit sits at ~60% width
    top = min(rp, key=lambda p: p[1])
    dx = 0.62 * W - top[0]
    pts = [(x + dx, min(y, hz + 10)) for x, y in rp if -60 < x + dx < W + 60]
    pts = [(-80, pts[0][1])] + pts + [(W + 80, pts[-1][1])]
    sx, sy = 0.62 * W, top[1]
    # the long eastern shoulder falls away steadily toward Mawenzi (keeps the title corner open)
    pts = [(x, max(y, sy + (sx - x - 120) * 0.62 + 6) if x < sx - 120 else y) for x, y in pts]
    # Kibo from Amboseli (references/kilimanjaro): a long, almost level summit plateau with gentle shoulders.
    # Hand-traced profile in frame px (poster licence: enlarged); replaces the data ridge's narrow summit.
    KIBO = [(-80, hz - 70), (40, hz - 104), (160, hz - 146), (280, hz - 196), (400, hz - 250), (500, hz - 300),
            (580, hz - 338), (640, hz - 360), (700, hz - 368), (760, hz - 372), (800, hz - 376), (850, hz - 373),
            (900, hz - 370), (950, hz - 364), (1000, hz - 352), (1060, hz - 330), (1130, hz - 300), (1210, hz - 268),
            (1300, hz - 236), (1380, hz - 210)]
    pts = []
    for (x0, y0), (x1, y1) in zip(KIBO, KIBO[1:]):
        for k in range(10):
            u = k / 10
            pts.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * (3 * u * u - 2 * u * u * u) + 1.5 * math.sin((x0 + (x1 - x0) * u) / 11)))
    pts.append(KIBO[-1])
    sx, sy = 800.0, hz - 376
    # Mawenzi drawn later, in front of Kibo's eastern shoulder
    mpath = path_of([(pts[0][0], hz + 20)] + pts + [(pts[-1][0], hz + 20)])
    cv.drawPath(mpath, paint(P['kibo']))
    with Clip(cv, mpath):
        for k, yy in enumerate([sy + 70, sy + 130]):
            bp = [(x, yy + 6 * math.sin(x / 80 + k) + 0.00008 * (x - sx) ** 2) for x in range(-40, 1340, 10)]
            poly(cv, [(-40, H)] + bp + [(1340, H)], [P['kibo2'], P['kibo_sh']][k])
        # (no hard terminator: the dome is lit from above, stepped bands carry the form)
        # shade face: the right-hand (south-east) flank turned from the light, a blunt spur-shaped terminator
        poly(cv, [(sx + 60, sy - 40), (sx + 120, sy + 30), (sx + 150, sy + 110), (sx + 230, sy + 170), (sx + 300, sy + 260),
                  (W + 80, sy + 280), (W + 80, sy - 40)], mix(P['kibo_sh'], P['kibo2'], 0.3))
        # icefields: a calm white crown along the rim, its lower edge in a few flat steps (no fingers)
        def cap_y(x, d0):
            dd = (x - sx) / 230
            return sy + d0 + 34 * dd * dd
        # broad blunt tongues (cosine bumps, depth well under half their width): the Southern Icefields
        tongues = [(-190, 70, 16), (-80, 60, 20), (30, 80, 24), (150, 66, 16)]
        edge = []
        for x in range(int(sx - 250), int(sx + 271), 5):
            dlt = 0.0
            for tc, tw, tdp in tongues:
                u = (x - sx - tc) / (tw / 2)
                if abs(u) < 1:
                    dlt += tdp * (0.5 + 0.5 * math.cos(math.pi * u))
            edge.append((x, cap_y(x, 20) + dlt))
        # end the crown on the right with a short, even taper to the skyline (no long thin sliver)
        def sky_at(x):
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                if xa <= x <= xb:
                    return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
            return pts[-1][1]
        x_end, x_t0 = sx + 230, sx + 170
        edge = [(x, y) if x < x_t0 else (x, min(y, sky_at(x) + max(0.0, (y - sky_at(x))) * max(0.0, (x_end - x) / (x_end - x_t0))))
                for x, y in edge if x <= x_end]
        xl0, xl1 = sx - 250, sx - 190  # same taper on the left end
        edge = [(x, y) if x > xl1 else (x, min(y, sky_at(x) + max(0.0, (y - sky_at(x))) * max(0.0, (x - xl0) / (xl1 - xl0))))
                for x, y in edge]
        icep = path_of([(sx - 250, sy - 30)] + edge + [(sx + 232, sy - 30)])
        cv.drawPath(icep, paint(P['ice']))
        with Clip(cv, icep):
            poly(cv, [(sx + 60, sy - 40), (sx + 120, sy + 30), (sx + 150, sy + 110), (sx + 300, sy + 110), (sx + 300, sy - 40)], P['ice_sh'])
    # Mawenzi, jagged, standing left of Kibo above its eastern shoulder
    maw = [(40, hz - 70), (110, hz - 118), (150, hz - 146), (220, hz - 180), (262, hz - 208), (276, hz - 228), (290, hz - 214), (304, hz - 236), (318, hz - 218),
           (334, hz - 230), (352, hz - 204), (400, hz - 182), (460, hz - 164), (520, hz - 140), (590, hz - 108), (660, hz - 84)]
    maw = maw + [(660, hz), (40, hz)]
    poly(cv, maw, P['maw'])
    with Clip(cv, path_of(maw)):
        poly(cv, [(304, hz - 238), (326, hz - 190), (390, hz - 160), (520, hz - 130), (700, hz - 60), (700, hz - 300)], P['maw2'])
        for (x, y) in [(276, hz - 224), (304, hz - 232), (334, hz - 226)]:
            spoly(cv, [(x - 4, y + 3), (x, y - 3), (x + 5, y + 4), (x + 1, y + 9)], P['ice_sh'])
    if False:
        ice = []
        for x in range(int(sx - 210), int(sx + 230), 4):
            dd = (x - sx) / 220
            yy = sy + 10 + 22 * dd * dd + 8 * abs(math.sin(x / 13)) + 18 * max(0, math.sin(x / 31)) ** 3
            ice.append((x, yy))
        poly(cv, [(sx - 210, sy - 30)] + ice + [(sx + 230, sy - 30)], P['ice'])
        with Clip(cv, path_of([(sx - 210, sy - 30)] + ice + [(sx + 230, sy - 30)])):
            poly(cv, [(sx - 210, sy - 30), (sx - 60, sy - 30), (sx - 100, sy + 60), (sx - 210, sy + 60)], P['ice_sh'])
            for k in range(6):
                x0 = sx - 160 + k * 60
                rect(cv, x0, sy + 2, 3, 30, P['ice_sh'])
        # glacier tongues lower down
        for (x0, w, h) in [(sx - 120, 14, 40), (sx - 40, 10, 34), (sx + 60, 16, 46), (sx + 140, 12, 30)]:
            spoly(cv, [(x0 - w, sy + 18), (x0 + w, sy + 20), (x0 + w * 0.3, sy + 18 + h), (x0 - w * 0.4, sy + 18 + h * 0.8)], P['ice_sh'])

    # cloud belt wrapping the mountain's waist (stepped flat cumulus row)
    def cloud(x, y, sc, seed=0, tones=None):
        t = tones or [P['cloud'], P['cloud_sh'], P['cloud_sh2']]
        lr = R(seed)
        n = lr.randint(4, 7)
        lobes = []
        for k in range(n):
            f = k / (n - 1)
            lobes.append((-46 + 92 * f + lr.uniform(-5, 5), -4 - 14 * math.sin(f * math.pi) + lr.uniform(-4, 4), 12 + 12 * math.sin(f * math.pi) + lr.uniform(-3, 4)))
        cv.drawPath(smooth_path([(x - 58 * sc, y + 6 * sc), (x - 50 * sc, y - 4 * sc), (x + 50 * sc, y - 4 * sc),
                                 (x + 62 * sc, y + 6 * sc), (x, y + 9 * sc)]), paint(t[2]))
        for dx2, dy, r in lobes:
            circle(cv, x + dx2 * sc, y + dy * sc + 2 * sc, r * sc, t[1])
        for dx2, dy, r in lobes:
            circle(cv, x + dx2 * sc - 3 * sc, y + dy * sc - 2 * sc, r * sc * 0.82, t[0])
        rect(cv, x - 58 * sc, y + 4 * sc, 120 * sc, 6 * sc, t[2])
    cb = hz - 80
    cr = R(5)
    # broken belt: back wisps in the shade tone, then varied front cumulus with gaps where the flank shows
    for i in range(9):
        x = 20 + i * 150 + cr.uniform(-30, 30)
        cloud(x, cb - 18 + cr.uniform(-10, 4), cr.uniform(0.55, 0.85), seed=50 + i, tones=[P['cloud_sh'], P['cloud_sh2'], P['cloud_sh2']])
    xs = [-30, 80, 230, 330, 520, 640, 760, 930, 1040, 1200, 1300]
    for i, x in enumerate(xs):
        cloud(x + cr.uniform(-15, 15), cb + cr.uniform(-4, 12), cr.uniform(0.75, 1.5), seed=i)
    spoly(cv, [(-30, cb + 4)] + [(x, cb + 6 + 5 * math.sin(x / 70) + 4 * math.sin(x / 23)) for x in range(0, 1320, 30)] + [(1320, cb + 4), (1320, hz - 20), (-30, hz - 20)], P['cloud_sh2'])
    # a lower billowed tier in front (lobes of three sizes, lit tops), so the belt base is not one flat band
    lr2 = R(61)
    x = -40
    while x < W + 40:
        r = lr2.choice([12, 16, 22, 30])
        y = cb + 32 + lr2.uniform(-8, 6) - (r - 16) * 0.3
        circle(cv, x, y + 3, r, P['cloud_sh2'])
        circle(cv, x - r * 0.15, y, r * 0.86, P['cloud_sh'])
        x += r * lr2.uniform(1.1, 1.5)
    rect(cv, -30, cb + 34, W + 60, hz - 20 - (cb + 34), P['cloud_sh'])
    cloud(980, 200, 0.7, seed=91)
    cloud(330, 150, 0.45, seed=92)

    # far savanna band and the horizon tree line
    rect(cv, 0, hz - 26, W, 40, P['far'])
    tr = R(7)
    x = -10
    while x < W + 10:
        if tr.random() < 0.55:
            w = tr.uniform(8, 18)
            oval(cv, x, hz - 24, w, 3.2, P['acacia3'] if not night else P['acacia'])
            line(cv, [(x, hz - 24), (x, hz - 14)], P['trunk'], 0.8)
        x += tr.uniform(14, 40)
    # plain in stepped bands whose edges wander (two waves of their own) instead of ruled stripes
    pb = [hz - 14, hz + 18, hz + 58, hz + 110]
    for i, c in enumerate(P['plain']):
        a1, p1, a2, p2 = 2 + 3 * i, 150 + 70 * i, 1.5 + i, 47 + 9 * i
        if i == 0:  # (cycle 5) a wandering near edge so the far blue savanna strip is not a ruled band
            a1, p1, a2, p2 = 6, 97, 3, 41
        edge = [(x, pb[i] + a1 * math.sin(x / p1 + i * 1.7) + a2 * math.sin(x / p2 + i)) for x in range(-20, 1340, 20)]
        spoly(cv, [(-20, H + 10)] + edge + [(1320, H + 10)], c)
    # break the bands: darker grass swales and pale dry pans as soft patches of different sizes, a few per band
    pr = R(41)
    for (cx, cy, rx, ry, k) in [(120, hz + 40, 130, 7, 2), (900, hz + 66, 170, 8, 3), (300, hz + 132, 220, 12, 3),
                                (1040, hz + 140, 180, 11, 1), (640, hz + 190, 260, 14, 2), (160, hz + 205, 150, 10, 4),
                                (1150, hz + 236, 170, 12, 3), (720, hz + 12, 120, 4, 1)]:
        c = P['plain'][min(3, k)] if k != 1 else mix(P['plain'][2], P['dust'], 0.35)
        if k == 4:  # a darker grassy swale in the near band
            c = mix(P['plain'][3], P['grass2'], 0.35)
        pts = []
        for j in range(14):
            a = j / 14 * 2 * math.pi
            rr = 1 + 0.18 * math.sin(3 * a + cx) + 0.1 * math.sin(5 * a + cy) + pr.uniform(-0.08, 0.08)
            pts.append((cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a)))
        spoly(cv, pts, c)

    # Amboseli swamp with reeds and the mountain's partial reflection
    sw = [(380, hz + 30), (520, hz + 22), (760, hz + 20), (980, hz + 26), (1100, hz + 36), (980, hz + 52), (700, hz + 58), (480, hz + 52)]
    swp = smooth_path(sw)
    cv.drawPath(swp, paint(P['swamp']))
    with Clip(cv, swp):
        rk = [(x, hz + 22 + (hz + 10 - y) * 0.12) for x, y in pts]
        poly(cv, [(pts[0][0], hz + 18)] + rk + [(pts[-1][0], hz + 18)], P['swamp2'])
        rect(cv, 0, hz + 22, W, 2, P['cloud'], 0.5)
        for k in range(14):
            rr2 = R(100 + k)
            rrect(cv, rr2.uniform(400, 1050), rr2.uniform(hz + 26, hz + 54), rr2.uniform(14, 50), 1.2, 0.6, P['cloud_sh'], 0.6)
    gr = R(9)
    for _ in range(60):
        x = gr.uniform(380, 1100)
        y = hz + gr.uniform(20, 58)
        for j in range(3):
            blade(cv, x + j * 2, y + 4, gr.uniform(4, 9), gr.uniform(-2, 2), 1.4, P['reed'] if j % 2 else P['reed2'])
    # green marsh fringe where the swamp spills onto the plain (Amboseli's spring-fed swamps)
    marsh = mix(P['reed'], P['plain'][1], 0.45)
    for (cx, cy, rx, ry) in [(360, hz + 44, 60, 6), (1110, hz + 40, 70, 5), (720, hz + 64, 150, 6)]:
        spoly(cv, [(cx - rx, cy), (cx - rx * 0.5, cy - ry), (cx + rx * 0.4, cy - ry * 0.8), (cx + rx, cy), (cx + rx * 0.3, cy + ry),
                   (cx - rx * 0.6, cy + ry * 0.8)], marsh)
    # game trails: thin dusty paths meandering to the water, narrowing with distance, soft (not ruled lines)
    for pts, w in [([(-20, hz + 186), (70, hz + 170), (150, hz + 160), (210, hz + 138), (290, hz + 124), (340, hz + 100),
                     (400, hz + 84), (430, hz + 60)], 2.4),
                   ([(1300, hz + 160), (1230, hz + 150), (1160, hz + 124), (1100, hz + 116), (1050, hz + 92), (1010, hz + 62)], 2.2)]:
        curve(cv, pts, P['dust'], w, 0.75)

    # ------------------------------------------------------------- animals and people
    def elephant(x, yb, sc, flip=1, calf=False):
        f = flip
        # legs
        for lx in (-10, -4, 6, 11):
            rrect(cv, x + lx * sc * f - 2.4 * sc, yb - 11 * sc, 4.8 * sc, 11 * sc, 1.2 * sc, P['ele2'] if lx in (-4, 11) else P['ele'])
        # body
        spoly(cv, [(x - 15 * sc * f, yb - 10 * sc), (x - 15 * sc * f, yb - 20 * sc), (x - 6 * sc * f, yb - 27 * sc), (x + 8 * sc * f, yb - 27 * sc),
                   (x + 15 * sc * f, yb - 20 * sc), (x + 14 * sc * f, yb - 10 * sc), (x, yb - 8 * sc)], P['ele'])
        spoly(cv, [(x - 14 * sc * f, yb - 12 * sc), (x, yb - 9 * sc), (x + 14 * sc * f, yb - 11 * sc), (x + 12 * sc * f, yb - 16 * sc), (x - 12 * sc * f, yb - 16 * sc)], P['ele3'])
        # head, ear, trunk
        hx = x + 17 * sc * f
        spoly(cv, [(hx - 5 * sc * f, yb - 26 * sc), (hx + 4 * sc * f, yb - 27 * sc), (hx + 8 * sc * f, yb - 20 * sc), (hx + 6 * sc * f, yb - 14 * sc), (hx - 4 * sc * f, yb - 15 * sc)], P['ele'])
        spoly(cv, [(hx - 7 * sc * f, yb - 26 * sc), (hx - 1 * sc * f, yb - 27 * sc), (hx + 1 * sc * f, yb - 17 * sc), (hx - 6 * sc * f, yb - 13 * sc), (hx - 10 * sc * f, yb - 19 * sc)], P['ele2'])
        curve(cv, [(hx + 6 * sc * f, yb - 17 * sc), (hx + 8 * sc * f, yb - 9 * sc), (hx + 7 * sc * f, yb - 3 * sc), (hx + 9 * sc * f, yb - 1 * sc)], P['ele'], 3 * sc)
        if not calf:
            curve(cv, [(hx + 5 * sc * f, yb - 15 * sc), (hx + 10 * sc * f, yb - 12 * sc), (hx + 12 * sc * f, yb - 14 * sc)], P['tusk'], 1.4 * sc)
        circle(cv, hx + 4 * sc * f, yb - 22 * sc, 0.6 * sc, P['zstripe'])
        curve(cv, [(x - 15 * sc * f, yb - 20 * sc), (x - 18 * sc * f, yb - 14 * sc)], P['ele2'], 0.8 * sc)

    def giraffe(x, yb, sc, flip=1):
        f = flip
        for lx in (-5, -3, 4, 6):
            line(cv, [(x + lx * sc * f, yb - 18 * sc), (x + lx * sc * f, yb)], P['gir_sp'] if lx in (-3, 6) else P['gir'], 1.4 * sc)
        spoly(cv, [(x - 7 * sc * f, yb - 17 * sc), (x - 6 * sc * f, yb - 24 * sc), (x + 7 * sc * f, yb - 27 * sc), (x + 8 * sc * f, yb - 19 * sc)], P['gir'])
        poly(cv, [(x + 4 * sc * f, yb - 25 * sc), (x + 14 * sc * f, yb - 50 * sc), (x + 17 * sc * f, yb - 49 * sc), (x + 9 * sc * f, yb - 22 * sc)], P['gir'])
        spoly(cv, [(x + 13 * sc * f, yb - 50 * sc), (x + 17 * sc * f, yb - 53 * sc), (x + 23 * sc * f, yb - 50 * sc), (x + 22 * sc * f, yb - 48 * sc), (x + 16 * sc * f, yb - 47 * sc)], P['gir'])
        line(cv, [(x + 15 * sc * f, yb - 52 * sc), (x + 15 * sc * f, yb - 55 * sc)], P['gir_sp'], 0.8 * sc)
        sp = R(int(x))
        for _ in range(9):
            t = sp.random()
            px = x + (-5 + 12 * sp.random()) * sc * f
            py = yb - (19 + 6 * sp.random()) * sc
            if sp.random() < 0.5:
                px = x + (6 + 8 * t) * sc * f
                py = yb - (26 + 22 * t) * sc
            rrect(cv, px - 1.2 * sc, py - 1 * sc, 2.4 * sc, 2 * sc, 0.6 * sc, P['gir_sp'])

    def zebra(x, yb, sc, flip=1):
        f = flip
        for lx in (-6, -3, 4, 7):
            line(cv, [(x + lx * sc * f, yb - 8 * sc), (x + lx * sc * f, yb)], P['zebra'], 1.6 * sc)
        spoly(cv, [(x - 9 * sc * f, yb - 8 * sc), (x - 9 * sc * f, yb - 14 * sc), (x + 7 * sc * f, yb - 15 * sc), (x + 9 * sc * f, yb - 8 * sc)], P['zebra'])
        poly(cv, [(x + 6 * sc * f, yb - 14 * sc), (x + 12 * sc * f, yb - 20 * sc), (x + 15 * sc * f, yb - 17 * sc), (x + 9 * sc * f, yb - 11 * sc)], P['zebra'])
        with Clip(cv, path_of([(x - 10 * sc, yb - 22 * sc), (x + 16 * sc, yb - 22 * sc), (x + 16 * sc, yb), (x - 10 * sc, yb)] if f > 0 else [(x - 16 * sc, yb - 22 * sc), (x + 10 * sc, yb - 22 * sc), (x + 10 * sc, yb), (x - 16 * sc, yb)])):
            for k in range(7):
                xx = x + (-8 + k * 2.6) * sc * f
                line(cv, [(xx, yb - 15 * sc), (xx + 1 * sc * f, yb - 8 * sc)], P['zstripe'], 0.8 * sc)
        line(cv, [(x + 7 * sc * f, yb - 15 * sc), (x + 12 * sc * f, yb - 20.5 * sc)], P['zstripe'], 1.0 * sc)

    def maasai(x, yb, sc, flip=1, spear=True):
        line(cv, [(x - 1 * sc, yb - 10 * sc), (x - 1.4 * sc, yb)], P['skin'], 1.3 * sc)
        line(cv, [(x + 1 * sc, yb - 10 * sc), (x + 1.6 * sc, yb)], P['skin'], 1.3 * sc)
        poly(cv, [(x - 3 * sc, yb - 8 * sc), (x - 2.4 * sc, yb - 20 * sc), (x + 2.6 * sc, yb - 20 * sc), (x + 3.4 * sc, yb - 8 * sc)], P['shuka'])
        poly(cv, [(x - 2.4 * sc, yb - 20 * sc), (x + 2.6 * sc, yb - 20 * sc), (x + 3 * sc, yb - 13 * sc)], P['shuka2'])
        circle(cv, x, yb - 22.6 * sc, 2.2 * sc, P['skin'])
        rect(cv, x - 1.8 * sc, yb - 20.6 * sc, 3.6 * sc, 0.9 * sc, P['bead'])
        if spear:
            line(cv, [(x + 4 * sc * flip, yb + 1 * sc), (x + 4 * sc * flip, yb - 30 * sc)], P['trunk'], 0.7 * sc)
            poly(cv, [(x + 3.3 * sc * flip, yb - 30 * sc), (x + 4 * sc * flip, yb - 34 * sc), (x + 4.7 * sc * flip, yb - 30 * sc)], P['tusk'])

    def acacia(x, yb, sc, seed):
        ar = R(seed)
        poly(cv, [(x - 2.2 * sc, yb), (x - 1 * sc, yb - 30 * sc), (x + 1 * sc, yb - 30 * sc), (x + 2.6 * sc, yb)], P['trunk'])
        for bx, ex in [(-1, -18), (0.5, 16), (0, -6), (0.5, 8)]:
            line(cv, [(x + bx * sc, yb - 26 * sc), (x + ex * sc, yb - 44 * sc)], P['trunk'], 1.6 * sc)
        for k, (cx, cy, rx, ry) in enumerate([(x - 14 * sc, yb - 46 * sc, 22 * sc, 6 * sc), (x + 12 * sc, yb - 47 * sc, 24 * sc, 6.5 * sc), (x, yb - 51 * sc, 20 * sc, 5.5 * sc)]):
            spoly(cv, [(cx - rx, cy + ry * 0.6), (cx - rx * 0.6, cy - ry), (cx + rx * 0.5, cy - ry * 1.1), (cx + rx, cy + ry * 0.4), (cx, cy + ry)], P['acacia2'])
            spoly(cv, [(cx - rx * 0.9, cy), (cx - rx * 0.5, cy - ry * 1.05), (cx + rx * 0.45, cy - ry * 1.1), (cx + rx * 0.7, cy - ry * 0.3), (cx, cy - ry * 0.1)], P['acacia'])
            spoly(cv, [(cx - rx * 0.5, cy - ry * 0.6), (cx - rx * 0.2, cy - ry * 1.05), (cx + rx * 0.3, cy - ry * 1.05), (cx + rx * 0.1, cy - ry * 0.5)], P['acacia3'])
        del ar

    def manyatta(x, yb, sc):
        # boma: ring of thorn fence with round mud huts
        spoly(cv, [(x - 60 * sc, yb), (x - 50 * sc, yb - 6 * sc), (x + 50 * sc, yb - 6 * sc), (x + 60 * sc, yb), (x, yb + 3 * sc)], P['boma'])
        for k in range(5):
            hx = x - 40 * sc + k * 20 * sc
            spoly(cv, [(hx - 8 * sc, yb - 1 * sc), (hx - 8 * sc, yb - 7 * sc), (hx - 4 * sc, yb - 11 * sc), (hx + 4 * sc, yb - 11 * sc), (hx + 8 * sc, yb - 7 * sc), (hx + 8 * sc, yb - 1 * sc)], P['hut'] if k % 2 else P['hut2'])
            rect(cv, hx - 1.2 * sc, yb - 5 * sc, 2.4 * sc, 4 * sc, P['trunk2'])
        for k in range(26):
            bx = x - 60 * sc + k * 4.8 * sc
            spoly(cv, [(bx - 3 * sc, yb + 1 * sc), (bx, yb - 5 * sc), (bx + 3 * sc, yb + 1 * sc)], P['boma'])
        if night:
            circle(cv, x + 2 * sc, yb - 4 * sc, 10 * sc, P['glow'], 0.18)
            circle(cv, x + 2 * sc, yb - 4 * sc, 2.2 * sc, P['glow'])

    def landcruiser(x, yb, sc):
        rrect(cv, x - 22 * sc, yb - 14 * sc, 44 * sc, 10 * sc, 2 * sc, P['car'])
        rect(cv, x - 16 * sc, yb - 22 * sc, 30 * sc, 8 * sc, P['car2'])
        rect(cv, x - 18 * sc, yb - 24 * sc, 34 * sc, 2 * sc, P['tent'])
        for k in range(3):
            rect(cv, x - 14 * sc + k * 10 * sc, yb - 20.5 * sc, 7 * sc, 5 * sc, P['window'] or P['sky'][3])
        for wx in (-13, 13):
            circle(cv, x + wx * sc, yb - 3 * sc, 4 * sc, P['zstripe'])
            circle(cv, x + wx * sc, yb - 3 * sc, 1.6 * sc, P['car2'])
        if night:
            circle(cv, x + 22 * sc, yb - 10 * sc, 9 * sc, P['glow'], 0.15)
            circle(cv, x + 22 * sc, yb - 10 * sc, 1.6 * sc, P['glow'])

    # acacia groves at several depths (small, clustered) so the plain reads as savanna, not stripes
    for (gx, gy, n, sc0, seed) in [(150, hz + 30, 4, 0.32, 61), (1150, hz + 22, 3, 0.3, 62), (360, hz + 116, 3, 0.4, 63),
                                   (820, hz + 104, 2, 0.45, 64)]:
        g = R(seed)
        for k in range(n):
            acacia(gx + k * 46 * sc0 * 2 + g.uniform(-8, 8), gy + g.uniform(-3, 3), sc0 * g.uniform(0.8, 1.15), seed * 10 + k)
    # far band (on the swamp edge): elephants wading, egrets, a manyatta, acacias
    manyatta(230, hz + 6, 0.9)
    for (x, sc) in [(300, 0.45), (1180, 0.5), (90, 0.5)]:
        acacia(x, hz + 2, sc, int(x))
    elephant(560, hz + 44, 0.75)
    elephant(612, hz + 48, 0.8)
    elephant(650, hz + 50, 0.48, calf=True)
    elephant(880, hz + 40, 0.7, flip=-1)
    for (bx, by) in [(560, hz + 23), (700, hz + 46), (720, hz + 50), (940, hz + 44)]:
        oval(cv, bx, by, 2.4, 1.3, P['bird'])
        circle(cv, bx + 2, by - 1.8, 0.9, P['bird'])
    # middle band: giraffes, zebras, a safari Land Cruiser on the dusty track
    tr2 = [(-20, hz + 100), (300, hz + 84), (620, hz + 74), (900, hz + 78), (1300, hz + 92), (1300, hz + 100), (900, hz + 86), (620, hz + 82), (300, hz + 94), (-20, hz + 112)]
    spoly(cv, tr2, P['dust'])
    acacia(1000, hz + 74, 0.95, 3)
    giraffe(1046, hz + 84, 1.7)
    giraffe(1100, hz + 88, 1.45, flip=-1)
    for k, (x, f) in enumerate([(160, 1), (186, -1), (206, 1), (236, 1), (262, -1)]):
        zebra(x * 1.2 - 20, hz + 92 + (k % 2) * 4, 1.5, f)
    landcruiser(470, hz + 86, 1.0)
    # foreground grass tussocks, drawn before the near animals so no blade crosses a body (read as see-through)
    gg = R(21)
    for _ in range(70):
        x = gg.uniform(0, W)
        y = gg.uniform(hz + 120, H - 80)
        for j in range(5):
            blade(cv, x + j * 2.4 - 5, y, gg.uniform(6, 16), gg.uniform(-5, 5), 1.6, P['grass'] if j % 2 else P['grass2'])
    # near band: Maasai herders with their cattle, big acacia framing right
    for k, x in enumerate([700, 730, 760]):
        maasai(x - 30 + k * 18, hz + 168 + k * 2, 2.5, spear=(k != 1))
    # zebu cattle
    for k, x in enumerate([820, 880, 930]):
        yb = hz + 168 + (k % 2) * 6
        cv.save()
        cv.translate(x, yb)
        cv.scale(2.1, 2.1)
        cv.translate(-x, -yb)
        c = [P['tusk'], P['ele'], P['gir']][k]
        for lx in (-6, -3, 4, 7):
            line(cv, [(x + lx, yb - 8), (x + lx, yb)], c, 1.8)
        spoly(cv, [(x - 10, yb - 8), (x - 10, yb - 15), (x - 2, yb - 18), (x + 8, yb - 15), (x + 10, yb - 8)], c)
        oval(cv, x + 12, yb - 14, 3.4, 2.6, c)
        curve(cv, [(x + 11, yb - 16), (x + 9, yb - 20), (x + 6, yb - 21)], P['tusk'], 1.0)
        curve(cv, [(x + 13, yb - 16), (x + 16, yb - 20), (x + 19, yb - 21)], P['tusk'], 1.0)
        cv.restore()
    # near elephant family crossing, termite mound, gazelles and an ostrich pair
    # (kept above the bottom ~120 px so the plan-line strip stays calm grass)
    elephant(250, hz + 196, 2.4)
    elephant(366, hz + 200, 2.6)
    elephant(488, hz + 204, 1.45, calf=True)
    spoly(cv, [(560, hz + 190), (566, hz + 162), (572, hz + 144), (578, hz + 136), (584, hz + 152), (594, hz + 172), (602, hz + 190)], P['hut2'])
    spoly(cv, [(566, hz + 188), (572, hz + 152), (578, hz + 138), (581, hz + 156), (584, hz + 188)], P['hut'])
    gz = R(77)
    for k in range(6):
        x = 900 + k * 22 + gz.uniform(-6, 6)
        yb = hz + 126 + gz.uniform(-4, 4)
        f = 1 if k % 2 else -1
        for lx in (-4, -2, 3, 5):
            line(cv, [(x + lx * f, yb - 6), (x + lx * f, yb)], P['gir'], 0.9)
        spoly(cv, [(x - 6 * f, yb - 6), (x - 6 * f, yb - 10), (x + 5 * f, yb - 10.5), (x + 6 * f, yb - 6)], P['gir'])
        rect(cv, x - 5, yb - 8, 10, 1.2, P['zstripe'])
        poly(cv, [(x + 4 * f, yb - 10), (x + 8 * f, yb - 15), (x + 10 * f, yb - 13), (x + 6 * f, yb - 9)], P['gir'])
        line(cv, [(x + 8.5 * f, yb - 15), (x + 8 * f, yb - 19)], P['zstripe'], 0.7)
    for k, x in enumerate([640, 662]):
        yb = hz + 112 + k * 3
        line(cv, [(x - 1, yb - 10), (x - 2, yb)], P['tusk'], 1.0)
        line(cv, [(x + 2, yb - 10), (x + 3, yb)], P['tusk'], 1.0)
        spoly(cv, [(x - 7, yb - 12), (x - 3, yb - 18), (x + 5, yb - 17), (x + 7, yb - 12), (x, yb - 9)], P['zstripe'] if k == 0 else P['ele2'])
        spoly(cv, [(x + 5, yb - 16), (x + 6, yb - 28), (x + 8, yb - 28), (x + 7, yb - 15)], P['skin'] if not night else P['ele'])
        circle(cv, x + 7.5, yb - 29, 1.6, P['skin'] if not night else P['ele'])
    # warthog family and a flock of helmeted guineafowl in the near grass
    for k, (x, sc) in enumerate([(640, 2.2), (684, 1.3), (712, 1.2), (740, 1.3)]):
        yb = hz + 204 + (k % 2) * 3
        c = P['ele2']
        for lx in (-5, -2, 3, 6):
            line(cv, [(x + lx * sc, yb - 5 * sc), (x + lx * sc, yb)], c, 1.6 * sc)
        spoly(cv, [(x - 8 * sc, yb - 4 * sc), (x - 7 * sc, yb - 11 * sc), (x + 4 * sc, yb - 12 * sc), (x + 10 * sc, yb - 8 * sc), (x + 11 * sc, yb - 4 * sc)], c)
        spoly(cv, [(x - 6 * sc, yb - 11 * sc), (x - 1 * sc, yb - 14 * sc), (x + 5 * sc, yb - 12 * sc)], P['ele3'])
        line(cv, [(x - 8 * sc, yb - 9 * sc), (x - 8 * sc, yb - 17 * sc)], c, 0.7 * sc)
        curve(cv, [(x + 9 * sc, yb - 7 * sc), (x + 12 * sc, yb - 9 * sc), (x + 11 * sc, yb - 12 * sc)], P['tusk'], 0.9 * sc)
    gf = R(88)
    for k in range(9):
        x = 960 + k * 14 + gf.uniform(-5, 5)
        yb = hz + 196 + gf.uniform(-4, 4)
        oval(cv, x, yb - 4, 4.2, 3.2, P['zstripe'] if not night else P['ele3'])
        for j in range(3):
            circle(cv, x - 2 + j * 2, yb - 4 + (j % 2), 0.5, P['zebra'])
        circle(cv, x + 4, yb - 7, 1.4, '#3f78b8' if not night else P['ele2'])
        line(cv, [(x, yb - 1), (x, yb + 1)], P['trunk'], 0.6)
    acacia(1170, hz + 190, 2.6, 11)
    acacia(70, hz + 170, 1.8, 12)
    rect(cv, -10, H - 60, W + 20, 70, P['foot'])
    spoly(cv, [(-10, H - 60)] + [(x, H - 64 + 3 * math.sin(x / 140)) for x in range(0, 1300, 50)] + [(1300, H - 60), (1300, H - 50), (-10, H - 50)], P['foot'])

    save(surf, out)
    return time.time() - t0


if __name__ == '__main__':
    mode, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(f'{mode} {out} {render(mode, out, w, h):.2f}s')
