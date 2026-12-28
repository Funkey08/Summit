"""Cho Oyu (8,188 m) from Tingri on the Tibetan plateau, as a golden-age travel poster.

Run: GA_OUT=... nice uv run --with numpy --with pillow --with skia-python python cho_oyu.py
References: references/cho-oyu/notes.md; ref-1/ref-2 (the north face from Tingri: a long, nearly level crest
with a broad dome a little right of centre, a dark rock band under the summit plateau, rock buttresses stepping
down at the right, glaciers spreading as long white tongues to brown moraine; rounded ochre foothills), ref-3/ref-4
(the flat grey-brown gravel plain with tawny grass, braided river ribbons, hamlets as thin rows of white boxes),
ref-6 (Tingri house: whitewashed walls, black trapezoid window frames, dark parapet). Culture (_culture/notes.md):
whitewashed flat-roof houses with roof-corner flag bundles and dung-fuel parapets, the ruined Tingri Dzong on its hill,
yaks, the Friendship Highway with a Land Cruiser, barley stubble, mani stones; colours: tawny plateau, whitewash,
maroon, intense blue sky, snow white. Unlike everest.py: no cairn and flag strings, a horizontal composition (flat
plain, rounded foothills, a flat-topped massif seen from 54 km).
Moving elements are separate groups: motion-cloud, motion-flags, motion-car, motion-yaks, motion-river, motion-smoke,
motion-stars, motion-lights.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import Svg, path, smooth_path, stars, cloud_mass, rasterise, APP, WALL, OUT
from galib import glow  # stepped crisp halo rings (soft radial glows are banned)

PAL = {
    "noon": dict(
        sky=[(0, "#123a8e"), (0.5, "#2e64b8"), (1, "#a9c6e2")],
        snow="#f8f8f6", snow_sh="#b6c6e2", snow_sh2="#94a8d2", rock="#5a5050", rock2="#463e44", rock_lit="#8a7466", rock3="#7a7a98",
        gk="#dfe6f2", gk_sh="#a6b6d6",
        hill_far="#a88e78", hill_far2="#8e7868", hill="#b48a5a", hill2="#94704a", moraine="#8a8480",
        plain="#b09a72", plain2="#978462", gravel="#a49a8a", grass="#c8ac6a", stubble="#d8b866",
        river=[(0, "#7cc4c8"), (1, "#4aa0b0")], river_hi="#d8f0ee", salt="#d8d0bc", bar="#c4b89e", shrub="#6a5a3a",
        dzong="#a8865e", dzong_sh="#7e6248", dzong_lit="#cbab7e", wall="#f4f0e4", wall_sh="#c8c2b4", win="#1e1a1c", band="#7a2a2a",
        parapet="#4a3a30", door="#6a2a24", road="#8a8278", car="#f0eee6", car_sh="#a8a49c", truck="#2a6aa8",
        yak="#2a2422", yak_hi="#5a4a40", yak_w="#e8e2d6", person="#3a2422", chuba="#7a2a2a",
        flags=["#2f62c4", "#f4f2ea", "#d23a2a", "#3e9a50", "#f2c230"], pole="#3a2c24", mani="#ece8de",
        cloud="#ffffff", cloud_sh="#c8d2e6", lamp=None, moon=None, light="left", smoke="#e6e2da"),
    "night": dict(
        sky=[(0, "#060a2a"), (0.55, "#141c56"), (1, "#30387a")],
        snow="#d4dcf6", snow_sh="#7a86c4", snow_sh2="#5c68a8", rock="#262a58", rock2="#1c1f48", rock_lit="#3e4278", rock3="#3e4682",
        gk="#a8b2e0", gk_sh="#5e68a6",
        hill_far="#3a3868", hill_far2="#302e5c", hill="#2e2c58", hill2="#24224a", moraine="#383a6a",
        plain="#22244a", plain2="#1c1e40", gravel="#2c2e56", grass="#363660", stubble="#3c3c66",
        river=[(0, "#6a74b8"), (1, "#3a4488")], river_hi="#c8ccf0", salt="#3a3c66", bar="#30325a", shrub="#16183a",
        dzong="#2c2a50", dzong_sh="#201e40", dzong_lit="#44426e", wall="#7a7ea8", wall_sh="#4e5280", win="#ffc860", band="#3a2440",
        parapet="#1a1830", door="#2a1a30", road="#30325a", car="#5a5e8c", car_sh="#3a3e6c", truck="#24305a",
        yak="#0e0e20", yak_hi="#4a4e7e", yak_w="#4a4e78", person="#0e0e20", chuba="#241830",
        flags=["#2a3a6a", "#6a6e98", "#2a3a6a", "#6a6e98", "#2a3a6a"], pole="#0e0e20", mani="#7a7ea8",
        cloud="#8a92c8", cloud_sh="#5a62a0", lamp="#ffcf6a", moon=(700, 120), light="left", smoke="#5a5e8a"),
    "dawn": dict(
        sky=[(0, "#26307e"), (0.45, "#6e5aa4"), (0.8, "#e89c88"), (1, "#f6cc98")],
        snow="#ffe2cc", snow_sh="#a894bc", snow_sh2="#8c7aa8", rock="#5a3c48", rock2="#46303c", rock_lit="#9a6058", rock3="#7a6080",
        gk="#f6cab4", gk_sh="#9c88b0",
        hill_far="#8a6a74", hill_far2="#74586a", hill="#9a6a56", hill2="#7a5248", moraine="#7a6a72",
        plain="#8a7060", plain2="#745e52", gravel="#8a7a74", grass="#b08a62", stubble="#c49a62",
        river=[(0, "#f0b8a0"), (1, "#a88aa8")], river_hi="#fff0dc", salt="#c0a6a0", bar="#a08a84", shrub="#4a3a3a",
        dzong="#94664e", dzong_sh="#6a4a42", dzong_lit="#c08a68", wall="#f6dcc8", wall_sh="#b49aa0", win="#2a1e24", band="#7a2a2a",
        parapet="#3a2a2a", door="#6a2a24", road="#7a6a6a", car="#f0dcd0", car_sh="#a08a8a", truck="#2a5a98",
        yak="#241c1e", yak_hi="#4a3a3a", yak_w="#e8d2c6", person="#2a1c1e", chuba="#7a2a2a",
        flags=["#2f5ab4", "#f4e6dc", "#c83a2a", "#3e8a50", "#e8b030"], pole="#2a1e1e", mani="#f0dccc",
        cloud="#ffe0d0", cloud_sh="#c49ab0", lamp="#ffcf6a", moon=None, light="left", smoke="#e8d0c8"),
}

# hand-traced skyline (design px, 1600 wide) from ref-1/ref-2 + notes: Gyachung Kang's lower top at the left edge,
# a saddle, the long nearly level left wing rising slowly, the broad summit dome a little right of centre, the right
# side stepping down in buttresses to small satellite tops
CREST = [(-10, 392), (40, 362), (92, 342), (128, 346), (176, 366), (230, 388), (280, 392), (340, 378), (420, 360),
         (500, 344), (580, 330), (660, 314), (740, 294), (812, 270), (870, 248), (920, 230), (964, 220), (1004, 216),
         (1040, 220), (1076, 232), (1108, 252), (1136, 280), (1160, 298), (1196, 304), (1226, 312), (1254, 338),
         (1284, 360), (1316, 366), (1348, 388), (1392, 396), (1430, 384), (1462, 392), (1500, 412), (1546, 406),
         (1610, 424)]
BASE = 580
# the title box (upper-left 40 % x 35 % = x < 640, y < 359) stays sky: Gyachung Kang and the long left wing sit
# 46 units lower there, blending back to the traced line by x = 860 (the wing stays nearly level, as in ref-1)
CREST = [(x, y + 46 * (1.0 if x <= 640 else max(0.0, (860 - x) / 220))) for (x, y) in CREST]


def mo(s, name, group):
    """Open a motion mark (galib.mark's comment format, so galib.split_layers() cuts it out as a layer)."""
    s.add(f'<!--mark:{name}:{group}--><g id="m-{name}" data-motion="{group}">')


def mc(s, name):
    s.add(f'</g><!--/mark:{name}-->')


def mix(a, b, t):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(round(x + (y - x) * t)):02x}" for x, y in zip(pa, pb))


