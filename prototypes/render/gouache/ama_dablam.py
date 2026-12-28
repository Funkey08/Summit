"""Gouache storybook Ama Dablam from Tengboche (Khumbu, Nepal).
Usage: python ama_dablam.py <time: noon|night|dusk> <out.png> <width> <height>"""
import math
import sys
import time

from gouache import (Clip, R, blade, circle, curve, line, mix, oval, paint, path_of, poly, rect, rrect, save,
                     sky_bands, smooth_path, spoly, surface)

PAL = {
    'noon': dict(
        sky=['#2f6cc4', '#3b79cb', '#4b87d2', '#5f97d9', '#78a8de', '#93b9e2'],
        sun='#fff6dc', moon=None, star=None, glow=None, litw=None,
        snow='#ffffff', snow_sh='#c9d6ef', snow_sh2='#a9b9de', rock='#8a8f9e', rock2='#6c7183', rock3='#555a6c',
        ice='#e6f0fb', ice_sh='#b7cbe8',
        spur='#8a6e4c', spur2='#735a40', spur3='#5c4834', shrub='#4a4a30',
        forest='#2f4a3a', forest2='#3d5a44', forest3='#24392e',
        meadow='#b39a5c', meadow2='#9c8450', meadow3='#86703f', foot='#5e4e30', trail='#c8b07a',
        fir='#22382c', fir2='#2f4a38', lichen='#9fb08a', birch='#e0b040', birch2='#c48a2a', bark='#e8e2d4',
        rhodo='#2e4a30', rhodo2='#3c5c3a', bloom='#d8384a',
        wall='#f2ede2', wall_sh='#cfc6b4', maroon='#8a2a2a', maroon2='#6e2020', gold='#e0b040', roofg='#3a6a4e',
        window='#2a2630', stone='#8d877c', stone2='#6f6a62',
        roof_blue='#3f78b8', roof_green='#3f8a5e', roof_red='#b8453a',
        flags=['#2f6fc4', '#ffffff', '#d23a2c', '#2f9a5a', '#f2c230'], string='#3a3430',
        yak='#2e2622', yak2='#4a3a30', yak_white='#efe8dc', load=['#c8483a', '#e9b23f', '#3f78b8'],
        person=['#d23a2c', '#2d4a7a', '#e9b23f', '#3f8a5e'], skin='#c9926c', eye='#2a2a3a', cloud='#ffffff', cloud_sh='#d3def0',
    ),
    'night': dict(
        sky=['#090f2a', '#0d1533', '#121c3e', '#182449', '#1f2d55', '#273761'],
        sun=None, moon='#fff1cf', star='#fff4d6', glow='#ffcf6e', litw='#ffcf6e',
        snow='#dbe3f6', snow_sh='#8f9dcc', snow_sh2='#7584b8', rock='#3a4166', rock2='#2c3256', rock3='#232848',
        ice='#c8d3ee', ice_sh='#7d8cbe',
        spur='#262a40', spur2='#20243a', spur3='#1a1e32', shrub='#161a2c',
        forest='#131a2c', forest2='#182036', forest3='#0f1424',
        meadow='#2a2e44', meadow2='#24283c', meadow3='#1e2234', foot='#121424', trail='#3a3e56',
        fir='#0e1322', fir2='#141a2c', lichen='#3a4258', birch='#4a4a50', birch2='#3a3a46', bark='#6a6e88',
        rhodo='#141a2a', rhodo2='#1a2234', bloom='#4a2a3e',
        wall='#5a6086', wall_sh='#454a6e', maroon='#3e2438', maroon2='#2e1a2c', gold='#8a7a50', roofg='#1f3a3e',
        window='#ffcf6e', stone='#3a3e58', stone2='#2e324a',
        roof_blue='#1f3256', roof_green='#1f3a3e', roof_red='#3e2438',
        flags=['#2a3a6a', '#7c84a8', '#5a2a3e', '#24464a', '#6a6040'], string='#0f0f1c',
        yak='#121220', yak2='#1c1a2c', yak_white='#6a6f8e', load=['#4a2a3e', '#5a5040', '#2a3a5a'],
        person=['#4b2a3e', '#1d2a48', '#5a5560', '#24364a'], skin='#6a5a6a', eye='#141420', cloud='#33426e', cloud_sh='#2a3862',
    ),
    'dusk': dict(
        sky=['#3a4890', '#5f5ca2', '#9068a6', '#c97c96', '#ec9a82', '#f6bb84'],
        sun=None, moon=None, star='#fff4d6', glow='#ffd27a', litw='#ffd27a',
        snow='#ffd9c6', snow_sh='#c49ac0', snow_sh2='#a684b4', rock='#8a6a7e', rock2='#6e5470', rock3='#58425e',
        ice='#ffe6da', ice_sh='#d0a8c4',
        spur='#7a5050', spur2='#664244', spur3='#52363a', shrub='#3e2a30',
        forest='#2e2a3a', forest2='#3a3446', forest3='#241f2e',
        meadow='#9a6a5a', meadow2='#865a4e', meadow3='#724c44', foot='#3a2a2e', trail='#b08070',
        fir='#241c2a', fir2='#30263a', lichen='#8a7a80', birch='#e0a040', birch2='#b87030', bark='#e0c8c0',
        rhodo='#2e2430', rhodo2='#3a2e3a', bloom='#c83848',
        wall='#e8cfc4', wall_sh='#b898a2', maroon='#7a2a30', maroon2='#5e2028', gold='#e0a840', roofg='#3a5a50',
        window='#ffd27a', stone='#8a6e70', stone2='#6e5660',
        roof_blue='#4a6aa8', roof_green='#4a7a68', roof_red='#b0443a',
        flags=['#3a6ab8', '#f6e8e0', '#d23a2c', '#3a8a5a', '#f2c230'], string='#2a2028',
        yak='#2a1e22', yak2='#40302e', yak_white='#e8d2c8', load=['#c8483a', '#e0a840', '#3f6aa8'],
        person=['#c8382c', '#2d3a6a', '#d9a83f', '#3f7a5a'], skin='#b07a62', eye='#2a2030', cloud='#f7c6a2', cloud_sh='#d0909c',
    ),
}

