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
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, mirror, stars, render_all, cumulus, moon_path, blob)
import kit_photos as kp  # noqa: E402  (g-details-b: details redrawn from photographs)
from matterhorn_kit_inks import KIT  # noqa: E402

PEAK = load_peak("matterhorn")
DY = 40.0


def ymap(y):
    return y + DY


PAL = {
    "noon": dict(
        sky=[(0, "#1d3a8c"), (0.5, "#4f82c8"), (0.85, "#a9c9e4"), (1, "#dbe8ee")],
        far="#9db2d6", far_snow="#e9f0f9", far_shade="#c4d3ea",
        east="#a8978a", east_mid="#968478", east_dark="#867469", east_snow="#fbf8f2", north="#3e4f8c", north_step="#33417a", north_snow="#a8bce0",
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
        east="#0e1032", east_mid="#0c0d2d", east_dark="#0a0b28", east_snow="#4e5694", north="#6a72b0", north_step="#585f9e", north_snow="#dde4fa",
        block="#0c0d2c", glacier="#9aa6d8", glacier_shade="#4a5290", foot="#1e2152",
        crag="#0b0d22", crag2="#12152e", crag_rust="#1b1a36", crag_lichen="#23264a",
        slope="#171838", slope2="#10112c", lip="#1c1d40", lip2="#121330",
        lake=[(0, "#1c2258"), (1, "#10143a")], lake_tint="#10143a", lake_a=0.45, streak="#f1e2ad",
        turf="#15173a", turf2="#101230", turf3="#0b0c26", boulder="#2a2c58", boulder2="#1c1e44",
        tuft="#9aa0d4", stem="#4a4a80", train="#3a1830", twin="#ffcf6a", hut="#2a2c5c", hutwin="#ffcf6a", light="right"),
    "dawn": dict(
        sky=[(0, "#2a2f7c"), (0.45, "#6f5c9e"), (0.8, "#e59a90"), (1, "#f7c38e")],
        far="#7a6fa6", far_snow="#f3c6b8", far_shade="#a493c0",
        east="#ea8a5c", east_mid="#d87a54", east_dark="#c86a4e", east_snow="#ffe1c6", north="#4a4c90", north_step="#3e3f80", north_snow="#9ea4d8",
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
    mk_ = mode
    KI = KIT[mode]
    LT = -1 if c["light"] == "left" else 1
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
    # g-details-b (ref-1/ref-3/ref-4: the east face is banded gneiss): a few broad strata bands of unequal
    # thickness in a mid rock ink, rising gently to the right like the ledges, their lower edges stepped, and
    # two couloirs falling from under the summit block; snow ledges then sit on the band tops
    em = c.get("east_mid", c["east_dark"])
    gs = random.Random(5)
    for (y0, th) in [(sy + 105, 26), (sy + 170, 40), (sy + 250, 22), (sy + 300, 34)]:
        top, bot = [], []
        for k in range(0, 9):
            xx = sx - 360 + k * 85
            yy = y0 - (xx - sx) * 0.17
            top.append((xx, yy + gs.uniform(-3, 3)))
            bot.append((xx + 30, yy + th * gs.uniform(0.6, 1.2) - 30 * 0.17))
        s.p(path(top + bot[::-1]), em)
    for (x0, w0, ln) in [(sx - 30, 18, 230), (sx - 110, 24, 300)]:
        s.p(path([(x0, sy + 60), (x0 + w0, sy + 66), (x0 + w0 * 2.2 - ln * 0.35, sy + 60 + ln), (x0 - ln * 0.35, sy + 60 + ln)]), em)
    y = sy + 78
    while y < sy + 380:
        x = sx - 330 + rng.uniform(0, 60)
        while x < sx + 300:
            w = rng.uniform(40, 110)
            t = rng.uniform(4, 8)
            tilt = rng.uniform(-0.24, -0.1)
            if rng.random() < 0.55:
                # g-details-b (ref-1/ref-3: snow lies ON rock steps): each ledge seated on the dark step under it
                s.p(path([(x + w * 0.08, y + t * 0.5 + 1), (x + w, y + w * tilt + t * 0.3), (x + w * 0.96, y + w * tilt + t * 1.05),
                          (x + w * 0.45, y + w * 0.5 * tilt + t * 1.75), (x + w * 0.12, y + t * 1.2)]), c["east_dark"])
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
                # g-details-b: seated on a darker rock step like the east-face ledges
                s.p(path([(x + 8, y + t * 0.6), (x + w, y + w * 0.14), (x + w * 0.97, y + w * 0.14 + t * 0.8),
                          (x + w * 0.6, y + w * 0.12 + t * 1.6), (x + 10, y + t * 1.5)]), c.get("north_step", c["north"]))
                s.p(path([(x, y), (x + w * 0.4, y + w * 0.02), (x + w, y + w * 0.14), (x + w * 0.6, y + w * 0.12 + t), (x + 6, y + t)]), c["north_snow"])
            x += w + rng.uniform(6, 30)
        y += rng.uniform(30, 48)
    s.add("</g>")
    s.p(path([(0, 688), (500, 694), (900, 700), (1600, 706), (1600, WATER + 6), (0, WATER + 6)]), c["foot"])
    # g-details-b (ref-1: under the pyramid snowfields and dark rock interlock): blunt pale snow tongues hang from
    # the glacier band into the rock band, and broad rock ribs with an asymmetric shoulder rise into the snow
    for (x0, w0, d0) in [(360, 110, 26), (610, 80, 18), (1010, 130, 30), (1250, 90, 20)]:
        yb = 688 + (x0 / 1600) * 18
        s.p(path([(x0, yb - 3), (x0 + w0, yb - 1), (x0 + w0 * 0.82, yb + d0), (x0 + w0 * 0.55, yb + d0 * 1.15),
                  (x0 + w0 * 0.2, yb + d0 * 0.8)]), c["glacier_shade"])
    for (x0, w0, h0) in [(500, 70, 40), (820, 95, 32)]:
        yb = 690 + (x0 / 1600) * 18
        s.p(path([(x0, yb + 2), (x0 + w0 * 0.62, yb - h0), (x0 + w0 * 0.8, yb - h0 * 0.86), (x0 + w0, yb + 2)]), c["foot"])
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
    # g-details-b (ref-4/ref-5/ref-6: the Riffelhorn is dark green-black serpentinite in a few big planes, its
    # beds dipping right, lichen-grey lit ledges, rust streaks and turf benches toward the shore). Drawn in the
    # unsquashed frame; ck squashes it about the waterline, so thicknesses here are ~2.2x the visible ones.
    K = KIT[mk_]["crag"]
    s.p(path([(0, 0), (130, 0), (300, 90), (360, 260), (300, 470), (160, 590), (0, 640)]), K["lit"])
    s.p(path([(300, 90), (520, 300), (600, 470), (520, 640), (300, 470), (360, 260)]), K["mid"])
    s.p(path([(520, 300), (800, 520), (800, 800), (600, 800), (520, 640), (600, 470)]), K["shade"])
    s.p(path([(160, 590), (300, 470), (520, 640), (600, 800), (0, 800), (0, 640)]), K["mid"])
    s.p(path([(40, 120), (110, 90), (170, 300), (120, 330)]), K["shade"])          # a gully in the lit plane
    s.p(path([(360, 260), (420, 300), (440, 470), (380, 430), (300, 470)]), K["deep"])
    # bedding ledges dipping right: a lit top over a dark undercut, unequal lengths, stepping down
    gb = random.Random(77)
    for (x0, y0, L) in [(20, 220, 170), (150, 360, 210), (30, 470, 150), (280, 540, 190), (420, 640, 160)]:
        dip = 0.42 + gb.uniform(-0.06, 0.06)
        t1, t2 = gb.uniform(24, 32), gb.uniform(16, 22)
        s.p(path([(x0 + 8, y0), (x0 + L, y0 + L * dip), (x0 + L - 30, y0 + L * dip + t2), (x0 + 24, y0 + t2 + 4)]), K["mid"])
        s.p(path([(x0 + 22, y0 - t1), (x0 + L * 0.8, y0 + L * dip - t1 * 0.5), (x0 + L, y0 + L * dip), (x0, y0)]), K["bed"])
    for (lx, ly, lw, lh) in [(80, 300, 40, 26), (210, 440, 30, 22)]:
        s.p(blob(lx, ly, lw / 2, lh / 2, gb, n=7, jitter=0.3), K["lichen"])
    for (tx0, ty0, tl) in [(420, 690, 160), (600, 740, 160), (250, 740, 140)]:  # turf benches near the shore
        s.p(smooth_path([(tx0, ty0), (tx0 + tl * 0.5, ty0 + tl * 0.18), (tx0 + tl, ty0 + tl * 0.42), (tx0 + tl * 0.4, ty0 + tl * 0.34)]),
            K["turf"])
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
    s.add(f'<g clip-path="url(#{sc})"><path d="{path([(1000, 772), (1180, 740), (1400, 700), (1600, 660), (1600, 800), (1000, 800)])}" fill="{c["slope2"]}"/>')
    kp.turf_texture(s, 1020, 1300, WATER - 40, WATER + 2, KI["turf_tex2"], 61, slope=-0.18, n=9, ln=(26, 50), th=(3.0, 4.0))
    s.add('</g>')
    def slope_top(x, pts=slope):
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if ax <= x <= bx:
                return ay + (by - ay) * (x - ax) / max(1e-6, bx - ax) + 3
        return WATER
    kp.scree(s, 1050, 1290, WATER - 22, WATER + 1, KI["scree"], 62, light=LT, n=8, s0=6, s1=10, top=slope_top)
    # scree at the Riffelhorn's foot (ref-5: pale talus where the crag meets the shore), graded by size
    cpts = [(x, WATER * (1 - ck) + ck * y) for x, y in npts if x <= 760]

    def crag_top(x):
        for (ax, ay), (bx, by) in zip(cpts, cpts[1:]):
            if ax <= x <= bx:
                return ay + (by - ay) * (x - ax) / max(1e-6, bx - ax)
        return WATER
    kp.scree(s, 590, 760, WATER - 30, WATER + 1, KI["scree"], 63, light=LT, n=14, s0=6, s1=12, top=crag_top)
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

    # g-details-b: the hamlet on the left shore, redrawn from the Findeln/Zermatt photographs: a turf shelf
    # with crayon texture, stone pines and larches behind, two larch-log chalets on white masonry bases, a
    # Stadel on stone mushrooms and the white chapel with its spire, a dry-stone wall and a path to the door
    mk = mode
    flag_r = dict(noon="#d22a2a", night="#4a2440", dawn="#d0443a")[mk]
    flag_w = dict(noon="#ffffff", night="#8a8cc0", dawn="#ffe8d8")[mk]
    pole_ = dict(noon="#4a3a34", night="#0e0f2a", dawn="#4a3040")[mk]
    night = mode == "night"
    GP = galib.palette("night" if night else "noon")
    HI = KI["house"]
    shore_y = WATER - 2
    shelf = [(100, WATER + 16), (124, shore_y - 18), (170, shore_y - 34), (260, shore_y - 44), (360, shore_y - 50),
             (450, shore_y - 44), (530, shore_y - 28), (575, shore_y - 8), (590, WATER + 16)]
    sh_d = smooth_path(shelf)
    s.p(sh_d, c["turf"])
    shc = s.clip(sh_d)
    s.add(f'<g clip-path="url(#{shc})">')
    s.p(smooth_path([(400, shore_y - 60), (470, shore_y - 40), (540, shore_y - 24), (600, WATER + 20), (380, WATER + 20),
                     (420, shore_y - 20)]), c["turf2"])
    kp.turf_texture(s, 120, 560, shore_y - 44, shore_y + 4, KI["turf_tex"], 5, slope=0.12, n=16, ln=(26, 60), th=(3.0, 4.2))
    s.add("</g>")

    # g-details-b: the hamlet is mirrored with the shelf (the reflection is the point of this view)
    # trees behind the houses (stone pines dark, larches lighter), bases on the shelf's back edge
    for (tx_, h_, kind, sd) in [(148, 60, "pine", 1), (182, 84, "larch", 2), (232, 56, "pine", 3), (300, 66, "larch", 4),
                                (452, 74, "larch", 5), (488, 62, "pine", 6), (548, 52, "pine", 7)]:
        ty_ = shore_y - 30 - 18 * math.sin(math.pi * min(1.0, max(0.0, (tx_ - 120) / 460)))
        if kind == "larch":
            kp.larch(s, tx_, ty_ + 4, h_, KI["larch"], sd, light=LT)
        else:
            kp.stone_pine(s, tx_, ty_ + 4, h_, KI["pine"], sd, light=LT)
    lights = []
    kp.chalet(s, 186, shore_y - 22, 32, HI, 11, light=LT, night=night, lights=lights)
    kp.stadel(s, 258, shore_y - 34, 20, HI, 12, light=LT)
    CH = dict(HI, eave_sh=KI["chapel_eave"])
    ch_lights = kp.chapel(s, 318, shore_y - 40, 28, CH, 13, light=LT, night=night)
    _, chim = kp.chalet(s, 398, shore_y - 36, 28, HI, 14, light=LT, night=night, lights=lights, storeys=2)
    WR = dict(lit=KI["rock"]["mid"], shade=KI["rock"]["shade"], deep=KI["rock"]["deep"])
    kp.dry_wall(s, [(168, shore_y - 10), (232, shore_y - 16)], 7, dict(lit=KI["rock"]["shade"], shade=KI["rock"]["deep"], deep=KI["rock"]["deep"]), 21, light=LT)
    kp.path_strip(s, [(350, shore_y - 40), (330, shore_y - 30), (296, shore_y - 18), (250, shore_y - 8), (205, WATER + 2)], 4, 8,
                  KI["path"], KI["path_edge"])
    kp.larch(s, 522, shore_y - 16, 64, KI["larch"], 9, light=LT)   # one tree in front of the houses
    kp.flower_drift(s, 470, shore_y - 18, 60, 10, KI["flowers"][:3], 31, n=7, size=3.8)
    if night:
        with galib.mark(s, "hamlet-lights", "lights"):
            kp.draw_lights(s, lights, HI["lamp"])
        with galib.mark(s, "chapel-light", "lights"):
            kp.draw_lights(s, ch_lights, HI["lamp"])
    else:
        galib.smoke(s, GP, chim[0], chim[1], h=34, seed=4, name="chalet-smoke")
    # Valais Blacknose sheep grazing at the shelf's edge and on the far slope (culture notes; bigger than true)
    SH = dict(noon=dict(fleece="#f4ecd8", fleece2="#c2bcbc", face="#1e1a1e"),
              night=dict(fleece="#8a8ec4", fleece2="#4a4e88", face="#0a0a1e"),
              dawn=dict(fleece="#ffe6d0", fleece2="#b8a0b0", face="#201820"))[mode]
    SH["ground_sh"] = HI["ground_sh"]
    for (sx_, sy_, L_, f_, sd) in [(540, shore_y - 20, 22, -1, 1), (566, shore_y - 9, 19, 1, 2), (1232, WATER - 4, 15, -1, 3)]:
        kp.valais_sheep(s, sx_, sy_, L_, SH, sd, facing=f_, light=LT)
    # Swiss flag on a pole beside the chapel
    fx_ = 470
    fgy = shore_y - 40
    s.rect(fx_ - 1.4, fgy - 62, 2.8, 62, pole_)
    with galib.mark(s, "swiss-flag", "flags"):
        s.rect(fx_ + 1.4, fgy - 62, 18, 18, flag_r)
        s.rect(fx_ + 8.6, fgy - 58.4, 3.6, 10.8, flag_w)
        s.rect(fx_ + 5.0, fgy - 54.8, 10.8, 3.6, flag_w)

    # ---- the Riffelsee mirrors everything above
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, 920))
    mirror(s, mark, WATER, c["lake_tint"], c["lake_a"])
    # c3 calm (balance: foot edge 0.135 vs 0.06): the near water fades the mirrored facets out toward the shore
    gid = s.uid("lg")
    s.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{WATER + 30}" x2="0" '
                  f'y2="{WATER + 150}"><stop offset="0" stop-color="{c["lake_tint"]}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{c["lake_tint"]}" stop-opacity="0.85"/></linearGradient>')
    s.rect(0, WATER + 30, W, H - WATER, f"url(#{gid})")
    if mode == "night":
        with galib.mark(s, "moon-path", "glints"):
            moon_path(s, 1270, WATER + 6, WATER + 126, 18, 56, c["streak"], 0.6, random.Random(95))


    if night:
        # one broken streak on the water under each lit house (STYLE 9)
        galib.streaks(s, GP, [(204, shore_y - 30, 0.55), (332, shore_y - 44, 0.6), (412, shore_y - 44, 0.5)], WATER,
                      name="hamlet-streaks", seed=7)

    # ---- near shore (g-details-b, ref-2/ref-3/ref-5): turf rising to the left, crayon texture along the slope,
    # the walkers' path and a cairn, glacier-polished boulders seated with lichen and tufts, cotton-grass tufts
    # with drooping heads and drifts of Geum/gentian; the calm foot (centre) keeps only low-contrast texture
    shore = [(-10, 846), (300, 858), (700, 874), (1100, 888), (1610, 904)]
    s.p(smooth_path(shore, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf"])
    s.p(smooth_path([(-10, 902), (500, 926), (1000, 946), (1610, 962)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf2"])
    s.p(smooth_path([(-10, 950), (600, 972), (1610, 990)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf3"])
    nc_ = s.clip(smooth_path(shore, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z")
    s.add(f'<g clip-path="url(#{nc_})">')
    kp.turf_texture(s, -20, 200, 850, 960, KI["turf_tex"], 41, slope=0.05, n=18, ln=(40, 90), th=(3.4, 6), grow=1.6)
    kp.turf_texture(s, 1000, 1300, 882, 960, KI["turf_tex"], 42, slope=0.04, n=14, ln=(40, 90), th=(3.4, 6), grow=1.6)
    # (centre texture lens row dropped: the calm foot)
    kp.turf_texture(s, -20, 1300, 905, 960, KI["turf_tex2"], 44, slope=0.04, n=8, ln=(60, 130), th=(3.4, 5.5))
    s.add("</g>")
    kp.path_strip(s, [(330, 860), (250, 872), (150, 892), (40, 922), (-20, 945)], 8, 26, KI["path"], KI["path_edge"])
    kp.cairn(s, 262, 857, 40, KI["rock"], 3, light=LT)
    kp.flower_drift(s, 210, 870, 120, 16, KI["flowers"], 51, n=12, size=4.2)
    kp.flower_drift(s, 1100, 932, 100, 18, KI["flowers"], 52, n=12, size=4.4)
    # sedge tussocks and pebbles across the near turf, thinning into the calm foot
    gt = random.Random(808)
    for i in range(16):
        side = i % 2
        tx_ = gt.uniform(-10, 190) if side == 0 else gt.uniform(1090, 1300)
        ty_ = 860 + gt.uniform(10, 95) + (tx_ / 1600) * 30
        galib.tussock(s, tx_, ty_, gt.uniform(14, 24) * (1 + (ty_ - 860) / 160), KI["tuft"][0], KI["tuft"][1], 500 + i,
                      light=LT, culture="alpine")
    for i in range(7):
        px_ = gt.choice([gt.uniform(0, 190), gt.uniform(1090, 1290), gt.uniform(400, 900)])
        py_ = 870 + gt.uniform(0, 30) + (px_ / 1600) * 20
        kp.boulder(s, px_, py_, gt.uniform(14, 22), gt.uniform(6, 9), KI["rock"], 700 + i, light=LT, lichen=False)
    # (centre drift dropped: the calm foot)
    T = KI["tuft"]
    for (bx, by, bw, bh, sd) in [(1150, 912, 130, 56, 1), (1250, 926, 64, 28, 2), (980, 900, 52, 20, 3),
                                 (95, 902, 150, 68, 4)]:
        kp.boulder(s, bx, by, bw, bh, KI["rock"], sd, light=LT, tufts=T if bw > 45 else None)
    cot = KI["cotton"]
    for (x_, y_, h_, n_, sd) in [(175, 912, 92, 6, 1), (720, 932, 70, 4, 2), (1050, 930, 86, 5, 3), (20, 940, 96, 6, 4),
                                 (1220, 958, 100, 6, 5)]:
        kp.cotton_grass(s, x_, y_, h_, cot, sd, n=n_, spread=44, light=LT)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "matterhorn", "dawn", frame=(1.25, 700))  # eve c1: summit to ~56% of the width
    print("mean s", sum(t) / len(t))