def crest_y(x):
    for (x0, y0), (x1, y1) in zip(CREST, CREST[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return CREST[-1][1] if x > CREST[-1][0] else CREST[0][1]


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    lt = -1 if c["light"] == "left" else 1
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 640))
    if c["moon"]:
        mx, my = c["moon"]
        mo(s, "stars", "stars")
        stars(s, random.Random(17), 220, 420,
              avoid=lambda x, y: math.hypot(x - mx, y - my) < 80 or y > crest_y(x) - 8)
        mc(s, "stars")
        for rr, a in ((92, 0.07), (66, 0.09)):  # crisp stepped rings, no soft glow
            s.circle(mx, my, rr, "#cfc9f0", f'fill-opacity="{a}"')
        s.circle(mx, my, 36, "#fbf3d6")

    if not c.get("moon"):  # bar-headed geese flying a loose V over the plateau (right of the summit, outside the title)
        mo(s, "geese", "birds")
        for (bx, by, b) in [(1330, 150, 8), (1312, 160, 7), (1350, 162, 7), (1294, 170, 6.5), (1370, 175, 6.5)]:
            s.p(f"M{bx - b},{by - b * 0.25} Q{bx - b * 0.45},{by - b * 0.55} {bx},{by} Q{bx + b * 0.45},{by - b * 0.55} {bx + b},{by - b * 0.25} "
                f"Q{bx + b * 0.4},{by - b * 0.1} {bx},{by + b * 0.3} Q{bx - b * 0.4},{by - b * 0.1} {bx - b},{by - b * 0.25} Z", c["yak"])
        mc(s, "geese")

    # ---- the massif: one white whaleback
    md = path(CREST + [(1610, BASE + 40), (-10, BASE + 40)])
    s.p(md, c["snow"])
    mclip = s.clip(md)
    s.add(f'<g clip-path="url(#{mclip})">')
    # Gyachung Kang at the left edge: a separate, paler, more distant top (lower contrast)
    s.p(path([(-10, 438), (40, 408), (92, 388), (128, 392), (176, 412), (230, 434), (280, 438), (280, 600), (-10, 600)]), c["gk"])
    s.p(path([(92, 388), (128, 392), (176, 412), (230, 434), (200, 500), (150, 540), (120, 470)]), c["gk_sh"])
    # spur by spur on the long left wing (light from the left): each spur descends toward the viewer and to the
    # left, its right flank a shade plane widening to the foot, both edges gently irregular
    g = random.Random(4)
    for (x0, lean, w0, w1) in [(330, -150, 10, 60), (560, -170, 12, 80), (780, -150, 14, 90)]:
        y0 = crest_y(x0) + 2
        n = 8
        left, right = [], []
        for k in range(n + 1):
            t = k / n
            y = y0 + (BASE + 40 - y0) * t
            xc = x0 + lean * t ** 0.9
            left.append((xc + g.uniform(-2, 2), y))
            right.append((xc + w0 + (w1 - w0) * t ** 0.7 + 5 * math.sin(k * 2.1) * t, y))
        s.p(smooth_path(left + right[::-1]), c["snow_sh"])
    # the summit dome's right face and the stepped buttresses in shade (light from the left)
    s.p(smooth_path([(1004, 216), (1040, 220), (1076, 232), (1108, 252), (1136, 280), (1160, 298), (1196, 304),
                     (1226, 312), (1254, 338), (1284, 360), (1316, 366), (1348, 388), (1392, 396), (1430, 384),
                     (1462, 392), (1500, 412), (1546, 406), (1610, 424), (1610, 640), (1170, 640), (1120, 540),
                     (1080, 470), (1050, 400), (1026, 330), (1010, 262)]), c["snow_sh"])
    # cover the skyline exactly (the smooth outline above leaves white slivers along the crest)
    ctop = [(x, crest_y(x) - 6) for x in range(1006, 1615, 4)]
    s.p(path(ctop + [(x, y + 26) for x, y in ctop][::-1]), c["snow_sh"])
    # the dark rock band under the summit plateau (notes, ref-1): one long ribbon across the face, tapering to
    # nothing at both ends, its top a gently stepped snow ledge, its lower edge bitten by blunt snow gullies that
    # rise into it from below (rock fangs hanging down read as blots); lit left of the dome's terminator
    top, bot = [], []
    xa, xb = 740, 1200
    n = 46
    # c3: broken into outcrops of varied depth with snow lying between them (audit: one even hat-band strip)
    segs = [(740, 826, 20), (846, 968, 34), (990, 1074, 24), (1098, 1200, 14)]
    for k in range(n + 1):
        t = k / n
        x = xa + (xb - xa) * t
        yb_ = 262 + 0.32 * (crest_y(x) - 216)
        th = 0.0
        for (sa, sb, tm) in segs:
            if sa <= x <= sb:
                th = tm * math.sin(math.pi * (x - sa) / (sb - sa)) ** 0.5
        top.append((x, yb_ - th * 0.35 + (1.5 if (k // 3) % 2 else -1.5) * (th > 0)))
        bot.append((x, yb_ + th * 0.65))
    band = " ".join(smooth_path([p for p in top if sa <= p[0] <= sb] + [p for p in bot if sa <= p[0] <= sb][::-1])
                    for (sa, sb, tm) in segs)  # separate outcrops (no zero-width hairline between them)
    s.p(band, c["rock"])
    bcl = s.clip(band)
    s.add(f'<g clip-path="url(#{bcl})">')
    s.p(path([(700, 200), (1005, 200), (1009, 262), (1016, 320), (700, 320)]), c["rock_lit"])  # follows the terminator
    s.add("</g>")
    # rock on the steep steps of the right-hand buttresses: bands hung from the skyline (they never float),
    # one value step under the shaded snow, not black
    for (xa, xb, dep) in [(1104, 1166, 40), (1222, 1292, 46), (1312, 1396, 34), (1494, 1550, 26)]:
        # a rock step of even thickness along the steep drop (a bulging outline read as a hanging slug), its foot
        # cut square into the snow
        cr = [(x, crest_y(x)) for x in range(xa, xb + 1, 6)]
        th = 12 + dep * 0.12
        low = [(x + 4, y + th) for x, y in cr]
        s.p(path([(x, y - 2) for x, y in cr] + [(cr[-1][0] + 6, cr[-1][1] + th * 0.8)] + low[::-1]), c["rock3"])
    # deeper-shaded gullies on the right face, one from the foot of each rock step down to the foothills (ref-1:
    # the buttress faces are ribbed), narrow at the top, widening to a blunt foot
    for (x0, lean, w0, w1) in [(1176, 70, 8, 46), (1300, 80, 8, 54), (1404, 60, 8, 40)]:
        y0 = crest_y(x0) + 14
        n = 7
        left, right = [], []
        for k in range(n + 1):
            t = k / n
            y = y0 + (BASE + 40 - y0) * t
            xc = x0 + lean * t ** 0.9
            left.append((xc - (w0 + (w1 - w0) * t) * 0.3, y))
            right.append((xc + (w0 + (w1 - w0) * t) * 0.7 + 4 * math.sin(k * 1.9) * t, y))
        s.p(smooth_path(left + right[::-1]), c["snow_sh2"])
    s.add("</g>")

    # ---- glacier tongues: the massif's own white shows through notches in the foothills; each notch holds the
    # tongue's shaded right half and its grey moraine snout
    tongues = [(560, 70), (930, 110), (1250, 80)]
    for (x0, w) in tongues:
        s.p(smooth_path([(x0 - w * 0.7, 572), (x0 - w * 0.2, 580), (x0 + w * 0.4, 576), (x0 + w * 0.8, 566),
                         (x0 + w, 590), (x0, 598), (x0 - w * 0.9, 592)]), c["moraine"])
    def notched(base_pts, depth):
        pts = []
        for x in range(-10, 1620, 10):
            y = None
            for (xa, ya), (xb, yb) in zip(base_pts, base_pts[1:]):
                if xa <= x <= xb:
                    t = (x - xa) / (xb - xa)
                    t = (1 - math.cos(math.pi * t)) / 2
                    y = ya + (yb - ya) * t
            if y is None:
                y = base_pts[-1][1]
            for (x0, w) in tongues:
                u = abs(x - x0) / (w * 1.25)
                if u < 1:
                    y = max(y, y + (depth - (y - 520)) * (1 - u * u) ** 1.5)
            pts.append((x, y))
        return pts
    fh_far = notched([(-10, 560), (120, 540), (260, 552), (380, 532), (520, 548), (640, 530), (780, 546), (900, 536),
                      (1040, 550), (1180, 534), (1320, 548), (1460, 530), (1610, 546)], 70)
    s.p(path(fh_far + [(1610, 700), (-10, 700)]), c["hill_far"])
    fh = [(-10, 598), (70, 586), (250, 594), (330, 562), (540, 592), (610, 584), (800, 600), (1000, 568), (1080, 596),
          (1160, 590), (1350, 604), (1450, 574), (1610, 590)]  # c3: humps of varied height and width (audit: one loaf x8)
    fd = smooth_path(fh, close=False) + " L1610,720 L-10,720 Z"
    s.p(fd, c["hill"])
    fcl = s.clip(fd)
    s.add(f'<g clip-path="url(#{fcl})">')
    # each rounded foothill: its right flank in shade, from the crest down to the plain
    for i in range(1, len(fh) - 1):
        x, y = fh[i]
        if y < fh[i - 1][1] and y < fh[i + 1][1]:
            nx, ny = fh[i + 1]
            s.p(smooth_path([(x + 2, y - 2), ((x + nx) / 2 + 10, (y + ny) / 2 + 2), (nx + 4, ny + 4), (nx - 40, 660),
                             (x + 40, 720), (x + 14, y + 30)]), c["hill2"])
    s.add("</g>")
    # ---- the plain: gravel and tawny grass, far hamlets as thin white rows, braided Ra Chu
    pl = smooth_path([(-10, 640), (400, 636), (800, 642), (1200, 636), (1610, 640)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z"
    s.p(pl, s.vgrad([(0, c["plain"]), (1, c["plain2"])], 640, H))
    pcl = s.clip(pl)
    s.add(f'<g clip-path="url(#{pcl})">')
    gp = random.Random(12)
    for k in range(70):  # tawny grass patches and darker gravel, flat lenses widening toward the viewer
        y = 644 + (gp.random() ** 1.4) * 380
        x = gp.uniform(-60, 1640)
        sc = 0.4 + (y - 640) / 180
        w, h = gp.uniform(30, 110) * sc, gp.uniform(2, 5) * sc
        s.p(smooth_path([(x - w, y), (x - w * 0.3, y - h), (x + w * 0.4, y - h * 0.7), (x + w, y), (x, y + h * 0.4)]),
            mix(c["plain"], c["grass"] if gp.random() < 0.5 else c["gravel"], 0.75))
    s.add("</g>")
    for (x, n) in [(820, 5), (1380, 4), (640, 3)]:  # far hamlets: thin rows of white boxes (ref-4)
        for k in range(n):
            bx = x + k * 9 + (k % 2) * 3
            s.rect(bx, 646 - (k % 3), 7, 3 + (k % 3), c["wall"])
    # the braided river: gravel bars, turquoise ribbons that split and rejoin, marsh pools; pale salt patches
    # on the plain and low Caragana shrubs along the banks (notes: Kobresia plain, Caragana/Potentilla by the river)
    gs = random.Random(23)
    for _ in range(9):
        x, y = gs.uniform(700, 1600), gs.uniform(650, 690)
        w = gs.uniform(30, 80) * (0.6 + (y - 640) / 80)
        s.p(smooth_path([(x - w, y), (x - w * 0.3, y - 3), (x + w * 0.5, y - 2.5), (x + w, y), (x, y + 3)]), c["salt"])
    rivers = [([(1610, 668), (1360, 676), (1120, 684), (900, 694), (700, 690), (520, 700), (300, 712), (-10, 724)], 8),
              ([(1300, 678), (1160, 694), (1000, 700), (860, 712), (720, 704)], 6),
              ([(620, 694), (500, 712), (380, 716), (260, 726), (120, 728)], 6.5)]
    for (pts, w) in rivers:  # gravel bars: a wider pale ribbon under each channel
        top = [(x, y - w / 2 - 4) for x, y in pts]
        bot = [(x, y + w / 2 + 5) for x, y in pts][::-1]
        s.p(smooth_path(top, close=False) + " L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in bot) + " Z", c["bar"])
    riv = s.vgrad(c["river"], 660, 740)
    for (pts, w) in rivers:
        top = [(x, y - w / 2) for x, y in pts]
        bot = [(x, y + w / 2 + 1) for x, y in pts][::-1]
        s.p(smooth_path(top, close=False) + " L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in bot) + " Z", riv)
    for (x, y, w) in [(980, 706, 40), (430, 722, 34)]:  # marsh pools beside the channels
        s.p(smooth_path([(x - w, y), (x - w * 0.4, y - 5), (x + w * 0.5, y - 4), (x + w, y), (x, y + 5)]), riv)
    for k in range(26):  # Caragana shrubs: low dark mounds along the banks, lit on their left
        pts, w = rivers[k % 3]
        i = gs.randrange(len(pts) - 1)
        t = gs.random()
        x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
        y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t + gs.choice([-1, 1]) * (w / 2 + 8) + 4
        r = 4 + (y - 640) * 0.06
        s.p(smooth_path([(x - r, y), (x - r * 0.7, y - r * 0.7), (x, y - r * 0.9), (x + r * 0.7, y - r * 0.6), (x + r, y)]), c["shrub"])
    mo(s, "river-glints", "glints")
    gr = random.Random(5)
    for _ in range(10):
        x = gr.uniform(200, 1500)
        s.rect(x, 667 + (1610 - x) * 0.033, gr.uniform(8, 16), 2.5, c["river_hi"], 'fill-opacity="0.85"')
    if c.get("moon"):  # the moon's glints on the channels right under it (it stands above x 700)
        for (gx, gy, gl) in [(684, 690.5, 22), (716, 689.5, 16), (742, 704, 14), (700, 705.5, 10)]:
            s.p(f"M{gx - gl / 2:.1f},{gy:.1f} Q{gx:.1f},{gy - 1.6:.1f} {gx + gl / 2:.1f},{gy:.1f} Q{gx:.1f},{gy + 1.3:.1f} {gx - gl / 2:.1f},{gy:.1f} Z",
                "#fbf3d6", 'fill-opacity="0.9"')
    mc(s, "river-glints")
    # ---- the Friendship Highway across the plain, with a Land Cruiser and a blue truck
    s.p(path([(560, 740), (1610, 712), (1610, 720), (560, 746)]), c["road"])
    mo(s, "highway", "trains")
    cx, cy = 1180, 728
    s.p(path([(cx - 14, cy), (cx - 13, cy - 6), (cx - 6, cy - 7), (cx - 3, cy - 11), (cx + 8, cy - 11), (cx + 12, cy - 6),
              (cx + 14, cy - 5), (cx + 14, cy)]), c["car"])
    s.rect(cx - 2, cy - 10, 8, 3, c["win"] if not c["lamp"] else "#3a3e6c")
    s.rect(cx - 14, cy - 2, 28, 2, c["car_sh"])
    s.circle(cx - 8, cy, 2.2, c["yak"])
    s.circle(cx + 8, cy, 2.2, c["yak"])
    tx, ty = 820, 738
    s.rect(tx, ty - 12, 22, 10, c["truck"])
    s.rect(tx + 22, ty - 9, 8, 7, c["truck"])
    s.rect(tx + 24, ty - 8, 4, 3, c["win"] if not c["lamp"] else "#3a3e6c")
    s.circle(tx + 4, ty - 1, 2, c["yak"])
    s.circle(tx + 24, ty - 1, 2, c["yak"])
    if c["lamp"]:
        for (lx, ly, d) in [(cx - 14, cy - 4, -1), (tx + 30, ty - 4, 1)]:
            s.p(path([(lx, ly - 1), (lx + d * 60, ly - 5), (lx + d * 60, ly + 5), (lx, ly + 1)]),
                s.lgrad([(0, c["lamp"]), (1, c["plain2"])], lx, ly, lx + d * 60, ly), 'fill-opacity="0.5"')
            s.circle(lx, ly, 2, c["lamp"])
    mc(s, "highway")

    # ---- the dzong hill at the left with the ruined fort along its crest
    hd = smooth_path([(-10, 650), (60, 616), (150, 596), (250, 598), (330, 616), (420, 650), (520, 700), (610, 742),
                      (700, 768), (760, 790)], close=False) + " Q700,812 560,824 Q380,836 -10,846 Z"
    s.p(hd, c["dzong"])
    hcl = s.clip(hd)
    s.add(f'<g clip-path="url(#{hcl})">')
    # the hill's right flank in shade, narrowing to nothing at its foot (a full-length band read as a ramp)
    s.p(smooth_path([(250, 596), (330, 614), (420, 648), (520, 698), (610, 740), (700, 768), (610, 768), (500, 748),
                     (400, 712), (320, 672), (262, 626)]), c["dzong_sh"])
    s.p(smooth_path([(-10, 700), (200, 680), (420, 712), (620, 766), (780, 790), (780, 830), (-10, 830)]),
        mix(c["dzong"], c["plain"], 0.35))
    s.add("</g>")
    # ruined rammed-earth walls and towers: broken tops, gaps, a lit and a shade face each
    for (x, w, h, broken) in [(40, 30, 34, 1), (78, 56, 20, 0), (140, 26, 44, 1), (172, 74, 18, 1), (252, 24, 30, 0),
                              (282, 40, 14, 1)]:
        yb = 612 - 0.0 + (abs(x - 170) * 0.08)
        top = [(x, yb - h), (x + w * 0.4, yb - h), (x + w * 0.5, yb - h + 5 * broken), (x + w * 0.7, yb - h + 2 * broken),
               (x + w, yb - h * (0.7 if broken else 1))]
        s.p(path([(x, yb + 4)] + top + [(x + w, yb + 4)]), c["dzong_lit"])
        s.p(path([(x + w * 0.62, yb - h + 2 * broken), (x + w * 0.7, yb - h + 2 * broken), (x + w, yb - h * (0.7 if broken else 1)),
                  (x + w, yb + 4), (x + w * 0.62, yb + 4)]), c["dzong_sh"])
        if w > 30:
            for wx in range(int(x + 6), int(x + w * 0.6), 10):
                s.rect(wx, yb - h * 0.6, 2.5, 4, c["dzong_sh"])

    # ---- Tingri: whitewashed flat-roofed houses grown in loose walled clusters on the dzong hill's foot
    def house(x, yb, w, h, depth, seed, flags=True, smoke=False):
        gh = random.Random(seed)
        dx = depth * (1 if lt < 0 else -1)
        # end wall in shade (the side away from the light), battered (slightly tapering) front wall lit
        if lt < 0:
            s.p(path([(x + w, yb), (x + w + dx, yb - depth * 0.5), (x + w + dx, yb - h - depth * 0.5), (x + w - 1, yb - h)]), c["wall_sh"])
        else:
            s.p(path([(x, yb), (x + dx, yb - depth * 0.5), (x + dx, yb - h - depth * 0.5), (x + 1, yb - h)]), c["wall_sh"])
        s.p(path([(x, yb), (x + w, yb), (x + w - 1, yb - h), (x + 1, yb - h)]), c["wall"])
        # flat roof: dark dung/brushwood parapet, a maroon band under it
        s.p(path([(x, yb - h), (x + w, yb - h), (x + w + dx, yb - h - depth * 0.5), (x + dx, yb - h - depth * 0.5)]), c["wall_sh"])
        s.rect(x - 0.5, yb - h - 2.6, w + 1, 2.6, c["parapet"])
        s.rect(x, yb - h, w, max(1.4, h * 0.08), c["band"])
        # black trapezoid window frames, a maroon door
        nwin = max(1, int(w / 16))
        for k in range(nwin):
            wx = x + (k + 0.5) * w / nwin - 2.5
            wy = yb - h * 0.66
            lit = c.get("moon") and gh.random() < 0.7
            if lit:
                glow(s, wx + 2.5, wy + 2.5, 7, c["win"], a0=0.25, steps=1)
            s.p(path([(wx - 1, wy - 0.5), (wx + 6, wy - 0.5), (wx + 5, wy + 5.5), (wx, wy + 5.5)]),
                c["win"] if (lit or not c.get("moon")) else c["parapet"])
        if w > 26:
            s.rect(x + w * 0.62, yb - h * 0.44, 4, h * 0.44, c["door"])
        if flags:  # a bundle of sticks with prayer flags at a roof corner (darchor bundle, ref-6)
            fx = x + (1.5 if gh.random() < 0.5 else w - 1.5)
            s.rect(fx - 0.6, yb - h - 14, 1.2, 12, c["pole"])
            mo(s, f"flags-{seed}", "flags")
            for k, col in enumerate(c["flags"]):
                s.p(path([(fx, yb - h - 14 + k * 2.2), (fx + 6, yb - h - 13 + k * 2.2), (fx + 6, yb - h - 11.6 + k * 2.2),
                          (fx, yb - h - 12.4 + k * 2.2)]), col)
            mc(s, f"flags-{seed}")
        if smoke:
            mo(s, f"smoke-{seed}", "smoke")
            sx, sy = x + w * 0.3, yb - h - 3
            for k, (ox, oy, r) in enumerate([(0, -4, 2.6), (3, -11, 3.4), (8, -19, 4.2), (15, -27, 4.8)]):
                s.circle(sx + ox, sy + oy, r, c["smoke"], f'fill-opacity="{0.75 - k * 0.15:.2f}"')
            mc(s, f"smoke-{seed}")

    # stubble fields of harvested barley (autumn): a patchwork of strips that follow the gentle fall of the ground
    # below the village, each with a soft curved edge, faint furrows and a low field-stone wall on its lower side
    gf = random.Random(41)
    for (x0, y0, w, h, tilt) in [(250, 758, 150, 22, -0.02), (412, 752, 120, 20, -0.03), (548, 766, 140, 18, -0.02),
                                 (110, 806, 170, 26, -0.01), (296, 798, 130, 24, -0.02), (440, 794, 160, 22, -0.015),
                                 (616, 790, 110, 20, -0.02)]:
        tone = mix(c["plain"], c["stubble"], gf.uniform(0.3, 0.5))
        top = [(x0 + w * t, y0 + w * t * tilt + 2 * math.sin(t * 3 + x0)) for t in (0, 0.33, 0.66, 1)]
        bot = [(x + (x - 820) * 0.07, y + h) for x, y in top][::-1]  # sides converge toward the massif (perspective)
        s.p(smooth_path(top, close=False) + " L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in bot) + " Z", tone)
        for k in (1, 2):  # furrows
            t = k / 3
            fl = [(x + 3 * t, y + h * t) for x, y in top]
            s.p(path(fl + [(x, y + 2) for x, y in fl][::-1]), mix(tone, c["grass"], 0.6))
        fb = bot[::-1][:3]
        s.p(path([(x, y - 1) for x, y in fb] + [(x, y + 2) for x, y in fb][::-1]), mix(tone, c["dzong_sh"], 0.35))
    # sheaf stacks on the stubble
    for (x, y) in [(330, 774), (380, 772), (610, 784), (200, 826), (520, 816)]:
        s.p(smooth_path([(x - 5, y), (x - 4, y - 7), (x, y - 10), (x + 4, y - 7), (x + 5, y)]), c["grass"])
    # three clusters at different ground y, scaled by depth (px/m ~ (y - 640) * 0.05), lone roofs between
    gh = random.Random(21)
    clusters = [(40, 700, [(0, 0, 70, 24), (76, 6, 46, 18), (18, 22, 52, 20)]),
                (330, 744, [(0, 0, 80, 30), (90, -6, 54, 22), (30, 30, 66, 26), (110, 24, 48, 22)]),
                (640, 726, [(0, 0, 58, 24), (66, 8, 40, 18)])]
    for ci, (cx0, cy0, hs) in enumerate(clusters):
        for hi, (ox, oy, w, h) in enumerate(sorted(hs, key=lambda t: t[1])):
            house(cx0 + ox, cy0 + oy, w, h, 6 + h * 0.15, ci * 10 + hi, flags=hi != 1, smoke=(ci == 1 and hi == 0))
        # a walled yard in front of each cluster: a low mud wall
        s.rect(cx0 - 6, cy0 + max(o[1] for o in hs) + 4, 120, 3.5, mix(c["plain"], c["dzong_sh"], 0.5))
    house(560, 790, 36, 16, 6, 99)
    if c.get("moon"):  # night: lamps by the yard gates and the tent door glow (STYLE 13: lamps where people live)
        mo(s, "village-lamps", "lights")
        for (lx, ly) in [(95, 694), (392, 736), (688, 720), (1336, 742)]:  # beside doors
            glow(s, lx, ly, 12, c["lamp"], a0=0.3, steps=1)
            s.circle(lx, ly, 2.6, c["lamp"])
        mc(s, "village-lamps")
    # a whitewashed chorten beside the village (maroon spire tip)
    chx, chy = 270, 742
    s.rect(chx - 9, chy - 6, 18, 6, c["wall"])
    s.rect(chx - 6, chy - 11, 12, 5, c["wall"])
    s.p(smooth_path([(chx - 7, chy - 11), (chx - 6, chy - 19), (chx, chy - 22), (chx + 6, chy - 19), (chx + 7, chy - 11)]), c["wall"])
    s.p(path([(chx - 1.5, chy - 22), (chx + 1.5, chy - 22), (chx + 1, chy - 34), (chx - 1, chy - 34)]), c["band"])
    s.p(path([(chx + 1, chy - 6), (chx + 9, chy - 6), (chx + 9, chy), (chx + 1, chy)]), c["wall_sh"])

    # a nomads' black yak-hair tent on the open plain (culture notes), with a flag pole and its smoke; poster scale
    tx0, ty0 = 1290, 742
    s.p(path([(tx0 - 22, ty0), (tx0 - 16, ty0 - 12), (tx0 - 4, ty0 - 16), (tx0 + 4, ty0 - 16), (tx0 + 16, ty0 - 12),
              (tx0 + 22, ty0)]), c["yak"])
    s.p(path([(tx0 + 4, ty0 - 16), (tx0 + 16, ty0 - 12), (tx0 + 22, ty0), (tx0 + 6, ty0)]), c["yak_hi"])
    s.p(path([(tx0 - 4, ty0), (tx0 - 2, ty0 - 7), (tx0 + 2, ty0 - 7), (tx0 + 4, ty0)]), c["win"] if c.get("moon") else c["parapet"])
    for (ax, bx) in [(-22, -34), (22, 34)]:  # guy ropes as thin dark wedges
        s.p(path([(tx0 + ax * 0.75, ty0 - 12), (tx0 + bx, ty0 + 1), (tx0 + bx + (1.6 if bx > 0 else -1.6), ty0 + 1)]), c["yak"])
    s.rect(tx0 + 30, ty0 - 30, 2.5, 31, c["pole"])
    mo(s, "tent-flag", "flags")
    for k, col in enumerate(c["flags"]):
        s.rect(tx0 + 32.5, ty0 - 30 + k * 2.6, 8, 2.6, col)
    mc(s, "tent-flag")
    mo(s, "tent-smoke", "smoke")
    for k, (ox, oy, r) in enumerate([(0, -20, 2.8), (4, -27, 3.6), (10, -35, 4.4)]):
        s.circle(tx0 + ox, ty0 + oy, r, c["smoke"], f'fill-opacity="{0.7 - k * 0.15:.2f}"')
    mc(s, "tent-smoke")

    # ---- yaks grazing on the plain, a herder in a maroon chuba
    yi = [0]

    def yak(x, y, sz, face, white):
        # c3: no two yaks alike (audit: one stamp x6): per-yak body length, pose (grazing head down / head up /
        # lying), hump height
        pose = [0, 1, 0, 2, 1, 0, 1, 0][yi[0] % 8]
        L = [1.0, 0.88, 1.12, 1.05, 0.94, 1.08, 0.9, 1.15][yi[0] % 8]
        yi[0] += 1
        s.add(f'<g transform="translate({x:.1f},{y:.1f}) scale({L:.2f},1) translate({-x:.1f},{-y:.1f})">')
        if pose == 2:
            y += 4 * sz
        yak_(x, y, sz, face, white, pose)
        s.add("</g>")

    def yak_(x, y, sz, face, white, pose):
        k = sz
        hump = [-17, -15, -19, -16][int(x) % 4]
        body = [(x - 18 * k, y - 4 * k), (x - 16 * k, y - 13 * k), (x - 6 * k, y - 15 * k), (x + 6 * k, y + hump * k),
                (x + 12 * k, y - 13 * k), (x + 16 * k, y - 8 * k), (x + 13 * k, y - 2 * k), (x - 14 * k, y - 1 * k)]
        if face < 0:
            body = [(2 * x - px, py) for px, py in body]
        s.p(smooth_path(body), c["yak"])
        # the long skirt of hair (a ragged fringe hanging from the belly to the knees) and four short legs
        fr = [(x - 15 * k, y - 4 * k)]
        for j in range(9):
            t = j / 8
            fr.append((x - 15 * k + 28 * k * t, y + (1.5 if j % 2 else 0.2) * k))
        fr.append((x + 13 * k, y - 3 * k))
        if face < 0:
            fr = [(2 * x - px, py) for px, py in fr]
        s.p(path(fr), c["yak"])
        for lx in ((-12, -7, 6, 11) if pose != 2 else ()):
            lx = lx * k * (1 if face > 0 else -1)
            s.rect(x + lx - 1.3 * k, y - 3 * k, 2.6 * k, 6 * k, c["yak"])
        hx = x + 17 * k * face
        hd = {0: 7 * k, 1: -2 * k, 2: 0}[pose]  # grazing: head down at the grass; alert: head up
        s.p(smooth_path([(hx - 3 * k * face, y - 12 * k + hd * 0.4), (hx + 2 * k * face, y - 11 * k + hd), (hx + 4 * k * face, y - 5 * k + hd),
                         (hx, y - 4 * k + hd), (hx - 4 * k * face, y - 7 * k + hd * 0.4)]), c["yak"])
        s.p(f"M{hx - 1 * k * face:.1f},{y - 11 * k + hd:.1f} Q{hx + 4 * k * face:.1f},{y - 16 * k + hd:.1f} {hx + 1 * k * face:.1f},{y - 17 * k + hd:.1f}",
            "none", f'stroke="{c["yak_w"]}" stroke-width="{1.2 * k:.1f}"')
        s.p(smooth_path([(x - 6 * k * face, y - 15 * k), (x + 6 * k * face, y - 17 * k), (x + 10 * k * face, y - 14 * k),
                         (x, y - 13 * k)]), c["yak_hi"])
        if white:
            s.p(smooth_path([(x - 4 * k, y - 10 * k), (x + 4 * k, y - 11 * k), (x + 3 * k, y - 5 * k), (x - 5 * k, y - 5 * k)]), c["yak_w"])
    mo(s, "yaks", "animals")
    for (x, y, sz, face, wh) in [(1020, 806, 0.8, 1, False), (1080, 816, 0.85, -1, True), (1150, 800, 0.75, 1, False),
                                 (1220, 824, 0.9, 1, False), (940, 790, 0.6, -1, False), (1300, 810, 0.8, -1, True),
                                 (1360, 930, 1.6, -1, False), (1490, 952, 1.75, 1, True)]:
        sz = sz * 1.18 if sz < 1.2 else sz  # mid herd at poster scale (bigger than true gives life; STYLE 12)
        yak(x, y, sz, face, wh)
    # the herder: maroon chuba, one sleeve off the shoulder, a sling
    px, py = 1440, 960
    s.p(smooth_path([(px - 8, py - 2), (px - 9, py - 24), (px, py - 32), (px + 8, py - 24), (px + 8, py - 2)]), c["chuba"])
    s.rect(px - 9, py - 16, 17, 3, c["band"] if mode != "noon" else "#d8a030")  # the sash (a gold/striped belt)
    s.rect(px - 6, py - 3, 4, 5, c["person"])  # boots
    s.rect(px + 2, py - 3, 4, 5, c["person"])
    s.p(path([(px + 6, py - 27), (px + 18, py - 16), (px + 16, py - 13), (px + 5, py - 21)]), c["chuba"])  # arm to the herd
    s.p(path([(px - 4, py - 31), (px + 4, py - 31), (px + 3, py - 28), (px - 3, py - 28)]), c["mani"])  # khata-white collar
    s.circle(px, py - 36, 5, c["person"])
    s.rect(px - 7, py - 42, 14, 3, c["person"])
    mc(s, "yaks")

    # ---- foreground: the gravel edge with tussocks and a short mani wall of white carved stones (left)
    s.p(smooth_path([(-10, 930), (200, 900), (420, 920), (600, 960), (620, H + 10), (-10, H + 10)]), c["plain2"])
    gt = random.Random(8)
    for _ in range(40):
        x = gt.uniform(0, 1600)
        y = gt.uniform(860, 1020)
        if 560 < x < 1100 or (1290 < x < 1580 and 870 < y < 1000) or (x < 400 and 930 < y < 1012):  # calm foot; never over the near yaks
            continue
        r = 4 + (y - 840) * 0.05
        s.p(path([(x - r, y), (x - r * 0.6, y - r * 0.9), (x - r * 0.1, y - r * 0.4), (x + r * 0.2, y - r * 1.1),
                  (x + r * 0.5, y - r * 0.4), (x + r * 0.9, y - r * 0.8), (x + r, y)]), c["grass"])
    # a mani wall: a long low heap of grey field stones, its top set with white carved mani stones leaning at
    # different angles (rounded slabs, not boxes)
    mw = [(20, 1004, 340)]
    for (x0, y0, w) in mw:
        # a dry-stone wall: a lit flat top, a shaded front face with two broken courses, a sloping end
        front = mix(c["gravel"], c["rock"], 0.3)
        s.p(path([(x0, y0 + 2), (x0 + 6, y0 - 30), (x0 + w - 18, y0 - 32), (x0 + w, y0 - 20), (x0 + w, y0 + 2)]), front)
        s.p(path([(x0 + 6, y0 - 30), (x0 + 22, y0 - 38), (x0 + w - 8, y0 - 40), (x0 + w - 18, y0 - 32)]), c["gravel"])
        for (yy, a, b) in [(y0 - 18, 0.05, 0.45), (y0 - 18, 0.55, 0.92), (y0 - 7, 0.15, 0.7)]:
            s.p(path([(x0 + w * a, yy), (x0 + w * b, yy - 1), (x0 + w * b, yy + 2.5), (x0 + w * a, yy + 3)]), c["gravel"])
        gm = random.Random(2)
        x = x0 + 24
        while x < x0 + w - 36:
            sw = gm.uniform(22, 34)
            sh = gm.uniform(10, 16)
            yb = y0 - 34 + gm.uniform(-2, 2)
            lean = gm.uniform(-4, 4)
            s.p(path([(x, yb), (x + lean, yb - sh * 0.8), (x + lean + sw * 0.2, yb - sh), (x + lean + sw * 0.85, yb - sh * 0.92),
                      (x + lean + sw, yb - sh * 0.6), (x + sw, yb)]), c["mani"])
            s.p(path([(x + 4 + lean * 0.5, yb - sh * 0.55), (x + sw - 4 + lean * 0.5, yb - sh * 0.55),
                      (x + sw - 4 + lean * 0.5, yb - sh * 0.55 + 2.6), (x + 4 + lean * 0.5, yb - sh * 0.55 + 2.6)]), c["band"])
            x += sw + gm.uniform(4, 10)
        # seat it: a shaded end face, a cast shadow on the gravel, field stones and tussocks over its foot
        s.p(path([(x0 + w - 18, y0 - 32), (x0 + w - 8, y0 - 40), (x0 + w + 10, y0 - 22), (x0 + w + 12, y0 + 4), (x0 + w, y0 + 2),
                  (x0 + w, y0 - 20)]), mix(front, "#000000", 0.28))
        s.p(path([(x0 - 6, y0 + 2), (x0 + w + 12, y0 + 4), (x0 + w + 40, y0 + 12), (x0 + 10, y0 + 12)]), mix(c["plain2"], "#000000", 0.25))
        for k in range(0):  # foot stones dropped (specks)
            bx = x0 + 10 + k * w / 7 + gm.uniform(-6, 6)
            r = gm.uniform(5, 8)
            s.p(path([(bx - r * 1.3, y0 + 6), (bx - r, y0 - r * 0.6), (bx + r * 0.6, y0 - r * 0.8), (bx + r * 1.3, y0 + 6)]), front)
        for (tx, ty, r) in [(x0 + 60, y0 + 14, 14), (x0 + 210, y0 + 16, 16), (x0 + w + 30, y0 + 10, 12)]:
            s.p(path([(tx - r, ty), (tx - r * 0.6, ty - r * 0.9), (tx - r * 0.1, ty - r * 0.4), (tx + r * 0.2, ty - r * 1.1),
                      (tx + r * 0.5, ty - r * 0.4), (tx + r * 0.9, ty - r * 0.8), (tx + r, ty)]), c["grass"])
        # a prayer-flag string from a pole at the wall's end down to its far top (marked: flags move)
        pxp, pyp = x0 + w + 22, y0 + 6
        s.rect(pxp - 1.6, pyp - 120, 3.2, 120, c["pole"])
        mo(s, "mani-flags", "flags")
        ax_, ay_, bx_, by_ = pxp, pyp - 116, x0 + 30, y0 - 46
        n = 10
        for k in range(n):
            t = (k + 0.5) / n
            fx = ax_ + (bx_ - ax_) * t
            fy = ay_ + (by_ - ay_) * t + 10 * math.sin(math.pi * t)
            s.rect(fx - 6, fy, 12, 14, c["flags"][k % 5])
        s.p(f"M{ax_},{ay_} Q{(ax_ + bx_) / 2},{(ay_ + by_) / 2 + 20} {bx_},{by_}", "none", f'stroke="{c["pole"]}" stroke-width="1.4"')
        mc(s, "mani-flags")
        # a pilgrim walking the kora around the wall, prayer wheel in hand
        qx, qy = x0 + w + 64, y0 + 16
        s.p(smooth_path([(qx - 7, qy - 2), (qx - 8, qy - 22), (qx, qy - 29), (qx + 7, qy - 22), (qx + 7, qy - 2)]), c["chuba"])
        s.rect(qx - 5, qy - 3, 4, 5, c["person"])
        s.rect(qx + 1, qy - 3, 4, 5, c["person"])
        s.circle(qx, qy - 33, 4.6, c["person"])
        s.rect(qx + 7, qy - 24, 7, 2, c["person"])
        s.rect(qx + 12, qy - 30, 6, 8, c["band"])
    if c.get("moon"):  # night foreground: a herders' fire by the wall, seated figures, crisp glow rings (no blur)
        fx, fy = 470, 1000
        mo(s, "fire", "lights")
        for rr, a in ((56, 0.12), (28, 0.2)):
            s.p(f"M{fx - rr * 1.6},{fy} A{rr * 1.6},{rr * 0.55} 0 0 1 {fx + rr * 1.6},{fy} A{rr * 1.6},{rr * 0.3} 0 0 1 {fx - rr * 1.6},{fy} Z",
                c["lamp"], f'fill-opacity="{a}"')
        s.p(path([(fx - 12, fy), (fx - 7, fy - 16), (fx - 2, fy - 9), (fx + 2, fy - 24), (fx + 6, fy - 10), (fx + 10, fy - 15), (fx + 12, fy)]),
            "#f09a3a")
        s.p(path([(fx - 6, fy), (fx - 2, fy - 10), (fx + 2, fy - 4), (fx + 5, fy - 11), (fx + 7, fy)]), "#ffe08a")
        mc(s, "fire")
        s.p(path([(fx - 16, fy + 1), (fx + 16, fy - 3), (fx + 16, fy + 1), (fx - 16, fy + 4)]), c["person"])
        for (sx, face) in [(fx - 40, 1), (fx + 38, -1)]:  # two herders sitting, lit on the fire side
            s.p(smooth_path([(sx - 10, fy + 2), (sx - 9, fy - 14), (sx, fy - 22), (sx + 9, fy - 14), (sx + 10, fy + 2)]), c["person"])
            s.p(path([(sx + 3 * face, fy - 18), (sx + 9 * face, fy - 12), (sx + 10 * face, fy + 2), (sx + 4 * face, fy + 2)]), "#b8642e")
            s.circle(sx, fy - 26, 4.6, c["person"])
    return s.text()


def render(peak, build_fn, wall_mode):
    sd = os.path.expanduser("~/.hermes/cache/scratch/G-4")
    os.makedirs(sd, exist_ok=True)
    jobs = [("noon", "h12.00"), ("night", "h21.00")] + ([("dawn", "h06.00")] if wall_mode == "dawn" else [])
    for mode, hh in jobs:
        svg = build_fn(mode, APP[0], APP[1])
        with open(f"{sd}/{peak}-{mode}.svg", "w") as f:
            f.write(svg)
        for (ow, oh, suf) in [(1280, 820, ""), (2560, 1640, "@2x")]:
            out = f"{OUT}/{peak}-{hh}-app{suf}.png"
            rasterise(svg, APP[0], APP[1], ow, oh, out)
            print(out)
    svg = build_fn(wall_mode, WALL[0], WALL[1])
    out = f"{OUT}/wallpaper/{peak}.png"
    rasterise(svg, WALL[0], WALL[1], WALL[2], WALL[3], out)
    print(out)


if __name__ == "__main__":
    import galib
    galib.render_set(build, "cho-oyu", hours=("noon", "night", "dawn"), wall_mode="dawn", layers=True)