# Hand-traced from references/ama-dablam/ref-1.jpg (Tengboche), mapped by the summit point and one scale (1.15)
AMA = [(-30, 560), (54, 530), (169, 484), (284, 369), (353, 271), (399, 265), (456, 300), (514, 317), (549, 311),
       (577, 271), (606, 254), (652, 196), (710, 150), (756, 113), (790, 108), (819, 113), (847, 167), (859, 208),
       (905, 288), (962, 369), (1008, 392), (1070, 440), (1140, 500)]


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
    cv.translate(0, (Hs - 820) / 2)
    H = 820.0
    night = mode == 'night'
    litw = P['litw']

    # ------------------------------------------------------------- sky
    sky_bands(cv, W, H, P['sky'], 480, seed=7)
    if P['star']:
        sr = R(15)
        for _ in range(190 if night else 26):
            x, y = sr.uniform(0, W), sr.uniform(-10, 360 if night else 150)
            if x < W * 0.45 and y < H * 0.30 and sr.random() < 0.7:
                continue
            circle(cv, x, y, sr.choice([0.6, 0.8, 1.0, 1.3]) if night else 0.6, P['star'], 0.95 if night else 0.6)
    if P['moon']:
        mx, my = 1130, 96
        circle(cv, mx, my, 46, P['moon'], 0.06)
        circle(cv, mx, my, 34, P['moon'], 0.09)
        circle(cv, mx, my, 22, P['moon'])
        circle(cv, mx + 9, my - 6, 19, mix(P['sky'][0], P['moon'], 0.13))
    if P['sun']:
        circle(cv, 1130, 90, 30, P['sun'], 0.18)
        circle(cv, 1130, 90, 20, P['sun'])

    # ------------------------------------------------------------- Ama Dablam
    ap = path_of(AMA + [(1140, 640), (-30, 640)])
    cv.drawPath(ap, paint(P['snow']))
    with Clip(cv, ap):
        # shade side right of the summit fall line (the steep south-west ridge face)
        poly(cv, [(790, 108), (819, 113), (847, 167), (859, 208), (905, 288), (962, 369), (1140, 500), (1140, 640),
                  (900, 640), (880, 420), (840, 300), (800, 180)], P['snow_sh'])
        poly(cv, [(847, 167), (859, 208), (905, 288), (962, 369), (1140, 500), (1140, 640), (1000, 640), (950, 420), (880, 260)], P['snow_sh2'])
        # left arm: grey granite with snow on its ledges, lit and shaded planes
        arm = [(-30, 560), (54, 530), (169, 484), (284, 369), (353, 271), (399, 265), (456, 300), (514, 317), (549, 311),
               (577, 271), (606, 254), (640, 330), (610, 430), (590, 520), (600, 640), (-30, 640)]
        poly(cv, arm, P['rock'])
        with Clip(cv, path_of(arm)):
            poly(cv, [(353, 271), (399, 265), (420, 380), (330, 520), (250, 640), (600, 640), (520, 380), (456, 300)], P['rock2'])
            # snow mantle along the arm's crest (thin, tapering, cut by the skyline)
            crest = [(169, 484), (284, 369), (353, 271), (399, 265), (456, 300), (514, 317), (549, 311), (577, 271), (606, 254)]
            poly(cv, crest + [(x + 3, y + 11 + 7 * abs(math.sin(x / 17))) for x, y in crest[::-1]], P["snow"])
            # snow lying along three strata lines: a few long, thin, tapering streaks (small wedges read as confetti)
            lr = R(17)
            for (xa, ya, xb, yb) in [(150, 520, 560, 360), (210, 470, 600, 320), (260, 410, 590, 290)]:
                for k in range(3):  # (cycle 5: three per strata line, lower contrast; four read as slashes)
                    u = (k + lr.uniform(0.05, 0.6)) / 3
                    x0 = xa + (xb - xa) * u
                    y0 = ya + (yb - ya) * u + lr.uniform(-4, 4)
                    if y0 < (ridge_y(AMA, x0) or 0) + 14:
                        continue
                    L = lr.uniform(28, 58)
                    s = (yb - ya) / (xb - xa)
                    shaded = x0 > 400 and y0 > 300 + (x0 - 400) * 0.1 and x0 < 560
                    c = mix(P['snow_sh'], P['rock2'], 0.45) if shaded else mix(P['snow'], P['rock'], 0.42)
                    spoly(cv, [(x0, y0), (x0 + L * 0.5, y0 + L * 0.5 * s - 1.6), (x0 + L, y0 + L * s), (x0 + L * 0.5, y0 + L * 0.5 * s + 3.2)], c)
        # ice flutes: long narrow shade strips down the fall lines (low contrast, no pillars or fangs)
        for (x0, y0, x1, y1, w) in [(720, 170, 690, 420, 5), (760, 140, 740, 300, 4), (680, 230, 650, 430, 6),
                                    (800, 330, 790, 470, 6), (845, 300, 850, 470, 7)]:
            spoly(cv, [(x0 - 1, y0), (x0 + 1, y0), ((x0 + x1) / 2 + w, (y0 + y1) / 2), (x1 + w * 0.8, y1), (x1 - w * 0.8, y1),
                       ((x0 + x1) / 2 - w, (y0 + y1) / 2)], P['snow_sh'])
        # the Dablam: the hanging glacier's bulging serac front (top blends into the face, so it reads as a bulge)
        front = [(x, 300 - (x - 686) * 0.1 + 7 * math.sin(math.pi * (x - 624) / 288) + 3 * math.sin(x / 23)) for x in range(624, 912, 6)]
        # (cycle 5: no small scallops; one smooth ice-cliff front that thickens in the middle and tapers at both ends)
        tap = [max(0.1, min(1.0, (x - 624) / 70, (906 - x) / 70)) for x, _ in front]
        low = [(x, y + (22 + 5 * math.sin(x / 41)) * t) for (x, y), t in zip(front, tap)]
        shadow = [(x, y + 6 * t) for (x, y), t in zip(low, tap)]
        poly(cv, low + shadow[::-1], P['snow_sh'])
        poly(cv, front + low[::-1], P['ice_sh'])
        poly(cv, [(x, min(y + 10, ly)) for (x, y), (_, ly) in zip(front, low)] + low[::-1], P['snow_sh2'])
        with Clip(cv, path_of([(842, 0), (1200, 0), (1200, 640), (842, 640)])):
            poly(cv, front + low[::-1], mix(P['snow_sh2'], P['rock'], 0.35))
        # lower face: snow apron above the rock base
        poly(cv, [(-30, 640)] + [(x, 476 + 14 * math.sin(x / 37) + 10 * abs(math.sin(x / 19))
                                 - sum(dp * (0.5 + 0.5 * math.cos((x - xc) / wd * math.pi)) * (abs(x - xc) < wd) for xc, wd, dp in [(640, 80, 44), (880, 90, 70), (1000, 60, 36)]))
                                for x in range(-30, 1150, 10)] + [(1150, 640)], P['rock2'])
    # summit cloud wisp (blowing right)
    spoly(cv, [(820, 128), (880, 122), (960, 128), (900, 134), (840, 136)], P['cloud'], 0.7 if not night else 0.4)

    # ------------------------------------------------------------- near spur across the gorge (olive-brown, shrubs)
    spur = [(-20, 620), (200, 600), (420, 584), (620, 560), (760, 520), (880, 470), (1000, 420), (1120, 372), (1220, 340),
            (1300, 326), (1300, 700), (-20, 700)]
    spoly(cv, spur, P['spur'])
    with Clip(cv, smooth_path(spur)):
        poly(cv, [(1000, 420), (1120, 372), (1220, 340), (1300, 326), (1300, 700), (900, 700)], P['spur2'])
        sr2 = R(9)
        for k in range(140):  # (cycle 5: a third of them, nearer the spur's tone; 140 dark dots read as leopard spots)
            x = sr2.uniform(0, W)
            top = 620 - (x / W) * 290
            y = sr2.uniform(top + 8, 650)
            rx, ry = sr2.uniform(3, 7), sr2.uniform(2, 3.5)
            c = P['shrub'] if sr2.random() < 0.7 else P['spur3']
            if k % 3 == 0:
                oval(cv, x, y, rx * 1.6, ry, mix(c, P['spur'] if x < 1000 else P['spur2'], 0.45))
        # dark fir and rhododendron forest on the lower spur (one band with crown tips, not blobs)
        tips = []
        x = -20
        while x < 1320:
            yb = 640 - (x / W) * 120
            tips.append((x, yb - sr2.uniform(0, 12)))
            x += sr2.uniform(8, 14)
        spoly(cv, [(-20, 700)] + tips + [(1320, 700)], P['forest2'])
        spoly(cv, [(-20, 700)] + [(x, y + 18 + 4 * math.sin(x / 40)) for x, y in tips] + [(1320, 700)], P['forest'])

    # ------------------------------------------------------------- Tengboche meadow (near)
    mead = [(-20, H + 10), (-20, 660), (200, 650), (480, 652), (760, 660), (1000, 652), (1300, 640), (1300, H + 10)]
    spoly(cv, mead, P['meadow'])
    with Clip(cv, smooth_path(mead)):
        poly(cv, [(-20, 700)] + [(x, 698 + 6 * math.sin(x / 90)) for x in range(0, 1320, 40)] + [(1320, 690), (1320, H + 10), (-20, H + 10)], P['meadow2'])
        spoly(cv, [(-20, 752), (400, 744), (800, 750), (1300, 742), (1300, H + 20), (-20, H + 20)], P['meadow3'])
        curve(cv, [(-20, 742), (300, 716), (560, 694), (760, 676), (980, 664)], P['trail'], 9)
        gr = R(21)
        for _ in range(40):
            x = gr.uniform(0, W)
            y = gr.uniform(690, 740)
            for j in range(4):
                blade(cv, x + j * 2.6 - 4, y, gr.uniform(5, 10), gr.uniform(-3, 3), 1.6, P['meadow3'] if j % 2 else P['meadow'])

    def fir(x, yb, h, w):
        line(cv, [(x, yb), (x, yb - h)], P['bark'] if False else P['fir'], 3)
        n = 6
        for k in range(n):
            f = k / n
            ty = yb - h * (0.15 + 0.85 * f)
            ww = w * (1 - f) * 0.95 + 4
            poly(cv, [(x - ww, ty + h * 0.16), (x, ty - h * 0.06), (x + ww, ty + h * 0.16)], P['fir2'] if k % 2 else P['fir'])
            if not night and k % 2 == 0:
                curve(cv, [(x - ww * 0.6, ty + h * 0.13), (x - ww * 0.5, ty + h * 0.19)], P['lichen'], 1.4)
        poly(cv, [(x - 3, yb - h + 2), (x, yb - h - 10), (x + 3, yb - h + 2)], P['fir'])

    def birch(x, yb, h, seed):
        br = R(seed)
        line(cv, [(x, yb), (x + 4, yb - h * 0.7)], P['bark'], 3)
        for _ in range(7):
            cx = x + br.uniform(-h * 0.25, h * 0.3)
            cy = yb - h * br.uniform(0.6, 0.95)
            r = br.uniform(h * 0.1, h * 0.17)
            circle(cv, cx, cy, r, P['birch2'])
            circle(cv, cx - r * 0.2, cy - r * 0.2, r * 0.75, P['birch'])

    def rhodo(x, yb, w, seed):
        rr = R(seed)
        spoly(cv, [(x - w, yb), (x - w * 0.8, yb - w * 0.5), (x - w * 0.2, yb - w * 0.75), (x + w * 0.5, yb - w * 0.6), (x + w, yb)], P['rhodo'])
        spoly(cv, [(x - w * 0.7, yb - w * 0.45), (x - w * 0.2, yb - w * 0.7), (x + w * 0.3, yb - w * 0.55), (x, yb - w * 0.3)], P['rhodo2'])
        for _ in range(int(w / 3)):
            circle(cv, x + rr.uniform(-w * 0.8, w * 0.8), yb - rr.uniform(w * 0.15, w * 0.6), rr.uniform(2, 3.4), P['bloom'])

    # firs and birches at the meadow edges (never on the open grass)
    for (x, yb, h, w) in [(30, 700, 190, 34), (88, 690, 140, 26), (1238, 690, 200, 36), (1180, 680, 130, 24)]:
        fir(x, yb, h, w)
    birch(150, 676, 90, 3)
    birch(1120, 672, 84, 4)

    # Tengboche gompa: whitewashed walls, maroon upper band, green roof with a gold finial
    gx, gy = 250, 668
    rect(cv, gx - 92, gy - 70, 184, 70, P['wall'])
    rect(cv, gx + 40, gy - 70, 52, 70, P['wall_sh'])
    rect(cv, gx - 92, gy - 86, 184, 18, P['maroon'])
    rect(cv, gx + 40, gy - 86, 52, 18, P['maroon2'])
    for i in range(6):  # Tibetan windows: dark frames, wider at the foot
        wx = gx - 80 + i * 26
        poly(cv, [(wx, gy - 56), (wx + 12, gy - 56), (wx + 14, gy - 40), (wx - 2, gy - 40)], P['maroon2'])
        rect(cv, wx + 2, gy - 54, 8, 12, litw or P['window'])
    rect(cv, gx - 14, gy - 34, 28, 34, P['maroon'])
    rect(cv, gx - 9, gy - 28, 18, 28, P['window'] if not night else P['maroon2'])
    poly(cv, [(gx - 104, gy - 86), (gx - 70, gy - 112), (gx + 70, gy - 112), (gx + 104, gy - 86)], P['roofg'])
    poly(cv, [(gx - 60, gy - 112), (gx - 40, gy - 126), (gx + 40, gy - 126), (gx + 60, gy - 112)], P['roofg'])
    rect(cv, gx - 104, gy - 88, 208, 3, P['gold'])
    for k in range(4):
        w = 10 - k * 2
        rect(cv, gx - w / 2, gy - 136 - k * 6, w, 5, P['gold'])
    poly(cv, [(gx - 3, gy - 160), (gx, gy - 172), (gx + 3, gy - 160)], P['gold'])
    # stone wall around the gompa yard
    for k in range(14):
        rrect(cv, gx - 130 + k * 20, gy + 2 + (k % 2), 18, 9, 2, P['stone'] if k % 2 else P['stone2'])
    if night:
        rect(cv, gx - 100, gy, 200, 3, P['glow'], 0.2)

    # the big white chorten in front of the mountain
    def chorten(x, yb, sc):
        rect(cv, x - 22 * sc, yb - 8 * sc, 44 * sc, 8 * sc, P['stone'])
        rect(cv, x - 18 * sc, yb - 16 * sc, 36 * sc, 8 * sc, P['wall_sh'])
        rect(cv, x - 14 * sc, yb - 22 * sc, 28 * sc, 6 * sc, P['wall'])
        spoly(cv, [(x - 13 * sc, yb - 22 * sc), (x - 11 * sc, yb - 32 * sc), (x, yb - 36 * sc), (x + 11 * sc, yb - 32 * sc), (x + 13 * sc, yb - 22 * sc)], P['wall'])
        poly(cv, [(x + 4 * sc, yb - 35 * sc), (x + 11 * sc, yb - 32 * sc), (x + 13 * sc, yb - 22 * sc), (x + 6 * sc, yb - 22 * sc)], P['wall_sh'])
        rect(cv, x - 6 * sc, yb - 44 * sc, 12 * sc, 8 * sc, P['wall'])
        for side in (-1, 1):
            spoly(cv, [(x + side * 3.4 * sc - 2.2 * sc, yb - 40 * sc), (x + side * 3.4 * sc, yb - 41.6 * sc), (x + side * 3.4 * sc + 2.2 * sc, yb - 40 * sc), (x + side * 3.4 * sc, yb - 39 * sc)], P['eye'])
        curve(cv, [(x - 1 * sc, yb - 39 * sc), (x, yb - 37.5 * sc), (x + 1 * sc, yb - 38.5 * sc)], P['eye'], 0.8 * sc)
        for k in range(6):
            w = (8 - k * 1.1) * sc
            rect(cv, x - w / 2, yb - (46 + k * 3.2) * sc, w, 2.4 * sc, P['gold'])
        circle(cv, x, yb - 66 * sc, 2.2 * sc, P['gold'])
        poly(cv, [(x - 2 * sc, yb - 67 * sc), (x, yb - 73 * sc), (x + 2 * sc, yb - 67 * sc)], P['gold'])
    chorten(560, 690, 2.3)

    def flag_string(p0, p1, sag, n, sc=1.0):
        pts2 = []
        for i in range(n + 1):
            t = i / n
            pts2.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t + sag * 4 * t * (1 - t)))
        curve(cv, pts2, P['string'], 1.1)
        for i in range(1, n):
            x, y = pts2[i]
            w, h = 12 * sc, 14 * sc
            poly(cv, [(x - w / 2, y), (x + w / 2, y + 0.5), (x + w / 2 + 1, y + h), (x - w / 2 + 1, y + h - 0.5)], P['flags'][i % 5])
    ctop = (560, 690 - 73 * 2.3)
    flag_string(ctop, (380, 610), 26, 9)
    flag_string(ctop, (760, 640), 30, 10)
    # tall wooden flag pole with a vertical banner (darchor)
    line(cv, [(760, 680), (760, 560)], P['string'], 3)
    rect(cv, 763, 566, 12, 70, P['flags'][(0)])
    rect(cv, 763, 566, 12, 4, P['gold'])

    # Sherpa lodges on the meadow's far side (blue/green/red tin roofs)
    def lodge(x, yb, w, h, roof):
        rect(cv, x, yb - h, w, h, P['wall'])
        rect(cv, x + w * 0.72, yb - h, w * 0.28, h, P['wall_sh'])
        for f in range(2):
            n = max(2, int(w / 15))
            for i in range(n):
                wx = x + 5 + i * (w * 0.72 - 6) / n
                rect(cv, wx, yb - h + 5 + f * h / 2, 6, 6, litw or P['window'])
        poly(cv, [(x - 4, yb - h), (x + 6, yb - h - 12), (x + w - 6, yb - h - 12), (x + w + 4, yb - h)], roof)
    for (x, yb, w, h, roof) in [(900, 664, 80, 38, P['roof_blue']), (990, 660, 58, 30, P['roof_green']), (1056, 666, 70, 34, P['roof_red'])]:
        lodge(x, yb, w, h, roof)
    flag_string((900, 614), (1130, 626), 20, 11, 0.8)

    # rhododendron thickets at the meadow edges
    for (x, yb, w, sd) in [(130, 712, 46, 1), (1210, 706, 50, 2), (860, 676, 30, 3), (420, 700, 26, 4)]:
        rhodo(x, yb, w, sd)

    # yaks grazing and a herder; two trekkers
    def yak(x, yb, sc, flip=1, white=False, graze=False):
        c = P['yak_white'] if white else P['yak']
        f = flip
        for lx2 in (-6, -3, 4, 7):
            line(cv, [(x + lx2 * sc * f, yb - 6 * sc), (x + lx2 * sc * f, yb)], c, 1.8 * sc)
        spoly(cv, [(x - 10 * sc * f, yb - 5 * sc), (x - 10 * sc * f, yb - 12 * sc), (x - 2 * sc * f, yb - 15 * sc), (x + 8 * sc * f, yb - 14 * sc),
                   (x + 10 * sc * f, yb - 6 * sc), (x, yb - 3 * sc)], c)
        for k in range(7):
            xx = x + (-9 + k * 3) * sc
            poly(cv, [(xx - 1.5 * sc, yb - 6 * sc), (xx + 1.5 * sc, yb - 6 * sc), (xx, yb - 2 * sc)], c)
        hy = yb - (5 if graze else 10) * sc
        oval(cv, x + 12 * sc * f, hy, 3.6 * sc, 3 * sc, c)
        curve(cv, [(x + 11 * sc * f, hy - 2 * sc), (x + 9 * sc * f, hy - 6 * sc), (x + 12 * sc * f, hy - 7 * sc)], P['yak_white'] if not white else P['yak2'], 1.0 * sc)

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

    yak(700, 730, 2.6, white=False, graze=True)
    yak(800, 722, 2.4, flip=-1, white=True)
    yak(960, 716, 2.2, graze=True)
    person(870, 724, 2.3, P['person'][0], None, lamp=night)
    person(340, 736, 2.5, P['person'][3], P['person'][2], lamp=night)
    person(382, 738, 2.4, P['person'][2], P['person'][0], lamp=night)
    if not night:
        for (x, y) in [(500, 200), (532, 214)]:
            curve(cv, [(x - 9, y), (x - 3, y - 4), (x, y), (x + 3, y - 4), (x + 9, y)], P['fir'], 1.8)

    save(surf, out)
    return time.time() - t0


if __name__ == '__main__':
    mode, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(f'{mode} {out} {render(mode, out, w, h):.2f}s')
