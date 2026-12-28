"""The Matterhorn from the Riffelsee, as a golden-age travel poster (after Cardinaux's 1908 Zermatt poster).

Run: nice uv run --with numpy --with pillow --with skia-python python matterhorn.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402  (c2: motion marks + stepped halos)
from s3marks import mopen, mclose  # noqa: E402
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, mirror, stars, render_all, cumulus, moon_path)

PEAK = load_peak("matterhorn")
DY = 40.0


def ymap(y):
    return y + DY


PAL = {
    "noon": dict(
        sky=[(0, "#1d3a8c"), (0.5, "#4f82c8"), (0.85, "#a9c9e4"), (1, "#dbe8ee")],
        far="#9db2d6", far_snow="#e9f0f9", far_shade="#c4d3ea",
        east="#a8978a", east_dark="#867469", east_snow="#fbf8f2", north="#3e4f8c", north_snow="#a8bce0",
        block="#6c5a52", glacier="#eef3fa", glacier_shade="#bccbe6", foot="#56628c",
        crag="#26332f", crag2="#3a4a40", crag_rust="#6a4a34", crag_lichen="#7f8c70",
        slope="#8a6e40", slope2="#6e5632", lip="#7c6e58", lip2="#5d5244",
        lake=[(0, "#2e6a78"), (1, "#173f4c")], lake_tint="#174150", lake_a=0.42, streak="#c6e0ea",
        turf="#6f7a3a", turf2="#525d2c", turf3="#3c4622", boulder="#9aa09a", boulder2="#6f7672",
        tuft="#fbf8f0", stem="#c9b98a", train="#c8302a", twin="#f6efe0", hut="#f2ece0", hutwin=None, light="left"),
    "night": dict(
        sky=[(0, "#070a26"), (0.55, "#1a1d55"), (0.9, "#323475"), (1, "#3f3f80")],
        far="#2a2e66", far_snow="#7d86c2", far_shade="#565e9e",
        # G-s1 c4 (balance-c3 sev 3: the peak went navy and vanished into the sky): the moonlit (right) face is
        # a pale rock value well above the sky, the shade face a step darker than the sky behind it
        east="#0e1032", east_dark="#0a0b28", east_snow="#4e5694", north="#6a72b0", north_snow="#dde4fa",
        block="#0c0d2c", glacier="#9aa6d8", glacier_shade="#4a5290", foot="#1e2152",
        crag="#0b0d22", crag2="#12152e", crag_rust="#1b1a36", crag_lichen="#23264a",
        slope="#171838", slope2="#10112c", lip="#1c1d40", lip2="#121330",
        lake=[(0, "#1c2258"), (1, "#10143a")], lake_tint="#10143a", lake_a=0.45, streak="#f1e2ad",
        turf="#15173a", turf2="#101230", turf3="#0b0c26", boulder="#2a2c58", boulder2="#1c1e44",
        tuft="#9aa0d4", stem="#4a4a80", train="#3a1830", twin="#ffcf6a", hut="#2a2c5c", hutwin="#ffcf6a", light="right"),
    "dawn": dict(
        sky=[(0, "#2a2f7c"), (0.45, "#6f5c9e"), (0.8, "#e59a90"), (1, "#f7c38e")],
        far="#7a6fa6", far_snow="#f3c6b8", far_shade="#a493c0",
        east="#ea8a5c", east_dark="#c86a4e", east_snow="#ffe1c6", north="#4a4c90", north_snow="#9ea4d8",
        block="#b85a44", glacier="#f6cdbf", glacier_shade="#a99ccc", foot="#5a5690",
        crag="#1c1d3a", crag2="#2a2a4c", crag_rust="#4a2f3a", crag_lichen="#4e4c6a",
        slope="#6a4a4a", slope2="#4e3842", lip="#5e4a56", lip2="#433848",
        lake=[(0, "#5a5a9c"), (1, "#2a2d68")], lake_tint="#2a2d68", lake_a=0.4, streak="#ffd6b0",
        turf="#4e4a52", turf2="#3c3844", turf3="#2a2836", boulder="#8a7c8e", boulder2="#5c5268",
        tuft="#fff1e6", stem="#a88c8a", train="#c8302a", twin="#ffe0a0", hut="#ffe8d0", hutwin=None, light="left"),
}


def build(mode, W, H):
    BANNER = False  # c14: the summit banner cloud read as a sticker at every width tried; the clear sky reads cleaner
    c = PAL[mode]
    s = Svg(W, H)
    WATER = ymap(PEAK["water"]["y"])  # ~765
    sx, sy = min(ridge_pts(PEAK["layers"][2]["ridge"], ymap, tol=2.5), key=lambda p: p[1])
    banner = None

    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if mode == "night":
        moon = (1150, 262)  # eve c1: inside the reframed view (k 1.25 about y 700)
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(12), 260, 600, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        galib.glow(s, *moon, 112, "#c9c3ef", 0.3, steps=3)  # c2: stepped crisp rings, no soft glow
        galib.moon(s, {"moon": "#fbf3d6"}, *moon, r=40, phase=0.5, tilt=180)  # G-s1 c5: a half moon lit from the right (set stamp: one crescent/disc everywhere)
    if mode == "noon" and BANNER:
        # (c14: off, read as a sticker) a banner cloud in the summit's lee (right): a soft body hugging the summit that tears into ragged
        # strands downwind; three layered values (lit top, white body, blue-grey underside), no blur
        br = random.Random(23)
        parts = []
        for k, (dy0, ln, wd, drop, col, op) in enumerate([
                (30, 230, 20, 20, "#c7d3ea", 0.95), (18, 300, 22, 10, "#f7f4ec", 0.95), (10, 180, 13, -6, "#ffffff", 0.9),
                (40, 150, 10, 30, "#c7d3ea", 0.7), (24, 380, 6, 16, "#f7f4ec", 0.55)]):
            x0, y0 = sx + 2, sy + dy0
            top, bot = [], []
            n = 10
            for j in range(n + 1):
                t = j / n
                x = x0 + ln * t
                y = y0 + drop * t ** 1.3 + 3 * math.sin(t * 6 + k)
                w = (wd * math.sin(math.pi / 2 * min(1.0, t * 2.5 + 0.15)) ** 0.6 * (1 - 0.7 * t)) * 0.42 + 0.7
                top.append((x, y - w * br.uniform(0.7, 1.15)))
                bot.append((x, y + w * br.uniform(0.4, 0.8)))
            parts.append(f'<path d="{smooth_path(top + bot[::-1])}" fill="{col}" fill-opacity="{op}"/>')
            for q in range(2):  # c13: torn-off wisps dropped (read as loose stickers); rng draws kept so strands stay put
                t0 = 1.04 + 0.15 * q + br.uniform(0, 0.06)
                wl = br.uniform(16, 34) * (1 - 0.3 * q)
        banner = "".join(parts)

    mark = s.mark()
    # far ranges (13-25 km): pale, snow-capped, the Cardinaux blue
    far = ridge_pts(PEAK["layers"][1]["ridge"], ymap, tol=3.0)
    fd = path(far + [(1600, WATER + 6), (0, WATER + 6)])
    s.p(fd, c["far"])
    fc = s.clip(fd)
    s.add(f'<g clip-path="url(#{fc})">')
    s.p(path([(x, y - 2) for x, y in far] + [(x, y + 18 + 10 * math.sin(x / 23.0)) for x, y in far[::-1]]), c["far_snow"])
    s.add("</g>")

    # ---- Matterhorn (layer 2), true ridge simplified into big facets
    ridge = PEAK["layers"][2]["ridge"]
    pts = ridge_pts(ridge, ymap, tol=2.5)
    S = min(pts, key=lambda p: p[1])
    sx, sy = S
    m = path(pts + [(1600, WATER + 6), (0, WATER + 6)])
    mc = s.clip(m)
    s.add(f'<g clip-path="url(#{mc})">')
    s.p(m, c["glacier"])
    # glacier shading bands on the shoulders (Theodul / Furgg glaciers)
    s.p(path([(0, 600), (300, 575), (520, 560), (640, 600), (700, 640), (0, 700)]), c["glacier_shade"])
    s.p(path([(0, 650), (400, 640), (700, 665), (1600, 700), (1600, WATER + 6), (0, WATER + 6)]), c["foot"])
    # the pyramid: east face (lit, left of the Hornli ridge) and north face (shade, right)
    hornli = [(sx + 4, sy + 6), (sx + 40, sy + 70), (sx + 95, sy + 165), (sx + 160, sy + 262), (sx + 250, sy + 360), (sx + 330, sy + 420)]
    foot = [(sx + 330, sy + 420)] + [(x, 640 + 10 * math.sin(x / 31.0) + 6 * math.sin(x / 11.0)) for x in range(int(sx + 230), 300, -24)] + [(300, 640)]
    # c13: the face's left end runs down the shoulder on a slant (a vertical cut at x 300 showed once the crag was lowered)
    east = path([(sx - 2, sy - 2)] + hornli[1:] + foot[1:] + [(170, 610), (40, 560), (40, sy)])
    north = path(hornli + [(sx + 560, 780), (1600, 780), (1600, sy - 10), (sx + 4, sy - 12), (sx - 6, sy - 12)])
    lit_e = c["light"] == "left"
    s.p(east, c["east"])
    s.p(north, c["north"])
    # darker lower band of the east face and the hooked summit block
    s.p(path([(300, sy + 330), (sx + 160, sy + 262)] + hornli[4:] + foot[1:]), c["east_dark"])
    s.p(path([(sx - 2, sy - 2), (sx - 40, sy + 62), (sx + 10, sy + 52), (sx + 40, sy + 70), (sx + 4, sy + 6)]), c["block"])
    # snow ledges: a few broad tapered near-horizontal bands broken by the rock ribs (c3 calm: fewer, thicker, wider
    # spaced -- the thin lattice read as a ruled stack of white slashes)
    rng = random.Random(31)
    ec = s.clip(east)
    s.add(f'<g clip-path="url(#{ec})">')
    y = sy + 78
    while y < sy + 380:
        x = sx - 330 + rng.uniform(0, 60)
        while x < sx + 300:
            w = rng.uniform(40, 110)
            t = rng.uniform(4, 8)
            tilt = rng.uniform(-0.24, -0.1)
            if rng.random() < 0.55:
                s.p(path([(x, y + t * 0.5), (x + w * 0.3, y + w * 0.3 * tilt), (x + w, y + w * tilt + t * 0.3), (x + w * 0.5, y + w * 0.5 * tilt + t)]), c["east_snow"])
            x += w + rng.uniform(30, 70)
        y += rng.uniform(28, 44)
    pass  # (no long gully wedge: it read as a sliver)
    s.add("</g>")
    nc = s.clip(north)
    s.add(f'<g clip-path="url(#{nc})">')
    y = sy + 30
    while y < sy + 420:
        x = sx
        while x < sx + 560:
            w = rng.uniform(40, 150)
            t = rng.uniform(4, 14)
            if rng.random() < 0.65:
                s.p(path([(x, y), (x + w * 0.4, y + w * 0.02), (x + w, y + w * 0.14), (x + w * 0.6, y + w * 0.12 + t), (x + 6, y + t)]), c["north_snow"])
            x += w + rng.uniform(6, 30)
        y += rng.uniform(30, 48)
    s.add("</g>")
    s.p(path([(0, 688), (500, 694), (900, 700), (1600, 706), (1600, WATER + 6), (0, WATER + 6)]), c["foot"])
    # the valley wedge under the pyramid: two moraine spurs closing in a V toward the lake (Zmutt side),
    # the near spur's lit flank and the gorge in shadow, so the foot band reads as land in depth
    s.p(path([(470, 684), (640, 690), (790, WATER + 6), (330, WATER + 6)]), c["glacier_shade"])
    s.p(path([(640, 690), (1120, 700), (980, WATER + 6), (790, WATER + 6)]), c["north"])
    s.p(path([(640, 690), (760, 720), (840, WATER + 6), (790, WATER + 6)]), c["east_dark"])
    s.add("</g>")  # layer 2
    if banner:
        s.add(banner)
        # c14: the billowing head (a cumulus lens) dropped and the strands thinned: the banner read as a sticker;
        # now a thin torn streamer in the summit's lee
        pass

    # Hornli hut and Hotel Belvedere at the foot of the ridge (a tiny lit speck at night)
    hx, hy = 880, ymap(517)
    if c["hutwin"]:
        s.rect(hx - 6, hy - 6, 12, 7, c["hut"])
    if c["hutwin"]:
        with galib.mark(s, "hornli-hut-light", "lights"):
            # c2: one warm window dash, no glow (a stepped glow around two square windows read as a face)
            s.rect(hx - 4.5, hy - 5, 9, 3, c["hutwin"])

    # ---- near ground (layer 3): the Riffelhorn crag (left) and the turf slope (right)
    near = PEAK["layers"][3]["ridge"]
    npts = ridge_pts(near, ymap, tol=3.0)
    lip_y = WATER - 4
    # far lake lip: a low irregular band of rock and turf the lake ends at
    lip = [(0, lip_y)] + [(x, lip_y - 6 - 5 * abs(math.sin(x / 47.0)) - 4 * (math.sin(x / 13.0) > 0.6)) for x in range(0, 1601, 12)] + [(1600, lip_y)]
    s.p(path(lip + [(1600, WATER + 3), (0, WATER + 3)]), c["lip"])
    s.p(path([(0, lip_y - 2)] + [(x, lip_y - 3 + 1.5 * math.sin(x / 9.0)) for x in range(0, 1601, 16)] + [(1600, WATER + 3), (0, WATER + 3)]), c["lip2"])
    crag = [(x, y) for x, y in npts if x <= 760] + [(760, WATER + 3), (0, WATER + 3)]
    crag = [(0, crag[0][1])] + crag
    cd = path(crag)
    # c13: the Riffelhorn crag pressed down about the waterline (it rose to the frame top and covered a third
    # of the picture); one vertical scale keeps its facets and streaks in proportion
    ck = 0.45  # eve c1: lower still, so the crag stays out of the title sky in the reframed view
    s.add(f'<g transform="translate(0,{WATER * (1 - ck):.1f}) scale(1,{ck})">')
    s.p(cd, c["crag"])
    cc = s.clip(cd)
    s.add(f'<g clip-path="url(#{cc})">')
    # big facets: lit ledges stepping down to the right, a rust streak, lichen patches
    s.p(path([(0, 260), (140, 300), (420, 520), (620, 690), (700, 770), (0, 770)]), c["crag2"])
    s.p(path([(0, 520), (200, 560), (520, 700), (0, 720)]), c["crag"])
    for (x0, y0, x1, y1, w) in []:  # c13: the thin rust streaks read as stray brown strokes; dropped
        s.p(path([(x0, y0), (x0 + w, y0), (x1 + w, y1), (x1, y1)]), c["crag_rust"])
    for (x0, y0, w, h) in []:
        s.p(path([(x0, y0), (x0 + w, y0 + h * 0.4), (x0 + w - 10, y0 + h), (x0 + 8, y0 + h * 0.8)]), c["crag_lichen"])
    s.add("</g>")
    s.add("</g>")
    slope = [(1100, WATER + 3)] + [(x, y) for x, y in npts if x >= 1120] + [(1600, WATER + 3)]
    slope = [(1020, WATER + 3), (1090, WATER - 4), (1140, WATER - 11), (1185, WATER - 18)] + [(x, min(y, WATER - 14)) for x, y in npts if x >= 1200] + [(1600, WATER + 3)]
    sd = path(slope)
    s.p(sd, c["slope"])
    sc = s.clip(sd)
    s.add(f'<g clip-path="url(#{sc})"><path d="{path([(1000, 772), (1180, 740), (1400, 700), (1600, 660), (1600, 800), (1000, 800)])}" fill="{c["slope2"]}"/></g>')
    # the red Gornergrat train on the slope (lit windows at night)
    def ry(x):
        i = min(400, max(0, int(round(x / 4))))
        return ymap(near[i])
    mopen(s, "gornergrat-train", "trains")
    for k in range(2):
        tx = 1110 + k * 56
        ty = ry(tx) + 26
        ang = math.degrees(math.atan2(ry(tx + 54) - ry(tx), 54))
        s.add(f'<g transform="translate({tx:.1f},{ty:.1f}) rotate({ang:.1f}) scale(1.55)">'
              f'<rect x="0" y="-7" width="34" height="7" fill="{c["train"]}"/>'
              + "".join(f'<rect x="{3 + j * 7}" y="-5.5" width="4" height="2.6" fill="{c["twin"]}"/>' for j in range(4))
              + "</g>")
    mclose(s)

    # eve c1 (culture at a glance): the little white Riffelberg chapel with its steep roof and belfry, two
    # larch-wood chalets on stone bases, and a Swiss flag on a pole, grounded on the slope (bigger than true)
    mk = [k_ for k_ in PAL if PAL[k_] is c][0]
    wall_ = dict(noon="#f2ece0", night="#2a2c5c", dawn="#ffe2cc")[mk]
    wall_sh = dict(noon="#c9c0b0", night="#1c1e48", dawn="#c89a9a")[mk]
    roof_ = dict(noon="#4a3a34", night="#0e0f2a", dawn="#4a3040")[mk]
    wood = dict(noon="#7a4a2a", night="#1a1838", dawn="#7a4438")[mk]
    flag_r = dict(noon="#d22a2a", night="#4a2440", dawn="#d0443a")[mk]
    flag_w = dict(noon="#ffffff", night="#8a8cc0", dawn="#ffe8d8")[mk]
    win = c["hutwin"] or c["twin"]
    lit_win = c["hutwin"] is not None

    def chalet(x, w, h, gy=None):
        gy = gy if gy is not None else max(ry(x - w / 2), ry(x + w / 2)) + 30
        s.rect(x - w / 2, gy - h * 0.35, w, h * 0.35 + 4, wall_sh)          # stone base
        s.rect(x - w / 2, gy - h, w, h * 0.65, wood)                         # larch-wood storey
        s.p(path([(x - w / 2 - 6, gy - h + 1), (x, gy - h - w * 0.32), (x + w / 2 + 6, gy - h + 1)]), roof_)
        for j in range(2):
            s.rect(x - w * 0.3 + j * w * 0.4, gy - h * 0.8, w * 0.18, h * 0.18, win if lit_win else wall_)
    shore_y = WATER - 2  # eve c1: on the left shore (the right slope leaves the reframed view)
    # a pale alp meadow shelf on the shore that the buildings stand on (grounds them; mirrored with the rest)
    s.p(smooth_path([(140, WATER + 16), (165, shore_y - 16), (200, shore_y - 28), (290, shore_y - 40), (390, shore_y - 44),
                     (460, shore_y - 30), (505, shore_y - 14), (525, WATER + 16)]), c["turf"])
    s.p(smooth_path([(390, shore_y - 44), (460, shore_y - 30), (505, shore_y - 14), (525, WATER + 16), (440, WATER + 16),
                     (430, shore_y - 22)]), c["turf2"])
    chalet(250, 30, 30, shore_y - 22)
    chalet(298, 24, 25, shore_y - 30)
    # chapel
    cx_ = 372
    gy = shore_y - 37
    s.rect(cx_ - 14, gy - 30, 28, 34, wall_)
    s.rect(cx_ + 2, gy - 30, 12, 34, wall_sh)
    s.p(path([(cx_ - 18, gy - 29), (cx_, gy - 50), (cx_ + 18, gy - 29)]), roof_)
    s.rect(cx_ - 20, gy - 47, 9, 22, wall_)
    s.p(path([(cx_ - 22, gy - 46), (cx_ - 15.5, gy - 66), (cx_ - 9, gy - 46)]), roof_)
    s.p(f"M{cx_ - 4},{gy + 4} L{cx_ - 4},{gy - 12} Q{cx_},{gy - 17} {cx_ + 4},{gy - 12} L{cx_ + 4},{gy + 4} Z", roof_)
    if lit_win:
        with galib.mark(s, "chapel-light", "lights"):
            galib.glow(s, cx_, gy - 14, 13, win, 0.3, steps=2)
            s.rect(cx_ - 2.5, gy - 19, 5, 8, win)   # the lit window the glow belongs to
    # Swiss flag on a pole: a square red flag with the white cross
    fx_ = 420
    fgy = shore_y - 34
    s.rect(fx_ - 1.2, fgy - 62, 2.4, 62, roof_)
    with galib.mark(s, "swiss-flag", "flags"):
        s.rect(fx_ + 1.2, fgy - 62, 18, 18, flag_r)
        s.rect(fx_ + 8.4, fgy - 58.4, 3.6, 10.8, flag_w)
        s.rect(fx_ + 4.8, fgy - 54.8, 10.8, 3.6, flag_w)

    # ---- the Riffelsee mirrors everything above
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, 920))
    mirror(s, mark, WATER, c["lake_tint"], c["lake_a"])
    # c3 calm (balance: foot edge 0.135 vs 0.06): the near water fades the mirrored facets out toward the shore
    # (a smooth water gradient, allowed), so the foot is calm water + turf, not a second faceted mountain
    gid = s.uid("lg")
    s.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{WATER + 30}" x2="0" '
                  f'y2="{WATER + 150}"><stop offset="0" stop-color="{c["lake_tint"]}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{c["lake_tint"]}" stop-opacity="0.85"/></linearGradient>')
    s.rect(0, WATER + 30, W, H - WATER, f"url(#{gid})")
    # (c7: the random pale ripple bars were dropped: reviewers read them as stray white lines on the water)
    if mode == "night":
        # c10: one continuous broken moon path (the separate bars read as a ladder)
        with galib.mark(s, "moon-path", "glints"):
            moon_path(s, 1270, WATER + 6, WATER + 126, 18, 56, c["streak"], 0.6, random.Random(95))

    # ---- near shore: turf, glacier-polished boulders and cotton grass, a diagonal rising to the left
    shore = [(-10, 880), (300, 900), (700, 930), (1100, 955), (1610, 975)]
    s.p(smooth_path(shore, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf"])
    s.p(smooth_path([(-10, 930), (500, 960), (1000, 990), (1610, 1005)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf2"])
    s.p(smooth_path([(-10, 985), (600, 1005), (1610, 1020)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf3"])
    for (bx, by, bw, bh) in [(1180, 958, 130, 34), (1290, 970, 70, 22), (980, 945, 60, 18), (160, 888, 90, 24)]:
        top = [(bx - bw / 2, by + 3), (bx - bw * 0.35, by - bh * 0.75), (bx + bw * 0.05, by - bh), (bx + bw * 0.42, by - bh * 0.6), (bx + bw / 2, by + 3)]
        s.p(path(top), c["boulder"])
        s.p(path([(bx + bw * 0.05, by - bh), (bx + bw * 0.42, by - bh * 0.6), (bx + bw / 2, by + 3), (bx + bw * 0.1, by + 3)]), c["boulder2"])

    def cotton(bx, by, n, hgt, seed, scale=1.0):
        # c3 calm (balance: busiest of the set, foot edge 0.135): one sedge tussock mound per clump and a few
        # big cotton heads on stems of at least 3 units, not dozens of hairline stems, blades and small balls.
        g = random.Random(seed)
        night = mode == "night"
        for k in range(3):
            galib.tussock(s, bx + (k - 1) * 38 * scale + g.uniform(-10, 10), by + g.uniform(2, 9), hgt * 0.55 * scale,
                          c["turf2"], c["stem"] if night else c["turf3"], seed * 10 + k, culture="alpine")
        for _ in range(n):
            x0 = bx + g.uniform(-48, 48) * scale
            y0 = by + g.uniform(-2, 6)
            a = g.uniform(-0.22, 0.26)
            h = hgt * g.uniform(0.5, 0.82) * scale
            tx, ty = x0 + math.sin(a) * h, y0 - h
            sw = 1.7 * scale
            s.p(path([(x0 - sw, y0), (tx - sw * 0.6, ty), (tx + sw * 0.6, ty), (x0 + sw, y0)]), c["stem"])
            r = 6.2 * scale * g.uniform(0.85, 1.15)  # G-s1 c4: smaller heads (balance-c3: oversized pom-poms)
            hx_, hy_ = tx + r * 0.3 * (1 if a > 0 else -1), ty + r * 0.6
            s.circle(hx_, hy_, r, c["tuft"])
            s.circle(hx_ + r * 0.3 * (1 if a > 0 else -1), hy_ + r * 0.65, r * 0.7, c["tuft"])
    cotton(380, 935, 8, 95, 1, 1.15)
    cotton(760, 965, 5, 80, 2, 1.0)
    cotton(1450, 1000, 7, 90, 3, 1.25)
    cotton(80, 905, 4, 70, 4, 0.95)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "matterhorn", "dawn", frame=(1.25, 700))  # eve c1: summit to ~56% of the width
    print("mean s", sum(t) / len(t))
